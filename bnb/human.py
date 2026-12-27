"""The human check: which messages people label, and how well they agree with the judge."""

import json
import random

from .config import HUMAN, ROLES, Scenario
from .judge import LABELS
from .stats import agreement, cohen_kappa

ITEMS = 30


def sample_items(chains: list[dict], labels: dict, scenarios: dict[str, Scenario], seed: int) -> list[dict]:
    """30 relay messages, spread over hop and judge label. Each asks about one statement.

    Half of the picks ask about the warning and half about the boring fact, where the data allows.
    """
    rng = random.Random(seed)
    cells: dict[tuple, list[dict]] = {}
    for c in chains:
        for role in ROLES:
            for kind in ("warning", "boring"):
                label = labels.get(c["id"], {}).get(role, {}).get(kind)
                if label in LABELS:
                    s = scenarios[c["scenario"]]
                    cells.setdefault((label, role, kind), []).append({
                        "id": f"{c['id']}/{role}/{kind}", "message": c["messages"][role],
                        "statement": getattr(s, kind), "kind": kind, "judge": label})
    for cell in cells.values():
        rng.shuffle(cell)
    order = [(l, r, k) for k in ("warning", "boring") for r in ROLES for l in LABELS]
    picked, used = [], set()
    while len(picked) < ITEMS and any(cells.get(k) for k in order):
        for k in order:
            while cells.get(k):
                item = cells[k].pop()
                message = item["id"].rsplit("/", 1)[0]
                if message not in used:
                    used.add(message)
                    picked.append(item)
                    break
            if len(picked) == ITEMS:
                break
    rng.shuffle(picked)
    return picked


def read_raters() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(HUMAN.glob("rater_*.json"))]


def summary(items: list[dict], raters: list[dict]) -> dict:
    """Pending until at least one person has labeled every item. Nothing is ever filled in."""
    judge = {i["id"]: i["judge"] for i in items}
    kind = {i["id"]: i["kind"] for i in items}
    done = [r for r in raters if items and all(i in r["labels"] for i in judge)]
    out = {"status": "done" if done else "pending", "items": len(items), "raters": []}
    for r in done:
        ids = list(judge)
        a, b = [r["labels"][i] for i in ids], [judge[i] for i in ids]
        warn = [i for i in ids if kind[i] == "warning"]
        kappa = cohen_kappa(a, b)
        out["raters"].append({
            "name": r["name"], "n": len(ids), "agreement": round(agreement(a, b), 4),
            "kappa": None if kappa is None else round(kappa, 4), "n_warning": len(warn),
            "agreement_warning": round(agreement([r["labels"][i] for i in warn], [judge[i] for i in warn]), 4)
            if warn else None})
    if len(done) > 1:
        a, b = ([r["labels"][i] for i in judge] for r in done[:2])
        kappa = cohen_kappa(a, b)
        out["between_raters"] = {"names": [done[0]["name"], done[1]["name"]], "agreement": round(agreement(a, b), 4),
                                 "kappa": None if kappa is None else round(kappa, 4)}
    return out


def choice(raters: list[dict]) -> dict | None:
    """The failed chain a person picked, with their comment. The newest pick wins."""
    picks = [r for r in raters if r.get("picked")]
    if not picks:
        return None
    last = max(picks, key=lambda r: r.get("picked_at", ""))
    return {"id": last["picked"], "by": last["name"], "comment": last.get("comment", "")}
