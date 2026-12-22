#!/usr/bin/env node
// forjia's bot bridge for browser games: opens the game in headless Chromium through the
// project's own Playwright, connects to `forjia play run` and plays in lockstep.
//
// node web_bridge.mjs --project DIR --start PATH_OR_URL --address HOST:PORT:TOKEN
//                     [--dist DIR] [--fps 60] [--video DIR]
//
// The page exposes window.forjia_bot = {state(), targets(), events(), step?(frames), frame?(dt)}.
// state() returns flat keys (player.position, level.complete, ...), targets() id -> [x, y(, z)],
// events() the events since the last call. With step(frames) the game advances exactly that
// many frames (lockstep); without it the bridge waits frames / fps seconds of real time.
// frame(dt) draws one frame dt seconds after the last and returns where the player is drawn; the
// `smooth` step of a route uses it to play with the uneven frames of a real screen.
// Controls are KeyboardEvent key names ("ArrowLeft", "KeyE", " "), pressed with real key
// events. Nothing is evaluated from forjia: the bridge only reads those functions.
// The bridge also injects web_audio_probe.js and sends its measure of the sound the page
// really plays as `audio` on every tick, apart from the game's own events.
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { connect } from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const MIME = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.wasm': 'application/wasm', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream', '.ogg': 'audio/ogg',
  '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.woff2': 'font/woff2',
};
const READY_TIMEOUT_MS = 30000;
const PROBE = readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)),
  'web_audio_probe.js'), 'utf8');

function options(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 2) out[argv[i].replace(/^--/, '')] = argv[i + 1];
  return out;
}

function fail(message) {
  console.log('ERROR: forjia web bridge: ' + message);
  console.log('FORJIA_RESULT ' + JSON.stringify({ ok: false, message }));
  process.exit(1);
}

function serve(root) {
  const base = path.resolve(root);
  const server = createServer((req, res) => {
    const url = new URL(req.url, 'http://127.0.0.1');
    let file = path.resolve(base, '.' + decodeURIComponent(url.pathname));
    if (!file.startsWith(base)) { res.writeHead(403).end(); return; }
    if (existsSync(file) && statSync(file).isDirectory()) file = path.join(file, 'index.html');
    // A full Chrome asks for this icon by itself; its absence is not an error of the game.
    if (url.pathname === '/favicon.ico' && !existsSync(file)) { res.writeHead(204).end(); return; }
    if (!existsSync(file)) { res.writeHead(404).end(); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream' });
    createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

function playwrightFrom(project) {
  const require = createRequire(path.join(path.resolve(project), 'package.json'));
  for (const name of ['playwright', '@playwright/test']) {
    try { return require(name); } catch { /* next */ }
  }
  return null;
}

function lineReader(socket) {
  let buffer = '';
  const waiting = [];
  const lines = [];
  socket.setEncoding('utf8');
  socket.on('data', (chunk) => {
    buffer += chunk;
    let index;
    while ((index = buffer.indexOf('\n')) >= 0) {
      const line = buffer.slice(0, index);
      buffer = buffer.slice(index + 1);
      if (waiting.length) waiting.shift()(line); else lines.push(line);
    }
  });
  socket.on('close', () => { while (waiting.length) waiting.shift()(''); });
  return () => new Promise((resolve) => (lines.length ? resolve(lines.shift()) : waiting.push(resolve)));
}

const opts = options(process.argv.slice(2));
const [host, port, token] = (opts.address || '').split(':');
if (!token) fail('expected --address HOST:PORT:TOKEN');
const fps = Number(opts.fps || 60);
const playwright = playwrightFrom(opts.project || '.');
if (!playwright) fail('Playwright is not installed in the project (npm install -D playwright).');

let url = opts.start;
let server = null;
if (!/^https?:\/\//.test(url)) {
  if (!opts.dist) fail('--start is a path: pass --build with the built folder (dist).');
  server = await serve(opts.dist);
  url = `http://127.0.0.1:${server.address().port}/${url.replace(/^\//, '')}`;
} else if (!/^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?\//.test(url)) {
  fail('only local URLs (127.0.0.1 or localhost) are played');
}

// The same browser and software renderer as `forjia engine run`.
const browser = await playwright.chromium.launch({
  executablePath: process.env.FORJIA_CHROMIUM || undefined,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const context = await browser.newContext({
  viewport: { width: 1280, height: 720 },
  ...(opts.video ? { recordVideo: { dir: opts.video, size: { width: 1280, height: 720 } } } : {}),
});
await context.addInitScript(PROBE);
const page = await context.newPage();
page.on('pageerror', (error) => console.log('ERROR: page: ' + error.message));
page.on('console', (msg) => {
  if (msg.type() === 'error') console.log('ERROR: console: ' + msg.text());
  if (msg.type() === 'warning') console.log('WARNING: console: ' + msg.text());
});
await page.goto(url);
await page.waitForFunction(() => typeof window.forjia_bot?.state === 'function', null,
  { timeout: READY_TIMEOUT_MS }).catch(() => fail('the page has no window.forjia_bot.state()'));
const lockstep = await page.evaluate(() => typeof window.forjia_bot.step === 'function');

const socket = connect(Number(port), host);
await new Promise((resolve, reject) => { socket.once('connect', resolve); socket.once('error', reject); })
  .catch((error) => fail('cannot connect to forjia: ' + error.message));
const readLine = lineReader(socket);
const send = (message) => socket.write(JSON.stringify(message) + '\n');
send({ hello: token, engine: 'web', version: browser.version(), fps, actions: [], capture: true, lockstep });

let held = new Set();
let clock = 0;
async function finish(code) {
  for (const key of held) await page.keyboard.up(key).catch(() => {});
  await context.close();
  await browser.close();
  if (server) server.close();
  socket.end();
  process.exit(code);
}

for (;;) {
  const line = await readLine();
  if (!line) await finish(2);
  const command = JSON.parse(line);
  if (command.quit) await finish(0);
  const hold = new Set(Object.keys(command.hold || {}));
  for (const key of held) if (!hold.has(key)) await page.keyboard.up(key);
  for (const key of hold) if (!held.has(key)) await page.keyboard.down(key);
  held = hold;
  const frames = Math.max(1, Number(command.frames) || 1);
  let drawn = null;
  if (command.frame_dt) {
    drawn = await page.evaluate((dt) => window.forjia_bot.frame?.(dt) ?? null, command.frame_dt);
  } else if (lockstep) await page.evaluate((n) => window.forjia_bot.step(n), frames);
  else await page.waitForTimeout((1000 * frames) / fps);
  clock += command.frame_dt || frames / fps;
  let captured = null;
  if (command.capture) {
    await page.screenshot({ path: command.capture });
    captured = command.capture;
  }
  const report = await page.evaluate(() => ({
    state: window.forjia_bot.state?.() ?? {},
    targets: window.forjia_bot.targets?.() ?? {},
    events: window.forjia_bot.events?.() ?? [],
    audio: window.__forjia_audio(),
  }));
  send({ tick: command.tick, t: clock, ...report, captured, drawn });
}
