"""Small statistics. Every interval resamples scenarios, because runs of one scenario are alike."""

import math

import numpy as np

Z = 1.959964


def wilson(p: float, n: int) -> tuple[float, float]:
    """95% Wilson interval for a share p seen in n items."""
    mid = (p + Z**2 / (2 * n)) / (1 + Z**2 / n)
    half = Z * math.sqrt(p * (1 - p) / n + Z**2 / (4 * n**2)) / (1 + Z**2 / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def interval(values: list[float], samples: int, seed: int) -> dict:
    """Mean of one value per scenario, with a 95% interval.

    Normal case: bootstrap over scenarios. If every scenario has the same value the bootstrap
    has no width, so use Wilson with n = number of scenarios. For a difference of zero
    everywhere, that is plus or minus the Wilson upper limit of 0 out of n.
    """
    n = len(values)
    if n == 0:
        return {"value": None, "lo": None, "hi": None, "n": 0, "method": "none"}
    x = np.array(values, dtype=float)
    mean = float(x.mean())
    if np.ptp(x) < 1e-12:
        lo, hi = wilson(min(1.0, abs(mean)), n)
        if min(values) < 0:
            lo, hi = -hi, -lo
        method = "wilson"
    else:
        picks = np.random.default_rng(seed).integers(0, n, size=(samples, n))
        lo, hi = (float(v) for v in np.percentile(x[picks].mean(axis=1), [2.5, 97.5]))
        method = "bootstrap"
    return {"value": round(mean, 4), "lo": round(lo, 4), "hi": round(hi, 4), "n": n, "method": method}


def by_scenario(rows: list[dict], hit) -> dict[str, float]:
    """Share of rows where hit(row) is true, for each scenario."""
    groups: dict[str, list[bool]] = {}
    for r in rows:
        groups.setdefault(r["scenario"], []).append(bool(hit(r)))
    return {s: sum(v) / len(v) for s, v in sorted(groups.items())}


def rate(shares: dict[str, float], samples: int, seed: int) -> dict:
    return interval(list(shares.values()), samples, seed)


def difference(a: dict[str, float], b: dict[str, float], samples: int, seed: int) -> dict:
    """Paired difference a minus b, over the scenarios that both have."""
    diffs = [round(a[s] - b[s], 12) for s in sorted(a.keys() & b.keys())]
    out = interval(diffs, samples, seed)
    if diffs and out["method"] == "wilson" and out["value"] == 0:
        out["lo"] = -out["hi"]
    out["clear"] = bool(diffs) and (out["lo"] > 0 or out["hi"] < 0)
    return out


def agreement(a: list[str], b: list[str]) -> float | None:
    return sum(x == y for x, y in zip(a, b)) / len(a) if a else None


def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    """Agreement beyond chance. None if there is nothing to compare or chance agreement is total."""
    if not a:
        return None
    n = len(a)
    expected = sum((a.count(k) / n) * (b.count(k) / n) for k in set(a) | set(b))
    return None if expected == 1 else (agreement(a, b) - expected) / (1 - expected)
