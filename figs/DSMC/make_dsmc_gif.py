"""Animated schematic of one DSMC timestep, saved as dsmc_schematic.gif.

Steps shown:
    1. computational particles with velocity arrows
    2. the spatial grid is drawn over them
    3. random collision pairs are chosen within cells
    4. the pairs collide and their velocities are updated
    5. every particle streams: x <- x + v dt

Each arrow is the displacement over one timestep, so in step 5 every
particle moves exactly to the tip of its arrow.

Run with:  python make_dsmc_gif.py
Needs numpy and matplotlib, plus ffmpeg on the PATH; gifsicle is used to
shrink the GIF if it is installed.
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

OUT = Path(__file__).with_name("dsmc_schematic.gif")
FPS = 20
DPI = 100
SEED = 7

# Colours, matching the website
BACKGROUND = "#FAF8F3"
INK = "#002147"          # Oxford blue: particles, arrows, box, captions
GRID = "#9A9A9A"
PAIR_COLOURS = ["#C8102E", "#E08A00", "#2E8B57", "#6A3D9A"]

NX, NY = 4, 3            # number of cells; each cell is 1 x 1
PARTICLE_RADIUS = 0.06
RING_RADIUS = 0.13
COLLIDING_CELLS = [(0, 1), (1, 2), (2, 0), (3, 1)]  # one pair in each

rng = np.random.default_rng(SEED)


# ---------------------------------------------------------------- particles

def make_particles():
    """Two or three particles in every cell, not overlapping."""
    positions, cells = [], []
    for i in range(NX):
        for j in range(NY):
            count = 2 if (i, j) in COLLIDING_CELLS else rng.choice([1, 2, 2, 3])
            placed = []
            while len(placed) < count:
                p = np.array([i, j]) + rng.uniform(0.2, 0.8, 2)
                if all(np.linalg.norm(p - q) > 0.32 for q in placed):
                    placed.append(p)
            positions += placed
            cells += [(i, j)] * count
    return np.array(positions), cells


def inside(p, margin=0.08):
    return margin < p[0] < NX - margin and margin < p[1] < NY - margin


def random_velocity(p):
    """A velocity whose one-step displacement keeps the particle in the box."""
    while True:
        angle = rng.uniform(0, 2 * np.pi)
        speed = rng.uniform(0.28, 0.45)
        v = speed * np.array([np.cos(angle), np.sin(angle)])
        if inside(p + v):
            return v


def collide(p1, p2, v1, v2):
    """Rotate the relative velocity about the centre of mass velocity.

    Momentum and kinetic energy are conserved, as in a hard sphere collision.
    """
    centre = (v1 + v2) / 2
    relative = v1 - v2
    for _ in range(1000):
        angle = rng.choice([-1, 1]) * rng.uniform(np.radians(80), np.radians(160))
        c, s = np.cos(angle), np.sin(angle)
        rotated = np.array([c * relative[0] - s * relative[1],
                            s * relative[0] + c * relative[1]])
        w1, w2 = centre + rotated / 2, centre - rotated / 2
        if inside(p1 + w1) and inside(p2 + w2):
            return w1, w2
    raise RuntimeError("no valid collision found; try another SEED")


positions, cells = make_particles()
velocities_before = np.array([random_velocity(p) for p in positions])

pairs = []
for cell in COLLIDING_CELLS:
    a, b = [k for k, c in enumerate(cells) if c == cell][:2]
    pairs.append((a, b))

velocities_after = velocities_before.copy()
for a, b in pairs:
    velocities_after[a], velocities_after[b] = collide(
        positions[a], positions[b], velocities_before[a], velocities_before[b])

pair_of = {k: n for n, (a, b) in enumerate(pairs) for k in (a, b)}


# ---------------------------------------------------------------- drawing

def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def blend(colour_a, colour_b, t):
    a, b = np.array(to_rgb(colour_a)), np.array(to_rgb(colour_b))
    return tuple((1 - t) * a + t * b)


def rotate_towards(v_from, v_to, t):
    """Interpolate a vector by angle and length, so arrows swing round."""
    a0, a1 = np.arctan2(v_from[1], v_from[0]), np.arctan2(v_to[1], v_to[0])
    turn = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
    angle = a0 + t * turn
    length = (1 - t) * np.linalg.norm(v_from) + t * np.linalg.norm(v_to)
    return length * np.array([np.cos(angle), np.sin(angle)])


fig = plt.figure(figsize=(6.4, 5.4), dpi=DPI, facecolor=BACKGROUND)
ax = fig.add_axes([0.04, 0.03, 0.92, 0.80])


def draw(caption, x, v, scene=1.0, grid=0.0, highlight=None):
    """Draw one frame.

    x, v      particle positions and velocities
    scene     overall opacity, for fading in and out
    grid      0 to 1, how much of the grid has been drawn
    highlight opacity of each collision pair's highlight
    """
    highlight = highlight if highlight is not None else [0.0] * len(pairs)
    ax.clear()
    ax.set_xlim(-0.1, NX + 0.1)
    ax.set_ylim(-0.1, NY + 0.1)
    ax.set_aspect("equal")
    ax.axis("off")
    for text in fig.texts:
        text.remove()
    fig.text(0.04, 0.9, caption, fontsize=16, color=INK, alpha=scene,
             ha="left", va="center")

    # Shade the cells that hold a collision pair
    for (i, j), h, colour in zip(COLLIDING_CELLS, highlight, PAIR_COLOURS):
        if h > 0:
            ax.add_patch(Rectangle((i, j), 1, 1, color=colour, lw=0,
                                   alpha=0.12 * h * scene, zorder=0))

    # Grid: vertical lines grow upwards, then horizontal lines grow across
    vertical, horizontal = ease(grid * 2), ease(grid * 2 - 1)
    for i in range(1, NX):
        if vertical > 0:
            ax.plot([i, i], [0, NY * vertical], color=GRID, lw=1.2,
                    ls=(0, (5, 4)), alpha=scene, zorder=1)
    for j in range(1, NY):
        if horizontal > 0:
            ax.plot([0, NX * horizontal], [j, j], color=GRID, lw=1.2,
                    ls=(0, (5, 4)), alpha=scene, zorder=1)

    # Box
    ax.add_patch(Rectangle((0, 0), NX, NY, fill=False, ec=INK, lw=2.2,
                           alpha=scene, zorder=2))

    # Pair highlights: a ring round each particle and a dashed link
    for (a, b), h, colour in zip(pairs, highlight, PAIR_COLOURS):
        if h > 0:
            ax.plot(*zip(x[a], x[b]), color=colour, lw=1.5, ls=(0, (2, 2)),
                    alpha=h * scene, zorder=3)
            for k in (a, b):
                ax.add_patch(Circle(x[k], RING_RADIUS, fill=False, ec=colour,
                                    lw=2, alpha=h * scene, zorder=5))

    # Particles and velocity arrows
    for k in range(len(x)):
        colour = INK
        if k in pair_of:
            n = pair_of[k]
            colour = blend(INK, PAIR_COLOURS[n], highlight[n])
        length = np.linalg.norm(v[k])
        if length > 0.02:
            # shrink the arrow head too once the arrow gets short
            head = 11 * min(1.0, length / 0.15)
            ax.add_patch(FancyArrowPatch(
                x[k], x[k] + v[k], arrowstyle="-|>", mutation_scale=head,
                lw=1.4, color=colour, alpha=0.9 * scene, shrinkA=0, shrinkB=0,
                zorder=4))
        ax.add_patch(Circle(x[k], PARTICLE_RADIUS, color=colour, alpha=scene,
                            zorder=6))


# ---------------------------------------------------------------- timeline

def seconds(s):
    return max(1, round(s * FPS))


def frames():
    x0, x1 = positions, positions + velocities_after
    v0, v1 = velocities_before, velocities_after
    none, full = [0.0] * len(pairs), [1.0] * len(pairs)

    # Start on a fully drawn frame, so previews of the GIF are not blank;
    # the fade-in to this frame comes at the very end of the loop.
    text = "1. Computational particles, each with a velocity"
    for _ in range(seconds(1.8)):
        yield dict(caption=text, x=x0, v=v0)

    text = "2. Divide the domain into cells"
    for f in range(seconds(1.4)):
        yield dict(caption=text, x=x0, v=v0, grid=f / seconds(1.4))
    for _ in range(seconds(0.8)):
        yield dict(caption=text, x=x0, v=v0, grid=1)

    text = "3. Choose random collision pairs within cells"
    shown = list(none)
    for n in range(len(pairs)):
        for f in range(seconds(0.4)):
            shown[n] = ease(f / seconds(0.4))
            yield dict(caption=text, x=x0, v=v0, grid=1, highlight=list(shown))
        shown[n] = 1.0
    for _ in range(seconds(1.0)):
        yield dict(caption=text, x=x0, v=v0, grid=1, highlight=full)

    text = "4. Collide: update their velocities"
    for _ in range(seconds(0.4)):
        yield dict(caption=text, x=x0, v=v0, grid=1, highlight=full)
    for f in range(seconds(1.2)):
        t = ease(f / seconds(1.2))
        v = np.array([rotate_towards(a, b, t) for a, b in zip(v0, v1)])
        yield dict(caption=text, x=x0, v=v, grid=1, highlight=full)
    for _ in range(seconds(1.0)):
        yield dict(caption=text, x=x0, v=v1, grid=1, highlight=full)

    text = r"5. Move every particle: $x \leftarrow x + v\,\Delta t$"
    for f in range(seconds(0.5)):
        fade = 1 - ease(f / seconds(0.5))
        yield dict(caption=text, x=x0, v=v1, grid=1, highlight=[fade] * len(pairs))
    # Each particle slides along its arrow, using it up as it goes
    for f in range(seconds(1.8)):
        t = ease(f / seconds(1.8))
        yield dict(caption=text, x=x0 + t * v1, v=(1 - t) * v1, grid=1)
    for _ in range(seconds(0.8)):
        yield dict(caption=text, x=x1, v=0 * v1, grid=1)

    text = "Repeat every timestep"
    for _ in range(seconds(1.2)):
        yield dict(caption=text, x=x1, v=0 * v1, grid=1)
    for f in range(seconds(0.6)):
        yield dict(caption=text, x=x1, v=0 * v1, grid=1,
                   scene=1 - ease(f / seconds(0.6)))

    text = "1. Computational particles, each with a velocity"
    for f in range(seconds(0.5)):
        yield dict(caption=text, x=x0, v=v0, scene=ease(f / seconds(0.5)))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        count = 0
        for count, frame in enumerate(frames(), start=1):
            draw(**frame)
            fig.savefig(f"{tmp}/frame_{count:04d}.png", dpi=DPI,
                        facecolor=BACKGROUND)
        print(f"rendered {count} frames ({count / FPS:.1f} s)")

        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS),
            "-i", f"{tmp}/frame_%04d.png", "-vf",
            "split[a][b];[a]palettegen=stats_mode=full[p];"
            "[b][p]paletteuse=dither=none",
            "-loop", "0", str(OUT)], check=True)

    if shutil.which("gifsicle"):
        subprocess.run(["gifsicle", "-O3", "-b", str(OUT)], check=True)
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
