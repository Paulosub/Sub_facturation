# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). PV de chantier d'un collaborateur (droit « saisie ») : ce qu'il n'a pas
commencé ou ajouté lui-même (PV, section, ligne) ne disparaît que par le validateur, même s'il s'en dit d'abord l'auteur, et un PV envoyé (définitif) ne change plus. Mêmes règles que les boutons du module
(suppression « demandée », barrée à son nom) : le serveur ne s'en remet pas à la page."""
import copy, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

MOI, AUTRE = {"u": "essai.collab", "n": "Essai Collaborateur"}, {"u": "essai.cdp", "n": "Essai Chef de projet"}
AFF = "88ESS"


def section(titre, *lignes, **champs):
    return dict({"t": titre, "lines": [{"k": "t", "v": x} for x in lignes]}, **champs)


def pv(ident, **champs):
    return dict({"id": ident, "num": 1, "statut": "annotation", "secs": [section("01. AVANCEMENT", "Maçonnerie fictive."), section("02. DOCUMENTS", "Plan fictif.")]}, **champs)


class PvDuCollaborateur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=outillage.base_feuille("collab")).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.col = cls.nas.compte_actif(cls.adm, "collab", ip="10.0.0.22")

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def setUp(self):
        self.pvs = [pv("envoye", statut="definitif"), pv("autre"), pv("mien", _par=MOI),
                    pv("ajouts", secs=[section("01. AVANCEMENT", "Maçonnerie fictive."), section("02. SIENNE", "Son ajout.", _a=MOI)])]
        self.nas.deposer_kv(self.adm, "sa_pv_data", {AFF: {"cfg": {"cfc": ["211"]}, "pvs": self.pvs}})

    def enregistrer(self, pvs, ver=None):
        """Le poste du collaborateur enregistre ces PV → réponse du serveur."""
        return self.col.post("/api/kv", {"k": "sa_pv_data", "v": json.dumps({AFF: {"cfg": {"cfc": ["211"]}, "pvs": pvs}}),
                                         "base": ver or self.nas.kv(self.col, "sa_pv_data")["ver"]})

    def lus(self):
        return json.loads(self.nas.kv(self.adm, "sa_pv_data")["v"])[AFF]["pvs"]

    def refuse(self, pvs, mot):
        avant = self.lus()
        r = self.enregistrer(pvs)
        self.assertEqual((r.statut, mot in r.texte), (403, True), r.texte)
        self.assertFalse(r.json["permanent"])                                                       # les modifications suivantes restent envoyées
        self.assertEqual(self.lus(), avant)

    def puis(self, ident, d_abord, ensuite, mot="Suppression"):
        """Deux enregistrements de suite : « d'abord » est accepté, « ensuite » (sur ce que le serveur a gardé) est refusé."""
        self.setUp()
        r = self.enregistrer(self.modifies(ident, d_abord))
        self.assertEqual(r.statut, 200, r.texte)
        L = self.lus()
        ensuite(L, next(p for p in L if p["id"] == ident))
        self.refuse(L, mot)

    def sans(self, ident):
        return [p for p in copy.deepcopy(self.pvs) if p["id"] != ident]

    def modifies(self, ident, changer):
        L = copy.deepcopy(self.pvs)
        changer(next(p for p in L if p["id"] == ident))
        return L

    def test_retirer_un_pv(self):
        self.refuse(self.sans("autre"), "Suppression")
        self.refuse(self.sans("envoye"), "Suppression")
        self.assertEqual(self.enregistrer(self.sans("mien")).statut, 200)

    def test_changer_un_pv_envoye(self):
        self.refuse(self.modifies("envoye", lambda p: p["secs"][0]["lines"].append({"k": "t", "v": "ajout"})), "envoyé")
        self.refuse(self.modifies("envoye", lambda p: p.update(statut="annotation")), "envoyé")

    def test_retirer_une_section(self):
        self.refuse(self.modifies("autre", lambda p: p["secs"].pop(1)), "Suppression")
        self.assertEqual(self.enregistrer(self.modifies("ajouts", lambda p: p["secs"].pop(1))).statut, 200)

    def test_se_dire_l_auteur_ne_donne_pas_le_droit_de_supprimer(self):
        self.puis("autre", lambda p: p.update(_par=MOI), lambda L, p: L.remove(p))
        self.puis("autre", lambda p: p["secs"][1].update(_a=MOI), lambda L, p: p["secs"].pop(1))
        self.puis("autre", lambda p: p["secs"][1].update(t="02. RENOMMÉE", _a=MOI), lambda L, p: p["secs"].pop(1))      # geste permis du module
        self.puis("autre", lambda p: p["secs"][0]["lines"][0].update(v="Texte changé.", _a=MOI), lambda L, p: p["secs"][0]["lines"].pop(0))

    def test_retirer_des_lignes(self):
        self.refuse(self.modifies("autre", lambda p: [x["lines"].clear() for x in p["secs"]]), "Suppression")
        ajout = self.modifies("autre", lambda p: p["secs"][0]["lines"].append({"k": "t", "v": "Son ajout.", "_a": MOI}))
        self.assertEqual(self.enregistrer(ajout).statut, 200)
        self.assertEqual(self.enregistrer(copy.deepcopy(self.pvs)).statut, 200)                     # son propre ajout, pas encore validé
        self.assertEqual(self.lus(), self.pvs)

    def test_gestes_du_module_permis(self):
        def gestes(p):
            p["secs"][0].update(t="01. GROS ŒUVRE", _a=MOI)                                         # renommée
            p["secs"][1]["_sup"] = MOI                                                              # suppression demandée
            p["secs"].insert(1, section("211", "Nouvelle section.", _a=MOI))
        r = self.enregistrer(self.modifies("autre", gestes))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(self.enregistrer(self.lus() + [pv("neuf", _par=MOI)]).statut, 200)


if __name__ == "__main__":
    unittest.main()
