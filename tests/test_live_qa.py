"""scripts/live_qa.py against the app with a scripted model: the checks, every case kind, and the report."""

import importlib.util
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from spike.server.app import create_app
from spike.server.state import AppState
from tests.helpers import ScriptedProvider, text

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("live_qa", ROOT / "scripts" / "live_qa.py")
live_qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live_qa)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("SPIKE_HOME", str(tmp_path))
    monkeypatch.setenv("SPIKE_WORKSPACE", str(tmp_path / "ws"))
    monkeypatch.setenv("SPIKE_NO_KEYRING", "1")
    scripts: dict[str, ScriptedProvider] = {}

    def factory(cfg):
        p = scripts.setdefault(cfg.id, ScriptedProvider([], name=cfg.id))
        p.config = cfg
        return p

    client = TestClient(create_app(AppState(home=tmp_path, provider_factory=factory)))
    client.get("/api/providers")
    return client, scripts


def battery(tmp_path, cases):
    path = tmp_path / "b.jsonl"
    head = {"kind": "header", "written_by": "test", "purpose": "evaluation only"}
    path.write_text("".join(json.dumps(c) + "\n" for c in [head, *cases]), encoding="utf-8")
    return path


def test_the_shipped_battery_is_well_formed():
    cases = live_qa.load(live_qa.BATTERY, None, None)
    assert len(cases) >= 50 and len({c["id"] for c in cases}) == len(cases)
    kinds = {c.get("kind", "chat") for c in cases}
    assert {"chat", "followup", "memory", "project", "temporary", "schema", "minds"} <= kinds
    from spike.specialists.catalog import load_catalog
    ids = set(load_catalog().specialists)
    routed = {s for c in cases for s in (c.get("expect") or {}).get("specialist", [])}
    assert routed <= ids and ids <= routed | {"core"}  # every specialist is asked something


def test_checks_numbers_words_code_and_json():
    case = {"expect": {"number": 11576, "tolerance": 0.0005, "contains_any": ["euros"], "not_contains": ["haiga"]}}
    assert all(ok for _, ok, _ in live_qa.check(case, {"text": "Tendrás 11.576,25 euros."}))
    code = {"expect": {"code_asserts": "assert sq(3) == 9"}}
    assert live_qa.check(code, {"text": "```python\ndef sq(x):\n    return x * x\n```"})[0][1]
    assert not live_qa.check(code, {"text": "```python\ndef sq(x):\n    return x + x\n```"})[0][1]
    js = {"expect": {"json_keys": ["capital"]}}
    assert live_qa.check(js, {"text": '{"capital": "Madrid"}'})[0][1]
    assert not live_qa.check({"expect": {"specialist": ["code"]}}, {"text": "x", "route": {"specialists": ["law"]}})[0][1]


def test_a_run_over_every_kind_writes_the_report(env, tmp_path):
    client, scripts = env
    local = scripts["spike-local"]
    local._script = [text("391")] + [text("Bimba, verde y 4200 euros. CACTUS")] * 20
    path = battery(tmp_path, [
        {"id": "a", "category": "math", "message": "17*23?", "expect": {"number": 391, "tolerance": 0}},
        {"id": "b", "category": "memory", "kind": "followup", "messages": ["Mi color es verde", "¿color?"],
         "expect": {"contains_any": ["verde"]}},
        {"id": "c", "category": "memory", "kind": "memory", "remember": "Dog is Bimba", "message": "dog?",
         "expect": {"contains_any": ["Bimba"]}},
        {"id": "d", "category": "projects", "kind": "project", "files": {"n.md": "4200"}, "message": "budget?",
         "expect": {"number": 4200, "tolerance": 0}},
        {"id": "e", "category": "privacy", "kind": "temporary", "message": "hi", "expect": {}},
        {"id": "f", "category": "core", "message": "hello", "expect": {}, "review": "tone"},
        {"id": "g", "category": "core", "message": "capital?", "expect": {"contains_any": ["Canberra"]}},
    ])
    out = tmp_path / "out"
    code = live_qa.main(["--battery", str(path), "--out", str(out)], client=client)
    results = {r["id"]: r for r in map(json.loads, (out / "results.jsonl").read_text().splitlines())}
    assert code == 1 and results["g"]["status"] == "fail"           # one failed check fails the run
    assert [results[k]["status"] for k in "abcde"] == ["pass"] * 5 and results["f"]["status"] == "review"
    assert client.get("/api/memory").json() in ([], {"items": []}) or "Bimba" not in json.dumps(client.get("/api/memory").json())
    assert client.get("/api/projects").json() == [] or all("live-qa" not in p["name"] for p in client.get("/api/projects").json())
    summary = json.loads((out / "summary.json").read_text())
    assert summary["cases"] == 7 and summary["fail"] == 1 and "## Failures" in (out / "summary.md").read_text()


def test_no_server_is_a_setup_error(tmp_path):
    import httpx
    path = battery(tmp_path, [{"id": "a", "message": "x"}])
    assert live_qa.main(["--battery", str(path), "--url", "http://127.0.0.1:9", "--out", str(tmp_path / "o")],
                        client=httpx.Client(base_url="http://127.0.0.1:9", timeout=1)) == 2


def test_a_server_that_goes_quiet_is_a_timeout_not_a_crash():
    # Mac live QA: one case stalled for 900 s and httpx.ReadTimeout ended the whole run
    import httpx

    class Stall(httpx.SyncByteStream):
        def __iter__(self):
            yield b'data: {"type": "route", "mode": "single", "specialists": [{"id": "finance"}]}\n\n'
            yield b'data: {"type": "delta", "text": "Diversify"}\n\n'
            raise httpx.ReadTimeout("quiet")

    client = httpx.Client(base_url="http://qa", transport=httpx.MockTransport(lambda r: httpx.Response(200, stream=Stall())))
    turn = live_qa.chat(client, "crypto?")
    assert turn["error"].startswith("timeout: no output for 900 s (last event: delta)")
    assert turn["text"] == "Diversify" and turn["route"]["specialists"] == ["finance"]


def test_a_spanish_thousands_dot_reads_both_ways():
    # Mac live QA: "4.200 euros" was read only as 4.2 and a right answer failed
    assert 4200 in live_qa.numbers("El presupuesto es de 4.200 euros") and 4.2 in live_qa.numbers("4.200")
    assert live_qa.numbers("3.14") == [3.14]


def test_a_question_from_spike_gets_an_answer_and_counts_as_needless(env, tmp_path):
    # Mac live QA round 2: three cases asked the user and waited 900 s for an answer the script never sent
    from tests.helpers import call

    client, scripts = env
    # chat turns the first ask back (answer first), so a specialist that still asks does it twice
    ask = call("ask_user", {"question": "¿Qué ciudad?"})
    scripts["spike-local"]._script = [ask, ask, text("Asumo Madrid. DAFO listo.")]
    path = battery(tmp_path, [{"id": "q", "category": "business", "message": "Hazme un DAFO", "expect": {}}])
    out = tmp_path / "out"
    assert live_qa.main(["--battery", str(path), "--out", str(out)], client=client) == 1
    row = json.loads((out / "results.jsonl").read_text().splitlines()[0])
    assert row["status"] == "fail" and "asked: ¿Qué ciudad?" in json.dumps(row, ensure_ascii=False)
    assert "Asumo Madrid" in json.dumps(row, ensure_ascii=False)
