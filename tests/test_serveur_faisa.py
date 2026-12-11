# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Spec R5 (liens) : adresse d'une source de Parcelle & règlements.
Contrat (activation.md, « POST /api/commit : contrôles ajoutés ») : sgfaisa.SOURCES[].URL vide ou adresse http(s):// sans espace ni
caractère de contrôle, pour TOUS les profils (administrateur compris) ; sinon 403 {"error":"droits","msg":"Parcelle & règlements :
adresse de source non valable (« titre ») …"} et rien n'est écrit."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class AdresseDesSourcesDeFaisabilite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def fiche(self, url, ident):
        return [{"t": "sgfaisa", "id": ident, "bseq": 0,
                 "val": {"ID": ident, "PROJECT_ID": ident, "SOURCES": [{"ID": "s1", "TYPE": "lien", "TITRE": "Règlement fictif",
                                                                        "URL": url}]}}]

    def lue(self, ident):
        snap = self.adm.get("/api/snapshot?t=sgfaisa").json or {}
        return ((snap.get("tables") or {}).get("sgfaisa") or {}).get(str(ident))

    def test_adresse_javascript_refusee_et_rien_n_est_ecrit(self):
        r = self.nas.commit(self.adm, self.fiche("javascript:alert(1)", 880001))
        d = r.json or {}
        self.assertEqual((r.statut, d.get("error")), (403, "droits"), r.texte)
        self.assertIn("adresse de source non valable", d.get("msg", ""))
        self.assertIn("Règlement fictif", d.get("msg", ""))
        self.assertIsNone(self.lue(880001))

    def test_adresse_avec_espace_refusee(self):
        r = self.nas.commit(self.adm, self.fiche("https://exemple.invalid/a b", 880002))
        self.assertEqual((r.statut, (r.json or {}).get("error")), (403, "droits"), r.texte)
        self.assertIn("adresse de source non valable", (r.json or {}).get("msg", ""))
        self.assertIsNone(self.lue(880002))

    def test_adresse_web_admise(self):
        r = self.nas.commit(self.adm, self.fiche("https://exemple.invalid/reglement.pdf", 880003))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertIsNotNone(self.lue(880003))


class FicheDUneAffaireCachee(unittest.TestCase):
    """L'affaire d'une fiche se lit aussi dans son identifiant (fiche par affaire, par document) ou dans son dossier (fichier déposé) : elle ne s'écrit
    pas dans une affaire cachée sous le numéro d'une affaire à soi (R9)."""
    MIENNE, CACHEE, DOC = outillage.PROJET_FH, outillage.PROJET_CC, outillage.DOC_CC

    @classmethod
    def setUpClass(cls):
        b = outillage.fiche_liee(outillage.base_feuille("cdp"), "collab", 9564, 9565)
        outillage.ajouter(b, "projectmember", {"ID": 9912, "PROJECT_ID": cls.MIENNE, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9565, "CONTACT_ID": 9565})
        outillage.ajouter(b, "project", {"ID": cls.CACHEE, "NUMBER": "88CCO", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
        outillage.ajouter(b, "costcontroldocument", {"ID": cls.DOC, "PROJECT_ID": cls.CACHEE, "STATECODE": 1})
        nas = cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = nas.admin_fictif()
        cls.cl = {p: nas.compte_actif(cls.adm, p, ip="10.0.0.5%d" % len(p)) for p in ("cdp", "collab")}

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def ecrire(self, profil, t, ident, **champs):
        r = self.nas.commit(self.cl[profil], [{"t": t, "id": ident, "bseq": 0, "val": dict({"ID": ident, "PROJECT_ID": self.MIENNE}, **champs)}])
        return r.statut, str(ident) in self.nas.table(self.adm, t)

    def fichier(self, profil, affaire, nom, dossier="Construction/Costcontrol/%s/9751/coco/award"):
        d = dossier % affaire
        return self.ecrire(profil, "depotfichier", d + "/" + nom, DOSSIER=d, NOM=nom)

    def test_fiche_de_faisabilite(self):
        self.assertEqual(self.ecrire("collab", "sgfaisa", self.CACHEE, PARCELLE={"NUMERO": "1"}), (403, False))
        self.assertEqual(self.ecrire("collab", "sgfaisatexte", "%d:s1" % self.CACHEE), (403, False))
        self.assertEqual(self.ecrire("collab", "sgfaisa", self.MIENNE), (200, True))

    def test_fichier_depose(self):
        self.assertEqual(self.fichier("collab", self.CACHEE, "a.pdf"), (403, False))
        self.assertEqual(self.fichier("collab", self.CACHEE, "a.pdf", "ProjectDocuments/Documents/%s/Documents/Général"), (403, False))
        d = "Construction/Costcontrol/%s/9751/coco/award"                                           # identifiant chez soi, dossier ailleurs
        self.assertEqual(self.ecrire("collab", "depotfichier", d % self.MIENNE + "/b.pdf", DOSSIER=d % self.CACHEE, NOM="b.pdf"), (403, False))
        self.assertEqual(self.fichier("collab", self.MIENNE, "a.pdf"), (200, True))

    def test_autres_fiches_par_affaire_ou_par_document(self):
        for t, i in (("sgsurfaces", self.CACHEE), ("sgcgprojet", self.CACHEE), ("sgplanning", "%d:projet" % self.CACHEE),
                     ("cocodoc", "%d/overview" % self.DOC), ("sgdocphase", "costcontroldocument:%d" % self.DOC), ("costcontrol", self.DOC)):
            self.assertEqual(self.ecrire("cdp", t, i), (403, False), t)
        self.assertEqual(self.ecrire("cdp", "sgplanning", "%d:projet" % self.MIENNE), (200, True))


if __name__ == "__main__":
    unittest.main()
