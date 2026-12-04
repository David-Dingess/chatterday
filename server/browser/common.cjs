// What the shared browser's page is kept to, whichever program is running it (chrome-host.cjs: the real Google Chrome):
// the proxy that lets it out onto the internet and nowhere nearer, and what may be typed into its address bar.
// (host.cjs, the Electron one, has its own copy of both from before there were two.)
const dns = require('node:dns');
const http = require('node:http');
const net = require('node:net');

function publicV4(ip) {
  const [a, b] = ip.split('.').map(Number);
  if (a === 0 || a === 10 || a === 127 || a >= 224) return false;
  if (a === 100 && b >= 64 && b <= 127) return false;        // Tailscale, and carrier NAT
  if (a === 169 && b === 254) return false;
  if (a === 172 && b >= 16 && b <= 31) return false;
  if (a === 192 && (b === 168 || b === 0)) return false;
  if (a === 198 && (b === 18 || b === 19)) return false;
  return true;
}
function publicIp(ip) {
  if (net.isIPv4(ip)) return publicV4(ip);
  if (!net.isIPv6(ip)) return false;
  const s = ip.toLowerCase();
  const mapped = /^::ffff:(\d+\.\d+\.\d+\.\d+)$/.exec(s);
  if (mapped) return publicV4(mapped[1]);
  if (s === '::' || s === '::1' || s.startsWith('::ffff:')) return false;
  const first = parseInt(s.split(':')[0] || '0', 16);
  if ((first & 0xfe00) === 0xfc00 || (first & 0xffc0) === 0xfe80 || (first & 0xff00) === 0xff00) return false;      // private, link-local, multicast
  return true;
}

/**
 * Starts the proxy on a port of its own on this PC, and gives the port. Everything the page fetches comes through it:
 * each name is looked up here, and anything that is not out on the internet (this PC, 192.168.x, Tailscale, a router's
 * page) is refused, whatever name it goes by. `own` are the few ports on this PC the browser itself needs (the page
 * that publishes its picture, and LiveKit's door): those alone are let through.
 */
function startProxy(own = []) {
  const mine = (host, port) => (host === '127.0.0.1' || host === 'localhost') && own.includes(Number(port));
  /** The address a name really leads to, or null if any of them is this PC or the home network. */
  const outThere = (host, port) => {
    host = host.replace(/^\[|\]$/g, '');
    if (mine(host, port)) return Promise.resolve('127.0.0.1');
    if (net.isIP(host)) return Promise.resolve(publicIp(host) ? host : null);
    return new Promise((resolve) => dns.lookup(host, { all: true, verbatim: false }, (err, list) => {
      if (err || !list || !list.length || !list.every((a) => publicIp(a.address))) return resolve(null);
      resolve(list[0].address);
    }));
  };
  const refuse = (sock) => { try { sock.end('HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n'); } catch { /* gone */ } };
  const server = http.createServer(async (req, res) => {        // plain http: the whole address is in the request
    let u;
    try { u = new URL(req.url); } catch { res.writeHead(400).end(); return; }
    const ip = u.protocol === 'http:' ? await outThere(u.hostname, u.port || 80) : null;
    if (!ip) { res.writeHead(403, { 'Content-Type': 'text/plain' }).end('The shared browser only opens pages out on the internet.'); return; }
    const headers = { ...req.headers };
    delete headers['proxy-connection'];
    const up = http.request({ host: ip, port: u.port || 80, method: req.method, path: u.pathname + u.search, headers, setHost: false }, (r) => {
      res.writeHead(r.statusCode || 502, r.headers);
      r.pipe(res);
    });
    up.on('error', () => { if (!res.headersSent) res.writeHead(502); res.end(); });
    req.pipe(up);
  });
  server.on('connect', async (req, sock, head) => {              // https and websockets: a tunnel to the address
    sock.on('error', () => {});
    const m = /^(\[[0-9a-f:.]+\]|[^:]+):(\d+)$/i.exec(req.url || '');
    const ip = m ? await outThere(m[1], m[2]) : null;
    if (!ip) return refuse(sock);
    const up = net.connect(Number(m[2]), ip, () => {
      sock.write('HTTP/1.1 200 Connection Established\r\n\r\n');
      if (head && head.length) up.write(head);
      up.pipe(sock); sock.pipe(up);
    });
    up.on('error', () => refuse(sock));
    sock.on('close', () => up.destroy());
    up.on('close', () => sock.destroy());
  });
  server.on('clientError', (_e, sock) => sock.destroy());
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server.address().port)));
}

const webAddress = (url) => /^https?:\/\//i.test(url);
/** What somebody typed into the address bar: an address if it reads as one, else a search for it. Never a file, a
 *  chrome:// page or a line of script. */
function addressOf(text, search) {
  const t = String(text || '').trim().slice(0, 2000);
  if (!t) return null;
  if (/^https?:\/\//i.test(t)) { try { return new URL(t).href; } catch { return null; } }
  if (/^[a-z][a-z0-9+.-]*:/i.test(t) && !/^[\w.-]+:\d+(\/|$)/.test(t)) return null;
  if (!/\s/.test(t) && /^[\w-]+(\.[\w-]+)+(:\d+)?(\/.*)?$/.test(t)) { try { return new URL('https://' + t).href; } catch { /* a search, then */ } }
  return search + encodeURIComponent(t);
}

module.exports = { startProxy, addressOf, webAddress };
