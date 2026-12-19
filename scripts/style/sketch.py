"""Hand-drawn style (matplotlib xkcd mode, Kalam font) shared with the figures of the MMR Data Format specification
(spec/figures/sketch.py there); kept as a copy so the catalogue builds on its own."""
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("svg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, Polygon

HERE = Path(__file__).resolve().parent
for f in (HERE / "fonts").glob("Kalam-*.ttf"):
    font_manager.fontManager.addfont(str(f))

INK = "#222222"
BLUE, GREEN, ORANGE, PURPLE, GREY, RED = "#2C6FB7", "#2E8B57", "#D9822B", "#8E44AD", "#5B6770", "#C0392B"


def canvas(width_cm, height_cm):
    """A figure with one axis in centimetre coordinates, origin bottom left."""
    plt.xkcd(scale=0.8, length=120, randomness=2)
    plt.rcParams.update({"font.family": "Kalam", "font.size": 11, "path.effects": [],
                         "lines.linewidth": 1.4, "lines.solid_capstyle": "round",
                         "lines.solid_joinstyle": "round", "svg.hashsalt": "mmr", "svg.fonttype": "path"})
    fig, ax = plt.subplots(figsize=(width_cm / 2.54, height_cm / 2.54))
    ax.set_xlim(0, width_cm)
    ax.set_ylim(0, height_cm)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def text(ax, x, y, s, **kw):
    kw.setdefault("ha", "center")
    kw.setdefault("va", "center")
    kw.setdefault("color", INK)
    kw.setdefault("linespacing", 1.0)
    ax.text(x, y, s, **kw)


def arrow(ax, p, q, color=INK, rad=0.0, lw=1.3, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, color=color, lw=lw,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=ls, capstyle="round",
                                 joinstyle="round"))


def stroke(ax, x, y, color=INK, lw=2.0, **kw):
    """A hand-drawn line through the points (x, y), with round ends and corners."""
    (line,) = ax.plot(x, y, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", **kw)
    return line


def chevron(ax, x, y, size=0.24, spread=32, color=INK, lw=1.7):
    """Open arrowhead at the end of the stroke (x, y): one V-shaped stroke along the stroke's final direction."""
    k = min(25, len(x) - 1)
    d = np.array([x[-1] - x[-1 - k], y[-1] - y[-1 - k]])   # chord: the direction the eye reads
    d /= np.hypot(*d)
    wings = []
    for s in (spread, -spread):
        a = np.radians(180 + s)
        wings.append([x[-1] + size * (d[0] * np.cos(a) - d[1] * np.sin(a)),
                      y[-1] + size * (d[0] * np.sin(a) + d[1] * np.cos(a))])
    line = stroke(ax, [wings[0][0], x[-1], wings[1][0]], [wings[0][1], y[-1], wings[1][1]], color=color, lw=lw)
    line.set_sketch_params(scale=0.3, length=40, randomness=2)   # a short stroke barely wobbles


def fill(ax, patch):
    """Adds a filled area drawn without wobble, so a hand-drawn outline at its exact edge covers it."""
    patch.set_sketch_params(None)
    patch.set_edgecolor("none")
    ax.add_patch(patch)


def hatch(ax, x0, x1, y0, y1, n, horizontal=True):
    """A clamp, wall or ceiling: a line with short slanted ticks behind it.

    horizontal: the line runs from x0 to x1 at y0, ticks reach to y1; otherwise it runs from y0 to y1 at x0 and
    the ticks reach to x1."""
    if horizontal:
        stroke(ax, [x0, x1], [y0, y0], lw=1.8)
        for x in np.linspace(x0 + 0.1, x1 - 0.1, n):
            stroke(ax, [x, x + 0.18], [y0, y1], lw=1.1, color=GREY)
    else:
        stroke(ax, [x0, x0], [y0, y1], lw=1.8)
        for y in np.linspace(y0 + 0.1, y1 - 0.1, n):
            stroke(ax, [x0, x1], [y, y + 0.18], lw=1.1, color=GREY)


def magnet(ax, x, y, w, h, angle=0.0, lw=1.8):
    """A bar magnet of length w and height h centred at (x, y), magnetised along its length: south blue, north red."""
    ca, sa = np.cos(angle), np.sin(angle)

    def rot(px, py):
        return x + ca * px - sa * py, y + sa * px + ca * py

    for (a, b, col) in [(-w / 2, 0, BLUE), (0, w / 2, RED)]:
        fill(ax, Polygon([rot(a, -h / 2), rot(b, -h / 2), rot(b, h / 2), rot(a, h / 2)], closed=True, fc=col + "cc"))
    px, py = zip(*[rot(a, b) for a, b in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2),
                                          (-w / 2, -h / 2)]])
    stroke(ax, px, py, lw=lw)


def save(fig, path):
    """Writes the figure as SVG to path (text as paths, no date, so rebuilds give the same file)."""
    fig.savefig(path, bbox_inches="tight", pad_inches=0.05, metadata={"Date": None})
    plt.close(fig)
