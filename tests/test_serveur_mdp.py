# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Changement de son mot de passe (POST /api/password).
Contrat (activation.md, Session) : refus en 403 avec error « old » | « new » | « identique » | « faible » | « droits »."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ADM = outillage.COMPTES_FICTIFS["admin"]


class ChangementDeMotDePasse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_nouveau_mot_de_passe_identique_a_l_ancien_refuse(self):
        m = ADM["mdp"]
        r = self.adm.post("/api/password", {"old": m, "new": m, "confirm": m})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "identique"), r.texte)

    def test_remise_par_l_administrateur_refusee_sur_la_base_du_bureau(self):
        # contrat (Écran de l'administrateur, révisé le 10.12.2026) : sur la base du bureau, l'administrateur ne choisit jamais le
        # mot de passe d'un autre compte (décision 3 de Paulo) — mot de passe oublié = nouveau code d'activation. Le mot de passe
        # du collègue reste celui qu'il a choisi.
        m, autre = "Pluie-Verte-2026", "Neige-Bleue-2026"
        i = self.nas.creer_compte(self.adm, "essai.remise", "Essai Remise", "ER")
        self.nas.mot_de_passe("essai.remise", m)
        r = self.adm.post("/api/password/reset", {"appuser_id": str(i), "new": autre, "confirm": autre})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "activation"), r.texte)
        self.assertIn("code d'activation", (r.json or {}).get("msg", ""))
        self.nas.connecter("essai.remise", m, ip="10.0.0.31")   # l'ancien mot de passe vaut toujours

    def test_remise_de_son_propre_mot_de_passe_refusee_sur_la_base_du_bureau(self):
        # son propre mot de passe se change par POST /api/password (ancien mot de passe exigé), jamais par la remise
        autre = "Neige-Bleue-2026"
        r = self.adm.post("/api/password/reset", {"appuser_id": str(ADM["ID"]), "new": autre, "confirm": autre})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "activation"), r.texte)


class ChangementSurLaBaseDEssaiDuMac(unittest.TestCase):
    """Même route, base d'essai du Mac (page DeltaSub.html, pas de mode bureau : pas d'ouverture de session). Le contrat ne distingue
    pas les modes : un nouveau mot de passe identique à l'ancien est refusé de la même façon."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_PAGE": "DeltaSub.html"}).demarrer()
        cls.nas.mot_de_passe(ADM["USERID"], ADM["mdp"])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_nouveau_mot_de_passe_identique_a_l_ancien_refuse(self):
        m = ADM["mdp"]
        r = self.nas.client().post("/api/password", {"userid": ADM["USERID"], "old": m, "new": m, "confirm": m})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "identique"), r.texte)

    def test_remise_d_un_compte_sans_mot_de_passe_permise(self):
        # contrat : « POST /api/password/reset reste pour la base d'essai du Mac (compte sans mot de passe) »
        c, m = outillage.COMPTES_FICTIFS["collab"], "Pluie-Verte-2026"
        r = self.nas.client().post("/api/password/reset", {"who": ADM["USERID"], "appuser_id": str(c["ID"]), "new": m, "confirm": m})
        self.assertEqual(r.statut, 200, r.texte)


class RemiseSurLaBaseDEssaiAvecSessions(unittest.TestCase):
    """Base d'essai du Mac où l'ouverture de session a été activée (POST /api/auth). Contrat (activation.md, tableau des routes de
    l'administrateur) : la remise ne vaut que pour un « compte sans mot de passe » — même avec sessions, l'administrateur ne
    remplace jamais le mot de passe choisi par une personne (décision 3 de Paulo : la personne choisit elle-même son mot de passe)."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_PAGE": "DeltaSub.html"}).demarrer()
        cls.nas.administrateur(ADM["USERID"], ADM["mdp"])
        cls.adm = cls.nas.client()
        r = cls.adm.post("/api/auth", {"enable": True, "userid": ADM["USERID"], "password": ADM["mdp"]})
        if r.statut != 200 or "ds_session" not in cls.adm.cookies:
            raise AssertionError("activation de l'ouverture de session refusée : %r" % r)

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_remise_d_un_mot_de_passe_existant_refusee(self):
        m, autre = "Pluie-Verte-2026", "Neige-Bleue-2026"
        i = self.nas.creer_compte(self.adm, "essai.remise.mac", "Essai Remise Mac", "RM")
        self.nas.mot_de_passe("essai.remise.mac", m)
        r = self.adm.post("/api/password/reset", {"appuser_id": str(i), "new": autre, "confirm": autre})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "reset"), r.texte)
        self.assertIn("code d'activation", (r.json or {}).get("msg", ""))
        self.nas.connecter("essai.remise.mac", m, ip="10.0.0.41")   # le mot de passe choisi vaut toujours

    def test_remise_d_un_compte_sans_mot_de_passe_permise(self):
        m = "Pluie-Verte-2026"
        i = self.nas.creer_compte(self.adm, "essai.neuf.mac", "Essai Neuf Mac", "NM")
        r = self.adm.post("/api/password/reset", {"appuser_id": str(i), "new": m, "confirm": m})
        self.assertEqual(r.statut, 200, r.texte)
        self.nas.connecter("essai.neuf.mac", m, ip="10.0.0.42")


if __name__ == "__main__":
    unittest.main()
