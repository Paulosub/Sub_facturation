# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Spec R4 : données personnelles (n° AVS, naissance, IBAN, RH,
absences) jamais servies à un profil qui n'a pas le droit — par /api/snapshot comme par /api/changes.
Contrat (activation.md, « Données servies selon le profil ») : pour le chef de projet et le collaborateur (sans « équipe : taux »),
comptes des collègues réduits à ID, USERID, NAME, INITIALS, ISENABLED, LANGUAGECODE ; soldes de vacances, remarque et adresse privée
(staff) des collègues retirés ; n° AVS et date de naissance (contactowner) retirés ; adresse privée et comptes bancaires du personnel
retirés ; heures dues des collègues (collaborateur) ou leur report d'heures sup. et remarque (chef de projet) ; disponibilités des
collègues. Toutes les données ci-dessous sont fictives."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
VU = {"ID", "USERID", "NAME", "INITIALS", "ISENABLED", "LANGUAGECODE"}


class DonneesPersonnellesDUnCollegue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        adm = cls.adm = nas.admin_fictif()
        cls.cl = {"cdp": nas.compte_actif(adm, "cdp", ip="10.0.0.41"), "collab": nas.compte_actif(adm, "collab", ip="10.0.0.42")}
        cls.depuis = (adm.get("/api/changes?since=0").json or {}).get("seq") or 0
        ids = lambda t: nas.ids(adm, t)[0]
        cls.pers, cls.maison, cls.st = ids("contactowner"), ids("contact"), ids("staff")
        cls.banque, cls.cible, cls.dispo = ids("bankaccount"), ids("stafftargettime"), ids("staffprojecttime")
        ops = [
            {"t": "contactowner", "id": cls.pers, "bseq": 0, "val": {"ID": cls.pers, "NAME1": "Fictif", "NAME2": "Collègue",
                                                                     "BIRTHDAY": "1980-01-02", "SOCIALSECURITYNUMBER": "756.0000.0000.00"}},
            {"t": "contact", "id": cls.maison, "bseq": 0, "val": {"ID": cls.maison, "CONTACTOWNER_ID": cls.pers,
                                                                 "STREET": "Chemin fictif 1", "CITY": "Exempleville"}},
            {"t": "staff", "id": cls.st, "bseq": 0, "val": {"ID": cls.st, "SORTORDER": 5, "PERSON_ID": cls.pers,
                                                            "HOMECONTACT_ID": cls.maison, "HOLIDAYS": 212.5, "HOLIDAYBALANCE": 17,
                                                            "REMARK": "Remarque fictive"}},
            {"t": "bankaccount", "id": cls.banque, "bseq": 0, "val": {"ID": cls.banque, "CONTACTOWNER_ID": cls.pers,
                                                                     "IBAN": "CH00 0000 0000 0000 0000 0"}},
            {"t": "stafftargettime", "id": cls.cible, "bseq": 0, "val": {"ID": cls.cible, "STAFF_ID": cls.st, "YEAR": 2026,
                                                                        "TARGETTIMEREDUCTION": 12, "REMARK": "Report fictif"}},
            {"t": "staffprojecttime", "id": cls.dispo, "bseq": 0, "val": {"ID": cls.dispo, "STAFF_ID": cls.st, "YEAR": 2026}},
        ]
        snap = (adm.get("/api/snapshot?t=appuser").json or {}).get("tables", {}).get("appuser", {})
        for k in ("cdp", "collab"):
            compte = snap.get(str(C[k]["ID"])) or {}
            ops.append({"t": "appuser", "id": C[k]["ID"], "bseq": compte.get("s") or 0,
                        "val": dict(compte.get("v") or {}, EMAIL="essai.%s@exemple.invalid" % k, PHONE="000 000 00 00")})
        r = nas.commit(adm, ops)
        assert r.statut == 200, r

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def servi(self, profil, voie, t, i):
        """Enregistrement t/i tel que servi à ce profil par /api/snapshot ou /api/changes → dict, ou None s'il n'est pas servi."""
        chemin = "/api/snapshot?t=%s" % t if voie == "snapshot" else "/api/changes?since=%d" % self.depuis
        cl = self.adm if profil == "admin" else self.cl[profil]
        r = cl.get(chemin)
        self.assertEqual(r.statut, 200, r.texte)
        e = (((r.json or {}).get("tables") or {}).get(t) or {}).get(str(i))
        return None if e is None else (e.get("v") or {})

    def test_l_administrateur_recoit_tout(self):
        # garde : les données sont bien là pour qui a le droit
        for voie in ("snapshot", "changes"):
            self.assertEqual(self.servi("admin", voie, "contactowner", self.pers).get("SOCIALSECURITYNUMBER"), "756.0000.0000.00")
            self.assertEqual(self.servi("admin", voie, "staff", self.st).get("REMARK"), "Remarque fictive")

    def test_numero_avs_et_naissance_retires(self):
        for p in ("cdp", "collab"):
            for voie in ("snapshot", "changes"):
                v = self.servi(p, voie, "contactowner", self.pers)
                self.assertEqual(v.get("NAME1"), "Fictif", (p, voie))
                self.assertFalse({"SOCIALSECURITYNUMBER", "BIRTHDAY"} & set(v), (p, voie, v))

    def test_soldes_de_vacances_remarque_et_adresse_privee_de_la_fiche_retires(self):
        for p in ("cdp", "collab"):
            for voie in ("snapshot", "changes"):
                v = self.servi(p, voie, "staff", self.st)
                self.assertIsNotNone(v, (p, voie))
                self.assertFalse({"HOLIDAYS", "HOLIDAYBALANCE", "REMARK", "HOMECONTACT_ID"} & set(v), (p, voie, v))

    def test_adresse_privee_non_servie(self):
        for p in ("cdp", "collab"):
            for voie in ("snapshot", "changes"):
                self.assertIsNone(self.servi(p, voie, "contact", self.maison), (p, voie))

    def test_compte_bancaire_du_personnel_non_servi(self):
        for p in ("cdp", "collab"):
            for voie in ("snapshot", "changes"):
                self.assertIsNone(self.servi(p, voie, "bankaccount", self.banque), (p, voie))

    def test_compte_d_un_collegue_reduit(self):
        # le collaborateur regarde le compte du chef de projet, le chef de projet celui du collaborateur
        for lecteur, collegue in (("collab", "cdp"), ("cdp", "collab")):
            self.assertEqual(self.servi("admin", "snapshot", "appuser", C[collegue]["ID"]).get("EMAIL"),
                             "essai.%s@exemple.invalid" % collegue)
            for voie in ("snapshot", "changes"):
                v = self.servi(lecteur, voie, "appuser", C[collegue]["ID"])
                self.assertEqual(v.get("USERID"), C[collegue]["USERID"], (lecteur, voie))
                self.assertLessEqual(set(v), VU, (lecteur, voie, v))

    def test_heures_dues_d_un_collegue(self):
        for voie in ("snapshot", "changes"):
            self.assertIsNone(self.servi("collab", voie, "stafftargettime", self.cible), voie)
            v = self.servi("cdp", voie, "stafftargettime", self.cible)   # contrôle des heures du chef de projet : heures prévues
            self.assertIsNotNone(v, voie)
            self.assertEqual(v.get("YEAR"), 2026)
            self.assertFalse({"TARGETTIMEREDUCTION", "REMARK"} & set(v), (voie, v))

    def test_disponibilites_d_un_collegue_non_servies(self):
        for p in ("cdp", "collab"):
            for voie in ("snapshot", "changes"):
                self.assertIsNone(self.servi(p, voie, "staffprojecttime", self.dispo), (p, voie))


if __name__ == "__main__":
    unittest.main()
