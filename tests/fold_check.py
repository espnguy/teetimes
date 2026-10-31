"""
Layout rules for the foldable's inner screen, checked with Playwright.

    python tests/fold_check.py [base_url]

Rules, per size:
  sideways  — the page never scrolls horizontally (all sizes)
  covered   — no control is hidden under a fixed element (all sizes)
  two-panes — watch list and add form sit side by side, both starting
              on the first screen (fold sizes, 600–1000px wide)
  tap-44    — every visible control is at least 44×44px (fold sizes)
  safe-area — header and page padding use the left/right safe-area insets
              (fold sizes; Chromium can't emulate a notch, so this reads
              the CSS rules that apply at that size)

Exits non-zero if any rule fails.
"""

import sys

from playwright.sync_api import sync_playwright

SIZES = [(382, 580), (669, 825), (870, 669), (951, 543), (390, 844), (1440, 900)]
FOLD = range(600, 1001)
FROZEN = "2026-10-31T19:07:23"

CONTROLS = "a[href], button, select, input:not([type=checkbox]):not([type=hidden]), " \
           "label:has(input[type=checkbox]), [onclick]"

JS_SIDEWAYS = "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"

JS_CONTROLS = """sel => {
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (!r.width || !r.height || cs.visibility === 'hidden') continue;
    // an [onclick] wrapper around a real control is measured via that control
    if (el.matches('[onclick]') && !el.matches('a,button,select,input,label,span')) continue;
    out.push({w: r.width, h: r.height, x: r.x, y: r.y,
              name: (el.id || el.textContent || el.getAttribute('placeholder') || el.tagName)
                      .trim().replace(/\\s+/g, ' ').slice(0, 40)});
  }
  return out;
}"""

JS_COVERED = """sel => {
  const fixed = [...document.querySelectorAll('body *')].filter(e => {
    const cs = getComputedStyle(e);
    return (cs.position === 'fixed' || cs.position === 'sticky') && cs.display !== 'none'
        && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0;
  });
  const bad = [];
  for (const el of document.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
    if (cx < 0 || cy < 0 || cx > innerWidth || cy > innerHeight) continue;
    const hit = document.elementFromPoint(cx, cy);
    if (hit && fixed.some(f => f.contains(hit) && !f.contains(el)))
      bad.push((el.id || el.textContent).trim().slice(0, 40));
  }
  return bad;
}"""

JS_PANES = """() => {
  const list = document.querySelector('.sec-jobs');
  const form = document.getElementById('addBtn')?.closest('.card');
  if (!list || !form) return 'list or form missing';
  const a = list.getBoundingClientRect(), b = form.getBoundingClientRect();
  const side = a.right <= b.left || b.right <= a.left;
  if (!side) return `stacked (list x=${a.x|0}-${a.right|0} y=${a.y|0}, form x=${b.x|0}-${b.right|0} y=${b.y|0})`;
  if (a.top >= innerHeight || b.top >= innerHeight)
    return `a pane starts below the first screen (list y=${a.y|0}, form y=${b.y|0})`;
  return '';
}"""

JS_SAFE_AREA = """() => {
  const need = {header: [], '.container': []};
  const walk = rules => {
    for (const r of rules) {
      if (r.media) { if (matchMedia(r.media.mediaText).matches) walk(r.cssRules); continue; }
      if (!r.selectorText) continue;
      for (const k of Object.keys(need))
        if (r.selectorText.split(',').map(s => s.trim()).includes(k)) need[k].push(r.cssText);
    }
  };
  for (const s of document.styleSheets) walk(s.cssRules);
  const miss = [];
  for (const [k, texts] of Object.entries(need)) {
    const t = texts.join(' ');
    for (const side of ['left', 'right'])
      if (!t.includes('safe-area-inset-' + side)) miss.push(`${k} ${side}`);
  }
  return miss;
}"""


def check(page, w, h):
    fold = w in FOLD
    res = {}

    over = page.evaluate(JS_SIDEWAYS)
    res["sideways"] = "" if over <= 0 else f"page is {over}px wider than the screen"

    hidden = page.evaluate(JS_COVERED, CONTROLS)
    res["covered"] = "" if not hidden else f"{len(hidden)} under a fixed element: {hidden[:3]}"

    if fold:
        res["two-panes"] = page.evaluate(JS_PANES)
        small = [c for c in page.evaluate(JS_CONTROLS, CONTROLS) if c["w"] < 44 or c["h"] < 44]
        res["tap-44"] = "" if not small else \
            f"{len(small)} too small, e.g. " + "; ".join(
                f"'{c['name']}' {c['w']:.0f}x{c['h']:.0f}" for c in small[:3])
        miss = page.evaluate(JS_SAFE_AREA)
        res["safe-area"] = "" if not miss else "no inset for " + ", ".join(miss)
        # the settings panel starts collapsed; open it and measure its controls too
        page.locator(".settings-toggle").click()
        small = [c for c in page.evaluate(JS_CONTROLS, "#settingsSection :is(" + CONTROLS + ")")
                 if c["w"] < 44 or c["h"] < 44]
        res["tap-44+settings"] = "" if not small else \
            f"{len(small)} too small in open Settings, e.g. " + "; ".join(
                f"'{c['name']}' {c['w']:.0f}x{c['h']:.0f}" for c in small[:3])
    return res


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5056"
    failed = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        for w, h in SIZES:
            ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=w < 1000)
            page = ctx.new_page()
            page.clock.set_fixed_time(FROZEN)
            page.goto(base + "/")
            page.wait_for_load_state("networkidle")
            for rule, problem in check(page, w, h).items():
                failed += bool(problem)
                print(f"{'FAIL' if problem else 'pass'}  {w}x{h:<4} {rule:<15} {problem}")
            ctx.close()
        browser.close()
    print(f"\n{failed} rule(s) failed" if failed else "\nall rules pass")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
