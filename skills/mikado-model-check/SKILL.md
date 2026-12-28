---
name: mikado-model-check
description: "Csak olvasó Archicad-ellenőrzés: a megnyitott modell és tervcsomag átnézése 38 szabállyal (besorolás, falak adatai, helyiségek, nyílások, kettőzött elemek, üres vagy rossz tervlap, hiányzó homlokzat, metszetlap vagy törvényben kért lap, eltérő pecsétszöveg, román lépcső- és helyiségméretek), magyar jelentéssel. Tartalmazza a Mikado tervlap- és metszetrajzolási módszerét, azt, hogy melyik rajzon mi legyen, és mit kér a 169/2026-os törvény a plan de situație és a plan de încadrare lapon. Akkor használd, amikor valaki Archicad-tervet, modellt vagy tervcsomagot akar ellenőriztetni, például: nézd át a tervet, mi kell a plan de situație lapra, auditáld a modellt, mi hiányzik a tervcsomagból, ellenőrizd kiadás előtt, check the Archicad model."
---

# Mikado model check

Checks the project that is open in Archicad and writes a report in Hungarian. It lists deviations. It never says that a design complies.

In your first line say which version runs: `mikado-model-check v0.7.0`.

## Fixed limits

1. **Read only.** The program may call only the exact commands on its allowlist. Never add a writing command to it. Never save, publish or send Teamwork changes from this skill. A fix is a separate task: preview, the architect's yes, working copy only.
2. **Never open the untouched original project.** Keep it in a folder named `original`; the program refuses a project from such a folder. Use a working copy, or a project that the architect opened.
3. **No approval of compliance.** The architect and the licensed specialists decide about structure, fire safety, regulation and buildability.
4. **An unreadable value is not a defect and not a pass.** It goes under „Nem tudtam eldönteni".
5. **No invented sources or limits.** Every limit in `limits.json` has a source, a status (official, copy, secondary) and a date.
6. **Project data stays private.** The output folder is outside this repository. Never commit a project file, a report or a picture of a drawing.

## Steps

1. Archicad is open with the project, the Tapir add-on is loaded, **the floor plan is in front**, and no dialog is waiting. With a sheet or a section in front Archicad returns no model elements; the program then stops and says so. Do not open, close or switch projects yourself.
2. Run the check (on Windows use `py` or `python` in place of `python3`):

```bash
python3 -B "${CLAUDE_SKILL_DIR}/model_check.py" run --out ~/Documents/archicad-check/<project>
```

   - Survey and proposal side by side in one file (the normal case here): add `--split-y=<y>` (survey below that line, proposal above) or `--split-x=<x>` (survey left of it, proposal right), and `--swap` when the survey is on the other side. Room limits then apply to the proposal only. **Run once without it: the last lines give a `hint` with the right option.** Look at the plan before you use it.
   - M19 names a separate building with no pair. If the architect says it is left over from an earlier project, run again with `--without=x0,y0,x1,y1`: all other results are then cleaner.
   - A second open Archicad answers on another port: add `--port <number>`. The default is 19723.
   - Error 4001 or „not reachable": Archicad is busy or a dialog is open. Wait a few seconds, try once more, then ask.
3. Read `report.md` and `findings.json`. **Before you call something a defect**, look at one flagged element by a second route (another property, the plan, a picture). This is required when a rule flags every element.
4. Check the sheet PDFs, if they are exported: `python3 -B "${CLAUDE_SKILL_DIR}/sheet_text_check.py" <folder with PDFs> --out <same output folder>`. It needs poppler (`pdftotext`, `pdftoppm`). It lists:
   - address, cadastral number, phase, project title or absolute level that differs from sheet to sheet
   - gaps in the sheet numbers, blank sheets, placeholders such as `<Undefined>`
   - scales that are not in the law's list, and scales on tables and photos
   - door and window codes that are on a plan but not in a table, or the reverse, and sizes that differ
   - the highest level on facades, sections and roof plan, when they differ
   - „cm" written after a value in metres
   - with `--borderou <PDF>`: the drawing list against the sheets
   - with `--other <PDF folder of an earlier project>`: drawings copied from that project. A copied detail is normal in the office, a copied plan is a mistake. Look at each one.

   It compares text only. It cannot say which value is right.
5. Read [sheet-method.md](sheet-method.md) and compare the drawing set with it: order, survey and proposal pairs, finished drawings without a sheet. Go through the sheets with [drawing-components.md](drawing-components.md), and the location and site plans with [site-plan-law.md](site-plan-law.md): say for each missing item if it is mandatory or only recommended. Where the documents are: [folder-template.md](folder-template.md). Follow the same method for a new sheet or drawing, with [section-style.md](section-style.md) for sections, [section-details.md](section-details.md) for the drawn build-ups and windows, and [archicad-api-notes.md](archicad-api-notes.md) for the safe order and the known traps. That is a separate, writing task (limit 1).
6. Look at what the program cannot see: is an empty sheet needed at all, are dimensions and labels complete, does each section show the right storey, does the stair arrive where it should, is there daylight and ventilation. Report these as your own observation, not as a program result.
7. Before a permit submission, open every source in `limits.json` again and update `checked_on`. The model may be right while the limit is out of date.
8. Answer in simple Hungarian: the three to five items that matter first, then the questions for the architect, then what was not checked. Link the full report.

## Rules

- **S01-S13 sheets:** empty sheet, sheet title against the real source of the drawing, missing facade, sheet numbers, manual update, saved drawing with no sheet, survey sheet without a proposal pair, out-of-date view name, section without a sheet, missing sheet that the law asks for, misspelled sheet title, empty Project Info, geographic place left at its start value.
- **N01-N05 Romanian limits:** stair width, riser, 2h + l, room and kitchen area, clear height between slabs.
- **M01-M20 model:** ID, classification (it picks the system that is really used), wrong class for doors and windows, wall position, structural function and fire rating, hand-drawn zones, two area values, zero area, zone height, room numbers, overlapping zones, name spelling, very short walls, openings outside the wall, overlapping openings, small wall gaps, duplicates, a separate building with no pair, walls and slabs of an air material.

Unclassified doors and windows (M02) are a question, not a defect: existing and altered joinery seems to be left out of the tables this way. A bare wall opening belongs in „Empty Opening" (M03).

Manual update (S05) is the normal setting in the Mikado files, so it always gives a hit. The useful question is which sheets change when they are updated: see „Trial update" in the sheet method.

M20: the office uses the material „Air Space" for brick walls, probably because its cut fill looks right. So every project gives a hit. It matters when quantities or an IFC are needed. Tell it once, and propose a brick material with the same fill.

S10 reads titles only: a sheet with the right name can still lack mandatory content. S13 is about the model; the law asks for these data on the drawing. One view used on both the existing and the proposed site plan is normal: the worksheet holds both versions and each sheet crops its own.

Known limits: labels that overlap other lines are not seen, look at the sheets; property names are those of the English (INT) Archicad; clear height ignores beams, ceilings and roofs; rooms are recognised by their Romanian name; clashes are not checked.

## Changing the program

Every rule needs a planted defect in `test_model_check.py`. Run `python3 -B test_model_check.py` and `python3 -B test_sheet_text_check.py` from this folder: the clean model must stay silent, and each defect must be caught by its own rule.

## Learning

If a rule was wrong, or the architect corrected the result, propose a line for `CHANGELOG.md` and show it before you write it. Leave out client names, addresses and project data.
