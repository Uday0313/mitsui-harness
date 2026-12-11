"""PR review: scope, findings, the stop rules, the fix guard, and full Studio runs with a fake
Kiro and a fake verifier against a throwaway git repo. No network, no Kiro, no Claude, no AWS.

    uv run --with-requirements harness/studio/requirements.txt python -m unittest harness/tests/test_pr_review.py -v
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "harness"))
sys.path.insert(0, os.path.join(ROOT, "harness", "drivers"))
sys.path.insert(0, os.path.join(ROOT, "harness", "studio"))

import pr_review  # noqa: E402
import prompts  # noqa: E402


def rmtree(path: str) -> None:
    """Remove a temp tree; git object files are read-only on Windows."""
    def retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(path, onerror=retry) if os.path.exists(path) else None


def sh(cwd: str, *args: str) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def commit(cwd: str, msg: str, *paths: str) -> None:
    sh(cwd, "git", "add", *(paths or ["."]))
    sh(cwd, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg)


def write(cwd: str, rel: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.join(cwd, rel)) or cwd, exist_ok=True)
    with open(os.path.join(cwd, rel), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


BUG_LINE = "    return items[len(items)]"


class Repo:
    """main: app.py; branch feature: a bug in app.py, a test, a lockfile."""

    def __init__(self) -> None:
        self.dir = tempfile.mkdtemp(prefix="pr-review-")
        sh(self.dir, "git", "init", "-q", "-b", "main")
        write(self.dir, "app.py", "def last(items):\n    return items[-1]\n")
        write(self.dir, "other.py", "X = 1\n")
        commit(self.dir, "base")
        sh(self.dir, "git", "checkout", "-qb", "feature/F04-S08-thing")
        write(self.dir, "app.py", f"def last(items):\n{BUG_LINE}\n")
        write(self.dir, "test/test_app.py", "from app import last\n")
        write(self.dir, "package-lock.json", "{}\n")
        commit(self.dir, "feature")
        pr_review.REPOS["tmp"] = self.dir

    def close(self) -> None:
        pr_review.REPOS.pop("tmp", None)
        rmtree(self.dir)


# --- pure functions ---------------------------------------------------------------------------

class Scope(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()

    def tearDown(self):
        self.repo.close()

    def test_committed_uncommitted_untracked_and_generated(self):
        write(self.repo.dir, "other.py", "X = 2\n")             # uncommitted
        write(self.repo.dir, "new_file.py", "Y = 1\n")          # untracked
        sc = pr_review.scope("tmp", "main", include_uncommitted=True)
        paths = {f["path"] for f in sc["files"]}
        self.assertTrue({"app.py", "test/test_app.py", "other.py", "new_file.py", "package-lock.json"} <= paths)
        self.assertEqual(sc["skipped"], ["package-lock.json"])
        self.assertEqual(sc["story"], "F04-S08")
        text = "\n".join(pr_review.change_chunks(sc))
        self.assertIn(BUG_LINE, text)
        self.assertIn("new file (untracked)", text)
        self.assertNotIn("b/package-lock.json", text)

    def test_committed_only(self):
        write(self.repo.dir, "other.py", "X = 2\n")
        sc = pr_review.scope("tmp", "main", include_uncommitted=False)
        self.assertNotIn("other.py", {f["path"] for f in sc["files"]})

    def test_suggested_base_is_the_fork_point(self):
        sc = pr_review.scope("tmp", None, include_uncommitted=False)
        self.assertEqual(sc["base_name"], "main")
        self.assertEqual(sc["base"], sh(self.repo.dir, "git", "rev-parse", "main"))

    def test_nothing_to_review(self):
        sh(self.repo.dir, "git", "checkout", "-q", "main")
        with self.assertRaises(pr_review.PRReviewError):
            pr_review.scope("tmp", "main", include_uncommitted=True)

    def test_large_change_is_split_never_silently_truncated(self):
        for i in range(6):
            write(self.repo.dir, f"big{i}.py", "\n".join(f"v{i}_{n} = {n}" for n in range(400)) + "\n")
        commit(self.repo.dir, "big")
        change = pr_review.collect(self.repo.dir, "main", None, False, cap=8000)
        self.assertGreater(len(change["chunks"]), 3)
        joined = "".join(change["chunks"])
        for i in range(6):
            self.assertIn(f"b/big{i}.py", joined)


class Findings(unittest.TestCase):
    def test_fingerprint_ignores_line_numbers(self):
        a = pr_review.normalize({"severity": "major", "category": "correctness", "file": "app.py", "line": 2,
                                 "anchor": BUG_LINE, "title": "Off by one"}, "kiro")
        b = pr_review.normalize({"severity": "major", "category": "correctness", "file": "./app.py", "line": 9,
                                 "anchor": "  return  items[len(items)] ", "title": "Index error"}, "kiro")
        self.assertEqual(a["fingerprint"], b["fingerprint"])

    def test_same_issue_by_similar_title(self):
        a = {"file": "a.ts", "title": "catch block swallows the error from writeEvidence", "anchor": ""}
        b = {"file": "a.ts", "title": "Catch block swallows the error from writeEvidence()", "anchor": "x"}
        self.assertTrue(pr_review.same_issue(a, b))
        self.assertFalse(pr_review.same_issue(a, {**b, "file": "b.ts"}))

    def test_dotfile_paths_keep_their_dot(self):
        f = pr_review.normalize({"file": "./.kiro/prompts/pr_fix.md", "title": "t"}, "kiro")
        self.assertEqual(f["file"], ".kiro/prompts/pr_fix.md")

    def test_answer_key_files_are_frozen(self):
        sc = {"target": ROOT}
        self.assertTrue(pr_review.frozen(sc, "harness/pr_review.py"))
        self.assertTrue(pr_review.frozen(sc, "harness/studio/static/app.js"))
        self.assertTrue(pr_review.frozen(sc, ".kiro/prompts/pr_fix.md"))
        self.assertFalse(pr_review.frozen(sc, "user-stories/README.md"))
        self.assertFalse(pr_review.frozen({"target": os.path.join(ROOT, "project-mep-AWS-Code")}, "lib/app.ts"))
        blocking = {"severity": "major", "status": "open", "verification": "confirmed"}
        todo = pr_review.to_fix([{**blocking, "file": "harness/pr_review.py"}, {**blocking, "file": "user-stories/x.md"}],
                                auto=True, sc=sc)
        self.assertEqual([f["file"] for f in todo], ["user-stories/x.md"])

    def test_different_anchors_are_different_issues(self):
        a = {"file": "a.ts", "category": "reliability", "anchor": "catch (e) {}", "title": "Error is swallowed here"}
        b = {"file": "a.ts", "category": "reliability", "anchor": "await write(x)", "title": "Error is swallowed here too"}
        self.assertFalse(pr_review.same_issue(a, b))

    def test_story_files_are_never_auto_fixed(self):
        sc = {"target": ROOT, "repo": "planning"}
        f = {"severity": "major", "status": "open", "verification": "confirmed",
             "file": "user-stories/features/F04-x/stories/F04-S07-y.md"}
        self.assertEqual(pr_review.to_fix([f], auto=True, sc=sc), [])
        self.assertEqual(len(pr_review.to_fix([{**f, "status": "accepted"}], auto=True, sc=sc)), 1)

    def test_generic_anchors_need_matching_titles(self):
        a = {"file": "a.py", "category": "reliability", "anchor": "pass", "title": "Error swallowed in load()"}
        b = {**a, "title": "Retry loop never ends in fetch()"}
        self.assertFalse(pr_review.same_issue(a, b))
        self.assertNotEqual(pr_review.normalize(a, "kiro")["fingerprint"], pr_review.normalize(b, "kiro")["fingerprint"])
        self.assertTrue(pr_review.same_issue(a, {**a, "title": "Error swallowed in load"}))

    def test_base_cannot_be_a_git_option(self):
        with self.assertRaises(pr_review.PRReviewError):
            pr_review.scope("planning", "--output=x", include_uncommitted=False)

    def test_severity_is_coerced_to_the_scale(self):
        for raw, want in (("CRITICAL", "critical"), ("Blocking", "major"), ("must fix", "major"),
                          ("low", "minor"), ("whatever", "major"), ("blocker", "major"), ("P1", "major"),
                          ("info", "nit"), ("nit", "nit")):
            self.assertEqual(pr_review.normalize({"severity": raw, "title": "t"}, "kiro")["severity"], want)

    def test_dedupe_keeps_the_higher_severity(self):
        f1 = pr_review.normalize({"severity": "minor", "file": "a", "anchor": "x", "title": "t"}, "kiro")
        f2 = pr_review.normalize({"severity": "critical", "file": "a", "anchor": "x", "title": "t"}, "kiro")
        out = pr_review.dedupe([f1, f2])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["severity"], "critical")

    def test_validator_failing_outside_a_stage_is_still_critical(self):
        import run_plan_build as rpb
        real = rpb.run_validator
        rpb.run_validator = lambda *a, pbc=None, **k: (pbc.on_output("cannot enter HARNESS_TARGET_REPO"), (False, "exit 1"))[1]
        try:
            ok, _, found = pr_review.run_check({"target": ROOT, "base": "HEAD"})
        finally:
            rpb.run_validator = real
        self.assertFalse(ok)
        self.assertEqual([(f["anchor"], f["severity"]) for f in found], [("validate:run", "critical")])

    def test_validator_output_becomes_critical_findings(self):
        out = ("== validate: format ==\n  format PASS\n== validate: lint ==\nerror x\n  lint FAILED\n"
               "== validate: test ==\nFAIL a.test.ts\n  test FAILED\nvalidate: FAIL\n")
        found = pr_review.validator_findings(out)
        self.assertEqual([f["anchor"] for f in found], ["validate:lint", "validate:test"])
        self.assertTrue(all(f["severity"] == "critical" for f in found))


class ReviewReplies(unittest.TestCase):
    """A long reply with a JSON slip must not fail the step, and a resume must not redo parts."""

    SC = {"repo": "planning", "target": ROOT, "branch": "b", "base_name": "main", "base": "0" * 40}
    GOOD = {"severity": "major", "category": "correctness", "file": "a.py", "line": 1, "anchor": "x = 1",
            "title": "t", "detail": "d", "suggestion": "s"}

    def test_the_failing_reply_from_studio_is_repaired(self):
        broken = '{"summary": "s", "findings": [{"title": "a ] b }", "detail": "x"}]], "resolved": []}'
        self.assertEqual(json.loads(pr_review.repair_json(broken))["findings"][0]["title"], "a ] b }")
        self.assertEqual(json.loads(pr_review.repair_json('{"a": [1, 2,], }')), {"a": [1, 2]})
        self.assertEqual(json.loads(pr_review.repair_json('{"a": [{"b": 1}')), {"a": [{"b": 1}]})

    def test_unrepairable_json_is_asked_for_once_more(self):
        calls = []

        def ask(text, **kw):
            calls.append(kw["params"])
            if kw["params"].get("reask"):
                return "<<<FINDINGS>>>\n" + json.dumps({"findings": [self.GOOD]}) + "\n<<<END FINDINGS>>>"
            return '<<<FINDINGS>>>\n{"findings": [{"title": "t" "detail": "no comma"}]}\n<<<END FINDINGS>>>'

        res = pr_review.review(self.SC, mode="full", chunks=["diff"], validator="", decided=[], invoke=ask)
        self.assertEqual(len(res["findings"]), 1)
        self.assertEqual([c.get("reask") for c in calls], [None, "json"])

    def test_resume_skips_parts_already_reviewed(self):
        asked, saved = [], {}

        def ask(text, **kw):
            asked.append(kw["params"]["part"])
            if kw["params"]["part"] == "2/2" and len(asked) == 2:
                raise RuntimeError("kiro acp stopped")
            return "<<<FINDINGS>>>\n" + json.dumps({"findings": [self.GOOD]}) + "\n<<<END FINDINGS>>>"

        with self.assertRaises(RuntimeError):
            pr_review.review(self.SC, mode="full", chunks=["p1", "p2"], validator="", decided=[], invoke=ask,
                             done=saved, on_part=lambda k, v: None)
        self.assertEqual(list(saved), ["1"])
        pr_review.review(self.SC, mode="full", chunks=["p1", "p2"], validator="", decided=[], invoke=ask, done=saved)
        self.assertEqual(asked, ["1/2", "2/2", "2/2"])              # part 1 was not sent again
        pr_review.review(self.SC, mode="full", chunks=["p1 changed", "p2"], validator="", decided=[], invoke=ask, done=saved)
        self.assertEqual(asked[-1], "1/2")                          # a changed part is reviewed again


class StopRules(unittest.TestCase):
    """The loop can only end; it never runs past the cap or repeats a round that did not help."""

    def test_rules(self):
        na = pr_review.next_action
        self.assertEqual(na(0, 2, 0, None, True)[0], "done")
        self.assertEqual(na(0, 2, 3, None, True)[0], "fix")
        self.assertEqual(na(0, 2, 3, None, False)[0], "wait")
        self.assertEqual(na(1, 2, 2, 3, True)[0], "fix")          # progress: 3 -> 2
        self.assertEqual(na(1, 2, 3, 3, True)[0], "stalled")      # no progress
        self.assertEqual(na(1, 2, 4, 3, True)[0], "stalled")      # worse
        self.assertEqual(na(2, 2, 1, 2, True)[0], "cap")
        self.assertEqual(na(0, 0, 5, None, True)[0], "cap")       # review only
        self.assertEqual(na(1, 2, 0, 0, False, human_ready=True)[0], "fix")   # a human asks to fix minors

    def test_blocking_excludes_late_rejected_and_decided(self):
        base = {"severity": "major", "status": "open", "verification": "confirmed", "late": 0}
        self.assertTrue(pr_review.is_blocking(base))
        self.assertFalse(pr_review.is_blocking({**base, "late": 1}))
        self.assertFalse(pr_review.is_blocking({**base, "verification": "rejected"}))
        self.assertFalse(pr_review.is_blocking({**base, "status": "wont_fix"}))
        self.assertFalse(pr_review.is_blocking({**base, "severity": "minor"}))
        self.assertTrue(pr_review.is_blocking({**base, "status": "reopened"}))


class PromptContracts(unittest.TestCase):
    def test_templates_render_with_the_driver_variables(self):
        for name, values in (
                ("pr_review", dict(mode="full", base_ref="main", change="d", validator="v", decided="(none)",
                                   open_findings="[]")),
                ("pr_verify", dict(mode="full", base_ref="main", change="d", findings="[]", fixes="(none)")),
                ("pr_fix", dict(findings="[]", allowed="- a", commit_subject="X: y", base_ref="main"))):
            r = prompts.render(pr_review.PROMPTS_DIR, name, **values)
            self.assertNotRegex(r.text, r"\$\d", name)
            self.assertIsNotNone(prompts.envelope_name(r.text), name)

    def test_no_control_characters_in_prompts(self):
        d = os.path.join(ROOT, ".kiro", "prompts")
        for name in os.listdir(d):
            with open(os.path.join(d, name), encoding="utf-8") as fh:
                bad = [c for c in fh.read() if ord(c) < 32 and c not in "\n\t\r"]
            self.assertEqual(bad, [], f"{name} has control characters (a PowerShell backtick escape?)")


class FixGuard(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.sc = pr_review.scope("tmp", "main", include_uncommitted=False)
        self.f = [{"code": "F01", "severity": "major", "file": "app.py", "title": "t"}]

    def tearDown(self):
        self.repo.close()

    def fixer(self, rel: str):
        def invoke(text, **kw):
            write(self.repo.dir, rel, "changed\n")
            commit(self.repo.dir, "fix", rel)
            return '<<<FIXES>>>\n{"fixed": ["F01"], "not_fixed": [], "commit": ""}\n<<<END FIXES>>>'
        return invoke

    def test_fix_inside_the_change_is_accepted(self):
        res = pr_review.fix(self.sc, self.f, round_no=1, invoke=self.fixer("app.py"))
        self.assertEqual(res["files"], ["app.py"])

    def test_new_test_file_is_allowed(self):
        res = pr_review.fix(self.sc, self.f, round_no=1, invoke=self.fixer("test/test_new.py"))
        self.assertEqual(res["files"], ["test/test_new.py"])

    def test_fix_outside_the_change_is_rejected(self):
        with self.assertRaisesRegex(pr_review.PRReviewError, "outside"):
            pr_review.fix(self.sc, self.f, round_no=1, invoke=self.fixer("other.py"))

    def test_dirty_tree_is_refused_before_the_agent_runs(self):
        write(self.repo.dir, "app.py", "dirty\n")
        with self.assertRaisesRegex(pr_review.PRReviewError, "uncommitted"):
            pr_review.fix(self.sc, self.f, round_no=1, invoke=lambda *a, **k: self.fail("agent ran"))

    def test_uncommitted_leftovers_fail(self):
        def invoke(text, **kw):
            write(self.repo.dir, "app.py", "half done\n")
            return ""
        with self.assertRaisesRegex(pr_review.PRReviewError, "no commit"):
            pr_review.fix(self.sc, self.f, round_no=1, invoke=invoke)


# --- full Studio runs -----------------------------------------------------------------------------

class FakeKiro:
    def __init__(self, repo: Repo, really_fix: bool = True):
        self.repo, self.really_fix, self.calls = repo, really_fix, []

    def __call__(self, text, *, agent, step, template, params):
        self.calls.append((step, template, params))
        if template == "pr_review" and params["mode"] == "full":
            return "<<<FINDINGS>>>\n" + json.dumps({"summary": "s", "findings": [
                {"severity": "major", "category": "correctness", "file": "app.py", "line": 2, "anchor": BUG_LINE,
                 "title": "Index out of range", "detail": "len(items) is past the end", "suggestion": "use -1"},
                {"severity": "nit", "category": "maintainability", "file": "app.py", "line": 1, "anchor": "def last(items):",
                 "title": "Add a docstring", "detail": "d", "suggestion": "s"}]}) + "\n<<<END FINDINGS>>>"
        if template == "pr_review":
            return "<<<FINDINGS>>>\n" + json.dumps({"summary": "s", "findings": [
                {"severity": "major", "category": "correctness", "file": "other.py", "line": 1, "anchor": "X = 1",
                 "title": "Unrelated old code", "detail": "d", "suggestion": "s"}],
                "resolved": ["F01"] if self.really_fix else []}) + "\n<<<END FINDINGS>>>"
        if template == "pr_fix" and "F02" in params.get("findings", ""):
            write(self.repo.dir, "app.py", 'def last(items):\n    \"\"\"Last item.\"\"\"\n    return items[-1]\n')
            commit(self.repo.dir, "docstring", "app.py")
            return '<<<FIXES>>>\n{"fixed": ["F02"], "not_fixed": [], "commit": ""}\n<<<END FIXES>>>'
        if template == "pr_fix":
            write(self.repo.dir, "app.py", "def last(items):\n    return items[-1]\n" if self.really_fix
                  else f"def last(items):\n{BUG_LINE}  # tried\n")
            commit(self.repo.dir, "fix", "app.py")
            return '<<<FIXES>>>\n{"fixed": ["F01"], "not_fixed": [], "commit": ""}\n<<<END FIXES>>>'
        raise AssertionError(template)


class FakeVerifier:
    def __init__(self, fixed: bool = True, reject_nits: bool = True):
        self.fixed, self.reject_nits, self.calls = fixed, reject_nits, []

    def __call__(self, prompt, cwd, **kw):
        self.calls.append(prompt)
        findings = json.loads(prompt.split("### findings", 1)[1].split("### fixes", 1)[0])
        fixes_txt = prompt.split("### fixes", 1)[1].split("## Output contract", 1)[0].strip()
        fixes = json.loads(fixes_txt) if fixes_txt.startswith("[") else []
        verdicts = [{"code": f["code"], "verdict": "rejected" if (self.reject_nits and f["severity"] == "nit") else "confirmed",
                     "severity": f["severity"], "reason": "checked"} for f in findings]
        return ("<<<VERDICTS>>>\n" + json.dumps({"verdicts": verdicts, "missed": [],
                "fixes": [{"code": f["code"], "verdict": "fixed" if self.fixed else "not_fixed", "reason": "r"} for f in fixes]})
                + "\n<<<END VERDICTS>>>", {"input_tokens": 100, "output_tokens": 20})


class StudioRuns(unittest.TestCase):
    def setUp(self):
        import runner as runner_mod
        from db import DB
        self.runner_mod = runner_mod
        self.tmp = tempfile.mkdtemp(prefix="pr-db-")
        self._audit = runner_mod.AUDIT_DIR
        runner_mod.AUDIT_DIR = os.path.join(self.tmp, "audit")
        self.db = DB(os.path.join(self.tmp, "h.db"))
        self.repo = Repo()
        self.runner = runner_mod.Runner(self.db)
        self._env = os.environ.get("AEW_AUTO_APPROVE")
        os.environ["AEW_AUTO_APPROVE"] = "1"

    def tearDown(self):
        if self._env is None:
            os.environ.pop("AEW_AUTO_APPROVE", None)
        else:
            os.environ["AEW_AUTO_APPROVE"] = self._env
        self.repo.close()
        self.db._conn.close()
        rmtree(self.tmp)
        self.runner_mod.AUDIT_DIR = self._audit

    def run_review(self, kiro, verifier, **kw):
        self.runner.pr_invoke, self.runner.pr_verifier = kiro, verifier
        opts = dict(base="main", include_uncommitted=False, run_validator=False, auto_fix=True, max_rounds=2)
        opts.update(kw)
        rid = self.runner.start_pr_review("tmp", **opts)
        self.wait()
        return rid

    def wait(self):
        self.runner._thread.join(timeout=60)
        self.assertFalse(self.runner._thread.is_alive())

    def by_code(self, rid):
        return {f["code"]: f for f in self.db.findings(rid)}

    def test_auto_fix_converges_in_one_round(self):
        kiro, ver = FakeKiro(self.repo), FakeVerifier()
        rid = self.run_review(kiro, ver)
        run, pr, f = self.db.run(rid), self.db.pr_review(rid), self.by_code(rid)
        self.assertEqual(run["status"], "completed", run.get("error"))
        self.assertEqual(pr["verdict"], "ready")
        self.assertEqual(f["F01"]["status"], "fixed")
        self.assertTrue(f["F01"]["fixed_in"])
        self.assertEqual(f["F02"]["verification"], "rejected")          # the nit
        self.assertEqual((f["F02"]["status"], f["F02"]["decided_by"]), ("false_positive", "verifier"))
        self.assertEqual(f["F03"]["late"], 1)                            # outside the fix diff: never blocks
        steps = {s["name"]: s["status"] for s in self.db.steps(rid)}
        self.assertEqual(steps["fix_1"], "ok")
        self.assertEqual(steps["fix_2"], "skipped")
        self.assertEqual(steps["report"], "ok")
        self.assertEqual([c[1] for c in kiro.calls].count("pr_fix"), 1)
        self.assertIn("ready for PR", run["result"]["markdown"])
        self.assertTrue(any(s["tokens_reported"] for s in self.db.steps(rid) if s["name"] == "verify"))

    def test_a_fix_that_does_not_help_stops_the_loop(self):
        kiro, ver = FakeKiro(self.repo, really_fix=False), FakeVerifier(fixed=False)
        rid = self.run_review(kiro, ver)
        pr, f = self.db.pr_review(rid), self.by_code(rid)
        self.assertEqual(pr["verdict"], "stalled")
        self.assertEqual(f["F01"]["status"], "reopened")
        self.assertEqual([c[1] for c in kiro.calls].count("pr_fix"), 1)  # no second round
        self.assertEqual({s["name"]: s["status"] for s in self.db.steps(rid)}["fix_2"], "skipped")

    def test_a_fix_without_a_verifier_verdict_is_not_closed(self):
        kiro = FakeKiro(self.repo)        # Kiro claims F01 resolved

        def verifier(prompt, cwd, **kw):
            text, usage = FakeVerifier()(prompt, cwd)
            data = json.loads(prompts.extract(text, "VERDICTS"))
            data["fixes"] = []            # no verdict on the fix
            return "<<<VERDICTS>>>\n" + json.dumps(data) + "\n<<<END VERDICTS>>>", usage

        rid = self.run_review(kiro, verifier, max_rounds=1)
        f = self.by_code(rid)["F01"]
        self.assertEqual(f["status"], "reopened")
        self.assertIn("no verdict", f["verify_note"])
        self.assertEqual(self.db.pr_review(rid)["verdict"], "blocked")

    def test_round_cap_is_hard(self):
        kiro = FakeKiro(self.repo)

        def verifier(prompt, cwd, **kw):
            text, usage = FakeVerifier()(prompt, cwd)
            data = json.loads(prompts.extract(text, "VERDICTS"))
            data["fixes"] = [{**x, "verdict": "not_fixed"} for x in data["fixes"]]
            return "<<<VERDICTS>>>\n" + json.dumps(data) + "\n<<<END VERDICTS>>>", usage

        rid = self.run_review(kiro, verifier, max_rounds=1)
        self.assertEqual([c[1] for c in kiro.calls].count("pr_fix"), 1)
        self.assertEqual(self.db.pr_review(rid)["verdict"], "blocked")     # the cap, not a stall

    def test_manual_triage_then_decisions_carry_to_the_next_review(self):
        kiro, ver = FakeKiro(self.repo), FakeVerifier()
        rid = self.run_review(kiro, ver, auto_fix=False)
        self.assertEqual(self.db.run(rid)["status"], "awaiting_review")
        with self.assertRaisesRegex(ValueError, "reason"):
            self.runner.pr_decide(rid, [{"code": "F01", "status": "wont_fix", "note": ""}])
        self.runner.pr_decide(rid, [{"code": "F01", "status": "wont_fix", "note": "accepted risk, ticket 12"}])
        self.runner.pr_continue(rid, "finish")
        self.wait()
        self.assertEqual(self.db.pr_review(rid)["verdict"], "ready")
        self.assertEqual([c[1] for c in kiro.calls].count("pr_fix"), 0)
        # A new review of the same branch: Kiro raises the same issue again; the decision holds.
        kiro2 = FakeKiro(self.repo)
        rid2 = self.run_review(kiro2, FakeVerifier(), max_rounds=2)
        f = self.by_code(rid2)["F01"]
        self.assertEqual((f["status"], f["decided_by"]), ("wont_fix", "carried"))
        self.assertEqual(self.db.pr_review(rid2)["verdict"], "ready")
        self.assertEqual([c[1] for c in kiro2.calls].count("pr_fix"), 0)
        self.assertEqual(f["decision_note"], "accepted risk, ticket 12")

    def test_decisions_are_all_or_nothing(self):
        rid = self.run_review(FakeKiro(self.repo), FakeVerifier(), auto_fix=False)
        with self.assertRaisesRegex(ValueError, "reason"):
            self.runner.pr_decide(rid, [{"code": "F02", "status": "deferred", "note": ""},
                                        {"code": "F01", "status": "wont_fix", "note": ""}])
        self.assertEqual(self.by_code(rid)["F02"]["decided_by"], "verifier")   # unchanged: nothing saved

    def test_a_finished_review_can_fix_accepted_minor_findings_within_the_cap(self):
        kiro = FakeKiro(self.repo)
        rid = self.run_review(kiro, FakeVerifier(reject_nits=False), max_rounds=2)
        self.assertEqual(self.db.run(rid)["status"], "completed")          # F01 fixed in round 1
        self.assertFalse(self.runner.pr_fix_info(rid)["can_fix"])           # nothing accepted yet
        self.runner.pr_decide(rid, [{"code": "F02", "status": "accepted", "note": ""}])
        info = self.runner.pr_fix_info(rid)
        self.assertEqual((info["can_fix"], info["round"], info["fixable"]), (True, 2, ["F02"]))
        self.runner.pr_fix_more(rid)
        self.wait()
        self.assertEqual(self.db.run(rid)["status"], "completed")
        self.assertEqual(self.by_code(rid)["F02"]["status"], "fixed")
        self.assertEqual({s["name"]: s["status"] for s in self.db.steps(rid)}["fix_2"], "ok")
        self.runner.pr_decide(rid, [{"code": "F03", "status": "accepted", "note": ""}])
        self.assertIn("used 2", self.runner.pr_fix_info(rid)["why"])        # the cap still holds
        with self.assertRaises(ValueError):
            self.runner.pr_fix_more(rid)

    def test_harness_files_are_explained_not_fixed(self):
        rid = self.run_review(FakeKiro(self.repo), FakeVerifier(reject_nits=False), max_rounds=2)
        pr_review.REPOS["tmp"] = self.repo.dir
        real = pr_review.frozen
        pr_review.frozen = lambda sc, path: path == "app.py"
        try:
            self.runner.pr_decide(rid, [{"code": "F02", "status": "accepted", "note": ""}])
            info = self.runner.pr_fix_info(rid)
        finally:
            pr_review.frozen = real
        self.assertFalse(info["can_fix"])
        self.assertIn("harness files", info["why"])

    def test_a_later_human_reopen_supersedes_an_earlier_wont_fix(self):
        rid = self.run_review(FakeKiro(self.repo), FakeVerifier(), auto_fix=False)
        self.runner.pr_decide(rid, [{"code": "F01", "status": "wont_fix", "note": "risk accepted"}])
        self.assertEqual(len(self.db.decided_findings("tmp", self.repo_branch(), "x")), 1)
        rid2 = self.run_review(FakeKiro(self.repo), FakeVerifier(), auto_fix=False, max_rounds=0)
        self.runner.pr_decide(rid2, [{"code": "F01", "status": "open", "note": ""}])
        self.assertEqual(self.db.decided_findings("tmp", self.repo_branch(), "x"), [])

    def repo_branch(self):
        return sh(self.repo.dir, "git", "rev-parse", "--abbrev-ref", "HEAD")

    def test_a_mixed_branch_is_flagged_and_fix_rounds_are_refused(self):
        parent = tempfile.mkdtemp(prefix="pr-mixed-")
        try:
            sh(parent, "git", "init", "-q", "-b", "main")
            write(parent, "README.md", "x\n")
            commit(parent, "base")
            sh(parent, "git", "checkout", "-qb", "harness/pr-review")
            story = "user-stories/features/F04-daily/stories/F04-S07-load-alarms.md"
            write(parent, story, "status: done\n")
            commit(parent, "Record F04-S07 done", story)
            write(parent, "harness/pr_review.py", "X = 1\n")
            commit(parent, "harness work", "harness/pr_review.py")
            files = [{"path": story, "status": "A"}, {"path": "harness/pr_review.py", "status": "A"}]
            m = pr_review.mixed_scope("planning", parent, "main", None, files)
            self.assertEqual(set(m["groups"]), {"harness", "story F04-S07"})
            self.assertEqual(m["groups"]["story F04-S07"]["commits"][0].split(" ", 1)[1], "Record F04-S07 done")
            # a story branch may carry its own record; code repositories are never split
            self.assertIsNone(pr_review.mixed_scope("planning", parent, "main", "F04-S07",
                                                    [files[0], {"path": "user-stories/x.md", "status": "A"}]))
            self.assertIsNone(pr_review.mixed_scope("infra", parent, "main", None, files))
        finally:
            rmtree(parent)
        real = pr_review.mixed_scope
        pr_review.mixed_scope = lambda *a: {"groups": {"harness": {}, "story F04-S07": {}}, "note": "mixes 2"}
        try:
            errors, _ = self.runner.pr_preflight("tmp", "main", False, 2)
            self.assertTrue(any("mixes 2" in e for e in errors))
            errors, sc = self.runner.pr_preflight("tmp", "main", False, 0)
            self.assertEqual(errors, [])
            self.assertTrue(sc["mixed"])
        finally:
            pr_review.mixed_scope = real

    def test_studio_splits_a_mixed_branch_without_rewriting_history(self):
        parent = tempfile.mkdtemp(prefix="pr-split-")
        real = pr_review.REPOS["planning"]
        story = "user-stories/features/F04-daily/stories/F04-S07-load-alarms.md"
        try:
            sh(parent, "git", "init", "-q", "-b", "main")
            write(parent, story, "status: ready\n")
            commit(parent, "base")
            sh(parent, "git", "checkout", "-qb", "harness/pr-review")
            write(parent, story, "status: done\n")
            commit(parent, "Record F04-S07 done", story)
            done = sh(parent, "git", "rev-parse", "--short", "HEAD")
            write(parent, "harness/pr_review.py", "X = 1\n")
            commit(parent, "harness work", "harness/pr_review.py")
            write(parent, story, "status: ready\n- evidence pending\n")
            commit(parent, "revert to ready", story)
            before = sh(parent, "git", "rev-parse", "HEAD")
            pr_review.REPOS["planning"] = parent
            sc = pr_review.scope("planning", "main", include_uncommitted=False)
            self.assertEqual(sc["mixed"]["keep"], "harness")
            with self.assertRaisesRegex(pr_review.PRReviewError, "not one of"):
                pr_review.split("planning", "main", "nonsense")
            res = pr_review.split("planning", "main", "harness", {"story F04-S07": done})
            self.assertEqual([r["branch"] for r in res], ["record/F04-S07", "harness/pr-review"])
            self.assertEqual(sh(parent, "git", "show", f"record/F04-S07:{story}"), "status: done")
            self.assertEqual(sh(parent, "git", "rev-list", "--count", "main..record/F04-S07"), "1")
            self.assertEqual(sh(parent, "git", "diff", "--name-only", "main", "HEAD"), "harness/pr_review.py")
            self.assertEqual(sh(parent, "git", "rev-parse", "HEAD~1"), before)          # history kept
            self.assertEqual(sh(parent, "git", "status", "--porcelain"), "")
            self.assertEqual(sh(parent, "git", "worktree", "list").count("\n"), 0)
            self.assertIsNone(pr_review.scope("planning", "main", include_uncommitted=False)["mixed"])
            with self.assertRaisesRegex(pr_review.PRReviewError, "one piece of work"):
                pr_review.split("planning", "main", "harness")
        finally:
            pr_review.REPOS["planning"] = real
            rmtree(parent)

    def test_code_story_record_goes_to_its_own_branch(self):
        parent = tempfile.mkdtemp(prefix="pr-record-")
        real_root = self.runner_mod.ROOT
        try:
            rel = "user-stories/features/F04-daily/stories/F04-S07-load-alarms.md"
            sh(parent, "git", "init", "-q", "-b", "main")
            write(parent, rel, "---\nstatus: ready\n---\n# S07\n")
            commit(parent, "base")
            sh(parent, "git", "checkout", "-qb", "harness/pr-review")
            write(parent, "harness/x.py", "X = 1\n")
            commit(parent, "harness work")
            head = sh(parent, "git", "rev-parse", "HEAD")
            self.runner_mod.ROOT = parent
            rid = self.db.create_run("F04-S07", "implementation")
            self.db.set_context(rid, {})
            out = self.runner._record_on_branch(rid, self.db.run(rid), "F04-S07", rel)
            self.assertIn("record/F04-S07", out)
            self.assertEqual(sh(parent, "git", "rev-parse", "HEAD"), head)            # your branch untouched
            self.assertEqual(sh(parent, "git", "rev-parse", "--abbrev-ref", "HEAD"), "harness/pr-review")
            self.assertEqual(sh(parent, "git", "status", "--porcelain"), "")
            self.assertIn("status: done", sh(parent, "git", "show", f"record/F04-S07:{rel}"))
            self.assertEqual(sh(parent, "git", "rev-list", "--count", "main..record/F04-S07"), "1")
            self.assertEqual(sh(parent, "git", "worktree", "list").count("\n"), 0)   # temp worktree removed
            self.assertEqual(self.db.run(rid)["context"]["record_branch"], "record/F04-S07")
        finally:
            self.runner_mod.ROOT = real_root
            rmtree(parent)

    def test_manual_triage_fix(self):
        kiro, ver = FakeKiro(self.repo), FakeVerifier()
        rid = self.run_review(kiro, ver, auto_fix=False)
        self.runner.pr_decide(rid, [{"code": "F01", "status": "accepted", "note": ""}])
        self.runner.pr_continue(rid, "fix")
        self.wait()
        # round 1 fixed F01; triage_1 has nothing blocking left, so it ends without waiting
        self.assertEqual(self.db.run(rid)["status"], "completed")
        self.assertEqual(self.by_code(rid)["F01"]["status"], "fixed")

    def test_fix_rounds_refuse_a_dirty_tree_up_front(self):
        write(self.repo.dir, "other.py", "X = 3\n")
        self.runner.pr_invoke, self.runner.pr_verifier = FakeKiro(self.repo), FakeVerifier()
        errors, _ = self.runner.pr_preflight("tmp", "main", True, 2)
        self.assertTrue(any("uncommitted" in e for e in errors), errors)
        errors, _ = self.runner.pr_preflight("tmp", "main", True, 0)
        self.assertEqual(errors, [])

    def test_review_only_on_main_is_allowed_but_fixes_are_not(self):
        sh(self.repo.dir, "git", "checkout", "-q", "main")
        write(self.repo.dir, "other.py", "X = 3\n")
        self.runner.pr_invoke, self.runner.pr_verifier = FakeKiro(self.repo), FakeVerifier()
        errors, _ = self.runner.pr_preflight("tmp", "", True, 2)
        self.assertTrue(any("fixes are never committed" in e for e in errors), errors)
        errors, _ = self.runner.pr_preflight("tmp", "", True, 0)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
