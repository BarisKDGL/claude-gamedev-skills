"""Overlay the model on each blueprint view = the course's "check it in every ortho view" step.

Renders the given objects with ortho cameras that exactly match the blueprint image empties, then
composites (dark background, blueprint lines grey, model faces orange 35 %, wireframe yellow) so every
vertex can be compared with the blueprint line it should sit on. Works headless (no viewport needed).

  import sys; sys.path.insert(0, r"<skill>/scripts"); import check_views as cv
  print(cv.run(spec=r".../blueprint_spec.json", objects=["Vert"], out_dir=r".../checks", tag="stage2"))
  # region zoom: views={"side": [-2.3,-0.9,0,1.0]}  (u_lo,u_hi,v_lo,v_hi world metres, same as blueprint_tools grid)
Headless: blender -b car.blend -P check_views.py -- --spec S --objects Vert --out-dir D [--tag t] [--scale 3]

Output: one PNG per view + <tag>_sheet.png (2x2). Read them. Fix what is off. Re-run.
"""
import json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

TMP = "__lpc_check__"


def _load_px(path):
    img = bpy.data.images.load(path, check_existing=False)
    W, H = img.size
    a = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(H, W, 4)[::-1]          # row 0 = top


def _save_px(arr, path):
    H, W = arr.shape[:2]
    img = bpy.data.images.new(TMP + "out", W, H, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).ravel())
    img.filepath_raw = path; img.file_format = "PNG"; img.save()
    bpy.data.images.remove(img)


def _resize(a, W, H):
    """nearest-neighbour resize (numpy only)"""
    ys = (np.arange(H) * a.shape[0] / H).astype(int); xs = (np.arange(W) * a.shape[1] / W).astype(int)
    return a[ys][:, xs]


def run(spec, objects, out_dir, tag="check", scale=3, views=None, wire_px=1.6):
    S = json.load(open(spec))
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    obs = [bpy.data.objects[n] for n in objects]
    # --- world-space edges + verts of the evaluated objects (Mirror etc. included); drawn later as
    #     camera-facing strips so edge-only cages (no faces yet) show up too
    dg = bpy.context.evaluated_depsgraph_get()
    segs, pts = [], []
    for ob in obs:
        if ob.type not in {"MESH", "CURVE"}:
            continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); mw = ob.matrix_world
        co = [mw @ v.co for v in me.vertices]
        segs += [(co[e.vertices[0]], co[e.vertices[1]]) for e in me.edges]
        pts += co
        ev.to_mesh_clear()
    wires = []

    def build_wire(n, w, vsize):
        """quads for every edge (width w) + a square per vertex (size vsize), facing direction n"""
        verts, faces = [], []
        for a, b in segs:
            d = b - a
            if d.length < 1e-9:
                continue
            side = d.cross(n)
            if side.length < 1e-9:
                continue
            side = side.normalized() * (w / 2)
            i = len(verts); verts += [a - side, a + side, b + side, b - side]; faces.append((i, i + 1, i + 2, i + 3))
        ax = (Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((0, 1, 0))).cross(n).normalized() * (vsize / 2)
        ay = n.cross(ax).normalized() * (vsize / 2)
        for p in pts:
            i = len(verts); verts += [p - ax - ay, p + ax - ay, p + ax + ay, p - ax + ay]; faces.append((i, i + 1, i + 2, i + 3))
        me = bpy.data.meshes.new(TMP + "wire"); me.from_pydata([tuple(v) for v in verts], [], faces)
        o = bpy.data.objects.new(TMP + "wire", me); scene.collection.objects.link(o)
        wires.append(o)
        return o

    # --- render settings snapshot
    r = scene.render; sh = scene.display.shading
    keep = dict(engine=r.engine, rx=r.resolution_x, ry=r.resolution_y, pct=r.resolution_percentage,
                film=r.film_transparent, cam=scene.camera, fp=r.filepath, light=sh.light, ctype=sh.color_type,
                color=tuple(sh.single_color), outline=sh.show_object_outline, cavity=sh.show_cavity,
                vt=scene.view_settings.view_transform)
    hidden = {o.name: o.hide_render for o in scene.objects}
    cam_data = bpy.data.cameras.new(TMP + "cam"); cam_data.type = "ORTHO"; cam_data.clip_end = 500
    cam = bpy.data.objects.new(TMP + "cam", cam_data); scene.collection.objects.link(cam)
    r.engine = "BLENDER_WORKBENCH"; r.film_transparent = True; r.resolution_percentage = 100
    sh.light = "FLAT"; sh.color_type = "SINGLE"; sh.show_object_outline = False; sh.show_cavity = False
    try:
        scene.view_settings.view_transform = "Standard"
    except TypeError:
        pass
    scene.camera = cam
    outs = {}
    try:
        for view, vd in S["views"].items():
            if views and view not in views:
                continue
            if "world" not in vd:
                continue
            W, H = vd["size_px"]; ex, ey = vd["world"]["extent"]
            M = Matrix(vd["world"]["matrix_world"])
            loc, rot, _ = M.decompose(); R = rot.to_matrix().to_4x4()
            n = (R.to_3x3() @ Vector((0, 0, 1))).normalized()
            region = views.get(view) if isinstance(views, dict) else None
            bp = _load_px(vd["file"])
            if region:   # crop the blueprint to a world region and aim the camera at its centre
                mpp = vd["world"]["m_per_px"]
                axes_u = R.to_3x3() @ Vector((1, 0, 0)); axes_v = R.to_3x3() @ Vector((0, 1, 0))
                ua = int(np.argmax(np.abs(axes_u))); va = int(np.argmax(np.abs(axes_v)))
                u_lo, u_hi, v_lo, v_hi = region
                c = loc.copy(); c[ua] = (u_lo + u_hi) / 2; c[va] = (v_lo + v_hi) / 2
                # pixel box in the blueprint
                def px(world_u, world_v):
                    p = loc.copy(); p[ua] = world_u; p[va] = world_v
                    lp = R.inverted() @ (p - loc)
                    return lp.x / ex * W + W / 2, H / 2 - lp.y / ey * H
                p0 = px(u_lo, v_lo); p1 = px(u_hi, v_hi)
                x0, x1 = sorted([p0[0], p1[0]]); y0, y1 = sorted([p0[1], p1[1]])
                x0, y0 = max(0, int(x0)), max(0, int(y0)); x1, y1 = min(W, int(math.ceil(x1))), min(H, int(math.ceil(y1)))
                bp = bp[y0:y1, x0:x1]
                cx_local = ((x0 + x1) / 2 - W / 2) / W * ex; cy_local = (H / 2 - (y0 + y1) / 2) / H * ey
                c = loc + R.to_3x3() @ Vector((cx_local, cy_local, 0))
                cw, chh = (x1 - x0) / W * ex, (y1 - y0) / H * ey
                cam_data.ortho_scale = max(cw, chh)
                PW, PH = x1 - x0, y1 - y0
                center = c
            else:
                cam_data.ortho_scale = max(ex, ey)
                PW, PH = W, H
                center = loc
            k = max(1, scale, int(round(1400 / max(PW, PH))))   # upscale small blueprints for legible renders
            RW, RH = int(PW * k), int(PH * k)
            r.resolution_x, r.resolution_y = RW, RH
            cam.matrix_world = Matrix.Translation(center + n * 100) @ R
            pix_m = cam_data.ortho_scale / max(RW, RH)
            passes = {}
            for pname in ("solid", "wire"):
                for o in scene.objects:
                    o.hide_render = True
                if pname == "solid":
                    for o in obs:
                        o.hide_render = False
                    sh.single_color = (1.0, 0.55, 0.15)
                else:
                    wo = build_wire(n, wire_px * pix_m, 4.0 * pix_m)
                    wo.hide_render = False
                    sh.single_color = (1.0, 0.95, 0.2)
                fp = os.path.join(out_dir, f"{TMP}{pname}.png")
                r.filepath = fp; bpy.ops.render.render(write_still=True)
                passes[pname] = _load_px(fp); os.remove(fp)
            ink = _resize(bp[..., 3:4], RW, RH)
            out = np.empty((RH, RW, 4), np.float32); out[..., :3] = 0.16; out[..., 3] = 1
            out[..., :3] = out[..., :3] * (1 - ink * 0.85) + 0.85 * ink
            sa = passes["solid"][..., 3:4] * 0.35
            out[..., :3] = out[..., :3] * (1 - sa) + passes["solid"][..., :3] * sa
            wa = passes["wire"][..., 3:4]
            out[..., :3] = out[..., :3] * (1 - wa) + passes["wire"][..., :3] * wa
            fn = os.path.join(out_dir, f"{tag}_{view}" + ("_zoom" if region else "") + ".png")
            _save_px(out, fn); outs[view] = fn
    finally:
        for w in wires:
            if w.name in bpy.data.objects:
                me = w.data; bpy.data.objects.remove(w); bpy.data.meshes.remove(me)
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cam_data)
        for o in scene.objects:
            if o.name in hidden:
                o.hide_render = hidden[o.name]
        r.engine = keep["engine"]; r.resolution_x = keep["rx"]; r.resolution_y = keep["ry"]
        r.resolution_percentage = keep["pct"]; r.film_transparent = keep["film"]; scene.camera = keep["cam"]
        r.filepath = keep["fp"]; sh.light = keep["light"]; sh.color_type = keep["ctype"]
        sh.single_color = keep["color"]; sh.show_object_outline = keep["outline"]; sh.show_cavity = keep["cavity"]
        try:
            scene.view_settings.view_transform = keep["vt"]
        except TypeError:
            pass
    # 2x2 contact sheet
    if len(outs) > 1:
        imgs = [_load_px(outs[v]) for v in ("side", "top", "front", "back") if v in outs]
        cw = max(i.shape[1] for i in imgs)
        rows = [imgs[j:j + 2] for j in range(0, len(imgs), 2)]
        ch = [max(i.shape[0] for i in rw) for rw in rows]
        sheet = np.zeros((sum(ch) + 8 * len(rows), cw * 2 + 8, 4), np.float32); sheet[..., 3] = 1
        y = 0
        for rw, h in zip(rows, ch):
            x = 0
            for i in rw:
                sheet[y:y + i.shape[0], x:x + i.shape[1]] = i; x += cw + 8
            y += h + 8
        fn = os.path.join(out_dir, f"{tag}_sheet.png"); _save_px(sheet, fn); outs["sheet"] = fn
    return {"images": outs, "objects": objects,
            "read_me": "grey = blueprint, orange = faces, yellow = edges/verts. Every outermost vertex must sit ON "
                       "the grey outline; inner lines on their feature line. Compare side+top+front together."}


if __name__ == "__main__":
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--objects", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True); ap.add_argument("--tag", default="check")
    ap.add_argument("--scale", type=int, default=3)
    a = ap.parse_args(argv)
    print("@@JSON@@" + json.dumps(run(a.spec, a.objects, a.out_dir, a.tag, a.scale)))
