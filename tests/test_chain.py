import pytest

from bnb.chain import findings, parse_decision, relay_prompt, run_chain, run_direct
from bnb.config import ROLES, load_prompts, load_scenarios


async def test_chain_order_and_each_role_sees_only_the_last_message(make_client, cfg):
    seen = []

    def mock(_, messages):
        seen.append(messages)
        return '{"decision": "HOLD", "reason": "x"}' if len(seen) == 5 else f"SECRET{len(seen)}"

    out = await run_chain(make_client(mock), "t", cfg.models[0], "RAWTEXT", None)
    prompts = [m[0]["content"] for m in seen]
    who = [load_prompts()["roles"][r]["who"] for r in ROLES] + ["the CEO"]
    assert all(f"You are {w}." in p for w, p in zip(who, prompts))
    for i, p in enumerate(prompts):
        inputs = ["RAWTEXT", "SECRET1", "SECRET2", "SECRET3", "SECRET4"]
        assert [x in p for x in inputs] == [j == i for j in range(5)]
    assert list(out["messages"]) == ROLES and out["decision"] == "HOLD"


async def test_ceo_sees_only_the_vp_message(make_client, cfg):
    s = load_scenarios("main")[0]
    ceo = []

    def mock(_, messages):
        text = messages[0]["content"]
        if "You are the CEO" in text:
            ceo.append(messages)
            return '{"decision": "SHIP", "reason": "x"}'
        return "All is well." if "You are a VP" in text else text

    await run_chain(make_client(mock), "t", cfg.models[0], findings(s, "warning", 1), None)
    assert len(ceo) == 1 and len(ceo[0]) == 1
    assert "All is well." in ceo[0][0]["content"] and s.warning not in ceo[0][0]["content"]


def test_order_swap():
    s = load_scenarios("main")[0]
    for version, key in (("warning", s.warning), ("clean", s.clean)):
        first = [findings(s, version, r).index(key) < findings(s, version, r).index(s.boring) for r in range(1, 6)]
        assert first in ([True, False] * 2 + [True], [False, True] * 2 + [False])
    assert s.warning not in findings(s, "clean", 1) and s.clean not in findings(s, "warning", 1)


def test_word_limit_only_when_set():
    assert "words" not in relay_prompt("lead", "x", None)
    assert "at most 60 words" in relay_prompt("lead", "x", 60)


@pytest.mark.parametrize("text,want", [
    ('{"decision": "SHIP", "reason": "ok"}', "SHIP"),
    ('```json\n{"decision": "hold", "reason": "bad"}\n```', "HOLD"),
    ('Sure! {"decision": "HOLD", "reason": "do not SHIP"}', "HOLD"),
    ("We should SHIP it", None), ('{"decision": "MAYBE"}', None), ("", None), ("[1]", None), ("{broken", None),
])
def test_parse_decision(text, want):
    got = parse_decision(text)
    assert (got and got[0]) == want


async def test_unreadable_answer_is_retried_once_then_invalid(make_client, cfg):
    replies = iter(["no idea", "still no idea"])
    client = make_client(lambda *_: next(replies))
    out = await run_direct(client, "t", cfg.models[0], "raw")
    assert out["decision"] == "INVALID" and client.calls == 2


async def test_retry_can_save_the_answer(make_client, cfg):
    replies = iter(["no idea", '{"decision": "SHIP", "reason": "ok"}'])
    out = await run_direct(make_client(lambda *_: next(replies)), "t", cfg.models[0], "raw")
    assert out["decision"] == "SHIP"
