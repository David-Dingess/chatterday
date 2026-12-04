// The soccer field's numbers and rules, shared by the page (client/src/basement/soccer.tsx) and the server
// (server/basement/soccer.ts). No DOM in here.
//
// The pitch is drawn by scripts/basement/soccer.py, which writes its numbers into the layout (things.pitch): the goal
// lines and touchlines, the goal mouths, the boxes. Everything is in the picture's own dots; but the picture is seen
// from above and a little in front, so a distance up it is YS of the same distance across: whatever must be the same
// every way (a player's speed, a kick, how near the ball is) is worked out with the up-and-down part divided by YS
// ("world" distances: wd()).
//
// The ball is the server's. It is moved one fixed step at a time (stepBall: the same on both sides), so a page given
// where it was and how it was moving at a moment (a Snap) works out where it is now by itself, and is told again only
// when something changes it: a kick, a touch, a post, a restart. Players are moved by their own pages (W A S D) and
// say where they are eight times a second; a touch on the ball is asked for by the toucher's page (it sees the ball
// at its feet) and decided by the server against its own ball.
import { LAYOUT } from './soccer.gen.ts';

export const ID = 'soccer';
const P = (LAYOUT.things as Record<string, any>).pitch as {
  px0: number; px1: number; py0: number; py1: number; cx: number; cy: number; gy0: number; gy1: number; goalH: number; net: number; lean: number;
  box: number; boxY: number[]; area: number; areaY: number[]; spot: number; ys: number;
};
export const PX0 = P.px0, PX1 = P.px1, PY0 = P.py0, PY1 = P.py1, CX = P.cx, CY = P.cy;
export const GY0 = P.gy0, GY1 = P.gy1, GOAL_H = P.goalH, NET = P.net, YS = P.ys;
export const BOX = P.box, BOX_Y = P.boxY, AREA = P.area, AREA_Y = P.areaY, SPOT = P.spot;
/** Each side's bib crate at the halfway line, and where one stands to pick a bib up: a side is joined there. */
export const CRATES = (LAYOUT.things as Record<string, any>).crates as Record<'r' | 'b', { hit: number[]; at: number[] }>;
/** How near a crate one must be to join its side (world dots), on the page and (with a little to spare) the server. */
export const NEAR = 30;
/** Dots (across) to the metre: the pitch is 100 m long. */
export const PER_M = (PX1 - PX0) / 100;

// ── the sides ──
export type Team = 'r' | 'b';
export const TEAMS: Team[] = ['r', 'b'];
export const TEAM_NAME: Record<Team, string> = { r: 'Red', b: 'Blue' };
export const TEAM_COLOUR: Record<Team, string> = { r: '#d8302c', b: '#2f62d8' };
export const other = (t: Team): Team => (t === 'r' ? 'b' : 'r');
/** At most this many a side. */
export const MAX_SIDE = 5;
/** Red defends the left goal and attacks the right; blue the other way. */
export const ownGoalX = (t: Team) => (t === 'r' ? PX0 : PX1);
/** Whether (x, y) is inside a side's own penalty box (where its players are keepers: they catch the ball). */
export function inOwnBox(t: Team, x: number, y: number) {
  if (y < BOX_Y[0] || y > BOX_Y[1]) return false;
  return t === 'r' ? x >= PX0 - 4 && x <= PX0 + BOX : x <= PX1 + 4 && x >= PX1 - BOX;
}
/** Whether (x, y) is in a side's own half. */
export const inOwnHalf = (t: Team, x: number) => (t === 'r' ? x < CX : x > CX);

// ── distances ──
/** A distance as it is on the ground: the up-and-down part of it divided by YS. */
export const wd = (dx: number, dy: number) => Math.hypot(dx, dy / YS);

// ── players ──
/** How fast a player runs (world dots a second); slower with the ball at their feet, slower still winding up a kick. */
export const RUN = 74, WITH_BALL = 0.86, WINDING = 0.6;
/** How fast a player turns to face the way they are running (radians a second): the kick goes the way they face. */
export const TURN = 10;
/** Where the ball sits at a dribbler's feet: this far ahead of them, the way they face (world dots). */
export const DRIB = 8;
/** How near the ball must be to a player's feet for them to take it; a keeper in their own box reaches further; a tackle. */
export const TOUCH = 8, KEEPER_REACH = 15, TACKLE = 10;
/** A ball moving faster than this (world dots a second) is not taken but bounces off whoever it hits (a keeper holds it). */
export const CONTROL = 200;
/** A ball higher than this (dots) is over a player's head; a keeper reaches higher. */
export const REACH_Z = 10, KEEPER_Z = 26;
/** Where players may go: round the pitch and a little off it, but never into a goal's frame. */
export function blocked(x: number, y: number) {
  if (x < PX0 - 16 || x > PX1 + 16 || y < PY0 - 6 || y > PY1 + 14) return true;
  if (y >= GY0 - 5 && y <= GY1 + 4 && (x <= PX0 + 3 && x >= PX0 - NET - 4 || x >= PX1 - 3 && x <= PX1 + NET + 4)) return true;
  return false;
}
/** The nearest place to (x, y) a player may be: inside the bounds, and out of a goal's frame (put in front of it). */
export function openAt(x: number, y: number): [number, number] {
  x = Math.max(PX0 - 16, Math.min(PX1 + 16, x));
  y = Math.max(PY0 - 6, Math.min(PY1 + 14, y));
  if (blocked(x, y)) {
    if (x < (PX0 + PX1) / 2) x = PX0 + 4; else x = PX1 - 4;
  }
  return [x, y];
}
/** The ball at a dribbler's feet, facing `a` (radians, world): kept inside the lines. */
export function dribbleAt(x: number, y: number, a: number) {
  return { x: Math.max(PX0 + 3, Math.min(PX1 - 3, x + Math.cos(a) * DRIB)), y: Math.max(PY0 + 2, Math.min(PY1 - 2, y + Math.sin(a) * DRIB * YS + 1)) };
}
/** How a player is facing, as one of the four ways people are drawn. */
export function faceOf(a: number): 'down' | 'up' | 'left' | 'right' {
  const c = Math.cos(a), s = Math.sin(a);
  if (Math.abs(c) >= Math.abs(s) * 0.9) return c < 0 ? 'left' : 'right';
  return s < 0 ? 'up' : 'down';
}

// ── kicking ──
/** How hard a kick is for Space held this long (0..1): it winds up to full in POWER_UP ms, then falls away again and
 *  comes back round (held too long, it is a weak scuff), so the best is never there to be held. */
export const POWER_UP = 800;
export function power(heldMs: number) {
  const t = ((heldMs % (POWER_UP * 2)) + POWER_UP * 2) % (POWER_UP * 2);
  const p = t < POWER_UP ? t / POWER_UP : 2 - t / POWER_UP;
  return Math.max(0.06, Math.min(1, p));
}
/** A kick's speed (world dots a second) and its lift: a hard one leaves the ground, and a very hard one rises over the
 *  crossbar unless it has far enough to come down. */
export const kickSpeed = (p: number) => 80 + 250 * p;
export const kickLift = (p: number) => (p > 0.58 ? (p - 0.58) * 460 : 0);
/** The ball's motion for a kick at `a` (radians, world), power p. */
export function kickVel(a: number, p: number) {
  const s = kickSpeed(p);
  return { vx: Math.cos(a) * s, vy: Math.sin(a) * s * YS, vz: kickLift(p) };
}
/** How far off its line a kick may go (radians either way): a little, more the harder it is struck. */
export const spreadOf = (p: number) => 0.02 + 0.07 * p * p;

// ── the ball ──
export type Ball = { x: number; y: number; z: number; vx: number; vy: number; vz: number; net: '' | 'L' | 'R' };
/** Where the ball was and how it was moving at a moment (`t`, the server's clock, ms). */
export type Snap = Ball & { t: number };
export const STEP_MS = 1000 / 60;
const DT = 1 / 60;
const G = 420;                        // (dots a second, a second: it falls)
const FRIC_K = 0.9, FRIC_C = 22;      // (rolling: slowed by a share of its speed and a little more)
const R = 3.5;                        // the ball's radius
/** The ball's speed along the ground (world dots a second). */
export const speedOf = (b: { vx: number; vy: number }) => wd(b.vx, b.vy);
export const atRest = (b: Ball) => b.z <= 0 && b.vz === 0 && b.vx === 0 && b.vy === 0;
/** Where the ball bounces back off what is round the pitch (the stand, the benches, the hedges): it never leaves. */
const OUTER = { x0: 14, x1: 514, y0: PY0 - 10, y1: PY1 + 16 };
const POSTS: [number, number][] = [[PX0, GY0], [PX0, GY1], [PX1, GY0], [PX1, GY1]];

/** One fixed step of the ball. Returns what it hit, if anything: 'post', 'bar', 'in' (into a net: ball.net says which). */
export function stepBall(b: Ball): '' | 'post' | 'bar' | 'in' {
  if (atRest(b)) return '';
  let ev: '' | 'post' | 'bar' | 'in' = '';
  const ox = b.x, oy = b.y;
  if (b.z > 0 || b.vz > 0) {
    b.vz -= G * DT;
    b.x += b.vx * DT; b.y += b.vy * DT; b.z += b.vz * DT;
    b.vx *= 0.9985; b.vy *= 0.9985;
    if (b.z <= 0) {
      b.z = 0;
      if (b.vz < -50) { b.vz = -b.vz * 0.42; b.vx *= 0.82; b.vy *= 0.82; } else b.vz = 0;
    }
  } else {
    const sp = speedOf(b);
    if (sp > 0) {
      const f = Math.max(0, sp - (FRIC_K * sp + FRIC_C) * DT) / sp;
      b.vx *= f; b.vy *= f;
      if (speedOf(b) < 1.5) { b.vx = 0; b.vy = 0; }
    }
    b.x += b.vx * DT; b.y += b.vy * DT;
  }
  if (b.net) {
    // in the net: it sags and stops, held between the back, the sides and the roof
    const L = b.net === 'L', back = L ? PX0 - NET + 2 : PX1 + NET - 2, line = L ? PX0 - 1 : PX1 + 1;
    if (L ? b.x < back : b.x > back) { b.x = back; b.vx = -b.vx * 0.15; }
    if (L ? b.x > line : b.x < line) { b.x = line; b.vx = -b.vx * 0.15; }
    if (b.y < GY0 + R) { b.y = GY0 + R; b.vy = -b.vy * 0.2; }
    if (b.y > GY1 - R) { b.y = GY1 - R; b.vy = -b.vy * 0.2; }
    if (b.z > GOAL_H - 8) { b.z = GOAL_H - 8; b.vz = Math.min(0, b.vz); }
    b.vx *= 0.9; b.vy *= 0.9;
    if (Math.abs(b.vx) + Math.abs(b.vy) < 2) { b.vx = 0; b.vy = 0; }
    return '';
  }
  // the posts (below the bar's height): round, the ball bounces off them
  if (b.z < GOAL_H) {
    for (const [px, py] of POSTS) {
      const dx = b.x - px, dy = (b.y - py) / YS, d = Math.hypot(dx, dy);
      if (d < R + 1.5 && d > 0.001) {
        const nx = dx / d, ny = dy / d, vwx = b.vx, vwy = b.vy / YS;
        const dot = vwx * nx + vwy * ny;
        if (dot < 0) {
          const rx = (vwx - 2 * dot * nx) * 0.6, ry = (vwy - 2 * dot * ny) * 0.6;
          b.vx = rx; b.vy = ry * YS;
          ev = 'post';
        }
        b.x = px + nx * (R + 1.6); b.y = py + ny * (R + 1.6) * YS;
      }
    }
  }
  // across a goal line between the posts: under the bar it is in; at the bar's height it comes off it
  for (const L of [true, false]) {
    const gl = L ? PX0 : PX1;
    const crossed = L ? ox >= gl && b.x < gl : ox <= gl && b.x > gl;
    if (!crossed) continue;
    const t = (gl - ox) / ((b.x - ox) || 1e-9), yy = oy + (b.y - oy) * t;
    if (yy <= GY0 + 1 || yy >= GY1 - 1) continue;
    if (b.z < GOAL_H - R) { b.net = L ? 'L' : 'R'; ev = 'in'; }
    else if (b.z <= GOAL_H + R) {
      b.x = gl + (L ? 1 : -1); b.vx = -b.vx * 0.55;
      b.vz = b.z < GOAL_H ? -Math.abs(b.vz) * 0.5 - 20 : Math.abs(b.vz) * 0.4 + 40;
      ev = 'bar';
    }
  }
  // the outside of a net (coming at it from behind or the side): it bounces off
  if (!b.net && b.z < GOAL_H - 6) {
    for (const L of [true, false]) {
      const xa = L ? PX0 - NET : PX1, xb = L ? PX0 : PX1 + NET;
      if (b.x > xa && b.x < xb && b.y > GY0 - 1 && b.y < GY1 + 1) {
        const wasIn = ox > xa && ox < xb;
        if (wasIn) { b.y = oy; b.vy = -b.vy * 0.3; } else { b.x = ox; b.vx = -b.vx * 0.3; }
        b.vx *= 0.7; b.vy *= 0.7;
      }
    }
  }
  // what is round the pitch
  if (b.x < OUTER.x0) { b.x = OUTER.x0; b.vx = Math.abs(b.vx) * 0.4; }
  if (b.x > OUTER.x1) { b.x = OUTER.x1; b.vx = -Math.abs(b.vx) * 0.4; }
  if (b.y < OUTER.y0) { b.y = OUTER.y0; b.vy = Math.abs(b.vy) * 0.4; }
  if (b.y > OUTER.y1) { b.y = OUTER.y1; b.vy = -Math.abs(b.vy) * 0.4; }
  return ev;
}
/** A copy of a snapshot moved on to `t` (no events: for drawing). Gives up after 20 s of ball (it has stopped by then). */
export function ballAt(s: Snap, t: number): Ball {
  const b: Ball = { x: s.x, y: s.y, z: s.z, vx: s.vx, vy: s.vy, vz: s.vz, net: s.net };
  const n = Math.min(1200, Math.floor((t - s.t) / STEP_MS));
  for (let i = 0; i < n && !atRest(b); i++) stepBall(b);
  return b;
}
/** Whether the ball, rolling as it is, is heading into the goal at the given end (for a save). */
export function onTarget(b: Ball, left: boolean) {
  const gl = left ? PX0 : PX1;
  if (left ? b.vx >= -1 : b.vx <= 1) return false;
  const t = (gl - b.x) / b.vx;
  if (t < 0 || t > 3) return false;
  const yy = b.y + b.vy * t;
  return yy > GY0 - 2 && yy < GY1 + 2;
}

// ── the match ──
/** A match: first to TO_WIN, or the most after MATCH_MS of play (level then: the next goal wins, up to GOLDEN_MS). */
export const TO_WIN = 5, MATCH_MS = 5 * 60_000, GOLDEN_MS = 3 * 60_000;
/** Lined up for the kick-off this long before the whistle; a goal is cheered this long; the result stays up this long. */
export const READY_MS = 2200, GOAL_MS = 3200, DONE_MS = 10_000;
/** A ball gone out is fetched back after this long; then the side whose ball it is has it alone this long. */
export const DEAD_MS = 1000, RESTART_MS = 3000;
export type Phase = 'ready' | 'play' | 'goal' | 'done';
export type Match = {
  id: number; phase: Phase; score: Record<Team, number>; at: number;
  /** ms of play left (while not playing), or the moment play ends (while playing: `ends`) */
  left: number; ends: number; golden: boolean; kick: Team; scorers: Record<string, number>; winner?: Team | null;
};
/** Where each side lines up for a kick-off: across from its own goal (red's, as offsets from the centre spot; blue's
 *  the mirror of it). The side kicking off has its first player on the ball. */
const FORM: [number, number][] = [[-48, 0], [-96, -46], [-96, 46], [-150, 0], [-196, 0]];
export function lineUp(t: Team, i: number, kicking: boolean): [number, number, number] {
  const k = i % FORM.length;
  let [dx, dy] = FORM[k];
  if (k === 0 && kicking) dx = -8;
  if (i >= FORM.length) dy += 20;
  const s = t === 'r' ? 1 : -1;
  return [CX + dx * s, CY + dy * YS, t === 'r' ? 0 : Math.PI];
}

// ── the state, as the server sends it ──
export type Rec = { name: string; g: number; w: number; p: number; bar: number; sv: number };
export type Field = {
  teams: Record<string, Team>;
  /** where each player last said they were: [x, y, facing] */
  where: Record<string, [number, number, number]>;
  ball: Snap & { own: string | null; lt: string | null };
  match: Match | null;
  /** a ball gone out, being fetched (where it will be put, and whose it is) */
  dead: { until: number; x: number; y: number; team: Team | null; why: string } | null;
  /** a restart: only this side may touch the ball until then */
  rs: { team: Team; until: number } | null;
  rec: Record<string, Rec>;
  longest: { uid: string; name: string; m: number; at: number } | null;
  last: string; lastAt: number; now: number;
};
/** A clock's mm:ss. */
export function clock(ms: number) {
  const s = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}
