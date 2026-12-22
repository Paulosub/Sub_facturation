# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, fenêtres communes (dialogues) : couture (1) serveur du NAS par HTTP (copie locale, base fictive) +
couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def enregistrements(p, table):
    """Enregistrements d'une table sur le serveur (administrateur de vérification) → {id: valeur}."""
    return {k: e["v"] for k, e in p.nas.table(p.adm, table).items()}


class DeuxClicsSurOK(unittest.TestCase):
    """Fenêtre d'enregistrement : le second clic d'un double-clic, arrivé avant la réponse du serveur, est ignoré — une seule donnée est
    créée, sans message de conflit."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("admin")).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_un_seul_versement_et_aucun_message_de_conflit(self):
        self.p.ouvrir_par_le_menu("nx-apports")
        self.p.cliquer("#main button", "Nouveau versement")
        self.p.geste("const d=await G.trouve('.dlg','Nouveau versement'); await G.saisir('[data-k=STAFF_ID]','%d',d);"
                     " await G.saisir('[data-k=MONTANT]','100',d);"
                     " const b=await G.trouve('button','Enregistrer',d); b.click(); b.click();" % outillage.STAFF_FH)   # la réponse ne peut pas être déjà là
        self.assertIn("enregistré", self.p.message("enregistré"))
        # absence : fenêtre d'observation de 2 s, arrêtée dès qu'un second versement arrive
        vu = outillage.attendre_que(lambda: enregistrements(self.p, "sgapport"), lambda v: len(v) > 1, 2)
        self.assertEqual(len(vu), 1, vu)
        self.assertEqual([m for m in self.p.messages_affiches() if "entre-temps" in m], [])


def base_feuille_avec_activite():
    """base_feuille du collaborateur, l'inscription a son activité (sans elle, la fenêtre refuse d'enregistrer)."""
    b = outillage.base_feuille("collab")
    outillage.enregistrement(b, "timelog", outillage.HEURE_FH).update(ACTIVITYGROUP_ID=9851, ACTIVITY_ID=9852)
    outillage.ajouter(b, "projectactivitygroup", {"ID": 9851, "PROJECT_ID": outillage.PROJET_FH, "NAMEFR": "Groupe fictif", "SORTORDER": 1})
    return outillage.ajouter(b, "projectactivity", {"ID": 9852, "PROJECTACTIVITYGROUP_ID": 9851, "NAMEFR": "Activité fictive", "SORTORDER": 1})


class RefusDuServeurExplique(unittest.TestCase):
    """Enregistrement refusé par le serveur (403) : la page montre la raison donnée par le serveur, pas une phrase générale sur les
    droits. Ici la saisie des heures du collaborateur vient d'être bloquée ailleurs, avant que sa page l'ait relevé."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_feuille_avec_activite()).demarrer("collab")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_la_raison_du_serveur_est_affichee(self):
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.geste("await G.double('#main .tlb[data-id=\"%d\"]','');" % outillage.HEURE_FH)
        self.p.geste("await G.trouve('.dlg','Modifier la saisie');")
        self.p.evaluer("(DS._polling=true)")      # décor : relevé des autres postes suspendu, la page ne sait pas encore que la période est bloquée
        e = self.p.adm.get("/api/snapshot?t=staff").json["tables"]["staff"][str(outillage.STAFF_FH)]
        r = self.p.nas.commit(self.p.adm, [{"t": "staff", "id": outillage.STAFF_FH, "bseq": e["s"],
                                            "val": dict(e["v"], ISTIMELOGFROZEN=1, TIMELOGFREEZINGDATE="2099-12-31")}])
        self.assertEqual(r.statut, 200, r.texte)
        self.assertTrue(self.p.dialogue("Modifier la saisie", "Enregistrer"))
        self.assertIn("bloquée", self.p.message("refusé"))



if __name__ == "__main__":
    unittest.main()
