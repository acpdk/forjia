// The bot's one finger on a phone's screen, or the mouse on a PC: real, trusted input at the
// place of a target. While the same `touch:<id>` control is held it stays down where it landed;
// when another one is held next it slides there without lifting; when none is held it lifts.
const SLIDE_POINTS = 12; // a drag is a path, not a jump: games read the moves between

// Runs in the page. The place of a target in CSS pixels of the window, or why it has none.
function locate(id) {
  let point = null;
  try {
    point = window.forjia_bot.touch?.(id) ?? null;
  } catch (error) {
    return { why: `forjia_bot.touch('${id}') failed: ${error.message}` };
  }
  if (point === null) {
    const found = [...document.querySelectorAll('[data-forjia]')].find((element) =>
      element.dataset.forjia === id && element.checkVisibility({ visibilityProperty: true }));
    if (!found) {
      return { why: 'it is not on the screen: forjia_bot.touch(id) gives no place for it and no '
        + `visible element has data-forjia="${id}"` };
    }
    const box = found.getBoundingClientRect();
    point = [box.left + box.width / 2, box.top + box.height / 2];
  }
  const [x, y] = point;
  if (!Number.isFinite(x) || !Number.isFinite(y)) {
    return { why: `forjia_bot.touch('${id}') must return [x, y] in CSS pixels` };
  }
  if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) {
    return { why: `its place [${Math.round(x)}, ${Math.round(y)}] is outside the `
      + `${innerWidth}x${innerHeight} screen` };
  }
  return { x, y };
}

export async function pointer(page, touch) {
  // Playwright's tap has no duration, so a finger that stays down goes through CDP.
  const cdp = touch ? await page.context().newCDPSession(page) : null;
  const send = (type, points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points });
  const down = async (at) => {
    if (touch) return send('touchStart', [at]);
    await page.mouse.move(at.x, at.y);
    return page.mouse.down();
  };
  const move = (at) => (touch ? send('touchMove', [at]) : page.mouse.move(at.x, at.y));
  const up = () => (touch ? send('touchEnd', []) : page.mouse.up());
  let held = null; // { control, x, y }

  // Holds `control` ("touch:<id>") or, with undefined, nothing. advance(n) plays n frames: a
  // slide spreads the tick's frames over its path. Returns the frames it played and, when the
  // target has no place, the reason.
  return async (control, frames, advance) => {
    if (held?.control === control) return { played: 0 };
    const to = control ? await page.evaluate(locate, control.slice('touch:'.length)) : null;
    if (!to || to.why) {
      if (held) await up();
      held = null;
      return { played: 0, why: to?.why };
    }
    const from = held;
    held = { control, x: to.x, y: to.y };
    if (!from) {
      await down({ x: to.x, y: to.y });
      return { played: 0 };
    }
    let played = 0;
    for (let i = 1; i <= SLIDE_POINTS; i += 1) {
      const part = i / SLIDE_POINTS;
      await move({ x: from.x + (to.x - from.x) * part, y: from.y + (to.y - from.y) * part });
      const due = Math.floor(frames * part) - played;
      if (due > 0) await advance(due);
      played += Math.max(due, 0);
    }
    return { played };
  };
}

// Runs in the page. What a phone's Back does before the browser gets it: the game's own handler
// (a wrapped game gets Back from its shell), else the open dialog. "history" leaves it to the
// browser; otherwise true, or why Back would leave the game.
function backInPage() {
  const leaves = 'Back would leave the game: no screen it can go back to is in the history, no '
    + 'dialog is open and forjia_bot.back() does not take it';
  if (typeof window.forjia_bot.back === 'function') {
    return window.forjia_bot.back() === false ? leaves : true;
  }
  const dialog = [...document.querySelectorAll('dialog:modal')].pop();
  if (dialog) {
    // The game hears `close` a moment after the dialog shuts: the next step must not come first.
    const heard = new Promise((done) => {
      dialog.addEventListener('close', () => done(true), { once: true });
    });
    if (dialog.requestClose) dialog.requestClose(); else dialog.close();
    return dialog.open || heard;
  }
  return window.navigation?.canGoBack ? 'history' : leaves;
}

// The phone's own Back. Returns the reason when the game does not answer it.
export async function pressBack(page) {
  const did = await page.evaluate(backInPage);
  if (did === 'history') await page.goBack({ waitUntil: 'commit' });
  return did === true || did === 'history' ? undefined : did;
}
