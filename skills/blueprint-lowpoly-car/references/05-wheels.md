# Phase 5: Wheels and tyres (course Part 7; low-poly tyre from Part 14)

## Plan from the reference
- Count the wheel's rotational symmetry (spokes, windows, lug nuts) and find the smallest slice that repeats.
  For mixed counts (e.g. 8 windows / 4 lugs) use two spin stages: the larger count first, then the lug count.
- Base circle vertex count = symmetry × 4 (8×4 = 32). For 5 spokes use 5×n (40 or 30).
- Centre = the wheel centre read from the side blueprint (Phase 1 datum). Everything pivots on it.
  The wheel plane is YZ (axis X), because the car's long axis is Y.

## Build (the course's steps, bmesh / ops equivalents)
1. Circle (count as above) at the centre, rotated into YZ.
2. **Rings**: extrude + scale once, then duplicate the loop and scale it to each blueprint circle (rim lip,
   spoke ring, hub). Only make faces in the slice you need.
3. **Cut-outs** from separate low-count circles: 10 verts for rounded windows, 8 for lug holes. Move them on
   the vertical axis only, onto the slice's centre line. Join, push the nearest ring until it intersects,
   delete the inside verts, refill with quads.
4. Cut down to half a slice. Apply a Mirror (slice symmetry axis, clipping, merge 0.001).
5. Spin with Blender's operator, `bmesh.ops.spin(..., use_duplicate=True)`:
   - 360°, steps = symmetry count, axis = X, centre = wheel centre;
   - delete the overlapping copy;
   - `merge_by_distance` (56 verts on his);
   - dissolve the redundant seam edges.

   Then the second stage (cut to half a quarter → mirror → spin ×4).
6. **Windows stay real holes.** Extrude their boundaries back along X and taper them (scale each loop about its own centre).
7. **Dish the face**: proportional move along X with constant falloff, in two passes (wide, then tight), plus
   single loops pulled out. Don't leave wheels flat.
8. **Centre cap**: a few extrude + scale steps for a lip, then cap.
9. **Lug nuts**: extrude the 8-gon holes into sockets. Separate the caps into a `bolts` object (chrome),
   pull them forward, extrude back. Later join them into the wheel.
10. **Tyre in the same mesh, from the rim's outer loop**:
    - extrude + scale for the rim lip;
    - extrude along normals for the flange;
    - extrude + scale out to the tyre diameter (side blueprint);
    - pull the tread loops out a little so the **tread is crowned, not flat**;
    - extrude back to the tyre width (front blueprint);
    - one extrude + scale inward for the inner sidewall.

    Keep the rim's outer vertex count (32) into the tyre. Skip the hidden inner barrel in Part 7. Part 8
    then closes the back by extruding the inner lip inward and adding Solidify (0.02 m, offset -1, rim fill).
11. **Materials**: silverWheelPaint (metallic, rough ≈0.8), carPlastic for recesses, chrome bolts, carTire
    (rough ≈0.39). Tyre and rim are separated by material, not by object.
12. **Fit to the body**:
    - model the first wheel in place at the front-arch centre;
    - Mirror modifier X with Mirror Object = bodyshell for the other side;
    - duplicate and move along Y ONLY to the rear arch centre (check against the side blueprint);
    - set origin to geometry so each wheel pivots at its hub.

    End state: one object per axle, `frontWheels` and `backWheels`, nuts joined in.
13. Recalc normals after every join / mirror / spin.

## Alternative low-poly tyre (Part 14) for a normal-mapped tread
32-vert circle profile, half built with a Mirror, two extra loops, about 290 faces. Seams are marked before
applying the mirror, then unwrapped Angle Based with margin 0.1. The tread detail comes from a baked
normal map (see 09-highpoly-bake.md).
