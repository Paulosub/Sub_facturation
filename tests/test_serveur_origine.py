# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Contrôle de l'origine des requêtes qui écrivent.
Contrat (activation.md, « Règles communes ») : toute requête POST doit venir de la page de l'app (Origin = l'adresse de l'app),
sinon 403 {"error": "origine"}."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ADM = outillage.COMPTES_FICTIFS["admin"]


class OrigineDesPost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.nas.administrateur(ADM["USERID"], ADM["mdp"])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_connexion_sans_origin_ni_sec_fetch_site_refusee(self):
        cl = self.nas.client(origine=None, sec_fetch_site=None)
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_ecriture_avec_session_mais_sans_origin_refusee(self):
        adm = self.nas.connecter(ADM["USERID"], ADM["mdp"])
        sans = outillage.ClientHTTP(self.nas.port)          # même cookie, ni Origin ni Sec-Fetch-Site
        sans.cookies.update(adm.cookies)
        r = sans.post("/api/commit", {"ops": []})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_page_de_l_app_toujours_admise(self):
        adm = self.nas.connecter(ADM["USERID"], ADM["mdp"])
        r = adm.post("/api/commit", {"ops": []})
        self.assertEqual(r.statut, 200, r.texte)

    def test_origin_juste_sans_sec_fetch_site_refuse(self):
        # contrat : « il faut Sec-Fetch-Site: same-origin ET Origin = l'adresse de l'app ». Adresse locale (127.0.0.1) : un
        # navigateur y envoie toujours Sec-Fetch-Site ; son absence = client qui n'est pas la page.
        cl = self.nas.client(sec_fetch_site=None)
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_adresse_https_origin_juste_sans_sec_fetch_site_refuse(self):
        # contrat (précision du 10.12.2026) : à une adresse https (cas du bureau : nom du NAS en https, relais Tailscale ou proxy
        # de DSM), un navigateur envoie toujours Sec-Fetch-Site ; son absence = client qui n'est pas la page, même avec l'Origin
        # juste. Ici : relais local qui annonce https (X-Forwarded-Proto), adresse du réseau local donnée par la page.
        h = "192.168.1.100:%d" % self.nas.port
        cl = self.nas.client(hote=h, origine="https://" + h, sec_fetch_site=None)
        cl.entetes_defaut["X-Forwarded-Proto"] = "https"
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_adresse_https_page_de_l_app_admise(self):
        # garde : la même requête avec Sec-Fetch-Site same-origin (ce qu'envoie la page) passe.
        h = "192.168.1.100:%d" % self.nas.port
        cl = self.nas.client(hote=h, origine="https://" + h)
        cl.entetes_defaut["X-Forwarded-Proto"] = "https"
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual(r.statut, 200, r.texte)

    def test_adresse_https_origin_en_http_sans_sec_fetch_site_refuse(self):
        # contrat : « Origin = l'adresse de l'app » ; l'app servie en https (ici relais local qui annonce https) n'a pas d'adresse
        # http : une Origin en http, même nom et même port, n'est pas la page, et l'absence de Sec-Fetch-Site ne se rattrape pas
        # par le schéma que l'Origin déclare.
        h = "192.168.1.100:%d" % self.nas.port
        cl = self.nas.client(hote=h, origine="http://" + h, sec_fetch_site=None)
        cl.entetes_defaut["X-Forwarded-Proto"] = "https"
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_adresse_https_origin_en_http_refuse_meme_avec_sec_fetch_site(self):
        # contrat (« sur une connexion en https, une Origin en http est refusée ») : la règle seule, sans l'absence de Sec-Fetch-Site
        # (test précédent), qui suffit déjà à faire refuser
        h = "192.168.1.100:%d" % self.nas.port
        cl = self.nas.client(hote=h, origine="http://" + h)
        cl.entetes_defaut["X-Forwarded-Proto"] = "https"
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_adresse_http_du_reseau_local_origin_seul_suffit(self):
        # contrat (précision du 10.12.2026) : à une adresse http du réseau local, le navigateur n'envoie jamais Sec-Fetch-Site
        # (adresse non sûre) ; la page y reste utilisable, Origin seul est contrôlé.
        cl = self.nas.client(hote="192.168.1.100:%d" % self.nas.port, sec_fetch_site=None)
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual(r.statut, 200, r.texte)

    def test_adresse_http_du_reseau_local_autre_origine_refusee(self):
        cl = self.nas.client(hote="192.168.1.100:%d" % self.nas.port, origine="http://192.168.1.50:%d" % self.nas.port,
                             sec_fetch_site=None)
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)


class OrigineSurUnNomLocal(unittest.TestCase):
    """Contrat (précision du 10.12.2026) : adresse locale = localhost, 127.0.0.1, ::1 et tout nom en « .localhost » (le navigateur
    les traite comme sûres et y envoie toujours Sec-Fetch-Site). Nom admis par le réglage du conteneur DELTASUB_HOTES."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_HOTES": "app.localhost"}).demarrer()
        cls.nas.administrateur(ADM["USERID"], ADM["mdp"])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_nom_en_localhost_origin_juste_sans_sec_fetch_site_refuse(self):
        cl = self.nas.client(hote="app.localhost:%d" % self.nas.port, sec_fetch_site=None)
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_nom_en_localhost_page_de_l_app_admise(self):
        cl = self.nas.client(hote="app.localhost:%d" % self.nas.port)
        r = cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})
        self.assertEqual(r.statut, 200, r.texte)


class OrigineDerriereUnRelais(unittest.TestCase):
    """Relais sur la machine du serveur (Tailscale serve, proxy de DSM). Contrat (« Règles communes », précision « Relais » du
    10.12.2026) : Origin = la même adresse que la requête, PORT COMPRIS ; un autre service de la même machine (même nom, autre port)
    n'est pas la page — son cookie de session serait pourtant envoyé."""

    NOM = "gestion.exemple.ch"

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_HOTES": cls.NOM}).demarrer()
        cls.nas.administrateur(ADM["USERID"], ADM["mdp"])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def _connexion(self, hote, origine, sec_fetch_site=None, **relais):
        """Connexion telle qu'un relais la transmet : Host reçu par le serveur, en-têtes X-Forwarded-… du relais."""
        cl = self.nas.client(hote=hote, origine=origine, sec_fetch_site=sec_fetch_site)
        for k, v in relais.items():
            cl.entetes_defaut["X-Forwarded-" + k.capitalize()] = v
        return cl.post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]})

    def _refusee(self, r):
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "origine"), r.texte)

    def test_hote_transmis_autre_port_refuse(self):
        self._refusee(self._connexion("127.0.0.1:7790", "http://gestion.exemple.ch:5000", host="gestion.exemple.ch"))

    def test_hote_garde_par_le_relais_autre_port_refuse(self):
        # relais qui laisse l'en-tête Host tel que le poste l'a envoyé (proxy de DSM), sans X-Forwarded-Host
        self._refusee(self._connexion("gestion.exemple.ch", "http://gestion.exemple.ch:5000"))

    def test_hote_reecrit_sans_hote_transmis_en_http_refuse(self):
        # l'adresse demandée n'est connue ni par le serveur (Host réécrit) ni confirmée par le navigateur (http : pas de
        # Sec-Fetch-Site) : le port de l'Origin ne peut pas être vérifié
        self._refusee(self._connexion("127.0.0.1:7790", "http://gestion.exemple.ch:5000"))

    def test_page_de_l_app_admise_hote_transmis(self):
        r = self._connexion("127.0.0.1:7790", "http://gestion.exemple.ch", host="gestion.exemple.ch")
        self.assertEqual(r.statut, 200, r.texte)

    def test_page_de_l_app_admise_hote_transmis_avec_port(self):
        r = self._connexion("127.0.0.1:7790", "http://gestion.exemple.ch:8080", host="gestion.exemple.ch:8080")
        self.assertEqual(r.statut, 200, r.texte)

    def test_page_de_l_app_admise_hote_garde(self):
        r = self._connexion("gestion.exemple.ch:8080", "http://gestion.exemple.ch:8080")
        self.assertEqual(r.statut, 200, r.texte)

    def test_page_de_l_app_en_https_admise_hote_transmis(self):
        r = self._connexion("127.0.0.1:7790", "https://gestion.exemple.ch", "same-origin", host="gestion.exemple.ch", proto="https")
        self.assertEqual(r.statut, 200, r.texte)

    def test_page_de_l_app_en_https_admise_relais_qui_n_annonce_pas_https(self):
        r = self._connexion("127.0.0.1:7790", "https://gestion.exemple.ch", "same-origin", host="gestion.exemple.ch")
        self.assertEqual(r.statut, 200, r.texte)

    def test_page_de_l_app_en_https_admise_hote_reecrit(self):
        # sans X-Forwarded-Host, le navigateur a lui-même comparé l'adresse entière (Sec-Fetch-Site same-origin)
        r = self._connexion("127.0.0.1:7790", "https://gestion.exemple.ch:7443", "same-origin", proto="https")
        self.assertEqual(r.statut, 200, r.texte)


class OrigineSurLaBaseDEssaiDuMac(unittest.TestCase):
    """Base d'essai du Mac (page DeltaSub.html, pas de mode bureau) : un outil local qui écrit sans Origin ni Sec-Fetch-Site reste
    admis (seule la base du bureau exige Origin)."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_PAGE": "DeltaSub.html"}).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_ecriture_sans_origin_admise(self):
        r = self.nas.client(origine=None, sec_fetch_site=None).post("/api/commit", {"ops": []})
        self.assertEqual(r.statut, 200, r.texte)


if __name__ == "__main__":
    unittest.main()
