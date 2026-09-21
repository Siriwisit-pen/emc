"""ตรวจแอปที่เผยแพร่จริง (https) ว่าติดตั้งและใช้ออฟไลน์ได้

    python tools/tests/live.py https://siriwisit-pen.github.io/emc/
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://siriwisit-pen.github.io/emc/").rstrip("/") + "/"
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


with Chrome() as c:
    c.phone()
    c.goto(BASE, settle=4.0)
    info = c.js(
        "({title: document.title, rows: document.querySelectorAll('.row').length,"
        " manifest: document.querySelector('link[rel=manifest]').href,"
        " startup: document.querySelectorAll('link[rel=apple-touch-startup-image]').length,"
        " icon: document.querySelector('link[rel=apple-touch-icon]').href,"
        " standalone: document.querySelector('meta[name=apple-mobile-web-app-capable]').content,"
        " statusBar: document.querySelector('meta[name=apple-mobile-web-app-status-bar-style]').content,"
        " viewport: document.querySelector('meta[name=viewport]').content})"
    )
    check("หน้าคลังโหลดได้ พร้อม 5 แถว", info["rows"] == 5, json.dumps(info, ensure_ascii=False))
    man = c.js("fetch(document.querySelector('link[rel=manifest]').href).then(r => r.json().then(j => ({ok: r.ok, type: r.headers.get('content-type'), display: j.display, start: j.start_url, scope: j.scope, icons: j.icons.length})))", wait=True)
    check("manifest ใช้งานได้ (standalone, 3 ไอคอน)", man["ok"] and man["display"] == "standalone" and man["icons"] == 3, json.dumps(man))
    assets = c.js(
        "Promise.all(['icons/apple-touch-icon.png', 'icons/icon-192.png', 'icons/icon-512.png', 'splash/splash-1284x2778-light.png', 'splash/splash-1284x2778-dark.png', 'fonts/ibm-plex-sans-thai-looped-thai-400.woff2', 'sw.js']"
        ".map(p => fetch(p).then(r => p + ':' + r.status)))",
        wait=True,
    )
    check("ไอคอน ภาพตอนเปิดแอป ฟอนต์ และ sw.js ดาวน์โหลดได้", all(a.endswith(":200") for a in assets), " ".join(assets))
    reg = c.js("(async () => { const r = await navigator.serviceWorker.getRegistration(); return r ? {scope: r.scope, active: !!r.active} : null; })()", wait=True)
    check("service worker ทำงาน ขอบเขตถูกต้อง", reg and reg["active"] and reg["scope"] == BASE, json.dumps(reg))
    caches = c.js("(async () => { const ks = await caches.keys(); const out = {}; for (const k of ks) out[k] = (await (await caches.open(k)).keys()).length; return out; })()", wait=True)
    check("แคชครบทุกไฟล์ (37)", len(caches) == 1 and list(caches.values())[0] == 37, json.dumps(caches))

    c.goto(BASE, settle=1.0)
    c.offline(True)
    for path in ["", "p/emi-explainer/", "p/emi-emc-study-guide/", "p/cm-noise-field-guide/", "p/si-sic-gan/", "p/thesis-topic/"]:
        c.goto(BASE + path, settle=1.8)
        r = c.js("({title: document.title, fonts: [...document.fonts].filter(f => f.status === 'loaded').length, h: document.documentElement.scrollHeight, bar: !!document.querySelector('.emc-bar') || !!document.querySelector('.lib-wrap')})")
        check(f"ออฟไลน์: เปิด /{path or ''} ได้ พร้อมฟอนต์", bool(r["title"]) and r["fonts"] > 3 and r["h"] > 500 and r["bar"], json.dumps(r, ensure_ascii=False))
    c.offline(False)

print(f"\n{sum(results)}/{len(results)} ผ่าน")
sys.exit(0 if all(results) else 1)
