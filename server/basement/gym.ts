// The home gym (scripts/basement/gym.py draws it; client/src/basement/gym.tsx is the page; the rules both share are in
// client/src/basement/gym-logic.ts).
//
// Three things, one person at each at a time, the server deciding every result on its own clock and everybody seeing it:
//   the bench press: { op: 'bench', weight } starts a set; { op: 'press', at } is a click (the server lays it against the
//     bottom or the top of the rep under way); { op: 'spot', at } is the spotter's save; { op: 'rack' } ends the set.
//   the heavy bag: { op: 'bag' } starts; { op: 'punch', k, at } is a punch (0 jab, 1 cross, 2 hook, 3 uppercut);
//     { op: 'bagoff' } stops.
//   the treadmill: { op: 'run' } starts the belt; { op: 'step', f, at } a footfall (0 left, 1 right); { op: 'runoff' }
//     hops off.
// The small things: { op: 'scale' } (a reading, to them alone), { op: 'chalk' } and { op: 'speed' } (a puff, a rattle,
// for everybody to see), { op: 'fan' } (the wall fan on or off, kept).
//
// Kept for good (out.save): everybody's best estimated one-rep max, longest combination and miles run, and whether the
// fan is on. No reset(): what is kept must come back after a restart; a go whose person has gone is ended in the tick.
import {
  barAt, beats, benchCap, bottomOf, CALL_MS, callOf, e1rm, ID, LAG_AHEAD, LAG_BEHIND, LIFT_OFF, makeRound, MAX_REPS, milesAt, MISSED,
  noBoards, paceAt, PAUSE, repParams, ROUND_GAP, RUN_LEAD, SHOW_MS, SPOT_MS, STEP_GAIN, stepWin, STUMBLE, topOf,
  topBag, topBench, topRun, W_MAX, W_MIN, W_STEP, WRONG_FOOT,
} from '../../client/src/basement/gym-logic.ts';
import type { BagGo, BenchSet, Boards, Gym, Rep, Run } from '../../client/src/basement/gym-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { floorOf } from '../floor.ts';
import { achieve } from '../achievements.ts';

let out: FitOut | null = null;
let bench: BenchSet | null = null;
let bag: BagGo | null = null;
let run: Run | null = null;
let boards: Boards = noBoards();
let fan = true;
const lastSmall = new Map<string, number>();
let lastTell = 0, tellSoon = false;

const state = (): Gym => ({ now: Date.now(), bench, bag, run, boards, fan });
function tell() { lastTell = Date.now(); tellSoon = false; out?.all({ state: state() }); }
const keep = () => out?.save('boards', boards);
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || 'Somebody';
const first = (uid: string) => nameOf(uid).trim().split(/\s+/)[0] || 'Somebody';
/** The page's reading of when something happened, if near enough the server's own; else the server's own. */
function when(said: unknown, own: number) {
  const s = num(said);
  return Number.isFinite(s) && s <= own + LAG_AHEAD && s >= own - LAG_BEHIND ? s : own;
}
const say = (text: string) => out?.all({ op: 'say', text, at: Date.now() });
const mine = (uid: string) => (bench && !bench.end && bench.by === uid ? 'bench' : bag && !bag.end && bag.by === uid ? 'bag' : run && !run.end && run.by === uid ? 'run' : '');

// ── the bench press ──
function newRep(s: BenchSet, k: number, at: number): Rep {
  const p = repParams(s.weight, k, s.row, Math.random(), Math.random());
  return { k, s: at, ...p };
}
function verdict(err: number, w: number) {
  const a = Math.abs(err);
  return a <= w * 0.3 ? 'perfect' : 'good';
}
function endSet(how: 'rack' | 'pinned' | 'max' | 'left', now: number) {
  const s = bench;
  if (!s || s.end) return;
  const est = e1rm(s.weight, s.reps);
  s.end = { at: now, how, e1rm: est };
  const uid = s.by;
  if (s.reps >= 1) {
    achieve.count(uid, 'gymSets');
    if (s.weight >= 225) achieve.award(uid, 'gym225');
    if (s.weight >= 315) achieve.award(uid, 'gym315');
    const had = boards.bench[uid];
    const best = topBench(boards)[0];
    if (!had || est > had.e1rm) {
      boards.bench[uid] = { name: s.name, e1rm: est, weight: s.weight, reps: s.reps, at: now };
      keep();
      if (!best || (est > best[1].e1rm)) {
        if (best && best[0] !== uid) say(`New house record on the bench: ${first(uid)}, ${s.weight} for ${s.reps} (about ${est} for one)!`);
        else if (!best) say(`First record on the bench: ${first(uid)}, ${s.weight} for ${s.reps} (about ${est} for one).`);
        else say(`${first(uid)} breaks their own house record on the bench: about ${est} for one.`);
        achieve.award(uid, 'gymRecord');
      } else out?.to(uid, { op: 'note', text: `A new personal record: ${s.weight} for ${s.reps}, about ${est} for one.` });
    }
  }
  if (how === 'pinned') achieve.award(uid, 'gymPinned');
}
function failSet(s: BenchSet, now: number) {
  s.fail = { at: now, from: barAt(s, now) };
}
/** Resolves a click (or, at = null, a click that never came) against the bottom or top of the rep under way. */
function resolve(s: BenchSet, at: number | null, now: number) {
  const r = s.rep;
  const target = r.b === undefined ? bottomOf(r) : topOf(r);
  let err: number | null = null;
  if (at !== null) {
    const e = at - target;
    if (Math.abs(e) <= r.w) err = Math.round(e);
    s.said = { at: now, what: err === null ? (e < 0 ? 'early' : 'late') : verdict(e, r.w) };
  } else s.said = { at: now, what: 'miss' };
  if (r.b === undefined) r.b = err; else r.t = err;
  if (err === null) { s.grinds++; s.row++; } else s.row = 0;
  if (s.row >= 2) { failSet(s, now); return; }
  if (r.t !== undefined) {
    // the rep is up: counted, and the next begins after a breath at the top (unless the set is done)
    s.reps++;
    if (s.reps >= MAX_REPS) { endSet('max', now); return; }
    s.rep = newRep(s, s.reps, Math.max(topOf(r), now) + PAUSE);
  }
}
function benchTick(now: number) {
  const s = bench;
  if (!s) return false;
  if (s.end) { if (now - s.end.at > SHOW_MS) { bench = null; return true; } return false; }
  if (s.fail && s.fail.saved == null) {
    if (now - s.fail.at > SPOT_MS) { s.said = { at: now, what: 'pinned' }; endSet('pinned', now); return true; }
    return false;
  }
  const r = s.rep;
  if (now < r.s) return false;
  const target = r.b === undefined ? bottomOf(r) : topOf(r);
  if (now > target + r.w) { resolve(s, null, now); return true; }
  return false;
}

// ── the heavy bag ──
function bagTick(now: number) {
  const g = bag;
  if (!g) return false;
  if (g.end) { if (now - g.end.at > SHOW_MS) { bag = null; return true; } return false; }
  const next = g.notes.find((n) => n.hit === undefined);
  if (next && now > next.t + g.w) { next.hit = null; endBag('miss', now); return true; }
  if (!next) {
    // the round is landed: a longer one after a breath
    const lastT = g.notes[g.notes.length - 1].t;
    if (now > lastT + g.w + 50 && g.best < g.len) { g.best = g.len; return true; }
    if (now > lastT + ROUND_GAP) { nextRound(g, now); return true; }
  }
  return false;
}
function nextRound(g: BagGo, now: number) {
  g.round++;
  const r = makeRound(g.round, now, Math.random);
  g.at = now; g.notes = r.notes; g.w = r.w; g.len = r.len;
  out?.all({ op: 'call', by: g.by, text: callOf(r.notes), at: now });
}
function endBag(how: 'miss' | 'wrong' | 'early' | 'left' | 'quit', now: number) {
  const g = bag;
  if (!g || g.end) return;
  g.end = { at: now, how, len: g.best };
  const uid = g.by;
  if (g.best >= 8) achieve.award(uid, 'gymCombo8');
  if (g.best >= 12) achieve.award(uid, 'gymCombo12');
  if (g.best < 3) return;
  const had = boards.bag[uid], best = topBag(boards)[0];
  if (!had || g.best > had.len) {
    boards.bag[uid] = { name: g.name, len: g.best, at: now };
    keep();
    if (!best || g.best > best[1].len) {
      say(best && best[0] !== uid ? `New house record on the heavy bag: ${first(uid)} lands a ${g.best}-punch combination!` : `${first(uid)} lands a ${g.best}-punch combination on the heavy bag: the house record.`);
      achieve.award(uid, 'gymRecord');
    } else out?.to(uid, { op: 'note', text: `A new personal best on the bag: ${g.best} punches.` });
  }
}

// ── the treadmill ──
function runTick(now: number) {
  const r = run;
  if (!r) return false;
  if (r.end) { if (now - r.end.at > SHOW_MS) { run = null; return true; } return false; }
  let changed = false;
  for (let guard = 0; guard < 20; guard++) {
    const b = beats(r.at, r.n + 1), t = b[r.n], w = stepWin(paceAt(t - r.at - RUN_LEAD), t - r.at - RUN_LEAD);
    if (now <= t + w) break;
    r.n++; r.p -= MISSED; r.said = { at: now, what: 'miss' }; changed = true;
    if (r.p <= 0) { endRun('thrown', now); return true; }
  }
  return changed;
}
function endRun(how: 'thrown' | 'off' | 'left', now: number) {
  const r = run;
  if (!r || r.end) return;
  const e = Math.max(0, now - r.at - RUN_LEAD);
  const miles = Math.round(milesAt(e) * 1000) / 1000;
  r.p = Math.max(0, r.p);
  r.end = { at: now, how, miles, mph: Math.round(paceAt(e) * 10) / 10 };
  const uid = r.by;
  if (how === 'thrown') achieve.award(uid, 'gymThrown');
  if (miles <= 0) return;
  achieve.count(uid, 'gymRun100', Math.round(miles * 100));
  const had = boards.run[uid];
  const wasTop = topRun(boards)[0];
  const better = !had || miles > had.best;
  boards.run[uid] = { name: r.name, miles: Math.round(((had?.miles ?? 0) + miles) * 1000) / 1000, best: Math.max(had?.best ?? 0, miles), at: better ? now : had.at };
  keep();
  if (!better) return;
  if ((!wasTop || miles > wasTop[1].best) && miles >= 0.05) {                    // (a few steps is not news for the house)
    say(wasTop && wasTop[0] !== uid ? `New house record on the treadmill: ${first(uid)} runs ${miles.toFixed(2)} miles, up to ${r.end.mph} mph!` : `${first(uid)} sets the treadmill record: ${miles.toFixed(2)} miles, up to ${r.end.mph} mph.`);
    achieve.award(uid, 'gymRecord');
  } else out?.to(uid, { op: 'note', text: `A new personal best on the treadmill: ${miles.toFixed(2)} miles.` });
}

function tick() {
  if (!out) return;
  const now = Date.now();
  // anybody gone from the gym is out of their go
  const here = new Set(out.present());
  if (bench && !bench.end && !here.has(bench.by)) endSet('left', now);
  if (bag && !bag.end && !here.has(bag.by)) endBag('left', now);
  if (run && !run.end && !here.has(run.by)) endRun('left', now);
  const a = benchTick(now), b = bagTick(now), c = runTick(now);
  if (a || b || c || (tellSoon && now - lastTell > 180)) tell();
}

function message(uid: string, d: Record<string, unknown>, o: FitOut) {
  if (!o.present().includes(uid)) return;                          // (only somebody in the gym, online)
  const now = Date.now();
  switch (d.op) {
    case 'bench': {
      const w = W_MIN + Math.round((num(d.weight) - W_MIN) / W_STEP) * W_STEP;
      if (!Number.isFinite(w) || w < W_MIN || w > W_MAX) return;
      const cap = benchCap(boards.bench[uid]?.e1rm ?? 0);
      if (w > cap) return o.to(uid, { op: 'note', text: boards.bench[uid] ? `Work up to it: ${cap} lb is the most you can load for now (25 over your best).` : `Work up to it: start at ${cap} lb or under, then 25 over your best each time.` });
      if (bench && !bench.end && bench.by !== uid) return o.to(uid, { op: 'note', text: `${first(bench.by)} is on the bench. Wait your turn (or spot them).` });
      if (mine(uid) === 'bag') endBag('quit', now);
      if (mine(uid) === 'run') endRun('off', now);
      const s: BenchSet = { by: uid, name: nameOf(uid), weight: w, at: now, rep: { k: 0, s: 0, d1: 0, d2: 0, w: 0 }, reps: 0, grinds: 0, row: 0 };
      s.rep = newRep(s, 0, now + LIFT_OFF);
      bench = s;
      return tell();
    }
    case 'press': {
      const s = bench;
      if (!s || s.end || s.by !== uid || (s.fail && s.fail.saved == null)) return;      // (the bar coming down on them; once spotted, they lift on)
      const at = when(d.at, now);
      if (at < s.rep.s + 150) return;                               // (a click before the bar has started down)
      resolve(s, at, now);
      return tell();
    }
    case 'spot': {
      const s = bench;
      if (!s || s.end || !s.fail || s.fail.saved != null || s.by === uid || s.saved) return;
      const at = when(d.at, now);
      if (at > s.fail.at + SPOT_MS) return;
      s.fail.saved = at; s.fail.by = uid; s.saved = uid;
      s.row = 0;
      s.said = { at: now, what: 'spotted' };
      s.rep = newRep(s, s.reps, now + 900);
      achieve.award(uid, 'gymSpot');
      say(`${first(uid)} spots ${first(s.by)}: saved!`);
      return tell();
    }
    case 'rack': {
      if (!bench || bench.end || bench.by !== uid) return;
      endSet('rack', now);
      return tell();
    }
    case 'bag': {
      if (bag && !bag.end && bag.by !== uid) return o.to(uid, { op: 'note', text: `${first(bag.by)} is on the bag. Wait your turn.` });
      if (bag && !bag.end) return;
      if (mine(uid) === 'bench') endSet('rack', now);
      if (mine(uid) === 'run') endRun('off', now);
      bag = { by: uid, name: nameOf(uid), at: now, round: 0, len: 0, notes: [], w: 0, best: 0 };
      nextRound(bag, now + 300);
      return tell();
    }
    case 'punch': {
      const g = bag;
      const k = num(d.k);
      if (!g || g.end || g.by !== uid || !Number.isInteger(k) || k < 0 || k > 3) return;
      const at = when(d.at, now);
      const next = g.notes.find((n) => n.hit === undefined);
      if (!next) return;
      if (at < next.t - 2.5 * g.w) return;                          // (well before the beat: a feint, not counted)
      const err = at - next.t;
      if (Math.abs(err) > g.w) { next.hit = null; endBag(err < 0 ? 'early' : 'miss', now); return tell(); }
      if (k !== next.k) { next.hit = null; endBag('wrong', now); return tell(); }
      next.hit = Math.round(err);
      o.all({ op: 'thud', k, at: now, p: 1 - Math.abs(err) / g.w });
      return tell();
    }
    case 'bagoff': {
      if (!bag || bag.end || bag.by !== uid) return;
      endBag('quit', now);
      return tell();
    }
    case 'run': {
      if (run && !run.end && run.by !== uid) return o.to(uid, { op: 'note', text: `${first(run.by)} is on the treadmill. Wait your turn.` });
      if (run && !run.end) return;
      if (mine(uid) === 'bench') endSet('rack', now);
      if (mine(uid) === 'bag') endBag('quit', now);
      run = { by: uid, name: nameOf(uid), at: now, p: 0.6, n: 0 };
      return tell();
    }
    case 'step': {
      const r = run;
      const f = num(d.f);
      if (!r || r.end || r.by !== uid || (f !== 0 && f !== 1)) return;
      const at = when(d.at, now);
      const b = beats(r.at, r.n + 1), t = b[r.n], w = stepWin(paceAt(t - r.at - RUN_LEAD), t - r.at - RUN_LEAD);
      if (at < t - 1.6 * w) {
        if (at > r.at + RUN_LEAD - 400) { r.p -= STUMBLE; r.said = { at: now, what: 'stumble' }; }
      } else {
        const err = Math.abs(at - t);
        if (err > w) { r.p -= MISSED; r.said = { at: now, what: 'late' }; }
        else if (f !== r.n % 2) { r.p -= WRONG_FOOT; r.said = { at: now, what: 'wrong foot' }; }
        else { r.p = Math.min(1, r.p + STEP_GAIN * (1 - err / w) + 0.01); r.said = { at: now, what: err < w * 0.35 ? 'perfect' : 'good' }; }
        r.n++;
      }
      if (r.p <= 0) { endRun('thrown', now); return tell(); }
      tellSoon = true;
      return;
    }
    case 'runoff': {
      if (!run || run.end || run.by !== uid) return;
      endRun('off', now);
      return tell();
    }
    case 'scale': {
      if (now - (lastSmall.get(`s${uid}`) ?? 0) < 1500) return;
      lastSmall.set(`s${uid}`, now);
      achieve.count(uid, 'gymScale');                          // (silent: only the achievement counts it)
      return;
    }
    case 'chalk': case 'speed': {
      const key = `${d.op}${uid}`;
      if (now - (lastSmall.get(key) ?? 0) < 700) return;
      lastSmall.set(key, now);
      return o.all({ op: d.op, by: uid, at: now });
    }
    case 'fan': {
      if (now - (lastSmall.get(`f${uid}`) ?? 0) < 800) return;
      lastSmall.set(`f${uid}`, now);
      fan = !fan;
      o.save('fan', fan);
      return tell();
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    const b = o.load<Boards>('boards', noBoards());
    boards = b && typeof b === 'object' ? { bench: b.bench ?? {}, bag: b.bag ?? {}, run: b.run ?? {} } : noBoards();
    fan = o.load('fan', true) !== false;
    setInterval(tick, 50).unref?.();
  },
  hello: state,
  message,
  playing(uid) {
    // (by the floor alone: out.present() asks everybody's presence, which asks this, round and round)
    if (floorOf(uid) !== ID) return null;
    const m = mine(uid);
    if (m === 'bench') return { game: 'gym', waiting: false, says: 'on the bench' };
    if (m === 'bag') return { game: 'gym', waiting: false, says: 'on the heavy bag' };
    if (m === 'run') return { game: 'gym', waiting: false, says: 'on the treadmill' };
    return null;
  },
};
export default game;
// (for the scratch tests)
export const _test = { state, tick, get bench() { return bench; }, get bag() { return bag; }, get run() { return run; } };
void CALL_MS;
