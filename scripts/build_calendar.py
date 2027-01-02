#!/usr/bin/env python3
"""Build data/calendar_2027.json from the MGTO What's On export, festivals and holidays.

Usage: python3 scripts/build_calendar.py <repo> <year>
Input data/mgto_events_<year>.json is produced by the scraper (see data/mgto_events_2027.json header "fetched").
"""
import json, sys, datetime as dt
from pathlib import Path

R = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
Y = int(sys.argv[2]) if len(sys.argv) > 2 else 2027
mg = json.loads((R / 'data' / f'mgto_events_{Y}.json').read_text(encoding='utf-8'))
fh = json.loads((R / 'data' / f'festivals_holidays_{Y}.json').read_text(encoding='utf-8'))
CAT = {'Festivities & Celebrations': 'fest', 'Stage & Music': 'stage', 'Exhibitions & Art': 'expo',
       'Experiences & Discoveries': 'exp', 'Culture & Heritage': 'heritage', 'Food & Markets': 'food'}

evs = []
for i, e in enumerate(mg['events']):
    if not e['d']:
        continue
    rngs = [(dt.date.fromisoformat(a), dt.date.fromisoformat(b)) for a, b in e['d']]
    s = min(a for a, _ in rngs); en = max(b for _, b in rngs)
    # keep only date sets that touch 2027
    rngs = [r for r in rngs if r[1].year >= Y and r[0].year <= Y]
    if not rngs:
        continue
    evs.append({'id': i, 't': e['t'], 'c': CAT.get(e['c'], 'exp'), 'ct': e['c'], 'v': e['v'], 'u': e['u'],
                'r': [[a.isoformat(), b.isoformat()] for a, b in rngs]})
for s, en, name, u in fh.get('major', []):
    evs.append({'id': 10000 + len(evs), 't': name, 'c': 'fest', 'ct': 'Festivities & Celebrations', 'v': '', 'u': u,
                'r': [[s, en]]})
always = sorted([{'t': e['t'], 'c': CAT.get(e['c'], 'exp'), 'ct': e['c'], 'v': e['v'], 'u': e['u']}
                 for e in mg['events'] if not e['d']], key=lambda x: (x['ct'], x['t']))

months = {}
for n in range(1, 13):
    first = dt.date(Y, n, 1)
    last = dt.date(Y + (n == 12), n % 12 + 1, 1) - dt.timedelta(days=1)
    m = {'n': n, 'days': last.day, 'first_weekday': (first.weekday() + 1) % 7,  # 0 = Sunday
         'holidays': [], 'festivals': [], 'events': [], 'long': [], 'tba': []}
    for d, name, kind in fh['holidays']:
        d = dt.date.fromisoformat(d)
        if d.month == n: m['holidays'].append({'d': d.isoformat(), 'day': d.day, 'n': name, 'k': kind})
    for d, name, u in fh['festivals']:
        d = dt.date.fromisoformat(d)
        if d.month == n: m['festivals'].append({'d': d.isoformat(), 'day': d.day, 'n': name, 'u': u})
    for e in evs:
        days = []
        for a, b in e['r']:
            a = dt.date.fromisoformat(a); b = dt.date.fromisoformat(b)
            a = max(a, first); b = min(b, last)
            if a <= b: days.append([a.day, b.day])
        if not days: continue
        item = {'id': e['id'], 't': e['t'], 'c': e['c'], 'ct': e['ct'], 'v': e['v'], 'u': e['u'], 'days': days,
                's': e['r'][0][0], 'e': e['r'][-1][1]}
        span = (dt.date.fromisoformat(e['r'][-1][1]) - dt.date.fromisoformat(e['r'][0][0])).days
        (m['long'] if span >= 15 and len(e['r']) == 1 else m['events']).append(item)
    for ym, name, when, u in fh['major_tba']:
        if ym == f'{Y}-{n:02d}': m['tba'].append({'t': name, 'w': when, 'u': u})
    months[str(n)] = m
out = {'fetched': mg.get('fetched'), 'source': mg.get('source'), 'months': months, 'always': always}
(R / 'data' / f'calendar_{Y}.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('calendar', {k: (len(v['events']), len(v['long'])) for k, v in months.items()}, 'always', len(always))
