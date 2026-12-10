# -*- coding: utf-8 -*-
"""Coquille SUBGestion 3 en mode bureau face aux refus de POST /api/kv : couture (1) serveur du NAS par HTTP (copie locale, base fictive)
+ couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau.

Contrat (activation.md, « POST /api/kv : refus permanent ou ponctuel ») : réponse 403 {error:"droits", msg, permanent, lecture_seule} ;
la coquille lit « permanent » et traite TOUT 403 error:"droits" comme « annuler sans réessayer » ; le serveur ne donne
« lecture_seule » qu'aux refus permanents (côté serveur : test_serveur_kv.py, RefusDeLEcriture)."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def _contrats_serveur(p):
    return json.loads(p.kv("sa_contrats").get("v") or "null")


class RefusPonctuelKvBureau(unittest.TestCase):
    """Un refus PONCTUEL de /api/kv (ici : un contrat ajouté sous un numéro déjà pris) annule la modification, dit pourquoi, et n'est pas
    renvoyé ; la donnée reste modifiable."""

    DEPART = [{"id": "c90", "affaire": "99REF", "nom": "Client fictif 46"}]

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer()
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", cls.DEPART)
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        # le poste a relevé la liste du serveur (relevé toutes les 5 s)
        outillage.attendre_que(lambda: self.p.evaluer("localStorage.getItem('sa_contrats')"), lambda v: "99REF" in (v or ""), 20)
        self.p.oublier_les_messages()                              # chaque test lit les messages de SA modification

    def enregistrer(self, contrats):
        """Décor : Facturation enregistre cette liste (sa_contrats du poste). Aucun geste ne crée deux contrats du même identifiant : cet état
        vient d'anciennes données."""
        self.p.evaluer("(localStorage.setItem('sa_contrats',%s), true)" % json.dumps(json.dumps(contrats)))

    def test_un_contrat_ajoute_sous_un_numero_deja_pris_est_annule_avec_la_raison(self):
        doublon = self.DEPART + [{"id": "c90", "affaire": "99REF", "nom": "Client fictif 47"}]
        self.enregistrer(doublon)
        msg = self.p.message("double", 15)
        self.assertIn("identifiant en double", msg)
        self.assertIn("modification annulée", msg)
        poste = outillage.attendre_que(lambda: self.p.evaluer("localStorage.getItem('sa_contrats')"),
                                       lambda v: "Client fictif 47" not in (v or ""), 10)
        self.assertNotIn("Client fictif 47", poste or "")

    def test_apres_un_refus_ponctuel_la_modification_suivante_est_enregistree(self):
        doublon = self.DEPART + [{"id": "c90", "affaire": "99REF", "nom": "Client fictif 49"}]
        self.enregistrer(doublon)
        self.assertIn("identifiant en double", self.p.message("double", 15))
        permis = self.DEPART + [{"id": "c91", "affaire": "99REF", "nom": "Client fictif 48"}]
        self.enregistrer(permis)
        vu = outillage.attendre_que(lambda: _contrats_serveur(self.p), lambda v: v == permis, 15)
        self.assertEqual(vu, permis)


if __name__ == "__main__":
    unittest.main()
