# -*- coding: utf-8 -*-
"""Feuille d'heures de SUBGestion 3, vue Mois, en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3)
l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Tout par des gestes : menu de gauche, bouton « Mois », clic droit.

Spec R9 « Droits cohérents dans le menu, les écrans et le serveur » + contrat d'activation (l'état d'une inscription ne change que par le
contrôle des heures) : le clic droit sur une ligne du mois ne propose Approuver / Refuser / Réinitialiser qu'à qui le serveur laissera faire."""
import datetime, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ACTIONS = ("Approuver", "Refuser", "Réinitialiser")


class FeuilleDuMois(unittest.TestCase):
    """Compte « compte » connecté ; son inscription est posée aujourd'hui : toujours dans le mois affiché d'office."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille(cls.compte, datetime.date.today())).demarrer(cls.compte)

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def menu_de_la_ligne(self):
        """Heures ▸ Feuille d'heures, bouton « Mois », clic droit sur la ligne de l'inscription → libellés du menu."""
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.cliquer("#tools button, #tools .ib, #tools span", "Mois")
        return self.p.menu_de('#main table.g tbody tr[data-k="%d"] td' % outillage.HEURE_FH)


class CollaborateurSansApprobationDansLeMois(FeuilleDuMois):
    """Collaborateur : le serveur lui refuse tout changement d'état (réservé au contrôle des heures) ; le clic droit sur sa ligne du mois ne
    le propose pas, « Editer l'inscription » reste."""

    compte = "collab"

    def test_menu_de_la_ligne_sans_approbation(self):
        menu = self.menu_de_la_ligne()
        self.assertIsInstance(menu, list, menu)
        self.assertEqual({x for x in ACTIONS + ("Editer l’inscription",) if x in menu}, {"Editer l’inscription"})


class AdministrateurApprouveDansLeMois(FeuilleDuMois):
    """Garde : l'administrateur (contrôle des heures permis par le serveur) garde Approuver / Refuser / Réinitialiser sur la ligne du mois."""

    compte = "admin"

    def test_menu_de_la_ligne_avec_approbation(self):
        menu = self.menu_de_la_ligne()
        self.assertIsInstance(menu, list, menu)
        self.assertEqual({x for x in ACTIONS if x in menu}, set(ACTIONS))


if __name__ == "__main__":
    unittest.main()
