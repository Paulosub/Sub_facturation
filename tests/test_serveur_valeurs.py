# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Valeurs qu'aucun poste n'envoie d'ordinaire et que le serveur refuse (400)
sans rien écrire : un nombre qui n'existe pas en JSON (NaN, Infinity, ou trop grand), qui empêcherait les autres postes de lire la base, et une
fiche dont le champ « ID » n'est pas l'identifiant sous lequel elle est enregistrée (la page écrit d'après ce champ)."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import HEURE_FH

NOMBRES = ("NaN", "Infinity", "-Infinity", "1e999")


class ValeursRefusees(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=outillage.base_controleur()).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.51")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_nombre_impossible_dans_une_inscription_d_heures(self):
        avant = self.nas.table(self.adm, "timelog")
        for n in NOMBRES:
            op = {"t": "timelog", "id": HEURE_FH, "bseq": avant[str(HEURE_FH)]["s"], "val": dict(avant[str(HEURE_FH)]["v"], X="@")}
            r = self.cdp.post("/api/commit", json.dumps({"ops": [op]}).replace('"@"', n).encode("utf-8"))
            self.assertEqual(r.statut, 400, (n, r.texte))
        self.assertEqual(self.nas.table(self.adm, "timelog"), avant)

    def test_nombre_impossible_dans_les_donnees_de_facturation(self):
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "CT-ESSAI", "affaire": "88ESS", "hht": 10}])
        avant = self.nas.kv(self.adm, "sa_contrats")
        for n in NOMBRES:
            r = self.cdp.post("/api/kv", {"k": "sa_contrats", "base": self.nas.kv(self.cdp, "sa_contrats")["ver"],
                                          "v": '[{"id":"CT-ESSAI","affaire":"88ESS","hht":%s}]' % n})
            self.assertEqual(r.statut, 400, (n, r.texte))
        self.assertEqual(self.nas.kv(self.adm, "sa_contrats"), avant)

    def test_nombre_impossible_dans_une_base_importee(self):
        base = outillage.base_avec(project=[{"ID": 1, "NUMBER": "99IMP", "X": "@"}])
        r = self.adm.post("/api/import?remplacer=1", json.dumps(base).replace('"@"', "NaN").encode("utf-8"))
        self.assertEqual(r.statut, 400, r.texte)
        self.assertEqual(self.adm.get("/api/session").statut, 200)                                  # rien n'est remplacé, session gardée

    def test_nombre_impossible_dans_la_facturation_d_une_base_importee(self):
        base = dict(outillage.base_avec(project=[{"ID": 1, "NUMBER": "99IMP"}]), kv={"sa_contrats": '[{"id":"CT-IMP","affaire":"99IMP","hht":NaN}]'})
        r = self.adm.post("/api/import?remplacer=1&facturation=1", json.dumps(base).encode("utf-8"))
        self.assertEqual(r.statut, 400, r.texte)
        self.assertEqual(self.adm.get("/api/session").statut, 200)

    def test_fiche_qui_porte_l_identifiant_d_une_autre(self):
        v = dict(self.nas.table(self.adm, "timelog")[str(HEURE_FH)]["v"], DESCRIPTION="fiche piégée")
        r = self.nas.commit(self.cdp, [{"t": "timelog", "id": 9950, "bseq": 0, "val": dict(v, ID=outillage.HEURE_COLLEGUE_FH)}])
        self.assertEqual((r.statut, "identifiant" in r.texte), (400, True), r.texte)
        self.assertNotIn("9950", self.nas.table(self.adm, "timelog"))
        for val in (dict(v, ID="9950"), {k: x for k, x in v.items() if k != "ID"}):                 # même identifiant en texte ; fiche sans ce champ
            e = self.nas.table(self.adm, "timelog").get("9950") or {}
            self.assertEqual(self.nas.commit(self.cdp, [{"t": "timelog", "id": 9950, "bseq": e.get("s") or 0, "val": val}]).statut, 200)


if __name__ == "__main__":
    unittest.main()
