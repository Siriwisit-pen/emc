"""วัดคุณภาพการแสดงผลของทุกหน้าบนจอ iPhone 13 Pro Max แล้วรายงานเป็นตัวเลข

    python tools/tests/metrics.py [slug ...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

BASE = "http://127.0.0.1:8767/"
SLUGS = sys.argv[1:] or ["emi-explainer", "emi-emc-study-guide", "cm-noise-field-guide", "si-sic-gan", "thesis-topic"]

JS = r"""
(() => {
  const vw = innerWidth, cs = e => getComputedStyle(e);
  const vis = e => e.getClientRects().length > 0;
  const textEls = [...document.body.querySelectorAll('*')].filter(e => !e.closest('svg') && !e.closest('.emc-bar,.emc-sheet,.emc-toast,.emc-chip') && vis(e) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1));
  const small = textEls.filter(e => !['SUB','SUP'].includes(e.tagName) && parseFloat(cs(e).fontSize) < 11.99);
  const prose = [...document.querySelectorAll('p, li')].filter(e => vis(e) && e.textContent.trim().length > 40 && !e.closest('.emc-end,.emc-sheet'));
  const sizes = prose.map(e => parseFloat(cs(e).fontSize)).sort((a, b) => a - b);
  const fam = {}; prose.forEach(e => { const f = cs(e).fontFamily.split(',')[0].replace(/"/g, ''); fam[f] = (fam[f] || 0) + 1; });
  const hfam = {}; [...document.querySelectorAll('h1,h2,h3')].filter(vis).forEach(e => { const f = cs(e).fontFamily.split(',')[0].replace(/"/g, ''); hfam[f] = (hfam[f] || 0) + 1; });
  const over = [...document.body.querySelectorAll('*')].filter(e => { if (e.closest('.emc-tw,pre,.emc-bar,.emc-status,.emc-full,svg')) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.right > vw + 2; });
  const stickyFixed = [...document.querySelectorAll('*')].filter(e => { const p = cs(e).position; return (p === 'sticky' || p === 'fixed') && !e.closest('.emc-bar,.emc-status,.emc-progress,.emc-chip,.emc-sheet,.emc-scrim,.emc-toast,.emc-full') && e.tagName !== 'TH' && e.tagName !== 'TD' && vis(e); }).map(e => e.tagName.toLowerCase() + '.' + ((typeof e.className === 'string' && e.className.split(' ')[0]) || '') + ' ' + cs(e).position);
  const wraps = [...document.querySelectorAll('.emc-twrap')];
  return {
    docScrollW: document.documentElement.scrollWidth, vw,
    overflowPage: document.documentElement.scrollWidth > vw + 1,
    overflowEls: over.length, overflowSample: over.slice(0, 4).map(e => e.tagName + '.' + ((typeof e.className === 'string' && e.className) || '') + ' r=' + Math.round(e.getBoundingClientRect().right)),
    proseMedianPx: sizes[Math.floor(sizes.length / 2)], proseCount: prose.length,
    prose: fam, headings: hfam,
    under12: small.length, under12sample: small.slice(0, 4).map(e => e.tagName + '.' + ((typeof e.className === 'string' && e.className) || '') + ':' + cs(e).fontSize),
    tables: wraps.length, tablesOverflowing: wraps.filter(w => w.classList.contains('has-over') || w.querySelector('.emc-tw.stick')).length,
    expandBtnsVisible: document.querySelectorAll('.emc-tools:not([hidden])').length,
    svgWraps: document.querySelectorAll('.emc-swrap').length, svgTotal: document.querySelectorAll('svg').length,
    headingsH2: document.querySelectorAll('h2[id^=emc-h]').length, tocShown: !document.querySelector('.emc-toc-btn').hidden,
    stickyFixedLeft: stickyFixed, screens: +(document.documentElement.scrollHeight / innerHeight).toFixed(1),
    fontsLoaded: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '') + ' ' + f.weight + ' ' + f.unicodeRange.slice(0, 12)).length,
  };
})()
"""

with Chrome() as c:
    c.phone()
    c.goto(BASE)
    c.js("localStorage.clear()")
    for s in SLUGS:
        c.goto(BASE + f"p/{s}/", settle=2.2)
        r = c.js(JS)
        print(f"\n=== {s} ===")
        print(json.dumps(r, ensure_ascii=False, indent=1))
