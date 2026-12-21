#!/usr/bin/env python3
"""Check the static site for problems that hurt SEO or break pages.

Checks every HTML page for: one <h1>, a title, a meta description, a canonical URL,
valid JSON-LD, internal links and assets that exist, in-page anchors that exist, and
FAQ structured data that matches the visible FAQ. Also checks that sitemap.xml lists
every indexable page and nothing that is missing.

Run locally:  python3 scripts/check_site.py   (exits with 1 if anything fails)
"""
import json, pathlib, re, subprocess, sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = 'https://deepschemalabs.com'
errors = []

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.h1 = 0; self.title = ''; self.in_title = False; self.desc = None; self.canonical = None
        self.robots = ''; self.refresh = None; self.ids = set(); self.refs = []; self.ld = []; self.in_ld = False; self.buf = ''
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a: self.ids.add(a['id'])
        if tag == 'h1': self.h1 += 1
        if tag == 'title': self.in_title = True
        if tag == 'meta' and a.get('name') == 'description': self.desc = a.get('content', '')
        if tag == 'meta' and a.get('name') == 'robots': self.robots = a.get('content', '')
        if tag == 'meta' and a.get('http-equiv', '').lower() == 'refresh': self.refresh = a.get('content', '')
        if tag == 'link' and a.get('rel') == 'canonical': self.canonical = a.get('href')
        for k in ('href', 'src'):
            if a.get(k): self.refs.append(a[k])
        if a.get('srcset'):
            self.refs += [part.strip().split(' ')[0] for part in a['srcset'].split(',')]
        if tag == 'script' and a.get('type') == 'application/ld+json': self.in_ld = True; self.buf = ''
    def handle_endtag(self, tag):
        if tag == 'title': self.in_title = False
        if tag == 'script' and self.in_ld: self.ld.append(self.buf); self.in_ld = False
    def handle_data(self, data):
        if self.in_title: self.title += data
        if self.in_ld: self.buf += data

def target(path):
    """Map a site path to a file in the repository."""
    p = ROOT / path.lstrip('/')
    if path.endswith('/'): p = p / 'index.html'
    return p

pages = sorted(p for p in ROOT.glob('**/*.html') if '.git' not in p.parts and 'node_modules' not in p.parts)
indexable = set()
redirects = set()
all_refs = []
for f in pages:
    rel = '/' + f.relative_to(ROOT).as_posix()
    url = rel[:-len('index.html')] if rel.endswith('/index.html') or rel == '/index.html' else rel
    pg = Page(); pg.feed(f.read_text())
    def err(msg): errors.append(f'{rel}: {msg}')
    if pg.refresh is not None:
        # Forwarding page left at an old address: its target must exist, and nothing else is checked.
        dest = pg.refresh.split('url=', 1)[-1].strip()
        if not target(dest).exists(): err(f'forwards to missing page {dest}')
        if pg.canonical != SITE + dest: err(f'canonical should be {SITE + dest}')
        redirects.add(rel)
        continue
    if pg.h1 != 1: err(f'has {pg.h1} <h1> elements, expected 1')
    if not pg.title.strip(): err('missing <title>')
    noindex = 'noindex' in pg.robots
    if not noindex:
        indexable.add(SITE + url)
        if not pg.desc: err('missing meta description')
        if pg.canonical != SITE + url: err(f'canonical is {pg.canonical}, expected {SITE + url}')
    for block in pg.ld:
        try: json.loads(block)
        except ValueError as e: err(f'invalid JSON-LD: {e}')
    for ref in pg.refs:
        if ref.startswith('#'):
            if len(ref) > 1 and ref[1:] not in pg.ids: err(f'anchor {ref} has no matching id')
        elif ref.startswith('/') and not ref.startswith('//'):
            path = ref.split('#')[0].split('?')[0]
            if not target(path).exists(): err(f'broken link or asset {ref}')
            all_refs.append((rel, path))

for page, path in all_refs:
    if path in redirects: errors.append(f'{page}: links to old address {path}; link to the page it forwards to instead')

sitemap = set(re.findall(r'<loc>(.*?)</loc>', (ROOT / 'sitemap.xml').read_text()))
for u in sorted(sitemap - indexable): errors.append(f'sitemap.xml: {u} is not an indexable page')
for u in sorted(indexable - sitemap): errors.append(f'sitemap.xml: missing {u}')

# FAQ structured data must match the visible FAQ: regenerate and compare.
before = {p: p.read_text() for p in pages}
subprocess.run([sys.executable, str(ROOT / 'scripts' / 'faq_jsonld.py')], check=True, capture_output=True)
for p in pages:
    if p.read_text() != before[p]:
        errors.append(f'/{p.relative_to(ROOT).as_posix()}: FAQ structured data is out of date; run python3 scripts/faq_jsonld.py')
        p.write_text(before[p])

if errors:
    print('\n'.join(errors)); print(f'\n{len(errors)} problem(s) found'); sys.exit(1)
print(f'All checks passed: {len(pages)} pages, {len(sitemap)} sitemap URLs.')
