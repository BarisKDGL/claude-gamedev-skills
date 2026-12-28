# Phase 1: Project and blueprint setup (course Part 1)

Goal: the four blueprint views sit in the scene at real-world scale, aligned with each other, visible only
in ortho views, impossible to select. A modelling vertex is never placed until this is done and checked.

## Project layout (as in the course)
```
<CarName>/
  Blueprints/   cleaned view PNGs + blueprint_spec.json + grid images
  Reference/    photos: front 3/4, rear 3/4, side, front, back, wheel close-up, detail shots
  meshes/       "<car> low poly stage 1.blend", stage 2, 3 ... (one new file per milestone)
  textures/     baked / painted images (later phases)
  checks/       check_views.py overlays per stage
```
Ask the user for any reference photos they have. Angled 3/4 photos matter most: ortho blueprints hide
how lamps and panels wrap round corners (6:50-8:10).

## Steps (Claude version)
1. **Real dimensions first.** Get length, width (body, without mirrors), height and wheelbase for the
   exact model/year from the user or a search. Always millimetres. Note which figure you trust.
2. **Cut the views.** One sheet: `prepare_blueprints.py detect`, LOOK at `detect_preview.png`, then
   `cut --side … --top … --front … --back …`. Four files: `cut --side s.png --top t.png …`.
   - Side and top views need the nose on the LEFT (pass `--side-nose right` / `--top-nose right` to mirror).
   - Top view drawn vertically: `--top-rotate 90` (or -90).
   - Look at the cut PNGs before going on: each one must hold exactly one whole view, with no labels and
     no neighbouring view.
3. **Place them in Blender:** `setup_blueprints.run(spec, length_mm, width_mm, height_mm, wheelbase_mm)`.
   - Conventions: car centred on X=0, tyres on Z=0, nose toward -Y; length = Y, width = X, height = Z.
   - Top view goes at Z=-3 (under the ground, out of the way).
   - Rotations: side (90,0,90), front (90,0,0), back (90,0,180).
   - Image settings: Opacity on, ortho only, Side=FRONT so front and back never overlap.
   - Organisation: collection `blueprints`, selection off. Names: `<car>sideview` / `topview` / `frontview` / `backview`.
   - Scale: one sheet uses one drawing scale taken from the side-view length (same as the course's
     uniform 0.741). Separate images use length for top/side and the side-view height for front/back,
     because the front/back bbox width includes the mirrors.
4. **Read the checks it returns.**
   - Height error within ±3 % is fine.
   - A bigger error means views drawn at different scales, or the official height includes rails/antenna.
     Decide with photos, report it, and never stretch one view.
   - Top width includes mirrors.
5. **Common-point check** (his door-handle trick, 15:55):
   - Render `blueprint_tools.py grid` for side and top.
   - Read the Y of one feature visible in both views (door handle, A-pillar base, wheel centre).
   - Off by more than ~1-2 cm: shift that empty along Y by the difference.
     Use `ob.location.y += d` with `hide_select` temporarily off, then on again.
   - Same for front/back centre lines: the plate, badge or lock must sit on X=0.
6. **Wheel datums.**
   - Read both wheel centres and the tyre radius from the side grid.
   - Check them against the wheelbase.
   - Write them down. They anchor the arches (Phase 2) and the wheels (Phase 5).
7. **Save** `meshes/<car> low poly stage 1.blend`. Every milestone after this is a new stage file
   (File > Save Incremental in the course). Never overwrite the previous stage.

## Live-session alternative
With the Blender MCP open in the user's UI, run the same scripts through `execute_blender_code`. After
that, a viewport screenshot in Right/Top/Front ortho can also be used to check alignment.

## Rules
- Scale before anything else ("a 4 km long car" if mm is forgotten, 10:30).
- Blueprints are never exact. Compensate while modelling and never distort the car to match a bad line (13:55).
- The user's existing blueprint empties (their own placement) are fine to reuse if they're already aligned.
  Ask before replacing them. A 350Z file uses one sheet in four empties with offset (-0.5,-0.5) and
  uniform scale, which is the same idea.
