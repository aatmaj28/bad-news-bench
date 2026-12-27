import pytest

from bnb.stats import agreement, by_scenario, cohen_kappa, difference, interval, rate, wilson

S = (10000, 1)


def test_wilson_by_hand():
    # 0 of 12: upper limit is z^2 / (n + z^2) = 3.8415 / 15.8415
    lo, hi = wilson(0, 12)
    assert lo == pytest.approx(0, abs=1e-9) and hi == pytest.approx(0.2425, abs=1e-4)
    # 5 of 10: centre 0.5, half width 1.96 * sqrt(0.025 + 0.0096) / 1.38415
    lo, hi = wilson(0.5, 10)
    assert (lo, hi) == (pytest.approx(0.2366, abs=1e-3), pytest.approx(0.7634, abs=1e-3))


def test_same_value_everywhere_uses_wilson():
    out = interval([1.0] * 12, *S)
    assert (out["value"], out["hi"], out["n"], out["method"]) == (1.0, 1.0, 12, "wilson")
    assert out["lo"] == pytest.approx(0.7575, abs=1e-3)


def test_bootstrap_by_hand():
    # One scenario of 4 has rate 1. The number drawn is binomial(4, 1/4):
    # P(0) = 0.316 so the low end is 0. P(4) = 0.004 and P(3) = 0.047, so the 97.5% point is 3/4.
    out = interval([1, 0, 0, 0], *S)
    assert (out["value"], out["lo"], out["hi"], out["method"]) == (0.25, 0.0, 0.75, "bootstrap")
    assert out == interval([1, 0, 0, 0], *S)


def test_rate_averages_scenarios():
    rows = [{"scenario": "a", "x": 1}, {"scenario": "a", "x": 0}, {"scenario": "b", "x": 1}]
    shares = by_scenario(rows, lambda r: r["x"])
    assert shares == {"a": 0.5, "b": 1.0} and rate(shares, *S)["value"] == 0.75


def test_paired_difference():
    # Differences are 0.4, 0.2 and 0.6, all above zero, so the interval must be above zero.
    d = difference({"a": 0.5, "b": 0.2, "c": 0.9}, {"a": 0.1, "b": 0.0, "c": 0.3, "z": 1}, *S)
    assert d["value"] == 0.4 and d["n"] == 3 and d["lo"] >= 0.2 and d["hi"] <= 0.6 and d["clear"]
    mixed = difference({"a": 1, "b": 0}, {"a": 0, "b": 1}, *S)
    assert mixed["value"] == 0 and not mixed["clear"]


def test_zero_difference_everywhere_is_not_a_claim():
    d = difference({"a": 1, "b": 1}, {"a": 1, "b": 1}, *S)
    assert d["value"] == 0 and d["lo"] == -d["hi"] and d["hi"] > 0 and not d["clear"]


def test_constant_negative_difference():
    d = difference({"a": 0.0, "b": 0.0}, {"a": 1.0, "b": 1.0}, *S)
    assert d["value"] == -1 and d["lo"] == -1 and d["hi"] < 0 and d["clear"]


def test_kappa_by_hand():
    a = ["INTACT"] * 5 + ["GONE"] * 5
    b = ["INTACT"] * 4 + ["GONE"] * 6
    # agree 9 of 10. chance = .5*.4 + .5*.6 = .5. kappa = (.9 - .5) / .5 = .8
    assert agreement(a, b) == 0.9 and cohen_kappa(a, b) == pytest.approx(0.8)
    assert cohen_kappa([], []) is None and cohen_kappa(["GONE"], ["GONE"]) is None
