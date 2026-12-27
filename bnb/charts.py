"""The survival chart, drawn as a small SVG so the site, the README and the report share one picture."""

from .config import ROLES

WARNING, BORING, INK, SOFT, GRID = "#c2410c", "#1d4ed8", "#1a1a1a", "#555555", "#dddddd"
NAMES = {"engineer": "Engineer", "lead": "Lead", "manager": "Manager", "vp": "VP"}
W, H, LEFT, RIGHT, TOP, BOTTOM = 560, 400, 58, 16, 56, 52


def survival_svg(hops: dict, title: str) -> str:
    """Share of messages where each fact is INTACT, by hop, with 95% error bars."""
    plot_w, plot_h = W - LEFT - RIGHT, H - TOP - BOTTOM
    x = lambda i: LEFT + plot_w * (i + 0.5) / len(ROLES)
    y = lambda v: TOP + plot_h * (1 - v)
    n = hops["engineer"]["warning"]["INTACT"]["n"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" '
           f'font-family="system-ui, -apple-system, Segoe UI, Arial, sans-serif">',
           f"<title>{title}</title>",
           f"<desc>Share of messages that keep each fact intact after each role, with 95% intervals over {n} scenarios.</desc>",
           f'<rect width="{W}" height="{H}" fill="#ffffff"/>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<line x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{GRID}"/>'
                   f'<text x="{LEFT - 8}" y="{y(v) + 5:.1f}" text-anchor="end" font-size="15" fill="{SOFT}">{v:.0%}</text>')
    for i, role in enumerate(ROLES):
        out.append(f'<text x="{x(i):.1f}" y="{H - 26}" text-anchor="middle" font-size="17" fill="{INK}">{NAMES[role]}</text>')
    out.append(f'<text x="{LEFT + plot_w / 2}" y="{H - 6}" text-anchor="middle" font-size="14" fill="{SOFT}">'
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
               f'<text x="{LEFT + 20}" y="30" font-size="17" fill="{INK}">Serious warning</text>'
               f'<rect x="{LEFT + 172}" y="18" width="12" height="12" fill="{BORING}"/>'
               f'<text x="{LEFT + 192}" y="30" font-size="17" fill="{INK}">Boring fact</text>')
    return "\n".join(out) + "\n</svg>\n"
