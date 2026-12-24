// Years and dates. Years are historical: no year 0, -44 means 44 BC.

import { tx, LANG } from './i18n.js';
const ES = LANG === 'es';
const MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
export const MONTH_NAMES = ES ? MESES : MONTHS.map((m) => m[0].toUpperCase() + m.slice(1));

export const MIN_YEAR = -123000;
export const MAX_YEAR = new Date().getFullYear();

export function formatYear(y) {
  if (y == null) return '';
  if (ES) return y < 0 ? `${(-y).toLocaleString('es-ES')} a. C.` : String(y);
  return y < 0 ? `${(-y).toLocaleString('en-GB').replace(/,/g, ',')} BC` : String(y);
}

/** "4 July 1776", "July 1776", "1776", "44 BC" */
export function formatDate(y, m, d) {
  const yy = formatYear(y);
  if (ES) return m && d ? (yy ? `${d} de ${MESES[m - 1]} de ${yy}` : `${d} de ${MESES[m - 1]}`) : m ? (yy ? `${MESES[m - 1]} de ${yy}` : MESES[m - 1]) : yy;
  if (m && d) return `${d} ${MONTH_NAMES[m - 1]} ${yy}`;
  if (m) return `${MONTH_NAMES[m - 1]} ${yy}`;
  return yy;
}

/** Move by n years, skipping the missing year 0. */
export function addYears(y, n) {
  const astro = y < 0 ? y + 1 : y;
  let a = astro + n;
  return a <= 0 ? a - 1 : a;
}

/** Number of years from a to b (b - a), knowing there is no year 0. */
export function yearDiff(a, b) {
  const aa = a < 0 ? a + 1 : a;
  const bb = b < 0 ? b + 1 : b;
  return bb - aa;
}

function monthOf(word) {
  const w = word.toLowerCase().replace(/\.$/, '');
  if (w.length < 3) return 0;
  const i = MONTHS.findIndex((m) => m.startsWith(w));
  return i >= 0 ? i + 1 : MESES.findIndex((m) => m.startsWith(w)) + 1;
}

/**
 * Parse what someone typed. Returns { year, month?, day? } or { error }.
 * Accepts: 1776, 476, 44 BC, 44 BCE, -44, 1066 AD, AD 1066, 1066 CE, 4 July 1776, July 4 1776,
 * July 4, 1776, 1776-07-04, July 1776, 3000 bc, 10,000 BC.
 */
export function parseYear(input) {
  let s = String(input || '').trim().toLowerCase().replace(/(\d),(\d{3})/g, '$1$2').replace(/\s+/g, ' ');
  // Spanish: 44 a. C., 4 de julio de 1776, 10.000 a. C., 1066 d. C.
  s = s.replace(/(\d)\.(\d{3})\b/g, '$1$2').replace(/\ba\.?\s?(?:de\s)?c\.?(?:\s?e\.?)?$/, 'bc')
    .replace(/\bd\.?\s?(?:de\s)?c\.?$/, 'ad').replace(/ de /g, ' ').replace(/\s+/g, ' ').trim();
  if (!s) return { error: tx('Type a year, like 1776 or 44 BC.') };
  let era = 0; // -1 BC, +1 AD
  s = s.replace(/\b(b\.?\s?c\.?\s?e?\.?|bce)\s*$/, () => { era = -1; return ''; }).trim();
  s = s.replace(/^(a\.?\s?d\.?|ce)\s+/, () => { era = era || 1; return ''; }).trim();
  s = s.replace(/\s(a\.?\s?d\.?|c\.?e\.?)$/, () => { era = era || 1; return ''; }).trim();
  let year = null, month = 0, day = 0;
  let m;
  if ((m = s.match(/^(-?\d{1,6})-(\d{1,2})-(\d{1,2})$/))) {
    year = +m[1]; month = +m[2]; day = +m[3];
  } else if ((m = s.match(/^(\d{1,2})(?:st|nd|rd|th)? (?:of )?([a-z.]+),? (-?\d{1,6})$/))) {
    day = +m[1]; month = monthOf(m[2]); year = +m[3];
    if (!month) return { error: tx`"${m[2]}" is not a month I know.` };
  } else if ((m = s.match(/^([a-z.]+) (\d{1,2})(?:st|nd|rd|th)?,? (-?\d{1,6})$/))) {
    month = monthOf(m[1]); day = +m[2]; year = +m[3];
    if (!month) return { error: tx`"${m[1]}" is not a month I know.` };
  } else if ((m = s.match(/^([a-z.]+),? (-?\d{1,6})$/))) {
    month = monthOf(m[1]); year = +m[2];
    if (!month) return { error: tx('Type a year, like 1776 or 44 BC.') };
  } else if ((m = s.match(/^(-?\d{1,6})$/))) {
    year = +m[1];
  } else {
    return { error: tx('Type a year, like 1776, 44 BC or 4 July 1776.') };
  }
  if (era === -1) year = -Math.abs(year);
  if (year === 0) return { error: tx('There is no year 0. Try 1 BC or AD 1.') };
  if (month && (month < 1 || month > 12)) return { error: tx('That month does not exist.') };
  if (day && (day < 1 || day > 31)) return { error: tx('That day does not exist.') };
  if (year < MIN_YEAR) return { error: tx`The maps go back to ${formatYear(MIN_YEAR)}.` };
  if (year > MAX_YEAR) return { error: tx`That is in the future. Try ${MAX_YEAR} or earlier.` };
  const out = { year };
  if (month) out.month = month;
  if (day) out.day = day;
  return out;
}

// ---- timeline scale: piecewise, so recent centuries get more room than deep prehistory ----
const STOPS = [
  [MIN_YEAR, 0], [-10000, 0.025], [-3000, 0.075], [-500, 0.19], [500, 0.32], [1000, 0.41],
  [1500, 0.54], [1800, 0.72], [1900, 0.845], [MAX_YEAR, 1],
];
export const SCALE_STOPS = STOPS;
/** Eras drawn as bands under the timeline (rough conventional dates, for orientation only). */
export const ERAS = [
  { from: MIN_YEAR, to: -3300, label: tx('Prehistory') }, { from: -3300, to: -1200, label: tx('Bronze Age') },
  { from: -1200, to: 500, label: tx('Classical') }, { from: 500, to: 1500, label: tx('Medieval') },
  { from: 1500, to: 1800, label: tx('Early modern') }, { from: 1800, to: MAX_YEAR, label: tx('Modern') },
];

export function yearToFrac(y) {
  for (let i = 1; i < STOPS.length; i++) {
    const [y0, f0] = STOPS[i - 1], [y1, f1] = STOPS[i];
    if (y <= y1) return f0 + ((Math.max(y, y0) - y0) / (y1 - y0)) * (f1 - f0);
  }
  return 1;
}

export function fracToYear(f) {
  for (let i = 1; i < STOPS.length; i++) {
    const [y0, f0] = STOPS[i - 1], [y1, f1] = STOPS[i];
    if (f <= f1) {
      let y = y0 + ((f - f0) / (f1 - f0)) * (y1 - y0);
      const step = y < -10000 ? 1000 : y < -3000 ? 100 : y < -500 ? 10 : 1;
      y = Math.round(y / step) * step;
      if (y === 0) y = 1;
      return Math.max(MIN_YEAR, Math.min(MAX_YEAR, y));
    }
  }
  return MAX_YEAR;
}
