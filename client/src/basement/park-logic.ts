// The park's rules, shared by the page (client/src/basement/park.tsx) and the server (server/basement/park.ts). No DOM
// here. Where things are comes from the layout (scripts/basement/park.py writes it to park.gen.ts); each side passes in
// what it needs.
//
// The wind: one wind over the whole park, worked out from the clock alone (so the server and every page agree on it to
// the moment): a steady breeze that wanders, gusts that come up out of nowhere and die, lulls when it all but stops.
//
// The ducks: each paddles its own loop through the pond from the clock, so everybody sees the same ducks in the same
// places. The swan comes now and then (the server says when).
//
// (2026-11-24, the polish list: the kites, the ducks' bread, the fountain's coins, the slide, the bandstand's note,
// the swan's feeders, the seesaw and the roundabout are scenery now; the swings swing by themselves, with no kick.)

export const ID = 'park';

// ── a little noise, from the clock ──
const hash = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const smooth = (u: number) => u * u * (3 - 2 * u);
/** Value noise in [-1, 1] with cells `cell` ms long. */
function vnoise(t: number, cell: number, seed: number) {
  const k = Math.floor(t / cell), u = smooth(t / cell - k);
  const a = hash(k * 1.37 + seed) * 2 - 1, b = hash((k + 1) * 1.37 + seed) * 2 - 1;
  return a + (b - a) * u;
}

// ── the wind ──
/** Gusts and lulls are decided a cell at a time. */
export const GUST_CELL = 6000;
/** How hard the wind blows at time t (the server's clock, ms): about 0.5 on a fair day, up to 1.3 in a gust, down to
 *  0.05 in a lull. */
export function wind(t: number): number {
  let w = 0.5 + 0.13 * vnoise(t, 14_000, 3) + 0.05 * vnoise(t, 2300, 7) + 0.025 * Math.sin(t / 310);
  // this cell's event and the last one's (an event can run over the end of its cell)
  for (const k of [Math.floor(t / GUST_CELL) - 1, Math.floor(t / GUST_CELL)]) {
    const h = hash(k * 3.1 + 11), start = k * GUST_CELL + hash(k * 5.3 + 2) * 2000;
    const len = 2200 + hash(k * 7.7 + 4) * 2600, u = (t - start) / len;
    if (u < 0 || u > 1) continue;
    const shape = u < 0.25 ? smooth(u / 0.25) : u > 0.7 ? smooth((1 - u) / 0.3) : 1;
    if (h < 0.3) w += shape * (0.35 + hash(k * 9.1 + 6) * 0.45);           // a gust
    else if (h < 0.5) w -= shape * (0.3 + hash(k * 2.3 + 8) * 0.18);        // a lull
  }
  return Math.max(0.05, Math.min(1.3, w));
}
/** In words, for the flag's title. */
export const windSays = (w: number) => (w > 0.95 ? 'gusting hard' : w > 0.72 ? 'a gust' : w > 0.38 ? 'a steady breeze' : w > 0.2 ? 'dropping' : 'almost still');

// ── the kites' stand ──
/** The kites on their stand: each one's two colours. */
export const KITE_COLS = [['#e8343a', '#f6d21c'], ['#2f62d8', '#f4f1e6'], ['#3aa84a', '#f2c230'], ['#a83ad8', '#f06aa8']];

// ── the swings ──
/** A swing's period (ms: the same high or low, as a pendulum's), and how far it goes (radians) with somebody on it: a
 *  steady, easy swing, nobody kicking. */
export const SWING_P = 2600;
export const SWING_AMP = 0.42;
/** The swing's angle at t (radians, + toward us), each swing a little out of step with the others. */
export const swingAt = (i: number, t: number) => SWING_AMP * Math.sin((2 * Math.PI * t) / SWING_P + i * 1.9);

// ── the ducks ──
export type Duck = { name: string; kind: 'drake' | 'hen' | 'white' | 'swan'; lane: number; speed: number; phase: number; swan?: boolean };
export const DUCKS: Duck[] = [
  { name: 'Gerald', kind: 'drake', lane: 0, speed: 7, phase: 0 },
  { name: 'Mabel', kind: 'hen', lane: 0, speed: 7, phase: 0.06 },
  { name: 'Reginald', kind: 'drake', lane: 1, speed: 6, phase: 0.4 },
  { name: 'Dot', kind: 'hen', lane: 2, speed: 8, phase: 0.2 },
  { name: 'Puddles', kind: 'white', lane: 3, speed: 6, phase: 0.55 },
  { name: 'Clive', kind: 'drake', lane: 2, speed: 8, phase: 0.7 },
  { name: 'Agnes', kind: 'hen', lane: 3, speed: 6, phase: 0.1 },
  { name: 'Biscuit', kind: 'white', lane: 1, speed: 6, phase: 0.85 },
  { name: 'The swan', kind: 'swan', lane: 0, speed: 5, phase: 0.5, swan: true },
];
export const SWAN = DUCKS.length - 1;
/** The hen the ducklings follow, in the spring. */
export const MOTHER = 1;
export const DUCKLINGS = 5;
/** The swan stays this long when it comes (ms). */
export const SWAN_UP = 70_000;

export type Lane = { pts: number[]; cum: number[]; len: number };
export function lane(way: number[][]): Lane {
  const pts: number[] = [], cum: number[] = [];
  const n = way.length;
  for (let i = 0; i < n; i++) {
    const p0 = way[(i - 1 + n) % n], p1 = way[i], p2 = way[(i + 1) % n], p3 = way[(i + 2) % n];
    const steps = Math.max(4, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1])));
    for (let s = 0; s < steps; s++) {
      const t = s / steps, t2 = t * t, t3 = t2 * t;
      const f = (a: number, b: number, c: number, d: number) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
      pts.push(f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1]));
    }
  }
  let L = 0;
  for (let i = 0; i < pts.length / 2; i++) {
    cum.push(L);
    const j = (i + 1) % (pts.length / 2);
    L += Math.hypot(pts[2 * j] - pts[2 * i], pts[2 * j + 1] - pts[2 * i + 1]);
  }
  return { pts, cum, len: L };
}
function along(l: Lane, s: number): [number, number] {
  s = ((s % l.len) + l.len) % l.len;
  let lo = 0, hi = l.cum.length - 1;
  while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (l.cum[mid] <= s) lo = mid; else hi = mid - 1; }
  const j = (lo + 1) % l.cum.length, seg = (j ? l.cum[j] : l.len) - l.cum[lo] || 1, t = (s - l.cum[lo]) / seg;
  return [l.pts[2 * lo] + (l.pts[2 * j] - l.pts[2 * lo]) * t, l.pts[2 * lo + 1] + (l.pts[2 * j + 1] - l.pts[2 * lo + 1]) * t];
}
/** Where duck k is on its loop at time t, with a lazy weave and now and then a pause (dabbling). */
export function paddle(k: number, t: number, lanes: Lane[]): [number, number] {
  const q = DUCKS[k], l = lanes[q.lane % lanes.length];
  const s = q.phase * l.len + (q.speed * t) / 1000 - 6 * Math.max(0, Math.sin(t / 7000 + k * 2)) ** 3;
  const [x, y] = along(l, s), [x2, y2] = along(l, s + 2);
  const dx = x2 - x, dy = y2 - y, d = Math.hypot(dx, dy) || 1;
  const w = 3 * Math.sin(t / 2300 + k * 1.9);
  return [x - (dy / d) * w, y + (dx / d) * w * 0.6];
}

/** What everybody is told: when the swan is on the pond. */
export type Park = {
  swan: { from: number; until: number } | null;
  now: number;
};
