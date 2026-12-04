// The diner's numbers and rules, shared by the page (client/src/basement/diner.tsx) and the server
// (server/basement/diner.ts). No DOM here.
//
// The menu: eight dishes. Sat at the counter or in a booth, anybody may order one; the house cooks it (a few seconds,
// each dish its own time) and the bell on the pass dings when it is up, and the plate is in front of them. Three of them
// come off the grill (the burger, the pancakes, the grilled cheese): while somebody is working the grill, those go to
// them as tickets instead, and come out as well (or as badly) as they cooked them.
//
// The grill: a shift of SHIFT_MS. Tickets come in (made-up customers, and anybody here who orders off the grill), each
// one's patty, pancakes or sandwich goes onto the flat-top in a free place, and cooks: its doneness (`done`) creeps up at
// its own pace (RATE: each piece its own). Click it while the side underneath is in the good band (GOOD) to flip it, then
// again to serve it once the second side is. Too early is raw, too late is burnt; left on far too long it chars (CHAR)
// and is scraped off. A ticket left waiting too long walks out (dropped). The shift is scored: served well, raw, burnt,
// dropped, and points; the best shift is kept with the cook's name.
export const ID = 'diner';

export type DishKey = 'burger' | 'fries' | 'shake' | 'pancakes' | 'pie' | 'coffee' | 'grilled' | 'sundae';
export const DISHES: { key: DishKey; name: string; a: string; price: string; ms: number; grill: boolean; eat: string }[] = [
  { key: 'burger', name: 'Burger', a: 'a burger', price: '4.25', ms: 10_000, grill: true, eat: 'Take a bite' },
  { key: 'fries', name: 'Fries', a: 'fries', price: '1.50', ms: 7_000, grill: false, eat: 'Have a fry' },
  { key: 'shake', name: 'Milkshake', a: 'a milkshake', price: '2.75', ms: 6_000, grill: false, eat: 'Have a sip' },
  { key: 'pancakes', name: 'Pancakes', a: 'pancakes', price: '3.50', ms: 9_000, grill: true, eat: 'Have a forkful' },
  { key: 'pie', name: 'Cherry pie', a: 'a slice of pie', price: '2.25', ms: 4_000, grill: false, eat: 'Have a forkful' },
  { key: 'coffee', name: 'Coffee', a: 'a coffee', price: '.75', ms: 3_000, grill: false, eat: 'Have a sip' },
  { key: 'grilled', name: 'Grilled cheese', a: 'a grilled cheese', price: '2.95', ms: 9_000, grill: true, eat: 'Take a bite' },
  { key: 'sundae', name: 'Sundae', a: 'a sundae', price: '3.25', ms: 6_000, grill: false, eat: 'Have a spoonful' },
];
export const DISH = Object.fromEntries(DISHES.map((d) => [d.key, d])) as Record<DishKey, (typeof DISHES)[number]>;
export const isDish = (k: unknown): k is DishKey => typeof k === 'string' && k in DISH;
/** Bites to finish a plate (half eaten from BITES / 2 on). */
export const BITES = 4;
/** How long a finished plate stays before it is cleared away, and how long one is kept for somebody who has gone. */
export const CLEAR_MS = 25_000;
export const AWAY_MS = 3 * 60_000;

// ── the grill ──
export type Kind = 'burger' | 'pancakes' | 'grilled';
export const KINDS: Kind[] = ['burger', 'pancakes', 'grilled'];
/** The made-up customers' orders, how often each (out of 100). */
export const KIND_ODDS: [Kind, number][] = [['burger', 45], ['pancakes', 30], ['grilled', 25]];
/** Each kind's pace, a range: a piece cooks at a speed picked in it (doneness a second). */
export const RATE: Record<Kind, [number, number]> = { burger: [0.85, 1.15], pancakes: [1.2, 1.5], grilled: [1.0, 1.3] };
/** The good band of doneness, for either side; past CHAR it is charcoal and scraped off. */
export const GOOD: [number, number] = [6.2, 7.8];
/** The perfect moment, marked on the gauge: a click there scores the most (TOUCH points), falling to 1 at the band's edges. */
export const PERFECT = 7;
export const TOUCH = 5;
export const CHAR = 12.5;
export const SHIFT_MS = 90_000;
export const SLOTS = 6;
/** A ticket waiting with no room on the flat-top walks out after this. */
export const WAIT_MS = 10_000;
/** The gap between tickets: from the first to the last of the shift. */
export const GAP: [number, number] = [5000, 1400];
export const PTS = { mine: 5, raw: -2, burnt: -4, dropped: -5 };
/** How far off the server's own clock a click may say it was made (a slow line), early and late. */
export const LAG_BEHIND = 250, LAG_AHEAD = 60;

export type Grade = 'raw' | 'good' | 'burnt';
export const grade = (d: number): Grade => (d < GOOD[0] ? 'raw' : d <= GOOD[1] ? 'good' : 'burnt');
/** How done the side underneath is at `t`. */
export const done = (it: { t0: number; rate: number }, t: number) => Math.max(0, ((t - it.t0) / 1000) * it.rate);
/** What a click at doneness d in the band is worth: TOUCH at the perfect tick, 1 at the band's edges (0 outside it). */
export function touch(d: number) {
  if (d < GOOD[0] || d > GOOD[1]) return 0;
  const half = (GOOD[1] - GOOD[0]) / 2;
  return Math.max(1, Math.min(TOUCH, 1 + Math.round((TOUCH - 1) * (1 - Math.abs(d - PERFECT) / half))));
}

export type Item = { id: number; slot: number; kind: Kind; side: 1 | 2; t0: number; rate: number; g1: Grade | ''; p1: number; who: string; for?: string; order?: number };
export type Ticket = { id: number; kind: Kind; who: string; at: number; for?: string; order?: number };
export type Word = { slot: number; word: string; good: boolean; at: number };
export type Shift = {
  by: string; name: string; start: number; end: number; items: Item[]; rail: Ticket[];
  well: number; raw: number; burnt: number; dropped: number; pts: number; perfect: number; words: Word[];
};
export type ShiftEnd = { by: string; name: string; pts: number; well: number; raw: number; burnt: number; dropped: number; perfect: number; at: number; best: boolean };
export type Order = { id: number; by: string; dish: DishKey; seat: number; at: number; ready: number; grill: boolean };
export type Plate = { by: string; dish: DishKey; at: number; bites: number; burnt?: boolean; raw?: boolean; cook?: string };
export type Tally = { name: string; n: Partial<Record<DishKey, number>> };
export type Diner = {
  now: number; cook: string | null; shift: Shift | null; last: ShiftEnd | null;
  orders: Order[]; plates: Record<string, Plate>; tally: Record<string, Tally>;
  best: { name: string; pts: number; well: number; at: number } | null;
  bell: number; gum: { by: string; name: string; colour: string; at: number } | null;
};

/** The gumballs' colours, as said and as drawn. */
export const GUMS: [string, string][] = [
  ['red', '#f0484a'], ['yellow', '#ffd23a'], ['blue', '#4ab0f0'], ['green', '#5ad05a'], ['pink', '#f07ad0'], ['white', '#f4f2ec'], ['orange', '#ff9a2a'], ['purple', '#9a6af0'],
];

/** The customers who come in at two in the morning (the grill's made-up tickets). */
export const CUSTOMERS = [
  'Trucker Earl', 'The night nurse', 'A cabbie', 'Two cops', 'Sheriff Dwight', 'A lonely poet', 'The band', 'Prom kids', 'Insomniac Ida',
  'A long-haul trucker', 'The mailman', 'Grandpa Joe', 'A sleepy DJ', 'Waitress on break', 'Night-shift Nick', 'A tourist', 'Booth 4',
  'The milkman', 'Mrs. Pruitt', 'A guy in a tux', 'Vampire (probably)', 'Lost hiker', 'Three bikers', 'The pastor',
];

/** How many points the dish from one piece scores, by its two sides' grades (and whether it was for somebody here). */
export function outcome(g1: Grade, g2: Grade): 'well' | 'raw' | 'burnt' {
  if (g1 === 'burnt' || g2 === 'burnt') return 'burnt';
  if (g1 === 'raw' || g2 === 'raw') return 'raw';
  return 'well';
}
/** The tickets' gap at a point in the shift (0 to 1 through it). */
export const gapAt = (u: number) => GAP[0] + (GAP[1] - GAP[0]) * Math.max(0, Math.min(1, u));
/** The grill dish each kind is. */
export const DISH_OF: Record<Kind, DishKey> = { burger: 'burger', pancakes: 'pancakes', grilled: 'grilled' };
export const KIND_OF: Partial<Record<DishKey, Kind>> = { burger: 'burger', pancakes: 'pancakes', grilled: 'grilled' };
