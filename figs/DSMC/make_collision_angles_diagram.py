"""Diagram of the post-collision relative velocity g' in spherical polars.

The pre-collision relative velocity g points along the z axis. Energy
conservation puts g' on the sphere |g'| = |g|. It is given by the collision
angle chi (the polar angle, measured from g) and the azimuth phi (measured
in the x-y plane from the x axis), as in ordinary spherical polars.

    collision_angles.svg

The 3D scene is projected onto the page by hand (orthographic projection)
rather than with mplot3d, so that we control exactly what is drawn in front
of what: curves on the far side of the sphere are dashed and faded.

Everything you might want to tweak is in the SETTINGS block below.

Run with:  python make_collision_angles_diagram.py [--preview out.png]
Needs numpy and matplotlib.
"""
import argparse
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch

HERE = Path(__file__).parent

# ---------------------------------------------------------------- SETTINGS --
# Colours, matching the website and the other DSMC figures
BACKGROUND = "#FAF8F3"
INK = "#002147"          # Oxford blue: axes, g, sphere outline
GRID = "#9A9A9A"         # construction lines
ACCENT = "#C8102E"       # g' and its angles
SPHERE_RGB = (0.55, 0.72, 0.95)   # base colour of the translucent sphere
SPHERE_ALPHA = 0.28               # opacity at the brightest point

# Viewpoint, in degrees (as for matplotlib's 3D view_init)
ELEVATION = 20
AZIMUTH = 40

# Geometry
R = 1.0                  # |g| = |g'|, the sphere's radius
CHI = 50                 # collision angle drawn, degrees
PHI = 75                 # azimuthal angle drawn, degrees
AXIS_LENGTHS = (1.75 * R, 1.6 * R, 1.4 * R)   # x, y, z
CHI_ARC_RADIUS = 0.38 * R
PHI_ARC_RADIUS = 0.42 * R

# Optional extras
SHOW_AXES = False       # x, y, z axes; if off, a radius marks phi = 0
SHOW_EQUATOR = True
SHOW_CHI_CONE = True     # circle of fixed chi on which g' lies (phi uniform)
SHOW_MERIDIAN = True     # great circle through g and g'
SHOW_PROJECTION = True   # dropped lines from g' to the x-y plane

FIGSIZE = (4.2, 4.2)
FONTSIZE = 13
OUTPUT = "collision_angles.svg"
# ---------------------------------------------------------------------------

elev, azim = np.radians(ELEVATION), np.radians(AZIMUTH)
# Orthonormal camera basis: RIGHT and UP span the page, VIEW points at viewer
RIGHT = np.array([-np.sin(azim), np.cos(azim), 0.0])
UP = np.array([-np.sin(elev) * np.cos(azim), -np.sin(elev) * np.sin(azim),
               np.cos(elev)])
VIEW = np.cross(RIGHT, UP)


def proj(p):
    """Project 3D point(s) of shape (..., 3) onto the page."""
    p = np.asarray(p, dtype=float)
    return np.stack([p @ RIGHT, p @ UP], axis=-1)


def unit(chi, phi):
    """Unit vector at polar angle chi, azimuth phi (radians)."""
    return np.array([np.sin(chi) * np.cos(phi), np.sin(chi) * np.sin(phi),
                     np.cos(chi)])


def sphere_curve(ax, points, colour, lw=1.2, alpha=1.0, back_alpha=0.35,
                 zorder=3):
    """Draw a curve lying on the sphere: solid in front, dashed behind."""
    points = np.asarray(points)
    front = points @ VIEW >= 0
    # Split into runs of constant visibility, overlapping by one point so
    # the pieces join up
    breaks = np.flatnonzero(np.diff(front.astype(int))) + 1
    starts = np.r_[0, breaks]
    ends = np.r_[breaks, len(points)]
    for s, e in zip(starts, ends):
        seg = proj(points[max(s - 1, 0):e + 1 if e < len(points) else e])
        if front[s]:
            ax.plot(*seg.T, color=colour, lw=lw, alpha=alpha, zorder=zorder,
                    solid_capstyle="round")
        else:
            ax.plot(*seg.T, color=colour, lw=lw * 0.9, alpha=back_alpha,
                    ls=(0, (4, 3)), zorder=zorder - 1)


def line(ax, a, b, **kw):
    ax.plot(*proj([a, b]).T, **kw)


def arrow(ax, a, b, colour, lw=2.0, zorder=6, scale=14):
    ax.add_patch(FancyArrowPatch(
        proj(a), proj(b), arrowstyle="-|>", mutation_scale=scale, lw=lw,
        color=colour, shrinkA=0, shrinkB=0, zorder=zorder))


def label(ax, p, text, colour=INK, offset=(0, 0), **kw):
    """Label 3D point p, nudged by offset (in points) on the page."""
    ax.annotate(text, proj(p), xytext=offset, textcoords="offset points",
                fontsize=FONTSIZE, color=colour, ha="center", va="center",
                **kw)


def shaded_sphere(ax):
    """Translucent sphere: a lit disc drawn as an RGBA image."""
    n = 500
    u = np.linspace(-R, R, n)
    X, Y = np.meshgrid(u, u)
    rho2 = (X**2 + Y**2) / R**2
    inside = rho2 <= 1
    depth = np.sqrt(np.clip(1 - rho2, 0, None))
    # Surface normal in camera coordinates (right, up, towards viewer)
    normal = np.stack([X / R, Y / R, depth], axis=-1)
    light = np.array([-0.5, 0.6, 0.65])
    light /= np.linalg.norm(light)
    lambert = np.clip(normal @ light, 0, 1)
    shade = 0.55 + 0.45 * lambert
    rgba = np.zeros((n, n, 4))
    rgba[..., :3] = np.array(SPHERE_RGB) * shade[..., None] + (1 - shade[..., None]) * 0.15
    rgba[..., :3] = np.clip(rgba[..., :3] + 0.35 * lambert[..., None]**8, 0, 1)
    # More opaque towards the rim, as for a real translucent shell
    rgba[..., 3] = inside * SPHERE_ALPHA * (0.55 + 0.45 * (1 - depth))
    ax.imshow(rgba, extent=(-R, R, -R, R), origin="lower",
              interpolation="bilinear", zorder=0)
    ax.add_patch(Circle((0, 0), R, fill=False, ec=INK, lw=1.4, alpha=0.8,
                        zorder=4))


def draw():
    chi, phi = np.radians(CHI), np.radians(PHI)
    g = np.array([0, 0, R])
    g_new = R * unit(chi, phi)
    foot = np.array([g_new[0], g_new[1], 0])  # g' dropped onto the x-y plane

    fig = plt.figure(figsize=FIGSIZE, facecolor=BACKGROUND)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_aspect("equal")
    ax.axis("off")
    if SHOW_AXES:
        pad = 0.22
        ends = proj(np.diag(AXIS_LENGTHS))
    else:
        pad = 0.06
        ends = np.zeros((1, 2))
    ax.set_xlim(min(-R, *ends[:, 0]) - pad, max(R, *ends[:, 0]) + pad)
    ax.set_ylim(min(-R, *ends[:, 1]) - pad, max(R, *ends[:, 1]) + pad)

    shaded_sphere(ax)

    s = np.linspace(0, 2 * np.pi, 400)
    if SHOW_EQUATOR:
        sphere_curve(ax, R * np.stack([np.cos(s), np.sin(s), 0 * s], -1),
                     INK, lw=1.0, alpha=0.6)
    if SHOW_MERIDIAN:
        t = np.linspace(0, np.pi, 200)
        for p in (phi, phi + np.pi):
            sphere_curve(ax, R * np.stack([unit(ti, p) for ti in t]),
                         GRID, lw=0.9, alpha=0.8)
    if SHOW_CHI_CONE:
        sphere_curve(ax, np.stack([R * unit(chi, si) for si in s]),
                     ACCENT, lw=1.3, alpha=0.75, back_alpha=0.4)

    if SHOW_AXES:
        # x, y in the plane, z along g
        for i, name in enumerate("xyz"):
            end = AXIS_LENGTHS[i] * np.eye(3)[i]
            arrow(ax, np.zeros(3), end, INK, lw=1.0, zorder=2, scale=10)
            label(ax, 1.08 * end, f"${name}$")
    else:
        # A radius to the equator, from which phi is measured
        line(ax, np.zeros(3), [R, 0, 0], color=INK, lw=1.0, alpha=0.6,
             zorder=3)

    if SHOW_PROJECTION:
        dash = dict(color=GRID, lw=1.0, ls=(0, (3, 3)), zorder=3)
        line(ax, np.zeros(3), foot, **dash)
        line(ax, foot, g_new, **dash)

    # Angle arcs
    t = np.linspace(0, chi, 60)
    chi_arc = CHI_ARC_RADIUS * np.stack([unit(ti, phi) for ti in t])
    ax.plot(*proj(chi_arc).T, color=ACCENT, lw=1.4, zorder=5)
    label(ax, CHI_ARC_RADIUS * unit(chi / 2, phi), r"$\chi$", ACCENT,
          offset=(9, 6))

    p = np.linspace(0, phi, 60)
    phi_arc = PHI_ARC_RADIUS * np.stack([np.cos(p), np.sin(p), 0 * p], -1)
    ax.plot(*proj(phi_arc).T, color=ACCENT, lw=1.4, zorder=5)
    label(ax, PHI_ARC_RADIUS * np.array([np.cos(phi / 2), np.sin(phi / 2), 0]),
          r"$\phi$", ACCENT, offset=(1, -11))

    # The relative velocities
    arrow(ax, np.zeros(3), g, INK, lw=2.2, zorder=7)
    label(ax, g, r"$\mathbf{g}$", INK, offset=(-12, -14))
    arrow(ax, np.zeros(3), g_new, ACCENT, lw=2.2, zorder=7)
    label(ax, g_new, r"$\mathbf{g}'$", ACCENT, offset=(10, 8))
    ax.add_patch(Circle((0, 0), 0.025, color=INK, zorder=8))
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--preview", type=Path,
                        help="also write a PNG here, for a quick look")
    args = parser.parse_args()

    plt.rcParams["svg.fonttype"] = "path"
    fig = draw()
    path = HERE / OUTPUT
    fig.savefig(path, facecolor=BACKGROUND, metadata={"Date": None})
    print(f"wrote {path}")
    if args.preview:
        fig.savefig(args.preview, facecolor=BACKGROUND, dpi=200)
        print(f"wrote {args.preview}")
    plt.close(fig)


if __name__ == "__main__":
    main()
