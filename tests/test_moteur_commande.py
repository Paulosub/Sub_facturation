# -*- coding: utf-8 -*-
"""Moteur seul (page DeltaSub.html servie par une copie locale du serveur, base d'essai sans ouverture de session), document « Commande »
d'une soumission : couture (3) la page dans un Chrome sans fenêtre, base fictive. Le document est lu dans la visionneuse de la page (HTML),
jamais dans un PDF."""
import os, shutil, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

STAFF, PERS, PROJET, SOUM, ENTREPRISE = 9921, 9922, 9923, 9924, 9925


def ligne(libelle, format_):
    """Rangée « libellé | champ du collaborateur » d'un modèle de document."""
    return {"data": [{"class": "Text", "ts": [{"class": "TextString", "text": libelle}]},
                     {"class": "Text", "ts": [{"class": "TextField", "s": format_, "f": "Rapport$StringField|staff"}]}]}


def base():
    """Le modèle porte le même défaut que les modèles repris : après « Téléphone », le champ du nom."""
    modele = {"jeu": "1", "type": "devisConfirmationOfOrder", "langue": "fr", "description": "Commande", "report": {
        "reportTitle": "Commande", "reportType": "devisConfirmationOfOrder",
        "pageTemplates": [{"id": "A4", "page": {"w": 210, "h": 297, "l": 20, "t": 20, "r": 15, "b": 20, "pageCells": []}}],
        "sections": [{"name": "Contenu", "pageTemplateId": "A4", "isVisible": True, "bands": [
            {"class": "GridBand", "name": "Collaborateur", "isVisible": True, "sortOrder": 1, "ml": 0, "mt": 0, "rowSpace": 0,
             "cols": [{"pw": 25, "ha": "left", "va": "bottom", "textFont": "smallBold"}, {"pw": 70, "ha": "left", "va": "bottom", "textFont": "small"}],
             "rows": [ligne("Contact", "userName"), ligne("Téléphone", "userName")]}]}]}}
    b = outillage.base_avec(
        project=[{"ID": PROJET, "NUMBER": "88CDE", "TITLE": "Affaire de la commande", "PROJECTSTATECODE": 2}],
        contactowner=[{"ID": PERS, "TYPECODE": 1, "NAME1": "Épreuve", "NAME2": "Anne"}, {"ID": ENTREPRISE, "TYPECODE": 0, "NAME1": "Entreprise fictive SA"}],
        contact=[{"ID": PERS, "CONTACTOWNER_ID": PERS, "PHONENUMBER1": "000 12 34"}, {"ID": ENTREPRISE, "CONTACTOWNER_ID": ENTREPRISE, "NAME1": "Entreprise fictive SA"}],
        devisdocument=[{"ID": SOUM, "PROJECT_ID": PROJET, "USERID": "essai.admin", "BKP": "112", "AWARDINGTEXT": "Démolitions", "VERSION": "Soumission fictive",
                        "VERSIONNUMBER": 1, "STATECODE": 1}],
        soumission=[{"ID": SOUM, "DOCUMENT_ID": SOUM, "PROJECT_ID": PROJET, "etape": "D", "dernierNoeud": "D",
                     "unites": {"D": {"entreprise": {"contactId": ENTREPRISE, "personId": None}, "chapitres": [], "conditions": []}}}])
    b["tables"]["modeledocument"] = {"1/devisConfirmationOfOrder-fr.dpdoc": {"v": modele}}
    return outillage.fiche_liee(b, "admin", STAFF, PERS)


class TelephoneDeLaCommande(unittest.TestCase):
    """Contrat ▸ Documents ▸ Commande : la ligne « Téléphone » donne le numéro du collaborateur, pas son nom."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=base(), env={"DELTASUB_PAGE": "DeltaSub.html"}).demarrer()
        shutil.copy(os.path.join(outillage.RACINE, "DeltaSub.html"), os.path.join(cls.nas.dossier, "app", "DeltaSub.html"))
        cls.nav = outillage.Navigateur().demarrer()
        cls.nav.ouvrir(cls.nas.url + "/")
        cls.nav.poser_gestes()

    @classmethod
    def tearDownClass(cls):
        cls.nav.arreter()
        cls.nas.arreter()

    def test_la_ligne_telephone_donne_le_numero(self):
        texte = self.nav.evaluer("""(async()=>{ const g=window.__geste, $1=(s,t)=>g.attendre(()=>g.trouver(s,t));
          const tr=await $1('.dlg tr','essai.admin'); tr.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); tr.click(); await g.cliquer('.dlg button','OK');
          go('soum');                                                     // décor : l'arbre des modules du moteur seul
          await g.cliquer('#main td','88CDE'); await g.double('#main td','Soumission fictive');
          await g.insister(()=>g.trouver('#main td','Commande'),()=>{ const n=g.trouver('#main .item','Documents')||g.trouver('#main *','Documents'); if(n) n.click(); });
          await g.double('#main td','Commande');
          const t=await g.attendre(()=>{ for(const f of document.querySelectorAll('iframe')){ try{ const x=f.contentDocument.body.innerText; if(/Téléphone/.test(x)) return x; }catch(_){} } return null; });
          return t||document.body.innerText; })()""")
        self.assertIn("000 12 34", texte[-1500:])
        self.assertIn("Épreuve", texte)


if __name__ == "__main__":
    unittest.main()
