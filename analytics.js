// Google Analytics 4, Sentry error monitoring and Google AdSense (at the end), each switched on by its own setting.
// An empty value loads nothing. Loaded with `defer` and started only once the page has finished loading and the
// browser is idle, so it never delays the map. Google Consent Mode v2: ad and analytics storage default to
// 'denied' in the EEA, the UK and Switzerland until a consent message (e.g. AdSense's) updates it.
(function () {
  'use strict';
  var CONFIG = {
    GA_ID: '',            // e.g. 'G-XXXXXXXXXX'
    SENTRY_DSN: '',       // e.g. 'https://abc@o0.ingest.sentry.io/0'
    SENTRY_VERSION: '8.55.0',
  };
  // EU/EEA member states, the UK and Switzerland
  var CONSENT_REGIONS = ['AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE', 'IT', 'LV',
    'LT', 'LU', 'MT', 'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'IS', 'LI', 'NO', 'GB', 'CH'];

  // Consent defaults must be queued before anything Google loads (analytics or the ads below), so set them
  // now, whatever is switched on (this costs nothing).
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  var denied = { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied' };
  window.gtag('consent', 'default', Object.assign({ region: CONSENT_REGIONS, wait_for_update: 500 }, denied));
  window.gtag('consent', 'default', { ad_storage: 'granted', ad_user_data: 'granted', ad_personalization: 'granted', analytics_storage: 'granted' });
  window.gtag('set', 'ads_data_redaction', true);

  if (!CONFIG.GA_ID && !CONFIG.SENTRY_DSN) return;

  function addScript(src, onload) {
    var s = document.createElement('script');
    s.async = true;
    s.src = src;
    s.crossOrigin = 'anonymous';
    if (onload) s.onload = onload;
    document.head.appendChild(s);
  }

  if (CONFIG.GA_ID) {
    window.gtag('js', new Date());
    window.gtag('config', CONFIG.GA_ID, { anonymize_ip: true });
  }

  function start() {
    if (CONFIG.GA_ID) addScript('https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(CONFIG.GA_ID));
    if (CONFIG.SENTRY_DSN) {
      addScript('https://browser.sentry-cdn.com/' + CONFIG.SENTRY_VERSION + '/bundle.min.js', function () {
        if (window.Sentry) window.Sentry.init({ dsn: CONFIG.SENTRY_DSN, sampleRate: 1, sendDefaultPii: false });
      });
    }
  }
  function later() {
    if ('requestIdleCallback' in window) window.requestIdleCallback(start, { timeout: 4000 });
    else setTimeout(start, 1500);
  }
  if (document.readyState === 'complete') later();
  else window.addEventListener('load', later, { once: true });
})();

// Google AdSense. Empty ADSENSE_CLIENT = no ads and nothing loads. Set it (and AD_SLOTS) with
// `python3 tools/go_live.py --adsense ca-pub-... --slot NAME=ID` rather than by hand.
// AD_SLOTS maps each ad space on a page (its data-ad-slot or data-slot name, or 'default') to an ad unit ID.
// A space with no unit ID is removed; with no unit IDs at all, Auto ads (switched on in AdSense) place the ads.
// Consent: the Consent Mode defaults above apply, and AdSense's own consent message (Privacy & messaging) updates them.
(function () {
  var ADSENSE_CLIENT = '';
  var AD_SLOTS = {};
  if (!/^ca-pub-\d+$/.test(ADSENSE_CLIENT)) return;

  function start() {
    var s = document.createElement('script');
    s.async = true;
    s.crossOrigin = 'anonymous';
    s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + ADSENSE_CLIENT;
    document.head.appendChild(s);
    var boxes = document.querySelectorAll('.ad-slot');
    for (var i = 0; i < boxes.length; i++) {
      var box = boxes[i];
      var id = AD_SLOTS[box.getAttribute('data-ad-slot') || box.getAttribute('data-slot') || 'default'] || AD_SLOTS['default'];
      if (!id) { box.parentNode.removeChild(box); continue; }
      var ins = document.createElement('ins');
      ins.className = 'adsbygoogle';
      ins.style.display = 'block';
      ins.setAttribute('data-ad-client', ADSENSE_CLIENT);
      ins.setAttribute('data-ad-slot', id);
      ins.setAttribute('data-ad-format', 'auto');
      ins.setAttribute('data-full-width-responsive', 'true');
      box.textContent = '';
      box.appendChild(ins);
      box.removeAttribute('aria-hidden');
      box.classList.add('ad-on');
      document.body.classList.add('ads');
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
