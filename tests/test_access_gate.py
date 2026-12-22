"""`spike serve --allow-network`: other machines need the access key; this computer does not."""
import argparse

import pytest
import uvicorn
from fastapi.testclient import TestClient

from spike.server.access_gate import COOKIE


@pytest.fixture
def served(tmp_path, monkeypatch):
    from spike import cli

    monkeypatch.setenv("SPIKE_HOME", str(tmp_path))
    monkeypatch.setenv("SPIKE_NO_KEYRING", "1")
    monkeypatch.delenv("SPIKE_API_TOKEN", raising=False)
    seen = {}
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: seen.update(app=app, **kw))

    def serve(host="0.0.0.0", token=None):
        if token:
            monkeypatch.setenv("SPIKE_API_TOKEN", token)
        cli.cmd_serve(argparse.Namespace(host=host, port=8740, start_local=False, open=False, allow_network=True))
        return seen["app"]
    return serve


def key_from(err: str) -> str:
    return err.split("?key=")[1].split()[0]


def test_another_machine_is_refused_without_the_key(served, capsys):
    app = served()
    client = TestClient(app)  # TestClient's client host is "testclient", not this computer
    assert client.get("/api/health").status_code == 200  # only says SPIKE is up
    r = client.get("/api/projects")
    assert r.status_code == 401 and r.json()["error"]["code"] == "access_key_required"
    assert client.post("/api/chat", json={"message": "hi"}).status_code == 401


def test_the_key_link_sets_a_cookie_and_leaves_the_address_bar(served, capsys):
    app = served()
    key = key_from(capsys.readouterr().err)
    client = TestClient(app)
    r = client.get(f"/api/projects?key={key}&x=1", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/api/projects?x=1"
    cookie = r.headers["set-cookie"]
    assert f"{COOKIE}=" in cookie and "HttpOnly" in cookie and "samesite=strict" in cookie.lower()
    assert client.get("/api/projects").status_code == 200  # the cookie now carries the key


def test_a_wrong_key_is_refused_and_sets_nothing(served, capsys):
    client = TestClient(served())
    r = client.get("/?key=guess", follow_redirects=False)
    assert r.status_code == 401 and "set-cookie" not in r.headers


def test_programs_use_a_bearer_key_and_spike_api_token_is_the_key(served, capsys):
    client = TestClient(served(token="s3cret-token"))
    assert "s3cret-token" not in capsys.readouterr().err  # never printed when the user chose it
    assert client.get("/api/projects", headers={"authorization": "Bearer s3cret-token"}).status_code == 200
    assert client.get("/api/projects", headers={"authorization": "Bearer nope"}).status_code == 401


def test_each_start_makes_a_new_random_key(served, capsys):
    served()
    first = key_from(capsys.readouterr().err)
    served()
    assert key_from(capsys.readouterr().err) != first and len(first) >= 30


def test_this_computer_needs_no_key(tmp_path, monkeypatch):
    from spike.server.app import create_app
    from spike.server.state import AppState

    monkeypatch.setenv("SPIKE_HOME", str(tmp_path))
    monkeypatch.setenv("SPIKE_NO_KEYRING", "1")
    app = create_app(AppState(), access_key="k" * 32)
    client = TestClient(app, client=("127.0.0.1", 50000))
    assert client.get("/api/projects").status_code == 200


def test_a_loopback_bind_has_no_gate(served, capsys):
    client = TestClient(served(host="127.0.0.1"), base_url="http://127.0.0.1:8740")
    assert "?key=" not in capsys.readouterr().err
    assert client.get("/api/projects").status_code == 200
