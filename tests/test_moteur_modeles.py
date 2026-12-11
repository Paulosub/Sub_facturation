# -*- coding: utf-8 -*-
"""Moteur de l'app, Bibliothèque ▸ Documents types : couture (3) l'app dans un Chrome sans fenêtre (Concepteur, base locale fictive)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def document(nom, type_):
    return {"v": {"jeu": "1", "type": type_, "langue": "fr", "description": nom, "report": {
        "reportTitle": nom, "reportType": "identifiantInterneFictif", "pageTemplates": [{"id": "A4", "page": {"w": 210, "h": 297}}], "sections": []}}}


class DocumentsTypesSansNomDeFichier(unittest.TestCase):
    """Un document type est montré par son nom français : ni nom de fichier, ni identifiant interne dans la liste."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_fictive()
        b["tables"]["modeledocument"] = {"1/a": document("Lettre fictive", "lettreInterneFictive"),
                                         "1/b": document("Rapport fictif", "rapportInterneFictif-1.modele")}
        cls.a = outillage.App(concepteur=True, base=outillage.fiche_liee(b, "admin", 9894, 9895)).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.a.arreter()

    def test_la_liste_ne_montre_que_les_noms(self):
        self.a.ouvrir_par_le_menu("tpl-documents")
        self.a.texte("Rapport fictif")
        liste = self.a.evaluer("document.querySelector('#main table.g').innerText")
        self.assertIn("Lettre fictive", liste)
        self.assertNotIn("Interne", liste)

    def test_la_fiche_du_document_choisi_ne_montre_que_le_nom(self):
        self.a.ouvrir_par_le_menu("tpl-documents")
        self.a.cliquer("#main table.g td", "Lettre fictive")
        fiche = self.a.geste("const e=await G.attendre(()=>document.querySelector('.sgdt-kv')); return e?e.innerText:'';")
        self.assertIn("Lettre fictive", fiche)
        self.assertNotIn("Interne", fiche)


if __name__ == "__main__":
    unittest.main()
