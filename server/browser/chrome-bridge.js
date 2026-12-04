// The publishing page's way to chrome-host.cjs when the shared browser is the real Chrome: the same `host` that
// preload.cjs gives it under Electron, over Chrome's debugging line instead. chrome-host.cjs hears window.hostSend
// (a function it put here), and says things back by calling window.fromHost.
/* global hostSend */
(() => {
  const tell = (m) => hostSend(JSON.stringify(m));
  const says = [], byes = [];
  let gotSettings;
  const settings = new Promise((resolve) => { gotSettings = resolve; });
  window.fromHost = (m) => {
    if (m.t === 'settings') gotSettings(m.cfg);
    else if (m.t === 'say') for (const f of says) f(m.text, m.reliable);
    else if (m.t === 'bye') for (const f of byes) f();
    else if (m.t === 'start') window.chatterdayStart && window.chatterdayStart();      // (called at a "click" of the host's making: Chrome hands a tab over only then)
  };
  window.host = {
    settings: () => settings,
    input: (id, name, text) => tell({ t: 'input', id, name, text }),
    live: (on, note) => tell({ t: 'live', on, note }),
    log: (text) => tell({ t: 'log', text: String(text) }),
    onSay: (f) => says.push(f),
    onBye: (f) => byes.push(f),
    /** Asks to be started (again): the host then calls window.chatterdayStart, at a click. */
    askStart: (ms) => tell({ t: 'start', ms: ms || 0 }),
  };
  tell({ t: 'ready' });
})();
