// Forms open in their own place on the page. What is half written stays there when the page is drawn again.
import { app, doc, phases, projects, save, create } from './state.js';
import { DIRECTIONS, ITEMS, KINDS, e, today } from './format.js';

const LISTS = { step: 'steps', item: 'items', deadline: 'deadlines', flag: 'flags', log: 'log' };
const FIELDS = {
  project: () => [
    { name: 'name', label: 'Projekt neve', required: true, hint: 'Ahogy egymás közt hívjátok' },
    { name: 'title', label: 'Mi épül?', hint: 'Például: családi ház bővítése' },
    { name: 'place', label: 'Helység' },
    { name: 'kind', label: 'Munka fajtája', hint: 'Például: teljes tervezés' },
  ],
  facts: () => [
    ...FIELDS.project(),
    { name: 'number', label: 'Szerződés száma' },
    { name: 'waiting', label: 'Kire vár?' },
    { name: 'money', label: 'Pénz', wide: true },
    { name: 'headline', label: 'Hol tart, egy-két mondatban', type: 'area' },
  ],
  step: p => [
    ...(p ? [] : [{ name: 'project', label: 'Projekt', type: 'select', options: Object.fromEntries(projects().filter(x => !x.closed).map(x => [x.id, x.name])), wide: true }]),
    { name: 'text', label: 'Mi a teendő?', type: 'area', required: true },
    { name: 'kind', label: 'Fajtája', type: 'select', options: KINDS, value: 'do' },
    { name: 'due', label: 'Meddig?', type: 'date' },
  ],
  item: () => [
    { name: 'name', label: 'Irat neve', required: true, hint: 'Például: víz és csatorna', wide: true },
    { name: 'state', label: 'Állapota', type: 'select', options: ITEMS, value: 'missing' },
    { name: 'date', label: 'Mikori ez az állapot?', type: 'date' },
    { name: 'note', label: 'Megjegyzés', type: 'area' },
    { name: 'source', label: 'Hol van meg?', hint: 'Mappa vagy irat', wide: true },
  ],
  deadline: () => [
    { name: 'text', label: 'Mi jár le?', required: true },
    { name: 'date', label: 'Mikor?', type: 'date', required: true },
    { name: 'renew', label: 'Hosszabbítani kell, szólj egy hónappal előtte', type: 'check' },
  ],
  flag: () => [
    { name: 'text', label: 'Mi nem egyezik, vagy mi a kockázat?', type: 'area', required: true },
    { name: 'source', label: 'Melyik iratban?', wide: true },
  ],
  log: (p, old) => [
    { name: 'dir', label: 'Merre?', type: 'select', options: DIRECTIONS, value: 'out' },
    { name: 'date', label: 'Mikor?', type: 'date', required: true, value: today() },
    { name: 'text', label: 'Mi ment ki, vagy mi jött be?', type: 'area', required: true },
    { name: 'who', label: 'Kinek, vagy kitől?' },
    ...(old ? [] : [{ name: 'waiting', label: 'Kire várunk ezután?', value: p.waiting }]),
  ],
};
const TITLES = { project: 'Új projekt', facts: 'Adatok szerkesztése', step: 'Új teendő', item: 'Új irat', deadline: 'Új határidő', flag: 'Új ellentmondás', log: 'Kiment vagy bejött valami' };
const SAVED = { step: 'Teendő mentve', item: 'Irat mentve', deadline: 'Határidő mentve', flag: 'Ellentmondás mentve', log: 'Naplóba írva' };

const keyOf = (type, p = '', i = '') => ['f', type, p, i].join('_');
const field = (key, f, old) => {
  const id = `${key}_${f.name}`, value = app.draft[id] ?? old?.[f.name] ?? f.value ?? '', need = f.required ? ' required' : '';
  if (f.type === 'check') return `<div class="field wide check"><input type="checkbox" id="${id}" data-draft${value ? ' checked' : ''}><label for="${id}">${f.label}</label></div>`;
  const input = f.type === 'area' ? `<textarea id="${id}" data-draft rows="2"${need} placeholder="${e(f.hint)}">${e(value)}</textarea>`
    : f.type === 'select' ? `<select id="${id}" data-draft>${Object.entries(f.options).map(([k, l]) => `<option value="${e(k)}"${k === value ? ' selected' : ''}>${e(l)}</option>`).join('')}</select>`
    : `<input type="${f.type || 'text'}" id="${id}" data-draft${need} value="${e(value)}" placeholder="${e(f.hint)}" autocomplete="off">`;
  return `<div class="field${f.wide || f.type === 'area' ? ' wide' : ''}"><label for="${id}">${f.label}${f.required || f.type === 'select' ? '' : ' <span class="quiet">(nem kötelező)</span>'}</label>${input}</div>`;
};

/** The button that opens the form, or the open form. `old` is the thing that is edited; without it the form makes a new one. */
export function form(type, p, old, { button = TITLES[type], quiet = false, name = '' } = {}) {
  const key = keyOf(type, p?.id, type === 'facts' ? '' : old?.id);
  if (!app.forms.has(key)) return `<button type="button" id="open_${key}" data-open="${key}"${quiet ? ' class="plain"' : ''}${name ? ` aria-label="${e(name)}: ${button.toLowerCase()}"` : ''}>${button}</button>`;
  return `<form class="form" id="${key}" data-type="${type}" data-p="${e(p?.id)}" data-i="${type === 'facts' ? '' : e(old?.id)}" aria-label="${button}">${FIELDS[type](p, old).map(f => field(key, f, old)).join('')}
  <div class="wide buttons"><button class="main">Mentés</button><button type="button" data-shut="${key}">Mégse</button>${old && LISTS[type] ? '<button type="button" class="plain risk" data-delete>Törlés</button>' : ''}</div></form>`;
}
export const isOpen = (type, p, old) => app.forms.has(keyOf(type, p?.id, old?.id));

const forget = key => { app.forms.delete(key); for (const k of Object.keys(app.draft)) if (k.startsWith(key + '_')) delete app.draft[k]; };
export function openForm(key) {
  app.forms.add(key); app.render();
  document.getElementById(key)?.querySelector('input,textarea,select')?.focus();
}
export function shutForm(key) {
  forget(key); app.render();
  document.getElementById('open_' + key)?.focus();
}

const newId = list => { let id; do id = Math.random().toString(36).slice(2, 8); while (list.some(x => x.id === id)); return id; };
const busy = new Set();
export async function submitForm(el, deleting = false) {
  const key = el.id, { type } = el.dataset, i = el.dataset.i;
  if (busy.has(key)) return;
  busy.add(key);
  const v = {};
  for (const f of FIELDS[type](doc('projects', el.dataset.p)?.data, i)) { const x = document.getElementById(`${key}_${f.name}`); v[f.name] = f.type === 'check' ? x.checked : x.value.trim(); }
  const p = el.dataset.p || v.project;
  delete v.project;
  let ok;
  // The form is closed before the page is drawn with the saved state, and opened again if the change was refused.
  const drafts = { ...app.draft };
  forget(key);
  if (type === 'project') {
    ok = await create('projects', { ...v, order: Math.max(0, ...projects().map(x => x.order ?? 0)) + 1, phase: phases()[0].id, phases: Object.fromEntries(phases().map((f, n) => [f.id, { state: n ? 'todo' : 'active', assumed: false }])), items: [], steps: [], flags: [], deadlines: [], log: [], closed: false }, 'Projekt létrehozva', made => { location.hash = 'p-' + made.id; });
  } else if (type === 'facts') {
    ok = await save('projects', p, d => [v, Object.fromEntries(Object.keys(v).map(k => [k, d[k] ?? '']))], 'Adatok mentve');
  } else {
    const list = LISTS[type], { waiting, ...own } = v;
    ok = await save('projects', p, d => {
      const now = d[list] || [], patch = {}, back = { [list]: now };
      if (deleting) patch[list] = now.filter(x => x.id !== i);
      else if (i) {
        patch[list] = now.map(x => x.id === i ? { ...x, ...own, assumed: false } : x);
        const before = now.find(x => x.id === i);
        if (type === 'item' && before && before.state !== own.state) { patch.log = [change(d, `${own.name}: ${ITEMS[own.state]}`), ...(d.log || [])]; back.log = d.log || []; }
      } else patch[list] = [...now, { id: newId(now), ...own, assumed: false, ...(type === 'step' ? { done: false } : type === 'flag' ? { solved: false } : {}) }];
      if (waiting !== undefined && waiting !== (d.waiting || '')) { patch.waiting = waiting; back.waiting = d.waiting || ''; }
      return [patch, back];
    }, deleting ? 'Törölve' : SAVED[type]);
  }
  busy.delete(key);
  if (!ok) { Object.assign(app.draft, drafts); app.forms.add(key); app.render(); }
  else if (type !== 'project') document.getElementById('open_' + key)?.focus({ preventScroll: true });
}
/** A line that the page writes in the log by itself. */
export const change = (d, text) => ({ id: newId(d.log || []), date: today(), dir: 'change', text });
