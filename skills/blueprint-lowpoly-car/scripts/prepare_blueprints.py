#!/usr/bin/env python
"""Prepare blueprint views for the blueprint-lowpoly-car workflow (system Python + Pillow, no Blender).

Turns either ONE blueprint sheet (side/top/front/back drawn on one page) or FOUR separate view images
into four cleaned, tightly-cropped, transparent PNGs (line art only) plus `blueprint_spec.json`,
which `setup_blueprints.py` (inside Blender) reads.

Usage
  # 1) Look at the sheet: writes <out>/detect_preview.png with numbered candidate boxes, prints them.
  python prepare_blueprints.py detect  --sheet car.png --out <project>/Blueprints
  # 2) Cut the views (boxes are x0,y0,x1,y1 in sheet pixels; take them from detect or pick by eye):
  python prepare_blueprints.py cut --sheet car.png --out <project>/Blueprints \
         --side 0,0,450,140 --top 0,145,450,345 --front 0,350,225,500 --back 225,350,450,500 \
         [--side-nose left|right] [--top-nose left|right] [--line white|black] [--name 350z]
  # or with four separate files:
  python prepare_blueprints.py cut --side s.png --top t.png --front f.png --back b.png --out ...

Conventions (from the video course): car nose -> -Y.  In the side and top images the nose must be on
the LEFT; pass --side-nose right / --top-nose right and the image is mirrored for you.
The top view must be drawn with the car lying horizontally (nose left/right); pass --top-rotate 90 or
-90 if it is drawn vertically.
Line colour: white lines on transparent (default) read best on Blender's dark grey viewport.
"""
import argparse, json, os, sys
from PIL import Image, ImageDraw, ImageOps
import numpy as np

VIEWS = ("side", "top", "front", "back")


def to_lines(img, thr):
    """RGBA image -> float alpha of 'ink' (dark lines on light paper, or any opaque pixel on transparent)."""
    img = img.convert("RGBA")
    a = np.asarray(img).astype(np.float32) / 255.0
    rgb, alpha = a[..., :3], a[..., 3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    if alpha.min() < 0.99:                 # already transparent: ink = opaque pixels
        # white-on-transparent and black-on-transparent both count
        ink = alpha
    else:                                  # paper: ink = darkness
        ink = np.clip((thr - lum) / max(thr, 1e-3), 0, 1)
        ink = np.clip(ink * 1.6, 0, 1)
    return ink


def bbox_of(ink, frac=0.15, pad=0, open_px=3):
    """bbox of the drawing; a morphological opening drops 1-2 px dimension/extension lines and text"""
    m = ink > frac
    if open_px > 1 and m.sum() > 0:
        im = Image.fromarray(m.astype(np.uint8) * 255)
        from PIL import ImageFilter
        im = im.filter(ImageFilter.MinFilter(open_px)).filter(ImageFilter.MaxFilter(open_px))
        m2 = np.asarray(im) > 0
        if m2.sum() > 0.2 * m.sum():
            m = m2
    ys, xs = np.where(m)
    if len(xs) == 0:
        return None
    return [int(xs.min()) - pad, int(ys.min()) - pad, int(xs.max()) + 1 + pad, int(ys.max()) + 1 + pad]


def _runs(v, gap):
    """indices ranges where v>0, splitting on runs of >=gap zeros"""
    out=[]; start=None; zeros=0
    for i,x in enumerate(v):
        if x>0:
            if start is None: start=i
            zeros=0; last=i
        elif start is not None:
            zeros+=1
            if zeros>=gap: out.append((start,last+1)); start=None
    if start is not None: out.append((start,last+1))
    return out


def xy_cut(m, x0, y0, gap, depth=0):
    """recursive XY-cut of a boolean ink mask -> list of boxes"""
    rows=_runs(m.sum(1), gap); cols=_runs(m.sum(0), gap)
    if depth>6 or (len(rows)<=1 and len(cols)<=1):
        if not rows or not cols: return []
        return [[x0+cols[0][0], y0+rows[0][0], x0+cols[-1][1], y0+rows[-1][1]]]
    boxes=[]
    if len(rows)>1:
        for a,b in rows: boxes+=xy_cut(m[a:b], x0, y0+a, gap, depth+1)
    else:
        for a,b in cols: boxes+=xy_cut(m[:, a:b], x0+a, y0, gap, depth+1)
    return boxes


def detect(sheet, out, thr):
    img = Image.open(sheet)
    ink = to_lines(img, thr)
    m = ink > 0.15
    H, W = m.shape
    gap = max(2, int(0.006 * max(H, W)))
    boxes = [b for b in xy_cut(m, 0, 0, gap) if (b[2]-b[0])*(b[3]-b[1]) > 0.01*H*W]
    boxes.sort(key=lambda b: (b[1] // max(1, H // 20), b[0]))
    prev = img.convert("RGBA"); bg = Image.new("RGBA", prev.size, (90, 90, 90, 255))
    prev = Image.alpha_composite(bg, prev).convert("RGB"); d = ImageDraw.Draw(prev)
    for i, b in enumerate(boxes):
        d.rectangle(b, outline=(255, 0, 0), width=2); d.text((b[0] + 4, b[1] + 4), str(i), fill=(255, 0, 0))
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, "detect_preview.png"); prev.save(p)
    hint = ("Typical sheet: widest+flattest box = side, widest+taller = top, two smaller boxes at the bottom "
            "= front (headlights/grille) and back (tail lights/plate). Small stray boxes = labels/mirrors split off; "
            "merge them into the view box by hand. Confirm by LOOKING at detect_preview.png.")
    print(json.dumps({"sheet_size": [img.width, img.height], "boxes": boxes, "preview": p, "hint": hint}, indent=1))


def clean_view(img, thr, line, pad):
    ink = to_lines(img, thr)
    rgb_src = np.asarray(img.convert("RGB"))
    bb = bbox_of(ink)
    if bb is None:
        raise SystemExit("no line art found in a view; check the box / threshold")
    x0, y0, x1, y1 = bb
    ink = np.pad(ink[y0:y1, x0:x1], pad)   # tight crop + transparent margin
    rgba = np.zeros(ink.shape + (4,), np.uint8)
    if line == "color":     # coloured / filled blueprints: keep the drawing's colours, paper -> transparent
        rgba[..., :3] = np.pad(rgb_src[y0:y1, x0:x1], ((pad, pad), (pad, pad), (0, 0)), constant_values=255)
    else:
        rgba[..., :3] = 255 if line == "white" else 0
    rgba[..., 3] = (ink * 255).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    car_bb = bbox_of(ink)            # tight car bbox inside the padded crop
    # blank everything outside the car bbox (dimension lines, labels that survived the crop)
    keep = np.zeros_like(ink); keep[car_bb[1]:car_bb[3], car_bb[0]:car_bb[2]] = 1
    rgba[..., 3] = (ink * keep * 255).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    return out, car_bb


def cut(a):
    os.makedirs(a.out, exist_ok=True)
    sheet = Image.open(a.sheet) if a.sheet else None
    spec = {"name": a.name, "line": a.line, "from_sheet": bool(a.sheet), "views": {}}
    for v in VIEWS:
        val = getattr(a, v)
        if not val:
            print(f"warning: no {v} view given", file=sys.stderr); continue
        if sheet is not None and "," in val:
            box = [int(float(t)) for t in val.split(",")]
            img = sheet.crop(box)
        else:
            img = Image.open(val)
        if v == "top" and a.top_rotate:
            rgba = img.convert("RGBA")
            transparent = np.asarray(rgba)[..., 3].min() < 250
            img = rgba.rotate(a.top_rotate, expand=True,
                              fillcolor=(255, 255, 255, 0) if transparent else (255, 255, 255, 255))
        if (v == "side" and a.side_nose == "right") or (v == "top" and a.top_nose == "right"):
            img = ImageOps.mirror(img.convert("RGBA"))
        out, bb = clean_view(img, a.threshold, a.line, a.pad)
        fn = f"{a.name}_{v}.png"; out.save(os.path.join(a.out, fn))
        spec["views"][v] = {"file": os.path.abspath(os.path.join(a.out, fn)).replace("\\", "/"),
                            "size_px": [out.width, out.height], "car_bbox_px": bb}
    p = os.path.join(a.out, "blueprint_spec.json")
    json.dump(spec, open(p, "w"), indent=1)
    print(json.dumps({"spec": p, **spec}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect"); d.add_argument("--sheet", required=True); d.add_argument("--out", required=True)
    d.add_argument("--threshold", type=float, default=0.8)
    c = sub.add_parser("cut")
    c.add_argument("--sheet"); c.add_argument("--out", required=True); c.add_argument("--name", default="car")
    for v in VIEWS:
        c.add_argument(f"--{v}", help="x0,y0,x1,y1 box on --sheet, or a path to a separate image")
    c.add_argument("--side-nose", choices=["left", "right"], default="left")
    c.add_argument("--top-nose", choices=["left", "right"], default="left")
    c.add_argument("--top-rotate", type=int, default=0, help="degrees CCW if the top view is drawn vertically")
    c.add_argument("--line", choices=["white", "black", "color"], default="white",
                   help="color = keep the drawing's colours (filled/coloured blueprints like the-blueprints.com)")
    c.add_argument("--threshold", type=float, default=0.8, help="paper luminance above which a pixel is background")
    c.add_argument("--pad", type=int, default=6)
    a = ap.parse_args()
    if a.cmd == "detect":
        detect(a.sheet, a.out, a.threshold)
    else:
        cut(a)


if __name__ == "__main__":
    main()
