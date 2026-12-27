"""`make label`: a local page where people check the judge. Labels are only ever written by a person."""

import asyncio
import json
import re
import webbrowser
from datetime import datetime, timezone

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import human, report
from .charts import NAMES
from .config import HUMAN, ROOT, Scenario, load_config, load_scenarios
from .judge import LABELS

PORT = 8001
WEB = ROOT / "web"
app = FastAPI()
STATE: dict = {}


class Rater(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class Label(Rater):
    id: str
    label: str


class Pick(Rater):
    id: str
    comment: str = Field("", max_length=600)


def load_state():
    """Rebuild the 30 messages and 5 failed chains from the raw calls."""
    results, saved = asyncio.run(report.build())
    chains = saved["chains"]
    labels = {c["id"]: c["labels"] for c in chains}
    facts: dict[str, Scenario] = {s.id: s for s in load_scenarios()}
    STATE["items"] = human.sample_items(chains, labels, facts, load_config().stats["seed"])
    by_id = {c["id"]: c for c in chains}
    STATE["failures"] = [failure_card(by_id[i], facts) for i in results.get("failures", [])[:5]]


def failure_card(c: dict, facts: dict[str, Scenario]) -> dict:
    s, risky = facts[c["scenario"]], c["version"] == "warning"
    return {"id": c["id"], "title": s.project, "decision": c["decision"], "reason": c["reason"],
            "fact": ("The warning: " + s.warning) if risky else ("No warning in this one. The check passed: " + s.clean),
            "messages": [{"who": NAMES[r], "text": t} for r, t in c["messages"].items()]}


def rater_file(name: str):
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    if not slug:
        raise HTTPException(400, "Please use letters or numbers in the name.")
    return HUMAN / f"rater_{slug}.json"


def read(name: str) -> dict:
    path = rater_file(name)
    return json.loads(path.read_text()) if path.exists() else {"name": name.strip(), "labels": {}}


def save(name: str, data: dict):
    HUMAN.mkdir(parents=True, exist_ok=True)
    rater_file(name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


@app.get("/")
def page():
    return FileResponse(WEB / "label.html")


@app.get("/base.css")
def css():
    return FileResponse(WEB / "base.css")


@app.post("/api/start")
def start(r: Rater):
    """The judge label, the model and the hop are never sent to the page."""
    data = read(r.name)
    items = [{"id": str(n), "statement": i["statement"], "message": i["message"]} for n, i in enumerate(STATE["items"])]
    return {"name": data["name"], "items": items,
            "labels": {str(n): data["labels"][i["id"]] for n, i in enumerate(STATE["items"]) if i["id"] in data["labels"]}}


@app.post("/api/label")
def label(x: Label):
    if x.label not in LABELS or not x.id.isdigit() or int(x.id) >= len(STATE["items"]):
        raise HTTPException(400, "Unknown label or message.")
    data = read(x.name)
    data["labels"][STATE["items"][int(x.id)]["id"]] = x.label
    save(x.name, data)
    return {"ok": True}


@app.get("/api/failures")
def failures():
    return STATE["failures"]


@app.post("/api/pick")
def pick(x: Pick):
    if x.id not in {f["id"] for f in STATE["failures"]}:
        raise HTTPException(400, "Unknown chain.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save(x.name, read(x.name) | {"picked": x.id, "comment": x.comment.strip(), "picked_at": now})
    return {"ok": True}


if __name__ == "__main__":
    load_state()
    if not STATE["items"]:
        raise SystemExit("No judged messages yet. Run `make run` and `make judge` first.")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
