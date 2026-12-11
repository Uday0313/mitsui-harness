"""Run story analysis and the plan_build loop in the background, checkpointed in harness-db.

The harness is the brain. Every step here is executed by harness code, unchanged:

  * analysis: `harness/story_analysis.py` (readiness, the Kiro `analyze_story` turn, score);
  * implementation: `harness/run_story.py` (preflight, branch, environment, repository
    preamble, review diff) and `harness/drivers/run_plan_build.py` (what every step of
    `harness/workflows/plan_build.json` does, including the agent's `commit_tests` and
    `commit`).

Studio only adds what a UI needs: it runs the workflow one step at a time so each step is
checkpointed (loop context + `PlanBuildContext.state()`), streams Kiro's events and the
validator output into the console, can stop a run, and ends with a human review gate
before anything is pushed.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import traceback
from typing import Any, Dict, List, Optional, Tuple

import catalog
from catalog import ROOT
from db import DB, now

sys.path.insert(0, os.path.join(ROOT, "harness", "drivers"))
import agents  # noqa: E402
import loop_driver  # noqa: E402
import run_plan_build as rpb  # noqa: E402
from audit import AuditSink, StepAudit  # noqa: E402

import pr_review  # noqa: E402
import run_story  # noqa: E402
import story_analysis  # noqa: E402

AUDIT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "audit")
RUNS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "runs")
CONFIDENCE_THRESHOLD = story_analysis.THRESHOLD
CHARS_PER_TOKEN = 4

ANALYSIS_STEPS = [
    {"name": "readiness", "kind": "deterministic"},
    {"name": "analyze", "kind": "agent", "agent": "reviewer", "prompt": "analyze_story"},
    {"name": "score", "kind": "deterministic"},
]
HUMAN_GATE = {"name": "human_review", "kind": "human"}
RESETTABLE = ("failed", "stopped", "interrupted", "awaiting_review", "rejected", "queued")


def pr_steps(max_rounds: int) -> List[dict]:
    """A PR review: the first review, then at most `max_rounds` fix rounds, then the report.
    Rounds that are not needed are marked skipped by the triage step before them."""
    steps = [{"name": "scope", "kind": "deterministic"}, {"name": "check", "kind": "deterministic"},
             {"name": "review", "kind": "agent"}, {"name": "verify", "kind": "agent"},
             {"name": "triage", "kind": "human"}]
    for r in range(1, max_rounds + 1):
        steps += [{"name": f"fix_{r}", "kind": "agent"}, {"name": f"check_{r}", "kind": "deterministic"},
                  {"name": f"review_{r}", "kind": "agent"}, {"name": f"verify_{r}", "kind": "agent"},
                  {"name": f"triage_{r}", "kind": "human"}]
    return steps + [{"name": "report", "kind": "deterministic"}]


def _step_round(name: str) -> Tuple[str, int]:
    base, _, n = name.partition("_")
    return base, int(n) if n.isdigit() else 0


def _set_done(path: str) -> None:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    text = re.sub(r"^status:.*$", "status: done", text, count=1, flags=re.M)
    text = text.rstrip("\n") + f"\n- {dt.date.today().isoformat()}: done (approved in Studio)\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


class Stopped(Exception):
    pass


class StepFailed(Exception):
    pass


# --- live console + token capture from Kiro's ACP stream ----------------------------------

class StudioSink(AuditSink):
    """The shipped audit sink (raw JSONL + summaries under data/audit), plus a live copy of
    each agent turn into harness-db for the console and the token meter."""

    def __init__(self, db: DB, run_id: str) -> None:
        super().__init__(run_id, base_dir=AUDIT_DIR, trigger_type="studio")
        self.db = db
        self.run_id = run_id
        self.step_idx = 0
        self.step_name = ""

    def start_step(self, step: str) -> StepAudit:
        with self._lock:
            self._step_index += 1
            idx = self._step_index
        return StudioStepAudit(self, idx, step)


class StudioStepAudit(StepAudit):
    def __init__(self, sink: StudioSink, index: int, step: str) -> None:
        super().__init__(sink, index, step)
        self._studio = sink
        self._buf = {"agent": "", "thought": ""}
        self._in_chars = 0
        self._out_chars = 0
        self._tool_state: Dict[str, str] = {}

    def _emit(self, kind: str, text: str) -> None:
        if text.strip():
            self._studio.db.event(self._studio.run_id, kind, text.rstrip(), self._studio.step_name)

    def _feed(self, kind: str, text: str) -> None:
        self._out_chars += len(text)
        buf = self._buf[kind] + text
        if "\n" in buf:
            head, buf = buf.rsplit("\n", 1)
            self._emit(kind, head)
        elif len(buf) > 600:
            self._emit(kind, buf)
            buf = ""
        self._buf[kind] = buf

    def record(self, event_type: str, payload: Any) -> None:
        super().record(event_type, payload)
        if event_type == "prompt" and isinstance(payload, dict):
            n = len(str(payload.get("text", "")))
            self._in_chars += n
            self._emit("info", f"prompt sent ({n:,} chars, template {payload.get('template')})")

    def add_assistant_text(self, text: str) -> None:
        super().add_assistant_text(text)
        self._feed("agent", text)

    def add_thinking_text(self, text: str) -> None:
        super().add_thinking_text(text)
        self._feed("thought", text)

    def upsert_tool_call(self, data: Dict[str, Any]) -> None:
        super().upsert_tool_call(data)
        tid = str(data.get("tool_call_id") or data.get("toolCallId") or "")
        status = str(data.get("status") or "")
        if data.get("title"):
            self._tool_state[tid + ":title"] = data["title"]
        title = self._tool_state.get(tid + ":title", "tool")
        for key, into in (("raw_input", "out"), ("raw_output", "in"), ("content", "in")):
            if data.get(key) is not None:
                n = len(json.dumps(data[key], default=str))
                if into == "in":
                    self._in_chars += n
                else:
                    self._out_chars += n
        seen = tid in self._tool_state
        if not seen or (status == "failed" and self._tool_state.get(tid) != "failed"):
            self._emit("tool" if status != "failed" else "warn",
                       f"{'✗ failed: ' if status == 'failed' else '→ '}{title}")
        self._tool_state[tid] = status

    def add_permission(self, tool: str, decision: str, option: Optional[str]) -> None:
        super().add_permission(tool, decision, option)
        if decision != "allowed":
            self._emit("warn", f"permission {decision}: {tool}")

    def finalize(self, stop_reason: Optional[str], usage: Optional[Dict[str, Any]]) -> None:
        super().finalize(stop_reason, usage)
        for kind in ("agent", "thought"):
            if self._buf[kind]:
                self._emit(kind, self._buf[kind])
                self._buf[kind] = ""
        u = usage or self.usage or {}
        if isinstance(u.get("input_tokens"), int) and isinstance(u.get("output_tokens"), int):
            inp, out, reported = u["input_tokens"], u["output_tokens"], True
        else:
            inp = -(-self._in_chars // CHARS_PER_TOKEN)
            out = -(-self._out_chars // CHARS_PER_TOKEN)
            reported = False
        self._studio.db.add_tokens(self._studio.run_id, self._studio.step_idx, inp, out, reported)
        self._emit("info", f"turn ended: {stop_reason}; tokens in {inp:,} / out {out:,}"
                           + ("" if reported else " (estimated)"))


# --- the runner ---------------------------------------------------------------------------

def implementation_steps() -> List[dict]:
    """The harness workflow, unchanged, followed by the human review gate."""
    return [*rpb.load_workflow(os.path.join(ROOT, rpb.WORKFLOW_PATH))["steps"], HUMAN_GATE]


class Runner:
    def __init__(self, db: DB) -> None:
        self.db = db
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._active: Optional[str] = None
        self._stop = threading.Event()
        self._proc: Optional[subprocess.Popen] = None
        # PR review agents; None = the real Kiro (agents.invoke_kiro) and Claude Code verifier.
        self.pr_invoke = None
        self.pr_verifier = None

    @property
    def active(self) -> Optional[str]:
        return self._active if self._thread and self._thread.is_alive() else None

    # --- starting runs --------------------------------------------------------------------

    def start_analysis(self, sid: str) -> str:
        if sid not in run_story.load_stories():
            raise ValueError(f"unknown story {sid}")
        rid = self.db.create_run(sid, "analysis")
        self.db.init_steps(rid, ANALYSIS_STEPS)
        self._launch(rid)
        return rid

    def preflight(self, sid: str, branch: str, override: Optional[str]) -> Tuple[List[str], dict]:
        """The harness preflight (run_story.preflight) plus Studio's start gate: a completed
        analysis at the harness threshold, or a recorded reason to override it."""
        errors, target = run_story.preflight(sid, branch)
        if not shutil.which(os.getenv("KIRO_CLI_PATH", "kiro-cli")):
            errors.append("kiro-cli is not on PATH")
        stories = run_story.load_stories()
        if sid in stories and stories[sid]["meta"].get("repo", "planning") != "planning" and not shutil.which("npm"):
            errors.append("npm is not on PATH; the code-repo validator runs `npm ci` and will fail")
        analysis = self.db.latest(sid, "analysis")
        conf = analysis.get("confidence") if analysis and analysis["status"] == "completed" else None
        if conf is None:
            errors.append("run the analysis first; the confidence score gates the start")
        elif conf < CONFIDENCE_THRESHOLD and not (override or "").strip():
            errors.append(f"confidence {conf}% is below {CONFIDENCE_THRESHOLD}%; give a reason to "
                          "override, or resolve the risks and re-analyze")
        return errors, {"target": target, "confidence": conf}

    def start_implementation(self, sid: str, branch: str, scaffold: bool, override: Optional[str]) -> str:
        errors, info = self.preflight(sid, branch, override)
        if errors:
            raise ValueError("\n".join(errors))
        try:
            sr = run_story.prepare(sid, scaffold, branch)
        except SystemExit as e:
            raise ValueError(str(e))
        rid = self.db.create_run(sid, "implementation", branch=sr.branch, base_ref=sr.base_ref,
                                 target_repo=sr.target_rel, scaffold=1 if scaffold else 0,
                                 confidence=info["confidence"], override_reason=(override or None))
        self.db.set_context(rid, {"story_run": sr.to_dict(), "loop": {"issue": None}, "pbc": None})
        self.db.init_steps(rid, implementation_steps())
        self.db.event(rid, "phase", f"created branch {sr.branch} in {sr.target_rel} from "
                                    f"{sr.base_name} @ {sr.base_ref[:10]}")
        self._launch(rid)
        return rid

    # --- PR review (harness/pr_review.py) ------------------------------------------------

    def pr_preflight(self, repo: str, base: str = "", include_uncommitted: bool = True,
                     max_rounds: int = pr_review.MAX_FIX_ROUNDS) -> Tuple[List[str], Optional[dict]]:
        errors: List[str] = []
        if not shutil.which(os.getenv("KIRO_CLI_PATH", "kiro-cli")) and self.pr_invoke is None:
            errors.append("kiro-cli is not on PATH")
        if os.getenv("PR_REVIEW_VERIFIER", "claude") != "kiro" and not pr_review.find_claude() \
                and self.pr_verifier is None:
            errors.append("the Claude Code CLI (`claude`) is not on PATH; install it and sign in, or start "
                          "Studio with PR_REVIEW_VERIFIER=kiro")
        if max_rounds > 0 and os.getenv("AEW_AUTO_APPROVE", "").lower() not in ("1", "true", "yes"):
            errors.append("fix rounds need AEW_AUTO_APPROVE=1 (start Studio with the launcher), or choose "
                          "0 fix rounds to review only")
        try:
            sc = pr_review.scope(repo, base or None, include_uncommitted)
        except pr_review.PRReviewError as e:
            return errors + [str(e)], None
        if max_rounds > 0 and sc["branch"] in ("main", "master"):
            errors.append(f"{repo} is on {sc['branch']}: fixes are never committed there. Check out a "
                          "working branch, or choose 0 fix rounds to review only")
        if max_rounds > 0 and sc["dirty"]:
            errors.append(f"{repo} has {len(sc['dirty'])} uncommitted file(s) ({', '.join(sc['dirty'][:5])}"
                          f"{' …' if len(sc['dirty']) > 5 else ''}). Fix rounds commit on this branch and must not mix "
                          "in your work: commit it locally first (no push needed), or choose 0 fix rounds to review only")
        if max_rounds > 0 and sc.get("mixed"):
            errors.append(f"{repo} on {sc['branch']}: {sc['mixed']['note']}. Choose 0 fix rounds to review only")
        frozen = [f["path"] for f in sc["files"] if f["status"] != "D" and pr_review.frozen(sc, f["path"])]
        sc["frozen"] = frozen
        return errors, sc

    def start_pr_review(self, repo: str, base: str = "", include_uncommitted: bool = True,
                        run_validator: bool = True, auto_fix: bool = True,
                        max_rounds: int = pr_review.MAX_FIX_ROUNDS) -> str:
        max_rounds = max(0, min(3, int(max_rounds)))
        errors, sc = self.pr_preflight(repo, base, include_uncommitted, max_rounds)
        if errors or sc is None:
            raise ValueError("\n".join(errors))
        rid = self.db.create_run(sc["story"] or "PR", "pr_review", branch=sc["branch"], base_ref=sc["base"],
                                 target_repo=repo)
        self.db.create_pr_review(rid, repo=repo, branch=sc["branch"], base_name=sc["base_name"],
                                 base_ref=sc["base"], head_ref=sc["head"],
                                 include_uncommitted=1 if include_uncommitted else 0,
                                 run_validator=1 if run_validator else 0, auto_fix=1 if auto_fix else 0,
                                 max_rounds=max_rounds)
        self.db.set_context(rid, {"pr": sc, "rounds": [{"round": 0}], "decided": [], "decision": None,
                                  "options": {"run_validator": run_validator, "auto_fix": auto_fix,
                                              "max_rounds": max_rounds}})
        self.db.init_steps(rid, pr_steps(max_rounds))
        self.db.event(rid, "phase", f"PR review of {sc['branch']} in {repo} against {sc['base_name']} @ "
                                    f"{sc['base'][:10]}: {len(sc['files'])} file(s)"
                                    + (", including uncommitted work" if include_uncommitted and sc["dirty"] else ""))
        self._launch(rid)
        return rid

    def pr_decide(self, rid: str, decisions: List[dict]) -> List[dict]:
        """A human's triage: accept (fix it), open, won't fix, false positive or deferred, with a
        note. Saved per finding; the fingerprint carries it to later reviews of the branch."""
        pr = self.db.pr_review(rid)
        if not pr:
            raise ValueError("unknown PR review")
        if self.active == rid:
            raise ValueError("the review is running; wait for it to stop at triage or finish")
        allowed = {"accepted", "open", "wont_fix", "false_positive", "deferred"}
        codes = {f["code"]: f for f in self.db.findings(rid)}
        todo = []
        for d in decisions:                    # check every decision first: none is saved if one is bad
            f = codes.get(d.get("code", ""))
            status = d.get("status", "")
            if not f or status not in allowed:
                raise ValueError(f"bad decision {d}")
            if f["status"] == "fixed" and status != "open":
                raise ValueError(f"{f['code']} is already fixed; it can only be re-opened")
            if status in ("wont_fix", "false_positive", "deferred") and not (d.get("note") or "").strip() \
                    and f["severity"] in pr_review.BLOCKING and f["verification"] != "rejected":
                raise ValueError(f"{f['code']} is {f['severity']}: write a reason to mark it "
                                 f"{status.replace('_', ' ')}")
            todo.append((f["code"], status, (d.get("note") or "").strip() or None))
        for code, status, note in todo:
            self.db.update_finding(rid, code, status=status, decided_by="human", decision_note=note)
        if pr["status"] == "completed":
            self._pr_finish(rid, pr.get("reason") or "")        # decisions after the end update the verdict
        return self.db.findings(rid)

    def _open_round(self, rid: str, r: int) -> None:
        """Make round `r`'s steps and the report runnable again (an earlier triage may have
        skipped them)."""
        names = {f"fix_{r}", f"check_{r}", f"review_{r}", f"verify_{r}", f"triage_{r}", "report"}
        for s in self.db.steps(rid):
            if s["name"] in names and s["status"] in ("skipped", "ok", "failed"):
                self.db.update_step(rid, s["idx"], status="pending", detail=None, started_at=None, ended_at=None)

    def pr_fix_info(self, rid: str) -> dict:
        """Whether a finished review can run one more fix round on the findings a person
        accepted, and if not, why (for the page)."""
        run = self.db.run(rid)
        if not run or run["kind"] != "pr_review":
            raise ValueError("unknown PR review")
        ctx, sc = run["context"], run["context"]["pr"]
        findings = self.db.findings(rid)
        accepted = [f for f in findings if f["status"] in ("accepted", "reopened") and f["verification"] != "rejected"]
        fixable = pr_review.to_fix(findings, auto=False, sc=sc)
        frozen = [f["code"] for f in accepted if pr_review.frozen(sc, f["file"])]
        used = sum(1 for x in ctx["rounds"][1:] if x.get("fixing"))   # attempted rounds count, with or without a commit
        why = ""
        if run["status"] != "completed":
            why = "the review has not finished"
        elif sc.get("mixed"):
            why = "the branch mixes " + ", ".join(sc["mixed"]["groups"]) + "; split it first"
        elif not accepted:
            why = "no finding is set to \"fix it\""
        elif not fixable:
            why = (f"{len(frozen)} accepted finding(s) ({', '.join(frozen)}) are in harness files Kiro may not edit "
                   "(answer key): they need a person")
        elif used >= ctx["options"]["max_rounds"]:
            why = (f"this review allows {ctx['options']['max_rounds']} fix round(s) and has used {used}; start a new "
                   "review with fix rounds (accepted findings must be accepted again there)")
        return {"can_fix": not why, "why": why, "round": used + 1, "max_rounds": ctx["options"]["max_rounds"],
                "fixable": [f["code"] for f in fixable], "frozen": frozen}

    def pr_fix_more(self, rid: str) -> None:
        """One more fix round on a finished review, for the findings a person accepted (minor or
        nit included). Still inside the review's round limit."""
        info = self.pr_fix_info(rid)
        if not info["can_fix"]:
            raise ValueError(f"cannot fix: {info['why']}")
        run = self.db.run(rid)
        ctx, sc = run["context"], run["context"]["pr"]
        if pr_review.current_branch(sc["target"]) != sc["branch"]:
            raise ValueError(f"{sc['repo']} is no longer on {sc['branch']}; check it out first")
        dirty = pr_review.changed_paths(sc["target"])
        if dirty:
            raise ValueError("commit or stash your uncommitted changes first: " + ", ".join(dirty[:5]))
        r = info["round"]
        ctx["rounds"] = [x for x in ctx["rounds"] if x["round"] < r]
        self._round(ctx, r)["fixing"] = info["fixable"]
        ctx["stop_reason"] = ctx["stop_action"] = None
        self.db.set_context(rid, ctx)
        self._open_round(rid, r)
        self.db.update_run(rid, status="queued", error=None)
        self.db.update_pr_review(rid, verdict="pending", reason=None)
        self.db.event(rid, "phase", f"fix round {r} requested by a person: {', '.join(info['fixable'])}")
        self._launch(rid)

    def split_branch(self, repo: str, base: str, keep: str, versions: Optional[Dict[str, str]] = None) -> List[dict]:
        """Split a mixed branch before any review (the start form)."""
        if self.active:
            raise RuntimeError(f"run {self.active} is still active; wait for it to finish")
        try:
            return pr_review.split(repo, base or pr_review.suggest_base(pr_review.resolve_repo(repo))["sha"],
                                   keep, versions)
        except pr_review.PRReviewError as e:
            raise ValueError(str(e)) from e

    def pr_split(self, rid: str, keep: str, versions: Optional[Dict[str, str]] = None) -> List[dict]:
        """Split the mixed branch this review found (harness/pr_review.py `split`). Nothing is
        pushed and no history is rewritten. The review then describes the old branch, so a new
        review is needed."""
        run = self.db.run(rid)
        if not run or run["kind"] != "pr_review":
            raise ValueError("unknown PR review")
        if self.active:
            raise RuntimeError(f"run {self.active} is still active; wait for it to finish")
        ctx, sc = run["context"], run["context"]["pr"]
        if ctx.get("split"):
            raise ValueError("this branch was already split from this review; start a new review")
        if pr_review.current_branch(sc["target"]) != sc["branch"]:
            raise ValueError(f"{sc['repo']} is no longer on {sc['branch']}; check it out first")
        res = self.split_branch(sc["repo"], sc["base"], keep, versions)
        ctx["split"] = res
        self.db.set_context(rid, ctx)
        for r in res:
            self.db.event(rid, "phase", f"split: {r['group']} " + (f"stays on {r['branch']}" if r.get("kept") else
                          f"moved to {r['branch']}" + (f" (commit {r['commit']}, version of {r['from']})" if r["commit"] else
                                                       " (already there)")))
        self.db.update_pr_review(rid, reason=f"branch split into {len(res)}; start a new review of {sc['branch']}")
        return res

    def pr_continue(self, rid: str, action: str) -> None:
        """At a waiting triage: `fix` the accepted findings in the next round, or `finish`."""
        run = self.db.run(rid)
        if not run or run["kind"] != "pr_review" or run["status"] != "awaiting_review":
            raise ValueError("this PR review is not waiting for triage")
        if action not in ("fix", "finish"):
            raise ValueError("action must be fix or finish")
        ctx = run["context"]
        ctx["decision"] = action
        self.db.set_context(rid, ctx)
        try:
            self.resume(rid)
        except Exception:
            ctx["decision"] = None             # do not leave a choice behind for a later resume
            self.db.set_context(rid, ctx)
            raise

    def resume(self, rid: str, from_step: Optional[str] = None) -> None:
        run = self.db.run(rid)
        if not run:
            raise ValueError("unknown run")
        if run["kind"] == "pr_review":
            sc = run["context"]["pr"]
            if pr_review.current_branch(sc["target"]) != sc["branch"]:
                raise ValueError(f"{sc['repo']} is no longer on {sc['branch']}; check it out, then resume")
            if from_step:
                raise ValueError("a PR review continues from the step that stopped; start a new review "
                                 "of the branch to review it again (earlier decisions carry over)")
        if run["status"] not in ("failed", "stopped", "interrupted", "awaiting_review", "rejected"):
            raise ValueError(f"run is {run['status']}; it cannot be resumed")
        if from_step:
            steps = self.db.steps(rid)
            idx = next((s["idx"] for s in steps if s["name"] == from_step), None)
            if idx is None:
                raise ValueError(f"no step {from_step}")
            for s in steps:
                if s["idx"] >= idx:
                    self.db.update_step(rid, s["idx"], status="pending", detail=None)
        if run["kind"] == "implementation":
            sr = run_story.StoryRun.from_dict(run["context"]["story_run"])
            if run_story.git(sr.target, "rev-parse", "--verify", "--quiet", f"refs/heads/{sr.branch}")[0] != 0:
                raise ValueError(f"branch {sr.branch} no longer exists in {sr.target_rel}, so this run cannot "
                                 "continue. Use Reset to discard this run and start the story again.")
            try:
                run_story.resume(run_story.StoryRun.from_dict(run["context"]["story_run"]))
            except SystemExit as e:
                raise ValueError(str(e))
        self.db.update_run(rid, status="queued", error=None)
        self.db.event(rid, "phase", f"resuming from {from_step or 'the first unfinished step'}")
        self._launch(rid)

    def stop(self, rid: str) -> None:
        if self._active != rid:
            raise ValueError("this run is not active")
        self._stop.set()
        self.db.event(rid, "warn", "stop requested")
        proc = self._proc
        if proc and proc.poll() is None:
            rpb.kill_tree(proc)
        threading.Thread(target=agents.shutdown_shared_client, daemon=True).start()

    def reset(self, rid: str) -> dict:
        """Discard an unfinished build so the story can start again from the beginning.

        Leaves the story's work branch (checking out the branch it was created from, and
        stashing any uncommitted work so nothing is lost), deletes the branch if it still
        exists, and marks the run `discarded`. Works when the branch is already gone. The
        old run stays in the history; a new build creates a fresh run and branch."""
        run = self.db.run(rid)
        if not run or run["kind"] != "implementation":
            raise ValueError("unknown implementation run")
        if self.active:
            raise ValueError(f"run {self._active} is still active; stop it before resetting")
        if run["status"] not in RESETTABLE:
            raise ValueError(f"run is {run['status']}; only an unfinished, failed, stopped or rejected "
                             "build can be reset")
        sr = run_story.StoryRun.from_dict(run["context"]["story_run"])
        notes: List[str] = []
        g = run_story.git
        on_branch = g(sr.target, "rev-parse", "--abbrev-ref", "HEAD")[1].strip() == sr.branch
        if on_branch:
            if run_story.dirty(sr.target):
                code, out = g(sr.target, "stash", "push", "--include-untracked", "-m", f"studio reset {rid}")
                if code != 0:
                    raise ValueError(f"could not stash the uncommitted work on {sr.branch}: {out.strip()}")
                notes.append(f"uncommitted work saved in git stash 'studio reset {rid}'")
            if g(sr.target, "rev-parse", "--verify", "--quiet", f"refs/heads/{sr.base_name}")[0] != 0:
                raise ValueError(f"cannot leave {sr.branch}: its base branch {sr.base_name} no longer exists. "
                                 "Check out a branch yourself, then reset again.")
            code, out = g(sr.target, "checkout", sr.base_name)
            if code != 0:
                raise ValueError(f"could not check out {sr.base_name}: {out.strip()}")
            notes.append(f"checked out {sr.base_name}")
        code, tip = g(sr.target, "rev-parse", "--verify", "--quiet", f"refs/heads/{sr.branch}")
        if code == 0:
            code, out = g(sr.target, "branch", "-D", sr.branch)
            if code != 0:
                raise ValueError(f"could not delete {sr.branch}: {out.strip()}")
            notes.append(f"deleted branch {sr.branch} (was at {tip.strip()[:10]}; recoverable from the reflog)")
        else:
            notes.append(f"branch {sr.branch} was already gone")
        for s in self.db.steps(rid):
            if s["status"] in ("running",):
                self.db.update_step(rid, s["idx"], status="pending")
        self.db.update_run(rid, status="discarded", error="reset by user; start the story again")
        self.db.event(rid, "warn", "run reset: " + "; ".join(notes))
        return {"status": "discarded", "notes": notes}

    def restart_story(self, sid: str) -> dict:
        """Send a story back to Understand: discard its unfinished build (see `reset`) and its
        latest analysis, so the next step is a fresh analysis. Runs stay in the history and the
        answers a human saved stay in the database, so the re-analysis uses them."""
        if sid not in run_story.load_stories():
            raise ValueError(f"unknown story {sid}")
        if self.active:
            raise ValueError(f"run {self._active} is still active; stop it first")
        notes: List[str] = []
        impl = self.db.latest(sid, "implementation")
        if impl and impl["status"] not in ("discarded",):
            if impl["status"] not in RESETTABLE:
                raise ValueError(f"the build is {impl['status']}; only an unfinished, failed, stopped or "
                                 "rejected build can be reset")
            notes += self.reset(impl["id"])["notes"]
        ana = self.db.latest(sid, "analysis")
        if ana and ana["status"] in ("completed", "failed", "stopped", "interrupted"):
            self.db.update_run(ana["id"], status="discarded", error="reset by user; analyze again")
            notes.append(f"analysis {ana['id']} discarded")
        return {"status": "understand", "notes": notes}

    def complete_review(self, rid: str, action: str, note: str = "") -> dict:
        """The human gate after the harness `commit` step: approve (ready to push and open a
        PR) or reject. Nothing is pushed from here."""
        run = self.db.run(rid)
        if not run or run["kind"] != "implementation" or run["status"] != "awaiting_review":
            raise ValueError("this run is not awaiting review")
        idx = next(s["idx"] for s in self.db.steps(rid) if s["name"] == HUMAN_GATE["name"])
        if action == "reject":
            self.db.update_step(rid, idx, status="failed", ended_at=now(), detail=f"rejected: {note}".strip())
            self.db.update_run(rid, status="rejected")
            self.db.event(rid, "warn", f"rejected by reviewer; the commits stay on {run['branch']}. {note}")
            return {"status": "rejected"}
        if action != "approve":
            raise ValueError("action must be approve or reject")
        marked = self._mark_story_done(rid, run)      # raises (and leaves the run in review) on a git error
        self.db.update_step(rid, idx, status="ok", ended_at=now(), detail=f"approved: {note}".strip())
        self.db.update_run(rid, status="completed")
        self.db.event(rid, "phase", f"approved by a human; push {run['branch']} and open a PR")
        return {"status": "completed", "story_marked_done": marked}

    def _mark_story_done(self, rid: str, run: dict) -> str:
        """On approval, set `status: done` in the story file and commit just that file, so the
        pull request that is merged already carries it (docs/0001: the PR sets done).

        Planning story: committed on the story branch, in the same repository as the work.
        Code story: the story file lives in this (parent) repository while the work is in a
        submodule. It is committed on its own branch `record/<story>` (from origin/main), never on
        whatever branch the parent has checked out, so a story record cannot ride along in an
        unrelated pull request. Returns a short description."""
        sr = run_story.StoryRun.from_dict(run["context"]["story_run"])
        story = run_story.load_stories()[sr.sid]
        path = story["path"]
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        if (story["meta"].get("status") or "").strip() == "done":
            return "already done"
        if sr.target != ROOT:
            return self._record_on_branch(rid, run, sr.sid, rel)
        run_story.resume(sr)                          # be on the story branch
        _set_done(path)
        for args in (("add", "--", rel), ("commit", "-m", f"Record {sr.sid} done", "--", rel)):
            code, out = run_story.git(ROOT, *args)
            if code != 0:
                run_story.git(ROOT, "checkout", "--", rel)      # leave the story file as it was
                raise ValueError(f"could not record {sr.sid} as done: {out.strip()[:400]}")
        sha = run_story.git(ROOT, "rev-parse", "--short", "HEAD")[1].strip()
        self.db.event(rid, "phase", f"story {sr.sid} marked done in {rel} (commit {sha})")
        return f"committed {sha}"

    def _record_on_branch(self, rid: str, run: dict, sid: str, rel: str) -> str:
        """Commit `status: done` for a code story on `record/<sid>` in a temporary worktree. The
        branch you have checked out and your working tree are not touched."""
        branch = f"record/{sid}"
        exists = run_story.git(ROOT, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}")[0] == 0
        if pr_review.current_branch(ROOT) == branch:
            raise ValueError(f"the parent repository has {branch} checked out; switch to another branch and approve again")
        base = next((b for b in ("origin/main", "main", "origin/master", "master")
                     if run_story.git(ROOT, "rev-parse", "--verify", "--quiet", f"{b}^{{commit}}")[0] == 0), None)
        if not exists and not base:
            raise ValueError("no main branch to start the record branch from")
        tmp = tempfile.mkdtemp(prefix="record-")
        wt = os.path.join(tmp, "wt")
        add = ("worktree", "add", wt, branch) if exists else ("worktree", "add", "-b", branch, wt, base)
        code, out = run_story.git(ROOT, *add)
        if code != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            raise ValueError(f"could not record {sid} as done: {out[:400]}")
        ok = False
        try:
            dest = os.path.join(wt, rel)
            if not os.path.exists(dest):              # the story is not on main yet: take your copy
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(os.path.join(ROOT, rel), dest)
            _set_done(dest)
            for args in (("add", "--", rel), ("commit", "-m", f"Record {sid} done", "--", rel)):
                code, out = run_story.git(wt, *args)
                if code != 0:
                    raise ValueError(f"could not record {sid} as done on {branch}: {out.strip()[:400]}")
            sha = run_story.git(wt, "rev-parse", "--short", "HEAD")[1].strip()
            ok = True
        finally:
            run_story.git(ROOT, "worktree", "remove", "--force", wt)
            shutil.rmtree(tmp, ignore_errors=True)
            run_story.git(ROOT, "worktree", "prune")
            if not ok and not exists:
                run_story.git(ROOT, "branch", "-D", branch)
        ctx = run["context"]
        ctx["record_branch"] = branch
        self.db.set_context(rid, ctx)
        self.db.event(rid, "phase", f"story {sid} marked done in {rel} on its own branch {branch} (commit {sha}); "
                                    f"your checked-out branch was not changed")
        return f"committed {sha} on {branch}"

    # --- thread ---------------------------------------------------------------------------

    def _launch(self, rid: str) -> None:
        with self._lock:
            if self.active:
                raise RuntimeError(f"run {self._active} is still active; stop it or wait")
            self._stop.clear()
            self._active = rid
            self._thread = threading.Thread(target=self._main, args=(rid,), daemon=True, name=f"run-{rid}")
            self._thread.start()

    def _main(self, rid: str) -> None:
        run = self.db.run(rid)
        sink = StudioSink(self.db, rid)
        agents.set_audit_sink(sink)
        self.db.update_run(rid, status="running")
        self.db.event(rid, "phase", f"{run['kind']} of {run['story_id']} started")
        try:
            if run["kind"] == "analysis":
                self._run_analysis(rid, sink)
            elif run["kind"] == "pr_review":
                self._run_pr_review(rid, sink)
            else:
                self._run_implementation(rid, sink)
        except Stopped:
            self.db.update_run(rid, status="stopped", error="stopped by user")
            self.db.event(rid, "warn", "run stopped; resume continues from the stopped step")
        except StepFailed as e:
            self.db.update_run(rid, status="failed", error=str(e))
            self.db.event(rid, "error", f"run failed: {e}")
        except Exception as e:  # noqa: BLE001
            self.db.update_run(rid, status="failed", error=f"{type(e).__name__}: {e}")
            self.db.event(rid, "error", traceback.format_exc()[-3000:])
        finally:
            agents.set_audit_sink(None)
            agents.shutdown_shared_client()     # fresh Kiro processes per run (environment)
            self._active = None

    def _each_pending(self, rid: str, sink: StudioSink):
        for step in self.db.steps(rid):
            if step["status"] in ("ok", "skipped"):
                continue
            if self._stop.is_set():
                raise Stopped()
            sink.step_idx, sink.step_name = step["idx"], step["name"]
            self.db.update_step(rid, step["idx"], status="running", started_at=now(), detail=None)
            self.db.event(rid, "step", f"▶ {step['name']} ({step['kind']})", step["name"])
            yield step

    def _fail(self, rid: str, step: dict, e: Exception) -> None:
        if self._stop.is_set():
            self.db.update_step(rid, step["idx"], status="pending", detail="stopped")
            raise Stopped() from e
        detail = e.detail if isinstance(e, loop_driver.LoopFailed) else f"{type(e).__name__}: {e}"
        self.db.update_step(rid, step["idx"], status="failed", ended_at=now(), detail=detail[-4000:])
        raise StepFailed(f"{step['name']}: {detail[:600]}") from e

    def _ok(self, rid: str, step: dict, detail: str) -> None:
        status = "skipped" if detail.startswith("skipped") else "ok"
        self.db.update_step(rid, step["idx"], status=status, ended_at=now(), detail=detail[-4000:])
        self.db.event(rid, "check", f"✓ {step['name']}: {detail.splitlines()[0][:300]}", step["name"])

    # --- analysis (harness/story_analysis.py) ---------------------------------------------

    def _run_analysis(self, rid: str, sink: StudioSink) -> None:
        sid = self.db.run(rid)["story_id"]
        for step in self._each_pending(rid, sink):
            ctx = self.db.run(rid)["context"]
            try:
                if step["name"] == "readiness":
                    ctx["readiness"] = story_analysis.readiness(sid)
                    for f in ctx["readiness"]["factors"]:
                        self.db.event(rid, "check" if f["ok"] else "warn",
                                      f"{'✓' if f['ok'] else '✗'} {f['name']}: {f['detail']}", step["name"])
                    detail = f"score {ctx['readiness']['score']}%, cap {ctx['readiness']['cap']}%"
                elif step["name"] == "analyze":
                    ctx["analysis"] = story_analysis.analyze(sid, ctx["readiness"], decisions=self.db.answers(sid))
                    detail = f"agent confidence {ctx['analysis'].get('confidence')}%"
                else:
                    result = story_analysis.score(ctx["readiness"], ctx["analysis"])
                    self.db.update_run(rid, confidence=result["confidence"], result_json=json.dumps(result))
                    detail = (f"confidence {result['confidence']}% = 60% agent ({result['agent']}) + 40% "
                              f"readiness ({result['readiness']})" + (f", capped at {result['cap']}%" if result["capped"] else ""))
            except Exception as e:  # noqa: BLE001
                self._fail(rid, step, e)
            self.db.set_context(rid, ctx)
            self._ok(rid, step, detail)
        self.db.update_run(rid, status="completed")
        self.db.event(rid, "phase", "analysis completed")

    # --- implementation (harness/run_story.py + drivers/run_plan_build.py) -----------------

    def _run_implementation(self, rid: str, sink: StudioSink) -> None:
        run = self.db.run(rid)
        sr = run_story.StoryRun.from_dict(run["context"]["story_run"])
        run_story.resume(sr)        # on the branch, environment set (no-op on a fresh run)

        def on_output(line: str) -> None:
            self.db.event(rid, "output", line, sink.step_name)

        def on_process(proc: Optional[subprocess.Popen]) -> None:
            self._proc = proc

        pbc = run_story.make_context(sr, os.path.join(RUNS_DIR, rid), on_output=on_output,
                                     on_process=on_process)
        if run["context"].get("pbc"):
            pbc.restore(run["context"]["pbc"])
        loop_ctx = run["context"].get("loop") or {}
        loop_ctx["issue"] = pbc.issue_text
        workflow = rpb.load_workflow(os.path.join(ROOT, rpb.WORKFLOW_PATH))

        for step in self._each_pending(rid, sink):
            if step["name"] == HUMAN_GATE["name"]:
                _, log = run_story.git(sr.target, "log", "--oneline", f"{sr.base_ref}..HEAD")
                verdict = (loop_ctx.get("result:review") or "").strip().splitlines()
                self.db.update_step(rid, step["idx"], detail="waiting for a human to review the commits")
                self.db.update_run(rid, status="awaiting_review")
                self.db.event(rid, "phase", f"committed on {sr.branch} ({len(log.splitlines())} commit(s)); "
                                            f"reviewer verdict {verdict[-1] if verdict else 'n/a'}. "
                                            "Waiting for human review.", step["name"])
                return
            wf_step = next(s for s in workflow["steps"] if s["name"] == step["name"])
            try:
                result = rpb.run_step(workflow, wf_step, loop_ctx, pbc)
            except Exception as e:  # noqa: BLE001
                self._save(rid, loop_ctx, pbc)
                self._fail(rid, step, e)
            self._save(rid, loop_ctx, pbc)
            self._ok(rid, step, self._describe(step["name"], result, loop_ctx))
        self.db.update_run(rid, status="completed")

    def _save(self, rid: str, loop_ctx: dict, pbc: rpb.PlanBuildContext) -> None:
        ctx = self.db.run(rid)["context"]
        ctx["loop"] = {k: v for k, v in loop_ctx.items() if k != "issue"}
        ctx["pbc"] = pbc.state()
        self.db.set_context(rid, ctx)

    @staticmethod
    def _describe(name: str, result: loop_driver.StepResult, ctx: dict) -> str:
        if result.kind != "agent":
            return result.detail
        if name == "classify":
            info = ctx.get("classification_info") or {}
            return f"{ctx.get('classification')} ({info.get('confidence')}): {info.get('rationale', '')}"
        if name == "plan":
            return f"plan written to {ctx.get('plan_file_path')} ({result.detail})"
        if name == "write_tests":
            t = ctx.get("tests") or {}
            return f"tests {t.get('status', '?')}: {len(t.get('files') or [])} file(s)"
        if name == "review":
            lines = (ctx.get("result:review") or "").strip().splitlines()
            return f"reviewer verdict: {lines[-1] if lines else '?'}"
        if name in ("commit_tests", "commit"):
            reply = ctx.get(f"result:{name}") or ""
            sha = ctx.get(f"{name}_sha")
            return reply if reply.startswith("skipped") else f"committed {sha[:10] if sha else '?'}"
        return f"{name} done ({result.detail})"

    # --- PR review (harness/pr_review.py) ------------------------------------------------------

    def _run_pr_review(self, rid: str, sink: StudioSink) -> None:
        """Run the pending PR review steps in order. A triage step that waits for a human
        returns; resume continues there. Steps a triage decides are not needed are skipped."""
        while True:
            pending = [s for s in self.db.steps(rid) if s["status"] not in ("ok", "skipped")]
            if not pending:
                break
            step = pending[0]
            if self._stop.is_set():
                raise Stopped()
            sink.step_idx, sink.step_name = step["idx"], step["name"]
            self.db.update_step(rid, step["idx"], status="running", started_at=now(), detail=None)
            self.db.event(rid, "step", f"▶ {step['name']} ({step['kind']})", step["name"])
            try:
                detail = self._pr_step(rid, step)
            except Exception as e:  # noqa: BLE001
                self._fail(rid, step, e)
            if detail is None:                                   # waiting for a human at triage
                return
            self._ok(rid, step, detail)
        self.db.update_run(rid, status="completed")

    def _pr_ctx(self, rid: str) -> dict:
        return self.db.run(rid)["context"]

    def _pr_save(self, rid: str, ctx: dict) -> None:
        self.db.set_context(rid, ctx)
        self.db.update_pr_review(rid, rounds=ctx["rounds"], counts=pr_review.counts(self.db.findings(rid)))

    def _round(self, ctx: dict, r: int) -> dict:
        while len(ctx["rounds"]) <= r:
            ctx["rounds"].append({"round": len(ctx["rounds"])})
        return ctx["rounds"][r]

    def _pr_step(self, rid: str, step: dict) -> Optional[str]:
        ctx = self._pr_ctx(rid)
        sc, opts = ctx["pr"], ctx["options"]
        kind, r = _step_round(step["name"])
        rnd = self._round(ctx, r)
        log = lambda kind_, text: self.db.event(rid, kind_, text, step["name"])  # noqa: E731

        if kind == "scope":
            ctx["decided"] = self.db.decided_findings(sc["repo"], sc["branch"], exclude_run=rid)
            for f in sc["files"]:
                log("info", f"{f['status']} {f['path']}")
            if sc["skipped"]:
                log("info", "not reviewed (generated): " + ", ".join(sc["skipped"][:20]))
            self._pr_save(rid, ctx)
            return (f"{len(sc['files'])} file(s) in {sc['chunks']} part(s) against {sc['base_name']} @ "
                    f"{sc['base'][:10]}; {len(ctx['decided'])} earlier decision(s) on this branch carried over")

        if kind == "check":
            if not opts["run_validator"]:
                return "skipped: validator not requested for this review"
            if r and not rnd.get("commit"):
                return "skipped: no fix commit in this round"
            ok, detail, found = pr_review.run_check(
                sc, on_output=lambda line: self.db.event(rid, "output", line, step["name"]),
                on_process=lambda p: setattr(self, "_proc", p))
            if found is None:
                return detail
            ctx["validator"] = detail + ("" if ok else ": " + ", ".join(f["anchor"].split(":", 1)[1] for f in found))
            added, fixed = self._merge_validator(rid, sc, found, r)
            self._pr_save(rid, ctx)
            return f"{ctx['validator']}" + (f"; {added} new critical finding(s)" if added else "") + \
                (f"; {fixed} validator finding(s) now pass" if fixed else "")

        if kind == "review":
            if r == 0:
                chunks = pr_review.change_chunks(sc)
                open_findings: List[dict] = []
                mode = "full"
            else:
                if not rnd.get("commit"):
                    return "skipped: no fix commit to re-review"
                chunks = pr_review.collect(sc["target"], rnd["before"], rnd["commit"], False)["chunks"]
                open_findings = [f for f in self.db.findings(rid) if f["code"] in rnd.get("fixing", [])]
                mode = "recheck"
            # Only a person's decisions are settled for the reviewer; a verifier rejection is not.
            decided = ctx.get("decided", []) + [f for f in self.db.findings(rid) if f["status"] in pr_review.DECIDED
                                                and f["decided_by"] in ("human", "carried")]
            parts = rnd.setdefault("parts", {})

            def checkpoint(key: str, value: dict) -> None:
                parts[key] = value
                self._pr_save(rid, ctx)
                log("check", f"part {key} of {len(chunks)} reviewed")

            res = pr_review.review(sc, mode=mode, chunks=chunks, validator=ctx.get("validator", ""),
                                   decided=decided, open_findings=open_findings, invoke=self.pr_invoke,
                                   step=step["name"], done=parts, on_part=checkpoint)
            rnd["claimed_resolved"] = res["resolved"]
            new, carried = self._add_findings(rid, sc, res["findings"], r, ctx, rnd)
            rnd["new"] = new
            self._pr_save(rid, ctx)
            if res["summary"]:
                log("agent", res["summary"])
            return (f"{len(res['findings'])} finding(s)" + (f", {carried} matched an earlier decision" if carried else "")
                    + (f"; Kiro says resolved: {', '.join(res['resolved'])}" if mode == "recheck" else ""))

        if kind == "verify":
            findings = {f["code"]: f for f in self.db.findings(rid)}
            items = [findings[c] for c in rnd.get("new", []) if findings[c]["verification"] == "pending"]
            fixing = [findings[c] for c in rnd.get("fixing", [])] if r else []
            if r and not rnd.get("commit"):
                for f in fixing:
                    self.db.update_finding(rid, f["code"], status="reopened", verify_note="the fix round made no commit")
                self._pr_save(rid, ctx)
                return "skipped: no fix commit; the findings stay open"
            if not items and not fixing:
                return "skipped: nothing to verify"
            chunks = pr_review.change_chunks(sc) if r == 0 else \
                pr_review.collect(sc["target"], rnd["before"], rnd["commit"], False)["chunks"]
            res = pr_review.verify(sc, mode="full" if r == 0 else "recheck", chunks=chunks, findings=items,
                                   fixes=fixing, verifier=self.pr_verifier,
                                   on_process=lambda p: setattr(self, "_proc", p))
            u = res["usage"] or {}
            if u.get("input_tokens") or u.get("output_tokens"):
                self.db.add_tokens(rid, step["idx"], u.get("input_tokens", 0), u.get("output_tokens", 0), True)
            rejected = unverified = 0
            for f in items:
                v = res["verdicts"].get(f["code"]) or {"verdict": "pending", "severity": None,
                                                       "reason": "the verifier returned no verdict: not verified, still counts"}
                fields = {"verification": v["verdict"], "verify_note": v["reason"]}
                if v["verdict"] == "rejected" and f["status"] == "open":
                    # The Decision column shows the verifier's call; a person can still overturn it.
                    fields.update(status="false_positive", decided_by="verifier")
                if v["severity"] and v["severity"] != f["severity"]:
                    fields["severity"] = v["severity"]
                    fields["verify_note"] = f"{f['severity']} → {v['severity']}: {v['reason']}"
                rejected += v["verdict"] == "rejected"
                unverified += v["verdict"] == "pending"
                self.db.update_finding(rid, f["code"], **fields)
                log({"confirmed": "check", "rejected": "info"}.get(v["verdict"], "warn"),
                    f"{f['code']} {'NOT verified' if v['verdict'] == 'pending' else v['verdict']}: {f['title'][:120]}")
            head = pr_review.must(sc["target"], "rev-parse", "HEAD")
            fixed_n = 0
            for f in fixing:
                v = res["fixed"].get(f["code"])
                ok = bool(v and v["fixed"])        # only the independent verifier can close a finding
                fixed_n += ok
                note = v["reason"] if v else ("the verifier returned no verdict for this fix"
                                              + ("; Kiro claims it is resolved" if f["code"] in rnd.get("claimed_resolved", []) else ""))
                self.db.update_finding(rid, f["code"], status="fixed" if ok else "reopened",
                                       fixed_in=head if ok else None, last_round=r, verify_note=note)
                log("check" if ok else "warn", f"{f['code']} {'fixed' if ok else 'NOT fixed'}: {f['title'][:120]}")
            fix_files = set(rnd.get("files", []))
            for m in res["missed"]:
                m.update(verification="confirmed", verify_note=f"raised by the {res['engine']} verifier",
                         late=bool(r) and (m.get("file") not in fix_files))
            new, _ = self._add_findings(rid, sc, res["missed"], r, ctx, rnd, verified=True)
            rnd["engine"] = res["engine"]
            self._pr_save(rid, ctx)
            return (f"{res['engine']}: {len(items) - rejected - unverified} confirmed, {rejected} rejected"
                    + (f", {unverified} not verified (no verdict)" if unverified else "")
                    + (f", {fixed_n}/{len(fixing)} fixes confirmed" if fixing else "")
                    + (f", {len(new)} missed must-fix finding(s) added" if new else ""))

        if kind == "triage":
            findings = self.db.findings(rid)
            open_now = sum(pr_review.is_blocking(f) for f in findings)
            rnd["open_blocking"] = open_now
            before = ctx["rounds"][r - 1].get("open_blocking") if r else None
            decision, ctx["decision"] = ctx.get("decision"), None
            if decision == "finish":
                action, reason = "finish", "finished by a human"
            else:
                action, reason = pr_review.next_action(r, opts["max_rounds"], open_now, before,
                                                       opts["auto_fix"], human_ready=decision == "fix")
            if action == "wait":
                self._pr_save(rid, ctx)
                self.db.update_step(rid, step["idx"], status="pending", detail=reason)
                self.db.update_run(rid, status="awaiting_review")
                self.db.event(rid, "phase", f"{open_now} open critical/major finding(s). Waiting for your "
                                            "triage: accept what to fix, then Fix or Finish.", step["name"])
                return None
            if action == "fix":
                todo = pr_review.to_fix(findings, auto=opts["auto_fix"] and decision != "fix", sc=sc)
                frozen_open = [f for f in findings if pr_review.is_blocking(f) and pr_review.frozen(sc, f["file"])]
                human_open = [f for f in findings if pr_review.is_blocking(f) and pr_review.human_owned(sc, f["file"])
                              and f["status"] != "accepted"]
                for f, why in [(f, "frozen harness file (answer key): Kiro may not edit it; fix it yourself")
                               for f in frozen_open] + [(f, "story file: a person decides; accept it to have Kiro fix it")
                                                        for f in human_open]:
                    if why not in (f["verify_note"] or ""):
                        self.db.update_finding(rid, f["code"], verify_note=((f["verify_note"] or "") + " | " + why).lstrip(" |"))
                if not todo:
                    left = [f["code"] for f in frozen_open + human_open]
                    action, reason = "finish", (
                        f"{len(left)} must-fix finding(s) ({', '.join(left)}) need a person: "
                        + ("in frozen harness files Kiro may not edit" if frozen_open else "")
                        + (" and " if frozen_open and human_open else "")
                        + ("in story files, which are never fixed automatically" if human_open else "")
                        if left else "nothing accepted to fix")
                else:
                    for f in todo:
                        if f["status"] != "accepted":
                            self.db.update_finding(rid, f["code"], status="accepted", decided_by="auto")
                    self._round(ctx, r + 1)["fixing"] = [f["code"] for f in todo]
                    self._open_round(rid, r + 1)
                    reason = f"round {r + 1}: fixing {', '.join(f['code'] for f in todo)}"
            if action != "fix":
                ctx["stop_reason"], ctx["stop_action"] = reason, action
                for s in self.db.steps(rid):
                    if s["idx"] > step["idx"] and s["name"] != "report" and s["status"] not in ("ok", "skipped"):
                        self.db.update_step(rid, s["idx"], status="skipped", detail=f"skipped: {reason}")
            self._pr_save(rid, ctx)
            return reason

        if kind == "fix":
            findings = {f["code"]: f for f in self.db.findings(rid)}
            todo = [findings[c] for c in rnd.get("fixing", [])]
            if not todo:
                return "skipped: nothing to fix"
            res = pr_review.fix(sc, todo, round_no=r, invoke=self.pr_invoke)
            rnd.update(before=res["before"], commit=res["commit"], files=res["files"])
            for nf in (res["reply"] or {}).get("not_fixed") or []:
                if isinstance(nf, dict) and nf.get("code") in findings:
                    log("warn", f"{nf['code']} not fixed by the agent: {str(nf.get('reason'))[:200]}")
            self._pr_save(rid, ctx)
            return res["detail"]

        if kind == "report":
            return self._pr_finish(rid, ctx.get("stop_reason") or "")

        raise RuntimeError(f"no PR review step {step['name']}")

    def _add_findings(self, rid: str, sc: dict, found: List[dict], r: int, ctx: dict, rnd: dict,
                      verified: bool = False) -> Tuple[List[str], int]:
        """Store new findings. One matching an earlier human decision takes that decision
        (`carried`); one matching a finding already in this run is not added twice (a fixed
        one raised again is reopened)."""
        existing = self.db.findings(rid)
        decided = ctx.get("decided", [])
        fix_files = set(rnd.get("files", []))
        new, carried = [], 0
        for f in found:
            dup = next((e for e in existing if pr_review.same_issue(e, f)), None)
            if dup:
                if dup["status"] == "fixed" and dup["verification"] != "rejected":
                    self.db.update_finding(rid, dup["code"], status="reopened", last_round=r,
                                           verify_note="raised again after it was marked fixed")
                else:
                    self.db.update_finding(rid, dup["code"], last_round=r)
                continue
            prior = next((d for d in decided if pr_review.same_issue(d, f)), None)
            if prior:
                f.update(status=prior["status"], decided_by="carried", decision_note=prior.get("decision_note"),
                         verification="confirmed", verify_note=f"decided in an earlier review ({prior['run_id']})")
                carried += 1
            else:
                f.setdefault("status", "open")
                f.setdefault("verification", "confirmed" if verified else "pending")
                if r and "late" not in f:
                    f["late"] = f.get("file") not in fix_files
            code = self.db.add_finding(rid, sc["repo"], sc["branch"], f, r)
            existing.append({**f, "code": code})
            if not prior:
                new.append(code)
        return new, carried

    def _merge_validator(self, rid: str, sc: dict, found: List[dict], r: int) -> Tuple[int, int]:
        current = {f["fingerprint"] for f in found}
        added = fixed = 0
        head = pr_review.must(sc["target"], "rev-parse", "HEAD")
        for e in self.db.findings(rid):
            if e["source"] == "validator" and e["status"] in pr_review.UNRESOLVED and e["fingerprint"] not in current:
                self.db.update_finding(rid, e["code"], status="fixed", fixed_in=head, last_round=r,
                                       verify_note="the validator stage passes now")
                fixed += 1
        existing = {e["fingerprint"]: e for e in self.db.findings(rid) if e["source"] == "validator"}
        for f in found:
            e = existing.get(f["fingerprint"])
            if e:
                self.db.update_finding(rid, e["code"], last_round=r, detail=f["detail"],
                                       status="reopened" if e["status"] == "fixed" else e["status"])
            else:
                self.db.add_finding(rid, sc["repo"], sc["branch"],
                                    {**f, "verification": "confirmed", "verify_note": "deterministic: validator output",
                                     "status": "open"}, r)
                added += 1
        return added, fixed

    def _pr_finish(self, rid: str, reason: str) -> str:
        ctx = self._pr_ctx(rid)
        findings = self.db.findings(rid)
        v = pr_review.verdict(findings)
        if v == "blocked" and ctx.get("stop_action") == "stalled":
            v = "stalled"
        md = pr_review.report(ctx["pr"], findings, ctx["rounds"], v)
        c = pr_review.counts(findings)
        self.db.update_pr_review(rid, verdict=v, reason=reason or None, counts=c, rounds=ctx["rounds"])
        self.db.update_run(rid, result_json=json.dumps({"verdict": v, "reason": reason, "counts": c, "markdown": md}))
        return (f"{'ready for PR' if v == 'ready' else v}: {c['blocking']} open critical/major, {c['fixed']} fixed, "
                f"{c['minor'] + c['nit']} minor/nit open" + (f" ({reason})" if reason else ""))
