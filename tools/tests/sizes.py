"""ทดสอบขนาดตัวอักษรทุกระดับ (เล็ก..ใหญ่มาก) ว่าไม่ทำให้หน้ากว้างเกินจอ และตัวอักษรไม่เล็กกว่า 12px

    python tools/tests/sizes.py [slug ...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
BASE = "http://127.0.0.1:8767/"
SLUGS = sys.argv[1:] or ["emi-explainer", "emi-emc-study-guide", "cm-noise-field-guide", "si-sic-gan", "thesis-topic"]

JS = r"""
(() => {
  const vw = document.documentElement.clientWidth, cs = e => getComputedStyle(e);
  const skip = '.emc-tw, pre, .emc-bar, .emc-status, .emc-progress, .emc-chip, .emc-sheet, .emc-scrim, .emc-toast, .emc-full, svg';
  const inScroller = e => { let p = e.parentElement; while (p && p !== document.body) { const o = cs(p).overflowX; if (o === 'auto' || o === 'scroll') return true; p = p.parentElement; } return false; };
  const over = [...document.body.querySelectorAll('*')].filter(e => { if (e.closest(skip) || inScroller(e)) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.right > vw + 1; });
  const small = [...document.body.querySelectorAll('*')].filter(e => !e.closest('svg') && !e.closest('.emc-bar,.emc-sheet,.emc-toast,.emc-chip') && e.getClientRects().length && !['SUB', 'SUP'].includes(e.tagName) && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1) && parseFloat(cs(e).fontSize) < 11.99);
  const ps = [...document.querySelectorAll('p, li')].filter(e => e.getClientRects().length && e.textContent.trim().length > 40 && !e.closest('.emc-end'));
  const sz = ps.map(e => parseFloat(cs(e).fontSize)).sort((a, b) => a - b);
  return { docW: document.documentElement.scrollWidth, clientW: vw, innerW: innerWidth, overflowEls: over.length, sample: over.slice(0, 3).map(e => e.tagName + '.' + ((typeof e.className === 'string' && e.className) || '') + ' r=' + Math.round(e.getBoundingClientRect().right)), under12: small.length, proseMedian: +sz[Math.floor(sz.length / 2)].toFixed(1), wrapFixed: document.querySelectorAll('[data-emc-wrap]').length };
})()
"""

bad = 0
with Chrome() as c:
    c.phone()
    c.goto(BASE)
    c.js("localStorage.clear()")
    for s in SLUGS:
        for size, label in [(0, "เล็ก"), (1, "กลาง"), (2, "ใหญ่"), (3, "ใหญ่มาก")]:
            c.js(f"localStorage.setItem('emc:settings', JSON.stringify({{theme: 'auto', size: {size}, font: 'looped'}}))")
            c.goto(BASE + f"p/{s}/", settle=2.6)
            r = c.js(JS)
            ok = r["docW"] <= r["clientW"] and r["innerW"] == r["clientW"] and r["overflowEls"] == 0 and r["under12"] == 0
            bad += 0 if ok else 1
            print(f"{'OK  ' if ok else 'FAIL'} {s:22s} {label:8s} prose={r['proseMedian']:>4}px docW={r['docW']} innerW={r['innerW']} overflowEls={r['overflowEls']} under12={r['under12']} wrapFixed={r['wrapFixed']} {r['sample'] if r['sample'] else ''}")
print("\nปัญหา:", bad)
sys.exit(1 if bad else 0)
