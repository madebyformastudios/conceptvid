"""Shared helpers for the tire-hair Short: timing, materials, keyframes, cameras, lights and modelling."""
import bpy, bmesh, math, json, os, re, random, difflib
from mathutils import Vector, Matrix, Euler

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def P(*parts):
    return os.path.join(ROOT, *parts)


def fr(t):
    """seconds on the voiceover timeline -> Blender frame (frame 1 = t 0)."""
    return 1 + int(round(t * FPS))


# ---------------------------------------------------------------- timing
def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("\u2019", "'"))


class Timing:
    """Script tokens with whisper timestamps. Phrases are looked up in the script text."""

    def __init__(self, words_json, script_txt):
        ws = json.load(open(words_json))
        toks = open(script_txt).read().split()
        a, b = [norm(t) for t in toks], [norm(w["w"]) for w in ws]
        m = {}
        for i, j, n in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks():
            for k in range(n):
                m[i + k] = j + k
        missing = [toks[i] for i in range(len(toks)) if i not in m]
        assert not missing, f"script words without timing: {missing}"
        self.tokens = [{"text": t, "n": a[i], "s": ws[m[i]]["s"], "e": ws[m[i]]["e"]} for i, t in enumerate(toks)]
        self.end = self.tokens[-1]["e"]

    def idx(self, phrase, nth=0):
        p = [norm(x) for x in phrase.split()]
        n = [t["n"] for t in self.tokens]
        hits = [i for i in range(len(n) - len(p) + 1) if n[i:i + len(p)] == p]
        if len(hits) <= nth:
            raise KeyError(f"phrase not in script: {phrase!r} #{nth}")
        return hits[nth], hits[nth] + len(p) - 1

    def t(self, phrase, nth=0):
        return self.tokens[self.idx(phrase, nth)[0]]["s"]

    def te(self, phrase, nth=0):
        return self.tokens[self.idx(phrase, nth)[1]]["e"]

    def f(self, phrase, nth=0, off=-2):
        """frame a visual for this phrase should land on (2 frames early so it reads on the word)."""
        return fr(self.t(phrase, nth)) + off

    def fe(self, phrase, nth=0, off=0):
        return fr(self.te(phrase, nth)) + off


# ---------------------------------------------------------------- colour + materials
def hexc(h, a=1.0):
    h = h.lstrip("#")
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)


_mats = {}


def mat(name, color, rough=0.5, metal=0.0, spec=0.5, coat=0.0, emit=None, emit_strength=0.0, alpha=1.0,
        transmission=0.0, ior=1.45):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    p = m.node_tree.nodes.get("Principled BSDF")
    col = hexc(color) if isinstance(color, str) else color
    vals = {"Base Color": col, "Roughness": rough, "Metallic": metal, "Specular IOR Level": spec,
            "Coat Weight": coat, "Alpha": alpha, "Transmission Weight": transmission, "IOR": ior}
    if emit is not None:
        vals["Emission Color"] = hexc(emit) if isinstance(emit, str) else emit
        vals["Emission Strength"] = emit_strength
    for k, v in vals.items():
        p.inputs[k].default_value = v
    m.diffuse_color = col
    _mats[name] = m
    return m


def emat(name, color, strength=1.0):
    """flat emission material (captions, glows, icons)."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Color"].default_value = hexc(color) if isinstance(color, str) else color
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    m.diffuse_color = e.inputs["Color"].default_value
    _mats[name] = m
    return m


def bsdf(m):
    return m.node_tree.nodes.get("Principled BSDF") or m.node_tree.nodes.get("Emission")


# ---------------------------------------------------------------- keyframes
def _fcurves(idb):
    ad = idb.animation_data
    act = ad.action
    try:
        fcs = act.fcurves
        if fcs is not None:
            return fcs
    except AttributeError:
        pass
    from bpy_extras import anim_utils
    return anim_utils.action_get_channelbag_for_slot(act, ad.action_slot).fcurves


EASE = {
    "out": ("CUBIC", "EASE_OUT"), "in": ("CUBIC", "EASE_IN"), "inout": ("SINE", "EASE_IN_OUT"),
    "back": ("BACK", "EASE_OUT"), "backin": ("BACK", "EASE_IN"), "elastic": ("ELASTIC", "EASE_OUT"),
    "bounce": ("BOUNCE", "EASE_OUT"), "expo": ("EXPO", "EASE_OUT"), "expoin": ("EXPO", "EASE_IN"),
    "lin": ("LINEAR", "AUTO"), "const": ("CONSTANT", "AUTO"), "bez": ("BEZIER", "AUTO"),
    "quint": ("QUINT", "EASE_IN_OUT"),
}


def key(target, prop, f, value=None, ease="bez", index=-1):
    """set + keyframe. `ease` shapes the segment that STARTS at this key."""
    if value is not None:
        if index >= 0:
            getattr(target, prop)[index] = value
        else:
            setattr(target, prop, value)
    target.keyframe_insert(prop, frame=f, index=index)
    interp, easing = EASE[ease]
    path = target.path_from_id(prop)
    for fc in _fcurves(target.id_data):
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.01:
                    kp.interpolation = interp
                    kp.easing = easing


def keys(target, prop, seq, index=-1):
    """seq: [(frame, value, ease), ...] (ease optional)."""
    for item in seq:
        f, v = item[0], item[1]
        key(target, prop, f, v, item[2] if len(item) > 2 else "bez", index)


def pop_in(obj, f, s=None, dur=8, ease="back"):
    """scale from 0 to s (default: current scale) starting at frame f."""
    tgt = tuple(obj.scale) if s is None else (s, s, s) if isinstance(s, (int, float)) else tuple(s)
    key(obj, "scale", f, (0, 0, 0), ease)
    key(obj, "scale", f + dur, tgt)


def pop_out(obj, f, dur=6, ease="backin"):
    key(obj, "scale", f, tuple(obj.scale), ease)
    key(obj, "scale", f + dur, (0, 0, 0))


def show_between(obj, f0, f1=None):
    """hide_render/hide_viewport outside [f0, f1)."""
    for p in ("hide_render", "hide_viewport"):
        key(obj, p, 0, True, "const")
        key(obj, p, f0, False, "const")
        if f1 is not None:
            key(obj, p, f1, True, "const")


def wiggle(obj, prop, f0, f1, amp, freq=0.35, seed=0, index=-1, base=None):
    """noisy shake from f0 to f1 (decaying), keyed every 2 frames."""
    rnd = random.Random(seed)
    b = base if base is not None else (getattr(obj, prop)[index] if index >= 0 else Vector(getattr(obj, prop)))
    for f in range(f0, f1 + 1, 2):
        k = 1 - (f - f0) / max(1, f1 - f0)
        if index >= 0:
            key(obj, prop, f, b + rnd.uniform(-1, 1) * amp * k, "bez", index)
        else:
            key(obj, prop, f, tuple(Vector(b) + Vector([rnd.uniform(-1, 1) * amp * k for _ in range(3)])), "bez")
    if index >= 0:
        key(obj, prop, f1 + 2, b, "bez", index)
    else:
        key(obj, prop, f1 + 2, tuple(b), "bez")


# ---------------------------------------------------------------- scene objects
def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or bpy.context.scene.collection).children:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


_cur = {"c": None}


def use(c):
    _cur["c"] = c


def link(obj):
    (_cur["c"] or bpy.context.scene.collection).objects.link(obj)
    return obj


def obj_from_bm(name, bm, mats=(), smooth=True, sharp_angle=35):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
        if sharp_angle:
            me.set_sharp_from_angle(angle=math.radians(sharp_angle))
    return link(bpy.data.objects.new(name, me))


def empty(name, loc=(0, 0, 0), parent=None, size=0.2):
    e = link(bpy.data.objects.new(name, None))
    e.empty_display_size = size
    e.location = loc
    if parent:
        e.parent = parent
    return e


def camera(name, lens=35):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.01
    cd.clip_end = 200
    return link(bpy.data.objects.new(name, cd))


def aim(cam, f, pos, target, lens=None, ease="bez", roll=0.0):
    pos, target = Vector(pos), Vector(target)
    q = (target - pos).to_track_quat("-Z", "Y")
    e = q.to_euler("XYZ", cam.rotation_euler)
    if roll:
        e = (q @ Euler((0, 0, roll)).to_quaternion()).to_euler("XYZ", cam.rotation_euler)
    key(cam, "location", f, tuple(pos), ease)
    key(cam, "rotation_euler", f, tuple(e), ease)
    if lens:
        key(cam.data, "lens", f, lens, ease)


def area(name, loc, target, power, size=1.0, color=(1, 1, 1), shape="DISK", size_y=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.size = size
    ld.shape = shape
    if size_y:
        ld.shape = "RECTANGLE"
        ld.size_y = size_y
    ld.color = color[:3]
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def studio(o, key_pow=180, fill_pow=50, rim_pow=220, scale=1.0, warm=True, tgt=None):
    """key / fill / rim area lights around origin o for a subject ~scale m big."""
    o = Vector(o)
    t = o + Vector((0, 0, 0.25 * scale)) if tgt is None else Vector(tgt)
    s = scale
    area("key", o + Vector((-2.2, -2.6, 2.8)) * s, t, key_pow * s * s, 2.2 * s, (1, 0.96, 0.9) if warm else (1, 1, 1))
    area("fill", o + Vector((2.8, -2.0, 1.2)) * s, t, fill_pow * s * s, 3.0 * s, (0.9, 0.95, 1))
    area("rim", o + Vector((1.2, 3.0, 2.4)) * s, t, rim_pow * s * s, 1.6 * s, (1, 1, 1))


def cyc(name, o, color, width=30, depth=20, height=14, radius=4, rough=0.9, rot_z=0.0):
    """curved infinity backdrop: floor toward -Y, wall rising at +Y."""
    prof = [(-depth, 0.0)]
    for i in range(17):
        a = -math.pi / 2 + (math.pi / 2) * i / 16
        prof.append((radius * math.cos(a), radius + radius * math.sin(a)))
    prof.append((radius, height))
    bm = bmesh.new()
    rows = []
    for x in (-width / 2, width / 2):
        rows.append([bm.verts.new((x, y, z)) for y, z in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bm.normal_update()
    m = color if isinstance(color, bpy.types.Material) else mat(f"bg_{name}", color, rough=rough, spec=0.2)
    ob = obj_from_bm(name, bm, [m], smooth=True, sharp_angle=0)
    ob.location = o
    ob.rotation_euler.z = rot_z
    return ob


def text(name, body, size=0.3, mats=(), extrude=0.0, bevel=0.0, font=None, align="CENTER", valign="CENTER",
         offset=0.0, spacing=1.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.offset = offset
    cu.align_x = align
    cu.align_y = valign
    cu.space_character = spacing
    if font:
        cu.font = font
    for m in mats:
        cu.materials.append(m)
    return link(bpy.data.objects.new(name, cu))


_fonts = {}


def font(path):
    if path not in _fonts:
        _fonts[path] = bpy.data.fonts.load(path)
    return _fonts[path]


# ---------------------------------------------------------------- modelling
def revolve(name, prof, axis="Z", angle=2 * math.pi, steps=96, mats=(), cut_mat_index=None, sharp_angle=40):
    """revolve a closed 2D profile [(r, h), ...] around an axis.
    axis Z: (r, h) -> (r, 0, h); axis X: (h, r) -> (h, 0, r).
    angle < 2pi leaves capped cut faces in the y=0 plane (material cut_mat_index)."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, h) if axis == "Z" else (h, 0, r)) for r, h in prof]
    full = angle >= 2 * math.pi - 1e-6
    edges = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    ax = (0, 0, 1) if axis == "Z" else (1, 0, 0)
    if full:
        bmesh.ops.spin(bm, geom=vs + edges, cent=(0, 0, 0), axis=ax, angle=angle, steps=steps, use_duplicate=False)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    else:
        face = bm.faces.new(vs)
        bmesh.ops.spin(bm, geom=[face] + vs + edges, cent=(0, 0, 0), axis=ax, angle=angle, steps=steps,
                       use_duplicate=False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if cut_mat_index is not None and not full:
        for fc in bm.faces:
            if all(abs(v.co.y) < 1e-5 for v in fc.verts) and len(fc.verts) > 4:
                fc.material_index = cut_mat_index
    return obj_from_bm(name, bm, mats, smooth=True, sharp_angle=sharp_angle)


def rounded_rect(x0, x1, y0, y1, r, n=6):
    """closed CCW rounded rectangle points."""
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def resample(pts, n):
    """resample a closed polyline to n points evenly by length (for shape keys)."""
    segs, total = [], 0.0
    for i in range(len(pts)):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        segs.append((a, b, (b - a).length))
        total += (b - a).length
    out, d, si, acc = [], 0.0, 0, 0.0
    for k in range(n):
        target = total * k / n
        while acc + segs[si][2] < target and si < len(segs) - 1:
            acc += segs[si][2]
            si += 1
        a, b, L = segs[si]
        t = (target - acc) / L if L > 0 else 0
        p = a.lerp(b, t)
        out.append((p.x, p.y))
    return out


def tire_outer(R=0.33, W=0.22, rb=0.2, sh=None, nside=12, nsh=7, ntread=10):
    """outer cross-section contour (r, h) from left bead over the tread to right bead."""
    sh = sh or 0.13 * W
    pts = []
    for i in range(nside + 1):
        u = i / nside
        pts.append((rb + (R - sh - rb) * u, -(0.40 * W + 0.10 * W * math.sin(math.pi / 2 * u))))
    for i in range(1, nsh + 1):
        a = math.radians(-90 + 90 * i / nsh)
        pts.append((R - sh + sh * math.cos(a), -W / 2 + sh + sh * math.sin(a)))
    for i in range(1, ntread):
        pts.append((R, -W / 2 + sh + (W - 2 * sh) * i / ntread))
    for i in range(nsh + 1):
        a = math.radians(90 * i / nsh)
        pts.append((R - sh + sh * math.cos(a), W / 2 - sh + sh * math.sin(a)))
    for i in range(1, nside + 1):
        u = 1 - i / nside
        pts.append((rb + (R - sh - rb) * u, 0.40 * W + 0.10 * W * math.sin(math.pi / 2 * u)))
    return pts


def offset_in(pts, t):
    """offset an open (r, h) polyline toward the inside of the tire section (tangent rotated CCW)."""
    out = []
    for i in range(len(pts)):
        a = Vector(pts[max(0, i - 1)])
        b = Vector(pts[min(len(pts) - 1, i + 1)])
        d = (b - a).normalized()
        out.append(tuple(Vector(pts[i]) + Vector((-d.y, d.x)) * t))
    return out


def tire_profile(R=0.33, W=0.22, rb=0.2, hollow=False, t=None, n=90):
    pts = tire_outer(R, W, rb)
    if hollow:
        pts = pts + offset_in(pts, t or 0.14 * W)[::-1]
    return resample(pts, n) if n else pts


def hair_mesh():
    """slightly curved strand, length 1 along +Z, radius 0.045 -> 0.032, rounded tip. Scale uniformly by length."""
    me = bpy.data.meshes.get("hair_mesh")
    if me:
        return me
    bm = bmesh.new()
    seg, rings = 8, 10
    rows = []
    for j in range(rings + 1):
        z = j / rings
        r = 0.045 - 0.013 * z
        bend = 0.10 * z * z
        rows.append([bm.verts.new((bend + r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
                     for i in range(seg)])
    tip = bm.verts.new((0.10 + 0.0, 0, 1.0 + 0.03))
    for j in range(rings):
        for i in range(seg):
            bm.faces.new((rows[j][i], rows[j][(i + 1) % seg], rows[j + 1][(i + 1) % seg], rows[j + 1][i]))
    for i in range(seg):
        bm.faces.new((rows[-1][i], rows[-1][(i + 1) % seg], tip))
    bm.faces.new(list(reversed(rows[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("hair_mesh")
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    return me

def make_tire(name, loc=(0, 0, 0), R=0.33, W=0.22, rb=0.2, tread=True, hairs=True, rim=True, seed=1,
              rubber=None, hair_mat=None, blocks=36, hair_len=(0.022, 0.036), hair_r=0.0017, hair_every=1,
              side_hairs=24):
    """standing tire rolling along +Y (axis = X). Returns dict(root, body, hairs, rim)."""
    rnd = random.Random(seed)
    rubber = rubber or mat("rubber", "#141519", rough=0.5, spec=0.35, coat=0.08)
    hair_mat = hair_mat or rubber
    root = empty(name, loc)
    body = revolve(name + "_body", tire_profile(R, W, rb, n=90), axis="X", steps=128, mats=[rubber])
    body.parent = root
    out = {"root": root, "body": body, "hairs": [], "rim": None, "R": R, "W": W}
    h_blk = 0.016 * R / 0.33
    if tread:
        bm = bmesh.new()
        pitch = 2 * math.pi / blocks
        ribs = [(-0.44, -0.20), (-0.17, -0.02), (0.02, 0.17), (0.20, 0.44)]  # fractions of W
        for ri, (a0, a1) in enumerate(ribs):
            stagger = 0.5 * pitch if ri % 2 else 0
            slope = 0.9 if a0 < 0 else -0.9  # directional V tread
            for k in range(blocks):
                th0 = k * pitch + stagger
                arc = pitch * 0.72
                x0, x1 = a0 * W, a1 * W
                corners = []
                for x in (x0, x1):
                    sh = slope * (abs(x) / (W / 2)) * pitch * 0.45
                    for th in (th0 + sh, th0 + sh + arc):
                        corners.append((x, th))
                vb, vt = [], []
                for (x, th) in (corners[0], corners[1], corners[3], corners[2]):
                    for rr, lst in ((R - 0.004, vb), (R + h_blk, vt)):
                        lst.append(bm.verts.new((x, rr * math.sin(th), rr * math.cos(th))))
                bm.faces.new(vt)
                bm.faces.new(list(reversed(vb)))
                for i in range(4):
                    bm.faces.new((vb[i], vb[(i + 1) % 4], vt[(i + 1) % 4], vt[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        tr = obj_from_bm(name + "_tread", bm, [rubber], smooth=False, sharp_angle=0)
        bv = tr.modifiers.new("bevel", "BEVEL")
        bv.width = 0.0028 * R / 0.33
        bv.segments = 2
        bv.limit_method = "ANGLE"
        tr.parent = body
        out["tread"] = tr
    if rim:
        steel = mat("rim_steel", "#c9ced6", rough=0.22, metal=1.0)
        dark = mat("rim_dark", "#2a2d33", rough=0.4, metal=0.6)
        disc = revolve(name + "_rim", [(0.0, -W * 0.36), (rb + 0.004, -W * 0.36), (rb + 0.004, W * 0.36),
                                        (rb * 0.92, W * 0.30), (rb * 0.45, W * 0.12), (rb * 0.18, W * 0.16), (0.0, W * 0.16)],
                       axis="X", steps=96, mats=[steel])
        disc.parent = body
        for k in range(5):  # lug nuts
            th = k * 2 * math.pi / 5
            nut = cylinder(f"{name}_nut{k}", rb * 0.07, 0.03, (W * 0.17, rb * 0.3 * math.sin(th), rb * 0.3 * math.cos(th)), dark, seg=6)
            nut.rotation_euler.y = math.pi / 2
            nut.parent = body
        cap = sphere(f"{name}_cap", rb * 0.16, (W * 0.15, 0, 0), steel, seg=24, rings=12)
        cap.scale = (0.45, 1, 1)
        cap.parent = body
        ring = torus(f"{name}_rimring", rb * 0.78, rb * 0.05, (W * 0.2, 0, 0), dark, seg=64, ring=10)
        ring.rotation_euler.y = math.pi / 2
        ring.parent = body
        out["rim"] = disc
    if hairs:
        hm = hair_mesh()
        top = R + (h_blk if tread else 0)
        pitch = 2 * math.pi / blocks
        k = 0
        for bi in range(0, blocks * 4, hair_every):
            rib = bi % 4
            th = (bi // 4) * pitch + (0.5 * pitch if rib % 2 else 0) + pitch * rnd.uniform(0.15, 0.55)
            x = W * rnd.uniform(*[(-0.40, -0.24), (-0.14, -0.05), (0.05, 0.14), (0.24, 0.40)][rib])
            out["hairs"].append(_hair(f"{name}_hair{k}", hm, hair_mat, body, x, top, th, rnd, hair_len, hair_r))
            k += 1
        for j in range(side_hairs):  # shoulder / sidewall hairs
            th = rnd.uniform(0, 2 * math.pi)
            side = rnd.choice((-1, 1))
            x = side * W * 0.47
            hobj = _hair(f"{name}_hair{k}", hm, hair_mat, body, x, R - 0.03 * R / 0.33, th, rnd, hair_len, hair_r,
                         lean=side * 0.9)
            out["hairs"].append(hobj)
            k += 1
    return out


def _hair(name, hm, m, parent, x, r, th, rnd, hair_len, hair_r, lean=0.0):
    o = link(bpy.data.objects.new(name, hm))
    if not o.data.materials:
        o.data.materials.append(m)
    L = rnd.uniform(*hair_len)
    o.scale = (L, L, L)
    o.location = (x, r * math.sin(th), r * math.cos(th))
    rot = Euler((-th + rnd.uniform(-0.22, 0.22), rnd.uniform(-0.22, 0.22) + lean, 0)).to_matrix() @ \
        Matrix.Rotation(rnd.uniform(0, 2 * math.pi), 3, "Z")
    o.rotation_euler = rot.to_euler()
    o.parent = parent
    o["base_scale"] = (L, L, L)
    return o

def sphere(name, r, loc=(0, 0, 0), m=None, seg=24, rings=14):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    o = obj_from_bm(name, bm, [m] if m else [], smooth=True, sharp_angle=0)
    o.location = loc
    return o


def box(name, size, loc=(0, 0, 0), m=None, bevel=0.0, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = obj_from_bm(name, bm, [m] if m else [], smooth=False, sharp_angle=0)
    o.location = loc
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = segs
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def cylinder(name, r, depth, loc=(0, 0, 0), m=None, seg=32, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
    o = obj_from_bm(name, bm, [m] if m else [], smooth=True, sharp_angle=40)
    o.location = loc
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.limit_method = "ANGLE"
    return o


def torus(name, R, r, loc=(0, 0, 0), m=None, seg=48, ring=12):
    bm = bmesh.new()
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for j in range(ring):
            b = 2 * math.pi * j / ring
            bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
    bm.verts.ensure_lookup_table()
    for i in range(seg):
        for j in range(ring):
            a, b = i * ring + j, i * ring + (j + 1) % ring
            c, d = ((i + 1) % seg) * ring + (j + 1) % ring, ((i + 1) % seg) * ring + j
            bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[c], bm.verts[d]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, [m] if m else [], smooth=True, sharp_angle=0)
    o.location = loc
    return o


def extrude_poly(name, pts, depth, m=None, bevel=0.0, loc=(0, 0, 0)):
    """2D polygon in XZ plane extruded along Y (centred)."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, -depth / 2, z)) for x, z in pts])
    bmesh.ops.recalc_face_normals(bm, faces=[f])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    vs = [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vs, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, [m] if m else [], smooth=False, sharp_angle=0)
    o.location = loc
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
        o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def add_shape_keys(obj, target_coords, name="morph"):
    obj.shape_key_add(name="Basis")
    sk = obj.shape_key_add(name=name)
    for i, c in enumerate(target_coords):
        sk.data[i].co = c
    return sk


def flash(cam, f, m=None, dur=6):
    """white flash card in front of a camera."""
    m = m or emat("flash_white", (1, 1, 1, 1), 1.0)
    mm = bpy.data.materials.new("flash_" + cam.name)
    nt = mm.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Strength"].default_value = 1.0
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs[0])
    pl = box("flashcard_" + cam.name, (2, 2, 0.001), (0, 0, -0.05), mm)
    pl.parent = cam
    fac = mix.inputs["Fac"]
    key(fac, "default_value", f - 1, 0.0, "const")
    key(fac, "default_value", f, 0.95, "expo")
    key(fac, "default_value", f + dur, 0.0)
    pl.visible_shadow = False
    return pl
