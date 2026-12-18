"""CI: render chunk k of n on CPU. usage: blender -b tirehair.blend --python blender/render_chunk.py -- outdir k n [pct samples]"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index("--") + 1:]
outdir, k, n = a[0], int(a[1]), int(a[2])
sc = bpy.context.scene
first, last = sc.frame_start, sc.frame_end
per = -(-(last - first + 1) // n)
sc.frame_start = first + k * per
sc.frame_end = min(last, sc.frame_start + per - 1)
sc.render.resolution_percentage = int(a[3]) if len(a) > 3 else 100
if len(a) > 4:
    sc.cycles.samples = int(a[4])
    bpy.data.scenes["Captions"].cycles.samples = 8
sc.render.use_persistent_data = True
for s in bpy.data.scenes:
    s.cycles.device = "CPU"
sc.render.threads_mode = "AUTO"
sc.render.filepath = os.path.join(outdir, "f")
t0 = [time.time()]
def tick(scene, *_):
    print(f"FRAME {scene.frame_current} ({scene.frame_start}-{scene.frame_end}) {time.time() - t0[0]:.1f}s", flush=True)
    t0[0] = time.time()
bpy.app.handlers.render_post.append(tick)
print(f"chunk {k}/{n}: frames {sc.frame_start}-{sc.frame_end}", flush=True)
bpy.ops.render.render(animation=True)
