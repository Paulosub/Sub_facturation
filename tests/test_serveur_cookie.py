# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Cookie de session : posé par l'app seule. Une page d'un autre nom du même
domaine peut poser des cookies pour tout le domaine ; en https, le préfixe « __Host- » (règle des navigateurs : Secure, Path=/, sans
Domain) l'en empêche, et une requête qui porte deux cookies de session n'ouvre aucune session (laquelle serait la bonne ?)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
HTTPS = {"X-Forwarded-Proto": "https"}                             # relais local qui annonce https (Tailscale serve, proxy de DSM)


class CookieDeSession(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.nas.administrateur(C["admin"]["USERID"], C["admin"]["mdp"])
        cls.nas.mot_de_passe(C["collab"]["USERID"], C["collab"]["mdp"])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def connecte(self, compte, ip, https=True):
        cl = self.nas.client(ip=ip)
        if https:
            cl.origine = cl.origine.replace("http:", "https:")
            cl.entetes_defaut.update(HTTPS)
        r = cl.post("/api/login", {"userid": C[compte]["USERID"], "password": C[compte]["mdp"], "override": True})
        self.assertEqual(r.statut, 200, r.texte)
        return cl, r.entetes["set-cookie"]

    def compte(self, cl, **entetes):
        r = cl.get("/api/session", entetes=entetes or None)
        return (r.json.get("user") or {}).get("USERID")

    def test_en_https_un_nom_voisin_ne_peut_pas_le_poser(self):
        cl, pose = self.connecte("admin", "10.0.0.96")
        self.assertRegex(pose, r"^__Host-[^;]+; Path=/; .*Secure")
        self.assertNotIn("domain", pose.lower())
        jeton = next(iter(self.connecte("collab", "10.0.0.97")[0].cookies.values()))
        bon = "; ".join("%s=%s" % kv for kv in cl.cookies.items())
        for autre in ("ds_session=%s" % jeton, "ds_session=x", "a b=;, [x"):           # posés par une page voisine pour tout le domaine
            for cookies in (bon + "; " + autre, autre + "; " + bon):
                self.assertEqual(self.compte(cl, Cookie=cookies), C["admin"]["USERID"], cookies.replace(jeton, "…"))
        self.assertIsNone(self.compte(cl, Cookie="ds_session=%s" % jeton))

    def test_deux_cookies_de_session_n_ouvrent_aucune_session(self):
        for https in (True, False):
            (nom, a), (_, b) = (next(iter(self.connecte(x, "10.0.0.98", https)[0].cookies.items())) for x in ("admin", "collab"))
            cl = self.connecte("admin", "10.0.0.98", https)[0]
            self.assertIsNone(self.compte(cl, Cookie="%s=%s; %s=%s" % (nom, a, nom, b)))

    def test_deconnexion_efface_le_cookie_pose(self):
        for https in (True, False):
            cl, pose = self.connecte("collab", "10.0.0.99", https)
            r = cl.post("/api/logout", {})
            self.assertEqual(r.entetes["set-cookie"].split("=")[0], pose.split("=")[0])
            self.assertEqual(cl.cookies, {})


if __name__ == "__main__":
    unittest.main()
