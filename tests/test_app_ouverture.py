# -*- coding: utf-8 -*-
"""Couture (3) : l'app dans un Chrome sans fenêtre (navigateur vide, aucune donnée)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class OuvertureConcepteur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = outillage.App(concepteur=True).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.app.arreter()

    def test_la_page_s_ouvre_sans_erreur_js_en_concepteur(self):
        self.assertEqual(self.app.profil(), "concepteur")
        self.assertEqual(self.app.erreurs_js(), [])


if __name__ == "__main__":
    unittest.main()
