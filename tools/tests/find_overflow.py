"""หาองค์ประกอบที่ทำให้หน้ากว้างเกินจอ (ที่ไม่ได้อยู่ในกรอบเลื่อน)

    python tools/tests/find_overflow.py <slug> [ความกว้างจอ]
"""
import json
sys_stdout_fix = None
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
slug = sys.argv[1]
W = int(sys.argv[2]) if len(sys.argv) > 2 else 428
JS = """
(() => {
  const W = %d;
  const scrollers = e => { let p = e.parentElement; while (p && p !== document.documentElement) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden' || o === 'clip') return p; p = p.parentElement; } return null; };
  const out = [];
  for (const e of document.body.querySelectorAll('*')) {
    const r = e.getBoundingClientRect();
    if (r.width === 0 || r.right <= W + 1) continue;
    const sc = scrollers(e);
    if (sc && sc !== document.body) continue;
    const cs = getComputedStyle(e);
    out.push({ el: e.tagName.toLowerCase() + '.' + ((typeof e.className === 'string' && e.className) || '').split(' ').slice(0, 2).join('.'), right: Math.round(r.right), width: Math.round(r.width), pos: cs.position, ws: cs.whiteSpace, text: (e.textContent || '').trim().slice(0, 30), parent: e.parentElement.tagName.toLowerCase() + '.' + ((typeof e.parentElement.className === 'string' && e.parentElement.className) || '').split(' ')[0] });
  }
  return { docW: document.documentElement.scrollWidth, innerW: innerWidth, count: out.length, top: out.filter(o => !out.some(p => p.el === o.parent)).slice(0, 12) };
})()
""" % W

with Chrome() as c:
    c.phone(width=W)
    c.goto("http://127.0.0.1:8767/")
    c.js("localStorage.clear()")
    c.goto(f"http://127.0.0.1:8767/p/{slug}/", settle=2.2)
    print(json.dumps(c.js(JS), ensure_ascii=False, indent=1))
