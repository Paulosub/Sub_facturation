# -*- coding: utf-8 -*-
"""Couture (2) : serveur du Mac par HTTP, copie locale (fenêtres du Mac et « open » simulés).
Un même dossier reste le même dossier, quelle que soit la façon de l'écrire : autre casse (le disque du Mac l'ignore) ou
forme « /System/Volumes/Data/… » (contrat serveur_mac.md, § 6 « Règle des annexes » : « même dossier »)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

_q = outillage.q


def _autre_casse(chemin, composant):
    """« chemin » avec le composant donné écrit en majuscules (ex. …/annexes/plan.pdf → …/ANNEXES/plan.pdf)."""
    parties = chemin.split(os.sep)
    i = len(parties) - 1 - parties[::-1].index(composant)
    parties[i] = composant.upper()
    return os.sep.join(parties)


class MemeDossierAutreEcriture(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()
        cls.annexes = os.path.realpath(cls.mac.chemin("annexes"))
        if not os.path.exists(_autre_casse(cls.annexes, "annexes")):
            cls.mac.arreter()
            raise unittest.SkipTest("disque sensible à la casse : sans objet")

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def _fichier(self, nom, contenu=b"plan"):
        f = os.path.join(self.annexes, nom)
        with open(f, "wb") as fh:
            fh.write(contenu)
        return f

    def test_ouvrir_un_fichier_des_dossiers_de_projets_ecrit_dans_une_autre_casse_sans_fenetre(self):
        f = self._fichier("plan.pdf")
        n = len(self.mac.fenetres())
        r = self.page.get("/openpath?path=" + _q(_autre_casse(f, "annexes")))
        self.assertEqual((r.statut, r.json), (200, {"ok": True}), r.texte[:200])
        self.assertEqual(len(self.mac.fenetres()), n, "une fenêtre a été demandée pour un dossier de projets")

    def test_fichier_choisi_relu_sous_la_forme_system_volumes_data_sans_fenetre(self):
        f = self._fichier("devis.txt", b"devis choisi")
        alias = "/System/Volumes/Data" + f
        if not os.path.exists(alias):
            self.skipTest("pas de forme « /System/Volumes/Data » pour ce dossier")
        self.mac.choisir(f)
        self.assertEqual(self.page.get("/pickfile").statut, 200)
        n = len(self.mac.fenetres())
        r = self.page.get("/rawpath?path=" + _q(alias))
        self.assertEqual((r.statut, r.corps), (200, b"devis choisi"), r.texte[:200])
        self.assertEqual(len(self.mac.fenetres()), n, "une fenêtre a été demandée pour un fichier déjà choisi")

    def test_copie_vers_un_dossier_de_projets_ecrit_dans_une_autre_casse(self):
        f = self._fichier("note.txt", b"note")
        self.mac.choisir(f)
        self.assertEqual(self.page.get("/pickfile").statut, 200)
        dest = os.path.join(self.annexes, "copies")
        os.makedirs(dest, exist_ok=True)
        r = self.page.get("/copypath?path=" + _q(f) + "&dest=" + _q(_autre_casse(dest, "annexes")))
        self.assertEqual((r.statut, (r.json or {}).get("name")), (200, "note.txt"), r.texte[:200])
        with open(os.path.join(dest, "note.txt"), "rb") as fh:
            self.assertEqual(fh.read(), b"note")

    def test_sauvegarde_dans_un_dossier_choisi_ecrit_dans_une_autre_casse(self):
        choisi = self.mac.chemin("hors", "sauvegardes_projet")
        os.makedirs(choisi)
        choisi = os.path.realpath(choisi)
        self.mac.choisir(choisi)
        self.assertEqual(self.page.get("/pickdir").statut, 200)
        r = self.page.post("/save?dir=" + _q(_autre_casse(choisi, "sauvegardes_projet")),
                           {"sa_contrats": [], "sa_factures5": []})
        self.assertEqual((r.statut, (r.json or {}).get("ok")), (200, True), r.texte[:200])
        self.assertEqual(len(os.listdir(choisi)), 1)


class NomAccentueAutreEcriture(unittest.TestCase):
    """Un nom accentué a deux écritures : lettre d'un bloc (NFC : clavier, page web) ou lettre suivie de son accent (NFD : noms créés
    par d'anciens logiciels du Mac). Le disque les confond ; le serveur aussi, casse comprise (contrat serveur_mac.md, § 6)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()
        cls.hors = os.path.realpath(cls.mac.chemin("hors"))
        cls.dossier = os.path.join(cls.hors, "De\u0301po\u0302t")        # « Dépôt » en NFD sur le disque
        os.makedirs(cls.dossier)
        if not os.path.exists(os.path.join(cls.hors, "D\u00c9P\u00d4T")):
            cls.mac.arreter()
            raise unittest.SkipTest("disque sensible à la casse ou à la forme des accents : sans objet")
        with open(os.path.join(cls.dossier, "note.txt"), "wb") as fh:
            fh.write(b"note du depot")
        cls.mac.choisir(os.path.join(cls.dossier, "note.txt"))
        assert cls.page.get("/pickfile").statut == 200

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def _relu_sans_fenetre(self, nom_dossier):
        n = len(self.mac.fenetres())
        r = self.page.get("/rawpath?path=" + _q(os.path.join(self.hors, nom_dossier, "note.txt")))
        self.assertEqual((r.statut, r.corps), (200, b"note du depot"), r.texte[:200])
        self.assertEqual(len(self.mac.fenetres()), n, "une fenêtre a été demandée pour un fichier déjà choisi")

    def test_fichier_choisi_relu_sous_l_ecriture_du_clavier_sans_fenetre(self):
        self._relu_sans_fenetre("D\u00e9p\u00f4t")

    def test_fichier_choisi_relu_sous_l_ecriture_du_clavier_et_une_autre_casse_sans_fenetre(self):
        self._relu_sans_fenetre("D\u00c9P\u00d4T")


class FichierAbsentDesDossiersDeProjetsAutreEcriture(unittest.TestCase):
    """Un fichier ABSENT des dossiers de projets, écrit dans une autre casse ou sous « /System/Volumes/Data/… », reçoit la même
    réponse que sous sa forme normale : 404 « Fichier introuvable. », sans passer par l'attente des fenêtres (contrat
    serveur_mac.md, § 6 : « même dossier pour … les dossiers de projets » ; « Fichier absent → 404 chemin »)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac().demarrer()
        cls.page = cls.mac.page_appairee()
        cls.annexes = os.path.realpath(cls.mac.chemin("annexes"))
        # Une fenêtre laissée sans réponse : pendant l'attente qui suit, un chemin qui demanderait une fenêtre répond 429.
        hors = cls.mac.chemin("hors.txt")
        with open(hors, "w") as fh:
            fh.write("x")
        cls.mac.repondre("abandon")
        assert cls.page.get("/rawpath?path=" + _q(hors)).statut == 403

    @classmethod
    def tearDownClass(cls):
        cls.mac.arreter()

    def _attendu_404(self, chemin):
        r = self.page.get("/openpath?path=" + _q(chemin))
        self.assertEqual((r.statut, (r.json or {}).get("erreur"), (r.json or {}).get("error")),
                         (404, "chemin", "Fichier introuvable."), r.texte[:200])

    def test_forme_normale(self):
        self._attendu_404(os.path.join(self.annexes, "absent.pdf"))

    def test_autre_casse(self):
        if not os.path.exists(_autre_casse(self.annexes, "annexes")):
            self.skipTest("disque sensible à la casse : sans objet")
        self._attendu_404(os.path.join(_autre_casse(self.annexes, "annexes"), "absent.pdf"))

    def test_forme_system_volumes_data(self):
        if not os.path.exists("/System/Volumes/Data" + self.annexes):
            self.skipTest("pas de forme « /System/Volumes/Data » pour ce dossier")
        self._attendu_404("/System/Volumes/Data" + os.path.join(self.annexes, "absent.pdf"))

    def test_dossier_absent_sous_un_dossier_absent_autre_casse(self):
        if not os.path.exists(_autre_casse(self.annexes, "annexes")):
            self.skipTest("disque sensible à la casse : sans objet")
        self._attendu_404(os.path.join(_autre_casse(self.annexes, "annexes"), "nulle", "part", "absent.pdf"))


if __name__ == "__main__":
    unittest.main()
