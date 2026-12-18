// Checks every scene file: unique node names, parents that exist, assets and scripts on disk.
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const files = readdirSync('src/scenes').filter((f) => f.endsWith('.json'));

describe.each(files)('scene %s', (file) => {
  const scene = JSON.parse(readFileSync(`src/scenes/${file}`, 'utf8'));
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
      if (node.script) expect(existsSync(`src/scripts/${node.script}.js`), node.script).toBe(true);
    }
    for (const script of scene.scripts || []) {
      expect(existsSync(`src/scripts/${script}.js`), script).toBe(true);
    }
  });
});
