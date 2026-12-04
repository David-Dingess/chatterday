// The carnival's and the boardwalk arcade's close-ups as pixel art (2026-11-24: "some games look like crude
// shapes physics engine"): drawn dot by dot into a small picture in the house's way (every solid lit from the top left
// with a lit edge and a shaded one, a dark outline, texture in the materials, banded skies instead of smooth gradients),
// then shown at the largest whole-number scale that fits, so every dot is square and crisp. Lettering goes over it in
// the house's pixel face (VT323), sharp at the size it is shown.
//
// Used by carnival.tsx (its three booth games) and arcade.tsx (skee-ball, the claw, air hockey, the binoculars, the
// pinball table). Page-only: nothing here runs on the server.
import {
  balloonAt, BALLOON_COLOURS, bottleAt, DARTS, isGold, marker, RINGS, RUNG_TICKETS, RUNGS, STRIKE, wobble,
} from './carnival-logic';
import type { Carnival, DartsGo, Ring, RingsGo, StrikeGo } from './carnival-logic';

// ── colours: packed as the picture stores them (0xAABBGGRR) ──
export type Col = number;
export function hex(h: string, a = 255): Col {
  const n = parseInt(h.slice(1, 7), 16);
  return (((a & 255) << 24) | ((n & 255) << 16) | (n & 0xff00) | ((n >> 16) & 255)) >>> 0;
}
const ch = (c: Col, s: number) => (c >>> s) & 255;
export function mixC(a: Col, b: Col, k: number): Col {
  const m = (s: number) => Math.round(ch(a, s) + (ch(b, s) - ch(a, s)) * k);
  return ((ch(a, 24) << 24) | (m(16) << 16) | (m(8) << 8) | m(0)) >>> 0;
}
export const shadeC = (c: Col, k: number) => mixC(c, 0xff000000, k);
export const tintC = (c: Col, k: number) => mixC(c, 0xffffffff, k);
export const alphaC = (c: Col, a: number) => (((Math.round(a * 255) & 255) << 24) | (c & 0xffffff)) >>> 0;
/** A material: its middle tone, its lit edge, its shaded edge and the outline round it. */
export type Mat = { base: Col; hi: Col; lo: Col; edge: Col };
export function mat(h: string, k = 0.3, edge?: string): Mat {
  const b = hex(h);
  return { base: b, hi: tintC(b, k), lo: shadeC(b, k), edge: edge ? hex(edge) : shadeC(b, 0.72) };
}
/** A cheap repeatable noise in 0..1 for texture. */
export const hsh = (x: number, y: number, s = 0) => {
  let n = (x * 374761393 + y * 668265263 + s * 2147483647) | 0;
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
};

// ── the picture ──
export type SolidOpt = { outline?: boolean; tex?: number; seed?: number; hi?: string; lo?: string };
export class Pix {
  w: number; h: number; cv: HTMLCanvasElement; g: CanvasRenderingContext2D; img: ImageData; d: Uint32Array;
  constructor(w: number, h: number) {
    this.w = w; this.h = h;
    this.cv = document.createElement('canvas'); this.cv.width = w; this.cv.height = h;
    this.g = this.cv.getContext('2d')!;
    this.img = this.g.createImageData(w, h);
    this.d = new Uint32Array(this.img.data.buffer);
  }
  clear(c: Col = 0) { this.d.fill(c); }
  copy(src: Pix) { this.d.set(src.d); }
  get(x: number, y: number) { x = Math.round(x); y = Math.round(y); return x < 0 || y < 0 || x >= this.w || y >= this.h ? 0 : this.d[y * this.w + x]; }
  px(x: number, y: number, c: Col) {
    x = Math.round(x); y = Math.round(y);
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const a = c >>> 24;
    if (a === 255) { this.d[y * this.w + x] = c; return; }
    if (!a) return;
    const i = y * this.w + x, o = this.d[i];
    this.d[i] = (mixC(o | 0xff000000, c | 0xff000000, a / 255) & 0xffffff | (Math.max(o >>> 24, a) << 24)) >>> 0;
  }
  rect(x0: number, y0: number, x1: number, y1: number, c: Col) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    for (let y = Math.max(0, y0); y <= Math.min(this.h - 1, y1); y++) for (let x = Math.max(0, x0); x <= Math.min(this.w - 1, x1); x++) this.px(x, y, c);
  }
  /** Every other dot of a rectangle (a half tone in pixel art). */
  dither(x0: number, y0: number, x1: number, y1: number, c: Col, odd = 0) {
    for (let y = Math.round(y0); y <= Math.round(y1); y++) for (let x = Math.round(x0); x <= Math.round(x1); x++) if (((x + y) & 1) === odd) this.px(x, y, c);
  }
  line(x0: number, y0: number, x1: number, y1: number, c: Col) {
    x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
    let e = dx + dy;
    for (let n = 0; n < 2000; n++) {
      this.px(x0, y0, c);
      if (x0 === x1 && y0 === y1) break;
      const e2 = 2 * e;
      if (e2 >= dy) { e += dy; x0 += sx; }
      if (e2 <= dx) { e += dx; y0 += sy; }
    }
  }
  oval(cx: number, cy: number, rx: number, ry: number, c: Col) {
    this.fill((x, y) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1, cx - rx - 1, cy - ry - 1, cx + rx + 1, cy + ry + 1, () => c);
  }
  /** Paint each dot of the box for which `inside` holds with `col(x, y)`. */
  fill(inside: (x: number, y: number) => boolean, x0: number, y0: number, x1: number, y1: number, col: (x: number, y: number) => Col) {
    const X0 = Math.max(0, Math.floor(x0)), Y0 = Math.max(0, Math.floor(y0)), X1 = Math.min(this.w - 1, Math.ceil(x1)), Y1 = Math.min(this.h - 1, Math.ceil(y1));
    for (let y = Y0; y <= Y1; y++) for (let x = X0; x <= X1; x++) if (inside(x + 0.5, y + 0.5)) this.px(x, y, col(x, y));
  }
  /** A solid in the house's way: its outline, its body, the lit edge top-left and the shaded edge bottom-right, an
   *  optional texture (k: how much the noise darkens). */
  solid(inside: (x: number, y: number) => boolean, x0: number, y0: number, x1: number, y1: number, m: Mat, o: SolidOpt = {}) {
    const X0 = Math.floor(x0) - 1, Y0 = Math.floor(y0) - 1, X1 = Math.ceil(x1) + 1, Y1 = Math.ceil(y1) + 1;
    const ins = (x: number, y: number) => inside(x + 0.5, y + 0.5);
    const hiS = o.hi ?? 'tl', loS = o.lo ?? 'rb';
    for (let y = Y0; y <= Y1; y++) for (let x = X0; x <= X1; x++) {
      if (!ins(x, y)) {
        if (o.outline !== false && (ins(x - 1, y) || ins(x + 1, y) || ins(x, y - 1) || ins(x, y + 1))) this.px(x, y, m.edge);
        continue;
      }
      let c = m.base;
      if ((loS.includes('b') && !ins(x, y + 1)) || (loS.includes('r') && !ins(x + 1, y))) c = m.lo;
      else if ((hiS.includes('t') && !ins(x, y - 1)) || (hiS.includes('l') && !ins(x - 1, y))) c = m.hi;
      else if (o.tex) { const n = hsh(x, y, o.seed ?? 1); if (n < o.tex) c = shadeC(c, 0.12); else if (n > 1 - o.tex * 0.6) c = tintC(c, 0.08); }
      this.px(x, y, c);
    }
  }
  box(x0: number, y0: number, x1: number, y1: number, m: Mat, o: SolidOpt = {}) {
    this.solid((x, y) => x >= x0 && x <= x1 + 1 && y >= y0 && y <= y1 + 1, x0, y0, x1, y1, m, o);
  }
  ball(cx: number, cy: number, rx: number, ry: number, m: Mat, o: SolidOpt = {}) {
    this.solid((x, y) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1, cx - rx, cy - ry, cx + rx, cy + ry, m, o);
  }
  poly(pts: number[][], m: Mat, o: SolidOpt = {}) {
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    this.solid((x, y) => inPoly(pts, x, y), Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys), m, o);
  }
  /** A ring seen at a slant (an ellipse band `t` thick), lit along its top, shaded along its bottom. */
  ring(cx: number, cy: number, rx: number, ry: number, t: number, m: Mat) {
    const ri = Math.max(0.1, rx - t), rj = Math.max(0.1, ry - t * (ry / rx));
    this.fill((x, y) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 && ((x - cx) / ri) ** 2 + ((y - cy) / rj) ** 2 > 1,
      cx - rx - 1, cy - ry - 1, cx + rx + 1, cy + ry + 1, (x, y) => (y + 0.5 < cy - ry * 0.35 ? m.hi : y + 0.5 > cy + ry * 0.35 ? m.lo : m.base));
  }
  /** Another picture laid over this one (its clear dots skipped). */
  put(src: Pix, dx: number, dy: number) {
    dx = Math.round(dx); dy = Math.round(dy);
    for (let y = 0; y < src.h; y++) { const ty = y + dy; if (ty < 0 || ty >= this.h) continue;
      for (let x = 0; x < src.w; x++) { const c = src.d[y * src.w + x]; if (c >>> 24) this.px(x + dx, ty, c); } }
  }
  flush() { this.g.putImageData(this.img, 0, 0); }
}
export function inPoly(pts: number[][], x: number, y: number) {
  let inn = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inn = !inn;
  }
  return inn;
}
/** A sky (or a wall) in bands of colour from top to bottom, dithered where they meet: never a smooth gradient. */
export function bands(p: Pix, x0: number, y0: number, x1: number, y1: number, cols: Col[]) {
  const n = cols.length, hgt = y1 - y0 + 1;
  for (let y = y0; y <= y1; y++) {
    const u = ((y - y0) / hgt) * n, k = Math.min(n - 1, Math.floor(u)), f = u - k;
    for (let x = x0; x <= x1; x++) {
      const next = k + 1 < n && f > 0.75 && ((x + y) & 1) === 0;
      p.px(x, y, next ? cols[k + 1] : cols[k]);
    }
  }
}

// ── showing it ──
export type View = { g: CanvasRenderingContext2D; k: number; ox: number; oy: number };
/** Shows `p` on the canvas `cv` (its backing store sized to what it is shown at), as big as it fits at a whole number
 *  of screen dots to each of its dots, in the middle; returns where it went, for the lettering. */
export function show(cv: HTMLCanvasElement, p: Pix, back = '#000000'): View | null {
  const r = cv.getBoundingClientRect();
  if (!r.width || !r.height) return null;
  const dpr = window.devicePixelRatio || 1;
  const w = Math.round(r.width * dpr), h = Math.round(r.height * dpr);
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  const g = cv.getContext('2d');
  if (!g) return null;
  p.flush();
  const fit = Math.min(w / p.w, h / p.h);
  const k = fit >= 1.5 ? Math.floor(fit) : fit;                 // (whole dots when there is room; never blurred)
  const ox = Math.round((w - p.w * k) / 2), oy = Math.round((h - p.h * k) / 2);
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.imageSmoothingEnabled = false;
  if (ox > 0 || oy > 0) { g.fillStyle = back; g.fillRect(0, 0, w, h); }
  g.drawImage(p.cv, 0, 0, p.w, p.h, ox, oy, Math.round(p.w * k), Math.round(p.h * k));
  return { g, k, ox, oy };
}
/** The point under the pointer, in the picture's own dots. */
export function pointIn(cv: HTMLCanvasElement, p: { w: number; h: number }, clientX: number, clientY: number) {
  const r = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
  const w = r.width * dpr, h = r.height * dpr, fit = Math.min(w / p.w, h / p.h), k = fit >= 1.5 ? Math.floor(fit) : fit;
  const ox = Math.round((w - p.w * k) / 2), oy = Math.round((h - p.h * k) / 2);
  return { x: ((clientX - r.left) * dpr - ox) / k, y: ((clientY - r.top) * dpr - oy) / k };
}
/** Lettering in the house's pixel face, `size` dots tall in the picture's dots, with a one-dot shadow. */
export function say(v: View, s: string, x: number, y: number, size: number, col: string, align: CanvasTextAlign = 'left', shadow = '#000000') {
  const g = v.g;
  g.font = `400 ${Math.round(size * v.k * 1.3)}px VT323, monospace`;
  g.textAlign = align; g.textBaseline = 'middle';
  const X = v.ox + x * v.k, Y = v.oy + y * v.k, d = Math.max(1, Math.round(v.k * 0.6));
  if (shadow) { g.fillStyle = shadow; g.fillText(s, X + d, Y + d); }
  g.fillStyle = col; g.fillText(s, X, Y);
}

// ═════════════ the carnival's close-ups (VW x VH dots) ═════════════
export const VW = 232, VH = 140;
const C = {
  ink: hex('#120c1e'), white: hex('#ffffff'), cream: hex('#f4efe2'), gold: hex('#f2c230'), goldHi: hex('#fff0a0'), goldLo: hex('#a8801a'),
};

/** How high the striker's puck is (0 to 1 of the way up) `e` ms after the blow, for a blow that reaches h. */
export function puckAt(h: number, e: number) {
  if (e < 0) return 0;
  const rise = 300 + 500 * h;
  if (e < rise) { const u = e / rise; return h * (1 - (1 - u) * (1 - u)); }
  if (e < rise + 500) return h;
  const u = Math.min(1, (e - rise - 500) / (300 + 500 * h));
  return h * (1 - u * u);
}

const RUNG_COLS = ['#2f62d8', '#2f9ad8', '#2eb85a', '#a8c83a', '#f2c230', '#f08a2a', '#e8503a', '#d8282e'];
/** A night sky over the fair: banded purple, stars, the tops of tents along the bottom. */
function fairSky(p: Pix, seed: number) {
  bands(p, 0, 0, VW - 1, VH - 1, ['#140c26', '#1c1232', '#24163c', '#2c1a44', '#341e4a'].map((h) => hex(h)));
  for (let k = 0; k < 46; k++) { const x = Math.floor(hsh(k, 1, seed) * VW), y = Math.floor(hsh(k, 2, seed) * 70); p.px(x, y, k % 5 ? hex('#8a80b0') : hex('#fff6d0')); if (k % 9 === 0) { p.px(x - 1, y, hex('#6a6090')); p.px(x + 1, y, hex('#6a6090')); } }
}

// ── the high striker ──
const SX = 22, SY = 14, SW = 20, SH = 110;                 // the timing strip
const TX = 76, TW = 16, TY0 = 26, TY1 = 128;              // the tower
let strikerBg: Pix | null = null;
function strikerBack() {
  if (strikerBg) return strikerBg;
  const p = new Pix(VW, VH);
  fairSky(p, 3);
  // a striped tent's skirt along the bottom
  for (let x = 0; x < VW; x++) for (let y = 131; y < VH; y++) {
    const red = Math.floor(x / 10) % 2 === 0, c = red ? hex('#a8202a') : hex('#d8ccb4');
    p.px(x, y, y === 131 ? hex('#3a1a1e') : x % 10 === 0 ? shadeC(c, 0.3) : y > 136 ? shadeC(c, 0.25) : c);
  }
  // the strip in its gilt frame, banded blue at the foot to red at the top
  p.box(SX - 4, SY - 4, SX + SW + 3, SY + SH + 3, mat('#d8b040', 0.35, '#3a2a0a'));
  for (let k = 0; k < 8; k++) {
    const y0 = SY + SH - Math.round(((k + 1) * SH) / 8), y1 = SY + SH - Math.round((k * SH) / 8) - 1, m = mat(RUNG_COLS[k], 0.25);
    for (let y = y0; y <= y1; y++) for (let x = SX; x < SX + SW; x++) p.px(x, y, x === SX ? m.hi : x === SX + SW - 1 ? m.lo : y === y1 ? shadeC(m.base, 0.18) : hsh(x, y, 4) < 0.08 ? shadeC(m.base, 0.08) : m.base);
  }
  for (let k = 1; k < 20; k++) { const y = SY + Math.round((k * SH) / 20); p.rect(SX, y, SX + (k % 5 ? 3 : 6), y, hex('#000000', 110)); }
  // the gold line: a perfect blow
  const yOf = (m: number) => SY + (1 - m) * SH, gy0 = Math.round(yOf(STRIKE.GOLD + STRIKE.BELL)), gy1 = Math.round(yOf(STRIKE.GOLD - STRIKE.BELL));
  p.box(SX - 2, gy0, SX + SW + 1, gy1, mat('#ffd84a', 0.4, '#5a4008'));
  p.rect(SX - 2, Math.round((gy0 + gy1) / 2), SX + SW + 1, Math.round((gy0 + gy1) / 2), hex('#fff6c0'));
  // the tower: a cream board on its posts, the rungs painted on it, the white rail up the middle
  p.box(TX - 6, TY0 - 4, TX + TW + 5, TY1 + 3, mat('#e8dcc0', 0.25, '#4a3a2a'), { tex: 0.12, seed: 5 });
  for (let k = 0; k < 8; k++) {
    const y0 = TY1 - Math.round(((k + 1) * (TY1 - TY0)) / 8), y1 = TY1 - Math.round((k * (TY1 - TY0)) / 8) - 1;
    p.box(TX, y0, TX + TW - 1, y1 - 1, mat(RUNG_COLS[k], 0.25));
  }
  p.box(TX + TW / 2 - 2, TY0, TX + TW / 2 + 1, TY1, mat('#f4f4ee', 0.3, '#6a6a72'));
  // the base and its pad
  p.box(TX - 12, TY1 + 4, TX + TW + 11, TY1 + 10, mat('#c8282c', 0.3, '#3a0a0a'));
  for (let x = TX - 9; x < TX + TW + 9; x += 5) p.px(x, TY1 + 7, hex('#ffe070'));
  // the bell's crown
  const bx = TX + TW / 2;
  p.box(bx - 9, TY0 - 8, bx + 8, TY0 - 5, mat('#d8b040', 0.35, '#3a2a0a'));
  strikerBg = p;
  return p;
}
export function drawStriker(p: Pix, go: StrikeGo | null, t: number): (v: View) => void {
  p.copy(strikerBack());
  const yOf = (m: number) => SY + (1 - m) * SH;
  // the marker, running up and down the strip
  let m = 0;
  if (go?.sw) m = go.sw.m;
  else if (go && !go.end) m = marker(t - go.at, go.ph);
  const my = Math.round(yOf(m));
  const white = mat('#ffffff', 0.2, '#120c1e');
  p.poly([[SX - 11, my - 4], [SX - 2, my], [SX - 11, my + 4]], white);
  p.poly([[SX + SW + 10, my - 4], [SX + SW + 1, my], [SX + SW + 10, my + 4]], white);
  p.rect(SX, my - 1, SX + SW - 1, my, hex('#ffffff')); p.rect(SX, my + 1, SX + SW - 1, my + 1, hex('#120c1e'));
  // the bell (rocking while it rings), the puck climbing
  const e = go?.sw ? t - go.sw.at : -1;
  const ph = go?.sw ? puckAt(go.sw.h, e) : 0;
  const ringing = !!go?.sw && go.sw.rung === RUNGS.length - 1 && e > 800 && e < 2600;
  const bx = TX + TW / 2, by = TY0 - 10, sway = ringing ? Math.round(Math.sin(t / 30) * 1.5) : 0;
  if (ringing) for (let r = 18; r > 8; r -= 3) p.fill((x, y) => Math.hypot(x - bx, y - by) < r, bx - r, by - r, bx + r, by + r, (x, y) => (((x + y) & 1) ? hex('#fff0a0', 70) : 0));
  p.poly([[bx - 2 + sway, by - 9], [bx + 2 + sway, by - 9], [bx + 4 + sway, by - 4], [bx + 8 + sway, by + 1], [bx - 8 + sway, by + 1], [bx - 4 + sway, by - 4]], mat('#e8c040', 0.35, '#4a3008'));
  p.rect(bx - 1 + sway, by + 2, bx + sway, by + 3, hex('#6a4a10'));
  const py = Math.round(TY1 - 4 - ph * (TY1 - TY0 - 6));
  p.box(bx - 6, py - 3, bx + 5, py + 3, mat(ph > 0.98 ? '#fff4b0' : '#e8c040', 0.35, '#3a2a08'));
  p.rect(bx - 5, py, bx + 4, py, hex('#d8282e'));
  return (v) => {
    for (let k = 0; k < 8; k++) {
      const yc = TY1 - ((k + 0.5) * (TY1 - TY0)) / 8;
      say(v, RUNGS[k], TX + TW + 10, yc, k === 7 ? 9 : 7, k === 7 ? '#ffd84a' : '#e8e0f0');
    }
    if (go?.sw) {
      const r = go.sw.rung;
      if (e > 300 + 500 * go.sw.h) {
        if (r === 7) { say(v, 'DING!', 194, 44, 11, '#ffd84a', 'center'); say(v, 'HE-MAN!', 194, 57, 11, '#ffd84a', 'center'); }
        else say(v, RUNGS[r], 194, 56, 10, r >= 5 ? '#8affa0' : '#f4f1e6', 'center');
        say(v, RUNG_TICKETS[r] ? `+${RUNG_TICKETS[r]} ticket${RUNG_TICKETS[r] === 1 ? '' : 's'}` : 'no tickets', 194, 71, 8, '#c8c0e0', 'center');
      }
    } else if (go && !go.end) {
      if (t - go.at < STRIKE.READY) say(v, 'Get ready…', 194, 56, 9, '#f4f1e6', 'center');
      else { say(v, 'Swing on', 194, 50, 9, '#f4f1e6', 'center'); say(v, 'the gold!', 194, 61, 9, '#ffd84a', 'center'); }
      say(v, 'click, or Space', 194, 74, 7, '#b8b0d0', 'center');
    }
  };
}

// ── balloon darts ──
export const DU = 25, DX0 = 41, DY0 = 22;
export const dpx = (x: number, y: number) => ({ x: DX0 + x * DU, y: DY0 + y * DU });
let dartsBg: Pix | null = null;
function dartsBack() {
  if (dartsBg) return dartsBg;
  const p = new Pix(VW, VH);
  // the booth's back wall: dark boards, then the cork board in its wooden frame
  for (let y = 0; y < VH; y++) for (let x = 0; x < VW; x++) {
    const b = Math.floor(x / 12), c = hex(['#2a1e26', '#30222c', '#281c24'][b % 3]);
    p.px(x, y, x % 12 === 0 ? hex('#160e14') : x % 12 === 1 ? tintC(c, 0.08) : hsh(x >> 1, y, 7) < 0.1 ? shadeC(c, 0.15) : c);
  }
  const b0 = dpx(-0.75, -0.8), b1 = dpx(DARTS.COLS - 0.25, DARTS.ROWS - 0.15);
  p.box(b0.x - 6, b0.y - 6, b1.x + 5, b1.y + 5, mat('#6a4428', 0.3, '#1a0e06'), { tex: 0.15, seed: 2 });
  for (let y = Math.round(b0.y); y <= Math.round(b1.y); y++) for (let x = Math.round(b0.x); x <= Math.round(b1.x); x++) {
    const n = hsh(x, y, 9), c = n < 0.2 ? hex('#a87a46') : n < 0.45 ? hex('#b88a52') : n < 0.8 ? hex('#c89a62') : n < 0.95 ? hex('#d8aa72') : hex('#8a6038');
    p.px(x, y, y === Math.round(b0.y) ? hex('#6a4428') : c);
  }
  // old dart holes peppering the cork
  for (let k = 0; k < 70; k++) p.px(b0.x + hsh(k, 3, 9) * (b1.x - b0.x), b0.y + hsh(k, 4, 9) * (b1.y - b0.y), hex('#5a3a20'));
  // the counter's edge along the bottom
  p.box(0, VH - 12, VW - 1, VH - 1, mat('#c8282c', 0.3, '#3a0a0a'));
  for (let x = 6; x < VW; x += 9) p.px(x, VH - 6, hex('#ffe070'));
  dartsBg = p;
  return p;
}
function drawDart(p: Pix, x: number, y: number, ang: number, len: number) {
  const dx = Math.cos(ang), dy = Math.sin(ang);
  const at = (u: number) => [x - dx * len * u, y - dy * len * u];
  for (let u = 0; u <= 1; u += 0.5 / len) {
    const [px, py] = at(u);
    p.px(px, py, u < 0.22 ? hex('#dfe3e8') : u < 0.62 ? hex('#d8282e') : hex('#ffd84a'));
    if (u > 0.7) { const s = (u - 0.7) * len * 0.6; p.px(px - dy * s, py + dx * s, hex('#ffd84a')); p.px(px + dy * s, py - dx * s, hex('#c8a020')); }
  }
}
export function drawDarts(p: Pix, st: Carnival, go: DartsGo | null, t: number, aim: { x: number; y: number } | null): (v: View) => void {
  p.copy(dartsBack());
  const pending = new Set<number>();
  if (go) for (const d of go.darts) if (d.hit >= 0 && t < d.at + DARTS.FLY) pending.add(d.hit);
  const R = DARTS.R * DU;
  st.popped.forEach((pop, i) => {
    const b = balloonAt(i), c = dpx(b.x, b.y);
    if (pop && !pending.has(i)) {                                   // torn rubber round the pin
      const col = hex(BALLOON_COLOURS[i % BALLOON_COLOURS.length]);
      for (let k = 0; k < 7; k++) { const a = k * 0.9 + i; p.px(c.x + Math.cos(a) * 4, c.y + Math.sin(a) * 3, shadeC(col, 0.3)); p.px(c.x + Math.cos(a) * 3, c.y + Math.sin(a) * 2, col); }
      p.px(c.x, c.y, hex('#c8ccd4'));
      return;
    }
    const gold = st.golds.includes(i);
    const col = gold ? '#ffcc22' : BALLOON_COLOURS[i % BALLOON_COLOURS.length];
    const bob = Math.round(Math.sin(t / 700 + i * 1.7) * 0.8);
    const cx = Math.round(c.x), cy = Math.round(c.y) + bob;
    p.line(cx, cy + R + 1, cx + 1, cy + R * 1.7, hex('#3a2a1a'));
    p.ball(cx, cy, R * 0.9, R * 1.05, mat(col, 0.3), { lo: 'rb' });
    p.poly([[cx - 2, cy + R + 2], [cx + 2, cy + R + 2], [cx, cy + R - 0.5]], mat(col, 0.2));
    p.px(cx - Math.round(R * 0.4), cy - Math.round(R * 0.5), hex('#ffffff')); p.px(cx - Math.round(R * 0.4) + 1, cy - Math.round(R * 0.5), tintC(hex(col), 0.6));
    p.px(cx - Math.round(R * 0.4), cy - Math.round(R * 0.5) + 1, tintC(hex(col), 0.5));
    if (gold) {                                                     // gold foil: a star on it, a glint going round
      const star = [[0, -4], [1, -1], [4, -1], [2, 1], [3, 4], [0, 2], [-3, 4], [-2, 1], [-4, -1], [-1, -1]];
      p.poly(star.map(([sx, sy]) => [cx + sx, cy + sy]), mat('#fff4b0', 0.2, '#b88a10'));
      const a = t / 300 + i; p.px(cx + Math.cos(a) * R * 0.8, cy + Math.sin(a) * R * 0.9, hex('#ffffff'));
    }
  });
  if (go) for (const d of go.darts) {
    const c = dpx(d.x, d.y), u = (t - d.at) / DARTS.FLY;
    if (u < 0) continue;
    if (u < 1) {
      const sx = VW / 2 + 20, sy = VH + 10;
      const x = sx + (c.x - sx) * u, y = sy + (c.y - sy) * u - Math.sin(u * Math.PI) * 18;
      drawDart(p, x, y, Math.atan2(c.y - sy, c.x - sx), 10 + (1 - u) * 12);
    } else drawDart(p, c.x, c.y, -Math.PI / 2 - 0.35, 9);
  }
  if (go && !go.end && go.darts.length < DARTS.THROWS && aim) {
    const w = wobble(t - go.at, go.ph), c = dpx(aim.x + w.x, aim.y + w.y), cx = Math.round(c.x), cy = Math.round(c.y);
    const dark = hex('#000000', 150), wh = hex('#ffffff');
    for (const [o, col] of [[1, dark], [0, wh]] as const) {
      p.fill((x, y) => { const d = Math.hypot(x - cx - o - 0.5 + 0.5, y - cy - o); return d > 5 && d < 6.4; }, cx - 8, cy - 8, cx + 9, cy + 9, () => col);
      p.rect(cx - 10 + o, cy + o, cx - 4 + o, cy + o, col); p.rect(cx + 4 + o, cy + o, cx + 10 + o, cy + o, col);
      p.rect(cx + o, cy - 10 + o, cx + o, cy - 4 + o, col); p.rect(cx + o, cy + 4 + o, cx + o, cy + 10 + o, col);
    }
    p.px(cx, cy, hex('#ff3a3a'));
    const q = dpx(aim.x, aim.y); p.px(q.x, q.y, hex('#ffffff', 110));
  }
  // the darts left in my hand, along the counter
  if (go && !go.end) for (let k = 0; k < DARTS.THROWS - go.darts.length; k++) drawDart(p, 14 + k * 9, VH - 4, -Math.PI / 2, 9);
  return (v) => {
    if (!go) return;
    if (go.end) say(v, go.pops ? `${go.pops} popped!` : 'No luck this time', 8, VH - 6, 8, '#f4f1e6');
    say(v, `${st.popped.filter((q) => !q).length} left on the wall`, VW - 8, VH - 6, 8, '#ffd84a', 'right');
  };
}

// ── the ring toss: the bottles seen from where the thrower stands, a little above the table ──
const RF = 84, RHZ = -24, RCAM = 3.8, RBACK = 1.0;
export function rproj(x: number, z: number, h = 0) { const k = RF / (z + RINGS.NEAR + RBACK); return { x: VW / 2 + (x - (RINGS.COLS - 1) / 2) * k, y: RHZ + (RCAM - h) * k, k }; }
export const RING_REST = { x: VW / 2, y: 112 };
let ringsBg: Pix | null = null, bottles: Pix | null = null;
function ringsBack() {
  if (ringsBg && bottles) return [ringsBg, bottles] as const;
  const p = new Pix(VW, VH);
  // the booth's back: green and cream stripes, the counter's shadow under them, the floor dark
  for (let y = 0; y < VH; y++) for (let x = 0; x < VW; x++) {
    let c: Col;
    if (y < 30) { const s = Math.floor(x / 12) % 2; c = s ? hex('#2e7a48') : hex('#e8e0cc'); if (x % 12 === 0) c = shadeC(c, 0.3); if (y > 26) c = shadeC(c, 0.45); }
    else c = (x + y) & 1 && y < 34 ? hex('#1a2a20') : hex(y < 70 ? '#16241a' : '#0e1610');
    p.px(x, y, c);
  }
  const c0 = rproj(-0.9, -0.7), c1 = rproj(RINGS.COLS - 0.1, -0.7), c2 = rproj(RINGS.COLS - 0.1, RINGS.ROWS - 0.3), c3 = rproj(-0.9, RINGS.ROWS - 0.3);
  const baize = mat('#2a6a3a', 0.25, '#0a1a0e');
  p.poly([[c0.x, c0.y], [c1.x, c1.y], [c2.x, c2.y], [c3.x, c3.y]], baize, { tex: 0.25, seed: 6, hi: 't', lo: 'b' });
  p.box(c0.x, c0.y + 1, c1.x, c0.y + 6, mat('#c89a5a', 0.3, '#3a2410'));            // the table's front edge, wood
  // the bottles, back row first, on their own sheet (rings that land on the table go between)
  const b = new Pix(VW, VH);
  for (let z = RINGS.ROWS - 1; z >= 0; z--) for (let x = 0; x < RINGS.COLS; x++) {
    const n = z * RINGS.COLS + x, at = bottleAt(n), q = rproj(at.x, z), k = q.k, gold = isGold(n);
    const w = 0.17 * k, h = 0.5 * k, nk = Math.max(1, 0.06 * k), nh = 0.18 * k;
    b.fill((px, py) => ((px - q.x - w * 0.5) / (w * 1.2)) ** 2 + ((py - q.y) / (w * 0.4)) ** 2 <= 1, q.x - w, q.y - 3, q.x + 2 * w, q.y + 3, () => hex('#000000', 90));
    const glass = mat('#eef0f2', 0.3, '#5a6470');
    b.solid((px, py) => (Math.abs(px - q.x) <= w && py >= q.y - h && py <= q.y) || (Math.abs(px - q.x) <= w * (1 - (q.y - h - py) / (nh * 0.6)) && py < q.y - h && py >= q.y - h - nh * 0.5)
      || (Math.abs(px - q.x) <= nk && py >= q.y - h - nh && py <= q.y), q.x - w, q.y - h - nh, q.x + w, q.y, glass);
    b.rect(q.x - w + 1, q.y - h * 0.58, q.x + w - 1, q.y - h * 0.44, gold ? hex('#e8a810') : hex('#d8282e'));
    if (gold) b.rect(q.x - w * 0.6, q.y - h * 0.56, q.x - w * 0.2, q.y - h * 0.56, hex('#fff4b0'));
    b.box(q.x - nk - 1, q.y - h - nh - 1, q.x + nk, q.y - h - nh + 1, mat(gold ? '#ffd84a' : '#c8ccd4', 0.3, '#3a3a40'));
    b.px(q.x - w + 1, q.y - h + 2, hex('#ffffff'));
  }
  ringsBg = p; bottles = b;
  return [p, b] as const;
}
const RING_COLS = ['#ffd84a', '#ff6a8a', '#6ad0ff'];
const ringCol = (r: Ring) => RING_COLS[(r.at / 7) % 3 | 0];
export function drawRings(p: Pix, go: RingsGo | null, t: number, drag: { x: number; y: number } | null): (v: View) => void {
  const [bg, bt] = ringsBack();
  p.copy(bg);
  const landed = go ? go.rings.filter((r) => t >= r.at + RINGS.FLY) : [];
  for (const r of landed) if (r.out === 'flat' || r.out === 'rim') {
    const off = r.out === 'rim' ? (r.x - bottleAt(r.b).x >= 0 ? 0.3 : -0.3) : 0, q = rproj(r.x + off, r.z);
    p.ring(q.x, q.y, q.k * 0.2, q.k * 0.2 * 0.32, Math.max(1.2, q.k * 0.06), mat(ringCol(r), 0.3));
  }
  p.put(bt, 0, 0);
  // a ringer stays round its bottle's neck, just over the shoulder (clear of the red label, where it used to vanish),
  // with a dark edge so it reads against the glass, and a glint as it drops on
  for (const r of landed) if (r.out === 'ringer') {
    const at = bottleAt(r.b), q = rproj(at.x, Math.floor(r.b / RINGS.COLS)), k = q.k;
    const cy = q.y - 0.5 * k - 0.05 * k, rx = Math.max(4, k * 0.2), ry = Math.max(1.8, rx * 0.4), th = Math.max(1.6, k * 0.07);
    p.ring(q.x, cy, rx + 1, ry + 1, th + 2, mat('#1a1010', 0.1));
    p.ring(q.x, cy, rx, ry, th, mat(ringCol(r), 0.35));
    const age = t - r.at - RINGS.FLY;
    if (age < 1000) for (let s = -3; s <= 3; s++) { p.px(q.x + rx + 2 + s, cy - ry - 2, hex('#ffffff', 220 - Math.abs(s) * 50)); p.px(q.x + rx + 2, cy - ry - 2 + s, hex('#ffffff', 220 - Math.abs(s) * 50)); }
  }
  const flying = go?.rings.find((r) => t >= r.at && t < r.at + RINGS.FLY);
  if (flying) {
    const u = (t - flying.at) / RINGS.FLY;
    const endH = flying.out === 'ringer' ? 0.32 : flying.out === 'off' ? -0.5 : 0;
    const zEnd = flying.out === 'off' ? flying.z + 0.8 * Math.sign(flying.z - 1.5 || 1) : flying.z;
    const z = -RINGS.NEAR + 0.2 + (zEnd + RINGS.NEAR - 0.2) * u, x = (RINGS.COLS - 1) / 2 + (flying.x - (RINGS.COLS - 1) / 2) * u;
    const h = 0.4 + (endH - 0.4) * u + 1.6 * Math.sin(u * Math.PI), q = rproj(x, z, h), rad = q.k * 0.2;
    p.ring(q.x, q.y, rad, rad * (0.3 + 0.5 * Math.abs(Math.sin(u * 9))), Math.max(1.4, rad * 0.3), mat(ringCol(flying), 0.3));
  }
  if (go && !go.end && go.rings.length < RINGS.THROWS && !flying) {
    const q = drag ?? RING_REST;
    if (drag) for (let s = 0; s <= 1; s += 0.08) if (Math.round(s * 12) % 2 === 0) p.px(RING_REST.x + (q.x - RING_REST.x) * s, RING_REST.y + (q.y - RING_REST.y) * s, hex('#ffffff', 70));
    p.ring(q.x, q.y, 9, 4, 2.4, mat(RING_COLS[go.rings.length % 3], 0.35));
  }
  // the rings still in my hand, by the counter
  if (go && !go.end) for (let k = 1; k < RINGS.THROWS - go.rings.length; k++) p.ring(12 + k * 12, VH - 8, 5, 2, 1.6, mat(RING_COLS[(go.rings.length + k) % 3], 0.35));
  return (v) => {
    for (const r of landed) if (r.out === 'rim' && t - r.at - RINGS.FLY < 900) { const q = rproj(r.x, r.z); say(v, 'clink!', q.x, q.y - 0.9 * q.k, 6, '#ffffff', 'center'); }
    for (const r of landed) if (r.out === 'ringer' && t - r.at - RINGS.FLY < 1600) { const q = rproj(bottleAt(r.b).x, Math.floor(r.b / RINGS.COLS)); say(v, 'RINGER!', q.x, q.y - 0.95 * q.k, 8, '#ffd84a', 'center'); }
    if (!go) return;
    if (go.end) say(v, go.ringers ? `${go.ringers} ringer${go.ringers === 1 ? '' : 's'}!` : 'All missed: they mostly do', 8, VH - 6, 8, '#f4f1e6');
    else if (!drag && !flying && go.rings.length === 0) say(v, 'drag the ring back, and let go', VW - 8, VH - 6, 7, '#b8c8b8', 'right');
  };
}
