"""Process sets: blob -> green tire, mold cutaway, trapped air, ruined tire, mold holes, vents/slits, name card, bald."""
import bpy, bmesh, math, random
from mathutils import Vector, Euler, Matrix
from lib import *
from props import *
from sets import sfx, RUBBER, world_of

NAVY = "#14213d"


def shake(cam, f, amp=0.012, dur=10, seed=1):
    rig = cam.parent
    if rig is None:
        rig = empty(cam.name + "_rig")
        cam.parent = rig
    key(rig, "location", f - 1, (0, 0, 0))
    wiggle(rig, "location", f, f + dur, amp, seed=seed, base=Vector((0, 0, 0)))


def lights(o, tgt, key_pow=800, fill_pow=200, rim_pow=650, dist=1.0, rim_col=(1, 1, 1), key_col=(1, 0.95, 0.88)):
    o, tgt = Vector(o), Vector(tgt)
    area("key", tgt + Vector((-2.0, -2.8, 2.6)) * dist, tgt, key_pow * dist * dist, 4.5 * dist, key_col)
    area("fill", tgt + Vector((2.8, -2.2, 0.8)) * dist, tgt, fill_pow * 1.5 * dist * dist, 5.0 * dist, (0.85, 0.92, 1))
    area("rim", tgt + Vector((1.0, 2.8, 2.2)) * dist, tgt, rim_pow * dist * dist, 3.0 * dist, rim_col)


def front_index(ob, idx=1, axis_y=-1):
    """set material index on faces whose normal points along axis_y * Y (the cut face)."""
    for p in ob.data.polygons:
        if p.normal.y * axis_y > 0.99:
            p.material_index = idx


def shape_from(ob, build_target):
    """add a shape key whose coords come from another object built with the same topology."""
    tmp = build_target()
    coords = [v.co.copy() for v in tmp.data.vertices]
    me = tmp.data
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(me)
    assert len(coords) == len(ob.data.vertices), (len(coords), len(ob.data.vertices))
    return add_shape_keys(ob, coords)


def white_puff_mat():
    return mat("puff_white", "#f4f7fb", rough=0.9, emit="#ffffff", emit_strength=0.35)


# ------------------------------------------------------------------ blob -> green tire
def set_blob(T, o):
    use(coll("blob"))
    cyc("blob_bg", o + Vector((0, 2.5, 0)), "#a996f2", width=30, depth=15, height=12, radius=2.5)
    lights(o, o + Vector((0, 0, 0.3)), 380, 110, 520, 0.9)
    raw = mat("raw_rubber", "#2a2b31", rough=0.14, spec=0.6, coat=0.9)
    blob = sphere("blob", 0.24, (0, 0, 0), raw, seg=64, rings=32)
    tex = bpy.data.textures.new("blobnoise", "CLOUDS")
    tex.noise_scale = 0.32
    drv = empty("blob_tex", o)
    d = blob.modifiers.new("disp", "DISPLACE")
    d.texture = tex
    d.strength = 0.06
    d.texture_coords = "OBJECT"
    d.texture_coords_object = drv
    sm = blob.modifiers.new("smooth", "SUBSURF")
    sm.levels = sm.render_levels = 1
    f0, f1 = T.f("Every", off=-1), T.f("goes", off=-1)
    base = o + Vector((0, 0, 0.23))
    key(drv, "location", f0, tuple(o), "lin")
    key(drv, "location", f1, tuple(o + Vector((0.25, 0.1, 0.4))), "lin")
    key(blob, "location", f0, tuple(base + Vector((0, 0, 1.3))), "in")
    key(blob, "location", f0 + 8, tuple(base))
    key(blob, "scale", f0 + 7, (0.9, 0.9, 1.15), "bez")
    key(blob, "scale", f0 + 9, (1.3, 1.3, 0.68), "elastic")
    key(blob, "scale", f0 + 34, (1, 1, 1))
    sfx(f0 + 8, "splat", 0.4)
    for ph, s in (("soft", (1.18, 1.18, 0.82)), ("sticky", (0.84, 0.84, 1.35)), ("blob", (1.12, 1.12, 0.88))):
        f = T.f(ph)
        key(blob, "scale", f, (1, 1, 1), "out")
        key(blob, "scale", f + 3, s, "elastic")
        key(blob, "scale", f + 16, (1, 1, 1))
    key(blob, "rotation_euler", f0, (0, 0, 0), "lin")
    key(blob, "rotation_euler", f1, (0, 0, 1.2), "lin")
    sfx(T.f("soft"), "squish_gel", 0.45, dur=0.5, ss=0.12)
    sfx(T.f("sticky"), "squish_gel", 0.45, dur=0.6, ss=0.32)
    fg = T.f("green")
    key(blob, "scale", fg - 7, (1, 1, 1), "backin")
    key(blob, "scale", fg - 1, (0, 0, 0))
    pm = white_puff_mat()
    rnd = random.Random(4)
    for i in range(8):
        a = i / 8 * 2 * math.pi
        p = sphere(f"blobpuff{i}", 0.05, (0, 0, 0), pm, seg=12, rings=8)
        st = base + Vector((0, -0.05, 0.05))
        en = base + Vector((math.cos(a) * 0.38, -0.1 + rnd.uniform(-0.05, 0.05), 0.12 + math.sin(a) * 0.3))
        show_between(p, fg - 2, fg + 14)
        key(p, "location", fg - 2, tuple(st), "out")
        key(p, "location", fg + 12, tuple(en))
        key(p, "scale", fg - 2, (0.4, 0.4, 0.4), "out")
        key(p, "scale", fg + 4, (1.3, 1.3, 1.3), "in")
        key(p, "scale", fg + 13, (0, 0, 0))
    sfx(fg - 2, "pop_long", 0.35)
    gmat = mat("green_tire", "#2a2b31", rough=0.3, spec=0.5, coat=0.5)
    gt = make_tire("greentire", tread=False, hairs=False, rim=False, rubber=gmat, R=0.3, W=0.2, rb=0.19)
    gt["root"].location = o + Vector((0, 0.02, 0.3))
    gt["root"].rotation_euler.z = math.radians(38)
    hub = cylinder("greentire_hole", 0.185, 0.2, (0, 0, 0), mat("hole_dark", "#0b0b0e", rough=0.9), seg=64)
    hub.rotation_euler.y = math.pi / 2
    hub.parent = gt["body"]
    pop_in(gt["root"], fg, 1.0, 10)
    col = bsdf(gmat).inputs["Base Color"]
    key(col, "default_value", fg, hexc("#2fbf5b"), "const")
    key(col, "default_value", fg + 12, hexc("#2fbf5b"), "out")
    key(col, "default_value", fg + 17, hexc("#2a2b31"))
    sfx(fg + 12, "fail_low", 0.25)
    lbl = label("lbl_notgreen", "(not actually green)", 0.042, "#1d1533", plate="#ffffff", extrude=0.002)
    lbl.location = o + Vector((0.0, -0.36, 0.74))
    lbl.rotation_euler.y = math.radians(-6)
    pop_in(lbl, fg + 15, 1.0, 8)
    sfx(fg + 15, "pop_bubble", 0.25)
    cam = camera("cam_blob", 36)
    aim(cam, f0, o + Vector((0, -1.85, 0.62)), o + Vector((0, 0, 0.3)), 36, "inout")
    aim(cam, f1, o + Vector((0.06, -1.55, 0.58)), o + Vector((0.03, 0, 0.36)), 36)
    return [(f0, cam)]


# ------------------------------------------------------------------ mold cutaway
def mold_profiles(R=0.33, W=0.22, rb=0.2, t=0.031, gd=0.015, gw=0.02):
    out = tire_outer(R, W, rb, ntread=24)
    centers = (-W * 0.24, 0.0, W * 0.24)
    out_m = [((R - gd) if abs(r - R) < 1e-9 and any(abs(h - c) < gw / 2 for c in centers) else r, h) for r, h in out]
    inner = offset_in(out, t)
    molded = out_m + inner[::-1]
    smooth = out + inner[::-1]
    green = [(rb + (r - rb) * 0.8, h * 0.94) for r, h in smooth]
    return out, out_m, inner, molded, green


def set_mold(T, o):
    use(coll("mold"))
    cyc("mold_bg", o + Vector((0, 2.5, 0)), "#123940", width=30, depth=15, height=12, radius=2.5)
    lights(o, o + Vector((0, 0, 0.1)), 260, 80, 450, 1.0, rim_col=(0.7, 0.9, 1))
    R, W, rb = 0.33, 0.22, 0.2
    out, out_m, inner, molded, green = mold_profiles(R, W, rb)
    metal = mat("mold_metal", "#aeb7c4", rough=0.3, metal=1.0, emit="#ff4d00", emit_strength=0.0)
    cutm = mat("mold_cut", "#6f7b8e", rough=0.6, emit="#ff4d00", emit_strength=0.0)
    rubber = RUBBER()
    rcut = mat("rubber_cut", "#3b3e49", rough=0.7)
    Rm, Hm = R + 0.11, W / 2 + 0.07
    lower = [p for p in out_m if p[1] <= 1e-9]
    bot = lower + [(Rm, 0.0), (Rm, -Hm), (rb - 0.03, -Hm), (rb - 0.03, lower[0][1])]
    top = [(r, -h) for r, h in bot][::-1]
    mb = revolve("mold_bottom", bot, "Z", math.pi, 64, [metal, cutm], 1)
    mt = revolve("mold_top", top, "Z", math.pi, 64, [metal, cutm], 1)
    for m_ in (mb, mt):
        m_.location = o
    tire = revolve("mold_tire", green, "Z", math.pi, 64, [rubber, rcut], 1)
    tsk = shape_from(tire, lambda: revolve("tmp", molded, "Z", math.pi, 64, [rubber, rcut], 1))
    rp = 0.055
    post = revolve("mold_post", [(0, -0.2), (rp, -0.2), (rp, 0.2), (0, 0.2)], "Z", math.pi, 32,
                   [mat("post_metal", "#7d8796", rough=0.35, metal=1.0), cutm], 1)
    post.location = o
    # bladder membrane
    hb0 = 0.045
    path = [(rp, -hb0), (rb - 0.012, -hb0)] + offset_in(out, 0.035)[3:-3] + [(rb - 0.012, hb0), (rp, hb0)]
    path = resample(path + [(rp, 0.0)], 70)[:]
    # make it an open path from (rp,-hb0) .. (rp,hb0): drop the closing point region
    path = [p for p in path if not (abs(p[0] - rp) < 1e-6 and abs(p[1]) < hb0 - 1e-6)]
    memb = lambda pts: pts + offset_in(pts, 0.012)[::-1]
    infl = memb(path)
    defl = [(rp + (r - rp) * 0.3, h * 0.6) for r, h in infl]
    blue = mat("bladder", "#2f6bff", rough=0.35, spec=0.6, coat=0.4)
    bcut = mat("bladder_cut", "#8fb0ff", rough=0.6)
    bl = revolve("bladder", defl, "Z", math.pi, 64, [blue, bcut], 1)
    bsk = shape_from(bl, lambda: revolve("tmp", infl, "Z", math.pi, 64, [blue, bcut], 1))
    for ob in (tire, bl):
        ob.location = o

    f0, f1 = T.f("goes", off=-1), T.f("But there's", off=-1)
    fg, fm = T.f("giant"), T.f("mold", 0)
    key(tire, "location", f0, tuple(o + Vector((0, 0, 0.75))), "out")
    key(tire, "location", fg + 4, tuple(o))
    key(mt, "location", f0, tuple(o + Vector((0, 0, 0.62))), "const")
    key(mt, "location", fm - 6, tuple(o + Vector((0, 0, 0.62))), "expoin")
    key(mt, "location", fm, tuple(o))
    sfx(fm - 6, "hydraulic_door", 0.4, ss=0.1)
    sfx(fm, "factory_echo", 0.25)
    fb, fi, fbl, fw = T.f("balloon"), T.f("inside"), T.f("blasts"), T.f("walls")
    key(bsk, "value", fb - 2, 0.0, "elastic")
    key(bsk, "value", fi, 0.3, "bez")
    key(bsk, "value", fbl, 0.3, "expo")
    key(bsk, "value", fw, 1.0)
    key(tsk, "value", fbl + 2, 0.0, "expo")
    key(tsk, "value", fw + 2, 1.0)
    sfx(fb - 2, "balloon_inflate", 0.45, dur=round((fw - fb + 6) / 30, 2), ss=0.22)
    # labels
    lm = label("lbl_mold", "MOLD", 0.045, "#ffffff", plate="#1f2937", extrude=0.003)
    lm.location = o + Vector((-0.24, -0.12, 0.2))
    pop_in(lm, fm + 2, 1.0, 7)
    pop_out(lm, fb - 4, 5)
    lb = label("lbl_balloon", "BALLOON", 0.04, "#ffffff", plate="#2f6bff", extrude=0.003)
    lb.location = o + Vector((0.0, -0.05, 0.2))
    pop_in(lb, fb, 1.0, 7)
    pop_out(lb, fw, 5)
    # steam puffs inside the bladder (visible through the cut)
    fs = T.f("steam")
    pm = white_puff_mat()
    rnd = random.Random(9)
    for i in range(14):
        a = rnd.uniform(0.25, math.pi - 0.25)
        r0, r1 = rp + 0.02, rnd.uniform(0.11, 0.22)
        h0, h1 = rnd.uniform(-0.015, 0.015), rnd.uniform(-0.03, 0.03)
        p = puff(f"steam{i}", (0, 0, 0), 0.03, pm)
        fi_ = fs - 10 + i * 2
        show_between(p, fi_)
        a2 = a + rnd.uniform(-0.5, 0.5)
        key(p, "location", fi_, tuple(o + Vector((r0 * math.cos(a), r0 * math.sin(a), h0))), "out")
        key(p, "location", fi_ + 14, tuple(o + Vector((r1 * math.cos(a2), r1 * math.sin(a2), h1))), "lin")
        key(p, "location", f1 + 2, tuple(o + Vector((r1 * math.cos(a2 + 0.4), r1 * math.sin(a2 + 0.4), h1 * 0.5))))
        pop_in(p, fi_, 1.0, 6)
    sfx(fs - 10, "gas_release", 0.55, ss=0.2)
    sfx(fs - 4, "spray_air", 0.25)
    fh = T.f("hot")
    for mm in (metal, cutm):
        es = bsdf(mm).inputs["Emission Strength"]
        key(es, "default_value", fh - 4, 0.0, "out")
        key(es, "default_value", fh + 10, 0.8 if mm is metal else 1.6, "in")
        key(es, "default_value", f1 + 2, 0.0)
    lh = label("lbl_hot", "~170\u00b0C", 0.05, "#ffffff", plate="#ff5a1f", extrude=0.003)
    lh.location = o + Vector((0.26, -0.2, 0.28))
    lh.rotation_euler.y = math.radians(-5)
    pop_in(lh, fh, 1.0, 7)
    sfx(fh, "pop_long", 0.2)

    cam = camera("cam_mold", 30)
    aim(cam, f0, o + Vector((0, -1.3, 0.85)), o + Vector((0, 0.08, 0.1)), 30, "inout")
    aim(cam, fm, o + Vector((0, -1.2, 0.74)), o + Vector((0, 0.08, 0.04)), 30, "inout")
    aim(cam, fbl, o + Vector((0.05, -1.1, 0.62)), o + Vector((0.05, 0.06, 0.02)), 32, "inout")
    aim(cam, fw + 4, o + Vector((0.28, -0.95, 0.42)), o + Vector((0.3, 0.0, 0.0)), 36, "inout")
    aim(cam, T.f("steam") - 6, o + Vector((0.2, -0.95, 0.5)), o + Vector((0.22, 0.04, 0.02)), 34, "inout")
    aim(cam, f1, o + Vector((0.1, -1.1, 0.62)), o + Vector((0.08, 0.06, 0.02)), 32)
    shake(cam, fm, 0.015, 10, 3)
    return [(f0, cam)]


# ------------------------------------------------------------------ trapped air close-up
RIDGES = (-0.44, -0.15, 0.15, 0.44)
CAVS = ((-0.39, -0.20), (-0.10, 0.10), (0.20, 0.39))


def section_block(name, x0, x1, z0, z1, depth, ridges=(), ridge_hw=0.05, ridge_h=0.12, mats=()):
    """metal block (front face at y=0) with ridges hanging below z0."""
    pts = [(x0, z1), (x0, z0)]
    for xr in sorted(ridges):
        pts += [(xr - ridge_hw, z0), (xr - ridge_hw, z0 - ridge_h), (xr + ridge_hw, z0 - ridge_h), (xr + ridge_hw, z0)]
    pts += [(x1, z0), (x1, z1)]
    pts = [(max(x0, min(x1, x)), z) for x, z in pts]
    ob = extrude_poly(name, pts[::-1], depth, None)
    for m in mats:
        ob.data.materials.append(m)
    front_index(ob, 1)
    ob.location.y = depth / 2
    return ob


def rubber_top(x, conform):
    if not conform:
        return -0.30
    for xr in RIDGES:
        if abs(x - xr) <= 0.05:
            return -0.12
    for a, b in CAVS:
        if a <= x <= b:
            u = (x - (a + b) / 2) / ((b - a) / 2)
            return -0.062 + 0.03 * abs(u) ** 6
    return -0.12


def rubber_slab(name, conform, x0=-0.5, x1=0.5, n=200, depth=0.5, mats=()):
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    pts = [(x0, -0.75), (x1, -0.75)] + [(x, rubber_top(x, conform)) for x in reversed(xs)]
    ob = extrude_poly(name, pts, depth, None)
    for m in mats:
        ob.data.materials.append(m)
    front_index(ob, 1)
    ob.location.y = depth / 2
    return ob


def air_mat():
    return mat("air", "#5fe1ff", rough=0.15, emit="#5fe1ff", emit_strength=0.8, alpha=0.9)


def set_air(T, o):
    use(coll("air"))
    cyc("air_bg", o + Vector((0, 2.0, -1.2)), NAVY, width=20, depth=10, height=10, radius=2)
    lights(o, o + Vector((0, 0, -0.05)), 220, 70, 380, 0.9, rim_col=(0.6, 0.85, 1))
    metal = mat("mold_metal_air", "#aeb7c4", rough=0.3, metal=1.0)
    cutm = mat("mold_cut_air", "#6f7b8e", rough=0.6)
    rubber, rcut = RUBBER(), mat("rubber_cut", "#3b3e49", rough=0.7)
    blk = section_block("air_block", -0.5, 0.5, 0.0, 0.32, 0.5, RIDGES, mats=[metal, cutm])
    blk.location += o
    rb_ = rubber_slab("air_rubber", False, mats=[rubber, rcut])
    sk = shape_from(rb_, lambda: rubber_slab("tmp", True, mats=[rubber, rcut]))
    rb_.location += o
    f0, f1 = T.f("But there's", off=-1), T.f("which means", off=-1)
    ftr = T.f("trapped", 0)
    key(sk, "value", f0, 0.0, "inout")
    key(sk, "value", ftr, 1.0)
    am = air_mat()
    rnd = random.Random(21)
    parts = []
    for i in range(54):
        p = sphere(f"airp{i}", 0.0075, (0, 0, 0), am, seg=10, rings=6)
        x = rnd.uniform(-0.48, 0.48)
        st = o + Vector((x, rnd.uniform(0.01, 0.05), rnd.uniform(-0.27, -0.02)))
        ci = min(range(3), key=lambda k: abs((CAVS[k][0] + CAVS[k][1]) / 2 - x))
        a, b = CAVS[ci]
        cx = (a + b) / 2
        en = o + Vector((cx + rnd.uniform(-0.07, 0.07), rnd.uniform(0.01, 0.05), rnd.uniform(-0.045, -0.012)))
        key(p, "location", f0, tuple(st), "inout")
        key(p, "location", ftr - 2, tuple(en))
        wiggle(p, "location", ftr, ftr + 26, 0.004, seed=i, base=en)
        parts.append((p, ci))
    sfx(T.f("Air"), "spray_air", 0.2)
    # trapped: pockets pulse with a red ring
    rings = []
    for k, (a, b) in enumerate(CAVS):
        rg = torus(f"air_ring{k}", 0.1, 0.006, (0, 0, 0), emat("warn_red", "#ff3b3b", 2.0), seg=48, ring=8)
        rg.rotation_euler.x = math.pi / 2
        rg.location = o + Vector(((a + b) / 2, -0.01, -0.03))
        rg.scale = (1.0, 0.42, 1.0)
        rg.scale = (1, 1, 1)
        rg.scale = (0.95, 0.4, 1)
        pop_in(rg, ftr + k * 2, (0.95, 0.4, 1), 7)
        rings.append(rg)
    sfx(ftr, "rubber_squeak", 0.3, dur=0.35)
    # bubbles: air dives into the rubber
    fbub = T.f("bubbles")
    for i, (p, ci) in enumerate(parts):
        if i % 3:
            continue
        a, b = CAVS[ci]
        dst = o + Vector((rnd.uniform(a + 0.02, b - 0.02), -0.002, rnd.uniform(-0.42, -0.14)))
        fi_ = fbub - 4 + (i % 9)
        key(p, "location", fi_, tuple(p.location), "out")
        key(p, "location", fi_ + 9, tuple(dst))
        key(p, "scale", fi_, (1, 1, 1), "back")
        key(p, "scale", fi_ + 9, (2.6, 2.6, 2.6))
    for rg in rings:
        pop_out(rg, fbub - 4, 5)
    sfx(fbub, "bubbles_cartoon", 0.25, dur=1.2)
    cam = camera("cam_air", 46)
    aim(cam, f0, o + Vector((0.22, -1.95, 0.02)), o + Vector((0, 0, -0.1)), 46, "inout")
    aim(cam, ftr, o + Vector((0.12, -1.6, 0.0)), o + Vector((0, 0, -0.08)), 46, "inout")
    aim(cam, f1, o + Vector((0.08, -1.45, -0.05)), o + Vector((0, 0, -0.15)), 46)
    return [(f0, cam)]


# ------------------------------------------------------------------ ruined tire
def set_ruined(T, o):
    use(coll("ruined"))
    cyc("ruined_bg", o + Vector((0, 2.5, 0)), "#ff6b6b", width=30, depth=15, height=12, radius=2.5)
    lights(o, o + Vector((0, 0, 0.33)), 700, 200, 650, 0.9)
    tr = make_tire("ruintire", seed=13, hairs=False, rim=True)
    tr["root"].location = o + Vector((0, 0, tr["R"] + 0.016))
    tr["root"].rotation_euler.z = math.radians(30)
    f0, f1 = T.f("which means", off=-1), T.f("So the mold", off=-1)
    fr_ = T.f("ruined")
    rnd = random.Random(2)
    rubber = RUBBER()
    for i in range(9):
        th = rnd.uniform(-2.4, 0.6)
        side = rnd.choice((-1, 0, 1))
        R = tr["R"] + 0.012
        if side:
            pos = (side * tr["W"] * 0.48, (R - 0.07) * math.sin(th), (R - 0.07) * math.cos(th))
        else:
            pos = (rnd.uniform(-0.08, 0.08), R * math.sin(th), R * math.cos(th))
        b = sphere(f"blister{i}", rnd.uniform(0.028, 0.05), pos, rubber, seg=24, rings=12)
        b.parent = tr["body"]
        b.scale = (1, 1, 1)
        pop_in(b, fr_ - 2 + i * 2, 1.0, 9, "elastic")
    sfx(fr_, "bubble_soap", 0.3)
    st = label("lbl_reject", "REJECTED", 0.09, "#ffffff", plate="#d91e1e", extrude=0.006)
    st.location = o + Vector((0, -0.45, 0.55))
    st.rotation_euler.y = math.radians(-12)
    ft = T.f("tire", 4) if False else T.f("ruined tire", off=4)
    key(st, "scale", 0, (0, 0, 0), "const")
    key(st, "scale", ft, (2.4, 2.4, 2.4), "expoin")
    key(st, "scale", ft + 4, (1, 1, 1))
    sfx(ft + 4, "punch_body", 0.45)
    sfx(ft + 6, "wrong_gameshow", 0.2)
    cam = camera("cam_ruined", 34)
    aim(cam, f0, o + Vector((0.1, -1.75, 0.5)), o + Vector((0, 0, 0.36)), 34, "inout")
    aim(cam, f1, o + Vector((0.05, -1.5, 0.48)), o + Vector((0, 0, 0.38)), 34)
    shake(cam, ft + 4, 0.012, 8, 5)
    return [(f0, cam)]


# ------------------------------------------------------------------ mold surface with tiny holes
def set_holes(T, o):
    use(coll("holes"))
    cyc("holes_bg", o + Vector((0, 4, -0.2)), NAVY, width=30, depth=15, height=12, radius=2.5)
    metal = mat("mold_surface", "#b9c2cf", rough=0.32, metal=1.0)
    dark = mat("vent_hole", "#030405", rough=0.9)
    box("holes_plate", (3, 3, 0.1), o + Vector((0, 0.8, -0.05)), metal)
    rnd = random.Random(8)
    ribs = [-0.36, -0.18, 0.0, 0.18, 0.36]
    for i, y in enumerate(ribs):
        box(f"rib{i}", (3, 0.06, 0.03), o + Vector((0, y + 0.8 - 0.8, 0.015)), metal, bevel=0.006)
    holes = []
    for gx in range(-9, 10):
        for gy in range(-5, 12):
            x = gx * 0.09 + rnd.uniform(-0.012, 0.012)
            y = gy * 0.09 + 0.045 + rnd.uniform(-0.012, 0.012)
            onrib = any(abs(y - r) < 0.03 for r in ribs)
            z = 0.0305 if onrib else 0.0005
            h = cylinder(f"hole{gx}_{gy}", 0.0065, 0.001, o + Vector((x, y, z)), dark, seg=16)
            holes.append(h)
    area("holes_key", o + Vector((-2.2, 0.6, 0.9)), o + Vector((0, 0.3, 0)), 240, 2.0, (1, 0.92, 0.8))
    area("holes_fill", o + Vector((1.5, -2.0, 1.4)), o + Vector((0, 0.2, 0)), 70, 3.0, (0.8, 0.9, 1))
    area("holes_rim", o + Vector((0.5, 3.0, 0.8)), o + Vector((0, 0.3, 0)), 260, 2.0, (0.6, 0.8, 1))
    f0, f1 = T.f("So the mold", off=-1), T.f("and the air", off=-1)
    fh = T.f("tiny holes")
    ringm = emat("pulse_cyan", "#5fe1ff", 2.5)
    near = sorted(holes, key=lambda h: (h.location - (o + Vector((0, 0.15, 0)))).length)[:24]
    for i, h in enumerate(near):
        rg = torus(f"pulse{i}", 0.014, 0.0018, h.location + Vector((0, 0, 0.002)), ringm, seg=32, ring=6)
        d = (h.location - (o + Vector((0, 0.15, 0)))).length
        fi_ = fh + int(d * 30)
        pop_in(rg, fi_, 1.0, 6)
        key(rg, "scale", fi_ + 12, (1.6, 1.6, 1.6), "in")
        key(rg, "scale", fi_ + 18, (0, 0, 0))
    sfx(fh, "pop_bubble", 0.3)
    sfx(fh + 6, "pop_bubble", 0.2)
    cam = camera("cam_holes", 32)
    aim(cam, f0, o + Vector((-0.42, -0.62, 0.42)), o + Vector((0.0, 0.25, 0.0)), 32, "inout")
    aim(cam, fh, o + Vector((-0.18, -0.38, 0.3)), o + Vector((0.0, 0.18, 0.0)), 34, "inout")
    aim(cam, f1, o + Vector((-0.1, -0.3, 0.24)), o + Vector((0.0, 0.16, 0.0)), 36)
    return [(f0, cam)]


# ------------------------------------------------------------------ vent channels (and slits for premium molds)
def set_vents(T, o, slit=False):
    nm = "slit" if slit else "vents"
    use(coll(nm))
    cyc(f"{nm}_bg", o + Vector((0, 2.0, -1.2)), NAVY, width=20, depth=10, height=10, radius=2)
    lights(o, o + Vector((0, 0, 0.05)), 220, 70, 380, 0.9, rim_col=(0.6, 0.85, 1))
    metal = mat("mold_metal_v", "#aeb7c4", rough=0.3, metal=1.0)
    cutm = mat("mold_cut_v", "#6f7b8e", rough=0.6, emit="#ff4d00", emit_strength=0.0)
    chan = mat("channel_dark", "#4a515d", rough=0.4, metal=1.0)
    hot = mat(f"rubber_hot_{nm}", "#141519", rough=0.6, spec=0.3, emit="#ff6a1a", emit_strength=0.0)
    rcut = mat(f"rubber_cut_{nm}", "#3b3e49", rough=0.7, emit="#ff6a1a", emit_strength=0.0)
    depth = 0.5
    blk = box(f"{nm}_block", (0.9, depth, 0.32), o + Vector((0, depth / 2, 0.16)), metal)
    blk.data.materials.append(cutm)
    front_index(blk, 1)
    cutters = coll(f"{nm}_cutters", coll(nm))
    xs = (-0.26, 0.0, 0.26)
    use(cutters)
    for i, x in enumerate(xs):
        if slit:
            c = box(f"{nm}_cut{i}", (0.008, 0.06, 0.6), o + Vector((x, 0, 0.16)), mat("slit_dark", "#15181d", rough=0.6))
        else:
            c = cylinder(f"{nm}_cut{i}", 0.022, 0.6, o + Vector((x, 0, 0.16)), chan, seg=32)
        c.parent = blk
        c.matrix_parent_inverse = blk.matrix_world.inverted() if False else Matrix.Translation(-blk.location)
        c.hide_render = True
        c.display_type = "WIRE"
    use(coll(nm))
    bo = blk.modifiers.new("vents", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.operand_type = "COLLECTION"
    bo.collection = cutters
    bo.solver = "EXACT"
    bo.use_self = False
    rub = box(f"{nm}_rubber", (0.9, depth, 0.5), o + Vector((0, depth / 2, -0.25)), hot)
    rub.data.materials.append(rcut)
    front_index(rub, 1)
    if slit:
        f0, f1 = T.f("Their molds", off=-1), T.f("So should", off=-1)
        f_air, f_air_end = T.f("use"), T.f("thin")
        f_rise, f_contact = T.f("rubber", 2), T.f("can't")
    else:
        f0, f1 = T.f("and the air", off=-1), T.f("The official", off=-1)
        f_air, f_air_end = T.f("escapes"), T.f("them", 1) + 4
        f_rise, f_contact = T.f("But the rubber"), T.f("soft")
    key(rub, "location", f0, tuple(o + Vector((0, depth / 2, -0.25 - 0.13))), "const")
    key(rub, "location", f_rise, tuple(o + Vector((0, depth / 2, -0.25 - 0.13))), "out")
    key(rub, "location", f_contact, tuple(o + Vector((0, depth / 2, -0.25))))
    # air particles escaping up the channels
    am = air_mat()
    rnd = random.Random(31 if slit else 30)
    for i in range(40):
        p = sphere(f"{nm}_air{i}", 0.0042 if slit else 0.0075, (0, 0, 0), am, seg=10, rings=6)
        x = rnd.uniform(-0.42, 0.42)
        k = min(range(3), key=lambda j: abs(xs[j] - x))
        st = o + Vector((x, rnd.uniform(0.008, 0.05), rnd.uniform(-0.115, -0.015)))
        ent = o + Vector((xs[k] + rnd.uniform(-0.004, 0.004), 0.006, 0.0))
        top = o + Vector((xs[k], 0.006, 0.36))
        ts = f_air - 4 + int((i / 40) * (f_air_end - f_air + 10)) + rnd.randint(-2, 2)
        wiggle(p, "location", f0, ts - 1, 0.003, seed=i, base=st)
        key(p, "location", ts, tuple(st), "in")
        key(p, "location", ts + 6, tuple(ent), "lin")
        key(p, "location", ts + 14, tuple(top), "out")
        key(p, "location", ts + 20, tuple(top + Vector((rnd.uniform(-0.06, 0.06), -0.02, 0.1))))
        key(p, "scale", ts + 14, (1, 1, 1), "in")
        key(p, "scale", ts + 20, (0, 0, 0))
    sfx(f_air, "spray_air", 0.3)
    shots = []
    cam = camera(f"cam_{nm}", 40)
    if slit:
        aim(cam, f0, o + Vector((-0.22, -1.45, 0.2)), o + Vector((0, 0, 0.04)), 40, "inout")
        ft = T.f("so thin")
        aim(cam, ft, o + Vector((-0.05, -0.55, 0.06)), o + Vector((0, 0, 0.03)), 48, "inout")
        aim(cam, f_contact + 6, o + Vector((-0.08, -0.62, 0.04)), o + Vector((0, 0, 0.0)), 48, "inout")
        aim(cam, f1, o + Vector((-0.1, -0.7, 0.05)), o + Vector((0, 0, 0.0)), 48)
        chk = badge("b_slitcheck", "check", 0.035)
        chk.location = o + Vector((0.075, -0.06, -0.06))
        face_cam(chk, o + Vector((-0.08, -0.62, 0.04)))
        pop_in(chk, T.f("can't get in"), 1.0, 8)
        sfx(T.f("can't get in"), "correct_tone", 0.3)
        sfx(f_contact, "pop_hard", 0.2)
        lab = label("lbl_slit", "SLIT", 0.03, "#ffffff", plate="#2f6bff", extrude=0.002)
        lab.location = o + Vector((0.065, -0.05, 0.13))
        face_cam(lab, o + Vector((-0.05, -0.55, 0.06)))
        pop_in(lab, T.f("slits"), 1.0, 7)
        sfx(T.f("slits"), "pop_bubble", 0.25)
        shots.append((f0, cam))
        return shots
    # worms: rubber follows the air up the holes
    ff = T.f("follows")
    worms = []
    for i, x in enumerate(xs):
        rw = 0.0185
        def capsule(L):
            pr = [(0, 0), (rw, 0), (rw, L)]
            for k in range(1, 9):
                a = math.radians(90 * k / 8)
                pr.append((rw * math.cos(a), L + rw * math.sin(a)))
            pr.append((0, L + rw))
            return pr
        w = revolve(f"worm{i}", capsule(0.002), "Z", math.pi, 32, [hot, rcut], 1)
        sk = shape_from(w, lambda: revolve("tmp", capsule(0.15 + 0.03 * (i == 1)), "Z", math.pi, 32, [hot, rcut], 1))
        w.location = o + Vector((x, 0, -0.001))
        fi_ = ff + i * 4
        key(sk, "value", 0, 0.0, "const")
        key(sk, "value", fi_, 0.0, "out")
        key(sk, "value", fi_ + 26, 1.0)
        worms.append(w)
    sfx(ff, "squish_gel", 0.5, dur=1.1, ss=0.12)
    # cook: glow on, then set
    fc, fs, fth = T.f("cooks"), T.f("solid"), T.f("there")
    for mm, peak in ((hot, 2.2), (rcut, 1.6), (cutm, 0.35)):
        es = bsdf(mm).inputs["Emission Strength"]
        key(es, "default_value", fc - 3, 0.0, "out")
        key(es, "default_value", fc + 6, peak, "bez")
        key(es, "default_value", fs + 2, peak, "in")
        key(es, "default_value", fth + 8, 0.0)
    sfx(fc, "frying", 0.35, dur=1.6, ss=1.0)
    pm = white_puff_mat()
    for i in range(6):
        p = puff(f"cookpuff{i}", (0, 0, 0), 0.02, pm)
        x = xs[i % 3]
        fi_ = fc + 2 + i * 3
        show_between(p, fi_, fth + 12)
        key(p, "location", fi_, tuple(o + Vector((x, 0.02, 0.33))), "out")
        key(p, "location", fi_ + 22, tuple(o + Vector((x + random.Random(i).uniform(-0.05, 0.05), 0.02, 0.5))))
        pop_in(p, fi_, 1.0, 6)
        key(p, "scale", fi_ + 16, (1, 1, 1), "in")
        key(p, "scale", fi_ + 22, (0, 0, 0))
    # reveal: mould lifts away, the worms are hairs
    fa = T.f("And that's")
    key(blk, "location", fa - 2, tuple(blk.location), "expo")
    key(blk, "location", fa + 14, tuple(blk.location + Vector((0, 0, 0.9))))
    sfx(fa - 2, "hydraulic_door", 0.3, ss=0.1)
    th = label("lbl_hair", "TIRE HAIR", 0.035, "#1d1533", plate="#ffd21f", extrude=0.003)
    th.location = o + Vector((0.0, -0.05, 0.28))
    pop_in(th, T.f("tire hair"), 1.0, 8)
    arrow = extrude_poly("hair_arrow", [(-0.012, 0.05), (0.012, 0.05), (0.012, 0.018), (0.026, 0.018), (0, -0.01), (-0.026, 0.018), (-0.012, 0.018)],
                         0.006, emat("arrow_yellow", "#ffd21f", 1.0))
    arrow.location = o + Vector((0.0, -0.05, 0.19))
    pop_in(arrow, T.f("tire hair") + 3, 1.0, 7)
    sfx(T.f("tire hair"), "pop_long", 0.3)
    aim(cam, f0, o + Vector((-0.26, -1.55, 0.24)), o + Vector((0, 0, 0.05)), 40, "inout")
    aim(cam, f_rise, o + Vector((-0.14, -1.15, 0.08)), o + Vector((0, 0, 0.02)), 42, "inout")
    aim(cam, ff, o + Vector((-0.06, -0.66, 0.08)), o + Vector((0, 0, 0.08)), 46, "inout")
    aim(cam, fc, o + Vector((-0.04, -0.6, 0.1)), o + Vector((0, 0, 0.09)), 46, "inout")
    aim(cam, fa, o + Vector((-0.04, -0.62, 0.1)), o + Vector((0, 0, 0.09)), 46, "out")
    aim(cam, fa + 18, o + Vector((-0.2, -1.05, 0.32)), o + Vector((0, 0, 0.1)), 42, "inout")
    aim(cam, f1, o + Vector((-0.17, -0.98, 0.3)), o + Vector((0, 0, 0.1)), 42)
    shots.append((f0, cam))
    return shots


def set_slit(T, o):
    return set_vents(T, o, slit=True)


# ------------------------------------------------------------------ official name card
def set_name(T, o):
    use(coll("name"))
    cyc("name_bg", o + Vector((0, 2.5, 0)), "#6d4dff", width=30, depth=15, height=12, radius=2.5)
    lights(o, o + Vector((0, 0, 0.6)), 430, 260, 560, 1.0, rim_col=(1, 0.85, 0.7))
    tr = make_tire("nametire", seed=17)
    tr["root"].location = o + Vector((0, 0.15, tr["R"] + 0.016))
    f0, f1 = T.f("The official", off=-1), T.f("Some premium", off=-1)
    key(tr["root"], "rotation_euler", f0, (0, 0, math.radians(20)), "lin")
    key(tr["root"], "rotation_euler", f1, (0, 0, math.radians(75)), "lin")
    yel = mat("name_yellow", "#ffd21f", rough=0.65, spec=0.2, emit="#ffd21f", emit_strength=0.22)
    edge = mat("name_edge", "#c98a00", rough=0.7, spec=0.2)
    words = []
    for i, (w, z) in enumerate((("VENT", 1.25), ("SPEWS", 1.0))):
        t = text(f"name_{w}", w, 0.25, [yel, edge], font=font(MONT), extrude=0.035, bevel=0.006)
        t.rotation_euler.x = math.pi / 2
        t.location = o + Vector((0, -0.25, z))
        words.append(t)
    fv, fs = T.f("vent"), T.f("spews")
    for t, f in ((words[0], fv), (words[1], fs)):
        key(t, "scale", 0, (0, 0, 0), "const")
        key(t, "scale", f, (3, 3, 3), "expoin")
        key(t, "scale", f + 4, (1, 1, 1))
        sfx(f + 4, "punch_soft", 0.4, ss=0.1)
    off = label("lbl_official", "OFFICIAL NAME:", 0.05, "#ffffff", plate="#1d1533", extrude=0.003)
    off.location = o + Vector((0, -0.28, 1.5))
    pop_in(off, T.f("official"), 1.0, 8)
    sfx(T.f("official"), "pop_bubble", 0.3)
    fy, fr_ = T.f("Yes"), T.f("Really")
    for t in words:
        wiggle(t, "rotation_euler", fr_, fr_ + 16, 0.07, seed=hash(t.name) & 0xff, index=1, base=0.0)
    sfx(fr_, "boing", 0.25)
    cam = camera("cam_name", 30)
    aim(cam, f0, o + Vector((0, -2.35, 0.95)), o + Vector((0, 0, 0.86)), 30, "lin")
    aim(cam, fy - 1, o + Vector((0, -2.2, 0.95)), o + Vector((0, 0, 0.87)), 30, "const")
    aim(cam, fy, o + Vector((0, -1.75, 1.05)), o + Vector((0, 0, 1.08)), 30, "lin")
    aim(cam, f1, o + Vector((0, -1.68, 1.05)), o + Vector((0, 0, 1.08)), 30)
    shake(cam, fv + 4, 0.01, 8, 7)
    shake(cam, fs + 4, 0.01, 8, 8)
    sfx(fy, "sweep_small", 0.25)
    return [(f0, cam)]


# ------------------------------------------------------------------ hairy vs bald
def set_bald(T, o):
    use(coll("bald"))
    cyc("bald_bg", o + Vector((0, 2.5, 0)), "#f3e6cc", width=30, depth=15, height=12, radius=2.5)
    lights(o, o + Vector((0, 0, 0.35)), 260, 80, 550, 1.0)
    hairy = make_tire("hairytire", seed=23, hair_len=(0.045, 0.07))
    premium = mat("rubber_premium", "#141519", rough=0.28, spec=0.6, coat=0.6)
    bald = make_tire("baldtire", seed=24, hairs=False, rubber=premium)
    for t, x, rz in ((hairy, -0.27, 25), (bald, 0.27, -25)):
        t["root"].location = o + Vector((x, 0, t["R"] + 0.016))
        t["root"].rotation_euler.z = math.radians(rz)
    f0, f1 = T.f("Some premium", off=-1), T.f("Their molds", off=-1)
    fp, fb = T.f("premium"), T.f("bald")
    gold = label("lbl_premium", "PREMIUM", 0.065, "#3a2a00", plate="#ffc531", extrude=0.003)
    gold.location = o + Vector((0.25, -0.3, 0.84))
    pop_in(gold, fp, 1.0, 8)
    sfx(fp, "pop_long", 0.3)
    sm = emat("sparkle", "#fff6c2", 3.0)
    for i in range(7):
        a = i / 7 * 2 * math.pi
        st = sphere(f"bald_spark{i}", 0.011, o + Vector((0.27 + 0.36 * math.cos(a), -0.3, 0.35 + 0.4 * math.sin(a))), sm, seg=8, rings=6)
        fi_ = fb + i * 2
        pop_in(st, fi_, 1.0, 5)
        pop_out(st, fi_ + 10, 5)
    sfx(fb, "fairy_sparkle", 0.35, ss=0.19)
    cam = camera("cam_bald", 34)
    aim(cam, f0, o + Vector((0, -1.95, 0.5)), o + Vector((0, 0, 0.42)), 34, "inout")
    aim(cam, f1, o + Vector((0.06, -1.75, 0.5)), o + Vector((0.04, 0, 0.42)), 34)
    return [(f0, cam)]


MORE = ["blob", "mold", "air", "ruined", "holes", "vents", "name", "bald", "slit"]
