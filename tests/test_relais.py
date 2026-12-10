# -*- coding: utf-8 -*-
"""Coutures (1) et (2) : les relais internet jumeaux, /api/proxy du serveur du NAS et /proxy du serveur du Mac, suivent les MÊMES
règles. Mêmes cas pour les deux serveurs (classe commune, une sous-classe par serveur). Sans internet : faux site https local
(certificat d'essai) et résolution DNS détournée dans la copie du serveur seulement (outillage.ReseauSimule)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

# Adresses fictives : 1.2.3.4 (publique) mène au faux site ; 1.2.3.5 (publique) ne répond pas ; 192.168.1.20 est privée.
NOMS = {"doc.essai-relais.ch": ["1.2.3.4"], "prive.essai-relais.ch": ["192.168.1.20"],
        "deux.essai-relais.ch": ["1.2.3.5", "1.2.3.4"], "mixte.essai-relais.ch": ["1.2.3.4", "10.0.0.7"]}
SITE = ("1.2.3.4",)
HTML = b"<!doctype html><html><body><script>alert(1)</script></body></html>"
PDF = b"%PDF-1.4\n% reglement d'essai\n1 0 obj << >> endobj\ntrailer << >>\n%%EOF\n"
PAGES = {"/page.html": (200, {"Content-Type": "text/html; charset=utf-8"}, HTML),
         "/reglement.pdf": (200, {"Content-Type": "application/x-pdf"}, PDF),
         "/vers-http": (302, {"Location": "http://doc.essai-relais.ch/reglement.pdf"}, b"")}
APPEL_FETCH = {"Sec-Fetch-Mode": "cors", "Sec-Fetch-Dest": "empty"}   # en-têtes d'un fetch de l'app


class _MemesReglesDuRelais:
    """Cas communs ; chaque sous-classe dit comment appeler son relais (relayer(url) → Reponse)."""

    def test_adresse_privee_refusee(self):
        r = self.relayer("https://prive.essai-relais.ch/reglement.pdf")
        self.assertEqual(r.statut, 400, r.texte)

    def test_nom_dont_une_adresse_est_privee_refuse(self):
        r = self.relayer("https://mixte.essai-relais.ch/reglement.pdf")
        self.assertEqual(r.statut, 400, r.texte)

    def test_adresse_http_refusee(self):
        r = self.relayer("http://doc.essai-relais.ch/reglement.pdf")
        self.assertEqual(r.statut, 400, r.texte)

    def test_autre_port_que_443_refuse(self):
        r = self.relayer("https://doc.essai-relais.ch:8443/reglement.pdf")
        self.assertEqual(r.statut, 400, r.texte)

    def test_retour_a_la_ligne_dans_l_adresse_refuse(self):
        r = self.relayer("https://doc.essai-relais.ch/reglement.pdf\r\nX-Injecte: 1")
        self.assertEqual(r.statut, 400, r.texte)

    def test_redirection_vers_http_refusee(self):
        r = self.relayer("https://doc.essai-relais.ch/vers-http")
        self.assertEqual(r.statut, 400, r.texte)

    def test_seconde_adresse_essayee_si_la_premiere_ne_repond_pas(self):
        r = self.relayer("https://deux.essai-relais.ch/reglement.pdf")
        self.assertEqual((r.statut, r.corps), (200, PDF), r.texte[:300])

    def test_html_servi_en_texte_brut(self):
        r = self.relayer("https://doc.essai-relais.ch/page.html")
        self.assertEqual((r.statut, r.entetes.get("content-type"), r.corps),
                         (200, "text/plain; charset=utf-8", HTML))

    def test_ouverture_comme_page_refusee(self):
        r = self.relayer("https://doc.essai-relais.ch/page.html",
                         entetes={"Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"})
        self.assertEqual(r.statut, 403, r.texte)

    def test_reponse_en_piece_jointe_sous_sandbox(self):
        r = self.relayer("https://doc.essai-relais.ch/page.html")
        self.assertEqual((r.statut, r.entetes.get("content-disposition"), "sandbox" in r.entetes.get("content-security-policy", "")),
                         (200, "attachment", True))

    def test_pdf_annonce_x_pdf_servi_comme_pdf(self):
        r = self.relayer("https://doc.essai-relais.ch/reglement.pdf")
        self.assertEqual((r.statut, r.entetes.get("content-type"), r.entetes.get("x-relais-type"), r.corps),
                         (200, "application/pdf", "application/x-pdf", PDF))


class RelaisDuNAS(_MemesReglesDuRelais, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reseau = outillage.ReseauSimule(NOMS, SITE, PAGES).demarrer()
        cls.nas = outillage.ServeurNAS(base="fictive", reseau=cls.reseau).demarrer()
        cls.cl = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()
        cls.reseau.arreter()

    def relayer(self, url, entetes=APPEL_FETCH):
        return self.cl.get("/api/proxy?url=" + outillage.q(url), entetes=entetes)


class RelaisDuMac(_MemesReglesDuRelais, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reseau = outillage.ReseauSimule(NOMS, SITE, PAGES).demarrer()
        cls.mac = outillage.ServeurMac(reseau=cls.reseau).demarrer()
        cls.cl = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()
        cls.reseau.arreter()

    def relayer(self, url, entetes=APPEL_FETCH):
        return self.cl.get("/proxy?url=" + outillage.q(url), entetes=entetes)


if __name__ == "__main__":
    unittest.main()
