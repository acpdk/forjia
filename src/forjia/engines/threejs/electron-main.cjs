// Desktop window for the built game (dist/). Written once by `forjia engine build --platform
// windows|linux|macos`; edit it freely, forjia keeps your version.
const { app, BrowserWindow, net, protocol, shell } = require('electron');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const DIST = path.join(__dirname, '..', 'dist');

// A page on file:// cannot load ES modules or use WebGPU, so the game gets its own secure origin.
protocol.registerSchemesAsPrivileged([
  { scheme: 'game', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } },
]);

function serve(request) {
  const file = path.normalize(path.join(DIST, decodeURIComponent(new URL(request.url).pathname)));
  if (file !== DIST && !file.startsWith(DIST + path.sep)) return new Response(null, { status: 403 });
  return net.fetch(pathToFileURL(file).toString());
}

app.whenReady().then(() => {
  protocol.handle('game', serve);
  const window = new BrowserWindow({
    width: 1280, height: 720, backgroundColor: '#000000', autoHideMenuBar: true,
    webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true },
  });
  window.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https://')) shell.openExternal(url);
    return { action: 'deny' };
  });
  window.loadURL('game://app/index.html');
});

app.on('window-all-closed', () => app.quit());
