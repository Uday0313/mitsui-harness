"""harness-db: SQLite store for analysis, implementation and PR review runs.

Everything a run needs to resume after a stop or a crash is here: the run row (story,
branch, base ref, target repo, the loop context as JSON), one row per step with its
status and token figures, and every console event. The web app streams the console from
the events table, so a reconnecting browser simply asks for events after the last id.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

DB_PATH = os.getenv("HARNESS_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "harness.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id            TEXT PRIMARY KEY,
    story_id      TEXT NOT NULL,
    kind          TEXT NOT NULL,            -- analysis | implementation | pr_review
    status        TEXT NOT NULL,            -- queued | running | awaiting_review | completed | failed | stopped | interrupted | rejected | discarded
    branch        TEXT,
    base_ref      TEXT,
    target_repo   TEXT,
    scaffold      INTEGER DEFAULT 0,
    confidence    INTEGER,
    override_reason TEXT,
    context_json  TEXT NOT NULL DEFAULT '{}',
    result_json   TEXT,
    error         TEXT,
    commit_sha    TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS runs_story ON runs(story_id, created_at);

CREATE TABLE IF NOT EXISTS steps (
    run_id        TEXT NOT NULL,
    idx           INTEGER NOT NULL,
    name          TEXT NOT NULL,
    kind          TEXT NOT NULL,            -- agent | deterministic | human
    status        TEXT NOT NULL,            -- pending | running | ok | failed | skipped
    detail        TEXT,
    started_at    TEXT,
    ended_at      TEXT,
    input_tokens  INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    tokens_reported INTEGER DEFAULT 0,      -- 1 = from the agent, 0 = estimated from text size
    PRIMARY KEY (run_id, idx)
);

CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id    TEXT NOT NULL,
    ts        TEXT NOT NULL,
    step      TEXT,
    kind      TEXT NOT NULL,                -- phase | step | agent | thought | tool | perm | check | output | info | warn | error
    text      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_run ON events(run_id, id);

-- PR review (harness/pr_review.py): one row per review run (runs.kind = 'pr_review') ...
CREATE TABLE IF NOT EXISTS pr_reviews (
    run_id        TEXT PRIMARY KEY,
    repo          TEXT NOT NULL,
    branch        TEXT NOT NULL,
    base_name     TEXT,
    base_ref      TEXT NOT NULL,
    head_ref      TEXT,
    include_uncommitted INTEGER DEFAULT 1,
    run_validator INTEGER DEFAULT 1,
    auto_fix      INTEGER DEFAULT 1,
    max_rounds    INTEGER DEFAULT 2,
    round         INTEGER DEFAULT 0,
    verdict       TEXT DEFAULT 'pending',   -- pending | ready | blocked | stalled
    reason        TEXT,
    counts_json   TEXT,
    rounds_json   TEXT NOT NULL DEFAULT '[]',
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS pr_reviews_branch ON pr_reviews(repo, branch, created_at);

-- ... and one row per finding. `fingerprint` carries human decisions to later reviews of the branch.
CREATE TABLE IF NOT EXISTS pr_findings (
    run_id        TEXT NOT NULL,
    code          TEXT NOT NULL,            -- F01, F02 ... within the run
    repo          TEXT NOT NULL,
    branch        TEXT NOT NULL,
    fingerprint   TEXT NOT NULL,
    severity      TEXT NOT NULL,            -- critical | major | minor | nit
    category      TEXT,
    file          TEXT,
    line          INTEGER,
    anchor        TEXT,
    title         TEXT NOT NULL,
    detail        TEXT,
    suggestion    TEXT,
    source        TEXT,                     -- kiro | claude | validator
    verification  TEXT DEFAULT 'pending',   -- pending | confirmed | rejected
    verify_note   TEXT,
    status        TEXT DEFAULT 'open',      -- open | accepted | fixed | reopened | wont_fix | false_positive | deferred
    late          INTEGER DEFAULT 0,        -- raised in a fix round outside the fix diff: never blocks
    decided_by    TEXT,                     -- human | auto | carried
    decision_note TEXT,
    fixed_in      TEXT,
    first_round   INTEGER DEFAULT 0,
    last_round    INTEGER DEFAULT 0,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL,
    PRIMARY KEY (run_id, code)
);
CREATE INDEX IF NOT EXISTS pr_findings_fp ON pr_findings(repo, branch, fingerprint);

CREATE TABLE IF NOT EXISTS answers (
    story_id   TEXT NOT NULL,
    question   TEXT NOT NULL,
    answer     TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (story_id, question)
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DB:
    def __init__(self, path: str = DB_PATH) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)

    def _q(self, sql: str, args: tuple = ()) -> List[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, args).fetchall()

    def _x(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, args)
            return cur.lastrowid

    # --- answers to analysis questions --------------------------------------------------

    def answers(self, story_id: str) -> List[dict]:
        return [{"question": r["question"], "answer": r["answer"], "updated_at": r["updated_at"]}
                for r in self._q("SELECT * FROM answers WHERE story_id=? ORDER BY rowid", (story_id,))]

    def save_answers(self, story_id: str, items: List[dict]) -> None:
        """Replace the story's answers. A blank answer removes that question's answer."""
        with self._lock:
            self._x("DELETE FROM answers WHERE story_id=?", (story_id,))
            for it in items:
                if it["answer"].strip():
                    self._x("INSERT OR REPLACE INTO answers VALUES (?,?,?,?)",
                            (story_id, it["question"], it["answer"].strip(), now()))

    # --- runs ---------------------------------------------------------------------------

    def create_run(self, story_id: str, kind: str, **fields: Any) -> str:
        rid = f"{story_id}-{kind[:4]}-{uuid.uuid4().hex[:6]}"
        cols = {"id": rid, "story_id": story_id, "kind": kind, "status": "queued",
                "created_at": now(), "updated_at": now(), **fields}
        self._x(f"INSERT INTO runs ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                tuple(cols.values()))
        return rid

    def update_run(self, rid: str, **fields: Any) -> None:
        if not fields:
            return
        fields["updated_at"] = now()
        self._x(f"UPDATE runs SET {', '.join(f'{k}=?' for k in fields)} WHERE id=?",
                (*fields.values(), rid))

    def run(self, rid: str) -> Optional[dict]:
        rows = self._q("SELECT * FROM runs WHERE id=?", (rid,))
        return _run_dict(rows[0]) if rows else None

    def runs(self, story_id: Optional[str] = None, limit: int = 50) -> List[dict]:
        if story_id:
            rows = self._q("SELECT * FROM runs WHERE story_id=? ORDER BY created_at DESC LIMIT ?",
                           (story_id, limit))
        else:
            rows = self._q("SELECT * FROM runs ORDER BY created_at DESC LIMIT ?", (limit,))
        return [_run_dict(r) for r in rows]

    def latest(self, story_id: str, kind: str) -> Optional[dict]:
        rows = self._q("SELECT * FROM runs WHERE story_id=? AND kind=? ORDER BY created_at DESC LIMIT 1",
                       (story_id, kind))
        return _run_dict(rows[0]) if rows else None

    def mark_interrupted(self) -> int:
        """At server start, any run still `running` died with the previous process."""
        rows = self._q("SELECT id FROM runs WHERE status IN ('running','queued')")
        for r in rows:
            self.update_run(r["id"], status="interrupted",
                            error="the server stopped while this run was active; resume it")
            self._x("UPDATE steps SET status='pending' WHERE run_id=? AND status='running'", (r["id"],))
        return len(rows)

    def set_context(self, rid: str, context: Dict[str, Any]) -> None:
        self.update_run(rid, context_json=json.dumps(context, default=str))

    # --- steps --------------------------------------------------------------------------

    def init_steps(self, rid: str, steps: List[dict]) -> None:
        for i, s in enumerate(steps):
            self._x("INSERT OR IGNORE INTO steps (run_id, idx, name, kind, status) VALUES (?,?,?,?,?)",
                    (rid, i, s["name"], s["kind"], "pending"))

    def steps(self, rid: str) -> List[dict]:
        return [dict(r) for r in self._q("SELECT * FROM steps WHERE run_id=? ORDER BY idx", (rid,))]

    def update_step(self, rid: str, idx: int, **fields: Any) -> None:
        self._x(f"UPDATE steps SET {', '.join(f'{k}=?' for k in fields)} WHERE run_id=? AND idx=?",
                (*fields.values(), rid, idx))

    def add_tokens(self, rid: str, idx: int, inp: int, out: int, reported: bool) -> None:
        self._x("UPDATE steps SET input_tokens=input_tokens+?, output_tokens=output_tokens+?, "
                "tokens_reported=MAX(tokens_reported, ?) WHERE run_id=? AND idx=?",
                (inp, out, 1 if reported else 0, rid, idx))

    def token_totals(self, story_id: Optional[str] = None) -> dict:
        sql = ("SELECT r.kind, COALESCE(SUM(s.input_tokens),0) AS i, COALESCE(SUM(s.output_tokens),0) AS o, "
               "COALESCE(MAX(s.tokens_reported),0) AS rep FROM steps s JOIN runs r ON r.id=s.run_id")
        args: tuple = ()
        if story_id:
            sql += " WHERE r.story_id=?"
            args = (story_id,)
        sql += " GROUP BY r.kind"
        out = {"analysis": {"input": 0, "output": 0}, "implementation": {"input": 0, "output": 0},
               "pr_review": {"input": 0, "output": 0}, "any_reported": False}
        for r in self._q(sql, args):
            out[r["kind"]] = {"input": r["i"], "output": r["o"]}
            out["any_reported"] = out["any_reported"] or bool(r["rep"])
        return out

    # --- events -------------------------------------------------------------------------

    def event(self, rid: str, kind: str, text: str, step: Optional[str] = None) -> int:
        return self._x("INSERT INTO events (run_id, ts, step, kind, text) VALUES (?,?,?,?,?)",
                       (rid, now(), step, kind, text))

    def events(self, rid: str, after: int = 0, limit: int = 500) -> List[dict]:
        return [dict(r) for r in self._q(
            "SELECT * FROM events WHERE run_id=? AND id>? ORDER BY id LIMIT ?", (rid, after, limit))]

    # --- PR reviews -----------------------------------------------------------------------

    def create_pr_review(self, rid: str, **fields: Any) -> None:
        cols = {"run_id": rid, "created_at": now(), "updated_at": now(), **fields}
        self._x(f"INSERT INTO pr_reviews ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                tuple(cols.values()))

    def update_pr_review(self, rid: str, **fields: Any) -> None:
        if not fields:
            return
        fields["updated_at"] = now()
        for k in ("counts", "rounds"):
            if k in fields:
                fields[f"{k}_json"] = json.dumps(fields.pop(k), default=str)
        self._x(f"UPDATE pr_reviews SET {', '.join(f'{k}=?' for k in fields)} WHERE run_id=?",
                (*fields.values(), rid))

    def pr_review(self, rid: str) -> Optional[dict]:
        rows = self._q("SELECT p.*, r.status, r.story_id, r.error FROM pr_reviews p JOIN runs r ON r.id=p.run_id "
                       "WHERE p.run_id=?", (rid,))
        return _pr_dict(rows[0]) if rows else None

    def pr_reviews(self, repo: Optional[str] = None, branch: Optional[str] = None, limit: int = 50) -> List[dict]:
        sql = ("SELECT p.*, r.status, r.story_id, r.error FROM pr_reviews p JOIN runs r ON r.id=p.run_id")
        where, args = [], []
        if repo:
            where.append("p.repo=?")
            args.append(repo)
        if branch:
            where.append("p.branch=?")
            args.append(branch)
        sql += (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY p.created_at DESC LIMIT ?"
        return [_pr_dict(r) for r in self._q(sql, (*args, limit))]

    def findings(self, rid: str) -> List[dict]:
        return [dict(r) for r in self._q("SELECT * FROM pr_findings WHERE run_id=? ORDER BY code", (rid,))]

    def add_finding(self, rid: str, repo: str, branch: str, f: dict, round_no: int) -> str:
        """Insert a finding with the run's next code (F01, F02 ...). Returns the code."""
        with self._lock:
            n = self._q("SELECT COUNT(*) AS n FROM pr_findings WHERE run_id=?", (rid,))[0]["n"]
            code = f"F{n + 1:02d}"
            cols = {"run_id": rid, "code": code, "repo": repo, "branch": branch,
                    "first_round": round_no, "last_round": round_no, "created_at": now(), "updated_at": now()}
            for k in ("fingerprint", "severity", "category", "file", "line", "anchor", "title", "detail",
                      "suggestion", "source", "verification", "verify_note", "status", "late", "decided_by",
                      "decision_note", "fixed_in"):
                if k in f and f[k] is not None:
                    cols[k] = int(f[k]) if k == "late" else f[k]
            self._x(f"INSERT INTO pr_findings ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                    tuple(cols.values()))
        return code

    def update_finding(self, rid: str, code: str, **fields: Any) -> None:
        if not fields:
            return
        fields["updated_at"] = now()
        self._x(f"UPDATE pr_findings SET {', '.join(f'{k}=?' for k in fields)} WHERE run_id=? AND code=?",
                (*fields.values(), rid, code))

    def decided_findings(self, repo: str, branch: str, exclude_run: Optional[str] = None) -> List[dict]:
        """Human decisions from earlier reviews of this branch: what later reviews must treat as
        settled. The latest human decision per fingerprint wins, so a finding a person later
        re-opened or accepted is no longer settled."""
        rows = self._q("SELECT * FROM pr_findings WHERE repo=? AND branch=? AND run_id<>? AND "
                       "decided_by IN ('human','carried') ORDER BY updated_at DESC, run_id DESC",
                       (repo, branch, exclude_run or ""))
        seen, out = set(), []
        for r in rows:
            if r["fingerprint"] in seen:
                continue
            seen.add(r["fingerprint"])
            if r["status"] in ("wont_fix", "false_positive", "deferred"):
                out.append(dict(r))
        return out


def _pr_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["counts"] = json.loads(d.pop("counts_json")) if d.get("counts_json") else None
    d["rounds"] = json.loads(d.pop("rounds_json") or "[]")
    return d


def _run_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["context"] = json.loads(d.pop("context_json") or "{}")
    d["result"] = json.loads(d.pop("result_json")) if d.get("result_json") else None
    return d
