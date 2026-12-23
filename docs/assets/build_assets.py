"""Draw the README pictures from docs/results.json.  Run from the repo root: python3 docs/assets/build_assets.py"""
import json

from kit import EASE, HERE, Pic, contrast, mix, save

DATA = json.loads((HERE.parent / "results.json").read_text())
ROWS = {(r["quantum"], r["window"]): r for r in DATA["results"]}
QUANTA = sorted({q for q, _ in ROWS})
WINDOWS = sorted({w for _, w in ROWS})
COLOURS = {
    "light": dict(accent="#ff9f0a", accent_ink="#8f4f00", on_accent="#2b1700"),
    "dark": dict(accent="#ff9f0a", accent_ink="#ffb340", on_accent="#2b1700"),
}
RAMP = ["#b85a00", "#e27d00", "#ff9f0a", "#ffbe55", "#ffdb9e"]   # processes 0 to 4, dark to light


def turns(rows, quantum):
    """(process, start, useful time, idle time) for each turn in the program's log."""
    for s in rows:
        idle = max(0, -s["left"])
        yield s["pid"], s["end"] - quantum, quantum - idle, idle


# ------------------------------------------------------------------ hero: one CPU lane per time slice
def block(p, x, y, w, h, dx, dy, colour, hollow=False):
    """One turn as a solid block: front, top and right-hand face. A hollow one is CPU time nobody used."""
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
    faces = (mix(colour, p.c["card"], .86), mix(colour, p.c["card"], .7), mix(colour, p.c["card"], .78)) if hollow else \
        (colour, mix(colour, "#ffffff", .38), mix(colour, "#000000", .22))
    edge = f' stroke="{mix(colour, p.c["ink"], .12)}" stroke-width="1.2" stroke-linejoin="round"' if hollow else ""
    r = f"M{f(x + w)} {f(y)}l{dx} {-dy}v{h}l{-dx} {dy}z"
    t = f"M{f(x)} {f(y)}l{dx} {-dy}h{f(w)}l{-dx} {dy}z"
    return (f'<path d="{r}" fill="{faces[2]}"{edge}/><path d="{t}" fill="{faces[1]}"{edge}/>'
            f'<path d="M{f(x)} {f(y)}h{f(w)}v{h}h{f(-w)}z" fill="{faces[0]}"{edge}/>')


def hero(p, ph, only=None):
    p.css = f".b{{animation:b .9s {EASE} both}}@keyframes b{{from{{opacity:0;transform:translateY(-14px)}}}}"
    if ph:
        p.icon(22, 22, 36)
        p.text(68, 46, "Round-robin CPU scheduler", 17, "muted", 600)
        p.text(22, 100, "How long should", 34, weight=700)
        p.text(22, 138, "a turn last?", 34, weight=700)
        p.text(22, 170, "The same five processes share one CPU.", 15, "muted")
        p.text(22, 190, "Each lane gives them a longer turn.", 15, "muted")
        lanes, x0, sc, top, pitch, h, dx, dy, small = (1, 5, 10, 20, 50), 52, .98, 252, 47, 22, 7, 7, 13
    else:
        p.icon(56, 48, 52)
        p.text(124, 83, "Round-robin CPU scheduler simulator", 26, "muted", 600)
        p.text(54, 182, "How long should a turn last?", 76, weight=700)
        p.text(56, 230, "The same five processes share one CPU. Each lane gives them a longer turn.", 26, "muted")
        lanes, x0, sc, top, pitch, h, dx, dy, small = (1, 2, 5, 10, 20, 50), 152, 3.52, 322, 66, 32, 13, 12, 21
    lanes = only or lanes
    p.text(22 if ph else 56, top - (24 if ph else 32), "Time slice", small, "muted")
    for i, q in enumerate(lanes):
        y = top + i * pitch
        rows = list(turns(DATA["timelines_window_5"][str(q)], q))
        end = len(rows) * q
        p.text(x0 - (12 if ph else 26), y + h * .76, str(q), 17 if ph else 28, weight=700, anchor="end")
        # the empty lane, the full length of the longest run
        p.add(f'<path d="M{x0} {y + h}l{dx} {-dy}h{250 * sc:g}l{-dx} {dy}z" fill="{p.c["sunk"]}"/>')
        p.add(f'<path d="M{x0} {y + h}h{250 * sc:g}" stroke="{p.c["line"]}" stroke-width="1.5"/>')
        groups = {}
        for pid, start, useful, idle in rows:
            gap = 1.6 if q >= 5 else .4 if q == 1 else .8
            gap *= .6 if ph else 1
            b = groups.setdefault(start // 10, [])
            x, w = x0 + start * sc, useful * sc
            b.append(block(p, x, y, w - (0 if idle else gap), h, dx, dy, RAMP[pid]))
            if idle:
                b.append(block(p, x + w, y, idle * sc - gap, h, dx, dy, RAMP[pid], hollow=True))
            if w > (30 if not ph else 24):
                ink = "#ffffff" if contrast("#ffffff", RAMP[pid]) >= 4.5 else "#2b1700"
                keep, p.out = p.out, []
                p.text(x + w / 2, y + h * .74, f"P{pid}", 20 if not ph else 13, ink, 700, "middle", on=RAMP[pid])
                b.append(p.out[0])
                p.out = keep
        for k, parts in groups.items():
            p.add(f'<g class="b" style="animation-delay:{k * .11:.2f}s">' + "".join(parts) + "</g>")
        word = f"{len(rows)} turns"
        p.text(x0 + end * sc + dx + (7 if ph else 16), y + h * .6, word, small, weight=600)
    y = top + len(lanes) * pitch - (8 if ph else 2)
    p.text(x0, y, "0", small, "muted")
    p.text(x0 + 125 * sc, y, "CPU time" + ("" if ph else ", in the program's own units"), small, "muted", anchor="middle")
    p.text(x0 + 250 * sc, y, "250", small, "muted", anchor="end")
    if only:
        return
    y += 30 if ph else 46
    k, bh = (18, 14) if ph else (30, 20)
    p.add(block(p, x0, y - bh + 1, k, bh, dx * .6, dy * .6, RAMP[2]))
    p.text(x0 + k + (14 if ph else 20), y, "working", small, "muted")
    x = x0 + (100 if ph else 190)
    p.add(block(p, x, y - bh + 1, k, bh, dx * .6, dy * .6, RAMP[2], hollow=True))
    p.text(x + k + (14 if ph else 20), y, "done early, CPU held" if ph else "finished early, but the CPU is held until the turn ends", small, "muted")


# ------------------------------------------------------------------ charts
def curve(p, ph, x, y, w, h, title, sub, key, ymax, ticks, fmt, marks, ref=None):
    s = 13 if ph else 20
    p.rect(x, y, w, h, "panel", 14 if ph else 20, shadow=True)
    pad = 18 if ph else 30
    p.text(x + pad, y + (32 if ph else 50), title, 19 if ph else 28, weight=700, on="panel")
    p.text(x + pad, y + (52 if ph else 82), sub, s, "muted", on="panel")
    x0, x1 = x + (54 if ph else 86), x + w - (20 if ph else 34)
    y0, y1 = y + h - (48 if ph else 74), y + (84 if ph else 130)
    px = lambda q: x0 + q / 60 * (x1 - x0)
    py = lambda v: y0 - v / ymax * (y0 - y1)
    for t in ticks:
        p.path(f"M{x0} {py(t):.1f}H{x1}", "line", 1)
        p.text(x0 - (8 if ph else 12), py(t) + s * .35, fmt(t), s, "muted", anchor="end", on="panel")
    for q in (0, 10, 20, 30, 40, 50, 60):
        p.text(px(q), y0 + (19 if ph else 30), str(q), s, "muted", anchor="middle", on="panel")
    p.text((x0 + x1) / 2, y0 + (37 if ph else 58), "time slice", s, "muted", anchor="middle", on="panel")
    pts = [(px(q), py(ROWS[q, 10][key])) for q in QUANTA]
    line = " ".join(f"L{a:.1f} {b:.1f}" for a, b in pts)[1:]
    if ref:
        rv = [(px(q), py(ref[str(q)])) for q in QUANTA]
        p.path("M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in rv), "muted", 1.5 if ph else 2.5, ' stroke-dasharray="6 6"')
        p.text(x1, rv[-1][1] + (19 if ph else 30), "if an early finish freed the CPU", s, "muted", anchor="end", on="panel")
    p.add(f'<path d="M{line}L{pts[-1][0]:.1f} {y0}L{pts[0][0]:.1f} {y0}Z" fill="{p.c["accent"]}" opacity=".12"/>')
    p.path("M" + line, "accent", 2.5 if ph else 4)
    for q, dx, dy, anchor in marks:
        v = ROWS[q, 10][key]
        k = .62 if ph else 1
        p.add(f'<circle cx="{px(q):.1f}" cy="{py(v):.1f}" r="{5 if ph else 8}" fill="{p.c["accent"]}" stroke="{p.c["panel"]}" stroke-width="{2 if ph else 3}"/>')
        if anchor == "end":   # keep the grid line out of the number
            p.rect(px(q) + dx * k - (36 if ph else 60), py(v) + dy * k - (12 if ph else 19), 36 if ph else 60, 14 if ph else 22, "panel", 0)
        p.text(px(q) + dx * k, py(v) + dy * k, f"{v:.1f}" if v < 100 else f"{v / 1000:.0f}K", 15 if ph else 24, weight=700, anchor=anchor, on="panel")


def results(p, ph):
    a = ("Switches fall", "average turns per process", "switches", 32, (0, 10, 20, 30), str,
         [(1, 16, 34, "start"), (10, 10, -16, "start"), (55, 0, -18, "middle")])
    b = ("Turnaround climbs", "average time from start to finish", "turnaround", 320000, (0, 100000, 200000, 300000),
         lambda v: f"{v // 1000}K" if v else "0", [(1, 0, 34, "start"), (10, -2, -18, "end"), (55, -8, -13, "end")],
         DATA["turnaround_with_handover_window_10"])
    if ph:
        curve(p, ph, 14, 14, 362, 290, *a)
        curve(p, ph, 14, 322, 362, 290, *b)
    else:
        curve(p, ph, 36, 36, 550, 500, *a)
        curve(p, ph, 614, 36, 550, 500, *b)


def heat(p, ph):
    """All 126 runs: average waiting time for each window and time slice."""
    s = 13 if ph else 20
    vals = [r["waiting"] for r in ROWS.values()]
    lo, hi = min(vals), max(vals)
    m, pad = (14, 18) if ph else (36, 34)
    p.rect(m, m, p.w - 2 * m, p.h - 2 * m, "panel", 14 if ph else 20, shadow=True)
    p.text(m + pad, 48 if ph else 90, "The window sets the wait", 19 if ph else 28, weight=700, on="panel")
    p.text(m + pad, 68 if ph else 122, "average wait in the queue, 126 runs" if ph else "average waiting time in the queue, all 126 runs", s, "muted", on="panel")
    x0, y0, cw, ch, gap = (62, 108, 21, 24, 2) if ph else (148, 184, 71, 38, 3)
    stops = [mix("#ffdb9e", p.c["panel"], .72), "#ffc364", "#f08c00", "#8f4400"] if p.theme == "light" else \
        [mix("#7a3c00", p.c["panel"], .62), "#9a4e00", "#ff9f0a", "#ffe3b3"]

    def shade(v):
        t = (v - lo) / (hi - lo) * 3
        i = min(int(t), 2)
        return mix(stops[i], stops[i + 1], t - i)
    for r, w in enumerate(reversed(WINDOWS)):
        y = y0 + r * ch
        p.text(x0 - (8 if ph else 14), y + ch * .5 + s * .33, str(w), s, "muted", anchor="end", on="panel")
        for i, q in enumerate(QUANTA):
            v = ROWS[q, w]["waiting"]
            p.rect(x0 + i * cw, y, cw - gap, ch - gap, shade(v), 3 if ph else 6)
            if v in (lo, hi) and not ph:
                ink = "#ffffff" if contrast("#ffffff", shade(v)) > contrast("#1f2328", shade(v)) else "#1f2328"
                p.text(x0 + i * cw + (cw - gap) / 2, y + ch * .5 + 6, f"{v:,.0f}", 20, ink, 700, "middle", on=shade(v))
    yb = y0 + len(WINDOWS) * ch
    for i, q in enumerate(QUANTA):
        if not ph or q in (1, 10, 20, 30, 40, 50, 60):
            p.text(x0 + i * cw + (cw - gap) / 2, yb + (15 if ph else 24), str(q), s, "muted", anchor="middle", on="panel")
    p.text(x0, yb + (36 if ph else 58), "time slice", s, "muted", on="panel")
    p.text(m + pad, y0 - (8 if ph else 14), "window", s, "muted", on="panel")
    # scale
    lw, bx, by = (96, 210, yb + 56) if ph else (200, 830, yb + 42)
    bx = x0 + 44 if ph else bx
    for i in range(24):
        p.add(f'<rect x="{bx + i * lw / 24:.1f}" y="{by:g}" width="{lw / 24 + .4:.1f}" height="{10 if ph else 16}" fill="{shade(lo + (hi - lo) * i / 23)}"/>')
    ty = by + (10 if ph else 15)
    p.text(bx - 10, ty, f"{lo:,.0f}", s, "muted", anchor="end", on="panel")
    p.text(bx + lw + 10, ty, f"{hi:,.0f}", s, "muted", on="panel")


# ------------------------------------------------------------------ the first ten processes, from the log
def gantt(p, ph):
    rows = list(turns(DATA["timeline_window_10_quantum_10"], 10))
    s = 13 if ph else 20
    m, pad = (14, 16) if ph else (36, 34)
    p.rect(m, m, p.w - 2 * m, p.h - 2 * m, "panel", 14 if ph else 20, shadow=True)
    p.text(m + pad, 46 if ph else 90, "The first ten processes" + ("" if ph else ", turn by turn"), 19 if ph else 28, weight=700, on="panel")
    p.text(m + pad, 66 if ph else 122, "window 10, time slice 10" if ph else "window 10, time slice 10, read from the program's log", s, "muted", on="panel")
    x0, sc, top, step, h = (58, .8, 88, 27, 17) if ph else (122, 2.86, 168, 44, 28)
    total = len(rows) * 10
    for t in range(0, total + 1, 50 if not ph else 100):
        p.path(f"M{x0 + t * sc:g} {top - 8}V{top + 10 * step - 4}", "line", 1)
        p.text(x0 + t * sc, top + 10 * step + (14 if ph else 24), str(t), s, "muted", anchor="middle", on="panel")
    for pid in range(10):
        y, mine = top + pid * step, [r for r in rows if r[0] == pid]
        end = mine[-1][1] + 10
        p.text(x0 - (10 if ph else 18), y + h * .5 + s * .35, f"P{pid}", s, weight=600, anchor="end", on="panel")
        p.path(f"M{x0} {y + h / 2:g}H{x0 + (end - 10) * sc:g}", mix(p.c["accent"], p.c["panel"], .5), 2 if ph else 3)
        for _, start, useful, idle in mine:
            p.rect(x0 + start * sc + .7, y, useful * sc - (0 if idle else 1.4), h, "accent", 2 if ph else 4)
            if idle:
                p.rect(x0 + (start + useful) * sc + 1, y + 1, idle * sc - 2, h - 2, "panel", 2 if ph else 4, "accent", sw=1.5)
        p.text(x0 + end * sc + (5 if ph else 12), y + h * .5 + s * .35, str(end), s, weight=600, on="panel")
    y = top + 10 * step + (42 if ph else 66)
    items = (("fill", "running"), ("hollow", "CPU held"), ("wait", "waiting")) if ph else \
        (("fill", "running"), ("hollow", "finished early, CPU still held"), ("wait", "waiting in the queue"))
    x = m + pad
    for kind, label in items:
        k = 15 if ph else 26
        if kind == "wait":
            p.path(f"M{x} {y - s * .35:g}h{k}", mix(p.c["accent"], p.c["panel"], .5), 2 if ph else 3)
        else:
            p.rect(x + 1, y - s * .8, k - 2, s, "accent" if kind == "fill" else "panel", 3, "accent")
        p.text(x + k + 7, y, label, s, "muted", on="panel")
        x += k + 7 + len(label) * s * .5 + (16 if ph else 34)
    if not ph:
        p.text(p.w - m - pad, y, "number: turnaround time", s, "muted", anchor="end", on="panel")


# ------------------------------------------------------------------ terminal: real output, kept by study.py
def terminal(p, ph):
    T = DATA["terminal"]
    fs, lh, m = (12.6, 19, 14) if ph else (19.5, 30, 20)
    bar = 32 if ph else 46
    p.rect(m, m, p.w - 2 * m, p.h - 2 * m - 8, "panel", 12 if ph else 16, "line", shadow=True)
    p.add(f'<path d="M{m} {m + bar}h{p.w - 2 * m}" stroke="{p.c["line"]}" stroke-width="1.5"/>')
    for i in range(3):
        p.add(f'<circle cx="{m + (18 if ph else 28) + i * (15 if ph else 24)}" cy="{m + bar / 2}" r="{4.5 if ph else 7}" fill="{p.c["line"]}"/>')
    p.text(p.w / 2, m + bar / 2 + fs * .35, "round_robin", fs, "muted", 600, "middle", on="panel")

    def pane(x, names):
        y = m + bar + lh * 1.3
        for n in names:
            p.text(x, y, "$", fs, "accent_ink", 700, on="panel", mono=True)
            p.text(x + 2 * fs * .602, y, T[n]["command"], fs, "ink", 600, on="panel", mono=True)
            y += lh
            for line in T[n]["output"]:
                strong = line.startswith("Average") or "At time" in line
                p.text(x, y, line.expandtabs(8), fs, "ink" if strong else "muted", on="panel", mono=True)
                y += lh
            y += lh * .5

    if ph:
        pane(m + 14, ("run", "summary"))
    else:
        mid = 624
        p.add(f'<path d="M{mid} {m + bar}V{p.h - m - 8}" stroke="{p.c["line"]}" stroke-width="1.5"/>')
        pane(m + 24, ("run", "summary"))
        pane(mid + 24, ("trace",))


# ------------------------------------------------------------------ diagrams
def node(p, x, y, w, h, head, *sub, s=20, hot=False, mono=False, hexa=False, tag=None):
    on = "accent" if hot else "panel"
    ink, soft = ("on_accent", "on_accent") if hot else ("ink", "muted")
    if hexa:
        k = h * .28
        p.add(f'<path d="M{x + k:g} {y}H{x + w - k:g}L{x + w:g} {y + h / 2:g}L{x + w - k:g} {y + h}H{x + k:g}L{x:g} {y + h / 2:g}Z" fill="{p.c[on]}" '
              f'stroke="{p.c["accent_ink"]}" stroke-width="2" stroke-linejoin="round"/>')
    else:
        p.rect(x, y, w, h, on, 12 if s < 16 else 16, None if hot else "line", shadow=True)
    lh = s * 1.4
    ty = y + h / 2 - len(sub) * lh / 2 + s * .38
    p.text(x + w / 2, ty, head, s * 1.1, ink, 700, "middle", on=on, mono=mono)
    for i, t in enumerate(sub, 1):
        p.text(x + w / 2, ty + i * lh, t, s, soft, 400, "middle", on=on)
    if tag:
        r = s * .68
        p.add(f'<circle cx="{x + w - 6:g}" cy="{y + 4:g}" r="{r:g}" fill="{p.c["ink"]}"/>')
        p.text(x + w - 6, y + 4 + s * .33, tag, s * .95, "card", 700, "middle", on="ink")


def linked(p, x, y, w, h, s, jobs):
    """The queue as it is in memory: Process nodes joined by their link pointers."""
    gap = s * 1.5
    nw = (w - gap * len(jobs)) / len(jobs)
    for i, (pid, burst) in enumerate(jobs):
        nx = x + i * (nw + gap)
        p.rect(nx, y, nw, h, mix(p.c["accent"], p.c["panel"], .78), 8, "accent")
        on = mix(p.c["accent"], p.c["panel"], .78)
        p.text(nx + nw / 2, y + h * .42, f"PID {pid}", s, "ink", 600, "middle", on=on, mono=True)
        p.text(nx + nw / 2, y + h * .42 + s * 1.3, f"burst {burst}", s, "ink", 400, "middle", on=on, mono=True)
        if i < len(jobs) - 1:
            p.arrow([(nx + nw + 3, y + h / 2), (nx + nw + gap - 3, y + h / 2)], "accent_ink", 2.5, head=s * .4)


def architecture(p, ph):
    b = DATA["first_ten_bursts"]
    if ph:
        s = 13
        node(p, 16, 18, 170, 68, "PF.txt", "10,000 processes", s=s, mono=True)
        node(p, 204, 18, 170, 68, "stdin", "window, quantum", s=s, mono=True)
        p.rect(16, 122, 358, 408, "sunk", 16, "line")
        p.text(32, 148, "round_robin", 15, weight=700, on="sunk", mono=True)
        p.text(358, 148, "Source.cpp", 13, "muted", anchor="end", on="sunk", mono=True)
        p.arrow([(101, 88), (101, 120)], head=6)
        p.text(110, 108, "fin", s, "muted", mono=True)
        p.arrow([(289, 88), (289, 120)], head=6)
        p.text(298, 108, "cin", s, "muted", mono=True)
        node(p, 30, 164, 330, 54, "processes_array", "Process *[10,000]", s=s, mono=True)
        p.arrow([(195, 220), (195, 254)], head=6)
        p.text(205, 242, "enqueue one window", s, "muted", on="sunk")
        p.rect(30, 256, 330, 104, "panel", 12, "line", shadow=True)
        p.text(44, 278, "Queue", 14.3, weight=700, on="panel", mono=True)
        p.text(346, 278, "head to tail", s, "muted", anchor="end", on="panel")
        linked(p, 44, 292, 318, 54, s, [(i, b[i]) for i in range(3)])
        p.arrow([(80, 362), (80, 398)], head=6)
        p.text(88, 385, "dequeue", s, "muted", on="sunk")
        p.arrow([(162, 398), (162, 362)], "accent_ink", 3, head=6)
        p.text(171, 385, "enqueue, if work is left", s, "ink", 600, on="sunk")
        node(p, 30, 400, 330, 50, "main() loop", "one turn: burst −= quantum", s=s, hot=True)
        p.arrow([(195, 452), (195, 470)], head=6)
        node(p, 30, 472, 330, 48, "three int arrays", "waiting, turnaround, switches", s=s)
        p.arrow([(101, 532), (101, 568)], head=6)
        p.arrow([(289, 532), (289, 568)], head=6)
        p.text(109, 553, "averages", s, "muted")
        p.text(297, 553, "each turn", s, "muted")
        node(p, 16, 570, 170, 68, "Summary.txt", "three averages", s=s, mono=True)
        node(p, 204, 570, 170, 68, "window=…txt", "the full log", s=s, mono=True)
        p.arrow([(101, 640), (101, 672)], head=6)
        p.arrow([(289, 640), (289, 672)], head=6)
        node(p, 16, 674, 358, 56, "docs/study.py", "14 slices × 9 windows = 126 rows", s=s, mono=True)
        p.arrow([(195, 732), (195, 760)], head=6)
        p.text(205, 750, "results.json", s, "muted", mono=True)
        node(p, 16, 762, 358, 56, "docs/assets/build_assets.py", "draws these pictures", s=s, mono=True)
        return
    s = 20
    p.rect(300, 36, 610, 600, "sunk", 24, "line")
    p.text(328, 78, "round_robin", 24, weight=700, on="sunk", mono=True)
    p.text(882, 78, "Source.cpp, one process, one thread", 20, "muted", anchor="end", on="sunk")
    node(p, 36, 94, 196, 112, "PF.txt", "10,000 processes,", "id and burst", s=s, mono=True)
    p.arrow([(234, 150), (326, 150)])
    p.text(266, 136, "fin", s, "muted", anchor="middle", mono=True)
    node(p, 36, 510, 196, 92, "stdin", "window, quantum", s=s, mono=True)
    p.arrow([(234, 556), (326, 556)])
    p.text(266, 542, "cin", s, "muted", anchor="middle", mono=True)
    # array
    p.rect(328, 104, 554, 92, "panel", 16, "line", shadow=True)
    p.text(350, 143, "processes_array", 22, weight=700, on="panel", mono=True)
    p.text(350, 173, "Process *[10,000]", 20, "muted", on="panel", mono=True)
    for i in range(10):
        p.rect(622 + i * 24, 134, 20, 32, mix(p.c["accent"], p.c["panel"], .2 + i * .075), 4)
    p.arrow([(500, 198), (500, 250)])
    p.text(516, 232, "enqueue: one window at a time", s, "muted", on="sunk")
    # queue
    p.rect(328, 252, 554, 158, "panel", 16, "line", shadow=True)
    p.text(350, 288, "Queue", 22, weight=700, on="panel", mono=True)
    p.text(860, 288, "linked list, head to tail", 20, "muted", anchor="end", on="panel")
    linked(p, 350, 308, 542, 80, 20, [(i, b[i]) for i in range(3)])
    p.arrow([(372, 412), (372, 498)])
    p.text(386, 464, "dequeue", s, "muted", on="sunk")
    p.arrow([(500, 498), (500, 412)], "accent_ink", 3.5)
    p.text(516, 464, "enqueue at the back, if work is left", s, "ink", 600, on="sunk")
    node(p, 328, 500, 200, 112, "main() loop", "one turn:", "burst −= quantum", s=s, hot=True)
    p.arrow([(530, 556), (560, 556)])
    p.rect(562, 500, 320, 112, "panel", 16, "line", shadow=True)
    for i, t in enumerate(("waiting_time[]", "turnaround_time[]", "context_switch_counter[]")):
        p.text(582, 533 + i * 30, t, 19, "ink", on="panel", mono=True)
    # outputs
    p.arrow([(912, 280), (964, 280)])
    p.text(938, 262, "fout", 19, "muted", anchor="middle", mono=True)
    node(p, 966, 226, 190, 108, "Turn log", "window=10,", "quantum=10.txt", s=s)
    p.arrow([(884, 556), (964, 556)])
    p.text(938, 540, "mean", 19, "muted", anchor="middle")
    node(p, 966, 510, 190, 92, "Summary.txt", "three averages", s=s, mono=True)
    # study
    p.arrow([(1066, 604), (1066, 684)])
    p.text(1050, 666, "read with a regular expression", s, "muted", anchor="end")
    p.arrow([(1158, 280), (1180, 280), (1180, 734), (1158, 734)], r=12, head=7)
    node(p, 836, 686, 320, 96, "docs/study.py", "14 slices × 9 windows", s=s, mono=True)
    p.arrow([(834, 734), (758, 734)])
    node(p, 446, 686, 310, 96, "docs/results.json", "126 rows and the traces", s=s, mono=True)
    p.arrow([(444, 734), (368, 734)])
    node(p, 36, 686, 330, 96, "build_assets.py", "draws these pictures", s=s, mono=True)


def flow(p, ph):
    if ph:
        s, x, w, h, step, top = 13, 56, 270, 56, 78, 20
        y = lambda i: top + i * step
        cx, L, R = x + w / 2, x, x + w
        steps = [("Read PF.txt", "then window and quantum", 0, 0, "1"), ("window < 100?", "no: stop", 1, 0, None),
                 ("Open a log file", "clear the three counters", 0, 0, None), ("Processes left?", "no: averages, window += 10", 1, 0, None),
                 ("Enqueue one window", "in file order", 0, 0, "2"), ("Queue empty?", "yes: next window", 1, 0, None),
                 ("dequeue(p)", "switches += 1", 0, 0, None), ("Everyone still queued", "waiting += quantum", 0, 0, None),
                 ("burst −= quantum", "time += quantum", 0, 1, "3"), ("burst > 0?", "yes: back of the queue", 1, 0, None),
                 ("Finished", "turnaround = time", 0, 0, None)]
        for i in range(len(steps) - 1):
            p.arrow([(cx, y(i) + h + 1), (cx, y(i + 1) - 1)], head=6)
        p.arrow([(L, y(3) + h / 2), (22, y(3) + h / 2), (22, y(1) + h / 2), (L - 1, y(1) + h / 2)], head=6)
        p.arrow([(L, y(5) + h / 2), (22, y(5) + h / 2), (22, y(3) + h - 8), (L + 10, y(3) + h - 8)], head=6)
        p.arrow([(R, y(9) + h / 2), (346, y(9) + h / 2), (346, y(5) + h / 2 + 8), (R - 3, y(5) + h / 2 + 8)], "accent_ink", 3, head=6)
        p.arrow([(R, y(10) + h / 2), (370, y(10) + h / 2), (370, y(5) + h / 2 - 8), (R - 3, y(5) + h / 2 - 8)], head=6)
        for i, (a, b, hx, hot, tag) in enumerate(steps):
            node(p, x, y(i), w, h, a, b, s=s, hexa=bool(hx), hot=bool(hot), tag=tag)
        yy = y(11) + 10
        p.text(22, yy, "No input is checked", 15, weight=700)
        for i, t in enumerate(("1  No PF.txt: it crashes.", "2  Window 0 or less: it never ends.", "3  Time slice 0 or less: it never ends.")):
            p.text(22, yy + 22 + i * 19, t, s, "muted")
        return
    s, h = 20, 80
    y = lambda i: 74 + i * 124
    A, B, C, w = 70, 534, 872, 262
    mid = h / 2
    node(p, A, y(0), w, h, "Read PF.txt", "then window, quantum", s=s, tag="1")
    p.arrow([(A + w / 2, y(0) + h + 1), (A + w / 2, y(1) - 1)])
    p.arrow([(A + w / 2, y(1) + h + 1), (A + w / 2, y(2) - 1)])
    p.text(A + w / 2 + 14, y(1) + h + 28, "yes", s, "muted")
    p.arrow([(A + w, y(1) + mid), (386, y(1) + mid)])
    p.text(358, y(1) + mid - 12, "no", s, "muted", anchor="middle")
    p.rect(388, y(1) + mid - 23, 70, 46, "ink", 23)
    p.text(423, y(1) + mid + 7, "Stop", s, "card", 700, "middle", on="ink")
    node(p, A, y(1), w, h, "window < 100?", s=s, hexa=True)
    node(p, A, y(2), w, h, "Open a log file", "clear the counters", s=s)
    p.arrow([(A + w / 2, y(2) + h + 1), (A + w / 2, y(3) - 1)])
    p.arrow([(A + w / 2, y(3) + h + 1), (A + w / 2, y(4) - 1)])
    p.text(A + w / 2 + 14, y(3) + h + 28, "no", s, "muted")
    p.arrow([(A + w, y(3) + mid), (B - 2, y(3) + mid)])
    p.text((A + w + B) / 2, y(3) + mid - 12, "yes", s, "muted", anchor="middle")
    node(p, A, y(3), w, h, "Processes left?", s=s, hexa=True)
    p.arrow([(A, y(4) + mid), (34, y(4) + mid), (34, y(1) + mid), (A - 1, y(1) + mid)])
    node(p, A, y(4), w, h, "Write the averages", "window += 10", s=s)
    node(p, B, y(3), w, h, "Enqueue a window", "in file order", s=s, tag="2")
    p.arrow([(B + w, y(3) + mid), (834, y(3) + mid), (834, y(0) + mid), (C - 1, y(0) + mid)])
    p.arrow([(C + w / 2, y(0)), (C + w / 2, 34), (492, 34), (492, y(3) - 22), (A + w - 50, y(3) - 22), (A + w - 50, y(3) - 1)])
    p.text(660, 62, "yes: load the next window", s, "muted", anchor="middle")
    for i in range(5):
        p.arrow([(C + w / 2, y(i) + h + 1), (C + w / 2, y(i + 1) - 1)])
    p.text(C + w / 2 + 14, y(0) + h + 28, "no", s, "muted")
    p.text(C + w / 2 + 14, y(4) + h + 28, "no", s, "muted")
    p.arrow([(C + w, y(4) + mid), (1168, y(4) + mid), (1168, y(0) + mid), (C + w + 1, y(0) + mid)], "accent_ink", 4)
    p.path(f"M{C} {y(5) + mid}H848Q834 {y(5) + mid} 834 {y(5) + mid - 14}V{y(3) + mid - 14}", "muted", 2.5)
    node(p, C, y(0), w, h, "Queue empty?", s=s, hexa=True)
    node(p, C, y(1), w, h, "dequeue(p)", "switches += 1", s=s)
    node(p, C, y(2), w, h, "Everyone still queued", "waiting += quantum", s=s)
    node(p, C, y(3), w, h, "burst −= quantum", "time += quantum", s=s, hot=True, tag="3")
    node(p, C, y(4), w, h, "burst > 0?", "yes: back of the queue", s=s, hexa=True)
    node(p, C, y(5), w, h, "Finished", "turnaround = time", s=s)
    p.text(B - 4, 150, "No input is checked", 24, weight=700)
    for i, (n, a, b) in enumerate((("1", "No PF.txt:", "it crashes."), ("2", "Window 0 or less:", "it never ends."), ("3", "Time slice 0 or less:", "it never ends."))):
        yy = 192 + i * 66
        p.add(f'<circle cx="{B + 10}" cy="{yy - 7}" r="13.6" fill="{p.c["ink"]}"/>')
        p.text(B + 10, yy, n, 19, "card", 700, "middle", on="ink")
        p.text(B + 36, yy, a, s, "ink")
        p.text(B + 36, yy + 27, b, s, "muted")


if __name__ == "__main__":
    save("hero", "How long should a turn last?",
         "Five processes share one CPU, drawn from the program's log. With a time slice of 1 they need 156 turns and finish at 156. "
         "With 10 they need 17 turns and finish at 170. With 50 they need 5 turns and finish at 250, because a process that "
         "finishes early still holds the CPU until its turn ends.", hero, (1200, 812), (390, 526), COLOURS)
    save("results", "Effect of the time slice on 10,000 processes",
         "As the time slice grows from 1 to 55, turns per process fall from 30.1 to 1.0 and average turnaround rises from 150 to 275 "
         "thousand time units. If an early finish freed the CPU at once, turnaround would stay near 150 thousand.", results, (1200, 580), (390, 630), COLOURS)
    save("wait", "Average waiting time for all 126 runs",
         "Waiting time grows with the window at every time slice, from 193 at window 10 and time slice 1 upwards.", heat, (1200, 664), (390, 420), COLOURS)
    save("gantt", "The first ten processes, turn by turn",
         "Timeline of 33 turns with window 10 and time slice 10. P1 finishes first at 20 and P4 last at 330.", gantt, (1200, 740), (390, 430), COLOURS)
    save("terminal", "A real run in the terminal",
         "Left: the program run with window 80 and time slice 10, then Summary.txt. Right: the first turns in its log.", terminal, (1200, 634), (390, 410), COLOURS)
    save("architecture", "Architecture of the simulator",
         "PF.txt and standard input feed one C++ program. It holds an array of Process, a linked-list Queue, a scheduling loop and three "
         "counter arrays, and writes a log and Summary.txt. study.py runs it 126 ways and saves results.json, which draws the pictures.",
         architecture, (1200, 816), (390, 836), COLOURS)
    save("flow", "The scheduling loop",
         "Processes enter the queue one window at a time. Each turn takes the first, charges a full time slice, and either puts it at "
         "the back of the queue or records its turnaround.", flow, (1200, 810), (390, 970), COLOURS)
    social = Pic("light", COLOURS, 1200, 600)   # social-preview.png is a 1280 x 640 capture of this one
    hero(social, False, only=(1, 10, 50))
    (HERE / "social-preview.svg").write_text(social.svg("How long should a turn last?", "Three lanes of CPU time.", 0))
