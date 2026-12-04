// The Japanese garden's rules, shared by the page (client/src/basement/garden.tsx) and the server
// (server/basement/garden.ts). No DOM here. Where things are comes from the layout (scripts/basement/garden.py writes
// it to garden.gen.ts); each side passes in what it needs.
//
// The sand: one dry garden everybody shares. Whoever has the rake drags across the gravel; the page sends the points of
// the stroke, the server clamps each into the sand and out of the rocks' way (so a line run at a rock curves round it),
// keeps it, and tells everybody. A stroke that goes right round a rock is a ring, and how round it is is measured.
//
// The koi: a dozen, each following its own loop through the water at its own pace, so a koi's place is a sum worked out
// from the clock alone and everybody sees the same fish in the same place.

export const ID = 'garden';

// ── the rake ──
/** Half the rake's width, in dots across: four teeth three dots apart. */
export const RAKE_HALF = 6;
export const TEETH = [-4.5, -1.5, 1.5, 4.5];
/** How close to a rock the rake can be drawn (beyond its radius), in ground dots. */
export const CLEAR = RAKE_HALF + 2;
/** Points in a stroke at most (a longer drag goes on as a new stroke), strokes kept at most (the oldest go). */
export const MAX_PTS = 160;
export const MAX_STROKES = 60;
/** A point closer than this to the last is not kept; one further than GAP is filled in toward. */
export const STEP = 3;
export const GAP = 8;
/** How long the rake stays with somebody who has stopped raking (ms). */
export const RAKE_IDLE_MS = 90_000;
/** The rocks' names, in the order the layout lists them. */
export const ROCK_NAMES = ['the great rock', 'the tall rock', 'the little rock', 'the flat rock'];

export type Rock = [number, number, number];                // foot middle x, y, radius (scene dots)
export type Sand = [number, number, number, number];         // x, y, width, height (scene dots)

/** A point of a stroke, from the sand's top-left corner: kept inside the sand and clear of every rock. A point that
 *  falls on a rock is moved off it square to the way the rake is going (dx, dy), to whichever side of the rock it is
 *  already on (or `side`, dead in line), so a line run straight at a rock bends round it; with no way given, straight out
 *  from the rock's middle. All in the ground's own proportions (a circle on the ground is k as tall as it is wide).
 *  Returns the point and, if it was moved, the side it went (for the next point to keep to). */
export function clampPt(x: number, y: number, sand: Sand, rocks: Rock[], k: number, dx = 0, dy = 0, side = 1): [number, number, number] {
  let px = Math.max(0, Math.min(sand[2] - 1, x)), py = Math.max(0, Math.min(sand[3] - 1, y));
  let went = 0;
  for (const [rx, ry, rr] of rocks) {
    const cx = rx - sand[0], cy = ry - sand[1];
    const vx = px - cx, vy = (py - cy) / k, d = Math.hypot(vx, vy), R = rr + CLEAR;
    if (d >= R) continue;
    const gx = dx, gy = dy / k, gl = Math.hypot(gx, gy);
    if (gl > 0.01) {
      let nx = -gy / gl, ny = gx / gl;
      const along = vx * nx + vy * ny;
      const s = Math.abs(along) > 0.5 ? Math.sign(along) : side || 1;
      nx *= s; ny *= s;
      const b = vx * nx + vy * ny, t = -b + Math.sqrt(Math.max(0, b * b - (d * d - R * R)));
      px = cx + vx + t * nx; py = cy + (vy + t * ny) * k;
      went = s;
    } else {
      const ux = d > 0.01 ? vx / d : 0, uy = d > 0.01 ? vy / d : -1;
      px = cx + ux * R; py = cy + uy * R * k;
    }
  }
  return [Math.round(Math.max(0, Math.min(sand[2] - 1, px))), Math.round(Math.max(0, Math.min(sand[3] - 1, py))), went];
}

export type Ring = { rock: number; r: number; round: number };
/** Whether a finished stroke (flat [x, y, ...] from the sand's corner) goes right round one of the rocks, and if so how
 *  round it is: 1 less the spread of its distance from the rock's middle over that distance (in ground dots). */
export function ringOf(pts: number[], sand: Sand, rocks: Rock[], k: number): Ring | null {
  const n = pts.length / 2;
  if (n < 12) return null;
  let found: Ring | null = null;
  rocks.forEach(([rx, ry, rr], i) => {
    const cx = rx - sand[0], cy = ry - sand[1];
    let sweep = 0, sum = 0, sum2 = 0, prev = NaN;
    for (let j = 0; j < n; j++) {
      const dx = pts[2 * j] - cx, dy = (pts[2 * j + 1] - cy) / k;
      const d = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
      sum += d; sum2 += d * d;
      if (!Number.isNaN(prev)) { let da = a - prev; while (da > Math.PI) da -= 2 * Math.PI; while (da < -Math.PI) da += 2 * Math.PI; sweep += da; }
      prev = a;
    }
    const mean = sum / n, sd = Math.sqrt(Math.max(0, sum2 / n - mean * mean));
    if (Math.abs(sweep) < Math.PI * 2 * 0.97 || Math.abs(sweep) > Math.PI * 2 * 1.4) return;
    if (mean < rr + CLEAR - 1 || mean > rr + 70) return;
    for (let j = 0; j < n; j++) {                            // (no wild loops out of it)
      const d = Math.hypot(pts[2 * j] - cx, (pts[2 * j + 1] - cy) / k);
      if (Math.abs(d - mean) > mean * 0.6) return;
    }
    const round = Math.max(0, Math.round((1 - sd / mean) * 1000) / 1000);
    if (!found || round > found.round) found = { rock: i, r: Math.round(mean), round };
  });
  return found;
}
export const pct = (round: number) => `${Math.floor(round * 100)}%`;

// ── the koi ──
export type Koi = { name: string; kind: string; len: number; lane: number; speed: number; phase: number };
/** The dozen. speed: dots a second along its loop; phase: where on it at time 0. */
export const KOI: Koi[] = [
  { name: 'Mochi', kind: 'kohaku', len: 16, lane: 0, speed: 9, phase: 0.0 },
  { name: 'Benjiro', kind: 'showa', len: 17, lane: 1, speed: 8, phase: 0.3 },
  { name: 'Hana', kind: 'tancho', len: 14, lane: 2, speed: 10, phase: 0.1 },
  { name: 'Old Taro', kind: 'chagoi', len: 19, lane: 4, speed: 6, phase: 0.6 },
  { name: 'Sumi', kind: 'bekko', len: 13, lane: 3, speed: 11, phase: 0.45 },
  { name: 'Kiku', kind: 'yamabuki', len: 15, lane: 5, speed: 9, phase: 0.2 },
  { name: 'Aoi', kind: 'asagi', len: 15, lane: 0, speed: 7, phase: 0.55 },
  { name: 'Riku', kind: 'sanke', len: 16, lane: 2, speed: 8, phase: 0.62 },
  { name: 'Yuki', kind: 'shiro', len: 13, lane: 1, speed: 10, phase: 0.78 },
  { name: 'Momo', kind: 'ochiba', len: 14, lane: 3, speed: 9, phase: 0.05 },
  { name: 'Kai', kind: 'shusui', len: 15, lane: 4, speed: 10, phase: 0.15 },
  { name: 'Pip', kind: 'kohaku', len: 11, lane: 5, speed: 12, phase: 0.7 },
];
export const KIND_SAYS: Record<string, string> = {
  kohaku: 'a kohaku, white with red', showa: 'a showa, black with red and white', tancho: 'a tancho, a red spot on her head', chagoi: 'a chagoi, the big friendly brown one',
  bekko: 'a bekko, white with black spots', yamabuki: 'a yamabuki, all yellow', asagi: 'an asagi, blue with an orange belly', sanke: 'a sanke, red and black on white',
  shiro: 'a shiro utsuri, black and white', ochiba: 'an ochiba, grey and russet', shusui: 'a shusui, blue with red sides',
};

export type Lane = { pts: number[]; cum: number[]; len: number };
/** A closed loop through its points (Catmull-Rom), sampled about a dot apart. */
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
/** Where koi k is on its loop at time t (ms, the server's clock), with a lazy weave from side to side. */
export function wander(k: number, t: number, lanes: Lane[]): [number, number] {
  const q = KOI[k], l = lanes[q.lane % lanes.length];
  const s = q.phase * l.len + (q.speed * t) / 1000;
  const [x, y] = along(l, s), [x2, y2] = along(l, s + 2);
  const dx = x2 - x, dy = y2 - y, d = Math.hypot(dx, dy) || 1;
  const w = 2.5 * Math.sin(t / 1900 + k * 1.7);
  return [x - (dy / d) * w, y + (dx / d) * w * 0.6];
}

/** Open water: a row's spans [y, x0, x1] by row. */
export type Water = Map<number, [number, number][]>;
export function water(spans: number[][]): Water {
  const m: Water = new Map();
  for (const [y, a, b] of spans) { const r = m.get(y) ?? []; r.push([a, b]); m.set(y, r); }
  return m;
}
export const wet = (w: Water, x: number, y: number) => !!w.get(Math.round(y))?.some(([a, b]) => x >= a && x <= b);
export type Stroke = { id: number; by: string; pts: number[]; ring?: Ring | null };
export type Best = { uid: string; name: string; round: number; rock: number; at: number };
export type Row = { name: string; rings: number };
/** What everybody is told (the strokes go separately: they are big; the page keeps its own copy). */
export type Garden = {
  holder: { uid: string; name: string } | null;
  level: boolean;
  rv: number;
  best: Best[];
  rows: Record<string, Row>;
  rings: { id: number; rock: number; r: number; by: string }[];
  bell: { at: number; by: string } | null;
  now: number;
  /** only in hello(): every stroke, oldest first */
  strokes?: Stroke[];
};
