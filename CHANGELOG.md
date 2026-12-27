# Changelog

This repository has its own version numbers.

## 0.7.0 (2026-12-27)

- New skill `mikado-render` v0.1.0: photo-like exterior pictures from an Archicad model with Blender and CC0 materials from Poly Haven. Candidate, tried on one project, not reviewed by the architect yet.
- The conversion compares the number of walls, windows and doors with Archicad and stops when something is missing. Lesson: „IFC4 Reference View-based Export" also left out the walls made of an air-type material, and a fence was missing from the first picture.
- `sample_house.py` writes an invented house, so the skill can be tried without a project.

## 0.6.0 (2026-12-27)

- New skill `mikado-area-calc` v0.1.0: built area, total floor area, useful area, POT and CUT, measured from the Archicad walls and again from the exported IFC. Candidate, tried on one project, not reviewed by the architect yet.
- Lesson: the IFC translator „Exact Geometry Export" left out about half of the walls without a warning. „General Parametric Export" wrote all of them.

## 0.5.0 (2026-12-27)

- New skill `mikado-memoriu`: drafts a Romanian architecture memoriu from the drawing set, following Law 169/2026. Candidate, tried on one project, not reviewed by the architect yet.
- `mikado-model-check` is unchanged (0.4.0).

## 0.4.0 (2026-12-27)

First public version of `mikado-model-check`.

- 32 read-only rules for sheets, model and Romanian limits, with a Hungarian report.
- Method notes: sheets, section style, Archicad API.
- New: `section-details.md`, how roof, floor and window details are drawn in a section. Candidate, from one project, not reviewed by the architect yet.
- The program refuses a project from any folder named `original`, and prints Hungarian letters on Windows too.
