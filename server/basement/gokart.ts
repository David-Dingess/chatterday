// The go-kart track (scripts/basement/gokart.py draws it; client/src/basement/gokart.tsx is the page; the numbers and
// rules both use are in client/src/basement/gokart-logic.ts).
//
// Six karts in the pits. Somebody stood in a kart's box asks for it ('enter'): if it is free (and they have none), it
// is theirs. Their page drives it and says where it is eight times a second ('pos': where, which way, how fast,
// and when by its own clock); the server passes that on to everybody (op 'pos') and times the laps from it with its own
// copy of the timer (gokart-logic.ts lapStep): a lap counts when the line is crossed with every sector of the track
// passed in order since the last time, and not when the kart went further between two places than it could have, or
// the lap's time does not add up against the server's own clock, or it is quicker than the track allows. Each person's
// best lap is kept (with their name and the date) and the ten best are the leaderboard; a new track record is said
// for everybody.
//
// A race: anybody driving calls one ('race'). Everybody driving then is in it: put on the grid in the order they
// called or got in, the lights go red, red, red and then green after a pause nobody can know; whoever is off their
// box before green has jumped the start (three seconds added). Three laps; the finishing order and times are said, and
// the winner's wins are counted (kept) when somebody else in it did a lap or more. Anybody who leaves is out of it.
//
// No reset(): the records must come back after a restart, and so must who is in which kart and where it was (saved as
// it changes, a few seconds apart at most while they drive): a restart leaves everybody in their kart, given a minute
// for their page to come back before it is parked. A race going at the time is called off. Karts whose drivers have
// gone, or have said nothing for a while, are put back in their boxes in the tick; a race nobody is left in ends.
import { BITES, FOODS, fmt, GO_PAUSE, GRID, JUMP, JUMP_PEN, lapStep, MIN_LAP, newTimer, RACE_LAPS, reach, RED_MS, SLOTS, topTen } from '../../client/src/basement/gokart-logic.ts';
import type { Best, Entrant, Race, Timer, Track } from '../../client/src/basement/gokart-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** A kart whose driver has said nothing for this long is put back in its box. */
const SILENT_MS = 20_000;
/** A finished race's results stay up this long; a race stops this long after its winner is in, or after RACE_MAX. */
const DONE_MS = 20_000, AFTER_WIN_MS = 45_000, RACE_MAX = 4 * 60_000;
/** After a restart, a driver is left in their kart this long for their page to come back. */
const GRACE_MS = 60_000;
/** Where the karts are is saved at most this often while they move. */
const SAVE_WHERE_MS = 3000;
/** How far the time a lap took by the driver's clock may fall short of what passed on the server's (ms, and a share). */
const CLOCK_SLACK = 400, CLOCK_SHARE = 0.01;

let out: FitOut;
let karts: (string | null)[] = SLOTS.map(() => null);
let best: Record<string, Best> = {};
let wins: Record<string, number> = {};
let race: Race | null = null;
let raceId = 0;
let last = '', lastAt = 0;
/** The snack shack's food in people's hands (kept: a restart leaves it there), and since when each holder has been away. */
let food: Record<string, { k: number; b: number; at: number }> = {};
const awayAt = new Map<string, number>(), biteAt = new Map<string, number>();
/** Food is dropped once its holder has been gone this long, or after this long in any case. */
const FOOD_AWAY_MS = 90_000, FOOD_MAX_MS = 30 * 60_000;
/** Per driver: their lap timer, the last place they said (their clock and ours), when they got in, and where they are
 *  expected next (just put somewhere: in their box, or on the grid), so that jump is not a jump. */
type Driver = { k: number; tm: Timer; t: number; srv: number; x: number; y: number; h: number; since: number; expect: { x: number; y: number } | null; lapSrv: number | null; laps: number;
  /** (brought back after a restart: left in until then however quiet, and its last place said for the page to start from) */
  grace?: number };
const drivers = new Map<string, Driver>();
let hornAt: Record<string, number> = {};
/** playing() is working out whether somebody is here just now (see there). */
let asking = false;

const where = () => karts.map((id) => { const d = id ? drivers.get(id) : undefined; return d && (!d.expect || d.grace) ? [Math.round(d.x * 10) / 10, Math.round(d.y * 10) / 10, Math.round(d.h * 1000) / 1000] : null; });
const state = (): Track => ({ karts, best, wins, race, where: where(), last, lastAt, now: Date.now(), food });
const tell = () => out.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const num = (v: unknown, lo: number, hi: number) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? n : null; };

function seatOf(uid: string) { return karts.indexOf(uid); }

/** Who is in which kart, and where it is: kept, so a restart puts them back in it. */
let savedWhere = '', savedAt = 0;
function saveKarts() {
  const w = where();
  const v = karts.map((id, k) => (id ? { uid: id, where: w[k] ?? (drivers.get(id) ? [drivers.get(id)!.x, drivers.get(id)!.y, drivers.get(id)!.h] : null) } : null));
  const text = JSON.stringify(v);
  savedAt = Date.now();
  if (text === savedWhere) return;
  savedWhere = text;
  out.save('karts', v);
}

/** Somebody gets out (or is put out): the kart back in its box, out of any race. */
function park(uid: string, why = '') {
  const k = seatOf(uid);
  if (k >= 0) karts[k] = null;
  drivers.delete(uid);
  if (k >= 0) saveKarts();
  if (race && race.phase !== 'done') {
    const e = race.entrants.find((x) => x.uid === uid);
    if (e && e.fin == null) e.dnf = true;
  }
  if (why) say(why);
}

function enter(uid: string, k: number) {
  if (!Number.isInteger(k) || k < 0 || k >= SLOTS.length) return;
  if (seatOf(uid) === k) return tell();                       // (theirs already: a page reloaded)
  if (karts[k]) { out.to(uid, { op: 'note', text: `${out.nameOf(karts[k]!)} is in that one.` }); out.to(uid, { op: 'refused', k }); return; }
  if (seatOf(uid) >= 0) park(uid);
  karts[k] = uid;
  const [x, y] = SLOTS[k];
  const now = Date.now();
  drivers.set(uid, { k, tm: newTimer(x, y, 0), t: -1, srv: now, x, y, h: 0, since: now, expect: { x, y }, lapSrv: null, laps: 0 });
  saveKarts();
  tell();
}

/** A lap done: kept if it is their best, and said for everybody if it is the track's. A lap in `doubt` (it took the
 *  corners harder than a kart can: a shove from another kart can do that) still counts in a race, but not for the
 *  records. */
function lapDone(uid: string, d: Driver, ms: number, doubt = '') {
  const name = out.nameOf(uid);
  d.laps++;
  const prev = best[uid]?.ms ?? Infinity;
  const record = Object.values(best).reduce((m, b) => Math.min(m, b.ms), Infinity);
  let note = '';
  if (doubt) out.to(uid, { op: 'lap', ms, spoilt: doubt, doubt: 1 });
  else achieve.count(uid, 'kartLaps');
  if (!doubt && ms < prev) {
    best[uid] = { ms, at: Date.now(), name };
    out.save('best', best);
    if (ms < record) {
      note = `${name} set a new track record: ${fmt(ms)}`;
      achieve.award(uid, 'kartRecord');
      say(note);
      out.all({ op: 'note', text: note, record: true });
    }
  }
  const rank = topTen(best).findIndex(([id]) => id === uid);
  if (!doubt) out.to(uid, { op: 'lap', ms, pb: ms < prev, record: ms < record, rank });
  if (race && race.phase === 'go') {
    const e = race.entrants.find((x) => x.uid === uid);
    if (e && e.fin == null && !e.dnf) {
      e.laps++;
      e.best = Math.min(e.best ?? Infinity, ms);
      if (e.laps >= RACE_LAPS) {
        e.fin = Math.round(Date.now() - (race.go ?? Date.now()) + (e.pen ?? 0));
        race.first ??= Date.now();
        const place = race.entrants.filter((x) => x.fin != null).length;
        say(`${name} finishes ${['first', 'second', 'third', 'fourth', 'fifth', 'sixth'][place - 1]}: ${fmt(e.fin)}`);
      }
    }
  }
  tell();
}

function pos(uid: string, d: Record<string, unknown>) {
  const dr = drivers.get(uid);
  if (!dr || seatOf(uid) !== dr.k) return;
  const x = num(d.x, 0, 528), y = num(d.y, 0, 334), h = num(d.h, -100, 100), v = num(d.v, -200, 200), t = num(d.at, 0, 1e13);
  if (x == null || y == null || h == null || v == null || t == null) return;
  const srv = Date.now();
  if (dr.t >= 0 && t <= dr.t) return;                          // (old news, or the same again)
  let bad = '';
  if (dr.expect) {                                              // just put somewhere: the first place must be there
    if (Math.hypot(x - dr.expect.x, y - dr.expect.y) > 40) return;
    dr.expect = null;
    dr.grace = undefined;
    dr.tm = newTimer(x, y, t);
  } else if (dr.t >= 0) {
    const dtc = t - dr.t, dts = srv - dr.srv;
    if (Math.hypot(x - dr.x, y - dr.y) > reach(dtc)) bad = 'jumped';
    else if (dtc > dts + 2500) bad = 'its clock ran ahead';
  }
  if (bad) dr.tm.bad = bad;
  const r = lapStep(dr.tm, x, y, t);
  if (r.crossed != null) {
    const startedSrv = dr.lapSrv;
    dr.lapSrv = srv;
    if (r.lap != null) {
      const took = startedSrv == null ? null : srv - startedSrv;
      if (r.lap < MIN_LAP) out.to(uid, { op: 'lap', ms: r.lap, spoilt: 'quicker than a kart can go' });
      else if (took != null && took - r.lap > CLOCK_SLACK + r.lap * CLOCK_SHARE) out.to(uid, { op: 'lap', ms: r.lap, spoilt: 'the time did not add up' });
      else lapDone(uid, dr, r.lap, r.doubt ?? '');
    } else if (r.spoilt && startedSrv != null) out.to(uid, { op: 'lap', spoilt: r.spoilt });
  }
  // jumping the start: off the grid box before green
  if (race && race.phase !== 'go' && race.phase !== 'done') {
    const e = race.entrants.find((q) => q.uid === uid);
    if (e && !e.jump && race.phase === 'lights') {
      const g = GRID[e.slot];
      if (Math.hypot(x - g[0], y - g[1]) > JUMP) { e.jump = true; e.pen = JUMP_PEN; say(`${out.nameOf(uid)} jumped the start! (+${JUMP_PEN / 1000}s)`); tell(); }
    }
  }
  dr.t = t; dr.srv = srv; dr.x = x; dr.y = y; dr.h = h;
  out.all({ op: 'pos', by: uid, k: dr.k, x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, h: Math.round(h * 1000) / 1000, v: Math.round(v * 10) / 10,
    at: Math.round(t), sl: d.sl ? 1 : 0 });
}

function callRace(uid: string) {
  if (seatOf(uid) < 0) return;
  if (race && race.phase !== 'done') { out.to(uid, { op: 'note', text: 'There is a race on already.' }); return; }
  const now = Date.now();
  // everybody driving, the caller first, then in the order they got in
  const in_ = [...drivers.entries()].filter(([id]) => seatOf(id) >= 0 && out.present().includes(id)).sort((a, b) => (a[0] === uid ? -1 : b[0] === uid ? 1 : a[1].since - b[1].since));
  const entrants: Entrant[] = in_.map(([id, dr], slot) => ({ uid: id, k: dr.k, slot, laps: 0 }));
  race = { id: ++raceId, phase: 'grid', at: now, reds: 0, entrants };
  for (const e of entrants) {
    const dr = drivers.get(e.uid)!;
    const [x, y] = GRID[e.slot];
    dr.expect = { x, y };
    dr.lapSrv = null;
  }
  say(`${out.nameOf(uid)} called a race: ${entrants.length === 1 ? 'a race against the clock' : `${entrants.length} on the grid`}. ${RACE_LAPS} laps.`);
  out.all({ op: 'grid', id: race.id, slots: Object.fromEntries(entrants.map((e) => [e.uid, e.slot])) });
  tell();
}

/** Ten times a second while a race is on (and every second otherwise): the lights, the end of a race, drivers gone. */
function tick() {
  const now = Date.now(), here = new Set(out.present());
  let changed = false;
  for (const [uid] of drivers) {
    const dr = drivers.get(uid)!;
    if (dr.grace && now < dr.grace) continue;                    // (back after a restart: their page has a minute)
    if (!here.has(uid) || (now - dr.srv > SILENT_MS)) { park(uid); changed = true; }
  }
  karts = karts.map((id) => (id && !drivers.has(id) ? ((changed = true), null) : id));
  if (race) {
    const r = race;
    if (r.phase === 'grid' && now - r.at > 1800) { r.phase = 'lights'; r.at = now; r.reds = 1; changed = true; }
    else if (r.phase === 'lights') {
      const reds = Math.min(3, 1 + Math.floor((now - r.at) / RED_MS));
      if (reds !== r.reds) { r.reds = reds; changed = true; }
      r.go ??= r.at + 2 * RED_MS + RED_MS + GO_PAUSE[0] + Math.random() * (GO_PAUSE[1] - GO_PAUSE[0]);
      if (now >= r.go) {
        r.phase = 'go'; r.at = now; r.go = now; changed = true;
        out.all({ op: 'green', id: r.id });
      }
    } else if (r.phase === 'go') {
      const live = r.entrants.filter((e) => !e.dnf && e.fin == null && seatOf(e.uid) >= 0);
      if (!live.length || (r.first && now - r.first > AFTER_WIN_MS) || now - r.at > RACE_MAX) {
        for (const e of live) e.dnf = true;
        r.phase = 'done'; r.at = now; changed = true;
        const done = r.entrants.filter((e) => e.fin != null).sort((a, b) => a.fin! - b.fin!);
        // (a win counts when somebody else in it did a lap or more: not when the others all went out at the start)
        if (done.length && r.entrants.some((e) => e.uid !== done[0].uid && e.laps >= 1)) {
          wins[done[0].uid] = (wins[done[0].uid] ?? 0) + 1;
          out.save('wins', wins);
          achieve.award(done[0].uid, 'kartWin');
          say(`${out.nameOf(done[0].uid)} wins the race in ${fmt(done[0].fin)}!`);
        } else if (done.length) say(`${out.nameOf(done[0].uid)} did the three laps in ${fmt(done[0].fin)}.`);
        else say('The race is off: nobody finished.');
      }
    } else if (r.phase === 'done' && now - r.at > DONE_MS) { race = null; changed = true; }
    if (r.phase !== 'done' && r.entrants.every((e) => e.dnf) && r.phase !== 'go') { race = null; changed = true; }
  }
  // food: dropped once its holder has been gone a while (not at once: a restart brings people back in pieces)
  let foodGone = false;
  for (const [uid, f] of Object.entries(food)) {
    if (here.has(uid)) awayAt.delete(uid); else if (!awayAt.has(uid)) awayAt.set(uid, now);
    if (now - (awayAt.get(uid) ?? now) > FOOD_AWAY_MS || now - f.at > FOOD_MAX_MS) { delete food[uid]; awayAt.delete(uid); foodGone = true; }
  }
  if (foodGone) { out.save('food', food); changed = true; }
  if (drivers.size && now - savedAt >= SAVE_WHERE_MS) saveKarts();
  if (changed) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (d.op === 'pos') return pos(uid, d);                       // (only a driver: and drivers who leave are parked in the tick)
  if (!out.present().includes(uid)) return;                     // (only somebody at the track, online)
  const now = Date.now();
  switch (d.op) {
    case 'enter': return enter(uid, Number(d.k));
    case 'park': { if (seatOf(uid) < 0) return; park(uid); return tell(); }
    case 'race': return callRace(uid);
    case 'horn': {
      const k = seatOf(uid);
      if (k < 0 || now - (hornAt[uid] ?? 0) < 900) return;
      hornAt[uid] = now;
      out.all({ op: 'horn', by: uid, k });
      return;
    }
    case 'food': {                                              // the snack shack: something to eat, in your hand
      const k = num(d.k, 0, FOODS.length - 1);
      if (k == null || !Number.isInteger(k) || seatOf(uid) >= 0) return;
      const f = food[uid];
      if (f && f.b < BITES && now - f.at < 2000) return;        // (a double click)
      food[uid] = { k, b: 0, at: now };
      out.save('food', food);
      return tell();
    }
    case 'bite': {
      const f = food[uid];
      if (!f || seatOf(uid) >= 0 || now - (biteAt.get(uid) ?? 0) < 600) return;
      f.b++; biteAt.set(uid, now);
      if (f.b >= BITES) delete food[uid];
      out.save('food', food);
      return tell();
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    const b = o.load<Record<string, Best>>('best', {});
    best = {};
    if (b && typeof b === 'object') for (const [id, v] of Object.entries(b)) if (v && Number.isFinite(v.ms) && v.ms >= MIN_LAP) best[id] = { ms: v.ms, at: Number(v.at) || 0, name: String(v.name ?? '') };
    const w = o.load<Record<string, number>>('wins', {});
    wins = {};
    if (w && typeof w === 'object') for (const [id, v] of Object.entries(w)) if (Number.isFinite(v) && v > 0) wins[id] = Math.floor(v);
    // who was in which kart before a restart: back in it, where it was, for a minute while their page comes back
    const ff = o.load<Record<string, { k: number; b: number; at: number }>>('food', {});
    food = {};
    if (ff && typeof ff === 'object') for (const [id, v] of Object.entries(ff)) if (v && Number.isInteger(v.k) && v.k >= 0 && v.k < FOODS.length && Number.isInteger(v.b) && v.b >= 0 && v.b < BITES) food[id] = { k: v.k, b: v.b, at: Number(v.at) || Date.now() };
    const kk = o.load<unknown>('karts', null);
    karts = SLOTS.map(() => null);
    drivers.clear();
    const now = Date.now();
    if (Array.isArray(kk)) kk.slice(0, SLOTS.length).forEach((v, k) => {
      const e = v as { uid?: unknown; where?: unknown } | null;
      if (!e || typeof e.uid !== 'string' || !e.uid || karts.includes(e.uid)) return;
      const w = Array.isArray(e.where) ? e.where.map(Number) : [];
      const [x, y, h] = w.length === 3 && w.every(Number.isFinite) && w[0] >= 0 && w[0] <= 528 && w[1] >= 0 && w[1] <= 334 ? w : [SLOTS[k][0], SLOTS[k][1], 0];
      karts[k] = e.uid;
      drivers.set(e.uid, { k, tm: newTimer(x, y, 0), t: -1, srv: now, x, y, h, since: now, expect: { x, y }, lapSrv: null, laps: 0, grace: now + GRACE_MS });
    });
    savedWhere = JSON.stringify(kk);
    setInterval(() => { if (race && race.phase !== 'done') tick(); }, 100).unref?.();
    setInterval(tick, 1000).unref?.();
  },
  hello: () => state(),
  message,
  // (whether they are still here is asked of out.present(), which works out everybody's presence, which asks every game
  // what each person is playing: asked again from inside that, it answers from the seat alone, or each question asks
  // the next and the server spins on it, as it did on the first try)
  playing: (uid) => {
    if (seatOf(uid) < 0) return null;
    if (!asking) {
      asking = true;
      let here = false;
      try { here = !!out?.present().includes(uid); } finally { asking = false; }
      if (!here) return null;
    }
    const racing = !!race && race.phase !== 'done' && race.entrants.some((e) => e.uid === uid && !e.dnf && e.fin == null);
    return { game: 'Go-karts', waiting: false, says: racing ? 'racing' : 'karting' };
  },
  going: () => (race && race.phase !== 'done' ? 'a kart race' : karts.some(Boolean) ? 'karting' : null),
};
export default game;
