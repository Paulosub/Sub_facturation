# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Un envoi qui crée un élément ET ce qu'il contient (séance et ses points,
tâche et sa note) : chaque enregistrement appartient au projet de son parent, même créé dans le même envoi (spec R9 : le chef de projet,
« projets modifiables : siens », peut créer un procès-verbal ou une tâche annotée sur son affaire, et sur aucune autre)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import PROJET_FH

AUTRE, SERIE = 9705, 9871                            # affaire dont le chef de projet n'est pas membre ; série de séances de son affaire


class EnvoiGroupe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "project", {"ID": AUTRE, "NUMBER": "88AUT", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
        outillage.ajouter(b, "meetingsequence", {"ID": SERIE, "PROJECT_ID": PROJET_FH, "NUMBER": "31"})
        outillage.ajouter(b, "meeting", {"ID": 9872, "MEETINGSEQUENCE_ID": SERIE, "MEETINGNUMBER": "1"})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.91")
        cls.collab = cls.nas.compte_actif(cls.adm, "collab", ip="10.0.0.92")      # membre d'aucune affaire

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def envoyer(self, client, *ops):
        return self.nas.commit(client, [{"t": t, "id": v["ID"], "bseq": 0, "val": v} for t, v in ops])

    def lus(self, client, t):
        return set((client.get("/api/snapshot?t=" + t).json["tables"].get(t) or {}))

    def test_seance_avec_sa_serie_ses_participants_et_ses_points(self):
        r = self.envoyer(self.cdp, ("meetingsequence", {"ID": 101, "PROJECT_ID": PROJET_FH, "NUMBER": "32"}),
                         ("meeting", {"ID": 102, "MEETINGSEQUENCE_ID": 101, "MEETINGNUMBER": "2"}),
                         ("meetingparticipant", {"ID": 103, "MEETING_ID": 102}), ("meetingitem", {"ID": 104, "MEETING_ID": 102, "TITLE": "Point fictif"}))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertIn("104", self.lus(self.cdp, "meetingitem"))
        self.assertNotIn("104", self.lus(self.collab, "meetingitem"))

    def test_tache_avec_sa_note(self):
        r = self.envoyer(self.cdp, ("projecttask", {"ID": 111, "PROJECT_ID": PROJET_FH, "TITLE": "Tâche fictive"}),
                         ("projecttasknote", {"ID": 112, "PROJECTTASK_ID": 111, "NOTE": "note fictive"}))
        self.assertEqual(r.statut, 200, r.texte)

    def test_enfant_envoye_avant_son_parent(self):
        # l'ordre des opérations d'un envoi ne change ni le droit, ni qui lit l'enregistrement ensuite
        r = self.envoyer(self.cdp, ("meetingitem", {"ID": 124, "MEETING_ID": 122, "TITLE": "Point fictif"}),
                         ("meeting", {"ID": 122, "MEETINGSEQUENCE_ID": SERIE, "MEETINGNUMBER": "3"}))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertNotIn("124", self.lus(self.collab, "meetingitem"))

    def test_rien_sur_l_affaire_d_un_autre(self):
        self.assertEqual(self.envoyer(self.cdp, ("projecttask", {"ID": 131, "PROJECT_ID": AUTRE, "TITLE": "Tâche fictive"}),
                                      ("projecttasknote", {"ID": 132, "PROJECTTASK_ID": 131, "NOTE": "note fictive"})).statut, 403)
        self.assertEqual(self.envoyer(self.cdp, ("projecttasknote", {"ID": 133, "PROJECTTASK_ID": 134, "NOTE": "parent absent"})).statut, 403)
        self.assertFalse({"131", "132", "133"} & (self.lus(self.adm, "projecttask") | self.lus(self.adm, "projecttasknote")))


if __name__ == "__main__":
    unittest.main()
