// A person as the room draws them, for a scene's pixel-art close-up (2026-11-24: "an activity that shows a
// person ... should show the actual user, not another human, doing the game"). Their own sheet (sprites.ts sheetOf:
// the house's drawn characters, a guest's built one, the outfit they have on) is read once, and any frame of any row
// is handed back at the sheet's own 48-dot size, to be laid into a Pix at a whole-number scale. Also the colours the
// close-up needs to draw what the sheet has no frame for (an arm reaching up to a bar): their skin and their top.
//
// Page-only. Pictures load in the background: until one has, `frameOf` returns null and the close-up draws no one.
import { marksOf, rowIndex, sheetOf, SPRITE_UP } from '../sprites';
import type { SpriteRow } from '../sprites';
import { useStore } from '../store';
import type { Col, Pix } from './carnival-art';
import { hex } from './carnival-art';

/** One frame: w x h dots (0 where see-through), and the box round what is drawn in it. */
export type Frame = { w: number; h: number; d: Uint32Array; x0: number; y0: number; x1: number; y1: number };
export const CELL_W = 48, CELL_H = 48 + SPRITE_UP;

const sheets = new Map<string, HTMLImageElement | null>();
const frames = new Map<string, Frame | null>();
function sheet(url: string): HTMLImageElement | null {
  if (!sheets.has(url)) {
    sheets.set(url, null);
    const im = new Image();
    im.onload = () => { sheets.set(url, im); if (sheets.size > 16) sheets.delete(sheets.keys().next().value as string); };
    im.src = url;
  }
  return sheets.get(url) ?? null;
}
function cut(im: HTMLImageElement, row: number, col: number, flip: boolean): Frame | null {
  const z = im.width / (CELL_W * 8);
  const cv = document.createElement('canvas');
  cv.width = CELL_W; cv.height = CELL_H;
  const g = cv.getContext('2d', { willReadFrequently: true });
  if (!g) return null;
  g.imageSmoothingEnabled = false;
  g.drawImage(im, col * CELL_W * z, row * CELL_H * z, CELL_W * z, CELL_H * z, 0, 0, CELL_W, CELL_H);
  const a = g.getImageData(0, 0, CELL_W, CELL_H).data, d = new Uint32Array(CELL_W * CELL_H);
  let x0 = CELL_W, y0 = CELL_H, x1 = -1, y1 = -1;
  for (let y = 0; y < CELL_H; y++) for (let x = 0; x < CELL_W; x++) {
    const sx = flip ? CELL_W - 1 - x : x, i = (y * CELL_W + sx) * 4;
    if (a[i + 3] < 128) continue;
    d[y * CELL_W + x] = ((255 << 24) | (a[i + 2] << 16) | (a[i + 1] << 8) | a[i]) >>> 0;
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
  }
  if (x1 < 0) return null;
  return { w: CELL_W, h: CELL_H, d, x0, y0, x1, y1 };
}
type Who = Parameters<typeof sheetOf>[0];
const userOf = (uid: string) => useStore.getState().users[uid] as Who | undefined;

/** Frame `col` (0 to 7) of `row` of this person's own sheet, mirrored if `flip`; null until it has loaded. */
export function frameOf(uid: string, row: SpriteRow, col: number, flip = false): Frame | null {
  const u = userOf(uid);
  if (!u) return null;
  let url: string;
  try { url = sheetOf(u); } catch { return null; }
  const key = `${url}|${row}|${col & 7}|${flip ? 1 : 0}`;
  if (frames.has(key)) return frames.get(key)!;
  const im = sheet(url);
  if (!im) return null;
  let f: Frame | null = null;
  try { f = cut(im, rowIndex(row), col & 7, flip); } catch { f = null; }
  frames.set(key, f);
  if (frames.size > 160) frames.delete(frames.keys().next().value as string);
  return f;
}

/** Lays a frame into the picture at a whole-number scale, its cell's top left at (x, y). `dim` darkens it (0 to 1). */
export function blitFrame(p: Pix, f: Frame, x: number, y: number, scale = 2, dim = 0) {
  x = Math.round(x); y = Math.round(y);
  const k = 1 - dim;
  for (let fy = f.y0; fy <= f.y1; fy++) for (let fx = f.x0; fx <= f.x1; fx++) {
    let v = f.d[fy * f.w + fx];
    if (!v) continue;
    if (dim) v = ((255 << 24) | (Math.round(((v >>> 16) & 255) * k) << 16) | (Math.round(((v >>> 8) & 255) * k) << 8) | Math.round((v & 255) * k)) >>> 0;
    for (let j = 0; j < scale; j++) {
      const ty = y + fy * scale + j;
      if (ty < 0 || ty >= p.h) continue;
      for (let i = 0; i < scale; i++) {
        const tx = x + fx * scale + i;
        if (tx >= 0 && tx < p.w) p.d[ty * p.w + tx] = v;
      }
    }
  }
}

/** The colours a close-up draws a person's own arms in: their skin, and their top (read off the sheet's chest). */
export type Tones = { skin: Col; top: Col };
const tones = new Map<string, Tones>();
export function tonesOf(uid: string): Tones {
  const u = userOf(uid);
  let skin = hex('#e8b890');
  try { if (u) skin = hex(marksOf(u).skin); } catch { /* (the default) */ }
  const f = frameOf(uid, 'walk_down', 0);
  const key = `${uid}|${f ? 1 : 0}`;
  const had = tones.get(key);
  if (had) return had;
  let top = hex('#4a5a7a');
  if (f) {
    // the commonest colour across the chest, a little below the arms' tops
    const count = new Map<number, number>(), cy = f.y0 + Math.round((f.y1 - f.y0) * 0.55), cx = Math.round((f.x0 + f.x1) / 2);
    for (let y = cy - 2; y <= cy + 2; y++) for (let x = cx - 4; x <= cx + 4; x++) { const v = f.d[y * f.w + x]; if (v && v !== skin) count.set(v, (count.get(v) ?? 0) + 1); }
    let best = 0;
    for (const [v, n] of count) if (n > best) { best = n; top = v; }
  }
  const t = { skin, top };
  if (f) tones.set(key, t);
  return t;
}
