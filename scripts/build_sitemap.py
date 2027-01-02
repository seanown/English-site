#!/usr/bin/env python3
"""Regenerate sitemap.xml for Meet Macao from the repo.

Rules
- Every indexable .html file (no <meta name="robots" ... noindex>) is listed once.
- Folder index files (dir/index.html) are listed as /dir/ ; all other pages keep .html
  (Netlify Pretty URLs serves both, the .html form is the canonical one in the head).
- Always includes the homepage "/" and /questions.html.
- Keeps the existing <lastmod>/<priority> of a URL when present, otherwise uses the file's
  git date (falls back to today).

Usage: python3 build_sitemap.py /tmp/es        (writes <repo>/sitemap.xml)
"""
import os, re, sys, subprocess, datetime, pathlib

R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
SITE = 'https://www.meetmacao.com'
SKIP = {'search.html', '404.html', 'hero-preview.html', 'about.html', 'privacy.html'}  # about/privacy 一向不進 sitemap

old = {}
sp = R / 'sitemap.xml'
if sp.exists():
    for m in re.finditer(r'<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod><priority>([^<]+)</priority>', sp.read_text()):
        old[m.group(1)] = (m.group(2), m.group(3))

def git_date(p):
    try:
        return subprocess.check_output(['git', '-C', str(R), 'log', '-1', '--format=%cs', '--', str(p.relative_to(R))],
                                       text=True).strip() or datetime.date.today().isoformat()
    except Exception:
        return datetime.date.today().isoformat()

urls = []
for p in sorted(R.rglob('*.html')):
    rel = p.relative_to(R).as_posix()
    if rel in SKIP or any(x in '/' + rel for x in ('/.netlify/', '/node_modules/')):
        continue
    if rel.startswith('pt/') or rel.startswith('es/'):
        continue
    head = p.read_text(encoding='utf-8', errors='ignore')[:4000]
    if re.search(r'<meta[^>]+name="robots"[^>]*noindex', head, re.I):
        continue
    if rel == 'index.html':
        u = SITE + '/'
    elif rel.endswith('/index.html'):
        u = f'{SITE}/{rel[:-len("index.html")]}'
    else:
        u = f'{SITE}/{rel}'
    urls.append((u, rel, p))

def prio(rel):
    if rel == 'index.html':
        return '1.0'
    depth = rel.count('/')
    return '0.7' if depth <= 1 else '0.5'

out, seen = [], set()
for u, rel, p in urls:
    if u in seen:
        continue
    seen.add(u)
    lm, pr = old.get(u, (None, None))
    out.append((u, lm or git_date(p), pr or prio(rel)))

# priority: homepage first
out.sort(key=lambda x: (x[0] != SITE + '/', x[0]))
body = '\n'.join(f'<url><loc>{u}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>' for u, lm, pr in out)
sp.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + '\n</urlset>\n')
must = {SITE + '/', SITE + '/questions.html'}
print(f'{len(out)} urls; homepage {"ok" if SITE + "/" in seen else "MISSING"}; questions {"ok" if SITE + "/questions.html" in seen else "MISSING"}')
