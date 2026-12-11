# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Droit « chantier » appliqué par le serveur comme par la page
(spec R9 : droits cohérents dans le menu, les écrans et le serveur). La page exige « chantier : écriture » pour classer un document
par phase (sgdocphase) et pour les documents des estimations (sgestimdoc)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

CDP = outillage.COMPTES_FICTIFS["cdp"]
PROJET = 7001
# motif attendu : le refus vient du droit « chantier » (et non d'un autre refus, p. ex. « projet non modifiable »)
REFUS_CHANTIER = (403, "droits", "Chantier (descriptifs, devis, coûts) : lecture seule")


class ChantierEnLectureSeule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        adm = cls.adm = nas.admin_fictif()
        st, tl = nas.lier_staff(adm, CDP["ID"]), nas.ids(adm, "timelog")[0]
        # projet du chef de projet (il y a saisi des heures : « ses projets ») ; droit chantier ramené à « lecture »
        r = nas.commit(adm, [
            {"t": "project", "id": PROJET, "bseq": 0, "val": {"ID": PROJET, "NUMBER": "99ESS", "TITLE": "Projet fictif", "STATECODE": 1}},
            {"t": "timelog", "id": tl, "bseq": 0, "val": {"ID": tl, "STAFF_ID": st, "PROJECT_ID": PROJET, "TIMELOGSTATECODE": 0,
                                                          "STARTTIME": "2026-12-01 08:00:00", "ENDTIME": "2026-12-01 09:00:00"}}])
        assert r.statut == 200, r
        nas.donner_droits(adm, "cdp", {"chantier": "lecture"})
        cls.cdp = nas.compte_actif(adm, "cdp", ip="10.0.0.31")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def refus(self, r):
        j = r.json or {}
        return r.statut, j.get("error"), str(j.get("msg") or "")[:len(REFUS_CHANTIER[2])]

    def test_classer_un_document_par_phase_refuse(self):
        r = self.nas.commit(self.cdp, [{"t": "sgdocphase", "id": "depotfichier:1", "bseq": 0,
                                        "val": {"ID": "depotfichier:1", "PROJECT_ID": PROJET, "PHASE": "32"}}])
        self.assertEqual(self.refus(r), REFUS_CHANTIER, r.texte)

    def test_document_d_une_estimation_refuse(self):
        r = self.nas.commit(self.cdp, [{"t": "sgestimdoc", "id": "1/element", "bseq": 0,
                                        "val": {"ID": "1/element", "PROJECT_ID": PROJET, "doc": None}}])
        self.assertEqual(self.refus(r), REFUS_CHANTIER, r.texte)


class ChantierEnEcritureProjetNonModifiable(unittest.TestCase):
    """Collaborateur : « Chantier » en lecture et modification, « Projets modifiables » resté à « Aucun » (valeur d'origine). Le refus nomme le droit
    qui manque, pas celui que la personne a."""
    def test_le_refus_nomme_le_droit_projets_modifiables(self):
        nas = outillage.ServeurNAS(base=outillage.base_feuille("collab")).demarrer()
        self.addCleanup(nas.arreter)
        adm = nas.admin_fictif()
        nas.donner_droits(adm, "collab", {"chantier": "ecriture"})
        col = nas.compte_actif(adm, "collab", ip="10.0.0.35")
        op = {"t": "costestimatedocument", "id": 9752, "bseq": 0, "val": {"ID": 9752, "PROJECT_ID": outillage.PROJET_FH, "VERSION": "Devis fictif"}}
        r = nas.commit(col, [op])
        self.assertEqual((r.statut, r.json["error"]), (403, "droits"), r.texte)
        self.assertIn("« Projets modifiables »", r.json["msg"])
        self.assertNotIn("lecture seule", r.json["msg"])
        nas.donner_droits(adm, "collab", {"chantier": "ecriture", "projets_modifier": "siens"})
        self.assertEqual(nas.commit(col, [op]).statut, 200)


class DocumentsSelonLeDroit(unittest.TestCase):
    """Documents du contrôle des coûts et fichiers déposés : ils suivent le droit « chantier », et les dossiers des contrats et des factures ceux
    des contrats et des factures ; les autres fichiers de l'affaire suivent l'affaire seulement."""
    AFFAIRE, DOC = outillage.PROJET_FH, outillage.DOC_CC
    DOSSIERS = {"chantier": "Construction/Costcontrol/%d/9751/coco/award", "devis": "Construction/Costestimate/%d/9752/documents",
                "contrat": "ProjectDocuments/Documents/%d/Contracts/5", "calcul": "ProjectDocuments/Documents/%d/FeeCalculations/5",
                "facture": "ProjectDocuments/Documents/%d/Invoices/5", "autre": "ProjectDocuments/Documents/%d/Documents/Général"}

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("collab")
        outillage.ajouter(b, "costcontroldocument", {"ID": cls.DOC, "PROJECT_ID": cls.AFFAIRE, "STATECODE": 1})
        outillage.ajouter(b, "cocodoc", {"ID": "%d/overview" % cls.DOC, "PROJECT_ID": cls.AFFAIRE, "doc": {"nom": "Document fictif"}})
        nas = cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = nas.admin_fictif()
        cls.sha = {k: cls.adm.post("/fichiers/ranger", ("%PDF-1.4 " + k).encode("ascii")).json["sha"] for k in cls.DOSSIERS}
        r = nas.commit(cls.adm, [cls.fiche(k, sha=cls.sha[k]) for k in cls.DOSSIERS])
        assert r.statut == 200, r
        cls.col = nas.compte_actif(cls.adm, "collab", ip="10.0.0.33")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    @classmethod
    def fiche(cls, genre, nom="doc.pdf", sha=None):
        d = cls.DOSSIERS[genre] % cls.AFFAIRE
        return {"t": "depotfichier", "id": d + "/" + nom, "bseq": 0, "val": {"ID": d + "/" + nom, "PROJECT_ID": cls.AFFAIRE, "DOSSIER": d, "NOM": nom, "SHA256": sha}}

    def servis(self):
        """fichiers servis au collaborateur : leurs fiches et leur contenu disent la même chose → {genres}"""
        ids = self.nas.table(self.col, "depotfichier")
        fiches = {k for k in self.DOSSIERS if self.fiche(k)["id"] in ids}
        self.assertEqual({k for k in self.DOSSIERS if self.col.get("/fichiers/lire?sha=" + self.sha[k]).statut == 200}, fiches)
        return fiches

    def test_sans_acces(self):
        self.nas.donner_droits(self.adm, "collab", {"chantier": "aucun"})
        self.assertEqual(self.nas.table(self.col, "cocodoc"), {})
        self.assertEqual(self.servis(), {"autre"})
        for k in ("chantier", "facture", "contrat"):                                                # ni écrit là où il ne lit pas
            self.assertEqual(self.nas.commit(self.col, [self.fiche(k, "neuf.pdf")]).statut, 403, k)
        self.assertEqual(self.nas.commit(self.col, [self.fiche("autre", "neuf.pdf")]).statut, 200)

    def test_en_lecture(self):
        self.nas.donner_droits(self.adm, "collab", {"chantier": "lecture", "contrats": "lecture", "factures": "lecture", "projets_modifier": "siens"})
        self.assertEqual(self.servis(), set(self.DOSSIERS))
        e = self.nas.table(self.col, "cocodoc")["%d/overview" % self.DOC]
        r = self.nas.commit(self.col, [{"t": "cocodoc", "id": "%d/overview" % self.DOC, "bseq": e["s"], "val": dict(e["v"], options={"x": 1})}])
        self.assertEqual((r.statut, "lecture seule" in r.texte), (403, True), r.texte)


class AffaireCachee(unittest.TestCase):
    """Lettres d'une soumission et calculs d'honoraires : ces fiches ne portent pas leur affaire, elles la suivent par la soumission, l'offre, le
    contrat ou la facture qui les contient (ou qui les désigne)."""
    AUTRE, VUE = 9703, outillage.PROJET_FH                                                          # « 99TST » est cachée au chef de projet
    MONTANTS = ("projectfeecalculation", "projectfeecalculationamount", "projectfeetimeitem", "projectfeecostitem", "projectfeeadditionalitem",
                "projectpayment", "qrbill")

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "project", {"ID": cls.AUTRE, "NUMBER": "99TST", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
        for n, p in ((100, cls.VUE), (200, cls.AUTRE)):                                             # mêmes fiches dans les deux affaires : 1xx et 2xx
            outillage.ajouter(b, "devisdocument", {"ID": n, "PROJECT_ID": p, "VERSION": "Soumission fictive"})
            outillage.ajouter(b, "soumissiondoc", {"ID": n + 1, "DOCUMENT_ID": n, "type": "refus", "textes": {"t": "Lettre fictive"}})
            outillage.ajouter(b, "projectfee", {"ID": n, "PROJECT_ID": p})
            outillage.ajouter(b, "projectfeecalculation", {"ID": n + 2, "PROJECTFEE_ID": n, "TIMECALCULATIONAMOUNT_ID": n + 3, "COSTCALCULATIONAMOUNT_ID": n + 4},
                              {"ID": n + 5, "PROJECTFEE_ID": None, "TIMECALCULATIONAMOUNT_ID": n + 6, "COSTCALCULATIONAMOUNT_ID": None})      # calcul d'un contrat sans offre
            outillage.ajouter(b, "projectfeecalculationamount", *({"ID": n + i, "AMOUNT1": 1000} for i in (3, 4, 6)))
            outillage.ajouter(b, "projectcontract", {"ID": n, "PROJECT_ID": p, "PROJECTFEECALCULATION_ID": n + 5})
            for t, champ in (("projectfeetimeitem", "PROJECTFEETIMECALC_ID"), ("projectfeecostitem", "PROJECTFEECOSTCALC_ID"),
                             ("projectfeeadditionalitem", "PROJECTFEEADDITIONALCALC_ID")):
                outillage.ajouter(b, t, {"ID": n + 7, champ: n + 2, "AMOUNT": 1})
            outillage.ajouter(b, "projectinvoice", {"ID": n, "PROJECT_ID": p, "QRBILL_ID": n + 8, "PROJECTPAYMENT_ID": n + 9})
            outillage.ajouter(b, "qrbill", {"ID": n + 8, "AMOUNT": 1})
            outillage.ajouter(b, "projectpayment", {"ID": n + 9, "AMOUNT": 1})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.34")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def refuse(self, *ops):
        r = self.nas.commit(self.cdp, ops)
        self.assertEqual(r.statut, 403, r.texte)

    def test_lettre_ni_lue_ni_modifiee_ni_supprimee(self):
        self.assertEqual(set(self.nas.table(self.cdp, "soumissiondoc")), {"101"})
        e = self.nas.table(self.adm, "soumissiondoc")["201"]
        self.refuse({"t": "soumissiondoc", "id": 201, "bseq": e["s"], "val": dict(e["v"], textes={"t": "Texte changé"})})
        self.refuse({"t": "soumissiondoc", "id": 201, "bseq": e["s"], "val": None})
        self.refuse({"t": "soumissiondoc", "id": 901, "bseq": 0, "val": {"ID": 901, "DOCUMENT_ID": 200}})
        self.assertEqual(self.nas.table(self.adm, "soumissiondoc")["201"], e)

    def test_lettre_de_son_affaire_et_soumission_dupliquee(self):
        ops = [{"t": "devisdocument", "id": 910, "bseq": 0, "val": {"ID": 910, "PROJECT_ID": self.VUE, "VERSION": "Copie"}},
               {"t": "soumissiondoc", "id": 911, "bseq": 0, "val": {"ID": 911, "DOCUMENT_ID": 910, "type": "refus"}}]
        self.assertEqual(self.nas.commit(self.cdp, ops).statut, 200)
        self.assertIn("911", self.nas.table(self.cdp, "soumissiondoc"))
        L = {t: self.nas.table(self.cdp, t) for t in ("devisdocument", "soumissiondoc")}
        r = self.nas.commit(self.cdp, [{"t": o["t"], "id": o["id"], "bseq": L[o["t"]][str(o["id"])]["s"], "val": None} for o in ops])
        self.assertEqual(r.statut, 200, r.texte)

    def test_calculs_d_honoraires_factures_et_encaissements(self):
        # servis pour son affaire seulement, aussi après un redémarrage et quand les fiches arrivent en un envoi, dans n'importe quel ordre
        self.nas.donner_droits(self.adm, "cdp", {"contrats": "edition", "factures": "edition"})
        siens = dict({t: {"107"} for t in self.MONTANTS[2:5]}, projectfeecalculation={"102", "105"}, projectfeecalculationamount={"103", "104", "106"},
                     projectpayment={"109"}, qrbill={"108"})
        for _ in range(2):
            self.assertEqual({t: set(self.nas.table(self.cdp, t)) for t in self.MONTANTS}, siens)
            self.nas.redemarrer()
        for n, ordre in ((300, 1), (400, -1)):
            fiches = [("projectfeecalculationamount", {"ID": n + 2}), ("projectfeecalculation", {"ID": n + 1, "TIMECALCULATIONAMOUNT_ID": n + 2}),
                      ("projectcontract", {"ID": n, "PROJECT_ID": self.AUTRE, "PROJECTFEECALCULATION_ID": n + 1})][::ordre]
            self.assertEqual(self.nas.commit(self.adm, [{"t": t, "id": v["ID"], "bseq": 0, "val": v} for t, v in fiches]).statut, 200)
        self.assertEqual({t: set(self.nas.table(self.cdp, t)) for t in self.MONTANTS}, siens)
        self.refuse({"t": "projectfeecalculationamount", "id": 203, "val": {"ID": 203, "AMOUNT1": 1}})
        # les désigner depuis son affaire ne les ouvre pas
        self.refuse({"t": "projectfeecalculation", "id": 920, "bseq": 0, "val": {"ID": 920, "PROJECTFEE_ID": 100, "TIMECALCULATIONAMOUNT_ID": 203}})
        self.refuse({"t": "projectcontract", "id": 921, "bseq": 0, "val": {"ID": 921, "PROJECT_ID": self.VUE, "PROJECTFEECALCULATION_ID": 205}})


if __name__ == "__main__":
    unittest.main()
