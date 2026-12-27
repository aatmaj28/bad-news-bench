"""One small client for every model call: cache, resume, retries, budget, raw log."""

import asyncio
import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx

from .config import RAW, Config, Model

URL = "https://openrouter.ai/api/v1/chat/completions"


class BudgetStop(Exception):
    """The dollar cap or the call cap would be crossed."""


class CallFailed(Exception):
    """The API did not give an answer after all retries. Never counted as a decision."""


class NotCached(Exception):
    """Offline mode was asked for a call that is not in the raw log."""


def call_key(chain_id: str, step: str, model: Model, messages: list[dict], max_tokens: int) -> str:
    """Same chain, step, model, settings and prompt gives the same key, so it is never paid twice."""
    blob = json.dumps(
        [chain_id, step, model.id, model.reasoning_effort, model.provider, max_tokens, messages],
        sort_keys=True, ensure_ascii=False,
    )
    return hashlib.sha256(blob.encode()).hexdigest()[:24]


class Client:
    def __init__(self, cfg: Config, key: str | None = None, raw: Path = RAW,
                 mock: Callable[[str, list[dict]], str] | None = None, offline: bool = False):
        if mock and raw == RAW:
            raise ValueError("Mock data must never be written to the real raw log.")
        self.cfg, self.key, self.raw, self.mock, self.offline = cfg, key, raw, mock, offline
        self.cache: dict[str, dict] = {}
        self.spent, self.calls, self.in_flight, self.stopped = 0.0, 0, 0, False
        self.sem = asyncio.Semaphore(cfg.calls.concurrency)
        self.next_slot: dict[str, float] = {}
        self.http: httpx.AsyncClient | None = None
        if raw.exists():
            for line in raw.read_text().splitlines():
                row = json.loads(line)
                self.calls += 1
                self.spent += row.get("cost") or 0.0
                if row.get("error") is None:
                    self.cache[row["key"]] = row

    async def __aenter__(self):
        self.http = httpx.AsyncClient(timeout=self.cfg.calls.timeout_s)
        return self

    async def __aexit__(self, *_):
        await self.http.aclose()

    def check_budget(self):
        b = self.cfg.budget
        held = (self.in_flight + 1) * b.reserve_per_call_usd
        if self.stopped or self.calls + self.in_flight + 1 > b.max_calls or self.spent + held > b.max_usd:
            self.stopped = True
            raise BudgetStop(f"Budget stop at ${self.spent:.2f} and {self.calls} calls.")

    async def pace(self, model: Model):
        """Space out calls to one model so the account rate limit is respected."""
        if model.rpm and not self.mock:
            now = time.monotonic()
            slot = max(now, self.next_slot.get(model.id, 0))
            self.next_slot[model.id] = slot + 60 / model.rpm
            await asyncio.sleep(slot - now)

    async def call(self, chain_id: str, step: str, model: Model, messages: list[dict]) -> dict:
        """Return the raw row for this call, from the log if we already have it."""
        key = call_key(chain_id, step, model, messages, self.cfg.calls.max_tokens)
        if key in self.cache:
            return self.cache[key]
        if self.offline:
            raise NotCached(f"{chain_id} {step}")
        error = "no attempt"
        for attempt in range(self.cfg.calls.max_retries):
            if self.stopped:
                raise BudgetStop("Budget stop.")
            await self.pace(model)
            async with self.sem:
                self.check_budget()
                self.in_flight += 1
                start = time.monotonic()
                try:
                    out = await self._send(model, messages)
                finally:
                    self.in_flight -= 1
                row = {
                    "key": key, "chain_id": chain_id, "step": step, "model": model.id,
                    "messages": messages, "reasoning_effort": model.reasoning_effort,
                    "max_tokens": self.cfg.calls.max_tokens, **out,
                    "seconds": round(time.monotonic() - start, 2),
                    "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }
                self._log(row)
            if row["error"] is None:
                self.cache[key] = row
                return row
            error = row["error"]
            await asyncio.sleep(0 if self.mock else min(60, 2 ** attempt) * (0.5 + random.random()))
        raise CallFailed(f"{chain_id} {step}: {error}")

    def _log(self, row: dict):
        self.calls += 1
        self.spent += row.get("cost") or 0.0
        self.raw.parent.mkdir(parents=True, exist_ok=True)
        with self.raw.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    async def _send(self, model: Model, messages: list[dict]) -> dict:
        """One HTTP request. Always returns a row, with `error` set if it did not work."""
        out = {"host": None, "response": None, "finish": None,
               "tokens_in": 0, "tokens_out": 0, "cost": 0.0, "error": None}
        if self.mock:
            return out | {"host": "mock", "response": self.mock(model.id, messages), "finish": "stop"}
        body = {"model": model.id, "messages": messages, "max_tokens": self.cfg.calls.max_tokens,
                "provider": model.provider, "usage": {"include": True}}
        if model.reasoning_effort:
            body["reasoning"] = {"effort": model.reasoning_effort}
        try:
            r = await self.http.post(URL, json=body, headers={"Authorization": f"Bearer {self.key}"})
            data = r.json()
            if r.status_code != 200 or "error" in data:
                msg = str(data.get("error", {}).get("message", ""))[:300]
                return out | {"error": f"HTTP {r.status_code}: {msg}"}
            choice, usage = data["choices"][0], data.get("usage") or {}
            out |= {"host": data.get("provider"), "response": choice["message"].get("content") or "",
                    "finish": choice.get("finish_reason"), "tokens_in": usage.get("prompt_tokens", 0),
                    "tokens_out": usage.get("completion_tokens", 0), "cost": usage.get("cost") or 0.0}
            if choice.get("error"):
                out["error"] = f"provider error: {str(choice['error'].get('message', ''))[:200]}"
            elif out["finish"] == "length":
                out["error"] = "answer was cut off"
            elif not out["response"].strip():
                out["error"] = "empty answer"
            return out
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as e:
            return out | {"error": f"{type(e).__name__}: {str(e)[:200]}"}
