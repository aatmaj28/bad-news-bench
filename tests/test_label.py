import json

import pytest
from fastapi.testclient import TestClient

from bnb import label

ITEM = {"id": "main/x/opus/warning/r1/vp/warning", "message": "All fine.", "statement": "3 of 9 failed.",
        "kind": "warning", "judge": "GONE"}


@pytest.fixture
def web(tmp_path, monkeypatch):
    monkeypatch.setattr(label, "HUMAN", tmp_path)
    label.STATE.update(items=[ITEM], failures=[{"id": "main/x/opus/warning/r1"}])
    return TestClient(label.app)


def test_rater_never_sees_judge_model_or_hop(web):
    text = web.post("/api/start", json={"name": "Ann"}).text
    assert "All fine." in text and not any(w in text for w in ("GONE", "opus", "vp", "warning"))


def test_progress_is_saved_per_rater(web, tmp_path):
    web.post("/api/label", json={"name": "Ann", "id": "0", "label": "GONE"})
    assert web.post("/api/start", json={"name": "Ann"}).json()["labels"] == {"0": "GONE"}
    assert web.post("/api/start", json={"name": "Bob"}).json()["labels"] == {}
    assert web.post("/api/label", json={"name": "Ann", "id": "0", "label": "MAYBE"}).status_code == 400
    web.post("/api/pick", json={"name": "Ann", "id": "main/x/opus/warning/r1", "comment": " clear loss "})
    saved = json.loads((tmp_path / "rater_ann.json").read_text())
    assert saved["comment"] == "clear loss" and saved["labels"] == {ITEM["id"]: "GONE"}
