"""Low-res preview of the whole video. usage: blender -b tirehair.blend --python blender/render_preview.py -- outdir pct samples [start end] [eevee]
With "eevee" it renders a fast draft with Blender's real-time engine (look is close to Cycles, not identical)."""
import bpy, sys, os, time
a = sys.argv[sys.argv.index("--") + 1:]
outdir, pct, samples = a[0], int(a[1]), int(a[2])
sc = bpy.context.scene
eevee = a[-1] == "eevee"
if eevee:
    a = a[:-1]
if len(a) > 4:
    sc.frame_start, sc.frame_end = int(a[3]), int(a[4])
sc.render.resolution_percentage = pct
sc.cycles.samples = samples
sc.render.use_persistent_data = True
bpy.data.scenes["Captions"].cycles.samples = 8
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "METAL"
for s in bpy.data.scenes:
    s.cycles.device = "GPU"
if eevee:
    for s in bpy.data.scenes:
        s.render.engine = "BLENDER_EEVEE"
        s.eevee.taa_render_samples = samples
sc.render.filepath = os.path.join(outdir, "f")
t0 = [time.time()]
def tick(scene, *_):
    print(f"FRAME {scene.frame_current}/{scene.frame_end} {time.time() - t0[0]:.1f}s", flush=True)
    t0[0] = time.time()
bpy.app.handlers.render_post.append(tick)
bpy.ops.render.render(animation=True)
print("PREVIEW DONE")
