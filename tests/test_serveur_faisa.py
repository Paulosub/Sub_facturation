# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Spec R5 (liens) : adresse d'une source de Parcelle & règlements.
Contrat (activation.md, « POST /api/commit : contrôles ajoutés ») : sgfaisa.SOURCES[].URL vide ou adresse http(s):// sans espace ni
caractère de contrôle, pour TOUS les profils (administrateur compris) ; sinon 403 {"error":"droits","msg":"Parcelle & règlements :
adresse de source non valable (« titre ») …"} et rien n'est écrit."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class AdresseDesSourcesDeFaisabilite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def fiche(self, url, ident):
        return [{"t": "sgfaisa", "id": ident, "bseq": 0,
                 "val": {"ID": ident, "PROJECT_ID": ident, "SOURCES": [{"ID": "s1", "TYPE": "lien", "TITRE": "Règlement fictif",
                                                                        "URL": url}]}}]

    def lue(self, ident):
        snap = self.adm.get("/api/snapshot?t=sgfaisa").json or {}
        return ((snap.get("tables") or {}).get("sgfaisa") or {}).get(str(ident))

    def test_adresse_javascript_refusee_et_rien_n_est_ecrit(self):
        r = self.nas.commit(self.adm, self.fiche("javascript:alert(1)", 880001))
        d = r.json or {}
        self.assertEqual((r.statut, d.get("error")), (403, "droits"), r.texte)
        self.assertIn("adresse de source non valable", d.get("msg", ""))
        self.assertIn("Règlement fictif", d.get("msg", ""))
        self.assertIsNone(self.lue(880001))

    def test_adresse_avec_espace_refusee(self):
        r = self.nas.commit(self.adm, self.fiche("https://exemple.invalid/a b", 880002))
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "droits"), r.texte)
        self.assertIn("adresse de source non valable", (r.json or {}).get("msg", ""))
        self.assertIsNone(self.lue(880002))

    def test_adresse_web_admise(self):
        r = self.nas.commit(self.adm, self.fiche("https://exemple.invalid/reglement.pdf", 880003))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertIsNotNone(self.lue(880003))


if __name__ == "__main__":
    unittest.main()
