// Bowling on the page (server/basement/bowling.ts keeps the turns and the scores; bowling.ts is the physics and the
// scoring). In the room: the pins standing on the lane, the ball rolling down it, and the scores on the monitor over it.
// Click the lane to open it large, seen from behind the bowler, with a camera on the pins in the corner.
//
// Throwing, on your turn, as a bowler does: pick where to stand (← →, or drag on the approach), the board to roll over
// at the arrows (A D, or click on the lane: a marker sits on that board, and the line is drawn only as far as it), and
// how much hook (W S, or the buttons: straight to full, breaking left or right). Then the swing: Space (or Bowl, or a
// click) starts the backswing, which climbs at an even pace: press again to stop it (higher is faster; let it run to the
// top and it goes flat out, which is the wildest). It swings down as a pendulum, quicker the higher it went, and the
// third press lets the ball go: right at the bottom is on time; early pulls the line left, late pushes it right, and off
// time either way some of the hook is lost. Nothing waits at a good value, and nothing shows where the ball will go.
// Your hand is never quite steady: the server adds a little to everything. Your line is kept for the next ball.
//
// Watching: while someone lines up, where they stand, aim and how much hook come through the server (op 'aim') and
// their ball and marker are drawn; their swing is not shown. Once the ball is well down the lane the camera follows it
// in, the pin camera in the corner shows the deck, and the pins tip, slide, spin and drop into the pit as they did on
// the server. The sounds (the ball's roll, the crash, the pins, the gutter) are made here at the soundboard's volume,
// only with the lane open in front of you.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, PointerEvent as ReactPointerEvent } from 'react';
import { createPortal } from 'react-dom';
import { create } from 'zustand';
import { hooks, send, soundGain, useStore } from '../store';
import { hush, onLeavingRoom, out, useWatching } from './sound';
import { personColor } from '../sprites';
import {
  ARROWS_Y, BALL_R, bestLeft, boardOf, boardX, DECK_END, downswing, FRAME_BALL, FRAME_PIN, GUTTER, LANE_HALF, markBalls, marks,
  PIN_HALF, PIN_Y, PINS, scores, STAND_MAX, SWING, swingTop,
} from './bowling';
import type { FitProps } from './index';
import { gameSpots, useGameSpot } from './spots';
import { pageRect } from '../device';

const ID = 'bowling';
type Bowl = { players: string[]; rolls: number[][]; turn: number; frame: number; ball: number; standing: boolean[]; on: boolean; over: boolean; busyUntil: number; last: string; splits?: number[][] };

/** A roll being shown, and what was read from its frames: when the ball first meets a pin, when it is well down the
 *  lane (the camera follows it in from then), when and where each pin starts to fall, and how the ball has turned by
 *  each frame (three finger holes and two dark swirls on it, as unit vectors). */
type Shown = { who: string; frames: number[][]; ms: number; t0: number; after: Bowl; contact: number; pass: number; falls: ({ t: number } | null)[]; downs: number; spin: V3[][] };
type V3 = [number, number, number];
type Watch = { who: string; x: number; aim: number; hook: number; at: number };
/** My line, kept from ball to ball (boards: 1 on the right, 20 the middle, 39 the left) and my hook. */
type Line = { stand: number; target: number; hook: number };
const useLocal = create<{ roll: Shown | null; open: boolean; watch: Watch | null; line: Line; flash: { text: string; until: number } | null }>()(() => ({
  roll: null, open: false, watch: null, line: { stand: 20, target: 20, hook: 0 }, flash: null,
}));
/** Opens it large (or shuts it), from outside the room (Play Games' Game Room tab). It shows once the room is the game room. */
export const setOpen = (open: boolean) => useLocal.setState({ open });
// closing it (or being taken out of the room) silences the roll still playing
useLocal.subscribe((s, p) => { if (p.open && !s.open) hush(ID); });
onLeavingRoom(() => useLocal.setState({ open: false }));

const PIN0 = FRAME_BALL;                              // (where the pins start in a frame, and each one's width)
const pinAt = (f: number[], i: number) => PIN0 + i * FRAME_PIN;

// ── the ball's turning: its marks rotated frame by frame by the way its surface moves ──
/** The ball's marks as it leaves the hand: the thumb and two fingers on top, a little towards me, and two swirls. */
const MARKS0: V3[] = ([[0, -0.32, 0.95], [-0.2, -0.62, 0.76], [0.2, -0.62, 0.76], [0.85, 0.2, -0.45], [-0.6, -0.55, -0.55]] as V3[]).map(norm);
function norm(v: V3): V3 { const l = Math.hypot(...v) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }
/** v turned `a` radians about the unit axis k. */
function turn(v: V3, k: V3, a: number): V3 {
  const c = Math.cos(a), s = Math.sin(a), d = k[0] * v[0] + k[1] * v[1] + k[2] * v[2];
  const x: V3 = [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]];
  return [v[0] * c + x[0] * s + k[0] * d * (1 - c), v[1] * c + x[1] * s + k[1] * d * (1 - c), v[2] * c + x[2] * s + k[2] * d * (1 - c)];
}
/** The marks turned by a surface moving at (ux, uy) for `sec`: a ball rolling away turns its top away from me. */
function spun(m: V3[], ux: number, uy: number, sec: number): V3[] {
  const w = Math.hypot(ux, uy) / BALL_R;
  if (w < 1e-3) return m;
  const k: V3 = [-uy / (w * BALL_R), ux / (w * BALL_R), 0];
  return m.map((v) => turn(v, k, w * sec));
}

function readRoll(frames: number[][], ms: number) {
  let contact = -1, pass = -1;
  const falls: Shown['falls'] = PINS.map(() => null), spin: V3[][] = [MARKS0];
  for (let k = 1; k < frames.length; k++) {
    const a = frames[k - 1], c = frames[k];
    if (pass < 0 && c[1] > 450 && c[0] > -900) pass = k * ms;
    spin.push(a[0] < -900 ? spin[k - 1] : spun(spin[k - 1], a[2], a[3], ms / 1000));
    for (let i = 0; i < 10; i++) {
      const o = pinAt(c, i), moved = Math.hypot(c[o] - a[o], c[o + 1] - a[o + 1]);
      if (contact < 0 && c[o + 4] !== 2 && moved > 0.05) contact = (k - 1) * ms;
      if (!falls[i] && c[o + 4] === 1) falls[i] = { t: k * ms };
    }
  }
  const end = frames[frames.length - 1] ?? [];
  return { contact, pass, falls, spin, downs: PINS.filter((_, i) => end[pinAt(end, i) + 4] === 1).length };
}

// -- sound: made up on the spot (filtered noise and short tones), quiet, at the soundboard's volume --
let actx: AudioContext | null = null, noise: AudioBuffer | null = null;
function audio() {
  const s = useStore.getState();
  const vol = s.voice.deafened ? 0 : soundGain(s.prefs.soundVol);
  if (!vol || !useLocal.getState().open || document.hidden) return null;     // (only with the lane open in front of me; hidden: the app is in the tray, silent)
  try {
    actx ??= new AudioContext();
    void actx.resume().catch(() => {});
    const c = actx as AudioContext & { setSinkId?: (id: string) => Promise<void>; sinkId?: string };
    if (c.setSinkId && (c.sinkId ?? '') !== s.prefs.outId) c.setSinkId(s.prefs.outId).catch(() => {});
    if (!noise) {
      noise = actx.createBuffer(1, actx.sampleRate, actx.sampleRate);
      const d = noise.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    return { a: actx, vol: vol * 0.5 };
  } catch { return null; }
}
function burst(a: AudioContext, at: number, dur: number, type: BiquadFilterType, freq: number, q: number, gain: number) {
  const src = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain();
  src.buffer = noise; f.type = type; f.frequency.value = freq; f.Q.value = q;
  g.gain.setValueAtTime(Math.max(0.0001, gain), at); g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  src.connect(f).connect(g).connect(out(a, ID));
  src.start(at, Math.random() * 0.5); src.stop(at + dur + 0.02);
  src.onended = () => g.disconnect();
}
function tone(a: AudioContext, at: number, f0: number, f1: number, dur: number, gain: number) {
  const o = a.createOscillator(), g = a.createGain();
  o.frequency.setValueAtTime(f0, at); o.frequency.exponentialRampToValueAtTime(f1, at + dur);
  g.gain.setValueAtTime(Math.max(0.0001, gain), at); g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
  o.connect(g).connect(out(a, ID)); o.start(at); o.stop(at + dur + 0.02);
  o.onended = () => g.disconnect();
}
/** The whole roll's sound, laid out at once: the ball's rumble (its pitch following its pace, a rattle in the gutter),
 *  the crash when it meets the pins (bigger the more go down), and a knock for each pin as it falls. */
function soundRoll(r: Shown) {
  const au = audio();
  if (!au) return;
  const { a, vol } = au, t0 = a.currentTime + 0.02;
  const src = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain();
  src.buffer = noise; src.loop = true; f.type = 'lowpass'; f.Q.value = 4; f.frequency.value = 160;
  g.gain.setValueAtTime(0.0001, t0);
  let last = t0;
  for (let k = 1; k < r.frames.length; k++) {
    const p = r.frames[k - 1], c = r.frames[k], at = t0 + (k * r.ms) / 1000;
    if (c[0] < -900 || p[0] < -900) { g.gain.linearRampToValueAtTime(0.0001, at); last = at; break; }
    const v = (Math.hypot(c[0] - p[0], c[1] - p[1]) / r.ms) * 1000, gutter = Math.abs(c[0]) > LANE_HALF;
    f.frequency.linearRampToValueAtTime(gutter ? 520 + (k % 2) * 260 : 70 + v * 0.45, at);
    g.gain.linearRampToValueAtTime(0.0001 + vol * (gutter ? 0.5 + (k % 2) * 0.35 : 0.9) * Math.min(1, v / 300) * Math.min(1, k / 6), at);
    last = at;
  }
  g.gain.linearRampToValueAtTime(0.0001, last + 0.15);
  src.connect(f).connect(g).connect(out(a, ID)); src.start(t0); src.stop(last + 0.3);
  src.onended = () => g.disconnect();
  if (r.contact >= 0) {
    const at = t0 + r.contact / 1000, k = 0.35 + 0.65 * (r.downs / 10);
    for (let i = 0; i < 3 + r.downs; i++) burst(a, at + i * 0.018 + Math.random() * 0.02, 0.06 + Math.random() * 0.08, 'bandpass', 900 + Math.random() * 2400, 2.5, vol * 1.1 * k * (1 - i * 0.05));
    burst(a, at, 0.18 * k + 0.05, 'lowpass', 400, 1, vol * 1.2 * k); tone(a, at, 150, 70, 0.16, vol * 0.5 * k);
  }
  for (const fl of r.falls) if (fl && fl.t > r.contact + 30) { const at = t0 + fl.t / 1000 + Math.random() * 0.03; burst(a, at, 0.035, 'bandpass', 2200 + Math.random() * 1400, 6, vol * 0.45); tone(a, at, 900 + Math.random() * 300, 600, 0.03, vol * 0.12); }
}

let listening = false;
function listen() {
  if (listening) return;
  listening = true;
  hooks.fit.push((d) => {
    if (d.id !== ID) return;
    if (d.op === 'aim') {                                                // (someone lining up: drawn for everybody else)
      if (d.who !== useStore.getState().me?.id) useLocal.setState({ watch: { who: String(d.who), x: Number(d.x) || 0, aim: Number(d.aim) || 0, hook: Number(d.hook) || 0, at: performance.now() } });
      return;
    }
    if (d.op !== 'roll') return;
    const frames = d.frames as number[][], ms = Number(d.ms) || 33;
    const roll: Shown = { who: String(d.who), frames, ms, t0: performance.now(), after: d.after as Bowl, ...readRoll(frames, ms) };
    useLocal.setState({ roll, watch: null });
    soundRoll(roll);
    window.setTimeout(() => {
      if (useLocal.getState().roll !== roll) return;
      // the word for it, on the monitor over the lane for a few seconds (and on the big screen)
      const last = roll.after.last ?? '', word = /STRIKE/.test(last) ? 'STRIKE!' : /spare/.test(last) ? 'SPARE' : /split/.test(last) ? 'SPLIT' : /gutter/.test(last) ? 'GUTTER' : '';
      useLocal.setState({ roll: null, flash: word ? { text: word, until: performance.now() + 3200 } : null });
      useStore.setState((s) => ({ fits: { ...s.fits, [ID]: roll.after } }));
    }, roll.frames.length * roll.ms + 900);                               // (a moment to see what is left standing)
  });
}
const useBowl = () => useStore((s) => s.fits[ID] as Bowl | null | undefined);
const user = (id: string) => useStore.getState().users[id];
const nameOf = (id: string) => user(id)?.name ?? 'Somebody';
const colorOf = (id: string) => { const u = user(id); return u ? personColor(u) : '#c84848'; };

// ── colours ──
function rgbOf(c: string): [number, number, number] {
  const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c.trim());
  if (!m) return [200, 72, 72];
  const h = m[1].length === 3 ? m[1].split('').map((ch) => ch + ch).join('') : m[1];
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}
const mix = (c: string, d: string, t: number, a = 1) => { const p = rgbOf(c), q = rgbOf(d); return `rgba(${p.map((v, i) => Math.round(v + (q[i] - v) * t)).join(',')},${a})`; };

/** A pin just now: where (its middle), the way it leans and how far over (0 standing, 1 flat), its state (0 standing,
 *  1 down, 2 not there), and `fade`/`sink` as it drops into the pit or lies in the gutter. */
type PinNow = { x: number; y: number; th: number; tilt: number; st: number; fade: number; sink: number };
type BallNow = { x: number; y: number; m: V3[]; gutter: boolean } | null;
const angLerp = (a: number, b: number, u: number) => { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return a + d * u; };
/** The ball and the pins just now (the ball null when it is not on the lane). */
function sceneNow(b: Bowl | null | undefined, t: number): { ball: BallNow; pins: PinNow[]; who: string } {
  const r = useLocal.getState().roll;
  if (r) {
    const el = t - r.t0, f = Math.min(r.frames.length - 1, Math.max(0, el / r.ms)), k = Math.floor(f), u = f - k;
    const a = r.frames[k], c = r.frames[Math.min(k + 1, r.frames.length - 1)];
    const lerp = (i: number) => a[i] + (c[i] - a[i]) * u;
    const ball: BallNow = a[0] < -900 || c[0] < -900 ? null : { x: lerp(0), y: lerp(1), m: spun(r.spin[k] ?? MARKS0, a[2], a[3], (u * r.ms) / 1000), gutter: Math.abs(a[0]) > LANE_HALF };
    const pins = PINS.map((_, i): PinNow => {
      const o = pinAt(a, i), x = lerp(o), y = lerp(o + 1), st = a[o + 4];
      const gutter = st === 1 && Math.abs(x) > LANE_HALF + 0.5;
      return { x, y, th: angLerp(a[o + 2], c[o + 2], u), tilt: lerp(o + 3), st, fade: Math.max(0, Math.min(1, 1 - (y - DECK_END) / 9)), sink: gutter ? 2.6 : Math.max(0, y - DECK_END) * 0.9 };
    });
    return { ball, pins, who: r.who };
  }
  const standing = b?.standing ?? Array(10).fill(true);
  return { ball: null, pins: PINS.map(([x, y], i) => ({ x, y, th: 0, tilt: 0, st: standing[i] ? 0 : 2, fade: 1, sink: 0 })), who: '' };
}

/** Every frame; or, given `busy`, only while that says something is moving (and once more whenever the game or a roll
 *  changes): the lane in the room sits still between rolls, and must not keep the page drawing every frame meanwhile. */
function useTicker(draw: (t: number) => void, deps: unknown[], busy?: () => boolean) {
  useEffect(() => {
    let raf = 0;
    const go = (t: number) => { raf = 0; draw(t); if (!busy || busy()) raf = requestAnimationFrame(go); };
    raf = requestAnimationFrame(go);
    const off = busy ? useLocal.subscribe(() => { if (!raf) raf = requestAnimationFrame(go); }) : undefined;
    return () => { cancelAnimationFrame(raf); off?.(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
}

// ───────────────────────── in the room ─────────────────────────

/** The lane in the game room, running up the room: its edges, the end of the pin deck (top) and the foul line. */
type LaneBox = { x0: number; x1: number; top: number; foul: number; gutter: number };

/** The pins and the ball drawn over the room's lane (the lane itself is the room's picture), seen from above: each pin
 *  a little shaded top with its red neck ring and a shadow towards the bowler (the deck's lights are in front of it), a
 *  fallen one lying the way it fell; the ball shaded, its finger holes turning as it rolls. */
function MiniLane({ lane }: { lane: LaneBox }) {
  const b = useBowl();
  const ref = useRef<HTMLCanvasElement>(null);
  const S = 4, w = lane.x1 - lane.x0 + lane.gutter * 2 + 1, h = lane.foul - lane.top + 1;
  const last = useRef<{ c: CanvasRenderingContext2D | null; key: string }>({ c: null, key: '' });
  useTicker((t) => {
    const c = ref.current?.getContext('2d');
    if (!c) return;
    const sc = sceneNow(b, t);
    // drawn again only when something on it has moved (with nobody bowling, the lane is left as it is, not redrawn
    // sixty times a second while it sits in the room)
    const key = `${w},${h}|${sc.pins.map((p) => `${p.x.toFixed(2)},${p.y.toFixed(2)},${p.st},${p.tilt.toFixed(2)},${p.fade.toFixed(2)}`).join(' ')}|${sc.ball ? `${sc.ball.x.toFixed(2)},${sc.ball.y.toFixed(1)},${sc.who}` : ''}`;
    if (last.current.c === c && last.current.key === key) return;
    last.current = { c, key };
    c.clearRect(0, 0, w * S, h * S);
    const kx = ((lane.x1 - lane.x0) * S) / (2 * LANE_HALF), ky = ((lane.foul - lane.top) * S) / DECK_END;
    const X = (x: number) => (lane.gutter + (lane.x1 - lane.x0) / 2) * S + x * kx;
    const Y = (y: number) => h * S - y * ky;
    // the deck's light, warm on the boards round the pins
    const gl = c.createRadialGradient(X(0), Y(PIN_Y + 12), 2, X(0), Y(PIN_Y + 12), 70);
    gl.addColorStop(0, 'rgba(255,240,205,0.22)'); gl.addColorStop(1, 'rgba(255,240,205,0)');
    c.fillStyle = gl; c.fillRect(0, 0, w * S, Y(PIN_Y - 60));
    for (const p of [...sc.pins].sort((m, n) => m.y - n.y).reverse()) {
      if (p.st === 2 || p.fade <= 0) continue;
      const px = X(p.x), py = Y(p.y);
      c.globalAlpha = p.fade;
      if (p.st === 1 && p.tilt > 0.35) {                                     // lying: a little pin on its side
        const dx = Math.cos(p.th) * PIN_HALF * kx, dy = -Math.sin(p.th) * PIN_HALF * ky, k = Math.min(1, p.tilt);
        c.lineCap = 'round';
        c.strokeStyle = 'rgba(20,10,30,0.35)'; c.lineWidth = 7; c.beginPath(); c.moveTo(px - dx * k + 1.5, py - dy * k + 2.5); c.lineTo(px + dx * k + 1.5, py + dy * k + 2.5); c.stroke();
        c.strokeStyle = '#8a8476'; c.lineWidth = 6.5; c.beginPath(); c.moveTo(px - dx * k, py - dy * k); c.lineTo(px + dx * k, py + dy * k); c.stroke();
        c.strokeStyle = '#f6f3ec'; c.lineWidth = 4.5; c.beginPath(); c.moveTo(px - dx * k, py - dy * k - 0.6); c.lineTo(px + dx * k, py + dy * k - 0.6); c.stroke();
        c.fillStyle = '#d43030'; c.beginPath(); c.arc(px + dx * k * 0.45, py + dy * k * 0.45 - 0.5, 1.8, 0, Math.PI * 2); c.fill();
        continue;
      }
      // standing (or still going over: leaning off its spot)
      const lx = Math.cos(p.th) * p.tilt * 6, ly = -Math.sin(p.th) * p.tilt * 3;
      c.fillStyle = 'rgba(20,10,30,0.32)'; c.beginPath(); c.ellipse(px + 1, py + 4.5, 6.5, 3.2, 0, 0, Math.PI * 2); c.fill();
      const g = c.createRadialGradient(px + lx - 2, py + ly - 2.5, 0.5, px + lx, py + ly, 6.8);
      g.addColorStop(0, '#ffffff'); g.addColorStop(0.55, '#ece7dc'); g.addColorStop(1, '#a8a090');
      c.fillStyle = g; c.beginPath(); c.arc(px + lx, py + ly, 6.2, 0, Math.PI * 2); c.fill();
      c.lineWidth = 1.2; c.strokeStyle = 'rgba(50,34,24,0.65)'; c.stroke();
      c.strokeStyle = '#d43030'; c.lineWidth = 1.4; c.beginPath(); c.arc(px + lx * 1.5, py + ly * 1.5, 3, 0, Math.PI * 2); c.stroke();
      c.fillStyle = '#ffffff'; c.beginPath(); c.arc(px + lx * 2 - 0.6, py + ly * 2 - 0.8, 1.5, 0, Math.PI * 2); c.fill();
    }
    c.globalAlpha = 1;
    if (sc.ball && sc.ball.y < DECK_END + 8) {
      const bx = X(sc.ball.x), by = Y(sc.ball.y), R = 8.5, col = colorOf(sc.who);
      c.fillStyle = 'rgba(20,10,30,0.35)'; c.beginPath(); c.ellipse(bx + 1.5, by + 5, R, R * 0.5, 0, 0, Math.PI * 2); c.fill();
      const g = c.createRadialGradient(bx - 3, by - 3.5, 1, bx, by, R + 1);
      g.addColorStop(0, mix(col, '#ffffff', 0.55)); g.addColorStop(0.5, col); g.addColorStop(1, mix(col, '#000000', 0.6));
      c.fillStyle = g; c.beginPath(); c.arc(bx, by, R, 0, Math.PI * 2); c.fill();
      c.lineWidth = 1.5; c.strokeStyle = 'rgba(0,0,0,0.75)'; c.stroke();
      // the holes, as they come round on top (seen from above: the ball's z towards me)
      c.fillStyle = 'rgba(0,0,0,0.75)';
      for (const m of sc.ball.m.slice(0, 3)) if (m[2] > 0.1) { c.beginPath(); c.arc(bx + m[0] * R * 0.85, by - m[1] * R * 0.85, 1.4, 0, Math.PI * 2); c.fill(); }
      c.fillStyle = 'rgba(255,255,255,0.6)'; c.beginPath(); c.arc(bx - 3, by - 3.5, 2, 0, Math.PI * 2); c.fill();
    }
  }, [b], () => !!useLocal.getState().roll);
  return <canvas ref={ref} className="gr-mini" width={w * S} height={h * S} style={{ left: lane.x0 - lane.gutter, top: lane.top, width: w, height: h, zIndex: lane.foul + 1 }} />;
}

/** The monitor hanging over the lane: up to two bowlers and their totals, and for a moment after a ball its word for it. */
function Scoreboard({ at }: { at: number[] }) {
  const b = useBowl();
  const flash = useLocal((s) => s.flash);
  const [, tick] = useState(0);
  useEffect(() => { if (!flash) return; const id = window.setTimeout(() => tick((n) => n + 1), Math.max(0, flash.until - performance.now()) + 20); return () => window.clearTimeout(id); }, [flash]);
  const word = flash && flash.until > performance.now() ? flash.text : '';
  return (
    <div className="bw-board" style={{ left: at[0], top: at[1], width: at[2], height: at[3] }}>
      {word ? <em className={word === 'STRIKE!' ? 'x' : ''}>{word}</em> : !b?.players.length ? <span>LANE 1</span> : b.players.slice(0, 2).map((id, k) => {
        const s = scores(b.rolls[k] ?? []), tot = [...s].reverse().find((v) => v !== null) ?? 0;
        return <div key={id} className={b.on && b.turn === k ? 'up' : ''}><span>{nameOf(id).slice(0, 6)}</span><b>{tot}</b></div>;
      })}
    </div>
  );
}

/** The bowling lane, drawn in the game room: its pins and the ball on it, and a click to open it large. */
export function BowlingRoom({ layout, mini }: { layout: FitProps['layout']; mini: boolean }) {
  listen();
  const lane = layout.things.bowl as LaneBox;
  const open = useLocal((s) => s.open);
  const b = useBowl(), me = useStore((s) => s.me?.id ?? '');
  // (./spots) whoever's turn it is walks up onto the approach and faces the pins; the other bowlers sit on the bench
  // behind it (then stand by it); whoever has the lane open only to watch stands off to the side
  const live = !!b?.on && !b.over, up = live && b!.players[b!.turn] === me, playing = !!b?.players.includes(me);
  const S = gameSpots(layout, 'bowling');
  useGameSpot(layout, mini, playing && (live || open) ? (up ? 'bowl-go' : 'bowl-wait') : open ? 'bowl-watch' : null, up ? S.go : playing ? S.wait : S.watch);
  return (
    <>
      <MiniLane lane={lane} />
      {layout.things.scoreboard && <Scoreboard at={layout.things.scoreboard as number[]} />}
      <i className="gr-hot" title="The bowling lane: click to bowl or watch" style={{ left: lane.x0 - lane.gutter, top: lane.top - 60, width: lane.x1 - lane.x0 + lane.gutter * 2, height: lane.foul - lane.top + 60, zIndex: 3 }}
        onClick={(e) => { e.stopPropagation(); if (!mini) useLocal.setState({ open: true }); }} />
      {open && !mini && createPortal(<Overlay />, document.querySelector('.main-view') ?? document.body)}
    </>
  );
}

// ───────────────────────── large ─────────────────────────

type View = { y: number; h: number; F: number; cx: number; hor: number };
const project = (cam: View, x: number, y: number, z: number) => { const D = y - cam.y; return { x: cam.cx + (x * cam.F) / D, y: cam.hor + ((cam.h - z) * cam.F) / D, s: cam.F / D, D }; };

// The lane is painted once, from above, onto a long picture (boards, grain, the oil's sheen, the dots and arrows, the
// gutters and the capping, the approach and the deck), and drawn each frame a row of the screen at a time: with the
// camera level, each row of the screen is one distance down the lane.
const CAP = 9, TX_HALF = LANE_HALF + GUTTER + CAP, TX_Y0 = -220, TX_Y1 = DECK_END + 36, PPX = 8, PPY = 2;
let laneTex: { hi: HTMLCanvasElement; lo: HTMLCanvasElement } | null = null;
/** A small fixed random: the same grain every time. */
function seeded(n: number) { let s = n >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function paintLane() {
  const tw = Math.round(2 * TX_HALF * PPX), th = Math.round((TX_Y1 - TX_Y0) * PPY);
  const hi = document.createElement('canvas'); hi.width = tw; hi.height = th;
  const c = hi.getContext('2d')!, rnd = seeded(7);
  const X = (x: number) => (x + TX_HALF) * PPX, Y = (y: number) => (y - TX_Y0) * PPY;
  // the capping either side: dark, with a neon strip down it (the room's cyan)
  for (const side of [-1, 1]) {
    const x0 = X(side < 0 ? -TX_HALF : LANE_HALF + GUTTER), x1 = X(side < 0 ? -LANE_HALF - GUTTER : TX_HALF);
    const g = c.createLinearGradient(x0, 0, x1, 0);
    g.addColorStop(0, '#1c1730'); g.addColorStop(0.5, '#2c2546'); g.addColorStop(1, '#1c1730');
    c.fillStyle = g; c.fillRect(x0, 0, x1 - x0, th);                                  // (all the way back, beside the approach too)
    const nx = X(side * (LANE_HALF + GUTTER + CAP / 2));
    c.fillStyle = 'rgba(79,224,255,0.25)'; c.fillRect(nx - 9, 0, 18, th);
    c.fillStyle = '#4fe0ff'; c.fillRect(nx - 3, 0, 6, th);
    c.fillStyle = '#c8f8ff'; c.fillRect(nx - 1, 0, 2, th);
    c.fillStyle = 'rgba(255,255,255,0.12)'; c.fillRect(side < 0 ? x1 - 3 : x0, 0, 3, th);        // (the capping's lit edge)
  }
  // the gutters: a channel, lit along its lips and dark down the middle
  for (const side of [-1, 1]) {
    const a = X(side * LANE_HALF), z = X(side * (LANE_HALF + GUTTER));
    const g = c.createLinearGradient(a, 0, z, 0);
    g.addColorStop(0, '#a4aabb'); g.addColorStop(0.08, '#6a7084'); g.addColorStop(0.5, '#262a38'); g.addColorStop(0.9, '#555b6e'); g.addColorStop(1, '#8a90a2');
    c.fillStyle = g; c.fillRect(Math.min(a, z), Y(0), Math.abs(z - a), Y(DECK_END + 4) - Y(0));
    for (let k = 0; k < 40; k++) { c.fillStyle = `rgba(255,255,255,${0.03 + rnd() * 0.04})`; const gx = Math.min(a, z) + rnd() * Math.abs(z - a); c.fillRect(gx, Y(0), 1, Y(DECK_END) - Y(0)); }
  }
  // the boards: maple at the heads (the first 16 feet) and on the deck, pine between, each a shade of its own
  const MAPLE = ['#ecca90', '#e6c286', '#f0d29c', '#e2bc80'], PINE = ['#dca464', '#d49c5c', '#e2ac6c', '#cf9656'];
  const HEADS = 192, DECK = PIN_Y - 36;
  for (let k = 0; k < 39; k++) {
    const x0 = X(LANE_HALF - (k + 1) * (2 * LANE_HALF / 39)), x1 = X(LANE_HALF - k * (2 * LANE_HALF / 39));
    const tone = rnd();
    c.fillStyle = MAPLE[Math.floor(tone * 4)]; c.fillRect(x0, Y(0), x1 - x0, Y(HEADS) - Y(0));
    c.fillStyle = PINE[Math.floor(rnd() * 4)]; c.fillRect(x0, Y(HEADS), x1 - x0, Y(DECK) - Y(HEADS));
    c.fillStyle = MAPLE[Math.floor(rnd() * 4)]; c.fillRect(x0, Y(DECK), x1 - x0, Y(DECK_END) - Y(DECK));
    // the grain: long thin streaks, wandering a little, darker in the pine
    for (let gr = 0; gr < 7; gr++) {
      const gx = x0 + 1 + rnd() * (x1 - x0 - 2), dark = rnd() * 0.12 + 0.05;
      c.strokeStyle = `rgba(110,62,20,${dark})`; c.lineWidth = rnd() < 0.3 ? 1.6 : 0.8;
      c.beginPath(); c.moveTo(gx, Y(0));
      for (let y = 0; y <= DECK_END; y += 18) c.lineTo(gx + Math.sin(y / (40 + gr * 9) + k) * 1.4, Y(y));
      c.stroke();
    }
    // knots and board ends, here and there in the pine
    for (let n = 0; n < 3; n++) { const ky = HEADS + 20 + rnd() * (DECK - HEADS - 40); c.fillStyle = 'rgba(100,54,18,0.18)'; c.beginPath(); c.ellipse((x0 + x1) / 2 + (rnd() - 0.5) * 4, Y(ky), 2.2, 6, 0, 0, Math.PI * 2); c.fill(); }
    const end = HEADS + 60 + rnd() * 300; c.fillStyle = 'rgba(80,40,10,0.35)'; c.fillRect(x0, Y(end), x1 - x0, 1.2);
    c.fillStyle = 'rgba(70,36,10,0.35)'; c.fillRect(x0, Y(0), 1, Y(DECK_END) - Y(0));               // (the seam between boards)
  }
  // where the maple heads meet the pine: a dovetail, the boards' ends in a zigzag
  c.fillStyle = 'rgba(80,40,10,0.45)';
  for (let k = 0; k < 39; k++) { const x0 = X(LANE_HALF - (k + 1) * (2 * LANE_HALF / 39)); c.fillRect(x0, Y(HEADS + (k % 2 ? 6 : -6)), (2 * LANE_HALF / 39) * PPX, 1.4); }
  // the approach, behind the foul line: wider, paler, its own boards, and the two rows of dots at 12 and 15 feet
  // (centred: gutter edge to gutter edge, 56 boards of about the lane's width each)
  const AW = (2 * (LANE_HALF + GUTTER)) / 56;
  for (let k = 0; k < 56; k++) {
    const x0 = X(LANE_HALF + GUTTER - (k + 1) * AW), x1 = X(LANE_HALF + GUTTER - k * AW);
    c.fillStyle = mix(MAPLE[Math.floor(rnd() * 4)], '#fff4dc', 0.3); c.fillRect(x0, Y(TX_Y0), x1 - x0, Y(0) - Y(TX_Y0));
    c.fillStyle = 'rgba(90,50,20,0.22)'; c.fillRect(x0, Y(TX_Y0), 1, Y(0) - Y(TX_Y0));
    c.strokeStyle = 'rgba(120,70,30,0.08)'; c.lineWidth = 0.8; c.beginPath(); c.moveTo((x0 + x1) / 2 + rnd() * 3, Y(TX_Y0)); c.lineTo((x0 + x1) / 2 + rnd() * 3, Y(0)); c.stroke();
  }
  c.fillStyle = '#3a2614';
  for (const yy of [-144, -180]) for (const bd of [3, 5, 8, 11, 14, 20, 26, 29, 32, 35, 37]) { c.beginPath(); c.ellipse(X(boardX(bd)), Y(yy), 3.2, 1.6, 0, 0, Math.PI * 2); c.fill(); }
  // the foul line
  c.fillStyle = '#1a0c0c'; c.fillRect(X(-LANE_HALF - GUTTER), Y(-0.6), X(LANE_HALF + GUTTER) - X(-LANE_HALF - GUTTER), 2.5);
  c.fillStyle = '#e04040'; c.fillRect(X(-LANE_HALF - GUTTER), Y(0.2), X(LANE_HALF + GUTTER) - X(-LANE_HALF - GUTTER), 1.6);
  // the dots at 7 feet, the arrows (a V pointing at the pins, the middle one furthest), and the range finders
  for (const bd of [3, 5, 8, 11, 14, 26, 29, 32, 35, 37]) { c.fillStyle = '#3a2614'; c.beginPath(); c.ellipse(X(boardX(bd)), Y(84), 2.8, 1.5, 0, 0, Math.PI * 2); c.fill(); }
  for (const bd of [5, 10, 15, 20, 25, 30, 35]) {
    const ax = X(boardX(bd)), ay = ARROWS_Y + 12 - Math.abs(bd - 20) * 2.4, w2 = (2 * LANE_HALF / 39) * PPX * 0.5;
    c.fillStyle = '#3a2614'; c.beginPath(); c.moveTo(ax, Y(ay + 7)); c.lineTo(ax - w2, Y(ay - 5)); c.lineTo(ax + w2, Y(ay - 5)); c.closePath(); c.fill();
    c.fillStyle = '#7a5434'; c.beginPath(); c.moveTo(ax, Y(ay + 4)); c.lineTo(ax - w2 * 0.45, Y(ay - 3)); c.lineTo(ax + w2 * 0.45, Y(ay - 3)); c.closePath(); c.fill();
  }
  for (const bd of [10, 30]) { c.fillStyle = 'rgba(58,38,20,0.7)'; c.fillRect(X(boardX(bd)) - 1.5, Y(408), 3, Y(480) - Y(408)); }
  // the pin spots on the deck
  for (const [px, py] of PINS) { c.fillStyle = 'rgba(70,40,20,0.45)'; c.beginPath(); c.ellipse(X(px), Y(py), 7, 2.2, 0, 0, Math.PI * 2); c.fill(); }
  // the oil: a sheen heavy down the middle and over the first 40 feet, fading as it goes
  const oil = c.createLinearGradient(0, Y(0), 0, Y(480));
  oil.addColorStop(0, 'rgba(255,250,235,0.18)'); oil.addColorStop(0.7, 'rgba(255,250,235,0.1)'); oil.addColorStop(1, 'rgba(255,250,235,0)');
  c.fillStyle = oil;
  for (let k = 0; k < 39; k++) {                                      // (a board at a time: heavier in the middle)
    const x0 = LANE_HALF - (k + 1) * (2 * LANE_HALF / 39), mid = Math.abs(x0 + LANE_HALF / 39) / LANE_HALF;
    c.globalAlpha = Math.max(0, 1 - mid * mid * 1.1); c.fillRect(X(x0), Y(0), (2 * LANE_HALF / 39) * PPX, Y(480) - Y(0));
  }
  c.globalAlpha = 1;
  // the pit beyond the deck, and its cushion at the back
  c.fillStyle = '#07050c'; c.fillRect(0, Y(DECK_END), tw, th - Y(DECK_END));
  c.fillStyle = '#16101e'; c.fillRect(0, Y(DECK_END + 26), tw, Y(TX_Y1) - Y(DECK_END + 26));
  c.fillStyle = '#2a1c2c'; c.fillRect(X(-LANE_HALF - GUTTER), Y(DECK_END), X(LANE_HALF + GUTTER) - X(-LANE_HALF - GUTTER), 2);
  // and a gentler copy for the far rows (many of the picture's rows to one of the screen's)
  const lo = document.createElement('canvas'); lo.width = tw; lo.height = Math.round(th / 4);
  lo.getContext('2d')!.drawImage(hi, 0, 0, tw, lo.height);
  laneTex = { hi, lo };
}
/** The whole picture: the room's dark round the lane, its side walls with their neon, the masking unit over the pins,
 *  the lane a row at a time, the deck's light and the lane's shine, then the pins and the ball, nearest last. */
function drawScene(c: CanvasRenderingContext2D, cam: View, wpx: number, hpx: number, sc: ReturnType<typeof sceneNow>, color: string) {
  if (!laneTex) paintLane();
  const tex = laneTex!;
  const bg = c.createLinearGradient(0, 0, 0, hpx); bg.addColorStop(0, '#07060f'); bg.addColorStop(1, '#141026');
  c.fillStyle = bg; c.fillRect(0, 0, wpx, hpx);
  const far = DECK_END + 30, wallX = TX_HALF + 1;
  // the side walls: dark panels rising off the capping, a neon line along each, fading into the dark
  for (const side of [-1, 1]) {
    const n0 = project(cam, side * wallX, Math.max(cam.y + 20, TX_Y0), 0), n1 = project(cam, side * wallX, Math.max(cam.y + 20, TX_Y0), 90);
    const f0 = project(cam, side * wallX, far, 0), f1 = project(cam, side * wallX, far, 90);
    const g = c.createLinearGradient(n0.x, 0, f0.x, 0); g.addColorStop(0, '#1c1630'); g.addColorStop(1, '#0c0a18');
    c.fillStyle = g; c.beginPath(); c.moveTo(n0.x, n0.y); c.lineTo(f0.x, f0.y); c.lineTo(f1.x, f1.y); c.lineTo(n1.x, n1.y); c.closePath(); c.fill();
    // (a strip of real width, so it narrows into the distance as the wall does)
    const ny = Math.max(cam.y + 20, TX_Y0), col = side < 0 ? '#ff4fd8' : '#4fe0ff';
    const strip = (z0: number, z1: number) => { const a0 = project(cam, side * wallX, ny, z0), a1 = project(cam, side * wallX, ny, z1), b0 = project(cam, side * wallX, far, z0), b1 = project(cam, side * wallX, far, z1); c.beginPath(); c.moveTo(a0.x, a0.y); c.lineTo(b0.x, b0.y); c.lineTo(b1.x, b1.y); c.lineTo(a1.x, a1.y); c.closePath(); c.fill(); };
    c.save(); c.fillStyle = col; c.globalAlpha = 0.18; strip(6.5, 9.5); c.globalAlpha = 1; strip(7.6, 8.4); c.fillStyle = '#ffffff'; c.globalAlpha = 0.6; strip(7.9, 8.1); c.restore();
  }
  // the ceiling's downlights over the capping either side, warm, going away into the dark
  for (const side of [-1, 1]) for (let y = 60; y < DECK_END; y += 120) {
    const q = project(cam, side * (LANE_HALF + GUTTER + 2), y, 96);
    if (q.D < 30 || q.y < -20) continue;
    const r = Math.max(1.5, 3.2 * q.s), lg = c.createRadialGradient(q.x, q.y, 0, q.x, q.y, r * 5);
    lg.addColorStop(0, 'rgba(255,214,150,0.5)'); lg.addColorStop(1, 'rgba(255,214,150,0)');
    c.fillStyle = lg; c.fillRect(q.x - r * 5, q.y - r * 5, r * 10, r * 10);
    c.fillStyle = '#fff2d6'; c.beginPath(); c.ellipse(q.x, q.y, r, r * 0.4, 0, 0, Math.PI * 2); c.fill();
  }
  // the masking unit over the pins: a panel across the lanes with the room's neon and a little cosmos, lit along its
  // lower edge; under it, the dark of the pinsetter, and the pit's curtain at the back
  const m0 = project(cam, -wallX, DECK_END + 6, 64), m1 = project(cam, wallX, DECK_END + 6, 22), back = project(cam, -wallX, far, 0), backT = project(cam, wallX, far, 26);
  c.fillStyle = '#0a0812'; c.fillRect(back.x, backT.y, backT.x - back.x, back.y - backT.y);
  for (let k = 0; k < 12; k++) { const fx = back.x + ((backT.x - back.x) * (k + 0.5)) / 12; c.fillStyle = k % 2 ? 'rgba(40,26,50,0.5)' : 'rgba(20,12,28,0.5)'; c.fillRect(fx - 2, backT.y, 4, back.y - backT.y); }
  const mg = c.createLinearGradient(0, m0.y, 0, m1.y); mg.addColorStop(0, '#221d3c'); mg.addColorStop(1, '#14112a');
  c.fillStyle = mg; c.fillRect(m0.x, m0.y, m1.x - m0.x, m1.y - m0.y);
  const mw = m1.x - m0.x, mh = m1.y - m0.y, sr = seeded(3);
  for (let k = 0; k < 60; k++) { c.fillStyle = k % 5 ? 'rgba(200,200,255,0.5)' : 'rgba(255,255,255,0.9)'; c.fillRect(m0.x + sr() * mw, m0.y + sr() * mh * 0.8, Math.max(1, mw / 400), Math.max(1, mw / 400)); }
  // a soft cosmos behind the stars: clouds of the room's purple and pink
  for (const [fx, fy, fr, col] of [[0.22, 0.5, 0.2, '106,74,168'], [0.7, 0.4, 0.24, '255,79,216'], [0.48, 0.7, 0.16, '79,224,255']] as [number, number, number, string][]) {
    const ng = c.createRadialGradient(m0.x + mw * fx, m0.y + mh * fy, 0, m0.x + mw * fx, m0.y + mh * fy, mw * fr);
    ng.addColorStop(0, `rgba(${col},0.22)`); ng.addColorStop(1, `rgba(${col},0)`);
    c.fillStyle = ng; c.fillRect(m0.x, m0.y, mw, mh);
  }
  const neon = ['#ff4fd8', '#4fe0ff', '#c8ff4f', '#ffb84f', '#ff4fd8'];
  c.save(); c.shadowBlur = Math.max(4, mh / 6);
  for (let k = 0; k < 5; k++) { c.fillStyle = neon[k]; c.shadowColor = neon[k]; c.fillRect(m0.x + mw * (0.18 + k * 0.16) - mw * 0.03, m0.y + mh * 0.12, mw * 0.06, mh * 0.08); }
  c.font = `${Math.max(8, Math.round(mh * 0.34))}px VT323, monospace`; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillStyle = '#ff8ae6'; c.shadowColor = '#ff4fd8'; c.fillText('BOWL', m0.x + mw / 2, m0.y + mh * 0.55);
  c.restore();
  c.fillStyle = '#4fe0ff'; c.fillRect(m0.x, m1.y - mh * 0.1, mw, mh * 0.1);
  c.fillStyle = '#c8f8ff'; c.fillRect(m0.x, m1.y - mh * 0.1, mw, Math.max(1, mh * 0.025));
  // the lane, a row at a time
  const top = Math.max(0, Math.ceil(project(cam, 0, Math.min(TX_Y1, cam.y + 4000), 0).y)), bot = hpx;
  c.imageSmoothingEnabled = true;
  for (let sy = top; sy < bot; sy++) {
    const D = (cam.h * cam.F) / (sy + 0.5 - cam.hor), y = cam.y + D;
    if (D <= 4 || y > TX_Y1 || y < TX_Y0) continue;
    const s = cam.F / D, x0 = cam.cx - TX_HALF * s, span = 2 * TX_HALF * s;
    const rowsPer = PPY / ((cam.h * cam.F) / (D * D)), useLo = rowsPer > 3;
    const src = useLo ? tex.lo : tex.hi, sr0 = ((y - TX_Y0) / (TX_Y1 - TX_Y0)) * src.height;
    c.drawImage(src, 0, Math.max(0, Math.min(src.height - 1, Math.floor(sr0))), src.width, 1, x0, sy, span, 1);
  }
  // the deck's light from the masking unit, warm on the pins and the boards before them
  const dk = project(cam, 0, PIN_Y + 14, 0), dr = Math.max(30, 70 * dk.s);
  const dl = c.createRadialGradient(dk.x, dk.y, 1, dk.x, dk.y, dr);
  dl.addColorStop(0, 'rgba(255,236,196,0.36)'); dl.addColorStop(1, 'rgba(255,236,196,0)');
  c.save(); c.globalCompositeOperation = 'lighter'; c.fillStyle = dl; c.fillRect(dk.x - dr, dk.y - dr, dr * 2, dr * 2);
  // the lane's shine: the deck lights and the neon reflected down the oiled boards towards me
  for (const [sx, col, a] of [[0, '255,244,220', 0.13], [-12, '255,79,216', 0.05], [12, '79,224,255', 0.05]] as [number, string, number][]) {
    const p0 = project(cam, sx - 3.5, PIN_Y - 24, 0), p1 = project(cam, sx + 3.5, PIN_Y - 24, 0);
    const nearY = Math.max(cam.y + 60, 40), q0 = project(cam, sx - 9, nearY, 0), q1 = project(cam, sx + 9, nearY, 0);
    const g = c.createLinearGradient(0, p0.y, 0, q0.y); g.addColorStop(0, `rgba(${col},${a})`); g.addColorStop(1, `rgba(${col},0)`);
    c.fillStyle = g; c.beginPath(); c.moveTo(p0.x, p0.y); c.lineTo(p1.x, p1.y); c.lineTo(q1.x, q1.y); c.lineTo(q0.x, q0.y); c.closePath(); c.fill();
  }
  c.restore();
  // the pins' and the ball's reflections in the glossy boards, then their shadows (thrown towards me: the lights are
  // in front of the pins), then themselves, the furthest first
  c.save(); c.beginPath(); { const a = project(cam, -LANE_HALF, Math.max(cam.y + 10, 0), 0), b = project(cam, LANE_HALF, DECK_END, 0), e = project(cam, -LANE_HALF, DECK_END, 0), f = project(cam, LANE_HALF, Math.max(cam.y + 10, 0), 0); c.moveTo(a.x, a.y); c.lineTo(e.x, e.y); c.lineTo(b.x, b.y); c.lineTo(f.x, f.y); c.closePath(); } c.clip();
  c.globalAlpha = 0.16;
  for (const p of sc.pins) drawPin(c, cam, p, true);
  if (sc.ball) drawBall(c, cam, sc.ball, color, true);
  c.restore();
  for (const p of sc.pins) pinShadow(c, cam, p);
  if (sc.ball) ballShadow(c, cam, sc.ball);
  const things: { y: number; draw: () => void }[] = sc.pins.map((p) => ({ y: p.y, draw: () => drawPin(c, cam, p, false) }));
  if (sc.ball) { const bl = sc.ball; things.push({ y: bl.y, draw: () => drawBall(c, cam, bl, color, false) }); }
  things.sort((a, b) => b.y - a.y).forEach((t) => t.draw());
  // the edges of the picture a little darker: the eye goes down the lane
  const vg = c.createRadialGradient(wpx / 2, hpx * 0.45, Math.min(wpx, hpx) * 0.35, wpx / 2, hpx * 0.45, Math.max(wpx, hpx) * 0.75);
  vg.addColorStop(0, 'rgba(6,4,14,0)'); vg.addColorStop(1, 'rgba(6,4,14,0.55)');
  c.fillStyle = vg; c.fillRect(0, 0, wpx, hpx);
}

/** A pin's shape: its radius at each height (inches), base to crown. */
const PROFILE: [number, number][] = [[0, 1.0], [0.6, 1.45], [1.6, 1.92], [3, 2.3], [4.5, 2.38], [6, 2.25], [7.4, 1.85], [8.6, 1.36], [9.6, 0.98], [10.3, 0.9], [11.1, 0.98], [12.1, 1.18], [13.1, 1.27], [14, 1.16], [14.6, 0.86], [15, 0.4]];
const STRIPES: [number, number][] = [[9.3, 9.75], [10.35, 10.8]];
/** A pin, drawn as the turned thing it is, in any lean: its outline from its profile round its axis, shaded as a
 *  rounded body lit from the front, two red stripes round its neck, a shine down its belly. `mirror`: its reflection. */
function drawPin(c: CanvasRenderingContext2D, cam: View, p: PinNow, mirror: boolean) {
  if (p.st === 2 || p.fade <= 0.02) return;
  const phi = Math.min(1, p.tilt) * (Math.PI / 2), h = PIN_HALF * Math.sin(phi), dx = Math.cos(p.th), dy = Math.sin(p.th);
  const bx = p.x - dx * h, by = p.y - dy * h, ax = dx * Math.sin(phi), ay = dy * Math.sin(phi), az = Math.cos(phi);
  const lift = 1.9 * Math.sin(phi) - p.sink;
  const at = (z: number, r: number) => { const q = project(cam, bx + ax * z, by + ay * z, (lift + az * z) * (mirror ? -1 : 1)); return { x: q.x, y: q.y, r: r * q.s, D: q.D }; };
  const pts = PROFILE.map(([z, r]) => at(z, r));
  if (pts.some((q) => q.D < 8)) return;
  const first = pts[0], lastp = pts[pts.length - 1];
  let ux = lastp.x - first.x, uy = lastp.y - first.y;
  const ul = Math.hypot(ux, uy);
  if (ul < 0.5) { ux = 0; uy = -1; } else { ux /= ul; uy /= ul; }
  const nx = -uy, ny = ux;                                      // (across the pin on the screen)
  c.save(); c.globalAlpha *= p.fade;
  const body = () => {
    c.beginPath();
    pts.forEach((q, i) => (i ? c.lineTo(q.x - nx * q.r, q.y - ny * q.r) : c.moveTo(q.x - nx * q.r, q.y - ny * q.r)));
    const tip = pts[pts.length - 2];
    c.quadraticCurveTo(lastp.x + ux * tip.r * 0.6, lastp.y + uy * tip.r * 0.6, lastp.x + nx * lastp.r, lastp.y + ny * lastp.r);
    for (let i = pts.length - 1; i >= 0; i--) c.lineTo(pts[i].x + nx * pts[i].r, pts[i].y + ny * pts[i].r);
    c.quadraticCurveTo(first.x - ux * first.r * 0.5, first.y - uy * first.r * 0.5, first.x - nx * first.r, first.y - ny * first.r);
    c.closePath();
  };
  const belly = pts[4], g = c.createLinearGradient(belly.x - nx * belly.r, belly.y - ny * belly.r, belly.x + nx * belly.r, belly.y + ny * belly.r);
  g.addColorStop(0, '#d6d0c2'); g.addColorStop(0.24, '#ffffff'); g.addColorStop(0.5, '#f2ede3'); g.addColorStop(0.82, '#c4bdac'); g.addColorStop(1, '#8a8272');
  body(); c.fillStyle = g; c.fill();
  // foreshortened (pointing at me or away), the outline alone is thin: the round of the belly and the head fill it out
  for (const k of [4, 12]) { const q = pts[k]; const rg = c.createRadialGradient(q.x - q.r * 0.35, q.y - q.r * 0.3, q.r * 0.1, q.x, q.y, q.r); rg.addColorStop(0, '#ffffff'); rg.addColorStop(0.6, '#ece6da'); rg.addColorStop(1, '#a39b8a'); if (ul < 3 * q.r) { c.fillStyle = rg; c.beginPath(); c.arc(q.x, q.y, q.r, 0, Math.PI * 2); c.fill(); } }
  for (const [z0, z1] of STRIPES) {
    const r0 = radiusAt(z0), r1 = radiusAt(z1), a = at(z0, r0), e = at(z1, r1);
    const sg = c.createLinearGradient(a.x - nx * a.r, a.y - ny * a.r, a.x + nx * a.r, a.y + ny * a.r);
    sg.addColorStop(0, '#a01818'); sg.addColorStop(0.3, '#ff4a3a'); sg.addColorStop(0.7, '#cc2020'); sg.addColorStop(1, '#6a0a0a');
    c.fillStyle = sg; c.beginPath(); c.moveTo(a.x - nx * a.r, a.y - ny * a.r); c.lineTo(e.x - nx * e.r, e.y - ny * e.r); c.lineTo(e.x + nx * e.r, e.y + ny * e.r); c.lineTo(a.x + nx * a.r, a.y + ny * a.r); c.closePath(); c.fill();
  }
  if (!mirror) {
    // the shine down the belly and a glint on the head
    const s0 = pts[2], s1 = pts[6];
    c.strokeStyle = 'rgba(255,255,255,0.85)'; c.lineWidth = Math.max(0.6, belly.r * 0.16); c.lineCap = 'round';
    c.beginPath(); c.moveTo(s0.x - nx * s0.r * 0.48, s0.y - ny * s0.r * 0.48); c.quadraticCurveTo(belly.x - nx * belly.r * 0.55, belly.y - ny * belly.r * 0.55, s1.x - nx * s1.r * 0.45, s1.y - ny * s1.r * 0.45); c.stroke();
    const hd = pts[12]; c.fillStyle = 'rgba(255,255,255,0.9)'; c.beginPath(); c.arc(hd.x - nx * hd.r * 0.4 + ux * hd.r * 0.2, hd.y - ny * hd.r * 0.4 + uy * hd.r * 0.2, Math.max(0.5, hd.r * 0.25), 0, Math.PI * 2); c.fill();
    body(); c.strokeStyle = 'rgba(60,40,30,0.4)'; c.lineWidth = 1; c.stroke();
  }
  c.restore();
}
function radiusAt(z: number) { for (let i = 1; i < PROFILE.length; i++) if (PROFILE[i][0] >= z) { const [z0, r0] = PROFILE[i - 1], [z1, r1] = PROFILE[i]; return r0 + ((r1 - r0) * (z - z0)) / (z1 - z0); } return 0.4; }
function pinShadow(c: CanvasRenderingContext2D, cam: View, p: PinNow) {
  if (p.st === 2 || p.fade <= 0.02 || p.sink > 1) return;
  const phi = Math.min(1, p.tilt) * (Math.PI / 2), q = project(cam, p.x, p.y - 2.5, 0);
  if (q.D < 8) return;
  const len = 2.6 + PIN_HALF * Math.sin(phi) * Math.abs(Math.cos(p.th));
  c.save(); c.globalAlpha = 0.3 * p.fade;
  const g = c.createRadialGradient(q.x, q.y, 0, q.x, q.y, len * q.s);
  g.addColorStop(0, 'rgba(30,14,10,1)'); g.addColorStop(1, 'rgba(30,14,10,0)');
  c.fillStyle = g; c.beginPath(); c.ellipse(q.x, q.y, len * q.s, (1.4 + Math.sin(phi) * 2) * q.s * 0.45, 0, 0, Math.PI * 2); c.fill(); c.restore();
}
function ballShadow(c: CanvasRenderingContext2D, cam: View, b: NonNullable<BallNow>) {
  if (b.y > DECK_END) return;
  const q = project(cam, b.x, b.y - 3, b.gutter ? -2.5 : 0);
  if (q.D < 8) return;
  const g = c.createRadialGradient(q.x, q.y, 0, q.x, q.y, BALL_R * 1.3 * q.s);
  g.addColorStop(0, 'rgba(20,8,6,0.5)'); g.addColorStop(1, 'rgba(20,8,6,0)');
  c.fillStyle = g; c.beginPath(); c.ellipse(q.x, q.y, BALL_R * 1.3 * q.s, BALL_R * 0.5 * q.s, 0, 0, Math.PI * 2); c.fill();
}
/** The ball: a glossy sphere in the bowler's colour, its holes and swirls turning as it rolls, the lights caught on it. */
function drawBall(c: CanvasRenderingContext2D, cam: View, b: NonNullable<BallNow>, color: string, mirror: boolean) {
  const drop = Math.max(0, b.y - DECK_END) * 0.9 + (b.gutter ? 2.8 : 0);   // (into the pit, or down in the gutter)
  if (drop > 12) return;
  const zc = (BALL_R - drop) * (mirror ? -1 : 1);
  const p = project(cam, b.x, b.y, zc);
  if (p.D < 10) return;
  const r = BALL_R * p.s;
  c.save();
  c.beginPath(); c.arc(p.x, p.y, r, 0, Math.PI * 2); c.clip();
  const g = c.createRadialGradient(p.x - r * 0.38, p.y - r * 0.42, r * 0.05, p.x, p.y, r * 1.05);
  g.addColorStop(0, mix(color, '#ffffff', 0.5)); g.addColorStop(0.35, color); g.addColorStop(0.8, mix(color, '#000000', 0.45)); g.addColorStop(1, mix(color, '#000000', 0.75));
  c.fillStyle = g; c.fillRect(p.x - r, p.y - r, r * 2, r * 2);
  // the marks on the front of it (towards me: y negative), squashed as they turn away
  b.m.forEach((m, i) => {
    const facing = -m[1];
    if (facing < 0.02) return;
    const sx = p.x + m[0] * r, sy = p.y - m[2] * r * (mirror ? -1 : 1), ang = Math.atan2(sy - p.y, sx - p.x);
    if (i < 3) {
      const hr = r * (i === 0 ? 0.15 : 0.12);
      c.fillStyle = 'rgba(0,0,0,0.85)'; c.beginPath(); c.ellipse(sx, sy, hr * facing, hr, ang, 0, Math.PI * 2); c.fill();
      c.strokeStyle = mix(color, '#ffffff', 0.3, 0.5); c.lineWidth = Math.max(0.5, r * 0.03); c.stroke();
    } else {
      c.fillStyle = mix(color, '#000000', 0.35, 0.45); c.beginPath(); c.ellipse(sx, sy, r * 0.45 * facing, r * 0.28, ang, 0, Math.PI * 2); c.fill();
    }
  });
  // the lights: a soft window of them high on the right, a sharp spot high on the left, a rim along the bottom
  if (!mirror) {
    c.fillStyle = 'rgba(255,255,255,0.22)'; c.beginPath(); c.ellipse(p.x + r * 0.35, p.y - r * 0.5, r * 0.32, r * 0.14, -0.5, 0, Math.PI * 2); c.fill();
    c.fillStyle = 'rgba(255,255,255,0.9)'; c.beginPath(); c.ellipse(p.x - r * 0.4, p.y - r * 0.45, r * 0.13, r * 0.09, -0.6, 0, Math.PI * 2); c.fill();
    c.strokeStyle = 'rgba(255,230,200,0.25)'; c.lineWidth = Math.max(1, r * 0.08); c.beginPath(); c.arc(p.x, p.y, r * 0.95, 0.3, Math.PI - 0.3); c.stroke();
  }
  c.restore();
  if (!mirror) { c.strokeStyle = 'rgba(0,0,0,0.55)'; c.lineWidth = 1; c.beginPath(); c.arc(p.x, p.y, r, 0, Math.PI * 2); c.stroke(); }
}

const W = 960, H = 560;
const MAIN: View = { y: -190, h: 34, F: 2000, cx: W / 2, hor: 100 };
const PC_W = 360, PC_H = 220;
const PIN_CAM: View = { y: 590, h: 40, F: 600, cx: PC_W / 2, hor: 22 };
/** Where the main camera is: behind the bowler, until the ball is well down the lane (y 450), then following it in. */
function camNow(t: number): View {
  const r = useLocal.getState().roll;
  if (!r || r.pass < 0) return MAIN;
  const u = Math.max(0, Math.min(1, (t - r.t0 - r.pass) / 700)), e = u * u * (3 - 2 * u);
  return { ...MAIN, y: MAIN.y + (400 - MAIN.y) * e, h: MAIN.h + 6 * e, hor: MAIN.hor + 10 * e };
}
/** The hook, in words: how much, and which way it breaks. */
const hookWords = (h: number) => {
  const a = Math.abs(h), how = a < 0.05 ? 'straight' : a < 0.35 ? 'slight' : a < 0.65 ? 'medium' : a < 0.95 ? 'strong' : 'full';
  return a < 0.05 ? how : `${how}, breaking ${h > 0 ? 'left' : 'right'}`;
};
const STAND_B = [Math.ceil(boardOf(STAND_MAX)), Math.floor(boardOf(-STAND_MAX))];          // (boards 5 to 35)

/** The throw, press by press: lining up, the backswing climbing, the downswing (with the power it was let go at). */
type Step = { phase: 'aim' | 'back' | 'down'; t0: number; power: number };

function Overlay() {
  useWatching(ID);
  const b = useBowl();
  const me = useStore((s) => s.me?.id ?? '');
  const roll = useLocal((s) => s.roll);
  const line = useLocal((s) => s.line);
  const ref = useRef<HTMLCanvasElement>(null);
  const pinRef = useRef<HTMLCanvasElement>(null);
  const drag = useRef<'' | 'stand' | 'target'>('');
  const step = useRef<Step>({ phase: 'aim', t0: 0, power: 0 });
  const [phase, setPhase] = useState<Step['phase']>('aim');
  const close = () => useLocal.setState({ open: false });
  const downOn = useRef(false);
  // the Directions: a big page over the lane, for anyone new to it (Esc or Close puts it away, before the lane)
  const [help, setHelp] = useState(false);
  const helpRef = useRef(help);
  helpRef.current = help;
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key !== 'Escape') return; if (helpRef.current) setHelp(false); else close(); };
    document.addEventListener('keydown', esc);
    return () => document.removeEventListener('keydown', esc);
  }, []);
  const at = b ? b.players.indexOf(me) : -1;
  const myTurn = !!b && b.on && !b.over && b.turn === at && !roll;
  const setLine = (f: (l: Line) => Partial<Line>) => useLocal.setState((s) => ({ line: { ...s.line, ...f(s.line) } }));
  const go = (s: Step) => { step.current = s; setPhase(s.phase); };
  useEffect(() => { go({ phase: 'aim', t0: 0, power: 0 }); }, [myTurn]);
  const bowl = (power: number, release: number) => {
    const l = useLocal.getState().line;
    go({ phase: 'aim', t0: 0, power: 0 });
    send({ t: 'fit', id: ID, op: 'bowl', x: boardX(l.stand), target: boardX(l.target), power, hook: l.hook, release });
  };
  /** Space, Bowl, or a click on the lane: start the backswing, stop it, let the ball go. */
  const press = () => {
    if (!myTurn) return;
    const s = step.current, now = performance.now();
    if (s.phase === 'aim') go({ phase: 'back', t0: now, power: 0 });
    else if (s.phase === 'back') go({ phase: 'down', t0: now, power: Math.min(1, (now - s.t0) / SWING.BACK_MS) });
    else bowl(s.power, Math.max(-3, Math.min(1, -downswing(swingTop(s.power), now - s.t0) / SWING.SPAN)));
  };
  const pressRef = useRef(press);
  pressRef.current = press;
  const myTurnRef = useRef(myTurn);
  myTurnRef.current = myTurn;
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.isContentEditable)) return;
      if (helpRef.current) return;                                  // (reading the Directions: no bowling by accident)
      // while lining up: the arrows move where I stand, A and D the board I aim over, W and S the hook (held, they keep going)
      const k = e.code;
      const stand = k === 'ArrowLeft' ? 1 : k === 'ArrowRight' ? -1 : 0, aim = k === 'KeyA' ? 1 : k === 'KeyD' ? -1 : 0, hk = k === 'KeyW' ? 1 : k === 'KeyS' ? -1 : 0;
      if (stand || aim || hk) {
        if (!myTurnRef.current || step.current.phase !== 'aim') return;
        e.preventDefault();
        setLine((l) => ({ stand: Math.max(STAND_B[0], Math.min(STAND_B[1], l.stand + stand)), target: Math.max(1, Math.min(39, l.target + aim)), hook: Math.round(Math.max(-1, Math.min(1, l.hook + hk * 0.1)) * 10) / 10 }));
        return;
      }
      if (e.code !== 'Space' || e.repeat) return;
      e.preventDefault();                                          // (and not a click on whichever button has the focus:
      if (el?.tagName === 'BUTTON') el.blur();                     //  a button is pressed by Space when the key comes up)
      pressRef.current();
    };
    document.addEventListener('keydown', key);
    return () => document.removeEventListener('keydown', key);
  }, []);

  // while I line up, where I stand and aim goes to everybody watching (a few times a second, and only when it changes)
  useEffect(() => {
    if (!myTurn) return;
    let sent = '';
    const tick = window.setInterval(() => {
      const l = useLocal.getState().line, now = `${l.stand} ${l.target} ${l.hook}`;
      if (now === sent) return;
      sent = now;
      send({ t: 'fit', id: ID, op: 'aim', x: boardX(l.stand), aim: boardX(l.target), hook: l.hook });
    }, 200);
    return () => window.clearInterval(tick);
  }, [myTurn]);

  useTicker((t) => {
    const c = ref.current?.getContext('2d'), pc = pinRef.current?.getContext('2d');
    if (!c) return;
    const sc = sceneNow(b, t), r = useLocal.getState().roll, s = step.current, now = performance.now();
    // the swing runs itself out: a backswing let run to the top goes down flat out, a ball held past the bottom goes late
    if (myTurn && s.phase === 'back' && now - s.t0 >= SWING.BACK_MS) go({ phase: 'down', t0: now, power: 1 });
    else if (myTurn && s.phase === 'down' && downswing(swingTop(s.power), now - s.t0) < -SWING.SPAN) bowl(s.power, 1);
    const w = useLocal.getState().watch, l = useLocal.getState().line;
    const up = b?.on && !b.over ? b.players[b.turn] : '', ballColor = colorOf(r ? r.who : myTurn ? me : up || me);
    // on the approach before the ball goes: mine where I stand, or the bowler's as they line up
    if (!r && b?.on && !b.over) {
      const bx = myTurn ? boardX(l.stand) : w && w.who === up ? w.x : null;
      if (bx !== null) sc.ball = { x: bx, y: -10, m: MARKS0, gutter: false };
    }
    // a shake of the picture as the ball meets the pins
    const hit = r && r.contact >= 0 ? t - r.t0 - r.contact : -1, shake = hit >= 0 && hit < 160 ? 3 * (1 - hit / 160) : 0;
    c.save(); if (shake) c.translate((Math.random() * 2 - 1) * shake, (Math.random() * 2 - 1) * shake);
    drawScene(c, camNow(t), W, H, sc, ballColor);
    c.restore();
    /** The marker on the board I aim over at the arrows, and the line as far as it (no further: the rest is mine to learn). */
    const marker = (x: number, tx: number, color: string, alpha: number) => {
      const m = project(MAIN, tx, ARROWS_Y, 0.2), o = project(MAIN, x, -2, 0.2), sz = Math.max(5, m.s * 2.6);
      c.save(); c.globalAlpha = alpha * 0.5; c.strokeStyle = color; c.setLineDash([4, 6]); c.lineWidth = 1.5;
      c.beginPath(); c.moveTo(o.x, o.y); c.lineTo(m.x, m.y); c.stroke(); c.setLineDash([]);
      c.globalAlpha = alpha; c.shadowColor = color; c.shadowBlur = 10; c.lineWidth = 2.5;
      c.beginPath(); c.moveTo(m.x - sz, m.y + sz * 0.5); c.lineTo(m.x, m.y - sz * 0.5); c.lineTo(m.x + sz, m.y + sz * 0.5); c.stroke(); c.restore();
    };
    if (!myTurn && !r && b?.on && !b.over && w && w.who === up) marker(w.x, w.aim, colorOf(w.who), 0.8);
    if (myTurn) {
      if (s.phase === 'aim') marker(boardX(l.stand), boardX(l.target), '#ff4fd8', 1);
      c.font = '17px VT323, monospace';
      // what I have chosen, low on the left: where I stand, the board I aim over, the hook (a little dial)
      const hx = 16, hy = H - 74;
      c.fillStyle = 'rgba(8,6,18,0.72)'; c.fillRect(hx - 6, hy - 18, 214, 70);
      c.strokeStyle = 'rgba(79,224,255,0.5)'; c.strokeRect(hx - 6.5, hy - 18.5, 215, 71);
      c.fillStyle = '#e8eaf0'; c.textAlign = 'left';
      c.fillText(`STAND  board ${l.stand}`, hx, hy); c.fillText(`AIM    board ${l.target}`, hx, hy + 18);
      c.fillText(`HOOK   ${hookWords(l.hook)}`, hx, hy + 36);
      const dx = hx + 178, dy = hy + 14;
      c.strokeStyle = '#4a4466'; c.lineWidth = 4; c.beginPath(); c.arc(dx, dy, 16, Math.PI, 0); c.stroke();
      const hg = c.createLinearGradient(dx - 16, 0, dx + 16, 0); hg.addColorStop(0, '#ff4fd8'); hg.addColorStop(0.5, '#c8ff4f'); hg.addColorStop(1, '#4fe0ff');
      c.strokeStyle = hg; c.lineWidth = 2; c.beginPath(); c.arc(dx, dy, 16, Math.PI, 0); c.stroke();
      const na = -Math.PI / 2 - l.hook * (Math.PI / 2) * 0.95;
      c.strokeStyle = '#ffffff'; c.lineWidth = 2; c.beginPath(); c.moveTo(dx, dy); c.lineTo(dx + Math.cos(na) * 14, dy + Math.sin(na) * 14); c.stroke();
      // the swing, low on the right: the arm from the shoulder, the ball going back and coming through the bottom
      const px = W - 96, py = H - 128, R = 84;
      c.fillStyle = 'rgba(8,6,18,0.66)'; c.fillRect(px - R - 22, py - R * 0.5 - 18, 2 * R + 40, R * 1.5 + 34);
      c.strokeStyle = 'rgba(79,224,255,0.5)'; c.strokeRect(px - R - 22.5, py - R * 0.5 - 18.5, 2 * R + 41, R * 1.5 + 35);
      c.strokeStyle = 'rgba(255,255,255,0.18)'; c.lineWidth = 6; c.beginPath(); c.arc(px, py, R, Math.PI / 2 - swingTop(1), Math.PI / 2 + SWING.SPAN * 1.6); c.stroke();
      const pg = c.createLinearGradient(px, py + R, px + R, py - R * 0.4); pg.addColorStop(0, '#4fe0ff'); pg.addColorStop(0.6, '#c8ff4f'); pg.addColorStop(1, '#ff4fd8');
      c.strokeStyle = pg; c.lineWidth = 3; c.beginPath(); c.arc(px, py, R, Math.PI / 2 - 0.02, Math.PI / 2 - swingTop(1), true); c.stroke();
      for (let k = 0; k <= 4; k++) { const a = Math.PI / 2 - swingTop(k / 4); c.strokeStyle = 'rgba(255,255,255,0.5)'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(px + Math.cos(a) * (R - 7), py + Math.sin(a) * (R - 7)); c.lineTo(px + Math.cos(a) * (R + 7), py + Math.sin(a) * (R + 7)); c.stroke(); }
      c.strokeStyle = '#ffd45a'; c.lineWidth = 3; c.beginPath(); c.moveTo(px, py + R - 10); c.lineTo(px, py + R + 10); c.stroke();      // (the bottom of the swing)
      const ang = s.phase === 'back' ? swingTop(Math.min(1, (now - s.t0) / SWING.BACK_MS)) : s.phase === 'down' ? downswing(swingTop(s.power), now - s.t0) : 0;
      const ba = Math.PI / 2 - ang, bxx = px + Math.cos(ba) * R, byy = py + Math.sin(ba) * R;
      c.strokeStyle = 'rgba(232,234,240,0.7)'; c.lineWidth = 4; c.lineCap = 'round'; c.beginPath(); c.moveTo(px, py); c.lineTo(bxx, byy); c.stroke();
      const bg = c.createRadialGradient(bxx - 4, byy - 4, 1, bxx, byy, 12); bg.addColorStop(0, mix(colorOf(me), '#ffffff', 0.5)); bg.addColorStop(0.5, colorOf(me)); bg.addColorStop(1, mix(colorOf(me), '#000000', 0.6));
      c.fillStyle = bg; c.beginPath(); c.arc(bxx, byy, 11, 0, Math.PI * 2); c.fill(); c.strokeStyle = '#000'; c.lineWidth = 1; c.stroke();
      c.fillStyle = '#e8eaf0'; c.textAlign = 'center'; c.fillText('SWING', px, py - 10);
      // what the next press does, mid swing: big, low in the middle (the keys for lining up are in Directions; the
      // frame is top left)
      if (s.phase !== 'aim') {
        const tip = s.phase === 'back' ? 'SPACE: stop the backswing' : 'SPACE: let it go at the bottom';
        c.font = '30px VT323, monospace'; c.textAlign = 'center';
        const tw = c.measureText(tip).width + 28;
        c.fillStyle = 'rgba(8,6,18,0.78)'; c.fillRect(W / 2 - tw / 2, H - 62, tw, 38);
        c.fillStyle = '#fff'; c.fillText(tip, W / 2, H - 34);
      }
    }
    const fl = useLocal.getState().flash;
    if (fl && fl.until > now && !r) {                             // the word for the last ball, big, for a moment
      const k = Math.min(1, (fl.until - now) / 600), big = fl.text === 'STRIKE!';
      c.save(); c.globalAlpha = k; c.font = `${big ? 84 : 60}px VT323, monospace`; c.textAlign = 'center';
      c.shadowColor = big ? '#ff4fd8' : '#4fe0ff'; c.shadowBlur = 24; c.fillStyle = big ? '#ffd6f6' : '#d6faff';
      c.fillText(fl.text, W / 2, H * 0.42); c.restore();
    }
    if (pc) {
      drawScene(pc, PIN_CAM, PC_W, PC_H, sc, ballColor);
      // a little monitor: scanlines, a dark bezel, its label
      pc.fillStyle = 'rgba(0,0,0,0.12)'; for (let y = 0; y < PC_H; y += 3) pc.fillRect(0, y, PC_W, 1);
      pc.strokeStyle = '#05040a'; pc.lineWidth = 8; pc.strokeRect(4, 4, PC_W - 8, PC_H - 8);
      pc.strokeStyle = '#4fe0ff'; pc.lineWidth = 2; pc.strokeRect(8, 8, PC_W - 16, PC_H - 16);
      pc.font = '15px VT323, monospace'; pc.textAlign = 'left'; pc.fillStyle = 'rgba(8,6,18,0.7)'; pc.fillRect(12, 12, 62, 17); pc.fillStyle = '#4fe0ff'; pc.fillText('PIN CAM', 16, 25);
    }
  }, [b, me, roll, myTurn]);

  const toCanvas = (e: ReactPointerEvent<HTMLCanvasElement>) => { const r = pageRect(e.currentTarget); return { x: ((e.clientX - r.left) * W) / r.width, y: ((e.clientY - r.top) * H) / r.height }; };
  const foulY = project(MAIN, 0, 0, 0).y;
  /** A point on the canvas, as a board across the lane at depth y. */
  const boardAt = (sx: number, y: number) => boardOf(((sx - MAIN.cx) * (y - MAIN.y)) / MAIN.F);
  const place = (p: { x: number; y: number }) => {
    if (drag.current === 'stand') setLine(() => ({ stand: Math.max(STAND_B[0], Math.min(STAND_B[1], Math.round(boardAt(p.x, -10)))) }));
    else if (drag.current === 'target') setLine(() => ({ target: Math.max(1, Math.min(39, Math.round(boardAt(p.x, ARROWS_Y)))) }));
  };
  const down = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    if (!myTurn) return;
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch { /* (a pointer the page cannot hold: it still works inside) */ }
    const p = toCanvas(e);
    if (step.current.phase !== 'aim') return press();
    // lining up: on the approach, where I stand; on the lane, the board I aim over (drag either to fine-tune it)
    drag.current = p.y > foulY - 4 ? 'stand' : 'target';
    place(p);
  };
  const move = (e: ReactPointerEvent<HTMLCanvasElement>) => { if (drag.current) place(toCanvas(e)); };
  const up = () => { drag.current = ''; };

  const joined = at >= 0;
  const wt = useLocal((s) => s.watch);
  const watchLine = wt && b && wt.who === b.players[b.turn] ? ` Standing on board ${Math.round(boardOf(wt.x))}, aiming over ${Math.round(boardOf(wt.aim))}, ${Math.abs(wt.hook) < 0.05 ? 'rolling it straight' : `a ${hookWords(wt.hook).replace(',', ' hook,')}`}.` : '';
  const say = !b || !b.players.length ? 'Join, then start a game: ten frames, one to four bowlers.'
    : b.over ? `${b.last} Game over: ${(() => { const tot = b.players.map((_, k) => scores(b.rolls[k]).at(-1) ?? 0); const best = Math.max(...tot); return `${b.players.filter((_, k) => tot[k] === best).map(nameOf).join(' and ')} with ${best}.`; })()}`
      : !b.on ? `${b.players.map(nameOf).join(', ')} ${b.players.length > 1 ? 'are' : 'is'} in. Start when everyone is.`
        : `${roll ? '' : b.last ? `${b.last} ` : ''}${roll ? `${nameOf(roll.who)} bowls…` : myTurn ? 'Your ball. Line up, then Space three times (Directions has the whole of it).' : `${nameOf(b.players[b.turn])} is up.${watchLine}`}`;
  const nudge = (f: (l: Line) => Partial<Line>) => { if (myTurn && phase === 'aim') setLine(f); };
  return (
    <div className="gr-overlay" onMouseDown={(e) => { downOn.current = e.target === e.currentTarget; }} onClick={(e) => { if (downOn.current && e.target === e.currentTarget) close(); }}>
      <div className="gr-box" onClick={(e) => e.stopPropagation()}>
        <header className="gr-tabs">
          <b className="mg-title">Bowling</b>
          <span />
          <button className="bw-help-btn primary" onClick={() => setHelp(true)} title="How to bowl here">Directions</button>
          {!joined && (!b?.on || b.over) && (b?.players.length ?? 0) < 4 && <button onClick={() => send({ t: 'fit', id: ID, op: 'join' })}>Join</button>}
          {joined && (!b!.on || b!.over) && <button onClick={() => send({ t: 'fit', id: ID, op: 'start' })}>{b!.over ? 'New game' : 'Start'}</button>}
          {joined && <button onClick={() => { send({ t: 'fit', id: ID, op: 'leave' }); close(); }}>Leave</button>}
          <button onClick={close} title="Back to the room (Esc)">Close</button>
        </header>
        <div className="gr-fill"><div className="bw-stage" style={{ '--ar': W / H } as CSSProperties}>
          <canvas ref={ref} className={`gr-table${myTurn ? ' mine' : ''}`} width={W} height={H} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} />
          <canvas ref={pinRef} className="bw-pincam" width={PC_W} height={PC_H} />
          {b?.on && !b.over && (
            <div className="bw-frame"><span>Frame</span><b>{Math.min(10, b.frame + 1)}</b><i>{b.frame === 9 ? `ball ${b.ball + 1}` : b.ball ? 'ball 2' : 'ball 1'}</i><em>{nameOf(b.players[b.turn])}</em></div>
          )}
        </div></div>
        <p className="gr-say">{say}</p>
        {myTurn && (
          <div className="bw-controls">
            <span><button disabled={phase !== 'aim'} title="Stand further left (←)" onClick={() => nudge((l) => ({ stand: Math.min(STAND_B[1], l.stand + 1) }))}>◀</button><label>Stand <b>{line.stand}</b></label><button disabled={phase !== 'aim'} title="Stand further right (→)" onClick={() => nudge((l) => ({ stand: Math.max(STAND_B[0], l.stand - 1) }))}>▶</button></span>
            <span><button disabled={phase !== 'aim'} title="Aim further left (A)" onClick={() => nudge((l) => ({ target: Math.min(39, l.target + 1) }))}>◀</button><label>Aim <b>{line.target}</b></label><button disabled={phase !== 'aim'} title="Aim further right (D)" onClick={() => nudge((l) => ({ target: Math.max(1, l.target - 1) }))}>▶</button></span>
            <span><button disabled={phase !== 'aim'} title="Hook more to the right (S)" onClick={() => nudge((l) => ({ hook: Math.round(Math.max(-1, l.hook - 0.1) * 10) / 10 }))}>◀</button><label>Hook <b>{hookWords(line.hook)}</b></label><button disabled={phase !== 'aim'} title="Hook more to the left (W)" onClick={() => nudge((l) => ({ hook: Math.round(Math.min(1, l.hook + 0.1) * 10) / 10 }))}>▶</button></span>
            <button className="bw-go" onClick={(e) => { e.currentTarget.blur(); press(); }}>{phase === 'aim' ? 'Bowl' : phase === 'back' ? 'Stop the backswing' : 'Let go'}</button>
          </div>
        )}
        {b && b.players.length > 0 && <Sheet b={b} />}
      </div>
      {help && <Directions onClose={() => setHelp(false)} />}
    </div>
  );
}

/** How to bowl, all of it, big: over the lane until it is closed. */
function Directions({ onClose }: { onClose: () => void }) {
  return (
    <div className="bw-guide" role="dialog" aria-label="How to bowl">
      <header><h3>How to bowl</h3><button className="primary" onClick={onClose}>Close</button></header>
      <section>
        <h4>The game</h4>
        <p>Ten frames, one to four bowlers. Two balls a frame to knock all ten pins down; three in the tenth if you strike or spare. <b>Join</b>, then <b>Start</b> when everyone is in.</p>
      </section>
      <section>
        <h4>1. Line up</h4>
        <ul>
          <li><kbd>←</kbd> <kbd>→</kbd> <b>Stand</b>: where you stand on the approach (or drag on the approach).</li>
          <li><kbd>A</kbd> <kbd>D</kbd> <b>Aim</b>: the board you roll over at the arrows (or click on the lane). A marker sits on it.</li>
          <li><kbd>W</kbd> <kbd>S</kbd> <b>Hook</b>: from straight up to a full hook, breaking left or right.</li>
        </ul>
        <p>The buttons under the lane do the same. Your line is kept for your next ball.</p>
      </section>
      <section>
        <h4>2. Swing: three presses of <kbd>Space</kbd> (or Bowl, or a click on the lane)</h4>
        <ol>
          <li><b>Start</b> the backswing. It climbs at an even pace.</li>
          <li><b>Stop</b> it. Higher is faster; let it run to the top and it goes flat out, which is the wildest.</li>
          <li><b>Let go</b> as the ball comes through the bottom. On time goes where you aimed; early pulls it left, late pushes it right, and off time either way loses some hook.</li>
        </ol>
      </section>
      <section>
        <h4>Good to know</h4>
        <ul>
          <li>Your hand is never quite steady: every ball wanders a little.</li>
          <li>The camera in the corner watches the pins; the scoresheet is under the lane (X a strike, a filled box a spare, a circle a split).</li>
          <li><kbd>Esc</kbd> closes this, and then the lane.</li>
        </ul>
      </section>
    </div>
  );
}

/** The scoresheet: a row a bowler, ten frames each with its little boxes (three in the tenth), strikes as X, spares as
 *  the box filled corner to corner, a split's first ball circled, gutters as a dash; under them the running total, and
 *  at the end the total and the best that bowler can still make. */
function Sheet({ b }: { b: Bowl }) {
  return (
    <table className="bw-sheet">
      <thead><tr><th />{Array.from({ length: 10 }, (_, f) => <th key={f} className={f === 9 ? 'ten' : ''}>{f + 1}</th>)}<th>Total</th><th title="The most this bowler can still finish on">Max</th></tr></thead>
      <tbody>
        {b.players.map((id, k) => {
          const rolls = b.rolls[k] ?? [], m = marks(rolls), s = scores(rolls), balls = markBalls(rolls), split = new Set(b.splits?.[k] ?? []);
          return (
            <tr key={id} className={b.on && b.turn === k ? 'turn' : ''}>
              <td className="who"><i className="mg-dot" style={{ background: colorOf(id) }} />{nameOf(id)}</td>
              {m.map((fm, f) => (
                <td key={f} className={`fr${f === 9 ? ' ten' : ''}${b.on && b.frame === f && b.turn === k ? ' now' : ''}`}>
                  <div className="marks">{(f === 9 ? [0, 1, 2] : [0, 1]).map((i) => {
                    const v = fm[i] ?? '', cls = v === 'X' ? 'x' : v === '/' ? 'sp' : v === '-' ? 'g' : '';
                    return <span key={i} className={`${cls}${v && v !== 'X' && v !== '/' && split.has(balls[f][i]) ? ' split' : ''}`}>{v === 'X' || v === '/' ? '' : v}</span>;
                  })}</div>
                  <div className="tot">{s[f] ?? ''}</div>
                </td>
              ))}
              <td className="sum">{[...s].reverse().find((v) => v !== null) ?? 0}</td>
              <td className="max">{bestLeft(rolls)}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

export const says = () => 'Sit and watch the lane';
