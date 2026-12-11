# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, deux postes sur la même fiche : couture (1) serveur du NAS par HTTP (copie locale, base fictive) +
couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. L'autre poste écrit par HTTP, avec la version qu'il a
lue. Règle (en-tête du serveur du NAS) : « personne n'écrase le travail d'un autre sans le savoir »."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ENTITE, ADRESSE, PROJET = 9871, 9872, 9873


class DeuxPostes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.fiche_liee(cls.base(), "admin", 9874, 9875)).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def serveur(self, table, ident):
        """Enregistrement du serveur → {"s": version, "v": valeur}."""
        return self.p.nas.table(self.p.adm, table)[str(ident)]

    def autre_poste(self, table, ident, **champs):
        """L'autre poste enregistre ces champs ; attend que la page ait relevé la modification."""
        e = self.serveur(table, ident)
        r = self.p.nas.commit(self.p.adm, [{"t": table, "id": ident, "bseq": e["s"], "val": dict(e["v"], **champs)}])
        self.assertEqual(r.statut, 200, r.texte)
        k, v = list(champs.items())[0]
        # décor : relevé de l'autre poste arrivé dans la copie de la page (rien ne le montre à l'écran, une fenêtre est ouverte)
        outillage.attendre(lambda: self.p.evaluer("(DS.get(%s,%d)||{})[%s]" % (json.dumps(table), ident, json.dumps(k))) == v, 20,
                           message="modification de l'autre poste pas relevée")


class FicheModifieeAilleursPendantLaSaisie(DeuxPostes):
    """Fenêtre ouverte sur une fiche ; un autre poste change un autre champ, la page l'a relevé ; OK n'écrase pas ce changement : conflit
    signalé, rien n'est enregistré."""

    @staticmethod
    def base():
        return outillage.base_avec(
            contactowner=[{"ID": ENTITE, "TYPECODE": 2, "NAME1": "Entité fictive SA"}],
            contact=[{"ID": ADRESSE, "CONTACTOWNER_ID": ENTITE, "ADDRESSTYPECODE": 1, "STREET": "Rue Ancienne 1", "POSTALCODE": "1000",
                      "LOCATION": "Exempleville", "PHONENUMBER1": "000 00 00"}],
            project=[{"ID": PROJET, "NUMBER": "88DPO", "TITLE": "Affaire à deux postes", "PROJECTSTATECODE": 2}])

    def test_adresse(self):
        self.p.ouvrir_par_le_menu("adr-liste")
        self.p.geste("await G.droit('#main td','Entité fictive SA'); await G.cliquer('.menu div','Modifier l’adresse');"
                     " await G.saisir('.dlg [data-k=STREET]','Rue Neuve 2');")
        self.autre_poste("contact", ADRESSE, PHONENUMBER1="111 11 11")
        self.assertTrue(self.p.dialogue("Editer l’adresse", "OK"))
        self.assertIn("entre-temps", self.p.message("entre-temps"))
        v = self.serveur("contact", ADRESSE)["v"]
        self.assertEqual((v["PHONENUMBER1"], v["STREET"]), ("111 11 11", "Rue Ancienne 1"))

    def test_affaire(self):
        self.p.ouvrir_par_le_menu("affd-gestion")
        self.p.geste("await G.double('#main td','Affaire à deux postes'); const d=await G.trouve('.dlg','88DPO');"
                     " const i=[...d.querySelectorAll('input')].find(x=>x.value==='Affaire à deux postes');"
                     " i.value='Titre changé ici'; i.dispatchEvent(new Event('input',{bubbles:true}));")
        self.autre_poste("project", PROJET, NUMBER="88DPX")
        self.p.oublier_les_messages()
        self.p.geste("const d=await G.trouve('.dlg','88DPO'); const b=[...d.querySelectorAll('button.pri')].pop(); b.click();")
        self.assertIn("entre-temps", self.p.message("entre-temps"))
        v = self.serveur("project", PROJET)["v"]
        self.assertEqual((v["NUMBER"], v["TITLE"]), ("88DPX", "Affaire à deux postes"))


class ControleDesCoutsModifieAilleursFenetreOuverte(DeuxPostes):
    """Fenêtre d'une écriture ouverte dans un contrôle des coûts ; un autre poste (qui a déverrouillé le document) enregistre pendant ce temps :
    OK n'écrase pas tout le document, le conflit est signalé."""

    @staticmethod
    def base():
        return outillage.base_controle_des_couts(positions=[{"cfc": "211", "texte": "Position fictive"}], mutations=[{
            "id": "m1", "numero": 1, "date": "2026-01-15", "type": "variation", "code": "M2", "genreTexte": "Plus-value", "statut": "valide",
            "ttc": 100, "remarque": "mutation fictive", "destination": {"cfc": "211", "contactId": None}}])

    def test_l_enregistrement_de_l_autre_poste_est_garde(self):
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Mutations", "mutation fictive")
        self.p.geste("await G.droit('#main td','mutation fictive'); await G.cliquer('.menu div','Éditer l’écriture'); await G.trouve('.dlg button','OK');")
        m = self.serveur("costcontrol", outillage.DOC_CC)["v"]["mutations"][0]
        self.autre_poste("costcontrol", outillage.DOC_CC, marque_essai=1, mutations=[m, dict(m, id="m2", numero=2, remarque="autre poste")])
        self.p.cliquer(".dlg button", "OK")
        self.assertIn("entre-temps", self.p.message("entre-temps"))
        self.assertEqual([x["id"] for x in self.serveur("costcontrol", outillage.DOC_CC)["v"]["mutations"]], ["m1", "m2"])


class ParcelleModifieeAilleursPendantLaSaisie(DeuxPostes):
    """Parcelle & règlements : la personne écrit la conclusion (l'écran ne se redessine pas sous elle) pendant qu'un autre poste ajoute une
    contrainte ; la conclusion n'efface pas la contrainte."""

    @staticmethod
    def base():
        return outillage.base_avec(project=[{"ID": PROJET, "NUMBER": "88DPO", "TITLE": "Affaire à deux postes", "PROJECTSTATECODE": 2}],
                                   sgfaisa=[{"ID": PROJET, "PROJECT_ID": PROJET, "PARCELLE": {"COMMUNE": "Exempleville"}, "SOURCES": [], "CONTRAINTES": [],
                                             "CONCLUSION": "Conclusion d’avant"}])

    def test_la_contrainte_de_l_autre_poste_est_gardee(self):
        # décor : écran demandé directement (sa tuile n'apparaît que pour un projet relié à un contrat de faisabilité)
        self.p.ouvrir_ecran("nx-faisa", str(PROJET))
        self.p.geste("const t=await G.attendre(()=>document.getElementById('sg-fz-conc')); t.focus(); t.value='Conclusion écrite ici';")
        self.autre_poste("sgfaisa", PROJET, CONTRAINTES=[{"ID": "x1", "TITRE": "Contrainte fictive de l’autre poste"}])
        self.p.geste("const t=document.getElementById('sg-fz-conc'); t.dispatchEvent(new Event('change',{bubbles:true})); t.blur();")
        self.assertIn("entre-temps", self.p.message("entre-temps"))
        v = self.serveur("sgfaisa", PROJET)["v"]
        self.assertEqual(([c["ID"] for c in v["CONTRAINTES"]], v["CONCLUSION"]), (["x1"], "Conclusion d’avant"))
        self.assertIn("Contrainte fictive de l’autre poste", self.p.texte("Contrainte fictive de l’autre poste"))      # version à jour affichée
        # reprise de la saisie sur cette version : enregistrée
        self.p.geste("const t=document.getElementById('sg-fz-conc'); t.focus(); t.value='Conclusion reprise'; t.dispatchEvent(new Event('change',{bubbles:true}));")
        vu = outillage.attendre_que(lambda: self.serveur("sgfaisa", PROJET)["v"], lambda v: v["CONCLUSION"] == "Conclusion reprise", 8)
        self.assertEqual(([c["ID"] for c in vu["CONTRAINTES"]], vu["CONCLUSION"]), (["x1"], "Conclusion reprise"))


class PlusieursEnregistrementsDuMemePoste(DeuxPostes):
    """Garde : les enregistrements successifs du même poste, sans autre poste, ne sont jamais pris pour un conflit."""

    @staticmethod
    def base():
        return FicheModifieeAilleursPendantLaSaisie.base()

    def test_deux_modifications_de_suite(self):
        self.p.ouvrir_par_le_menu("adr-liste")
        for rue in ("Rue Neuve 2", "Rue Neuve 3"):
            self.p.geste("await G.droit('#main td','Entité fictive SA'); await G.cliquer('.menu div','Modifier l’adresse');"
                         " await G.saisir('.dlg [data-k=STREET]',%s);" % json.dumps(rue))
            self.assertTrue(self.p.dialogue("Editer l’adresse", "OK"))
            vu = outillage.attendre_que(lambda: self.serveur("contact", ADRESSE)["v"]["STREET"], lambda v: v == rue, 8)
            self.assertEqual(vu, rue)
            self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("!document.querySelector('.dlg')"), delai=8))
        self.assertEqual([m for m in self.p.messages_affiches() if "entre-temps" in m], [])



if __name__ == "__main__":
    unittest.main()
