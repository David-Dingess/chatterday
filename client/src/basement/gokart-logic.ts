// The go-kart track's numbers and rules, shared by the page (client/src/basement/gokart.tsx drives the karts) and the
// server (server/basement/gokart.ts times the laps and keeps the records). No DOM in here.
//
// The track itself is drawn by scripts/basement/gokart.py, which writes what the karts need of it into the layout:
// things.track (the centre line, a point every `step` dots from the start/finish line round the way the karts go, and
// the line itself), things.surf (what every 2 by 2 of ground is: tarmac, kerb, grass, the pit lane, or a wall), the
// pit boxes (things.slots) and the grid (things.grid).
//
// A kart is driven on its driver's own page, one fixed step at a time (step() below: the same on every page), and its
// place sent on eight times a second; the server passes it on to everybody else and times the laps from it
// (Timer below, the same on both sides), refusing what a kart could not have done.
import { LAYOUT } from './gokart.gen.ts';

export const ID = 'gokart';
const T = LAYOUT.things as Record<string, any>;

// ── the ground ──
export const W = LAYOUT.w, H = LAYOUT.h;
const SURF = T.surf as { cell: number; w: number; h: number; rows: string[] };
/** What each 2 by 2 of ground is: '#' a wall (or not track at all), 'T' tarmac, 'K' kerb, 'G' grass, 'P' pit lane. */
const GROUND = new Uint8Array(SURF.w * SURF.h);
SURF.rows.forEach((row, r) => {
  let c = 0;
  for (const m of row.matchAll(/([#TKGP])(\d*)/g)) {
    const n = m[2] ? Number(m[2]) : 1, ch = m[1].charCodeAt(0);
    for (let k = 0; k < n && c < SURF.w; k++) GROUND[r * SURF.w + c++] = ch;
  }
});
const WALLC = '#'.charCodeAt(0);
export function surface(x: number, y: number): string {
  const c = Math.floor(x / SURF.cell), r = Math.floor(y / SURF.cell);
  if (!(c >= 0 && c < SURF.w && r >= 0 && r < SURF.h)) return '#';
  return String.fromCharCode(GROUND[r * SURF.w + c] || WALLC);
}
const isWall = (x: number, y: number) => surface(x, y) === '#';

// ── the track ──
const TR = T.track as { pts: number[][]; step: number; len: number; hw: number; line: number[]; pit: number };
export const PTS = TR.pts;
export const TRACK_LEN = TR.len;
/** The start/finish line: across the start straight (and the pit lane beside it) at LINE_Y, crossed going up. */
export const LINE = TR.line;
export const SLOTS = T.slots as number[][];
export const GRID = T.grid as number[][];
/** How many sectors a lap is cut into: each must be passed in order for a lap to count. */
export const SECTORS = 8;
/** The point of the centre line nearest (x, y), looked for near `hint` first (the last one: karts move a little at a time). */
export function nearest(x: number, y: number, hint = -1): number {
  const n = PTS.length;
  let best = -1, bd = Infinity;
  const look = (i: number) => { const p = PTS[(i + n) % n], d = (p[0] - x) ** 2 + (p[1] - y) ** 2; if (d < bd) { bd = d; best = (i + n) % n; } };
  if (hint >= 0) { for (let i = hint - 12; i <= hint + 12; i++) look(i); if (bd < 60 * 60) return best; }
  for (let i = 0; i < n; i++) look(i);
  return best;
}
export const sectorOf = (i: number) => Math.floor((i * SECTORS) / PTS.length);

// ── the kart ──
/** Its top speed on tarmac (dots a second), and on the grass and in the pit lane. */
export const VMAX = 82, VGRASS = 28, VPIT = TR.pit;
const ACC = 74, BRAKE = 150, REV_ACC = 40, REV_MAX = 22, COAST = 12, DRAG = 0.12;
const STEER_RATE = 5.5, STEER_BACK = 8, LOCK = 0.62, LOCK_FALL = 70, WHEELBASE = 22;
/** The most the tyres hold sideways (dots a second, a second); sliding, they hold less. */
const GRIP = 62, SLIDE_GRIP = 42, OVERSTEER = 0.012;
export const STEP = 1 / 60;
export type Keys = { up: boolean; down: boolean; left: boolean; right: boolean };
export type Kart = { x: number; y: number; h: number; vx: number; vy: number; steer: number; slide: number; ground: string; hit: number };
export const newKart = (x: number, y: number, h: number): Kart => ({ x, y, h, vx: 0, vy: 0, steer: 0, slide: 0, ground: 'P', hit: 0 });
/** Its speed along the way it faces (backwards: less than 0). */
export const speedOf = (k: Kart) => k.vx * Math.cos(k.h) + k.vy * Math.sin(k.h);

/** The points of the kart that hit things: its nose, its tail, and its sides at the front and back wheels. */
const PROBES: [number, number][] = [[15, 0], [-15, 0], [10, 8], [10, -8], [-11, 9.5], [-11, -9.5]];
function blocked(x: number, y: number, h: number): [number, number] | null {
  const c = Math.cos(h), s = Math.sin(h);
  let nx = 0, ny = 0, hit = false;
  for (const [f, r] of PROBES) {
    const px = x + f * c - r * s, py = y + f * s + r * c;
    if (isWall(px, py)) { hit = true; nx -= px - x; ny -= py - y; }
  }
  if (!hit) return null;
  const l = Math.hypot(nx, ny) || 1;
  return [nx / l, ny / l];
}

/** One step of STEP seconds: the throttle, the brake (and reverse), the steering, the tyres' grip, the ground, the walls. */
export function step(k: Kart, keys: Keys) {
  const dt = STEP;
  const g = surface(k.x, k.y);
  k.ground = g;
  const grass = g === 'G', pit = g === 'P', kerb = g === 'K';
  const top = grass ? VGRASS : pit ? VPIT : VMAX;
  const gripK = grass ? 0.55 : kerb ? 0.88 : 1;
  let c = Math.cos(k.h), s = Math.sin(k.h);
  let vf = k.vx * c + k.vy * s, vl = -k.vx * s + k.vy * c;
  // the steering: toward the key held, back to the middle when let go
  const want = (keys.right ? 1 : 0) - (keys.left ? 1 : 0);
  if (want) k.steer += Math.max(-STEER_RATE * dt, Math.min(STEER_RATE * dt, want - k.steer));
  else k.steer -= Math.sign(k.steer) * Math.min(Math.abs(k.steer), STEER_BACK * dt);
  // the throttle and the brake
  if (keys.up && !keys.down) {
    if (vf < -1) vf += BRAKE * dt;
    else if (vf < top) vf += ACC * gripK * Math.max(0, 1 - Math.pow(Math.max(0, vf) / top, 1.6)) * dt;
  } else if (keys.down && !keys.up) {
    if (vf > 1) vf -= BRAKE * gripK * dt;
    else vf = Math.max(-REV_MAX, vf - REV_ACC * dt);
  } else vf -= Math.sign(vf) * Math.min(Math.abs(vf), COAST * dt);
  vf -= vf * DRAG * dt;
  if (vf > top) vf -= (vf - top) * (grass ? 2.6 : 1.4) * dt;          // (on to the grass at speed: it drags you down)
  // the turn: the front wheels' lock comes down with speed (a bicycle's turn), and the tail steps out past the grip
  const lock = k.steer * LOCK / (1 + Math.abs(vf) / LOCK_FALL);
  let yaw = (vf * Math.tan(lock)) / WHEELBASE;
  yaw += -vl * OVERSTEER * (k.slide > 0 ? 1 : 0);
  const vx = c * vf - s * vl, vy = s * vf + c * vl;              // (where it is going, before it turns)
  k.h += yaw * dt;
  // what the tyres do with the sideways slip the turn left
  c = Math.cos(k.h); s = Math.sin(k.h);
  vf = vx * c + vy * s; vl = -vx * s + vy * c;
  const hold = GRIP * gripK * dt;
  if (Math.abs(vl) <= hold) { vl = 0; k.slide = Math.max(0, k.slide - dt * 4); }
  else {
    vl -= Math.sign(vl) * SLIDE_GRIP * gripK * dt;
    k.slide = Math.min(1, Math.abs(vl) / 25);
    vf -= Math.sign(vf) * Math.min(Math.abs(vf), Math.abs(vl) * 0.9 * dt);    // (a slide scrubs speed off)
  }
  k.vx = c * vf - s * vl; k.vy = s * vf + c * vl;
  // move, and off a wall
  const nx = k.x + k.vx * dt, ny = k.y + k.vy * dt;
  const n = blocked(nx, ny, k.h);
  if (!n) { k.x = nx; k.y = ny; }
  else {
    const into = k.vx * n[0] + k.vy * n[1];
    if (into < 0) {                                                // bounce back off it, losing most of the speed into it
      k.vx -= 1.35 * into * n[0]; k.vy -= 1.35 * into * n[1];
      k.vx *= 0.82; k.vy *= 0.82;
      k.hit = Math.max(k.hit, Math.min(1, -into / 40));
    }
    k.x += n[0] * 0.6; k.y += n[1] * 0.6;                          // (and eased out of it, so it can never stick)
    if (blocked(k.x, k.y, k.h) && !blocked(k.x, k.y, k.h + 0.2)) k.h += 0.2 * dt * 10;
  }
  k.hit = Math.max(0, k.hit - dt * 3);
  if (k.h > Math.PI) k.h -= Math.PI * 2; else if (k.h < -Math.PI) k.h += Math.PI * 2;     // (kept to one turn either way)
}

/** Whether a kart is stuck in a wall (an old place, a bad landing): then it is put back on the track. */
export function stuck(k: Kart) { return isWall(k.x, k.y); }
export function rescue(k: Kart) {
  const i = nearest(k.x, k.y), p = PTS[i], q = PTS[(i + 1) % PTS.length];
  k.x = p[0]; k.y = p[1]; k.h = Math.atan2(q[1] - p[1], q[0] - p[0]); k.vx = k.vy = 0; k.steer = 0;
}

/** Which of the sixteen pictures a kart heading `h` is (0 east, 4 south: round the way the screen goes). */
export const frameOf = (h: number) => ((Math.round(h / (Math.PI * 2 / 16)) % 16) + 16) % 16;

// ── timing ──
/** The quickest a lap is let be (ms): an autopilot's best in some three and a half thousand laps (every mix of how far
 *  it looked ahead, how hard it took the corners, how far in it cut them) was 14.98 s; this is a tenth under that.
 *  (Re-measure it if the track is changed.) */
export const MIN_LAP = Math.max(13_500, Math.floor((TRACK_LEN / VMAX) * 1000 * 1.05));
/** How far a kart can have gone in `ms` (dots), with a margin for rounding and bumps. */
export const reach = (ms: number) => (VMAX * 1.2 * ms) / 1000 + 8;
/** Laps in a race, and how long the race lights take: three reds a second apart, then green after a pause the server
 *  picks (somewhere in GO_PAUSE). A kart more than JUMP dots off its grid box before green has jumped the start. */
export const RACE_LAPS = 3, RED_MS = 1000, GO_PAUSE: [number, number] = [400, 1600], JUMP = 6, JUMP_PEN = 3000;

/** How hard a kart's way can bend (dots a second, a second): its tyres hold at most GRIP sideways, so its path can
 *  curve no harder than that. Measured from its places over half a second either side (the places come eight a second,
 *  and a shorter look sees the corners of the centre line's own points): an autopilot's laps, hundreds of them, never
 *  passed 86; a page sending the centre line at a steady 70 dots a second passes 100 for a second or more in the hairpin
 *  and the S. A lap in which it passed LAT_MAX at more than OVER_MAX places was not driven, whatever its time (a tyre
 *  wall, or another kart's shove, can do it for a moment). */
export const LAT_MAX = 100, OVER_MAX = 8;
const LAT_SPAN = 4;

/** A lap being timed: the sector it is waiting to reach next (SECTORS: all of them, so the next line counts), when
 *  this lap began (the driver's clock, ms), whether it has been spoilt, the last point seen, the last few places (for how
 *  hard its path bent), and how many times this lap it bent harder than a kart can. */
export type Timer = { next: number; start: number | null; bad: string; i: number; x: number; y: number; t: number; back: number[][]; over: number };
export const newTimer = (x: number, y: number, t: number): Timer => ({ next: 1, start: null, bad: '', i: nearest(x, y), x, y, t, back: [], over: 0 });

/** The kart has moved to (x, y) at t (the driver's clock). Says whether that crossed the line (and when, to the
 *  millisecond), and the lap if one was completed: `ms` for a good one, or why it did not count; `doubt` when it went
 *  round but took the corners harder than a kart can (a race still counts the lap: a shove can do it; a record does not). */
export function lapStep(tm: Timer, x: number, y: number, t: number): { crossed?: number; lap?: number; doubt?: string; spoilt?: string } {
  const out: { crossed?: number; lap?: number; doubt?: string; spoilt?: string } = {};
  // how hard its path bent: the change in its velocity across the way it is going, between the half second before the
  // place LAT_SPAN places ago and the half second after it
  if (t > tm.t) {
    const bk = tm.back;
    bk.push([x, y, t]);
    if (bk.length > LAT_SPAN * 2 + 1) bk.shift();
    if (bk.length === LAT_SPAN * 2 + 1) {
      const [x0, y0, t0] = bk[0], [x1, y1, t1] = bk[LAT_SPAN], dt0 = (t1 - t0) / 1000, dt1 = (t - t1) / 1000;
      if (dt0 > 0.3 && dt0 < 1.2 && dt1 > 0.3 && dt1 < 1.2) {
        const px = (x1 - x0) / dt0, py = (y1 - y0) / dt0, vx = (x - x1) / dt1, vy = (y - y1) / dt1;
        const sx = vx + px, sy = vy + py, sl = Math.hypot(sx, sy);
        if (sl > 20 && Math.abs((vx - px) * sy - (vy - py) * sx) / sl / ((dt0 + dt1) / 2) > LAT_MAX) tm.over++;
      }
    }
  }
  const i = nearest(x, y, tm.i);
  const sec = sectorOf(i);
  if (sec === tm.next && tm.next < SECTORS) tm.next++;
  const [lx0, ly, lx1] = LINE;
  if (tm.y >= ly && y < ly && t > tm.t) {                           // over the line, going up
    const u = (tm.y - ly) / (tm.y - y), cx = tm.x + (x - tm.x) * u;
    if (cx >= lx0 && cx <= lx1) {
      const at = tm.t + (t - tm.t) * u;
      out.crossed = at;
      if (tm.start != null) {
        if (tm.next >= SECTORS && !tm.bad) {
          out.lap = Math.round(at - tm.start);
          if (tm.over > OVER_MAX) out.doubt = 'it took the corners faster than tyres hold';
        }
        else out.spoilt = tm.bad || 'missed part of the track';
      }
      tm.start = at; tm.next = 1; tm.bad = ''; tm.over = 0;
    }
  } else if (tm.y < ly && y >= ly && x >= lx0 && x <= lx1 && t > tm.t) {
    tm.next = 0; tm.bad = 'went back over the line';                // (backwards over the line: no lap till it is crossed again)
  }
  tm.i = i; tm.x = x; tm.y = y; tm.t = t;
  return out;
}

// ── what the server keeps and sends ──
export type Best = { ms: number; at: number; name: string };
export type Entrant = { uid: string; k: number; slot: number; laps: number; fin?: number; pen?: number; jump?: boolean; dnf?: boolean; best?: number };
export type Race = { id: number; phase: 'grid' | 'lights' | 'go' | 'done'; at: number; go?: number; reds: number; entrants: Entrant[]; first?: number };
export type Track = {
  karts: (string | null)[];
  best: Record<string, Best>;
  wins: Record<string, number>;
  race: Race | null;
  /** Where each kart driven just now was last said to be: [x, y, heading] (for a page opened, or reopened, mid-drive). */
  where: (number[] | null)[];
  last: string; lastAt: number; now: number;
  /** What the snack shack handed people, in their hands: which (FOODS) and how many bites taken. (Left out by a server
   *  from before there was food.) */
  food?: Record<string, { k: number; b: number; at: number }>;
};
/** The snack shack's food (the rows of food.png), and the bites each takes. */
export const FOODS = ['hot dog', 'fries', 'nachos'];
export const BITES = 3;

/** A lap time as people read it: 23.41, or 1:02.37. */
export function fmt(ms: number | null | undefined): string {
  if (ms == null || !Number.isFinite(ms)) return '--.--';
  const s = ms / 1000, m = Math.floor(s / 60), r = s - m * 60;
  return m ? `${m}:${r.toFixed(2).padStart(5, '0')}` : r.toFixed(2);
}
/** The top ten: each driver's best, quickest first. */
export function topTen(best: Record<string, Best>) {
  return Object.entries(best).sort((a, b) => a[1].ms - b[1].ms || a[1].at - b[1].at).slice(0, 10);
}
