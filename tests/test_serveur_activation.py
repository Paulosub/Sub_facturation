# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Première connexion par code d'activation (spec R2, décision 3 de
Paulo). Contrat (activation.md, « Première connexion d'un collaborateur » et « Limites d'essais ») : code à usage unique, valable 7 jours,
affiché une fois ; nom inconnu, code faux, échu ou annulé : même réponse 401 « code » ; essais limités par adresse (10) et par compte
(5) ; compte désactivé : aucun code ; mot de passe oublié : l'ancien vaut jusqu'à l'emploi du code, puis est remplacé."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

MDP, AUTRE_MDP = "Pluie-Verte-2026", "Neige-Bleue-2026"
CODE_FAUX = "ABCD-EFGH-JKLM"


class _Activation(unittest.TestCase):
    """Un serveur par classe ; un compte neuf (sans mot de passe) et une adresse neuve par essai : les échecs sont comptés par compte et
    par adresse."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def compte(self, actif=True):
        """Nouveau compte fictif → (ID, nom d'utilisateur)."""
        type(self).n += 1
        u = "essai.code%d" % self.n
        return self.nas.creer_compte(self.adm, u, "Essai Code %d" % self.n, "E%d" % self.n, actif), u

    def adresse(self):
        type(self).n += 1
        return "10.0.1.%d" % self.n

    def activer(self, userid, code, mdp=MDP, confirm=None, ip=None):
        """POST /api/activation depuis la page de connexion → (Reponse, client)."""
        cl = self.nas.client(ip=ip or self.adresse())
        return cl.post("/api/activation", {"userid": userid, "code": code, "new": mdp, "confirm": mdp if confirm is None else confirm}), cl

    def connexion(self, userid, mdp, ip=None):
        return self.nas.client(ip=ip or self.adresse()).post("/api/login", {"userid": userid, "password": mdp, "override": True})

    def refus(self, r, statut=401, erreur="code"):
        self.assertEqual((r.statut, (r.json or {}).get("error")), (statut, erreur), r.texte)

    def etat(self, ident):
        return next(c for c in self.adm.get("/api/comptes").json["comptes"] if c["ID"] == ident)


class CodeDActivation(_Activation):
    def test_le_code_ouvre_la_session_et_pose_le_mot_de_passe_choisi(self):
        i, u = self.compte()
        r, cl = self.activer(u, self.nas.code_activation(self.adm, i))
        self.assertEqual(r.statut, 200, r.texte)
        self.assertEqual(cl.get("/api/session").json["user"]["USERID"], u)
        self.assertEqual(self.connexion(u, MDP).statut, 200)

    def test_un_code_ne_sert_qu_une_fois(self):
        i, u = self.compte()
        code = self.nas.code_activation(self.adm, i)
        self.assertEqual(self.activer(u, code)[0].statut, 200)
        r, cl = self.activer(u, code, AUTRE_MDP)
        self.refus(r)
        self.assertEqual(cl.cookies, {})
        self.assertEqual(self.connexion(u, MDP).statut, 200)          # le mot de passe choisi la première fois vaut toujours

    def test_code_faux_et_compte_inconnu_meme_reponse(self):
        i, u = self.compte()
        self.nas.code_activation(self.adm, i)
        faux, inconnu = self.activer(u, CODE_FAUX)[0], self.activer("personne.inconnue", CODE_FAUX)[0]
        self.refus(faux)
        self.assertEqual((inconnu.statut, inconnu.texte), (faux.statut, faux.texte))

    def test_un_compte_sans_code_ne_s_active_pas(self):
        self.refus(self.activer(self.compte()[1], CODE_FAUX)[0])

    def test_un_nouveau_code_remplace_le_precedent(self):
        i, u = self.compte()
        ancien, nouveau = self.nas.code_activation(self.adm, i), self.nas.code_activation(self.adm, i)
        self.refus(self.activer(u, ancien)[0])
        self.assertEqual(self.activer(u, nouveau)[0].statut, 200)

    def test_un_code_annule_ne_vaut_plus_rien(self):
        i, u = self.compte()
        code = self.nas.code_activation(self.adm, i)
        r = self.adm.post("/api/activation/annuler", {"appuser_id": str(i)})
        self.assertEqual((r.statut, r.json.get("annule")), (200, True), r.texte)
        self.refus(self.activer(u, code)[0])

    def test_le_code_d_un_autre_compte_est_refuse(self):
        i, _ = self.compte()
        self.refus(self.activer(self.compte()[1], self.nas.code_activation(self.adm, i))[0])

    def test_la_saisie_ignore_casse_espaces_et_tirets(self):
        i, u = self.compte()
        code = self.nas.code_activation(self.adm, i)
        self.assertRegex(code, r"^[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}$")       # sans I, O, 0 ni 1
        self.assertEqual(self.activer(u, " " + code.lower().replace("-", " "))[0].statut, 200)

    def test_mot_de_passe_refuse_le_code_reste_valable(self):
        i, u = self.compte()
        code = self.nas.code_activation(self.adm, i)
        self.refus(self.activer(u, code, "court")[0], 400, "new")
        self.refus(self.activer(u, code, MDP, AUTRE_MDP)[0], 400, "new")              # deux saisies différentes
        self.refus(self.activer(u, code, "motdepasse")[0], 400, "faible")
        self.assertEqual(self.activer(u, code)[0].statut, 200)

    def test_le_code_n_est_montre_qu_une_fois(self):
        i, _ = self.compte()
        code = self.nas.code_activation(self.adm, i)
        e = self.etat(i)
        self.assertEqual((e["etat"], e["mot_de_passe"], e["code"]["par"]), ("code", False, "essai.admin"))
        for chemin in ("/api/comptes", "/api/journal?n=200"):
            self.assertNotIn(code, self.adm.get(chemin).texte, chemin)

    def test_code_cree_par_un_administrateur_seulement(self):
        i, _ = self.compte()
        cdp = self.nas.compte_actif(self.adm, "cdp", ip=self.adresse())
        self.refus(cdp.post("/api/activation/code", {"appuser_id": str(i)}), 403, "droits")
        self.refus(self.nas.client().post("/api/activation/code", {"appuser_id": str(i)}), 401, "session")
        self.assertEqual(self.etat(i)["etat"], "aucun")


class CompteDesactive(_Activation):
    def test_aucun_code_pour_un_compte_desactive(self):
        i, _ = self.compte(actif=False)
        self.refus(self.adm.post("/api/activation/code", {"appuser_id": str(i)}), 409, "inactif")

    def test_un_code_recu_avant_la_desactivation_ne_vaut_plus(self):
        i, u = self.compte()
        code = self.nas.code_activation(self.adm, i)
        e = self.adm.get("/api/snapshot?t=appuser").json["tables"]["appuser"][str(i)]
        r = self.nas.commit(self.adm, [{"t": "appuser", "id": i, "bseq": e["s"], "val": dict(e["v"], ISENABLED=0)}])
        self.assertEqual(r.statut, 200, r.texte)
        self.refus(self.activer(u, code)[0])


class MotDePasseOublie(_Activation):
    """Mot de passe oublié : l'administrateur crée un nouveau code ; l'ancien mot de passe reste valable jusqu'à son emploi."""

    def test_l_ancien_mot_de_passe_vaut_jusqu_a_l_emploi_du_code_puis_est_remplace(self):
        i, u = self.compte()
        self.nas.activer(u, self.nas.code_activation(self.adm, i), MDP, ip=self.adresse())
        code = self.nas.code_activation(self.adm, i)
        ailleurs = self.nas.connecter(u, MDP, ip=self.adresse())                      # code pas encore employé : l'ancien vaut
        r, cl = self.activer(u, code, AUTRE_MDP)
        self.assertEqual(r.statut, 200, r.texte)
        self.refus(self.connexion(u, MDP), 401, "login")
        self.assertEqual(cl.get("/api/session").statut, 200)
        vu = ailleurs.get("/api/session")                                             # session ouverte avec l'ancien : fermée
        self.assertEqual((vu.statut, vu.json.get("reason")), (401, "mdp"), vu.texte)


class SeptJours(_Activation):
    """Le code vaut 7 jours (horloge du serveur avancée, même base)."""

    def test_code_accepte_le_sixieme_jour_refuse_apres_le_septieme(self):
        (i, u), (j, v) = self.compte(), self.compte()
        c1, c2 = self.nas.code_activation(self.adm, i), self.nas.code_activation(self.adm, j)
        self.assertEqual(self.adm.get("/api/comptes").json["code_jours"], 7)
        self.nas.redemarrer(avance_jours=6)
        self.assertEqual(self.activer(u, c1)[0].statut, 200)
        self.nas.redemarrer(avance_jours=8)
        self.refus(self.activer(v, c2)[0])


class LimitesDEssais(_Activation):
    """Attente imposée après 5 échecs sur un compte, ou 10 depuis une adresse : même le bon code attend."""

    def bloque(self, r):
        self.refus(r, 429, "trop")
        self.assertTrue(0 < r.json["attente"] <= 60, r.texte)
        self.assertIn("Trop d'essais", r.json["msg"])

    def test_cinq_codes_faux_sur_un_compte_depuis_des_adresses_differentes(self):
        i, u = self.compte()
        code = self.nas.code_activation(self.adm, i)
        for _ in range(5):
            self.refus(self.activer(u, CODE_FAUX)[0])
        self.bloque(self.activer(u, code)[0])

    def test_dix_codes_faux_depuis_une_adresse_sur_des_comptes_differents(self):
        i, u = self.compte()
        code, ip = self.nas.code_activation(self.adm, i), self.adresse()
        for k in range(10):
            self.refus(self.activer("inconnu.%d" % k, CODE_FAUX, ip=ip)[0])
        self.bloque(self.activer(u, code, ip=ip)[0])
        self.assertEqual(self.activer(u, code)[0].statut, 200)          # une autre adresse n'est pas bloquée


if __name__ == "__main__":
    unittest.main()
