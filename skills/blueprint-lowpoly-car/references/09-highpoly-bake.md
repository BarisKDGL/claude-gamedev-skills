# Phase 9: High-poly version and normal-map baking (course Parts 14, 15 and 16)

Only do this phase when the user wants a game-ready baked asset or a high-poly render version. The
low-poly car from Phases 1-8 is a finished asset on its own.

## A. Tyre tread high poly → bake (Part 14)
1. **Model the tread as a FLAT strip and bend it into a ring.** Never carve tread out of a cylinder.
   - Reference image of the tread pattern in top view.
   - Start from a single vert, extrude a spine along the groove direction, then extrude sideways into one tileable segment.
2. Keep the segment's two tiling edges untouched and identical. Only add cuts that cross the whole
   segment. Slide edges onto the groove outlines. All quads.
3. **Grooves** = faces extruded down along normals (≈-0.031 m on his scale; a few twice for variety).
   Delete the end faces of channels that run continuously across tiles.
4. **Modifier stack**:
   - Array (Fixed Count, Relative Offset X tuned so the copies just touch, ≈0.453; Merge on; 60-70 copies);
   - Simple Deform **Bend** (Origin = an empty "tireCentre" at the wheel centre, rotated 90° on Y; Axis Y; angle
     ≈360°, nudged to 366-367° until the ends meet);
   - Weld (0.001-0.003 m);
   - Subdivision.

   The empty's height and the array count set the radius.
5. Apply Array / Deform / Weld. Close leftover seam pairs with merge-at-centre.
6. **Sidewalls** from the tread edge loop: circle it, extrude + scale inward, then a proportional Y-scale
   bulge over 3 loop cuts. Decorative rings come from bevel + extrude along normals. Detail only the outward side.
   His HP is about 118k faces (unusable in game, so it gets baked).
7. **Low-poly tyre**: a 32-vert circle at the HP's mid-depth, half profile + Mirror, about 2 extra loops,
   under 300 faces, enveloping the HP evenly. HP origin to geometry; both at the world origin. Mark seams
   before applying the mirror (tread/sidewall boundary + one cross cut). Apply, dissolve the redundant
   loop, then Unwrap Angle Based, margin ≈0.1.
8. **Bake**:
   - Material on the LP with an unconnected but ACTIVE Image Texture node: new image 4096², Non-Color.
   - Shade the LP smooth first. His first bake came out faceted because he forgot this.
   - Select the HP, then the LP active.
   - Cycles, Bake Type Normal, Tangent (+X +Y +Z), Selected to Active, Cage off, Extrusion 0.1 m, Max Ray 0,
     Clear Image, Margin 16 px.
   - Data API: `scene.render.bake.use_selected_to_active`, `.cage_extrusion`, `.margin`, then
     `bpy.ops.object.bake(type="NORMAL")`.
9. **Hook up**: Image Color → Normal Map (Tangent, strength 1) → BSDF Normal. Save `textures/Tires/tireNormal_4096.png`
   (PNG RGBA 8-bit, Non-Color) or pack it.
10. Swap it into the car: scale it, centre it on the rim, duplicate it to the other wheels along Y.

## B. Whole-car high poly (Parts 15-16)
1. **The HP is a straight duplicate of the finished low poly** (Part 15 setup):
   - clear the rig parents with Keep Transform;
   - rename the finished collection `lowpolyFinished`, duplicate it as `highPolyCar` and hide the original;
   - save as a new file;
   - same objects and transforms; only edit vertices, never move or scale whole objects, so high and low
     stay aligned for baking.

   **Rejoin first**: random object colours show what's separate. Join loose body pieces back into one shell, then merge by distance.
   **Split into panels by the UV seams**: select linked with **Delimit = UV** (the low-poly seams were laid
   on the real panel gaps), separate it, and name it `<panel>HP`. Fallbacks: shortest path with fill region, or box select.
   **Cleanup**:
   - delete inner thickness faces;
   - weld strays onto the right panel;
   - park leftovers in a hidden `junkStuff` object;
   - cut centre-line parts in half;
   - copy one Mirror to every half-panel (clipping only on parts touching X=0);
   - apply scale on everything.
2. Work panel by panel (local view, random viewport colours).
3. **First on every panel**: recalc / flip normals and **Clear Sharp** on all edges. Leftover low-poly sharps
   cause shading artefacts and disable GPU subdivision.
4. **Support loops in one step** ("the usual trick"):
   - all faces → Inset with Boundary on, Even Offset, thickness ≈0.005-0.01 m (≈0.5-1 % of car width; 0.0064 m in Part 15),
     **then knife cuts from each inset corner out to the border** so the corners don't pinch (Part 15);
   - a thinner inset gives a crisper edge;
   - `lpc.inset_faces(ob, all_faces, 0.0055)`.
5. **Mirror gotcha**: the inset adds a loop along the centre seam. Delete it, clipping on, slide it back to
   the centre. Mirror (X, clipping, merge 0.001) must sit ABOVE Subdivision or the centre pinches.
6. **Subdivision** Catmull-Clark level 2 viewport and render. Sharpen creases by sliding existing loops
   first, adding loops second. Reroute bad loops (knife + connect + dissolve). Triangles that cause lumps
   get a loop + merge-at-last + relax.
7. **Panel thickness and gaps are procedural**: Mirror → Solidify (Simple, 0.006 m, offset -1, Rim Fill) →
   Bevel (≈0.001 m, 2 segments, angle limit ≈44°, Clamp Overlap off) → Subdivision → Smooth by Angle.
   The panel gaps come from these modifiers alone; no geometry is pulled apart. Copy the stack across
   panels. Turn the Bevel off where it misbehaves.
   **L-shaped / all-sharp panels** (bumpers, arch flares, trims): skip the inset and corner cuts, which pinch
   on these shapes, and add lengthwise loop cuts instead. Restore lost character lines with Edge Crease 1.0.
   Slide extra loops apart to stop stepping. Relax wobbly openings before cutting.
8. **Fit**: in side ortho + X-ray, move vertex rows so each panel tucks under its neighbour with no gap and no
   overlap. Fill visible gaps by extruding a border edge backwards, not by moving panels.
9. **Small parts skip support loops**, using one of:
   - Select Sharp Edges → tiny bevel (0.15-2 mm, 1-2 segments) + auto smooth;
   - a Bevel modifier (Limit Angle, 2 segments, Clamp Overlap off) with optional Subdivision;
   - two loop cuts + Subdivision.

   Cylinders (exhaust, wheels) need only end rings, or just Subdivision 2.
10. **Intentionally faceted parts** (headlight reflectors, fog lenses): separate them (select linked with
    delimit UV) and give them no subdivision.
11. Glass and lens covers sit just BEHIND the seal/bezel. Merge by distance kills duplicates.
12. Good enough for baking beats perfect. Final pass: orbit the whole car, flip any remaining reversed faces, save.
13. Bake the HP onto the low-poly UV sheets from Phase 6, with the same settings as A.8 per sheet. The game
    version packs everything into one atlas, with roughness/metalness baked too (Part 10 strategy).

Judge every panel by the smoothed result, not by how tidy the topology looks (Part 15).
