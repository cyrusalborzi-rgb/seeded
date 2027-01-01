"""
Point 1 — drapeaux partout (joueurs ET tournois).

- Images : drapeaux « flag-icons » (licence MIT, © Panayiotis Lipiridis), convertis en petites images PNG 32×24
  rangées dans assets/flags/ (outil : tools/make_flags.py). Le site les reçoit dans une feuille de style
  (classes .fl-fr, .fl-es…), donc aucune requête vers un site extérieur.
- Joueurs : code pays IOC de nos données (FRA, GER, SUI…) → code ISO à 2 lettres (fr, de, ch…).
  Russie et Biélorussie : drapeau affiché aussi (choix de Cyrus, 30/11).
- Tournois : nom du tournoi → pays (liste ci-dessous, à compléter si un nouveau tournoi apparaît sans drapeau).
"""
import base64, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLAG_DIR = ROOT / "assets" / "flags"
NEUTRAL = set()          # aucun joueur sans drapeau (choix de Cyrus, 30/11)

IOC = {"RUS": "ru", "BLR": "by", "AHO": "cw", "ALG": "dz", "AND": "ad", "ARG": "ar", "ARM": "am", "ATG": "ag", "AUS": "au", "AUT": "at", "AZE": "az",
       "BAH": "bs", "BAR": "bb", "BDI": "bi", "BEL": "be", "BEN": "bj", "BER": "bm", "BIH": "ba", "BOL": "bo", "BRA": "br",
       "BRN": "bh", "BUL": "bg", "BWA": "bw", "CAN": "ca", "CGO": "cg", "CHI": "cl", "CHN": "cn", "CIV": "ci", "COD": "cd",
       "COL": "co", "CRC": "cr", "CRO": "hr", "CUB": "cu", "CYP": "cy", "CZE": "cz", "DEN": "dk", "DOM": "do", "ECU": "ec",
       "EGY": "eg", "ESA": "sv", "ESP": "es", "EST": "ee", "FIN": "fi", "FRA": "fr", "GAB": "ga", "GBR": "gb", "GEO": "ge",
       "GER": "de", "GHA": "gh", "GRE": "gr", "GUA": "gt", "GUM": "gu", "HAI": "ht", "HKG": "hk", "HON": "hn", "HUN": "hu",
       "INA": "id", "IND": "in", "IRI": "ir", "IRL": "ie", "IRQ": "iq", "ISL": "is", "ISR": "il", "ITA": "it", "JAM": "jm",
       "JOR": "jo", "JPN": "jp", "KAZ": "kz", "KEN": "ke", "KGZ": "kg", "KOR": "kr", "KSA": "sa", "KUW": "kw", "LAT": "lv",
       "LBN": "lb", "LIB": "lb", "LIE": "li", "LTU": "lt", "LUX": "lu", "LVA": "lv", "MAD": "mg", "MAR": "ma", "MAS": "my",
       "MDA": "md", "MEX": "mx", "MGL": "mn", "MHL": "mh", "MKD": "mk", "MLT": "mt", "MNE": "me", "MON": "mc", "NAM": "na",
       "NCL": "nc", "NED": "nl", "NGR": "ng", "NMI": "mp", "NOR": "no", "NZL": "nz", "OMA": "om", "PAK": "pk", "PAN": "pa",
       "PAR": "py", "PER": "pe", "PHI": "ph", "PNG": "pg", "POL": "pl", "POR": "pt", "PRI": "pr", "PRT": "pt", "PRY": "py",
       "PUR": "pr", "QAT": "qa", "ROU": "ro", "RSA": "za", "RWA": "rw", "SAM": "ws", "SEN": "sn", "SGP": "sg", "SLO": "si",
       "SMR": "sm", "SOL": "sb", "SRB": "rs", "SRI": "lk", "SUI": "ch", "SVK": "sk", "SVN": "si", "SWE": "se", "SYR": "sy",
       "THA": "th", "TJK": "tj", "TKM": "tm", "TOG": "tg", "TPE": "tw", "TTO": "tt", "TUN": "tn", "TUR": "tr", "TWN": "tw",
       "UAE": "ae", "UKR": "ua", "URU": "uy", "URY": "uy", "USA": "us", "UZB": "uz", "VAN": "vu", "VEN": "ve", "VIE": "vn",
       "VNM": "vn", "ZIM": "zw", "ZWE": "zw", "BOT": "bw", "ROM": "ro", "FRG": "de", "YUG": "rs", "TCH": "cz", "SCG": "rs",
       "MAW": "mw", "UGA": "ug", "ZAM": "zm", "CMR": "cm", "ETH": "et", "SUD": "sd", "LBA": "ly", "AFG": "af", "BAN": "bd",
       "NEP": "np", "CAM": "kh", "LAO": "la", "MYA": "mm", "BRU": "bn", "FIJ": "fj", "TGA": "to", "ISV": "vi", "IVB": "vg",
       "CAY": "ky", "ARU": "aw", "GRN": "gd", "LCA": "lc", "VIN": "vc", "SKN": "kn", "DMA": "dm", "GUY": "gy", "SUR": "sr",
       "BIZ": "bz", "NCA": "ni", "MRI": "mu", "SEY": "sc", "MOZ": "mz", "ANG": "ao", "TAN": "tz"}

# Joueurs sans pays dans notre source : complété à la main (vérifié sur Wikipédia / sites officiels, 30/11/2026)
PLAYER_IOC = {"Sascha Gueymard Wayenburg": "FRA", "Marat Sharipov": "RUS", "Andy Andrade": "ECU",
              "Matheus Pucinelli De Almeida": "BRA", "Matheus Pucinelli de Almeida": "BRA", "Svyatoslav Gulin": "RUS",
              "Harry Wendelken": "GBR"}


# Changements de nationalité pas encore suivis par notre source (tableau officiel WTA de Brisbane, 1/1/2027)
PLAYER_NEW_IOC = {"Anastasia Potapova": "AUT", "Daria Kasatkina": "AUS", "Kamilla Rakhimova": "UZB"}


def fix_ioc(name, ioc):
    if name in PLAYER_NEW_IOC:
        return PLAYER_NEW_IOC[name]
    ok = isinstance(ioc, str) and len(ioc) == 3 and ioc.upper() != "NAN"
    return ioc if ok else PLAYER_IOC.get(name)


# Tournoi → pays (ISO 2 lettres). Les tournois « 2 », « 1 », les années et les préfixes ATP/WTA sont retirés avant la recherche.
TOURNEYS = {
 # Grands Chelems, Masters, finales
 "australian open": "au", "roland garros": "fr", "wimbledon": "gb", "us open": "us", "atp finals": "it", "wta finals": "sa",
 "indian wells": "us", "indian wells masters": "us", "miami": "us", "miami masters": "us", "monte carlo": "mc", "monte carlo masters": "mc",
 "madrid": "es", "madrid masters": "es", "rome": "it", "rome masters": "it", "canada masters": "ca", "montreal": "ca", "toronto": "ca",
 "cincinnati": "us", "cincinnati masters": "us", "shanghai": "cn", "shanghai masters": "cn", "paris masters": "fr", "paris": "fr",
 "next gen finals": "sa", "riyadh finals": "sa", "fort worth finals": "us", "cancun finals": "mx", "shenzhen finals": "cn", "guadalajara finals": "mx",
 "united cup": "au",
 # ATP / WTA 250-500 et WTA 1000
 "'s-hertogenbosch": "nl", "abu dhabi": "ae", "acapulco": "mx", "adelaide": "au", "almaty": "kz", "astana": "kz", "athens": "gr",
 "auckland": "nz", "austin": "us", "bad homburg": "de", "barcelona": "es", "basel": "ch", "bastad": "se", "beijing": "cn",
 "berlin": "de", "birmingham": "gb", "bogota": "co", "brisbane": "au", "brussels": "be", "bucharest": "ro", "buenos aires": "ar",
 "charleston": "us", "chengdu": "cn", "chennai": "in", "cleveland": "us", "cluj-napoca": "ro", "cordoba": "ar", "dallas": "us",
 "delray beach": "us", "doha": "qa", "dubai": "ae", "eastbourne": "gb", "estoril": "pt", "geneva": "ch", "gstaad": "ch",
 "guadalajara": "mx", "guangzhou": "cn", "halle": "de", "hamburg": "de", "hangzhou": "cn", "hobart": "au", "hong kong": "hk",
 "houston": "us", "hua hin": "th", "ilkley": "gb", "istanbul": "tr", "jiujiang": "cn", "kitzbuhel": "at", "linz": "at",
 "london": "gb", "queen's club": "gb", "los cabos": "mx", "lyon": "fr", "mallorca": "es", "marrakech": "ma", "marseille": "fr",
 "memphis": "us", "merida": "mx", "mérida": "mx", "metz": "fr", "open metz-grand est": "fr", "monterrey": "mx", "montpellier": "fr",
 "munich": "de", "newport": "us", "ningbo": "cn", "nottingham": "gb", "osaka": "jp", "ostrava": "cz", "palermo": "it",
 "parma": "it", "prague": "cz", "quebec city": "ca", "rabat": "ma", "rio de janeiro": "br", "rotterdam": "nl", "san diego": "us",
 "santiago": "cl", "sao paulo": "br", "são paulo": "br", "seoul": "kr", "singapore": "sg", "stockholm": "se", "strasbourg": "fr",
 "stuttgart": "de", "tokyo": "jp", "umag": "hr", "vienna": "at", "washington": "us", "winston-salem": "us", "wuhan": "cn",
 "zhengzhou": "cn", "tallinn": "ee", "hertogenbosch": "nl", "nsw open": "au", "monastir": "tn", "seville": "es", "valencia": "es",
 "antwerp": "be", "sofia": "bg", "belgrade": "rs", "gijon": "es", "tel aviv": "il", "pune": "in", "dobrich": "bg", "budapest": "hu",
 "warsaw": "pl", "lausanne": "ch", "rouen": "fr", "angers": "fr", "limoges": "fr", "montreux": "ch", "midland": "us",
 "luxembourg": "lu", "moscow": "ru", "st. petersburg": "ru", "saint petersburg": "ru", "zhuhai": "cn", "nanchang": "cn",
 "tianjin": "cn", "hiroshima": "jp", "tashkent": "uz", "portoroz": "si", "granby": "ca", "hua hin 1": "th", "pattaya": "th",
 "kuala lumpur": "my", "nur-sultan": "kz", "courmayeur": "it", "biel": "ch", "copenhagen": "dk", "katowice": "pl",
 "taipei": "tw", "abidjan": "ci", "manama": "bh", "dublin": "ie", "glasgow": "gb",
 # Challengers (et noms de sponsors vus dans les données)
 "aix-en-provence": "fr", "alicante": "es", "asuncion": "py", "augsburg": "de", "bari": "it", "barletta": "it", "baton rouge": "us",
 "bengaluru": "in", "bloomfield hills": "us", "bonn": "de", "bordeaux": "fr", "brest open groupe vert": "fr", "brest": "fr",
 "brisbane qtc tennis international": "au", "banca mediolanum florence open": "it", "florence": "it", "braga open": "pt", "braga": "pt",
 "brasilia": "br", "brasov": "ro", "bratislava": "sk", "braunschweig": "de", "brazzaville": "cg", "brownsburg": "us",
 "bucaramanga": "co", "buenos aires challenger": "ar", "bunschoten": "nl", "busan": "kr", "challenger banque nationale de drummondville": "ca",
 "drummondville": "ca", "cagliari": "it", "campinas": "br", "canberra": "au", "cancun": "mx", "cap cana": "do", "cary": "us",
 "cassis": "fr", "catania": "it", "cattolica": "it", "centurion": "za", "cervia": "it", "cesenatico": "it",
 "challenger ciudad de guayaquil": "ec", "guayaquil": "ec", "challenger dove men+care antofagasta": "cl", "antofagasta": "cl",
 "champaign": "us", "cherbourg": "fr", "co'met orleans open": "fr", "orleans": "fr", "columbus challenger": "us", "columbus": "us",
 "como": "it", "concepcion": "cl", "copa internacional de tenis": "mx", "cordenons": "it", "costa do sauipe open": "br",
 "crete": "gr", "del monte lisboa belém open": "pt", "lisbon": "pt", "eugene seoul open": "kr", "eupago porto open": "pt",
 "porto": "pt", "porto (ctp)": "pt", "ferrero challenger": "it", "alba": "it", "fort worth challenger": "us", "fort worth": "us",
 "francavilla al mare": "it", "genoa": "it", "genoa (nuova valletta)": "it", "grodzisk mazowiecki": "pl",
 "guangzhou huangpu international tennis open": "cn", "guangzhou nansha international challenger": "cn", "gwangju": "kr",
 "hagen": "de", "heilbronn": "de", "helsinki": "fi", "hersonissos challenger": "gr", "hersonissos": "gr", "hyogo noah challenger": "jp",
 "iasi": "ro", "igma open": "br", "istanbul challenger ted open": "tr", "itajai": "br", "jinan open": "cn", "jinan": "cn",
 "jingshan open": "cn", "jonathan fried men's pro challenger": "us", "kia open cali": "co", "cali": "co", "kigali": "rw",
 "kingston": "jm", "knoxville challenger": "us", "knoxville": "us", "koblenz": "de", "kosice": "sk", "lexington": "us",
 "liberec": "cz", "liege": "be", "lille": "fr", "lincoln": "us", "little rock": "us", "lugano": "ch", "maia open": "pt", "maia": "pt",
 "manacor": "es", "manila": "ph", "marketbeat open": "us", "matsuyama": "jp", "mauthausen": "at", "menorca": "es",
 "metepec": "mx", "mexico city": "mx", "milan": "it", "miyazaki": "jp", "moldova": "md", "chisinau": "md", "monza": "it",
 "morelia": "mx", "morelos": "mx", "murcia": "es", "naples": "it", "new delhi": "in", "nonthaburi": "th", "noumea": "nc",
 "oeiras": "pt", "olbia challenger": "it", "olbia": "it", "open de vendée": "fr", "pau": "fr", "perugia": "it", "phan thiet": "vn",
 "phoenix": "us", "piracicaba": "br", "plovdiv": "bg", "poznan": "pl", "pozoblanco": "es", "prostejov": "cz", "quimper": "fr",
 "quito": "ec", "rennes": "fr", "road to the rolex shanghai masters": "cn", "roehampton": "gb", "rosario": "ar", "royan": "fr",
 "saint-brieuc": "fr", "saint-tropez open": "fr", "saint-tropez": "fr", "samsun": "tr", "san luis potosi": "mx", "san marino": "sm",
 "san miguel de tucuman": "ar", "santa cruz": "bo", "santa cruz de la sierra": "bo", "santos": "br", "sao leopoldo": "br",
 "sarasota": "us", "savannah": "us", "segovia": "es", "shymkent": "kz", "sion": "ch", "slovak open": "sk", "soma bay": "eg",
 "split": "hr", "szczecin": "pl", "taiwan santaizi challenger": "tw", "tallahassee": "us", "tampere": "fi", "targu mures": "ro",
 "tenerife": "es", "thionville": "fr", "tiburon challenger": "us", "tiburon": "us", "tigre": "ar", "todi": "it", "trieste": "it",
 "troyes": "fr", "tulln": "at", "tunis": "tn", "tyler": "us", "uruguay open": "uy", "montevideo": "uy", "vancouver": "ca",
 "vicenza": "it", "villa maria": "ar", "winnipeg": "ca", "wuning": "cn", "wuxi": "cn", "yokkaichi": "jp", "zadar": "hr",
 "zagreb": "hr", "zhangjiagang": "cn", "zug": "ch", "città di biella": "it", "biella": "it",
 "l'open auvergne-rhone-alpes de roanne": "fr", "roanne": "fr", "abidjan 2": "ci", "orlando": "us", "charlottesville": "us",
 "champaign-urbana": "us", "temuco": "cl", "lima": "pe", "guayaquil challenger": "ec", "ortisei": "it", "bergamo": "it",
 "maspalomas": "es", "valencia challenger": "es", "sanremo": "it", "salzburg": "at", "luedenscheid": "de", "amersfoort": "nl",
 "meerbusch": "de", "ismaning": "de", "eckental": "de", "mouilleron-le-captif": "fr", "brest challenger": "fr", "andria": "it",
 "bratislava 2": "sk", "helsingborg": "se", "nottingham 1": "gb", "nottingham 3": "gb", "porto alegre": "br", "florianopolis": "br",
 "san benedetto": "it", "verona": "it", "trento": "it", "modena": "it", "danderyd": "se", "kobe": "jp", "shenzhen": "cn",
 "sydney": "au", "perth": "au", "playford": "au", "burnie": "au", "launceston": "au", "traralgon": "au", "bendigo": "au",
}

# Tournois disparus ou anciens noms (palmarès depuis 1990, point 10)
PAST = {
    "fairfield": "us",
    "las vegas": "us",
    "atlanta": "us",
    "chicago": "us",
    "aptos": "us",
    "newport beach": "us",
    "rome, ga": "us",
    "stockton": "us",
    "binghamton": "us",
    "sioux falls": "us",
    "sacramento": "us",
    "sumter": "us",
    "indianapolis": "us",
    "waco": "us",
    "winston salem": "us",
    "winnetka": "us",
    "sunrise": "us",
    "new haven": "us",
    "carson": "us",
    "stanford, ca": "us",
    "maui": "us",
    "san jose": "us",
    "stanford": "us",
    "new york": "us",
    "palmas del mar": "pr",
    "salinas": "ec",
    "sibiu": "ro",
    "yokohama": "jp",
    "toyota": "jp",
    "kyoto": "jp",
    "japan open tokyo": "jp",
    "antalya": "tr",
    "mersin": "tr",
    "eskisehir": "tr",
    "izmir": "tr",
    "turin": "it",
    "forli": "it",
    "sassuolo": "it",
    "genova": "it",
    "napoli": "it",
    "caltanissetta": "it",
    "rovereto": "it",
    "francavilla": "it",
    "roseto degli abruzzi": "it",
    "alessandria": "it",
    "recanati": "it",
    "cortina": "it",
    "orbetello": "it",
    "mestre": "it",
    "san remo": "it",
    "san benedetto del tronto": "it",
    "vercelli": "it",
    "manerbio": "it",
    "sardinia": "it",
    "buenos aires (argentino)": "ar",
    "buenos aires": "ar",
    "corrientes": "ar",
    "banja luka": "ba",
    "sarajevo": "ba",
    "santo domingo": "do",
    "bangkok": "th",
    "blois": "fr",
    "mouilleron le captif": "fr",
    "aix en provence": "fr",
    "st. brieuc": "fr",
    "le gosier": "fr",
    "nice": "fr",
    "st. tropez": "fr",
    "st. remy": "fr",
    "andrezieux": "fr",
    "toulouse": "fr",
    "punta del este": "uy",
    "puerto vallarta": "mx",
    "cuernavaca (morelos)": "mx",
    "cuernavaca": "mx",
    "aguascalientes": "mx",
    "leon": "mx",
    "bad waltersdorf": "at",
    "poertschach": "at",
    "marbella": "es",
    "villena": "es",
    "girona": "es",
    "malaga": "es",
    "les franqueses del valles": "es",
    "gran canaria": "es",
    "montemar": "es",
    "coquimbo": "cl",
    "vina del mar": "cl",
    "santa fe": "ar",
    "surbiton": "gb",
    "jersey": "gb",
    "mohammedia": "ma",
    "casablanca": "ma",
    "tanger": "ma",
    "kenitra": "ma",
    "meknes": "ma",
    "samarkand": "uz",
    "karshi": "uz",
    "fergana": "uz",
    "shenzhen (longhua)": "cn",
    "shenzhen (luohu)": "cn",
    "shenzhen (futian)": "cn",
    "guangzhou (huangpu)": "cn",
    "suzhou": "cn",
    "an-ning": "cn",
    "anning": "cn",
    "quanzhou": "cn",
    "skopje": "mk",
    "calgary": "ca",
    "gatineau": "ca",
    "curitiba": "br",
    "costa do sauipe": "br",
    "blumenau": "br",
    "salvador de bahia": "br",
    "poprad tatry": "sk",
    "mons": "be",
    "ottignies-louvain-la-neuve": "be",
    "furth": "de",
    "heilbronn ii": "de",
    "heilbronn - bad rappenau": "de",
    "heilbronn": "de",
    "karlsruhe": "de",
    "marburg": "de",
    "aachen": "de",
    "pullach": "de",
    "troisdorf": "de",
    "cologne": "de",
    "nuremberg": "de",
    "potchefstroom": "za",
    "penza": "ru",
    "st petersburg": "ru",
    "saransk": "ru",
    "great ocean road open": "au",
    "murray river open": "au",
    "caloundra": "au",
    "melbourne": "au",
    "phillip island trophy": "au",
    "gippsland trophy": "au",
    "alphen": "nl",
    "alphen aan den rijn": "nl",
    "scheveningen": "nl",
    "rosmalen": "nl",
    "lima - los inkas": "pe",
    "lima": "pe",
    "ambato": "ec",
    "manta": "ec",
    "vilnius": "lt",
    "barranquilla": "co",
    "medellin": "co",
    "bogota (los lagartos)": "co",
    "szekesfehervar": "hu",
    "losinj": "hr",
    "rijeka": "hr",
    "serbia": "rs",
    "jonkoping": "se",
    "nur sultan": "kz",
    "sopot": "pl",
    "raanana": "il",
    "bermuda": "bm",
    "kyiv": "ua",
    "kolkata": "in",
    "bangalore": "in",
    "tbilisi": "ge",
    "yeongwol": "kr",
    "ljubljana": "si",
    "baku": "az",
}
for _k, _v in PAST.items():
    TOURNEYS.setdefault(_k, _v)


def iso_player(ioc):
    if not ioc or ioc in NEUTRAL:
        return None
    return IOC.get(str(ioc).upper())


def _key(name):
    n = str(name or "").strip().lower()
    n = re.sub(r"^(atp|wta)\s+(?!finals)", "", n)
    n = re.sub(r"\s+\d{4}$", "", n)
    return n


def iso_tourney(name):
    n = _key(name)
    if n in TOURNEYS:
        return TOURNEYS[n]
    n2 = re.sub(r"\s+\d+$", "", n)                 # « Plovdiv 3 », « Crete 1 »
    if n2 in TOURNEYS:
        return TOURNEYS[n2]
    n2 = re.sub(r"\s+#\d+$", "", n2)                # « Brisbane QTC Tennis International #3 »
    if n2 in TOURNEYS:
        return TOURNEYS[n2]
    n3 = re.sub(r"\s+(challenger|open)$", "", n2)
    if n3 in TOURNEYS:
        return TOURNEYS[n3]
    n4 = re.sub(r"\s*\(.*\)$|\s+-\s+.*$|\s+ii$", "", n3)   # « Buenos Aires (Argentino) », « Heilbronn - Bad Rappenau »
    return TOURNEYS.get(n4)


def needed():
    return sorted(set(IOC.values()) | set(TOURNEYS.values()))


def css():
    """Feuille de style des drapeaux (images intégrées) : .fl + une classe .fl-xx par pays disponible."""
    out = [".fl{display:inline-block;width:16px;height:12px;margin-right:5px;vertical-align:-1px;background:#e5e5e5 center/cover no-repeat;"
           "box-shadow:0 0 0 1px rgba(0,0,0,.15);border-radius:1px;flex:none}"]
    for f in sorted(FLAG_DIR.glob("*.png")):
        out.append(f".fl-{f.stem}{{background-image:url(data:image/png;base64,{base64.b64encode(f.read_bytes()).decode()})}}")
    return "\n".join(out)
