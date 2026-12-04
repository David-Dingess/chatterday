// The library (scripts/basement/library.py draws it; client/src/basement/library.tsx is the page; the numbers and
// shapes both share are in client/src/basement/library-logic.ts).
//
// The server keeps:
//   - Chess at the table in the middle of the room, by the house's own rules (server/games/chess.ts: every move checked
//     there). Who sits each chair, which chair has White, the game as it stands, saved after every move: a restart or
//     both players walking off leaves it on the table. A chair is its player's to come back to; once they have been out
//     of the library for TAKE_MS anybody may take it and play on (or, when the other player has gone too, start a fresh
//     board), and the one left at the table may clear the board then, with no result. Wins, losses and draws per
//     person, saved: the brass plaque.
//   - The books: a click on a shelf pulls one down (the server picks it, and says it to whoever pulled it alone). One
//     particular book (it sits a little proud of the others, and the card catalogue knows where) swings a section of
//     shelving aside for everybody, for a minute, on the secret reading nook.
//   - The globe (spun by whoever clicks it, stopping on a place for everybody to see) and the rolling ladder (ridden along
//     its rail by one person at a time; where it rolled to is kept).
//
// No reset(): the game, the records and the ladder must come back after a restart.
import { chess, inCheck, legalMoves } from '../games/chess.ts';
import type { Chess } from '../games/chess.ts';
import {
  chairOf, colourOf, DOOR_MS, GLOBE_FRAMES, GLOBE_MS, globeFrame, PLACES, RIDE_MS, STALE_MS, TAKE_MS,
} from '../../client/src/basement/library-logic.ts';
import type { ChessView, Library, Rec, Ride } from '../../client/src/basement/library-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const TOP = 12;
/** A chair sat with no game going is free again once its sitter has been gone from the library this long. */
const SEAT_FREE_MS = 2 * 60_000;
const LADDER = { x0: 116, x1: 216 };

type Table = { sides: (string | null)[]; names: string[]; seen: number[]; white: 0 | 1; game: Chess | null; at: number };

let out: FitOut | null = null;
let table: Table = { sides: [null, null], names: ['', ''], seen: [0, 0], white: 0, game: null, at: 0 };
let records: Record<string, Rec> = {};
let door = 0;
let globe = { at: 0, from: 0, turns: 0, place: -1, by: '' };
let ladder: { x: number; ride: Ride | null } = { x: LADDER.x0, ride: null };
let lastTold = 0;
/** Who is here (as of the last tick: playing() must never ask out.present()). */
let here = new Set<string>();
const lastAt = new Map<string, Map<string, number>>();
/** The books each person has pulled lately, so the same few do not keep coming. */
const pulled = new Map<string, number[]>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || 'Somebody';
/** Held to one of `op` every `ms` each. */
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

// ── the books: [title, author, its first line] ──
const BOOKS: [string, string, string][] = [
  ['A Brief History of Doors', 'M. Hinge', 'In the beginning there was a wall, and somebody wanted to be on the other side of it.'],
  ['Fifty Shades of Beige', 'E. Taupe', 'The walls were eggshell. Or were they ecru? She would never know.'],
  ['The Big Book of Small Talk', 'Anonymous', 'Nice weather we are having.'],
  ['Gardening for the Impatient', 'R. Hurry', 'Step one: buy a tomato.'],
  ['The Collected Silences of Brother Anselm', 'Brother Anselm', '(The first page is blank. So, on inspection, is the rest.)'],
  ['How to Win at Chess, Volume Nine', 'Prof. K. Rook', 'If you have read the first eight volumes, you may skip this one. You are not winning anyway.'],
  ['The Butler Did It', 'Anon.', 'The butler, it should be said at once, did it.'],
  ['Memoirs, Volume One of Fourteen', 'Sir Reginald Pemberton', 'I was born, as was the custom in my family, at a very early age.'],
  ['Basements of the World', 'D. Downs', 'Every basement is the same basement, a little rearranged.'],
  ['An Atlas of Places That Are Probably Fine', 'G. Rand', 'Most of the world, it turns out, is fine.'],
  ['Advanced Napping', 'Dr. S. Lumber', 'Lie down. No, further down.'],
  ['The Unfinished Novel', 'A. Writer', 'It was a dark and stormy'],
  ['Cooking With Fire', 'C. Singe', 'Chapter One: Eyebrows, and Why You Will Not Need Them.'],
  ['Owls: Are They Watching?', 'H. Hoot', 'Yes.'],
  ['The Secret Life of Grandfather Clocks', 'T. Pendle', 'Tick. (Chapter Two: Tock.)'],
  ['Teach Yourself Latin in Forty Years', 'Q. Varus', 'Lesson one: amo, amas, amat. Lesson two, eleven years later: amamus.'],
  ['What the Cat Knows', 'The Cat', 'Everything. The cat has chosen not to elaborate.'],
  ['Etiquette for Ghosts', 'Lady Wispe', 'Never walk through a wall while somebody is leaning on it.'],
  ['A History of the Hyphen', 'J. Dash-Smythe', 'Few marks are so short, or so misunderstood.'],
  ['Ninety-Nine Uses for a Cardigan', 'M. Knit', 'One: wearing it. The other ninety-eight follow from this.'],
  ['Birds of the Back Garden', 'R. Robin', 'There is a robin. There is, on most days, only the robin.'],
  ['Murder at the Reading Table', 'D. Hush', '"Shh," said the victim. It was the last thing anybody heard him say.'],
  ['Dust: A Biography', 'F. Bunny', 'It got everywhere, and it was there first.'],
  ['On the Proper Folding of Maps', 'O. Rigami', 'It cannot be done. This book is three hundred pages long anyway.'],
  ['The Book of Excuses', 'Various', 'The dog ate the first page.'],
  ['Being Wrong With Confidence', 'Prof. A. Sure', 'As everybody knows, the Sun goes round the Moon.'],
  ['A Field Guide to Basement Spiders', 'A. Rachnid', 'Look up. No, do not.'],
  ['Letters Never Sent', 'E. Postle', 'Dear Margaret, I have been meaning to write.'],
  ['Accounting for Pirates', 'Capt. L. Edger', 'Every doubloon must be written down twice: once in the ledger, once in the song.'],
  ['How to Read Faster', 'S. Peedy', 'Howtoreadfaster.'],
  ['The Tragedy of the Last Biscuit', 'C. Rumb', 'There were two biscuits, and then there was one, and then there was a long silence.'],
  ['Crosswords for the Overconfident', 'P. Uzzle', 'One across: a room full of books (7). It is "library". It is always "library".'],
  ['The Ladder and I: A Romance', 'R. Ung', 'We met on the rail.'],
  ['Notes on the Fireplace, Written by the Fireplace', 'H. Arth', 'Warm. Warm. Quite warm. A bit too warm, actually.'],
  ['Victorian Moustaches, Illustrated', 'W. Russ', 'Plate One: the Walrus. Plate Two: the Larger Walrus.'],
  ['Small Mercies', 'M. Ercy', 'It could have been a Monday.'],
  ['Everything I Know About Chess', 'B. Ginner', 'The horse one goes in an L.'],
  ['Lost Socks of the Twentieth Century', 'P. Air', 'Where they went is a question for philosophers, and for dryers.'],
  ['The Very Long Goodbye', 'L. Ingers', '"Well, I had better be off," he said at nine. At midnight he was still saying it.'],
  ['Gravity: For and Against', 'I. Newt', 'The case against is mostly made in the air, and briefly.'],
  ['A Treatise on Tea', 'Earl G.', 'First, the kettle. Everything else is commentary.'],
  ['Weather in a Small Town, 1880 to 1890', 'H. Umid', 'Hot. Then, to the surprise of nobody, hotter.'],
  ['Volume Seven', '(Volumes One to Six missing)', '...and that, as we saw in Volume Six, is why the goat had to go.'],
  ['A Dictionary of Words Nobody Uses', 'Dr. Abecedarian', 'Sesquipedalian: see this book.'],
  ['A Guide to Not Touching Things', 'The Management', 'Please put this book back.'],
  ['Common Ailments of Wingback Chairs', 'Dr. U. Pholster', 'Creaking, mostly.'],
  ['Three Men in a Basement', 'J. Stairs', 'There were four of us, but one went upstairs for drinks and was never seen again.'],
  ['The Universe, Briefly', 'C. Osmos', 'It began. It is still going. More to follow.'],
  ['Prophecies of the Grandfather Clock', 'Old Tom', 'At the stroke of twelve, it will be twelve.'],
  ['Getting Better at Draughts', 'K. Ingme', 'Have you considered chess?'],
  ['Practical Taxidermy (the Owl\'s Copy)', 'Anon.', 'This book has been chewed.'],
  ['Short Stories for Long Evenings', 'B. Rief', 'Once upon a time. The end.'],
  ['My Struggle With Bookends', 'H. Oldfast', 'They keep moving.'],
  ['A Cartographer\'s Apology', 'M. Ercator', 'Greenland is not that big. I am so sorry.'],
  ['The Art of the Pause', 'E. Llipsis', '...'],
  ['Mysteries of the Card Catalogue', 'D. Ewey', 'Everything has its place. Finding the place is the mystery.'],
  ['The Portrait Over the Fireplace: An Unauthorised Life', 'A. Gossip', 'Sir Reginald never read a single book in this room. He liked the look of them.'],
  ['Chess for the Very Patient', 'G. Lacial', 'White moved. It was a Tuesday. Black is still thinking.'],
  ['One Hundred Years of Small Talk', 'G. Garcia Marquee', 'Many years later, as he faced the buffet, he was to remember the afternoon he was asked "So what do you do?"'],
  ['Collected Sighs', 'W. Eary', 'Ah, well.'],
];
/** The one that is not quite a book. */
const SECRET: [string, string, string] = ['The Hidden Door', 'A. Lever', 'Pull gently. No, gently. Something behind the shelves goes click.'];

// ── the state ──

function top(): Rec[] {
  return Object.values(records).sort((a, b) => b.w - a.w || a.l - b.l || b.d - a.d || a.name.localeCompare(b.name)).slice(0, TOP);
}
function view(g: Chess): ChessView {
  const legal: Record<string, number[]> = {};
  if (!g.end) for (const m of legalMoves(g)) { const to = (legal[m.from] ??= []); if (!to.includes(m.to)) to.push(m.to); }
  return {
    board: g.b.join(''), turn: g.end ? -1 : g.white ? 0 : 1, check: !g.end || g.end.text === 'Checkmate' ? inCheck(g) : false,
    legal, last: g.last, log: g.log.slice(-80), ply: g.ply, offer: g.offer, taken: g.taken, end: g.end,
  };
}
function state(): Library {
  return {
    now: Date.now(), top: top(), door, globe, ladder,
    table: { sides: table.sides, names: table.names, seen: table.seen, white: table.white, at: table.at, game: table.game ? view(table.game) : null },
  };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
const keepTable = () => out?.save('table', table);

// ── chess ──

function sideOf(uid: string): number { return table.sides[0] === uid ? 0 : table.sides[1] === uid ? 1 : -1; }
/** A chair's player has been out of the library for TAKE_MS (or nobody sits it). */
const gone = (side: number, now: number) => { const u = table.sides[side]; return !u || (!here.has(u) && now - table.seen[side] >= TAKE_MS); };
const going = () => !!table.game && !table.game.end;

function record(uid: string, what: 'w' | 'l' | 'd') {
  const r = records[uid] ?? { uid, name: nameOf(uid), w: 0, l: 0, d: 0 };
  r.name = nameOf(uid);
  r[what]++;
  records[uid] = r;
}

/** The game has just ended: the plaque, the achievements, and everybody told. */
function finish(g: Chess) {
  const [a, b] = table.sides;
  const end = g.end;
  if (!end) return;
  const name = (chair: number) => table.names[chair] || 'Somebody';
  // ended before both sides had moved (resigned, a draw agreed): back in the box, on nobody's record
  if (g.ply < 2) {
    g.end = { winners: [], text: 'Put back in the box before it began: no result' };
    out?.all({ op: 'over', winner: -1, text: 'The chessmen go back in the box before the game has begun: no result.' });
    return;
  }
  const wc = end.winners.length ? chairOf(table, end.winners[0]) : -1;
  let text: string;
  if (wc < 0) text = `${name(0)} and ${name(1)} draw at chess: ${end.text.replace(/^Draw: /, '').replace(/^Draw agreed$/, 'a draw agreed')}.`;
  else if (/resigned/.test(end.text)) text = `${name(1 - wc)} resigns: ${name(wc)} wins at chess.`;
  else text = `Checkmate! ${name(wc)} beats ${name(1 - wc)} at chess.`;
  if (a && b && a !== b) {
    if (wc < 0) { record(a, 'd'); record(b, 'd'); }
    else { record(table.sides[wc]!, 'w'); record(table.sides[1 - wc]!, 'l'); }
    out?.save('records', records);
    if (g.ply >= 2) for (const uid of [a, b]) achieve.count(uid, 'libChessGames');
    if (wc >= 0) {
      const winner = table.sides[wc]!;
      achieve.count(winner, 'libChessWins');
      if (end.text === 'Checkmate' && g.ply <= 30) achieve.award(winner, 'chessQuick');
    }
  }
  out?.all({ op: 'over', winner: wc, text });
}

function newGame(now: number, white: 0 | 1) {
  table.game = chess.start(2, Math.random);
  table.white = white;
  table.at = now;
  out?.all({ op: 'start', white: table.names[white] || 'Somebody' });
}

/** Sit a chair (0 the left, 1 the right). */
function join(uid: string, side: number, now: number) {
  const cur = sideOf(uid);
  if (cur === side) return;
  const holder = table.sides[side];
  if (holder && holder !== uid && (here.has(holder) || now - table.seen[side] < TAKE_MS)) {
    return out?.to(uid, { op: 'note', text: here.has(holder) ? `${nameOf(holder)} is sitting there.` : `That is ${nameOf(holder)}'s chair: it is kept for them a while.` });
  }
  if (cur >= 0) {
    if (going()) return out?.to(uid, { op: 'note', text: 'You are already playing this game.' });
    table.sides[cur] = null; table.names[cur] = '';
  }
  // taking over a game whose other player has gone too: an abandoned game, so a fresh board (nobody's record changes)
  if (going() && gone(1 - side, now)) {
    table.game = null;
    table.sides[1 - side] = null;
    table.names[1 - side] = '';
  }
  table.sides[side] = uid;
  table.names[side] = nameOf(uid);
  table.seen[side] = now;
  // both chairs sat, no game going: a new one starts (the colours change round after each game)
  if (table.sides[0] && table.sides[1] && !going()) newGame(now, table.game ? (1 - table.white) as 0 | 1 : 0);
  keepTable();
}

function leave(uid: string) {
  const s = sideOf(uid);
  if (s < 0) return;
  const g = table.game;
  if (g && !g.end && g.ply >= 2) {
    // getting up from a game under way (by the button) is resigning it
    chess.move(g, colourOf(table, s), { a: 'resign' }, Math.random);
    table.at = Date.now();
    finish(g);
  } else if (g && !g.end) table.game = null;
  table.sides[s] = null;
  table.names[s] = '';
  keepTable();
}

function move(uid: string, d: Record<string, unknown>, now: number) {
  const g = table.game, s = sideOf(uid);
  if (!g || g.end || s < 0) return;
  if (!table.sides[0] || !table.sides[1]) return out?.to(uid, { op: 'note', text: 'Wait for somebody to sit down opposite.' });
  const colour = colourOf(table, s);
  const from = num(d.from), to = num(d.to);
  const promo = typeof d.promo === 'string' && 'qrbn'.includes(d.promo) && d.promo.length === 1 ? d.promo : undefined;
  const piece = Number.isInteger(from) && from >= 0 && from < 64 ? g.b[from] : '.';
  const target = Number.isInteger(to) && to >= 0 && to < 64 ? g.b[to] : '.';
  const why = chess.move(g, colour, { from, to, promo }, Math.random);
  if (why) return out?.to(uid, { op: 'note', text: why });
  table.seen[s] = now;
  table.at = now;
  const pawn = piece.toLowerCase() === 'p';
  if (pawn && (to >> 3 === 0 || to >> 3 === 7)) achieve.award(uid, 'chessQueen');
  if (pawn && target === '.' && (from & 7) !== (to & 7)) achieve.award(uid, 'chessPassant');
  out?.all({ op: 'move', by: uid, from, to, took: target !== '.' || (pawn && (from & 7) !== (to & 7)), check: !g.end && inCheck(g), text: g.log[g.log.length - 1] ?? '' });
  if (g.end) finish(g);
  keepTable();
}

/** Resign, offer a draw, accept or turn one down. */
function act(uid: string, a: 'resign' | 'offer' | 'accept' | 'decline', now: number) {
  const g = table.game, s = sideOf(uid);
  if (!g || g.end || s < 0) return;
  if (a !== 'resign' && (!table.sides[0] || !table.sides[1])) return;
  if (a === 'offer' && g.offer !== null) return out?.to(uid, { op: 'note', text: g.offer === colourOf(table, s) ? 'Your offer of a draw stands.' : 'They have offered you a draw: accept it, or play on.' });
  const why = chess.move(g, colourOf(table, s), { a }, Math.random);
  if (why) return out?.to(uid, { op: 'note', text: why });
  table.seen[s] = now;
  table.at = now;
  if (a === 'offer') out?.all({ op: 'offer', by: uid, text: `${nameOf(uid)} offers a draw.` });
  if (a === 'decline') out?.all({ op: 'offer', by: uid, text: `${nameOf(uid)} would rather play on.` });
  if (g.end) finish(g);
  keepTable();
}

// ── the rest of the room ──

function openDoor(uid: string, now: number) {
  const was = door > now;
  door = Math.max(door, now + DOOR_MS);
  if (!was) {
    out?.all({ op: 'door', by: uid, name: nameOf(uid) });
    achieve.award(uid, 'librarySecret');
  }
}

function pullBook(uid: string, now: number) {
  const seen = pulled.get(uid) ?? [];
  // the hidden door's book turns up now and then among the others
  if (Math.random() < 1 / 50) {
    out?.to(uid, { op: 'book', title: SECRET[0], author: SECRET[1], line: SECRET[2], secret: true });
    openDoor(uid, now);
    achieve.count(uid, 'libraryBooks');
    return;
  }
  let k = Math.floor(Math.random() * BOOKS.length);
  for (let i = 0; i < 20 && seen.includes(k); i++) k = Math.floor(Math.random() * BOOKS.length);
  seen.push(k);
  while (seen.length > 24) seen.shift();
  pulled.set(uid, seen);
  const [title, author, line] = BOOKS[k];
  out?.to(uid, { op: 'book', title, author, line });
  achieve.count(uid, 'libraryBooks');
}

// ── the tick ──

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  let changed = false;
  for (const s of [0, 1]) {
    const uid = table.sides[s];
    if (uid && here.has(uid)) table.seen[s] = now;
  }
  // a game nobody has touched in a week, its players gone: cleared away
  if (table.game && now - table.at > STALE_MS && !table.sides.some((u) => u && here.has(u))) {
    table = { sides: [null, null], names: ['', ''], seen: [0, 0], white: 0, game: null, at: 0 };
    keepTable();
    changed = true;
  }
  // sat at the table with no game going and gone from the library: the chair is free again
  if (!going()) {
    for (const s of [0, 1]) {
      const uid = table.sides[s];
      if (uid && !here.has(uid) && now - table.seen[s] > SEAT_FREE_MS) { table.sides[s] = null; table.names[s] = ''; keepTable(); changed = true; }
    }
  }
  if (ladder.ride && now - ladder.ride.at > RIDE_MS + 1500) { ladder = { x: ladder.ride.x1, ride: null }; changed = true; }
  if (changed || now - lastTold > 30_000) tell();
}

// ── messages ──

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  switch (d.op) {
    case 'join': {
      const side = num(d.side);
      if (side !== 0 && side !== 1) return;
      if (!often(uid, 'join', 800, now)) return;
      join(uid, side, now);
      return tell();
    }
    case 'leave': {
      if (!often(uid, 'leave', 800, now)) return;
      leave(uid);
      return tell();
    }
    case 'move': {
      if (!often(uid, 'move', 150, now)) return;
      move(uid, d, now);
      return tell();
    }
    case 'resign': case 'offer': case 'accept': case 'decline': {
      if (!often(uid, 'act', 600, now)) return;
      act(uid, d.op, now);
      return tell();
    }
    case 'again': {                                             // a new game, the same two (the colours change round)
      const s = sideOf(uid);
      if (s < 0 || !table.sides[0] || !table.sides[1] || going() || !often(uid, 'again', 1500, now)) return;
      newGame(now, table.game ? (1 - table.white) as 0 | 1 : 0);
      keepTable();
      return tell();
    }
    case 'close': {                                             // the other player has gone: clear the board, no result
      const s = sideOf(uid);
      if (s < 0 || !going()) return;
      if (!gone(1 - s, now)) return out.to(uid, { op: 'note', text: `${table.names[1 - s] || 'They'} might be back: their chair is kept for them a while.` });
      table.game = null;
      table.sides[1 - s] = null;
      table.names[1 - s] = '';
      keepTable();
      out.all({ op: 'over', winner: -1, text: `${nameOf(uid)} puts the chessmen back in the box: the other player has gone.` });
      return tell();
    }
    case 'book': {                                              // a book pulled off a shelf
      if (!often(uid, 'book', 1200, now)) return;
      return pullBook(uid, now);
    }
    case 'secret': {                                            // the book that sits proud of the others
      if (!often(uid, 'secret', 1500, now)) return;
      out.to(uid, { op: 'book', title: SECRET[0], author: SECRET[1], line: SECRET[2], secret: true });
      openDoor(uid, now);
      return tell();
    }
    case 'keep': {                                              // sat in the nook: the door stays open
      if (door <= now || !often(uid, 'keep', 4000, now)) return;
      door = Math.max(door, now + 30_000);
      return tell();
    }
    case 'globe': {
      if (now - globe.at < GLOBE_MS + 400 || !often(uid, 'globe', 2000, now)) return;
      const place = Math.floor(Math.random() * PLACES.length);
      globe = { at: now, from: globeFrame(globe, now), turns: GLOBE_FRAMES * 3 + Math.floor(Math.random() * GLOBE_FRAMES), place, by: uid };
      achieve.note(uid, 'globePlaces', PLACES[place]);
      out.all({ op: 'globe', by: uid, name: nameOf(uid) });
      return tell();
    }
    case 'ride': {                                              // along the ladder's rail, to the other end
      if (ladder.ride || !often(uid, 'ride', 1500, now)) return;
      const x0 = ladder.x;
      const x1 = x0 - LADDER.x0 < (LADDER.x1 - LADDER.x0) / 2 ? LADDER.x1 : LADDER.x0;
      ladder = { x: x1, ride: { by: uid, x0, x1, at: now } };
      out.save('ladder', x1);
      achieve.award(uid, 'libraryLadder');
      return tell();
    }
  }
}

// ── saved state ──

const PIECES = /^[PNBRQKpnbrqk.]$/;
function okGame(g: unknown): Chess | null {
  if (!g || typeof g !== 'object') return null;
  const s = g as Chess;
  if (!Array.isArray(s.b) || s.b.length !== 64 || !s.b.every((p) => typeof p === 'string' && PIECES.test(p))) return null;
  if (s.b.filter((p) => p === 'K').length !== 1 || s.b.filter((p) => p === 'k').length !== 1) return null;
  const end = s.end && typeof s.end === 'object' && Array.isArray(s.end.winners) && typeof s.end.text === 'string'
    ? { winners: s.end.winners.filter((w) => w === 0 || w === 1), text: s.end.text } : null;
  return {
    b: s.b.slice(), white: s.white !== false, castle: typeof s.castle === 'string' ? s.castle.replace(/[^KQkq]/g, '') : '',
    ep: Number.isInteger(s.ep) && s.ep >= -1 && s.ep < 64 ? s.ep : -1,
    half: Number.isInteger(s.half) && s.half >= 0 ? s.half : 0, ply: Number.isInteger(s.ply) && s.ply >= 0 ? s.ply : 0,
    seen: s.seen && typeof s.seen === 'object' ? Object.fromEntries(Object.entries(s.seen).filter(([, v]) => Number.isInteger(v))) : {},
    log: Array.isArray(s.log) ? s.log.filter((x) => typeof x === 'string').slice(-200) : [],
    last: Array.isArray(s.last) && s.last.length === 2 && s.last.every((v) => Number.isInteger(v) && v >= 0 && v < 64) ? [s.last[0], s.last[1]] : null,
    offer: s.offer === 0 || s.offer === 1 ? s.offer : null, taken: typeof s.taken === 'string' ? s.taken.replace(/[^PNBRQpnbrq]/g, '') : '',
    end,
  };
}

function load(o: FitOut) {
  const t = o.load<Table | null>('table', null);
  const okUid = (v: unknown) => (typeof v === 'string' && v ? v : null);
  if (t && Array.isArray(t.sides) && t.sides.length === 2) {
    table = {
      sides: [okUid(t.sides[0]), okUid(t.sides[1])],
      names: [String(t.names?.[0] ?? ''), String(t.names?.[1] ?? '')],
      seen: [Number(t.seen?.[0]) || 0, Number(t.seen?.[1]) || 0],
      white: t.white === 1 ? 1 : 0,
      game: okGame(t.game),
      at: Number(t.at) || Date.now(),
    };
  }
  const r = o.load<Record<string, Rec>>('records', {});
  records = {};
  if (r && typeof r === 'object') {
    for (const [uid, v] of Object.entries(r)) {
      if (v && typeof v.name === 'string') records[uid] = { uid, name: v.name, w: Math.max(0, Number(v.w) || 0), l: Math.max(0, Number(v.l) || 0), d: Math.max(0, Number(v.d) || 0) };
    }
  }
  const lx = Number(o.load<number>('ladder', LADDER.x0));
  ladder = { x: Number.isFinite(lx) ? Math.max(LADDER.x0, Math.min(LADDER.x1, lx)) : LADDER.x0, ride: null };
}

const game: FitGame = {
  start(o) {
    out = o;
    load(o);
    setInterval(tick, 1000).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    if (!here.has(uid)) return null;
    const s = sideOf(uid);
    if (s >= 0 && going()) return { game: 'Chess', waiting: false, says: 'playing chess' };
    if (s >= 0) return { game: 'Chess', waiting: true };
    return null;
  },
  going: () => (going() ? 'Chess' : null),
};
export default game;
