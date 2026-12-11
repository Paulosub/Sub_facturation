# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, suppression d'une affaire : couture (1) serveur du NAS par HTTP (copie locale, base fictive) +
couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

CHANTIER, HONORAIRES, VIDE, CATALOGUE, PLANNING, CONDITIONS = 9881, 9882, 9883, 9884, 9885, 9886


def base():
    """Affaires sans heures : un contrat d'entreprise signé ; un contrat d'honoraires dans Facturation (posé par le test) ; rien que
    son plan CFC (copié à la création) ; deux affaires ouvertes par erreur, où le test fait puis défait quelque chose."""
    b = outillage.base_avec(
        project=[{"ID": CHANTIER, "NUMBER": "88CHA", "TITLE": "Affaire avec contrat signé", "PROJECTSTATECODE": 2},
                 {"ID": HONORAIRES, "NUMBER": "88HON", "TITLE": "Affaire avec honoraires", "PROJECTSTATECODE": 2},
                 {"ID": VIDE, "NUMBER": "88VID", "TITLE": "Affaire créée par erreur", "PROJECTSTATECODE": 2},
                 {"ID": PLANNING, "NUMBER": "88PLA", "TITLE": "Affaire au planning effacé", "PROJECTSTATECODE": 2},
                 {"ID": CONDITIONS, "NUMBER": "88CGE", "TITLE": "Affaire aux conditions touchées", "PROJECTSTATECODE": 2}],
        projectmember=[{"ID": 98850 + i, "PROJECT_ID": i, "RESPCONTACT_ID": 9875, "TEAMROLECODE": 12} for i in (PLANNING, CONDITIONS)],
        sgcontratent=[{"ID": "%d:essai" % CHANTIER, "PROJECT_ID": CHANTIER, "N": 1, "ETAT": "signe", "HT": 100}],
        projectcatalog=[{"ID": CATALOGUE, "PROJECT_ID": VIDE, "CATALOGTYPECODE": 0, "NAMEFR": "CFC"}],
        projectcatalogpos=[{"ID": 98841, "PROJECTCATALOG_ID": CATALOGUE, "CODE": "2", "TEXT1": "Bâtiment"},
                           {"ID": 98842, "PROJECTCATALOG_ID": CATALOGUE, "CODE": "21", "TEXT1": "Gros œuvre 1"}])
    return outillage.fiche_liee(b, "admin", 9874, 9875)


class SuppressionDUneAffaire(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base()).demarrer()
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [{"id": "c-essai", "affaire": "88HON", "nom": "Client fictif", "signe": True, "hht": 1000}])
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def lire(self, table):
        return set(self.p.nas.table(self.p.adm, table))

    def supprimer(self, titre):
        """Affaires ▸ Liste des affaires ▸ l'affaire ▸ Supprimer."""
        self.p.ouvrir_par_le_menu("affd-gestion")
        self.p.oublier_les_messages()
        self.p.cliquer("#main td", titre)
        self.p.cliquer("#main button", "Supprimer")

    def refusee(self, ident, titre, contenu):
        self.supprimer(titre)
        self.assertIn(contenu, self.p.message("Suppression impossible", 20))
        self.assertIn(str(ident), self.lire("project"))

    def test_refusee_avec_un_contrat_d_entreprise(self):
        self.refusee(CHANTIER, "Affaire avec contrat signé", "contrats d’entreprise")

    def test_refusee_avec_un_contrat_d_honoraires_de_facturation(self):
        self.refusee(HONORAIRES, "Affaire avec honoraires", "contrats d’honoraires")

    def test_affaire_sans_contenu_supprimee_avec_son_plan_cfc(self):
        self.supprimer("Affaire créée par erreur")
        self.assertTrue(self.p.dialogue("Affaire créée par erreur", "Supprimer"), "la question ne nomme pas l'affaire")
        self.assertNotIn(str(VIDE), outillage.attendre_que(lambda: self.lire("project"), lambda p: str(VIDE) not in p, 10))
        self.assertEqual((self.lire("projectcatalog"), self.lire("projectcatalogpos")), (set(), set()))

    def supprimee(self, ident, titre, *tables):
        """La question est posée, l'affaire part, et rien d'elle ne reste dans ces collections."""
        self.supprimer(titre)
        self.assertTrue(self.p.dialogue(titre, "Supprimer", 8), self.p.messages_affiches())
        self.assertNotIn(str(ident), outillage.attendre_que(lambda: self.lire("project"), lambda p: str(ident) not in p, 10))
        for t in tables:
            self.assertEqual([i for i, e in self.p.nas.table(self.p.adm, t).items() if str(e["v"].get("PROJECT_ID")) == str(ident)], [], t)

    def test_planning_cree_puis_efface(self):
        self.p.ouvrir_dans_le_projet("88PLA", "Projet", "Planning du projet")
        self.p.cliquer("#main button", "Créer depuis les phases SIA")
        self.p.message("planning", 10)
        self.refusee(PLANNING, "Affaire au planning effacé", "plannings")         # garde : un planning avec des étapes retient l'affaire
        self.p.ouvrir_dans_le_projet("88PLA", "Projet", "Planning du projet")
        self.p.cliquer("#main button", "Créer")
        self.p.cliquer(".menu div", "Effacer tout le planning")
        self.assertTrue(self.p.dialogue("Effacer tout", "Effacer"))
        self.p.message("Planning effacé", 10)
        self.assertEqual(len(self.lire("sgplanningarch")), 1)                      # garde : la copie automatique existe
        self.supprimee(PLANNING, "Affaire au planning effacé", "sgplanning", "sgplanningarch")

    def test_conditions_generales_touchees_puis_remises(self):
        taper = ("const e=await G.attendre(()=>[...document.querySelectorAll('#main .sgcgm-ed .sgdp-l[contenteditable=plaintext-only]')].find(x=>G.visible(x)&&x.textContent.trim().length>3));"
                 " if(!e) throw new Error('ligne introuvable'); const t=e.textContent; e.focus(); e.textContent=%s; e.dispatchEvent(new InputEvent('input',{bubbles:true})); return t;")
        self.p.ouvrir_dans_le_projet("88CGE", "Chantier", "Conditions générales")
        avant = self.p.geste(taper % "t+'x'")
        base = lambda: (self.p.nas.table(self.p.adm, "sgcgprojet").get(str(CONDITIONS)) or {}).get("v") or {}
        contient = lambda txt: any(b.get("x") == txt for b in base().get("blocs") or [])
        self.assertTrue(outillage.attendre_que(lambda: contient(avant + "x")))
        self.refusee(CONDITIONS, "Affaire aux conditions touchées", "conditions générales")     # garde : des conditions adaptées retiennent l'affaire
        self.p.ouvrir_dans_le_projet("88CGE", "Chantier", "Conditions générales")
        self.p.geste(taper % json.dumps(avant))
        self.assertTrue(outillage.attendre_que(lambda: contient(avant)))
        self.supprimee(CONDITIONS, "Affaire aux conditions touchées", "sgcgprojet")


if __name__ == "__main__":
    unittest.main()
