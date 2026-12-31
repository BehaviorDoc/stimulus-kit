/**
 * Shared scores for the Digital Stimulus Kit. Bound to a private Google Sheet; see README.md in this folder.
 * The same project is deployed twice: once for the organization's accounts (doGet, sign-in) and once for anyone (doPost, the kit).
 * doPost answers only with a device token that a signed-in staff member created.
 */
const KIT_URL = 'https://behaviordoc.github.io/stimulus-kit/';
const TOKEN_DAYS = 30;      // then staff sign in again, so people who leave lose access
const CODE_MINUTES = 10;
const CHUNK = 45000;        // a cell holds 50,000 characters
const CHUNKS = 5;
const DATA_HEAD = ['Learner', 'Type', 'Id', 'Instrument', 'Date', 'Label', 'Assessor', 'Status', 'Points', 'Rev', 'Changed by', 'Data 1', 'Data 2', 'Data 3', 'Data 4', 'Data 5'];
const META = 11;
const DEV_HEAD = ['Token hash', 'Email', 'Signed in', 'Expires', 'Last used', 'Blocked (type yes)'];
const LOG_HEAD = ['Time', 'Email', 'Action', 'Learner'];

function tab_(name, head) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let s = ss.getSheetByName(name);
  if (!s) { s = ss.insertSheet(name); s.getRange(1, 1, 1, head.length).setValues([head]); s.setFrozenRows(1); }
  return s;
}

/** Run once from the editor: makes the tabs and asks for the permissions. */
function setup() { tab_('Data', DATA_HEAD); tab_('Devices', DEV_HEAD); tab_('Log', LOG_HEAD); }

const domainOf_ = e => String(e || '').split('@')[1] || '';
/** The signed-in staff member, or '' for anyone outside the organization. */
function staff_() {
  const me = Session.getActiveUser().getEmail(), owner = Session.getEffectiveUser().getEmail();
  return me && domainOf_(me) === domainOf_(owner) ? me : '';
}
/** Starts with a letter: a cell that starts with + or looks like a number would be changed by the sheet, and that device refused. */
const hash_ = t => 'h' + Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, t).map(b => ('0' + (b & 255).toString(16)).slice(-2)).join('');
const secret_ = () => (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '');
/** Text a person typed must never run as a formula in the sheet. */
const plain_ = v => { const s = String(v == null ? '' : v).slice(0, 200); return /^[=+\-@']/.test(s) ? "'" + s : s; };
const log_ = (email, action, learner) => tab_('Log', LOG_HEAD).appendRow([new Date(), email, action, plain_(learner || '')]);

/* ---------- sign-in page (the organization's accounts only) ---------- */
function doGet() {
  const me = staff_();
  const esc = s => s.replace(/[&<>"]/g, c => '&#' + c.charCodeAt(0) + ';');
  const body = me ? `<h1>Connect this device to shared scores</h1><p>Signed in as <b>${esc(me)}</b>.</p>
<p>After you connect, typing a learner's initials in the Stimulus Kit on this device brings up that learner's scores. Only connect a device that ACT staff use.</p>
<button id="b">Connect</button><div id="r" hidden><p><a id="a" target="_top">Open the kit</a></p><p>Using the kit from the iPad home screen? Copy this code and paste it there:</p><input id="c" readonly></div><p id="m" role="status"></p>
<script>var b=document.getElementById('b'),m=document.getElementById('m');b.onclick=function(){b.disabled=true;m.textContent='Connecting…';google.script.run.withSuccessHandler(function(c){m.textContent='The code works once, for ${CODE_MINUTES} minutes.';b.hidden=true;document.getElementById('r').hidden=false;document.getElementById('a').href=${JSON.stringify(KIT_URL)}+'#connect='+c;document.getElementById('c').value=c}).withFailureHandler(function(e){b.disabled=false;m.textContent='Could not connect: '+e.message}).makeCode()}</script>`
    : '<h1>Sign in with your work account</h1><p>This page only opens for the organization\'s own Google accounts.</p>';
  return HtmlService.createHtmlOutput(`<style>body{font:17px/1.5 system-ui,sans-serif;max-width:560px;margin:8vh auto;padding:0 20px;color:#16181d}h1{font-size:26px}button,a{display:inline-block;font:700 17px system-ui;background:#6741d9;color:#fff;border:0;border-radius:12px;padding:14px 22px;text-decoration:none}input{font:18px monospace;padding:12px;width:100%;box-sizing:border-box}</style>${body}`)
    .setTitle('Stimulus Kit sign-in').addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

/** Called by the sign-in page. The kit trades this short code for its device token. */
function makeCode() {
  const me = staff_();
  if (!me) throw new Error('Sign in with your work account first');
  const code = secret_().slice(0, 24);
  CacheService.getScriptCache().put('code:' + hash_(code), me, CODE_MINUTES * 60);
  return code;
}

/* ---------- the kit's requests ---------- */
function doPost(e) {
  let out;
  try { out = handle_(JSON.parse(e.postData.contents)); }
  catch (err) { console.error(err); out = { ok: false, error: err.kit || 'server' }; }
  return ContentService.createTextOutput(JSON.stringify(out)).setMimeType(ContentService.MimeType.JSON);
}
const fail_ = k => { const e = new Error(k); e.kit = k; return e; };

function handle_(q) {
  if (q.op === 'connect') return connect_(String(q.code || ''));
  const dev = device_(String(q.token || ''));
  if (q.op === 'signout') { dev.sheet.deleteRow(dev.row); return { ok: true }; }
  if (q.op === 'sync') return sync_(q, dev.email);
  throw fail_('request');
}

function connect_(code) {
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const c = CacheService.getScriptCache(), k = 'code:' + hash_(code), email = code && c.get(k);
    if (!email) throw fail_('code');
    c.remove(k);
    const token = secret_(), now = new Date(), exp = new Date(now.getTime() + TOKEN_DAYS * 864e5);
    const s = tab_('Devices', DEV_HEAD), n = s.getLastRow() - 1;
    if (n > 0) { const v = s.getRange(2, 4, n, 1).getValues(); for (let i = n - 1; i >= 0; i--) if (new Date(v[i][0]) < now) s.deleteRow(i + 2); }
    s.appendRow([hash_(token), email, now, exp, now, '']);
    log_(email, 'Connected a device');
    return { ok: true, token, email, expires: exp.getTime() };
  } finally { lock.releaseLock(); }
}

function device_(token) {
  const s = tab_('Devices', DEV_HEAD), n = s.getLastRow() - 1;
  if (token.length >= 32 && n > 0) {
    const h = hash_(token), v = s.getRange(2, 1, n, DEV_HEAD.length).getValues(), i = v.findIndex(r => r[0] === h);
    if (i >= 0 && new Date(v[i][3]) > new Date() && !String(v[i][5]).trim()) {
      if (Date.now() - new Date(v[i][4]).getTime() > 36e5) s.getRange(i + 2, 5).setValue(new Date());
      return { sheet: s, row: i + 2, email: v[i][1] };
    }
  }
  throw fail_('auth');
}

/**
 * q.learner: initials. q.since: the newest rev this device has. q.asm / q.ev / q.del: what changed on the device.
 * Merges it in, and returns everything newer than q.since.
 */
function sync_(q, email) {
  const key = String(q.learner || '').trim().toUpperCase();
  if (!key || key.length > 40 || /^[=+\-@']/.test(key) || key === '__PROTO__') throw fail_('learner');
  const since = +q.since || 0, asm = q.asm || [], ev = q.ev || [], del = q.del || [];
  if (asm.length + ev.length + del.length > 400) throw fail_('size');
  const lock = LockService.getScriptLock(); lock.waitLock(25000);
  try {
    const s = tab_('Data', DATA_HEAD), n = s.getLastRow() - 1;
    const all = n > 0 ? s.getRange(2, 1, n, META).getValues() : [];
    const rows = new Map(); let top = 0;
    all.forEach((r, i) => { top = Math.max(top, +r[9] || 0); if (r[0] === key) rows.set(r[1] + '|' + r[2], { row: i + 2, meta: r }); });
    const rev = Math.max(Date.now(), top + 1);
    const read = r => JSON.parse(s.getRange(r.row, META + 1, 1, CHUNKS).getValues()[0].join(''));
    const write = (type, id, meta, data) => {
      const j = data ? JSON.stringify(data) : '';
      if (j.length > CHUNK * CHUNKS) throw fail_('size');
      const parts = Array.from({ length: CHUNKS }, (_, i) => j.slice(i * CHUNK, (i + 1) * CHUNK)), k = type + '|' + id, was = rows.get(k);
      const m = [key, type, id, ...meta, rev, email];
      const at = was ? was.row : s.getLastRow() + 1;
      if (at > s.getMaxRows()) s.insertRowsAfter(s.getMaxRows(), 200);
      s.getRange(at, 1, 1, DATA_HEAD.length).setNumberFormat('@').setValues([[...m, ...parts].map(String)]);
      rows.set(k, { row: at, meta: m });
    };
    const okId = x => /^[\w-]{1,40}$/.test(x);
    del.filter(okId).forEach(id => { const r = rows.get('asm|' + id); if (r && r.meta[7] === 'Deleted') return; write('asm', id, ['', '', '', '', 'Deleted', ''], null); log_(email, 'Deleted an assessment', key); });
    asm.forEach(a => {
      if (!a || !okId(a.id) || !/^[a-z]{3,8}$/.test(a.sk) || typeof a.s !== 'object') throw fail_('request');
      const r = rows.get('asm|' + a.id);
      if (r && r.meta[7] === 'Deleted') return;
      let x = a;
      if (r) { const had = read(r), was = JSON.stringify(had); x = mergeAsm(had, a); if (JSON.stringify(x) === was) return; }
      write('asm', a.id, [x.sk, plain_(x.date), plain_(x.label), plain_(x.by), x.done ? 'Complete' : 'In progress', Object.values(x.s).reduce((t, v) => t + (typeof v === 'number' ? v : 0), 0)], x);
    });
    /* each set of trials belongs to one device, so the newest copy is right */
    ev.forEach(x => { if (!x || !okId(x.id)) throw fail_('request'); const r = rows.get('ev|' + x.id); if (r && JSON.stringify(read(r)) === JSON.stringify(x)) return; write('ev', x.id, [plain_(x.inst), plain_(x.d), '', '', '', ''], x); });
    const out = { ok: true, learner: key, rev: since, asm: [], ev: [], del: [] };
    rows.forEach((r, k) => {
      const v = +r.meta[9] || 0; if (v <= since) return;
      out.rev = Math.max(out.rev, v);
      if (r.meta[7] === 'Deleted') out.del.push(r.meta[2]); else out[r.meta[1]].push(read(r));
    });
    if (!since && rows.size) log_(email, 'Opened', key);
    return out;
  } finally { lock.releaseLock(); }
}

/**
 * Merge assessment b into a, item by item: the newer change to an item wins (m holds when each item last changed),
 * so two people can score different items of the same assessment. The kit has the same function.
 */
function mergeAsm(a, b) {
  const P = ['s', 't', 'n', 'o']; P.concat('m').forEach(p => { a[p] = a[p] || {}; b[p] = b[p] || {}; });
  const newer = (+b.upd || 0) > (+a.upd || 0), codes = new Set(P.concat('m').flatMap(p => Object.keys(b[p])));
  codes.forEach(c => {
    const x = a.m[c] || 0, y = b.m[c] || 0;
    if (y > x) { P.forEach(p => { if (b[p][c] === undefined) delete a[p][c]; else a[p][c] = b[p][c]; }); a.m[c] = y; }
    else if (!x && !y) P.forEach(p => { if (b[p][c] !== undefined && (newer || a[p][c] === undefined)) a[p][c] = b[p][c]; });
  });
  if ((b.mu || 0) > (a.mu || 0)) { ['date', 'by', 'label', 'done', 'col', 'mu'].forEach(k => { a[k] = b[k]; }); }
  a.upd = Math.max(+a.upd || 0, +b.upd || 0);
  return a;
}
