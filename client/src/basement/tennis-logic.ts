// The tennis court's rules and numbers, the same on the page (./tennis.tsx) and the server (server/basement/tennis.ts):
// the court, how a ball flies and bounces and meets the net, how a swing is judged and where it sends the ball, the
// score, and the shape of the state the server sends. No DOM here.
//
// The ball is never sent place by place. Each shot (a serve, a return, a feed from the machine) is its start: where it
// left the racket, how fast, and when by the server's clock; everything after (its arc, its bounces, the net cord, the
// fence) follows from that through path() below, the same on every page and on the server. So every page draws the same
// ball, and the server can rule on it (in, out, net, a second bounce) from the shot alone.
import { LAYOUT } from './tennis.gen.ts';

export const ID = 'tennis';
const T = LAYOUT.things as Record<string, any>;

// ── the court (scripts/basement/tennis.py COURT) ──
export type Court = { dl: number; dr: number; sl: number; sr: number; top: number; bot: number; net: number; svt: number; svb: number; cx: number; netH: number; post: number[]; fence: number[] };
export const COURT = T.court as Court;
const C = COURT;
const [FX0, FY0, FX1, FY1] = C.fence;

/** The ends: 0 the top (far) one, 1 the bottom (near) one. Which way the far end's player faces the net, in y. */
export const toNet = (end: number) => (end === 0 ? 1 : -1);
/** Where somebody at each end may be: their own half, out to the fence, short of the net. */
export function bounds(end: number) {
  return end === 0 ? { x0: FX0 + 8, x1: FX1 - 8, y0: FY0 + 8, y1: C.net - 12 } : { x0: FX0 + 8, x1: FX1 - 8, y0: C.net + 14, y1: FY1 - 6 };
}
export const clampTo = (end: number, x: number, y: number) => {
  const b = bounds(end);
  return { x: Math.max(b.x0, Math.min(b.x1, x)), y: Math.max(b.y0, Math.min(b.y1, y)) };
};
/** Where each end's player waits, and the serving spots (deuce: the server's right, ad: their left). */
export const SPOT = [{ x: C.cx, y: C.top - 14 }, { x: C.cx, y: C.bot + 14 }];
export function serveSpot(end: number, deuce: boolean) {
  const right = end === 1 ? 1 : -1;                         // (the near player faces up the picture: their right is ours)
  return { x: C.cx + (deuce ? right : -right) * 26, y: end === 0 ? C.top - 6 : C.bot + 8 };
}
/** A server shuffles along behind their own half of the baseline, no further. */
export function serveBounds(end: number, deuce: boolean) {
  const s = serveSpot(end, deuce), left = s.x < C.cx;
  return { x0: left ? C.sl + 2 : C.cx + 4, x1: left ? C.cx - 4 : C.sr - 2, y: s.y };
}

// ── people ──
/** How fast a player runs (dots a second). */
export const RUN = 96;
/** How far to the side of a player a ball can be and still be reached (dots), and how high. */
export const REACH = 24, REACH_H = 46;
/** The swing's window either side of the perfect moment (ms): inside CLEAN a hit goes where it is aimed, out to SPRAY
 *  it goes wider and longer or flatter the further off; past SPRAY it is a miss. */
export const CLEAN = 30, SPRAY = 170;

// ── the ball ──
/** Gravity (dots a second a second), and how much of its speed a bounce keeps (up, and along). */
export const G = 170, KEEP_UP = 0.62, KEEP_ALONG = 0.8;
/** How long after the ball bounces (out, or a second time) a page's swing that says it came first is still heard. */
export const GRACE = 440;
/** A ball that just touches the band (within this much of its top, dots) clips the net cord. */
const CLIP = 1.6;

export type Shot = {
  /** its number in the point (0 the serve or the feed), and a seed for its net cord */
  n: number; s: number;
  /** when it left the racket (server ms), where (ground x, y and height h) and how fast (dots a second) */
  t0: number; x: number; y: number; h: number; vx: number; vy: number; vh: number;
  /** which end hit it (the machine hits from the end facing its player); a serve, a return, a feed */
  by: number; kind: 'serve' | 'rally' | 'feed';
  /** how clean the hit was (ms off the perfect moment, for the page to say) */
  e?: number;
};
type Seg = { t: number; x: number; y: number; h: number; vx: number; vy: number; vh: number; roll?: boolean; end?: number };
export type Path = { segs: Seg[]; bounces: { t: number; x: number; y: number }[]; net: { t: number; x: number; over: boolean; clip: boolean } | null; fence: { t: number; x: number; y: number }[]; dead: number };

/** The top of the net's band at x (it sags a little to the strap in the middle). */
export function netTop(x: number) {
  const u = (x - C.post[0]) / (C.post[1] - C.post[0]);
  return C.netH - 2 * Math.sin(Math.max(0, Math.min(1, u)) * Math.PI);
}
const hash = (a: number, b: number) => { let h = (a * 374761393 + b * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };

const pathCache = new Map<string, Path>();
const keyOf = (s: Shot) => `${s.t0}|${s.x}|${s.y}|${s.h}|${s.vx}|${s.vy}|${s.vh}|${s.s}`;
/** Where a shot goes: free flight from one event to the next (the ground, the net, the fence), each bounce keeping less,
 *  until it rolls to a stop. Times in ms from the shot's t0. */
export function path(shot: Shot): Path {
  const k = keyOf(shot);
  const hit = pathCache.get(k);
  if (hit) return hit;
  const segs: Seg[] = [], bounces: Path['bounces'] = [], fence: Path['fence'] = [];
  let net: Path['net'] = null;
  let s: Seg = { t: 0, x: shot.x, y: shot.y, h: Math.max(0, shot.h), vx: shot.vx, vy: shot.vy, vh: shot.vh };
  let crossed = false;
  for (let i = 0; i < 14 && s.t < 7000; i++) {
    segs.push(s);
    if (s.roll) break;
    // the next event: the ground, the net's plane, the fence
    const tg = (s.vh + Math.sqrt(s.vh * s.vh + 2 * G * s.h)) / G;
    let tn = Infinity;
    if (!crossed && net === null && Math.abs(s.vy) > 1e-6) { const d = (C.net - s.y) / s.vy; if (d > 1e-4) tn = d; }
    let tw = Infinity, wall = '';
    const wx = s.vx > 0 ? (FX1 - 2 - s.x) / s.vx : s.vx < 0 ? (FX0 + 2 - s.x) / s.vx : Infinity;
    const wy = s.vy > 0 ? (FY1 - 1 - s.y) / s.vy : s.vy < 0 ? (FY0 + 1 - s.y) / s.vy : Infinity;
    if (wx > 1e-4 && wx < tw) { tw = wx; wall = 'x'; }
    if (wy > 1e-4 && wy < tw) { tw = wy; wall = 'y'; }
    const tmin = Math.min(tg, tn, tw);
    const at = (dt: number) => ({ x: s.x + s.vx * dt, y: s.y + s.vy * dt, h: s.h + s.vh * dt - (G / 2) * dt * dt, vh: s.vh - G * dt });
    const p = at(tmin);
    const t = s.t + tmin * 1000;
    if (tmin === tn) {
      const top = netTop(p.x);
      const inside = p.x >= C.post[0] - 1 && p.x <= C.post[1] + 1;
      crossed = true;
      if (inside && p.h < top + CLIP) {
        if (p.h > top - CLIP) {                                   // the cord: over, or back, as the seed falls
          const over = hash(shot.s, shot.n) < 0.55;
          net = { t, x: p.x, over, clip: true };
          s = { t, x: p.x, y: C.net + (over ? Math.sign(s.vy) : -Math.sign(s.vy)) * 1.2, h: top + 1, vx: s.vx * 0.5, vy: s.vy * (over ? 0.32 : -0.14), vh: 22 };
        } else {                                                  // into the net: it drops at its foot
          net = { t, x: p.x, over: false, clip: false };
          s = { t, x: p.x, y: C.net - Math.sign(s.vy) * 1.5, h: Math.max(0, p.h), vx: s.vx * 0.1, vy: -s.vy * 0.08, vh: 0 };
        }
        continue;
      }
      s = { t, x: p.x, y: p.y + Math.sign(s.vy) * 0.01, h: p.h, vx: s.vx, vy: s.vy, vh: p.vh };
      continue;
    }
    if (tmin === tw) {                                            // the fence: it rattles into it and drops
      fence.push({ t, x: p.x, y: p.y });
      s = { t, x: p.x, y: p.y, h: Math.max(0, p.h), vx: wall === 'x' ? -s.vx * 0.2 : s.vx * 0.3, vy: wall === 'y' ? -s.vy * 0.2 : s.vy * 0.3, vh: Math.min(0, p.vh) };
      continue;
    }
    bounces.push({ t, x: p.x, y: p.y });                          // the ground
    const up = -p.vh * KEEP_UP;
    if (up < 14 || bounces.length > 6) {                          // too little left to bounce: it rolls to a stop
      const v = Math.hypot(s.vx, s.vy) * KEEP_ALONG;
      const f = v > 0 ? KEEP_ALONG : 0;
      s = { t, x: p.x, y: p.y, h: 0, vx: s.vx * f, vy: s.vy * f, vh: 0, roll: true, end: t + (v / ROLL_DECEL) * 1000 };
      continue;
    }
    s = { t, x: p.x, y: p.y, h: 0, vx: s.vx * KEEP_ALONG, vy: s.vy * KEEP_ALONG, vh: up };
  }
  const last = segs[segs.length - 1];
  const out: Path = { segs, bounces, net, fence, dead: last.roll ? (last.end ?? last.t) : last.t };
  pathCache.set(k, out);
  if (pathCache.size > 64) pathCache.delete(pathCache.keys().next().value as string);
  return out;
}
const ROLL_DECEL = 70;

/** Where the shot's ball is `ms` after it was hit. */
export function ballAt(shot: Shot, ms: number): { x: number; y: number; h: number; bounced: number } {
  const p = path(shot);
  let g = p.segs[0];
  for (const s of p.segs) if (s.t <= ms) g = s; else break;
  const bounced = p.bounces.filter((b) => b.t <= ms).length;
  if (g.roll) {
    const v = Math.hypot(g.vx, g.vy);
    if (v < 1e-6) return { x: g.x, y: g.y, h: 0, bounced };
    const tmax = v / ROLL_DECEL, dt = Math.min(tmax, Math.max(0, (ms - g.t) / 1000));
    const d = v * dt - (ROLL_DECEL / 2) * dt * dt;
    return { ...clampFence(g.x + (g.vx / v) * d, g.y + (g.vy / v) * d), h: 0, bounced };
  }
  const dt = Math.max(0, (ms - g.t) / 1000);
  return { x: g.x + g.vx * dt, y: g.y + g.vy * dt, h: Math.max(0, g.h + g.vh * dt - (G / 2) * dt * dt), bounced };
}
const clampFence = (x: number, y: number) => ({ x: Math.max(FX0 + 2, Math.min(FX1 - 2, x)), y: Math.max(FY0 + 1, Math.min(FY1 - 1, y)) });

// ── in and out ──
/** Whether a ball that lands at (x, y) is in: in the singles court on the far side of the net from the end that hit it
 *  (a line is in), or, for a serve, in the service box across from the server (`deuce`: served from their right). */
export function isIn(by: number, x: number, y: number, serve?: { deuce: boolean }) {
  const toEnd = 1 - by;
  const yin = toEnd === 0 ? y >= (serve ? C.svt : C.top) - 1 && y < C.net : y > C.net && y <= (serve ? C.svb : C.bot) + 1;
  if (!yin) return false;
  if (!serve) return x >= C.sl - 1 && x <= C.sr + 1;
  const s = serveSpot(by, serve.deuce), fromLeft = s.x < C.cx;
  return fromLeft ? x >= C.cx - 1 && x <= C.sr + 1 : x >= C.sl - 1 && x <= C.cx + 1;
}

/** Whether a shot is still in play `ms` after it was hit: not if it has gone into the net, or landed out (a serve: out
 *  of its box, `deuce` saying which). A ball can be volleyed before it lands, wherever it was going. */
export function playable(shot: Shot, ms: number, deuce = true) {
  if (shot.kind === 'feed') return true;
  const p = path(shot);
  if (p.net && !p.net.over && ms >= p.net.t) return false;
  const b0 = p.bounces[0];
  return !b0 || ms < b0.t || isIn(shot.by, b0.x, b0.y, shot.kind === 'serve' ? { deuce } : undefined);
}

// ── the swing ──
export type Strike = { ok: true; shot: Shot; e: number } | { ok: false; why: 'early' | 'late' | 'reach' | 'high' | 'none'; e?: number };
/** The perfect moment to meet a shot coming to `end` for a player stood at (px, py): the ball crossing the line just in
 *  front of them, toward the net, having bounced once if it must (a serve must) and not yet twice. ms from its t0, or
 *  null if it never comes there in time (it dies first, or it is not coming to them at all). */
export function idealMs(shot: Shot, end: number, px: number, py: number): number | null {
  if (shot.by === end) return null;
  const line = py + toNet(end) * 4;
  const p = path(shot);
  const two = p.bounces.length >= 2 ? p.bounces[1].t : p.dead;
  const first = shot.kind === 'serve' ? (p.bounces[0]?.t ?? Infinity) : 0;
  let prev = ballAt(shot, 0);
  for (let t = 10; t <= two; t += 10) {
    const b = ballAt(shot, t);
    const crossed = end === 1 ? prev.y < line && b.y >= line : prev.y > line && b.y <= line;
    if (crossed && t >= first) return t - 10 + 10 * Math.abs((line - prev.y) / ((b.y - prev.y) || 1));
    prev = b;
  }
  return null;
}

/** Where the ball must go up from (x, y, h) to land at (tx, ty) and clear the net by `margin`: its time in the air
 *  (seconds), the longer of what `pace` (dots a second along the ground) asks and what the net allows. */
function flightTime(x: number, y: number, h: number, tx: number, ty: number, pace: number, margin: number) {
  const d = Math.hypot(tx - x, ty - y);
  let t = d / pace;
  const crossesNet = (y - C.net) * (ty - C.net) < 0;
  if (crossesNet) {
    const r = Math.abs((C.net - y) / (ty - y));
    const nx = x + (tx - x) * r;
    const need = netTop(nx) + margin;
    const tn = Math.sqrt(Math.max(0, (2 * (need - h * (1 - r))) / (G * r * (1 - r))));
    t = Math.max(t, tn);
  }
  return Math.max(0.3, t);
}
const r2 = (v: number) => Math.round(v * 100) / 100;
/** A shot sent from (x, y, h) to land at (tx, ty) after `t` seconds. */
function launch(x: number, y: number, h: number, tx: number, ty: number, t: number) {
  return { x: r2(x), y: r2(y), h: r2(h), vx: r2((tx - x) / t), vy: r2((ty - y) / t), vh: r2((G * t * t / 2 - h) / t) };
}

/** A swing by the player at `end`, stood at (px, py), at `at` (server ms), aimed at (ax, ay), at the shot coming:
 *  where the ball goes, or why it was missed. Timed right, it goes where it is aimed with pace; early, it is pulled
 *  wide and flies long; late, it is pushed wide and hit flat (into the net, if late enough). */
export function strike(shot: Shot, end: number, px: number, py: number, ax: number, ay: number, at: number, deuce = true, jit: number[] = [0, 0]): Strike {
  if (!playable(shot, at - shot.t0, deuce)) return { ok: false, why: 'none' };
  const ideal = idealMs(shot, end, px, py);
  if (ideal == null) return { ok: false, why: 'none' };
  const e = at - (shot.t0 + ideal);
  if (e < -SPRAY) return { ok: false, why: 'early', e };
  if (e > SPRAY) return { ok: false, why: 'late', e };
  const b = ballAt(shot, at - shot.t0);
  if (b.bounced >= 2) return { ok: false, why: 'late', e };
  if (shot.kind === 'serve' && b.bounced < 1) return { ok: false, why: 'early', e };      // (a serve must bounce first)
  if (Math.abs(b.x - px) > REACH) return { ok: false, why: 'reach', e };
  if (b.h > REACH_H) return { ok: false, why: 'high', e };
  return { ok: true, e: Math.round(e), shot: aimShot(end, b.x, b.y, b.h, ax, ay, e, b.x - px, shot.n + 1, shot.s, at, 'rally', undefined, jit) };
}

/** How far a hit lands from where it was aimed (dots, one standard deviation), clean and at the edge of the window:
 *  nobody puts every ball on the line. (With no scatter a clean hit landed exactly on the aim, so the best play was to
 *  aim every ball at a far corner, an inch inside both lines, with no risk.) The server rolls it; a page drawing its own
 *  hit before the server's comes leaves it out. */
export const SCATTER = 3.5, SCATTER_OFF = 7;
/** The ball sent from where the racket met it toward the aim, sprayed by how far off the timing was, and scattered a
 *  little about the aim by `jit` (two numbers from a bell curve, the server's). */
function aimShot(end: number, bx: number, by: number, bh: number, ax: number, ay: number, e: number, side: number, n: number, seed: number, at: number, kind: Shot['kind'], serve?: { deuce: boolean }, jit: number[] = [0, 0]): Shot {
  const dir = toNet(end);
  // the aim, kept to the far side of the net (and not into the net's foot)
  let tx = Math.max(C.dl - 30, Math.min(C.dr + 30, Number.isFinite(ax) ? ax : C.cx));
  let ty = Number.isFinite(ay) ? ay : (end === 0 ? C.bot - 20 : C.top + 20);
  const yMin = C.net + dir * 26;                                   // (at least this far past the net)
  ty = dir > 0 ? Math.max(yMin, Math.min(FY1 - 4, ty)) : Math.min(yMin, Math.max(FY0 + 4, ty));
  const off = Math.max(0, Math.abs(e) - CLEAN) / (SPRAY - CLEAN);   // 0 clean .. 1 at the edge of the window
  const sgn = e < 0 ? -1 : 1, hand = side >= 0 ? 1 : -1;
  tx += sgn * hand * off * (serve ? 22 : 34);                      // wide: pulled when early, pushed when late
  const sc = (serve ? 0.8 : 1) * (SCATTER + SCATTER_OFF * off);
  tx += (Number(jit[0]) || 0) * sc; ty += (Number(jit[1]) || 0) * sc * 0.8;
  ty += dir * (e < 0 ? off * 40 : -off * 14);                      // early: long; late: short
  const pace = (serve ? 150 + 70 * (1 - off) : 112 + 66 * (1 - off)) * (e > 0 ? 1 + 0.3 * off : 1 - 0.15 * off);
  let t = flightTime(bx, by, bh, tx, ty, pace, serve ? 3 : 5);
  if (e > CLEAN) t *= 1 - 0.32 * off;                              // late: flatter (the net comes into it)
  return { n, s: seed, t0: Math.round(at), by: end, kind, e: Math.round(e), ...launch(bx, by, Math.max(2, bh), tx, ty, t) };
}

// ── the serve ──
/** The toss: up from the hand and down again. The perfect moment to hit it is at the top (TOSS_TOP ms after it leaves
 *  the hand); it is dropped (and tossed again) if not hit before TOSS_DROP. */
export const TOSS_UP = 94, TOSS_H0 = 24, TOSS_TOP = Math.round((TOSS_UP / G) * 1000), TOSS_DROP = Math.round(((TOSS_UP + Math.sqrt(TOSS_UP * TOSS_UP + 2 * G * (TOSS_H0 - 8))) / G) * 1000);
export type Toss = { t: number; x: number; y: number };
export const tossBall = (toss: Toss, end: number) => (ms: number) => ({ x: toss.x + 6, y: toss.y + toNet(end) * 2, h: TOSS_H0 + TOSS_UP * (ms / 1000) - (G / 2) * (ms / 1000) ** 2 });
/** A serve struck at `at` from a toss: aimed at the box across, sprayed by how far off the top of the toss it was. */
export function serve(toss: Toss, end: number, deuce: boolean, ax: number, ay: number, at: number, seed: number, jit: number[] = [0, 0]): Strike {
  const e = at - (toss.t + TOSS_TOP);
  if (e < -SPRAY) return { ok: false, why: 'early', e };
  if (e > SPRAY) return { ok: false, why: 'late', e };
  const b = tossBall(toss, end)(at - toss.t);
  return { ok: true, e: Math.round(e), shot: aimShot(end, b.x, b.y, b.h, ax, ay, e, 1, 0, seed, at, 'serve', { deuce }, jit) };
}

// ── the machine ──
/** A feed from the machine at the end facing its player: somewhere in their half, never the same twice. */
export function feed(playerEnd: number, k: number, seed: number, at: number): Shot {
  const from = 1 - playerEnd;
  const mx = C.cx + (hash(seed, k * 7 + 1) - 0.5) * 30, my = from === 0 ? C.top - 10 : C.bot + 12;
  const tx = C.sl + 12 + hash(seed, k * 7 + 2) * (C.sr - C.sl - 24);
  const deep = hash(seed, k * 7 + 3);
  const ty = playerEnd === 1 ? C.svb - 14 + deep * 46 : C.svt + 14 - deep * 46;
  const pace = 96 + hash(seed, k * 7 + 4) * 44 + Math.min(30, k * 1.5);
  const t = flightTime(mx, my, 16, tx, ty, pace, 7);
  return { n: k, s: seed, t0: Math.round(at), by: from, kind: 'feed', ...launch(mx, my, 16, tx, ty, t) };
}

// ── the score ──
/** First to seven points, and two clear. */
export const TO = 7;
export const matchWon = (a: number, b: number) => (a >= TO || b >= TO) && Math.abs(a - b) >= 2;
/** Who serves the point after `played` points: the first server once, then two each (as in a tie-break). */
export const serverOf = (first: number, played: number) => (played === 0 ? first : Math.floor((played + 1) / 2) % 2 === 0 ? first : 1 - first);
/** From the deuce court (the server's right) on the even points. */
export const deuceOf = (played: number) => played % 2 === 0;
/** Ends are changed after every six points. */
export const CHANGE_EVERY = 6;

/** The state the server sends. `a` and `b` are the two players (by uid, as they came on court); `at` which end each is at
 *  just now; the score by player; `srv` who serves (0 a, 1 b); serve 1 or 2; the shot in the air (and the toss before it);
 *  rally: shots in this point that landed in. */
export type Match = { id: number; a: string; b: string; at: [number, number]; pts: [number, number]; first: number; played: number; srv: number; second: boolean;
  phase: 'serve' | 'rally' | 'point' | 'over'; rally: number; best: number; winner?: number; until?: number; change?: boolean };
export type Drill = { uid: string; end: number; k: number; run: number; best: number; next: number; seed: number };
export type Call = { text: string; at: number; x: number; y: number; kind: string };
export type Records = {
  w: Record<string, { w: number; l: number; name: string }>;
  rally: { n: number; a: string; b: string; at: number } | null;
  runs: Record<string, { n: number; name: string; at: number }>;
  racket: Record<string, number>;
};
export type Tennis = { ends: [string | null, string | null]; match: Match | null; drill: Drill | null; shot: Shot | null; toss: Toss | null; call: Call | null; rec: Records; last: string; lastAt: number; now: number };
/** The rackets' colours, in the order of the rows of racket.png. */
export const RACKETS = ['#d8282e', '#2f62d8', '#f2c230', '#2e9a48', '#1c1c22'];
export const newRecords = (): Records => ({ w: {}, rally: null, runs: {}, racket: {} });
