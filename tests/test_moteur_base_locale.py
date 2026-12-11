# -*- coding: utf-8 -*-
"""Moteur de l'app sans serveur du bureau (base locale du navigateur, ouverture par double-clic) : couture (3) l'app dans un Chrome sans
fenêtre, base fictive importée."""
import gzip, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

PROJET, ENTITE, ADRESSE = 9891, 9892, 9893


def base():
    b = outillage.base_avec(
        project=[{"ID": PROJET, "NUMBER": "88LOC", "TITLE": "Affaire locale", "PROJECTSTATECODE": 2}],
        projectmember=[{"ID": 9896, "PROJECT_ID": PROJET, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9895, "CONTACT_ID": 9895}],
        contactowner=[{"ID": ENTITE, "TYPECODE": 2, "NAME1": "Entité fictive SA"}],
        contact=[{"ID": ADRESSE, "CONTACTOWNER_ID": ENTITE, "ADDRESSTYPECODE": 1, "STREET": "Rue Ancienne 1", "PHONENUMBER1": "000 00 00"}])
    return outillage.fiche_liee(b, "admin", 9894, 9895)


class DeuxOngletsSurLaBaseLocale(unittest.TestCase):
    """L'app ouverte deux fois dans le même navigateur : la saisie de l'un n'écrase jamais celle de l'autre sans le dire."""

    def setUp(self):
        self.a = outillage.App(concepteur=False, base=base()).demarrer()
        self.assertEqual(self.a.etat, "pret")
        self.b = self.a.second_onglet()

    def tearDown(self):
        self.b.fermer_onglet()
        self.a.arreter()

    def rouvrir(self):
        """Page rouverte : elle montre ce que la base contient vraiment."""
        self.assertEqual(self.a.recharger(), "pret")

    def creer_une_note(self, o, texte):
        o.ouvrir_dans_le_projet("88LOC", "Suivi du projet", "Notes")
        o.cliquer("#main button", "Nouvelle note")
        o.geste("const d=await G.trouve('.dlg','Nouvelle note'), l=[...d.querySelectorAll('input:not([type=date]):not([type=checkbox]),textarea')].filter(G.visible);"
                " l.forEach(i=>{ i.value=%s; i.dispatchEvent(new Event('input',{bubbles:true})); });" % json.dumps(texte))
        self.assertTrue(o.dialogue("Nouvelle note", "OK"))
        self.assertIn(texte, o.texte(texte))

    def test_une_note_dans_chaque_onglet_les_deux_restent(self):
        self.creer_une_note(self.a, "Note de l'onglet A")
        self.creer_une_note(self.b, "Note de l'onglet B")
        self.rouvrir()
        self.a.ouvrir_dans_le_projet("88LOC", "Suivi du projet", "Notes")
        for texte in ("Note de l'onglet A", "Note de l'onglet B"):
            self.assertIn(texte, self.a.texte(texte))

    def modifier(self, o, champ, valeur):
        o.ouvrir_par_le_menu("adr-liste")
        o.geste("await G.droit('#main td','Entité fictive SA'); await G.cliquer('.menu div','Modifier l’adresse');"
                " await G.saisir('.dlg [data-k=%s]',%s);" % (champ, json.dumps(valeur)))
        self.assertTrue(o.dialogue("Editer l’adresse", "OK"))

    def test_la_meme_fiche_dans_les_deux_onglets_conflit_signale(self):
        self.modifier(self.a, "PHONENUMBER1", "111 11 11")
        self.assertIn("enregistrée", self.a.message("enregistrée"))
        self.modifier(self.b, "STREET", "Rue Neuve 2")
        self.assertIn("autre onglet", self.b.message("entre-temps"))
        self.rouvrir()
        self.a.ouvrir_par_le_menu("adr-liste")
        ligne = self.a.geste("return (await G.trouve('#main tr','Entité fictive SA')).innerText;")
        self.assertIn("111 11 11", ligne)
        self.assertIn("Rue Ancienne 1", ligne)


class ImporterUneBase(unittest.TestCase):
    """Configuration ▸ Données & sauvegarde ▸ Importer : la base actuelle n'est effacée que pour un fichier lisible qui contient des
    enregistrements, et la question dit ce qu'il contient."""

    @classmethod
    def setUpClass(cls):
        cls.a = outillage.App(concepteur=False, base=base()).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.a.arreter()

    def importer(self, nom, octets):
        self.assertEqual(self.a.recharger(), "pret")
        self.a.choisir_une_base(nom, octets)

    def reponse(self):
        """Message d'échec, ou question de confirmation."""
        return outillage.attendre_que(lambda: " | ".join(self.a.messages_affiches()) + " # " + self.a.evaluer(
            "[...document.querySelectorAll('.dlg')].map(d=>d.innerText).join(' ')"), lambda t: "impossible" in t or "REMPLAC" in t, 10)

    def base_intacte(self):
        self.assertEqual(self.a.recharger(), "pret")
        self.a.ouvrir_par_le_menu("nx-mesprojets")
        self.assertIn("88LOC", self.a.texte("88LOC"))

    def test_fichier_sans_aucun_enregistrement_refuse(self):
        self.importer("vide.json", b'{"tables":{"project":null}}')
        vu = self.reponse()
        self.assertIn("aucun enregistrement", vu)
        self.assertNotIn("REMPLAC", vu)
        self.base_intacte()

    def test_fichier_tronque_explique_en_francais(self):
        entier = gzip.compress(json.dumps(base()).encode("utf-8"))
        self.importer("tronque.json.gz", entier[:len(entier) // 2])
        vu = self.reponse()
        self.assertIn("incomplet ou abîmé", vu)
        self.assertNotIn("fetch", vu)
        self.base_intacte()

    def test_la_question_dit_ce_que_contient_le_fichier(self):
        b = outillage.base_avec(project=[{"ID": 1, "NUMBER": "88UNE"}, {"ID": 2, "NUMBER": "88DEU"}])       # + 3 comptes fictifs
        self.importer("bonne.json.gz", gzip.compress(json.dumps(b).encode("utf-8")))
        vu = self.reponse()
        self.assertIn("2 affaires", vu)
        self.assertIn("5 enregistrements", vu)
        self.assertTrue(self.a.dialogue("bonne.json.gz", "Remplacer"))
        self.assertIn("importés", self.a.message("importés"))



if __name__ == "__main__":
    unittest.main()
