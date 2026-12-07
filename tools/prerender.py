"""Bake the English page into index.html for readers without JavaScript.

The live page builds the card, the project list and the contact links
from CONTENT at load. Crawlers, link previews and anyone with JS off
never run that, so they saw an empty page. This script opens the page
in headless Chrome, takes what render() produced, and writes it between
the <!--pre:...--> markers. With JS on, render() simply replaces it.

Run after editing CONTENT:   python3 tools/prerender.py
Needs:                       pip install playwright && playwright install chromium
"""
import asyncio, pathlib, re, sys
from playwright.async_api import async_playwright

PAGE = pathlib.Path(__file__).resolve().parent.parent / 'index.html'
IDS = ['meta', 'index', 'contactEyebrow', 'contactLinks', 'colophon']

async def grab():
    async with async_playwright() as p:
        exe = sys.argv[1] if len(sys.argv) > 1 else None
        b = await p.chromium.launch(**({'executable_path': exe} if exe else {}))
        pg = await b.new_page()
        # Only render() is needed: skip the CDN and let the motion code fail.
        await pg.route('**/gsap.min.js', lambda r: r.abort())
        await pg.goto(PAGE.as_uri(), wait_until='load')
        out = await pg.evaluate("ids => Object.fromEntries(ids.map(i => [i, document.getElementById(i).innerHTML]))", IDS)
        await b.close()
        return out

def clean(h):
    h = re.sub(r'\sstyle="[^"]*"', '', h)          # ink colours written at runtime
    h = re.sub(r'\s+split(?=")', '', h)             # ink class
    h = re.sub(r'\n\s*\n', '\n', h)
    return h.strip()

html = PAGE.read_text(encoding='utf-8')
got = asyncio.run(grab())
for i in IDS:
    pat = re.compile(r'(<!--pre:%s-->).*?(<!--/pre-->)' % i, re.S)
    assert pat.search(html), f'marker for {i} missing'
    html = pat.sub(lambda m: m.group(1) + clean(got[i]) + m.group(2), html)
PAGE.write_text(html, encoding='utf-8')
print('prerendered', ', '.join(IDS))
