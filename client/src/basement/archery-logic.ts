// The archery range's rules and numbers, the same on the page (./archery.tsx) and the server (server/basement/archery.ts):
// the targets, how the sight sways while you hold at full draw, the wind, where an arrow lands and what it scores, and
// the shape of the state the server sends. No DOM here.
//
// Everything is measured as an angle from the archer's eye, in milliradians (mrad: at 10 m, 1 mrad is 1 cm), across
// (x, + to the right) and down (y, + downwards) from the middle of the target. A target's rings are its size over its
// distance, so the far face looks smaller; the sway is an angle too, so it costs more at distance; and the wind drifts
// an arrow further the further it flies.

export const ID = 'archery';
export const LANES = 4;
export const ARROWS = 3;                 // arrows an end
export const ENDS = 10;                  // ends a round

export type Kind = 'face' | 'plates' | 'deer' | 'apple';
/** The targets a lane can shoot at: the three faces down its own lane (r: the face's radius, mrad), then the novelty
 *  targets down the left (shot at from any lane). m: metres away; v: how far the large view reaches either side of the
 *  middle (mrad): it zooms in on the far targets, as a sight's scope would, leaving room to hold off for the wind.
 *  (The faces get smaller with distance, 12, 9 and 7.5: with 11.5 at 30 m a decent archer scored the same there as at
 *  18 m, about 28 an end; now about 28.7 at 18 m, 27.3 at 30 m and 25 at 50 m, and a perfect end at 30 m comes about one
 *  end in seventeen, not one in seven.) */
export const TARGETS: { key: string; name: string; m: number; kind: Kind; r: number; v: number }[] = [
  { key: 'far', name: 'Far', m: 50, kind: 'face', r: 7.5, v: 20 },
  { key: 'mid', name: 'Middle', m: 30, kind: 'face', r: 9, v: 25 },
  { key: 'near', name: 'Near', m: 18, kind: 'face', r: 12, v: 34 },          // (the small 40 cm face, as indoors)
  { key: 'plates', name: 'Plates', m: 25, kind: 'plates', r: 0, v: 36 },
  { key: 'deer', name: 'Deer', m: 22, kind: 'deer', r: 0, v: 36 },
  { key: 'apple', name: 'Apple', m: 30, kind: 'apple', r: 0, v: 22 },
];
export const isFace = (t: number) => TARGETS[t]?.kind === 'face';

/** The plates: five in a row (x, mrad), each this big. */
export const PLATE_X = [-18, -9, 0, 9, 18];
export const PLATE_R = 3.2;
/** The deer: its body (an oval), the vital rings behind its shoulder (10 inside the inner ring, 8 inside the outer),
 *  its head. */
export const DEER = { body: { x: 1, y: 2, rx: 20, ry: 8.5 }, vital: { x: -8, y: 2, r1: 2.4, r2: 4.8 }, head: { x: -21, y: -9, r: 3.6 }, neck: { x: -15, y: -3, rx: 4, ry: 6 } };
/** The scarecrow, well down the range at 30 m (the wind counts there): the apple on his head (small: a steady hold and
 *  the right hold-off, or it is his head or the woods), his head, his shirt and arms. CROW_K: his size at 30 m against
 *  the numbers he was first drawn to (CROW_AT, at 15 m), for the view to draw him by. */
export const CROW_K = 15 / 30;
export const CROW_AT = { head: { x: 0, y: 2.5, r: 4.6 }, body: { x0: -6.5, x1: 6.5, y0: 7, y1: 34 }, arms: { x0: -19, x1: 19, y0: 8, y1: 12.5 } };
export const CROW = {
  apple: { x: 0, y: CROW_AT.head.y * CROW_K - CROW_AT.head.r * CROW_K - 0.55, r: 0.6 },
  head: { x: 0, y: CROW_AT.head.y * CROW_K, r: CROW_AT.head.r * CROW_K },
  body: { x0: CROW_AT.body.x0 * CROW_K, x1: CROW_AT.body.x1 * CROW_K, y0: CROW_AT.body.y0 * CROW_K, y1: CROW_AT.body.y1 * CROW_K },
  arms: { x0: CROW_AT.arms.x0 * CROW_K, x1: CROW_AT.arms.x1 * CROW_K, y0: CROW_AT.arms.y0 * CROW_K, y1: CROW_AT.arms.y1 * CROW_K },
};

/** The large view's height over its width. */
export const VIEW_ASPECT = 0.65;
/** Where you may aim (mrad either way from the middle): a little past the view's widest. */
export const AIM_MAX = 44;
/** How far the aim may move once the bow is drawn (mrad, either way from where it was when the draw began): small
 *  corrections at full draw, not a new aim. */
export const AIM_DRIFT = 5;

// ── the sway ──
/** A seeded run of numbers, 0 to 1. */
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** One arrow's hold, from the seed the server gave: how it sways, when it is steadiest (best, ms after the draw began)
 *  and how steady then (amin, mrad), how quickly the arm tires after that. */
export type Hold = { f: number[]; p: number[]; best: number; amin: number; tire: number; lift: number };
export function hold(seed: number): Hold {
  const r = rng(seed);
  return {
    f: [0.55 + r() * 0.3, 1.25 + r() * 0.55, 0.45 + r() * 0.3, 1.05 + r() * 0.5, 6.2 + r() * 1.6, 7.1 + r() * 1.4],
    p: [r(), r(), r(), r(), r(), r(), r()].map((v) => v * Math.PI * 2),
    best: Math.round(1700 + r() * 900),
    amin: 1.2 + r() * 0.8,
    tire: 1.0 + r() * 0.35,
    lift: 26 + r() * 8,
  };
}
/** Raising the bow and coming to anchor takes this long (the sight rises up onto the target). */
export const RAISE_MS = 700;
/** Held this long past its steadiest, nobody can hold any longer: the arrow is let down (not shot). */
export const HOLD_PAST = 5200;
/** How far the sight wanders either way t ms after the draw began (mrad): wide as the bow comes up, settling to its
 *  steadiest, then wider and wider as the arm tires. */
export function amp(h: Hold, t: number) {
  if (t <= RAISE_MS) return 9;
  if (t < h.best) { const u = (h.best - t) / (h.best - RAISE_MS); return h.amin + (9 - h.amin) * u ** 1.5; }
  return h.amin + h.tire * ((t - h.best) / 1000) ** 1.7;
}
/** Where the sight is, t ms after the draw began, from where it is aimed (mrad): the sway (two slow swings across and
 *  two up and down, and a tremor), and, while the bow comes up, rising from below. */
export function sway(h: Hold, t: number): { x: number; y: number; a: number } {
  const a = amp(h, t), s = t / 1000, TAU = Math.PI * 2, f = h.f, p = h.p;
  const x = a * (0.62 * Math.sin(TAU * f[0] * s + p[0]) + 0.38 * Math.sin(TAU * f[1] * s + p[1]) + 0.09 * Math.sin(TAU * f[4] * s + p[4]));
  let y = a * (0.6 * Math.sin(TAU * f[2] * s + p[2]) + 0.4 * Math.sin(TAU * f[3] * s + p[3]) + 0.09 * Math.sin(TAU * f[5] * s + p[5]));
  if (t < RAISE_MS) { const u = 1 - t / RAISE_MS; y += h.lift * u * u; }
  return { x, y, a };
}

// ── the wind ──
// It holds steady for a spell (WIND_SPELL), then eases over WIND_EASE to the next spell's, which is never far from it:
// it changes rarely and gently, swinging round from one side to the other only over many minutes (2026-11-24:
// the flags were never still). A function of the server's clock, the same for everybody: the server lands arrows by it,
// the flags (one loop each for the four ranges, windRange) and the view's flag and its mph show it.
export const WIND_SPELL = 240_000, WIND_EASE = 20_000;
/** The wind through spell n: a slow swing (round from one side to the other over an hour or two), and a little of its
 *  own. */
function spellWind(n: number) {
  const h = Math.sin(n * 12.9898 + 4.1) * 43758.5453, r = h - Math.floor(h);
  const v = 0.62 * Math.sin(n * 0.16 + 0.7) + 0.28 * Math.sin(n * 0.07 + 2.1) + 0.07 * (r * 2 - 1);
  return Math.max(-0.95, Math.min(0.95, v));
}
/** The wind across the range at server time T (ms): -1 (blowing hard to the left) to 1 (hard to the right). */
export function wind(T: number) {
  const n = Math.floor(T / WIND_SPELL), into = T - n * WIND_SPELL, v = spellWind(n);
  if (into >= WIND_EASE) return v;
  const u = into / WIND_EASE, e = u * u * (3 - 2 * u), was = spellWind(n - 1);
  return was + (v - was) * e;
}
/** The wind's ranges: calm, light, fresh, strong (the flags' loops, the rows of flag.png), and where each begins. */
export const WIND_NAMES = ['calm', 'light', 'fresh', 'strong'];
const WIND_FROM = [0.12, 0.4, 0.7];
export const windRange = (w: number) => WIND_FROM.filter((x) => Math.abs(w) >= x).length;
/** How long each frame of each range's loop is shown (ms): calm, a slow lift and fall; strong, a quick flutter. */
export const FLAG_MS = [520, 300, 200, 130];
/** The wind's speed for showing (mph). */
export const mph = (w: number) => Math.round(Math.abs(w) * 14);
/** How far the wind moves an arrow, per unit of wind, per metre of flight (mrad). */
export const WIND_K = 0.22;
export const drift = (w: number, m: number) => w * WIND_K * m;
/** How long an arrow is in the air (ms). */
export const flightMs = (m: number) => 60 + m * 14;

// ── scoring ──
export type Out = 'face' | 'miss' | 'plate' | 'vital' | 'body' | 'head' | 'apple' | 'crowhead' | 'crow';
/** An arrow: where it landed (mrad from the middle), its score, an X (the inner gold), when it landed (server ms), what it
 *  hit; for the plates, which one; a Robin Hood (into an arrow already in the gold). */
export type Arrow = { x: number; y: number; s: number; xx?: boolean; at: number; out: Out; plate?: number; rh?: boolean; tgt: number };
export function score(tgt: number, x: number, y: number): { s: number; xx: boolean; out: Out; plate?: number } {
  const T = TARGETS[tgt];
  if (T.kind === 'face') {
    const d = Math.hypot(x, y) / T.r;
    if (d >= 1) return { s: 0, xx: false, out: 'miss' };
    return { s: 10 - Math.floor(d * 10), xx: d < 0.05, out: 'face' };
  }
  if (T.kind === 'plates') {
    const k = PLATE_X.findIndex((px) => Math.hypot(x - px, y) <= PLATE_R);
    return k >= 0 ? { s: 1, xx: false, out: 'plate', plate: k } : { s: 0, xx: false, out: 'miss' };
  }
  if (T.kind === 'deer') {
    const v = DEER.vital, b = DEER.body, hd = DEER.head, nk = DEER.neck;
    const dv = Math.hypot(x - v.x, y - v.y);
    if (dv <= v.r1) return { s: 10, xx: true, out: 'vital' };
    if (dv <= v.r2) return { s: 8, xx: false, out: 'vital' };
    if (((x - b.x) / b.rx) ** 2 + ((y - b.y) / b.ry) ** 2 <= 1 || ((x - nk.x) / nk.rx) ** 2 + ((y - nk.y) / nk.ry) ** 2 <= 1) return { s: 5, xx: false, out: 'body' };
    if (Math.hypot(x - hd.x, y - hd.y) <= hd.r) return { s: 2, xx: false, out: 'head' };
    return { s: 0, xx: false, out: 'miss' };
  }
  const c = CROW;
  if (Math.hypot(x - c.apple.x, y - c.apple.y) <= c.apple.r) return { s: 10, xx: true, out: 'apple' };
  if (Math.hypot(x - c.head.x, y - c.head.y) <= c.head.r) return { s: 0, xx: false, out: 'crowhead' };
  if ((x >= c.body.x0 && x <= c.body.x1 && y >= c.body.y0 && y <= c.body.y1) || (x >= c.arms.x0 && x <= c.arms.x1 && y >= c.arms.y0 && y <= c.arms.y1)) return { s: 0, xx: false, out: 'crow' };
  return { s: 0, xx: false, out: 'miss' };
}
/** An arrow this close (mrad, at its distance: about the width of a shaft) to one already in the gold splits it. */
export const robinR = (m: number) => 7 / m;
/** What is said of a shot. */
export const WORD: Record<Out, string> = { face: '', miss: 'Miss', plate: 'Clang!', vital: 'In the vitals!', body: 'Body shot', head: 'Head shot', apple: 'THE APPLE!', crowhead: 'Ouch! Right in his head', crow: 'You shot the scarecrow' };
export const ringName = (a: Arrow) => (a.out === 'miss' ? 'M' : a.xx && a.out === 'face' ? 'X' : String(a.s));

// ── the state ──
/** A lane: who has it, which target, the seed of the arrow coming (its hold), when the draw began (server ms, 0 when not
 *  drawing), the arrows standing in the target (this end), the ends shot so far this round and their Xs, when the end
 *  was scored (the arrows are pulled a while after), the last novelty shot. */
export type Lane = { id: number; by: string; tgt: number; seed: number; draw: number; aim0?: number[]; arrows: Arrow[]; ends: number[]; xs: number; scored?: number; shot?: Arrow; at: number;
  /** a round just finished: its total, out of 300, and when (shown in the view for a few seconds) */
  done?: { sum: number; at: number; best: boolean } };
/** What is kept of each person: ends and arrows shot, tens and Xs ("bullseyes"), their best end (score, Xs, when, which
 *  face), their best ten-end round at each distance (and when), plates rung, apples, deer, scarecrows, Robin Hoods. */
export type Card = { name: string; ends: number; arrows: number; tens: number; xs: number; best: number; bestX: number; bestAt: number; bestTgt: number;
  /** the best end at each distance (far, middle, near), its Xs, and when */
  endBest: number[]; endX: number[]; endAt: number[];
  rounds: number[]; roundAt: number[]; plates: number; apples: number; deer: number; crows: number; robin: number };
export type Archery = { lanes: (Lane | null)[]; cards: Record<string, Card>; last: string; lastAt: number; now: number };

export const newCard = (name: string): Card => ({ name, ends: 0, arrows: 0, tens: 0, xs: 0, best: 0, bestX: 0, bestAt: 0, bestTgt: 0, endBest: [0, 0, 0], endX: [0, 0, 0], endAt: [0, 0, 0], rounds: [0, 0, 0], roundAt: [0, 0, 0], plates: 0, apples: 0, deer: 0, crows: 0, robin: 0 });
export const endTotal = (as: Arrow[]) => as.reduce((s, a) => s + a.s, 0);

/** Everybody's records, for the chalkboard: best end at each distance (a 30 at 18 m is not a 30 at 50 m), best round at each distance, most bullseyes, apples. */
export function leaders(cards: Record<string, Card>) {
  const all = Object.entries(cards);
  const end = [0, 1, 2].map((k) => all.filter(([, c]) => c.endBest?.[k] > 0).sort((a, b) => b[1].endBest[k] - a[1].endBest[k] || b[1].endX[k] - a[1].endX[k] || a[1].endAt[k] - b[1].endAt[k]));
  const round = [0, 1, 2].map((k) => all.filter(([, c]) => c.rounds[k] > 0).sort((a, b) => b[1].rounds[k] - a[1].rounds[k] || a[1].roundAt[k] - b[1].roundAt[k]));
  const bulls = all.filter(([, c]) => c.tens > 0).sort((a, b) => b[1].tens - a[1].tens || b[1].xs - a[1].xs);
  const apples = all.filter(([, c]) => c.apples > 0).sort((a, b) => b[1].apples - a[1].apples);
  return { end, round, bulls, apples };
}
