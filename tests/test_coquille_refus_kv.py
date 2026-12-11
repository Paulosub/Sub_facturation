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


class MarquesTechniquesBureau(unittest.TestCase):
    """Base neuve : Facturation pose ses marques techniques à l'ouverture ; elles ne partent que du poste d'un profil qui a le droit de les écrire."""

    ENVOIS = "performance.getEntriesByType('resource').filter(e=>/\\/api\\/kv$/.test(e.name)).map(e=>e.responseStatus)"

    def ouvrir(self, profil):
        p = outillage.PosteBureau().demarrer(profil)
        self.addCleanup(p.arreter)
        p.geste("if(!await G.attendre(()=>{ const f=document.getElementById('fx-frame'); try{ return typeof f.contentWindow.goTab==='function'; }"
                "catch(_){ return false; } },30000)) throw new Error('cadre Facturation');")
        return p

    def test_a_l_ouverture_un_collaborateur_n_envoie_rien_qui_lui_soit_refuse(self):
        p = self.ouvrir("collab")
        # absence : 5 s d'observation (l'envoi part 700 ms après l'écriture), arrêtée au premier envoi
        self.assertEqual(outillage.attendre_que(lambda: p.evaluer(self.ENVOIS), bool, 5), [])

    def test_un_chef_de_projet_qui_en_a_le_droit_les_envoie(self):
        p = self.ouvrir("cdp")
        self.assertEqual(outillage.attendre_que(lambda: p.kv("sa_phases_pct_migrated").get("v"), bool, 10), "1")


if __name__ == "__main__":
    unittest.main()
