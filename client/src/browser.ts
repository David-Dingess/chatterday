// The shared browser: one web page, running on the host's PC, that everybody who opens the Browser sees and can drive
// (server/browser.ts starts it; server/browser/host.cjs is the page itself). Its picture and sound come through the
// voice engine in a room of their own, apart from the voice chats, so nobody has to be in a call to watch. What is
// done to the picture here (a click, the wheel, typing, an address) goes back the same way, straight to the page.
//
// This file is the connection and what is known about the page; client/src/components/Browser.tsx draws it.
import { create } from 'zustand';
import type { RemoteTrack, Room } from 'livekit-client';
import { api } from './api';
import { loadLivekit } from './livekit';
import { hooks, send, useStore } from './store';

/** What the server says about the Browser, to everybody: whether there is one, whether it is running, what it is on, who has it open. */
type Shared = { can: boolean; off: boolean; on: boolean; live: boolean; url: string; title: string; viewers: string[] };
/** What the page itself says, to whoever is watching: where it is, and who has the mouse. */
type Page = { url: string; title: string; loading: boolean; back: boolean; fwd: boolean; /** who has the mouse: their id, and their name */ driver: string; driverName: string; cursor: string };
type State = {
  shared: Shared;
  /** '' not open here · connecting · waiting (in the room, no picture yet) · live · error */
  phase: '' | 'connecting' | 'waiting' | 'live' | 'error';
  error: string;
  page: Page;
  /** The driver's pointer, as a share of the picture each way; and whose it is. */
  at: { x: number; y: number; by: string; name: string; when: number } | null;
  /** Goes up whenever the picture's track changes, so the video is attached again. */
  rev: number;
  volume: number;
};
const NO_PAGE: Page = { url: '', title: '', loading: false, back: false, fwd: false, driver: '', driverName: '', cursor: 'default' };
const VOLUME_KEY = 'fc_browser_vol';
const savedVolume = () => { try { const v = Number(localStorage.getItem(VOLUME_KEY) ?? '0.7'); return v >= 0 && v <= 1 ? v : 0.7; } catch { return 0.7; } };

export const useBrowser = create<State>(() => ({
  shared: { can: false, off: false, on: false, live: false, url: '', title: '', viewers: [] },
  phase: '', error: '', page: NO_PAGE, at: null, rev: 0, volume: savedVolume(),
}));
const set = useBrowser.setState;

// Whoever had the Browser open when the page was loaded again (a new version of the app, F5) is put back in front of it.
const OPEN_KEY = 'fc_browser_open';
let first = true;
hooks.browser.push((d) => {
  set({ shared: { can: !!d.can, off: !!d.off, on: !!d.on, live: !!d.live, url: String(d.url ?? ''), title: String(d.title ?? ''), viewers: Array.isArray(d.viewers) ? d.viewers.map(String) : [] } });
  if (!first) return;
  first = false;
  try {
    if (sessionStorage.getItem(OPEN_KEY) !== '1') return;
    sessionStorage.removeItem(OPEN_KEY);
    const s = useStore.getState();
    if (d.can && s.view.kind === 'hangout') useStore.setState({ view: { kind: 'browser' } });
  } catch { /* they open it again by hand, then */ }
});
// (and again whenever the connection to the server comes back: it has forgotten who had the Browser open)
hooks.ready.push(() => { send({ t: 'browser', op: 'hello' }); if (inside) send({ t: 'browser', op: 'open' }); });

let inside = false;           // the Browser is open in this window
let room: Room | null = null;
let hostId = 'browser-host';
let video: RemoteTrack | null = null;
let sound: HTMLMediaElement | null = null;
let soundTrack: RemoteTrack | null = null;
let again = 0;
const enc = new TextEncoder(), dec = new TextDecoder();

/** The page's picture, for a <video> to show (or null while there is none). */
export const browserVideo = () => video;
/** And its sound. (Played by this file; handed out only for measuring it.) */
export const browserSound = () => soundTrack;

export function setBrowserVolume(v: number) {
  set({ volume: v });
  if (sound) sound.volume = v;
  try { localStorage.setItem(VOLUME_KEY, String(v)); } catch { /* not kept, then */ }
}

/** Opens the Browser in this window: the server starts the page if it is not running, and its picture arrives. */
export function enterBrowser() {
  if (inside) return;
  inside = true;
  try { sessionStorage.setItem(OPEN_KEY, '1'); } catch { /* not put back after a reload, then */ }
  send({ t: 'browser', op: 'open' });
  void connect();
}
/** Closes it here. (The page itself carries on for whoever else has it open, and stops a little after the last has left.) */
export function leaveBrowser() {
  if (!inside) return;
  inside = false;
  try { sessionStorage.removeItem(OPEN_KEY); } catch { /* nothing kept */ }
  window.clearTimeout(again);
  send({ t: 'browser', op: 'close' });
  const r = room;
  room = null;
  dropTracks();
  set({ phase: '', error: '', at: null, page: NO_PAGE });
  void r?.disconnect().catch(() => {});
}
function dropTracks() {
  video = null; soundTrack = null;
  if (sound) { sound.remove(); sound = null; }
  set((s) => ({ rev: s.rev + 1 }));
}
function retry(ms = 3000) {
  window.clearTimeout(again);
  if (inside) again = window.setTimeout(() => { if (inside && !room) void connect(); }, ms);
}

/** Asks the page where it is (its address, who has the mouse), until it has said: the first ask can go out before
 *  the way to the page is quite open, and is then lost. */
let told = false;
function askWhere(r: Room, tries = 8) {
  told = false;
  const ask = (left: number) => {
    if (told || room !== r || left <= 0) return;
    toBrowser({ k: 'hello' });
    window.setTimeout(() => ask(left - 1), 700);
  };
  ask(tries);
}

async function connect() {
  if (room || !inside) return;
  set((s) => ({ phase: s.phase === 'error' ? 'error' : 'connecting' }));
  let r: Room;
  try {
    const engine = await loadLivekit();
    const { token, host } = await api<{ token: string; host: string }>('/browser/token', {});
    if (!inside || room) return;
    hostId = host;
    const outId = useStore.getState().prefs.outId;
    r = new engine.Room({ adaptiveStream: { pixelDensity: 'screen' }, audioOutput: outId ? { deviceId: outId } : undefined });
    const { RoomEvent, Track } = engine;
    r.on(RoomEvent.TrackSubscribed, (track, _pub, from) => {
      if (room !== r || from.identity !== hostId) return;
      if (track.kind === Track.Kind.Video) { video = track; set((s) => ({ rev: s.rev + 1, phase: 'live', error: '' })); askWhere(r); }
      else {
        sound?.remove();
        soundTrack = track;
        sound = track.attach();
        sound.volume = useBrowser.getState().volume;
      }
    });
    r.on(RoomEvent.TrackUnsubscribed, (track) => {
      if (room !== r) return;
      if (track === video) { video = null; set((s) => ({ rev: s.rev + 1, phase: 'waiting' })); }
      else track.detach().forEach((el) => { el.remove(); if (el === sound) sound = null; });
    });
    r.on(RoomEvent.DataReceived, (payload, from) => {
      if (room !== r || from?.identity !== hostId) return;
      let m: any;
      try { m = JSON.parse(dec.decode(payload)); } catch { return; }
      if (m?.k === 'at') set({ at: { x: Number(m.x) || 0, y: Number(m.y) || 0, by: String(m.by ?? ''), name: String(m.name ?? ''), when: Date.now() } });
      else if (m?.k === 'cursor') set((s) => ({ page: { ...s.page, cursor: String(m.cursor || 'default') } }));
      else if (m?.k === 'state') { told = true; set({ page: { url: String(m.url ?? ''), title: String(m.title ?? ''), loading: !!m.loading, back: !!m.back, fwd: !!m.fwd, driver: String(m.driverId ?? ''), driverName: String(m.driver ?? ''), cursor: String(m.cursor || 'default') } }); }
    });
    r.on(RoomEvent.Disconnected, () => {
      if (room !== r) return;
      room = null;
      dropTracks();
      set({ phase: inside ? 'connecting' : '', at: null });
      retry();
    });
    room = r;
    await r.connect(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}`, token);
  } catch (e: any) {
    if (!inside) return;
    room = null;
    set({ phase: 'error', error: e?.message || 'could not connect' });
    return retry(e?.status === 503 ? 8000 : 4000);
  }
  if (room !== r) return void r.disconnect().catch(() => {});      // closed while it was connecting
  set((s) => ({ phase: s.phase === 'live' ? 'live' : 'waiting', error: '' }));
  void r.startAudio().catch(() => {});
}

/** Something done to the page, sent to it. Bare mouse movement goes the quick way (one lost is no loss); the rest must arrive, in order. */
export function toBrowser(m: Record<string, unknown>, lossy = false) {
  const r = room;
  if (!r || r.state !== 'connected') return;
  void r.localParticipant.publishData(enc.encode(JSON.stringify(m)), { reliable: !lossy }).catch(() => {});
}
/** How the page is really getting through, on demand from the console (F12): fcBrowserStats(). What arrived of the
 *  picture (its size, pictures a second, how many were dropped) and of the sound (how loud it is just now). */
(window as any).fcBrowserStats = async () => {
  const out: Record<string, unknown> = {};
  for (const [name, t] of [['picture', video], ['sound', soundTrack]] as const) {
    const report = await t?.receiver?.getStats();
    report?.forEach((s: any) => {
      if (s.type !== 'inbound-rtp') return;
      out[name] = name === 'picture'
        ? { size: `${s.frameWidth}x${s.frameHeight}`, fps: s.framesPerSecond, decoded: s.framesDecoded, dropped: s.framesDropped, lost: s.packetsLost, bytes: s.bytesReceived, decoder: s.decoderImplementation }
        : { level: s.audioLevel, energy: s.totalAudioEnergy, lost: s.packetsLost, bytes: s.bytesReceived };
    });
  }
  return out;
};

/** The admin: switches the Browser off for everybody (it stays off until switched back on), or back on. */
export const powerBrowser = (on: boolean) => send({ t: 'browser', op: 'power', on });
