# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Affaire attribuée à une personne, ou retirée, pendant que son app est ouverte :
les relevés de sa page (/api/changes, /api/kv) lui apportent toute l'affaire, ou la lui retirent, sans rechargement ; et ce que sa page n'a pas
encore reçu n'est jamais pris pour une suppression."""
import json, os, sys, threading, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import PROJET_FH, PERS_FH, COLLEGUE_FH

AUTRE = 9703                                         # « 99TST » : affaire existante, où la personne n'est pas
CONTENU = {"project": {"9703"}, "projectphase": {"9721", "9722"}, "projectsubphase": {"9723"}, "timelog": {"9811"}, "projectnote": {"9731"}}


def base(compte):
    b = outillage.base_feuille(compte)
    outillage.ajouter(b, "project", {"ID": AUTRE, "NUMBER": "99TST", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
    outillage.ajouter(b, "projectphase", *({"ID": i, "PROJECT_ID": AUTRE, "NAMEFR": "Phase fictive"} for i in (9721, 9722)))
    outillage.ajouter(b, "projectsubphase", {"ID": 9723, "PROJECTPHASE_ID": 9721, "NAMEFR": "Phase partielle fictive"})
    outillage.ajouter(b, "projectnote", {"ID": 9731, "PROJECT_ID": AUTRE, "TITLE": "Note fictive"})
    return outillage.inscription(b, 9811, STAFF_ID=COLLEGUE_FH, PROJECT_ID=AUTRE)


class Page:
    """La page ouverte d'une personne, vue du serveur : ce qu'elle a reçu, version par version (mêmes règles que DSB._ingest et sgKvReleve)."""
    def __init__(self, client):
        self.cl, self.T, self.V, self.seq, self.kvseq, self.kv = client, {}, {}, 0, 0, {}
        d = client.get("/api/snapshot").json
        self.suivies = set(d["tables"])                                                             # la page ignore une collection qu'elle n'a pas chargée
        self._recevoir(d)
        self.relever()

    def _recevoir(self, d):
        for t, e in d["tables"].items():
            for i, x in (e if t in self.suivies else {}).items():
                if self.V.get((t, i), -1) <= x["s"]:
                    self.V[(t, i)] = x["s"]
                    T = self.T.setdefault(t, {})
                    T.pop(i, None) if x["v"] is None else T.update({i: x["v"]})
        self.seq = max(self.seq, d["seq"])

    def relever(self):
        self._recevoir(self.cl.get("/api/changes?since=%d" % self.seq).json)
        d = self.cl.get("/api/kv?since=%d" % self.kvseq).json
        for k, it in d["items"].items():
            if it["ver"] >= self.kv.get(k, {"ver": -1})["ver"]:
                self.kv[k] = {"ver": it["ver"], "v": json.loads(it["v"])}
        self.kvseq = max(self.kvseq, d["seq"])

    def enregistrer(self, k, v):
        return self.cl.post("/api/kv", {"k": k, "v": json.dumps(v), "base": self.kv[k]["ver"] if k in self.kv else None})

    def contenu(self, *tables):
        return {t: set(self.T.get(t) or {}) & ids for t, ids in CONTENU.items() if t in (tables or CONTENU)}


class _Perimetre(unittest.TestCase):
    COMPTE, DROITS, BASE = "cdp", {}, None

    def setUp(self):
        self.nas = outillage.ServeurNAS(base=self.BASE or base(self.COMPTE)).demarrer()
        self.addCleanup(self.nas.arreter)
        self.adm = self.nas.admin_fictif()
        if self.DROITS:
            self.nas.donner_droits(self.adm, self.COMPTE, self.DROITS)
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "c-ess", "affaire": "88ESS", "hht": 1}, {"id": "c-tst", "affaire": "99TST", "hht": 2}])
        self.nas.deposer_kv(self.adm, "sa_pv_data", {"88ESS": {"pvs": [{"id": "a", "statut": "annotation"}]},
                                                     "99TST": {"pvs": [{"id": "b", "statut": "definitif"}]}})
        self.page = Page(self.nas.compte_actif(self.adm, self.COMPTE, ip="10.0.0.61"))

    def equipe(self, dedans, projet=AUTRE):
        """Liste des affaires ▸ Éditer le projet ▸ Collaborateurs : la personne est cochée, ou décochée"""
        i = next((i for i, e in self.nas.table(self.adm, "projectmember").items() if e["v"]["PROJECT_ID"] == projet), "9913")
        e = self.nas.table(self.adm, "projectmember").get(i) or {}
        v = {"ID": int(i), "PROJECT_ID": projet, "TEAMROLECODE": 12, "RESPCONTACT_ID": PERS_FH, "CONTACT_ID": PERS_FH}
        r = self.nas.commit(self.adm, [{"t": "projectmember", "id": i, "bseq": e.get("s") or 0, "val": v if dedans else None}])
        self.assertEqual(r.statut, 200, r.texte)

    def rien(self):
        return {t: set() for t in CONTENU}

    def affaires_kv(self):
        return ({x["affaire"] for x in self.page.kv.get("sa_contrats", {"v": []})["v"]}, set(self.page.kv["sa_pv_data"]["v"]))


class AffaireAttribuee(_Perimetre):
    def test_toute_l_affaire_arrive_puis_repart(self):
        self.assertEqual((self.page.contenu(), self.affaires_kv()), (self.rien(), ({"88ESS"}, {"88ESS"})))
        for _ in range(2):                                                                          # attribuée, retirée, attribuée de nouveau…
            self.equipe(True)
            self.page.relever()
            self.assertEqual((self.page.contenu(), self.affaires_kv()), (CONTENU, ({"88ESS", "99TST"}, {"88ESS", "99TST"})))
            self.equipe(False)
            self.page.relever()
            self.assertEqual((self.page.contenu(), self.affaires_kv()), (self.rien(), ({"88ESS"}, {"88ESS"})))
            self.assertNotIn("9913", self.page.T["projectmember"])                                  # sa propre ligne d'équipe aussi
        self.assertIn(str(PROJET_FH), self.page.T["project"])

    def test_fiche_modifiee_puis_affaire_retiree_avant_le_releve(self):
        self.equipe(True)
        self.page.relever()
        e = self.nas.table(self.adm, "projectnote")["9731"]
        self.assertEqual(self.nas.commit(self.adm, [{"t": "projectnote", "id": 9731, "bseq": e["s"], "val": dict(e["v"], TITLE="Changée")}]).statut, 200)
        self.equipe(False)
        self.page.relever()
        self.assertEqual(self.page.contenu(), self.rien())

    def test_releve_pendant_l_enregistrement(self):
        # l'administrateur attribue l'affaire dans un long envoi : ce qui est écrit après la lecture du profil vient au relevé suivant
        ops = [{"t": "publicholiday", "id": 20000 + n, "bseq": 0, "val": {"ID": 20000 + n, "NAMEFR": "Férié fictif"}} for n in range(5000)]
        ops.append({"t": "projectmember", "id": 9913, "bseq": 0, "val": {"ID": 9913, "PROJECT_ID": AUTRE, "TEAMROLECODE": 12, "RESPCONTACT_ID": PERS_FH}})
        envoi = threading.Thread(target=self.nas.commit, args=(self.adm, ops))
        envoi.start()
        while envoi.is_alive():
            self.page.relever()
        self.page.relever()
        self.assertEqual(self.page.contenu(), CONTENU)

    def test_meme_apres_un_redemarrage_du_serveur(self):
        self.equipe(True)
        self.nas.redemarrer()
        self.page.relever()
        self.assertEqual((self.page.contenu(), self.affaires_kv()), (CONTENU, ({"88ESS", "99TST"}, {"88ESS", "99TST"})))


class AffaireAttribueeAUnCollaborateur(_Perimetre):
    COMPTE = "collab"

    def test_toute_l_affaire_arrive_et_seules_ses_heures_restent(self):
        self.equipe(True)
        self.page.relever()
        self.assertEqual(self.page.contenu(), dict(CONTENU, timelog=set()))                         # jamais les heures d'une collègue
        sienne = dict(self.page.T["timelog"][str(outillage.HEURE_FH)], ID=9812, PROJECT_ID=AUTRE)
        self.assertEqual(self.nas.commit(self.page.cl, [{"t": "timelog", "id": 9812, "bseq": 0, "val": sienne}]).statut, 200)
        self.page.relever()
        self.equipe(False)
        self.page.relever()
        self.assertEqual(self.page.contenu("project", "projectphase", "projectnote"),               # de quoi lire et corriger ses heures, rien d'autre
                         {"project": {"9703"}, "projectphase": {"9721", "9722"}, "projectnote": set()})
        self.assertIn("9812", self.page.T["timelog"])


class PremiereAffaire(_Perimetre):
    """Personne qui n'a encore aucune affaire, ni heures : sa page s'est ouverte sans aucune donnée d'affaire."""
    COMPTE = "collab"

    def setUp(self):
        b = base(self.COMPTE)
        for t in ("projectmember", "timelog"):
            b["tables"][t] = {i: e for i, e in b["tables"][t].items() if e["v"]["PROJECT_ID"] == AUTRE}
        outillage.ajouter(b, "projectmember", {"ID": 9914, "PROJECT_ID": PROJET_FH, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9552, "CONTACT_ID": 9552})
        self.BASE = b
        super().setUp()

    def test_elle_arrive_en_entier(self):
        self.assertEqual(self.page.T.get("project") or {}, {})
        self.equipe(True)
        self.page.relever()
        self.assertEqual(self.page.contenu(), dict(CONTENU, timelog=set()))


class EnregistreAvantDAvoirRecu(_Perimetre):
    """La page enregistre avant le relevé qui lui apporte l'affaire attribuée : conflit (elle réunit et renvoie), jamais une suppression."""
    DROITS = {"contrats": "edition"}

    def conflit(self, k, v):
        r = self.page.enregistrer(k, v)
        self.assertEqual(r.statut, 409, r.texte)
        c = r.json["conflit"]
        self.page.kv[k] = {"ver": c["ver"], "v": json.loads(c["v"])}
        return self.page.kv[k]["v"]

    def test_pv_de_l_affaire_attribuee_gardes(self):
        self.equipe(True)
        siens = {"88ESS": {"pvs": [{"id": "a", "statut": "annotation"}, {"id": "c", "statut": "annotation"}]}}
        reunis = dict(self.conflit("sa_pv_data", siens), **siens)
        self.assertEqual(set(reunis), {"88ESS", "99TST"})
        self.assertEqual(self.page.enregistrer("sa_pv_data", reunis).statut, 200)
        lus = json.loads(self.nas.kv(self.adm, "sa_pv_data")["v"])
        self.assertEqual({a: [p["id"] for p in x["pvs"]] for a, x in lus.items()}, {"88ESS": ["a", "c"], "99TST": ["b"]})

    def test_contrat_de_l_affaire_attribuee_garde(self):
        self.equipe(True)
        self.assertEqual({x["id"] for x in self.conflit("sa_contrats", [{"id": "c-ess", "affaire": "88ESS", "hht": 5}])}, {"c-ess", "c-tst"})
        self.assertEqual(len(json.loads(self.nas.kv(self.adm, "sa_contrats")["v"])), 2)

    def test_page_qui_n_a_jamais_recu_la_donnee(self):
        self.page.kv.pop("sa_pv_data")                                                              # elle n'existait pas à l'ouverture
        self.assertEqual(set(self.conflit("sa_pv_data", {})), {"88ESS"})

    def test_affaire_retiree_entre_temps(self):
        self.equipe(True)
        self.page.relever()
        self.equipe(False)
        v = self.page.kv["sa_pv_data"]["v"]
        v["88ESS"]["pvs"].append({"id": "c", "statut": "annotation"})
        self.assertEqual(set(self.conflit("sa_pv_data", v)), {"88ESS"})

    def test_les_autres_postes_ne_sont_pas_deranges(self):
        autre = Page(self.adm)
        self.equipe(True)
        self.page.relever()
        self.assertEqual(autre.enregistrer("sa_contrats", autre.kv["sa_contrats"]["v"]).statut, 200)
        self.assertEqual(self.conflit("sa_contrats", self.page.kv["sa_contrats"]["v"])[0]["id"], "c-ess")       # un autre poste a enregistré
        self.assertEqual(self.page.enregistrer("sa_contrats", self.page.kv["sa_contrats"]["v"]).statut, 200)


class RattachementChange(_Perimetre):
    """Contrat, facture ou PV qui passe à une affaire visible sans changer lui-même : contrat relié à l'affaire, numéro de l'affaire changé, affaire
    du contrat d'une facture changée."""
    DROITS = {"contrats": "edition", "factures": "edition"}

    def setUp(self):
        super().setUp()
        self.nas.deposer_kv(self.adm, "sa_factures5", [{"id": "f-tst", "num": "FA1", "contrat_id": "c-tst"}])
        self.page.relever()

    def recoit(self, cle, ident):
        """avant le relevé : conflit ; après : reçu"""
        self.assertEqual(self.page.enregistrer(cle, self.page.kv[cle]["v"]).statut, 409)
        self.page.relever()
        v = self.page.kv[cle]["v"]
        self.assertIn(ident, [x["id"] for x in v] if isinstance(v, list) else v)

    def test_contrat_relie_a_l_affaire(self):
        self.nas.deposer_kv(self.adm, "sg3_liens", {"c-tst": PROJET_FH})
        self.recoit("sa_contrats", "c-tst")

    def test_numero_de_l_affaire_change(self):
        for i, n in ((AUTRE, "77ABC"), (PROJET_FH, "99TST")):
            e = self.nas.table(self.adm, "project")[str(i)]
            self.assertEqual(self.nas.commit(self.adm, [{"t": "project", "id": i, "bseq": e["s"], "val": dict(e["v"], NUMBER=n)}]).statut, 200)
        self.recoit("sa_pv_data", "99TST")

    def test_affaire_du_contrat_d_une_facture_changee(self):
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "c-ess", "affaire": "88ESS", "hht": 1}, {"id": "c-tst", "affaire": "88ESS", "hht": 2}])
        self.recoit("sa_factures5", "f-tst")


class ContratRetireOuAjoute(_Perimetre):
    """Une facture suit l'affaire de son contrat : contrat supprimé, elle n'est plus à personne ; contrat arrivé après elle, elle y revient. La page
    ouverte suit, et la facture suivante s'enregistre sans rechargement."""
    DROITS = {"contrats": "edition", "factures": "edition"}
    VIEUX, AUTRE_CONTRAT = {"id": "c-vieux", "affaire": "88ESS", "hht": 1}, {"id": "c-ess", "affaire": "88ESS", "hht": 2}
    F_VIEUX, F_ESS = {"id": "f-vieux", "num": "FA26.01", "contrat_id": "c-vieux"}, {"id": "f-ess", "num": "FA26.02", "contrat_id": "c-ess"}

    def ouvrir(self, contrats, recues):
        self.nas.deposer_kv(self.adm, "sa_contrats", contrats)
        self.nas.deposer_kv(self.adm, "sa_factures5", [self.F_VIEUX, self.F_ESS])
        self.page.relever()
        self.assertEqual(self.factures(), recues)

    def factures(self):
        return [x["id"] for x in self.page.kv["sa_factures5"]["v"]]

    def test_contrat_supprime_la_facture_suivante_s_enregistre(self):
        self.ouvrir([self.VIEUX, self.AUTRE_CONTRAT], ["f-vieux", "f-ess"])
        self.nas.deposer_kv(self.adm, "sa_contrats", [self.AUTRE_CONTRAT])
        self.assertEqual(self.page.enregistrer("sa_factures5", self.page.kv["sa_factures5"]["v"]).statut, 409)      # avant le relevé : sa page réunit
        self.page.relever()
        self.assertEqual(self.factures(), ["f-ess"])
        neuve = {"id": "f-neuve", "num": "FA26.03", "contrat_id": "c-ess"}
        r = self.page.enregistrer("sa_factures5", self.page.kv["sa_factures5"]["v"] + [neuve])
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual({x["id"] for x in json.loads(self.nas.kv(self.adm, "sa_factures5")["v"])}, {"f-vieux", "f-ess", "f-neuve"})

    def test_contrat_arrive_apres_sa_facture(self):
        self.ouvrir([self.AUTRE_CONTRAT], ["f-ess"])
        self.nas.deposer_kv(self.adm, "sa_contrats", [self.VIEUX, self.AUTRE_CONTRAT])
        self.page.relever()
        self.assertEqual(self.factures(), ["f-vieux", "f-ess"])

    def test_contrat_sans_facture_ajoute_puis_retire_ne_derange_personne(self):
        self.ouvrir([self.VIEUX, self.AUTRE_CONTRAT], ["f-vieux", "f-ess"])
        for contrats in ([self.VIEUX, self.AUTRE_CONTRAT, {"id": "c-neuf", "affaire": "88ESS", "hht": 3}], [self.VIEUX, self.AUTRE_CONTRAT]):
            self.nas.deposer_kv(self.adm, "sa_contrats", contrats)
            r = self.page.enregistrer("sa_factures5", self.page.kv["sa_factures5"]["v"])
            self.assertEqual(r.statut, 200, r.texte)
            self.page.kv["sa_factures5"]["ver"] = r.json["ver"]


class FicheDevenueCachee(_Perimetre):
    """La liste des affaires de la personne ne change pas, mais une fiche qu'elle a reçue n'est plus pour elle (ou l'inverse) : après le relevé suivant, sa
    page montre la même chose qu'une page rechargée."""
    HEURE = str(outillage.HEURE_COLLEGUE_FH)

    def setUp(self):
        b = outillage.base_controleur() if self.COMPTE == "cdp" else outillage.base_feuille(self.COMPTE)
        self.BASE = outillage.ajouter(b, "project", {"ID": AUTRE, "NUMBER": "99TST", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
        self.preparer(b)
        super().setUp()

    def preparer(self, b):
        """fiches propres à une sous-classe"""

    def changer(self, table, ident, **champs):
        """l'administrateur modifie la fiche (champs), ou la supprime (aucun champ)"""
        e = self.nas.table(self.adm, table)[str(ident)]
        r = self.nas.commit(self.adm, [{"t": table, "id": ident, "bseq": e["s"], "val": dict(e["v"], **champs) if champs else None}])
        self.assertEqual(r.statut, 200, r.texte)

    def a_jour(self, *tables):
        """relevé : identifiants de ces collections que la page a alors, après avoir vérifié qu'une page rechargée montre la même chose"""
        self.page.relever()
        rempli = lambda P: {t: e for t, e in P.T.items() if e}
        self.assertEqual(rempli(self.page), rempli(Page(self.page.cl)))
        return [set(self.page.T.get(t) or {}) for t in tables]


class InscriptionPasseeAUneAutreAffaire(FicheDevenueCachee):
    def test_elle_est_retiree_puis_revient(self):
        self.assertIn(self.HEURE, self.page.T["timelog"])
        self.changer("timelog", self.HEURE, PROJECT_ID=AUTRE)
        self.assertNotIn(self.HEURE, self.a_jour("timelog")[0])
        self.changer("timelog", self.HEURE, PROJECT_ID=PROJET_FH)
        self.assertIn(self.HEURE, self.a_jour("timelog")[0])

    def test_meme_modifiee_encore_supprimee_ou_serveur_redemarre_avant_le_releve(self):
        self.changer("timelog", self.HEURE, PROJECT_ID=AUTRE)
        self.changer("timelog", self.HEURE, DESCRIPTION="autre texte")
        self.nas.redemarrer()
        self.assertNotIn(self.HEURE, self.a_jour("timelog")[0])
        self.changer("timelog", self.HEURE, PROJECT_ID=PROJET_FH)
        self.page.relever()
        self.changer("timelog", self.HEURE, PROJECT_ID=AUTRE)
        self.changer("timelog", self.HEURE)
        self.assertNotIn(self.HEURE, self.a_jour("timelog")[0])

    def test_rien_n_est_dit_d_une_fiche_jamais_servie(self):
        self.changer("timelog", self.HEURE, PROJECT_ID=AUTRE)
        self.page.relever()
        self.changer("timelog", self.HEURE, DESCRIPTION="texte changé dans l'affaire cachée")
        self.assertEqual(self.page.cl.get("/api/changes?since=%d" % self.page.seq).json["tables"], {})


class FichesDesCollegues(FicheDevenueCachee):
    """Ce qui décide de la lecture est ailleurs que dans la fiche : adresse privée notée dans la fiche de la personne, case « interne » de l'affaire,
    compte relié à une fiche de collaborateur."""
    CONTACT, ABSENCE, AUTRE_FICHE = 9561, 9805, 9504

    def preparer(self, b):
        outillage.ajouter(b, "contact", {"ID": self.CONTACT, "NAME1": "Adresse fictive", "STREET": "Chemin fictif 1", "PHONE1": "000 000 00 00"})
        outillage.ajouter(b, "projectcost", {"ID": 9821, "PROJECT_ID": PROJET_FH, "STAFF_ID": COLLEGUE_FH, "AMOUNT": 1})
        outillage.ajouter(b, "staff", {"ID": self.AUTRE_FICHE, "INITIALS": "EF2", "ISACTIVE": 1, "REMARK": "Remarque fictive"})
        outillage.inscription(b, self.ABSENCE, STAFF_ID=self.AUTRE_FICHE, PROJECT_ID=None)          # sans affaire : à la personne seulement
        outillage.ajouter(b, "stafftargettime", {"ID": 9831, "STAFF_ID": self.AUTRE_FICHE, "YEAR": 2026, "TARGETTIMEREDUCTION": 5})

    def test_adresse_devenue_celle_d_une_collegue(self):
        self.assertIn(str(self.CONTACT), self.page.T["contact"])
        self.changer("staff", COLLEGUE_FH, HOMECONTACT_ID=self.CONTACT)
        self.assertNotIn(str(self.CONTACT), self.a_jour("contact")[0])
        self.changer("staff", COLLEGUE_FH, HOMECONTACT_ID=None, PERSON_ID=self.CONTACT)             # contact de la personne : son nom seulement
        self.assertIn(str(self.CONTACT), self.a_jour("contact")[0])
        self.assertNotIn("PHONE1", self.page.T["contact"][str(self.CONTACT)])
        self.changer("staff", COLLEGUE_FH, PERSON_ID=None)
        self.a_jour()
        self.assertIn("PHONE1", self.page.T["contact"][str(self.CONTACT)])

    def test_affaire_devenue_interne(self):
        self.assertTrue(self.HEURE in self.page.T["timelog"] and "9821" in self.page.T["projectcost"])
        self.changer("project", PROJET_FH, ISINTERNAL=1)
        self.nas.redemarrer()
        heures, frais = self.a_jour("timelog", "projectcost")
        self.assertEqual((heures, frais), ({str(outillage.HEURE_FH)}, set()))
        self.changer("project", PROJET_FH, ISINTERNAL=0)
        self.assertTrue(self.HEURE in self.a_jour("timelog")[0])

    def test_compte_relie_a_une_fiche_de_collaborateur(self):
        cdp = outillage.COMPTES_FICTIFS["cdp"]["ID"]
        lien = {"t": "appuser_staff", "id": "%s_%s" % (cdp, self.AUTRE_FICHE), "val": {"APPUSER_ID": cdp, "STAFFS_ID": self.AUTRE_FICHE}}
        self.assertEqual(self.nas.commit(self.adm, [lien]).statut, 200)
        self.assertIn(str(self.ABSENCE), self.a_jour("timelog")[0])
        self.assertEqual((self.page.T["staff"][str(self.AUTRE_FICHE)].get("REMARK"), self.page.T["stafftargettime"]["9831"].get("TARGETTIMEREDUCTION")),
                         ("Remarque fictive", 5))
        self.assertEqual(self.nas.commit(self.adm, [dict(lien, val=None)]).statut, 200)
        self.assertNotIn(str(self.ABSENCE), self.a_jour("timelog")[0])

    def test_les_donnees_de_facturation_ne_sont_pas_redonnees(self):
        self.changer("staff", COLLEGUE_FH, HOMECONTACT_ID=self.CONTACT)
        self.assertEqual(self.page.cl.get("/api/kv?since=%d" % self.page.kvseq).json["items"], {})  # ses affaires n'ont pas changé


class CompteRelieApresLOuverture(FicheDevenueCachee):
    """Collaborateur dont le compte n'est encore relié à aucune fiche : sa page s'est ouverte sans heures dues ni affaire."""
    COMPTE = "collab"

    def preparer(self, b):
        self.lien = next(iter(b["tables"].pop("appuser_staff").values()))["v"]
        outillage.ajouter(b, "stafftargettime", {"ID": 9831, "STAFF_ID": outillage.STAFF_FH, "YEAR": 2026})

    def test_son_affaire_ses_heures_et_ses_heures_dues_arrivent(self):
        self.assertFalse(self.page.T.get("timelog") or self.page.T.get("stafftargettime"))
        self.assertEqual(self.nas.commit(self.adm, [{"t": "appuser_staff", "id": self.lien["ID"], "bseq": 0, "val": self.lien}]).statut, 200)
        self.assertEqual(self.a_jour("project", "timelog", "stafftargettime"), [{str(PROJET_FH)}, {str(outillage.HEURE_FH)}, {"9831"}])


class FichierClasseParmiLesFactures(FicheDevenueCachee):
    COMPTE = "collab"
    FICHIER = "Construction/Costcontrol/%d/9751/coco/documents/essai.pdf" % PROJET_FH

    def preparer(self, b):
        outillage.ajouter(b, "depotfichier", {"ID": self.FICHIER, "PROJECT_ID": PROJET_FH, "DOSSIER": self.FICHIER.rpartition("/")[0], "NOM": "essai.pdf"})

    def test_il_quitte_la_liste_du_collaborateur(self):
        self.assertIn(self.FICHIER, self.page.T["depotfichier"])
        self.changer("depotfichier", self.FICHIER, TYPE_DOC="Factures d'entreprise")
        self.assertEqual(self.a_jour("depotfichier"), [set()])


if __name__ == "__main__":
    unittest.main()
