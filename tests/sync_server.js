// Runs sync/Code.gs with stand-ins for Google's services, for test_sync.py. Prints nothing; port from argv.
const fs = require('fs'), http = require('http'), vm = require('vm'), crypto = require('crypto'), path = require('path');
class Sheet {
  constructor(n) { this.n = n; this.d = []; this.max = 3; }
  getLastRow() { return this.d.length; } getMaxRows() { return this.max; } insertRowsAfter(_, k) { this.max += k; } setFrozenRows() {}
  appendRow(r) { this.d.push(r); this.max = Math.max(this.max, this.d.length); } deleteRow(i) { this.d.splice(i - 1, 1); }
  getRange(r, c, h = 1, w = 1) {
    if (r + h - 1 > this.max) throw new Error('outside the grid');
    const self = this, o = {
      getValues: () => Array.from({ length: h }, (_, i) => Array.from({ length: w }, (_, j) => (self.d[r - 1 + i] || [])[c - 1 + j] ?? '')),
      setValues(v) { v.forEach((x, i) => x.forEach((y, j) => { if (String(y).length > 50000) throw new Error('cell too long'); (self.d[r - 1 + i] = self.d[r - 1 + i] || [])[c - 1 + j] = y; })); return o; },
      setValue(v) { return o.setValues([[v]]); }, setNumberFormat: () => o };
    return o;
  }
}
const tabs = {}, cache = new Map(); let me = 'lauren@act.test';
const ctx = vm.createContext({
  console: { error() {}, log() {} }, Map, Set, Date, JSON,
  SpreadsheetApp: { getActiveSpreadsheet: () => ({ getSheetByName: n => tabs[n] || null, insertSheet: n => tabs[n] = new Sheet(n) }) },
  Session: { getActiveUser: () => ({ getEmail: () => me }), getEffectiveUser: () => ({ getEmail: () => 'owner@act.test' }) },
  Utilities: { DigestAlgorithm: { SHA_256: 1 }, computeDigest: (_, t) => crypto.createHash('sha256').update(t).digest().reduce((a, b) => a.concat(b > 127 ? b - 256 : b), []), base64Encode: b => Buffer.from(b).toString('base64'), getUuid: () => crypto.randomUUID() },
  CacheService: { getScriptCache: () => ({ get: k => cache.get(k) || null, put: (k, v) => cache.set(k, v), remove: k => cache.delete(k) }) },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
  ContentService: { MimeType: { JSON: 1 }, createTextOutput: t => ({ t, setMimeType() { return this; } }) },
  HtmlService: { createHtmlOutput: t => ({ t, setTitle() { return this; }, addMetaTag() { return this; } }) },
});
vm.runInContext(fs.readFileSync(path.join(__dirname, '../sync/Code.gs'), 'utf8'), ctx);
ctx.setup(); let down = false;
http.createServer((q, s) => {
  let b = ''; q.on('data', x => b += x); q.on('end', () => {
    const h = { 'Access-Control-Allow-Origin': '*' };
    if (q.url === '/code') { try { s.writeHead(200, h); s.end(ctx.makeCode()); } catch (e) { s.end('refused'); } }
    else if (q.url === '/page') { s.writeHead(200, { 'Content-Type': 'text/html' }); s.end(ctx.doGet().t); }
    else if (q.url === '/tabs') { s.writeHead(200, h); s.end(JSON.stringify(Object.fromEntries(Object.entries(tabs).map(([k, t]) => [k, t.d])))); }
    else if (q.url.startsWith('/me/')) { me = q.url.slice(4); s.writeHead(200, h); s.end(); }
    else if (q.url === '/block') { tabs.Devices.d.slice(1).forEach(r => r[5] = 'yes'); s.writeHead(200, h); s.end(); }
    else if (q.url.startsWith('/down/')) { down = q.url.endsWith('1'); s.writeHead(200, h); s.end(); }
    else if (q.method === 'POST' && !down) { s.writeHead(200, h); s.end(ctx.doPost({ postData: { contents: b } }).t); }
    else { s.writeHead(q.method === 'OPTIONS' ? 405 : 500, h); s.end(); }
  });
}).listen(+process.argv[2]);
