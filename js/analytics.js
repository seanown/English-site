/* meetmacao.com — Google Analytics 4
 * Consent Mode v2（Basic）：預設 denied，量測 ID 一律先載入，
 * 同意後由 updateConsent() 補發 consent signals，不阻塞首屏。
 *
 * page_view 規則（2027-01-02）：全站只由本檔送，且每頁恰好一次——
 *   - dataLayer 代理：任何來源（含主機注入的 Google tag）push 的 config 一律改成 send_page_view:false；
 *   - 訪客同意 analytics（本次點 Accept 或先前已同意）後才送一次 page_view；
 *   - 未同意者不送、不補發。
 */
(function () {
  'use strict';

  try {
    if (!document.querySelector('script[src="/js/lang-switcher.js"]')) {
      var langSwitch = document.createElement('script');
      langSwitch.src = '/js/lang-switcher.js';
      langSwitch.defer = true;
      (document.head || document.documentElement).appendChild(langSwitch);
    }
  } catch (e) {}

  var GA_ID = 'G-J92ZJ07QRW';
  var STORAGE_KEY = 'seanown_consent';

  // ── 1. 接管 dataLayer.push：任何 config 指令一律改成 send_page_view:false ──
  // 主機在 </head> 注入的 Google tag 也是 push 進 window.dataLayer，而且它記住的是陣列本身，
  // 所以直接改寫這個陣列實例的 push，不改參考：先於本檔執行的注入 tag、後於本檔的、
  // 以及 gtag.js 本身都走同一個 push，誰都送不出自動 page_view。
  var _dl = window.dataLayer = window.dataLayer || [];
  var _origPush = Array.prototype.push;
  function normalise(cmd) {
    // gtag('config', ID, opts) 可能是 arguments 物件或陣列；統一轉成陣列後複製
    var a = Array.prototype.slice.call(cmd);
    if (a[0] === 'config') {
      var o = (a[2] && typeof a[2] === 'object') ? a[2] : {};
      o.send_page_view = false;
      a[2] = o;
    }
    return a;
  }
  // 已排進 dataLayer 的 config（例如本檔執行前注入 tag 先 push 的）也一併改成不自動送
  for (var k = 0; k < _dl.length; k++) {
    if (_dl[k] && _dl[k][0] === 'config') _dl[k] = normalise(_dl[k]);
  }
  _dl.push = function () {
    for (var i = 0; i < arguments.length; i++) _origPush.call(_dl, normalise(arguments[i]));
    return _dl.length;
  };

  // ── 2. 預設全部拒絕（Basic consent），先於 gtag.js 執行 ──
  function gtag() { window.dataLayer.push(arguments); }
  window.gtag = gtag;

  function setConsent(analytics) {
    gtag('consent', 'default', {
      analytics_storage: analytics,
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied',
      wait_for_update: 500
    });
  }
  setConsent('denied');

  // ── 3. 讀取既有同意狀態 ──
  function readConsent() {
    try { return localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  var saved = readConsent();
  if (saved === 'granted') setConsent('granted');
  if (saved === 'denied') setConsent('denied');

  // ── 4. 載入 gtag.js（本檔的 config 不送 page_view）──
  gtag('js', new Date());
  gtag('config', GA_ID, { anonymize_ip: true, send_page_view: false });

  function injectedTagPresent() {
    var scripts = document.getElementsByTagName('script');
    for (var i = 0; i < scripts.length; i++) {
      if (scripts[i].src && scripts[i].src.indexOf('googletagmanager.com/gtag/js') !== -1) return true;
    }
    return false;
  }

  // ── 5. page_view：每頁恰好一次，且只在訪客同意 analytics 後送出 ──
  var pageViewSent = false;
  function sendPageView() {
    if (pageViewSent || !allowed()) return;
    pageViewSent = true;
    gtag('event', 'page_view', {
      page_location: location.href,
      page_title: document.title,
      page_path: location.pathname + location.search
    });
  }

  // 本檔在注入的 tag 之前解析，當下還看不到它，所以等 DOM 解析完再判斷是否要自己載 gtag.js。
  function boot() {
    if (!injectedTagPresent()) {
      var s = document.createElement('script');
      s.async = true;
      s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
      document.head.appendChild(s);
    }
    sendPageView(); // 先前已同意的回訪者：載入即送一次
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  // ── 6. 同意更新機制 ──
  window.updateConsent = function (choice) {
    var v = choice === 'accept' ? 'granted' : 'denied';
    try { localStorage.setItem(STORAGE_KEY, v); } catch (e) {}
    gtag('consent', 'update', {
      analytics_storage: v,
      ad_storage: 'denied',
      ad_user_data: 'denied',
      ad_personalization: 'denied'
    });
    gtag('event', 'consent_update', { consent_state: v });
    if (v === 'granted') sendPageView(); // 本次 Accept：補送當頁唯一一次 page_view
    document.dispatchEvent(new CustomEvent('consentchange', { detail: v }));
  };

  // ── 7. 自訂事件：跨站點擊 crosssite_to_video／Q&A 閱讀 qa_read ──
  // 只在訪客同意 analytics 後才送出；未同意者不排隊、不補發。
  function allowed() {
    return readConsent() === 'granted';
  }

  function send(name, params) {
    if (!allowed()) return;
    gtag('event', name, params || {});
  }

  // 5a. 點擊任何連往 macaotube.org 的連結（含首頁「Watch MacaoTube →」）
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href*="macaotube.org"]') : null;
    if (!a) return;
    var text = (a.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60);
    send('crosssite_to_video', {
      link_url: a.href,
      link_text: text,
      from_page: location.pathname
    });
  }, true);

  // 5b. Q&A 閱讀：macau-qa.html、macau-qa/*、questions.html
  //     捲動達 75% 或可見停留 60 秒，每頁只送一次。
  var path = location.pathname;
  var isQA = /\/macau-qa(\/|\.html$|$)/.test(path) || /\/questions\.html$/.test(path);
  if (isQA) {
    var sent = false;
    var seconds = 0;
    var qaPage = path;

    function fireQA(trigger) {
      if (sent) return;
      sent = true;
      window.clearInterval(timer);
      send('qa_read', {
        qa_page: qaPage,
        qa_trigger: trigger,
        qa_seconds: seconds
      });
    }

    function onScroll() {
      var doc = document.documentElement;
      var height = doc.scrollHeight - window.innerHeight;
      if (height > 0 && (window.scrollY || doc.scrollTop) / height >= 0.75) {
        fireQA('scroll_75');
        window.removeEventListener('scroll', onScroll);
      }
    }

    window.addEventListener('scroll', onScroll, { passive: true });

    var timer = setInterval(function () {
      if (sent) return;
      if (document.visibilityState === 'visible') seconds += 1;
      if (seconds >= 60) fireQA('time_60');
    }, 1000);
  }
})();
