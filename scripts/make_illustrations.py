"""Draws original illustrations for every dish, kitchen and banner, so the site looks
complete without photos. Run from the project root:  python scripts/make_illustrations.py
A real photo with the same name (.jpg) automatically replaces its drawing in the app."""
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "frontend" / "public" / "images"


def shade(color, f):
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    if f >= 0:
        r, g, b = (round(v + (255 - v) * f) for v in (r, g, b))
    else:
        r, g, b = (round(v * (1 + f)) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def spot(rng, zone):
    a = rng.uniform(0, math.tau)
    d = zone * math.sqrt(rng.random())
    return d * math.cos(a), d * math.sin(a)


# ---- drawing operations: each returns SVG text, centred on (0, 0) ----
def disc(rng, color, r, cx=0, cy=0):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r * .92:.1f}" fill="none" stroke="{shade(color, .3)}" stroke-width="3" opacity=".55"/>'
        f'<ellipse cx="{cx - r * .3:.1f}" cy="{cy - r * .38:.1f}" rx="{r * .34:.1f}" ry="{r * .16:.1f}" fill="#fff" opacity=".2" transform="rotate(-25 {cx - r * .3:.1f} {cy - r * .38:.1f})"/>'
    )


def dots(rng, color, n, zone, rmin, rmax, cx=0, cy=0):
    out = []
    for _ in range(n):
        x, y = spot(rng, zone)
        r = rng.uniform(rmin, rmax)
        out.append(
            f'<circle cx="{cx + x:.1f}" cy="{cy + y:.1f}" r="{r:.1f}" fill="{color}"/>'
            f'<circle cx="{cx + x - r * .3:.1f}" cy="{cy + y - r * .3:.1f}" r="{r * .35:.1f}" fill="{shade(color, .45)}" opacity=".7"/>'
        )
    return "".join(out)


def leaves(rng, color, n, zone, size, cx=0, cy=0):
    out = []
    for _ in range(n):
        x, y = spot(rng, zone)
        s = rng.uniform(size * .7, size * 1.2)
        a = rng.uniform(0, 360)
        out.append(
            f'<g transform="translate({cx + x:.1f} {cy + y:.1f}) rotate({a:.0f})">'
            f'<path d="M0 0C{s * .5:.1f} {-s * .55:.1f} {s:.1f} {-s * .15:.1f} {s:.1f} 0C{s:.1f} {s * .15:.1f} {s * .5:.1f} {s * .55:.1f} 0 0Z" fill="{color}"/>'
            f'<path d="M0 0H{s * .9:.1f}" stroke="{shade(color, -.25)}" stroke-width="1.5"/></g>'
        )
    return "".join(out)


def chunks(rng, color, n, zone, size, cx=0, cy=0, ar=1):
    out = []
    for _ in range(n):
        x, y = spot(rng, zone)
        s = rng.uniform(size * .75, size * 1.15)
        h = s * ar
        a = rng.uniform(0, 180)
        out.append(
            f'<g transform="translate({cx + x:.1f} {cy + y:.1f}) rotate({a:.0f})">'
            f'<rect x="{-s / 2:.1f}" y="{-h / 2:.1f}" width="{s:.1f}" height="{h:.1f}" rx="{min(s, h) * .3:.1f}" fill="{color}"/>'
            f'<rect x="{-s / 2 + 3:.1f}" y="{-h / 2 + 2:.1f}" width="{s - 6:.1f}" height="{h * .38:.1f}" rx="{min(s, h) * .15:.1f}" fill="{shade(color, .35)}" opacity=".55"/></g>'
        )
    return "".join(out)


def strands(rng, color, n, zone, width=7, cx=0, cy=0):
    out = []
    for _ in range(n):
        x1, y1 = spot(rng, zone)
        x2, y2 = spot(rng, zone)
        qx, qy = spot(rng, zone * 1.2)
        out.append(
            f'<path d="M{cx + x1:.1f} {cy + y1:.1f}Q{cx + qx:.1f} {cy + qy:.1f} {cx + x2:.1f} {cy + y2:.1f}" '
            f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" fill="none"/>'
        )
    return "".join(out)


def slices(rng, color, inner, n, zone, r, cx=0, cy=0):
    out = []
    for _ in range(n):
        x, y = spot(rng, zone)
        out.append(
            f'<circle cx="{cx + x:.1f}" cy="{cy + y:.1f}" r="{r}" fill="{color}"/>'
            f'<circle cx="{cx + x:.1f}" cy="{cy + y:.1f}" r="{r * .78:.1f}" fill="{inner}"/>'
            f'<circle cx="{cx + x:.1f}" cy="{cy + y:.1f}" r="{r * .3:.1f}" fill="{color}" opacity=".45"/>'
        )
    return "".join(out)


def rings(rng, color, n, zone, r, width=6, cx=0, cy=0):
    out = []
    for _ in range(n):
        x, y = spot(rng, zone)
        out.append(
            f'<circle cx="{cx + x:.1f}" cy="{cy + y:.1f}" r="{r}" fill="none" stroke="{color}" stroke-width="{width}"/>'
        )
    return "".join(out)


def rect(rng, color, x, y, w, h, rx=16):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}"/>'


def wedges(rng, colors, r):
    n = len(colors)
    out = []
    for i, c in enumerate(colors):
        a0 = math.tau * i / n - math.pi / 2
        a1 = math.tau * (i + 1) / n - math.pi / 2
        out.append(
            f'<path d="M0 0L{r * math.cos(a0):.1f} {r * math.sin(a0):.1f}A{r} {r} 0 0 1 {r * math.cos(a1):.1f} {r * math.sin(a1):.1f}Z" '
            f'fill="{c}" stroke="#fff" stroke-opacity=".55" stroke-width="3"/>'
        )
    return "".join(out)


def around(rng, colors, n, orbit, r):
    out = []
    for i in range(n):
        a = math.tau * i / n
        x, y = orbit * math.cos(a), orbit * math.sin(a)
        c = colors[i % len(colors)]
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="{shade(c, -.12)}" stroke-width="2"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .76:.1f}" fill="{shade(c, .22)}"/>'
        )
    return "".join(out)


def roll(rng, cx, cy, r=46):
    fills = ["#f08a24", "#4f9a3f", "#f2d14b", "#e9798d", "#8b5a3c"]
    out = [
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#1f2326"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r * .85:.1f}" fill="#fbf7ee"/>',
    ]
    for i, c in enumerate(fills):
        a = math.tau * i / len(fills) + rng.uniform(0, .5)
        out.append(
            f'<circle cx="{cx + r * .38 * math.cos(a):.1f}" cy="{cy + r * .38 * math.sin(a):.1f}" r="{r * .19:.1f}" fill="{c}"/>'
        )
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r * .12:.1f}" fill="#f2d14b"/>')
    return "".join(out)


OPS = {f.__name__: f for f in (disc, dots, leaves, chunks, strands, slices, rings, rect, wedges, around, roll)}


# ---- serving vessels ----
def vessel(kind, color):
    if kind == "board":
        return (
            f'<rect x="-205" y="-165" width="410" height="330" rx="34" fill="#000" opacity=".14" transform="translate(6 12)"/>'
            f'<rect x="-205" y="-165" width="410" height="330" rx="34" fill="{color}"/>'
            f'<rect x="-190" y="-150" width="380" height="300" rx="26" fill="none" stroke="{shade(color, -.15)}" stroke-width="3"/>'
        )
    inner = shade(color, -.06) if kind == "plate" else shade(color, -.28)
    return (
        '<ellipse cx="6" cy="14" rx="206" ry="200" fill="#000" opacity=".14"/>'
        f'<circle r="200" fill="{color}"/>'
        f'<circle r="200" fill="none" stroke="{shade(color, -.18)}" stroke-width="5"/>'
        f'<circle r="176" fill="{inner}"/>'
        f'<circle r="176" fill="none" stroke="{shade(color, -.2)}" stroke-width="2.5"/>'
    )


def glass(liquid, foam, garnish):
    top = ""
    if garnish == "berries":
        rng = random.Random(7)
        top = dots(rng, "#7a1f55", 5, 26, 11, 15, 0, -150) + dots(rng, "#c2417f", 4, 22, 9, 12, 8, -158)
    else:
        top = (
            '<circle cx="92" cy="-150" r="46" fill="#f4d03f"/><circle cx="92" cy="-150" r="37" fill="#fbe88a"/>'
            + "".join(
                f'<path d="M92 -150L{92 + 34 * math.cos(math.tau * i / 8):.1f} {-150 + 34 * math.sin(math.tau * i / 8):.1f}" stroke="#f4d03f" stroke-width="3"/>'
                for i in range(8)
            )
        )
    return (
        '<ellipse cx="0" cy="196" rx="125" ry="22" fill="#000" opacity=".14"/>'
        '<path d="M-95 -150L95 -150L78 182Q0 202 -78 182Z" fill="#fff" fill-opacity=".6" stroke="#fff" stroke-width="5"/>'
        f'<path d="M-88 -80L88 -80L74 174Q0 192 -74 174Z" fill="{liquid}"/>'
        f'<ellipse cx="0" cy="-80" rx="88" ry="14" fill="{foam}"/>'
        '<path d="M30 -84L74 -240" stroke="#e85d75" stroke-width="14" stroke-linecap="round"/>'
        '<path d="M-70 -60L-58 150" stroke="#fff" stroke-width="10" opacity=".35" stroke-linecap="round"/>'
        + top
    )


# ---- the 20 dishes ----
FOOD = "#fffaf0"
D = {
    "ragi-mudde-saaru": dict(bg=("#fbe7c6", "#f2b866"), v=("plate", FOOD), layers=[
        ("disc", "#6a4630", 66, -72, 22), ("disc", "#785238", 56, -14, 92),
        ("disc", "#c9772f", 74, 62, -46), ("disc", "#e9a53c", 60, 62, -46),
        ("dots", "#c0392b", 5, 40, 3, 6, 62, -46), ("leaves", "#4f9a3f", 5, 42, 16, 62, -46)]),
    "akki-roti": dict(bg=("#fdf0d2", "#e8c887"), v=("plate", "#7d9a7e"), layers=[
        ("disc", "#f0d9a6", 96, -22, 14), ("dots", "#c9a45e", 30, 80, 2, 4, -22, 14),
        ("disc", "#ead198", 86, 32, 52), ("dots", "#c9a45e", 24, 70, 2, 4, 32, 52),
        ("disc", "#fffdf6", 44, 88, -84), ("disc", "#f0efe0", 34, 88, -84), ("leaves", "#4f9a3f", 5, 24, 12, 88, -84)]),
    "bisi-bele-bath": dict(bg=("#fde6c4", "#f0a95b"), v=("bowl", "#c4663a"), layers=[
        ("disc", "#d9892f", 164), ("dots", "#f08a24", 16, 120, 5, 9), ("dots", "#6aa84f", 22, 125, 4, 6),
        ("dots", "#8a4b2a", 10, 110, 4, 6), ("disc", "#ffe9a8", 26, 0, -6), ("leaves", "#3f8f3a", 8, 100, 18)]),
    "neer-dosa": dict(bg=("#fdf3df", "#ecc98a"), v=("plate", "#7d9a7e"), layers=[
        ("disc", "#f9f0df", 88, -60, -40), ("disc", "#f3e6cf", 88, -10, 10), ("disc", "#eddcbf", 80, 40, 60),
        ("disc", "#fffdf6", 52, 88, -80), ("disc", "#e8b04f", 42, 88, -80), ("dots", "#6aa84f", 6, 28, 3, 5, 88, -80)]),
    "penne-arrabbiata": dict(bg=("#ffe3d6", "#f5a98f"), v=("plate", FOOD), layers=[
        ("disc", "#d9402a", 128), ("chunks", "#f0c970", 24, 115, 42, 0, 0, .45),
        ("chunks", "#e8b552", 10, 105, 40, 0, 0, .45), ("dots", "#a82216", 14, 110, 3, 5), ("leaves", "#3f8f3a", 7, 95, 24)]),
    "zucchini-lasagna": dict(bg=("#fde8d8", "#eeae92"), v=("plate", FOOD), layers=[
        ("rect", "#c9472b", -120, -84, 240, 168, 22), ("rect", "#f7e2a2", -104, -68, 208, 136, 16),
        ("dots", "#e9b94a", 18, 90, 6, 12), ("slices", "#6ea35a", "#c4e3a0", 4, 60, 20), ("leaves", "#2f7d3a", 3, 60, 26)]),
    "minestrone-soup": dict(bg=("#e6f1e4", "#a8cf9c"), v=("bowl", "#2f6f5e"), layers=[
        ("disc", "#e0553a", 164), ("dots", "#f08a24", 14, 120, 6, 9), ("chunks", "#7fb069", 10, 115, 18),
        ("dots", "#fff1d0", 16, 120, 5, 8), ("chunks", "#f0c970", 8, 110, 22, 0, 0, .5), ("leaves", "#2f7d3a", 4, 70, 22)]),
    "caprese-salad": dict(bg=("#ffe9e0", "#f2b3a0"), v=("plate", FOOD), layers=[
        ("around", ["#e24b3a", "#fffdf6"], 10, 112, 48), ("disc", "#fffdf6", 52, 0, 0),
        ("leaves", "#2f7d3a", 9, 48, 30), ("dots", "#1f3a1f", 10, 100, 2, 3)]),
    "veg-bibimbap": dict(bg=("#e8edf8", "#b7c5ea"), v=("bowl", "#3a3a3f"), layers=[
        ("disc", "#fbf7ee", 164), ("wedges", ["#f08a24", "#4f9a3f", "#7a5230", "#efe3b0", "#9bc77a", "#a14f7a"], 150),
        ("dots", "#fff6dc", 24, 140, 2, 3.5), ("disc", "#c8321e", 40), ("dots", "#fff1c4", 6, 26, 2, 3)]),
    "chicken-bulgogi": dict(bg=("#e4ecf4", "#a9c0d8"), v=("bowl", "#2f4858"), layers=[
        ("disc", "#fbf7ee", 164), ("chunks", "#8a4a2a", 16, 80, 42, 36, 10, .7), ("chunks", "#a85d34", 8, 70, 38, 36, 10, .7),
        ("dots", "#4f9a3f", 9, 60, 9, 14, -70, -60), ("rings", "#6aa84f", 5, 50, 10, 5, -50, 70), ("dots", "#fff", 10, 150, 1.5, 3)]),
    "japchae": dict(bg=("#efe9f6", "#c6b3e0"), v=("plate", FOOD), layers=[
        ("strands", "#7d5a4c", 46, 125, 8), ("strands", "#9c7466", 24, 118, 6),
        ("chunks", "#d9402a", 8, 110, 24, 0, 0, .3), ("chunks", "#f08a24", 8, 110, 24, 0, 0, .3),
        ("leaves", "#3f8f3a", 6, 100, 26), ("dots", "#6b4a3a", 5, 90, 10, 16), ("dots", "#fff6dc", 22, 125, 1.5, 3)]),
    "veggie-gimbap": dict(bg=("#e9edf7", "#bac6e8"), v=("board", "#c89b6a"), layers=[
        ("roll", -110, -60), ("roll", 0, -62), ("roll", 110, -60), ("roll", -55, 48), ("roll", 55, 48),
        ("disc", "#fffdf6", 34, 150, 98), ("disc", "#5a3a22", 26, 150, 98), ("dots", "#fff6dc", 14, 150, 1.5, 3)]),
    "palak-paneer": dict(bg=("#e4f0d6", "#a9cf82"), v=("bowl", "#d9a05b"), layers=[
        ("disc", "#4d7c2f", 164), ("disc", "#5f9a3a", 110, 10, -5), ("chunks", "#fff4d6", 8, 82, 40),
        ("rings", "#fffdf6", 1, 0, 40, 7), ("leaves", "#2f7d3a", 5, 70, 20)]),
    "dal-tadka": dict(bg=("#fdf0c8", "#efc65a"), v=("bowl", "#8a5a2b"), layers=[
        ("disc", "#e3b130", 164), ("disc", "#f6d77a", 90), ("rings", "#d96b1f", 1, 0, 60, 9),
        ("dots", "#c0392b", 7, 100, 5, 8), ("dots", "#8a5a2b", 18, 120, 2, 4), ("leaves", "#3f8f3a", 6, 90, 18)]),
    "paneer-tikka": dict(bg=("#fde5cc", "#eda76b"), v=("plate", "#3a454a"), layers=[
        ("chunks", "#f0a54a", 7, 92, 54), ("chunks", "#4f9a3f", 5, 95, 34), ("dots", "#8a4a1a", 14, 92, 3, 6),
        ("rings", "#a45ea6", 3, 70, 24, 8, 0, 80), ("disc", "#fffdf6", 42, 96, -86), ("disc", "#5aa845", 34, 96, -86),
        ("disc", "#f4d03f", 34, -100, 88), ("disc", "#fbe88a", 26, -100, 88)]),
    "chicken-tikka-bowl": dict(bg=("#fbe0d0", "#ea9d78"), v=("bowl", "#8f3b2a"), layers=[
        ("disc", "#b78a54", 164), ("dots", "#9a6f3c", 60, 150, 3, 5), ("chunks", "#d9622b", 9, 85, 46, 0, 0, .9),
        ("slices", "#7fb069", "#d4ecb8", 4, 120, 22), ("rings", "#a45ea6", 3, 100, 18, 6), ("leaves", "#2f7d3a", 5, 80, 20)]),
    "quinoa-bowl": dict(bg=("#e4f3e8", "#a8d9b4"), v=("bowl", "#f4efe4"), layers=[
        ("disc", "#fbf7ee", 164), ("wedges", ["#d8b97a", "#e8d8a8", "#a8cf8c", "#e0553a", "#6b4a7a", "#f3e6c8"], 148),
        ("dots", "#c9a45e", 50, 140, 2, 3.5), ("disc", "#eadbb8", 46), ("dots", "#3d2c3a", 8, 38, 3, 5), ("leaves", "#2f7d3a", 4, 30, 16)]),
    "greek-salad": dict(bg=("#e1f1d8", "#a5d28a"), v=("bowl", "#3f7d8c"), layers=[
        ("disc", "#9ccc6a", 164), ("leaves", "#7fb069", 14, 130, 50), ("chunks", "#e24b3a", 8, 110, 38),
        ("slices", "#7fb069", "#d4ecb8", 5, 115, 24), ("chunks", "#fffdf6", 6, 95, 32),
        ("dots", "#3d2c3a", 9, 115, 7, 10), ("rings", "#a45ea6", 4, 100, 22, 6)]),
    "berry-smoothie": dict(bg=("#f6dce8", "#e9a8c8"), v=("glass", "#b03a7a", "#d97aae", "berries")),
    "green-juice": dict(bg=("#e1f1cf", "#b4dc8c"), v=("glass", "#6aab3a", "#a6d36a", "lemon")),
}

KITCHENS = {
    "karavali-mane": (("neer-dosa", "bisi-bele-bath", "ragi-mudde-saaru"), ("#fbe7c6", "#e9a95d")),
    "nonnas-green-table": (("penne-arrabbiata", "zucchini-lasagna", "caprese-salad"), ("#ffe3d6", "#f5a98f")),
    "seoul-sprout": (("veg-bibimbap", "japchae", "veggie-gimbap"), ("#e7ecf7", "#b4c3ea")),
    "dhaba-naturals": (("palak-paneer", "paneer-tikka", "dal-tadka"), ("#fdebc8", "#f0b550")),
    "fresh-press-bowls": (("quinoa-bowl", "greek-salad", "berry-smoothie"), ("#e3f3e9", "#a9d88f")),
}


def dish_group(name):
    cfg = D[name]
    rng = random.Random(name)
    if cfg["v"][0] == "glass":
        return glass(*cfg["v"][1:])
    body = "".join(OPS[op](rng, *args) for op, *args in cfg["layers"])
    return vessel(*cfg["v"]) + body


def backdrop(name, c1, c2, w, h):
    rng = random.Random("bg-" + name)
    art = []
    for _ in range(6):
        art.append(f'<circle cx="{rng.uniform(0, w):.0f}" cy="{rng.uniform(0, h):.0f}" r="{rng.uniform(60, 190):.0f}" fill="#fff" opacity=".1"/>')
    for _ in range(14):
        art.append(leaves(rng, shade(c2, -.18), 1, 0, rng.uniform(26, 44), rng.uniform(0, w), rng.uniform(0, h)))
    return (
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
        f'<rect width="{w}" height="{h}" fill="url(#g)"/>' + "".join(art)
    )


def wrap(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">{body}</svg>'


def put(folder, name, svg):
    path = OUT / folder
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{name}.svg").write_text(svg, encoding="utf-8")


def main():
    for name, cfg in D.items():
        body = backdrop(name, *cfg["bg"], 800, 600) + f'<g transform="translate(400 312) scale(1.2)">{dish_group(name)}</g>'
        put("dishes", name, wrap(800, 600, body))

    for name, (dishes, bg) in KITCHENS.items():
        left, mid, right = dishes
        body = (
            backdrop(name, *bg, 1000, 625)
            + f'<g transform="translate(175 400) scale(.62)">{dish_group(left)}</g>'
            + f'<g transform="translate(825 400) scale(.62)">{dish_group(right)}</g>'
            + f'<g transform="translate(500 315) scale(.88)">{dish_group(mid)}</g>'
        )
        put("kitchens", name, wrap(1000, 625, body))

    hero = (
        backdrop("hero", "#155937", "#2f8a4d", 1600, 560)
        + f'<g transform="translate(235 290) scale(.92)">{dish_group("veg-bibimbap")}</g>'
        + f'<g transform="translate(430 470) scale(.5)">{dish_group("caprese-salad")}</g>'
        + f'<g transform="translate(1385 270) scale(.9)">{dish_group("quinoa-bowl")}</g>'
        + f'<g transform="translate(1180 470) scale(.52)">{dish_group("penne-arrabbiata")}</g>'
    )
    put("banners", "hero-bg", wrap(1600, 560, hero))
    print(f"Drew {len(D)} dishes, {len(KITCHENS)} kitchens and 1 banner in {OUT}")


main()
