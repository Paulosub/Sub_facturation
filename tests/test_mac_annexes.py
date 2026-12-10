# -*- coding: utf-8 -*-
"""Couture (2) : serveur du Mac par HTTP, copie locale (fenêtres du Mac et « open » simulés).
Annexes : un fichier autorisé pour une page ne l'est pas pour les autres ; aucune réponse silencieuse ne trahit l'existence
d'un fichier ; dossiers protégés et types actifs refusés (contrat serveur_mac.md, § 6 « Règle des annexes »)."""
import os, sys, threading, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

AUTRE_PAGE = "http://127.0.0.1:18612"     # origine d'essai admise par SG_ORIGINES (port fictif, jamais servi)
_q = outillage.q


class RegistreParOrigine(unittest.TestCase):
    """Un fichier accepté dans la fenêtre « Autoriser la page « X » à lire le contenu de … » ne vaut que pour la page X."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac(origines=(AUTRE_PAGE,)).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_fichier_accepte_pour_une_page_demande_une_fenetre_a_une_autre(self):
        f = self.mac.chemin("annexes", "annexe.txt")
        with open(f, "w") as fh:
            fh.write("annexe projet")
        self.mac.repondre("accepter")
        page_a = self.mac.page_appairee(AUTRE_PAGE)
        self.assertEqual(page_a.get("/rawpath?path=" + _q(f)).statut, 200)
        disque = self.mac.page_appairee()
        self.mac.repondre("refuser")
        n = len(self.mac.fenetres())
        r = disque.get("/rawpath?path=" + _q(f))
        self.assertEqual((r.statut, (r.json or {}).get("erreur")), (403, "non_autorise"), r.texte[:200])
        vues = self.mac.fenetres(au_moins=n + 1)
        self.assertEqual(len(vues), n + 1)
        self.assertIn("une page ouverte depuis le disque", vues[-1])
        self.assertIn("annexe.txt", vues[-1])


class PasDOracleDExistence(unittest.TestCase):
    """Pendant l'attente qui suit une fenêtre sans réponse, un fichier absent répond comme un fichier présent (429) : une page
    ne peut pas sonder silencieusement l'existence des fichiers du Mac."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_fichier_absent_pendant_l_attente_repond_429_comme_un_present(self):
        present = self.mac.chemin("annexes", "present.txt")
        with open(present, "w") as fh:
            fh.write("x")
        page = self.mac.page_appairee()
        self.mac.repondre("abandon")
        self.assertEqual(page.get("/rawpath?path=" + _q(present)).statut, 403)
        r = page.get("/rawpath?path=" + _q(self.mac.chemin("annexes", "absent.txt")))
        self.assertEqual((r.statut, (r.json or {}).get("erreur")), (429, "attendre"), r.texte[:200])


class PasDOracleFenetreOuverte(unittest.TestCase):
    """Pendant qu'une fenêtre du serveur est ouverte sur le Mac (ici le sélecteur du Finder), un fichier absent répond comme un
    fichier présent (409 occupe) : la page ne peut pas sonder l'existence des fichiers en ouvrant elle-même une fenêtre."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.mac.retarder(0)
        cls.mac.arreter()

    def test_fichier_absent_pendant_une_fenetre_ouverte_repond_409_comme_un_present(self):
        page = self.mac.page_appairee()
        self.mac.retarder(4)
        n = len(self.mac.fenetres())
        finder = threading.Thread(target=lambda: page.get("/pickfile", delai=30), daemon=True)
        finder.start()
        self.mac.fenetres(au_moins=n + 1)
        r = page.get("/rawpath?path=" + _q(self.mac.chemin("annexes", "absent.txt")))
        finder.join(30)
        self.assertEqual((r.statut, (r.json or {}).get("erreur")), (409, "occupe"), r.texte[:200])


class OuvrirSansOracle(unittest.TestCase):
    """/openpath ne dit pas, sans fenêtre, si un fichier existe : dans un dossier protégé, hors des dossiers de projets (type
    refusé d'après le nom : extension active, ou pas d'extension pour ce qui n'est pas un dossier) et pendant l'attente qui suit
    une fenêtre sans réponse, un fichier présent et un fichier absent reçoivent la même réponse."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def _fichier(self, *p):
        f = self.mac.chemin(*p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "wb") as fh:
            fh.write(b"secret")
        return f

    def _rep(self, chemin):
        r = self.page.get("/openpath?path=" + _q(chemin))
        return (r.statut, (r.json or {}).get("erreur"))

    def test_present_et_absent_recoivent_la_meme_reponse(self):
        cas = (("dossier protégé", ("hors", ".ssh", "id_rsa"), ("hors", ".ssh", "absent"), (403, "non_autorise")),
               ("sans extension", ("hors", "secret"), ("hors", "absent"), (403, "type")),
               ("extension active", ("hors", "cle.pem"), ("hors", "absent.pem"), (403, "type")))
        n = len(self.mac.fenetres())
        for nom, present, absent, attendu in cas:
            with self.subTest(cas=nom):
                self._fichier(*present)
                self.assertEqual((self._rep(self.mac.chemin(*present)), self._rep(self.mac.chemin(*absent))),
                                 (attendu, attendu))
        self.assertEqual(len(self.mac.fenetres(delai=0.5)), n)
        with self.subTest(cas="pendant l'attente"):
            self.mac.repondre("abandon")
            vu = self._fichier("hors", "vu.pdf")
            self.assertEqual(self._rep(vu), (403, "sans_reponse"))
            self.assertEqual((self._rep(self.mac.chemin("hors", "secret")), self._rep(self.mac.chemin("hors", "absent"))),
                             ((429, "attendre"), (429, "attendre")))
        self.assertEqual(self.mac.ouvertures(delai=0.5), [])


class CopieSansOracle(unittest.TestCase):
    """/copypath avec une source absente : la réponse ne dit pas si le dossier de destination existe (dossiers de projets)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_destination_presente_ou_absente_meme_reponse(self):
        src = _q(self.mac.chemin("annexes", "absente.pdf"))
        present = self.mac.chemin("annexes", "Projets", "Archives")
        os.makedirs(present)
        reponses = []
        for dest in (present, self.mac.chemin("annexes", "Projets", "Inexistant")):
            r = self.page.get("/copypath?path=%s&dest=%s" % (src, _q(dest)))
            reponses.append((r.statut, (r.json or {}).get("erreur"), (r.json or {}).get("error")))
        self.assertEqual(reponses, [(404, "chemin", "Fichier introuvable.")] * 2)


class TypeRevuApresLaFenetre(unittest.TestCase):
    """/openpath d'un dossier hors des dossiers de projets : si, pendant la fenêtre « … ouvrir le dossier ? », le dossier est
    remplacé par un fichier sans extension (exécutable possible), l'accord ne l'ouvre pas (403 type, « open » non appelé)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.retarder(0)
        cls.mac.arreter()

    def test_dossier_remplace_par_un_fichier_pendant_la_fenetre_non_ouvert(self):
        plans = self.mac.chemin("hors", "plans")
        os.makedirs(plans)
        self.mac.repondre("accepter")
        self.mac.retarder(3)
        n = len(self.mac.fenetres())
        rep = {}
        t = threading.Thread(target=lambda: rep.setdefault("r", self.page.get("/openpath?path=" + _q(plans), delai=30)),
                             daemon=True)
        t.start()
        self.mac.fenetres(au_moins=n + 1)
        os.rmdir(plans)
        with open(plans, "w") as fh:
            fh.write("#!/bin/sh\necho essai\n")
        os.chmod(plans, 0o755)
        t.join(30)
        r = rep["r"]
        self.assertEqual(((r.statut, (r.json or {}).get("erreur")), self.mac.ouvertures(delai=0.5)), ((403, "type"), []),
                         r.texte[:200])


class DossiersProteges(unittest.TestCase):
    """Bibliothèque d'un compte et dossiers système : refusés sans fenêtre, quelle que soit la casse (disque du Mac insensible à
    la casse : « library » est le même dossier que « Library »)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_bibliotheque_d_un_compte_en_minuscules_refusee(self):
        d = self.mac.chemin("annexes", "Users", "paulo", "library", "Keychains")
        os.makedirs(d)
        f = os.path.join(d, "login.pdf")
        with open(f, "wb") as fh:
            fh.write(b"%PDF-1.4 essai")
        r = self.page.get("/openpath?path=" + _q(f))
        self.assertEqual((r.statut, (r.json or {}).get("erreur"), self.mac.ouvertures(delai=0.5)),
                         (403, "non_autorise", []), r.texte[:200])


    def test_dossier_systeme_d_un_autre_disque_par_l_alias_data_refuse(self):
        # /System/Volumes/Data/Volumes est le même dossier que /Volumes (macOS) : « Library » d'un autre disque y est protégé.
        f = "/System/Volumes/Data/Volumes/DisqueEssaiSG/Library/Preferences/essai.pdf"
        n = len(self.mac.fenetres())
        for route in ("/openpath", "/revealpath"):
            with self.subTest(route=route):
                r = self.page.get(route + "?path=" + _q(f))
                self.assertEqual((r.statut, (r.json or {}).get("erreur")), (403, "non_autorise"), r.texte[:200])
        self.assertEqual(len(self.mac.fenetres(delai=0.5)), n)


class TypesActifsNonOuverts(unittest.TestCase):
    """/openpath refuse (403 type) les raccourcis réseau du Finder, certificats, invitations, cartes de visite, documents à
    macros (diaporamas et classeurs binaires compris), profils d'installation, trousseau et autres types qui lancent une action, même dans un dossier de projets ; « open » n'est pas appelé."""
    EXTENSIONS = (".afploc", ".smbloc", ".ftploc", ".vncloc", ".atloc", ".cer", ".p12", ".ics", ".vcf", ".docm", ".xlsm",
                  ".mailbundle", ".jnlp", ".ppsm", ".sldm", ".xlsb", ".xla", ".xlm", ".mobileprovision", ".provisionprofile",
                  ".keychain-db")

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def test_types_actifs_refuses(self):
        for ext in self.EXTENSIONS:
            with self.subTest(ext=ext):
                f = self.mac.chemin("annexes", "raccourci" + ext)
                with open(f, "wb") as fh:
                    fh.write(b"x")
                r = self.page.get("/openpath?path=" + _q(f))
                self.assertEqual((r.statut, (r.json or {}).get("erreur")), (403, "type"), r.texte[:200])
        self.assertEqual(self.mac.ouvertures(delai=1), [])


if __name__ == "__main__":
    unittest.main()
