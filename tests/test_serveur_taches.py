# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Tâches d'un projet et leurs notes, réponse de Paulo du 11.12.2026 : « oui si
autorisé par admin ou chef de projet. il doit pouvoir aussi créer ses propres tâches » (spec, Comments, question 7).

- tâche reçue : le responsable la règle et la commente SEULEMENT si l'administrateur ou le chef de projet l'y autorise (COLLABAUTORISE) ;
- sa propre tâche (PROPRE, posé par le serveur) : créée pour lui-même sur un projet qui lui est attribué, il en dispose ; réattribuée ou déplacée, elle ne l'est
  plus ; annulée ou mise en brouillon par le chef de projet, il ne la rouvre pas ;
- « Créé par » d'une tâche reprise ne donne aucun droit.
Chaque refus est essayé seul, par un envoi forgé : la page ne le propose pas."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import COLLEGUE_FH, COMPTES_FICTIFS, PERS_COLLEGUE_FH, PROJET_FH, STAFF_FH

AUTRE, STAFF_CDP = 9705, 9505                      # affaire où le collaborateur n'est pas ; fiche du chef de projet
MOI, MON_NOM = COMPTES_FICTIFS["collab"]["USERID"], COMPTES_FICTIFS["collab"]["NAME"]


class Taches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("collab")
        outillage.fiche_liee(b, "cdp", STAFF_CDP, 9555)
        outillage.ajouter(b, "staff", {"ID": COLLEGUE_FH, "INITIALS": "EFC", "ISACTIVE": 1, "PERSON_ID": PERS_COLLEGUE_FH})
        outillage.ajouter(b, "projectmember", {"ID": 9912, "PROJECT_ID": PROJET_FH, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9555, "CONTACT_ID": 9555})
        outillage.ajouter(b, "project", {"ID": AUTRE, "NUMBER": "88AUT", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.91")
        cls.collab = cls.nas.compte_actif(cls.adm, "collab", ip="10.0.0.92")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    # ── décor ──
    def valeur(self, i, table="projecttask"):
        e = self.nas.table(self.adm, table).get(str(i))
        return e and e["v"]

    def ecrire(self, client, table, i, val, bseq=None):
        op = {"t": table, "id": i, "val": val}
        if bseq is not None:
            op["bseq"] = bseq
        return self.nas.commit(client, [op])

    def recue(self, client=None, **champs):
        """Tâche donnée au collaborateur par le chef de projet (ou « client ») → son identifiant."""
        i = self.nas.ids(self.adm, "projecttask")[0]
        v = dict({"ID": i, "PROJECT_ID": PROJET_FH, "STAFF_ID": STAFF_FH, "SUBJECT": "Tâche fictive", "DESCRIPTION": None, "USERNAME": "x",
                  "STARTDATE": "2026-12-01", "DEADLINE": "2026-12-20", "DONEDATE": None, "ISURGENT": 0, "ISUNTOUCHED": 1,
                  "PROJECTTASKSTATECODE": 1, "PROJECTTASKPRIORITYCODE": 0}, **champs)
        r = self.ecrire(client or self.cdp, "projecttask", i, v, 0)
        self.assertEqual(r.statut, 200, r.texte)
        return i

    def note(self, tache, client=None, owner="essai.cdp"):
        i = self.nas.ids(self.adm, "projecttasknote")[0]
        r = self.ecrire(client or self.cdp, "projecttasknote", i, self.texte_note(i, tache, owner), 0)
        self.assertEqual(r.statut, 200, r.texte)
        return i

    def texte_note(self, i, tache, owner=MOI, **champs):
        return dict({"ID": i, "PROJECTTASK_ID": tache, "SUBJECT": "Note fictive", "CONTENT": "texte", "CHANGEDDATE": "2026-12-11", "OWNER": owner}, **champs)

    def creer(self, client=None, i=None, **champs):
        """Le collaborateur crée une tâche pour lui-même, comme la page → (identifiant, réponse)."""
        i = i or self.nas.ids(self.adm, "projecttask")[0]
        v = dict({"ID": i, "PROJECT_ID": PROJET_FH, "STAFF_ID": STAFF_FH, "SUBJECT": "Ma tâche fictive", "DESCRIPTION": None, "USERNAME": MON_NOM,
                  "STARTDATE": "2026-12-11", "DEADLINE": None, "DONEDATE": None, "ISURGENT": 0, "ISUNTOUCHED": 0, "PROJECTTASKSTATECODE": 1,
                  "PROJECTTASKPRIORITYCODE": 0, "CONTACT_ID": None, "SUBPROJECT_ID": None, "PROPRE": COMPTES_FICTIFS["collab"]["ID"]}, **champs)
        return i, self.ecrire(client or self.collab, "projecttask", i, v, 0)

    def mienne(self, **champs):
        i, r = self.creer(**champs)
        self.assertEqual(r.statut, 200, r.texte)
        return i

    def changer(self, client, i, **champs):
        return self.ecrire(client, "projecttask", i, dict(self.valeur(i), **champs))

    def refuse(self, r, contient=""):
        self.assertEqual((r.statut, r.json.get("error")), (403, "droits"), r.texte)
        self.assertIn(contient, r.json["msg"])

    def permis(self, r):
        self.assertEqual(r.statut, 200, r.texte)

    # ── tâche reçue ──
    def test_tache_autorisee_reglee_puis_rouverte(self):
        i = self.recue(COLLABAUTORISE=1)
        self.permis(self.changer(self.collab, i, PROJECTTASKSTATECODE=3, DONEDATE="2026-12-11", ISUNTOUCHED=0))
        self.assertEqual((self.valeur(i)["PROJECTTASKSTATECODE"], self.valeur(i)["DONEDATE"]), (3, "2026-12-11"))
        self.permis(self.changer(self.collab, i, PROJECTTASKSTATECODE=1, DONEDATE=None))
        self.assertEqual(self.valeur(i)["PROJECTTASKSTATECODE"], 1)

    def test_tache_non_autorisee_en_lecture_seule(self):
        i = self.recue()
        self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=3, DONEDATE="2026-12-11"), "administrateur ou au chef de projet")
        self.refuse(self.ecrire(self.collab, "projecttasknote", 880001, self.texte_note(880001, i)), "administrateur ou au chef de projet")

    def test_cree_par_a_son_nom_ne_donne_aucun_droit(self):
        """Tâche reprise de l'ancienne base : « Créé par » porte son nom, le serveur n'en est pas l'auteur."""
        i = self.recue(client=self.adm, USERNAME=MON_NOM)
        self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))
        self.refuse(self.ecrire(self.collab, "projecttask", i, None))

    def test_tache_autorisee_aucun_autre_champ(self):
        i = self.recue(COLLABAUTORISE=1)
        for champ, valeur in (("SUBJECT", "Autre texte"), ("DESCRIPTION", "autre"), ("DEADLINE", "2027-01-31"), ("PROJECTTASKPRIORITYCODE", 3), ("ISURGENT", 1),
                              ("STAFF_ID", COLLEGUE_FH), ("STAFF_ID", None), ("PROJECT_ID", AUTRE), ("COLLABAUTORISE", 0), ("USERNAME", MON_NOM),
                              ("PROPRE", COMPTES_FICTIFS["collab"]["ID"]), ("STARTDATE", "2026-01-01"), ("SUBPROJECT_ID", 1), ("CHAMP", "nouveau"),
                              ("PROJECTTASKSTATECODE", 0), ("PROJECTTASKSTATECODE", 2), ("DONEDATE", "pas une date")):
            with self.subTest(champ=champ, valeur=valeur):
                self.refuse(self.changer(self.collab, i, **{champ: valeur}))
        self.refuse(self.ecrire(self.collab, "projecttask", i, None))

    def test_brouillon_ou_tache_annulee_ni_reglee_ni_commentee(self):
        for etat in (0, 2):
            i = self.recue(COLLABAUTORISE=1, PROJECTTASKSTATECODE=etat)
            with self.subTest(etat=etat):
                self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))

    def test_il_ne_se_donne_pas_l_autorisation(self):
        i = self.recue()
        self.refuse(self.changer(self.collab, i, COLLABAUTORISE=1))
        j = self.mienne()
        self.refuse(self.changer(self.collab, j, COLLABAUTORISE=1))

    def test_tache_autorisee_d_un_collegue(self):
        i = self.recue(STAFF_ID=COLLEGUE_FH, COLLABAUTORISE=1)
        self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))
        self.refuse(self.ecrire(self.collab, "projecttasknote", 880002, self.texte_note(880002, i)))

    def test_tache_autorisee_d_un_projet_cache(self):
        i = self.recue(client=self.adm, PROJECT_ID=AUTRE, COLLABAUTORISE=1)
        self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))

    def test_le_chef_de_projet_donne_et_retire_l_autorisation(self):
        i = self.recue()
        self.permis(self.changer(self.cdp, i, COLLABAUTORISE=1))
        self.permis(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))
        self.permis(self.changer(self.cdp, i, COLLABAUTORISE=0))
        self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=1))

    def test_le_chef_de_projet_d_une_autre_affaire_ne_la_donne_pas(self):
        i = self.recue(client=self.adm, PROJECT_ID=AUTRE)
        self.refuse(self.changer(self.cdp, i, COLLABAUTORISE=1))

    # ── notes ──
    def test_ses_notes_ajoutees_modifiees_supprimees(self):
        i = self.recue(COLLABAUTORISE=1)
        n = self.note(i, self.collab, MOI)
        self.permis(self.ecrire(self.collab, "projecttasknote", n, self.texte_note(n, i, CONTENT="corrigé")))
        self.assertEqual(self.valeur(n, "projecttasknote")["CONTENT"], "corrigé")
        self.permis(self.ecrire(self.collab, "projecttasknote", n, None))

    def test_note_d_un_autre_et_note_au_nom_d_un_autre(self):
        i = self.recue(COLLABAUTORISE=1)
        n = self.note(i)
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, self.texte_note(n, i, "essai.cdp", CONTENT="changé")), "vos notes")
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, self.texte_note(n, i, MOI)), "vos notes")
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, None), "vos notes")
        self.refuse(self.ecrire(self.collab, "projecttasknote", 880003, self.texte_note(880003, i, "essai.cdp")), "vos notes")

    def test_sa_note_deplacee_sur_une_tache_non_autorisee(self):
        i, j = self.recue(COLLABAUTORISE=1), self.recue()
        n = self.note(i, self.collab, MOI)
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, self.texte_note(n, j)))
        self.permis(self.changer(self.cdp, i, COLLABAUTORISE=0))
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, None))

    # ── ses propres tâches ──
    def test_il_cree_sa_tache_et_en_dispose(self):
        i = self.mienne()
        self.assertEqual((self.valeur(i)["PROPRE"], self.valeur(i)["USERNAME"]), (COMPTES_FICTIFS["collab"]["ID"], MON_NOM))
        self.permis(self.changer(self.collab, i, SUBJECT="Autre", DESCRIPTION="texte", DEADLINE="2027-01-15", PROJECTTASKPRIORITYCODE=3, ISURGENT=1))
        self.permis(self.changer(self.collab, i, PROJECTTASKSTATECODE=3, DONEDATE="2026-12-11"))
        n = self.note(i, self.collab, MOI)
        self.permis(self.nas.commit(self.collab, [{"t": "projecttask", "id": i, "val": None}, {"t": "projecttasknote", "id": n, "val": None}]))
        self.assertIsNone(self.valeur(i))

    def test_il_cree_sa_tache_avec_une_note(self):
        i, n = self.nas.ids(self.adm, "projecttask")[0], self.nas.ids(self.adm, "projecttasknote")[0]
        v = {"ID": i, "PROJECT_ID": PROJET_FH, "STAFF_ID": STAFF_FH, "SUBJECT": "Ma tâche fictive", "PROJECTTASKSTATECODE": 1}
        self.permis(self.nas.commit(self.collab, [{"t": "projecttasknote", "id": n, "bseq": 0, "val": self.texte_note(n, i)},
                                                  {"t": "projecttask", "id": i, "bseq": 0, "val": v}]))

    def test_creation_hors_de_la_regle(self):
        for champ, valeur in (("STAFF_ID", COLLEGUE_FH), ("STAFF_ID", None), ("PROJECT_ID", AUTRE), ("PROJECT_ID", None), ("PROJECTTASKSTATECODE", 0),
                              ("PROJECTTASKSTATECODE", 3), ("COLLABAUTORISE", 1), ("DONEDATE", "2026-12-11"), ("CHAMP", "x"), ("DEADLINE", "demain")):
            with self.subTest(champ=champ, valeur=valeur):
                i, r = self.creer(**{champ: valeur})
                self.refuse(r)
                self.assertIsNone(self.valeur(i))

    def test_creation_sur_un_projet_visible_mais_pas_attribue(self):
        self.nas.donner_droits(self.adm, "collab", {"projets_voir": "tous"})
        try:
            self.refuse(self.creer(PROJECT_ID=AUTRE)[1], "attribué")
        finally:
            self.nas.donner_droits(self.adm, "collab", {})

    def test_sa_tache_ni_donnee_ni_deplacee(self):
        i = self.mienne()
        for champ, valeur in (("STAFF_ID", COLLEGUE_FH), ("PROJECT_ID", AUTRE), ("USERNAME", "Autre personne"), ("PROJECTTASKSTATECODE", 2)):
            with self.subTest(champ=champ):
                self.refuse(self.changer(self.collab, i, **{champ: valeur}))

    def test_auteur_etabli_par_le_serveur(self):
        i = self.mienne(USERNAME="Essai Administrateur", PROPRE=COMPTES_FICTIFS["admin"]["ID"])
        self.assertEqual((self.valeur(i)["USERNAME"], self.valeur(i)["PROPRE"]), (MON_NOM, COMPTES_FICTIFS["collab"]["ID"]))
        # posée par un chef de projet, la marque ne tient pas : la tâche reste une tâche reçue
        j = self.recue(PROPRE=COMPTES_FICTIFS["collab"]["ID"])
        self.assertFalse(self.valeur(j).get("PROPRE"))
        self.permis(self.changer(self.cdp, j, PROPRE=COMPTES_FICTIFS["collab"]["ID"]))
        self.refuse(self.changer(self.collab, j, SUBJECT="changé"))

    def test_cree_par_ne_change_plus_ensuite(self):
        i = self.mienne()
        self.permis(self.changer(self.cdp, i, USERNAME="Autre personne"))
        self.assertEqual(self.valeur(i)["USERNAME"], MON_NOM)

    def test_note_sans_tache(self):
        self.refuse(self.ecrire(self.collab, "projecttasknote", 880004, self.texte_note(880004, 880099)))

    def test_tache_reattribuee_puis_rendue_suit_la_regle_des_taches_recues(self):
        i = self.mienne()
        self.permis(self.changer(self.cdp, i, STAFF_ID=STAFF_CDP))            # le chef de projet la reprend
        self.refuse(self.changer(self.collab, i, SUBJECT="changé"))
        self.permis(self.changer(self.cdp, i, STAFF_ID=STAFF_FH))             # rendue : reçue, pas autorisée
        self.refuse(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))
        self.permis(self.changer(self.cdp, i, COLLABAUTORISE=1))
        self.permis(self.changer(self.collab, i, PROJECTTASKSTATECODE=3))
        self.refuse(self.changer(self.collab, i, SUBJECT="changé"))

    def test_modifiee_par_le_chef_de_projet_sans_changer_de_responsable_elle_reste_la_sienne(self):
        i = self.mienne()
        self.permis(self.changer(self.cdp, i, DEADLINE="2027-02-01"))
        self.permis(self.changer(self.collab, i, SUBJECT="changé"))

    def test_annulee_ou_mise_en_brouillon_par_le_chef_de_projet_l_etat_ne_bouge_plus(self):
        for etat in (0, 2):
            with self.subTest(etat=etat):
                i = self.mienne()
                self.permis(self.changer(self.cdp, i, PROJECTTASKSTATECODE=etat))
                for nouveau in ({"PROJECTTASKSTATECODE": 1}, {"PROJECTTASKSTATECODE": 3, "DONEDATE": "2026-12-11"}, {"PROJECTTASKSTATECODE": 2 - etat}):
                    self.refuse(self.changer(self.collab, i, **nouveau), "chef de projet")
                self.permis(self.changer(self.collab, i, SUBJECT="changé", ISUNTOUCHED=0))       # le reste est toujours à lui
                self.note(i, self.collab, MOI)
                self.assertEqual(self.valeur(i)["PROJECTTASKSTATECODE"], etat)
                self.permis(self.changer(self.cdp, i, PROJECTTASKSTATECODE=1))                   # rouverte par le chef de projet : réglable de nouveau
                self.permis(self.changer(self.collab, i, PROJECTTASKSTATECODE=3, DONEDATE="2026-12-11"))

    def test_deplacee_sur_un_autre_projet_puis_ramenee_elle_est_une_tache_recue(self):
        i = self.mienne()
        self.permis(self.changer(self.adm, i, PROJECT_ID=AUTRE))
        self.assertFalse(self.valeur(i).get("PROPRE"))
        self.permis(self.changer(self.adm, i, PROJECT_ID=PROJET_FH))
        self.refuse(self.changer(self.collab, i, SUBJECT="changé"))

    def test_note_d_un_autre_sur_sa_tache(self):
        """Il dispose de sa tâche : la note du chef de projet part avec elle, mais il ne la réécrit pas."""
        i = self.mienne()
        n = self.note(i)
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, self.texte_note(n, i, MOI)), "vos notes")
        self.refuse(self.ecrire(self.collab, "projecttasknote", n, None), "vos notes")
        self.permis(self.nas.commit(self.collab, [{"t": "projecttask", "id": i, "val": None}, {"t": "projecttasknote", "id": n, "val": None}]))

    def test_meme_droit_de_modifier_le_projet_le_collaborateur_suit_cette_regle(self):
        self.nas.donner_droits(self.adm, "collab", {"projets_modifier": "siens"})
        try:
            i = self.recue()
            self.refuse(self.changer(self.collab, i, COLLABAUTORISE=1))
            self.refuse(self.creer(STAFF_ID=COLLEGUE_FH)[1])
        finally:
            self.nas.donner_droits(self.adm, "collab", {})

    def test_chef_de_projet_sans_droit_de_modifier_le_projet(self):
        self.nas.donner_droits(self.adm, "cdp", {"projets_modifier": "aucun"})
        try:
            i = self.recue(client=self.adm, STAFF_ID=STAFF_CDP)
            self.refuse(self.changer(self.cdp, i, COLLABAUTORISE=1))
            self.refuse(self.changer(self.cdp, i, PROJECTTASKSTATECODE=3))
            self.permis(self.creer(self.cdp, STAFF_ID=STAFF_CDP, PROPRE=None)[1])
        finally:
            self.nas.donner_droits(self.adm, "cdp", {})


if __name__ == "__main__":
    unittest.main()
