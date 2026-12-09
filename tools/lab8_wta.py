"""Points 8a / 8b / 8c côté WTA, refaits AVEC les WTA 125/ITF (point 6) — côté robot, cache en lecture seule.
N'affiche que des totaux (écarts de log-loss, % de bons favoris, réglages appris). La ligne « 2026-2026 » est la seule
période où les WTA 125/ITF existent (collecte sur 12 mois) : c'est elle qui dit si 8a / 8b / 8c gagnent encore."""
import os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); os.environ["SEEDED_WTA_EXTRA"] = "1"
sys.path[:0] = [os.path.join(ROOT, "tools", "lab"), os.path.join(ROOT, "src")]
import young_test, unc_test, sr_test
for name, mod in (("8c jeunes et tendance", young_test), ("8b incertitude", unc_test), ("8a service/retour", sr_test)):
    t0 = time.time()
    print(f"\n########## {name} ##########", flush=True)
    mod.collect("wta"); mod.report()
    print(f"({time.time() - t0:.0f} s)", flush=True)
