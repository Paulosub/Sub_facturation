# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Contrôle des heures et des frais d'un chef de projet (« heures : de
ses projets ») : contrat d'activation (« état d'une inscription changé seulement par le contrôle des heures, et le projet dans son
périmètre ») et spec R9 (une inscription que le serveur ne montre pas à un profil ne peut pas non plus être changée par lui)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

INTERNE, ABSENCE, BUREAU, ABSENCE_BUREAU = 9702, 9805, 9704, 9808
VACANCES_COLLEGUE, VACANCES, FRAIS_COLLEGUE = 9806, 9807, 9826          # inscriptions sans projet (vacances), note de frais sans projet


def base():
    """base_controleur (chef de projet qui a le contrôle des heures ; une collègue a une inscription sur son affaire) + l'affaire interne du
    bureau, dont il est aussi membre, et une absence de la collègue sur cette affaire."""
    b = outillage.base_controleur()
    outillage.ajouter(b, "project", {"ID": INTERNE, "NUMBER": "INT", "TITLE": "Affaire interne fictive", "PROJECTSTATECODE": 2,
                                     "ISINTERNAL": 1})
    outillage.ajouter(b, "projectmember", {"ID": 9912, "PROJECT_ID": INTERNE, "TEAMROLECODE": 12, "RESPCONTACT_ID": outillage.PERS_FH,
                                           "CONTACT_ID": outillage.PERS_FH})
    outillage.inscription(b, VACANCES_COLLEGUE, STAFF_ID=outillage.COLLEGUE_FH, PROJECT_ID=None, ISHOLIDAY=1, DESCRIPTION="vacances fictives")
    outillage.inscription(b, VACANCES, PROJECT_ID=None, ISHOLIDAY=1)
    outillage.ajouter(b, "projectcost", {"ID": FRAIS_COLLEGUE, "STAFF_ID": outillage.COLLEGUE_FH, "DESCRIPTION": "frais fictif"})
    # affaire du bureau reconnue à son numéro seulement (case « interne » non cochée) : il n'y a qu'une inscription à lui
    outillage.ajouter(b, "project", {"ID": BUREAU, "NUMBER": "SUB", "TITLE": "Affaire fictive du bureau", "PROJECTSTATECODE": 2})
    outillage.inscription(b, 9809, PROJECT_ID=BUREAU)
    outillage.inscription(b, ABSENCE_BUREAU, STAFF_ID=outillage.COLLEGUE_FH, PROJECT_ID=BUREAU, DESCRIPTION="absence fictive")
    return outillage.inscription(b, ABSENCE, STAFF_ID=outillage.COLLEGUE_FH, PROJECT_ID=INTERNE, DESCRIPTION="absence fictive")


class ControleDUnChefDeProjet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=base()).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.51")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def inscriptions(self, client):
        return client.get("/api/snapshot?t=timelog").json["tables"]["timelog"]

    def approuver(self, i):
        e = self.inscriptions(self.adm)[str(i)]
        return self.nas.commit(self.cdp, [{"t": "timelog", "id": i, "bseq": e["s"], "val": dict(e["v"], TIMELOGSTATECODE=3)}])

    def test_approuve_l_inscription_d_une_collegue_sur_son_affaire(self):
        r = self.approuver(outillage.HEURE_COLLEGUE_FH)
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(self.inscriptions(self.adm)[str(outillage.HEURE_COLLEGUE_FH)]["v"]["TIMELOGSTATECODE"], 3)

    def test_absence_d_une_collegue_ni_montree_ni_modifiable(self):
        self.assertNotIn(str(ABSENCE), self.inscriptions(self.cdp))
        r = self.approuver(ABSENCE)
        self.assertEqual(r.statut, 403, r.texte)
        self.assertEqual(self.inscriptions(self.adm)[str(ABSENCE)]["v"]["TIMELOGSTATECODE"], 0)

    def modifier_l_affaire(self, i, **champs):
        e = self.nas.table(self.adm, "project")[str(i)]
        return self.nas.commit(self.cdp, [{"t": "project", "id": i, "bseq": e["s"], "val": dict(e["v"], **champs)}])

    def test_une_affaire_interne_le_reste(self):
        # sinon les absences des collègues lui seraient servies : le numéro, le titre ou la case qui font l'affaire interne sont à l'administrateur
        for i, champs, absence in ((BUREAU, {"NUMBER": "88INT", "TITLE": "Divers"}, ABSENCE_BUREAU), (INTERNE, {"ISINTERNAL": 0}, ABSENCE)):
            r = self.modifier_l_affaire(i, **champs)
            self.assertEqual((r.statut, "interne" in r.texte), (403, True), r.texte)
            self.assertNotIn(str(absence), self.inscriptions(self.cdp))
        self.assertEqual(self.modifier_l_affaire(outillage.PROJET_FH, ISINTERNAL=1).statut, 403)     # ni l'inverse
        self.assertEqual(self.modifier_l_affaire(INTERNE, TITLE="Autre titre fictif").statut, 200)  # le reste de l'affaire lui est ouvert

    def test_vacances_et_frais_sans_projet_d_une_collegue_non_servis(self):
        # R4 : les absences d'une collègue ne sont pas servies à qui n'a que « heures : de ses projets » ; les siennes le sont
        for chemin in ("/api/snapshot?t=timelog,projectcost", "/api/changes?since=0"):
            t = self.cdp.get(chemin).json["tables"]
            self.assertNotIn(str(VACANCES_COLLEGUE), t["timelog"], chemin)
            self.assertNotIn(str(FRAIS_COLLEGUE), t.get("projectcost") or {}, chemin)
            self.assertIn(str(VACANCES), t["timelog"], chemin)


if __name__ == "__main__":
    unittest.main()
