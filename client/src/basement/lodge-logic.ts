// The ski lodge's numbers and rules, shared by the page (client/src/basement/lodge.tsx) and the server
// (server/basement/lodge.ts). No DOM here.
//
// Nine men's morris, the old tavern game, at the table by the window. Two players, nine pieces each (birch, which
// opens the first game, and walnut). The board is three squares one inside the next, joined at their middles: 24
// points. First each lays a piece in turn on any empty point; then each moves a piece along a line to the next point
// if it is empty; a player down to three pieces may jump one anywhere. Three of yours in a row along a line is a mill,
// and making one lets you take one of theirs off the board (not one standing in a mill of theirs, unless all of theirs
// are). Down to two pieces, or with no move to make, and you have lost. Fifty moves with no mill made: a draw.

export const ID = 'lodge';

// ── the board ──
/** Where each point is, on a 7 x 7 grid (column, row). */
export const POINTS: [number, number][] = [
  [0, 0], [3, 0], [6, 0],
  [1, 1], [3, 1], [5, 1],
  [2, 2], [3, 2], [4, 2],
  [0, 3], [1, 3], [2, 3], [4, 3], [5, 3], [6, 3],
  [2, 4], [3, 4], [4, 4],
  [1, 5], [3, 5], [5, 5],
  [0, 6], [3, 6], [6, 6],
];
export const MILLS: [number, number, number][] = [
  [0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11], [12, 13, 14], [15, 16, 17], [18, 19, 20], [21, 22, 23],
  [0, 9, 21], [3, 10, 18], [6, 11, 15], [1, 4, 7], [16, 19, 22], [8, 12, 17], [5, 13, 20], [2, 14, 23],
];
/** The points joined to each by a line. */
export const ADJ: number[][] = (() => {
  const adj: number[][] = POINTS.map(() => []);
  for (const [a, b, c] of MILLS) { adj[a].push(b); adj[b].push(a, c); adj[c].push(b); }
  return adj.map((l) => [...new Set(l)].sort((x, y) => x - y));
})();
export const PIECES = 9;
/** Moves (both players') with no mill made, once all are laid, before it is a draw. */
export const QUIET = 50;
/** A player away from the lodge this long: somebody else may take their side and play on. */
export const AWAY_MS = 2 * 60_000;
/** A game neither player has touched in this long is cleared away (nobody's record changes). */
export const STALE_MS = 24 * 3600_000;
export const SIDES = ['Birch', 'Walnut'] as const;

export type MorrisMove = { from: number; to: number; took: number; mill: number };
export type Morris = {
  /** each point: -1 empty, or the side (0 birch, 1 walnut) whose piece is on it */
  board: number[];
  /** pieces each still has to lay */
  hand: [number, number];
  turn: 0 | 1;
  /** the player to move has just made a mill and must take a piece before anything else */
  take: boolean;
  /** moves since the last mill, once laying is done */
  quiet: number;
  moves: number;
  /** who laid the first piece (the other starts the next game) */
  first: 0 | 1;
  /** the last move, for the pages to show (from -1: laid from the hand) */
  last: MorrisMove | null;
  /** pieces each has lost */
  lost: [number, number];
  over: null | { winner: -1 | 0 | 1; why: 'two' | 'stuck' | 'resign' | 'quiet' };
  at: number;
};

/** Moves until every man is laid (nine each). A game given up before then is no result. */
export const LAID = 18;
export const voided = (m: Morris) => !!m.over && m.over.why === 'resign' && m.moves < LAID;
export function newMorris(first: 0 | 1, now: number): Morris {
  return { board: Array(24).fill(-1), hand: [PIECES, PIECES], turn: first, take: false, quiet: 0, moves: 0, first, last: null, lost: [0, 0], over: null, at: now };
}
export const onBoard = (m: Morris, side: number) => m.board.filter((v) => v === side).length;
/** How a side moves just now: laying from the hand, along a line, or jumping (three left). */
export function phase(m: Morris, side: number): 'place' | 'move' | 'fly' {
  if (m.hand[side] > 0) return 'place';
  return onBoard(m, side) === 3 ? 'fly' : 'move';
}
/** How many mills through point p are all of `side` (on this board). */
export function millsThrough(board: number[], p: number, side: number) {
  return MILLS.filter((l) => l.includes(p) && l.every((q) => board[q] === side)).length;
}
export const inMill = (board: number[], p: number) => board[p] >= 0 && millsThrough(board, p, board[p]) > 0;
/** The points `side` may take from its opponent just now. */
export function takeable(m: Morris, side: number): number[] {
  const foe = 1 - side;
  const theirs = m.board.map((v, p) => (v === foe ? p : -1)).filter((p) => p >= 0);
  const loose = theirs.filter((p) => !inMill(m.board, p));
  return loose.length ? loose : theirs;
}
/** Where a piece of `side` on point `from` may go (from -1: where one may be laid). */
export function targets(m: Morris, side: number, from: number): number[] {
  const ph = phase(m, side);
  const empty = m.board.map((v, p) => (v < 0 ? p : -1)).filter((p) => p >= 0);
  if (ph === 'place') return from < 0 ? empty : [];
  if (from < 0 || m.board[from] !== side) return [];
  if (ph === 'fly') return empty;
  return ADJ[from].filter((p) => m.board[p] < 0);
}
/** Whether `side` has any move to make (laying always has one while the board has room). */
export function canMove(m: Morris, side: number) {
  if (phase(m, side) === 'place') return m.board.some((v) => v < 0);
  return m.board.some((v, p) => v === side && targets(m, side, p).length > 0);
}

/** A move by `side`: lay or move (from -1 to lay), or take (when m.take). Returns the board after, or why not. */
export function play(m0: Morris, side: number, d: { from?: number; to?: number; take?: number }, now: number): Morris | string {
  if (m0.over) return 'The game is over.';
  if (m0.turn !== side) return 'It is not your turn.';
  const m: Morris = { ...m0, board: [...m0.board], hand: [...m0.hand] as [number, number], lost: [...m0.lost] as [number, number] };
  const foe = (1 - side) as 0 | 1;
  if (m.take) {
    const p = d.take;
    if (!Number.isInteger(p) || !takeable(m, side).includes(p as number)) return 'Take one of theirs that is not in a mill.';
    m.board[p as number] = -1;
    m.lost[foe]++;
    m.take = false;
    m.last = m.last ? { ...m.last, took: p as number } : { from: -1, to: -1, took: p as number, mill: 1 };
  } else {
    const from = d.from ?? -1, to = d.to ?? -1;
    if (!Number.isInteger(from) || !Number.isInteger(to) || from < -1 || from > 23 || to < 0 || to > 23) return 'Not a point.';
    if (!targets(m, side, from).includes(to)) return phase(m, side) === 'place' ? 'Lay a piece on an empty point.' : 'That piece cannot go there.';
    if (from < 0) m.hand[side]--;
    else m.board[from] = -1;
    m.board[to] = side;
    m.moves++;
    const mill = millsThrough(m.board, to, side);
    m.last = { from, to, took: -1, mill };
    if (mill) { m.take = true; m.quiet = 0; }
    else if (m.hand[0] === 0 && m.hand[1] === 0) m.quiet++;
  }
  m.at = now;
  if (m.take) {
    // (nothing of theirs to take: on to them)
    if (!m.board.some((v) => v === foe)) m.take = false;
    else return m;
  }
  m.turn = foe;
  // the end: down to two (counting what is still in the hand), no move, or fifty quiet moves
  if (onBoard(m, foe) + m.hand[foe] < 3) m.over = { winner: side as 0 | 1, why: 'two' };
  else if (!canMove(m, foe)) m.over = { winner: side as 0 | 1, why: 'stuck' };
  else if (m.quiet >= QUIET) m.over = { winner: -1, why: 'quiet' };
  return m;
}

// ── the table, as the server keeps it ──
export type Rec = { uid: string; name: string; w: number; l: number; d: number };
export type Table = {
  game: Morris | null;
  /** who sits each side (birch, walnut) */
  sides: [string | null, string | null];
  names: [string, string];
  /** when each side's player was last in the lodge */
  seen: [number, number];
};

// ── the fire ──
/** How much wood is on (0 to 1): a log adds this; it burns down by FIRE_BURN an hour; never below FIRE_MIN (the lodge
 *  keeps it going). */
export const FIRE_LOG = 0.3;
export const FIRE_BURN = 1.2;
export const FIRE_MIN = 0.18;
/** A log thrown on flares the fire up for this long. */
export const FLARE_MS = 4500;
export const fuelAt = (f: { fuel: number; at: number }, t: number) => Math.max(FIRE_MIN, Math.min(1, f.fuel - Math.max(0, t - f.at) / 3600_000 * FIRE_BURN));

// ── the piano ──
/** Two octaves and a top C: C4 (key 0) to C6 (key 24). */
export const KEYS = 25;
export const BLACK = new Set([1, 3, 6, 8, 10]);
export const isBlack = (k: number) => BLACK.has(k % 12);
export const freqOf = (k: number) => 261.6256 * Math.pow(2, k / 12);
/** The page sends what is played in little batches (a note each: the key, and ms after the batch's first). */
export const BATCH_MS = 220;
export const BATCH_MAX = 10;
/** Nobody has played the piano for this long: it is free for whoever sits down. */
export const PIANO_IDLE = 45_000;

/** Everything the server sends. */
export type Lodge = {
  now: number;
  table: Table;
  top: Rec[];
  fire: { fuel: number; at: number; flare: number; by: string };
  pianist: string | null;
};
export const nameOrSide = (t: Table, side: number) => t.names[side] || SIDES[side];
