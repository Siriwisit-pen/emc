#!/usr/bin/env python3
"""สร้างไอคอนแอปและภาพตอนเปิดแอป (splash) ด้วย Pillow

ลวดลาย: สัญญาณสวิตชิ่งสีทองแดง กับสัญญาณกลับเฟสสีอ่อนที่อยู่ใต้มัน
คือหลักการของการหักล้าง common-mode noise ที่วิทยานิพนธ์นี้ศึกษา

    python tools/make_icons.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent / "static"
(ROOT / "icons").mkdir(parents=True, exist_ok=True)
(ROOT / "splash").mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")

SS = 4  # supersampling


def pulse_points(x0, x1, y_base, y_high):
    """ขบวนพัลส์สองลูก: ฐาน ขึ้น สูง ลง ฐาน ขึ้น สูง ลง ฐาน"""
    units = [1, 1, 2.5, 1, 2, 1, 2.5, 1, 1]
    u = (x1 - x0) / sum(units)
    xs = [x0]
    for v in units:
        xs.append(xs[-1] + v * u)
    ys = [y_base, y_base, y_high, y_high, y_base, y_base, y_high, y_high, y_base, y_base]
    # xs มี 10 จุด: 0,1,2,3.. ตรงกับ ys ตามลำดับ ขอบขึ้น/ลงอยู่ระหว่างจุดที่ y ต่างกัน
    return list(zip(xs, ys))


def stroke_polyline(draw, pts, width, color):
    draw.line(pts, fill=color, width=width, joint="curve")
    r = width / 2
    for x, y in pts:
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)


def draw_mark(img, cx, cy, span, top_color, bottom_color, stroke_ratio=0.043):
    """วาดคู่สัญญาณให้กว้าง span โดยมีจุดกึ่งกลางที่ (cx, cy)"""
    s = span
    x0, x1 = cx - s / 2, cx + s / 2
    amp = s * 0.18
    gap = s * 0.13
    top = pulse_points(x0, x1, cy - gap, cy - gap - amp)
    bot = [(x, 2 * cy - y) for x, y in top]
    w = int(s * stroke_ratio * 1.6)
    d = ImageDraw.Draw(img)
    stroke_polyline(d, bot, w, bottom_color)
    stroke_polyline(d, top, w, top_color)


def icon(size, bg, top, bottom, scale=1.0):
    big = size * SS
    img = Image.new("RGB", (big, big), bg)
    draw_mark(img, big / 2, big / 2, big * 0.62 * scale, top, bottom)
    return img.resize((size, size), Image.LANCZOS)


def splash(w, h, bg, top, bottom):
    W, H = w * SS, h * SS
    img = Image.new("RGB", (W, H), bg)
    draw_mark(img, W / 2, H / 2 - 40 * SS, W * 0.36, top, bottom)
    return img.resize((w, h), Image.LANCZOS)


CHROME = (21, 27, 32)
COPPER_D = (217, 128, 63)
LIGHT = (233, 239, 242)

jobs = {
    "icons/apple-touch-icon.png": icon(180, CHROME, COPPER_D, LIGHT),
    "icons/icon-192.png": icon(192, CHROME, COPPER_D, LIGHT),
    "icons/icon-512.png": icon(512, CHROME, COPPER_D, LIGHT),
    "icons/icon-maskable-512.png": icon(512, CHROME, COPPER_D, LIGHT, scale=0.78),
    "icons/favicon-32.png": icon(64, CHROME, COPPER_D, LIGHT, scale=1.25).resize((32, 32), Image.LANCZOS),
    # iPhone 13 Pro Max / 12 Pro Max / 14 Plus: 428x926 @3x
    "splash/splash-1284x2778-light.png": splash(1284, 2778, (243, 244, 241), (164, 80, 26), (18, 23, 28)),
    "splash/splash-1284x2778-dark.png": splash(1284, 2778, (15, 20, 23), COPPER_D, LIGHT),
}
for rel, im in jobs.items():
    p = ROOT / rel
    im.save(p, optimize=True)
    print(f"{rel:38s} {im.size[0]}x{im.size[1]}  {p.stat().st_size // 1024} KB")
