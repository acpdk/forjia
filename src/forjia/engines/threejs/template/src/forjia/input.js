// Input actions from src/input-map.json (written by `forjia engine input.map`).
// Bindings are canonical: "key:<KeyboardEvent.code>", "mouse:<button>", "pad:<standard button>",
// and "pad:axis<0-3><+ or ->" for a stick pushed one way (0 and 1 left stick, 2 and 3 right; + is right and down).
const STICK = 0.4; // how far a stick must lean to count as pressed

export function createInput(map, element) {
  const down = new Set();
  const pressed = new Set();
  const released = new Set();
  const press = (id) => { if (!down.has(id)) pressed.add(id); down.add(id); };
  const release = (id) => { if (down.has(id)) released.add(id); down.delete(id); };
  window.addEventListener('keydown', (e) => { if (!e.repeat) press('key:' + e.code); });
  window.addEventListener('keyup', (e) => release('key:' + e.code));
  element.addEventListener('pointerdown', (e) => press('mouse:' + e.button));
  window.addEventListener('pointerup', (e) => release('mouse:' + e.button));
  window.addEventListener('blur', () => { for (const id of [...down]) release(id); });

  const pads = new Set();
  function pollPads() {
    const now = new Set();
    for (const pad of navigator.getGamepads?.() || []) {
      pad?.buttons.forEach((button, i) => { if (button.pressed) now.add('pad:' + i); });
      pad?.axes.forEach((value, i) => { if (Math.abs(value) > STICK) now.add(`pad:axis${i}${value > 0 ? '+' : '-'}`); });
    }
    for (const id of now) if (!pads.has(id)) press(id);
    for (const id of pads) if (!now.has(id)) release(id);
    pads.clear();
    for (const id of now) pads.add(id);
  }

  const any = (set, action) => (map[action] || []).some((id) => set.has(id));
  return {
    isDown: (action) => any(down, action),
    justPressed: (action) => any(pressed, action),
    justReleased: (action) => any(released, action),
    axis: (negative, positive) => (any(down, positive) ? 1 : 0) - (any(down, negative) ? 1 : 0),
    // A pad has no events: read it right before the rules run, or its presses arrive a frame late.
    startFrame: pollPads,
    endFrame: () => { pressed.clear(); released.clear(); },
  };
}
