# -*- coding: utf-8 -*-
"""Facturation ▸ À valider (contrats et factures préparés par un chef de projet) : couture (1) serveur du NAS par HTTP (copie locale, base fictive)
+ couture (3) l'app dans un Chrome sans fenêtre. L'administrateur décide sur ce qu'il a sous les yeux, et la liste ouverte suit les autres postes."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class AValider(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("cdp")).demarrer()
        cls.cdp = cls.p.nas.compte_actif(cls.p.adm, "cdp", ip="10.0.0.31")
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.nav.couper()
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [])

    def proposer(self, montant, *autres):
        """Le chef de projet enregistre son contrat (et d'autres) depuis son poste."""
        self.p.nas.deposer_kv(self.cdp, "sa_contrats", [{"id": "c1", "affaire": "88ESS", "nom": "Client fictif", "hht": montant}, *autres])

    def contrat(self):
        return json.loads(self.p.kv("sa_contrats")["v"])[0]

    def ouvrir(self):
        self.p.ouvrir_par_la_recherche("À valider")
        self.assertIn("88ESS", self.p.texte("88ESS"))

    def test_contrat_change_entre_temps_rien_n_est_valide(self):
        self.proposer(1000)
        outillage.attendre(lambda: "c1" in (self.p.evaluer("localStorage.getItem('sa_contrats')") or ""), 20)   # décor : relevé par le poste
        self.ouvrir()
        self.p.nav.couper("*/api/kv*")                                      # le poste n'a pas encore relevé ce que le chef de projet change maintenant
        vu = self.contrat()["_validation"]["le"]
        outillage.attendre(lambda: datetime.datetime.now().isoformat(timespec="seconds") > vu, 5)
        self.proposer(9000)
        self.p.oublier_les_messages()
        self.p.cliquer("#main button", "Valider")
        self.assertIn("relisez", self.p.message("relisez", 10))
        self.assertEqual(self.contrat()["_validation"]["etat"], "a_valider")
        self.p.nav.couper()                                                 # relevé refait : la décision porte sur la version à jour
        valide = lambda: (self.p.evaluer("(document.querySelector('#main .nx-btn.pri')||{click(){}}).click(), 1"), self.contrat()["_validation"]["etat"])[1]
        self.assertEqual(outillage.attendre_que(valide, lambda e: e == "valide", 20, 1), "valide")
        self.assertEqual(self.contrat()["hht"], 9000)

    def test_la_liste_ouverte_suit_les_autres_postes(self):
        self.proposer(1000)
        outillage.attendre(lambda: "c1" in (self.p.evaluer("localStorage.getItem('sa_contrats')") or ""), 20)
        self.ouvrir()
        self.proposer(1000, {"id": "c2", "affaire": "88ESS", "nom": "Second client fictif", "projet": "Agrandissement fictif"})
        self.assertIn("Agrandissement fictif", self.p.texte("Agrandissement fictif", 15))


if __name__ == "__main__":
    unittest.main()
