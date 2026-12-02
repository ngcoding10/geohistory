// Google Analytics 4 and Sentry error monitoring, driven by the one config object below.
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
  if (!CONFIG.GA_ID && !CONFIG.SENTRY_DSN) return;

  // EU/EEA member states, the UK and Switzerland
  var CONSENT_REGIONS = ['AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE', 'IT', 'LV',
    'LT', 'LU', 'MT', 'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE', 'IS', 'LI', 'NO', 'GB', 'CH'];

  function addScript(src, onload) {
    var s = document.createElement('script');
    s.async = true;
    s.src = src;
    s.crossOrigin = 'anonymous';
    if (onload) s.onload = onload;
    document.head.appendChild(s);
  }

  // Consent defaults must be queued before anything Google loads, so set them now (this costs nothing).
  if (CONFIG.GA_ID) {
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    var denied = { ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', analytics_storage: 'denied' };
    window.gtag('consent', 'default', Object.assign({ region: CONSENT_REGIONS, wait_for_update: 500 }, denied));
    window.gtag('consent', 'default', { ad_storage: 'granted', ad_user_data: 'granted', ad_personalization: 'granted', analytics_storage: 'granted' });
    window.gtag('set', 'ads_data_redaction', true);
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
