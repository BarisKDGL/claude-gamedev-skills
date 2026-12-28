"""Gate renders: perspective clay / material views with an optional wire overlay (Workbench, headless-safe).

  import sys; sys.path.insert(0, r"<skill>/scripts"); import clay_renders as cr
  print(cr.run(objects=["bodyshell"], out_dir=r".../checks", tag="body", modes=("clay", "material", "wire")))
Headless: blender -b car.blend -P clay_renders.py -- --objects bodyshell --out-dir D --tag body

Views: 3/4 front, 3/4 rear, side, front-high (car nose = -Y). Output: per-mode 2x2 sheet PNG.
Wire = a temporary Wireframe-modifier copy (thin, dark) rendered on top of the clay pass.
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Vector, Matrix

TMP = "__lpc_clay__"
VIEWS = {"front34": (-35, 12), "rear34": (145, 14), "side": (90, 2), "fronthigh": (-15, 35)}


def _bbox(obs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in obs:
        ev = o.evaluated_get(dg)
        pts += [o.matrix_world @ Vector(c) for c in ev.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def _px(path):
    img = bpy.data.images.load(path, check_existing=False); W, H = img.size
    a = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    return a.reshape(H, W, 4)


def _save(arr, path):
    H, W = arr.shape[:2]
    img = bpy.data.images.new(TMP + "o", W, H, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr).ravel()); img.filepath_raw = path
    img.file_format = "PNG"; img.save(); bpy.data.images.remove(img)


def run(objects, out_dir, tag="clay", modes=("clay", "wire"), res=(960, 640), lens=50):
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene; r = sc.render; sh = sc.display.shading
    obs = [bpy.data.objects[n] for n in objects]
    keep = dict(engine=r.engine, rx=r.resolution_x, ry=r.resolution_y, film=r.film_transparent, cam=sc.camera,
                fp=r.filepath, light=sh.light, ctype=sh.color_type, color=tuple(sh.single_color),
                outline=sh.show_object_outline, cavity=sh.show_cavity, pct=r.resolution_percentage)
    hidden = {o.name: o.hide_render for o in sc.objects}
    lo, hi = _bbox(obs); c = (lo + hi) / 2; size = (hi - lo).length
    cd = bpy.data.cameras.new(TMP + "cam"); cd.lens = lens; cd.clip_end = 1000
    cam = bpy.data.objects.new(TMP + "cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    r.engine = "BLENDER_WORKBENCH"; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100
    r.film_transparent = False
    sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "WORLD"; sh.show_object_outline = True
    wires = []
    if "wire" in modes:
        for o in obs:
            if o.type != "MESH":
                continue
            w = o.copy(); w.data = o.data; w.name = TMP + o.name
            m = w.modifiers.new("W", "WIREFRAME"); m.thickness = 0.005; m.offset = 1.0; m.use_replace = True; m.use_even_offset = True
            sc.collection.objects.link(w); wires.append(w)
    sheets = {}
    try:
        for mode in modes:
            imgs = []
            for vname, (az, el) in VIEWS.items():
                d = size * 1.75
                a, e = math.radians(az), math.radians(el)
                pos = c + Vector((math.sin(a) * math.cos(e) * d, -math.cos(a) * math.cos(e) * d, math.sin(e) * d))
                cam.location = pos
                cam.rotation_euler = (c - pos).to_track_quat("-Z", "Y").to_euler()
                for o in sc.objects:
                    o.hide_render = True
                for o in obs:
                    o.hide_render = False
                if mode == "material":
                    sh.color_type = "MATERIAL"
                elif mode == "objcolor":   # each object's own viewport colour (part maps, split checks)
                    sh.color_type = "OBJECT"
                elif mode == "wire":       # one pass: grey body + dark wire shell, so hidden wires are occluded
                    sh.color_type = "OBJECT"
                    for o in obs:
                        o.color = (0.8, 0.8, 0.8, 1)
                    for w in wires:
                        w.hide_render = False; w.color = (0.03, 0.03, 0.03, 1)
                else:
                    sh.color_type = "SINGLE"; sh.single_color = (0.8, 0.8, 0.8)
                fp = os.path.join(out_dir, f"{TMP}a.png"); r.filepath = fp
                bpy.ops.render.render(write_still=True); base = _px(fp)
                os.remove(fp); imgs.append(base)
            H, W = imgs[0].shape[:2]
            sheet = np.ones((H * 2 + 6, W * 2 + 6, 4), np.float32)
            sheet[H:H + 6, :, :3] = 0.1; sheet[:, W:W + 6, :3] = 0.1
            for i, im in enumerate(imgs):
                y = (1 - i // 2) * (H + 6); x = (i % 2) * (W + 6)     # pixel rows start at the bottom
                sheet[y:y + H, x:x + W] = im
            fn = os.path.join(out_dir, f"{tag}_{mode}.png"); _save(sheet, fn); sheets[mode] = fn
    finally:
        for w in wires:
            bpy.data.objects.remove(w)
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
        for o in sc.objects:
            if o.name in hidden:
                o.hide_render = hidden[o.name]
        r.engine = keep["engine"]; r.resolution_x = keep["rx"]; r.resolution_y = keep["ry"]
        r.film_transparent = keep["film"]; sc.camera = keep["cam"]; r.filepath = keep["fp"]
        r.resolution_percentage = keep["pct"]; sh.light = keep["light"]; sh.color_type = keep["ctype"]
        sh.single_color = keep["color"]; sh.show_object_outline = keep["outline"]; sh.show_cavity = keep["cavity"]
    return {"images": sheets, "views": list(VIEWS)}


if __name__ == "__main__":
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument("--objects", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True); ap.add_argument("--tag", default="clay")
    ap.add_argument("--modes", nargs="+", default=["clay", "wire"])
    a = ap.parse_args(argv)
    print("@@JSON@@" + json.dumps(run(a.objects, a.out_dir, a.tag, tuple(a.modes))))
