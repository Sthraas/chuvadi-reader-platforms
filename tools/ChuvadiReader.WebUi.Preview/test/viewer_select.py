"""N-9 (b) and D-259 on the portal (and the Windows profile): the words of a Word, Markdown or text file can be selected
with a real mouse drag; the app around them, and a text file's line numbers, can't; selected words fill Find
highlighted (RD39 + N-8); and the viewers' Find keeps its words when closed, so Ctrl F brings them back highlighted
(WT-40 (a)) and typing replaces them. Portal desktop, portal tablet and Windows, three browsers. Excel keeps its own
way (D-161) and is not part of this check.
Run the preview first (test/serve.sh). Usage: python viewer_select.py <tag>"""
import asyncio, os, sys, urllib.parse
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.abspath(os.path.join(HERE, '../../../tests/ChuvadiReader.Tests/Fixtures'))
WORK = os.environ.get('WEBUI_TEST_DIR', '/tmp/chuvadi-webui-test')
os.makedirs(WORK, exist_ok=True)
MD = os.path.join(WORK, 'select-check.md'); TXT = os.path.join(WORK, 'select-check.txt')
open(MD, 'w').write('# Discharge notes\n\nThe patient was reviewed in clinic and the plan was agreed.\n\nNext review in six weeks.\n')
open(TXT, 'w').write('Discharge notes\nThe patient was reviewed in clinic and the plan was agreed.\nNext review in six weeks.\n')
FILES = [('docx', os.path.join(FIX, 'Office/discharge.docx'), '.dv-sheet p, .dv-sheet .dv-sec'),
         ('md', MD, '.mdv-page p'), ('txt', TXT, '.sl-t')]
PROF = [('portal-desktop', 5101, dict(viewport={'width': 1280, 'height': 900})),
        ('portal-tablet', 5103, dict(viewport={'width': 1024, 'height': 768}, has_touch=True)),
        ('windows', 5102, dict(viewport={'width': 1280, 'height': 900}))]
BOX = """() => { const b = [...document.querySelectorAll('.rfind-box')].find(x => x.getBoundingClientRect().width > 0); if (!b) return null;
 return {value: b.value, start: b.selectionStart, end: b.selectionEnd, focused: document.activeElement === b}; }"""
SEL = "() => getSelection().toString().trim()"

async def drag(p, box, frac_from=0.05, frac_to=0.6):
    y = box['y'] + min(box['height'], 40) / 2
    await p.mouse.move(box['x'] + box['width'] * frac_from, y); await p.mouse.down()
    await p.mouse.move(box['x'] + box['width'] * frac_to, y, steps=8); await p.mouse.up(); await p.wait_for_timeout(300)

async def run(tag):
    bad = 0
    async with async_playwright() as pw:
        for bn in ('chromium', 'firefox', 'webkit'):
            b = await getattr(pw, bn).launch()
            for prof, port, kw in PROF:
                for kind, path, target in FILES:
                    ctx = await b.new_context(**kw); p = await ctx.new_page(); errs = []; r = {}
                    p.on('pageerror', lambda e: errs.append(str(e)[:100]))
                    await p.goto(f'http://127.0.0.1:{port}/_preview/open?path=' + urllib.parse.quote(path)); await p.wait_for_timeout(4000)
                    el = p.locator(target).filter(has_text='patient').first
                    if await el.count() == 0: el = p.locator(target).first
                    box = await el.bounding_box()
                    await drag(p, box); words = await p.evaluate(SEL)
                    r['dragSelects'] = len(words) >= 3
                    # the app around the document: drag across the status bar / top bar text
                    await p.evaluate('() => getSelection().removeAllRanges()')
                    chrome = p.locator('.tb, .sb, .statusbar, header').first
                    if await chrome.count():
                        cb = await chrome.bounding_box(); await drag(p, cb, 0.02, 0.5)
                        r['chromeNotSelectable'] = await p.evaluate(SEL) == ''
                    if kind == 'txt':
                        await p.evaluate('() => getSelection().removeAllRanges()')
                        n = await p.locator('.sl-n').first.bounding_box()
                        await p.mouse.move(n['x'] + 1, n['y'] + n['height'] / 2); await p.mouse.down()
                        await p.mouse.move(n['x'] + n['width'] - 1, n['y'] + n['height'] / 2, steps=4); await p.mouse.up()
                        r['lineNumbersOut'] = not any(ch.isdigit() for ch in await p.evaluate(SEL))
                    # selected words fill Find, highlighted
                    await p.evaluate('() => getSelection().removeAllRanges()'); await drag(p, box)
                    words = await p.evaluate(SEL)
                    await p.keyboard.press('Control+f'); await p.wait_for_timeout(1500); bx = await p.evaluate(BOX) or {}
                    r['fillsFindHighlighted'] = bool(words) and bx.get('value') == words and bx.get('start') == 0 and bx.get('end') == len(words) and bool(bx.get('focused'))
                    # Find keeps its words when closed (D-259) and brings them back highlighted (WT-40 (a))
                    await p.keyboard.press('Control+a'); await p.keyboard.type('patient'); await p.keyboard.press('Enter'); await p.wait_for_timeout(800)
                    await p.keyboard.press('Escape'); await p.wait_for_timeout(800)
                    r['closed'] = await p.evaluate(BOX) is None
                    await p.mouse.click(box['x'] + box['width'] * 0.9, box['y'] + 4); await p.keyboard.press('Control+f'); await p.wait_for_timeout(1500)
                    bx2 = await p.evaluate(BOX) or {}
                    r['keepsWordsHighlighted'] = bx2.get('value') == 'patient' and bx2.get('start') == 0 and bx2.get('end') == 7 and bool(bx2.get('focused'))
                    await p.keyboard.type('rate'); await p.wait_for_timeout(500)
                    r['typingReplaces'] = (await p.evaluate(BOX) or {}).get('value') == 'rate'
                    ok = all(r.values()) and not errs; bad += 0 if ok else 1
                    print(tag, bn, prof, kind, 'OK' if ok else 'FAIL', r, repr(words[:30]), 'errors', errs); sys.stdout.flush()
                    if not ok: await p.screenshot(path=f'/home/claude/wk/vsel-{tag}-{bn}-{prof}-{kind}.png')
                    await ctx.close()
            await b.close()
    print(tag, 'problems:', bad)
asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else 'run'))
