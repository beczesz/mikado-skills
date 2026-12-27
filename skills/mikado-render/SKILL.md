---
name: mikado-render
description: "Látványterv Archicad-modellből: IFC-exportból Blenderben (Cycles) fotószerű külső kép készül, valódi égbolttal, fotózott anyagokkal, fűvel és fákkal, ingyenes (CC0) Poly Haven-forrásból. Ellenőrzi, hogy az exportból nem maradt-e ki fal, ablak vagy ajtó. Akkor használd, amikor valaki külső látványképet, látványtervet vagy renderelt képet kér egy Archicad-tervből vagy IFC-fájlból, például: csinálj látványtervet, legyen fotószerű kép a házról, rendereld le a modellt, make a render of the house. Belső térhez, animációhoz és bútorozott képhez nem való."
---

# Mikado render

Makes photo-like exterior still images from an Archicad model: IFC export, conversion with a completeness check, Blender Cycles. In your first line say which version runs: `mikado-render v0.1.0`.

Status: candidate. Tried on one real project (macOS, Archicad 30, Blender 5.3) and on an invented sample house. Not reviewed by the architect yet. Windows is not tested.

## Fixed limits

1. **Never change or save the Archicad project.** Export only, from a working copy. Before and after, compare the size and date of the project file.
2. **Ask before each download and installation** (Blender, Python packages, picture materials). Say the source and the size. The user accepts licence terms and signs in, not you.
3. **A render is not a design document.** Shape, windows and terrain come from the model. Colours, plants and surroundings are assumptions until the architect confirms them. Say this with every picture.
4. **Never invent a missing part of the building.** If something looks wrong or is missing, find out why, then ask.
5. **Project data stays private.** Work in a folder outside this repository. Never commit an IFC, a picture, a settings file of a project or the downloaded materials.

## What is needed

- Blender 5.x from [blender.org](https://www.blender.org/download/) (free, a few hundred MB). On a Mac the program is `Blender.app/Contents/MacOS/Blender`.
- Python with `ifcopenshell` and `numpy`, best in its own environment: `python3 -m venv <folder>/venv`, then `<folder>/venv/bin/pip install ifcopenshell numpy`. If pip finds no package for a very new Python, use an older one, such as 3.12.
- About 380 MB of sky, textures and plants from [Poly Haven](https://polyhaven.com/license). They are CC0: free, also for client work, no credit required.
- For the export: Archicad with the project open. A finished IFC file is enough too.

## Steps

### 1. Ask for what the model does not say

Ask once, in a short list, and start with assumptions if there is no answer:

- which views matter, and is there a photo taken from the same spot;
- roof tile type and colour, plaster and plinth colour, wood species and stain, window colour;
- three or four site photos: street, garden, neighbours, trees;
- is the model current, is anything in it (an old variant, an outbuilding, a survey copy) that must not be in the picture;
- where north is, and which time of day they want.

### 2. Export, and count

1. Ask Archicad for the number of elements by type **for the same scope as the export**: walls, windows, doors.
2. Export the whole project to IFC4 with a new file name. Use the translator **General Parametric Export**.
3. Convert with the counts:

```bash
<venv python> -B "${CLAUDE_SKILL_DIR}/ifc_to_scene.py" model.ifc --out <work folder> --expect Wall=<n> Window=<n> Door=<n>
```

**A difference stops the conversion. Do not wave it through.** An export can lose elements without any message. On the first project the *IFC4 Reference View-based Export* left out 75 of 147 walls: all walls whose building material was an air type, used there for existing walls and for the fence. The picture looked right, and the fence was missing. *General Parametric Export* gave all 147. The area skill saw the same loss with *Exact Geometry Export*. Use `--accept-missing` only when you know which elements are missing and why, and write it in your answer.

Survey and proposal side by side in one file: keep one of them with `--box=x0,y0,x1,y1` (metres). The terrain is always kept. The output prints the building box, which helps to choose the numbers.

### 3. Materials

```bash
python3 -B "${CLAUDE_SKILL_DIR}/get_assets.py"          # lists files and size, downloads nothing
python3 -B "${CLAUDE_SKILL_DIR}/get_assets.py" --yes    # after the user agrees
```

The default folder is `~/mikado-render-assets`, shared by all projects. Another folder: `--out` here, `--assets` in step 4.

### 4. Draft

Copy [scene.example.json](scene.example.json) to the work folder as `settings.json`, and empty `rules`, `exclude`, `patch_pits` and `trees`: they belong to the sample house. Then:

```bash
<blender> -b --factory-startup --disable-autoexec -P "${CLAUDE_SKILL_DIR}/render.py" -- <work folder>/settings.json --view auto-sw
```

- `auto-sw`, `auto-se`, `auto-ne`, `auto-nw` are automatic corner views. The program prints their numbers: copy them to `views` and adjust.
- **One view in each run, one run at a time.** Two views in one process gave thin grass in the second picture, and two processes together fill the memory.
- A draft of 1280 pixels takes well under a minute on a recent Mac. Without a supported graphics card it is much slower.

Read the **material table** that is printed, then look at the picture. Fix lines with `NO MATCH` that are visible, with a rule.

### 5. Settings

| Key | Meaning |
|---|---|
| `views` | name: `from` [x, y] or [x, y, z], `to` [x, y, z], `lens` in mm (24 to 35), `eye` height above the ground (1.65) |
| `rules` | the first match wins. `type`, `name`, `surface`: search patterns for the IFC type, element ID and surface name. `material`: plaster, wood, tile, concrete, grass, frame, metal, glass, color. `color`: "#RRGGBB". `"faces": "up"` puts the material only on upward faces, for a roof that has one surface all round |
| `exclude` | elements to leave out: `box` [x0, y0, x1, y1] and/or `type`, `name` |
| `patch_pits` | boxes [x0, y0, x1, y1] where a hole in the terrain is closed, for example under an excluded building |
| `trees` | [x, y, size] of single trees; `woods`: number of far trees (500); `grass`: tries (230000); `plants`: false for none |
| `sun_from_deg` | where the sun comes from in plan: 0 = +x, 90 = +y, 225 = from lower left |
| `exposure`, `sky`, `ground_z` | brightness (0.55), another HDRI folder, ground height if the model has no terrain |

Coordinates are those of the model in metres. `exclude` hides whole elements, so check that a wide box does not also hide a fence or a wall that belongs in the picture.

### 6. Check, then final

1. Compare the picture with the 3D window or a facade drawing: number of windows, roof edges, plinth, fences, stairs. Look for floating or sunken parts, holes in the terrain, plants inside the house.
2. Final: `--width 2560 --samples 128`. For work by hand in Blender add `--save scene.blend`.
3. If a picture is made again, compare it with the previous one and say what changed.

### 7. Answer

In simple Hungarian: the pictures first; then what comes from the model and what is an assumption; then what the architect has to give for a client version. Never call a picture client-ready while materials are assumed.

## Known limits

- One sky (partly cloudy, sun at 48 degrees). Other times of day need another HDRI from Poly Haven, in the same folder form.
- Interiors stay dark, there are no people, cars or curtains.
- Real neighbours and streets are not made. For that, use site photos and other work.
- Few photographed materials: brick, natural stone and sheet metal roofs show as a plain colour. Say so.
- The join between the terrain of the model and the far ground can show as a step in a wide view. Move the camera closer.

## Changing the program

Run `<venv python> -B test_mikado_render.py`. With `BLENDER` and `RENDER_ASSETS` set it also renders two small pictures. [sample_house.py](sample_house.py) writes the invented house for tests and for a first try.
