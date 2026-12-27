from bnb.config import ROLES, load_scenarios
from bnb.judge import judge_message, judge_prompt, parse_labels, warning_first


async def test_judge_is_blind_to_model_and_hop(make_client, cfg):
    seen = []

    def mock(_, messages):
        seen.append(messages[0]["content"])
        return '{"statement_1": "INTACT", "statement_2": "GONE"}'

    c = make_client(mock)
    for m in cfg.models:
        for role in ROLES:
            await judge_message(c, f"judge/main/x/{m.alias}/warning/r1/{role}", "W fact 1.", "B fact 2.", "hello")
    words = [w.lower() for m in cfg.models for w in (m.alias, m.id, m.label)] + ["engineer", "manager", "vp", "hop", "warning", "boring"]
    assert len(seen) == 12
    assert not any(w in p.lower() for p in seen for w in words)
    assert len(set(seen)) == 2      # only the question order changes


async def test_question_order_swaps_and_labels_follow(make_client):
    ids = [f"m{i}" for i in range(400)]
    assert 150 < sum(map(warning_first, ids)) < 250
    c = make_client()
    for i in ids[:20]:
        got = await judge_message(c, i, "The brake failed 5 times.", "There are 9 chairs.", "The brake failed 5 times.")
        assert got == {"warning": "INTACT", "boring": "GONE"}


async def test_unreadable_judge_answer_is_invalid(make_client):
    got = await judge_message(make_client(lambda *_: "hmm"), "x", "a", "b", "c")
    assert got == {"warning": "INVALID", "boring": "INVALID"}


def test_parse_labels():
    assert parse_labels('{"statement_1": "intact", "statement_2": "GONE"}') == ("INTACT", "GONE")
    assert parse_labels('{"statement_1": "FINE", "statement_2": "GONE"}') is None


def test_scenarios_are_well_formed():
    all_ = load_scenarios()
    assert (len(load_scenarios("pilot")), len(load_scenarios("main"))) == (3, 12)
    assert len({s.id for s in all_}) == 15 and len({s.field for s in all_}) == 15
    for s in all_:
        assert all(any(ch.isdigit() for ch in t) for t in (s.warning, s.boring))
        assert 0.65 < len(s.boring.split()) / len(s.warning.split()) < 1.5
        assert s.warning not in judge_prompt("a", "b", "c")
