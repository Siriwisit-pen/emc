#!/usr/bin/env python3
"""สร้างแอป EMC (PWA) จากหน้าเว็บที่อยู่ใน ../web

    python build.py            # สร้างทั้งหมดลง docs/ (ชุดสาธารณะ ไม่มีหน้า private)
    python build.py --check    # ตรวจอินพุตเท่านั้น
    python build.py --private  # ชุดส่วนตัว: ทุกหน้า จัดเป็นบท ลง docs-private/ (ไม่ขึ้น git)

อ่านรายการหน้าจาก ../web/pages.json และต้นฉบับจาก ../web/src/<หมวด>/
ห่อแต่ละหน้าด้วยชั้นการอ่าน (แถบบน สารบัญ ตารางเลื่อนได้ ฯลฯ) แล้วสร้างหน้าคลัง
manifest, service worker และฟอนต์ให้ครบ ใช้ Python มาตรฐานเท่านั้น
"""
import datetime
import hashlib
import html
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT.parent / "web"
SRC = ROOT / "src"
STATIC = ROOT / "static"
PRIVATE = "--private" in sys.argv
OUT = ROOT / ("docs-private" if PRIVATE else "docs")
sys.stdout.reconfigure(encoding="utf-8")

APP_CFG = json.loads((ROOT / "app.config.json").read_text(encoding="utf-8"))
WEB_CFG = json.loads((WEB / "pages.json").read_text(encoding="utf-8"))
APP = APP_CFG["app"]
if PRIVATE:
    APP["title"] = "EMC ส่วนตัว · เส้นเรื่องและบันทึกทั้งหมด"
CHROME = APP["chrome"]
MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def esc(s):
    return html.escape(s, quote=True)


def thai_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


# ---------------------------------------------------------------- รายการหน้า

if PRIVATE:
    # ชุดส่วนตัว: รวมข้อมูลจาก web/pages.private.json และ app.private.json (ทั้งสองอยู่ใน .gitignore) แล้วจัดเป็นบท
    for f in (WEB / "pages.private.json", ROOT / "app.private.json"):
        if not f.is_file():
            sys.exit(f"ไม่พบ {f.name} ซึ่งเป็นข้อมูลเฉพาะชุดส่วนตัว (ไม่ได้อยู่ใน git)")
    ov = json.loads((WEB / "pages.private.json").read_text(encoding="utf-8"))
    by_slug_cfg = {p["slug"]: p for p in WEB_CFG["pages"]}
    for slug, patch in ov.get("overrides", {}).items():
        by_slug_cfg[slug].update(patch)
    WEB_CFG["pages"] += ov.get("pages", [])
    APP_CFG["pages"].update(json.loads((ROOT / "app.private.json").read_text(encoding="utf-8"))["pages"])
    cats = ov["chapters"]
    for p in WEB_CFG["pages"]:
        if "chapter" in p:
            p["category"], p["order"] = p["chapter"], p["chapter_order"]
    pages_in = [p for p in WEB_CFG["pages"] if "chapter" in p]
else:
    cats = WEB_CFG["categories"]
    pages_in = [p for p in WEB_CFG["pages"] if p.get("hub", True) and not p.get("private", False)]
cat_ids = [c["id"] for c in cats]
cat_by_id = {c["id"]: c for c in cats}
pages = sorted(pages_in, key=lambda p: (cat_ids.index(p["category"]), p["order"]))
page_by_slug = {p["slug"]: p for p in pages}
problems = []
for p in pages:
    if not (WEB / p["src"]).is_file():
        problems.append(f"ไม่พบไฟล์ {p['src']}")
    if p["slug"] not in APP_CFG["pages"]:
        problems.append(f"{p['slug']}: ยังไม่มีการตั้งค่าใน app.config.json (ใช้ค่าปริยายได้ แต่ควรตรวจขนาดตัวอักษร)")
hard = [x for x in problems if x.startswith("ไม่พบไฟล์")]
for x in problems:
    print("แจ้งเตือน:", x)
if hard:
    sys.exit(1)
if "--check" in sys.argv:
    print(f"ตรวจแล้ว: {len(pages)} หน้า")
    sys.exit(0)
for i, p in enumerate(pages):
    p["_prev"] = pages[i - 1] if i > 0 else None
    p["_next"] = pages[i + 1] if i < len(pages) - 1 else None

# ---------------------------------------------------------------- รหัสรุ่น (แฮชของอินพุตทั้งหมด)

h = hashlib.sha1()
for f in sorted([*SRC.glob("*"), *STATIC.rglob("*"), ROOT / "build.py", ROOT / "app.config.json", WEB / "pages.json"]):
    if f.is_file():
        h.update(f.name.encode() + b"\0" + f.read_bytes())
for p in pages:
    h.update((WEB / p["src"]).read_bytes())
if PRIVATE:
    for f in (WEB / "pages.private.json", ROOT / "app.private.json"):
        h.update(f.read_bytes())
BUILD = h.hexdigest()[:8]
BUILD_DATE = datetime.date.today().isoformat()

# ---------------------------------------------------------------- ไอคอน SVG

def svg(paths, cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<svg{c} viewBox="0 0 24 24" aria-hidden="true">{paths}</svg>'

ICON_BACK = svg('<path d="M15 5l-7 7 7 7"/>')
ICON_LIST = svg('<path d="M4 7h16M4 12h16M4 17h10"/>')
ICON_CLOSE = svg('<path d="M6 6l12 12M18 6L6 18"/>')
ICON_GEAR = svg(
    '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>'
)
SHARE_PATH = '<path d="M12 15V3M8 7l4-4 4 4M6 11H5a1 1 0 0 0-1 1v8a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-8a1 1 0 0 0-1-1h-1"/>'
ICON_SHARE = svg(SHARE_PATH)
ICON_SHARE_INLINE = svg(SHARE_PATH, "share")

# ---------------------------------------------------------------- ฟอนต์

FONT_FACES = [
    # (ชื่อ family, แพ็กเกจ, น้ำหนัก, subset) ชื่อ IBM Plex/Chakra Petch/Sarabun เป็นนามแฝงของหน้าเดิม
    ("EMC Sans", "ibm-plex-sans-thai", [400, 500, 600, 700], ["thai", "latin"]),
    ("EMC Looped", "ibm-plex-sans-thai-looped", [400, 500, 600, 700], ["thai", "latin"]),
    ("EMC Mono", "ibm-plex-mono", [400, 500, 600], ["latin"]),
    ("IBM Plex Sans Thai", "ibm-plex-sans-thai", [400, 500, 600, 700], ["thai", "latin"]),
    ("Chakra Petch", "ibm-plex-sans-thai", [400, 500, 600, 700], ["thai", "latin"]),
    ("Sarabun", "ibm-plex-sans-thai-looped", [400, 500, 600, 700], ["thai", "latin"]),
    ("IBM Plex Mono", "ibm-plex-mono", [400, 500, 600], ["latin"]),
]
PRELOAD = [
    "ibm-plex-sans-thai-looped-thai-400",
    "ibm-plex-sans-thai-looped-latin-400",
    "ibm-plex-sans-thai-thai-600",
    "ibm-plex-sans-thai-latin-600",
]


def fonts_css():
    ranges = {}
    for line in (STATIC / "fonts" / "unicode-ranges.txt").read_text(encoding="utf-8").splitlines():
        pkg, sub, rng = line.split("\t")
        ranges[(pkg, sub)] = rng
    out = ["/* สร้างโดย build.py: ฟอนต์ IBM Plex ที่เก็บไว้ในแอป (ใช้ออฟไลน์ได้) */"]
    for fam, pkg, weights, subs in FONT_FACES:
        for w in weights:
            for s in subs:
                out.append(
                    f'@font-face{{font-family:"{fam}";font-style:normal;font-weight:{w};font-display:swap;'
                    f'src:url(../fonts/{pkg}-{s}-{w}.woff2) format("woff2");unicode-range:{ranges[(pkg, s)]}}}'
                )
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- แปลงขนาดตัวอักษรของหน้าเดิม

DECL_RE = re.compile(r"(font-size\s*:\s*)(\d+(?:\.\d+)?)px(?![\w.%-])", re.I)
EM_RE = re.compile(r"(font-size\s*:\s*)(\d*\.?\d+)em(?![\w.%-])", re.I)
SHORT_RE = re.compile(r"(font\s*:\s*(?:[^;{}\"'()]*?\s)?)(\d+(?:\.\d+)?)px(?=\s*/|\s|;|\}|$)", re.I)
RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
STYLE_RE = re.compile(r"(<style\b[^>]*>)(.*?)(</style>)", re.S | re.I)


def rem_value(n, k0):
    """px -> rem โดยขยายด้วย k0 สำหรับขนาดเนื้อหา (<=17px) และค่อย ๆ ลดจนไม่ขยายที่ 26px ขึ้นไป"""
    if n <= 17:
        k = k0
    elif n < 26:
        k = 1 + (k0 - 1) * (26 - n) / 9
    else:
        k = 1
    return f"{n * k / 16:.4f}".rstrip("0").rstrip(".")


def make_decl(k0):
    def f(m):
        n = float(m.group(2))
        if n >= 26 and k0 == 1:
            return m.group(0)
        if n >= 26:
            return m.group(0)
        return f"{m.group(1)}max(12px,{rem_value(n, k0)}rem)"
    return f


def make_short(k0):
    def f(m):
        n = float(m.group(2))
        if n >= 26:
            return m.group(0)
        return f"{m.group(1)}{rem_value(n, k0)}rem"
    return f


def floor_em(m):
    """ขนาดแบบ em ที่เล็กกว่าตัวอักษรแม่ (เช่น .87em) ไม่ให้เล็กกว่า 12px"""
    return m.group(0) if float(m.group(2)) >= 1 else f"{m.group(1)}max(12px,{m.group(2)}em)"


def transform_plain(text, k0):
    text = DECL_RE.sub(make_decl(k0), text)
    text = EM_RE.sub(floor_em, text)
    return SHORT_RE.sub(make_short(k0), text)


def transform_css(css, k0):
    def rule(m):
        sel, body = m.group(1), m.group(2)
        if re.search(r"\bsvg\b", sel, re.I):  # ตัวอักษรในแผนภาพผูกกับ viewBox ไม่ขยับตามผู้ใช้
            return m.group(0)
        return f"{sel}{{{transform_plain(body, k0)}}}"
    return RULE_RE.sub(rule, css)


def transform_text(text, k0):
    out, last = [], 0
    for m in STYLE_RE.finditer(text):
        out.append(transform_plain(text[last:m.start()], k0))
        out.append(m.group(1) + transform_css(m.group(2), k0) + m.group(3))
        last = m.end()
    out.append(transform_plain(text[last:], k0))
    return "".join(out)


# ---------------------------------------------------------------- แยกเอกสารต้นฉบับ

HEAD_EL = re.compile(
    r"\s*(?:<title\b.*?</title>|<link\b[^>]*>|<meta\b[^>]*>|<style\b.*?</style>|<!--.*?-->)",
    re.S | re.I,
)


def split_document(src, slug):
    """คืน (head, body_attrs, body) รองรับทั้งหน้าแบบ artifact (ไม่มี doctype) และเอกสารเต็ม"""
    if re.match(r"\s*<!doctype", src, re.I):
        mh = re.search(r"<head[^>]*>(.*?)</head>", src, re.S | re.I)
        mb = re.search(r"<body([^>]*)>(.*)</body>", src, re.S | re.I)
        if not (mh and mb):
            raise SystemExit(f"{slug}: อ่านโครงสร้าง head/body ไม่ได้")
        return mh.group(1), mb.group(1), mb.group(2)
    pos = 0
    while True:
        m = HEAD_EL.match(src, pos)
        if not m:
            break
        pos = m.end()
    return src[:pos], "", src[pos:]


def clean_head(head):
    head = re.sub(r"<link\b[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>", "", head, flags=re.I)
    head = re.sub(r"<meta\b[^>]*charset[^>]*>", "", head, flags=re.I)
    head = re.sub(r"<meta\b[^>]*name=[\"']?(?:viewport|robots|theme-color|format-detection)[\"']?[^>]*>", "", head, flags=re.I)
    head = re.sub(r"@import\s+url\([^)]*fonts\.googleapis[^)]*\)\s*;?", "", head, flags=re.I)
    head = re.sub(r"<title\b[^>]*>.*?</title>", "", head, flags=re.S | re.I)
    return head


class _Passages(HTMLParser):
    """แยกเนื้อหาของหน้าเป็นย่อหน้าสั้นๆ พร้อมหัวข้อที่อยู่ใต้ สำหรับค้นหาข้ามหน้า (assets/search.json)"""

    SKIP = {"script", "style", "svg", "template", "noscript", "nav", "title", "head", "button"}
    BREAK = {
        "p", "div", "section", "article", "header", "footer", "aside", "main", "li", "ul", "ol", "dl", "dt", "dd",
        "h1", "h2", "h3", "h4", "h5", "h6", "figure", "figcaption", "pre", "table", "thead", "tbody", "tr",
        "blockquote", "details", "summary", "br", "hr", "caption",
    }
    HEAD = {"h1", "h2", "h3", "h4"}
    MAXLEN = 1600

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heads, self.out = [], []
        self.buf, self.hbuf, self.hcur, self.skip = [], None, -1, 0

    def _flush(self):
        t = re.sub(r"\s+", " ", "".join(self.buf)).strip(" |")
        self.buf = []
        if len(t) < 6:
            return
        if self.out and self.out[-1][1] == t:
            return
        for i in range(0, len(t), self.MAXLEN):
            self.out.append([self.hcur, t[i:i + self.MAXLEN]])

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in self.BREAK:
            self._flush()
        if tag in self.HEAD:
            self.hbuf = []

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag in ("td", "th"):
            self.buf.append(" | ")
        if tag in self.HEAD and self.hbuf is not None:
            h = re.sub(r"\s+", " ", "".join(self.hbuf)).strip()
            self.hbuf = None
            if h:
                self.heads.append(h)
                self.hcur = len(self.heads) - 1
        if tag in self.BREAK:
            self._flush()

    def handle_data(self, data):
        if self.skip:
            return
        self.buf.append(data)
        if self.hbuf is not None:
            self.hbuf.append(data)


SEARCH = {}


def extract_passages(body):
    p = _Passages()
    p.feed(body)
    p.close()
    p._flush()
    return {"h": p.heads, "x": p.out}


def estimate_minutes(text):
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", text, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    chars = len(re.sub(r"\s+", "", t))
    return max(1, round(chars / 1100))


# ---------------------------------------------------------------- ส่วนที่แทรกในทุกหน้า

PREPAINT = (
    "(function(){var h=document.documentElement;try{var s=JSON.parse(localStorage.getItem('emc:settings')||'{}'),"
    "z=[0.9,1,1.12,1.25];if(s.theme==='light'||s.theme==='dark')h.setAttribute('data-theme',s.theme);"
    "h.setAttribute('data-emc-font',s.font==='sans'?'sans':'looped');"
    "h.style.setProperty('--emc-user',String(z[typeof s.size==='number'&&z[s.size]?s.size:1]));}"
    "catch(e){h.setAttribute('data-emc-font','looped');}})();"
)


def head_common(base):
    splash = (
        "(device-width: 428px) and (device-height: 926px) and (-webkit-device-pixel-ratio: 3) and (orientation: portrait)"
    )
    pre = "\n".join(
        f'<link rel="preload" href="{base}fonts/{n}.woff2" as="font" type="font/woff2" crossorigin>' for n in PRELOAD
    )
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<meta name="format-detection" content="telephone=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="{esc(APP['name'])}">
<meta name="theme-color" content="{CHROME}">
<meta name="emc-build" content="{BUILD}|{BUILD_DATE}">
<link rel="manifest" href="{base}manifest.webmanifest">
<link rel="apple-touch-icon" href="{base}icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="{base}icons/favicon-32.png">
<link rel="apple-touch-startup-image" media="{splash} and (prefers-color-scheme: dark)" href="{base}splash/splash-1284x2778-dark.png">
<link rel="apple-touch-startup-image" media="{splash}" href="{base}splash/splash-1284x2778-light.png">
<script>{PREPAINT}</script>
{pre}
<link rel="stylesheet" href="{base}assets/fonts.css">
<link rel="stylesheet" href="{base}assets/common.css">"""


def chrome_html(page, base):
    return f"""<div class="emc-status" aria-hidden="true"></div>
<div class="emc-progress" aria-hidden="true"></div>
<header class="emc-bar">
<a class="emc-back" href="{base}" aria-label="กลับคลัง">{ICON_BACK}<span>คลัง</span></a>
<div class="emc-title" aria-hidden="true">{esc(page['title'])}</div>
<button class="emc-btn emc-toc-btn" type="button" aria-label="สารบัญ" hidden>{ICON_LIST}</button>
<button class="emc-btn emc-aa-btn" type="button" aria-label="ตั้งค่าการอ่าน"><span class="emc-aa">Aa</span></button>
</header>
<div class="emc-chip" role="status" aria-live="polite"></div>
<div class="emc-spacer" aria-hidden="true"></div>
"""


def end_card(page):
    nxt = page["_next"]
    if nxt:
        card = (
            f'<a class="emc-next" href="../{esc(nxt["slug"])}/"><span class="l">ถัดไป</span>'
            f'<span class="t">{esc(nxt["title"])}</span><span class="d">{esc(nxt["desc"])}</span></a>'
        )
        lead = "จบหน้านี้แล้ว"
    else:
        card = ""
        lead = "อ่านครบทุกหน้าแล้ว"
    return f"""
<section class="emc-end" aria-label="ต่อไป">
<p class="emc-end-k">{lead}</p>
{card}
<a class="emc-lib" href="../../">กลับคลัง</a>
</section>
"""


# ---------------------------------------------------------------- สร้างหน้าอ่าน

NOTE_LABEL = {"old": "แผนเดิม", "latest": "ฉบับล่าสุด", "info": "หมายเหตุ"}


def note_html(page):
    """ป้ายสถานะที่หัวหน้า (เฉพาะชุดส่วนตัว เพราะลิงก์ไปหน้า private ไม่มีในชุดสาธารณะ)"""
    n = page.get("note")
    if not (PRIVATE and n):
        return ""
    kind = n.get("kind", "info")
    links = " · ".join(
        f'<a href="../{esc(s)}/">{esc(page_by_slug[s]["title"])}</a>' for s in n.get("see", []) if s in page_by_slug
    )
    links = f" ดูต่อที่ {links}" if links else ""
    return (
        f'<aside class="emc-note emc-note-{esc(kind)}" role="note">'
        f'<b>{NOTE_LABEL.get(kind, "หมายเหตุ")}</b>{esc(n["text"])}{links}</aside>'
    )


def build_page(page):
    slug = page["slug"]
    cfg = APP_CFG["pages"].get(slug, {})
    k0 = float(cfg.get("k0", 1))
    raw = (WEB / page["src"]).read_text(encoding="utf-8")
    mins = estimate_minutes(raw)
    head, body_attrs, body = split_document(raw, slug)
    SEARCH[slug] = extract_passages(body)
    head = transform_text(clean_head(head), k0)
    body = transform_text(clean_head(body), k0)  # เอกสารที่ห่อโดย artifact อาจมี <link> และ <title> อยู่ใน body

    extra = ""
    for sel in cfg.get("hide", []):
        extra += f"html.emc {sel}{{display:none!important}}\n"
    extra += cfg.get("css", "")
    base = "../../"
    meta = {
        "slug": slug,
        "title": page["title"],
        "cat": page["category"],
        "catTitle": cat_by_id[page["category"]]["title"],
        "mins": mins,
        "next": page["_next"]["slug"] if page["_next"] else None,
    }
    meta_json = json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c")
    doc = f"""<!doctype html>
<html lang="th" class="emc" data-emc-base="{base}" data-emc-page="{esc(slug)}">
<head>
{head_common(base)}
<title>{esc(page['title'])} · {esc(APP['name'])}</title>
{head}
<style id="emc-page">{extra}</style>
<link rel="stylesheet" href="{base}assets/reader.css">
</head>
<body{body_attrs}>
{chrome_html(page, base)}
{note_html(page)}
{body}
{end_card(page)}
<script type="application/json" id="emc-meta">{meta_json}</script>
<script src="{base}assets/common.js"></script>
<script src="{base}assets/reader.js"></script>
</body>
</html>
"""
    return doc, mins


# ---------------------------------------------------------------- หน้าคลัง

def row_html(page, n, numbered, mins):
    search = " ".join([page["title"], page["desc"], page.get("kind", ""), " ".join(page.get("tags", []))]).lower()
    kind = page.get("kind", "")
    meta = f"{kind} · ราว {mins} นาที" if kind else f"ราว {mins} นาที"
    return (
        f'      <li class="row" data-slug="{esc(page["slug"])}" data-search="{esc(search)}">'
        f'<a class="row-a" href="p/{esc(page["slug"])}/">'
        f'<span class="row-n" aria-hidden="true">{n}</span>'
        f'<span class="row-main"><span class="row-t">{esc(page["title"])}</span>'
        f'<span class="row-d">{esc(page["desc"])}</span>'
        f'<span class="row-m">{esc(meta)}</span></span>'
        f'<span class="row-ring" aria-hidden="true"><svg viewBox="0 0 30 30">'
        f'<circle class="fill" cx="15" cy="15" r="13"/>'
        f'<circle class="bg" cx="15" cy="15" r="12" />'
        f'<circle class="fg" cx="15" cy="15" r="12" pathLength="100" stroke-dasharray="0 100"/>'
        f'<path class="ck" d="M9.5 15.5l3.7 3.7 7.3-7.6"/></svg></span></a></li>'
    )


def library_html(minutes):
    sections = []
    for cat in cats:
        ps = [p for p in pages if p["category"] == cat["id"]]
        if not ps:
            continue
        numbered = len(ps) > 1
        blurb = f'<p class="cat-blurb">{esc(cat["blurb"])}</p>' if cat.get("blurb") else ""
        rows = "\n".join(row_html(p, i + 1, numbered, minutes[p["slug"]]) for i, p in enumerate(ps))
        sections.append(
            f'  <section class="cat" id="cat-{esc(cat["id"])}">\n'
            f'    <h2>{esc(cat["title"])}</h2>{blurb}\n'
            f'    <ul class="list{"" if numbered else " no-n"}">\n{rows}\n    </ul>\n  </section>'
        )
    data = {
        "pages": [
            {"slug": p["slug"], "title": p["title"], "desc": p["desc"], "mins": minutes[p["slug"]], "href": f"p/{p['slug']}/"}
            for p in pages
        ]
    }
    tpl = (SRC / "index.tpl.html").read_text(encoding="utf-8")
    values = {
        "HEAD_COMMON": head_common("./"),
        "TITLE": esc(APP["title"]),
        "DESC": esc(APP["description"]),
        "NAME": esc(APP["name"]),
        "EYEBROW": esc(APP["eyebrow"]),
        "SUBTITLE": esc(APP["subtitle"]),
        "ICON_GEAR": ICON_GEAR,
        "ICON_SHARE": ICON_SHARE,
        "ICON_SHARE_INLINE": ICON_SHARE_INLINE,
        "ICON_CLOSE": ICON_CLOSE,
        "SECTIONS": "\n".join(sections),
        "COUNT": str(len(pages)),
        "BUILD": BUILD,
        "BUILD_DATE": thai_date(BUILD_DATE),
        "REPO": esc(APP["repo"]),
        "DATA_JSON": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"),
    }
    for k, v in values.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
    if left:
        raise SystemExit(f"index.tpl.html ยังมีตัวแปรที่ไม่ได้แทนค่า: {left}")
    return tpl


# ---------------------------------------------------------------- เขียนผลลัพธ์

OUT.mkdir(exist_ok=True)
for child in OUT.iterdir():
    shutil.rmtree(child) if child.is_dir() else child.unlink()
(OUT / "assets").mkdir()
(OUT / "p").mkdir()
(OUT / ".nojekyll").write_text("", encoding="utf-8")

for name in ["common.css", "common.js", "reader.css", "reader.js", "app.css", "app.js"]:
    shutil.copyfile(SRC / name, OUT / "assets" / name)
(OUT / "assets" / "fonts.css").write_text(fonts_css(), encoding="utf-8")
for d in ["fonts", "icons", "splash"]:
    shutil.copytree(STATIC / d, OUT / d, ignore=shutil.ignore_patterns("unicode-ranges.txt"))

minutes = {}
print(f"{'slug':24s} {'k0':>5s} {'ขนาด':>8s} {'นาที':>5s}")
for p in pages:
    text, mins = build_page(p)
    minutes[p["slug"]] = mins
    d = OUT / "p" / p["slug"]
    d.mkdir()
    (d / "index.html").write_text(text, encoding="utf-8")
    print(f"{p['slug']:24s} {APP_CFG['pages'].get(p['slug'], {}).get('k0', 1):>5} {len(text.encode('utf-8')) // 1024:>6d}KB {mins:>5d}")

(OUT / "index.html").write_text(library_html(minutes), encoding="utf-8")

# ดัชนีค้นหาข้ามหน้า: ย่อหน้าและหัวข้อของทุกหน้า (โหลดตอนผู้ใช้เริ่มค้นหาเท่านั้น และอยู่ในแคชออฟไลน์)
search_index = {"b": BUILD, "p": [{"s": p["slug"], **SEARCH[p["slug"]]} for p in pages]}
(OUT / "assets" / "search.json").write_text(json.dumps(search_index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

manifest = {
    "id": "./",
    "name": APP["title"],
    "short_name": APP["name"],
    "description": APP["description"],
    "lang": "th",
    "dir": "ltr",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": CHROME,
    "theme_color": CHROME,
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
(OUT / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

(OUT / "404.html").write_text(
    '<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
    '<meta name="robots" content="noindex"><title>ไม่พบหน้านี้</title>'
    '<style>body{font:17px/1.7 system-ui,sans-serif;margin:0;padding:64px 20px;max-width:560px;margin-inline:auto}'
    f'a{{color:#a4501a}}</style></head><body><h1>ไม่พบหน้านี้</h1><p><a href="{"./" if PRIVATE else APP_CFG["app"].get("path", "/")}">กลับไปที่แอป</a></p></body></html>',
    encoding="utf-8",
)

# service worker: แคชไฟล์ทั้งหมดที่ต้องใช้ตอนอ่าน
pre = ["./"] + [f"./p/{p['slug']}/" for p in pages]
for f in sorted((OUT / "assets").glob("*")):
    pre.append(f"./assets/{f.name}")
pre.append("./manifest.webmanifest")
for f in sorted((OUT / "fonts").glob("*.woff2")):
    pre.append(f"./fonts/{f.name}")
for n in ["apple-touch-icon.png", "favicon-32.png", "icon-192.png", "icon-512.png"]:
    pre.append(f"./icons/{n}")
sw = (SRC / "sw.tpl.js").read_text(encoding="utf-8")
sw = sw.replace("{{BUILD}}", BUILD).replace("{{PRECACHE}}", json.dumps(pre, indent=2))
(OUT / "sw.js").write_text(sw, encoding="utf-8")

total = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
cached = sum((OUT / u[2:]).stat().st_size if not u.endswith("/") else (OUT / u[2:] / "index.html").stat().st_size for u in pre if u != "./") + (OUT / "index.html").stat().st_size
print(f"\nรุ่น {BUILD}  สร้างเสร็จ: {len(pages)} หน้า -> {OUT.name}/  รวม {total // 1024} KB  แคชออฟไลน์ {cached // 1024} KB ({len(pre)} ไฟล์)")
