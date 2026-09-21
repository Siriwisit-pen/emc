#!/usr/bin/env python3
"""ตัวควบคุม Chrome ขนาดเล็ก (Chrome DevTools Protocol) ใช้ Python มาตรฐานล้วน

ใช้ทดสอบแอปบนจอขนาด iPhone: จำลองขนาดจอ ขอบจอ (safe area) ธีมมืด โหมดออฟไลน์
แตะ เลื่อน และถ่ายภาพหน้าจอ ไม่ต้องติดตั้งอะไรเพิ่ม (ใช้ Chrome หรือ Edge ที่มีอยู่)

    from cdp import Chrome
    with Chrome() as c:
        c.phone()                       # 428x926 @2x เหมือน iPhone 13 Pro Max
        c.goto("http://127.0.0.1:8767/")
        c.shot("out.png")
"""
import base64
import http.client
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
from pathlib import Path

CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
IPHONE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)


class WS:
    """WebSocket ไคลเอนต์แบบเรียบง่ายพอสำหรับ CDP"""

    def __init__(self, host, port, path):
        self.s = socket.create_connection((host, port), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.s.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.s.recv(4096)
        head, self.rest = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("websocket handshake failed: " + head.decode(errors="replace"))

    def _read(self, n):
        while len(self.rest) < n:
            chunk = self.s.recv(1 << 20)
            if not chunk:
                raise ConnectionError("socket closed")
            self.rest += chunk
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def send(self, text):
        data = text.encode()
        head = bytearray([0x81])
        n = len(data)
        if n < 126:
            head.append(0x80 | n)
        elif n < 65536:
            head.append(0x80 | 126)
            head += struct.pack(">H", n)
        else:
            head.append(0x80 | 127)
            head += struct.pack(">Q", n)
        mask = os.urandom(4)
        head += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.s.sendall(bytes(head) + masked)

    def recv(self):
        msg = b""
        while True:
            b1, b2 = self._read(2)
            fin, op = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            payload = self._read(n)
            if op == 0x9:  # ping
                self.s.sendall(bytes([0x8A, 0x80]) + b"\0\0\0\0")
                continue
            if op == 0x8:
                raise ConnectionError("closed by browser")
            msg += payload
            if fin:
                return msg.decode()


class Chrome:
    def __init__(self, port=9333, headless=True):
        exe = next((p for p in CANDIDATES if Path(p).exists()), None)
        if not exe:
            raise SystemExit("ไม่พบ Chrome หรือ Edge")
        self.tmp = tempfile.mkdtemp(prefix="emc-cdp-")
        args = [exe, f"--remote-debugging-port={port}", f"--user-data-dir={self.tmp}", "--no-first-run",
                "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "about:blank"]
        if headless:
            args.insert(1, "--headless=new")
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.port, self.next_id, self.events = port, 0, []
        target = None
        for _ in range(80):
            try:
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                c.request("GET", "/json/list")
                pages = [t for t in json.loads(c.getresponse().read()) if t.get("type") == "page"]
                if pages:
                    target = pages[0]
                    break
            except Exception:
                pass
            time.sleep(0.25)
        if not target:
            raise SystemExit("เปิด Chrome ไม่สำเร็จ")
        path = target["webSocketDebuggerUrl"].split(f":{port}", 1)[1]
        self.ws = WS("127.0.0.1", port, path)
        for m in ["Page.enable", "Runtime.enable", "Network.enable"]:
            self.call(m)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def close(self):
        try:
            self.call("Browser.close")
        except Exception:
            pass
        try:
            self.proc.terminate()
        except Exception:
            pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, method, **params):
        self.next_id += 1
        i = self.next_id
        self.ws.send(json.dumps({"id": i, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == i:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})
            if "method" in msg:
                self.events.append(msg)

    def wait_event(self, name, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            for i, e in enumerate(self.events):
                if e["method"] == name:
                    return self.events.pop(i)
            self.ws.s.settimeout(0.5)
            try:
                msg = json.loads(self.ws.recv())
                if "method" in msg:
                    self.events.append(msg)
            except socket.timeout:
                pass
            finally:
                self.ws.s.settimeout(30)
        return None

    # ---- การตั้งค่าอุปกรณ์ ----
    def phone(self, width=428, height=926, scale=2, dark=False, insets=(47, 34), ua=True):
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=True)
        self.call("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        if ua:
            self.call("Emulation.setUserAgentOverride", userAgent=IPHONE_UA, platform="iPhone")
        self.scheme("dark" if dark else "light")
        if insets:
            try:
                self.call("Emulation.setSafeAreaInsetsOverride", insets={"top": insets[0], "bottom": insets[1], "left": 0, "right": 0})
            except RuntimeError:
                pass

    def scheme(self, value):
        self.call("Emulation.setEmulatedMedia", media="", features=[{"name": "prefers-color-scheme", "value": value}])

    def offline(self, flag=True):
        self.call("Network.emulateNetworkConditions", offline=flag, latency=0, downloadThroughput=-1, uploadThroughput=-1)

    # ---- การใช้งานหน้าเว็บ ----
    def goto(self, url, settle=1.2):
        self.events = []
        self.call("Page.navigate", url=url)
        self.wait_event("Page.loadEventFired", 30)
        time.sleep(settle)

    def js(self, expr, wait=False):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=wait)
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            raise RuntimeError("JS error: " + (d.get("exception", {}).get("description") or d.get("text", "")))
        return r["result"].get("value")

    def sleep(self, s):
        time.sleep(s)

    def shot(self, path, full=False):
        r = self.call("Page.captureScreenshot", format="png", captureBeyondViewport=full)
        Path(path).write_bytes(base64.b64decode(r["data"]))
        return path

    def tap(self, x, y):
        for t, pts in (("touchStart", [{"x": x, "y": y}]), ("touchEnd", [])):
            self.call("Input.dispatchTouchEvent", type=t, touchPoints=pts)
        time.sleep(0.25)
