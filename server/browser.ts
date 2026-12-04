// The shared browser: one web page, running on this PC with no window to see, that everybody can open, watch and
// drive together (a film, an article, anything). The page itself is a small Electron program (server/browser/host.cjs,
// which says how it works and what it is kept from); this file starts it when somebody opens the Browser, tells
// everybody who has it open and what it is on, and stops it a couple of minutes after the last of them has left.
//
// Its picture and sound go through LiveKit, in a room of its own ("browser"), apart from the voice chats: nobody has
// to be in a call to watch, and a call does not carry it. Clicks and typing go back the same way, straight to the
// page, so none of that passes through here.
//
// Not on phones, and not from outside (the public door carries no LiveKit). Off altogether with CHATTERDAY_BROWSER=0,
// or by the admin from the Browser's own bar (kept in kv, so it stays off over a restart). In .env:
//   CHATTERDAY_BROWSER_HOME     the page it starts on (https://duckduckgo.com/ if not set)
//   CHATTERDAY_BROWSER_SEARCH   where a search typed into the address bar goes, the words added on the end
//                              (https://duckduckgo.com/?q= if not set; Google's is https://www.google.com/search?q=)

import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import type { ChildProcess } from 'node:child_process';
import readline from 'node:readline';
import { AccessToken } from 'livekit-server-sdk';
import type { WebSocket } from 'ws';
import { DATA, LK, ROOT, secrets } from './config.ts';
import { getKV, rid, setKV } from './db.ts';
import { voiceReady } from './livekit.ts';

const ROOM = 'browser';
/** The name the page goes by in the room: the one whose picture the viewers show, and whose word they take. */
export const BROWSER_HOST = 'browser-host';
// Which program is the page. The real Google Chrome if this PC has one (server/browser/chrome-host.cjs, run with Node):
// sites treat it as the browser it is, and a Google account can be signed in to it by hand ("Shared Browser
// sign-in.bat"). Otherwise Electron (server/browser/host.cjs), which is Chrome's engine and not Chrome: Google will not
// sign in to it at all, and the paid film services do not play. CHATTERDAY_BROWSER_ENGINE=electron (or chrome) says
// which outright; CHATTERDAY_BROWSER_CHROME is where chrome.exe is, if not in one of the usual places.
const HOST = path.join(ROOT, 'server', 'browser', 'host.cjs');
const CHROME_HOST = path.join(ROOT, 'server', 'browser', 'chrome-host.cjs');
const CHROME = [
  process.env.CHATTERDAY_BROWSER_CHROME ?? '',
  ...(process.platform === 'win32' ? [process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].map((d) => (d ? path.join(d, 'Google', 'Chrome', 'Application', 'chrome.exe') : '')) : []),
].find((f) => f && fs.existsSync(f)) ?? '';
const ELECTRON = process.env.CHATTERDAY_BROWSER_EXE
  || path.join(ROOT, 'desktop', 'node_modules', 'electron', 'dist', process.platform === 'win32' ? 'electron.exe' : 'electron');
const LIVEKIT_JS = path.join(ROOT, 'node_modules', 'livekit-client', 'dist', 'livekit-client.umd.js');
/** How long the page stays up with nobody looking at it. (Long enough to come back from a reload, or a server restart.) */
const IDLE_MS = Number(process.env.CHATTERDAY_BROWSER_IDLE_MS) || 2 * 60_000;

type Conn = { userId: string; ws: WebSocket; kind: string; outside: boolean };

export function makeBrowser(o: {
  /** Sends to every page there is. */
  everyone: (msg: unknown) => void;
  isAdmin: (userId: string) => boolean;
}) {
  const wanted = process.env.CHATTERDAY_BROWSER_ENGINE ?? '';
  const engine: 'chrome' | 'electron' | '' = process.env.CHATTERDAY_BROWSER === '0' || !fs.existsSync(LIVEKIT_JS) ? ''
    : CHROME && wanted !== 'electron' ? 'chrome'
    : fs.existsSync(ELECTRON) && wanted !== 'chrome' ? 'electron' : '';
  const installed = engine !== '';
  if (!installed && process.env.CHATTERDAY_BROWSER !== '0') console.log('[browser] no Chrome and no Electron here (desktop/node_modules), so there is no shared browser.');
  else if (installed) console.log(`[browser] the shared browser is ${engine === 'chrome' ? `Chrome (${CHROME})` : 'Electron'}.`);
  let off = getKV('browser.off') === '1';
  let child: ChildProcess | null = null;
  let live = false;                  // its picture is going out
  let page = { url: getKV('browser.url'), title: '' };
  let idle: NodeJS.Timeout | null = null;
  let saveTimer: NodeJS.Timeout | null = null;
  /** When the last few copies of the page started: one that keeps falling over is left alone for a while. */
  let starts: number[] = [];
  let starting = false;
  let waitingForVoice = false;
  /** Says something to the page that is running (down its pipe). */
  let tell: (m: unknown) => void = () => {};
  const viewers = new Map<WebSocket, string>();
  const hooked = new WeakSet<WebSocket>();        // (connections already being listened to for their closing)

  const can = () => installed && !off;
  const state = () => ({ t: 'browser', can: can(), off, on: !!child, live, url: page.url, title: page.title, viewers: [...new Set(viewers.values())] });
  let last = '';
  const push = () => {
    const s = state(), text = JSON.stringify(s);
    if (text === last) return;
    last = text;
    o.everyone(s);
  };

  async function start() {
    if (child || starting || !can()) return;
    // Straight after a restart the pages are back before LiveKit is: whoever had the Browser open asks for it at once,
    // and was left looking at "Starting the browser..." for good. So it is tried again until LiveKit is up.
    if (!voiceReady) {
      if (viewers.size && !waitingForVoice) { waitingForVoice = true; setTimeout(() => { waitingForVoice = false; void start(); }, 1500); }
      return;
    }
    const now = Date.now();
    starts = starts.filter((t) => now - t < 60_000);
    if (starts.length >= 4) return void console.warn('[browser] it keeps stopping; leaving it alone for a minute.');
    starts.push(now);
    starting = true;
    try { await run(); } catch (e: any) { console.warn(`[browser] could not be started (${e.message}).`); } finally { starting = false; }
    push();
  }
  async function run() {
    const at = new AccessToken(secrets.livekitKey, secrets.livekitSecret, { identity: BROWSER_HOST, name: 'Browser', ttl: 7 * 24 * 3600 });
    at.addGrant({ room: ROOM, roomJoin: true, canPublish: true, canSubscribe: true, canPublishData: true });
    const token = await at.toJwt();
    // How the page and this server talk: a pipe of this server's own, a line of JSON at a time. The page quits when
    // it closes, so it never outlives the server. (Electron on Windows is given a stdin that is already closed.)
    const key = rid(18), name = `chatterday-browser-${process.pid}-${rid(6)}`;
    const link = process.platform === 'win32' ? '\\\\.\\pipe\\' + name : path.join(os.tmpdir(), `${name}.sock`);
    let sock: net.Socket | null = null;
    let heard: (m: any) => void = () => {};
    const pipe = net.createServer((s) => {
      s.on('error', () => {});
      if (sock) return void s.destroy();                 // one page, one line to it
      let known = false;
      readline.createInterface({ input: s }).on('line', (line) => {
        let m: any;
        try { m = JSON.parse(line); } catch { return; }
        if (!m) return;
        if (!known) { if (m.t !== 'hello' || m.key !== key) return void s.destroy(); known = true; sock = s; return; }
        heard(m);
      });
    });
    pipe.on('error', (e) => console.warn(`[browser] its pipe: ${e.message}`));
    await new Promise<void>((resolve, reject) => { pipe.once('error', reject); pipe.listen(link, resolve); });
    if (!can()) return void pipe.close();
    const env: NodeJS.ProcessEnv = { ...process.env, CHATTERDAY_BROWSER_HOST: JSON.stringify({
      link, key, lk: `ws://127.0.0.1:${LK.port}`, token, profile: path.join(DATA, engine === 'chrome' ? 'browser-chrome' : 'browser'), chrome: CHROME, livekitJs: LIVEKIT_JS, url: page.url,
      ...(process.env.CHATTERDAY_BROWSER_HOME ? { home: process.env.CHATTERDAY_BROWSER_HOME } : {}),
      ...(process.env.CHATTERDAY_BROWSER_SEARCH ? { search: process.env.CHATTERDAY_BROWSER_SEARCH } : {}),
    }) };
    delete env.ELECTRON_RUN_AS_NODE;
    let mine: ChildProcess;
    try { mine = engine === 'chrome' ? spawn(process.execPath, [CHROME_HOST], { env, stdio: 'ignore', windowsHide: true }) : spawn(ELECTRON, [HOST], { env, stdio: 'ignore', windowsHide: true }); }
    catch (e) { pipe.close(); throw e; }
    child = mine;
    tell = (m) => { try { sock?.write(JSON.stringify(m) + '\n'); } catch { /* it has gone */ } };
    console.log('[browser] started.');
    heard = (m) => {
      if (child !== mine) return;
      if (m.t === 'log') console.log('[browser]', String(m.text).slice(0, 500));
      else if (m.t === 'live') { live = !!m.on; if (m.note) console.log(`[browser] ${live ? 'live' : 'not live'}: ${m.note}`); push(); }
      else if (m.t === 'page') {
        page = { url: String(m.url ?? '').slice(0, 2000), title: String(m.title ?? '').slice(0, 200) };
        // (where it is, kept for the next time it starts; not on every step of a page that rewrites its own address)
        saveTimer ??= setTimeout(() => { saveTimer = null; if (page.url) setKV('browser.url', page.url); }, 5000);
        push();
      }
    };
    const gone = (why: string) => {
      if (child !== mine) return;
      child = null; live = false;
      sock?.destroy(); pipe.close();
      console.log(`[browser] stopped (${why}).`);
      push();
      if (viewers.size && can()) setTimeout(() => void start(), 2000);        // somebody is still looking at it: it fell over
    };
    mine.on('exit', (code) => gone(`exit ${code}`));
    mine.on('error', (e) => gone(e.message));
  }

  /** Asks the page to close, properly (it leaves the room and lets go of the graphics card); only then, if it has not, the hard way. */
  function stop() {
    const mine = child;
    if (!mine) return;
    tell({ op: 'quit' });
    setTimeout(() => { if (child === mine) mine.kill(); }, 8000).unref();
  }

  function settle() {
    if (idle) { clearTimeout(idle); idle = null; }
    if (viewers.size) return void start();
    if (child) idle = setTimeout(() => { idle = null; if (!viewers.size) stop(); }, IDLE_MS);
  }
  function leave(ws: WebSocket) {
    if (!viewers.delete(ws)) return;
    settle();
    push();
  }

  return {
    state,
    /** A page saying something about the Browser: that it is there (hello), has opened it, or closed it; the admin switching it off or on. */
    handle(c: Conn, d: any) {
      const send = (m: unknown) => { if (c.ws.readyState === 1) c.ws.send(JSON.stringify(m)); };
      switch (d.op) {
        case 'hello': send(state()); break;
        case 'open':
          if (c.kind === 'phone' || c.outside || !can()) return send(state());
          if (!hooked.has(c.ws)) { hooked.add(c.ws); c.ws.once('close', () => leave(c.ws)); }
          viewers.set(c.ws, c.userId);
          settle();
          push();
          break;
        case 'close': leave(c.ws); break;
        case 'power':                              // the admin: off for everybody (and it stays off), or back on
          if (!o.isAdmin(c.userId)) return;
          off = d.on === false;
          setKV('browser.off', off ? '1' : '0');
          if (off) { viewers.clear(); if (idle) { clearTimeout(idle); idle = null; } stop(); }
          push();
          break;
      }
    },
    /** A pass into the room for somebody opening the Browser: to watch, and to send their clicks and keys; not to publish. */
    async token(user: { id: string; name: string }) {
      if (!can()) throw new Error(off ? 'The shared browser is switched off.' : 'There is no shared browser on this server.');
      if (!voiceReady) throw new Error('Voice is not running on the server, and the shared browser needs it.');
      // (a name of its own for each window: the same person with the app and a browser tab open is two viewers, not one thrown out by the other)
      const at = new AccessToken(secrets.livekitKey, secrets.livekitSecret, { identity: `${user.id}#${rid(4)}`, name: user.name, ttl: 6 * 3600 });
      at.addGrant({ room: ROOM, roomJoin: true, canPublish: false, canSubscribe: true, canPublishData: true });
      return { token: await at.toJwt(), host: BROWSER_HOST };
    },
    stop,
  };
}
