// The mountain overlook's rules, shared by the page (./overlook.tsx) and the server (server/basement/overlook.ts): no
// DOM here.
//
// The cairn is scenery: a pile that stands on the brink, built here from a fixed seed (staticPile()) so every page
// draws the same one; it sways a little in the wind. The echo point: a shout rolls out over the valley and comes back.
// The marmots pop up by their rocks now and then.
export const ID = 'overlook';

export const BASE_CM = 70;            // the foundation's flat top, across
export const PX_PER_CM = 0.36;        // the pile, in the room's dots
export const ECHO_GAP = 8_000;        // one shout each this often
export const ECHO_MAX = 32;           // letters in a shout
export const ECHO_MS = 9_000;         // how long a shout and its echoes take to die away
export const ECHO_BACK = [1_500, 3_000, 4_600];   // the three echoes, after the shout
export const MARMOT_MS = 7_000;       // how long a marmot stays up
export const COLOURS = ['#c4a47a', '#ae7660', '#8c98ae', '#c8b070', '#a49282', '#dccca8'];   // the stones: sandstone, rust, slate, ochre, taupe, limestone (warmer and brighter than the wall behind)

export type Stone = { w: number; h: number; x: number; by: string; tint: number; seed: number };
export type Next = { w: number; h: number; tint: number; seed: number };
export type Echo = { id: number; by: string; name: string; text: string; at: number };
export type Marmot = { id: number; hole: number; at: number; until: number };
export type Look = { echoes: Echo[]; marmot: Marmot | null; wind: number; now: number };

/** Where the shouting is done (the scene's ECHO_STAND): within reach. */
export const atEcho = (x: number, y: number) => Number.isFinite(x) && Number.isFinite(y) && Math.hypot(x - 350, y - 176) < 40;

/** A little random from a seed (the same on every page). */
export function rng(seed: number) {
  let s = (Math.floor(seed) % 2147483646) + 1;
  if (s <= 0) s += 2147483646;
  return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646;
}

/** The stone that comes next, for the level it will go on (0: on the foundation): narrower the higher it is. */
export function nextStone(level: number, rnd: () => number = Math.random): Next {
  const w = Math.max(14, Math.round(30 + rnd() * 16 - level * 0.9));
  return { w, h: Math.round(5 + rnd() * 5), tint: Math.floor(rnd() * COLOURS.length), seed: Math.floor(rnd() * 1e9) };
}

export const topOf = (stones: Stone[]) => (stones.length ? stones[stones.length - 1] : { x: 0, w: BASE_CM, h: 0 });
export const heightCm = (stones: Stone[]) => stones.reduce((s, k) => s + k.h, 0);
/** How much of a stone's half-width the weight above it may come out to before it tips, at a level. */
export const grip = (level: number) => Math.max(0.6, 0.92 - level * 0.012);

/** The pile's balance: the worst stone (how near it is to giving: over 1 it gives), the lowest level that gives (-1
 *  if none does: it stands) and which way it goes there. Level k is the stones from k up, resting on stone k-1 (or
 *  the foundation). */
export function balance(stones: Stone[]) {
  let worst = 0, at = -1, dir = 1;
  let m = 0, mx = 0;
  for (let k = stones.length - 1; k >= 0; k--) {
    const s = stones[k], wt = s.w * s.h;
    m += wt; mx += wt * s.x;
    const com = mx / m;
    const under = k === 0 ? { x: 0, w: BASE_CM } : stones[k - 1];
    const r = Math.abs(com - under.x) / (under.w / 2 * grip(k));
    if (r > worst) worst = r;
    if (r > 1) { at = k; dir = com >= under.x ? 1 : -1; }
  }
  return { worst, at, dir };
}

/** The cairn as it stands, the same on every page: stones from a fixed seed, each a little off the one under it, and
 *  never a pile that could not stand. */
export function staticPile(n = 11): Stone[] {
  const r = rng(90_217);
  const out: Stone[] = [];
  for (let k = 0; k < n; k++) {
    const s = nextStone(k, r), under = topOf(out);
    const stone: Stone = { w: s.w, h: s.h, x: Math.round((under.x + (r() - 0.5) * under.w * 0.22) * 10) / 10, by: '', tint: s.tint, seed: s.seed };
    out.push(stone);
    if (balance(out).at >= 0) { out.pop(); out.push({ ...stone, x: under.x }); }
  }
  return out;
}

/** A shout as the server keeps it: no control characters, the spaces closed up, at most ECHO_MAX letters. */
export function cleanShout(v: unknown) {
  if (typeof v !== 'string') return '';
  // eslint-disable-next-line no-control-regex
  return v.replace(/\s+/g, ' ').replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e]/g, '').replace(/ +/g, ' ').trim().slice(0, ECHO_MAX);
}
