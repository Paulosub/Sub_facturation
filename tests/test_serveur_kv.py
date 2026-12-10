# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Données de Facturation partagées (/api/kv) selon le profil.
Spec R4 : données personnelles (RH, absences, IBAN) jamais servies à un profil qui n'a pas le droit."""
import json, os, sys, unittest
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


if __name__ == "__main__":
    unittest.main()
