# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, spec R5 « Aucune injection de script » (cas nommés par la spec) : couture (1) serveur du NAS par HTTP
(copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Un texte enregistré qui
contient du code s'affiche comme texte, jamais exécuté."""
import datetime, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


PIEGE = '<img src="x-piege-monnaie" onerror="window.__pirate=1">'
STAFF, PERS, PROJET, NOTE = 9521, 9561, 9731, 9831


def base_note_de_frais():
    """Base fictive : membre lié au compte administrateur, une affaire, une note de frais du jour en monnaie étrangère piégée."""
    j = datetime.date.today()
    b = outillage.base_avec(
        project=[{"ID": PROJET, "NUMBER": "88NDF", "TITLE": "Affaire fictive des frais", "PROJECTSTATECODE": 1}],
        projectcost=[{"ID": NOTE, "STAFF_ID": STAFF, "PROJECT_ID": PROJET, "DATEYEAR": j.year, "DATEMONTH": j.month - 1,
                      "DATEDAY": j.day, "QUANTITY": 1, "UNITPRICE": 12, "FOREIGNCURRENCYCODE": PIEGE, "FOREIGNCURRENCYRATE": 1,
                      "PROJECTCOSTSTATECODE": 0, "DESCRIPTION": "note fictive"}])
    return outillage.fiche_liee(b, "admin", STAFF, PERS)


class MonnaieDUneNoteDeFrais(unittest.TestCase):
    """Notes de frais : la monnaie enregistrée d'une note s'affiche comme texte."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_note_de_frais()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_la_monnaie_piegee_n_est_pas_executee(self):
        self.p.ouvrir_par_le_menu("frais")
        vu = self.p.sonde_piege("x-piege-monnaie", "note fictive")          # la note est affichée (sa désignation)
        self.assertEqual(vu, {"execute": False, "image": False, "texte": True})


# ───────────────────────────── statuts du contrôle des coûts ─────────────────────────────
PIEGE_ST = '<img src="x-piege-statut" onerror="window.__pirate=1">'


class StatutDUneMutation(unittest.TestCase):
    """Contrôle des coûts ▸ Liste des écritures ▸ Mutations : le statut enregistré d'une mutation s'affiche comme texte."""

    @classmethod
    def setUpClass(cls):
        mutation = {"id": "m1", "numero": 1, "date": "2026-01-15", "type": "variation", "code": "M2", "genreTexte": "Plus-value",
                    "statut": PIEGE_ST, "ttc": 100, "remarque": "mutation fictive"}
        cls.p = outillage.PosteBureau(outillage.base_controle_des_couts(mutations=[mutation])).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_le_statut_piege_n_est_pas_execute(self):
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Mutations", "mutation fictive")
        vu = self.p.sonde_piege("x-piege-statut", "x-piege-statut")
        self.assertEqual(vu, {"execute": False, "image": False, "texte": True})


if __name__ == "__main__":
    unittest.main()
