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
import json, os, sys, urllib.error, urllib.request
from datetime import date, datetime, timedelta, timezone
from paths import DATA

HOST = "tennis-api-atp-wta-itf.p.rapidapi.com"
KEY = os.environ.get("MATCHSTAT_KEY", "").strip()
MAX_CALLS = 40          # par passage
RESERVE = 6             # appels gardés pour le classement du lendemain et les relances
WINDOW = 380            # jours de rattrapage (pages joueurs = 12 mois)
LIVE_DAYS = 18          # un tournoi commencé il y a moins de 18 jours peut encore avoir des matchs : relevé chaque nuit
left = None             # appels restants aujourd'hui (lu dans les en-têtes de Matchstat)
calls = 0


def get(path):
    global left, calls
    req = urllib.request.Request(f"https://{HOST}{path}", headers={"X-RapidAPI-Key": KEY, "X-RapidAPI-Host": HOST})
    with urllib.request.urlopen(req, timeout=40) as r:
        calls += 1
        v = r.headers.get("X-RateLimit-Requests-Remaining")
        left = int(v) if v and v.isdigit() else left
        return json.loads(r.read().decode("utf-8"))


def can_call():
    return calls < MAX_CALLS and (left is None or left > RESERVE)


def keep(tour, ev):
    """Tournois utiles : circuit principal + Challengers (ATP) ; circuit principal (WTA). Pas d'ITF ni de WTA 125 (absents de nos données)."""
    tier = str(ev.get("tier") or "").lower()
    if "itf" in tier or "future" in tier or "125" in tier:
        return False
    return (ev.get("rankId") or 0) >= (1 if tour == "atp" else 2) or "grand slam" in tier or "finals" in tier


def main():
    if not KEY:
        print("dates des matchs : pas de clé MATCHSTAT_KEY → ignoré"); return
    DATA.mkdir(exist_ok=True)
    today = date.today()
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    for tour in ("atp", "wta"):
        f = DATA / f"match_dates_{tour}.json"
        st = json.loads(f.read_text()) if f.exists() else {}
        cal, seasons = st.setdefault("cal", {}), st.setdefault("seasons", {})
        # 1) calendrier (année en cours chaque semaine ; année d'avant une fois)
        for y in (today.year - 1, today.year):
            c = cal.get(str(y))
            stale = not c or (y == today.year and (today - date.fromisoformat(c["fetched"][:10])).days >= 7)
            if stale and can_call():
                try:
                    body = get(f"/tennis/v2/{tour}/tournament/calendar/{y}")
                    evs = [{"id": e["id"], "name": e.get("name"), "d": str(e.get("date", ""))[:10]}
                           for e in body.get("data", []) if keep(tour, e) and e.get("id") and e.get("date")]
                    cal[str(y)] = {"fetched": now, "events": evs}
                    print(f"dates {tour.upper()} : calendrier {y} → {len(evs)} tournois")
                except (urllib.error.URLError, ValueError, KeyError, TimeoutError) as e:
                    print(f"dates {tour.upper()} : calendrier {y} en échec ({e})")
        # 2) tournois à relever : en cours d'abord, puis rattrapage du plus récent au plus ancien
        todo = []
        for y in (today.year, today.year - 1):
            for e in (cal.get(str(y)) or {}).get("events", []):
                d0 = date.fromisoformat(e["d"])
                age = (today - d0).days
                if age < 0 or age > WINDOW:
                    continue
                s = seasons.get(str(e["id"]))
                # à relever : jamais relevé, ou pas encore définitif et pas déjà relevé aujourd'hui (au plus 1 fois par jour)
                if not s or (not s.get("final") and s.get("fetched", "")[:10] < today.isoformat()):
                    todo.append((0 if age < LIVE_DAYS else 1, -d0.toordinal(), e))
        todo.sort(key=lambda x: (x[0], x[1]))
        got = 0
        for _, _, e in todo:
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
            seasons[str(e["id"])] = {"name": e["name"], "d": e["d"], "fetched": now, "final": age >= LIVE_DAYS, "m": rows}
            got += 1
        f.write_text(json.dumps(st, ensure_ascii=False))
        n = sum(len(s.get("m", [])) for s in seasons.values())
        rest = sum(1 for x in todo if not seasons.get(str(x[2]["id"]), {}).get("final"))
        print(f"dates {tour.upper()} : {got} tournoi(s) relevé(s) · {len(seasons)} en cache, {n} matchs datés · reste à rattraper : {rest} · appels restants : {left}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                       # jamais bloquant
        print("dates des matchs : erreur inattendue", e)
