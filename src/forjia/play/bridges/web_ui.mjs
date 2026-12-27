// What `check_platform.py ui` needs to know of a screen: the controls and texts a player sees,
// with their rectangles in the pixels of the capture. It reads the page's elements, so whatever
// a game paints inside a canvas is not here.

// Runs in the page.
function visibleUi() {
  const PRESSED = 'button, a[href], input, select, textarea, summary, [role="button"], '
    + '[role="slider"], [role="tab"], [role="switch"], [role="menuitem"], [data-forjia]';
  const pixels = devicePixelRatio * (window.visualViewport?.scale ?? 1);
  const modal = [...document.querySelectorAll('dialog:modal')].pop();
  const inside = (box, outer) => box.left >= outer.left - 1 && box.right <= outer.right + 1
    && box.top >= outer.top - 1 && box.bottom <= outer.bottom + 1;

  // A row that its list has scrolled away, whole or in part, is not on this screen.
  function scrolledAway(element, box) {
    for (let up = element.parentElement; up && up !== document.body; up = up.parentElement) {
      const { overflowX, overflowY } = getComputedStyle(up);
      if (/auto|scroll/.test(overflowX + overflowY) && !inside(box, up.getBoundingClientRect())) {
        return true;
      }
    }
    return false;
  }
  // Something the player sees lies over it and takes the press: a menu over the game's HUD.
  function paints(layer) {
    const style = getComputedStyle(layer);
    const colour = style.backgroundColor.match(/[\d.]+/g) ?? [];
    const alpha = colour.length > 3 ? Number(colour[3]) : 1;
    return layer.matches('canvas, img, video') || style.backgroundImage !== 'none' || alpha >= 0.2;
  }
  function covered(element, box) {
    const stack = document.elementsFromPoint((box.left + box.right) / 2, (box.top + box.bottom) / 2);
    const at = stack.findIndex((layer) => element.contains(layer));
    // An element that lets presses through is never in the stack, nor is one off the screen.
    return stack.slice(0, Math.max(at, 0)).some((layer) => !layer.contains(element) && paints(layer));
  }
  function textBox(element) {
    const range = document.createRange();
    const boxes = [];
    for (const node of element.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE || !node.textContent.trim()) continue;
      range.selectNodeContents(node);
      boxes.push(range.getBoundingClientRect());
    }
    if (!boxes.length) return null;
    const left = Math.min(...boxes.map((b) => b.left));
    const top = Math.min(...boxes.map((b) => b.top));
    return new DOMRect(left, top, Math.max(...boxes.map((b) => b.right)) - left,
      Math.max(...boxes.map((b) => b.bottom)) - top);
  }
  // The size the player sees: the game may scale its whole interface with a transform.
  function textSize(element) {
    const matrix = element.getScreenCTM?.();
    const grown = matrix ? Math.hypot(matrix.c, matrix.d)
      : element.getBoundingClientRect().height / (element.offsetHeight || Infinity) || 1;
    return Math.round(parseFloat(getComputedStyle(element).fontSize) * grown * pixels);
  }
  const tracks = (value) => (value === 'none' ? 0 : value.split(' ').length);
  function gridOf(element) {
    const style = getComputedStyle(element);
    const columns = Number(element.getAttribute('aria-colcount'))
      || tracks(style.gridTemplateColumns);
    const rows = Number(element.getAttribute('aria-rowcount')) || tracks(style.gridTemplateRows);
    return columns > 0 && rows > 0 ? { columns, rows } : null;
  }

  const found = [];
  for (const element of document.body.querySelectorAll('*')) {
    if (modal && !modal.contains(element)) continue;
    if (element.closest('[inert]') || !element.checkVisibility(
      { opacityProperty: true, visibilityProperty: true })) continue;
    if (element.parentElement.closest('[role="grid"]')) continue; // one control: its grid
    const words = textBox(element);
    const grid = element.matches('[role="grid"]') ? gridOf(element) : null;
    const pressed = element.matches(PRESSED);
    if (!grid && !pressed && !words) continue;
    // A native box inside its label is pressed on the whole label.
    const area = element.matches('input') ? element.closest('label') ?? element : element;
    const box = grid || pressed ? area.getBoundingClientRect() : words;
    if (!box.width || !box.height || scrolledAway(element, box) || covered(area, box)) continue;
    const name = element.dataset?.forjia || element.id || element.getAttribute('aria-label')
      || element.textContent.trim().replace(/\s+/g, ' ').slice(0, 30) || element.localName;
    found.push({
      id: name,
      kind: grid ? 'grid' : pressed ? 'button' : 'text',
      rect: [box.x, box.y, box.width, box.height].map((v) => Math.round(v * pixels * 10) / 10),
      ...grid,
      ...(words ? { text_px: textSize(element) } : {}),
    });
  }
  return found;
}

export const measureUi = (page) => page.evaluate(visibleUi);
