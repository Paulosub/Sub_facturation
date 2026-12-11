# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Données de Facturation partagées (/api/kv) selon le profil.
Spec R4 : données personnelles (RH, absences, IBAN) jamais servies à un profil qui n'a pas le droit."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class _Profils(unittest.TestCase):
    """Base fictive : administrateur, chef de projet et collaborateur activés par code, chacun avec son profil."""

    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = nas.admin_fictif()
        cls.cl = {}
        for p in ("cdp", "collab"):
            cls.cl[p] = nas.compte_actif(cls.adm, p, ip="10.0.0.%d" % (10 + len(cls.cl)))

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def ecrire(self, client, k, valeur):
        return client.post("/api/kv", {"k": k, "v": json.dumps(valeur), "base": 0})

    def cles_lues(self, client):
        r = client.get("/api/kv?since=0")
        self.assertEqual(r.statut, 200, r.texte)
        return set((r.json or {}).get("items") or {})


class DonneesRhDeFacturation(_Profils):
    def test_solde_de_vacances_initial_des_collegues_cache_au_collaborateur(self):
        self.assertEqual(self.ecrire(self.adm, "sa_rap_vacinit", {"c1": {"2026": 12.5}}).statut, 200)
        self.assertNotIn("sa_rap_vacinit", self.cles_lues(self.cl["collab"]))

    def test_heures_par_jour_des_collegues_cachees_au_collaborateur(self):
        self.assertEqual(self.ecrire(self.adm, "sa_rap_hjour", {"c1": 8.5}).statut, 200)
        self.assertNotIn("sa_rap_hjour", self.cles_lues(self.cl["collab"]))


class DonneesRhLuesAvecEquipeTaux(_Profils):
    def test_solde_de_vacances_initial_servi_au_chef_de_projet_avec_equipe_taux(self):
        # règle annoncée : données RH de Facturation lues avec « équipe : taux » (pas seulement par l'administrateur)
        self.nas.donner_droits(self.adm, "cdp", {"equipe": "taux"})
        self.assertEqual(self.ecrire(self.adm, "sa_rap_vacinit", {"c1": {"2026": 12.5}}).statut, 200)
        self.assertIn("sa_rap_vacinit", self.cles_lues(self.cl["cdp"]))


class IbanServiAQuiLitLesFactures(_Profils):
    def test_iban_des_entreprises_servi_au_chef_de_projet_par_defaut(self):
        # chef de projet sans réglage : factures « validation » (lecture comprise) → IBAN des entreprises servis
        self.assertEqual(self.ecrire(self.adm, "sa_banques_ent", {"Entreprise fictive": {"iban": "CH00 0000 0000 0000 0000 0"}}).statut, 200)
        self.assertIn("sa_banques_ent", self.cles_lues(self.cl["cdp"]))


class IbanDesEntreprises(_Profils):
    def test_iban_des_entreprises_cache_avec_contrats_en_lecture_seulement(self):
        # chef de projet réglé : contrats « lecture », factures « aucune », contacts « lecture » (la voie du moteur ne lui sert
        # aucun compte bancaire : il ne lit pas les factures et ne modifie pas les adresses)
        self.nas.donner_droits(self.adm, "cdp", {"contrats": "lecture", "factures": "aucune", "contacts": "lecture"})
        self.assertEqual(self.ecrire(self.adm, "sa_banques_ent", {"Entreprise fictive": {"iban": "CH00 0000 0000 0000 0000 0"}}).statut, 200)
        self.assertNotIn("sa_banques_ent", self.cles_lues(self.cl["cdp"]))


class RefusDeLEcriture(_Profils):
    """Contrat (« POST /api/kv : refus permanent ou ponctuel ») : la coquille lit « permanent » (FAIT le 10.12.2026) ; le serveur réserve
    donc « lecture_seule » aux refus permanents."""

    def test_refus_ponctuel_ne_met_pas_la_donnee_en_lecture_seule(self):
        r = self.ecrire(self.adm, "sa_contrats", [{"id": "CT-ESSAI-1", "nom": "Contrat fictif"}])
        self.assertEqual(r.statut, 200, r.texte)
        ver = (r.json or {}).get("ver")
        double = [{"id": "CT-ESSAI-1", "nom": "Contrat fictif"}, {"id": "CT-ESSAI-1", "nom": "Copie fictive"}]
        r = self.adm.post("/api/kv", {"k": "sa_contrats", "v": json.dumps(double), "base": ver})
        d = r.json or {}
        self.assertEqual((r.statut, d.get("error"), d.get("permanent")), (403, "droits", False), r.texte)
        self.assertIn("identifiant en double", d.get("msg", ""))
        self.assertFalse(d.get("lecture_seule"), r.texte)


class PerimetreDesFactures(unittest.TestCase):
    """Chef de projet aux droits par défaut, membre de la seule affaire 99AAA : ce qu'il écrit (un contrat, le numéro de son affaire) ne lui
    fait jamais lire les contrats, factures et PV d'une autre affaire (R4, R9). Montants et affaires fictifs."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.enregistrement(b, "project", outillage.PROJET_FH)["NUMBER"] = "99AAA"
        outillage.ajouter(b, "project", {"ID": 71002, "NUMBER": "99ZZZ", "TITLE": "Affaire étrangère fictive", "PROJECTSTATECODE": 2})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.71")
        cls.nas.deposer_kv(cls.adm, "sa_contrats", [{"id": "C1", "affaire": "99AAA"}, {"id": "C3", "affaire": "99ZZZ.DT", "hht": 333333.33}])
        cls.nas.deposer_kv(cls.adm, "sa_factures5", [{"id": "F1", "contrat_id": "C1", "_ttc": 10},
                                                     {"id": "F3", "contrat_id": "DISPARU", "_ttc": 55555.55}])
        cls.nas.deposer_kv(cls.adm, "sa_pv_data", {"99ZZZ": {"pvs": [{"id": "P1", "texte": "pv-etranger"}]}})

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def lus(self, cle):
        v = json.loads(self.nas.kv(self.cdp, cle)["v"])
        return sorted(v) if isinstance(v, dict) else [o["id"] for o in v]

    def test_un_contrat_ne_rattache_pas_a_son_affaire_une_facture_qui_lui_etait_cachee(self):
        self.assertEqual(self.lus("sa_factures5"), ["F1"])
        it = self.nas.kv(self.cdp, "sa_contrats")
        leurre = json.loads(it["v"]) + [{"id": "DISPARU", "affaire": "99AAA"}]
        r = self.cdp.post("/api/kv", {"k": "sa_contrats", "v": json.dumps(leurre), "base": it["ver"]})
        self.assertEqual((r.statut, (r.json or {}).get("permanent")), (403, False), r.texte)
        self.assertEqual(self.lus("sa_factures5"), ["F1"])
        # un nouveau contrat de son affaire, lui, est accepté
        neuf = json.loads(it["v"]) + [{"id": "C9", "affaire": "99AAA"}]
        r = self.cdp.post("/api/kv", {"k": "sa_contrats", "v": json.dumps(neuf), "base": it["ver"]})
        self.assertEqual(r.statut, 200, r.texte)

    def renommer(self, client, numero):
        e = client.get("/api/snapshot?t=project").json["tables"]["project"][str(outillage.PROJET_FH)]
        return self.nas.commit(client, [{"t": "project", "id": outillage.PROJET_FH, "bseq": e["s"], "val": dict(e["v"], NUMBER=numero)}])

    def test_renommer_son_affaire_ne_lui_donne_pas_les_donnees_d_une_autre(self):
        self.addCleanup(self.renommer, self.adm, "99AAA")
        for numero in ("99ZZZ", "99zzz", "99ZZZ.DT"):
            r = self.renommer(self.cdp, numero)
            self.assertEqual(r.statut, 403, (numero, r.texte))
            self.assertNotIn("C3", self.lus("sa_contrats"))
            self.assertEqual(self.lus("sa_pv_data"), [])
        r = self.renommer(self.cdp, "99AAA.1")            # numéro que personne d'autre n'emploie : accepté
        self.assertEqual(r.statut, 200, r.texte)


class FacturesSansContrat(unittest.TestCase):
    """Facture sans contrat (honoraire non ordinaire) : à l'affaire de son code (« cl_affaire », sinon celui de son numéro), comme dans la page
    du projet ▸ Factures. Le chef de projet de l'affaire la lit et en crée ; jamais celles d'une autre affaire."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")                                        # « 88ESS », dont il est membre
        outillage.ajouter(b, "project", {"ID": 71004, "NUMBER": "99ZZZ", "TITLE": "Affaire étrangère fictive", "PROJECTSTATECODE": 2})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.73")
        cls.nas.deposer_kv(cls.adm, "sa_factures5", [
            {"id": "F1", "sansContrat": True, "cl_affaire": "88ESS", "num": "FA26.01_88ESS.AC01"},
            {"id": "F2", "contrat_id": "", "num": "FA26.02_88ESS.AC02"},
            {"id": "F3", "sansContrat": True, "cl_affaire": "99ZZZ", "num": "FA26.03_99ZZZ.AC01"},
            {"id": "F4", "contrat_id": "DISPARU", "cl_affaire": "88ESS", "num": "FA26.04_88ESS.AC03"}])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def lues(self):
        return [o["id"] for o in json.loads(self.nas.kv(self.cdp, "sa_factures5")["v"])]

    def creer(self, **facture):
        it = self.nas.kv(self.cdp, "sa_factures5")
        return self.cdp.post("/api/kv", {"k": "sa_factures5", "v": json.dumps(json.loads(it["v"]) + [facture]), "base": it["ver"]})

    def test_lit_celles_de_son_affaire_et_en_cree(self):
        self.assertEqual(self.lues(), ["F1", "F2"])
        r = self.creer(id="F9", sansContrat=True, cl_affaire="88ESS", num="FA26.09_88ESS.AC04")
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(self.lues(), ["F1", "F2", "F9"])

    def test_n_en_cree_pas_sur_une_autre_affaire(self):
        self.assertEqual(self.creer(id="F8", sansContrat=True, cl_affaire="99ZZZ", num="FA26.08_88ESS.AC05").statut, 403)

    def test_renommer_son_affaire_ne_donne_pas_celles_d_une_autre(self):
        e = self.adm.get("/api/snapshot?t=project").json["tables"]["project"]
        self.nas.commit(self.adm, [{"t": "project", "id": 71004, "val": dict(e["71004"]["v"], NUMBER="99YYY")}])   # le code n'est plus qu'à la facture
        p = e[str(outillage.PROJET_FH)]
        r = self.nas.commit(self.cdp, [{"t": "project", "id": outillage.PROJET_FH, "bseq": p["s"], "val": dict(p["v"], NUMBER="99ZZZ")}])
        self.assertEqual(r.statut, 403, r.texte)


class MarqueDeValidation(unittest.TestCase):
    """« À valider », « refusé », « validé » : marque posée par le serveur (contrat d'activation) ; elle survit à une restauration par
    l'administrateur, et une décision ne vaut que pour ce que la personne a lu."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=outillage.base_feuille("cdp")).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.75")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def setUp(self):
        self.nas.deposer_kv(self.adm, "sa_contrats", [])

    def contrats(self):
        return json.loads(self.nas.kv(self.adm, "sa_contrats")["v"])

    def decider(self, **corps):
        return self.adm.post("/api/valider", dict({"k": "sa_contrats", "id": "C1", "decision": "valide"}, **corps))

    def test_restauration_par_l_administrateur_garde_la_marque(self):
        self.nas.deposer_kv(self.cdp, "sa_contrats", [{"id": "C1", "affaire": "88ESS"}, {"id": "C2", "affaire": "88ESS"}])
        self.assertEqual(self.adm.post("/api/valider", {"k": "sa_contrats", "id": "C2", "decision": "refuse", "motif": "à revoir"}).statut, 200)
        copie = self.contrats()
        self.assertEqual([c["_validation"]["etat"] for c in copie], ["a_valider", "refuse"])
        self.nas.deposer_kv(self.adm, "sa_contrats", [])
        self.nas.deposer_kv(self.adm, "sa_contrats", copie + [{"id": "C3", "affaire": "88ESS", "_validation": {"etat": "autre"}}])
        self.assertEqual(self.contrats(), copie + [{"id": "C3", "affaire": "88ESS"}])

    def test_decision_sur_un_contrat_modifie_depuis_l_affichage_refusee(self):
        self.nas.deposer_kv(self.cdp, "sa_contrats", [{"id": "C1", "affaire": "88ESS", "hht": 1000}])
        lu = self.contrats()[0]["_validation"]["le"]                            # ce que l'écran « À valider » de l'administrateur montre
        outillage.attendre(lambda: datetime.datetime.now().isoformat(timespec="seconds") > lu, 5)
        self.nas.deposer_kv(self.cdp, "sa_contrats", [{"id": "C1", "affaire": "88ESS", "hht": 2000}])
        r = self.decider(le=lu)
        self.assertEqual((r.statut, r.json.get("error")), (409, "change"), r.texte)
        self.assertEqual(self.contrats()[0]["_validation"]["etat"], "a_valider")
        self.assertEqual(self.decider(le=self.contrats()[0]["_validation"]["le"]).statut, 200)
        self.assertEqual(self.contrats()[0]["_validation"]["etat"], "valide")
        self.assertEqual(self.decider(le=self.contrats()[0]["_validation"]["le"], decision="refuse").statut, 409)   # déjà décidé

    def test_l_ajout_d_un_collegue_n_est_pas_pris_pour_une_suppression(self):
        # conflit (409) : la page réunit les deux listes et renvoie ; avant, 403 « suppression réservée », et la modification était annulée
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "C1", "affaire": "88ESS"}])
        lu = self.nas.kv(self.cdp, "sa_contrats")["ver"]
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "C1", "affaire": "88ESS"}, {"id": "C2", "affaire": "88ESS"}])
        envoi = lambda base: self.cdp.post("/api/kv", {"k": "sa_contrats", "v": json.dumps([{"id": "C1", "affaire": "88ESS", "hht": 5}]), "base": base})
        r = envoi(lu)
        self.assertEqual((r.statut, [c["id"] for c in json.loads(((r.json or {}).get("conflit") or {}).get("v") or "[]")]), (409, ["C1", "C2"]), r.texte)
        self.assertEqual(envoi(r.json["conflit"]["ver"]).statut, 403)                               # à jour : c'est bien une suppression


class FactureEchueMarqueeImpayee(unittest.TestCase):
    """La liste des factures passe d'elle-même à « Impayée » toute facture échue non payée, puis enregistre : ce n'est pas une modification du
    chef de projet (niveau « validation »), donc pas de nouvelle validation à demander, et le PDF d'une facture émise reste disponible."""
    ECHUE = {"id": "F1", "contrat_id": "C1", "statut": "Envoyée", "ech": "2026-01-31", "_ttc": 540.5}

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=outillage.base_feuille("cdp")).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.74")
        cls.nas.deposer_kv(cls.adm, "sa_contrats", [{"id": "C1", "affaire": "88ESS"}])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def apres(self, facture, **champs):
        """Facture en base après enregistrement par le chef de projet de la même facture, champs changés."""
        self.nas.deposer_kv(self.adm, "sa_factures5", [facture])
        self.nas.deposer_kv(self.cdp, "sa_factures5", [dict(facture, **champs)])
        return json.loads(self.nas.kv(self.adm, "sa_factures5")["v"])[0]

    def test_marquage_automatique_enregistre_sans_demande_de_validation(self):
        self.assertEqual(self.apres(self.ECHUE, statut="Impayée"), dict(self.ECHUE, statut="Impayée"))

    def test_toute_autre_modification_reste_a_valider(self):
        for facture, champs in ((self.ECHUE, {"statut": "Impayée", "_ttc": 999}),                         # montant changé en même temps
                                (dict(self.ECHUE, ech="2099-01-31"), {"statut": "Impayée"}),              # pas échue
                                (dict(self.ECHUE, statut="Annulée"), {"statut": "Impayée"}),              # facture annulée remise en cours
                                (self.ECHUE, {"statut": "Payée"})):
            self.assertEqual((self.apres(facture, **champs).get("_validation") or {}).get("etat"), "a_valider", champs)


class PerimetreAvecCreationDeProjets(unittest.TestCase):
    """Chef de projet réglé « projets visibles : les siens » et « projets modifiables : tous, et création de projets » : il crée des affaires,
    mais n'entre pas de lui-même dans une affaire qu'il ne voit pas, ni directement, ni par une affaire de même numéro (R4, R9)."""
    AUTRE, MOI = 71003, outillage.PERS_FH

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "project", {"ID": cls.AUTRE, "NUMBER": "99AUT", "TITLE": "Affaire étrangère fictive", "PROJECTSTATECODE": 2})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.72")
        cls.nas.donner_droits(cls.adm, "cdp", {"projets_modifier": "tous"})
        cls.nas.deposer_kv(cls.adm, "sa_contrats", [{"id": "C7", "affaire": "99AUT", "hht": 333333.33}, {"id": "C8", "affaire": "99LIB"}])

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def ecrire(self, *ops):
        return self.nas.commit(self.cdp, [{"t": t, "id": v["ID"], "bseq": 0, "val": v} for t, v in ops])

    def projet(self, ident, numero):
        return "project", {"ID": ident, "NUMBER": numero, "TITLE": "Nouvelle affaire fictive", "PROJECTSTATECODE": 2}

    def equipe(self, ident, projet):
        return "projectmember", {"ID": ident, "PROJECT_ID": projet, "TEAMROLECODE": 12, "RESPCONTACT_ID": self.MOI, "CONTACT_ID": self.MOI}

    def contrats_lus(self):
        return json.loads(self.nas.kv(self.cdp, "sa_contrats")["v"])

    def test_n_entre_pas_dans_l_equipe_d_une_affaire_cachee(self):
        self.assertEqual(self.ecrire(self.equipe(601, self.AUTRE)).statut, 403)
        self.assertEqual(self.contrats_lus(), [])

    def test_affaire_au_numero_d_une_affaire_cachee_refusee(self):
        for n, numero in enumerate(("99AUT", "99aut", "99LIB")):     # d'une affaire cachée, ou d'un contrat caché
            for ops in ((self.projet(71010 + n, numero),), (self.projet(71020 + n, numero), self.equipe(610 + n, 71020 + n))):
                r = self.ecrire(*ops)
                self.assertEqual(r.statut, 403, (numero, len(ops), r.texte))
        self.assertEqual(self.contrats_lus(), [])

    def test_cree_une_affaire_et_son_equipe(self):
        r = self.ecrire(self.projet(71030, "99NEU"), self.equipe(620, 71030))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertIn("71030", self.cdp.get("/api/snapshot?t=project").json["tables"]["project"])
        self.assertEqual(self.ecrire(("projectphase", {"ID": 630, "PROJECT_ID": 71030, "NUMBER": 3})).statut, 200)


if __name__ == "__main__":
    unittest.main()
