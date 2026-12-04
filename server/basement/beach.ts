// The beach (scripts/basement/beach.py draws it; client/src/basement/beach.tsx is the page; the numbers and rules both
// need are in client/src/basement/beach-logic.ts).
//
// The server keeps three things, and decides every one:
// - The sandcastle: a grand one, standing by the tide line. Anybody stood by it may kick it over ('kick': flat, and
//   everybody is told who); it lies flat a while and then is built back up a stage at a time (castleStage), by nobody
//   in particular. When it went over is saved, so a restart does not stand it back up early.
// - The bonfire: lit by a click ('fire'), it burns LIGHT_MS; more driftwood on it gives it ADD_MS more, up to MAX_MS
//   ahead. It goes on burning, or stays out, through a restart (saved).
// - Beach volleyball, played as the tennis court plays: one or two a side ('join' a side, stood by the court; 'leave').
//   Each player's page runs them about their half and says where they are ('pos', eight times a second at most): the
//   server keeps that (no further than they could have run since) and passes it on. With somebody on each side, a
//   match: rally scoring, first to TO by two, the side that wins the point serves (its players in turn). The server
//   ('serve', ball in hand) sends it over, aimed where they clicked; then any player on the side it is coming down on
//   may touch it ('hit': when, by the page's reading of the server's clock, taken only within a window of its own, and
//   where they aimed). Where the player stood (the server's own record) and how high the ball was decide whether it is
//   met at all and how true it goes; with two a side the first touch may set it up for the partner (aimed at their own
//   side), the next must go over. Where it comes down decides the point: in, out, into the net, or a set let drop.
//   Kept: matches won and lost, the longest rally (times over the net in a point) with everybody in it.
// And the lifeguard's whistle ('whistle'), heard by everybody.
//
// (Beachcombing, the glint in the sand and the message in a bottle, was taken out: 2026-11-24.)
//
// No reset(): the castle, the fire and the records must come back after a restart. A player who has gone (left the
// beach, offline, silent for a while) is taken off the court, and the match with them if their side is left empty.
import { LAYOUT } from '../../client/src/basement/beach.gen.ts';
import {
  ADD_MS, BALL0, ballAt, bumpable, bumpQuality, burning, CASTLE_REACH, castleStage, clampTo, COURT,
  half, HAND, inCourt, KICKABLE, LIGHT_MS, matchWon, MAX_MS, newRecords, REACH, RUN, serveSpot,
  sideOf, TO, tideAt, WOOD_EVERY,
} from '../../client/src/basement/beach-logic.ts';
import type { Ball, Beach, Fire, Flight, Records, Volley } from '../../client/src/basement/beach-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const T = LAYOUT.things as Record<string, any>;
const [CX, CY] = T.castle.foot as number[];
const [GX0, GY0, GX1, GY1] = LAYOUT.floor as number[];
/** How far a page's "when" may be behind the server's own clock (the click took a while to arrive) and ahead of it. */
const LAG_BEHIND = 350, LAG_AHEAD = 60;
/** Between one whistle and the next; between one swing at the ball and the next by the same person. */
const WHISTLE_MS = 6000, SWING_MS = 400;
/** A player whose page has said nothing for this long is taken off; one not here, after this long. */
const SILENT_MS = 30_000, AWAY_MS = 6000;
/** A match nobody has touched the ball in for this long is put away. */
const IDLE_MS = 5 * 60_000;
/** How long a point's call stays up before the next serve; a finished match's. */
const POINT_MS = 1800, OVER_MS = 9000;

let out: FitOut;
let fire: Fire = { lit: false, litAt: 0, until: 0, outAt: 0 };
let castle: Beach['castle'] = { down: 0, by: '' };
let rec: Records = newRecords();
let ball: Ball = { st: 'rest', x: BALL0[0], y: BALL0[1] };
const vb: Volley = { sides: [[], []], match: null };
let matchId = 0, lastTouch = 0;
let last = '', lastAt = 0;
let whistle: Beach['whistle'] = null;
let tide = 0;
const swung = new Map<string, number>();
/** Where each player last said they were, and when (by our clock); who is not here, since when. */
const where = new Map<string, { x: number; y: number; at: number }>();
const absent = new Map<string, number>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
/** A place a page says somebody is stood: on the ground, or null. */
function placeOf(d: Record<string, unknown>) {
  const x = num(d.x), y = num(d.y);
  if (!Number.isFinite(x) || !Number.isFinite(y) || x < GX0 - 4 || x > GX1 + 4 || y < GY0 - 4 || y > GY1 + 4) return null;
  return { x, y };
}
/** When a page says a click was, by the server's clock: within the window, else now. */
function whenOf(d: Record<string, unknown>, now: number) {
  const t = num(d.at);
  return Number.isFinite(t) && t >= now - LAG_BEHIND && t <= now + LAG_AHEAD ? Math.min(now, t) : now;
}
const rnd = (a: number, b: number) => a + Math.random() * (b - a);

function state(): Beach {
  return { now: Date.now(), fire: { ...fire }, castle, tide, ball, vb, rec, last, lastAt, whistle };
}
const tell = () => out.all({ state: state() });
const say = (s: string) => { last = s; lastAt = Date.now(); };
const note = (uid: string, text: string) => out.to(uid, { op: 'note', text });
const saveRec = () => out.save('rec', rec);
const nameOf = (uid: string) => out.nameOf(uid) || 'Somebody';

// ── the sandcastle ──
function nearCastle(p: { x: number; y: number } | null) { return !!p && Math.hypot(p.x - CX, (p.y - CY) * 1.3) <= CASTLE_REACH; }
function kickOver(uid: string, p: { x: number; y: number } | null, now: number) {
  if (!nearCastle(p)) return note(uid, 'Walk over to the castle first.');
  const st = castleStage(castle.down, now);
  if (st < KICKABLE) return note(uid, st ? 'It is still going back up: give it a minute.' : 'There is nothing standing to kick over.');
  castle = { down: now, by: uid };
  achieve.award(uid, 'castleKick');
  say(`${nameOf(uid)} kicked the sandcastle over!`);
  out.save('castle', castle);
  tell();
}

// ── the bonfire ──
const stoked = new Map<string, number>();
function stoke(uid: string, now: number) {
  const who = nameOf(uid);
  if (!burning(fire, now)) {
    fire = { lit: true, litAt: now, until: now + LIGHT_MS, outAt: 0 };
    say(`${who} lit the bonfire`);
  } else {
    if (now - (stoked.get(uid) ?? 0) < WOOD_EVERY) return note(uid, 'Let that catch first.');
    if (fire.until - now > MAX_MS - ADD_MS) return note(uid, 'The fire is as big as it should get.');
    fire.until = Math.min(now + MAX_MS, fire.until + ADD_MS);
    say(`${who} threw more driftwood on the bonfire`);
  }
  stoked.set(uid, now);
  out.save('fire', fire);
  tell();
}

// ── the volleyball ──
const sideOfUid = (uid: string): 0 | 1 | -1 => (vb.sides[0].includes(uid) ? 0 : vb.sides[1].includes(uid) ? 1 : -1);
const names = (ids: string[]) => ids.map(nameOf).join(' & ');
const everybody = () => [...vb.sides[0], ...vb.sides[1]];

/** The ball sent over the net from (x, y) at height h, met with quality q (0 to 1), aimed at `aim` if that is on the
 *  other side: a good touch goes near where it was aimed, a poor one wanders (wide, long, short) or finds the net. */
function over(uid: string, from: 0 | 1, x: number, y: number, h: number, q: number, aim: { x: number; y: number } | null, t: number, rally: number) {
  const to: 0 | 1 = from === 0 ? 1 : 0;
  if (Math.random() < (q < 0.3 ? 0.45 - q : 0)) {         // into the net: it drops on the hitter's own side
    const nx = Math.max(COURT.x0 + 6, Math.min(COURT.x1 - 6, x + rnd(-12, 12)));
    ball = { st: 'air', x0: x, y0: y, h0: h, x1: Math.round(nx), y1: COURT.net + (from === 0 ? -5 : 5), t0: t, dur: 900, peak: 12, by: uid, side: from, net: true };
    return;
  }
  const hf = half(to);
  const tx = aim && sideOf(aim.y) === to ? aim.x : rnd(hf.x0, hf.x1), ty = aim && sideOf(aim.y) === to ? aim.y : rnd(hf.y0, hf.y1);
  // every touch lands a little about its aim, a poor one a lot: the lines are a risk worth taking, not a sure thing
  const sx = 5 + (1 - q) * 30, sy = 3 + (1 - q) * 14;
  let x1 = tx + rnd(-sx, sx), y1 = ty + rnd(-sy, sy);
  x1 = Math.max(COURT.x0 - 22, Math.min(COURT.x1 + 22, x1));
  y1 = to === 0 ? Math.max(COURT.y0 - 16, Math.min(COURT.net - 5, y1)) : Math.max(COURT.net + 5, Math.min(COURT.y1 + 16, y1));
  // the longer the rally, the quicker and flatter each ball comes (to 65% of its time in the air by the 23rd), so a
  // rally always ends and its record is a feat
  const quick = Math.max(0.65, 1 - 0.015 * rally);
  const dur = (2000 + q * 500 + rnd(0, 300)) * quick, peak = (36 + q * 20 + rnd(-3, 3)) * (0.75 + 0.25 * quick);
  ball = { st: 'air', x0: x, y0: y, h0: h, x1: Math.round(x1), y1: Math.round(y1), t0: t, dur: Math.round(dur), peak: Math.round(peak), by: uid, side: to };
}
/** A set: the ball put up high on one's own side for the partner to send over. */
function set(uid: string, side: 0 | 1, x: number, y: number, h: number, q: number, aim: { x: number; y: number }, t: number) {
  const hf = half(side), s = 3 + (1 - q) * 22;
  const x1 = Math.max(COURT.x0 - 10, Math.min(COURT.x1 + 10, aim.x + rnd(-s, s)));
  const y1 = Math.max(side === 0 ? COURT.y0 - 10 : hf.y0 - 4, Math.min(side === 0 ? hf.y1 + 4 : COURT.y1 + 10, aim.y + rnd(-s / 2, s / 2)));
  ball = { st: 'air', x0: x, y0: y, h0: h, x1: Math.round(x1), y1: Math.round(y1), t0: t, dur: Math.round(1500 + q * 300), peak: Math.round(40 + q * 8), by: uid, side, set: true };
}

function startMatch(now: number) {
  if (!vb.sides[0].length || !vb.sides[1].length) return;
  const s: 0 | 1 = Math.random() < 0.5 ? 0 : 1;
  vb.match = { id: ++matchId, pts: [0, 0], srv: vb.sides[s][0], srvSide: s, srvAt: [0, 0], phase: 'serve', rally: 0, touches: 0, last: '', best: 0 };
  const sp = serveSpot(s);
  ball = { st: 'rest', x: sp.x, y: sp.y };
  say(`${names(vb.sides[0])} v ${names(vb.sides[1])}: first to ${TO}. ${nameOf(vb.sides[s][0])} to serve.`);
  lastTouch = now;
}

/** Somebody comes off the court (or is taken off). With their side left empty the match is off, without a result. */
function leave(uid: string, why = '') {
  const s = sideOfUid(uid);
  if (s < 0) return;
  vb.sides[s] = vb.sides[s].filter((id) => id !== uid);
  where.delete(uid);
  absent.delete(uid);
  const m = vb.match;
  if (!m) return;
  if (!vb.sides[s].length) {
    if (m.phase !== 'over') say(`${nameOf(uid)} left the court${why}: the match is off`);
    vb.match = null;
    if (ball.st === 'air') { const p = ballAt(ball, Date.now()); ball = { st: 'rest', x: Math.round(p.x), y: Math.round(p.y) }; }
    return;
  }
  if (m.srv === uid) { m.srvAt[s] = 0; m.srv = vb.sides[m.srvSide][0] ?? m.srv; }
}

function serve(uid: string, d: Record<string, unknown>, now: number) {
  const m = vb.match, s = sideOfUid(uid);
  if (!m || m.phase !== 'serve' || m.srv !== uid || s < 0) return;
  const w = where.get(uid) ?? { ...serveSpot(s), at: now };
  const ax = num(d.ax), ay = num(d.ay);
  over(uid, s, w.x, w.y, HAND + 4, 0.82 + rnd(0, 0.18), Number.isFinite(ax) && Number.isFinite(ay) ? { x: ax, y: ay } : null, whenOf(d, now), 0);
  m.phase = 'rally'; m.rally = 0; m.touches = 0; m.last = uid; m.call = undefined;
  lastTouch = now;
  tell();
}

function hit(uid: string, d: Record<string, unknown>, now: number) {
  const m = vb.match, b = ball, s = sideOfUid(uid);
  if (!m || m.phase !== 'rally' || b.st !== 'air' || b.net || s < 0) return;
  if (now - (swung.get(uid) ?? 0) < SWING_MS) return;
  swung.set(uid, now);
  const t = whenOf(d, now), at = ballAt(b, t);
  if (b.side !== s) return out.to(uid, { op: 'miss', why: 'side' });
  if (m.last === uid && m.touches > 0) return out.to(uid, { op: 'miss', why: 'twice' });
  if (!bumpable(at)) return out.to(uid, { op: 'miss', why: at.u < 1 ? 'early' : 'late' });
  const w = where.get(uid);
  if (!w || Math.hypot(w.x - at.x, (w.y - at.y) * 1.25) > REACH) return out.to(uid, { op: 'miss', why: 'far' });
  const q = bumpQuality(at.h);
  const ax = num(d.ax), ay = num(d.ay), aim = Number.isFinite(ax) && Number.isFinite(ay) ? { x: ax, y: ay } : null;
  lastTouch = now;
  m.last = uid;
  if (aim && sideOf(aim.y) === s && m.touches === 0 && vb.sides[s].length === 2) {
    m.touches = 1;
    set(uid, s, at.x, at.y, Math.max(3, at.h), q, aim, t);
  } else {
    m.touches = 0;
    m.rally++;
    over(uid, s, at.x, at.y, Math.max(3, at.h), q, aim, t, m.rally);
  }
  out.all({ op: 'bump', by: uid, q, at: now });
  tell();
}

/** A point to side `win`: the call, the score, the record; the next serve (the side that won it serves), or the end. */
function point(win: 0 | 1, text: string, x: number, y: number, now: number) {
  const m = vb.match!;
  m.pts[win]++;
  const n = m.rally;
  m.best = Math.max(m.best, n);
  const ids = everybody();
  if (n >= 10) for (const id of ids) { achieve.award(id, 'volley10'); if (n >= 25) achieve.award(id, 'volley25'); }
  if (n >= 4 && (!rec.rally || n > rec.rally.n)) {
    rec.rally = { n, names: ids.map(nameOf), at: now };
    saveRec();
    out.all({ op: 'note', text: `A beach record: a rally of ${n}! (${rec.rally.names.join(', ')})` });
  }
  m.call = { text, x: Math.round(x), y: Math.round(y), at: now, to: win };
  m.rally = 0; m.touches = 0; m.last = '';
  if (matchWon(m.pts[0], m.pts[1])) {
    m.phase = 'over';
    m.winner = win;
    m.until = now + OVER_MS;
    for (const [list, won] of [[vb.sides[win], true], [vb.sides[1 - win], false]] as [string[], boolean][]) {
      for (const id of list) {
        const r = (rec.vb[id] ??= { name: nameOf(id), w: 0, l: 0 });
        r.name = nameOf(id);
        if (won) r.w++; else r.l++;
      }
    }
    saveRec();
    const line = `${names(vb.sides[win])} beat ${names(vb.sides[1 - win])} ${Math.max(...m.pts)}-${Math.min(...m.pts)}`;
    say(line);
    out.all({ op: 'note', text: `Game over: ${line}!` });
  } else {
    m.phase = 'point';
    m.until = now + POINT_MS;
    if (win !== m.srvSide) {                                    // (a side-out: the serve goes over, to their next server)
      m.srvSide = win;
      m.srvAt[win] = (m.srvAt[win] + 1) % Math.max(1, vb.sides[win].length);
    }
    m.srv = vb.sides[m.srvSide][m.srvAt[m.srvSide] % Math.max(1, vb.sides[m.srvSide].length)] ?? m.srv;
  }
}

/** The ball comes down. In a match, the point is decided by where; out of one, it just lies there. */
function land(now: number) {
  const b = ball as Flight;
  ball = { st: 'rest', x: Math.round(Math.max(COURT.x0 - 20, Math.min(COURT.x1 + 20, b.x1))), y: Math.round(b.y1) };
  out.all({ op: 'land', x: b.x1, y: b.y1, at: now });
  const m = vb.match;
  if (!m || m.phase !== 'rally') return;
  const other: 0 | 1 = b.side === 0 ? 1 : 0;
  if (b.net) point(other, 'Into the net!', b.x1, b.y1, now);
  else if (b.set) point(other, 'Dropped it!', b.x1, b.y1, now);
  else if (inCourt(b.x1, b.y1)) point(other, m.rally >= 8 ? 'What a rally!' : 'In!', b.x1, b.y1, now);
  else point(b.side, 'Out!', b.x1, b.y1, now);
}

function pos(uid: string, d: Record<string, unknown>, now: number) {
  const s = sideOfUid(uid);
  if (s < 0) return;
  const x = num(d.x), y = num(d.y);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return;
  const p = clampTo(s, x, y);
  const w = where.get(uid);
  if (w) {                                                      // (no further than they could have run since)
    const lim = RUN * 1.25 * Math.min(2, (now - w.at) / 1000) + 10, dd = Math.hypot(p.x - w.x, p.y - w.y);
    if (dd > lim) { p.x = w.x + ((p.x - w.x) * lim) / dd; p.y = w.y + ((p.y - w.y) * lim) / dd; }
  }
  where.set(uid, { x: p.x, y: p.y, at: now });
  out.all({ op: 'pos', by: uid, x: Math.round(p.x * 10) / 10, y: Math.round(p.y * 10) / 10, at: now });
}

function join(uid: string, d: Record<string, unknown>, p: { x: number; y: number } | null, now: number) {
  const side = d.side === 0 || d.side === 1 ? d.side : -1;
  if (side < 0) return;
  const cur = sideOfUid(uid);
  if (cur === side) return tell();
  if (vb.sides[side].length >= 2) return note(uid, 'That side has two on it already.');
  if (!p || p.x < COURT.x0 - 34 || p.x > COURT.x1 + 34 || p.y < COURT.y0 - 34 || p.y > COURT.y1 + 34) return note(uid, 'Walk over to the court first.');
  if (cur >= 0) leave(uid);
  vb.sides[side].push(uid);
  const c = clampTo(side, p.x, p.y);
  where.set(uid, { ...c, at: now });
  const m = vb.match;
  if (m && m.phase !== 'over') say(`${nameOf(uid)} joins the ${side ? 'near' : 'far'} side`);
  else if (vb.sides[0].length && vb.sides[1].length) startMatch(now);
  else say(`${nameOf(uid)} is on the court: waiting for somebody on the other side`);
  tell();
}

function message(uid: string, d: Record<string, unknown>) {
  const now = Date.now();
  // (leaving is always heard from a player, even one already on their way out: it must not wait for the tick)
  if (d.op === 'leave') { if (sideOfUid(uid) >= 0) { leave(uid); tell(); } return; }
  if (!out.present().includes(uid)) return;              // (only somebody at the beach, online)
  const p = placeOf(d);
  switch (d.op) {
    case 'kick': return kickOver(uid, p, now);
    case 'fire': return stoke(uid, now);
    case 'join': return join(uid, d, p, now);
    case 'pos': return pos(uid, d, now);
    case 'serve': return serve(uid, d, now);
    case 'hit': return hit(uid, d, now);
    case 'whistle': {
      if (whistle && now - whistle.at < WHISTLE_MS) return;
      whistle = { by: uid, at: now };
      return tell();
    }
  }
}

/** Twenty times a second: the ball coming down, the match moving on after a call, the fire going out, the tide, what
 *  and anybody who has gone (taken off the court). */
function tick() {
  const now = Date.now();
  let changed = false;
  if (ball.st === 'air' && now >= ball.t0 + ball.dur) { land(now); changed = true; }
  const m = vb.match;
  if (m && (m.phase === 'point' || m.phase === 'over') && m.until && now >= m.until) {
    if (m.phase === 'over') {
      vb.match = null;
      if (vb.sides[0].length && vb.sides[1].length) startMatch(now);
    } else {
      m.phase = 'serve'; m.until = undefined;
      const sp = serveSpot(m.srvSide);
      ball = { st: 'rest', x: sp.x, y: sp.y };
    }
    changed = true;
  }
  // nobody is left on court who is not here, or whose page has gone quiet; a match left idle is put away
  const here = new Set(out.present());
  for (const id of everybody()) {
    const w = where.get(id);
    if (here.has(id)) absent.delete(id); else if (!absent.has(id)) absent.set(id, now);
    const away = absent.has(id) && now - absent.get(id)! > AWAY_MS;
    if (away || (w && now - w.at > SILENT_MS)) { leave(id, away ? ' (gone)' : ''); changed = true; }
  }
  if (vb.match && now - lastTouch > IDLE_MS) {
    say('The volleyball court was left idle: the match is put away');
    for (const id of everybody()) leave(id);
    vb.match = null;
    changed = true;
  }
  if (fire.lit && now >= fire.until) {
    fire = { ...fire, lit: false, outAt: fire.until };
    out.save('fire', fire);
    say('The bonfire has burnt down to embers');
    changed = true;
  }
  const td = Math.round(tideAt(now) * 100) / 100;
  if (td !== tide) { tide = td; changed = true; }
  if (whistle && now - whistle.at > 4000) { whistle = null; changed = true; }
  if (changed) tell();
}

const game: FitGame = {
  start(o) {
    out = o;
    fire = { ...fire, ...o.load<Partial<Fire>>('fire', {}) };
    const c = o.load<Record<string, unknown>>('castle', {});
    castle = { down: Number.isFinite(Number(c.down)) ? Number(c.down) : 0, by: typeof c.by === 'string' ? c.by : '' };
    const r = o.load<Partial<Records>>('rec', {});
    rec = newRecords();
    if (r.rally && Number(r.rally.n) > 0) rec.rally = { n: Number(r.rally.n), names: Array.isArray(r.rally.names) ? r.rally.names.map(String) : [], at: Number(r.rally.at) || 0 };
    if (r.vb && typeof r.vb === 'object') rec.vb = r.vb;
    tide = tideAt(Date.now());
    setInterval(tick, 50).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (sideOfUid(uid) >= 0 ? { game: 'Beach volleyball', waiting: !vb.match, says: 'playing beach volleyball' } : null),
  going: () => (vb.match ? 'Beach volleyball' : null),
};
export default game;
