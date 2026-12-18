"""CI: render a list of frames on CPU. usage: blender -b tirehair.blend --python blender/render_chunk.py -- outdir "1,21,41" [pct samples]"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index("--") + 1:]
outdir, frames = a[0], [int(x) for x in a[1].split(",") if x]
sc = bpy.context.scene
sc.render.resolution_percentage = int(a[2]) if len(a) > 2 else 100
if len(a) > 3:
    sc.cycles.samples = int(a[3])
    bpy.data.scenes["Captions"].cycles.samples = 8
sc.render.use_persistent_data = True
for s in bpy.data.scenes:
    s.cycles.device = "CPU"
print(f"rendering {len(frames)} frames", flush=True)
failed = []
for f in frames:
    path = os.path.join(outdir, f"f{f:04d}.png")
    for attempt in range(3):
        if os.path.exists(path) and os.path.getsize(path) > 0:
            break
        t0 = time.time()
        try:
            sc.frame_set(f)
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            print(f"FRAME {f} {time.time() - t0:.1f}s", flush=True)
        except Exception as e:  # retry the frame; the CI repair step catches anything still missing
            print(f"FRAME {f} attempt {attempt + 1} failed: {e}", flush=True)
    if not os.path.exists(path):
        failed.append(f)
if failed:
    print("FAILED FRAMES", failed, flush=True)
    sys.exit(1)
