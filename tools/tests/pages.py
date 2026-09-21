"""ถ่ายภาพหน้าอ่าน: ต้นหน้า ตารางกว้าง แผนภาพ และมุมมองขยายเต็มจอ

    python tools/tests/pages.py <slug> [dark]
ภาพอยู่ที่ APP/shots/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

BASE = "http://127.0.0.1:8767/"
OUT = Path(__file__).resolve().parents[2] / "shots"
OUT.mkdir(exist_ok=True)
slug = sys.argv[1]
dark = "dark" in sys.argv[2:]
tag = f"{slug}{'-dark' if dark else ''}"

with Chrome() as c:
    c.phone(dark=dark)
    c.goto(BASE)
    c.js("localStorage.clear()")
    c.goto(BASE + f"p/{slug}/", settle=2.5)
    c.shot(OUT / f"{tag}-1-top.png")
    have = c.js("({t: document.querySelectorAll('.emc-twrap .emc-tools:not([hidden])').length, s: document.querySelectorAll('.emc-swrap .emc-tools').length})")
    print(slug, have)
    if have["t"]:
        c.js("(() => { const e = document.querySelector('.emc-twrap .emc-tools:not([hidden]) .emc-expand').closest('.emc-twrap'); e.scrollIntoView({block:'center'}); })()")
        c.sleep(0.8)
        c.shot(OUT / f"{tag}-2-table.png")
        c.js("document.querySelector('.emc-twrap .emc-tools:not([hidden]) .emc-expand').click()")
        c.sleep(0.9)
        c.shot(OUT / f"{tag}-3-table-full.png")
        c.js("document.querySelector('.emc-full .emc-fullhead .emc-x').click()")
        c.sleep(0.5)
    if have["s"]:
        c.js("document.querySelector('.emc-swrap').scrollIntoView({block:'center'})")
        c.sleep(0.8)
        c.shot(OUT / f"{tag}-4-svg.png")
        c.js("document.querySelector('.emc-swrap .emc-expand').click()")
        c.sleep(0.9)
        c.shot(OUT / f"{tag}-5-svg-full.png")
print("ok")
