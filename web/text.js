/* Interface words, English first and French second. Texts about a chain, a route or an event live in data/. */
window.TEXT = {
  site: ['Commodity and freight atlas', 'Atlas des matières premières et du fret'],
  famL: ['Commodity families', 'Familles de matières premières'], pickL: ['Choose a commodity', 'Choisir une matière première'],
  search: ['Search', 'Chercher'],
  searchL: ['Search a country, a mine, a plant, a port, a ship or a commodity', 'Chercher un pays, une mine, une usine, un port, un navire ou une matière première'],
  none: ['Nothing found', 'Aucun résultat'],
  traded: ['on these routes', 'sur ces trajets'], nomake: ['no output by country', 'pas de production par pays'],
  tabs: { home: ['Overview', 'Ensemble'], routes: ['Routes', 'Trajets'], ships: ['Ships', 'Navires'], news: ['News', 'Actualité'], src: ['Sources', 'Sources'] },
  ftabs: { home: ['Overview', 'Ensemble'], rates: ['Rates', 'Taux'], calc: ['Voyage', 'Voyage'], ships: ['Ships', 'Navires'], news: ['News', 'Actualité'], src: ['Sources', 'Sources'] },
  c_year: ['Year', 'Année'], c_gone: ['stopped', 'à l’arrêt'], c_new: ['new', 'nouveau'], c_now: ['April to July 2026', 'd’avril à juillet 2026'], c_why: ['What changed', 'Ce qui a changé'], c_trips: ['Trips in these months', 'Voyages sur ces mois'], c_sort: ['Largest change', 'Plus gros changement'],
  c_from: [(a, b) => `${a}, it was ${b}`, (a, b) => `${a}, c’était ${b}`], c_then: [a => `${a} in 2025, nothing now`, a => `${a} en 2025, plus rien`], c_was: [a => `${a} a year earlier`, a => `${a} un an plus tôt`],
  c_side: [(a, b) => !a ? 'There was nothing in the same months of 2025.' : b ? `on the same months of 2025 (${a})` : `It was ${a} in the same months of 2025.`, (a, b) => !a ? 'Il n’y avait rien aux mêmes mois de 2025.' : b ? `par rapport aux mêmes mois de 2025 (${a})` : `C’était ${a} aux mêmes mois de 2025.`],
  c_per: [n => `${n} per colour`, n => `${n} par couleur`], c_pale: ['A pale red band is what the line carried in 2025.', 'Une bande rouge pâle est ce que la ligne portait en 2025.'],
  c_note: ['Percentages compare with the same months of 2025.', 'Les pourcentages comparent avec les mêmes mois de 2025.'],
  back: ['Back', 'Retour'], gone: ['page gone', 'page disparue'],
  viewL: ['What the map shows', 'Ce que montre la carte'], flows: ['Routes', 'Trajets'], output: ['Output', 'Production'],
  lim: { main: ['Main routes', 'Principaux trajets'], all: ['All', 'Tous'], aria: ['Number of routes drawn for each product', 'Nombre de trajets dessinés par produit'],
    per: [n => `${n} per product`, n => `${n} par produit`], perF: [n => `${n} per type of ship`, n => `${n} par type de navire`], every: [n => `all ${n}`, n => `les ${n}`],
    from: [k => `The smallest one drawn carries ${k}.`, k => `Le plus petit dessiné porte ${k}.`], few: [(n, m) => `${n} of ${m} routes`, (n, m) => `${n} trajets sur ${m}`],
    hid: [(n, h) => `The ${n} largest routes of each product. ${h} smaller ones are hidden.`, (n, h) => `Les ${n} plus gros trajets de chaque produit. ${h} plus petits sont masqués.`] },
  suez: ['Suez', 'Suez'],
  /* mines, fields, plants and ports */
  pl: ['Show', 'Afficher'], pl_l: ['Places shown on the map', 'Lieux montrés sur la carte'],
  places: {
    '': { mine: ['Mines', 'Mines'], plant: ['Smelters', 'Fonderies'], port: ['Ports', 'Ports'], route: ['Routes', 'Trajets'], news: ['News', 'Actualité'] },
    oil: { mine: ['Oil fields', 'Champs'], plant: ['Refineries', 'Raffineries'] }, gas: { mine: ['Gas fields', 'Champs'], port: ['LNG terminals, ports', 'Terminaux GNL, ports'] },
    steel: { plant: ['Steel works', 'Aciéries'] }, aluminium: { plant: ['Refineries, smelters', 'Raffineries, fonderies'] }, copper: { plant: ['Smelters, refineries', 'Fonderies, raffineries'] },
    nickel: { plant: ['Plants', 'Usines'] }, lithium: { plant: ['Plants', 'Usines'] }, uranium: { plant: ['Plants', 'Usines'] }, rare: { plant: ['Plants', 'Usines'] }
  },
  /* reserves in the ground */
  r_t: [n => `${n} reserves`, n => `Réserves, ${n.charAt(0).toLowerCase() + n.slice(1)}`], r_yr: [n => `${n} years of output`, n => `${n} ans de production`],
  r_not: [u => `The USGS gives no total for this country. The figures by place are in ${u}.`, u => `L’USGS ne donne pas de total pour ce pays. Les chiffres par lieu sont en ${u}.`],
  r_none: ['No published figure by place.', 'Pas de chiffre publié par lieu.'], r_zero: ['No published reserve.', 'Pas de réserve publiée.'], r_here: ['Reserve', 'Réserve'], r_here2: ['Resource', 'Ressource'], r_res: ['resource', 'ressource'], r_tag: ['of resources', 'de ressources'], r_more: [v => `more than ${v}`, v => `plus de ${v}`], r_all: ['all its reserves', 'toutes ses réserves'],
  r_by: ['Where they are. These are the places with a published figure.', 'Où elles sont. Ce sont les lieux qui ont un chiffre publié.'], r_k: ['resource, not a reserve', 'ressource, pas une réserve'], r_k2: ['proved and probable', 'prouvé et probable'],
  r_own: [v => `Under its own code only ${v} are reserves`, v => `Selon son propre code, ${v} seulement sont des réserves`], r_own2: [v => `The figure above counts resources too. Under its own code Australia only has ${v} in reserves.`, v => `Le chiffre ci-dessus compte aussi des ressources. Selon son propre code, l’Australie n’a que ${v} en réserves.`], r_part: [p => `${p} of the country`, p => `${p} du pays`],
  r_x: ['The places add up to more than the country total, because companies and states do not count in the same way.', 'La somme des lieux dépasse le total du pays, car les entreprises et les États ne comptent pas de la même façon.'],
  r_kind: [d => d ? `Reserve, figure of ${d}` : 'Reserve, year not given', d => d ? `Réserve, chiffre de ${d}` : 'Réserve, année non précisée'], r_kind2: [d => d ? `Resources, figure of ${d}` : 'Resources, year not given', d => d ? `Ressources, chiffre de ${d}` : 'Ressources, année non précisée'], r_kind3: [d => d ? `Proved and probable reserve, figure of ${d}` : 'Proved and probable reserve', d => d ? `Réserve prouvée et probable, chiffre de ${d}` : 'Réserve prouvée et probable'], r_src: ['Country total from', 'Total du pays d’après'], r_from: [n => `From ${n}`, n => `D’après ${n}`],
  dep_n: ['Deposit', 'Gisement'], dep: [['in production', 'en production'], ['stopped', 'à l’arrêt'], ['project', 'projet']],
  /* news with a place */
  ev: { p: ['production', 'production'], l: ['logistics', 'logistique'], d: ['policy', 'décision publique'], x: ['', ''] }, ev_r: ['Routes it touches', 'Trajets touchés'],
  g_day: ['ships a day', 'navires par jour'], g_less: [p => `${p}% fewer than a year earlier`, p => `${p} % de moins qu’un an plus tôt`], g_more: [p => `${p}% more than a year earlier`, p => `${p} % de plus qu’un an plus tôt`], g_none: ['Strait or canal', 'Détroit ou canal'],
  n_news: ['Yellow marks are news.', 'Les repères jaunes sont des actualités.'], n_res: ['Point at a country for its reserves.', 'Passez sur un pays pour voir ses réserves.'], n_dep: ['Hollow triangles are other deposits with a published reserve.', 'Les triangles creux sont d’autres gisements avec une réserve publiée.'],
  s_port: ['Port', 'Port'], s_out: [d => d ? `Output in ${d}` : 'Output, year not given', d => d ? `Production en ${d}` : 'Production, année non précisée'], s_cap: [d => d ? `Capacity, figure of ${d}` : 'Capacity, year not given', d => d ? `Capacité, chiffre de ${d}` : 'Capacité, année non précisée'],
  s_guess: ['No source confirms this port for these trades. It is the likely one.', 'Aucune source ne confirme ce port pour ces trajets. C’est le plus probable.'],
  s_load: ['Loads here', 'Charge ici'], s_unload: ['Unloads here', 'Décharge ici'], s_ships: ['Routes out of the country', 'Trajets au départ du pays'], s_gets: ['Routes that feed its plants', 'Trajets qui alimentent ses usines'],
  s_all: ['Mines, plants and terminals', 'Mines, usines et terminaux'], s_none: ['No route of this map starts or ends here.', 'Aucun trajet de cette carte ne part d’ici ou n’arrive ici.'],
  n_big: ['The bigger the mark, the bigger the site.', 'Plus le repère est grand, plus le site est gros.'], n_hole: ['A hollow circle only receives.', 'Un cercle creux ne fait que recevoir.'],
  /* share of world output */
  w_world: [p => `${p} of the world`, p => `${p} du monde`], w_most: [p => `at most ${p} of the world`, p => `au plus ${p} du monde`], w_h: ['World output behind the percentages', 'La production mondiale derrière les pourcentages'],
  w_p: ['A percentage is the tonnes of the route divided by what the world produced in 2025. The sign ≈ marks an estimate.', 'Un pourcentage est le tonnage du trajet divisé par ce que le monde a produit en 2025. Le signe ≈ marque une estimation.'],
  n_pc: ['Percentages are shares of world output.', 'Les pourcentages sont des parts de la production mondiale.'],
  zin: ['Zoom in', 'Zoomer'], zout: ['Zoom out', 'Dézoomer'], zall: ['Whole world', 'Monde entier'], play: ['Move the ships', 'Faire avancer les navires'], pause: ['Stop the ships', 'Arrêter les navires'],
  n_w: ['Width follows the tonnes of the whole year.', 'La largeur suit les tonnes de toute l’année.'], c_w: ['Width follows tonnage.', 'La largeur suit le tonnage.'], a_year: ['a year', 'par an'], of_year: [p => `${p} of a year`, p => `${p} d’une année`], n_l: ['Dashes go by train, truck or barge.', 'Les tirets passent par train, camion ou barge.'], n_p: ['Hollow lines are pipelines.', 'Les lignes creuses sont des pipelines.'], n_pl: ['Dashes go by train, truck or barge and hollow lines are pipelines.', 'Les tirets passent par train, camion ou barge et les lignes creuses sont des pipelines.'],
  n_s: [n => `One ship drawn is about ${n === 1 ? 'one' : n} at sea, with at least one on each route.`, n => `Un navire dessiné vaut environ ${n === 1 ? 'un navire' : n} en mer, avec au moins un par trajet.`],
  notef: [n => `The ${n} largest sea routes of the atlas, counted in tonnes times distance. One colour per type of ship.`, n => `Les ${n} plus gros trajets maritimes de l’atlas, comptés en tonnes fois distance. Une couleur par type de navire.`],
  loading: ['Loading the map', 'Chargement de la carte'], fail: ['The map data did not load. Please reload the page.', 'Les données de la carte ne se sont pas chargées. Rechargez la page.'],
  only: [s => `Only ${s}. Show all`, s => `${s} seulement. Tout afficher`],
  here: ['Passing here', 'Passent ici'], more: [n => `and ${n} more`, n => `et ${n} autres`],
  routesN: [n => `${n} route${n > 1 ? 's' : ''}`, n => `${n} trajet${n > 1 ? 's' : ''}`],

  /* overview */
  perT: ['a tonne, 2025 average', 'la tonne, moyenne 2025'],
  h_day: [n => `About ${n} ships at sea on an average day`, n => `Environ ${n} navires en mer un jour moyen`],
  p_day: ['Loaded ships on the routes of this map in 2025. This is an estimate from tonnage, cargo size and distance. Containers are not counted. The list gives what they carry and its share of a year of world output.', 'Navires chargés sur les trajets de cette carte en 2025. C’est une estimation à partir du tonnage, de la cargaison et de la distance. Les conteneurs ne sont pas comptés. La liste donne ce qu’ils portent et sa part d’une année de production mondiale.'],
  h_top: ['Largest routes', 'Plus gros trajets'],

  /* route sheet */
  shipType: ['Ship', 'Navire'], carrier: ['Way', 'Moyen'], also: ['also', 'aussi'], cargo: ['Cargo per trip', 'Cargaison par voyage'], trips: ['Trips in 2025', 'Voyages en 2025'], atSize: ['with that cargo', 'avec cette cargaison'],
  boxes: ['20 foot containers', 'Conteneurs de 20 pieds'], dist: ['Distance', 'Distance'], days: [n => `about ${n} days at sea`, n => `environ ${n} jours de mer`], hours: ['less than a day', 'moins d’un jour'],
  lane: ['By way of', 'Passages'], load: ['Loads at', 'Charge à'], disc: ['Unloads at', 'Décharge à'], from: ['Starts at', 'Part de'], to: ['Ends at', 'Arrive à'], guess: ['likely port', 'port probable'], guess_land: ['likely place', 'lieu probable'], price: ['Value at the border', 'Valeur en douane'], per: ['a tonne', 'la tonne'],
  about: ['about', 'environ'], unknown: ['no public figure', 'pas de chiffre public'], typical: ['usual size for this ship', 'taille habituelle de ce navire'], roughly: ['an estimate', 'une estimation'], reported: ['reported by a source', 'indiquée par une source'],
  nm: ['nm', 'milles'], nmi: ['nautical miles', 'milles nautiques'], km: ['km by land', 'km par la terre'],
  note_h: ['Handle with care', 'À prendre avec prudence'],
  whyShip: ['Why this ship', 'Pourquoi ce navire'], inChain: [s => `Ship, ports and sources in ${s}`, s => `Navire, ports et sources dans ${s}`], whyLand: ['How it travels', 'Comment ça voyage'],
  doc: ['Documented.', 'Documenté.'], docx: ['A source gives the ship, the cargo or the terminal limit.', 'Une source donne le navire, la cargaison ou la limite du terminal.'], docl: ['A source describes this link.', 'Une source décrit cette liaison.'],
  est: ['Deduced.', 'Déduit.'], estx: ['No source names the ship for this trade. It comes from port limits, distance and usual lots.', 'Aucune source ne nomme le navire pour ce flux. Il vient des limites des ports, de la distance et des lots habituels.'], estl: ['No source describes this link in full.', 'Aucune source ne décrit complètement cette liaison.'],
  decl: ['Customs', 'Douanes'], imp: ['importer declares', 'l’importateur déclare'], exp: ['exporter declares', 'l’exportateur déclare'], nodecl: ['does not publish it', 'ne le publie pas'],
  gapM: ['They do not agree. The map takes the importer.', 'Les deux ne concordent pas. La carte retient l’importateur.'], gapX: ['They do not agree. The map takes the exporter.', 'Les deux ne concordent pas. La carte retient l’exportateur.'],
  coast: ['Coastal leg, not in customs data', 'Cabotage, hors données douanières'], other_src: ['Not from customs', 'Hors douanes'],
  other: [(w, nm, d) => `By ${w} it would be ${nm} nautical miles and about ${d} days.`, (w, nm, d) => `Par ${w}, ce serait ${nm} milles nautiques et environ ${d} jours.`],
  next: ['Next in the chain', 'Suite de la chaîne'], before: ['Before this', 'En amont'],
  sources: ['Sources', 'Sources'], srcKt: ['UN Comtrade, tonnage', 'UN Comtrade, tonnage'],

  /* freight estimate */
  f_h: ['What the voyage costs today', 'Ce que coûte le voyage aujourd’hui'],
  f_p: ['Change the hire in the Voyage tab of All ships to test another market.', 'Changez le loyer dans l’onglet Voyage de Tous les navires pour tester un autre marché.'],
  f_no: ['No free daily rate exists for this ship on this route, so there is no estimate. You can type a hire in the Voyage tab of All ships.', 'Aucun taux gratuit et quotidien n’existe pour ce navire sur ce trajet, donc il n’y a pas d’estimation. Vous pouvez taper un loyer dans l’onglet Voyage de Tous les navires.'],
  f_share: [p => `about ${p} of the value declared at the border`, p => `environ ${p} de la valeur déclarée en douane`],
  f_short: ['Counted by way of Suez with its toll, like the rate it comes from.', 'Compté par Suez avec son péage, comme le taux dont il vient.'],
  f_suez: ['The Suez toll is not counted, because no public figure was found for these ships.', 'Le péage de Suez n’est pas compté, faute de chiffre public pour ces navires.'],
  f_rv: ['round trip', 'aller et retour'], f_ow: ['one way', 'aller simple'],
  f_hire: ['Hire', 'Loyer du navire'], f_fuel: ['Fuel', 'Carburant'], f_port: ['Ports and broker', 'Ports et courtier'], f_canal: ['Canal', 'Canal'], f_total: ['Total', 'Total'],

  /* country sheet */
  makes: ['Output in 2025', 'Production en 2025'], out: ['Ships out', 'Expédie'], in: ['Receives', 'Reçoit'], noflow: ['No route above the size limit of this map.', 'Aucun trajet au-dessus du seuil de cette carte.'],
  noprod: ['No separate output figure for this country.', 'Pas de chiffre de production séparé pour ce pays.'], elsewhere: ['In the other chains', 'Dans les autres chaînes'],

  /* lists */
  sortL: ['Sort by', 'Trier par'], sorts: { kt: ['Tonnage', 'Tonnage'], w: ['Share of world output', 'Part de la production mondiale'], nm: ['Distance', 'Distance'], cargo: ['Cargo size', 'Taille de cargaison'] },
  copy: ['Copy as CSV', 'Copier en CSV'], copied: ['Copied', 'Copié'], nocopy: ['Copy was blocked by the browser', 'Copie bloquée par le navigateur'],
  h_ships: ['Every way to move it, drawn to one scale', 'Toutes les façons de le transporter, à la même échelle'], p_ships: ['Each route counts under its main ship. The blue part of the hull is under water when loaded.', 'Chaque trajet compte dans son navire principal. La partie bleue de la coque est sous l’eau quand le navire est chargé.'],
  see: ['Show on the map', 'Voir sur la carte'], scale: ['drawn larger', 'agrandi'],
  h_news: ['What changed', 'Ce qui a changé'], p_news: ['The lines show 2025. These events moved them since. Those with a place are on the map in yellow.', 'Les lignes montrent 2025. Ces événements les ont fait bouger depuis. Ceux qui ont un lieu sont en jaune sur la carte.'], p_newsf: ['What moved ships and freight lately. The events with a place are on the map in yellow.', 'Ce qui a fait bouger les navires et le fret récemment. Les événements qui ont un lieu sont en jaune sur la carte.'],

  via: { south_africa: ['Cape of Good Hope', 'cap de Bonne-Espérance'], suez: ['Suez Canal', 'canal de Suez'], babalmandab: ['Bab el-Mandeb', 'Bab el-Mandeb'], ormuz: ['Strait of Hormuz', 'détroit d’Ormuz'], malacca: ['Strait of Malacca', 'détroit de Malacca'], sunda: ['Sunda Strait', 'détroit de la Sonde'], panama: ['Panama Canal', 'canal de Panama'], gibraltar: ['Gibraltar', 'Gibraltar'], bosporus: ['Bosphorus', 'Bosphore'], dardanelles: ['Dardanelles', 'Dardanelles'], dover_strait: ['Dover', 'Pas de Calais'], chili: ['Magellan', 'Magellan'], lombok: ['Lombok Strait', 'détroit de Lombok'], kiel: ['Kiel Canal', 'canal de Kiel'], corinth: ['Corinth', 'Corinthe'] },

  cls: {
    'Valemax': ['Valemax', 'Valemax'], 'Newcastlemax': ['Newcastlemax', 'Newcastlemax'], 'Capesize': ['Capesize', 'Capesize'], 'Post-Panamax': ['Post-Panamax', 'Post-Panamax'], 'Kamsarmax': ['Kamsarmax', 'Kamsarmax'], 'Panamax': ['Panamax', 'Panamax'],
    'Ultramax': ['Ultramax', 'Ultramax'], 'Supramax': ['Supramax', 'Supramax'], 'Handysize': ['Handysize', 'Handysize'], 'Coaster': ['Coaster', 'Caboteur'], 'Container ship': ['Container ship', 'Porte-conteneurs'],
    'Handysize breakbulk': ['Handysize, cargo in the hold', 'Handysize, marchandise en cale'], 'Supramax breakbulk': ['Supramax, cargo in the hold', 'Supramax, marchandise en cale'], 'Multipurpose ship': ['Multipurpose ship', 'Navire polyvalent'],
    'Ro-ro': ['Ro-ro ship', 'Roulier'], 'Rail': ['Train', 'Train'], 'Truck': ['Truck', 'Camion'], 'River barge': ['River barge', 'Barge fluviale'], 'Pipeline': ['Pipeline', 'Pipeline'],
    'VLCC': ['VLCC', 'VLCC'], 'Suezmax': ['Suezmax', 'Suezmax'], 'Aframax': ['Aframax', 'Aframax'], 'LR2': ['LR2', 'LR2'], 'LR1': ['LR1', 'LR1'], 'MR': ['MR tanker', 'Pétrolier MR'], 'Handy tanker': ['Handy tanker', 'Pétrolier Handy'], 'Coastal tanker': ['Coastal tanker', 'Caboteur pétrolier'],
    'LNG carrier': ['LNG carrier', 'Méthanier'], 'VLGC': ['VLGC', 'VLGC'], 'Midsize gas carrier': ['Midsize gas carrier', 'Butanier moyen'], 'Small gas carrier': ['Small gas carrier', 'Petit butanier']
  },
  tag: { 'Handysize breakbulk': ['Handysize', 'Handysize'], 'Supramax breakbulk': ['Supramax', 'Supramax'], 'Multipurpose ship': ['Multipurpose', 'Polyvalent'], 'Container ship': ['Containers', 'Conteneurs'], 'Ro-ro': ['Ro-ro', 'Roulier'], 'River barge': ['Barge', 'Barge'], 'MR': ['MR', 'MR'], 'Handy tanker': ['Handy', 'Handy'], 'Coastal tanker': ['Coaster', 'Caboteur'], 'Midsize gas carrier': ['Gas carrier', 'Butanier'], 'Small gas carrier': ['Gas carrier', 'Butanier'] },

  /* freight part */
  fr: {
    h1: ['Tonnes matter less than tonnes times miles', 'Les tonnes comptent moins que les tonnes fois les milles'],
    p1: ['A ship is busy for as long as it sails, so freight desks count tonne-miles. The bars add up the sea routes of the atlas by type of ship.', 'Un navire est occupé tant qu’il navigue, donc un desk fret compte en tonnes-milles. Les barres additionnent les trajets maritimes de l’atlas par type de navire.'],
    tm: ['billion tonne-miles', 'milliards de tonnes-milles'], busy: [n => `about ${n} ships at sea`, n => `environ ${n} navires en mer`],
    h2: ['Freight as a share of the price', 'Le fret dans le prix rendu'], p2: ['Estimate for one typical route of each commodity, at the freight rate of the day, against the customs value of 2025.', 'Estimation pour un trajet type de chaque matière, au taux de fret du jour, face à la valeur en douane de 2025.'],
    h3: ['Largest routes in tonne-miles', 'Plus gros trajets en tonnes-milles'],
    rh: ['Rates of the day', 'Taux du jour'], rp: ['Freight futures that the site reads every night from free sources. A bulk carrier is paid by the day and a tanker by the tonne.', 'Contrats à terme de fret que le site lit chaque nuit dans des sources gratuites. Un vraquier est payé au jour et un pétrolier à la tonne.'],
    day: ['a day', 'par jour'], box: ['a 40 foot box', 'par boîte de 40 pieds'], fbx: ['Containers, China to US West Coast', 'Conteneurs, Chine vers côte ouest des États-Unis'], off: ['The rates are on the site and do not load here.', 'Les taux sont sur le site et ne se chargent pas ici.'],
    from_d: [(n, m) => `Hire from the ${m} future for a ${n}.`, (n, m) => `Loyer du contrat ${m} pour un ${n}.`], from_h: [m => `Hire counted at 95 percent of the ${m} future for a Supramax of 58,000 dwt.`, m => `Loyer compté à 95 % du contrat ${m} d’un Supramax de 58 000 tpl.`], from_t: [(n, m, v) => `Hire worked out from ${n}, where the ${m} future is at ${v} a tonne.`, (n, m, v) => `Loyer calculé à partir de ${n}, dont le contrat ${m} est à ${v} la tonne.`],
    nohire: ['No free daily rate exists for this ship. Type a hire above to get a cost.', 'Aucun taux gratuit et quotidien n’existe pour ce navire. Tapez un loyer au-dessus pour obtenir un coût.'],
    ch: ['Cost of a voyage', 'Coût d’un voyage'], cp: ['Pick any sea route and change the market. The cost is the hire times the days, plus fuel, ports and canal.', 'Choisissez un trajet maritime et changez le marché. Le coût est le loyer fois les jours, plus carburant, ports et canal.'],
    route: ['Route', 'Trajet'], ship: ['Ship', 'Navire'], hire: ['Hire, $ a day', 'Loyer, $ par jour'], fuel: ['Fuel, $ a tonne', 'Carburant, $ la tonne'], speed: ['Speed, knots', 'Vitesse, nœuds'], cargo: ['Cargo, tonnes', 'Cargaison, tonnes'], legs: ['Days paid', 'Jours payés'], way: ['By way of', 'Passage'], reset: ['Market of the day', 'Marché du jour'],
    perT: ['a tonne', 'la tonne'],
    even: [(a, b) => `Every 10,000 dollars a day on the hire adds ${a} a tonne. Every knot slower adds ${b} days.`, (a, b) => `Chaque tranche de 10 000 dollars par jour de loyer ajoute ${a} la tonne. Un nœud de moins ajoute ${b} jours.`],
    fleet: ['World fleet', 'Flotte mondiale'], ob: [p => `${p} on order`, p => `${p} en commande`], n: [n => `${n} ships`, n => `${n} navires`], dwt: [n => `${n} million dwt`, n => `${n} millions de tpl`]
  }
};
/* ship groups in display order. s = short name, dim = size, x = what it is for */
window.FLEET = [
  { id: 'vloc', s: ['Valemax', 'Valemax'], n: ['Valemax', 'Valemax'], dim: ['362 m long, 65 m wide, 23 m deep, about 400,000 dwt', '362 m de long, 65 m de large, 23 m sous l’eau, environ 400 000 tpl'], x: ['Built for Brazilian iron ore. Only a few ports are deep enough for it.', 'Construit pour le minerai de fer brésilien. Peu de ports sont assez profonds pour lui.'] },
  { id: 'cape', s: ['Capesize', 'Capesize'], n: ['Capesize, Newcastlemax', 'Capesize, Newcastlemax'], dim: ['292 to 300 m long, 45 to 50 m wide, 18 m deep, 180,000 to 210,000 dwt', '292 à 300 m de long, 45 à 50 m de large, 18 m sous l’eau, 180 000 à 210 000 tpl'], x: ['Iron ore, coal and bauxite on long hauls. Too wide for the old locks of Panama, so it goes around the capes.', 'Minerai de fer, charbon et bauxite sur les longs trajets. Trop large pour les anciennes écluses de Panama, il contourne les caps.'] },
  { id: 'ppmx', s: ['Post-Panamax', 'Post-Panamax'], n: ['Post-Panamax', 'Post-Panamax'], dim: ['235 m long, 43 m wide, about 90,000 dwt', '235 m de long, 43 m de large, environ 90 000 tpl'], x: ['Wide rather than deep, which suits shallow approaches such as the Torres Strait.', 'Large plutôt que profond, ce qui convient aux passages peu profonds comme le détroit de Torrès.'] },
  { id: 'pmx', s: ['Panamax', 'Panamax'], n: ['Panamax, Kamsarmax', 'Panamax, Kamsarmax'], dim: ['229 m long, 32 m wide, 14.4 m deep, about 82,000 dwt', '229 m de long, 32 m de large, 14,4 m sous l’eau, environ 82 000 tpl'], x: ['The Kamsarmax is named after Kamsar in Guinea, where the bauxite quay takes ships of 229 metres.', 'Le Kamsarmax doit son nom à Kamsar en Guinée, où le quai à bauxite prend des navires de 229 mètres.'] },
  { id: 'smx', s: ['Supramax', 'Supramax'], n: ['Supramax, Ultramax', 'Supramax, Ultramax'], dim: ['200 m long, 32 m wide, 13.4 m deep, about 63,500 dwt', '200 m de long, 32 m de large, 13,4 m sous l’eau, environ 63 500 tpl'], x: ['Its four cranes let it work in ports without equipment.', 'Ses quatre grues lui permettent de travailler dans des ports sans équipement.'] },
  { id: 'hdy', s: ['Handysize', 'Handysize'], n: ['Handysize', 'Handysize'], dim: ['180 m long, 30 m wide, 10.5 m deep, about 38,000 dwt', '180 m de long, 30 m de large, 10,5 m sous l’eau, environ 38 000 tpl'], x: ['Small lots and shallow ports. It carries concentrates, alumina, steel and scrap.', 'Petits lots et ports peu profonds. Il porte concentrés, alumine, acier et ferraille.'] },
  { id: 'cst', s: ['coaster', 'caboteur'], n: ['Coaster', 'Caboteur'], dim: ['about 110 m long, 3,000 to 14,000 dwt', 'environ 110 m de long, 3 000 à 14 000 tpl'], x: ['For rivers and short seas such as the Baltic and the Black Sea.', 'Pour les rivières et les mers étroites comme la Baltique et la mer Noire.'] },
  { id: 'bbk', s: ['breakbulk', 'breakbulk'], n: ['Breakbulk, cargo in the hold', 'Breakbulk, marchandise en cale'], dim: ['Handysize, Supramax or multipurpose ship', 'Handysize, Supramax ou navire polyvalent'], x: ['Coils, bars, ingots and cathodes go piece by piece into the hold. It pays once a lot reaches a few thousand tonnes.', 'Bobines, barres, lingots et cathodes vont pièce par pièce en cale. C’est rentable dès que le lot atteint quelques milliers de tonnes.'] },
  { id: 'box', s: ['container ship', 'porte-conteneurs'], n: ['Container ship', 'Porte-conteneurs'], dim: ['up to 400 m long between Asia and Europe, 366 m through Panama', 'jusqu’à 400 m de long entre l’Asie et l’Europe, 366 m par Panama'], x: ['A 20 foot box takes about 25 tonnes of ingots or cathodes. The cargo shares the ship with other goods.', 'Une boîte de 20 pieds prend environ 25 tonnes de lingots ou de cathodes. La marchandise partage le navire avec d’autres.'] },
  { id: 'ror', s: ['ro-ro', 'roulier'], n: ['Ro-ro ship', 'Roulier'], dim: ['trailers roll on and off', 'les remorques montent et descendent en roulant'], x: ['Norwegian smelters have their own ramps. Two of the ships carry three rotor sails each.', 'Les fonderies norvégiennes ont leurs propres rampes. Deux des navires portent chacun trois voiles à rotor.'] },
  { id: 'vlcc', s: ['VLCC', 'VLCC'], n: ['VLCC', 'VLCC'], dim: ['333 m long, 60 m wide, 22 m deep, about 300,000 dwt', '333 m de long, 60 m de large, 22 m sous l’eau, environ 300 000 tpl'], x: ['Two million barrels a trip. Few quays can take it full, so many cargoes pass through buoys at sea.', 'Deux millions de barils par voyage. Peu de quais le reçoivent plein, donc beaucoup de cargaisons passent par des bouées en mer.'] },
  { id: 'szmx', s: ['Suezmax', 'Suezmax'], n: ['Suezmax', 'Suezmax'], dim: ['274 m long, 48 m wide, 17 m deep, about 158,000 dwt', '274 m de long, 48 m de large, 17 m sous l’eau, environ 158 000 tpl'], x: ['One million barrels. It is the largest tanker that crosses the Suez Canal with a full cargo.', 'Un million de barils. C’est le plus gros pétrolier qui passe le canal de Suez à pleine charge.'] },
  { id: 'afra', s: ['Aframax, LR2', 'Aframax, LR2'], n: ['Aframax, LR2', 'Aframax, LR2'], dim: ['250 m long, 44 m wide, 15 m deep, about 115,000 dwt', '250 m de long, 44 m de large, 15 m sous l’eau, environ 115 000 tpl'], x: ['Crude on medium hauls. With coated tanks the same hull carries diesel or naphtha and is called an LR2.', 'Du brut sur des trajets moyens. Avec des cuves revêtues, la même coque porte du diesel ou du naphta et s’appelle LR2.'] },
  { id: 'lr1', s: ['LR1', 'LR1'], n: ['LR1, Panamax tanker', 'LR1, pétrolier Panamax'], dim: ['228 m long, 32 m wide, about 75,000 dwt', '228 m de long, 32 m de large, environ 75 000 tpl'], x: ['About 60,000 tonnes of naphtha or fuel oil, between the MR and the LR2.', 'Environ 60 000 tonnes de naphta ou de fioul, entre le MR et le LR2.'] },
  { id: 'mr', s: ['MR', 'MR'], n: ['MR tanker', 'Pétrolier MR'], dim: ['183 m long, 32 m wide, 13 m deep when full, about 50,000 dwt', '183 m de long, 32 m de large, 13 m sous l’eau à pleine charge, environ 50 000 tpl'], x: ['It enters almost every port with 30,000 to 40,000 tonnes of fuel.', 'Il entre dans presque tous les ports avec 30 000 à 40 000 tonnes de carburant.'] },
  { id: 'ctk', s: ['coastal tanker', 'caboteur'], n: ['Coastal tanker', 'Caboteur pétrolier'], dim: ['about 120 m long, 5,000 to 15,000 dwt', 'environ 120 m de long, 5 000 à 15 000 tpl'], x: ['Short trips between neighbours and fuel for other ships.', 'Trajets courts entre voisins et carburant pour les autres navires.'] },
  { id: 'lng', s: ['LNG carrier', 'méthanier'], n: ['LNG carrier', 'Méthanier'], dim: ['295 m long, 47 m wide, 174,000 m³', '295 m de long, 47 m de large, 174 000 m³'], x: ['The gas travels liquid at minus 162 degrees. One cargo holds about 70,000 tonnes.', 'Le gaz voyage liquide à moins 162 degrés. Une cargaison fait environ 70 000 tonnes.'] },
  { id: 'lpg', s: ['VLGC', 'VLGC'], n: ['VLGC and smaller LPG carriers', 'VLGC et butaniers plus petits'], dim: ['230 m long, 37 m wide, 11.6 m deep, about 84,000 m³', '230 m de long, 37 m de large, 11,6 m sous l’eau, environ 84 000 m³'], x: ['Propane and butane, cooled until they are liquid. About 44,000 tonnes a trip.', 'Propane et butane, refroidis jusqu’à devenir liquides. Environ 44 000 tonnes par voyage.'] },
  { id: 'lnd', s: ['train, truck', 'train, camion'], n: ['Train, truck, barge', 'Train, camion, barge'], dim: ['60 to 100 t in a rail wagon', '60 à 100 t dans un wagon'], x: ['For sites far from the sea and for buyers next door.', 'Pour les sites loin de la mer et pour les acheteurs voisins.'] },
  { id: 'pip', s: ['pipeline', 'pipeline'], n: ['Pipeline', 'Pipeline'], dim: ['up to 1.4 m across', 'jusqu’à 1,4 m de diamètre'], x: ['No ship and no freight market. The gas or the oil pays a tariff, and a country fed by a single line is tied to its seller.', 'Ni navire ni marché du fret. Le gaz ou le pétrole paie un tarif, et un pays desservi par une seule ligne est lié à son vendeur.'] }
];

/* general method, shown under the method of each chain */
window.METHOD = [`
<h3>Whose figure is used</h3>
<p>The lines show trade between countries in 2025, in tonnes, from the customs data that UN Comtrade publishes. The importer comes first. The exporter is used when the importer does not publish, as for Russia, the Emirates, Taiwan or Vietnam. It is also used when the importer clearly misses the cargo, because it books it under another code or leaves out what sits in bonded warehouses, and the card then says so. When both sides are known the card shows both. A cargo that only changes ship in a relay port is counted at its final buyer, like the crude that crosses Panama. It is shown at the relay port when no final buyer declares it, like the fuel that waits off Lomé. Fuel sold to ships is left out. When a weight is missing or gives an absurd price, the tonnage is worked out from the value and the average price, and marked ≈.</p>
<h3>How the ship was chosen</h3>
<p>Documented means that a source gives the ship, the cargo size or the limit of the terminal for that trade. Deduced means that the ship comes from port limits, distance and the usual size of the lots. Many routes use several sizes, so the main one is drawn and the others are listed. Likely ports are marked as such.</p>
<h3>Distance, days and ships at sea</h3>
<p>Distances follow a public network of sea lanes. They are estimates and can differ from a real voyage by a few percent. Days use 10.7 knots for dry bulk ships, the average loaded speed that Ursa Shipbrokers measured in June 2026, and round figures for the others, 12 knots for tankers, 11 for coastal tankers, 16 for gas carriers, 14 for container and ro-ro ships. Port calls are not counted. In 2025 most ships avoided the Red Sea, so they are drawn by the Cape. The sheet of a route gives the distance by Suez. Russian oil kept using Suez and is drawn that way.</p>
<p>Trips are tonnage divided by cargo size. Ships at sea are the trips of the year times the days of one trip, divided by 365. They are orders of magnitude, not a count.</p>
<h3>Freight estimates</h3>
<p>Cost is hire times days, plus fuel, ports, canal and a broker’s commission of 3.75 percent, divided by the cargo. The estimate has its own speeds, 12.5 knots for most ships. It adds 5 percent to the days at sea for bad weather and counts the days in port. Large ships pay the way back empty, Supramax and Handysize pay one way. The hire and the fuel price are freight and fuel futures that the site reads every night. War risk premiums and European carbon allowances are left out.</p>
<h3>Mines, plants and companies</h3>
<p>A site shows what it produced in the year given, or its capacity, and the sheet says which. Its share of the world comes from that figure. The company named beside it runs the site or owns part of it.</p>
<h3>General sources</h3>
<ul class="src">
<li><a href="https://comtradeplus.un.org/" target="_blank" rel="noopener">UN Comtrade</a><small>Trade in 2025, read on 30 and 31 December 2026</small></li>
<li><a href="https://www.balticexchange.com/en/data-services/market-information0/dry-services.html" target="_blank" rel="noopener">Baltic Exchange</a><small>Description of the reference ships</small></li>
<li><a href="https://splash247.com/slow-ships-and-long-voyages-tighten-dry-bulk-market/" target="_blank" rel="noopener">Splash247, from Ursa Shipbrokers</a><small>Average speed of loaded bulk carriers</small></li>
<li><a href="https://github.com/genthalili/searoute-py" target="_blank" rel="noopener">SeaRoute</a><small>Network of sea lanes, Eurostat and Oak Ridge National Laboratory</small></li>
<li><a href="https://www.naturalearthdata.com/" target="_blank" rel="noopener">Natural Earth</a><small>Coastlines and borders, public domain</small></li>
</ul>
<p>The idea of a map of commodity flows by ship comes from <a href="https://nathancouturier.github.io/commodity-flows-atlas/" target="_blank" rel="noopener">Commodity Flows Atlas</a> by Nathan Couturier. The data, the drawings and the code here are separate.</p>`,
`
<h3>Quel chiffre est retenu</h3>
<p>Les lignes montrent les échanges entre pays en 2025, en tonnes, d’après les données douanières publiées par UN Comtrade. L’importateur passe en premier. L’exportateur est utilisé quand l’importateur ne publie pas, comme la Russie, les Émirats, Taïwan ou le Viêt Nam. Il l’est aussi quand l’importateur manque clairement la cargaison, parce qu’il la classe sous un autre code ou ne compte pas ce qui dort dans des entrepôts sous douane, et la fiche le dit. Quand les deux côtés sont connus, la fiche montre les deux. Une cargaison qui ne fait que changer de navire dans un port relais est comptée chez son acheteur final, comme le brut qui passe par Panama. Elle est montrée au port relais quand aucun acheteur final ne la déclare, comme le carburant qui attend au large de Lomé. Le carburant vendu aux navires n’est pas compté. Quand un poids manque ou donne un prix absurde, le tonnage est calculé avec la valeur et le prix moyen, et marqué ≈.</p>
<h3>Comment le navire est choisi</h3>
<p>Documenté veut dire qu’une source donne le navire, la cargaison ou la limite du terminal pour ce flux. Déduit veut dire que le navire vient des limites des ports, de la distance et de la taille habituelle des lots. Beaucoup de trajets utilisent plusieurs tailles, donc la principale est dessinée et les autres sont citées. Les ports probables sont signalés.</p>
<h3>Distance, jours et navires en mer</h3>
<p>Les distances suivent un réseau public de routes maritimes. Ce sont des estimations, qui peuvent s’écarter de quelques pour cent d’un vrai voyage. Les jours sont comptés à 10,7 nœuds pour les vraquiers, la vitesse moyenne en charge mesurée par Ursa Shipbrokers en juin 2026, et avec des chiffres ronds pour les autres, 12 nœuds pour les pétroliers, 11 pour les caboteurs pétroliers, 16 pour les gaziers, 14 pour les porte-conteneurs et les rouliers. Les escales ne sont pas comptées. En 2025 la plupart des navires évitaient la mer Rouge, donc ils sont dessinés par le Cap. La fiche d’un trajet donne la distance par Suez. Le pétrole russe a continué de passer par Suez et il est dessiné ainsi.</p>
<p>Les voyages sont le tonnage divisé par la cargaison. Les navires en mer sont les voyages de l’année fois les jours d’un voyage, divisés par 365. Ce sont des ordres de grandeur, pas un comptage.</p>
<h3>Estimations de fret</h3>
<p>Le coût est le loyer fois les jours, plus carburant, ports, canal et une commission de courtage de 3,75 %, divisé par la cargaison. L’estimation a ses propres vitesses, 12,5 nœuds pour la plupart des navires. Elle ajoute 5 % aux jours de mer pour le mauvais temps et compte les jours de port. Les grands navires paient le retour à vide, Supramax et Handysize paient l’aller simple. Le loyer et le carburant sont des contrats à terme que le site lit chaque nuit. Les primes de risque de guerre et les quotas carbone européens ne sont pas comptés.</p>
<h3>Mines, usines et sociétés</h3>
<p>Un site montre ce qu’il a produit dans l’année indiquée, ou sa capacité, et la fiche dit lequel des deux. Sa part du monde vient de ce chiffre. La société nommée à côté l’exploite ou en possède une partie.</p>
<h3>Sources générales</h3>
<ul class="src">
<li><a href="https://comtradeplus.un.org/" target="_blank" rel="noopener">UN Comtrade</a><small>Échanges de 2025, lus les 30 et 31 décembre 2026</small></li>
<li><a href="https://www.balticexchange.com/en/data-services/market-information0/dry-services.html" target="_blank" rel="noopener">Baltic Exchange</a><small>Description des navires de référence</small></li>
<li><a href="https://splash247.com/slow-ships-and-long-voyages-tighten-dry-bulk-market/" target="_blank" rel="noopener">Splash247, d’après Ursa Shipbrokers</a><small>Vitesse moyenne des vraquiers chargés</small></li>
<li><a href="https://github.com/genthalili/searoute-py" target="_blank" rel="noopener">SeaRoute</a><small>Réseau de routes maritimes, Eurostat et Oak Ridge National Laboratory</small></li>
<li><a href="https://www.naturalearthdata.com/" target="_blank" rel="noopener">Natural Earth</a><small>Côtes et frontières, domaine public</small></li>
</ul>
<p>L’idée d’une carte des flux par navire vient de <a href="https://nathancouturier.github.io/commodity-flows-atlas/" target="_blank" rel="noopener">Commodity Flows Atlas</a> de Nathan Couturier. Les données, les dessins et le code sont distincts.</p>`];
