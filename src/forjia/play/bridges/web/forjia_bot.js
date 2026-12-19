// What the forjia bot may read from a browser game. Import it in a debug build and fill the
// three functions from your game; the bridge only calls them. step(frames) is optional:
// with it the game advances exactly that many frames per bot tick (lockstep).
const events = [];

export function installForjiaBot(game) {
  window.forjia_bot = {
    state: () => ({
      'player.position': [game.player.x, game.player.y],
      'level.complete': game.levelComplete,
      'player.dead': game.player.dead,
      'dialogue.open': game.dialogueOpen,
      'game.state': game.stateName,
      'debug.cheats': game.cheatsUsed,
    }),
    targets: () => Object.fromEntries(game.npcs.map((npc) => [`npc:${npc.id}`, [npc.x, npc.y]])),
    events: () => events.splice(0),
    step: (frames) => { for (let i = 0; i < frames; i += 1) game.update(1 / 60); game.render(); },
  };
}

export function logForjiaEvent(event) {
  events.push(event);
}
