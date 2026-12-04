// The city park (scripts/basement/park.py draws it; server/basement/park.ts says when the swan comes; the rules both
// share are in ./park-logic.ts).
//
// Drawn over the picture: the kites waiting on their stand, leaves blown across in the gusts, the flag on its pole
// stirring in the wind; the ducks (paddling their loops from the clock, ducklings behind their mother in the spring, the
// swan now and then); the pigeons on the plaza, which take off when somebody walks through them and come back; the
// fountain's water; the swings' chains and seats (whoever sits on a swing swings, easy and steady), the seesaw's plank
// and the roundabout's top at rest; and the night: dark, with light round the lamps.
//
// (2026-11-24, the polish list: the kites, the ducks' bread and the swan's feeders, the fountain's coins, the slide,
// the bandstand's note, the seesaw and the roundabout are scenery: nothing here is clicked but the seats.)
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties } from 'react';
import { useStore } from '../store';
import { OutdoorFall, SeasonAir, useSceneArt } from '../season';
import { drawn } from './index';
import type { FitBody, FitProps } from './index';
import { daylight } from './outside.tsx';
import { DUCKLINGS, DUCKS, ID, KITE_COLS, lane, MOTHER, paddle, swingAt, wind } from './park-logic';
import type { Park } from './park-logic';
import { LAYOUT } from './park.gen';
import './park.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats;
const POND = T.pond.box as number[];
const LANES = (T.pond.lanes as number[][][]).map(lane);
const DUSK_OVER = 3;
const box = (r: number[]) => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const park = () => useStore.getState().fits[ID] as Park | undefined;
const hash = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const SWING_SEATS = (T.swings as { seat: number; pivot: number[]; rest: number }[]);
const SEESAW = T.seesaw as { pivot: number[] };
const ROUND = T.round as { c: number[]; r: number; k: number };
const SHEETS = T.sheets as Record<string, any>;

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

// ── seats' hover words ──
const SAYS: Record<number, string> = {};
for (const [k, v] of Object.entries((T.says ?? {}) as Record<string, string>)) SAYS[Number(k)] = v;
SWING_SEATS.forEach((s) => { SAYS[s.seat] = 'Sit on a swing'; });
(T.picnic as number[]).forEach((n) => { SAYS[n] = 'Sit at the picnic table'; });
(T.jettySeats as number[]).forEach((n) => { SAYS[n] = 'Sit on the end of the jetty, feet over the water'; });
export const says = (seat: number) => SAYS[seat];

// ── the swings: each swings, easy and steady, while somebody sits on it (the room tells Room who is sat where) ──
let swingSat: boolean[] = SWING_SEATS.map(() => false);
const at = (x: number, y: number, n: number) => { const q = SEATS[n]; return !!q && Math.abs(x - q.x) < 1.5 && Math.abs(y - q.y) < 1.5; };
const seatOf = (key: string) => { const m = /^b(\d+)$/.exec(key); return m ? Number(m[1]) : -1; };
/** How far a swing's seat (and whoever is on it) is lowered just now: toward us and up as it swings forward, up and
 *  back as it swings back. Still with nobody on it. */
function swingDy(i: number, t: number, sat = swingSat[i]) {
  if (!sat) return 0;
  const q = SWING_SEATS[i], L = q.rest - 8 - q.pivot[1], th = swingAt(i, t);
  return 0.5 * L * Math.sin(th) - L * (1 - Math.cos(th));
}
export function body(_uid: string, key: string, x: number, y: number): FitBody | null {
  const n = seatOf(key);
  if (n < 0 || !at(x, y, n)) return null;
  const i = SWING_SEATS.findIndex((s) => s.seat === n);
  return i >= 0 ? { dy: Math.round(swingDy(i, now(), true)) } : null;
}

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
  if (g) { g.setTransform(k, 0, 0, k, 0, 0); g.imageSmoothingEnabled = false; g.clearRect(0, 0, w, h); }
  return g;
}
const pic = (name: string) => { const i = new Image(); i.src = `/basement/park/${name}.png`; return i; };
const IMG = typeof document !== 'undefined' ? { ducks: pic('ducks'), pigeon: pic('pigeon'), seat: pic('swingseat') } : null;
/** A cell of a sheet (published four times the size) drawn at (x, y), flipped if asked. */
function cell(g: CanvasRenderingContext2D, img: HTMLImageElement, sx: number, sy: number, w: number, h: number, x: number, y: number, flip = false, alpha = 1) {
  if (!img.complete || !img.naturalWidth) return;
  g.globalAlpha = alpha;
  if (flip) { g.save(); g.translate(Math.round(x) + w, Math.round(y)); g.scale(-1, 1); g.drawImage(img, sx * 4, sy * 4, w * 4, h * 4, 0, 0, w, h); g.restore(); }
  else g.drawImage(img, sx * 4, sy * 4, w * 4, h * 4, Math.round(x), Math.round(y), w, h);
  g.globalAlpha = 1;
}
const px = (g: CanvasRenderingContext2D, x: number, y: number, w = 1, h = 1) => g.fillRect(Math.round(x), Math.round(y), w, h);

// ── a kite on its stand: a little sail in its two colours, either side of the spine, rocking on its peg ──
function drawKite(g: CanvasRenderingContext2D, x: number, y: number, n: number, tilt: number) {
  const [c0, c1] = KITE_COLS[n % KITE_COLS.length];
  const top = 5, bot = 5, half = 3;
  g.save();
  g.translate(Math.round(x), Math.round(y));
  g.rotate(tilt);
  for (let dy = -top; dy <= bot; dy++) {
    const hw = dy < 0 ? Math.round((half * (dy + top)) / top) : Math.round((half * (bot - dy)) / bot);
    for (let dx = -hw; dx <= hw; dx++) {
      const left = dx < 0;
      g.fillStyle = left ? c0 : c1;
      if (dx === 0) g.fillStyle = '#3a2a1e';
      else if (dy < 0 && left) g.fillStyle = shadeOf(c0, 0.18);
      else if (dy > 1 && !left) g.fillStyle = shadeOf(c1, -0.22);
      if (dy === 0 && dx !== 0) g.fillStyle = '#3a2a1e';
      px(g, dx, dy);
    }
  }
  g.fillStyle = 'rgba(20,14,30,0.55)';
  px(g, -half - 1, 0); px(g, half + 1, 0); px(g, 0, -top - 1); px(g, 0, bot + 1);
  g.restore();
}
const shadeCache = new Map<string, string>();
function shadeOf(hex: string, k: number) {
  const key = hex + k;
  let v = shadeCache.get(key);
  if (!v) {
    const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).map((x) => Math.round(k > 0 ? x + (255 - x) * k : x * (1 + k)));
    v = `rgb(${c.join(',')})`;
    shadeCache.set(key, v);
  }
  return v;
}

// ── the pigeons (this page's own: they take off from whoever walks among them) ──
const PLAZA = T.plaza as number[];
const FOUNT = T.fountain as { c: number[]; r: number[]; top: number[]; bowl: number[]; box: number[]; z: number };
type Pigeon = { x: number; y: number; hx: number; hy: number; mode: 'ground' | 'fly' | 'perch' | 'land'; tx: number; ty: number; until: number; flip: boolean; peck: number; seed: number };
const PERCHES = [[78, 22], [262, 20], [200, 70], [342, 128], [410, 140], [116, 104], [190, 186]];
function onPlaza(x: number, y: number) {
  const [cx, cy, rx, ry] = PLAZA, [fx, fy, frx, fry] = [...FOUNT.c, ...FOUNT.r];
  return ((x - cx) / (rx - 6)) ** 2 + ((y - cy) / (ry - 5)) ** 2 < 1 && ((x - fx) / (frx + 5)) ** 2 + ((y - fy - 3) / (fry + 6)) ** 2 > 1;
}
const pigeons: Pigeon[] = [];
for (let i = 0; pigeons.length < 11 && i < 400; i++) {
  const x = PLAZA[0] - PLAZA[2] + hash(i * 3 + 1) * PLAZA[2] * 2, y = PLAZA[1] - PLAZA[3] + hash(i * 3 + 2) * PLAZA[3] * 2;
  if (onPlaza(x, y)) pigeons.push({ x, y, hx: x, hy: y, mode: 'ground', tx: x, ty: y, until: 0, flip: hash(i) > 0.5, peck: 0, seed: i });
}
function pigeonsStep(t: number, dt: number, people: { x: number; y: number }[]) {
  for (const p of pigeons) {
    if (p.mode === 'ground') {
      const scared = people.some((q) => Math.hypot(q.x - p.x, (q.y - p.y) / 0.6) < 18);
      if (scared) {
        const per = PERCHES[Math.floor(hash(p.seed + t / 1000) * PERCHES.length)];
        p.mode = 'fly'; p.tx = per[0] + (hash(p.seed * 7) - 0.5) * 16; p.ty = per[1] + (hash(p.seed * 11) - 0.5) * 6; p.flip = p.tx > p.x;
        for (const o of pigeons) if (o !== p && o.mode === 'ground' && Math.hypot(o.x - p.x, o.y - p.y) < 26) { o.mode = 'fly'; o.tx = p.tx + (hash(o.seed * 5) - 0.5) * 20; o.ty = p.ty + (hash(o.seed * 3) - 0.5) * 8; o.flip = o.tx > o.x; }
        continue;
      }
      if (t > p.until) {                                                    // a few steps somewhere near home, or a peck
        p.until = t + 600 + hash(p.seed + t) * 2200;
        if (hash(p.seed * 13 + t) < 0.5) { p.peck = t + 500; }
        else {
          for (let k = 0; k < 6; k++) {
            const nx = p.hx + (hash(p.seed + t + k) - 0.5) * 30, ny = p.hy + (hash(p.seed * 2 + t + k) - 0.5) * 14;
            if (onPlaza(nx, ny)) { p.tx = nx; p.ty = ny; p.flip = nx > p.x; break; }
          }
        }
      }
      const d = Math.hypot(p.tx - p.x, p.ty - p.y);
      if (d > 0.5) { const v = Math.min(d, dt * 0.012); p.x += ((p.tx - p.x) / d) * v; p.y += ((p.ty - p.y) / d) * v; }
    } else if (p.mode === 'fly' || p.mode === 'land') {
      const d = Math.hypot(p.tx - p.x, p.ty - p.y);
      const v = Math.min(d, dt * 0.11);
      if (d > 0.5) { p.x += ((p.tx - p.x) / d) * v; p.y += ((p.ty - p.y) / d) * v; }
      else if (p.mode === 'fly') { p.mode = 'perch'; p.until = t + 5000 + hash(p.seed + t) * 6000; }
      else { p.mode = 'ground'; p.until = t + 800; }
    } else if (p.mode === 'perch' && t > p.until) {
      // back down, once nobody is standing on its spot
      if (!people.some((q) => Math.hypot(q.x - p.hx, (q.y - p.hy) / 0.6) < 26)) { p.mode = 'land'; p.tx = p.hx; p.ty = p.hy; p.flip = p.hx > p.x; }
      else p.until = t + 2000;
    }
  }
}

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Park | undefined;
  const sfx = useSceneArt((layout as { seasons?: string[] }).seasons);
  const cold = sfx === '-winter' || sfx === '-snow';
  const [light, setLight] = useState(() => daylight(new Date()));
  const skyCv = useRef<HTMLCanvasElement>(null);
  const duckCv = useRef<HTMLCanvasElement>(null);
  const pigCv = useRef<HTMLCanvasElement>(null);
  const fountCv = useRef<HTMLCanvasElement>(null);
  const swingCv = useRef<HTMLCanvasElement>(null);
  const flagCv = useRef<HTMLCanvasElement>(null);

  swingSat = SWING_SEATS.map((s) => !!seated[s.seat]);
  useEffect(() => { if (st?.now) heardNow(Number(st.now)); }, [st]);
  useEffect(() => {
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => window.clearInterval(l);
  }, []);
  const night = Number.isFinite(light) ? 1 - light : 0;
  const dusk = Math.min(0.8, night * 0.8);
  useEffect(() => {
    const c = [46, 74, 38].map((v, i) => Math.round(v + ([8, 12, 28][i] - v) * dusk));
    document.documentElement.style.setProperty('--park-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--park-bg'); };
  }, [dusk]);

  // everything that moves: one loop
  useEffect(() => {
    let raf = 0, last = 0;
    const draw = (tm: number) => {
      raf = requestAnimationFrame(draw);
      if (tm - last < 33) return;
      const dt = Math.min(200, tm - last);
      last = tm;
      const t = now(), w = wind(t), s = useStore.getState();
      const people = [...drawn.entries()].filter(([id]) => s.presence[id]?.floor === ID).map(([, q]) => q);
      // ── the sky: the leaves in the gusts, the pigeons in the air ──
      const sky = skyCv.current, g = sky ? crisp(sky, layout.w, layout.h) : null;
      pigeonsStep(tm, dt, people);
      if (g) {
        if (w > 0.72 && !mini) {                                            // leaves (or petals, or flakes) blown across in a gust
          const n = Math.round((w - 0.72) * 40);
          const cols = sfx === '-spring' ? ['#f8d0e0', '#ffffff'] : sfx === '-fall' ? ['#e8902a', '#c8461c', '#f6c03c'] : cold ? ['#ffffff', '#dce6f2'] : ['#4f9e47', '#74c45e'];
          for (let i = 0; i < n; i++) {
            const sd = i * 7.3 + Math.floor(t / 4000) * 13.1, sp = 0.09 + hash(sd) * 0.06;
            const x = ((t * sp + hash(sd + 1) * 600) % 600) - 40, y = 40 + hash(sd + 2) * 240 + Math.sin(t / 300 + i) * 6;
            g.fillStyle = cols[i % cols.length];
            px(g, x, y, 2, 1); px(g, x + 1, y + 1);
          }
        }
        for (const p of pigeons) {
          if (p.mode === 'ground') continue;
          const fr = p.mode === 'perch' ? 0 : 2 + (Math.floor(tm / 90 + p.seed) % 2);
          if (IMG) cell(g, IMG.pigeon, fr * SHEETS.pigeon[0], 0, SHEETS.pigeon[0], SHEETS.pigeon[1], p.x - 5, p.y - 8, !p.flip);
        }
        // ── the kites on their stand, rocking a little on their pegs ──
        (T.kites.pegs as number[][]).forEach(([x, y], n) => drawKite(g, x, y + 7, n, Math.sin(t / 700 + n) * 0.08));
      }
      // ── the flag: stirring in the breeze, lifting a little in a gust, hanging lower in a lull (kept gentle) ──
      const fc = flagCv.current, fg = fc ? crisp(fc, 30, 22) : null;
      if (fg) {
        const W_ = 22, H_ = 13, droop = Math.max(0, 0.5 - w) * 0.9, sp = 420 - Math.min(1, w) * 90;
        for (let x = 0; x < W_; x++) {
          const u = x / W_, wave = Math.sin(t / sp - x * 0.32) * (0.35 + Math.min(1, w) * 0.45) * u;
          const dropY = droop * u * u * 12;
          const xx = x * (1 - droop * 0.25);
          for (let y = 0; y < H_; y++) {
            const fy = y + wave + dropY;
            const lit = Math.sin(t / sp - x * 0.32 + 0.8) > 0;
            const leaf = Math.hypot((x - 9) / 4, (y - 6.5) / 3.4) < 1 && !(x === 9 && y > 7);
            fg.fillStyle = leaf ? (lit ? '#ffffff' : '#e4e8dc') : (y < 2 || y > H_ - 3) ? (lit ? '#f2c230' : '#d8aa26') : (lit ? '#3a8a4a' : '#317a40');
            px(fg, 2 + xx, 2 + fy);
          }
        }
      }
      // ── the ducks, and the swan when he comes ──
      const dc = duckCv.current, dg = dc ? crisp(dc, POND[2], POND[3]) : null;
      if (dg && IMG) {
        const sw = park()?.swan, swanUp = !!sw && t >= sw.from && t < sw.until;
        const [cw, ch] = SHEETS.ducks.cell as number[];
        const list: { k: number; x: number; y: number; flip: boolean; kind: number; alpha: number }[] = [];
        DUCKS.forEach((q, k) => {
          if (q.swan && !swanUp) return;
          const a = paddle(k, t, LANES), b = paddle(k, t - 200, LANES);
          const alpha = q.swan ? Math.min(1, (t - sw!.from) / 3000, (sw!.until - t) / 3000) : 1;
          list.push({ k, x: a[0], y: a[1], flip: a[0] < b[0] - 0.05, kind: ['drake', 'hen', 'white', 'duckling', 'swan'].indexOf(q.kind), alpha });
          if (k === MOTHER && sfx === '-spring') {
            for (let j = 0; j < DUCKLINGS; j++) {
              const c = paddle(k, t - (j + 1) * 520, LANES), c2 = paddle(k, t - (j + 1) * 520 - 200, LANES);
              list.push({ k: 100 + j, x: c[0] + Math.sin(t / 400 + j) * 1.2, y: c[1] + 2, flip: c[0] < c2[0] - 0.05, kind: 3, alpha: 1 });
            }
          }
        });
        list.sort((a, b) => a.y - b.y);
        for (const d of list) {
          const fr = Math.floor(t / 300 + d.k) % 2;
          if (d.kind === 4) {
            const [sx, sy, sw_, sh_] = SHEETS.ducks.swan as number[];
            cell(dg, IMG.ducks, sx + fr * sw_, sy, sw_, sh_, d.x - POND[0] - sw_ / 2, d.y - POND[1] - sh_ + 4, d.flip, d.alpha);
          } else cell(dg, IMG.ducks, fr * cw, d.kind * ch, cw, ch, d.x - POND[0] - cw / 2, d.y - POND[1] - ch + 3, d.flip, d.alpha);
          // a wake behind it
          dg.fillStyle = 'rgba(200,230,236,0.35)';
          px(dg, d.x - POND[0] + (d.flip ? 7 : -8), d.y - POND[1] + 2, 3, 1);
        }
      }
      // ── the pigeons on the ground ──
      const pc = pigCv.current, pg = pc ? crisp(pc, PLAZA[2] * 2 + 20, PLAZA[3] * 2 + 20) : null;
      if (pg && IMG) {
        const ox = PLAZA[0] - PLAZA[2] - 10, oy = PLAZA[1] - PLAZA[3] - 10;
        for (const p of [...pigeons].sort((a, b) => a.y - b.y)) {
          if (p.mode !== 'ground') continue;
          const fr = tm < p.peck ? 1 : 0;
          cell(pg, IMG.pigeon, fr * SHEETS.pigeon[0], 0, SHEETS.pigeon[0], SHEETS.pigeon[1], p.x - ox - 5, p.y - oy - 8, !p.flip);
        }
      }
      // ── the fountain's water (off in the cold): the jet up from the top and falling back, the water sheeting down off
      //    each bowl's lip (its drops running downward), ripples in the basin ──
      const fo = fountCv.current, og = fo ? crisp(fo, FOUNT.box[2], FOUNT.box[3]) : null;
      if (og && !cold) {
        const ox = FOUNT.box[0], oy = FOUNT.box[1], cx = FOUNT.c[0] - ox, top = FOUNT.top[1] - oy - 8;
        const up = 9 + Math.sin(t / 230) * 1.2;
        for (let i = 0; i < 12; i++) {                                     // the jet from the top, and its fall
          const u = ((t / 900 + i / 12) % 1);
          const y = top - up * Math.sin(u * Math.PI) + u * 9, x = cx + (i % 2 ? 1 : -1) * u * 4 * (i % 3 ? 1 : 0.5);
          og.fillStyle = u < 0.5 ? 'rgba(236,250,255,0.85)' : 'rgba(190,226,240,0.7)';
          px(og, x, y);
        }
        og.fillStyle = 'rgba(230,248,255,0.75)'; px(og, cx, top - up, 1, Math.round(up));
        for (const [ry, rw, len] of [[top + 13, 9, 15], [top + 29, 18, 18]]) {
          for (let x = -rw; x <= rw; x++) {
            if (Math.abs(x) < rw - 3 && ry < top + 20) continue;
            const edge = Math.abs(x) / rw;
            if (edge < 0.55) continue;
            for (let k = 0; k < len; k++) {
              // (k grows downward: the pattern's phase falls back as k grows, so its gaps run down the sheet with time)
              const ph = (((t / 70 - k * 0.9 + x * 2.3) % 6) + 6) % 6;
              if (ph > 2.2) continue;
              og.fillStyle = k < 2 ? 'rgba(236,250,255,0.8)' : 'rgba(180,220,236,0.55)';
              px(og, cx + x * (1 + k * 0.012), ry + k);
            }
          }
        }
        og.fillStyle = 'rgba(220,244,250,0.5)';                            // ripples in the basin, spreading out
        for (let i = 0; i < 3; i++) {
          const u = ((t / 1800 + i / 3) % 1), r = 8 + u * 20;
          for (let a = 0; a < Math.PI * 2; a += 0.5 / r) { const y = FOUNT.c[1] - oy + Math.sin(a) * r * 0.36; if (Math.sin(a) > -0.3) px(og, cx + Math.cos(a) * r, y); }
        }
      }
      // ── the swings: chains and seats ──
      const sc = swingCv.current, sg = sc ? crisp(sc, 130, 80) : null;
      if (sg && IMG) {
        const ox = 10, oy = 110;
        SWING_SEATS.forEach((q, i) => {
          const dy = swingDy(i, t), seatY = q.rest - 8 + dy, x = q.pivot[0];
          for (const side of [-7, 7]) {
            for (let y = q.pivot[1]; y <= seatY; y++) { sg.fillStyle = (y + i) % 2 ? '#8a9098' : '#c8ccd2'; px(sg, x + side - ox, y - oy); }
          }
          cell(sg, IMG.seat, 0, 0, 16, 5, x - 8 - ox, seatY - 1 - oy);
        });
      }
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [mini, sfx, cold, layout.w, layout.h]);

  const holes = layout.lights.map((l) => `radial-gradient(${l.rx * 1.15}px ${l.ry * 1.15}px at ${l.x + DUSK_OVER}px ${l.y + DUSK_OVER}px, rgba(0,0,0,0.2) 0%, rgba(0,0,0,0.45) 45%, #000 100%)`).join(', ');
  const glowOp = Math.max(0, Math.min(1, (night - 0.3) * 2));
  const S_ = SEESAW.pivot;

  return (
    <>
      {/* the playground's moving parts (the seesaw and the roundabout at rest) */}
      <canvas ref={swingCv} className="park-cv" style={{ left: 10, top: 110, width: 130, height: 80, zIndex: SWING_SEATS[0].rest - 1 }} />
      <i className="park-seesaw" style={{ left: S_[0] - 36, top: S_[1] - 12, zIndex: S_[1] + 10 }} />
      <i className="park-round" style={{ left: ROUND.c[0] - SHEETS.roundabout[3], top: ROUND.c[1] - SHEETS.roundabout[4], width: SHEETS.roundabout[0], height: SHEETS.roundabout[1],
        backgroundSize: `${SHEETS.roundabout[0] * SHEETS.roundabout[2]}px ${SHEETS.roundabout[1]}px`, zIndex: Math.round(ROUND.c[1] - ROUND.r * ROUND.k) - 1 }} />
      {/* the ducks, the pigeons, the fountain */}
      <canvas ref={duckCv} className="park-cv" style={{ ...box(POND), zIndex: 3 }} />
      <canvas ref={pigCv} className="park-cv" style={{ left: PLAZA[0] - PLAZA[2] - 10, top: PLAZA[1] - PLAZA[3] - 10, width: PLAZA[2] * 2 + 20, height: PLAZA[3] * 2 + 20, zIndex: 3 }} />
      <canvas ref={fountCv} className="park-cv" style={{ ...box(FOUNT.box), zIndex: FOUNT.z + 1 }} />
      {/* the flag */}
      <canvas ref={flagCv} className="park-cv" style={{ left: T.flag[0] - 1, top: T.flag[1] - 2, width: 30, height: 22, zIndex: T.flag[1] + 80 }} />
      {/* the sky: the kites on their stand, leaves, pigeons in the air */}
      <canvas ref={skyCv} className="park-cv" style={{ left: 0, top: 0, width: layout.w, height: layout.h, zIndex: 2984, filter: dusk > 0.05 ? `brightness(${(1 - dusk * 0.45).toFixed(2)})` : undefined }} />
      {/* night: dark, holes where the lamps throw their light; the lamps glowing */}
      <i className="park-dusk" style={{ inset: -DUSK_OVER, opacity: dusk, zIndex: 2980, maskImage: holes, WebkitMaskImage: holes } as CSSProperties} />
      {night > 0.3 && (T.lamps as number[][]).map(([x, y], j) => <i key={`g${j}`} className="park-glow" style={{ left: x - 10, top: y - 7, zIndex: 2982, opacity: glowOp, animationDelay: `${-j * 0.37}s` }} />)}
      <SeasonAir scene="backyard" w={layout.w} h={layout.h} light={light} dusk={dusk} airZ={2983} groundZ={4} />
      <OutdoorFall />
    </>
  );
}
