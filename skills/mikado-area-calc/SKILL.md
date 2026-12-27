---
name: mikado-area-calc
description: "Területszámítás Archicad-modellből a román memoriuhoz: beépített terület (Ac), összes szintterület (Ad), hasznos terület helyiségenként, POT és CUT, a 169/2026-os törvény szerint. Kétszer mér, az Archicad falaiból és az exportált IFC-ből, és kiírja az eltérést. Akkor használd, amikor valaki területet kér a tervből, például: számold ki a területeket, beépített terület, szintterület, hasznos terület, POT, CUT, suprafața construită, suprafața desfășurată, bilanț teritorial."
---

# Mikado area calculation

Measures the areas of an Archicad model in two independent ways and writes a table for the memoriu. Answer in simple Hungarian, keep the table in Romanian.

In your first line say which version runs: `mikado-area-calc v0.1.0`. Status: candidate, tried on one project, not reviewed by the architect yet.

## Fixed limits

1. **Read only.** Never save, change or publish the Archicad project. The IFC export writes a new file next to the results, never over an existing one.
2. **Use a working copy.** The program refuses a project from a folder named `original`.
3. **Never estimate.** What is not in the model stays `[DE COMPLETAT]`. What comes from a drawing, not from the model, says so in the source column. What contradicts another sheet is `[DE VERIFICAT]`.
4. **No approval.** The two measurements prove the arithmetic, not that the model or the interpretation is right. The architect decides.
5. **Project data stays private.** The output folder and the config are outside this repository.

## Needs

Archicad with the Tapir add-on, and Python 3.9 or newer with three packages, in their own environment:

```bash
python3 -m venv ~/archicad-ifc-venv && ~/archicad-ifc-venv/bin/pip install ifcopenshell shapely numpy
```

On Windows the program is `Scripts\python.exe` inside that folder. Ask before you install.

## Steps

1. **Read.** The floor plan is in front in Archicad and no dialog is open.
   `python "${CLAUDE_SKILL_DIR}/area_calc.py" read --out <folder>`
2. **Draw the plans.** `... plan --out <folder>` writes one SVG per storey with a metre grid. Look at them. Find the existing and the proposed house, extensions, annexes, fences and context boxes.
3. **Export the IFC** with the translator **General Parametric Export**, the whole project. Do not use „Exact Geometry Export": in our test it left out 75 of 147 walls, without a warning. The program counts the walls by their identifier and tells you.
4. **Write the config** next to the results, from [config.example.json](config.example.json):
   - `region`: `[x0, y0, x1, y1]` or a list of points around one building on one storey. `cut_z`: absolute height of the cut, about 1 m above the floor.
   - `parts`: cut lines inside one building, for example old house and extension.
   - `ac`: counts in the built area. `ad`: counts in the floor area, true if left out.
   - `drop_narrower`: removes projections narrower than this, such as a fence that touches the house. `gap`: closes openings in the wall line. `exclude`: the first characters of a wall GUID.
   - `heights` with `floor_z`: room area under the roof above each limit. The part lower than 1.80 m goes into `deduct` by hand.
   - `other`: things that are not in the model, with their source. `null` means unknown; POT and CUT then stay open.
5. **Check.** `... check --out <folder> --ifc <file> --config <file>`. Exit code 2 means a difference over 0.20 m² and 0.5%, or a wall that is missing from the IFC. Find the reason before you use a number.
6. **Compare with the sheets**, by eye: room areas on the plans, building sizes on the site plan, heights on the sections. The program does not do this. A large room that differs from its sheet is often a zone that ran into the next room through an opening.
7. Read [area-rules.md](area-rules.md) and decide what counts. List every own interpretation.
8. Give the short table first, then the differences, then the questions for the architect.

## Known limits

- Straight, vertical walls only. Curved and slanted walls get a warning.
- Walls drawn as other elements (morph, object, curtain wall) are not in the outline. The warning „nem zárnak körbe" can show it.
- Both measurements use the same list of walls, chosen by storey, region and height. A wall on the wrong storey is missing from both, so always look at the plan.
- The height check uses the lowest roof or slab above the floor. Beams and ceilings are not seen. If the model still has the old roof, the result is provisional.
- Covered terraces have no walls: give their slab area in `other`.

## Changing the program

Run `python -B test_area_calc.py` from this folder. The tests use an invented house and need no Archicad.
