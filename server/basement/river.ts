// The lazy river (scripts/basement/river.py draws it; client/src/basement/river.tsx is the page; the numbers both share
// are in client/src/basement/river-logic.ts).
//
// The server keeps everybody floating: where each tube is on the loop (s along it, u across it), the current carrying it
// round with nobody paddling or steering (each tube drifts slowly across the channel on its own), the inside of each bend
// a little slower, the waterfall slowing whoever floats under it, tubes nudging each other apart. It soaks whoever goes
// under the waterfall or is under the bucket when it tips, counts every lap at the lap line (the achievements), and takes
// each tube out at the steps it was asked to (a climb out every page draws the same). Ten times a second it moves them;
// five times a second it tells everybody where they are.
//
// (2026-11-24, the polish list: the paddling, the duck race, the water slide and the lap boards are gone; the duck
// race's board, the slide's tower and the rules sign are scenery.)
//
// No reset(): who is floating must come back after a restart. A float is saved as it goes and picked up where it was;
// one whose floater has not come back is dropped by the tick after a grace.
import { ahead, atS, bendAt, bucketAt, BUCKET_REACH, FALL_U, flowAt, curveAt, CURRENT, LANE_RATE, REACH, TUBES, within } from '../../client/src/basement/river-logic.ts';
import type { Float, Loop, Out, River } from '../../client/src/basement/river-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';
import { LAYOUT } from '../../client/src/basement/river.gen.ts';

type Things = {
  loop: Loop; entry: number; lapS: number;
  steps: { s: number; side: number; land: number[] }[];
  fall: { s0: number; s1: number }; bucket: { s: number };
};
const T = LAYOUT.things as unknown as Things;
const LOOP = T.loop;
const LEN = LOOP.len;
const GRACE_MS = 60_000;

/** A float as the server keeps it: where it is (s, u), the lane it is drifting toward (uT, picked anew now and then), its
 *  speed along, whether it was under the waterfall last tick, the bucket tip that last soaked it. */
type Fl = Float & { uid: string; s: number; u: number; uT: number; v: number; fall: boolean; seed: number; tip?: number; laneAt: number };

let out: FitOut | null = null;
const floats = new Map<string, Fl>();
let outs: Out[] = [];
let lastTold = 0, lastSent = 0, lastTick = Date.now(), lastSaved = 0, started = Date.now();
/** Who is here (as of the last tick: playing() must never ask out.present()). */
let here = new Set<string>();
const lastAt = new Map<string, Map<string, number>>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

function state(): River {
  const fl: Record<string, Float> = {};
  for (const [uid, f] of floats) fl[uid] = { tube: f.tube, laps: f.laps, exit: f.exit, since: f.since };
  return { now: Date.now(), floats: fl, outs };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
/** Where every tube is, for everybody's page to draw (and to smooth between). */
function snap(now: number) {
  lastSent = now;
  const f: Record<string, number[]> = {};
  for (const [uid, x] of floats) f[uid] = [Math.round(x.s * 10) / 10, Math.round(x.u * 100) / 100, Math.round(x.v * 10) / 10];
  out?.all({ op: 'f', at: now, f });   // (not `t`: every message's t is 'fit')
}
function keepFloats(now: number) {
  lastSaved = now;
  out?.save('floats', [...floats.values()].map((f) => ({ uid: f.uid, tube: f.tube, s: Math.round(f.s * 10) / 10, u: f.u, laps: f.laps })));
}

// ── floating ──

function soak(f: Fl, what: 'fall' | 'bucket') { out?.all({ op: 'soak', uid: f.uid, what }); }

/** A lap done. */
function lap(f: Fl) {
  f.laps += 1;
  achieve.count(f.uid, 'riverLaps');
  out?.to(f.uid, { op: 'lap', n: f.laps });
}

/** Out of the water at steps k: the climb out everybody draws, and gone from the river. */
function land(f: Fl, k: number, now: number) {
  const st = T.steps[k];
  const [x, y] = atS(LOOP, f.s, f.u);
  outs = [...outs.filter((o) => now - o.at < 3000 && o.uid !== f.uid), { uid: f.uid, at: now, from: [Math.round(x), Math.round(y)], land: [st.land[0], st.land[1]] }];
  floats.delete(f.uid);
  out?.all({ op: 'out', uid: f.uid, k });
}

/** The steps a floater asking out gets out at: the next ones far enough ahead to reach their side of the river. */
function nextSteps(f: Fl) {
  let bestK = 0, bestD = Infinity;
  T.steps.forEach((st, k) => {
    let d = ahead(LOOP, f.s, st.s);
    if (d < 14) d += LEN;
    if (d < bestD) { bestD = d; bestK = k; }
  });
  return bestK;
}

function moveFloats(now: number, dt: number) {
  for (const f of floats.values()) {
    const s0 = f.s;
    const sw = ((f.s % LEN) + LEN) % LEN;
    const fallZone = within(LOOP, sw, T.fall.s0, T.fall.s1);
    const inFall = fallZone && f.u > FALL_U;
    const k = curveAt(LOOP, sw);
    const c = CURRENT * (1 + 0.1 * Math.sin((2 * Math.PI * sw * 3) / LEN + 0.7));
    const v = Math.max(4, c * flowAt(bendAt(LOOP, sw), f.u, inFall));
    const ds = (v * dt) / Math.max(0.55, 1 + k * f.u * REACH);
    f.s += ds;
    f.v = ds / Math.max(0.001, dt);
    // drifting across: toward a lane picked anew every 8 to 20 s, wavering a little on the way
    if (now >= f.laneAt) { f.uT = Math.random() * 1.6 - 0.8; f.laneAt = now + 8000 + Math.random() * 12_000; }
    let target = clamp(f.uT + 0.1 * Math.sin(now / 2300 + f.seed), -1, 1);
    if (f.exit != null) target = T.steps[f.exit].side;
    f.u += clamp(target - f.u, -LANE_RATE * dt * (f.exit != null ? 3 : 1), LANE_RATE * dt * (f.exit != null ? 3 : 1));
    if (inFall && !f.fall) soak(f, 'fall');
    f.fall = inFall;
    // the lap line
    if (Math.floor((f.s - T.lapS) / LEN) > Math.floor((s0 - T.lapS) / LEN)) lap(f);
    // getting out: at the steps asked for
    if (f.exit != null) {
      const st = T.steps[f.exit];
      if (Math.floor((f.s - st.s) / LEN) > Math.floor((s0 - st.s) / LEN)) land(f, f.exit, now);
    }
  }
  // tubes nudge each other apart: the one behind is held back a moment, and they push off sideways
  const list = [...floats.values()];
  for (let i = 0; i < list.length; i++) {
    for (let j = i + 1; j < list.length; j++) {
      const a = list[i], b = list[j];
      const [ax, ay] = atS(LOOP, a.s, a.u), [bx, by] = atS(LOOP, b.s, b.u);
      if (Math.hypot(ax - bx, (ay - by) * 1.6) >= 16) continue;
      const back = ahead(LOOP, b.s, a.s) < LEN / 2 ? b : a;
      back.s -= 0.4;
      const lo = a.u <= b.u ? a : b, hi = lo === a ? b : a;
      lo.u = clamp(lo.u - 0.06, -1, 1); hi.u = clamp(hi.u + 0.06, -1, 1);
      lo.uT = clamp(lo.uT - 0.05, -1, 1); hi.uT = clamp(hi.uT + 0.05, -1, 1);
    }
  }
  // the bucket: whoever is under it while it pours is drenched (once a tip)
  const bk = bucketAt(now);
  if (bk.pour) {
    for (const f of floats.values()) {
      const d = Math.abs(((f.s - T.bucket.s) % LEN + LEN * 1.5) % LEN - LEN / 2);
      if (d <= BUCKET_REACH && f.tip !== bk.n) { f.tip = bk.n; soak(f, 'bucket'); }
    }
  }
}

function startFloat(uid: string, now: number) {
  const used = new Set([...floats.values()].map((f) => f.tube));
  let tube = 0;
  while (used.has(tube)) tube++;
  floats.set(uid, { uid, tube, s: T.entry, u: 0.7, uT: 0.2, v: CURRENT, fall: false, seed: Math.random() * 6.28, laneAt: now + 6000, laps: 0, exit: null, since: now });
  outs = outs.filter((o) => o.uid !== uid);
  out?.to(uid, { op: 'in', tube });
}

// ── the tick ──

function tick() {
  if (!out) return;
  const now = Date.now();
  const dt = Math.min(0.25, (now - lastTick) / 1000);
  lastTick = now;
  here = new Set(out.present());
  let changed = false;
  for (const f of [...floats.values()]) {
    if (!here.has(f.uid) && now - started > GRACE_MS) { floats.delete(f.uid); changed = true; }
  }
  const before = floats.size;
  moveFloats(now, dt);
  if (floats.size !== before) changed = true;
  const n = outs.length;
  outs = outs.filter((o) => now - o.at < 3000);
  if (outs.length !== n) changed = true;
  if (floats.size && now - lastSent >= 190) snap(now);
  if (floats.size && now - lastSaved > 3000) keepFloats(now);
  if (changed) { keepFloats(now); tell(); }
  else if (now - lastTold > 20_000) tell();
}

// ── messages ──

function message(uid: string, m: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  const f = floats.get(uid);
  switch (m.op) {
    case 'float': {                                              // a tube from the rack, and into the water at the beach
      if (f || !often(uid, 'float', 1500, now)) return;
      if (floats.size >= TUBES) return out.to(uid, { op: 'note', text: 'Every tube is in the water. Wait for somebody to climb out.' });
      startFloat(uid, now);
      return tell();
    }
    case 'out': {                                                // to the next steps, and out
      if (!f || f.exit != null) return;
      f.exit = nextSteps(f);
      return tell();
    }
  }
}

const game: FitGame = {
  start(o) {
    out = o;
    started = Date.now();
    // whoever was floating when the server went down floats on from where they were
    const saved = o.load<unknown[]>('floats', []);
    if (Array.isArray(saved)) {
      const now = Date.now();
      for (const r of saved as { uid?: unknown; tube?: unknown; s?: unknown; u?: unknown; laps?: unknown }[]) {
        if (!r || typeof r.uid !== 'string' || floats.has(r.uid) || floats.size >= TUBES) continue;
        const s = num(r.s), u = num(r.u), tube = num(r.tube);
        if (!Number.isFinite(s) || !Number.isInteger(tube) || tube < 0 || tube >= TUBES || [...floats.values()].some((x) => x.tube === tube)) continue;
        const uu = clamp(Number.isFinite(u) ? u : 0, -1, 1);
        floats.set(r.uid, { uid: r.uid, tube, s, u: uu, uT: uu, v: CURRENT, fall: false, seed: Math.random() * 6.28, laneAt: now + 6000,
          laps: Math.max(0, Math.floor(num(r.laps) || 0)), exit: null, since: now });
      }
    }
    lastTick = Date.now();
    setInterval(tick, 100).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (floats.has(uid) && here.has(uid) ? { game: 'Lazy river', waiting: false, says: 'floating the lazy river' } : null),
  going: () => (floats.size ? 'Lazy river' : null),
};
export default game;
