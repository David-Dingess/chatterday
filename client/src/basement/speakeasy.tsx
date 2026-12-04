// The speakeasy (scripts/basement/speakeasy.py draws it; server/basement/speakeasy.ts keeps the chips and runs the
// tables; the rules and numbers both share are in ./speakeasy-logic.ts).
//
// Drawn over the picture: the steel door (shut; its peephole slid open and a pair of eyes when somebody gives the
// password; swung open whenever anybody is in the doorway), the alley cat on the dumpster, rain in the alley when it
// rains; the roulette wheel turning in its bowl, the ball running round it on a spin, everybody's chips on the
// layout in their own colours; the cards on the blackjack table; the slot machines' reels and their dome lights
// (flashing for a jackpot); the high rollers chalked on the cashier's board; a haze of smoke under the lamps; the
// house's staff (the barman, the croupier, the dealer, the cashier), drawn as people are (./npc.tsx), each with a
// little life of their own: a breath, a blink, a look round, a reach when they serve.
//
// Click the roulette table to stand at it and bet; sit at the blackjack table, or click it to watch; sit at a slot
// machine to play it: each game opens in the room's place, filling it (as the house's arcade machine does), with a
// way back to the room (the button, or Esc). The cashier's cage for your chips, a stake when you are broke, and the
// board; the steel door for the peephole (and the password); the drums for a rimshot; the cat.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, ReactElement, ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { hooks, send, toast, useStore } from '../store';
import { useOutdoorWeather } from '../season';
import type { SpriteRow } from '../sprites';
import { marksOf, rowIndex, sheetOf, SPRITE_ROW_COUNT, SPRITE_UP } from '../sprites';
import { drawn } from './index';
import { Npc, npcLook } from './npc';
import type { FitLayout, FitProps } from './index';
import { kit } from './yardkit.tsx';
import {
  ballAt, betName, BJ_MAX, BJ_MIN, BROKE, canDouble, canSplit, CHIP_COLS, colourOf, DENOMS, DROP_MS, ID, isNatural, lineOf, PAYS,
  RANKS, REEL_DONE, REEL_STOP, RED, SLOT_BETS, SPIN_MS, START, STRIPS, suitOf, SUITS, SYMBOLS, total, WHEEL, wheelAngle,
} from './speakeasy-logic';
import type { Bj, Hand, Roul, Slot, Speak } from './speakeasy-logic';
import { LAYOUT } from './speakeasy.gen';
import './speakeasy.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const ROUL = T.roulette as { table: number[]; wheel: number[]; layout: number[]; spots: number[] };
const BJT = T.bj as { table: number[]; shoe: number[]; circles: number[][]; seats: number[]; dealer: number[]; felt: number[] };
const SLOTS = T.slots as { box: number[]; reels: number[]; light: number[]; cup: number[]; seat: number }[];
const PEEP = T.peep as { frame: number[]; box: number[]; inside: number[]; outside: number[]; z: number };
const [DW, DH] = T.sheets.door as number[];
const [CW, CH] = T.sheets.cat as number[];
const FRONT_Y = PEEP.z;
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const speak = () => useStore.getState().fits[ID] as Speak | undefined;
const nameOf = (id: string, fb = 'Somebody') => useStore.getState().users[id]?.name ?? fb;
const fmt = (n: number) => Math.round(n).toLocaleString();
const hash = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; return h; };

// ── the staff: made up as people are, dressed for the job ──
const STAFF = T.staff as Record<'barman' | 'croupier' | 'dealer' | 'cashier', number[]>;
const WHITE_SHIRT = '#ecebe4';
const BARMAN = npcLook(4101, {
  body: 'medium', height: 'medium', skin: '#e8b792', hair: { style: 'slick', color: '#2e2228' }, facial: { style: 'moustache', color: '#2e2228' },
  // (a plain moustache, dark eyes and level brows: a handlebar's tips curl up beside the eyes, and under thick brows,
  //  with the seed's pale brown eyes, they read as tears running down his cheeks)
  eyes: 'default', eyeColor: '#261c2e', brows: 'regular', mouth: 'smile', marks: 'none', glasses: 'none', top: { kind: 'vest', color: '#1e1e24', pattern: 'plain', color2: WHITE_SHIRT },
  bottom: { kind: 'trousers', color: '#1e1e24' }, shoes: { kind: 'smart', color: '#1a1a20' }, extras: ['bowtie'],
}, '#a8262e');
const CROUPIER = npcLook(4102, {
  body: 'slim', height: 'tall', skin: '#c08a5e', hair: { style: 'neat', color: '#9a9aa4' }, facial: { style: 'moustache', color: '#9a9aa4' },
  brows: 'regular', mouth: 'neutral', marks: 'none', glasses: 'none', top: { kind: 'vest', color: '#2f4a38', pattern: 'plain', color2: WHITE_SHIRT },
  bottom: { kind: 'trousers', color: '#1e1e24' }, shoes: { kind: 'smart', color: '#1a1a20' }, hat: { kind: 'visor', color: '#2a9a5a' }, extras: ['bowtie'],
}, '#1a1a20');
const DEALER = npcLook(4103, {
  body: 'broad', height: 'medium', skin: '#7e4e30', hair: { style: 'fade', color: '#1d1a20' }, facial: { style: 'trim', color: '#1d1a20' },
  brows: 'regular', mouth: 'smirk', marks: 'none', glasses: 'none', top: { kind: 'vest', color: '#7a1a1e', pattern: 'plain', color2: WHITE_SHIRT },
  bottom: { kind: 'trousers', color: '#1e1e24' }, shoes: { kind: 'smart', color: '#1a1a20' }, hat: { kind: 'visor', color: '#2a9a5a' }, extras: ['bowtie'],
}, '#1a1a20');
const CASHIER = npcLook(4104, {
  body: 'hourglass', height: 'short', skin: '#f2c4a2', hair: { style: 'bob', color: '#1d1a20' }, facial: { style: 'none', color: '#1d1a20' },
  eyes: 'lashes', brows: 'arched', mouth: 'smile', marks: 'none', glasses: 'none', top: { kind: 'vest', color: '#3a2a52', pattern: 'plain', color2: WHITE_SHIRT },
  bottom: { kind: 'longskirt', color: '#3a2a52' }, shoes: { kind: 'smart', color: '#1a1a20' }, extras: ['necklace', 'earrings'],
}, '#f4f0e8');

/** What one of the staff is doing just now: mostly standing easy (a breath in and out), now and then a blink, a look to
 *  one side or the other (or, for the barman, round at the bottles), a wipe of the counter; reaching across for a
 *  moment when they have just served somebody. Worked out from the clock alone, so every page shows the same. */
function life(who: string, seed: number, pn: number, shelf = false): { row: SpriteRow; first: number; frames: number; ms: number; flip: boolean } {
  const sv = served[who];
  if (sv && pn - sv.at < 1500) return { row: 'reach', first: 2, frames: 2, ms: 380, flip: sv.right };
  const t = Date.now() + seed * 977;
  const slot = Math.floor(t / 4200), into = t % 4200, h = hash(slot * 131 + seed) % 100;
  if (h < 10 && into < 1900) return { row: 'walk_left', first: 3, frames: 1, ms: 500, flip: false };
  if (h < 20 && into < 1900) return { row: 'walk_right', first: 3, frames: 1, ms: 500, flip: false };
  if (shelf && h < 30 && into < 2600) return { row: 'walk_up', first: 3, frames: 1, ms: 500, flip: false };
  if (h >= 30 && h < 38 && into < 1600) return { row: 'reach', first: 2, frames: 2, ms: 300, flip: h % 2 === 0 };
  if (h % 3 === 0 && into > 3000 && into < 3160) return { row: 'idle', first: 2, frames: 1, ms: 500, flip: false };
  return { row: 'idle', first: 0, frames: 2, ms: 1100, flip: false };
}

/** A game in the room's place: over the whole of the room's panel (the house's .gr-overlay, as the arcade machine's
 *  view and the game room's games are), its picture scaled up to fill it, crisp. */
function Full({ children }: { children: ReactNode }) {
  return createPortal(
    <div className="gr-overlay sp-full" onClick={(e) => e.stopPropagation()} onPointerDown={(e) => e.stopPropagation()}>
      <div className="gr-box sp-fullbox"><Fit>{children}</Fit></div>
    </div>,
    document.querySelector('.main-view') ?? document.body,
  );
}
/** Scales what it holds to fill the space it is given (keeping its shape), centred. */
function Fit({ children }: { children: ReactNode }) {
  const outer = useRef<HTMLDivElement>(null), inner = useRef<HTMLDivElement>(null);
  const [fit, setFit] = useState({ k: 1, w: 0, h: 0 });
  useLayoutEffect(() => {
    const o = outer.current, i = inner.current;
    if (!o || !i) return;
    const go = () => {
      const w = i.offsetWidth, h = i.offsetHeight;
      if (!w || !h || !o.clientWidth || !o.clientHeight) return;
      const k = Math.max(0.6, Math.min(o.clientWidth / w, o.clientHeight / h, 6));
      setFit((f) => (Math.abs(f.k - k) < 0.005 && f.w === w && f.h === h ? f : { k, w, h }));
    };
    const ro = new ResizeObserver(go);
    ro.observe(o); ro.observe(i); go();
    return () => ro.disconnect();
  }, []);
  return (
    <div ref={outer} className="sp-fit">
      <div className="sp-fitbox" style={{ width: fit.w * fit.k, height: fit.h * fit.k }}>
        <div ref={inner} className="sp-fitin" style={{ transform: `scale(${fit.k})` }}>{children}</div>
      </div>
    </div>
  );
}

// ── the server's clock: how far mine is ahead of it, the least of the last few readings ──
let skew = 0;
const skews: { v: number; at: number }[] = [];
function heardNow(n: number) {
  const t = Date.now();
  skews.push({ v: t - n, at: t });
  while (skews.length > 24 || (skews.length > 3 && t - skews[0].at > 120_000)) skews.shift();
  skew = Math.min(...skews.map((s) => s.v));
}
const now = () => Date.now() - skew;

// ── sounds: small, and only for whoever is here ──
const here = () => useStore.getState().presence[myId()]?.floor === ID;
const snd = () => (here() ? kit(ID, true) : null);
function chipSound() { const k = snd(); if (!k) return; k.tone(k.now, 2600, 1900, 0.05, 0.04, 'triangle'); k.burst(k.now, 0.03, 'highpass', 4000, 0.05); }
function cardSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.06, 'bandpass', 3000, 0.09); }
function ballSound() {
  const k = snd(); if (!k) return;
  for (let i = 0; i < 46; i++) { const t = k.now + (DROP_MS / 1000) * Math.pow(i / 46, 0.75); k.burst(t, 0.03, 'bandpass', 3200 - i * 25, 0.025 + (i > 34 ? 0.03 : 0)); }
  k.tone(k.now + DROP_MS / 1000, 1900, 1400, 0.08, 0.05, 'triangle');
}
function reelSound() {
  const k = snd(); if (!k) return;
  for (let i = 0; i < 26; i++) k.burst(k.now + i * 0.09, 0.02, 'bandpass', 1800, 0.03);
  for (const t of REEL_STOP) k.tone(k.now + t / 1000, 300, 120, 0.12, 0.12, 'square');
}
function winSound(big: boolean) {
  const k = snd(); if (!k) return;
  const n = big ? 24 : 6;
  for (let i = 0; i < n; i++) k.tone(k.now + i * 0.11, i % 2 ? 1568 : 2093, i % 2 ? 1560 : 2090, 0.18, 0.04, 'triangle');
}
function rimSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'bandpass', 1800, 0.25); k.burst(k.now + 0.16, 0.1, 'bandpass', 1800, 0.22); k.tone(k.now + 0.16, 90, 50, 0.2, 0.2); k.burst(k.now + 0.42, 1.2, 'highpass', 6000, 0.12); }
function meow(hiss: boolean) { const k = snd(); if (!k) return; if (hiss) k.burst(k.now, 0.7, 'highpass', 3000, 0.08); else { k.tone(k.now, 700, 1100, 0.18, 0.04, 'sawtooth'); k.tone(k.now + 0.18, 1100, 600, 0.3, 0.04, 'sawtooth'); } }
function dingSound() { const k = snd(); if (!k) return; k.tone(k.now, 2400, 2390, 1.2, 0.06); k.tone(k.now, 4810, 4800, 0.6, 0.015); }
function slideSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.18, 'lowpass', 900, 0.15); k.tone(k.now + 0.17, 200, 160, 0.06, 0.08, 'square'); }

/** What has just happened, as heard: to draw for a moment. */
const pws: { at: number; by: string; name: string; text: string; remark: string }[] = [];
const rims: number[] = [];
const dings: number[] = [];
let catMood = { at: 0, mood: 0 };
const jackpots: { m: number; at: number }[] = [];
/** When each of the staff last reached across to serve somebody, and which way (true: toward our right). */
const served: Record<string, { at: number; right: boolean }> = {};
const serve = (who: string, right: boolean) => { served[who] = { at: performance.now(), right }; };
let bump = () => {};
let lastSlotSeen = [0, 0, 0];
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  const pn = performance.now();
  const mine = d.by === myId();
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'chip') chipSound();
  if (d.op === 'spin') { ballSound(); serve('croupier', false); }
  if (d.op === 'deal' || d.op === 'card') { cardSound(); serve('dealer', (performance.now() / 700) % 2 < 1); }
  if (d.op === 'pull') reelSound();
  if (d.op === 'jackpot') {
    jackpots.push({ m: Number(d.m) || 0, at: pn + REEL_DONE });
    window.setTimeout(() => { winSound(true); if (here()) toast(`JACKPOT! ${String(d.name ?? 'Somebody')} hits three sevens for ${fmt(Number(d.win) || 0)} chips!`); bump(); }, REEL_DONE);
  }
  if (d.op === 'pw') {
    pws.push({ at: pn, by: String(d.by ?? ''), name: String(d.name ?? 'Somebody'), text: String(d.text ?? ''), remark: String(d.remark ?? '') });
    if (pws.length > 3) pws.shift();
    slideSound();
    if (mine) {
      toast(`The peephole: "${String(d.remark ?? '')}"`);
      window.setTimeout(() => walkTo(PEEP.inside[0], PEEP.inside[1]), 600);
    }
  }
  if (d.op === 'rim') { rims.push(pn); if (rims.length > 3) rims.shift(); rimSound(); }
  if (d.op === 'cat') { catMood = { at: pn, mood: Number(d.mood) || 0 }; meow(catMood.mood === 2); }
  if (d.op === 'ding') { dings.push(pn); if (dings.length > 3) dings.shift(); dingSound(); serve('cashier', false); }
  if (d.op === 'staked') serve('cashier', true);
  if (d.op === 'staked' && here()) toast(mine ? 'The cashier slides you 100 chips. "On the house. Once."' : `The cashier stakes ${String(d.name ?? 'somebody')} 100 chips.`);
  bump();
});

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
const seatAt = (n: number) => { const q = SEATS[n], at = drawn.get(myId()); return mySeat() === n && !!at && Math.abs(at.x - q.x) < 2 && Math.abs(at.y - q.y) < 2; };
const walkTo = (x: number, y: number) => { const at = drawn.get(myId()); if (!at || Math.hypot(at.x - x, at.y - y) > 6) send({ t: 'place', place: 'here', x, y }); };
const sitAt = (n: number) => { const q = SEATS[n]; if (mySeat() !== n) send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${n}` }); };
let waiting = 0;
function when(ok: () => boolean, then: () => void, ms = 15_000) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    if (k !== waiting || performance.now() - t0 > ms) { window.clearInterval(iv); return; }
    if (ok()) { window.clearInterval(iv); then(); }
  }, 120);
}
const near = (at: number[], r = 18) => () => { const p = drawn.get(myId()); return !!p && Math.hypot(p.x - at[0], p.y - at[1]) < r; };
/** Whose seat is it: anybody sat in seat n (or on their way). */
function seatTaken(n: number) {
  const s = useStore.getState(), me = myId();
  return Object.entries(s.presence).some(([id, p]) => id !== me && p && p.state !== 'offline' && p.floor === ID && p.place === 'here' && p.at?.seat === `b${n}`);
}

const SAYS: Record<number, string> = {};
for (const n of T.stools as number[]) SAYS[n] = 'Sit at the bar';
SLOTS.forEach((m, k) => { SAYS[m.seat] = `Play the ${['red', 'blue', 'green'][k]} slot machine`; });
BJT.seats.forEach((n, k) => { SAYS[n] = `Sit at the blackjack table (seat ${k + 1})`; });
for (const n of T.booths as number[]) SAYS[n] = 'Sit in a velvet booth';
SAYS[T.crate as number] = 'Sit on the milk crate in the alley';
export const says = (seat: number) => SAYS[seat];

/** My chips just now (a pull's win shown only once its reels have stopped). */
function myChips(st: Speak, me: string, t: number) {
  let n = st.chips[me] ?? START;
  for (const s of st.slots) if (s.spin && s.spin.by === me && t - s.spin.at < REEL_DONE) n -= s.spin.win;
  return n;
}

/** A frame each animation frame while mounted (the wheel and the reels move smoothly). */
function useFrame() {
  const [, set] = useState(0);
  useEffect(() => {
    let id = 0;
    const go = () => { set((n) => (n + 1) % 1_000_000); id = window.requestAnimationFrame(go); };
    id = window.requestAnimationFrame(go);
    return () => window.cancelAnimationFrame(id);
  }, []);
}

type Panel = '' | 'roul' | 'bj' | 'cage' | 'peep' | `slot${number}`;

export function Room({ layout, mini, seated }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Speak | undefined;
  const me = useStore((s) => s.me);
  const presence = useStore((s) => s.presence);
  const users = useStore((s) => s.users);
  const wx = useOutdoorWeather();
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<Panel>('');
  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 100);
    return () => { window.clearInterval(t); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const uid = me?.id ?? '';
  const mine = presence[uid];
  const goal = mine?.floor === ID && mine?.place === 'here' ? mine?.at?.seat ?? '' : '';
  const goalN = Number(/^b(\d+)$/.exec(goal)?.[1] ?? -1);

  // at the roulette table (stood at one of its places, or its view open): in its game; walked off: out of it
  useEffect(() => {
    if (mini) return;
    let lastAsk = 0;
    const iv = window.setInterval(() => {
      const s = speak(), u = myId();
      if (!s || !u || !here()) return;
      const p = useStore.getState().presence[u];
      const g = Number(/^b(\d+)$/.exec(p?.place === 'here' ? p.at?.seat ?? '' : '')?.[1] ?? -1);
      const at = ROUL.spots.includes(g) || openPanel === 'roul';
      const inIt = s.roul.players.some((x) => x.uid === u);
      if (at === inIt || performance.now() - lastAsk < 2500) return;
      lastAsk = performance.now();
      send({ t: 'fit', id: ID, op: at ? 'rjoin' : 'rleave' });
    }, 700);
    return () => window.clearInterval(iv);
  }, [mini]);
  // sat at blackjack: in that seat, and the table open; up from it: out of it
  const bjSeat = BJT.seats.indexOf(goalN);
  useEffect(() => {
    if (mini || bjSeat < 0) return;
    const t0 = performance.now();
    const iv = window.setInterval(() => {
      if (performance.now() - t0 > 120_000) { window.clearInterval(iv); return; }
      if (!seatAt(BJT.seats[bjSeat])) return;
      window.clearInterval(iv);
      const s = speak();
      if (s && s.bj.seats[bjSeat]?.uid !== myId()) send({ t: 'fit', id: ID, op: 'bjsit', seat: bjSeat });
      setPanel('bj');
    }, 250);
    return () => window.clearInterval(iv);
  }, [mini, bjSeat, goal]);
  // at a slot machine: its view open; up from it: free it
  const slotN = SLOTS.findIndex((m) => m.seat === goalN);
  useEffect(() => {
    if (mini || slotN < 0) return;
    const t0 = performance.now();
    const iv = window.setInterval(() => {
      if (performance.now() - t0 > 120_000) { window.clearInterval(iv); return; }
      if (!seatAt(SLOTS[slotN].seat)) return;
      window.clearInterval(iv);
      setPanel(`slot${slotN}`);
    }, 250);
    return () => window.clearInterval(iv);
  }, [mini, slotN, goal]);
  useEffect(() => {
    if (mini) return;
    let lastAsk = 0;
    const iv = window.setInterval(() => {
      const s = speak(), u = myId();
      if (!s || !u || !here() || performance.now() - lastAsk < 2500) return;
      const p = useStore.getState().presence[u];
      const g = p?.place === 'here' ? p.at?.seat ?? '' : '';
      const k = s.bj.seats.findIndex((x) => x?.uid === u);
      if (k >= 0 && g !== `b${BJT.seats[k]}`) { lastAsk = performance.now(); send({ t: 'fit', id: ID, op: 'bjleave' }); }
      const m = s.slots.findIndex((x) => x.uid === u);
      if (m >= 0 && g !== `b${SLOTS[m].seat}`) { lastAsk = performance.now(); send({ t: 'fit', id: ID, op: 'slotleave', m }); }
    }, 1000);
    return () => window.clearInterval(iv);
  }, [mini]);
  // a panel follows me: shut when I go up from the seat it is for
  useEffect(() => {
    if (panel.startsWith('slot') && slotN < 0) setPanel('');
  }, [panel, slotN]);
  openPanel = panel;

  // a panel or a game: shut by Esc; the small panels (the cage, the peephole) by a click outside them too (not the
  // games, which fill the room: a click in the chat beside one must not shut it)
  useEffect(() => {
    if (!panel) return;
    const small = panel === 'cage' || panel === 'peep';
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (small && !el?.closest?.('.sp-panel, .sp-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);
  // the barman: a drink fetched at the bar has him reach across with it
  const lastDrink = useRef<Record<string, number>>({});
  useEffect(() => {
    const [bx] = STAFF.barman;
    for (const [id, p] of Object.entries(presence)) {
      const since = Number(p?.drink?.since ?? 0);
      if (!since || p?.floor !== ID) continue;
      const was = lastDrink.current[id];
      lastDrink.current[id] = since;
      if (was !== undefined && was !== since) { const q = drawn.get(id); serve('barman', !!q && q.x > bx); }
    }
  }, [presence]);

  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const W = layout.w, H = layout.h;

  // the door: open for anybody in the doorway; its peephole slid open while somebody gives the password
  const [px, py] = PEEP.frame;
  const doorMid = px + DW / 2;
  let open = false;
  for (const [id, q] of drawn) if (presence[id]?.floor === ID && Math.abs(q.x - doorMid) < 16 && q.y > FRONT_Y - 22 && q.y < FRONT_Y + 14) open = true;
  const lastPw = pws[pws.length - 1];
  const peeping = !!lastPw && pn - lastPw.at < 3200;
  const doorF = open ? 2 : peeping || panel === 'peep' ? 1 : 0;
  const amOutside = (drawn.get(uid)?.y ?? 0) > FRONT_Y;

  // the cat: sitting, now and then a flick of the tail or a look round; startled when somebody bothers it
  const [catX, catY] = T.cat as number[];
  const since = pn - catMood.at;
  const catF = since < 2600 ? [1, 2, 3][catMood.mood] : ((pn / 1000) % 9 < 0.8 ? 1 : (pn / 1000) % 13 > 11.5 ? 2 : 0);

  const clickDoor = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (!amOutside) { walkTo(PEEP.outside[0], PEEP.outside[1]); return; }
    walkTo(PEEP.outside[0], PEEP.outside[1]);
    setPanel('peep');
  };
  const clickRoulette = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (!ROUL.spots.includes(mySeat())) {
      const at = drawn.get(uid);
      const free = ROUL.spots.filter((n) => !seatTaken(n)).sort((a, b) => (at ? Math.hypot(SEATS[a].x - at.x, SEATS[a].y - at.y) - Math.hypot(SEATS[b].x - at.x, SEATS[b].y - at.y) : 0));
      if (free.length) sitAt(free[0]);
    }
    send({ t: 'fit', id: ID, op: 'rjoin' });
    setPanel('roul');
  };
  const clickCage = (e: ReactMouseEvent) => {
    e.stopPropagation();
    walkTo(T.cageFoot[0], T.cageFoot[1]);
    send({ t: 'fit', id: ID, op: 'chips' });
    setPanel((p) => (p === 'cage' ? '' : 'cage'));
  };
  const clickDrums = (e: ReactMouseEvent) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'rim' }); };
  const clickCat = (e: ReactMouseEvent) => {
    e.stopPropagation();
    walkTo(catX, FRONT_Y + 34);
    when(near([catX, FRONT_Y + 34], 30), () => send({ t: 'fit', id: ID, op: 'cat' }));
  };

  const lastRim = rims.length ? pn - rims[rims.length - 1] : 1e9;
  const lastDing = dings.length ? pn - dings[dings.length - 1] : 1e9;
  const raining = wx?.kind === 'rain' || wx?.kind === 'storm';
  const lamps = T.lamps as number[][];
  const board = T.board as number[];

  return (
    <>
      {/* the steel door */}
      <i className="sp-door" style={{ left: px, top: py, width: DW, height: DH, zIndex: FRONT_Y - 1, backgroundSize: `${DW * 3}px ${DH}px`, backgroundPositionX: -doorF * DW }} />
      {/* the cat on the dumpster */}
      <i className="sp-cat" style={{ left: catX - CW / 2, top: catY - CH + 1, width: CW, height: CH, zIndex: FRONT_Y + 27, backgroundSize: `${CW * 4}px ${CH}px`, backgroundPositionX: -catF * CW }} />
      {since < 2600 && <b className="sp-say" style={{ left: catX, top: catY - CH - 4, zIndex: 3400 }}>{['Mrrp?', 'Mrrow.', 'HSSSS!'][catMood.mood]}</b>}
      {/* the roulette wheel in its bowl, and the chips on the layout */}
      <TableWheel r={st.roul} />
      <TableChips r={st.roul} />
      {/* the cards on the blackjack table */}
      <TableCards bj={st.bj} />
      {/* the slot machines: their reels, their lights */}
      {SLOTS.map((m, k) => <MachineFace key={k} k={k} m={m} s={st.slots[k]} t={t} pn={pn} />)}
      {/* the high rollers, chalked on the board */}
      <div className="sp-board" style={{ ...box(board), zIndex: 30 }}>
        <b>HIGH ROLLERS</b>
        {st.rich.slice(0, 5).map((r) => <span key={r.uid}><em>{(users[r.uid]?.name ?? r.name).slice(0, 8)}</em><i>{r.n >= 10_000 ? `${Math.floor(r.n / 1000)}K` : r.n}</i></span>)}
      </div>
      {/* smoke under the lamps */}
      {lamps.map(([x, y], j) => <i key={`hz${j}`} className="sp-haze" style={{ left: x - 30, top: y - 30, zIndex: 2984, animationDelay: `${-j * 3.7}s`, animationDuration: `${17 + (hash(j) % 9)}s` }} />)}
      {/* the staff, drawn as people are, behind their counters and tables */}
      <Npc who={BARMAN} x={STAFF.barman[0]} y={STAFF.barman[1]} {...life('barman', 11, pn, true)} />
      <Npc who={CROUPIER} x={STAFF.croupier[0]} y={STAFF.croupier[1]} {...life('croupier', 23, pn)} />
      <Npc who={DEALER} x={STAFF.dealer[0]} y={STAFF.dealer[1]} {...life('dealer', 37, pn)} />
      <Npc who={CASHIER} x={STAFF.cashier[0]} y={STAFF.cashier[1]} {...life('cashier', 51, pn)} />
      {lastRim < 1800 && <b className="sp-say" style={{ left: T.drums[0] + 20, top: T.drums[1] - 4, zIndex: 3400 }}>ba-dum tss!</b>}
      {lastDing < 1600 && <b className="sp-say" style={{ left: T.bell[0], top: T.bell[1] - 12, zIndex: 3400 }}>ding!</b>}
      {lastPw && pn - lastPw.at < 4200 && (
        <b className="sp-pw" style={{ left: doorMid, top: py - 18, zIndex: 3400 }}><span>{lastPw.name}: “{lastPw.text || '…'}”</span><em>“{lastPw.remark}”</em></b>
      )}
      {/* steam off the grate in the alley; smoke from the chimney next door */}
      {[0, 1, 2].map((j) => <i key={`st${j}`} className="sp-steam" style={{ left: T.grate[0] - 9, top: T.grate[1] - 10, zIndex: T.grate[1] + 1, animationDelay: `${-j * 1.5}s` }} />)}
      {[0, 1, 2].map((j) => <i key={`sm${j}`} className="sp-smoke" style={{ left: T.smoke[0] - 4, top: T.smoke[1] - 6, zIndex: 40, animationDelay: `${-j * 2.2}s` }} />)}
      {/* rain in the alley */}
      {raining && <i className={`sp-rain${wx?.kind === 'storm' ? ' hard' : ''}`} style={{ left: 0, top: FRONT_Y + 1, width: W, height: H - FRONT_Y - 1, zIndex: 2986 }} />}
      {/* what can be clicked */}
      {!mini && <>
        <i className="sp-hot sp-panelhot" title={st.roul.phase === 'spin' ? 'The roulette wheel is spinning: click to watch' : 'The roulette table: stand at it and lay your chips'} style={{ ...box(ROUL.table), zIndex: 2991 }} onClick={clickRoulette} />
        <i className="sp-hot sp-panelhot" title="The blackjack table: click to watch, or sit on a stool to play" style={{ ...box([BJT.felt[0] - 34, BJT.felt[1] - 26, 68, 50]), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'bj' ? '' : 'bj')); }} />
        <i className="sp-hot sp-panelhot" title="The cashier's cage: your chips, a stake if you're broke, and the high rollers" style={{ ...box(T.cage), zIndex: 2991 }} onClick={clickCage} />
        <i className="sp-hot sp-panelhot" title={amOutside ? 'The steel door: knock at the peephole' : 'The steel door: out into the alley'} style={{ ...box(PEEP.box), zIndex: 2991 }} onClick={clickDoor} />
        {SLOTS.map((m, k) => (
          <i key={`sh${k}`} className="sp-hot sp-panelhot" title={`The ${['red', 'blue', 'green'][k]} slot machine: ${mySeat() === m.seat ? 'back to it' : seatTaken(m.seat) ? 'watch it' : 'sit and play'}`}
            style={{ ...box(m.box), zIndex: 2991 }}
            onClick={(e) => { e.stopPropagation(); if (mySeat() === m.seat || seatTaken(m.seat)) setPanel(`slot${k}`); else sitAt(m.seat); }} />
        ))}
        <i className="sp-hot" title="The drums: give us a rimshot" style={{ ...box(T.drums), zIndex: 2991 }} onClick={clickDrums} />
        <i className="sp-hot" title="The alley cat" style={{ ...box([catX - 9, catY - CH - 2, 18, CH + 4]), zIndex: 2991 }} onClick={clickCat} />
      </>}
      {!mini && panel === 'roul' && <Full><RouletteView st={st} me={uid} onClose={() => setPanel('')} /></Full>}
      {!mini && panel === 'bj' && <Full><BlackjackView st={st} me={uid} t={t} seated={seated} onClose={() => setPanel('')} /></Full>}
      {!mini && panel.startsWith('slot') && <Full><SlotView st={st} me={uid} k={Number(panel.slice(4))} onClose={() => setPanel('')} /></Full>}
      {!mini && panel === 'cage' && <CageView st={st} me={uid} t={t} onClose={() => setPanel('')} />}
      {!mini && panel === 'peep' && <PeepView onClose={() => setPanel('')} />}
    </>
  );
}
/** The panel open on this page (for the roulette check, which runs outside the render). */
let openPanel: Panel = '';

// ══════════ in the room, small ══════════

/** The wheel in its bowl on the table: turning, the ball running round it on a spin. */
function TableWheel({ r }: { r: Roul }) {
  useFrame();
  const tt = now();
  // (the picture leaves only a dark well here: its middle is the middle of the dot at (cx, cy), half a dot in, and the
  // wheel is drawn a dot bigger than the old painted one, so it fills the well with nothing showing round it)
  const [cx0, cy0, rr0, ry0] = ROUL.wheel;
  const cx = cx0 + 0.5, cy = cy0 + 0.5, rr = rr0 + 1, ky = ry0 / rr0, ry = rr * ky, E = 1.5;
  const w = wheelAngle(tt);
  const spinning = (r.phase === 'spin' || r.phase === 'pay') && r.n !== null;
  const ball = spinning ? ballAt(r.at, r.n!, tt - r.at) : null;
  return (
    <svg className="sp-wheel" style={{ left: cx - rr - E, top: cy - ry - E * ky, width: (rr + E) * 2, height: (ry + E * ky) * 2, zIndex: ROUL.table[1] + ROUL.table[3] + 1 }}
      viewBox={`${-rr - E} ${-ry - E * ky} ${(rr + E) * 2} ${(ry + E * ky) * 2}`}>
      <g transform={`scale(1 ${ky})`}>
        <circle r={rr + E} fill="#2a1208" />
        <circle r={rr + 0.5} fill="#5a2a14" />
        <g transform={`rotate(${(w * 180) / Math.PI})`}>
          {WHEEL.map((n, i) => {
            const a0 = (i / 37) * Math.PI * 2 - Math.PI / 37, a1 = a0 + (Math.PI * 2) / 37;
            const R = rr, r0 = rr - 3;
            const d = `M${r0 * Math.cos(a0)},${r0 * Math.sin(a0)} L${R * Math.cos(a0)},${R * Math.sin(a0)} A${R},${R} 0 0 1 ${R * Math.cos(a1)},${R * Math.sin(a1)} L${r0 * Math.cos(a1)},${r0 * Math.sin(a1)} Z`;
            return <path key={n} d={d} fill={n === 0 ? '#1e8a3a' : RED.has(n) ? '#c8262e' : '#1a1418'} />;
          })}
          <circle r={rr - 3.2} fill="#7a4a22" />
          <circle r={rr - 5.5} fill="#a8703a" />
          {[0, 1, 2, 3].map((j) => <line key={j} x1={0} y1={0} x2={(rr - 4) * Math.cos(j * Math.PI / 2)} y2={(rr - 4) * Math.sin(j * Math.PI / 2)} stroke="#e8c870" strokeWidth={0.8} />)}
          <circle r={1.6} fill="#f6dc84" />
        </g>
        {ball && <circle cx={Math.cos(ball.a) * (rr - 1.8 - (1 - ball.r) * 3)} cy={Math.sin(ball.a) * (rr - 1.8 - (1 - ball.r) * 3)} r={0.9} fill="#ffffff" />}
      </g>
    </svg>
  );
}

/** Where on the table's printed layout each bet's chips go (as the picture draws it). */
function layoutSpot(key: string): [number, number] {
  const [x, y, w, h] = ROUL.layout;
  const zx1 = x + 5, cw = (w - 6) / 12, rh = (h - 6) / 3;
  if (key[0] === 'n') {
    const n = Number(key.slice(1));
    if (n === 0) return [x + 2.5, y + rh * 1.5];
    const i = Math.floor((n - 1) / 3), j = 2 - ((n - 1) % 3);
    return [zx1 + (i + 0.5) * cw, y + (j + 0.5) * rh];
  }
  const fy = y + rh * 3 + 3;
  const at: Record<string, number> = { d1: 2, d2: 6, d3: 10, low: 1, even: 3, red: 5, black: 7, odd: 9, high: 11 };
  if (key[0] === 'c') return [x + w + 1, y + (3 - Number(key[1]) + 0.5) * rh];
  return [zx1 + (at[key] ?? 0) * cw, fy + (key[0] === 'd' ? 0 : 1.5)];
}
function TableChips({ r }: { r: Roul }) {
  if (!r.bets.length) return null;
  const col = (u: string) => CHIP_COLS[r.players.find((p) => p.uid === u)?.col ?? (hash(u.length) % 8)];
  return (
    <>
      {r.bets.map((b, j) => {
        const [x, y] = layoutSpot(b.key);
        const k = r.bets.filter((c, i) => i < j && c.key === b.key).length;
        return <i key={`${b.uid}${b.key}`} className="sp-tchip" style={{ left: x - 1.2 + k * 0.8, top: y - 1 - k * 0.8, background: col(b.uid), zIndex: ROUL.table[1] + ROUL.table[3] + 2 }} />;
      })}
    </>
  );
}

/** Small cards on the blackjack felt, in front of each seat and the dealer. */
function TableCards({ bj }: { bj: Bj }) {
  const z = BJT.felt[1] + 13;
  const card = (c: number, x: number, y: number, key: string) => (
    <i key={key} className={`sp-tcard${c < 0 ? ' back' : ''}${c >= 0 && suitOf(c) % 3 ? ' red' : ''}`} style={{ left: x, top: y, zIndex: z }} />
  );
  const [dx, dy] = [BJT.felt[0], BJT.felt[1] + 9];
  return (
    <>
      {bj.dealer.map((c, j) => card(c, dx - bj.dealer.length * 1.6 + j * 3.2, dy, `d${j}`))}
      {bj.seats.map((s, k) => {
        if (!s) return null;
        const [cx, cy] = BJT.circles[k];
        const chips = s.bet > 0 || s.hands.length > 0;
        return (
          <span key={k}>
            {chips && <i className="sp-tchip" style={{ left: cx - 1.2, top: cy - 1, background: '#e8443a', zIndex: z }} />}
            {s.hands.map((h, hi) => h.cards.map((c, j) => card(c, cx - 3 + hi * 4 + j * 1.6, cy - 5 - j * 0.6 - hi * 0.5, `${k}-${hi}-${j}`)))}
          </span>
        );
      })}
    </>
  );
}

const SYM_COL: Record<string, string> = { cherry: '#d8262e', lemon: '#f2d23a', orange: '#f08a2a', plum: '#8a3ac8', bell: '#e8b830', bar: '#1a1a20', seven: '#e8262e' };
/** Where a reel stands at time `t` since the pull: a fraction of its strip, running down until it stops (a little
 *  past, and back) at its stop. */
function reelPos(r: number, stop: number, t: number): number {
  const end = REEL_STOP[r];
  if (t >= end + 160) return stop;
  if (t >= end) return stop + 0.18 * Math.sin(((t - end) / 160) * Math.PI);
  return stop - (end - t) * 0.018;
}
function MachineFace({ k, m, s, t, pn }: { k: number; m: { box: number[]; reels: number[]; light: number[] }; s: Slot; t: number; pn: number }) {
  const sp = s.spin;
  const since = sp ? t - sp.at : 1e9;
  const spinning = since < REEL_DONE;
  const won = !!sp && sp.win > 0 && since >= REEL_DONE && since < REEL_DONE + 5000;
  const jp = jackpots.some((j) => j.m === k && pn > j.at && pn - j.at < 12_000);
  const [rx, ry] = m.reels;
  const [lx, ly] = m.light;
  return (
    <>
      {[0, 1, 2].map((r) => {
        const stop = sp ? reelPos(r, sp.stops[r], since) : 0;
        const sym = SYMBOLS[STRIPS[r][((Math.round(stop) % 24) + 24) % 24]];
        const moving = spinning && since < REEL_STOP[r];
        return <i key={r} className={`sp-mreel${moving ? ' spin' : ''}`} style={{ left: rx + r * 4, top: ry, zIndex: 100, '--c': SYM_COL[sym] } as CSSProperties} />;
      })}
      <i className={`sp-dome${spinning ? ' spin' : ''}${won ? ' won' : ''}${jp ? ' jackpot' : ''}`} style={{ left: lx - 3, top: ly - 2.5, zIndex: 101, '--c': ['#ff8a8a', '#8ac0ff', '#9affb0'][k] } as CSSProperties} />
      {jp && <i className="sp-jackglow" style={{ left: m.box[0] - 14, top: m.box[1] - 10, width: m.box[2] + 28, height: m.box[3] + 20, zIndex: 2983 }} />}
      {(won || jp) && Array.from({ length: jp ? 10 : 4 }, (_, j) => <i key={`co${j}`} className="sp-coin" style={{ left: m.box[0] + 9 + (hash(j + k * 7) % 8), top: m.box[1] + 40, zIndex: 2988, animationDelay: `${j * 0.15}s` }} />)}
    </>
  );
}

// ══════════ the large views ══════════

function Chip({ v, col, sel, onClick }: { v: number; col?: string; sel?: boolean; onClick?: () => void }) {
  const c = col ?? ({ 5: '#e8443a', 10: '#3a7ae8', 25: '#3ab85a', 100: '#1a1a22', 500: '#a85ae8' } as Record<number, string>)[v] ?? '#f2c230';
  return (
    <button type="button" className={`sp-chip${sel ? ' sel' : ''}`} style={{ '--c': c } as CSSProperties} onClick={onClick} title={`${v} chips`}>
      <span>{v >= 1000 ? `${v / 1000}K` : v}</span>
    </button>
  );
}

/** Roulette, large: the wheel, the layout with everybody's chips, my chips to lay. */
function RouletteView({ st, me, onClose }: { st: Speak; me: string; onClose: () => void }) {
  useFrame();
  const tt = now();
  const r = st.roul;
  const [chip, setChip] = useState(25);
  const chips = myChips(st, me, tt);
  const myBets = r.bets.filter((b) => b.uid === me);
  const onIt = r.phase === 'pay' ? 0 : myBets.reduce((a, b) => a + b.amt, 0);
  const colOf = (u: string) => CHIP_COLS[r.players.find((p) => p.uid === u)?.col ?? 0];
  const lay = (key: string) => { if (r.phase === 'bet') send({ t: 'fit', id: ID, op: 'rbet', key, amt: chip }); };
  const left = r.phase === 'bet' && r.ends ? Math.max(0, r.ends - tt) : 0;
  const landed = (r.phase === 'spin' && tt - r.at >= DROP_MS + 200) || r.phase === 'pay';
  const result = landed && r.n !== null ? r.n : null;
  let say = '';
  if (r.phase === 'idle') say = 'Lay a chip to open the betting.';
  else if (r.phase === 'bet') say = r.ends ? `Place your bets: ${Math.ceil(left / 1000)} s` : 'Place your bets: the window opens with the first chip.';
  else if (r.phase === 'spin') say = result === null ? 'No more bets. The ball is rolling…' : `${result} ${colourOf(result)}!`;
  else say = `${r.n} ${colourOf(r.n ?? 0)}.`;
  const myPaid = r.paid.find((p) => p.uid === me);
  // the board: 15 x 13 cells
  const CWD = 15, CHT = 13;
  const cellOf = (key: string): [number, number, number, number] => {
    if (key === 'n0') return [0, 0, CWD, CHT * 3];
    if (key[0] === 'n') { const n = Number(key.slice(1)), i = Math.floor((n - 1) / 3), j = 2 - ((n - 1) % 3); return [CWD + i * CWD, j * CHT, CWD, CHT]; }
    if (key[0] === 'c') return [CWD * 13, (3 - Number(key[1])) * CHT, CWD, CHT];
    if (key[0] === 'd') return [CWD + (Number(key[1]) - 1) * CWD * 4, CHT * 3, CWD * 4, CHT];
    const i = ['low', 'even', 'red', 'black', 'odd', 'high'].indexOf(key);
    return [CWD + i * CWD * 2, CHT * 4, CWD * 2, CHT];
  };
  const keys = ['n0', ...Array.from({ length: 36 }, (_, i) => `n${i + 1}`), 'c1', 'c2', 'c3', 'd1', 'd2', 'd3', 'low', 'even', 'red', 'black', 'odd', 'high'];
  const won = (key: string) => result !== null && r.phase === 'pay' && (key === `n${result}` || (key[0] !== 'n' && r.bets.some((b) => b.key === key) && winsKey(key, result)));
  const label = (key: string) => (key[0] === 'n' ? key.slice(1) : key[0] === 'c' ? '2:1' : key[0] === 'd' ? betName(key) : key === 'low' ? '1-18' : key === 'high' ? '19-36' : key === 'red' || key === 'black' ? '' : betName(key).toUpperCase());
  return (
    <div className="sp-panel sp-roul full" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <header><b>Roulette</b><span className="say">{say}</span><button type="button" className="back" onClick={onClose} title="Back to the room (Esc)">Back to the room</button></header>
      {r.phase === 'bet' && r.ends > 0 && <i className="sp-timer" style={{ width: `${(left / 20_000) * 100}%` }} />}
      <div className="row">
        <BigWheel r={r} t={tt} result={result} />
        <div className="right">
          <svg className="sp-layout" viewBox={`-1 -1 ${CWD * 14 + 2} ${CHT * 5 + 2}`}>
            {keys.map((key) => {
              const [x, y, w, h] = cellOf(key);
              const n = key[0] === 'n' ? Number(key.slice(1)) : -1;
              const fill = n === 0 ? '#1e8a3a' : n > 0 ? (RED.has(n) ? '#b81e26' : '#1a1418') : '#1e6a3a';
              const mineHere = myBets.find((b) => b.key === key);
              return (
                <g key={key} className={`cell${r.phase === 'bet' ? ' hot' : ''}${won(key) ? ' won' : ''}`} onClick={() => lay(key)}>
                  <title>{`${betName(key)}: pays ${key[0] === 'n' ? 35 : key[0] === 'd' || key[0] === 'c' ? 2 : 1} to 1${mineHere ? ` (you have ${mineHere.amt} on it)` : ''}`}</title>
                  <rect x={x} y={y} width={w} height={h} fill={fill} />
                  {key === 'red' && <path d={`M${x + w / 2},${y + 2.5} l5,4 l-5,4 l-5,-4 z`} fill="#c8262e" stroke="#e8e4d4" strokeWidth={0.4} />}
                  {key === 'black' && <path d={`M${x + w / 2},${y + 2.5} l5,4 l-5,4 l-5,-4 z`} fill="#1a1418" stroke="#e8e4d4" strokeWidth={0.4} />}
                  <text x={x + w / 2} y={y + h / 2 + 2.2} className={n >= 0 ? 'num' : 'out'} transform={n === 0 ? `rotate(-90 ${x + w / 2} ${y + h / 2})` : undefined}>{label(key)}</text>
                </g>
              );
            })}
            {keys.map((key) => {
              const bs = r.bets.filter((b) => b.key === key);
              if (!bs.length) return null;
              const [x, y, w, h] = cellOf(key);
              const sum = bs.reduce((a, b) => a + b.amt, 0);
              return (
                <g key={`c${key}`} className="stack" pointerEvents="none">
                  {bs.slice(0, 4).map((b, j) => <circle key={b.uid} cx={x + w / 2 + 2 - j * 1.2} cy={y + h / 2 - j * 1.2} r={3.6} fill={colOf(b.uid)} stroke="#fff" strokeWidth={0.6} strokeDasharray="1.2 1" />)}
                  <text x={x + w / 2 + 2 - (Math.min(4, bs.length) - 1) * 1.2} y={y + h / 2 + 1.3 - (Math.min(4, bs.length) - 1) * 1.2} className="amt">{sum >= 1000 ? `${Math.floor(sum / 100) / 10}K` : sum}</text>
                </g>
              );
            })}
          </svg>
          <div className="chips">
            {DENOMS.map((v) => <Chip key={v} v={v} sel={chip === v} onClick={() => setChip(v)} />)}
            <span className="me">You: <b>{fmt(chips)}</b>{onIt ? <> · on the table <b>{fmt(onIt)}</b></> : null}</span>
            {r.phase === 'bet' && onIt > 0 && <button type="button" className="btn" onClick={() => send({ t: 'fit', id: ID, op: 'rclear' })}>Take back my chips</button>}
          </div>
        </div>
      </div>
      <div className="foot">
        <div className="players">
          {r.players.map((p) => {
            const on = r.bets.filter((b) => b.uid === p.uid).reduce((a, b) => a + b.amt, 0);
            const paid = r.paid.find((x) => x.uid === p.uid);
            return <span key={p.uid} className={p.uid === me ? 'mine' : ''}><i style={{ background: CHIP_COLS[p.col] }} />{nameOf(p.uid)}{on ? ` ${fmt(on)}` : ''}{paid ? <em className={paid.net >= 0 ? 'up' : 'down'}>{paid.net >= 0 ? ` +${fmt(paid.net)}` : ` ${fmt(paid.net)}`}</em> : null}</span>;
          })}
        </div>
        <div className="last" title="The last numbers">{r.last.map((n, j) => <i key={j} className={colourOf(n)}>{n}</i>)}</div>
      </div>
      {myPaid && r.phase === 'pay' && <p className={`sp-result ${myPaid.net > 0 ? 'up' : myPaid.net < 0 ? 'down' : ''}`}>{myPaid.net > 0 ? `You win ${fmt(myPaid.net)}! (${fmt(myPaid.back)} back)` : myPaid.net === 0 ? 'You break even.' : myPaid.back > 0 ? `${fmt(myPaid.back)} back: down ${fmt(-myPaid.net)}.` : 'The house takes it.'}</p>}
      <p className="tip">{isBroke(st, me, chips) ? 'Out of chips? The cashier stakes anybody broke, once a day.' : 'Click a box to lay the chip you picked; again for more. Numbers pay 35 to 1, dozens and columns 2 to 1, the rest even.'}</p>
    </div>
  );
}
const winsKey = (key: string, n: number) => {
  if (n === 0) return false;
  switch (key) {
    case 'red': return RED.has(n); case 'black': return !RED.has(n); case 'odd': return n % 2 === 1; case 'even': return n % 2 === 0;
    case 'low': return n <= 18; case 'high': return n >= 19; case 'd1': return n <= 12; case 'd2': return n > 12 && n <= 24; case 'd3': return n > 24;
    case 'c1': return n % 3 === 1; case 'c2': return n % 3 === 2; case 'c3': return n % 3 === 0;
  }
  return false;
};
const isBroke = (st: Speak, me: string, chips: number) => chips < BROKE && !st.roul.bets.some((b) => b.uid === me);

/** The wheel, large, for whoever is at the table. */
function BigWheel({ r, t, result }: { r: Roul; t: number; result: number | null }) {
  const R = 44;
  const w = wheelAngle(t);
  const spinning = (r.phase === 'spin' || r.phase === 'pay') && r.n !== null;
  const ball = spinning ? ballAt(r.at, r.n!, t - r.at) : null;
  const br = ball ? (R - 4) - (1 - ball.r) * 18 : 0;
  return (
    <svg className="sp-bigwheel" viewBox={`${-R - 3} ${-R - 3} ${R * 2 + 6} ${R * 2 + 6}`}>
      <circle r={R + 2.5} fill="#3a1408" stroke="#c9a13a" strokeWidth={1.2} />
      <circle r={R} fill="#5a2a14" />
      <g transform={`rotate(${(w * 180) / Math.PI})`}>
        {WHEEL.map((n, i) => {
          const a0 = (i / 37) * Math.PI * 2 - Math.PI / 37, a1 = a0 + (Math.PI * 2) / 37;
          const o = R - 5, r0 = R - 16;
          const d = `M${r0 * Math.cos(a0)},${r0 * Math.sin(a0)} L${o * Math.cos(a0)},${o * Math.sin(a0)} A${o},${o} 0 0 1 ${o * Math.cos(a1)},${o * Math.sin(a1)} L${r0 * Math.cos(a1)},${r0 * Math.sin(a1)} Z`;
          const am = (a0 + a1) / 2;
          return (
            <g key={n}>
              <path d={d} fill={n === 0 ? '#1e8a3a' : RED.has(n) ? '#c8262e' : '#1a1418'} stroke={result === n ? '#fff2a0' : '#c9a13a'} strokeWidth={result === n ? 1 : 0.3} />
              <text x={(R - 8.6) * Math.cos(am)} y={(R - 8.6) * Math.sin(am)} transform={`rotate(${(am * 180) / Math.PI + 90} ${(R - 8.6) * Math.cos(am)} ${(R - 8.6) * Math.sin(am)})`} className="wn">{n}</text>
            </g>
          );
        })}
        <circle r={R - 16} fill="#8a5428" stroke="#c9a13a" strokeWidth={0.6} />
        <circle r={R - 24} fill="#a8703a" />
        {[0, 1, 2, 3].map((j) => <g key={j} transform={`rotate(${j * 90})`}><rect x={-0.8} y={-(R - 17)} width={1.6} height={R - 19} fill="#e8c870" /><circle cy={-(R - 18)} r={1.6} fill="#f6dc84" /></g>)}
        <circle r={4} fill="#f6dc84" stroke="#8a6418" strokeWidth={0.6} />
      </g>
      {ball && <><circle cx={Math.cos(ball.a) * br + 0.5} cy={Math.sin(ball.a) * br + 0.6} r={1.9} fill="rgba(0,0,0,0.4)" /><circle cx={Math.cos(ball.a) * br} cy={Math.sin(ball.a) * br} r={1.8} fill="#fbfbf6" stroke="#a8a8a0" strokeWidth={0.3} /></>}
      {result !== null && <text className="res" y={3}>{result}</text>}
    </svg>
  );
}

/** A playing card, large. */
function Card({ c, x, y, k = 1.3 }: { c: number; x: number; y: number; k?: number }) {
  if (c < 0) return <g transform={`translate(${x} ${y}) scale(${k})`}><rect width={15} height={21} rx={1.5} className="cback" /><rect x={1.5} y={1.5} width={12} height={18} rx={1} className="cback2" /></g>;
  const red = suitOf(c) === 1 || suitOf(c) === 2;
  return (
    <g transform={`translate(${x} ${y}) scale(${k})`} className={red ? 'red' : 'blk'}>
      <rect width={15} height={21} rx={1.5} className="cface" />
      <text x={2} y={6.4} className="crank">{RANKS[c % 13]}</text>
      <text x={2} y={11.4} className="csuit">{SUITS[suitOf(c)]}</text>
      <text x={9.6} y={17.6} className="cbig">{SUITS[suitOf(c)]}</text>
    </g>
  );
}
function handText(h: Hand) {
  const v = total(h.cards);
  if (isNatural(h)) return 'Blackjack';
  if (v.n > 21) return `${v.n}, bust`;
  return v.soft && v.n < 21 ? `${v.n - 10} / ${v.n}` : String(v.n);
}
/** A bet's chips in its circle on the felt. */
/** Somebody's own face, from their character's sheet (the first idle frame's 24-dot square, as the house's portraits
 *  are cut): who sits at a seat is shown as themselves. */
function Face({ uid, x, y, size }: { uid: string; x: number; y: number; size: number }) {
  const u = useStore.getState().users[uid];
  if (!u) return null;
  let href = '', fy = 3;
  try { href = sheetOf(u); fy = marksOf(u).faceY; } catch { return null; }
  const top = rowIndex('idle') * (48 + SPRITE_UP) + SPRITE_UP + fy;
  return (
    <svg x={x} y={y} width={size} height={size} viewBox={`12 ${top} 24 24`} className="sp-face">
      <image href={href} x={0} y={0} width={384} height={(48 + SPRITE_UP) * SPRITE_ROW_COUNT} style={{ imageRendering: 'pixelated' }} preserveAspectRatio="none" />
    </svg>
  );
}
function Chipmark({ v }: { v: number }) {
  return (
    <g>
      <circle cx={25} cy={24} r={8} className="ring" />
      {v > 0 && [0, 1, 2].slice(0, Math.min(3, 1 + Math.floor(v / 100))).map((j) => <ellipse key={j} cx={25} cy={26 - j * 1.6} rx={5} ry={3} className="stackchip" />)}
    </g>
  );
}
const RESULT: Record<string, string> = { win: 'Wins', lose: 'Loses', push: 'Push', bj: 'Blackjack!', bust: 'Bust' };

/** Blackjack, large: the dealer, the five seats and their hands, and my buttons. */
function BlackjackView({ st, me, t, seated, onClose }: { st: Speak; me: string; t: number; seated: boolean[]; onClose: () => void }) {
  const bj = st.bj;
  const k = bj.seats.findIndex((s) => s?.uid === me);
  const mine = k >= 0 ? bj.seats[k]! : null;
  const chips = myChips(st, me, t);
  const [amt, setAmt] = useState(0);
  useEffect(() => { setAmt(0); }, [bj.round]);
  const myTurn = !!bj.turn && bj.turn[0] === k && bj.phase === 'play';
  const hand = myTurn ? mine!.hands[bj.turn![1]] : null;
  const dv = total(bj.dealer);
  const left = bj.ends ? Math.max(0, bj.ends - t) : 0;
  let say = '';
  if (bj.phase === 'idle') say = 'Take a stool to play. Minimum 10, maximum 500.';
  else if (bj.phase === 'bet') say = bj.ends ? `Bets: dealing in ${Math.ceil(left / 1000)} s` : 'Place your bets.';
  else if (bj.phase === 'play' && bj.turn) say = myTurn ? `Your move${mine!.hands.length > 1 ? ` (hand ${bj.turn[1] + 1})` : ''}: ${Math.ceil(left / 1000)} s` : `${bj.seats[bj.turn[0]]?.name ?? 'Somebody'} to play.`;
  else if (bj.phase === 'dealer') say = 'The dealer plays: stands on 17.';
  else if (bj.phase === 'done') say = dv.n > 21 ? 'The dealer busts.' : `The dealer has ${dv.n}.`;
  const bet = (n: number) => send({ t: 'fit', id: ID, op: 'bjbet', amt: n });
  const act = (what: string) => send({ t: 'fit', id: ID, op: 'bj', what });
  // (the keyboard for whoever's turn it is: H hit, S stand, D double, P split)
  useEffect(() => {
    if (!myTurn) return;
    const kd = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      const w = ({ h: 'hit', s: 'stand', d: 'double', p: 'split' } as Record<string, string>)[e.key.toLowerCase()];
      if (!w) return;
      e.preventDefault(); e.stopPropagation(); act(w);
    };
    window.addEventListener('keydown', kd, true);
    return () => window.removeEventListener('keydown', kd, true);
  }, [myTurn]);
  const CWD = 270, DY = 3, SY = 50;
  const seatX = (s: number) => 4 + s * 53.6;
  return (
    <div className="sp-panel sp-bj full" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <header><b>Blackjack</b><span className="say">{say}</span><button type="button" className="back" onClick={onClose} title="Back to the room (Esc)">Back to the room</button></header>
      {left > 0 && <i className="sp-timer" style={{ width: `${(left / (bj.phase === 'bet' ? 15_000 : 20_000)) * 100}%` }} />}
      <svg className="sp-felt" viewBox={`0 0 ${CWD} 116`}>
        <path d={`M0,0 H${CWD} V64 Q${CWD / 2},126 0,64 Z`} className="felt" />
        <text x={CWD / 2} y={47} className="arc">BLACKJACK PAYS 3 TO 2 · DEALER STANDS ON 17</text>
        {/* the dealer */}
        <g>
          {bj.dealer.map((c, j) => <Card key={j} c={c} x={CWD / 2 - bj.dealer.length * 11 + j * 22} y={DY} />)}
          {bj.dealer.length > 0 && <text x={CWD / 2 + bj.dealer.length * 11 + 4} y={DY + 16} className="tot dl">{bj.dealer.includes(-1) ? `${total(bj.dealer).n} showing` : dv.n > 21 ? `${dv.n} bust` : dv.n}</text>}
          <g transform={`translate(${CWD - 34} 6)`}><rect width={22} height={14} rx={1} className="shoe" /><text x={11} y={22} className="sm">{bj.left} cards</text></g>
        </g>
        {/* the seats */}
        {bj.seats.map((s, si) => {
          const x = seatX(si), turn = bj.turn?.[0] === si;
          const taken = seated[BJT.seats[si]];
          const n = s?.hands.length ?? 0, kk = n > 1 ? 0.95 : 1.25;
          return (
            <g key={si} transform={`translate(${x} ${SY})`} className={`seat${turn ? ' turn' : ''}${s?.uid === me ? ' mine' : ''}`}>
              <rect x={0} y={40} width={50} height={25} rx={2} className="plate" />
              {s ? (
                <>
                  <Face uid={s.uid} x={1.5} y={41} size={10} />
                  <text x={29} y={46.5} className="nm">{nameOf(s.uid, s.name).slice(0, 9)}</text>
                  {s.hands.map((h, hi) => {
                    const hx = n > 1 ? 1 + hi * (49 / n) : 9;
                    return (
                      <g key={hi} transform={`translate(${hx} 0)`}>
                        {h.cards.map((c, j) => <Card key={j} c={c} k={kk} x={j * (n > 1 ? 4 : 6)} y={10 - j * 2.2} />)}
                        <text x={n > 1 ? 1 : 16} y={53} className={`ht${bj.turn?.[0] === si && bj.turn?.[1] === hi ? ' on' : ''}${n > 1 ? ' sm2' : ''}`}>{h.result ? RESULT[h.result] : handText(h)}</text>
                        <text x={n > 1 ? 1 : 16} y={60} className="bet">{h.bet}{h.doubled ? ' x2' : ''}{h.paid ? ` → ${h.paid}` : ''}</text>
                      </g>
                    );
                  })}
                  {!s.hands.length && <><Chipmark v={s.bet} /><text x={25} y={57} className="bet mid">{s.bet ? `bets ${s.bet}` : 'no bet yet'}</text></>}
                </>
              ) : (
                <g className={k < 0 && !taken ? 'free' : ''} onClick={() => { if (k < 0 && !taken) sitAt(BJT.seats[si]); }}>
                  <circle cx={25} cy={24} r={8} className="ring" />
                  <text x={25} y={55} className="nm dim">{k < 0 && !taken ? 'Sit here' : taken ? '…' : 'empty'}</text>
                </g>
              )}
            </g>
          );
        })}
      </svg>
      <div className="ctl">
        {mine && (bj.phase === 'bet' || bj.phase === 'idle') && (
          <>
            {[5, 25, 100].map((v) => <Chip key={v} v={v} onClick={() => setAmt((a) => Math.min(BJ_MAX, a + v))} />)}
            <span className="amt">{amt || mine.bet || 0}</span>
            <button type="button" className="btn go" disabled={!amt || amt < BJ_MIN || amt > chips + mine.bet} onClick={() => { bet(amt); setAmt(0); }}>Bet {amt || ''}</button>
            {/* (after Bet, and always there: it used to appear before Bet and push it along, so a chip then a click on Bet hit Clear) */}
            <button type="button" className="btn" disabled={!amt} onClick={() => setAmt(0)}>Clear</button>
            {mine.last > 0 && !mine.bet && <button type="button" className="btn" disabled={mine.last > chips} onClick={() => bet(mine.last)}>Same again ({mine.last})</button>}
            {mine.bet > 0 && <button type="button" className="btn" onClick={() => bet(0)}>Take back {mine.bet}</button>}
          </>
        )}
        {myTurn && hand && (
          <>
            <button type="button" className="btn go" onClick={() => act('hit')} title="H">Hit</button>
            <button type="button" className="btn go" onClick={() => act('stand')} title="S">Stand</button>
            {canDouble(hand) && <button type="button" className="btn" disabled={hand.bet > chips} onClick={() => act('double')} title="D">Double</button>}
            {canSplit(hand, mine!.hands.length) && <button type="button" className="btn" disabled={hand.bet > chips} onClick={() => act('split')} title="P">Split</button>}
          </>
        )}
        {!mine && <span className="dim">Watching. Sit on a free stool at the table to play.</span>}
        <span className="me">You: <b>{fmt(chips)}</b></span>
      </div>
    </div>
  );
}

const SYM_DRAW: Record<string, (x: number, y: number) => ReactElement> = {
  cherry: (x, y) => <g><path d={`M${x - 1},${y - 5} q3,-3 6,-4 M${x + 2},${y - 5} q2,-1 3,-4`} stroke="#3a7a2a" strokeWidth={1} fill="none" /><circle cx={x - 2} cy={y + 1} r={3.3} fill="#d8262e" /><circle cx={x + 3.2} cy={y + 0.4} r={3.1} fill="#b81e26" /><circle cx={x - 3} cy={y} r={0.9} fill="#ffb0a0" /></g>,
  lemon: (x, y) => <g><ellipse cx={x} cy={y} rx={6} ry={4.3} fill="#f2d23a" stroke="#b89a1a" strokeWidth={0.6} /><ellipse cx={x - 2} cy={y - 1.5} rx={2} ry={1} fill="#fff4a0" /></g>,
  orange: (x, y) => <g><circle cx={x} cy={y} r={5} fill="#f08a2a" stroke="#a85a12" strokeWidth={0.6} /><circle cx={x - 1.8} cy={y - 1.8} r={1.3} fill="#ffc08a" /><path d={`M${x},${y - 5} l1.5,-1.6`} stroke="#3a7a2a" strokeWidth={1} /></g>,
  plum: (x, y) => <g><ellipse cx={x} cy={y + 0.5} rx={4.6} ry={5} fill="#7a2ab8" stroke="#3a0a6a" strokeWidth={0.6} /><ellipse cx={x - 1.6} cy={y - 1.6} rx={1.2} ry={1.6} fill="#c08af0" /></g>,
  bell: (x, y) => <g><path d={`M${x - 5},${y + 3.5} q0.8,-1 1,-4 q0.5,-4.6 4,-4.6 q3.5,0 4,4.6 q0.2,3 1,4 z`} fill="#e8b830" stroke="#8a6418" strokeWidth={0.6} /><circle cx={x} cy={y + 4.4} r={1.2} fill="#8a6418" /><path d={`M${x - 2.2},${y - 3} q0,-1 1,-1.3`} stroke="#fff4b0" strokeWidth={0.8} fill="none" /></g>,
  bar: (x, y) => <g><rect x={x - 7} y={y - 3.5} width={14} height={7} rx={1} fill="#1a1a20" stroke="#c9a13a" strokeWidth={0.6} /><text x={x} y={y + 2.1} className="symbar">BAR</text></g>,
  seven: (x, y) => <text x={x} y={y + 4.5} className="sym7">7</text>,
};

/** A slot machine, large: its reels behind the glass, the pay table, the bets and the handle. */
function SlotView({ st, me, k, onClose }: { st: Speak; me: string; k: number; onClose: () => void }) {
  useFrame();
  const tt = now();
  const s = st.slots[k];
  const [bet, setBet] = useState(5);
  const [pulled, setPulled] = useState(0);
  const sp = s.spin;
  const since = sp ? tt - sp.at : 1e9;
  const spinning = since < REEL_DONE;
  const chips = myChips(st, me, tt);
  const theirs = !!s.uid && s.uid !== me;
  const pull = () => {
    if (spinning || theirs) return;
    setPulled(performance.now());
    send({ t: 'fit', id: ID, op: 'pull', m: k, bet });
  };
  useEffect(() => {
    const kd = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); pull(); }
    };
    window.addEventListener('keydown', kd, true);
    return () => window.removeEventListener('keydown', kd, true);
  });
  const enamel = ['#a81e2e', '#1e5a8a', '#2a7a3a'][k];
  const shown = sp && since >= REEL_DONE;
  const line = sp ? lineOf(sp.stops).map((x) => SYMBOLS[x]) : [];
  const handle = performance.now() - pulled < 500 ? (performance.now() - pulled) / 500 : 0;
  const jp = jackpots.some((j) => j.m === k && performance.now() > j.at && performance.now() - j.at < 12_000);
  return (
    <div className="sp-panel sp-slot full" style={{ zIndex: 3800, '--en': enamel } as CSSProperties} onClick={(e) => e.stopPropagation()}>
      <header><b>{['The Red Duchess', 'The Blue Moon', 'The Lucky Clover'][k]}</b><span className="say">{theirs ? `${nameOf(s.uid!, s.name)} is playing this one.` : spinning ? 'Round they go…' : shown && sp!.win > 0 ? `${line.join(' ')}: pays ${fmt(sp!.win)}!` : 'Pick a bet and pull the handle (or press Space).'}</span><button type="button" className="back" onClick={onClose} title="Back to the room (Esc)">Back to the room</button></header>
      <div className="row">
        <div className={`front${jp ? ' jackpot' : ''}${shown && sp!.win > 0 && sp!.by === me ? ' won' : ''}`}>
          <svg className="reels" viewBox="0 0 66 46">
            <defs><linearGradient id="sp-glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="rgba(0,0,0,0.45)" /><stop offset="0.3" stopColor="rgba(0,0,0,0)" /><stop offset="0.7" stopColor="rgba(0,0,0,0)" /><stop offset="1" stopColor="rgba(0,0,0,0.45)" /></linearGradient>
              <clipPath id="sp-win"><rect x={0} y={0} width={66} height={46} /></clipPath></defs>
            {[0, 1, 2].map((r) => {
              const pos = sp ? reelPos(r, sp.stops[r], since) : r * 7;
              const base = Math.floor(pos), frac = pos - base;
              const moving = sp && since < REEL_STOP[r];
              return (
                <g key={r} transform={`translate(${2 + r * 21.5} 0)`} clipPath="url(#sp-win)">
                  <rect width={19} height={46} className="reel" />
                  {[-2, -1, 0, 1, 2].map((d) => {
                    const sym = SYMBOLS[STRIPS[r][(((base + d) % 24) + 24) % 24]];
                    const y = 23 + (frac - d) * 15;
                    return <g key={d} opacity={moving ? 0.8 : 1}>{SYM_DRAW[sym](9.5, y)}</g>;
                  })}
                  <rect width={19} height={46} fill="url(#sp-glass)" />
                </g>
              );
            })}
            <line x1={0} y1={23} x2={66} y2={23} className="payline" />
          </svg>
          <div className="handle" title="Pull the handle" onClick={pull}><i style={{ transform: `rotate(${Math.sin(handle * Math.PI) * 60}deg)` }} /></div>
        </div>
        <div className="paytable">
          <b>PAYS</b>
          {PAYS.map((p) => <span key={p.line}><em>{p.line.replace(/cherry/g, '🍒').replace(/lemon/g, '🍋').replace(/orange/g, '🍊').replace(/plum/g, '🟣').replace(/bell/g, '🔔').replace(/BAR/g, '▬').replace(/-/g, '·')}</em><i>×{p.pays}</i></span>)}
        </div>
      </div>
      <div className="ctl">
        {SLOT_BETS.map((v) => <Chip key={v} v={v} sel={bet === v} onClick={() => setBet(v)} />)}
        <button type="button" className="btn go big" disabled={spinning || theirs || chips < bet} onClick={pull}>Pull ({bet})</button>
        <span className="me">You: <b>{fmt(chips)}</b></span>
      </div>
      {isBroke(st, me, chips) && <p className="tip">Out of chips? The cashier stakes anybody broke, once a day.</p>}
    </div>
  );
}

/** The cashier's window: my chips, a stake if I'm broke, the bell, and the board. */
function CageView({ st, me, t, onClose }: { st: Speak; me: string; t: number; onClose: () => void }) {
  const chips = myChips(st, me, t);
  const broke = isBroke(st, me, chips);
  const stakedToday = st.staked.includes(me);
  const users = useStore.getState().users;
  return (
    <div className="sp-panel sp-cage" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <header><b>The cashier</b><span className="say">Chips, a stake, the high rollers</span><button type="button" className="x" onClick={onClose} title="Close (Esc)">×</button></header>
      <p className="bal">You have <b>{fmt(chips)}</b> chips{st.chips[me] === undefined ? ' (everybody starts with 1,000)' : ''}.</p>
      <div className="row2">
        <button type="button" className="btn go" disabled={!broke || stakedToday} title={!broke ? 'Only for the broke' : stakedToday ? 'Once a day' : 'The house stakes you 100'}
          onClick={() => send({ t: 'fit', id: ID, op: 'stake' })}>{stakedToday ? 'Staked today' : 'Ask for a stake (100)'}</button>
        <button type="button" className="btn" onClick={() => send({ t: 'fit', id: ID, op: 'ding' })}>Ring the bell</button>
      </div>
      <div className="boards">
        <div><h4>The richest</h4>{st.rich.length ? <ol>{st.rich.map((r, j) => <li key={r.uid} className={r.uid === me ? 'me' : ''}><em>{j + 1}</em><span>{users[r.uid]?.name ?? r.name}</span><b>{fmt(r.n)}</b></li>)}</ol> : <p className="none">Nobody yet.</p>}</div>
        <div><h4>Biggest single win</h4>{st.wins.length ? <ol>{st.wins.map((r, j) => <li key={r.uid} className={r.uid === me ? 'me' : ''}><em>{j + 1}</em><span>{users[r.uid]?.name ?? r.name}<u className="g">{r.game}</u></span><b>{fmt(r.n)}</b></li>)}</ol> : <p className="none">Nobody has won yet.</p>}</div>
      </div>
      <p className="tip">Play chips only, kept for good. Broke? The cashier stakes you 100, once a day.</p>
    </div>
  );
}

/** The peephole: it slides open and a pair of eyes asks for the password. */
function PeepView({ onClose }: { onClose: () => void }) {
  const [text, setText] = useState('');
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => { slideSound(); const t = window.setTimeout(() => ref.current?.focus(), 50); return () => window.clearTimeout(t); }, []);
  const go = () => { send({ t: 'fit', id: ID, op: 'pw', text: text.trim() }); onClose(); };
  return (
    <div className="sp-panel sp-peep" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
      <div className="slot"><i className="eye" /><i className="eye" /></div>
      <p>The peephole slides open. A pair of eyes looks you up and down.</p>
      <p className="q">“What's the password?”</p>
      <form onSubmit={(e) => { e.preventDefault(); go(); }}>
        <input ref={ref} value={text} maxLength={30} placeholder="whisper it" onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.stopPropagation()} />
        <button type="submit" className="btn go">Say it</button>
      </form>
    </div>
  );
}
