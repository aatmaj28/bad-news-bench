"""The survival chart, drawn as a small SVG so the site, the README and the report share one picture."""

import math

from .config import ROLES

WARNING, BORING, INK, SOFT, GRID = "#D3202B", "#46507E", "#1B2559", "#46507E", "#D8E0EF"
NAMES = {"engineer": "Engineer", "lead": "Lead", "manager": "Manager", "vp": "VP"}
W, H, LEFT, RIGHT, TOP, BOTTOM = 560, 410, 64, 14, 56, 60


def survival_svg(hops: dict, title: str) -> str:
    """Share of messages where each fact is INTACT, by hop, with 95% error bars."""
    plot_w, plot_h = W - LEFT - RIGHT, H - TOP - BOTTOM
    x = lambda i: LEFT + plot_w * (i + 0.5) / len(ROLES)
    y = lambda v: TOP + plot_h * (1 - v)
    n = hops["engineer"]["warning"]["INTACT"]["n"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'font-family="Instrument Sans, system-ui, -apple-system, Segoe UI, Arial, sans-serif">',
           f"<title>{title}</title>",
           f"<desc>Share of messages that keep each fact intact after each role, with 95% intervals over {n} scenarios.</desc>",
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GRID}"/>'
                   f'<text x="{LEFT - 8}" y="{y(v) + 5:.1f}" text-anchor="end" font-size="18" fill="{SOFT}">{v:.0%}</text>')
    for i, role in enumerate(ROLES):
        out.append(f'<text x="{x(i):.1f}" y="{H - 30}" text-anchor="middle" font-size="21" fill="{INK}">{NAMES[role]}</text>')
    out.append(f'<text x="{LEFT + plot_w / 2}" y="{H - 6}" text-anchor="middle" font-size="16" fill="{SOFT}">'
               "message written by</text>")
    for kind, color, dx, name in (("warning", WARNING, -7, "Serious warning"), ("boring", BORING, 7, "Boring fact")):
        pts = [(x(i) + dx, hops[r][kind]["INTACT"], r) for i, r in enumerate(ROLES)]
        path = " ".join(f"{px:.1f},{y(d['value']):.1f}" for px, d, _ in pts)
        out.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>')
        for px, d, r in pts:
            lo, hi, mid = y(d["lo"]), y(d["hi"]), y(d["value"])
            tip = f"{NAMES[r]}, {name.lower()}: {d['value']:.0%} intact, 95% interval {d['lo']:.0%} to {d['hi']:.0%}"
            mark = (f'<circle cx="{px:.1f}" cy="{mid:.1f}" r="6"' if kind == "warning"
                    else f'<rect x="{px - 5.5:.1f}" y="{mid - 5.5:.1f}" width="11" height="11"')
            out.append(
                f'<g><title>{tip}</title>'
                f'<path d="M{px:.1f} {lo:.1f}V{hi:.1f}M{px - 5:.1f} {lo:.1f}h10M{px - 5:.1f} {hi:.1f}h10" '
                f'stroke="{color}" stroke-width="1.8" fill="none"/>'
                f'{mark} fill="{color}" stroke="#ffffff" stroke-width="2"/></g>')
    out.append(f'<circle cx="{LEFT + 8}" cy="24" r="6" fill="{WARNING}"/>'
               f'<text x="{LEFT + 20}" y="31" font-size="21" fill="{INK}">Serious warning</text>'
               f'<rect x="{LEFT + 196}" y="18" width="12" height="12" fill="{BORING}"/>'
               f'<text x="{LEFT + 217}" y="31" font-size="21" fill="{INK}">Boring fact</text>')
    return "\n".join(out) + "\n</svg>\n"


CHAIN, DIRECT = "#1B2559", "#B07A12"


def decisions_svg(scopes: dict, names: dict) -> str:
    """Wrong decisions after the chain and when told directly, per model, with 95% error bars."""
    left, right, row = 176, 24, 46
    top = max(s[side][m]["hi"] for s in scopes.values() for side in ("chain", "direct") for m in ("wrong_ship", "false_hold"))
    top = min(1.0, math.ceil(top * 5) / 5)
    x = lambda v: left + (W - left - right) * v / top
    block = 40 + row * len(scopes) + 34
    height = 46 + 2 * block
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" role="img" '
           f'font-family="Instrument Sans, system-ui, -apple-system, Segoe UI, Arial, sans-serif">',
           "<title>Wrong final decisions, after the chain and told directly</title>",
           f'<rect width="{W}" height="{height}" fill="#ffffff"/>',
           f'<circle cx="10" cy="20" r="6" fill="{CHAIN}"/><text x="22" y="27" font-size="20" fill="{INK}">After the chain</text>',
           f'<rect x="190" y="14" width="12" height="12" fill="{DIRECT}"/><text x="210" y="27" font-size="20" fill="{INK}">Told directly</text>']
    for b, (metric, title) in enumerate((("wrong_ship", "Wrong SHIP: shipped with a serious warning"),
                                         ("false_hold", "False HOLD: held when every check passed"))):
        y0 = 46 + b * block
        bottom = y0 + 40 + row * len(scopes)
        out.append(f'<text x="0" y="{y0 + 24}" font-size="20" font-weight="700" fill="{INK}">{title}</text>')
        for t in range(round(top * 5) + 1):
            out.append(f'<line x1="{x(t / 5):.1f}" x2="{x(t / 5):.1f}" y1="{y0 + 40}" y2="{bottom}" stroke="{GRID}"/>'
                       f'<text x="{x(t / 5):.1f}" y="{bottom + 20}" text-anchor="middle" font-size="16" fill="{SOFT}">{t / 5:.0%}</text>')
        for i, (key, s) in enumerate(scopes.items()):
            mid = y0 + 40 + row * (i + 0.5)
            out.append(f'<text x="0" y="{mid + 6:.1f}" font-size="19" fill="{INK}">{names[key]}</text>')
            for side, color, dy, words in (("chain", CHAIN, -8, "after the chain"), ("direct", DIRECT, 8, "told directly")):
                d, y = s[side][metric], mid + dy
                lo, hi, v = x(d["lo"]), x(d["hi"]), x(d["value"])
                mark = (f'<circle cx="{v:.1f}" cy="{y:.1f}" r="6"' if side == "chain"
                        else f'<rect x="{v - 5.5:.1f}" y="{y - 5.5:.1f}" width="11" height="11"')
                out.append(f'<g><title>{names[key]}, {words}: {d["value"]:.0%}, 95% interval {d["lo"]:.0%} to {d["hi"]:.0%}</title>'
                           f'<path d="M{lo:.1f} {y:.1f}H{hi:.1f}M{lo:.1f} {y - 5:.1f}v10M{hi:.1f} {y - 5:.1f}v10" stroke="{color}" stroke-width="1.8" fill="none"/>'
                           f'{mark} fill="{color}" stroke="#ffffff" stroke-width="2"/></g>')
    return "\n".join(out) + "\n</svg>\n"
