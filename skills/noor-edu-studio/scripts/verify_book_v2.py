"""Parameterized Playwright E2E verifier for Arabic Papermorph v2.0 books (Noor Edu Studio).

Verifies:
1. Desktop (1600x960): zero page/console errors, study sheet button + 4 tabs + Escape close,
   interactive lab readout update + reset (when a `lab` beat exists), and dual voice toggle.
2. Mobile Portrait (390x844): Cover & Contents have no horizontal overflow, portrait mobile
   native bottom lab dock (.lab-card-mobile) renders and updates readout, study modal opens.
3. Mobile Landscape (844x390): lab beat renders cleanly inside .lab-card with zero errors.
4. Offline file:// audio playback (when --site-dir is passed): confirms AudioContext is disabled
   to prevent CORS muting, audio progresses, and switching voices works without errors.

Run with:
  uv run --with playwright python verify_book_v2.py --base-url http://127.0.0.1:8765/<slug>
"""
import argparse
import os
import pathlib
import sys
from playwright.sync_api import sync_playwright


def wait_ready(page):
    page.wait_for_function(
        "() => typeof BEATS !== 'undefined' && BEATS.length > 0",
        timeout=15000,
    )
    page.wait_for_timeout(400)


def check_errs(label, pe, ce):
    if pe:
        raise AssertionError(f"[{label}] page errors: {pe}")
    bad = [e for e in ce if "favicon" not in e.lower()]
    if bad:
        raise AssertionError(f"[{label}] console errors: {bad}")


def resolve_chapters(args):
    if args.chapters:
        return [c.strip() for c in args.chapters.split(",") if c.strip()]
    if args.site_dir:
        sdir = pathlib.Path(args.site_dir)
        found = sorted(
            p.name for p in sdir.iterdir()
            if p.is_dir() and p.name.startswith("ch") and (p / "index.html").exists()
        )
        if found:
            return found
    return ["ch01"]


def main():
    ap = argparse.ArgumentParser(description="Verify Arabic Papermorph v2.0 desktop, mobile & voice behavior")
    ap.add_argument("--base-url", required=True, help="Book base HTTP URL, e.g. http://127.0.0.1:8765/science-prep2-t1")
    ap.add_argument("--chapters", default="", help="Comma-separated chapters, e.g. ch01,ch06")
    ap.add_argument("--site-dir", default="", help="Local site/<slug> path for chapter auto-detect and file:// audio test")
    ap.add_argument("--out-dir", default="", help="Optional directory to save verification screenshots")
    ap.add_argument("--voice-langs", default="ar,ar-m", help="Expected two voice language codes (default: ar,ar-m)")
    ap.add_argument("--chrome", default="", help="Optional Chrome/Chromium executable path")
    args = ap.parse_args()

    base = args.base_url.rstrip("/")
    chapters = resolve_chapters(args)
    voice_pair = {v.strip() for v in args.voice_langs.split(",") if v.strip()}
    chrome = args.chrome or os.environ.get("CHROME") or ""
    out_dir = pathlib.Path(args.out_dir) if args.out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    first_lab_ch = None

    with sync_playwright() as p:
        launch_kw = {
            "headless": True,
            "args": ["--autoplay-policy=no-user-gesture-required"],
        }
        if chrome and pathlib.Path(chrome).exists():
            launch_kw["executable_path"] = chrome
        browser = p.chromium.launch(**launch_kw)

        # ---- 1) Desktop (1600x960) ----
        ctx = browser.new_context(viewport={"width": 1600, "height": 960})
        for ch in chapters:
            page = ctx.new_page()
            pe, ce = [], []
            page.on("pageerror", lambda e, pe=pe: pe.append(str(e)))
            page.on("console", lambda m, ce=ce: ce.append(m.text) if m.type == "error" else None)

            page.goto(f"{base}/{ch}/", wait_until="networkidle")
            wait_ready(page)
            if page.locator("#cover").is_visible():
                page.evaluate("() => { if (typeof hideCover === 'function') hideCover(); }")
                page.wait_for_timeout(150)

            # Study cheat sheet modal (4 tabs)
            study_btn = page.locator("#bar .study-btn")
            assert study_btn.count() == 1, f"{ch}: missing #bar .study-btn"
            study_btn.click()
            page.wait_for_selector(".study-modal", timeout=5000)
            for tab in ["terms", "laws", "comparisons", "why"]:
                page.locator(f'.study-tab[data-tab="{tab}"]').click()
                page.wait_for_timeout(80)
                assert len(page.locator(".study-modal-body").inner_text().strip()) > 10, f"{ch}: empty tab {tab}"
            page.keyboard.press("Escape")
            page.wait_for_timeout(120)
            assert page.locator(".study-modal").count() == 0, f"{ch}: study modal did not close on Escape"

            # Interactive lab beat (if present)
            li = page.evaluate("() => BEATS.findIndex(b => b.id === 'lab')")
            if li >= 0:
                if first_lab_ch is None:
                    first_lab_ch = ch
                page.evaluate(f"() => {{ seek({li}, false); evalTo(Infinity); }}")
                page.wait_for_selector(".lab-card", timeout=5000)
                ro0 = page.locator(".lab-readout").inner_text().strip()
                pills = page.locator(".lab-card .lab-pill:not(.is-active)")
                if pills.count() > 0:
                    pills.first.click()
                    page.wait_for_timeout(120)
                sliders = page.locator(".lab-card input.lab-range")
                if sliders.count() > 0:
                    s0 = sliders.first
                    mx = float(s0.get_attribute("max") or 100)
                    mn = float(s0.get_attribute("min") or 0)
                    s0.fill(str(int(mn + (mx - mn) * 0.75)))
                    s0.dispatch_event("input")
                    page.wait_for_timeout(120)
                ro1 = page.locator(".lab-readout").inner_text().strip()
                assert ro1 != ro0, f"{ch}: lab readout did not change ({ro0!r})"
                if out_dir:
                    page.screenshot(path=str(out_dir / f"desktop_{ch}_lab.png"))
                page.locator(".lab-reset").click()
                page.wait_for_timeout(120)
                assert page.locator(".lab-readout").inner_text().strip() == ro0, f"{ch}: lab reset failed"

            # Dual voice toggle
            if len(voice_pair) >= 2:
                vb = page.locator("#bar .voice-btn")
                assert vb.count() == 1, f"{ch}: missing #bar .voice-btn"
                vb.click()
                page.wait_for_timeout(200)
                l1 = page.evaluate("() => CHAPTER.language")
                vb.click()
                page.wait_for_timeout(200)
                l2 = page.evaluate("() => CHAPTER.language")
                assert {l1, l2} == voice_pair, f"{ch}: voice toggle mismatch got {{{l1}, {l2}}}, expected {voice_pair}"

            check_errs(f"Desktop {ch}", pe, ce)
            print(f"OK Desktop {ch}")
            page.close()
        ctx.close()

        # ---- 2) Mobile Portrait (390x844) ----
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        mp = mctx.new_page()
        pe, ce = [], []
        mp.on("pageerror", lambda e: pe.append(str(e)))
        mp.on("console", lambda m: ce.append(m.text) if m.type == "error" else None)

        mp.goto(f"{base}/", wait_until="networkidle")
        mp.wait_for_timeout(450)
        ov = mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert ov <= 2, f"mobile cover horizontal overflow: {ov}px"
        if out_dir:
            mp.screenshot(path=str(out_dir / "mobile_cover.png"))

        mp.goto(f"{base}/#contents", wait_until="networkidle")
        mp.wait_for_timeout(500)
        ov = mp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        assert ov <= 2, f"mobile contents horizontal overflow: {ov}px"
        if out_dir:
            mp.screenshot(path=str(out_dir / "mobile_contents.png"))

        target_ch = first_lab_ch or chapters[0]
        mp.goto(f"{base}/{target_ch}/", wait_until="networkidle")
        wait_ready(mp)
        mp.evaluate("() => { if (typeof hideCover === 'function') hideCover(); }")
        if first_lab_ch:
            li = mp.evaluate("() => BEATS.findIndex(b => b.id === 'lab')")
            mp.evaluate(f"() => {{ seek({li}, false); evalTo(Infinity); }}")
            mp.wait_for_selector(".lab-card-mobile", timeout=5000)
            mp.wait_for_timeout(200)
            r0 = mp.locator(".lab-card-mobile .lab-readout").inner_text()
            pills = mp.locator(".lab-card-mobile .lab-pill:not(.is-active)")
            if pills.count() > 0:
                pills.first.click()
                mp.wait_for_timeout(150)
                r1 = mp.locator(".lab-card-mobile .lab-readout").inner_text()
                assert r1 != r0, f"mobile lab dock pill did not update readout on {target_ch}"
            if out_dir:
                mp.screenshot(path=str(out_dir / f"mobile_{target_ch}_lab.png"))

        # Cheat sheet bottom sheet
        mp.evaluate("() => (window.BOOK_STUDY || window.SCI_STUDY).openSheet('terms')")
        mp.wait_for_selector(".study-modal", timeout=5000)
        mp.wait_for_timeout(200)
        if out_dir:
            mp.screenshot(path=str(out_dir / "mobile_study_sheet.png"))
        mp.keyboard.press("Escape")
        mp.wait_for_timeout(120)

        check_errs("Mobile Portrait", pe, ce)
        print("OK Mobile Portrait (390x844)")
        mctx.close()

        # ---- 3) Mobile Landscape (844x390) ----
        lctx = browser.new_context(viewport={"width": 844, "height": 390}, has_touch=True, is_mobile=True)
        lp = lctx.new_page()
        pe, ce = [], []
        lp.on("pageerror", lambda e: pe.append(str(e)))
        lp.on("console", lambda m: ce.append(m.text) if m.type == "error" else None)
        lp.goto(f"{base}/{target_ch}/", wait_until="networkidle")
        wait_ready(lp)
        lp.evaluate("() => { if (typeof hideCover === 'function') hideCover(); }")
        if first_lab_ch:
            li = lp.evaluate("() => BEATS.findIndex(b => b.id === 'lab')")
            lp.evaluate(f"() => {{ seek({li}, false); evalTo(Infinity); }}")
            lp.wait_for_selector(".lab-card", timeout=5000)
            lp.wait_for_timeout(200)
            if out_dir:
                lp.screenshot(path=str(out_dir / f"mobile_landscape_{target_ch}.png"))
        check_errs("Mobile Landscape", pe, ce)
        print("OK Mobile Landscape (844x390)")
        lctx.close()

        # ---- 4) Offline file:// audio CORS check (optional) ----
        if args.site_dir:
            ch0_file = pathlib.Path(args.site_dir).resolve() / chapters[0] / "index.html"
            if ch0_file.exists():
                fctx = browser.new_context(viewport={"width": 1440, "height": 900})
                fp = fctx.new_page()
                fpe, fce = [], []
                fp.on("pageerror", lambda e: fpe.append(str(e)))
                fp.on("console", lambda m: ("outputs zeroes" in m.text or m.type == "error") and fce.append(m.text))

                first_lang = sorted(voice_pair)[0] if voice_pair else "ar"
                uri = ch0_file.as_uri() + f"?voice={first_lang}"
                fp.goto(uri)
                fp.wait_for_timeout(700)
                fp.click(".cover")
                fp.wait_for_timeout(1600)
                st = fp.evaluate(
                    """() => ({
                        lang: CHAPTER.language,
                        paused: P.audio?.paused,
                        ct: P.audio?.currentTime || 0,
                        vol: P.audio?.volume,
                        muted: P.audio?.muted,
                        vctx: (typeof SND !== 'undefined' && SND.vctx) ? SND.vctx.state : null,
                    })"""
                )
                assert st["vctx"] is None, f"file:// AudioContext must be disabled, got: {st}"
                assert st["paused"] is False and st["ct"] > 0.2 and not st["muted"], f"file:// audio did not play: {st}"

                if len(voice_pair) >= 2:
                    fp.click("#bar .voice-btn")
                    fp.wait_for_timeout(1600)
                    st2 = fp.evaluate(
                        """() => ({
                            lang: CHAPTER.language,
                            paused: P.audio?.paused,
                            ct: P.audio?.currentTime || 0,
                            muted: P.audio?.muted,
                        })"""
                    )
                    assert st2["lang"] != st["lang"], f"file:// voice toggle did not change language: {st2}"
                    assert st2["paused"] is False and st2["ct"] > 0.2 and not st2["muted"], f"file:// switched audio did not play: {st2}"

                check_errs(f"file:// {chapters[0]}", fpe, fce)
                print(f"OK Offline file:// audio ({chapters[0]})")
                fctx.close()
            else:
                print(f"WARN: skipped file:// test, missing {ch0_file}")

        # ---- 5) Interactive Mind Maps check (when mindmaps/ exists) ----
        has_mindmaps = bool(args.site_dir and (pathlib.Path(args.site_dir) / "mindmaps" / "index.html").exists())
        if has_mindmaps:
            mm_ctx = browser.new_context(viewport={"width": 1600, "height": 960})
            mmp = mm_ctx.new_page()
            pe, ce = [], []
            mmp.on("pageerror", lambda e: pe.append(str(e)))
            mmp.on("console", lambda m: ce.append(m.text) if m.type == "error" else None)
            mmp.goto(f"{base}/mindmaps/", wait_until="networkidle")
            mmp.wait_for_selector("#mmSvg .mm-node", timeout=5000)
            assert mmp.locator("#mmSvg .mm-node").count() > 5, "mindmaps: too few SVG nodes rendered"
            unit_tabs = mmp.locator('.mm-tab[data-tab^="unit-"]')
            assert unit_tabs.count() >= 1, "mindmaps: missing unit tabs"
            unit_tabs.first.click()
            mmp.wait_for_timeout(150)
            assert mmp.locator("#mmSvg .mm-node").count() > 5, "mindmaps: unit map failed to render"
            mmp.locator("#mmRecallBtn").click()
            mmp.wait_for_timeout(120)
            assert mmp.locator("#mmRecallBadge").is_visible(), "mindmaps: recall badge did not appear"
            mmp.locator('.mm-btn.is-view[data-view="tree"]').click()
            mmp.wait_for_selector("#mmOutline .mm-out-unit", timeout=5000)
            check_errs("MindMaps Desktop", pe, ce)
            mm_ctx.close()

            mm_mctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            mmmp = mm_mctx.new_page()
            pe, ce = [], []
            mmmp.on("pageerror", lambda e: pe.append(str(e)))
            mmmp.on("console", lambda m: ce.append(m.text) if m.type == "error" else None)
            mmmp.goto(f"{base}/mindmaps/", wait_until="networkidle")
            mmmp.wait_for_selector("#mmOutline .mm-out-unit", timeout=5000)
            mmmp.wait_for_timeout(150)
            ov = mmmp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert ov <= 2, f"mindmaps mobile tree horizontal overflow: {ov}px"
            mmmp.locator('.mm-btn.is-view[data-view="map"]').click()
            mmmp.wait_for_selector("#mmSvg .mm-node", timeout=5000)
            mmmp.wait_for_timeout(150)
            ov = mmmp.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            assert ov <= 2, f"mindmaps mobile map horizontal overflow: {ov}px"
            check_errs("MindMaps Mobile", pe, ce)
            mm_mctx.close()
            print("OK Mind Maps (desktop + mobile)")

        browser.close()

    print("ALL_NOOR_V2_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
