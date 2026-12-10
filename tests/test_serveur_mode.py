# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale. Mode de sécurité donné EXPLICITEMENT par le réglage du conteneur
(DELTASUB_MODE=bureau, écrit dans nas/docker-compose.yml) : ouverture de session exigée (spec R1), même si la variable de la
page servie manque ou ne nomme pas la page du bureau (sans ce réglage, la base d'essai du Mac reste sans mot de passe)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class ModeBureauExplicite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_MODE": "bureau", "DELTASUB_PAGE": "DeltaSub.html"}).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_session_exigee_meme_avec_la_page_de_la_base_d_essai(self):
        r = self.nas.client().get("/api/snapshot")
        self.assertEqual((r.statut, (r.json or {}).get("error")), (401, "session"), r.texte[:300])


if __name__ == "__main__":
    unittest.main()
