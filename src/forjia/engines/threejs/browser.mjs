// forjia's browser driver for three.js projects: serves a built folder on 127.0.0.1, opens it
// in headless Chromium through the project's Playwright, and prints browser problems as
// "ERROR: ..." / "WARNING: ..." lines, then one "FORJIA_RESULT {json}" line.
//
// node browser.mjs --project DIR --dist DIR --mode run|capture|measure [--scene NAME] [--seconds N]
//                  [--out PNG] [--width W] [--height H] [--frames N] [--webgl 1] [--chromium PATH]
//
// run and capture draw in software: they prove that the game works, not how fast it is. measure opens a
// window on the real graphics card (measure.mjs).
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import path from 'node:path';
import { isMissing, launchChromium } from '../../play/bridges/chromium.mjs';
import { launchMeasured, measure } from './measure.mjs';

const READY_TIMEOUT_MS = 30000;
const MIME = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.map': 'application/json', '.wasm': 'application/wasm',
  '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
  '.svg': 'image/svg+xml', '.ktx2': 'image/ktx2', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav', '.woff2': 'font/woff2',
};

function args(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 2) out[argv[i].replace(/^--/, '')] = argv[i + 1];
  return out;
}

function finish(result) {
  console.log('FORJIA_RESULT ' + JSON.stringify(result));
  process.exit(result.ok ? 0 : 1);
}

function serve(root) {
  const base = path.resolve(root);
  const server = createServer((req, res) => {
    const url = new URL(req.url, 'http://127.0.0.1');
    let file = path.resolve(base, '.' + decodeURIComponent(url.pathname));
    if (file !== base && !file.startsWith(base + path.sep)) { res.writeHead(403).end(); return; }
    if (existsSync(file) && statSync(file).isDirectory()) file = path.join(file, 'index.html');
    if (!existsSync(file)) { res.writeHead(404).end(); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream' });
    createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

function loadPlaywright(project) {
  const require = createRequire(path.join(path.resolve(project), 'package.json'));
  for (const name of ['playwright', '@playwright/test']) {
    try { return require(name); } catch { /* try the next one */ }
  }
  return null;
}

const opts = args(process.argv.slice(2));
const playwright = loadPlaywright(opts.project);
if (!playwright) finish({ ok: false, missing: 'playwright', message: 'Playwright is not installed in the project.' });

const width = Number(opts.width || 1280);
const height = Number(opts.height || 720);
const server = await serve(opts.dist);
const problems = [];
const note = (level, text) => {
  const line = String(text).split('\n')[0];
  console.log(`${level}: ${text}`);
  if (level === 'ERROR' && !problems.includes(line)) problems.push(line);
};

let browser;
try {
  if (opts.mode === 'measure') browser = await launchMeasured(playwright, { width, height, chromium: opts.chromium });
  else {
    browser = await launchChromium(playwright, {
      headless: true,
      args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
    }, opts.chromium);
  }
} catch (error) {
  server.close();
  finish({ ok: false, missing: isMissing(error) ? 'chromium' : undefined, message: String(error).split('\n')[0] });
}

const page = await browser.newPage({ viewport: { width, height } });
page.on('console', (msg) => {
  if (msg.type() === 'error') note('ERROR', msg.text());
  // SwiftShader reports ReadPixels stalls on every capture, and WebGPURenderer reports its WebGL 2
  // fallback (returned as `backend`); neither says anything about the game.
  else if (msg.type() === 'warning' && !/GL Driver Message|WebGPU is not available|No available adapters/.test(msg.text())) note('WARNING', msg.text());
});
page.on('pageerror', (error) => note('ERROR', `uncaught ${error.message}`));
page.on('requestfailed', (req) => note('ERROR', `request failed ${req.url()} (${req.failure()?.errorText})`));
page.on('response', (res) => { if (res.status() >= 400) note('ERROR', `HTTP ${res.status()} ${res.url()}`); });

const port = server.address().port;
const origin = `http://127.0.0.1:${port}`;
const query = new URLSearchParams({ [opts.mode === 'measure' ? 'measure' : 'fixed']: '1', ...(opts.scene ? { scene: opts.scene } : {}) });
const result = { ok: false, mode: opts.mode, url: `${origin}/index.html?${query}` };
async function played() {
  await page.goto(result.url, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__forjia?.ready || window.__forjia?.error,
    null, { timeout: READY_TIMEOUT_MS });
  const start = await page.evaluate(() => ({ ...window.__forjia }));
  if (start.error) throw new Error(start.error);
  if (opts.mode === 'capture') {
    const frames = Number(opts.frames || 30);
    await page.waitForFunction((n) => window.__forjia.frames >= n, frames, { timeout: READY_TIMEOUT_MS });
    await page.screenshot({ path: opts.out });
    result.png = opts.out;
  } else {
    await page.waitForTimeout(Number(opts.seconds || 5) * 1000);
  }
  const end = await page.evaluate(() => ({ ...window.__forjia }));
  result.scene = end.scene;
  result.frames = end.frames;
  result.state = end.state;
  result.backend = end.backend;
  if (end.error) problems.push(end.error);
  if (opts.mode !== 'capture' && end.frames <= start.frames) problems.push('the render loop stopped');
}

async function measured() {
  Object.assign(result, await measure(page, {
    origin, url: result.url, seconds: Number(opts.seconds), webgl: Boolean(opts.webgl), out: opts.out,
    readyTimeout: READY_TIMEOUT_MS,
  }, problems));
}

try {
  await (opts.mode === 'measure' ? measured() : played());
} catch (error) {
  problems.push(String(error.message || error).split('\n')[0]);
} finally {
  page.removeAllListeners(); // closing cuts what the game still waits for; that is not its error
  await browser.close();
  server.close();
}
result.problems = problems;
result.ok = problems.length === 0;
finish(result);
