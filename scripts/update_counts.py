#!/usr/bin/env python3
"""Keep the public question count in sync with the repo (2027-01-02).

Counts question pages = macau-qa/*.html minus the 10 topic-*.html pages, and rewrites
every "<number>[+] questions" string in html/js/txt files (menus, lede, meta-line,
search placeholder, llms.txt, llms-full.txt) to that number.

Netlify build runs this before build_sitemap.py, so every deploy updates the count.
Usage: python3 update_counts.py [repo]
"""
import re, sys, pathlib

R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
n = len([p for p in (R / 'macau-qa').glob('*.html') if not p.name.startswith('topic-')])
pat = re.compile(r'\b\d{1,3}(?:,\d{3})*\+? questions')
changed = 0
for p in R.rglob('*'):
    if p.suffix not in ('.html', '.js', '.txt') or not p.is_file():
        continue
    rel = p.relative_to(R).as_posix()
    if any(x in '/' + rel for x in ('/.netlify/', '/node_modules/')) or rel.startswith('hero-preview'):
        continue
    t = p.read_text(encoding='utf-8')
    t2 = pat.sub(f'{n:,} questions', t)
    if t2 != t:
        p.write_text(t2, encoding='utf-8')
        changed += 1
print(f'update_counts: {n:,} questions, {changed} files updated')
