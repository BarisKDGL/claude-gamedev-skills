# Claude GameDev Skills

**Build a low-poly car in Blender, one reviewable stage at a time.** The first skill, [blueprint-lowpoly-car](skills/blueprint-lowpoly-car/SKILL.md), helps Claude turn four orthographic drawings into a mirrored vehicle mesh. You review the shape before spending time on wheels, glass and paint.

![Blue R32 study from the front, rear, side and above](gallery/r32.png)

[R32 development log](R32.md) · [Wireframe](gallery/wire.png) · [Source credits](skills/blueprint-lowpoly-car/references/SOURCES.md)

## Try it in Claude Code

1. Install Blender and Python 3. The local checks used Blender 5.3.1. Run `python -m pip install Pillow numpy` in your Python environment. Blender runs the geometry scripts with its own Python.
2. Copy the entire `skills/blueprint-lowpoly-car` directory to `.claude/skills/blueprint-lowpoly-car` in your project. Keep the scripts and references beside SKILL.md. Back up any existing installation first.
3. Start Claude Code in the project. Give it access to a working copy of your drawings and the path to Blender. A single sheet or four separate images will work. Supply the length, width, height and wheelbase in millimetres.
4. Try this prompt with your own measurements and filename.

> Use /blueprint-lowpoly-car with Blueprints/coupe.png. The car is 4580 mm long, 1695 mm wide and 1340 mm tall, with a 2615 mm wheelbase. Work in a new Blender file. Show me the scale checks and the edge cage from all four views. Wait for my review before filling the panels.

## How the geometry takes shape

| Step | What Claude does | What to inspect |
|---|---|---|
| Calibrate | Isolates the four views and converts pixels to metres. | Wheel centres, roof height and ground line. |
| Trace | Joins points along creases on one half of the body. Blender mirrors the other half. | Compare the arch, roof and shoulder in multiple views. |
| Surface | Fills matching edge strips with quads and marks sharp creases. | Look for pinching across the bonnet and rear quarters in a clay render. |
| Detail | Adds glass, lights, trim, wheels and tyres. | Check the wireframe and triangle count before UVs and materials. |

The six Python helpers handle measurement, mesh operations and rendering. Claude still chooses the feature lines and writes vehicle-specific modeling steps. The nine short guides cover the later stages through UVs, materials, rigging and optional baking.

## Run a local check

From the repository root with Blender on your PATH, run

```sh
blender --background --factory-startup --python-exit-code 1 --python tests/smoke.py
```

The test builds a half-panel from four edges, fills it, then checks that the mirrored mesh has two faces, six vertices and a shared centre seam. No car files are required.

## Scope and contributions

The gallery documents a modeling study. Source blueprints, project scenes, third-party course media and game assets are excluded. The construction method draws on [designersoup’s Blender series](skills/blueprint-lowpoly-car/references/SOURCES.md).

Reports from other car shapes are welcome. Include your Blender version, the stage, the measured dimensions and a screenshot you can share. Planned work includes Unity and Unreal Engine blockout tools and free asset packs. This release contains the Blender skill only.
