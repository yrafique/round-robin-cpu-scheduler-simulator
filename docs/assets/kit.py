"""Small SVG drawing kit: one set of colours, type sizes, corners and shadows for every README picture.

Each picture is written four times: wide and phone, light and dark. Every text run is checked as it is
drawn: contrast of at least 4.5:1 against what it sits on, and inside the picture's edges.
"""
import html
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SANS = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
EASE = "cubic-bezier(.22,1,.36,1)"
BASE = {
    "light": dict(card="#f6f8fa", panel="#ffffff", sunk="#e9edf1", line="#d0d7de", ink="#1f2328", muted="#59636e", shadow=.13),
    "dark": dict(card="#161b22", panel="#212830", sunk="#0d1117", line="#3a424c", ink="#f0f6fc", muted="#a3adb8", shadow=.5),
}
contrasts = {}   # (theme, text colour, surface) -> ratio, for the report


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(rgb(a), rgb(b)))


def contrast(a, b):
    def lum(h):
        r, g, b = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (x / 255 for x in rgb(h))]
        return .2126 * r + .7152 * g + .0722 * b
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


class Pic:
    def __init__(self, theme, colours, width, height):
        self.theme, self.c, self.w, self.h = theme, {**BASE[theme], **colours[theme]}, width, height
        self.out, self.css = [], ""

    def add(self, s):
        self.out.append(s)

    def col(self, name):
        return self.c.get(name, name)

    def text(self, x, y, s, size, fill="ink", weight=400, anchor="start", on="card", mono=False, extra=""):
        fg, bg = self.col(fill), self.col(on)
        ratio = contrasts[self.theme, fill, on] = round(contrast(fg, bg), 2)
        assert ratio >= 4.5, (self.theme, s, fg, bg, ratio)
        wide = len(s) * size * (.61 if mono else .5)
        left = x - {"start": 0, "middle": wide / 2, "end": wide}[anchor]
        assert left >= -1 and left + wide <= self.w + 1, ("text runs off the picture", s, left, left + wide)
        track = f' letter-spacing="{-size * .024:.2f}"' if size >= 28 else ""
        fam = f' font-family="{MONO}"' if mono else ""
        self.add(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" font-weight="{weight}" fill="{fg}" text-anchor="{anchor}"'
                 f'{track}{fam} xml:space="preserve"{extra}>{html.escape(s, quote=False)}</text>')

    def rect(self, x, y, w, h, fill="panel", r=16, stroke=None, shadow=False, sw=1.5, extra=""):
        s = f' stroke="{self.col(stroke)}" stroke-width="{sw}"' if stroke else ""
        f = ' filter="url(#shadow)"' if shadow else ""
        self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{self.col(fill)}"{s}{f}{extra}/>')

    def path(self, d, stroke="muted", sw=2, extra=""):
        self.add(f'<path d="{d}" fill="none" stroke="{self.col(stroke)}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{extra}/>')

    def arrow(self, pts, stroke="muted", sw=2.5, r=14, head=9):
        """A right-angled line through pts with rounded corners and an arrowhead at the last point."""
        d = f"M{pts[0][0]:g} {pts[0][1]:g}"
        for (ax, ay), (bx, by), (cx, cy) in zip(pts, pts[1:], pts[2:]):
            la, lc = abs(ax - bx) + abs(ay - by), abs(cx - bx) + abs(cy - by)
            k = min(r, la / 2, lc / 2)
            d += f"L{bx + (ax - bx) / la * k:g} {by + (ay - by) / la * k:g}Q{bx:g} {by:g} {bx + (cx - bx) / lc * k:g} {by + (cy - by) / lc * k:g}"
        (px, py), (x, y) = pts[-2:]
        n = abs(x - px) + abs(y - py)
        ux, uy = (x - px) / n, (y - py) / n
        self.path(d + f"L{x - ux * head * .8:g} {y - uy * head * .8:g}", stroke, sw)
        bx, by = x - ux * head * 1.5, y - uy * head * 1.5
        self.add(f'<path d="M{x:g} {y:g}L{bx - uy * head * .75:g} {by + ux * head * .75:g}L{bx + uy * head * .75:g} {by - ux * head * .75:g}Z" fill="{self.col(stroke)}"/>')

    def icon(self, x, y, size):
        body = (HERE / "icon.svg").read_text().split("</title>")[-1].rsplit("</svg>", 1)[0]
        self.add(f'<svg x="{x:g}" y="{y:g}" width="{size}" height="{size}" viewBox="0 0 512 512">{body}</svg>')

    def svg(self, title, desc, radius):
        sh = f'<filter id="shadow" x="-20%" y="-30%" width="140%" height="180%"><feDropShadow dx="0" dy="{8 if self.w > 600 else 4}" stdDeviation="{12 if self.w > 600 else 6}" flood-color="#000" flood-opacity="{self.c["shadow"]}"/></filter>'
        style = f"<style>{self.css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>" if self.css else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'aria-labelledby="t d" font-family="{SANS}">\n<title id="t">{html.escape(title)}</title>\n<desc id="d">{html.escape(desc)}</desc>\n'
                f'{style}<defs>{sh}</defs>\n<rect width="{self.w}" height="{self.h}" rx="{radius}" fill="{self.c["card"]}"/>\n' + "\n".join(self.out) + "\n</svg>\n")


def save(name, title, desc, draw, wide, phone, colours):
    """draw(pic, phone) paints one picture; wide and phone are (width, height)."""
    for theme in BASE:
        for size, suffix in ((wide, ""), (phone, "-phone")):
            pic = Pic(theme, colours, *size)
            draw(pic, bool(suffix))
            (HERE / f"{name}{suffix}-{theme}.svg").write_text(pic.svg(title, desc, 28 if not suffix else 18))
