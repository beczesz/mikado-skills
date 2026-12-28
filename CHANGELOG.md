# Changelog

This repository has its own version numbers.

## 0.14.0 (2026-12-28)

The dashboard becomes a tool for daily work, not only a board. Not reviewed by the architect yet.

- `dashboard` v0.2.0: new projects, tasks, papers, deadlines and risks can be added, edited and deleted on the page. Everything can be undone, and a deleted file goes to `trash/`.
- New log for each project: what went out, what came in, to whom and when. A change of a paper's state is written there by itself.
- New page `Iratok`: all permits of all projects with the days of waiting. The first page starts with the urgent tasks.
- What was only assumed can be confirmed with one click. A deadline can warn 30 days before, for the extension.
- A copy of the data every day. A second double click opens the page that already runs.
- Changed data: `log` replaces `sent`, and every deadline has an `id`. The check names the files that must change.

## 0.13.0 (2026-12-28)

Permit papers, a blind test of the memoriu, and three projects followed from the first request to the application. Not reviewed by the architect yet.

- New `mikado-permit-reader` v0.1.0: reads certificates, approvals, registrations and the permit application form into short records. `prepare_pages.py` makes text and pictures of the pages, `check_record.py` finds expired papers, missing papers, wrong quotes and private data.
- `timeline.md` in the same skill: the order of the steps, measured waiting times, what must be read again when the design changes, and the usual mistakes on the application form.
- `mikado-memoriu` v0.4.0: what the blind drafts missed although the papers had it, seven questions for the architect at the start, five new points in the check list.
- Tried on 79 papers of eight projects: 265 of 269 printed values found in a second reading, 90% of the wrong digits put in on purpose were caught.
- Lesson: the longest wait was never at the authority. It was before the registration, before the contract, or after the last approval.
- Lesson: about one tenth of a finished memoriu is in no paper. It is the architect's reasons and the client's wishes, so it must be asked.

## 0.12.0 (2026-12-28)

First program that is not a skill. Not reviewed by the architect yet.

- New `dashboard` v0.1.0: a status board for all projects, on this computer only (Node.js, no packages). Twelve phases, permits and studies, tasks, contradictions, notes.
- It uses the design system of the office's website: colours, the Ysabeau letters (SIL Open Font License) and the drawn line. The logo is not included.
- The repository holds only invented sample projects. The real ones are read from a folder outside it; a folder inside the repository is refused.

## 0.11.0 (2026-12-28)

Two more Archicad files of finished projects read, so four files are known now. Not reviewed by the architect yet.

- `mikado-model-check` v0.7.0, 38 rules. New: M19 a separate building with no pair (found a complete house left over from the file of an earlier project), M20 walls and slabs of an air material.
- New options: `--swap` (the survey is on the other side) and `--without` (leave out a leftover building). A run without a split now prints the option that fits, from the moved copy and from the texts RELEVEU and PROPUNERE.
- `folder-template.md`: how a new project starts from an old file, what the materials really mean, hand-drawn zones, survey storey. Two more proposals for the template.
- `drawing-components.md`: attic and roof-window notes, the usual stair of the office, section letters that stayed from the copy.
- Lesson: the elements of the floor plan cannot be read completely while a sheet is in front. The sections see most of them, not all.

## 0.10.0 (2026-12-27)

Second reading of the same projects, plus tables, details, cover sheets, drawing lists and six older memorii. Not reviewed by the architect yet.

- `sheet_text_check.py` (`mikado-model-check` v0.6.0) also compares door and window codes and sizes with the tables, the highest levels, the scales and the units, finds blank sheets, checks the drawing list (`--borderou`) and finds drawings copied from an earlier project (`--other`).
- `drawing-components.md`: cross-check list between sheets, one drawing set for each building in the title, copied details.
- `mikado-memoriu` v0.3.0: `written-pieces.md` (cover, drawing list, design brief, handover note) and `variants.md` (new house, facade renovation, protected building, old form).
- Lesson: the text of a detail that was copied from an earlier project is about 70 to 90 % the same. Below 70 % the hits were only ordinary facades and tables, so the limit is 70 %.

## 0.9.0 (2026-12-27)

- New skill `mikado-sketch-to-plan` v0.1.0: a scale plan from a hand survey sketch, a check of the written dimensions, and a comparison with the drawn plan. Candidate, tried on the sketches of four projects, not reviewed by the architect yet.
- Lesson: the numbers are mostly readable. The usual error is a number tied to the wrong object. The drawn proportion may raise a question, but it must not replace a written number.

## 0.8.0 (2026-12-27)

Learned from the drawings and memorii of four house renovations of the same office. Not reviewed by the architect yet.

- `mikado-model-check` v0.5.0, 36 rules. New: S10 missing sheet that Law 169/2026 asks for, S11 misspelled sheet title, S12 empty Project Info, S13 geographic place left at its start value. New option `--split-x` for a survey and a proposal side by side along x.
- New program `sheet_text_check.py`: compares address, cadastral number, phase, project title, absolute level and placeholders on the exported sheet PDFs. On real sets it found a neighbour's cadastral number, two addresses, two absolute levels and deleted keynotes.
- New notes: `drawing-components.md` (what belongs on each drawing), `site-plan-law.md` (location and site plan: mandatory, recommended, office practice, proposals), `folder-template.md` (project folder and Archicad template). `sheet-method.md` corrected: the site plan is A3 landscape in most sets.
- `mikado-memoriu` v0.2.0: two forms by phase, leftovers from another project, area table arithmetic, conditions of the CU, geotechnical data.
- Dropped after a look at the pictures: a rule that reported the same view on the existing and the proposed site plan. One worksheet holds both versions, so the rule was wrong on both test projects.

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
