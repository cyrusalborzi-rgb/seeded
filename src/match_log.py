"""
Point 14 : matchs passés avec case verte / rouge (onglet Matchs).

Journal public des pronostics match par match, pour TOUS les tableaux suivis (circuit principal et Challengers) :
state/match_log.json (ATP) et state/match_log_wta.json (WTA).

Principe (comme les Archives) : la proba est FIGÉE la première fois que l'affiche apparaît « à venir » sur le site
(les deux joueurs connus, match pas encore joué) et n'est JAMAIS réécrite. Seul le résultat vient s'ajouter, une fois.
L'historique des commits GitHub de state/ sert de preuve de date.

  {"m": {clé: {"x": {slug, name, city, cat, iso, start, surface}, "rd", "a": [nom, iso], "b": [nom, iso],
               "p": proba que a gagne, "at": vu pour la 1re fois (UTC),
               ensuite : "w": "a"|"b", "sc": score, "d": jour du match (AAAA-MM-JJ), "ret": 1 si abandon/forfait,
               ou "void": 1 si l'affiche n'a jamais eu lieu (lucky loser, forfait avant le match…)}}}

SEEDED_TODAY=AAAA-MM-JJ (aperçu) : rien n'est enregistré.
"""
import json
import os
from datetime import datetime, timezone, date, timedelta
from zoneinfo import ZoneInfo

SHOW_DAYS = 15        # jours de résultats envoyés au site
ROUNDS = ["R128", "R64", "R32", "R16", "QF", "SF", "F"]


def _stale(rd, x, today, first_rd=None):
    """Garde-fou (correctif du 4/12) : une affiche ne compte comme « à venir » que si le calendrier normal du tournoi le
    permet encore. Sinon nos données ont du retard (le match est sans doute déjà joué) et on NE la fige PAS.
    Fin attendue de chaque tour : tableau joué en 6 jours (Challengers, 250, 500) ou 13 jours (Grands Chelems,
    Masters 1000), tours répartis régulièrement, + 1 jour de marge."""
    try:
        start = date.fromisoformat(str(x.get("start"))[:10])
    except ValueError:
        return False
    if rd not in ROUNDS:
        return False
    f = ROUNDS.index(first_rd) if first_rd in ROUNDS else ROUNDS.index(rd)
    nr, k = len(ROUNDS) - f, ROUNDS.index(rd) - f
    if k < 0:
        return False
    L = 13 if x.get("cat") in ("G", "M") else 6
    end = start + timedelta(days=-(-(k + 1) * L // nr) + 1)
    return today > end


def _today():
    sim = os.environ.get("SEEDED_TODAY")
    return date.fromisoformat(sim) if sim else datetime.now(ZoneInfo("Europe/Paris")).date()


def _is_ret(sc):
    s = str(sc or "").upper()
    return any(k in s for k in ("RET", "W/O", "WO", "DEF", "ABD", "ABN"))


def _first_rd(sd, slug):
    """1er tour du tableau d'après sa taille (32 places → R32)."""
    d = (sd.get("drawd") or {}).get(slug)
    n = len(d.get("bracket") or []) if d else 0
    return f"R{n}" if n >= 16 else None


def update(sd, path, today=None):
    """Met à jour le journal (si ce n'est pas un aperçu) et renvoie ce que le site affiche :
    {"since": premier jour suivi, "items": [matchs joués des SHOW_DAYS derniers jours]}."""
    today = today or _today()
    preview = bool(os.environ.get("SEEDED_TODAY"))
    log = json.loads(path.read_text()) if path.exists() else {"m": {}}
    M = log.setdefault("m", {})
    draws = {x["slug"]: x for x in sd.get("draws", [])}
    now = datetime.now(timezone.utc).isoformat(timespec="minutes")
    changed = False

    # 1) nouvelles affiches à venir → proba figée
    for m in (sd.get("upc") or {}).get("items", []):
        x = draws.get(m.get("s"))
        if not x or not m.get("rd"):
            continue                                   # seulement les matchs des tableaux suivis
        k = f'{x["slug"]}|{m["rd"]}|{m["a"][0]}|{m["b"][0]}'
        if k in M or _stale(m["rd"], x, today, _first_rd(sd, x["slug"])):
            continue
        M[k] = {"x": {f: x.get(f) for f in ("slug", "name", "city", "cat", "iso", "start", "surface")},
                "rd": m["rd"], "a": [m["a"][0], m["a"][1]], "b": [m["b"][0], m["b"][1]], "p": m["p"], "at": now}
        changed = True

    # 1b) correctif du 4/12 (une seule fois) : les 1ers tours / 8es figés le 4/12 étaient déjà joués (données en retard)
    #     → marqués « late » (jamais affichés) ; les autres résultats rangés au plus tôt au jour où l'affiche a été vue
    if not log.get("fix_20261204"):
        for e in M.values():
            if e["at"][:10] == "2026-12-04" and e["rd"] in ("R64", "R32", "R16"):
                e["late"] = 1
            if "d" in e and e["d"] < e["at"][:10]:
                e["d"] = e["at"][:10]
        log["fix_20261204"] = 1
        changed = True

    # 2) résultats (ajoutés une seule fois)
    for k, e in M.items():
        if "w" in e and not e.get("late") and not e.get("ret"):
            # 7/12 : la vraie date du match arrive souvent APRÈS le résultat (relevé Matchstat de la nuit) : on corrige le
            # jour (jamais le %), seulement vers une date fiable postérieure ou égale au jour où l'affiche a été figée
            d = (sd.get("drawd") or {}).get(e["x"]["slug"])
            if d:
                P = d["players"]
                for row in d["played"]:
                    if {P[row[0]]["name"], P[row[1]]["name"]} == {e["a"][0], e["b"][0]}:
                        src = row[4] if len(row) > 4 and row[4] else None
                        if src and src != str(e["x"].get("start"))[:10] and src >= e["at"][:10] and src != e["d"]:
                            e["d"] = src
                            changed = True
                        break
        if "w" in e or e.get("void"):
            continue
        s = e["x"]["slug"]
        d = (sd.get("drawd") or {}).get(s)
        if d:
            P = d["players"]
            for row in d["played"]:
                w, l, sc = P[row[0]]["name"], P[row[1]]["name"], row[2] if len(row) > 2 else ""
                if {w, l} == {e["a"][0], e["b"][0]}:
                    e["w"] = "a" if w == e["a"][0] else "b"
                    e["sc"] = sc
                    src = row[4] if len(row) > 4 and row[4] else None
                    if src and src != str(e["x"].get("start"))[:10] and src < e["at"][:10]:
                        e["late"] = 1          # joué AVANT qu'on fige le % (données en retard) : gardé mais jamais affiché
                    e["d"] = src if src and src != str(e["x"].get("start"))[:10] and src >= e["at"][:10] else max(today.isoformat(), e["at"][:10])
                    if _is_ret(sc):
                        e["ret"] = 1
                    changed = True
                    break
        if "w" not in e:                               # 7/12 : forfait connu par Matchstat mais absent de nos résultats
            for lo, wi in (draws.get(s) or {}).get("wo", []):
                if {lo, wi} == {e["a"][0], e["b"][0]}:
                    e.update({"w": "a" if wi == e["a"][0] else "b", "sc": "W/O", "ret": 1, "d": e["at"][:10]})
                    changed = True
                    break
        if "w" not in e:                               # affiche jamais jouée (tournoi fini ou disparu, ou trop vieille)
            x = draws.get(s)
            seen = date.fromisoformat(e["at"][:10])
            if (x is None or x.get("final")) and today - seen > timedelta(days=2) or today - seen > timedelta(days=21):
                e["void"] = 1
                changed = True

    if changed and not preview:
        path.write_text(json.dumps(log, ensure_ascii=False, separators=(",", ":")))

    lim = (today - timedelta(days=SHOW_DAYS)).isoformat()
    items = [{"x": e["x"], "rd": e["rd"], "a": e["a"], "b": e["b"], "p": e["p"], "w": e["w"], "sc": e.get("sc", ""),
              "d": e["d"], **({"ret": 1} if e.get("ret") else {})}
             for e in M.values() if "w" in e and not e.get("late") and e["d"] >= lim]
    since = min((e["at"][:10] for e in M.values()), default=None)
    return {"since": since, "items": items}


def demo(circ):
    """APERÇU LOCAL UNIQUEMENT (SEEDED_PAST_DEMO=1) : faux « matchs passés » fabriqués avec le tableau de démonstration de
    l'Open d'Australie 2026 (résultats réels, probas recalculées avec les notes du début du tournoi, dates inventées).
    Jamais utilisé par le robot ni publié."""
    from paths import OUT
    import flags
    src = OUT / ("australian-open-2026-wta_data.json" if circ == "wta" else "australian-open-2026_data.json")
    if not src.exists():
        return {"since": None, "items": [], "demo": 1}
    d = json.loads(src.read_text())
    P, played = d["players"], {frozenset(r[:2]): r for r in d["played"]}
    x = {"slug": "demo-ao-2026", "name": "Australian Open 2026", "city": "Australian Open", "cat": "G",
         "iso": "au", "start": "2026-01-18", "surface": "Hard"}
    today, items = _today(), []
    cur, size, back = list(d["bracket"]), len(d["bracket"]), 5
    while len(cur) > 1:
        rd, nxt = {2: "F", 4: "SF", 8: "QF"}.get(size, f"R{size}"), []
        for i in range(0, len(cur), 2):
            a, b = cur[i], cur[i + 1]
            r = played.get(frozenset((a, b))) if a is not None and b is not None and a >= 0 and b >= 0 else None
            if not r:
                nxt.append(None)
                continue
            pa = 1 / (1 + 10 ** (-(P[a]["note0"] - P[b]["note0"]) * 15 / 400))     # notes du début du tournoi
            side = lambda q: [P[q]["name"], flags.iso_player(P[q].get("ioc") or "") or ""]
            day = (today - timedelta(days=max(1, back))).isoformat()
            items.append({"x": x, "rd": rd, "a": side(a), "b": side(b), "p": round(pa, 4), "w": "a" if r[0] == a else "b",
                          "sc": r[2], "d": day, **({"ret": 1} if _is_ret(r[2]) else {})})
            nxt.append(r[0])
        cur, size, back = nxt, size // 2, back - 1
    return {"since": (today - timedelta(days=6)).isoformat(), "items": items, "demo": 1}
