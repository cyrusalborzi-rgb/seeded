"""
Point 16 — vraie date de chaque match, via Matchstat (RapidAPI, plan gratuit, même clé que le classement).

Notre source de résultats ne donne souvent que la date de début du tournoi. Matchstat donne la date de chaque match
(GET /tennis/v2/{atp|wta}/tournament/results/{season_id}). Ce robot :
- relève le calendrier Matchstat de l'année en cours et de l'année d'avant (1 appel par circuit et par an, au plus 1 fois / 7 jours) ;
- relève les résultats des tournois de la semaine (chaque nuit tant qu'un tournoi peut encore avoir des matchs),
  puis rattrape les 12 derniers mois petit à petit, du plus récent au plus ancien ;
- ne garde que date, tour et noms des deux joueurs (vainqueur, perdant) : fichiers data/match_dates_{atp,wta}.json,
  dans le cache privé du robot, JAMAIS commités (pas de redistribution brute) ;
- respecte le quota gratuit (50 appels/jour, partagé avec le classement) : s'arrête dès qu'il reste RESERVE appels,
  et au plus MAX_CALLS appels par passage.
Jamais bloquant : en cas d'erreur, on garde ce qu'on a.
"""
import json, os, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta, timezone
from paths import DATA

HOST = "tennis-api-atp-wta-itf.p.rapidapi.com"
KEY = os.environ.get("MATCHSTAT_KEY", "").strip()
MAX_CALLS = 42          # par passage (fiches joueurs + dates des matchs)
PROFILE_MAX = 12        # point 20 : fiches joueurs relevées par passage (le reste du quota va aux dates des matchs)
PROFILE_MAX_FREE = 30   # 21/12 (go de Cyrus) : dès que le rattrapage des dates est fini, le quota libéré va aux fiches
PROFILE_TOP = {"atp": 300, "wta": 300}   # fiches jusqu'à ce rang (21/12 : WTA 150 → 300, comme les 300 joueuses du site depuis v0.58)
PROFILE_DAYS = 90       # une fiche est relevée à nouveau après 90 jours (entraîneur, poids… peuvent changer)
DRAW_RESERVE = 1        # 1/1 : les tableaux peuvent utiliser presque tout le quota (tirages publiés dans la journée)
DRAW_AGAIN = 3          # 1/1 (point 5, go de Cyrus) : une fois les fiches rattrapées, un tableau est relu dès que son relevé a 3 h (3 passages par jour)
AGAIN_RESERVE = 3       # ces relectures laissent quelques appels aux tableaux pas encore tirés
PROFILE_LATE = 20       # « fiches rattrapées » = au plus 20 fiches jamais relevées (le top 300 bouge un peu chaque semaine)
CAL_V = 2               # 1/1 : version du calendrier gardé (2 = avec les Challengers 125)
RESERVE = 6             # appels gardés pour le classement du lendemain et les relances
WINDOW = 380            # jours de rattrapage (pages joueurs = 12 mois)
LIVE_DAYS = 18          # un tournoi commencé il y a moins de 18 jours peut encore avoir des matchs : relevé chaque nuit
left = None             # appels restants aujourd'hui (lu dans les en-têtes de Matchstat)
reset_at = None         # heure (UTC) de remise à zéro du quota
calls = 0
GAP = 5.0               # secondes entre deux appels : Matchstat refuse les rafales (erreur 429 vue le 1/12 après ~15 appels d'affilée)
_last = 0.0
stopped = False         # 429 malgré l'attente : on arrête tout pour ce passage (chaque refus compte quand même dans le quota)
QUOTA = DATA / "matchstat_quota.json"   # dernier état connu du quota : évite de « tester » le quota quand il est déjà épuisé


def get(path, retry=True):
    global left, calls, reset_at, _last, stopped
    wait = GAP - (time.time() - _last)
    if wait > 0:
        time.sleep(wait)
    _last = time.time()
    req = urllib.request.Request(f"https://{HOST}{path}", headers={"X-RapidAPI-Key": KEY, "X-RapidAPI-Host": HOST})
    try:
        r = urllib.request.urlopen(req, timeout=40)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            calls += 1
            if retry:
                print("Matchstat : trop d'appels d'affilée (429), pause de 60 s puis nouvel essai")
                time.sleep(60)
                return get(path, retry=False)
            stopped = True
        raise
    with r:
        calls += 1
        v = r.headers.get("X-RateLimit-Requests-Remaining")
        left = int(v) if v and v.isdigit() else left
        rs = r.headers.get("X-RateLimit-Requests-Reset")
        if rs and rs.isdigit():
            reset_at = (datetime.now(timezone.utc) + timedelta(seconds=int(rs))).isoformat(timespec="minutes")
        return json.loads(r.read().decode("utf-8"))


def can_call(reserve=None):
    return not stopped and calls < MAX_CALLS and (left is None or left > (RESERVE if reserve is None else reserve))


def keep(tour, ev):
    """Tournois utiles : circuit principal + Challengers (ATP) ; circuit principal (WTA). Pas d'ITF ni de WTA 125 (absents de nos données)."""
    tier = str(ev.get("tier") or "").lower()
    if "itf" in tier or "future" in tier or ("125" in tier and tour == "wta"):     # 1/1 : les Challengers 125 (ATP) étaient écartés avec les WTA 125
        return False
    return (ev.get("rankId") or 0) >= (1 if tour == "atp" else 2) or "grand slam" in tier or "finals" in tier


def _prof(d):
    """Garde seulement les champs utiles de la fiche Matchstat."""
    d = d.get("data") or d
    inf = d.get("information") or {}
    return {"id": d.get("id"), "birthday": str(d.get("birthday") or "")[:10] or None, "turned_pro": inf.get("turnedPro"),
            "weight": inf.get("weight"), "height": inf.get("height") or d.get("height"), "birthplace": inf.get("birthplace"),
            "residence": inf.get("residence"), "plays": inf.get("plays"), "coach": inf.get("coach") or d.get("coach")}


def profiles_missing():
    """Nombre de joueurs du top 300 (ATP + WTA) dont la fiche n'a jamais été relevée ; None si le classement manque."""
    n, seen = 0, 0
    for tour in ("atp", "wta"):
        try:
            rows = json.loads((DATA / f"rankings_{tour}.json").read_text())["rows"]
        except (OSError, ValueError, KeyError):
            return None
        f = DATA / f"ms_profiles_{tour}.json"
        st = json.loads(f.read_text()) if f.exists() else {}
        n += sum(1 for x in rows if x["pos"] <= PROFILE_TOP[tour] and (x["name"] not in st or st[x["name"]].get("error") == 429))
        seen += len(rows)
    return n if seen else None


def profiles(today, now, cap=PROFILE_MAX, pending=0):
    """Point 20 : fiches joueurs (date de naissance, jeu, entraîneur, pro depuis…), du n°1 vers le bas, PROFILE_MAX par passage."""
    import urllib.parse
    todo = []
    st = {}
    for tour in ("atp", "wta"):
        f = DATA / f"ms_profiles_{tour}.json"
        st[tour] = json.loads(f.read_text()) if f.exists() else {}
        try:
            rows = json.loads((DATA / f"rankings_{tour}.json").read_text())["rows"]
        except (OSError, ValueError, KeyError):
            continue
        for x in rows:
            if x["pos"] > PROFILE_TOP[tour]:
                continue
            p = st[tour].get(x["name"])
            age = (today - date.fromisoformat(p["fetched"][:10])).days if p else None
            # à relever : jamais relevée, trop vieille, refusée pour rafale (429, 1/12), ou en erreur depuis plus de 7 jours
            if not p or age >= PROFILE_DAYS or p.get("error") == 429 or ("error" in p and age >= 7):
                todo.append((x["pos"], tour, x))
    todo.sort(key=lambda t: (t[0], t[1]))
    got, names = 0, []
    for _, tour, x in todo:
        if got >= cap or not can_call(RESERVE + pending):       # 1/1 : on garde de quoi redemander les tableaux pas encore tirés aux passages de 11 h et 15 h
            break
        key = x.get("id") or urllib.parse.quote(x["name"])
        try:
            body = get(f"/tennis/v2/{tour}/player/profile/{key}")
            st[tour][x["name"]] = {"fetched": now, **_prof(body)}
            names.append(f"{x['name']} ({tour.upper()} n°{x['pos']})")
        except urllib.error.HTTPError as e:              # nom partagé par plusieurs joueurs, joueur inconnu… : on note et on passe
            if e.code == 429:                            # refus pour rafale : on réessaiera au prochain passage
                print(f"fiche {x['name']} : refusée (429)"); continue
            st[tour][x["name"]] = {"fetched": now, "error": e.code}
            names.append(f"{x['name']} ({tour.upper()} n°{x['pos']}, erreur {e.code})")
        except (urllib.error.URLError, ValueError, TimeoutError) as e:
            print(f"fiche {x['name']} : échec ({e})"); continue
        got += 1
    for tour in ("atp", "wta"):
        if st.get(tour) is not None:
            (DATA / f"ms_profiles_{tour}.json").write_text(json.dumps(st[tour], ensure_ascii=False))
    n = {t: sum(1 for v in st.get(t, {}).values() if "error" not in v) for t in ("atp", "wta")}
    print(f"fiches joueurs : {got} relevée(s) · en cache ATP {n['atp']}, WTA {n['wta']} · reste {max(0, len(todo) - got)}")
    if names:
        print("fiches relevées :", ", ".join(names))
    errs = [f"{k} ({t.upper()}, erreur {v['error']})" for t in ("atp", "wta") for k, v in st.get(t, {}).items() if "error" in v]
    if errs:
        print("fiches en erreur (réessayées plus tard) :", ", ".join(errs))


# ---- point 10 (300 joueuses WTA, « go » de Cyrus le 2/12) : résultats WTA 125 + ITF W100/W75 des 12 derniers mois.
# COLLECTE SEULEMENT : rien n'est utilisé par le modèle ni affiché tant que les tests ne sont pas faits et validés.
# Fichier data/ms_wta_extra.json : cache privé du robot, JAMAIS commité.
EXTRA_MAX = 30          # tournois relevés au plus par passage (priorité de Cyrus : avant les fiches et les dates)
EXTRA_DAYS = (10, 370)  # tournois commencés il y a 10 à 370 jours (finis) ; les tournois en cours viendront avec l'intégration
EXTRA_ITF = ("W100", "W75")


def _extra_keep(e):
    tier, name = str(e.get("tier") or ""), str(e.get("name") or "")
    return tier == "WTA 125" or ("ITF" in tier and name.split(" ")[0] in EXTRA_ITF)


def wta_extra(today, now):
    f = DATA / "ms_wta_extra.json"
    st = json.loads(f.read_text()) if f.exists() else {}
    cal, res = st.setdefault("cal", {}), st.setdefault("res", {})
    for y in (today.year - 1, today.year):
        c = cal.get(str(y))
        if (not c or (y == today.year and (today - date.fromisoformat(c["fetched"][:10])).days >= 7)) and can_call():
            try:
                body = get(f"/tennis/v2/wta/tournament/calendar/{y}")
                cal[str(y)] = {"fetched": now, "events": [{"id": e["id"], "name": e.get("name"), "d": str(e.get("date", ""))[:10],
                               "tier": e.get("tier"), "court": (e.get("court") or {}).get("name"), "cc": (e.get("country") or {}).get("acronym")}
                               for e in body.get("data", []) if _extra_keep(e) and e.get("id") and e.get("date")]}
                print(f"WTA 125/ITF : calendrier {y} → {len(cal[str(y)]['events'])} tournois (WTA 125, W100, W75)")
            except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as e:
                print(f"WTA 125/ITF : calendrier {y} en échec ({e})")
    todo = []
    for y in (today.year, today.year - 1):
        for e in (cal.get(str(y)) or {}).get("events", []):
            age = (today - date.fromisoformat(e["d"])).days
            if EXTRA_DAYS[0] <= age <= EXTRA_DAYS[1] and str(e["id"]) not in res and all(t["id"] != e["id"] for t in todo):
                todo.append(e)
    todo.sort(key=lambda e: e["d"], reverse=True)       # du plus récent au plus ancien
    got = 0
    for e in todo:
        if got >= EXTRA_MAX or not can_call():
            break
        try:
            body = get(f"/tennis/v2/wta/tournament/results/{e['id']}")
        except (urllib.error.URLError, ValueError, TimeoutError) as ex:
            print(f"WTA 125/ITF : {e['name']} en échec ({ex})"); continue
        rows = []
        data = body.get("data") or {}
        for q, key in ((0, "singles"), (1, "qualifying")):
            for x in data.get(key) or []:
                p1, p2 = x.get("player1") or {}, x.get("player2") or {}
                if not x.get("result") or not p1.get("name") or not p2.get("name"):
                    continue
                w, l = (p1, p2) if x.get("match_winner") in (None, x.get("player1Id")) else (p2, p1)
                rows.append([str(x.get("date") or "")[:10], x.get("roundId"), w["name"], l["name"], w.get("countryAcr"), l.get("countryAcr"),
                             x.get("result"), x.get("result_type"), x.get("best_of"), q, w.get("id"), l.get("id")])
        res[str(e["id"])] = {"name": e["name"], "d": e["d"], "tier": e["tier"], "court": e.get("court"), "cc": e.get("cc"), "fetched": now, "m": rows}
        got += 1
    f.write_text(json.dumps(st, ensure_ascii=False))
    n = sum(len(v["m"]) for v in res.values())
    print(f"WTA 125/ITF : {got} tournoi(s) relevé(s) cette nuit · en cache {len(res)} tournois, {n} matchs · reste à relever : {max(0, len(todo) - got)}")


DRAW_BEFORE = 6         # point 17 : on cherche le tableau dès 6 jours avant la date du tournoi (tirage ~2-4 jours avant)
DRAW_AFTER = 16         # … et on le suit jusqu'à 16 jours après (Grand Chelem : 2 semaines + 1 jour)
DRAW_MAX = 16           # tableaux relevés au plus par passage (le reste du quota va aux fiches puis aux dates)


def _side(p, seed, entry):
    p = p or {}
    s = str(p.get("seed") or seed or "").strip()
    return [p.get("name"), p.get("id"), s if s.isdigit() else None,
            (entry or (s.upper() if s and not s.isdigit() else "")) or None, p.get("countryAcr"), bool(p.get("tbd"))]


def draws(today, now, cals, again=False):
    """Point 17 : tableau de chaque tournoi en cours ou à venir (GET /tennis/v2/tournament/{tour}/{id}/{année}/draws).
    Circuit principal ATP et WTA d'abord, puis Challengers ATP. Une fois par passage tant que le tournoi n'est pas fini.
    again (fiches rattrapées) : un tableau déjà sorti est relu à chaque passage (forfaits et remplaçants le jour même).
    Ne garde que le simple : position, tour, joueurs (nom, id, tête de série, statut Q/WC/LL…, pays), vainqueur, score, date.
    Fichiers data/draws_{tour}.json : cache privé du robot, JAMAIS commités."""
    todo = []
    st = {}
    for tour in ("atp", "wta"):
        f = DATA / f"draws_{tour}.json"
        st[tour] = json.loads(f.read_text()) if f.exists() else {}
        cal = cals.get(tour, {})
        for y in (today.year - 1, today.year, today.year + 1):
            for e in (cal.get(str(y)) or {}).get("events", []):
                tier = str(e.get("tier") or "").lower()
                nm = str(e.get("name") or "").lower()
                if ("finals" in tier or "cup" in tier or "olymp" in tier
                        or "davis cup" in nm or "billie jean" in nm or "united cup" in nm):   # poules ou par équipes : pas un tableau
                    continue          # (2/12 : les rencontres de Coupe Davis passaient par le nom, 7 appels perdus par nuit)
                dd = (today - date.fromisoformat(e["d"])).days
                if dd < -DRAW_BEFORE or dd > DRAW_AFTER:
                    continue
                old = st[tour].get(str(e["id"]))
                age = _hours(old.get("fetched"), now) if old else 999
                if old and (old.get("final") or age < (3 if not old.get("rows") else DRAW_AGAIN if again else 20)):
                    continue      # chaque mise en ligne relance le robot : pas deux relevés du même tableau dans la journée
                chal = (e.get("rank") or 0) <= 1 and tour == "atp" and "grand slam" not in tier
                relit = bool(old and old.get("rows") and age < 20)        # déjà relevé il y a moins de 20 h : passe après les autres
                todo.append((1 if chal else 0, relit, abs(dd), tour, e))
    todo.sort(key=lambda x: x[:3])
    n = 0
    for _, relit, _, tour, e in todo:
        if n >= DRAW_MAX or not can_call(DRAW_RESERVE):
            break
        if relit and not can_call(AGAIN_RESERVE):
            continue
        try:
            body = get(f"/tennis/v2/tournament/{tour}/{e['id']}/{e['d'][:4]}/draws?fullBracket=true")
        except (urllib.error.URLError, ValueError, TimeoutError) as ex:
            print(f"tableau {tour.upper()} : {e['name']} en échec ({ex})"); continue
        n += 1
        d = body.get("data", body) if isinstance(body, dict) else {}
        rows = []
        for x in (d.get("singles") or []) if isinstance(d, dict) else []:
            rows.append([x.get("draw"), x.get("roundId"), _side(x.get("player1"), x.get("seed1"), x.get("winner_entry")),
                         _side(x.get("player2"), x.get("seed2"), x.get("loser_entry")), x.get("winnerId"),
                         x.get("result") or "", str(x.get("date") or "")[:10], bool(x.get("bye") or x.get("isBye"))])
        dm = []                                   # dates des matchs (même format que match_dates : date, tour, vainqueur, perdant)
        for x in ((d.get("singles") or []) + (d.get("qualifying") or [])) if isinstance(d, dict) else []:
            p1, p2, w = (x.get("player1") or {}), (x.get("player2") or {}), x.get("winnerId")
            if x.get("result") and x.get("date") and w and p1.get("name") and p2.get("name") and not (p1.get("tbd") or p2.get("tbd")):
                win, los = (p1, p2) if w == p1.get("id") else (p2, p1)
                dm.append([str(x["date"])[:10], x.get("roundId"), win["name"], los["name"]])
        r1 = [r for r in rows if r[1] == min((r[1] for r in rows if r[1] is not None), default=None)]
        real = sum(1 for r in r1 for s in (r[2], r[3]) if s[0] and not s[5] and s[0] != "TBA")
        fin = [r for r in rows if r[1] == 12 and r[4]]
        prev = st[tour].get(str(e["id"])) or {}
        if prev.get("rows") and not real:              # réponse vide alors que le tableau était sorti : on garde l'ancien
            print(f"tableau {tour.upper()} : {e['name']} → réponse vide, on garde le relevé précédent"); continue
        was = {(r[0], r[1], i): r[i][1] for r in prev.get("rows", []) for i in (2, 3) if r[i][1] and not r[i][5]}
        moved = sum(1 for r in r1 for i in (2, 3) if was.get((r[0], r[1], i)) and r[i][1] and was[(r[0], r[1], i)] != r[i][1])
        dd = (today - date.fromisoformat(e["d"])).days
        st[tour][str(e["id"])] = {"name": e["name"], "d": e["d"], "tier": e.get("tier"), "court": e.get("court"),
                                  "rank": e.get("rank"), "cc": e.get("cc"), "fetched": now,
                                  "final": bool(fin) or dd > DRAW_AFTER, "rows": rows if real else [], "dm": dm}
        print(f"tableau {tour.upper()} : {e['name']} ({e['d']}) → " +
              (f"{len(r1) * 2} places, {real} joueurs connus" + (f" · {moved} place(s) changée(s)" if moved else "") + (" · terminé" if fin else "") if real else "pas encore tiré"))
    for tour in ("atp", "wta"):
        keep_ = {k: v for k, v in st[tour].items()
                 if (today - date.fromisoformat(v["d"])).days <= 60}                   # on oublie les tableaux de plus de 2 mois
        if keep_ or (DATA / f"draws_{tour}.json").exists():
            (DATA / f"draws_{tour}.json").write_text(json.dumps(keep_, ensure_ascii=False))
    if todo:
        print(f"tableaux : {n} relevé(s), {max(0, len(todo) - n)} en attente")
    # tableaux relevés depuis moins de 20 h : leurs dates de matchs remplacent l'appel « résultats » du même tournoi
    return {(tour, k): v for tour in st for k, v in st[tour].items() if v.get("dm") is not None and _hours(v.get("fetched"), now) < 20}


def _hours(a, b):
    try:
        return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 3600
    except (TypeError, ValueError):
        return 1e9


def main():
    if not KEY:
        print("dates des matchs : pas de clé MATCHSTAT_KEY → ignoré"); return
    DATA.mkdir(exist_ok=True)
    global left
    try:                                          # quota déjà épuisé lors d'un passage précédent ? (plusieurs passages par jour)
        q = json.loads(QUOTA.read_text())
        if q.get("reset_at") and datetime.fromisoformat(q["reset_at"]) > datetime.now(timezone.utc):
            left = q.get("left")
    except (OSError, ValueError):
        pass
    if left is not None and left <= DRAW_RESERVE:
        print(f"dates des matchs : quota du jour presque épuisé ({left} appels restants) → rien à faire"); return
    today = date.today()
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    files, states, todo = {}, {}, []
    for tour in ("atp", "wta"):
        f = files[tour] = DATA / f"match_dates_{tour}.json"
        st = states[tour] = json.loads(f.read_text()) if f.exists() else {}
        cal, seasons = st.setdefault("cal", {}), st.setdefault("seasons", {})
        # 1) calendrier (année en cours chaque semaine ; année d'avant une fois)
        years = (today.year - 1, today.year) + ((today.year + 1,) if (today.month, today.day) >= (12, 15) else ())
        for y in years:
            c = cal.get(str(y))
            stale = (not c or (y >= today.year and (today - date.fromisoformat(c["fetched"][:10])).days >= 7)
                     or (y >= today.year and tour == "atp" and c.get("v") != CAL_V)
                     or (y >= today.year and c["events"] and "court" not in c["events"][0]))   # point 17 : ancien format
            # l'année suivante (relevée dès la mi-décembre pour les tableaux de début janvier) : chaque semaine aussi
            if stale and can_call():
                try:
                    body = get(f"/tennis/v2/{tour}/tournament/calendar/{y}")
                    evs = [{"id": e["id"], "name": e.get("name"), "d": str(e.get("date", ""))[:10],
                            "tier": e.get("tier"), "court": (e.get("court") or {}).get("name"), "rank": e.get("rankId"),
                            "cc": (e.get("country") or {}).get("acronym")}          # point 17 : catégorie et surface du tableau
                           for e in body.get("data", []) if keep(tour, e) and e.get("id") and e.get("date")]
                    cal[str(y)] = {"fetched": now, "v": CAL_V, "events": evs}
                    print(f"dates {tour.upper()} : calendrier {y} → {len(evs)} tournois")
                except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as e:
                    print(f"dates {tour.upper()} : calendrier {y} en échec ({e})")
        # 2) tournois à relever : jamais relevés, ou pas encore définitifs (au plus 1 fois par jour)
        for y in (today.year, today.year - 1):
            for e in (cal.get(str(y)) or {}).get("events", []):
                d0 = date.fromisoformat(e["d"])
                age = (today - d0).days
                if age < 0 or age > WINDOW:
                    continue
                if tour == "atp" and age >= LIVE_DAYS:
                    # 26/12 (go de Cyrus) : depuis le 25/12, TennisMyLife donne la vraie date de chaque match ATP
                    # (Challengers compris) → plus de rattrapage des tournois passés ; le quota va aux fiches joueurs
                    continue
                sv = seasons.get(str(e["id"]))
                if not sv or (not sv.get("final") and sv.get("fetched", "")[:10] < today.isoformat()):
                    # ordre : tournois en cours (les deux circuits), puis rattrapage WTA (aucune date par match dans
                    # notre source), puis rattrapage ATP (Challengers et saisons passées), du plus récent au plus ancien
                    todo.append((0 if age < LIVE_DAYS else (1 if tour == "wta" else 2), -d0.toordinal(), tour, e))
    todo.sort(key=lambda x: (x[0], x[1]))
    miss = profiles_missing()
    again = miss is not None and miss <= PROFILE_LATE      # point 5 : les appels libérés par les fiches vont aux tableaux
    print("tableaux : " + ("relus à chaque passage (fiches rattrapées)" if again else f"relus une fois par jour (encore {miss} fiches à relever)"))
    covered = draws(today, now, {tour: states[tour].get("cal", {}) for tour in states}, again)   # point 17 : tableaux d'abord (calendrier à jour)
    try:
        wta_extra(today, now)                    # point 10 : WTA 125 + W100/W75 (priorité de Cyrus avant fiches et dates)
    except Exception as ex:                      # jamais bloquant
        print("WTA 125/ITF : erreur inattendue", ex)
    catch = sum(1 for x in todo if x[0] >= 1)     # tournois passés encore à dater (hors semaine en cours)
    live = sum(1 for x in todo if x[0] == 0)      # tournois en cours : leurs dates passent avant (place gardée)
    cap = PROFILE_MAX if catch else max(PROFILE_MAX, PROFILE_MAX_FREE - live)
    print(f"fiches joueurs : jusqu'à {cap} cette nuit" + (f" (rattrapage des dates en cours : {catch} tournoi(s))" if catch else " (rattrapage des dates fini : quota libéré pour les fiches)"))
    pending = 0                                    # tableaux attendus dans les 4 jours et pas encore tirés
    for tour in ("atp", "wta"):
        f = DATA / f"draws_{tour}.json"
        for v in (json.loads(f.read_text()) if f.exists() else {}).values():
            pending += not v.get("rows") and not v.get("final") and -4 <= (today - date.fromisoformat(v["d"])).days <= 1
    keep_calls = min(pending, 10)                  # 1/1 : de quoi redemander les tableaux pas encore tirés vers 12 h et 16 h
    if again:                                      # … et de quoi relire deux fois les tableaux en cours
        on = sum(1 for tour in ("atp", "wta") for v in json.loads((DATA / f"draws_{tour}.json").read_text() if (DATA / f"draws_{tour}.json").exists() else "{}").values()
                 if v.get("rows") and not v.get("final") and (today - date.fromisoformat(v["d"])).days <= DRAW_AFTER)
        cap, keep_calls = min(cap, PROFILE_MAX), min(pending + 2 * on, 32)
    profiles(today, now, cap, keep_calls)
    got = {"atp": 0, "wta": 0}
    saved = 0
    for _, _, tour, e in todo:
        dv = covered.get((tour, str(e["id"])))
        if dv is not None:                        # dates déjà lues dans le tableau du tournoi : pas d'appel
            age = (today - date.fromisoformat(e["d"])).days
            states[tour]["seasons"][str(e["id"])] = {"name": e["name"], "d": e["d"], "fetched": now, "final": age >= LIVE_DAYS, "m": dv["dm"]}
            got[tour] += 1; saved += 1
            continue
        if not can_call():
            break
        try:
            body = get(f"/tennis/v2/{tour}/tournament/results/{e['id']}")
        except (urllib.error.URLError, ValueError, TimeoutError) as ex:
            print(f"dates {tour.upper()} : {e['name']} en échec ({ex})"); continue
        rows = []
        for x in ((body.get("data") or {}).get("singles") or []):
            if not x.get("result") or not x.get("date"):
                continue
            p1, p2 = (x.get("player1") or {}).get("name"), (x.get("player2") or {}).get("name")
            w = x.get("match_winner")
            if not p1 or not p2:
                continue
            win, los = (p1, p2) if w in (None, x.get("player1Id")) else (p2, p1)
            rows.append([str(x["date"])[:10], x.get("roundId"), win, los])
        age = (today - date.fromisoformat(e["d"])).days
        states[tour]["seasons"][str(e["id"])] = {"name": e["name"], "d": e["d"], "fetched": now, "final": age >= LIVE_DAYS, "m": rows}
        got[tour] += 1
    for tour in ("atp", "wta"):
        files[tour].write_text(json.dumps(states[tour], ensure_ascii=False))
        seasons = states[tour]["seasons"]
        n = sum(len(sv.get("m", [])) for sv in seasons.values())
        rest = sum(1 for x in todo if x[2] == tour and not seasons.get(str(x[3]["id"]), {}).get("final"))
        print(f"dates {tour.upper()} : {got[tour]} tournoi(s) relevé(s) · {len(seasons)} en cache, {n} matchs datés · reste à rattraper : {rest}")
    if calls:
        QUOTA.write_text(json.dumps({"left": left, "reset_at": reset_at}))
    print(f"dates des matchs : {calls} appel(s) · appels restants aujourd'hui : {left}" + (f" · {saved} tournoi(s) daté(s) par leur tableau, sans appel" if saved else ""))

if __name__ == "__main__":
    try:
        main()
    except Exception as e:                       # jamais bloquant
        print("dates des matchs : erreur inattendue", e)
