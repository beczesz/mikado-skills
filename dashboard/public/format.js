// Words, dates and small text helpers. No state here.
export const STATES = { done: 'Kész', active: 'Folyamatban', waiting: 'Várunk rá', todo: 'Hátravan', na: 'Nem kell', unknown: 'Nem tudjuk' };
export const ITEMS = { received: 'Megvan', requested: 'Kérve, várunk', draft: 'Piszkozat', offer: 'Ajánlat jött', missing: 'Hiányzik', expired: 'Lejárt', na: 'Nem kell' };
export const KINDS = { decide: 'Eldönteni', chase: 'Sürgetni', pay: 'Fizetni', do: 'Elvégezni' };
export const SKILLS = { candidate: 'jelölt, még nem hagytátok jóvá', progress: 'készül', missing: 'még nincs' };
export const DIRECTIONS = { out: 'Kiment', in: 'Bejött' };
const MONTHS = 'jan. febr. márc. ápr. máj. jún. júl. aug. szept. okt. nov. dec.'.split(' ');

export const e = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export const today = () => iso(new Date());
/** "2026-12-30" -> "2026. dec. 30.", kept on one line. */
export const date = d => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(d || ''); return m ? `${m[1]}.\u00a0${MONTHS[m[2] - 1]}\u00a0${+m[3]}.` : ''; };
/** Days from today: negative is the past. */
export const days = d => Math.round((new Date(d + 'T12:00') - new Date(today() + 'T12:00')) / 864e5);
export const addDays = (d, n) => { const x = new Date(d + 'T12:00'); x.setDate(x.getDate() + n); return iso(x); };
export const byDate = key => (a, b) => (a[key] || '9').localeCompare(b[key] || '9');

export const URGENT_DAYS = 3;
/** The law gives most offices 15 days for an answer, so a longer wait is worth a reminder. */
export const ANSWER_DAYS = 15;
/** An extension must be asked at least 15 working days before the expiry; 30 days also cover the public holidays. */
export const RENEW_DAYS = 30;
