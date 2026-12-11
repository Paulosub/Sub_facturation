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

    # -- ce que le poste n'a pas marqué : le serveur le marque au nom de celui qui l'envoie (le chef de projet valide ce qu'il voit marqué) --
    def marques(self, changer, ident="autre"):
        """Enregistré par le collaborateur, puis relu : le PV gardé par le bureau."""
        r = self.enregistrer(self.modifies(ident, changer))
        self.assertEqual(r.statut, 200, r.texte)
        return next(p for p in self.lus() if p["id"] == ident)

    @staticmethod
    def de(element, cle="_a"):
        return ((element.get(cle) or {}).get("u"), bool((element.get(cle) or {}).get("mod")))

    def test_un_changement_sans_marque_est_marque_par_le_serveur(self):
        def remplacer(p):
            p["secs"][0]["lines"] = [{"k": "t", "v": "Texte d'un autre remplacé."}]
        self.assertEqual(self.de(self.marques(remplacer)["secs"][0]["lines"][0]), (MOI["u"], True))
        self.setUp()
        p = self.marques(lambda p: p["secs"][0]["lines"].append({"k": "t", "v": "Ajout muet."}))
        self.assertEqual([self.de(l) for l in p["secs"][0]["lines"]], [(None, False), (MOI["u"], False)])
        self.setUp()
        p = self.marques(lambda p: p["secs"].append(section("03. MUETTE", "Ligne fictive.")))
        self.assertEqual([self.de(s) for s in p["secs"]], [(None, False), (None, False), (MOI["u"], False)])
        self.setUp()
        p = self.marques(lambda p: p["secs"][1].update(t="02. RENOMMÉE"))
        self.assertEqual(self.de(p["secs"][1]), (MOI["u"], True))
        self.setUp()
        p = self.marques(lambda p: p.update(date="2026-12-09", pres={"c211": "A"}))
        self.assertEqual(self.de(p, "_ent")[0], MOI["u"])

    def test_une_marque_au_nom_d_un_autre_est_remise_a_celui_qui_envoie(self):
        p = self.marques(lambda p: (p["secs"][0]["lines"][0].update(v="Changé.", _a=AUTRE), p["secs"][1].update(_sup=AUTRE), p.update(num=7, _ent=AUTRE)))
        self.assertEqual((self.de(p["secs"][0]["lines"][0]), self.de(p["secs"][1], "_sup")[0], self.de(p, "_ent")[0]), ((MOI["u"], True), MOI["u"], MOI["u"]))

    def test_une_marque_a_valider_ne_s_efface_pas(self):
        """Seul le validateur retire une marque : la sienne comme celle d'un autre, suppression demandée comprise."""
        def muet(p):
            p.pop("_ent")
            for s in p["secs"]:
                s.pop("_a", None), s.pop("_sup", None)
                for l in s["lines"]:
                    l.pop("_a", None), l.pop("_sup", None)
        marque = pv("marque", _ent=AUTRE, secs=[section("01. AVANCEMENT", "Changée.", "Barrée.", _a=dict(AUTRE, mod=1)), section("02. DOCUMENTS", "Plan fictif.", _sup=AUTRE)])
        marque["secs"][0]["lines"][0]["_a"], marque["secs"][0]["lines"][1]["_sup"] = dict(MOI, mod=1), AUTRE
        self.pvs.append(marque)
        self.nas.deposer_kv(self.adm, "sa_pv_data", {AFF: {"cfg": {"cfc": ["211"]}, "pvs": self.pvs}})
        self.assertEqual(self.marques(muet, "marque"), marque)

    def test_pv_definitif_dans_une_affaire_qui_n_en_a_aucun(self):
        self.nas.deposer_kv(self.adm, "sa_pv_data", {})
        r = self.enregistrer([pv("neuf", statut="definitif", _par=AUTRE)])
        self.assertEqual((r.statut, "envoi" in r.texte), (403, True), r.texte)
        self.assertEqual(json.loads(self.nas.kv(self.adm, "sa_pv_data")["v"]), {})

    def test_deux_pv_du_meme_identifiant(self):
        self.refuse(self.pvs + [pv("double", statut="definitif"), pv("double")], "double")
        self.refuse(self.pvs + [pv(None, statut="definitif"), pv(None)], "double")
        masque = pv("envoye", statut="definitif", secs=[])                                          # la page montre le premier des deux
        self.refuse([masque] + self.pvs, "double")

    def test_l_auteur_d_un_nouveau_pv_est_celui_qui_l_enregistre(self):
        r = self.enregistrer(self.pvs + [pv("neuf", _par=AUTRE), pv("muet"), pv("sien", _par=dict(MOI, le="2026-12-01T08:00"))])
        self.assertEqual(r.statut, 200, r.texte)
        lus = {p["id"]: p["_par"] for p in self.lus() if p["id"] in ("neuf", "muet", "sien")}
        self.assertEqual({i: (a["u"], a["n"]) for i, a in lus.items()}, dict.fromkeys(("neuf", "muet", "sien"), (MOI["u"], MOI["n"])))
        self.assertEqual(lus["sien"]["le"], "2026-12-01T08:00")

    def test_pv_rendu_comme_le_poste_l_a_envoye(self):
        # ordre des champs compris : la page compare les textes, et un champ déplacé passerait pour la modification d'un autre poste
        neuf = dict(pv("neuf", _par=MOI), _ent=MOI, _a=1)                                 # champs posés après l'auteur, comme le module
        for remarque in ("", "Prochaine séance fictive."):                                          # PV créé, puis modifié
            envoi = self.pvs + [dict(neuf, prochaine=remarque)]
            self.assertEqual(self.enregistrer(envoi).statut, 200)
            self.assertEqual(json.dumps(json.loads(self.nas.kv(self.col, "sa_pv_data")["v"])[AFF]["pvs"]), json.dumps(envoi))


if __name__ == "__main__":
    unittest.main()
