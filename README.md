# Mikado skills

Skills for Claude Code that help an architect who works in Archicad. The skills:

| Skill | What it does |
|---|---|
| [mikado-model-check](skills/mikado-model-check/SKILL.md) | Reads the open Archicad project and writes a Hungarian report: missing or wrong sheets, model data, Romanian stair and room limits. A second small program compares the exported PDFs: title blocks, door and window codes, levels, blank or copied sheets, drawing list. It also holds the office's method: what belongs on each drawing, what Law 169/2026 asks on the location and site plan, sheets, sections, folders. |
| [mikado-memoriu](skills/mikado-memoriu/SKILL.md) | Writes a draft Romanian architecture memoriu from the drawing set, in the office's format and following Law 169/2026. Missing or contradicting data is marked, never invented. Written from one project and compared with ten finished or running memorii. In a blind test on two finished projects the draft gave 78% and 73% of the facts that the papers hold, and no invented number. Not reviewed by the architect yet. |
| [mikado-permit-reader](skills/mikado-permit-reader/SKILL.md) | Reads permit papers, scanned ones too: number, date, expiry, required approvals, limits, conditions. A small program checks every record against a second reading, and compares the papers of one project with each other and with the permit application form. Tried on 79 papers of eight projects, not reviewed by the architect yet. |
| [mikado-area-calc](skills/mikado-area-calc/SKILL.md) | Measures built area, total floor area and useful area per room, for the memoriu. It measures twice, from the Archicad walls and from the exported IFC, and shows the difference. Tried on one project, not reviewed by the architect yet. |
| [mikado-render](skills/mikado-render/SKILL.md) | Makes photo-like exterior pictures from the Archicad model: IFC export, a check that no wall, window or door got lost, then Blender with free CC0 materials. Colours and surroundings are assumptions until the architect confirms them. Tried on one project, not reviewed by the architect yet. |
| [mikado-sketch-to-plan](skills/mikado-sketch-to-plan/SKILL.md) | Draws a scale plan (SVG, DXF) from a hand survey sketch, checks if the written dimensions add up, and compares the sketch with the drawn plan. Tried on the sketches of four projects, not reviewed by the architect yet. |

And one program:

| Program | What it does |
|---|---|
| [dashboard](dashboard/README.md) | A status board in the browser for all running projects: where each one stands in twelve phases, what is waited for, which permit is missing or expired, what went out and came in. Everything can be edited on the page. It runs on your own computer (Node.js 20 or newer, no packages) and has invented sample projects to try. First version, the phases are not reviewed by the architect yet. |

**Magyar telepítési leírás: [INSTALL.hu.md](INSTALL.hu.md)**

- The `mikado-model-check` program only reads. It cannot change, save or publish a project.
- The skills do not approve a design. The architect and the licensed specialists do.
- Tested with Archicad 30 INT and Tapir 3.1.0 on macOS. The tests also run without Archicad. Windows is not tested yet.
- Do not put project files, reports or drawings in this repository. It is public.

`mikado-area-calc` needs the same as `mikado-model-check`, and three Python packages: ifcopenshell, shapely, numpy. `mikado-memoriu` needs only Claude Code. `mikado-permit-reader` needs Python 3.9 or newer and poppler, and tesseract for scanned papers. `mikado-sketch-to-plan` needs Claude Code and Python 3.9 or newer, no packages. `mikado-render` needs [Blender](https://www.blender.org/download/) 5, two Python packages (ifcopenshell, numpy) and about 380 MB of materials from [Poly Haven](https://polyhaven.com/license); none of these is included here. `mikado-model-check` needs (the PDF comparison also needs poppler): Archicad, the [Tapir add-on](https://github.com/ENZYME-APD/tapir-archicad-automation) (separate project, MIT licence, not included here), Python 3.9 or newer, Claude Code.

No licence is chosen yet, so the usual copyright rules apply.
