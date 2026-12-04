// The recording studio (scripts/basement/studio.py draws it; client/src/basement/studio.tsx is the page; the numbers and
// rules both share are in client/src/basement/studio-logic.ts).
//
// The server keeps:
//   - The beat machine: one shared beat (every step, the tempo, swing, key and scale, the volumes and mutes, the four
//     patterns and their chain), saved, so a restart or a week away leaves it as it was. Every change is checked here
//     and sent to everybody as a small patch with a running number (rev); a page that misses one asks for the whole.
//   - The transport: whether it plays, from when (the server's clock), and whether it plays the machine or a tape off
//     the shelf. Stopped when nobody has been in the studio for a little while.
//   - The tape shelf: the last dozen beats bounced, each with its name, who made it and when; and the gold records:
//     who has bounced the most.
//   - One step of undo for loading a tape over the beat.
//   - The live hits: somebody at the drums or the keys playing along, and the mic, passed on to everybody here.
//
// No reset(): the beat, the tapes and the gold records must come back after a restart.
import {
  BPM_MAX, BPM_MIN, CHAIN_MAX, cleanBeat, copyBeat, EDIT_MS, LEAD_MS, MAX_NOTE, MAX_STEPS, maxVal, NAME_MAX, newBeat, NPAT,
  NT, randomTrack, reanchor as reanchorPlay, SCALES, setAt, stepMs, SWING_MAX, SWING_MIN, TAPES_MAX, valAt, EMPTY,
} from '../../client/src/basement/studio-logic.ts';
import type { Beat, Gold, Studio, Tape, Transport } from '../../client/src/basement/studio-logic.ts';
import type { FitGame, FitOut } from '../floor.ts';
import { achieve } from '../achievements.ts';

const LINES = ['Check, one, two.', 'Is this thing on?', 'Testing, testing.', 'One more time, from the top.', 'Can I get a little more me in the cans?',
  'Sibilance, sibilance.', 'Ready when you are.', 'Was that a take?'];

let out: FitOut | null = null;
let beat: Beat = newBeat();
let play: Transport = { on: false, at: 0, tape: null, by: '' };
let tapes: Tape[] = [];
let gold: Record<string, Gold> = {};
let undo: Beat | null = null;
let rev = 1;
let nextTape = 1;
let emptySince = 0;
let saveTimer: ReturnType<typeof setTimeout> | null = null;
/** Who is here (as of the last tick: playing() must never ask out.present()). */
let here = new Set<string>();
/** When each person last changed the beat. */
const edited = new Map<string, number>();
const lastAt = new Map<string, Map<string, number>>();

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : NaN);
const int = (v: unknown, lo: number, hi: number) => { const n = num(v); return Number.isInteger(n) && n >= lo && n <= hi ? n : null; };
const nameOf = (uid: string) => out?.nameOf(uid) || 'Somebody';
/** Held to one of `op` every `ms` each. */
function often(uid: string, op: string, ms: number, now: number) {
  let m = lastAt.get(uid);
  if (!m) lastAt.set(uid, (m = new Map()));
  if (now - (m.get(op) ?? 0) < ms) return false;
  m.set(op, now);
  return true;
}

const goldList = () => Object.values(gold).sort((a, b) => b.n - a.n || a.name.localeCompare(b.name)).slice(0, 10);
function state(): Studio { return { now: Date.now(), rev, beat, play, tapes, gold: goldList(), undo: !!undo }; }
function tell() { rev++; out?.all({ state: state() }); }
/** A small change, to everybody, numbered. */
function patch(msg: Record<string, unknown>) { rev++; out?.all({ ...msg, rev, now: Date.now() }); }
function keepBeat() {
  if (saveTimer) return;
  saveTimer = setTimeout(() => { saveTimer = null; out?.save('beat', beat); }, 1500);
  saveTimer.unref?.();
}
const keepTapes = () => { out?.save('tapes', tapes); out?.save('gold', gold); out?.save('nextTape', nextTape); };

/** Somebody changed the beat: their status says so, and three at it together is a session. */
function touched(uid: string, now: number) {
  edited.set(uid, now);
  const with_ = [...edited].filter(([u, t]) => now - t < 60_000 && here.has(u)).map(([u]) => u);
  if (with_.length >= 3) for (const u of with_) achieve.award(u, 'beatJam');
}

/** Re-anchors the transport so the step sounding now carries on (after a tempo or length change). */
function reanchor(now: number, oldMs: number, oldLen: number) {
  play = reanchorPlay(play, now, oldMs, oldLen, stepMs(beat.bpm), beat.len);
}

function tick() {
  if (!out) return;
  const now = Date.now();
  here = new Set(out.present());
  if (here.size) emptySince = 0;
  else if (!emptySince) emptySince = now;
  // nobody in the studio for half a minute: the tape stops
  if (play.on && emptySince && now - emptySince > 30_000) { play = { on: false, at: 0, tape: null, by: '' }; patch({ op: 'play', play }); }
  for (const [u, t] of edited) if (now - t > EDIT_MS) edited.delete(u);
}

function bounce(uid: string, raw: unknown, now: number) {
  let name = typeof raw === 'string' ? raw.replace(/[\u0000-\u001f\u007f]/g, '').replace(/\s+/g, ' ').trim().slice(0, NAME_MAX) : '';
  if (!name) name = `${nameOf(uid)}'s beat`;
  const hasNotes = beat.pats.some((p) => p.some((s) => s !== EMPTY));
  if (!hasNotes) return out?.to(uid, { op: 'note', text: 'There is nothing in the machine to bounce yet.' });
  const tape: Tape = { id: nextTape++, name, by: uid, who: nameOf(uid), at: now, beat: copyBeat(beat) };
  tapes = [tape, ...tapes].slice(0, TAPES_MAX);
  const g = gold[uid] ?? { uid, name: nameOf(uid), n: 0 };
  g.name = nameOf(uid);
  g.n++;
  gold[uid] = g;
  keepTapes();
  achieve.count(uid, 'beatBounces');
  out?.all({ op: 'bounced', by: uid, text: `${nameOf(uid)} bounced "${name}" to tape.` });
  tell();
}

function message(uid: string, d: Record<string, unknown>) {
  if (!out) return;
  const now = Date.now();
  if (d.op === 'sync') {                                         // a page that has missed a patch, or wants the clock
    if (!often(uid, 'sync', 250, now)) return;
    return out.to(uid, { op: 'sync', state: state() });
  }
  if (!out.present().includes(uid)) return;                     // (only somebody here, online)
  here.add(uid);
  const pat = int(d.pat, 0, NPAT - 1), tr = int(d.tr, 0, NT - 1);
  switch (d.op) {
    case 'steps': {                                             // a batch of steps on one track of one pattern
      const cells = Array.isArray(d.cells) ? d.cells : null;
      if (pat === null || tr === null || !cells || !cells.length || cells.length > MAX_STEPS || !often(uid, 'steps', 40, now)) return;
      let s = beat.pats[pat][tr], turnedOn = 0;
      const done: [number, number][] = [];
      for (const c of cells) {
        if (!Array.isArray(c)) return;
        const i = int(c[0], 0, MAX_STEPS - 1), v = int(c[1], 0, maxVal(tr));
        if (i === null || v === null) return;
        if (v && !valAt(s, i)) turnedOn++;
        s = setAt(s, i, v);
        done.push([i, v]);
      }
      beat.pats[pat][tr] = s;
      touched(uid, now);
      if (turnedOn) achieve.count(uid, 'beatSteps', turnedOn);
      keepBeat();
      return patch({ op: 'steps', pat, tr, cells: done, by: uid });
    }
    case 'set': {                                               // tempo, swing, length, key, scale
      if (!often(uid, 'set', 80, now)) return;
      const what = String(d.what);
      const oldMs = stepMs(beat.bpm), oldLen = beat.len;
      if (what === 'bpm') { const v = int(d.v, BPM_MIN, BPM_MAX); if (v === null) return; beat.bpm = v; }
      else if (what === 'swing') { const v = int(d.v, SWING_MIN, SWING_MAX); if (v === null) return; beat.swing = v; }
      else if (what === 'len') { const v = num(d.v); if (v !== 16 && v !== 32) return; beat.len = v; }
      else if (what === 'key') { const v = int(d.v, 0, 11); if (v === null) return; beat.key = v; }
      else if (what === 'scale') { const v = int(d.v, 0, SCALES.length - 1); if (v === null) return; beat.scale = v; }
      else return;
      // (a tape playing keeps its own tempo: only the machine's transport moves)
      if ((what === 'bpm' || what === 'len') && play.tape === null) {
        reanchor(now, oldMs, oldLen);
        // the page that made the change re-anchored at the moment of it, up to the throttle and the trip earlier than
        // this; its anchor is taken if it is within a step of this one (so its own grid is not moved again by the
        // echo, and everybody's grid matches it). Anything further off is a stale or made-up anchor: ours stands.
        const pa = num(d.pa);
        if (play.on && Number.isFinite(pa) && Math.abs(pa - play.at) <= stepMs(beat.bpm)) play = { ...play, at: pa };
      }
      touched(uid, now);
      keepBeat();
      return patch({ op: 'set', what, v: beat[what as 'bpm'], play, by: uid });
    }
    case 'vol': {
      const v = int(d.v, 0, 100);
      if (tr === null || v === null || !often(uid, 'vol', 60, now)) return;
      beat.vol[tr] = v;
      keepBeat();
      return patch({ op: 'vol', tr, v, by: uid });
    }
    case 'mute': {
      if (tr === null || typeof d.v !== 'boolean' || !often(uid, 'mute', 80, now)) return;
      beat.mute[tr] = d.v;
      keepBeat();
      return patch({ op: 'mute', tr, v: d.v, by: uid });
    }
    case 'chain': {
      const c = Array.isArray(d.chain) ? d.chain.map((v) => int(v, 0, NPAT - 1)) : null;
      if (!c || !c.length || c.length > CHAIN_MAX || c.some((v) => v === null) || !often(uid, 'chain', 80, now)) return;
      beat.chain = c as number[];
      touched(uid, now);
      keepBeat();
      return patch({ op: 'chain', chain: beat.chain, by: uid });
    }
    case 'track': {                                             // clear one track, or make one up
      if (pat === null || tr === null || !often(uid, 'track', 150, now)) return;
      const why = d.why === 'rand' ? 'rand' : 'clear';
      beat.pats[pat][tr] = why === 'rand' ? randomTrack(tr, beat.len) : EMPTY;
      if (why === 'rand') achieve.count(uid, 'beatRands');
      touched(uid, now);
      keepBeat();
      return patch({ op: 'track', pat, tr, s: beat.pats[pat][tr], why, by: uid });
    }
    case 'pattern': {                                           // clear a pattern, or copy one over another
      if (pat === null || !often(uid, 'pattern', 300, now)) return;
      if (d.why === 'copy') {
        const to = int(d.to, 0, NPAT - 1);
        if (to === null || to === pat) return;
        beat.pats[to] = [...beat.pats[pat]];
        touched(uid, now);
        keepBeat();
        return patch({ op: 'pattern', pat: to, tracks: beat.pats[to], why: 'copy', from: pat, by: uid });
      }
      beat.pats[pat] = Array(NT).fill(EMPTY);
      touched(uid, now);
      keepBeat();
      return patch({ op: 'pattern', pat, tracks: beat.pats[pat], why: 'clear', by: uid });
    }
    case 'play': {                                              // the machine, from the top (or on from a tape, in time)
      if (!often(uid, 'play', 400, now)) return;
      if (play.on && play.tape === null) return;
      play = play.on ? { on: true, at: play.at, tape: null, by: uid } : { on: true, at: now + LEAD_MS, tape: null, by: uid };
      return patch({ op: 'play', play, by: uid });
    }
    case 'stop': {
      if (!play.on || !often(uid, 'stop', 300, now)) return;
      play = { on: false, at: 0, tape: null, by: uid };
      return patch({ op: 'play', play, by: uid });
    }
    case 'tape': {                                              // play a tape off the shelf on the big speakers
      const id = int(d.tape, 1, 1e9);
      const t = tapes.find((x) => x.id === id);
      if (!t || !often(uid, 'tape', 600, now)) return;
      play = { on: true, at: now + LEAD_MS, tape: t.id, by: uid };
      return patch({ op: 'play', play, by: uid });
    }
    case 'load': {                                              // a tape back into the machine (what was there can be had back once)
      const id = int(d.tape, 1, 1e9);
      const t = tapes.find((x) => x.id === id);
      if (!t || !often(uid, 'load', 1500, now)) return;
      undo = copyBeat(beat);
      const oldMs = stepMs(beat.bpm), oldLen = beat.len;
      beat = copyBeat(t.beat);
      if (play.tape !== null) play = { ...play, tape: null };
      reanchor(now, oldMs, oldLen);
      touched(uid, now);
      keepBeat();
      out.all({ op: 'loaded', by: uid, text: `${nameOf(uid)} loaded "${t.name}" into the machine.` });
      return tell();
    }
    case 'undo': {
      if (!undo || !often(uid, 'undo', 1500, now)) return;
      const oldMs = stepMs(beat.bpm), oldLen = beat.len;
      beat = undo;
      undo = null;
      reanchor(now, oldMs, oldLen);
      touched(uid, now);
      keepBeat();
      out.all({ op: 'loaded', by: uid, text: `${nameOf(uid)} put the beat back as it was.` });
      return tell();
    }
    case 'bounce': {
      if (!often(uid, 'bounce', 5000, now)) return;
      return bounce(uid, d.name, now);
    }
    case 'hit': {                                               // playing along: a drum pad, or a note on the keys
      if (!often(uid, 'hit', 45, now)) return;
      const inst = d.inst === 'keys' ? 'keys' : d.inst === 'drums' ? 'drums' : '';
      const k = inst === 'keys' ? int(d.k, 1, MAX_NOTE) : int(d.k, 0, 5);
      if (!inst || k === null) return;
      out.all({ op: 'hit', by: uid, inst, k, now });
      if (play.on && inst === 'drums') achieve.count(uid, 'liveHits');
      return;
    }
    case 'mic': {
      if (!often(uid, 'mic', 2500, now)) return;
      out.all({ op: 'mic', by: uid, text: LINES[Math.floor(Math.random() * LINES.length)] });
      return;
    }
  }
}

function load(o: FitOut) {
  const b = cleanBeat(o.load<unknown>('beat', null));
  if (b) beat = b;
  const t = o.load<unknown>('tapes', []);
  tapes = [];
  if (Array.isArray(t)) {
    for (const x of t as Tape[]) {
      const tb = x && cleanBeat(x.beat);
      if (tb && Number.isInteger(x.id) && typeof x.name === 'string' && typeof x.by === 'string') {
        tapes.push({ id: x.id, name: x.name.slice(0, NAME_MAX), by: x.by, who: String(x.who ?? ''), at: Number(x.at) || 0, beat: tb });
      }
    }
    tapes = tapes.slice(0, TAPES_MAX);
  }
  const g = o.load<Record<string, Gold>>('gold', {});
  gold = {};
  if (g && typeof g === 'object') {
    for (const [uid, v] of Object.entries(g)) if (v && typeof v.name === 'string' && Number(v.n) > 0) gold[uid] = { uid, name: v.name, n: Math.floor(Number(v.n)) };
  }
  nextTape = Math.max(Number(o.load<number>('nextTape', 1)) || 1, ...tapes.map((x) => x.id + 1));
}

const game: FitGame = {
  start(o) {
    out = o;
    load(o);
    setInterval(tick, 1000).unref?.();
  },
  hello: () => state(),
  message,
  // (never out.present() here: the server asks this while it works out who is present)
  playing: (uid) => {
    if (!here.has(uid)) return null;
    const t = edited.get(uid);
    if (t && Date.now() - t < EDIT_MS) return { game: 'The beat machine', waiting: false, says: 'making a beat' };
    return null;
  },
  going: () => (play.on ? 'The beat machine' : null),
};
export default game;
