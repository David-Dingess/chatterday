// The speakeasy's rules and numbers, shared by the page (./speakeasy.tsx) and the server (server/basement/speakeasy.ts).
// No DOM here. Play chips only: nothing here is money.
import { houseFormat } from '../clock.ts';

export const ID = 'speakeasy';

// ── chips ──
/** Everybody starts with this many, the first time they play. */
export const START = 1000;
/** The cashier stakes anybody broke this much, once a day. */
export const STAKE = 100;
/** Under this and nothing on a table: broke. */
export const BROKE = 10;
/** A day for the cashier's stake, as a date on the house's clock ('2026-11-24'). */
export const dayOf = (t: number) => houseFormat('day', { year: 'numeric', month: '2-digit', day: '2-digit' }, 'en-CA').format(new Date(t));

// ── roulette (single zero) ──
export const RED = new Set([1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36]);
export const colourOf = (n: number) => (n === 0 ? 'green' : RED.has(n) ? 'red' : 'black');
/** The pockets round the wheel, clockwise from the zero (the European wheel). */
export const WHEEL = [0, 32, 15, 19, 4, 21, 2, 25, 17, 34, 6, 27, 13, 36, 11, 30, 8, 23, 10, 5, 24, 16, 33, 1, 20, 14, 31, 9, 22, 18, 29, 7, 28, 12, 35, 3, 26];
/** The chips one may lay: their values. */
export const DENOMS = [5, 25, 100, 500];
/** The most one person may have on one spin. */
export const ROUL_MAX = 5000;
/** The betting window, from the first chip laid; the spin; the payout shown. */
export const BET_MS = 20_000;
export const SPIN_MS = 9_000;
export const DROP_MS = 6_800;
export const PAY_MS = 5_000;
/** Every bet there is: n0..n36 (a single number, 35 to 1), red, black, odd, even, low (1-18), high (19-36) (evens),
 *  d1 d2 d3 (the dozens, 2 to 1), c1 c2 c3 (the columns, 2 to 1: c1 is 1, 4, 7...). */
export const OUTSIDE = ['red', 'black', 'odd', 'even', 'low', 'high', 'd1', 'd2', 'd3', 'c1', 'c2', 'c3'] as const;
export function isBet(key: string): boolean {
  if (/^n(\d|[12]\d|3[0-6])$/.test(key)) return true;
  return (OUTSIDE as readonly string[]).includes(key);
}
/** What a bet pays to one (35 for a number, 2 for a dozen or column, 1 for the rest). */
export function odds(key: string): number {
  if (key[0] === 'n') return 35;
  if (key[0] === 'd' || key[0] === 'c') return 2;
  return 1;
}
/** Whether a bet wins on the number that came up. */
export function wins(key: string, n: number): boolean {
  if (key[0] === 'n') return Number(key.slice(1)) === n;
  if (n === 0) return false;
  switch (key) {
    case 'red': return RED.has(n);
    case 'black': return !RED.has(n);
    case 'odd': return n % 2 === 1;
    case 'even': return n % 2 === 0;
    case 'low': return n <= 18;
    case 'high': return n >= 19;
    case 'd1': return n <= 12;
    case 'd2': return n >= 13 && n <= 24;
    case 'd3': return n >= 25;
    case 'c1': return n % 3 === 1;
    case 'c2': return n % 3 === 2;
    case 'c3': return n % 3 === 0;
  }
  return false;
}
export const betName = (key: string) => (key[0] === 'n' ? key.slice(1) : ({ red: 'Red', black: 'Black', odd: 'Odd', even: 'Even', low: '1 to 18', high: '19 to 36', d1: '1st 12', d2: '2nd 12', d3: '3rd 12', c1: 'Column 1', c2: 'Column 2', c3: 'Column 3' } as Record<string, string>)[key] ?? key);

/** The wheel turns slowly all the time (radians a second), the same for everybody from the server's clock. */
const WHEEL_SPEED = 0.55;
export const wheelAngle = (t: number) => ((t / 1000) * WHEEL_SPEED) % (Math.PI * 2);
/** Where pocket n sits on the wheel, from its own zero (radians, the same way the wheel turns). */
export const pocketAngle = (n: number) => (WHEEL.indexOf(n) / WHEEL.length) * Math.PI * 2;
/** The ball, `t` since the spin began (the result `n` already decided): its angle on the picture and how far out it
 *  runs (1 on the rim, 0.62 sat in a pocket), so every page sees it run, rattle and drop into the same pocket. */
export function ballAt(at: number, n: number, t: number): { a: number; r: number } {
  const land = wheelAngle(at + DROP_MS) + pocketAngle(n);
  if (t >= DROP_MS) return { a: wheelAngle(at + t) + pocketAngle(n), r: 0.62 };
  const u = Math.max(0, t) / DROP_MS;
  // against the wheel, slowing: eleven turns to start, none left at the drop
  const a = land - (Math.PI * 2 * 11 + 0.7) * (1 - u) * (1 - u);
  let r = 1;
  if (u > 0.62) {
    const v = (u - 0.62) / 0.38;                                // off the rim, rattling over the frets, then in
    r = 1 - 0.38 * v - 0.12 * Math.abs(Math.sin(v * Math.PI * 5)) * (1 - v);
  }
  return { a, r };
}

// ── blackjack ──
export const BJ_SEATS = 5;
export const DECKS = 6;
/** The shoe is shuffled again when fewer than this many cards are left in it (the cut card). */
export const CUT = 78;
export const BJ_MIN = 10;
export const BJ_MAX = 500;
export const BJ_BET_MS = 15_000;
export const TURN_MS = 20_000;
export const DEALER_STEP = 900;
export const SHOW_MS = 6_000;
/** A card: 0..51. Its rank 0 (ace) to 12 (king), its suit 0..3 (spades, hearts, diamonds, clubs). -1 is face down. */
export const rankOf = (c: number) => c % 13;
export const suitOf = (c: number) => Math.floor(c / 13) % 4;
export const RANKS = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'];
export const SUITS = ['♠', '♥', '♦', '♣'];
export const cardValue = (c: number) => Math.min(10, rankOf(c) + 1);
export function total(cards: number[]): { n: number; soft: boolean } {
  let n = 0, aces = 0;
  for (const c of cards) {
    if (c < 0) continue;
    const v = cardValue(c);
    n += v;
    if (v === 1) aces++;
  }
  const soft = aces > 0 && n + 10 <= 21;
  return { n: soft ? n + 10 : n, soft };
}
export type Hand = { cards: number[]; bet: number; doubled: boolean; split: boolean; done: boolean; result?: 'win' | 'lose' | 'push' | 'bj' | 'bust'; paid?: number };
/** Two cards making 21, not off a split: a blackjack. */
export const isNatural = (h: Hand) => !h.split && h.cards.length === 2 && total(h.cards).n === 21;
export const canSplit = (h: Hand, hands: number) => h.cards.length === 2 && cardValue(h.cards[0]) === cardValue(h.cards[1]) && hands < 4 && !(h.split && rankOf(h.cards[0]) === 0);
export const canDouble = (h: Hand) => h.cards.length === 2 && !h.done && !h.doubled;
export type BjSeat = { uid: string; name: string; bet: number; last: number; hands: Hand[] };
export type Bj = {
  phase: 'idle' | 'bet' | 'play' | 'dealer' | 'done';
  /** when the betting window, a player's turn or the results shown run out (0: no clock running) */
  ends: number;
  seats: (BjSeat | null)[];
  /** the dealer's cards (-1: the hole card, face down) */
  dealer: number[];
  /** whose turn: [seat, hand] */
  turn: [number, number] | null;
  left: number;
  /** the round's number, for the page to know a fresh deal */
  round: number;
};

// ── slots ──
export const SYMBOLS = ['cherry', 'lemon', 'orange', 'plum', 'bell', 'bar', 'seven'] as const;
export type Sym = typeof SYMBOLS[number];
/** The three reels' strips, 24 stops each: cherries 5, lemons 5, oranges 4, plums 4, bells 3, bars 2, a seven. */
const S = (s: string) => s.split(' ').map((k) => SYMBOLS.indexOf(({ c: 'cherry', l: 'lemon', o: 'orange', p: 'plum', b: 'bell', B: 'bar', 7: 'seven' } as Record<string, Sym>)[k]));
export const STRIPS = [
  S('c l o p b c l B o c p l 7 o b c l p B o c l b p'),
  S('l c p o b l c o 7 p c b l B o c p l c b o B p l'),
  S('o p c l b B c l p o c 7 b l c o p l B c b o l p'),
];
/** The pulls one may make: chips a pull. */
export const SLOT_BETS = [5, 10, 25];
/** When each reel stops, from the pull. */
export const REEL_STOP = [1300, 1900, 2500];
export const REEL_DONE = 2700;
/** What a line pays, times the bet. */
export const PAYS: { line: string; pays: number }[] = [
  { line: '7 7 7', pays: 250 }, { line: 'BAR BAR BAR', pays: 50 }, { line: 'bell bell bell', pays: 24 }, { line: 'plum plum plum', pays: 16 },
  { line: 'orange orange orange', pays: 12 }, { line: 'cherry cherry cherry', pays: 12 }, { line: 'lemon lemon lemon', pays: 10 },
  { line: 'cherry cherry -', pays: 6 }, { line: 'cherry - -', pays: 2 },
];
/** The symbol on the pay line of each reel at these stops. */
export const lineOf = (stops: number[]) => stops.map((s, r) => STRIPS[r][((s % 24) + 24) % 24]);
/** What a pull pays, times the bet, by the symbols on the line. */
export function payOf(stops: number[]): number {
  const [a, b, c] = lineOf(stops).map((k) => SYMBOLS[k]);
  if (a === b && b === c) return ({ seven: 250, bar: 50, bell: 24, plum: 16, orange: 12, cherry: 12, lemon: 10 } as Record<string, number>)[a] ?? 0;
  if (a === 'cherry' && b === 'cherry') return 6;
  if (a === 'cherry') return 2;
  return 0;
}
export const isJackpot = (stops: number[]) => lineOf(stops).every((k) => SYMBOLS[k] === 'seven');
export type Slot = { uid: string | null; name: string; seen: number; spin: { by: string; at: number; stops: number[]; bet: number; win: number; n: number } | null };

// ── the whole state, as the server sends it ──
export type Roul = {
  phase: 'idle' | 'bet' | 'spin' | 'pay';
  at: number;
  /** when the betting window closes (0: open, waiting for the first chip), or the spin or payout ends */
  ends: number;
  n: number | null;
  bets: { uid: string; key: string; amt: number }[];
  players: { uid: string; col: number }[];
  last: number[];
  paid: { uid: string; net: number; back: number }[];
  spin: number;
};
export type Board = { uid: string; name: string; n: number; game?: string }[];
export type Speak = {
  now: number;
  chips: Record<string, number>;
  staked: string[];
  rich: Board;
  wins: Board;
  roul: Roul;
  bj: Bj;
  slots: Slot[];
};
/** The chips' colours, one to each player at the roulette table. */
export const CHIP_COLS = ['#e8443a', '#3a7ae8', '#f2c230', '#3ab85a', '#a85ae8', '#f08a2a', '#f06ab0', '#3ac8d0'];
