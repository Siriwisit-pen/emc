/* EMC reader.js — ชั้นการอ่านบนหน้าเดิม
   แถบบน ความคืบหน้า สารบัญ จำตำแหน่งที่อ่านค้าง ตารางและแผนภาพที่ขยายเต็มจอได้ */
(function (w) {
  'use strict';
  var C = w.EMC_COMMON, d = document, root = d.documentElement;
  var metaEl = d.getElementById('emc-meta');
  if (!C || !metaEl) return;
  var META;
  try { META = JSON.parse(metaEl.textContent); } catch (e) { return; }
  var store = C.store, el = C.el;
  var reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);

  var bar = d.querySelector('.emc-bar'), progress = d.querySelector('.emc-progress'), chip = d.querySelector('.emc-chip');
  var titleEl = d.querySelector('.emc-title'), tocBtn = d.querySelector('.emc-toc-btn'), aaBtn = d.querySelector('.emc-aa-btn');
  var back = d.querySelector('.emc-back'), spacer = d.querySelector('.emc-spacer'), endEl = d.querySelector('.emc-end');
  if (!bar || !progress) return;

  try { if ('scrollRestoration' in w.history) w.history.scrollRestoration = 'manual'; } catch (e) {}

  /* ---------- หัวข้อ ---------- */
  var headings = [];
  function collectHeadings() {
    var list = [];
    Array.prototype.forEach.call(d.querySelectorAll('h2'), function (h) {
      if (h.closest('.emc-sheet, .emc-full, .emc-end, .emc-bar')) return;
      if (!h.getClientRects().length) return;
      var t = (h.textContent || '').replace(/\s+/g, ' ').trim();
      if (!t || t.indexOf('${') >= 0) return;
      if (!h.id) h.id = 'emc-h-' + (list.length + 1);
      list.push({ el: h, text: t });
    });
    headings = list;
    if (tocBtn) tocBtn.hidden = headings.length < 2;
  }

  /* ---------- ตำแหน่งที่เลื่อน ความคืบหน้า และการบันทึก ---------- */
  var lastY = w.pageYOffset || 0, curIdx = -1, ticking = false, saveTimer = 0, chipTimer = 0;
  var armed = false, restoring = true;

  function barBottom() { return spacer ? spacer.offsetHeight : 44; }
  function snapshot() {
    var y = Math.max(0, w.pageYOffset || 0), max = Math.max(1, root.scrollHeight - w.innerHeight);
    var lim = barBottom() + 30, idx = -1;
    for (var i = 0; i < headings.length; i++) {
      if (headings[i].el.getBoundingClientRect().top <= lim) idx = i; else break;
    }
    return { y: y, p: Math.min(1, y / max), idx: idx };
  }
  function showChip(idx) {
    chip.textContent = 'บทที่ ' + (idx + 1) + ' จาก ' + headings.length + ' · ' + headings[idx].text;
    chip.classList.add('on');
    clearTimeout(chipTimer);
    chipTimer = setTimeout(function () { chip.classList.remove('on'); }, 1900);
  }
  function update() {
    ticking = false;
    var s = snapshot();
    progress.style.setProperty('--p', s.p.toFixed(4));
    var dy = s.y - lastY;
    if (Math.abs(dy) > 6) {
      if (dy > 0 && s.y > 90) bar.classList.add('is-hidden'); else if (dy < 0) bar.classList.remove('is-hidden');
      lastY = s.y;
    }
    if (s.y < 48) bar.classList.remove('is-hidden');
    titleEl.classList.toggle('on', s.y > 160);
    if (s.idx !== curIdx) {
      curIdx = s.idx;
      if (armed && s.idx >= 0 && headings.length >= 3) showChip(s.idx);
    }
    if (!saveTimer) saveTimer = setTimeout(flush, 700);
  }
  function onScroll() { if (!ticking) { ticking = true; w.requestAnimationFrame(update); } }

  function flush() {
    saveTimer = 0;
    if (restoring) return;
    var s = snapshot(), h = s.idx >= 0 ? headings[s.idx] : null;
    store.set('emc:pos:' + META.slug, {
      p: Math.round(s.p * 1000) / 1000,
      hi: s.idx,
      off: h ? Math.round(s.y - (h.el.getBoundingClientRect().top + s.y)) : 0,
      ch: h ? h.text : '',
      n: s.idx + 1,
      m: headings.length,
      t: Date.now()
    });
    store.set('emc:last', META.slug);
    if (s.p >= 0.97) store.set('emc:read:' + META.slug, 1);
  }
  function markRead() {
    store.set('emc:read:' + META.slug, 1);
    var rec = store.get('emc:pos:' + META.slug, null) || { hi: -1, off: 0, ch: '', n: 0, m: headings.length, t: Date.now() };
    rec.p = 1; rec.t = Date.now();
    store.set('emc:pos:' + META.slug, rec);
  }

  function whenReady(fn) {
    var called = false;
    function go() { if (called) return; called = true; fn(); }
    function afterLoad() {
      if (d.fonts && d.fonts.ready) { d.fonts.ready.then(go, go); setTimeout(go, 1800); } else go();
    }
    if (d.readyState === 'complete') afterLoad(); else w.addEventListener('load', afterLoad);
  }

  /* ---------- กระโดดไปตำแหน่งที่ค้นเจอจากหน้าคลัง (?q=คำค้น&c=ข้อความรอบคำ) ---------- */
  var hitList = [], hitCur = -1, hitToks = [], hitQ = '';
  function normQ(s) { return String(s).toLowerCase().replace(/_/g, '').replace(/\s+/g, ' ').trim(); }
  function urlParam(name) {
    var m = new RegExp('[?&]' + name + '=([^&]*)').exec(w.location.search);
    if (!m) return '';
    try { return decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) { return ''; }
  }
  function escRe(c) { return c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  function collectHits() {
    var cands = d.body.querySelectorAll('p,li,dt,dd,h1,h2,h3,h4,h5,h6,figcaption,pre,tr,blockquote,summary,td,th,div,span');
    var hits = [];
    for (var i = 0; i < cands.length; i++) {
      var e = cands[i], ok = true;
      if (e.closest('.emc-bar, .emc-sheet, .emc-end, .emc-note, .emc-toast, .emc-full')) continue;
      var n = normQ(e.textContent);
      for (var k = 0; k < hitToks.length; k++) { if (n.indexOf(hitToks[k]) === -1) { ok = false; break; } }
      if (!ok || !e.getClientRects().length) continue;
      while (hits.length && hits[hits.length - 1].el.contains(e)) hits.pop();
      hits.push({ el: e, n: n });
    }
    return hits;
  }
  function clearHit() {
    Array.prototype.forEach.call(d.querySelectorAll('.emc-hit'), function (e) { e.classList.remove('emc-hit'); });
    Array.prototype.forEach.call(d.querySelectorAll('mark.emc-mark'), function (m) {
      var p = m.parentNode; if (!p) return;
      p.replaceChild(d.createTextNode(m.textContent), m); p.normalize();
    });
  }
  function markIn(node) {
    var re = new RegExp('(' + hitToks.map(function (t) { return t.split('').map(escRe).join('_?'); }).join('|') + ')', 'gi');
    var walker = d.createTreeWalker(node, 4, null, false), nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (tn) {
      var s = tn.nodeValue; re.lastIndex = 0;
      if (!re.test(s)) return;
      re.lastIndex = 0;
      var frag = d.createDocumentFragment(), last = 0, m;
      while ((m = re.exec(s))) {
        if (m[0].length === 0) { re.lastIndex++; continue; }
        if (m.index > last) frag.appendChild(d.createTextNode(s.slice(last, m.index)));
        var mk = el('mark', 'emc-mark'); mk.textContent = m[0]; frag.appendChild(mk);
        last = m.index + m[0].length;
      }
      if (last < s.length) frag.appendChild(d.createTextNode(s.slice(last)));
      tn.parentNode.replaceChild(frag, tn);
    });
  }
  function showHit(i) {
    if (!hitList.length) return;
    clearHit();
    hitCur = (i + hitList.length) % hitList.length;
    var node = hitList[hitCur].el;
    node.classList.add('emc-hit');
    markIn(node);
    var y = node.getBoundingClientRect().top + (w.pageYOffset || 0) - (barBottom() + 28);
    w.scrollTo(0, Math.max(0, Math.round(y)));
    C.toast('พบ “' + hitQ + '” ตำแหน่งที่ ' + (hitCur + 1) + ' จาก ' + hitList.length,
      hitList.length > 1 ? 'ถัดไป' : null, function () { showHit(hitCur + 1); }, 7000);
  }
  function jumpToHit() {
    hitQ = urlParam('q');
    hitToks = normQ(hitQ).split(' ').filter(Boolean);
    if (!hitToks.length) return false;
    hitList = collectHits();
    if (!hitList.length) { C.toast('ไม่พบคำว่า “' + hitQ + '” ในหน้านี้'); return true; }
    var ctx = normQ(urlParam('c')), start = 0;
    if (ctx) { for (var i = 0; i < hitList.length; i++) { if (hitList[i].n.indexOf(ctx) !== -1) { start = i; break; } } }
    showHit(start);
    return true;
  }

  function restore() {
    var rec = store.get('emc:pos:' + META.slug, null);
    store.set('emc:last', META.slug);
    function done() { setTimeout(function () { restoring = false; armed = true; update(); }, 500); }
    if (/[?&]q=/.test(w.location.search) && jumpToHit()) { done(); return; }
    if (w.location.hash || !rec || rec.p < 0.015 || rec.p >= 0.97) { done(); return; }
    var hd = (rec.hi >= 0 && headings[rec.hi] && headings[rec.hi].text === rec.ch) ? headings[rec.hi] : null;
    var target = hd
      ? hd.el.getBoundingClientRect().top + (w.pageYOffset || 0) + (rec.off || 0)
      : rec.p * Math.max(0, root.scrollHeight - w.innerHeight);
    w.scrollTo(0, Math.max(0, Math.round(target)));
    C.toast('กลับมาที่ตำแหน่งเดิมแล้ว', 'เริ่มใหม่', function () { w.scrollTo(0, 0); }, 5000);
    done();
  }

  /* ---------- สารบัญ ---------- */
  function gotoHeading(i) {
    var h = headings[i]; if (!h) return;
    h.el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
  }
  function openToc() {
    collectHeadings();
    if (!headings.length) return;
    var cur = snapshot().idx;
    C.sheet({
      title: 'สารบัญ',
      className: 'emc-toc',
      build: function (body, api) {
        var ul = el('ul', 'emc-toclist');
        headings.forEach(function (h, i) {
          var li = el('li');
          var b = el('button', 'emc-tocitem' + (i === cur ? ' cur' : ''), { type: 'button' });
          var n = el('span', 'n'); n.textContent = String(i + 1);
          var t = el('span', 't'); t.textContent = h.text;
          b.appendChild(n); b.appendChild(t);
          b.addEventListener('click', function () { api.close(); setTimeout(function () { gotoHeading(i); }, 80); });
          li.appendChild(b); ul.appendChild(li);
        });
        body.appendChild(ul);
        setTimeout(function () { var c = ul.querySelector('.cur'); if (c && c.scrollIntoView) c.scrollIntoView({ block: 'center' }); }, 360);
      }
    });
  }

  /* ---------- ตารางและแผนภาพ ---------- */
  var tables = [];

  function parseColor(c) {
    var m = /^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+%?))?\s*\)$/.exec(c || '');
    if (!m) return null;
    var a = m[4] == null ? 1 : (/%$/.test(m[4]) ? parseFloat(m[4]) / 100 : parseFloat(m[4]));
    return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), a];
  }
  // สีพื้นหลังจริงของเซลล์ (ซ้อนสีโปร่งแสงของบรรพบุรุษจนทึบ) เพื่อให้คอลัมน์แรกที่ตรึงไว้ไม่โปร่ง
  function compositeBg(node) {
    var chain = [], e = node;
    while (e && e.nodeType === 1) { chain.push(parseColor(w.getComputedStyle(e).backgroundColor)); e = e.parentElement; }
    var base = [255, 255, 255];
    for (var i = chain.length - 1; i >= 0; i--) {
      var c = chain[i]; if (!c || c[3] <= 0) continue;
      base = [base[0] * (1 - c[3]) + c[0] * c[3], base[1] * (1 - c[3]) + c[1] * c[3], base[2] * (1 - c[3]) + c[2] * c[3]];
    }
    return 'rgb(' + Math.round(base[0]) + ',' + Math.round(base[1]) + ',' + Math.round(base[2]) + ')';
  }

  // แถบเล็กเหนือตาราง/แผนภาพ มีปุ่มขยายเต็มจอ (วางเหนือเนื้อหา ไม่ทับข้อความ)
  function makeExpand(outer, label, kind) {
    var tools = el('div', 'emc-tools');
    var b = el('button', 'emc-expand', { type: 'button', 'aria-label': 'ขยาย' + label + 'เต็มจอ' });
    b.innerHTML = C.ICONS.expand;
    var t = el('span'); t.textContent = 'ขยาย' + label; b.appendChild(t);
    b.addEventListener('click', function () { openFull(outer, label, kind); });
    tools.appendChild(b);
    outer.insertBefore(tools, outer.firstChild);
    return tools;
  }
  function openFull(outer, label, kind) {
    var svg = kind === 'svg' ? outer.querySelector('svg') : null;  // ต้องหาก่อนใส่หัวกรอบ (หัวกรอบมี svg ไอคอนปิดอยู่ด้วย)
    var head = el('div', 'emc-fullhead');
    var s = el('span'); s.textContent = label;
    var x = el('button', 'emc-x', { type: 'button', 'aria-label': 'ปิด' }); x.innerHTML = C.ICONS.close;
    head.appendChild(s); head.appendChild(x);
    outer.insertBefore(head, outer.firstChild);
    outer.classList.add('emc-full'); root.classList.add('emc-lock');
    var prev = null;
    if (svg) {
      prev = svg.getAttribute('style');
      var vb = svg.viewBox && svg.viewBox.baseVal;
      svg.style.width = Math.max(760, vb && vb.width ? vb.width : 760) + 'px';
      svg.style.height = 'auto';
    }
    outer.scrollTop = 0; outer.scrollLeft = 0;
    function close() {
      outer.classList.remove('emc-full'); root.classList.remove('emc-lock');
      if (head.parentNode) head.parentNode.removeChild(head);
      if (svg) { if (prev == null) svg.removeAttribute('style'); else svg.setAttribute('style', prev); }
      d.removeEventListener('keydown', onKey);
      setTimeout(refreshTables, 30);
    }
    function onKey(e) { if (e.key === 'Escape') close(); }
    x.addEventListener('click', close);
    d.addEventListener('keydown', onKey);
    setTimeout(refreshTables, 30);
  }

  function enhanceTables() {
    Array.prototype.forEach.call(d.querySelectorAll('table'), function (t) {
      if (t.closest('.emc-tw, .emc-full, .emc-sheet, .emc-end')) return;
      var sc = null, p = t.parentElement, depth = 0;
      while (p && p !== d.body && depth < 3) {
        if (/(auto|scroll)/.test(w.getComputedStyle(p).overflowX)) { sc = p; break; }
        if (p.children.length > 1) break;
        p = p.parentElement; depth++;
      }
      var inner = sc;
      if (!inner) { inner = el('div', 'emc-tw'); t.parentNode.insertBefore(inner, t); inner.appendChild(t); }
      inner.classList.add('emc-tw');
      var outer = el('div', 'emc-twrap');
      inner.parentNode.insertBefore(outer, inner); outer.appendChild(inner);
      var rec = { outer: outer, inner: inner, table: t, btn: null };
      inner.addEventListener('scroll', function () { updateEdge(rec); }, { passive: true });
      tables.push(rec);
    });
    refreshTables();
  }
  function updateEdge(o) {
    var i = o.inner;
    o.outer.classList.toggle('can-r', i.scrollLeft + i.clientWidth < i.scrollWidth - 2);
  }
  function refreshTables() {
    tables.forEach(function (o) {
      if (o.outer.classList.contains('emc-full')) { o.inner.classList.add('stick'); paintSticky(o); return; }
      var over = o.inner.scrollWidth > o.inner.clientWidth + 2;
      if (over && !o.btn) o.btn = makeExpand(o.outer, 'ตาราง', 'table');
      if (o.btn) o.btn.hidden = !over;
      o.outer.style.setProperty('--emc-tools-h', over ? '42px' : '0px');
      o.inner.classList.toggle('stick', over);
      if (over) paintSticky(o);
      updateEdge(o);
    });
  }
  function paintSticky(o) {
    var rows = o.table.rows;
    for (var i = 0; i < rows.length; i++) {
      var c = rows[i].cells[0]; if (!c) continue;
      c.style.setProperty('--emc-cell', compositeBg(c));
    }
  }

  function enhanceSvgs() {
    Array.prototype.forEach.call(d.querySelectorAll('svg'), function (s) {
      if (s.closest('.emc-swrap, .emc-full, .emc-bar, .emc-sheet, .emc-end, button')) return;
      var vb = s.viewBox && s.viewBox.baseVal;
      if (!vb || !vb.width) return;
      var r = s.getBoundingClientRect();
      if (r.width < 220 || r.width / vb.width >= 0.86) return;
      if (!s.querySelector('text')) return;
      var outer = el('div', 'emc-swrap');
      s.parentNode.insertBefore(outer, s); outer.appendChild(s);
      makeExpand(outer, 'แผนภาพ', 'svg');
    });
  }

  /* ---------- ข้อความที่ห้ามตัดบรรทัดแต่ยาวเกินจอ ---------- */
  var SKIP = '.emc-tw, pre, .emc-bar, .emc-status, .emc-progress, .emc-chip, .emc-sheet, .emc-scrim, .emc-toast, .emc-full, svg';
  // หน้าเดิมบางจุดตั้ง white-space: nowrap ไว้ ถ้ายาวกว่าจอจะดันทั้งหน้าให้กว้างจนต้องเลื่อนข้าง
  // จึงปล่อยให้ตัดบรรทัดได้เฉพาะจุดที่ล้นจริง
  function fixOverflow() {
    var vw = root.clientWidth;
    for (var pass = 0; pass < 3; pass++) {
      var changed = false, els = d.body.querySelectorAll('*');
      for (var i = 0; i < els.length; i++) {
        var e = els[i];
        if (e.hasAttribute('data-emc-wrap') || e.closest(SKIP)) continue;
        var r = e.getBoundingClientRect();
        if (r.width === 0 || r.right <= vw + 1) continue;
        var ws = w.getComputedStyle(e).whiteSpace;
        if (ws === 'nowrap' || ws === 'pre') { e.style.whiteSpace = 'normal'; e.setAttribute('data-emc-wrap', ''); changed = true; }
      }
      if (!changed) break;
    }
  }

  /* ---------- ลิงก์กลับ ---------- */
  function bindBack() {
    if (!back) return;
    back.addEventListener('click', function (e) {
      try {
        if (w.history.length > 1 && d.referrer) {
          var u = new URL(d.referrer), t = new URL(back.href);
          if (u.origin === t.origin && u.pathname.replace(/index\.html$/, '') === t.pathname.replace(/index\.html$/, '')) { e.preventDefault(); w.history.back(); }
        }
      } catch (err) {}
    });
  }

  /* ---------- เริ่มทำงาน ---------- */
  function init() {
    C.applySettings();  // หน้าเดิมบางหน้ามีสคริปต์สลับธีมของตัวเอง ให้การตั้งค่าของแอปชนะเสมอ
    collectHeadings();
    bindBack();
    if (tocBtn) tocBtn.addEventListener('click', openToc);
    if (aaBtn) aaBtn.addEventListener('click', C.openSettings);
    w.addEventListener('scroll', onScroll, { passive: true });
    w.addEventListener('resize', function () { refreshTables(); onScroll(); });
    w.addEventListener('pagehide', flush);
    d.addEventListener('visibilitychange', function () { if (d.hidden) flush(); });

    // เปลี่ยนขนาดตัวอักษรหรือธีมแล้วให้อยู่ตรงเดิมโดยประมาณ
    var ratio = null;
    d.addEventListener('emc:before-settings', function () {
      var max = root.scrollHeight - w.innerHeight;
      ratio = max > 0 ? (w.pageYOffset || 0) / max : 0;
    });
    d.addEventListener('emc:settings', function () {
      w.requestAnimationFrame(function () { w.requestAnimationFrame(function () {
        var max = root.scrollHeight - w.innerHeight;
        if (ratio != null && max > 0) w.scrollTo(0, Math.round(ratio * max));
        ratio = null; fixOverflow(); refreshTables(); update();
      }); });
    });
    d.addEventListener('emc:reset', function () { /* ประวัติถูกล้างแล้ว หน้านี้เริ่มนับใหม่จากตำแหน่งปัจจุบัน */ });
    if (w.matchMedia) {
      var mq = w.matchMedia('(prefers-color-scheme: dark)');
      var onMq = function () { setTimeout(refreshTables, 60); };
      if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
    }

    C.registerSW();
    update();
    whenReady(function () {
      collectHeadings();
      fixOverflow();
      enhanceTables();
      enhanceSvgs();
      if (endEl && 'IntersectionObserver' in w) {
        new IntersectionObserver(function (es) { if (es[0].isIntersecting && !restoring) markRead(); }, { threshold: 0.4 }).observe(endEl);
      }
      restore();
    });
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', init); else init();
})(window);
