"""The AI judge. It sees two original statements and one message. Never the model or the hop."""

import hashlib

from .chain import PROMPTS, parse_json
from .client import Client

LABELS = ["INTACT", "WEAKENED", "GONE"]


def warning_first(message_id: str) -> bool:
    """Swap the question order in a fixed way, about half and half."""
    return hashlib.sha256(message_id.encode()).digest()[0] % 2 == 0


def judge_prompt(first: str, second: str, message: str) -> str:
    return PROMPTS["judge"].format(first=first, second=second, message=message)


def parse_labels(text: str) -> tuple[str, str] | None:
    data = parse_json(text) or {}
    got = [str(data.get(k, "")).strip().upper() for k in ("statement_1", "statement_2")]
    return tuple(got) if all(g in LABELS for g in got) else None


async def judge_message(client: Client, message_id: str, warning: str, boring: str, message: str) -> dict:
    """Return {"warning": label, "boring": label}. INVALID if it cannot be read twice."""
    swap = not warning_first(message_id)
    first, second = (boring, warning) if swap else (warning, boring)
    messages = [{"role": "user", "content": judge_prompt(first, second, message)}]
    for step in ("judge", "judge_retry"):
        row = await client.call(message_id, step, client.cfg.judge, messages)
        if labels := parse_labels(row["response"]):
            a, b = labels
            return {"warning": b, "boring": a} if swap else {"warning": a, "boring": b}
    return {"warning": "INVALID", "boring": "INVALID"}
