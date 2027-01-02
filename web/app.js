{
/* ---------- small helpers ---------- */
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const T = window.TEXT, SHIP = window.SHIPS, FL = window.FLEET;
const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { } } };
const visit = { get: k => { try { return sessionStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { sessionStorage.setItem(k, v); } catch { } } };      // kept until the tab is closed
const host = /github\.io$/.test(location.hostname) || /\/atlas\//.test(location.pathname);       // inside the monitor, which is in English
let lang = store.get('atlas-lang') || (!host && (navigator.language || 'en').toLowerCase().startsWith('fr') ? 'fr' : 'en');
/* numbers never break away from their thousands or their unit */
const glue = s => typeof s === 'string' ? s.replace(/(\d) (?=\d{3}(?!\d))/g, '$1\u202f').replace(/(\d) (?=(?:Mt|kt|t|%|m|dwt|tpl|km|bcm|Gm³|m³)(?![\wÀ-ÿ]))/g, '$1\u00a0') : s;
const tr = v => glue(Array.isArray(v) ? v[lang === 'fr' ? 1 : 0] : v);
const oneOf = (v, u) => lang === 'fr' && v < 2 ? tr(u).replace(/^(million|milliard|billion|tonne)s\b/, '$1') : tr(u);      // French counts from two, 1,5 million de barils
const loc = () => lang === 'fr' ? 'fr-FR' : 'en-GB';
const num = (n, d = 0) => n.toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
/* containers of a trade in a year, 25 tonnes each unless the page says otherwise, rounded to what the figure is worth */
const inBox = r => CH.page.box?.[r.s] || 25, boxes = r => { const n = r.kt * 1000 / inBox(r), k = n < 100 ? 1 : n < 1000 ? 10 : 100; return Math.max(1, Math.round(n / k) * k); };
const mass = kt => kt >= 1000 ? num(kt / 1000, kt < 9950 ? 1 : 0) + '\u00a0Mt' : kt < .9995 ? num(kt * 1000) + '\u00a0t' : num(kt, kt < 20 ? 1 : 0) + '\u00a0kt';
const pct = v => num(v * 100, v < .0995 ? 1 : 0) + (lang === 'fr' ? '\u00a0%' : '%');
const part = v => v < .0005 ? '<' + num(.1, 1) + (lang === 'fr' ? '\u00a0%' : '%') : pct(v);
const usd = v => '$' + num(v, v < 10 ? 2 : v < 100 ? 1 : 0);
const big = v => v >= 1e6 ? '$' + num(v / 1e6, v < 1e7 ? 2 : 1) + (lang === 'fr' ? '\u00a0M' : 'm') : '$' + num(Math.round(v / 1000)) + 'k';
const cap = x => x.charAt(0).toUpperCase() + x.slice(1), sum = a => a.reduce((x, y) => x + y, 0);
const reduce = matchMedia('(prefers-reduced-motion:reduce)');
const LONG = { AE: ['UAE', 'Émirats'], US: ['United States', 'États-Unis'], KR: ['South Korea', 'Corée du Sud'], TR: ['Turkey', 'Turquie'], RU: ['Russia', 'Russie'], CI: ['Ivory Coast', 'Côte d’Ivoire'], GB: ['United Kingdom', 'Royaume-Uni'], CN: ['China', 'Chine'], LA: ['Laos', 'Laos'], CD: ['DR Congo', 'RD Congo'], CG: ['Congo', 'Congo'], MM: ['Myanmar', 'Birmanie'], VN: ['Vietnam', 'Vietnam'], KG: ['Kyrgyzstan', 'Kirghizistan'], FK: ['Falkland Islands', 'Îles Malouines'], CZ: ['Czechia', 'Tchéquie'], DO: ['Dominican Rep.', 'Rép. dominicaine'], EU: ['Europe', 'Europe'], HK: ['Hong Kong', 'Hong Kong'] };
let dn = {};
const country = c => LONG[c] ? tr(LONG[c]) : ((dn[lang] ||= new Intl.DisplayNames([lang], { type: 'region' })).of(c) || c);

/* ---------- state ---------- */
let A = null, IX = [], PL = null, FR = null, CH = null;                       // atlas, light index of every route, places, freight market, current chain
let R = [], byId = {}, NEWS = [], chains = [], ST = [], S = {}, MADE = [];    // the parts of the current chain, for short names
const got = {}, on = {};
let ship = null, sel = null, hover = null, tab = 'home', make = false, sortBy = 'kt', hist = [], world = [], playing = !reduce.matches, day = 0;
const MK = { hire: {}, fuel: null, route: null, kn: null, cargo: null };      // the market typed in the voyage tab
const isF = () => CH.page.type === 'freight';
const title = r => r.t ? tr(r.t) : r.dom ? `${tr(r.lp[0][0]).split(',')[0]} → ${tr(r.dp[0][0]).split(',')[0]}` : `${country(r.o)} → ${country(r.d)}`;
const sn = s => tr(S[s].n), passes = r => !!CH?.co && r.o !== CH.co && r.d !== CH.co, adds = r => !r.dom && !r.hub && !passes(r), leg = r => !isC() && !!(r.dom || r.hub), tons = l => sum(l.filter(r => !r.hub).map(r => r.kt));      // a hub is a second leg of tonnes that another route counts already. A leg inside a country or a second leg is drawn, but it is not one of the trades that are counted
const kept = r => on[r.s] && (!ship || r.g === ship) && (!isC() || way.has(passes(r) ? 'via' : r.o === CH.co ? 'out' : 'in'));              // the parts and the ship that are switched on
const MAIN = 12;                                                             // routes drawn for each product when only the main ones are asked for
let lim = store.get('atlas-lim') === 'all' ? Infinity : +store.get('atlas-lim') || MAIN;
const shown = r => kept(r) && (!!ship || r.rk < lim);                        // on the whole map, only the largest routes of each product
const some = l => l.length ? l : null;
const lit = () => !sel || making() ? null : sel.t === 's' ? some(siteRoutes(siteBy(sel.id)).all) : sel.t === 'r' ? [byId[sel.id]] : sel.t === 'n' ? some([...new Set(sel.list.flatMap(i => evBy(i)?.r || []))].map(i => byId[i]).filter(Boolean)) : sel.t === 'l' ? sel.list.map(i => byId[i]) : null;
const making = () => make && !ship && (!sel || sel.t === 's');        // the output circles stay while a site is open

/* ---------- news ---------- */
let TD = null;                                                                // the numbers of the day, written every night by the site and absent from the private copy
const evs = () => CH.E ||= isC() ? happened(CH.co) : NEWS.concat(cmp() || isF() ? [] : abroad(home()).concat(crowned(home(), 1)), (TD?.hazards || []).filter(h => !cmp() && h.ch?.includes(home())).map(asHazard), (TD?.news?.map || []).filter(e => e.c.includes(home()) && !(e.same || []).some(k => NEWS.some(n => k === home() + ':' + n.id)))).sort((a, b) => a.d < b.d ? 1 : a.d > b.d ? -1 : 0);
const evBy = id => evs().find(e => e.id === id), fresh = e => Date.now() - Date.parse(e.d) < 28 * 864e5;
const kindOf = e => tr(K.k[e.k] || T.ev[e.g] || T.ev.x), atOf = e => e.at ? tr(e.at) : '';
/* one mark for all the events of a place, so that they never cover each other */
function flags(os, pins) {
  const out = []; if (!lay.has('news') && sel?.t !== 'n') return out;
  const far4 = view.k / whole().k < 1.5 && !isC(), gap = far4 ? 27 : 18;      // on the whole world close events share one mark, and the older facts on countries wait for a closer look
  for (const e of evs()) if (e.p && (lay.has('news') || sel.list.includes(e.id)) && !(far4 && e.co && !fresh(e) && !(sel?.t === 'n' && sel.list.includes(e.id)))) for (const o of os) { const X = sx(e.p[0], o), Y = sy(my(e.p[1])); if (X < -12 || X > W + 12 || Y < -12 || Y > H + 12) continue; const g = out.find(g => Math.hypot(g.X - X, g.Y - Y) < gap); if (g) { if (!g.l.includes(e)) g.l.push(e); } else out.push({ X, Y, l: [e] }); }
  if (pins) {
    const put = pins.map(p => [p.X, p.Y, p.r]); for (const g of out) { g.now = g.l.some(fresh); g.r = g.now ? 9 : 6.5; }
    for (const g of out.sort((a, b) => b.now - a.now)) { const r = g.r * 1.2, x = g.X, y = g.Y; let at = [x + 5, y - 14]; seek: for (const d of [0, 10, 15, 20, 26, 33, 41]) for (let i = 0; i < (d ? 12 : 1); i++) { const t = -Math.PI / 2 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * Math.PI / 6, a = x + Math.cos(t) * d, b = y + Math.sin(t) * d; if (put.every(p => Math.hypot(p[0] - a, p[1] - b) > p[2] + r - 1)) { at = [a, b]; break seek; } } [g.X, g.Y] = at; if (Math.hypot(at[0] - x, at[1] - y) > 24) g.from = [x, y]; put.push([...at, r]); }
    return out;
  }
  const near4 = out.length ? spots(lit()) : []; for (const g of out) { g.now = g.l.some(fresh); g.r = g.now ? 9 : 6.5; if (near4.some(s => os.some(o => Math.hypot(sx(s.x, o) - g.X, sy(my(s.y)) - g.Y) < 11))) { g.X += 5; g.Y -= 14; } } return out;      // a flag stands beside the mine or the port, not on it
}
function flag(c, g) {
  const hot = sel?.t === 'n' && g.l.some(e => sel.list.includes(e.id)) || hover?.t === 'n' && g.l.some(e => hover.list.includes(e.id)), r = g.r, m = g.l.length;
  if (g.from) for (const [w, k] of [[3.2, col.halo], [1.1, '#14181b']]) { c.beginPath(); c.moveTo(...g.from); c.lineTo(g.X, g.Y); c.lineWidth = w; c.strokeStyle = k; c.stroke(); }
  c.save(); c.translate(g.X, g.Y); c.beginPath(); c.moveTo(0, -r * 1.25); c.lineTo(r * 1.25, 0); c.lineTo(0, r * 1.25); c.lineTo(-r * 1.25, 0); c.closePath(); c.lineJoin = 'round'; c.lineWidth = hot ? 6 : 3.6; c.strokeStyle = hot ? col['map-ink'] : col.halo; c.stroke(); c.lineWidth = 1.4; c.strokeStyle = '#14181b'; c.fillStyle = g.now ? col.warn : '#fff4cf'; c.fill(); c.stroke();
  c.fillStyle = '#14181b'; c.textAlign = 'center'; c.textBaseline = 'middle'; if (g.now || m > 1) { c.font = `800 ${g.now ? 12 : 10}px ${F}`; c.fillText(m > 1 ? m : '!', 0, .8); } c.restore();
}
const KN = { box: 14, ror: 14, lng: 16, lpg: 16, vlcc: 12, szmx: 12, afra: 12, lr1: 12, mr: 12, ctk: 11 };
const days = (r, nm = r.nm) => nm / (KN[r.g] || 10.7) / 24;
/* a map that sets four months beside the same ones a year earlier. Each trade knows what it was and what it is */
const cmp = () => CH.page.cmp, home = () => CH.page.of || CH.id, gone = r => r.was != null && r.now < 30;
const change = (a, b) => b < 30 ? tr(T.c_gone) : a < 30 ? tr(T.c_new) : b >= a * 3 ? '×' + num(b / a, b / a < 9.5 ? 1 : 0) : (b >= a ? '+' : '−') + pct(Math.abs(b / a - 1));
/* what the ships carry on an average day. A year of trade is never at sea at once */
const afloat = () => { const l = ST.map(s => { const a = R.filter(r => r.s === s && r.cargo && !r.land && adds(r)), d = r => days(r) / 365, t = sum(a.map(r => r.kt * d(r))), w = sum(a.map(r => (r.w || 0) * d(r))); return t < 1 ? '' : `<i style="--c:var(--${s})"></i><span>${sn(s)}</span><b>${amt(t, s)}${w ? ', ' + tr(T.of_year)(part(w)) : ''}</b>`; }).join(''); return l && `<div class="lines" style="margin-top:12px">${l}</div>`; };
const atSea = r => gone(r) ? 0 : r.cargo && !r.land ? r.kt * 1000 / r.cargo * days(r) / (cmp() ? 122 : 365) : 0;
/* tonnes, or the unit of the stage when it is not sold by weight */
const act = s => tr(CH.page.make?.n?.[s] || S[s].act);
const amt = (kt, s) => { const u = S[s]?.u; return u ? num(kt / u.f, kt / u.f < 10 ? 1 : 0) + '\u00a0' + tr(u.n) : mass(kt); };
const heft = r => cmp() ? Math.abs(r.now - r.was) : CH.lw(r);                      // what puts a trade before another
const share = r => cmp() ? change(r.was, r.now) : r.hub ? tr(T.hub) : r.w == null ? '' : (r.wa ? '≈\u00a0' : '') + part(r.w), wshare = a => { const l = a.filter(r => !r.hub); const miss = l.filter(r => r.w == null); return !l.length || tons(miss) > tons(l) * .05 ? '' : (l.some(r => r.wa) || miss.length ? '≈\u00a0' : '') + part(sum(l.map(r => r.w || 0))); };
const aside = r => r.dom && !isC() ? tr(T.dom) : share(r), both = (kt, s, p) => amt(kt, s) + (p ? ', ' + p : ''), wOf = r => tr(r.wn || (isC() ? ALL.st[r.ch][r.st].of : S[r.s].w?.of) || '');
/* the hundred percent of a product. What is drawn now, the other routes of the map, the trades too small for it and what never leaves its country */
const fold = s => { const W = S[s].w, X = S[s].x; if (!W || !X || cmp()) return null; const a = R.filter(r => r.s === s && adds(r)), now = sum(a.filter(r => ship ? r.g === ship : r.rk < lim).map(r => r.w || 0)), map = sum(a.map(r => r.w || 0)), out = Math.max(X.p, map); return { now, map: map - now, small: out - map, home: 1 - out, out, e: X.e || W.a, r: X.r }; };
const FOLD = ['now', 'map', 'small', 'home'], foldBar = f => { const k4 = FOLD.filter(k => f[k] > .0005); return `<span class="fold" aria-hidden="true">${k4.map(k => `<i class="${k}" style="flex:${f[k].toFixed(4)}"></i>`).join('')}</span><span class="figs">${k4.map(k => `<span><i class="${k}"></i><span><strong>${pct(f[k])}</strong> ${tr(T.fold[k === 'home' && f.r || k])}</span></span>`).join('')}</span>`; };
const sent = s => { const f = fold(s), use = S[s].w?.n[0] === 'World use'; return f && S[s].w.n[0] !== 'World capacity' ? (f.e ? '≈\u00a0' : '') + tr(use ? T.imported : T.exported)(pct(f.out)) : ''; };
const folds = () => { const l = ST.filter(s => fold(s)); return l.length ? `<section class="folds"><h2>${tr(T.fold_h)}</h2><p class="lead">${tr(T.fold_p)(Object.fromEntries(l.map(s => [fold(s).r, 1])))}${l.some(s => fold(s).map > .0005) ? ' ' + tr(T.fold_s) : ''}</p>${l.map(s => `<div class="f4" style="--c:var(--${s})"><b>${sn(s)}</b><em>${amt(S[s].w.v, s)}${S[s].w.el ? ' ' + esc(tr(S[s].w.el)) : ''}${sent(s) ? ', ' + sent(s) : ''}</em>${foldBar(fold(s))}</div>`).join('')}</section>` : ''; };
/* the share of a coloured tile. The whole bar is what the world makes, the white part is what the routes drawn carry, and the words below say it */
const sumW = l => sum(l.filter(r => !r.hub).map(r => r.w || 0)), gauge = (l, p, W, s) => `<span class="gauge"><i aria-hidden="true"><s style="width:${Math.min(100, sumW(l) * 100).toFixed(1)}%"></s></i><span>${tr(T.w_cap)(p, tr(W.n))} <small>(${amt(W.v, s)}${W.el ? ' ' + tr(W.el) : ''})</small></span></span>`;
const madeOf = (v, s) => { const u = CH.page.make.u?.[s]; return u ? num(v, v < 10 ? 1 : 0) + '\u00a0' + tr(u) : mass(v); };

/* ---------- mines, plants and ports ---------- */
const LAY = { mine: 'mine', field: 'mine', plant: 'plant', store: 'plant', hub: 'plant', lng_out: 'port', lng_in: 'port', port: 'port' }, MARK = { mine: 'M6 1.2L11.2 10.4H.8z', plant: 'M1.6 1.6H10.4V10.4H1.6z', port: 'M6 1A5 5 0 1 0 6 11A5 5 0 1 0 6 1z' };
const ICON = { ...MARK, pipe: 'M0 4H12M0 8H12', route: 'M.8 9.6C3 1.4 6 11.4 11.2 2.4', news: 'M6 .6L11.4 6L6 11.4L.6 6z' };
const lay = new Set((visit.get('atlas-layers') ?? 'mine,plant,port,pipe,route,news').split(',').filter(k => ICON[k]));      // everything is on at each visit, one click takes a layer away
let SI = null, wait4 = null;                                                 // every site of the atlas, loaded the first time one is asked for
const loadSites = () => wait4 ||= get('sites.json').then(d => { SI = d; dirty = true; }).catch(() => { wait4 = null; });
let LC = null, waitL = null;                                                  // the smaller mines, fields and plants of each country. Only the view of their country shows them
const loadLocal = () => waitL ||= Promise.all([loadSites(), get('local.json')]).then(([, d]) => { d.o = SI.words.length; SI.words.push(...d.w); LC = d; dirty = true; }).catch(() => { waitL = null; });
const layers = () => (isF() || cmp() ? ['port'] : ['mine', 'plant', 'port'].filter(k => k !== 'plant' || CH.id !== 'gas' && CH.id !== 'coal')).concat(!make && (isC() ? PP.some(p => p.c.includes(CH.co)) : CH.id === 'oil') ? 'pipe' : [], make ? 'route' : [], 'news'), layName = k => tr(T.places[isC() ? 'co' : CH.id]?.[k] || T.places[''][k]);
let RS = null, waitR = null;                                                  // proven reserves by country and by place
const loadRes = () => waitR ||= get('reserves.json').then(d => { RS = d; dirty = true; if (make) render(); }).catch(() => { waitR = null; });
const mats = c => RS ? Object.values(RS.m).filter(m => m.ch === (c || CH.id)) : [], resOf = id => mats().filter(m => m.c[id]).map(m => ({ m, ...m.c[id] }));
const rv = v => num(v, v >= 100 || v >= 10 && v % 1 === 0 ? 0 : v >= 1 ? 1 : v >= .1 ? 2 : 3);
const deposit = p => p.i ? sitesHere().find(s => s.i === p.i) || null : RS.places[p.j];                  // a place already on the map, or one that only has a reserve figure
const STEP4 = { mine: 0, field: 0, plant: 1, lng_out: 2, lng_in: 2, store: 3, hub: 4 }, heavy = s => s.g || 0;      // the order of the kinds in a list, and what a place weighs on the world market, for the order and the size only
/* how a place looks. Nothing when it works, else it stopped, it is being built, or it is a deposit that nobody mines */
const look = s => s.k === 'deposit' ? making() ? 'dep' : ['', 'stop', 'dep'][s.t] : s.is || '';
const resName = p => tr(p.l || deposit(p)?.n || ''), resShare = r => tr(r.m.more ? T.w_most : T.w_world)(part(r.v / r.m.w)), resUnit = (m, v) => oneOf(v, m.pu || m.u), resKind = p => [T.r_kind, T.r_kind2, T.r_kind3][p.k || 0];
/* the deposits with a published figure that are not among the mines and fields of the map */
const extra = () => { if (!RS) return []; if (CH.X) return CH.X; const a = []; for (const m of mats()) for (const c in m.c) for (const p of m.c[c].p || []) if (p.j != null) { const d = RS.places[p.j]; let v = a.find(z => z.j === p.j); if (!v) a.push(v = { j: p.j, i: 'dep-' + p.j, k: 'deposit', n: d.n, c, x: d.x, y: d.y, t: d.t, s: [m.s], z: 0, h: [] }); v.h.push([m, p]); if (!v.s.includes(m.s)) v.s.push(m.s); } return CH.X = a; };
const sitesHere = () => CH.Z || SI?.sites[CH.id] || [], near = (a, b) => Math.abs(a.x - b.x) < .8 && Math.abs(a.y - b.y) < .8;
/* the seaports of the routes, with what goes through them */
function portsHere() {
  if (CH.P) return CH.P; const m = new Map();
  for (const r of R) if (!r.land && !r.pn) for (const [side, l] of [['out', r.lp], ['in', r.dp]]) for (const p of l) {
    if (isC() && (side === 'out' ? r.o : r.d) !== CH.co && !(r.tc?.includes(CH.co) && HB.lent?.[p[1] + ',' + p[2]] === CH.co)) continue;
    const k = p[1] + ',' + p[2]; let v = m.get(k); if (!v) { const e = [].concat(p[0])[0]; m.set(k, v = { i: 'port-' + plain(e).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), k: 'port', n: p[0], x: p[1], y: p[2], c: (side === 'out' ? r.o : r.d), s: [], out: [], in: [], q: 0, g: 1, g4: [] }); }
    const g4 = deck(r); if (g4 && !v.g4.includes(g4)) v.g4.push(g4);
    v[side].push(r.id); v.q += r.kt / l.length; if (!v.s.includes(r.s)) v.s.push(r.s); if (!p[3]) v.g = 0;
  }
  /* in a country, the terminals of one port stand together. They share a word of their name and lie within 35 km */
  const wd = p => plain([].concat(p.n)[0]).split(/[^a-z]+/).filter(w => w.length > 3 && !/^(port|island|anchorage|terminal|ship|field|offshore|mouth|baie|bay)$/.test(w)), join4 = l => { const keep = []; for (const v of l.sort((p, q) => q.q - p.q)) { const u = keep.find(u => Math.hypot((u.x - v.x) * Math.cos(v.y * Math.PI / 180), u.y - v.y) < .32 && wd(u).some(w => wd(v).includes(w))); if (!u) { keep.push(v); v.at = [[v.x, v.y]]; continue; } u.at.push([v.x, v.y]); u.out.push(...v.out); u.in.push(...v.in); u.q += v.q; u.g = Math.min(u.g, v.g); for (const k of ['s', 'g4']) for (const z of v[k]) if (!u[k].includes(z)) u[k].push(z); } return keep; };
  const a = isC() ? join4([...m.values()]) : [...m.values()], top = Math.max(1, ...a.map(p => p.q)), n = {}; a.sort((p, q) => q.q - p.q).forEach(p => { p.z = Math.sqrt(p.q / top); n[p.i] = (n[p.i] || 0) + 1; if (n[p.i] > 1) p.i += '-' + n[p.i]; }); return CH.P = a;
}
const siteBy = id => sitesHere().find(s => s.i === id) || portsHere().find(p => p.i === id) || extra().find(p => p.i === id);
function siteRoutes(s) {
  if (!s || s.loc) return { out: [], in: [], all: [] }; const pickR = f => R.filter(r => f(r)), at1 = (l, s) => l.some(p => near({ x: p[1], y: p[2] }, s)), link = CH.page.links || {}; let out = [], inn = [];
  if (s.k === 'deposit') return { out, in: inn, all: [] };
  if (s.k === 'port') { out = s.out.map(i => byId[i]); inn = s.in.map(i => byId[i]); }
  else if (s.k === 'lng_out') { out = pickR(r => (r.ch ? r.ch === 'gas' && r.st : r.s) === 's1' && r.o === s.c && at1(r.lp, s)); }
  else if (s.k === 'lng_in') { inn = pickR(r => (r.ch ? r.ch === 'gas' && r.st : r.s) === 's1' && r.d === s.c && at1(r.dp, s)); }
  else if (isC()) out = pickR(r => r.o === s.c && r.ch === s.ch && s.st.includes(r.st) && !r.dom);
  else { out = pickR(r => r.o === s.c && s.s.includes(r.s) && !r.dom); if (s.k === 'plant') inn = pickR(r => r.d === s.c && !s.s.includes(r.s) && s.s.some(k => link[r.s]?.includes(k))); }
  return { out, in: inn, all: out.concat(inn) };
}
/* what is drawn now. On the whole map, every site and the ports of the routes shown. Once something is open, only its countries */
function spots(L) {
  const own = sel?.t === 's' ? siteBy(sel.id) : null, C = (L || own) && !making() ? new Set((L || []).flatMap(r => [r.o, r.d]).concat(own ? own.c : [], CH.co || [])) : null, a = [];
  if (lay.has('mine') || lay.has('plant') || lay.has('port')) for (const s of sitesHere()) if (s === own || !s.dup && lay.has(LAY[s.k]) && s.s.some(k => on[k]) && (!C || C.has(s.c))) a.push(s);
  if ((making() || isC()) && lay.has('mine')) for (const s of extra()) if (s.s.some(k => on[k])) a.push(s);
  if (own && !a.includes(own)) a.push(own);
  if (lay.has('port')) { const ids = new Set((L || R.filter(shown)).map(r => r.id)), G = CH.id === 'gas' ? sitesHere().filter(s => LAY[s.k] === 'port') : []; for (const p of portsHere()) if (p !== own && p.out.concat(p.in).some(i => ids.has(i)) && !(G.length && p.s.every(k => k === 's1') && G.some(g => near(g, p)))) a.push(p); }
  return a.sort((p, q) => (q === own) - (p === own) || q.z - p.z);
}
const tone = s => s.k === 'plant' ? s.s.at(-1) : s.s[0];
/* one sign. Full when the place works, barred when it stopped, dotted while it is being built, hollow for a deposit */
function sign(c, g, X, Y, r, color, is, hot) {
  const shape = () => { c.beginPath(); if (g === 'mine') { c.moveTo(X, Y - r * 1.1); c.lineTo(X + r * 1.08, Y + r * .8); c.lineTo(X - r * 1.08, Y + r * .8); c.closePath(); } else if (g === 'plant') c.rect(X - r * .86, Y - r * .86, r * 1.72, r * 1.72); else if (g === 'store') { c.ellipse(X, Y - r * .66, r * .84, r * .36, 0, Math.PI, 0); c.ellipse(X, Y + r * .66, r * .84, r * .36, 0, 0, Math.PI); c.closePath(); } else c.arc(X, Y, r * .92, 0, 7); }, lid = k => { if (g !== 'store') return; c.beginPath(); c.ellipse(X, Y - r * .66, r * .84, r * .36, 0, 0, Math.PI); c.lineWidth = 1.3; c.strokeStyle = k; c.stroke(); };      // a store is a tank with its lid
  shape(); c.lineJoin = 'round'; c.lineWidth = hot ? 5 : 3; c.strokeStyle = hot ? col['map-ink'] : col.halo; c.stroke(); if (!is) { c.fillStyle = color; c.fill(); lid(col.halo); return; }
  c.fillStyle = col.halo; c.fill(); c.strokeStyle = color; c.lineWidth = 1.7; if (is === 'stop') { c.save(); c.clip(); c.beginPath(); c.moveTo(X - r * 1.3, Y + r * 1.3); c.lineTo(X + r * 1.3, Y - r * 1.3); c.stroke(); c.restore(); c.strokeStyle = color; c.lineWidth = 1.7; shape(); }
  if (is === 'build') c.setLineDash([2.5, 2]); c.stroke(); c.setLineDash([]); lid(color);
}
/* in a country no sign covers another. The largest ones keep their place, the others step aside a little with a thin line to their true point, and those that find no room are a dot until one looks closer. At the closest zoom they may step further, so that every place has its sign */
const SPR = { key: '', at: new Map(), less: 0 };
function spread(l) {
  const q = Math.log(1.06), k = Math.exp(Math.round(Math.log(view.k) / q) * q), own = sel?.t === 's' ? sel.id : '', key = [CH.id, k.toFixed(2), [...lay], ST.filter(s => on[s]), own, l.length, W < 620].join('|'); if (SPR.key === key) return SPR;
  const put = [], at = new Map(), was = SPR.less; let less = 0; const first = s => s.i === own ? 9 : s.k === 'port' ? s.z * .8 : s.z, n4 = CH.Z.length, z = Math.min(1.5, .8 + .2 * zf() * view.k / whole().k) * (W < 620 ? .85 : 1) * (n4 > 120 ? .84 : n4 > 60 ? .9 : 1);
  for (const s of l.slice().sort((a, b) => first(b) - first(a))) {
    const r = (4 + 4.8 * s.z) * z, x = s.x * k, y = -my(s.y) * k, free = (a, b) => put.every(p => { const u = p[0] - a, v = p[1] - b, m = (p[2] + r) * .95 + 1; return u * u + v * v >= m * m; }); let best = null;
    if (s.i === own || free(x, y)) best = [0, 0];
    else { let n = put[0], d0 = 1e9; for (const p of put) { const d = Math.hypot(p[0] - x, p[1] - y); if (d < d0) { d0 = d; n = p; } } const a0 = d0 > .5 ? Math.atan2(y - n[1], x - n[0]) : -Math.PI / 2;
      for (let d = 5; d <= (s.k === 'port' ? 15 : 23) + (k > 90 ? 20 : 0) && !best; d += 3) { const m = Math.max(8, Math.round(d * .8)); for (let i = 0; i < m; i++) { const t = a0 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 2 * Math.PI / m, a = Math.cos(t) * d, b = Math.sin(t) * d; if (free(x + a, y + b)) { best = [a, b]; break; } } } }
    if (best) { put.push([x + best[0], y + best[1], r]); at.set(s, [best[0], best[1], r]); } else less++;
  }
  Object.assign(SPR, { key, at, less }); if (less !== was) setTimeout(note); return SPR;
}
function marks(c, os, L) {
  const out = [], z = Math.min(1.5, .8 + .2 * zf() * view.k / whole().k), small = W < 620 ? .85 : 1, l = spots(L), A4 = isC() ? spread(l).at : null, todo = [];
  for (let i = l.length; i--;) { const s = l[i], at = A4?.get(s), r = at ? at[2] : (s.k === 'deposit' ? 5 : 4.2 + 5.2 * s.z) * z * small; if (A4 && !at) { if (c) for (const o of os) { c.beginPath(); c.arc(sx(s.x, o), sy(my(s.y)), 2.6, 0, 7); c.lineWidth = 2.2; c.strokeStyle = col.halo; c.stroke(); c.fillStyle = col[tone(s)]; c.fill(); } continue; } for (const o of os) { const x = sx(s.x, o), y = sy(my(s.y)), X = x + (at?.[0] || 0), Y = y + (at?.[1] || 0); if (X < -12 || X > W + 12 || Y < -12 || Y > H + 12) continue; out.unshift({ s, X, Y, r }); todo.push([s, X, Y, r, x, y]); } }
  if (c) for (const pass of [[col.halo, 3.2, 2.9], [col['map-ink'], 1.1, 1.7]]) for (const [, X, Y, , x, y] of todo) if (X !== x || Y !== y) { c.setLineDash([]); c.beginPath(); c.moveTo(x, y); c.lineTo(X, Y); c.lineWidth = pass[1]; c.strokeStyle = c.fillStyle = pass[0]; c.stroke(); c.beginPath(); c.arc(x, y, pass[2], 0, 7); c.fill(); }
  if (c) for (const [s, X, Y, r] of todo) {
    if (sel?.t === 's' && sel.id === s.i) for (const [w, k] of [[5.5, col.halo], [2.4, col['map-ink']]]) { c.beginPath(); c.arc(X, Y, r * 1.25 + 4, 0, 7); c.lineWidth = w; c.strokeStyle = k; c.stroke(); }
    const hot = sel?.t === 's' && sel.id === s.i || hover?.t === 's' && hover.id === s.i || hover?.t === 'c' && hover.id === s.c && making(), is = look(s); sign(c, s.k === 'deposit' ? 'mine' : s.k === 'store' || s.k === 'hub' ? 'store' : LAY[s.k], X, Y, r, col[tone(s)], is, hot);
    if (!is && (s.k === 'lng_in' || s.k === 'port' && !s.out.length)) { c.beginPath(); c.arc(X, Y, r * .42, 0, 7); c.fillStyle = col.halo; c.fill(); } }
  return out;
}

/* ---------- map ---------- */
const base = $('#base'), mid = $('#mid'), words = $('#words'), cb = base.getContext('2d'), ct = mid.getContext('2d'), cw = words.getContext('2d'), box = $('#map');
const my = lat => 71.6197 * Math.log(Math.tan(Math.PI / 4 + .4 * lat * Math.PI / 180));
const view = { k: 3, x: 22, y: 12 };
let W = 0, H = 0, dpr = 1, col = {}, kMin = 2, tags = [], dirty = true;
const css = v => { const p = document.createElement('i'); p.style.color = `var(${v})`; document.body.append(p); const c = getComputedStyle(p).color; p.remove(); return c; };
const paint = () => { for (const k of ['sea', 'land', 'land-on', 'coast', 'halo', 'map-ink', 'map-soft', 'ink', 'on-s1', 'on-s2', 'on-s3', 'on-s4', 'bg', 'warn']) col[k] = css('--' + k); for (const k of ['s1', 's2', 's3', 's4']) col[k] = css('--map-' + k); const rgb = c => c.match(/[\d.]+/g).slice(0, 3).map(Number), g = rgb(col.land).map((v, i) => (v + rgb(col.sea)[i]) / 2); for (const s of ['s1', 's2', 's3', 's4']) for (const [k, q] of [['0', .17], ['1', .36]]) col[s + k] = `rgb(${rgb(col[s]).map((v, i) => Math.round(v * q + g[i] * (1 - q))).join(',')})`; dirty = true; };
const zf = () => Math.min(2.6, Math.pow(view.k / 3.2, .38));
const wide = kt => Math.max(1.1, Math.min(17, Math.sqrt(kt / CH.scale) * 13.7) * (CH.co ? .48 : 1)) * zf();
const side = s => S[s].o * 3.1 * zf();
const sx = (x, o = 0) => (x + o - view.x) * view.k + W / 2, sy = y => (view.y - y) * view.k + H / 2;
const wraps = () => { const l = view.x - W / 2 / view.k, r = view.x + W / 2 / view.k, [w, e] = CH?.far || [-200, 200], a = []; for (let o = -720; o <= 720; o += 360) if (o + e > l && o + w < r) a.push(o); return a; };   // a line across the Pacific can run past the edge of the map

function size() {
  const b = box.getBoundingClientRect(); W = b.width; H = b.height; dpr = Math.min(2, devicePixelRatio || 1);
  for (const c of [base, mid, words]) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
  kMin = Math.max(W / 360, 1.55); dirty = true;
}
function whole() { return { k: Math.max(W / 306, H / 235, 1.9), x: W < 620 ? 48 : 21, y: 13 }; }
const kMax = () => isC() ? 130 : 60;
function clampView() { view.k = Math.max(kMin, Math.min(kMax(), view.k)); while (view.x > 180) view.x -= 360; while (view.x < -180) view.x += 360; view.y = Math.max(-62, Math.min(92, view.y)); }
let fly = null, ctl = [298, 60], foot = [348, 74];     // room taken by the switches at the top left and by the legend at the bottom left
const room = () => { const e = $('#sea'), n = $('#note'); ctl = [e.offsetLeft + e.offsetWidth + 6, e.offsetTop + e.offsetHeight + 6]; foot = n.hidden ? [0, 0] : [n.offsetLeft + n.offsetWidth + 6, H - n.offsetTop + 6]; };
function go(v, ms = 650) {
  let dx = v.x - view.x; if (dx > 180) dx -= 360; if (dx < -180) dx += 360;
  if (reduce.matches || !ms) { Object.assign(view, v); clampView(); dirty = true; return; }
  const a = { ...view }, t0 = performance.now();
  fly = t => { const u = Math.max(0, Math.min(1, (t - t0) / ms)), e = 1 - (1 - u) ** 3; view.k = a.k * Math.pow(v.k / a.k, e); view.x = a.x + dx * e; view.y = a.y + (v.y - a.y) * e; clampView(); dirty = true; if (u === 1) fly = null; };
}
function fit(list) {
  if (!list.length) return; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, ref = null;
  for (const r of list) { const L = line(r); let o = 0; const m = L.x[L.x.length >> 1]; if (ref === null) ref = m; else o = 360 * Math.round((ref - m) / 360); for (let i = 0; i < L.x.length; i++) { x0 = Math.min(x0, L.x[i] + o); x1 = Math.max(x1, L.x[i] + o); y0 = Math.min(y0, L.y[i]); y1 = Math.max(y1, L.y[i]); } }
  const k = Math.min(16, (W - 110) / Math.max(4, x1 - x0), (H - 130) / Math.max(4, y1 - y0));
  go({ k: Math.max(kMin, k), x: (x0 + x1) / 2, y: (y0 + y1) / 2 });
}

/* route as one continuous line, with length and the side its colour runs on */
function line(r) {
  const key = r.id, cache = CH.cache; if (cache.has(key)) return cache.get(key);
  const x = [], y = [], f = [], g = []; let last = null;
  for (const c of r.p) {
    const ch = chains[Math.abs(c) - 1], m = ch.n[r.s], b = ch.n.b, n = ch.x.length, rev = c < 0;
    for (let j = 0; j < n; j++) {
      const i = rev ? n - 1 - j : j; let X = ch.x[i];
      if (last !== null) X += 360 * Math.round((last - X) / 360);
      if (j === 0 && x.length) { last = X; continue; }
      x.push(X); y.push(ch.y[i]); f.push(ch.f * (rev ? -1 : 1) * (m[i * 2] * b[i * 2] + m[i * 2 + 1] * b[i * 2 + 1])); g.push(Math.abs(c) - 1); last = X;
    }
  }
  const s = [0]; for (let i = 1; i < x.length; i++) s.push(s[i - 1] + Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]));
  const L = { x, y, s, f, g, len: s.at(-1) || 1 }; cache.set(key, L); return L;
}
function at(L, u) {
  const d = Math.max(0, Math.min(1, u)) * L.len; let a = 0, b = L.s.length - 1;
  while (b - a > 1) { const m = (a + b) >> 1; if (L.s[m] <= d) a = m; else b = m; }
  const q = (d - L.s[a]) / ((L.s[b] - L.s[a]) || 1), dx = L.x[b] - L.x[a], dy = L.y[b] - L.y[a], h = Math.hypot(dx, dy) || 1;
  return { x: L.x[a] + dx * q, y: L.y[a] + dy * q, dx: dx / h, dy: dy / h, f: L.f[a] + (L.f[b] - L.f[a]) * q, g: L.g[b] };
}
function trace(c, xs, ys, ns, o, off) {
  c.beginPath(); let px = 0, py = 0; const N = xs.length;
  for (let i = 0; i < N; i++) {                         // smooth curve through the middle of each segment
    const X = sx(xs[i], o) + ns[i * 2] * off, Y = sy(ys[i]) + ns[i * 2 + 1] * off;
    if (!i) c.moveTo(X, Y); else if (i > 1) c.quadraticCurveTo(px, py, (px + X) / 2, (py + Y) / 2);
    if (i === N - 1) c.lineTo(X, Y); px = X; py = Y;
  }
}
/* tonnes on each piece of sea lane, per stage, for the routes that are visible */
let load = {};
function weigh() { load = Object.fromEntries(ST.map(s => [s, new Map()])); for (const r of R) if (shown(r)) for (const c of r.p) { const k = Math.abs(c) - 1, m = load[r.s], v = m.get(k) || { kt: 0, was: 0, r: [] }; v.r.push(r); v.kt = tons(v.r) || Math.max(...v.r.map(r => r.kt)); v.q = (v.q || 0) + CH.lw(r); v.was += r.was || 0; m.set(k, v); } dirty = true; }
const pen = (c, h, s, o, w, color) => { const d = 4 + w * .9; c.strokeStyle = color; c.lineWidth = w; c.setLineDash(h.land === 1 ? [d, d * 1.5] : []); trace(c, h.x, h.y, h.n[s], o, side(s) * h.f); c.stroke(); if (h.land === 2 && w > 2.4) { c.setLineDash([]); c.strokeStyle = col.land; c.lineWidth = w * .36; c.stroke(); } };
const inView = (h, o) => sx(h.x1, o) > -30 && sx(h.x0, o) < W + 30 && sy(h.y0) > -30 && sy(h.y1) < H + 30;   // y0 is the southern edge

function drawBase() {
  const c = cb, os = wraps(), L = lit(), M = making(), quiet = M ? '1' : '0';
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.fillStyle = col.sea; c.fillRect(0, 0, W, H);
  const mark = new Set(); if (isC()) mark.add(CH.co); else if (L) L.forEach(r => { mark.add(r.o); mark.add(r.d); });
  for (const o of os) {
    c.setTransform(dpr * view.k, 0, 0, dpr * view.k, dpr * sx(0, o), dpr * sy(0)); c.lineWidth = .7 / view.k; c.strokeStyle = col.coast; c.lineJoin = 'round';
    for (const f of world) { c.fillStyle = f.id && (mark.has(f.id) || (hover?.t === 'c' && hover.id === f.id)) ? col['land-on'] : col.land; c.fill(f.p); c.stroke(f.p); }
    if (isC()) { c.lineWidth = 2 / view.k; c.strokeStyle = col['map-ink']; for (const f of world) if (f.id === CH.co) c.stroke(f.p); }
  }
  c.setTransform(dpr, 0, 0, dpr, 0, 0); c.lineCap = 'round'; c.lineJoin = 'round';
  drawPipes(c, os); c.lineCap = 'round'; c.lineJoin = 'round';
  /* under a trade that shrank, a pale band as wide as it was */
  const pale = (h, w) => { c.setLineDash([]); c.strokeStyle = '#bd8878'; c.lineWidth = w; for (const o of os) if (inView(h, o)) { trace(c, h.x, h.y, h.n.s1, o, side('s1') * h.f); c.stroke(); } };
  if (cmp() && !L) for (const [k, v] of load.s1) pale(chains[k], Math.max(wide(v.was), wide(v.q) + 2.4));
  for (const s of ST) {
    if (M && !lay.has('route')) break;
    const m = load[s];
    if (!L && !M && !(cmp() && s === 's1')) { c.strokeStyle = col.halo; c.setLineDash([]); for (const [k, v] of m) { const h = chains[k]; c.lineWidth = wide(v.q) + 2.4; for (const o of os) if (inView(h, o)) { trace(c, h.x, h.y, h.n[s], o, side(s) * h.f); c.stroke(); } } }
    for (const [k, v] of m) { const h = chains[k]; for (const o of os) if (inView(h, o)) pen(c, h, s, o, wide(v.q), col[L || M ? s + quiet : s]); }
  }
  if (L && cmp()) for (const r of L) if (r.s === 's1') for (const p of r.p) pale(chains[Math.abs(p) - 1], Math.max(wide(r.was), wide(r.kt) + 3));
  if (L) for (const pass of [0, 1]) for (const r of L) for (const p of r.p) {
    const h = chains[Math.abs(p) - 1], w = Math.max(2.4, wide(CH.lw(r) || CH.scale * .04));
    for (const o of os) if (inView(h, o)) { if (pass) pen(c, h, r.s, o, w, col[r.s]); else if (!cmp() || r.s !== 's1') { c.setLineDash([]); c.strokeStyle = col.halo; c.lineWidth = w + 3; trace(c, h.x, h.y, h.n[r.s], o, side(r.s) * h.f); c.stroke(); } }
  }
  c.setLineDash([]);
  if (hover?.t === 'l') { const h = chains[hover.k]; c.strokeStyle = col['map-ink']; c.lineWidth = 2; const w = wide(hover.q) / 2 + 3; for (const o of os) if (inView(h, o)) for (const q of [-w, w]) { trace(c, h.x, h.y, h.n[hover.s], o, side(hover.s) * h.f + q); c.stroke(); } }
  cw.setTransform(dpr, 0, 0, dpr, 0, 0); cw.clearRect(0, 0, W, H); const N = isC() ? [] : flags(os); if (M) makers(cw, os, N); else { ports(c, os, L); labels(cw, os, L, N); }
  for (const g of N) flag(cw, g); tags.unshift(...N.map(g => ({ X: g.X - g.r - 5, Y: g.Y - g.r - 5, w: g.r * 2 + 10, h: g.r * 2 + 10, ev: g.l.map(e => e.id) })));
}
function ports(c, os, L) {
  const list = L || R.filter(shown), done = new Set(), rad = L ? 3.6 : Math.min(3.4, 1.5 * zf());
  for (const r of list) for (const p of [r.lp[0], r.dp[0]]) {
    const k = p[1] + ',' + p[2] + r.s; if (done.has(k)) continue; done.add(k);
    for (const o of os) { const X = sx(p[1], o), Y = sy(my(p[2])); if (X < -9 || X > W + 9) continue; c.beginPath(); c.arc(X, Y, rad, 0, 7); c.fillStyle = col.bg; c.fill(); c.lineWidth = L ? 2 : 1.2; c.strokeStyle = col[r.s]; c.stroke(); }
  }
}

const F = 'Archivo, "Helvetica Neue", Arial, sans-serif', NUDGE = { CN: [13, -12], SA: [-9, 9], BH: [-7, -17], AE: [9, 0], QA: [2, -13], KW: [-4, -14], OM: [12, 12], IQ: [-6, -8] }, WIDE = { CN: 40, US: 50, RU: 90, CA: 60, BR: 35, AU: 38, IN: 24, KZ: 30, AR: 14, SA: 18, IR: 18, MX: 20, DZ: 18, ID: 30, CD: 16 };      // width in degrees of the countries with room for circles
/* the room already taken on the map, so that nothing is written over something else */
function room4() {
  const put = [], hit = (x, y, w, h, g = 0) => put.some(p => x < p[0] + p[2] + g && x + w + g > p[0] && y < p[1] + p[3] + g && y + h + g > p[1]);
  return { put, hit, free: (x, y, w, h, g = 3) => x > 5 && y > 5 && x + w < W - 5 && y + h < H - 5 && !(x + w > W - 64 && y + h > H - 220) && !(x < ctl[0] && y < ctl[1]) && !(x < foot[0] && y + h > H - foot[1]) && !hit(x, y, w, h, g) };
}
const text = (c, s, x, y, font, color, halo) => { c.font = font; if (halo) { c.lineWidth = 3.5; c.lineJoin = 'round'; c.strokeStyle = halo; c.strokeText(s, x, y); } c.fillStyle = color; c.fillText(s, x, y); };
/* names of the mines, plants and ports, each only where there is room. In the output view a deposit also shows its reserve */
function names(c, pins, Q, all) {
  const wrote = [], f = `600 12px ${F}`; c.textAlign = 'left'; c.textBaseline = 'middle';
  const own = sel?.t === 's' && pins.find(p => p.s.i === sel.id); if (own) {
    const nm = cap(tr(own.s.n)), d = own.r * 1.25 + 9; c.font = f; const w = c.measureText(nm).width + 14, at = [[own.X + d, own.Y - 12], [own.X - d - w, own.Y - 12], [own.X - w / 2, own.Y + d], [own.X - w / 2, own.Y - d - 24]], [x, y] = at.find(([x, y]) => Q.free(x, y, w, 24, 1)) || at[own.X + d + w > W - 8 ? 1 : 0];
    Q.put.push([x, y, w, 24]); wrote.push([nm, own.X, own.Y]); c.beginPath(); c.roundRect(x, y, w, 24, 4); c.fillStyle = col['map-ink']; c.fill(); c.lineWidth = 2; c.strokeStyle = col.halo; c.stroke(); c.fillStyle = col.halo; c.fillText(nm, x + 7, y + 12.5);
  }
  for (const p of pins) {
    if (p === own || !all) continue; const nm = cap(tr(p.s.n)), v = making() && resAt(p.s); if (wrote.some(o => o[0] === nm && Math.hypot(o[1] - p.X, o[2] - p.Y) < 90)) continue;
    const s = v ? `${nm}, ${v}` : nm; c.font = f; const w = c.measureText(s).width;
    for (const [x, y] of [[p.X + p.r + 4, p.Y], [p.X - p.r - 4 - w, p.Y], [p.X - w / 2, p.Y + p.r + 10], [p.X - w / 2, p.Y - p.r - 10]]) if (Q.free(x, y - 8, w, 16, 1)) { Q.put.push([x, y - 8, w, 16]); tags.push({ X: x, Y: y - 9, w, h: 18, s: p.s }); wrote.push([nm, p.X, p.Y]); text(c, s, x, y + 1, f, col['map-ink'], col.halo); break; }
  }
}
/* reserve of one place in the unit of its material, '36.5 Mt'. A resource says so, because nobody has shown yet that it pays to dig it */
const resOn = s => { if (!RS || s.k === 'port') return null; for (const m of mats(s.ch)) { const p = (m.c[s.c]?.p || []).find(p => s.k === 'deposit' ? p.j === s.j : s.j?.includes(p.j) || p.i === (s.ch ? s.i.slice(s.ch.length + 1) : s.i)); if (p) return { k: p.k === 1, t: rv(p.v) + '\u00a0' + resUnit(m, p.v).replace(/ (?:of|de|d’).*$/, '') }; } return null; };
const resAt = s => { const z = resOn(s); return z ? z.t + (z.k ? ' ' + tr(T.r_tag) : '') : ''; };
/* output by country, one circle per stage. The same area means the same amount once each stage is brought to one unit */
function makers(c, os, N) {
  const M = CH.page.make, Q = room4(), { put, free } = Q, z = Math.min(34, 13 + W / 46) * zf(), zoomed = view.k / whole().k, rings = []; tags = [];
  const pins = marks(null, os, null), over = pins.map(p => [p.X, p.Y, p.r * .4, 2 + 4 * p.s.z]).concat(N.map(g => [g.X, g.Y, g.r * .6, 7])); c.textAlign = 'center'; c.textBaseline = 'middle';
  for (const [id, d] of MADE) for (const o of os) {
    const pl = PL.c[id]; if (!pl) continue;
    const v = ST.map(s => on[s] && d[s] ? { s, r: Math.max(2.5, Math.sqrt(d[s] / M.per[s] / CH.top) * z), q: d[s] / M.w[s] } : 0).filter(Boolean); if (!v.length) continue;
    const X = sx(pl[0], o), Y = sy(my(pl[1])), w = v.reduce((a, b) => a + b.r * 2 + 2, -2), m = Math.max(...v.map(b => b.r)), [nx, ny] = NUDGE[id] || [0, 0]; if (X < -w || X > W + w) continue; let u = -w / 2; for (const b of v) { b.x = u + b.r; u += b.r * 2 + 2; }
    let bx = X + nx, by = Y + ny, best = 1e9; const near = over.filter(p => Math.abs(p[0] - X) < w / 2 + 110 && Math.abs(p[1] - Y) < m + 110), land = WIDE[id] && view.k * WIDE[id] > 90 ? world.find(f => f.id === id)?.p : null;
    search: for (let q = 0; q < 104; q += 4) for (let a = 0; a < (q ? 12 : 1); a++) {      // the circles stay home unless another circle is there. A mark drawn over a circle costs a little, over its figure a lot
      if (q >= best) break search; const x = X + nx + Math.cos(a * Math.PI / 6 - 1.57) * q, y = Y + ny + Math.sin(a * Math.PI / 6 - 1.57) * q; if (rings.some(t => x - w / 2 < t.X + t.w - 3 && x + w / 2 > t.X + 3 && y - m < t.Y + t.h - 3 && y + m > t.Y + 3)) continue;
      let cost = q + (x - w / 2 < foot[0] && y + m > H - foot[1] || x - w / 2 < ctl[0] && y - m < ctl[1] ? 45 : 0);
      for (const [px, py, g, k] of near) if (Math.abs(px - x) < w / 2 + g && Math.abs(py - y) < m + g) cost += v.some(b => b.r > 13 && Math.abs(px - x - b.x) < 28 && Math.abs(py - y) < 17) ? 30 : k;
      if (land && cost < best) { cb.setTransform(1, 0, 0, 1, 0, 0); if (!cb.isPointInPath(land, (x - W / 2) / view.k + view.x - o, (y - H / 2) / view.k - view.y)) cost += 40; } if (cost < best) { best = cost; bx = x; by = y; }
    }
    if (Math.hypot(bx - X, by - Y) > 26) { c.beginPath(); c.moveTo(X, Y); c.lineTo(bx, by); c.lineWidth = 1.2; c.strokeStyle = col['map-ink']; c.stroke(); }
    for (const b of v) { c.beginPath(); c.arc(bx + b.x, by, b.r, 0, 7); c.lineWidth = 2; c.strokeStyle = col.bg; c.stroke(); c.fillStyle = col[b.s]; c.fill(); if (b.r > 13) { c.font = `700 ${b.r > 21 ? 14.5 : 12.5}px ${F}`; const s = pct(b.q); if (c.measureText(s).width < b.r * 2 - 4) { c.fillStyle = col['on-' + b.s]; c.fillText(s, bx + b.x, by + 1); } } }
    put.push([bx - w / 2, by - m, w, m * 2]); rings.push({ X: bx - w / 2 - 5, Y: by - m - 5, w: w + 10, h: m * 2 + 10, c: id, m });
  }
  marks(c, os, null); c.textAlign = 'center'; c.textBaseline = 'middle'; for (const g of N) put.push([g.X - g.r, g.Y - g.r, g.r * 2, g.r * 2]);
  for (const p of pins) if (p.s.z > .25 || zoomed > 1.4) put.push([p.X - p.r * .7, p.Y - p.r * .7, p.r * 1.4, p.r * 1.4]);
  for (const t of rings) {
    const bx = t.X + t.w / 2, by = t.Y + t.h / 2, w = t.w - 10, m = t.m, name = country(t.c); c.font = `600 12.5px ${F}`; const l = c.measureText(name).width;
    for (const [tx, ty] of [[bx, by + m + 10], [bx, by - m - 9], [bx + w / 2 + l / 2 + 5, by], [bx - w / 2 - l / 2 - 5, by]]) if (free(tx - l / 2 - 1, ty - 8, l + 2, 16, 0)) { put.push([tx - l / 2, ty - 8, l, 16]); tags.push({ X: tx - l / 2, Y: ty - 9, w: l, h: 18, c: t.c }); text(c, name, tx, ty, c.font, col['map-ink'], col.land); break; }
  }
  if (zoomed >= 1.4 || sel?.t === 's') names(c, pins, Q, zoomed >= 1.4);
  tags.unshift(...pins.map(p => { const q = Math.max(p.r, 8) + 3; return { X: p.X - q, Y: p.Y - q, w: q * 2, h: q * 2, s: p.s }; })); tags.push(...rings);
}

/* route tags first, then straits, ports and countries, each only where there is room */
const mini = {}, PIC = { vloc: [38, 2.2], cape: [36, 2.3], ppmx: [33, 2.2], pmx: [32, 2.2], smx: [30, 1.9], hdy: [28, 1.8], cst: [22, 2], bbk: [28, 1.8], box: [38, 2], ror: [24, 1.5], lnd: [30, 1.5], vlcc: [38, 2.2], szmx: [34, 2.1], afra: [32, 2], lr1: [30, 2], mr: [27, 1.8], ctk: [22, 1.8], lng: [36, 1.9], lpg: [31, 1.9], pip: [30, 1.7] };
function glyph(c, g, x, y, color) {
  const s = SHIP[g], [w, sq] = PIC[g], k = w / s.L; if (!mini[g]) mini[g] = [new Path2D(s.hull + s.deck), new Path2D(s.house + s.gear + (s.cargo || ''))];
  c.save(); c.translate(x, y); c.scale(k, k * sq); c.fillStyle = color; c.fill(mini[g][0]); c.fill(mini[g][1]); c.restore();
}
const tagName = r => tr(T.tag[r.cls] || T.cls[r.cls]);
function labels(c, os, L, N) {
  const Q4 = room4(), { put, free } = Q4, small = W < 620, C4 = isC(); tags = [];
  const zoomed = view.k / whole().k; c.textBaseline = 'middle'; c.textAlign = 'left'; const pins = lay.size || sel?.t === 's' ? marks(c, os, L) : []; if (C4) N.push(...flags(os, pins)); for (const g of N) put.push([g.X - g.r, g.Y - g.r, g.r * 2, g.r * 2]); for (const p of pins) if (C4 || p.s.z > .25 || zoomed > 1.4) put.push([p.X - p.r * .8, p.Y - p.r * .8, p.r * 1.6, p.r * 1.6]);
  const live = ST.filter(k => on[k]).length, list = (L || R.filter(shown)).slice().sort((a, b) => heft(b) - heft(a)), max = L ? 30 : C4 ? small ? 2 : 5 : Math.round((small ? 3 : lim > 20 ? 10 : 8) * Math.pow(zoomed, 1.6)), quota = !L && zoomed < 1.5 && live > 1 ? Math.ceil(max * (live > 3 ? .3 : .4)) : 99, used = {};
  let n = 0;
  for (const r of list) {
    if (n >= max) break; if ((used[r.s] || 0) >= quota) continue;
    const Q = line(r), pw = PIC[r.g][0], a = lab(r), b = tagName(r), m = qt(r) + (aside(r) ? ', ' + aside(r) : ''); c.font = `700 12.5px ${F}`; const wa = c.measureText(a).width; c.font = `600 12.5px ${F}`; const wb = c.measureText(b).width; c.font = `400 12.5px ${F}`; const w = 9 + pw + 8 + Math.max(wa, wb + 5 + c.measureText(m).width) + 9, h = 39;
    const spots = [.5, .4, .6, .3, .7, .2, .8, .12, .88].map(u => { const p = at(Q, u), v = load[r.s].get(p.g); return [p, L || !v ? 1 : heft(r) / sum(v.r.map(heft))]; }).filter(q => q[1] >= .5);
    let ok = false;
    for (const [p] of spots) { for (const o of os) { const x0 = sx(p.x, o), X = x0 > 12 && x0 < W - 12 ? Math.max(6, Math.min(W - w - 6, x0 - w / 2)) : x0 - w / 2, Y = sy(p.y) - h / 2; if (!free(X, Y, w, h, 6)) continue;
      put.push([X, Y, w, h]); tags.push({ X, Y, w, h, r }); c.beginPath(); c.roundRect(X, Y, w, h, 4); c.fillStyle = col.bg; c.fill(); c.lineWidth = 1.5; c.strokeStyle = col[r.s]; c.stroke();
      glyph(c, r.g, X + 9, Y + h / 2 + 7, col[r.s]); const tx = X + 17 + pw; c.fillStyle = col.ink; c.font = `700 12.5px ${F}`; c.fillText(a, tx, Y + 12.5); c.font = `600 12.5px ${F}`; c.fillText(b, tx, Y + 28); c.font = `400 12.5px ${F}`; c.fillText(m, tx + wb + 5, Y + 28); ok = true; n++; used[r.s] = (used[r.s] || 0) + 1; break; } if (ok) break; }
  }
  for (const g of PL.g) for (const o of os) {
    const X = sx(g.x, o), Y = sy(my(g.y)); if (X < 0 || X > W || Y < 0 || Y > H) continue; const told = N.some(f => Math.hypot(f.X - X, f.Y - Y) < 20), s = tr(g.n); if (!(told && g.hot) && view.k < 4.2) continue;      // a strait in the news keeps its name at every zoom
    c.font = `600 12px ${F}`; const d = told ? 15 : 11, w = c.measureText(s).width, x = g.left ? X - w - d : X + d; if (!free(x, Y - 9, w, 18, 1)) continue; put.push([x, Y - 9, w, 18]); if (told) { text(c, s, x, Y + 1, `600 12px ${F}`, col['map-ink'], col.halo); continue; }
    put.push([X - 7, Y - 7, 14, 14]); tags.push({ X: X - 11, Y: Y - 11, w: 22, h: 22, g: g.k }); c.save(); c.translate(X, Y); c.rotate(Math.PI / 4); c.fillStyle = col.bg; c.strokeStyle = col['map-soft']; c.lineWidth = 1.5; c.beginPath(); c.rect(-5, -5, 10, 10); c.fill(); c.stroke(); c.restore();
    text(c, s, x, Y + 1, `600 12px ${F}`, col['map-ink'], col.halo);
  }
  for (const p of pins) { const q = Math.max(p.r, 8) + 3; tags.push({ X: p.X - q, Y: p.Y - q, w: q * 2, h: q * 2, s: p.s, at: p }); }
  if (C4 || zoomed >= 1.4 || sel?.t === 's') names(c, pins, Q4, C4 || zoomed >= 1.4);
  const said = new Set();
  if (L) for (const r of L) if (!r.pn) for (const p of [r.lp[0], r.dp[0]]) for (const o of os) {
    if (said.has(tr(p[0]) + o)) continue; const X = sx(p[1], o), Y = sy(my(p[2])); c.font = `600 12.5px ${F}`; const nm = tr(p[0]), w = c.measureText(nm).width; for (const [x, y] of [[X + 8, Y], [X - w - 8, Y], [X - w / 2, Y - 15], [X - w / 2, Y + 15]]) if (free(x, y - 9, w, 18, 1)) { said.add(nm + o); put.push([x, y - 9, w, 18]); text(c, nm, x, y + 1, `600 12.5px ${F}`, col['map-ink'], col.halo); break; }
  }
  for (const [id, d] of Object.entries(PL.c)) { if (id === CH.co || (zoomed < 1.4 || view.k < d[2]) && !(L && L.some(r => r.o === id || r.d === id))) continue; for (const o of os) { const X = sx(d[0], o), Y = sy(my(d[1])), s = country(id); c.font = `600 12.5px ${F}`; const w = c.measureText(s).width; if (!free(X - w / 2, Y - 8, w, 16, 2)) continue; put.push([X - w / 2, Y - 8, w, 16]); text(c, s, X - w / 2, Y, `600 12.5px ${F}`, col['map-soft'], col.land); } }
}

/* small ships seen from above */
const HULL = (() => { const p = d => new Path2D(d), sq = (xs, w, h) => xs.map(x => `M${x - w / 2} ${-h / 2}h${w}v${h}h${-w}z`).join('');
  return {
    bulk: [p('M-.5-.09L-.44-.135H.1C.3-.13.42-.07.5 0C.42.07.3.13.1.135H-.44L-.5.09z'), p(sq([-.38], .07, .17) + sq([-.22, -.08, .06, .2], .085, .11))],
    tank: [p('M-.5-.1L-.44-.145H.14C.33-.14.43-.075.5 0C.43.075.33.14.14.145H-.44L-.5.1z'), p(sq([-.38], .07, .18) + 'M-.28-.018H.32V.018H-.28z' + 'M-.02-.085H.03V.085H-.02z')],
    lng: [p('M-.5-.1L-.44-.145H.14C.33-.14.43-.075.5 0C.43.075.33.14.14.145H-.44L-.5.1z'), p(sq([-.39], .06, .18) + sq([-.23, -.06, .11], .13, .17))],
    box: [p('M-.5-.12L-.46-.15H.16C.34-.14.44-.08.5 0C.44.08.34.14.16.15H-.46L-.5.12z'), p(sq([-.38, -.27, -.16, -.05, .06, .17], .06, .2))],
    cst: [p('M-.5-.13L-.42-.18H.05C.3-.17.42-.09.5 0C.42.09.3.17.05.18H-.42L-.5.13z'), p(sq([-.33], .1, .2) + sq([0], .4, .13))],
    ror: [p('M-.5-.18H.2C.36-.16.45-.08.5 0C.45.08.36.16.2.18H-.5z'), p(sq([-.3, -.05, .2], .08, .12))],
    train: [p('M-.5-.1H-.2V.1H-.5zM-.15-.1H.15V.1H-.15zM.2-.1H.43L.5 0L.43.1H.2z'), p('')],
    pipe: [p('M-.3-.13L.05-.13L.3 0L.05.13L-.3.13L-.08 0z'), p('')] }; })();
const LOOK = { vloc: ['bulk', 26], cape: ['bulk', 23], ppmx: ['bulk', 19], pmx: ['bulk', 18], smx: ['bulk', 16], hdy: ['bulk', 14], cst: ['cst', 11], bbk: ['bulk', 14], box: ['box', 20], ror: ['ror', 13], lnd: ['train', 18], vlcc: ['tank', 24], szmx: ['tank', 20], afra: ['tank', 18], lr1: ['tank', 17], mr: ['tank', 14], ctk: ['cst', 11], lng: ['lng', 21], lpg: ['lng', 17], pip: ['pipe', 16] };
const NICE = [1, 2, 3, 4, 5, 8, 10, 15, 20, 30, 40, 50, 75, 100];
const perIcon = () => { const q = CH.sea / 130 / (view.k < 5 ? 1 : view.k < 9 ? 2 : view.k < 16 ? 4 : 8); return NICE.find(n => n >= q * .95) || 100; };
function drawTop() {
  const c = ct; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H); if (making()) return; const L = lit(), os = wraps(), z = zf(), N = perIcon();
  for (const r of L || R) {
    if (!L && !shown(r) || gone(r)) continue; const Q = line(r), [h, len0] = LOOK[r.g], len = len0 * (.78 + .22 * z) * (z > 1 ? Math.min(1.7, z) : 1), px = Q.len * view.k, sea = atSea(r) || (r.land ? r.kt / CH.scale * 60 : r.kt / inBox(r) * 1000 / 1500 * days(r) / 365);
    const n = Math.max(1, Math.min(Math.floor(px / (len * 1.9)) || 1, Math.round(sea / N))), dur = r.land ? 14 : Math.max(5, days(r)), off = side(r.s);
    for (let i = 0; i < n; i++) {
      const p = at(Q, (((i + r.ph) / n + day / dur) % 1 + 1) % 1), a = Math.atan2(-p.dy, p.dx), ox = -p.dy * off * p.f, oy = -p.dx * off * p.f;
      for (const o of os) { const X = sx(p.x, o) + ox, Y = sy(p.y) + oy; if (X < -20 || X > W + 20 || Y < -20 || Y > H + 20) continue;
        const q = dpr * len, co = Math.cos(a) * q, si = Math.sin(a) * q; c.setTransform(co, si, -si, co, X * dpr, Y * dpr); c.lineJoin = 'round'; c.lineWidth = 2.8 / len; c.strokeStyle = col[r.s]; c.stroke(HULL[h][0]); c.fillStyle = col.bg; c.fill(HULL[h][0]); c.fillStyle = col[r.s]; c.fill(HULL[h][1]); }
    }
  }
}
let prev = 0;
function frame(t) {
  requestAnimationFrame(frame); if (document.hidden || !CH) { prev = t; return; }
  fly?.(t); const was = dirty; if (dirty) { dirty = false; drawBase(); }
  if (playing) day += Math.min(80, t - prev) / 1000 * 1.35; prev = t; if (playing || was) drawTop();
}

/* ---------- pointer ---------- */
function pick(x, y) {
  const on4 = g => x >= g.X && x <= g.X + g.w && y >= g.Y && y <= g.Y + g.h, far4 = g => Math.hypot(g.at.X - x, g.at.Y - y);
  for (let g of tags) if (on4(g)) { if (g.at) g = tags.filter(h => h.at && on4(h)).sort((a, b) => far4(a) - far4(b))[0]; return g.ev ? { t: 'n', id: g.ev.join(' '), list: g.ev } : g.g ? { t: 'g', id: g.g } : g.s ? { t: 's', id: g.s.i } : g.c ? { t: 'c', id: g.c } : { t: 'r', id: g.r.id }; }      // among the signs that are close, the nearest
  let best = null, bd = 9;
  if (!lit() && !making()) for (const s of ST) for (const [k, v] of load[s]) { const h = chains[k], q = h.n[s], w = wide(v.q) / 2; for (const o of wraps()) { if (!inView(h, o)) continue; const off = side(s) * h.f; for (let i = 1; i < h.x.length; i++) { const d = seg(x, y, sx(h.x[i - 1], o) + q[i * 2 - 2] * off, sy(h.y[i - 1]) + q[i * 2 - 1] * off, sx(h.x[i], o) + q[i * 2] * off, sy(h.y[i]) + q[i * 2 + 1] * off) - w; if (d < bd) { bd = d; best = { t: 'l', k, s, kt: v.kt, q: v.q, r: v.r }; } } } }
  if (best) return best; const pipe = pipeAt(x, y); if (pipe) return { t: 'p', id: pipe.id };
  for (const o of wraps()) { cb.setTransform(dpr * view.k, 0, 0, dpr * view.k, dpr * sx(0, o), dpr * sy(0)); for (const f of world) if (f.id && cb.isPointInPath(f.p, x * dpr, y * dpr)) { cb.setTransform(dpr, 0, 0, dpr, 0, 0); return { t: 'c', id: f.id }; } }
  return null;
}
const seg = (px, py, ax, ay, bx, by) => { const dx = bx - ax, dy = by - ay, u = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(px - ax - u * dx, py - ay - u * dy); };
const same = (a, b) => a === b || (a && b && a.t === b.t && a.id === b.id && a.k === b.k && a.s === b.s);
const tip = $('#tip');
function showTip(h, x, y) {
  if (!h) { tip.style.display = 'none'; return; }
  const row = r => `<div style="--c:var(--${r.s})"><i></i><span>${esc(lab(r))}</span><em>${qt(r)}${aside(r) ? ', ' + aside(r) : ''}</em></div>`, one = r => `<b>${esc(title(r))}</b>${esc(prod(r))}, ${qt(r)}<br>${r.hub ? tr(T.hub_t) + '<br>' : r.w != null ? `<strong>${share(r)}</strong> ${esc(wOf(r))}<br>` : ''}${esc(tr(T.cls[r.cls]))}`;
  let s = '';
  if (h.t === 'r') s = one(byId[h.id]);
  else if (h.t === 's' && siteBy(h.id).k === 'deposit') { const z = siteBy(h.id); s = `<b>${esc(tr(z.n))}</b>${esc(country(z.c))}, ${tr(T.dep[z.t] || T.dep[0])}<br>${z.h.map(([m, p]) => `<strong>${rv(p.v)}</strong> ${esc(resUnit(m, p.v))}${p.k === 1 ? ', ' + tr(T.r_res) : ''}`).join('<br>')}`; }
  else if (h.t === 's') { const z = siteBy(h.id), o = siteRoutes(z), rr = resOn(z); s = `<b>${esc(tr(z.n))}</b>${z.k === 'port' ? tr(T.s_port) : esc(tr(SI.words[z.nm]))}, ${esc(country(landOf(z)))}<br>${z.k === 'port' ? (o.out.length ? `${tr(T.s_load)}, ${tr(T.routesN)(o.out.length)}` : '') + (o.out.length && o.in.length ? '<br>' : '') + (o.in.length ? `${tr(T.s_unload)}, ${tr(T.routesN)(o.in.length)}` : '') + (hardest(z) ? `<br><small>${esc(cap(hardest(z)))}</small>` : '') : `${z.q == null ? tr(K.noq4) : `<strong>${qty(z)}</strong> ${esc(oneOf(z.q, SI.words[z.un]))}`}${z.w >= .0005 ? `<br>${part(z.w)} ${esc(tr(SI.words[z.wn]))}` : ''}${(z.twin || []).map(y => `<br>${esc(tr(SI.words[y.nm]))}, <strong>${qty(y)}</strong> ${esc(oneOf(y.q, SI.words[y.un]))}`).join('')}${rr ? `<br>${tr(rr.k ? T.r_here2 : T.r_here)} <strong>${rr.t}</strong>` : ''}${z.is ? `<br><b>${esc(cap(stateOf(z)))}</b>` : ''}`}`; }
  else if (h.t === 'n') { const l = h.list.map(evBy).filter(Boolean); s = l.slice(0, 4).map(n => `<p><b>${esc(tr(n.t))}</b>${esc([when(n.d), atOf(n), kindOf(n)].filter(Boolean).join(', '))}</p>`).join('') + (l.length > 4 ? tr(T.more)(l.length - 4) : ''); }
  else if (h.t === 'g') s = strait(h.id);
  else if (h.t === 'p') { const p = PP.find(z => z.id === h.id); s = `<b>${esc(tr(p.n))}</b>${pipeQty(p)}<br>${tr(K.now[p.now])}`; }
  else if (h.t === 'c' && making()) s = outTip(h.id) + `<p class="res"><small>${tr(K.tip)}</small></p>`;
  else if (h.t === 'c') { const l = R.filter(r => r.o === h.id || r.d === h.id), p = CH.page.make?.p[h.id]; s = `<b>${esc(country(h.id))}</b>${p ? ST.map(k => p[k] ? `<div style="--c:var(--${k})"><i></i><span>${act(k)}</span><em>${madeOf(p[k], k)}</em></div>` : '').join('') : ''}${l.length && CH.co !== h.id ? tr(T.routesN)(l.length) + '<br>' : ''}<small>${CH.co === h.id ? tr(K.tip2)(from ? mapName(from.h) : mapName(A.fam[0].c[0])) : tr(K.tip)}</small>`; }
  else { const l = h.r.slice().sort((a, b) => b.kt - a.kt); s = l.length === 1 ? one(l[0]) : `<b>${isC() ? tr(T.routesN)(l.length) : `${sn(h.s)}, ${both(h.kt, h.s, wshare(h.r))}`}</b>${l.slice(0, 5).map(row).join('')}${l.length > 5 ? tr(T.more)(l.length - 5) + '<br>' : ''}`; }
  tip.innerHTML = s; tip.style.display = 'block'; const w = tip.offsetWidth, t = tip.offsetHeight; tip.style.left = Math.max(6, Math.min(W - w - 6, x + 16)) + 'px'; tip.style.top = (y + t + 22 > H ? Math.max(6, y - t - 14) : y + 16) + 'px';
}
/* a country in the output view, what it makes, what is left in the ground and where */
function outTip(id) {
  const p = CH.page.make?.p[id], W4 = CH.page.make?.w, q = resOf(id), row = (c, a, b, e) => `<div style="--c:var(--${c})"><i></i><span>${a}</span><em>${b}</em>${e ? `<u>${e}</u>` : ''}</div>`, most = q.length > 1 ? 4 : 7;
  return `<b>${esc(country(id))}</b>${p ? ST.map(k => p[k] ? row(k, act(k), madeOf(p[k], k), pct(p[k] / W4[k])) : '').join('') : ''}` + (RS ? q.map(r => {
    const l = r.p || [], n = l.slice(0, most); return `<p class="res"><b>${esc(tr(T.r_t)(tr(r.m.n)))}</b>${r.v == null ? tr(T.r_not)(tr(r.m.u)) : `<strong>${rv(r.v)}</strong> ${esc(oneOf(r.v, r.m.u))}<br>${[resShare(r), r.yr ? tr(T.r_yr)(r.yr) : ''].filter(Boolean).join(', ')}${r.o ? '<br>' + tr(T.r_own)(rv(r.o)) : ''}${r.s != null ? `<br><small>${tr(T.r_from)(esc(RS.src[r.s][0].split(',')[0]))}</small>` : ''}`}</p>${n.map(x => `<div><span>${esc(resName(x))}${x.k === 1 ? ` <small>${tr(T.r_res)}</small>` : ''}</span><em>${rv(x.v)}</em></div>`).join('')}${l.length > n.length ? tr(T.more)(l.length - n.length) : l.length ? '' : tr(T.r_none)}`;
  }).join('') || (mats().length ? `<p class="res">${tr(T.r_zero)}</p>` : '') : '');
}
/* ships through a strait, from the numbers of the day */
function strait(k) { const g = PL.g.find(g => g.k === k), x = TD?.straits?.find(z => z.k === k); return `<b>${esc(tr(g.n))}</b>${x ? `<strong>${num(x.now)}</strong> ${tr(T.g_day)}<br>${x.chg == null ? '' : tr(x.chg < 0 ? T.g_less : T.g_more)(num(Math.abs(x.chg)))}<br><small>IMF PortWatch, ${esc(when(x.week))}</small>` : tr(T.g_none)}`; }
const pts = new Map(); let moved = 0, pinch = 0;
base.addEventListener('pointerdown', e => { base.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.offsetX, e.offsetY]); moved = 0; pinch = 0; fly = null; if (e.pointerType !== 'mouse') tip.style.display = 'none'; });
base.addEventListener('pointermove', e => {
  if (!CH) return; const p = pts.get(e.pointerId);
  if (!p) { const h = pick(e.offsetX, e.offsetY); if (!same(h, hover)) { hover = h; dirty = true; } base.style.cursor = h ? 'pointer' : 'grab'; showTip(h, e.offsetX, e.offsetY); return; }
  const dx = e.offsetX - p[0], dy = e.offsetY - p[1]; pts.set(e.pointerId, [e.offsetX, e.offsetY]); moved += Math.abs(dx) + Math.abs(dy);
  if (pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(d / pinch, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); pinch = d; return; }
  if (moved > 4) { view.x -= dx / view.k; if (e.pointerType === 'mouse' || innerWidth > 900) view.y += dy / view.k; clampView(); dirty = true; tip.style.display = 'none'; base.style.cursor = 'grabbing'; }
});
const up = e => { if (!pts.has(e.pointerId)) return; pts.delete(e.pointerId); pinch = 0; if (moved <= 6 && e.type === 'pointerup') { const h = pick(e.offsetX, e.offsetY); hover = null; tip.style.display = 'none'; choose(h); dirty = true; if (h?.t === 's' && e.pointerType !== 'mouse') setTimeout(() => { if (sel?.t === 's' && sel.id === h.id) showTip(h, W / 2, H / 2 + 6); }, 80); } };
base.addEventListener('pointerup', up); base.addEventListener('pointercancel', up);
base.addEventListener('pointerleave', () => { if (hover) { hover = null; dirty = true; } tip.style.display = 'none'; });
function zoom(f, x = W / 2, y = H / 2) { const X = view.x + (x - W / 2) / view.k, Y = view.y - (y - H / 2) / view.k; view.k = Math.max(kMin, Math.min(kMax(), view.k * f)); view.x = X - (x - W / 2) / view.k; view.y = Y + (y - H / 2) / view.k; clampView(); dirty = true; }
base.addEventListener('wheel', e => { if (innerWidth <= 900 && !e.ctrlKey) return; e.preventDefault(); fly = null; zoom(Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) * (e.ctrlKey ? .012 : .0045)), e.offsetX, e.offsetY); }, { passive: false });
base.addEventListener('dblclick', e => zoom(1.8, e.offsetX, e.offsetY));
base.addEventListener('keydown', e => { const s = 60 / view.k, k = { ArrowLeft: [-s, 0], ArrowRight: [s, 0], ArrowUp: [0, s], ArrowDown: [0, -s] }[e.key]; if (k) { view.x += k[0]; view.y += k[1]; clampView(); dirty = true; e.preventDefault(); } if (e.key === '+' || e.key === '=') zoom(1.4); if (e.key === '-') zoom(1 / 1.4); });
function choose(h) { if (!h || h.t === 'g') { if (sel && !h) close(); return; } if (h.t === 'c') return enter(h.id); if (h.t === 'n') return open('n', h.list.length > 1 ? null : h.list[0], h.list); if (h.t === 'l') { if (h.r.length === 1) open('r', h.r[0].id); else open('l', null, h.r.slice().sort((a, b) => b.kt - a.kt).map(r => r.id), h.s); } else open(h.t, h.id); }

/* ---------- voyage cost, the model of the Commodity Arbitrage Monitor ---------- */
/* hire of the day for a route. It is what was typed in the voyage tab, or the freight future that the site read last night */
function hireOf(r) {
  if (MK.hire[r.m] != null) return { v: MK.hire[r.m] }; const x = TD?.freight?.rates?.[r.h === 'hdy' ? 'smx' : r.h]; if (!x) return null;
  const b = FR.bench[r.h]; if (!b) return { v: x.v * (r.h === 'hdy' ? FR.handy : 1), x };
  const s = FR.ship[b.m], sea = b.nm / s.kn / 12 * FR.margin, d = sea + s.port, fuel = fuelOf(b); return fuel == null ? null : { v: Math.max(0, (x.v * b.cargo * (1 - FR.fee) - sea * s.fuel * fuel - s.cost - (b.canal || 0)) / d), x, b };      // there and back
}
const fuelOf = r => TD?.freight?.fuel?.[r.f || 'sg']?.v;
const month = m => { const [y, k] = m.split('-'); return new Date(+y, +k - 1, 1).toLocaleDateString(loc(), { month: 'long' }); };
/* where the hire comes from, in one sentence */
const hireSaid = (r, h) => !h.x ? '' : h.b ? tr(FT.from_t)(tr(h.b.n), month(h.x.m), usd(h.x.v)) : r.h === 'hdy' ? tr(FT.from_h)(month(h.x.m)) : tr(FT.from_d)(esc(tr(T.cls[{ cape: 'Capesize', pmx: 'Panamax', smx: 'Supramax' }[r.h]])), month(h.x.m));
function voyage(r, o = {}) {
  const v = FR.ship[r.m], h = v && hireOf(r); if (!h || r.land || !(o.cargo || r.cargo)) return null;
  const suez = r.via2?.includes('suez') && FR.bench[r.h]?.canal, kn = o.kn || v.kn, fuel = MK.fuel ?? fuelOf(r); if (fuel == null) return null;      // by the way the rate is quoted for
  const cargo = o.cargo || r.cargo, n = v.ow ? 1 : 2, sea = (suez ? r.nm2 : r.nm) / kn / 24 * n * FR.margin, d = sea + v.port, can = suez ? suez / 2 : r.via.includes('panama') ? v.panama || 0 : 0;
  const c = { hire: h.v * d, fuel: sea * v.fuel * fuel, port: v.cost, canal: can * n }, total = sum(Object.values(c)) / (1 - FR.fee); c.port += total * FR.fee;
  return { ...c, total, perT: total / cargo, d, sea, kn, price: fuel, cargo, n, rate: h.v, from: h, v, suez };
}
const COST = [['hire', 's1', 'f_hire'], ['fuel', 's2', 'f_fuel'], ['port', 's3', 'f_port'], ['canal', 's4', 'f_canal']];
const costHTML = x => `<div class="cost">${COST.map(([k, c]) => x[k] ? `<i style="--c:var(--${c});flex:${x[k] / x.total}"></i>` : '').join('')}</div><div class="lines">${COST.map(([k, c, t]) => x[k] ? `<i style="--c:var(--${c})"></i><span>${tr(T[t])}</span><b>${big(x[k])}</b>` : '').join('')}<i></i><span>${tr(T.f_total)}</span><b>${big(x.total)}</b></div>`;
const perUnit = (r, v) => { const u = r.pu || S[r.s]?.pu; return u ? `${usd(v * u.f)} ${tr(u.n)}` : ''; };

/* ---------- panel ---------- */
const body = $('#body'), panel = $('#panel');
function open(t, id, list, s) { if (t === 'c') return enter(id); if (sel) hist.push(sel); else hist = []; sel = { t, id, list, s }; if (t === 'r') { const r = byId[id]; if (!on[r.s]) { on[r.s] = true; heads(); weigh(); } } render(true); const L = lit(); if (t === 's') { const s = siteBy(id); if (s) go({ k: Math.max(view.k, isC() ? Math.min(66, home4().k * 2.4) : whole().k * 1.9), x: s.x, y: my(s.y) }); } else if (t === 'p') { const p = PP.find(z => z.id === id); go({ k: Math.max(kMin, Math.min(30, (W - 140) / Math.max(3, Math.max(...p.xs) - Math.min(...p.xs)), (H - 160) / Math.max(3, Math.max(...p.ys) - Math.min(...p.ys)))), x: (Math.max(...p.xs) + Math.min(...p.xs)) / 2, y: (Math.max(...p.ys) + Math.min(...p.ys)) / 2 }); } else if (t !== 'l' && L?.length) fit(L); else if (t === 'n') { const e = evBy(list[0]); if (e?.p) go({ k: Math.max(view.k, whole().k * 2.2), x: e.p[0], y: my(e.p[1]) }); } address(); }
function close() { const was = sel?.t; sel = hist.pop() || null; render(true); if (!sel) { if (was !== 's' || isC()) go(start()); } else if (sel.t !== 'l' && sel.t !== 's') fit(lit() || []); address(); }
let here = null;                                       // the view this page wrote in its own address
function address() { const v = sel && sel.t === 'r' ? sel.id : sel && sel.t === 'p' ? 'p-' + sel.id : sel && sel.t === 's' ? 's-' + sel.id : sel && sel.t === 'n' && sel.id ? 'n-' + sel.id : tab === 'home' ? (make ? 'output' : '') : tab, h = CH.id + (v ? '-' + v : ''); here = h; if (location.hash.slice(1) !== h) location.replace('#' + h); }
async function fromHash() {
  let [id, ...rest] = decodeURIComponent(location.hash.slice(1)).split('-'); const land4 = id === 'co' && /^[a-z]{2}$/.test(rest[0]) && PL.c[rest[0].toUpperCase()] ? rest.shift() : '', v = rest.join('-'), ok = land4 ? 'co-' + land4 : A.n[id] ? id : A.fam[0].c[0], back = from && !land4 && location.hash.slice(1) === from.h ? from.v : null; await use(ok, true);
  sel = null; hist = []; tab = 'home'; make = false; if (!land4) from = null;
  if (/^c-[a-z]{2}$/.test(v) && !land4) { from = { h: ok, v: { ...view } }; location.hash = 'co-' + v.slice(2); return; }      // the address of a country before it had its own view
  if (byId[v]) { open('r', v); if (back) { fly = null; Object.assign(view, back); } return; } if (/^p-/.test(v)) { await places(); if (PP.some(p => p.id === v.slice(2))) { heads(); return open('p', v.slice(2)); } }
  if (/^n-/.test(v)) { await waitT; if (evBy(v.slice(2))) { heads(); return open('n', v.slice(2), [v.slice(2)]); } }
  if (/^s-dep-/.test(v)) { make = MADE.length > 0; await loadRes(); }
  if (/^s-/.test(v)) { await loadSites(); if (siteBy(v.slice(2))) { heads(); return open('s', v.slice(2)); } }
  if (v === 'output' && MADE.length) { make = true; loadRes(); } else if (tabsOf()[v]) tab = v;
  heads(); render(true); address(); if (back) { fly = null; Object.assign(view, back); dirty = true; }
}
const tabsOf = () => isC() ? K.tabs : isF() ? T.ftabs : T.tabs;
const far = r => r.land ? `${num(r.km)} km` : `${num(Math.round(r.nm / 10) * 10)} ${tr(T.nm)}`;
const rowHTML = (r, part, extra) => `<button data-r="${r.id}" style="--c:var(--${r.s})"><b>${esc(lab(r))}</b><em>${r.approx ? '≈ ' : ''}${qt(r)}${r.w == null && !cmp() ? '' : `<u>${aside(r)}</u>`}</em><small>${esc(tr(T.cls[r.cls]))}</small><small>${extra ?? ''}</small>${part >= 0 ? `<i style="width:${part * 100}%"></i>` : ''}</button>`;
const dock = (g, k, o = {}) => { const s = SHIP[g]; return `<div class="dock" style="--wl:${(s.H + 2) * k}px">${shipSVG(g, k, o)}</div>`; };
const pub = s => lang === 'fr' ? s.replace(/, from (?!the )/g, ', d’après ').replace(/, on (?=[A-Z\d]|gCap|bdnews|allAfrica|umwelt|finanzen|t-online)/g, ', sur ') : s;      // Reuters, on Kayhan Life
const srcList = a => `<ul class="src">${a.map(s => `<li><a href="${esc(s[2])}" target="_blank" rel="noopener">${esc(pub(s[0]))}</a><small>${esc(when(s[1]))}</small></li>`).join('')}</ul>`;
const srcLine = a => a.map(s => `<a href="${esc(s[2])}" target="_blank" rel="noopener">${esc(pub(s[0]))}</a>`).join(', ');
function when(d) { if (!d) return ''; const m = String(d).match(/^(\d{4})(?:-(\d\d))?(?:-(\d\d))?/); if (!m) return d; if (!m[2]) return m[1]; const x = new Date(+m[1], +m[2] - 1, +(m[3] || 1)); return x.toLocaleDateString(loc(), m[3] ? { day: 'numeric', month: 'long', year: 'numeric' } : { month: 'long', year: 'numeric' }).replace(/^1 /, lang === 'fr' ? '1er ' : '1 '); }
const avg = s => { const l = R.filter(r => r.s === s && r.usd); return l.length ? sum(l.map(r => r.usd)) / sum(l.map(r => r.kt)) * 1000 : 0; };
const round = v => v >= 1000 ? Math.round(v / 50) * 50 : v >= 200 ? Math.round(v / 10) * 10 : Math.round(v);
const groups = () => FL.filter(f => R.some(r => r.g === f.id));
const PANELS = {
  home() {
    const P = CH.page, H = P.home;
    if (cmp()) return `<h2>${tr(H.h)}</h2><p class="lead">${tr(H.p)}</p>${H.rows.map(g => { const m = Math.max(...g.l.map(x => x.b)); return `<h3>${tr(g.h)}</h3>${g.p ? `<p class="lead" style="margin-bottom:10px">${tr(g.p)}</p>` : ''}<div class="rows">${g.l.map(x => `<button data-c="${x.c || 'US'}" style="--c:var(--${x.s})"><b>${esc(x.c ? country(x.c) : tr(x.n))}</b><em>${mass(x.b)}<u>${change(x.a, x.b)}</u></em><small>${tr(T.c_was)(mass(x.a))}</small><small></small><i style="width:${x.b / m * 100}%"></i></button>`).join('')}</div>`; }).join('')}<p class="proof" style="margin-top:16px">${tr(H.x)}</p>`;
    if (make) return `<h2>${tr(P.make.h)}</h2><p class="lead">${tr(P.make.t)}</p>${ST.filter(s => P.make.w[s]).map(s => `<h3>${act(s)}, ${madeOf(P.make.w[s], s)}</h3><div class="rows">${MADE.filter(e => e[1][s]).sort((a, b) => b[1][s] - a[1][s]).slice(0, 7).map(([id, d]) => `<button data-c="${id}" style="--c:var(--${s})"><b>${esc(country(id))}</b><em>${pct(d[s] / P.make.w[s])}</em><small>${madeOf(d[s], s)}</small><small></small><i style="width:${d[s] / P.make.w[s] * 100}%"></i></button>`).join('')}</div>`).join('')}${mats().map(m => `<h3>${esc(tr(T.r_t)(tr(m.n)))}, ${m.more ? tr(T.r_more)(rv(m.w)) : rv(m.w)} ${esc(tr(m.u))}</h3><div class="rows">${Object.entries(m.c).filter(e => e[1].v).sort((a, b) => b[1].v - a[1].v).slice(0, 7).map(([id, r]) => `<button data-c="${id}" style="--c:var(--${m.s})"><b>${esc(country(id))}</b><em>${part(r.v / m.w)}</em><small>${rv(r.v)}</small><small>${r.yr ? tr(T.r_yr)(r.yr) : ''}</small><i style="width:${r.v / m.w * 100}%"></i></button>`).join('')}</div>${m.nt ? `<p class="proof">${tr(m.nt)}</p>` : ''}`).join('')}<p class="proof">${tr(P.make.note)} ${srcLine(P.make.src)}</p>`;
    const k = Math.min(1.1, (body.clientWidth - 40) / 374), n0 = CH.sea, n = n0 > 200 ? Math.round(n0 / 10) * 10 : Math.round(n0);
    const st = x => { const v = avg(x.s), u = S[x.s].pu; return `<li style="--c:var(--${x.s})">${dock(x.g, x.g === 'pip' || x.g === 'lnd' ? k * 3.2 : k, x.g === 'pip' || x.g === 'lnd' ? { low: 1 } : { low: Math.max(14, SHIP[x.g].T + 3) })}<b>${sn(x.s)}</b>${v ? `<strong>${u ? usd(v * u.f) : '$' + num(round(v))}</strong>` : '<strong></strong>'}<span>${tr(x.t)}</span><em>${v ? (u ? `${tr(u.n)}, 2025` : tr(T.perT)) : ''}</em></li>`; };
    return `${folds()}<h2>${tr(H.h)}</h2><p class="lead">${tr(H.p)}</p><ul class="steps">${H.steps.map(st).join('')}</ul>
${H.ratio ? `<h3>${tr(H.ratio.h)}</h3><div class="ratio">${H.ratio.v.map(([s, v, w, n, u]) => `<div style="flex:${w || v};--c:var(--${s});--o:var(--on-${s})">${n ? tr(n) : sn(s)}<b>${num(v, v % 1 ? (v < 1 || Math.round(v * 10) / 10 !== v ? 2 : 1) : 0)} ${tr(u || H.ratio.u || 't')}</b></div>`).join('')}</div><p class="lead">${tr(H.ratio.p)}</p>` : ''}
${n > 2 ? `<h3>${tr(T.h_day)(num(n))}</h3><p class="lead">${tr(T.p_day)}</p>${afloat()}` : ''}
<h3>${tr(T.h_top)}</h3><div class="rows">${ST.map(s => R.filter(r => r.s === s).slice(0, ST.length > 3 ? 2 : 3).map(r => rowHTML(r)).join('')).join('')}</div>`;
  },
  routes() {
    const v = { kt: r => r.kt, w: r => cmp() ? Math.abs(r.now - r.was) : r.w || 0, nm: r => r.land ? r.km / 1.852 : r.nm, cargo: r => r.cargo || (r.g === 'box' ? 25 : 0) }[sortBy], l = R.filter(shown).sort((a, b) => v(b) - v(a)), m = (l[0] && v(l[0])) || 1; if (!R.length) return `<h2>${tr(T.tabs.routes)}</h2><p class="lead">${tr(K.noroute)}</p>`;
    const n = l.filter(r => !leg(r)).length, hid = R.filter(r => kept(r) && !leg(r)).length - n;
    return `<h2>${tr(T.routesN)(n)}</h2><p class="lead">${hid ? tr(isC() ? K.hid : T.lim.hid)(lim, hid) : tr(CH.page.limit)}</p>${hid ? `<p style="margin-top:10px"><button class="btn" data-top="all">${tr(T.lim.all)}</button></p>` : ''}<div class="sort"><label for="by" class="lead" style="margin:auto 0">${tr(T.sortL)}</label><select id="by">${Object.keys(T.sorts).map(k => `<option value="${k}"${k === sortBy ? ' selected' : ''}>${tr(cmp() && k === 'w' ? T.c_sort : T.sorts[k])}</option>`).join('')}</select><button class="btn" id="csv">${tr(T.copy)}</button></div>
<div class="rows">${l.map(r => rowHTML(r, v(r) / m, sortBy === 'cargo' ? (r.cargo ? num(r.cargo) + ' t' : r.g === 'box' ? '25 t' : '') : far(r))).join('')}</div>`;
  },
  ships() {
    return `<h2>${tr(T.h_ships)}</h2><p class="lead">${tr(T.p_ships)}</p><div style="margin-top:18px">${groups().map(f => `<section class="kind">${shipCard(f)}<button class="btn" data-ship="${f.id}">${tr(T.see)}, ${tr(T.routesN)(R.filter(r => r.g === f.id && !leg(r)).length)}</button></section>`).join('')}</div>`;
  },
  news() {
    return `<h2>${tr(T.h_news)}</h2><p class="lead">${tr(isF() ? T.p_newsf : T.p_news)}</p><ul class="news" style="margin-top:16px">${evs().map(n => evHTML(n, true)).join('')}</ul>`;
  },
  src() { const P = CH.page, W = P.st.filter(s => s.w); return `<div class="txt-block">${W.length ? `<h3 style="margin-top:0">${tr(T.w_h)}</h3><p>${tr(T.w_p)}${P.worldnote ? ' ' + tr(P.worldnote) : ''}</p><div class="lines" style="margin:12px 0 30px">${W.map(s => `<i style="--c:var(--${s.k})"></i><span>${esc(tr(s.n))}, ${srcLine(s.w.src)}</span><b>${amt(s.w.v, s.k)}${s.w.el ? ' ' + esc(tr(s.w.el)) : ''}</b>`).join('')}</div>` : ''}${W.some(s => s.x) ? `<h3>${tr(T.x_h)}</h3><p>${tr(T.x_p)}</p><div class="lines" style="margin:12px 0 30px">${W.filter(s => s.x).map(s => `<i style="--c:var(--${s.k})"></i><span>${esc(tr(s.n))}, ${srcLine(s.x.src)}</span><b>${s.x.e ? '≈\u00a0' : ''}${pct(s.x.p)}</b>`).join('')}</div>` : ''}${tr(P.method)}${tr(window.METHOD)}</div>`; }
};
const evHTML = (n, btn) => `<li><time>${esc([when(n.d), atOf(n), n.p ? kindOf(n) : ''].filter(Boolean).join(', '))}</time><h3>${esc(tr(n.t))}</h3>${n.x ? `<p>${esc(tr(n.x))}</p>` : ''}${pushHTML(n.push)}<p class="proof">${srcLine(n.src)}</p>${btn && (n.p || n.r?.length) ? `<button class="btn" data-n="${n.id}">${tr(T.see)}${n.r?.length ? ', ' + tr(T.routesN)(n.r.length) : ''}</button>` : ''}${btn && n.co ? ` <button class="btn" data-c="${n.co}">${esc(country(n.co))}</button>` : ''}</li>`;
/* freight part */
const FT = T.fr;
const FPAN = {
  home() {
    const seg = ST.map(s => { const l = R.filter(r => r.s === s); return [s, CH.page.tm[s], CH.page.busy[s], l.length]; }), m = Math.max(...seg.map(x => x[1]));
    const tops = R.filter(r => r.top).map(r => [r, voyage(r)]).filter(x => x[1] && x[0].usd).map(([r, v]) => [r, v.perT / (r.usd / r.kt * 1000), v]).sort((a, b) => b[1] - a[1]);
    return `<h2>${tr(FT.h1)}</h2><p class="lead">${tr(FT.p1)}</p><div class="rows" style="margin-top:14px">${seg.map(([s, t, n]) => `<button data-seg="${s}" style="--c:var(--${s})"><b>${sn(s)}</b><em>${num(t)}</em><small>${tr(FT.busy)(num(Math.round(n / 10) * 10))}</small><small>${tr(FT.tm)}</small><i style="width:${t / m * 100}%"></i></button>`).join('')}</div>
${tops.length ? `<h3>${tr(FT.h2)}</h3><p class="lead">${tr(FT.p2)}</p><div class="rows" style="margin-top:12px">${tops.map(([r, p, v]) => `<button data-r="${r.id}" style="--c:var(--${r.s})"><b>${esc(tr(r.what))}</b><em>${pct(p)}</em><small>${esc(title(r))}, ${esc(tr(T.cls[r.cls]))}</small><small>${usd(v.perT)} ${tr(FT.perT)}</small><i style="width:${Math.min(100, p * 100)}%"></i></button>`).join('')}</div>` : ''}
<h3>${tr(FT.h3)}</h3><div class="rows">${R.slice().sort((a, b) => b.kt * b.nm - a.kt * a.nm).slice(0, 12).map(r => rowHTML(r, undefined, esc(tr(r.what)))).join('')}</div>`;
  },
  rates() {
    const F4 = TD?.freight, K = [['cape', 'Capesize'], ['pmx', 'Panamax'], ['smx', 'Supramax'], ['td3c'], ['td20'], ['tc20'], ['fbx']];
    return `<h2>${tr(FT.rh)}</h2><p class="lead">${tr(FT.rp)}</p>${F4 ? `<div class="rows" style="margin-top:14px">${K.filter(([k]) => F4.rates[k]).map(([k, c]) => { const x = F4.rates[k], u = x.u === '$/day' ? tr(FT.day) : x.u === '$/t' ? tr(FT.perT) : tr(FT.box); return `<div class="row"><b>${esc(tr(c ? T.cls[c] : k === 'fbx' ? FT.fbx : FR.bench[k].n))}</b><em>${usd(x.v)}</em><small>${(x.next || []).slice(0, 3).map(([m, v]) => `${month(m)} ${usd(v)}`).join(', ')}</small><small>${u}</small></div>`; }).join('')}</div><p class="proof">${srcLine([...new Map(Object.values(F4.rates).map(x => [x.src[2], x.src])).values()])}, ${esc(when(F4.d))}.</p>` : `<p class="lead" style="margin-top:14px">${tr(FT.off)}</p>`}`;
  },
  calc() {
    const l = R.filter(r => r.m && r.cargo), r = l.find(z => z.id === MK.route) || l.find(z => voyage(z)) || l[0]; MK.route = r.id; const x = voyage(r, { kn: MK.kn, cargo: MK.cargo }), v = FR.ship[r.m], by = {}, k = Math.min(1.05, (body.clientWidth - 40) / (SHIP[r.g].L + 8)); l.forEach(z => (by[z.ch] ||= []).push(z));
    const val = n => n == null ? '' : Math.round(n);
    return `<h2>${tr(FT.ch)}</h2><p class="lead">${tr(FT.cp)}</p><form class="form" id="form"><label class="w">${tr(FT.route)}<select id="f-route">${Object.entries(by).map(([c, a]) => `<optgroup label="${esc(tr(A.n[c]))}">${a.sort((p, q) => q.kt - p.kt).map(z => `<option value="${z.id}"${z === r ? ' selected' : ''}>${esc(tr(z.what))}, ${esc(title(z))}</option>`).join('')}</optgroup>`).join('')}</select></label>
<label>${tr(FT.hire)}<input id="f-hire" type="number" inputmode="numeric" step="500" min="0" value="${val(x?.rate)}"></label><label>${tr(FT.fuel)}<input id="f-fuel" type="number" inputmode="numeric" step="10" min="0" value="${val(MK.fuel ?? fuelOf(r))}"></label>
<label>${tr(FT.speed)}<input id="f-kn" type="number" inputmode="decimal" step="0.5" min="6" max="22" value="${MK.kn || v.kn}"></label><label>${tr(FT.cargo)}<input id="f-cargo" type="number" inputmode="numeric" step="1000" min="1000" value="${val(MK.cargo || r.cargo)}"></label></form>
${x ? `<div class="big"><strong>${usd(x.perT)}</strong><span>${tr(FT.perT)}</span></div><p class="unit">${[perUnit(r, x.perT), r.usd ? tr(T.f_share)(pct(x.perT / (r.usd / r.kt * 1000))) : ''].filter(Boolean).join(', ')}</p>` : `<p class="alert">${tr(FT.nohire)}</p>`}
<div class="berth" style="--wl:${(SHIP[r.g].H + 2) * k}px;--cargo:var(--${r.s})">${shipSVG(r.g, k, { low: SHIP[r.g].T + 5 })}</div>
${x ? `${costHTML(x)}<p class="lead">${tr(FT.even)(usd(1e4 * x.d / x.cargo / (1 - FR.fee)), num(voyage(r, { kn: x.kn - 1, cargo: MK.cargo }).d - x.d, 1))}</p>` : ''}
<dl class="facts"><div><dt>${tr(FT.ship)}</dt><dd>${esc(tr(T.cls[r.cls]))}</dd></div>${x ? `<div><dt>${tr(FT.legs)}</dt><dd>${num(x.d, 0)}<small>${x.n === 2 ? tr(T.f_rv) : tr(T.f_ow)}</small></dd></div>` : ''}<div><dt>${tr(T.dist)}</dt><dd>${num(Math.round(r.nm / 10) * 10)}<small>${tr(T.nmi)}</small></dd></div><div><dt>${tr(FT.way)}</dt><dd>${r.via.map(z => esc(tr(T.via[z] || [z, z]))).join(', ') || '–'}</dd></div></dl>
<p class="proof">${x ? hireSaid(r, x.from) + ' ' : ''}${esc(tr(v.note))}</p><button class="btn" id="f-reset">${tr(FT.reset)}</button> <button class="btn" data-r="${r.id}">${tr(T.see)}</button>`;
  },
  ships() {
    return `<h2>${tr(T.h_ships)}</h2><p class="lead">${tr(T.p_ships)}</p><div style="margin-top:18px">${groups().map(f => `<section class="kind">${shipCard(f)}<button class="btn" data-ship="${f.id}">${tr(T.see)}, ${tr(T.routesN)(R.filter(r => r.g === f.id && !leg(r)).length)}</button></section>`).join('')}</div>`;
  },
  news: PANELS.news, src: PANELS.src
};
/* ---------- one country, every commodity ---------- */
const WORTH = { oil: [47, 0, 49], gas: [16, 42], coal: [26], uranium: [3, 4, 5], steel: [16, 0, 37], alloys: [3, 4], aluminium: [6, 8, 14], copper: [15, 0, 17], zinc: [6, 3], nickel: [8], tin: [3], cobalt: [3, 3], lithium: [4], rare: [3, 0, 4] };      // the square root of each world market in billions of dollars, so that the coloured tile of a country names its largest business
const FAM4 = { oil: 's1', gas: 's1', coal: 's1', uranium: 's1', steel: 's2', alloys: 's2', aluminium: 's3', copper: 's3', zinc: 's3', nickel: 's3', tin: 's3', cobalt: 's4', lithium: 's4', rare: 's4' };
const OFTOK = { oil: 'oil', fuels: 'oil', gas: 'gas', lng: 'gas', lpg: 'gas', coal: 'coal', coking: 'coal', uranium: 'uranium', iron: 'steel', steel: 'steel', scrap: 'steel', manganese: 'alloys', chrome: 'alloys', ferroalloys: 'alloys', bauxite: 'aluminium', alumina: 'aluminium', aluminium: 'aluminium', copper: 'copper', zinc: 'zinc', lead: 'zinc', nickel: 'nickel', cobalt: 'cobalt', tin: 'tin', lithium: 'lithium', rare: 'rare', freight: 'freight' };
const K = T.co, files = {}, file = f => files[f] ||= get(f + '.json').catch(e => { delete files[f]; throw e; });
const isC = () => !!CH?.co, way = new Set(['out', 'in', 'via']);              // in the view of a country, what it sells, what it buys and what only goes through its ports
let CO = null, HB = {}, PP = [], ALL = null, from = null;                      // facts on every country, ports, pipelines, all the routes, and the map that the country was opened from
const facts = () => file('countries').then(d => { if (!CO) { CO = d; for (const c of Object.values(got)) c.E = null; dirty = true; } return d; });
const places = () => Promise.all([file('harbours'), file('pipes')]).then(([h, p]) => { HB = h; PP = p.map(z => ({ ...z, xs: z.l.map(a => a[0]), ys: z.l.map(a => my(a[1])) })); dirty = true; });
const named = c => tr(A.n[c]), mapName = h => tr(K.map)(named(h.split('-')[0]) || ''), prod = r => isC() ? tr(ALL.st[r.ch][r.st].n) : r.what ? tr(r.what) : sn(r.s);
const unitOf = r => isC() ? ALL.st[r.ch][r.st].u : S[r.s]?.u, qt = r => { const u = unitOf(r); return u ? num(r.kt / u.f, r.kt / u.f < 10 ? 1 : 0) + '\u00a0' + tr(u.n) : mass(r.kt); };
/* the name of a route in a list. In a country only the other end matters */
const lab = r => !isC() || r.dom ? title(r) : passes(r) ? `${prod(r)}, ${country(r.o)} → ${country(r.d)}` : r.o === CH.co ? `${prod(r)} → ${country(r.d)}` : `${prod(r)} ← ${country(r.o)}`;
/* the country under a point of the map, or the nearest one when the point is just off a coast */
const whereIs = p => { if (!p) return null; cb.setTransform(1, 0, 0, 1, 0, 0); for (const [x, y] of [[0, 0], [0, .2], [0, -.2], [.2, 0], [-.2, 0], [.4, 0], [-.4, 0], [0, .4], [0, -.4], [.8, 0], [-.8, 0], [0, .8], [0, -.8]]) for (const f of world) if (f.id && cb.isPointInPath(f.p, p[0] + x, -my(p[1] + y))) return f.id; return null; };
/* a light reading, what an event does to each raw material */
const SIGN = { 's-': 'bad', 'd-': 'bad', 's+': 'good', 'd+': 'good', 0: 'flat', up: 'flat', dn: 'flat' };
const pushHTML = l => l?.length ? `<ul class="push">${l.map(p => Array.isArray(p) ? [tr(T.tok[p[0]]), p[1], tr(p[2])] : [tr(T.mk[p.m] || [p.m, p.m]), p.up ? 'up' : 'dn', p.w ? tr(p.w) : '']).map(([n, e, w]) => `<li class="${SIGN[e]}"><span><b>${esc(n)}</b> ${tr(T.pu[e])}${w ? `<small>${esc(cap(w))}</small>` : ''}</span></li>`).join('')}</ul>` : '';
const on4 = d => (String(d).length > 7 ? ['on ', 'le '] : ['in ', 'en '])[lang === 'fr' ? 1 : 0] + when(d), from4 = d => (lang === 'fr' && String(d).length > 7 ? 'le ' : '') + when(d);
const KG = { power: 'd', law: 'd', geo: 'p', over: 'p', site: 'p', trade: 'l' }, asEvent = (i, c) => ({ ...i, id: 'it-' + c.toLowerCase() + '-' + i.id, g: KG[i.k], co: c, here: 1, r: [] });
/* what happened in a country, and what happened elsewhere and touches its trade, the latest first */
function happened(id) {
  const own = (CO.c[id]?.it || []).map(i => asEvent(i, id)), map = CO.ev.filter(e => e.c.includes(id)).map(e => ({ ...e, id: e.ch + '.' + e.id, here: e.in === id, r: [] }));
  const day = (TD?.news?.map || []).filter(e => e.p && whereIs(e.p) === id && !(e.same || []).some(k => map.some(m => m.k === k))).map(e => ({ ...e, here: 1, r: [] })), quake = (TD?.hazards || []).filter(h => h.c === id).map(asHazard);
  return own.concat(map, day, quake, crowned(id)).sort((a, b) => a.d < b.d ? 1 : a.d > b.d ? -1 : 0);
}
/* the facts on countries that belong on the map of one commodity */
const abroad = c => CO ? Object.entries(CO.c).flatMap(([id, f]) => (f.it || []).filter(i => i.now && i.p && i.d >= '2026-06' && i.push.some(p => OFTOK[p[0]] === c && p[1] !== '0')).map(i => asEvent(i, id))) : [];
/* somebody new in power since the page was written. It is told at the middle of the country, on its page and on the maps of what it digs or pumps */
const crowned = (c, all) => (TD?.power || []).filter(p => all ? (CO?.c[p.c]?.mk || []).some(m => m[0] === c && m[4] >= .01) : p.c === c).map(p => ({ id: 'new-' + p.c.toLowerCase() + p.role, d: p.d, t: K.newT.map(f => f(...p.n)), x: [0, 1].map(i => K.newX[i](p.n[i], tr4(K.role[p.role], i), p.was[i])), p: PL.c[p.c]?.slice(0, 2), at: [0, 1].map(i => LONG[p.c]?.[i] || new Intl.DisplayNames([['en', 'fr'][i]], { type: 'region' }).of(p.c)), g: 'd', k: 'power', co: p.c, here: 1, now: 1, r: [], src: [['Wikidata', p.d, 'https://www.wikidata.org/wiki/Wikidata:Main_Page']] }));
const tr4 = (t, i) => t[i], asHazard = h => ({ ...h, id: 'hz-' + h.id, g: 'p', k: 'geo', here: 1, r: [], now: 1 });
/* the smaller places of a country, in the form of the large ones */
const smaller = id => (LC?.c[id] || []).map(p => { const [ch, k, nm, un, wn] = LC.k[p.k], o = LC.o; return { ...p, loc: 1, c: id, ch, k, nm: nm + o, un: un + o, wn: wn + o, st: [], s: [FAM4[ch]], twin: [], src: p.s.map(i => LC.s[i]) }; });
/* the deposits of a country that have a reserve figure and are none of its places */
function others(id) {
  const a = []; if (RS) for (const j of LC?.d?.[id] || []) { const d = RS.places[j], n = JSON.stringify(d.n); let v = a.find(z => z.x === d.x && z.y === d.y && JSON.stringify(z.n) === n); if (!v) a.push(v = { j, i: 'dep-' + j, k: 'deposit', n: d.n, c: id, x: d.x, y: d.y, t: d.t, s: [], h: [], g: 0 }); for (const m of Object.values(RS.m)) for (const p of m.c[id]?.p || []) if (p.j === j) { v.h.push([m, p]); v.g = Math.max(v.g, p.v / m.w * (p.k === 1 ? .3 : .6)); if (!v.s.includes(FAM4[m.ch])) v.s.push(FAM4[m.ch]); } }
  return a.filter(v => v.h.length);
}
async function countryChain(id) {
  const key = 'co-' + id.toLowerCase(); if (got[key]) return got[key];
  const [all] = await Promise.all([file('all'), facts(), loadLocal(), loadRes(), places()]); ALL ||= { st: all.st, R: all.routes, sea: readSea(all.sea) };
  const F = CO.c[id] || {}, R = ALL.R.filter(r => r.o === id || r.d === id || r.tc?.includes(id)).map(r => ({ ...r })), Z = [];
  for (const c in FAM4) for (const s of SI?.sites[c] || []) if (s.c === id) { const z = { ...s, i: c + '.' + s.i, ch: c, st: s.s, s: [FAM4[c]], twin: [] }, y = Z.find(q => !q.dup && LAY[q.k] === LAY[s.k] && Math.abs(q.x - s.x) < .07 && Math.abs(q.y - s.y) < .07); if (y) { z.dup = y.i; y.twin.push(z); if (!y.s.includes(z.s[0])) y.s.push(z.s[0]); y.g = Math.max(heavy(y), heavy(z)); } if (LC?.at?.[z.i]) z.j = LC.at[z.i]; Z.push(z); }
  Z.push(...smaller(id)); const X = others(id), top = Math.max(.025, ...Z.map(heavy)), B = F.b?.slice(); for (const z of Z.concat(X)) { z.z = Math.min(1, Math.max(.12, Math.sqrt(heavy(z) / top))); if (B && z.x > B[0] - 5 && z.x < B[2] + 5 && z.y > B[1] - 5 && z.y < B[3] + 5) { B[0] = Math.min(B[0], z.x); B[1] = Math.min(B[1], z.y); B[2] = Math.max(B[2], z.x); B[3] = Math.max(B[3], z.y); } } Z.sort((a, b) => heavy(b) - heavy(a));      // in a country the largest sign is its largest place, and the view goes as far as its fields at sea
  const res = Object.values(RS?.m || {}).filter(m => m.c[id]), st = ['s1', 's2', 's3', 's4'].filter(s => R.some(r => r.s === s) || Z.some(z => FAM4[z.ch] === s) || (F.mk || []).some(m => FAM4[m[0]] === s) || res.some(m => FAM4[m.ch] === s));
  const nm = ['en', 'fr'].map((l, i) => LONG[id]?.[i] || new Intl.DisplayNames([l], { type: 'region' }).of(id));
  const page = { type: 'country', n: nm, title: nm, sub: K.sub, limit: K.limit, method: ['', ''], st: (st.length ? st : ['s1']).map(s => ({ k: s, n: K.fam[s], act: K.fam[s] })) };
  return build(key, page, R, [], ALL.sea.map(h => ({ ...h, n: { ...h.n } })), { co: id, F: B ? { ...F, b: B } : F, Z, X });
}
function enter(id) { if (CH.co === id) return leave(); if (!isC()) from = { h: location.hash.slice(1) || CH.id, v: { ...view } }; location.hash = 'co-' + id.toLowerCase(); }
function leave() { const f = from; location.hash = f ? f.h : A.fam[0].c[0]; }
/* the view that shows a country, its shape a little smaller than the map */
function home4() { const b = CH.F.b || [-20, -20, 20, 20], y0 = my(b[1]), y1 = my(b[3]), top = Math.min(ctl[1], H * .42), k = Math.max(whole().k * 1.1, Math.min(whole().k * 20, 66, (W - (W < 620 ? 96 : 240)) / Math.max(3.5, b[2] - b[0]), (H - top - 84) / Math.max(3.5, y1 - y0))); return { k, x: (b[0] + b[2]) / 2 + (W < 620 ? 26 / k : 0), y: (y0 + y1) / 2 + (top - 40) / 2 / k }; }      // on a phone the buttons of the zoom take the right side
const start = () => isC() ? home4() : whole();
/* tonnes sold or bought, product by product */
function trades(l) { const m = new Map(); for (const r of l) if (adds(r)) { const k = r.ch + r.st; let v = m.get(k); if (!v) m.set(k, v = { r, kt: 0, w: 0, l: [] }); v.kt += r.kt; v.w += r.w || 0; v.l.push(r); } return [...m.values()].map(v => ({ ...v, q: qt({ ...v.r, kt: v.kt }), l: v.l.sort((a, b) => b.kt - a.kt) })).sort((a, b) => b.w - a.w); }
const tradeRows = (l, out) => { const m = Math.max(...l.map(t => t.w), 1e-9); return `<div class="rows">${l.map(t => `<button data-r="${t.l[0].id}" style="--c:var(--${t.r.s})"><b>${esc(prod(t.r))}</b><em>${t.q}${t.w ? `<u>${t.r.wa ? '≈\u00a0' : ''}${part(t.w)}</u>` : ''}</em><small>${esc(tr(out ? K.to : K.by)(t.l.slice(0, 3).map(r => country(out ? r.d : r.o)).join(', '), t.l.length - 3))}</small><small></small><i style="width:${t.w / m * 100}%"></i></button>`).join('')}</div>`; };
const low = s => /^.[A-Z0-9]/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1), mk2 = l => { const [a, b] = l.map(mkName), s = b && (b.split(' ')[0] === a.split(' ')[0] ? b.split(' ').slice(1).join(' ') : low(b)), one = `${a} ${part(l[0][4])}`; return s && a.length + s.length < 32 ? `${one}, ${s} ${part(l[1][4])}` : one; }, mkName = m => tr(m[2]), mkQty = m => m[6] ? num(m[3], m[3] < 10 ? 1 : 0) + '\u00a0' + tr(m[6]) : mass(m[3]), mkRow = (m, big) => `<button data-tab="ground" style="--c:var(--${FAM4[m[0]]})"><b>${esc(mkName(m))}</b><em>${part(m[4])}</em><small>${mkQty(m)}</small><small>${tr(K.rank)(m[5])}</small>${big ? `<i style="width:${m[4] / big * 100}%"></i>` : ''}</button>`;
/* a family of materials without an output figure. Its reserves, else a mine or a plant that nobody counts, else nothing in the atlas */
const nomk = f => { if ((CH.F.mk || []).some(m => FAM4[m[0]] === f)) return tr(K.little); const r = allRes(CH.co).filter(z => FAM4[z.m.ch] === f && z.v && z.v / z.m.w >= .0005).sort((a, b) => b.v / b.m.w - a.v / a.m.w)[0]; return r ? `${tr(T.r_t)(tr(r.m.n))} ${part(r.v / r.m.w)}` : tr(CH.Z.some(z => FAM4[z.ch] === f) ? K.noout : K.none); };
/* the places that the map shows for a country. Two plants on one spot share a sign */
const spotsOf = () => CH.Z.filter(z => !z.dup).concat(extra()).sort((a, b) => heavy(b) - heavy(a)), howMany = l => { const n = k => l.filter(z => k.includes(z.k)).length, a = [['mine'], ['field'], ['plant'], ['lng_in', 'lng_out'], ['store'], ['hub'], ['deposit']].map((k, i) => n(k) && tr(K.nOf[i])(n(k))).filter(Boolean); return a.length > 1 ? a.slice(0, -1).join(', ') + tr(K.and) + a.at(-1) : a[0] || ''; };
const factSrc = l => `<p class="proof">${srcLine(l || [])}</p>`, allRes = id => Object.values(RS?.m || {}).filter(m => m.c[id]).map(m => ({ m, ...m.c[id] }));
const factHTML = e => `<li><time>${esc([when(e.d), atOf(e), kindOf(e)].filter(Boolean).join(', '))}</time><h3>${esc(tr(e.t))}</h3>${e.x ? `<p>${esc(tr(e.x))}</p>` : ''}${pushHTML(e.push)}<p class="proof">${srcLine(e.src)}</p>${e.p ? `<button class="btn tiny" data-n="${esc(e.id)}">${tr(T.see)}</button>` : ''}</li>`;
const landOf = z => z.k === 'port' && HB.lent?.[z.x + ',' + z.y] || z.c;                                      // a port can serve the country next door
const portNote = p => { const h = (p.at || [[p.x, p.y]]).flatMap(([x, y]) => HB[y + ',' + x] || []).filter(z => p.g4 ? p.g4.includes(z.g) : true); return h.length ? h : null; };
const TANKS = new Set(['vlcc', 'szmx', 'afra', 'lr1']);
const deck = r => TANKS.has(r.g) ? 'tank' : ['vloc', 'cape', 'ppmx', 'pmx', 'smx'].includes(r.g) ? 'bulk' : '';      // only these two kinds of ships were studied
const moored = (r, p, load) => { const g = deck(r), h = g && (HB[p[2] + ',' + p[1]] || []).find(z => z.g === g); if (!h) return ''; const b = h.by?.find(q => q[0] === (load ? 'load' : 'unload') && q[1] === r.cls); return b ? b[2] : h.by ? '' : h.s; };
/* the hardest case among the ships that really call there in this view */
const hardest = p => { const at = p.at || [[p.x, p.y]], l = []; for (const [ids, side] of [[p.out, 'lp'], [p.in, 'dp']]) for (const i of ids) for (const q of byId[i]?.[side] || []) if (at.some(a => a[0] === q[1] && a[1] === q[2])) { const s = moored(byId[i], q, side === 'lp'); if (s && s !== 'full') l.push([['anchor', 'relay', 'part', 'buoy'].indexOf(s), s, side === 'lp']); } l.sort((a, b) => a[0] - b[0]); return l[0] ? tr(K.ps[l[0][1]])(l[0][2]) : ''; };
/* in a few words, how the ship of the route gets its cargo in this port */
function berth(r, p, load) {
  const s = moored(r, p, load); return s && s !== 'full' ? tr(K.ps[s])(load) : '';
}
const GATE = { hormuz: ['IR', 'OM', 'AE'], bab: ['YE', 'DJ', 'ER'], suez: ['EG'], cape: ['ZA'], malacca: ['MY', 'SG', 'ID'], sunda: ['ID'], lombok: ['ID'], panama: ['PA'], gibraltar: ['ES', 'MA'], torres: ['AU', 'PG'], bosphorus: ['TR'], dover: ['GB', 'FR'], danish: ['DK', 'SE'], magellan: ['CL', 'AR'] };      // who holds the shores of each strait
const CPAN = {
  home() {
    const id = CH.co, F = CH.F, L = F.who, H = happened(id), hot = H.filter(e => e.here && e.k !== 'over' && !/^new-/.test(e.id) && (e.now || fresh(e))).slice(0, 3), out = trades(R.filter(r => r.o === id)), inn = trades(R.filter(r => r.d === id)), mk = (F.mk || []).filter(m => m[4] >= .0005).slice(0, 6), rs = allRes(id).filter(r => r.v && r.v / r.m.w > .0005).sort((a, b) => b.v / b.m.w - a.v / a.m.w).slice(0, 5);
    const who = L ? `<h3>${tr(K.who)}</h3><p class="who"><b>${esc(tr(L.n))}</b> ${esc(tr(L.r))}<small>${tr(K.since)(from4(L.d))}</small></p>${L.h ? `<div class="alert">${esc(tr(L.h))}</div>` : ''}${crowned(id).map(e => `<div class="alert"><b>${esc(tr(e.t))}</b>${esc(tr(e.x))}</div>`).join('')}${F.was ? `<div class="alert"><b>${tr(K.was)(on4(F.was.d))}</b>${F.was.n ? tr(K.before)(esc(tr(F.was.n))) + ' ' : ''}${esc(cap(tr(F.was.h)).replace(/\.?$/, '.'))}</div>` : `<p class="lead">${tr(K.nochange)}</p>`}${F.next ? `<p class="lead">${tr(K.next)(on4(F.next.d), esc(tr(F.next.t)))}</p>` : ''}${factSrc([...new Map(L.src.slice(0, L.h ? 2 : 1).concat(F.was?.src || [], F.next?.src || []).map(s => [s[2], s])).values()].slice(0, L.h ? 4 : 3))}` : '';
    const Z4 = spotsOf(), has = Z4.length ? `<h3>${tr(K.plH)}</h3><p class="lead">${howMany(Z4)}. ${tr(Z4.length > 1 ? K.plP : K.plOne)}</p><div class="rows" style="margin-top:10px">${Z4.slice(0, 6).map(siteRow).join('')}</div>${Z4.length > 6 ? `<p style="margin-top:12px"><button class="btn" data-tab="ground">${tr(K.plAll)(Z4.length)}</button></p>` : ''}` : LC ? `<p class="lead">${tr(K.plNo)}</p>` : '';
    const st = F.st?.length ? `<h3>${tr(F.was ? K.want2 : K.want)}</h3><ul class="stance">${F.st.map(s => `<li><span class="v ${s.v}">${tr(K.v[s.v])}</span><b>${esc(tr(T.tok[s.c]))}</b><p>${esc(tr(s.t))}</p>${factSrc(s.src)}</li>`).join('')}</ul>` : '';
    return `<h2 class="way">${esc(country(id))}</h2>${F.sum ? `<p class="lead">${esc(tr(F.sum))}</p>` : ''}${has}${who}${st}${hot.length ? `<h3>${tr(K.hot)}</h3><ul class="news">${hot.map(factHTML).join('')}</ul><p><button class="btn" data-tab="news">${tr(K.allnews)(H.length)}</button></p>` : ''}
${mk.length ? `<h3>${tr(K.makes)}</h3><div class="rows">${mk.map(m => mkRow(m, mk[0][4])).join('')}</div>` : ''}${rs.length ? `<h3>${tr(K.holds)}</h3><div class="rows">${rs.map(r => `<button data-tab="ground" style="--c:var(--${FAM4[r.m.ch]})"><b>${esc(tr(r.m.n))}</b><em>${part(r.v / r.m.w)}</em><small>${rv(r.v)} ${esc(oneOf(r.v, r.m.u))}</small><small>${r.yr ? tr(T.r_yr)(r.yr) : ''}</small><i style="width:${r.v / r.m.w / (rs[0].v / rs[0].m.w) * 100}%"></i></button>`).join('')}</div>` : ''}${mk.length || rs.length ? '' : `<p class="lead" style="margin-top:16px">${tr(K.nothing)}</p>`}
${out.length ? `<h3>${tr(K.sells)}</h3>${tradeRows(out.slice(0, 6), 1)}` : ''}${inn.length ? `<h3>${tr(K.buys)}</h3>${tradeRows(inn.slice(0, 6))}` : ''}`;
  },
  ground() {
    const id = CH.co, F = CH.F, bad = happened(id).filter(e => e.here && (e.k === 'geo' || e.k === 'over')), big = allRes(id);
    const card = c => {
      const mk = (F.mk || []).filter(m => m[0] === c), rs = big.filter(r => r.m.ch === c), Z = CH.Z.filter(z => z.ch === c).sort((a, b) => STEP4[a.k] - STEP4[b.k] || heavy(b) - heavy(a)); if (!mk.length && !rs.length && !Z.length) return '';
      const dep = rs.flatMap(r => (r.p || []).map(p => ({ r, p }))), most = Z.length > 8 ? 6 : 8;
      return `<section class="mat" style="--c:var(--${FAM4[c]})"><h3><i></i>${esc(named(c))}</h3><div class="lines">${mk.map(m => `<i></i><span>${esc(mkName(m))}</span><b>${mkQty(m)}<small>${part(m[4])}, ${tr(K.rank)(m[5])}</small></b>`).join('')}${rs.map(r => `<i class="o"></i><span>${esc(tr(T.r_t)(tr(r.m.n)))}</span><b>${r.v == null ? '–' : `${rv(r.v)} ${esc(oneOf(r.v, r.m.u))}<small>${[part(r.v / r.m.w), r.yr ? tr(T.r_yr)(r.yr) : ''].filter(Boolean).join(', ')}</small>`}</b>`).join('')}</div>${Z.length ? `<div class="rows" style="margin-top:10px">${Z.slice(0, most).map(siteRow).join('')}</div>${Z.length > most ? `<details><summary>${tr(K.sites)(Z.length - most)}</summary><div class="rows">${Z.slice(most).map(siteRow).join('')}</div></details>` : ''}` : ''}${dep.length ? `<details><summary>${tr(K.where)(dep.length)}</summary><div class="rows res">${dep.map(({ r, p }) => `<div class="row"><b>${esc(cap(tr(p.l || (p.i ? CH.Z.find(z => z.i === c + '.' + p.i)?.n : RS.places[p.j]?.n) || '')))}</b><em>${rv(p.v)} ${esc(resUnit(r.m, p.v))}</em><small>${esc([tr(r.m.n), p.k ? tr(p.k === 1 ? T.r_k : T.r_k2) : '', p.d].filter(Boolean).join(', '))}</small><small>${srcLine((p.s || []).map(i => RS.src[i]).filter(Boolean).slice(0, 1).map(s => [s[0].split(',')[0], s[1], s[2]]))}</small></div>`).join('')}</div></details>` : ''}</section>`;
    }, cards = Object.keys(FAM4).map(card).join('');
    return `<h2>${tr(K.ground)}</h2>${cards ? `<p class="lead" style="margin-bottom:16px">${tr(K.groundP)}</p>` : ''}${cards || `<p class="lead">${tr(K.nothing)}</p>`}${bad.length ? `<h2 style="margin-top:34px">${tr(K.bad)}</h2><ul class="news" style="margin-top:10px">${bad.map(factHTML).join('')}</ul>` : `<p class="lead" style="margin-top:20px">${tr(K.nobad)}</p>`}`;
  },
  routes: null, ships: null,
  ports() {
    const P4 = portsHere(), L = PP.filter(p => p.c.includes(CH.co)), G = PL.g.filter(g => GATE[g.k]?.includes(CH.co));
    return `<h2>${tr(K.portsN)(P4.length)}</h2>${P4.length ? `<p class="lead">${tr(K.portsP)}</p><div class="rows" style="margin-top:14px">${P4.map(p => { const w = hardest(p), n = l => { const a = [...new Set(l.map(i => byId[i]).sort((x, y) => y.kt - x.kt).map(prod))]; return a.slice(0, 5).map((s, i) => i ? low(s) : s).join(', ') + (a.length > 5 ? ' ' + tr(T.more)(a.length - 5) : ''); }, at = HB.lent?.[p.x + ',' + p.y]; return `<button data-s="${p.i}" style="--c:var(--${p.s[0]})"><b>${esc(cap(tr(p.n)))}</b><em>${tr(p.out.length && p.in.length ? K.both : p.out.length ? T.s_load : T.s_unload)}</em><small>${esc(n(p.out.concat(p.in)))}</small><small>${at && at !== CH.co ? esc(country(at)) : ''}</small>${w ? `<small class="warn">${esc(w)}</small>` : ''}</button>`; }).join('')}</div>` : `<p class="lead">${tr(K.noport)}</p>`}${G.length ? `<h3>${tr(K.gates)}</h3><div class="rows">${G.map(g => { const x = TD?.straits?.find(z => z.k === g.k); return `<div class="row"><b>${esc(cap(tr(g.n)))}</b><em>${x ? num(x.now) : ''}</em><small>${x && x.chg != null ? tr(x.chg < 0 ? T.g_less : T.g_more)(num(Math.abs(x.chg))) : ''}</small><small>${x ? tr(T.g_day) : ''}</small></div>`; }).join('')}</div>${G.some(g => TD?.straits?.some(z => z.k === g.k)) ? '<p class="proof">IMF PortWatch</p>' : ''}` : ''}${L.length ? `<h3>${tr(K.pipes)}</h3><div class="rows">${L.map(pipeRow).join('')}</div>` : ''}`;
  },
  news() {
    const H = happened(CH.co), a = H.filter(e => e.here), b = H.filter(e => !e.here);
    return `<h2>${tr(K.news)}</h2><p class="lead">${tr(K.newsP)}</p>${a.length ? `<ul class="news" style="margin-top:14px">${a.map(factHTML).join('')}</ul>` : `<p class="lead">${tr(K.nonews)}</p>`}${b.length ? `<h2 style="margin-top:34px">${tr(K.else)}</h2><ul class="news" style="margin-top:10px">${b.map(factHTML).join('')}</ul>` : ''}`;
  },
  src() {
    const F = CH.F, l = new Map(); for (const s of [F.who?.src, F.was?.src, F.next?.src, ...(F.st || []).map(x => x.src), ...(F.it || []).map(x => x.src)].flat()) if (s) l.set(s[2], s);
    return `<div class="txt-block"><h3 style="margin-top:0">${tr(K.srcH)}</h3><p>${tr(K.srcP)(when(CO.asof))}</p></div>${srcList([...l.values()])}<div class="txt-block" style="margin-top:26px"><h3>${tr(K.srcL)}</h3>${tr(K.srcLp)}</div><div class="txt-block" style="margin-top:26px">${tr(window.METHOD)}</div>`;
  }
};
/* crude oil pipelines */
const pipesHere = () => lay.has('pipe') && (CH.id === 'oil' || isC()) && !making() ? PP.filter(p => !isC() || p.c.includes(CH.co) && (on.s1 ?? 1)) : [];
const pipeQty = p => p.q ? tr(K.kbd)(num(p.q)) + ' ' + tr(K.inY)(when(p.y)) : p.cap ? tr(K.capk)(num(p.cap)) : tr(K.noq), pipeRow = p => `<button data-p="${p.id}"><b>${esc(tr(p.n))}</b><em>${pipeQty(p)}</em><small>${esc(tr(p.o).split(',')[0])} → ${esc(tr(p.d).split(',')[0])}</small><small>${tr(K.now[p.now])}</small></button>`;
function drawPipes(c, os) {
  for (const p of pipesHere()) { const hot = sel?.t === 'p' && sel.id === p.id || hover?.t === 'p' && hover.id === p.id, w = (hot ? 1.5 : 1) * Math.min(2, .8 + .25 * zf()); for (const o of os) {
    if (sx(Math.max(...p.xs), o) < 0 || sx(Math.min(...p.xs), o) > W) continue; const go4 = (width, color, dash = []) => { c.beginPath(); p.xs.forEach((x, i) => i ? c.lineTo(sx(x, o), sy(p.ys[i])) : c.moveTo(sx(x, o), sy(p.ys[i]))); c.setLineDash(dash); c.lineWidth = width; c.strokeStyle = color; c.stroke(); };
    c.lineJoin = 'round'; go4(w * 5.2, col.halo); go4(w * 3.4, hot ? col['map-ink'] : col['map-soft'], p.now === 'shut' || p.now === 'building' ? [w * 5, w * 4] : []); go4(w * 1.2, col.land); } } c.setLineDash([]);
}
function pipeAt(x, y) { let best = null, bd = 7; for (const p of pipesHere()) for (const o of wraps()) for (let i = 1; i < p.xs.length; i++) { const d = seg(x, y, sx(p.xs[i - 1], o), sy(p.ys[i - 1]), sx(p.xs[i], o), sy(p.ys[i])); if (d < bd) { bd = d; best = p; } } return best; }
const pipePanel = p => `<span class="of" style="--c:var(--map-soft);--o:#fff">${tr(K.pipe)}</span><h2 class="way">${esc(tr(p.n))}</h2><p class="lead" style="margin-top:4px">${esc(cap(tr(p.o)))} → ${esc(tr(p.d))}</p>${p.q ? `<div class="big"><strong>${num(p.q)}</strong><span>${tr(K.kbd)('')}</span></div><p class="unit">${esc([when(p.y), p.w && low(tr(p.w))].filter(Boolean).join(', '))}</p>` : `<p class="lead" style="margin-top:12px">${tr(K.noq2)}</p>`}<dl class="facts"><div><dt>${tr(K.state)}</dt><dd>${tr(K.now[p.now])}</dd></div>${p.cap ? `<div><dt>${tr(K.cap)}</dt><dd>${num(p.cap)}<small>${tr(K.kbd)('')}</small></dd></div>` : ''}${p.km ? `<div><dt>${tr(T.dist)}</dt><dd>${num(p.km)}<small>km</small></dd></div>` : ''}${p.by ? `<div><dt>${tr(K.avoids)}</dt><dd>${esc(cap(tr(T.via[{ hormuz: 'ormuz', bab: 'babalmandab', bosporus: 'bosporus', suez: 'suez' }[p.by]])))}</dd></div>` : ''}</dl><div class="why"><p>${esc(tr(p.t))}</p></div><div class="rows" style="margin-top:14px">${p.c.map(c => `<button data-c="${c}"><b>${esc(country(c))}</b><em>${tr(K.open)}</em></button>`).join('')}</div><h3>${tr(T.sources)}</h3>${srcList(p.src)}`;
CPAN.routes = PANELS.routes; CPAN.ships = PANELS.ships;
function routePanel(r) {
  if (r.ch && isC() && !r.full) file(r.ch).then(d => { const z = d.routes.find(q => q.id === r.rid); for (const k of ['why', 'src', 'note', 'usd', 'imp', 'exp', 'ev', 'ext', 'cb', 'alt', 'm', 'h', 'f', 'nm2', 'via2']) if (z[k] !== undefined) r[k] = z[k]; r.full = d.page.st.find(s => s.k === r.st); if (sel?.t === 'r' && sel.id === r.id) render(); }).catch(() => { });
  const S1 = r.full || S[r.s];
  const g = r, nm = Math.round(g.nm / 10) * 10, d = days(r), tripsN = r.cargo && !r.mix && !gone(r) ? r.kt * 1000 / r.cargo : null, thin = r.g === 'lnd' || r.g === 'pip', k = Math.min(thin ? 4.6 : 1.2, (body.clientWidth - 40) / (SHIP[r.g].L + 8)), pu = r.pu || S1.pu;
  const ev = NEWS.filter(n => n.r.includes(r.id) && n.f), link = CH.page.links || {}, nx = R.filter(x => link[r.s]?.includes(x.s) && x.o === r.d).slice(0, 4), pv = R.filter(x => link[x.s]?.includes(r.s) && x.d === r.o).slice(0, 4);
  const port = (l, load) => l.map(p => `${esc(cap(tr(p[0])))}${berth(r, p, load) ? `<small class="warn">${esc(berth(r, p, load))}</small>` : ''}${p[3] ? `<small>${tr(r.land ? T.guess_land : T.guess)}</small>` : ''}`).join(l.length > 1 && !l.some(p => p[3] || berth(r, p, load)) ? ', ' : '');
  const other = r.nm2 ? tr(T.other)(tr(T.suez), num(Math.round(r.nm2 / 10) * 10), Math.round(days(r, r.nm2))) : '';
  const both = CH.page.both, cust = r.dom ? tr(T.coast) : r.ext ? tr(T.other_src) : [[r.imp, T.imp], [r.exp, T.exp]].map(([v, t]) => v ? `${tr(t)} ${mass(v)}` : both ? `${tr(t).split(' ')[0]} ${tr(T.nodecl)}` : '').filter(Boolean).join('<br>') + (r.imp && r.exp && Math.abs(Math.log(r.imp / r.exp)) > .287 ? `<small>${tr(Math.abs(r.kt - r.exp) < Math.abs(r.kt - r.imp) ? T.gapX : T.gapM)}</small>` : '');
  const x = voyage(r);
  return `<span class="of" style="--c:var(--${r.s});--o:var(--on-${r.s})">${esc(prod(r))}</span><h2 class="way">${esc(title(r))}</h2>
<div class="big"><strong>${cmp() ? (r.approx && !gone(r) ? '≈ ' : '') + amt(Math.round(r.now), r.s) : (r.approx ? '≈ ' : '') + qt(r)}</strong><span>${esc(cmp() ? tr(T.c_now) : tr(r.y || '2025'))}</span></div>${cmp() ? `<p class="part"><b>${gone(r) || r.was < 30 ? '' : change(r.was, r.now)}</b> ${tr(T.c_side)(r.was < 30 ? '' : amt(Math.round(r.was), r.s), r.now >= 30)}</p>` : ''}${S1.alt ? `<p class="unit">${num(r.kt * S1.alt.f, r.kt * S1.alt.f < 10 ? 1 : 0)} ${tr(S1.alt.n)}</p>` : ''}${r.hub ? `<p class="part">${tr(T.hub_t)}</p>` : r.w == null || cmp() ? '' : `<p class="part"><b>${share(r)}</b> ${esc(wOf(r))}</p>`}
${ev.map(n => `<p class="alert"><b>${esc(when(n.d))}</b>${esc(tr(n.t))}. ${esc(tr(n.f || ''))}</p>`).join('')}
<div class="berth" style="--wl:${(SHIP[r.g].H + 2) * k}px;--cargo:var(--${r.s})">${shipSVG(r.g, k, thin ? { low: 1 } : { low: SHIP[r.g].T + 5 })}</div>
<dl class="facts"><div><dt>${tr(thin ? T.carrier : T.shipType)}</dt><dd>${esc(r.pn ? tr(r.pn) : tr(T.cls[r.cls]))}${r.alt?.length ? `<small>${tr(T.also)} ${r.alt.map(a => esc(tr(T.cls[a] || [a, a]).replace(/, .*/g, ''))).join(', ')}</small>` : ''}</dd></div>
${r.g === 'box' ? `<div><dt>${tr(T.boxes)}</dt><dd>${tr(T.about)} ${num(boxes(r))}<small>${num(inBox(r), inBox(r) % 1 ? 1 : 0)} t</small></dd></div>` : r.cargo ? `<div><dt>${tr(T.cargo)}</dt><dd>${tr(T.about)} ${num(r.cargo)} t<small>${tr(r.cb === 'doc' ? T.reported : r.cb === 'est' ? T.roughly : T.typical)}</small></dd></div>` : r.g === 'pip' ? '' : `<div><dt>${tr(T.cargo)}</dt><dd>${tr(T.unknown)}</dd></div>`}
${tripsN ? `<div><dt>${tr(cmp() ? T.c_trips : T.trips)}</dt><dd>${tr(T.about)} ${num(tripsN >= 100 ? Math.round(tripsN / 10) * 10 : Math.round(tripsN))}<small>${tr(T.atSize)}</small></dd></div>` : ''}
<div><dt>${tr(T.dist)}</dt><dd>${num(r.land ? r.km : nm)}<small>${r.land ? tr(T.km) : tr(T.nmi) + ', ' + (d < 1 ? tr(T.hours) : tr(T.days)(Math.round(d)))}</small></dd></div>
${r.pn ? '' : `<div><dt>${tr(thin ? T.from : T.load)}</dt><dd>${port(r.lp, 1)}</dd></div><div><dt>${tr(thin ? T.to : T.disc)}</dt><dd>${port(r.dp)}</dd></div>`}
${g.via.length ? `<div><dt>${tr(T.lane)}</dt><dd>${g.via.map(v => esc(tr(T.via[v] || [v, v]))).join(', ')}</dd></div>` : ''}
${r.usd ? `<div><dt>${tr(T.price)}</dt><dd>${pu ? usd(r.usd / r.kt * 1000 * pu.f) : '$' + num(Math.round(r.usd / r.kt * 1000))}<small>${pu ? tr(pu.n) + ', $' + num(Math.round(r.usd / r.kt * 1000)) + ' ' + tr(T.per) : tr(T.per)}</small></dd></div>` : ''}${!cust ? '' : `<div><dt>${tr(T.decl)}</dt><dd style="font-size:15px;font-weight:600">${cust}</dd></div>`}</dl>
${other ? `<p class="lead" style="margin:0 0 14px">${other}</p>` : ''}
${r.why ? `<div class="why"><h3 style="margin:0 0 6px">${tr(cmp() ? T.c_why : thin ? T.whyLand : T.whyShip)}</h3><p>${esc(tr(r.why))}</p>${r.ev ? `<p class="proof"><b>${tr(r.ev === 'doc' ? T.doc : T.est)}</b> ${tr(r.ev === 'doc' ? (thin ? T.docl : T.docx) : (thin ? T.estl : T.estx))}</p>` : ''}</div>` : ''}
${r.note ? `<div class="why"><h3 style="margin:0 0 6px">${tr(T.note_h)}</h3><p>${esc(tr(r.note))}</p></div>` : ''}
${x ? `<h3>${tr(T.f_h)}</h3><div class="big" style="margin-top:0"><strong>${usd(x.perT)}</strong><span>${tr(T.per)}</span></div><p class="unit">${[perUnit(r, x.perT), r.usd ? tr(T.f_share)(pct(x.perT / (r.usd / r.kt * 1000))) : ''].filter(Boolean).join(', ')}</p>${costHTML(x)}<p class="proof">$${num(Math.round(x.rate / 100) * 100)} ${lang === 'fr' ? 'par jour' : 'a day'}, ${tr(x.n === 2 ? T.f_rv : T.f_ow)}. ${hireSaid(r, x.from)} ${tr(T.f_p)}${x.suez ? ' ' + tr(T.f_short) : g.via.includes('suez') ? ' ' + tr(T.f_suez) : ''}</p>` : r.m && !r.h && TD ? `<h3>${tr(T.f_h)}</h3><p class="lead">${tr(T.f_no)}</p>` : ''}
${pv.length ? `<h3>${tr(T.before)}</h3><div class="rows">${pv.map(z => rowHTML(z)).join('')}</div>` : ''}${nx.length ? `<h3>${tr(T.next)}</h3><div class="rows">${nx.map(z => rowHTML(z)).join('')}</div>` : ''}
${r.ch ? `<p style="margin-top:16px"><button class="btn" data-go="${r.ch}-${r.rid}">${esc(tr(T.inChain)(tr(A.n[r.ch])))}</button></p>` : ''}
${r.src ? `<h3>${tr(T.sources)}</h3>${srcList((r.dom || r.ext || cmp() ? [] : [[tr(T.srcKt), '2025', 'https://comtradeplus.un.org/']]).concat(r.src))}` : ''}`;
}
const qty = s => s.q == null ? '' : num(s.q, s.q >= 100 || s.q % 1 === 0 ? 0 : s.q < 2 && Math.abs(s.q * 10 % 1) > .01 ? 2 : 1);
const stateOf = s => s.is === 'stop' ? s.sd ? tr(K.stopped)(when(s.sd)) : tr(K.is.stop) : s.is === 'build' ? tr(K.is.build) : '';
const siteRow = s => s.k === 'deposit' ? `<button data-s="${s.i}" style="--c:var(--${tone(s)})"><b>${esc(cap(tr(s.n)))}</b><em>${rv(s.h[0][1].v)}</em><small>${tr(T.dep_n)}, ${tr(T.dep[s.t] || T.dep[0])}</small><small>${esc(resUnit(s.h[0][0], s.h[0][1].v))}</small></button>` : `<button data-s="${s.i}" style="--c:var(--${tone(s)})"><b>${esc(cap(tr(s.n)))}</b><em>${qty(s)}</em><small>${esc(tr(SI.words[s.nm]))}</small><small>${s.q == null ? '' : esc(oneOf(s.q, SI.words[s.un]))}</small>${s.is ? `<small class="warn">${esc(cap(stateOf(s)))}</small>` : ''}</button>`;
/* what a place still has in the ground, when a source says so. Several raw materials can come from one mine */
const held = s => RS && s.j ? Object.values(RS.m).flatMap(m => (m.c[s.c]?.p || []).filter(p => s.j.includes(p.j)).map(p => ({ m, p }))) : [];
/* a place that only the view of its country shows */
function smallPanel(s) {
  const W4 = SI.words, h = held(s), st = stateOf(s), seen = typeof s.v === 'string' ? tr(K.seenOn)(on4(s.v)) : !s.v && s.l != null ? tr(LC.l[s.l]) : tr(K.below), src = s.src.concat(h.flatMap(({ p }) => (p.s || []).map(i => RS.src[i]).filter(Boolean)));
  return `<span class="of" style="--c:var(--${tone(s)});--o:var(--on-${tone(s)})">${esc(tr(W4[s.nm]))}</span><h2 class="way">${esc(cap(tr(s.n)))}</h2><p class="lead" style="margin-top:4px">${esc(country(s.c))}${s.op ? ', ' + esc(s.op) : ''}</p>
${s.q != null ? `<div class="big"><strong>${qty(s)}</strong><span>${esc(oneOf(s.q, W4[s.un]))}</span></div><p class="unit">${esc(tr(s.b ? T.s_cap : T.s_out)(s.d))}</p>${s.w >= .0005 ? `<p class="part"><b>${part(s.w)}</b> ${esc(tr(W4[s.wn]))}</p>` : ''}` : s.k === 'hub' ? '' : `<p class="lead" style="margin-top:12px">${tr(K.noq4)}</p>`}${h.map(({ m, p }) => `<p class="part">${tr(p.k === 1 ? T.r_here2 : T.r_here)} <b>${rv(p.v)}\u00a0${esc(resUnit(m, p.v))}</b></p>`).join('')}
<dl class="facts"><div><dt>${tr(K.state)}</dt><dd>${st ? esc(cap(st)) : tr(K.is.run)}<small>${esc(seen)}</small></dd></div>${s.al ? `<div><dt>${tr(K.also)}</dt><dd>${esc(s.al.map(i => tr(LC.w[i])).join(', '))}</dd></div>` : ''}</dl>
${s.t ? `<div class="why"><p>${esc(tr(s.t))}</p></div>` : ''}${s.a ? `<p class="proof">${tr(K.about)}</p>` : ''}<h3>${tr(T.sources)}</h3>${srcList([...new Map(src.map(x => [x[2], x])).values()])}`;
}
function sitePanel(s) {
  if (!s) return ''; if (s.loc) return smallPanel(s); if (s.k === 'deposit') return `<span class="of" style="--c:var(--${tone(s)});--o:var(--on-${tone(s)})">${tr(T.dep_n)}</span><h2 class="way">${esc(tr(s.n))}</h2><p class="lead" style="margin-top:4px">${esc(country(s.c))}, ${tr(T.dep[s.t] || T.dep[0])}</p>${s.h.map(([m, p]) => `<div class="big"><strong>${rv(p.v)}</strong><span>${esc(resUnit(m, p.v))}</span></div><p class="unit">${p.l ? esc(tr(p.l)) + '<br>' : ''}${tr(resKind(p))(p.d)}${m.c[s.c]?.v ? ', ' + tr(T.r_part)(part(p.v / m.c[s.c].v)) : ''}</p>`).join('')}<div class="rows" style="margin-top:16px"><button data-${isC() ? 'tab="ground"' : `c="${s.c}"`}><b>${esc(country(s.c))}</b><em>${tr(T.r_all)}</em></button></div><h3>${tr(T.sources)}</h3>${srcList([...new Set(s.h.flatMap(([m, p]) => p.s))].map(i => RS.src[i]).filter(Boolean))}`;
  const res4 = resOn(s); const o = siteRoutes(s), m = Math.max(1, ...o.all.map(r => r.kt)), c = country(landOf(s)), port = LAY[s.k] === 'port', W4 = SI?.words, sec = (h, l) => l.length ? `<h3>${esc(h)}</h3><div class="rows">${l.map(r => rowHTML(r, r.kt / m, far(r))).join('')}</div>` : '';
  const portSheet = p => { const l = portNote(p); return l ? `<h3>${tr(K.ph)}</h3>${l.map(h => `<p class="berths"><b>${l.length > 1 ? esc(tr(K.g[h.g])) + ', ' : ''}${(l.length > 1 ? x => x : cap)(tr(K.ps[h.s])(p.out.length))}</b>${h.t ? ' ' + esc(tr(h.t)) : ''}</p>${h.by?.length > 1 ? `<div class="lines">${h.by.map(([d, c, s4]) => `<i></i><span>${esc(tr(T.cls[c]))}, ${tr(d === 'load' ? T.s_load : T.s_unload).toLowerCase()}</span><b>${esc(tr(K.pw[s4]))}</b>`).join('')}</div>` : ''}${h.small || h.max ? `<p class="unit">${[h.small && tr(K.with)(h.small.map(tr).join(', ')), h.max?.draft && tr(K.draft)(num(h.max.draft, h.max.draft % 1 ? (Math.round(h.max.draft * 10) / 10 === h.max.draft ? 1 : 2) : 0)), h.max?.dwt && tr(K.dwt)(num(h.max.dwt)), h.max?.loa && tr(K.loa)(num(h.max.loa))].filter(Boolean).join(', ')}</p>` : ''}${factSrc(h.src)}`).join('')}` : ''; };
  return `<span class="of" style="--c:var(--${tone(s)});--o:var(--on-${tone(s)})">${s.k === 'port' ? tr(T.s_port) : esc(tr(W4[s.nm]))}</span><h2 class="way">${esc(tr(s.n))}</h2><p class="lead" style="margin-top:4px">${esc(c)}${s.op ? ', ' + esc(tr(s.op)) : ''}</p>${s.k === 'port' ? (s.g ? `<p class="lead">${tr(T.s_guess)}</p>` : '') : `
<div class="big"><strong>${qty(s)}</strong><span>${esc(oneOf(s.q, W4[s.un]))}</span></div><p class="unit">${esc(tr(s.b ? T.s_cap : T.s_out)(s.d))}</p>${s.w ? `<p class="part"><b>${part(s.w)}</b> ${esc(tr(W4[s.wn]))}</p>` : ''}${(s.twin || []).map(y => `<div class="big"><strong>${qty(y)}</strong><span>${esc(oneOf(y.q, W4[y.un]))}</span></div><p class="unit">${esc(tr(W4[y.nm]))}, ${esc(tr(y.b ? T.s_cap : T.s_out)(y.d)).toLowerCase()}</p>${y.t ? `<p class="lead">${esc(tr(y.t))}</p>` : ''}`).join('')}${res4 ? `<p class="part">${tr(res4.k ? T.r_here2 : T.r_here)} <b>${res4.t}</b></p>` : ''}${s.is ? `<dl class="facts"><div><dt>${tr(K.state)}</dt><dd>${esc(cap(stateOf(s)))}</dd></div></dl>` : ''}${s.t ? `<div class="why" style="margin-top:16px"><p>${esc(tr(s.t))}</p></div>` : ''}`}
${s.k === 'port' ? portSheet(s) : ''}${s.ch ? `<p style="margin-top:16px"><button class="btn" data-go="${s.ch}-s-${s.i.slice(s.ch.length + 1)}">${esc(tr(T.onMap)(named(s.ch)))}</button></p>` : ''}${sec(port ? tr(T.s_load) : tr(T.s_ships), o.out)}${sec(port ? tr(T.s_unload) : tr(T.s_gets), o.in)}${o.all.length || isC() && !port ? '' : `<p class="lead" style="margin-top:16px">${tr(T.s_none)}</p>`}${s.src ? `<h3>${tr(T.sources)}</h3>${srcList(s.src)}` : ''}`;
}
/* one event, or all those of the same place */
function newsPanel(l) {
  if (l.length > 1) return `<h2>${esc(atOf(l[0]) || tr(T.h_news))}</h2><ul class="news" style="margin-top:12px">${l.map(n => evHTML(n, true)).join('')}</ul>`;
  const n = l[0]; if (!n) return ''; return `<p class="lead" style="margin:0 0 6px">${esc([when(n.d), atOf(n), kindOf(n)].filter(Boolean).join(', '))}</p><h2>${esc(tr(n.t))}</h2>${n.x ? `<p class="lead">${esc(tr(n.x))}</p>` : ''}<p class="proof">${srcLine(n.src)}</p>${lit() ? `<h3>${tr(T.ev_r)}</h3><div class="rows">${lit().map(r => rowHTML(r)).join('')}</div>` : ''}`;
}
function shipCard(f, full) {
  const thin = f.id === 'lnd' || f.id === 'pip', k = (body.clientWidth - 40) / 374, T0 = R.filter(r => !leg(r)), tot = s => sum(T0.filter(r => r.s === s).map(r => r.kt)), l = T0.filter(r => r.g === f.id), m = ST.map(s => [s, sum(l.filter(r => r.s === s).map(r => r.kt)) / tot(s)]).filter(x => x[1]), w = isF() && FR.fleet[f.id];
  return `<${full ? 'h2 class="way"' : 'h3'}>${esc(tr(f.n))}</${full ? 'h2' : 'h3'}><p class="dim">${esc(tr(f.dim))}${thin ? ', ' + tr(T.scale) : ''}</p>${dock(f.id, thin ? k * 3.2 : k, thin ? { low: 1 } : {})}<p>${esc(tr(f.x))}</p>
${w ? `<p class="dim">${tr(FT.fleet)} ${[w.n && tr(FT.n)(num(w.n)), w.dwt && tr(FT.dwt)(num(w.dwt / 1e6)), w.ob && tr(FT.ob)(pct(w.ob))].filter(Boolean).join(', ')}. ${w.sc ? esc(tr(w.sc)) + ' ' : ''}${srcLine(w.src)}</p>` : ''}<div class="bars">${m.map(([s, v]) => `<span>${sn(s)}</span><i style="--c:var(--${s});width:${Math.max(1, v * 100)}%"></i><b>${pct(v)}</b>`).join('')}</div>`;
}
const shipPanel = id => { const l = R.filter(shown), m = Math.max(1, ...l.map(r => r.kt)); return `<button class="back" data-ship="${id}">← ${tr(T.back)}</button><section class="kind" style="border:0;padding:0">${shipCard(FL.find(f => f.id === id), true)}</section><h3>${tr(T.routesN)(l.filter(r => !leg(r)).length)}</h3><div class="rows">${l.map(r => rowHTML(r, r.kt / m, far(r))).join('')}</div>`; };
function render(up) {
  const tb = tabsOf(), P = isC() ? CPAN : isF() ? FPAN : PANELS; if (!tb[tab]) tab = 'home';
  $('#tabs').className = Object.keys(tb).length > 5 ? 'tabs six' : 'tabs';
  $('#tabs').innerHTML = Object.keys(tb).map(k => `<button role="tab" data-tab="${k}" aria-selected="${!sel && k === tab && !(ship && k === 'home')}">${tr(tb[k])}</button>`).join('');
  body.innerHTML = !sel ? (isC() ? `<button class="back" data-leave>← ${esc(tr(K.back)(mapName(from?.h || A.fam[0].c[0])))}</button>` : '') + (ship && tab === 'home' ? shipPanel(ship) : P[tab]()) : `<button class="back" id="back">← ${tr(T.back)}</button>` + (sel.t === 'r' ? routePanel(byId[sel.id]) : sel.t === 'p' ? pipePanel(PP.find(p => p.id === sel.id)) : sel.t === 's' ? sitePanel(siteBy(sel.id)) : sel.t === 'n' ? newsPanel(sel.list.map(evBy).filter(Boolean)) : `<h2>${tr(T.here)}</h2>${isC() ? '' : `<p class="lead">${sn(sel.s)}, ${both(tons(lit()), sel.s, wshare(lit()))}</p>`}<div class="rows" style="margin-top:14px">${lit().map(r => rowHTML(r)).join('')}</div>`);
  if (TD?.gone?.length) for (const a of body.querySelectorAll('a[target]')) if (TD.gone.includes(a.getAttribute('href'))) a.replaceWith(`${a.textContent}, ${tr(T.gone)}`);      // a source whose page has been removed
  if (up) { panel.scrollTop = 0; tip.style.display = 'none'; } note(); dirty = true;
}
panel.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const small = innerWidth <= 900, show1 = () => { if (small) box.scrollIntoView({ behavior: 'smooth' }); }, D = b.dataset; if (b.closest('form')) e.preventDefault();
  if ('leave' in D) { leave(); show1(); }
  else if (D.p) { open('p', D.p); show1(); }
  else if (D.tab) { tab = D.tab; if (make && tab === 'routes') { make = false; heads(); } if (ship && tab === 'home') { ship = null; weigh(); fleet(); heads(); go(start()); } if (sel) go(start()); sel = null; hist = []; render(true); address(); }
  else if (D.r) { open('r', D.r); show1(); }
  else if (D.c) { open('c', D.c); show1(); }
  else if (D.s) { open('s', D.s); show1(); }
  else if (D.n) { open('n', D.n, [D.n]); show1(); }
  else if (D.go) { location.hash = D.go; show1(); }
  else if (D.top) limit(Infinity);
  else if (D.seg) { for (const s of ST) on[s] = s === D.seg; weigh(); heads(); render(); show1(); }
  else if (D.ship) { setShip(D.ship); show1(); }
  else if (b.id === 'back') close();
  else if (b.id === 'f-reset') { MK.hire = {}; MK.fuel = MK.kn = MK.cargo = null; render(); }
  else if (b.id === 'csv') { const q = v => `"${String(v ?? '').replace(/"/g, '""')}"`, l = [['stage', 'from', 'to', cmp() ? 'tonnes_april_to_july_2026' : 'tonnes_2025', cmp() ? 'tonnes_april_to_july_2025' : 'share_of_world_output', 'ship', 'cargo_t', 'distance_nm', 'days', 'freight_usd_t', 'evidence', 'already_counted']].concat(R.filter(shown).map(r => [prod(r), r.dom ? title(r).split(' → ')[0] : country(r.o), r.dom ? title(r).split(' → ')[1] : country(r.d), Math.round((cmp() ? r.now : r.kt) * 1000), cmp() ? Math.round(r.was * 1000) : r.w ?? '', tr(T.cls[r.cls]), r.cargo || '', r.land ? '' : Math.round(r.nm), r.land ? '' : Math.round(days(r)), voyage(r) ? voyage(r).perT.toFixed(2) : '', r.ev === 'doc' ? 'documented' : 'deduced', r.hub ? 'yes' : 'no'])).map(a => a.map(q).join(',')).join('\n'); const done = k => { b.textContent = tr(T[k]); setTimeout(() => b.isConnected && (b.textContent = tr(T.copy)), 1800); }; const byHand = () => { const t = document.createElement('textarea'); t.value = l; document.body.append(t); t.select(); let ok = false; try { ok = document.execCommand('copy'); } catch { } t.remove(); done(ok ? 'copied' : 'nocopy'); }; try { navigator.clipboard.writeText(l).then(() => done('copied'), byHand); } catch { byHand(); } }
});
panel.addEventListener('submit', e => e.preventDefault());
panel.addEventListener('change', e => {
  const t = e.target, v = parseFloat(t.value), ok = isFinite(v) && v >= 0;
  if (t.id === 'by') { sortBy = t.value; render(); $('#by').focus(); }
  else if (t.id === 'f-route') { MK.route = t.value; MK.kn = MK.cargo = null; render(); $('#f-route').focus(); }
  else if (t.id === 'f-hire' && ok) { MK.hire[byId[MK.route].m] = v; render(); } else if (t.id === 'f-fuel' && ok) { MK.fuel = v; render(); }
  else if (t.id === 'f-kn' && v >= 6) { MK.kn = v; render(); } else if (t.id === 'f-cargo' && v > 0) { MK.cargo = v; render(); }
});

/* ---------- header, fleet, controls ---------- */
function nav() {
  document.querySelectorAll('[data-fr]').forEach(x => { x.dataset.en ??= x.textContent; x.textContent = lang === 'fr' ? x.dataset.fr : x.dataset.en; });      // the bar of the site
  $('#top').setAttribute('aria-label', tr(T.famL));
  $('#fams').innerHTML = `${A.fam.map(f => `<div class="fam">${f.c.length > 1 ? `<span>${esc(tr(f.n))}</span>` : ''}${f.c.map(c => `<button data-ch="${c}"${c === (CH?.page.of || CH?.id) ? ' aria-current="page"' : ''}>${esc(tr(A.n[c]))}</button>`).join('')}</div>`).join('')}<select id="pick" aria-label="${tr(T.pickL)}">${A.fam.map(f => `<optgroup label="${esc(tr(f.n))}">${f.c.map(c => `<option value="${c}"${c === (CH?.page.of || CH?.id) ? ' selected' : ''}>${esc(tr(A.n[c]))}</option>`).join('')}</optgroup>`).join('')}</select>`;
  squeeze();
}
function squeeze() {                                                    // the names of the chains get closer, then become a list, when the bar is too short for them
  const t = $('#top'); t.classList.remove('close', 'list');
  for (const c of ['close', 'list']) if (t.scrollWidth > t.clientWidth) { t.classList.remove('close'); t.classList.add(c); }
}
addEventListener('resize', squeeze); document.fonts?.ready.then(squeeze);
$('#top').addEventListener('click', e => { const b = e.target.closest('[data-ch]'); if (b) location.hash = b.dataset.ch; });
$('#top').addEventListener('change', e => { if (e.target.id === 'pick') location.hash = e.target.value; });
function heads() {
  const P = CH.page; document.documentElement.lang = lang; document.title = `${tr(P.n)}, ${$('.brand')?.textContent || tr(T.site)}`; $('#h1').textContent = tr(P.title); $('#sub').textContent = tr(P.sub); $('#q').placeholder = tr(T.search); $('#q').setAttribute('aria-label', tr(T.searchL));
  $('#stages').className = (ST.length > 3 ? 'four' : '') + (make || isF() || isC() || cmp() ? '' : ' meters');
  $('#stages').innerHTML = ST.map(s => {
    const all = R.filter(r => r.s === s && (!ship || r.g === ship)), a = all.filter(adds), n = all.filter(r => !leg(r)).length, few = !make && !ship && n > lim, g = {}, X = S[s].w, w = make && P.make.w[s]; a.forEach(r => g[r.g] = (g[r.g] || 0) + r.kt);
    const m = Object.entries(g).sort((a, b) => b[1] - a[1]).slice(0, 2).map(e => tr(FL.find(f => f.id === e[0]).s)), l = few ? a.filter(r => r.rk < lim) : a, kt = sum(l.map(r => r.kt)), p = wshare(l), cut = few && all.find(r => r.rk === lim - 1 && !leg(r));
    const mk4 = isC() ? (CH.F.mk || []).filter(m => FAM4[m[0]] === s && m[4] >= .0005).sort((a, b) => b[4] * WORTH[b[0]][b[1][1] - 1] - a[4] * WORTH[a[0]][a[1][1] - 1]).slice(0, 2) : []; const np = isC() ? spotsOf().filter(z => z.s.includes(s)).length : 0, lines = isC() ? [mk4.length ? mk2(mk4) : nomk(s), [np ? tr(K.nPl)(np) : '', few ? tr(T.lim.few)(lim, n) : n ? tr(T.routesN)(n) : ''].filter(Boolean).join(', ')] : w ? [`${madeOf(w, s)}, 2025`, MADE.filter(e => e[1][s]).sort((a, b) => b[1][s] - a[1][s]).slice(0, 2).map(e => country(e[0])).join(', ')] : make ? [tr(T.nomake)]
      : isF() ? [few ? tr(T.lim.few)(lim, n) : `${amt(kt, s)} ${tr(T.traded)}`, cap(m.join(', '))]
      : cmp() ? [gone(l[0]) ? tr(T.c_then)(amt(kt, s)) : tr(T.c_from)(amt(kt, s), amt(sum(l.map(r => r.was)), s)), few ? tr(T.lim.few)(lim, n) : tr(T.routesN)(n)]
      : !all.length ? [tr(T.no_r)] : [`${few ? tr(T.lim.few)(lim, n) : tr(T.routesN)(n)}, ${amt(kt, s)}<u> ${tr(T.a_year)}</u>`, X ? '' : cap(m.join(', '))].filter(Boolean), std = !make && !isF() && !isC() && !cmp();
    return `<button class="stage${std ? ' std' : ''}" id="s-${s}" data-s="${s}" aria-pressed="${on[s]}" style="--c:var(--${s});--o:var(--on-${s})"${cut && !isF() && !isC() ? ` title="${esc(tr(T.lim.from)(amt(cut.kt, s)))}"` : ''}><b>${w ? act(s) : sn(s)}</b>${lines.map(x => `<span>${x}</span>`).join('')}${std && p ? gauge(l, p, X, s) : ''}</button>`; }).join('');
  $('#l-fr').setAttribute('aria-pressed', lang === 'fr'); $('#l-en').setAttribute('aria-pressed', lang === 'en');
  for (const [i, k] of [['z-in', 'zin'], ['z-out', 'zout'], ['z-all', 'zall']]) $('#' + i).setAttribute('aria-label', tr(T[k])), $('#' + i).title = tr(T[k]);
  const p = $('#z-play'); p.innerHTML = playing ? '<svg viewBox="0 0 20 20"><path d="M7 4v12M13 4v12"/></svg>' : '<svg viewBox="0 0 20 20"><path d="M6 4l10 6-10 6z"/></svg>'; p.title = tr(playing ? T.pause : T.play); p.setAttribute('aria-label', p.title);
  const two = cmp() ? [home(), CH.id] : A.now?.[CH.id] ? [CH.id, A.now[CH.id]] : [];
  $('#views').innerHTML = `${isC() ? `<button class="chip" data-leave>← ${esc(tr(K.back)(mapName(from?.h || A.fam[0].c[0])))}</button>${(w => w && `<div class="seg" role="group" aria-label="${tr(K.wayL)}">${w}</div>`)(['out', 'in', 'via'].filter(k => R.some(r => k === (passes(r) ? 'via' : r.o === CH.co ? 'out' : 'in'))).map(k => `<button data-way="${k}" aria-pressed="${way.has(k)}">${tr(k === 'via' ? K.transit : T[k])}</button>`).join(''))}` : ''}${two.length ? `<div class="seg" role="group" aria-label="${tr(T.c_year)}">${two.map((c, i) => `<button data-year="${c}" aria-pressed="${c === CH.id}">${i ? esc(tr(A.n[c])) : '2025'}</button>`).join('')}</div>` : ''}${MADE.length ? `<div class="seg" role="group" aria-label="${tr(T.viewL)}"><button data-make="0" aria-pressed="${!make}">${tr(T.flows)}</button><button data-make="1" aria-pressed="${make}">${tr(T.output)}</button></div>` : ''}<div class="seg places" role="group" aria-label="${tr(T.pl_l)}"><span>${tr(T.pl)}</span>${layers().map(k => `<button data-lay="${k}" aria-pressed="${lay.has(k)}"><svg viewBox="0 0 12 12" aria-hidden="true" class="i-${k}"><path d="${ICON[k]}"/></svg>${layName(k)}</button>`).join('')}</div>${ship ? `<button class="chip" data-clear>${esc(tr(T.only)(tr(FL.find(f => f.id === ship).n)))}</button>` : ''}`;
  limits(); note(); room();
}
/* how many routes of each product are drawn, from the largest */
const STEPS = [3, 5, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100];
const most = () => Math.max(...ST.map(s => R.filter(r => r.s === s && !leg(r)).length)), steps = () => { const m = most(); return STEPS.filter(n => n < m).concat(m); };
function limits() {
  const a = steps(), i = a.findIndex(n => n >= lim), all = i < 0 || i === a.length - 1 && lim >= a[i], x = $('#l-n'), one = Math.min(MAIN, a.at(-1));
  $('#lim').hidden = make || !!ship || a.length < 3; $('#lim').setAttribute('aria-label', tr(T.lim.aria)); x.setAttribute('aria-label', tr(T.lim.aria));
  const less = s => esc(s).replace(/ (.*)/, '<u> $1</u>'); $('#l-main').innerHTML = less(tr(T.lim.main)); $('#l-all').innerHTML = less(tr(T.lim.all)); $('#l-main').setAttribute('aria-pressed', !all && lim === one); $('#l-all').setAttribute('aria-pressed', all);
  x.max = a.length - 1; x.value = all ? a.length - 1 : i; const t = all ? tr(T.lim.every)(R.filter(r => !leg(r)).length) : tr(isF() ? T.lim.perF : cmp() ? T.c_per : isC() ? K.per : T.lim.per)(lim); $('#l-out').innerHTML = all ? esc(t) : less(t); x.setAttribute('aria-valuetext', t);
}
function limit(n) { lim = n >= most() ? Infinity : n; store.set('atlas-lim', lim === Infinity ? 'all' : lim); if (sel) { sel = null; hist = []; address(); } weigh(); heads(); render(); }
/* a short legend, only for the signs that the switches above the map do not already show */
const LEG = { store: '<path d="M10.4 3V9C10.4 11.6 19.6 11.6 19.6 9V3C19.6 .4 10.4 .4 10.4 3z" stroke="none" fill="var(--map-ink)"/><path d="M10.4 3C10.4 5.4 19.6 5.4 19.6 3" stroke-width="1.2" stroke="var(--bg)" fill="none"/>', feed: '<path d="M1 6H29" stroke="var(--map-soft)" stroke-width="4.4"/><path d="M1 6H29" stroke="var(--land)" stroke-width="1.6"/>', pipe: '<path d="M1 6H29" stroke-width="5"/><path d="M1 6H29" stroke="var(--land)" stroke-width="1.8"/>', land: '<path d="M1 6H29" stroke-width="3" stroke-dasharray="5 4"/>', in: '<circle cx="15" cy="6" r="3.4" stroke-width="3" fill="var(--bg)"/>', dep: '<path d="M15 1.6L20.4 10.4H9.6z" stroke-width="1.8" fill="var(--bg)"/>', stop: '<path d="M9.8 1.4H20.2V10.8H9.8z" stroke-width="1.8" fill="var(--bg)"/><path d="M9.8 10.8L20.2 1.4" stroke-width="1.6"/>', build: '<path d="M9.8 1.4H20.2V10.8H9.8z" stroke-width="1.7" stroke-dasharray="2.5 2" fill="var(--bg)"/>', was: '<path d="M1 6H29" stroke="#bd8878" stroke-width="8"/>' };
function note() {
  const drawn = R.filter(shown), k = [cmp() && 'was', !making() && drawn.some(r => r.g === 'pip') && 'pipe', pipesHere().length && 'feed', !making() && drawn.some(r => r.g === 'lnd') && 'land', !making() && lay.has('port') && (!isC() || spots(lit()).some(s => s.k === 'lng_in' || s.k === 'port' && !s.out.length)) && 'in', making() && lay.has('mine') && extra().length && 'dep'].filter(Boolean), has = lay.size ? new Set(spots(lit()).map(look)) : new Set(); for (const x of ['stop', 'build']) if (has.has(x)) k.push(x); if (isC() && has.has('dep')) k.push('dep'); if (isC() && lay.has('plant') && CH.Z.some(z => z.k === 'store' && z.s.some(s => on[s]))) k.unshift('store'); const less = isC() && lay.size ? SPR.less : 0;
  $('#note').hidden = !k.length && !less; $('#note').innerHTML = k.map(x => `<span><svg viewBox="0 0 30 12" aria-hidden="true">${LEG[x]}</svg>${tr(isC() && x === 'dep' ? K.depL : T.leg[x])}</span>`).join('') + (less ? `<span><b>${tr(K.closer)(less)}</b></span>` : ''); if (W) room();
}
function fleet() {
  const el = $('#fleet'), G = groups(), w = el.clientWidth, thin = f => f.id === 'lnd' || f.id === 'pip', L = f => thin(f) ? 149 : SHIP[f.id].L + 8, min = f => ({ ppmx: 94, box: 112, lnd: 92, cst: 80, ror: 62, afra: 92, ctk: 92, lng: 88, pip: 80 })[f.id] || 80, wd = (f, k) => Math.max(min(f), L(f) * k) + 14, T1 = k => sum(G.map(f => wd(f, k)));
  let k = .6; while (k > .32 && T1(k) > w) k -= .01; if (T1(k) > w) k = .4;
  const up = 45 * k, low = 22 * k; el.className = ship ? 'some' : '';
  el.innerHTML = G.map(f => { const l = R.filter(r => r.g === f.id), m = ST.filter(s => l.some(r => r.s === s)), kk = thin(f) ? k * 2.4 : k;
    return `<button data-f="${f.id}" aria-pressed="${ship === f.id}" title="${esc(tr(f.n))}" style="--wl:${8 + up}px;--wd:${low + 2}px;--w:${Math.round(wd(f, k))}px"><span class="dock" style="height:${up + low}px">${shipSVG(f.id, kk, { pad: 0, top: up / kk, low: low / kk })}</span><span class="txt"><b>${esc(cap(tr(f.s)))}</b><span>${m.map(s => `<i style="--c:var(--${s})"></i>`).join('')}${mass(sum(l.filter(r => !leg(r)).map(r => cmp() ? r.now : r.kt)))}</span></span></button>`; }).join('');
}
function setShip(id) { ship = ship === id ? null : id; sel = null; hist = []; if (ship) { tab = 'home'; make = false; } weigh(); fleet(); heads(); render(true); if (ship) fit(R.filter(shown)); else go(start()); address(); }
$('#fleet').addEventListener('click', e => { const b = e.target.closest('button'); if (b) setShip(b.dataset.f); });
$('#stages').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const s = b.dataset.s; on[s] = !on[s]; if (!ST.some(k => on[k])) ST.forEach(k => on[k] = true); if (sel) { sel = null; hist = []; address(); } weigh(); heads(); render(); $('#s-' + s).focus(); });
$('#l-main').onclick = () => limit(MAIN); $('#l-all').onclick = () => limit(Infinity); $('#l-n').addEventListener('input', e => limit(steps()[+e.target.value]));
$('#views').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if ('leave' in b.dataset) leave(); else if (b.dataset.way) { const k = b.dataset.way; way.has(k) ? way.delete(k) : way.add(k); if (!R.some(r => way.has(passes(r) ? 'via' : r.o === CH.co ? 'out' : 'in'))) way.add('out').add('in').add('via'); if (sel) { sel = null; hist = []; address(); } weigh(); heads(); render(); } else if (b.dataset.year) location.hash = b.dataset.year; else if (b.dataset.make) show(b.dataset.make === '1'); else if (b.dataset.lay) { const k = b.dataset.lay; lay.has(k) ? lay.delete(k) : lay.add(k); visit.set('atlas-layers', [...lay].join(',')); loadSites(); heads(); dirty = true; $(`#views [data-lay=${k}]`).focus(); } else setShip(ship); });
function show(m) { make = m && MADE.length > 0; tab = 'home'; if (make) loadRes(); if (sel || ship) { sel = ship = null; hist = []; weigh(); fleet(); go(whole()); } heads(); render(true); address(); }
$('#z-in').onclick = () => zoom(1.5); $('#z-out').onclick = () => zoom(1 / 1.5); $('#z-all').onclick = () => { const there = isC() && Math.abs(view.k - home4().k) < .02; if (sel) { sel = null; hist = []; render(true); address(); } go(there ? whole() : start()); };
$('#z-play').onclick = () => { playing = !playing; heads(); };
for (const l of ['fr', 'en']) $('#l-' + l).onclick = () => { lang = l; store.set('atlas-lang', l); nav(); heads(); fleet(); render(); if (l === 'fr' && !FRD) french().then(again); };

/* ---------- search ---------- */
const plain = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const q = $('#q'), hits = $('#hits');
q.addEventListener('focus', () => loadLocal().then(() => q.value && q.dispatchEvent(new Event('input'))));
q.addEventListener('input', () => {
  const v = plain(q.value.trim()); if (v.length < 2) { hits.innerHTML = ''; return; } const out = [], seen = new Set();
  for (const [id, n] of Object.entries(A.n)) if (n.some(x => plain(x).includes(v))) out.push([0, `<button data-go="${id}">${esc(tr(n))}<small>${esc(tr(A.fam.find(f => f.c.some(c => c === id || A.now?.[c] === id)).n))}</small></button>`]);
  const way2 = ['en', 'fr'].map(l => new Intl.DisplayNames([l], { type: 'region' })), ids = {}; for (const x of IX) for (const c of new Set([x[2], x[3]])) ids[c] = (ids[c] || 0) + 1;
  for (const id in PL.c) { const names = [country(id), ...way2.map(d => d.of(id))]; if (!names.some(n => plain(n || '').includes(v))) continue; out.push([plain(names[0]).startsWith(v) ? 0 : 1, `<button data-go="co-${id.toLowerCase()}">${esc(names[0])}<small>${ids[id] ? tr(T.routesN)(ids[id]) : ''}</small></button>`]); }
  for (const f of groups()) if (f.n.some(n => plain(n).includes(v)) || R.some(r => r.g === f.id && T.cls[r.cls].some(n => plain(n).includes(v)))) out.push([1, `<button data-f="${f.id}">${esc(tr(f.n))}<small>${tr(T.tabs.ships)}</small></button>`]);
  for (const z of sitesHere().concat(portsHere())) { const names = [].concat(z.n); if (names.some(n => plain(n).includes(v)) && !seen.has(z.i)) { seen.add(z.i); out.push([z.k === 'port' ? 2.5 : plain(tr(z.n)).startsWith(v) ? .5 : 2, `<button data-s="${z.i}">${esc(tr(z.n))}<small>${z.k === 'port' ? tr(T.s_port) : esc(tr(SI.words[z.nm]))}, ${esc(country(landOf(z)))}</small></button>`]); } }
  for (const p of CH.id === 'oil' || isC() ? PP : []) if (p.n.some(n => plain(n).includes(v))) out.push([2, `<button data-p="${p.id}">${esc(tr(p.n))}<small>${tr(K.pipe)}</small></button>`]);
  for (const c in SI?.sites || {}) if (c !== CH.id) for (const z of SI.sites[c]) if (!seen.has(z.i) && [].concat(z.n).some(n => plain(n).includes(v))) { seen.add(z.i); out.push([3, `<button data-go="${c}-s-${z.i}">${esc(tr(z.n))}<small>${esc(tr(SI.words[z.nm]))}, ${esc(country(z.c))}</small></button>`]); }
  if (LC) for (const c in LC.c) if (c !== CH.co) for (const z of LC.c[c]) if ([].concat(z.n).some(n => plain(n).includes(v))) out.push([plain(tr(z.n)).startsWith(v) ? 2.9 : 3.1, `<button data-go="co-${c.toLowerCase()}-s-${z.i}">${esc(cap(tr(z.n)))}<small>${esc(tr(LC.w[LC.k[z.k][2]]))}, ${esc(country(c))}</small></button>`]);
  hits.innerHTML = out.length ? out.sort((a, b) => a[0] - b[0]).slice(0, 9).map(x => x[1]).join('') : `<button disabled>${tr(T.none)}</button>`;
});
q.addEventListener('keydown', e => { if (e.key === 'Enter') hits.querySelector('button:not([disabled])')?.click(); if (e.key === 'Escape') { q.value = ''; hits.innerHTML = ''; } if (e.key === 'ArrowDown') { hits.querySelector('button')?.focus(); e.preventDefault(); } });
hits.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || b.disabled) return; hits.innerHTML = ''; q.value = ''; if (b.dataset.go) { if (/^co-..-s-/.test(b.dataset.go)) { if (!isC()) from = { h: location.hash.slice(1) || CH.id, v: { ...view } }; location.hash = b.dataset.go; } else if (/^co-/.test(b.dataset.go)) { if (b.dataset.go.slice(3).toUpperCase() !== CH.co) enter(b.dataset.go.slice(3).toUpperCase()); } else location.hash = b.dataset.go; } else if (b.dataset.p) open('p', b.dataset.p); else if (b.dataset.f) { ship = null; setShip(b.dataset.f); } else open('s', b.dataset.s); });
document.addEventListener('click', e => { if (!e.target.closest('.tools')) hits.innerHTML = ''; });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && sel && !e.target.closest('.tools')) close(); });

/* ---------- data ---------- */
const ver = document.documentElement.dataset.v, get = f => fetch('data/' + f + (ver ? '?v=' + ver : '')).then(r => { if (!r.ok) throw new Error(f); return r.json(); });
/* prices, freight, straits and news of the day. The map works without them */
const today = f => fetch(f, { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null), again = () => { if (TD && CH) { for (const c of Object.values(got)) c.E = null; dirty = true; render(); } };
const waitT = today('today.json').then(d => { TD = d; return french(); }).then(again);
/* the French of the news of the day, read only when it is asked for. Each text becomes a pair, as in the files of the map */
let FRD = null;
async function french() {
  if (FRD || lang !== 'fr' || !TD) return; FRD = await today('fr.json') || {};
  const two = s => FRD[s] ? [s, FRD[s]] : s; for (const e of TD.news?.map || []) { for (const k of ['t', 'x', 'at']) if (e[k]) e[k] = two(e[k]); for (const p of e.push || []) for (const k of ['s', 'w']) if (p[k]) p[k] = two(p[k]); }
}
function readWorld(t) {
  const [kx, ky] = t.transform.scale, [ox, oy] = t.transform.translate, arcs = t.arcs.map(a => { let x = 0, y = 0; return a.map(([dx, dy]) => [(x += dx) * kx + ox, -my((y += dy) * ky + oy)]); });
  const ring = ids => { let s = '', last = null; ids.forEach((i, n) => { const a = i < 0 ? arcs[~i].slice().reverse() : arcs[i]; a.forEach((p, j) => { if (n && !j) return; const x = last === null ? p[0] : p[0] + 360 * Math.round((last - p[0]) / 360); last = x; s += (s ? 'L' : 'M') + x.toFixed(2) + ' ' + p[1].toFixed(2); }); }); return s + 'z'; };
  return t.objects.c.geometries.filter(g => g.arcs).map(g => ({ id: g.id, p: new Path2D((g.type === 'Polygon' ? [g.arcs] : g.arcs).map(p => p.map(ring).join('')).join('')) }));
}
function readSea(d) {
  return d.c.map(([f, land, ...v]) => { const x = [], y = []; let a = 0, b = 0; for (let i = 0; i < v.length; i += 2) { a += v[i]; b += v[i + 1]; x.push(a / 100); y.push(my(b / 100)); } const n = [], N = x.length; for (let i = 0; i < N; i++) { const i0 = Math.max(0, i - 1), i1 = Math.min(N - 1, i + 1), dx = x[i1] - x[i0], dy = y[i1] - y[i0], h = Math.hypot(dx, dy) || 1; n.push(-dy / h, -dx / h); } return { x, y, n: { b: n, s1: n, s2: n, s3: n, s4: n }, f, land, x0: Math.min(...x), x1: Math.max(...x), y0: Math.min(...y), y1: Math.max(...y) }; });
}
/* the colours of a lane run side by side. Where pieces of a lane meet, each colour is shifted by one common amount, so that its line stays whole */
function join(c) {
  const key = (h, e) => { const i = e ? h.x.length - 1 : 0; return (((h.x[i] % 360) + 540) % 360 - 180).toFixed(1) + ' ' + h.y[i].toFixed(1); };
  for (const s of c.ST) if (c.S[s].o) {
    const kt = new Map(), stop = new Map(), node = new Map(), add = (m, k, v) => m.set(k, (m.get(k) || 0) + v);
    for (const r of c.R) if (r.s === s) for (const p of [r.p]) { const w = r.kt || 1; for (const z of p) add(kt, Math.abs(z) - 1, w); for (const [z, e] of [[p[0], p[0] < 0], [p.at(-1), p.at(-1) > 0]]) add(stop, key(c.chains[Math.abs(z) - 1], e), w); }
    for (const [k, w] of kt) for (const e of [0, 1]) { const h = c.chains[k], i = e ? h.x.length * 2 - 2 : 0, q = key(h, e), v = node.get(q) || [0, 0, 0]; v[0] += h.f * h.n.b[i] * w; v[1] += h.f * h.n.b[i + 1] * w; v[2] += w; node.set(q, v); }
    for (const k of kt.keys()) {
      const h = c.chains[k], N = h.x.length, m = h.n.b.slice();
      for (const e of [0, N - 1]) { const q = key(h, e), v = node.get(q), z = (stop.get(q) || 0) > v[2] / 4 ? 0 : h.f / v[2], far = i => Math.hypot(h.x[i] - h.x[e], h.y[i] - h.y[e]), span = Math.min(2.6, far(N - 1 - e)) || 1; for (let i = 0; i < N; i++) { const u = Math.min(1, far(i) / span); m[i * 2] = v[0] * z * (1 - u) + m[i * 2] * u; m[i * 2 + 1] = v[1] * z * (1 - u) + m[i * 2 + 1] * u; } }
      h.n[s] = m;
    }
  }
}
async function fetchChain(id) {
  if (got[id]) return got[id]; const { page, routes, sea, news } = await file(id);
  return got[id] = build(id, page, routes, news, readSea(sea));
}
function build(id, page, routes, news, chains, more = {}) {
  const c = { id, page, R: routes, NEWS: news, chains, byId: {}, ST: page.st.map(s => s.k), S: {}, cache: new Map(), lw: more.co ? r => (r.w || 2e-5) * 1e6 : r => r.kt, ...more };
  page.st.forEach((s, i) => c.S[s.k] = { ...s, o: i - (page.st.length - 1) / 2 });
  c.R.sort((a, b) => b.kt - a.kt); c.R.forEach((x, i) => { c.byId[x.id] = x; x.ph = (i * .618) % 1; }); join(c);
  const weight = r => page.type === 'freight' ? r.kt * r.nm : page.cmp ? Math.abs(r.now - r.was) : c.lw(r); for (const s of c.ST) { let i = 0; c.R.filter(r => r.s === s).sort((a, b) => weight(b) - weight(a)).forEach(r => { r.rk = !more.co && (r.dom || r.hub) ? i : i++; }); }      // such a leg comes with the trades of its size
  const lane = new Map(); c.R.forEach(r => r.p.forEach(z => { const k = Math.abs(z) + r.s; lane.set(k, (lane.get(k) || 0) + c.lw(r)); })); const kts = [...lane.values()].sort((a, b) => b - a), top = kts[0], cum = sum(kts); let acc = 0, mid = top; for (const v of kts) { acc += v; if (acc > cum * .5) { mid = v; break; } } c.scale = Math.max(top || 1, mid * 5, more.co ? 1e5 : 0) * (page.cmp ? .4 : 1);      // in a country, a line of full width is at least a tenth of world output
  const M = page.make; c.MADE = M ? Object.entries(M.p).filter(e => PL.c[e[0]]).sort((a, b) => wt(M, b[1]) - wt(M, a[1])) : []; c.top = M ? Math.max(...c.MADE.flatMap(e => Object.entries(e[1]).map(([s, v]) => v / M.per[s]))) : 1;
  c.far = [Math.min(-200, ...c.chains.map(h => h.x0)), Math.max(200, ...c.chains.map(h => h.x1))];
  return got[id] = c;
}
const wt = (M, d) => sum(Object.entries(d).map(([s, v]) => v / M.per[s]));
async function use(id, quiet) {
  if (CH?.id === id) return; const c = await (/^co-/.test(id) ? countryChain(id.slice(3).toUpperCase()) : fetchChain(id)), first = !CH; if (c.page.cmp) sortBy = 'w'; else if (CH?.page.cmp) sortBy = 'kt'; CH = c; ({ R, byId, NEWS, chains, ST, S, MADE } = c); c.sea = sum(R.filter(r => !r.hub).map(atSea));
  for (const s of ST) on[s] = true; way.add('out').add('in').add('via'); ship = sel = hover = null; hist = []; tab = 'home'; make = false; MK.route = isF() ? MK.route : null; tip.style.display = 'none';
  if (first) { $('#wait').remove(); size(); Object.assign(view, start()); } nav(); weigh(); heads(); fleet(); size(); if (first) Object.assign(view, start()); else go(start()); if (!quiet) { render(true); address(); }
}
(async () => {
  $('#wait').textContent = tr(T.loading);
  try {
    let w; [A, IX, PL, FR, w] = await Promise.all(['atlas.json', 'index.json', 'places.json', 'market.json', 'world.json'].map(get)); world = readWorld(w); paint();
    if (lay.size) loadSites(); await fromHash(); requestAnimationFrame(frame);
    new ResizeObserver(() => { const w0 = W, at0 = !fly && Math.abs(view.k - start().k) < .02; size(); if (at0 || !w0) Object.assign(view, start()); clampView(); fleet(); room(); drawBase(); drawTop(); }).observe(box);
    addEventListener('hashchange', () => { if (location.hash.slice(1) !== here) fromHash(); });
    document.fonts?.ready.then(() => { dirty = true; room(); }); places().then(() => { heads(); render(); }).catch(() => { }); facts().then(() => { render(); file('all').catch(() => { }); loadLocal(); }).catch(() => { });      // the country pages are ready before the first click
  } catch (e) { console.error(e); const w = $('#wait'); if (w) w.textContent = tr(T.fail); }
})();
}
