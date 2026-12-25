// What the forjia bot may read from a browser game. Fill the functions from your game; the bridge
// only calls them. Keep this file out of src/ and out of release builds: with Vite, import it as
//   if (!import.meta.env.VITE_RELEASE) (await import('../tools/bot/forjia_bot.js')).installForjiaBot(game);
// (`forjia engine build --configuration release` sets VITE_RELEASE).
// step(frames) is optional: with it the game advances exactly that many frames per bot tick. Delete it when the game keeps its own
// loop (the three.js template does): the bridge then moves the page's clock, just as fast.
// frame(dt) is one frame as the game's own loop makes it, dt seconds after the last; it returns
// where the player's model was drawn, so the `smooth` step of a route can tell a steady run from
// a trembling one.
// touch(id) is for games played with a finger or the mouse: where on the screen the target of a
// `touch:<id>` control is now, as [x, y] in CSS pixels of the window, or null when it is not on
// screen. It only reads. An HTML button needs no line here: give it data-forjia="<id>".
const events = [];

export function installForjiaBot(game) {
  window.forjia_bot = {
    state: () => ({
      'ui.screen': game.screen, // the screen id of docs/menu-flow.json; 'gameplay' while playing
      'ui.focus': game.focusedItem ?? '',
      'game.paused': game.paused,
      'player.position': game.player ? [game.player.x, game.player.y] : [0, 0],
      'level.complete': game.levelComplete,
      'player.dead': game.player.dead,
      'dialogue.open': game.dialogueOpen,
      'game.state': game.stateName,
      'debug.cheats': game.cheatsUsed,
    }),
    targets: () => Object.fromEntries(game.npcs.map((npc) => [`npc:${npc.id}`, [npc.x, npc.y]])),
    events: () => events.splice(0),
    step: (frames) => { for (let i = 0; i < frames; i += 1) game.update(1 / 60); game.render(); },
    frame: (dt) => { game.update(dt); game.render(); return game.playerModel.position.toArray(); },
    touch: (id) => {
      const thing = game.touchables?.[id]; // what the finger can press, by target id
      if (!thing?.visible) return null;
      const at = thing.getWorldPosition(game.camera.position.clone()).project(game.camera);
      const box = game.canvas.getBoundingClientRect();
      return [box.left + ((at.x + 1) / 2) * box.width, box.top + ((1 - at.y) / 2) * box.height];
    },
  };
}

export function logForjiaEvent(event) {
  events.push(event);
}
