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
        # la fiche (staff) désigne deux CONTACTS : la personne et son adresse privée ; l'entité (contactowner) a son propre numéro
        cls.pers, cls.pro, cls.maison, cls.st = ids("contactowner"), 9571, 9572, ids("staff")
        cls.banque, cls.cible, cls.dispo = ids("bankaccount"), ids("stafftargettime"), ids("staffprojecttime")
        ops = [
            {"t": "contactowner", "id": cls.pers, "bseq": 0, "val": {"ID": cls.pers, "NAME1": "Fictif", "NAME2": "Collègue",
                                                                     "BIRTHDAY": "1980-01-02", "SOCIALSECURITYNUMBER": "756.0000.0000.00"}},
            {"t": "contact", "id": cls.pro, "bseq": 0, "val": {"ID": cls.pro, "CONTACTOWNER_ID": cls.pers, "NAME1": "Fictif"}},
            {"t": "contact", "id": cls.maison, "bseq": 0, "val": {"ID": cls.maison, "CONTACTOWNER_ID": cls.pers,
                                                                 "STREET": "Chemin fictif 1", "CITY": "Exempleville"}},
            {"t": "staff", "id": cls.st, "bseq": 0, "val": {"ID": cls.st, "SORTORDER": 5, "PERSON_ID": cls.pro,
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


class SaPropreNaissance(unittest.TestCase):
    """Chacun reçoit sa propre date de naissance, jamais celle d'une entité dont le numéro est par hasard celui de son contact."""

    def test_la_sienne_seulement(self):
        b = outillage.fiche_liee(outillage.base_fictive(), "collab", 9564, 9565)          # fiche liée au compte, contact n° 9565
        outillage.ajouter(b, "contact", {"ID": 9565, "CONTACTOWNER_ID": 9566, "NAME1": "Fictif"})
        outillage.ajouter(b, "contactowner", {"ID": 9566, "NAME1": "Fictif", "BIRTHDAY": "1980-01-02"},
                          {"ID": 9565, "NAME1": "Autre personne fictive", "BIRTHDAY": "1990-03-04"})
        with outillage.ServeurNAS(base=b) as nas:
            cl = nas.compte_actif(nas.admin_fictif(), "collab", ip="10.0.0.45")
            e = cl.get("/api/snapshot?t=contactowner").json["tables"]["contactowner"]
        self.assertEqual({i: x["v"].get("BIRTHDAY") for i, x in e.items()}, {"9566": "1980-01-02", "9565": None})


class NomDUnCollegueDontLAdressePriveePorteLeNom(unittest.TestCase):
    """Même contact pour la personne et pour son adresse privée (PERSON_ID = HOMECONTACT_ID) : le nom reste servi — la page affiche un
    collaborateur, un intervenant, un participant de séance d'après ce contact —, l'adresse, les téléphones et le courriel jamais (R4)."""
    PERS, MAISON, ST = 9561, 9562, 9563
    PRIVES = {"STREET": "Chemin fictif 1", "POSTALCODE": "1000", "LOCATION": "Exempleville", "PHONENUMBER1": "000 00 00",
              "PHONENUMBER2": "000 00 01", "EMAIL1": "prive@exemple.invalid", "REMARK": "Remarque fictive"}

    @classmethod
    def setUpClass(cls):
        b = outillage.base_avec(
            contactowner=[{"ID": cls.PERS, "TYPECODE": 1, "NAME1": "Fictif", "NAME2": "Collègue"}],
            contact=[dict({"ID": cls.MAISON, "CONTACTOWNER_ID": cls.PERS, "NAME1": "Fictif", "NAME2": "Collègue", "COMPANYROLE": "Architecte"}, **cls.PRIVES)],
            staff=[{"ID": cls.ST, "INITIALS": "EFC", "ISACTIVE": 1, "PERSON_ID": cls.MAISON, "HOMECONTACT_ID": cls.MAISON}])
        nas = cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = nas.admin_fictif()
        cls.cl = {"cdp": nas.compte_actif(cls.adm, "cdp", ip="10.0.0.43"), "collab": nas.compte_actif(cls.adm, "collab", ip="10.0.0.44")}

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def contact(self, cl, chemin="/api/snapshot?t=contact"):
        return ((cl.get(chemin).json["tables"].get("contact") or {}).get(str(self.MAISON)) or {})

    def test_le_nom_et_la_fonction_sont_servis_sans_les_coordonnees_privees(self):
        for p, cl in self.cl.items():
            for chemin in ("/api/snapshot?t=contact", "/api/changes?since=0"):
                self.assertEqual(self.contact(cl, chemin).get("v"), {"ID": self.MAISON, "CONTACTOWNER_ID": self.PERS, "NAME1": "Fictif",
                                                                     "NAME2": "Collègue", "COMPANYROLE": "Architecte"}, (p, chemin))

    def test_modifier_ce_contact_garde_les_coordonnees_cachees(self):
        e = self.contact(self.cl["cdp"])
        r = self.nas.commit(self.cl["cdp"], [{"t": "contact", "id": self.MAISON, "bseq": e["s"], "val": dict(e["v"], COMPANYROLE="Associé")}])
        self.assertEqual(r.statut, 200, r.texte)
        v = self.contact(self.adm)["v"]
        self.assertEqual(v["COMPANYROLE"], "Associé")
        self.assertEqual({k: v.get(k) for k in self.PRIVES}, self.PRIVES)


class CollegueAUneSeuleFiche(unittest.TestCase):
    """Collègue dont la fiche n'a pas d'adresse privée à part (HOMECONTACT_ID absent ou vide) : son seul contact porte son domicile — le nom reste
    servi, l'adresse, les téléphones et le courriel jamais (R4). Chacun reçoit le sien en entier."""
    PRIVES = NomDUnCollegueDontLAdressePriveePorteLeNom.PRIVES

    def test_ses_coordonnees_ne_sont_pas_servies(self):
        b = outillage.fiche_liee(outillage.base_fictive(), "collab", 9564, 9565)
        for i, champs in ((9571, {}), (9572, {"HOMECONTACT_ID": None})):
            outillage.ajouter(b, "staff", dict({"ID": i, "INITIALS": "F%d" % i, "ISACTIVE": 1, "PERSON_ID": i}, **champs))
        for i in (9565, 9571, 9572):
            outillage.ajouter(b, "contact", dict({"ID": i, "CONTACTOWNER_ID": i, "NAME1": "Fictif"}, **self.PRIVES))
        with outillage.ServeurNAS(base=b) as nas:
            adm = nas.admin_fictif()
            for p in ("cdp", "collab"):
                cl = nas.compte_actif(adm, p, ip="10.0.0.4%d" % len(p))
                for chemin in ("/api/snapshot?t=contact", "/api/changes?since=0"):
                    e = cl.get(chemin).json["tables"]["contact"]
                    for i in (9571, 9572):
                        self.assertEqual(e[str(i)]["v"], {"ID": i, "CONTACTOWNER_ID": i, "NAME1": "Fictif"}, (p, chemin))
                    if p == "collab":
                        self.assertEqual(e["9565"]["v"]["STREET"], "Chemin fictif 1", chemin)

    def test_les_siennes_meme_notees_aussi_dans_une_autre_fiche(self):
        # ancienne fiche de la même personne, reliée à aucun compte : son contact reste le sien
        b = outillage.fiche_liee(outillage.base_fictive(), "collab", 9564, 9565)
        outillage.ajouter(b, "staff", {"ID": 9571, "INITIALS": "ANC", "ISACTIVE": 0, "PERSON_ID": 9565})
        outillage.ajouter(b, "contact", dict({"ID": 9565, "CONTACTOWNER_ID": 9565, "NAME1": "Fictif"}, **self.PRIVES))
        with outillage.ServeurNAS(base=b) as nas:
            cl = nas.compte_actif(nas.admin_fictif(), "collab", ip="10.0.0.46")
            self.assertEqual(nas.table(cl, "contact")["9565"]["v"].get("STREET"), "Chemin fictif 1")


class FicheCacheeRattacheeAUnProjet(unittest.TestCase):
    """Un chef de projet ajoute le numéro d'un de SES projets à une donnée générale du bureau (compte bancaire ou adresse d'un collègue, fiche de
    collaborateur, modèle, jour férié) : elle ne devient pas une donnée de ce projet, donc pas modifiable pour autant."""
    MIEN, OWN, PRO, PRIVE, FICHE, BANQUE = 9701, 9580, 9581, 9582, 9583, 9584

    @classmethod
    def setUpClass(cls):
        b = outillage.fiche_liee(outillage.base_fictive(), "cdp", 9564, 9565)
        outillage.ajouter(b, "project", {"ID": cls.MIEN, "NUMBER": "99RAT", "TITLE": "Affaire fictive", "PROJECTSTATECODE": 2})
        outillage.ajouter(b, "projectmember", {"ID": 9702, "PROJECT_ID": cls.MIEN, "RESPCONTACT_ID": 9565, "TEAMROLECODE": 12})
        outillage.ajouter(b, "contactowner", {"ID": cls.OWN, "NAME1": "Fictif"})
        outillage.ajouter(b, "contact", {"ID": cls.PRO, "CONTACTOWNER_ID": cls.OWN, "NAME1": "Fictif"},
                          {"ID": cls.PRIVE, "CONTACTOWNER_ID": cls.OWN, "STREET": "Chemin fictif 1"})
        outillage.ajouter(b, "staff", {"ID": cls.FICHE, "PERSON_ID": cls.PRO, "HOMECONTACT_ID": cls.PRIVE, "INITIALS": "FIC", "ISACTIVE": 1})
        outillage.ajouter(b, "bankaccount", {"ID": cls.BANQUE, "CONTACTOWNER_ID": cls.OWN, "IBAN": "CH00 0000 0000 0000 0000 0"})
        outillage.ajouter(b, "publicholiday", {"ID": 9585, "NAMEFR": "Férié fictif"})
        outillage.ajouter(b, "modeledocument", {"ID": 9586, "NAME": "Modèle fictif"})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.46")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def ecrire(self, t, i, **champs):
        """Le chef de projet enregistre t/i avec ces champs, rattaché à son projet → (statut, valeur relue par l'administrateur)."""
        e = self.nas.table(self.adm, t).get(str(i)) or {}
        r = self.nas.commit(self.cdp, [{"t": t, "id": i, "bseq": e.get("s") or 0, "val": dict(e.get("v") or {"ID": i}, PROJECT_ID=self.MIEN, **champs)}])
        return r.statut, (self.nas.table(self.adm, t).get(str(i)) or {}).get("v")

    def test_son_projet_lui_est_bien_ouvert(self):
        self.assertEqual(self.ecrire("projectnote", 9590, TITLE="Note fictive")[0], 200)   # garde : le projet est modifiable par lui

    def test_donnees_d_un_collegue(self):
        for t, i, champs in (("bankaccount", self.BANQUE, {"IBAN": "CH11 1111"}), ("contact", self.PRIVE, {"STREET": "Ailleurs"}),
                             ("staff", self.FICHE, {"INITIALS": "XXX", "ISACTIVE": 0})):
            avant = self.nas.table(self.adm, t)[str(i)]["v"]
            self.assertEqual(self.ecrire(t, i, **champs), (403, avant), t)

    def test_parametres_et_modeles_du_bureau(self):
        for t, i in (("publicholiday", 9585), ("modeledocument", 9586)):
            avant = self.nas.table(self.adm, t)[str(i)]["v"]
            self.assertEqual(self.ecrire(t, i, NAMEFR="Changé"), (403, avant), t)

    def test_fiche_creee_de_toutes_pieces(self):
        self.assertEqual(self.ecrire("staff", 9587, INITIALS="NEW"), (403, None))

    def test_rattachement_par_une_subdivision_du_projet(self):
        self.assertEqual(self.ecrire("subproject", 9588, NAMEFR="Ouvrage fictif")[0], 200)
        e = self.nas.table(self.adm, "staff")[str(self.FICHE)]
        r = self.nas.commit(self.cdp, [{"t": "staff", "id": self.FICHE, "bseq": e["s"], "val": dict(e["v"], SUBPROJECT_ID=9588, INITIALS="XXX")}])
        self.assertEqual((r.statut, self.nas.table(self.adm, "staff")[str(self.FICHE)]["v"]["INITIALS"]), (403, "FIC"))


if __name__ == "__main__":
    unittest.main()
