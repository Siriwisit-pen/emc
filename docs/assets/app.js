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
  function bindSearch() {
    var q = d.getElementById('q');
    var rows = Array.prototype.slice.call(d.querySelectorAll('.row'));
    var cats = Array.prototype.slice.call(d.querySelectorAll('.cat'));
    var empty = d.getElementById('empty');
    q.addEventListener('input', function () {
      var t = q.value.trim().toLowerCase(), shown = 0;
      rows.forEach(function (r) {
        var hit = !t || r.getAttribute('data-search').indexOf(t) !== -1;
        r.hidden = !hit; if (hit) shown++;
      });
      cats.forEach(function (c) { c.hidden = !c.querySelector('.row:not([hidden])'); });
      empty.classList.toggle('show', shown === 0);
    });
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
