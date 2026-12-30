/* ownsean.com — Google Analytics 4
 * 獨立於中文站 seanown.org 的 GA4 資料流，兩站數據互不干擾。
 *
 * Consent Mode v2（Basic）：預設 denied，量測 ID 一律先載入，
 * 同意後由 updateConsent() 補發 consent signals，不阻塞首屏。
 */
(function () {
  'use strict';

  var GA_ID = 'G-J92ZJ07QRW';
  var STORAGE_KEY = 'seanown_consent';

  // ── 1. 預設全部拒絕（Basic consent），先於 gtag.js 執行 ──
  window.dataLayer = window.dataLayer || [];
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

  // ── 2. 讀取既有同意狀態 ──
  function readConsent() {
    try { return localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }
  var saved = readConsent();
  if (saved === 'granted') setConsent('granted');
  if (saved === 'denied') setConsent('denied');

  // ── 3. 載入 gtag.js（避免重複計算 page_view）──
  // 線上主機曾在 </head> 前注入另一段 Google tag；兩個 config 會各送一次 page_view。
  // 對策：本檔的 config 一律 send_page_view:false，由 injectedTagPresent() 判斷由誰送。
  gtag('js', new Date());
  gtag('config', GA_ID, { anonymize_ip: true, send_page_view: false });

  function injectedTagPresent() {
    var scripts = document.getElementsByTagName('script');
    for (var i = 0; i < scripts.length; i++) {
      if (scripts[i].src && scripts[i].src.indexOf('googletagmanager.com/gtag/js') !== -1) return true;
    }
    return false;
  }

  // 本檔在注入的 tag 之前解析，當下還看不到它，所以等 DOM 解析完再判斷。
  function boot() {
    if (injectedTagPresent()) return; // 注入的 tag 會自己送 page_view，仍受上方 consent 設定約束
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
    gtag('event', 'page_view', {
      page_location: location.href,
      page_title: document.title,
      page_path: location.pathname + location.search
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  // ── 4. 同意更新機制 ──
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
    document.dispatchEvent(new CustomEvent('consentchange', { detail: v }));
  };

  // ── 5. 自訂事件：跨站點擊 crosssite_to_video／Q&A 閱讀 qa_read ──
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
