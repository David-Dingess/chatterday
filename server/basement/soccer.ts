// The soccer field (scripts/basement/soccer.py draws it; client/src/basement/soccer.tsx is the page; the numbers and
// rules both use are in client/src/basement/soccer-logic.ts).
//
// Anybody at the field joins a side ('join': red or blue, at the bib crates by the halfway line) and is then a player:
// their page moves them (W A S D) and says where they are eight times a second ('pos'), which is passed on to
// everybody. The ball is kept here: it is moved a fixed step at a time (stepBall, the same as the pages do), and
// whenever something changes how it moves (a kick, a touch, a tackle, a post, a restart) everybody is sent where it
// is and how it is moving ('ball'), and works it out from there by themselves. A player's page asks for the ball when
// it sees it at their feet ('pos' with c: 1); it is theirs if this side's ball was near enough to where they said
// they were (a ball too quick to stop bounces off them, unless they are a keeper in their own box: they catch it).
// A dribbled ball is at its dribbler's feet; another side's player close enough knocks it loose ('pos' with tk: 1).
// Space held and let go is a kick ('kick': the way they face, harder the longer it was held, with a little spread).
//
// Without a match it is a kickabout (one person alone can shoot at the goals). With somebody on each side anybody in
// it can kick a match off ('start'): first to five, or the most after five minutes of play (level: the next goal
// wins). The ball out over a touchline or a goal line is fetched back for the other side's restart (a throw-in, a
// corner, a goal kick); a goal is cheered, then the side that let it in kicks off. Each person's goals in matches,
// wins, matches played, saves and woodwork are kept, and the longest goal ever scored (with the name).
//
// No reset(): the records come back after a restart, and so do the sides and a match going (saved as they change):
// each player is given a minute for their page to come back. Players who leave or say nothing for a while are taken
// off in the tick; a side left empty calls a match off.
import { atRest, ballAt, blocked, openAt, CRATES, NEAR, BOX, CONTROL, CX, CY, DEAD_MS, DONE_MS, dribbleAt, GOAL_MS, GOLDEN_MS, GY0, GY1, inOwnBox, inOwnHalf, KEEPER_REACH, KEEPER_Z, kickVel,
  lineUp, MATCH_MS, MAX_SIDE, onTarget, other, PER_M, power, PX0, PX1, PY0, PY1, REACH_Z, READY_MS, RESTART_MS, RUN, spreadOf, speedOf, STEP_MS, stepBall, TACKLE,
  TEAM_NAME, TEAMS, TO_WIN, TOUCH, AREA, AREA_Y, wd, YS } from '../../client/src/basement/soccer-logic.ts';
import type { Ball, Field, Match, Rec, Snap, Team } from '../../client/src/basement/soccer-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

/** A player who has said nothing for this long is taken off; after a restart, a player has this long to come back. */
const SILENT_MS = 20_000, GRACE_MS = 60_000;
/** Somebody no longer at the field (gone upstairs, on the bus, offline) is taken off once they have been gone this long. */
const AWAY_MS = 8000;
/** A match nobody has touched the ball in for this long is called off. */
const IDLE_MS = 2 * 60_000;
/** How much further than its reach a touch may be asked for (the toucher's page sees the ball a little late). */
const SLACK = 16;
/** A keeper holds a ball slower than this (world dots a second); a harder one they can only parry. */
const HOLD = 260;

type Player = { team: Team; x: number; y: number; a: number; t: number; srv: number; since: number; tackleAt: number; noTouch: number; jumpAt: number; grace?: number; awayAt?: number; placed?: { x: number; y: number; until: number } };

let out: FitOut;
const players = new Map<string, Player>();
/** The ball: where it was put last (snap, on this clock), who has it at their feet, who touched it last. */
let snap: Snap = { x: CX, y: CY, z: 0, vx: 0, vy: 0, vz: 0, net: '', t: Date.now() };
let sim: Ball = { ...snap };
let simT = snap.t;
let own: string | null = null, ownAt = 0;
let lt: string | null = null, ltTeam: Team | null = null;
/** The last kick: who, from where (for the length of a goal and a shot from their own half). */
let kickFrom: { uid: string; x: number; y: number; team: Team } | null = null;
let dead: Field['dead'] = null;
let rs: Field['rs'] = null;
let match: Match | null = null;
let matchId = 0;
let touchedAt = 0;
let rec: Record<string, Rec> = {};
let longest: Field['longest'] = null;
let last = '', lastAt = 0;
let whistleAt = 0;
/** When each player began winding up a kick (Space went down), by the server's clock: the kick's power is timed here. */
const windAt = new Map<string, number>();

const num = (v: unknown, lo: number, hi: number) => { const n = Number(v); return Number.isFinite(n) && n >= lo && n <= hi ? n : null; };
const say = (s: string) => { last = s; lastAt = Date.now(); };
const teamOf = (uid: string | null) => (uid ? players.get(uid)?.team ?? null : null);
const recOf = (uid: string): Rec => (rec[uid] ??= { name: out.nameOf(uid), g: 0, w: 0, p: 0, bar: 0, sv: 0 });
function saveRec() { out.save('rec', rec); }

function where() {
  const o: Record<string, [number, number, number]> = {};
  for (const [id, p] of players) o[id] = [Math.round(p.x * 10) / 10, Math.round(p.y * 10) / 10, Math.round(p.a * 100) / 100];
  return o;
}
function ballOut() {
  return { ...snap, x: r1(snap.x), y: r1(snap.y), z: r1(snap.z), vx: r1(snap.vx), vy: r1(snap.vy), vz: r1(snap.vz), own, lt };
}
const r1 = (v: number) => Math.round(v * 10) / 10;
const state = (): Field => ({ teams: Object.fromEntries([...players].map(([id, p]) => [id, p.team])), where: where(), ball: ballOut(), match, dead, rs, rec, longest, last, lastAt, now: Date.now() });
const tell = () => { out.all({ state: state() }); saveLive(); };
/** Tells everybody where the ball is and how it moves now (and what just happened to it, if anything). */
function sendBall(ev?: Record<string, unknown>) { out.all({ op: 'ball', b: ballOut(), ...(ev ?? {}) }); saveLive(); }

/** Puts the ball somewhere, moving so, as of now. */
function putBall(b: Ball, now = Date.now()) {
  snap = { x: b.x, y: b.y, z: b.z, vx: b.vx, vy: b.vy, vz: b.vz, net: b.net, t: now };
  sim = { ...b };
  simT = now;
}
/** The ball as it is now (the dribbler's feet, or moved on from where it was put). */
function ballNow(now = Date.now()): Ball {
  if (own) { const p = players.get(own); if (p) { const d = dribbleAt(p.x, p.y, p.a); return { x: d.x, y: d.y, z: 0, vx: 0, vy: 0, vz: 0, net: '' }; } }
  return ballAt(snap, now);
}
/** The ball dropped where it is (its dribbler gone, or play stopped). */
function drop(now = Date.now()) {
  if (!own) return;
  const b = ballNow(now);
  own = null;
  putBall({ ...b, vx: 0, vy: 0, vz: 0 }, now);
}

// ── kept across a restart: the sides, the ball, a match going ──
let liveAt = 0, liveTimer: ReturnType<typeof setTimeout> | null = null;
function saveLive() {
  const write = () => {
    liveTimer = null; liveAt = Date.now();
    out.save('live', { teams: Object.fromEntries([...players].map(([id, p]) => [id, [p.team, r1(p.x), r1(p.y)]])), match, ball: { x: r1(snap.x), y: r1(snap.y) } });
  };
  if (liveTimer) return;
  const wait = Math.max(0, 3000 - (Date.now() - liveAt));
  if (!wait) write(); else { liveTimer = setTimeout(write, wait); liveTimer.unref?.(); }
}

// ── joining and leaving ──
function join(uid: string, d: Record<string, unknown>) {
  const team = d.team === 'r' || d.team === 'b' ? d.team : null;
  const x = num(d.x, 0, 528), y = num(d.y, 0, 334);
  if (!team || x == null || y == null) return;
  const p = players.get(uid);
  if (p?.team === team) return tell();
  const n = [...players.values()].filter((q) => q.team === team).length;
  if (n >= MAX_SIDE) { out.to(uid, { op: 'note', text: `${TEAM_NAME[team]} has ${MAX_SIDE} already.` }); return; }
  if (p && match && match.phase !== 'done') { out.to(uid, { op: 'note', text: 'Not in the middle of a match: leave first.' }); return; }
  // (a side is joined at its crate: from anywhere else is refused, and the spot is put on open ground)
  const c = CRATES[team].at;
  if (wd(x - c[0], y - c[1]) > NEAR + 20) { out.to(uid, { op: 'note', text: `Pick a bib up at the ${TEAM_NAME[team].toLowerCase()} crate.` }); return; }
  const [ox, oy] = openAt(x, y);
  const now = Date.now();
  players.set(uid, { team, x: ox, y: oy, a: -Math.PI / 2, t: -1, srv: now, since: now, tackleAt: 0, noTouch: 0, jumpAt: 0 });
  say(`${out.nameOf(uid)} joins ${TEAM_NAME[team]}.`);
  tell();
}
function leave(uid: string, why = '') {
  if (!players.has(uid)) return;
  if (own === uid) { drop(); sendBall(); }
  const team = players.get(uid)!.team;
  players.delete(uid);
  windAt.delete(uid);
  if (why) say(why);
  if (match && match.phase !== 'done' && ![...players.values()].some((p) => p.team === team)) {
    match = null;
    say(`Match off: nobody left on ${TEAM_NAME[team]}.`);
  }
}

// ── where players are, and touching the ball ──
function pos(uid: string, d: Record<string, unknown>) {
  const p = players.get(uid);
  if (!p) return;
  const x = num(d.x, 0, 528), y = num(d.y, 0, 334), a = num(d.a, -10, 10), t = num(d.at, 0, 1e13);
  if (x == null || y == null || a == null || t == null) return;
  if (p.t >= 0 && t <= p.t) return;                                // (old news)
  const now = Date.now();
  // nobody stands in a goal's frame or off round the back of the stand: put back on open ground
  let [nx, ny] = blocked(x, y) ? openAt(x, y) : [x, y];
  // just lined up for a kick-off: a place sent from before the line-up reached the page is dropped (the page's next
  // one is from the spot it was put on)
  if (p.placed && now < p.placed.until) {
    if (wd(nx - p.placed.x, ny - p.placed.y) > 24) return;
  }
  {
    // further than a player runs (by the server's clock, and the page's when it has said where it was before): only as
    // far as they could have, and no touches for a moment. Never off: not after a join, a line-up or a restart.
    const sdt = (now - p.srv) / 1000 + 0.25;
    const dt = Math.max(0.05, p.t >= 0 ? Math.min((t - p.t) / 1000, sdt) : sdt);
    const can = RUN * 1.3 * dt + 6, d = wd(nx - p.x, ny - p.y);
    if (d > can) {
      p.jumpAt = now;
      nx = p.x + (nx - p.x) * can / d; ny = p.y + (ny - p.y) * can / d;
      if (blocked(nx, ny)) [nx, ny] = [p.x, p.y];
    }
  }
  p.grace = undefined;
  // on the move by the server's own reckoning (from where they were), not by the page's say-so
  const moved = p.t >= 0 && wd(nx - p.x, ny - p.y) >= 1;
  p.x = nx; p.y = ny; p.a = a; p.t = t; p.srv = now;
  out.all({ op: 'pos', by: uid, x: r1(nx), y: r1(ny), a: Math.round(a * 100) / 100, m: d.m ? 1 : 0, at: Math.round(t) });
  if (d.c) claim(uid, p, now);
  if (d.tk && moved) tackle(uid, p, now);                         // (only on the move, as the server saw it: standing still is no tackle)
}
/** Whether play is on just now (not stopped for a goal, a restart being fetched, a kick-off being lined up). */
function live(now: number) {
  if (dead && now < dead.until) return false;
  if (match && match.phase !== 'play') return false;
  return true;
}
function claim(uid: string, p: Player, now: number) {
  if (own || !live(now) || snap.net || now < p.noTouch || now - p.jumpAt < 500) return;
  if (rs && now < rs.until && rs.team !== p.team) return;
  const b = ballNow(now);
  const keeper = inOwnBox(p.team, p.x, p.y);
  if (b.z > (keeper ? KEEPER_Z : REACH_Z)) return;
  const sp = speedOf(b);
  const d = wd(b.x - p.x, b.y - (p.y + 1));
  if (d > (keeper ? KEEPER_REACH : TOUCH) + SLACK + Math.min(40, sp * 0.12)) return;
  touchedAt = now;
  const saved = keeper && sp > 130 && onTarget(b, p.team === 'r');
  if (sp > (keeper ? HOLD : CONTROL)) {
    // too quick to stop: it comes off them (a keeper gets a hand to it: parried, weaker)
    const nx = (b.x - p.x) / (d || 1), ny = ((b.y - p.y) / YS) / (d || 1);
    const vwx = b.vx, vwy = b.vy / YS, dot = vwx * nx + vwy * ny;
    const k = keeper ? 0.3 : 0.45;
    const rx = (vwx - 2 * Math.min(0, dot) * nx) * k, ry = (vwy - 2 * Math.min(0, dot) * ny) * k;
    putBall({ ...b, vx: rx, vy: ry * YS, vz: Math.max(0, b.vz) * 0.3 }, now);
    lt = uid; ltTeam = p.team; kickFrom = null;
    if (rs) rs = null;
    if (saved) { recOf(uid).sv++; saveRec(); achieve.count(uid, 'soccerSaves'); say(`Saved by ${out.nameOf(uid)}!`); }
    sendBall({ ev: saved ? 'save' : 'block', by: uid });
    if (saved) tell();
    return;
  }
  own = uid; ownAt = now; lt = uid; ltTeam = p.team; kickFrom = null;
  if (rs) rs = null;
  putBall({ ...b, vx: 0, vy: 0, vz: 0 }, now);
  if (saved) {
    recOf(uid).sv++; saveRec();
    achieve.count(uid, 'soccerSaves');
    say(`Saved by ${out.nameOf(uid)}!`);
    sendBall({ ev: 'save', by: uid });
    tell();
    return;
  }
  sendBall({ ev: 'touch', by: uid });
}
function tackle(uid: string, p: Player, now: number) {
  if (!own || own === uid || !live(now)) return;
  const o = players.get(own);
  if (!o || o.team === p.team || now - ownAt < 300 || now - p.tackleAt < 700 || now - p.jumpAt < 500) return;
  const b = dribbleAt(o.x, o.y, o.a);
  const d = wd(b.x - p.x, b.y - (p.y + 1));
  if (d > TACKLE + SLACK) return;
  p.tackleAt = now; touchedAt = now;
  o.noTouch = now + 450;
  const from = own;
  // knocked loose, away from the tackler
  const dx = (b.x - p.x) / (d || 1), dy = ((b.y - p.y) / YS) / (d || 1);
  const s = 60 + Math.random() * 50;
  own = null; lt = uid; ltTeam = p.team; kickFrom = null;
  putBall({ x: b.x, y: b.y, z: 0, vx: dx * s, vy: dy * s * YS, vz: 0, net: '' }, now);
  sendBall({ ev: 'tackle', by: uid, from });
}
function kick(uid: string, d: Record<string, unknown>) {
  const p = players.get(uid);
  if (!p) return;
  const now = Date.now();
  const a = num(d.a, -10, 10);
  // (how long it was wound up is the server's own count from the 'wind' it was sent; without one, a tap)
  const w = windAt.get(uid);
  windAt.delete(uid);
  const h = w != null ? Math.min(60_000, now - w) : 60;
  if (a == null || !live(now)) return;
  let from: { x: number; y: number };
  if (own === uid) from = dribbleAt(p.x, p.y, a);
  else {
    // a first-time kick: a loose ball at their feet, struck as it comes
    if (own || snap.net || now < p.noTouch || (rs && now < rs.until && rs.team !== p.team)) return;
    const b = ballNow(now);
    const keeper = inOwnBox(p.team, p.x, p.y);
    if (b.z > REACH_Z || wd(b.x - p.x, b.y - (p.y + 1)) > (keeper ? KEEPER_REACH : TOUCH) + SLACK + Math.min(40, speedOf(b) * 0.12)) return;
    from = { x: b.x, y: b.y };
  }
  const pw = power(h);
  const aa = a + (Math.random() * 2 - 1) * spreadOf(pw);
  const v = kickVel(aa, pw);
  own = null; lt = uid; ltTeam = p.team; touchedAt = now;
  kickFrom = { uid, x: from.x, y: from.y, team: p.team };
  p.noTouch = now + 220;
  if (rs) rs = null;
  putBall({ x: from.x, y: from.y, z: 0, vx: v.vx, vy: v.vy, vz: v.vz, net: '' }, now);
  sendBall({ ev: 'kick', by: uid, p: Math.round(pw * 100) / 100 });
}

// ── goals, the ball out, restarts ──
function goal(left: boolean, now: number) {
  const conceding: Team = left ? 'r' : 'b';
  const scoring = other(conceding);
  const by = lt, og = !!by && ltTeam === conceding;
  const m = kickFrom && kickFrom.uid === by ? wd((left ? PX0 : PX1) - kickFrom.x, (GY0 + GY1) / 2 - kickFrom.y) / PER_M : 0;
  const inMatch = !!match && match.phase === 'play';
  const name = by ? out.nameOf(by) : '';
  let text = by ? (og ? `Own goal! ${name} puts it past their own keeper.` : `GOAL! ${name} scores for ${TEAM_NAME[scoring]}${m >= 25 ? ` from ${Math.round(m)} m` : ''}.`) : `Goal for ${TEAM_NAME[scoring]}!`;
  if (by && !og) {
    if (inMatch) {
      achieve.count(by, 'soccerGoals');
      recOf(by).g++; recOf(by).name = name;
      match!.scorers[by] = (match!.scorers[by] ?? 0) + 1;
      if (match!.scorers[by] === 3) { achieve.award(by, 'soccerHat'); text = `HAT TRICK! ${name} scores again for ${TEAM_NAME[scoring]}.`; }
    }
    // (the long ones count in a match only: alone in a kickabout, with nobody in goal, a shot from your own half could
    // be tried again and again until the record and Worldie fell)
    if (inMatch && kickFrom && kickFrom.uid === by && inOwnHalf(kickFrom.team, kickFrom.x)) achieve.award(by, 'soccerWorldie');
    if (inMatch && m > 0 && (!longest || m > longest.m)) {
      longest = { uid: by, name, m: Math.round(m * 10) / 10, at: now };
      out.save('longest', longest);
      if (m >= 20) text += ' The longest goal yet!';
    }
    saveRec();
  } else if (by && og && inMatch) achieve.award(by, 'soccerOwn');
  say(text);
  if (match && match.phase === 'play') {
    match.score[scoring]++;
    match.left = Math.max(0, match.ends - now);
    match.phase = 'goal'; match.at = now; match.kick = conceding;
  } else {
    dead = { until: now + GOAL_MS, x: CX, y: CY, team: conceding, why: 'kick-off' };
  }
  own = null;
  out.all({ op: 'goal', team: scoring, by, og, m: Math.round(m), text });
}
/** The ball has gone out over a line: it is fetched back for the other side's restart. */
function wentOut(b: Ball, now: number) {
  let x = b.x, y = b.y, team: Team | null = ltTeam ? other(ltTeam) : null, why = 'throw-in';
  if (b.x < PX0 || b.x > PX1) {
    const left = b.x < PX0, defending: Team = left ? 'r' : 'b';
    if (ltTeam === defending) {                                      // off a defender: a corner
      why = 'corner'; team = other(defending);
      x = left ? PX0 + 2 : PX1 - 2; y = b.y < CY ? PY0 + 2 : PY1 - 2;
    } else {                                                         // off an attacker (or nobody): a goal kick
      why = 'goal kick'; team = defending;
      x = left ? PX0 + AREA - 2 : PX1 - AREA + 2; y = b.y < CY ? AREA_Y[0] + 6 : AREA_Y[1] - 6;
    }
  } else {
    x = Math.max(PX0 + 4, Math.min(PX1 - 4, b.x));
    y = b.y < PY0 ? PY0 + 1 : PY1 - 1;
  }
  dead = { until: now + DEAD_MS, x, y, team, why };
  out.all({ op: 'out', why, team });
}
function restart(now: number) {
  const d = dead!;
  dead = null;
  putBall({ x: d.x, y: d.y, z: 0, vx: 0, vy: 0, vz: 0, net: '' }, now);
  own = null; kickFrom = null;
  rs = d.team ? { team: d.team, until: now + RESTART_MS } : null;
  if (d.why === 'kick-off') lt = null;
  sendBall({ ev: 'restart', why: d.why });
  tell();
}

// ── the match ──
function kickOffLineUp(now: number) {
  const m = match!;
  const pos: Record<string, [number, number, number]> = {};
  for (const t of TEAMS) {
    const ids = [...players].filter(([, p]) => p.team === t).sort((a, b) => a[1].since - b[1].since).map(([id]) => id);
    ids.forEach((id, i) => {
      const [x, y, a] = lineUp(t, i, m.kick === t);
      const p = players.get(id)!;
      p.x = x; p.y = y; p.a = a; p.t = -1; p.jumpAt = 0; p.srv = now; p.placed = { x, y, until: now + 600 };
      pos[id] = [x, y, a];
    });
  }
  own = null; lt = null; ltTeam = null; kickFrom = null; dead = null;
  putBall({ x: CX, y: CY, z: 0, vx: 0, vy: 0, vz: 0, net: '' }, now);
  rs = { team: m.kick, until: now + READY_MS + RESTART_MS };
  m.phase = 'ready'; m.at = now;
  out.all({ op: 'place', pos, id: m.id });
  sendBall({ ev: 'restart', why: 'kick-off' });
}
function startMatch(uid: string) {
  const p = players.get(uid);
  if (!p) return;
  if (match && match.phase !== 'done') { out.to(uid, { op: 'note', text: 'There is a match on already.' }); return; }
  const n = { r: 0, b: 0 };
  for (const q of players.values()) n[q.team]++;
  if (!n.r || !n.b) { out.to(uid, { op: 'note', text: 'A match needs somebody on each side: pick red or blue at the crates.' }); return; }
  const now = Date.now();
  match = { id: ++matchId, phase: 'ready', score: { r: 0, b: 0 }, at: now, left: MATCH_MS, ends: 0, golden: false, kick: Math.random() < 0.5 ? 'r' : 'b', scorers: {} };
  touchedAt = now;
  say(`${out.nameOf(uid)} kicks off a match: ${n.r} v ${n.b}, first to ${TO_WIN} or five minutes.`);
  kickOffLineUp(now);
  tell();
}
function finish(now: number) {
  const m = match!;
  const winner: Team | null = m.score.r > m.score.b ? 'r' : m.score.b > m.score.r ? 'b' : null;
  m.phase = 'done'; m.at = now; m.winner = winner;
  own = null; kickFrom = null; dead = null; rs = null;
  putBall({ x: CX, y: CY, z: 0, vx: 0, vy: 0, vz: 0, net: '' }, now);     // (the ball fetched out of the net, back on the spot)
  sendBall({ ev: 'restart', why: 'full time' });
  for (const [id, p] of players) {
    const r = recOf(id);
    r.name = out.nameOf(id); r.p++;
    if (winner && p.team === winner) {
      r.w++;
      achieve.count(id, 'soccerWins');
      if (m.score[other(winner)] === 0) achieve.award(id, 'soccerClean');
    }
  }
  saveRec();
  say(winner ? `Full time: ${TEAM_NAME[winner]} win ${Math.max(m.score.r, m.score.b)}-${Math.min(m.score.r, m.score.b)}!` : `Full time: a draw, ${m.score.r}-${m.score.b}.`);
  out.all({ op: 'whistle', kind: 'full' });
}

/** Thirty times a second: the ball moved on, goals and the ball out, the match's clock, players gone. */
let lastTick = 0;
function tick() {
  const now = Date.now();
  let changed = false;
  // players gone (a minute's grace after a restart)
  if (now - lastTick > 300) {
    lastTick = now;
    const here = new Set(out.present());
    for (const [id, p] of [...players]) {
      if (p.grace && now < p.grace) continue;
      // (gone from the field: only once it holds for a while, as a page reloading drops out for a moment)
      if (here.has(id)) p.awayAt = 0; else p.awayAt ||= now;
      if ((p.awayAt && now - p.awayAt > AWAY_MS) || now - p.srv > SILENT_MS) { leave(id); changed = true; }
    }
  }
  // the ball, a step at a time
  if (own && !players.has(own)) { own = null; changed = true; }
  if (!own) {
    let n = Math.floor((now - simT) / STEP_MS);
    if (n > 600) { sim = ballAt(snap, now - (now - simT) % STEP_MS); simT = now - (now - simT) % STEP_MS; n = 0; }
    for (let i = 0; i < n; i++) {
      if (atRest(sim)) { simT = now; break; }
      const wasNet = sim.net;
      const ox = sim.x, oy = sim.y;
      const ev = stepBall(sim);
      simT += STEP_MS;
      if (ev === 'post' || ev === 'bar') {
        putBall(sim, simT);
        if (lt && kickFrom && kickFrom.uid === lt) { achieve.award(lt, 'soccerWood'); recOf(lt).bar++; saveRec(); }
        sendBall({ ev: ev });
      }
      if (ev === 'in' && !wasNet && !dead && (!match || match.phase === 'play')) { putBall(sim, simT); sendBall({ ev: 'in' }); goal(sim.net === 'L', now); changed = true; }
      if (!dead && !sim.net && (!match || match.phase === 'play')) {
        const crossed = (sim.y < PY0 - 3 && oy >= PY0 - 3) || (sim.y > PY1 + 3 && oy <= PY1 + 3) || (sim.x < PX0 - 3 && ox >= PX0 - 3) || (sim.x > PX1 + 3 && ox <= PX1 + 3);
        if (crossed) { wentOut(sim, now); changed = true; }
      }
    }
  }
  // a goal or the ball out: put back after a moment
  if (dead && now >= dead.until) { restart(now); changed = true; }
  // the match
  if (match) {
    const m = match;
    if (m.phase === 'ready' && now - m.at >= READY_MS) {
      m.phase = 'play'; m.at = now; m.ends = now + m.left; touchedAt = now;
      out.all({ op: 'whistle', kind: 'start' });
      changed = true;
    } else if (m.phase === 'play') {
      if (now >= m.ends) {
        if (m.score.r === m.score.b && !m.golden) {
          m.golden = true; m.ends = now + GOLDEN_MS;
          say(`Level at full time: the next goal wins!`);
          out.all({ op: 'whistle', kind: 'golden' });
          changed = true;
        } else { m.left = 0; finish(now); changed = true; }
      } else if (now - touchedAt > IDLE_MS) { match = null; say('Match off: nobody has touched the ball for two minutes.'); changed = true; }
    } else if (m.phase === 'goal' && now - m.at >= GOAL_MS) {
      if (m.score.r >= TO_WIN || m.score.b >= TO_WIN || m.golden || m.left <= 0) finish(now);
      else kickOffLineUp(now);
      changed = true;
    } else if (m.phase === 'done' && now - m.at >= DONE_MS) { match = null; changed = true; }
  }
  if (changed) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (d.op === 'pos') return pos(uid, d);                         // (only a player: players who leave are taken off in the tick)
  if (d.op === 'kick') return kick(uid, d);
  if (d.op === 'wind') { if (players.has(uid)) windAt.set(uid, Date.now()); return; }
  if (!out.present().includes(uid)) return;                       // (only somebody at the field, online)
  const now = Date.now();
  switch (d.op) {
    case 'join': return join(uid, d);
    case 'leave': { if (!players.has(uid)) return; leave(uid, `${out.nameOf(uid)} leaves the pitch.`); return tell(); }
    case 'start': return startMatch(uid);
    case 'whistle': {                                             // the referee's whistle, for anybody to blow
      if (now - whistleAt < 2500) return;
      whistleAt = now;
      out.all({ op: 'whistle', kind: 'blow', by: uid });
      return;
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    const r = o.load<Record<string, Rec>>('rec', {});
    rec = {};
    if (r && typeof r === 'object') for (const [id, v] of Object.entries(r)) {
      if (!v || typeof v !== 'object') continue;
      const n = (k: keyof Rec) => (Number.isFinite(Number(v[k])) && Number(v[k]) >= 0 ? Math.floor(Number(v[k])) : 0);
      rec[id] = { name: String(v.name ?? ''), g: n('g'), w: n('w'), p: n('p'), bar: n('bar'), sv: n('sv') };
    }
    const l = o.load<Field['longest']>('longest', null);
    longest = l && typeof l.uid === 'string' && Number.isFinite(l.m) && l.m > 0 ? { uid: l.uid, name: String(l.name ?? ''), m: Number(l.m), at: Number(l.at) || 0 } : null;
    // the sides and a match going, as they were: each player has a minute to come back
    const live_ = o.load<{ teams?: Record<string, unknown>; match?: Match | null; ball?: { x: number; y: number } } | null>('live', null);
    const now = Date.now();
    players.clear();
    if (live_ && typeof live_ === 'object') {
      for (const [id, v] of Object.entries(live_.teams ?? {})) {
        const [t, x, y] = Array.isArray(v) ? v : [];
        if ((t !== 'r' && t !== 'b') || !Number.isFinite(x) || !Number.isFinite(y)) continue;
        players.set(id, { team: t, x: Number(x), y: Number(y), a: 0, t: -1, srv: now, since: now, tackleAt: 0, noTouch: 0, jumpAt: 0, grace: now + GRACE_MS });
      }
      const m = live_.match;
      if (m && typeof m === 'object' && m.phase !== 'done' && m.score && Number.isFinite(m.score.r) && Number.isFinite(m.score.b)) {
        const left = m.phase === 'play' ? Math.max(0, Number(m.ends) - now) : Math.max(0, Number(m.left) || 0);
        // (lined up again for a kick-off once their pages have had a while to come back)
        match = { id: ++matchId, phase: 'goal', score: { r: m.score.r, b: m.score.b }, at: now + 20_000 - GOAL_MS, left: left || 30_000, ends: 0, golden: !!m.golden,
          kick: m.kick === 'b' ? 'b' : 'r', scorers: m.scorers && typeof m.scorers === 'object' ? { ...m.scorers } : {} };
        if (!TEAMS.every((t) => [...players.values()].some((p) => p.team === t))) match = null;
      }
      const bx = num(live_.ball?.x, PX0 - 20, PX1 + 20), by = num(live_.ball?.y, PY0 - 20, PY1 + 20);
      if (bx != null && by != null) putBall({ x: bx, y: by, z: 0, vx: 0, vy: 0, vz: 0, net: '' }, now);
    }
    if (match) { putBall({ x: CX, y: CY, z: 0, vx: 0, vy: 0, vz: 0, net: '' }, now); rs = { team: match.kick, until: now + GRACE_MS }; }
    setInterval(tick, 33).unref?.();
  },
  hello: () => state(),
  message,
  // (whether they are still here is asked of out.present(), which works out everybody's presence, which asks every game
  // what each person is playing: asked again from inside that, it answers from the sides alone)
  // (answered from the sides and the tick's own clock of who has gone: never out.present(), which asks this)
  playing: (uid) => {
    const p = players.get(uid);
    if (!p || p.awayAt) return null;
    return { game: 'Soccer', waiting: false, says: match && match.phase !== 'done' ? 'playing a soccer match' : 'kicking a ball about' };
  },
  going: () => (match && match.phase !== 'done' ? 'a soccer match' : players.size ? 'a kickabout' : null),
};
export default game;
