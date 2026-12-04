// The boardwalk arcade's rules and numbers, the same on the page (./arcade.tsx) and the server
// (server/basement/arcade.ts): skee-ball, the claw machine, air hockey, and the shape of the state the server sends.
// No DOM here.

export const ID = 'arcade';

const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

// ── skee-ball ──
// Three lanes side by side, one player at each. Nine balls a game. The player drags the ball back and lets go: how far
// back is how hard (power, 0 to 1), the way it is pulled is the line (pulled to the left, it rolls to the right). The
// server adds an unsteady hand to both, rolls it up the lane (off the side rails if it is sent that way), and works out
// where it lands on the target: too soft and it rolls back down (nothing); hard enough, it hops off the ramp and lands
// as high up the target as it was hard, and drops into whatever ring it lands in; too hard, it hits the net over the
// top and drops into the 10. A ball landing on a ring's lip can rattle either way.
export const LANES = 3;
export const SKEE = {
  BALLS: 9,
  /** ms from the release to the ball dropping into its hole: up the lane, the hop, the drop */
  ROLL: 900, HOP: 380, DROP: 420,
  /** the smallest pull taken as a roll (the page's close-up units of 0 to 1) */
  MIN: 0.08,
  /** the unsteady hand: power, and line (radians) */
  SP: 0.04, SA: 0.021,
  /** the most a line may be pulled to either side (radians) */
  AMAX: 0.42,
  /** below this power it never makes the ramp; at P_TOP it lands at the very top of the target */
  P_RAMP: 0.3, P_TOP: 0.96,
  /** the lane's length in lane widths (the line's drift), and the power lost each time it comes off a side rail */
  LEN: 2.3, BANK: 0.05,
  /** how near a ring's edge the ball must be to rattle across it */
  LIP: 0.014,
  /** a lane nobody has rolled at for this long is put away; a finished game stays on show this long */
  IDLE: 45_000, SHOW: 6000,
};
/** The target, in its own units: across it -0.5 (left) to 0.5, up it 0 (the bottom lip) to 1 (the top). The rings are
 *  round C: the 40 is the hole in the middle, then the 30, 20 and 10 round it; the 50 is a hole above, the 100s two
 *  small holes in the top corners. */
export const SKEE_C = { x: 0, y: 0.42 };
export const SKEE_RINGS = [{ pts: 40, r: 0.072 }, { pts: 30, r: 0.17 }, { pts: 20, r: 0.265 }, { pts: 10, r: 0.37 }];
export const SKEE_HOLES = [{ pts: 50, x: 0, y: 0.79, r: 0.066 }, { pts: 100, x: -0.375, y: 0.9, r: 0.054 }, { pts: 100, x: 0.375, y: 0.9, r: 0.054 }];
export type SkeeKind = 'short' | 'net' | 'hole' | 'ring' | 'side';
/** One ball: the pull (px, py), the power and line it went with, where it met the target (x across, y up), what it
 *  scored, how, and when it was let go (server clock). */
export type SkeeBall = { px: number; py: number; p: number; a: number; x: number; y: number; pts: number; kind: SkeeKind; at: number };
export type SkeeGo = { id: number; lane: number; by: string; at: number; balls: SkeeBall[]; score: number; end?: number; tix?: number; best?: boolean };

/** The power and line of a pull (the page's close-up units: px across, py down; dragged back from the ball). */
export function pullOf(px: number, py: number): { p: number; a: number } {
  const d = Math.hypot(px, py);
  return { p: clamp(d, 0, 1), a: clamp(Math.atan2(-px, Math.max(0.05, py)), -SKEE.AMAX, SKEE.AMAX) };
}
/** Where a ball sent with power p and line a meets the target, and what it scores. `lip` is a 0..1 the server picks for
 *  a ball on a ring's edge (which way it rattles). */
export function skeeOf(p: number, a: number, lip = 0.5): { x: number; y: number; pts: number; kind: SkeeKind } {
  // up the lane: its line drifts it across, off the rails if it gets there (each costing some power)
  let x = Math.tan(a) * SKEE.LEN, pw = p;
  const R = 0.46;
  for (let k = 0; k < 4 && Math.abs(x) > R; k++) { x = Math.sign(x) * (2 * R) - x; pw -= SKEE.BANK; }
  x = clamp(x, -R, R);
  if (pw < SKEE.P_RAMP) return { x, y: -0.1, pts: 0, kind: 'short' };
  const y = (pw - SKEE.P_RAMP) / (SKEE.P_TOP - SKEE.P_RAMP);
  if (y > 1.02) return { x, y: 1.06, pts: 10, kind: 'net' };
  for (const h of SKEE_HOLES) {
    const d = Math.hypot(x - h.x, y - h.y);
    if (d <= h.r - SKEE.LIP || (d <= h.r + SKEE.LIP && lip < 0.5)) return { x, y, pts: h.pts, kind: 'hole' };
  }
  const d = Math.hypot(x - SKEE_C.x, y - SKEE_C.y);
  for (const r of SKEE_RINGS) {
    if (d <= r.r - SKEE.LIP || (d <= r.r + SKEE.LIP && lip < 0.5)) return { x, y, pts: r.pts, kind: 'ring' };
  }
  return { x, y, pts: 10, kind: 'side' };          // (on the slope outside the rings: it rolls down into the 10)
}
/** Tickets for a finished game of skee-ball. */
export const skeeTickets = (score: number) => Math.floor(score / 30) + (score >= 450 ? 15 : score >= 300 ? 5 : 0);
/** When a ball is done (dropped into its hole, or rolled back) and the next may go. */
export const skeeDone = (b: SkeeBall) => b.at + SKEE.ROLL + (b.kind === 'short' ? 300 : SKEE.HOP + SKEE.DROP);

// ── the claw ──
// The box seen from the front: x 0 (left) to 1, y 0 (the glass at the front) to 1 (the back). The claw starts over the
// chute in the front left corner. Hold and it travels right; let go and it stops. Hold again and it travels back; let
// go and it drops by itself (it drops anyway if left too long). Whether it grips depends on how well it is centred on a
// prize (and how heavy that is); a grip can still slip on the way up, as they do. The server decides it all as the claw
// is let go, and the pages play it out by the clock.
export const CLAW = {
  /** box units a second, either way */
  SPEED: 0.3,
  HOME: { x: 0.09, y: 0.1 },
  /** to press the first time; between the first let-go and the second press; the longest a press is kept on */
  WAIT1: 12_000, WAIT2: 8000, HOLD_MAX: 6000,
  /** how near the claw's middle must be to a prize's to touch it */
  REACH: 0.085,
  /** the sway in where it really comes down */
  SWAY: 0.012,
  /** the drop: down, closing, up, over to the chute, letting go */
  DOWN: 1300, CLOSE: 550, UP: 1300, BACK: 1500, OPEN: 600,
  /** a go over stays on show this long; a pile with fewer than LOW in it is topped up to FULL */
  SHOW: 2500, LOW: 7, FULL: 15,
};
export const CLAW_END = CLAW.DOWN + CLAW.CLOSE + CLAW.UP + CLAW.BACK + CLAW.OPEN;
/** The plush in the machine: name, colours (body, its shade, a detail), how heavy (harder to lift), how rare (the
 *  chance in a hundred of one being put in when the pile is topped up). */
export const PLUSH = [
  { id: 'bear', name: 'Teddy bear', col: ['#b87a44', '#7a4a22', '#f0d8b0'], w: 0.1, rare: 0 },
  { id: 'bunny', name: 'Pink bunny', col: ['#f2a8c8', '#c86a92', '#ffffff'], w: 0.05, rare: 0 },
  { id: 'frog', name: 'Frog', col: ['#5ac84a', '#2e8a2a', '#f4f4ee'], w: 0, rare: 0 },
  { id: 'duck', name: 'Duckling', col: ['#ffd84a', '#d8a020', '#f08a2a'], w: 0, rare: 0 },
  { id: 'whale', name: 'Blue whale', col: ['#4a8ae0', '#2a5aa8', '#d8ecff'], w: 0.08, rare: 0 },
  { id: 'alien', name: 'Little green alien', col: ['#8ae86a', '#4aa83a', '#1c1c22'], w: 0, rare: 0 },
  { id: 'octo', name: 'Purple octopus', col: ['#a86ae0', '#6a3aa8', '#ffd8f0'], w: 0.05, rare: 0 },
  { id: 'cat', name: 'Space cat', col: ['#2a2a3a', '#14141e', '#6ad0ff'], w: 0.12, rare: 6 },
  { id: 'unicorn', name: 'Rainbow unicorn', col: ['#fff6fa', '#d8c0e0', '#ff6ab0'], w: 0.16, rare: 4 },
  { id: 'gold', name: 'Golden duck', col: ['#ffcc22', '#b88a10', '#fff4b0'], w: 0.22, rare: 2 },
] as const;
export type PlushId = (typeof PLUSH)[number]['id'];
export const isRare = (k: number) => (PLUSH[k]?.rare ?? 0) > 0;
/** One prize in the pile: which plush (index into PLUSH), where (box units), lying which way. */
export type Pile = { k: number; x: number; y: number; r: number };
export type ClawRes = { kind: 'miss' | 'slip' | 'win'; i: number; x: number; y: number; slip: number; nx: number; ny: number };
/** A go at the claw: begun at `at`; the first press and let-go (server clock) and where it stopped across; the second
 *  likewise and where it stopped back; when it dropped, and what came of it. */
export type ClawGo = { id: number; by: string; at: number; p1?: number; x?: number; p2?: number; y?: number; drop?: number; res?: ClawRes; end?: number };
/** Where the claw is (box units, and how far down: 0 up, 1 at the prizes; open: 0 shut, 1 wide) at server time t. */
export function clawAt(g: ClawGo | null, t: number): { x: number; y: number; z: number; open: number; carry: boolean } {
  const H = CLAW.HOME;
  if (!g) return { x: H.x, y: H.y, z: 0, open: 0.6, carry: false };
  const x = g.x ?? (g.p1 ? clamp(H.x + (CLAW.SPEED * (t - g.p1)) / 1000, H.x, 0.96) : H.x);
  if (g.x == null) return { x, y: H.y, z: 0, open: 0.6, carry: false };
  const y = g.y ?? (g.p2 ? clamp(H.y + (CLAW.SPEED * (t - g.p2)) / 1000, H.y, 0.95) : H.y);
  if (g.drop == null || g.y == null || !g.res) return { x, y, z: 0, open: 0.6, carry: false };
  const fx = g.res.x, fy = g.res.y;
  let e = t - g.drop;
  if (e < 0) return { x, y, z: 0, open: 0.6, carry: false };
  if (e < CLAW.DOWN) return { x: fx, y: fy, z: e / CLAW.DOWN, open: 0.6 + 0.4 * (e / CLAW.DOWN), carry: false };
  e -= CLAW.DOWN;
  const got = g.res.kind !== 'miss';
  if (e < CLAW.CLOSE) return { x: fx, y: fy, z: 1, open: 1 - (e / CLAW.CLOSE) * (got ? 0.7 : 1), carry: false };
  e -= CLAW.CLOSE;
  const holding = (u: number) => g.res!.kind === 'win' || (g.res!.kind === 'slip' && u < g.res!.slip);
  if (e < CLAW.UP) { const u = e / CLAW.UP; return { x: fx, y: fy, z: 1 - u, open: got && holding(u) ? 0.3 : got ? 0.45 : 0, carry: got && holding(u) }; }
  e -= CLAW.UP;
  const win = g.res.kind === 'win';
  if (e < CLAW.BACK) { const u = e / CLAW.BACK, s = u * u * (3 - 2 * u); return { x: fx + (H.x - fx) * s, y: fy + (H.y - fy) * s, z: 0, open: win ? 0.3 : 0, carry: win }; }
  e -= CLAW.BACK;
  if (e < CLAW.OPEN) return { x: H.x, y: H.y, z: 0, open: (e / CLAW.OPEN) * 0.6 + (win ? 0.3 : 0) * (1 - e / CLAW.OPEN), carry: win && e < CLAW.OPEN * 0.3 };
  return { x: H.x, y: H.y, z: 0, open: 0.6, carry: false };
}
/** What comes of the claw coming down at (x, y) on this pile, with r() a source of 0..1 and n() of the normal
 *  distribution: missing everything, gripping and slipping (when, on the way up, and where it falls), or a win. */
export function clawOutcome(pile: Pile[], x: number, y: number, r: () => number, n: () => number): ClawRes {
  let i = -1, best = CLAW.REACH;
  for (let k = 0; k < pile.length; k++) { const d = Math.hypot(pile[k].x - x, pile[k].y - y); if (d < best) { best = d; i = k; } }
  if (i < 0) return { kind: 'miss', i: -1, x, y, slip: 0, nx: 0, ny: 0 };
  const c = 1 - best / CLAW.REACH, w = PLUSH[pile[i].k]?.w ?? 0;
  const hold = c * 1.05 - w + n() * 0.16;
  const weak = r() < 0.2;                                   // (some goes the claw is just weak, as they are)
  if (hold > 0.48 && !weak) return { kind: 'win', i, x, y, slip: 1, nx: 0, ny: 0 };
  if (hold < 0.08 && c < 0.3) return { kind: 'miss', i: -1, x, y, slip: 0, nx: 0, ny: 0 };
  const a = r() * Math.PI * 2, s = 0.03 + r() * 0.05;
  return { kind: 'slip', i, x, y, slip: 0.15 + r() * 0.7, nx: clamp(pile[i].x + Math.cos(a) * s, 0.26, 0.93), ny: clamp(pile[i].y + Math.sin(a) * s, 0.24, 0.92) };
}
/** A new prize for the pile: mostly the everyday ones, now and then a rare one. Never in the chute's corner. */
export function newPlush(r: () => number): Pile {
  let k = Math.floor(r() * 7);
  const roll = r() * 100;
  let acc = 0;
  for (let j = 7; j < PLUSH.length; j++) { acc += PLUSH[j].rare; if (roll < acc) { k = j; break; } }
  let x = 0, y = 0;
  for (let t = 0; t < 20; t++) { x = 0.28 + r() * 0.66; y = 0.22 + r() * 0.7; if (!(x < 0.3 && y < 0.3)) break; }
  return { k, x: Math.round(x * 1000) / 1000, y: Math.round(y * 1000) / 1000, r: Math.round((r() * 2 - 1) * 100) / 100 };
}

// ── air hockey ──
// The table, in its own units: 2 long (x, the left player's end at 0), 1 wide (y). The goals are slots in each end.
// Each player's mallet keeps to their own half; the server runs the puck (and the house's mallet, for somebody playing
// alone), first to seven.
export const HK = {
  W: 2, H: 1, PR: 0.042, MR: 0.068, GOAL: 0.42,
  TO: 7,
  /** the server's step (ms) and how often it tells everybody where the puck is */
  TICK: 25, SEND: 70,
  /** the puck's top speed, how much it keeps each second on the air, what it keeps off a rail */
  MAXV: 2.7, AIR: 0.72, RAIL: 0.88,
  /** a mallet's top speed (a player's; the house's) */
  MSPD: 6, HSPD: 1.5,
  /** how far ahead a player's last reported move is carried (s) */
  LEAD: 0.12,
  /** a match counting in; a pause after a goal; a match with nobody moving is given up after IDLE */
  COUNT: 3000, AFTER: 1400, IDLE: 45_000,
  /** a match over stays on show; waiting alone at the table is given up after WAIT */
  SHOW: 6000, WAIT: 120_000,
  /** tickets: a win against a friend, against the house, each goal */
  WIN: 10, HOUSE: 5, GOAL_PAY: 1,
};
export type HkPhase = 'wait' | 'count' | 'play' | 'goal' | 'done';
/** The match: who is at each end ('' nobody; HOUSE the house), the score, what is going on and since when (server
 *  clock), the puck [x, y, vx, vy], the mallets [[x, y], [x, y]], who scored last, who won. */
export const HOUSE = '@house';
export type Hockey = { id: number; sides: [string, string]; score: [number, number]; phase: HkPhase; at: number; puck: number[]; mal: number[][]; last?: number; win?: number; seen: number };
export const hkHome = (side: number) => [side ? HK.W - 0.2 : 0.2, HK.H / 2];
/** Keeps a mallet to its own half of the table. */
export function hkClamp(side: number, x: number, y: number): [number, number] {
  const lo = side ? HK.W / 2 + HK.MR : HK.MR, hi = side ? HK.W - HK.MR : HK.W / 2 - HK.MR;
  return [clamp(x, lo, hi), clamp(y, HK.MR, HK.H - HK.MR)];
}
/** One small step of the puck (dt in s), with the mallets where they are and how they are moving ([x, y, vx, vy]).
 *  Changes `puck` in place; returns which end it went into (0 the left, 1 the right), and whether it hit anything. */
export function hkStep(puck: number[], mals: number[][], dt: number): { goal: number; hit: number; rail: boolean } {
  let goal = -1, hit = -1, rail = false;
  const k = Math.pow(HK.AIR, dt);
  puck[2] *= k; puck[3] *= k;
  puck[0] += puck[2] * dt; puck[1] += puck[3] * dt;
  const r = HK.PR;
  if (puck[1] < r) { puck[1] = r; puck[3] = Math.abs(puck[3]) * HK.RAIL; rail = true; }
  if (puck[1] > HK.H - r) { puck[1] = HK.H - r; puck[3] = -Math.abs(puck[3]) * HK.RAIL; rail = true; }
  const inMouth = Math.abs(puck[1] - HK.H / 2) < HK.GOAL / 2 - r * 0.4;
  if (puck[0] < r) { if (inMouth) { if (puck[0] < -r) goal = 0; } else { puck[0] = r; puck[2] = Math.abs(puck[2]) * HK.RAIL; rail = true; } }
  if (puck[0] > HK.W - r) { if (inMouth) { if (puck[0] > HK.W + r) goal = 1; } else { puck[0] = HK.W - r; puck[2] = -Math.abs(puck[2]) * HK.RAIL; rail = true; } }
  for (let s = 0; s < mals.length; s++) {
    const m = mals[s];
    const dx = puck[0] - m[0], dy = puck[1] - m[1], d = Math.hypot(dx, dy), min = HK.PR + HK.MR;
    if (d >= min || d === 0) continue;
    const nx = dx / d, ny = dy / d;
    puck[0] = m[0] + nx * min; puck[1] = m[1] + ny * min;
    const rvx = puck[2] - m[2], rvy = puck[3] - m[3], vn = rvx * nx + rvy * ny;
    if (vn < 0) { puck[2] -= 1.9 * vn * nx; puck[3] -= 1.9 * vn * ny; }
    hit = s;
  }
  // (a mallet may have pushed it out past a rail, into a corner: back on the table, bouncing off that rail)
  if (puck[1] < r) { puck[1] = r; puck[3] = Math.abs(puck[3]); }
  if (puck[1] > HK.H - r) { puck[1] = HK.H - r; puck[3] = -Math.abs(puck[3]); }
  const mouth = Math.abs(puck[1] - HK.H / 2) < HK.GOAL / 2 - r * 0.4;
  if (!mouth && puck[0] < r) { puck[0] = r; puck[2] = Math.abs(puck[2]); }
  if (!mouth && puck[0] > HK.W - r) { puck[0] = HK.W - r; puck[2] = -Math.abs(puck[2]); }
  const v = Math.hypot(puck[2], puck[3]);
  if (v > HK.MAXV) { puck[2] *= HK.MAXV / v; puck[3] *= HK.MAXV / v; }
  return { goal, hit, rail };
}

// ── the state ──
/** What is kept of each person here: their best skee-ball game, games played, 100s sunk, the plush they have won from
 *  the claw (by id), goes at it, air hockey wins against friends and against the house, matches played. */
export type Card = { name: string; skee: number; skeeGames: number; hundreds: number; claw: Record<string, number>; clawGoes: number;
  hkWins: number; hkHouse: number; hkPlayed: number; pin: number; pinGames: number };
export const newCard = (name: string): Card => ({ name, skee: 0, skeeGames: 0, hundreds: 0, claw: {}, clawGoes: 0, hkWins: 0, hkHouse: 0, hkPlayed: 0, pin: 0, pinGames: 0 });
/** The pinball table: who is playing (one at a time), since when, their score as they last said. The game itself is
 *  played on their page; the server checks that a score could have been made in the time (PIN.RATE a second, at most)
 *  and keeps the best. */
export type PinGo = { id: number; by: string; at: number; score: number; seen: number };
export const PIN = { RATE: 6000, SLACK: 10000, MAX: 5_000_000, IDLE: 90_000, TIX: 20000, TIX_MAX: 10 };
export const pinFair = (score: number, ms: number) => Number.isInteger(score) && score >= 0 && score <= PIN.MAX && score <= (Math.max(0, ms) / 1000) * PIN.RATE + PIN.SLACK;
export const clawWon = (c: Card) => Object.values(c.claw).reduce((a, n) => a + n, 0);
export type Arcade = { lanes: (SkeeGo | null)[]; claw: ClawGo | null; pile: Pile[]; hk: Hockey; cards: Record<string, Card>; pin: PinGo | null;
  /** the last few won from the claw, newest first: who, which plush, when */
  wins: { by: string; k: number; at: number }[];
  last: string; lastAt: number; now: number };
/** The best at each thing, for the board: [uid, card]. */
export function leaders(cards: Record<string, Card>) {
  const all = Object.entries(cards);
  return {
    skee: all.filter(([, c]) => c.skee > 0).sort((a, b) => b[1].skee - a[1].skee),
    claw: all.filter(([, c]) => clawWon(c) > 0).sort((a, b) => clawWon(b[1]) - clawWon(a[1])),
    hk: all.filter(([, c]) => c.hkWins + c.hkHouse > 0).sort((a, b) => b[1].hkWins - a[1].hkWins || b[1].hkHouse - a[1].hkHouse),
    pin: all.filter(([, c]) => (c.pin ?? 0) > 0).sort((a, b) => b[1].pin - a[1].pin),
  };
}
