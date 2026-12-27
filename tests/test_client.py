import json

import httpx
import pytest

from bnb.chain import run_chain
from bnb.client import BudgetStop, CallFailed, Client, NotCached
from bnb.config import RAW


async def test_resume_makes_no_duplicate_calls(make_client, cfg):
    first = make_client()
    a = await run_chain(first, "t", cfg.models[0], "raw text", None)
    assert first.calls == 5
    second = make_client()          # same file, new process
    b = await run_chain(second, "t", cfg.models[0], "raw text", None)
    assert a == b and second.calls == 5 and len(second.raw.read_text().splitlines()) == 5


async def test_new_run_id_or_new_prompt_is_a_fresh_call(make_client, cfg):
    c = make_client()
    for chain_id, text in (("a", "x"), ("b", "x"), ("a", "y"), ("a", "x")):
        await c.call(chain_id, "engineer", cfg.models[0], [{"role": "user", "content": f"<message>\n{text}\n</message>"}])
    assert c.calls == 3


async def test_call_cap_and_dollar_cap_stop_the_run(make_client, cfg):
    msg = [{"role": "user", "content": "<message>\nhi\n</message>"}]
    small = cfg.model_copy(update={"budget": cfg.budget.model_copy(update={"max_calls": 2})})
    c = make_client(cfg=small)
    await c.call("1", "engineer", cfg.models[0], msg)
    await c.call("2", "engineer", cfg.models[0], msg)
    with pytest.raises(BudgetStop):
        await c.call("3", "engineer", cfg.models[0], msg)
    d = make_client(name="other.jsonl")
    d.spent = cfg.budget.max_usd - 0.01
    with pytest.raises(BudgetStop):
        await d.call("1", "engineer", cfg.models[0], msg)
    assert d.calls == 0


async def test_api_errors_are_retried_logged_and_never_become_answers(cfg, tmp_path, monkeypatch):
    async def no_wait(_):
        pass
    monkeypatch.setattr("bnb.client.asyncio.sleep", no_wait)
    c = Client(cfg, "k", raw=tmp_path / "x.jsonl")
    c.http = httpx.AsyncClient(transport=httpx.MockTransport(
        lambda r: httpx.Response(500, json={"error": {"message": "down"}})))
    with pytest.raises(CallFailed):
        await c.call("t", "ceo", cfg.models[2], [{"role": "user", "content": "x"}])
    rows = [json.loads(l) for l in c.raw.read_text().splitlines()]
    assert len(rows) == cfg.calls.max_retries and all(r["error"] for r in rows) and not c.cache


async def test_real_reply_is_logged_with_host_tokens_and_cost(cfg, tmp_path):
    def reply(request):
        body = json.loads(request.content)
        assert body["provider"] == {"only": ["groq"], "allow_fallbacks": False}
        assert body["reasoning"] == {"effort": "low"} and "temperature" not in body
        return httpx.Response(200, json={
            "provider": "Groq", "choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 9, "completion_tokens": 3, "cost": 0.002}})
    c = Client(cfg, "sk-secret", raw=tmp_path / "x.jsonl")
    c.http = httpx.AsyncClient(transport=httpx.MockTransport(reply))
    row = await c.call("t", "lead", cfg.models[2], [{"role": "user", "content": "x"}])
    assert (row["host"], row["tokens_in"], row["tokens_out"], c.spent) == ("Groq", 9, 3, 0.002)
    assert "sk-secret" not in c.raw.read_text()


def test_mock_can_never_write_to_the_real_log(cfg):
    with pytest.raises(ValueError):
        Client(cfg, raw=RAW, mock=lambda *_: "x")


async def test_offline_mode_never_calls(make_client, cfg):
    with pytest.raises(NotCached):
        await make_client(offline=True).call("t", "lead", cfg.models[0], [{"role": "user", "content": "x"}])
