# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Refus d'écriture d'un collaborateur : 403 avec un message
juste que la page peut afficher (contrat activation.md : {"ok":false,"error":<clé>,"msg":<texte français à afficher>})."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
COLLAB = C["collab"]


class RefusAuCollaborateur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        adm = cls.adm = nas.admin_fictif()
        # le collaborateur est lié à une fiche de collaborateur (staff) : ses heures sont « à lui »
        cls.staff = nas.lier_staff(adm, COLLAB["ID"])
        cls.col = nas.compte_actif(adm, "collab", ip="10.0.0.21")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_modifier_un_compte_refuse_avec_un_message(self):
        r = self.nas.commit(self.col, [{"t": "appuser", "id": COLLAB["ID"], "bseq": 0,
                                        "val": {"ID": COLLAB["ID"], "USERID": "autre.nom", "NAME": COLLAB["NAME"],
                                                "INITIALS": COLLAB["INITIALS"], "ISENABLED": 1, "LANGUAGECODE": 2}}])
        self.assertEqual(r.statut, 403, r.texte)
        self.assertTrue(isinstance((r.json or {}).get("msg"), str) and r.json["msg"].strip(), r.texte)

    def test_ses_heures_sur_un_projet_hors_de_son_perimetre_refus_qui_nomme_le_projet(self):
        i = self.nas.ids(self.adm, "timelog")[0]
        r = self.nas.commit(self.col, [{"t": "timelog", "id": i, "bseq": 0,
                                        "val": {"ID": i, "STAFF_ID": self.staff, "PROJECT_ID": 999999, "TIMELOGSTATECODE": 0,
                                                "STARTTIME": "2026-12-01 08:00:00", "ENDTIME": "2026-12-01 09:00:00"}}])
        msg = (r.json or {}).get("msg") or ""
        self.assertEqual(r.statut, 403, r.texte)
        self.assertNotIn("propres heures", msg)      # ce sont bien SES heures : le motif est le projet
        self.assertIn("projet", msg.lower())


    def test_contrats_sans_aucun_acces_refus_qui_ne_parle_pas_de_lecture(self):
        # profil collaborateur par défaut : contrats « aucun » (ni lecture ni écriture)
        r = self.col.post("/api/kv", {"k": "sa_contrats", "v": json.dumps([]), "base": 0})
        msg = (r.json or {}).get("msg") or ""
        self.assertEqual(r.statut, 403, r.texte)
        self.assertNotIn("lecture seule", msg)
        self.assertIn("aucun accès", msg)


class NomDeCompteBloque(unittest.TestCase):
    """Contrat : un compte nommé dans le réglage du conteneur (comptes bloqués) ne se connecte jamais, et aucun compte ne prend ce
    nom. Refusé aussi à l'administrateur : le message doit dire que le NOM est réservé, pas que l'opération est réservée à
    l'administrateur (c'est lui qui la fait)."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive", env={"DELTASUB_COMPTES_BLOQUES": "compte.bloque"}).demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_renommer_un_compte_avec_un_nom_bloque_refus_qui_nomme_le_motif(self):
        r = self.nas.commit(self.adm, [{"t": "appuser", "id": COLLAB["ID"], "bseq": 0,
                                        "val": {"ID": COLLAB["ID"], "USERID": "compte.bloque", "NAME": COLLAB["NAME"],
                                                "INITIALS": COLLAB["INITIALS"], "ISENABLED": 1, "LANGUAGECODE": 2}}])
        msg = (r.json or {}).get("msg") or ""
        self.assertEqual(r.statut, 403, r.texte)
        self.assertIn("nom de compte", msg.lower(), r.texte)
        self.assertNotIn("réservés à l'administrateur", msg, r.texte)


class ReglageSystemeSansLeDroitParticulier(unittest.TestCase):
    """Un compte qui a le droit « Réglages : administration » (jeu de privilèges fictif « 1,0 ») mais pas « Réglages : paramètres du
    système » (1,1) se voit refuser un paramètre système (monnaie principale). Le message doit nommer le droit qui manque : lui dire
    que c'est « réservé à l'administrateur » est faux, il en a le droit."""

    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base=outillage.jeu_de_privileges(outillage.base_fictive(), "1,0;", "cdp")).demarrer()
        cls.adm = nas.admin_fictif()
        cls.cdp = nas.compte_actif(cls.adm, "cdp", ip="10.0.0.22")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_monnaie_principale_refus_qui_nomme_le_droit_manquant(self):
        i = self.nas.ids(self.adm, "setting")[0]
        r = self.nas.commit(self.cdp, [{"t": "setting", "id": i, "bseq": 0,
                                        "val": {"ID": i, "SETTINGNAME": "mainCurrency", "SETTINGVALUE": "CHF"}}])
        msg = (r.json or {}).get("msg") or ""
        self.assertEqual(r.statut, 403, r.texte)
        self.assertIn("Réglages : paramètres du système", msg, r.texte)
        self.assertNotIn("réservés à l'administrateur", msg, r.texte)


if __name__ == "__main__":
    unittest.main()
