// The Japanese garden (scripts/basement/garden.py draws it; client/src/basement/garden.tsx is the page; the rules both
// share are in client/src/basement/garden-logic.ts).
//
// The sand: one dry garden everybody shares, kept for good. One person has the rake at a time ('take' at its post,
// 'drop' to put it back); while they drag, the page sends the points ('rk', no more than eight times a second) and the
// server clamps each into the sand and round the rocks, keeps the stroke, and passes the points on to everybody as they
// come; 'rkEnd' finishes it, and a stroke that goes right round a rock is a ring (the roundest are kept, with names).
// The strokes are big, so they go in hello() and in their own messages, never in the state told every few seconds.
// 'smooth' wipes it level (the page asks twice first: it is everybody's).
//
// The koi swim their loops from the clock alone (the page's); the wishing plaques are scenery. The bell at the gate:
// 'bell'.
//
// Where people stand: a FitOut does not say (server/floor.ts), so the page sends its person's place with a take or a
// ring of the bell, and the server holds it to the rake's post or the gate (the most it can do without the server's own
// idea of where people are: that needs an out.where in floor.ts).
//
// No reset(): the sand and the records must come back after a restart. A rake nobody is using is put back
// in the tick (after RAKE_IDLE_MS, or as soon as whoever had it has gone).
import { LAYOUT } from '../../client/src/basement/garden.gen.ts';
import {
  clampPt, GAP, MAX_PTS, MAX_STROKES, pct, RAKE_IDLE_MS, ringOf, ROCK_NAMES, STEP,
} from '../../client/src/basement/garden-logic.ts';
import type { Best, Garden, Rock, Row, Sand, Stroke } from '../../client/src/basement/garden-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const T = LAYOUT.things as Record<string, any>;
const SAND = T.sand as Sand;
const ROCKS = T.rocks as Rock[];
const K = T.k as number;
const STAND = T.rake.stand as number[];
const BELL = T.bell.foot as number[];

let out: FitOut | null = null;
let strokes: Stroke[] = [];
let level = false;
let rv = 1;
let nid = 1;
let holder: { uid: string; name: string } | null = null;
let held = 0;                                     // when the rake was last used
/** The stroke being raked: its id from the page, the stroke as kept (clamped into the sand and round the rocks), the
 *  last pointer point, which side of a rock it keeps to, the pointer's own points (unclamped: a ring is scored from these,
 *  never from where the rocks pushed it), and of the points kept, how many and how many a rock moved. */
let cur: { sid: number; s: Stroke; lx: number; ly: number; side: number; raw: number[]; kept: number; moved: number } | null = null;
/** A ring is refused when more than this share of its points were pushed off a rock (a loop dragged through one). */
const MOVED_MAX = 0.12;
let best: Best[] = [];
let rows: Record<string, Row> = {};
let rings: Garden['rings'] = [];
let bell: Garden['bell'] = null;
let lastTold = 0;
let sandDirty = false;
let rowsDirty = false;
/** Who is here (as of the last tick: playing() must never ask out.present()). */
let here = new Set<string>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const nameOf = (uid: string) => out?.nameOf(uid) || rows[uid]?.name || 'Somebody';
function row(uid: string): Row {
  const r = (rows[uid] ??= { name: nameOf(uid), rings: 0 });
  const n = out?.nameOf(uid);
  if (n) r.name = n;
  return r;
}
function state(): Garden {
  return { holder, level, rv, best, rows, rings, bell, now: Date.now() };
}
function tell() { lastTold = Date.now(); out?.all({ state: state() }); }
/** Close enough to (x, y), in the ground's proportions. */
const near = (x: number, y: number, to: number[], r: number) => Math.hypot(x - to[0], (y - to[1]) / 0.6) <= r;

// ── the rake ──
function take(uid: string, d: Record<string, unknown>, now: number) {
  if (holder && holder.uid !== uid) { out?.to(uid, { op: 'note', text: `${holder.name} has the rake.` }); return; }
  if (!near(num(d.x), num(d.y), STAND, 90)) return;
  holder = { uid, name: nameOf(uid) };
  held = now;
  tell();
}
function finish(now: number) {
  if (!cur) return;
  const s = cur.s, raw = cur.raw, moved = cur.kept ? cur.moved / cur.kept : 0;
  cur = null;
  if (s.pts.length < 4) { strokes = strokes.filter((x) => x !== s); rv++; out?.all({ op: 'rkDrop', id: s.id }); return; }
  // scored from the pointer's own points: a scribble inside a rock is clamped into a fine circle, but it is not one
  const ring = moved > MOVED_MAX ? null : ringOf(raw, SAND, ROCKS, K);
  s.ring = ring;
  sandDirty = true;
  out?.all({ op: 'rkEnd', id: s.id, ring });
  if (!ring) return;
  // a ring: noted, counted, and maybe the roundest yet
  const r = row(s.by);
  r.rings++;
  rowsDirty = true;
  achieve.count(s.by, 'rakeRings');
  if (ring.round >= 0.95) achieve.award(s.by, 'rakeRound');
  rings.push({ id: s.id, rock: ring.rock, r: ring.r, by: s.by });
  const round = rings.filter((x) => x.rock === ring.rock).map((x) => x.r).sort((a, b) => a - b);
  let apart = 1;
  for (let i = 1; i < round.length; i++) if (round[i] - round[i - 1] >= 5) apart++;            // (rings one inside another)
  if (apart >= 3) achieve.award(s.by, 'rakeRings3');
  const name = nameOf(s.by);
  const top = best[0];
  const mineWas = best.find((b) => b.uid === s.by);                                // (one place on the board each: their roundest)
  if (!mineWas || ring.round > mineWas.round) {
    best = best.filter((b) => b.uid !== s.by);
    best.push({ uid: s.by, name, round: ring.round, rock: ring.rock, at: now });
    best.sort((a, b) => b.round - a.round || a.at - b.at);
    best = best.slice(0, 8);
    if (best[0].uid === s.by && best[0].at === now && (!top || ring.round > top.round)) achieve.award(s.by, 'rakeBest');
    out?.save('best', best);
  }
  out?.all({ op: 'ring', uid: s.by, name, rock: ring.rock, round: ring.round, text: `${name} raked a ring round ${ROCK_NAMES[ring.rock] ?? 'a rock'}: ${pct(ring.round)} round.` });
  tell();
}
function rake(uid: string, d: Record<string, unknown>, now: number) {
  if (holder?.uid !== uid) return;
  const sid = num(d.sid);
  const raw = Array.isArray(d.pts) ? d.pts.slice(0, 80) : [];
  if (!Number.isInteger(sid) || raw.length < 2) return;
  held = now;
  if (cur && cur.sid !== sid) finish(now);
  const added: number[] = [];
  let start = false;
  for (let i = 0; i + 1 < raw.length; i += 2) {
    const x = num(raw[i]), y = num(raw[i + 1]);
    if (!Number.isFinite(x) || !Number.isFinite(y) || Math.abs(x) > 2000 || Math.abs(y) > 2000) continue;
    if (!cur) {
      const s: Stroke = { id: nid++, by: uid, pts: [] };
      strokes.push(s);
      while (strokes.length > MAX_STROKES) { const old = strokes.shift()!; rings = rings.filter((r) => r.id !== old.id); }
      cur = { sid, s, lx: x, ly: y, side: 1, raw: [], kept: 0, moved: 0 };
      start = true;
    }
    const c = cur, s = c.s;
    const gx = x - c.lx, gy = y - c.ly;                                     // (the way the rake is going)
    if (Math.hypot(gx, gy) < STEP && s.pts.length) continue;
    if (c.raw.length < MAX_PTS * 2) c.raw.push(Math.round(x * 2) / 2, Math.round(y * 2) / 2);
    const at = (qx: number, qy: number) => {
      const p = clampPt(qx, qy, SAND, ROCKS, K, gx, gy, c.side);
      if (p[2]) c.side = p[2];
      const bx = Math.max(0, Math.min(SAND[2] - 1, qx)), by = Math.max(0, Math.min(SAND[3] - 1, qy));
      c.kept++;
      if (Math.hypot(p[0] - bx, p[1] - by) > 1.5) c.moved++;                // (a rock pushed it)
      return p;
    };
    const [px, py] = at(x, y);
    const n = s.pts.length;
    if (n) {
      const lx = s.pts[n - 2], ly = s.pts[n - 1], dd = Math.hypot(px - lx, py - ly);
      if (dd > GAP) {                                                       // (a quick drag: filled in, round the rocks too)
        const steps = Math.min(40, Math.ceil(Math.hypot(gx, gy) / 4));
        for (let j = 1; j < steps; j++) {
          const [qx, qy] = at(c.lx + (gx * j) / steps, c.ly + (gy * j) / steps);
          const m = s.pts.length;
          if (Math.hypot(qx - s.pts[m - 2], qy - s.pts[m - 1]) >= STEP) { s.pts.push(qx, qy); added.push(qx, qy); }
        }
      }
    }
    c.lx = x; c.ly = y;
    const m = s.pts.length;
    if (m && Math.hypot(px - s.pts[m - 2], py - s.pts[m - 1]) < STEP) continue;
    s.pts.push(px, py);
    added.push(px, py);
    if (s.pts.length >= MAX_PTS * 2) {                                      // (a long drag goes on as a new stroke)
      out?.all({ op: 'rk', id: s.id, by: uid, pts: added.splice(0), start });
      start = false;
      const keep = { lx: c.lx, ly: c.ly, side: c.side, raw: [x, y], kept: 1, moved: 0 };
      finish(now);
      const t: Stroke = { id: nid++, by: uid, pts: [px, py] };
      strokes.push(t);
      while (strokes.length > MAX_STROKES) { const old = strokes.shift()!; rings = rings.filter((r) => r.id !== old.id); }
      cur = { sid, s: t, ...keep };
      out?.all({ op: 'rk', id: t.id, by: uid, pts: [px, py], start: true });
    }
  }
  if (added.length && cur) out?.all({ op: 'rk', id: cur.s.id, by: uid, pts: added, start });
  rv++;
  sandDirty = true;
}
function smooth(uid: string) {
  cur = null;
  strokes = [];
  rings = [];
  level = true;
  rv++;
  sandDirty = true;
  out?.all({ op: 'smooth', uid, name: nameOf(uid) });
  tell();
}

// ── the bell ──
function ring(uid: string, d: Record<string, unknown>, now: number) {
  if (!near(num(d.x), num(d.y), BELL, 60)) return;                              // (rung at the gate, not from across the garden)
  if (bell && now - bell.at < 2500) return;
  bell = { at: now, by: uid };
  out?.all({ op: 'bell', uid });
}

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  let changed = false;
  if (holder && (!here.has(holder.uid) || now - held > RAKE_IDLE_MS)) {       // (the rake goes back on its post)
    finish(now);
    holder = null;
    changed = true;
  }
  if (bell && now - bell.at > 5000) bell = null;
  if (sandDirty && !cur) { sandDirty = false; out.save('sand', { strokes, level, nid }); }
  if (rowsDirty) { rowsDirty = false; out.save('rows', rows); }
  if (changed || now - lastTold > 20_000) tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (d.op === 'rkSync') { out.to(uid, { op: 'rkAll', strokes, level, rv }); return; }
  if (!out.present().includes(uid)) return;                                   // (only somebody here, online)
  here.add(uid);
  switch (d.op) {
    case 'take': return take(uid, d, now);
    case 'drop': if (holder?.uid === uid) { finish(now); holder = null; tell(); } return;
    case 'rk': return rake(uid, d, now);
    case 'rkEnd': if (holder?.uid === uid) { held = now; finish(now); } return;
    case 'smooth': if (d.sure === true) smooth(uid); return;
    case 'bell': return ring(uid, d, now);
  }
}

/** A stroke read back from kv, or null if it is not one. */
function strokeOf(v: unknown): Stroke | null {
  if (!v || typeof v !== 'object') return null;
  const s = v as Partial<Stroke>;
  if (!Array.isArray(s.pts) || !Number.isInteger(s.id)) return null;
  const pts = s.pts.slice(0, MAX_PTS * 2 + 2).map(Number);
  if (pts.length < 4 || pts.length % 2 || !pts.every((n) => Number.isFinite(n) && n >= 0 && n < 400)) return null;
  const rg = s.ring && typeof s.ring === 'object' && Number.isInteger(s.ring.rock) ? { rock: s.ring.rock, r: Number(s.ring.r) || 0, round: Number(s.ring.round) || 0 } : null;
  return { id: s.id!, by: typeof s.by === 'string' ? s.by : '', pts, ring: rg };
}

const game: FitGame = {
  start(o) {
    out = o;
    const sd = o.load<unknown>('sand', null);
    if (sd && typeof sd === 'object') {
      const s = sd as { strokes?: unknown[]; level?: unknown; nid?: unknown };
      strokes = Array.isArray(s.strokes) ? s.strokes.map(strokeOf).filter((x): x is Stroke => !!x).slice(-MAX_STROKES) : [];
      level = s.level === true;
      nid = Math.max(Number.isInteger(s.nid) ? (s.nid as number) : 1, 1 + Math.max(0, ...strokes.map((x) => x.id)));
      rings = strokes.filter((x) => x.ring).map((x) => ({ id: x.id, rock: x.ring!.rock, r: x.ring!.r, by: x.by }));
    }
    const b = o.load<unknown>('best', []);
    best = Array.isArray(b) ? b.filter((x): x is Best => !!x && typeof x === 'object' && Number.isFinite((x as Best).round))
      .map((x) => ({ uid: typeof x.uid === 'string' ? x.uid : '', name: typeof x.name === 'string' ? x.name : 'Somebody', round: Math.max(0, Math.min(1, x.round)), rock: Math.max(0, Math.floor(Number(x.rock) || 0)) % ROCKS.length, at: Number(x.at) || 0 }))
      .sort((a, c) => c.round - a.round || a.at - c.at).filter((x, i, all) => all.findIndex((y) => y.uid === x.uid) === i).slice(0, 8) : [];
    const r = o.load<unknown>('rows', {});
    rows = {};
    if (r && typeof r === 'object') {
      for (const [uid, v] of Object.entries(r as Record<string, Partial<Row>>)) {
        if (!v || typeof v !== 'object') continue;
        rows[uid] = { name: typeof v.name === 'string' ? v.name : 'Somebody', rings: Math.max(0, Math.floor(Number(v.rings) || 0)) };
      }
    }
    setInterval(tick, 500).unref?.();
  },
  hello: () => ({ ...state(), strokes }),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => (holder?.uid === uid && here.has(uid) ? { game: 'The sand garden', waiting: false, says: 'raking the sand' } : null),
};
export default game;
