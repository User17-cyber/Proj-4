#!/usr/bin/env node
// Tiny static server, no dependencies: node serve.js [port]
const http = require('http'), fs = require('fs'), path = require('path');
const root = __dirname, port = +process.argv[2] || 8083;
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.mp3': 'audio/mpeg', '.woff2': 'font/woff2', '.bin': 'application/octet-stream' };
http.createServer((q, s) => {
  let f; try { f = path.normalize(path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname))); } catch { s.writeHead(400).end(); return; }
  if (f !== root && !f.startsWith(root + path.sep)) { s.writeHead(403).end(); return; }
  fs.stat(f, (e, st) => {
    if (!e && st.isDirectory()) { f = path.join(f, 'index.html'); }
    fs.readFile(f, (e2, b) => { if (e2) { s.writeHead(404).end('Not found'); return; } s.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream', 'Content-Length': b.length, 'Cache-Control': 'no-cache' }); s.end(q.method === 'HEAD' ? undefined : b); });
  });
}).listen(port, '127.0.0.1', () => console.log(`BLACK ICE is at http://localhost:${port}`)).on('error', e => { console.error(e.code === 'EADDRINUSE' ? `Port ${port} is busy. Try: node serve.js ${port + 1}` : e.message); process.exit(1); });
