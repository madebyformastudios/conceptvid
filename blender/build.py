"""Build the tire-hair Short. usage: blender -b --python blender/build.py -- [set names...] [--out file.blend]"""
import bpy, sys, os, importlib, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, props, sets, sets2, captions
for m in (lib, props, sets, sets2, captions):
    importlib.reload(m)
from lib import *
import sets as S
import sets2 as S2

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = P("tirehair.blend")
if "--out" in argv:
    out = argv[argv.index("--out") + 1]
    argv = argv[:argv.index("--out")] + argv[argv.index("--out") + 2:]
only = set(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
lib._mats.clear(); lib._fonts.clear(); S.SFX.clear()
T = Timing(P("audio", "words_final.json"), P("script.txt"))
scene = bpy.context.scene
scene.name = "Main"
END = fr(T.end + 1.3)


def setup_render(sc):
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
    r.fps = FPS
    sc.frame_start, sc.frame_end = 1, END
    c = sc.cycles
    c.samples = 32  # 32 vs 96 compared at full res: identical after denoise, ~2x faster
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.use_denoising = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 4, 2, 2, 4
    c.transparent_max_bounces = 12
    c.caustics_reflective = c.caustics_refractive = False
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.35
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.look = "None"
    r.image_settings.file_format = "PNG"
    r.film_transparent = False


setup_render(scene)
w = bpy.data.worlds.new("world")
scene.world = w
nt = w.node_tree
bg = nt.nodes.get("Background")
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(P("assets", "hdri", "studio_small_09_1k.hdr"))
nt.links.new(env.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.45

SETS = [("road", S.set_road), ("evid", S.set_evid)] + [(n, getattr(S2, "set_" + n)) for n in S2.MORE]
import inspect, hashlib, re


def _common(mod):
    """module source minus its set_* functions (shared helpers)."""
    src = inspect.getsource(mod)
    for n in dir(mod):
        if n.startswith("set_"):
            src = src.replace(inspect.getsource(getattr(mod, n)), "")
    return src


def _nosfx(src):
    return "\n".join(l for l in src.splitlines() if "sfx(" not in l)  # audio cues don't change pixels


SHARED = "".join(open(P("blender", f)).read() for f in ("lib.py", "props.py", "captions.py", "build.py")) + \
    open(P("audio", "words_final.json")).read() + open(P("script.txt")).read() + _nosfx(_common(S) + _common(S2))
ALLFN = dict(SETS)


def set_hash(name):
    # shortcut: materials shared by name across sets (e.g. "sparkle") are hashed with the set that creates them;
    # if a shot ever looks stale, bump CACHE_SALT to force a full re-render.
    src = inspect.getsource(ALLFN[name])
    deps = [n for n, f in ALLFN.items() if n != name and re.search(r"\b" + f.__name__ + r"\(", src)]
    src += "".join(inspect.getsource(ALLFN[d]) for d in deps)
    return hashlib.sha1((CACHE_SALT + SHARED + _nosfx(src)).encode()).hexdigest()[:12]


CACHE_SALT = "v1"
shots, shot_set = [], {}
for i, (name, fn) in enumerate(SETS):
    if only and name not in only:
        continue
    got = fn(T, Vector((i * 60, 0, 0)))
    for f, cam in got:
        shot_set[cam.name] = name
    shots += got
shots.sort(key=lambda s: s[0])
for f, cam in shots:
    m = scene.timeline_markers.new(cam.name, frame=f)
    m.camera = cam
scene.camera = shots[0][1]
lib.use(None)
cs = captions.build(T, scene, props.MONT)
captions.composite(scene, cs)

import json
ranges = [{"name": c.name, "set": shot_set[c.name], "start": f,
           "end": (shots[k + 1][0] - 1) if k + 1 < len(shots) else END, "hash": set_hash(shot_set[c.name])}
          for k, (f, c) in enumerate(shots)]
json.dump({"end_frame": END, "fps": FPS, "sfx": S.SFX, "shots": [(f, c.name) for f, c in shots], "shot_ranges": ranges},
          open(P("build_info.json"), "w"), indent=1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=out)
print(f"BUILD OK {len(shots)} shots, end frame {END}, {len(S.SFX)} sfx -> {out}")
