// The diner (scripts/basement/diner.py draws it; server/basement/diner.ts keeps the orders, the plates, the grill and the
// Regulars board; the numbers both share are in ./diner-logic.ts).
//
// Drawn over the picture: everybody's plates, in front of whoever ordered them (each dish whole, half eaten, done), the
// steam off the coffee, the little ticket over a seat whose order is cooking; what is on the flat-top while somebody
// works the grill, and the words as it goes; the bell's DING; a gumball rolling out of the machine; the clock's hands at
// the hour it is; the names on the Regulars board; the heat lamps' glow and the neon. Outside, the night falls on the
// pavement and the lot (not inside: it is warm in here), the windows go dark with a few stars over the road, and the
// sign's neon glows on the wet. When it rains, the rain runs down the windows and falls on the pavement.
//
// Sit at the counter or in a booth and the menu opens (or click the menu, or your own place) to order; click your plate
// to eat. Click the
// grill to work a shift on it: the close-up of the flat-top opens, and each piece is flipped and then served by a click
// (or keys 1 to 6) while its side underneath is in the good band. The jukebox is the house's music player; the bell can
// be dinged; the gumball machine gives a gumball; the pay phone and the newspaper box have a word for you.
import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, MouseEvent as ReactMouseEvent } from 'react';
import { hooks, send, toast, useStore } from '../store';
import { clickRadio, radioSays } from '../components/Music';
import { drawn } from './index';
import type { FitLayout, FitProps } from './index';
import { daylight } from './outside.tsx';
import { kit } from './yardkit.tsx';
import {
  BITES, CHAR, DISH, DISHES, done, GOOD, ID, PERFECT, SHIFT_MS, SLOTS, WAIT_MS,
} from './diner-logic';
import type { Diner, DishKey, Item, Kind, ShiftEnd } from './diner-logic';
import { LAYOUT } from './diner.gen';
import './diner.css';
import { houseFormat } from '../clock';

const T = LAYOUT.things as Record<string, any>;
const SEATS = LAYOUT.seats as FitLayout['seats'];
const STOOLS = new Set<number>(T.stools as number[]);
const BOOTH_OF: Record<number, { seats: number[]; table: number[]; z: number }> = {};
(T.booths as { seats: number[]; table: number[]; z: number }[]).forEach((b) => b.seats.forEach((n) => { BOOTH_OF[n] = b; }));
const EAT = new Set<number>([...STOOLS, ...Object.keys(BOOTH_OF).map(Number)]);
const PLATE_AT = T.plateAt as Record<string, [number, number]>;
const [PCW, PCH] = T.plateCell as [number, number];
const DISH_ROW = Object.fromEntries((T.dishes as string[]).map((d, i) => [d, i])) as Record<DishKey, number>;
const KIND_ROW = Object.fromEntries((T.grillKinds as string[]).map((d, i) => [d, i])) as Record<Kind, number>;
const COOK_SEAT = T.cook as number;
/** The stool sitters' feet (a plate on the counter is drawn over them: it is just past their shoulder). */
const SY = SEATS[(T.stools as number[])[0]].y;
const box = (r: number[]): CSSProperties => ({ left: r[0], top: r[1], width: r[2], height: r[3] });
const myId = () => useStore.getState().me?.id ?? '';
const diner = () => useStore.getState().fits[ID] as Diner | undefined;
const nameOf = (id: string) => useStore.getState().users[id]?.name ?? diner()?.tally[id]?.name ?? 'Somebody';
const PREVIEW = new URLSearchParams(location.search);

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
function dingSound() { const k = snd(); if (!k) return; k.tone(k.now, 2093, 2080, 1.2, 0.05, 'sine'); k.tone(k.now, 4186, 4170, 0.5, 0.015, 'sine'); k.tone(k.now, 2637, 2630, 0.9, 0.02, 'triangle'); }
function flipSound(good: boolean) { const k = snd(); if (!k) return; k.burst(k.now, 0.08, 'bandpass', 900, 0.3); k.burst(k.now + 0.06, 0.35, 'highpass', 3200, 0.12); if (!good) k.tone(k.now + 0.05, 180, 120, 0.25, 0.03, 'triangle'); }
function serveSound() { const k = snd(); if (!k) return; k.tone(k.now, 660, 660, 0.12, 0.03, 'triangle'); k.tone(k.now + 0.08, 990, 990, 0.18, 0.03, 'triangle'); }
function gumSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.12, 'bandpass', 600, 0.25); for (let i = 0; i < 4; i++) k.tone(k.now + 0.25 + i * 0.07, 1800 - i * 200, 1600 - i * 200, 0.05, 0.02, 'square'); }
function biteSound() { const k = snd(); if (!k) return; k.burst(k.now, 0.06, 'bandpass', 1400, 0.18); }

/** What has just happened, as heard: the bell's dings, and gumballs out of the machine (to draw for a moment). */
const dings: number[] = [];
/** Shifts just over (said over the pass for a while, for everybody). */
const ends: { e: ShiftEnd; at: number }[] = [];
const gums: { hex: string; at: number; key: string }[] = [];
let bump = () => {};
let heardWord = 0;
hooks.fit.push((d) => {
  if (d.id !== ID) return;
  if (d.state?.now) heardNow(Number(d.state.now));
  if (d.op === 'note') { if (here()) toast(String(d.text ?? '')); return; }
  if (d.op === 'shiftEnd' && d.end) {
    const e = d.end as ShiftEnd;
    ends.push({ e, at: performance.now() });
    if (ends.length > 3) ends.shift();
    if (here()) toast(`${e.by === myId() ? 'Your' : `${e.name}'s`} shift on the grill: ${e.well} served well${e.perfect ? ` (${e.perfect} perfect)` : ''}, ${e.pts} points.${e.best ? ' A new record!' : ''}`);
    bump();
  }
  if (d.op === 'ding') { dings.push(performance.now()); if (dings.length > 6) dings.shift(); dingSound(); bump(); }
  if (d.op === 'gum') {
    gums.push({ hex: String(d.hex ?? '#f0484a'), at: performance.now(), key: `${d.by}:${d.at}` });
    if (gums.length > 4) gums.shift();
    gumSound();
    if (here()) toast(`${d.by === myId() ? 'You get' : `${String(d.name ?? 'Somebody')} gets`} a ${String(d.colour ?? '')} gumball.`);
    bump();
  }
  if (d.op === 'ordered' && d.by === myId()) {
    const dish = DISH[d.dish as DishKey];
    if (dish) toast(d.cook ? `${dish.name}: on the grill. ${nameOf(String(d.cook))} is cooking it.` : `${dish.name}, coming right up.`);
  }
  if (d.state?.shift) {
    const s = d.state as Diner;
    const w = s.shift?.words.at(-1);
    if (w && w.at > heardWord) { heardWord = w.at; if (s.shift?.by === myId()) (/serve/.test(w.word) ? serveSound() : flipSound(w.good)); }
  }
});

// ── where I am ──
function mySeat(): number {
  const s = useStore.getState(), p = s.me ? s.presence[s.me.id] : undefined;
  if (!p || p.floor !== ID || p.place !== 'here') return -1;
  return Number(/^b(\d+)$/.exec(p.at?.seat ?? '')?.[1] ?? -1);
}
function seatedAt(): number {
  const n = mySeat();
  if (n < 0) return -1;
  const q = SEATS[n], at = drawn.get(myId());
  return at && Math.abs(at.x - q.x) < 3 && Math.abs(at.y - q.y) < 3 ? n : -1;
}

/** Do `then` once I have walked to `at` (given up after a while, or if I go somewhere else). */
let waiting = 0;
function whenThere(at: number[], then: () => void) {
  const k = ++waiting, t0 = performance.now();
  const iv = window.setInterval(() => {
    const p = drawn.get(myId());
    if (k !== waiting || performance.now() - t0 > 15_000) { window.clearInterval(iv); return; }
    if (p && Math.hypot(p.x - at[0], p.y - at[1]) < 16) { window.clearInterval(iv); then(); }
  }, 150);
}

export const says = (seat: number) => (STOOLS.has(seat) ? 'Sit at the counter' : BOOTH_OF[seat] ? 'Sit in the booth' : undefined);

/** The weather, as the room has it (`?weather=rain` previews one). */
function useWet() {
  const real = useStore((s) => s.weather);
  const forced = PREVIEW.get('weather');
  const kind = forced ?? real?.kind ?? 'clear';
  return kind === 'rain' || kind === 'storm' ? 'rain' : kind === 'snow' ? 'snow' : '';
}
const EASTERN = () => houseFormat('diner1', { hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }, 'en-US');
function clockTime(d: Date) {
  const forced = PREVIEW.get('hour');
  if (forced) return { h: Number(forced) % 24, m: 0 };
  const p = EASTERN().formatToParts(d);
  return { h: Number(p.find((q) => q.type === 'hour')?.value ?? 0) % 24, m: Number(p.find((q) => q.type === 'minute')?.value ?? 0) };
}

export function Room({ layout, mini }: FitProps) {
  const st = useStore((s) => s.fits[ID]) as Diner | undefined;
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const presence = useStore((s) => (s.me ? s.presence[s.me.id] : undefined));
  const playingMusic = useStore((s) => !!s.music.current && s.music.current.pausedAt == null);
  const wet = useWet();
  const [light, setLight] = useState(() => daylight(new Date()));
  const [, tick] = useState(0);
  const [panel, setPanel] = useState<'' | 'menu' | 'regulars'>('');

  useEffect(() => {
    bump = () => tick((n) => n + 1);
    const t = window.setInterval(() => tick((n) => n + 1), 250);
    const l = window.setInterval(() => setLight(daylight(new Date())), 30_000);
    return () => { window.clearInterval(t); window.clearInterval(l); bump = () => {}; };
  }, []);
  useEffect(() => { if (st?.now && !skews.length) heardNow(st.now); }, [st]);
  const night = 1 - light, dusk = Math.min(0.82, night * 0.82);
  useEffect(() => {
    const c = [42, 38, 48].map((v, i) => Math.round(v + ([10, 9, 22][i] - v) * dusk));
    document.documentElement.style.setProperty('--diner-bg', `rgb(${c.join(',')})`);
    return () => { document.documentElement.style.removeProperty('--diner-bg'); };
  }, [dusk]);

  // sat down at the counter or in a booth: the server is told where (orders go there); up or gone: not
  const seatKey = presence?.floor === ID && presence?.place === 'here' ? presence?.at?.seat ?? '' : '';
  // (said again every so often while sat: a server restarted since, or a word lost on the way, would not know it)
  useEffect(() => {
    if (mini || !me) return;
    const n = /^b\d+$/.test(seatKey) ? Number(seatKey.slice(1)) : -1;
    const say = () => send({ t: 'fit', id: ID, op: 'sit', seat: EAT.has(n) ? n : -1 });
    say();
    if (!EAT.has(n)) return;
    const iv = window.setInterval(say, 8000);
    return () => window.clearInterval(iv);
  }, [mini, me?.id, seatKey]);

  // working the grill: walk to it once each shift; walked off it once there, the shift is over
  const myShift = !!st?.shift && st.shift.by === me?.id;
  const shiftStart = myShift ? st!.shift!.start : 0;
  const atGrill = seatKey === `b${COOK_SEAT}`;
  const arrived = useRef(0);
  useEffect(() => {
    if (mini || !shiftStart) return;
    arrived.current = 0;
    const q = SEATS[COOK_SEAT];
    if (!atGrill) send({ t: 'place', place: 'here', x: q.x, y: q.y, seat: `b${COOK_SEAT}` });
  }, [mini, shiftStart]);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (mini || !myShift) return;
    if (atGrill) { arrived.current = shiftStart; return; }
    if (arrived.current !== shiftStart) return;
    const t = window.setTimeout(() => { if (mySeat() !== COOK_SEAT) send({ t: 'fit', id: ID, op: 'stop' }); }, 1200);
    return () => window.clearTimeout(t);
  }, [mini, myShift, atGrill, shiftStart]);

  // sat down at the counter or in a booth (a click on the counter is a click on its stool): the menu opens by itself,
  // once a sitting, unless something is ordered or on my plate already
  const menuFor = useRef('');
  useEffect(() => {
    if (mini) return;
    if (!seatKey) { menuFor.current = ''; return; }
    const s = diner(), n = seatedAt();
    if (menuFor.current === seatKey || n < 0 || !EAT.has(n) || !s) return;
    menuFor.current = seatKey;
    if (!s.orders.some((o) => o.by === me?.id) && !s.plates[String(n)]) setPanel('menu');
  });

  // the panels: shut by Esc or a click anywhere else
  useEffect(() => {
    if (!panel) return;
    const key = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); setPanel(''); } };
    const down = (e: PointerEvent) => { const el = e.target as HTMLElement | null; if (!el?.closest?.('.diner-panel, .diner-panelhot')) setPanel(''); };
    window.addEventListener('keydown', key, true); window.addEventListener('pointerdown', down, true);
    return () => { window.removeEventListener('keydown', key, true); window.removeEventListener('pointerdown', down, true); };
  }, [panel]);

  if (!st) return null;
  const t = now();
  const pn = performance.now();
  const sat = seatedAt();
  const mine = sat >= 0 && EAT.has(sat) ? sat : -1;
  const myPlate = mine >= 0 ? st.plates[String(mine)] : undefined;
  const myOrder = st.orders.find((o) => o.by === me?.id);
  const shift = st.shift;
  const W = layout.w;
  const name = (id: string) => users[id]?.name ?? st.tally[id]?.name ?? 'Somebody';

  // the Regulars: for each dish, who has eaten the most of it; the board shows the three dishes most eaten
  const tops = DISHES.map((d) => {
    const all = Object.entries(st.tally).map(([id, r]) => [id, r.n[d.key] ?? 0] as const).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]);
    return { d, all, total: all.reduce((s, [, n]) => s + n, 0) };
  });
  const board = tops.filter((x) => x.all.length).sort((a, b) => b.total - a.total).slice(0, 3);

  const order = (dish: DishKey) => { send({ t: 'fit', id: ID, op: 'sit', seat: mine }); send({ t: 'fit', id: ID, op: 'order', dish }); setPanel(''); };
  const clickMenu = (e: ReactMouseEvent) => { e.stopPropagation(); setPanel((p) => (p === 'menu' ? '' : 'menu')); };
  const walkTo = (x: number, y: number) => { const at = me ? drawn.get(me.id) : undefined; if (!at || Math.hypot(at.x - x, at.y - y) > 20) send({ t: 'place', place: 'here', x, y }); };
  const clickGrill = (e: ReactMouseEvent) => {
    e.stopPropagation();
    if (shift && shift.by !== me?.id) return toast(`${name(shift.by)} is working the grill (${Math.max(0, Math.ceil((shift.end - t) / 1000))} s left).`);
    if (shift) return;
    send({ t: 'fit', id: ID, op: 'cook' });
  };
  const grillSays = shift ? (shift.by === me?.id ? 'The grill: your shift' : `The grill: ${name(shift.by)} is cooking`) : `The grill: work a shift (${SHIFT_MS / 1000} s)${st.best ? `. Best: ${st.best.name}, ${st.best.pts}` : ''}`;

  // the night: dark outside (the pavement, the road and the lot), with light let through round the sign and the door
  const outside = T.outside as number[][];
  const holeIn = (r: number[]) => layout.lights
    .filter((l) => l.x + l.rx > r[0] && l.x - l.rx < r[0] + r[2] && l.y + l.ry > r[1] && l.y - l.ry < r[1] + r[3])
    .map((l) => `radial-gradient(${l.rx * 1.2}px ${l.ry * 1.2}px at ${l.x - r[0]}px ${l.y - r[1]}px, rgba(0,0,0,0.2) 0%, rgba(0,0,0,0.5) 45%, #000 100%)`).join(', ');
  const clk = clockTime(new Date());
  const [cx, cy, cr] = T.clock as number[];
  const ha = ((clk.h % 12) + clk.m / 60) * (Math.PI / 6), ma = clk.m * (Math.PI / 30);

  return (
    <>
      {/* by day, the daylight through the windows onto the booths under them; at night, the windows dark */}
      {light > 0.05 && <i className="diner-sun" style={{ left: 330, top: 60, width: 128, height: 100, zIndex: 2, opacity: 0.5 * light }} />}
      {night > 0.02 && <i className="diner-night" style={{ left: 0, top: 0, width: W, height: layout.h, zIndex: 3, opacity: Math.min(1, night * 1.15) }} />}
      {/* the rain on the windows */}
      {wet && (T.windows as number[][]).map((r, j) => <i key={`r${j}`} className={`diner-pane ${wet}`} style={{ ...box(r), zIndex: 4 }} />)}
      {/* the heat lamps' glow on the pass, the neon tube's along the wall */}
      {(T.heat as number[][]).map(([x, y], j) => <i key={`h${j}`} className="diner-heat" style={{ left: x - 10, top: y - 3, width: 20, height: 12, zIndex: 5 }} />)}
      <i className="diner-tube" style={{ ...box(T.neonTube), zIndex: 5 }} />
      {/* the clock */}
      <svg className="diner-clock" viewBox={`0 0 ${W} ${layout.h}`} style={{ width: W, height: layout.h, zIndex: 6 }}>
        <line x1={cx + 0.5} y1={cy + 0.5} x2={cx + 0.5 + Math.sin(ha) * cr * 0.5} y2={cy + 0.5 - Math.cos(ha) * cr * 0.5} stroke="#2a2a30" strokeWidth={1.1} strokeLinecap="round" />
        <line x1={cx + 0.5} y1={cy + 0.5} x2={cx + 0.5 + Math.sin(ma) * cr * 0.8} y2={cy + 0.5 - Math.cos(ma) * cr * 0.8} stroke="#2a2a30" strokeWidth={0.7} strokeLinecap="round" />
        <circle cx={cx + 0.5} cy={cy + 0.5} r={0.8} fill="#c8262e" />
      </svg>
      {/* the Regulars board's names */}
      <div className="diner-regs" style={{ ...box(T.regulars), zIndex: 6 }}>
        {board.length ? board.map(({ d, all }) => <span key={d.key}><b>{d.key === 'grilled' ? 'CHEESE' : d.key.toUpperCase()}</b> {name(all[0][0]).slice(0, 7).toUpperCase()} {all[0][1]}</span>)
          : <span className="none">YOUR NAME HERE</span>}
      </div>
      {/* steam off the coffee machine */}
      {(T.coffee as number[][]).map(([x, y], j) => <i key={`s${j}`} className="diner-steam" style={{ left: x - 2, top: y - 12, zIndex: 7, animationDelay: `${-j * 0.9}s` }} />)}
      {/* what is on the flat-top, while somebody works it */}
      {shift && <GrillBits shift={shift} t={t} />}
      {shift && shift.words.filter((w) => t - w.at < 1400).map((w) => {
        const [gx, gy] = bitAt(w.slot);
        return <b key={`${w.slot}${w.at}`} className={`diner-word${w.good ? ' good' : ''}`} style={{ left: gx, top: gy - 10, zIndex: 3400 }}>{w.word}</b>;
      })}
      {/* the grill's board in the counter's front: the cook, the time left and the points as they go (the best shift
          when nobody is cooking) */}
      <div className={`diner-led${shift ? ' on' : ''}`} style={{ ...box(T.led), zIndex: 95 }} title={shift ? `${name(shift.by)} is working the grill` : 'The grill\'s board'}>
        {shift ? <>
          <span>{name(shift.by).slice(0, 8).toUpperCase()} {Math.max(0, Math.ceil((shift.end - t) / 1000))}s</span>
          <span><b>{shift.pts}</b> PTS {shift.well} OUT{shift.perfect ? ` ${shift.perfect}*` : ''}</span>
        </> : <>
          <span>GRILL OPEN</span>
          <span>{st.best ? <>BEST <b>{st.best.pts}</b> {st.best.name.slice(0, 7).toUpperCase()}</> : 'COOK A SHIFT'}</span>
        </>}
      </div>
      {ends.filter((x) => pn - x.at < 7000).map((x) => (
        <b key={x.at} className={`diner-end${x.e.best ? ' best' : ''}`} style={{ left: (T.grill[0] + T.grill[2] / 2), top: T.grill[1] - 30, zIndex: 3450 }}>
          {x.e.name}: {x.e.well} served, {x.e.pts} points{x.e.best ? '. A new record!' : ''}
        </b>
      ))}
      {/* the bell's DING */}
      {dings.filter((a) => pn - a < 900).map((a) => <b key={a} className="diner-ding" style={{ left: T.bell[0] + 6, top: T.bell[1] - 8, zIndex: 3400 }}>DING!</b>)}
      {/* everybody's plates, and a ticket over each seat whose order is cooking */}
      {Object.entries(st.plates).map(([k, p]) => {
        const at = PLATE_AT[k];
        if (!at) return null;
        const col = p.bites >= BITES ? 2 : (p.burnt && DISH[p.dish].grill ? 3 : p.raw && DISH[p.dish].grill ? 5 : 0) + (p.bites >= BITES / 2 ? 1 : 0);
        const z = BOOTH_OF[Number(k)] ? BOOTH_OF[Number(k)].z + (SEATS[Number(k)].flip ? 0 : 1) : SY + 1;
        const left = p.bites < BITES && p.dish === 'coffee';
        return (
          <span key={k}>
            <i className="diner-plate" title={`${name(p.by)}'s ${DISH[p.dish].name.toLowerCase()}${p.burnt ? ' (burnt)' : p.raw ? ' (a bit raw)' : ''}`}
              style={{ left: at[0] - PCW / 2, top: at[1] - PCH + 1, width: PCW, height: PCH, zIndex: z, backgroundPosition: `${-col * PCW}px ${-DISH_ROW[p.dish] * PCH}px` }} />
            {left && <i className="diner-steam small" style={{ left: at[0] - 3, top: at[1] - 18, zIndex: z + 1 }} />}
          </span>
        );
      })}
      {st.orders.map((o) => {
        const at = PLATE_AT[String(o.seat)];
        if (!at) return null;
        const z = BOOTH_OF[o.seat] ? BOOTH_OF[o.seat].z + 2 : SY + 2;
        return <i key={o.id} className={`diner-ticket${o.grill ? ' grill' : ''}`} title={`${name(o.by)}'s ${DISH[o.dish].name.toLowerCase()}: ${o.grill ? `on the grill (${name(st.cook ?? '')})` : 'cooking'}`} style={{ left: at[0] - 4, top: at[1] - 14, zIndex: z }} />;
      })}
      {/* a gumball, rolling out of the machine and dropping to the floor */}
      {gums.filter((g) => pn - g.at < 2200).map((g) => <i key={g.key} className="diner-gum" style={{ left: T.gumball.mouth[0] - 1.5, top: T.gumball.mouth[1] - 1.5, zIndex: 3300, background: g.hex }} />)}
      {/* the jukebox is the house's music player: notes float off it while that plays */}
      {playingMusic && [0, 1, 2].map((j) => <b key={`n${j}`} className="diner-note" style={{ left: T.jukebox[0] + 8 + j * 5, top: T.jukebox[1] - 2, zIndex: 3300, animationDelay: `${-j * 0.9}s` }}>{j % 2 ? '♫' : '♪'}</b>)}
      {/* the night outside, and its lights */}
      {dusk > 0.02 && outside.map((r, j) => {
        const holes = holeIn(r);
        return <i key={`d${j}`} className="diner-dusk" style={{ ...box(r), opacity: dusk, zIndex: 2980, maskImage: holes || undefined, WebkitMaskImage: holes || undefined } as CSSProperties} />;
      })}
      {night > 0.3 && <i className="diner-stoplight" style={{ left: T.stopLight[0] - 34, top: T.stopLight[1] - 22, width: 68, height: 44, zIndex: 2982, opacity: Math.min(0.9, (night - 0.3) * 1.8) }} />}
      {night > 0.3 && <i className="diner-spill" style={{ left: 0, top: 262, width: 460, height: 44, zIndex: 2981, opacity: Math.min(0.8, (night - 0.3) * 1.6) }} />}
      <i className="diner-neon" style={{ left: 0, top: 0, width: W, height: layout.h, zIndex: 2984, filter: night > 0.3 ? undefined : 'none' }} />
      {night > 0.3 && <div className="diner-bulbs" style={{ zIndex: 2985 }}>
        {(T.sign.bulbs as number[][]).map(([x, y], j) => <i key={j} style={{ left: x - 1, top: y - 1, animationDelay: `${-((j % 3) * 0.33).toFixed(2)}s` }} />)}
      </div>}
      {night > 0.3 && <i className="diner-glow" style={{ left: T.sign.box[0] - 30, top: T.sign.box[1] - 10, width: T.sign.box[2] + 60, height: T.sign.box[3] + 30, zIndex: 2983, opacity: Math.min(1, (night - 0.3) * 2) }} />}
      {/* the rain outside */}
      {wet && outside.map((r, j) => <i key={`w${j}`} className={`diner-fall ${wet}`} style={{ ...box(r), zIndex: 2986 }} />)}
      {wet === 'rain' && [[168, 290], [300, 294], [420, 288], [250, 303], [470, 303], [488, 150], [510, 236]].map(([x, y], j) => <i key={`p${j}`} className="diner-ripple" style={{ left: x - 4, top: y - 1.5, zIndex: 2987, animationDelay: `${-j * 0.37}s` }} />)}
      {/* what can be clicked */}
      {!mini && <>
        <i className="diner-hot diner-panelhot" title={mine >= 0 ? 'The menu: order something' : 'The menu (sit at the counter or in a booth to order)'} style={{ ...box(T.menu), zIndex: 2991 }} onClick={clickMenu} />
        <i className="diner-hot" title={grillSays} style={{ ...box([T.grill[0], T.grill[1] - 4, T.grill[2], T.grill[3] + 10]), zIndex: 2991 }} onClick={clickGrill} />
        <i className="diner-hot" title="The bell: ding it" style={{ ...box(T.bell), zIndex: 2992 }} onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'bell' }); }} />
        <i className="diner-hot" title={radioSays('The jukebox')} style={{ ...box(T.jukebox), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); clickRadio(T.jukebox[0] + T.jukebox[2] + 2, T.jukebox[1] - 10, 'The jukebox'); }} />
        <i className="diner-hot" title="The gumball machine: a gumball (a penny)" style={{ ...box(T.gumball.box), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); walkTo(T.gumball.foot[0], T.gumball.foot[1]); whenThere(T.gumball.foot, () => send({ t: 'fit', id: ID, op: 'gumball' })); }} />
        <i className="diner-hot diner-panelhot" title="The Regulars: who has eaten the most of what" style={{ ...box(T.regularsBox), zIndex: 2991 }} onClick={(e) => { e.stopPropagation(); setPanel((p) => (p === 'regulars' ? '' : 'regulars')); }} />
        {/* sat down: my place at the counter or the table, to eat or to order */}
        {mine >= 0 && PLATE_AT[String(mine)] && (() => {
          const [x, y] = PLATE_AT[String(mine)];
          const z = 2990;
          const eating = myPlate && myPlate.by === me?.id && myPlate.bites < BITES;
          return <i className="diner-hot diner-panelhot diner-mine" title={eating ? `${DISH[myPlate!.dish].eat} (${BITES - myPlate!.bites} left)` : myOrder ? `Your ${DISH[myOrder.dish].name.toLowerCase()} is on its way` : 'Order something'}
            style={{ left: x - 11, top: y - 16, width: 22, height: 18, zIndex: z }}
            onClick={(e) => { e.stopPropagation(); if (eating) { biteSound(); send({ t: 'fit', id: ID, op: 'bite', seat: mine }); } else if (!myOrder) setPanel((p) => (p === 'menu' ? '' : 'menu')); }} />;
        })()}
      </>}
      {/* the menu */}
      {!mini && panel === 'menu' && (
        <div className="diner-panel menu" style={{ zIndex: 3800 }} onClick={(e) => e.stopPropagation()}>
          <h4>The menu</h4>
          {mine < 0 && <p className="tip">Sit at the counter or in a booth to order.</p>}
          {myOrder && <p className="tip">Your {DISH[myOrder.dish].name.toLowerCase()} is on its way{myOrder.grill ? ` (${name(st.cook ?? '')} is cooking it)` : ''}.</p>}
          <div className="dishes">
            {DISHES.map((d) => (
              <button key={d.key} type="button" disabled={mine < 0 || !!myOrder} title={mine < 0 ? 'Sit down first' : `Order ${d.a}`} onClick={() => order(d.key)}>
                <i style={{ backgroundPosition: `0 ${-DISH_ROW[d.key] * PCH}px` }} />
                <span>{d.name}</span><em>{d.price}</em>
              </button>
            ))}
          </div>
          <p className="tip">{shift ? `${name(shift.by)} is on the grill: burgers, pancakes and grilled cheese go to them.` : 'Burgers, pancakes and grilled cheese come off the grill (click it to work a shift).'}</p>
        </div>
      )}
      {!mini && panel === 'regulars' && (
        <div className="diner-panel" style={{ zIndex: 3800 }} onClick={(e) => { e.stopPropagation(); setPanel(''); }} title="Click (or Esc) to shut">
          <h4>The Regulars</h4>
          {tops.some((x) => x.all.length) ? tops.filter((x) => x.all.length).map(({ d, all }) => (
            <span key={d.key}><em>{d.name}</em><b>{all.slice(0, 3).map(([id, n]) => `${name(id)} ${n}`).join(', ')}</b></span>
          )) : <span className="none">Nobody has finished a plate yet. Sit down and order something.</span>}
          <p className="tip">{st.best ? `Best shift on the grill: ${st.best.name}, ${st.best.pts} points (${st.best.well} served well).` : 'Nobody has worked a shift on the grill yet.'}</p>
        </div>
      )}
      {/* the grill, close up, for whoever works it */}
      {!mini && <GrillView st={st} t={t} mine={myShift} />}
    </>
  );
}

// ── the flat-top: where each place on it is, in the room and in the close-up ──
const [GX, GY, GW] = T.grill as number[];
/** A place on the flat-top in the room: three across, two deep. */
const bitAt = (slot: number): [number, number] => [GX + 14 + (slot % 3) * ((GW - 28) / 2), GY + 3 + Math.floor(slot / 3) * 6];
const UNDER = ['#f4d8c0', '#e8b070', '#b8702a', '#5a3014', '#1a0e08'];
/** The colour of a side cooked this far: pale, golden, brown, dark, charcoal. */
function cookedCol(d: number) {
  const u = Math.max(0, Math.min(1, d / CHAR)) * (UNDER.length - 1), i = Math.min(UNDER.length - 2, Math.floor(u)), f = u - i;
  return `color-mix(in srgb, ${UNDER[i + 1]} ${Math.round(f * 100)}%, ${UNDER[i]})`;
}
const RAW_COL: Record<Kind, string> = { burger: '#d8606a', pancakes: '#f4e2b0', grilled: '#f2e4c0' };
const TOP_COL: Record<string, Record<Kind, string>> = {
  under: { burger: '#b8707a', pancakes: '#ecd29a', grilled: '#eedcae' }, good: { burger: '#7a4020', pancakes: '#d8902a', grilled: '#d89a3a' }, burnt: { burger: '#2a1a14', pancakes: '#3a2210', grilled: '#2e1c10' },
};

/** The pieces on the flat-top in the room, small, for everybody to see. */
function GrillBits({ shift, t }: { shift: NonNullable<Diner['shift']>; t: number }) {
  return (
    <>
      {shift.items.map((it) => {
        const [x, y] = bitAt(it.slot), d = done(it, t);
        const top = it.side === 1 ? RAW_COL[it.kind] : TOP_COL[it.g1 === 'raw' ? 'under' : it.g1 || 'good'][it.kind];
        return (
          <span key={it.id}>
            <i className={`diner-bit ${it.kind}`} style={{ left: x - 6, top: y - 2.5, zIndex: 119, background: top, boxShadow: `0 1px 0 ${cookedCol(d)}` }} />
            {d > GOOD[1] && <i className="diner-smoke" style={{ left: x - 1, top: y - 8, zIndex: 121 }} />}
          </span>
        );
      })}
    </>
  );
}

// ── the close-up ──
/** The close-up's size in its own dots (as many as fill its panel at a whole number of screen pixels a dot), the scale
 *  it was last drawn at, and where the places on the flat-top are in it: three across, two deep. */
let VW = 220, VH = 112, SC = 1;
const layoutSlots = (w: number, h: number): [number, number][] => Array.from({ length: SLOTS }, (_, k) => [Math.round(w * (1 + 2 * (k % 3)) / 6), Math.round(22 + (h - 34) * (k < 3 ? 0.22 : 0.76) + 3)]);
let SLOT_XY = layoutSlots(VW, VH);
let sheet: HTMLImageElement | null = null;
/** Out from behind the counter (round its end, by the flap), if I am still at the grill. */
const stepOut = () => { if (mySeat() === COOK_SEAT) send({ t: 'place', place: 'here', x: T.flap[0] + 18, y: T.flap[1] + T.flap[3] + 22 }); };
/** A click on a place on the flat-top (when it was made, by the server's clock). */
const hit = (slot: number) => send({ t: 'fit', id: ID, op: 'flip', slot, at: now() });
const grillImg = () => { if (!sheet) { sheet = new Image(); sheet.src = '/basement/diner/grill.png'; } return sheet; };

/** The flat-top, drawn crisp at its real size (a whole number of screen pixels to each of its dots, the room's zoom and
 *  the screen's pixel ratio included): the ticket rail across the top, the pieces on the steel, each with its gauge
 *  under it (the good band marked), and the words as they go. */
function drawView(g: CanvasRenderingContext2D, Wd: number, Hd: number, sc: number, s: Diner['shift'], t: number) {
  VW = Wd; VH = Hd; SC = sc; SLOT_XY = layoutSlots(Wd, Hd);
  const ox = 0, oy = 0;
  const R = (x: number, y: number, w: number, h: number, c: string) => { g.fillStyle = c; g.fillRect(Math.round((x + ox) * sc), Math.round((y + oy) * sc), Math.round(w * sc), Math.round(h * sc)); };
  const text = (s_: string, x: number, y: number, size: number, c: string, align: CanvasTextAlign = 'left') => {
    g.font = `${Math.round(size * sc)}px VT323, monospace`; g.textAlign = align; g.textBaseline = 'top'; g.fillStyle = c;
    g.fillText(s_, Math.round((x + ox) * sc), Math.round((y + oy) * sc));
  };
  g.imageSmoothingEnabled = false;
  R(-ox, -oy, Wd, Hd, '#16141a');
  // the backsplash: steel tiles, the ticket rail
  for (let y = 0; y < 22; y += 6) for (let x = 0; x < VW; x += 12) { R(x, y, 12, 6, (x / 12 + y / 6) % 2 ? '#8a929c' : '#949ca6'); R(x, y, 12, 1, '#b8c0ca'); R(x, y, 1, 6, '#a8b0ba'); }
  R(0, 2, VW, 2, '#eef2f6'); R(0, 4, VW, 1, '#5a626c');
  // the flat-top: black steel, seasoned, a sheen, the burners' glow under the back
  const gb = VH - 12;
  R(0, 22, VW, gb - 22, '#26262c');
  for (let y = 22; y < gb; y += 2) for (let x = (y / 2) % 2 ? 0 : 3; x < VW; x += 6) R(x, y, 2, 1, '#2c2c33');
  for (let x = -60; x < VW; x += 31) for (let k = 0; k < gb - 22; k += 1) { const xx = x + k * 0.4; if (xx >= 0 && xx < VW) R(xx, 22 + k, 2, 1, 'rgba(140,140,160,0.08)'); }
  R(0, 22, VW, 2, 'rgba(255,120,40,0.35)');
  R(0, gb, VW, 3, '#5a5650'); R(0, gb + 3, VW, 2, '#3a3632'); R(0, gb + 5, VW, 2, '#c8cfd8'); R(0, gb + 7, VW, 5, '#8a929c');
  if (!s) {
    text('The grill is cold.', VW / 2, VH / 2 - 4, 10, '#8a8a96', 'center');
    return;
  }
  // the tickets waiting on the rail
  const fit = Math.max(1, Math.floor((VW - 8) / 36));
  s.rail.slice(0, fit).forEach((tk, j) => {
    const x = 4 + j * 36, left = tk.for ? 1 : Math.max(0, 1 - (t - tk.at) / WAIT_MS);
    R(x, 5, 32, 15, tk.for ? '#fff4c8' : '#f6f2e4'); R(x, 5, 32, 1, '#c8c4b4'); R(x + 31, 6, 1, 14, '#c8c4b4');
    R(x + 14, 3, 4, 3, '#5a626c');
    text(tk.kind === 'grilled' ? 'GR CHEESE' : tk.kind.toUpperCase(), x + 2, 6, 6, '#c8262e');
    text(tk.who.slice(0, 11), x + 2, 12, 6, tk.for ? '#8a5a00' : '#3a3a42');
    if (!tk.for) R(x + 1, 19, 30 * left, 1, left < 0.3 ? '#e04a3a' : '#5aa85a');
  });
  if (s.rail.length > fit) text(`+${s.rail.length - fit}`, VW - 4, 8, 7, '#2a2a30', 'right');
  // the pieces, each with its gauge
  const img = grillImg();
  for (let k = 0; k < SLOTS; k++) {
    const [cx, cy] = SLOT_XY[k];
    const it = s.items.find((i) => i.slot === k);
    R(cx - 18, cy + 12, 36, 1, 'rgba(255,255,255,0.04)');
    text(String(k + 1), cx - 22, cy - 11, 7, '#4a4a56');
    if (!it) continue;
    const d = done(it, t), col = it.side === 1 ? 0 : it.g1 === 'raw' ? 1 : it.g1 === 'burnt' ? 3 : 2;
    // the cooked edge peeping out underneath, then the piece itself, its top coming on as the heat climbs through it
    // (in whole dots, row by row, like the rest of the picture: no smooth curve)
    const edge = cookedCol(d);
    for (let yy = -7; yy < 7; yy++) { const hw = Math.round(13 * Math.sqrt(Math.max(0, 1 - ((yy + 0.5) / 7) ** 2))); if (hw > 0) R(cx - hw, cy + 2 + yy, hw * 2, 1, edge); }
    if (img.complete && img.naturalWidth) {
      const draw = (c: number, a: number) => { g.globalAlpha = a; g.drawImage(img, c * 128, KIND_ROW[it.kind] * 80, 128, 80, Math.round((cx - 16 + ox) * sc), Math.round((cy - 10 + oy) * sc), 32 * sc, 20 * sc); g.globalAlpha = 1; };
      draw(col, 1);
      if (it.side === 1) draw(1, Math.min(0.7, d / GOOD[1] * 0.7));
      if (d > GOOD[1]) draw(3, Math.min(0.6, (d - GOOD[1]) / (CHAR - GOOD[1])));
    }
    // sizzle, and smoke once it is past the band
    for (let j = 0; j < 4; j++) {
      const a = (t / 90 + j * 37 + k * 11) % 20;
      if (a < 3) R(cx - 14 + ((j * 9 + k * 5) % 28), cy - 6 + ((j * 7) % 12), 1, 1, 'rgba(255,240,200,0.8)');
    }
    if (d > GOOD[1]) for (let j = 0; j < 3; j++) { const a = ((t / 40 + j * 33) % 100) / 100; R(cx - 4 + j * 4 + Math.sin(a * 6 + j) * 2, cy - 10 - a * 16, 2, 2, `rgba(${d > CHAR - 2 ? '60,60,64' : '200,200,210'},${0.5 * (1 - a)})`); }
    // whose it is, and which side
    text(it.for ? `${it.who.slice(0, 10)}'s` : it.who.slice(0, 16), cx, cy - 18, 6, it.for ? '#ffd23a' : '#9a9aa8', 'center');
    // the gauge: how done the side underneath is, the good band marked, a tick where the perfect moment is
    const gx = cx - 16, gy = cy + 12, gw = 32, u = Math.min(1, d / CHAR);
    R(gx - 1, gy - 1, gw + 2, 5, '#0c0c10');
    R(gx + (GOOD[0] / CHAR) * gw, gy, ((GOOD[1] - GOOD[0]) / CHAR) * gw, 3, '#1e4a24');
    R(gx, gy, gw * u, 3, d < GOOD[0] ? '#e8c040' : d <= GOOD[1] ? '#5ae06a' : '#e04a3a');
    R(gx + (GOOD[0] / CHAR) * gw, gy - 2, 1, 7, '#f4f4f8'); R(gx + (GOOD[1] / CHAR) * gw, gy - 2, 1, 7, '#f4f4f8');
    R(gx + (PERFECT / CHAR) * gw, gy - 3, 1, 9, '#ffd23a'); R(gx + (PERFECT / CHAR) * gw - 1, gy - 4, 3, 1, '#ffd23a');
    text(it.side === 1 ? 'flip' : 'serve', cx + 18, gy - 2, 6, it.side === 1 ? '#c8ccd8' : '#ffd23a');
  }
  // the words, rising off the pieces
  for (const w of s.words) {
    const e = t - w.at;
    if (e > 1300) continue;
    const [cx, cy] = SLOT_XY[w.slot];
    g.globalAlpha = Math.min(1, 2 - e / 650);
    g.font = `bold ${Math.round(8 * sc)}px VT323, monospace`; g.textAlign = 'center'; g.textBaseline = 'middle';
    const x = (cx + ox) * sc, y = (cy - 25 - e / 120 + oy) * sc;
    const tw = g.measureText(w.word).width;
    g.fillStyle = 'rgba(16,14,20,0.85)'; g.fillRect(Math.round(x - tw / 2 - 2 * sc), Math.round(y - 5 * sc), Math.round(tw + 4 * sc), Math.round(10 * sc));
    g.fillStyle = '#16141a'; g.fillText(w.word, x + sc, y + sc);
    g.fillStyle = w.good ? '#8affa0' : '#ff8a7a'; g.fillText(w.word, x, y);
    g.globalAlpha = 1;
  }
}

function GrillView({ st, t, mine }: { st: Diner; t: number; mine: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [shown, setShown] = useState<number>(0);
  const s = st.shift;
  const last = st.last;
  const lastMine = !!last && last.by === myId() && now() - last.at < 60_000;
  const open = mine || (lastMine && shown !== last!.at);
  // the picture, every frame while it is open
  useEffect(() => {
    if (!open) return;
    let raf = 0;
    const loop = () => {
      raf = requestAnimationFrame(loop);
      const cv = canvas.current, d = diner();
      if (!cv || !cv.parentElement || !d) return;
      const rc = cv.parentElement.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
      const dw = rc.width * dpr, dh = rc.height * dpr;
      if (dw < 16 || dh < 16) return;
      const sc = Math.max(1, Math.min(Math.round(dh / 104), Math.floor(dw / 190)));
      const Wd = Math.floor(dw / sc), Hd = Math.floor(dh / sc);
      if (cv.width !== Wd * sc || cv.height !== Hd * sc) { cv.width = Wd * sc; cv.height = Hd * sc; }
      const pw = `${(((Wd * sc) / dw) * 100).toFixed(3)}%`, ph = `${(((Hd * sc) / dh) * 100).toFixed(3)}%`;
      if (cv.style.width !== pw || cv.style.height !== ph) { cv.style.width = pw; cv.style.height = ph; }
      const g = cv.getContext('2d');
      if (g) drawView(g, Wd, Hd, sc, d.shift && d.shift.by === myId() ? d.shift : null, now());
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [open]);
  // keys: 1 to 6 for the places on the flat-top (or Q W E / A S D), Esc to step away; Space for another shift
  useEffect(() => {
    if (!open) return;
    const down = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement | null)?.closest?.('input, textarea, select, [contenteditable]') || e.ctrlKey || e.metaKey || e.altKey) return;
      const d = diner();
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (d?.shift?.by === myId()) send({ t: 'fit', id: ID, op: 'stop' }); else { setShown(d?.last?.at ?? 0); stepOut(); } return; }
      if (e.code === 'Space' && !(d?.shift)) { e.preventDefault(); e.stopPropagation(); if (!e.repeat) send({ t: 'fit', id: ID, op: 'cook' }); return; }
      const k = '123456'.indexOf(e.key) >= 0 ? '123456'.indexOf(e.key) : 'qweasd'.indexOf(e.key.toLowerCase());
      if (k < 0 || d?.shift?.by !== myId()) return;
      e.preventDefault(); e.stopPropagation();
      if (!e.repeat) hit(k);
    };
    window.addEventListener('keydown', down, true);
    return () => window.removeEventListener('keydown', down, true);
  }, [open]);
  if (!open) return null;
  const click = (e: ReactMouseEvent<HTMLDivElement>) => {
    e.stopPropagation();
    const cv = canvas.current;
    if (!cv || !s || s.by !== myId()) return;
    const rc = cv.getBoundingClientRect();
    const sc = cv.width / rc.width;                                  // (backing pixels to CSS pixels)
    const dpx = (e.clientX - rc.left) * sc, dpy = (e.clientY - rc.top) * sc;
    const x = dpx / SC, y = dpy / SC;
    let bestK = -1, bestD = 22;
    SLOT_XY.forEach(([sx, sy], k) => { const dd = Math.hypot((x - sx) * 0.8, y - sy); if (dd < bestD && s.items.some((i) => i.slot === k)) { bestD = dd; bestK = k; } });
    if (bestK >= 0) hit(bestK);
  };
  const left = s ? Math.max(0, Math.ceil((s.end - t) / 1000)) : 0;
  return (
    <div className="diner-view" style={{ zIndex: 3600 }} onClick={(e) => e.stopPropagation()}>
      <div className="dv-screen" onClick={click}>
        <canvas ref={canvas} />
        {!s && last && (
          <div className="dv-done">
            <b>{last.best ? 'A new record!' : 'Shift over'}</b>
            <span>{last.well} served well ({last.perfect} perfect clicks) · {last.raw} raw · {last.burnt} burnt · {last.dropped} walked out</span>
            <span className="pts">{last.pts} points{st.best && !last.best ? ` (best: ${st.best.name}, ${st.best.pts})` : ''}</span>
            <span className="row">
              <button type="button" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'cook' }); }}>Another shift (Space)</button>
              <button type="button" className="off" onClick={(e) => { e.stopPropagation(); setShown(last.at); stepOut(); }}>Done (Esc)</button>
            </span>
          </div>
        )}
      </div>
      {s && t - s.start < 12_000 && <i className="dv-hint">Click a piece (or keys 1 to 6) to flip it, then again to serve it, as its gauge reaches the gold tick: the nearer, the more points</i>}
      <div className="dv-bar">
        <span className="dv-title">THE GRILL</span>
        <span>Time <b>{left}s</b></span>
        <span>Well <b>{s?.well ?? last?.well ?? 0}</b></span>
        <span>Raw <b className="bad">{s?.raw ?? last?.raw ?? 0}</b></span>
        <span>Burnt <b className="bad">{s?.burnt ?? last?.burnt ?? 0}</b></span>
        <span>Walked <b className="bad">{s?.dropped ?? last?.dropped ?? 0}</b></span>
        <span>Perfect <b>{s?.perfect ?? last?.perfect ?? 0}</b></span>
        <span>Points <b>{s?.pts ?? last?.pts ?? 0}</b></span>
        {s && <button type="button" onClick={(e) => { e.stopPropagation(); send({ t: 'fit', id: ID, op: 'stop' }); }}>Step away (Esc)</button>}
      </div>
    </div>
  );
}

