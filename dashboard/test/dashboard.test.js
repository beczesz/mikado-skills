import assert from 'node:assert/strict';
import { cp, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { request } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { checkDataFolder, createApp } from '../server.js';
import { fileStore, localDate, merge, problems, resolveDates, sampleStore, slug } from '../store.js';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), SAMPLE = join(ROOT, 'sample-data'), ID = 'sample-orchard-house';
let dir, server, base;
const listen = app => new Promise(r => app.listen(0, '127.0.0.1', () => r(`http://127.0.0.1:${app.address().port}`)));
const api = (method, path, body, headers = { 'Content-Type': 'application/json' }) => fetch(`${base}/api/${path}`, { method, headers, body: body && JSON.stringify(body) });
const state = async () => (await api('GET', 'state')).json();
const project = async () => (await state()).projects.find(p => p.id === ID);
const raw = headers => new Promise((ok, no) => request(base + '/api/state', { headers }, r => { r.resume(); ok(r.statusCode); }).on('error', no).end());

before(async () => {
  dir = await mkdtemp(join(tmpdir(), 'mikado-'));
  await cp(SAMPLE, dir, { recursive: true });
  for (const c of ['phases', 'projects']) for (const f of await readdir(join(dir, c))) await writeFile(join(dir, c, f), JSON.stringify(resolveDates(JSON.parse(await readFile(join(dir, c, f), 'utf8')))));
  server = createApp({ store: fileStore(dir), sample: false, dataDir: dir });
  base = await listen(server);
});
after(async () => { server.closeAllConnections(); server.close(); await rm(dir, { recursive: true }); });

test('the sample is complete and its dates move with today', async () => {
  const s = await (await sampleStore(SAMPLE)).readAll();
  assert.equal(s.projects.length, 5); assert.equal(s.phases.length, 12);
  assert.ok(!JSON.stringify(s).includes('"@'));
  assert.equal(resolveDates('@+0'), localDate(new Date()));
});
test('a change is written to the file, the other fields stay, the old content is in the history', async () => {
  const p = await project();
  const r = await api('PATCH', `projects/${ID}`, { rev: p.rev, patch: { phases: { avize: { state: 'done', assumed: false } } } });
  assert.equal(r.status, 200);
  const file = JSON.parse(await readFile(join(dir, 'projects', ID + '.json'), 'utf8'));
  assert.equal(file.phases.avize.state, 'done'); assert.equal(Object.keys(file.phases).length, 12); assert.equal(file.name, p.data.name);
  const last = JSON.parse((await readFile(join(dir, 'history.jsonl'), 'utf8')).trim().split('\n').at(-1));
  assert.equal(last.before.phases.avize.state, 'waiting');
});
test('an old revision is refused, so nobody overwrites the other', async () => {
  const p = await project(), patch = { waiting: 'x' };
  const both = await Promise.all([api('PATCH', `projects/${ID}`, { rev: p.rev, patch }), api('PATCH', `projects/${ID}`, { rev: p.rev, patch: { waiting: 'y' } })]);
  assert.deepEqual(both.map(r => r.status).sort(), [200, 409]);
});
test('a wrong value is refused and the file stays', async () => {
  const p = await project();
  assert.equal((await api('PATCH', `projects/${ID}`, { rev: p.rev, patch: { phases: { cu: { state: 'maybe' } } } })).status, 422);
  assert.equal((await project()).rev, p.rev);
});
test('notes can be added and deleted, phases cannot be deleted', async () => {
  const n = await (await api('POST', 'notes', { project: ID, text: '<b>a</b>', at: '2026-01-01' })).json();
  assert.equal((await state()).notes.length, 1);
  assert.equal((await api('DELETE', 'notes/' + n.id, { rev: 'old' })).status, 409);
  assert.equal((await api('DELETE', 'notes/' + n.id, { rev: n.rev })).status, 200);
  assert.equal((await state()).notes.length, 0);
  assert.equal((await api('DELETE', 'phases/cu', { rev: (await state()).phases.find(f => f.id === 'cu').rev })).status, 404);
});
test('a new project gets a readable file name, and a deleted one goes to the trash folder', async () => {
  const p = { name: 'Őri Új háza', phase: 'intake', phases: { intake: { state: 'active' } } };
  const a = await (await api('POST', 'projects', p)).json(), b = await (await api('POST', 'projects', p)).json();
  assert.deepEqual([a.id, b.id], ['ori-uj-haza', 'ori-uj-haza-2']);
  assert.equal((await api('POST', 'projects', { name: '' })).status, 422);
  for (const x of [a, b]) assert.equal((await api('DELETE', 'projects/' + x.id, { rev: x.rev })).status, 200);
  assert.equal((await readdir(join(dir, 'trash'))).filter(f => f.startsWith('projects-ori-uj-haza')).length, 2);
  assert.equal(slug('***'), 'project');
});
test('the first change of the day is preceded by a copy of everything', async () => {
  const day = join(dir, 'backups', localDate(new Date()));
  const copy = JSON.parse(await readFile(join(day, 'projects', ID + '.json'), 'utf8'));
  assert.equal(copy.phases.avize.state, 'waiting'); assert.equal((await readdir(join(day, 'phases'))).length, 12);
});
test('a broken file is reported and the others still load', async () => {
  await writeFile(join(dir, 'projects', 'broken.json'), '{');
  const s = await state();
  assert.equal(s.projects.length, 5); assert.equal(s.errors[0].file, 'projects/broken.json');
  await rm(join(dir, 'projects', 'broken.json'));
});
test('a file changed on disk reaches the open page', async () => {
  const stop = new AbortController(), r = await fetch(base + '/api/events', { signal: stop.signal }), reader = r.body.getReader();
  await reader.read();
  await new Promise(ok => setTimeout(ok, 300));
  const file = join(dir, 'projects', ID + '.json');
  await writeFile(file, (await readFile(file, 'utf8')) + '\n');
  const wait = setTimeout(() => stop.abort(), 5000), { value } = await reader.read();
  clearTimeout(wait); assert.match(new TextDecoder().decode(value), /changed/); stop.abort();
});
test('foreign hosts, foreign sites, form posts and paths outside the page are refused', async () => {
  assert.equal(await raw({ host: 'evil.example' }), 403);
  assert.equal(await raw({ origin: 'https://evil.example' }), 403);
  assert.equal((await api('POST', 'notes', { project: ID, text: 'x' }, { 'Content-Type': 'text/plain' })).status, 415);
  for (const p of ['/..%2fpackage.json', '/%2e%2e/server.js', '/..%2f..%2fREADME.md']) assert.equal((await fetch(base + p)).status, 404, p);
  assert.equal((await api('PATCH', 'projects/..%2f..%2fx', { rev: '', patch: {} })).status, 404);
});
test('a data folder inside the public repository is refused', () => {
  assert.throws(() => checkDataFolder(SAMPLE), /public/);
  assert.throws(() => checkDataFolder(join(ROOT, '..')), /public/);
  assert.throws(() => checkDataFolder(join(dir, 'nothing')), /does not exist/);
  assert.ok(checkDataFolder(dir));
});
test('merge replaces lists and keeps the prototype clean', () => {
  assert.deepEqual(merge({ a: { b: 1, c: [1, 2] } }, { a: { c: [3] } }), { a: { b: 1, c: [3] } });
  merge({}, JSON.parse('{"__proto__":{"bad":1}}')); assert.equal({}.bad, undefined);
  assert.ok(problems('projects', { name: 'a', phase: 'cu', phases: {}, steps: [{ id: 's1', text: 'x', kind: 'do', due: '2026-13-45' }] }).length);
  assert.match(problems('projects', { name: 'a', phase: 'cu', phases: {}, sent: {} }).join(), /log/);
});
