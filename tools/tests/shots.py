"""ถ่ายภาพหน้าจอมาตรฐานของแอปบนจอ iPhone 13 Pro Max (ตรวจหน้าตา)

    python tools/tests/shots.py [ชื่อชุด ...]   ชุด: lib article sheets dark
ภาพอยู่ที่ APP/shots/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

BASE = "http://127.0.0.1:8767/"
OUT = Path(__file__).resolve().parents[2] / "shots"
OUT.mkdir(exist_ok=True)
want = set(sys.argv[1:]) or {"lib", "article", "sheets", "dark"}
slug = "thesis-topic"

with Chrome() as c:
    c.phone()
    if "lib" in want:
        c.goto(BASE)
        c.shot(OUT / "lib-light.png")
    if "article" in want or "sheets" in want:
        c.goto(BASE)
        c.js("localStorage.clear()")
        c.goto(BASE + f"p/{slug}/")
        c.shot(OUT / "article-top.png")
        c.js("window.scrollTo(0, 2600)")
        c.sleep(0.8)
        c.shot(OUT / "article-scrolled-bar-hidden.png")
        c.js("window.scrollBy(0, -140)")
        c.sleep(0.8)
        c.shot(OUT / "article-scrolled-bar-shown.png")
    if "sheets" in want:
        c.js("document.querySelector('.emc-toc-btn').click()")
        c.sleep(0.9)
        c.shot(OUT / "sheet-toc.png")
        c.js("EMC_COMMON.closeSheet()")
        c.sleep(0.5)
        c.js("document.querySelector('.emc-aa-btn').click()")
        c.sleep(0.9)
        c.shot(OUT / "sheet-settings.png")
    if "dark" in want:
        c.scheme("dark")
        c.goto(BASE)
        c.js("localStorage.clear()")
        c.goto(BASE)
        c.shot(OUT / "lib-dark.png")
        c.goto(BASE + f"p/{slug}/")
        c.shot(OUT / "article-dark-top.png")
        c.js("window.scrollTo(0, 2600)")
        c.sleep(0.6)
        c.js("document.querySelector('.emc-aa-btn').click()")
        c.sleep(0.9)
        c.shot(OUT / "sheet-settings-dark.png")
print("ok ->", OUT)
