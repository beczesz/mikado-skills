# What belongs on each drawing

Read from the exported sheets of four house renovations by the same office (three finished or signed sets, one running, 2026). „Always" = on all sets that had the sheet. The architect has not reviewed the list yet. For the two site drawings see [site-plan-law.md](site-plan-law.md).

## Every sheet

- **Title block, bottom right, 180 x 40 mm:** DENUMIREA PROIECTULUI, BENEFICIAR, PLANȘA (part + title), FAZA + date, NR. PROIECT, SCARA, ȘEF PROIECT, PROIECTAT / DESENAT, ADRESA IMOBILULUI, NR. PLANȘA, firm and logo. Stamp and signature are added for the submission.
- The text is typed on each sheet and the Project Info fields are empty, so sheets drift apart: address, cadastral number, phase, project title. Run `sheet_text_check.py` on the PDFs.
- Every colour, hatch or number has a legend on the same sheet.
- A photo sheet or a table has no real scale. Leave the field empty or write „-", not 1:10 or 1:1.
- The law asks for the title block bottom right with these facts in the demolition annex (5); the OAR guide recommends it for all sheets.

## Floor plan

| Part | Existing (RELEVEU) | Proposed (PROPUNERE) |
|---|---|---|
| Three dimension chains outside, inner chains | always | always |
| Room stamp: number, name, area, floor finish | always | always |
| Clear height in a box | always | always |
| Floor level mark | always | always |
| Openings: width / height, sill (hp) | always | always |
| Codes: doors UP, UM, UE; windows FP, FM, FE, FA (second letter = storey: P parter, M mansardă; E and A not confirmed) | no | always, same as in the tables |
| Grid axes, section marks AA, BB | always | always |
| Property line, access arrow | where near | where near |
| Furniture and sanitary fittings | partly | always |
| Existing / new wall told apart, insulation shown | - | always |
| Attic: lines at h = 1.80 m and 1.90 m, „gol peste …" | where present | where present |
| Notes by hand: stove, technical room (CT), step or ramp with its height, void over the living room | where present | where present |
| Attic: height of the low wall („hperete") and clear height under the slope („hinterior") at the wall | where present | where present |
| Roof window: code, size, parapet (hp) beside it | - | where present |
| Slope arrows on terrace, ramp and wet floor | where present | where present |

Check: room names fit the furniture; the sum of areas fits the memoriu; the section marks point the same way as the section titles. In two sets the section behind the proposal sheet „AA" carries the marks „BB, CC": the letters were never renamed after the copy.

## Roof plan

Ridge, eaves, valley and dormer lines; slope arrows with degrees; ridge and eaves levels; chimneys; roof windows with code; the wall line below, dashed; gutters and downpipes; covering material; outer dimensions; axes. Scale 1:50 or 1:75.

## Facade

- Levels in one column: ground, ±0.00, eaves, ridge. Ground line. Axes.
- Numbered finish labels and the matching legend at the top left. The legend is an Archicad **keynote** list. A deleted key prints „#Keynote-Key (Missing)" on the sheet.
- **Existing facade: two legends.** „Materiale utilizate în finisajele fațadei" (numbers) and „Defecte și deteriorări ale fațadei" (letters A to D).
- **Proposed facade: one legend.** „Materiale … fațadei propuse", 01 to 10, with colour codes (NCS) where chosen.
- Neighbour building in outline where it touches.

## Section

Two directions at least, one through the stair. Levels and clear heights, layer lists on leaders, axes, property line, ground hatch, existing and new parts told apart, room names. Details: [section-style.md](section-style.md) and [section-details.md](section-details.md). The law asks for the ground profile, and for both profiles if the ground changes.

## Demolition plan

Yellow = demolished, dark red = new, black = kept, pink = insulation. Old room names yellow, new ones red. Legend. It must show the same building and storey as the title: in one project it showed another building.

## Door and window tables

Code, view with opening direction, size, structural opening, sill height, count, material, glass, colour, room. Read the column **headers** too: in two sets the opening column was headed „Strength Grade", and undefined values print as `<Undefined>`. Every code on the plans has a row, and every row a place on a plan.

Compare the tables with the plans, code by code. In one running project the entrance door was UP-02 on the plan and UP-01 in the table, so most door sizes no longer matched. Also compare the header with the order of the numbers: „H x L" stood over width x height. Also look for:

- roof windows: on the plan they may carry the code (FA-01), in the table the library name (SKY-005). Then nobody can match them. Compare the number of pieces.
- existing openings: they have no code on purpose. Say so in a note.
- codes of a building that has no floor plan of its own.

## Details

A detail is often taken over from an earlier project. That is fine when the build-up is the same. Before you accept it, compare **with this project**: wall and insulation thickness, floor heating yes or no, room name, plinth finish, ground level, foundation depth.

- **Stair, 1:20:** plan, section, railing view, materials, number of steps, riser, tread, 2h + l. Compare with the N rules. The usual stair of the office is 16 steps of 17 x 27 cm, 0.80 to 0.90 m wide: 2h + l = 61 cm, just under the 62 to 64 cm of NP 063. It returns in every project, so ask once if it is a decision.
- **Plinth, 1:20:** wall, plinth and pavement layers, damp proofing, drain, foundation depth.
- **Roof window, 1:10 and 1:20:** view, both sections, labelled membranes.
- **Pergola, terrace roof:** plan, section, part sizes, joints.

## Cross-check between sheets

Go through this list with the finished set. Each point was wrong on at least one real set.

| What | Where it must be equal |
|---|---|
| Ridge and eaves level of each building | facades, sections, roof plan |
| Ceiling level and clear height | floor plan stamp, section |
| Basement floor | basement plan, section, existing and proposed |
| Door and window code and size | plan, table |
| Finish of plinth, wall, roof | facade legend, facade texture, plinth detail, memoriu |
| Wall thickness and layers | plan, section, detail |
| Grid axes | all plans, sections, facades: no axis may be missing between two others |
| Section marks | every section sheet has its mark on every floor plan it cuts |
| Room number | once per storey |
| Unit | metres in dimensions and sill heights, „cm" only in layer lists |

**Every building in the project title** needs its own floor plan, roof plan, facades and one section. A plan of the house whose edge cuts through the annex does not count. The same goes for a mezzanine, a rebuilt barn, a covered parking place and a fence.

**The title must not run into the part name** („PROPUNERE" printed over the sheet title), and legend text must stay left of its colour field.

## Photo and view sheets

- POZE RELEVANTE EXTERIOARE and INTERIOARE: each photo labelled; interior photos with room number and name. Two photos at least must go with the existing site plan.
- PERSPECTIVE GENERALE: the law asks for pictures that show the building **with its neighbours and landscape** (1.4.3 b). A picture on an empty background does not show that.

## Site organisation (permit phase)

On the proposed site plan, one sheet for demolition and one for execution: fence, gate and information board, danger zone, crane or manoeuvre space, routes for workers and vehicles with widths, containers with sizes, material storage, waste container and loading zone, toilet. The OAR guide also recommends: temporary water and power, fire point, wheel washing, excavation zones.

## Set by phase

| Sheet | Proiect de idee | Permit (DTAC, now PAC) |
|---|---|---|
| Location, site plan (both states) | yes | yes |
| Survey: plans, roof, facades, sections, photos | yes | yes |
| Proposal: plans, roof, facades, sections | yes | yes |
| Door and window tables, stair, perspectives | yes | yes |
| Demolition plan | seldom | yes |
| Plinth, roof window, pergola details | seldom | often |
| Site organisation | no | yes |
| Underground and connections plan | no | **mandatory, missing so far** |
