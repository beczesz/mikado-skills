---
name: mikado-sketch-to-plan
description: "Kézzel rajzolt helyszíni felmérési skiccből méretarányos alaprajzot rajzol (SVG és DXF), ellenőrzi, hogy a felírt méretek összeadódnak-e, és összeveti a skiccet a kész tervvel. Megmutatja, hol lehet elmérés, elírás vagy félreolvasott szám, és kérdéslistát ad az építésznek. Akkor használd, amikor valaki kézi skiccet, felmérési rajzot vagy relevé-vázlatot ad, például: rajzold fel a házat a skiccből, nézd meg, kijönnek-e a méretek, hol mértünk el valamit, hasonlítsd össze a skiccet a tervvel, draw the plan from this survey sketch. Homlokzathoz, tetőhöz és lépcsőhöz még nem való."
---

# Mikado sketch to plan

Turns a hand survey sketch into a scale plan, checks the numbers, and compares the sketch with the drawn plan. In your first line say which version runs: `mikado-sketch-to-plan v0.1.0`.

Status: candidate. Tried on the sketches of four real projects by one architect (nine floor plans). Not reviewed by the architect yet. The DXF was read back by one independent program, not opened in Archicad yet.

## Fixed limits

1. **The written number wins.** A sketch is not to scale. Proportion can raise a question, but it never replaces a number.
2. **Never invent a number to close a chain.** If a part is missing, write it as missing.
3. **Mark every doubtful reading.** A clean drawing hides doubt. Doubtful numbers stay red and go on the question list.
4. **Do not say who made an error.** A difference can be your misreading, a survey slip, or a later decision. If the sheets do not decide it, write "cannot be decided".
5. **The result is a draft for checking.** It does not replace the survey, and nobody builds from it.
6. **Project data stays private.** Sketches, models and results go in the project folder, never in this repository. Do not change the source files.

## Steps

### 1. Prepare the sheets

List what is on each page: floor, building, elevation, notes, repeated scan. Render each page at 300 dpi and turn it upright. Look at the whole page first, then at overlapping enlarged parts. For faint pencil raise the contrast a little at a time: a strong setting deletes thin lines. Compare the result with the original.

### 2. Read the sketch blind

If a drawn plan exists, **do not open it yet**. Somebody who knows the answer reads the answer.

Usual marks in this office, all in cm unless the sheet says otherwise:

| Mark | Meaning |
|---|---|
| hi | clear room height |
| hp | sill height |
| sz, m or h | width and height of an opening |
| fv | wall thickness |
| gerenda, hig | beam, height under the beam |
| csempe, deszka, beton, döngölt | floor finish |

`3,20` and `320` are the same length. For each number write down: value, what it belongs to, where the measurement starts, and how sure you are. Pay attention to:

- overwritten digits, and the pairs 1/7, 3/5, 5/8, 4/9, 0/6;
- **which object the number belongs to.** This caused more errors than the digits. Follow the dimension line to both ends;
- whether an offset starts at the inner corner or at the outer corner;
- walls without a written thickness: put them in `readings` as not written, do not guess silently;
- lines and notes that show a **wish** (new room, terrace, stair) and not the existing house. Keep them in a separate list.

### 3. Write the model

Copy the form of [model.example.json](model.example.json) to the project folder. Lengths are in cm, y grows downwards on the sheet.

| Key | Meaning |
|---|---|
| `rooms` | inner `w` and `h`, clear `height`, `drawn` = size on the picture in pixels, `doubt` = list of doubtful values, `open` = true for a room without walls |
| `at` or `place` | the first room has `at`. The others stand at a `side` (right, left, below, above) `of` a room, with `gap` = wall thickness, `align` start or end, and `shift` |
| `openings` | `room`, `side` N, S, E, W on the sheet (up is N), `offset` from the left or upper corner, or from the other one with `"from": "end"`. `offset: null` = not measured. `wall` = thickness there |
| `chains` | `parts` that must add up to a written `total`. `"soft": true` if it is only a guess that they should be equal |
| `readings` | each doubtful number with `alternatives` and `why` |

Write a chain for each total on the sheet, for each side that is measured in two ways, and for the outside length of two floors above each other. Independent numbers that agree are the best proof of a reading.

### 4. Draw and check

```bash
python3 -B "${CLAUDE_SKILL_DIR}/sketch_plan.py" <project>/ground.json -o <project>/out
```

It writes an SVG picture, a DXF (1 unit = 1 cm) and the list of findings. `problem` is a contradiction in the numbers, `ask` is a question. Dashed openings have no measured position.

Look again at the sheet for each `problem`. Correct the model only if the sheet supports it. Look at the drawing next to the sketch: same room order, same doors, same jogs. **A step in the outer wall can be real.**

Then copy the model and keep the copy unchanged. It is the blind reading.

### 5. Compare with the drawn plan

Only if there is one. Take the sheet of the **existing state** (releveu), not the proposal. Write its values in the form of [final.example.json](final.example.json). Openings without an `id` are called `room.side.number`, for example `bed.N.1`. Then:

```bash
python3 -B "${CLAUDE_SKILL_DIR}/sketch_plan.py" <project>/ground.json -o <project>/compare --final <project>/ground.final.json
```

The red lines in `*.compare.svg` are the drawn plan. An opening that you did not enter moves with its room, so a red opening is a plan value only if you entered it.

Give each difference above the tolerance one `cause`:

| Cause | When |
|---|---|
| misread | after a second look the sheet supports the plan value, or the number belongs to another object |
| survey slip | the sheet is clear, and the number contradicts other numbers on the sheet |
| designer | the sheet is clear and consistent, and the plan differs for a visible reason |
| not written | the sketch does not have the value |
| undecided | everything else. This is a good answer |

The plan can be wrong too. If the sketch has three numbers that agree and the plan differs, say so.

### 6. Answer

In simple Hungarian: first how much of the house could be drawn; then the drawing; then the contradictions, largest first; then short questions that the architect can answer on site, each with the room, the wall and the two numbers. Keep your own misreadings separate from possible survey slips.

## What the first try showed

- The main room sizes read well. Most errors were a number tied to the wrong object, an overwritten digit, or a wall thickness that nobody wrote down.
- Useful checks: a door higher than its room, a total that does not close, two floors with a different outside length.
- The first version of the proportion check gave mostly false alarms, and three suspected numbers were right. It is now looser and has one scale for each direction. These limits were set on the same four projects, so expect to adjust them.

## Tips for the next survey

Give these to the architect if they ask how to make the sketch easier to read:

- write each wall thickness once, and one outside total for each side;
- cross out a wrong number and write it again next to it, do not write over it;
- write at the start of a chain whether it begins at the inner or the outer corner;
- draw wishes in another colour;
- scan pencil in greyscale, a bit darker.

## Known limits

- Right angles only. A skewed wall is drawn straight: say it in the answer.
- No facades, roofs, stairs or sections. Read them, list the numbers, do not draw them.
- All outer walls have one thickness in the drawing.

## Changing the program

Run `python3 -B test_sketch_plan.py`. It needs only Python 3.9 or newer. The examples are an invented house. Never put a real one here.
