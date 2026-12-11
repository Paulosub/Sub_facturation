# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). R5, seconde barrière : un identifiant d'enregistrement qui porte du code de
page (chevrons, guillemets, accent grave, caractère de commande) est refusé par le serveur, à l'enregistrement comme à l'import ; les
identifiants de l'app (chemins, deux-points, apostrophes, accents, noms de fichiers) passent."""
import gzip, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

PIEGES = ["1<img src=x onerror=alert(1)>", "1\" onclick=\"alert(1)", "1`x`", "1\n2"]
PERMIS = [("project", "77"), ("sgplanningarch", "77:projet:a20261210120000"), ("cocodoc", "12/award/contractSheet_4_n° 3 d'essai (b)"),
          ("sgpresentation", "g:mg-clients:ab12"), ("depotfichier", "ProjectDocuments/Documents/77/Plan « coupe \"A\" » & façade.pdf")]


class Identifiants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_enregistrement(self):
        for i in PIEGES:
            r = self.nas.commit(self.adm, [{"t": "project", "id": i, "bseq": 0, "val": {"ID": i, "NUMBER": "99PIE"}}])
            self.assertEqual((r.statut, "identifiant" in r.texte), (400, True), i)
        for t, i in PERMIS:
            r = self.nas.commit(self.adm, [{"t": t, "id": i, "bseq": 0, "val": {"ID": i, "PROJECT_ID": 77}}])
            self.assertEqual(r.statut, 200, (t, i, r.texte))

    def test_import(self):
        base = outillage.base_fictive()
        base["tables"]["project"] = {PIEGES[0]: {"v": {"ID": 1, "NUMBER": "99PIE"}}}
        r = self.adm.post("/api/import?remplacer=1", gzip.compress(json.dumps(base).encode("utf-8")))
        self.assertEqual((r.statut, "identifiant" in r.texte), (400, True), r.texte)
        self.assertEqual(self.adm.get("/api/session").statut, 200)                                  # rien n'est remplacé, session gardée


if __name__ == "__main__":
    unittest.main()
