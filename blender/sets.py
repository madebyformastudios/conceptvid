"""One function per set. Each builds its geometry at an origin, animates it against the voiceover,
and returns [(cut_frame, camera), ...] for the shots that use it."""
import bpy, math, random
from mathutils import Vector, Euler, Matrix
from lib import *
from props import *

SFX = []  # (frame, name, volume) cues, collected for the audio mix


def sfx(f, name, vol=0.5, dur=None, ss=0.0):
    """cue a sound at frame f. dur trims it (with a short fade), ss skips leading silence."""
    SFX.append((f, name, vol, dur, ss))


RUBBER = lambda: mat("rubber", "#141519", rough=0.5, spec=0.35, coat=0.08)


def world_of(obj):
    bpy.context.view_layer.update()
    return obj.matrix_world.copy()


# ------------------------------------------------------------------ road (grip claim + free haircut)
def set_road(T, o):
    use(coll("road"))
    cyc("road_bg", o + Vector((0, 3.5, -0.001)), "#6fc0f7", width=160, depth=40, height=30, radius=4)
    area("road_key", o + Vector((-1.5, -3.0, 3.2)), o + Vector((0.6, 0, 0.3)), 750, 5.5, (1, 0.95, 0.88))
    area("road_fill", o + Vector((3.5, -2.5, 1.2)), o + Vector((1.0, 0, 0.3)), 380, 6.0, (0.85, 0.92, 1))
    area("road_rim", o + Vector((1.5, 3.0, 2.0)), o + Vector((1.0, 0, 0.35)), 700, 2.5, (1, 1, 1))
    area("road_rim2", o + Vector((-1.5, 2.5, 1.5)), o + Vector((-0.5, 0, 0.35)), 400, 2.0, (1, 0.9, 0.8))
    asphalt = mat("asphalt", "#3b3f4a", rough=0.85, spec=0.2)
    paint = mat("road_paint", "#f5f5f0", rough=0.6)
    box("road", (60, 1.8, 0.04), o + Vector((10, 0, -0.02)), asphalt)
    for i in range(-20, 60):
        box(f"dash{i}", (0.55, 0.07, 0.004), o + Vector((i * 1.1, 0.62, 0.001)), paint)
    for s in (-1, 1):
        box(f"edge{s}", (60, 0.05, 0.004), o + Vector((10, s * 0.86, 0.001)), paint)

    tire = make_tire("roadtire", seed=3)
    R, hb = tire["R"], 0.016
    root, body = tire["root"], tire["body"]
    root.rotation_euler.z = -math.pi / 2  # local +Y (rolling direction) -> world +X
    z0 = R + hb

    # travel: piecewise linear (frame, x)
    fA0, fA1 = fr(T.t("help") - 0.5), fr(T.t("They're") + 0.3)
    fB0 = fr(T.t("Or just") - 0.35)
    fB1 = fr(T.end + 1.3)
    path = [(fA0, -1.7), (fA1, -0.05), (fA1 + 6, 0.0), (fB0, 0.0), (fB0 + 8, 0.08), (fB0 + 16, 0.32)]
    speed = 1.05 / FPS  # m per frame cruising
    path.append((fB1, 0.32 + speed * (fB1 - fB0 - 16)))
    for f, x in path:
        key(root, "location", f, tuple(o + Vector((x, 0, z0))), "lin")
        key(body, "rotation_euler", f, (-(x + 1.7) / R, 0, 0), "lin")

    def x_at(f):
        for (f0, x0), (f1, x1) in zip(path, path[1:]):
            if f0 <= f <= f1:
                return x0 + (x1 - x0) * (f - f0) / max(1, f1 - f0)
        return path[-1][1] if f > path[-1][0] else path[0][1]

    # haircut: hairs vanish when they reach the road during the second roll, and a clipping flies off
    rnd = random.Random(5)
    bits = []
    hm = hair_mesh()
    for h in tire["hairs"]:
        th = math.atan2(h.location.y, h.location.z)
        for f in range(fB0, fB1):
            ang = (th + (x_at(f) + 1.7) / R) % (2 * math.pi)
            if abs(ang - math.pi) < 0.38:
                bs = tuple(h["base_scale"])
                key(h, "scale", f - 1, bs, "in")
                key(h, "scale", f + 1, (bs[0], bs[1], 0.0))
                # clipping
                b = link(bpy.data.objects.new(h.name + "_clip", hm))
                b.scale = (bs[0], bs[1], bs[2] * 0.8)
                x = x_at(f)
                start = o + Vector((x, -h.location.x, 0.012))
                flight = rnd.randint(8, 14)
                end = start + Vector((rnd.uniform(-0.15, 0.25), rnd.choice((-1, 1)) * rnd.uniform(0.18, 0.4), -0.006))
                mid = (start + end) / 2 + Vector((0, 0, rnd.uniform(0.05, 0.14)))
                show_between(b, f)
                key(b, "location", f, tuple(start), "out")
                key(b, "location", f + flight // 2, tuple(mid), "in")
                key(b, "location", f + flight, tuple(end), "out")
                key(b, "rotation_euler", f, (rnd.uniform(0, 3), rnd.uniform(0, 3), 0), "out")
                key(b, "rotation_euler", f + flight, (math.pi / 2, rnd.uniform(0, 6), rnd.uniform(0, 6)))
                bits.append(b)
                break

    shots = []
    # S01: grip claim -> "They don't"
    cam = camera("cam_grip", 28)
    f0, f1 = T.f("help", off=-1), T.f("They're", off=-1)
    tx = lambda f: o + Vector((x_at(f), 0, 0.3))
    aim(cam, f0, o + Vector((0.55, -0.95, 0.24)), tx(f0), 32, "lin")
    aim(cam, f1, o + Vector((0.42, -0.8, 0.3)), tx(f1), 32)
    shots.append((f0, cam))
    chk, crs = badge("b_check", "check", 0.11), badge("b_cross", "cross", 0.11)
    for b in (chk, crs):
        b.location = o + Vector((-0.4, -0.12, 0.7))
        face_cam(b, o + Vector((0.5, -0.9, 0.3)))
        b.scale = (0, 0, 0)
    fg = T.f("grip")
    pop_in(chk, fg, 1.0, 8)
    sfx(fg, "correct_tone", 0.35)
    fd = T.f("They don't", off=0)
    pop_out(chk, fd, 4)
    pop_in(crs, fd + 3, 1.25, 7)
    key(crs, "scale", fd + 14, (1, 1, 1))
    wiggle(crs, "rotation_euler", fd + 4, fd + 16, 0.12, seed=2, index=1)
    sfx(fd, "scratch_record", 0.45)
    sfx(fd + 3, "wrong_gameshow", 0.35)

    # S10b: drive -> free haircut
    cam2 = camera("cam_haircut", 30)
    g0 = T.f("Or just", off=-1)
    g1 = T.f("free haircut", off=-4)
    for f in range(g0, g1 + 1, 6):
        x = x_at(f)
        aim(cam2, f, o + Vector((x + 0.78, -0.24, 0.05)), o + Vector((x + 0.2, 0, 0.06)), 36, "lin")
    x1 = x_at(g1)
    x2 = x_at(fB1)
    aim(cam2, g1 + 2, o + Vector((x1 + 0.8, -0.26, 0.06)), o + Vector((x1 + 0.2, 0, 0.07)), 36, "out")
    aim(cam2, g1 + 26, o + Vector((x_at(g1 + 26) + 0.9, -1.55, 0.62)), o + Vector((x_at(g1 + 26), 0, 0.33)), 32, "lin")
    aim(cam2, fB1, o + Vector((x2 + 0.9, -1.6, 0.68)), o + Vector((x2, 0, 0.33)), 32)
    shots.append((g0, cam2))
    sfx(T.f("road"), "razor_hum", 0.3, dur=2.2)
    # sparkle on the bald tire
    star_m = emat("sparkle", "#fff6c2", 3.0)
    for i in range(5):
        st = sphere(f"spark{i}", 0.012, (0, 0, 0), star_m, seg=8, rings=6)
        st.scale = (1, 1, 1)
        fs = T.f("haircut") + 6 + i * 4
        ang = i * 1.3
        st.location = Vector((x_at(fs) + 0.36 * math.cos(ang) * 0.6, -0.15, 0.33 + 0.33 * math.sin(ang))) + o
        pop_in(st, fs, 1.0, 5)
        pop_out(st, fs + 9, 5)
    sfx(T.f("haircut") + 6, "fairy_sparkle", 0.3, ss=0.19)
    return shots


# ------------------------------------------------------------------ evidence (crime scene close-up + scissors)
def set_evid(T, o):
    use(coll("evid"))
    cyc("evid_bg", o + Vector((0, 2.0, 0)), "#1f2836", width=12, depth=8, height=6, radius=1.5)
    tire = make_tire("evtire", seed=7, hair_len=(0.024, 0.036))
    R = tire["R"]
    root, body = tire["root"], tire["body"]
    root.location = o + Vector((0, 0, R + 0.016))
    root.rotation_euler.z = math.radians(-18)
    sp = bpy.data.lights.new("evid_spot", "SPOT")
    sp.energy = 13
    sp.spot_size = math.radians(48)
    sp.spot_blend = 0.6
    sp.shadow_soft_size = 0.6
    sp.color = (1, 0.97, 0.92)
    so = link(bpy.data.objects.new("evid_spot", sp))
    so.location = o + Vector((-0.35, -0.7, 2.2))
    so.rotation_euler = (Vector(o + Vector((0, 0, 0.5))) - so.location).to_track_quat("-Z", "Y").to_euler()
    area("evid_rim", o + Vector((0.25, 1.1, 0.74)), o + Vector((0, 0, 0.72)), 55, 0.8, (1.0, 0.85, 0.7))
    area("evid_rim2", o + Vector((-0.8, 0.9, 0.8)), o + Vector((0, 0, 0.7)), 90, 0.6, (0.55, 0.75, 1.0))
    area("evid_fill", o + Vector((1.6, -1.6, 0.8)), o + Vector((0, 0, 0.35)), 25, 2.0, (0.8, 0.88, 1))

    top = [h for h in tire["hairs"] if abs(math.atan2(h.location.y, h.location.z)) < 0.30 and abs(h.location.x) < 0.1]
    Z = R + 0.016  # tire centre height; tread top ~ 2 * Z
    top.sort(key=lambda h: math.atan2(h.location.y, h.location.z))
    shots = []

    # S00 placeholder hook (replaced by the user's photo if it exists)
    camh = camera("cam_hook", 70)
    aim(camh, 1, o + Vector((-0.05, -0.42, 0.74)), o + Vector((0.0, 0.02, 0.69)), 60, "lin")
    aim(camh, T.f("help"), o + Vector((-0.04, -0.33, 0.735)), o + Vector((0.0, 0.03, 0.69)), 60)
    shots.append((1, camh))

    # S02: evidence
    cam = camera("cam_evid", 42)
    f0, f1 = T.f("They're", off=-1), T.f("Every", off=-1)
    aim(cam, f0, o + Vector((-0.16, -0.5, 0.86)), o + Vector((0.0, 0.0, 0.66)), 40, "inout")
    aim(cam, f1, o + Vector((-0.12, -0.4, 0.82)), o + Vector((0.0, 0.0, 0.67)), 40)
    shots.append((f0, cam))
    fe = T.f("evidence")
    flash(cam, fe, dur=5)
    sfx(fe, "shutter", 0.5)
    tents = []
    picks = [top[0], top[len(top) // 2], top[-1]]
    for i, h in enumerate(picks):
        tn = tent(f"tent{i}", i + 1, 0.032)
        tn.parent = body
        th = math.atan2(h.location.y, h.location.z)
        r = R + 0.016
        tn.location = (h.location.x + (0.028 if i % 2 == 0 else -0.028), r * math.sin(th - 0.05), r * math.cos(th - 0.05))
        tn.rotation_euler = (-th + 0.05, 0, math.radians(15) * (1 if i % 2 else -1))
        pop_in(tn, fe + 2 + i * 4, 1.0, 7)
        sfx(fe + 2 + i * 4, "pop_bubble", 0.25)
        pop_out(tn, T.f("Every") + 20, 4)
        tents.append(tn)

    sc = scissors("evscissors", 0.75)
    scr = sc["root"]
    fs = T.f("should")
    hover = o + Vector((0.04, -0.12, 0.79))
    away = o + Vector((0.8, -0.3, 1.05))
    scr.rotation_euler = (math.radians(70), math.radians(-25), math.radians(200))
    key(scr, "location", fs - 10, tuple(away), "expo")
    key(scr, "location", fs + 2, tuple(hover), "inout")
    key(scr, "location", f1 + 2, tuple(hover + Vector((0, 0, 0.02))))
    set_open(sc, fs - 10, 30)
    snip(sc, T.f("cut", 0), 30, n=2, period=6)
    set_open(sc, T.f("cut", 0) + 12, 30)
    sfx(fs - 8, "sweep_small", 0.25)
    sfx(T.f("cut", 0), "scissors", 0.35, dur=0.7)
    q = badge("b_q", "q", 0.014)
    q.location = o + Vector((-0.06, -0.08, 0.79))
    face_cam(q, o + Vector((-0.12, -0.4, 0.82)))
    pop_in(q, T.f("off"), 1.0, 7)
    pop_out(q, f1 + 2, 3)
    sfx(T.f("off"), "pop_long", 0.3)

    # S10a: should you cut them? You can. They do nothing.
    cam2 = camera("cam_cut", 40)
    g0, g1 = T.f("So should", off=-1), T.f("Or just", off=-1)
    aim(cam2, g0, o + Vector((-0.16, -0.5, 0.86)), o + Vector((0.02, 0, 0.66)), 40, "inout")
    fc = T.f("You can")
    aim(cam2, fc + 4, o + Vector((-0.14, -0.44, 0.82)), o + Vector((0.02, 0, 0.66)), 40, "inout")
    fn = T.f("They do nothing", off=-6)
    shots.append((g0, cam2))
    cam3 = camera("cam_nothing", 45)
    aim(cam3, fn, o + Vector((-0.14, -0.62, 0.2)), o + Vector((0.03, -0.24, 0.02)), 45, "inout")
    aim(cam3, g1, o + Vector((-0.11, -0.55, 0.17)), o + Vector((0.03, -0.24, 0.02)), 45)
    shots.append((fn, cam3))
    key(scr, "location", g0 - 1, tuple(away), "expo")
    key(scr, "location", g0 + 10, tuple(o + Vector((0.08, -0.06, 0.76))), "inout")
    set_open(sc, g0 - 1, 34)
    snip(sc, fc, 34, n=2, period=7)
    key(scr, "location", fc + 14, tuple(o + Vector((0.08, -0.06, 0.76))), "expo")
    key(scr, "location", fc + 26, tuple(away))
    sfx(fc, "scissors", 0.4, dur=1.0)
    # cut hairs fall to the floor
    rnd = random.Random(11)
    hm = hair_mesh()
    for i, h in enumerate(top[:7]):
        mw = world_of(h)
        bs = tuple(h["base_scale"])
        fcut = fc + 2 + (i % 2) * 6
        key(h, "scale", fcut - 1, bs, "const")
        key(h, "scale", fcut, (0, 0, 0), "const")
        d = link(bpy.data.objects.new(h.name + "_fall", hm))
        d.scale = bs
        loc, rot = mw.translation, mw.to_euler()
        land = o + Vector((rnd.uniform(-0.05, 0.1), rnd.uniform(-0.3, -0.18), 0.002))
        show_between(d, fcut)
        key(d, "location", fcut, tuple(loc), "in")
        key(d, "location", fcut + 14 + i, tuple(land), "bounce")
        key(d, "rotation_euler", fcut, tuple(rot), "in")
        key(d, "rotation_euler", fcut + 14 + i, (math.pi / 2, 0, rnd.uniform(0, 6)))
    zero = label("lbl_zero", "+0% GRIP", 0.022, "#ffffff", plate="#64748b", extrude=0.003)
    zero.location = o + Vector((0.03, -0.27, 0.075))
    face_cam(zero, o + Vector((-0.14, -0.6, 0.2)))
    pop_in(zero, T.f("nothing"), 1.0, 8)
    sfx(T.f("nothing"), "fail_low", 0.3)
    return shots
