# Mikado sheet method

Read from the Layout Books of four projects made from one template, and from the exported sheets of four (26 to 34 sheets each, 2026). „Seen" was read in the files. „Inferred" is a conclusion that the architect has not confirmed yet. Check both on the next project.

What each drawing must contain: [drawing-components.md](drawing-components.md). Location and site plan with the law: [site-plan-law.md](site-plan-law.md). Folders and template: [folder-template.md](folder-template.md).

## Order (seen)

1. **General:** PLAN DE ÎNCADRARE, PLAN DE SITUAȚIE.
2. **RELEVEU** (existing state): floor plans from the bottom up, roof, facades, sections, POZE RELEVANTE.
3. **PROPUNERE** (proposed state): PLAN DE ÎNCADRARE (two of four sets repeat it), PLAN DE SITUAȚIE, floor plans from the bottom up, roof, facades, sections, PLAN DEMOLARE, door table, window table, details (plinth, stair, roof window), PERSPECTIVE, ORGANIZARE DE ȘANTIER (demolition stage, execution stage).

- Numbers are automatic („A - nn") and run through the whole book. A sheet inserted in the middle renumbers every sheet after it.
- **A gap in the exported numbers is a sheet that is empty or was not exported,** not a wrong number. Look in the Layout Book: in one set the gaps were two empty details and two photo sheets; in another the site plan existed only as a signed scan.
- The part name „General" is printed in the title block of the first two sheets; „PROPUNERE" stands before the title of the proposal sheets.
- Every survey plan, facade and section has a pair in the proposal (inferred as a rule; one of four sets lacks one section). The proposal adds storeys and sheets of its own.
- The proposal plans carry „C1" in the title. Meaning not confirmed.

## Format (seen)

| Content | Scale | Paper |
|---|---|---|
| Location | 1:3000 | A4 portrait |
| Site plan | 1:300 | A3 landscape in three sets, A4 portrait in one |
| Roof plan | 1:50 or 1:75 | A3 landscape |
| Survey plan with a neighbour house | 1:100 | A3 landscape |
| Site organisation | 1:200 | A3 landscape |
| Plans, facades, sections, demolition | 1:50 | A3 landscape; A2 for a wide plan; A4 for a narrow section |
| Plinth and stair detail | 1:20 | A4 or A3 |
| Roof-window detail | 1:10 | same view placed several times, each with its own crop |

- Usable area: A3 390 x 277 mm, A4 180 x 277 mm. The title block takes the bottom right 180 x 40 mm.
- Drawings have no drawing title and no border, are cropped with a frame, and update manually.
- Facade sheets carry a keynote legend (finishes) at the top left and numbered labels on the drawing. Level marks are drawn in the elevation, not on the sheet.
- The automatic grid dimension of an elevation is kept below the ground (about y = -4 m), outside the crop.
- Two short drawings may share one sheet („FAȚADA EST, VEST"; sections AA and BB; ground floor and attic on A2).
- A2 sheets can lack the date in the title block. Dates print in the American order (month/day/year): ask before you change it.

## Views and names (seen)

- One view per sheet and scale, saved directly in the View Map. Archicad adds „(1)", „(2)". In one file the layers are set in the view and no layer combination is used; in the other nearly all views use „02 Drafting". Read the view settings before you make a view.
- **The view name can be out of date.** Check the source of the drawing, not the view name.
- A prepared worksheet can contain the paper frame. A 19.50 x 13.83 m rectangle is the usable A3 area at 1:50. Fit that frame to the sheet.
- Existing and altered doors and windows have no Archicad classification, so they stay out of the joinery tables (inferred; ask before you classify them).

## What to look for

1. Survey sheet without a proposal pair (rule S07), missing facade (S03).
2. Empty sheet (S01) with a finished view waiting for it (S06).
3. Finished detail with no sheet at all (S06). It can also be an abandoned sketch: ask.
4. Drawing from the wrong part or storey (S02), misleading view name (S08).
5. A required sheet that is missing (S10), a misspelled title (S11).
6. Title-block texts that differ from sheet to sheet: export the PDFs and run `sheet_text_check.py`. The API does not give these texts.
7. A section with no sheet (S09). The program does not see a mark that is only drawn on the plan, with no section behind it: compare the marks on the plans with the sheet list.

## Adding a missing sheet

This changes the project, so it is **not** part of the read-only check. Working copy only, with the architect's yes, and no save without a separate yes.

1. Note all sheet numbers. Create the sheet at the **end** of its part, so no number changes. Then ask once if it may go to its logical place (facades stay together), because that renumbers the later sheets. `MoveNavigatorItem` with `previousNavigatorItemId` does it.
2. Copy the format of its nearest relative (same scale, master layout, crop, no title, manual update).
3. Measure first: does the drawing fit the usable area without touching the title block? If not, do not shrink it. Report the size that is needed.
4. After a change in the source, update the drawing and **look at the sheet**. The „up to date" status is not proof. In Archicad 30 a moved automatic grid dimension stayed at its old place on the sheet after several updates; deleting it in the new elevation cleared it.
5. A facade sheet is not finished without its labels: level marks in the elevation (elevation dimension, layer and pens of the neighbour facade), keynote legend at the top left, numbered finish labels copied from a neighbour sheet. Take the number from the surface in the model, not from the look. Leave room for the legend: its white background covers what is under it.
   **Align the labels.** Labels share exact rows (same y) and columns (same x), and level marks stand in one vertical column. Work out the grid first: one main row through the openings with the wall, downpipe and window labels; roof labels in one row; the label above an opening takes the x of that opening's label. Place by coordinates, never by eye. A label stays on its own part; a label with no partner (gutter) keeps its own row but joins a column. Level marks use a decimal point (+0.90, ±0.00). On a computer that shows a comma, give the new marks a custom text with the point; that text does not follow the height, so read it again after a height change. Older sheets hold a frozen picture: compare it with the live view before you update it.
6. Read back: old numbers unchanged, new sheet has its drawing, picture checked.
7. Leave open what only the designer knows: new finishes, terrain, site organisation, which of several versions is valid.
8. Through the API: find each sheet and view by name **and** parent part, and stop unless exactly one matches, because names repeat in RELEVEU and PROPUNERE. Before the first `CreateLayout` or `MoveNavigatorItem`, ask for the yes to save and save the working copy: a sibling id from the other part can crash Archicad.

## Adding a missing section

The look is in [section-style.md](section-style.md), the drawn build-ups in [section-details.md](section-details.md), the API traps in [archicad-api-notes.md](archicad-api-notes.md).

1. Put the live section on the architect's own cut line and keep the viewing direction. Move the new cut line to a layer that is hidden in the sheet views, so the drawn marks stay the only ones on the plans.
2. Take every height from the exact cut of the 3D model, not from bounding boxes.
3. Follow the finished sections of the same project: build-up labels in shared columns and rows, floors and roofs on vertical leaders, walls on horizontal leaders, outer level marks in one column on each side, grid axes above, property line, earth hatch.
4. A label states only a build-up that the architect gave or that the model has. A missing build-up stays without a label and goes on the question list.
5. Zone outlines and the terrain triangles disturb the section. Hide these two layers in the window of the section **before** you create its view: the API cannot change the layers of a view later.
6. Create the sheet at the end, save, then move it.

## Trial update of all sheets

Take a picture of every sheet, update every drawing, take the pictures again, compare, then reopen the saved file without saving. Check that the file hash is the same. A sheet that slides or loses content must be placed again before its real update.

In the first project one of 32 sheets broke (the drawing slid off) and eight changed in content (heights, plinth, terrain, axes, labels). So never update all sheets for good in one step: the architect accepts them one by one.
