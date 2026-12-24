// Checks every scene file: unique node names, parents that exist, assets and scripts on disk.
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

// Scenes are in src/scenes/ or in the folder of their feature, such as src/levels/level-01/.
const read = (file) => JSON.parse(readFileSync(file, 'utf8'));
const files = readdirSync('src', { recursive: true })
  .map((f) => `src/${f.replaceAll('\\', '/')}`)
  .filter((f) => f.endsWith('.json') && !f.startsWith('src/assets/') && read(f).nodes);
const hasScript = (name) => existsSync(`src/scripts/${name}.js`) || existsSync(`src/${name}.js`);

describe.each(files)('scene %s', (file) => {
  const scene = read(file);
  const names = (scene.nodes || []).map((n) => n.name);

  it('has unique node names and known parents', () => {
    expect(new Set(names).size).toBe(names.length);
    for (const node of scene.nodes || []) {
      if (node.parent) expect(names).toContain(node.parent);
    }
  });

  it('points at assets and scripts that exist', () => {
    for (const node of scene.nodes || []) {
      if (node.asset) expect(existsSync(node.asset), node.asset).toBe(true);
      if (node.script) expect(hasScript(node.script), node.script).toBe(true);
    }
    for (const script of scene.scripts || []) {
      expect(hasScript(script), script).toBe(true);
    }
  });
});
