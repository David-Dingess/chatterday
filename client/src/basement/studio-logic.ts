// The recording studio's beat machine: the numbers and rules both the page (client/src/basement/studio.tsx) and the
// server (server/basement/studio.ts) work from. No DOM here.
//
// One shared step sequencer. Eight tracks (six drums, then a bass and a lead whose steps each hold a note of the chosen
// key and scale), sixteen or thirty-two steps, four patterns (A to D) that can be chained, a tempo, a swing, a volume
// and mute per track. A pattern's tracks are kept as strings, one character a step ('0' off; a drum '1' on; a pitched
// step '1'..'f', a degree of the scale over two octaves and a bit), so the whole beat is small enough to send whole.
//
// Time: the server holds when the transport started (`at`, its own clock) and the tempo. Every page works out the
// server's clock and so which step is sounding: step n started at at + n * stepMs (swing pushes the odd sixteenths late).

export const ID = 'studio';
export const NT = 8;
export const MAX_STEPS = 32;
export const NPAT = 4;
export const CHAIN_MAX = 8;
/** A pitched step holds 1..MAX_NOTE: the scale degree (value - 1) up from the key's root. */
export const MAX_NOTE = 15;
export const TAPES_MAX = 12;
export const BPM_MIN = 60, BPM_MAX = 180;
/** Swing as on the old drum machines: the share of each pair of sixteenths the first one takes (50 straight, 66 a triplet feel). */
export const SWING_MIN = 50, SWING_MAX = 75;
/** How far ahead of now a Play starts the transport, so every page can have its first step ready. */
export const LEAD_MS = 250;
/** Somebody who edited the beat this recently is "making a beat". */
export const EDIT_MS = 3 * 60_000;
export const NAME_MAX = 28;

export type TrackDef = { id: string; name: string; color: string; pitched: boolean };
export const TRACKS: TrackDef[] = [
  { id: 'kick', name: 'Kick', color: '#ff7a3a', pitched: false },
  { id: 'snare', name: 'Snare', color: '#ffc23a', pitched: false },
  { id: 'chat', name: 'Closed hat', color: '#d8e86a', pitched: false },
  { id: 'ohat', name: 'Open hat', color: '#7ae8a0', pitched: false },
  { id: 'clap', name: 'Clap', color: '#ff6ab4', pitched: false },
  { id: 'perc', name: 'Conga', color: '#c88aff', pitched: false },
  { id: 'bass', name: 'Bass', color: '#3ac8ff', pitched: true },
  { id: 'lead', name: 'Keys', color: '#6a8aff', pitched: true },
];
export const BASS = 6, LEAD = 7;
export const SCALES: { name: string; st: number[] }[] = [
  { name: 'Minor', st: [0, 2, 3, 5, 7, 8, 10] },
  { name: 'Major', st: [0, 2, 4, 5, 7, 9, 11] },
  { name: 'Dorian', st: [0, 2, 3, 5, 7, 9, 10] },
  { name: 'Phrygian', st: [0, 1, 3, 5, 7, 8, 10] },
  { name: 'Harmonic minor', st: [0, 2, 3, 5, 7, 8, 11] },
  { name: 'Minor pentatonic', st: [0, 3, 5, 7, 10] },
  { name: 'Major pentatonic', st: [0, 2, 4, 7, 9] },
  { name: 'Blues', st: [0, 3, 5, 6, 7, 10] },
];
export const KEY_NAMES = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B'];
export const PAT_NAMES = ['A', 'B', 'C', 'D'];

export type Beat = {
  bpm: number; swing: number; len: 16 | 32; key: number; scale: number;
  vol: number[]; mute: boolean[];
  /** pats[p][t]: MAX_STEPS characters */
  pats: string[][];
  /** the patterns played in turn, 1 to CHAIN_MAX of them */
  chain: number[];
};
/** on: playing; at: the server's time step 0 began; tape: playing a tape from the shelf (its id), not the machine. */
export type Transport = { on: boolean; at: number; tape: number | null; by: string };
export type Tape = { id: number; name: string; by: string; who: string; at: number; beat: Beat };
export type Gold = { uid: string; name: string; n: number };
export type Studio = { now: number; rev: number; beat: Beat; play: Transport; tapes: Tape[]; gold: Gold[]; undo: boolean };

export const EMPTY = '0'.repeat(MAX_STEPS);
export const valAt = (s: string, i: number) => parseInt(s[i] ?? '0', 16) || 0;
export const hex = (v: number) => Math.max(0, Math.min(15, Math.round(v))).toString(16);
export const setAt = (s: string, i: number, v: number) => s.slice(0, i) + hex(v) + s.slice(i + 1);
export const stepMs = (bpm: number) => 60_000 / bpm / 4;
/** How late an odd sixteenth sounds, in ms. */
export const swingDelay = (step: number, swing: number, ms: number) => (step % 2 ? Math.max(0, (2 * swing) / 100 - 1) * ms : 0);
export const maxVal = (tr: number) => (TRACKS[tr]?.pitched ? MAX_NOTE : 1);

/** Where the transport is at server time t: the global step count, which pattern of the chain, and the step in it. */
export function position(play: Transport, beat: Beat, t: number): { n: number; frac: number; pat: number; step: number } | null {
  if (!play.on) return null;
  const ms = stepMs(beat.bpm), f = (t - play.at) / ms;
  if (f < 0) return null;
  const n = Math.floor(f);
  return { n, frac: f - n, ...stepOf(beat, n) };
}
/** The transport re-anchored after a tempo or length change, so the step sounding at server time `now` carries on where
 * it is (the server does this, and so does the page that made the change, at once, so its beat never jumps). */
export function reanchor(play: Transport, now: number, oldMs: number, oldLen: number, newMs: number, newLen: number): Transport {
  if (!play.on) return play;
  const f = (now - play.at) / oldMs;
  if (f < 0) return { ...play, at: now + (play.at - now) * (newMs / oldMs) };
  const n = Math.floor(f), frac = f - n;
  const bar = Math.floor(n / oldLen), s = n % oldLen;
  const nn = oldLen === newLen ? n : bar * newLen + (s % newLen);
  return { ...play, at: now - (nn + frac) * newMs };
}
export function stepOf(beat: Beat, n: number): { pat: number; step: number } {
  const bar = Math.floor(n / beat.len), chain = beat.chain.length ? beat.chain : [0];
  return { pat: chain[bar % chain.length] ?? 0, step: n % beat.len };
}

/** The MIDI note of a pitched step: the bass from C2, the keys from C4, up the scale from the key. */
export function midiOf(tr: number, v: number, key: number, scale: number): number {
  const st = (SCALES[scale] ?? SCALES[0]).st, d = Math.max(0, v - 1);
  return (tr === BASS ? 36 : 60) + key + st[d % st.length] + 12 * Math.floor(d / st.length);
}
export const freq = (midi: number) => 440 * Math.pow(2, (midi - 69) / 12);
export const noteName = (midi: number) => `${KEY_NAMES[((midi % 12) + 12) % 12]}${Math.floor(midi / 12) - 1}`;

/** A beat to start from: a plain groove in A, so the room has something to play the first time. */
export function newBeat(): Beat {
  const p = (on: number[], v = 1) => { let s = EMPTY; for (const i of on) s = setAt(s, i, v); return s; };
  const a = [p([0, 7, 10]), p([4, 12]), p([0, 2, 4, 6, 8, 10, 12, 14]), p([14]), p([12]), p([3, 11]), EMPTY, EMPTY];
  let bass = EMPTY;
  for (const [i, v] of [[0, 1], [3, 1], [7, 4], [10, 3], [14, 5]] as const) bass = setAt(bass, i, v);
  a[BASS] = bass;
  return { bpm: 92, swing: 54, len: 16, key: 9, scale: 0, vol: [90, 80, 60, 55, 70, 60, 80, 65], mute: Array(NT).fill(false),
    pats: [a, ...Array.from({ length: NPAT - 1 }, () => Array(NT).fill(EMPTY))], chain: [0] };
}

const okInt = (v: unknown, lo: number, hi: number) => typeof v === 'number' && Number.isInteger(v) && v >= lo && v <= hi;
const okTrack = (s: unknown) => typeof s === 'string' && s.length === MAX_STEPS && /^[0-9a-f]+$/.test(s);
/** A beat read back from storage (or a tape), checked through; null if it will not do. */
export function cleanBeat(x: unknown): Beat | null {
  const b = x as Beat;
  if (!b || typeof b !== 'object') return null;
  if (!okInt(b.bpm, BPM_MIN, BPM_MAX) || !okInt(b.swing, SWING_MIN, SWING_MAX) || (b.len !== 16 && b.len !== 32)) return null;
  if (!okInt(b.key, 0, 11) || !okInt(b.scale, 0, SCALES.length - 1)) return null;
  if (!Array.isArray(b.vol) || b.vol.length !== NT || !b.vol.every((v) => okInt(v, 0, 100))) return null;
  if (!Array.isArray(b.mute) || b.mute.length !== NT || !b.mute.every((v) => typeof v === 'boolean')) return null;
  if (!Array.isArray(b.pats) || b.pats.length !== NPAT || !b.pats.every((p) => Array.isArray(p) && p.length === NT && p.every(okTrack))) return null;
  if (!Array.isArray(b.chain) || !b.chain.length || b.chain.length > CHAIN_MAX || !b.chain.every((v) => okInt(v, 0, NPAT - 1))) return null;
  // (drum tracks hold 0 or 1 only)
  const pats = b.pats.map((p) => p.map((s, t) => (TRACKS[t].pitched ? s : s.replace(/[2-9a-f]/g, '1'))));
  return { bpm: b.bpm, swing: b.swing, len: b.len, key: b.key, scale: b.scale, vol: [...b.vol], mute: [...b.mute], pats, chain: [...b.chain] };
}
export const copyBeat = (b: Beat): Beat => ({ ...b, vol: [...b.vol], mute: [...b.mute], pats: b.pats.map((p) => [...p]), chain: [...b.chain] });

/** A track made up for "randomise": something that sits right for what the track is, in the steps there are. */
export function randomTrack(tr: number, len: number, rnd: () => number = Math.random): string {
  let s = EMPTY;
  const on = (i: number, v = 1) => { s = setAt(s, i, v); };
  const half = (fn: (i: number, bar: number) => void) => { for (let i = 0; i < len; i++) fn(i % 16, Math.floor(i / 16)); };
  const at = (i: number, bar: number) => i + bar * 16;
  switch (tr) {
    case 0: half((i, b) => { if (i === 0 || (i === 8 && rnd() < 0.7) || (i % 2 === 0 && rnd() < 0.18) || rnd() < 0.05) on(at(i, b)); }); break;
    case 1: half((i, b) => { if (i === 4 || i === 12 || (i % 2 === 1 && rnd() < 0.07)) on(at(i, b)); }); break;
    case 2: { const sixteenths = rnd() < 0.4; half((i, b) => { if ((i % 2 === 0 && rnd() < 0.92) || (sixteenths && rnd() < 0.55)) on(at(i, b)); }); break; }
    case 3: half((i, b) => { if ((i % 4 === 2 && rnd() < 0.4) || (i === 14 && rnd() < 0.5)) on(at(i, b)); }); break;
    case 4: half((i, b) => { if ((i === 12 && rnd() < 0.8) || (i === 4 && rnd() < 0.5) || (i % 2 === 1 && rnd() < 0.05)) on(at(i, b)); }); break;
    case 5: half((i, b) => { if (rnd() < (i % 2 ? 0.2 : 0.12)) on(at(i, b)); }); break;
    case BASS: {
      const pool = [1, 1, 1, 1, 5, 4, 3, 7, 8, 6];
      half((i, b) => { if (i === 0) on(at(i, b), 1); else if (rnd() < (i % 2 ? 0.22 : 0.4)) on(at(i, b), pool[Math.floor(rnd() * pool.length)]); });
      break;
    }
    case LEAD: {
      let d = 8 + Math.floor(rnd() * 3);
      half((i, b) => {
        if (rnd() < (i % 2 ? 0.16 : 0.45)) {
          d += [-2, -1, -1, 0, 1, 1, 2, 3, -3][Math.floor(rnd() * 9)];
          d = Math.max(4, Math.min(MAX_NOTE, d));
          on(at(i, b), d);
        }
      });
      break;
    }
  }
  return s;
}
