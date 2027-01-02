#!/usr/bin/env python3
"""Generate /whats-new/ : "What's new and changed in Macao right now".
Edit whats_new.json (items sorted newest first, status: new | changed | coming | announced).
Usage: python3 build_whats_new.py <repo> <whats_new.json>
"""
import sys, json, pathlib, html as H, re

R = pathlib.Path(sys.argv[1]).resolve()
D = json.load(open(sys.argv[2] if len(sys.argv) > 2 else R / 'data' / 'whats_new.json'))
S = 'https://www.meetmacao.com'
URL = S + '/whats-new/'
e = H.escape
LABEL = {'new': 'New', 'changed': 'Changed', 'coming': 'Coming up', 'announced': 'Announced'}

tpl = (R / 'itineraries' / 'world-heritage-walk.html').read_text(encoding='utf-8')
tpl = re.sub(r'<script type="application/ld\+json"><!-- ld:seo-2027-01-02 -->.*?</script>', '', tpl, flags=re.S)
t = tpl
title = "What's New and Changed in Macao Right Now (January 2027)"
desc = "What has changed in Macao this month, and what is coming next: closures, festivals, openings and transport, checked against official sources, from someone who lives here."
t = re.sub(r'<title>.*?</title>', f'<title>{e(title)}</title>', t, count=1)
t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc, quote=True)}">', t, count=1)
t = t.replace('World Heritage Walk &mdash; Macao Itinerary by Meet Macao', e(title))
t = re.sub(r'content="World Heritage Walk: a step-by-step Macao route with transport notes and food stops\."', f'content="{e(desc, quote=True)}"', t)
t = t.replace('https://www.meetmacao.com/itineraries/world-heritage-walk.html', URL)
t = t.replace('href="index.html">Macao Itineraries</a>', 'href="../when-to-go/index.html">When to go: Macao by month</a>')
t = t.replace('<h1 class="display">World Heritage Walk</h1>', f'<h1 class="display">{D["title"]}</h1>')
t = t.replace('<p class="lede">A half-day walk through the Historic Centre of Macao, inscribed by UNESCO in 2005.</p>', f'<p class="lede">{e(D["lede"])}</p>')
t = re.sub(r'<p class="qa-lastup">.*?</p>', f'<p class="qa-lastup">&#10003; Last checked <time datetime="{D["as_of"]}">{D["as_of_human"]}</time> &middot; re-checked every week</p>', t, count=1, flags=re.S)
lis = ''.join(
    f'<li class="tl-item wn-item wn-{e(i["status"])}"><div class="tl-year">{e(i["when"])}</div><div class="tl-body"><h3><span class="wn-tag">{LABEL.get(i["status"], i["status"])}</span> {e(i["title"])}</h3>'
    f'<p>{e(i["text"])}</p><p class="wn-src">Source: <a href="{e(i["source_url"])}" rel="noopener">{e(i["source"])}</a></p></div></li>' for i in D['items'])
none = ''.join(f'<li>{e(x)}</li>' for x in D.get('waiting_for', []))
html = f'<h2 class="wtg-h">This month</h2><ol class="tl">{lis}</ol>'
if none:
    html += f'<h2 class="wtg-h">Not announced yet</h2><p>We add these as soon as the official dates come out, and we do not guess them:</p><ul class="wtg-list">{none}</ul>'
html += '<h2 class="wtg-h">How this page works</h2><p>I check the official sources (MGTO, the Macao SAR government, the meteorological bureau and the operators) and update this page every week. If something here is out of date, tell me through the contact page and I will fix it the same week.</p><ul class="wtg-list"><li><a href="../when-to-go/index.html">Macao month by month, 2027</a></li><li><a href="../macao-events-calendar.html">Macao events calendar</a></li><li><a href="../itineraries/index.html">Itineraries</a></li></ul>'
t = re.sub(r'<ol class="tl">.*?</ol>', html, t, count=1, flags=re.S)
t = t.replace('<link rel="stylesheet" href="../css/qa-v2.css">', '<link rel="stylesheet" href="../css/qa-v2.css"><link rel="stylesheet" href="../css/when-to-go.css">', 1)
cr = {"@type": "BreadcrumbList", "@id": URL + "#breadcrumb", "itemListElement": [
    {"@type": "ListItem", "position": 1, "name": "Meet Macao", "item": S + "/"},
    {"@type": "ListItem", "position": 2, "name": "What's new in Macao", "item": URL}]}
pg = {"@type": "WebPage", "@id": URL + "#webpage", "url": URL, "name": title, "description": desc, "inLanguage": "en",
      "dateModified": D['as_of'], "author": {"@id": S + "/sean/#person"}, "publisher": {"@id": S + "/sean/#person"},
      "isPartOf": {"@id": S + "/#website"}, "breadcrumb": {"@id": URL + "#breadcrumb"}}
person = {"@type": "Person", "@id": S + "/sean/#person", "name": "Sean Own", "alternateName": "OWN ZHEN XUAN", "url": S + "/sean/", "image": S + "/avatar.jpg",
          "sameAs": ["https://seanown.org/", "https://macaotube.org/", "https://x.com/MacaoTube", "https://www.youtube.com/@macaotube_org",
                     "https://www.tiktok.com/@macaotube", "https://www.threads.com/@macaotube", "https://www.instagram.com/macaotube/"]}
web = {"@type": "WebSite", "@id": S + "/#website", "name": "Meet Macao", "url": S + "/", "inLanguage": "en"}
t = t.replace('</head>', '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [person, web, cr, pg]}, ensure_ascii=False, separators=(',', ':')) + '</script></head>', 1)
out = R / 'whats-new'; out.mkdir(exist_ok=True)
t = re.sub(r'\n\s*<section class="qa-sources">.*?</article>', '\n</article>', t, count=1, flags=re.S)
(out / 'index.html').write_text(t, encoding='utf-8')
print('whats-new written', len(D['items']), 'items')
