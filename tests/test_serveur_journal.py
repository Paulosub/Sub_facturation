# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Journal de sécurité (nas/LISEZMOI.md : « dans le journal du conteneur et
dans la base ») : ce qu'un inconnu tape sur la page de connexion n'y écrit ni fausse ligne, ni mot de passe tapé dans le champ du nom."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS["collab"]
TAPE = "Phrase-Tapee-42"                                      # mot de passe tapé par erreur dans le champ du nom


class JournalDeSecurite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_nom_tape_sans_compte_jamais_ecrit(self):
        for n, nom in enumerate((TAPE, "x\nSÉCURITÉ 2026-12-10T08:00:00 10.0.0.9 export_base faux.admin piege")):
            for chemin, corps in (("/api/login", {"password": "x"}), ("/api/activation", {"code": "ABCD", "new": "Pluie-Verte-2026", "confirm": "Pluie-Verte-2026"})):
                for _ in range(6):                                              # refus, puis blocage : les deux s'écrivent
                    self.assertIn(self.nas.client(ip="10.0.4.%d" % n).post(chemin, dict(corps, userid=nom)).statut, (401, 429))
        L = self.adm.get("/api/journal?n=200").json["evenements"]
        self.assertEqual({e["compte"] for e in L if e["ip"].startswith("10.0.4.")}, {"compte inconnu"})
        texte = self.nas.lire_journal()
        self.assertIn("compte inconnu", texte)
        for x in (TAPE, "faux.admin", "piege"):
            self.assertNotIn(x, texte)

    def test_nom_d_un_compte_ecrit(self):
        self.assertEqual(self.nas.client(ip="10.0.5.1").post("/api/login", {"userid": C["USERID"], "password": "x"}).statut, 401)
        L = self.adm.get("/api/journal?n=200").json["evenements"]
        self.assertIn(("connexion_refusee", C["USERID"]), [(e["evt"], e["compte"]) for e in L if e["ip"] == "10.0.5.1"])

    def test_aucun_retour_a_la_ligne_dans_une_ligne_du_journal(self):
        # nom d'un vrai compte écrit avec un retour à la ligne
        u = "essai\nSÉCURITÉ leurre.admin"
        i = self.nas.creer_compte(self.adm, u, "Essai Ligne", "EL")
        self.nas.code_activation(self.adm, i)
        self.assertFalse([l for l in self.nas.lire_journal().split("\n") if l.startswith("SÉCURITÉ leurre.admin")])


if __name__ == "__main__":
    unittest.main()
