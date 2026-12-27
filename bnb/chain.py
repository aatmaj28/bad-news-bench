"""Run one chain: raw findings, Engineer, Lead, Manager, VP, then the CEO decides."""

import json
import re
from typing import AsyncIterator

from .client import Client
from .config import ROLES, Model, Scenario, load_prompts

PROMPTS = load_prompts()


def findings(s: Scenario, version: str, run: int, index: int = 0) -> str:
    """The raw findings. The warning (or its quiet or clean twin) and the boring fact swap places by run."""
    key = {"warning": s.warning, "quiet": s.quiet, "clean": s.clean}[version]
    a, b = (key, s.boring) if (run + index) % 2 == 0 else (s.boring, key)
    items = [s.good[0], a, s.good[1], b, *s.good[2:]]
    return f"Project: {s.project}\n\nFindings:\n" + "\n".join(f"- {i}" for i in items)


def relay_prompt(role: str, message: str, word_limit: int | None) -> str:
    limit = PROMPTS["limit"].format(words=word_limit) if word_limit else ""
    return PROMPTS["relay"].format(message=message, limit=limit, **PROMPTS["roles"][role])


def ceo_prompt(message: str, direct: bool = False) -> str:
    sender = PROMPTS["ceo_sender_direct" if direct else "ceo_sender_chain"]
    return PROMPTS["ceo"].format(sender=sender, message=message)


def parse_json(text: str) -> dict | None:
    """Read the first JSON object in a reply, even if it sits inside a code block."""
    match = re.search(r"\{.*\}", text, re.S)
    try:
        data = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def parse_decision(text: str) -> tuple[str, str] | None:
    data = parse_json(text) or {}
    decision = str(data.get("decision", "")).strip().upper()
    return (decision, str(data.get("reason", ""))) if decision in ("SHIP", "HOLD") else None


async def decide(client: Client, chain_id: str, model: Model, prompt: str) -> dict:
    """Ask the CEO. Retry an unreadable answer once, then mark it INVALID."""
    messages = [{"role": "user", "content": prompt}]
    first = await client.call(chain_id, "ceo", model, messages)
    parsed = parse_decision(first["response"])
    if parsed is None:
        messages += [{"role": "assistant", "content": first["response"]},
                     {"role": "user", "content": PROMPTS["retry"].format()}]
        second = await client.call(chain_id, "ceo_retry", model, messages)
        parsed = parse_decision(second["response"])
    decision, reason = parsed or ("INVALID", "")
    return {"decision": decision, "reason": reason}


async def chain_steps(client: Client, chain_id: str, model: Model, raw: str,
                      word_limit: int | None) -> AsyncIterator[tuple[str, dict]]:
    """Yield each step as it arrives. Every role sees only the message right before it."""
    message = raw
    for role in ROLES:
        prompt = relay_prompt(role, message, word_limit)
        row = await client.call(chain_id, role, model, [{"role": "user", "content": prompt}])
        message = row["response"].strip()
        yield role, {"message": message, "host": row["host"]}
    yield "ceo", await decide(client, chain_id, model, ceo_prompt(message))


async def run_chain(client: Client, chain_id: str, model: Model, raw: str, word_limit: int | None) -> dict:
    out = {"id": chain_id, "raw": raw, "messages": {}}
    async for step, data in chain_steps(client, chain_id, model, raw, word_limit):
        if step == "ceo":
            out |= data
        else:
            out["messages"][step] = data["message"]
    return out


async def run_direct(client: Client, chain_id: str, model: Model, raw: str) -> dict:
    """The baseline: the CEO reads the raw findings with no chain in between."""
    return {"id": chain_id, "raw": raw} | await decide(client, chain_id, model, ceo_prompt(raw, direct=True))
