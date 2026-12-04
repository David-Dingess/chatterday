// Bowling's physics and scoring, shared by the page (to draw and to add up) and the server (to roll every ball, once).
// Deterministic and free of the DOM: the server runs it in Node, and the same throw always rolls the same way.
//
// The lane, seen from above, in inches: x across (0 down the middle, right positive as the bowler sees it), y down the
// lane from the foul line. It is 41.5 wide (39 boards, board 1 on the right, board 20 the middle) with a gutter each
// side; the head pin stands 60 feet (720) down, the other nine behind it in the usual triangle, 12 apart. The arrows are
// about 15 feet down (ARROWS_Y), and a line is chosen as where the bowler stands and the board they roll over there.
//
// The ball is a real one, near enough: it leaves the hand sliding, spinning partly forward and partly sideways (the hook
// is how much sideways), and the lane's grip on it (friction against the slip between the ball's surface and the boards)
// turns that spin into a curve. On the oil (the first 40 feet, heavier down the middle than out by the gutters) it barely
// grips and skids nearly straight; on the dry boards it grips, hooks, and once the surface has caught up with the ball it
// rolls straight on at the angle it has come to. So the curve is the real skid, hook and roll: a ball played out wide
// meets drier boards and hooks sooner, a faster one gets further before it bites, a slower one hooks early and flattens out.
//
// The pins are ten little bodies, each a capsule that is a point standing up and grows to its full 15 inches as it tips
// over. Knocked hard enough a pin tips the way it was sent and falls, its head swinging into whatever stands there (and
// slowed by it: a toppling pin has only its own weight to give); a light knock rocks it and it settles back (a pin can
// wobble and stay). Fallen pins slide and spin across the deck, off the side walls (the kickbacks) and back, and take out
// what they hit: the messenger across the deck, the 4 swept into the 7. Knocks glance a little off true (pins are round
// and tumbling), the same way every time for the same knock. The ball is turned aside a little by each pin it hits, and
// its roll drives it on.
// What strikes, as at a real alley: the pocket (between the 1 and the 3 for a ball hooking left), best at an angle of a
// few degrees. Flat into the pocket it carries less; dead on the nose it leaves the big four or the 4-6; light, the 10.
// The numbers were tuned with a simulation of whole throws through the server's unsteady hand (see the server's comment):
// a pocket hit at 4-6 degrees strikes about nine times in ten, an inch or two either side about half the time.

export const LANE_HALF = 20.75, GUTTER = 9.25, PIN_Y = 720, DECK_END = 762;
export const BALL_R = 4.3, PIN_R = 2.4;
/** A board's width, and where board b (1 on the right to 39 on the left) runs. */
export const BOARD = (2 * LANE_HALF) / 39;
export const boardX = (b: number) => LANE_HALF - (b - 0.5) * BOARD;
export const boardOf = (x: number) => (LANE_HALF - x) / BOARD + 0.5;
/** The arrows, about 15 feet down: a line is the board stood on and the board rolled over here. */
export const ARROWS_Y = 180;
/** How far apart the bowler may stand and aim (the ball's middle stays on the lane). */
export const STAND_MAX = LANE_HALF - BALL_R;

/** The delivery, as the page runs it (the server only checks what comes of it). The backswing climbs at an even pace
 *  (BACK_MS from the lowest to the highest, which is the most power) until the bowler lets it go down; then it is a
 *  pendulum, quicker through the bottom the higher it went, and the release is where it is let go: right at the bottom
 *  (0) is on time, behind it early (negative), past it late; SPAN round the swing is a whole unit off. */
export const SWING = { BACK_MS: 800, K: 12, SPAN: (40 * Math.PI) / 180 };
/** How high the ball goes back for a power (radians from the bottom). */
export const swingTop = (power: number) => ((25 + 85 * Math.max(0, Math.min(1, power))) * Math.PI) / 180;
/** Where the ball is (radians, behind the bottom positive) `ms` into the downswing from `top`: a pendulum, stepped. */
export function downswing(top: number, ms: number) {
  let a = top, w = 0;
  for (let t = 0; t < ms; t++) { w -= SWING.K * Math.sin(a) * 0.001; a += w * 0.001; }
  return a;
}
/** How fast the ball comes through the bottom from `top` (radians a millisecond). */
export const bottomSpeed = (top: number) => Math.sqrt(2 * SWING.K * (1 - Math.cos(top))) / 1000;

/** The ten pins, 1 to 10 (index 0 to 9): the head pin, then 2-3, 4-5-6, 7-8-9-10, left to right. */
export const PINS: [number, number][] = [
  [0, 0], [-6, 1], [6, 1], [-12, 2], [0, 2], [12, 2], [-18, 3], [-6, 3], [6, 3], [18, 3],
].map(([x, row]) => [x, PIN_Y + row * 10.39] as [number, number]);

/** A throw: where the ball leaves the hand across the lane, the angle of its line (radians, positive to the right),
 *  power 0..1 (its pace, 13 to 21 mph) and hook -1..1 (how much side spin: positive breaks left, as a right-hander's).
 *  (y0, where down the lane it starts, is for testing the carry: the server never sends it.) */
export type Throw = { x: number; angle: number; power: number; hook: number; y0?: number };
/** A roll's frames, each: the ball's x, y (x -999 once it is in the pit) and its surface's motion (ux, uy: the way it is
 *  turning, for drawing its spin), then each pin's x, y, the way it leans (th), how far over (tilt 0 standing to 1 flat)
 *  and its state (0 standing, 1 down, 2 not there). */
export type Roll = { frames: number[][]; down: number[]; gutter: boolean; split: boolean };
export const FRAME_BALL = 4, FRAME_PIN = 5;

const STEP = 1 / 960;
const FRAME_EVERY = 32;                    // a frame every 32 steps: 33ms
export const FRAME_MS = (FRAME_EVERY * 1000) * STEP;
const G = 386;                             // gravity, inches per second per second

/** The ball's pace for a power (inches a second). */
export const speedOf = (power: number) => 230 + Math.max(0, Math.min(1, power)) * 140;
/** The lane's grip on the ball here (its friction): slick on the oil, more so in the middle, then dry. */
function grip(x: number, y: number) {
  const out = Math.min(1, Math.abs(x) / LANE_HALF);
  const oil = 0.03 + 0.05 * out ** 2;                    // a house shot: the oil heavy in the middle, light by the gutters
  const dry = 0.16 + 0.04 * out;
  const len = 470 - 50 * out ** 2;                       // (and it runs a little shorter out wide)
  const k = Math.max(0, Math.min(1, (y - len) / 70));
  return oil + (dry - oil) * k * k * (3 - 2 * k);
}

const BALL_M = 3.8;                        // (a pin weighs 1. A real ball is over four pins' weight, but flat on the deck nothing
                                           //  goes up, and a ball that heavy hardly turned aside: straight balls carried like hooks)
export const PIN_HALF = 6.4;               // half a fallen pin's reach, middle of its base to middle of its head
const TIP_AT = 0.04;                       // how far a pin can rock (radians) and still settle back
const KNOCK = 8;                           // how much a knock tips a pin: a push of KNOCK inches a second, a radian a second
const TIP_MAX = 30;                        // the quickest a knock starts one over (radians a second)
const E_BALL = 0.4, E_PIN = 0.8, E_WALL = 0.65;      // how lively a knock is: ball on pin (a pin it hits goes up as much as away), pin on pin, pin off the kickback
const I_SPIN = PIN_HALF * PIN_HALF / 3 + 1.4;        // a pin's weight against turning on the deck
const DRAG_FLY = 0.1, DRAG_SLOW = 0.35;     // the deck's drag on a fallen pin, flying and slowed (times its weight)
const SIDE = 150;                          // the sideways spin of a full hook (inches a second at the ball's surface)

type Pin = { x: number; y: number; vx: number; vy: number; th: number; ph: number; pv: number; w: number; here: boolean; gone: boolean; falling: boolean };

/** Where a pin reaches: its two ends (a standing pin's are the same point) and its half length. */
function ends(p: Pin) {
  const h = PIN_HALF * Math.sin(Math.min(Math.PI / 2, p.ph)), dx = Math.cos(p.th), dy = Math.sin(p.th);
  return { h, dx, dy, ax: p.x - dx * h, ay: p.y - dy * h, bx: p.x + dx * h, by: p.y + dy * h };
}
/** The nearest points of two segments (as fractions along each). */
function nearest(ax: number, ay: number, bx: number, by: number, cx: number, cy: number, dx: number, dy: number) {
  const ux = bx - ax, uy = by - ay, vx = dx - cx, vy = dy - cy, wx = ax - cx, wy = ay - cy;
  const a = ux * ux + uy * uy, b = ux * vx + uy * vy, c = vx * vx + vy * vy, d = ux * wx + uy * wy, e = vx * wx + vy * wy;
  const D = a * c - b * b;
  let s = 0, t = 0;
  if (a < 1e-9 && c < 1e-9) return { s, t };
  if (a < 1e-9) return { s, t: Math.max(0, Math.min(1, e / c)) };
  if (c < 1e-9) return { s: Math.max(0, Math.min(1, -d / a)), t };
  s = D > 1e-9 ? Math.max(0, Math.min(1, (b * e - c * d) / D)) : 0;
  t = (b * s + e) / c;
  if (t < 0) { t = 0; s = Math.max(0, Math.min(1, -d / a)); } else if (t > 1) { t = 1; s = Math.max(0, Math.min(1, (b - d) / a)); }
  return { s, t };
}
/** Pins are round and tumbling, not flat discs: a knock seldom goes straight along the line between them. How far it
 *  glances (radians, either way), from where it happens: the same knock always glances the same way. */
const SCATTER = 0.12;
function glance(x: number, y: number, nx: number, ny: number) {
  const h = Math.sin(x * 12.9898 + y * 78.233) * 43758.5453, a = (h - Math.floor(h) - 0.5) * 2 * SCATTER;
  const c = Math.cos(a), s = Math.sin(a);
  return [nx * c - ny * s, nx * s + ny * c];
}
const I_TILT = 40;                          // a pin's weight against being stopped as it topples (about its base)
/** How far a point `o` along a pin (from its middle) moves for each radian the pin tips: a toppling pin's head is
 *  quick, its base still. */
function lever(p: Pin, o: number) {
  if (!p.falling || p.ph >= Math.PI / 2) return 0;
  const h = PIN_HALF * Math.sin(p.ph);
  return PIN_HALF * Math.cos(p.ph) * (h > 1e-6 ? 1 + o / h : 1);
}
/** How a point on a pin, `o` along it from its middle, is moving (the pin's slide, its spin, and its tipping over). */
function pointVel(p: Pin, o: number) {
  const e = ends(p), hv = lever(p, o) * p.pv;
  return { vx: p.vx + e.dx * hv - e.dy * p.w * o, vy: p.vy + e.dy * hv + e.dx * p.w * o };
}
/** How readily a point on a pin gives to a push along (nx, ny): its weight, its spin about its middle and, toppling,
 *  its fall (a falling pin's head that meets another is slowed by it, as the other is sent on). */
function give(p: Pin, o: number, nx: number, ny: number) {
  const e = ends(p), l = lever(p, o) * (e.dx * nx + e.dy * ny);
  return 1 + ((e.dx * ny - e.dy * nx) * o) ** 2 / I_SPIN + (l * l) / I_TILT;
}
/** A pin pushed: its slide, its spin and its fall take the push, and a standing one knocked hard enough starts over
 *  that way. */
function push(p: Pin, jx: number, jy: number, o: number) {
  const e = ends(p), l = lever(p, o);
  p.vx += jx; p.vy += jy;
  p.w += ((e.dx * jy - e.dy * jx) * o) / I_SPIN;
  if (l) p.pv = Math.max(0, p.pv + ((jx * e.dx + jy * e.dy) * l) / I_TILT);
  if (!p.falling) {
    const j = Math.hypot(jx, jy), lean = Math.atan2(jy, jx);
    // (a knock tips it the way it goes, adding to any rock it already has; however hard, it goes over at a pin's pace)
    const tx = Math.cos(p.th) * p.pv + (Math.cos(lean) * j) / KNOCK, ty = Math.sin(p.th) * p.pv + (Math.sin(lean) * j) / KNOCK;
    p.th = Math.atan2(ty, tx); p.pv = Math.min(TIP_MAX, Math.hypot(tx, ty));
  }
}

/** Roll the ball at the pins still standing (`standing[i]`). */
export function roll(t: Throw, standing: boolean[]): Roll {
  const v0 = speedOf(t.power), hook = Math.max(-1, Math.min(1, t.hook)), ang = Math.max(-0.35, Math.min(0.35, t.angle));
  const dx = Math.sin(ang), dy = Math.cos(ang);
  // the ball leaves the hand sliding at v0, its surface turning a third as fast forward and the hook's worth sideways
  const b = { x: Math.max(-STAND_MAX, Math.min(STAND_MAX, t.x)), y: t.y0 ?? 0, vx: dx * v0, vy: dy * v0, ux: dx * v0 * 0.25 - dy * hook * SIDE, uy: dy * v0 * 0.25 + dx * hook * SIDE, gone: false, gutter: false, touched: false };
  const pins: Pin[] = PINS.map(([x, y], i) => ({ x, y, vx: 0, vy: 0, th: (i * 2.4) % (Math.PI * 2), ph: 0, pv: 0, w: 0, here: standing[i], gone: false, falling: false }));
  const frames: number[][] = [];
  const r1 = (v: number) => Math.round(v * 10) / 10, r2 = (v: number) => Math.round(v * 100) / 100;
  const snap = () => frames.push([b.gone ? -999 : r1(b.x), Math.round(b.y), Math.round(b.ux), Math.round(b.uy),
    ...pins.flatMap((p) => [r1(p.x), r1(p.y), r2(((p.th % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)), r2(Math.min(1, p.ph / (Math.PI / 2))), !p.here ? 2 : p.falling || p.gone ? 1 : 0])]);
  snap();
  const WALL = LANE_HALF + GUTTER;
  let quiet = 0, moving = 0;
  for (let n = 1; n < 960 * 10; n++) {
    // ── the ball: friction against its slip turns the spin into a hook, until it rolls ──
    if (!b.gone) {
      if (!b.gutter) {
        const sx = b.vx - b.ux, sy = b.vy - b.uy, s = Math.hypot(sx, sy);
        if (s > 0.5) {
          const a = grip(b.x, b.y) * G * STEP, k = Math.min(1, s / (3.5 * a));
          b.vx -= (sx / s) * a * k; b.vy -= (sy / s) * a * k;
          b.ux += (sx / s) * a * 2.5 * k; b.uy += (sy / s) * a * 2.5 * k;
        } else { b.ux = b.vx; b.uy = b.vy; }
        const roll = Math.exp(-STEP * 0.02); b.vx *= roll; b.vy *= roll;           // (a rolling ball loses a little)
      } else { b.vy *= Math.exp(-STEP * 0.15); b.ux = 0; b.uy = b.vy; }
      b.x += b.vx * STEP; b.y += b.vy * STEP;
      if (!b.gutter && Math.abs(b.x) > LANE_HALF && b.y < PIN_Y + 34) {              // over the edge: into the gutter
        b.gutter = true; b.vx = 0; b.x = Math.sign(b.x) * (LANE_HALF + GUTTER / 2);
      }
      if (Math.abs(b.x) > WALL - BALL_R) { b.x = Math.sign(b.x) * (WALL - BALL_R); b.vx *= -0.3; }
      if (b.y > DECK_END + 10 || (b.y > PIN_Y - 30 && b.vy < 20)) b.gone = true;
    }
    // (while the pins stand still and the ball is not yet near them, there is nothing to work out for them)
    if (!moving && (b.gone || b.gutter || b.y < PIN_Y - 30)) { if (n % FRAME_EVERY === 0) snap(); if (b.gone && ++quiet > 360) break; continue; }
    // ── the ball into the pins ──
    if (!b.gone && !b.gutter) for (const p of pins) {
      if (!p.here || p.gone) continue;
      const e = ends(p), q = nearest(e.ax, e.ay, e.bx, e.by, b.x, b.y, b.x, b.y);
      const cx = e.ax + (e.bx - e.ax) * q.s, cy = e.ay + (e.by - e.ay) * q.s, ddx = cx - b.x, ddy = cy - b.y, d = Math.hypot(ddx, ddy);
      if (d >= BALL_R + PIN_R || d < 1e-6) continue;
      const nx = ddx / d, ny = ddy / d, o = (q.s * 2 - 1) * e.h, pv = pointVel(p, o);
      const rel = (b.vx - pv.vx) * nx + (b.vy - pv.vy) * ny;
      if (rel > 0) {
        const j = ((1 + E_BALL) * rel) / (1 / BALL_M + give(p, o, nx, ny)), [gx, gy] = glance(cx, cy, nx, ny);
        push(p, gx * j, gy * j, o); b.touched = true; b.vx -= (gx * j) / BALL_M; b.vy -= (gy * j) / BALL_M;
      }
      const over = BALL_R + PIN_R - d;                                        // (and apart: the pin gives way, not the ball)
      p.x += nx * over; p.y += ny * over;
    }
    // ── pins into pins: their capsules, so a falling pin's head and a sliding pin's length both hit ──
    for (let i = 0; i < 10; i++) for (let k = i + 1; k < 10; k++) {
      const A = pins[i], B = pins[k];
      if (!A.here || !B.here || A.gone || B.gone) continue;
      if (Math.abs(A.x - B.x) > 2 * PIN_HALF + 2 * PIN_R || Math.abs(A.y - B.y) > 2 * PIN_HALF + 2 * PIN_R) continue;
      const ea = ends(A), eb = ends(B), q = nearest(ea.ax, ea.ay, ea.bx, ea.by, eb.ax, eb.ay, eb.bx, eb.by);
      const pax = ea.ax + (ea.bx - ea.ax) * q.s, pay = ea.ay + (ea.by - ea.ay) * q.s, pbx = eb.ax + (eb.bx - eb.ax) * q.t, pby = eb.ay + (eb.by - eb.ay) * q.t;
      const ddx = pbx - pax, ddy = pby - pay, d = Math.hypot(ddx, ddy);
      if (d >= 2 * PIN_R || d < 1e-6) continue;
      const nx = ddx / d, ny = ddy / d, oa = (q.s * 2 - 1) * ea.h, ob = (q.t * 2 - 1) * eb.h;
      const va = pointVel(A, oa), vb = pointVel(B, ob), rel = (va.vx - vb.vx) * nx + (va.vy - vb.vy) * ny;
      if (rel > 0) {
        const j = ((1 + E_PIN) * rel) / (give(A, oa, nx, ny) + give(B, ob, nx, ny)), [gx, gy] = glance(pax + pbx, pay + pby, nx, ny);
        push(A, -gx * j, -gy * j, oa); push(B, gx * j, gy * j, ob);
      }
      const over = (2 * PIN_R - d) / 2;
      A.x -= nx * over; A.y -= ny * over; B.x += nx * over; B.y += ny * over;
    }
    // ── each pin: tipping, sliding, the walls, the gutters and the pit ──
    moving = 0;
    for (const p of pins) {
      if (!p.here || p.gone) continue;
      if (!p.falling) {
        // rocked: it leans and comes back, unless it has gone past the edge of its base, when it falls
        p.ph += p.pv * STEP;
        if (p.ph > TIP_AT) p.falling = true;
        else { p.pv -= 160 * STEP; p.pv *= Math.exp(-STEP * 3); if (p.ph <= 0) { p.ph = 0; p.pv = Math.abs(p.pv) > 0.4 ? -p.pv * 0.35 : 0; } }
      }
      if (p.falling && p.ph < Math.PI / 2) {
        p.pv += 38 * Math.sin(p.ph) * STEP;                                // (a pin topples like a stick: slow, then quick)
        const was = ends(p).h;
        p.ph = Math.min(Math.PI / 2, p.ph + p.pv * STEP);
        const now = ends(p);
        p.x += now.dx * (now.h - was); p.y += now.dy * (now.h - was);       // (its base stays where it stood)
        if (p.ph >= Math.PI / 2) p.pv = 0;
      }
      // the deck's drag: an upright pin hardly slides; one sent flying is in the air, barely touching, until it slows
      const sp = Math.hypot(p.vx, p.vy), dec = (p.falling ? DRAG_FLY + DRAG_SLOW * Math.max(0, 1 - sp / 150) : 0.6) * G * STEP;
      if (sp > dec) { p.vx -= (p.vx / sp) * dec; p.vy -= (p.vy / sp) * dec; } else { p.vx = 0; p.vy = 0; }
      p.w *= Math.exp(-STEP * 2.5);
      p.x += p.vx * STEP; p.y += p.vy * STEP; p.th += p.w * STEP;
      // the kickbacks either side of the deck: pins bounce off them and come back across
      const e = ends(p), reach = Math.max(Math.abs(e.ax), Math.abs(e.bx)) + PIN_R;
      if (p.y > PIN_Y - 30 && reach > WALL) {
        const side = Math.abs(e.ax) > Math.abs(e.bx) ? e.ax : e.bx;
        p.x -= Math.sign(side) * (reach - WALL);
        if (Math.sign(p.vx) === Math.sign(side)) p.vx = -p.vx * E_WALL;
        p.w += Math.sign(side) * p.vy * 0.02;
      }
      // a slow pin over a gutter drops into it (and a fast one flies across it to the wall)
      if (Math.abs(p.x) > LANE_HALF + 1 && Math.hypot(p.vx, p.vy) < 90) { p.gone = true; p.falling = true; p.ph = Math.PI / 2; p.vx = p.vy = 0; p.x = Math.sign(p.x) * (LANE_HALF + GUTTER / 2); p.th = Math.PI / 2; }
      if (p.y > DECK_END + 4 || p.y < 0) { p.gone = true; p.falling = true; }
      // (a pin still going over is moving; one leaning on another, held there, is not: a leaner stays as it lies; nor is
      // one a resting neighbour keeps nudging, too slightly to see)
      moving = Math.max(moving, Math.hypot(p.vx, p.vy), Math.abs(p.pv) > 0.5 ? Math.abs(p.pv) * 6 : 0, p.falling && p.ph < Math.PI / 2 && p.pv > 0.05 ? 99 : 0);
    }
    if (n % FRAME_EVERY === 0) snap();
    if (b.gone && moving < 1.5) { if (++quiet > 360) break; } else quiet = 0;
  }
  snap();
  const down = pins.map((p, i) => (p.here && (p.falling || p.gone) ? i : -1)).filter((i) => i >= 0);
  const left = pins.map((p, i) => p.here && !(p.falling || p.gone));
  return { frames, down, gutter: b.gutter && !b.touched, split: standing[0] && isSplit(left) };
}

/** Pins diagonally next to each other, or one straight behind another (a sleeper: the 2-8, the 3-9): what are not split.
 *  Two side by side in a row with the pin ahead of them gone (the 5-6, the 7-8) are, as the rules have it. */
const NEXT: number[][] = [[1, 2, 4], [0, 3, 4, 7], [0, 4, 5, 8], [1, 6, 7], [0, 1, 2, 7, 8], [2, 8, 9], [3], [1, 3, 4], [2, 4, 5], [5]];
/** A split: the head pin gone, and what stands is in two or more groups with a gap between them. */
export function isSplit(left: boolean[]) {
  if (left[0] || left.filter(Boolean).length < 2) return false;
  const seen = new Set<number>(), start = left.findIndex(Boolean), todo = [start];
  seen.add(start);
  while (todo.length) for (const k of NEXT[todo.pop()!]) if (left[k] && !seen.has(k)) { seen.add(k); todo.push(k); }
  return seen.size < left.filter(Boolean).length;
}

/** Each player's pins, ball by ball. Returns the running total after each frame (null where it cannot be added up yet). */
export function scores(rolls: number[]): (number | null)[] {
  const out: (number | null)[] = [];
  let i = 0, total = 0;
  for (let f = 0; f < 10; f++) {
    const a = rolls[i], b = rolls[i + 1], c = rolls[i + 2];
    if (a === undefined) { out.push(null); continue; }
    if (a === 10) {                                    // a strike: ten and the next two balls
      if (b === undefined || c === undefined) { out.push(null); i += 1; continue; }
      total += 10 + b + c; out.push(total); i += 1;
    } else if (b === undefined) { out.push(null); i += 2;
    } else if (a + b === 10) {                         // a spare: ten and the next ball
      if (c === undefined) { out.push(null); i += 2; continue; }
      total += 10 + c; out.push(total); i += 2;
    } else { total += a + b; out.push(total); i += 2; }
  }
  return out;
}

/** The marks for one frame on the scoresheet: X, /, -, or the number. */
export function marks(rolls: number[]): string[][] {
  const out: string[][] = [];
  let i = 0;
  for (let f = 0; f < 10; f++) {
    const m: string[] = [];
    if (f < 9) {
      const a = rolls[i];
      if (a === undefined) { out.push(m); continue; }
      if (a === 10) { m.push('', 'X'); i += 1; }
      else { m.push(a ? String(a) : '-'); const b = rolls[i + 1]; if (b !== undefined) m.push(a + b === 10 ? '/' : b ? String(b) : '-'); i += 2; }
    } else {
      let standing = 10;
      for (let k = 0; k < 3 && rolls[i + k] !== undefined; k++) {
        const v = rolls[i + k];
        m.push(v === 10 && standing === 10 ? 'X' : v === standing ? '/' : v ? String(v) : '-');
        standing = v === standing ? 10 : standing - v;
      }
    }
    out.push(m);
  }
  return out;
}

/** Which ball (its index in a player's rolls) is each mark on the sheet: for circling the first ball of a split. */
export function markBalls(rolls: number[]): number[][] {
  const out: number[][] = [];
  let i = 0;
  for (let f = 0; f < 10; f++) {
    if (f < 9) { if (rolls[i] === 10) { out.push([-1, i]); i += 1; } else { out.push([i, i + 1]); i += 2; } }
    else out.push([i, i + 1, i + 2]);
  }
  return out;
}

/** How many pins stand for a player's next ball, or -1 when their ten frames are done. */
export function standingNext(rolls: number[]): number {
  let i = 0;
  for (let f = 0; f < 9; f++) {
    if (i >= rolls.length) return 10;
    if (rolls[i] === 10) { i++; continue; }
    if (i + 1 >= rolls.length) return 10 - rolls[i];
    i += 2;
  }
  const [a, b] = rolls.slice(i), n = rolls.length - i;
  if (n === 0) return 10;
  if (n === 1) return a === 10 ? 10 : 10 - a;
  if (n === 2) return a === 10 ? (b === 10 ? 10 : 10 - b) : a + b === 10 ? 10 : -1;
  return -1;
}
/** The best a player can still finish on: what they have, then every ball after it knocking all that stands down. */
export function bestLeft(rolls: number[]): number {
  const more = [...rolls];
  for (let s = standingNext(more); s >= 0; s = standingNext(more)) more.push(s);
  return scores(more)[9] ?? 0;
}
