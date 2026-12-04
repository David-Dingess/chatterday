// The gas station at 2 AM (scripts/basement/gasstation.py draws it; server/basement/gasstation.ts keeps the pumps, the
// scratch-offs, the cups and the phone; the numbers both share are in ./gasstation-logic.ts).
//
// It is always night here, whatever the clock says: the picture is drawn lit as night, and the page lays a little more
// dark over the open ground (holes where the lamps are) so people out of the light are in the dark too.
//
// Drawn over the picture: cars and lorries going by on the highway with their lights; the radio mast's red light; moths
// round the lamps; a canopy strip light that flickers, and one digit of the price sign; the slush turning in its drums
// and the hot dogs on their rollers; steam off the coffee; the cat on the dumpster; the nozzles in their holsters, or out
// on their hoses in somebody's hand with the dollars over the pump; the colours of everybody's slushie (held like any drink, by
// the room: its layers are laid on here) and brain freeze over them; the pay phone ringing; the $20.00 Club on the board by the door; Dale, the night
// clerk, behind his counter, drawn as people are (./npc.tsx): a breath, a blink, a look round, a yawn of a stretch, a
// reach across the counter when he hands over a scratch-off.
//
// Click a pump's side to take its nozzle: the close-up opens, hold to pump, let go near $20.00. Click the clerk for a
// scratch-off (three free a day) and scratch the silver off with the pointer. Click a drum of the slushie machine for a
// cup of that flavour, or the coffee machine for a coffee; click your slushie to drink. The pay phone and the cat have a word.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent, PointerEvent as ReactPointerEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import type { SpriteRow } from '../sprites';
import { drawn, lifted } from './index';
import type { FitLayout, FitProps } from './index';
import { Npc, npcLook } from './npc';
import { kit } from './yardkit.tsx';
import {
  amountWord, CUTOFF, FLAV, FLAVOURS, FREE_TICKETS, gallons, ID, JACKPOT, money, offBy, PPG, SHOW_MS,
} from './gasstation-logic';
import type { Pump, PumpEnd, Station, Ticket } from './gasstation-logic';
import { LAYOUT } from './gasstation.gen';
import './gasstation.css';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const W = LAYOUT.w, H = LAYOUT.h;
type PumpThing = { n: number; seat: number; spot: number[]; display: number[]; hose: number[]; holster: number[]; box: number[]; side: number };
const PUMP_T = T.pumps as PumpThing[];
/** The coffee machine on the back counter (in the picture, not the layout), and where somebody stands to use it. */
const COFFEE_BOX = [137, 24, 32, 36], COFFEE_FOOT = [152, 96];
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const station = () => useStore.getState().fits[ID] as Station | undefined;
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? station()?.club[id]?.name ?? station()?.wins[id]?.name ?? 'Somebody';
const here = () => useStore.getState().presence[myId()]?.floor === ID;

// ── Dale, the night clerk: a red station vest over a grey hoodie, a navy beanie, tired eyes, two days' stubble ──
const DALE = npcLook(5201, {
  body: 'slim', height: 'medium', skin: '#e8b792', hair: { style: 'messy', color: '#553828' }, facial: { style: 'stubble', color: '#553828' },
  eyes: 'tired', brows: 'regular', mouth: 'neutral', marks: 'none', glasses: 'none', top: { kind: 'vest', color: '#c82a2a', pattern: 'plain', color2: '#8a8e98' },
  bottom: { kind: 'jeans', color: '#2b3a67' }, shoes: { kind: 'sneakers', color: '#d9d6cf' }, hat: { kind: 'beanie', color: '#2e3458' }, extras: [],
}, '#c82a2a');
let daleServed = 0;
const hashN = (n: number) => { let h = (n * 2654435761) >>> 0; h ^= h >>> 15; return h; };
/** What Dale is doing just now, from the clock alone (every page the same): mostly standing there, breathing; a blink;
 *  a look out of the window one way or down the aisles the other; now and then a stretch (arms up); reaching across
 *  the counter for a moment when he has just handed somebody a scratch-off. */
function daleLife(pn: number): { row: SpriteRow; first: number; frames: number; ms: number; flip: boolean } {
  if (pn - daleServed < 1500) return { row: 'reach', first: 2, frames: 2, ms: 380, flip: false };
  const t = Date.now(), slot = Math.floor(t / 4600), into = t % 4600, h = hashN(slot * 97 + 5) % 100;
  if (h < 12 && into < 2000) return { row: 'walk_left', first: 3, frames: 1, ms: 500, flip: false };
  if (h < 24 && into < 2000) return { row: 'walk_right', first: 3, frames: 1, ms: 500, flip: false };
  if (h < 29 && into < 1400) return { row: 'dance', first: 1, frames: 1, ms: 500, flip: false };
  if (h % 3 === 0 && into > 3200 && into < 3360) return { row: 'idle', first: 2, frames: 1, ms: 500, flip: false };
  return { row: 'idle', first: 0, frames: 2, ms: 1300, flip: false };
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
const snd = () => (here() ? kit(ID, true) : null);
function clunk() { const k = snd(); if (!k) return; k.tone(k.now, 160, 90, 0.12, 0.08, 'square'); k.burst(k.now, 0.08, 'lowpass', 600, 0.25); }
function gush() { const k = snd(); if (!k) return; k.burst(k.now, 0.16, 'bandpass', 520 + Math.random() * 80, 0.06); }
function bell() { const k = snd(); if (!k) return; k.tone(k.now, 1568, 1560, 0.9, 0.06, 'sine'); k.tone(k.now + 0.12, 2093, 2090, 1.2, 0.05, 'sine'); }
function buzz() { const k = snd(); if (!k) return; k.tone(k.now, 140, 120, 0.4, 0.06, 'sawtooth'); }
function ringSound() { const k = snd(); if (!k) return; for (let i = 0; i < 2; i++) for (let j = 0; j < 8; j++) k.tone(k.now + i * 0.5 + j * 0.045, 1300 + (j % 2) * 180, 1300 + (j % 2) * 180, 0.04, 0.025, 'square'); }
function purr() { const k = snd(); if (!k) return; for (let i = 0; i < 10; i++) k.burst(k.now + i * 0.11, 0.08, 'lowpass', 140, 0.18); }
/** A slushie's layers, in the picture held in the hand (client/src/clubhouse-drinks.png 'slushie', and the stylesheet's
 *  .actor[data-drink="slushie"] .drink::after): which rows of its 10 x 14 box each layer fills, the bottom one first, the
 *  top one in the dome over the lid. Drunk from the top, so the dome empties first and the level falls. */
const SLUSH_ROWS: [number, number][] = [[12, 14], [11, 12], [10, 11], [9, 10], [8, 9], [5, 7]];
const SLUSH_EMPTY = 'rgba(214, 232, 244, 0.85)';
const slushOf = (layers: string[]) => `linear-gradient(to bottom, ${SLUSH_ROWS.map(([a, b], k) => `${layers[k] && FLAV[layers[k]] ? FLAV[layers[k]].col : SLUSH_EMPTY} ${a}px ${b}px`).reverse().join(', ')})`;
function slurp() { const k = snd(); if (!k) return; k.burst(k.now, 0.18, 'bandpass', 1800, 0.07); k.burst(k.now + 0.12, 0.1, 'bandpass', 1200, 0.05); }
function pourSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.5, 'lowpass', 900, 0.08); }
function scratchSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.05, 'highpass', 5000, 0.05); }
function winSound(big: boolean) { const k = snd(); if (!k) return; [0, 0.1, 0.2, big ? 0.32 : -1].forEach((d, i) => { if (d >= 0) k.tone(k.now + d, [988, 1319, 1568, 2093][i], [988, 1319, 1568, 2093][i], 0.25, 0.05, 'triangle'); }); }

// ── what has been heard: results at the pumps, wins, brain freezes, the phone ──
const ends: { e: PumpEnd; at: number }[] = [];
const freezes = new Map<string, number>();
const purrs: { at: number; key: string }[] = [];
const said: { text: string; at: number; x: number; y: number; who?: string; key: number }[] = [];
let sayKey = 1;
let myTicket: Ticket | null = null;
let pets = 0;
let ticketOpen = false;
let bump = () => {};
function say(text: string, x: number, y: number, who?: string) {
  said.push({ text, at: performance.now(), x, y, who, key: sayKey++ });
  while (said.length > 6) said.shift();
  bump();
}

/** Twenty wrong numbers for whoever answers the pay phone. */
const WRONG = [
  '"Is this Gary? Tell Gary the boat is ready." Click.',
  '"Hello? Pizza? ...This isn\'t pizza." Click.',
  '"Did you leave your headlights on? Somebody did." Click.',
  '"Mom? Oh. Sorry. You sound just like her." Click.',
  '"Is your refrigerator running? Good. Keep it that way." Click.',
  '"Room 6 wants more towels." You are not the motel.',
  '"Don\'t get the hot dogs." They hang up before you can ask who this is.',
  '"Is this the radio station? I\'d like to request a song for Darlene."',
  'Heavy breathing. Then, quite clearly: "Sorry, I took the stairs." Click.',
  '"Your car\'s extended warranty—" You hang up on a recording at two in the morning.',
  '"Earl? Earl, the cows are out again." Click.',
  '"Is the slushie machine working? It\'s an emergency." Click.',
  '"I KNOW it\'s you, Kevin." Click.',
  '"Wrong number? Then why did you answer?" A fair point. Click.',
  'Somebody hums half a song, says "nope", and hangs up.',
  '"Tell the night clerk his shift ended in 2019." Click.',
  '"Hi, I\'m calling about the cat. Is the cat there?" The cat looks at you.',
  '"Can you see the radio mast from there? Is it blinking? Okay. Okay good." Click.',
  '"This is a test of the Emergency Snack System. This is only a test."',
  'A trucker\'s CB, somehow: "...breaker breaker, anybody got eyes on mile 41?"',
];

hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note') {
    if (!here()) return;
    if (d.clerk) say(String(d.text ?? ''), T.clerk.head[0], T.clerk.head[1] - 2, 'clerk');
    else toast(String(d.text ?? ''));
    return;
  }
  if (d.op === 'pumped' && d.end) {
    const e = d.end as PumpEnd;
    ends.push({ e, at: performance.now() });
    while (ends.length > 6) ends.shift();
    if (e.by === myId()) { if (e.res === 'perfect') bell(); else buzz(); }
    else if (e.res === 'perfect') bell();
    if (here() && e.res === 'perfect') toast(`${e.by === myId() ? 'You' : e.name} stopped pump ${e.k + 1} dead on $20.00!`);
    else if (here() && e.by === myId()) toast(`${money(e.cents)}: ${offBy(e.cents)}.${e.closest ? ' The closest miss yet.' : ''}`);
    bump();
  }
  if (d.op === 'ticket') daleServed = performance.now();
  if (d.op === 'ticket' && d.tk && d.tk.by === myId()) { myTicket = d.tk as Ticket; ticketOpen = true; bump(); }
  if (d.op === 'won') {
    const prize = Number(d.prize) || 0;
    if (d.by === myId()) { winSound(prize >= 50); toast(prize ? `You won ${prize >= JACKPOT ? 'THE JACKPOT: $10,000' : `$${prize}`}!` : 'No luck on that one.'); }
    else if (here() && prize >= 50) { winSound(prize >= JACKPOT); toast(`${String(d.name ?? 'Somebody')} won ${prize >= JACKPOT ? 'THE JACKPOT on a scratch-off: $10,000!' : `$${prize} on a scratch-off!`}`); }
  }
  if (d.op === 'handed' && d.by !== myId() && here()) { /* (seen as the ticket in their hand) */ }
  if (d.op === 'freeze') { freezes.set(String(d.by), performance.now()); if (d.by === myId() || here()) { const k = snd(); if (k) k.tone(k.now, 880, 440, 0.6, 0.04, 'triangle'); } bump(); }
  if (d.op === 'ring') { ringSound(); bump(); }
  if (d.op === 'answered') bump();
  if (d.op === 'line') { const ph = T.phone; say(`On the line: ${WRONG[Number(d.n) % WRONG.length]}`, ph.box[0] + ph.box[2] / 2, ph.box[1] - 2); }
  if (d.op === 'purr') { if (Number.isFinite(Number(d.pets))) pets = Number(d.pets); purrs.push({ at: performance.now(), key: `${d.by}${d.at}` }); while (purrs.length > 4) purrs.shift(); purr(); bump(); }
});

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
/** Do `then` once I have walked to `at` (given up after a while, or if I go somewhere else). */
let waiting = 0;
function whenThere(at: number[], then: () => void, near = 14) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    const p = drawn.get(myId());
    if (k !== waiting || performance.now() - t0 > 15_000) { window.clearInterval(iv); return; }
    if (p && Math.hypot(p.x - at[0], p.y - at[1]) < near) { window.clearInterval(iv); then(); }
  }, 120);
}
/** Where I stand, as the page draws me (sent with a request to use something: the server checks I am by it). */
const whereAmI = () => { const p = drawn.get(myId()); return p ? [Math.round(p.x), Math.round(p.y)] : null; };
const walkTo = (x: number, y: number, seat?: string) => {
  const at = drawn.get(myId());
  if (!at || Math.hypot(at.x - x, at.y - y) > 6 || seat) send({ t: 'place', place: 'here', x, y, ...(seat ? { seat } : {}) });
};

const SAYS: Record<number, string> = {};
(T.bench as number[]).forEach((n) => { SAYS[n] = 'Sit on the bench by the door'; });
(T.kerb as number[]).forEach((n) => { SAYS[n] = 'Sit on the kerb'; });
(T.tailgate as number[]).forEach((n) => { SAYS[n] = 'Sit on the pickup\'s tailgate'; });
SAYS[T.chair as number] = 'Sit in the clerk\'s plastic chair';
export const says = (seat: number) => SAYS[seat];

// ── the highway: what goes by, the same for everybody (from the clock: a slot every 2.6 s, some empty) ──
const SLOT = 2600;
function hsh(n: number) { let h = Math.imul(n ^ 0x9e3779b9, 0x85ebca6b); h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
type Car = { key: number; lane: number; lorry: boolean; t0: number; ms: number };
function carsAt(t: number): Car[] {
  const out: Car[] = [];
  const s0 = Math.floor(t / SLOT);
  for (let s = s0 - 6; s <= s0; s++) {
    const r = hsh(s);
    if (r > 0.42) continue;                                     // (it is quiet at two in the morning)
    const lane = hsh(s * 7 + 1) < 0.5 ? 0 : 1, lorry = hsh(s * 13 + 2) < 0.3;
    const ms = (lorry ? 9000 : 5200) + hsh(s * 3 + 5) * 2500;
    const t0 = s * SLOT + hsh(s * 5 + 3) * SLOT;
    if (t >= t0 && t < t0 + ms) out.push({ key: s, lane, lorry, t0, ms });
  }
  return out;
}

/** When each car's drive started, as an animation delay (kept, so a redraw never restarts it). */
const carDelay = new Map<number, number>();

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Station | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<'' | 'board'>('');
  const [cat, setCat] = useState(0);

  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 200);
    const c = window.setInterval(() => setCat((v) => (Math.random() < 0.35 ? 1 : 0)), 2400);
    return () => { window.clearInterval(t); window.clearInterval(c); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  // the panels: shut by Esc or a click anywhere else
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.gasstation-panel, .gasstation-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);
  // My slushie is held as anything else is (the room draws it in my hand and lifts it to my lips through its straw):
  // poured, it is what I hold; drunk to the bottom or thrown away, it is put down. Only on a change seen here, so a
  // reload neither drops it nor takes it back up once put down.
  const myLayers = me && st ? st.cups[me.id]?.layers.length ?? 0 : null;
  const holding = presence?.drink?.kind ?? '';
  const hadCup = useRef<number | null>(null);
  useEffect(() => {
    if (mini || myLayers === null) return;
    const was = hadCup.current;
    hadCup.current = myLayers;
    if (was === null) return;
    if (myLayers > was && holding !== 'slushie') send({ t: 'drink', kind: 'slushie' });
    else if (myLayers === 0 && was > 0 && holding === 'slushie') send({ t: 'drink', kind: '' });
  }, [mini, myLayers, holding]);
  // everybody's slushie in their hand shows the layers they poured, as far as they have drunk it
  const slushed = useRef(new Set<HTMLElement>());
  useEffect(() => {
    const now = new Set<HTMLElement>();
    for (const [uid, c] of Object.entries(st?.cups ?? {})) {
      const el = drawn.get(uid)?.el;
      if (!el) continue;
      const g = slushOf(c.layers);
      if (el.style.getPropertyValue('--slush') !== g) el.style.setProperty('--slush', g);
      now.add(el);
    }
    for (const el of slushed.current) if (!now.has(el)) el.style.removeProperty('--slush');
    slushed.current = now;
  });
  // walked away from my pump: its nozzle goes back
  const seatKey = presence?.floor === ID && presence?.place === 'here' ? presence?.at?.seat ?? '' : '';
  const myPumpK = st ? st.pumps.findIndex((p) => p?.by === me?.id) : -1;
  useEffect(() => {
    if (mini || myPumpK < 0) return;
    const q = PUMP_T[myPumpK];
    if (seatKey === `b${q.seat}`) return;
    const t = window.setTimeout(() => { if (mySeat() !== q.seat) send({ t: 'fit', id: ID, op: 'drop' }); }, 1500);
    return () => window.clearTimeout(t);
  }, [mini, myPumpK, seatKey]);

  if (!st) return null;
  pets = Math.max(pets, st.pets);
  const t = now();
  const pn = performance.now();
  const name = (id: string) => users[id]?.name ?? st.club[id]?.name ?? st.wins[id]?.name ?? 'Somebody';
  const myCup = me ? st.cups[me.id] : undefined;

  // ── the night over the open ground, holes where the lamps are ──
  const holes = T.holes as number[][];
  const holeIn = (r: number[]) => holes
    .filter(([x, y, rx, ry]) => x + rx > r[0] && x - rx < r[0] + r[2] && y + ry > r[1] && y - ry < r[1] + r[3])
    .map(([x, y, rx, ry]) => `radial-gradient(${rx}px ${ry}px at ${x - r[0]}px ${y - r[1]}px, rgba(0,0,0,0) 0%, rgba(0,0,0,0.35) 55%, #000 100%)`).join(', ');

  // ── the club on the board ──
  const club = Object.entries(st.club).filter(([, r]) => r.perfect > 0).sort((a, b) => b[1].perfect - a[1].perfect || a[1].name.localeCompare(b[1].name));
  const winners = Object.entries(st.wins).filter(([, w]) => w.tickets > 0).sort((a, b) => b[1].won - a[1].won);

  const takePump = (k: number) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const p = st.pumps[k], q = PUMP_T[k];
    if (p && p.by !== me?.id && p.phase !== 'done') return toast(`${name(p.by)} has pump ${q.n}.`);
    const mine = st.pumps.findIndex((x) => x?.by === me?.id);
    if (mine >= 0 && mine !== k && st.pumps[mine]!.phase === 'flow') return toast('Let go of the nozzle you have first.');
    walkTo(q.spot[0], q.spot[1], `b${q.seat}`);
    whenThere(q.spot, () => send({ t: 'fit', id: ID, op: 'take', k, me: whereAmI() }), 6);
  };
  const clickClerk = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const f = T.clerk.foot as number[];
    walkTo(f[0], f[1]);
    whenThere(f, () => send({ t: 'fit', id: ID, op: 'ticket', me: whereAmI() }), 18);
  };
  // a drum of the slushie machine: a full cup of its flavour, in my hand at once (a new cup each time)
  const clickSlush = (flav: string) => (e: ReactMouseEvent) => {
    e.stopPropagation();
    const f = T.slushie.foot as number[];
    walkTo(f[0], f[1]);
    whenThere(f, () => { pourSound(); send({ t: 'fit', id: ID, op: 'pour', f: flav, me: whereAmI() }); send({ t: 'drink', kind: 'slushie' }); }, 18);
  };
  // the coffee machine on the back counter: a coffee, held as any drink is
  const clickCoffee = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const f = COFFEE_FOOT;
    walkTo(f[0], f[1]);
    whenThere(f, () => { pourSound(); send({ t: 'drink', kind: 'coffee' }); if (station()?.cups[myId()]) send({ t: 'fit', id: ID, op: 'bin' }); }, 18);
  };
  const clickPhone = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const f = T.phone.foot as number[];
    walkTo(f[0], f[1]);
    whenThere(f, () => send({ t: 'fit', id: ID, op: 'answer', me: whereAmI() }), 16);
  };
  const clickCat = (e: ReactMouseEvent) => {
    e.stopPropagation();
    const [cx, cy] = T.cat as number[];
    const f = [cx + 8, T.dumpster[1] + T.dumpster[3] + 6];
    walkTo(f[0], f[1]);
    whenThere(f, () => send({ t: 'fit', id: ID, op: 'pet', me: whereAmI() }), 20);
    void cy;
  };
  const ringing = !!st.ring && !st.ring.by && t < st.ring.until;
  const used = st.day ? (st.used[me?.id ?? ''] ?? 0) : 0;
  const [catX, catY] = T.cat as number[];
  const purring = purrs.some((p) => pn - p.at < 2600);
  const holeRects = T.dark as number[][];

  return (
    <>
      {/* Dale, behind his counter (the counter is laid over him from the waist down) */}
      <Npc who={DALE} x={T.clerk.at[0]} y={T.clerk.at[1]} {...daleLife(pn)} />
      {/* the highway: cars and lorries with their lights, behind the shop (cut off at its wall) */}
      <div className="gasstation-hwy" style={{ ...box(T.hwy.box), zIndex: 1 }}>
        {carsAt(t).map((c) => {
          // Each car runs on a CSS animation from one end to the other, started (once, the first time it is seen) as
          // far in as the clock says: the browser moves it every frame, not the page's five-a-second redraw.
          const left = c.lane === 0;                                  // the far lane goes left, the near one right
          const span = T.hwy.box[2] + 140, x0 = left ? T.hwy.box[2] + 70 : -70 - 64, x1 = left ? x0 - span : x0 + span;
          const row = (c.lorry ? 2 : 0) + (left ? 0 : 1);
          const y = (T.hwy.lanes as number[])[c.lane] - 15;
          let delay = carDelay.get(c.key);
          if (delay === undefined) { delay = -(t - c.t0); carDelay.set(c.key, delay); if (carDelay.size > 40) carDelay.delete(carDelay.keys().next().value!); }
          return (
            <span key={c.key} className="gasstation-car" style={{ left: 0, top: y, animationDuration: `${c.ms}ms`, animationDelay: `${delay}ms`, ['--x0' as string]: `${x0}px`, ['--x1' as string]: `${x1}px` } as CSSProperties}>
              <i style={{ backgroundPosition: `0 ${-row * 16}px` }} />
              <b className={left ? 'l' : 'r'} style={{ top: 9 }} />
            </span>
          );
        })}
      </div>
      <i className="gasstation-mast" style={{ left: T.mast[0] - 1, top: T.mast[1] - 1, zIndex: 2 }} />
      {/* the slush turning in the drums, the hot dogs on their rollers, the coffee's steam */}
      {(T.slushie.drums as number[][]).map((r, j) => <i key={`d${j}`} className={`gasstation-drum f${j}`} style={{ ...box(r), zIndex: 2, animationDelay: `${-j * 0.7}s` }} />)}
      <i className="gasstation-roll" style={{ ...box(T.roller), zIndex: 100 }} />
      {(T.coffee as number[][]).map(([x, y], j) => <i key={`s${j}`} className="gasstation-steam" style={{ left: x - 2, top: y - 10, zIndex: 3, animationDelay: `${-j * 1.1}s` }} />)}
      {/* a canopy strip light that flickers, and a digit on the sign */}
      {(T.strips as number[][]).map((r, j) => j === 3 ? <i key={`l${j}`} className="gasstation-strip" style={{ ...box(r), zIndex: 3 }} /> : null)}
      {(() => { const d = (T.sign.digits as number[][])[4]; return <i className="gasstation-digit" style={{ left: d[0], top: d[1], width: d[2] + 1, height: d[3], zIndex: 2985 }} />; })()}
      {/* the cat on the dumpster */}
      <i className={`gasstation-cat${purring ? ' purr' : ''}`} style={{ left: catX, top: catY, zIndex: T.dumpster[1] + T.dumpster[3] + 1, backgroundPosition: `${-(purring ? 2 : cat) * 16}px 0` }} />
      {purrs.filter((p) => pn - p.at < 2600).map((p) => <b key={p.key} className="gasstation-purr" style={{ left: catX + 8, top: catY - 2, zIndex: 3300 }}>purr</b>)}
      {/* the pumps: the nozzles in their holsters, or out on their hoses; the dollars over each in use; the results */}
      {PUMP_T.map((q, k) => {
        const p = st.pumps[k];
        const who = p ? drawn.get(p.by) : undefined;
        const inHand = !!p && !!who && Math.hypot(who.x - q.spot[0], who.y - q.spot[1]) < 10;
        const hand = who ? [who.x + (q.side === 0 ? 7 : -7), who.y - 15] : null;
        const c = p ? centsNow(p, t) : 0;
        return (
          <span key={k}>
            {!inHand && <i className="gasstation-nozzle" style={{ left: q.holster[0] - (q.side === 0 ? 4 : 0), top: q.holster[1] - 2, zIndex: 175, backgroundPosition: `${-q.side * 6}px 0` }} />}
            {inHand && hand && (
              <>
                <svg className="gasstation-hose" style={{ zIndex: Math.round(who!.y) - 1 }} viewBox={`0 0 ${W} ${H}`} width={W} height={H}>
                  <path d={`M${q.hose[0] + 0.5} ${q.hose[1]} Q${(q.hose[0] + hand[0]) / 2} ${Math.max(q.hose[1], hand[1]) + 16} ${hand[0]} ${hand[1] + 1}`} />
                </svg>
                <i className="gasstation-nozzle held" style={{ left: hand[0] - (q.side === 0 ? 0 : 6), top: hand[1] - 3, zIndex: Math.round(who!.y) + 2, transform: q.side === 0 ? undefined : 'scaleX(-1)' }} />
              </>
            )}
            <i className={`gasstation-lcd${p ? ' on' : ''}`} style={{ ...box(q.display), zIndex: 174 }} />
            {p && p.phase !== 'ready' && (p.phase !== 'done' || t - p.at < SHOW_MS) && (
              <b className={`gasstation-dollars${p.phase === 'done' ? ` ${p.res}` : ''}`} style={{ left: q.box[0] + q.box[2] / 2 + (q.side === 0 ? -2 : 2), top: q.display[1] - 12, zIndex: 3200 }}
                title={`${name(p.by)} at pump ${q.n}`}>
                {money(c)}
              </b>
            )}
          </span>
        );
      })}
      {ends.filter((x) => pn - x.at < 5500).map((x) => {
        const q = PUMP_T[x.e.k];
        return (
          <b key={`${x.e.k}${x.e.at}`} className={`gasstation-result ${x.e.res}`} style={{ left: q.spot[0], top: q.spot[1] - 58, zIndex: 3450 }}>
            {x.e.res === 'perfect' ? `${x.e.name}: DEAD ON $20.00!` : `${x.e.name}: ${money(x.e.cents)}, ${offBy(x.e.cents)}`}
          </b>
        );
      })}
      {/* my slushie, in my hand (the room draws it, with its layers): a click on it is a sip through the straw; brain
          freeze over whoever drank too fast */}
      {!mini && myCup && myCup.layers.length > 0 && holding === 'slushie' && (() => {
        const at = me ? drawn.get(me.id) : undefined;
        if (!at) return null;
        return (
          <span className="gasstation-cup mine" style={{ left: at.x - 6, top: at.y - 30, zIndex: Math.round(at.y) + 3 }}
            title={t < myCup.freeze ? 'Brain freeze! Wait for it to pass' : 'Your slushie: click to drink (not too fast)'}
            onClick={(e) => { e.stopPropagation(); if (t >= myCup.freeze) { slurp(); lifted.set(me!.id, performance.now()); } send({ t: 'fit', id: ID, op: 'sip' }); }} />
        );
      })()}
      {[...freezes].filter(([, at]) => pn - at < 3200).map(([uid, at]) => {
        const p = drawn.get(uid);
        if (!p) return null;
        return <b key={`${uid}${at}`} className="gasstation-freeze" style={{ left: p.x, top: p.y - 50, zIndex: 3460 }}>BRAIN FREEZE!</b>;
      })}
      {/* the pay phone ringing */}
      {ringing && <b className="gasstation-ring" style={{ left: T.phone.box[0] + T.phone.box[2] / 2, top: T.phone.box[1] - 6, zIndex: 3300 }}>RING RING</b>}
      {ringing && <i className="gasstation-shake" style={{ left: T.phone.hand[0] - 2, top: T.phone.hand[1] - 8, zIndex: 300 }} />}
      {/* the board by the door: the $20.00 Club */}
      <div className="gasstation-chalk" style={{ ...box(T.board.slate), zIndex: 300 }}>
        <span className="h">$20 CLUB</span>
        {club.length ? club.slice(0, 2).map(([id, r]) => <span key={id}>{r.name.slice(0, Math.max(3, 8 - String(r.perfect).length)).toUpperCase()} {r.perfect}</span>) : <span className="dim">NOBODY YET</span>}
        {st.closest && <span className="c">NEAR {(st.closest.cents / 100).toFixed(2)}</span>}
      </div>
      {/* moths round the lights */}
      {(T.moths as number[][]).map(([x, y], j) => [0, 1].map((m) => <i key={`m${j}${m}`} className="gasstation-moth" style={{ left: x, top: y, zIndex: 3100, animationDuration: `${2.2 + ((j + m) % 3) * 0.7}s`, animationDelay: `${-(j * 0.9 + m * 1.3)}s`, ['--r' as string]: `${5 + ((j * 3 + m * 2) % 5)}px` } as CSSProperties} />))}
      {/* the night on the open ground */}
      {holeRects.map((r, j) => {
        const m = holeIn(r);
        return <i key={`n${j}`} className="gasstation-dark" style={{ ...box(r), zIndex: 2980, maskImage: m || undefined, WebkitMaskImage: m || undefined } as CSSProperties} />;
      })}
      <i className="gasstation-glow" style={{ left: T.lantern[0] - 22, top: T.lantern[1] - 18, width: 44, height: 36, zIndex: 2981 }} />
      {said.filter((b) => pn - b.at < 6500).map((b) => <b key={b.key} className={`gasstation-bubble${b.who === 'clerk' ? ' clerk' : ''}`} style={{ left: b.x, top: b.y, zIndex: 3500 }}>{b.text}</b>)}
      {/* what can be clicked */}
      {!mini && <>
        {PUMP_T.map((q, k) => {
          const p = st.pumps[k];
          const title = p && p.by !== me?.id && p.phase !== 'done' ? `Pump ${q.n}: ${name(p.by)} is pumping` : `Pump ${q.n}: take the nozzle and try to stop it on $20.00`;
          return <i key={`h${k}`} className="gasstation-hot" title={title} style={{ ...box([q.box[0] - (q.side === 0 ? 3 : 0), q.box[1], q.box[2] + 3, q.box[3]]), zIndex: 2991 }} onClick={takePump(k)} />;
        })}
        <i className="gasstation-hot" title={`The clerk: a scratch-off (${Math.max(0, FREE_TICKETS - used)} of your ${FREE_TICKETS} free today)`} style={{ ...box(T.clerk.box), zIndex: 2991 }} onClick={clickClerk} />
        <i className="gasstation-hot" title="The lottery case: ask the clerk for a scratch-off" style={{ ...box(T.lotto), zIndex: 2991 }} onClick={clickClerk} />
        {(T.slushie.drums as number[][]).map((r, j) => FLAVOURS[j] && (
          <i key={`k${j}`} className="gasstation-hot" title={`The slushie machine: a ${FLAVOURS[j].name.toLowerCase()} slushie`} style={{ ...box([r[0] - 2, T.slushie.box[1], r[2] + 5, T.slushie.box[3]]), zIndex: 2991 }} onClick={clickSlush(FLAVOURS[j].key)} />
        ))}
        <i className="gasstation-hot" title="The coffee machine: a cup of coffee" style={{ ...box(COFFEE_BOX), zIndex: 2991 }} onClick={clickCoffee} />
        {ringing && <i className="gasstation-hot" title="The pay phone is ringing: answer it" style={{ ...box(T.phone.box), zIndex: 2991 }} onClick={clickPhone} />}
        <i className="gasstation-hot" title={`The cat: stroke her${pets ? ` (stroked ${pets === 1 ? 'once' : `${pets} times`})` : ''}`} style={{ left: catX - 1, top: catY - 2, width: 18, height: 14, zIndex: 2992 }} onClick={clickCat} />
        <i className="gasstation-hot gasstation-panelhot" title="The $20.00 Club and the scratch-off winners" style={{ ...box(T.board.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'board' ? '' : 'board')); }} />
      </>}
      {/* the board's panel */}
      {!mini && panel === 'board' && (
        <div className="gasstation-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(''); }} title="Click (or Esc) to shut">
          <h4>The $20.00 Club</h4>
          {club.length ? club.slice(0, 8).map(([id, r]) => <span key={id}><em>{r.name}</em><b>{r.perfect} dead on, in {r.fills} fills</b></span>)
            : <span className="none">Nobody has stopped a pump dead on $20.00 yet.</span>}
          <p className="tip">{st.closest ? `Closest miss: ${st.closest.name}, ${money(st.closest.cents)} (${offBy(st.closest.cents)}).` : 'No near misses yet either.'}</p>
          <h4>Scratch-off winnings</h4>
          {winners.length ? winners.slice(0, 6).map(([id, w]) => <span key={id}><em>{w.name}</em><b>${w.won.toLocaleString()} from {w.tickets} ticket{w.tickets === 1 ? '' : 's'}{w.best >= 100 ? ` (best $${w.best.toLocaleString()})` : ''}</b></span>)
            : <span className="none">No tickets scratched yet. The clerk has three for you.</span>}
          {st.jackpot && <p className="tip gold">The jackpot was won by {st.jackpot.name}.</p>}
        </div>
      )}
      {!mini && myPumpK >= 0 && st.pumps[myPumpK] && mySeat() === PUMP_T[myPumpK].seat && <PumpView k={myPumpK} p={st.pumps[myPumpK]!} t={t} />}
      {!mini && ticketOpen && myTicket && <ScratchView tk={myTicket} />}
    </>
  );
}

/** What a pump shows just now: while it flows, the server's sum from the squeeze; else the cents it has. */
function centsNow(p: Pump, t: number) {
  if (p.phase === 'flow') return Math.min(CUTOFF, Math.floor(p.c + p.cr * Math.max(0, Math.min(400, t - p.cat))));
  return p.cents;
}

// ── seven-segment digits, in square dots like the rest of the close-ups (a digit 11 by 20, its bars two thick, no
//    rounding and no slant, drawn edge to edge so they stay crisp at any size) ──
const SEGS: Record<string, string> = { 0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg', '-': 'g', ' ': '' };
const SEG: Record<string, [number, number, number, number]> = {
  a: [2, 0, 7, 2], g: [2, 9, 7, 2], d: [2, 18, 7, 2], f: [0, 2, 2, 7], b: [9, 2, 2, 7], e: [0, 11, 2, 7], c: [9, 11, 2, 7],
};
const DIG_W = 11, DIG_H = 20, DIG_GAP = 4;
function Digit({ ch, x, on, off }: { ch: string; x: number; on: string; off: string }) {
  const lit = SEGS[ch] ?? '';
  return <g transform={`translate(${x} 0)`}>{Object.entries(SEG).map(([k, [sx, sy, sw, sh]]) => <rect key={k} x={sx} y={sy} width={sw} height={sh} fill={lit.includes(k) ? on : off} />)}</g>;
}
function Readout({ text, on, off, dot }: { text: string; h?: number; on: string; off: string; dot: number }) {
  const w = DIG_W + DIG_GAP;
  return (
    <svg viewBox={`-1 -1 ${text.length * w - DIG_GAP + 2} ${DIG_H + 2}`} className="seg" style={{ height: '100%' }} shapeRendering="crispEdges">
      {[...text].map((ch, i) => <Digit key={i} ch={ch} x={i * w} on={on} off={off} />)}
      {dot > 0 && <rect x={dot * w - 3} y={DIG_H - 2} width={2} height={2} fill={on} />}
    </svg>
  );
}

// ── the pump, close up: the readout as big as the panel, the target, the nozzle's handle ──
function PumpView({ k, p, t }: { k: number; p: Pump; t: number }) {
  const q = PUMP_T[k];
  const [press, setPress] = useState(0);
  const [letGo, setLetGo] = useState<{ at: number; c: number } | null>(null);
  const flowing = p.phase === 'flow' || (press > 0 && p.phase !== 'done');
  // what to show: my own squeeze from the moment I press (the server's start, once it has one), the cents once let go
  // (the flow itself stays on the server: it says where the dollars are a few times a second, and they run on between)
  let c = p.cents;
  if (p.phase === 'flow') c = centsNow(p, t);
  else if (press && (p.phase === 'ready' || (p.phase === 'done' && press > p.at))) c = 0;
  if (letGo && p.phase === 'flow') c = letGo.c;
  useEffect(() => { if (p.phase !== 'flow') setLetGo(null); if (p.phase === 'done') setPress(0); }, [p.phase]);
  // the gush while it runs
  useEffect(() => {
    if (!flowing) return;
    const iv = window.setInterval(gush, 130);
    return () => window.clearInterval(iv);
  }, [flowing]);
  const squeeze = () => {
    if (p.phase !== 'ready' && p.phase !== 'done') return;
    const at = now();
    setPress(at); setLetGo(null); clunk();
    send({ t: 'fit', id: ID, op: 'squeeze', at });
  };
  const release = () => {
    if (!press && p.phase !== 'flow') return;
    const at = now();
    setLetGo({ at, c: p.phase === 'flow' ? centsNow(p, at) : 0 });
    setPress(0);
    send({ t: 'fit', id: ID, op: 'let', at });
  };
  const walkOff = () => { send({ t: 'fit', id: ID, op: 'drop' }); const s = q.spot; send({ t: 'place', place: 'here', x: s[0] + (q.side === 0 ? -14 : 14), y: s[1] + 14 }); };
  // keys: hold Space to pump, Esc to walk away
  const ref = useRef({ squeeze, release, walkOff, phase: p.phase, press });
  ref.current = { squeeze, release, walkOff, phase: p.phase, press };
  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      const r = ref.current;
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); r.walkOff(); return; }
      if (e.code === 'Space') {
        e.preventDefault(); e.stopPropagation();
        if (e.repeat) return;
        if (r.phase === 'ready' || r.phase === 'done') r.squeeze();
      }
    };
    const up = (e: KeyboardEvent) => { if (e.code === 'Space') { const r = ref.current; if (r.press || r.phase === 'flow') { e.preventDefault(); r.release(); } } };
    window.addEventListener('keydown', down, true); window.addEventListener('keyup', up, true);
    return () => { window.removeEventListener('keydown', down, true); window.removeEventListener('keyup', up, true); };
  }, []);
  const dollars = (Math.min(c, 99999) / 100).toFixed(2).padStart(5, ' ');
  const res = p.phase === 'done' ? p.res : undefined;
  const words = res === 'perfect' ? 'DEAD ON $20.00!' : res ? `${money(p.cents)}: ${offBy(p.cents)}` : flowing ? 'Let go on $20.00' : 'Hold the handle (or Space) and let go on $20.00';
  return (
    <div className="gasstation-view" style={{ zIndex: 3600 }} onClick={(e) => e.stopPropagation()}>
      <div className="pv-head"><b>SUNNY</b> <span>PUMP {q.n}</span><span className="target">FILL TO <em>$20.00</em></span></div>
      <div className="pv-face">
        <span className="lab">TOTAL SALE $</span>
        <div className={`pv-big${res ? ` ${res}` : ''}`}><Readout text={dollars.replace('.', '')} h={40} on={res === 'over' ? '#ff6a4a' : res === 'perfect' ? '#ffe070' : '#7aff8a'} off="rgba(80,255,120,0.07)" dot={2} /></div>
        <span className="lab">GALLONS</span>
        <div className="pv-small"><Readout text={gallons(c).padStart(6, ' ').replace('.', '')} h={40} on="#7aff8a" off="rgba(80,255,120,0.07)" dot={2} /></div>
        <span className="lab">PRICE / GAL</span>
        <div className="pv-small"><Readout text={String(Math.floor(PPG / 10)).padStart(3, ' ')} h={40} on="#ffb04a" off="rgba(255,170,60,0.07)" dot={1} /><i>9/10</i></div>
      </div>
      <p className={`pv-words${res ? ` ${res}` : ''}`}>{words}</p>
      <div className="pv-ctl">
        <button type="button" className={`pv-handle${flowing ? ' on' : ''}`}
          onPointerDown={(e: ReactPointerEvent) => { e.stopPropagation(); (e.target as HTMLElement).setPointerCapture?.(e.pointerId); squeeze(); }}
          onPointerUp={(e: ReactPointerEvent) => { e.stopPropagation(); release(); }} onPointerCancel={() => release()}
          title="Hold to pump; let go to stop">{p.phase === 'done' ? 'Again: hold' : 'Hold to pump'}</button>
        <button type="button" className="off" onClick={(e) => { e.stopPropagation(); walkOff(); }}>Walk away (Esc)</button>
      </div>
      <p className="pv-hint">Space: hold to pump. Where you let go is where it stops: dead on $20.00 is the prize.</p>
    </div>
  );
}

// ── the scratch-off: the ticket, its silver scratched off with the pointer ──
function zoomOf(el: HTMLElement) {
  const own = (el as HTMLElement & { currentCSSZoom?: number }).currentCSSZoom;
  if (typeof own === 'number' && own > 0) return own;
  let z = 1;
  for (let e: HTMLElement | null = el; e; e = e.parentElement) { const v = parseFloat(e.style.zoom); if (v > 0) z *= v; }
  return z;
}
const SW = 108, SH = 72;                                        // the scratch area, in the room's dots (three by three cells)
function ScratchView({ tk }: { tk: Ticket }) {
  const cv = useRef<HTMLCanvasElement>(null);
  const [done, setDone] = useState(tk.done);
  const sentFor = useRef(0);
  const last = useRef<[number, number] | null>(null);
  const scale = useRef(1);
  // the silver: drawn once at the canvas's real size, a fine grain, a sheen, GAS MONEY printed over it
  useEffect(() => {
    const c = cv.current;
    if (!c) return;
    const k = Math.max(1, Math.ceil(zoomOf(c) * (window.devicePixelRatio || 1) - 0.05));
    scale.current = k;
    c.width = SW * k; c.height = SH * k;
    const g = c.getContext('2d', { willReadFrequently: true });
    if (!g) return;
    g.setTransform(k, 0, 0, k, 0, 0);
    const grad = g.createLinearGradient(0, 0, SW, SH);
    grad.addColorStop(0, '#d8dce2'); grad.addColorStop(0.45, '#aeb4bc'); grad.addColorStop(0.55, '#eef0f4'); grad.addColorStop(1, '#9aa0a8');
    g.fillStyle = grad; g.fillRect(0, 0, SW, SH);
    for (let i = 0; i < SW * SH / 3; i++) { g.fillStyle = Math.random() < 0.5 ? 'rgba(255,255,255,0.25)' : 'rgba(60,64,72,0.18)'; g.fillRect(Math.random() * SW, Math.random() * SH, 0.6, 0.6); }
    g.fillStyle = 'rgba(70,74,84,0.55)'; g.font = '9px VT323, monospace'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (let r = 0; r < 3; r++) for (let q = 0; q < 3; q++) g.fillText('$ $ $', SW / 6 + (q * SW) / 3, SH / 6 + (r * SH) / 3);
  }, [tk.id]);
  const cleared = () => {
    const c = cv.current, g = c?.getContext('2d', { willReadFrequently: true });
    if (!c || !g) return 0;
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let gone = 0, n = 0;
    for (let y = 2; y < c.height; y += 6) for (let x = 2; x < c.width; x += 6) { n++; if (d[(y * c.width + x) * 4 + 3] < 40) gone++; }
    return n ? gone / n : 0;
  };
  const scratch = (e: ReactPointerEvent<HTMLCanvasElement>) => {
    if (done || !(e.buttons & 1)) { last.current = null; return; }
    const c = cv.current, g = c?.getContext('2d', { willReadFrequently: true });
    if (!c || !g) return;
    const rc = c.getBoundingClientRect();
    const x = ((e.clientX - rc.left) / rc.width) * SW, y = ((e.clientY - rc.top) / rc.height) * SH;
    g.save(); g.setTransform(scale.current, 0, 0, scale.current, 0, 0);
    g.globalCompositeOperation = 'destination-out';
    g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 7;
    g.beginPath();
    const [lx, ly] = last.current ?? [x - 0.1, y];
    g.moveTo(lx, ly); g.lineTo(x, y); g.stroke();
    for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(x + (Math.random() - 0.5) * 6, y + (Math.random() - 0.5) * 6, 0.8, 0, Math.PI * 2); g.fill(); }
    g.restore();
    last.current = [x, y];
    if (Math.random() < 0.3) scratchSound();
    if (Math.random() < 0.15 && cleared() > 0.62 && sentFor.current !== tk.id) {
      sentFor.current = tk.id;
      setDone(true);
      send({ t: 'fit', id: ID, op: 'scratched', tid: tk.id });
    }
  };
  const close = () => { ticketOpen = false; bump(); };
  useEffect(() => {
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } };
    window.addEventListener('keydown', key, true);
    return () => window.removeEventListener('keydown', key, true);
  }, []);
  const won = tk.prize;
  return (
    <div className="gasstation-ticket" style={{ zIndex: 3700 }} onClick={(e) => e.stopPropagation()}>
      <div className="tk-head"><b>GAS MONEY</b><span>Match 3 amounts, win that amount</span></div>
      <div className="tk-play" style={{ width: SW, height: SH }}>
        <div className="tk-cells">
          {tk.cells.map((d, i) => <span key={i} className={`${done && won && d === won ? 'win' : ''}${d >= JACKPOT ? ' jp' : ''}`}>{amountWord(d)}</span>)}
        </div>
        <canvas ref={cv} className={done ? 'gone' : ''} style={{ width: SW, height: SH }} onPointerDown={(e) => { e.currentTarget.setPointerCapture?.(e.pointerId); last.current = null; scratch(e); }} onPointerMove={scratch} onPointerUp={() => { last.current = null; }} />
      </div>
      <p className={`tk-words${done ? (won ? ' win' : ' lose') : ''}`}>{done ? (won ? (won >= JACKPOT ? 'JACKPOT! $10,000!' : `A winner: $${won}!`) : 'No match. Better luck next time.') : 'Scratch the silver off with the pointer (hold and rub)'}</p>
      <span className="tk-foot"><i>No. {String(tk.id).padStart(6, '0')} · Void if scratched by a cat</i><button type="button" onClick={close}>{done ? 'Done' : 'Later'} (Esc)</button></span>
    </div>
  );
}
