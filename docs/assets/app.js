/* EMC app.js — หน้าคลัง: การ์ดอ่านต่อ วงแหวนความคืบหน้า ค้นหา คำแนะนำการติดตั้ง */
(function (w) {
  'use strict';
  var C = w.EMC_COMMON, d = document, store = C.store, el = C.el;
  var dataEl = d.getElementById('emc-data');
  if (!C || !dataEl) return;
  var DATA;
  try { DATA = JSON.parse(dataEl.textContent); } catch (e) { return; }
  var byslug = {};
  DATA.pages.forEach(function (p) { byslug[p.slug] = p; });

  /* ---------- ความคืบหน้า ---------- */
  function progressOf(slug) {
    var rec = store.get('emc:pos:' + slug, null);
    var read = !!store.get('emc:read:' + slug, 0);
    var p = rec && typeof rec.p === 'number' ? rec.p : 0;
    return { rec: rec, p: p, read: read || p >= 0.97 };
  }
  function renderRows() {
    Array.prototype.forEach.call(d.querySelectorAll('.row'), function (row) {
      var pr = progressOf(row.getAttribute('data-slug'));
      row.classList.toggle('is-read', pr.read);
      row.classList.toggle('is-progress', !pr.read && pr.p > 0.015);
      var fg = row.querySelector('.fg');
      if (fg) fg.style.strokeDasharray = (pr.read ? 100 : Math.round(pr.p * 100)) + ' 100';
    });
  }
  function renderContinue() {
    var box = d.getElementById('continue');
    var last = store.get('emc:last', null), best = null;
    function pick(slug) {
      var pr = progressOf(slug);
      if (byslug[slug] && !pr.read && pr.p > 0.015 && pr.rec) return { slug: slug, pr: pr };
      return null;
    }
    best = last ? pick(last) : null;
    if (!best) {
      DATA.pages.forEach(function (p) {
        var c = pick(p.slug);
        if (c && (!best || (c.pr.rec.t || 0) > (best.pr.rec.t || 0))) best = c;
      });
    }
    var pg, k, c1, c2, pct = 0;
    if (best) {
      pg = byslug[best.slug]; pct = Math.round(best.pr.p * 100);
      k = 'อ่านต่อ';
      c1 = best.pr.rec.ch ? ('บทที่ ' + best.pr.rec.n + ' จาก ' + best.pr.rec.m + ' · ' + best.pr.rec.ch) : '';
      c2 = 'อ่านแล้ว ' + pct + '% · เหลือราว ' + Math.max(1, Math.round(pg.mins * (1 - best.pr.p))) + ' นาที';
    } else {
      // ยังไม่มีอะไรค้างอยู่ ชวนเริ่มหน้าแรกที่ยังไม่อ่าน
      var first = null;
      DATA.pages.forEach(function (p) { if (!first && !progressOf(p.slug).read) first = p; });
      if (!first) { box.hidden = true; return; }
      pg = first; k = 'เริ่มที่นี่'; c1 = pg.desc; c2 = 'ใช้เวลาราว ' + pg.mins + ' นาที';
    }
    box.href = pg.href;
    box.querySelector('.cont-k').textContent = k;
    box.querySelector('.cont-t').textContent = pg.title;
    var ce = box.querySelector('.cont-c'); ce.textContent = c1; ce.style.display = c1 ? '' : 'none';
    box.querySelector('.cont-bar i').style.width = pct + '%';
    box.querySelector('.cont-bar').style.display = best ? '' : 'none';
    box.querySelector('.cont-m').textContent = c2;
    box.hidden = false;
  }
  function render() { renderRows(); renderContinue(); }

  /* ---------- ค้นหา ---------- */
  // ค้นสองชั้น: ชั้นแรกกรองรายการหน้าตามชื่อและคำสำคัญ ชั้นที่สองค้นในเนื้อหาทุกหน้าจาก assets/search.json
  function norm(s) { return String(s).toLowerCase().replace(/_/g, '').replace(/\s+/g, ' '); }
  function escRe(c) { return c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  function tokenRe(toks, flags) {
    // ยอมให้มี _ คั่นระหว่างตัวอักษร เพราะหน้าบางหน้าเขียน C_Q แต่บางหน้าเขียน C<sub>Q</sub>
    return new RegExp('(' + toks.map(function (t) { return t.split('').map(escRe).join('_?'); }).join('|') + ')', flags);
  }
  var idx = null, idxLoading = false, idxWaiting = null;
  function loadIndex(done) {
    if (idx) { done(); return; }
    if (idxLoading) { idxWaiting = done; return; }
    idxLoading = true;
    fetch('assets/search.json').then(function (r) { return r.json(); }).then(function (j) {
      idx = j.p.map(function (p) {
        return { s: p.s, h: p.h, x: p.x.map(function (e) { return { hi: e[0], t: e[1], n: norm(e[1]) }; }) };
      });
      idxLoading = false;
      var f = idxWaiting || done; idxWaiting = null; f();
    }, function () { idxLoading = false; });
  }
  function searchText(toks) {
    var res = [];
    idx.forEach(function (pg) {
      var hits = pg.x.filter(function (e) {
        for (var i = 0; i < toks.length; i++) { if (e.n.indexOf(toks[i]) === -1) return false; }
        return true;
      });
      if (hits.length) res.push({ pg: pg, hits: hits });
    });
    res.sort(function (a, b) { return b.hits.length - a.hits.length; });
    return res;
  }
  function snippet(e, toks) {
    var t = e.t, re = tokenRe(toks, 'gi'), m = re.exec(t), at = m ? m.index : 0, len = m ? m[0].length : 0;
    var s = Math.max(0, at - 36), f = Math.min(t.length, at + len + 96);
    var cut = t.slice(s, f);
    var ctx = t.slice(Math.max(0, at - 14), at + len + 14).split(' | ');
    for (var i = 0; i < ctx.length; i++) { if (tokenRe(toks, 'i').test(ctx[i])) { ctx = ctx[i]; break; } }
    if (typeof ctx !== 'string') ctx = ctx[0];
    var span = el('span', 'hit-s');
    if (s > 0) span.appendChild(d.createTextNode('… '));
    var last = 0, r2 = tokenRe(toks, 'gi'), mm;
    while ((mm = r2.exec(cut))) {
      if (mm[0].length === 0) { r2.lastIndex++; continue; }
      if (mm.index > last) span.appendChild(d.createTextNode(cut.slice(last, mm.index)));
      var mk = el('mark'); mk.textContent = mm[0]; span.appendChild(mk);
      last = mm.index + mm[0].length;
    }
    if (last < cut.length) span.appendChild(d.createTextNode(cut.slice(last)));
    if (f < t.length) span.appendChild(d.createTextNode(' …'));
    return { node: span, ctx: ctx };
  }
  function renderHits(box, res, q, toks) {
    box.textContent = '';
    var MAXP = 12, PER = 3;
    var head = el('p', 'hits-h');
    var total = res.reduce(function (a, r) { return a + r.hits.length; }, 0);
    head.textContent = 'พบในเนื้อหา ' + total + ' ตำแหน่งใน ' + res.length + ' หน้า';
    box.appendChild(head);
    res.slice(0, MAXP).forEach(function (r) {
      var p = byslug[r.pg.s]; if (!p) return;
      var grp = el('div', 'hit-grp');
      var t = el('div', 'hit-t'); t.textContent = p.title;
      var n = el('span'); n.textContent = r.hits.length + ' ตำแหน่ง'; t.appendChild(n);
      grp.appendChild(t);
      r.hits.slice(0, PER).forEach(function (e) {
        var sn = snippet(e, toks);
        var a = el('a', 'hit', { href: p.href + '?q=' + encodeURIComponent(q) + '&c=' + encodeURIComponent(sn.ctx) });
        var h = el('span', 'hit-h'); h.textContent = (r.pg.h[e.hi] || ''); if (h.textContent) a.appendChild(h);
        a.appendChild(sn.node);
        grp.appendChild(a);
      });
      if (r.hits.length > PER) {
        var more = el('a', 'hit hit-more', { href: p.href + '?q=' + encodeURIComponent(q) });
        more.textContent = 'เปิดหน้านี้แล้วไล่ดูทั้ง ' + r.hits.length + ' ตำแหน่ง';
        grp.appendChild(more);
      }
      box.appendChild(grp);
    });
    if (res.length > MAXP) {
      var rest = el('p', 'hits-h'); rest.textContent = 'ยังมีอีก ' + (res.length - MAXP) + ' หน้า ลองใช้คำที่เฉพาะเจาะจงขึ้น'; box.appendChild(rest);
    }
  }
  function bindSearch() {
    var q = d.getElementById('q'), box = d.getElementById('hits');
    var rows = Array.prototype.slice.call(d.querySelectorAll('.row'));
    var cats = Array.prototype.slice.call(d.querySelectorAll('.cat'));
    var empty = d.getElementById('empty');
    var timer = 0, seq = 0;
    function run() {
      var raw = q.value.trim(), t = raw.toLowerCase(), shown = 0, my = ++seq;
      rows.forEach(function (r) {
        var hit = !t || r.getAttribute('data-search').indexOf(t) !== -1;
        r.hidden = !hit; if (hit) shown++;
      });
      cats.forEach(function (c) { c.hidden = !c.querySelector('.row:not([hidden])'); });
      var toks = norm(raw).trim().split(' ').filter(Boolean);
      if (raw.length < 2 || !toks.length) { box.hidden = true; box.textContent = ''; empty.classList.toggle('show', shown === 0); return; }
      loadIndex(function () {
        if (my !== seq) return;
        var res = searchText(toks);
        if (res.length) { renderHits(box, res, raw, toks); box.hidden = false; } else { box.hidden = true; box.textContent = ''; }
        empty.classList.toggle('show', shown === 0 && !res.length);
      });
    }
    q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(run, 140); });
    q.addEventListener('focus', function () { loadIndex(function () {}); });
    q.addEventListener('keydown', function (e) { if (e.key === 'Enter') q.blur(); });
  }

  /* ---------- คำแนะนำการติดตั้ง ---------- */
  function bindHint() {
    var hint = d.getElementById('install-hint');
    if (!hint) return;
    var ua = w.navigator.userAgent || '';
    var ios = /iPhone|iPad|iPod/.test(ua) || (w.navigator.platform === 'MacIntel' && w.navigator.maxTouchPoints > 1);
    if (!ios || C.isStandalone() || store.get('emc:hint', 0)) return;
    hint.hidden = false;
    hint.querySelector('button').addEventListener('click', function () { store.set('emc:hint', 1); hint.hidden = true; });
  }

  function init() {
    var gear = d.getElementById('btn-settings');
    if (gear) gear.addEventListener('click', C.openSettings);
    bindSearch(); bindHint(); render();
    d.addEventListener('emc:reset', render);
    w.addEventListener('pageshow', render);
    d.addEventListener('visibilitychange', function () { if (!d.hidden) render(); });
    C.registerSW();
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', init); else init();
})(window);
