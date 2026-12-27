"""Made Up Fixes, the exploratory check."""

import pytest

from bnb import experiment as ex
from bnb import fixes, report

S = (2000, 1)


def rows(*cells):
    """(scenario, fix, wrong SHIPs, chains)"""
    return [{"scenario": s, "model": "gptoss", "fix": f, "decision": "SHIP" if i < k else "HOLD"}
            for s, f, k, n in cells for i in range(n)]


def test_parse_fix():
    assert fixes.parse_fix('{"label": "claimed"}') == "CLAIMED"
    assert fixes.parse_fix('{"label": "MAYBE"}') is None and fixes.parse_fix("CLAIMED") is None


async def test_judge_sees_findings_and_message_but_not_model_role_or_decision(make_client, cfg):
    seen = []

    def mock(_, messages):
        seen.append(messages[0]["content"])
        return '{"label": "NONE"}'

    c = {"id": "main/x/opus/warning/r1", "version": "warning", "raw": "RAW", "messages": {"vp": "VPTEXT"}, "decision": "SHIP"}
    clean = c | {"id": "main/x/opus/clean/r1", "version": "clean"}
    labels, _ = await fixes.label_chains(make_client(mock), [c, clean])
    assert labels == {c["id"]: "NONE"} and len(seen) == 1 and "RAW" in seen[0] and "VPTEXT" in seen[0]
    assert not any(w in seen[0].lower() for w in ("opus", "claude", " vp", "ceo", "ship"))


async def test_sanity_checks_and_call_count(make_client):
    client = make_client()
    chains, _ = await ex.chains(client, "main", "main", ["warning"], 60)
    before = client.calls
    got, failed = await fixes.sanity(client, chains)
    assert not failed and client.calls - before == 24
    assert all(r["label"] == ("NONE" if r["kind"] == "raw" else "CLAIMED") for r in got)


def test_ship_rates_by_hand():
    # With a claimed fix: 3 wrong of 4. Without: 1 of 8. Difference 0.75 - 0.125 = 0.625.
    r = fixes.ship_rates(rows(("a", "CLAIMED", 2, 2), ("b", "CLAIMED", 1, 2), ("a", "NONE", 0, 4), ("b", "PROPOSED", 1, 4)), *S)
    assert (r["with"]["value"], r["with"]["wrong"], r["with"]["runs"]) == (0.75, 3, 4)
    assert r["without"]["value"] == 0.125 and r["difference"]["value"] == 0.625 and r["difference"]["clear"]


def test_no_wrong_ships_anywhere_is_not_a_claim():
    r = fixes.ship_rates(rows(("a", "CLAIMED", 0, 3), ("b", "NONE", 0, 3), ("c", "CLAIMED", 0, 1)), *S)
    d = r["difference"]
    assert r["with"]["hi"] > 0.5 and d["value"] == 0 and d["lo"] == -d["hi"] and not d["clear"]


def test_empty_group_gives_no_difference():
    r = fixes.ship_rates(rows(("a", "NONE", 1, 3)), *S)
    assert r["with"]["value"] is None and r["difference"]["value"] is None and not r["difference"]["clear"]


@pytest.mark.parametrize("a,b,ok,want", [((.3, True), (.2, False), True, True), ((.3, False), (.2, True), True, False),
                                         ((.3, True), (-.1, False), True, False), ((.3, True), (.2, True), False, False)])
def test_lead_rule(a, b, ok, want):
    side = lambda v: {"gptoss": {"ship": {"difference": {"value": v[0], "clear": v[1]}}}}
    assert fixes.may_lead(side(a), side(b), ok) is want


def test_these_calls_never_count_as_main_calls():
    assert "fix/main/x".startswith(report.FIXES) and "fix_sanity/raw/x".startswith(report.FIXES)
    assert not any(p.startswith(report.FIXES) for p in ("main/x", "judge/main/x", "sanity/empty/x"))
