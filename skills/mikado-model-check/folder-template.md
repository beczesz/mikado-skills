# Project folder and Archicad template

Seen in a shared office archive with 11 top-level folders and in four Archicad files made from the same template (2026). Not confirmed by the architect.

## Project folder

`<Name>/` holds the PLN and its backup (BPN). Subfolders:

| Folder | Content |
|---|---|
| `CF`, `CI` | land register extract; identity papers (**personal data**: never copy, quote or upload) |
| `CU` | request and the issued certificat de urbanism |
| `TOPO` | surveyor's DWG, coordinate list, photo of the plot |
| `GEO` | geotechnical study with the verifier's report |
| `FELMERES` / `RELEVEU` | hand survey, scans |
| `KEPEK`, `INSPIRACIO` | site photos, ideas |
| `DOKUMENTUMOK` | contract, GDPR, design brief (signed and unsigned), invoices, MEMORIU, COPERTA, BORDEROU, handover note |
| `AVIZE` (with `OAR`) | requests and approvals, one folder for each provider |
| `STATIKA` / `STRUKTURA`, `INSTALATII`, `NZEB` | other disciplines |
| `DWG` | plans exported for them |
| `RAJZOK` | sheet PDFs, `A - nn TITLE.pdf`; signed ones in `SEMNAT` |
| `RENDER` | pictures |

Finished projects move to `ARCHIV/`. A folder that is missing is a hint: no `GEO` or `STATIKA` in a permit project means the study is probably not there.

**Read `CF`, `CU`, `GEO`, `TOPO`, `AVIZE` and the design brief before you write a memoriu or judge a site plan.** They answer most open questions. The PDFs in `RAJZOK` can be older than the PLN: compare the dates.

## Archicad template

- **Survey and proposal are two model copies in one file**, moved by a round distance along x or y (30 or 40 m, for example). In three files practically every wall is „Existing", also the new ones. Renovation filters are not used, so no rule may trust „Existing / New". Either side can be the survey: read the large texts RELEVEU and PROPUNERE.
- **A new project starts from the file of an earlier one.** In one file the complete proposed house of the earlier client was still there: 69 walls, 19 rooms, its own axes and notes, beside the new building. It does not show on the sheets, but it is in the quantities, in the IFC and in the background of facades with unlimited depth (rule M19). Old view names („Demisol", „Mezanin"), old worksheets and the „Building Section" view come from there too.
- Wall materials stand for a hatch, not for the real material: brick walls are „Air Space", plinths, foundations and floors „Timber - Floor". Do not read a build-up, a quantity or a U-value from the model. Take it from the sections and the memoriu (rule M20).
- All rooms are drawn by hand and most have „Calculated Area" 0. The stamp prints the measured area. The zone height is not maintained.
- The survey points can be on their own storey („Teren", below the ground floor): spot heights, eaves heights of the neighbours („I.C. = 5.40 m"), contour lines on the surveyor's layers. Look there first for the absolute level and the heights that the site plan needs.
- „Archicad Library 28" is missing in three files opened with Archicad 30. Look at doors, windows and labels before you export.
- Storeys may be named after the wrong level (a view „Demisol (1)" on the sheet PLAN PARTER). Trust the source and the picture.
- Layout Book: `General`, `RELEVEU`, `PROPUNERE`. Masters A4 portrait and A3, A2, A1 landscape, margins 20 mm left and 10 mm elsewhere.
- Views are saved in the root of the View Map. The folders that come with Archicad stay unused.
- View settings of the newer file: layer combination „02 Drafting", pen set „03 Architectural 100" also at 1:50, model view options „03 Building Plans", dimension style „Mikado", renovation filter „00 Show All Elements".
- **Worksheets** hold the location plan, site plan, roof plan, tables, photos. One worksheet can hold several versions side by side, and each sheet crops its own part. So the same view on two sheets is normal, not a mistake.
- One section can hold two marks („BB, CC"), placed twice and cropped.
- Stamps and signature are drawings on their own layer. An „empty" sheet may still show a stamp.
- Facade legends are keynotes in three folders: existing materials, proposed materials, defects.
- Layers: walls, slabs, openings, beams „Structural - Bearing"; roof „Shell - Roof"; furniture „Interior - Furniture"; axes „Structural - Grid"; zones „Model Unit - Zone"; dimensions and levels „Dimensioning - General"; labels „Annotation - Label"; 2D lines and hatches „2D Drafting - General".
- Text: Calibri, 1.8 to 3 mm; imported survey texts Arial. All plain texts are on the base layer, so they cannot be hidden by layer.
- Project Info is empty and the geographic place is Archicad's start value (rules S12, S13).

## Small template changes that would save the most errors

Proposals. The architect decides.

1. Fill Project Info once (project name, number, client, address, cadastral number, phase) and put autotexts in the title block of the masters. Then no sheet can keep an old address.
2. Set the place, the north and the absolute level of ±0.00 from the survey, once.
3. Correct the misspelled fixed texts once in the template, not in each project.
4. Rename the opening column in the window table and give undefined fields a dash.
5. Keep an empty start file (template) with the views, masters, keynotes and favourites, and start each project from it, not from the last project.
6. Add a brick, a stone and a foundation material that look the same on the drawing as the present ones.
7. Add the three plan bases and the table block of [site-plan-law.md](site-plan-law.md).
