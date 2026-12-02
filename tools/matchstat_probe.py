"""Point 5 : sonde Matchstat (lancée à la main). Affiche la FORME de la réponse du classement (clés, nb de lignes,
2 premières lignes) pour écrire le vrai robot. N'affiche jamais la clé ; n'écrit aucun fichier."""
import json, os, sys, urllib.request, urllib.error

KEY = os.environ.get("MATCHSTAT_KEY", "").strip()
HOST = "tennis-api-atp-wta-itf.p.rapidapi.com"
if not KEY:
    sys.exit("MATCHSTAT_KEY absent des secrets GitHub")

def get(path):
    req = urllib.request.Request(f"https://{HOST}{path}", headers={"X-RapidAPI-Key": KEY, "X-RapidAPI-Host": HOST})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            hdr = {k: v for k, v in r.headers.items() if "ratelimit" in k.lower()}
            return r.status, hdr, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, {}, e.read().decode("utf-8", "replace")[:500]

def shape(x, depth=0):
    if isinstance(x, dict):
        return {k: shape(v, depth + 1) if depth < 2 else type(v).__name__ for k, v in list(x.items())[:25]}
    if isinstance(x, list):
        return [f"liste de {len(x)}", shape(x[0], depth + 1) if x else None]
    return type(x).__name__

for path in sys.argv[1:] or ["/tennis/v2/atp/ranking/singles", "/tennis/v2/wta/ranking/singles"]:
    st, hdr, body = get(path)
    print(f"\n=== {path} → HTTP {st} | quota : {hdr}")
    if isinstance(body, str):
        print(body); continue
    print("forme :", json.dumps(shape(body), ensure_ascii=False)[:1500])
    rows = body if isinstance(body, list) else next((v for v in body.values() if isinstance(v, list)), [])
    if isinstance(body, dict) and not rows:             # ex. tournament/results : {"data": {"singles": [...]}}
        d = body.get("data")
        if isinstance(d, dict):
            rows = next((v for v in d.values() if isinstance(v, list)), [])
    print("lignes :", len(rows))
    for r in rows[:2]:
        print(json.dumps(r, ensure_ascii=False)[:800])
    if rows and isinstance(rows[0], dict) and "date" in rows[0]:   # point 16 : y a-t-il une date par match ?
        ds = sorted({str(r.get("date"))[:10] for r in rows if isinstance(r, dict)})
        print("dates distinctes :", len(ds), ds[:20])
    g = os.environ.get("GREP", "").lower()
    if g:                                                # lignes contenant un mot (ex. un tournoi dans le calendrier)
        hit = [r for r in rows if g in json.dumps(r, ensure_ascii=False).lower()]
        print(f"lignes contenant « {g} » :", len(hit))
        for r in hit[:15]:
            print(json.dumps(r, ensure_ascii=False)[:400])
    if "/calendar/" in path and rows:                    # point 11 : combien de tournois par catégorie (tier / rankId)
        from collections import Counter
        c = Counter((str(r.get("tier")), r.get("rankId")) for r in rows if isinstance(r, dict))
        for (tr, rk), n in sorted(c.items(), key=lambda x: -x[1]):
            ex = [r for r in rows if str(r.get("tier")) == tr and r.get("rankId") == rk][:3]
            print(f"tier={tr!r} rankId={rk} : {n} tournois · ex. " + " | ".join(f"{r.get('id')} {r.get('name')} {str(r.get('date'))[:10]}" for r in ex))
        import re as _re
        pre = Counter((_re.match(r"(W\d+)", str(r.get("name"))) or [None, "?"])[1] for r in rows if "ITF" in str(r.get("tier")))
        if pre:
            print("ITF par montant :", dict(sorted(pre.items())))
        fin = [r for r in rows if str(r.get("tier")) == "WTA 125" and str(r.get("date"))[:10] < "2026-10-01"]
        print("WTA 125 finis (ex.) :", " | ".join(f"{r.get('id')} {r.get('name')} {str(r.get('date'))[:10]}" for r in fin[:6]))
    if "/results/" in path and rows:                     # point 11 : contenu d'un tournoi (tours, pays, stats ?)
        print("clés d'une ligne :", sorted(rows[0].keys()) if isinstance(rows[0], dict) else type(rows[0]).__name__)
    if "/draws" in path and isinstance(body, dict):      # point 17 : résumé du tableau
        d = body.get("data", body)
        groups = d if isinstance(d, dict) else {"?": d}
        for gname, gl in groups.items():
            if not isinstance(gl, list):
                print(f"[{gname}] {type(gl).__name__}"); continue
            rc = {}
            for r in gl:
                rc[r.get("roundId")] = rc.get(r.get("roundId"), 0) + 1
            print(f"[{gname}] {len(gl)} lignes, par tour : {dict(sorted(rc.items(), key=lambda x: str(x[0])))}")
        sg = groups.get("singles") or []
        if sg:
            print("ligne brute :", json.dumps(sg[0], ensure_ascii=False)[:2500])
            first = min(r.get("roundId") or 99 for r in sg)
            def nm(p, s, e):
                s = s or (p or {}).get("seed")
                return f"{(p or {}).get('name')}{' ['+str(s)+']' if s else ''}{' ('+e+')' if e else ''}"
            for r in sorted([r for r in sg if r.get("roundId") == first], key=lambda r: r.get("draw") or 0):
                print(r.get("draw"), str(r.get("date") or "")[:10], nm(r.get("player1"), r.get("seed1"), r.get("winner_entry")), "vs",
                      nm(r.get("player2"), r.get("seed2"), r.get("loser_entry")), "| bye" if r.get("bye") or r.get("isBye") else "", r.get("result") or "", "TBD" if (r.get("player1") or {}).get("tbd") or (r.get("player2") or {}).get("tbd") else "")
