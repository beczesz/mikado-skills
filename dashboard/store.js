// File store: one JSON file per document, in <data>/{phases,projects,notes}/<id>.json.
// People edit through the page, Claude edits the files; both are safe because every write checks the revision it started from.
import { createHash, randomUUID } from 'node:crypto';
import { appendFile, mkdir, readdir, readFile, rename, unlink, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

export const COLLECTIONS = ['phases', 'projects', 'notes'];
const ID = /^[a-z0-9][a-z0-9-]{0,79}$/;
export const PHASE_STATES = ['done', 'active', 'waiting', 'todo', 'na', 'unknown'];
export const ITEM_STATES = ['received', 'requested', 'draft', 'offer', 'missing', 'expired', 'na'];
export const STEP_KINDS = ['decide', 'chase', 'pay', 'do'];

export class StoreError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

const isObject = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const isDate = v => v === undefined || v === '' || (/^\d{4}-\d\d-\d\d$/.test(v) && !Number.isNaN(Date.parse(v)));
const revision = text => createHash('sha256').update(text).digest('hex').slice(0, 16);

/** Returns the problems of one document as a list of English sentences; an empty list means it can be shown. */
export function problems(collection, doc) {
  if (!isObject(doc)) return ['the file is not a JSON object'];
  const out = [];
  const text = (o, key, where = '') => { if (typeof o[key] !== 'string' || !o[key]) out.push(`${where}${key} is missing`); };
  if (collection === 'notes') { text(doc, 'project'); text(doc, 'text'); return out; }
  text(doc, 'name');
  if (collection === 'phases') {
    if (doc.skills !== undefined && !Array.isArray(doc.skills)) out.push('skills is not a list');
    return out;
  }
  text(doc, 'phase');
  if (!isObject(doc.phases)) out.push('phases is missing');
  else for (const [id, p] of Object.entries(doc.phases)) if (!PHASE_STATES.includes(p?.state)) out.push(`phases.${id}.state is not known: ${p?.state}`);
  const lists = { items: ['name', ITEM_STATES, 'state'], steps: ['text', STEP_KINDS, 'kind'], flags: ['text'], deadlines: ['text'] };
  for (const [key, [label, allowed, field]] of Object.entries(lists)) {
    if (doc[key] === undefined) continue;
    if (!Array.isArray(doc[key])) { out.push(`${key} is not a list`); continue; }
    const seen = new Set();
    doc[key].forEach((x, i) => {
      const where = `${key}[${i}].`;
      if (!isObject(x)) { out.push(`${key}[${i}] is not an object`); return; }
      text(x, label, where);
      if (key !== 'deadlines') { text(x, 'id', where); if (seen.has(x.id)) out.push(`${where}id is used twice`); seen.add(x.id); }
      if (allowed && !allowed.includes(x[field])) out.push(`${where}${field} is not known: ${x[field]}`);
      for (const d of ['date', 'due']) if (!isDate(x[d])) out.push(`${where}${d} is not a date (YYYY-MM-DD)`);
    });
  }
  if (doc.sent !== undefined && (!isObject(doc.sent) || !isDate(doc.sent.date))) out.push('sent is not correct');
  return out;
}

/** Deep merge for objects; lists and plain values are replaced whole. */
export function merge(base, patch) {
  const out = { ...base };
  for (const [k, v] of Object.entries(patch)) {
    if (k === '__proto__') continue;
    out[k] = isObject(v) && isObject(out[k]) ? merge(out[k], v) : v;
  }
  return out;
}

/** Sample dates are written as "@-12" (12 days ago), so the sample never gets old. */
export function resolveDates(value, now = new Date()) {
  if (Array.isArray(value)) return value.map(v => resolveDates(v, now));
  if (isObject(value)) return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, resolveDates(v, now)]));
  const m = typeof value === 'string' && /^@([+-]\d+)$/.exec(value);
  return m ? localDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + Number(m[1]))) : value;
}
export const localDate = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

const check = (collection, id) => {
  if (!COLLECTIONS.includes(collection) || !ID.test(id)) throw new StoreError(404, 'Unknown document');
};
const refuse = (collection, doc) => {
  const p = problems(collection, doc);
  if (p.length) throw new StoreError(422, p.join('; '));
};

/** Reads every document. A broken file is reported, the others still load. */
async function readFolder(dir, prepare = doc => doc) {
  const state = { errors: [] };
  for (const c of COLLECTIONS) {
    state[c] = [];
    let names = [];
    try { names = await readdir(join(dir, c)); } catch (e) { if (e.code !== 'ENOENT') throw e; }
    for (const name of names.filter(n => n.endsWith('.json') && !n.startsWith('.')).sort()) {
      const id = name.slice(0, -5), file = `${c}/${name}`;
      if (!ID.test(id)) { state.errors.push({ file, text: 'the file name may hold only a-z, 0-9 and hyphens' }); continue; }
      try {
        const text = await readFile(join(dir, c, name), 'utf8'), doc = prepare(JSON.parse(text)), p = problems(c, doc);
        if (p.length) state.errors.push({ file, text: p.join('; ') });
        else state[c].push({ id, rev: revision(text), data: doc });
      } catch (e) { state.errors.push({ file, text: e.message }); }
    }
  }
  return state;
}

/** Store on disk. Writes are queued, atomic (temporary file, then rename) and logged in history.jsonl with the old content. */
export function fileStore(dir) {
  let queue = Promise.resolve();
  const inTurn = job => { const p = queue.then(job); queue = p.catch(() => {}); return p; };
  const path = (c, id) => join(dir, c, `${id}.json`);
  const load = async (c, id) => {
    try { const text = await readFile(path(c, id), 'utf8'); return { text, doc: JSON.parse(text) }; }
    catch (e) { if (e.code === 'ENOENT') throw new StoreError(404, 'Unknown document'); throw e; }
  };
  const log = (action, c, id, before) => appendFile(join(dir, 'history.jsonl'), JSON.stringify({ at: new Date().toISOString(), action, doc: `${c}/${id}`, before }) + '\n');
  const put = async (c, id, doc) => {
    const text = JSON.stringify(doc, null, 1) + '\n', tmp = join(dir, c, `.${id}.${process.pid}.tmp`);
    await mkdir(join(dir, c), { recursive: true });
    await writeFile(tmp, text);
    await rename(tmp, path(c, id));
    return { id, rev: revision(text), data: doc };
  };
  return {
    readAll: () => readFolder(dir),
    update: (c, id, rev, patch) => inTurn(async () => {
      check(c, id);
      if (!isObject(patch)) throw new StoreError(400, 'The change is not an object');
      const { text, doc } = await load(c, id);
      if (revision(text) !== rev) throw new StoreError(409, 'The document changed in the meantime');
      const next = merge(doc, patch);
      refuse(c, next);
      await log('update', c, id, doc);
      return put(c, id, next);
    }),
    create: (c, doc) => inTurn(async () => {
      if (c !== 'notes') throw new StoreError(404, 'Only notes can be created here');
      refuse(c, doc);
      const id = randomUUID();
      await log('create', c, id, null);
      return put(c, id, doc);
    }),
    remove: (c, id) => inTurn(async () => {
      check(c, id);
      if (c !== 'notes') throw new StoreError(404, 'Only notes can be deleted here');
      const { doc } = await load(c, id);
      await log('delete', c, id, doc);
      await unlink(path(c, id));
    }),
  };
}

/** Sample store: the invented projects, changed in memory only. */
export async function sampleStore(dir) {
  const state = await readFolder(dir, doc => resolveDates(doc));
  if (state.errors.length) throw new Error(`Broken sample: ${JSON.stringify(state.errors)}`);
  const find = (c, id) => { check(c, id); const d = state[c].find(x => x.id === id); if (!d) throw new StoreError(404, 'Unknown document'); return d; };
  return {
    readAll: async () => state,
    update: async (c, id, rev, patch) => {
      const d = find(c, id);
      if (!isObject(patch)) throw new StoreError(400, 'The change is not an object');
      if (d.rev !== rev) throw new StoreError(409, 'The document changed in the meantime');
      const next = merge(d.data, patch);
      refuse(c, next);
      return Object.assign(d, { data: next, rev: revision(JSON.stringify(next) + d.rev) });
    },
    create: async (c, doc) => {
      if (c !== 'notes') throw new StoreError(404, 'Only notes can be created here');
      refuse(c, doc);
      const d = { id: randomUUID(), rev: revision(JSON.stringify(doc)), data: doc };
      state.notes.push(d);
      return d;
    },
    remove: async (c, id) => {
      if (c !== 'notes') throw new StoreError(404, 'Only notes can be deleted here');
      state.notes.splice(state.notes.indexOf(find(c, id)), 1);
    },
  };
}
