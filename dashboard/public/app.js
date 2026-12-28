// The page: draws the view of the address, and turns clicks into changes.
import { app, create, doc, load, projects, remove, save } from './state.js';
import { change, openForm, shutForm, submitForm } from './forms.js';
import { viewPapers, viewPhases, viewProject, viewProjects, viewTasks } from './views.js';
import { ITEMS, STATES, e, today } from './format.js';

const $ = s => document.querySelector(s), main = $('#main'), titleBox = $('#title'), foot = $('#foot'), toast = $('#toast');
const VIEWS = { projects: viewProjects, tasks: viewTasks, papers: viewPapers, phases: viewPhases };

function current() {
  const hash = location.hash.slice(1), wrap = text => `<div class="wrap"><p class="lead">${text}</p></div>`;
  if (app.failure) return { title: 'Nincs kapcsolat', body: wrap(app.failure) };
  if (!app.data) return { title: 'Tervezési projektek', body: wrap('Betöltés…') };
  if (!app.data.phases.length) return { title: 'Tervezési projektek', body: wrap('Az adatmappában még nincsenek fázisok. Kérd meg Claude-ot, hogy készítse elő a mappát.') };
  if (hash.startsWith('p-')) {
    const p = projects().find(x => x.id === hash.slice(2));
    return p ? viewProject(p) : { title: 'Nincs ilyen projekt', back: true, body: wrap('Lehet, hogy átnevezték vagy törölték.') };
  }
  return (VIEWS[hash] || viewProjects)();
}

app.render = () => {
  const { title, back, body } = current(), hash = location.hash.slice(1), name = VIEWS[hash] ? hash : 'projects';
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + name ? a.setAttribute('aria-current', back ? 'true' : 'page') : a.removeAttribute('aria-current'));
  const errors = !app.failure && app.data?.errors.length ? `<div class="wrap"><div class="broken"><p><b>Ezeket a fájlokat nem tudtam elolvasni, ezért hiányoznak az oldalról:</b></p><ul>${app.data.errors.map(x => `<li class="small">${e(x.file)}: ${e(x.text)}</li>`).join('')}</ul></div></div>` : '';

  const active = document.activeElement, inside = main.contains(active), id = active?.id, typing = inside && active.matches('textarea,input[type=text]'), range = typing ? [active.selectionStart, active.selectionEnd] : null;
  document.title = `${title} | Mikado`;
  titleBox.innerHTML = `${back ? '<a class="back" href="#projects">Vissza a projektekhez</a>' : ''}<h1 tabindex="-1">${e(title)}</h1>`;
  main.innerHTML = errors + body;
  foot.innerHTML = !app.data ? '' : app.data.sample ? '<p>Kitalált mintaprojektek. Kipróbálhatsz mindent: a módosítások a program leállításakor eltűnnek.</p>' : `<p>Az adatok csak ezen a gépen vannak: ${e(app.data.folder)}</p>`;
  if (!inside) return;
  const again = id && document.getElementById(id);
  if (again) { again.focus({ preventScroll: true }); if (range) again.setSelectionRange(...range); }
  // The control may be gone, or folded away with a finished line.
  if (document.activeElement !== again || !again) main.focus({ preventScroll: true });
};

let undo = null, timer = 0;
const hide = () => { toast.hidden = true; undo = null; };
const wait = () => { clearTimeout(timer); timer = setTimeout(hide, 8000); };
app.say = (text, back) => { undo = back || null; toast.firstElementChild.textContent = text; toast.lastElementChild.hidden = !back; toast.hidden = false; wait(); };
for (const x of ['pointerenter', 'focusin']) toast.addEventListener(x, () => clearTimeout(timer));
for (const x of ['pointerleave', 'focusout']) toast.addEventListener(x, wait);
toast.lastElementChild.addEventListener('click', () => { const back = undo; hide(); back?.(); });

/* ---------- actions ---------- */
const inList = (key, id, values) => d => [{ [key]: d[key].map(x => x.id === id ? { ...x, ...values } : x) }, { [key]: d[key] }];
const DATED = ['received', 'requested', 'draft', 'offer'];
const actions = {
  step: (t, p, i) => save('projects', p, inList('steps', i, { done: t.checked, doneAt: t.checked ? today() : '' }), t.checked ? 'Kipipálva' : 'Újra nyitott'),
  flag: (t, p, i) => save('projects', p, inList('flags', i, { solved: t.checked }), t.checked ? 'Megoldva' : 'Újra nyitott'),
  // A new state gets today's date, and the log keeps when it changed. An expired paper keeps the day it was issued.
  item: (t, p, i) => { const state = t.value; return save('projects', p, d => {
    const old = d.items.find(x => x.id === i), log = d.log || [];
    return [{ items: d.items.map(x => x.id === i ? { ...x, state, assumed: false, date: DATED.includes(state) ? today() : state === 'expired' ? x.date : '' } : x), log: [change(d, `${old.name}: ${ITEMS[state]}`), ...log] }, { items: d.items, log }];
  }, 'Mentve: ' + ITEMS[state]); },
  confirm: (t, p, i) => save('projects', p, inList('items', i, { assumed: false }), 'Megerősítve'),
  phase: (t, p, i) => { const state = t.value; return save('projects', p, d => [{ phases: { [i]: { state, assumed: false } } }, { phases: { [i]: d.phases[i] || { state: 'unknown', assumed: false } } }], 'Mentve: ' + STATES[state]); },
  phaseok: (t, p, i) => save('projects', p, d => [{ phases: { [i]: { assumed: false } } }, { phases: { [i]: { assumed: true } } }], 'Megerősítve'),
  phaseall: (t, p) => save('projects', p, d => { const all = v => ({ phases: Object.fromEntries(Object.entries(d.phases).filter(([, x]) => x.assumed).map(([k]) => [k, { assumed: v }])) }); return [all(false), all(true)]; }, 'Megerősítve'),
  now: (t, p) => { const phase = t.value; return save('projects', p, d => [{ phase }, { phase: d.phase }], 'Mentve'); },
  close: (t, p) => save('projects', p, d => { const log = d.log || []; return [{ closed: !d.closed, log: [change(d, d.closed ? 'Projekt újranyitva' : 'Projekt lezárva'), ...log] }, { closed: !!d.closed, log }]; }, doc('projects', p).data.closed ? 'Újranyitva' : 'Lezárva'),
  answer: async (t, p, i) => {
    const key = 'q-' + i, text = document.getElementById(key).value.trim();
    if (text === (doc('phases', i).data.answer || '')) return app.say('Nincs új szöveg');
    if (await save('phases', i, d => [{ answer: text }, { answer: d.answer || '' }], 'Válasz mentve') && app.draft[key]?.trim() === text) delete app.draft[key];
  },
  note: async (t, p) => {
    const key = 'n-' + p, text = document.getElementById(key).value.trim();
    if (!text) { app.say('Előbb írj be valamit'); return document.getElementById(key).focus(); }
    t.disabled = true;
    delete app.draft[key];
    if (!await create('notes', { project: p, text, at: today() }, 'Megjegyzés mentve')) { app.draft[key] = text; app.render(); }
  },
  unnote: (t, p, i) => remove('notes', i, 'Törölve', true),
};
const act = t => actions[t.dataset.a]?.(t, t.dataset.p, t.dataset.i);

main.addEventListener('click', x => {
  const b = x.target.closest('button');
  if (!b) return;
  if (b.dataset.open) openForm(b.dataset.open);
  else if (b.dataset.shut) shutForm(b.dataset.shut);
  else if ('delete' in b.dataset) submitForm(b.form, true);
  else if (b.dataset.a) act(b);
});
main.addEventListener('submit', x => { x.preventDefault(); submitForm(x.target); });
main.addEventListener('keydown', x => { const f = x.key === 'Escape' && x.target.closest('form'); if (f) shutForm(f.id); });
main.addEventListener('change', x => { if (x.target.matches('select[data-a],input[data-a]')) act(x.target); });
main.addEventListener('input', x => { const t = x.target; if ('draft' in t.dataset) app.draft[t.id] = t.type === 'checkbox' ? t.checked : t.value; });
main.addEventListener('toggle', x => { app.details[x.target.open ? 'add' : 'delete'](x.target.id); }, true);
$('.skip').addEventListener('click', x => { x.preventDefault(); main.focus(); });

// Going back from a project returns to the same place of the list; every other step starts at the top.
const places = {};
let here = location.hash;
addEventListener('hashchange', () => {
  places[here] = scrollY;
  const back = here.startsWith('#p-') && !location.hash.startsWith('#p-');
  here = location.hash;
  app.render();
  $('h1').focus({ preventScroll: true });
  scrollTo(0, back ? places[here] || 0 : 0);
});

const events = new EventSource('/api/events');
events.onopen = events.onmessage = events.onerror = load;
// The words "today" and "3 days" must not stay from yesterday on a page left open.
let day = today();
setInterval(() => { if (day !== today()) { day = today(); app.render(); } }, 60000);
load();
