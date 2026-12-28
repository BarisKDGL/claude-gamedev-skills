#!/usr/bin/env python
"""Read world coordinates off the placed blueprints (system Python + Pillow; no Blender needed).

The course places every vertex BY EYE on the blueprint line in an ortho view. Claude has no mouse, so it
reads coordinates from gridded blueprint images instead and then types them into bmesh code.
Needs blueprint_spec.json AFTER setup_blueprints.py ran (it adds the pixel->world mapping).

Commands
  grid     gridded, labelled image per view (or a zoomed world region) to read coordinates by eye
           python blueprint_tools.py grid --spec S --view side [--region -2.2,-1.0,0,1.0] [--step 0.05] [--px-per-m 600]
  px2w     pixel (in the view PNG) -> world xyz
           python blueprint_tools.py px2w --spec S --view side --px 120,45 [--px 300,60 ...]
  profile  outermost silhouette samples in world metres (the course rule: the outermost vertex of a curve
           sits exactly ON the outline) -> CSV + printed table
           python blueprint_tools.py profile --spec S --view side --step 0.05
             side : per Y -> Z_top (roof/bonnet/boot line) and Z_bottom (sill/bumper; wheels excluded where possible)
             top  : per Y -> X_max half-width (includes mirrors; ignore mirror Y range)
             front/back : per Z -> X_max half-width at that height
  overlay  put a Blender render (from check_views.py) over the blueprint -> used by check_views itself
"""
import argparse, csv, json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np

AX = "XYZ"


class View:
    def __init__(self, spec, view):
        S = json.load(open(spec))
        if view not in S["views"]:
            raise SystemExit(f"view {view} not in spec")
        self.vd = vd = S["views"][view]
        if "world" not in vd:
            raise SystemExit("spec has no 'world' mapping - run setup_blueprints.py in Blender first")
        self.view = view
        self.W, self.H = vd["size_px"]
        self.M = np.array(vd["world"]["matrix_world"], float)
        self.ex, self.ey = vd["world"]["extent"]
        self.file = vd["file"]
        o = self.w(0, 0); du = self.w(1, 0) - o; dv = self.w(0, 1) - o
        self.ua = int(np.argmax(np.abs(du))); self.va = int(np.argmax(np.abs(dv)))   # world axis per pixel axis
        self.o, self.du, self.dv = o, du[self.ua], dv[self.va]

    def w(self, u, v):
        loc = np.array([(u / self.W - 0.5) * self.ex, (0.5 - v / self.H) * self.ey, 0.0, 1.0])
        return (self.M @ loc)[:3]

    def to_px(self, a, b):
        """world coordinate along (ua, va) -> pixel"""
        return (a - self.o[self.ua]) / self.du, (b - self.o[self.va]) / self.dv

    def ink(self, thr=0.12):
        a = np.asarray(Image.open(self.file).convert("RGBA"))[..., 3].astype(float) / 255
        return a > thr


def _font(sz):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def grid(a):
    V = View(a.spec, a.view)
    img = Image.open(V.file).convert("RGBA")
    # world range covered by the image
    u_lo, u_hi = sorted([V.o[V.ua], V.o[V.ua] + V.du * V.W]); v_lo, v_hi = sorted([V.o[V.va], V.o[V.va] + V.dv * V.H])
    if a.region:
        r = [float(t) for t in a.region.split(",")]
        u_lo, u_hi, v_lo, v_hi = r
    p0 = V.to_px(u_lo, v_lo); p1 = V.to_px(u_hi, v_hi)
    box = [min(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[0], p1[0]), max(p0[1], p1[1])]
    crop = img.crop([int(math.floor(box[0])), int(math.floor(box[1])), int(math.ceil(box[2])), int(math.ceil(box[3]))])
    span = abs(u_hi - u_lo)
    scale = max(1.0, a.px_per_m * span / max(1, crop.width))
    big = crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.LANCZOS)
    bg = Image.new("RGBA", big.size, (40, 40, 40, 255))
    if json.load(open(a.spec)).get("line") == "color":   # coloured blueprint: keep its colours
        out = Image.alpha_composite(bg, big).convert("RGB")
    else:                                                 # line art: recolour ink white on dark
        alpha = np.asarray(big)[..., 3]
        ink = np.zeros(big.size[::-1] + (4,), np.uint8); ink[..., :3] = 235; ink[..., 3] = alpha
        out = Image.alpha_composite(bg, Image.fromarray(ink)).convert("RGB")
    d = ImageDraw.Draw(out); f = _font(max(10, int(11 + scale)))
    ox, oy = int(math.floor(box[0])), int(math.floor(box[1]))
    step = a.step

    def gx(val):  # world along ua -> output x
        return (V.to_px(val, 0)[0] - ox) * scale

    def gy(val):
        return (V.to_px(0, val)[1] - oy) * scale

    px_step = abs(gx(step) - gx(0))
    every = 2
    while px_step * every < 75:
        every *= 2
    for k in range(int(math.floor(u_lo / step)), int(math.ceil(u_hi / step)) + 1):
        val = k * step; x = gx(val)
        major = k % every == 0
        col = (255, 80, 80) if abs(val) < 1e-9 else ((90, 160, 255) if major else (70, 100, 150))
        d.line([(x, 0), (x, out.height)], fill=col, width=1)
        if major:
            t = f"{AX[V.ua]}{val:+.2f}"; bb = d.textbbox((x + 2, 2), t, font=f)
            d.rectangle(bb, fill=(0, 0, 0)); d.text((x + 2, 2), t, fill=(140, 200, 255), font=f)
    for k in range(int(math.floor(v_lo / step)), int(math.ceil(v_hi / step)) + 1):
        val = k * step; y = gy(val)
        major = k % 2 == 0
        col = (255, 80, 80) if abs(val) < 1e-9 else ((90, 255, 160) if major else (70, 150, 100))
        d.line([(0, y), (out.width, y)], fill=col, width=1)
        if major:
            t = f"{AX[V.va]}{val:+.2f}"; bb = d.textbbox((2, y + 1), t, font=f)
            d.rectangle(bb, fill=(0, 0, 0)); d.text((2, y + 1), t, fill=(140, 255, 200), font=f)
    os.makedirs(a.out or os.path.dirname(V.file), exist_ok=True)
    fn = os.path.join(a.out or os.path.dirname(V.file),
                      f"grid_{a.view}" + (f"_{a.region.replace(',', '_')}" if a.region else "") + ".png")
    out.save(fn)
    print(json.dumps({"image": fn, "horizontal_axis": AX[V.ua], "vertical_axis": AX[V.va], "step_m": step,
                      "range": [u_lo, u_hi, v_lo, v_hi],
                      "read_me": "red line = 0. Bright lines are labelled. Read a point as (horizontal, vertical) world metres; "
                                 "the third axis comes from another view."}, indent=1))


def px2w(a):
    V = View(a.spec, a.view)
    res = []
    for p in a.px:
        u, v = [float(t) for t in p.split(",")]
        res.append({"px": [u, v], "world": [round(float(c), 4) for c in V.w(u, v)]})
    print(json.dumps(res, indent=1))


def profile(a):
    V = View(a.spec, a.view); m = V.ink()
    H, W = m.shape
    rows = []
    if a.view in ("side", "top"):
        lo = min(V.o[V.ua], V.o[V.ua] + V.du * W); hi = max(V.o[V.ua], V.o[V.ua] + V.du * W)
        for k in range(int(math.ceil(lo / a.step)), int(math.floor(hi / a.step)) + 1):
            val = k * a.step; u = int(round(V.to_px(val, 0)[0]))
            if not 0 <= u < W:
                continue
            col = np.where(m[:, u])[0]
            if len(col) == 0:
                continue
            wa = V.w(u, col.min()); wb = V.w(u, col.max())
            if a.view == "side":
                rows.append({"Y": round(val, 3), "Z_top": round(float(wa[2]), 4), "Z_bottom": round(float(wb[2]), 4)})
            else:
                xs = sorted([wa[0], wb[0]])
                rows.append({"Y": round(val, 3), "X_max": round(float((xs[1] - xs[0]) / 2), 4),
                             "X_centre": round(float((xs[1] + xs[0]) / 2), 4)})
    else:
        lo = min(V.o[V.va], V.o[V.va] + V.dv * H); hi = max(V.o[V.va], V.o[V.va] + V.dv * H)
        for k in range(int(math.ceil(lo / a.step)), int(math.floor(hi / a.step)) + 1):
            val = k * a.step; v = int(round(V.to_px(0, val)[1]))
            if not 0 <= v < H:
                continue
            row = np.where(m[v, :])[0]
            if len(row) == 0:
                continue
            xa = V.w(row.min(), v)[0]; xb = V.w(row.max(), v)[0]
            rows.append({"Z": round(val, 3), "X_max": round(float(abs(xb - xa) / 2), 4),
                         "X_centre": round(float((xa + xb) / 2), 4)})
    # flag samples that jump away from their neighbours (mirrors, antennae, faint/broken outline)
    keys = [k for k in rows[0] if k in ("Z_top", "Z_bottom", "X_max")]
    for k in keys:
        vals = [r[k] for r in rows]
        for i, r in enumerate(rows):
            nb = sorted(vals[max(0, i - 2):i] + vals[i + 1:i + 3])
            if len(nb) >= 2:
                med = nb[len(nb) // 2]
                if abs(vals[i] - med) > a.tol:
                    r.setdefault("suspect", []).append(k)
    for r in rows:
        if "suspect" in r:
            r["suspect"] = "+".join(r["suspect"])
    fields = list(dict.fromkeys(k for r in rows for k in r))
    fn = os.path.join(a.out or os.path.dirname(V.file), f"profile_{a.view}.csv")
    with open(fn, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(json.dumps({"csv": fn, "note": "outermost ink only: mirrors, wheels, antennae and labels pollute it; "
                      "use it for the silhouette, read inner feature lines from the grid image. Rows marked 'suspect' jump "
                      "away from their neighbours: verify them on the grid image before using", "rows": rows}))


# ---------------------------------------------------------------- line tracing (vectorise the drawn lines)
def _thin(m):
    """Zhang-Suen thinning (numpy) -> 1 px skeleton"""
    m = m.copy().astype(np.uint8)
    while True:
        changed = False
        for step in (0, 1):
            P = np.pad(m, 1)
            n = [P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:], P[2:, 2:], P[2:, 1:-1], P[2:, :-2], P[1:-1, :-2], P[:-2, :-2]]
            B = sum(n)
            A = sum(((n[i] == 0) & (n[(i + 1) % 8] == 1)).astype(np.uint8) for i in range(8))
            if step == 0:
                c = (n[0] * n[2] * n[4] == 0) & (n[2] * n[4] * n[6] == 0)
            else:
                c = (n[0] * n[2] * n[6] == 0) & (n[0] * n[4] * n[6] == 0)
            rm = (m == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any():
                m[rm] = 0; changed = True
        if not changed:
            return m


def _segments(sk):
    """split a skeleton into polylines between endpoints/junctions"""
    H, W = sk.shape
    nb = lambda y, x: [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                       if (dy or dx) and 0 <= y + dy < H and 0 <= x + dx < W and sk[y + dy, x + dx]]
    deg = {(y, x): len(nb(y, x)) for y, x in zip(*np.nonzero(sk))}
    nodes = {p for p, d in deg.items() if d != 2}
    seen = set(); segs = []
    def walk(a, b):
        path = [a, b]; prev, cur = a, b
        while cur not in nodes:
            nxt = [q for q in nb(*cur) if q != prev and (min(cur, q), max(cur, q)) not in seen]
            if not nxt:
                break
            seen.add((min(cur, nxt[0]), max(cur, nxt[0])))
            prev, cur = cur, nxt[0]; path.append(cur)
        return path
    for a in nodes:
        for b in nb(*a):
            e = (min(a, b), max(a, b))
            if e in seen:
                continue
            seen.add(e); segs.append(walk(a, b))
    for p in deg:                     # closed loops without nodes
        if p not in nodes and not any(p in s for s in segs[-1:]):
            pass
    return segs


def _simplify(pts, tol):
    """Douglas-Peucker on (u,v) points"""
    if len(pts) < 3:
        return pts
    a, b = np.array(pts[0], float), np.array(pts[-1], float)
    d = b - a; L = np.hypot(*d) or 1e-9
    dist = [abs(d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0])) / L for p in pts]
    i = int(np.argmax(dist))
    if dist[i] > tol:
        return _simplify(pts[:i + 1], tol)[:-1] + _simplify(pts[i:], tol)
    return [pts[0], pts[-1]]


def lines(a):
    """Vectorise the drawn lines of one view: dark outline pixels -> skeleton -> numbered polylines (world metres).
    Writes lines_<view>.png (each segment coloured + its id) and lines_<view>.json. Pick ids per feature line."""
    V = View(a.spec, a.view)
    img = Image.open(V.file).convert("RGBA")
    up = a.upscale
    big = img.resize((img.width * up, img.height * up), Image.BICUBIC)
    arr = np.asarray(big).astype(float) / 255
    lum = arr[..., :3] @ np.array([0.299, 0.587, 0.114]); alpha = arr[..., 3]
    # drawn lines = clearly darker than their neighbourhood (works on coloured fills and on line art)
    from scipy import ndimage
    local = ndimage.uniform_filter(lum, size=5 * up)
    ink = (alpha > 0.5) & ((lum < local - a.contrast) | (lum < a.dark))
    if json.load(open(a.spec)).get("line") != "color":
        ink = alpha > 0.35
    ink = ndimage.binary_closing(ink, iterations=1)
    sk = _thin(ink)
    segs = [s for s in _segments(sk) if len(s) >= a.min_len * up]
    out = []
    for k, s in enumerate(segs):
        uv = [(x / up, y / up) for y, x in s]
        simp = _simplify(uv, a.tol)
        out.append({"id": k, "px": [[round(u, 2), round(v, 2)] for u, v in simp],
                    "world": [[round(float(c), 4) for c in V.w(u, v)] for u, v in simp],
                    "len_px": len(s) / up})
    # picture: dark background, faint blueprint, each segment coloured + id
    sc = a.scale
    base = img.resize((img.width * sc, img.height * sc), Image.LANCZOS)
    bg = Image.new("RGBA", base.size, (25, 25, 25, 255))
    pic = Image.alpha_composite(bg, Image.blend(Image.new("RGBA", base.size, (25, 25, 25, 255)), base, 0.35)).convert("RGB")
    d = ImageDraw.Draw(pic); f = _font(11)
    rng = np.random.default_rng(3)
    for o in out:
        col = tuple(int(c) for c in rng.integers(90, 256, 3))
        pts = [(u * sc, v * sc) for u, v in o["px"]]
        d.line(pts, fill=col, width=2)
        mid = pts[len(pts) // 2]
        d.text((mid[0] + 2, mid[1] - 6), str(o["id"]), fill=col, font=f)
    od = a.out or os.path.dirname(V.file)
    fn = os.path.join(od, f"lines_{a.view}.png"); pic.save(fn)
    jn = os.path.join(od, f"lines_{a.view}.json"); json.dump(out, open(jn, "w"))
    print(json.dumps({"image": fn, "json": jn, "segments": len(out), "axes": [AX[V.ua], AX[V.va]],
                      "read_me": "LOOK at the image, note the ids that make up each feature line; world coords are in the json"}))


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid"); g.add_argument("--spec", required=True); g.add_argument("--view", required=True)
    g.add_argument("--region", help="u_lo,u_hi,v_lo,v_hi in world metres (horizontal axis first); write --region=-2.3,-0.9,0,1 when it starts with a minus")
    g.add_argument("--step", type=float, default=0.05); g.add_argument("--px-per-m", type=float, default=400)
    g.add_argument("--out")
    p = sub.add_parser("px2w"); p.add_argument("--spec", required=True); p.add_argument("--view", required=True)
    p.add_argument("--px", action="append", required=True)
    r = sub.add_parser("profile"); r.add_argument("--spec", required=True); r.add_argument("--view", required=True)
    r.add_argument("--step", type=float, default=0.05); r.add_argument("--out")
    r.add_argument("--tol", type=float, default=0.04, help="metres; deviation from neighbour median flagged as suspect")
    l = sub.add_parser("lines"); l.add_argument("--spec", required=True); l.add_argument("--view", required=True)
    l.add_argument("--upscale", type=int, default=3); l.add_argument("--scale", type=int, default=5)
    l.add_argument("--contrast", type=float, default=0.10); l.add_argument("--dark", type=float, default=0.28)
    l.add_argument("--min-len", type=float, default=6); l.add_argument("--tol", type=float, default=0.6)
    l.add_argument("--out")
    a = ap.parse_args()
    {"grid": grid, "px2w": px2w, "profile": profile, "lines": lines}[a.cmd](a)


if __name__ == "__main__":
    main()
