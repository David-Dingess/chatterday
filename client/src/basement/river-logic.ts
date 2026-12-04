// The lazy river's numbers and rules, shared by the page (client/src/basement/river.tsx) and the server
// (server/basement/river.ts). No DOM here.
//
// The loop: the channel's centre line, written by scripts/basement/river.py into the layout (things.loop): a point every
// `step` dots, clockwise on the picture, each with its outward normal (away from the island), the channel's half-width
// there and its curvature. Where anything is on the river is said as s (how far along that line, from its start, not
// wrapped: a tube that has been round twice is at s + 2 * len) and u (across it: -1 the island's side, 1 the outer).
//
// Floating: lie back in a tube and let it ride. The current carries every tube round at CURRENT dots a second, each
// drifting slowly across the channel on its own; nobody paddles or steers (2026-11-24: "just let it ride"). The
// inside of a bend runs a little slower (flowAt); the waterfall soaks whoever drifts under it, and the bucket over the
// near stretch tips at wandering times and soaks whoever is under it while it pours. Laps are counted at the lap line by
// the beach. E (or a click on dry land) gets you out at the next steps.

export const ID = 'river';

export type Loop = { pts: number[][]; step: number; len: number };
/** How far a tube's middle can be from the centre line (u = 1). */
export const REACH = 8;
/** The current (dots a second). */
export const CURRENT = 16;
/** How fast a tube drifts across the channel (u a second). */
export const LANE_RATE = 0.35;
/** At most this many in the water (one tube each). */
export const TUBES = 10;
/** The bucket: it fills, leans, and tips; the time between tips wanders (BUCKET_MS on average, give or take
 *  BUCKET_JITTER, the same on every page: it is worked out from the tip's number), so a lap never falls into step with
 *  it. It pours for POUR_MS, and soaks whoever is within BUCKET_REACH along the channel of where it stands, all the
 *  time it pours. */
export const BUCKET_MS = 12_500;
export const BUCKET_JITTER = 1_500;
export const LEAN_MS = 3_000;
export const POUR_MS = 7_500;
export const BUCKET_REACH = 30;
/** How long a climb out of the river, up the steps to their top, takes. */
export const CLIMB_OUT_MS = 900;

/** How sharply the loop bends round s: the mean curvature over a stretch either side (so the flow changes smoothly). */
export function bendAt(L: Loop, s: number) {
  let t = 0;
  for (let d = -15; d <= 15; d += 3) t += Math.abs(curveAt(L, s + d));
  return t / 11;
}
/** The current where a tube is, as a share of CURRENT: a little slower on the inside of a sharp bend (an eddy), and
 *  slowed under the waterfall. */
export function flowAt(curve: number, u: number, underFall: boolean) {
  const bend = Math.min(1, Math.abs(curve) / 0.02);
  const eddy = Math.max(0, Math.min(1, (-u - 0.3) / 0.7)) * bend;
  return (1 - 0.3 * eddy) * (underFall ? 0.7 : 1);
}
/** Where the waterfall soaks you: from this far across (u) out to the outer wall. */
export const FALL_U = -0.28;

/** When tip number n of the bucket comes (the server's clock). */
const mix32 = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; h = Math.imul(h, 2246822519) >>> 0; return (h ^ (h >>> 13)) >>> 0; };
export const tipAt = (n: number) => n * BUCKET_MS + ((mix32(n + 17) % 1000) / 1000 - 0.5) * 2 * BUCKET_JITTER;
/** The tip that is pouring at t, or the next one to come (its number and time). */
export function tipNear(t: number) {
  let n = Math.floor(t / BUCKET_MS) - 1;
  while (tipAt(n) + POUR_MS <= t) n++;
  return { n, at: tipAt(n) };
}
/** The bucket just now: how full (0 to 1), how far it leans (0 to 1), whether it is pouring, and when it next tips. */
export function bucketAt(t: number) {
  const { n, at } = tipNear(t);
  if (t >= at) return { fill: 0, lean: 1 - (t - at) / POUR_MS, pour: true, n, next: at };
  const prev = tipAt(n - 1) + POUR_MS;
  if (t < at - LEAN_MS) return { fill: Math.max(0, Math.min(1, (t - prev) / Math.max(1, at - LEAN_MS - prev))), lean: 0, pour: false, n, next: at };
  return { fill: 1, lean: (t - (at - LEAN_MS)) / LEAN_MS, pour: false, n, next: at };
}

// ── the loop ──
const wrap = (s: number, len: number) => ((s % len) + len) % len;
/** The point at s along the loop, u across it (of REACH by default; `across` gives it in dots). */
export function atS(L: Loop, s: number, u = 0, across = REACH): [number, number] {
  const n = L.pts.length;
  const w = Number.isFinite(s) ? wrap(s, L.len) / L.step : 0;
  const i = Math.floor(w) % n, f = w - Math.floor(w);
  const a = L.pts[i], b = L.pts[(i + 1) % n];
  const nx = a[2] + (b[2] - a[2]) * f, ny = a[3] + (b[3] - a[3]) * f;
  return [a[0] + (b[0] - a[0]) * f + nx * u * across, a[1] + (b[1] - a[1]) * f + ny * u * across];
}
/** The way the current runs at s (a unit vector on the picture). */
export function dirAt(L: Loop, s: number): [number, number] {
  const n = L.pts.length;
  const i = Math.floor(wrap(s, L.len) / L.step) % n;
  const a = L.pts[i];
  return [-a[3], a[2]];                       // (the normal turned back: the island is on the right of the way it runs)
}
export const curveAt = (L: Loop, s: number) => L.pts[Math.floor(wrap(s, L.len) / L.step) % L.pts.length][5];
export const halfAt = (L: Loop, s: number) => L.pts[Math.floor(wrap(s, L.len) / L.step) % L.pts.length][4];
/** How far on from a to b going round (0 to len). */
export const ahead = (L: Loop, a: number, b: number) => wrap(b - a, L.len);
/** Whether s (wrapped) is within [s0, s1] along the loop. */
export const within = (L: Loop, s: number, s0: number, s1: number) => ahead(L, s0, s) <= ahead(L, s0, s1);

// ── what the server sends ──
/** A float: which tube, its laps so far, where it is getting out (an index into things.steps, once asked). */
export type Float = { tube: number; laps: number; exit: number | null; since: number };
/** Somebody climbing out: from where in the water, to the top of which steps, starting when. */
export type Out = { uid: string; at: number; from: [number, number]; land: [number, number] };
export type River = {
  now: number;
  floats: Record<string, Float>;
  outs: Out[];
};
