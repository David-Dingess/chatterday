// The recording studio (scripts/basement/studio.py draws it; server/basement/studio.ts keeps the beat, the transport,
// the tape shelf and the gold records; the rules and numbers both share are in ./studio-logic.ts).
//
// The beat machine: one shared step sequencer, opened by clicking the console (or sitting in the producer's chair).
// Every click goes to the server, which sends the change to everybody: each page's grid updates live, with a brief flash
// in the colour of whoever made it. Playback is in time for everybody: the server holds the tempo and the moment the
// transport started; each page works out the server's clock and schedules its own sound a little ahead. The sounds are
// made here, in WebAudio, through a limiter. Nobody hears any of it until they press Listen themselves (for the visit:
// it stops when they leave), and it follows the soundboard's volume, deafening and ducking as the app's sounds do.
//
// Drawn over the picture: the console's meters and the monitors' cones moving with the beat, the ON AIR light lit
// while it plays, the playhead across the arrangement on the screen, the rack's VU needles, the LED strips breathing,
// the lava lamp, the tapes on the shelf, live hits at the drums and the keys, the singer's line at the mic.
import { memo, useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, ReactElement, ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { create } from 'zustand';
import { hooks, send, soundGain, toast, useStore } from '../store';
import { DUCK } from '../sfx';
import { drawn } from './index';
import type { FitLayout, FitPose, FitProps } from './index';
import {
  BASS, BPM_MAX, BPM_MIN, CHAIN_MAX, EMPTY, freq, ID, KEY_NAMES, LEAD, MAX_NOTE, midiOf, NAME_MAX, noteName, NPAT, NT,
  PAT_NAMES, position, reanchor as reanchorPlay, SCALES, setAt, stepMs, stepOf, SWING_MAX, SWING_MIN, swingDelay, TRACKS, valAt,
} from './studio-logic';
import type { Beat, Studio } from './studio-logic';
import { LAYOUT } from './studio.gen';
import './studio.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const DRUMS = T.drums as { seat: number; kit: number[]; kick: number[]; snare: number[]; hat: number[]; crash: number[]; ride: number[]; tom: number[]; floor: number[] };
const KEYS = T.keys as { seat: number; board: number[] };
const MIC = T.mic as { seat: number; head: number[] };
const CHAIR = T.chair as number;
const COUCH = T.couch as number[];
const [TW, TH, TN] = (T.sheets.tapes as number[]);
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? 'Somebody';
const colourOf = (id: string) => useStore.getState().users[id]?.color || '#ffd27a';
const here = () => useStore.getState().presence[myId()]?.floor === ID;

// ── the studio as this page has it: the server's state, kept up to date patch by patch ──
type Local = { s: Studio | null; listening: boolean; open: boolean; panel: '' | 'tapes' | 'gold'; edit: number; pen: number[] };
const useStudio = create<Local>()(() => ({ s: null, listening: false, open: false, panel: '', edit: 0, pen: [1, 8] }));
const cur = () => useStudio.getState().s;

// ── the server's clock: how far mine is ahead of it, the least of the last few readings ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  if (!Number.isFinite(n) || n <= 0) return;
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;
/** Where this page puts the beat just now (for checking two pages agree): the server time it reckons, and the step. */
export function studioClock() { const s = cur(), t = now(); return { t, skew, pos: s ? position(s.play, playingBeat(s), t) : null }; }
/** What is playing: a tape off the shelf, or the machine. */
const playingBeat = (s: Studio): Beat => (s.play.tape !== null ? s.tapes.find((t) => t.id === s.play.tape)?.beat ?? s.beat : s.beat);

/** Flashes on the grid: whose click changed a step, and when (pattern:track:step). */
const flashes = new Map<string, { col: string; at: number }>();
let flashVer = 0;
/** Who has been at the machine lately (by their edits as heard). */
const editors = new Map<string, number>();
/** Live hits and lines at the mic, to draw for a moment. */
const hits: { at: number; inst: string; k: number; key: string }[] = [];
let mic: { at: number; by: string; text: string } | null = null;
let hitN = 0;
let bump = () => {};
let lastSync = 0;
function askSync() {
  if (performance.now() - lastSync < 1500) return;
  lastSync = performance.now();
  send({ t: 'fit', id: ID, op: 'sync' });
}

function takeState(st: Studio) {
  if (!st || typeof st !== 'object' || !st.beat) return;
  heardNow(Number(st.now));
  const s = cur();
  if (s && s.rev > st.rev) return;
  // (nothing new, while a tempo or a step of mine is on its way: it would put my beat back for a moment)
  if (s && s.rev === st.rev && (pendTimer || outboxTimer)) return;
  if (st.play.on && (!s || !s.play.on || (st.play.tape !== null && st.play.tape !== s.play.tape))) freshPlay = true;
  useStudio.setState({ s: st });
}

/** A patch from the server, laid on what this page has. */
function applyPatch(d: any) {
  const s = cur();
  if (!s) { askSync(); return; }
  const rev = Number(d.rev);
  if (!(rev > s.rev)) return;
  if (rev !== s.rev + 1) askSync();
  const beat: Beat = { ...s.beat, pats: s.beat.pats.map((p) => [...p]), vol: [...s.beat.vol], mute: [...s.beat.mute] };
  let play = s.play;
  const by = String(d.by ?? '');
  const mine = by === myId();
  const flash = (p: number, t: number, i: number) => { if (!mine) flashes.set(`${p}:${t}:${i}`, { col: colourOf(by), at: performance.now() }); };
  switch (d.op) {
    case 'steps': for (const [i, v] of d.cells as [number, number][]) { beat.pats[d.pat][d.tr] = setAt(beat.pats[d.pat][d.tr], i, v); flash(d.pat, d.tr, i); } break;
    case 'set': (beat as any)[d.what] = d.v; if (d.play) play = d.play; break;
    case 'vol': beat.vol[d.tr] = d.v; break;
    case 'mute': beat.mute[d.tr] = !!d.v; break;
    case 'chain': beat.chain = [...d.chain]; break;
    case 'track': beat.pats[d.pat][d.tr] = String(d.s); for (let i = 0; i < 32; i++) flash(d.pat, d.tr, i); break;
    case 'pattern': beat.pats[d.pat] = [...d.tracks]; for (let t = 0; t < NT; t++) for (let i = 0; i < 32; i++) flash(d.pat, t, i); break;
    case 'play':
      // started afresh (from stopped, or a tape put on from the top), not carried on in time (a tape back to the machine)
      if (d.play?.on && (!s.play.on || d.play.at !== s.play.at)) freshPlay = true;
      play = d.play;
      break;
  }
  if (by && d.op !== 'play' && d.op !== 'vol' && d.op !== 'mute') editors.set(by, performance.now());
  flashVer++;
  useStudio.setState({ s: { ...s, rev, beat, play } });
}

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.now) heardNow(Number(d.now));
  if (d.state) { takeState(d.state as Studio); bump(); }
  if (typeof d.rev === 'number' && !d.state) { applyPatch(d); bump(); }
  const pn = performance.now();
  switch (d.op) {
    case 'note': if (here()) toast(String(d.text ?? '')); break;
    case 'bounced': case 'loaded': if (here()) toast(String(d.text ?? '')); break;
    case 'hit': {
      const k = Number(d.k), inst = String(d.inst);
      if (d.by !== myId()) liveSound(inst, k);
      hits.push({ at: pn, inst, k, key: `h${++hitN}` });
      if (hits.length > 16) hits.shift();
      bump();
      break;
    }
    case 'mic': mic = { at: pn, by: String(d.by), text: String(d.text ?? '') }; bump(); break;
  }
});

// ── the sound ──
let ac: AudioContext | null = null;
let outG: GainNode | null = null;
let bus: GainNode | null = null;
let trk: GainNode[] = [];
let leadSend: GainNode | null = null;
let delay: DelayNode | null = null;
let noiseBuf: AudioBuffer | null = null;
let timer = 0;
let lastN = -1;
let lastKey = '';
/** The global step number last sent to the audio clock, and the length of bar it was counted in. A re-anchor (a tempo
 * change, or the server's echo of one) keeps the step numbers where they are (the step sounding carries on), so the
 * guard is by number, not by time: a step already sent is never sent again, the next is never skipped (a step that
 * the new grid puts a little in the past is played at once). A length change renumbers by the same rule as reanchor(). */
let sentN = -1;
let sentLen = 16;
let lastStart = -Infinity;
/** The transport was started afresh (Play from stopped, a tape put on): its first step is new, whatever was sent before. */
let freshPlay = false;
let offMs: number | null = null;
/** The live path: pads, keys and note previews, at the faders but never muted. */
let liveG: GainNode[] = [];
/** The last open hat, through its own choke gain (and when it was struck): the next hat chokes it. */
let openHat: { choke: GainNode; at: number } | null = null;
/** The mix: how loud each track is at full on its fader. */
const MIX = [0.95, 0.62, 0.22, 0.2, 0.5, 0.42, 0.42, 0.2];

function level() {
  const st = useStore.getState();
  if (!useStudio.getState().listening || !here() || document.hidden || (st.voice.deafened && st.voice.channelId != null)) return 0;
  return soundGain(st.prefs.soundVol) * (st.ducked ? DUCK : 1) * 0.85;
}
function setLevel() { if (ac && outG) outG.gain.setTargetAtTime(level(), ac.currentTime, 0.05); }
useStore.subscribe((s, prev) => {
  if (s.prefs.soundVol !== prev.prefs.soundVol || s.ducked !== prev.ducked || s.voice.deafened !== prev.voice.deafened || s.voice.channelId !== prev.voice.channelId) setLevel();
  // gone from the studio: it stops for me
  if (useStudio.getState().listening && s.presence !== prev.presence && !here()) stopListening();
});
document.addEventListener('visibilitychange', setLevel);

function graph(a: AudioContext) {
  outG = a.createGain();
  outG.gain.value = 0;
  // the master limiter: a safety net that only the loudest peaks reach (the mix sits under it, so the kick keeps its punch)
  const lim = a.createDynamicsCompressor();
  lim.threshold.value = -3; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = 0.001; lim.release.value = 0.1;
  bus = a.createGain();
  bus.gain.value = 0.5;
  bus.connect(lim).connect(outG).connect(a.destination);
  trk = TRACKS.map(() => { const g = a.createGain(); g.connect(bus!); return g; });
  liveG = TRACKS.map(() => { const g = a.createGain(); g.connect(bus!); return g; });
  // the keys' delay: a dotted eighth, darkened each time round, fed after the Keys fader (and its mute)
  delay = a.createDelay(2);
  const fb = a.createGain(), dl = a.createBiquadFilter();
  fb.gain.value = 0.32; dl.type = 'lowpass'; dl.frequency.value = 2400;
  leadSend = a.createGain();
  leadSend.gain.value = 0.4;                                      // (of the Keys as they leave the fader)
  trk[LEAD].connect(leadSend); liveG[LEAD].connect(leadSend);
  leadSend.connect(delay); delay.connect(dl).connect(fb).connect(delay); dl.connect(bus);
  noiseBuf = a.createBuffer(1, a.sampleRate, a.sampleRate);
  const nd = noiseBuf.getChannelData(0);
  for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;
}

function startListening() {
  try {
    ac ??= new AudioContext({ latencyHint: 'interactive' });
    void ac.resume().catch(() => {});
    const outId = useStore.getState().prefs.outId;
    const c = ac as AudioContext & { setSinkId?: (id: string) => Promise<void>; sinkId?: string };
    if (c.setSinkId && (c.sinkId ?? '') !== outId) c.setSinkId(outId).catch(() => {});
    if (!outG) graph(ac);
    const s = cur();
    if (s) setGains(s, true);                                     // (the right levels before a beat has played)
  } catch { toast('Sound could not start on this page.'); return; }
  useStudio.setState({ listening: true });
  lastKey = '';
  offMs = null;
  window.clearInterval(timer);
  timer = window.setInterval(schedule, 25);
  setLevel();
  // a few readings of the server's clock, so this page's beat lands with everybody else's
  for (const ms of [0, 500, 1100]) window.setTimeout(() => { lastSync = 0; askSync(); }, ms);
}
function stopListening() {
  useStudio.setState({ listening: false });
  window.clearInterval(timer);
  timer = 0;
  setLevel();
  const a = ac;
  window.setTimeout(() => { if (!useStudio.getState().listening) void a?.suspend().catch(() => {}); }, 400);
}

/** A hit's envelope: up to the peak, then an exponential fall that is ~50 dB down at `dur` (so the length heard is the
 * length written: an exponential ramp to near nothing would be 80 dB over it and sound half as long), then to silence. */
function env(g: GainNode, t: number, peak: number, dur: number, attack = 0.002) {
  g.gain.setValueAtTime(0.0001, t);
  g.gain.linearRampToValueAtTime(peak, t + attack);
  g.gain.exponentialRampToValueAtTime(Math.max(0.00005, peak * 0.003), t + dur);
  g.gain.linearRampToValueAtTime(0, t + dur + 0.03);
}
function noise(a: AudioContext, t: number, dur: number, type: BiquadFilterType, f: number, q: number, peak: number, dest: AudioNode, attack = 0.001) {
  const src = a.createBufferSource(), fl = a.createBiquadFilter(), g = a.createGain();
  src.buffer = noiseBuf; fl.type = type; fl.frequency.value = f; fl.Q.value = q;
  env(g, t, peak, dur, attack);
  src.connect(fl).connect(g).connect(dest);
  src.start(t, Math.random() * 0.5); src.stop(t + dur + 0.05);
  src.onended = () => g.disconnect();
  return g;
}
function osc(a: AudioContext, t: number, type: OscillatorType, f0: number, f1: number, fdur: number, peak: number, dur: number, dest: AudioNode) {
  const o = a.createOscillator(), g = a.createGain();
  o.type = type; o.frequency.setValueAtTime(f0, t);
  if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, t + fdur);
  env(g, t, peak, dur);
  o.connect(g).connect(dest);
  o.start(t); o.stop(t + dur + 0.05);
  o.onended = () => g.disconnect();
}

/** One drum (`live`: struck on the pads, through the live path). */
function drum(k: number, t: number, vel = 1, live = false) {
  const a = ac!, d = (live ? liveG : trk)[k];
  switch (k) {
    case 0:                                                    // kick: a sine falling fast, a click on the front
      osc(a, t, 'sine', 165, 46, 0.11, 1 * vel, 0.5, d);
      osc(a, t, 'triangle', 110, 50, 0.06, 0.25 * vel, 0.12, d);
      noise(a, t, 0.012, 'highpass', 2800, 0.7, 0.32 * vel, d);
      break;
    case 1:                                                    // snare: two tones and a spray of noise
      osc(a, t, 'triangle', 215, 175, 0.08, 0.55 * vel, 0.12, d);
      osc(a, t, 'sine', 340, 300, 0.05, 0.25 * vel, 0.07, d);
      noise(a, t, 0.26, 'highpass', 1400, 0.7, 0.75 * vel, d);
      noise(a, t, 0.08, 'bandpass', 3500, 1.2, 0.3 * vel, d);
      break;
    case 2: case 3: {                                          // hats: six detuned squares and noise, filtered high
      const open = k === 3, dur = open ? 0.42 : 0.055;
      // each hat through its own choke gain, after its envelope: a hat struck later ramps only that down, never
      // touching the envelope (cancelling an envelope mid-fall put it back at its peak: a hiss before every choke)
      const g = a.createGain(), choke = a.createGain(), bp = a.createBiquadFilter(), hp = a.createBiquadFilter();
      bp.type = 'bandpass'; bp.frequency.value = 10_000; bp.Q.value = 0.9; hp.type = 'highpass'; hp.frequency.value = 7000;
      env(g, t, (open ? 0.6 : 0.75) * vel, dur, 0.001);
      choke.connect(d);
      bp.connect(hp).connect(g).connect(choke);
      for (const r of [2, 3, 4.16, 5.43, 6.79, 8.21]) {
        const o = a.createOscillator();
        o.type = 'square'; o.frequency.value = 41 * r;
        o.connect(bp); o.start(t); o.stop(t + dur + 0.05);
      }
      noise(a, t, dur * 0.8, 'highpass', 8000, 0.7, 0.3 * vel, choke);
      // (a hat struck before the open one sounds, as a pad can be ahead of the scheduled beat, does not choke it)
      if (openHat && t > openHat.at) { try { openHat.choke.gain.setTargetAtTime(0, t, 0.008); } catch { /* (already gone) */ } openHat = null; }
      if (open) openHat = { choke, at: t };
      window.setTimeout(() => { try { choke.disconnect(); } catch { /* (gone) */ } }, (t - a.currentTime + dur + 0.5) * 1000);
      break;
    }
    case 4:                                                    // clap: four quick bursts, then the room
      for (let j = 0; j < 4; j++) noise(a, t + j * 0.011, j < 3 ? 0.012 : 0.2, 'bandpass', 1150, 1.3, (j < 3 ? 0.9 : 0.7) * vel, d);
      noise(a, t + 0.03, 0.06, 'highpass', 4000, 0.7, 0.2 * vel, d);
      break;
    case 5:                                                    // conga: a slapped skin, ringing
      osc(a, t, 'sine', 360, 305, 0.04, 0.85 * vel, 0.2, d);
      osc(a, t, 'triangle', 720, 610, 0.02, 0.18 * vel, 0.05, d);
      noise(a, t, 0.015, 'bandpass', 2200, 1.5, 0.3 * vel, d);
      break;
  }
}
/** A pitched note: the bass through its filter sweep, or the keys (two detuned voices, into the delay). */
function note(tr: number, midi: number, t: number, dur: number, live = false) {
  const a = ac!, d = (live ? liveG : trk)[tr], f = freq(midi);
  const g = a.createGain(), fl = a.createBiquadFilter();
  if (tr === BASS) {
    fl.type = 'lowpass'; fl.Q.value = 7;
    fl.frequency.setValueAtTime(160, t); fl.frequency.exponentialRampToValueAtTime(1500, t + 0.012); fl.frequency.exponentialRampToValueAtTime(260, t + 0.22);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.9, t + 0.004); g.gain.setTargetAtTime(0.6, t + 0.05, 0.08);
    g.gain.setTargetAtTime(0.0001, t + dur, 0.025);
    for (const [type, mul, lv] of [['sawtooth', 0.997, 0.5], ['sawtooth', 1.003, 0.5], ['sine', 0.5, 0.7]] as [OscillatorType, number, number][]) {
      const o = a.createOscillator(), og = a.createGain();
      o.type = type; o.frequency.value = f * mul; og.gain.value = lv;
      o.connect(og).connect(fl); o.start(t); o.stop(t + dur + 0.2);
    }
  } else {
    fl.type = 'lowpass'; fl.Q.value = 1.5;
    fl.frequency.setValueAtTime(3800, t); fl.frequency.exponentialRampToValueAtTime(1800, t + 0.3);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(0.8, t + 0.006); g.gain.setTargetAtTime(0.45, t + 0.02, 0.12);
    g.gain.setTargetAtTime(0.0001, t + dur, 0.06);
    for (const [type, mul] of [['sawtooth', 0.9953], ['square', 1.0047], ['triangle', 2]] as [OscillatorType, number][]) {
      const o = a.createOscillator(), og = a.createGain();
      o.type = type; o.frequency.value = f * mul; og.gain.value = type === 'triangle' ? 0.25 : 0.45;
      o.connect(og).connect(fl); o.start(t); o.stop(t + dur + 0.5);
    }
  }
  fl.connect(g).connect(d);
  window.setTimeout(() => { try { g.disconnect(); } catch { /* (gone) */ } }, (t - a.currentTime + dur + 1) * 1000);
}

/** Every step there is to sound between the last one scheduled and a little ahead of now. */
/** How loud a track is at its fader (the mix times the fader's curve). */
const faderGain = (b: Beat, tr: number) => MIX[tr] * Math.pow(b.vol[tr] / 100, 1.6);
/** The tracks' levels, set on every pass of the scheduler, playing or not: the beat's through its mutes; the live
 * path (pads, keys, a note put in) at the machine's faders but never muted, so a drummer is heard over a muted track. */
function setGains(s: Studio, at_once = false) {
  if (!ac) return;
  const b = playingBeat(s), t = ac.currentTime;
  const to = (g: GainNode, v: number) => { if (at_once) { g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(v, t); } else g.gain.setTargetAtTime(v, t, 0.02); };
  for (let tr = 0; tr < NT; tr++) {
    to(trk[tr], b.mute[tr] ? 0 : faderGain(b, tr));
    to(liveG[tr], faderGain(s.beat, tr));
  }
  if (delay) delay.delayTime.setTargetAtTime((stepMs(b.bpm) * 3) / 1000, t, 0.05);
}

function schedule() {
  const s = cur();
  if (!ac || !s) return;
  setGains(s);
  const p = s.play, b = playingBeat(s);
  if (!p.on) { lastKey = ''; lastStart = -Infinity; sentN = -1; freshPlay = false; return; }
  const tNow = now(), ms = stepMs(b.bpm);
  const o = ac.currentTime * 1000 - tNow;                       // the AudioContext's clock against the server's
  if (offMs === null || Math.abs(o - offMs) > 40) offMs = o;
  else offMs += (o - offMs) * 0.02;
  const lat = (((ac as AudioContext & { outputLatency?: number }).outputLatency || ac.baseLatency || 0) * 1000);
  const key = `${p.at}|${p.tape}|${b.bpm}|${b.len}`;
  let fresh = false;
  if (key !== lastKey) {
    lastKey = key;
    const here = Math.floor((tNow - p.at) / ms);
    if (freshPlay || lastStart < tNow - 1000 || sentN < 0) {
      // started afresh (or this page was away): from the step sounding now, one already begun dropped as too late
      freshPlay = false; fresh = true;
      sentN = here - 1;
    } else if (sentLen !== b.len) {
      // the length changed: the step numbers are counted again in the new bar, as the transport was re-anchored
      const bar = Math.floor(sentN / sentLen), st = ((sentN % sentLen) + sentLen) % sentLen;
      sentN = bar * b.len + (st % b.len);
    }
    // (a step more than a step behind the new grid is long gone: never a burst of catch-up)
    sentN = Math.max(sentN, here - 1);
    sentLen = b.len;
    lastN = sentN;
  }
  for (let k = 0; k < 64; k++) {
    const n = lastN + 1, start = p.at + n * ms;
    if (start > tNow + 140) break;
    lastN = n;
    if (n <= sentN) continue;                                     // (a step already sent: never sent twice)
    const { pat, step } = stepOf(b, n);
    const t0 = start + swingDelay(step, b.swing, ms);
    // too late to play: skipped when starting afresh; after a re-anchor, played at once (never dropped) unless long gone
    if (t0 < tNow - (fresh ? 25 : ms)) { sentN = n; continue; }
    sentN = n;
    lastStart = start;
    const when = Math.max(ac.currentTime + 0.002, (t0 + offMs - lat) / 1000);
    for (let tr = 0; tr < NT; tr++) {
      const v = valAt(b.pats[pat][tr], step);
      if (!v || b.mute[tr]) continue;
      if (TRACKS[tr].pitched) {
        let gap = 1;
        while (gap < 4 && step + gap < b.len && !valAt(b.pats[pat][tr], step + gap)) gap++;
        note(tr, midiOf(tr, v, b.key, b.scale), when, tr === BASS ? gap * ms * 0.0009 : Math.min(gap, 2) * ms * 0.0009);
      } else drum(tr, when);
    }
  }
}

/** Playing along, heard by whoever is listening here. */
function liveSound(inst: string, k: number) {
  if (!ac || !useStudio.getState().listening) return;
  const s = cur(), t = ac.currentTime + 0.01;
  if (inst === 'drums') drum(k, t, 1, true);
  else if (s) note(LEAD, midiOf(LEAD, k, s.beat.key, s.beat.scale), t, 0.35, true);
}

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
const seatAt = (n: number) => { const q = SEATS[n], at = drawn.get(myId()); return mySeat() === n && !!at && Math.abs(at.x - q.x) < 2 && Math.abs(at.y - q.y) < 2; };

/** At the drums, the keys or the mic, or in the producer's chair, while the beat plays: playing along. */
export function pose(_uid: string, key: string): FitPose | null {
  const s = cur();
  if (!s?.play.on) return null;
  const n = Number(/^b(\d+)$/.exec(key)?.[1] ?? -1);
  if (n === DRUMS.seat) return { row: 'gaming', first: 0, frames: 4, ms: 120 };
  if (n === KEYS.seat) return { row: 'gaming_back', first: 0, frames: 4, ms: 170 };
  if (n === MIC.seat) return { row: 'dance', first: 0, frames: 4, ms: 240 };
  if (n === CHAIR) return { row: 'gaming_back', first: 0, frames: 4, ms: 320 };
  return null;
}
const SAYS: Record<number, string> = {};
SAYS[CHAIR] = "Sit in the producer's chair, at the beat machine";
for (const n of COUCH) SAYS[n] = 'Sit on the couch and listen';
SAYS[DRUMS.seat] = 'Sit at the drums (play along on the pads)';
SAYS[KEYS.seat] = 'Sit at the keys (play along)';
SAYS[MIC.seat] = 'Step up to the mic';
export const says = (seat: number) => SAYS[seat];

// ── the levels the beat makes, for the meters, the cones and the lights ──
/** How hard each track has just been hit (1 at the hit, falling away), at server time t. */
function levels(s: Studio, t: number): number[] {
  const b = playingBeat(s), pos = position(s.play, b, t);
  const out = Array(NT).fill(0);
  if (!pos) return out;
  const ms = stepMs(b.bpm);
  for (let tr = 0; tr < NT; tr++) {
    if (b.mute[tr]) continue;
    for (let back = 0; back < 8 && pos.n - back >= 0; back++) {
      const n = pos.n - back, { pat, step } = stepOf(b, n);
      if (!valAt(b.pats[pat][tr], step)) continue;
      const since = t - (s.play.at + n * ms + swingDelay(step, b.swing, ms));
      if (since < 0) continue;
      out[tr] = Math.exp(-since / (TRACKS[tr].pitched ? 260 : tr === 3 ? 220 : 110)) * (0.35 + 0.65 * b.vol[tr] / 100);
      break;
    }
  }
  return out;
}

const PADS = ['Kick', 'Snare', 'Hat', 'Open hat', 'Clap', 'Conga'];
const PAD_KEYS = ['a', 's', 'd', 'f', 'g', 'h'];
const KEY_KEYS = ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k'];
const LAVA = [0, 1, 2, 3].map((j) => ({ d: 9 + j * 3.3, w: 2.6 + (j % 2) * 1.2, x: (j * 37) % 5, delay: -j * 2.7 }));

export function Room({ mini }: FitProps) {
  const st = useStudio((x) => x.s);
  const listening = useStudio((x) => x.listening);
  const open = useStudio((x) => x.open);
  const panel = useStudio((x) => x.panel);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => s.presence);
  const me = useStore((s) => s.me);
  const fitState = useStore((s) => s.fits[ID]) as Studio | undefined;
  const [, tick] = useState(0);
  useEffect(() => { if (fitState) takeState(fitState); }, [fitState]);
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const iv = window.setInterval(() => { const s = cur(); if (s?.play.on || hits.length || mic) tick((n) => n + 1); }, 60);
    const slow = window.setInterval(() => tick((n) => n + 1), 700);
    // the clock, now and then (and at once: a page opened mid-beat must know where the beat is)
    send({ t: 'fit', id: ID, op: 'sync' });
    const sync = window.setInterval(() => { if (cur()?.play.on || useStudio.getState().listening) send({ t: 'fit', id: ID, op: 'sync' }); }, 15_000);
    return () => { window.clearInterval(iv); window.clearInterval(slow); window.clearInterval(sync); bump = () => {}; };
  }, []);
  // leaving the studio (this room unmounted): the sound stops for me, the machine shuts
  useEffect(() => () => { if (useStudio.getState().listening) stopListening(); useStudio.setState({ open: false, panel: '' }); }, []);

  // in the producer's chair: the machine opens (once I am in it)
  const mine = presence[me?.id ?? ''];
  const seatKey = mine?.floor === ID && mine?.place === 'here' ? mine?.at?.seat ?? '' : '';
  const seatN = Number(/^b(\d+)$/.exec(seatKey)?.[1] ?? -1);
  useEffect(() => {
    if (mini || seatN !== CHAIR) return;
    const t0 = performance.now();
    const iv = window.setInterval(() => {
      if (performance.now() - t0 > 60_000) { window.clearInterval(iv); return; }
      if (!seatAt(CHAIR)) return;
      window.clearInterval(iv);
      useStudio.setState({ open: true });
    }, 250);
    return () => window.clearInterval(iv);
  }, [mini, seatN]);
  // a panel: shut by Esc or a click outside it
  useEffect(() => {
    if (!panel && !open) return;
    const key = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      e.preventDefault(); e.stopPropagation();
      if (useStudio.getState().panel) useStudio.setState({ panel: '' }); else useStudio.setState({ open: false });
    };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (panel && !el?.closest?.('.studio-panel, .studio-panelhot, .studio-machine .tapesbtn')) useStudio.setState({ panel: '' }); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel, open]);
  // at the drums or the keys: the keyboard plays them
  const atDrums = seatN === DRUMS.seat, atKeys = seatN === KEYS.seat, atMic = seatN === MIC.seat;
  useEffect(() => {
    if (mini || (!atDrums && !atKeys)) return;
    const down = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || el?.closest?.('input, textarea, select, [contenteditable="true"]')) return;
      const k = e.key.toLowerCase();
      if (atDrums && PAD_KEYS.includes(k) && seatAt(DRUMS.seat)) { e.preventDefault(); hit('drums', PAD_KEYS.indexOf(k)); }
      if (atKeys && KEY_KEYS.includes(k) && seatAt(KEYS.seat)) { e.preventDefault(); hit('keys', 8 + KEY_KEYS.indexOf(k)); }
    };
    window.addEventListener('keydown', down);
    return () => window.removeEventListener('keydown', down);
  }, [mini, atDrums, atKeys]);

  if (!st) return null;
  const t = now(), pn = performance.now();
  const b = playingBeat(st);
  const pos = position(st.play, b, t);
  const lv = levels(st, t);
  const kick = lv[0], loud = Math.max(...lv);
  const tape = st.play.tape !== null ? st.tapes.find((x) => x.id === st.play.tape) : null;
  const chainLen = b.chain.length * b.len;
  const through = pos ? ((pos.n % chainLen) + pos.frac) / chainLen : 0;
  const [sx, sy, sw, sh] = T.screen as number[];
  const recent = hits.filter((h) => pn - h.at < 600);
  const piece = (inst: string, k: number) => (inst === 'keys' ? null : [DRUMS.kick, DRUMS.snare, DRUMS.hat, DRUMS.hat, DRUMS.crash, DRUMS.tom][k]);
  const micOn = mic && pn - mic.at < 2600 ? mic : null;
  const onAir = st.play.on;

  return (
    <>
      {/* the console's meters, the master pair the loudest */}
      {(T.meters as number[][]).map((m, j) => {
        const v = j >= 16 ? loud : lv[j % 8] * (j >= 8 ? 0.85 + 0.15 * Math.sin(pn / 90 + j) : 1);
        const lit = Math.round(Math.min(1, v) * 4);
        return <i key={`m${j}`} className="studio-meter" style={{ ...box(m), zIndex: 3 }}>{[0, 1, 2, 3].map((q) => <b key={q} className={q < lit ? `on q${q}` : ''} />)}</i>;
      })}
      {/* the rack's VU needles */}
      {(T.rackMeters as number[][]).map((m, j) => <i key={`vu${j}`} className="studio-vu" style={{ ...box(m), zIndex: 3 }}><b style={{ transform: `rotate(${-40 + 80 * Math.min(1, (j % 2 ? lv[6] : loud) * 0.9 + 0.04 * Math.sin(pn / 300 + j))}deg)` }} /></i>)}
      {/* the monitors' cones, pushed by the kick and the bass */}
      {(T.speakers as number[][]).map(([x, y, r], j) => <i key={`sp${j}`} className="studio-cone" style={{ left: x - r, top: y - r, width: r * 2 + 1, height: r * 2 + 1, zIndex: 180, transform: `scale(${1 + 0.16 * Math.max(kick, lv[6] * 0.6)})`, opacity: onAir ? 0.35 + 0.65 * kick : 0 }} />)}
      {/* the playhead across the arrangement */}
      {onAir && <i className="studio-head" style={{ left: sx + 6 + through * (sw - 7), top: sy, height: sh, zIndex: 3 }} />}
      {onAir && <i className="studio-screenglow" style={{ ...box([sx - 2, sy - 2, sw + 4, sh + 4]), zIndex: 2, opacity: 0.25 + 0.4 * loud }} />}
      {/* ON AIR, high on the live room's back wall */}
      {onAir && <i className="studio-onair" style={{ ...box(T.onair), zIndex: 4 }} />}
      {onAir && <i className="studio-onairglow" style={{ left: T.onair[0] - 20, top: T.onair[1] - 4, width: T.onair[2] + 40, height: T.onair[3] + 24, zIndex: 3 }} />}
      {/* the LED strips, breathing with the kick while it plays */}
      {(T.leds as [number, number, number, string][]).map(([x0, y, x1, col], j) => <i key={`led${j}`} className="studio-led" style={{ left: x0, top: y - 3, width: x1 - x0, height: 26, zIndex: 2, '--led': col, opacity: onAir ? 0.25 + 0.6 * (j ? lv[1] + lv[4] * 0.5 : kick) : 0.18 } as CSSProperties} />)}
      <i className="studio-led under" style={{ left: 112, top: 167, width: 140, height: 16, zIndex: 2, '--led': '#ff5ab4', opacity: onAir ? 0.3 + 0.5 * loud : 0.15 } as CSSProperties} />
      {/* the lava lamp */}
      <i className="studio-lava" style={{ ...box(T.lava), zIndex: 3000 }}>{LAVA.map((l, j) => <b key={j} style={{ left: l.x, width: l.w, height: l.w * 1.3, animationDuration: `${l.d}s`, animationDelay: `${l.delay}s` }} />)}</i>
      {/* the tapes on the shelf, newest first */}
      {(T.tapeSlots as number[][]).map((r, k) => {
        const tp = st.tapes[k];
        if (!tp) return null;
        return <i key={`tp${tp.id}`} className={`studio-tape${tape?.id === tp.id ? ' playing' : ''}`} title={`"${tp.name}" by ${tp.who}: the tape shelf`} style={{ ...box([r[0], r[1], TW, TH]), zIndex: 4, backgroundSize: `${TW * TN}px ${TH}px`, backgroundPositionX: -(tp.id % TN) * TW }} />;
      })}
      {/* live hits: the drum struck shivers; notes off the keys */}
      {recent.map((h) => {
        const p = piece(h.inst, h.k);
        if (p) return <i key={h.key} className="studio-hitring" style={{ left: p[0] - 7, top: p[1] - 4, zIndex: 3500 }} />;
        return <b key={h.key} className="studio-note" style={{ left: KEYS.board[0] + 4 + ((h.k - 8) / 8) * (KEYS.board[2] - 8), top: KEYS.board[1] - 4, zIndex: 3500 }}>{h.k % 3 ? '♪' : '♫'}</b>;
      })}
      {onAir && seatedBy(DRUMS.seat) && Math.floor(pn / 400) % 3 === 0 && <b className="studio-note" style={{ left: DRUMS.kick[0] + 8, top: DRUMS.kit[1] + 2, zIndex: 3500 }}>♪</b>}
      {micOn && <b className="studio-say" style={{ left: MIC.head[0] + 6, top: MIC.head[1] - 24, zIndex: 3600 }}>{nameOf(micOn.by)}: “{micOn.text}”</b>}
      {/* what can be clicked */}
      {!mini && <>
        <i className="studio-hot" title="The beat machine: click to open it" style={{ ...box(T.console), zIndex: 2990 }} onClick={(e) => { e.stopPropagation(); useStudio.setState({ open: true }); }} />
        <i className="studio-hot studio-panelhot" title="The tape shelf: the last dozen beats bounced. Click to play one or load it" style={{ ...box(T.tapeRack), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); useStudio.setState({ panel: panel === 'tapes' ? '' : 'tapes' }); }} />
        <i className="studio-hot studio-panelhot" title="The gold records: who has bounced the most tracks" style={{ ...box(T.gold), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); useStudio.setState({ panel: panel === 'gold' ? '' : 'gold' }); }} />
        <button className={`studio-listen${listening ? ' on' : ''}`} style={{ left: 182, top: 72, zIndex: 2995 }}
          title={listening ? 'You are listening to the studio: click to stop hearing it' : 'Hear the beat machine (only you: everybody presses their own)'}
          onClick={(e) => { e.stopPropagation(); if (listening) stopListening(); else startListening(); }}>{listening ? '🎧 Listening' : '🎧 Listen'}</button>
        {atMic && seatAt(MIC.seat) && <button className="studio-micbtn" style={{ left: MIC.head[0] - 30, top: MIC.head[1] - 20, zIndex: 3601 }} title="Say something into the mic" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'mic' }); }}>🎤 Check</button>}
      </>}
      {!mini && atDrums && seatAt(DRUMS.seat) && <Pads />}
      {!mini && atKeys && seatAt(KEYS.seat) && <KeysPanel beat={st.beat} />}
      {!mini && panel === 'tapes' && !open && <TapesPanel st={st} />}
      {!mini && panel === 'gold' && (
        <div className="studio-panel" style={{ zIndex: 3900 }} onClick={(e) => { e.stopPropagation(); useStudio.setState({ panel: '' }); }} title="Click (or Esc) to shut">
          <h4>Gold records</h4>
          {st.gold.length ? <ol>{st.gold.map((g, k) => <li key={g.uid} className={g.uid === me?.id ? 'me' : ''}><em>{k + 1}</em><span>{users[g.uid]?.name ?? g.name}</span><b>{g.n} {g.n === 1 ? 'track' : 'tracks'}</b></li>)}</ol>
            : <p className="none">Nobody has bounced a track yet. Make a beat at the console and press Bounce.</p>}
          <p className="tip">Every track bounced to the tape shelf counts.</p>
        </div>
      )}
      {!mini && open && <Full><Machine st={st} listening={listening} />{panel === 'tapes' && <TapesPanel st={st} />}</Full>}
    </>
  );
}
function seatedBy(n: number) {
  for (const [id, p] of Object.entries(useStore.getState().presence)) if (p.floor === ID && p.place === 'here' && p.at?.seat === `b${n}` && drawn.has(id)) return id;
  return '';
}
function hit(inst: 'drums' | 'keys', k: number) {
  liveSound(inst, k);
  send({ t: 'fit', id: ID, op: 'hit', inst, k });
}

/** At the drums: six pads (or A S D F G H). */
function Pads() {
  const [x, y] = [DRUMS.kit[0] - 6, DRUMS.kit[1] + DRUMS.kit[3] + 4];
  return (
    <div className="studio-pads" style={{ left: x, top: y, zIndex: 3650 }} onClick={(e) => e.stopPropagation()}>
      {PADS.map((p, k) => <button key={p} title={`${p} (${PAD_KEYS[k].toUpperCase()})`} onPointerDown={(e) => { e.stopPropagation(); hit('drums', k); }} style={{ '--pc': TRACKS[k].color } as CSSProperties}>{p}<em>{PAD_KEYS[k].toUpperCase()}</em></button>)}
      {!useStudio.getState().listening && <span>Press Listen to hear yourself</span>}
    </div>
  );
}
/** At the keys: an octave of the beat's scale (or A to K). */
function KeysPanel({ beat }: { beat: Beat }) {
  const [x, y] = [KEYS.board[0] - 8, KEYS.board[1] - 30];
  return (
    <div className="studio-keys" style={{ left: x, top: y, zIndex: 3650 }} onClick={(e) => e.stopPropagation()}>
      {KEY_KEYS.map((kk, j) => {
        const v = 8 + j, m = midiOf(LEAD, v, beat.key, beat.scale);
        return <button key={kk} title={`${noteName(m)} (${kk.toUpperCase()})`} onPointerDown={(e) => { e.stopPropagation(); hit('keys', v); }}>{noteName(m).replace(/\d+$/, '')}<em>{kk.toUpperCase()}</em></button>;
      })}
    </div>
  );
}

function TapesPanel({ st }: { st: Studio }) {
  const [name, setName] = useState('');
  const when = (at: number) => new Date(at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  return (
    <div className="studio-panel tapes" style={{ zIndex: 3900 }} onClick={(e) => e.stopPropagation()}>
      <header><h4>The tape shelf</h4><button className="x" title="Shut (Esc)" onClick={() => useStudio.setState({ panel: '' })}>✕</button></header>
      <div className="bounce">
        <input value={name} maxLength={NAME_MAX} placeholder="Name this beat" onChange={(e) => setName(e.target.value)} onKeyDown={(e) => { e.stopPropagation(); if (e.key === 'Enter') { send({ t: 'fit', id: ID, op: 'bounce', name }); setName(''); } }} />
        <button className="go" title="Save the beat in the machine to the shelf, under this name" onClick={() => { send({ t: 'fit', id: ID, op: 'bounce', name }); setName(''); }}>Bounce it</button>
      </div>
      {st.tapes.length ? <ul>{st.tapes.map((tp) => (
        <li key={tp.id} className={st.play.tape === tp.id ? 'on' : ''}>
          <i className="cas" style={{ backgroundSize: `${TW * TN}px ${TH}px`, backgroundPositionX: -(tp.id % TN) * TW }} />
          <span><b>{tp.name}</b> {tp.who} · {when(tp.at)} · {tp.beat.bpm} BPM, {KEY_NAMES[tp.beat.key]} {SCALES[tp.beat.scale].name.toLowerCase()}</span>
          <button title="Play it on the studio's speakers, for everybody here" onClick={() => send({ t: 'fit', id: ID, op: 'tape', tape: tp.id })}>▶ Play</button>
          <button title="Load it into the beat machine, in place of what is there (Undo puts that back)" onClick={() => { if (window.confirm(`Load "${tp.name}" into the beat machine? It replaces the beat everybody is working on (Undo puts it back).`)) send({ t: 'fit', id: ID, op: 'load', tape: tp.id }); }}>Load</button>
        </li>))}</ul>
        : <p className="none">No tapes yet. Make a beat and bounce it.</p>}
      {st.undo && <p className="tip"><button onClick={() => send({ t: 'fit', id: ID, op: 'undo' })} title="Put back the beat that was in the machine before the last tape was loaded">Undo the last load</button></p>}
    </div>
  );
}

// ── the beat machine: in the room's place, the whole of it (as the arcade's and the casino's games) ──
function Full({ children }: { children: ReactNode }) {
  return createPortal(
    <div className="gr-overlay studio-full" onClick={(e) => e.stopPropagation()} onPointerDown={(e) => e.stopPropagation()} onContextMenu={(e) => e.preventDefault()}>
      <div className="gr-box studio-fullbox"><Fit>{children}</Fit></div>
    </div>,
    document.querySelector('.main-view') ?? document.body,
  );
}
/** Scales what it holds (drawn in the room's own dots) to fill the space it is given, keeping its shape, centred. */
function Fit({ children }: { children: ReactNode }) {
  const outer = useRef<HTMLDivElement>(null), inner = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState({ k: 1, w: 0, h: 0 });
  useLayoutEffect(() => {
    const o = outer.current, i = inner.current;
    if (!o || !i) return;
    const go = () => {
      const w = i.offsetWidth, h = i.offsetHeight;
      if (!w || !h || !o.clientWidth || !o.clientHeight) return;
      const k = Math.max(0.6, Math.min(o.clientWidth / w, o.clientHeight / h, 4));
      setFit((f) => (Math.abs(f.k - k) < 0.005 && f.w === w && f.h === h ? f : { k, w, h }));
    };
    const ro = new ResizeObserver(go);
    ro.observe(o); ro.observe(i); go();
    return () => ro.disconnect();
  }, []);
  return (
    <div ref={outer} className="studio-fit">
      <div className="studio-fitbox" style={{ width: fit.w * fit.k, height: fit.h * fit.k }}>
        <div ref={inner} className="studio-fitin" style={{ transform: `scale(${fit.k})` }}>{children}</div>
      </div>
    </div>
  );
}

// ── the beat machine ──
/** Steps waiting to go to the server: sent in batches, a few times a second (the server takes 120 messages in 10 s). */
const outbox = new Map<string, Map<number, number>>();
let outboxTimer = 0;
function queueStep(pat: number, tr: number, i: number, v: number) {
  const s = cur();
  if (!s) return;
  // (shown at once on my own grid; the server's patch confirms it)
  const beat = { ...s.beat, pats: s.beat.pats.map((p) => [...p]) };
  beat.pats[pat][tr] = setAt(beat.pats[pat][tr], i, v);
  useStudio.setState({ s: { ...s, beat } });
  const k = `${pat}:${tr}`;
  let m = outbox.get(k);
  if (!m) outbox.set(k, (m = new Map()));
  m.set(i, v);
  if (!outboxTimer) outboxTimer = window.setTimeout(flushSteps, 150);
}
function flushSteps() {
  outboxTimer = 0;
  for (const [k, m] of outbox) {
    const [pat, tr] = k.split(':').map(Number);
    send({ t: 'fit', id: ID, op: 'steps', pat, tr, cells: [...m] });
  }
  outbox.clear();
}
/** A control dragged (tempo, swing, a fader): shown at once, sent at most every 150 ms. */
const pending = new Map<string, () => void>();
let pendTimer = 0;
function throttled(key: string, fn: () => void) {
  pending.set(key, fn);
  if (!pendTimer) pendTimer = window.setTimeout(() => { pendTimer = 0; for (const f of pending.values()) f(); pending.clear(); }, 150);
}
function localBeat(f: (b: Beat) => void) {
  const s = cur();
  if (!s) return;
  const beat: Beat = { ...s.beat, vol: [...s.beat.vol], mute: [...s.beat.mute], chain: [...s.beat.chain], pats: s.beat.pats.map((p) => [...p]) };
  f(beat);
  useStudio.setState({ s: { ...s, beat } });
}
const setBeat = (what: 'bpm' | 'swing' | 'len' | 'key' | 'scale', v: number) => {
  const s = cur();
  if (!s) return;
  const oldMs = stepMs(s.beat.bpm), oldLen = s.beat.len;
  localBeat((b) => { (b as any)[what] = v; });
  // a new tempo or length while the machine plays: re-anchored here at once, by the server's own rule, so my beat
  // carries on from the step it is on instead of jumping until the server's patch comes back
  const n = cur();
  if (n && (what === 'bpm' || what === 'len') && n.play.on && n.play.tape === null) {
    useStudio.setState({ s: { ...n, play: reanchorPlay(n.play, now(), oldMs, oldLen, stepMs(n.beat.bpm), n.beat.len) } });
  }
  // with the change, the anchor this page has now (the server takes it if it is within a step of its own reckoning,
  // so its echo does not move this page's grid a second time, and every listener's grid is the same as mine)
  throttled(what, () => { const c = cur(); send({ t: 'fit', id: ID, op: 'set', what, v, pa: c && c.play.on && c.play.tape === null ? c.play.at : undefined }); });
};

const LW = 108;               // the track names and their controls, then the steps
const GW = 384;               // the steps' width (16 of 24, or 32 of 12)

function Machine({ st, listening }: { st: Studio; listening: boolean }) {
  const edit = useStudio((x) => x.edit);
  const pen = useStudio((x) => x.pen);
  const users = useStore((s) => s.users);
  const b = st.beat;
  const playingTape = st.play.tape !== null;
  const pos = position(st.play, playingBeat(st), now());
  const cw = GW / b.len;
  const close = () => useStudio.setState({ open: false });
  const chainCell = (i: number) => {
    const c = [...b.chain];
    if (i < c.length) {
      const v = c[i] + 1;
      if (v >= NPAT) { if (i === 0) c[0] = 0; else c.splice(i); } else c[i] = v;
    } else if (i === c.length && c.length < CHAIN_MAX) c.push(edit);
    else return;
    localBeat((bb) => { bb.chain = c; });
    send({ t: 'fit', id: ID, op: 'chain', chain: c });
  };
  const used = b.pats.map((p) => p.some((s) => s !== EMPTY));
  const who = [...editors].filter(([, at]) => performance.now() - at < 90_000).map(([id]) => id);
  const playStep = pos && !playingTape && pos.pat === edit ? pos.step : -1;
  const playPat = pos && !playingTape ? pos.pat : -1;
  const tape = playingTape ? st.tapes.find((x) => x.id === st.play.tape) : null;

  return (
    <div className="studio-machine" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()} onContextMenu={(e) => e.preventDefault()}>
      <header>
        <b className="title">BEAT MACHINE</b>
        <button className={`listen${listening ? ' on' : ''}`} title={listening ? 'Stop hearing it on this page' : 'Hear it (only you: nobody hears it until they press Listen)'} onClick={() => (listening ? stopListening() : startListening())}>{listening ? '🎧 Listening' : '🎧 Listen'}</button>
        {st.play.on && !playingTape ? <button className="stop" title="Stop the beat, for everybody (Space)" onClick={() => send({ t: 'fit', id: ID, op: 'stop' })}>■ Stop</button>
          : <button className="go" title={playingTape ? 'Back to the machine, in time' : 'Play the beat, for everybody (Space)'} onClick={() => send({ t: 'fit', id: ID, op: 'play' })}>▶ Play</button>}
        {playingTape && <span className="tapeon">Playing the tape “{tape?.name ?? '?'}” <button onClick={() => send({ t: 'fit', id: ID, op: 'stop' })} title="Stop the tape">■</button></span>}
        <label title="Tempo, in beats a minute">BPM <button onClick={() => setBeat('bpm', Math.max(BPM_MIN, b.bpm - 1))}>−</button><input type="range" min={BPM_MIN} max={BPM_MAX} value={b.bpm} onChange={(e) => setBeat('bpm', Number(e.target.value))} /><button onClick={() => setBeat('bpm', Math.min(BPM_MAX, b.bpm + 1))}>+</button><em>{b.bpm}</em></label>
        <label title="Swing: how late the off sixteenths fall (50% straight, 66% a triplet shuffle)">Swing <input type="range" min={SWING_MIN} max={SWING_MAX} value={b.swing} onChange={(e) => setBeat('swing', Number(e.target.value))} /><em>{b.swing}%</em></label>
        <span className="studio-seg" title="Sixteen steps a pattern, or thirty-two">{[16, 32].map((n) => <button key={n} className={b.len === n ? 'on' : ''} onClick={() => setBeat('len', n)}>{n}</button>)}</span>
        <label title="The key and scale: the bass and keys always play in it, so they sound right together">
          <select value={b.key} onChange={(e) => setBeat('key', Number(e.target.value))}>{KEY_NAMES.map((k, j) => <option key={k} value={j}>{k}</option>)}</select>
          <select value={b.scale} onChange={(e) => setBeat('scale', Number(e.target.value))}>{SCALES.map((s, j) => <option key={s.name} value={j}>{s.name}</option>)}</select>
        </label>
        <button className="tapesbtn" title="The tape shelf: bounce this beat to it, play or load a tape" onClick={() => useStudio.setState({ panel: 'tapes' })}>📼 Tapes</button>
        <button className="x" title="Back to the studio (Esc). The beat keeps playing" onClick={close}>✕ Back</button>
      </header>
      <div className="studio-pats">
        <span className="lab">Pattern</span>
        {PAT_NAMES.map((n, p) => <button key={n} className={`pat${edit === p ? ' on' : ''}${playPat === p ? ' studio-live' : ''}${used[p] ? ' used' : ''}`} title={`Edit pattern ${n}${playPat === p ? ' (playing now)' : ''}`} onClick={() => useStudio.setState({ edit: p })}>{n}</button>)}
        <button title={`Play pattern ${PAT_NAMES[edit]} on its own, round and round`} onClick={() => { localBeat((bb) => { bb.chain = [edit]; }); send({ t: 'fit', id: ID, op: 'chain', chain: [edit] }); }}>Loop {PAT_NAMES[edit]}</button>
        <select value="" title={`Copy pattern ${PAT_NAMES[edit]} over another`} onChange={(e) => { const to = Number(e.target.value); if (e.target.value !== '' && window.confirm(`Copy ${PAT_NAMES[edit]} over ${PAT_NAMES[to]}?`)) send({ t: 'fit', id: ID, op: 'pattern', why: 'copy', pat: edit, to }); }}>
          <option value="">Copy {PAT_NAMES[edit]} to…</option>
          {PAT_NAMES.map((n, p) => (p === edit ? null : <option key={n} value={p}>{n}</option>))}
        </select>
        <button title={`Clear every track of pattern ${PAT_NAMES[edit]}`} onClick={() => { if (window.confirm(`Clear all of pattern ${PAT_NAMES[edit]}?`)) send({ t: 'fit', id: ID, op: 'pattern', why: 'clear', pat: edit }); }}>Clear {PAT_NAMES[edit]}</button>
        <span className="lab chainlab" title="The order the patterns play in. Click a slot to change it; click the slot after the last to add one; past D it is taken off">Chain</span>
        {Array.from({ length: CHAIN_MAX }, (_, i) => {
          const v = b.chain[i];
          const live = pos && !playingTape && Math.floor(pos.n / b.len) % b.chain.length === i;
          return <button key={i} className={`chain${v === undefined ? ' studio-empty' : ''}${live ? ' studio-live' : ''}`} disabled={i > b.chain.length} title={v === undefined ? (i === b.chain.length ? `Add ${PAT_NAMES[edit]} to the chain` : '') : `Slot ${i + 1}: ${PAT_NAMES[v]} (click for the next pattern${i ? '; past D it comes off' : ''})`}
            onClick={() => chainCell(i)}>{v === undefined ? (i === b.chain.length ? '+' : '·') : PAT_NAMES[v]}</button>;
        })}
      </div>
      <div className="studio-gridwrap">
        <Grid beat={b} edit={edit} pen={pen} ver={flashVer} />
        {playStep >= 0 && <i className="studio-colhead" style={{ left: LW + playStep * cw, width: cw }} />}
      </div>
      <div className="studio-ruler" style={{ marginLeft: LW }}>
        {Array.from({ length: b.len }, (_, i) => <i key={i} style={{ width: cw }} className={i % 4 === 0 ? 'beat' : ''}>{i % 4 === 0 ? i / 4 + 1 : ''}</i>)}
        {playStep >= 0 && <b className="playhead" style={{ left: playStep * cw, width: cw }} />}
      </div>
      <footer>
        {!listening ? <span className="studio-warn">You hear nothing until you press Listen (and nobody else hears it until they do).</span>
          : <span>Click a step to set it, drag along a row to paint. Bass and keys: the note at the left goes in; the wheel (or right-click) changes a step's note. Space plays and stops.</span>}
        {who.length > 0 && <span className="studio-who">At the machine: {who.map((id) => <b key={id} style={{ color: users[id]?.color || '#ffd27a' }}>{users[id]?.name ?? 'Somebody'}</b>)}</span>}
      </footer>
      <SpaceKey />
    </div>
  );
}
function SpaceKey() {
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (e.code !== 'Space' || e.repeat || el?.closest?.('input, textarea, select, button, [contenteditable="true"]')) return;
      e.preventDefault();
      const s = cur();
      send({ t: 'fit', id: ID, op: s?.play.on && s.play.tape === null ? 'stop' : 'play' });
    };
    window.addEventListener('keydown', down);
    return () => window.removeEventListener('keydown', down);
  }, []);
  return null;
}

let painting: { pat: number; tr: number; v: number } | null = null;
window.addEventListener('pointerup', () => { painting = null; });

const Grid = memo(function Grid({ beat, edit, pen }: { beat: Beat; edit: number; pen: number[]; ver: number }) {
  const cw = GW / beat.len, pn = performance.now();
  const rows: ReactElement[] = [];
  const setCell = (tr: number, i: number, v: number) => queueStep(edit, tr, i, v);
  for (let tr = 0; tr < NT; tr++) {
    const def = TRACKS[tr], s = beat.pats[edit][tr];
    const penV = tr === BASS ? pen[0] : tr === LEAD ? pen[1] : 1;
    const cells: ReactElement[] = [];
    for (let i = 0; i < beat.len; i++) {
      const v = valAt(s, i), f = flashes.get(`${edit}:${tr}:${i}`);
      const fl = f && pn - f.at < 900 ? f : null;
      const midi = v && def.pitched ? midiOf(tr, v, beat.key, beat.scale) : 0;
      cells.push(
        <i key={i} className={`studio-cell${v ? ' on' : ''}${i % 4 === 0 ? ' beat' : ''}${Math.floor(i / 4) % 2 ? ' odd' : ''}`}
          style={{ width: cw - 1, '--tc': def.color, '--h': def.pitched && v ? (v - 1) / (MAX_NOTE - 1) : 1 } as CSSProperties}
          title={def.pitched && v ? `${def.name}, step ${i + 1}: ${noteName(midi)} (wheel or right-click to change)` : `${def.name}, step ${i + 1}`}
          onPointerDown={(e) => {
            e.preventDefault(); e.stopPropagation();
            if (e.button === 2) {                                   // right-click: a pitched step up a note (with Shift, down); a drum off
              if (!def.pitched) { painting = { pat: edit, tr, v: 0 }; setCell(tr, i, 0); return; }
              if (!v) return;
              setCell(tr, i, Math.max(1, Math.min(MAX_NOTE, v + (e.shiftKey ? -1 : 1))));
              return;
            }
            const nv = def.pitched ? (v === penV ? 0 : penV) : v ? 0 : 1;
            painting = { pat: edit, tr, v: nv };
            setCell(tr, i, nv);
            if (nv && def.pitched) preview(tr, nv, beat);
          }}
          onPointerEnter={() => { if (painting && painting.pat === edit && painting.tr === tr && valAt(cur()?.beat.pats[edit][tr] ?? EMPTY, i) !== painting.v) setCell(tr, i, painting.v); }}
          onWheel={(e) => { if (!def.pitched || !v) return; e.stopPropagation(); setCell(tr, i, Math.max(1, Math.min(MAX_NOTE, v + (e.deltaY < 0 ? 1 : -1)))); }}>
          {def.pitched && v ? <em>{noteName(midi).replace(/\d+$/, '')}</em> : null}
          {fl && <u key={fl.at} style={{ '--fc': fl.col } as CSSProperties} />}
        </i>,
      );
    }
    rows.push(
      <div key={tr} className={`studio-row${def.pitched ? ' pitched' : ''}${beat.mute[tr] ? ' studio-muted' : ''}`}>
        <span className="studio-ctl" style={{ width: LW }}>
        <span className="studio-name" style={{ color: def.color }} title={def.name}>{def.name}</span>
        {def.pitched && <span className="penv" title={`The note a click puts in (${def.name}): click to go up, right-click to go down`}
          onClick={() => useStudio.setState((x) => { const p = [...x.pen]; p[tr === BASS ? 0 : 1] = Math.min(MAX_NOTE, penV + 1); return { pen: p }; })}
          onContextMenu={(e) => { e.preventDefault(); useStudio.setState((x) => { const p = [...x.pen]; p[tr === BASS ? 0 : 1] = Math.max(1, penV - 1); return { pen: p }; }); }}>
          {noteName(midiOf(tr, penV, beat.key, beat.scale))}</span>}
        <button className={`m${beat.mute[tr] ? ' on' : ''}`} title={beat.mute[tr] ? 'Unmute' : 'Mute this track'} onClick={() => { localBeat((bb) => { bb.mute[tr] = !bb.mute[tr]; }); send({ t: 'fit', id: ID, op: 'mute', tr, v: !beat.mute[tr] }); }}>M</button>
        <input className="tvol" type="range" min={0} max={100} value={beat.vol[tr]} title={`${def.name} volume: ${beat.vol[tr]}`}
          onChange={(e) => { const v = Number(e.target.value); localBeat((bb) => { bb.vol[tr] = v; }); throttled(`vol${tr}`, () => send({ t: 'fit', id: ID, op: 'vol', tr, v })); }} />
        <button className="r" title={`Make up a new ${def.name.toLowerCase()} part for pattern ${PAT_NAMES[edit]}`} onClick={() => send({ t: 'fit', id: ID, op: 'track', why: 'rand', pat: edit, tr })}>🎲</button>
        <button className="c" title={`Clear the ${def.name.toLowerCase()} in pattern ${PAT_NAMES[edit]}`} onClick={() => send({ t: 'fit', id: ID, op: 'track', why: 'clear', pat: edit, tr })}>✕</button>
        </span>
        <span className="studio-steps">{cells}</span>
      </div>,
    );
  }
  return <div className="studio-grid" style={{ '--lw': `${LW}px` } as CSSProperties}>{rows}</div>;
});

/** A note put in, heard at once (if listening). */
function preview(tr: number, v: number, beat: Beat) {
  if (!ac || !useStudio.getState().listening || cur()?.play.on) return;
  note(tr, midiOf(tr, v, beat.key, beat.scale), ac.currentTime + 0.01, 0.25, true);
}
