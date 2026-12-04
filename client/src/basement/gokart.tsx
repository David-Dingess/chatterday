// The go-kart track (scripts/basement/gokart.py draws it; server/basement/gokart.ts times the laps and keeps the
// records; the track's numbers and the kart itself are in ./gokart-logic.ts, the same on both).
//
// Click a kart in the pits to walk over and get in; then W A S D or the arrow keys drive it (throttle, brake and
// reverse, steer), P parks it back in its box. My kart is driven on this page, a fixed step at a time, and its place
// sent on eight times a second; everybody else's karts glide between the places their pages send. While I drive, the
// person I am is hidden (the kart's driver is me) and a click on the room does nothing (or I would walk off and leave
// it). The HUD: my speed, this lap ticking, the last and the best, the laps, a Race button. Skid marks and tyre smoke
// when a kart slides, dust off the grass, a thud off the tyre walls.
//
// Drawn over the picture besides: the karts in their boxes, the race lights on the gantry (red, red, red, green), the
// track record on the timing tower, the five best laps on the leaderboard (a click opens all ten, with dates and wins),
// the race's results, and the night (the floodlights' pools let through the dark).
//
// The snack shack: its clerk is a real character (./npc.tsx) stood in the hatch behind the counter (the shack's front is
// a piece of the picture drawn over them). A click on the shack opens its menu; what you pick is handed over by the
// server and drawn in your hand for everybody (click it to take a bite).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { drawn, eaten, lifted } from './index';
import { Npc, npcLook } from './npc';
import type { FitBody, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import { BITES, fmt, FOODS, frameOf, GRID, ID, lapStep, newKart, newTimer, RACE_LAPS, reach, rescue, SLOTS, speedOf, step, STEP, stuck, topTen } from './gokart-logic';
import type { Keys, Timer, Track } from './gokart-logic';
import { LAYOUT } from './gokart.gen';
import { rowIndex, sheetOf, SPRITE_UP } from '../sprites';
import './gokart.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats;
const KART_SEATS: number[] = T.karts;
const [CW, CH] = T.sheets.kart as number[];
const [OX, OY] = T.sheets.origin as number[];
/** The driver in a kart is their own character (their sheet, as the room draws them), sat in its seat from the waist
 *  up: front, back or side on by the kart's heading. The seat is SEAT_BACK dots behind the kart's middle and SEAT_UP
 *  above the ground (scripts/basement/_gokart_art.py: the seat's middle, seen from above and a little in front); the
 *  person's sheet cell is 48 x (48 + SPRITE_UP), and their waist WAIST dots down it goes there. */
const SEAT_BACK = 4.8, SEAT_UP = 3.3, DEPTH = 0.62, PCELL_H = 48 + SPRITE_UP, WAIST = 52, SIDE_WAIST = 50;
/** Hands on the wheel. The driver is drawn from their own sheet, then a steering wheel in front of their body, then their
 *  arms again over the wheel, so their own hands (and sleeves) grip its rim. Side on, the sit row's third frame (forearm
 *  out in front, as at a desk) with the rim edge-on round the hand; front on, the resting frame (hands at the sides of the
 *  lap) with the rim seen across the chest from hand to hand (the sit row's forearms-out frame front on has a laptop in
 *  it). From behind the body hides the wheel, as it hides the kart's own. Made once for each person and view (dots of the
 *  sheet's cell, facing as the sheet does: side on is west). */
const LIFT = 2, RIM = '#24242c', RIM_LIT = '#5a5a66';
const sheets = new Map<string, HTMLImageElement>(), drivers = new Map<string, HTMLCanvasElement>();
function driverPic(url: string, row: 'sit_front' | 'sit_back' | 'sit_side', waist: number): HTMLCanvasElement | null {
  const key = `${url}|${row}`;
  const have = drivers.get(key);
  if (have) return have;
  let img = sheets.get(url);
  if (!img) { img = new Image(); img.src = url; sheets.set(url, img); }
  if (!img.complete || !img.naturalWidth) return null;
  const k = img.naturalWidth / (48 * 8), W = 48 * k, H = waist * k, top = rowIndex(row) * PCELL_H * k;
  const layer = (frame: number) => {
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d')!; g.imageSmoothingEnabled = false;
    g.drawImage(img!, frame * 48 * k, top, W, H, 0, 0, W, H);
    return c;
  };
  const side = row === 'sit_side', out = layer(0), g = out.getContext('2d')!;
  if (row !== 'sit_back') {
    // the arms to go back over the wheel: side on, what the forearm-out frame has below the shoulders that the resting
    // frame does not (drawn over the resting frame, LIFT dots higher); front on, everything low down beyond the rim's ends (the hands and the cuffs over them)
    const a = (side ? layer(2) : out).getContext('2d')!.getImageData(0, 0, W, H), b = side ? g.getImageData(0, 0, W, H).data : null, arm = new ImageData(W, H);
    for (let i = 0; i < a.data.length; i += 4) {
      const x = (i / 4) % W / k, y = Math.floor(i / 4 / W) / k;
      if (!a.data[i + 3] || y < (side ? 40 : 46)) continue;
      const keep = b ? (a.data[i] !== b[i] || a.data[i + 1] !== b[i + 1] || a.data[i + 2] !== b[i + 2] || !b[i + 3]) : (x < 15 || x >= 34);
      if (keep) for (let j = 0; j < 4; j++) arm.data[i + j] = a.data[i + j];
    }
    const dot = (x: number, y: number, c: string) => { if (y < waist) { g.fillStyle = c; g.fillRect(x * k, y * k, k, k); } };
    if (!side) {
      // the wheel's back, seen past the column: a ring across the chest, its top caught by the light; the column down
      for (let y = 44; y <= 53; y++) for (let x = 12; x <= 36; x++) {
        const e = ((x + 0.5 - 24.5) / 11) ** 2 + ((y + 0.5 - 49) / 3.6) ** 2;
        if (e <= 1 && e >= 0.5) dot(x, y, y < 48 ? RIM_LIT : RIM);
      }
      for (let y = 49; y <= 53; y++) { dot(24, y, RIM); dot(25, y, RIM_LIT); }
    } else {
      // side on: the rim edge-on in front of the chest, its top leant back toward the driver; the column down to the nose
      for (let y = 40; y <= 48; y++) { const x = y < 44 ? 13 : 12; dot(x, y, y < 43 ? RIM_LIT : RIM); dot(x + 1, y, RIM); }
      dot(11, 48, RIM); dot(10, 49, RIM);
    }
    const ac = document.createElement('canvas'); ac.width = W; ac.height = H; ac.getContext('2d')!.putImageData(arm, 0, 0);
    g.drawImage(ac, 0, side ? -LIFT * k : 0);           // (side on the forearm is raised to the wheel, off the knees)
  }
  drivers.set(key, out);
  return out;
}
function driverView(f: number): { row: 'sit_front' | 'sit_back' | 'sit_side'; flip: boolean } {
  if (f >= 3 && f <= 5) return { row: 'sit_front', flip: false };
  if (f >= 11 && f <= 13) return { row: 'sit_back', flip: false };
  return { row: 'sit_side', flip: f < 3 || f > 13 };              // (the sheet's side-on frames face left: west)
}
const NCOL = (T.sheets.colours as string[]).length;
const COLOURS = T.sheets.colours as string[];
const SEND_MS = 125;                     // (eight a second: the server takes at most 120 messages a person in ten seconds, all told)
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const track = () => useStore.getState().fits[ID] as Track | undefined;

/** How far my clock is ahead of the server's. */
let skew = 0;

// ── me, driving ──
const drive = {
  on: false, k: -1, kart: newKart(0, 0, 0), keys: { up: false, down: false, left: false, right: false } as Keys, touch: { up: false, down: false, left: false, right: false } as Keys,
  acc: 0, last: 0, sent: 0, sentX: 0, sentY: 0, timer: null as Timer | null, lapStart: null as number | null, lastLap: null as number | null, laps: 0,
  hold: false, panel: false, flash: '' as string, flashAt: 0, parkUntil: 0, parkAt: null as null | { x: number; y: number }, asked: 0, race: 0, overlap: new Map<number, number>(),
  /** The kart box (its seat) I have just parked from and am still stood in: not to be asked for again until I step out
   *  of it (the box is the seat that means "get in": parking used to put me straight back in, so Park took two clicks). */
  outOf: -1,
};

if (import.meta.env.DEV) (window as unknown as { gokartDrive: typeof drive }).gokartDrive = drive;      // (for trying it out from the console)

// ── everybody else's karts: the places their pages sent, by their clocks, and how far behind mine those run ──
type Sample = { t: number; x: number; y: number; h: number; v: number; sl: number };
const remote = new Map<string, { k: number; s: Sample[]; off: number; seen: number; jumped?: number }>();
const DELAY = 170;
function remoteAt(uid: string): Sample | null {
  const r = remote.get(uid);
  if (!r || !r.s.length) return null;
  const at = performance.now() - r.off - DELAY;
  const s = r.s;
  if (at <= s[0].t) return s[0];
  for (let i = s.length - 1; i > 0; i--) {
    if (s[i - 1].t <= at) {
      const a = s[i - 1], b = s[i];
      if (at >= b.t) {                                         // (past the last: carried on a little, then held)
        const ex = Math.min(150, at - b.t) / 1000;
        return { ...b, x: b.x + Math.cos(b.h) * b.v * ex, y: b.y + Math.sin(b.h) * b.v * ex };
      }
      const u = (at - a.t) / Math.max(1, b.t - a.t);
      let dh = b.h - a.h;
      dh = ((dh + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
      return { t: at, x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, h: a.h + dh * u, v: a.v + (b.v - a.v) * u, sl: b.sl };
    }
  }
  return s[s.length - 1];
}

/** Things that happen, for the room to show: horn toots, lap flashes, the green light. */
const horns = new Map<string, number>();
let greenAt = 0;
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) skew = Date.now() - d.state.now;
  const me = myId();
  switch (d.op) {
    case 'pos': {
      if (d.by === me) return;
      let r = remote.get(d.by);
      const now = performance.now();
      if (!r || r.k !== d.k) { r = { k: Number(d.k), s: [], off: now - Number(d.at), seen: now }; remote.set(d.by, r); }
      const t = Number(d.at);
      const lastS = r.s[r.s.length - 1];
      if (lastS && t <= lastS.t) return;
      // (put somewhere: in its box, on the grid: there at once, not slid across the track to it)
      if (lastS && Math.hypot(Number(d.x) - lastS.x, Number(d.y) - lastS.y) > reach(t - lastS.t) + 12) { r.s = []; r.jumped = now; }
      r.off = Math.min(r.off + 0.5, now - t);                   // (the quickest a place has come: drifting up slowly, in case clocks move)
      r.seen = now;
      r.s.push({ t, x: Number(d.x), y: Number(d.y), h: Number(d.h), v: Number(d.v), sl: Number(d.sl) || 0 });
      if (r.s.length > 12) r.s.shift();
      return;
    }
    case 'note': if (d.text) toast(String(d.text)); if (d.record) sound('record'); return;
    case 'lap': {
      if (d.doubt) {                                            // (gone round, but harder than a kart can: a race counts it, the records do not)
        drive.lastLap = Number(d.ms); drive.laps++;
        drive.flash = `Lap ${fmt(Number(d.ms))}: not for the records (${d.spoilt})`; drive.flashAt = performance.now();
        sound('lap');
        return;
      }
      if (d.spoilt) { drive.flash = d.ms ? `${fmt(Number(d.ms))}: not counted (${d.spoilt})` : `Lap not counted: ${d.spoilt}`; drive.flashAt = performance.now(); return; }
      drive.lastLap = Number(d.ms); drive.laps++;
      drive.flash = d.record ? `TRACK RECORD ${fmt(Number(d.ms))}` : d.pb ? `Personal best ${fmt(Number(d.ms))}` : `Lap ${fmt(Number(d.ms))}`;
      drive.flashAt = performance.now();
      sound(d.pb ? 'best' : 'lap');
      return;
    }
    case 'grid': {                                              // a race called: to my box on the grid
      const slot = (d.slots as Record<string, number> | undefined)?.[me];
      if (drive.on && slot != null && GRID[slot]) toGrid(slot, Number(d.id));
      return;
    }
    case 'green': greenAt = performance.now(); if (isEntrant()) sound('green'); return;
    case 'horn': horns.set(String(d.by), performance.now()); sound('horn'); return;
    case 'refused': {                                           // somebody else has that kart: step out of its box
      const n = KART_SEATS[Number(d.k)];
      if (n != null) send({ t: 'place', place: 'here', x: SEATS[n].ax, y: SEATS[n].ay });
      return;
    }
  }
});
/** Park: the kart back in its box, me out of it (and not straight back in: see drive.outOf). */
function parkNow() {
  if (drive.k >= 0 && KART_SEATS[drive.k] != null) drive.outOf = KART_SEATS[drive.k];
  send({ t: 'fit', id: ID, op: 'park' });
}
function isEntrant() {
  const r = track()?.race, me = myId();
  return !!r && r.entrants.some((e) => e.uid === me && !e.dnf);
}
function toGrid(slot: number, id: number) {
  const g = GRID[slot];
  drive.kart = newKart(g[0], g[1], g[2]);
  drive.timer = newTimer(g[0], g[1], Date.now());
  drive.lapStart = null;
  drive.race = id;
  drive.sent = 0;
  drive.hold = true;
}

// ── sounds ──
/** Everything here 30% quieter than first made (2026-11-23), and then cut to 40% of that ("still 60% too loud",
 *  2026-11-24): 0.7 x 0.4. */
const LOUD = 0.28;
let engine: { o: OscillatorNode[]; g: GainNode; f: BiquadFilterNode; n: AudioBufferSourceNode; ng: GainNode } | null = null;
let actx: AudioContext | null = null;
function audio() { try { actx ??= new AudioContext(); if (actx.state === 'suspended') void actx.resume(); return actx; } catch { return null; } }
function engineOn(on: boolean) {
  const a = audio();
  if (!a) return;
  if (on && !engine) {
    const s = useStore.getState(), vol = s.voice?.deafened ? 0 : 1;
    const g = a.createGain(), f = a.createBiquadFilter(), o = [a.createOscillator(), a.createOscillator()];
    f.type = 'lowpass'; f.frequency.value = 900; g.gain.value = 0;
    o[0].type = 'sawtooth'; o[1].type = 'square';
    o.forEach((x) => { x.connect(f); x.start(); });
    // the tyres' squeal: a band of noise, faded up while sliding
    const buf = a.createBuffer(1, a.sampleRate, a.sampleRate), ch = buf.getChannelData(0);
    for (let i = 0; i < ch.length; i++) ch[i] = Math.random() * 2 - 1;
    const n = a.createBufferSource(), nf = a.createBiquadFilter(), ng = a.createGain();
    n.buffer = buf; n.loop = true; nf.type = 'bandpass'; nf.frequency.value = 2400; nf.Q.value = 3; ng.gain.value = 0;
    n.connect(nf).connect(ng).connect(a.destination); n.start();
    f.connect(g).connect(a.destination);
    g.gain.setTargetAtTime(0.035 * LOUD * vol, a.currentTime, 0.3);
    engine = { o, g, f, n, ng };
  } else if (!on && engine) {
    const e = engine;
    engine = null;
    e.g.gain.setTargetAtTime(0, a.currentTime, 0.12); e.ng.gain.setTargetAtTime(0, a.currentTime, 0.05);
    window.setTimeout(() => { e.o.forEach((x) => { try { x.stop(); } catch { /* */ } }); try { e.n.stop(); } catch { /* */ } }, 500);
  }
}
function engineAt(v: number, throttle: boolean, slide: number) {
  if (!engine || !actx) return;
  const f = 48 + Math.abs(v) * 1.5 + (throttle ? 10 : 0);
  engine.o[0].frequency.setTargetAtTime(f, actx.currentTime, 0.05);
  engine.o[1].frequency.setTargetAtTime(f * 2.01, actx.currentTime, 0.05);
  engine.ng.gain.setTargetAtTime(slide > 0.25 && Math.abs(v) > 15 ? 0.04 * LOUD * Math.min(1, slide) : 0, actx.currentTime, 0.04);
}
function sound(what: 'lap' | 'best' | 'record' | 'green' | 'red' | 'horn' | 'thud' | 'bite') {
  const k = kit(ID, true);
  if (!k) return;
  const t = k.now;
  if (what === 'lap') k.tone(t, 880, 880, 0.12, 0.08 * LOUD, 'square');
  else if (what === 'best') { k.tone(t, 660, 660, 0.1, 0.08 * LOUD, 'square'); k.tone(t + 0.12, 990, 990, 0.18, 0.08 * LOUD, 'square'); }
  else if (what === 'record') { [523, 659, 784, 1047].forEach((f, i) => k.tone(t + i * 0.11, f, f, 0.14, 0.07 * LOUD, 'square')); }
  else if (what === 'red') k.tone(t, 440, 440, 0.25, 0.08 * LOUD, 'square');
  else if (what === 'green') k.tone(t, 880, 880, 0.6, 0.1 * LOUD, 'square');
  else if (what === 'horn') { k.tone(t, 520, 510, 0.2, 0.06 * LOUD, 'square'); k.tone(t, 650, 640, 0.2, 0.04 * LOUD, 'square'); }
  else if (what === 'thud') k.burst(t, 0.12, 'lowpass', 300, 0.5 * LOUD);
  else if (what === 'bite') { k.burst(t, 0.05, 'bandpass', 1800, 0.25 * LOUD); k.burst(t + 0.08, 0.04, 'bandpass', 1500, 0.18 * LOUD); }
}

// ── how the room moves and draws people here ──
/** Whoever drives a kart is where the kart is; and just after parking, in its box, for a moment. */
export function steer(uid: string) {
  if (uid === myId()) {
    if (drive.on) return { x: drive.kart.x, y: drive.kart.y };
    if (drive.parkAt && performance.now() < drive.parkUntil) return drive.parkAt;
    return null;
  }
  const st = track();
  if (!st || !st.karts.includes(uid)) return null;
  // (no word yet of where they have driven it: in its box, or where the track last had it; in at once, not walked to)
  const p = remoteAt(uid), k = st.karts.indexOf(uid), w = st.where?.[k] ?? SLOTS[k];
  return p ? { x: p.x, y: p.y } : w ? { x: w[0], y: w[1] } : null;
}
/** Whoever drives is hidden: the kart (with them sat in it, drawn by the page from their own sheet) is what is drawn. So is anybody stood in a kart's
 *  box, on their way in. */
export function body(uid: string, key: string, x: number, y: number): FitBody | null {
  if ((uid === myId() && drive.on) || track()?.karts.includes(uid)) return { clip: 49 };
  const m = /^b(\d+)$/.exec(key), n = m ? Number(m[1]) : -1;
  if (KART_SEATS.includes(n) && Math.abs(x - SEATS[n].x) < 1 && Math.abs(y - SEATS[n].y) < 1) return { clip: 49 };
  return null;
}

const SAYS: Record<number, string> = {};
KART_SEATS.forEach((n, k) => { SAYS[n] = `Get in kart ${k + 1} and drive (W A S D or the arrow keys)`; });
(T.grand as number[]).forEach((n) => { SAYS[n] = 'Sit in the grandstand'; });
(T.picnic as number[]).forEach((n) => { SAYS[n] = 'Sit at the picnic table'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the bus stop'; });
export const says = (seat: number) => SAYS[seat];

// ── the snack shack ──
/** Whoever serves at the snack shack: a real character (as people are drawn), in the shack's red polo and visor. */
const CLERK = npcLook(4177, { height: 'medium', top: { kind: 'polo', color: '#d8282e', pattern: 'plain' }, hat: { kind: 'visor', color: '#d8282e' } }, '#d8282e');
const SHACK = T.clerk as { x: number; y: number; z: number; hatch: number[]; serve: number[] };
const [FW, FH] = (T.food?.cell ?? [11, 10]) as number[];
const MENU = ['A hot dog', 'Fries', 'Nachos'];
/** Each of the shack's FOODS as the room's held things (client/src/components/Clubhouse.tsx; their pictures on clubhouse-drinks.png). */
const FOOD_KIND = ['hotdog', 'fries', 'nachos'];

// ── the page ──
const DUSK_OVER = 3;
const KEYS: Record<string, keyof Keys> = { w: 'up', arrowup: 'up', s: 'down', arrowdown: 'down', a: 'left', arrowleft: 'left', d: 'right', arrowright: 'right' };

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Track | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const mine = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState(false);
  const [menu, setMenu] = useState(false);
  const kartEls = useRef<(HTMLElement | null)[]>([]);
  const tagEls = useRef<(HTMLElement | null)[]>([]);
  const skids = useRef<HTMLCanvasElement>(null);
  const smoke = useRef<HTMLCanvasElement>(null);
  const hud = useRef<HTMLDivElement>(null);
  const myK = st && me ? st.karts.indexOf(me.id) : -1;
  const driving = myK >= 0;

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  const dusk = Math.min(0.84, (1 - light) * 0.84), night = 1 - light;
  /** After dark the race lights, the tower's figures and the board's names are lit things: drawn over the dark. */
  const lit = dusk > 0.05;
  useEffect(() => {
    const c = [42, 74, 44].map((v, i) => Math.round(v + ([8, 14, 34][i] - v) * dusk));
    document.documentElement.style.setProperty('--gokart-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--gokart-bg'); };
  }, [dusk]);

  // getting in: a kart clicked (its box is my seat), I ask for it at once, without walking there (nobody walks in the
  // paddock: a person is far bigger than a kart); the server says it is mine (or somebody else's)
  const seatKey = mine?.place === 'here' ? mine.at?.seat ?? '' : '';
  const seatN = Number(/^b(\d+)$/.exec(seatKey)?.[1] ?? -1);
  const boxK = KART_SEATS.indexOf(seatN);
  useEffect(() => {
    if (mini || !me || !st) return;
    const id = window.setInterval(() => {
      const s = track();
      if (!s || boxK < 0 || s.karts[boxK] === me.id) return;
      if (seatN === drive.outOf) return;                           // (just parked from it: on my way out, not back in)
      const q = SEATS[seatN];
      if (performance.now() - drive.asked < 1500) return;
      drive.asked = performance.now();
      if (s.karts[boxK]) { toast(`${nameOf(s.karts[boxK]!)} has that kart.`); send({ t: 'place', place: 'here', x: q.ax, y: q.ay }); return; }
      send({ t: 'fit', id: ID, op: 'enter', k: boxK });
    }, 150);
    return () => window.clearInterval(id);
  }, [mini, me, boxK, seatN, !!st]);
  useEffect(() => { if (seatN !== drive.outOf) drive.outOf = -1; }, [seatN]);

  // in a kart (the server says): drive it; out of it: stop
  useEffect(() => {
    if (mini || !st) return;                                   // (no word from the track yet, as just after a restart: wait for it)
    if (driving && !drive.on) {
      const s = track()!, w = s.where?.[myK];
      const [x, y, h] = w ?? SLOTS[myK];
      drive.on = true; drive.k = myK; drive.kart = newKart(x, y, h); drive.timer = newTimer(x, y, Date.now());
      drive.lapStart = null; drive.lastLap = null; drive.laps = 0; drive.hold = false; drive.sent = 0; drive.acc = 0; drive.last = performance.now();
      engineOn(true);
      const r = s.race;
      if (r && r.phase !== 'done' && r.phase !== 'go') { const e = r.entrants.find((q) => q.uid === me?.id); if (e) toGrid(e.slot, r.id); }
    } else if (!driving && drive.on) {
      drive.on = false; engineOn(false);
      drive.parkAt = SLOTS[drive.k] ? { x: SLOTS[drive.k][0], y: SLOTS[drive.k][1] } : null; drive.parkUntil = performance.now() + 250;
      const n = KART_SEATS[drive.k];
      drive.outOf = n ?? -1;
      window.setTimeout(() => { if (n != null) send({ t: 'place', place: 'here', x: SEATS[n].ax, y: SEATS[n].ay }); }, 260);
    }
  }, [driving, myK, mini, !!st]);
  useEffect(() => () => { if (drive.on) { drive.on = false; engineOn(false); } }, []);
  // walked off (somewhere else in the room, up the stairs, on the bus): the kart goes back in its box. Only when it
  // holds for a moment: straight after a restart my presence comes back in pieces (the floor first, the seat after),
  // and parking on the first piece threw everybody out of their karts.
  useEffect(() => {
    const away = () => {
      const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined, k = track()?.karts.indexOf(s.me?.id ?? '') ?? -1;
      if (!p || k < 0) return false;
      const seat = Number(/^b(\d+)$/.exec(p.place === 'here' ? p.at?.seat ?? '' : '')?.[1] ?? -1);
      return p.floor !== ID || (!!p.at && seat !== KART_SEATS[k]);
    };
    if (!driving || mini || !away()) return;
    const t = window.setTimeout(() => { if (away()) send({ t: 'fit', id: ID, op: 'park' }); }, 1500);
    return () => window.clearTimeout(t);
  }, [driving, mini, mine?.floor, seatN, myK]);

  // the keys, while I drive
  useEffect(() => {
    if (!driving || mini) return;
    const typing = (e: KeyboardEvent) => !!(e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]');
    const down = (e: KeyboardEvent) => {
      if (typing(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      const k = KEYS[e.key.toLowerCase()];
      if (k) { drive.keys[k] = true; e.preventDefault(); e.stopPropagation(); return; }
      const key = e.key.toLowerCase();
      if (key === 'escape' && drive.panel) return;              // (Esc shuts the lap records first: see there)
      if (key === 'p' || key === 'escape') { e.preventDefault(); parkNow(); }
      else if (key === 'r' && !e.repeat) { e.preventDefault(); send({ t: 'fit', id: ID, op: 'race' }); }
      else if (key === 'h' && !e.repeat) { e.preventDefault(); send({ t: 'fit', id: ID, op: 'horn' }); }
      else if (key === ' ') e.preventDefault();
    };
    const up = (e: KeyboardEvent) => { const k = KEYS[e.key.toLowerCase()]; if (k) { drive.keys[k] = false; e.preventDefault(); } };
    const blur = () => { drive.keys = { up: false, down: false, left: false, right: false }; };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true); window.addEventListener('blur', blur);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); window.removeEventListener('blur', blur); blur(); };
  }, [driving, mini]);

  // the lap records' panel: shut by Esc, or by a click anywhere but on it (or on the board, which opens and shuts it)
  useEffect(() => {
    drive.panel = panel;
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(false); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.gokart-panel, .gokart-boardhot')) setPanel(false); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); drive.panel = false; };
  }, [panel]);

  // the snack shack's menu: shut by Esc, or by a click anywhere but on it
  useEffect(() => {
    if (!menu) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setMenu(false); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.gokart-menu, .gokart-shackhot')) setMenu(false); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [menu]);
  // What the shack hands over is held as anything else is (the room draws it in the hand and lifts it to the mouth): bought,
  // it is what I hold; eaten up, it is put down. The room shows it eaten down as the bites are counted here.
  const myFood = me && st ? st.food?.[me.id] ?? null : undefined;
  const holding = mine?.drink?.kind ?? '';
  const hadFood = useRef<number | null | undefined>(undefined);
  useEffect(() => {
    if (mini || myFood === undefined) return;
    const was = hadFood.current, at = myFood?.at ?? null;
    hadFood.current = at;
    if (was === undefined) return;
    if (myFood && at !== was && FOOD_KIND[myFood.k] && holding !== FOOD_KIND[myFood.k]) send({ t: 'drink', kind: FOOD_KIND[myFood.k] });
    else if (!myFood && was !== null && FOOD_KIND.includes(holding)) send({ t: 'drink', kind: '' });
  }, [mini, myFood?.at, !!myFood, holding]);
  useEffect(() => {
    const food = st?.food ?? {};
    for (const uid of [...eaten.keys()]) if (!food[uid]) eaten.delete(uid);
    for (const [uid, f] of Object.entries(food)) eaten.set(uid, Math.min(2, f.b));
  });
  useEffect(() => () => eaten.clear(), []);
  const order = (k: number) => {
    setMenu(false);
    if (driving) { toast('Park the kart first (P).'); return; }
    send({ t: 'place', place: 'here', x: SHACK.serve[0], y: SHACK.serve[1] });     // (up to the hatch)
    send({ t: 'fit', id: ID, op: 'food', k });
  };

  // the countdown: a beep as each red comes on (for everybody in the race, and anybody watching close by)
  const reds = st?.race?.phase === 'lights' ? st.race.reds : 0, raceId = st?.race?.id ?? 0;
  const lastRed = useRef({ id: 0, reds: 0 });
  useEffect(() => {
    if (mini) return;
    const l = lastRed.current;
    if (reds > 0 && (raceId !== l.id || reds > l.reds)) sound('red');
    lastRed.current = { id: raceId, reds };
  }, [reds, raceId, mini]);

  // every frame: my kart stepped on, everybody's karts and tags placed, skids and smoke, the HUD
  useEffect(() => {
    let raf = 0, lastT = 0;
    type Puff = { x: number; y: number; vx: number; vy: number; life: number; age: number; c: string; r: number };
    const puffs: Puff[] = [];
    const lastWheel = new Map<number, { x: number; y: number }[]>();
    let fadeAt = 0;
    const loop = (tm: number) => {
      raf = requestAnimationFrame(loop);
      if (mini && tm - lastT < 90) return;
      const dt = Math.min(0.1, (tm - (lastT || tm)) / 1000);
      lastT = tm;
      const s = track();
      if (!s) return;
      const meId = myId();
      // my kart, a fixed step at a time
      if (drive.on) {
        const k = drive.kart;
        drive.acc = Math.min(0.25, drive.acc + dt);
        const keys: Keys = { up: drive.keys.up || drive.touch.up, down: drive.keys.down || drive.touch.down, left: drive.keys.left || drive.touch.left, right: drive.keys.right || drive.touch.right };
        const r = s.race, held = drive.hold && !!r && (r.phase === 'grid') && r.id === drive.race;
        if (drive.hold && (!r || r.phase !== 'grid')) drive.hold = false;
        while (drive.acc >= STEP) {
          drive.acc -= STEP;
          const hitBefore = k.hit;
          if (held) { k.vx = k.vy = 0; } else step(k, keys);
          if (k.hit > 0.35 && hitBefore < 0.2) sound('thud');
          // bumping the others: a light shove apart (never held together: if two stay tangled, they pass through)
          for (const [uid, rr] of remote) {
            if (!s.karts.includes(uid) || held || (s.race && (s.race.phase === 'grid' || s.race.phase === 'lights')) || (rr.jumped && tm - rr.jumped < 600)) continue;
            const p = remoteAt(uid);
            if (!p) continue;
            const dx = k.x - p.x, dy = k.y - p.y, dd = Math.hypot(dx, dy);
            const since = drive.overlap.get(rr.k) ?? 0;
            if (dd < 20 && dd > 0.01) {
              if (!since) drive.overlap.set(rr.k, tm);
              if (since && tm - since > 1200) continue;
              const nx = dx / dd, ny = dy / dd, push = (20 - dd) * 0.25;
              k.x += nx * push; k.y += ny * push;
              const into = (k.vx - Math.cos(p.h) * p.v) * nx + (k.vy - Math.sin(p.h) * p.v) * ny;
              if (into < 0) { k.vx -= into * 0.6 * nx; k.vy -= into * 0.6 * ny; }
            } else if (dd >= 23) drive.overlap.delete(rr.k);
          }
          if (stuck(k)) rescue(k);
        }
        const now = Date.now();
        const lr = drive.timer ? lapStep(drive.timer, k.x, k.y, now) : {};
        if (lr.crossed != null) drive.lapStart = lr.crossed;
        const v = speedOf(k), moving = Math.abs(v) > 0.5 || keys.up || keys.down;
        if (now - drive.sent > (moving ? SEND_MS : 1000)) {
          drive.sent = now;
          send({ t: 'fit', id: ID, op: 'pos', x: Math.round(k.x * 10) / 10, y: Math.round(k.y * 10) / 10, h: Math.round(k.h * 1000) / 1000, v: Math.round(v * 10) / 10, at: now, sl: k.slide > 0.3 ? 1 : 0 });
        }
        engineAt(v, keys.up, k.slide);
      }
      // every kart: in its box, driven by me, or by somebody else
      const skid = skids.current?.getContext('2d') ?? null;
      for (let n = 0; n < NCOL; n++) {
        const el = kartEls.current[n], tag = tagEls.current[n];
        if (!el) continue;
        const by = s.karts[n];
        let x = SLOTS[n][0], y = SLOTS[n][1], h = 0, sl = 0, v = 0, empty = true;
        if (by && by === meId && drive.on) { x = drive.kart.x; y = drive.kart.y; h = drive.kart.h; sl = drive.kart.slide; v = speedOf(drive.kart); empty = false; }
        else if (by && by !== meId) {
          const p = remoteAt(by);
          if (p) { x = p.x; y = p.y; h = p.h; sl = p.sl; v = p.v; }
          empty = false;
        }
        const f = empty ? n : frameOf(h), row = empty ? NCOL : n;
        el.style.transform = `translate(${(x - OX).toFixed(1)}px, ${(y - OY).toFixed(1)}px)`;
        el.style.backgroundPosition = `${-f * CW}px ${-row * CH}px`;
        el.style.zIndex = String(Math.round(y) + 1);
        const dr = el.firstElementChild as HTMLElement | null, du = by ? useStore.getState().users[by] : undefined;
        if (dr) {
          let url = '';
          if (!empty && du) { try { url = sheetOf(du); } catch { url = ''; } }
          const ov = dr.nextElementSibling as HTMLElement | null;      // (the kart's near half again, over their lap)
          if (ov) ov.style.display = url ? 'block' : 'none';
          if (!url) dr.style.display = 'none';
          else {
            const v = driverView(f), waist = v.row === 'sit_side' ? SIDE_WAIST : WAIST;
            const sx = OX - SEAT_BACK * Math.cos(h), sy = OY - SEAT_BACK * Math.sin(h) * DEPTH - SEAT_UP;
            dr.style.display = 'block';
            dr.style.height = `${waist}px`;
            dr.style.transform = `translate(${(sx - 24).toFixed(1)}px, ${(sy - waist).toFixed(1)}px)${v.flip ? ' scaleX(-1)' : ''}`;
            const pic = driverPic(url, v.row, waist), cv = dr as HTMLCanvasElement;
            if (pic && cv.dataset.pic !== `${url}|${v.row}`) {
              cv.dataset.pic = `${url}|${v.row}`;
              cv.width = pic.width; cv.height = pic.height;
              cv.getContext('2d')!.drawImage(pic, 0, 0);
            }
            if (ov) { ov.style.backgroundPosition = el.style.backgroundPosition; ov.style.clipPath = `inset(${Math.round(sy + 1)}px 0 0 0)`; }
          }
        }
        if (tag) {
          tag.style.transform = `translate(${x.toFixed(1)}px, ${(y - 36).toFixed(1)}px) translateX(-50%)`;
          tag.style.opacity = by && by !== meId ? '1' : '0';
          tag.textContent = by ? (horns.get(by) && tm - horns.get(by)! < 900 ? 'BEEP!' : nameOf(by)) : '';
          tag.style.zIndex = String(Math.round(y) + 2);
        }
        // the rear wheels' marks while it slides, and smoke off them; dust off the grass
        if (!empty && !mini) {
          const c = Math.cos(h), si = Math.sin(h);
          const wheels = [[-11, 9], [-11, -9]].map(([a, b]) => ({ x: x + a * c - b * si, y: y + a * si + b * c }));
          const prev = lastWheel.get(n);
          if (skid && prev && sl > 0.3 && Math.abs(v) > 10) {
            skid.strokeStyle = 'rgba(20,18,24,0.42)'; skid.lineWidth = 2.2;
            wheels.forEach((w, i) => { if (Math.hypot(w.x - prev[i].x, w.y - prev[i].y) < 12) { skid.beginPath(); skid.moveTo(prev[i].x * 2, prev[i].y * 2); skid.lineTo(w.x * 2, w.y * 2); skid.stroke(); } });
          }
          lastWheel.set(n, wheels);
          const grassy = (by === meId ? drive.kart.ground : '') === 'G';
          if ((sl > 0.3 && Math.abs(v) > 12 && Math.random() < 0.7) || (grassy && Math.abs(v) > 8 && Math.random() < 0.5)) {
            const w = wheels[Math.random() < 0.5 ? 0 : 1];
            puffs.push({ x: w.x, y: w.y, vx: (Math.random() - 0.5) * 8 - c * 6, vy: (Math.random() - 0.5) * 4 - 4, life: 0.9 + Math.random() * 0.6, age: 0, c: grassy ? '150,120,80' : '220,220,226', r: 2 + Math.random() * 1.5 });
          }
        } else lastWheel.delete(n);
      }
      // the skid marks fade away over a minute or so
      if (skid && tm - fadeAt > 400) {
        fadeAt = tm;
        skid.globalCompositeOperation = 'destination-out';
        skid.fillStyle = 'rgba(0,0,0,0.012)';
        skid.fillRect(0, 0, skid.canvas.width, skid.canvas.height);
        skid.globalCompositeOperation = 'source-over';
      }
      const sm = smoke.current?.getContext('2d');
      if (sm) {
        sm.clearRect(0, 0, sm.canvas.width, sm.canvas.height);
        for (let i = puffs.length - 1; i >= 0; i--) {
          const p = puffs[i];
          p.age += dt; p.x += p.vx * dt; p.y += p.vy * dt;
          if (p.age > p.life) { puffs.splice(i, 1); continue; }
          const u = p.age / p.life;
          sm.fillStyle = `rgba(${p.c},${(0.5 * (1 - u)).toFixed(3)})`;
          const r = (p.r + u * 4) * 2;
          sm.fillRect(Math.round(p.x * 2 - r / 2), Math.round(p.y * 2 - r / 2 - u * 6), Math.round(r), Math.round(r));
        }
        if (puffs.length > 160) puffs.splice(0, puffs.length - 160);
      }
      // the HUD's numbers, straight into it
      const hd = hud.current;
      if (hd && drive.on) {
        const k = drive.kart, v = speedOf(k);
        const q = (sel: string) => hd.querySelector<HTMLElement>(sel);
        const sp = q('.spd b'); if (sp) sp.textContent = String(Math.round(Math.abs(v) * 0.9));
        const cur = q('.cur b'); if (cur) cur.textContent = drive.lapStart != null ? fmt(Date.now() - drive.lapStart) : '--.--';
        const fl = q('.flash');
        if (fl) { const on = drive.flash && tm - drive.flashAt < 3500; fl.textContent = on ? drive.flash : ''; fl.style.opacity = on ? '1' : '0'; }
      }
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [mini]);

  if (!st) return null;
  const myBest = me ? st.best[me.id]?.ms : undefined;
  const top = topTen(st.best);
  const record = top[0]?.[1];
  const r = st.race;
  const ent = r && me ? r.entrants.find((e) => e.uid === me.id) : undefined;
  const t = Date.now() - skew;
  // the race lights: three reds coming on a second apart, then green (and in practice, a steady green: the track is open)
  const lamps = (T.gantry.lamps as number[][]).map((_, i) => {
    if (r && r.phase === 'grid') return '';
    if (r && r.phase === 'lights') return i < r.reds ? 'red' : '';
    if (r && r.phase === 'go' && performance.now() - greenAt < 4000) return 'green';
    return i === 3 ? 'open' : '';
  });
  const chequer = r && (r.phase === 'done' || (r.phase === 'go' && r.first)) ? true : false;
  const hole = (x: number, y: number, rx: number, ry: number, inner = 0) => `radial-gradient(${rx}px ${ry}px at ${x + DUSK_OVER}px ${y + DUSK_OVER}px, rgba(0,0,0,${inner}) 0%, rgba(0,0,0,${0.35 + inner * 0.5}) 45%, #000 100%)`;
  const holes = layout.lights.map((l) => hole(l.x, l.y, l.rx * 1.15, l.ry * 1.15, 0.25)).join(', ');
  /** The clerk hands something over (to anybody) for a moment after it is bought. */
  const serving = Object.values(st.food ?? {}).some((f) => f.b === 0 && t - f.at < 1400);
  const results = r && r.phase === 'done' ? [...r.entrants].sort((a, b) => (a.fin ?? 1e12) - (b.fin ?? 1e12) || b.laps - a.laps) : null;
  const touch = (k: keyof Keys) => ({
    onPointerDown: (e: ReactPointerEvent) => { e.stopPropagation(); e.preventDefault(); drive.touch[k] = true; (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId); },
    onPointerUp: (e: ReactPointerEvent) => { e.stopPropagation(); drive.touch[k] = false; },
    onPointerCancel: () => { drive.touch[k] = false; },
    onClick: (e: ReactMouseEvent) => e.stopPropagation(),
  });

  return (
    <>
      {/* skid marks on the tarmac, and the smoke and dust off the tyres */}
      <canvas ref={skids} className="gokart-skids" width={layout.w * 2} height={layout.h * 2} style={{ width: layout.w, height: layout.h, zIndex: 1 }} />
      <canvas ref={smoke} className="gokart-smoke" width={layout.w * 2} height={layout.h * 2} style={{ width: layout.w, height: layout.h, zIndex: 2960 }} />
      {/* the karts, and the names over everybody else's */}
      {COLOURS.map((_, n) => <i key={n} ref={(el) => { kartEls.current[n] = el; }} className="gokart-kart" style={{ width: CW, height: CH, backgroundSize: `${CW * 16}px ${CH * (NCOL + 1)}px` }}><canvas className="gokart-driver" /><i className="gokart-kart gokart-near" style={{ width: CW, height: CH, backgroundSize: `${CW * 16}px ${CH * (NCOL + 1)}px` }} /></i>)}
      {COLOURS.map((_, n) => <b key={`t${n}`} ref={(el) => { tagEls.current[n] = el; }} className="gokart-tag" />)}
      {/* the race lights on the gantry */}
      {(T.gantry.lamps as number[][]).map(([x, y], i) => <i key={`l${i}`} className={`gokart-lamp ${lamps[i]}`} style={{ left: x - 1.5, top: y - 2, zIndex: lit ? 2984 : T.gantry.z }} />)}
      {chequer && <i className="gokart-chequer" style={{ left: T.gantry.lamps[3][0] + 6, top: T.gantry.lamps[3][1] - 22, zIndex: lit ? 2984 : T.gantry.z + 1 }} />}
      {/* the track record on the timing tower, the best laps on the leaderboard */}
      <b className={`gokart-led${lit ? ' lit' : ''}`} style={{ ...box(T.tower), zIndex: lit ? 2984 : T.towerZ }}>{record ? fmt(record.ms) : '--.--'}</b>
      <div className={`gokart-board${lit ? ' lit' : ''}`} style={{ ...box(T.board.panel), zIndex: lit ? 2984 : T.board.z }}>
        {top.length ? top.slice(0, 5).map(([id, b], i) => (
          <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{(users[id]?.name ?? b.name ?? '?').slice(0, 10)}<b>{fmt(b.ms)}</b></span>
        )) : <span className="none">No laps yet: get in a kart!</span>}
      </div>
      {/* night: dark, with the floodlights' pools let through, the lamps glowing */}
      <i className="gokart-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && layout.lights.filter((l) => l.rx >= 40).map((l, j) => <i key={`p${j}`} className="gokart-pool" style={{ left: l.x - l.rx, top: l.y - l.ry, width: l.rx * 2, height: l.ry * 2, zIndex: 2981, opacity: Math.min(1, (night - 0.3) * 1.6) }} />)}
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="gokart-glow" style={{ left: x - 26, top: y - 16, width: 52, height: 32, zIndex: 2982, opacity: Math.min(1, (night - 0.3) * 2) }} />)}
      {night > 0.3 && (T.windows as number[][]).map((rr, j) => <i key={`w${j}`} className="gokart-window" style={{ ...box(rr), zIndex: 2983, opacity: Math.min(0.85, (night - 0.3) * 1.6) }} />)}
      {/* the race, as it stands */}
      {r && r.phase !== 'done' && (
        <div className="gokart-race" style={{ zIndex: 3400 }}>
          {r.phase === 'grid' ? 'On to the grid...' : r.phase === 'lights' ? 'Lights...' : `Race: ${RACE_LAPS} laps`}
          {r.entrants.map((e) => <span key={e.uid}>{nameOf(e.uid)}{e.jump ? ' (jumped)' : ''}: {e.fin != null ? fmt(e.fin) : e.dnf ? 'out' : `${e.laps}/${RACE_LAPS}`}</span>)}
        </div>
      )}
      {results && !mini && (
        <div className="gokart-results" style={{ zIndex: 3700 }} onClick={(e) => e.stopPropagation()}>
          <h4>Race result</h4>
          {results.map((e, i) => <span key={e.uid}><em>{e.fin != null ? i + 1 : '-'}</em>{nameOf(e.uid)}<b>{e.fin != null ? fmt(e.fin) : 'did not finish'}</b>{e.pen ? <i> +{e.pen / 1000}s jump</i> : null}</span>)}
        </div>
      )}
      {st.last && t - st.lastAt < 7000 && <b className="gokart-last" style={{ zIndex: 3500 }}>{st.last}</b>}
      {/* clicks: the leaderboard (the marshals' post is only scenery); while I drive, the room itself does nothing */}
      {!mini && driving && <i className="gokart-catch" style={{ inset: 0, zIndex: 2985 }} onClick={(e) => { e.stopPropagation(); toast('You are driving: P parks the kart back in its box.'); }} />}
      {!mini && <i className="gokart-hot gokart-boardhot" title={panel ? 'Shut the lap records' : 'The leaderboard: click for the ten best laps'} style={{ ...box(T.board.box), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => !p); }} />}
      {!mini && driving && <i className="gokart-hot" title="Park in your box and get out" style={{ ...box(SEATS[KART_SEATS[myK]].hit), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); parkNow(); }} />}
      {!mini && driving && <i className="gokart-hot" title="Call a race (R)" style={{ ...box(T.gantry.box), zIndex: 2990 }}
        onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'race' }); }} />}
      {/* the snack shack: its clerk in the hatch (behind the counter: the shack's front is drawn over them), a click on it
          for the menu, and what people bought in their hands */}
      {serving ? <Npc key="serve" who={CLERK} x={SHACK.x} y={SHACK.y} z={SHACK.z} row="reach" first={2} frames={1} ms={1000} />
        : <Npc key="idle" who={CLERK} x={SHACK.x} y={SHACK.y} z={SHACK.z} row="idle" frames={2} ms={1000} />}
      {!mini && <i className="gokart-hot gokart-shackhot" title="The snack shack: click for something to eat" style={{ ...box(SHACK.hatch), zIndex: 2990 }}
        onClick={(e) => { e.stopPropagation(); setMenu((m) => !m); }} />}
      {/* what I bought, in my hand (the room draws it): a click on it is a bite */}
      {!mini && myFood && me && !st.karts.includes(me.id) && holding === FOOD_KIND[myFood.k] && (() => {
        const at = drawn.get(me.id);
        if (!at) return null;
        return (
          <i className="gokart-food mine" style={{ left: at.x - 6, top: at.y - 30, zIndex: Math.round(at.y) + 3 }}
            title={`Your ${FOODS[myFood.k]}: click to take a bite (${Math.max(0, BITES - myFood.b)} left)`}
            onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'bite' }); sound('bite'); lifted.set(me.id, performance.now()); }} />
        );
      })()}
      {menu && !mini && (
        <div className="gokart-menu" style={{ left: SHACK.hatch[0] + SHACK.hatch[2] + 6, top: SHACK.hatch[1], zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>Snack shack</h4>
          {MENU.map((m, k) => <button key={k} type="button" onClick={(e) => { e.stopPropagation(); order(k); }}>
            <i style={{ width: FW, height: FH, backgroundSize: `${FW * 3}px ${FH * FOODS.length}px`, backgroundPosition: `0 ${-k * FH}px` }} />{m}</button>)}
        </div>
      )}
      {/* the HUD: mine only */}
      {!mini && driving && (
        <div ref={hud} className="gokart-hud" style={{ zIndex: 3600 }} onClick={(e) => e.stopPropagation()}>
          <span className="spd"><b>0</b>km/h</span>
          <span className="cur">This lap<b>--.--</b></span>
          <span>Last<b>{fmt(drive.lastLap)}</b></span>
          <span>Best<b>{fmt(myBest)}</b></span>
          <span>Laps<b>{drive.laps}{ent && r?.phase === 'go' ? ` · race ${Math.min(RACE_LAPS, ent.laps + 1)}/${RACE_LAPS}` : ''}</b></span>
          <span className="keys">W A S D / arrows<br />H horn</span>
          <span className="btns">
            <button type="button" disabled={!!r && r.phase !== 'done'} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'race' }); }}>Race (R)</button>
            <button type="button" onClick={(e) => { e.stopPropagation(); parkNow(); }}>Park (P)</button>
          </span>
          <span className="pad">
            <button type="button" {...touch('left')}>&#9664;</button><button type="button" {...touch('up')}>&#9650;</button><button type="button" {...touch('down')}>&#9660;</button><button type="button" {...touch('right')}>&#9654;</button>
          </span>
          <span className="flash" />
        </div>
      )}
      {panel && !mini && (
        <div className="gokart-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(false); }} title="Click (or Esc) to shut">
          <h4>Lap records</h4>
          {top.length ? top.map(([id, b], i) => (
            <span key={id} className={id === me?.id ? 'me' : ''}><em>{i + 1}</em>{users[id]?.name ?? b.name}<b>{fmt(b.ms)}</b><i>{new Date(b.at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}</i></span>
          )) : <span className="none">Nobody has set a lap yet.</span>}
          {Object.keys(st.wins).length > 0 && <>
            <h4>Race wins</h4>
            {Object.entries(st.wins).sort((a, b) => b[1] - a[1]).map(([id, n]) => <span key={id}><em />{users[id]?.name ?? st.best[id]?.name ?? '?'}<b>{n}</b></span>)}
          </>}
          {me && myBest != null && <p>Your best: {fmt(myBest)}</p>}
        </div>
      )}
    </>
  );
}
