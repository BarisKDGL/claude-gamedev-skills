# Phase 4: Making it look like the car: details, glass, lights, fittings (course Parts 6 and 8)

Order: name objects and add placeholder materials → glass → trims and arch lips → headlights → fog lamps →
grille → strips → rear lights → handles → window seal → then (Part 8) wipers, plates, badges, lock,
antenna, mirrors, underbody, exhaust, wheel backs. Mirrors and wipers come last; wheels have their own phase.

## Naming and materials early (P6 0:20-3:40)
- Rename as soon as objects exist: `bodyshell` (the cage object), `wheelGuides`. Every separated part gets
  named immediately.
- Placeholder Principled materials, assigned per face region from the start:

| material | colour / values seen |
|---|---|
| carPaint | white (later the real colour), Metallic 1, Roughness ≈0.87 placeholder |
| carPlastic | dark grey, Roughness 0.79 |
| chrome | light grey, Metallic 1, Roughness ≈0.05 |
| carGlass | black, Roughness 0, opaque (there is no interior) |
| headlightGlass | white, Roughness 0.5, Alpha ≈0.34; indicator / brake / reverse = duplicates with colour changed |
| emptiness | near-black, caps every void behind openings |
| redTrimPlastic | trim colour, Roughness 0.5 |
| carTire | near-black, Roughness ≈0.39-0.40 |
| silverWheelPaint | light grey, Metallic 1, Roughness ≈0.8 |
| plates | front/back number plate, own materials (textured later) |

  Keep this small shared palette (about 14 materials at the end of Part 8).

## Recipes
- **Glass** (P6 11:20-25:20):
  - fill each opening as part of the body first, so it follows the body curve (grid fill if the counts match);
  - extrude it slightly inward (0.005-0.011 m);
  - Mark Sharp the body edge;
  - separate it (`lpc.separate` + delete from the body);
  - material carGlass;
  - add a Weighted Normal modifier (Face Area, weight about 100) with `lpc.weighted_normal`, copied to every pane.

  Once separate, glass may be retopologised freely.
- **Raised trims / surrounds**: select faces, extrude along the axis, scale with individual origins, plastic.
- **Arch lips**: take the arch boundary loop, extrude it inward, plastic. Cap later once wheels exist.
- **Headlights inside the body opening**:
  - a rim (extrude + scale);
  - a few extrude-in / scale steps;
  - a circular chrome reflector bowl (LoopTools Circle ≈ place the loop verts on a circle);
  - re-face the front and separate it as the lens with transparent material;
  - indicators are a separate lens with the amber duplicate.
- **Small separate lamps** (fog lights): a plane at the spot, rotated upright, scale applied, corners
  vertex-bevelled (2 segments), inset + circle + push back for the reflector, extruded back for the
  housing, lens separated. Join, then Mirror modifier with Mirror Object = bodyshell.
- **Grille slats**:
  - separate the grille faces;
  - put loop cuts on the blueprint guide lines in the front view;
  - bevel the edge rings and extrude the gaps back (about 0.013 m);
  - back the openings with an `emptiness` face.

  **Never leave see-through voids.**
- **Repeated fins / louvres**: model one, apply its mirror, Array (Fixed Count, relative offset), centred on X=0.
- **Door handle and similar**: duplicate the body faces, separate, edit into the part. The body stays untouched.
- **Painted / plastic strips**:
  - loop cut along the feature line;
  - bevel at one fixed width (0.01 m), reused everywhere;
  - extrude in, inset (boundary off across the mirror seam), extrude back out flush;
  - trim material, Mark Sharp;
  - strip ends finish in quads.
- **Rear lights**: duplicate the lens object to make the housing (inset + push back). Split the lens into
  zones (tail red, indicator amber, reverse frosted).
- **Window seal**: inner edges of all window openings → duplicate → separate → Convert to Curve, round
  bevel depth about 0.005 m (0.003-0.01), plastic.
- **Parts on curved panels** (wipers, reflectors, badges, strips) (P8 2:05-6:00):
  - duplicate the glass/body they sit on and apply its mirror;
  - loop-cut out the strip you need;
  - invert the selection and delete the rest;
  - extrude along normals for thickness (wiper base ≈0.012 m).
- **Spawn small parts where they go**: cursor to a nearby element, then add the primitive there.
- **Primitive budget**: 8 verts for tiny round parts (bolts, jets, lock), 10 for medium cylinders (pivots,
  antenna, exhaust). Never use the default 32. Delete every buried or unseen face.
- **Off-centre parts are mirrored** with a Mirror modifier whose Mirror Object = bodyshell.
- **Reuse parts** (washer jet → antenna base → window guides; wheel → spare). Unique parts only when the shape really differs.
- **Wing mirrors**:
  - start from a single vertex;
  - trace the plan outline in top view, set the furthest-out point from the front view, extrude the height in side view;
  - fill early and turn n-gons into quads;
  - recess the glass: inset + circle + extrude in;
  - add a stalk into the door;
  - shading: smooth at 180° + Mark Sharp on crisp edges.

  Prefer one view + photos when the views disagree. Housing about 0.20 × 0.14 × 0.10 m on the 205.
- **Number plates**: one plane on the bumper line, slightly proud, with 8-gon bolts joined in. Front and rear get separate materials.
- **Underbody** (game car):
  - close the arch tops with strips;
  - extrude the sill loop to the centre line and fill;
  - add a few knife cuts and sharp marks;
  - black plastic. Rough is fine, it isn't seen.
- **Exhaust**: a 10-gon reshaped to an oval, inset + extrude for the lip, chrome outside and `emptiness` inside.
- **Make thin parts slightly chunkier than real** so they read in low poly (antenna, trim tubes).
- After every extrude/bevel on a separated part: `mark_sharp_by_angle(ob, 30)`, then unmark edges that
  should stay smooth. Separated parts keep the Mirror + smooth/sharp system.
- Use n-gon → quads (connect opposite verts) whenever it's cheap: "If we can make quads, we should."
- Detail budget follows the camera. Model a stylised suggestion and stop adding tiny details "so you can move on".

## End of the modelling phase checklist (P8, plus the additions the agent noted he skips)
1. Name every object (`bodyshell`, `glass*`, `headlight*`, `frontWheels`, `backWheels`, …). No `Cylinder.003`.
2. Apply scale and rotation on parts (identity transforms; the body is already identity).
3. Join tiny sub-parts (nuts into wheels, bolts into plates); recalc normals after every join.
4. Every visible face has a material. No void can be seen through an opening.
5. `lpc.info` on every object: no stray tris/ngons on the body, no loose verts, centre verts on X=0.
6. Total triangle count (evaluated) per object and overall: report it.
7. Run `check_views` (all parts) and do a clay + material preview render. Save a new stage. This is the
   **"untextured model" milestone gate**: show the user.
