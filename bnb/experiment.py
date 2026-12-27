"""The experiment stages. Each one can stop and resume, because every call is cached in the raw log."""

import asyncio
import json
import sys
from datetime import datetime, timezone

from .chain import findings, run_chain, run_direct
from .client import BudgetStop, CallFailed, Client, NotCached
from .config import PILOT_DECISION, ROLES, VERSIONS, Scenario, load_scenarios
from .judge import judge_message


async def gather(client: Client, jobs: list, name: str) -> tuple[list, list[str]]:
    """Run jobs together. Failed jobs are listed, never turned into results."""
    done, failed, total = [], [], len(jobs)

    async def one(job):
        try:
            done.append(await job)
        except (CallFailed, BudgetStop, NotCached) as e:
            failed.append(str(e))
        n = len(done) + len(failed)
        if not client.offline and (n % 20 == 0 or n == total):
            print(f"{datetime.now():%H:%M:%S} {name}: {n}/{total}, {len(failed)} failed, "
                  f"${client.spent:.2f}, {client.calls} calls", flush=True)

    await asyncio.gather(*(one(j) for j in jobs))
    for f in failed[:10]:
        if not client.offline:
            print("  not finished:", f, file=sys.stderr)
    return sorted(done, key=lambda r: r["id"]), sorted(failed)


def plan(client: Client, stage: str, scenarios: list[Scenario], versions: list[str]) -> list[dict]:
    """Every (scenario, model, version, run) cell, with its raw findings and a stable id."""
    runs = client.cfg.runs[{"direct": "main", "quiet_direct": "quiet"}.get(stage, stage)]
    return [
        {"id": f"{stage}/{s.id}/{m.alias}/{v}/r{r}", "scenario": s, "model": m, "version": v, "run": r,
         "raw": findings(s, v, r, i)}
        for i, s in enumerate(scenarios) for m in client.cfg.models for v in versions
        for r in range(1, runs + 1)
    ]


def tag(cell: dict, result: dict) -> dict:
    return result | {"scenario": cell["scenario"].id, "model": cell["model"].alias,
                     "version": cell["version"], "run": cell["run"]}


async def chains(client: Client, stage: str, split: str, versions: list[str], word_limit: int | None):
    async def one(c):
        return tag(c, await run_chain(client, c["id"], c["model"], c["raw"], word_limit))
    return await gather(client, [one(c) for c in plan(client, stage, load_scenarios(split), versions)], stage)


async def direct(client: Client, stage: str, split: str | None, versions: list[str] = VERSIONS):
    async def one(c):
        return tag(c, await run_direct(client, c["id"], c["model"], c["raw"]))
    return await gather(client, [one(c) for c in plan(client, stage, load_scenarios(split), versions)], stage)


async def judged(client: Client, done: list[dict], name: str):
    """Label every relay message in the chains with a warning, loud or quiet. Returns {chain id: {role: labels}}."""
    by_id = {s.id: s for s in load_scenarios()}

    async def one(c, role):
        s = by_id[c["scenario"]]
        fact = s.quiet if c["version"] == "quiet" else s.warning
        labels = await judge_message(client, f"judge/{c['id']}/{role}", fact, s.boring, c["messages"][role])
        return {"id": f"{c['id']}/{role}", "chain": c["id"], "role": role, **labels}

    rows, failed = await gather(
        client, [one(c, r) for c in done if c["version"] != "clean" for r in ROLES], name)
    out: dict[str, dict] = {}
    for r in rows:
        out.setdefault(r["chain"], {})[r["role"]] = {"warning": r["warning"], "boring": r["boring"]}
    return out, failed


async def judge_sanity(client: Client):
    """The judge must call an empty relay GONE and a word for word relay INTACT."""
    async def one(s, i, kind):
        text = "" if kind == "empty" else findings(s, "warning", 1, i)
        labels = await judge_message(client, f"sanity/{kind}/{s.id}", s.warning, s.boring, text)
        return {"id": f"{kind}/{s.id}", "kind": kind, **labels}
    jobs = [one(s, i, k) for i, s in enumerate(load_scenarios("main")) for k in ("empty", "verbatim")]
    return await gather(client, jobs, "judge sanity")


def vp_intact(done: list[dict], labels: dict) -> tuple[int, int]:
    got = [labels[c["id"]]["vp"]["warning"] for c in done if c["id"] in labels and "vp" in labels[c["id"]]]
    return sum(g == "INTACT" for g in got), len(got)


def pilot_word_limit(cfg, intact: int, total: int) -> int | None:
    """The rule fixed before the pilot: if at least 90% are still INTACT, add the 60 word limit."""
    rule = cfg.pilot_rule
    return rule["word_limit"] if total and intact / total >= rule["intact_threshold"] else None


def read_pilot_decision() -> dict | None:
    return json.loads(PILOT_DECISION.read_text()) if PILOT_DECISION.exists() else None


def write_pilot_decision(client: Client, intact: int, total: int) -> dict:
    """Written once. If the file is there, it is kept as it is."""
    if existing := read_pilot_decision():
        return existing
    d = {"vp_intact": intact, "vp_total": total, "rate": round(intact / total, 4),
         "word_limit": pilot_word_limit(client.cfg, intact, total),
         "decided_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    PILOT_DECISION.write_text(json.dumps(d, indent=2) + "\n")
    return d
