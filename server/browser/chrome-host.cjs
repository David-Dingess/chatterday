// The shared browser's own program, on the real Google Chrome (host.cjs is the same thing on Electron, kept for a PC
// with no Chrome). The server (server/browser.ts) starts this with Node when somebody opens the Browser; this starts
// the Chrome that is installed on the host's PC, on a profile of its own (data/browser-chrome), and stops it again.
//
// Why Chrome itself: sites treat it as the browser it is. Films from the paid services play, an ad blocker can be
// added, and a Google account can be signed in: BY HAND, in an ordinary window on that profile ("Shared Browser
// sign-in.bat"), never from the Browser in the app. Google refuses to sign anybody in to a browser that software is
// driving, real Chrome included, and that is what this is whenever it is shared.
//
//   the page      one tab, in a Chrome window parked far off the screen and kept out of the taskbar. It is laid out
//                 1920x1080 whatever the window is.
//   the picture   a second window holds a small page of ours (publisher.js, the same one Electron uses) that asks to
//                 share a tab; Chrome is started with the switch that answers "that one" without a box to click. It
//                 sends the tab's picture and sound to the "browser" room in LiveKit. The sound is kept off the host's
//                 speakers (Chrome's own "do not play it here as well").
//   the driving   what the viewers send (clicks, the wheel, keys, addresses) is played into the tab over Chrome's
//                 debugging line, on a port of this PC only. The line also says where the tab is (address, title).
//
// What the page may NOT do is what host.cjs keeps it from, by Chrome's means: everything goes through the proxy in
// common.cjs (the internet, and nothing on this PC or the home network); nothing is downloaded; a box a page puts up
// (alert, "leave this page?") is answered at once; a new tab or pop-up is closed and opened in the one tab instead;
// camera, microphone, location and notifications are set to "no" in the profile before Chrome starts, and saving
// passwords and filling in forms are switched off there too. The host's clipboard is never pasted from.
// It talks to the server over the pipe the server opened (cfg.link), and closes Chrome when that closes.

const fs = require('node:fs');
const http = require('node:http');
const net = require('node:net');
const path = require('node:path');
const crypto = require('node:crypto');
const readline = require('node:readline');
const { spawn } = require('node:child_process');
const { WebSocket } = require('ws');
const { startProxy, addressOf, webAddress } = require('./common.cjs');

const cfg = JSON.parse(process.env.CHATTERDAY_BROWSER_HOST || '{}');
const SIZE = /^(\d{3,4})x(\d{3,4})$/.exec(process.env.CHATTERDAY_BROWSER_SIZE || '');
const W = SIZE ? Number(SIZE[1]) : 1920, H = SIZE ? Number(SIZE[2]) : 1080;
const FPS = Math.min(60, Number(process.env.CHATTERDAY_BROWSER_FPS) || 30);
const BITRATE = (Number(process.env.CHATTERDAY_BROWSER_KBPS) || 8000) * 1000;
const CODEC = /^(vp8|vp9|h264|av1)$/.test(process.env.CHATTERDAY_BROWSER_CODEC || '') ? process.env.CHATTERDAY_BROWSER_CODEC : 'vp9';
const HOME = cfg.home || 'https://duckduckgo.com/';
const SEARCH = cfg.search || 'https://duckduckgo.com/?q=';
/** The start page's title: the one tab Chrome is told to hand over without asking. */
const TITLE = 'chatterday-shared-' + crypto.randomBytes(5).toString('hex');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const link = net.connect(cfg.link || '');
const say = (m) => { try { if (!link.destroyed) link.write(JSON.stringify(m) + '\n'); } catch { /* the server has gone */ } };
const log = (...a) => say({ t: 'log', text: a.map(String).join(' ') });
process.on('uncaughtException', (e) => log('uncaught:', e && e.stack || e));
process.on('unhandledRejection', (e) => log('unhandled:', e && e.message || e));
if (!cfg.token || !cfg.lk || !cfg.profile || !cfg.link || !cfg.chrome) process.exit(2);      // started by hand, without its settings
say({ t: 'hello', key: cfg.key });

// ───────── the debugging line ─────────

let ws = null, seq = 0;
const waiting = new Map();
const heard = [];            // (sessionId, method, params) => void
function cdp(method, params = {}, sessionId) {
  return new Promise((ok, no) => {
    if (!ws || ws.readyState !== 1) return no(new Error('Chrome is not there'));
    const id = ++seq;
    waiting.set(id, [ok, no]);
    ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });
}
/** The same, for the many that need no answer (a mouse movement): a page too busy to take one is no reason to stop. */
const send = (method, params, sessionId) => void cdp(method, params, sessionId).catch(() => {});
async function connectTo(port) {
  let url = '';
  for (let i = 0; i < 80 && !url; i++) {
    await sleep(250);
    try { url = (await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl; } catch { /* not up yet */ }
  }
  if (!url) throw new Error('Chrome did not open its debugging port');
  const s = new WebSocket(url, { perMessageDeflate: false });
  await new Promise((resolve, reject) => { s.once('open', resolve); s.once('error', reject); });
  s.on('message', (raw) => {
    let m; try { m = JSON.parse(raw.toString()); } catch { return; }
    if (m.id) { const w = waiting.get(m.id); if (!w) return; waiting.delete(m.id); m.error ? w[1](new Error(m.error.message)) : w[0](m.result); }
    else for (const h of heard) { try { h(m.sessionId || '', m.method, m.params || {}); } catch (e) { log('event:', e && e.message); } }
  });
  return s;
}

// ───────── the profile, before Chrome opens it ─────────

/** Settings written into the profile each time, while Chrome is shut: "no" to what a page might ask the host for, and
 *  nothing remembered for the next person to find (passwords, addresses, cards). */
function prepareProfile() {
  const dir = path.join(cfg.profile, 'Default'), file = path.join(dir, 'Preferences');
  fs.mkdirSync(dir, { recursive: true });
  let p = {};
  try { p = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { /* a new profile */ }
  const at = (o, k) => (o[k] && typeof o[k] === 'object' ? o[k] : (o[k] = {}));
  Object.assign(at(at(p, 'profile'), 'default_content_setting_values'), { notifications: 2, geolocation: 2, media_stream_camera: 2, media_stream_mic: 2, automatic_downloads: 2, clipboard: 2 });
  Object.assign(p.profile, { password_manager_enabled: false, exit_type: 'Normal', exited_cleanly: true });
  Object.assign(at(p, 'autofill'), { profile_enabled: false, credit_card_enabled: false });
  Object.assign(at(p, 'translate'), { enabled: false });
  Object.assign(at(p, 'browser'), { check_default_browser: false });
  p.credentials_enable_service = false;
  p.credentials_enable_autosignin = false;
  try { fs.writeFileSync(file, JSON.stringify(p)); } catch (e) { log('the profile settings could not be written:', e.message); }
}
/** A Chrome left on this profile by a host that stopped without closing it (it writes its port in the profile): closed first. */
async function closeLeftOver() {
  let port = 0;
  try { port = Number(fs.readFileSync(path.join(cfg.profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]); } catch { return; }
  if (!port) return;
  try {
    const url = (await (await fetch(`http://127.0.0.1:${port}/json/version`, { signal: AbortSignal.timeout(1500) })).json()).webSocketDebuggerUrl;
    const s = new WebSocket(url);
    await new Promise((resolve, reject) => { s.once('open', resolve); s.once('error', reject); });
    s.send(JSON.stringify({ id: 1, method: 'Browser.close' }));
    log('closed a Chrome that had been left running on the profile');
    await sleep(3000);
  } catch { /* nothing there */ }
}

// ───────── the page ─────────

let pageT = '', pageS = '';        // the tab everybody is looking at: its target, and the session on it
let ctlT = '', ctlS = '';          // the page that sends its picture
let mainFrame = '';
const at = { url: '', title: '', loading: false };
let live = false, quitting = false, chrome = null;
/** The tab's own title, while it is wearing the start page's so that Chrome hands it over. */
let ownTitle = null;

let stateTimer = null;
function tellState(now) {
  if (stateTimer && !now) return;
  clearTimeout(stateTimer);
  stateTimer = setTimeout(async () => {
    stateTimer = null;
    if (!pageS) return;
    let back = false, fwd = false;
    try { const h = await cdp('Page.getNavigationHistory', {}, pageS); back = h.currentIndex > 0; fwd = h.currentIndex < h.entries.length - 1; } catch { /* mid-navigation */ }
    const url = webAddress(at.url) && !at.url.startsWith(origin) ? at.url : '';
    const title = at.title === TITLE ? '' : at.title.slice(0, 200);
    toViewers({ k: 'state', url, title, loading: at.loading, back, fwd, driver: driver.name, driverId: driver.id, cursor: 'default' }, true);
    say({ t: 'page', url, title });
  }, now ? 0 : 80);
}
const go = (url) => { if (pageS && url) send('Page.navigate', { url }, pageS); };

// ───────── the driving ─────────

/** Whoever has the mouse: the last to click, type or scroll. */
const driver = { id: '', name: '', at: 0 };
const HOLD_MS = 1500;
const pointer = { x: 0.5, y: 0.5, sent: '' };
const held = new Set();          // mouse buttons down, for dragging
const BUTTONS = ['left', 'middle', 'right'], BIT = { left: 1, right: 2, middle: 4 };
const MOD = { alt: 1, ctrl: 2, meta: 4, shift: 8 };
const mods = (list) => (Array.isArray(list) ? list.reduce((n, m) => n | (MOD[m] || 0), 0) : 0);
const buttons = () => [...held].reduce((n, b) => n | BIT[b], 0);
/** Keys as Chrome wants them: Windows' number for the key, and its place on the keyboard. */
const NAMED = { Enter: [13], Backspace: [8], Tab: [9], Escape: [27], ' ': [32, 'Space'], PageUp: [33], PageDown: [34], End: [35], Home: [36], ArrowLeft: [37], ArrowUp: [38], ArrowRight: [39], ArrowDown: [40],
  Insert: [45], Delete: [46], Shift: [16, 'ShiftLeft'], Control: [17, 'ControlLeft'], Alt: [18, 'AltLeft'], Meta: [91, 'MetaLeft'], CapsLock: [20],
  F1: [112], F2: [113], F3: [114], F4: [115], F5: [116], F6: [117], F7: [118], F8: [119], F9: [120], F10: [121], F11: [122], F12: [123] };
const MARKS = [[186, 'Semicolon', ';:'], [187, 'Equal', '=+'], [188, 'Comma', ',<'], [189, 'Minus', '-_'], [190, 'Period', '.>'], [191, 'Slash', '/?'], [192, 'Backquote', '`~'],
  [219, 'BracketLeft', '[{'], [220, 'Backslash', '\\|'], [221, 'BracketRight', ']}'], [222, 'Quote', '\'"']];
function keyOf(key) {
  if (NAMED[key]) return { vk: NAMED[key][0], code: NAMED[key][1] || key };
  if (key.length !== 1) return null;
  if (/[a-z]/i.test(key)) return { vk: key.toUpperCase().charCodeAt(0), code: 'Key' + key.toUpperCase() };
  if (/[0-9]/.test(key)) return { vk: key.charCodeAt(0), code: 'Digit' + key };
  const shifted = ')!@#$%^&*('.indexOf(key);
  if (shifted >= 0) return { vk: 48 + shifted, code: 'Digit' + shifted };
  const m = MARKS.find((x) => x[2].includes(key));
  return m ? { vk: m[0], code: m[1] } : null;
}
const unit = (v) => (typeof v === 'number' && v >= 0 && v <= 1 ? v : null);

function input(id, name, m) {
  if (!pageS || !m || typeof m !== 'object') return;
  if (m.k === 'hello') return tellState(true);          // somebody has just opened the Browser: they are told where it is
  const now = Date.now();
  const user = String(id).split('#')[0];
  const mine = driver.id === user;
  const takes = m.k !== 'm';                // anything but a bare movement takes the mouse
  if (!mine && !takes && (now - driver.at < HOLD_MS || held.size)) return;
  const xy = () => ({ x: Math.round(pointer.x * (W - 1)), y: Math.round(pointer.y * (H - 1)) });
  if (!mine) {
    for (const b of held) send('Input.dispatchMouseEvent', { type: 'mouseReleased', ...xy(), button: b, clickCount: 1 }, pageS);      // (the last driver's drag ends where it was)
    held.clear();
    driver.id = user; driver.name = String(name || 'Somebody').slice(0, 40);
    tellState();
  }
  driver.at = now;
  const x = unit(m.x), y = unit(m.y);
  if (x != null && y != null) { pointer.x = x; pointer.y = y; }
  switch (m.k) {
    case 'm': send('Input.dispatchMouseEvent', { type: 'mouseMoved', ...xy(), button: [...held][0] || 'none', buttons: buttons() }, pageS); break;
    case 'd': case 'u': {
      const button = BUTTONS[m.b] || 'left';
      if (m.k === 'd') held.add(button);
      const down = buttons();
      if (m.k === 'u') held.delete(button);
      send('Input.dispatchMouseEvent', { type: m.k === 'd' ? 'mousePressed' : 'mouseReleased', ...xy(), button, buttons: m.k === 'd' ? down : buttons(), clickCount: Math.min(3, Math.max(1, m.n | 0)), modifiers: mods(m.mods) }, pageS);
      break;
    }
    case 'w': {
      const dx = Math.max(-2000, Math.min(2000, Number(m.dx) || 0)), dy = Math.max(-2000, Math.min(2000, Number(m.dy) || 0));
      send('Input.dispatchMouseEvent', { type: 'mouseWheel', ...xy(), deltaX: dx, deltaY: dy }, pageS);
      break;
    }
    case 'key': {
      const key = String(m.key || '');
      const mm = mods(m.mods), chord = !!(mm & (MOD.ctrl | MOD.meta));
      // The clipboard is the host's own: nothing here copies onto it or pastes from it. (Pasting comes as 'text'.)
      if ((chord && /^[cvx]$/i.test(key)) || (key === 'Insert' && (mm & (MOD.shift | MOD.ctrl)))) return;
      if (chord && /^[-+=0]$/.test(key)) return;                // (and no zooming the page for everybody)
      const k = keyOf(key);
      if (!k) { if (m.down && [...key].length === 1) send('Input.insertText', { text: key }, pageS); return; }      // a letter no key covers (é, ß)
      const text = m.down && !chord && !(mm & MOD.alt) ? (key === 'Enter' ? '\r' : key.length === 1 ? key : '') : '';
      send('Input.dispatchKeyEvent', { type: !m.down ? 'keyUp' : text ? 'keyDown' : 'rawKeyDown', key, code: k.code, windowsVirtualKeyCode: k.vk, nativeVirtualKeyCode: k.vk, modifiers: mm, ...(text ? { text, unmodifiedText: text } : {}) }, pageS);
      break;
    }
    case 'text': if (typeof m.text === 'string' && m.text) send('Input.insertText', { text: m.text.slice(0, 20000) }, pageS); break;
    case 'nav': go(addressOf(m.url, SEARCH)); break;
    case 'back': case 'fwd':
      cdp('Page.getNavigationHistory', {}, pageS).then((h) => {
        const e = h.entries[h.currentIndex + (m.k === 'back' ? -1 : 1)];
        if (e) send('Page.navigateToHistoryEntry', { entryId: e.id }, pageS);
      }).catch(() => {});
      break;
    case 'reload': send('Page.reload', {}, pageS); break;
    case 'stop': send('Page.stopLoading', {}, pageS); break;
    case 'home': go(HOME); break;
  }
}

/** Says something to everybody watching (through the publishing page, which is the one in the room). */
function toPublisher(m, gesture) {
  if (ctlS) send('Runtime.evaluate', { expression: `window.fromHost && window.fromHost(${JSON.stringify(m)})`, userGesture: !!gesture }, ctlS);
}
const toViewers = (m, reliable) => toPublisher({ t: 'say', text: JSON.stringify(m), reliable: !!reliable });
// Where the driver's pointer is, a dozen times a second while it moves: everybody else sees it, with the name beside it.
setInterval(() => {
  const s = `${pointer.x.toFixed(4)},${pointer.y.toFixed(4)},${driver.id}`;
  if (s === pointer.sent || !driver.id || !live) return;
  pointer.sent = s;
  toViewers({ k: 'at', x: pointer.x, y: pointer.y, by: driver.id, name: driver.name }, false);
}, 80);

// ───────── the publishing page ─────────

/** The pages of our own that Chrome opens: the tab's first page, and the publisher with the two scripts it runs. */
let origin = '';
function startWeb() {
  const files = {
    '/publisher.js': [path.join(__dirname, 'publisher.js'), 'text/javascript'],
    '/bridge.js': [path.join(__dirname, 'chrome-bridge.js'), 'text/javascript'],
    '/livekit.js': [cfg.livekitJs, 'text/javascript'],
  };
  const page = (body) => `<!doctype html><html><head><meta charset="utf-8">${body}</html>`;
  const server = http.createServer((req, res) => {
    const p = (req.url || '').split('?')[0];
    const head = { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' };
    if (p === '/start') return void res.writeHead(200, { ...head, 'Content-Type': 'text/html; charset=utf-8' }).end(page(`<title>${TITLE}</title></head><body style="margin:0;height:100vh;display:grid;place-items:center;background:#14161c;color:#8e94a7;font:20px 'Segoe UI',system-ui,sans-serif">Starting the browser…</body>`));
    if (p === '/publisher') return void res.writeHead(200, { ...head, 'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': "default-src 'none'; script-src 'self'; connect-src ws://127.0.0.1:* http://127.0.0.1:*" })
      .end(page('<title>Chatterday shared browser (publisher)</title></head><body><script src="/bridge.js"></script><script src="/publisher.js"></script></body>'));
    const f = files[p];
    if (!f) return void res.writeHead(404, head).end();
    fs.readFile(f[0], (err, data) => (err ? res.writeHead(500, head).end() : res.writeHead(200, { ...head, 'Content-Type': f[1] }).end(data)));
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server.address().port)));
}

/** Has the publishing page ask Chrome for the tab. Chrome hands a tab over only at a click, and only (without its
 *  "choose what to share" box) the one whose title it was started with: so the tab wears that title for the moment. */
let startTimer = null, watchdog = null;
function askStart(ms) {
  clearTimeout(startTimer);
  startTimer = setTimeout(async () => {
    if (quitting || !ctlS || !pageS) return;
    try {
      const r = await cdp('Runtime.evaluate', { expression: `(() => { const t = document.title; if (t !== ${JSON.stringify(TITLE)}) document.title = ${JSON.stringify(TITLE)}; return t; })()`, returnByValue: true }, pageS);
      const was = r.result && r.result.value;
      if (typeof was === 'string' && was !== TITLE) ownTitle = was;
    } catch { /* a page that takes no script (Chrome's own "cannot be reached"): the start below then finds no tab, and the watchdog starts everything again */ }
    await sleep(200);
    toPublisher({ t: 'start' }, true);
    clearTimeout(watchdog);
    watchdog = setTimeout(() => { if (!live && !quitting) { log('its picture did not start; starting again'); quit(3); } }, 20_000);
  }, ms || 0);
}
function giveTitleBack() {
  if (ownTitle == null || !pageS) return;
  const t = ownTitle; ownTitle = null;
  send('Runtime.evaluate', { expression: `if (document.title === ${JSON.stringify(TITLE)}) document.title = ${JSON.stringify(t)}` }, pageS);
}
function fromPublisher(m) {
  if (m.t === 'input') { let d; try { d = JSON.parse(m.text); } catch { return; } input(m.id, m.name, d); }
  else if (m.t === 'log') log('[publisher]', m.text);
  else if (m.t === 'start') askStart(m.ms);
  else if (m.t === 'ready') toPublisher({ t: 'settings', cfg: { lk: cfg.lk, token: cfg.token, livekitJs: '/livekit.js', width: W, height: H, fps: FPS, bitrate: BITRATE, codec: CODEC } });
  else if (m.t === 'live') {
    const first = !live && m.on && !at.url.replace(origin, '').replace('/start', '');
    live = !!m.on;
    if (live) { clearTimeout(watchdog); giveTitleBack(); }
    say({ t: 'live', on: live, note: String(m.note || '') });
    if (first) go(webAddress(cfg.url || '') ? cfg.url : HOME);        // its picture is going out: now to where it was (or home)
    tellState(true);
  }
}

// ───────── Chrome ─────────

function quit(code = 0) {
  if (quitting) return;
  quitting = true;
  toPublisher({ t: 'bye' });        // it leaves the room first, so nobody is left looking at a frozen picture
  setTimeout(() => {
    cdp('Browser.close').catch(() => {});
    // (asked to close; only if it has not within a few seconds is it stopped the hard way)
    const hard = setTimeout(() => { try { chrome && chrome.kill(); } catch { /* gone */ } process.exit(code); }, 6000);
    const gone = () => { clearTimeout(hard); process.exit(code); };
    if (!chrome || chrome.exitCode != null) gone(); else chrome.once('exit', gone);
  }, 300);
}
link.on('error', () => {});
link.on('close', () => quit(0));
readline.createInterface({ input: link }).on('line', (line) => {
  let m; try { m = JSON.parse(line); } catch { return; }
  if (m.op === 'quit') quit(0);
  else if (m.op === 'nav') go(addressOf(m.url, SEARCH));
});

/** Out of the taskbar and Alt+Tab: its windows are off the screen, and nothing the host should trip over. */
function tuckAway(pid) {
  if (process.platform !== 'win32') return;
  try { spawn('powershell.exe', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', path.join(__dirname, 'tuck.ps1'), '-ProcessId', String(pid)], { stdio: 'ignore', windowsHide: true }).on('error', () => {}); }
  catch { /* they stay in the taskbar, then */ }
}

(async () => {
  prepareProfile();
  await closeLeftOver();
  const lkPort = Number(new URL(cfg.lk.replace(/^ws/, 'http')).port) || 7880;
  const webPort = await startWeb();
  origin = `http://127.0.0.1:${webPort}`;
  const proxyPort = await startProxy([webPort, lkPort]);
  // A port of this PC only, and never 0: with "any port" Chrome calls itself automated to every page it opens.
  const debugPort = await new Promise((resolve) => { const s = net.createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => resolve(p)); }); });
  chrome = spawn(cfg.chrome, [
    `--user-data-dir=${cfg.profile}`, `--remote-debugging-port=${debugPort}`,
    '--no-first-run', '--no-default-browser-check', '--disable-sync', '--hide-crash-restore-bubble', '--force-device-scale-factor=1',
    `--proxy-server=http://127.0.0.1:${proxyPort}`, '--proxy-bypass-list=<-loopback>',
    `--auto-select-tab-capture-source-by-title=${TITLE}`, '--autoplay-policy=no-user-gesture-required',
    // No window of its own at the start: one that Chrome opens itself comes to the front and takes the keyboard from
    // whatever the host is doing (a game, for three seconds, when this was tried). The two it needs are opened below,
    // over the debugging line, "in the background" and far off the screen.
    '--no-startup-window',
  ], { stdio: 'ignore' });
  chrome.on('error', (e) => { log('Chrome could not be started:', e.message); process.exit(4); });
  chrome.on('exit', () => { if (!quitting) { log('Chrome closed by itself'); process.exit(3); } });

  ws = await connectTo(debugPort);
  ws.on('close', () => { if (!quitting) { log('lost the line to Chrome'); quit(3); } });

  // the one tab: found, held to 1920x1080, and listened to
  pageT = (await cdp('Target.createTarget', { url: `${origin}/start`, newWindow: true, left: -30000, top: -30000, width: W + 16, height: H + 140, background: true })).targetId;
  pageS = (await cdp('Target.attachToTarget', { targetId: pageT, flatten: true })).sessionId;
  at.url = `${origin}/start`; at.title = TITLE;
  heard.push((session, method, p) => {
    if (method === 'Target.targetInfoChanged' || method === 'Target.targetCreated') {
      const t = p.targetInfo;
      if (t.targetId === pageT) { at.url = t.url; at.title = t.title; tellState(); }
      // One tab: anything else a page opens (a new tab, a pop-up) is closed, and what it was for opens in the tab.
      else if (t.type === 'page' && t.targetId !== ctlT && ctlT) {
        if (webAddress(t.url) && !t.url.startsWith(origin)) { go(t.url); send('Target.closeTarget', { targetId: t.targetId }); }
        else if (method === 'Target.targetCreated') setTimeout(() => send('Target.closeTarget', { targetId: t.targetId }), 4000);      // (still blank: given a moment to say where it is going)
      }
    } else if (method === 'Target.targetDestroyed' && p.targetId === pageT && !quitting) { log('the tab was closed'); quit(3); }
    else if (session === pageS) {
      if (method === 'Page.javascriptDialogOpening') send('Page.handleJavaScriptDialog', { accept: true }, pageS);
      else if (method === 'Page.frameStartedLoading' && p.frameId === mainFrame) { at.loading = true; tellState(); }
      else if (method === 'Page.frameStoppedLoading' && p.frameId === mainFrame) { at.loading = false; tellState(); }
      else if (method === 'Page.frameNavigated' && !p.frame.parentId) { mainFrame = p.frame.id; tellState(); }
      else if (method === 'Page.navigatedWithinDocument') tellState();
    } else if (session === ctlS && method === 'Runtime.bindingCalled' && p.name === 'hostSend') {
      let m; try { m = JSON.parse(p.payload); } catch { return; }
      fromPublisher(m);
    }
  });
  await cdp('Page.enable', {}, pageS);
  mainFrame = (await cdp('Page.getFrameTree', {}, pageS)).frameTree.frame.id;
  await cdp('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false }, pageS);
  await cdp('Emulation.setFocusEmulationEnabled', { enabled: true }, pageS).catch(() => {});
  await cdp('Browser.setDownloadBehavior', { behavior: 'deny' }).catch(() => {});

  // the publishing page, in a small window of its own beside it
  ctlT = (await cdp('Target.createTarget', { url: 'about:blank', newWindow: true, left: -30000, top: -27000, width: 480, height: 320, background: true })).targetId;
  ctlS = (await cdp('Target.attachToTarget', { targetId: ctlT, flatten: true })).sessionId;
  await cdp('Runtime.enable', {}, ctlS);
  await cdp('Runtime.addBinding', { name: 'hostSend' }, ctlS);
  await cdp('Page.enable', {}, ctlS);
  // (whatever else Chrome opened by itself, a tab it restored from last time, is closed: one tab, and one sound)
  for (const t of (await cdp('Target.getTargets')).targetInfos) if (t.type === 'page' && t.targetId !== pageT && t.targetId !== ctlT) send('Target.closeTarget', { targetId: t.targetId });
  await cdp('Target.setDiscoverTargets', { discover: true });
  await cdp('Page.navigate', { url: `${origin}/publisher` }, ctlS);
  tuckAway(chrome.pid);
  say({ t: 'ready' });
})().catch((e) => { log('could not start:', e && e.message || e); quit(4); });
