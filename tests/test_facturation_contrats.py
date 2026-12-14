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

    def reprendre(self, **champs):
        """Contrat 99TST repris avec d'autres valeurs : detail= et parties= complètent le formulaire enregistré, le contrat est réimporté et ouvert."""
        c = self.contrat()
        c["detail"]["inputs"].update(champs.pop("detail", {}))
        for o, v in zip(c["ouvrages"], champs.pop("parties", [])):
            o["detail"]["inputs"].update(v)
        c.update(champs)
        c.pop("versions", None)
        self.page.importer(dict(VIDE, sa_contrats=[c]))
        self.action("99TST", "Modifier dans Calcul honoraires")

    def contrat(self, affaire="99TST"):
        """Le contrat tel qu'enregistré sur le poste."""
        l = json.loads(self.page.evaluer("localStorage.getItem('sa_contrats')"))
        return [c for c in l if c["affaire"] == affaire][-1]

    def montants(self, affaire="99TST"):
        c = self.contrat(affaire)
        return round(c["hht"], 2), round(c["httc"], 2)

    def parties(self):
        """« Total HT » affiché pour chaque partie."""
        return [nombre(x) for x in self.page.evaluer("[...document.querySelectorAll('#ch-ouvrages-recap input.money')].map(e=>e.value)")]

    def ligne_non_ordinaire(self, montant=10000):
        """« + Ligne » : une prestation « Analyse », 100 h au tarif qui donne ce montant."""
        self.page.faire("await G.cliquer('#card-chno button', '+ Ligne');"
                        " await G.saisir('#chno-body input[placeholder]', 'Analyse');"
                        " const n=[...document.querySelectorAll('#chno-body input[type=number], #chno-body input.money')].filter(G.visible);"
                        " n[0].value=100; n[0].dispatchEvent(new Event('input',{bubbles:true}));"
                        " n[1].value=%d; n[1].dispatchEvent(new Event('input',{bubbles:true}));" % (montant // 100))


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

    def contrat_au_forfait_mal_repris(self):
        """Contrat enregistré à 10'000 TTC (9'250.69 HT) ; dans le formulaire repris avec lui, la virgule du forfait a disparu : 1'000'000."""
        self.mandat_ordinaire(ch_remu_type="forfait", ch_forfait_mnt="10000")
        self.enregistrer()
        self.assertEqual(self.montants(), (9250.69, 10000))
        self.reprendre(detail={"ch_forfait_mnt": "1 000 000.00"})

    def test_un_montant_qui_change_sans_rien_modifier_est_confirme(self):
        self.contrat_au_forfait_mal_repris()
        self.page.faire("await G.cliquer('#ch_btn_apply');")
        for montant in ("9 250.69", "925 069.38"):
            self.assertIn(montant, self.page.visible())
        self.cliquer("Annuler", "#ch-confirm-ov button")
        self.assertEqual(self.montants(), (9250.69, 10000))
        self.page.faire("await G.cliquer('#ch_btn_apply');")
        self.cliquer("Remplacer le montant", "#ch-confirm-ov button")
        self.assertEqual(self.montants(), (925069.38, 1000000))

    def test_un_montant_modifie_est_enregistre_sans_question(self):
        self.contrat_au_forfait_mal_repris()
        self.saisir(ch_forfait_mnt="12000")
        self.enregistrer()
        self.assertEqual(self.montants(), (11100.83, 12000))

    def test_le_pdf_d_un_autre_contrat_ne_remplace_pas_le_contrat_ouvert(self):
        """« Modifier » un contrat, revenir à la liste, « Ouvrir » le PDF d'un autre : « Mettre à jour » n'écrit pas le second dans le premier."""
        self.mandat_ordinaire(affaire="99AAA")
        self.enregistrer()
        self.mandat_ordinaire(affaire="99BBB", cfc2=3000000)
        self.enregistrer()
        avant = [self.montants(a) for a in ("99AAA", "99BBB")]
        self.action("99AAA", "Modifier dans Calcul honoraires")
        self.action("99BBB", "Afficher le contrat")
        self.page.faire("if(!await G.attendre(()=>document.querySelector('#offre-scroll canvas'),30000)) throw new Error('PDF');")
        # décor : retour au formulaire, comme par le menu « Calcul d'honoraires » de SUBGestion 3 (cette page seule n'a pas ce menu)
        self.page.evaluer("(closeOffre(), goTab('calchono'), true)")
        self.enregistrer()
        self.assertEqual([self.montants(a) for a in ("99AAA", "99BBB")], avant)

    def test_memes_valeurs_meme_montant(self):
        """CFC 2 = 1'650'000 : 250'900 HT, que ce coût soit saisi d'abord ou après un autre, et quel que soit le contrat ouvert juste avant."""
        self.mandat_ordinaire(cfc2=2000000)
        self.saisir(ch_cfc2=1650000)
        self.enregistrer()
        self.assertEqual(self.montants(), (250900, 271222.9))
        self.mandat_ordinaire(affaire="99BBB", cfc2=90000000)
        self.enregistrer()
        self.action("99BBB", "Modifier dans Calcul honoraires")
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.assertEqual((nombre(self.champ("ch_res_ht")), nombre(self.champ("ch_res_ttc"))), (250900, 271222.9))

    def test_frais_par_options(self):
        """Frais de déplacement 2 % et de reproduction 1 % annoncés au contrat : 3 % enregistrés, repris par les factures ; frais offerts : 0."""
        self.mandat_ordinaire(ch_frais_sel_depl=True, ch_frais_depl_pct=2, ch_frais_sel_repro=True, ch_frais_repro_pct=1)
        self.assertEqual(nombre(self.champ("ch_forfait_frais_mnt").split("Fr.")[0]), 20544.4)
        self.enregistrer()
        self.assertEqual(self.contrat()["frais"], 3)
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("await G.cliquer('button', '+ Nouvelle facture'); await G.attendre(()=>G.visible(document.getElementById('f_contrat')));"
                        " const o=[...document.getElementById('f_contrat').options].find(o=>o.text.includes('99TST')); await G.saisir('#f_contrat', o.value);")
        self.saisir(ff_431b=50)
        self.assertEqual(nombre(self.champ("f_fttc")), 10272.2)
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.saisir(ch_frais_depl_off=True, ch_frais_repro_off=True)
        self.enregistrer()
        self.assertEqual(self.contrat()["frais"], 0)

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


class SansTva(Contrats):
    def test_contrat_a_tva_nulle(self):
        """Taux de TVA mis à 0 : le total TTC est le total HT, à l'écran, à l'enregistrement et à la réouverture ; champ vidé = taux d'office."""
        self.mandat_ordinaire(ch_tva=0)
        self.assertEqual(nombre(self.champ("ch_res_ttc")), nombre(self.champ("ch_res_ht")))
        self.enregistrer()
        ht, ttc = self.montants()
        self.assertEqual((ttc, self.contrat()["tva"]), (ht, 0))
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.assertEqual(nombre(self.champ("ch_res_ttc")), ttc)
        self.saisir(ch_tva="")
        self.assertEqual(nombre(self.champ("ch_res_ttc")), TTC_5_MIO)


class NatureDesPrestations(Contrats):
    def test_prestations_ordinaires_decochees(self):
        """Phases et coût saisis, puis « Prestations ordinaires » décoché : seule la ligne non ordinaire compte (10'000 HT, 10'810 TTC)."""
        self.mandat_ordinaire()
        self.saisir(ch_chk_no=True, ch_rabais=0)
        self.ligne_non_ordinaire()
        self.saisir(ch_chk_ord=False)
        self.assertEqual((nombre(self.champ("ch_res_ht")), nombre(self.champ("ch_res_ttc"))), (10000, 10810))
        self.enregistrer()
        self.assertEqual(self.montants(), (10000, 10810))

    def test_contrat_mixte_phases_sans_les_prestations_non_ordinaires(self):
        """Mandat complet et « Analyse » à 10'000, rabais 5 % : 641'800 HT, dont 9'500 pour l'analyse ; les phases se partagent le reste, 632'300."""
        self.mandat_ordinaire()
        self.saisir(ch_chk_no=True)
        self.ligne_non_ordinaire()
        self.assertEqual((nombre(self.champ("ch_res_ht")), nombre(self.champ("ch_stm"))), (641800, 632300))
        self.assertEqual(nombre(self.champ("ch_cm_453d")), 6323)         # décompte final : 1 %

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

    def ancien(self, ident, affaire, ht, ttc):
        return {"id": ident, "affaire": affaire, "projet": "Villa Ancienne", "nom": "Client Ancien", "dg": 0, "det": 0, "hht": ht, "httc": ttc,
                "rabais": 0, "frais": 3, "tva": 8.1, "delai": 20, "phases": {"431a": 3, "431b": 6}, "nonord": []}

    def test_montants_enregistres_qui_ne_se_correspondent_pas(self):
        """Ancien contrat à 100'000 HT et 95'000 TTC : le document, calculé depuis le HT, porte 108'100 TTC. L'app le dit au-dessus du document et sous le
        total du formulaire, tant que rien n'est modifié ; rien pour un contrat cohérent, une facture ou un contrat neuf."""
        self.page.importer(dict(VIDE, sa_contrats=[self.ancien("a1", "99OLD", 100000, 95000), self.ancien("a2", "99BON", 100000, 108100)],
                                sa_factures5=[{"id": "f1", "num": "FA26.01_99OLD.AC01", "type": "Demande d'acompte", "contrat_id": "a1", "date": "2026-03-10",
                                               "_ttc": 1000, "tva": 8.1, "hl": [], "phases": {"431a": 1}}]))
        pdf = "if(!await G.attendre(()=>document.querySelector('#offre-scroll canvas'),30000)) throw new Error('PDF');"
        dit = lambda: [self.page.affiche(t) for t in ("95 000.00 Fr. TTC", "108 100.00 Fr. TTC")]
        self.action("99OLD", "Afficher le contrat")
        self.page.faire(pdf)
        self.assertEqual(dit(), [True, True])
        self.cliquer("Fermer ✕")
        self.action("99BON", "Afficher le contrat")
        self.page.faire(pdf)
        self.assertEqual(dit(), [False, False])
        self.cliquer("Fermer ✕")
        self.action("99OLD", "Modifier dans Calcul honoraires")
        self.assertEqual(dit(), [True, True])
        self.saisir(ch_res_ht="90000")
        self.assertEqual(dit(), [False, False])
        self.action("99OLD", "Afficher le contrat")
        self.page.faire(pdf)
        self.cliquer("Fermer ✕")
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("await G.cliquer('button', 'Ouvrir', await G.trouve('#tbody-factures tr', 'FA26.01')); " + pdf)
        self.assertEqual(dit(), [False, False])
        self.cliquer("Fermer ✕")
        self.nouveau()
        self.assertEqual(dit(), [False, False])

    def test_contrat_ouvert_apres_un_total_arrete_a_la_main(self):
        """Contrat en deux parties au total arrêté à 120'000, puis un ancien contrat sans montant ouvert : ce total n'y entre pas."""
        self.page.importer(dict(VIDE, sa_contrats=[{
            "id": "anc1", "affaire": "99OLD", "projet": "Villa Ancienne", "nom": "Client Ancien", "hht": 0, "httc": 0, "rabais": 0,
            "frais": 3, "tva": 8.1, "phases": {}, "nonord": []}]))
        self.mandat_ordinaire(affaire="99DEUX")
        self.cliquer("+ Ajouter une partie")
        self.saisir(ch_res_ht="120000")
        self.enregistrer()
        self.assertEqual(self.montants("99DEUX")[0], 120000)
        self.action("99DEUX", "Modifier dans Calcul honoraires")
        self.action("99OLD", "Modifier dans Calcul honoraires")
        self.assertEqual(nombre(self.champ("ch_res_ht")), 0)

    def test_ancienne_version_affichee_puis_mise_a_jour(self):
        """PDF de la version 1 affiché, puis retour au formulaire : il montre la version courante, et « Mettre à jour » ne la remplace pas."""
        self.mandat_ordinaire()
        self.enregistrer()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.saisir(ch_projet="Immeuble agrandi", ch_nom="Autre Fondation")
        self.cliquer("Nouvelle version")
        self.action("99TST", "Afficher le contrat")
        pdf = "if(!await G.attendre(()=>document.querySelector('#offre-scroll canvas'),30000)) throw new Error('PDF');"
        self.page.faire(pdf + " const o=[...document.getElementById('offre-version').options].find(o=>o.text.startsWith('Version 1'));"
                        " await G.saisir('#offre-version', o.value); await G.attendre(()=>!document.querySelector('#offre-scroll canvas')); " + pdf)
        # décor : retour au formulaire, comme par le menu « Calcul d'honoraires » de SUBGestion 3 (cette page seule n'a pas ce menu)
        self.page.evaluer("(closeOffre(), goTab('calchono'), true)")
        self.assertEqual((self.champ("ch_projet"), self.champ("ch_nom")), ("Immeuble agrandi", "Autre Fondation"))
        self.enregistrer()
        c = self.contrat()
        self.assertEqual([v["data"]["projet"] for v in c["versions"]] + [c["projet"]], ["Immeuble Les Exemples", "Immeuble agrandi", "Immeuble agrandi"])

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

    def test_forfait_d_un_ancien_contrat_decoupe(self):
        """Ancien contrat où chaque partie garde sa propre copie du forfait : seul compte celui du contrat (30'000 TTC), affiché et enregistré."""
        self.deux_parties()
        self.saisir(ch_remu_type="forfait", ch_forfait_mnt="30000")
        self.enregistrer()
        self.assertEqual(self.montants(), (27752.08, 30000))
        copies = [{"ch_modecalc_type": "forfait", "ch_forfait_mnt": m} for m in ("30 000.00", "100 000.00")]
        self.reprendre(parties=copies)
        self.assertEqual(nombre(self.champ("ch_forfait_mnt")), 30000)
        self.enregistrer()
        self.assertEqual(self.montants(), (27752.08, 30000))

    def choisir_la_partie(self, rang):
        self.page.faire("await G.saisir('#ch_ouvrage_sel', '%d');" % rang)

    def test_page_rechargee_sur_la_seconde_partie(self):
        """Contrat rouvert, seconde partie affichée, page rechargée : chaque partie garde ses valeurs."""
        self.deux_parties()
        self.enregistrer()
        montants, parties = self.montants(), self.parties_enregistrees()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.choisir_la_partie(1)
        brouillon = lambda: json.loads(self.page.evaluer("localStorage.getItem('sa_calc_draft')") or "{}").get("fields", {}).get("ch_ouvrage_sel")
        outillage.attendre(lambda: brouillon() == "1", 10)        # décor : brouillon écrit
        self.page.ouvrir(None)
        self.assertIn("Reprise", outillage.attendre_que(self.page.message, lambda m: "Reprise" in m, 10))
        self.assertEqual((self.champ("ch_ouvrage_sel"), nombre(self.champ("ch_cfc2"))), ("1", 2000000))
        self.enregistrer()
        self.assertEqual((self.montants(), self.parties_enregistrees()), (montants, parties))

    def test_phases_de_toutes_les_parties(self):
        """Seconde partie sans projet (4.32a), affichée à l'enregistrement : les phases du contrat restent celles de toutes ses parties."""
        self.deux_parties()
        self.saisir(ch_cc_432a=0)
        self.enregistrer()
        c = self.contrat()
        self.assertEqual((c["ouvrages"][1]["phases"]["432a"], c["phases"]["432a"]), (0, 13))

    def parties_enregistrees(self):
        """Coût (CFC 2) de chaque partie du contrat enregistré."""
        return [nombre(o["detail"]["inputs"]["ch_cfc2"]) for o in self.contrat()["ouvrages"]]

    def test_rien_du_contrat_precedent(self):
        """Nouveau contrat découpé après un autre contrat découpé : les honoraires de l'autre n'y entrent pas."""
        maison, commerce = self.seul(3000000), self.seul(2000000)
        self.mandat_ordinaire(affaire="99AUT", cfc2=8000000, ch_rabais=0)
        self.cliquer("+ Ajouter une partie")
        self.enregistrer()
        self.action("99AUT", "Modifier dans Calcul honoraires")
        self.deux_parties()
        self.assertEqual(self.parties(), [maison, commerce])


class PartiesEtRabais(Contrats):
    """Deux parties égales au contrat de 5 mio (633'500 HT chacune, rabais 5 % et arrondi compris) : 1'267'000 HT, 1'369'627 TTC. Le rabais n'est retiré
    qu'une fois (réponse de Paulo, 11.12.2026)."""
    HT, TTC = 1267000, 1369627

    def deux_parties(self, **champs):
        self.mandat_ordinaire(**champs)
        self.cliquer("+ Ajouter une partie")

    def total(self):
        return nombre(self.champ("ch_res_ht"))

    def test_somme_des_parties_nettes(self):
        self.deux_parties()
        self.assertEqual((self.total(), nombre(self.champ("ch_res_ttc"))), (self.HT, self.TTC))
        self.enregistrer()
        self.assertEqual(self.montants(), (self.HT, self.TTC))

    def test_prestations_non_ordinaires(self):
        """« Analyse » à 10'000, rabais 5 % : 9'500 nets, arrondis à la centaine, s'ajoutent aux parties ; rien si la ligne est une option."""
        self.deux_parties()
        self.saisir(ch_chk_no=True)
        self.ligne_non_ordinaire()
        self.assertEqual((self.total(), nombre(self.champ("ch_res_rabais"))), (self.HT + 9500, -500))
        self.assertEqual(nombre(self.champ("ch_stm")), self.HT)            # les phases : les seules prestations ordinaires
        self.page.faire("document.querySelector('#chno-body input[type=checkbox][onchange*=\"option\"]').click();")
        self.assertEqual(self.total(), self.HT)

    def test_totaux_arretes_a_la_main(self):
        """Une partie arrêtée à 350'050 compte pour ce montant exact ; le total du contrat arrêté à 1'200'000 prime sur la somme, « ↺ auto » y revient."""
        self.deux_parties()
        self.page.faire("await G.saisir('#ch-ouvrages-recap input.money', '350050');")
        self.assertEqual(self.total(), 350050 + HT_5_MIO)
        self.saisir(ch_res_ht="1200000")
        self.enregistrer()
        self.assertEqual(self.montants(), (1200000, 1297200))
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.assertEqual(self.total(), 1200000)
        self.page.faire("await G.cliquer('#ch_res_ht_auto');")
        self.assertEqual(self.total(), 350050 + HT_5_MIO)

    def test_rabais_differents(self):
        """Rabais de 10 % saisi sur la seconde partie (604'000 HT) : il ne vaut que pour elle, le taux de chaque partie est dit à côté."""
        self.deux_parties()
        self.assertEqual(self.champ("ch_res_rabais"), "compris dans les parties")
        self.saisir(ch_rabais=10)
        self.assertEqual((self.parties(), self.total()), ([HT_5_MIO, 604000], HT_5_MIO + 604000))
        self.assertEqual(self.champ("ch_res_rabais"), "compris dans les parties (5 %, 10 %)")

    def test_total_arrete_avant_le_decoupage(self):
        """Contrat mixte arrêté à 640'000, prestations non ordinaires comprises (9'500 nets) : découpé, elles ne comptent qu'une fois ; réuni, il retrouve
        son total. Total arrêté trop bas pour elles : retour au calcul, et c'est dit."""
        self.mandat_ordinaire(ch_chk_no=True)
        self.ligne_non_ordinaire()
        self.saisir(ch_res_ht="640000")
        self.cliquer("+ Ajouter une partie")
        self.assertEqual((self.parties(), self.total()), ([630500, HT_5_MIO], 640000 + HT_5_MIO))
        self.cliquer("Supprimer", "#ch_ouvrage_del")
        self.cliquer("Supprimer la partie", "#ch-confirm-ov button")
        self.assertEqual(self.total(), 640000)
        self.saisir(ch_res_ht="5000")
        self.cliquer("+ Ajouter une partie")
        self.assertEqual((self.parties(), self.total()), ([HT_5_MIO, HT_5_MIO], self.HT + 9500))
        self.assertIn("total arrêté", self.page.message())

    def test_curseur_dans_le_total_pendant_l_apercu(self):
        """Curseur posé dans le Total HT arrêté pendant que l'aperçu du document se prépare : le champ garde le total du contrat, pas celui d'une partie."""
        self.deux_parties()
        self.saisir(ch_res_ht="1200000")
        self.enregistrer()
        self.action("99TST", "Modifier dans Calcul honoraires")
        self.page.faire("(await G.trouve('button','↻ Actualiser')).click(); document.getElementById('ch_res_ht').focus();"
                        " if(!await G.attendre(()=>document.querySelector('#offre-frame canvas'),30000)) throw new Error('aperçu');")
        self.assertEqual(self.page.evaluer("document.activeElement.id"), "ch_res_ht")        # décor
        self.assertEqual((self.total(), nombre(self.champ("ch_res_ttc"))), (1200000, 1297200))

    def test_contrat_au_forfait(self):
        """Forfait de 30'000 TTC, forfaitaire ou relatif : le montant du contrat ne dépend pas des parties ; rien à contrôler à l'ouverture."""
        for remuneration in ("forfait", "relatif"):
            with self.subTest(remuneration=remuneration):
                self.page.importer(VIDE)
                self.deux_parties(ch_remu_type=remuneration, ch_forfait_mnt="30000")
                self.enregistrer()
                self.assertEqual(self.montants(), (27752.08, 30000))
                self.action("99TST", "Modifier dans Calcul honoraires")
                self.assertFalse(self.page.affiche("À contrôler avant l’envoi"))

    def test_contrat_enregistre_avec_le_second_rabais(self):
        """Contrat enregistré avant à 1'203'600 HT (rabais retiré deux fois) : gardé dans la liste, l'écart est dit à l'ouverture, au formulaire et au-dessus du
        document ; « Mettre à jour » sans rien modifier demande."""
        self.deux_parties()
        self.enregistrer()
        enregistre = (1203600, 1301091.6)
        self.reprendre(hht=enregistre[0], httc=enregistre[1])
        dit = lambda: [self.page.affiche(t) for t in ("1 203 600.00 Fr. HT", "1 267 000.00 Fr. HT")]
        self.assertEqual(dit(), [True, True])
        self.assertEqual(self.montants(), enregistre)
        self.page.faire("await G.cliquer('#ch_btn_apply');")
        self.assertIn("1 267 000.00", self.page.visible())
        self.cliquer("Annuler", "#ch-confirm-ov button")
        self.assertEqual(self.montants(), enregistre)
        self.action("99TST", "Afficher le contrat")
        self.page.faire("if(!await G.attendre(()=>document.querySelector('#offre-scroll canvas'),30000)) throw new Error('PDF');")
        self.assertEqual(dit(), [True, True])
        self.assertEqual(self.montants(), enregistre)


if __name__ == "__main__":
    unittest.main()
