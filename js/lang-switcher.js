/* Meet Macao — ISO language switcher (EN / PT / ES).
 * Inserts into the header nav. Pages with a translated twin go to that twin;
 * every other page sends PT/ES to the matching language homepage. */
(function () {
  'use strict';

  var CORE = {
    '/': 1,
    '/index.html': 1,
    '/sean/': 1,
    '/sean/index.html': 1,
    '/where-to-stay.html': 1,
    '/itineraries/': 1,
    '/itineraries/index.html': 1,
    '/itineraries/macao-in-1-day.html': 1,
    '/itineraries/macao-in-2-days.html': 1,
    '/itineraries/macao-in-3-days.html': 1,
    '/itineraries/world-heritage-walk.html': 1,
    '/itineraries/egg-tart-and-street-food-crawl.html': 1,
    '/when-to-go/macao-in-january-2027.html': 1,
    '/when-to-go/macao-in-february-2027.html': 1,
    '/macau-qa/hong-kong-macau-ferry-time.html': 1,
    '/macau-qa/hong-kong-airport-to-macau.html': 1,
    '/macau-qa/macau-visa-free-countries.html': 1,
    '/macau-qa/macau-currency.html': 1,
    '/macau-qa/macau-esim-local-sim.html': 1,
    '/macau-qa/macau-egg-tart.html': 1,
    '/macau-qa/macau-pork-chop-bun.html': 1,
    '/macau-qa/macau-chinese-new-year.html': 1,
    '/macau-qa/macau-grand-prix-tickets.html': 1,
    '/macau-qa/macau-unesco-heritage.html': 1,
    '/macau-qa/best-casinos-macau.html': 1,
    '/macau-qa/house-dancing-water.html': 1,
    '/macau-qa/macau-or-macao.html': 1,
    '/macau-qa/cost-of-living-macau.html': 1
  };

  function currentLang() {
    var p = location.pathname || '/';
    if (p === '/pt' || p.indexOf('/pt/') === 0) return 'pt';
    if (p === '/es' || p.indexOf('/es/') === 0) return 'es';
    return 'en';
  }

  function englishPath() {
    var p = location.pathname || '/';
    if (p === '/pt' || p === '/pt/') return '/';
    if (p === '/es' || p === '/es/') return '/';
    if (p.indexOf('/pt/') === 0) p = p.slice(3);
    else if (p.indexOf('/es/') === 0) p = p.slice(3);
    if (p === '/index.html') return '/';
    return p || '/';
  }

  function hrefFor(lang) {
    var en = englishPath();
    var known = CORE[en] || CORE[en.replace(/\/$/, '/index.html')] || (en.slice(-1) === '/' && CORE[en]);
    if (en.slice(-1) === '/' && en !== '/') known = known || CORE[en + 'index.html'];
    if (lang === 'en') return known ? (en === '/index.html' ? '/' : en) : en;
    var home = '/' + lang + '/';
    if (!known) return home;
    if (en === '/' || en === '/index.html') return home;
    if (en.slice(-1) === '/') return '/' + lang + en;
    return '/' + lang + en;
  }

  function mount() {
    var nav = document.querySelector('.nav-inner');
    if (!nav || nav.querySelector('.lang-switch')) return;
    var lang = currentLang();
    var wrap = document.createElement('nav');
    wrap.className = 'lang-switch';
    wrap.setAttribute('aria-label', lang === 'pt' ? 'Idioma' : lang === 'es' ? 'Idioma' : 'Language');
    var items = [
      { id: 'en', label: 'EN', title: 'English' },
      { id: 'pt', label: 'PT', title: 'Português' },
      { id: 'es', label: 'ES', title: 'Español' }
    ];
    items.forEach(function (item, i) {
      if (i) {
        var sep = document.createElement('span');
        sep.className = 'lang-switch-sep';
        sep.setAttribute('aria-hidden', 'true');
        sep.textContent = '|';
        wrap.appendChild(sep);
      }
      var a = document.createElement('a');
      a.href = hrefFor(item.id);
      a.textContent = item.label;
      a.setAttribute('hreflang', item.id === 'pt' ? 'pt-PT' : item.id);
      a.setAttribute('title', item.title);
      if (item.id === lang) {
        a.className = 'is-active';
        a.setAttribute('aria-current', 'true');
      }
      wrap.appendChild(a);
    });
    nav.appendChild(wrap);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();
})();
