# Project folder and Archicad template

Seen in a shared office archive with 11 top-level folders and in two Archicad files made from the same template (2026). Not confirmed by the architect.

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

- **Survey and proposal are two model copies in one file**, side by side along x or y. Renovation status and filters are not used to separate them, so no rule may trust „Existing / New". Use `--split-x` or `--split-y`.
- Storeys may be named after the wrong level (a view „Demisol (1)" on the sheet PLAN PARTER). Trust the source and the picture.
- Layout Book: `General`, `RELEVEU`, `PROPUNERE`. Masters A4 portrait and A3, A2, A1 landscape, margins 20 mm left and 10 mm elsewhere.
- Views are saved in the root of the View Map. The folders that come with Archicad stay unused.
- View settings of the newer file: layer combination „02 Drafting", pen set „03 Architectural 100" also at 1:50, model view options „03 Building Plans", dimension style „Mikado", renovation filter „00 Show All Elements".
- **Worksheets** hold the location plan, site plan, roof plan, tables, photos. One worksheet can hold several versions side by side, and each sheet crops its own part. So the same view on two sheets is normal, not a mistake.
- One section can hold two marks („BB, CC"), placed twice and cropped.
- Stamps and signature are drawings on their own layer. An „empty" sheet may still show a stamp.
- Facade legends are keynotes in three folders: existing materials, proposed materials, defects.
- Layers: walls, slabs, openings, beams „Structural - Bearing"; roof „Shell - Roof"; furniture „Interior - Furniture"; axes „Structural - Grid"; zones „Model Unit - Zone"; dimensions and levels „Dimensioning - General"; labels „Annotation - Label"; 2D lines and hatches „2D Drafting - General".
- Text: Calibri, mostly 2 mm.
- Project Info is empty and the geographic place is Archicad's start value (rules S12, S13).

## Small template changes that would save the most errors

Proposals. The architect decides.

1. Fill Project Info once (project name, number, client, address, cadastral number, phase) and put autotexts in the title block of the masters. Then no sheet can keep an old address.
2. Set the place, the north and the absolute level of ±0.00 from the survey, once.
3. Correct the misspelled fixed texts once in the template, not in each project.
4. Rename the opening column in the window table and give undefined fields a dash.
5. Add the three plan bases and the table block of [site-plan-law.md](site-plan-law.md).
