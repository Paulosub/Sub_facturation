# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Verrou d'ouverture d'un document (devis, contrôle des coûts, estimation) :
la page le retrouve par son identifiant « <collection>:<document> ». Spec R9 : un profil ne pose un verrou qu'à son nom, sur un document de
ses projets ; il ne prend ni ne gêne celui d'un document qu'il ne voit pas."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C, T = outillage.COMPTES_FICTIFS, "costcontroldocument"
DOC_CACHE, DOC_MIEN = outillage.DOC_CC, 9752                  # document d'une affaire dont le collaborateur n'est pas membre ; le sien


class VerrouDUnCollaborateur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("collab")
        autre = outillage.base_controle_des_couts()
        for t in ("project", T, "costcontrol"):
            outillage.ajouter(b, t, *[e["v"] for e in autre["tables"][t].values()])
        outillage.ajouter(b, T, {"ID": DOC_MIEN, "PROJECT_ID": outillage.PROJET_FH, "VERSION": "Variante fictive", "STATECODE": 1})
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.collab = cls.nas.compte_actif(cls.adm, "collab", ip="10.0.0.95")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def verrou(self, doc):
        return ((self.adm.get("/api/snapshot?t=documentlock").json["tables"].get("documentlock") or {}).get("%s:%s" % (T, doc)) or {})

    def poser(self, client, compte, doc, cle=None, bseq=None, **champs):
        k = cle or "%s:%s" % (T, doc)
        v = dict({"ID": k, "T": T, "DOCUMENT_ID": doc, "USERID": C[compte]["USERID"], "SESSION": "poste-" + compte}, **champs)
        return self.nas.commit(client, [{"t": "documentlock", "id": k, "bseq": self.verrou(doc).get("s") or 0 if bseq is None else bseq,
                                         "val": {a: x for a, x in v.items() if x is not None}}])

    def test_pose_et_leve_le_sien_sur_un_document_de_ses_projets(self):
        self.assertEqual(self.poser(self.collab, "collab", DOC_MIEN).statut, 200)
        e = self.verrou(DOC_MIEN)
        self.assertEqual(e["v"]["USERID"], C["collab"]["USERID"])
        r = self.nas.commit(self.collab, [{"t": "documentlock", "id": "%s:%s" % (T, DOC_MIEN), "bseq": e["s"], "val": None}])
        self.assertEqual(r.statut, 200, r.texte)

    def test_ne_verrouille_pas_un_document_d_une_autre_affaire(self):
        # ni tel quel, ni sans dire de quel document il s'agit, ni en désignant un autre document que celui de l'identifiant
        for champs in ({}, {"T": None}, {"T": None, "DOCUMENT_ID": None}, {"DOCUMENT_ID": DOC_MIEN}):
            r = self.poser(self.collab, "collab", DOC_CACHE, **champs)
            self.assertEqual(r.statut, 403, (champs, r.texte))
        self.assertEqual(self.verrou(DOC_CACHE), {})

    def test_ne_prend_pas_le_verrou_de_l_administrateur(self):
        self.assertEqual(self.poser(self.adm, "admin", DOC_CACHE).statut, 200)
        self.addCleanup(lambda: self.nas.commit(self.adm, [{"t": "documentlock", "id": "%s:%s" % (T, DOC_CACHE), "val": None}]))
        self.assertEqual(self.poser(self.collab, "collab", DOC_CACHE, T=None).statut, 403)
        self.assertEqual(self.verrou(DOC_CACHE)["v"]["USERID"], C["admin"]["USERID"])

    def test_verrou_d_un_document_inexistant_refuse(self):
        for cle, doc in ((None, 999999), ("L2", DOC_MIEN), ("contact:1", 1)):
            self.assertEqual(self.poser(self.collab, "collab", doc, cle=cle, bseq=0).statut, 403, (cle, doc))


if __name__ == "__main__":
    unittest.main()
