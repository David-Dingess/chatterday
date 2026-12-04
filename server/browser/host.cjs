// The shared browser's own program: one web page, open on the host's PC with no window to see, that everybody watches
// and drives together. The server (server/browser.ts) starts this with Electron when somebody opens the Browser, and
// stops it when nobody has had it open for a while.
//
//   the page      a hidden window, 1920x1080, with a profile of its own (data/browser): nothing of the host's own
//                 browser is in it (no sign-ins, no history), and what is signed into here stays here.
//   the picture   a second hidden window (publisher.html) captures the page, picture and sound, the way a browser tab
//                 is shared, and sends it to a LiveKit room of its own ("browser"). Whoever has the Browser open is in
//                 that room, watching.
//   the driving   clicks, the wheel and typing come back over the same room as data, and are played into the page
//                 here. Anybody can drive: a click, a key or the wheel takes the mouse; somebody else's bare mouse
//                 moves are left out while the driver is busy, so the pointer does not jump between people.
//
// What the page may NOT do, since it is a stranger's page (and a friend's hands) on the host's PC:
//   - reach this PC or the home network. Everything it fetches goes through the small proxy below, which looks every
//     name up itself and refuses anything that is not out on the internet (this PC, 192.168.x, Tailscale, a router's
//     page). So nobody can open the Chatterday server's own this-PC-only doors from here, whatever name they use.
//   - download anything, open a program, show a box on the host's screen, use the camera, microphone, clipboard,
//     notifications or location.
// It talks to the server over a pipe the server opened for it (cfg.link), a line of JSON at a time, and quits when
// that closes (the server has stopped), so it is never left running by itself. (Not stdin: Electron on Windows is
// handed one that is already closed.)

const { app, BrowserWindow, session, ipcMain, dialog } = require('electron');
const dns = require('node:dns');
const http = require('node:http');
const net = require('node:net');
const path = require('node:path');
const readline = require('node:readline');
const { pathToFileURL } = require('node:url');

const cfg = JSON.parse(process.env.CHATTERDAY_BROWSER_HOST || '{}');
// How large the page is, and how its picture is sent. Full HD, 30 a second: at 1280x720 (what it began as) the picture
// was stretched over half again its size in a large window, and looked it. Each can be set in .env (they are read
// here, so a change takes hold the next time the page starts, with no restart of the server):
//   CHATTERDAY_BROWSER_SIZE=1280x720   CHATTERDAY_BROWSER_FPS=60   CHATTERDAY_BROWSER_KBPS=4000   CHATTERDAY_BROWSER_CODEC=vp8
const SIZE = /^(\d{3,4})x(\d{3,4})$/.exec(process.env.CHATTERDAY_BROWSER_SIZE || '');
const W = SIZE ? Number(SIZE[1]) : cfg.width || 1920, H = SIZE ? Number(SIZE[2]) : cfg.height || 1080;
const FPS = Math.min(60, Number(process.env.CHATTERDAY_BROWSER_FPS) || cfg.fps || 30);
const BITRATE = (Number(process.env.CHATTERDAY_BROWSER_KBPS) || 8000) * 1000;
const CODEC = /^(vp8|vp9|h264|av1)$/.test(process.env.CHATTERDAY_BROWSER_CODEC || '') ? process.env.CHATTERDAY_BROWSER_CODEC : 'vp9';
// Where it starts, and where a search typed into the address bar goes. (DuckDuckGo: Google answers a browser it does
// not know with "are you a robot?" far too readily. Either can be set in .env: see server/browser.ts.)
const HOME = cfg.home || 'https://duckduckgo.com/';
const SEARCH = cfg.search || 'https://duckduckgo.com/?q=';

const link = net.connect(cfg.link || '');
const say = (m) => { try { if (!link.destroyed) link.write(JSON.stringify(m) + '\n'); } catch { /* the server has gone */ } };
const log = (...a) => say({ t: 'log', text: a.map(String).join(' ') });
dialog.showErrorBox = (title, text) => log('error box:', title, text);       // (never a box on the host's screen)
process.on('uncaughtException', (e) => log('uncaught:', e && e.stack || e));

if (!cfg.token || !cfg.lk || !cfg.profile || !cfg.link) app.exit(2);          // started by hand, without its settings
say({ t: 'hello', key: cfg.key });
app.setPath('userData', cfg.profile);
app.commandLine.appendSwitch('force-device-scale-factor', '1');             // a dot of the page is a dot of the picture, whatever the host's display scaling
app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
// A window nobody can see is still drawn: Windows would otherwise tell Chromium it is covered, and the picture stops.
app.commandLine.appendSwitch('disable-features', 'CalculateNativeWinOcclusion');
app.commandLine.appendSwitch('disable-renderer-backgrounding');
app.commandLine.appendSwitch('disable-background-timer-throttling');
app.on('window-all-closed', () => { /* stays until told to quit */ });

// ───────── the proxy: the internet, and nothing nearer ─────────

function publicV4(ip) {
  const [a, b] = ip.split('.').map(Number);
  if (a === 0 || a === 10 || a === 127 || a >= 224) return false;
  if (a === 100 && b >= 64 && b <= 127) return false;        // Tailscale, and carrier NAT
  if (a === 169 && b === 254) return false;
  if (a === 172 && b >= 16 && b <= 31) return false;
  if (a === 192 && (b === 168 || b === 0)) return false;
  if (a === 198 && (b === 18 || b === 19)) return false;
  return true;
}
function publicIp(ip) {
  if (net.isIPv4(ip)) return publicV4(ip);
  if (!net.isIPv6(ip)) return false;
  const s = ip.toLowerCase();
  const mapped = /^::ffff:(\d+\.\d+\.\d+\.\d+)$/.exec(s);
  if (mapped) return publicV4(mapped[1]);
  if (s === '::' || s === '::1' || s.startsWith('::ffff:')) return false;
  const first = parseInt(s.split(':')[0] || '0', 16);
  if ((first & 0xfe00) === 0xfc00 || (first & 0xffc0) === 0xfe80 || (first & 0xff00) === 0xff00) return false;      // private, link-local, multicast
  return true;
}
/** The address a name really leads to, or null if any of them is this PC or the home network. */
function outThere(host) {
  host = host.replace(/^\[|\]$/g, '');
  if (net.isIP(host)) return Promise.resolve(publicIp(host) ? host : null);
  return new Promise((resolve) => dns.lookup(host, { all: true, verbatim: false }, (err, list) => {
    if (err || !list || !list.length || !list.every((a) => publicIp(a.address))) return resolve(null);
    resolve(list[0].address);
  }));
}
function startProxy() {
  const refuse = (sock) => { try { sock.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n'); } catch { /* gone */ } };
  const server = http.createServer(async (req, res) => {        // plain http: the whole address is in the request
    let u;
    try { u = new URL(req.url); } catch { res.writeHead(400).end(); return; }
    const ip = u.protocol === 'http:' ? await outThere(u.hostname) : null;
    if (!ip) { res.writeHead(403, { 'Content-Type': 'text/plain' }).end('The shared browser only opens pages out on the internet.'); return; }
    const headers = { ...req.headers };
    delete headers['proxy-connection'];
    const up = http.request({ host: ip, port: u.port || 80, method: req.method, path: u.pathname + u.search, headers, setHost: false }, (r) => {
      res.writeHead(r.statusCode || 502, r.headers);
      r.pipe(res);
    });
    up.on('error', () => { if (!res.headersSent) res.writeHead(502); res.end(); });
    req.pipe(up);
  });
  server.on('connect', async (req, sock, head) => {              // https and websockets: a tunnel to the address
    sock.on('error', () => {});
    const m = /^(\[[0-9a-f:.]+\]|[^:]+):(\d+)$/i.exec(req.url || '');
    const ip = m ? await outThere(m[1]) : null;
    if (!ip) return refuse(sock);
    const up = net.connect(Number(m[2]), ip, () => {
      sock.write('HTTP/1.1 200 Connection Established\r\n\r\n');
      if (head && head.length) up.write(head);
      up.pipe(sock); sock.pipe(up);
    });
    up.on('error', () => refuse(sock));
    sock.on('close', () => up.destroy());
    up.on('close', () => sock.destroy());
  });
  server.on('clientError', (_e, sock) => sock.destroy());
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server.address().port)));
}

// ───────── the page ─────────

let page = null;          // the window everybody is looking at
let pub = null;           // the window that sends its picture and sound
const wc = () => page.webContents;

/** What somebody typed into the address bar: an address if it reads as one, else a search for it. */
function addressOf(text) {
  const t = String(text || '').trim().slice(0, 2000);
  if (!t) return null;
  if (/^https?:\/\//i.test(t)) { try { return new URL(t).href; } catch { return null; } }
  if (/^[a-z][a-z0-9+.-]*:/i.test(t) && !/^[\w.-]+:\d+(\/|$)/.test(t)) return null;        // file:, chrome:, javascript: and the like
  if (!/\s/.test(t) && /^[\w-]+(\.[\w-]+)+(:\d+)?(\/.*)?$/.test(t)) { try { return new URL('https://' + t).href; } catch { /* a search, then */ } }
  return SEARCH + encodeURIComponent(t);
}
const webAddress = (url) => /^https?:\/\//i.test(url);

/** The address that could not be opened, while the page saying so is up. */
let failed = '';
const WHY = { '-105': 'No site by that name was found.', '-106': "The host's PC is not connected to the internet.", '-111': 'The shared browser only opens pages out on the internet.',
  '-118': 'The site took too long to answer.', '-102': 'The site refused the connection.', '-7': 'The site took too long to answer.' };
const plain = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
function couldNotOpen(code, desc, url) {
  failed = webAddress(url) ? url : '';
  const html = `<!doctype html><meta charset="utf-8"><title>Could not open the page</title>
<body style="margin:0;height:100vh;display:grid;place-items:center;background:#14161c;color:#e8eaf0;font:16px 'Segoe UI',system-ui,sans-serif">
<div style="max-width:640px;padding:24px;text-align:center"><h2 style="margin:0 0 12px">This page could not be opened</h2>
<p style="word-break:break-all;color:#8e94a7">${plain(url).slice(0, 300)}</p><p>${plain(WHY[code] || desc || 'Something went wrong on the way to it.')}</p></div>`;
  wc().loadURL('data:text/html;charset=utf-8,' + encodeURIComponent(html)).catch(() => {});
}

let stateTimer = null;
function tellState(now) {
  if (stateTimer && !now) return;
  clearTimeout(stateTimer);
  stateTimer = setTimeout(() => {
    stateTimer = null;
    if (!page || page.isDestroyed()) return;
    const nav = wc().navigationHistory;
    const real = wc().getURL();
    const url = real.startsWith('data:') ? failed : real;         // (on the "could not be opened" page: the address that was asked for)
    const st = { k: 'state', url: webAddress(url) ? url : '', title: wc().getTitle().slice(0, 200), loading: wc().isLoadingMainFrame(), back: nav.canGoBack(), fwd: nav.canGoForward(), driver: driver.name, driverId: driver.id, cursor: cursorKind };
    toViewers(st, true);
    say({ t: 'page', url: st.url, title: st.title });
  }, now ? 0 : 60);
}

async function openPage(proxyPort) {
  const ses = session.fromPartition('persist:shared');
  await ses.setProxy({ proxyRules: `127.0.0.1:${proxyPort}`, proxyBypassRules: '<-loopback>' });
  ses.setUserAgent(ses.getUserAgent().replace(/\s(Electron|chatterday)\/\S+/gi, ''));      // an ordinary Chrome, to the sites it visits
  ses.setPermissionRequestHandler((_wc, what, done) => done(what === 'fullscreen'));       // (a video's full screen fills the page; nothing else is granted)
  ses.setPermissionCheckHandler(() => false);
  ses.on('will-download', (e) => e.preventDefault());

  page = new BrowserWindow({
    // (far off any screen: the few things Chromium draws as windows of their own, a drop-down's list or a tooltip,
    // open beside the window they belong to, and must not turn up on the host's desktop)
    x: -20000, y: -20000, width: W, height: H, useContentSize: true, show: false, frame: false, skipTaskbar: true,
    // (not full-screen-able: a video's full screen then fills the page, at the page's own size, and not the host's monitor)
    thickFrame: false, fullscreenable: false, focusable: true, backgroundColor: '#ffffff', title: 'Chatterday shared browser',
    webPreferences: { session: ses, sandbox: true, contextIsolation: true, nodeIntegration: false, backgroundThrottling: false, spellcheck: false, disableDialogs: true, webSecurity: true },
  });
  // (Windows hands a window with no frame a few dots more than it was asked for: asked again, less the difference)
  for (let i = 0; i < 3; i++) {
    const [cw, ch] = page.getContentSize();
    if (cw === W && ch === H) break;
    const [ww, wh] = page.getSize();
    page.setSize(ww - (cw - W), wh - (ch - H));
  }
  if (page.getContentSize().join('x') !== `${W}x${H}`) log('the page is', page.getContentSize().join('x'), 'not', `${W}x${H}`);
  wc().setAudioMuted(true);                                    // not out of the host's speakers: the host hears it in the app, like everybody
  wc().setWebRTCIPHandlingPolicy('disable_non_proxied_udp');   // (no way round the proxy)
  wc().setWindowOpenHandler(({ url }) => {                     // one page: a link that wants a new tab opens here instead
    if (webAddress(url)) setImmediate(() => wc().loadURL(url).catch(() => {}));
    return { action: 'deny' };
  });
  wc().on('will-navigate', (e, url) => { if (!webAddress(url)) e.preventDefault(); });
  wc().on('will-prevent-unload', (e) => e.preventDefault());   // "leave this page?" is answered yes
  for (const ev of ['did-navigate', 'did-navigate-in-page', 'page-title-updated', 'did-start-loading', 'did-stop-loading', 'did-fail-load'])
    wc().on(ev, () => tellState());
  // A page that would not load is said so, in the page's place. (-3: it was stopped, or another page overtook it.)
  wc().on('did-fail-load', (_e, code, desc, url, isMain) => { if (isMain && code !== -3) couldNotOpen(code, desc, url); });
  wc().on('cursor-changed', (_e, type) => { const k = CURSORS[type] || 'default'; if (k !== cursorKind) { cursorKind = k; toViewers({ k: 'cursor', cursor: k }, true); } });
  wc().on('render-process-gone', (_e, d) => { log('the page stopped:', d.reason); setTimeout(() => wc().loadURL(HOME).catch(() => {}), 500); });
  wc().loadURL(webAddress(cfg.url || '') ? cfg.url : HOME).catch(() => {});
}

// ───────── the driving ─────────

/** Chromium's pointer shapes, as the names a page's CSS knows them by (the viewers' own pointer takes the shape). */
const CURSORS = { pointer: 'pointer', hand: 'pointer', text: 'text', 'vertical-text': 'vertical-text', crosshair: 'crosshair', move: 'move', 'not-allowed': 'not-allowed', grab: 'grab', grabbing: 'grabbing',
  'col-resize': 'col-resize', 'row-resize': 'row-resize', 'ew-resize': 'ew-resize', 'ns-resize': 'ns-resize', 'nesw-resize': 'nesw-resize', 'nwse-resize': 'nwse-resize', 'zoom-in': 'zoom-in', 'zoom-out': 'zoom-out', wait: 'wait', progress: 'progress', help: 'help' };
let cursorKind = 'default';

/** Whoever has the mouse: the last to click, type or scroll. */
const driver = { id: '', name: '', at: 0 };
/** How long a driver who has gone still keeps the mouse from somebody else's bare movement. */
const HOLD_MS = 1500;
const pointer = { x: 0.5, y: 0.5, sent: '' };
const held = new Set();          // mouse buttons down, for dragging

const MODS = { shift: 'shift', ctrl: 'control', alt: 'alt', meta: 'meta' };
const mods = (list) => (Array.isArray(list) ? list.map((m) => MODS[m]).filter(Boolean) : []);
const BUTTONS = ['left', 'middle', 'right'];
/** Keys by the names Electron wants them. A single character is itself. */
const KEYS = { Enter: 'Enter', Backspace: 'Backspace', Tab: 'Tab', Escape: 'Escape', Delete: 'Delete', Insert: 'Insert', Home: 'Home', End: 'End', PageUp: 'PageUp', PageDown: 'PageDown',
  ArrowUp: 'Up', ArrowDown: 'Down', ArrowLeft: 'Left', ArrowRight: 'Right', ' ': 'Space', Shift: 'Shift', Control: 'Control', Alt: 'Alt', Meta: 'Meta', CapsLock: 'Capslock',
  F1: 'F1', F2: 'F2', F3: 'F3', F4: 'F4', F5: 'F5', F6: 'F6', F7: 'F7', F8: 'F8', F9: 'F9', F10: 'F10', F11: 'F11', F12: 'F12',
  MediaPlayPause: 'MediaPlayPause', MediaTrackNext: 'MediaNextTrack', MediaTrackPrevious: 'MediaPreviousTrack', AudioVolumeMute: 'VolumeMute' };

const unit = (v) => (typeof v === 'number' && v >= 0 && v <= 1 ? v : null);

function input(id, name, m) {
  if (!page || page.isDestroyed() || !m || typeof m !== 'object') return;
  if (m.k === 'hello') return tellState(true);          // somebody has just opened the Browser: they are told where it is
  const now = Date.now();
  const [vw, vh] = page.getContentSize();        // (the page's real size: what a share of the picture is a share of)
  const user = String(id).split('#')[0];
  const mine = driver.id === user;
  const takes = m.k !== 'm';                // anything but a bare movement takes the mouse
  if (!mine && !takes && (now - driver.at < HOLD_MS || held.size)) return;
  if (!mine) {
    for (const b of held) wc().sendInputEvent({ type: 'mouseUp', x: Math.round(pointer.x * (vw - 1)), y: Math.round(pointer.y * (vh - 1)), button: b });      // (the last driver's drag ends where it was)
    held.clear();
    driver.id = user; driver.name = String(name || 'Somebody').slice(0, 40);
    tellState();
  }
  driver.at = now;
  const x = unit(m.x), y = unit(m.y);
  if (x != null && y != null) { pointer.x = x; pointer.y = y; }
  const at = { x: Math.round(pointer.x * (vw - 1)), y: Math.round(pointer.y * (vh - 1)) };
  const dragging = [...held].map((b) => `${b}ButtonDown`);
  switch (m.k) {
    case 'm': wc().sendInputEvent({ type: 'mouseMove', ...at, modifiers: dragging }); break;
    case 'd': case 'u': {
      const button = BUTTONS[m.b] || 'left';
      if (m.k === 'd') { held.add(button); if (!wc().isFocused()) wc().focus(); } else held.delete(button);
      wc().sendInputEvent({ type: m.k === 'd' ? 'mouseDown' : 'mouseUp', ...at, button, clickCount: Math.min(3, Math.max(1, m.n | 0)), modifiers: mods(m.mods) });
      break;
    }
    case 'w': {
      const dx = Math.max(-2000, Math.min(2000, Number(m.dx) || 0)), dy = Math.max(-2000, Math.min(2000, Number(m.dy) || 0));
      wc().sendInputEvent({ type: 'mouseWheel', ...at, deltaX: -dx, deltaY: -dy, canScroll: true });
      break;
    }
    case 'key': {
      const key = String(m.key || '');
      const mm = mods(m.mods);
      const chord = mm.includes('control') || mm.includes('meta');
      // The clipboard is the host's own: nothing here copies onto it or pastes from it. (Pasting comes as 'text'.)
      if ((chord && /^[cvx]$/i.test(key)) || (key === 'Insert' && (mm.includes('shift') || mm.includes('control')))) return;
      if (chord && /^[-+=0]$/.test(key)) return;                // (and no zooming the page for everybody)
      const code = KEYS[key] || (key.length === 1 && key.charCodeAt(0) < 127 ? key : '');
      if (!code) { if (m.down && [...key].length === 1) wc().insertText(key).catch(() => {}); return; }      // a letter no key name covers (é, ß)
      wc().sendInputEvent({ type: m.down ? 'keyDown' : 'keyUp', keyCode: code, modifiers: mm });
      if (m.down && !chord && !mm.includes('alt') && (key.length === 1 || key === 'Enter')) wc().sendInputEvent({ type: 'char', keyCode: key === 'Enter' ? '\r' : key, modifiers: mm });
      break;
    }
    case 'text': if (typeof m.text === 'string' && m.text) wc().insertText(m.text.slice(0, 20000)).catch(() => {}); break;
    case 'nav': { const url = addressOf(m.url); if (url) wc().loadURL(url).catch(() => {}); break; }
    case 'back': if (wc().navigationHistory.canGoBack()) wc().navigationHistory.goBack(); break;
    case 'fwd': if (wc().navigationHistory.canGoForward()) wc().navigationHistory.goForward(); break;
    case 'reload': wc().reload(); break;
    case 'stop': wc().stop(); break;
    case 'home': wc().loadURL(HOME).catch(() => {}); break;
  }
}

/** Says something to everybody watching (through the publishing window, which is the one in the room). */
function toViewers(m, reliable) {
  if (pub && !pub.isDestroyed()) pub.webContents.send('say', JSON.stringify(m), !!reliable);
}
// Where the driver's pointer is, a dozen times a second while it moves: everybody else sees it, with the name beside it.
setInterval(() => {
  const s = `${pointer.x.toFixed(4)},${pointer.y.toFixed(4)},${driver.id}`;
  if (s === pointer.sent || !driver.id) return;
  pointer.sent = s;
  toViewers({ k: 'at', x: pointer.x, y: pointer.y, by: driver.id, name: driver.name }, false);
}, 80);

// ───────── the publishing window ─────────

function openPublisher() {
  // The publishing window asks to share "a screen"; what it is given is the page: its picture, and its sound.
  session.defaultSession.setDisplayMediaRequestHandler((_req, done) => done({ video: wc().mainFrame, audio: wc().mainFrame }));
  pub = new BrowserWindow({
    x: -20000, y: -18000, width: 320, height: 200, show: false, frame: false, skipTaskbar: true, focusable: false,
    webPreferences: { preload: path.join(__dirname, 'preload.cjs'), sandbox: false, contextIsolation: true, nodeIntegration: false, backgroundThrottling: false },
  });
  pub.webContents.on('console-message', (e) => { if (e.level === 'warning' || e.level === 'error') log('[publisher]', e.message); });
  pub.webContents.on('render-process-gone', (_e, d) => { log('the publisher stopped:', d.reason); app.exit(3); });      // (the server starts the whole thing again)
  pub.loadFile(path.join(__dirname, 'publisher.html'));
}
ipcMain.handle('settings', () => ({ lk: cfg.lk, token: cfg.token, livekitJs: pathToFileURL(cfg.livekitJs).href, width: W, height: H, fps: FPS, bitrate: BITRATE, codec: CODEC }));
ipcMain.on('input', (_e, id, name, text) => { let m; try { m = JSON.parse(text); } catch { return; } try { input(id, name, m); } catch (e) { log('input:', e && e.message); } });
ipcMain.on('live', (_e, on, note) => say({ t: 'live', on: !!on, note: String(note || '') }));
ipcMain.on('log', (_e, text) => log('[publisher]', text));

// ───────── the server's side ─────────

let quitting = false;
function quit() {
  if (quitting) return;
  quitting = true;
  // The publisher leaves the room first, so nobody is left looking at a frozen picture for the time it takes LiveKit to notice.
  if (pub && !pub.isDestroyed()) pub.webContents.send('bye');
  setTimeout(() => app.quit(), 400);
}
link.on('error', () => {});
link.on('close', quit);
readline.createInterface({ input: link }).on('line', (line) => {
  let m; try { m = JSON.parse(line); } catch { return; }
  if (m.op === 'quit') quit();
  else if (m.op === 'nav' && page) { const url = addressOf(m.url); if (url) wc().loadURL(url).catch(() => {}); }
});

app.whenReady().then(async () => {
  const port = await startProxy();
  await openPage(port);
  openPublisher();
  say({ t: 'ready' });
});
