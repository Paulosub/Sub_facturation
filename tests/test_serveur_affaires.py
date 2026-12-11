# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Suppression d'une affaire : la page ne connaît que les données servies au
profil ; le serveur, qui voit tout, refuse de laisser des contrats, des factures, des PV ou des documents sans affaire."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

P = outillage.PROJET_FH


class SuppressionDUneAffaire(unittest.TestCase):
    """Chef de projet sans accès aux contrats, aux factures ni aux PV : il ne voit pas qu'ils existent."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        b["tables"].pop("timelog")                                      # affaire sans heures : rien de visible ne retient la suppression
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.nas.donner_droits(cls.adm, "cdp", dict(outillage.DROITS_AU_PLUS_HAUT, projets_voir="siens", projets_modifier="siens", contrats="aucun",
                                                   factures="aucun", pv="aucun"))
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.41")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def supprimer(self, *autres):
        return self.nas.commit(self.cdp, [{"t": "project", "id": P, "val": None}, *autres])

    def refusee(self):
        r = self.supprimer()
        self.assertEqual((r.statut, "Suppression impossible" in r.texte), (403, True), r.texte)
        self.assertIn(str(P), self.nas.table(self.adm, "project"))

    def test_contenu_cache_au_profil_puis_affaire_vide(self):
        for cle, plein, vide in (("sa_contrats", [{"id": "c1", "affaire": "88ESS"}], []),
                                 ("sa_factures5", [{"id": "f1", "num": "FA26.01_88ESS.AC01", "sansContrat": True}], []),
                                 ("sa_pv_data", {"88ESS": {"cfg": {}, "pvs": [{"id": "p1"}]}}, {"88ESS": {"cfg": {}, "pvs": []}})):
            self.nas.deposer_kv(self.adm, cle, plein)
            self.refusee()
            self.nas.deposer_kv(self.adm, cle, vide)
        self.nas.commit(self.adm, [{"t": "sgcontratent", "id": "%d:x" % P, "bseq": 0, "val": {"ID": "%d:x" % P, "PROJECT_ID": P, "N": 1}}])
        self.refusee()
        r = self.supprimer({"t": "sgcontratent", "id": "%d:x" % P, "val": None})      # supprimé dans le même envoi : plus rien ne reste
        self.assertEqual(r.statut, 200, r.texte)
        self.assertNotIn(str(P), self.nas.table(self.adm, "project"))


if __name__ == "__main__":
    unittest.main()
