#!/usr/bin/env python3
"""Generate the month pages (/when-to-go/macao-in-<month>-<year>.html for each year),
the index /when-to-go/ and the homepage "This month / Next month" data file.

The homepage block picks the current and next month in the browser (js/when-to-go.js),
so it stays correct all year without a rebuild. Edit months_2027.json once a year.

Usage: python3 build_months.py <repo> [years, e.g. 2026,2027]  (needs data/months_<y>.json, calendar_<y>.json, festivals_holidays_<y>.json)
"""
import sys, json, pathlib, html as H, re

R = pathlib.Path(sys.argv[1]).resolve()
YEARS = [int(y) for y in sys.argv[2].split(',')] if len(sys.argv) > 2 else [2026, 2027]
LATEST = max(YEARS)
S = 'https://www.meetmacao.com'
OUT = R / 'when-to-go'
OUT.mkdir(exist_ok=True)
TODAY = '2027-01-02'
PERSON = {"@type": "Person", "@id": S + "/sean/#person", "name": "Sean Own", "alternateName": "OWN ZHEN XUAN", "url": S + "/sean/",
          "image": S + "/avatar.jpg", "sameAs": ["https://seanown.org/", "https://macaotube.org/", "https://x.com/MacaoTube",
          "https://www.youtube.com/@macaotube_org", "https://www.tiktok.com/@macaotube", "https://www.threads.com/@macaotube",
          "https://www.instagram.com/macaotube/"]}
WEBSITE = {"@type": "WebSite", "@id": S + "/#website", "name": "Meet Macao", "url": S + "/", "inLanguage": "en"}
e = H.escape

tpl = (R / 'itineraries' / 'world-heritage-walk.html').read_text(encoding='utf-8')
tpl = re.sub(r'<script type="application/ld\+json"><!-- ld:seo-2027-01-02 -->.*?</script>', '', tpl, flags=re.S)

def page(slug, title, desc, eyebrow, h1, badge, body, ld):
    t = tpl
    t = re.sub(r'<title>.*?</title>', f'<title>{e(title)}</title>', t, count=1)
    t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc, quote=True)}">', t, count=1)
    t = t.replace('World Heritage Walk &mdash; Macao Itinerary by Meet Macao', e(title))
    t = re.sub(r'content="World Heritage Walk: a step-by-step Macao route with transport notes and food stops\."', f'content="{e(desc, quote=True)}"', t)
    url = f'{S}/when-to-go/{slug}'
    t = t.replace('https://www.meetmacao.com/itineraries/world-heritage-walk.html', url)
    t = t.replace('href="index.html">Macao Itineraries</a>', 'href="index.html">When to go: Macao by month</a>')
    t = t.replace('<h1 class="display">World Heritage Walk</h1>', f'<h1 class="display">{h1}</h1>')
    t = t.replace('<p class="lede">A half-day walk through the Historic Centre of Macao, inscribed by UNESCO in 2005.</p>', body['lede'])
    t = re.sub(r'<p class="qa-lastup">.*?</p>', badge, t, count=1, flags=re.S)
    t = re.sub(r'<ol class="tl">.*?</ol>', body['html'], t, count=1, flags=re.S)
    t = t.replace('</head>', '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [PERSON, WEBSITE] + ld}, ensure_ascii=False, separators=(',', ':')) + '</script></head>', 1)
    t = t.replace('<link rel="stylesheet" href="../css/qa-v2.css">', '<link rel="stylesheet" href="../css/qa-v2.css"><link rel="stylesheet" href="../css/when-to-go.css">', 1)
    t = re.sub(r'\n\s*<section class="qa-sources">.*?</article>', '\n</article>', t, count=1, flags=re.S)
    t = t.replace('</body>', '<script src="../js/when-to-go-calendar.js"></script><script src="../js/video-embed.js" defer></script></body>', 1)
    (OUT / slug).write_text(t, encoding='utf-8')
    return url

def crumb(url, name):
    return {"@type": "BreadcrumbList", "@id": url + "#breadcrumb", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Meet Macao", "item": S + "/"},
        {"@type": "ListItem", "position": 2, "name": "When to go", "item": S + "/when-to-go/"},
        {"@type": "ListItem", "position": 3, "name": name}]}

def rows(pairs, k):
    if not pairs:
        return f'<p class="wtg-none">No {k} in this month.</p>'
    return '<ul class="wtg-list">' + ''.join(f'<li><b>{e(a)}</b> {e(b)}</li>' for a, b in pairs) + '</ul>'

CAL = None
CALY = LATEST
CATN = {'fest': 'Festivities', 'stage': 'Stage & music', 'expo': 'Exhibition', 'exp': 'Experience', 'heritage': 'Culture', 'food': 'Food & market'}
WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
import datetime as _dt
def fmtday(d):
    d = _dt.date.fromisoformat(d)
    return f'{d.day} {d:%b}'

def cal_html(n):
    """Day-by-day calendar for month n, plus long-running shows and events still to be dated."""
    if not CAL: return '', []
    cm = CAL['months'][str(n)]
    hol = {h['day']: h for h in cm['holidays']}
    fes = {}
    for f in cm['festivals']: fes.setdefault(f['day'], []).append(f)
    byday = {}
    for ev in cm['events']:
        for a, b in ev['days']:
            for d in range(a, b + 1):
                byday.setdefault(d, []).append(ev)
    cells = ['<div class="cal-day cal-out" aria-hidden="true"></div>'] * cm['first_weekday']
    for d in range(1, cm['days'] + 1):
        items = byday.get(d, [])
        cls = 'cal-day'
        wd = (cm['first_weekday'] + d - 1) % 7
        if wd in (0, 6): cls += ' cal-we'
        if d in hol: cls += ' cal-hol'
        c = [f'<div class="{cls}" id="d{n}-{d}"><span class="cal-n">{d}</span>']
        if d in hol:
            c.append(f'<span class="cal-h">{e(hol[d]["n"])}{" (afternoon off)" if hol[d]["k"] else ""}</span>')
        for f in fes.get(d, []):
            nm = e(f['n'])
            c.append(f'<a class="cal-f" href="{f["u"]}" target="_blank" rel="noopener">{nm}</a>' if f['u'] else f'<span class="cal-f">{nm}</span>')
        for i, ev in enumerate(items):
            u, tt = e(ev['u']), e(ev['t'])
            more = ' cal-x' if i >= 2 else ''
            c.append(f'<a class="cal-ev c-{ev["c"]}{more}" href="{u}" target="_blank" rel="noopener" title="{tt} at {e(ev["v"])}">'
                     f'<i>{CATN[ev["c"]]}</i>{tt}</a>')
        if len(items) > 2:
            c.append(f'<button type="button" class="cal-more" aria-label="Show all {len(items)} events on {d}">+{len(items)-2} more</button>')
        c.append('</div>')
        cells.append(''.join(c))
    grid = '<div class="cal-grid">' + ''.join(cells) + '</div>'
    head = '<div class="cal-head">' + ''.join(f'<span>{w}</span>' for w in WD) + '</div>'
    filt = ('<div class="cal-filter" role="group" aria-label="Filter by type">' +
            ''.join(f'<button type="button" data-c="{k}" aria-pressed="{str(v).lower()}" class="on">{"All" if k=="all" else CATN[k]}</button>'
                    for k, v in [('all', 1), ('fest', 1), ('stage', 1), ('expo', 1), ('exp', 1), ('food', 1), ('heritage', 1)]) + '</div>')
    long_ = ''.join(f'<li><a href="{e(ev["u"])}" target="_blank" rel="noopener">{e(ev["t"])}</a> <small>{CATN[ev["c"]]} &middot; {e(ev["v"])} &middot; until {fmtday(ev["e"])}</small></li>' for ev in sorted(cm['long'], key=lambda x: x['e']))
    tba = ''.join(f'<li><b>{e(x["t"])}</b> {e(x["w"])} &middot; <a href="{x["u"]}" target="_blank" rel="noopener">official page</a></li>' for x in cm['tba'])
    n_ev = len(cm['events']) + len(cm['long'])
    html_ = (f'<h2 class="wtg-h">What\'s on in {_dt.date(CALY, n, 1):%B} {CALY}, day by day</h2>'
             f'<p class="cal-intro">{n_ev} events from the official Macao Government Tourism Office listings, plus public holidays and the festivals that fall in {_dt.date(CALY, n, 1):%B}. Tap a day to see everything on it.</p>'
             + filt + head + grid +
             '<p class="cal-key"><span class="k-hol"></span> public holiday <span class="k-f"></span> festival <span class="k-ev"></span> event &middot; times and venues are on the official listing; check before you go.</p>')
    if long_:
        html_ += f'<h3 class="wtg-h3">On for most of {_dt.date(CALY, n, 1):%B}</h3><ul class="wtg-list cal-long">{long_}</ul>'
    if tba:
        html_ += f'<h3 class="wtg-h3">Big events this month, dates to be confirmed</h3><ul class="wtg-list">{tba}</ul>'
    ld = []
    for f in cm['festivals']:
        ld.append({"@type": "Event", "name": f['n'], "startDate": f['d'], "endDate": f['d'], "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                   "location": {"@type": "Place", "name": "Macao", "address": {"@type": "PostalAddress", "addressLocality": "Macao", "addressCountry": "MO"}}})
    for ev in cm['events'] + cm['long']:
        ld.append({"@type": "Event", "name": ev['t'], "startDate": ev['s'], "endDate": ev['e'], "url": ev['u'],
                   "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                   "location": {"@type": "Place", "name": ev['v'] or "Macao", "address": {"@type": "PostalAddress", "addressLocality": "Macao", "addressCountry": "MO"}}})
    return html_, ld

def always_html():
    if not CAL: return ''
    g = {}
    for a in CAL['always']: g.setdefault(a['ct'], []).append(a)
    out = f'<h2 class="wtg-h">Always on in Macao</h2><p>Museums, theme parks and experiences that run all year, straight from the tourism office list. Opening hours change; check each listing.</p>'
    for k, items in g.items():
        out += f'<h3 class="wtg-h3">{e(k)}</h3><ul class="wtg-list">{""}</ul>'.replace('></ul>', '>' + ''.join(f'<li><a href="{e(a["u"])}" target="_blank" rel="noopener">{e(a["t"])}</a> <small>{e(a["v"])}</small></li>' for a in items) + '</ul>')
    return out


def slug_of(m, y):
    return f'macao-in-{m["name"].lower()}-{y}.html'

def load_year(y):
    global CAL, CALY
    data = json.load(open(R / 'data' / f'months_{y}.json', encoding='utf-8'))
    cf = R / 'data' / f'calendar_{y}.json'
    CAL = json.load(open(cf, encoding='utf-8')) if cf.exists() else None
    CALY = y
    fh = json.load(open(R / 'data' / f'festivals_holidays_{y}.json', encoding='utf-8'))
    return data, fh

urls = {}
meta = []
for y in YEARS:
    for m in load_year(y)[0]['months']:
        urls[(y, m['n'])] = f"{S}/when-to-go/{slug_of(m, y)}"

def nav_html(y, n):
    items = []
    pv = (y, n - 1) if n > 1 else (y - 1, 12)
    nx = (y, n + 1) if n < 12 else (y + 1, 1)
    if pv in urls:
        d = _dt.date(pv[0], pv[1], 1); s = slug_of({"name": d.strftime("%B")}, pv[0])
        items.append('<a class="cal-nav-a" href="' + s + '">&larr; ' + d.strftime("%B %Y") + '</a>')
    else:
        items.append('<span></span>')
    items.append('<a class="cal-nav-a cal-nav-i" href="index.html">All months</a>')
    if nx in urls:
        d = _dt.date(nx[0], nx[1], 1); s = slug_of({"name": d.strftime("%B")}, nx[0])
        items.append('<a class="cal-nav-a" href="' + s + '">' + d.strftime("%B %Y") + ' &rarr;</a>')
    else:
        items.append('<span></span>')
    return '<nav class="cal-nav" aria-label="Month">' + ''.join(items) + '</nav>'


MV = json.loads((R / 'data' / 'month_videos_2027.json').read_text(encoding='utf-8')) if (R / 'data' / 'month_videos_2027.json').exists() else {}
MONTHS_EN = ['January','February','March','April','May','June','July','August','September','October','November','December']
MT_UTM = '?utm_source=meetmacao&utm_medium=referral&utm_campaign=when_to_go'
def esc_a(s):
    return H.escape(s, quote=True)
def vid_html(y, n):
    vs = MV.get(str(n), []) if y == LATEST else []
    if not vs:
        return ''
    main = [v for v in vs if not v.get('also')][:2] or vs[:2]
    mt = f'https://macaotube.org/whats-on/{MONTHS_EN[n - 1].lower()}-{y}/{MT_UTM}'
    cells = ''
    for v in main:
        u = f'https://www.youtube.com/watch?v={v["id"]}&utm_source=meetmacao&utm_medium=referral&utm_campaign=when_to_go'
        cells += (f'<figure class="wtg-vid"><button type="button" class="vid-embed" data-id="{esc_a(v["id"])}" aria-label="Play: {esc_a(v["title"])}">'
                  f'<img src="https://i.ytimg.com/vi/{esc_a(v["id"])}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360">'
                  f'<span class="vid-play" aria-hidden="true"></span></button>'
                  f'<figcaption><a href="{u}" rel="noopener">{e(v["title"])}</a>'
                  f'<small>{e(v["channel"])} &middot; on MacaoTube</small></figcaption></figure>')
    lead = ('' if not any(v.get('also') for v in main) else
            f'<p class="wtg-vid-note">Nothing filmed for {MONTHS_EN[n - 1]} {y} yet, so here are two recent videos from MacaoTube.</p>')
    return (f'<h2 class="wtg-h" id="watch">Watch Macao in {MONTHS_EN[n - 1]} on video</h2>'
            f'<p class="wtg-vid-intro">Two videos from <a href="https://macaotube.org/{MT_UTM[1:]}">MacaoTube</a>, my video site for people coming to Macao. Play them here, or '
            f'<a href="{mt}">see every {MONTHS_EN[n - 1]} {y} video on MacaoTube</a>.</p>{lead}'
            f'<div class="wtg-vids">' + cells + '</div>')

def vid_ld(y, n, slug):
    vs = MV.get(str(n), []) if y == LATEST else []
    if not vs:
        return []
    main = [v for v in vs if not v.get('also')][:2] or vs[:2]
    items = []
    for i, v in enumerate(main):
        vid = v['id']
        items.append({"@type": "VideoObject", "@id": f'https://www.youtube.com/watch?v={vid}',
                      "name": v['title'], "url": f'https://www.youtube.com/watch?v={vid}',
                      "embedUrl": f'https://www.youtube-nocookie.com/embed/{vid}',
                      "thumbnailUrl": f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg',
                      "uploadDate": v['published'], "inLanguage": "en", "isFamilyFriendly": True,
                      "publisher": {"@type": "Organization", "name": v['channel']},
                      "partOfSeries": {"@type": "CreativeWorkSeries", "name": "MacaoTube", "url": "https://macaotube.org/"}})
    return items

for y in YEARS:
    data, fh = load_year(y)
    for m in data['months']:
        load_year(y)
        slug = slug_of(m, y)
        name = f'Macao in {m["name"]} {y}'
        mh = m['name']
        past = y < LATEST
        calh, calld = cal_html(m['n'])
        nav = nav_html(y, m['n'])
        if past:
            hol_rows = []
            for d, hn, k in fh['holidays']:
                dd = _dt.date.fromisoformat(d)
                if dd.month == m['n']:
                    hol_rows.append((dd.strftime('%-d %b') + (' (afternoon)' if k else ''), hn))
            hol = rows(hol_rows, "public holidays") + '<p class="wtg-none">Festivals and big events that fell in this month are in the calendar above.</p>'
            fest = ''
        else:
            hol = rows(m['holidays'], "public holidays")
            fest = '<h3 class="wtg-h3">Major festivals and celebrations</h3>' + rows(m['events'], "big events")
        src = ("Event and festival listings adapted from the Macao Government Tourism Office (What's On, Event Calendar)"
               + ('' if past else ' and the Cultural Affairs Bureau') +
               ", last checked 2 January 2027; always confirm times and venues on the official page. Weather figures: monthly averages from the "
               "Macao Meteorological and Geophysical Bureau (1987 to present). Holidays: Government of the Macao SAR public holiday table. Lunar festivals move every year.")
        before = '<h2 class="wtg-h">Before you come</h2><ul class="wtg-list"><li><a href="index.html">Every month compared</a></li>'
        if not past:
            before += '<li><a href="../whats-new/index.html">What&#39;s new and changed in Macao right now</a></li>'
        before += '<li><a href="../itineraries/index.html">1, 2 and 3 day itineraries</a></li><li><a href="https://macaotube.org/topics/festivals/">Watch Macao on MacaoTube</a></li></ul>'
        tips = ''.join(f"<li>{e(x)}</li>" for x in m["tips"])
        h = (nav +
             f'<section class="wtg-snap"><div class="wtg-stat"><span class="wtg-num">{m["tmax"]}°C</span><small>average high</small></div>'
             f'<div class="wtg-stat"><span class="wtg-num">{m["tmean"]}°C</span><small>average</small></div>'
             f'<div class="wtg-stat"><span class="wtg-num">{m["tmin"]}°C</span><small>average low</small></div>'
             f'<div class="wtg-stat"><span class="wtg-num">{m["rh"]}%</span><small>humidity</small></div>'
             f'<div class="wtg-stat"><span class="wtg-num wtg-sm">{e(m["rain"])}</span><small>rain</small></div></section>' +
             calh +
             f'<h2 class="wtg-h">Public holidays and long weekends</h2>{hol}{fest}'
             f'<h2 class="wtg-h">Crowds and prices</h2><p>{e(m["crowds"])}</p>'
             f'<h2 class="wtg-h">Weather in {mh}</h2><p>{e(m["weather"])}</p>'
             f'<h2 class="wtg-h">My take for {mh}</h2><div class="wtg-take"><ul>{tips}</ul></div>' + vid_html(y, m['n']) +
             ('' if past else always_html()) +
             f'<p class="wtg-src">{e(src)}</p>' + before + nav)
        desc = f'Macao in {mh} {y}: {m["tmean"]}°C average, {m["rain"]}, public holidays, a day-by-day event calendar and crowds.'
        badge = ('<p class="qa-lastup">&#10003; Past month, events listed for reference &middot; holidays checked against gov.mo</p>' if past else
                 '<p class="qa-lastup">&#10003; Updated <time datetime="2027-01-02">2 January 2027</time> &middot; 2027 holidays checked against gov.mo &middot; events from MGTO What&#39;s On</p>')
        lede = f'<p class="lede">{e(m["season"])}. {e(m["weather"].split(":")[0])} Here is what {mh} in Macao looks like, who else will be there, and what I would do with your days.</p>'
        urls[(y, m['n'])] = page(slug, f'{name}: weather, holidays and events', desc, f'{mh} {y} &middot; {e(m["season"])}',
            f'Macao in {mh} {y}', badge, {'lede': lede, 'html': h},
            [crumb(f'{S}/when-to-go/{slug}', name)] + calld + vid_ld(y, m['n'], slug) + [{"@type": "Article", "@id": f'{S}/when-to-go/{slug}#article', "url": f'{S}/when-to-go/{slug}',
             "headline": f'{name}: weather, holidays and events', "description": desc, "inLanguage": "en", "dateModified": TODAY,
             "author": {"@id": S + "/sean/#person"}, "publisher": {"@id": S + "/sean/#person"}, "isPartOf": {"@id": S + "/#website"},
             "about": {"@type": "Place", "name": "Macao", "alternateName": "Macau"},
             "spatialCoverage": {"@type": "Place", "name": "Macao"},
             "temporalCoverage": f'{y}-{m["n"]:02d}'}])
        meta.append((y, m['n'], m['name'], m['tmean'], m['season'], urls[(y, m['n'])]))

# index
secs = ''
for y in sorted(set(p[0] for p in meta), reverse=True):
    cards = ''.join(f'<a class="wtg-card" data-m="{p[1]}" data-y="{p[0]}" href="{p[5].split("/")[-1]}"><span class="wtg-m">{e(p[2])} {p[0]}</span>'
                    f'<span class="wtg-t">{p[3]}°C &middot; {e(p[4])}</span><span class="wtg-badge"></span></a>' for p in meta if p[0] == y)
    secs += f'<h2 class="wtg-h">{y}</h2>' + ('<p>Looking back: the <a href="../macau-2026-events.html">2026 events archive</a>.</p>' if y < LATEST else '') + f'<div class="wtg-grid">{cards}</div>'
idx_h = ('<p class="wtg-lead">Open any month to see it day by day: public holidays, festivals, concerts, exhibitions and the big events, '
         'from the official Macao Government Tourism Office listings. Arrows on each month page move you to the month before or after.</p>'
         + secs + '<p class="wtg-src">The badges show this month and next month, worked out from the date on your device.</p>')
page('index.html', 'When to Go: Macao Month by Month (2026 and 2027)', 'Weather, public holidays and a day-by-day event calendar for every month of 2026 and 2027 in Macao, from someone who lives here.',
     'When to go', 'Macao month by month', '<p class="qa-lastup">&#10003; Updated <time datetime="2027-01-02">2 January 2027</time> &middot; events from MGTO What&#39;s On</p>',
     {'lede': '<p class="lede">Macao has no bad month, but it has very different months. Pick a month to see the weather, the holidays, every event on the official calendar, and what I would do with your days.</p>', 'html': idx_h},
     [crumb(f'{S}/when-to-go/', 'When to Go'), {"@type": "CollectionPage", "@id": f'{S}/when-to-go/#webpage', "url": f'{S}/when-to-go/',
      "name": "When to Go: Macao Month by Month (2026 and 2027)", "inLanguage": "en", "isPartOf": {"@id": S + "/#website"}, "author": {"@id": S + "/sean/#person"},
      "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f'Macao in {p[2]} {p[0]}', "url": p[5]} for i, p in enumerate(meta)]}}])

# homepage data for js/when-to-go.js
(R / 'js').mkdir(exist_ok=True)
(R / 'js' / 'when-to-go-data.js').write_text('window.WTG=' + json.dumps(
    [{"n": n, "name": nm, "t": tm, "s": se, "u": '/when-to-go/' + urls[(y, n)].split('/')[-1]} for (y, n, nm, tm, se, _) in meta if y == LATEST],
    ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
# index badges (this month / next month)
js = ('<script>(function(){var d=new Date(),y=d.getFullYear(),m=d.getMonth()+1,nx=m==12?0:m+1;if(y!==' + str(LATEST) + ')return;'
      'document.querySelectorAll(".wtg-card[data-m]").forEach(function(c){var k=+c.dataset.m,b=c.querySelector(".wtg-badge");if(+c.dataset.y!==y)return;'
      'if(k===m){c.classList.add("is-this");b.textContent="This month";}else if(k===nx){c.classList.add("is-next");b.textContent="Next month";}});})();</script>')
p_ = OUT / 'index.html'; p_.write_text(p_.read_text(encoding='utf-8').replace('</body>', js + '</body>', 1), encoding='utf-8')
print('months', len(urls), 'urls')
