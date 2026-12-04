// The Japanese garden (scripts/basement/garden.py draws it; server/basement/garden.ts keeps the sand, the bell and the
// records; the rules both share are in ./garden-logic.ts).
//
// Drawn over the picture: the dry garden's raking (everybody's strokes, each as the rake's four teeth leave it: lit on
// one wall of each groove, shaded on the other) with its rocks laid back over it, the rake on its post or moving
// through the gravel; the koi (a dozen, swimming their loops from the clock); the deer-scarer filling, tipping and
// knocking; the wishing plaques hanging on their rack (scenery); the gate's bell; and the night: dark, with light round
// the lanterns and the paper screens.
//
// Click the rake (on its post at the dry garden's corner) to take it, then drag across the gravel; the bell to ring it.
// The arched bridge lifts whoever crosses it (body()).
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { OutdoorFall, SeasonAir, useSceneArt } from '../season';
import { drawn } from './index';
import type { FitBody, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  ID, KOI, lane, pct, RAKE_HALF, ROCK_NAMES, TEETH, wander,
} from './garden-logic';
import type { Garden, Stroke } from './garden-logic';
import { LAYOUT } from './garden.gen';
import './garden.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats;
const SAND = T.sand as number[];
const POND = T.pond.box as number[];
const LANES = (T.pond.lanes as number[][][]).map(lane);
const BR = T.bridge as { x0: number; x1: number; y: number; rise: number };
const DUSK_OVER = 3;
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const garden = () => useStore.getState().fits[ID] as Garden | undefined;
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? garden()?.rows?.[id]?.name ?? 'Somebody';
const first = (n: string) => n.split(' ')[0];
const hash = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ── the server's clock: how far mine is ahead of it, the least of the last few readings ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;

// ── the sand, kept here (the strokes come in hello() and their own messages, never in the state) ──
const strokes: Stroke[] = [];
let level = false;
/** what has to be drawn again: everything (a stroke gone, the sand smoothed), or only the newest points of strokes */
let redrawAll = true;
const fresh: { id: number; from: number }[] = [];
/** the rake as it goes: the newest point of whoever is raking, and when */
let tip: { x: number; y: number; dx: number; dy: number; at: number } | null = null;
let loadedFrom: unknown = null;
function load(list: Stroke[], lv: boolean) {
  strokes.length = 0;
  for (const s of list) if (s && Array.isArray(s.pts)) strokes.push({ ...s, pts: [...s.pts] });
  level = lv;
  redrawAll = true;
}
function sync() { send({ t: 'fit', id: ID, op: 'rkSync' }); }
let bellAt = 0;
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  const s = d.state as Garden | undefined;
  if (s?.now) heardNow(Number(s.now));
  if (s?.strokes) { loadedFrom = s.strokes; load(s.strokes, !!s.level); }
  else if (s && s.level !== level) { level = !!s.level; redrawAll = true; }
  const there = here();
  switch (d.op) {
    case 'rk': {
      const id = Number(d.id), pts = Array.isArray(d.pts) ? (d.pts as number[]) : [];
      let st = strokes.find((x) => x.id === id);
      if (!st) {
        if (!d.start) { sync(); return; }                                  // (we missed its start: ask for the lot)
        st = { id, by: String(d.by), pts: [] };
        strokes.push(st);
        if (strokes.length > 60) { strokes.shift(); redrawAll = true; }
      }
      const from = st.pts.length;
      st.pts.push(...pts);
      fresh.push({ id, from: Math.max(0, from - 2) });
      const n = st.pts.length;
      if (n >= 4) tip = { x: st.pts[n - 2], y: st.pts[n - 1], dx: st.pts[n - 2] - st.pts[n - 4], dy: st.pts[n - 1] - st.pts[n - 3], at: performance.now() };
      if (there && pts.length) scrape();
      return;
    }
    case 'rkEnd': { const st = strokes.find((x) => x.id === Number(d.id)); if (st) st.ring = (d.ring as Stroke['ring']) ?? null; tip = null; return; }
    case 'rkDrop': { const i = strokes.findIndex((x) => x.id === Number(d.id)); if (i >= 0) { strokes.splice(i, 1); redrawAll = true; } return; }
    case 'rkAll': load((d.strokes as Stroke[]) ?? [], !!d.level); return;
    case 'smooth':
      strokes.length = 0; level = true; redrawAll = true; tip = null;
      if (there) { toast(d.uid === myId() ? 'You smooth the gravel level with the board.' : `${first(String(d.name))} smoothed the gravel level.`); swish(); }
      return;
    case 'ring': if (there) { toast(String(d.text ?? '')); chime(Number(d.round) || 0.8); } return;
      return;
    case 'bell': bellAt = performance.now(); if (there) dong(); return;
    case 'note': if (there) toast(String(d.text ?? '')); return;
  }
});

// ── seats' hover words ──
const SAYS: Record<number, string> = {};
(T.veranda as number[]).forEach((n) => { SAYS[n] = 'Sit on the veranda'; });
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the pond'; });
export const says = (seat: number) => SAYS[seat];

// ── the arched bridge lifts whoever crosses it ──
const arch = (x: number) => (x <= BR.x0 || x >= BR.x1 ? 0 : BR.rise * Math.pow(Math.sin((Math.PI * (x - BR.x0)) / (BR.x1 - BR.x0)), 0.85));
export function body(_uid: string, _key: string, x: number, y: number): FitBody | null {
  if (x > BR.x0 && x < BR.x1 && y > BR.y - 9 && y < BR.y + 9) return { dy: -Math.round(arch(x)) };
  return null;
}

// ── sounds ──
const snd = () => (here() ? kit(ID, true) : null);
function scrape() { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'bandpass', 3200 + Math.random() * 800, 0.035); }
function swish() { const k = snd(); if (!k) return; k.burst(k.now, 0.6, 'bandpass', 1800, 0.06); k.burst(k.now + 0.4, 0.5, 'bandpass', 1400, 0.05); }
function chime(r: number) { const k = snd(); if (!k) return; [0, 0.18, 0.36].forEach((d, i) => k.tone(k.now + d, 1320 * (1 + i * 0.25) * (0.9 + r * 0.1), 1300, 1.2, 0.05, 'sine')); }
function dong() {
  const k = snd(); if (!k) return;
  k.tone(k.now, 392, 388, 3.2, 0.12, 'sine'); k.tone(k.now, 1046, 1030, 1.6, 0.04, 'sine'); k.tone(k.now, 1587, 1570, 0.8, 0.02, 'sine');
  k.burst(k.now, 0.05, 'bandpass', 900, 0.05);
}
function tok() { const k = snd(); if (!k) return; k.tone(k.now, 1100, 700, 0.06, 0.09, 'triangle'); k.tone(k.now, 520, 400, 0.12, 0.05, 'square'); k.burst(k.now, 0.04, 'bandpass', 2600, 0.04); }

// ── canvases drawn crisp at their real size ──
function zoomOf(el: HTMLElement) {
  const own = (el as HTMLElement & { currentCSSZoom?: number }).currentCSSZoom;
  if (typeof own === 'number' && own > 0) return own;
  let z = 1;
  for (let e: HTMLElement | null = el; e; e = e.parentElement) { const v = parseFloat(e.style.zoom); if (v > 0) z *= v; }
  return z;
}
function crisp(cv: HTMLCanvasElement, w: number, h: number) {
  const k = Math.max(1, Math.ceil(zoomOf(cv) * (window.devicePixelRatio || 1) - 0.05));
  const bw = Math.round(w * k), bh = Math.round(h * k);
  if (cv.width !== bw || cv.height !== bh) { cv.width = bw; cv.height = bh; }
  const g = cv.getContext('2d');
  if (g) { g.setTransform(k, 0, 0, k, 0, 0); g.imageSmoothingEnabled = false; }
  return g;
}
/** Where a pointer is, in the room's dots, over an element drawn w x h dots. */
function dotsOf(e: { clientX: number; clientY: number }, el: HTMLElement, w: number, h: number) {
  const r = el.getBoundingClientRect();
  return { x: ((e.clientX - r.left) / (r.width || 1)) * w, y: ((e.clientY - r.top) / (r.height || 1)) * h };
}
const rgbOf = (hex: string) => [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));

// ── the raking, painted dot by dot onto a picture the size of the sand ──
const SW = SAND[2], SH = SAND[3];
const GRAVEL = ['#9a968a', '#b8b4a8', '#d2cec2', '#e2ded2', '#f0ece2'].map(rgbOf);
const SNOWY = ['#9eaabd', '#c4d0de', '#dce4ee', '#eaf0f6', '#f8fbfe'].map(rgbOf);
let sandImg: ImageData | null = null;
let sandPal = GRAVEL;
const sandOff = typeof document !== 'undefined' ? document.createElement('canvas') : null;
function sandAt(x: number, y: number, k: number) {
  // (a little grit in it: a dot a shade darker or lighter here and there)
  const h = (x * 73856093) ^ (y * 19349663);
  const j = (h >>> 3) % 11 === 0 ? -1 : (h >>> 5) % 13 === 0 ? 1 : 0;
  return sandPal[Math.max(0, Math.min(4, k + j))];
}
function put(img: ImageData, x: number, y: number, c: number[], a = 255) {
  if (x < 0 || y < 0 || x >= SW || y >= SH) return;
  const i = (y * SW + x) * 4;
  img.data[i] = c[0]; img.data[i + 1] = c[1]; img.data[i + 2] = c[2]; img.data[i + 3] = a;
}
/** One stretch of a stroke: the band the rake's head sweeps, its four grooves and the ridges between. The light is from
 *  the top left: a groove's wall on that side is in shade, the far wall lit. */
function paintSeg(img: ImageData, ax: number, ay: number, bx: number, by: number) {
  const len = Math.hypot(bx - ax, by - ay);
  if (len < 0.01) return;
  const ux = (bx - ax) / len, uy = (by - ay) / len, nx = -uy, ny = ux;
  const toLight = -(nx + ny) * Math.SQRT1_2;                                 // (how much n points toward the light)
  for (let t = 0; t <= len; t += 0.5) {
    const cx = ax + ux * t, cy = ay + uy * t;
    for (let o = -RAKE_HALF; o <= RAKE_HALF; o += 0.5) {
      const x = Math.round(cx + nx * o), y = Math.round(cy + ny * o);
      let g = 99;
      for (const tt of TEETH) if (Math.abs(o - tt) < Math.abs(g)) g = o - tt;
      let k: number;
      if (Math.abs(o) > RAKE_HALF - 0.6) k = 2;                              // (the gravel pushed up at the band's edge)
      else if (Math.abs(g) < 0.55) k = 1;                                    // the groove's floor
      else if (Math.abs(g) < 1.15) k = Math.sign(g) * toLight > 0 ? 0 : 4;   // its walls
      else k = 3;                                                            // the ridge between
      put(img, x, y, sandAt(x, y, k));
    }
  }
}
function paintStroke(img: ImageData, s: Stroke, from = 0) {
  const p = s.pts;
  for (let i = Math.max(2, from + 2); i + 1 < p.length; i += 2) paintSeg(img, p[i - 2], p[i - 1], p[i], p[i + 1]);
  if (p.length === 2 && from === 0) paintSeg(img, p[0] - 1, p[1], p[0] + 1, p[1]);
}
function paintSand(snow: boolean) {
  const pal = snow ? SNOWY : GRAVEL;
  if (!sandImg || pal !== sandPal) { sandImg = new ImageData(SW, SH); sandPal = pal; redrawAll = true; }
  const img = sandImg;
  if (redrawAll) {
    redrawAll = false;
    fresh.length = 0;
    img.data.fill(0);
    if (level) for (let y = 0; y < SH; y++) for (let x = 0; x < SW; x++) put(img, x, y, sandAt(x, y, 3));
    for (const s of strokes) paintStroke(img, s);
  } else if (fresh.length) {
    // (a stroke's newest points; anything newer than it drawn again over them)
    const first_ = Math.min(...fresh.map((f) => strokes.findIndex((s) => s.id === f.id)).filter((i) => i >= 0));
    for (const f of fresh) { const s = strokes.find((x) => x.id === f.id); if (s) paintStroke(img, s, f.from); }
    if (Number.isFinite(first_)) for (let i = first_ + 1; i < strokes.length; i++) if (!fresh.some((f) => f.id === strokes[i].id)) paintStroke(img, strokes[i]);
    fresh.length = 0;
  } else return false;
  if (sandOff) { sandOff.width = SW; sandOff.height = SH; sandOff.getContext('2d')?.putImageData(img, 0, 0); }
  return true;
}

// ── the koi, painted dot by dot onto a picture the size of the pond ──
const PW = POND[2], PH = POND[3];
type Pat = (u: number, v: number) => string;
function patOf(k: number): Pat {
  const q = KOI[k], r = (n: number) => hash(k * 31 + n);
  const blob = (u: number, v: number, cu: number, cv: number, ru: number) => ((u - cu) / ru) ** 2 + ((v - cv) / (ru * 2.6)) ** 2 < 1;
  const blobs = (n: number, s: number) => Array.from({ length: n }, (_, i) => [0.1 + r(s + i) * 0.6, (r(s + i + 9) - 0.5) * 0.9, 0.08 + r(s + i + 19) * 0.1]);
  const red = blobs(3, 1), black = blobs(4, 40), white = blobs(2, 80);
  const inAny = (u: number, v: number, bs: number[][]) => bs.some(([cu, cv, ru]) => blob(u, v, cu, cv, ru));
  switch (q.kind) {
    case 'kohaku': return (u, v) => (inAny(u, v, red) || blob(u, v, 0.07, 0, 0.08) ? '#d8452c' : '#f6f2ea');
    case 'showa': return (u, v) => (inAny(u, v, white) ? '#f2eee6' : inAny(u, v, red) ? '#d04028' : '#26222a');
    case 'tancho': return (u, v) => (blob(u, v, 0.08, 0, 0.075) ? '#e0402a' : '#f8f4ee');
    case 'chagoi': return (u, v) => ((Math.floor(u * 40) + Math.floor((v + 1) * 4)) % 3 === 0 ? '#6e5230' : '#8c6c40');
    case 'bekko': return (u, v) => (inAny(u, v, black.map(([a, b, c]) => [a, b, c * 0.5])) ? '#2a2628' : '#f4f0ea');
    case 'yamabuki': return (_u, v) => (Math.abs(v) < 0.25 ? '#fbd862' : '#f0bc34');
    case 'asagi': return (u, v) => (Math.abs(v) > 0.6 || u < 0.1 ? '#e0703a' : (Math.floor(u * 30) + Math.floor((v + 1) * 3)) % 2 ? '#7a92ae' : '#5e7896');
    case 'sanke': return (u, v) => (inAny(u, v, black.slice(0, 2).map(([a, b, c]) => [a + 0.1, b, c * 0.5])) ? '#26222a' : inAny(u, v, red) ? '#d8452c' : '#f6f2ea');
    case 'shiro': return (u, v) => (inAny(u, v, white.concat(red)) ? '#f2eee8' : '#2a262c');
    case 'ochiba': return (u, v) => (inAny(u, v, red) ? '#b8683a' : '#9aa6b4');
    case 'shusui': return (u, v) => (Math.abs(v) > 0.55 ? '#d85a3a' : Math.abs(v) < 0.2 && Math.floor(u * 20) % 2 ? '#2e4a7a' : '#5a7ec0');
  }
  return () => '#f0a040';
}
const PATS = KOI.map((_, k) => patOf(k));
const SUNK = rgbOf('#2a5a5e');
const cache = new Map<string, number[]>();
const tone = (hex: string, lit: number, sunk: number) => {
  const key = `${hex}${lit}${sunk}`;
  let c = cache.get(key);
  if (!c) { const b = rgbOf(hex); c = b.map((v, i) => Math.round((lit > 0 ? v + (255 - v) * lit : v * (1 + lit)) * (1 - sunk) + SUNK[i] * sunk)); cache.set(key, c); }
  return c;
};
const heading = new Map<number, [number, number]>();
const koiOff = Object.assign(document.createElement('canvas'), { width: PW, height: PH });
function paintKoi(img: ImageData, k: number, t: number) {
  const q = KOI[k], [px, py] = wander(k, t, LANES), [qx, qy] = wander(k, t - 160, LANES), p = { x: px, y: py }, p0 = { x: qx, y: qy };
  let gx = p.x - p0.x, gy = (p.y - p0.y) / 0.6;
  const sp = Math.hypot(gx, gy);
  if (sp > 0.15) { gx /= sp; gy /= sp; heading.set(k, [gx, gy]); } else [gx, gy] = heading.get(k) ?? [1, 0];
  const nx = -gy, ny = gx, L = q.len, W0 = L * 0.19, pat = PATS[k];
  const wag = t / (sp > 2 ? 110 : 190) + k, sunk = 0.22;
  const ox = p.x - POND[0], oy = p.y - POND[1];
  const at = (s: number, w: number) => {
    const u = s / L, bend = Math.sin(wag - s * 0.33) * 1.5 * u ** 1.6;
    return [ox - gx * s + nx * (w + bend), oy - gy * s * 0.6 + ny * (w + bend) * 0.85];
  };
  const dot = (x: number, y: number, c: number[], a: number) => {
    const X = Math.round(x), Y = Math.round(y);
    if (X < 0 || Y < 0 || X >= PW || Y >= PH) return;
    const i = (Y * PW + X) * 4;
    const ia = img.data[i + 3] / 255, na = a / 255;
    for (let j = 0; j < 3; j++) img.data[i + j] = Math.round(c[j] * na + img.data[i + j] * ia * (1 - na));
    img.data[i + 3] = Math.round(255 * (na + ia * (1 - na)));
  };
  const A = 235;
  // its shadow on the bottom, a little down and right
  for (let s = 0; s < L * 0.85; s += 1) for (let w = -W0 * 0.8; w <= W0 * 0.8; w += 1) { const [x, y] = at(s, w); dot(x + 1.5, y + 2.5, [14, 34, 38], 50); }
  // fins: the tail fanning, the two pectorals
  for (let s = L * 0.8; s < L * 1.08; s += 0.5) {
    const fan = (s - L * 0.8) * 0.9;
    for (let w = -fan; w <= fan; w += 0.5) { const [x, y] = at(s, w); dot(x, y, tone(pat(1, w / (fan || 1)), 0.25, sunk + 0.15), A * 0.6); }
  }
  for (const side of [-1, 1]) for (let j = 0; j < 3; j++) { const [x, y] = at(L * 0.24 + j * 0.6, side * (W0 + 1 + j * 0.5)); dot(x, y, [236, 240, 236], A * 0.45); }
  // the body: widest a quarter of the way back, its back lit, its flanks darker
  for (let s = 0; s < L * 0.82; s += 0.5) {
    const u = s / L, half = W0 * (u < 0.22 ? 0.55 + u * 2 : 1 - (u - 0.22) * 1.05);
    for (let w = -half; w <= half; w += 0.5) {
      const v = w / (half || 1), [x, y] = at(s, w);
      const lit = Math.abs(v) < 0.3 ? 0.18 : v < -0.6 ? 0.08 : v > 0.6 ? -0.22 : 0;
      dot(x, y, tone(pat(u, v), lit + (u < 0.06 ? -0.1 : 0), sunk), A);
    }
  }
}
// ── the deer-scarer: fills for most of its round, tips, spills, swings back and knocks ──
const TUBE_MS = 8000;
const [TFW, TFH, TFN] = (T.tubeSheet as number[] | undefined) ?? [32, 20, 7];
function tubeFrame(t: number) {
  const u = (((t % TUBE_MS) + TUBE_MS) % TUBE_MS) / TUBE_MS;
  if (u < 0.78) return Math.min(4, Math.floor((u / 0.78) * 5));             // filling: 0 to 4
  if (u < 0.86) return u < 0.81 ? 5 : 6;                                     // tipped, spilling
  return 0;                                                                  // back down on the stone: knock
}

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Garden | undefined;
  const me = useStore((s) => s.me);
  const connected = useStore((s) => s.connected);
  const users = useStore((s) => s.users);
  const sfx = useSceneArt((layout as { seasons?: string[] }).seasons);
  const [, tick] = useState(0);
  const [light, setLight] = useState(() => daylight(new Date()));
  const [panel, setPanel] = useState<'' | 'rake'>('');
  const [sure, setSure] = useState(false);
  const [want, setWant] = useState<'' | 'rake' | 'bell'>('');
  const sandCv = useRef<HTMLCanvasElement>(null);
  const koiCv = useRef<HTMLCanvasElement>(null);
  const tubeEl = useRef<HTMLElement>(null);
  const headEl = useRef<HTMLElement>(null);
  const drag = useRef<{ sid: number; buf: number[]; last: number[] | null } | null>(null);
  const sidRef = useRef(Math.floor(Math.random() * 1e6));

  useEffect(() => {
    const t = window.setInterval(() => tick((n) => n + 1), 500);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); };
  }, []);
  // all the strokes, asked for on coming in and after every reconnect (the state told every few seconds has none, so the
  // ones that came with the page's first hello may be long gone from the store by the time somebody gets here)
  useEffect(() => { if (connected) sync(); }, [connected]);
  // the strokes as hello() gave them (on loading, and again after a reconnect)
  useEffect(() => {
    if (!st) return;
    if (st.now && !skews.length) heardNow(st.now);
    if (st.strokes && st.strokes !== loadedFrom) { loadedFrom = st.strokes; load(st.strokes, !!st.level); }
  }, [st]);
  const night = Number.isFinite(light) ? 1 - light : 0;
  const dusk = Math.min(0.82, night * 0.82);
  useEffect(() => {
    const c = [42, 62, 36].map((v, i) => Math.round(v + ([8, 12, 28][i] - v) * dusk));
    document.documentElement.style.setProperty('--garden-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--garden-bg'); };
  }, [dusk]);

  const where = () => { const m = useStore.getState().me; return m ? drawn.get(m.id) : undefined; };
  const walkTo = (x: number, y: number) => { const at = where(); if (!at || Math.hypot(at.x - x, at.y - y) > 10) send({ t: 'place', place: 'here', x, y }); };
  const mine = !!st?.holder && st.holder.uid === me?.id;
  const atStand = (x: number, y: number) => Math.hypot(x - T.rake.stand[0], (y - T.rake.stand[1]) / 0.6) < 80;
  const takeNow = () => {
    const at = where();
    if (!at) return;
    if (!atStand(at.x, at.y)) { setWant('rake'); walkTo(T.rake.stand[0], T.rake.stand[1]); return; }
    send({ t: 'fit', id: ID, op: 'take', x: Math.round(at.x), y: Math.round(at.y) });
  };
  const atBell = (x: number, y: number) => Math.hypot(x - T.bell.foot[0], (y - T.bell.foot[1]) / 0.6) < 52;
  const bellNow = () => {
    const at = where();
    if (!at) return;
    if (!atBell(at.x, at.y)) { setWant('bell'); walkTo(T.bell.foot[0], T.bell.foot[1]); return; }
    send({ t: 'fit', id: ID, op: 'bell', x: Math.round(at.x), y: Math.round(at.y) });
  };
  // asked to take the rake (or ring the bell) from afar: walk there, and do it on arriving
  useEffect(() => {
    if (!want) return;
    const id = window.setInterval(() => {
      const at = where();
      if (!at) return;
      if (want === 'rake' && atStand(at.x, at.y)) { setWant(''); send({ t: 'fit', id: ID, op: 'take', x: Math.round(at.x), y: Math.round(at.y) }); }
      if (want === 'bell' && atBell(at.x, at.y)) { setWant(''); send({ t: 'fit', id: ID, op: 'bell', x: Math.round(at.x), y: Math.round(at.y) }); }
    }, 250);
    const give = window.setTimeout(() => setWant(''), 12_000);
    return () => { window.clearInterval(id); window.clearTimeout(give); };
  });
  // with the rake in hand, its panel is open; put back, shut
  const wasMine = useRef(false);
  useEffect(() => { if (mine && !wasMine.current) setPanel('rake'); if (!mine && wasMine.current && panel === 'rake') setSure(false); wasMine.current = mine; }, [mine, panel]);

  // the points of a drag, sent no more than eight times a second
  useEffect(() => {
    const id = window.setInterval(() => {
      const d = drag.current;
      if (!d || d.buf.length < 2) return;
      send({ t: 'fit', id: ID, op: 'rk', sid: d.sid, pts: d.buf.splice(0, 80) });
    }, 125);
    return () => window.clearInterval(id);
  }, []);
  const sandPt = (e: ReactPointerEvent) => { const p = dotsOf(e, e.currentTarget as HTMLElement, SW, SH); return [Math.round(p.x * 2) / 2, Math.round(p.y * 2) / 2]; };
  const down = (e: ReactPointerEvent) => {
    e.stopPropagation();
    if (e.button !== 0) return;
    if (!mine) return;
    (e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId);
    const p = sandPt(e);
    drag.current = { sid: ++sidRef.current, buf: [...p], last: p };
    moveHead(p[0], p[1], 1, 0);
  };
  const move = (e: ReactPointerEvent) => {
    const d = drag.current;
    if (!d) return;
    const p = sandPt(e);
    if (d.last && Math.hypot(p[0] - d.last[0], p[1] - d.last[1]) < 2) return;
    moveHead(p[0], p[1], p[0] - (d.last?.[0] ?? p[0]), p[1] - (d.last?.[1] ?? p[1]));
    d.last = p;
    d.buf.push(...p);
  };
  const up = (e: ReactPointerEvent) => {
    const d = drag.current;
    if (!d) return;
    e.stopPropagation();
    drag.current = null;
    if (d.buf.length >= 2) send({ t: 'fit', id: ID, op: 'rk', sid: d.sid, pts: d.buf.splice(0, 80) });
    send({ t: 'fit', id: ID, op: 'rkEnd' });
  };
  function moveHead(x: number, y: number, dx: number, dy: number) {
    const el = headEl.current;
    if (!el) return;
    el.style.display = '';
    el.style.left = `${SAND[0] + x - 7}px`; el.style.top = `${SAND[1] + y - 1}px`;
    el.style.transform = `rotate(${Math.atan2(dy, dx) * (180 / Math.PI) - 90}deg)`;
  }

  // everything that moves: one loop
  useEffect(() => {
    let raf = 0, last = 0, lastTube = -1;
    const draw = (tm: number) => {
      raf = requestAnimationFrame(draw);
      if (tm - last < 33) return;
      last = tm;
      const t = now(), g = garden();
      // the sand
      const sc = sandCv.current;
      if (sc) {
        const changed = paintSand(sfx === '-snow');
        if (changed || sc.dataset.k !== String(sc.width)) {
          const c = crisp(sc, SW, SH);
          if (c && sandOff) { c.clearRect(0, 0, SW, SH); c.drawImage(sandOff, 0, 0, SW, SH); sc.dataset.k = String(sc.width); }
        }
      }
      // the rake's head where the stroke is going
      const he = headEl.current;
      if (he && !drag.current) {
        if (tip && g?.holder && performance.now() - tip.at < 1500) moveHead(tip.x, tip.y, tip.dx, tip.dy);
        else he.style.display = 'none';
      }
      // the koi
      const kc = koiCv.current;
      if (kc) {
        const c = crisp(kc, PW, PH);
        if (c) {
          const img = c.createImageData(PW, PH);
          KOI.forEach((_, k) => paintKoi(img, k, t));
          koiOff.getContext('2d')?.putImageData(img, 0, 0);
          c.clearRect(0, 0, PW, PH);
          c.drawImage(koiOff, 0, 0, PW, PH);
        }
      }
      // the deer-scarer
      const te = tubeEl.current;
      if (te) {
        const f = tubeFrame(t);
        te.style.backgroundPosition = `${-f * TFW}px 0`;
        if (lastTube > 0 && f === 0 && !mini) tok();
        lastTube = f;
      }
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [mini, sfx]);

  // Esc shuts a panel; a click elsewhere too
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); setSure(false); } };
    const down_ = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.garden-panel, .garden-panelhot, .garden-sand')) { setPanel(''); setSure(false); } };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down_, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down_, true); };
  });

  const holder = st?.holder ? (users[st.holder.uid]?.name ?? st.holder.name) : '';
  const holes = layout.lights.map((l) => `radial-gradient(${l.rx * 1.15}px ${l.ry * 1.15}px at ${l.x + DUSK_OVER}px ${l.y + DUSK_OVER}px, rgba(0,0,0,0.2) 0%, rgba(0,0,0,0.45) 45%, #000 100%)`).join(', ');
  const glowOp = Math.max(0, Math.min(1, (night - 0.3) * 2));
  const pegs = T.ema.pegs as number[][];
  const ringing = performance.now() - bellAt < 1600;

  return (
    <>
      {/* the raking, and the rocks laid back over it */}
      <canvas ref={sandCv} className={`garden-sand${mine ? ' mine' : ''}`} style={{ ...box(SAND), zIndex: 2 }}
        title={mine ? 'Drag across the gravel to rake it' : holder ? `${holder} has the rake` : 'The sand garden: take the rake to rake it'}
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onClick={(e) => e.stopPropagation()} />
      <i className="garden-rocks" style={{ ...box(SAND), zIndex: 3, backgroundImage: `url(/basement/garden/rocks${sfx}.png)` }} />
      <i ref={headEl} className="garden-head" style={{ display: 'none', zIndex: 4 }} />
      {!st?.holder && <i className="garden-rake" style={{ left: T.rake.post[0] - 10, top: T.rake.post[1] - 33, zIndex: T.rake.post[1] + 1 }} />}
      {/* the koi, under the open water only */}
      <canvas ref={koiCv} className="garden-koi" style={{ ...box(POND), zIndex: 2, maskImage: `url(/basement/garden/pondmask${sfx}.png)`, WebkitMaskImage: `url(/basement/garden/pondmask${sfx}.png)` } as CSSProperties} />
      {/* the deer-scarer's tube */}
      <i ref={tubeEl} className="garden-tube" style={{ left: T.tube.pivot[0] - TFW / 2, top: T.tube.pivot[1] - Math.round(TFH / 2), width: TFW, height: TFH, backgroundSize: `${TFW * TFN}px ${TFH}px`, zIndex: T.tube.pivot[1] + 18 }} />
      {/* the wishing plaques, hanging on their rack (most of the pegs full) */}
      {pegs.map((pg, i) => (hash(i * 7 + 3) < 0.8 ? (
        <i key={`e${i}`} className="garden-ema" style={{ left: pg[0] - 4, top: pg[1] - 1, zIndex: T.ema.foot[1] - 11, backgroundPosition: `${-(Math.floor(hash(i * 13 + 1) * 3)) * 8}px 0` }} />
      ) : null))}
      {/* the gate's bell */}
      <i key={ringing ? `r${bellAt}` : 'still'} className={`garden-bell${ringing ? ' ring' : ''}`} style={{ left: T.bell.at[0] - 5, top: T.bell.at[1], zIndex: 290 }} />
      {/* night: dark, holes where the lanterns and the screens throw their light; the lanterns, the screens */}
      <i className="garden-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="garden-glow" style={{ left: x - 10, top: y - 7, zIndex: 2982, opacity: glowOp, animationDelay: `${-j * 0.41}s` }} />)}
      {night > 0.3 && (T.screens as number[][]).map((r, j) => <i key={`s${j}`} className="garden-screen" style={{ ...box(r), zIndex: 2981, opacity: glowOp * 0.85 }} />)}
      <SeasonAir scene="campsite" w={layout.w} h={layout.h} area={[0, 50, layout.w, 236]} light={light} dusk={dusk} airZ={2983} groundZ={6} />
      <OutdoorFall />
      {/* what can be clicked */}
      {!mini && <>
        <i className="garden-hot garden-panelhot" title={st?.holder ? (mine ? 'The rake: put it back, or smooth the gravel' : `${holder} has the rake`) : 'The rake: take it, and rake the sand'}
          style={{ ...box(T.rake.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel('rake'); if (!st?.holder) takeNow(); }} />
        <i className="garden-hot" title="The bell: walk to the gate and ring it" style={{ ...box(T.bell.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); bellNow(); }} />
      </>}
      {/* the panels */}
      {!mini && panel === 'rake' && (
        <div className="garden-panel garden-rakep" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>The sand garden</h4>
          <p className="tip">{mine ? 'Drag across the gravel to rake it. Run right round a rock for a ring: the rounder, the better.'
            : holder ? `${holder} has the rake.` : 'Take the rake and drag across the gravel. A line run at a rock curves round it; a careful ring round one is the classic.'}</p>
          <span className="btns">
            {!st?.holder && <button type="button" className="go" title="Take the rake from its post" onClick={takeNow}>{want === 'rake' ? 'Walking over...' : 'Take the rake'}</button>}
            {mine && <button type="button" title="Lean the rake back on its post" onClick={() => send({ t: 'fit', id: ID, op: 'drop' })}>Put it back</button>}
            <button type="button" className={sure ? 'warn' : ''} title="Smooth the gravel level with the board: everybody's raking goes"
              onClick={() => { if (!sure) { setSure(true); return; } send({ t: 'fit', id: ID, op: 'smooth', sure: true }); setSure(false); }}>{sure ? "Sure? It wipes everybody's" : 'Smooth it level'}</button>
          </span>
          <em className="sub">The roundest rings</em>
          {st?.best?.length ? st.best.slice(0, 5).map((b, i) => (
            <span key={i}><em>{i + 1}</em><i className="names">{first(users[b.uid]?.name ?? b.name)}, round {ROCK_NAMES[b.rock] ?? 'a rock'}</i><b>{pct(b.round)}</b></span>
          )) : <span className="none">No ring yet. Go right round a rock.</span>}
        </div>
      )}
    </>
  );
}
