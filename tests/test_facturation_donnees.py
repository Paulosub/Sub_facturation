# -*- coding: utf-8 -*-
"""Données de Facturation qui entrent et sortent — couture (3), avec la copie du serveur du Mac (2) pour la sauvegarde : exports CSV, sauvegarde et
restauration, ancienne sauvegarde. Données fictives (affaires 99xxx)."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def sauvegarde(**cles):
    return dict({"_app": "Substances Architectes — Facturation", "_version": 2, "sa_contrats": [], "sa_factures5": []}, **cles)


class _Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = outillage.PageFacturation().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.page.arreter()

    def exporter(self, geste):
        """Texte du fichier que l'export donnerait (frontière du navigateur : le Chrome d'essai refuse les téléchargements, le contenu est
        lu au moment où la page le confie au navigateur)."""
        return self.page.faire("const c0=URL.createObjectURL; let b=null; URL.createObjectURL=x=>{ b=x; return c0.call(URL,x); };"
                               " try{ %s await G.attendre(()=>b); return b ? await b.text() : ''; } finally{ URL.createObjectURL=c0; }" % geste)


class ExportsCsv(_Page):
    FORMULES = ["=1+2\";essai", "@SUM(1+1)", "+1+essai"]

    def test_carnet_d_adresses(self):
        """Une valeur qui commence comme une formule de tableur est précédée d'une apostrophe ; un nombre négatif reste un nombre."""
        ent = [{"id": "e%d" % i, "type": "soc", "nom": n, "comp": ""} for i, n in enumerate(self.FORMULES)]
        adr = [{"id": "a%d" % i, "entId": "e%d" % i, "typ": "Bureau", "npa": "-12.50", "loc": "Essai"} for i in range(len(ent))]
        self.page.ouvrir(None)
        self.page.importer(sauvegarde(sa_adr={"ent": ent, "adr": adr, "seq": 9}))
        self.page.ouvrir_carte("Affaires", "Adresses")
        csv = self.exporter("""await G.cliquer('button[onclick*="adr_out_menu"]'); await G.cliquer('#adr_out_menu div', 'Exporter le tableau');""")
        self.assertIn("\"'=1+2\"\";essai\"", csv)
        self.assertIn("'@SUM(1+1)", csv)
        self.assertIn("'+1+essai", csv)
        self.assertIn(";-12.50;", csv)


class Sauvegarde(_Page):
    def vacances(self):
        self.page.ouvrir_carte("Collaborateurs", "Heures", "Rapport")
        self.page.faire("await G.saisir('#rap_type', 'vac'); await G.saisir('#rap_collab', 'k1');")

    def lire(self):
        return self.page.evaluer("[document.getElementById('rap_hj').value, document.querySelector('#rap_out .rap-init').value]")

    def test_reglages_du_rapport_des_heures(self):
        """Heures par jour et solde de vacances initial, saisis dans Heures · Rapport : dans la sauvegarde du dossier de base, et rendus par
        l'import sur un navigateur neuf."""
        mac = outillage.ServeurMac(origines=(self.page.origine,)).demarrer()
        self.addCleanup(mac.arreter)
        self.page.ouvrir(mac)
        self.page.importer(sauvegarde(sa_collaborateurs=[{"id": "k1", "nom": "Collaborateur Fictif", "statut": "actuel"}]))
        self.vacances()
        self.page.faire("await G.saisir('#rap_hj', '7'); await G.saisir('#rap_out .rap-init', '200');")
        self.assertEqual(self.lire(), ["7", "200.00"])
        self.page.ouvrir_carte("Import / Export")
        self.page.faire("await G.cliquer('.panel.on .home-card', 'Dossier de base');")
        dossier = mac.chemin("sauvegardes")
        noms = outillage.attendre_que(lambda: [n for n in os.listdir(dossier) if n.endswith(".json")], bool, 20)
        with open(os.path.join(dossier, noms[0]), encoding="utf-8") as f:
            copie = json.load(f)
        self.page.accueil()
        self.page.evaluer("(localStorage.clear(), true)")          # décor : navigateur neuf
        self.page.ouvrir(None)
        self.page.importer(copie)
        self.vacances()
        self.assertEqual(self.lire(), ["7", "200.00"])

    def test_ancienne_sauvegarde_en_fractions(self):
        """Sauvegarde du 25.08.2026 (avancements 0.03 = 3 %) importée dans une app déjà ouverte : 3 % et 6 % ; une sauvegarde récente garde
        ses petits pourcentages."""
        f = {"id": "f1", "num": "FA26.01_99TST.AC01", "date": "2026-03-01", "contrat_id": "c1", "_ttc": 100, "phases": {"431a": 0.03, "431b": 0.06}}
        for date, attendu in (("2026-08-25T10:00:00.000Z", {"431a": 3, "431b": 6}), ("2026-12-01T10:00:00.000Z", {"431a": 0.03, "431b": 0.06})):
            self.page.ouvrir(None)
            self.page.importer(sauvegarde(_exportedAt=date, sa_factures5=[f]))
            self.assertEqual(json.loads(self.page.evaluer("localStorage.getItem('sa_factures5')"))[0]["phases"], attendu)


class Accueil(_Page):
    def test_aucune_protection_annoncee(self):
        """L'accueil n'annonce pas une protection qui n'existe pas (cartes « Réservé », « accès réservé », mot de passe) ; les cartes s'ouvrent."""
        self.page.ouvrir(None)
        texte = self.page.evaluer("document.getElementById('panel-home').innerText + [...document.querySelectorAll('#panel-home [title]')].map(e=>e.title)")
        for mot in ("réservé", "protégé", "mot de passe"):
            self.assertNotIn(mot, texte.lower())
        for carte in ("Admin", "Factures", "Cockpit"):
            self.page.ouvrir_carte(carte)
            self.assertTrue(self.page.evaluer("!document.getElementById('panel-home').classList.contains('on')"))

    def test_cockpit_analytique_sans_donnees(self):
        """Base vide : l'écran dit qu'il n'y a pas de données, sans note de fabrication."""
        self.page.ouvrir(None)
        self.page.importer(sauvegarde())
        self.page.ouvrir_carte("Cockpit", "Cockpit analytique")
        self.assertTrue(self.page.affiche("Aucune donnée pour le moment"))
        self.assertFalse(self.page.affiche("Proposition de design"))


if __name__ == "__main__":
    unittest.main()
