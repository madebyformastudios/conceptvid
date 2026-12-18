"""Word-by-word captions in their own scene, composited over the 3D render."""
import bpy, re
from lib import *

Y = -1.35          # caption line height in the ortho frame (frame is 10 units tall, centre 0)
SIZE = 0.64
MAX_CHARS, MAX_WORDS = 13, 3


def clean(t):
    return re.sub(r"[.,!]", "", t).upper()


def chunks(tokens):
    out, cur = [], []
    for tk in tokens:
        w = clean(tk["text"])
        if cur and (len(cur) >= MAX_WORDS or len(" ".join(clean(c["text"]) for c in cur + [tk])) > MAX_CHARS):
            out.append(cur)
            cur = []
        cur.append(tk)
        if re.search(r"[.?!,]$", tk["text"]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def shadow_mat():
    if "cap_shadow" in bpy.data.materials:
        return bpy.data.materials["cap_shadow"]
    m = bpy.data.materials.new("cap_shadow")
    nt = m.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (0, 0, 0, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.45
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(e.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o.inputs[0])
    return m


def build(T, main, font_path):
    cs = bpy.data.scenes.new("Captions")
    r = cs.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = main.render.resolution_x, main.render.resolution_y
    r.fps = main.render.fps
    cs.frame_start, cs.frame_end = main.frame_start, main.frame_end
    cs.cycles.samples = 16
    cs.cycles.use_denoising = False
    cs.cycles.max_bounces = 2
    r.film_transparent = True
    r.use_motion_blur = False
    cs.view_settings.view_transform = "Standard"
    lib_coll = bpy.data.collections.new("captions")
    cs.collection.children.link(lib_coll)
    use(lib_coll)
    cd = bpy.data.cameras.new("cap_cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 10
    cam = link(bpy.data.objects.new("cap_cam", cd))
    cam.location = (0, 0, 10)
    cs.camera = cam
    fnt = font(font_path)
    white, yellow, black, shad = emat("cap_white", "#ffffff", 1.35), emat("cap_yellow", "#ffd21f", 1.25), emat("cap_black", "#000000"), shadow_mat()

    groups = chunks(T.tokens)
    for gi, g in enumerate(groups):
        words = [clean(t["text"]) for t in g]
        body = " ".join(words)
        start = fr(g[0]["s"]) - 1
        nxt = fr(groups[gi + 1][0]["s"]) - 1 if gi + 1 < len(groups) else fr(T.end + 1.3)
        end = min(nxt, fr(g[-1]["e"] + 0.45)) if gi + 1 < len(groups) else nxt
        root = empty(f"cap{gi}", (0, Y, 0))
        key(root, "scale", start, (0.78, 0.78, 0.78), "back")
        key(root, "scale", start + 5, (1, 1, 1))
        # one state per spoken word: that word in yellow
        pos = 0
        spans = []
        for w in words:
            spans.append((pos, pos + len(w)))
            pos += len(w) + 1
        for wi, t in enumerate(g):
            f0 = start if wi == 0 else fr(t["s"]) - 1
            f1 = end if wi == len(g) - 1 else fr(g[wi + 1]["s"]) - 1
            if f1 <= f0:
                continue
            for kind, mats, z, offs, loc in (("fill", [white, yellow], 0.0, 0.0, (0, 0)),
                                             ("line", [black], -0.01, 0.055, (0, 0)),
                                             ("shad", [shad], -0.02, 0.055, (0.05, -0.07))):
                ob = text(f"cap{gi}_{wi}_{kind}", body, SIZE, mats, font=fnt, offset=offs, spacing=1.02)
                ob.parent = root
                ob.location = (loc[0], loc[1], z)
                if kind == "fill":
                    a, b = spans[wi]
                    for ci in range(a, b):
                        ob.data.body_format[ci].material_index = 1
                show_between(ob, f0, f1)
    use(None)
    return cs


def composite(main, cs):
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n = ng.nodes
    rl = n.new("CompositorNodeRLayers")
    rl.scene = main
    rc = n.new("CompositorNodeRLayers")
    rc.scene = cs
    gl = n.new("CompositorNodeGlare")
    try:
        gl.inputs["Type"].default_value = "Bloom"
    except Exception:
        gl.glare_type = "BLOOM"
    gl.inputs["Threshold"].default_value = 2.2
    gl.inputs["Strength"].default_value = 0.3
    ao = n.new("CompositorNodeAlphaOver")
    out = n.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], ao.inputs["Background"])
    ng.links.new(rc.outputs["Image"], ao.inputs["Foreground"])
    ng.links.new(ao.outputs["Image"], out.inputs[0])
    main.compositing_node_group = ng
    main.render.use_compositing = True
