# -*- coding: utf-8 -*-
"""Lance les tests de SUBGestion : python3 -I tests/lancer.py [motif]
Découvre tests/test_*.py (unittest) ; « motif » = partie du nom d'un test, d'une classe ou d'un fichier (ex. « nas », « Mac »)."""
import os, sys, time, unittest

sys.dont_write_bytecode = True                     # aucun __pycache__ dans le dépôt
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)                            # python3 -I n'ajoute pas le dossier du script
import outillage


def main(argv):
    motif = argv[1] if len(argv) > 1 else None
    chargeur = unittest.TestLoader()
    if motif:
        chargeur.testNamePatterns = ["*%s*" % motif]
    suite = chargeur.discover(ICI, pattern="test_*.py", top_level_dir=ICI)
    if motif and suite.countTestCases() == 0:      # le motif peut aussi désigner un fichier
        chargeur = unittest.TestLoader()
        suite = chargeur.discover(ICI, pattern="test_*%s*.py" % motif, top_level_dir=ICI)
    t = time.time()
    try:
        r = unittest.TextTestRunner(verbosity=2).run(suite)
    finally:
        outillage.arreter_tout()
    ok = r.testsRun - len(r.failures) - len(r.errors) - len(r.skipped) - len(r.unexpectedSuccesses)
    print("\n── Résumé ─────────────────────────────────────────")
    print("Tests lancés : %d · réussis : %d · échecs : %d · erreurs : %d · sautés : %d   (%.1f s)"
          % (r.testsRun, ok, len(r.failures), len(r.errors), len(r.skipped), time.time() - t))
    for titre, liste in (("ÉCHEC", r.failures), ("ERREUR", r.errors)):
        for test, _ in liste:
            print("  %s : %s" % (titre, test.id()))
    for test, raison in r.skipped:
        print("  sauté : %s — %s" % (test.id(), raison))
    if r.testsRun == 0:
        print("Aucun test trouvé%s." % (" pour « %s »" % motif if motif else ""))
        return 1
    return 0 if r.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
