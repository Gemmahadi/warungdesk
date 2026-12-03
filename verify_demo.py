#!/usr/bin/env python3
"""Verifikasi demo WarungDesk via Playwright: buka file://, klik contoh,
cek triase + draf + sitasi tampil, tangkap screenshot, laporkan console error."""
import sys
from pathlib import Path

sys.path.insert(0, "/home/hatch/.local/lib/python3.12/site-packages")
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
DEMO = (ROOT / "demo" / "index.html").as_uri()
SHOTS = ROOT / "screenshots"

errors = []


def main():
    SHOTS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--allow-file-access-from-files"])
        page = b.new_page(viewport={"width": 1280, "height": 900})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(DEMO)
        page.wait_for_function("document.title === 'WARUNGDESK_DEMO_OK'", timeout=30000)
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOTS / "01-cover.png"))
        # klik contoh bug_kasir
        page.click("button[data-example='bug_kasir']")
        page.wait_for_selector("#result", state="visible")
        page.wait_for_timeout(400)
        cat = page.inner_text("#r-category")
        prio = page.inner_text("#r-priority")
        conf = page.inner_text("#r-confidence")
        draft = page.inner_text("#draft-text")
        cites = page.inner_text("#citations")
        print("kategori:", cat, "| prioritas:", prio, "| confidence:", conf)
        print("draf (awal):", draft[:160].replace("\n", " "))
        print("sitasi:", cites[:200].replace("\n", " | "))
        assert "Bug Kasir" in cat, "kategori salah: %s" % cat
        assert "Rp 50.000" in draft, "slot nominal hilang dari draf"
        assert "KB-" in cites, "sitasi KB tidak tampil"
        assert "DRAF" in draft, "penanda DRAF hilang"
        page.screenshot(path=str(SHOTS / "02-triage-bug-kasir.png"))
        # antrean persetujuan
        page.click("#queue-btn")
        page.wait_for_timeout(300)
        assert page.inner_text("#outbox-count") == "1"
        # contoh lain: pengiriman
        page.click("button[data-example='pengiriman']")
        page.wait_for_timeout(400)
        assert "Pengiriman" in page.inner_text("#r-category")
        assert "ORD-4521" in page.inner_text("#draft-text")
        page.screenshot(path=str(SHOTS / "03-triage-pengiriman.png"))
        # scroll ke metrik lalu screenshot panel metrik
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(300)
        page.screenshot(path=str(SHOTS / "04-metrics.png"))
        b.close()
    print("console errors:", len(errors))
    for e in errors:
        print("  ERROR:", e)
    assert not errors, "ada console error!"
    print("DEMO OK — 0 console error, screenshot tersimpan di", SHOTS)


if __name__ == "__main__":
    main()
