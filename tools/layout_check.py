"""Find overlapping or clipped content on a dashboard page at several screen sizes. The server must be running.

Usage: .venv/bin/python tools/layout_check.py [page] [port]     e.g. tools/layout_check.py "" 8599   ("" = Protest Watch)

Reports:
- two page elements whose boxes overlap (e.g. a map drawn over a caption)
- an element drawn wider or taller than the space Streamlit gave it
- text cut off inside a card
Screenshots go to build/layout/.
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

PAGE = sys.argv[1] if len(sys.argv) > 1 else ""
PORT = sys.argv[2] if len(sys.argv) > 2 else "8599"
SIZES = [(1024, 700), (1280, 720), (1366, 768), (1536, 864), (1920, 1080)]
OUT = pathlib.Path(__file__).resolve().parents[1] / "build" / "layout"
OUT.mkdir(parents=True, exist_ok=True)

FIND = """
() => {
  const leaves = [...document.querySelectorAll('[data-testid="stElementContainer"]')]
      .filter(e => !e.querySelector('[data-testid="stElementContainer"]'))
      .filter(e => e.offsetParent !== null && !e.closest('details:not([open])'));     // skip closed expanders
  const box = e => { const r = e.getBoundingClientRect(); return {x: r.left, y: r.top + window.scrollY, w: r.width, h: r.height}; };
  const name = e => {
      const inner = e.querySelector('[data-testid]:not([data-testid="stElementContainer"])');
      const kind = inner ? inner.dataset.testid : 'element';
      const text = (e.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 50);
      return `${kind} "${text}"`;
  };
  const items = leaves.map(e => ({e, b: box(e), n: name(e)})).filter(i => i.b.w > 2 && i.b.h > 2);
  const problems = [];
  for (let i = 0; i < items.length; i++) {
    // drawn content that spills outside its own slot (canvas, iframe, plot)
    for (const c of items[i].e.querySelectorAll('canvas, iframe, .js-plotly-plot, .kpi, .card, [data-testid="stButtonGroup"] button:last-child')) {
      const r = box(c), s = items[i].b;
      if (r.x < s.x - 1 || r.y < s.y - 1 || r.x + r.w > s.x + s.w + 1 || r.y + r.h > s.y + s.h + 1)
        problems.push(`SPILL ${items[i].n}: ${c.tagName.toLowerCase()} ${Math.round(r.w)}x${Math.round(r.h)} in slot ${Math.round(s.w)}x${Math.round(s.h)}`);
    }
    for (const t of items[i].e.querySelectorAll('.kpi .value, .kpi .label, .chip, .card .meta, button, button *, [data-testid="stButtonGroup"]'))
      if (t.scrollWidth > t.clientWidth + 1) problems.push(`CLIPPED text "${t.innerText.slice(0, 40)}" in ${items[i].n}`);
    for (let j = i + 1; j < items.length; j++) {
      const a = items[i].b, b = items[j].b;
      const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
      const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
      if (ox > 2 && oy > 2) problems.push(`OVERLAP ${items[i].n}  <->  ${items[j].n}  (${Math.round(ox)}x${Math.round(oy)} px)`);
    }
  }
  return problems;
}
"""

total = 0
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width, height in SIZES:
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(f"http://localhost:{PORT}/{PAGE}", wait_until="load")
        page.wait_for_timeout(9000)
        problems = page.evaluate(FIND)
        total += len(problems)
        print(f"{width}x{height}: {'no problems' if not problems else f'{len(problems)} problem(s)'}")
        for problem in problems:
            print("   ", problem)
        page.screenshot(path=str(OUT / f"{PAGE.split('?')[0] or 'watch'}_{width}.png"), full_page=True)
        page.close()
    browser.close()
sys.exit(1 if total else 0)
