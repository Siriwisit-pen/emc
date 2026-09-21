/* EMC common.js — ที่เก็บข้อมูล การตั้งค่า แผ่นล่าง ป้ายแจ้ง และ service worker
   ใช้ร่วมกันทั้งหน้าคลังและหน้าอ่าน เขียนเป็น ES5 ล้วนเพื่อรองรับ Safari รุ่นเก่า */
(function (w) {
  'use strict';
  var d = document, root = d.documentElement;

  /* ---------- ที่เก็บข้อมูล (localStorage ถ้าใช้ไม่ได้ก็เก็บในหน่วยความจำ) ---------- */
  var mem = {};
  var LS = (function () {
    try { var s = w.localStorage; s.setItem('__emc', '1'); s.removeItem('__emc'); return s; } catch (e) { return null; }
  })();
  var store = {
    get: function (k, def) {
      try { var v = LS ? LS.getItem(k) : mem[k]; return v == null ? def : JSON.parse(v); } catch (e) { return def; }
    },
    set: function (k, v) {
      try { var s = JSON.stringify(v); if (LS) LS.setItem(k, s); else mem[k] = s; } catch (e) {}
    },
    del: function (k) {
      try { if (LS) LS.removeItem(k); else delete mem[k]; } catch (e) {}
    },
    keys: function (prefix) {
      var out = [];
      try {
        if (LS) { for (var i = 0; i < LS.length; i++) { var k = LS.key(i); if (k && k.indexOf(prefix) === 0) out.push(k); } }
        else { for (var m in mem) { if (m.indexOf(prefix) === 0) out.push(m); } }
      } catch (e) {}
      return out;
    }
  };

  function el(tag, cls, attrs) {
    var e = d.createElement(tag);
    if (cls) e.className = cls;
    if (attrs) { for (var k in attrs) { if (Object.prototype.hasOwnProperty.call(attrs, k)) e.setAttribute(k, attrs[k]); } }
    return e;
  }
  function dispatch(name, detail) {
    var ev;
    try { ev = new CustomEvent(name, { detail: detail }); } catch (e) { ev = d.createEvent('CustomEvent'); ev.initCustomEvent(name, false, false, detail); }
    d.dispatchEvent(ev);
  }

  var ICONS = {
    back: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
    list: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10"/></svg>',
    close: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    expand: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M10 20H4v-6M20 4l-7 7M4 20l7-7"/></svg>',
    gear: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
    share: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3M8 7l4-4 4 4M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1"/></svg>'
  };

  /* ---------- การตั้งค่า ---------- */
  var SIZES = [0.9, 1, 1.12, 1.25];
  var SIZE_LABELS = ['เล็ก', 'กลาง', 'ใหญ่', 'ใหญ่มาก'];

  function getSettings() {
    var s = store.get('emc:settings', {}) || {};
    return {
      theme: (s.theme === 'light' || s.theme === 'dark') ? s.theme : 'auto',
      size: (typeof s.size === 'number' && s.size >= 0 && s.size < SIZES.length) ? s.size : 1,
      font: s.font === 'sans' ? 'sans' : 'looped'
    };
  }
  function applySettings(s) {
    s = s || getSettings();
    if (s.theme === 'auto') root.removeAttribute('data-theme'); else root.setAttribute('data-theme', s.theme);
    root.setAttribute('data-emc-font', s.font);
    root.style.setProperty('--emc-user', String(SIZES[s.size]));
  }
  function setSettings(patch) {
    var before = getSettings(), next = {};
    for (var k in before) { next[k] = before[k]; }
    for (var p in patch) { next[p] = patch[p]; }
    dispatch('emc:before-settings', { before: before, next: next });
    store.set('emc:settings', next);
    applySettings(next);
    dispatch('emc:settings', { before: before, next: next });
  }

  /* ---------- แผ่นล่าง ---------- */
  var open = null;
  function closeSheet() {
    if (!open) return;
    var o = open; open = null;
    o.scrim.classList.remove('on'); o.sh.classList.remove('on');
    root.classList.remove('emc-lock');
    setTimeout(function () { if (o.scrim.parentNode) o.scrim.parentNode.removeChild(o.scrim); if (o.sh.parentNode) o.sh.parentNode.removeChild(o.sh); }, 320);
    if (o.opts.onClose) o.opts.onClose();
  }
  function sheet(opts) {
    closeSheet();
    var scrim = el('div', 'emc-scrim');
    var sh = el('div', 'emc-sheet' + (opts.className ? ' ' + opts.className : ''), { role: 'dialog', 'aria-modal': 'true', 'aria-label': opts.title, tabindex: '-1' });
    var head = el('div', 'emc-sheet-head');
    var h = el('h2'); h.textContent = opts.title;
    var x = el('button', 'emc-x', { type: 'button', 'aria-label': 'ปิด' }); x.innerHTML = ICONS.close;
    head.appendChild(h); head.appendChild(x);
    var body = el('div', 'emc-sheet-body');
    sh.appendChild(el('div', 'emc-grab')); sh.appendChild(head); sh.appendChild(body);
    d.body.appendChild(scrim); d.body.appendChild(sh);
    root.classList.add('emc-lock');
    var api = { close: closeSheet, body: body, el: sh };
    opts.build(body, api);
    open = { scrim: scrim, sh: sh, opts: opts };
    w.requestAnimationFrame(function () { w.requestAnimationFrame(function () { scrim.classList.add('on'); sh.classList.add('on'); try { sh.focus({ preventScroll: true }); } catch (e) {} }); });
    scrim.addEventListener('click', closeSheet);
    x.addEventListener('click', closeSheet);
    // ลากหัวแผ่นลงเพื่อปิด
    var y0 = null, dy = 0;
    head.addEventListener('touchstart', function (e) { y0 = e.touches[0].clientY; dy = 0; sh.style.transition = 'none'; }, { passive: true });
    head.addEventListener('touchmove', function (e) { if (y0 == null) return; dy = Math.max(0, e.touches[0].clientY - y0); sh.style.transform = 'translateY(' + dy + 'px)'; }, { passive: true });
    head.addEventListener('touchend', function () {
      if (y0 == null) return; y0 = null; sh.style.transition = '';
      if (dy > 90) closeSheet(); else sh.style.transform = '';
    });
    return api;
  }
  d.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSheet(); });

  /* ---------- ป้ายแจ้ง ---------- */
  var toastEl = null, toastTimer = 0;
  function toast(text, actionLabel, onAction, ms) {
    if (toastEl && toastEl.parentNode) toastEl.parentNode.removeChild(toastEl);
    clearTimeout(toastTimer);
    var t = el('div', 'emc-toast', { role: 'status' });
    var s = el('span'); s.textContent = text; t.appendChild(s);
    if (actionLabel) {
      var b = el('button', '', { type: 'button' }); b.textContent = actionLabel;
      b.addEventListener('click', function () { hide(); if (onAction) onAction(); });
      t.appendChild(b);
    }
    d.body.appendChild(t); toastEl = t;
    w.requestAnimationFrame(function () { t.classList.add('on'); });
    function hide() { t.classList.remove('on'); setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, 260); }
    if (ms !== 0) toastTimer = setTimeout(hide, ms || 4500);
    return { hide: hide };
  }

  /* ---------- ข้อมูลรุ่นและโหมดติดตั้ง ---------- */
  function buildInfo() {
    var m = d.querySelector('meta[name="emc-build"]');
    var v = m ? m.getAttribute('content').split('|') : [];
    return { id: v[0] || '-', date: v[1] || '-' };
  }
  function isStandalone() {
    return !!(w.navigator.standalone || (w.matchMedia && w.matchMedia('(display-mode: standalone)').matches));
  }

  /* ---------- แผ่นตั้งค่า ---------- */
  function seg(labels, current, onPick, extraClass, subs) {
    var wrap = el('div', 'emc-seg');
    labels.forEach(function (lab, i) {
      var b = el('button', extraClass ? extraClass[i] : '', { type: 'button', 'aria-pressed': String(i === current) });
      b.textContent = lab;
      if (subs && subs[i]) { var sm = el('small'); sm.textContent = subs[i]; b.appendChild(sm); }
      b.addEventListener('click', function () {
        onPick(i);
        Array.prototype.forEach.call(wrap.children, function (c, j) { c.setAttribute('aria-pressed', String(j === i)); });
      });
      wrap.appendChild(b);
    });
    return wrap;
  }
  function section(title) {
    var s = el('div', 'emc-sec'); var k = el('p', 'emc-sec-k'); k.textContent = title; s.appendChild(k); return s;
  }
  function openSettings() {
    sheet({
      title: 'ตั้งค่าการอ่าน',
      className: 'emc-settings',
      build: function (body) {
        var s = getSettings();
        var a = section('ขนาดตัวอักษร');
        a.appendChild(seg(SIZE_LABELS, s.size, function (i) { setSettings({ size: i }); }));
        var pv = el('p', 'emc-prev'); pv.textContent = 'ตัวอย่าง: สัญญาณรบกวนโหมดร่วม 150 kHz – 30 MHz'; a.appendChild(pv);
        body.appendChild(a);

        var b = section('ธีม');
        var themes = ['auto', 'light', 'dark'];
        b.appendChild(seg(['อัตโนมัติ', 'สว่าง', 'มืด'], themes.indexOf(s.theme), function (i) { setSettings({ theme: themes[i] }); }));
        body.appendChild(b);

        var c = section('ฟอนต์เนื้อหา');
        var fonts = ['looped', 'sans'];
        c.appendChild(seg(['มีหัว', 'ไม่มีหัว'], fonts.indexOf(s.font), function (i) { setSettings({ font: fonts[i] }); }, ['f-looped', 'f-sans'], ['แนะนำ', '']));
        body.appendChild(c);

        var e = section('ข้อมูลในเครื่อง');
        var reset = el('button', 'emc-act danger', { type: 'button' }); reset.textContent = 'ล้างประวัติการอ่าน';
        var armed = false;
        reset.addEventListener('click', function () {
          if (!armed) { armed = true; reset.textContent = 'แตะอีกครั้งเพื่อยืนยัน'; setTimeout(function () { armed = false; reset.textContent = 'ล้างประวัติการอ่าน'; }, 4000); return; }
          store.keys('emc:pos:').concat(store.keys('emc:read:')).concat(['emc:last']).forEach(function (k) { store.del(k); });
          reset.textContent = 'ล้างแล้ว'; armed = false;
          dispatch('emc:reset', {});
        });
        e.appendChild(reset);
        var upd = el('button', 'emc-act', { type: 'button' }); upd.textContent = 'ตรวจหาเวอร์ชันใหม่';
        upd.addEventListener('click', function () {
          if (!swReg) { toast('ยังไม่พร้อมใช้ออฟไลน์ในเบราว์เซอร์นี้'); return; }
          upd.textContent = 'กำลังตรวจ…';
          swReg.update().then(function () { setTimeout(function () { upd.textContent = 'ตรวจหาเวอร์ชันใหม่'; if (!swReg.installing && !swReg.waiting) toast('ใช้เวอร์ชันล่าสุดอยู่แล้ว'); }, 800); }, function () { upd.textContent = 'ตรวจหาเวอร์ชันใหม่'; toast('ตรวจไม่สำเร็จ ลองใหม่เมื่อมีอินเทอร์เน็ต'); });
        });
        e.appendChild(upd);
        var bi = buildInfo();
        var ab = el('p', 'emc-about'); ab.textContent = 'EMC · รุ่น ' + bi.id + ' · สร้าง ' + bi.date + (isStandalone() ? ' · ติดตั้งแล้ว' : ''); e.appendChild(ab);
        body.appendChild(e);
      }
    });
  }

  /* ---------- service worker ---------- */
  var swReg = null;
  function registerSW() {
    if (!('serviceWorker' in w.navigator)) return;
    var base = root.getAttribute('data-emc-base') || './';
    var hadController = !!w.navigator.serviceWorker.controller;
    var reloading = false;
    w.navigator.serviceWorker.addEventListener('controllerchange', function () {
      if (!hadController || reloading) return;
      reloading = true; w.location.reload();
    });
    w.navigator.serviceWorker.register(base + 'sw.js', { scope: base }).then(function (reg) {
      swReg = reg;
      if (reg.waiting && w.navigator.serviceWorker.controller) offerUpdate(reg.waiting);
      reg.addEventListener('updatefound', function () {
        var nw = reg.installing; if (!nw) return;
        nw.addEventListener('statechange', function () {
          if (nw.state === 'installed' && w.navigator.serviceWorker.controller) offerUpdate(nw);
          if (nw.state === 'activated' && !hadController) toast('พร้อมใช้งานออฟไลน์แล้ว', null, null, 3500);
        });
      });
    }, function () {});
    d.addEventListener('visibilitychange', function () {
      if (!d.hidden && swReg) { try { swReg.update().catch(function () {}); } catch (e) {} }
    });
  }
  function offerUpdate(worker) {
    toast('มีเวอร์ชันใหม่', 'อัปเดต', function () { worker.postMessage('SKIP_WAITING'); }, 0);
  }

  w.EMC_COMMON = {
    store: store, el: el, dispatch: dispatch, ICONS: ICONS,
    SIZES: SIZES, SIZE_LABELS: SIZE_LABELS,
    getSettings: getSettings, setSettings: setSettings, applySettings: applySettings,
    sheet: sheet, closeSheet: closeSheet, toast: toast, openSettings: openSettings,
    registerSW: registerSW, isStandalone: isStandalone, buildInfo: buildInfo
  };
})(window);
