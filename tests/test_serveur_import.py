# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Import d'une base dans la base du bureau (nas/LISEZMOI.md : « Export
manuel : base complète + données Facturation » ; « un administrateur connecté peut aussi remplacer la base depuis l'app ») : l'import ne
ferme jamais la porte à tous les administrateurs et ne perd pas en silence les données de Facturation du fichier."""
import gzip, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ADM = outillage.COMPTES_FICTIFS["admin"]


class ImportDUneBase(unittest.TestCase):
    def setUp(self):
        self.nas = outillage.ServeurNAS(base=outillage.base_avec(project=[{"ID": 1, "NUMBER": "99ESS"}])).demarrer()
        self.addCleanup(self.nas.arreter)
        self.adm = self.nas.admin_fictif()

    def importer(self, base):
        return self.adm.post("/api/import?remplacer=1", gzip.compress(json.dumps(base).encode("utf-8")))

    def profil(self, client):
        return ((client.get("/api/session").json or {}).get("acces") or {}).get("profil")

    def test_fichier_vide_ou_sans_compte_refuse(self):
        sans_compte = {"format": "deltasub-base", "tables": {"project": {"2": {"v": {"ID": 2, "NUMBER": "99AUT"}}}}}
        desactives = outillage.base_fictive()
        for e in desactives["tables"]["appuser"].values():
            e["v"]["ISENABLED"] = 0
        for base in ({"tables": {}}, {"tables": {"appuser": {str(ADM["ID"]): {"USERID": ADM["USERID"]}}}}, sans_compte, desactives):
            r = self.importer(base)
            self.assertEqual(r.statut, 400, r.texte)
        self.assertEqual(self.profil(self.adm), "admin")                       # session et base d'avant gardées
        self.assertIn("1", self.adm.get("/api/snapshot?t=project").json["tables"]["project"])


    def test_base_sans_profils_garde_l_administrateur_qui_importe(self):
        self.assertEqual(self.importer(outillage.base_fictive()).statut, 200)   # mêmes comptes, aucun profil enregistré
        cl = self.nas.connecter(ADM["USERID"], ADM["mdp"])
        self.assertEqual(self.profil(cl), "admin")
        self.assertEqual(cl.get("/api/comptes").statut, 200)

    def test_base_ou_aucun_administrateur_ne_resterait_refusee(self):
        # ni son compte, ni aucun autre administrateur qui ait un mot de passe ici : expliqué, rien n'est remplacé
        base = outillage.base_fictive()
        del base["tables"]["appuser"][str(ADM["ID"])]
        r = self.importer(base)
        self.assertEqual(r.statut, 400, r.texte)
        self.assertIn("administrateur", r.json["error"])
        self.assertEqual(self.profil(self.adm), "admin")
        self.assertEqual(self.nas.commit(self.adm, [{"t": "project", "id": 3, "val": {"ID": 3, "NUMBER": "99SUI"}}]).statut, 200)
        self.assertEqual(set(self.adm.get("/api/snapshot?t=project").json["tables"]["project"]), {"1", "3"})


    def test_un_enregistrement_absent_du_fichier_n_est_pas_recree_par_une_page_ouverte(self):
        """La page ouverte avant l'import a encore la fiche ; la modifier ne la recrée pas : conflit. Les relevés la lui retirent, à un collaborateur aussi."""
        fichier = outillage.base_feuille("collab")
        heure = dict(outillage.enregistrement(fichier, "timelog", outillage.HEURE_FH), ID=9941)
        self.assertEqual(self.importer(fichier).statut, 200)
        adm = self.nas.admin_fictif()
        col = self.nas.compte_actif(adm, "collab", ip="10.0.0.91")
        self.assertEqual(self.nas.commit(adm, [{"t": "timelog", "id": 9941, "val": heure}, {"t": "project", "id": 9942, "val": {"ID": 9942, "NUMBER": "99NEU"}}]).statut, 200)
        pages = {"adm": adm.get("/api/snapshot").json, "col": col.get("/api/snapshot").json}
        self.assertTrue(all("9941" in d["tables"]["timelog"] for d in pages.values()))
        fichier = json.loads(gzip.decompress(adm.get("/api/export").corps))
        del fichier["tables"]["timelog"]["9941"], fichier["tables"]["project"]["9942"]
        self.assertEqual(adm.post("/api/import?remplacer=1", gzip.compress(json.dumps(fichier).encode("utf-8"))).statut, 200)
        adm = self.nas.connecter(ADM["USERID"], ADM["mdp"])
        col = self.nas.connecter(outillage.COMPTES_FICTIFS["collab"]["USERID"], outillage.COMPTES_FICTIFS["collab"]["mdp"], ip="10.0.0.91")
        for cl, page in ((adm, "adm"), (col, "col")):
            lu = pages[page]["tables"]["timelog"]["9941"]
            r = self.nas.commit(cl, [{"t": "timelog", "id": 9941, "bseq": lu["s"], "val": dict(lu["v"], DESCRIPTION="modifiée après l'import")}])
            self.assertEqual(r.statut, 409, r.texte)
            self.assertIsNone(cl.get("/api/changes?since=%d" % pages[page]["seq"]).json["tables"]["timelog"]["9941"]["v"])
            self.assertNotIn("9941", cl.get("/api/snapshot?t=timelog").json["tables"]["timelog"])
        self.assertGreater(min(self.nas.ids(adm, "project")), 9942)                                  # son numéro ne ressert pas pour une autre affaire

    # -- données de Facturation du fichier (« kv » de l'export) --
    CONTRATS, LIENS = [{"id": "C1", "affaire": "99ESS", "_validation": {"etat": "a_valider"}}], {"C1": "1"}

    def exporter(self):
        """Export complet de la base, avec un contrat et son lien au projet."""
        self.nas.deposer_kv(self.adm, "sa_contrats", self.CONTRATS)
        self.nas.deposer_kv(self.adm, "sg3_liens", self.LIENS)
        return json.loads(gzip.decompress(self.adm.get("/api/export").corps))

    def test_facturation_du_fichier_rendue_a_une_base_neuve(self):
        fichier = self.exporter()
        fichier["kv"]["cle_inconnue"] = "x"
        with outillage.ServeurNAS(base=fichier) as neuf:                       # commande locale --importer-base
            adm = neuf.admin_fictif()
            lus = {k: json.loads(v["v"]) for k, v in adm.get("/api/kv?since=0").json["items"].items()}
        self.assertEqual({k: ([c["id"] for c in v] if k == "sa_contrats" else v) for k, v in lus.items()}, {"sa_contrats": ["C1"], "sg3_liens": self.LIENS})

    def test_facturation_du_bureau_jamais_remplacee_sans_le_demander(self):
        # la reprise de la base de gestion (export, fusion, import) ne doit pas effacer les contrats faits entre-temps : gardés, et dit
        fichier, autres = self.exporter(), [{"id": "C2", "affaire": "99ESS"}]
        self.nas.deposer_kv(self.adm, "sa_contrats", autres)
        self.nas.deposer_kv(self.adm, "sg3_liens", {})
        r = self.importer(fichier)
        self.assertEqual(r.json.get("facturation"), {"reprises": ["sg3_liens"], "gardees": ["sa_contrats"]})
        adm = self.nas.connecter(ADM["USERID"], ADM["mdp"])
        self.assertEqual(json.loads(self.nas.kv(adm, "sa_contrats")["v"]), autres)
        self.assertEqual(json.loads(self.nas.kv(adm, "sg3_liens")["v"]), self.LIENS)
        # demandé : contrats du fichier rétablis
        r = adm.post("/api/import?remplacer=1&facturation=1", gzip.compress(json.dumps(fichier).encode("utf-8")))
        self.assertEqual(r.json.get("facturation"), {"reprises": ["sa_contrats"], "gardees": []})
        adm = self.nas.connecter(ADM["USERID"], ADM["mdp"])
        self.assertEqual([c["id"] for c in json.loads(self.nas.kv(adm, "sa_contrats")["v"])], ["C1"])


if __name__ == "__main__":
    unittest.main()
