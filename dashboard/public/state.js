// The state of the page, and the way it is read from and written to the server.
export const app = { data: null, failure: '', draft: {}, forms: new Set(), details: new Set(), render() {}, say() {} };
let seen = '', changes = 0;

const byOrder = docs => docs.sort((a, b) => (a.data.order ?? 99) - (b.data.order ?? 99));
export const doc = (c, id) => app.data?.[c].find(d => d.id === id);
export const phases = () => app.data.phases.map(d => ({ ...d.data, id: d.id }));
export const projects = () => app.data.projects.map(d => ({ ...d.data, id: d.id }));

async function call(method, path, body) {
  const res = await fetch('/api/' + path, { method, headers: { 'Content-Type': 'application/json' }, body: method === 'GET' ? undefined : JSON.stringify(body ?? {}) });
  const value = await res.json();
  if (!res.ok) throw Object.assign(new Error(value.error), { status: res.status });
  return value;
}
export async function load() {
  const before = changes;
  try {
    const next = await call('GET', 'state');
    if (before !== changes) return load(); // something was saved while this answer was on its way
    byOrder(next.phases); byOrder(next.projects);
    const text = JSON.stringify(next);
    if (text === seen && !app.failure) return;
    seen = text; app.data = next; app.failure = '';
  } catch { app.failure = 'A dashboard programja nem válaszol. Indítsd el újra, és ez az oldal magától visszajön.'; }
  app.render();
}
async function failed(x) {
  seen = '';
  await load();
  app.say(x.status === 409 ? 'Közben más is módosította. Most a friss állapotot látod, próbáld újra.' : x.status === 422 ? 'Nem mentődött, mert valamelyik adat hibás.' : 'Nem mentődött. Próbáld újra.');
}

/* One change at a time, in the order of the clicks. Every function below gives true when it is saved. */
let queue = Promise.resolve();
const inTurn = job => queue = queue.then(job).then(() => true, x => failed(x).then(() => false));

/** `change` gets the newest document and returns [patch, patch that undoes it]. */
export const save = (c, id, change, message) => inTurn(async () => {
  const d = doc(c, id), [patch, back] = change(d.data);
  const saved = await call('PATCH', `${c}/${id}`, { rev: d.rev, patch });
  changes++; Object.assign(d, saved); seen = ''; app.render();
  app.say(message, back && (() => save(c, id, () => {
    if (doc(c, id)?.rev !== saved.rev) throw Object.assign(new Error('changed'), { status: 409 });
    return [back, null];
  }, 'Visszavonva')));
});
export const create = (c, data, message, then) => inTurn(async () => {
  const made = await call('POST', c, data);
  changes++; await load(); then?.(made);
  app.say(message, () => remove(c, made.id, 'Visszavonva'));
});
export const remove = (c, id, message, undo) => inTurn(async () => {
  const d = doc(c, id);
  await call('DELETE', `${c}/${id}`, { rev: d.rev });
  changes++; await load();
  if (c === 'projects' && location.hash === '#p-' + id) location.hash = 'projects';
  app.say(message, undo && (() => create(c, d.data, 'Visszahozva')));
});
