// The downtown rooftop's shared numbers and rules: read by the page (rooftop.tsx) and the server
// (server/basement/rooftop.ts). No DOM in here.
//
// Fireworks: a launch is a shell and a colour, a seed (so every page draws the same burst) and a moment on the server's
// clock; the rocket climbs for RISE_MS and its burst lasts LIFE_MS. The wind is only for the flag on the parapet.

export const ID = 'rooftop';

export const SHELLS = [
  { key: 'peony', name: 'Peony', say: 'A great round burst' },
  { key: 'willow', name: 'Willow', say: 'Gold that weeps down slowly' },
  { key: 'ring', name: 'Ring', say: 'A ring of stars, tilted' },
  { key: 'crackle', name: 'Crackle', say: 'A burst that crackles as it falls' },
  { key: 'palm', name: 'Palm', say: 'Thick arms falling like palm fronds' },
  { key: 'heart', name: 'Heart', say: 'A heart, for somebody' },
] as const;
export const COLOURS = [
  { key: 'red', name: 'Red', c: '#ff4a52', l: '#ffc0b8' },
  { key: 'gold', name: 'Gold', c: '#ffb43a', l: '#fff0b0' },
  { key: 'green', name: 'Green', c: '#4aff7a', l: '#d0ffd8' },
  { key: 'blue', name: 'Blue', c: '#4a8aff', l: '#c8dcff' },
  { key: 'violet', name: 'Violet', c: '#c860ff', l: '#f0d0ff' },
  { key: 'silver', name: 'Silver', c: '#dce4f0', l: '#ffffff' },
] as const;

/** A rocket's climb and its burst's life (ms). */
export const RISE_MS = 1300;
export const LIFE_MS = 3400;
/** One launch each this often (ms). */
export const FW_GAP = 3000;
/** Three launches inside FINALE_WINDOW by people and the server answers with a volley of its own, at most once in
 *  FINALE_REST. */
export const FINALE_N = 3;
export const FINALE_WINDOW = 5000;
export const FINALE_REST = 30_000;
export const FINALE_SHOTS = 12;

export type Launch = { id: number; shell: number; col: number; seed: number; x: number; at: number; by: string; far?: boolean; fin?: boolean };

/** Where one must stand to light a rocket (at the crate): the page sends where its person is, and the server holds them
 *  to it. */
export const atCrate = (x: number, y: number) => x >= 110 && x <= 190 && y >= 120 && y <= 168;

export type Wind = { v: number; gust: number; cross: number; seed: number; until: number };
export type Row = { name: string; n: number };
export type Roof = { launches: Launch[]; rows: Record<string, Row>; wind: Wind; now: number };

/** A small seeded generator (the same numbers on every page and on the server). */
export function rng(seed: number) {
  let a = (seed >>> 0) || 1;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** The spell of wind at a moment (the server's choice; here only its shape). */
export const WIND_MS = 150_000;
