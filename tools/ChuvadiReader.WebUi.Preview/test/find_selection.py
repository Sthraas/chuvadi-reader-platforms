"""D-254 (N-8 (b)): Find filled from the page's selection opens with those words highlighted, so typing replaces them;
Enter still looks for them. For a PDF and a Word file (the viewers' own Find), on portal desktop, portal tablet (with a
keyboard) and Windows, three browsers:
 (1) words selected, Ctrl F -> the box holds them, all highlighted, and has the focus;
 (2) then "rate" -> the box reads "rate";
 (3) words selected, Ctrl F and "rate" straight away (M-36's held keys) -> "rate";
 (4) words selected, Ctrl F, Enter -> the box still holds them (Enter looks for them, it doesn't clear them);
 (5) nothing selected, Ctrl F, "rate" -> "rate" (unchanged);
 (6, with FIND_REOPEN=1, patch 48 piece 3 / WT-40 (a)) search "page", Escape, Ctrl F again -> "page" highlighted; "rate" replaces it.
On the Word file a person can't select text today (app.css keeps only the PDF page selectable: N-9), so it is a note
until that changes; where a browser lets the test select there anyway, the same steps are checked. (3) and (5) on the Word file are reported apart: M-36's held keys cover the PDF's Find only (a gap noted for the Foundation).
Run the preview first (test/serve.sh). Usage: python find_selection.py <tag>"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures'))
FILES = [('pdf', os.path.join(FIX, 'Pdf/inherited-cropbox.pdf')), ('docx', os.path.join(FIX, 'Office/discharge.docx'))]
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
BOX = """() => { const b = [...document.querySelectorAll('.rfind-box')].find(x => x.getBoundingClientRect().width > 0); if (!b) return null;
 return {value: b.value, start: b.selectionStart, end: b.selectionEnd, focused: document.activeElement === b}; }"""
# Reader reads window.getSelection() (reader.js selectedText): select the first word of 4+ letters in the reading area.
# Text marked not selectable (user-select: none, e.g. a Word page's header) is skipped: a person can't select it.
SELECT = """() => { const root = document.querySelector('.rdesk, .rview, main') || document.body;
 const selectable = el => { for (let e = el; e; e = e.parentElement) { const st = getComputedStyle(e), u = st.userSelect || st.webkitUserSelect;
   if (u === 'none') return false; if (u === 'text' || u === 'all' || u === 'contain') return true; } return true; };   // the nearest setting counts
 const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n;
 while ((n = w.nextNode())) { const el = n.parentElement; if (!el || el.closest('input,button,textarea,[contenteditable],.rfind') || !selectable(el)) continue;
   const r = el.getBoundingClientRect(); const m = /[A-Za-z]{4,}/.exec(n.nodeValue);
   if (r.width && r.height && m) { const g = document.createRange(); g.setStart(n, m.index); g.setEnd(n, m.index + m[0].length);
     const s = getSelection(); s.removeAllRanges(); s.addRange(g); return s.toString(); } } return null; }"""

REOPEN = os.environ.get('FIND_REOPEN') == '1'   # WT-40 (a): only on builds that have patch 48 piece 3

async def opened(b, port, kw, path):
    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []
    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
    await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(path)); await p.wait_for_timeout(4000)
    return ctx, p, errs

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                for kind, path in FILES:
                    r = {}; errs = []
                    ctx, p, e = await opened(b, port, kw, path); errs += e
                    sel = await p.evaluate(SELECT)
                    if kind != 'pdf' and not sel:   # app.css keeps only the PDF page selectable: Web UI N-9
                        print(tag, bn, prof, kind, 'NOTE: no selectable text in this viewer (N-9); nothing to fill Find from', 'errors', errs)
                        await ctx.close(); continue
                    await p.keyboard.press('Control+f'); await p.wait_for_timeout(1500)
                    bx = await p.evaluate(BOX) or {}
                    r['filledHighlighted'] = bool(sel) and bx.get('value') == sel.strip() and bx.get('start') == 0 and bx.get('end') == len(sel.strip()) and bx.get('focused')
                    await p.keyboard.type('rate'); await p.wait_for_timeout(600)
                    r['typingReplaces'] = (await p.evaluate(BOX) or {}).get('value') == 'rate'
                    await ctx.close()
                    ctx, p, e = await opened(b, port, kw, path); errs += e
                    await p.evaluate(SELECT); await p.keyboard.press('Control+f'); await p.keyboard.type('rate'); await p.wait_for_timeout(1500)
                    r['heldKeysReplace'] = (await p.evaluate(BOX) or {}).get('value') == 'rate'
                    await ctx.close()
                    ctx, p, e = await opened(b, port, kw, path); errs += e
                    sel2 = await p.evaluate(SELECT); await p.keyboard.press('Control+f'); await p.wait_for_timeout(1200)
                    await p.keyboard.press('Enter'); await p.wait_for_timeout(800)
                    r['enterKeepsWords'] = bool(sel2) and (await p.evaluate(BOX) or {}).get('value') == sel2.strip()
                    await ctx.close()
                    ctx, p, e = await opened(b, port, kw, path); errs += e
                    await p.mouse.click(5, 450); await p.evaluate('() => getSelection().removeAllRanges()')
                    await p.keyboard.press('Control+f'); await p.keyboard.type('rate'); await p.wait_for_timeout(1500)
                    r['noSelectionUnchanged'] = (await p.evaluate(BOX) or {}).get('value') == 'rate'
                    await ctx.close()
                    # M-36 holds keys typed straight after Ctrl F only while a PDF is open (shell.js: '.rdesk'); on the
                    # Word, Excel, Markdown and text viewers they can reach the page first. Reported apart, not N-8's.
                    m36 = {k: r.pop(k) for k in ('heldKeysReplace', 'noSelectionUnchanged')} if kind != 'pdf' else {}
                    if REOPEN:   # WT-40 (a), patch 48 piece 3: Find opened again highlights the last search's words
                        ctx, p, e = await opened(b, port, kw, path); errs += e
                        await p.mouse.click(5, 450); await p.evaluate('() => getSelection().removeAllRanges()')
                        await p.keyboard.press('Control+f'); await p.wait_for_timeout(800); await p.keyboard.type('page'); await p.keyboard.press('Enter')
                        await p.wait_for_timeout(1000); await p.keyboard.press('Escape'); await p.wait_for_timeout(800)
                        await p.mouse.click(5, 450); await p.keyboard.press('Control+f'); await p.wait_for_timeout(1500)
                        bx2 = await p.evaluate(BOX) or {}
                        r['reopenHighlighted'] = bx2.get('value') == 'page' and bx2.get('start') == 0 and bx2.get('end') == 4 and bool(bx2.get('focused'))
                        await p.keyboard.type('rate'); await p.wait_for_timeout(600)
                        r['reopenTypingReplaces'] = (await p.evaluate(BOX) or {}).get('value') == 'rate'
                        await ctx.close()
                    ok = all(r.values()) and not errs; bad += 0 if ok else 1
                    print(tag, bn, prof, kind, 'OK' if ok else 'FAIL', r, ('M-36 (viewers): ' + str(m36)) if m36 else '', repr(sel), 'errors', errs); sys.stdout.flush()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
