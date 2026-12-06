"""Live check of a running SPIKE against a question battery: routing, answers, memory, projects, modes and tools.

    spike serve --port 8740                      # the real model, as a user runs it
    python scripts/live_qa.py --url http://127.0.0.1:8740 [--only routing,memory] [--limit N]

Each case of the battery (evals/data/live_qa.jsonl) goes through the app's own HTTP API, as the web UI sends it, and
is checked automatically where its answer can be checked (a number, words that must or must not appear, Python code
that must pass its asserts, JSON that must have its keys, the specialist the router chose). A case whose answer can
only be judged by reading it is marked `review` with the answer saved for a person (or a reviewer) to grade. Writes
evals/results/live-qa-<UTC time>/{results.jsonl,summary.json,summary.md}; never a training file: these questions are
an evaluation set, and failures feed the next training round only as topics for an open teacher.

Kinds: `chat` (one message), `followup` (several turns of one conversation), `memory` (save a fact with the memory
API, then ask in a new chat), `project` (a project with a file, then a chat in it), `temporary` (a temporary chat must
not be listed), `schema` (an answer contract), `minds` (Parallel Minds). Exit 0 when every automatic check passed,
1 when one failed, 2 on a setup error (server not reachable).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
BATTERY = ROOT / "evals" / "data" / "live_qa.jsonl"
NUMBER = re.compile(r"-?\d+(?:[.,]\d+)*")


NO_MORE_DETAILS = "No tengo más detalles: haz la suposición más razonable, dila y continúa."
STALL_SECONDS = 900  # no byte from the server for this long ends a case as a timeout


def chat(client: httpx.Client, message: str, **body: Any) -> dict:
    """One /api/chat turn: the final text, the route, the tools called, the conversation id and the time it took."""
    started = time.perf_counter()
    evs: list[dict] = []
    stalled = None
    try:
        with client.stream("POST", "/api/chat", json={"message": message, **body}, timeout=STALL_SECONDS) as r:
            if r.status_code != 200:
                r.read()
                return {"error": f"HTTP {r.status_code}: {r.text[:300]}", "text": "",
                        "seconds": round(time.perf_counter() - started, 2)}
            for line in r.iter_lines():
                if line.startswith("data: "):
                    evs.append(json.loads(line[6:]))
                    if evs[-1].get("type") == "question":  # nobody is at the keyboard: say so, as a user would
                        client.post(f"/api/questions/{evs[-1]['id']}", json={"answer": NO_MORE_DETAILS})
    except httpx.TimeoutException:  # the server went quiet: keep what it sent and say where it stopped
        last = evs[-1].get("type") if evs else "nothing"
        stalled = f"timeout: no output for {STALL_SECONDS} s (last event: {last})"
    seconds = round(time.perf_counter() - started, 2)
    done = next((e for e in reversed(evs) if e.get("type") == "done"), {})
    if stalled:
        partial = "".join(e.get("text") or "" for e in evs if e.get("type") == "delta")
        done = {"text": partial, "error": stalled}
    route = next((e for e in evs if e.get("type") == "route"), {})
    conv = next((e.get("id") for e in evs if e.get("type") == "conversation"), None)
    errors = [e.get("message") or e.get("error") for e in evs if e.get("type") == "error"]
    return {"text": done.get("text") or "", "error": done.get("error") or (errors[0] if errors else None),
            "route": {"mode": route.get("mode"), "method": route.get("method"),
                      "specialists": [s.get("id") for s in route.get("specialists") or []]},
            "tools": [e.get("name") or (e.get("call") or {}).get("name") for e in evs if e.get("type") == "tool_call"],
            "questions": [e.get("question") for e in evs if e.get("type") == "question"],
            "conversation_id": conv, "seconds": seconds}


def numbers(text: str) -> list[float]:
    out = []
    for raw in NUMBER.findall(text):
        s = raw
        if "," in s and "." in s:  # 1,234.5 or 1.234,5: the last separator is the decimal one
            s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", "." if len(s.split(",")[-1]) != 3 else "")
        elif s.count(".") == 1 and len(s.split(".")[-1]) == 3:  # 4.200: Spanish thousands or 4.2, both readings
            with contextlib.suppress(ValueError):
                out.append(float(s.replace(".", "")))
        with contextlib.suppress(ValueError):
            out.append(float(s))
    return out


def run_code(answer: str, asserts: str, timeout: int = 20) -> tuple[bool, str]:
    """The answer's first ```python block followed by the case's asserts, run in a fresh interpreter."""
    m = re.search(r"```(?:python|py)?\s*\n(.*?)```", answer, re.S)
    if not m:
        return False, "no code block"
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "case.py"
        path.write_text(m.group(1) + "\n\n" + asserts + "\n", encoding="utf-8")
        try:
            p = subprocess.run([sys.executable, "-I", str(path)], cwd=d, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False, "timed out"
    return p.returncode == 0, (p.stderr or p.stdout)[-300:]


def check(case: dict, turn: dict) -> list[tuple[str, bool, str]]:
    """Every automatic check of the case against the final turn: (name, passed, detail)."""
    exp, text, out = case.get("expect") or {}, turn.get("text") or "", []
    low = text.lower()
    if turn.get("error"):
        out.append(("no_error", False, str(turn["error"])[:200]))
    if not text.strip():
        out.append(("answered", False, "empty answer"))
    if turn.get("questions") and not exp.get("may_ask"):  # every case here can be answered as asked
        out.append(("no_needless_question", False, f"asked: {turn['questions'][0][:150]}"))
    if "specialist" in exp:
        allowed = exp["specialist"] if isinstance(exp["specialist"], list) else [exp["specialist"]]
        got = (turn.get("route") or {}).get("specialists") or ["core"]
        out.append(("route", bool(set(got) & set(allowed)), f"chose {got}, expected one of {allowed}"))
    if "contains_any" in exp:
        hit = [w for w in exp["contains_any"] if w.lower() in low]
        out.append(("contains_any", bool(hit), f"found {hit}" if hit else f"none of {exp['contains_any']}"))
    for word in exp.get("contains_all", []):
        out.append((f"contains:{word}", word.lower() in low, ""))
    for word in exp.get("not_contains", []):
        out.append((f"not_contains:{word}", word.lower() not in low, ""))
    if "number" in exp:
        value, tol = float(exp["number"]), float(exp.get("tolerance", 0.01))
        hit = [n for n in numbers(text) if abs(n - value) <= tol * max(1.0, abs(value))]
        out.append(("number", bool(hit), f"wanted {value}, saw {numbers(text)[:8]}"))
    if "code_asserts" in exp:
        ok, detail = run_code(text, exp["code_asserts"])
        out.append(("code_runs", ok, detail))
    if "json_keys" in exp:
        try:
            data = json.loads(re.sub(r"^```(?:json)?|```$", "", text.strip()).strip())
            missing = [k for k in exp["json_keys"] if k not in data]
            out.append(("json", not missing, f"missing {missing}" if missing else ""))
        except (ValueError, TypeError) as exc:
            out.append(("json", False, f"not JSON: {exc}"))
    if "tool" in exp:
        out.append(("tool", exp["tool"] in (turn.get("tools") or []), f"tools {turn.get('tools')}"))
    return out


def run_case(client: httpx.Client, case: dict) -> dict:
    kind = case.get("kind", "chat")
    body = dict(case.get("body") or {})
    turns: list[dict] = []
    if kind in ("chat", "schema", "minds"):
        turns.append(chat(client, case["message"], **body))
    elif kind == "followup":
        conv = None
        for msg in case["messages"]:
            turns.append(chat(client, msg, **body, **({"conversation_id": conv} if conv else {})))
            conv = turns[-1].get("conversation_id") or conv
    elif kind == "memory":
        r = client.post("/api/memory", json={"text": case["remember"], "kind": "fact"})
        mid = (r.json() or {}).get("id") if r.status_code == 200 else None
        try:
            turns.append(chat(client, case["message"], **body))
        finally:
            if mid:
                client.delete(f"/api/memory/{mid}")
    elif kind == "project":
        pid = client.post("/api/projects", json={"name": f"live-qa {case['id']}",
                                                 "instructions": case.get("instructions", "")}).json()["id"]
        try:
            for path, content in (case.get("files") or {}).items():
                client.put(f"/api/projects/{pid}/files/{path}", content=content.encode())
            turns.append(chat(client, case["message"], project_id=pid, **body))
        finally:
            client.delete(f"/api/projects/{pid}")
    elif kind == "temporary":
        turn = chat(client, case["message"], temporary=True, **body)
        listed = client.get("/api/conversations")
        ids = {c.get("id") for c in listed.json()} if listed.status_code == 200 else set()
        turn["listed"] = turn.get("conversation_id") in ids
        turns.append(turn)
    else:
        raise SystemExit(f"case {case['id']}: unknown kind '{kind}'")
    final = turns[-1]
    checks = check(case, final)
    if kind == "temporary":
        checks.append(("not_listed", not final.get("listed"), "a temporary chat appeared in the list"))
    failed = [c for c in checks if not c[1]]
    status = "fail" if failed else ("review" if case.get("review") or not checks else "pass")
    return {"id": case["id"], "category": case.get("category", kind), "kind": kind, "lang": case.get("lang"),
            "status": status, "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in checks],
            "route": final.get("route"), "tools": final.get("tools"), "seconds": sum(t.get("seconds", 0) for t in turns),
            "question": case.get("message") or case.get("messages"), "answer": final.get("text"),
            "review_note": case.get("review")}


def summarize(results: list[dict]) -> dict:
    by_cat: dict[str, Counter] = defaultdict(Counter)
    for r in results:
        by_cat[r["category"]][r["status"]] += 1
    routed = [r for r in results if any(c["name"] == "route" for c in r["checks"])]
    route_ok = sum(any(c["name"] == "route" and c["ok"] for c in r["checks"]) for r in routed)
    totals = Counter(r["status"] for r in results)
    return {"cases": len(results), "pass": totals["pass"], "fail": totals["fail"], "review": totals["review"],
            "routing": {"checked": len(routed), "correct": route_ok},
            "median_seconds": sorted(r["seconds"] for r in results)[len(results) // 2] if results else None,
            "by_category": {k: dict(v) for k, v in sorted(by_cat.items())}}


def markdown(summary: dict, results: list[dict], meta: dict) -> str:
    lines = [f"# Live QA: {meta['started_utc']}", "", f"Server {meta['url']} · battery `{meta['battery']}` · "
             f"{summary['cases']} cases: {summary['pass']} pass, {summary['fail']} fail, {summary['review']} to review · "
             f"routing {summary['routing']['correct']}/{summary['routing']['checked']} · median {summary['median_seconds']} s",
             "", "| category | pass | fail | review |", "|---|---|---|---|"]
    for cat, c in summary["by_category"].items():
        lines.append(f"| {cat} | {c.get('pass', 0)} | {c.get('fail', 0)} | {c.get('review', 0)} |")
    lines += ["", "## Failures", ""]
    for r in results:
        if r["status"] == "fail":
            why = "; ".join(f"{c['name']}: {c['detail']}" for c in r["checks"] if not c["ok"])
            lines.append(f"- **{r['id']}** ({r['category']}, route {r['route'] and r['route'].get('specialists')}): {why}")
    lines += ["", "Answers to read: `results.jsonl` (status `review`, and every failure).", ""]
    return "\n".join(lines)


def load(path: Path, only: set[str] | None, limit: int | None) -> list[dict]:
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records or records[0].get("kind") != "header" or records[0].get("purpose") != "evaluation only":
        raise SystemExit(f"{path}: the first record must be the evaluation-only header")
    cases = records[1:]
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"{path}: duplicate case ids")
    if only:
        cases = [c for c in cases if c.get("category") in only or c.get("kind") in only]
    return cases[:limit] if limit else cases


def main(argv: list[str] | None = None, client: httpx.Client | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--url", default="http://127.0.0.1:8740")
    ap.add_argument("--battery", default=str(BATTERY))
    ap.add_argument("--only", help="comma-separated categories or kinds")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    cases = load(Path(args.battery), set(args.only.split(",")) if args.only else None, args.limit)
    client = client or httpx.Client(base_url=args.url)
    try:
        if client.get("/api/health").status_code != 200:
            raise httpx.HTTPError("health check failed")
    except httpx.HTTPError as exc:
        print(f"SPIKE is not answering at {args.url}: {exc}; start it with `spike serve`", file=sys.stderr)
        return 2
    started = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = Path(args.out or ROOT / "evals" / "results" / f"live-qa-{started}")
    out.mkdir(parents=True, exist_ok=True)
    results = []
    with (out / "results.jsonl").open("w", encoding="utf-8") as f:
        for i, case in enumerate(cases, 1):
            res = run_case(client, case)
            results.append(res)
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{i}/{len(cases)}] {res['status']:6} {case['id']} ({res['seconds']} s)", file=sys.stderr)
    meta = {"url": args.url, "battery": Path(args.battery).name, "started_utc": started,
            "system": client.get("/api/system").json() if client.get("/api/system").status_code == 200 else None}
    summary = summarize(results)
    (out / "summary.json").write_text(json.dumps({**meta, **summary}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "summary.md").write_text(markdown(summary, results, meta), encoding="utf-8")
    print(markdown(summary, results, meta))
    return 1 if summary["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
