import { existsSync, readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = fileURLToPath(new URL('./src/', import.meta.url)).replaceAll('\\', '/');
const RUNTIME = `${SRC}forjia/runtime.js`;
const UNUSED = '\0forjia-unused';

// The files of src/ a build may load by name: its scenes and the scripts those scenes name. A
// release leaves out the scenes in a folder called `test`.
export function named(src, release) {
  const files = new Set();
  for (const file of readdirSync(src, { recursive: true }).map((f) => f.replaceAll('\\', '/'))) {
    if (!file.endsWith('.json') || file.startsWith('assets/')) continue;
    if (release && file.split('/').slice(0, -1).includes('test')) continue;
    files.add(src + file);
    let scene;
    try {
      scene = JSON.parse(readFileSync(src + file, 'utf8'));
    } catch (error) {
      throw new Error(`src/${file} is not valid JSON: ${error.message}`, { cause: error });
    }
    const nodes = Array.isArray(scene?.nodes) ? scene.nodes : [];
    const scripts = Array.isArray(scene?.scripts) ? scene.scripts : [];
    for (const name of [...nodes.map((node) => node?.script), ...scripts].filter(Boolean)) {
      const own = `${src}scripts/${name}.js`;
      files.add(existsSync(own) ? own : `${src}${name}.js`);
    }
  }
  return files;
}

// The runtime asks for every scene and script of src/, so a page that only shows work in progress,
// or a tool of the bot, would be built into the game and run in it. What no scene names is built
// only when a module of the game imports it.
export function onlyNamed(src = SRC, runtime = RUNTIME) {
  let files;
  return {
    name: 'forjia-only-named',
    apply: 'build',
    enforce: 'pre',
    buildStart() { files = named(src, Boolean(process.env.VITE_RELEASE)); },
    resolveId(source, importer) {
      if (!/\.js(on)?$/.test(source) || importer?.replaceAll('\\', '/') !== runtime) return null;
      const file = path.resolve(path.dirname(runtime), source).replaceAll('\\', '/');
      const own = file.startsWith(src) && !file.startsWith(path.posix.dirname(runtime))
        && file !== `${src}input-map.json`;
      return own && !files.has(file) ? UNUSED : null;
    },
    load(id) { return id === UNUSED ? 'export default null;' : null; },
  };
}

// The runtime can load any of those scripts by its name, so each would become a tiny file of its own
// and a scene would wait for dozens of requests. All the game's code goes in one file instead.
// Loading it runs the top level of every script: start work in the default function, not there.
const isGameCode = (id) => id.startsWith(SRC) && id.endsWith('.js')
  && id !== `${SRC}main.js` && !id.startsWith(`${SRC}forjia/`);

// Relative base so the build runs from any folder or game portal sub-path.
export default {
  base: './',
  plugins: [onlyNamed()],
  server: { host: '127.0.0.1' },
  preview: { host: '127.0.0.1' },
  // The run's own copies of the project (.forjia/) hold tests that are not the game's.
  test: { exclude: ['**/node_modules/**', '.forjia/**', 'dist/**', 'release/**'] },
  build: {
    target: 'es2022',
    rolldownOptions: {
      output: {
        codeSplitting: {
          includeDependenciesRecursively: false, // three.js stays in its own files
          groups: [{ name: 'game', test: isGameCode }],
        },
      },
    },
  },
};
