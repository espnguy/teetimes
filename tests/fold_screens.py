"""
Screenshot the dashboard at the fold and reference sizes.

    python tests/fold_screens.py <out_dir> [base_url]

Takes a full-page and a first-screen shot at each size. The clock is frozen
and animations disabled so two runs of unchanged CSS give identical pixels.
Uses the installed Microsoft Edge (Chromium) via Playwright.
"""

import os
import sys

from playwright.sync_api import sync_playwright

SIZES = [
    (382, 580),   # fold, inner screen portrait (narrow)
    (669, 825),   # fold, inner screen portrait
    (870, 669),   # fold, inner screen landscape
    (951, 543),   # fold, inner screen landscape (wide)
    (390, 844),   # normal phone — must not change
    (1440, 900),  # desktop — must not change
]
PAGES = {"dashboard": "/"}
FROZEN = "2026-10-31T19:07:23"


def main():
    out = sys.argv[1]
    base = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:5056"
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        for w, h in SIZES:
            ctx = browser.new_context(viewport={"width": w, "height": h})
            page = ctx.new_page()
            page.clock.set_fixed_time(FROZEN)
            for name, path in PAGES.items():
                page.goto(base + path)
                page.wait_for_load_state("networkidle")
                stem = f"{out}/{name}_{w}x{h}"
                page.screenshot(path=f"{stem}_full.png", full_page=True, animations="disabled")
                page.screenshot(path=f"{stem}_screen.png", animations="disabled")
                print(f"{stem}")
            ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
