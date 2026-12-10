# -*- coding: utf-8 -*-
"""Moteur de l'app sur la base du poste (ouverture locale), annexes d'un contrat du contrôle des coûts : couture (2) serveur du Mac par HTTP
(copie locale, fenêtres simulées) + couture (3) l'app dans un Chrome sans fenêtre, dont les appels au port 7788 vont à cette copie. Le
fichier est ouvert ou montré par le Mac, qui peut d'abord poser une question dans une fenêtre."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def base_contrat_avec_annexe(chemin):
    """Base fictive : un contrôle des coûts avec un contrat fictif et une annexe rangée à « chemin »."""
    return outillage.base_controle_des_couts(contrats=[
        {"id": "c1", "type": "contrat", "numero": "1", "designation": "Contrat", "date": "2026-01-10", "statut": "enTraitement",
         "contactId": None, "lot": {"numero": "211", "texte": "Lot fictif"}, "saisie": "brut", "lignes": [{"cfc": "211", "brut": 100}],
         "conditions": [], "annexes": [{"nom": "Annexe fictive", "chemin": chemin}]}])


class AttenteDuMacPourUneAnnexe(unittest.TestCase):
    """Contrat serveur_mac.md : les routes d'annexes peuvent attendre une réponse dans une fenêtre du Mac ; si la réponse tarde, la page
    affiche « En attente du Mac… Répondez à sa fenêtre s'il en ouvre une. » (elle ne sait pas si une fenêtre est ouverte)."""

    @classmethod
    def setUpClass(cls):
        cls.mac = outillage.ServeurMac(origines=["http://127.0.0.1:%d" % p for p in outillage.PORTS_CONCEPTEUR]).demarrer()
        f = cls.mac.chemin("annexes", "facture.pdf")
        with open(f, "wb") as x:
            x.write(b"%PDF-1.4 fichier fictif")
        cls.app = outillage.App(concepteur=True, base=base_contrat_avec_annexe(f)).demarrer()
        assert cls.app.etat == "pret", cls.app.etat
        cls.app.nav.vers_mac(cls.mac)

    @classmethod
    def tearDownClass(cls):
        cls.app.arreter()
        cls.mac.arreter()

    def montrer_l_annexe(self):
        """Contrôle des coûts ▸ Liste des écritures ▸ Adjudications ▸ double-clic sur le contrat ▸ annexes ▸ la ligne choisie ▸ « Afficher
        l'annexe » (montrer le fichier dans le Finder du Mac)."""
        a = self.app
        a.ouvrir_controle_des_couts()
        a.liste_des_ecritures("Adjudications", "Lot fictif")
        a.geste("await G.insister(()=>G.trouver('.dlg','Contrat n° 1'),()=>G.deuxClics(G.trouver('#main td','Lot fictif')));")
        a.cliquer(".dlg button[title]", "Ouvrir l'annexe")
        a.cliquer(".menu div", "Ouvrir l")
        a.cliquer(".dlg td", "Annexe fictive")
        a.cliquer(".dlg button[title]", "Ouvrir l'annexe")
        a.cliquer(".menu div", "Afficher l")

    def test_le_message_dit_d_attendre_le_mac(self):
        self.mac.retarder(12)                                      # la fenêtre du Mac reste ouverte, sans réponse
        self.montrer_l_annexe()
        bandeau = self.app.message("En attente du Mac", 8)
        self.assertEqual(bandeau, "En attente du Mac… Répondez à sa fenêtre s'il en ouvre une.")


if __name__ == "__main__":
    unittest.main()
