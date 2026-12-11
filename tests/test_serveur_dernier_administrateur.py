# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Il reste toujours un administrateur capable d'ouvrir une session : une
écriture qui retirerait le dernier (compte désactivé, renommé, supprimé, profil abaissé) est refusée, et dit pourquoi ; si la porte est
fermée quand même (base reprise), la commande locale « --mot-de-passe … --administrateur » la rouvre."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ADM, CDP = outillage.COMPTES_FICTIFS["admin"], outillage.COMPTES_FICTIFS["cdp"]


class DernierAdministrateur(unittest.TestCase):
    def setUp(self):
        self.nas = outillage.ServeurNAS(base="fictive").demarrer()
        self.addCleanup(self.nas.arreter)
        self.adm = self.nas.admin_fictif()

    def ecritures(self):
        """Les quatre façons de retirer l'administrateur ADM."""
        u, k = self.nas.table(self.adm, "appuser")[str(ADM["ID"])]["v"], "user:%d" % ADM["ID"]
        return {"désactivé": {"t": "appuser", "id": ADM["ID"], "val": dict(u, ISENABLED=0)},
                "renommé": {"t": "appuser", "id": ADM["ID"], "val": dict(u, USERID="essai.autre")},
                "supprimé": {"t": "appuser", "id": ADM["ID"], "val": None},
                "collaborateur": {"t": "sgacces", "id": k, "val": {"ID": k, "APPUSER_ID": ADM["ID"], "PROFIL": "collab"}}}

    def test_le_seul_administrateur_ne_peut_pas_etre_retire(self):
        self.nas.donner_profil(self.adm, CDP["ID"], "admin")              # administrateur sans mot de passe : ne peut pas se connecter
        for cas, op in self.ecritures().items():
            r = self.nas.commit(self.adm, [op])
            self.assertEqual(r.statut, 403, cas)
            self.assertIn("dernier administrateur", r.json["msg"], cas)
        self.assertEqual(self.adm.get("/api/session").json["acces"]["profil"], "admin")
        self.assertEqual(self.nas.table(self.adm, "appuser")[str(ADM["ID"])]["v"]["USERID"], ADM["USERID"])

    def test_permis_quand_un_autre_administrateur_peut_se_connecter(self):
        autre = self.nas.compte_actif(self.adm, "cdp", "admin", ip="10.0.0.21")
        self.assertEqual(self.nas.commit(autre, [self.ecritures()["désactivé"]]).statut, 200)
        self.assertEqual(self.adm.get("/api/session").statut, 401)


class CommandeLocale(unittest.TestCase):
    def test_rouvre_la_porte_avec_un_compte_desactive(self):
        base = outillage.base_fictive()
        outillage.enregistrement(base, "appuser", ADM["ID"])["ISENABLED"] = 0
        with outillage.ServeurNAS(base=base) as nas:
            r = nas.commande("--mot-de-passe", ADM["USERID"], entree="%s\n%s\n" % (ADM["mdp"], ADM["mdp"]))
            self.assertNotEqual(r.returncode, 0)                          # sans « --administrateur » : un compte désactivé le reste
            self.assertEqual(nas.client().post("/api/login", {"userid": ADM["USERID"], "password": ADM["mdp"]}).statut, 401)
            adm = nas.admin_fictif()
            self.assertEqual(adm.get("/api/session").json["acces"]["profil"], "admin")


if __name__ == "__main__":
    unittest.main()
