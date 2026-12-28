"""lpc - low-poly-car helpers: the course's hand operations as bmesh calls (Blender 4.2+ / 5.x).

Claude cannot drag vertices, so every move from the videos maps to a call here. All functions work in
OBJECT mode on ob.data via bmesh (safe headless and over MCP). Coordinates are world metres; objects are
kept at identity transform (location 0, rotation 0, scale 1), as in the course, so local == world.
Only the REAL half is modelled: x >= 0 (the Mirror modifier, X axis, creates the -X half). Centre-line
verts sit exactly on x = 0 (clipping).

  import sys; sys.path.insert(0, r"<skill>/scripts"); import importlib, lpc; importlib.reload(lpc)
  ob = lpc.new_cage("Vert")                                   # mesh + Mirror X, clip, merge 0.001
  a = lpc.add_line(ob, [(0.62,-1.86,0.66), (0.66,-1.6,0.70), (0.68,-1.2,0.74)])   # edge chain, returns vert ids
  b = lpc.add_line(ob, [a[0], (0.0,-2.05,0.60)])               # ints = existing verts (joins lines)
  lpc.cut(ob, a[1], a[2], t=0.5)                               # Ctrl+R / subdivide one edge -> new vert id
  lpc.face(ob, [i, j, k, l])                                   # F on 4 verts
  lpc.grid_fill(ob, loop_ids, span=4)                          # F3 Grid Fill on a closed boundary loop
  lpc.relax(ob, chain_ids, iterations=3)                       # LoopTools Space+Relax (ends fixed)
  print(lpc.info(ob))                                          # counts, quads, open edges, centre checks

Every function returns plain data; nothing prints. Re-import in each MCP call.
"""
import math
import bpy, bmesh
from mathutils import Vector

MERGE = 0.001


# ---------------------------------------------------------------- objects
def new_cage(name="Vert", collection=None, clipping=True):
    """Part 2: the whole body starts as ONE mesh object with a Mirror modifier (X, clipping, merge 0.001)."""
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    (bpy.data.collections.get(collection) if collection else bpy.context.scene.collection).objects.link(ob)
    add_mirror(ob, clipping=clipping)
    return ob


def add_mirror(ob, clipping=True, mirror_object=None):
    m = ob.modifiers.get("Mirror") or ob.modifiers.new("Mirror", "MIRROR")
    m.use_axis = (True, False, False); m.use_clip = clipping; m.use_mirror_merge = True
    m.merge_threshold = MERGE
    if mirror_object is not None:
        m.mirror_object = bpy.data.objects[mirror_object] if isinstance(mirror_object, str) else mirror_object
    # Mirror must stay first (above Subdivision/Solidify/Bevel) or the centre pinches (Part 16)
    while ob.modifiers.find(m.name) > 0:
        bpy.context.view_layer.objects.active = ob
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_move_up(modifier=m.name)
    return m.name


class _BM:
    def __init__(self, ob):
        self.ob = ob
    def __enter__(self):
        if self.ob.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        self.bm = bmesh.new(); self.bm.from_mesh(self.ob.data)
        self.bm.verts.ensure_lookup_table(); self.bm.edges.ensure_lookup_table(); self.bm.faces.ensure_lookup_table()
        return self.bm
    def __exit__(self, et, ev, tb):
        if et is None:
            self.bm.normal_update(); self.bm.to_mesh(self.ob.data); self.ob.data.update()
        self.bm.free()


def _v(bm, p):
    """int -> existing vert, tuple -> new vert (x clamped to >= 0, x below 1 mm snapped to 0 = clipping)"""
    if isinstance(p, int):
        return bm.verts[p]
    x, y, z = p
    if abs(x) < MERGE:
        x = 0.0
    if x < 0:
        raise ValueError(f"vertex {p} is on the mirrored (-X) side; model the +X half only")
    return bm.verts.new((x, y, z))


# ---------------------------------------------------------------- cage building (Parts 2-3)
def add_line(ob, pts, closed=False):
    """Extrude-along-the-line equivalent: chain of verts joined by edges (no faces). ints reuse verts."""
    with _BM(ob) as bm:
        vs = [_v(bm, p) for p in pts]
        bm.verts.index_update(); bm.verts.ensure_lookup_table()
        for a, b in zip(vs, vs[1:] + ([vs[0]] if closed else [])):
            if a is not b and bm.edges.get((a, b)) is None:
                bm.edges.new((a, b))
        bm.verts.index_update()
        return [v.index for v in vs]


def add_verts(ob, pts):
    """Shift+D-style free verts (not connected)."""
    with _BM(ob) as bm:
        vs = [_v(bm, p) for p in pts]; bm.verts.index_update()
        return [v.index for v in vs]


def connect(ob, a, b):
    """Edge between two existing verts (J / F on two verts, no face)."""
    with _BM(ob) as bm:
        va, vb = bm.verts[a], bm.verts[b]
        if bm.edges.get((va, vb)) is None:
            bm.edges.new((va, vb))
    return [a, b]


def cut(ob, a, b, t=0.5):
    """Split ONE edge a-b at fraction t from a (cage stage: insert a point on a line). Returns new vert id.
    Use instead of extruding where an edge already exists (Part 3 rule)."""
    with _BM(ob) as bm:
        va, vb = bm.verts[a], bm.verts[b]
        e = bm.edges.get((va, vb))
        if e is None:
            raise ValueError(f"no edge {a}-{b}")
        ne, nv = bmesh.utils.edge_split(e, va, t)
        nv.co = va.co.lerp(vb.co, t)
        bm.verts.index_update()
        return nv.index


def loop_cut(ob, a, b, t=0.5):
    """Ctrl+R + G G slide: cut the whole edge RING that crosses edge a-b (walks through quads until a
    boundary / non-quad / back to start). t = slide position measured from the `a` side.
    Returns the new vert ids in ring order."""
    with _BM(ob) as bm:
        e0 = bm.edges.get((bm.verts[a], bm.verts[b]))
        if e0 is None:
            raise ValueError(f"no edge {a}-{b}")
        ring = [(e0, bm.verts[a])]
        seen = {e0}
        for direction in (0, 1):
            e, side = e0, bm.verts[a]
            faces = list(e.link_faces)
            if direction >= len(faces):
                continue
            f = faces[direction]
            while f is not None and len(f.verts) == 4:
                loops = list(f.loops)
                li = [l for l in loops if l.edge is e][0]
                opp = li.link_loop_next.link_loop_next
                # vertex on opp that is adjacent (in this face) to `side`
                if li.vert is side:
                    nside = opp.link_loop_next.vert
                else:
                    nside = opp.vert
                e = opp.edge
                if e in seen:
                    break
                seen.add(e)
                if direction == 0:
                    ring.append((e, nside))
                else:
                    ring.insert(0, (e, nside))
                side = nside
                nf = [x for x in e.link_faces if x is not f]
                f = nf[0] if nf else None
        pairs = [(ed, s_.co.copy(), ed.other_vert(s_).co.copy()) for ed, s_ in ring]
        res = bmesh.ops.subdivide_edges(bm, edges=[p[0] for p in pairs], cuts=1, use_grid_fill=False)
        newv = [g for g in res["geom_inner"] if isinstance(g, bmesh.types.BMVert)]
        out = []
        for _, sa, sb in pairs:
            # the new vert lies between sa and sb
            mid = (sa + sb) / 2
            nv = min(newv, key=lambda v: (v.co - mid).length)
            nv.co = sa.lerp(sb, t)
            if abs(nv.co.x) < MERGE:
                nv.co.x = 0.0
            out.append(nv)
        bm.verts.index_update()
        return [v.index for v in out]


def move(ob, ids, xyz=None, delta=None, axis=None):
    """G with axis lock. xyz: set absolute (None components untouched), delta: offset."""
    with _BM(ob) as bm:
        for i in ids:
            v = bm.verts[i]
            if xyz is not None:
                for k in range(3):
                    if xyz[k] is not None:
                        v.co[k] = xyz[k]
            if delta is not None:
                v.co += Vector(delta)
            if v.co.x < MERGE:
                v.co.x = max(0.0, v.co.x) if v.co.x > -MERGE else v.co.x
    return ids


def level(ob, ids, axis, value=None, ref=None):
    """S <axis> 0 (optionally to the Active Element `ref` vertex)."""
    k = "xyz".index(axis.lower())
    with _BM(ob) as bm:
        if ref is not None:
            value = bm.verts[ref].co[k]
        if value is None:
            value = sum(bm.verts[i].co[k] for i in ids) / len(ids)
        for i in ids:
            bm.verts[i].co[k] = value
    return value


def merge_at_last(ob, ids):
    """M > At Last: every vert in ids merged onto ids[-1]."""
    with _BM(ob) as bm:
        tgt = bm.verts[ids[-1]]
        co = tgt.co.copy()
        bmesh.ops.pointmerge(bm, verts=[bm.verts[i] for i in ids], merge_co=co)
        bm.verts.index_update()
    return nearest(ob, tuple(co))[0]


def merge_by_distance(ob, dist=MERGE):
    with _BM(ob) as bm:
        n = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
        return n - len(bm.verts)


def snap_centre(ob, eps=0.004):
    """Clipping fix (Part 3): verts within eps of X=0 go exactly to 0."""
    n = 0
    with _BM(ob) as bm:
        for v in bm.verts:
            if abs(v.co.x) < eps and v.co.x != 0.0:
                v.co.x = 0.0; n += 1
    return n


def relax(ob, chain, iterations=3, space=True):
    """LoopTools Space then Relax on an open chain of vert ids; first/last stay fixed."""
    with _BM(ob) as bm:
        vs = [bm.verts[i] for i in chain]
        for _ in range(iterations):
            if space:   # even spacing along the polyline
                pts = [v.co.copy() for v in vs]
                seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
                total = sum(seg)
                if total == 0:
                    break
                for j in range(1, len(vs) - 1):
                    d = total * j / (len(vs) - 1); acc = 0
                    for i, s in enumerate(seg):
                        if acc + s >= d:
                            f = (d - acc) / s if s else 0
                            vs[j].co = pts[i].lerp(pts[i + 1], f); break
                        acc += s
            pts = [v.co.copy() for v in vs]
            for j in range(1, len(vs) - 1):
                vs[j].co = pts[j] * 0.5 + (pts[j - 1] + pts[j + 1]) * 0.25
            for v in vs:
                if abs(v.co.x) < MERGE:
                    v.co.x = 0.0
    return chain


# ---------------------------------------------------------------- filling (Parts 4-5)
def face(ob, ids):
    """F on 3-4 (rarely more) verts. Returns face index. Quads only in the final mesh."""
    with _BM(ob) as bm:
        vs = [bm.verts[i] for i in ids]
        f = bm.faces.get(vs) or bm.faces.new(vs)
        bm.faces.index_update()
        return f.index


def strip(ob, rail_a, rail_b):
    """Fill between two rails with equal vertex counts (arch bands, sill, beltline): F F F ..."""
    if len(rail_a) != len(rail_b):
        raise ValueError(f"rails differ: {len(rail_a)} vs {len(rail_b)} - add a cut() or dissolve a vert first")
    out = []
    for i in range(len(rail_a) - 1):
        out.append(face(ob, [rail_a[i], rail_a[i + 1], rail_b[i + 1], rail_b[i]]))
    return out


def grid_fill(ob, loop, span=None, offset=0):
    """F3 Grid Fill on a closed boundary loop (vert ids in order) using Blender's own operator.
    span = segments along one side (None = auto); offset rotates the start corner (his fix when it
    errors: 'start from a different corner'). Opposite sides need equal vertex counts."""
    with _BM(ob) as bm:   # make sure the boundary edges exist
        vs = [bm.verts[i] for i in loop]
        for x, y in zip(vs, vs[1:] + vs[:1]):
            if bm.edges.get((x, y)) is None:
                bm.edges.new((x, y))
    before = len(ob.data.polygons)
    view_layer = bpy.context.view_layer
    prev_active = view_layer.objects.active
    for o in view_layer.objects:
        o.select_set(o is ob)
    view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        bm = bmesh.from_edit_mesh(ob.data); bm.verts.ensure_lookup_table()
        for g in list(bm.verts) + list(bm.edges) + list(bm.faces):
            g.select = False
        ids = set(loop)
        for e in bm.edges:
            if e.verts[0].index in ids and e.verts[1].index in ids:
                # only boundary-loop edges: consecutive in `loop`
                i0, i1 = loop.index(e.verts[0].index), loop.index(e.verts[1].index)
                if abs(i0 - i1) in (1, len(loop) - 1):
                    e.select = True
        for i in loop:
            bm.verts[i].select = True
        bmesh.update_edit_mesh(ob.data)
        kw = {"offset": offset}
        if span:
            kw["span"] = span
        res = bpy.ops.mesh.fill_grid(**kw)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        view_layer.objects.active = prev_active
    new = len(ob.data.polygons) - before
    if res != {"FINISHED"} or new == 0:
        raise RuntimeError("grid fill failed: check equal counts on opposite sides, try offset=1..n, or fill by "
                           "hand with strip()/face() (Part 4 fallback order)")
    return list(range(before, len(ob.data.polygons)))


def fill_ngon_then_quads_hint():
    return ("Part 5 method: F the hole boundary into one n-gon, knife the detail (8 sides per slot), "
            "delete detail faces, then connect with J so every face is 4-sided; add a cut where a 3/5-gon appears.")


def recalc_normals(ob):
    """A > Shift+N (Recalculate Outside). Run after every fill / join / mirror / spin."""
    with _BM(ob) as bm:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return True


def flip(ob, face_ids):
    with _BM(ob) as bm:
        for i in face_ids:
            bm.faces[i].normal_flip()
    return face_ids


# ---------------------------------------------------------------- details (Parts 5-6)
def extrude_loop(ob, loop, offset=(0, 0, 0), scale=1.0, cap=False, individual=False):
    """E along an axis then S: recesses, vents, handles, plate recess, lights, arch lips.
    loop = ordered boundary vert ids. Returns new loop ids (same order)."""
    with _BM(ob) as bm:
        vs = [bm.verts[i] for i in loop]
        edges = [bm.edges.get((a, b)) for a, b in zip(vs, vs[1:] + vs[:1])]
        edges = [e for e in edges if e]
        res = bmesh.ops.extrude_edge_only(bm, edges=edges)
        newv = [g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)]
        # map old->new by the connecting edge
        mapping = {}
        for nv in newv:
            for e in nv.link_edges:
                o = e.other_vert(nv)
                if o in vs:
                    mapping[o] = nv
        out = [mapping[v] for v in vs if v in mapping]
        c = sum((v.co for v in out), Vector()) / len(out)
        for v in out:
            v.co = c + (v.co - c) * scale + Vector(offset)
            if abs(v.co.x) < MERGE:
                v.co.x = 0.0
        if cap:
            bm.faces.new(out)
        bm.verts.index_update()
        return [v.index for v in out]


def inset_faces(ob, face_ids, thickness, depth=0.0, boundary=True):
    """I (Inset). Part 16 'usual trick': all faces, boundary on, ~0.0055-0.01 m -> support loop."""
    with _BM(ob) as bm:
        fs = [bm.faces[i] for i in face_ids]
        bmesh.ops.inset_region(bm, faces=fs, thickness=thickness, depth=depth, use_boundary=boundary,
                               use_even_offset=True)
    return True


def separate(ob, face_ids, name, keep_modifiers=True):
    """Shift+D > P (Selection): copy faces to a new object (original stays, like his glass/handle copies)."""
    with _BM(ob) as bm:
        keep = set(face_ids)
        nb = bm.copy()
    nb.faces.ensure_lookup_table()
    bmesh.ops.delete(nb, geom=[f for f in nb.faces if f.index not in keep], context="FACES")
    me = bpy.data.meshes.new(name); nb.to_mesh(me); nb.free()
    for m in ob.data.materials:
        me.materials.append(m)
    no = bpy.data.objects.new(name, me); no.matrix_world = ob.matrix_world
    for c in ob.users_collection:
        c.objects.link(no)
    if keep_modifiers:
        for m in ob.modifiers:
            nm = no.modifiers.new(m.name, m.type)
            for p in ("use_axis", "use_clip", "use_mirror_merge", "merge_threshold", "mirror_object"):
                if hasattr(m, p):
                    setattr(nm, p, getattr(m, p))
    return no.name


def delete_faces(ob, face_ids):
    with _BM(ob) as bm:
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in face_ids], context="FACES_ONLY")
    return True


# ---------------------------------------------------------------- shading (Part 5)
def mark_sharp(ob, pairs, sharp=True):
    """Mark Sharp by vertex-id pairs (shut lines, arch lips, creases, recess rims)."""
    with _BM(ob) as bm:
        n = 0
        for a, b in pairs:
            e = bm.edges.get((bm.verts[a], bm.verts[b]))
            if e:
                e.smooth = not sharp; n += 1
    return n


def mark_sharp_by_angle(ob, angle_deg=30.0, only_boundary_of_material=False):
    """Select Sharp Edges (30 deg) > Mark Sharp - used on separated detail parts (Part 6), NOT trusted
    blindly on the body (Part 5: he marks body sharps by hand)."""
    lim = math.radians(angle_deg); n = 0
    with _BM(ob) as bm:
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim:
                e.smooth = False; n += 1
            elif len(e.link_faces) == 1:
                e.smooth = False
    return n


def finish_shading(ob):
    """Course result of 'Shade Auto Smooth 360 deg': everything smooth except edges marked sharp.
    Equivalent without the geometry-nodes modifier: smooth faces + sharp edges honoured."""
    with _BM(ob) as bm:
        for f in bm.faces:
            f.smooth = True
    return True


def weighted_normal(ob, weight=100, mode="FACE_AREA"):
    """Glass / flat panels (Part 6): Weighted Normal modifier, Face Area, weight ~100, keep sharp."""
    m = ob.modifiers.get("WeightedNormal") or ob.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    m.mode = mode; m.weight = min(100, max(1, int(weight))); m.keep_sharp = True
    return m.name


# ---------------------------------------------------------------- inspection
def nearest(ob, xyz, k=1):
    """vert ids closest to a world point (to find ids of verts you placed earlier)."""
    p = Vector(xyz)
    vs = sorted(((v.co - p).length, v.index) for v in ob.data.vertices)
    return [i for _, i in vs[:k]]


def verts_in(ob, lo, hi):
    """ids + coords of verts inside an axis-aligned box (to re-find a region)."""
    out = []
    for v in ob.data.vertices:
        if all(lo[k] <= v.co[k] <= hi[k] for k in range(3)):
            out.append((v.index, tuple(round(c, 4) for c in v.co)))
    return out


def info(ob):
    me = ob.data
    sides = [len(p.vertices) for p in me.polygons]
    bm = bmesh.new(); bm.from_mesh(me)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) == 1 and not all(abs(v.co.x) < MERGE for v in e.verts))
    wire = sum(1 for e in bm.edges if len(e.link_faces) == 0)
    loose = sum(1 for v in bm.verts if not v.link_edges)
    off_centre = sum(1 for v in bm.verts if 0 < abs(v.co.x) < 0.004)
    neg = sum(1 for v in bm.verts if v.co.x < -MERGE)
    bm.free()
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m2 = ev.to_mesh()
    m2.calc_loop_triangles(); tris = len(m2.loop_triangles); ev.to_mesh_clear()
    return {"object": ob.name, "verts": len(me.vertices), "edges": len(me.edges), "faces": len(sides),
            "quads": sides.count(4), "tris": sides.count(3), "ngons": sum(1 for s in sides if s > 4),
            "wire_edges": wire, "open_edges_off_centre": open_edges, "loose_verts": loose,
            "verts_near_but_not_on_centre": off_centre, "verts_on_mirrored_side": neg,
            "evaluated_triangles": tris, "dimensions": [round(d, 4) for d in ob.dimensions],
            "sharp_edges": sum(1 for e in me.edges if e.use_edge_sharp)}
