// The page. It draws the whole view from the state of the server and writes back one small change at a time.
const $ = s => document.querySelector(s), main = $('#main'), titleBox = $('#title'), foot = $('#foot'), toast = $('#toast');
const e = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const STATES = { done: 'Kész', active: 'Folyamatban', waiting: 'Várunk rá', todo: 'Hátravan', na: 'Nem kell', unknown: 'Nem tudjuk' };
const ITEMS = { received: 'Megvan', requested: 'Kérve, várunk', draft: 'Piszkozat', offer: 'Ajánlat jött', missing: 'Hiányzik', expired: 'Lejárt', na: 'Nem kell' };
const SKILLS = { candidate: 'jelölt, még nem hagytátok jóvá', progress: 'készül', missing: 'még nincs' };
const KINDS = { decide: 'Eldönteni', chase: 'Sürgetni', pay: 'Fizetni', do: 'Elvégezni' };
const SIGNS = { done: '<path d="M3 8.5l3.2 3.2L13 4.8"/>', active: '<circle class="dot" cx="8" cy="8" r="2.6"/>', waiting: '<path d="M5.5 4v8M10.5 4v8"/>', todo: '', na: '<path d="M4 8h8"/>', unknown: '<path d="M5.6 6a2.4 2.4 0 1 1 3.4 2.2c-.7.3-1 .7-1 1.4M8 12.4v.1"/>' };
const MONTHS = 'jan. febr. márc. ápr. máj. jún. júl. aug. szept. okt. nov. dec.'.split(' ');

const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const date = d => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(d || ''); return m ? `${m[1]}.\u00a0${MONTHS[m[2] - 1]}\u00a0${+m[3]}.` : ''; };
const days = d => Math.round((new Date(d + 'T12:00') - new Date(today() + 'T12:00')) / 864e5);
const byOrder = docs => [...docs].sort((a, b) => (a.data.order ?? 99) - (b.data.order ?? 99));

let state = null, seen = '', failure = '', changes = 0, undo = null, timer = 0;
const draft = {};
const doc = (c, id) => state?.[c].find(d => d.id === id);
const phases = () => state.phases.map(d => ({ ...d.data, id: d.id }));
const projects = () => state.projects.map(d => ({ ...d.data, id: d.id }));

/* ---------- server ---------- */
async function call(method, path, body) {
  const res = await fetch('/api/' + path, { method, headers: { 'Content-Type': 'application/json' }, body: method === 'GET' ? undefined : JSON.stringify(body ?? {}) });
  const value = await res.json();
  if (!res.ok) throw Object.assign(new Error(value.error), { status: res.status });
  return value;
}
async function load() {
  const before = changes;
  try {
    const next = await call('GET', 'state');
    if (before !== changes) return load(); // a change was saved while this answer was on its way
    next.phases = byOrder(next.phases); next.projects = byOrder(next.projects);
    const text = JSON.stringify(next);
    if (text === seen && !failure) return;
    seen = text; state = next; failure = '';
  } catch { failure = 'A dashboard programja nem válaszol. Indítsd el újra, és ez az oldal magától visszajön.'; }
  render();
}
const say = (text, back) => {
  undo = back || null;
  toast.firstChild.textContent = text; toast.lastChild.hidden = !back; toast.hidden = false;
  clearTimeout(timer); timer = setTimeout(() => { toast.hidden = true; }, 8000);
};
async function failed(x) {
  await load();
  say(x.status === 409 ? 'Közben más is módosította. Most a friss állapotot látod, próbáld újra.' : 'Nem mentődött. Próbáld újra.');
  render();
}
/** One change at a time. `change` gets the newest document and returns [patch, patch that undoes it]. */
let queue = Promise.resolve();
function save(c, id, change, message) {
  return queue = queue.then(async () => {
    const d = doc(c, id), [patch, back] = change(d.data);
    const saved = await call('PATCH', `${c}/${id}`, { rev: d.rev, patch });
    changes++; Object.assign(d, saved); seen = ''; render();
    say(message, back && (() => save(c, id, now => {
      if (doc(c, id).rev !== saved.rev) throw Object.assign(new Error('changed'), { status: 409 });
      return [back, null];
    }, 'Visszavonva')));
    return true;
  }).catch(failed);
}
const inList = (key, id, values) => d => [{ [key]: d[key].map(x => x.id === id ? { ...x, ...values } : x) }, { [key]: d[key] }];

/* ---------- pieces ---------- */
const known = s => STATES[s] ? s : 'unknown';
const cell = (p, label = '') => `<span class="c ${known(p?.state)}${p?.assumed ? ' q' : ''}"${label ? ` title="${e(label)}"` : ''}><svg viewBox="0 0 16 16" aria-hidden="true">${SIGNS[known(p?.state)]}</svg></span>`;
const describe = (f, p) => `${f.name}: ${STATES[known(p?.state)]}${p?.assumed ? ' (feltételezés)' : ''}`;
const strip = p => `<span class="strip" role="img" aria-label="${e(phases().map(f => describe(f, p.phases[f.id])).join(', '))}">${phases().map(f => cell(p.phases[f.id], describe(f, p.phases[f.id]))).join('')}</span>`;
const guess = '<span class="guess">Feltételezés</span>';
const due = d => { if (!d) return ''; const n = days(d); return n < 0 ? `<span class="risk">${date(d)}, ${-n} napja esedékes</span>` : n < 4 ? `<span class="risk">${n ? date(d) : 'ma'}</span>` : date(d); };
const options = (o, v) => Object.entries(o).map(([k, l]) => `<option value="${k}"${k === v ? ' selected' : ''}>${l}</option>`).join('');
const area = (id, label, hint, value) => `<label for="${id}">${label}</label><textarea id="${id}" data-draft placeholder="${e(hint)}">${e(draft[id] ?? value ?? '')}</textarea>`;
const expired = p => (p.items || []).filter(i => i.state === 'expired');
const task = (s, named) => {
  const id = `t-${s.p.id}-${s.id}`;
  return `<li class="task${s.done ? ' x' : ''}"><input type="checkbox" id="${id}" data-a="step" data-p="${s.p.id}" data-i="${e(s.id)}"${s.done ? ' checked' : ''}><div><label for="${id}">${e(s.text)}</label><span class="small quiet">${[named ? `<a href="#p-${s.p.id}">${e(s.p.name)}</a>` : KINDS[s.kind], due(s.due)].filter(Boolean).join(' · ')}</span> ${s.assumed ? guess : ''}</div></li>`;
};

/* ---------- views: each returns [title, content] ---------- */
function viewProjects() {
  const all = projects(), open = all.filter(p => !p.closed), closed = all.filter(p => p.closed);
  const steps = open.flatMap(p => p.steps || []).filter(s => !s.done), late = open.filter(p => expired(p).length).length;
  const checked = all.map(p => p.checked || '').sort().at(-1);
  const row = p => `<a class="row" href="#p-${p.id}"><span><h3>${e(p.name)}</h3><span class="quiet">${e(p.title)}</span>${expired(p).length ? `<span class="risk">Lejárt: ${e(expired(p)[0].name)}</span>` : ''}</span>${strip(p)}<span><b>${e(phases().find(f => f.id === p.phase)?.name || 'Ismeretlen fázis')}</b><span class="small quiet">Kire vár: ${e(p.waiting || 'nincs megadva')}</span></span></a>`;
  return ['Tervezési projektek', `<div class="wrap"><p class="lead">${open.length} nyitott projekt, ${steps.length} teendő, ebből ${steps.filter(s => s.kind === 'decide').length} döntés.${late ? ` <span class="risk">${late} projektben lejárt irat van.</span>` : ''}${checked ? ` Az iratokat utoljára ekkor néztük át: ${date(checked)}` : ''}</p>
  <div class="heads" aria-hidden="true"><span></span><span class="strip">${phases().map(f => `<span>${e(f.name)}</span>`).join('')}</span><span></span></div>${open.map(row).join('')}
  <div class="key">${Object.keys(STATES).map(s => `<span>${cell({ state: s })}${STATES[s]}</span>`).join('')}<span>${cell({ state: 'todo', assumed: true })}Szaggatott: feltételezés</span></div>
  ${closed.length ? `<h2>Lezárt</h2>${closed.map(row).join('')}` : ''}</div>`];
}
function viewTasks() {
  const all = projects().filter(p => !p.closed).flatMap(p => (p.steps || []).map(s => ({ ...s, p }))), done = all.filter(s => s.done);
  const groups = Object.keys(KINDS).map(k => [k, all.filter(s => s.kind === k && !s.done).sort((a, b) => (a.due || '9').localeCompare(b.due || '9'))]).filter(([, l]) => l.length);
  return ['Teendők', `<div class="wrap"><p class="lead">Minden nyitott projekt teendője egy helyen. Pipáld ki, ami megvolt.</p>${groups.map(([k, l]) => `<section><h2>${KINDS[k]}</h2><ul>${l.map(s => task(s, true)).join('')}</ul></section>`).join('') || '<p>Nincs nyitott teendő.</p>'}${done.length ? `<h2>Megvolt</h2><ul>${done.map(s => task(s, true)).join('')}</ul>` : ''}</div>`];
}
function viewPhases() {
  const all = phases(), missing = all.filter(f => (f.skills || []).every(s => s.state === 'missing')).length;
  return ['Fázisok', `<div class="wrap"><p class="lead">${all.length} fázis. ${all.length - missing} fázishoz van vagy készül skill, ${missing} fázishoz még nincs. A kérdésekre írt válaszból pontosítjuk a fázist.</p>${all.map(f => `<section class="phase"><div><h2>${e(f.name)}</h2><p class="quiet">${e(f.ro)}</p>${f.assumed ? guess : ''}</div>
  <div class="stack"><p>${e(f.what)}</p><ul class="skills">${(f.skills || []).map(s => `<li><b>${e(s.name)}</b><span class="quiet">${SKILLS[s.state] || ''}</span></li>`).join('')}</ul>
  <div class="pair"><div><h3>Claude átveheti</h3><p>${e(f.ai)}</p></div><div><h3>Nálatok marad</h3><p>${e(f.human)}</p></div></div>
  ${f.rule ? `<p><b>Határidő:</b> ${e(f.rule)}</p>` : ''}${f.evidence ? `<p class="small quiet">Honnan tudjuk: ${e(f.evidence)}</p>` : ''}
  ${f.question ? `<div>${area('q-' + f.id, e(f.question), 'Írd ide röviden, ahogy a valóságban történik', f.answer)}<p class="do"><button type="button" class="main" data-a="answer" data-i="${f.id}">Válasz mentése</button></p></div>` : ''}</div></section>`).join('')}</div>`];
}
function viewProject(p) {
  const sent = p.sent || {}, notes = state.notes.filter(n => n.data.project === p.id).sort((a, b) => (b.data.at || '').localeCompare(a.data.at || ''));
  const { items = [], deadlines = [], flags = [], steps = [] } = p;
  const item = i => `<li class="it"><div><h3>${e(i.name)}</h3><p class="${['missing', 'expired'].includes(i.state) ? 'risk' : ''}">${ITEMS[i.state]}${i.date ? (i.state === 'expired' ? ', kiadva ' : ', ') + date(i.date) : ''}</p>${i.note ? `<p>${e(i.note)}</p>` : ''}${i.source ? `<p class="small quiet">Forrás: ${e(i.source)}</p>` : ''}${i.assumed ? guess : ''}</div><div class="act">${i.assumed ? `<button type="button" data-a="confirm" data-p="${p.id}" data-i="${e(i.id)}" aria-label="${e(i.name)}: így van">Így van</button>` : ''}<select id="i-${p.id}-${e(i.id)}" aria-label="${e(i.name)} állapota" data-a="item" data-p="${p.id}" data-i="${e(i.id)}">${options(ITEMS, i.state)}</select></div></li>`;
  const flag = f => `<li class="task${f.solved ? ' x' : ''}"><input type="checkbox" id="g-${p.id}-${e(f.id)}" data-a="flag" data-p="${p.id}" data-i="${e(f.id)}"${f.solved ? ' checked' : ''}><div><label for="g-${p.id}-${e(f.id)}">${e(f.text)}</label>${f.source ? `<span class="small quiet">Forrás: ${e(f.source)}</span>` : ''}</div></li>`;
  const phase = f => { const c = p.phases[f.id] || { state: 'unknown' }; return `<div class="ph">${cell(c)}<span>${e(f.name)}${f.id === p.phase ? ' <b>(most itt tart)</b>' : ''}${c.assumed ? '<br><span class="small quiet">feltételezés</span>' : ''}</span><select id="h-${p.id}-${f.id}" aria-label="${e(f.name)} állapota" data-a="phase" data-p="${p.id}" data-i="${f.id}">${options(STATES, c.state)}</select></div>`; };
  return [p.name, `<div class="on-sand facts"><dl class="wrap"><div><dt>Utoljára kiment</dt><dd>${sent.text ? `${e(sent.text)}<br><span class="small">${e([sent.to, date(sent.date)].filter(Boolean).join(', '))}</span> ${sent.assumed ? guess : ''}` : 'Nincs rögzítve'}</dd></div><div><dt>Kire vár</dt><dd>${e(p.waiting || 'Nincs megadva')}</dd></div><div><dt>Határidők</dt><dd>${deadlines.map(d => `${e(d.text)}: <span class="${d.date && days(d.date) < 0 ? 'risk' : ''}">${date(d.date)}</span> ${d.assumed ? guess : ''}`).join('<br>') || 'Nincs rögzítve'}</dd></div><div><dt>Pénz</dt><dd>${e(p.money || 'Nincs adat')}</dd></div></dl></div>
  <div class="wrap"><p class="lead">${e(p.headline)}</p><div class="two"><div>
  ${steps.length ? `<h2>Teendők</h2><ul>${steps.map(s => task({ ...s, p })).join('')}</ul>` : ''}
  ${items.length ? `<h2>Avizok és tanulmányok</h2><p class="quiet count">Megvan: ${items.filter(i => i.state === 'received').length}, kell: ${items.filter(i => i.state !== 'na').length}.</p><ul>${items.map(item).join('')}</ul>` : ''}
  ${flags.length ? `<h2>Ellentmondások és kockázatok</h2><ul>${flags.map(flag).join('')}</ul>` : ''}
  </div><div><h2>Fázisok</h2>${phases().map(phase).join('')}
  <div class="now"><label for="now-${p.id}">Most itt tart</label><select id="now-${p.id}" data-a="now" data-p="${p.id}">${options(Object.fromEntries(phases().map(f => [f.id, e(f.name)])), p.phase)}</select></div>
  <p class="do"><button type="button" data-a="close" data-p="${p.id}">${p.closed ? 'Projekt újranyitása' : 'Projekt lezárása'}</button></p>
  <h2>Megjegyzés vagy javítás</h2>${area('n-' + p.id, 'Mi az, ami nem így van?', 'Például: a vízre már nem várunk, tegnap megjött')}<p class="do"><button type="button" class="main" data-a="note" data-p="${p.id}">Megjegyzés mentése</button></p>
  <ul>${notes.map(n => `<li><p>${e(n.data.text)}</p><span class="small quiet">${date(n.data.at)}</span> <button type="button" data-a="unnote" data-i="${n.id}">Törlés</button></li>`).join('')}</ul></div></div></div>`,
  `<a class="back" href="#projects">Vissza a projektekhez</a>`, [p.title, p.kind, p.place, p.number].filter(Boolean).join(' · ')];
}

function render() {
  const hash = location.hash.slice(1), project = state && hash.startsWith('p-') && projects().find(p => p.id === hash.slice(2));
  const name = hash === 'tasks' || hash === 'phases' ? hash : 'projects';
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + name ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  const [title, content, above = '', below = ''] = failure ? ['Nincs kapcsolat', `<div class="wrap"><p class="lead">${failure}</p></div>`]
    : !state ? ['Tervezési projektek', '<div class="wrap"><p class="lead">Betöltés…</p></div>']
    : name === 'tasks' ? viewTasks() : name === 'phases' ? viewPhases() : project ? viewProject(project)
    : !state.projects.length || !state.phases.length ? ['Tervezési projektek', '<div class="wrap"><p class="lead">Még nincs projekt az adatmappában. Kérd meg Claude-ot, hogy olvassa be a projektek mappáit.</p></div>'] : viewProjects();
  const broken = !failure && state?.errors.length ? `<div class="wrap"><div class="broken"><p><b>Ezeket a fájlokat nem tudtam elolvasni, ezért hiányoznak az oldalról:</b></p><ul>${state.errors.map(x => `<li class="small">${e(x.file)}: ${e(x.text)}</li>`).join('')}</ul></div></div>` : '';

  const active = document.activeElement, id = active?.id, range = active?.tagName === 'TEXTAREA' ? [active.selectionStart, active.selectionEnd] : null;
  document.title = `${title} | Mikado`;
  titleBox.innerHTML = `${above}${below ? `<p>${e(below)}</p>` : ''}<h1>${e(title)}</h1>`;
  main.innerHTML = broken + content;
  foot.innerHTML = !state ? '' : state.sample ? '<p>Kitalált mintaprojektek. Kipróbálhatsz mindent: a módosítások a program leállításakor eltűnnek.</p>' : `<p>Az adatok csak ezen a gépen vannak: ${e(state.folder)}</p>`;
  const again = id && main.contains(document.getElementById(id)) && document.getElementById(id);
  if (again) { again.focus({ preventScroll: true }); if (range) again.setSelectionRange(...range); }
}

/* ---------- actions ---------- */
function act(t) {
  const { a, p, i } = t.dataset, value = t.value, on = t.checked;
  if (a === 'step') save('projects', p, inList('steps', i, { done: on }), on ? 'Kipipálva' : 'Újra nyitott');
  if (a === 'flag') save('projects', p, inList('flags', i, { solved: on }), on ? 'Megoldva' : 'Újra nyitott');
  if (a === 'item') save('projects', p, inList('items', i, { state: value, assumed: false, date: today() }), 'Mentve: ' + ITEMS[value]);
  if (a === 'confirm') save('projects', p, inList('items', i, { assumed: false }), 'Megerősítve');
  if (a === 'phase') save('projects', p, d => [{ phases: { [i]: { state: value, assumed: false } } }, { phases: { [i]: d.phases[i] || { state: 'unknown', assumed: false } } }], 'Mentve: ' + STATES[value]);
  if (a === 'now') save('projects', p, d => [{ phase: value }, { phase: d.phase }], 'Mentve');
  if (a === 'close') save('projects', p, d => [{ closed: !d.closed }, { closed: !!d.closed }], doc('projects', p).data.closed ? 'Újranyitva' : 'Lezárva');
  if (a === 'answer') {
    const key = 'q-' + i, text = document.getElementById(key).value.trim();
    if (text === (doc('phases', i).data.answer || '')) return say('Nincs új szöveg');
    save('phases', i, d => [{ answer: text }, { answer: d.answer || '' }], 'Válasz mentve').then(ok => { if (ok) { delete draft[key]; render(); } });
  }
  if (a === 'note') {
    const key = 'n-' + p, text = document.getElementById(key).value.trim();
    if (!text) return say('Előbb írj be valamit');
    call('POST', 'notes', { project: p, text, at: today() }).then(async () => { changes++; delete draft[key]; await load(); render(); say('Megjegyzés mentve'); }, failed);
  }
  if (a === 'unnote') {
    const { data } = doc('notes', i);
    call('DELETE', 'notes/' + i).then(async () => { changes++; await load(); say('Törölve', () => call('POST', 'notes', data).then(load, failed)); }, failed);
  }
}
main.addEventListener('click', x => { const b = x.target.closest('button[data-a]'); if (b) act(b); });
main.addEventListener('change', x => { if (x.target.matches('select[data-a],input[data-a]')) act(x.target); });
main.addEventListener('input', x => { if (x.target.matches('[data-draft]')) draft[x.target.id] = x.target.value; });
toast.lastChild.addEventListener('click', () => { const back = undo; toast.hidden = true; undo = null; back?.(); });
$('.skip').addEventListener('click', x => { x.preventDefault(); main.focus(); });
addEventListener('hashchange', () => { render(); scrollTo(0, 0); });

const events = new EventSource('/api/events');
events.onopen = events.onmessage = load;
events.onerror = load;
load();
