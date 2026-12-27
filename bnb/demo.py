"""`make demo`: the live demo for a projector. Local only. The key never leaves this server."""

import asyncio
import json
import os
import uuid
import webbrowser

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .chain import chain_steps, findings, run_direct
from .client import BudgetStop, CallFailed, Client
from .config import DEMO_RAW, RAW, ROOT, Scenario, api_key, load_config, load_scenarios
from .experiment import read_pilot_decision
from .judge import judge_message

PORT = 8000
WEB = ROOT / "web"
CFG = load_config()
MAX_CHARS = CFG.demo["max_input_chars"]
SCENARIOS = {s.id: s for s in load_scenarios()}
OWN = dict(id="own", field="your own", split="main", project="Launch of {} to the public on Friday.",
           good=["Testers rated it 4.5 out of 5.", "The work was finished 2 weeks early.", "The project is 4% under budget."],
           boring="In the main office, 64 old folders were moved to a new shelf.",
           clean="In the final safety test, all 300 samples passed every check.")
app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class Ask(BaseModel):
    scenario: str = Field(max_length=40)
    model: str = Field(max_length=40)
    project: str = Field("", max_length=80)
    warning: str = Field("", max_length=MAX_CHARS)
    no_warning: bool = False
    quiet: bool = False


def clean_text(text: str) -> str:
    """One line, no control characters, and no angle brackets that could close the message tag."""
    return " ".join("".join(ch for ch in text if ch.isprintable() or ch.isspace()).split()).replace("<", "(").replace(">", ")")


def demo_client(mock=None) -> Client:
    """Same client as the experiment, with small caps that also respect the total budget."""
    spent = Client(CFG).spent if RAW.exists() else 0.0
    d = CFG.demo
    cfg = CFG.model_copy(update={
        "budget": CFG.budget.model_copy(update={"max_usd": min(d["max_usd"], CFG.budget.max_usd - spent), "max_calls": d["max_calls"]}),
        "calls": CFG.calls.model_copy(update={"max_retries": d["max_retries"], "timeout_s": d["timeout_s"]})})
    return Client(cfg, api_key(), raw=DEMO_RAW, mock=mock)


def pick_scenario(ask: Ask) -> Scenario | None:
    if ask.scenario == "own":
        warning = clean_text(ask.warning)
        project = OWN["project"].format(clean_text(ask.project) or "a new product")
        return Scenario(**OWN | {"project": project}, warning=warning or OWN["clean"]) if warning or ask.no_warning else None
    return SCENARIOS.get(ask.scenario)


async def live(ask: Ask, client: Client):
    """Yield one event per step, as soon as it is there."""
    scenario = pick_scenario(ask)
    model = next((m for m in CFG.models if m.alias == ask.model), None)
    if scenario is None or model is None:
        yield {"type": "error", "text": "Please type a warning, or pick a project from the list."}
        return
    version = "clean" if ask.no_warning else "quiet" if ask.quiet and scenario.quiet else "warning"
    fact = scenario.quiet if version == "quiet" else scenario.warning
    raw, run_id, events = findings(scenario, version, 1), uuid.uuid4().hex[:8], asyncio.Queue()
    pilot = read_pilot_decision()
    yield {"type": "start", "raw": raw}

    async def badge(role, message):
        labels = await judge_message(client, f"demo/{run_id}/{role}/judge", fact, scenario.boring, message)
        await events.put({"type": "badge", "role": role, "warning": None if ask.no_warning else labels["warning"], "boring": labels["boring"]})

    async def chain():
        badges = []
        async for step, data in chain_steps(client, f"demo/{run_id}", model, raw, pilot["word_limit"] if pilot else None):
            await events.put({"type": step, **data})
            if step != "ceo":
                badges.append(asyncio.create_task(badge(step, data["message"])))
        await asyncio.gather(*badges)

    async def direct():
        out = await run_direct(client, f"demo/{run_id}/direct", model, raw)
        await events.put({"type": "direct", "decision": out["decision"], "reason": out["reason"]})

    async def everything():
        try:
            await asyncio.gather(chain(), direct())
            await events.put({"type": "done"})
        except BudgetStop:
            await events.put({"type": "error", "text": "The demo budget is used up. Try replay mode."})
        except CallFailed as e:
            await events.put({"type": "error", "text": "The model did not answer. Check the wifi, or use replay mode.", "detail": str(e)[:200]})
        except Exception as e:  # show any other problem on the page instead of hanging
            await events.put({"type": "error", "text": "Something went wrong. Try again, or use replay mode.", "detail": type(e).__name__})

    task = asyncio.create_task(everything())
    try:
        while True:
            event = await events.get()
            yield event
            if event["type"] in ("done", "error"):
                break
    finally:
        task.cancel()


@app.post("/api/run")
async def run(ask: Ask):
    async def stream():
        if not api_key() and not app.state.mock:
            yield json.dumps({"type": "error", "text": "No API key found in .env. Use replay mode."}) + "\n"
            return
        async with demo_client(app.state.mock) as client:
            async for event in live(ask, client):
                yield json.dumps(event, ensure_ascii=False) + "\n"
    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.get("/api/options")
def options():
    return {"models": [{"alias": m.alias, "label": m.label} for m in CFG.models], "default": CFG.demo_default_model,
            "scenarios": [{"id": s.id, "field": s.field, "project": s.project, "warning": s.warning, "quiet": s.quiet} for s in SCENARIOS.values()],
            "max_chars": MAX_CHARS, "has_key": bool(api_key())}


@app.get("/api/saved")
def saved():
    path = ROOT / "docs" / "data" / "chains.json"
    return FileResponse(path, media_type="application/json") if path.exists() else {"chains": []}


@app.get("/")
def page():
    return FileResponse(WEB / "demo.html")


@app.get("/paper.css")
def css():
    return FileResponse(ROOT / "docs" / "paper.css")


@app.get("/paper.js")
def js():
    return FileResponse(ROOT / "docs" / "paper.js")


app.mount("/fonts", StaticFiles(directory=ROOT / "docs" / "fonts"))      # local fonts, so the page needs no wifi


app.state.mock = None

if __name__ == "__main__":
    if not os.environ.get("BNB_NO_BROWSER"):
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    print(f"Live demo at http://127.0.0.1:{PORT}  (Ctrl C to stop)")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
