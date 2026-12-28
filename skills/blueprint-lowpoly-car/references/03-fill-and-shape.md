# Phase 3: Quad fill, clean body shape, shading (course Parts 4 and 5)

Faces are created directly between the cage's edges. There is no retopology, no shrinkwrap and no
snapping (P4 0:00-5:00). Openings (windows, lamps, grille, vents) stay as real edge loops; leave them
empty or cap them later.

## Order
1. **Two-rail strips first**: wheel-arch lip bands, sill, side crease / rubbing strip, beltline, bumper top.
   `lpc.strip(ob, rail_a, rail_b)` is his "select 4 verts, F, then keep pressing F" (P4 1:40).
2. **Jigsaw**: jump around filling the obvious quads. Leave compound curves (front wing, rear quarter)
   until the panels around them define their boundaries (P4 3:00, 31:00).
3. **Grid Fill for big four-sided areas** (bonnet, roof, tailgate): `lpc.grid_fill(ob, loop, span, offset)`.
   - Opposite sides need equal counts. The bonnet used Span 5. His roof half-grid was about 4 x 8; the bonnet about 3 x 4-5.
   - If it fails, work through his fallback order: recount → `merge_by_distance` → another start corner
     (`offset`, or rotate the loop list) → separate-and-fill → fill by hand with `strip`/`face` plus `loop_cut`.
     On the wing, the real cause was a miscounted side.
4. **Panels with cut-out details** (vents, slots) (P5 1:35-4:45):
   - F the hole boundary into one n-gon.
   - Trace each detail with a fixed low side count (8 per rounded slot).
   - Delete the detail faces.
   - Connect the boundary verts so every face is 4-sided. Where a 3- or 5-gon would appear, add a cut.
5. **Recesses** (vents, door handle, plate recess, bumper openings):
   `lpc.extrude_loop(ob, loop, offset=(axis into body), scale<1)`, then a second ring, then cap.
   Use X on the sides and Y at front/back (P5 5:00, 13:20, 27:00).

## Rules
- **Quads everywhere.** A triangle is only ever temporary. Remove it by adding a cut, merging
  (`merge_at_last`), or splitting two faces and connecting. Never leave a mismatched rail as an n-gon (P4 4:50, 13:00).
- **Equalise rails** with `loop_cut` (slide with `t`) or by dissolving surplus verts. Dissolving is fine;
  they can come back later (P4 4:00).
- **Split a face by connecting verts (J), never F** across an existing face, which stacks a duplicate (P4 52:40).
- **Reroute an edge that ends in the wrong direction** (it pulls the surface): cut along the correct flow,
  then dissolve the old edge (P4 52:40-53:20).
- **Face Orientation always on**: after every fill, `lpc.recalc_normals(ob)`; flip leftovers (P4 5:30).
  Flipped normals make subdivision pinch.
- **Edge flow** is checked in every ortho view against the blueprint:
  - top for plan curves, side for profile, front for cross-section;
  - cross-edges run perpendicular to the curve they cross and fan radially round corners;
  - no sharp 90° turns: soften by sliding verts along existing edges, which doesn't change the silhouette (P4 7:20, 22:40).
- **Front wings**: quads converge to a point at the front corner beside the headlight. Edges may end
  across the arch instead of always running up to the bonnet line (P4 21:20, 23:40).
- **Arch band about 9-10 segments.** Panel rows end on it. Add loops at the rear arch where curvature needs them.
- **Add a loop wherever a single span would flatten real curvature** (one along the wing gives it a round
  section, one on the rear quarter gives a curve). Remove it later if it doesn't help (P4 19:20, 31:30).
- **Density** stays roughly even across neighbouring panels. Subdivide long thin faces on flat areas.
  Concentrate density where curvature or future creases are (arches, rear quarter, bumper corners) (P4 35:20).
- **Keep edges straight**: no diagonal edges across a panel; use a loop cut + slide instead (P5 21:00).
- **Flatten planar faces** (LoopTools Flatten ≈ `lpc.level` on the panel's normal axis); level straight rows (P5 13:40).
- **`relax` sparingly** on small selections, Space before Relax; very tight curves don't relax cleanly (P4 40:50).
- **Temporary subdivision check**: add Subsurf (Catmull-Clark 2) to look for pinching or lumps, then remove
  it. The low-poly look comes from flat quads + sharp edges, not from subdivision (P4 5:20).
- Don't get obsessed with perfect. Polish happens later and some wobbles are left for the polish pass (P4, P5).
- Only edit the real (+X) half. Check you're on the right side before deleting (P5 17:05).

## Cleanup pass before the last holes (P5 0:20)
Run `check_views` plus a perspective clay render. Look for lumps and tension. Nudge verts and straighten
feature lines from the top view.

## Shading: the course's stylised low-poly look (P5 28:54-38:30)
1. Use `lpc.finish_shading(ob)`: every face smooth. This equals his "Shade Auto Smooth at 360°" (a Smooth by
   Angle modifier pinned last).
2. **Hand-mark Sharp** on every real feature line with `lpc.mark_sharp(ob, pairs)`:
   - wheel-arch lips;
   - body-side creases;
   - door / bonnet / hatch shut lines;
   - bumper edges;
   - the rims and inner corners of every recess.

   Don't rely on automatic sharp-by-angle for the body. (Separated detail parts may use
   `mark_sharp_by_angle(30)`, Phase 4.)
3. In a smooth-shaded render, relax pinched corners, soften an unwanted hard ridge with a 1-segment bevel,
   and raise faces so subtle features (bonnet bulge) read.

## Gate
Save a new stage. Show the user:
- `check_views` (tag `body`);
- clay renders: 3/4 front, 3/4 rear, side; flat and smooth+sharp;
- wire;
- `lpc.info` numbers: faces, quads, tris, ngons, evaluated triangles.

A 350Z example body half has 351 faces (299 quads), about 1,300 evaluated triangles.
