"""PR review: review a change the way a pull-request reviewer would, verify the findings with a
second model, and fix the blocking ones in a bounded number of rounds.

The harness is the brain: every step a PR review runs is here, and Harness Studio
(`harness/studio/runner.py`) only orchestrates, persists (harness-db) and displays it.

Steps (Studio runs them one at a time and checkpoints each):

  * `scope`   (deterministic) the change: `git diff <base>` of the checked-out branch, with or
              without uncommitted work, split by file into chunks so nothing is truncated;
  * `check`   (deterministic) `scripts/validate.sh` on the target repo; every failed stage
              becomes a critical finding (a red CI is always a must-fix);
  * `review`  (Kiro `reviewer`, read-only) `.kiro/prompts/pr_review.md`, structured findings
              with severity critical | major | minor | nit;
  * `verify`  (Claude Code, read-only: Read/Grep/Glob only) `.kiro/prompts/pr_verify.md`,
              confirms or rejects each finding, may add missed critical/major ones, and in
              fix rounds judges whether each fix really resolved its finding;
  * `triage`  (policy here, decisions by a human or auto-accept) what gets fixed;
  * `fix`     (Kiro `builder`) `.kiro/prompts/pr_fix.md`, fixes only the accepted findings,
              only in the files the change already touches (plus tests), one commit per round.

No endless loop (decided 2026-12-10):

  * at most MAX_FIX_ROUNDS (2) fix rounds, then the remaining findings go to the human;
  * fix rounds re-review only the fix diff and the findings that were being fixed; a new
    finding outside the fix diff is recorded as `late` and never blocks;
  * every finding has a fingerprint; a human decision (won't fix, false positive, deferred)
    is passed to later reviews as settled and re-applied when the same issue is raised again;
  * a round that does not reduce the open critical/major count stops the loop (`stalled`);
  * only verified critical and major findings block "ready for PR".
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from types import SimpleNamespace
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness", "drivers"))
sys.path.insert(0, os.path.join(ROOT, "harness"))

import prompts  # noqa: E402

PROMPTS_DIR = os.path.join(ROOT, ".kiro", "prompts")
VALIDATOR = os.path.join(ROOT, "scripts", "validate.sh").replace(os.sep, "/")

REPOS: Dict[str, str] = {
    "planning": ROOT,
    "project-mep-AWS-Infrastructure": os.path.join(ROOT, "project-mep-AWS-Infrastructure"),
    "project-mep-AWS-Code": os.path.join(ROOT, "project-mep-AWS-Code"),
}

SEVERITIES = ("critical", "major", "minor", "nit")
BLOCKING = frozenset({"critical", "major"})
CATEGORIES = ("correctness", "security", "reliability", "tests", "infrastructure", "performance",
              "maintainability", "documentation", "acceptance", "validator")
def _env_num(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, "") or default)
    except ValueError:
        return default


MAX_FIX_ROUNDS = max(0, min(3, int(_env_num("PR_REVIEW_MAX_ROUNDS", 2))))
CHUNK_CHARS = int(_env_num("PR_REVIEW_CHUNK_CHARS", 45000))
FILE_CAP = 30_000            # one file's diff larger than this is cut; the agent reads the file
VERIFY_TIMEOUT = _env_num("PR_VERIFY_TIMEOUT", 1800)

# Generated or vendored paths: listed by name, never sent as diff text.
GENERATED = re.compile(r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|cdk\.out/|node_modules/|"
                       r"coverage/|dist/|\.harness-runs/)|\.snap$|\.min\.(js|css)$")
TEST_PATH = re.compile(r"(^|/)(test|tests|__tests__)/|\.(test|spec)\.[cm]?[jt]sx?$|(^|/)fixtures/")

# Statuses a finding can have. `open` and `accepted` are unresolved.
UNRESOLVED = frozenset({"open", "accepted", "reopened"})
DECIDED = frozenset({"wont_fix", "false_positive", "deferred"})

Invoker = Callable[..., str]
Verifier = Callable[..., Tuple[str, Dict[str, Any]]]


class PRReviewError(RuntimeError):
    pass


# --- git ------------------------------------------------------------------------------------

def git(target: str, *args: str) -> Tuple[int, str]:
    r = subprocess.run(["git", "-C", target, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + (r.stderr if r.returncode else "")).rstrip("\n")


def must(target: str, *args: str) -> str:
    code, out = git(target, *args)
    if code != 0:
        raise PRReviewError(f"git {' '.join(args)} failed in {target}: {out.strip()[:400]}")
    return out.strip()


def changed_paths(target: str) -> List[str]:
    """Uncommitted paths (tracked and untracked) from `git status`."""
    r = subprocess.run(["git", "-C", target, "status", "--porcelain", "-uall"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:                      # never read a failing git as a clean tree
        raise PRReviewError(f"git status failed in {target}: {r.stderr.strip()[:300]}")
    out = r.stdout
    paths = []
    for line in out.splitlines():
        if not line.strip():
            continue
        p = line[3:].strip().strip('"')
        p = p.split(" -> ", 1)[1] if " -> " in p else p
        if target == ROOT and p in ("project-mep-AWS-Infrastructure", "project-mep-AWS-Code"):
            continue                       # submodule pointer moves are not the parent's work
        paths.append(p)
    return paths


def resolve_repo(repo: str) -> str:
    target = REPOS.get(repo)
    if not target:
        raise PRReviewError(f"unknown repository {repo!r}; one of {', '.join(REPOS)}")
    if not os.path.exists(os.path.join(target, ".git")):
        raise PRReviewError(f"{repo} is not checked out (git submodule update --init)")
    return target


def current_branch(target: str) -> str:
    return must(target, "rev-parse", "--abbrev-ref", "HEAD")


def suggest_base(target: str) -> Dict[str, str]:
    """Where the branch forked from the mainline: merge-base with origin/main (or main,
    origin/master, master). On the mainline itself that is HEAD, so only uncommitted work
    is reviewed unless a base is given."""
    for ref in ("origin/main", "main", "origin/master", "master"):
        if git(target, "rev-parse", "--verify", "--quiet", ref)[0] != 0:
            continue
        code, mb = git(target, "merge-base", "HEAD", ref)
        if code == 0 and mb.strip():
            return {"name": ref, "sha": mb.strip()}
    return {"name": "HEAD", "sha": must(target, "rev-parse", "HEAD")}


def target_info(repo: str) -> dict:
    """What the Studio start form shows for one repository."""
    try:
        target = resolve_repo(repo)
    except PRReviewError as e:
        return {"repo": repo, "ok": False, "error": str(e)}
    branch = current_branch(target)
    base = suggest_base(target)
    dirty = changed_paths(target)
    code, ahead = git(target, "rev-list", "--count", f"{base['sha']}..HEAD") if base["sha"] else (0, "0")
    ahead = ahead.strip() if code == 0 and ahead.strip().isdigit() else "0"
    return {"repo": repo, "ok": True, "branch": branch, "head": must(target, "rev-parse", "HEAD"),
            "base": base, "ahead": int(ahead or 0), "dirty": dirty[:50], "dirty_count": len(dirty),
            "on_mainline": branch in ("main", "master", "HEAD"),
            "story": story_from_branch(branch)}


def story_from_branch(branch: str) -> Optional[str]:
    m = re.search(r"\b(F\d\d-S\d\d)\b", branch or "", re.I)
    return m.group(1).upper() if m else None


# --- scope ----------------------------------------------------------------------------------

def _split_files(diff: str) -> List[Tuple[str, str]]:
    """`git diff` output split per file: [(path, section)]."""
    out: List[Tuple[str, str]] = []
    for sec in re.split(r"(?m)^(?=diff --git )", diff):
        if not sec.strip():
            continue
        m = re.match(r"diff --git a/(.+?) b/(.+)$", sec.splitlines()[0])
        out.append(((m.group(2) if m else "?").strip().strip('"'), sec))
    return out


def _pack(sections: Iterable[Tuple[str, str]], cap: int = CHUNK_CHARS) -> List[str]:
    chunks: List[str] = []
    cur = ""
    for path, sec in sections:
        if len(sec) > FILE_CAP:
            sec = (sec[:FILE_CAP] + f"\n[diff of {path} cut at {FILE_CAP:,} characters: read the "
                   "file itself for the rest]\n")
        if cur and len(cur) + len(sec) > cap:
            chunks.append(cur)
            cur = ""
        cur += sec if sec.endswith("\n") else sec + "\n"
    if cur:
        chunks.append(cur)
    return chunks


def collect(target: str, base: str, head: Optional[str] = None, include_uncommitted: bool = True,
            cap: int = CHUNK_CHARS) -> dict:
    """The change from `base` to `head` (a commit) or to the working tree (head None and
    include_uncommitted), with untracked files as new-file sections."""
    rng = [base, head] if head else ([base] if include_uncommitted else [base, "HEAD"])
    q = ("-c", "core.quotepath=off")          # real (non-ASCII) paths, not "\303\251" escapes
    diff = must(target, *q, "diff", "--no-color", "--find-renames", *rng)
    names = must(target, *q, "diff", "--name-status", "--find-renames", *rng)
    files = []
    for line in names.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            files.append({"status": parts[0][:1], "path": parts[-1]})
    sections = _split_files(diff)
    if include_uncommitted and not head:
        _, untracked = git(target, *q, "ls-files", "--others", "--exclude-standard")
        for rel in [u for u in untracked.splitlines() if u.strip()]:
            files.append({"status": "A", "path": rel})
            if GENERATED.search(rel):
                continue
            try:
                with open(os.path.join(target, rel), encoding="utf-8", errors="replace") as fh:
                    body = fh.read()
            except OSError:
                body = "(unreadable)"
            sections.append((rel, f"diff --git a/{rel} b/{rel}\nnew file (untracked)\n+++ b/{rel}\n"
                                  + "".join(f"+{ln}\n" for ln in body.splitlines())))
    skipped = sorted({p for p, _ in sections if GENERATED.search(p)})
    kept = [(p, s) for p, s in sections if not GENERATED.search(p)]
    return {"files": files, "skipped": skipped, "chunks": _pack(kept, cap),
            "stat": git(target, "diff", "--stat", *rng)[1]}


def scope(repo: str, base: Optional[str] = None, include_uncommitted: bool = True) -> dict:
    """Step `scope`: what will be reviewed. Raises when there is nothing to review."""
    target = resolve_repo(repo)
    branch = current_branch(target)
    if branch == "HEAD":
        raise PRReviewError(f"{repo} is on a detached HEAD; check out the branch to review")
    if base and base.strip().startswith("-"):
        raise PRReviewError(f"`{base}` is not a branch, tag or commit")
    if base:
        base_name, base_sha = base, must(target, "rev-parse", "--verify", f"{base}^{{commit}}")
    else:
        sug = suggest_base(target)
        base_name, base_sha = sug["name"], sug["sha"]
    head = must(target, "rev-parse", "HEAD")
    change = collect(target, base_sha, None, include_uncommitted)
    if not change["files"]:
        raise PRReviewError(f"no changes between {base_name} ({base_sha[:10]}) and "
                            f"{'the working tree' if include_uncommitted else branch} in {repo}")
    return {"repo": repo, "target": target, "branch": branch, "base_name": base_name, "base": base_sha,
            "head": head, "include_uncommitted": include_uncommitted, "story": story_from_branch(branch),
            "files": change["files"], "skipped": change["skipped"], "stat": change["stat"],
            "chunks": len(change["chunks"]), "dirty": changed_paths(target),
            "mixed": mixed_scope(repo, target, base_sha, story_from_branch(branch), change["files"])}


def change_chunks(sc: dict) -> List[str]:
    """The diff chunks of the original change (recomputed from git: not stored in the db)."""
    head = None if sc["include_uncommitted"] else sc["head"]
    return collect(sc["target"], sc["base"], head, sc["include_uncommitted"])["chunks"]


# --- findings -------------------------------------------------------------------------------

def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def _path(p: Optional[str]) -> Optional[str]:
    """Repo-relative path: forward slashes, no leading `./` (but `.kiro/...` keeps its dot)."""
    p = (p or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p or None


GENERIC_ANCHOR = 20        # anchors shorter than this (normalized) are too common to identify an issue


def fingerprint(f: dict) -> str:
    """Stable across rounds and line shifts: file + category + the quoted code (or the title).
    A short, generic anchor (`pass`, `return None`, `}`) also takes the title, so two issues on
    look-alike lines in one file stay apart."""
    anchor = _norm(f.get("anchor") or "")
    ident = anchor if len(anchor) >= GENERIC_ANCHOR else "|".join([anchor, _norm(f.get("title") or "")])
    key = "|".join([_path(f.get("file")) or "", f.get("category") or "", ident])
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def same_issue(a: dict, b: dict) -> bool:
    if a.get("fingerprint") and a.get("fingerprint") == b.get("fingerprint"):
        return True
    if (a.get("file") or "") != (b.get("file") or ""):
        return False
    an, bn = _norm(a.get("anchor", "")), _norm(b.get("anchor", ""))
    if an and bn:
        if an != bn or (a.get("category") or "") != (b.get("category") or ""):
            return False
        if len(an) >= GENERIC_ANCHOR:
            return True
        # a generic anchor alone proves nothing: the titles must agree as well
        return difflib.SequenceMatcher(None, _norm(a.get("title", "")), _norm(b.get("title", ""))).ratio() >= 0.6
    return difflib.SequenceMatcher(None, _norm(a.get("title", "")), _norm(b.get("title", ""))).ratio() >= 0.8


def normalize(raw: dict, source: str) -> dict:
    sev = _norm(raw.get("severity", ""))
    if sev not in SEVERITIES:
        if sev.startswith("crit") or sev in ("p0", "blocker-critical"):
            sev = "critical"
        elif sev in ("medium", "low", "should fix", "should-fix", "moderate", "warning"):
            sev = "minor"
        elif sev in ("info", "trivial", "style", "nitpick", "suggestion"):
            sev = "nit"
        else:                                  # unknown, blocker, high, error, p1 ...: never downgrade
            sev = "major"
    cat = _norm(raw.get("category", "")) or "correctness"
    try:
        line = int(raw.get("line")) if raw.get("line") not in (None, "") else None
    except (TypeError, ValueError):
        line = None
    f = {"severity": sev, "category": cat if cat in CATEGORIES else "correctness",
         "file": _path(raw.get("file")), "line": line,
         "anchor": (raw.get("anchor") or "").strip()[:400], "title": (raw.get("title") or "").strip()[:300],
         "detail": (raw.get("detail") or "").strip()[:4000],
         "suggestion": (raw.get("suggestion") or "").strip()[:4000], "source": source}
    f["fingerprint"] = fingerprint(f)
    return f


def dedupe(findings: List[dict]) -> List[dict]:
    out: List[dict] = []
    for f in findings:
        dup = next((o for o in out if same_issue(o, f)), None)
        if dup is None:
            out.append(f)
        elif SEVERITIES.index(f["severity"]) < SEVERITIES.index(dup["severity"]):
            dup["severity"] = f["severity"]
    return out


def format_decided(decided: List[dict]) -> str:
    rows = [f"- [{d['status'].replace('_', ' ')}] {d.get('file') or '(general)'}: {d.get('title')}"
            + (f" — {d['decision_note']}" if d.get("decision_note") else "") for d in decided]
    return "\n".join(rows) if rows else "(none)"


def brief(findings: List[dict]) -> str:
    """Findings as the compact JSON agents get (ids, location, what, why, how to fix)."""
    keys = ("code", "severity", "category", "file", "line", "anchor", "title", "detail", "suggestion")
    return json.dumps([{k: f.get(k) for k in keys} for f in findings], indent=2, ensure_ascii=False)


# --- agents ---------------------------------------------------------------------------------

def preamble(sc: dict) -> str:
    rel = os.path.relpath(sc["target"], ROOT).replace(os.sep, "/")
    where = ("the PARENT planning repository (repository root)" if rel == "." else
             f"the submodule `{rel}/`. Paths in the diff are relative to `{rel}/`: read them as "
             f"`{rel}/<path>`")
    return (f"<<<HARNESS CONTEXT>>>\nPR review of branch {sc['branch']} in {where}.\n"
            f"Base: {sc['base_name']} @ {sc['base'][:10]}.\n"
            "Follow .kiro/steering/project-context.md and .kiro/steering/engineering-standards.md.\n"
            "<<<END HARNESS CONTEXT>>>\n\n")


def _kiro(invoke: Optional[Invoker]) -> Invoker:
    if invoke is not None:
        return invoke
    from agents import invoke_kiro  # noqa: E402
    return invoke_kiro


def repair_json(text: str) -> str:
    """Fix the structural slips models make in long JSON: trailing commas, a stray closing
    bracket (`}]]`), missing closers at the end. Strings are left untouched."""
    out: List[str] = []
    stack: List[str] = []
    in_str = esc = False
    pairs = {"}": "{", "]": "["}
    for ch in text:
        if in_str:
            out.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            if not stack or stack[-1] != pairs[ch]:
                continue                       # a closer with nothing to close: drop it
            stack.pop()
        out.append(ch)
    if in_str:
        out.append('"')
    out.extend("}" if o == "{" else "]" for o in reversed(stack))
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def _parse(block: str) -> dict:
    block = re.sub(r"^```(?:json)?\s*|\s*```$", "", block.strip())
    try:
        data = json.loads(block)
    except json.JSONDecodeError:
        data = json.loads(repair_json(block))  # raises JSONDecodeError when it cannot be repaired
    if not isinstance(data, dict):
        raise json.JSONDecodeError("not a JSON object", block, 0)
    return data


def _json_block(reply: str, marker: str, template: str,
                reask: Optional[Callable[[str], str]] = None) -> dict:
    """The envelope's JSON object. Malformed JSON is repaired when the slip is structural;
    otherwise, with `reask`, the agent is asked once to send the same content again as valid
    JSON (a short turn: no tools, no re-review)."""
    block = prompts.extract(reply, marker)
    if block is None and reask is None:
        raise PRReviewError(f"{template} reply had no <<<{marker}>>> envelope")
    err = "no envelope"
    if block is not None:
        try:
            return _parse(block)
        except json.JSONDecodeError as e:
            err = str(e)
    if reask is None:
        raise PRReviewError(f"{template} reply's <<<{marker}>>> block is not valid JSON: {err}")
    again = reask(f"Your previous reply could not be parsed ({err}). Do not review again and do not use any "
                  f"tool. Send the SAME content once more as one valid JSON object, inside <<<{marker}>>> and "
                  f"<<<END {marker}>>>, and nothing else. Your previous reply was:\n\n{(block or reply)[-60000:]}")
    block2 = prompts.extract(again, marker)
    try:
        if block2 is None:
            raise json.JSONDecodeError("no envelope", again or "", 0)
        return _parse(block2)
    except json.JSONDecodeError as e:
        raise PRReviewError(f"{template} reply's <<<{marker}>>> block is not valid JSON, also after asking "
                            f"again: {err}; then {e}") from e


def review(sc: dict, *, mode: str, chunks: List[str], validator: str, decided: List[dict],
           open_findings: Optional[List[dict]] = None, invoke: Optional[Invoker] = None,
           step: str = "review", done: Optional[Dict[str, dict]] = None,
           on_part: Optional[Callable[[str, dict], None]] = None) -> dict:
    """Step `review` (mode `full`) or `review_<n>` (mode `recheck`): one read-only Kiro turn
    per diff chunk. Returns {"findings": [...], "resolved": [codes], "summary": str}.

    `done` holds parts already reviewed (key: part number, value: {"hash", "data"}); a part
    whose diff is unchanged is not sent again, so a resume continues at the part that failed.
    `on_part(key, value)` is called after each part so the caller can checkpoint it."""
    done = done if done is not None else {}
    ask = _kiro(invoke)
    found: List[dict] = []
    resolved: set = set()
    summaries: List[str] = []
    chunks = chunks or ["(no diff text: every changed file is generated)"]
    for i, chunk in enumerate(chunks, 1):
        rendered = prompts.render(
            PROMPTS_DIR, "pr_review", mode=mode, base_ref=f"{sc['base_name']} @ {sc['base'][:10]}",
            change=(f"Part {i} of {len(chunks)}.\n\n" if len(chunks) > 1 else "") + chunk,
            validator=validator or "(not run)", decided=format_decided(decided),
            open_findings=brief(open_findings or []) if mode == "recheck" else "(none: full review)")
        key, digest = str(i), hashlib.sha1(chunk.encode("utf-8")).hexdigest()[:16]
        if done.get(key, {}).get("hash") == digest:
            data = done[key]["data"]
        else:
            params = {"repo": sc["repo"], "mode": mode, "part": f"{i}/{len(chunks)}"}
            reply = ask(preamble(sc) + rendered.text, agent="reviewer", step=step, template="pr_review",
                        params=params)
            data = _json_block(reply, "FINDINGS", "pr_review", reask=lambda text: ask(
                text, agent="reviewer", step=step, template="pr_review", params={**params, "reask": "json"}))
            done[key] = {"hash": digest, "data": data}
            if on_part:
                on_part(key, done[key])
        found += [normalize(f, "kiro") for f in data.get("findings") or [] if isinstance(f, dict)]
        resolved |= {str(c) for c in data.get("resolved") or []}
        if data.get("summary"):
            summaries.append(str(data["summary"]))
    return {"findings": dedupe(found), "resolved": sorted(resolved), "summary": " ".join(summaries)}


def find_claude() -> Optional[str]:
    return shutil.which(os.getenv("CLAUDE_CLI_PATH", "claude"))


def invoke_claude(prompt: str, cwd: str, *,
                  on_process: Optional[Callable[[Optional[subprocess.Popen]], None]] = None
                  ) -> Tuple[str, Dict[str, Any]]:
    """One read-only Claude Code turn: only Read, Grep and Glob exist in the session, no MCP
    servers, no saved session. The prompt goes on stdin (no command-line length limit).
    Returns (reply text, usage with input_tokens/output_tokens when reported)."""
    exe = find_claude()
    if not exe:
        raise PRReviewError("the Claude Code CLI (`claude`) is not on PATH; install it and sign in, "
                            "or set PR_REVIEW_VERIFIER=kiro to verify with the Kiro reviewer")
    cmd = [exe, "-p", "--output-format", "json", "--tools", "Read,Grep,Glob",
           "--permission-mode", "dontAsk", "--strict-mcp-config", "--no-session-persistence"]
    if os.getenv("PR_VERIFY_MODEL"):
        cmd += ["--model", os.environ["PR_VERIFY_MODEL"]]
    flags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0  # type: ignore[attr-defined]
    proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                            creationflags=flags, start_new_session=(os.name != "nt"))
    if on_process:
        on_process(proc)
    try:
        out, err = proc.communicate(prompt, timeout=VERIFY_TIMEOUT or None)
    except subprocess.TimeoutExpired:
        import run_plan_build as rpb  # noqa: E402
        rpb.kill_tree(proc)                    # the whole tree: claude spawns tool processes
        proc.communicate()
        raise PRReviewError(f"claude verify exceeded {VERIFY_TIMEOUT:.0f}s (PR_VERIFY_TIMEOUT)")
    finally:
        if on_process:
            on_process(None)
    if proc.returncode != 0 and not out.strip():
        raise PRReviewError(f"claude exited {proc.returncode}: {err.strip()[-800:]}")
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return out, {}
    if not isinstance(data, dict):
        return out, {}
    if data.get("is_error"):
        raise PRReviewError(f"claude reported an error: {str(data.get('result'))[:800]}")
    u = data.get("usage") or {}
    usage = {"input_tokens": int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0))
             + int(u.get("cache_creation_input_tokens", 0)),
             "output_tokens": int(u.get("output_tokens", 0)), "cost_usd": data.get("total_cost_usd")}
    return str(data.get("result") or ""), usage


def kiro_verifier(invoke: Optional[Invoker] = None) -> Verifier:
    """Fallback (PR_REVIEW_VERIFIER=kiro): the Kiro reviewer runs the verify prompt."""
    ask = _kiro(invoke)

    def run(prompt: str, cwd: str, **_: Any) -> Tuple[str, Dict[str, Any]]:
        return ask(prompt, agent="reviewer", step="verify", template="pr_verify", params={}), {}
    return run


def verify(sc: dict, *, mode: str, chunks: List[str], findings: List[dict], fixes: List[dict],
           verifier: Optional[Verifier] = None, **verifier_kw: Any) -> dict:
    """Step `verify`: a second, skeptical model checks the findings (and, in fix rounds,
    the fixes). Returns {"verdicts": {code: {...}}, "fixed": {code: {...}}, "missed": [...],
    "usage": {...}, "engine": str}."""
    if verifier is None:
        verifier = kiro_verifier() if os.getenv("PR_REVIEW_VERIFIER", "claude") == "kiro" else invoke_claude
    engine = "kiro" if os.getenv("PR_REVIEW_VERIFIER", "claude") == "kiro" else "claude"
    change = "\n".join(chunks)
    if len(change) > CHUNK_CHARS * 2:
        change = change[:CHUNK_CHARS * 2] + "\n[diff cut here: read the changed files themselves]\n"
    rendered = prompts.render(PROMPTS_DIR, "pr_verify", mode=mode,
                              base_ref=f"{sc['base_name']} @ {sc['base'][:10]}", change=change or "(none)",
                              findings=brief(findings), fixes=brief(fixes) if fixes else "(none)")
    cwd = sc["target"]
    reply, usage = verifier(rendered.text, cwd, **verifier_kw)
    data = _json_block(reply, "VERDICTS", "pr_verify")
    verdicts = {}
    for v in data.get("verdicts") or []:
        if isinstance(v, dict) and v.get("code"):
            sev = _norm(v.get("severity", ""))
            verdicts[str(v["code"])] = {"verdict": "rejected" if _norm(v.get("verdict", "")) == "rejected"
                                        else "confirmed", "severity": sev if sev in SEVERITIES else None,
                                        "reason": str(v.get("reason") or "")[:2000]}
    fixed = {}
    for v in data.get("fixes") or []:
        if isinstance(v, dict) and v.get("code"):
            fixed[str(v["code"])] = {"fixed": _norm(v.get("verdict", "")) == "fixed",
                                     "reason": str(v.get("reason") or "")[:2000]}
    missed = [normalize(f, engine) for f in data.get("missed") or [] if isinstance(f, dict)]
    missed = [f for f in missed if f["severity"] in BLOCKING]        # verifier adds only must-fix items
    return {"verdicts": verdicts, "fixed": fixed, "missed": dedupe(missed), "usage": usage, "engine": engine}


def answer_key() -> List[str]:
    """Frozen harness paths (harness/answer-key.txt): the guard hook blocks Kiro from editing them."""
    try:
        with open(os.path.join(ROOT, "harness", "answer-key.txt"), encoding="utf-8") as fh:
            return [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
    except OSError:
        return []


def frozen(sc: dict, path: Optional[str]) -> bool:
    """True when `path` (relative to the reviewed repo) is in the answer key, so only a person
    can fix it. The answer key names parent-repository paths."""
    if not path:
        return False
    rel = os.path.relpath(os.path.join(sc["target"], path), ROOT).replace(os.sep, "/")
    return any(rel == k.rstrip("/") or (k.endswith("/") and rel.startswith(k)) for k in answer_key())


def allowed_files(sc: dict) -> List[str]:
    return sorted({f["path"] for f in sc["files"] if f["status"] != "D"})


def fix(sc: dict, accepted: List[dict], *, round_no: int, invoke: Optional[Invoker] = None) -> dict:
    """Step `fix_<n>`: the Kiro builder fixes the accepted findings and commits once.
    Deterministic checks: the tree was clean before, a commit was made (or nothing could be
    fixed), the commit touches only the change's own files or tests, nothing is left over."""
    target = sc["target"]
    left = changed_paths(target)
    if left:
        raise PRReviewError("the working tree has uncommitted changes, so a fix commit could mix them with "
                            "the fixes. Commit or stash them, then resume: " + ", ".join(left[:10]))
    if current_branch(target) != sc["branch"]:
        raise PRReviewError(f"{sc['repo']} is no longer on {sc['branch']}; check it out and resume")
    if sc["branch"] in ("main", "master"):
        raise PRReviewError(f"refusing to commit fixes on {sc['branch']}; review a working branch")
    ask = _kiro(invoke)
    allowed = allowed_files(sc)
    label = re.sub(r"[^\w./-]", "", sc.get("story") or sc["branch"].split("/")[-1][:40]) or "pr"
    rendered = prompts.render(PROMPTS_DIR, "pr_fix", findings=brief(accepted), allowed="\n".join(
        f"- {p}" for p in allowed) or "(none)", commit_subject=f"{label}: address PR review round {round_no}",
        base_ref=f"{sc['base_name']} @ {sc['base'][:10]}")
    before = must(target, "rev-parse", "HEAD")
    reply = ask(preamble(sc) + rendered.text, agent="builder", step=f"fix_{round_no}", template="pr_fix",
                params={"repo": sc["repo"], "round": str(round_no), "findings": ",".join(f["code"] for f in accepted)})
    after = must(target, "rev-parse", "HEAD")
    data = {}
    try:
        data = _json_block(reply, "FIXES", "pr_fix")
    except PRReviewError:
        pass                                   # git is the truth; the report is only informative
    left = changed_paths(target)
    if after == before:
        if left:
            raise PRReviewError("the fix agent made no commit but left these files changed: " + ", ".join(left[:10]))
        return {"commit": None, "before": before, "files": [], "reply": data,
                "detail": "no commit: the agent changed nothing"}
    if must(target, "rev-list", "--count", f"{before}..{after}") == "0" or \
            git(target, "merge-base", "--is-ancestor", before, after)[0] != 0:
        raise PRReviewError(f"HEAD moved to {after[:10]}, which does not descend from {before[:10]}: "
                            "the agent rewrote history")
    files = [p for p in must(target, "diff", "--name-only", before, after).splitlines() if p.strip()]
    outside = [p for p in files if p not in allowed and not TEST_PATH.search(p)]
    if outside:
        raise PRReviewError(f"the fix commit {after[:10]} changed files outside the PR's change and its tests: "
                            + ", ".join(outside[:10]) + f". Inspect it (git show {after[:10]}); keep it and finish "
                            f"the review yourself, or undo it (git reset --keep {before[:10]}) and resume.")
    if left:
        raise PRReviewError(f"the fix agent committed {after[:10]} but left these files changed: " + ", ".join(left[:10]))
    return {"commit": after, "before": before, "files": files, "reply": data,
            "detail": f"committed {after[:10]}: {len(files)} file(s)"}


# --- validator ------------------------------------------------------------------------------

def run_check(sc: dict, *, on_output=None, on_process=None) -> Tuple[bool, str, List[dict]]:
    """Step `check`: `scripts/validate.sh` on the target repo (the same gate CI runs). Every
    failed stage becomes a critical `validator` finding (fingerprint per stage)."""
    import run_plan_build as rpb  # noqa: E402
    env = {"HARNESS_TARGET_REPO": sc["target"], "VALIDATE_BASE_REF": sc["base"]}
    lines: List[str] = []

    def keep(line: str) -> None:
        lines.append(line)
        if on_output:
            on_output(line)

    ctx = SimpleNamespace(validator=VALIDATOR, on_output=keep, on_process=on_process)
    ok, detail = rpb.run_validator("pr check", expect_zero=True, runs=1, pbc=ctx, env=env)  # type: ignore[arg-type]
    if detail.startswith("skipped"):
        return True, detail, None              # None: not run, so earlier validator findings stand
    found = validator_findings("\n".join(lines))
    if not ok and not found:
        # Failed outside a stage (setup error, timeout, crash): still a red CI, still critical.
        tail = "\n".join(lines[-40:]) or detail[-2000:]
        f = {"severity": "critical", "category": "validator", "file": None, "line": None,
             "anchor": "validate:run", "title": "The validator fails before or outside its stages",
             "detail": f"`scripts/validate.sh` exited non-zero without a failed stage; CI will fail.\n\n{tail}"[:4000],
             "suggestion": "Read the output and make the validator run to the end.", "source": "validator"}
        f["fingerprint"] = fingerprint(f)
        found = [f]
    return ok, ("validator passed" if ok else "validator failed"), found


def validator_findings(output: str) -> List[dict]:
    findings = []
    stage: Optional[str] = None
    sections: Dict[str, List[str]] = {}
    for line in output.splitlines():
        m = re.match(r"== validate: (\S+) ==", line)
        if m:
            stage = m.group(1)
            sections[stage] = []
            continue
        if stage:
            sections[stage].append(line)
    for name, body in sections.items():
        if any(re.match(rf"\s+{re.escape(name)} FAILED\s*$", ln) for ln in body):
            tail = "\n".join(body[-40:])
            f = {"severity": "critical", "category": "validator", "file": None, "line": None,
                 "anchor": f"validate:{name}", "title": f"Validator stage `{name}` fails",
                 "detail": f"`scripts/validate.sh` stage `{name}` failed; CI will fail.\n\n{tail}"[:4000],
                 "suggestion": f"Make the `{name}` stage pass (see the output).", "source": "validator"}
            f["fingerprint"] = fingerprint(f)
            findings.append(f)
    return findings


# --- policy: when to stop -------------------------------------------------------------------

def is_blocking(f: dict) -> bool:
    """Counts against 'ready for PR': unresolved, critical or major, not rejected by the
    verifier, and not a late finding outside a fix diff."""
    return (f.get("status") in UNRESOLVED and f.get("severity") in BLOCKING
            and f.get("verification") != "rejected" and not f.get("late"))


STORY_FILE = re.compile(r"^user-stories/features/[^/]+/stories/[^/]+\.md$")


def human_owned(sc: Optional[dict], path: Optional[str]) -> bool:
    """Story files record human decisions (status, approvals, gates): a finding there is never
    fixed automatically, only when a person accepts it."""
    return bool(sc and path and sc.get("repo") == "planning" and STORY_FILE.match(path))


HARNESS_PATH = re.compile(r"^(harness/|\.kiro/|HARNESS\.md$)")
STORY_ID = re.compile(r"\b(F\d\d-S\d\d)\b", re.I)


def change_group(repo: str, path: str) -> str:
    """What a changed planning-repository file belongs to: the harness, one story's record, a
    submodule pointer, or other planning work. Code repositories are one group."""
    if repo != "planning":
        return "code"
    if HARNESS_PATH.match(path):
        return "harness"
    if STORY_FILE.match(path):
        m = STORY_ID.search(path)
        return f"story {m.group(1).upper()}" if m else "planning"
    if path.startswith("project-mep-"):
        return "submodule pointer"
    return "planning"


def mixed_scope(repo: str, target: str, base: str, story: Optional[str], files: List[dict]) -> Optional[dict]:
    """None when the change is one piece of work; otherwise the groups it mixes, each with its
    files and the commits that touch them, so a person can split the branch. A story branch
    may carry its own story's record."""
    groups: Dict[str, List[str]] = {}
    for f in files:
        g = change_group(repo, f["path"])
        if story and g == f"story {story}":
            continue
        groups.setdefault(g, []).append(f["path"])
    if len(groups) < 2:
        return None
    out = {}
    for g, paths in groups.items():
        log_ = git(target, "log", "--format=%h %s", f"{base}..HEAD", "--", *paths)[1]
        out[g] = {"files": paths, "commits": [line for line in log_.splitlines() if line.strip()][:20]}
    return {"groups": out, "keep": suggest_keep(branch_name(target), out),
            "note": (f"this change mixes {len(out)} pieces of work ({', '.join(out)}); a pull request should carry "
                     "one. Split the branch so each piece has its own PR. Review-only still works; fix rounds are "
                     "refused, so Kiro does not commit more onto the mixed branch")}


def branch_name(target: str) -> str:
    return git(target, "rev-parse", "--abbrev-ref", "HEAD")[1].strip()


def suggest_keep(branch: str, groups: Dict[str, Any]) -> str:
    """The piece of work the branch is named for stays; otherwise the largest one."""
    if branch.startswith("harness/") and "harness" in groups:
        return "harness"
    sid = story_from_branch(branch)
    if sid and f"story {sid}" in groups:
        return f"story {sid}"
    return max(groups, key=lambda g: len(groups[g]["files"]))


def split_branch_for(group: str, branch: str) -> str:
    """Where a moved piece of work goes: a story record to `record/<story>` (the branch Studio
    approval uses), anything else to `split/<group>-from-<branch>`."""
    if group.startswith("story "):
        return f"record/{group.split(' ', 1)[1]}"
    return "split/" + re.sub(r"[^\w.-]+", "-", f"{group}-from-{branch}").strip("-")


def _exists(target: str, rev: str, path: str) -> bool:
    return git(target, "cat-file", "-e", f"{rev}:{path}")[0] == 0


def _take(wt: str, rev: str, paths: List[str]) -> None:
    """Make `paths` in worktree `wt` what they are at `rev` (deleted if absent there), staged."""
    for p in paths:
        if _exists(wt, rev, p):
            must(wt, "checkout", rev, "--", p)
        else:
            must(wt, "rm", "-q", "--ignore-unmatch", "--", p)


def split(repo: str, base: str, keep: str, versions: Optional[Dict[str, str]] = None) -> List[dict]:
    """Split a mixed branch without rewriting history: each piece of work other than `keep`
    gets its own branch from `base` with one commit carrying its files (as they are at HEAD, or
    at the commit chosen in `versions[group]`), and one commit on this branch puts those files
    back as they are at `base`. The pull request of this branch then carries only `keep`."""
    target = resolve_repo(repo)
    branch = current_branch(target)
    if branch in ("HEAD", "main", "master"):
        raise PRReviewError(f"{repo} is on {branch}; check out the branch to split")
    dirty = changed_paths(target)
    if dirty:
        raise PRReviewError("commit or stash your uncommitted changes first: " + ", ".join(dirty[:5]))
    base_sha = must(target, "rev-parse", "--verify", f"{base}^{{commit}}")
    change = collect(target, base_sha, None, False)
    mixed = mixed_scope(repo, target, base_sha, story_from_branch(branch), change["files"])
    if not mixed:
        raise PRReviewError(f"{branch} carries one piece of work; nothing to split")
    if keep not in mixed["groups"]:
        raise PRReviewError(f"`{keep}` is not one of: {', '.join(mixed['groups'])}")
    versions = versions or {}
    head = must(target, "rev-parse", "HEAD")
    moves = []
    for g, v in mixed["groups"].items():
        if g == keep:
            continue
        rev = (versions.get(g) or "HEAD").strip()
        if rev.startswith("-"):
            raise PRReviewError(f"`{rev}` is not a commit")
        rev = must(target, "rev-parse", "--verify", f"{rev}^{{commit}}")
        if git(target, "merge-base", "--is-ancestor", rev, head)[0] != 0 or \
                git(target, "merge-base", "--is-ancestor", base_sha, rev)[0] != 0:
            raise PRReviewError(f"{rev[:10]} is not a commit of {branch} after {base}")
        dest = split_branch_for(g, branch)
        if dest == branch:
            raise PRReviewError(f"{g} would move to {dest}, the branch being split")
        moves.append({"group": g, "files": v["files"], "rev": rev, "branch": dest, "commits": v["commits"]})
    # 1. every moved piece onto its own branch (temporary worktrees: this checkout is untouched)
    import tempfile
    for m in moves:
        exists = git(target, "rev-parse", "--verify", "--quiet", f"refs/heads/{m['branch']}")[0] == 0
        tmp = tempfile.mkdtemp(prefix="split-")
        wt = os.path.join(tmp, "wt")
        add = ("worktree", "add", wt, m["branch"]) if exists else ("worktree", "add", "-b", m["branch"], wt, base_sha)
        code, out = git(target, *add)
        if code != 0:
            shutil.rmtree(tmp, ignore_errors=True)
            raise PRReviewError(f"could not create {m['branch']}: {out[:300]}")
        try:
            _take(wt, m["rev"], m["files"])
            if git(wt, "diff", "--cached", "--quiet")[0] == 0:
                m["commit"] = None             # the branch already has these files as they are
            else:
                body = "Moved from " + branch + ":\n" + "\n".join(f"- {c}" for c in m["commits"])
                must(wt, "commit", "-q", "-m", f"{m['group'].capitalize()}: moved out of {branch}", "-m", body)
                m["commit"] = must(wt, "rev-parse", "--short", "HEAD")
        except PRReviewError:
            if not exists:
                git(target, "worktree", "remove", "--force", wt)
                git(target, "branch", "-D", m["branch"])
            raise
        finally:
            git(target, "worktree", "remove", "--force", wt)
            shutil.rmtree(tmp, ignore_errors=True)
            git(target, "worktree", "prune")
    # 2. this branch gives the moved files back their base version
    paths = [p for m in moves for p in m["files"]]
    _take(target, base_sha, paths)
    must(target, "commit", "-q", "-m", f"Move {', '.join(m['group'] for m in moves)} out of this branch",
         "-m", "\n".join(f"- {m['group']}: now on {m['branch']}" for m in moves))
    kept = must(target, "rev-parse", "--short", "HEAD")
    return [{"group": m["group"], "branch": m["branch"], "commit": m["commit"], "from": m["rev"][:10],
             "files": m["files"]} for m in moves] + [{"group": keep, "branch": branch, "commit": kept, "kept": True}]


def to_fix(findings: List[dict], auto: bool, sc: Optional[dict] = None) -> List[dict]:
    """What a fix round works on: accepted findings, plus (auto mode) every open blocking one
    outside human-owned story files. Findings in frozen harness files (answer key) are never
    given to the fix agent."""
    def auto_ok(f: dict) -> bool:
        return (auto and f.get("status") in ("open", "reopened") and is_blocking(f)
                and not human_owned(sc, f.get("file")))
    return [f for f in findings if f.get("verification") != "rejected" and not (sc and frozen(sc, f.get("file"))) and
            (f.get("status") == "accepted" or auto_ok(f))]


def next_action(round_no: int, max_rounds: int, open_now: int, open_before: Optional[int],
                auto_fix: bool, human_ready: bool = False) -> Tuple[str, str]:
    """After round `round_no` (0 = the first review) was verified: what happens next.

    Returns (action, reason): `done` (nothing blocking left), `cap` (round limit reached),
    `stalled` (the last fix round did not reduce the blocking count), `fix` (run the next
    round now) or `wait` (a human triages first)."""
    if open_now == 0 and not human_ready:
        return "done", "no open critical or major findings"
    if round_no >= max_rounds:
        return "cap", f"reached the limit of {max_rounds} fix round(s); the rest is yours to decide"
    if not human_ready and open_before is not None and open_now >= open_before:
        return "stalled", (f"fix round {round_no} did not reduce the open critical/major findings "
                           f"({open_before} → {open_now}); stopping so it does not loop")
    if auto_fix or human_ready:
        return "fix", f"{open_now} critical/major finding(s) to fix in round {round_no + 1} of {max_rounds}"
    return "wait", "triage the findings, then fix the accepted ones or finish"


def verdict(findings: List[dict]) -> str:
    return "blocked" if any(is_blocking(f) for f in findings) else "ready"


def counts(findings: List[dict]) -> dict:
    out = {s: 0 for s in SEVERITIES}
    out.update({"blocking": 0, "fixed": 0, "rejected": 0, "decided": 0, "total": len(findings)})
    for f in findings:
        if f.get("verification") == "rejected" or f.get("status") == "false_positive":
            out["rejected"] += 1
            continue
        if f.get("status") == "fixed":
            out["fixed"] += 1
        elif f.get("status") in DECIDED:
            out["decided"] += 1
        elif f.get("status") in UNRESOLVED:
            out[f["severity"]] += 1
        out["blocking"] += 1 if is_blocking(f) else 0
    return out


def report(sc: dict, findings: List[dict], rounds: List[dict], final: str) -> str:
    """Markdown summary for the PR description."""
    c = counts(findings)
    lines = [f"## PR review: {sc['branch']} ({sc['repo']})", "",
             f"Base `{sc['base_name']}` @ `{sc['base'][:10]}`, {len(sc['files'])} file(s). "
             f"Verdict: **{'ready for PR' if final == 'ready' else final}**. "
             f"Reviewed by Kiro, verified by {rounds[0].get('engine', 'claude') if rounds else 'claude'}; "
             f"{max(0, len(rounds) - 1)} fix round(s).", "",
             f"Open: {c['critical']} critical, {c['major']} major, {c['minor']} minor, {c['nit']} nit. "
             f"Fixed: {c['fixed']}. Decided by a human: {c['decided']}. Rejected as false positives: {c['rejected']}.", ""]
    order = {s: i for i, s in enumerate(SEVERITIES)}
    groups = [("Open", [f for f in findings if f.get("status") in UNRESOLVED and f.get("verification") != "rejected"]),
              ("Fixed", [f for f in findings if f.get("status") == "fixed"]),
              ("Decided", [f for f in findings if f.get("status") in DECIDED])]
    for name, rows in groups:
        if not rows:
            continue
        lines += [f"### {name}", ""]
        for f in sorted(rows, key=lambda x: (order.get(x["severity"], 9), x.get("file") or "")):
            loc = f"`{f['file']}{':' + str(f['line']) if f.get('line') else ''}`" if f.get("file") else "(general)"
            extra = (f" (fixed in {f['fixed_in'][:10]})" if f.get("fixed_in") else "") + \
                    (f" — {f['status'].replace('_', ' ')}: {f['decision_note']}" if f.get("status") in DECIDED else "") + \
                    (" (late: outside the fix diff)" if f.get("late") else "")
            lines.append(f"- **{f['severity']}** {f['code']} {loc} {f['title']}{extra}")
        lines.append("")
    return "\n".join(lines)
