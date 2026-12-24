import { fileURLToPath } from 'node:url';

// The runtime can load any script of src/ by its name, so each would become a tiny file of its own
// and a scene would wait for dozens of requests. All the game's code goes in one file instead.
// Loading it runs the top level of every script: start work in the default function, not there.
const SRC = fileURLToPath(new URL('./src/', import.meta.url)).replaceAll('\\', '/');
const isGameCode = (id) => id.startsWith(SRC) && id.endsWith('.js')
  && id !== `${SRC}main.js` && !id.startsWith(`${SRC}forjia/`);

// Relative base so the build runs from any folder or game portal sub-path.
export default {
  base: './',
  server: { host: '127.0.0.1' },
  preview: { host: '127.0.0.1' },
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
