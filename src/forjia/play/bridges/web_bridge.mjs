#!/usr/bin/env node
// forjia's bot bridge for browser games: opens the game in headless Chromium through the
// project's own Playwright, connects to `forjia play run` and plays in lockstep.
//
// node web_bridge.mjs --project DIR --start PATH_OR_URL --address HOST:PORT:TOKEN
//                     [--dist DIR] [--fps 60] [--video DIR] [--pace fast|real] [--draw yes|no]
//                     [--screen JSON] [--chromium PATH]
//
// The page exposes window.forjia_bot = {state(), targets(), events(), step?(frames), frame?(dt),
// touch?(id), back?()}.
// state() returns flat keys (player.position, level.complete, ...), targets() id -> [x, y(, z)],
// events() the events since the last call. With step(frames) the game advances exactly that
// many frames (lockstep). Without it, `--pace fast` (the default) puts the page on Playwright's
// clock: timers, requestAnimationFrame, Date and performance.now advance frames / fps seconds
// per tick as fast as the machine can, so a minute of play takes seconds. `--pace real` waits
// real time, which measuring the sound needs. `--draw no` skips the WebGL draw calls except on
// the ticks that capture: software drawing is most of the cost of a headless 3D frame.
// frame(dt) draws one frame dt seconds after the last and returns where the player is drawn; the
// `smooth` step of a route uses it to play with the uneven frames of a real screen.
// `--screen` is the result of play/screen.py: the viewport in CSS pixels, the pixels per CSS pixel
// and whether it is a phone's touch screen.
// Controls are KeyboardEvent key names ("ArrowLeft", "KeyE", " "), pressed with real key
// events, or `touch:<target id>`: a finger (the mouse on a PC) held at that target's place, which
// touch(id) returns as [x, y] in CSS pixels, or a visible element with data-forjia="<id>"
// (web_pointer.mjs), or `phone:back`, the phone's own Back, which back() may take. Nothing is
// evaluated from forjia: the bridge only calls those functions.
// The bridge also injects web_audio_probe.js and sends its measure of the sound the page
// really plays as `audio` on every tick, apart from the game's own events. With --video and
// `--pace real` it also writes that sound to sound-<n>.webm in the video's folder (Playwright's
// video has none), one file for each page load (web_sound_tape.js).
import { appendFileSync, createReadStream, existsSync, readFileSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { connect } from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { launchChromium } from './chromium.mjs';
import { pointer, pressBack } from './web_pointer.mjs';
import { measureUi } from './web_ui.mjs';

const MIME = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.wasm': 'application/wasm', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.ktx2': 'image/ktx2', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream', '.ogg': 'audio/ogg',
  '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.woff2': 'font/woff2',
};
const READY_TIMEOUT_MS = 30000;
const LOAD_TIMEOUT_MS = 10000;
// The browser runs these on real time, whatever the clock says. A game that waits for one may
// fail only because it was played fast, so `forjia play run` then repeats the run in real time.
const REAL_WAITS = () => {
  const types = ['transitionend', 'animationend', 'ended'];
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, ...rest) {
    if (types.includes(type)) window.__forjiaRealWaits = true;
    return add.call(this, type, ...rest);
  };
  const animate = Element.prototype.animate;
  Element.prototype.animate = function (...args) {
    window.__forjiaRealWaits = true;
    return animate.apply(this, args);
  };
};
const NO_DRAW = () => {
  const calls = ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements'];
  window.__forjiaDraw = true;
  for (const type of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) {
    for (const name of calls) {
      const real = type?.prototype[name];
      if (real) type.prototype[name] = function (...args) { if (window.__forjiaDraw) real.apply(this, args); };
    }
  }
};
const beside = (name) => readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), name), 'utf8');
const PROBE = beside('web_audio_probe.js');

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
    if (file !== base && !file.startsWith(base + path.sep)) { res.writeHead(403).end(); return; }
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
if (!playwright) fail('Playwright is not installed in the project (bun add -d playwright).');

let url = opts.start;
let server = null;
if (!/^https?:\/\//.test(url)) {
  if (!opts.dist) fail('--start is a page of the built game: pass --dist with the built folder.');
  server = await serve(opts.dist);
  url = `http://127.0.0.1:${server.address().port}/${url.replace(/^\//, '')}`;
} else if (!/^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?\//.test(url)) {
  fail('only local URLs (127.0.0.1 or localhost) are played');
}

// The same browser and software renderer as `forjia engine run`.
const browser = await launchChromium(playwright, {
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
}, opts.chromium);
const screen = JSON.parse(opts.screen || '{"viewport": [1280, 720], "scale": 1, "touch": false}');
const viewport = { width: screen.viewport[0], height: screen.viewport[1] };
const context = await browser.newContext({
  viewport,
  deviceScaleFactor: screen.scale,
  isMobile: screen.touch,
  hasTouch: screen.touch,
  ...(opts.video ? { recordVideo: { dir: opts.video, size: viewport } } : {}),
});
const fast = opts.pace !== 'real';
const skipDraw = opts.draw === 'no';
await context.addInitScript(PROBE);
const taped = Boolean(opts.video) && !fast;
if (taped) {
  let files = 0;
  await context.exposeFunction('__forjia_save_sound', (opens, piece) => {
    if (opens) files += 1;
    appendFileSync(path.join(opts.video, `sound-${files}.webm`), Buffer.from(piece, 'base64'));
  });
  await context.addInitScript(beside('web_sound_tape.js'));
}
if (skipDraw) await context.addInitScript(NO_DRAW);
const page = await context.newPage();
// Files still load in real time: the clock waits for them, or a slow load would look like a hang.
const loading = new Set();
page.on('request', (request) => loading.add(request));
page.on('requestfinished', (request) => loading.delete(request));
page.on('requestfailed', (request) => loading.delete(request));
async function loaded() {
  const until = Date.now() + LOAD_TIMEOUT_MS;
  while (loading.size && Date.now() < until) await new Promise((resolve) => setTimeout(resolve, 10));
}
if (fast) {
  await context.addInitScript(REAL_WAITS);
  await page.clock.install();
}
const broken = []; // what went wrong before the hooks answered: the real reason they never do
const report = (text) => { broken.push(text.split('\n')[0]); console.log('ERROR: ' + text); };
page.on('pageerror', (error) => report('page: ' + error.message));
page.on('response', (res) => { if (res.status() >= 400) broken.push(`HTTP ${res.status()} ${res.url()}`); });
page.on('console', (msg) => {
  // The browser's own message for a file that failed does not say which file.
  if (msg.type() === 'error') {
    const which = /^Failed to load resource/.test(msg.text()) ? ' ' + msg.location().url : '';
    report('console: ' + msg.text() + which);
  }
  if (msg.type() === 'warning') console.log('WARNING: console: ' + msg.text());
});
await page.goto(url);
await page.waitForFunction(() => typeof window.forjia_bot?.state === 'function', null,
  { timeout: READY_TIMEOUT_MS }).catch(() => fail(broken.length
    ? `the game did not start, so its bot hooks never loaded: ${broken.slice(0, 3).join(' | ')}`
    : 'the page has no window.forjia_bot.state() and no error (a release build leaves the hooks out: build without --configuration release)'));
const lockstep = await page.evaluate(() => typeof window.forjia_bot.step === 'function');
const clocked = fast && !lockstep;
// The clock still runs while the order to stop it travels, so on a busy machine the stop time may
// already be past: ask again for a later one.
async function stopClock() {
  for (const ahead of [100, 500, 2000, 8000]) {
    try {
      await page.clock.pauseAt(await page.evaluate((ms) => Date.now() + ms, ahead));
      return;
    } catch (error) {
      if (!/past/.test(error.message)) throw error;
    }
  }
  fail('the page is too busy to stop its clock; add "sound": true to the route to play it in real time');
}
if (clocked) {
  await loaded();
  await stopClock();
}

const socket = connect(Number(port), host);
await new Promise((resolve, reject) => { socket.once('connect', resolve); socket.once('error', reject); })
  .catch((error) => fail('cannot connect to forjia: ' + error.message));
const readLine = lineReader(socket);
const send = (message) => socket.write(JSON.stringify(message) + '\n');
send({ hello: token, engine: 'web', version: browser.version(), fps, actions: [], capture: true, lockstep, pace: clocked ? 'fast' : 'real' });

const BACK = 'phone:back';
let backHeld = false; // Back acts once, when it is pressed
let held = new Set();
let clock = 0;
const point = await pointer(page, screen.touch);
// Plays whole frames of the game.
async function advance(frames) {
  const due = Date.now() + (1000 * frames) / fps;
  if (lockstep) {
    await page.evaluate((n) => window.forjia_bot.step(n), frames);
    if (!fast) await page.waitForTimeout(Math.max(0, due - Date.now())); // sound keeps real time
  } else if (clocked) {
    await loaded();
    await page.clock.runFor(Math.round(1000 * (clock + frames / fps)) - Math.round(1000 * clock));
  } else await page.waitForTimeout((1000 * frames) / fps);
  clock += frames / fps;
}
async function finish(code) {
  for (const key of held) await page.keyboard.up(key).catch(() => {});
  if (taped) await page.evaluate(() => window.__forjia_tape.stop()).catch(() => {});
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
  const controls = Object.keys(command.hold || {});
  const hold = new Set(controls.filter((name) => !/^(touch|phone):/.test(name)));
  for (const key of held) if (!hold.has(key)) await page.keyboard.up(key);
  for (const key of hold) if (!held.has(key)) await page.keyboard.down(key);
  held = hold;
  const frames = Math.max(1, Number(command.frames) || 1);
  if (skipDraw) await page.evaluate((on) => { window.__forjiaDraw = on; }, Boolean(command.capture));
  const back = controls.includes(BACK);
  const stays = back && !backHeld ? await pressBack(page) : undefined;
  backHeld = back;
  const touching = controls.find((name) => name.startsWith('touch:'));
  const touched = await point(touching, command.frame_dt ? 0 : frames, advance);
  let drawn = null;
  if (command.frame_dt) {
    drawn = await page.evaluate((dt) => window.forjia_bot.frame?.(dt) ?? null, command.frame_dt);
    clock += command.frame_dt;
  } else if (touched.played < frames) await advance(frames - touched.played);
  let captured = null;
  let ui = null;
  if (command.capture) {
    await page.screenshot({ path: command.capture });
    captured = command.capture;
    ui = await measureUi(page);
  }
  const report = await page.evaluate(() => ({
    state: window.forjia_bot.state?.() ?? {},
    targets: window.forjia_bot.targets?.() ?? {},
    events: window.forjia_bot.events?.() ?? [],
    audio: window.__forjia_audio(),
  }));
  if (clocked) {
    report.audio = { measured: false }; // sound plays in real time and the game did not
    report.real_waits = await page.evaluate(() => window.__forjiaRealWaits === true);
  }
  if (touched.why) report.untouched = { control: touching, why: touched.why };
  if (stays) report.untouched = { control: BACK, why: stays };
  send({ tick: command.tick, t: clock, ...report, captured, ui, drawn });
}
