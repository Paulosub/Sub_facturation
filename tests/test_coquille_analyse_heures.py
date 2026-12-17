# -*- coding: utf-8 -*-
"""Heures ▸ Analyse des heures d'affaires en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3)
l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau.

Spec R9 « Droits cohérents dans le menu, les écrans et le serveur » + contrat d'activation (état d'une inscription changé seulement par le
contrôle des heures, « et le projet dans son périmètre ») : une seule règle par inscription — ce que la page propose, le serveur l'accepte,
et inversement."""
import datetime, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

STATUTS = ["Modifier le statut « Facturable » …", "Modifier le statut « Facturé » …"]


class AnalyseDeLAffaire(unittest.TestCase):
    """Chef de projet qui a le contrôle des heures ; une collègue a saisi, aujourd'hui, une inscription sur son affaire."""

    LIGNE = '#main table[data-dom="h"] tr[data-id="%d"] td + td' % outillage.HEURE_COLLEGUE_FH

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(cls.base()).demarrer()
        cls.preparer()
        cls.p.connecter("cdp")

    @classmethod
    def base(cls):
        return outillage.base_controleur(datetime.date.today())

    @classmethod
    def preparer(cls):
        cls.p.compte("cdp", "cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        """Heures ▸ Analyse des heures d'affaires, double-clic sur l'affaire : ses critères d'analyse et ses inscriptions."""
        self.p.ouvrir_par_le_menu("nx-ah")
        self.p.geste("await G.double('#main tbody tr td','88ESS');")

    def statuts_proposes(self):
        """Clic droit sur la ligne de l'inscription de la collègue → modifications proposées."""
        menu = self.p.menu_de(self.LIGNE)
        self.assertIsInstance(menu, list, menu)
        return [x for x in menu if x.startswith("Modifier")]


class ChefDeProjetControleurEtSesCollegues(AnalyseDeLAffaire):
    """Chef de projet (« heures : de ses projets ») avec le contrôle des heures : le serveur le laisse contrôler les inscriptions de ses
    collègues sur ses affaires."""

    def inscription(self, i):
        """Inscription telle qu'elle est sur le serveur (administrateur de vérification, par HTTP)."""
        return self.p.adm.get("/api/snapshot?t=timelog").json["tables"]["timelog"][str(i)]["v"]

    def test_marque_facturee_l_inscription_d_une_collegue(self):
        self.assertEqual(self.statuts_proposes(), STATUTS)
        self.p.geste("await G.droit('%s'); await G.cliquer('.menu div','Facturé'); const d=await G.trouve('.dlg','Editer la sélection');"
                     " d.querySelector('input[type=radio]').click(); await G.cliquer('.dlg button','OK');" % self.LIGNE)
        i = outillage.HEURE_COLLEGUE_FH
        self.assertEqual(outillage.attendre_que(lambda: self.inscription(i).get("ISCHARGED"), lambda v: v == 1, 10), 1)


class ChefDeProjetControleurSansProjetModifiable(AnalyseDeLAffaire):
    """« Projets modifiables : aucun » : le serveur laisse encore ce chef de projet contrôler les inscriptions de ses collègues (état,
    facturable, facturé), mais refuse d'en changer le contenu."""

    @classmethod
    def preparer(cls):
        cls.p.nas.donner_droits(cls.p.adm, "cdp", {"projets_modifier": "aucun"})
        super().preparer()

    def test_statuts_proposes_pour_l_inscription_d_une_collegue(self):
        self.assertEqual(self.statuts_proposes(), STATUTS)

    def test_modification_de_l_inscription_d_une_collegue_non_proposee(self):
        self.p.geste("await G.double('%s');" % self.LIGNE)
        # absence : fenêtre de modification observée 2 s, arrêtée dès qu'elle s'ouvre
        ouverte = outillage.attendre_que(lambda: self.p.evaluer("!!window.__geste.trouver('.dlg')"), bool, 2)
        self.assertFalse(ouverte)


class AdministrateurParSesFonctions(AnalyseDeLAffaire):
    """Compte sans profil enregistré dont la fonction donne la gestion des utilisateurs, pas le contrôle des heures : le serveur le tient
    pour un administrateur et accepte toutes ses écritures ; la page ne le met pas en lecture seule."""

    @classmethod
    def base(cls):
        return outillage.jeu_de_privileges(super().base(), "2,0;", "cdp")

    @classmethod
    def preparer(cls):
        c = outillage.COMPTES_FICTIFS["cdp"]
        cls.p.nas.mot_de_passe(c["USERID"], c["mdp"])          # aucun profil enregistré

    def test_statuts_proposes(self):
        self.assertEqual(self.statuts_proposes(), STATUTS)


class ChefDeProjetControleurEtUnProjetNonModifiable(AnalyseDeLAffaire):
    """« Projets visibles : tous », « modifiables : les siens » : en modifiant l'inscription d'une collègue, il ne peut la porter que sur un projet
    qu'il peut modifier (le serveur refuse les autres)."""

    @classmethod
    def base(cls):
        b = super().base()
        outillage.ajouter(b, "project", {"ID": 9705, "NUMBER": "88HORS", "TITLE": "Affaire d’une collègue", "PROJECTSTATECODE": 2})
        return outillage.ajouter(b, "projectmember", *[{"ID": 9930 + n, "PROJECT_ID": pr, "TEAMROLECODE": 12, "RESPCONTACT_ID": outillage.PERS_COLLEGUE_FH,
                                                        "CONTACT_ID": outillage.PERS_COLLEGUE_FH} for n, pr in enumerate((9705, outillage.PROJET_FH))])

    @classmethod
    def preparer(cls):
        cls.p.nas.donner_droits(cls.p.adm, "cdp", {"projets_voir": "tous"})
        super().preparer()

    def test_projet_non_modifiable_pas_propose(self):
        self.p.geste("await G.double('%s');" % self.LIGNE)
        t = self.p.geste("return (await G.trouve('.dlg','Editer')).innerText;")
        self.assertIn("88ESS", t)
        self.assertNotIn("88HORS", t)


class ControleDesHeuresDuBureau(unittest.TestCase):
    """Administration ▸ Heures ▸ Collaborateurs ▸ contrôle d'un collaborateur : les inscriptions d'une période bloquée n'y sont pas approuvées."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_controleur()
        outillage.enregistrement(b, "staff", outillage.COLLEGUE_FH).update(ISTIMELOGFROZEN=1, TIMELOGFREEZINGDATE="2099-12-31")
        cls.p = outillage.PosteBureau(b).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def etat(self, i):
        return self.p.adm.get("/api/snapshot?t=timelog").json["tables"]["timelog"][str(i)]["v"]["TIMELOGSTATECODE"]

    def controle(self, collaborateur):
        """Liste des collaborateurs, double-clic : son contrôle des heures."""
        self.p.ouvrir_par_le_menu("adm-heures")
        self.p.geste("const l='#main tr[data-a=open][data-s=\"%d\"]'; await G.trouve(l);"
                     " for(const d of [1,2]) document.querySelector(l).dispatchEvent(new MouseEvent('click',{bubbles:true,detail:d}));"
                     " await G.trouve('#main .sgah-cl','Contrôle');" % collaborateur)

    def test_tout_approuver_laisse_les_heures_bloquees(self):
        self.controle(outillage.STAFF_FH)
        self.p.cliquer("#main .sgah-cl .i", "Approuver la semaine")
        self.assertTrue(self.p.dialogue("Approuver 1 inscription", "Approuver"))
        self.assertEqual(outillage.attendre_que(lambda: self.etat(outillage.HEURE_FH), lambda v: v == 3, 10), 3)
        self.controle(outillage.COLLEGUE_FH)
        self.assertIn("bloqu", self.p.texte("bloqu", 5))            # son inscription est affichée, bloquée
        self.p.cliquer("#main .sgah-cl .i", "Approuver la semaine")
        self.assertFalse(self.p.dialogue("Approuver", "Approuver"))
        self.assertEqual(self.etat(outillage.HEURE_COLLEGUE_FH), 0)


if __name__ == "__main__":
    unittest.main()
