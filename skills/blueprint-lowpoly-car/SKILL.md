---
name: blueprint-lowpoly-car
description: Build low-poly cars in Blender from vehicle blueprints. Use for a mirrored feature-line cage, quad bodywork, wheels, materials, or review of an existing vehicle at a modeling milestone. Also matches Turkish requests like "blueprintten araba modelle".
---

# Blueprint to low-poly car

Work in the user's language. Keep object and material names in English. Adapt the designersoup course method documented in references/SOURCES.md. Use only reference material supplied or authorized by the user. Work on copies and keep existing scenes intact.

## The method in one paragraph
- **Setup.** Four blueprint views placed as image empties at real-world size. Car centred on X=0, tyres on
  Z=0, nose toward -Y.
- **Cage.** ONE body object `Vert` (later renamed `bodyshell`) with Mirror X (clipping, merge 0.001). Model
  only the +X half. Trace every feature line as edges only, with no faces: bonnet first, then backwards
  round the car. Few vertices, equal counts on lines that bound the same strip, and the outermost vertex of
  every curve exactly on the blueprint outline. Check in every ortho view.
- **Fill.** Fill the cage with quads in place: strips first, grid fill for big panels, openings left as loops.
  Set shading to all-smooth + **hand-marked sharp edges**, which gives the faceted-but-clean look.
- **Then:** details (glass, lights, grille, trims, mirrors), wheels via spin symmetry, UV sheets laid out
  like a paper model, procedural Wave-texture livery + painted decal mask, emissive-mesh studio and a
  driver-based rolling rig, and optionally a high-poly copy + normal bake.

## Before starting
1. Ask only what's missing:
   - exact make / model / year;
   - the blueprint file(s);
   - target use (game asset / render), any reference photos;
   - whether to work in their open Blender (MCP) or headless on a .blend path.

   Get the real dimensions (L/W/H/wheelbase, mm) from the user or a search.
2. Load `blender-core` for the bpy execution rules (MCP vs headless, data API, `temp_override`, 5.x API).
3. Create the project folders (`references/01-setup.md`). Never overwrite the user's files: every
   milestone is a new `meshes/<car> low poly stage N.blend`.
## Phases, references, gates
| # | Phase (course part) | Read | User gate |
|---|---|---|---|
| 1 | Project + blueprints at scale (P1) | `references/01-setup.md` | show alignment checks if anything is off by more than 3 % |
| 2 | Feature-line cage (P2, P3) | `references/02-cage.md` | **yes: cage overlay sheet** |
| 3 | Quad fill, clean shape, sharp-edge shading (P4, P5) | `references/03-fill-and-shape.md` | **yes: body clay + overlays** |
| 4 | Details, glass, lights, fittings, mirrors, underbody (P6, P8) | `references/04-details.md` | |
| 5 | Wheels + tyres (P7) | `references/05-wheels.md` | **yes: untextured full model** (end of P8 checklist) |
| 6 | UV unwrap, sheets, packing (P9, P10, P11) | `references/06-uv.md` | |
| 7 | Final materials, procedural livery, decals (P12) | `references/07-materials-livery.md` | **yes: textured renders** |
| 8 | Studio renders + rolling rig (P13) | `references/08-render-and-rig.md` | deliver renders / animation |
| 9 | High poly + normal bake (P14, P15, P16), only if wanted | `references/09-highpoly-bake.md` | |

Gates follow the user's established preference: approvals only at big milestones, no long reports. At a
gate, show real images (overlay sheet, clay / material renders, wire) plus a few numbers (faces, quads,
tris, evaluated triangles, dimensions), then stop and ask. Never show an imagined image as a result.

## The core loop (how Claude does "by eye")
He places every vertex by eye in an ortho view and checks it in the others. You do the same with numbers:
1. **Read** coordinates with `scripts/blueprint_tools.py`:
   - `grid --view side|top|front|back [--region=u0,u1,v0,v1] --step 0.02-0.05` gives a labelled metric grid
     over the blueprint. LOOK at it and read the points.
   - `profile --view …` gives outermost-silhouette samples (roof line, plan width, front half-width).
   - Side gives (Y, Z), top gives (Y, X), front/back gives (X, Z). The side view sets height, the top view
     sets depth, front/back verify.
2. **Build** with `scripts/lpc.py`:
   - `add_line`, `cut`, `loop_cut`, `move`, `level`, `relax`, `strip`, `grid_fill`, `face`;
   - `extrude_loop`, `separate`, `mark_sharp`, `finish_shading`, `info`.

   Work in small batches (one feature line or one panel per call) and print the vert ids you'll need again.
   Use `lpc.nearest` / `verts_in` to find them later.
3. **Check** with `scripts/check_views.py`, which overlays the model on all four blueprints using cameras
   that exactly match the image empties. LOOK at it after every group of lines/panels, fix it, and run it again.
   Also run `lpc.info`: no verts on -X, centre verts exactly on 0, no stray tris/ngons on the body. In a live
   session, ortho viewport screenshots work too.
4. When views disagree, split the difference / trust the view that matches the photos, and say so to the
   user. Never distort the car to chase a bad blueprint line.

## Scripts (`<skill>` = this folder; on Windows Git Bash use `$(cygpath -m ~/.claude/skills/blueprint-lowpoly-car)`)
- `prepare_blueprints.py` (system Python + Pillow): `detect` boxes on a sheet, `cut` into four transparent
  line-art PNGs + `blueprint_spec.json`. Handles nose direction and vertical top views.
- `setup_blueprints.py` (Blender): places the empties (course conventions) and writes the pixel→world
  mapping into the spec. Its checks report the scale error per view.
- `blueprint_tools.py` (system Python): `grid`, `profile`, `px2w` (read world coordinates).
- `check_views.py` (Blender, works headless): model-over-blueprint overlays per view + a 2×2 sheet; region zoom supported.
- `lpc.py` (Blender): the course's hand operations as bmesh calls (see its docstring).

Headless call pattern:
```
"<blender.exe>" -b scene.blend --python-exit-code 1 -P <skill>/scripts/setup_blueprints.py -- --spec S --length-mm L --width-mm W --height-mm H --save stage1.blend
```
Over MCP: `import sys; sys.path.insert(0, r"<skill>/scripts"); import importlib, lpc; importlib.reload(lpc)`.
Use the local Blender executable. Keep the original input and save to a new file.

## Non-negotiables (from the videos)
- Scale first. Everything in metres, identity transforms, nose to -Y.
- Body = one mirrored mesh traced as an edge cage before ANY face. No box modelling, no primitive-slab
  bodies, no retopology over a sculpt, no shrinkwrap.
- Quads everywhere on the body; a triangle is only temporary. Openings stay as clean edge loops.
- Never extrude where an edge already exists; insert points with cuts. Few vertices, equal counts on
  partner lines.
- Normals checked after every fill / join / mirror / spin.
- Shading = smooth + hand-marked sharps on real feature lines (arch lips, creases, shut lines, bumper edges,
  recess rims). Auto-sharp by angle only on separated small parts.
- No see-through voids: cap them with the `emptiness` black material. Glass is opaque black (no interior),
  lamp lenses are semi-transparent over chrome reflectors.
- Small round parts use 8 or 10 sides, never 32. Delete buried faces.
- Save a new stage file at every milestone. Report real numbers and show real renders.

