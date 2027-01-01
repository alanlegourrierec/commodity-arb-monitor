"""The French of the site.

The pages are written once, in English. This file holds the French of every text that comes from the code, and
data/fr.json the French of the texts typed by hand, each under the English it translates. An English text that changes
loses its French until someone writes it again, so a reader sees the new English and never an old translation.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

from . import places

WEB = Path(__file__).parent.parent / "web" / "data"
SAID = {}                  # the sentences of the run that hold a number, filled by say()


def say(en, fr):
    """Keeps the French of a sentence that is made on the spot, and gives the English back."""
    SAID[en] = fr
    return en


WORDS = {
    # prices
    "Brent crude": "Brent", "WTI crude": "WTI", "Diesel, Europe": "Diesel, Europe", "Gasoline, US": "Essence, États-Unis", "Gas, Europe (TTF)": "Gaz, Europe (TTF)", "LNG, Asia (JKM)": "GNL, Asie (JKM)",
    "Gas, US (Henry Hub)": "Gaz, États-Unis (Henry Hub)", "Coal, Australia": "Charbon, Australie", "Coal, Europe": "Charbon, Europe", "Coal, South Africa": "Charbon, Afrique du Sud",
    "Iron ore, China": "Minerai de fer, Chine", "Coking coal, Australia": "Charbon à coke, Australie", "Steel coil, US": "Bobine d’acier, États-Unis", "Steel coil, Europe": "Bobine d’acier, Europe",
    "Steel coil, China export": "Bobine d’acier, export Chine", "Steel coil, China": "Bobine d’acier, Chine", "Scrap, Turkey": "Ferraille, Turquie", "Silicomanganese, China": "Silicomanganèse, Chine",
    "Copper, London": "Cuivre, Londres", "Copper, New York": "Cuivre, New York", "Zinc": "Zinc", "Lead": "Plomb", "Nickel": "Nickel", "Cobalt": "Cobalt", "Tin": "Étain", "Aluminium": "Aluminium",
    "Lithium hydroxide": "Hydroxyde de lithium", "Brent": "Brent", "WTI": "WTI", "WTI Houston": "WTI Houston", "Dated Brent": "Dated Brent", "Murban": "Murban", "Diesel, US": "Diesel, États-Unis",
    "Gas, Europe": "Gaz, Europe", "LNG, Asia": "GNL, Asie", "Gas, US": "Gaz, États-Unis", "Iron ore": "Minerai de fer", "Coking coal": "Charbon à coke",
    "US aluminium premium": "Prime aluminium, États-Unis", "Rotterdam aluminium premium": "Prime aluminium, Rotterdam", "Japan aluminium premium": "Prime aluminium, Japon",
    # the same prices inside a sentence, by key of the board
    "said brent": "le Brent", "said wti": "le WTI", "said gasoil": "le diesel en Europe", "said rbob": "l’essence aux États-Unis", "said ttf": "le gaz en Europe", "said jkm": "le GNL en Asie", "said hh": "le gaz aux États-Unis",
    "said newc": "le charbon en Australie", "said api2": "le charbon en Europe", "said api4": "le charbon en Afrique du Sud", "said ore": "le minerai de fer en Chine", "said coking": "le charbon à coke en Australie",
    "said hrc_us": "la bobine d’acier aux États-Unis", "said hrc_eu": "la bobine d’acier en Europe", "said hrc_cn": "la bobine d’acier de Chine", "said scrap": "la ferraille en Turquie", "said simn": "le silicomanganèse en Chine",
    "said alu": "l’aluminium", "said copper": "le cuivre à Londres", "said copper_us": "le cuivre à New York", "said zinc": "le zinc", "said lead": "le plomb", "said nickel": "le nickel", "said cobalt": "le cobalt", "said tin": "l’étain",
    "said lithium": "l’hydroxyde de lithium",
    # units
    "$/day": "$/jour", "$/box": "$/conteneur", "Mbbl": "Mb", "kb/d": "kb/j", "bcf": "Gpi³", "Mt a week": "Mt par semaine", "calls a week": "escales par semaine",
    # arbitrages
    "Coal": "Charbon", "Crude oil": "Brut", "Copper": "Cuivre", "Steel coil": "Bobine d’acier", "LNG": "GNL",
    "Capesize, 150,000 t": "Capesize, 150 000 t", "Suezmax, 1 million barrels": "Suezmax, 1 million de barils", "Supramax, 45,000 t": "Supramax, 45 000 t", "Containers or a small ship": "Conteneurs ou petit navire",
    "Small ship, coils in the hold": "Petit navire, bobines en cale", "Container ship": "Porte-conteneurs", "LNG carrier": "Méthanier", "VLCC": "VLCC", "Suezmax": "Suezmax", "Capesize": "Capesize", "Panamax": "Panamax", "Supramax": "Supramax",
    "LR2 product tanker": "Pétrolier LR2",
    "Loaded in Richards Bay": "Chargé à Richards Bay", "Delivered in Rotterdam": "Livré à Rotterdam", "Price of Australian coal in Japan, less a discount": "Prix du charbon australien au Japon, moins une décote",
    "WTI in Houston": "WTI à Houston", "Copper in London": "Cuivre à Londres", "Copper in New York": "Cuivre à New York", "London price and Rotterdam premium": "Prix de Londres et prime de Rotterdam",
    "London price and US Midwest premium": "Prix de Londres et prime du Midwest", "London price and Japan premium": "Prix de Londres et prime du Japon", "Coil at a mill in the Ruhr": "Bobine à l’usine dans la Ruhr",
    "Coil in the US Midwest": "Bobine dans le Midwest américain", "Coil loaded in China": "Bobine chargée en Chine", "Coil in northern Europe": "Bobine en Europe du Nord",
    "Ship": "Navire", "EU carbon for the ship": "Carbone de l’UE pour le navire", "Losses, insurance, money and checks": "Pertes, assurance, argent et contrôles", "Terminal, insurance and money": "Terminal, assurance et argent",
    "US tariff, 0%": "Droit américain, 0\u00a0%", "US tariff, 15%": "Droit américain, 15\u00a0%", "US tariff, 30%": "Droit américain, 30\u00a0%", "US tariff, 50%": "Droit américain, 50\u00a0%",
    "Warehouse and money": "Entrepôt et argent", "Warehouse, insurance and money": "Entrepôt, assurance et argent", "From the port to the Midwest": "Du port au Midwest", "Container from Europe to Asia": "Conteneur d’Europe vers l’Asie",
    "From the mill to Antwerp": "De l’usine à Anvers", "Discount of an import and money": "Décote d’un import et argent", "EU duties on Chinese coil, 35.9%": "Droits de l’UE sur la bobine chinoise, 35,9\u00a0%",
    "EU carbon border charge": "Taxe carbone aux frontières de l’UE", "Insurance and money": "Assurance et argent",
    "Japan buys Australian coal. A South African cargo has to match its price landed in Japan and sells 5 $ a tonne lower, because Japanese boilers are made for Australian coal.":
        "Le Japon achète du charbon australien. Une cargaison sud-africaine doit s’aligner sur son prix rendu au Japon et se vend 5\u00a0$ de moins la tonne, car les chaudières japonaises sont faites pour le charbon australien.",
    "The hire of the Suezmax is worked out from the West Africa to Europe rate of the day.": "Le loyer du Suezmax est calculé avec le taux Afrique de l’Ouest – Europe du jour.".replace(" – ", " vers "),
    "Hardly any European aluminium goes to the US under this duty, so customs give no price for its ship. It is the one of copper, which fills the same container with the same weight.":
        "Presque aucun aluminium européen ne part aux États-Unis avec ce droit, donc les douanes ne donnent pas de prix pour son navire. C’est celui du cuivre, qui remplit le même conteneur avec le même poids.",
    "Ships go back to Asia half empty, so a container costs far less this way than the other.": "Les navires rentrent en Asie à moitié vides, donc un conteneur coûte bien moins cher dans ce sens que dans l’autre.",
    "For a buyer who has a contract to liquefy gas in the US.": "Pour un acheteur qui a un contrat de liquéfaction aux États-Unis.",
    "Against crude from Abu Dhabi that loads outside Hormuz. The US trip lasts longer, so a dear ship closes it.": "Face au brut d’Abou Dhabi chargé hors d’Ormuz. Le voyage depuis les États-Unis est plus long, donc un navire cher ferme l’arbitrage.",
    "Paid by the tonne and not by the day.": "Payé à la tonne et non au jour.",
    # costs that no market gives
    "Coal lost on the way and in the ports, share of the cargo": "Charbon perdu en route et dans les ports, en part de la cargaison", "Coal inspection and agency, $ a tonne": "Contrôle et agence du charbon, en $ la tonne",
    "Discount of South African coal in Japan, $ a tonne": "Décote du charbon sud-africain au Japon, en $ la tonne", "Terminal fees to load crude in Houston, $ a barrel": "Frais de terminal pour charger le brut à Houston, en $ le baril",
    "Crude inspection and agency, $ a barrel": "Contrôle et agence du brut, en $ le baril", "Crude lost on the way, share of the cargo": "Brut perdu en route, en part de la cargaison",
    "Taking copper or aluminium out of an LME warehouse, $ a tonne": "Sortie de cuivre ou d’aluminium d’un entrepôt du LME, en $ la tonne", "Tonnes of aluminium in a 40 foot container": "Tonnes d’aluminium dans un conteneur de 40 pieds",
    "Aluminium from a US port to the Midwest by truck or barge, the 5 cents a pound that the trade press counts, $ a tonne": "Aluminium d’un port américain au Midwest par camion ou barge, les 5 cents la livre que compte la presse du secteur, en $ la tonne",
    "Steel coil from a mill in the Ruhr to a ship in Antwerp, $ a tonne": "Bobine d’acier d’une usine de la Ruhr à un navire à Anvers, en $ la tonne",
    "What an imported coil gives up against a US coil, port costs included, $ a tonne": "Ce qu’une bobine importée perd face à une bobine américaine, frais de port compris, en $ la tonne",
    "Fee paid to liquefy the gas in the US, $ per MMBtu": "Prix payé pour liquéfier le gaz aux États-Unis, en $ par MMBtu", "Gas bought for a tonne of LNG, times the Henry Hub price": "Gaz acheté pour faire le GNL, en multiple du prix Henry Hub",
    "Landing LNG and sending the gas out in Europe, $ per MMBtu": "Déchargement du GNL et envoi du gaz en Europe, en $ par MMBtu", "LNG that boils off, share of the cargo a day": "GNL qui s’évapore, en part de la cargaison par jour",
    # rules
    "US tariff on refined copper, 15% in 2027 and 30% from 2028": "Droit américain sur le cuivre raffiné, 15\u00a0% en 2027 et 30\u00a0% dès 2028", "White House, proclamation of 30 December 2026": "Maison-Blanche, proclamation du 30 décembre 2026",
    "US tariff on aluminium and steel, 50% of the full value": "Droit américain sur l’aluminium et l’acier, 50\u00a0% de la valeur entière", "Federal Register, Proclamation 11021 of 2 April 2026": "Federal Register, proclamation 11021 du 2 avril 2026",
    "EU duties on Chinese coil, 35.9% for most mills": "Droits de l’UE sur la bobine chinoise, 35,9\u00a0% pour la plupart des usines", "EUR-Lex, Regulations (EU) 2023/1122 and 2023/1123": "EUR-Lex, règlements (UE) 2023/1122 et 2023/1123",
    "EU duty on steel above the quota, 50%": "Droit de l’UE sur l’acier au-delà du quota, 50\u00a0%", "EUR-Lex, Regulation (EU) 2026/1384": "EUR-Lex, règlement (UE) 2026/1384",
    "EU carbon border charge, default values for Chinese coil": "Taxe carbone aux frontières de l’UE, valeurs par défaut de la bobine chinoise", "EUR-Lex, Regulation (EU) 2025/2621": "EUR-Lex, règlement (UE) 2025/2621",
    # freight
    "World average": "Moyenne mondiale", "Gulf to China": "Du Golfe à la Chine", "West Africa to Europe": "D’Afrique de l’Ouest à l’Europe", "Gulf to Europe": "Du Golfe à l’Europe", "China to US West Coast": "De Chine à la côte ouest américaine",
    "Europe to Asia": "D’Europe à l’Asie", "Bauxite": "Bauxite", "Steam coal": "Charbon vapeur", "Nickel ore": "Minerai de nickel", "Diesel": "Diesel",
    # straits and ports
    "Hormuz": "Ormuz", "Bab el-Mandeb": "Bab el-Mandeb", "Suez": "Suez", "Cape of Good Hope": "Cap de Bonne-Espérance", "Panama": "Panama", "Malacca": "Malacca", "Bosporus": "Bosphore",
    "Gulf terminals inside Hormuz": "Terminaux du Golfe derrière Ormuz", "Yanbu and Fujairah": "Yanbu et Fujaïrah", "US Gulf Coast": "Côte américaine du Golfe", "Russian Baltic and Black Sea ports": "Ports russes de Baltique et de mer Noire",
    "Ras Laffan": "Ras Laffan", "Indonesian coal ports": "Ports à charbon indonésiens", "Newcastle": "Newcastle", "Richards Bay": "Richards Bay", "Colombian coal ports": "Ports à charbon colombiens", "US East Coast coal ports": "Ports à charbon de la côte est américaine",
    "Indian coal ports": "Ports à charbon indiens", "Rotterdam and Amsterdam": "Rotterdam et Amsterdam", "Queensland coal ports": "Ports à charbon du Queensland", "Pilbara ore ports": "Ports de minerai du Pilbara",
    "Brazilian ore ports": "Ports de minerai brésiliens", "Northern Chinese ore ports": "Ports de minerai du nord de la Chine",
    "Tanker cargo loaded": "Cargaisons chargées par les pétroliers", "Dry bulk loaded": "Vrac sec chargé", "Dry bulk landed": "Vrac sec déchargé", "Tanker calls": "Escales de navires-citernes",
    # US weekly stocks
    "Crude stocks": "Stocks de brut", "Crude stocks in Cushing": "Stocks de brut à Cushing", "Strategic reserve": "Réserve stratégique", "Gasoline stocks": "Stocks d’essence", "Diesel and heating oil stocks": "Stocks de diesel et de fioul domestique",
    "Jet fuel stocks": "Stocks de kérosène", "Crude production": "Production de brut", "Crude imports": "Importations de brut", "Crude exports": "Exportations de brut", "Crude used by refineries": "Brut traité par les raffineries",
    "Refineries in use": "Taux d’utilisation des raffineries", "Fuel exports": "Exportations de carburants", "Gasoline demand": "Demande d’essence", "Diesel demand": "Demande de diesel", "Jet fuel demand": "Demande de kérosène", "Gas in storage": "Gaz en stock",
    # steps of a chain, and why a headline moves a price
    "Price": "Prix", "Supply": "Offre", "Demand": "Demande", "Stocks": "Stocks", "Balance": "Équilibre", "Policy": "Décision publique", "Raw material": "Matière première", "Bunkers": "Carburant des navires", "Refining": "Raffinage",
    "Substitute": "Substitut", "Energy": "Énergie", "Cargoes": "Cargaisons", "Demand from mills": "Demande des aciéries", "Logistics": "Logistique",
    "Crude is most of what a refinery pays for.": "Le brut est l’essentiel de ce que paie une raffinerie.", "A refinery that stops makes no fuel and buys no crude.": "Une raffinerie à l’arrêt ne fait pas de carburant et n’achète pas de brut.",
    "Fuel is a large part of a voyage, and bunkers follow crude.": "Le carburant pèse lourd dans un voyage, et il suit le brut.", "Mills buy ore and coking coal for the steel they make.": "Les aciéries achètent du minerai et du charbon à coke pour l’acier qu’elles font.",
    "Fewer cargoes leave more ships without work, and more cargoes employ them.": "Moins de cargaisons laissent des navires sans travail, et plus de cargaisons les occupent.", "The Gulf ships it through Hormuz.": "Le Golfe l’expédie par Ormuz.",
    "War risk cover and detours are paid on top of the freight.": "L’assurance de guerre et les détours se paient en plus du fret.",
    "Ships that avoid the Red Sea go round Africa, and a longer trip ties up more ships.": "Les navires qui évitent la mer Rouge contournent l’Afrique, et un trajet plus long immobilise plus de navires.",
    "US cargoes to Asia go round Africa when the canal is full, which ties up the ship for longer.": "Quand le canal est plein, les cargaisons américaines pour l’Asie contournent l’Afrique, ce qui immobilise le navire plus longtemps.",
    "Barges carry it on the Rhine and load less when the water is low.": "Des barges le transportent sur le Rhin et chargent moins quand l’eau est basse.", "China uses about half of what the world makes.": "La Chine consomme environ la moitié de ce que le monde produit.",
    "Power plants burn more coal when gas is dear.": "Les centrales brûlent plus de charbon quand le gaz est cher.",
    "Gas often sets the price of power in Europe, and power is about a third of the cost of a smelter.": "Le gaz fixe souvent le prix de l’électricité en Europe, et l’électricité fait environ un tiers du coût d’une fonderie.",
    "Electric furnaces pay for power and rolling mills burn gas.": "Les fours électriques paient l’électricité et les laminoirs brûlent du gaz.", "Most Chinese smelters run on coal power.": "La plupart des fonderies chinoises tournent à l’électricité au charbon.",
    "A blast furnace needs coking coal to make iron.": "Un haut fourneau a besoin de charbon à coke pour faire de la fonte.", "A blast furnace turns iron ore into steel.": "Un haut fourneau transforme le minerai de fer en acier.",
    "Electric furnaces melt scrap.": "Les fours électriques fondent de la ferraille.", "Smelters turn alumina into aluminium, and alumina comes from bauxite.": "Les fonderies font l’aluminium avec l’alumine, qui vient de la bauxite.",
    "Qatar and Abu Dhabi ship their LNG through Hormuz.": "Le Qatar et Abou Dhabi expédient leur GNL par Ormuz.", "Gulf smelters ship their aluminium through Hormuz.": "Les fonderies du Golfe expédient leur aluminium par Ormuz.",
    "Saudi Arabia loads crude at Yanbu, on the Red Sea, to avoid Hormuz.": "L’Arabie saoudite charge du brut à Yanbu, en mer Rouge, pour éviter Ormuz.", "Diesel from the Gulf and India reaches Europe by the Red Sea.": "Le diesel du Golfe et de l’Inde rejoint l’Europe par la mer Rouge.",
    "Russian and Iranian crude moves on these ships.": "Le brut russe et iranien voyage sur ces navires.", "A blacklisted ship leaves the open market, so the others earn more.": "Un navire sur liste noire sort du marché, donc les autres gagnent plus.",
    # waters, as the press names them
    "Strait of Hormuz": "Détroit d’Ormuz", "Persian Gulf": "Golfe Persique", "Gulf of Oman": "Golfe d’Oman", "Red Sea": "Mer Rouge", "Gulf of Aden": "Golfe d’Aden", "Suez Canal": "Canal de Suez", "Panama Canal": "Canal de Panama", "Black Sea": "Mer Noire",
    "Baltic Sea": "Mer Baltique", "North Sea": "Mer du Nord", "Caribbean Sea": "Mer des Caraïbes", "Gulf of Guinea": "Golfe de Guinée", "Basra": "Bassora", "Kharg Island": "Île de Kharg", "Sea of Azov": "Mer d’Azov", "Rhine at Kaub": "Le Rhin à Kaub",
    "Strait of Malacca": "Détroit de Malacca", "Florida Straits": "Détroit de Floride", "Pilbara": "Pilbara", "Queensland": "Queensland", "Copperbelt": "Copperbelt",
}

# countries and ports of the trades, after "from" and after "to"
WAY = {
    "China": ("de Chine", "la Chine"), "Europe": ("d’Europe", "l’Europe"), "United States": ("des États-Unis", "les États-Unis"), "Japan": ("du Japon", "le Japon"), "Japan, by Panama": ("du Japon", "le Japon, par Panama"),
    "Rotterdam": ("de Rotterdam", "Rotterdam"), "South Africa": ("d’Afrique du Sud", "l’Afrique du Sud"), "Australia": ("d’Australie", "l’Australie"), "Guinea": ("de Guinée", "la Guinée"), "Indonesia": ("d’Indonésie", "l’Indonésie"),
    "India": ("d’Inde", "l’Inde"), "France": ("de France", "la France"), "Kuwait": ("du Koweït", "le Koweït"), "Philippines": ("des Philippines", "les Philippines"), "Saudi Arabia": ("d’Arabie saoudite", "l’Arabie saoudite"),
    "Tubarão in Brazil": ("de Tubarão au Brésil", "Tubarão au Brésil"), "West Africa": ("d’Afrique de l’Ouest", "l’Afrique de l’Ouest"),
}
LAND = {
    "Algeria": "Algérie", "Angola": "Angola", "Argentina": "Argentine", "Australia": "Australie", "Azerbaijan": "Azerbaïdjan", "Bahrain": "Bahreïn", "Bolivia": "Bolivie", "Brazil": "Brésil", "Canada": "Canada", "Chile": "Chili", "China": "Chine",
    "Colombia": "Colombie", "DR Congo": "RD Congo", "Cuba": "Cuba", "Egypt": "Égypte", "Finland": "Finlande", "Gabon": "Gabon", "Germany": "Allemagne", "Ghana": "Ghana", "Guinea": "Guinée", "Guyana": "Guyana", "India": "Inde", "Indonesia": "Indonésie",
    "Iran": "Iran", "Iraq": "Irak", "Ivory Coast": "Côte d’Ivoire", "Japan": "Japon", "Kazakhstan": "Kazakhstan", "Kuwait": "Koweït", "Libya": "Libye", "Madagascar": "Madagascar", "Malaysia": "Malaisie", "Mexico": "Mexique", "Mongolia": "Mongolie",
    "Mozambique": "Mozambique", "Myanmar": "Birmanie", "Netherlands": "Pays-Bas", "New Caledonia": "Nouvelle-Calédonie", "Nigeria": "Nigeria", "Norway": "Norvège", "Oman": "Oman", "Pakistan": "Pakistan", "Papua New Guinea": "Papouasie-Nouvelle-Guinée",
    "Peru": "Pérou", "Philippines": "Philippines", "Poland": "Pologne", "Qatar": "Qatar", "Russia": "Russie", "Saudi Arabia": "Arabie saoudite", "South Africa": "Afrique du Sud", "South Korea": "Corée du Sud", "Spain": "Espagne", "Sweden": "Suède",
    "Taiwan": "Taïwan", "Thailand": "Thaïlande", "Trinidad": "Trinité", "Turkey": "Turquie", "UAE": "Émirats arabes unis", "Ukraine": "Ukraine", "United States": "États-Unis", "Venezuela": "Venezuela", "Vietnam": "Vietnam", "Yemen": "Yémen",
    "Zambia": "Zambie", "Zimbabwe": "Zimbabwe",
}


@lru_cache(maxsize=1)
def of_the_map():
    """The French names of the mines, plants and ports that the map knows."""
    out = {}
    read = lambda f: json.loads((WEB / f).read_text(encoding="utf-8"))
    for s in [s for rows in read("sites.json")["sites"].values() for s in rows] + read("reserves.json")["places"]:
        if isinstance(s["n"], list):
            out.setdefault(s["n"][0], s["n"][1])
    for chain in {r[0] for r in read("index.json")}:
        for r in read(f"{chain}.json")["routes"]:
            for port in r["lp"] + r["dp"]:
                if isinstance(port[0], list):
                    out.setdefault(port[0][0], port[0][1])
    return out


# fields that hold a key, a link, a date or the words of somebody else
RAW = {"id", "k", "g", "m", "route", "rate", "chain", "market", "tone", "kind", "url", "day", "d", "built", "session", "month", "state", "group", "since", "last", "week", "load", "land", "p", "same", "written", "c", "source", "src", "ports", "gone"}
KEYS = {"ship", "tax", "other"}            # the kind of a cost, next to its name
SAME = re.compile(r"[$€%/\w³ ]{1,9}|[A-Z0-9]{2,8}")       # units and names that do not change


def texts(page):
    """Every text of the page that a reader sees, without the titles of the press, which stay in their own language."""
    heads = {e["t"] for e in page["news"]["heads"]}
    out = {}

    def walk(v, key):
        if key in RAW:
            return
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, k)
        elif isinstance(v, list):
            for x in v:
                walk(x, key)
        elif isinstance(v, str) and v not in heads and v not in KEYS and not v.startswith("http") and re.search(r"[A-Za-z]", v):
            out.setdefault(v, key)
    walk(page, "")
    for m in page["balance"]["markets"]:                   # the state of a market is a word here and a key elsewhere
        out.setdefault(m["state"], "state")
    return out


def of(page, typed):
    """(what site/fr.json holds, the texts that have no French yet)."""
    known = {**of_the_map(), **LAND, **WORDS, **typed, **SAID}
    seen = texts(page)
    out = {s: known[s] for s in seen if s in known and known[s] != s}
    out.update({f"said {r['k']}": WORDS[f"said {r['k']}"] for rows in page["board"].values() for r in rows if f"said {r['k']}" in WORDS})
    out.update({f"{w} {p}": WAY[p][i] for p in {t[k] for t in page["trades"] + page["ceilings"] + page["freight"]["voyages"] for k in ("frm", "to")} if p in WAY for i, w in enumerate(("from", "to"))})
    return out, sorted(s for s, key in seen.items() if s not in known and s not in WAY and key != "at" and not SAME.fullmatch(s))
