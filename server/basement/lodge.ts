// The ski lodge (scripts/basement/lodge.py draws it; client/src/basement/lodge.tsx is the page; the rules and numbers
// both share are in client/src/basement/lodge-logic.ts).
//
// The server keeps:
//   - Nine men's morris at the window table: who sits each side, the game going (every move checked here, by the
//     rules in lodge-logic.ts), saved after every move so a restart or an evening away leaves it where it was. A side
//     whose player has been out of the lodge for AWAY_MS may be taken by somebody else, who plays on (or, when the other
//     player has gone too, starts a fresh board); the one left at the table may clear the board then, with no result. Wins, losses and
//     draws per person, saved: the trophy shelf.
//   - The fire: how much wood is on it (it burns down slowly; a log thrown on flares it up for everybody).
//   - The piano: one pianist at a time (whoever sat down at it and played last), whose notes are sent on to everybody
//     in the lodge to hear.
//
// No reset(): the game, the records and the fire must come back after a restart.
import {
  AWAY_MS, BATCH_MAX, FIRE_LOG, fuelAt, KEYS, newMorris, play, PIANO_IDLE, STALE_MS, voided,
} from '../../client/src/basement/lodge-logic.ts';
import type { Lodge, Morris, Rec, Table } from '../../client/src/basement/lodge-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const TOP = 12;
let out: FitOut | null = null;
let table: Table = { game: null, sides: [null, null], names: ['', ''], seen: [0, 0] };
let records: Record<string, Rec> = {};
let fire = { fuel: 0.7, at: Date.now(), flare: 0, by: '' };
let pianist: string | null = null;
let pianoAt = 0;
let lastTold = 0;
/** Who is here (as of the last tick: playing() must never ask out.present()). */
let here = new Set<string>();
const lastAt = new Map<string, Map<string, number>>();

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

function top(): Rec[] {
  return Object.values(records).sort((a, b) => b.w - a.w || a.l - b.l || b.d - a.d || a.name.localeCompare(b.name)).slice(0, TOP);
}
function state(): Lodge {
  return { now: Date.now(), table, top: top(), fire, pianist };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
const keepTable = () => out?.save('table', table);
const keepFire = () => out?.save('fire', fire);

// ── morris ──

function sideOf(uid: string): number { return table.sides[0] === uid ? 0 : table.sides[1] === uid ? 1 : -1; }
/** A side's player has been out of the lodge for AWAY_MS (or nobody sits it). */
const gone = (side: number, now: number) => { const u = table.sides[side]; return !u || (!here.has(u) && now - table.seen[side] >= AWAY_MS); };

function record(uid: string, what: 'w' | 'l' | 'd') {
  const r = records[uid] ?? { uid, name: nameOf(uid), w: 0, l: 0, d: 0 };
  r.name = nameOf(uid);
  r[what]++;
  records[uid] = r;
}

function finish(g: Morris) {
  const [a, b] = table.sides;
  if (!g.over || !a || !b || a === b) return;
  const name0 = (s: number) => table.names[s] || 'Somebody';
  // a game given up before the men are all laid is no result: no record, no achievements (a friend resigning on move one
  // handed the other a win, and Not a Scratch with it, as often as they liked)
  if (voided(g)) {
    out?.all({ op: 'morrisOver', winner: -1, why: 'void', text: `${name0(1 - g.over.winner)} gives up before the men are all laid: no result.` });
    return;
  }
  const w = g.over.winner;
  if (w < 0) { record(a, 'd'); record(b, 'd'); }
  else { record(table.sides[w]!, 'w'); record(table.sides[1 - w]!, 'l'); }
  out?.save('records', records);
  for (const uid of [a, b]) achieve.count(uid, 'morrisGames');
  if (w >= 0) {
    const winner = table.sides[w]!;
    achieve.count(winner, 'morrisWins');
    // (these two for a game played out, not one the other gave up)
    if (g.over.why !== 'resign' && g.lost[w] === 0) achieve.award(winner, 'morrisClean');
    if (g.over.why !== 'resign' && g.board.filter((v) => v === w).length === 3 && g.hand[w] === 0) achieve.award(winner, 'morrisFly');
  }
  const name = (s: number) => table.names[s] || 'Somebody';
  const text = w < 0 ? `${name(0)} and ${name(1)} draw at nine men's morris: fifty moves and no mill.`
    : `${name(w)} beats ${name(1 - w)} at nine men's morris${g.over.why === 'resign' ? ` (${name(1 - w)} resigns)` : g.over.why === 'stuck' ? ': not a move left to make' : ''}.`;
  out?.all({ op: 'morrisOver', winner: w, why: g.over.why, text });
}

/** Sit a side (0 birch, 1 walnut). */
function join(uid: string, side: number, now: number) {
  const cur = sideOf(uid);
  if (cur === side) return;
  const holder = table.sides[side];
  if (holder && holder !== uid) {
    // held by somebody: theirs unless they have been out of the lodge a while
    if (here.has(holder) || now - table.seen[side] < AWAY_MS) {
      return out?.to(uid, { op: 'note', text: `${nameOf(holder)} is sitting ${side ? 'walnut' : 'birch'}.` });
    }
  }
  if (cur >= 0) {
    // (switching sides mid-game is not on: leave the game first)
    if (table.game && !table.game.over) return out?.to(uid, { op: 'note', text: 'You are already playing this game.' });
    table.sides[cur] = null; table.names[cur] = '';
  }
  // taking over a game whose other player has gone too: an abandoned game, so a fresh board (nobody's record changes)
  const g0 = table.game;
  if (g0 && !g0.over && gone(1 - side, now)) {
    table.game = null;
    table.sides[1 - side] = null;
    table.names[1 - side] = '';
  }
  table.sides[side] = uid;
  table.names[side] = nameOf(uid);
  table.seen[side] = now;
  // both sides sat, no game going: a new one starts
  if (table.sides[0] && table.sides[1] && (!table.game || table.game.over)) {
    const first = table.game ? (1 - table.game.first) as 0 | 1 : 0;
    table.game = newMorris(first, now);
    out?.all({ op: 'morrisStart', first });
  }
  keepTable();
}

function leave(uid: string) {
  const s = sideOf(uid);
  if (s < 0) return;
  const g = table.game;
  if (g && !g.over && g.moves > 0) {
    // getting up from a game going is resigning it
    g.over = { winner: (1 - s) as 0 | 1, why: 'resign' };
    g.at = Date.now();
    finish(g);
  } else if (g && !g.over) table.game = null;
  table.sides[s] = null;
  table.names[s] = '';
  keepTable();
}

function move(uid: string, d: Record<string, unknown>, now: number) {
  const g = table.game, s = sideOf(uid);
  if (!g || s < 0 || !table.sides[0] || !table.sides[1]) return;
  const intent: { from?: number; to?: number; take?: number } = {};
  if (d.take !== undefined) intent.take = num(d.take);
  else { intent.from = num(d.from); intent.to = num(d.to); }
  const r = play(g, s, intent, now);
  if (typeof r === 'string') return out?.to(uid, { op: 'note', text: r });
  table.game = r;
  table.seen[s] = now;
  if (r.last && r.last.mill >= 2 && intent.take === undefined) achieve.award(uid, 'morrisDouble');
  out?.all({ op: 'morrisMove', by: uid, side: s, last: r.last, take: r.take });
  if (r.over) finish(r);
  keepTable();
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
  // a game nobody has touched in a day, its players gone: cleared away
  if (table.game && now - table.game.at > STALE_MS && !table.sides.some((u) => u && here.has(u))) {
    table = { game: null, sides: [null, null], names: ['', ''], seen: [0, 0] };
    keepTable();
    changed = true;
  }
  // sat at the table with no game and gone from the lodge: the seat is free again
  if (!table.game || table.game.over) {
    for (const s of [0, 1]) {
      const uid = table.sides[s];
      if (uid && !here.has(uid) && now - table.seen[s] > AWAY_MS) { table.sides[s] = null; table.names[s] = ''; keepTable(); changed = true; }
    }
  }
  if (pianist && (!here.has(pianist) || now - pianoAt > PIANO_IDLE)) { pianist = null; changed = true; }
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
    case 'close': {                                             // the other player has gone: clear the board, no result
      const s = sideOf(uid), g = table.game;
      if (s < 0 || !g || g.over) return;
      if (!gone(1 - s, now)) return out.to(uid, { op: 'note', text: `${table.names[1 - s] || 'They'} might be back: wait a little before clearing the board.` });
      table.game = null;
      table.sides[1 - s] = null;
      table.names[1 - s] = '';
      keepTable();
      out.all({ op: 'morrisOver', winner: -1, why: 'closed', text: `${nameOf(uid)} clears the morris board: the other player has gone.` });
      return tell();
    }
    case 'resign': {
      const s = sideOf(uid), g = table.game;
      if (s < 0 || !g || g.over) return;
      g.over = { winner: (1 - s) as 0 | 1, why: 'resign' };
      g.at = now;
      finish(g);
      keepTable();
      return tell();
    }
    case 'again': {                                             // a new game, the same two (the other side starts)
      const s = sideOf(uid), g = table.game;
      if (s < 0 || !table.sides[0] || !table.sides[1] || (g && !g.over) || !often(uid, 'again', 1500, now)) return;
      const first = g ? (1 - g.first) as 0 | 1 : 0;
      table.game = newMorris(first, now);
      out.all({ op: 'morrisStart', first });
      keepTable();
      return tell();
    }
    case 'log': {                                               // a log on the fire
      if (!often(uid, 'log', 2500, now)) return;
      const f = fuelAt(fire, now);
      fire = { fuel: Math.min(1, f + FIRE_LOG), at: now, flare: now, by: uid };
      keepFire();
      out.all({ op: 'log', by: uid, name: nameOf(uid), full: f + FIRE_LOG > 1 });
      achieve.count(uid, 'lodgeLogs', 1, 20_000);
      return tell();
    }
    case 'notes': {                                             // the piano: a batch of keys and when in it
      const ks = Array.isArray(d.ks) ? d.ks : null;
      if (!ks || !ks.length || ks.length > BATCH_MAX || !often(uid, 'notes', 120, now)) return;
      if (pianist && pianist !== uid && here.has(pianist) && now - pianoAt < PIANO_IDLE) {
        return out.to(uid, { op: 'note', text: `${nameOf(pianist)} is at the piano.` });
      }
      const notes: [number, number][] = [];
      for (const n of ks) {
        if (!Array.isArray(n)) return;
        const k = num(n[0]), t = num(n[1]);
        if (!Number.isInteger(k) || k < 0 || k >= KEYS || !(t >= 0 && t <= 2000)) return;
        notes.push([k, Math.round(t)]);
      }
      const was = pianist;
      pianist = uid;
      pianoAt = now;
      out.all({ op: 'notes', by: uid, ks: notes });
      achieve.count(uid, 'pianoNotes', notes.length);
      if (was !== uid) tell();
      return;
    }
    case 'unpiano': {                                           // got up from the piano
      if (pianist === uid) { pianist = null; tell(); }
      return;
    }
  }
}

function load(o: FitOut) {
  const t = o.load<Table | null>('table', null);
  const okUid = (v: unknown) => (typeof v === 'string' && v ? v : null);
  if (t && Array.isArray(t.sides) && t.sides.length === 2) {
    const g = t.game;
    const good = !g || (Array.isArray(g.board) && g.board.length === 24 && g.board.every((v) => v === -1 || v === 0 || v === 1)
      && Array.isArray(g.hand) && g.hand.every((h) => Number.isInteger(h) && h >= 0 && h <= 9) && (g.turn === 0 || g.turn === 1));
    table = {
      game: good && g ? { ...g, lost: Array.isArray(g.lost) ? g.lost : [0, 0], last: g.last ?? null, over: g.over ?? null, quiet: Number(g.quiet) || 0, moves: Number(g.moves) || 0, first: g.first === 1 ? 1 : 0, at: Number(g.at) || Date.now() } : null,
      sides: [okUid(t.sides[0]), okUid(t.sides[1])],
      names: [String(t.names?.[0] ?? ''), String(t.names?.[1] ?? '')],
      seen: [Number(t.seen?.[0]) || 0, Number(t.seen?.[1]) || 0],
    };
  }
  const r = o.load<Record<string, Rec>>('records', {});
  records = {};
  if (r && typeof r === 'object') {
    for (const [uid, v] of Object.entries(r)) {
      if (v && typeof v.name === 'string') records[uid] = { uid, name: v.name, w: Math.max(0, Number(v.w) || 0), l: Math.max(0, Number(v.l) || 0), d: Math.max(0, Number(v.d) || 0) };
    }
  }
  const f = o.load<typeof fire | null>('fire', null);
  if (f && Number.isFinite(Number(f.fuel)) && Number.isFinite(Number(f.at))) fire = { fuel: Math.max(0, Math.min(1, Number(f.fuel))), at: Number(f.at), flare: 0, by: '' };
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
    const s = sideOf(uid), g = table.game;
    if (s >= 0 && g && !g.over) return { game: "Nine men's morris", waiting: false, says: "playing nine men's morris" };
    if (pianist === uid) return { game: 'The piano', waiting: false, says: 'playing the piano' };
    if (s >= 0) return { game: "Nine men's morris", waiting: true };
    return null;
  },
  going: () => (table.game && !table.game.over ? "Nine men's morris" : null),
};
export default game;
