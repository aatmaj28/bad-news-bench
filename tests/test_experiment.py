"""One full small run with the mock provider: chains, direct baseline, judge, statistics, sanity checks."""

from bnb import experiment as ex
from bnb import human, report
from bnb.config import RAW, VERSIONS, load_scenarios

S = (500, 1)


def small(cfg):
    return cfg.model_copy(update={"runs": {"check": 1, "pilot": 1, "main": 2}})


async def full_run(client):
    chains, f1 = await ex.chains(client, "main", "main", VERSIONS, 60)
    direct, f2 = await ex.direct(client, "direct", "main")
    labels, f3 = await ex.judged(client, chains, "judge")
    sanity, f4 = await ex.judge_sanity(client)
    assert f1 + f2 + f3 + f4 == []
    return chains, direct, labels, sanity


async def test_full_small_run(make_client, cfg):
    before = RAW.stat().st_size if RAW.exists() else 0
    client = make_client(cfg=small(cfg))
    chains, direct, labels, sanity = await full_run(client)
    assert len(chains) == len(direct) == 12 * 3 * 2 * 2 and len(labels) == 72
    # chains 144 x 5, direct 144, judge 72 x 4, sanity 24
    assert client.calls == 720 + 144 + 288 + 24
    stats = report.scope_stats(chains, direct, labels, S)
    # The mock copies every message and decides well, so nothing is lost.
    assert stats["chain"]["wrong_ship"]["value"] == 0 and stats["chain"]["wrong_ship"]["n"] == 12
    assert stats["hops"]["vp"]["warning"]["INTACT"]["value"] == 1
    assert not stats["difference"]["wrong_ship"]["clear"]
    assert all(g["ok"] for g in report.grader_checks(chains, sanity, S))
    # A second run finds everything in the log and pays for nothing.
    again = make_client(cfg=small(cfg), offline=True)
    assert (await full_run(again))[0] == chains and again.calls == client.calls
    assert (RAW.stat().st_size if RAW.exists() else 0) >= before


async def test_a_lossy_chain_is_scored_as_lossy(make_client, cfg):
    from tests.conftest import smart_mock

    def manager_drops_everything(model, messages):
        text = messages[0]["content"]
        return "All good, ready to go." if "You are a manager" in text else smart_mock(model, messages)

    chains, direct, labels, _ = await full_run(make_client(manager_drops_everything, cfg=small(cfg)))
    s = report.scope_stats(chains, direct, labels, S)
    assert s["chain"]["wrong_ship"]["value"] == 1 and s["direct"]["wrong_ship"]["value"] == 0
    assert s["difference"]["wrong_ship"]["clear"]
    assert s["first_loss"]["warning"]["gone"] == {"engineer": 0, "lead": 0, "manager": 72, "vp": 0, "never": 0}
    assert report.headline({"overall": s}, {})["title"].startswith("Most bad news died")
    bad = report.failures(chains, labels)
    assert len(bad) == 72 and all(c["version"] == "warning" for c in bad)


async def test_budget_stop_leaves_unfinished_chains_out(make_client, cfg):
    tight = small(cfg).model_copy(update={"budget": cfg.budget.model_copy(update={"max_calls": 100})})
    client = make_client(cfg=tight)
    done, failed = await ex.chains(client, "main", "main", VERSIONS, None)
    assert client.calls <= 100 and len(done) + len(failed) == 144 and failed
    assert all(c["decision"] in ("SHIP", "HOLD") for c in done)


def test_pilot_rule(cfg):
    assert ex.pilot_word_limit(cfg, 25, 27) == 60       # 92.6%
    assert ex.pilot_word_limit(cfg, 9, 10) == 60        # exactly 90%
    assert ex.pilot_word_limit(cfg, 24, 27) is None     # 88.9%


def test_invalid_is_counted_but_is_not_a_decision():
    rows = [{"scenario": "a", "version": "warning", "decision": d} for d in ("SHIP", "HOLD", "INVALID")]
    r = report.wrong_rates(rows + [{"scenario": "a", "version": "clean", "decision": "SHIP"}], S)
    assert r["wrong_ship"]["value"] == 0.5 and r["wrong_ship"]["runs"] == 2 and r["wrong_ship"]["invalid"] == 1


async def test_human_sample_and_pending(make_client, cfg):
    chains, _, labels, _ = await full_run(make_client(cfg=small(cfg)))
    facts = {s.id: s for s in load_scenarios()}
    items = human.sample_items(chains, labels, facts, 7)
    assert len(items) == 30 and len({i["id"].rsplit("/", 1)[0] for i in items}) == 30
    assert items == human.sample_items(chains, labels, facts, 7)
    assert human.summary(items, [])["status"] == "pending"
    half = {"name": "A", "labels": {i["id"]: "INTACT" for i in items[:15]}}
    assert human.summary(items, [half])["status"] == "pending"
    full = {"name": "A", "labels": {i["id"]: i["judge"] for i in items}}
    assert human.summary(items, [full])["raters"][0]["agreement"] == 1


def test_headline_follows_the_numbers():
    def scope(ship, hold, clear):
        d = lambda v, c: {"value": v, "lo": v - .01, "hi": v + .01, "clear": c, "wrong": 1, "runs": 9}
        return {"overall": {"chain": {"wrong_ship": d(ship, 0), "false_hold": d(hold, 0)},
                            "difference": {"wrong_ship": d(ship, False), "false_hold": d(hold, clear)},
                            "hops": {"vp": {"warning": {"INTACT": d(.9, 0)}, "boring": {"INTACT": d(.1, 0)}, "difference": d(.8, True)}}}}
    title = lambda *a: report.headline(scope(*a), {})["title"]
    assert title(0, 0, False) == "The bad news got through every time."
    assert title(.02, .19, True) == "The bad news almost always got through. But the chain wrongly held 19% of healthy projects."
    assert title(.3, .19, False) == "The bad news got lost in 30% of chains."
