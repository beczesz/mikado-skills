// Every view gives { title, back?, body } as HTML text; the page puts it in place.
import { app, phases, projects } from './state.js';
import { form, isOpen } from './forms.js';
import { ANSWER_DAYS, DIRECTIONS, ITEMS, KINDS, RENEW_DAYS, SKILLS, STATES, URGENT_DAYS, addDays, byDate, date, days, e } from './format.js';

const SIGNS = { done: '<path d="M3 8.5l3.2 3.2L13 4.8"/>', active: '<circle class="dot" cx="8" cy="8" r="2.6"/>', waiting: '<path d="M5.5 4v8M10.5 4v8"/>', todo: '', na: '<path d="M4 8h8"/>', unknown: '<path d="M5.6 6a2.4 2.4 0 1 1 3.4 2.2c-.7.3-1 .7-1 1.4M8 12.4v.1"/>' };
const known = s => STATES[s] ? s : 'unknown';
const cell = (p, label = '') => `<span class="c ${known(p?.state)}${p?.assumed ? ' q' : ''}"${label ? ` title="${e(label)}"` : ''}><svg viewBox="0 0 16 16" aria-hidden="true">${SIGNS[known(p?.state)]}</svg></span>`;
const describe = (f, p) => `${f.name}: ${STATES[known(p?.state)]}${p?.assumed ? ' (feltételezés)' : ''}`;
const strip = p => {
  const done = phases().filter(f => p.phases[f.id]?.state === 'done').length, need = phases().filter(f => p.phases[f.id]?.state !== 'na').length;
  return `<span class="strip" role="img" aria-label="${done} kész fázis a ${need} szükségesből">${phases().map(f => cell(p.phases[f.id], describe(f, p.phases[f.id]))).join('')}</span>`;
};
const guess = '<span class="guess">Feltételezés</span>';
const options = (o, v) => Object.entries(o).map(([k, l]) => `<option value="${e(k)}"${k === v ? ' selected' : ''}>${e(l)}</option>`).join('');
const area = (id, label, hint, value) => `<label for="${id}">${label}</label><textarea id="${id}" data-draft placeholder="${e(hint)}">${e(app.draft[id] ?? value ?? '')}</textarea>`;
/** Attributes of a control: what it does, on which project and on which line. */
const does = (a, p, i = '') => `id="${a}_${e(p)}_${e(i)}" data-a="${a}" data-p="${e(p)}" data-i="${e(i)}"`;
const due = d => { if (!d) return ''; const n = days(d); return n < 0 ? `<span class="risk">${date(d)}, ${-n} napja esedékes</span>` : n <= URGENT_DAYS ? `<span class="risk">${n ? date(d) : 'ma'}</span>` : date(d); };

const open = () => projects().filter(p => !p.closed);
const allSteps = () => open().flatMap(p => (p.steps || []).map(s => ({ ...s, p })));
const allItems = () => open().flatMap(p => (p.items || []).map(i => ({ ...i, p })));
const urgent = s => !s.done && s.due && days(s.due) <= URGENT_DAYS;
const projectLink = p => `<a href="#p-${p.id}">${e(p.name)}</a>`;

/* ---------- lines of the lists ---------- */
function step(s, named) {
  if (!named && isOpen('step', s.p, s)) return `<li>${form('step', s.p, s)}</li>`;
  return `<li class="task${s.done ? ' x' : ''}"><input type="checkbox" ${does('step', s.p.id, s.id)}${s.done ? ' checked' : ''}><div><label for="step_${s.p.id}_${e(s.id)}">${e(s.text)}</label><span class="small quiet">${[named ? projectLink(s.p) : KINDS[s.kind], s.done ? '' : due(s.due)].filter(Boolean).join(' · ')}</span> ${s.assumed ? guess : ''}</div>${named ? '' : form('step', s.p, s, { button: 'Szerkesztés', quiet: true, name: s.text })}</li>`;
}
function status(i) {
  const n = i.date ? -days(i.date) : 0;
  if (i.state === 'requested' && i.date) return `Kérve ${date(i.date)} <span class="${n > ANSWER_DAYS ? 'risk' : ''}">${n > 0 ? `${n} napja várunk` : 'ma kértük'}</span>`;
  if (i.state === 'expired') return `<span class="risk">Lejárt</span>${i.date ? `, kiadva ${date(i.date)}` : ''}`;
  return `<span class="${i.state === 'missing' ? 'risk' : ''}">${ITEMS[i.state]}</span>${i.date ? `, ${date(i.date)}` : ''}`;
}
function item(i, named) {
  if (!named && isOpen('item', i.p, i)) return `<li>${form('item', i.p, i)}</li>`;
  return `<li class="it"><div><h3>${e(i.name)}</h3>${named ? `<p>${projectLink(i.p)}</p>` : ''}<p>${status(i)}</p>${i.note ? `<p>${e(i.note)}</p>` : ''}${i.source && !named ? `<p class="small quiet">Forrás: ${e(i.source)}</p>` : ''}${i.assumed ? `<p>${guess} <button type="button" class="plain small" ${does('confirm', i.p.id, i.id)} aria-label="${e(i.name)}: így van">Így van</button></p>` : ''}</div>
  <div class="act"><select ${does('item', i.p.id, i.id)} aria-label="${e(i.name)} állapota">${options(ITEMS, i.state)}</select>${named ? '' : form('item', i.p, i, { button: 'Szerkesztés', quiet: true, name: i.name })}</div></li>`;
}
function deadline(d, p) {
  if (isOpen('deadline', p, d)) return `<li>${form('deadline', p, d)}</li>`;
  const ask = d.renew && addDays(d.date, -RENEW_DAYS), late = days(d.date) < 0;
  return `<li class="line"><div><p>${e(d.text)}: <span class="${late ? 'risk' : ''}">${date(d.date)}</span> ${d.assumed ? guess : ''}</p>${ask && !late ? `<p class="small ${days(ask) <= RENEW_DAYS ? 'risk' : 'quiet'}">Hosszabbítást eddig kérj: ${date(ask)}</p>` : ''}</div>${form('deadline', p, d, { button: 'Szerkesztés', quiet: true, name: d.text })}</li>`;
}
function flag(f, p) {
  if (isOpen('flag', p, f)) return `<li>${form('flag', p, f)}</li>`;
  return `<li class="task${f.solved ? ' x' : ''}"><input type="checkbox" ${does('flag', p.id, f.id)}${f.solved ? ' checked' : ''}><div><label for="flag_${p.id}_${e(f.id)}">${e(f.text)}</label>${f.source ? `<span class="small quiet">Forrás: ${e(f.source)}</span>` : ''}</div>${form('flag', p, f, { button: 'Szerkesztés', quiet: true, name: f.text })}</li>`;
}
function logLine(l, p) {
  if (l.dir === 'change') return `<li class="small quiet">${date(l.date)} · ${e(l.text)}</li>`;
  if (isOpen('log', p, l)) return `<li>${form('log', p, l)}</li>`;
  return `<li class="line"><div><p><b>${DIRECTIONS[l.dir]}:</b> ${e(l.text)}</p><p class="small quiet">${[date(l.date), e(l.who)].filter(Boolean).join(' · ')} ${l.assumed ? guess : ''}</p></div>${form('log', p, l, { button: 'Szerkesztés', quiet: true, name: l.text })}</li>`;
}
const section = (title, content, extra = '') => `<section><h2>${title}</h2>${extra}${content}</section>`;
const list = (lines, empty) => lines.length ? `<ul>${lines.join('')}</ul>` : `<p class="quiet">${empty}</p>`;
/** Finished lines are kept, but folded. */
const folded = (id, title, lines) => lines.length ? `<details id="d_${id}"${app.details.has('d_' + id) ? ' open' : ''}><summary>${title} (${lines.length})</summary><ul>${lines.join('')}</ul></details>` : '';

/** Nothing to do with it any more; what is only assumed stays in sight. */
const settled = i => !i.assumed && ['received', 'na'].includes(i.state);

/* ---------- views ---------- */
export function viewProjects() {
  const all = projects(), now = all.filter(p => !p.closed), closed = all.filter(p => p.closed);
  const steps = allSteps().filter(s => !s.done), hot = steps.filter(urgent).sort(byDate('due')), checked = all.map(p => p.checked || '').sort().at(-1);
  const row = p => {
    const bad = (p.items || []).filter(i => i.state === 'expired'), next = (p.steps || []).filter(s => !s.done).sort(byDate('due'))[0];
    return `<li><a class="row" href="#p-${p.id}"><span><h2>${e(p.name)}</h2><span class="quiet">${e(p.title)}</span>${bad.length ? `<span class="risk">Lejárt: ${e(bad[0].name)}</span>` : ''}</span>${strip(p)}<span class="small"><b>${e(phases().find(f => f.id === p.phase)?.name || 'Ismeretlen fázis')}</b>${p.waiting && !p.closed ? `<span>Kire vár: ${e(p.waiting)}</span>` : ''}${next && !p.closed ? `<span class="quiet">Következő: ${e(next.text)}</span>` : ''}</span></a></li>`;
  };
  return { title: 'Tervezési projektek', body: `
  ${hot.length ? `<section class="on-yellow hot"><div class="wrap"><h2>Most sürgős</h2><ul>${hot.slice(0, 4).map(s => step(s, true)).join('')}</ul>${hot.length > 4 ? `<a class="more" href="#tasks">Még ${hot.length - 4} sürgős teendő</a>` : ''}</div></section>` : ''}
  <div class="wrap"><p class="lead">${now.length} nyitott projekt, ${steps.length} teendő, ebből ${steps.filter(s => s.kind === 'decide').length} döntés.${checked ? ` Az iratokat utoljára ekkor néztük át: ${date(checked)}` : ''}</p>
  <div class="heads" aria-hidden="true"><span></span><span class="strip">${phases().map(f => `<span>${e(f.name)}</span>`).join('')}</span><span></span></div><ul class="rows">${now.map(row).join('')}</ul>
  <div class="key">${Object.keys(STATES).map(s => `<span>${cell({ state: s })}${STATES[s]}</span>`).join('')}<span>${cell({ state: 'todo', assumed: true })}Szaggatott: feltételezés</span></div>
  <div class="add">${form('project')}</div>
  ${closed.length ? `<h2>Lezárt</h2><ul class="rows">${closed.map(row).join('')}</ul>` : ''}</div>` };
}

export function viewTasks() {
  const all = allSteps(), left = all.filter(s => !s.done);
  return { title: 'Teendők', body: `<div class="wrap"><p class="lead">Minden nyitott projekt teendője egy helyen. Pipáld ki, ami megvolt.</p><div class="add">${form('step')}</div>
  ${Object.keys(KINDS).map(k => [k, left.filter(s => s.kind === k).sort(byDate('due'))]).filter(([, l]) => l.length).map(([k, l]) => section(KINDS[k], list(l.map(s => step(s, true))))).join('') || '<p>Nincs nyitott teendő.</p>'}
  ${folded('tasks', 'Megvolt', all.filter(s => s.done).map(s => step(s, true)))}</div>` };
}

export function viewPapers() {
  const all = allItems(), of = s => all.filter(i => i.state === s).sort(byDate('date'));
  const groups = [['expired', 'Lejárt'], ['requested', 'Kértük, várunk rá'], ['offer', 'Ajánlat jött, dönteni kell'], ['draft', 'Piszkozat, nincs beadva'], ['missing', 'Hiányzik']].map(([s, t]) => [t, of(s)]).filter(([, l]) => l.length);
  return { title: 'Iratok', body: `<div class="wrap"><p class="lead">A nyitott projektek avizai és tanulmányai, a legrégebben kért elöl. A hivataloknak általában ${ANSWER_DAYS} napjuk van a válaszra; a környezetvédelemre és a műemlékekre más határidő vonatkozik.</p>
  ${groups.map(([t, l]) => section(t, list(l.map(i => item(i, true))))).join('') || '<p>Nincs nyitott irat.</p>'}
  ${folded('papers', 'Megvan', of('received').map(i => item(i, true)))}</div>` };
}

export function viewPhases() {
  const all = phases(), skill = f => { const s = (f.skills || []).map(x => x.state); return s.includes('candidate') ? 'van jelölt skill' : s.includes('progress') ? 'készül a skill' : 'még nincs skill'; };
  const missing = all.filter(f => skill(f) === 'még nincs skill').length, asked = all.filter(f => f.question && !f.answer).length;
  return { title: 'Fázisok', body: `<div class="wrap"><p class="lead">${all.length} fázis: ${all.length - missing} fázishoz van vagy készül skill, ${missing} fázishoz még nincs.${asked ? ` ${asked} kérdésre várjuk a válaszodat; nyisd ki a fázist, és írd be.` : ''}</p><div class="phases">${all.map(f => {
    const here = open().filter(p => p.phase === f.id), id = 'd_phase-' + f.id;
    return `<details id="${id}"${app.details.has(id) ? ' open' : ''}><summary><span class="name">${e(f.name)}</span><span class="quiet">${e(f.ro)}</span><span class="small">${[skill(f), here.length ? `<b>${here.length} projekt tart itt</b>` : '', f.question ? (f.answer ? 'megválaszolva' : 'kérdés vár') : ''].filter(Boolean).join(' · ')}</span></summary>
    <div class="stack"><p>${e(f.what)} ${f.assumed ? guess : ''}</p>${here.length ? `<p>Most itt tart: ${here.map(projectLink).join(', ')}</p>` : ''}
    <div class="pair"><div><h3>Claude átveheti</h3><p>${e(f.ai)}</p></div><div><h3>Nálatok marad</h3><p>${e(f.human)}</p></div></div>
    <ul class="skills">${(f.skills || []).map(s => `<li><b>${e(s.name)}</b><span class="quiet">${SKILLS[s.state] || ''}</span></li>`).join('')}</ul>
    ${f.rule ? `<p><b>Határidő:</b> ${e(f.rule)}</p>` : ''}${f.evidence ? `<p class="small quiet">Honnan tudjuk: ${e(f.evidence)}</p>` : ''}
    ${f.question ? `<div>${area('q-' + f.id, e(f.question), 'Írd ide röviden, ahogy a valóságban történik', f.answer)}<p class="do"><button type="button" class="main" ${does('answer', '', f.id)}>Válasz mentése</button></p></div>` : ''}</div></details>`;
  }).join('')}</div></div>` };
}

export function viewProject(p) {
  const { items = [], deadlines = [], flags = [], steps = [], log = [] } = p, own = x => ({ ...x, p });
  const sent = log.filter(l => l.dir === 'out').sort((a, b) => (b.date || '').localeCompare(a.date || ''))[0];
  const next = [...deadlines].sort(byDate('date'))[0], lines = [...log].sort((a, b) => (b.date || '').localeCompare(a.date || ''));
  const notes = app.data.notes.filter(n => n.data.project === p.id).sort((a, b) => (b.data.at || '').localeCompare(a.data.at || ''));
  const guessed = phases().filter(f => p.phases[f.id]?.assumed).length;
  const phase = f => { const c = p.phases[f.id] || { state: 'unknown' }; return `<div class="ph">${cell(c)}<span>${e(f.name)}${f.id === p.phase ? ' <b>(most itt tart)</b>' : ''}${c.assumed ? `<br><button type="button" class="plain small" ${does('phaseok', p.id, f.id)} aria-label="${e(f.name)}, ${STATES[known(c.state)]}: így van">Feltételezés. Így van?</button>` : ''}</span><select ${does('phase', p.id, f.id)} aria-label="${e(f.name)} állapota">${options(STATES, known(c.state))}</select></div>`; };
  return { title: p.name, back: true, body: `
  <div class="on-sand facts"><dl class="wrap"><div><dt>Utoljára kiment</dt><dd>${sent ? `${e(sent.text)}<br><span class="small">${[e(sent.who), date(sent.date)].filter(Boolean).join(', ')}</span> ${sent.assumed ? guess : ''}` : 'Nincs rögzítve'}</dd></div><div><dt>Kire vár</dt><dd>${e(p.waiting || 'Nincs megadva')}</dd></div><div><dt>Legközelebbi határidő</dt><dd>${next ? `${e(next.text)}: <span class="${days(next.date) < 0 ? 'risk' : ''}">${date(next.date)}</span>` : 'Nincs rögzítve'}</dd></div><div><dt>Pénz</dt><dd>${e(p.money || 'Nincs adat')}</dd></div></dl></div>
  <div class="wrap"><div class="intro"><p class="lead">${e(p.headline || 'Még nincs leírva, hol tart.')}</p><p class="quiet">${[p.title, p.kind, p.place, p.number].filter(Boolean).map(e).join(' · ')}${p.checked ? `<br><span class="small">Az iratok alapján, ${date(p.checked)}</span>` : ''}</p>${form('facts', p, p)}</div>
  <div class="two"><div>
  ${section('Teendők', list(steps.filter(s => !s.done).sort(byDate('due')).map(s => step(own(s)))
    , 'Nincs nyitott teendő.') + folded(p.id + '-steps', 'Megvolt', steps.filter(s => s.done).map(s => step(own(s)))) + `<div class="add">${form('step', p)}</div>`)}
  ${section('Avizok és tanulmányok', list(items.filter(i => !settled(i)).map(i => item(own(i))), items.length ? 'Minden irat megvan.' : 'Még nincs felírva, milyen irat kell.') + folded(p.id + '-items', 'Megvan, vagy nem kell', items.filter(settled).map(i => item(own(i)))) + `<div class="add">${form('item', p)}</div>`, items.length ? `<p class="quiet count">Megvan: ${items.filter(i => i.state === 'received').length}, kell: ${items.filter(i => i.state !== 'na').length}.</p>` : '')}
  ${section('Határidők', list([...deadlines].sort(byDate('date')).map(d => deadline(d, p)), 'Nincs rögzítve.') + `<div class="add">${form('deadline', p)}</div>`)}
  ${section('Ellentmondások és kockázatok', list(flags.map(f => flag(f, p)), 'Nincs felírva.') + `<div class="add">${form('flag', p)}</div>`)}
  </div><div>
  ${section('Napló', `<div class="add first">${form('log', p)}</div>` + list(lines.slice(0, 5).map(l => logLine(l, p)), 'Még üres. Írd be, ha kiment vagy bejött valami.') + folded(p.id + '-log', 'Régebbi bejegyzések', lines.slice(5).map(l => logLine(l, p))))}
  ${section('Fázisok', `<div class="now"><label for="now_${p.id}_">Most itt tart</label><select ${does('now', p.id)}>${options(Object.fromEntries(phases().map(f => [f.id, f.name])), p.phase)}</select></div>${phases().map(phase).join('')}${guessed > 1 ? `<p class="do"><button type="button" ${does('phaseall', p.id)}>Minden feltételezés így van (${guessed})</button></p>` : ''}`)}
  ${section('Megjegyzés Claude-nak', `${area('n-' + p.id, 'Mi az, ami nem így van?', 'Például: a vízre már nem várunk, tegnap megjött')}<p class="do"><button type="button" class="main" ${does('note', p.id)}>Megjegyzés mentése</button></p><ul>${notes.map(n => `<li class="line"><div><p>${e(n.data.text)}</p><span class="small quiet">${date(n.data.at)}</span></div><button type="button" class="plain" ${does('unnote', p.id, n.id)}>Törlés</button></li>`).join('')}</ul>`)}
  <p class="end"><button type="button" ${does('close', p.id)}>${p.closed ? 'Projekt újranyitása' : 'Projekt lezárása'}</button></p>
  </div></div></div>` };
}
