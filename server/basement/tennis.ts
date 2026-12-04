// The tennis court (scripts/basement/tennis.py draws it; client/src/basement/tennis.tsx is the page; the court's numbers,
// the ball's flight and the judging of a swing are in client/src/basement/tennis-logic.ts, the same on both).
//
// Two ends. Somebody stood at an end's spot asks for it ('join'): if it is free it is theirs. Their page moves them about
// their half (W A S D, or a click on their own half) and says where they are eight times a second ('pos'): the server
// keeps that (nobody may be across the court in an instant: a place further than they could have run is cut short) and
// passes it on to everybody. Alone on court, the ball machine feeds them (a 'drill'): every return that lands in the
// court is one more in the run, a miss ends it. With somebody at each end, a match: first to seven, two clear, serving
// as in a tie-break (one, then two each), ends changed every six points.
//
// The ball is the server's. Each shot is a start (where, how fast, when) and the rest follows from it (tennis-logic.ts
// path), so the server rules on every ball from the shot alone: into the net, out, in and not returned before its second
// bounce. A swing ('swing': when, by the page's reading of the server's clock, where the player was and where they
// aimed) is judged by the same function the page uses (strike), against the shot in the air; the server takes the
// page's time only within a window of its own clock and the page's place only within a run of the last it was told.
// The server: a click with the ball in hand tosses it ('toss'), and the swing at the toss is the serve.
//
// Kept and saved (records): wins and losses, the longest rally in a match (with both names), the best run against the
// machine, and which racket each person borrows from the rack. No reset(): those must come back after a restart. A
// player who has gone (left the court, offline, silent for a while) is taken off it in the tick, and their match with
// them; a match nobody has hit a ball in for five minutes is put away.
import { CHANGE_EVERY, clampTo, deuceOf, feed, GRACE, isIn, matchWon, newRecords, path, RACKETS, RUN, serve, serverOf, serveSpot, strike, TOSS_DROP, TO } from '../../client/src/basement/tennis-logic.ts';
import type { Call, Drill, Match, Records, Shot, Tennis, Toss } from '../../client/src/basement/tennis-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** How far a page's "swung at" may be from the server's own reading: behind it (the click took a while to arrive) and
 *  ahead of it (its clock runs a little fast). Outside that, the server's own reading is used. This trusts the page to
 *  say when the click was: fair over a home connection (a swing is judged as it was seen, not as it arrived), but a
 *  doctored page could claim the perfect moment every time. Among friends that is a fair trade; were it not, the
 *  window would have to shrink toward the server's own reading. */
const LAG_BEHIND = 400, LAG_AHEAD = 60;
/** A player whose page has said nothing for this long is taken off court. */
const SILENT_MS = 30_000;
/** One who is not here (gone offline, away, off up the stairs) is given this long to come back before they are taken off. */
const AWAY_MS = 6000;
const absent = new Map<string, number>();
/** A match (or a drill) nobody has swung in for this long is put away. */
const IDLE_MS = 5 * 60_000;
/** How long a point's call stays up before the next serve; longer when the players change ends; a finished match's. */
const POINT_MS = 1700, CHANGE_MS = 3600, OVER_MS = 9000;
/** Between one feed from the machine being done with and the next. */
const FEED_GAP = 1300;

let out: FitOut;
let ends: [string | null, string | null] = [null, null];
let match: Match | null = null;
let drill: Drill | null = null;
let shot: Shot | null = null;
let toss: Toss | null = null;
let call: Call | null = null;
let rec: Records = newRecords();
let last = '', lastAt = 0;
let matchId = 0;
/** What has been ruled on the shot in the air (so it is ruled once): and, for a serve, which court it was served from. */
let ruled = true, deuce = true;
/** Whether the shot in the air has been counted in the rally (once it lands in), and what comes after the call up just
 *  now: the next point, or the same one again (a second serve, a let). */
let counted = false;
let resume: 'next' | 'again' = 'next';
/** Where each player last said they were, and when (by our clock). */
const where = new Map<string, { x: number; y: number; at: number }>();
let lastSwing = 0;
const swungAt = new Map<string, number>();

/** A number from a bell curve (mean 0, spread 1), at most 2.5 either way. */
const gauss = () => { let u = 0, v = 0; while (!u) u = Math.random(); while (!v) v = Math.random(); return Math.max(-2.5, Math.min(2.5, Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v))); };
const state = (): Tennis => ({ ends, match, drill, shot, toss, call, rec, last, lastAt, now: Date.now() });
const tell = () => out.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const keep = () => out.save('records', rec);
const endOf = (uid: string) => ends.indexOf(uid);
const num = (v: unknown, lo: number, hi: number) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? n : null; };
const seed = () => Math.floor(Math.random() * 1e9);
const nameOf = (uid: string) => out.nameOf(uid) || 'Somebody';
const setCall = (text: string, kind: string, x: number, y: number) => { call = { text, kind, x: Math.round(x), y: Math.round(y), at: Date.now() }; };

/** The player (0 a, 1 b) at an end just now, in the match. */
const playerAt = (m: Match, end: number) => (m.at[0] === end ? 0 : 1);
const uidOf = (m: Match, p: number) => (p === 0 ? m.a : m.b);

function startMatch() {
  const [t, b] = ends;
  if (!t || !b) return;
  const first = Math.random() < 0.5 ? 0 : 1;
  match = { id: ++matchId, a: t, b, at: [0, 1], pts: [0, 0], first, played: 0, srv: first, second: false, phase: 'serve', rally: 0, best: 0 };
  drill = null; shot = null; toss = null; ruled = true; resume = 'next';
  deuce = deuceOf(0);
  say(`${nameOf(t)} v ${nameOf(b)}: first to ${TO}. ${nameOf(uidOf(match, first))} to serve.`);
  setCall(`${nameOf(uidOf(match, first))} to serve`, 'info', 264, 164);
  lastSwing = Date.now();
}

function startDrill(uid: string) {
  const end = endOf(uid);
  if (end < 0) return;
  drill = { uid, end, k: 0, run: 0, best: 0, next: Date.now() + 1500, seed: seed() };
  match = null; shot = null; toss = null; ruled = true;
  lastSwing = Date.now();
}

/** Somebody comes off court (or is taken off): the match is over without a result; whoever is left drills. */
function leave(uid: string, why = '') {
  const e = endOf(uid);
  if (e < 0) return;
  ends[e] = null;
  where.delete(uid);
  if (match && (match.a === uid || match.b === uid)) {
    if (match.phase !== 'over') say(`${nameOf(uid)} left the court${why}: the match is off`);
    match = null; shot = null; toss = null; ruled = true;
  }
  if (drill && drill.uid === uid) { drill = null; shot = null; ruled = true; }
  const other = ends[1 - e];
  if (other && !match && !drill) startDrill(other);
}

/** A point is won by player p (0 a, 1 b). The call is shown, the score moves, and after a pause the next serve (or the
 *  change of ends, or the end of the match). */
function point(p: number, text: string, kind: string, x: number, y: number) {
  const m = match!;
  ruled = true;
  m.pts[p]++;
  m.played++;
  m.best = Math.max(m.best, m.rally);
  if (m.rally >= 15) for (const id of [m.a, m.b]) achieve.award(id, 'tennisRally');
  setCall(text, kind, x, y);
  const now = Date.now();
  if (matchWon(m.pts[0], m.pts[1])) {
    m.phase = 'over';
    m.winner = m.pts[0] > m.pts[1] ? 0 : 1;
    m.until = now + OVER_MS;
    const w = uidOf(m, m.winner), l = uidOf(m, 1 - m.winner);
    for (const [id, won] of [[w, true], [l, false]] as [string, boolean][]) {
      const r = (rec.w[id] ??= { w: 0, l: 0, name: nameOf(id) });
      r.name = nameOf(id);
      if (won) r.w++; else r.l++;
    }
    const line = `${nameOf(w)} beat ${nameOf(l)} ${Math.max(...m.pts)}-${Math.min(...m.pts)}`;
    achieve.award(w, 'tennisWin');
    if (Math.min(...m.pts) === 0) achieve.award(w, 'tennisLove');
    say(line);
    out.all({ op: 'note', text: `Game, set and match: ${line}!` });
  } else {
    m.phase = 'point';
    m.change = m.played % CHANGE_EVERY === 0;
    m.until = now + (m.change ? CHANGE_MS : POINT_MS);
  }
  if (m.best > (rec.rally?.n ?? 0) && m.best >= 4) {
    const record = !!rec.rally;
    rec.rally = { n: m.best, a: nameOf(m.a), b: nameOf(m.b), at: now };
    if (record && m.rally === m.best) out.all({ op: 'note', text: `A ${m.best}-shot rally between ${nameOf(m.a)} and ${nameOf(m.b)}: the court's longest!` });
  }
  keep();
  m.rally = 0;
}

/** The serve did not come off: a fault (a second serve), or a double fault (the point to the receiver). */
function fault(text: string, x: number, y: number) {
  const m = match!;
  ruled = true;
  shot = null; toss = null;
  if (!m.second) {
    m.second = true;
    m.phase = 'point';
    m.until = Date.now() + 1100;
    resume = 'again';
    setCall(text, 'fault', x, y);
  } else {
    m.second = false;
    point(1 - m.srv, 'Double fault', 'fault', x, y);
  }
}

/** The next point: who serves, from which side, who is at which end. */
function nextPoint() {
  const m = match!;
  if (m.change) {                                               // (they walk round to the other ends)
    m.at = [m.at[1], m.at[0]];
    ends[m.at[0]] = m.a; ends[m.at[1]] = m.b;
    m.change = false;
  }
  m.srv = serverOf(m.first, m.played);
  m.second = false;
  m.phase = 'serve';
  m.until = undefined;
  resume = 'next';
  deuce = deuceOf(m.played);
  shot = null; toss = null; ruled = true;
}

function message(uid: string, d: Record<string, unknown>) {
  const now = Date.now();
  // (leaving is always heard from whoever holds an end, even one already on their way out: it must not wait for the tick)
  if (d.op === 'leave' && endOf(uid) >= 0) { absent.delete(uid); leave(uid); return tell(); }
  if (!out.present().includes(uid)) return;                     // (only somebody at the court, online)
  switch (d.op) {
    case 'join': {                                              // stood at an end's spot: that end, please
      const e = typeof d.end === 'number' ? d.end : NaN;
      if (e !== 0 && e !== 1) return;
      if (ends[e] === uid) return tell();
      if (ends[e]) { out.to(uid, { op: 'note', text: `${nameOf(ends[e]!)} is playing at that end.` }); return; }
      if (endOf(uid) >= 0) leave(uid);
      ends[e] = uid;
      where.set(uid, { ...clampTo(e, 264, e === 0 ? 54 : 274), at: now });
      if (ends[0] && ends[1]) startMatch();
      else { startDrill(uid); say(`${nameOf(uid)} is on court with the ball machine`); }
      return tell();
    }
    case 'leave': { leave(uid); return tell(); }
    case 'pos': {                                               // where I am (eight times a second at most)
      const e = endOf(uid);
      if (e < 0) return;
      const x = num(d.x, 0, 528), y = num(d.y, 0, 334);
      if (x == null || y == null) return;
      const p = clampTo(e, x, y);
      const w = where.get(uid);
      if (w) {                                                  // (no further than they could have run since)
        const lim = RUN * 1.25 * Math.min(2, (now - w.at) / 1000) + 10, dd = Math.hypot(p.x - w.x, p.y - w.y);
        if (dd > lim) { p.x = w.x + ((p.x - w.x) * lim) / dd; p.y = w.y + ((p.y - w.y) * lim) / dd; }
      }
      where.set(uid, { x: p.x, y: p.y, at: now });
      out.all({ op: 'pos', by: uid, x: Math.round(p.x * 10) / 10, y: Math.round(p.y * 10) / 10, at: now });
      return;
    }
    case 'toss': {                                              // the server, ball in hand: up it goes
      const e = endOf(uid);
      const m = match;
      if (!m || e < 0 || m.phase !== 'serve' || uidOf(m, m.srv) !== uid || shot) return;
      if (toss && now - toss.t < TOSS_DROP + 200) return;
      const at = clock(d.at, now);
      const w = where.get(uid) ?? serveSpot(e, deuce);
      toss = { t: at, x: Math.round(w.x * 10) / 10, y: Math.round(w.y * 10) / 10 };
      lastSwing = now;
      return tell();
    }
    case 'swing': return swing(uid, d, now);
    case 'racket': {                                            // a racket from the rack: the next colour along
      const k = ((rec.racket[uid] ?? 0) + 1) % RACKETS.length;
      rec.racket[uid] = k;
      keep();
      return tell();
    }
    case 'bounce': {                                            // a ball from the hopper, bounced on the spot
      if (now - (swungAt.get(`b:${uid}`) ?? 0) < 1500) return;
      swungAt.set(`b:${uid}`, now);
      out.all({ op: 'bounce', by: uid, at: now });
      return;
    }
    case 'bell': {                                              // the bell on the hut's counter
      if (now - (swungAt.get('bell') ?? 0) < 2000) return;
      swungAt.set('bell', now);
      out.all({ op: 'bell', by: uid });
      return;
    }
  }
}

/** The page's reading of the server's clock, if it is near enough ours; else ours. */
function clock(v: unknown, now: number) {
  const t = Number(v);
  return Number.isFinite(t) && t >= now - LAG_BEHIND && t <= now + LAG_AHEAD ? Math.round(t) : now;
}

function swing(uid: string, d: Record<string, unknown>, now: number) {
  const e = endOf(uid);
  if (e < 0) return;
  if (now - (swungAt.get(uid) ?? 0) < 300) return;              // (one swing at a time: the racket must come round)
  swungAt.set(uid, now);
  const at = clock(d.at, now);
  const aimX = num(d.ax, -200, 800) ?? 264, aimY = num(d.ay, -200, 600) ?? (e === 0 ? 240 : 90);
  // where they were: what the page says, if it is near where they last said; else that
  const w = where.get(uid);
  let px = num(d.x, 0, 528), py = num(d.y, 0, 334);
  if (px == null || py == null || !w || Math.hypot(px - w.x, py - w.y) > RUN * 0.6 + 14) { px = w?.x ?? 264; py = w?.y ?? 0; }
  ({ x: px, y: py } = clampTo(e, px, py));
  lastSwing = now;
  const m = match;
  // the serve: at the toss
  if (m && m.phase === 'serve' && uidOf(m, m.srv) === uid) {
    if (!toss) return;
    const r = serve(toss, e, deuce, aimX, aimY, at, seed(), [gauss(), gauss()]);
    if (!r.ok) { out.all({ op: 'swing', by: uid, at, miss: r.why }); fault(m.second ? 'Double fault' : 'Fault: missed the toss', toss.x, toss.y); return tell(); }
    shot = r.shot; toss = null; ruled = false; counted = false;
    m.phase = 'rally';
    return tell();
  }
  // (no ball coming, or one already ruled on, out or past: a swing at the air)
  if (!shot || ruled || (m && m.phase !== 'rally')) { out.all({ op: 'swing', by: uid, at, miss: 'none' }); return; }
  const r = strike(shot, e, px, py, aimX, aimY, at, deuce, [gauss(), gauss()]);
  if (!r.ok) { out.all({ op: 'swing', by: uid, at, miss: r.why }); return; }
  if (m && !counted) m.rally++;                                  // (returned: it was in, whether or not it had landed yet)
  shot = r.shot;
  ruled = false; counted = false;
  return tell();
}

/** Twenty times a second: rule on the ball in the air (into the net, out, a second bounce), move the match on after a
 *  call, feed the drill, and take off court anybody who has gone. */
function tick() {
  const now = Date.now();
  let changed = false;
  // (nobody is left on court who is not here, or whose page has gone quiet)
  const here = new Set(out.present());
  for (const id of [...ends]) {
    if (!id) continue;
    const w = where.get(id);
    if (here.has(id)) absent.delete(id); else if (!absent.has(id)) absent.set(id, now);
    const away = absent.has(id) && now - absent.get(id)! > AWAY_MS;
    if (away || (w && now - w.at > SILENT_MS)) { absent.delete(id); leave(id, away ? ' (gone)' : ''); changed = true; }
  }
  if ((match || drill) && now - lastSwing > IDLE_MS) {
    say('The court was left idle: the balls are put away');
    for (const id of [...ends]) if (id) leave(id);
    match = null; drill = null; shot = null; toss = null; ruled = true;
    changed = true;
  }
  const m = match;
  if (m) {
    if ((m.phase === 'point' || m.phase === 'over') && m.until && now >= m.until) {
      if (m.phase === 'over') {
        if (ends[0] && ends[1]) startMatch(); else match = null;
      } else if (resume === 'again') {                          // (the second serve, or the same serve again after a let)
        m.phase = 'serve'; m.until = undefined; toss = null; shot = null; resume = 'next';
      } else nextPoint();
      changed = true;
    }
    if (m.phase === 'serve' && toss && now > toss.t + TOSS_DROP + 150) { toss = null; changed = true; }    // (dropped: toss it again)
    if (m.phase === 'rally' && shot && !ruled) changed = rule(m, shot, now) || changed;
  } else if (drill) {
    changed = drillTick(drill, now) || changed;
  }
  if (changed) tell();
}

/** The ball in a match: the net, out, a let, a second bounce. */
function rule(m: Match, s: Shot, now: number): boolean {
  const p = path(s), hitter = playerAt(m, s.by), b0 = p.bounces[0], b1 = p.bounces[1];
  const since = (t: number) => now - s.t0 - t;
  const isServe = s.kind === 'serve';
  if (p.net && !p.net.over && since(p.net.t) > 250) {          // into the net (or back off the cord)
    if (isServe) fault(m.second ? 'Double fault' : 'Fault: net', p.net.x, 164);
    else point(1 - hitter, 'Net', 'out', p.net.x, 164);
    return true;
  }
  if (!b0) return false;
  const landed = isIn(s.by, b0.x, b0.y, isServe ? { deuce } : undefined);
  if (!landed && since(b0.t) > GRACE) {
    if (isServe) fault(m.second ? 'Double fault' : 'Fault', b0.x, b0.y);
    else point(1 - hitter, 'Out!', 'out', b0.x, b0.y);
    return true;
  }
  if (landed && isServe && p.net?.clip && since(b0.t) > 200) {   // off the cord and in: a let, serve again
    shot = null; toss = null; ruled = true;
    m.phase = 'point'; m.until = now + 1100; resume = 'again';
    setCall('Let: serve again', 'info', b0.x, b0.y);
    return true;
  }
  if (landed && !counted) { counted = true; m.rally++; }
  const two = b1 ? b1.t : p.dead;
  if (landed && since(two) > GRACE) {
    const text = isServe ? 'Ace!' : m.rally >= 8 ? 'What a rally!' : 'Winner!';
    point(hitter, text, 'win', b1?.x ?? b0.x, b1?.y ?? b0.y);
    return true;
  }
  return false;
}

/** The drill: the machine feeds, the player returns; each return that lands in the court is one more in the run. */
function drillTick(dr: Drill, now: number): boolean {
  let changed = false;
  const s = shot;
  if (s && !ruled) {
    const p = path(s), b0 = p.bounces[0], b1 = p.bounces[1];
    const since = (t: number) => now - s.t0 - t;
    if (s.kind === 'feed') {                                    // a feed the player has not returned: missed
      if (since(b1 ? b1.t : p.dead) > GRACE) { ruled = true; endRun(dr, 'Missed it', b1?.x ?? 264, b1?.y ?? 264); dr.next = now + FEED_GAP; changed = true; }
    } else if (p.net && !p.net.over && since(p.net.t) > 250) {
      ruled = true; endRun(dr, 'Net', p.net.x, 164); dr.next = now + FEED_GAP; changed = true;
    } else if (b0 && since(b0.t) > 120) {
      ruled = true;
      if (isIn(s.by, b0.x, b0.y)) {
        dr.run++;
        dr.best = Math.max(dr.best, dr.run);
        if (dr.run >= 25) achieve.award(dr.uid, 'tennisDrill');
        setCall(dr.run >= 5 ? `${dr.run} in a row!` : `${dr.run}`, 'win', b0.x, b0.y);
      } else endRun(dr, 'Out!', b0.x, b0.y);
      dr.next = now + 700;
      changed = true;
    }
  }
  if ((ruled || !shot) && now >= dr.next) {
    shot = feed(dr.end, dr.k++, dr.seed, now + 300);
    ruled = false; counted = false;
    dr.next = Infinity;
    changed = true;
  }
  return changed;
}

function endRun(dr: Drill, text: string, x: number, y: number) {
  const n = dr.run;
  dr.run = 0;
  setCall(n >= 3 ? `${text}: a run of ${n}` : text, 'out', x, y);
  const best = rec.runs[dr.uid]?.n ?? 0;
  if (n > best) {
    const top = Object.values(rec.runs).reduce((a, r) => Math.max(a, r.n), 0);
    rec.runs[dr.uid] = { n, name: nameOf(dr.uid), at: Date.now() };
    keep();
    if (n > top && n >= 5) { say(`${nameOf(dr.uid)} returned ${n} in a row off the machine: the court's best!`); out.all({ op: 'note', text: last }); }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    const saved = o.load<Records | null>('records', null);
    rec = newRecords();
    if (saved && typeof saved === 'object') {
      if (saved.w && typeof saved.w === 'object') for (const [id, r] of Object.entries(saved.w)) rec.w[id] = { w: Number(r?.w) || 0, l: Number(r?.l) || 0, name: String(r?.name ?? '') };
      if (saved.rally && Number(saved.rally.n) > 0) rec.rally = { n: Number(saved.rally.n), a: String(saved.rally.a ?? ''), b: String(saved.rally.b ?? ''), at: Number(saved.rally.at) || 0 };
      if (saved.runs && typeof saved.runs === 'object') for (const [id, r] of Object.entries(saved.runs)) rec.runs[id] = { n: Number(r?.n) || 0, name: String(r?.name ?? ''), at: Number(r?.at) || 0 };
      if (saved.racket && typeof saved.racket === 'object') for (const [id, k] of Object.entries(saved.racket)) { const n = Number(k); if (Number.isInteger(n) && n >= 0 && n < RACKETS.length) rec.racket[id] = n; }
    }
    setInterval(tick, 50).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (ends.includes(uid) ? { game: 'Tennis', waiting: !match, says: 'playing tennis' } : null),
  going: () => (match ? 'Tennis' : null),
};
export default game;
