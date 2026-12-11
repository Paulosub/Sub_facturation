# -*- coding: utf-8 -*-
"""Spec R5 (aucune injection de script), écrans de la coquille : couture (3) l'app dans un Chrome sans fenêtre, base locale fictive. Identifiants
d'enregistrement et valeurs de champs piégés (une balise <img> qui exécuterait du code) : ils s'affichent en texte, ou pas du tout."""
import datetime, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import PROJET_FH, STAFF_FH

PIEGE = "x-piege-coquille"


def piege(n):
    """Identifiant piégé : il sort de l'attribut HTML où il serait écrit tel quel."""
    return "%d\"'><img src=%s onerror=window.__pirate=1>" % (n, PIEGE)


def base_piegee():
    b, auj = outillage.base_feuille("admin"), datetime.date.today()
    outillage.ajouter(b, "contactowner", {"ID": piege(1), "TYPECODE": 0, "NAME1": "Societe fictive"})
    outillage.ajouter(b, "contact", {"ID": piege(2), "CONTACTOWNER_ID": piege(1), "LOCATION": "Exempleville", "NAME1": "Societe fictive"})
    outillage.ajouter(b, "projectcost", {"ID": piege(3), "STAFF_ID": STAFF_FH, "PROJECT_ID": PROJET_FH, "DATEYEAR": auj.year, "DATEMONTH": auj.month - 1, "DATEDAY": 2,
                                         "QUANTITY": 1, "UNITPRICE": 12, "PROJECTCOSTSTATECODE": 0, "DESCRIPTION": "frais fictif"})
    outillage.ajouter(b, "projecttask", {"ID": piege(4), "PROJECT_ID": PROJET_FH, "STAFF_ID": STAFF_FH, "SUBJECT": "Tache fictive", "PROJECTTASKSTATECODE": 1})
    outillage.ajouter(b, "projectnote", {"ID": piege(5), "PROJECT_ID": PROJET_FH, "SUBJECT": "Note fictive", "CHANGEDDATE": "2026-01-05"})
    outillage.ajouter(b, "staff", {"ID": piege(6), "INITIALS": "EFP", "ISACTIVE": 1, "PERSON_ID": piege(2), "JOININGDATE": "2020-01-01"})
    outillage.inscription(b, piege(7), STAFF_ID=piege(6))
    outillage.ajouter(b, "projectkind", {"ID": piege(8), "NAMEFR": "Genre fictif"})
    for t in ("costestimatedocument", "devisdocument", "costplanningdocument", "costcontroldocument"):
        outillage.ajouter(b, t, {"ID": piege(9), "PROJECT_ID": PROJET_FH, "VERSION": "Document fictif", "VERSIONNUMBER": 1, "STATECODE": 1})
    outillage.ajouter(b, "sgapport", {"ID": piege(10), "GENRE": "apport", "STAFF_ID": STAFF_FH, "PROJECT_ID": PROJET_FH, "DATE": "2026-01-05"})
    # affaire dont le numéro et la désignation sont piégés
    outillage.ajouter(b, "project", {"ID": 9799, "NUMBER": "88PIE<img src=%s onerror=window.__pirate=1>" % PIEGE, "PROJECTSTATECODE": 2,
                                     "TITLE": "Affaire piegee<img src=%s onerror=window.__pirate=1>" % PIEGE})
    outillage.ajouter(b, "projectmember", {"ID": piege(11), "PROJECT_ID": 9799, "TEAMROLECODE": 12, "RESPCONTACT_ID": outillage.PERS_FH, "CONTACT_ID": outillage.PERS_FH})
    return outillage.inscription(b, 9805, PROJECT_ID=9799)


class IdentifiantsPieges(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = outillage.App(concepteur=False, base=base_piegee()).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.app.arreter()

    def setUp(self):
        self.app.ouvrir_ecran("nx-preferences")                     # décor : écran sans donnée, puis repère remis à zéro
        self.app.evaluer("(document.querySelectorAll('.ov,.menu').forEach(x=>x.remove()), window.__pirate=0, true)")

    def controler(self, texte):
        v = self.app.sonde_piege(PIEGE, texte)
        self.assertEqual(v, {"execute": False, "image": False, "texte": True})

    def test_liste_des_adresses(self):
        self.app.ouvrir_par_le_menu("adr-liste")
        self.controler("Societe fictive")

    def test_annuaire_et_fiche(self):
        self.app.ouvrir_ecran("adr-entites")
        self.controler("fictive")

    def test_page_du_projet(self):
        for tuile, texte in (("Frais", "frais fictif"), ("Tâches", "Tache fictive"), ("Notes", "Note fictive")):
            with self.subTest(tuile=tuile):
                self.app.ouvrir_dans_le_projet("88ESS", "Suivi du projet", tuile)
                self.controler(texte)

    def test_situation_des_heures_d_un_projet_choisi(self):
        self.app.ouvrir_par_le_menu("nx-situation")
        self.app.geste("const s=await G.trouve('#sit-p'); s.value='9799'; s.dispatchEvent(new Event('change',{bubbles:true}));")
        self.controler("88PIE<img")

    def test_tous_les_ecrans(self):
        """Balayage : aucun écran du menu n'exécute un identifiant ou une désignation piégés."""
        # décor : go(), l'unique porte de la navigation ; 300 ms d'observation par écran (une balise se voit aussitôt)
        pieges = self.app.geste("const out=[]; for(const v of Object.keys(NX_VIEW).filter(v=>VIEWS[v]&&!/^(fx-|mq-)/.test(v))){ window.__pirate=0; try{ go(v); }catch(_){}"
                                " if(await G.attendre(()=>window.__pirate||document.querySelector('img[src=\"%s\"]'),300)) out.push(v);"
                                " document.querySelectorAll('.ov,.menu').forEach(x=>x.remove()); } return out;" % PIEGE, 300)
        self.assertEqual(pieges, [])


if __name__ == "__main__":
    unittest.main()
