"""ทดสอบพฤติกรรมของแอป: ตั้งค่า จำตำแหน่งที่อ่านค้าง สารบัญ ปุ่มกลับ ออฟไลน์

    python tools/tests/behavior.py
พิมพ์ PASS/FAIL ทีละข้อ
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cdp import Chrome  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
BASE = os.environ.get("EMC_BASE", "http://127.0.0.1:8767/")  # ชุดสาธารณะทดสอบด้วย EMC_BASE=http://127.0.0.1:8768/
OUT = Path(__file__).resolve().parents[2] / "shots"
OUT.mkdir(exist_ok=True)
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if detail else ""))


with Chrome() as c:
    c.phone()
    c.goto(BASE)
    c.js("localStorage.clear()")
    # หน้าสุดท้ายในคลัง: ชุดสาธารณะคือ thesis-topic ชุดส่วนตัวเป็นหน้าอื่น ทดสอบจึงอ่านจากหน้าคลังจริง
    PAGE = c.js("[...document.querySelectorAll('.row')].pop().getAttribute('data-slug')")
    PAGE_T = c.js("[...document.querySelectorAll('.row')].pop().querySelector('.row-t').textContent.trim()")

    # ---------- 1. การตั้งค่า ----------
    c.goto(BASE + "p/thesis-topic/", settle=1.5)
    root_px0 = c.js("parseFloat(getComputedStyle(document.documentElement).fontSize)")
    c.js("EMC_COMMON.setSettings({size: 3, font: 'sans', theme: 'dark'})")
    c.sleep(0.6)
    st = c.js(
        "({theme: document.documentElement.getAttribute('data-theme'),"
        " font: document.documentElement.getAttribute('data-emc-font'),"
        " rootPx: parseFloat(getComputedStyle(document.documentElement).fontSize),"
        " proseFam: getComputedStyle([...document.querySelectorAll('p')].sort((a, b) => b.textContent.length - a.textContent.length)[0]).fontFamily.split(',')[0],"
        " bg: getComputedStyle(document.body).backgroundColor})"
    )
    check("ตั้งค่า: ธีมมืดถูกใส่", st["theme"] == "dark", st["bg"])
    check("ตั้งค่า: ฟอนต์ไม่มีหัว", st["font"] == "sans" and "EMC Sans" in st["proseFam"], st["proseFam"])
    check("ตั้งค่า: ขนาดใหญ่มาก = 1.25 เท่า", abs(st["rootPx"] / root_px0 - 1.25) < 0.01, f"{root_px0}->{st['rootPx']}")
    saved = c.js("JSON.parse(localStorage.getItem('emc:settings'))")
    check("ตั้งค่า: บันทึกลงเครื่อง", saved == {"theme": "dark", "size": 3, "font": "sans"}, json.dumps(saved))
    c.shot(OUT / "b-settings-applied.png")
    c.goto(BASE + "p/thesis-topic/", settle=1.2)
    st2 = c.js("({theme: document.documentElement.getAttribute('data-theme'), font: document.documentElement.getAttribute('data-emc-font')})")
    check("ตั้งค่า: จำได้หลังโหลดหน้าใหม่", st2["theme"] == "dark" and st2["font"] == "sans")
    c.js("EMC_COMMON.setSettings({size: 1, font: 'looped', theme: 'auto'})")

    # ---------- 2. จำตำแหน่งที่อ่านค้าง ----------
    c.goto(BASE + f"p/{PAGE}/", settle=1.5)
    c.js("window.scrollTo(0, Math.round(0.4 * (document.documentElement.scrollHeight - window.innerHeight)))")
    c.sleep(1.6)
    rec = c.js(f"JSON.parse(localStorage.getItem('emc:pos:{PAGE}'))")
    check("ตำแหน่ง: บันทึกความคืบหน้า", rec and 0.1 < rec["p"] < 0.6 and rec["ch"], json.dumps(rec, ensure_ascii=False))
    check("ตำแหน่ง: บันทึกหน้าล่าสุด", c.js("JSON.parse(localStorage.getItem('emc:last'))") == PAGE)
    y_before = c.js("window.pageYOffset")
    c.goto(BASE + f"p/{PAGE}/", settle=2.6)
    y_after = c.js("window.pageYOffset")
    check("ตำแหน่ง: กลับมาที่เดิมหลังโหลดใหม่", abs(y_after - y_before) < 40, f"{y_before} -> {y_after}")
    toast = c.js("(document.querySelector('.emc-toast') || {}).textContent || ''")
    check("ตำแหน่ง: มีป้ายแจ้งพร้อมปุ่มเริ่มใหม่", "กลับมาที่ตำแหน่งเดิม" in toast and "เริ่มใหม่" in toast, toast)

    # ---------- 3. การ์ดอ่านต่อในหน้าคลัง ----------
    c.goto(BASE, settle=1.2)
    cont = c.js(
        "({hidden: document.getElementById('continue').hidden, k: document.querySelector('.cont-k').textContent,"
        " t: document.querySelector('.cont-t').textContent, c: document.querySelector('.cont-c').textContent,"
        " m: document.querySelector('.cont-m').textContent, href: document.getElementById('continue').getAttribute('href')})"
    )
    check("คลัง: การ์ดอ่านต่อขึ้นถูกหน้า", not cont["hidden"] and cont["k"] == "อ่านต่อ" and PAGE_T in cont["t"] and cont["href"] == f"p/{PAGE}/", json.dumps(cont, ensure_ascii=False))
    check("คลัง: บอกบทและเวลาที่เหลือ", "บทที่" in cont["c"] and "เหลือราว" in cont["m"], cont["c"] + " | " + cont["m"])
    ring = c.js(f"(() => {{ const r = document.querySelector('.row[data-slug={PAGE}]'); return {{prog: r.classList.contains('is-progress'), dash: r.querySelector('.fg').style.strokeDasharray}}; }})()")
    check("คลัง: วงแหวนความคืบหน้าของแถวนั้น", ring["prog"] and not ring["dash"].startswith("0 "), json.dumps(ring))
    c.shot(OUT / "b-library-continue.png")

    # ---------- 4. อ่านจบ ----------
    c.goto(BASE + f"p/{PAGE}/", settle=2.2)
    c.js("window.scrollTo(0, document.documentElement.scrollHeight)")
    c.sleep(1.6)
    check("อ่านจบ: ทำเครื่องหมายว่าอ่านแล้ว", c.js(f"JSON.parse(localStorage.getItem('emc:read:{PAGE}'))") == 1)
    c.shot(OUT / "b-end-card.png")
    end = c.js("({k: document.querySelector('.emc-end-k').textContent, next: !!document.querySelector('.emc-next'), lib: document.querySelector('.emc-lib').getAttribute('href')})")
    check("อ่านจบ: หน้าสุดท้ายไม่มีการ์ดถัดไป มีลิงก์กลับคลัง", end["next"] is False and end["lib"] == "../../" and "ครบ" in end["k"], json.dumps(end, ensure_ascii=False))
    c.goto(BASE, settle=1.2)
    check("อ่านจบ: หน้าคลังขึ้นเครื่องหมายถูก", c.js(f"document.querySelector('.row[data-slug={PAGE}]').classList.contains('is-read')"))

    # ---------- 5. สารบัญ ----------
    c.js("localStorage.clear()")
    c.goto(BASE + "p/emi-emc-study-guide/", settle=3)
    c.js("document.querySelector('.emc-toc-btn').click()")
    c.sleep(0.9)
    n_items = c.js("document.querySelectorAll('.emc-tocitem').length")
    check("สารบัญ: มีครบ 13 บท", n_items == 13, str(n_items))
    c.js("document.querySelectorAll('.emc-tocitem')[6].click()")
    c.sleep(2.0)
    pos = c.js(
        "(() => { const h = document.querySelectorAll('h2[id^=emc-h]')[6]; const r = h.getBoundingClientRect();"
        " return {top: Math.round(r.top), sheetOpen: !!document.querySelector('.emc-sheet.on'), title: h.textContent.trim().slice(0, 30)}; })()"
    )
    check("สารบัญ: กดแล้วเลื่อนไปบทที่ 7 และปิดแผ่น", 40 < pos["top"] < 200 and not pos["sheetOpen"], json.dumps(pos, ensure_ascii=False))
    c.shot(OUT / "b-toc-jump.png")

    # ---------- 6. ปุ่มกลับ ----------
    c.goto(BASE, settle=1.2)
    c.js("document.querySelector('.row[data-slug=si-sic-gan] a').click()")
    c.sleep(2.0)
    check("ปุ่มกลับ: เข้าหน้าบทความจากคลังได้", "/p/si-sic-gan/" in c.js("location.pathname"))
    c.js("document.querySelector('.emc-back').click()")
    c.sleep(1.5)
    check("ปุ่มกลับ: กลับหน้าคลัง", c.js("location.pathname") == "/", c.js("location.pathname"))

    # ---------- 6b. ค้นหาในเนื้อหาทุกหน้า ----------
    c.js("localStorage.clear()")
    c.goto(BASE, settle=1.2)
    c.js("(() => { const q = document.getElementById('q'); q.value = 'dv/dt'; q.dispatchEvent(new Event('input', {bubbles: true})); })()")
    c.sleep(2.2)
    hits = c.js("({hidden: document.getElementById('hits').hidden, groups: document.querySelectorAll('.hit-grp').length, marks: document.querySelectorAll('.hit-s mark').length, href: (document.querySelector('a.hit') || {}).href || ''})")
    check("ค้นหา: พบในเนื้อหาหลายหน้าและขีดคำที่ตรง", not hits["hidden"] and hits["groups"] >= 2 and hits["marks"] >= 2, json.dumps(hits, ensure_ascii=False))
    c.js("(() => { const q = document.getElementById('q'); q.value = 'zzqxjv'; q.dispatchEvent(new Event('input', {bubbles: true})); })()")
    c.sleep(1.0)
    check("ค้นหา: คำที่ไม่มีอยู่ซ่อนผลและขึ้นข้อความว่าไม่พบ", c.js("document.getElementById('hits').hidden && document.getElementById('empty').classList.contains('show')"))
    c.js("(() => { const q = document.getElementById('q'); q.value = 'dv/dt'; q.dispatchEvent(new Event('input', {bubbles: true})); })()")
    c.sleep(1.2)
    c.js("document.querySelector('a.hit').click()")
    c.sleep(3.0)
    jump = c.js("({search: location.search, hit: !!document.querySelector('.emc-hit'), y: Math.round(window.pageYOffset), toast: (document.querySelector('.emc-toast') || {}).textContent || ''})")
    check("ค้นหา: กดผลแล้วเปิดหน้าที่ถูกและเลื่อนไปยังตำแหน่งพร้อมกรอบเน้น", "q=" in jump["search"] and jump["hit"] and jump["y"] > 0 and "พบ" in jump["toast"], json.dumps(jump, ensure_ascii=False))
    c.shot(OUT / "b-search-jump.png")

    # ---------- 7. ออฟไลน์ ----------
    c.goto(BASE, settle=3.5)
    caches = c.js(
        "(async () => { const ks = await caches.keys(); const out = {}; for (const k of ks) out[k] = (await (await caches.open(k)).keys()).length; return out; })()",
        wait=True,
    )
    reg = c.js("(async () => { const r = await navigator.serviceWorker.getRegistration(); return r ? {scope: r.scope, active: !!r.active} : null; })()", wait=True)
    check("ออฟไลน์: service worker ทำงาน", reg and reg["active"], json.dumps(reg))
    n_pre = c.js("fetch('sw.js').then(r => r.text()).then(s => JSON.parse(s.match(/const PRECACHE = (\\[[\\s\\S]*?\\]);/)[1]).length)", wait=True)
    check(f"ออฟไลน์: แคชครบทุกไฟล์ ({n_pre})", len(caches) == 1 and list(caches.values())[0] == n_pre, json.dumps(caches))
    c.goto(BASE, settle=1.0)
    c.offline(True)
    for path in ["", f"p/{PAGE}/", "p/emi-emc-study-guide/", "p/emi-explainer/"]:
        c.goto(BASE + path, settle=1.6)
        info = c.js("({title: document.title, fonts: [...document.fonts].filter(f => f.status === 'loaded').length, h: document.documentElement.scrollHeight})")
        check(f"ออฟไลน์: เปิด /{path} ได้ พร้อมฟอนต์", bool(info["title"]) and info["fonts"] > 3 and info["h"] > 500, json.dumps(info, ensure_ascii=False))
    c.offline(False)

print(f"\n{sum(results)}/{len(results)} ผ่าน")
sys.exit(0 if all(results) else 1)
