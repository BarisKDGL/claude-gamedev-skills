# Phase 7: Stylised racing look: final materials, procedural livery, decals (course Part 12, plus Part 13 decals)

No Substance, no Photoshop: everything is procedural nodes inside Blender plus one painted decal mask.
He showed exporting the UV layout to paint in Photoshop and rejected it.

## Final materials (replace every UV-checker material; share them across parts)
| name | recipe |
|---|---|
| finalCarPaint | Principled: Metallic 1, Roughness ≈0.685-0.7, Coat Weight 1, Coat Roughness ≈0.03; Base Color = livery (below) |
| finalEmptiness | pure black, Roughness 1: holes, grille interiors, voids |
| windows (side/rear/screen) | opaque black, Roughness 0. There's no interior; separate them from the lamp glass first |
| light glass | Mix Shader(Glass BSDF, Transparent BSDF) Fac ≈0.45; indicator/fog/tail = duplicates with the tint changed |
| plastic / trim / chrome / tyre / wheel | carried over from Phase 4, renamed final* |

To give a panel its own material: select linked with **Delimit Seam** (the UV seams follow the panel lines),
then separate it if it needs its own object.

## Procedural carbon fibre (bonnet, trims, plastics)
UV → Mapping → Vector Math Scale (≈70) → Separate XYZ.
X → Math Snap (0.04) → Add with Y → Math Floored Modulo (0.09) → Color Ramp (dark greys) → Base Color.
Use Coat 1 and Anisotropic 1. With a non-uniform Mapping (Y ≈45) the same chain makes **headlight lens
lines** in glass roughness plus a Bump into Normal.

## Livery (the "retro racing" look)
1. **UV check first**: plug a large-scale Wave/stripe pattern into the paint. Fix the scale and rotation of
   body islands until the stripes run continuously across panels. All islands stay inside 0-1 with no overlap.
2. **Pattern**: Wave Texture (Bands, Sine, high Distortion, Detail 0); optionally Multiply two waves →
   Color Ramp set to **Constant** with 2-3 bold retro colours (teal / lemon / pink, or yellow / orange).
   Slide Mapping Location to choose the section of the pattern.
3. **Zones**: a second independent pattern, blended with Mix Color driven by a hard procedural mask:
   Separate XYZ (Y) → Math Sine → Math Less Than. Mapping Rotation Z sets the angle; Threshold sets the
   position. Multiply several masks for slashes and wedges.
4. **Roughness from the livery**: Color Ramp from the same pattern (black → grey, white → near-white). Never fully glossy everywhere.
5. **Decals**:
   - make a 4096² WHITE image "decals" and use it as the Factor of a Mix Color (A = ink colour, B = livery);
   - paint black into it with a stencil brush from ortho views (sponsor logos, numbers, checkers, slashes from decal sheets);
   - for two ink colours with one image, chain a second Mix Color with Factor = Math Maximum(zone mask, decals).
6. **Single crisp decal on a panel** (bonnet number, logo): Texture Coordinate **Object** (an Empty) →
   Mapping → Image Texture (Extension Clip). Mix a decal Principled over the panel shader with
   Fac = Invert(alpha). Move the Empty to place it.
7. **Small details sheet** (Part 13): one shared 4096 white "smallDetailsTexture", packed, used as a Mix
   Shader mask for number-plate text and tyre-sidewall lettering. Paint on the flattened sidewall UV strip,
   so every wheel sharing those UVs updates at once.
8. **Wheels**: mix chrome and black Principled with Fac from Ambient Occlusion → Color Ramp, for worn recesses.

## Claude notes
- Build node trees with the data API: find nodes by `type`, never by localised `name` (blender-core rule).
- Texture painting is interactive. Claude can create the white decal images and node wiring. Then either
  ask the user to paint the decals with a stencil brush, or generate decal PNGs (text, numbers, checker,
  stripes) with Pillow and stamp them into the image at UV positions computed from the island layout.
  Say which one you're doing.
- Turn on Automatically Pack Resources and save painted images, or the paint is lost on reload.
- Check Face Orientation before painting; flipped normals break texture paint.
- Keep it procedural and tweakable. Bake it to images later for game export (09-highpoly-bake.md).
- Ask the user for livery colours and theme (or offer 2-3 retro palettes) before building the livery.

## Gate
Material-preview + Cycles renders (3/4 front, 3/4 rear, side). This is the "textured final" milestone.
