#!/usr/bin/env python3
"""Pick the best MacaoTube videos for each month of 2027 and write data/month_videos_2027.json.

Input:  data/mt_ranked.json  (snapshot of the MacaoTube repo's data/ranked.json, produced by rerank.py)
Output: data/month_videos_2027.json  (copied into the MacaoTube repo so both sites show the same picks)

Usage: python3 scripts/build_month_videos.py <repo>
"""
import json, re, sys, datetime as dt
from pathlib import Path

R = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
vids = json.loads((R / 'data' / 'mt_ranked.json').read_text(encoding='utf-8'))
KEY = {1: r'new year|countdown|light up|lights of macao|幻彩耀濠江|christmas|winter|露營|nye',
       2: r'chinese new year|lunar new year|\bcny\b|農曆新年|新春|lantern|lion dance|parade|春節|red packet',
       3: r'parade|巡遊|easter|gastronomy|美食之都',
       4: r'easter|ching ming|清明|spring walk|azalea',
       5: r'a-ma|媽祖|buddha|佛誕|drunken dragon|醉龍|f[aá]tima|arts festival|藝術節|museum|博物館',
       6: r'dragon boat|龍舟',
       7: r'na tcha|哪吒|water park|水上樂園|theme park|skypark|bungee|macau tower|澳門塔',
       8: r'hungry ghost|盂蘭|kuan tai|關帝|theme park|water park|水上樂園',
       9: r'fireworks|煙花|mid-autumn|中秋|mooncake|月餅|lantern',
       10: r'fireworks|煙花|music festival|音樂節|concert|演唱會|orchestra',
       11: r'grand prix|大賽車|race week|motorsport|food festival|美食節',
       12: r'light up|幻彩耀濠江|christmas|聖誕|winter|new year|countdown'}
TOPIC = {11: 'Grand Prix'}
MO = re.compile(r'macau|macao|澳門|taipa|氹仔|coloane|路環|cotai|路氹|senado|議事亭|ruins|st\.? paul|大三巴|a-?ma temple|媽閣|g[uú]ia|東望洋|venetian|威尼斯人|wynn|永利|galaxy|銀河|melco|新濠|mgm|美高梅|sands|金沙|londoner|倫敦人|parisian|巴黎人|studio city|新濠影滙|grand lisboa|葡京', re.I)
now = dt.date(2027, 1, 2)
# English titles written by Meet Macao for official videos with Chinese original titles
_tf = R / 'data' / 'video_titles_en.json'
EN = {k: v for k, v in json.loads(_tf.read_text(encoding='utf-8')).items() if not k.startswith('_')} if _tf.exists() else {}
_cf = R / 'data' / 'channel_names_en.json'
CH = {k: v for k, v in json.loads(_cf.read_text(encoding='utf-8')).items() if not k.startswith('_')} if _cf.exists() else {}
def ch_name(v):
    return CH.get(v['channel'], v['channel'])
def en_title(v):
    """Display title and whether it is our English title."""
    if v['id'] in EN:
        return EN[v['id']], True
    return v['title'].strip(), False
def english(v):
    return v.get('lang') == 'English' and not CJK.search(v['title']) or v['id'] in EN
CJK = re.compile(r'[\u3000-\u303f\u3400-\u9fff\uf900-\ufaff\uff00-\uffef\u3040-\u30ff\uac00-\ud7af]')  # Meet Macao is English-only (see LANG too): no Chinese/Japanese/Korean titles
BAD = re.compile(r'\blive\b.*(toto|slot|gambl|casino)|(toto|slot|jackpot)|scam|vs\s|\bEASL\b|game highlights|match ?day|full (game|match)|vlog.*10 hours|full (movie|album)|fan ?meet|casa de macau usa|\bsa\b|\bmundo\b|\bbakit\b|\bnamin\b|duck (dash|race)', re.I)
out = {}
USED = set()  # each video appears in one month only (earliest match wins)
for n in range(1, 13):
    rx = re.compile(KEY[n], re.I)
    cands = []
    for v in vids:
        if BAD.search(v['title']) or not english(v):
            continue
        t = rx.search(v['title'])
        if not t:
            continue
        if n not in (1, 2) and re.search(r'chinese new year|lunar new year|農曆|新春|spring festival', v['title'], re.I):
            continue
        if not (v.get('official') or MO.search(v['title'])):
            continue
        s = 4
        if TOPIC.get(n) and v.get('topic') == TOPIC[n]: s += 4
        if v.get('official'): s += 1
        if v['id'] in EN: s += 3          # official videos we have given English titles
        if v.get('lang') == 'English': s += 1
        pub = dt.date.fromisoformat(v['published'][:10])
        if (now - pub).days < 1000: s += 1
        if not s:
            continue
        try:
            secs = int(v['seconds'] or 0)
        except ValueError:
            secs = 0
        if secs < 60: s -= 2          # skip very short clips
        if v.get('topic') in ('Festivals & events', 'Grand Prix', 'Arts & music', 'Traditions & local life', 'Heritage & history'): s += 1
        s += min(int(v['views'] or 0), 5_000_000) / 5_000_000
        cands.append((s, pub, v))
    cands.sort(key=lambda x: (-x[0], -x[1].toordinal()))
    pick, chans = [], set()
    for s, pub, v in cands:
        if v['channel'] in chans or v['id'] in USED:
            continue
        _t, _tr = en_title(v)
        pick.append({'id': v['id'], 'title': _t, 'channel': ch_name(v), 'tr': _tr,
                     'published': v['published'][:10], 'official': bool(v.get('official')), 'views': int(v['views'] or 0)})
        chans.add(v['channel'])
        if len(pick) == 4:
            break
    if len(pick) < 3:
        pool = [v for v in vids if v.get('lang') == 'English' and not v['short'] and v['topic'] in
                ('Festivals & events', 'Travel & sights', 'Casinos & shows', 'Arts & music')
                and not BAD.search(v['title']) and english(v) and (v.get('official') or MO.search(v['title'])) and v['channel'] not in chans
                and v['id'] not in USED and v['id'] not in {x['id'] for x in pick}]
        pool.sort(key=lambda v: (bool(re.search(r'[\u4e00-\u9fff]', v['title'])), -int(v.get('official', 'False') == 'True'), -dt.date.fromisoformat(v['published'][:10]).toordinal()))
        for v in pool[:3 - len(pick)]:
            _t, _tr = en_title(v)
            pick.append({'id': v['id'], 'title': _t, 'channel': ch_name(v), 'tr': _tr, 'published': v['published'][:10],
                         'official': bool(v.get('official')), 'views': int(v['views'] or 0), 'also': True})
            chans.add(v['channel'])
    USED.update(x['id'] for x in pick)
    out[str(n)] = pick
(R / 'data' / 'month_videos_2027.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print({k: [x['title'][:40] for x in v[:2]] for k, v in out.items()})
