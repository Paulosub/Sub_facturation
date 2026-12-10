# -*- coding: utf-8 -*-
"""Tableaux de la coquille, dates enregistrées qui ne sont pas des dates : couture (1) serveur du NAS par HTTP (copie locale, base fictive)
+ couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Une telle valeur s'affiche telle qu'elle est
enregistrée : jamais exécutée (spec R5), jamais non plus sous forme d'entités HTML (« &amp; »). Données fictives."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

NON_DATE = "mars & avril <à voir>"
CONTRAT = {"id": "c1", "affaire": "88ESS", "projet": "Affaire fictive des dates", "nom": "Client fictif", "hht": 1000, "httc": 1081,
           "tva": 8.1, "date": "2026-01-15", "phases": {"431a": 100}, "signe": True}
FACTURE = {"id": "f1", "num": "FA26.01_88ESS.AC01", "contrat_id": "c1", "type": "Acompte 1", "date": NON_DATE, "ech": NON_DATE,
           "_ttc": 540.5, "_fttc": 0, "statut": "Envoyée"}


class DatesDesTableaux(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("admin")).demarrer()          # affaire « 88ESS », l'administrateur en est
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [CONTRAT])
        cls.p.nas.deposer_kv(cls.p.adm, "sa_factures5", [FACTURE])
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def cellules(self, ligne, *colonnes):
        """Textes des colonnes (par leur titre) de la ligne de tableau qui contient « ligne »."""
        js = ("(()=>{ const tr=window.__geste.trouver('#main table tbody tr',%s); if(!tr) return null;"
              " const T=[...tr.closest('table').querySelectorAll('thead th')].map(x=>x.textContent.trim());"
              " return %s.map(c=>T.indexOf(c)<0?'(pas de colonne)':tr.children[T.indexOf(c)].textContent.trim()); })()"
              % (json.dumps(ligne), json.dumps(colonnes)))
        return outillage.attendre_que(lambda: self.p.evaluer(js), delai=15)

    def test_factures_d_un_projet(self):
        """Page du projet ▸ Factures : date et échéance."""
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        self.assertEqual(self.cellules("FA26.01_88ESS.AC01", "Date", "Échéance"), [NON_DATE, NON_DATE])


if __name__ == "__main__":
    unittest.main()
