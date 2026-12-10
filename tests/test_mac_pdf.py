# -*- coding: utf-8 -*-
"""Couture (2) : serveur du Mac par HTTP, copie locale. Réception de PDF (POST /pdf) et page imprimée (POST /html2pdf)
selon le contrat serveur_mac.md, § 6 (« PDF (doit commencer par %PDF-) » ; « pas de <meta http-equiv=refresh> »)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class ReceptionPDF(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_contenu_qui_ne_commence_pas_par_pdf_refuse(self):
        corps = b"<html><body>page</body></html>\n%PDF-1.4\n%%EOF\n"
        r = self.page.post("/pdf?mode=save&open=0&name=polyglotte.pdf", corps)
        self.assertEqual((r.statut, (r.json or {}).get("erreur")), (400, "type"), r.texte[:200])


class PageImprimee(unittest.TestCase):
    """/html2pdf : une redirection <meta http-equiv=refresh> est retirée même écrite avec une entité HTML (le navigateur la
    décode) ; la page est donc imprimée au lieu d'être quittée."""
    CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(cls.CHROME):
            raise unittest.SkipTest("Google Chrome absent de ce Mac")
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_redirection_ecrite_avec_une_entite_retiree(self):
        html = ('<!doctype html><html><head><meta http-equiv="&#114;efresh" content="0;url=http://127.0.0.1:%d/info">'
                '</head><body><h1>Page imprimée</h1></body></html>' % self.mac.port)
        r = self.page.requete("POST", "/html2pdf", {"html": html}, delai=150)
        self.assertEqual((r.statut, r.entetes.get("content-type")), (200, "application/pdf"), r.texte[:200])

    def test_redirection_avec_un_guillemet_seul_dans_la_balise_retiree(self):
        # Pour le navigateur, un guillemet ne délimite une valeur qu'après « = » : « x' » ou « x\" » est un nom d'attribut et la
        # balise se termine au « > » suivant (aucun autre guillemet dans la page).
        for reste in (" x'>", ' x">'):
            with self.subTest(reste=reste):
                html = ('<!doctype html><html><head><meta http-equiv="refresh" content="0;url=http://127.0.0.1:%d/info"%s'
                        '</head><body><h1>Page imprimee</h1></body></html>' % (self.mac.port, reste))
                r = self.page.requete("POST", "/html2pdf", {"html": html}, delai=150)
                self.assertEqual((r.statut, r.entetes.get("content-type")), (200, "application/pdf"), r.texte[:200])


if __name__ == "__main__":
    unittest.main()
