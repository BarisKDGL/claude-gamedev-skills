# Phase 8: Studio renders and the rolling rig (course Part 13, no add-ons)

## Scene organisation
Collections: `finishedCar` (all car parts), `sceneLights`, `sceneAssets` (floor + camera), `blueprints` (hidden).

## Infinity cove
1. Plane; extrude 1-2 outer edges up into walls.
2. Apply Scale.
3. Bevel the creases: about 12 segments, a wide offset (≈2.3 m for a 3.7 m car), profile ≈0.43.
4. Shade Auto Smooth.

Size it about 7× the car length (26.6 m for the 205). Floor material: optionally the livery nodes driven by
Generated coordinates, roughness ≈0.25.

## Lights (emissive meshes; the World stays default and isn't relied on)
- **Ring light**:
  - an open cylinder (caps deleted) round the car, about 2.3× the car length across (8.3 m), ≈0.38 m tall, ≈0.82 m high;
  - UVs rotated 90°;
  - UV gradient → Color Ramp (black at ≈0.72) → Mix(Transparent, Emission strength ≈2), so it fades at the bottom;
  - Ray Visibility → Camera OFF.

  This gives the long body-side highlight.
- **Top light**: a filled circle (n-gon) with Emission, about 2× the car length across (≈7.2 m), at Z ≈2.6 m,
  strength ≈0.6-1. It fills and hides the hard floor edges from the ring light.
- **Headlights**:
  - a point light inside each lamp, placed in top + front ortho;
  - Use Nodes: IES Texture (external .ies) → Emission Strength; rotate it 90° on Y so the beam points forward;
  - a very subtle warm tint;
  - duplicate it in X for the other side.

  If no .ies file is available, use a spot light. Say so.

## Render settings
Cycles, GPU Compute; render noise threshold 0.1 (from 0.01); 1920×1080, 24 fps.
Camera: 50 mm perspective, framed with Lock Camera to View then unlocked, Passepartout 1.0, Lens Shift for
composition, DOF with a low f-stop. Headless Claude: set the camera matrix numerically and render previews
at low samples first.

## Rolling rig
1. Apply the wheel Mirror modifiers. Split the wheels into 4 objects (separate by selection). Origin to
   Geometry on each, Apply Rotation. Names `lFWheel`, `rFWheel`, `lRWheel`, `rRWheel`.
2. Empties (Plain Axes):
   - `carBodyController` at the body centre parents all body parts;
   - `mainCarController` above the car parents `carBodyController` plus the 4 wheels.

   Parent with Keep Transform.
3. **Wheel driver**: on each wheel's Rotation X, a Scripted Expression driver.
   - Variable `loc` = Transform Channel of `mainCarController`, Y Location, World Space.
   - Expression: **`-loc / r`**, where r = tyre RADIUS (diameter / 2, measured across the wheel, not its width).
     He typed 0.24 (the tyre width) by mistake, so his wheels spin about 2.4× too fast. Use the real radius.
   - Flip the sign if the wheel rolls backwards. Copy the driver to the other wheels.
4. **Animation**:
   - key `mainCarController` Y off-screen at frame 0 and at rest around frame 140; Bezier easing decelerates it;
   - brake dive on `carBodyController` Rotation X: 0° → ~1° just before the stop → hold → 0°;
   - frame end about 180.
5. **Output**: PNG sequence (preferred) or FFmpeg video.

Data-API equivalents: `ob.driver_add("rotation_euler", 0)`; `drv.type = "SCRIPTED"`; add a variable of type
`TRANSFORMS` with `targets[0].id = main`, `transform_type = "LOC_Y"`, `transform_space = "WORLD_SPACE"`;
`drv.expression = f"-loc/{r:.4f}"`.
