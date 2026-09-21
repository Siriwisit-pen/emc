#!/usr/bin/env python3
"""ดาวน์โหลดฟอนต์ IBM Plex (woff2) จาก Fontsource ผ่าน jsDelivr มาเก็บใน static/fonts/

รันครั้งเดียวก็พอ ไฟล์ที่ได้ถูก commit ไว้แล้ว ใช้สคริปต์นี้เมื่ออยากเพิ่มหรือเปลี่ยนน้ำหนักฟอนต์
"""
import re
import sys
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "static" / "fonts"
OUT.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")

# (แพ็กเกจ Fontsource, น้ำหนัก, subset)
PLAN = [
    ("ibm-plex-sans-thai", [400, 500, 600, 700], ["thai", "latin"]),
    ("ibm-plex-sans-thai-looped", [400, 500, 600, 700], ["thai", "latin"]),
    ("ibm-plex-mono", [400, 500, 600], ["latin"]),
]
BASE = "https://cdn.jsdelivr.net/npm/@fontsource/{pkg}@5/files/{pkg}-{subset}-{w}-normal.woff2"
ranges = {}

for pkg, weights, subsets in PLAN:
    for w in weights:
        css = urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/@fontsource/{pkg}@5/{w}.css").read().decode()
        for s in subsets:
            m = re.search(rf"/\* {pkg}-{s}-{w}-normal \*/.*?unicode-range: ([^;]+);", css, re.S)
            if not m:
                raise SystemExit(f"ไม่พบ unicode-range ของ {pkg} {s} {w}")
            ranges[(pkg, s)] = m.group(1)
            dest = OUT / f"{pkg}-{s}-{w}.woff2"
            if not dest.exists():
                data = urllib.request.urlopen(BASE.format(pkg=pkg, subset=s, w=w)).read()
                dest.write_bytes(data)
            print(f"{dest.name:48s} {dest.stat().st_size // 1024:4d} KB")

(OUT / "unicode-ranges.txt").write_text(
    "\n".join(f"{pkg}\t{s}\t{r}" for (pkg, s), r in sorted(ranges.items())) + "\n", encoding="utf-8"
)
total = sum(p.stat().st_size for p in OUT.glob("*.woff2"))
print(f"\nรวม {total // 1024} KB")
