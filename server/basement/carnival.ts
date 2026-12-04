// The carnival midway (scripts/basement/carnival.py draws it; client/src/basement/carnival.tsx is the page; the rules both
// share are in client/src/basement/carnival-logic.ts).
//
// Three booth games, one player at each at a time, the server deciding every outcome and everybody seeing the attempt:
//   the high striker: the page shows the marker running up and down its strip (the server's clock: when the go began,
//     where the marker started) and says when the click came; the server checks that against its own clock, reads where
//     the marker was, and says how hard the blow was and which rung the puck reached (the top one rings the bell);
//   balloon darts: the page says where the pointer was and when; the server adds the aim's wobble at that moment (a
//     figure of eight it alone sets going) and an unsteady hand, and pops whatever balloon is there. They stay popped
//     until the wall is restocked;
//   the ring toss: the page says how the ring was pulled back; the server works out where it lands, with an unsteady
//     hand, and whether it rings a neck.
// Tickets are paid out for all of it, kept per person for good, and spent at the prize stall (the buyer's name goes on
// the prize's tag). The arcade next door pays out the same tickets: tickets(uid) and award(uid, n, why) below.
//
// The Ferris wheel turns by the clock alone (carnival-logic.ts); the server only says who is riding which gondola, from
// boarding at the bottom until the car is back down a turn later. ZOLTAN gives each person a fortune a day.
//
// No reset(): what is kept must come back after a restart. A go whose player has gone, or that nobody has touched for a
// while, is cleared in the tick; so is a rider who has gone.
import {
  balloonAt, boardable, bottomOf, cycleOf, DARTS, dayOf, FORTUNES, GAME_NAME, GONDOLAS, RESET_MS, marker, blow, newCard, PER_GONDOLA,
  PRIZES, rideEnds, RINGS, aimOf, ringOf, isGold, RUNG_TICKETS, RUNGS, rungOf, standing, STRIKE, wobble,
} from '../../client/src/basement/carnival-logic.ts';
import type { Card, Carnival, Game, Go, Rider, Tag } from '../../client/src/basement/carnival-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** How far a page's "when" may be from the server's own reading: behind it (the click took a while to arrive) and ahead
 *  of it (its clock runs a little fast). Outside that, the server's own reading is used. */
const LAG_BEHIND = 450, LAG_AHEAD = 60;
/** A go nobody has touched for this long is put away; one that is over stays on show this long. */
const IDLE_MS = 25_000, SHOW_MS = { striker: 3800, darts: 3000, rings: 6000 } as const;   // (the rings stay on their bottles a while)
/** A wall with popped balloons nobody has thrown at for this long is restocked anyway. */
const RESTOCK_IDLE = 3 * 60_000;
const GAMES: Game[] = ['striker', 'darts', 'rings'];

let out: FitOut | null = null;
let goes: Carnival['goes'] = { striker: null, darts: null, rings: null };
let popped: boolean[] = [];
let golds: number[] = [];
let riders: Record<string, Rider> = {};
let cards: Record<string, Card> = {};
let tags: Record<string, Tag> = {};
let last = '', lastAt = 0, bell = 0;
let goId = 0;
const touched: Record<Game, number> = { striker: 0, darts: 0, rings: 0 };
let dartsAt = 0;
const fortuneAt = new Map<string, number>();
/** Tickets paid out before the module had its `out` (the arcade's, at start-up): paid once it has. */
const owed: { uid: string; n: number; why: string }[] = [];
/** Riders not here just now, since when; dropped after AWAY_MS. */
const away = new Map<string, number>();
const AWAY_MS = 20_000;
let dirty = false;

const N_BALLOONS = DARTS.COLS * DARTS.ROWS;
function restock() {
  popped = Array.from({ length: N_BALLOONS }, () => false);
  golds = [];
  while (golds.length < DARTS.GOLDS) { const i = Math.floor(Math.random() * N_BALLOONS); if (!golds.includes(i)) golds.push(i); }
}
restock();

function state(): Carnival {
  return { goes, popped, golds, riders, cards, tags, last, lastAt, bell, now: Date.now() };
}
const tell = () => out?.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const nameOf = (uid: string) => out?.nameOf(uid) || cards[uid]?.name || 'Somebody';
function card(uid: string): Card {
  const c = (cards[uid] ??= newCard(nameOf(uid)));
  const n = out?.nameOf(uid);
  if (n) c.name = n;
  return c;
}
const keep = () => { if (!out) return; out.save('cards', cards); out.save('tags', tags); dirty = false; };
/** Who is riding the wheel is kept too: a restart mid-ride leaves them up in their car (the ride runs by the clock). */
const keepRiders = () => out?.save('riders', riders);
const gauss = () => { let u = 0, v = 0; while (u === 0) u = Math.random(); while (v === 0) v = Math.random(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const r2 = (n: number) => Math.round(n * 100) / 100;
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
function pay(uid: string, n: number) {
  if (n <= 0) return;
  const c = card(uid);
  c.tickets += n; c.won += n;
  dirty = true;
}
/** The page's reading of how long into a go something happened, if it is near enough the server's own; else the
 *  server's own. */
function when(said: unknown, own: number) {
  const s = num(said);
  return Number.isFinite(s) && s >= 0 && s <= own + LAG_AHEAD && s >= own - LAG_BEHIND ? s : own;
}
const mineGo = (uid: string) => GAMES.find((g) => { const x = goes[g]; return !!x && x.by === uid && !x.end; });

/** The tickets somebody has in hand (for the boardwalk arcade's prize counter, server/basement/arcade.ts). */
export function tickets(uid: string): number {
  return cards[uid]?.tickets ?? 0;
}
/** Pays somebody tickets from elsewhere (the arcade's games): n of them (a whole number, 1 to 1000), `why` said to them.
 *  Returns what they then have. */
export function award(uid: string, n: number, why = ''): number {
  const k = Math.round(Number(n));
  if (typeof uid !== 'string' || !uid || !Number.isFinite(k) || k < 1 || k > 1000) return tickets(uid);
  if (!out) { owed.push({ uid, n: k, why }); return tickets(uid) + owed.filter((o) => o.uid === uid).reduce((a, o) => a + o.n, 0); }
  pay(uid, k);
  keep();
  out.to(uid, { op: 'note', text: `+${k} ticket${k === 1 ? '' : 's'}${why ? ` (${why})` : ''}: you have ${card(uid).tickets}.` });
  tell();
  return card(uid).tickets;
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody at the carnival, online)
  const o = out;
  const who = nameOf(uid);
  switch (d.op) {
    case 'go': {                                                // stood at a booth: a go, please
      const game = d.game as Game;
      if (!GAMES.includes(game)) return;
      const g = goes[game];
      if (g && !g.end && g.by !== uid) { o.to(uid, { op: 'note', text: `${nameOf(g.by)} is having a go at the ${GAME_NAME[game].toLowerCase()}.` }); return; }
      if (g && !g.end && g.by === uid) return;                  // (going already)
      if (g?.end && now - g.end < RESET_MS[game]) return;       // (the booth is being set up again)
      const was = mineGo(uid);
      if (was) goes[was] = null;                                // (one game at a time: that one is dropped)
      const id = ++goId;
      if (game === 'striker') goes.striker = { id, game, by: uid, at: now, ph: Math.round(Math.random() * 100) / 100 };
      else if (game === 'darts') goes.darts = { id, game, by: uid, at: now, ph: Math.round(Math.random() * 628) / 100, darts: [], pops: 0 };
      else goes.rings = { id, game, by: uid, at: now, rings: [], ringers: 0 };
      touched[game] = now;
      card(uid);
      return tell();
    }
    case 'swing': {                                             // the high striker: the mallet comes down
      const g = goes.striker;
      if (!g || g.by !== uid || g.end || g.sw) return;
      const own = now - g.at;
      const ms = when(d.ms, own);
      if (ms < STRIKE.READY) return;                            // (the marker has not started)
      const m = marker(ms, g.ph);
      let h = blow(m);
      if (h < 1) h = Math.max(0, Math.min(0.985, h + gauss() * 0.012));
      const rung = rungOf(h);
      g.sw = { ms: Math.round(ms), m: Math.round(m * 1000) / 1000, h: Math.round(h * 1000) / 1000, rung, at: now };
      g.end = now;
      touched.striker = now;
      const c = card(uid);
      pay(uid, RUNG_TICKETS[rung]);
      if (h > c.strike) c.strike = h;
      if (rung === RUNGS.length - 1) {
        c.bells++; bell = now;
        achieve.award(uid, 'bell');
        say(`DING! ${who} rang the bell: ${RUNGS[rung]}`);
        o.all({ op: 'bell', by: uid });
      } else if (rung >= 5) say(`${who} hit ${RUNGS[rung]} on the high striker`);
      keep();
      return tell();
    }
    case 'dart': {                                              // balloon darts: a dart thrown
      const g = goes.darts;
      if (!g || g.by !== uid || g.end || g.darts.length >= DARTS.THROWS) return;
      const ax = num(d.ax), ay = num(d.ay);
      if (!(ax >= -1.5 && ax <= DARTS.COLS + 0.5 && ay >= -1.5 && ay <= DARTS.ROWS + 0.5)) return;
      const lastD = g.darts[g.darts.length - 1];
      if (lastD && now - lastD.at < DARTS.FLY + 150) return;    // (one at a time: the last is still flying)
      const own = now - g.at;
      const w = wobble(when(d.ms, own), g.ph);
      const x = ax + w.x + gauss() * DARTS.JIT, y = ay + w.y + gauss() * DARTS.JIT;
      let hit = -1, best = DARTS.R;
      for (let i = 0; i < N_BALLOONS; i++) {
        if (popped[i]) continue;
        const b = balloonAt(i), dd = Math.hypot(b.x - x, b.y - y);
        if (dd <= best) { best = dd; hit = i; }
      }
      if (hit >= 0) {
        popped[hit] = true; g.pops++;
        const gold = golds.includes(hit);
        pay(uid, gold ? DARTS.GOLD_PAY : DARTS.PAY);
        if (gold) say(`${who} popped a GOLD balloon!`);
      }
      g.darts.push({ ax: r2(ax), ay: r2(ay), x: r2(x), y: r2(y), hit, at: now });
      touched.darts = now; dartsAt = now;
      if (g.darts.length >= DARTS.THROWS) {
        g.end = now;
        const c = card(uid);
        if (g.pops === DARTS.THROWS) { pay(uid, DARTS.ALL3); achieve.award(uid, 'darts3'); say(`${who} popped three from three!`); }
        if (g.pops > c.darts) c.darts = g.pops;
        keep();
      }
      return tell();
    }
    case 'ring': {                                              // the ring toss: a ring thrown
      const g = goes.rings;
      if (!g || g.by !== uid || g.end || g.rings.length >= RINGS.THROWS) return;
      const px = num(d.px), py = num(d.py);
      if (!(Math.abs(px) <= 400 && Math.abs(py) <= 400) || Math.hypot(px, py) < RINGS.MIN) return;
      const lastR = g.rings[g.rings.length - 1];
      if (lastR && now - lastR.at < RINGS.FLY + 200) return;
      const aim = aimOf(px, py);
      const x = aim.x + gauss() * RINGS.SX, z = aim.z + gauss() * RINGS.SZ;
      const res = ringOf(x, z);
      if (res.out === 'ringer') {
        // (a ring already on that neck: this one lands on top of it and drops off)
        if (g.rings.some((q) => q.out === 'ringer' && q.b === res.b)) res.out = 'rim';
        else {
          g.ringers++;
          const gold = isGold(res.b);
          pay(uid, gold ? RINGS.GOLD_PAY : RINGS.PAY);
          say(gold ? `${who} ringed the GOLD bottle!` : `${who} got a ringer!`);
          achieve.award(uid, 'ringToss');
          if (gold) achieve.award(uid, 'goldBottle');
        }
      }
      g.rings.push({ px: r2(px), py: r2(py), x: r2(x), z: r2(z), out: res.out, b: res.b, at: now });
      touched.rings = now;
      if (g.rings.length >= RINGS.THROWS) {
        g.end = now;
        const c = card(uid);
        if (g.ringers > c.rings) c.rings = g.ringers;
        keep();
      } else if (res.out === 'ringer') keep();
      return tell();
    }
    case 'quit': {                                              // walked away from a booth
      const game = mineGo(uid);
      if (!game) return;
      goes[game] = null;
      return tell();
    }
    case 'board': {                                             // the Ferris wheel: into the car at the bottom
      if (riders[uid]) return;
      if (!boardable(now)) { o.to(uid, { op: 'note', text: 'Wait for the wheel to stop.', wheel: 'wait' }); return; }
      const c = cycleOf(now), g = bottomOf(c);
      const inIt = Object.values(riders).filter((r) => r.g === g && rideEnds(r.c) > now);
      if (inIt.length >= PER_GONDOLA) { o.to(uid, { op: 'note', text: 'That car is full: wait for the next one.', wheel: 'wait' }); return; }
      const s = [0, 1].find((k) => !inIt.some((r) => r.s === k)) ?? 0;
      riders[uid] = { g, s, c };
      card(uid).rides++;
      dirty = true;
      keepRiders();
      return tell();
    }
    case 'alight': {                                            // getting off before a whole turn: only at the bottom
      const r = riders[uid];
      if (!r) return;
      if (!(standing(now) && bottomOf(cycleOf(now)) === r.g)) { o.to(uid, { op: 'note', text: 'You are up in the air: sit tight till your car comes round.' }); return; }
      delete riders[uid];
      keepRiders();
      o.to(uid, { op: 'off' });
      return tell();
    }
    case 'buy': {                                               // the prize stall
      const p = PRIZES.find((q) => q.id === d.prize);
      if (!p) return;
      const c = card(uid);
      if (c.tickets < p.price) { o.to(uid, { op: 'note', text: `The ${p.name.toLowerCase()} is ${p.price} tickets: you have ${c.tickets}.` }); return; }
      c.tickets -= p.price; c.spent += p.price;
      c.prizes[p.id] = (c.prizes[p.id] ?? 0) + 1;
      if (p.price >= 200) achieve.award(uid, 'bigPrize');
      tags[p.id] = { by: uid, name: c.name, at: now, n: (tags[p.id]?.n ?? 0) + 1 };
      say(`${who} won the ${p.name.toLowerCase()}!`);
      o.all({ op: 'prize', by: uid, prize: p.id, big: p.price >= 200 });
      keep();
      return tell();
    }
    case 'fortune': {                                           // ZOLTAN: one fortune a day
      if (now - (fortuneAt.get(uid) ?? 0) < 1500) return;
      fortuneAt.set(uid, now);
      const c = card(uid), day = dayOf(now);
      const again = c.fortune?.day === day;
      if (!again) { c.fortune = { day, k: Math.floor(Math.random() * FORTUNES.length) }; keep(); }
      o.to(uid, { op: 'fortune', k: c.fortune!.k, again });
      o.all({ op: 'zoltan', by: uid });
      return;
    }
  }
}
/** Four times a second: goes whose player has gone (or that have been left) are put away, finished ones cleared once
 *  they have been on show, the balloon wall restocked when it runs low, riders let off at the bottom. */
function tick() {
  if (!out) return;
  const now = Date.now(), here = new Set(out.present());
  let changed = false;
  const nRiders = Object.keys(riders).length;
  for (const game of GAMES) {
    const g: Go | null = goes[game];
    if (!g) continue;
    const over = g.end ? now - g.end > SHOW_MS[game] : !here.has(g.by) || now - touched[game] > IDLE_MS || (game === 'striker' && now - g.at > STRIKE.GIVE_UP);
    if (!over && here.has(g.by)) continue;
    if (game === 'striker' && !g.end && now - g.at > STRIKE.GIVE_UP && here.has(g.by)) out.to(g.by, { op: 'note', text: 'You put the mallet down.' });
    goes[game] = null;
    changed = true;
    if (game === 'darts' && popped.filter((p) => !p).length < DARTS.RESTOCK_AT) { restock(); say('The balloon wall is restocked.'); }
  }
  if (!goes.darts && popped.some(Boolean) && now - dartsAt > RESTOCK_IDLE) { restock(); changed = true; }
  for (const [uid, r] of Object.entries(riders)) {
    if (now >= rideEnds(r.c)) { delete riders[uid]; away.delete(uid); out.to(uid, { op: 'off' }); changed = true; continue; }
    // (somebody not here is given a while to come back before their ride is dropped: straight after a restart nobody
    //  has reconnected yet, and a rider must not fall out of the air for that)
    if (!here.has(uid)) {
      if (!away.has(uid)) away.set(uid, now);
      if (now - away.get(uid)! > AWAY_MS) { delete riders[uid]; away.delete(uid); changed = true; }
      continue;
    }
    away.delete(uid);
  }
  if (changed && Object.keys(riders).length !== nRiders) keepRiders();
  for (const [uid, t] of fortuneAt) if (now - t > 60_000) fortuneAt.delete(uid);
  if (dirty) keep();
  if (changed) tell();
}

const game: FitGame = {
  start(o) {
    out = o;
    const saved = o.load<Record<string, Card>>('cards', {});
    cards = saved && typeof saved === 'object' ? saved : {};
    for (const c of Object.values(cards)) {
      for (const f of ['tickets', 'won', 'spent', 'strike', 'bells', 'darts', 'rings', 'rides'] as const) c[f] = Number(c[f]) || 0;
      if (!c.prizes || typeof c.prizes !== 'object') c.prizes = {};
    }
    const t = o.load<Record<string, Tag>>('tags', {});
    tags = t && typeof t === 'object' ? t : {};
    const rs = o.load<Record<string, Rider>>('riders', {});
    const t0 = Date.now();
    riders = {};
    if (rs && typeof rs === 'object') for (const [uid, r] of Object.entries(rs)) {
      if (r && Number.isInteger(r.g) && r.g >= 0 && r.g < GONDOLAS && (r.s === 0 || r.s === 1) && Number.isInteger(r.c) && rideEnds(r.c) > t0) riders[uid] = { g: r.g, s: r.s, c: r.c };
    }
    keepRiders();
    for (const a of owed.splice(0)) pay(a.uid, a.n);
    if (dirty) keep();
    setInterval(tick, 250).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    const g = mineGo(uid);
    if (g) return { game: 'The midway', waiting: false, says: 'playing the midway' };
    if (riders[uid] && !away.has(uid)) return { game: 'The Ferris wheel', waiting: false, says: 'riding the Ferris wheel' };
    return null;
  },
  going: () => (GAMES.some((g) => goes[g] && !goes[g]!.end) ? 'The midway' : null),
};
export default game;
