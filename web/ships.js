/* Ship drawings. Everything is in metres, bow to the right, y = 0 at the waterline, y grows upwards.
   Each ship returns SVG path strings by layer, so the page and the map canvas can share them. */
{
const r = n => Math.round(n * 10) / 10;
const box = (x, y, w, h) => `M${r(x)} ${r(-y)}h${r(w)}v${r(-h)}h${r(-w)}z`;          // x, base y, width, height
const poly = pts => 'M' + pts.map(p => `${r(p[0])} ${r(-p[1])}`).join('L') + 'z';

/* hull with raked bow, bulb, transom stern and a raised forecastle */
function hull(L, T, F, { bulb = true, fc = 2.6, blunt = 0 } = {}) {
  const top = `M${r(L * .012)} ${r(-F)}L${r(L * .018)} 0H${r(L * (bulb ? .972 : .982))}L${r(L - blunt)} ${r(-F - fc)}H${r(L * .945)}L${r(L * .935)} ${r(-F)}z`;
  const b = Math.min(T * .5, L * .03);
  const low = bulb
    ? `M${r(L * .018)} 0L${r(L * .03)} ${r(T * .35)}L${r(L * .075)} ${r(T)}H${r(L * .955)}Q${r(L * .992)} ${r(T)} ${r(L * .992)} ${r(T * .68)}Q${r(L * .99)} ${r(T * .42)} ${r(L * .968)} ${r(T * .36)}L${r(L * .972)} 0z`
    : `M${r(L * .018)} 0L${r(L * .03)} ${r(T * .4)}L${r(L * .08)} ${r(T)}H${r(L * .95)}L${r(L * .982)} 0z`;
  return { top, low, b };
}
/* living quarters, bridge wings and funnel at the stern */
function house(L, F, h, w) {
  const x = L * .055;
  return box(x, F, w, h) + box(x - w * .12, F + h, w * 1.18, h * .16) + box(x + w * .3, F + h * 1.16, w * .12, h * .3);
}
const funnel = (L, F, h, w) => poly([[L * .028, F], [L * .028 + w, F], [L * .028 + w * .92, F + h], [L * .028 + w * .16, F + h]]);

function bulker({ L, T, F, holds, cranes = 0, hh = 21, hw = 15 }) {
  const h = hull(L, T, F), a = L * .135, b = L * .925, gap = L * .012, w = (b - a) / holds;
  let hatch = '', gear = '';
  for (let i = 0; i < holds; i++) hatch += box(a + i * w + gap, F, w - 2 * gap, 2.6);
  for (let i = 0; i < cranes; i++) {
    const x = a + (i + 1) * w;
    gear += box(x - 1.5, F, 3, 14) + box(x - 2.4, F + 14, 4.8, 4) + poly([[x + 1, F + 16.4], [x + 1, F + 18], [x + w * .86, F + 15.2], [x + w * .86, F + 14.2]]);
  }
  return { L, T, H: F + hh * 1.5, hull: h.top, low: h.low, deck: hatch, house: house(L, F, hh, hw) + funnel(L, F, hh * .82, L * .02), gear };
}
function boxship({ L, T, F }) {
  const h = hull(L, T, F, { fc: 4 }); let cargo = '';
  const bay = L * .0345, hgt = [5, 6, 7, 7, 7, 7, 7, 7, 0, 7, 7, 7, 7, 7, 7, 0, 7, 7, 7, 6, 6, 5, 4];
  hgt.forEach((n, i) => { for (let k = 0; k < n; k++) cargo += box(L * .06 + i * bay * 1.13, F + k * 2.6 + .3, bay * .98, 2.2); });
  const xb = L * .06 + 15 * bay * 1.13, xf = L * .06 + 8 * bay * 1.13;
  return { L, T, H: F + 34, hull: h.top, low: h.low, deck: '', cargo, gear: '',
    house: box(xb + .5, F, bay * .9, 28) + box(xb - 1, F + 28, bay * 1.15, 3) + box(xf + 1, F, bay * .8, 24) + box(xf + 2.4, F + 24, bay * .45, 4) };
}
function roro({ L, T, F }) {
  const h = hull(L, T, F, { fc: 1.5 }); let rot = '';
  [.3, .52, .74].forEach(p => { rot += box(L * p, F + 8, 3.6, 21) + box(L * p - 1, F + 29, 5.6, 1.2); });
  return { L, T, H: F + 31, hull: h.top, low: h.low, deck: box(L * .1, F, L * .8, 8), gear: rot,
    house: box(L * .86, F + 8, L * .07, 8) + box(L * .855, F + 16, L * .085, 2) + poly([[L * .012, F - 4], [L * .012, F + 7], [-L * .035, 1.2], [-L * .028, .4]]) };
}
function coaster({ L, T, F }) {
  const h = hull(L, T, F, { fc: 2 });
  return { L, T, H: F + 17, hull: h.top, low: h.low, deck: box(L * .2, F, L * .7, 2.2), gear: '',
    house: box(L * .05, F, L * .1, 10) + box(L * .04, F + 10, L * .12, 2.2) + box(L * .09, F + 12.2, 1, 4) };
}
function bundles({ L, T, F }) {                       /* metal in the hold, hatches open, bundles shown on the hatch line */
  const s = bulker({ L, T, F, holds: 5, cranes: 4, hh: 19, hw: 13 }); let c = '';
  const a = L * .135, w = (L * .925 - a) / 5;
  for (let i = 0; i < 5; i++) for (let k = 0; k < 5; k++) c += box(a + i * w + L * .02 + k * (w - L * .04) / 5, F + 2.8, (w - L * .04) / 5 - 1, 2.6);
  s.cargo = c; return s;
}
function land() {                                     /* locomotive, two wagons, then a truck, drawn at the same scale */
  const w = x => box(x, 1.1, 13, 1.1) + box(x + .4, 2.2, 5.6, 2.2) + box(x + 6.8, 2.2, 5.6, 2.2);
  const wheel = xs => xs.map(x => `M${r(x - .55)} -.55a.55 .55 0 1 0 1.1 0a.55 .55 0 1 0 -1.1 0z`).join('');
  return { L: 62, T: 0, H: 5, hull: box(28, 1.1, 18, 1.2) + poly([[28, 2.3], [28, 4.4], [43.5, 4.4], [46, 2.8], [46, 2.3]]), low: '', deck: '', gear: wheel([2, 4, 10, 12, 16, 18, 24, 26, 30, 32.4, 41, 43.4, 50.6, 52, 53.4, 58.6]),
    house: w(0) + w(14), cargo: box(48.6, 1, 9.4, 2.9) + poly([[58.4, .9], [58.4, 3.6], [60.2, 3.6], [61.2, 2.2], [61.2, .9]]) };
}
/* tanker, pipes along the deck, a hose crane amidships, vent posts */
function tanker({ L, T, F, hh = 24, hw = 16 }) {
  const h = hull(L, T, F, { fc: 2 }), a = L * .15, b = L * .925, m = L * .53;
  let vents = ''; for (let i = 1; i < 8; i++) vents += box(a + (b - a) * i / 8, F, 1.1, 5);
  return { L, T, H: F + hh * 1.5, hull: h.top, low: h.low, deck: box(a, F + 1.2, b - a, 1.5) + box(m - L * .022, F, L * .044, 3.4),
    house: house(L, F, hh, hw) + funnel(L, F, hh * .82, L * .022), gear: vents + box(m - 1, F, 2.2, 13) + poly([[m, F + 11.6], [m, F + 13], [m + L * .06, F + 9.4], [m + L * .06, F + 8.4]]) };
}
/* LNG carrier with membrane tanks under a raised deck */
function lng({ L, T, F }) {
  const h = hull(L, T, F, { fc: 3 }), a = L * .165, b = L * .9; let domes = '';
  for (let i = 0; i < 4; i++) domes += box(a + (b - a) * (i + .2) / 4, F + 7.4, 5, 4.6) + box(a + (b - a) * (i + .2) / 4 + 7, F + 7.4, 2, 7.5);
  return { L, T, H: F + 44, hull: h.top, low: h.low, deck: '', cargo: poly([[a - 3, F], [a + 2, F + 7.4], [b - 6, F + 7.4], [b + 6, F]]), gear: domes + box(a + 6, F + 8.6, b - a - 18, 1.1),
    house: house(L, F, 29, 18) + funnel(L, F, 25, L * .022) };
}
/* large LPG carrier, round deck tanks */
function lpg({ L, T, F }) {
  const h = hull(L, T, F, { fc: 2.4 }), a = L * .16, b = L * .92, cyl = (x, w) => `M${r(x + 3)} ${r(-F - 2)}h${r(w - 6)}a3 3 0 0 0 0 -6h${r(-w + 6)}a3 3 0 0 0 0 6z`;
  return { L, T, H: F + 36, hull: h.top, low: h.low, deck: '', cargo: cyl(L * .6, 24) + cyl(L * .72, 24), gear: box(a, F + 1, b - a, 1.4) + box(L * .3, F, 3, 10) + box(L * .45, F, 14, 5.4) + box(L * .52, F, 2, 12),
    house: house(L, F, 23, 15) + funnel(L, F, 19, L * .022) };
}
function pipe() {                                     /* a pipeline on its supports with a valve, same scale as the train */
  const leg = x => box(x, 0, .7, 2.4) + box(x - .8, 2.2, 2.3, .4);
  return { L: 62, T: 0, H: 5.4, hull: box(0, 2.6, 24, 1.5) + box(29, 2.6, 33, 1.5), low: '', deck: '', gear: [3, 13, 22, 31, 41, 51, 59].map(leg).join(''),
    house: box(24, 2.2, 5, 2.3) + box(26.1, 4.5, .8, 1.1), cargo: box(24.6, 5.4, 3.8, .55) };
}
window.SHIPS = {
  cape: bulker({ L: 299.9, T: 18.4, F: 6.8, holds: 9, hh: 25, hw: 17 }),
  ppmx: bulker({ L: 235, T: 13.4, F: 6.4, holds: 7, hh: 22, hw: 15 }),
  pmx: bulker({ L: 229, T: 14.4, F: 5.8, holds: 7, hh: 21, hw: 15 }),
  smx: bulker({ L: 200, T: 13.4, F: 5.4, holds: 5, cranes: 4, hh: 20, hw: 14 }),
  hdy: bulker({ L: 180, T: 10.5, F: 5, holds: 5, cranes: 4, hh: 19, hw: 13 }),
  cst: coaster({ L: 108, T: 7, F: 3.2 }),
  bbk: bundles({ L: 180, T: 10.5, F: 5 }),
  box: boxship({ L: 366, T: 15, F: 14 }),
  ror: roro({ L: 129, T: 6.2, F: 5.5 }),
  lnd: land(),
  vloc: bulker({ L: 362, T: 23, F: 7.4, holds: 7, hh: 28, hw: 18 }),
  vlcc: tanker({ L: 333, T: 21.5, F: 8.4, hh: 29, hw: 19 }),
  szmx: tanker({ L: 274, T: 17, F: 7.2, hh: 26, hw: 17 }),
  afra: tanker({ L: 250, T: 15, F: 6.8, hh: 25, hw: 16 }),
  lr1: tanker({ L: 228, T: 14.2, F: 6.4, hh: 23, hw: 15 }),
  mr: tanker({ L: 183, T: 12.8, F: 6.2, hh: 21, hw: 13 }),
  ctk: tanker({ L: 120, T: 7.6, F: 4, hh: 14, hw: 10 }),
  lng: lng({ L: 295, T: 11.9, F: 14.5 }),
  lpg: lpg({ L: 230, T: 11.9, F: 10.2 }),
  pip: pipe()
};
/* one svg element, k = pixels per metre */
window.shipSVG = (id, k, opt = {}) => {
  const s = SHIPS[id], pad = opt.pad ?? 4, top = (opt.top ?? s.H + 2), low = opt.low ?? s.T + 2, W = s.L + 2 * pad;
  return `<svg class="ship" width="${r(W * k)}" height="${r((top + low) * k)}" viewBox="${-pad} ${-top} ${r(W)} ${r(top + low)}" aria-hidden="true">
<path class="s-low" d="${s.low}"/><path class="s-house" d="${s.house}"/>${s.cargo ? `<path class="s-cargo" d="${s.cargo}"/>` : ''}<path class="s-deck" d="${s.deck}"/><path class="s-gear" d="${s.gear}"/><path class="s-hull" d="${s.hull}"/></svg>`;
};
}
