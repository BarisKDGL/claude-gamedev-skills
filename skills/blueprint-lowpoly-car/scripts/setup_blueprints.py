"""Place four blueprint views as image empties, at real-world scale (Part 1 of the course).

Run inside Blender (MCP execute_blender_code or headless):
  import sys; sys.path.insert(0, r"<skill>/scripts"); import setup_blueprints as sb
  print(sb.run(spec=r"<project>/Blueprints/blueprint_spec.json", length_mm=4315, width_mm=1815, height_mm=1325))
Headless:
  blender -b scene.blend -P setup_blueprints.py -- --spec ... --length-mm 4315 --width-mm 1815 --height-mm 1325 --save scene.blend

What it does (course conventions):
  * car centred on X=0, tyres on Z=0, nose toward -Y, length on Y, width on X, height on Z
  * top view pushed under the ground (Z=-3) so it never intersects the model
  * side rot (90,0,90); front rot (90,0,0); back rot (90,0,180) -> each view reads correctly from its
    own ortho view and only from that side (Side=FRONT), so front/back never overlap
  * each view scaled from its own pixel bbox: top & side by LENGTH, front & back by WIDTH;
    side/front heights and top width are reported as cross-checks (blueprints are never exact)
  * Opacity on, Show In Perspective off, collection "blueprints", selection disabled
  * writes the pixel->world mapping back into the spec (key "world") for blueprint_tools.py
"""
import json, math, sys
import bpy
from mathutils import Matrix, Vector, Euler

ROT = {"top": (0, 0, 90), "side": (90, 0, 90), "front": (90, 0, 0), "back": (90, 0, 180)}


def _extent(w, h, size):
    """drawn extent of an image empty: the longer image side equals display size"""
    return (size, size * h / w) if w >= h else (size * w / h, size)


def px_to_local(u, v, W, H, ex, ey):
    # offset (-0.5,-0.5) centres the image on the empty origin; v grows downward in pixel space
    return Vector(((u / W - 0.5) * ex, (0.5 - v / H) * ey, 0.0))


def run(spec, length_mm, width_mm, height_mm, name=None, collection="blueprints", top_z=-3.0,
        gap=1.5, opacity=1.0, wheelbase_mm=None, save=None, scale_mode=None):
    S = json.load(open(spec))
    name = name or S.get("name", "car")
    L, Wd, Ht = length_mm / 1000.0, width_mm / 1000.0, height_mm / 1000.0
    col = bpy.data.collections.get(collection) or bpy.data.collections.new(collection)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    report = {"objects": [], "checks": {}}
    # scale: side view length is the most reliable measure (no mirrors, no antenna)
    sv = S["views"]["side"]; side_bw = sv["car_bbox_px"][2] - sv["car_bbox_px"][0]
    side_bh = sv["car_bbox_px"][3] - sv["car_bbox_px"][1]
    side_mpp = L / side_bw
    mode = scale_mode or ("sheet" if S.get("from_sheet") else "per_view")
    report["scale_mode"] = mode
    for view, vd in S["views"].items():
        W, H = vd["size_px"]; bx0, by0, bx1, by1 = vd["car_bbox_px"]
        bw, bh = bx1 - bx0, by1 - by0
        if mode == "sheet":            # one drawing scale for the whole sheet (as in the course)
            mpp = side_mpp
        elif view in ("top", "side"):  # separate images: length for top/side ...
            mpp = L / bw
        else:                          # ... and the side view's height for front/back (width bbox has mirrors)
            mpp = side_bh * side_mpp / bh
        size = max(W, H) * mpp
        ex, ey = _extent(W, H, size)
        oname = f"{name}{view}view"
        ob = bpy.data.objects.get(oname)
        img = bpy.data.images.load(vd["file"], check_existing=True)
        if ob is None:
            ob = bpy.data.objects.new(oname, None)
            col.objects.link(ob)
        ob.empty_display_type = "IMAGE"; ob.data = img
        ob.empty_display_size = size; ob.empty_image_offset = (-0.5, -0.5)
        ob.use_empty_image_alpha = True; ob.color[3] = opacity
        ob.show_empty_image_orthographic = True; ob.show_empty_image_perspective = False
        ob.show_empty_image_only_axis_aligned = True
        ob.empty_image_side = "FRONT"; ob.empty_image_depth = "DEFAULT"
        ob.rotation_euler = Euler([math.radians(a) for a in ROT[view]]); ob.scale = (1, 1, 1)
        ob.location = (0, 0, 0)
        R = ob.rotation_euler.to_matrix()
        c = R @ px_to_local((bx0 + bx1) / 2, (by0 + by1) / 2, W, H, ex, ey)   # bbox centre, world, at loc 0
        half_h = bh * mpp / 2
        target = {"top": Vector((0, 0, top_z)),
                  "side": Vector((0, 0, half_h)),
                  "front": Vector((0, -(L / 2 + gap), half_h)),
                  "back": Vector((0, (L / 2 + gap), half_h))}[view]
        # keep the image plane where the target says, move only in-plane for top/side
        ob.location = target - c
        if view == "side":
            ob.location.x = 0.0
        ob.hide_select = True
        bpy.context.view_layer.update()
        vd["world"] = {"object": oname, "m_per_px": mpp, "extent": [ex, ey],
                       "matrix_world": [list(r) for r in ob.matrix_world]}
        report["objects"].append(oname)
        if view == "side":
            report["checks"]["side_height_m"] = round(bh * mpp, 4)
        elif view == "top":
            report["checks"]["top_width_m_incl_mirrors"] = round(bh * mpp, 4)
        elif view in ("front", "back"):
            report["checks"][f"{view}_height_m"] = round(bh * mpp, 4)
            report["checks"][f"{view}_width_m_incl_mirrors"] = round(bw * mpp, 4)
    report["checks"]["target_m"] = {"length": L, "width": Wd, "height": Ht}
    for k in ("side_height_m", "front_height_m", "back_height_m"):
        if k in report["checks"]:
            report["checks"][k.replace("_m", "_err_pct")] = round(100 * (report["checks"][k] - Ht) / Ht, 1)
    report["checks"]["top_length_m"] = None
    tv = S["views"].get("top")
    if tv and "world" in tv:
        report["checks"]["top_length_m"] = round((tv["car_bbox_px"][2] - tv["car_bbox_px"][0]) * tv["world"]["m_per_px"], 4)
    report["note"] = ("Height errors above ~3% mean the blueprint views are drawn at different scales or the "
                      "official height includes antenna/roof rails - decide with photos, don't distort the views. "
                      "Top width includes mirrors, so it should exceed the body width.")
    if wheelbase_mm:
        report["checks"]["wheelbase_m"] = wheelbase_mm / 1000.0
    S["dimensions_mm"] = {"length": length_mm, "width": width_mm, "height": height_mm, "wheelbase": wheelbase_mm}
    json.dump(S, open(spec, "w"), indent=1)
    report["spec_updated"] = spec
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=save)
        report["saved"] = save
    return report


if __name__ == "__main__":
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--length-mm", type=float, required=True)
    ap.add_argument("--width-mm", type=float, required=True); ap.add_argument("--height-mm", type=float, required=True)
    ap.add_argument("--wheelbase-mm", type=float); ap.add_argument("--name"); ap.add_argument("--save")
    ap.add_argument("--scale-mode", choices=["sheet", "per_view"])
    a = ap.parse_args(argv)
    r = run(a.spec, a.length_mm, a.width_mm, a.height_mm, name=a.name, wheelbase_mm=a.wheelbase_mm, save=a.save,
            scale_mode=a.scale_mode)
    print("@@JSON@@" + json.dumps(r))
