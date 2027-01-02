#!/usr/bin/env python3
"""Generate the month pages (/when-to-go/macao-in-<month>-2027.html, 12 pages),
the index /when-to-go/ and the homepage "This month / Next month" data file.

The homepage block picks the current and next month in the browser (js/when-to-go.js),
so it stays correct all year without a rebuild. Edit months_2027.json once a year.

Usage: python3 build_months.py <repo> <months_2027.json>
"""
import sys, json, pathlib, html as H, re

R = pathlib.Path(sys.argv[1]).resolve()
DATA = json.load(open(sys.argv[2] if len(sys.argv) > 2 else R / 'data' / 'months_2027.json'))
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
    t = t.replace('</body>', '<script src="../js/when-to-go-calendar.js"></script></body>', 1)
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

CAL = json.load(open(str(R / 'data' / 'calendar_2027.json'), encoding='utf-8')) if (R / 'data' / 'calendar_2027.json').exists() else None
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
    html_ = (f'<h2 class="wtg-h">What\'s on in {_dt.date(2027, n, 1):%B} 2027, day by day</h2>'
             f'<p class="cal-intro">{n_ev} events from the official Macao Government Tourism Office listings, plus public holidays and the festivals that fall in {_dt.date(2027, n, 1):%B}. Tap a day to see everything on it.</p>'
             + filt + head + grid +
             '<p class="cal-key"><span class="k-hol"></span> public holiday <span class="k-f"></span> festival <span class="k-ev"></span> event &middot; times and venues are on the official listing; check before you go.</p>')
    if long_:
        html_ += f'<h3 class="wtg-h3">On for most of {_dt.date(2027, n, 1):%B}</h3><ul class="wtg-list cal-long">{long_}</ul>'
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

months = DATA['months']
urls = {}
for m in months:
    slug = f'macao-in-{m["name"].lower()}-2027.html'
    name = f'Macao in {m["name"]} 2027'
    qa = ''.join(f'<li><a href="../macau-qa/{q}.html">See the answer</a></li>' for q in m.get('qa', []))
    mh = m['name']
    calh, calld = cal_html(m['n'])
    h = f'''
<section class="wtg-snap">
  <div class="wtg-stat"><span class="wtg-num">{m["tmax"]}°C</span><small>average high</small></div>
  <div class="wtg-stat"><span class="wtg-num">{m["tmean"]}°C</span><small>average</small></div>
  <div class="wtg-stat"><span class="wtg-num">{m["tmin"]}°C</span><small>average low</small></div>
  <div class="wtg-stat"><span class="wtg-num">{m["rh"]}%</span><small>humidity</small></div>
  <div class="wtg-stat"><span class="wtg-num wtg-sm">{e(m["rain"])}</span><small>rain</small></div>
</section>
<h2 class="wtg-h">Weather in {mh} 2027</h2><p>{e(m["weather"])}</p>
{calh}
<h2 class="wtg-h">Public holidays and long weekends</h2>{rows(m["holidays"], "public holidays")}
<h3 class="wtg-h3">Major festivals and celebrations</h3>{rows(m["events"], "big events")}
<h2 class="wtg-h">Crowds and prices</h2><p>{e(m["crowds"])}</p>
<h2 class="wtg-h">My take for {mh}</h2><div class="wtg-take"><ul>{''.join(f"<li>{e(t)}</li>" for t in m["tips"])}</ul></div>
<h2 class="wtg-h">Before you come</h2><ul class="wtg-list"><li><a href="index.html">Every month of 2027 compared</a></li><li><a href="../whats-new/index.html">What's new and changed in Macao right now</a></li><li><a href="../itineraries/index.html">1, 2 and 3 day itineraries</a></li><li><a href="https://macaotube.org/topics/festivals/">Watch {mh} in Macao on MacaoTube</a></li></ul>
{always_html()}
<p class="wtg-src">Event and festival listings adapted from the Macao Government Tourism Office (What's On and Event Calendar), last checked 2 January 2027; always confirm times and venues on the official page. Weather figures: monthly averages from the Macao Meteorological and Geophysical Bureau (1987 to present). Holidays: Government of the Macao SAR, 2027 public holiday table. Events: Macao Government Tourism Office calendar. Lunar festivals move every year; check the date with MGTO before you book around them.</p>
'''
    desc = f'Macao in {mh} 2027: {m["tmean"]}°C average, {m["rain"]}, public holidays, events and crowds, from someone who lives here.'
    urls[m['n']] = page(slug, f'{name}: weather, holidays and events', desc, f'{mh} 2027 &middot; {e(m["season"])}',
        f'Macao in {mh} 2027',
        '<p class="qa-lastup">&#10003; Updated <time datetime="2027-01-02">2 January 2027</time> &middot; 2027 holidays checked against gov.mo</p>',
        {'lede': f'<p class="lede">{e(m["season"])}. {e(m["weather"].split(":")[0])} Here is what {mh} looks like, who else will be there, and what I would do with your days.</p>', 'html': h},
        [crumb(f'{S}/when-to-go/{slug}', name)] + calld + [{"@type": "Article", "@id": f'{S}/when-to-go/{slug}#article', "url": f'{S}/when-to-go/{slug}',
         "headline": f'{name}: weather, holidays and events', "description": desc, "inLanguage": "en", "dateModified": TODAY,
         "author": {"@id": S + "/sean/#person"}, "publisher": {"@id": S + "/sean/#person"}, "isPartOf": {"@id": S + "/#website"},
         "about": {"@type": "Place", "name": "Macao", "alternateName": "Macau"},
         "spatialCoverage": {"@type": "Place", "name": "Macao"},
         "temporalCoverage": f'2027-{m["n"]:02d}'}])

# index
cards = ''.join(f'<a class="wtg-card" data-m="{m["n"]}" href="{urls[m["n"]].split("/")[-1]}"><span class="wtg-m">{e(m["name"])}</span>'
                f'<span class="wtg-t">{m["tmean"]}°C &middot; {e(m["season"])}</span><span class="wtg-badge"></span></a>' for m in months)
idx_h = f'<h2 class="wtg-h">Month by month, 2027</h2><div class="wtg-grid">{cards}</div><p class="wtg-src">The badges show this month and next month, worked out from the date on your device.</p>'
page('index.html', 'When to Go: Macao Month by Month (2027)', 'Weather, public holidays, events and crowds for every month of 2027 in Macao, from someone who lives here.',
     'When to go', 'Macao month by month, 2027', '<p class="qa-lastup">&#10003; Updated <time datetime="2027-01-02">2 January 2027</time> &middot; 2027 holidays checked against gov.mo</p>',
     {'lede': '<p class="lede">Macao has no bad month, but it has very different months. Here is each month of 2027: weather, holidays, events and crowds, plus what I would do with your days.</p>', 'html': idx_h},
     [crumb(f'{S}/when-to-go/', 'When to Go'), {"@type": "CollectionPage", "@id": f'{S}/when-to-go/#webpage', "url": f'{S}/when-to-go/',
      "name": "When to Go: Macao Month by Month (2027)", "inLanguage": "en", "isPartOf": {"@id": S + "/#website"}, "author": {"@id": S + "/sean/#person"},
      "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": m['n'], "name": f'Macao in {m["name"]} 2027', "url": urls[m['n']]} for m in months]}}])

# homepage data for js/when-to-go.js
(R / 'js').mkdir(exist_ok=True)
(R / 'js' / 'when-to-go-data.js').write_text('window.WTG=' + json.dumps([{"n": m['n'], "name": m['name'], "t": m['tmean'], "s": m['season'], "u": '/when-to-go/' + urls[m['n']].split('/')[-1]} for m in months], ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
# index badges (this month / next month)
js = '<script>(function(){var d=new Date(),y=d.getFullYear(),m=d.getMonth()+1,nx=m==12?0:m+1;if(y!==2027)return;document.querySelectorAll(".wtg-card[data-m]").forEach(function(c){var k=+c.dataset.m,b=c.querySelector(".wtg-badge");if(k===m){c.classList.add("is-this");b.textContent="This month";}else if(k===nx){c.classList.add("is-next");b.textContent="Next month";}});})();</script>'
p_ = OUT / 'index.html'; p_.write_text(p_.read_text(encoding='utf-8').replace('</body>', js + '</body>', 1), encoding='utf-8')
print('months', len(urls), 'urls')
