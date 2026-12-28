# Mikado dashboard

A status board for the projects of a small architecture office. Every project is a row of twelve phases, from the survey to the closing. The page is in Hungarian. It runs on your own computer and needs only Node.js 20 or newer, no packages.

```bash
npm run sample
```

This opens <http://localhost:4321> with five invented projects. Changes in the sample are lost when the program stops.

## What can be done on the page

- **Projektek:** what is urgent, then every project in one row. New project.
- **Teendők:** the tasks of all projects by kind. New task.
- **Iratok:** every permit and study by state, the one asked first at the top, with the days of waiting. More than 15 days is red.
- **Fázisok:** what each phase is, what Claude may take over, and a question to the architect.
- **A project:** edit its facts, tasks, papers, deadlines, risks and log; confirm what was only assumed; leave a note for Claude. Every change can be undone for some seconds.

## Real projects

Keep them in a folder **outside this repository**, which is public. The program refuses a folder inside it. Name the folder in one of these ways:

- `node server.js --data <folder>`
- the variable `MIKADO_DATA`
- a file `dashboard/local.json` (ignored by git): `{ "data": "~/Mikado/dashboard-data" }`

Then `npm start`, or on a Mac a double click on `start.command`. If it runs already, the second start only opens the page. Another port: `--port 4322`.

## The data folder

One JSON file per document. The name of the file is the id: a-z, 0-9 and hyphens.

```
phases/<id>.json     the phases, the same for every project
projects/<id>.json   one project
notes/<id>.json      notes written on the page
history.jsonl        the old content before every change made on the page
backups/<day>/       a copy of everything, taken at the first start or change of the day
trash/               what was deleted on the page
```

Copy `sample-data/phases` for a start and look at `sample-data/projects` for complete examples. Dates are `YYYY-MM-DD` (the sample alone may use `@-12`, 12 days ago).

| Field of a project | Values |
|---|---|
| `phase` | id of the phase where the project stands now |
| `phases.<id>` | `state`: `done`, `active`, `waiting`, `todo`, `na` (not needed), `unknown`; `assumed`: true if nobody confirmed it |
| `items[]` | permits and studies. `state`: `received`, `requested`, `draft`, `offer`, `missing`, `expired`, `na`; `source`: where it was read |
| `steps[]` | tasks. `kind`: `decide`, `chase`, `pay`, `do`; `due`, `done`, `doneAt` |
| `log[]` | what went out and came in. `dir`: `out`, `in`, or `change` (written by the page when a state changes); `text`, `who`, `date`. The newest `out` is shown as "last sent" |
| `deadlines[]` | `text`, `date`; `renew`: true if an extension must be asked 30 days before |
| `flags[]` | contradictions and risks, with `source` and `solved` |
| `waiting`, `headline`, `money`, `closed`, `checked` | see the sample |

Every line of `items`, `steps`, `flags`, `deadlines` and `log` has an `id` that is unique in its list. Data from version 0.1 had `sent` in place of `log`; the check names the files that must change.

### Rules for Claude when it edits the files

- Read the file right before you change it: the architect may have changed it on the page. Change only the fields you have a source for.
- Write what the documents say. What is only likely gets `assumed: true`. Do not remove an answer, a note or a confirmed value.
- When a letter goes out or an answer comes in, add a line to `log` and set `waiting`.
- No identity numbers, bank accounts or telephone numbers.
- Afterwards run `npm run check -- --data <folder>`. The open page refreshes by itself.

## Safety

- It listens on 127.0.0.1 only, so other devices, a phone too, cannot open it. There is no password: whoever uses this computer can read it.
- Requests from other sites are refused, and the page loads nothing from the internet.
- A change that started from an old state is refused, so the page and Claude do not overwrite each other.
- The daily copies are in the same folder, so they help against a mistake, not against a broken disk. Keep a copy of the folder elsewhere too.

## Look

The colours, letters and the drawn line come from the design system of the office's website. Every colour stands in `public/tokens.css`. Differences, because this is a work tool: smaller text, and a red for what is late or missing. The logo is not in this repository. The Ysabeau fonts are under the SIL Open Font License (`public/fonts/OFL.txt`).

## Tests

`npm test` works on a temporary copy of the sample.
