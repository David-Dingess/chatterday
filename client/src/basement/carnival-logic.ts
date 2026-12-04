// The carnival midway's rules and numbers, the same on the page (./carnival.tsx) and the server
// (server/basement/carnival.ts): the Ferris wheel's turning, the three booth games (the high striker, balloon darts, the
// ring toss), tickets and the prize stall, the fortunes, and the shape of the state the server sends. No DOM here.
import { houseFormat } from '../clock.ts';


export const ID = 'carnival';

// ── the Ferris wheel ──
// It turns in steps, as a real one does when it is loading: a gondola's worth of turn (an eighth) in MOVE_MS, then it
// stands for the rest of the CYCLE with the next gondola at the bottom, at the platform. Where it is is a matter of the
// server's clock alone, so every page draws it the same with nothing sent. Riders board a gondola standing at the
// bottom, go once round, and are let off when it is back down.
export const GONDOLAS = 8;
export const PER_GONDOLA = 2;
export const MOVE_MS = 2600;
export const CYCLE_MS = 6000;
/** Boarding is only taken while there is at least this long left of a stop. */
export const BOARD_SPARE = 700;
/** How far round the wheel has gone at server time t, in gondola steps (whole numbers: standing still). */
export function wheelPos(t: number): number {
  const c = Math.floor(t / CYCLE_MS), u = t - c * CYCLE_MS;
  const f = u >= MOVE_MS ? 1 : (() => { const x = u / MOVE_MS; return x * x * (3 - 2 * x); })();
  return c + f;
}
/** Which turn of the wheel's steps t is in, and whether it is standing (loading) just now. */
export const cycleOf = (t: number) => Math.floor(t / CYCLE_MS);
export const standing = (t: number) => t - cycleOf(t) * CYCLE_MS >= MOVE_MS;
export const boardable = (t: number) => standing(t) && t - cycleOf(t) * CYCLE_MS <= CYCLE_MS - BOARD_SPARE;
const mod = (a: number, n: number) => ((a % n) + n) % n;
/** The gondola standing at the bottom during cycle c's stop. */
export const bottomOf = (c: number) => mod(-(c + 1), GONDOLAS);
/** Gondola g's angle round from the bottom (radians; round the way the wheel turns: from the bottom to the left and up). */
export const gondolaAngle = (g: number, pos: number) => ((g + pos) * 2 * Math.PI) / GONDOLAS;
/** A ride that boarded in cycle c is over (back at the bottom and stood still) at this server time. */
export const rideEnds = (c: number) => (c + GONDOLAS) * CYCLE_MS + MOVE_MS + 250;

// ── the high striker ──
// A marker runs up and down a strip, quicker each time it goes round; a click swings the mallet, and how near the
// marker was to the gold line near the top is how hard the blow. Just over the line is a glancing blow (worse than just
// under it). Bang on the line, the puck rings the bell.
export const STRIKE = { READY: 900, PER0: 1250, PER_MIN: 560, SPEEDUP: 0.92, GOLD: 0.9, BELL: 0.034, GIVE_UP: 11000 };
/** The marker's place on the strip (0 the foot, 1 the top) ms after the go began; `ph`: where in its first run it
 *  started (0 to 1). */
export function marker(ms: number, ph: number): number {
  let t = ms - STRIKE.READY;
  if (t <= 0) return 0;
  let per = STRIKE.PER0, u = ph * per;
  t += u;
  for (let k = 0; k < 200; k++) {
    if (t < per) { const f = t / per; return f < 0.5 ? f * 2 : 2 - f * 2; }
    t -= per;
    per = Math.max(STRIKE.PER_MIN, per * STRIKE.SPEEDUP);
  }
  return 0;
}
/** How hard a blow is (0 to 1) from where the marker was. */
export function blow(m: number): number {
  const e = Math.abs(m - STRIKE.GOLD);
  if (e <= STRIKE.BELL) return 1;
  return m < STRIKE.GOLD ? Math.max(0, (m - 0.02) / (STRIKE.GOLD - STRIKE.BELL - 0.02)) * 0.97 : Math.max(0, 0.95 - (e - STRIKE.BELL) * 6);
}
/** The tower's rungs, from the foot; the last rings the bell. */
export const RUNGS = ['Weakling', 'Pipsqueak', 'Lightweight', 'Not bad', 'Strong arm', 'Muscles', 'Strongman', 'HE-MAN!'];
/** What each rung pays. (It was 0 1 1 2 3 4 6 12 with nothing between goes: a fair hand took a hundred tickets a
 *  minute off the striker, the giant bear in four minutes, and nobody had a reason to play anything else. Now each
 *  game pays a good player about fifteen a minute, as skee-ball does next door.) */
export const RUNG_TICKETS = [0, 0, 0, 0, 1, 1, 2, 4];
export const rungOf = (h: number) => (h >= 0.999 ? RUNGS.length - 1 : Math.max(0, Math.min(RUNGS.length - 2, Math.floor(h * (RUNGS.length - 1)))));

// ── balloon darts ──
// A wall of balloons, COLS by ROWS a unit apart; the aim wobbles about the pointer in a slow figure of eight, and a
// click throws where it is just then (and the hand is never quite true). Three darts a go. Popped balloons stay popped
// until the wall is restocked; a gold one pays well.
export const DARTS = { COLS: 7, ROWS: 4, R: 0.43, AMP: 0.95, PER: 2600, JIT: 0.1, THROWS: 3, FLY: 320, GOLDS: 2, PAY: 1, GOLD_PAY: 5, ALL3: 2, RESTOCK_AT: 8 };
/** The wobble of the aim, ms into the go (in balloon units): a figure of eight. */
export function wobble(ms: number, ph: number): { x: number; y: number } {
  const a = (ms / DARTS.PER) * Math.PI * 2 + ph;
  return { x: DARTS.AMP * Math.sin(a), y: DARTS.AMP * 0.55 * Math.sin(2 * a) };
}
export const balloonAt = (i: number) => ({ x: i % DARTS.COLS, y: Math.floor(i / DARTS.COLS) });
export const BALLOON_COLOURS = ['#e8343a', '#2f7ae0', '#3ac8c8', '#2eb85a', '#d84ab8', '#d8502a'];

// ── the ring toss ──
// Milk bottles in rows, a unit apart (x across, z away from the thrower, who stands NEAR in front of the first row).
// Drag back and let go: the way the pull points sets the line, how far it is pulled how far the ring goes; the server adds
// an unsteady hand. A ring over a neck is a ringer; one that catches a rim falls off.
export const RINGS = { COLS: 5, ROWS: 4, NEAR: 2.2, RINGER: 0.15, RIM: 0.34, SX: 0.2, SZ: 0.26, THROWS: 3, MIN: 10, MAX: 150, PAY: 5, GOLD_PAY: 15, FLY: 700 };
export const GOLD_BOTTLE = { x: 2, z: 3 };
/** Where a throw pulled back by (px, py) (view dots: the ring dragged that far from where it rests; + is right and
 *  toward the thrower) would land with a steady hand: x across the bottles, z away. */
export function aimOf(px: number, py: number): { x: number; z: number } {
  const d = Math.min(RINGS.MAX, Math.hypot(px, py));
  const z = (d - 8) / 8;
  const ang = Math.atan2(-px, Math.max(1, py));
  return { x: (RINGS.COLS - 1) / 2 + Math.tan(Math.max(-1.1, Math.min(1.1, ang))) * (z + RINGS.NEAR), z };
}
export type RingOut = 'ringer' | 'rim' | 'flat' | 'off';
/** Where bottle b stands: the rows are staggered (each half a unit off the one in front, a quarter either way), so
 *  every neck stands clear of the one in front of it, the gold one at the back too. */
export function bottleAt(b: number): { x: number; z: number } {
  const z = Math.floor(b / RINGS.COLS), col = b % RINGS.COLS;
  return { x: col + (z % 2 ? 0.25 : -0.25), z };
}
/** What came of a ring landing at (x, z): over a neck, off a rim, flat among the bottles, or off the board. */
export function ringOf(x: number, z: number): { out: RingOut; b: number } {
  if (x < -0.85 || x > RINGS.COLS - 0.15 || z < -0.6 || z > RINGS.ROWS - 0.4) return { out: 'off', b: -1 };
  let b = -1, d = Infinity;
  for (let i = 0; i < RINGS.COLS * RINGS.ROWS; i++) { const p = bottleAt(i), dd = Math.hypot(x - p.x, z - p.z); if (dd < d) { d = dd; b = i; } }
  if (d <= RINGS.RINGER) return { out: 'ringer', b };
  if (d <= RINGS.RIM) return { out: 'rim', b };
  return { out: 'flat', b: -1 };
}
export const isGold = (b: number) => b === GOLD_BOTTLE.z * RINGS.COLS + GOLD_BOTTLE.x;

// ── tickets and prizes ──
export const PRIZES = [
  { id: 'fan', name: 'Paper fan', price: 5 },
  { id: 'kazoo', name: 'Kazoo', price: 10 },
  { id: 'shades', name: 'Star shades', price: 20 },
  { id: 'fish', name: 'Goldfish in a bag', price: 35 },
  { id: 'duck', name: 'Rubber duck', price: 50 },
  { id: 'snake', name: 'Plush snake', price: 80 },
  { id: 'monkey', name: 'Banana monkey', price: 120 },
  { id: 'unicorn', name: 'Unicorn', price: 200 },
  { id: 'bear', name: 'Giant bear', price: 400 },
] as const;
export type PrizeId = (typeof PRIZES)[number]['id'];

/** Thirty fortunes: the machine gives each person one a day. */
export const FORTUNES = [
  'A friend will ask you for a favour. Say yes; it will be a good story.',
  'The next thing you lose will turn up in a coat pocket.',
  'You will win something small and be far too pleased about it.',
  'Someone on this call is about to laugh at your joke. Tell it.',
  'Your luck at games is turning. Do not tell the others.',
  'An old song will find you this week and stay for days.',
  'You will be right about something you said quietly.',
  'Beware the second helping. Accept the third.',
  'A long drive is in your future. Bring snacks.',
  'Today the bell rings for the patient. Wait for the gold.',
  'Somebody is planning a surprise. Act surprised.',
  'You will find a dollar. Spend it on something silly.',
  'Great things come to those who stop scrolling.',
  'Your next idea is a good one. Write it down before you sleep.',
  'A cat will judge you. You will deserve it.',
  'The ring will land. Not this time. But soon.',
  'You will say the right thing at exactly the right moment.',
  'An argument about pizza toppings will end in your favour.',
  'Rest. The thing you are putting off will take ten minutes.',
  'Someone admires how you handle pressure. Keep it up.',
  'Your high score is waiting for you. It is lonely.',
  'A message from an old friend is on its way.',
  'Do the dishes now and the evening is yours.',
  'You will dance badly and enjoy it enormously.',
  'The prize you want is closer than it looks. Keep throwing.',
  'Fortune favours the one who buys the popcorn.',
  'You will be the last one awake, and it will be worth it.',
  'Trust your aim, but not the third dart.',
  'A rainy day will turn out to be the best one this month.',
  'Zoltan sees a bear in your future. A big one. Stuffed.',
] as const;

// ── the state ──
export type Game = 'striker' | 'darts' | 'rings';
export const GAME_NAME: Record<Game, string> = { striker: 'High striker', darts: 'Balloon darts', rings: 'Ring toss' };
/** After a go, the booth is set up again before the next (ms): the puck comes down, the darts are pulled, the rings
 *  gathered. The server takes no new go till then. */
export const RESET_MS: Record<Game, number> = { striker: 4000, darts: 4500, rings: 4500 };
/** A swing at the high striker: when the go began (server clock), where the marker started; once swung, when the click
 *  was (ms into the go), where the marker was, how hard, the rung reached, when. */
export type StrikeGo = { id: number; game: 'striker'; by: string; at: number; ph: number; sw?: { ms: number; m: number; h: number; rung: number; at: number }; end?: number };
/** A dart: aimed at (ax, ay), where it went (x, y), which balloon it popped (-1 none), when it hit (server clock). */
export type Dart = { ax: number; ay: number; x: number; y: number; hit: number; at: number };
export type DartsGo = { id: number; game: 'darts'; by: string; at: number; ph: number; darts: Dart[]; pops: number; end?: number };
/** A ring: the pull, where it landed, what came of it, on which bottle, when it was thrown (server clock). */
export type Ring = { px: number; py: number; x: number; z: number; out: RingOut; b: number; at: number };
export type RingsGo = { id: number; game: 'rings'; by: string; at: number; rings: Ring[]; ringers: number; end?: number };
export type Go = StrikeGo | DartsGo | RingsGo;
/** Riding the wheel: in gondola g, place s (0 the left, 1 the right), boarded in cycle c. */
export type Rider = { g: number; s: number; c: number };
/** What is kept of each person: tickets in hand and won all told, the prizes they have bought, their best at each game,
 *  bells rung, and today's fortune. */
export type Card = { name: string; tickets: number; won: number; spent: number; prizes: Record<string, number>;
  strike: number; bells: number; darts: number; rings: number; rides: number; fortune?: { day: string; k: number } };
/** The last buyer of each prize (their name goes on its tag on the stall), and how many have gone. */
export type Tag = { by: string; name: string; at: number; n: number };
export type Carnival = { goes: { striker: StrikeGo | null; darts: DartsGo | null; rings: RingsGo | null }; popped: boolean[]; golds: number[];
  riders: Record<string, Rider>; cards: Record<string, Card>; tags: Record<string, Tag>; last: string; lastAt: number; bell: number; now: number };

export const newCard = (name: string): Card => ({ name, tickets: 0, won: 0, spent: 0, prizes: {}, strike: 0, bells: 0, darts: 0, rings: 0, rides: 0 });

/** The best at each game, for the board: [uid, card] by the high striker (blow, then bells), the most balloons in a go,
 *  the most ringers in a go, and the most tickets won all told. */
export function leaders(cards: Record<string, Card>) {
  const all = Object.entries(cards);
  return {
    strike: all.filter(([, c]) => c.strike > 0).sort((a, b) => b[1].strike - a[1].strike || b[1].bells - a[1].bells),
    darts: all.filter(([, c]) => c.darts > 0).sort((a, b) => b[1].darts - a[1].darts),
    rings: all.filter(([, c]) => c.rings > 0).sort((a, b) => b[1].rings - a[1].rings),
    won: all.filter(([, c]) => c.won > 0).sort((a, b) => b[1].won - a[1].won),
  };
}
/** The day on the house's clock, for the fortune machine (a new fortune each morning). */
export const dayOf = (t: number) => houseFormat('fortune', { year: 'numeric', month: '2-digit', day: '2-digit' }, 'en-CA').format(new Date(t));
