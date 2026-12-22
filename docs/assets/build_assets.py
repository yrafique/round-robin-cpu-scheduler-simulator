"""Draw the README pictures from docs/results.json.  Run from the repo root: python3 docs/assets/build_assets.py"""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
DATA = json.loads((HERE.parent / "results.json").read_text())
BURSTS = DATA["first_five_bursts"]
ROWS = {(r["quantum"], r["window"]): r for r in DATA["results"]}
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif"
ICON = re.sub(r"<title.*?</title>\n", "", "".join((HERE / "icon.svg").read_text().split(">", 1)[1]).rsplit("</svg>", 1)[0])
THEMES = {
    "light": dict(card="#f6f8fa", ink="#1f2328", soft="#59636e", line="#d1d9e0", accent="#e07f00", box="#ffffff"),
    "dark": dict(card="#161b22", ink="#f0f6fc", soft="#9ea7b0", line="#3d444d", accent="#ff9f0a", box="#0d1117"),
}


def text(x, y, s, fill, size=24, weight=400, anchor="start"):
    spacing = ' letter-spacing="-0.6"' if size >= 30 else ""
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{spacing}>{s}</text>')


def svg(name, height, title, desc, draw, width=640):
    for theme, c in THEMES.items():
        hatch = (f'<defs><pattern id="idle" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                 f'<rect width="7" height="7" fill="{c["accent"]}" opacity=".16"/><path d="M0 0v7" stroke="{c["accent"]}" stroke-width="3.5"/></pattern></defs>')
        (HERE / f"{name}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img" aria-labelledby="t d" font-family="{FONT}">\n<title id="t">{title}</title>\n<desc id="d">{desc}</desc>\n'
            f'{hatch}\n<rect width="{width}" height="{height}" rx="{20 if width == 640 else 0}" fill="{c["card"]}"/>\n' + "\n".join(draw(c)) + "\n</svg>\n")


def slices(quantum):
    """(process, start, useful time, idle time) for each slice in the program's log."""
    for s in DATA["timelines_window_5"][str(quantum)]:
        idle = max(0, -s["left"])
        yield s["pid"], s["end"] - quantum, quantum - idle, idle


def bar(c, x, y, h, scale, useful, idle):
    w = useful * scale
    out = f'<rect x="{x + 1:g}" y="{y}" width="{w - 2:g}" height="{h}" rx="4" fill="{c["accent"]}"/>'
    if idle:
        out += f'<rect x="{x + w:g}" y="{y}" width="{idle * scale - 1:g}" height="{h}" rx="4" fill="url(#idle)"/>'
    return out


def legend(c, y):
    return [f'<rect x="28" y="{y - 18}" width="22" height="22" rx="4" fill="{c["accent"]}"/>', text(60, y, "working", c["soft"]),
            f'<rect x="172" y="{y - 18}" width="22" height="22" rx="4" fill="url(#idle)"/>', text(204, y, "done early, slice still running", c["soft"])]


def hero(c):
    out = ["<style>.s{animation:in .4s ease-out both}@keyframes in{from{opacity:0}}"
           "@media (prefers-reduced-motion:reduce){.s{animation:none}}</style>",
           f'<svg x="28" y="28" width="72" height="72" viewBox="0 0 512 512">{ICON}</svg>',
           text(118, 60, "Round-Robin Scheduling", c["ink"], 34, 700),
           text(118, 94, "How long should each turn on the CPU last?", c["soft"], 24)]
    x0, scale, top, step = 76, 3.15, 134, 42
    for pid in range(5):
        y = top + pid * step
        out.append(text(28, y + 25, f"P{pid}", c["ink"], 24, 600))
        out.append(f'<path d="M{x0} {y + 17}H{x0 + 170 * scale:g}" stroke="{c["line"]}" stroke-width="2"/>')
    for i, (pid, start, useful, idle) in enumerate(slices(10)):
        out.append(f'<g class="s" style="animation-delay:{i * .22:.2f}s">'
                   + bar(c, x0 + start * scale, top + pid * step, 34, scale, useful, idle) + "</g>")
    axis = top + 5 * step + 22
    out += [text(x0 + t * scale, axis, t, c["soft"], 24, 400, "middle" if t else "start") for t in (0, 50, 100, 150)]
    return out + legend(c, axis + 42)


def tradeoff(c):
    out, x0, scale = [], 28, 584 / 250
    for y, q in ((24, 10), (164, 50)):
        parts = list(slices(q))
        total = len(parts) * q
        out.append(text(x0, y + 26, f"Quantum {q}", c["ink"], 26, 700))
        out.append(text(612, y + 26, f"{len(parts)} slices, {total} time units", c["soft"], 24, 400, "end"))
        out += [bar(c, x0 + start * scale, y + 42, 48, scale, useful, idle) for _, start, useful, idle in parts]
        out.append(text(x0, y + 120, f"{sum(p[2] for p in parts)} of work, {sum(p[3] for p in parts)} idle", c["soft"]))
    return out + legend(c, 330)


def curve(c, top, title, key, ymax, ticks, fmt, marks):
    x0, x1, h = 84, 600, 170
    px = lambda q: x0 + q / 60 * (x1 - x0)
    py = lambda v: top + 50 + h - v / ymax * h
    pts = [(q, ROWS[q, 10][key]) for q in sorted({q for q, _ in ROWS})]
    out = [text(28, top + 20, title, c["ink"], 26, 700)]
    for t in ticks:
        out.append(f'<path d="M{x0} {py(t):.1f}H{x1}" stroke="{c["line"]}" stroke-width="{2 if t == 0 else 1}"/>')
        out.append(text(x0 - 12, py(t) + 8, fmt(t), c["soft"], 24, 400, "end"))
    out.append(f'<polyline fill="none" stroke="{c["accent"]}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" points="'
               + " ".join(f"{px(q):.1f},{py(v):.1f}" for q, v in pts) + '"/>')
    for q, dx, dy, anchor, label in marks:
        v = ROWS[q, 10][key]
        out.append(f'<circle cx="{px(q):.1f}" cy="{py(v):.1f}" r="7" fill="{c["accent"]}" stroke="{c["card"]}" stroke-width="3"/>')
        out.append(text(px(q) + dx, py(v) + dy, label(v), c["ink"], 24, 600, anchor))
    out += [text(px(q), top + 50 + h + 30, q, c["soft"], 24, 400, "middle") for q in (0, 20, 40, 60)]
    return out


def results(c):
    k = lambda v: f"{v / 1000:.0f}k" if v else "0"
    return (curve(c, 24, "Switches per process", "switches", 30, (0, 10, 20, 30), str,
                  [(1, 16, 32, "start", lambda v: f"{v:.1f}"), (10, 12, -14, "start", lambda v: f"{v:.1f}"), (55, 0, -18, "middle", lambda v: f"{v:.1f}")])
            + curve(c, 312, "Average turnaround time", "turnaround", 300000, (0, 100000, 200000, 300000), k,
                    [(1, -4, -18, "start", k), (10, 4, -18, "start", k), (55, 0, 40, "middle", k)])
            + [text(342, 594, "Quantum (time units per slice)", c["soft"], 24, 400, "middle")])


def flow(c):
    def box(x, y, w, h, head, sub, hot=False):
        fill, ink, soft = (c["accent"], "#1f1300", "#1f1300") if hot else (c["box"], c["ink"], c["soft"])
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" stroke="{c["accent"] if hot else c["line"]}" stroke-width="2"/>'
                + text(x + w / 2, y + 42, head, ink, 26, 700, "middle") + text(x + w / 2, y + 74, sub, soft, 24, 400, "middle"))
    arrow = lambda d: f'<path d="{d}" fill="none" stroke="{c["soft"]}" stroke-width="3" stroke-linecap="round" marker-end="url(#a)"/>'
    return [f'<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M1 1l8 4-8 4z" fill="{c["soft"]}"/></marker></defs>',
            box(24, 104, 164, 96, "PF.txt", "10,000 jobs"), box(240, 104, 164, 96, "Queue", "one window"), box(456, 104, 160, 96, "CPU", "one slice", True),
            box(456, 262, 160, 96, "Done", "log times"),
            arrow("M190 152H234"), arrow("M406 152H450"), arrow("M536 202V256"),
            arrow("M536 102C536 40 322 40 322 96"), text(429, 40, "work left: back of the queue", c["soft"], 24, 400, "middle"),
            arrow("M454 310H106V206"), text(270, 296, "queue empty: next window", c["soft"], 24, 400, "middle")]


def social(c):
    out = [f'<svg x="80" y="72" width="150" height="150" viewBox="0 0 512 512">{ICON}</svg>',
           text(266, 138, "Round-Robin Scheduling", c["ink"], 72, 700), text(268, 200, "How long should each turn on the CPU last?", c["soft"], 38)]
    for pid, start, useful, idle in slices(10):
        out.append(bar(c, 80 + start * 6.588, 284 + pid * 58, 46, 6.588, useful, idle))
    return out


if __name__ == "__main__":
    svg("hero", 440, "Round-Robin Scheduling",
        "Timeline of five processes sharing one CPU in turns of 10 time units, taken from the program's log. "
        "They need 17 turns. Three processes finish and leave, and the last turns are partly idle.", hero)
    svg("tradeoff", 352, "The same five processes with a quantum of 10 and of 50",
        "With a quantum of 10 the CPU needs 17 slices and 170 time units, 14 of them idle. "
        "With a quantum of 50 it needs 5 slices and 250 time units, 94 of them idle.", tradeoff)
    svg("results", 612, "Effect of the quantum on 10,000 processes",
        "As the quantum grows from 1 to 55, switches per process fall from 30.1 to 1.0, "
        "and average turnaround time rises from 150 thousand to 275 thousand time units.", results)
    svg("flow", 384, "How the simulator works",
        "Jobs move from PF.txt into a queue that holds one window. The CPU runs one slice of the first job. "
        "A job with work left goes to the back of the queue, a finished job is logged, and an empty queue loads the next window.", flow)
    svg("social-preview", 640, "Round-Robin Scheduling", "Icon, name and timeline.", social, 1280)
    (HERE / "social-preview-dark.svg").unlink()  # GitHub takes one PNG: social-preview.png is a 1280 x 640 capture of the light one
