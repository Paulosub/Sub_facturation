# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Droit « chantier » appliqué par le serveur comme par la page
(spec R9 : droits cohérents dans le menu, les écrans et le serveur). La page exige « chantier : écriture » pour classer un document
par phase (sgdocphase) et pour les documents des estimations (sgestimdoc)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

CDP = outillage.COMPTES_FICTIFS["cdp"]
PROJET = 7001
# motif attendu : le refus vient du droit « chantier » (et non d'un autre refus, p. ex. « projet non modifiable »)
REFUS_CHANTIER = (403, "droits", "Chantier (descriptifs, devis, coûts)")


class ChantierEnLectureSeule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nas = cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        adm = cls.adm = nas.admin_fictif()
        st, tl = nas.lier_staff(adm, CDP["ID"]), nas.ids(adm, "timelog")[0]
        # projet du chef de projet (il y a saisi des heures : « ses projets ») ; droit chantier ramené à « lecture »
        r = nas.commit(adm, [
            {"t": "project", "id": PROJET, "bseq": 0, "val": {"ID": PROJET, "NUMBER": "99ESS", "TITLE": "Projet fictif", "STATECODE": 1}},
            {"t": "timelog", "id": tl, "bseq": 0, "val": {"ID": tl, "STAFF_ID": st, "PROJECT_ID": PROJET, "TIMELOGSTATECODE": 0,
                                                          "STARTTIME": "2026-12-01 08:00:00", "ENDTIME": "2026-12-01 09:00:00"}}])
        assert r.statut == 200, r
        nas.donner_droits(adm, "cdp", {"chantier": "lecture"})
        cls.cdp = nas.compte_actif(adm, "cdp", ip="10.0.0.31")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def refus(self, r):
        j = r.json or {}
        return r.statut, j.get("error"), str(j.get("msg") or "")[:len(REFUS_CHANTIER[2])]

    def test_classer_un_document_par_phase_refuse(self):
        r = self.nas.commit(self.cdp, [{"t": "sgdocphase", "id": "depotfichier:1", "bseq": 0,
                                        "val": {"ID": "depotfichier:1", "PROJECT_ID": PROJET, "PHASE": "32"}}])
        self.assertEqual(self.refus(r), REFUS_CHANTIER, r.texte)

    def test_document_d_une_estimation_refuse(self):
        r = self.nas.commit(self.cdp, [{"t": "sgestimdoc", "id": "1/element", "bseq": 0,
                                        "val": {"ID": "1/element", "PROJECT_ID": PROJET, "doc": None}}])
        self.assertEqual(self.refus(r), REFUS_CHANTIER, r.texte)


if __name__ == "__main__":
    unittest.main()
