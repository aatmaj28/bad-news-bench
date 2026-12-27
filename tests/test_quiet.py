"""The Quiet Warnings test, added after the pilot."""

import re

import pytest

from bnb import experiment as ex
from bnb.chain import findings
from bnb.config import Scenario, count_of, load_scenarios

ALARM = (r"\b(not|no|never|none|fail\w*|crack\w*|broke\w*|fire caught|caught|strangers?|swallow|salmonella|leak\w*|unsafe|danger\w*"
         r"|serious|critical|wrong|error\w*|problem\w*|issue\w*|twice|times|only|just|could|risk\w*|warning)\b")


def test_counts_add_up_and_the_wording_is_calm():
    main = load_scenarios("main")
    assert len(main) == 12 and all(s.quiet for s in main)
    assert not any(s.quiet for s in load_scenarios("pilot"))
    for s in main:
        (bad, total), (good, same) = count_of(s.warning), count_of(s.quiet)
        assert total == same and bad + good == total and bad > 0
        assert not re.search(ALARM, s.quiet, re.I), s.quiet
        assert s.quiet.split(",")[0] == s.warning.split(",")[0]     # the same named test


def test_wrong_arithmetic_is_refused():
    s = load_scenarios("main")[0]
    with pytest.raises(ValueError):
        Scenario(**s.model_dump() | {"quiet": "Albums stayed private in 4,700 of 5,000 cases."})


def test_quiet_findings_hold_only_the_quiet_wording():
    s = load_scenarios("main")[0]
    text = findings(s, "quiet", 1)
    assert s.quiet in text and s.warning not in text and s.clean not in text
    assert findings(s, "warning", 1).replace(s.warning, s.quiet) == text


async def test_quiet_stage_has_its_own_ids_and_size(make_client):
    client = make_client()
    done, failed = await ex.chains(client, "quiet", "main", ["quiet"], 60)
    direct, _ = await ex.direct(client, "quiet_direct", "main", ["quiet"])
    labels, _ = await ex.judged(client, done, "quiet judge")
    assert not failed and len(done) == len(direct) == len(labels) == 108
    assert client.calls == 108 * 5 + 108 + 108 * 4
    assert all(c["id"].startswith("quiet/") for c in done) and all(d["id"].startswith("quiet_direct/") for d in direct)
    assert all(v["vp"]["warning"] == "INTACT" for v in labels.values())


async def test_quiet_numbers_stay_apart_from_the_main_numbers(make_client, cfg):
    from bnb import report
    client = make_client()
    q, saved = await report.quiet_test(client, cfg, 60, (200, 1))
    assert q["label"] == "added after the pilot" and q["status"] == "complete" and len(saved) == 108
    o = q["scopes"]["overall"]
    # The mock CEO only knows alarm words, so it ships every quiet warning, in the chain and directly.
    assert (o["chain"]["value"], o["direct"]["value"], o["difference"]["value"], o["difference"]["clear"]) == (1, 1, 0, False)
    assert o["chain"]["n"] == 12 and o["chain"]["runs"] == 108
    assert "no clear difference" in q["text"]
    main, _ = await ex.chains(client, "main", "main", ["warning", "clean"], 60)
    assert not any(c["id"].startswith(report.QUIET) for c in main)
    assert report.wrong_rates(main, (200, 1))["wrong_ship"]["value"] == 0


def test_report_rounds_like_the_site():
    from bnb.report import diff_span, pct
    assert (pct(0.125), pct(0.0222), pct(1.0)) == ("13%", "2%", "100%")
    assert diff_span({"value": 0.125, "lo": -0.0167, "hi": 0.2833, "clear": False}) == "+13 (-2 to +28)"
