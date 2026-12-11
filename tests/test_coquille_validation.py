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


class PasEncoreValide(unittest.TestCase):
    """Poste du chef de projet : ce que l'administrateur n'a pas encore validé ne sort pas, et sa décision se voit sans quitter la page."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("cdp")).demarrer()
        cls.p.compte("cdp", "cdp")
        cls.cdp = cls.p.nas.connecter(outillage.COMPTES_FICTIFS["cdp"]["USERID"], outillage.COMPTES_FICTIFS["cdp"]["mdp"], ip="10.0.0.32")
        contrat = {"id": "c1", "affaire": "88ESS", "nom": "Client fictif", "projet": "Essai", "date": "2026-01-15", "hht": 100000, "httc": 108100, "tva": 8.1, "rabais": 0,
                   "frais": 0, "nonord": [], "phases": {"431b": 100}, "detail": {"inputs": {}, "checks": {"ch_chk_ord": True}, "dsets": {}}}
        cls.p.nas.deposer_kv(cls.cdp, "sa_contrats", [contrat])
        cls.p.nas.deposer_kv(cls.cdp, "sa_factures5", [{"id": "f%d" % n, "num": "FA99.0%d_88ESS.AC0%d" % (n, n), "type": "Acompte", "contrat_id": "c1", "statut": "Envoyée",
                                                        "date": "2026-02-02", "_ttc": 1081, "_fttc": 0} for n in (1, 2)])
        cls.p.connecter("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_imprimer_une_offre_est_refuse_comme_telecharger(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Offres d’honoraires")
        cadre = "const D=await G.attendre(()=>{ const f=document.getElementById('fx-frame'); return f&&G.visible(f)&&f.contentDocument; },30000); "
        self.p.geste(cadre + "const b=await G.attendre(()=>[...D.querySelectorAll('#tbody-contrats [onclick^=\"openContratPdf(\"]')].find(G.visible),20000); b.click();")
        for bouton in ("offreModalDownload()", "offreModalPrint()"):
            self.p.geste(cadre + "const b=await G.attendre(()=>[...D.querySelectorAll('[onclick=\"%s\"]')].find(G.visible),20000); b.click();" % bouton)
            self.assertTrue(self.p.dialogue("attend la validation", "OK", 8), bouton)
        self.assertFalse(self.p.geste(cadre + "return !!D.getElementById('__pdfPrintFrame')||!!document.getElementById('__pdfPrintFrame');"))

    def decider(self, ident, decision, **plus):
        L = json.loads(self.p.kv("sa_factures5")["v"])
        v = next(f for f in L if f["id"] == ident)["_validation"]
        r = self.p.adm.post("/api/valider", dict({"k": "sa_factures5", "id": ident, "decision": decision, "le": v["le"]}, **plus))
        self.assertEqual(r.statut, 200, r.texte)

    def test_la_page_factures_suit_la_decision(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        ligne = lambda n: self.p.evaluer("(([...document.querySelectorAll('#main tr')].find(t=>t.textContent.includes('FA99.0%d'))||{}).textContent||'')" % n)
        self.assertIn("À valider", outillage.attendre_que(lambda: ligne(1), lambda t: "À valider" in t, 20))
        self.decider("f1", "valide")
        self.decider("f2", "refuse", motif="montant fictif")
        self.assertNotIn("À valider", outillage.attendre_que(lambda: ligne(1), lambda t: "À valider" not in t, 12))
        self.assertIn("FA99.01", ligne(1))
        self.assertIn("Refusée", outillage.attendre_que(lambda: ligne(2), lambda t: "Refusée" in t, 12))


if __name__ == "__main__":
    unittest.main()
