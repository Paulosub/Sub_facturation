# -*- coding: utf-8 -*-
"""Listes de Facturation, spec R5 « Aucune injection de script (listes Facturation …) » : couture (3) l'app dans un Chrome sans fenêtre, et
couture (1) serveur du NAS par HTTP pour le poste du bureau. Les contrats, factures et adresses peuvent venir d'un autre poste ou d'un
fichier importé : un nom de client, de projet ou une description qui contient du code s'affiche tel quel, rien n'est exécuté.

Deux ouvertures de la même page : Facturation seule, données arrivées par « Import / Export ▸ Depuis un fichier » ; et son cadre dans
SUBGestion 3, données déposées sur le serveur par un autre poste (la coquille y redessine les listes selon la présentation choisie)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def piege(nom):
    """Texte piégé propre à un champ : trois façons de faire passer un texte pour du code (balise, fin d'attribut, fin de chaîne d'un
    gestionnaire d'événement)."""
    return nom + ' <img src="x-piege" onerror="window.top.__pirate=1">" onmouseover="window.top.__pirate=1"\' + (window.top.__pirate=1) + \''


LARGE = "2600,1200"          # fenêtre assez large pour toutes les colonnes (les listes en masquent quand la place manque)
CONTRAT = {"id": "c'1", "affaire": "88INJ", "projet": piege("Projet fictif"), "nom": piege("Client fictif"), "resp": piege("Responsable"),
           "hht": 1000, "httc": 1081, "tva": 8.1, "date": "2026-01-15"}
FACTURE = {"id": "f'1", "num": "FA26.01_88INJ.AC01", "contrat_id": "c'1", "type": piege("Acompte"), "date": "2026-03-01", "ech": "2099-03-31",
           "_ttc": 540.5, "_fttc": 0, "statut": "Envoyée"}
# facture sans contrat : client et projet saisis dans la facture elle-même
FACTURE_LIBRE = dict(FACTURE, id="f'2", num="FA26.02_88INJ.AC02", contrat_id=None, sansContrat=True, cl_nom=piege("Client libre"),
                     cl_projet=piege("Projet libre"))
CARNET = {"ent": [{"id": "e'1", "type": "S", "nom": piege("Société fictive"), "comp": piege("Complément")}],
          "adr": [{"id": "a'1", "entId": "e'1", "typ": piege("Siège"), "parent": piege("Groupe"), "ad1": piege("Adresse"), "rue": piege("Rue"),
                   "npa": "1000", "loc": piege("Localité"), "tel": piege("Téléphone"), "mail": piege("Courriel"), "cfc": "211",
                   "rem": piege("Remarque"), "statut": piege("Statut"), "props": [], "notes": []}], "seq": 1}


def lire(racine, selecteur):
    """Script de page (« G » = gestes) : texte visible d'une liste, souris passée sur chacun de ses éléments → {texte, execute, balise}."""
    return ("""const D=%s, l=await G.attendre(()=>{ const x=D&&D.querySelector(%s); return G.visible(x)&&x; },15000);
      if(!l) throw new Error('liste introuvable');
      l.querySelectorAll('*').forEach(e=>e.dispatchEvent(new MouseEvent('mouseover',{bubbles:true})));
      return {texte:l.innerText, execute:!!window.top.__pirate, balise:!!D.querySelector('img[src="x-piege"]')};""" % (racine, selecteur))


class ListesPiegees:
    """Mêmes attentes pour les deux ouvertures de Facturation."""

    def verifier(self, vu, *textes):
        self.assertEqual((vu["execute"], vu["balise"]), (False, False), "code exécuté ou balise créée à partir d'une donnée")
        lu = " ".join(vu["texte"].split())
        for t in textes:
            self.assertIn(" ".join(t.split()), lu)

    def test_liste_des_contrats(self):
        self.verifier(self.contrats(), CONTRAT["projet"], CONTRAT["nom"], CONTRAT["resp"])

    def test_liste_des_factures(self):
        self.verifier(self.factures(), CONTRAT["projet"], FACTURE["type"], FACTURE_LIBRE["cl_projet"])


class FacturationSeule(ListesPiegees, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = outillage.PageFacturation(LARGE).demarrer()
        cls.page.ouvrir(None)
        cls.page.importer({"_app": "Substances Architectes — Facturation", "_version": 2, "sa_contrats": [CONTRAT],
                           "sa_factures5": [FACTURE, FACTURE_LIBRE], "sa_adr": CARNET})

    @classmethod
    def tearDownClass(cls):
        cls.page.arreter()

    def contrats(self):
        self.page.ouvrir_carte("Contrats", "Liste des contrats")
        return self.page.faire(lire("document", "'#tbody-contrats'"))

    def factures(self):
        self.page.ouvrir_carte("Factures", "Liste des factures")
        return self.page.faire(lire("document", "'#tbody-factures'"))

    def test_carnet_d_adresses(self):
        self.page.ouvrir_carte("Affaires", "Adresses")
        e, a = CARNET["ent"][0], CARNET["adr"][0]
        self.page.faire("await G.cliquer('.panel.on .rw','Société fictive');")          # l'entité choisie : sa liste d'adresses et leur détail
        vu = self.page.faire(lire("document", "'.panel.on'"))
        self.verifier(vu, e["nom"], e["comp"], a["parent"], a["typ"], a["rue"], a["loc"], a["tel"], a["mail"], a["rem"], a["statut"])


class CadreDuPosteDuBureau(ListesPiegees, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(taille=LARGE).demarrer()
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [CONTRAT])
        cls.p.nas.deposer_kv(cls.p.adm, "sa_factures5", [FACTURE, FACTURE_LIBRE])
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def liste(self, vue, corps):
        self.p.ouvrir_par_le_menu(vue)
        self.p.geste("await G.attendre(()=>{ const f=document.getElementById('fx-frame'), d=f&&f.contentDocument;"
                     " return d&&G.visible(d.querySelector('%s tr')); },20000);" % corps)
        return self.p.geste(lire("document.getElementById('fx-frame').contentDocument", "'%s'" % corps))

    def contrats(self):
        return self.liste("fx-contrats", "#tbody-contrats")

    def factures(self):
        return self.liste("fx-factures", "#tbody-factures")


if __name__ == "__main__":
    unittest.main()
