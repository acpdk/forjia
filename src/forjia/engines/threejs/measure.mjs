// `forjia engine measure`: plays a built game in a browser window on the real graphics card and
// returns the time of every frame, which the runtime keeps when the address has `?measure`.
//
// The card that is measured also draws the person's desktop, so vsync and the game's own frame limit
// stay on, the window closes by itself, and a run that falls to a few frames a second ends early.
// Never add --disable-gpu-vsync or --disable-frame-rate-limit here.
import { isMissing, launchChromium } from '../../play/bridges/chromium.mjs';

const WARMUP_MS = 6000; // shaders compile and textures upload in the first seconds
const STALLED_FPS = 5;
const STALLED_S = 3;
// For tests on a computer with no graphics card. The result still says that no card was measured.
const ALLOW_SOFTWARE = process.env.FORJIA_MEASURE_SOFTWARE === '1';

const isSoftware = (name) => /swiftshader|llvmpipe|softpipe|basic render|software/i.test(name);

export async function launchMeasured(playwright, { width, height, chromium }) {
  if (process.platform === 'linux' && !ALLOW_SOFTWARE && !process.env.DISPLAY && !process.env.WAYLAND_DISPLAY) {
    throw new Error('measure opens a browser window, and this computer has no screen session');
  }
  const options = {
    headless: ALLOW_SOFTWARE,
    args: ALLOW_SOFTWARE
      ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--enable-unsafe-webgpu', '--use-webgpu-adapter=swiftshader', '--enable-features=Vulkan', '--use-vulkan=swiftshader']
      : ['--enable-unsafe-webgpu', '--ignore-gpu-blocklist', `--window-size=${width + 20},${height + 120}`,
        ...(process.platform === 'linux' ? ['--enable-features=Vulkan'] : [])],
  };
  if (!process.env.FORJIA_CHROMIUM && !ALLOW_SOFTWARE) {
    try {
      return await playwright.chromium.launch({ ...options, channel: 'chrome' });
    } catch (error) {
      if (!isMissing(error)) throw error;
    }
  }
  return launchChromium(playwright, options, chromium);
}

// The names of the graphics card, read on an empty page before the game draws anything.
async function graphicsCards(page, origin) {
  const blank = `${origin}/forjia-graphics-card`;
  await page.route(blank, (route) => route.fulfill({ contentType: 'text/html', body: '<!doctype html>' }));
  await page.goto(blank);
  return page.evaluate(async () => {
    const adapter = await navigator.gpu?.requestAdapter({ powerPreference: 'high-performance' }).catch(() => null);
    const info = adapter?.info;
    const gl = document.createElement('canvas').getContext('webgl2', { powerPreference: 'high-performance' });
    const names = gl?.getExtension('WEBGL_debug_renderer_info');
    return {
      webgpu: info ? [info.vendor, info.architecture, info.description, info.isFallbackAdapter ? 'software' : '']
        .filter(Boolean).join(' ') || 'unnamed card' : '',
      webgl: gl ? String(gl.getParameter(names ? names.UNMASKED_RENDERER_WEBGL : gl.RENDERER)) : '',
    };
  });
}

function refuseSoftware(name, problems) {
  if (name && !isSoftware(name)) return;
  const problem = `the browser draws in software (${name || 'no graphics card found'}), so there is nothing to measure`;
  if (!ALLOW_SOFTWARE) throw new Error(problem);
  if (!problems.includes(problem)) problems.push(problem);
}

export async function measure(page, { origin, url, seconds, webgl, out, readyTimeout }, problems) {
  const result = {};
  if (webgl) await page.addInitScript(() => Object.defineProperty(navigator, 'gpu', { value: undefined }));
  const cards = await graphicsCards(page, origin);
  if (!cards.webgpu || isSoftware(cards.webgpu)) refuseSoftware(cards.webgl, problems);

  await page.goto(url, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__forjia?.ready || window.__forjia?.error, null, { timeout: readyTimeout });
  const start = await page.evaluate(() => ({ error: window.__forjia.error, backend: window.__forjia.backend,
    measured: Boolean(window.__forjia.measure) }));
  if (start.error) throw new Error(start.error);
  if (!start.measured) {
    throw new Error('src/forjia/runtime.js is older than `measure`: replace it with the one of a project made with '
      + '`forjia engine project.create` elsewhere');
  }
  result.backend = start.backend;
  result.gpu = start.backend === 'webgpu' ? cards.webgpu : cards.webgl;
  refuseSoftware(result.gpu, problems);

  await page.waitForTimeout(WARMUP_MS);
  await page.evaluate(() => window.__forjia.measure.reset());
  let drawn = 0;
  let stalled = 0;
  for (let second = 0; second < seconds; second += 1) {
    await page.waitForTimeout(Math.min(1, seconds - second) * 1000);
    const now = await page.evaluate(() => window.__forjia.measure.frame_ms.length);
    stalled = now - drawn < STALLED_FPS ? stalled + 1 : 0;
    drawn = now;
    if (stalled >= STALLED_S && !ALLOW_SOFTWARE) {
      problems.push(`stopped early: under ${STALLED_FPS} frames a second for ${STALLED_S} s`);
      break;
    }
  }
  Object.assign(result, await page.evaluate(() => {
    const { scene, state, frames, error, measure: { reset, ...times } } = window.__forjia;
    return { scene, state, frames, error, ...times };
  }));
  if (result.error) problems.push(result.error);
  if (out) {
    await page.screenshot({ path: out });
    result.png = out;
  }
  return result;
}
