# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Décisions de Paulo du 10.12.2026 (spec, « Comments ») :
(b) coût de revient, marge et taux internes masqués au chef de projet : « seul l'administrateur voit les montants liés aux salaires » —
    quels que soient les droits réglés dans Profils et accès (ici : tous au plus haut, le cas le plus large) ;
(c) aucun IBAN ni compte bancaire au collaborateur, pas même celui des entreprises — quels que soient ses droits.
Toutes les données ci-dessous sont fictives."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS


class MontantsLiesAuxSalaires(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        adm = cls.adm = nas.admin_fictif()
        cls.depuis = (adm.get("/api/changes?since=0").json or {}).get("seq") or 0
        cls.cl = {"cdp": nas.compte_actif(adm, "cdp", ip="10.0.0.61"), "collab": nas.compte_actif(adm, "collab", ip="10.0.0.62")}
        cls.st = nas.lier_staff(adm, C["cdp"]["ID"])                    # « ses projets » : il y a des heures
        ids = lambda t: nas.ids(adm, t)[0]
        cls.proj, cls.phase, cls.heure, cls.taux = ids("project"), ids("projectphase"), ids("timelog"), ids("staffrate")
        for p in ("cdp", "collab"):
            nas.donner_droits(adm, p, outillage.DROITS_AU_PLUS_HAUT)
        ops = [
            {"t": "project", "id": cls.proj, "bseq": 0, "val": {"ID": cls.proj, "NUMBER": "99ESS", "TITLE": "Projet fictif",
                                                                "PROJECTSTATECODE": 2}},
            {"t": "projectphase", "id": cls.phase, "bseq": 0, "val": {"ID": cls.phase, "PROJECT_ID": cls.proj, "NUMBER": 3}},
            {"t": "staffrate", "id": cls.taux, "bseq": 0, "val": {"ID": cls.taux, "STAFF_ID": cls.st, "VALIDFROM": "2026-01-01",
                                                                 "RATE": 80}},
            {"t": "timelog", "id": cls.heure, "bseq": 0, "val": {"ID": cls.heure, "STAFF_ID": cls.st, "PROJECT_ID": cls.proj,
                                                                "PHASE_ID": cls.phase, "TIMEYEAR": 2026, "TIMEMONTH": 2,
                                                                "TIMEDAY": 4, "TIMEPERIOD": 10}},
        ]
        r = nas.commit(adm, ops)
        assert r.statut == 200, r

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_cout_de_revient_des_projets_reserve_a_l_administrateur(self):
        r = self.adm.get("/api/couts")
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(r.json["projets"][str(self.proj)]["cout"], 800)      # 10 h à 80 CHF
        for p in ("cdp", "collab"):
            r = self.cl[p].get("/api/couts")
            self.assertEqual(r.statut, 403, (p, r.texte))
            self.assertNotIn("800", r.texte)

    def servi(self, client, voie, t):
        """Enregistrements de la collection t servis à ce client par /api/snapshot ou /api/changes → {id: valeur}."""
        r = client.get("/api/snapshot?t=" + t if voie == "snapshot" else "/api/changes?since=%d" % self.depuis)
        self.assertEqual(r.statut, 200, r.texte)
        return {i: e.get("v") for i, e in ((r.json.get("tables") or {}).get(t) or {}).items()}

    def test_taux_internes_et_donnees_de_salaire_jamais_servis(self):
        ops = [{"t": t, "id": "essai", "bseq": 0, "val": {"ID": "essai", "STAFF_ID": self.st, "MONTANT": 91000}}
               for t in ("sgcoutrevient", "sgcontrattravail", "sgbouclement", "sgapport")]
        r = self.nas.commit(self.adm, ops)
        self.assertEqual(r.statut, 200, r.texte)
        for voie in ("snapshot", "changes"):
            for t in ("staffrate", "sgcoutrevient", "sgcontrattravail", "sgbouclement", "sgapport"):
                self.assertEqual(len(self.servi(self.adm, voie, t)), 1, (voie, t))
                for p in ("cdp", "collab"):
                    self.assertEqual(self.servi(self.cl[p], voie, t), {}, (p, voie, t))

    def test_taux_internes_et_donnees_de_salaire_ni_modifiables(self):
        # le profil ne les reçoit pas : il ne peut pas non plus les remplacer sans les voir
        for p in ("cdp", "collab"):
            for t, i in (("staffrate", self.taux), ("sgcoutrevient", "param")):
                r = self.nas.commit(self.cl[p], [{"t": t, "id": i, "bseq": 0, "val": {"ID": i, "STAFF_ID": self.st, "RATE": 1}}])
                self.assertEqual(r.statut, 403, (p, t, r.texte))
                self.assertNotIn("80", r.texte, (p, t))
        self.assertEqual(self.servi(self.adm, "snapshot", "staffrate")[str(self.taux)]["RATE"], 80)

    def test_couts_horaires_de_la_planification_retires(self):
        # planification du temps d'un projet : parts et heures servies, coûts horaires (catégories, collaborateurs prévus) jamais
        champs = (("planningrole", "INTERNALRATE"), ("planningroletemplate", "INTERNALRATE"), ("planningtime", "INTERNALRATE"),
                  ("planningstaff", "STAFFRATE"), ("planningcostfactor", "INTERNALCOSTFACTOR"), ("planningmonth", "INTERNALCOSTFACTOR"))
        r = self.nas.commit(self.adm, [{"t": t, "id": 1, "bseq": 0, "val": {"ID": 1, "NAME": "Fictif", "TIMERATE": 40, f: 73}}
                                       for t, f in champs])
        self.assertEqual(r.statut, 200, r.texte)
        for voie in ("snapshot", "changes"):
            for t, f in champs:
                self.assertEqual(self.servi(self.adm, voie, t)["1"][f], 73, (voie, t))
                for p in ("cdp", "collab"):
                    self.assertEqual(self.servi(self.cl[p], voie, t), {"1": {"ID": 1, "NAME": "Fictif", "TIMERATE": 40}}, (p, voie, t))

    def test_modifier_la_planification_garde_le_cout_horaire_cache(self):
        self.nas.commit(self.adm, [{"t": "planningrole", "id": 2, "bseq": 0, "val": {"ID": 2, "NAME": "Avant", "INTERNALRATE": 73}}])
        seq = self.cl["cdp"].get("/api/snapshot?t=planningrole").json["tables"]["planningrole"]["2"]["s"]
        r = self.nas.commit(self.cl["cdp"], [{"t": "planningrole", "id": 2, "bseq": seq, "val": {"ID": 2, "NAME": "Après"}}])
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(self.servi(self.adm, "snapshot", "planningrole")["2"], {"ID": 2, "NAME": "Après", "INTERNALRATE": 73})


IBAN = "CH00 0000 0000 0000 0000 0"


class AucunCompteBancaireAuCollaborateur(unittest.TestCase):
    """Collaborateur aux droits réglés au plus haut : aucune réponse du serveur ne contient l'IBAN fictif."""
    DEPOSES = (("scan 1.pdf", "Factures d’entreprise"), ("scan 2.pdf", "Bons et ordres de paiement"), ("Facture 12.pdf", None),
               ("Ordre de paiement 3.pdf", None), ("Factures d’entreprise/scan 3.pdf", None),
               ("Plan de situation.pdf", None), ("garantie.pdf", None), ("Facture du géomètre.pdf", "Correspondance"))

    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        adm = cls.adm = nas.admin_fictif()
        cls.depuis = (adm.get("/api/changes?since=0").json or {}).get("seq") or 0
        cls.cl = {"cdp": nas.compte_actif(adm, "cdp", ip="10.0.0.63"), "collab": nas.compte_actif(adm, "collab", ip="10.0.0.64")}
        dos = "Construction/Costcontrol/1/1/coco/"
        cout = {"id": 1, "projetId": 1, "comptesMO": [{"banque": "Banque fictive", "iban": IBAN}],
                "paiements": [{"id": "p1", "numero": "1", "statut": "enTraitement", "banque": {"nom": "Banque fictive", "iban": IBAN}},
                              {"id": "p2", "numero": "2", "banque": {"compte": "00-000000-0", "texteCompte": IBAN}}],
                "ordresPaiement": [{"id": "o1", "numero": "1", "banque": {"iban": IBAN}}]}
        for p in ("cdp", "collab"):
            nas.donner_droits(adm, p, outillage.DROITS_AU_PLUS_HAUT)
        ops = [("project", 1, {"ID": 1, "NUMBER": "99ESS", "TITLE": "Projet fictif", "PROJECTSTATECODE": 2}),
                ("contactowner", 1, {"ID": 1, "NAME1": "Entreprise fictive"}),
                ("bankaccount", 1, {"ID": 1, "CONTACTOWNER_ID": 1, "IBAN": IBAN}),
                ("qrbillaccount", 1, {"ID": 1, "ACCOUNTNAME": "Compte fictif", "ACCOUNT": IBAN}),
                ("qrbill", 1, {"ID": 1, "CREDITORACCOUNT": IBAN}),
                ("costcontroldocument", 1, {"ID": 1, "PROJECT_ID": 1}),
                ("costcontrol", 1, cout),
                ("cocodoc", "1/payments", {"ID": "1/payments", "PROJECT_ID": 1, "options": {"filtre": {"comptes": [{"iban": IBAN}]}}})]
        ops += [("depotfichier", d, {"ID": d, "PROJECT_ID": 1, "DOSSIER": d.rsplit("/", 1)[0], "NOM": d.rsplit("/", 1)[1],
                                     "SHA256": "%064d" % n})
                for n, d in enumerate((dos + "payments/bons/bon.pdf", dos + "paymentorder/1/ordre.pdf",
                                       dos + "entrepreneurInvoices/1/facture.pdf", dos + "award/contrat.pdf"))]
        # fichiers déposés : type choisi à la main, sinon reconnu au sous-dossier puis au nom, comme dans l'onglet Documents
        ops += [("depotfichier", dos + "documents/" + n, dict({"ID": dos + "documents/" + n, "PROJECT_ID": 1, "DOSSIER": (dos + "documents/" + n).rsplit("/", 1)[0],
                                                              "NOM": n.rsplit("/", 1)[-1], "EXT": "pdf", "SHA256": "a%063d" % k}, **({"TYPE_DOC": t} if t else {})))
                for k, (n, t) in enumerate(cls.DEPOSES)]
        r = nas.commit(adm, [{"t": t, "id": i, "bseq": 0, "val": v} for t, i, v in ops])
        assert r.statut == 200, r
        nas.deposer_kv(adm, "sa_banques", [{"nom": "Banque fictive", "iban": IBAN}])
        nas.deposer_kv(adm, "sa_banques_ent", {"Entreprise fictive": [{"iban": IBAN}]})

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def servi(self, client, t):
        r = client.get("/api/snapshot?t=" + t)
        self.assertEqual(r.statut, 200, r.texte)
        return {i: e.get("v") for i, e in ((r.json.get("tables") or {}).get(t) or {}).items()}

    def test_aucune_reponse_ne_contient_l_iban(self):
        for chemin in ("/api/snapshot", "/api/changes?since=%d" % self.depuis, "/api/kv?since=0"):
            for p, n in (("admin", True), ("cdp", True), ("collab", False)):
                r = (self.adm if p == "admin" else self.cl[p]).get(chemin)
                self.assertEqual(r.statut, 200, (p, chemin))
                self.assertEqual(IBAN in r.texte, n, (p, chemin))
        self.assertNotIn("00-000000-0", self.cl["collab"].get("/api/snapshot").texte)

    def test_factures_et_bons_deposes_caches_les_autres_fichiers_servis(self):
        vus = lambda cl: {i.split("/coco/documents/")[1] for i in self.servi(cl, "depotfichier") if "/coco/documents/" in i}
        self.assertEqual(vus(self.cl["collab"]), {"Plan de situation.pdf", "garantie.pdf", "Facture du géomètre.pdf"})
        self.assertEqual(len(vus(self.cl["cdp"])), 8)

    def test_fichier_cache_ni_remplace_ni_supprime(self):
        cl, bon = self.cl["collab"], "Construction/Costcontrol/1/1/coco/payments/bons/bon.pdf"
        avant = self.servi(self.adm, "depotfichier")
        seq = self.adm.get("/api/snapshot?t=depotfichier").json["tables"]["depotfichier"][bon]["s"]
        for b, v in ((0, dict(avant[bon], SHA256="b" * 64)), (seq, dict(avant[bon], SHA256="b" * 64)), (seq, None)):
            r = self.nas.commit(cl, [{"t": "depotfichier", "id": bon, "bseq": b, "val": v}])
            self.assertEqual(r.statut, 403, r.texte)
            self.assertNotIn("seq", r.json)                      # la version du fichier caché n'est pas donnée
        self.assertEqual(self.servi(self.adm, "depotfichier"), avant)

    def test_aucun_bon_depose_dans_les_dossiers_de_paiement(self):
        # il n'en reçoit pas le contenu : il n'y dépose rien non plus (un faux bon paraîtrait venir du bureau) ; une facture d'entreprise
        # remise dans « Documents » reste permise
        dos, cl = "Construction/Costcontrol/1/1/coco/", self.cl["collab"]
        def deposer(client, dossier, nom, ident=None):
            i = ident or dos + dossier + "/" + nom
            return i, self.nas.commit(client, [{"t": "depotfichier", "id": i, "bseq": 0, "val": {
                "ID": i, "PROJECT_ID": 1, "DOSSIER": dos + dossier, "NOM": nom, "EXT": "pdf", "SHA256": "c" * 64}}])
        for dossier in ("payments", "payments/bons", "paymentorder/1", "entrepreneurInvoices/1"):
            i, r = deposer(cl, dossier, "essai.pdf")
            self.assertEqual(r.statut, 403, (dossier, r.texte))
            self.assertNotIn(i, self.servi(self.adm, "depotfichier"))
        self.assertEqual(deposer(cl, "award", "essai.pdf", dos + "payments/essai.pdf")[1].statut, 403)
        self.assertEqual(deposer(cl, "documents", "Facture 77.pdf")[1].statut, 200)
        self.addCleanup(self.nas.commit, self.adm, [{"t": "depotfichier", "id": dos + "documents/Facture 77.pdf", "val": None}])
        self.assertEqual(deposer(self.cl["cdp"], "payments/bons", "Bon fictif.pdf")[1].statut, 200)

    def test_presentation_de_la_liste_comptes_d_entreprise_servie_et_enregistree(self):
        # « comptes » y désigne la liste des entreprises, pas des comptes bancaires
        cl, col = self.cl["collab"], {"paiements": ["numero"], "comptes": ["ent", "contrats"]}
        doc = {"id": 3, "projetId": 1, "comptesMO": [{"iban": IBAN}], "listeColonnes": col, "listePresActive": {"comptes": "Bureau"},
               "listePresentations": {"comptes": [{"nom": "Bureau", "cols": ["ent", "contrats"]}]}}
        self.assertEqual(self.nas.commit(self.adm, [{"t": "costcontrol", "id": 3, "bseq": 0, "val": doc}]).statut, 200)
        recu = self.servi(cl, "costcontrol")["3"]
        self.assertEqual(recu, {k: v for k, v in doc.items() if k != "comptesMO"})
        recu["listeColonnes"]["comptes"] = ["ent", "avenants", "solde"]
        seq = cl.get("/api/snapshot?t=costcontrol").json["tables"]["costcontrol"]["3"]["s"]
        self.assertEqual(self.nas.commit(cl, [{"t": "costcontrol", "id": 3, "bseq": seq, "val": recu}]).statut, 200)
        self.assertEqual(self.servi(self.adm, "costcontrol")["3"], dict(recu, comptesMO=[{"iban": IBAN}]))

    def test_le_reste_du_controle_des_couts_est_servi(self):
        self.assertEqual(self.servi(self.cl["collab"], "costcontrol")["1"],
                         {"id": 1, "projetId": 1, "paiements": [{"id": "p1", "numero": "1", "statut": "enTraitement"}, {"id": "p2", "numero": "2"}],
                          "ordresPaiement": [{"id": "o1", "numero": "1"}]})

    def test_modifier_le_controle_des_couts_garde_les_comptes_caches(self):
        doc = lambda ban, statut: dict({"id": 2, "projetId": 1, "paiements": [dict({"id": "p1", "statut": "a"}, **ban("CH01")),
                                                                             dict({"id": "p2", "statut": statut}, **ban("CH02"))]},
                                       **({"comptesMO": [{"iban": "CH03"}]} if ban("x") else {}))
        avec, sans = (lambda i: {"banque": {"iban": i}}), (lambda i: {})
        self.nas.commit(self.adm, [{"t": "costcontrol", "id": 2, "bseq": 0, "val": doc(avec, "b")}])
        cl = self.cl["collab"]
        seq = cl.get("/api/snapshot?t=costcontrol").json["tables"]["costcontrol"]["2"]["s"]
        # le poste renvoie le document tel qu'il l'a reçu : premier paiement supprimé, le second modifié, un troisième ajouté
        v = doc(sans, "paye")
        v["paiements"] = [v["paiements"][1], {"id": "p3", "statut": "a"}]
        r = self.nas.commit(cl, [{"t": "costcontrol", "id": 2, "bseq": seq, "val": v}])
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(self.servi(self.adm, "costcontrol")["2"],
                         {"id": 2, "projetId": 1, "comptesMO": [{"iban": "CH03"}],
                          "paiements": [{"id": "p2", "statut": "paye", "banque": {"iban": "CH02"}}, {"id": "p3", "statut": "a"}]})


if __name__ == "__main__":
    unittest.main()
