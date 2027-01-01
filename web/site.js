/* What the pages share. Each page gives draw() the numbers of the day, which the site reads every night. */
/* the language is the one picked on the map or here, and it is kept in the browser */
const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { } } };
const fr = store.get('atlas-lang') === 'fr', L = (en, f) => fr ? f : en, LOC = fr ? 'fr-FR' : 'en-GB', NB = '\u00a0';
let FR = {};                                                                                                            // the French of the texts of the day, under their English
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const num = (v, d = 0) => (Math.abs(v) < 10 ** -d / 2 ? 0 : v).toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d }).replace('-', '−');
const price = v => num(v, v < 200 ? 2 : 0);
const signed = (v, d = 1) => (Math.abs(v) < 10 ** -d / 2 ? '' : v > 0 ? '+' : '') + num(v, d);
const per = L('%', NB + '%');
const pct = (v, d = 1) => v == null ? '<span class="soft">–</span>' : `<span class="${Math.abs(v) < 10 ** -d / 2 ? 'soft' : v > 0 ? 'up' : 'down'}">${signed(v, d)}${per}</span>`;
const first = t => fr ? t.replace(/^1 /, '1er ') : t;
const day = (d, year = true) => { const [y, m, n] = d.split('-').map(Number); return first(new Date(y, m - 1, n || 1).toLocaleDateString(LOC, { ...(n ? { day: 'numeric' } : {}), month: 'long', ...(year ? { year: 'numeric' } : {}) })); };
const brief = (end, n) => i => { const d = new Date(end + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() - (n - 1 - i) * 7); return first(d.toLocaleDateString(LOC, { day: 'numeric', month: 'short', timeZone: 'UTC' })); };      // the week of a point, n points ending on that day
const month = d => day(d, false), usd = v => fr ? (v >= 1e6 ? num(v / 1e6, 1) + ' million' + (v >= 2e6 ? 's' : '') + ' de' : num(v, v < 200 ? 1 : 0)) + NB + '$' : '$' + (v >= 1e6 ? num(v / 1e6, 1) + ' million' : num(v, v < 200 ? 1 : 0));
/* "EIA, 30 Dec 2026" keeps its name and turns its date */
const MOIS = { Jan: 'janvier', Feb: 'février', Mar: 'mars', Apr: 'avril', May: 'mai', Jun: 'juin', Jul: 'juillet', Aug: 'août', Sep: 'septembre', Oct: 'octobre', Nov: 'novembre', Dec: 'décembre' };
const SAYS = [[/^White House/, 'Maison-Blanche'], [/^EU Regulation/, 'Règlement (UE)'], [/Chinese customs/g, 'douanes chinoises'], [/from douanes/g, 'd’après les douanes'], [/^douanes/, 'Douanes'], [/^Indian coal ministry/, 'Ministère indien du charbon'], [/^Indonesian energy ministry/, 'Ministère indonésien de l’énergie'], [/half year reports of nine companies/, 'comptes semestriels de neuf entreprises'], [/Reuters column/, 'chronique de Reuters'], [/from the nickel study group/, 'd’après le groupe d’étude du nickel'], [/, free news/g, ', article gratuit'], [/ via /g, ' par '], [/, from /g, ', d’après '], [/, on /g, ', sur ']];
const source = s => !fr || !s ? s : SAYS.reduce((a, [x, y]) => a.replace(x, y), s.replace(/\b(?:(\d\d?) )?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (20\d\d)\b/g, (_, d, m, y) => (d ? (d === '1' ? '1er' : d) + ' ' : '') + MOIS[m] + ' ' + y));
let GONE = new Set();                                                                                                   // links that answered "no such page" on three nights
const link = (s, t = source(s[0])) => s[2] && !GONE.has(s[2]) ? `<a href="${esc(s[2])}" target="_blank" rel="noopener">${esc(t)}</a>` : esc(t) + (s[2] ? L(', page gone', ', page disparue') : '');
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const list = a => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + L(' and ', ' et ') + a.at(-1);
const the = p => /^(United States|Gulf|Philippines)/.test(p) ? 'the ' + p : p;
const from = p => fr ? FR['from ' + p] || 'de ' + p : the(p), to = p => fr ? FR['to ' + p] || p : the(p);                 // "de Chine" and "la Chine"
const way = t => cap(from(t.frm)) + L(' to ', ' vers ') + to(t.to);
const unit = u => u.replace('$/day', L('$ a day', '$ par jour')).replace('$/jour', '$ par jour').replace('$/box', '$ a box').replace('$/conteneur', '$ le conteneur');
const low = s => /^[A-Z]{2}/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1);
const old = f => f.old ? ` <i class="old">${L(`${Math.round(f.old / 30)} months old`, `a ${Math.round(f.old / 30)} mois`)}</i>` : '';
const TONE = { tight: 'tight', long: 'long', mixed: '' };
/* the map that shows an event, or the headline itself */
const spot = e => e.p && (e.c.length || e.same?.length) ? `./#${(e.same || [])[0]?.replace(':', '-n-') || e.c[0] + '-n-' + e.id}` : '';

/* a line chart. rows is [{n, c, v}], x the label of a point, and a point can be missing */
function lines(rows, x, o = {}) {
  const W = o.w || 300, H = o.h || 110, G = 36, B = 18, all = rows.flatMap(r => r.v).filter(v => v != null), lo0 = Math.min(...all), hi0 = Math.max(...all), span = hi0 - lo0 || Math.abs(hi0) * .1 || 1;
  const flat = !o.zero && span < Math.abs(hi0) * .012, mid = (lo0 + hi0) / 2, lo = o.zero ? 0 : flat ? mid * .98 : lo0 - span * .08, hi = flat ? mid * 1.02 : hi0 + span * .08, n = Math.max(...rows.map(r => r.v.length)), X = i => G + (W - G - 6) * (n < 2 ? .5 : i / (n - 1)), Y = v => 6 + (H - B - 6) * (1 - (v - lo) / (hi - lo)), wide = o.zero ? hi0 : span, f = o.f || (v => num(v, hi0 >= 1000 ? 0 : wide < 3 ? hi0 >= 100 ? 1 : 2 : wide < 30 ? 1 : 0));
  const ticks = o.zero ? [0, hi0 / 2, hi0] : flat ? [mid] : [lo0, mid, hi0], path = v => v.map((y, i) => y == null ? '' : (i && v[i - 1] != null ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(y).toFixed(1)).join(''), ends = o.ends || [0, n - 1];
  return `<div class="plot" data-plot='${esc(JSON.stringify({ L: G, W, n, x: Array.from({ length: n }, (_, i) => x(i)), r: rows.map(r => [r.n, r.v.map(v => v == null ? '' : f(v))]) }))}'><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(rows.map(r => `${r.n}${L(' from ', ' de ')}${f(r.v.find(v => v != null))}${L(' to ', ' à ')}${f(r.v.filter(v => v != null).at(-1))}`).join(', '))}">
${ticks.map(t => `<path class="grid" d="M${G} ${Y(t).toFixed(1)}H${W - 6}"/><text class="axis" x="${G - 5}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${f(t)}</text>`).join('')}
${ends.map((i, k) => `<text class="axis" x="${X(i)}" y="${H - 3}" text-anchor="${k ? k === ends.length - 1 ? 'end' : 'middle' : 'start'}">${esc(x(i))}</text>`).join('')}
${rows.map(r => `<path d="${path(r.v)}" fill="none" stroke="${r.c}" stroke-width="${r.w || 2}" stroke-linejoin="round" stroke-linecap="round"/>${o.dots ? r.v.map((v, i) => v == null ? '' : `<circle cx="${X(i).toFixed(1)}" cy="${Y(v).toFixed(1)}" r="3.4" fill="${r.c}" stroke="#fff" stroke-width="1.4"/>`).join('') : ''}`).join('')}<path class="cross" d="" stroke="#17212b" stroke-width="1" stroke-dasharray="2 2"/></svg><div class="tip"></div></div>`;
}
document.addEventListener('pointermove', e => {
  const p = e.target.closest?.('.plot'); document.querySelectorAll('.plot.on').forEach(q => { if (q !== p) { q.classList.remove('on'); q.querySelector('.tip').style.display = 'none'; q.querySelector('.cross').setAttribute('d', ''); } });
  if (!p) return; const d = p.d ||= JSON.parse(p.dataset.plot), b = p.getBoundingClientRect(), k = b.width / d.W, i = Math.max(0, Math.min(d.n - 1, Math.round(((e.clientX - b.left) / k - d.L) / (d.W - d.L - 6) * (d.n - 1)))), x = d.L + (d.W - d.L - 6) * (d.n < 2 ? .5 : i / (d.n - 1)), t = p.querySelector('.tip');
  p.classList.add('on'); t.innerHTML = `${esc(d.x[i])}${d.r.map(r => r[1][i] ? `<br>${d.r.length > 1 ? esc(r[0]) + ' ' : ''}<b>${esc(r[1][i])}</b>` : '').join('')}`; t.style.display = 'block'; t.style.left = Math.max(t.offsetWidth / 2, Math.min(b.width - t.offsetWidth / 2, x * k)) + 'px'; t.style.top = '2px';
  p.querySelector('.cross').setAttribute('d', `M${x} 4V${p.querySelector('svg').viewBox.baseVal.height - 18}`);
});
/* rows that open on a click, one at a time */
function folds(box, more) {
  box.addEventListener('click', e => {
    const b = e.target.closest('button[aria-expanded]'); if (!b) return; const was = b.getAttribute('aria-expanded') === 'true';
    box.querySelectorAll('[aria-expanded=true]').forEach(x => { x.setAttribute('aria-expanded', 'false'); x.nextElementSibling?.remove(); }); if (was) return;
    b.setAttribute('aria-expanded', 'true'); b.insertAdjacentHTML('afterend', more(b.dataset.id)); if (b.getBoundingClientRect().top < 0) b.scrollIntoView();
  });
}
/* the bar and the title of the page. A change of language draws the page again */
if (fr) { document.documentElement.lang = 'fr'; document.querySelectorAll('[data-fr]').forEach(x => x.textContent = x.dataset.fr); document.title = `${$('.menu [aria-current]')?.textContent || 'Fret'}, ${$('.brand').textContent}`; }
for (const l of ['en', 'fr']) { const b = $('#l-' + l); if (!b) continue; b.setAttribute('aria-pressed', fr === (l === 'fr')); b.onclick = () => { if (fr !== (l === 'fr')) { store.set('atlas-lang', l); location.reload(); } }; }
/* puts the French in the place of the English, except where a text is a key, a link, a date or the title of a press article */
const KEEP = new Set(['id', 'k', 'g', 'm', 'route', 'rate', 'chain', 'market', 'tone', 'kind', 'url', 'd', 'state', 'group', 'source', 'src', 'frm', 'to', 'same', 'c', 'board', 'gone']);
function translate(v, key) {
  if (typeof v === 'string') return FR[v] ?? v;
  if (Array.isArray(v)) return v.map(x => translate(x, key));
  if (v && typeof v === 'object') for (const k in v) if (!KEEP.has(k)) v[k] = translate(v[k], k);
  return v;
}
const read = f => fetch(f, { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
Promise.all([read('today.json'), fr ? read('fr.json').catch(() => ({})) : {}]).then(([T, words]) => {
  FR = words; GONE = new Set(T.gone);
  if (fr) { for (const rows of Object.values(T.board)) rows.forEach(r => r.n = FR[r.n] ?? r.n); translate(T); for (const m of T.balance.markets) m.said = FR[m.state] ?? m.state; }
  document.querySelectorAll('.wait').forEach(x => x.remove()); draw(T);
}).catch(e => { console.error(e); const w = $('.wait'); if (w) w.textContent = L('The numbers of the day did not load. Please reload the page.', 'Les chiffres du jour ne se sont pas chargés. Rechargez la page.'); });
