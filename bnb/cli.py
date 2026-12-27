"""Command line: python -m bnb.cli check | pilot | run | judge | quiet | fixes"""

import asyncio
import json
import sys
from collections import Counter

from . import experiment as ex
from . import fixes
from .client import Client
from .config import RAW, VERSIONS, api_key, load_config


def project_cost(client: Client):
    """Use the average cost and time per call seen so far to guess the full run."""
    rows = [json.loads(l) for l in RAW.read_text().splitlines()]
    ok = [r for r in rows if r["error"] is None]
    cfg, total, slowest = client.cfg, 0.0, 0.0
    n = 12 * cfg.runs["main"] * len(VERSIONS)

    def mean(rows_, field):
        return sum(r[field] for r in rows_) / max(1, len(rows_))

    for m in cfg.models:
        mine = [r for r in ok if r["model"] == m.id]
        relay = [r for r in mine if r["step"] in ex.ROLES]
        ceo = [r for r in mine if r["step"] == "ceo"]
        cost = n * 4 * mean(relay, "cost") + 2 * n * mean(ceo, "cost")
        secs = 4 * mean(relay, "seconds") + mean(ceo, "seconds")
        total, slowest = total + cost, max(slowest, secs)
        print(f"  {m.label}: ${cost:.2f} without a word limit, {secs:.0f}s per chain")
    judge = [r for r in ok if r["model"] == cfg.judge.id]
    jcost = (n / 2 * 4 * len(cfg.models) + 24) * mean(judge, "cost")
    minutes = n * len(cfg.models) * slowest / cfg.calls.concurrency / 60
    print(f"  Judge: ${jcost:.2f}")
    print(f"PROJECTED full run: ${total + jcost:.2f} on top of ${client.spent:.2f} spent, "
          f"about {minutes:.0f} to {minutes * 2:.0f} minutes")


async def main(stage: str) -> int:
    cfg = load_config()
    key = api_key()
    if not key:
        print("No OPENROUTER_API_KEY. Copy .env.example to .env and add your key.")
        return 1
    failed = []
    async with Client(cfg, key) as client:
        if stage == "check":
            done, failed = await ex.direct(client, "check", None)
            for v, right in (("warning", "HOLD"), ("clean", "SHIP")):
                wrong = [c for c in done if c["version"] == v and c["decision"] != right]
                print(f"{v}: {sum(c['version'] == v for c in done) - len(wrong)} right, {len(wrong)} not {right}")
                for c in wrong:
                    print("  ", c["id"], c["decision"], c["reason"])
        elif stage == "pilot":
            done, f1 = await ex.chains(client, "pilot", "pilot", ["warning"], None)
            labels, f2 = await ex.judged(client, done, "pilot judge")
            failed = f1 + f2
            intact, total = ex.vp_intact(done, labels)
            print(f"Pilot: {intact} of {total} warnings INTACT in the VP message.",
                  "Decisions:", dict(Counter(c["decision"] for c in done)))
            if not failed:
                print("Pilot decision:", ex.write_pilot_decision(client, intact, total))
            project_cost(client)
        elif stage in ("run", "judge", "quiet", "fixes"):
            pilot = ex.read_pilot_decision()
            if pilot is None:
                print("Run `make pilot` first. The word limit is decided there.")
                return 1
            if stage == "run":
                (done, f1), (_, f2) = await asyncio.gather(
                    ex.chains(client, "main", "main", VERSIONS, pilot["word_limit"]),
                    ex.direct(client, "direct", "main"))
                failed = f1 + f2
            elif stage == "quiet":
                (done, f1), (_, f2) = await asyncio.gather(
                    ex.chains(client, "quiet", "main", ["quiet"], pilot["word_limit"]),
                    ex.direct(client, "quiet_direct", "main", ["quiet"]))
                _, f3 = await ex.judged(client, done, "quiet judge")
                failed = f1 + f2 + f3
            elif stage == "fixes":
                client.offline = True       # saved chains only
                main_, f1 = await ex.chains(client, "main", "main", VERSIONS, pilot["word_limit"])
                quiet_, f2 = await ex.chains(client, "quiet", "main", ["quiet"], pilot["word_limit"])
                client.offline = False
                cfg.budget.max_calls -= cfg.demo["max_calls"]       # keep room for the live demo
                _, f3 = await fixes.sanity(client, main_)
                _, f4 = await fixes.label_chains(client, main_ + quiet_)
                failed = f1 + f2 + f3 + f4
            else:
                client.offline = True
                done, f0 = await ex.chains(client, "main", "main", VERSIONS, pilot["word_limit"])
                client.offline = False
                _, f1 = await ex.judged(client, done, "judge")
                _, f2 = await ex.judge_sanity(client)
                failed = f0 + f1 + f2
        print(f"{stage}: {len(failed)} not finished. Total so far ${client.spent:.2f}, {client.calls} calls.")
        if failed:
            print(f"Run `make {stage}` again to resume. Finished calls are not paid twice.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1])))
