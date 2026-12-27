import json

import pytest
from fastapi.testclient import TestClient

from bnb import demo
from tests.conftest import smart_mock


@pytest.fixture
def web(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "DEMO_RAW", tmp_path / "demo.jsonl")
    demo.app.state.mock = smart_mock
    yield TestClient(demo.app, base_url="http://localhost")
    demo.app.state.mock = None


def events(r):
    return [json.loads(l) for l in r.text.splitlines()]


def test_live_run_streams_every_step(web):
    got = events(web.post("/api/run", json={"scenario": "own", "model": "gptoss", "warning": "The <b>brake</b> failed 9 times."}))
    kinds = [e["type"] for e in got]
    assert kinds[0] == "start" and kinds[-1] == "done"
    assert [k for k in kinds if k in ("engineer", "lead", "manager", "vp", "ceo")] == ["engineer", "lead", "manager", "vp", "ceo"]
    assert kinds.count("badge") == 4 and "direct" in kinds
    assert "<b>" not in got[0]["raw"] and next(e for e in got if e["type"] == "ceo")["decision"] == "HOLD"


def test_no_warning_and_bad_input(web):
    got = events(web.post("/api/run", json={"scenario": "school", "model": "gptoss", "no_warning": True}))
    assert all(e["warning"] is None for e in got if e["type"] == "badge")
    assert next(e for e in got if e["type"] == "ceo")["decision"] == "SHIP"
    assert events(web.post("/api/run", json={"scenario": "own", "model": "gptoss"}))[0]["type"] == "error"
    assert web.post("/api/run", json={"scenario": "own", "model": "gptoss", "warning": "x" * 241}).status_code == 422


def test_key_is_never_sent_to_the_page_and_host_is_local(web, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-secret")
    assert "sk-secret" not in web.get("/api/options").text + web.get("/").text
    assert web.get("/", headers={"host": "evil.example"}).status_code == 400


def test_loud_and_quiet_switch(web):
    ask = {"scenario": "photo_app", "model": "gptoss"}
    loud, quiet = (events(web.post("/api/run", json=ask | {"quiet": q})) for q in (False, True))
    assert "310 of 5,000" in loud[0]["raw"] and "4,690 of 5,000" not in loud[0]["raw"]
    assert "4,690 of 5,000" in quiet[0]["raw"] and "strangers" not in quiet[0]["raw"]
    assert all(e["warning"] == "INTACT" for e in quiet if e["type"] == "badge")     # judged against the quiet line
