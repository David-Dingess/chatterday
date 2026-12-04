// The publishing window's way to the rest of the shared browser's program (host.cjs).
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('host', {
  settings: () => ipcRenderer.invoke('settings'),
  /** Something a viewer did (a click, a key, an address): who, and what, as they sent it. */
  input: (id, name, text) => ipcRenderer.send('input', id, name, text),
  live: (on, note) => ipcRenderer.send('live', on, note),
  log: (text) => ipcRenderer.send('log', String(text)),
  onSay: (fn) => ipcRenderer.on('say', (_e, text, reliable) => fn(text, reliable)),
  onBye: (fn) => ipcRenderer.on('bye', () => fn()),
});
