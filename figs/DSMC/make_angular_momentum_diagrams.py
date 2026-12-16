"""Diagrams for the blog post on angular momentum in DSMC.

Two particles of mass m sit in one 2D cell of side 2L, at the midpoints of
its left and right sides. The dot marks the centre of the cell, about which
angular momentum is measured.

    angular_momentum_before.svg   v1 = (v0, 0), v2 = (-v0, 0): head-on, I = 0
    angular_momentum_after.svg    v1' = (0, -v0), v2' = (0, v0): a possible
                                  outcome of the collision, I' = 2 m v0 L

Drawn in the same style as dsmc_schematic.gif (make_dsmc_gif.py).

Run with:  python make_angular_momentum_diagrams.py
Needs numpy and matplotlib.
"""
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, FancyArrowPatch, Rectangle

HERE = Path(__file__).parent

# Colours, matching the website and the DSMC GIF
BACKGROUND = "#FAF8F3"
INK = "#002147"          # Oxford blue: particles, arrows, box, captions
GRID = "#9A9A9A"
COLLIDED = "#C8102E"     # the first collision pair colour in the GIF

L = 1.0                  # half the side of the cell
V0 = 0.6                 # arrow length for speed v0, in the same units as L
PARTICLE_RADIUS = 0.06
CENTRE = np.array([L, L])
X1, X2 = np.array([0, L]), np.array([2 * L, L])


def new_panel(caption):
    fig = plt.figure(figsize=(3.4, 3.4), facecolor=BACKGROUND)
    ax = fig.add_axes([0.02, 0.0, 0.96, 0.85])
    ax.set_xlim(-0.42, 2 * L + 0.42)
    ax.set_ylim(-0.25, 2 * L + 0.12)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(0.5, 0.93, caption, fontsize=13, color=INK, ha="center",
             va="center")

    # The cell
    ax.add_patch(Rectangle((0, 0), 2 * L, 2 * L, fill=False, ec=INK, lw=2.2,
                           zorder=2))
    # Its centre, with dashed lines out to each particle
    for x in (X1, X2):
        ax.plot(*zip(x, CENTRE), color=GRID, lw=1.2, ls=(0, (5, 4)), zorder=1)
    ax.add_patch(Circle(CENTRE, 0.035, color=INK, zorder=6))
    ax.text(*(CENTRE + [0, -0.2]), r"$(L,L)$", fontsize=11, color=INK,
            ha="center", va="center")
    return fig, ax


def particle(ax, x, v, colour, name, v_name, v_label_at, v_label_ha):
    ax.add_patch(FancyArrowPatch(
        x, x + v, arrowstyle="-|>", mutation_scale=14, lw=2, color=colour,
        shrinkA=0, shrinkB=0, zorder=4))
    ax.add_patch(Circle(x, PARTICLE_RADIUS, color=colour, zorder=6))
    side = -1 if x[0] < L else 1
    ax.text(x[0] + side * 0.11, x[1], name, fontsize=12, color=INK,
            ha="right" if side < 0 else "left", va="center")
    ax.text(*v_label_at, v_name, fontsize=12, color=colour, ha=v_label_ha,
            va="center")


def save(fig, name):
    path = HERE / name
    fig.savefig(path, facecolor=BACKGROUND, metadata={"Date": None})
    plt.close(fig)
    print(f"wrote {path}")


def before():
    fig, ax = new_panel(r"Before: $I_0 = 0$")
    particle(ax, X1, np.array([V0, 0]), INK, r"$x_1$", r"$v_1$",
             X1 + [V0 / 2, 0.16], "center")
    particle(ax, X2, np.array([-V0, 0]), INK, r"$x_2$", r"$v_2$",
             X2 + [-V0 / 2, 0.16], "center")
    save(fig, "angular_momentum_before.svg")


def after():
    fig, ax = new_panel(r"After: $I' = 2mv_0L$")
    particle(ax, X1, np.array([0, -V0]), COLLIDED, r"$x_1$", r"$v_1'$",
             X1 + [-0.11, -0.75 * V0], "right")
    particle(ax, X2, np.array([0, V0]), COLLIDED, r"$x_2$", r"$v_2'$",
             X2 + [0.11, 0.75 * V0], "left")
    # Lever arms
    for x in (X1, X2):
        ax.text((x[0] + L) / 2, L + 0.12, r"$L$", fontsize=12, color=GRID,
                ha="center", va="center")
    # The net anticlockwise turn about the centre
    radius = 0.42
    ax.add_patch(Arc(CENTRE, 2 * radius, 2 * radius, theta1=200, theta2=330,
                     color=COLLIDED, lw=1.3, alpha=0.6, zorder=3))
    end = np.radians(330)
    tip = CENTRE + radius * np.array([np.cos(end), np.sin(end)])
    direction = np.array([-np.sin(end), np.cos(end)])
    ax.add_patch(FancyArrowPatch(
        tip - 0.01 * direction, tip + 0.04 * direction, arrowstyle="-|>",
        mutation_scale=11, lw=0, color=COLLIDED, alpha=0.6, zorder=3))
    save(fig, "angular_momentum_after.svg")


if __name__ == "__main__":
    plt.rcParams["svg.fonttype"] = "path"
    before()
    after()
