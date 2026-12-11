# -*- coding: utf-8 -*-
"""SUBGestion version 1 (Facturation + moteur, ouverte par double-clic, sans compte) : couture (3) la page dans un Chrome sans fenêtre, sans
données. L'accueil n'annonce aucune protection qui n'existe pas."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class Accueil(unittest.TestCase):
    def test_aucune_carte_ne_se_dit_reservee_et_toutes_s_ouvrent(self):
        page = outillage.ServeurPages({"v1.html": outillage.construire_page("1")}).demarrer()
        self.addCleanup(page.arreter)
        nav = outillage.Navigateur().demarrer()
        self.addCleanup(nav.arreter)
        nav.ouvrir(page.url("v1.html"))
        nav.poser_gestes()
        accueil = nav.evaluer("window.__geste.attendre(()=>document.getElementById('sg-home'),20000).then(e=>e?e.innerText:'')")
        self.assertIn("MANAGEMENT", accueil.upper())
        self.assertNotIn("réservé", accueil.lower())
        nav.evaluer("window.__geste.cliquer('#sg-home .home-card','Management')")
        self.assertTrue(nav.evaluer("window.__geste.attendre(()=>window.__geste.visible(document.getElementById('panel-sg-management'))).then(x=>!!x)"))


if __name__ == "__main__":
    unittest.main()
