// Event types: label for filters, colour for map markers and list dots.
import { tx } from './i18n.js';
export const TYPES = {
  war: { label: tx('Wars'), one: tx('War'), color: '#8c2f1f' },
  battle: { label: tx('Battles and sieges'), one: tx('Battle'), color: '#b6462c' },
  revolt: { label: tx('Revolts and protests'), one: tx('Revolt or protest'), color: '#c07a1c' },
  violence: { label: tx('Massacres and attacks'), one: tx('Massacre or attack'), color: '#6e2a4c' },
  treaty: { label: tx('Treaties'), one: tx('Treaty'), color: '#2c5f8f' },
  state: { label: tx('New and ended states'), one: tx('State change'), color: '#1e6c58' },
  ruler: { label: tx('Rulers'), one: tx('Ruler'), color: '#86641c' },
  politics: { label: tx('Politics and law'), one: tx('Politics'), color: '#4a5462' },
  economy: { label: tx('Economy'), one: tx('Economic event'), color: '#3f6f6a' },
  epidemic: { label: tx('Epidemics'), one: tx('Epidemic'), color: '#5b6d22' },
  disaster: { label: tx('Disasters'), one: tx('Disaster'), color: '#9a4a12' },
  discovery: { label: tx('Discovery and exploration'), one: tx('Discovery'), color: '#3b57a0' },
  invention: { label: tx('Inventions and scientific discoveries'), one: tx('Invention or discovery'), color: '#0f7c8c' },
  religion: { label: tx('Religion'), one: tx('Religion'), color: '#6a4c92' },
  founding: { label: tx('Cities and institutions founded'), one: tx('Founding'), color: '#7a6a3a' },
  culture: { label: tx('Cultures and periods'), one: tx('Culture or period'), color: '#7d5a3c' },
  birth: { label: tx('Births'), one: tx('Birth'), color: '#8a7f99' },
  death: { label: tx('Deaths'), one: tx('Death'), color: '#5d5d5d' },
  other: { label: tx('Other events'), one: tx('Event'), color: '#6b6359' },
};
export const TYPE_KEYS = Object.keys(TYPES);
export const typeColor = (t) => (TYPES[t] || TYPES.other).color;

// Topics: what an event is about, read from its own words by tools/topics.py ("g" on the event). The "Show only"
// switch keeps one topic on the map and in the lists, births and deaths included.
export const TOPICS = {
  sport: { label: tx('Sports'), icon: '\u26BD' },
  music: { label: tx('Music'), icon: '\u266B' },
  stage: { label: tx('Theatre and dance'), icon: '\u{1F3AD}' },
  screen: { label: tx('Film, TV and radio'), icon: '\u{1F3AC}' },
  books: { label: tx('Books and the press'), icon: '\u{1F4D6}' },
  art: { label: tx('Art and architecture'), icon: '\u{1F3A8}' },
  science: { label: tx('Science and technology'), icon: '\u{1F52C}' },
};
export const TOPIC_KEYS = Object.keys(TOPICS);
