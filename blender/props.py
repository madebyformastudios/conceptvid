"""Reusable props: scissors, evidence tents, icon badges, labels."""
import bpy, math
from mathutils import Vector, Euler
from lib import *

MONT = P("assets", "fonts", "Montserrat-Black.ttf")
MONT_XB = P("assets", "fonts", "Montserrat-ExtraBold.ttf")


def face_cam(obj, cam_pos):
    """rotate obj so its local -Y faces cam_pos (text/badges are built facing -Y)."""
    d = Vector(cam_pos) - (obj.location if obj.parent is None else obj.matrix_world.translation)
    obj.rotation_euler = d.to_track_quat("-Y", "Z").to_euler()


def scissors(name, scale=1.0):
    """returns dict(root, a, b) - a/b pivot empties; rotate them about local Y to open (a +, b -)."""
    steel = mat("scissor_steel", "#dfe3ea", rough=0.18, metal=1.0)
    plastic = mat("scissor_red", "#ff4d4d", rough=0.35, coat=0.6)
    root = empty(name)
    out = {"root": root}
    for side, sgn, yoff in (("a", 1, -0.003), ("b", -1, 0.003)):
        pv = empty(f"{name}_{side}", parent=root)
        blade = [(-0.014, -0.004), (0.13, -0.0005), (0.125, 0.007), (0.03, 0.015), (-0.014, 0.009)]
        blade = [(x, z * sgn) for x, z in blade]
        if sgn < 0:
            blade = blade[::-1]
        bl = extrude_poly(f"{name}_{side}_blade", blade, 0.004, steel, bevel=0.0008)
        bl.location.y = yoff
        bl.parent = pv
        arm = box(f"{name}_{side}_arm", (0.05, 0.006, 0.01), (-0.035, yoff, 0.012 * sgn), plastic, bevel=0.003)
        arm.rotation_euler.y = -0.35 * sgn
        arm.parent = pv
        ring = torus(f"{name}_{side}_ring", 0.02, 0.0065, (-0.075, yoff, 0.028 * sgn), plastic)
        ring.rotation_euler.x = math.pi / 2
        ring.scale = (1.15, 1, 0.85)
        ring.parent = pv
        out[side] = pv
    screw = cylinder(f"{name}_screw", 0.005, 0.014, (0, 0, 0), steel, seg=16)
    screw.rotation_euler.x = math.pi / 2
    screw.parent = root
    root.scale = (scale, scale, scale)
    return out


def snip(sc, f, open_deg=28, n=1, period=6):
    """open/close n times starting at frame f; ends closed."""
    a = math.radians(open_deg) / 2
    for i in range(n):
        f0 = f + i * period
        key(sc["a"], "rotation_euler", f0, (0, -a, 0), "out")
        key(sc["b"], "rotation_euler", f0, (0, a, 0), "out")
        key(sc["a"], "rotation_euler", f0 + period // 2, (0, 0.02, 0), "out")
        key(sc["b"], "rotation_euler", f0 + period // 2, (0, -0.02, 0), "out")


def set_open(sc, f, open_deg=28, ease="out"):
    a = math.radians(open_deg) / 2
    key(sc["a"], "rotation_euler", f, (0, -a, 0), ease)
    key(sc["b"], "rotation_euler", f, (0, a, 0), ease)


def tent(name, number, size=0.03):
    """crime-scene evidence marker: yellow folded card with a black number, front faces -Y."""
    yel = mat("tent_yellow", "#ffd21f", rough=0.45, spec=0.3)
    blk = emat("tent_ink", "#111111", 1.0)
    root = empty(name)
    w, d, h = size, size * 0.9, size * 0.85
    prism = extrude_poly(name + "_card", [(-d / 2, 0), (d / 2, 0), (0, h)], w, yel, bevel=size * 0.03)
    prism.rotation_euler.z = math.pi / 2
    prism.parent = root
    t = text(name + "_num", str(number), size=h * 0.62, mats=[blk], font=font(MONT))
    slope = math.atan2(h, d / 2)
    t.rotation_euler = (slope, 0, 0)
    t.location = (0, -d / 2 * 0.58 - 0.0008, h * 0.42)
    t.parent = root
    return root


def badge(name, kind, r=0.08):
    """round flat icon badge (check / cross / question) facing -Y."""
    col = {"check": "#22c55e", "cross": "#ef4444", "q": "#3b82f6", "zero": "#64748b"}[kind]
    disc = cylinder(name, r, r * 0.16, (0, 0, 0), emat(f"badge_{kind}", col, 1.0), seg=48, bevel=r * 0.04)
    disc.rotation_euler.x = math.pi / 2
    root = empty(name + "_root")
    disc.parent = root
    disc.location = (0, 0, 0)
    ring = torus(name + "_ring", r, r * 0.07, (0, 0, 0), emat("badge_white", "#ffffff", 1.0), seg=64, ring=8)
    ring.rotation_euler.x = math.pi / 2
    ring.parent = root
    white = emat("badge_white", "#ffffff", 1.0)
    s = r
    if kind == "check":
        pts = [(-0.55, 0.05), (-0.35, 0.25), (-0.12, 0.02), (0.38, 0.52), (0.58, 0.32), (-0.12, -0.38)]
        g = extrude_poly(name + "_glyph", [(x * s, z * s) for x, z in pts], r * 0.2, white)
        g.location.y = -r * 0.1
        g.parent = root
    elif kind == "cross":
        for k, ang in enumerate((45, -45)):
            g = box(f"{name}_bar{k}", (s * 1.15, r * 0.2, s * 0.26), (0, -r * 0.1, 0), white, bevel=s * 0.05)
            g.rotation_euler.y = math.radians(ang)
            g.parent = root
    else:
        g = text(name + "_glyph", "?" if kind == "q" else "0", size=s * 1.3, mats=[white], font=font(MONT), extrude=r * 0.08)
        g.rotation_euler.x = math.pi / 2
        g.location = (0, -r * 0.12, -s * 0.05)
        g.parent = root
    return root


def label(name, body, size=0.08, fill="#ffffff", plate=None, pad=0.35, extrude=0.01, plate_depth=None):
    """3D label text facing -Y, optionally on a rounded plate. Origin at centre."""
    root = empty(name)
    t = text(name + "_txt", body, size=size, mats=[emat(f"lbl_{fill}", fill, 1.0)], font=font(MONT),
             extrude=extrude)
    t.rotation_euler.x = math.pi / 2
    t.parent = root
    if plate:
        lines = body.split("\n")
        w = max(len(l) for l in lines) * size * 0.72 + size * pad * 2
        h = len(lines) * size * 1.15 + size * pad * 1.4
        pd = plate_depth or size * 0.25
        pl = box(name + "_plate", (w, pd, h), (0, pd / 2 + extrude, 0), emat(f"plate_{plate}", plate, 1.0),
                 bevel=min(w, h) * 0.18, segs=6)
        pl.parent = root
        t.location.y = -0.001
    return root


def puff(name, loc, r, m):
    """soft steam puff = cluster of 4 spheres."""
    root = empty(name, loc)
    import random as _r
    rnd = _r.Random(hash(name) & 0xffff)
    for i in range(4):
        s = sphere(f"{name}_{i}", r * rnd.uniform(0.6, 1.0),
                   (rnd.uniform(-r, r) * 0.8, rnd.uniform(-r, r) * 0.5, rnd.uniform(-r, r) * 0.6), m, seg=16, rings=10)
        s.parent = root
    return root
