"""M-36 (patch 47 piece 9): letters typed straight after Ctrl F land in the Find box, not on the page, and are not
replaced when the box reads the page's selection. With a PDF open on portal desktop, portal tablet (with a keyboard)
and Windows, three browsers: (1) Ctrl F then "rate" at once -> the box reads "rate"; (2) with words selected on the
page, Ctrl F then "rate" at once -> no letter is lost (the box reads the selection then "rate" — the prefilled
selection isn't highlighted, so typing adds to it: Web UI N-8); (3) Ctrl F alone with a selection -> the box takes the selection.
Run the preview first (test/serve.sh). Usage: python find_typeahead.py <tag> [pdf]"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures/Pdf/inherited-cropbox.pdf'))
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
BOX = "() => { const b = document.querySelector('.rfind-box'); return b ? b.value : null; }"
# The Reader fills Find from window.getSelection() (reader.js selectedText), so any selected words on the page will do:
# the first visible word of 4+ letters in the reading area (or anywhere outside inputs and buttons).
SELECT = """() => { const pick = root => { const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n;
   while ((n = w.nextNode())) { const el = n.parentElement; if (!el || el.closest('input,button,textarea,[contenteditable]')) continue;
     const r = el.getBoundingClientRect(); if (r.width && r.height && /[A-Za-z]{4,}/.test(n.nodeValue)) return n; } return null; };
 const node = pick(document.querySelector('.rdesk') || document.body) || pick(document.body); if (!node) return null;
 const m = /[A-Za-z]{4,}/.exec(node.nodeValue); const r = document.createRange(); r.setStart(node, m.index); r.setEnd(node, m.index + m[0].length);
 const s = getSelection(); s.removeAllRanges(); s.addRange(r); return s.toString().trim(); }"""
async def fresh(b, port, kw):
    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
    await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(PDF)); await p.wait_for_timeout(4000)
    await p.mouse.click(640, 450); await p.wait_for_timeout(300)
    return ctx, p, errs
async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                r = {}; errs_all = []
                ctx, p, errs = await fresh(b, port, kw)
                await p.keyboard.press('Control+f'); await p.keyboard.type('rate')     # no wait between
                await p.wait_for_timeout(1500); r['typedAhead'] = await p.evaluate(BOX) == 'rate'; errs_all += errs
                await ctx.close()
                ctx, p, errs = await fresh(b, port, kw)
                sel = await p.evaluate(SELECT)
                if sel:
                    await p.keyboard.press('Control+f'); await p.keyboard.type('rate')
                    await p.wait_for_timeout(1500); v = await p.evaluate(BOX)
                    r['typedNotLost'] = v in ('rate', sel + 'rate')   # M-36: nothing typed is lost (today the selection is kept in front; N-8)
                    await ctx.close(); ctx, p, errs2 = await fresh(b, port, kw); errs += errs2
                    sel = await p.evaluate(SELECT)
                    await p.keyboard.press('Control+f'); await p.wait_for_timeout(1500)
                    v = await p.evaluate(BOX); r['takesSelection'] = bool(v) and v.strip() == sel
                else:
                    r['selection'] = 'no selectable text on this page'
                errs_all += errs; await ctx.close()
                ok = all(v is True for k, v in r.items() if k != 'selection') and not errs_all; bad += 0 if ok else 1
                print(tag, bn, prof, 'OK' if ok else 'FAIL', r, 'errors', errs_all); sys.stdout.flush()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
