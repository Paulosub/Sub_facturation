# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, dates enregistrées qui ne sont pas des dates : couture (1) serveur du NAS par HTTP (copie locale, base
fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Une telle valeur s'affiche telle qu'elle
est enregistrée : jamais exécutée (spec R5), jamais non plus sous forme d'entités HTML (« &amp; »)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ENTITE = 9611
NON_DATE = "Q&R <à voir>"
SOCIETE = "Société fictive des dates"


class DateDeCreationDUneEntite(unittest.TestCase):
    """Fiche d'un contact ▸ Modifier : « Créée le » montre la valeur enregistrée telle quelle, même quand ce n'est pas une date."""

    @classmethod
    def setUpClass(cls):
        base = outillage.base_avec(contactowner=[{"ID": ENTITE, "TYPECODE": 0, "NAME1": SOCIETE, "FORMOFADDRESS": "Société", "ISHIDDEN": 0,
                                                  "CREATED": NON_DATE}])
        cls.p = outillage.PosteBureau(base).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_creee_le_montre_le_texte_enregistre(self):
        self.p.ouvrir_par_la_recherche(SOCIETE)
        self.p.cliquer("#main button", "Modifier")
        vu = outillage.attendre_que(lambda: self.p.evaluer(
            "(()=>{ const d=window.__geste.trouver('.dlg','Editer l’entité'); if(!d) return null;"
            " const l=[...d.querySelectorAll('label')].find(x=>x.textContent.trim()==='Créée le');"
            " return l&&l.nextElementSibling?l.nextElementSibling.textContent:null; })()"), delai=10)
        self.assertEqual(vu, NON_DATE)


class HeuresCompletesDansLeMenuDeLaFeuille(unittest.TestCase):
    """Feuille d'heures ▸ clic droit ▸ « Taguer les heures -> … (actuellement …) » : la valeur enregistrée telle quelle."""

    @classmethod
    def setUpClass(cls):
        base = outillage.fiche_liee(outillage.base_fictive(), "admin", 9612, 9614, TIMELOGCOMPLETEDDATE=NON_DATE)
        cls.p = outillage.PosteBureau(base).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_menu_taguer_montre_le_texte_enregistre(self):
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.geste("await G.droit('#main .sgfh-haut');")
        vu = self.p.geste("return (await G.trouve('.sg-cmenu *','Taguer les heures -> …')).textContent;")
        self.assertIn("(actuellement " + NON_DATE + ")", vu)


if __name__ == "__main__":
    unittest.main()
