# -*- coding: utf-8 -*-
"""Contrats d'honoraires de Facturation — couture (3) : la page Facturation.html dans un Chrome sans fenêtre.

Tout passe par le formulaire « Calcul des honoraires » : on saisit, on clique, puis on lit l'écran et les données enregistrées sur le
poste (ce que l'app relira à la prochaine ouverture). Affaires fictives 99xxx. Montants attendus calculés à la main (SIA 102 : coût de
l'ouvrage, 100 % des prestations, catégorie IV, 135 Fr./h), ou donnés par la saisie elle-même."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

VIDE = {"_app": "Substances Architectes — Facturation", "_version": 2, "sa_contrats": [], "sa_factures5": []}
# mandat complet, CFC 2 = 5'000'000 TTC, rabais 5 %, total arrondi à la centaine inférieure
HT_5_MIO, TTC_5_MIO = 633500, 684813.5


def nombre(texte):
    """« 633 500.00 Fr. » → 633500.0"""
    return float("".join(c for c in texte.replace("Fr.", "").replace("−", "-") if c.isdigit() or c in ".-")) if texte else None


class Contrats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = outillage.PageFacturation().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.page.arreter()

    def setUp(self):
        self.page.ouvrir(None)
        self.page.importer(VIDE)

    # ── gestes ──
    def rouvrir_l_app(self):
        """L'app fermée depuis l'accueil, puis rouverte."""
        self.page.accueil()
        self.page.ouvrir(None)

    def liste(self):
        self.page.ouvrir_carte("Contrats", "Liste des contrats")

    def nouveau(self, **champs):
        self.liste()
        self.page.faire("await G.cliquer('button', '+ Nouveau contrat');")
        self.saisir(**champs)

    def saisir(self, **champs):
        """Champs du formulaire (identifiant → valeur) ; une case à cocher reçoit True ou False."""
        for ident, valeur in champs.items():
            if isinstance(valeur, bool):
                self.page.faire("const e=document.getElementById('%s'); if(e.checked!==%s) e.click();" % (ident, json.dumps(valeur)))
            else:
                self.page.faire("await G.saisir('#%s', %s);" % (ident, json.dumps(str(valeur))))

    def cliquer(self, texte, selecteur="button"):
        self.page.faire("await G.cliquer(%s, %s);" % (json.dumps(selecteur), json.dumps(texte)))

    def mandat_ordinaire(self, affaire="99TST", cfc2=5000000, **champs):
        """Nouveau contrat à prestations ordinaires, mandat complet."""
        self.nouveau(ch_affaire=affaire, ch_projet="Immeuble Les Exemples", ch_nom="Fondation Exemple", ch_chk_ord=True)
        self.cliquer("100% (mandat complet)")
        self.saisir(ch_cfc2=cfc2, **champs)

    def enregistrer(self):
        self.page.faire("await G.cliquer('#ch_btn_apply'); await G.attendre(()=>G.visible(document.getElementById('tbody-contrats')));")

    def action(self, affaire, infobulle):
        """Bouton de la ligne d'un contrat (« Modifier », « Afficher le contrat… ») dans la liste."""
        self.liste()
        self.page.faire("const l=await G.trouve('#tbody-contrats tr', %s); await G.cliquer('button', %s, l);"
                        % (json.dumps(affaire), json.dumps(infobulle)))

    def champ(self, ident):
        return self.page.evaluer("(()=>{ const e=document.getElementById('%s'); return e.value!==undefined?e.value:e.textContent; })()" % ident)

    def contrat(self, affaire="99TST"):
        """Le contrat tel qu'enregistré sur le poste."""
        l = json.loads(self.page.evaluer("localStorage.getItem('sa_contrats')"))
        return [c for c in l if c["affaire"] == affaire][-1]

    def montants(self, affaire="99TST"):
        c = self.contrat(affaire)
        return round(c["hht"], 2), round(c["httc"], 2)


class MontantsEnregistres(Contrats):
    def test_premier_contrat_modifie_apres_l_ouverture(self):
        """Le premier « Modifier » après l'ouverture de l'app montre les montants enregistrés ; enregistrer sans rien changer les garde."""
        self.mandat_ordinaire()
        self.enregistrer()
        self.assertEqual(self.montants(), (HT_5_MIO, TTC_5_MIO))
        self.rouvrir_l_app()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.assertEqual((nombre(self.champ("ch_cfc2")), nombre(self.champ("ch_res_ht"))), (5000000, HT_5_MIO))
        self.enregistrer()
        self.assertEqual(self.montants(), (HT_5_MIO, TTC_5_MIO))

    def test_un_montant_enregistre_n_est_pas_remplace_par_zero_sans_question(self):
        self.mandat_ordinaire()
        self.enregistrer()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.saisir(ch_cfc2="")
        self.page.faire("await G.cliquer('#ch_btn_apply');")
        self.assertIn("633 500.00", self.page.visible())
        self.cliquer("Annuler", "#ch-confirm-ov button")
        self.assertEqual(self.montants(), (HT_5_MIO, TTC_5_MIO))
        self.page.faire("await G.cliquer('#ch_btn_apply');")
        self.cliquer("Enregistrer 0.00", "#ch-confirm-ov button")
        self.assertEqual(self.montants(), (0, 0))

    def test_forfait_saisi_hors_taxe(self):
        """Forfait de 100'000 saisi en base HT : 100'000 HT et 108'100 TTC, à la création comme à la mise à jour."""
        self.mandat_ordinaire(ch_remu_type="forfait", ch_forfait_mnt="100000")
        self.page.faire("await G.cliquer('label', 'HT', document.querySelector('input[name=ch_forfait_base][value=ht]').closest('td'));")
        self.enregistrer()
        self.assertEqual(self.montants(), (100000, 108100))
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.assertTrue(self.page.evaluer("document.querySelector('input[name=ch_forfait_base][value=ht]').checked"))
        self.enregistrer()
        self.assertEqual(self.montants(), (100000, 108100))


class NatureDesPrestations(Contrats):
    def ligne_non_ordinaire(self, montant=10000):
        """« + Ligne » : une prestation « Analyse », 100 h au tarif qui donne ce montant."""
        self.page.faire("await G.cliquer('#card-chno button', '+ Ligne');"
                        " await G.saisir('#chno-body input[placeholder]', 'Analyse');"
                        " const n=[...document.querySelectorAll('#chno-body input[type=number], #chno-body input.money')].filter(G.visible);"
                        " n[0].value=100; n[0].dispatchEvent(new Event('input',{bubbles:true}));"
                        " n[1].value=%d; n[1].dispatchEvent(new Event('input',{bubbles:true}));" % (montant // 100))

    def test_prestations_ordinaires_decochees(self):
        """Phases et coût saisis, puis « Prestations ordinaires » décoché : seule la ligne non ordinaire compte (10'000 HT, 10'810 TTC)."""
        self.mandat_ordinaire()
        self.saisir(ch_chk_no=True, ch_rabais=0)
        self.ligne_non_ordinaire()
        self.saisir(ch_chk_ord=False)
        self.assertEqual((nombre(self.champ("ch_res_ht")), nombre(self.champ("ch_res_ttc"))), (10000, 10810))
        self.enregistrer()
        self.assertEqual(self.montants(), (10000, 10810))

    def test_nouveau_contrat_vide(self):
        """« + Nouveau contrat » après un contrat ouvert : rien du contrat précédent, ni texte, ni coût, ni phases, ni nature."""
        self.mandat_ordinaire(ch_adr="Rue de l'Exemple 1")
        self.page.faire("const e=document.getElementById('ch_conditions'); e.innerHTML='Condition propre à 99TST';"
                        " e.dispatchEvent(new Event('input',{bubbles:true}));")
        self.enregistrer()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.nouveau()
        self.assertEqual([self.champ(i) for i in ("ch_affaire", "ch_projet", "ch_nom", "ch_adr")], ["", "", "", ""])
        self.assertEqual([nombre(self.champ(i)) for i in ("ch_cfc2", "ch_res_ht", "ch_res_ttc", "ch_res_q")], [0, 0, 0, 0])
        self.assertFalse(self.page.evaluer("document.getElementById('ch_chk_ord').checked"))
        self.assertIn("honoraires", self.champ("ch_conditions"))          # texte type du bureau, plus celui de l'autre contrat
        self.assertNotIn("Condition propre à 99TST", self.champ("ch_conditions"))


class VersionsEtAnciensContrats(Contrats):
    def test_ancien_contrat_sans_detail(self):
        """Contrat d'avant le formulaire de calcul (montants seulement) : ouvert après un contrat à un autre tarif et une autre catégorie,
        il garde son montant ; « Mettre à jour » ne le change pas."""
        phases = {"431a": 3, "431b": 6, "432a": 13, "432b": 4}
        self.page.importer(dict(VIDE, sa_contrats=[{
            "id": "anc1", "affaire": "99OLD", "projet": "Villa Ancienne", "nom": "Client Ancien", "dg": 0, "det": 0, "hht": 400000,
            "httc": 432400, "rabais": 10, "frais": 3, "tva": 8.1, "delai": 20, "phases": phases, "nonord": []}]))
        self.mandat_ordinaire(ch_cat="VI", ch_h=180)
        self.enregistrer()
        self.action("99OLD", "Modifier dans Calcul honoraires")
        self.assertEqual((nombre(self.champ("ch_res_ht")), self.champ("ch_cat"), nombre(self.champ("ch_h"))), (400000, "IV", 135))
        self.enregistrer()
        self.assertEqual(self.montants("99OLD"), (400000, 432400))

    def test_avenant_supprime(self):
        """Contrat signé, avenant créé puis supprimé : la version signée redevient courante, signée et verrouillée."""
        self.mandat_ordinaire()
        self.enregistrer()
        self.page.faire("await G.cliquer('#tbody-contrats span[title]', 'Marquer comme signé');")
        signe_le = self.contrat()["versions"][0]["signeLe"]
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.saisir(ch_cfc2=6000000)
        self.cliquer("Nouvelle version")
        self.assertFalse(self.contrat().get("signe"))
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.cliquer("Supprimer la dernière version")
        self.cliquer("Supprimer la version", "#ch-confirm-ov button")
        c = self.contrat()
        self.assertEqual((len(c["versions"]), c["signe"], c["envoye"], c["versions"][0]["signeLe"], c["hht"]),
                         (1, True, True, signe_le, HT_5_MIO))
        self.saisir(ch_cfc2=1000000)
        self.page.faire("await G.cliquer('#ch_btn_apply');")
        self.assertIn("SIGNÉ", self.page.visible())
        self.assertEqual(self.montants(), (HT_5_MIO, TTC_5_MIO))


class Assistant(Contrats):
    def ecran_des_honoraires(self):
        """Assistant (essai) : affaire 99TST, prestations ordinaires, coût connu de 5 millions → écran « Les honoraires »."""
        self.liste()
        self.cliquer("Créer pas à pas")
        self.page.faire("await G.saisir('#w2_affaire', '99TST');")
        for _ in ("projet", "client", "prestations (ordinaires d'office)", "rémunération"):
            self.cliquer("Continuer", "#w2-next")
        self.cliquer("Coût connu", ".w2-tile")
        self.page.faire("await G.saisir('#w2_cfc2', '5000000');")
        self.cliquer("Continuer", "#w2-next")

    def test_categorie_d_ouvrage(self):
        """La liste s'ouvre sur la catégorie du formulaire (IV d'office) ; un autre choix survit au choix de la part du mandat."""
        self.ecran_des_honoraires()
        self.assertEqual(self.champ("w2_cat"), "IV")
        self.page.faire("await G.saisir('#w2_cat', 'V'); await G.saisir('#w2_rab', '7');")
        self.cliquer("Mandat complet", ".w2-tile")
        self.assertEqual((self.champ("w2_cat"), self.champ("w2_rab")), ("V", "7"))
        self.page.faire("await G.saisir('#w2_cat', 'IV'); await G.saisir('#w2_rab', '5');")
        while self.page.evaluer("document.getElementById('w2-next').textContent") == "Continuer":
            self.cliquer("Continuer", "#w2-next")
        self.cliquer("Créer le contrat", "#w2-next")
        self.page.faire("await G.attendre(()=>G.visible(document.getElementById('tbody-contrats')));")
        self.assertEqual(self.montants(), (HT_5_MIO, TTC_5_MIO))

    def test_part_du_mandat_demandee(self):
        """Sans part du mandat choisie, l'assistant la demande (avant : contrat créé à 0.00 sans avertissement)."""
        self.ecran_des_honoraires()
        self.cliquer("Continuer", "#w2-next")
        self.assertIn("part du mandat", self.page.visible())
        self.assertTrue(self.page.affiche("QUELLE PART DU MANDAT"))


class PartiesDOuvrage(Contrats):
    """Contrat découpé en parties (rabais 0 %) : chaque partie vaut ce que vaudrait un contrat à elle seule, le total est leur somme."""

    def seul(self, cfc2):
        """Total HT d'un contrat à une seule partie pour ce coût (rabais 0 %)."""
        self.mandat_ordinaire(affaire="99SEUL", cfc2=cfc2, ch_rabais=0)
        return nombre(self.champ("ch_res_ht"))

    def deux_parties(self):
        self.mandat_ordinaire(cfc2=3000000, ch_rabais=0)
        self.cliquer("+ Ajouter une partie")
        self.saisir(ch_cfc2=2000000)

    def parties(self):
        """« Total HT » affiché pour chaque partie."""
        return [nombre(x) for x in self.page.evaluer("[...document.querySelectorAll('#ch-ouvrages-recap input.money')].map(e=>e.value)")]

    def test_total_de_chaque_partie(self):
        maison, commerce, agrandie = self.seul(3000000), self.seul(2000000), self.seul(5000000)
        self.deux_parties()
        self.assertEqual((self.parties(), nombre(self.champ("ch_res_ht"))), ([maison, commerce], maison + commerce))
        self.enregistrer()
        self.assertEqual(self.montants()[0], maison + commerce)
        # une partie modifiée dans le contrat enregistré : son total et celui du contrat suivent, à l'écran puis à l'enregistrement
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.assertEqual(self.parties(), [maison, commerce])
        self.saisir(ch_cfc2=5000000)
        self.assertEqual((self.parties(), nombre(self.champ("ch_res_ht"))), ([agrandie, commerce], agrandie + commerce))
        self.enregistrer()
        self.assertEqual(self.montants()[0], agrandie + commerce)

    def test_total_arrete_a_la_main_et_auto(self):
        """Total d'une partie saisi à la main : gardé quand le reste change ; « ↺ auto » revient au calcul sans rabais (0 % reste 0 %)."""
        maison = self.seul(3000000)
        self.deux_parties()
        self.page.faire("await G.saisir('#ch-ouvrages-recap input.money', '350000');")
        self.enregistrer()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.saisir(ch_cfc2=3100000)
        self.assertEqual(self.parties()[0], 350000)
        self.saisir(ch_cfc2=3000000)
        self.page.faire("const b=[...document.querySelectorAll('#ch-ouvrages-recap button')].filter(b=>b.textContent.includes('auto'))[0]; b.click();")
        self.assertEqual(self.parties()[0], maison)

    def test_rien_du_contrat_precedent(self):
        """Nouveau contrat découpé après un autre contrat découpé : les honoraires de l'autre n'y entrent pas."""
        maison, commerce = self.seul(3000000), self.seul(2000000)
        self.mandat_ordinaire(affaire="99AUT", cfc2=8000000, ch_rabais=0)
        self.cliquer("+ Ajouter une partie")
        self.enregistrer()
        self.action("99AUT", "Modifier dans Calcul honoraires")
        self.deux_parties()
        self.assertEqual(self.parties(), [maison, commerce])


if __name__ == "__main__":
    unittest.main()
