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

months = DATA['months']
urls = {}
for m in months:
    slug = f'macao-in-{m["name"].lower()}-2027.html'
    name = f'Macao in {m["name"]} 2027'
    qa = ''.join(f'<li><a href="../macau-qa/{q}.html">See the answer</a></li>' for q in m.get('qa', []))
    mh = m['name']
    h = f'''
<section class="wtg-snap">
  <div class="wtg-stat"><span class="wtg-num">{m["tmax"]}°C</span><small>average high</small></div>
  <div class="wtg-stat"><span class="wtg-num">{m["tmean"]}°C</span><small>average</small></div>
  <div class="wtg-stat"><span class="wtg-num">{m["tmin"]}°C</span><small>average low</small></div>
  <div class="wtg-stat"><span class="wtg-num">{m["rh"]}%</span><small>humidity</small></div>
  <div class="wtg-stat"><span class="wtg-num wtg-sm">{e(m["rain"])}</span><small>rain</small></div>
</section>
<h2 class="wtg-h">Weather in {mh} 2027</h2><p>{e(m["weather"])}</p>
<h2 class="wtg-h">Public holidays and long weekends</h2>{rows(m["holidays"], "public holidays")}
<h2 class="wtg-h">What is on</h2>{rows(m["events"], "events")}
<h2 class="wtg-h">Crowds and prices</h2><p>{e(m["crowds"])}</p>
<h2 class="wtg-h">My take for {mh}</h2><div class="wtg-take"><ul>{''.join(f"<li>{e(t)}</li>" for t in m["tips"])}</ul></div>
<h2 class="wtg-h">Before you come</h2><ul class="wtg-list"><li><a href="index.html">Every month of 2027 compared</a></li><li><a href="../whats-new/index.html">What's new and changed in Macao right now</a></li><li><a href="../itineraries/index.html">1, 2 and 3 day itineraries</a></li><li><a href="https://macaotube.org/topics/festivals/">Watch {mh} in Macao on MacaoTube</a></li></ul>
<p class="wtg-src">Weather figures: monthly averages from the Macao Meteorological and Geophysical Bureau (1987 to present). Holidays: Government of the Macao SAR, 2027 public holiday table. Events: Macao Government Tourism Office calendar. Lunar festivals move every year; check the date with MGTO before you book around them.</p>
'''
    desc = f'Macao in {mh} 2027: {m["tmean"]}°C average, {m["rain"]}, public holidays, events and crowds, from someone who lives here.'
    urls[m['n']] = page(slug, f'{name}: weather, holidays and events', desc, f'{mh} 2027 &middot; {e(m["season"])}',
        f'Macao in {mh} 2027',
        '<p class="qa-lastup">&#10003; Updated <time datetime="2027-01-02">2 January 2027</time> &middot; 2027 holidays checked against gov.mo</p>',
        {'lede': f'<p class="lede">{e(m["season"])}. {e(m["weather"].split(":")[0])} Here is what {mh} looks like, who else will be there, and what I would do with your days.</p>', 'html': h},
        [crumb(f'{S}/when-to-go/{slug}', name), {"@type": "Article", "@id": f'{S}/when-to-go/{slug}#article', "url": f'{S}/when-to-go/{slug}',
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
