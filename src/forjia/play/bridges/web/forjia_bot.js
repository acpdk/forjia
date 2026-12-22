// What the forjia bot may read from a browser game. Import it in a debug build and fill the
// three functions from your game; the bridge only calls them. step(frames) is optional: with it
// the game advances exactly that many frames per bot tick. Delete it when the game keeps its own
// loop (the three.js template does): the bridge then moves the page's clock, just as fast.
// frame(dt) is one frame as the game's own loop makes it, dt seconds after the last; it returns
// where the player's model was drawn, so the `smooth` step of a route can tell a steady run from
// a trembling one.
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
  };
}

export function logForjiaEvent(event) {
  events.push(event);
}
