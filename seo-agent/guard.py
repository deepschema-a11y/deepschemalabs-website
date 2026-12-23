#!/usr/bin/env python3
"""Safety checks on the SEO agent's changes before they can be merged without review.

Run after the agent has edited the working tree:
  python3 seo-agent/guard.py

It first updates <lastmod> in sitemap.xml for every page the agent changed, then checks:
  - only existing pages (*.html, not the forwarding pages), sitemap.xml and seo-agent/log.md changed;
    nothing was deleted, renamed or added
  - at most MAX_PAGES pages and MAX_LINES changed lines
  - no page that the agent changed in the last COOLDOWN_DAYS days was changed again
  - on each page: canonical URL, og:url, language, robots meta and every non-JSON-LD <script> are
    unchanged; no noindex, forwarding, <iframe>, <form> or link to a new outside website was added;
    the title and meta description stay within sensible lengths
  - sitemap.xml lists the same URLs as before

Writes the result to seo-agent/.data/guard.md and, in GitHub Actions, sets the step outputs
changed=true|false and ok=true|false. Exits 0 either way; the workflow decides what to do.
"""
import datetime as dt, html, os, pathlib, re, subprocess
from html.parser import HTMLParser
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / 'seo-agent' / '.data'
SITE = 'https://deepschemalabs.com'
MAX_PAGES = 5
MAX_LINES = 400
COOLDOWN_DAYS = 21
COMMIT_PREFIX = 'SEO agent:'
FIXED = {'robots.txt', 'CNAME', '.nojekyll', 'site.webmanifest', 'README.md', '.gitignore'}


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


class Facts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.f = {'canonical': None, 'og_url': None, 'lang': None, 'robots': '', 'refresh': None,
                  'scripts': [], 'iframes': 0, 'forms': 0, 'hosts': set(), 'title': '', 'desc': None}
        self.in_title = False; self.script = None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs); f = self.f
        if tag == 'html': f['lang'] = a.get('lang')
        if tag == 'title' and not self.f['title']: self.in_title = True
        if tag == 'link' and a.get('rel') == 'canonical': f['canonical'] = a.get('href')
        if tag == 'meta':
            if a.get('property') == 'og:url': f['og_url'] = a.get('content')
            if a.get('name') == 'robots': f['robots'] = a.get('content', '')
            if a.get('name') == 'description': f['desc'] = a.get('content', '')
            if a.get('http-equiv', '').lower() == 'refresh': f['refresh'] = a.get('content')
        if tag == 'script' and a.get('type') != 'application/ld+json':
            self.script = [a.get('type'), a.get('src'), '']
        if tag == 'iframe': f['iframes'] += 1
        if tag == 'form': f['forms'] += 1
        for k in ('href', 'src', 'action'):
            v = a.get(k) or ''
            if v.startswith(('http://', 'https://', '//')):
                f['hosts'].add(urlparse(v if not v.startswith('//') else 'https:' + v).hostname)
    def handle_endtag(self, tag):
        if tag == 'title': self.in_title = False
        if tag == 'script' and self.script is not None:
            self.f['scripts'].append(tuple(self.script)); self.script = None
    def handle_data(self, d):
        if self.in_title: self.f['title'] += d
        if self.script is not None: self.script[2] += d


def facts(text):
    p = Facts(); p.feed(text); return p.f


def page_url(path):
    return SITE + '/' + (path[:-len('index.html')] if path.endswith('index.html') else path)


def main():
    problems, notes = [], []
    status = [l for l in git('status', '--porcelain', '--untracked-files=all').splitlines() if l]
    changed_pages = []
    for line in status:
        code, path = line[:2], line[3:]
        if path.startswith('seo-agent/.data/'):
            continue
        if code.strip() == '??':
            notes.append(f'Ignored new file {path} (the agent may not add files)')
            continue
        if 'M' not in code or code.strip() != 'M':
            problems.append(f'{path}: change type "{code.strip()}" is not allowed (only edits)'); continue
        if path in ('sitemap.xml', 'seo-agent/log.md'):
            continue
        if path in FIXED or path.startswith(('.github/', 'scripts/', 'assets/', 'seo-agent/')) or not path.endswith('.html'):
            problems.append(f'{path}: the agent may not change this file'); continue
        if facts(git('show', f'HEAD:{path}'))['refresh'] is not None:
            problems.append(f'{path}: forwarding pages must not be changed'); continue
        changed_pages.append(path)

    # Keep sitemap <lastmod> in step with the pages that changed.
    if changed_pages:
        today = dt.date.today().isoformat()
        sm = ROOT / 'sitemap.xml'; text = sm.read_text()
        for path in changed_pages:
            loc = re.escape(page_url(path))
            text = re.sub(rf'(<loc>{loc}</loc><lastmod>)[^<]*(</lastmod>)', rf'\g<1>{today}\g<2>', text)
        sm.write_text(text)

    if len(changed_pages) > MAX_PAGES:
        problems.append(f'{len(changed_pages)} pages changed; the limit is {MAX_PAGES}')
    lines = 0
    for row in git('diff', '--numstat', 'HEAD').splitlines():
        a, d, path = row.split('\t')
        if path not in ('seo-agent/log.md', 'sitemap.xml') and a != '-':
            lines += int(a) + int(d)
    if lines > MAX_LINES:
        problems.append(f'{lines} changed lines in pages; the limit is {MAX_LINES}')

    old_hosts = set()
    for p in git('ls-files', '*.html').split():
        old_hosts |= facts(git('show', f'HEAD:{p}'))['hosts']

    for path in changed_pages:
        recent = git('log', f'--since={COOLDOWN_DAYS} days ago', f'--grep=^{COMMIT_PREFIX}', '--format=%h', '--', path).split()
        if recent:
            problems.append(f'{path}: the agent already changed it in the last {COOLDOWN_DAYS} days ({recent[0]}); let the last change settle')
        old, new = facts(git('show', f'HEAD:{path}')), facts((ROOT / path).read_text())
        for k in ('canonical', 'og_url', 'lang', 'robots', 'refresh', 'scripts'):
            if old[k] != new[k]:
                problems.append(f'{path}: {k} must not change')
        if 'noindex' in new['robots'] or 'nofollow' in new['robots']:
            problems.append(f'{path}: noindex/nofollow is not allowed')
        if new['iframes'] > old['iframes'] or new['forms'] > old['forms']:
            problems.append(f'{path}: adding iframes or forms is not allowed')
        for h in sorted(new['hosts'] - old_hosts):
            problems.append(f'{path}: link to a new outside website {h} is not allowed')
        title = html.unescape(new['title']).strip(); desc = html.unescape(new['desc'] or '').strip()
        if new['title'] != old['title'] and not 10 <= len(title) <= 70:
            problems.append(f'{path}: new title is {len(title)} characters (allowed 10-70)')
        if new['desc'] != old['desc'] and not 50 <= len(desc) <= 170:
            problems.append(f'{path}: new meta description is {len(desc)} characters (allowed 50-170)')

    old_locs = set(re.findall(r'<loc>(.*?)</loc>', git('show', 'HEAD:sitemap.xml')))
    if old_locs != set(re.findall(r'<loc>(.*?)</loc>', (ROOT / 'sitemap.xml').read_text())):
        problems.append('sitemap.xml: the list of URLs must not change')

    changed = any(not l.startswith('??') and not l[3:].startswith('seo-agent/.data/') for l in status)
    ok = changed and not problems
    report = ['## Safety checks', '']
    report += [f'- Pages changed: {len(changed_pages)} ({", ".join(changed_pages) or "none"})',
               f'- Changed lines in pages: {lines}', '']
    report += ['**Problems (blocks auto-merge):**', ''] + [f'- {p}' for p in problems] + [''] if problems else ['All safety checks passed.', '']
    report += [f'- {n}' for n in notes]
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / 'guard.md').write_text('\n'.join(report) + '\n')
    print('\n'.join(report))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as fh:
            fh.write(f'changed={str(changed).lower()}\nok={str(ok).lower()}\n')


if __name__ == '__main__':
    main()
