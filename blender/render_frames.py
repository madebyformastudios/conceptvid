"""Render stills. usage: blender -b tirehair.blend --python blender/render_frames.py -- outdir pct samples f1 f2 ..."""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
outdir, pct, samples, frames = a[0], int(a[1]), int(a[2]), [int(x) for x in a[3:]]
os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_percentage = pct
sc.cycles.samples = samples
sc.render.use_motion_blur = False
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "METAL"
sc.cycles.device = "GPU"
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outdir, f"f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", f)
