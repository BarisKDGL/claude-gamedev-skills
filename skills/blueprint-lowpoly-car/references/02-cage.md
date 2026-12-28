# Phase 2: Feature-line cage (course Parts 2 and 3)

> **Hard rule (learned on the R32, rejected by the user as "too simple, wrong panels and angles"):** never replace
> line tracing with a parametric grid (N sections × M rows built from one generic cross-section). It matches the
> silhouette but puts panel lines, lamp and grille openings, window frames and door lines in the wrong places, so
> the car loses its character. Every shut line, bumper split, lamp/grille outline, window frame, flare and crease
> must come from a traced blueprint line (`blueprint_tools.py lines`) or a photo. Panels are then built between
> those lines.

**The heart of the method.** The whole body is ONE mirrored mesh. You first trace every feature line as
edges only, with no faces at all, and only then fill it with quads (Phase 3). He tried starting from a box
and got lumpy, bumpy surfaces (Part 2, 0:20-1:40). This cage becomes the final mesh: there is no
retopology and no shrinkwrap later.

## How Claude reproduces "placing a vertex by eye"
He places each vertex in ONE ortho view with an axis-locked G, then checks it in the others. Claude does
the same with numbers:
1. **Read** the point on the blueprint:
   - Run `blueprint_tools.py grid --view side --region=<zoom> --step 0.02-0.05` and LOOK at the image.
   - The side view gives (Y, Z), the top view gives (Y, X), the front/back view gives (X, Z).
   - Silhouette points come from `profile` (outermost ink), e.g. roof line `Z_top(Y)`, plan half-width
     `X_max(Y)`, front half-width `X_max(Z)`.
2. **Combine** the views. Y comes from the first view the point was placed in (usually side or top). The
   side view sets Z, the top view sets X (depth), and front/back only verify. One axis per view, never "freehand".
3. **Place** the point: `lpc.add_line(ob, [...])` for chains, ints to join existing verts,
   `lpc.cut(ob, a, b, t)` to insert a point on an existing line (his Ctrl+R + G G).
4. **Check**:
   - Run `check_views.run(spec, ["Vert"], out_dir, tag)` after every group of lines (bonnet, nose, arch …).
   - LOOK at side + top + front together and correct with `lpc.move` / `lpc.level`.
   - "Always check from the different views what's broken, because there's always something broken."
5. Use `lpc.info(ob)` to confirm no verts on the -X side and no centre verts that are close to X=0 but not on it.

## Setup
- `ob = lpc.new_cage("Vert")` gives the Mirror modifier with X axis, Merge 0.001, Clipping. The course adds the
  mirror BEFORE the first move. Keep clipping on. `lpc` snaps |x| < 1 mm to 0 and refuses x < 0.
- The modelled half is +X. Object transform stays identity, so local = world.

## Trace order (Part 2, 31:30: "I always start with the bonnet and then build backwards")
1. **Bonnet.** First vertex: the front outer corner of the bonnet shut line next to the headlight, placed in
   top view. Then run back along the bonnet side shut line, then the bonnet front edge to X=0.
2. **Nose centre profile** at X=0: the bumper/grille profile from the side view. This gives depth.
3. **Headlight / grille openings** as simple boxes, with a 2-segment corner bevel only where it reads.
4. **Front bumper:** top and bottom lines. Duplicate the top line and drop it on Z (Shift+D, G Z) rather
   than re-tracing. Then add the return under the car.
5. **Front wheel arch outer line and lip:** "4 points up to the top, 4 down" per half. The lip is the outer
   line scaled toward the wheel centre, with an EQUAL vertex count.
6. **Wing top line**, the door front shut line, then the A-pillar.
7. **Windscreen:** bottom and top edges running to X=0.
8. **Roof centre line** at X=0 plus one **roof cross-section** (matched in the front view).
9. **Side window loop** (DLO). Push tumblehome in X from the top view.
10. **Door shut lines** (front, rear, bottom), plus the B/C pillar.
11. **Hatch / boot outline**, then the rear lights.
12. **Rear bumper:** top, bottom and return. Rear plate recess.
13. **Rear arch outer + lip** (same counts as the front).
14. **Rubbing strip / widest body line** along the side.
15. **Sill:** top and bottom. It isn't on the blueprints, so mirror the logic of the front bumper's tuck and check photos.

Part 3 completes the cage before any face is made:
- door/window frames;
- bumper top, bottom and return lines;
- fog/spot lamp holes (a 4-vert square plus one carry-over vertex);
- recesses (plate: extrude back on Y and flatten);
- spoiler and crease;
- door handle as a 4-vert rectangle;
- bonnet bulge as its own parallel line, offset in height;
- placeholder wheels.

## Rules (with evidence)
- **Anchors first, then cuts** (P2 08:10): place corners, line ends and intersections, then add points with `cut`.
- **Vertex economy** (P2 20:40): "use as few vertices as you can, every vert needs a partner".
  - Pick one density per part and keep it consistent.
  - Straight lines get end points plus 1-2 where curvature starts.
  - Arches get about 9-12 verts per line; bonnet edges 3-5.
- **Equal counts on lines that will bound the same strip** (P2 09:00, 59:40): arch outer = lip, bumper
  top = bottom, window = roof edge. Put them at matching stations so the cage reads like the future quad
  grid.
- **Never extrude where an edge already exists.** Use `cut`. Start a free line by duplicating verts
  (`add_verts`), not by extruding a pair (which makes a face) (P3 8:20, 15:50).
- **On a curve, the outermost vertex sits exactly ON the blueprint outline.** The others sit slightly
  inside, following the curve (P3 8:00).
- **Where blueprints can't show a curve** (bumper corners, under-wing, inner recess): insert about 3 points and
  guess a smooth curve from photos. Refine later (P3 5:15, 30:40).
- **Level** rows with `lpc.level(ob, ids, "z")`; to align to one vert, pass `ref=` (Active Element pivot) (P3 5:00).
- **Overshoot straight lines, then trim**, for clean straight/square edges (P2 15:00).
- **Smooth every curve**: `lpc.relax(chain)` = LoopTools Space then Relax, on the run only (P2 24:00).
- **Cross-sections at X=0 and transverse sections** give the cage its depth; the side view can't (P2 16:40, 35:00).
- **Push depth from the top view after the profile is set in the side view**: arch flares, tumblehome,
  bumper taper (P2 21:40).
- **When the views disagree, split the difference.** Trust the view that agrees with the photos, or move
  a blueprint if it's clearly off. A smooth flowing line beats an exact bad blueprint line (P2 07:20,
  P3 1:30).
- **Hidden areas copy a visible analogue** (sill from front bumper tuck, underside = scaled copy of the
  top run) (P3 30:40).
- **When a region gets confusing, delete it and rebuild it simpler.** Main silhouette lines first, secondary
  detail (grille, badge, seals, handle recess) later (P3 10:40, 34:00).
- **Hygiene**: `lpc.merge_by_distance`, `lpc.snap_centre` after groups; save a new stage file at milestones.
- **Know when to stop**: trace only the lines the target detail level needs.

## Placeholder wheels (P3 38:30)
- Use 32-vert circles at the wheel centres from Phase 1 (rotated into the YZ plane, i.e. R Y 90), sized
  to the tyre, plus 3-4 concentric rings.
- Mirror modifier with Mirror Object = the body. They fix the arch proportions now; the real wheels come in Phase 5.

## Gate
Before filling, render `check_views` (tag `cage`). Show the user the sheet with a short Turkish note:
which lines exist, what was guessed, where the blueprint disagreed. This is the first approval milestone.
