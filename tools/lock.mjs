// node tools/lock.mjs FOLDER: encrypts every page and the search text with SITE_PASSWORD.
// The lock is inside the files, so it holds on any web host, and also if the host is set up wrongly.
import fs from 'node:fs';
import path from 'node:path';
import { gzipSync } from 'node:zlib';
import { webcrypto as crypto } from 'node:crypto';

const dir = path.resolve(process.argv[2]), password = (process.env.SITE_PASSWORD ?? '').trim();
if (password.replace(/[^a-z0-9]/gi, '').length < 12) throw new Error('SITE_PASSWORD needs at least 12 letters or digits.');
const ROUNDS = 600_000, salt = crypto.getRandomValues(new Uint8Array(16));
const material = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveKey']);
const key = await crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: ROUNDS }, material, { name: 'AES-GCM', length: 256 }, false, ['encrypt']);
const seal = async (bytes) => { const iv = crypto.getRandomValues(new Uint8Array(12)); return Buffer.concat([iv, Buffer.from(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, gzipSync(bytes)))]); };

const door = (sealed) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>Private draft</title><link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="stylesheet" href="/door.css"></head><body><main id="door" hidden><h1>Private draft</h1><p>Please enter the password you were given.</p><form id="f"><label for="p">Password</label><input id="p" type="password" autocomplete="current-password" required><label class="keep"><input id="k" type="checkbox"> Remember it on this device</label><button>Open</button><p id="m" role="status"></p></form></main><noscript><p>This private draft needs JavaScript to open.</p></noscript><script type="application/octet-stream" id="sealed">${sealed.toString('base64')}</script><script src="/door.js"></script></body></html>`;

let pages = 0;
for (const name of fs.readdirSync(dir, { recursive: true })) {
  const file = path.join(dir, name);
  if (name.endsWith('.html')) { fs.writeFileSync(file, door(await seal(fs.readFileSync(file)))); pages++; }
  else if (/^search-data[\\/].+\.json$/.test(name)) fs.writeFileSync(file, await seal(fs.readFileSync(file)));
}
const here = path.join(import.meta.dirname, '..', 'hosting');
fs.copyFileSync(path.join(here, 'door.css'), path.join(dir, 'door.css'));
fs.writeFileSync(path.join(dir, 'door.js'), fs.readFileSync(path.join(here, 'door.js'), 'utf8')
  .replace('__SALT__', Buffer.from(salt).toString('base64')).replace('__ROUNDS__', String(ROUNDS)));
console.log(`${pages} pages locked`);
