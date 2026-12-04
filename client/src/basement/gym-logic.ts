// The home gym's rules: the numbers the page (client/src/basement/gym.tsx) and the server (server/basement/gym.ts) share.
// No DOM here: the server imports it too.
//
// Three things to do, the server deciding every result on its own clock (the page says what was pressed and when):
//   the bench press: lie on the bench, pick a weight. Each rep the bar comes down to the chest and goes back up as a
//     marker runs the stroke; click at the bottom (the chest line) and at the top (the lockout line). The window either
//     side of each line is drawn round it, and it narrows rep by rep as you tire while the bar slows. A missed click is
//     a grinder (the next rep is slower and tighter); two in a row and the bar comes down on you, unless somebody at the
//     head of the bench spots you in time (one save a set). The reps at a weight give an estimated one-rep max.
//   the heavy bag: each round a combination is called (1 jab, 2 cross, 3 hook, 4 uppercut) and comes down the lanes in
//     time; land each punch on its beat. One longer and a little quicker each round, until one is missed.
//   the treadmill: left, right, left, right in time with the belt's beat; the pace creeps up. Hit the beats and you
//     hold your place on the belt; miss them and you drift back, until you go off the back.

export const ID = 'gym';

/** How far a page's reading of when something happened may be from the server's own: behind it (the press took a while
 *  to arrive) and ahead of it (its clock runs a little fast). Outside that, the server's own reading is used. */
export const LAG_BEHIND = 450, LAG_AHEAD = 60;
/** A finished go stays on show this long. */
export const SHOW_MS = 4000;

const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

// ── the bench press ──

export const W_MIN = 45, W_MAX = 405, W_STEP = 10;
/** At the top between reps, before the bar comes down again. */
export const PAUSE = 550;
/** Lying there with the bar in your hands before the first rep. */
export const LIFT_OFF = 1600;
/** How long the spotter has, once the bar starts down on you. */
export const SPOT_MS = 1100;
export const MAX_REPS = 30;

/** One rep: it starts down at s, touches the chest at s + d1, locks out at s + d1 + d2; w is the window either side of
 *  each of those (ms). b and t: the clicks at the bottom and the top (how far off, in ms, + late; null: missed). */
export type Rep = { k: number; s: number; d1: number; d2: number; w: number; b?: number | null; t?: number | null };
export type BenchSet = {
  by: string; name: string; weight: number; at: number;
  rep: Rep;
  /** good reps done, misses all told, misses in a row */
  reps: number; grinds: number; row: number;
  /** the bar coming down on them: when it started down, from where (0 to 1), and the spotter's save (who, when) */
  fail?: { at: number; from: number; by?: string; saved?: number };
  /** the spotter's one save this set, once used: who made it */
  saved?: string;
  end?: { at: number; how: 'rack' | 'pinned' | 'max' | 'left'; e1rm: number };
  /** the last click's verdict, for the page to show: 'good' | 'perfect' | 'early' | 'late' | 'miss' */
  said?: { at: number; what: string };
};
export const bottomOf = (r: Rep) => r.s + r.d1;
export const topOf = (r: Rep) => r.s + r.d1 + r.d2;
/** How heavy it is, 0 (the empty bar) to 1 (405). */
export const loadOf = (weight: number) => clamp((weight - W_MIN) / (W_MAX - W_MIN), 0, 1);
/** A rep's timing: k reps in, `slow` grinders in a row before it, `rnd` 0..1 (the server's). */
export function repParams(weight: number, k: number, slow: number, rnd: number, rnd2: number) {
  const l = loadOf(weight);
  const tired = 1 + 0.09 * k + 0.25 * slow;
  const d1 = Math.round((850 + 450 * l) * (0.9 + 0.3 * rnd) * (1 + 0.06 * k));
  const d2 = Math.round((750 + 950 * l) * (0.85 + 0.35 * rnd2) * tired);
  // (tuned by simulation, 2026-11-24: the weight that pays best depends on the hand. A steady one, about 20 ms off,
  // does best at 405; 30 ms, at about 365; 45 to 60 ms, at 315 to 365. Heavier than your hand can hold only pins you.)
  const w = Math.round(Math.max(20, (175 - 140 * l) * Math.pow(0.9, k) * Math.pow(0.82, slow)));
  return { d1, d2, w };
}
/** The most you may load: work up to it. 135 to start; after that 25 lb over your best estimated one-rep max (rounded
 *  down to a 10 lb step), so the board is climbed set by set and nobody's first go is 405 (which only ever paid). */
export const W_OPEN = 135;
export function benchCap(best: number) {
  const b = Number.isFinite(best) ? best : 0;
  return Math.min(W_MAX, Math.max(W_OPEN, W_MIN + Math.floor((b + 25 - W_MIN) / W_STEP) * W_STEP));
}
/** Where the bar is at time t: 0 locked out, 1 on the chest. */
export function barAt(set: BenchSet, t: number): number {
  const r = set.rep, f = set.fail;
  if (f) {
    // coming down on them; or, saved, the spotter hauls it back up before the next rep
    const down = f.from + (1 - f.from) * clamp((t - f.at) / SPOT_MS, 0, 1);
    if (f.saved == null) return down;
    if (t < r.s) { const at = f.from + (1 - f.from) * clamp((f.saved - f.at) / SPOT_MS, 0, 1); return at * clamp(1 - (t - f.saved) / 600, 0, 1); }
  }
  if (t <= r.s) return 0;
  const B = bottomOf(r), T = topOf(r);
  if (t <= B) return (t - r.s) / r.d1;
  if (t <= T) return 1 - (t - B) / r.d2;
  return 0;
}
/** The estimated one-rep max (Epley) for `reps` at `weight`. */
export function e1rm(weight: number, reps: number) {
  if (reps < 1) return 0;
  if (reps === 1) return weight;
  return Math.round(weight * (1 + reps / 30));
}
/** The plates on each side, biggest first (pounds). */
export const PLATES = [45, 25, 10, 5] as const;
export function platesOf(weight: number): number[] {
  let side = Math.max(0, (weight - 45) / 2);
  const out: number[] = [];
  for (const p of PLATES) while (side >= p - 1e-6 && out.length < 8) { out.push(p); side -= p; }
  return out;
}

// ── the heavy bag ──

export const PUNCHES = ['Jab', 'Cross', 'Hook', 'Uppercut'] as const;
/** Before the first punch of a round: the combination is called. */
export const CALL_MS = 1700;
/** Between one round's last punch and the next round's call. */
export const ROUND_GAP = 900;
export type Note = { k: number; t: number; hit?: number | null };
export type BagGo = {
  by: string; name: string; at: number;
  round: number; len: number; notes: Note[]; w: number;
  /** the longest combination landed this go */
  best: number;
  end?: { at: number; how: 'miss' | 'wrong' | 'early' | 'left' | 'quit'; len: number };
};
/** A round's combination: `r` from 1, starting at `at`, its punches drawn with `rnd` (the server's). */
export function makeRound(r: number, at: number, rnd: () => number): { notes: Note[]; w: number; len: number } {
  const len = r + 2;
  const beat = Math.max(290, 640 - 30 * (r - 1));
  const w = Math.round(Math.max(70, 150 - 7 * (r - 1)));
  const notes: Note[] = [];
  let t = at + CALL_MS;
  let prev = -1;
  for (let i = 0; i < len; i++) {
    // jabs come in pairs, a cross after a jab, hooks and uppercuts to finish: a combination a trainer would call
    let k: number;
    const u = rnd();
    if (i === 0) k = u < 0.7 ? 0 : 1;
    else if (prev === 0) k = u < 0.35 ? 0 : u < 0.8 ? 1 : 2;
    else if (prev === 1) k = u < 0.45 ? 2 : u < 0.7 ? 3 : 0;
    else k = u < 0.35 ? 0 : u < 0.6 ? 1 : u < 0.8 ? 3 : 2;
    if (i > 0) {
      // from the third round, now and then a quick pair or a held beat
      const v = rnd();
      const g = r >= 3 && v < 0.18 ? 0.6 : r >= 3 && v > 0.86 ? 1.5 : 1;
      t += Math.max(Math.round(beat * g), 2 * w + 60);
    }
    notes.push({ k, t });
    prev = k;
  }
  return { notes, w, len };
}
/** The trainer's call for a combination: "1, 1, 2, hook!" */
export function callOf(notes: Note[]) {
  return notes.map((n, i) => (i === notes.length - 1 ? PUNCHES[n.k].toLowerCase() : String(n.k + 1))).join(', ') + '!';
}

// ── the treadmill ──

/** The belt runs this long before the first beat. */
export const RUN_LEAD = 2200;
export const PACE0 = 4, PACE_UP = 0.075, PACE_MAX = 15;
/** The pace (mph) e ms after the first beat. */
export const paceAt = (e: number) => Math.min(PACE_MAX, PACE0 + PACE_UP * Math.max(0, e) / 1000);
/** The beat at a pace: a footfall every so many ms. */
export const beatMs = (mph: number) => 60000 / (96 + 9 * mph);
/** The window either side of each beat. */
/** The window either side of each beat, e ms after the first: a share of the beat, and, once the belt is at its top
 *  speed, tighter minute by minute (the legs going), so a steady hand cannot run for ever and the longest run is a
 *  test of the beat, not of patience: about a minute and a half at the top it is half what it was. */
export const TOP_MS = ((PACE_MAX - PACE0) / PACE_UP) * 1000;
export const stepWin = (mph: number, e = 0) => Math.round(beatMs(mph) * 0.3 * Math.max(0.25, 1 - Math.max(0, e - TOP_MS) / 180000));
const beatCache = new Map<number, number[]>();
/** The times of the beats of a run that started at `at`, up to n of them (each run's are worked out once). */
export function beats(at: number, n: number): number[] {
  let b = beatCache.get(at);
  if (!b) { b = [at + RUN_LEAD]; beatCache.set(at, b); if (beatCache.size > 20) beatCache.delete(beatCache.keys().next().value as number); }
  while (b.length <= n) {
    const last = b[b.length - 1];
    b.push(Math.round(last + beatMs(paceAt(last - at - RUN_LEAD))));
  }
  return b;
}
/** Miles run by e ms after the first beat. */
export function milesAt(e: number) {
  const s = Math.max(0, e) / 1000, up = (PACE_MAX - PACE0) / PACE_UP;
  if (s <= up) return (PACE0 * s + PACE_UP * s * s / 2) / 3600;
  return (PACE0 * up + PACE_UP * up * up / 2 + PACE_MAX * (s - up)) / 3600;
}
/** How a footfall moves you on the belt: on the beat with the right foot, forward a little; the wrong foot, or a beat
 *  missed, back a long way. */
export const STEP_GAIN = 0.05, WRONG_FOOT = 0.13, MISSED = 0.16, STUMBLE = 0.07;
export type Run = {
  by: string; name: string; at: number;
  /** where they are on the belt: 1 at the front, 0 off the back */
  p: number;
  /** the next beat not yet stepped on (0: the first, a left) */
  n: number;
  /** the last footfall's verdict, for the page */
  said?: { at: number; what: string };
  end?: { at: number; how: 'thrown' | 'off' | 'left'; miles: number; mph: number };
};

// ── what is kept for good ──

export type BenchRec = { name: string; e1rm: number; weight: number; reps: number; at: number };
export type BagRec = { name: string; len: number; at: number };
export type RunRec = { name: string; miles: number; best: number; at: number };
export type Boards = { bench: Record<string, BenchRec>; bag: Record<string, BagRec>; run: Record<string, RunRec> };
export const noBoards = (): Boards => ({ bench: {}, bag: {}, run: {} });

export type Gym = {
  now: number;
  bench: BenchSet | null; bag: BagGo | null; run: Run | null;
  boards: Boards;
  fan: boolean;
  /** the house records as they stand, worked out from the boards */
};

/** The best of each board: [uid, record] best first. */
export const topBench = (b: Boards) => Object.entries(b.bench).sort((x, y) => y[1].e1rm - x[1].e1rm || x[1].at - y[1].at);
export const topBag = (b: Boards) => Object.entries(b.bag).sort((x, y) => y[1].len - x[1].len || x[1].at - y[1].at);
/** The treadmill's board is the longest single run (how long you kept the beat as it sped up), not miles piled up by
 *  coming back often; the miles all told are kept beside it. */
export const topRun = (b: Boards) => Object.entries(b.run).sort((x, y) => y[1].best - x[1].best || x[1].at - y[1].at);

// ── the small things ──

/** What the bathroom scale says (one at random each time; said to you alone). */
export const SCALE = [
  'The scale reads: ONE AT A TIME, PLEASE.',
  'The scale reads 4 lbs. It has clearly given up.',
  'The scale reads: ERR. Step off and think about what you did.',
  'The scale reads 212 lbs. Mostly heart.',
  'The scale reads: "Lighter than yesterday" (it says that to everybody).',
  'The scale reads 3 bananas and a regret.',
  'The scale reads 999. Then 12. Then it goes dark.',
  'The scale reads: ARE YOU HOLDING A DUMBBELL?',
  'The scale reads 168.2 lbs. Plus the shoes. Plus the sandwich.',
  'The scale reads: MUSCLE IS DENSER THAN FAT. NICE TRY.',
  'The scale reads 1.21 jigawatts.',
  'The scale reads 147 lbs. Somebody has set it back ten.',
  'The scale reads: RECALCULATING...',
  'The scale reads one small horse.',
  'The scale reads 0. You are a ghost now.',
  'The scale reads your weight in pizzas: 41.',
  'The scale reads 200 lbs exactly. It is not sure either.',
  'The scale reads: BATTERY LOW. Same, scale. Same.',
  'The scale reads 180 lbs and asks how the leg day went.',
  'The scale reads: WEEKEND MODE. NUMBERS UNAVAILABLE.',
  'The scale reads 6 stone 4. It was made in England.',
  'The scale reads 73 kg and will not change to pounds.',
];
/** The posters on the walls, as a click reads them. */
export const POSTERS = [
  'A sunrise over a mountain: "PAIN IS JUST WEAKNESS LEAVING THE BODY." Somebody has added in pen: "and also my knees."',
  'A man flexing on a beach: "NO PAIN, NO GAIN." Underneath, smaller: "No gain, no pain? Have you considered that?"',
  'A cat hanging off a pull-up bar: "HANG IN THERE." The cat looks like it has been there since 1987.',
  'A barbell, sternly lit: "THE ONLY BAD WORKOUT IS THE ONE THAT DIDN\'T HAPPEN." Pencilled below: "Also the one with leg day."',
  'A runner at dawn: "SWEAT IS FAT CRYING." Under it, in marker: "my fat is very emotional."',
];
