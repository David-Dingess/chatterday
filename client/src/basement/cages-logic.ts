// The batting cages' rules and numbers, the same on the page (./cages.tsx) and the server (server/basement/cages.ts):
// the four cages' speeds, when a round's pitches come, how a swing is judged, and the shape of the state the server sends.
// No DOM here.

export const ID = 'cages';

/** The four cages, left to right. ms: how long a pitch takes from the arm to the plate; vary: how much that changes from
 *  pitch to pitch (a fraction, either way); lob: how high it arcs (dots over the straight line); knuckle: how far it
 *  wobbles from side to side; win: how forgiving the timing is (a slow ball is easier to read); pts: what a home run off
 *  it scores toward a round's points (the record), so the quick machines are worth stepping up to. */
export const CAGES = [
  { name: 'Slow pitch', board: 'SLOW PITCH', ms: 1250, vary: 0.06, lob: 34, knuckle: 0, win: 1.25, pts: 1 },
  { name: '50 knuckleball', board: '50 KNUCKLE', ms: 880, vary: 0.11, lob: 6, knuckle: 4, win: 1.1, pts: 2 },
  { name: '70 MPH', board: '70 MPH', ms: 640, vary: 0.07, lob: 3, knuckle: 0, win: 1, pts: 3 },
  { name: '90 MPH', board: '90 MPH', ms: 500, vary: 0.06, lob: 2, knuckle: 0, win: 0.88, pts: 4 },
] as const;

/** Pitches in a round. */
export const PITCHES = 10;
/** From the round starting to the first pitch leaving the arm (ms). */
export const LEAD_MS = 3200;
/** Between one pitch leaving the arm and the next, on average; each is a little sooner or later than that. */
export const EVERY_MS = 4200;
export const EVERY_VARY = 500;
/** The arm winds up for this long before it lets go. */
export const WIND_MS = 1500;
/** From the click to the bat being in the zone: a swing takes time. */
export const BAT_MS = 90;
/** How long after its last pitch a round is summed up, and how long the summing up stays on show. */
export const AFTER_MS = 2200;
export const SHOW_MS = 9000;
/** A pitch nobody swings at is taken this long after it reaches the plate. */
export const TAKE_MS = 420;

export type Out = 'whiff' | 'take' | 'tip' | 'foul' | 'grounder' | 'liner' | 'fly' | 'homer';
/** What counts as a hit (ten of these in a round is a perfect round). */
export const HIT: Record<Out, boolean> = { whiff: false, take: false, tip: false, foul: false, grounder: true, liner: true, fly: true, homer: true };
/** What counts as a barrel, square on the sweet spot: a run of these is a streak. (A run of any hits was there for the
 *  taking at the slow cage, where nearly any swing near the ball touches it: a run went on as long as you cared to
 *  click, and the record went to whoever stood there longest.) */
export const SOLID: Record<Out, boolean> = { whiff: false, take: false, tip: false, foul: false, grounder: false, liner: true, fly: false, homer: true };
export const WORD: Record<Out, string> = { whiff: 'Whiff!', take: 'Strike', tip: 'Foul tip', foul: 'Foul', grounder: 'Grounder', liner: 'Line drive!', fly: 'Fly ball', homer: 'HOME RUN!' };

/** One pitch: when it leaves the arm (server clock), how long it takes to the plate, how high it comes in (-1 low to 1
 *  high), where its wobble starts; and once it is over, the swing (sw: ms after `at` the click was), how far off the
 *  timing was (e: ms, - early, + late), what came of it, which way it went (dir: degrees, - pulled to the left, + pushed to
 *  the right) and how far up the cage (d: 0 to 1, 1 the back net). */
export type Pitch = { at: number; ms: number; hi: number; wob: number; sw?: number; e?: number; out?: Out; dir?: number; d?: number; done?: number };
/** A round in one cage: who, when it began, its pitches, the home runs, points (a home run scores the cage's pts) and
 *  hits so far, the run of barrels going (carried over from their last round in this cage), the best run in it; `end`
 *  once it is summed up; `tok` if a token paid. */
export type Round = { id: number; by: string; cage: number; t0: number; p: Pitch[]; hr: number; pts?: number; hits: number; run: number; best: number; end?: number; tok?: boolean };
/** What is kept of each person: home runs at each speed, the most home runs in a round, the most points in a round (and
 *  when), the longest run of barrels, rounds, perfect rounds (ten hits in ten), swings and hits, and tokens in their
 *  pocket. (`pts` is new: a card from before it has its best round's home runs, at a point each, as its best.) */
export type Card = { name: string; hr: number[]; round: number; roundAt: number; pts?: number; run: number; runAt: number; rounds: number; perfect: number; swings: number; hits: number; tokens: number };
export const ptsOf = (c: Card) => c.pts ?? c.round;
export type Cages = { rounds: (Round | null)[]; cards: Record<string, Card>; last: string; lastAt: number; now: number };

/** The round's pitches: when each leaves the arm and how it comes, picked at random within the cage's limits. */
export function makePitches(cage: number, t0: number, rand: () => number = Math.random): Pitch[] {
  const c = CAGES[cage], out: Pitch[] = [];
  let at = t0 + LEAD_MS;
  for (let k = 0; k < PITCHES; k++) {
    out.push({ at: Math.round(at), ms: Math.round(c.ms * (1 + (rand() * 2 - 1) * c.vary)), hi: Math.round((rand() * 2 - 1) * 100) / 100, wob: Math.round(rand() * 628) / 100 });
    at += EVERY_MS + (rand() * 2 - 1) * EVERY_VARY;
  }
  return out;
}

/** How a swing came out, from how far off its timing was (e, ms: the bat in the zone less the ball at the plate). Bang
 *  on: a home run off the sign at the back; a little off: a line drive, a fly ball, a grounder; further off, early or
 *  late: a foul into the side net, a tip back into the pad; further still, a whiff. The edges between are a little
 *  blurred (rand), so a swing on the line can go either way. Early pulls it to the left, late pushes it to the right. */
export function judge(e: number, cage: number, rand: () => number = Math.random): { out: Out; dir: number; d: number } {
  const f = CAGES[cage].win;
  const a = Math.abs(e) / f + (rand() - 0.5) * 6;
  const side = e < 0 ? -1 : 1;
  const spray = Math.max(-34, Math.min(34, (e / f) * 0.7)) + (rand() - 0.5) * 8;
  const r2 = (n: number) => Math.round(n * 100) / 100;
  if (a <= 17) return { out: 'homer', dir: Math.round(spray * 0.5), d: 1 };
  if (a <= 34) return { out: 'liner', dir: Math.round(spray), d: r2(0.62 + rand() * 0.3) };
  if (a <= 52) return { out: 'fly', dir: Math.round(spray), d: r2(0.45 + rand() * 0.4) };
  if (a <= 76) return { out: 'grounder', dir: Math.round(spray * 1.1), d: r2(0.3 + rand() * 0.35) };
  if (a <= 104) return { out: 'foul', dir: side * Math.round(58 + rand() * 18), d: r2(0.15 + rand() * 0.2) };
  if (a <= 130) return { out: 'tip', dir: Math.round((rand() - 0.5) * 30), d: 0 };
  return { out: 'whiff', dir: 0, d: 0 };
}

/** The pitch a round is on just now (the first not yet over), or -1 when they are all over. */
export function current(r: Round): number {
  for (let k = 0; k < r.p.length; k++) if (!r.p[k].out) return k;
  return -1;
}

/** A blank card. */
export const newCard = (name: string): Card => ({ name, hr: [0, 0, 0, 0], round: 0, roundAt: 0, run: 0, runAt: 0, rounds: 0, perfect: 0, swings: 0, hits: 0, tokens: 0 });

/** Everybody's records, for the scoreboard: the most points in a round, the longest runs of barrels, career home runs
 *  (all speeds, and at one speed). */
export function leaders(cards: Record<string, Card>) {
  const all = Object.entries(cards);
  const round = all.filter(([, c]) => ptsOf(c) > 0).sort((a, b) => ptsOf(b[1]) - ptsOf(a[1]) || a[1].roundAt - b[1].roundAt);
  const run = all.filter(([, c]) => c.run > 0).sort((a, b) => b[1].run - a[1].run || a[1].runAt - b[1].runAt);
  const career = all.map(([id, c]) => [id, c, c.hr.reduce((s, n) => s + n, 0)] as const).filter((x) => x[2] > 0).sort((a, b) => b[2] - a[2]);
  const speed = CAGES.map((_, k) => all.filter(([, c]) => c.hr[k] > 0).sort((a, b) => b[1].hr[k] - a[1].hr[k]));
  return { round, run, career, speed };
}
