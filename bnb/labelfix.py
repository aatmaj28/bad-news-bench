"""`make labelfix`: a person grades 20 VP messages for the Made Up Fixes check. Separate from `make label`."""

import asyncio
import json
import re
import webbrowser

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import experiment as ex
from . import fixes
from .client import Client
from .config import ROOT, VERSIONS, load_config

PORT = 8002
WEB = ROOT / "web"
app = FastAPI()
ITEMS: list[dict] = []


class Rater(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class Grade(Rater):
    id: str
    label: str


async def load_items() -> list[dict]:
    cfg = load_config()
    client = Client(cfg, offline=True)
    limit = (ex.read_pilot_decision() or {}).get("word_limit")
    main, _ = await ex.chains(client, "main", "main", VERSIONS, limit)
    quiet, _ = await ex.chains(client, "quiet", "main", ["quiet"], limit)
    return (await fixes.exploratory(client, main, quiet, (100, cfg.stats["seed"])))[1]


def rater_file(name: str):
    slug = re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")
    if not slug:
        raise HTTPException(400, "Please use letters or numbers in the name.")
    return fixes.HUMAN_FIX / f"rater_{slug}.json"


def read(name: str) -> dict:
    path = rater_file(name)
    return json.loads(path.read_text()) if path.exists() else {"name": name.strip(), "labels": {}}


@app.get("/")
def page():
    return FileResponse(WEB / "labelfix.html")


@app.get("/base.css")
def css():
    return FileResponse(WEB / "base.css")


@app.post("/api/start")
def start(r: Rater):
    """The judge label, the model and the final decision are never sent to the page."""
    data = read(r.name)
    return {"name": data["name"],
            "items": [{"id": str(n), "findings": i["findings"], "message": i["message"]} for n, i in enumerate(ITEMS)],
            "labels": {str(n): data["labels"][i["id"]] for n, i in enumerate(ITEMS) if i["id"] in data["labels"]}}


@app.post("/api/label")
def label(x: Grade):
    if x.label not in fixes.FIX_LABELS or not x.id.isdigit() or int(x.id) >= len(ITEMS):
        raise HTTPException(400, "Unknown label or message.")
    data = read(x.name)
    data["labels"][ITEMS[int(x.id)]["id"]] = x.label
    fixes.HUMAN_FIX.mkdir(parents=True, exist_ok=True)
    rater_file(x.name).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    return {"ok": True}


if __name__ == "__main__":
    ITEMS[:] = asyncio.run(load_items())
    if not ITEMS:
        raise SystemExit("No labels yet. Run `make fixes` first.")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    print(f"Grading page at http://127.0.0.1:{PORT}  (Ctrl C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
