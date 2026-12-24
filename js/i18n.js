// The interface language: English, or Spanish on the pages under es/ (their <html lang="es">). Every interface text
// in the modules is written tx('…') or tx`… ${x} …`; on a Spanish page tx gives its Spanish from js/es.js, keyed by
// the English with {0}, {1}… in place of the values. A text without a Spanish entry stays as written, so the English
// site runs exactly as before and never loads es.js. Names and events from the data are not translated here.

export const LANG = typeof document !== 'undefined' && document.documentElement.lang === 'es' ? 'es' : 'en';
const ES = LANG === 'es' ? (await import('./es.js')).default : null;

function joined(s, v) {
  let o = s[0];
  for (let i = 0; i < v.length; i++) o += v[i] + s[i + 1];
  return o;
}

export function tx(s, ...v) {
  if (typeof s === 'string') return ES ? (ES[s] ?? s) : s;
  if (!ES) return joined(s, v);
  let key = s[0];
  for (let i = 0; i < v.length; i++) key += '{' + i + '}' + s[i + 1];
  const tr = ES[key];
  return tr == null ? joined(s, v) : tr.replace(/\{(\d+)\}/g, (_, n) => v[n]);
}

/** A number in the page's language: 1,604,315 or 1.604.315. */
export const num = (n) => Number(n).toLocaleString(LANG === 'es' ? 'es-ES' : 'en-GB', { useGrouping: true });
