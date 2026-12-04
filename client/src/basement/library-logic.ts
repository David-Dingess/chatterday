// The library's numbers and shapes, shared by the page (client/src/basement/library.tsx) and the server
// (server/basement/library.ts). No DOM here.
//
// Chess at the table in the middle of the room: the rules are the house's own (server/games/chess.ts, the same as the
// game table upstairs); the server keeps the game and sends everybody the position as it stands (the board, whose
// move, the legal moves of the side to play, the last move, the pieces taken, a draw offered, how it ended).

export const ID = 'library';

/** A chair held by a player who has walked out of the library this long may be taken by somebody else (who plays on). */
export const TAKE_MS = 10 * 60_000;
/** A game nobody has touched in this long, its players gone, is cleared away (nobody's record changes). */
export const STALE_MS = 7 * 24 * 3600_000;
/** How long the secret door stands open once the book is pulled (longer while somebody sits in the nook). */
export const DOOR_MS = 60_000;
/** A ride along the ladder's rail, end to end. */
export const RIDE_MS = 2600;
/** The globe spinning down to a stop. */
export const GLOBE_MS = 3400;
export const GLOBE_FRAMES = 16;

/** Where the globe can stop: real places and a few the atlas in this library insists on. */
export const PLACES = [
  'Timbuktu', 'Reykjavik', 'Ulaanbaatar', 'Tierra del Fuego', 'Zanzibar', 'Kamchatka', 'Lake Titicaca', 'Samarkand',
  'Cape Horn', 'Tasmania', 'The Hebrides', 'Patagonia', 'Madagascar', 'The Azores', 'Svalbard', 'Kathmandu',
  'Marrakesh', 'The Galapagos', 'Vladivostok', 'Easter Island', 'Antananarivo', 'Nova Scotia', 'Bora Bora', 'Lapland',
  'The Sahara (most of it)', 'The middle of the Pacific. Nothing for miles', 'Your own street (it found home)', 'Ouagadougou',
  'Tristan da Cunha', 'Kalamazoo', 'Transylvania', 'The Bermuda Triangle (it wobbles a bit there)', 'Machu Picchu',
  'The Mariana Trench', 'Saskatchewan', 'Popocatepetl', 'Ruritania (the globe is very old)', 'Constantinople (very old)',
  'Here be dragons (the globe is VERY old)', 'Antarctica', 'Pitcairn Island', 'The Isle of Man', 'Mount Kilimanjaro',
  'Liechtenstein, nearly missed it', 'Walla Walla', 'Bhutan', 'The Faroe Islands', 'Siberia, again',
];

export type Rec = { uid: string; name: string; w: number; l: number; d: number };
/** The game as everybody sees it. turn: the colour to move (0 White, 1 Black), -1 once it is over; legal: from square
 *  to squares, for the side to move; offer: the colour offering a draw; taken: the pieces captured, in order. Squares
 *  run from a8 (0) along each rank to h1 (63); White's pieces are capitals (PNBRQK), Black's small, an empty square '.'. */
export type ChessView = {
  board: string; turn: number; check: boolean; legal: Record<string, number[]>; last: [number, number] | null;
  log: string[]; ply: number; offer: number | null; taken: string; end: { winners: number[]; text: string } | null;
};
/** The table: who sits each chair (0 the left, 1 the right), and which chair has White. */
export type Table = { sides: (string | null)[]; names: string[]; seen: number[]; white: 0 | 1; game: ChessView | null; at: number };
export type Ride = { by: string; x0: number; x1: number; at: number };
export type Library = {
  now: number; table: Table; top: Rec[];
  /** The secret door is open until then. */
  door: number;
  globe: { at: number; from: number; turns: number; place: number; by: string };
  ladder: { x: number; ride: Ride | null };
};

/** The colour a chair plays, and the chair a colour sits in. */
export const colourOf = (t: { white: number }, chair: number) => (chair === t.white ? 0 : 1);
export const chairOf = (t: { white: number }, colour: number) => (colour === 0 ? t.white : 1 - t.white);

const ease = (u: number) => (u <= 0 ? 0 : u >= 1 ? 1 : u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2);
/** Where the ladder's left edge is during a ride (or after it). */
export function rideX(r: Ride, now: number) {
  return r.x0 + (r.x1 - r.x0) * ease((now - r.at) / RIDE_MS);
}
/** Which frame the globe shows. */
export function globeFrame(g: Library['globe'], now: number) {
  const u = Math.max(0, Math.min(1, (now - g.at) / GLOBE_MS));
  const k = 1 - Math.pow(1 - u, 3);
  return Math.floor(g.from + g.turns * k) % GLOBE_FRAMES;
}

/** Square names, a8 .. h1. */
export const squareName = (i: number) => 'abcdefgh'[i & 7] + (8 - (i >> 3));
export const PIECE_NAME: Record<string, string> = { p: 'pawn', n: 'knight', b: 'bishop', r: 'rook', q: 'queen', k: 'king' };
