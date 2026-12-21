#!/usr/bin/env python3
"""Regenerate FAQPage structured data from the visible FAQ on each page.

Each page that has a <div class="faq"> with <details><summary>Q</summary><p>A</p></details>
items gets a JSON-LD block whose text matches the visible FAQ word for word.
The block replaces the <!-- FAQ-JSONLD --> marker (or a block written by an earlier run).

Run after editing any FAQ:  python3 scripts/faq_jsonld.py
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLOCK = re.compile(r'<!-- FAQ-JSONLD -->(?:\n<script type="application/ld\+json" data-faq>.*?</script>)?', re.S)
ITEM = re.compile(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', re.S)

def text(fragment):
    return html.unescape(re.sub(r'<[^>]+>', '', fragment)).strip()

for page in sorted(ROOT.glob('**/*.html')):
    src = page.read_text()
    if '<!-- FAQ-JSONLD -->' not in src:
        continue
    faq = src.split('<div class="faq">', 1)[1].split('</div>', 1)[0] if '<div class="faq">' in src else ''
    items = [{"@type": "Question", "name": text(q), "acceptedAnswer": {"@type": "Answer", "text": text(a)}}
             for q, a in ITEM.findall(faq)]
    data = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": items},
                      ensure_ascii=False, indent=1).replace('</', '<\\/')
    new = BLOCK.sub(lambda m: '<!-- FAQ-JSONLD -->\n<script type="application/ld+json" data-faq>\n' + data + '\n</script>', src)
    page.write_text(new)
    print(f'{page.relative_to(ROOT)}: {len(items)} questions')
