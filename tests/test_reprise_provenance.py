# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale. Reprise des données (reprise_subgestion.py : décor, lancée comme dans le Terminal)
à partir d'un export du serveur du bureau : ce que la reprise d'avant avait apporté est mis à jour, ce que le bureau a saisi ou modifié
est gardé — même après un import dans la base du bureau. Données fictives."""
import gzip, json, os, subprocess, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

REPRISE = os.path.join(outillage.RACINE, "outils_deltaproject", "reprise_subgestion.py")


class Provenance(unittest.TestCase):
    def setUp(self):
        self.d = outillage.dossier_temp("sgtests_provenance_")
        self.page = os.path.join(self.d, "page.html")                    # la page n'est pas ouverte ici
        with open(self.page, "w", encoding="utf-8") as f:
            f.write("<!doctype html><title>Essai</title>")
        self.n = 0

    def extraction(self, *lieux):
        """Extraction fictive : adresses 1, 2… avec ces localités."""
        self.n += 1
        x = os.path.join(self.d, "extraction%d" % self.n)
        os.makedirs(os.path.join(x, "tables")); os.makedirs(os.path.join(x, "documents"))
        with open(os.path.join(x, "schema.txt"), "w", encoding="utf-8") as f:
            f.write("== APP.CONTACT (%d lignes)\n   ID INTEGER(10)\n   CONTACTOWNER_ID INTEGER(10)\n   LOCATION VARCHAR(200)\n" % len(lieux))
        with open(os.path.join(x, "tables", "APP.CONTACT.csv"), "w", encoding="utf-8") as f:
            f.write("ID;CONTACTOWNER_ID;LOCATION\n" + "".join("%d;%d;%s\n" % (i, 100 + i, l) for i, l in enumerate(lieux, 1)))
        return x

    def reprise(self, base, extraction, *options):
        """base (dict, ou octets d'un export) + extraction → fichier à importer."""
        export, sortie = os.path.join(self.d, "export%d.json.gz" % self.n), os.path.join(self.d, "reprise%d.json.gz" % self.n)
        with open(export, "wb") as f:
            f.write(base if isinstance(base, bytes) else gzip.compress(json.dumps(base).encode("utf-8")))
        r = subprocess.run([outillage.PYTHON, "-I", REPRISE, "--base", export, "--extraction", extraction, "--sortie", sortie, *options],
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return sortie

    def serveur(self, base):
        nas = outillage.ServeurNAS(base=base, page=self.page).demarrer()
        self.addCleanup(nas.arreter)
        return nas, nas.admin_fictif()

    def lieux(self, nas, adm):
        return {i: e["v"]["LOCATION"] for i, e in nas.table(adm, "contact").items()}

    def adresse(self, i, lieu):
        return {"ID": i, "CONTACTOWNER_ID": 100 + i, "LOCATION": lieu}

    def test_reprise_suivante_a_partir_de_la_base_du_bureau(self):
        depart = self.reprise(outillage.base_fictive(), self.extraction("Ancienne 1", "Ancienne 2"), "--seq-import", "1-1")
        nas, adm = self.serveur(depart)
        e = nas.table(adm, "contact")["2"]
        self.assertEqual(nas.commit(adm, [{"t": "contact", "id": 2, "bseq": e["s"], "val": dict(e["v"], LOCATION="Changée au bureau")}]).statut, 200)
        suite = self.reprise(adm.get("/api/export").corps, self.extraction("Neuve 1", "Neuve 2"))
        self.assertEqual(self.lieux(*self.serveur(suite)), {"1": "Neuve 1", "2": "Changée au bureau"})

    def test_base_dont_l_import_avait_efface_la_provenance(self):
        """Base importée par une version d'avant : la même version partout, qui tombe par hasard dans la plage notée. Dans le doute, rien de ce que
        contient la base n'est remplacé."""
        base = outillage.base_fictive()
        base["tables"]["contact"] = {"1": {"s": 7, "v": self.adresse(1, "Ancienne 1")}, "2": {"s": 7, "v": self.adresse(2, "Changée au bureau")}}
        base["tables"]["sg_meta"] = {"import": {"s": 7, "v": {"ID": "import", "SEQ_DEBUT": 5, "SEQ_FIN": 9}}}
        for e in base["tables"]["appuser"].values():
            e["s"] = 7
        suite = self.reprise(base, self.extraction("Neuve 1", "Neuve 2", "Neuve 3"))
        self.assertEqual(self.lieux(*self.serveur(suite)), {"1": "Ancienne 1", "2": "Changée au bureau", "3": "Neuve 3"})


if __name__ == "__main__":
    unittest.main()
