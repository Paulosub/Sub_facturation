# -*- coding: utf-8 -*-
"""Couture (2) : serveur du Mac par HTTP, copie locale (fenêtres du Mac simulées).
Clé, origines admises (CORS), en-tête Host et appairage (contrat serveur_mac.md, § 1 à 4)."""
import os, sys, threading, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

# Origines d'essai admises par SG_ORIGINES (ports fictifs, jamais servis) : une par test d'appairage, pour que l'attente armée
# par une fenêtre refusée ou sans réponse ne touche pas les autres tests.
PAGE_A, PAGE_B = "http://127.0.0.1:18613", "http://127.0.0.1:18614"
P_REFUS, P_ABANDON, P_IMPOSSIBLE = "http://127.0.0.1:18615", "http://127.0.0.1:18616", "http://127.0.0.1:18617"
P_OUVERTE, P_OCCUPEE = "http://127.0.0.1:18618", "http://127.0.0.1:18619"
ETRANGERE = "https://site-quelconque.example"


def _code(r):
    return (r.statut, (r.json or {}).get("erreur"))


class SansCle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_sans_cle_info_repond_401_cle(self):
        r = self.mac.client(origine="null").get("/info")
        self.assertEqual(r.statut, 401)
        self.assertEqual((r.json or {}).get("erreur"), "cle")


class OriginesEtHote(unittest.TestCase):
    """CORS : seulement les origines admises, jamais « * » ; Host contrôlé (rebinding DNS) ; une clé par origine."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac(origines=(PAGE_A, PAGE_B)).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_origine_non_admise_403_origine_sans_en_tete_cors(self):
        r = self.mac.client(origine=ETRANGERE).get("/ping")
        self.assertEqual(_code(r), (403, "origine"), r.texte[:200])
        self.assertNotIn("access-control-allow-origin", r.entetes)

    def test_hote_etranger_403_hote_sans_en_tete_cors(self):
        r = self.mac.client(origine="null", hote="sauvegarde.attaquant.example:%d" % self.mac.port).get("/ping")
        self.assertEqual(_code(r), (403, "hote"), r.texte[:200])
        self.assertNotIn("access-control-allow-origin", r.entetes)

    def test_origine_admise_recoit_sa_propre_origine_jamais_etoile(self):
        for origine in (PAGE_A, "null"):
            r = self.mac.client(origine=origine).get("/ping")
            self.assertEqual(r.entetes.get("access-control-allow-origin"), origine)
            self.assertEqual(r.entetes.get("vary"), "Origin")

    def test_ping_ne_rend_que_ok(self):
        r = self.mac.client(origine="null").get("/ping")
        self.assertEqual((r.statut, r.json), (200, {"ok": True}))

    def test_cle_d_une_origine_refusee_pour_une_autre(self):
        page_a = self.mac.page_appairee(PAGE_A)
        cle = page_a.entetes_defaut["X-SG-Cle"]
        self.assertEqual(page_a.get("/info").statut, 200)
        r = self.mac.client(origine=PAGE_B, cle=cle).get("/info")
        self.assertEqual(_code(r), (401, "cle"), r.texte[:200])

    def test_meme_cle_a_chaque_appairage_de_la_meme_origine(self):
        c1 = self.mac.page_appairee(PAGE_A).entetes_defaut["X-SG-Cle"]
        c2 = self.mac.page_appairee(PAGE_A).entetes_defaut["X-SG-Cle"]
        self.assertEqual(c1, c2)

    def test_preflight_d_une_page_du_nas_vers_le_reseau_local(self):
        r = self.mac.client(origine=PAGE_A).requete("OPTIONS", "/info", entetes={
            "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "x-sg-cle",
            "Access-Control-Request-Private-Network": "true"})
        self.assertEqual(r.statut, 204)
        self.assertEqual(r.entetes.get("access-control-allow-origin"), PAGE_A)
        self.assertEqual(r.entetes.get("access-control-allow-private-network"), "true")
        self.assertIn("X-SG-Cle", r.entetes.get("access-control-allow-headers", ""))


class FenetresDAppairage(unittest.TestCase):
    """Réponses de POST /appairer selon la fenêtre du Mac : refusée, sans réponse, impossible, déjà ouverte (§ 4)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac(origines=(P_REFUS, P_ABANDON, P_IMPOSSIBLE, P_OUVERTE, P_OCCUPEE)).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.mac.retarder(0)
        cls.mac.arreter()

    def setUp(self):
        self.mac.retarder(0)

    def test_refuser_puis_redemander_aussitot_429_attendre_sans_fenetre(self):
        self.mac.repondre("refuser")
        page = self.mac.client(origine=P_REFUS)
        self.assertEqual(_code(self.mac.appairer(page)), (403, "refuse"))
        n = len(self.mac.fenetres())
        r = self.mac.appairer(page)
        self.assertEqual(_code(r), (429, "attendre"), r.texte[:200])
        self.assertTrue(1 <= r.json.get("dans", 0) <= 60, r.json)
        self.assertEqual(len(self.mac.fenetres()), n, "une nouvelle fenêtre a été ouverte pendant l'attente")

    def test_fenetre_sans_reponse_403_sans_reponse_puis_pause_d_une_minute(self):
        self.mac.repondre("abandon")
        page = self.mac.client(origine=P_ABANDON)
        self.assertEqual(_code(self.mac.appairer(page)), (403, "sans_reponse"))
        r = self.mac.appairer(page)
        self.assertEqual(_code(r), (429, "attendre"), r.texte[:200])
        self.assertTrue(1 <= r.json.get("dans", 0) <= 60, r.json)

    def test_fenetre_impossible_503_fenetre_sans_attente_armee(self):
        self.mac.repondre("impossible")
        page = self.mac.client(origine=P_IMPOSSIBLE)
        r = self.mac.appairer(page)
        self.assertEqual(_code(r), (503, "fenetre"), r.texte[:200])
        self.assertIn("Automatisation", r.json.get("error", ""))
        self.assertEqual(_code(self.mac.appairer(page)), (503, "fenetre"))

    def test_fenetre_deja_ouverte_409_occupe(self):
        self.mac.repondre("accepter")
        self.mac.retarder(4)
        n = len(self.mac.fenetres())
        premiere = threading.Thread(target=lambda: self.mac.appairer(self.mac.client(origine=P_OUVERTE)), daemon=True)
        premiere.start()
        self.mac.fenetres(au_moins=n + 1)
        r = self.mac.appairer(self.mac.client(origine=P_OCCUPEE))
        premiere.join(30)
        self.assertEqual(_code(r), (409, "occupe"), r.texte[:200])


if __name__ == "__main__":
    unittest.main()
