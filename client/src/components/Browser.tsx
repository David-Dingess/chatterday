// The Browser: one web page, on the host's PC, that everybody who opens this sees and can drive together (a film, an
// article, a shop). What it is and how it is kept safe is in server/browser/host.cjs; the connection is
// client/src/browser.ts. Here: the bar (back, forward, reload, the address), and the picture, which takes this PC's
// mouse and keyboard and sends them to the page. Anybody can drive; whoever clicked, typed or scrolled last has the
// mouse, and everybody else sees their pointer with their name beside it.
import { useEffect, useRef, useState } from 'react';
import { browserVideo, enterBrowser, leaveBrowser, powerBrowser, setBrowserVolume, toBrowser, useBrowser } from '../browser';
import { useStore } from '../store';
import { Icon } from './ui';
import '../browser.css';

const unit = (v: number) => Math.min(1, Math.max(0, v));
const modsOf = (e: { shiftKey: boolean; ctrlKey: boolean; altKey: boolean; metaKey: boolean }) =>
  [e.shiftKey && 'shift', e.ctrlKey && 'ctrl', e.altKey && 'alt', e.metaKey && 'meta'].filter(Boolean);

/** The picture of the page. With the mouse over it, the mouse is the page's; clicked, so is the keyboard. */
function Screen() {
  const box = useRef<HTMLDivElement>(null);
  const vid = useRef<HTMLVideoElement>(null);
  const rev = useBrowser((s) => s.rev);
  const cursor = useBrowser((s) => s.page.cursor);
  const at = useBrowser((s) => s.at);
  const me = useStore((s) => s.me?.id);
  const [, tick] = useState(0);

  useEffect(() => {
    const track = browserVideo(), el = vid.current;
    if (!track || !el) return;
    track.attach(el);
    return () => { track.detach(el); };
  }, [rev]);

  // Somebody else's pointer fades a few seconds after it last moved.
  useEffect(() => {
    if (!at) return;
    const t = window.setTimeout(() => tick((n) => n + 1), 4100);
    return () => window.clearTimeout(t);
  }, [at]);

  // The mouse and the keyboard, listened to on the picture itself (not through React): the wheel has to be stopped
  // from scrolling the app, and a key typed into the page must not also reach the app's own keys (walking about the
  // room, the whiteboard's shortcuts).
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const where = (e: MouseEvent) => {
      const r = el.getBoundingClientRect();
      return { x: unit((e.clientX - r.left) / r.width), y: unit((e.clientY - r.top) / r.height) };
    };
    let moved: { x: number; y: number } | null = null, moveTimer = 0;
    const move = (e: PointerEvent) => {
      moved = where(e);
      moveTimer ||= window.setTimeout(() => { moveTimer = 0; if (moved) toBrowser({ k: 'm', ...moved }, true); moved = null; }, 33);
    };
    const down = (e: PointerEvent) => {
      if (e.button > 2) return;
      e.preventDefault();
      el.focus({ preventScroll: true });
      try { el.setPointerCapture(e.pointerId); } catch { /* the drag just ends at the edge, then */ }
      toBrowser({ k: 'd', ...where(e), b: e.button, n: e.detail || 1, mods: modsOf(e) });
    };
    const up = (e: PointerEvent) => {
      if (e.button > 2) return;
      toBrowser({ k: 'u', ...where(e), b: e.button, n: e.detail || 1, mods: modsOf(e) });
    };
    let wheel = { dx: 0, dy: 0, x: 0, y: 0 }, wheelTimer = 0;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const by = e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? 600 : 1;
      wheel = { ...where(e), dx: wheel.dx + e.deltaX * by, dy: wheel.dy + e.deltaY * by };
      wheelTimer ||= window.setTimeout(() => { wheelTimer = 0; toBrowser({ k: 'w', ...wheel }); wheel = { dx: 0, dy: 0, x: 0, y: 0 }; }, 25);
    };
    const key = (e: KeyboardEvent) => {
      const p = useStore.getState().prefs;
      if (p.ptt && e.code === p.pttKey) return;                      // push-to-talk stays the app's
      if (e.key === 'F11' || e.key === 'F12') return;                // full screen, and the inspector
      e.stopPropagation();
      const chord = e.ctrlKey || e.metaKey;
      if (chord && e.key.toLowerCase() === 'v') return;              // pasting: this PC's clipboard arrives as 'paste', below
      e.preventDefault();
      if (e.key === 'Unidentified' || e.key === 'Dead' || e.key === 'Process') return;
      toBrowser({ k: 'key', down: e.type === 'keydown', key: e.key, mods: modsOf(e) });
    };
    const paste = (e: ClipboardEvent) => {
      e.preventDefault();
      const text = e.clipboardData?.getData('text/plain') ?? '';
      if (text) toBrowser({ k: 'text', text: text.slice(0, 8000) });
    };
    const menu = (e: Event) => e.preventDefault();
    el.addEventListener('pointermove', move);
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('wheel', onWheel, { passive: false });
    el.addEventListener('keydown', key);
    el.addEventListener('keyup', key);
    el.addEventListener('paste', paste);
    el.addEventListener('contextmenu', menu);
    return () => {
      window.clearTimeout(moveTimer); window.clearTimeout(wheelTimer);
      el.removeEventListener('pointermove', move);
      el.removeEventListener('pointerdown', down);
      el.removeEventListener('pointerup', up);
      el.removeEventListener('wheel', onWheel);
      el.removeEventListener('keydown', key);
      el.removeEventListener('keyup', key);
      el.removeEventListener('paste', paste);
      el.removeEventListener('contextmenu', menu);
    };
  }, []);

  const theirs = at && at.by !== me && Date.now() - at.when < 4000 ? at : null;
  return (
    <div className="browser-screen" ref={box} tabIndex={0} style={{ cursor }} title="">
      <video ref={vid} autoPlay playsInline muted />
      {theirs && <div className="browser-pointer" style={{ left: `${theirs.x * 100}%`, top: `${theirs.y * 100}%` }}><i /><b>{theirs.name}</b></div>}
    </div>
  );
}

/** The address: what the page is on, until somebody starts typing a new one. Enter goes there (or searches for it). */
function Address() {
  const url = useBrowser((s) => s.page.url || s.shared.url);
  const [text, setText] = useState<string | null>(null);
  return (
    <form className="browser-address" onSubmit={(e) => {
      e.preventDefault();
      if (text?.trim()) toBrowser({ k: 'nav', url: text.trim() });
      setText(null);
      (document.activeElement as HTMLElement | null)?.blur();
    }}>
      <input type="text" value={text ?? url} spellCheck={false} placeholder="Search, or type an address" aria-label="Address"
        onChange={(e) => setText(e.target.value)} onFocus={(e) => e.target.select()} onBlur={() => setText(null)}
        onKeyDown={(e) => { if (e.key === 'Escape') { setText(null); e.currentTarget.blur(); } }} />
    </form>
  );
}

export function Browser() {
  const shared = useBrowser((s) => s.shared);
  const phase = useBrowser((s) => s.phase);
  const error = useBrowser((s) => s.error);
  const page = useBrowser((s) => s.page);
  const volume = useBrowser((s) => s.volume);
  const me = useStore((s) => s.me);
  const users = useStore((s) => s.users);
  const view = useRef<HTMLDivElement>(null);
  const admin = me?.role === 'admin';

  useEffect(() => { enterBrowser(); return leaveBrowser; }, []);

  const others = shared.viewers.filter((id) => id !== me?.id).map((id) => users[id]?.name ?? 'someone');
  const driving = page.driver ? (page.driver === me?.id ? 'You have the mouse' : `${page.driverName} has the mouse`) : 'Anybody can click, scroll and type';
  const full = () => void (document.fullscreenElement === view.current ? document.exitFullscreen() : view.current?.requestFullscreen());
  const why = !shared.can ? (shared.off ? 'The shared browser is switched off.' : 'There is no shared browser on this server.')
    : phase === 'error' ? `The shared browser could not be reached (${error}). Trying again…`
    : phase !== 'live' ? 'Starting the browser…' : '';

  return (
    <div className="browser-view" ref={view}>
      <div className="browser-bar">
        <button className="icon" title="Back" disabled={!page.back} onClick={() => toBrowser({ k: 'back' })}>←</button>
        <button className="icon" title="Forward" disabled={!page.fwd} onClick={() => toBrowser({ k: 'fwd' })}>→</button>
        <button className="icon" title={page.loading ? 'Stop loading' : 'Reload'} onClick={() => toBrowser({ k: page.loading ? 'stop' : 'reload' })}>{page.loading ? '✕' : '↻'}</button>
        <Address />
        <span className="browser-who" title={others.length ? `Also here: ${others.join(', ')}` : 'Nobody else has the Browser open'}>{driving}{others.length > 0 && <em><Icon name="eye" size={12} /> {others.length + 1}</em>}</span>
        <label className="browser-vol" title="Volume of the page's sound, for you"><Icon name="speaker" />
          <input type="range" min={0} max={1} step={0.05} value={volume} onChange={(e) => setBrowserVolume(Number(e.target.value))} />
        </label>
        <button className="icon" title="Full screen" onClick={full}><Icon name="full" /></button>
        {admin && shared.can && <button className="icon" title="Switch the Browser off for everybody. It stays off until you switch it back on." onClick={() => powerBrowser(false)}><Icon name="stop" /></button>}
        <button className="icon" title="Back to the room" onClick={() => useStore.setState({ view: { kind: 'hangout' } })}><Icon name="close" /></button>
      </div>
      <div className="browser-stage">
        {shared.can && <Screen />}
        {why && (
          <div className="browser-note">
            <p>{why}</p>
            {!shared.can && shared.off && admin && <button className="primary" onClick={() => { powerBrowser(true); leaveBrowser(); window.setTimeout(enterBrowser, 300); }}>Switch it on</button>}
            {shared.can && phase !== 'live' && <small>It runs on the host's PC. Everybody who opens it sees the same page, and anybody can drive.</small>}
          </div>
        )}
      </div>
    </div>
  );
}
