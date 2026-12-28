#!/usr/bin/env node
// Mikado dashboard: a small local web server without any package. It listens on this computer only.
//   node server.js                       the invented sample projects, nothing is saved
//   node server.js --data <folder>       real projects, from a folder outside this repository
//   node server.js --data <folder> --check   only checks the files
import { spawn } from 'node:child_process';
import { existsSync, readFileSync, realpathSync, statSync, watch } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { homedir } from 'node:os';
import { dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { COLLECTIONS, StoreError, fileStore, sampleStore } from './store.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const PUBLIC = join(HERE, 'public');
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8' };
const HEADERS = {
  'Content-Security-Policy': "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', 'Cache-Control': 'no-store',
};

/** Client data must never land in this public repository. */
export function checkDataFolder(folder, repo = join(HERE, '..')) {
  if (!existsSync(folder) || !statSync(folder).isDirectory()) throw new Error(`The data folder does not exist: ${folder}`);
  const path = relative(realpathSync(repo), realpathSync(folder));
  if (path === '' || (!path.startsWith('..') && !isAbsolute(path))) throw new Error('The data folder is inside this repository, which is public. Choose a folder outside it.');
  return realpathSync(folder);
}

async function body(req) {
  let text = '';
  for await (const part of req) { text += part; if (text.length > 1e6) throw new StoreError(413, 'Too large'); }
  try { return JSON.parse(text || '{}'); } catch { throw new StoreError(400, 'Not JSON'); }
}

export function createApp({ store, sample, dataDir }) {
  const listeners = new Set();
  const tell = () => { for (const res of listeners) res.write('data: changed\n\n'); };
  const send = (res, status, value) => { res.writeHead(status, { ...HEADERS, 'Content-Type': TYPES['.js'].replace('text/javascript', 'application/json') }); res.end(JSON.stringify(value)); };

  const server = createServer(async (req, res) => {
    try {
      // Only pages opened from this computer: stops a foreign site from reaching the server through the browser.
      const port = server.address().port, hosts = [`localhost:${port}`, `127.0.0.1:${port}`];
      if (!hosts.includes(req.headers.host)) throw new StoreError(403, 'Unknown host');
      if (req.headers.origin && !hosts.some(h => req.headers.origin === `http://${h}`)) throw new StoreError(403, 'Unknown origin');
      const { pathname } = new URL(req.url, 'http://localhost');
      const [, api, collection, id] = pathname.split('/');

      if (api === 'api') {
        if (!['GET', 'HEAD'].includes(req.method) && !/^application\/json\b/.test(req.headers['content-type'] || '')) throw new StoreError(415, 'JSON only');
        if (req.method === 'GET' && collection === 'state') return send(res, 200, { ...await store.readAll(), sample, folder: dataDir ? dataDir.replace(homedir(), '~') : '' });
        if (req.method === 'GET' && collection === 'events') {
          res.writeHead(200, { ...HEADERS, 'Content-Type': 'text/event-stream' });
          res.write('retry: 2000\n\n');
          listeners.add(res);
          return void req.on('close', () => listeners.delete(res));
        }
        let result;
        if (req.method === 'PATCH' && id) { const b = await body(req); result = await store.update(collection, id, b.rev, b.patch); }
        else if (req.method === 'POST' && collection && !id) result = await store.create(collection, await body(req));
        else if (req.method === 'DELETE' && id) { const b = await body(req); await store.remove(collection, id, b.rev); result = {}; }
        else throw new StoreError(404, 'Not found');
        send(res, 200, result);
        return tell();
      }

      if (req.method !== 'GET') throw new StoreError(405, 'Not allowed');
      const file = resolve(PUBLIC, '.' + (pathname === '/' ? '/index.html' : decodeURIComponent(pathname)));
      if (!file.startsWith(PUBLIC + sep) || !TYPES[extname(file)] || !existsSync(file)) throw new StoreError(404, 'Not found');
      const content = await readFile(file);
      res.writeHead(200, { ...HEADERS, 'Content-Type': TYPES[extname(file)] });
      res.end(content);
    } catch (e) {
      if (!(e instanceof StoreError)) console.error(e);
      if (!res.headersSent) send(res, e.status || 500, { error: e.status ? e.message : 'Server error' });
    }
  });

  // A file changed by Claude or by hand shows up on the open page.
  if (dataDir) {
    let timer;
    const watcher = watch(dataDir, { recursive: true }, (_, name) => {
      if (!name || !COLLECTIONS.includes(name.split(/[\\/]/)[0]) || !name.endsWith('.json')) return;
      clearTimeout(timer);
      timer = setTimeout(tell, 80);
    });
    server.on('close', () => { clearTimeout(timer); watcher.close(); });
  }
  return server;
}

async function main() {
  const { values } = parseArgs({ options: { data: { type: 'string' }, port: { type: 'string' }, open: { type: 'boolean' }, check: { type: 'boolean' }, sample: { type: 'boolean' } } });
  const localFile = join(HERE, 'local.json');
  const local = existsSync(localFile) ? JSON.parse(readFileSync(localFile, 'utf8')) : {};
  const wanted = values.sample ? '' : values.data || process.env.MIKADO_DATA || local.data || '';
  const dataDir = wanted ? checkDataFolder(resolve(wanted.replace(/^~(?=\/|$)/, homedir()))) : '';
  const store = dataDir ? fileStore(dataDir) : await sampleStore(join(HERE, 'sample-data'));

  if (values.check) {
    const s = await store.readAll(), phaseIds = new Set(s.phases.map(p => p.id));
    const errors = [...s.errors];
    for (const p of s.projects) for (const id of new Set([p.data.phase, ...Object.keys(p.data.phases)])) if (!phaseIds.has(id)) errors.push({ file: `projects/${p.id}.json`, text: `unknown phase: ${id}` });
    for (const e of errors) console.log(`${e.file}: ${e.text}`);
    console.log(`${s.projects.length} projects, ${s.phases.length} phases, ${s.notes.length} notes, ${errors.length} problems`);
    process.exitCode = errors.length ? 1 : 0;
    return;
  }

  if (dataDir) await store.backup();
  const port = Number(values.port || process.env.PORT || local.port || 4321);
  const show = url => {
    const [cmd, args] = process.platform === 'darwin' ? ['open', [url]] : process.platform === 'win32' ? ['cmd', ['/c', 'start', '', url]] : ['xdg-open', [url]];
    spawn(cmd, args, { stdio: 'ignore', detached: true }).on('error', () => {}).unref();
  };
  const server = createApp({ store, sample: !dataDir, dataDir });
  server.on('error', async e => {
    // Started a second time by a double click: show the one that already runs, if it shows the same data.
    if (e.code === 'EADDRINUSE' && values.open) {
      const url = `http://localhost:${port}`, other = await fetch(`${url}/api/state`).then(r => r.json()).catch(() => null);
      if (other?.projects && other.sample === !dataDir && (!dataDir || other.folder === dataDir.replace(homedir(), '~'))) { console.log(`Already running: ${url}`); show(url); process.exit(0); }
    }
    console.error(e.code === 'EADDRINUSE' ? `Port ${port} is taken. Maybe the dashboard already runs: http://localhost:${port}. Another port: --port 4322` : e.message);
    process.exit(1);
  });
  server.listen(port, '127.0.0.1', () => {
    const url = `http://localhost:${port}`;
    console.log(`Mikado dashboard: ${url}\nData: ${dataDir || 'invented sample, changes are not saved'}\nStop: Ctrl+C`);
    if (values.open) show(url);
  });
}
if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) main().catch(e => { console.error(e.message); process.exit(1); });
