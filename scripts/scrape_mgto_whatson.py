#!/usr/bin/env python3
"""Refresh MGTO "What's On" data for the month pages.

Usage:  python3 scripts/scrape_mgto_whatson.py <repo> [year]
        python3 scripts/build_calendar.py <repo> && python3 scripts/build_months.py <repo> data/months_2027.json

Reads https://www.macaotourism.gov.mo/en/whatson?month=YYYY-MM for every month of the year,
clicks "See More" until all cards are shown, and writes data/mgto_events_2027.json
(events with dates, plus permanent attractions without dates) and data/whatson_cards_raw.json.
Requires playwright with chromium. Only text, title, venue, category and the official link are kept.
"""
import json, re, sys, datetime as dt
from pathlib import Path
from playwright.sync_api import sync_playwright

R = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
Y = int(sys.argv[2]) if len(sys.argv) > 2 else 2027
URL = 'https://www.macaotourism.gov.mo/en/whatson?month={}'
JS = """()=>Array.from(document.querySelectorAll('a.whatson-v2-card')).map(a=>({href:a.getAttribute('href'),lines:(a.innerText||'').split('\\n').map(s=>s.trim()).filter(Boolean)}))"""
DRE = re.compile(r'^\d{1,2}-\d{1,2}-20\d\d')

raw = {}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1280, 'height': 900})
    for n in range(1, 13):
        mo = f'{Y}-{n:02d}'
        for _ in range(3):
            try:
                pg.goto(URL.format(mo), timeout=90000, wait_until='domcontentloaded'); break
            except Exception:
                print('retry', mo)
        pg.wait_for_timeout(2500)
        for _ in range(30):
            bt = pg.get_by_text(re.compile(r'See More', re.I))
            if bt.count() == 0:
                break
            try:
                bt.first.click(timeout=5000); pg.wait_for_timeout(800)
            except Exception:
                break
        raw[mo] = pg.evaluate(JS); print(mo, len(raw[mo]), flush=True)
    b.close()

ev = {}
for mo, cards in raw.items():
    for c in cards:
        L = c['lines']
        if not L or L[0] == 'Visitor Info':
            continue
        link = 'https://www.macaotourism.gov.mo' + c['href'].split('?')[0]
        di = [i for i, x in enumerate(L) if DRE.match(x)]
        if not di:
            if len(L) >= 2:
                k = L[1] + '|' + (L[2] if len(L) > 2 else '')
                ev.setdefault(k, {'t': L[1], 'c': L[0], 'v': L[2] if len(L) > 2 else '', 'u': link, 'd': []})
            continue
        i = di[0]
        title = L[i - 1]; cat = L[i - 2] if i >= 2 else ''
        venue = L[i + 1] if len(L) > i + 1 else ''
        rngs = []
        for part in L[i].split(','):
            m = re.match(r'^(\d{1,2})-(\d{1,2})-(\d{4})(?:\s*-\s*(\d{1,2})-(\d{1,2})-(\d{4}))?$', part.strip())
            if not m:
                continue
            d1, f1, y1, d2, f2, y2 = m.groups()
            s = dt.date(int(y1), int(f1), int(d1)); e = dt.date(int(y2), int(f2), int(d2)) if d2 else s
            if [s.isoformat(), e.isoformat()] not in rngs:
                rngs.append([s.isoformat(), e.isoformat()])
        k = title + '|' + venue
        x = ev.setdefault(k, {'t': title, 'c': cat, 'v': venue, 'u': link, 'd': []})
        x['d'] += [r for r in rngs if r not in x['d']]

(R / 'data').mkdir(exist_ok=True)
(R / 'data' / 'whatson_cards_raw.json').write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding='utf-8')
(R / 'data' / f'mgto_events_{Y}.json').write_text(json.dumps(
    {'fetched': dt.date.today().isoformat(), 'source': 'https://www.macaotourism.gov.mo/en/whatson', 'events': list(ev.values())},
    ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('events', len(ev), 'dated', sum(1 for e in ev.values() if e['d']))
