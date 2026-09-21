"""รัน JS สั้น ๆ บนหน้าที่ระบุ แล้วพิมพ์ผล

    python tools/tests/probe.py <slug|-> "<js>" [ความกว้างจอ]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
slug, js = sys.argv[1], sys.argv[2]
W = int(sys.argv[3]) if len(sys.argv) > 3 else 428
with Chrome() as c:
    c.phone(width=W)
    c.goto("http://127.0.0.1:8767/")
    c.js("localStorage.clear()")
    c.goto("http://127.0.0.1:8767/" + ("" if slug == "-" else f"p/{slug}/"), settle=2.2)
    print(json.dumps(c.js(js, wait=True), ensure_ascii=False, indent=1))
