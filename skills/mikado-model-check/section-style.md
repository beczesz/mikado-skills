# Mikado section style

Read from two finished sections of one project and used for two new ones in December 2026. The architect has not reviewed the two new ones yet. Read the values again in each new project.

## Look (seen)

| Item | Value |
|---|---|
| Scale, paper | 1:50, A3 landscape, no drawing title |
| Dimensions | only vertical; style „Mikado"; Arial 2.5 mm level marks, 2 mm lengths; slash marker |
| Level marks | from project zero, sign and decimal point: +2.90, ±0.00, -0.34 |
| Room names | Calibri 2 mm, Romanian |
| Build-up labels | Calibri 2 mm with a leader, one layer on each line, top to bottom or outside to inside, with thickness |
| Around the building | grid axes above, „LINIA DE PROPRIETATE" as a dashed line, ground line and earth hatch |

## Label grid

1. Give floor, mezzanine and roof labels one shared column (same x). Put the roof label above the building, the floor label under it.
2. Give wall labels one shared row (same y), with a horizontal leader.
3. Put the outer level marks in one column on each side. Keep inner marks in one column.
4. A label must not touch a stair, railing, furniture or another label. If it does, move it along its own column or row. Look at the sheet at full size: a small overlap is easy to miss.

## What a section must show

- Levels: finished floors, mezzanine, eave, roof top or ridge, ground on both sides.
- Lengths: clear height of each storey in the cut, and the headroom under the lowest beam or collar tie.
- Build-up of each cut floor, wall and roof, if it is known, as a label and as drawn layers ([section-details.md](section-details.md)).
- Room names, axes in the cut, property line.

## Wording (examples, not defaults)

- Terrace: Piatră naturală, Adeziv pentru piatră, Placă beton armat, Membrană bituminoasă, Balast compactat, Folie geotextil, Pământ compactat.
- Cold roof: Țiglă ceramică, Șipcă de lemn, Contrașipci, Folie impermeabilă difuz, Căpriori.
- Exposed mezzanine: Dulap de lemn, Grinzi de lemn aparente.
- Wall: Tencuială decorativă, Termoizolație, Zidărie cărămidă, Tencuială interioară.

Thickness is project data. Take it from the designer or from the model, never from this list.

## Ask, do not guess

- **The material in the model is often a placeholder.** A brick wall can be „Air Space" and a slab „Timber - Floor". Do not write a material from it without marking it as inferred.
- A build-up that nobody gave stays without a label and goes on the question list.
- Structure (rafters, ridge beam, collar ties), headroom decisions and fire data belong to the architect or the engineer. List every dimension that depends on an open decision.
- When a roof becomes thicker, ask whether it grows up or down.

## What follows the model and what does not

A live section follows the model. The ground line, the earth hatch, labels, drawn layers and marks with custom text do not. After each height change, compare them with the model.
