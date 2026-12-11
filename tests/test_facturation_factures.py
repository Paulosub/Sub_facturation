# -*- coding: utf-8 -*-
"""Factures de Facturation — couture (3) : la page Facturation.html dans un Chrome sans fenêtre.

Contrats et factures fictifs (affaires 99xxx) arrivés par « Import / Export ▸ Depuis un fichier » ; ensuite des gestes (saisie de facture,
liste des factures), et ce que l'app affiche ou enregistre sur le poste. Rabais 0 % partout, sauf mention : le rabais d'un contrat déjà
déduit de son montant est une question ouverte. Montants attendus calculés à la main (TVA 8.1 %, arrondi aux 5 centimes hors taxe)."""
import copy, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def contrat(**champs):
    """Contrat fictif à prestations ordinaires : 100'000 HT, 108'100 TTC, deux phases (40 % et 60 % du mandat)."""
    c = {"id": "c1", "affaire": "99TST", "projet": "Immeuble Les Exemples", "nom": "Fondation Exemple", "date": "2026-01-15", "delai": 20,
         "hht": 100000, "httc": 108100, "dg": 1000000, "det": 900000, "tva": 8.1, "rabais": 0, "frais": 0, "nonord": [],
         "phases": {"431b": 40, "432a": 60}, "detail": {"inputs": {}, "checks": {"ch_chk_ord": True}, "dsets": {}}}
    c.update(champs)
    return c


def prestations(*lignes, **champs):
    """Contrat sans prestations ordinaires : lignes (libellé, montant[, option])."""
    nonord = [{"lbl": l[0], "heures": l[1] / 100, "hUnit": "h", "prix": 100, "pUnit": "Frs/h", "amt": l[1], "option": len(l) > 2}
              for l in lignes]
    return contrat(**dict({"nonord": nonord, "phases": {}, "detail": {"inputs": {}, "checks": {"ch_chk_no": True}, "dsets": {}}}, **champs))


def facture(ident, numero, date, net, **champs):
    """Facture déjà enregistrée du contrat c1 ; « net » : honoraires TTC facturés, acomptes déduits."""
    f = {"id": ident, "num": numero, "type": "Demande d'acompte", "contrat_id": "c1", "date": date, "ech_j": 20, "statut": "Envoyée",
         "_ttc": net, "_fttc": 0, "ttc": net, "fttc": 0, "acc": 0, "tva": 8.1, "rabais": 0, "frais": 0, "hl": [], "phases": {"431b": 10}}
    f.update(champs)
    return f


def nombre(texte):
    """« − 10 810.00 Fr. » → -10810.0"""
    return float("".join(c for c in texte.replace("Fr.", "").replace("−", "-") if c.isdigit() or c in ".-")) if texte else None


class Factures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = outillage.PageFacturation().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.page.arreter()

    def donnees(self, contrats, factures=(), **registres):
        self.page.ouvrir(None)
        self.page.importer(dict({"_app": "Substances Architectes — Facturation", "_version": 2, "sa_contrats": list(contrats),
                                 "sa_factures5": list(factures)}, **registres))

    # ── gestes ──
    def rouvrir_l_app(self):
        self.page.accueil()
        self.page.ouvrir(None)

    def saisir(self, **champs):
        for ident, valeur in champs.items():
            if isinstance(valeur, bool):
                self.page.faire("const e=document.getElementById('%s'); if(e.checked!==%s) e.click();" % (ident, json.dumps(valeur)))
            else:
                self.page.faire("await G.saisir('#%s', %s);" % (ident, json.dumps(str(valeur))))

    def nouvelle(self, date, affaire="99TST", **phases):
        """Liste des factures ▸ « + Nouvelle facture » : date, puis contrat de l'affaire, puis % réalisés (champs ff_…)."""
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("await G.cliquer('button', '+ Nouvelle facture');")
        self.saisir(f_date=date)
        self.choisir_contrat(affaire)
        self.saisir(**phases)

    def choisir_contrat(self, affaire):
        self.page.faire("await G.attendre(()=>G.visible(document.getElementById('f_contrat')));"
                        " const o=[...document.getElementById('f_contrat').options].find(o=>o.text.includes(%s));"
                        " await G.saisir('#f_contrat', o.value);" % json.dumps(affaire))

    def enregistrer(self):
        self.page.faire("await G.cliquer('#btn-save-facture'); await G.attendre(()=>G.visible(document.getElementById('tbody-factures')));")

    def modifier(self, numero):
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("const l=await G.trouve('#tbody-factures tr', %s); await G.cliquer('button', 'Modifier', l);"
                        " await G.attendre(()=>G.visible(document.getElementById('btn-save-facture')));" % json.dumps(numero))

    # ── lectures ──
    def champ(self, ident):
        return self.page.evaluer("(()=>{ const e=document.getElementById('%s'); return e.value!==undefined?e.value:e.textContent; })()" % ident)

    def lire(self, *idents):
        return [nombre(self.champ(i)) for i in idents]

    def enregistrees(self):
        return json.loads(self.page.evaluer("localStorage.getItem('sa_factures5')"))

    def net(self, i):
        return round(self.enregistrees()[i]["_ttc"], 2)


class MontantsFiges(Factures):
    """Une facture enregistrée garde ses montants : ni l'ouvrir, ni l'enregistrer de nouveau, ni changer le contrat ne les change."""

    def test_total_arrete_a_la_main(self):
        self.donnees([contrat()])
        self.nouvelle("2026-03-10", ff_431b=40)
        self.assertEqual(self.lire("f_ttc"), [43240])
        self.saisir(f_ttc=45000)
        self.enregistrer()
        self.rouvrir_l_app()
        self.modifier("99TST")
        self.assertEqual(self.lire("f_ttc", "R_sol"), [45000, 45000])
        self.enregistrer()
        self.assertEqual(self.net(0), 45000)

    def test_contrat_modifie_apres_la_facture(self):
        """Acompte de 40 % enregistré, puis le contrat passe de 100'000 à 120'000 HT (avenant) : la facture reste à 43'240 ;
        « Recalculer » montre l'écart et ne l'applique qu'une fois confirmé."""
        self.donnees([contrat()])
        self.nouvelle("2026-03-10", ff_431b=40)
        self.enregistrer()
        self.donnees([contrat(hht=120000, httc=129720)], self.enregistrees())
        self.modifier("99TST")
        self.assertEqual(self.lire("f_ttc", "R_sol"), [43240, 43240])
        self.enregistrer()
        self.assertEqual(self.net(0), 43240)
        self.modifier("99TST")
        self.page.faire("await G.cliquer('button', 'Recalculer');")
        self.assertIn("43 240.00", self.page.visible())
        self.assertIn("51 888.00", self.page.visible())
        self.page.faire("await G.cliquer('#ch-confirm-ov button', 'Annuler');")
        self.assertEqual(self.lire("f_ttc"), [43240])
        self.page.faire("await G.cliquer('button', 'Recalculer'); await G.cliquer('#ch-confirm-ov button', 'Recalculer');")
        self.assertEqual(self.lire("f_ttc"), [51888])
        self.enregistrer()
        self.assertEqual(self.net(0), 51888)

    def test_facture_reprise_sans_detail(self):
        """Factures reprises (montant net seul, TVA en francs, rabais en fraction) : le montant enregistré est montré et gardé, au taux de
        TVA de l'époque, avec les acomptes antérieurs — contrat existant ou supprimé."""
        self.donnees([contrat()], [
            facture("f1", "FA19.01_99TST.AC01", "2019-04-01", 20000, tva=1429.9, rabais=0.1),
            facture("f2", "FA19.02_99TST.AC02", "2019-06-01", 7000, tva=500.46, rabais=0.1),
            facture("f3", "FA19.03_99SUP.F", "2019-07-01", 5385, tva=385, contrat_id="supprime")])
        for numero, ttc, acomptes, net in (("FA19.02", 27000, 20000, 7000), ("FA19.03", 5385, 0, 5385)):
            self.modifier(numero)
            self.assertEqual(self.lire("f_ttc", "f_acc", "R_sol", "f_tva"), [ttc, acomptes, net, 7.7])
            self.enregistrer()
        self.assertEqual([self.net(i) for i in range(3)], [20000, 7000, 5385])
        self.assertEqual(self.enregistrees()[2]["contrat_id"], "supprime")


class SommeAuCentime(Factures):
    """Le total d'une facture est la somme de ses deux lignes, honoraires et frais, telles qu'elles sont écrites (au centime)."""

    def total_de_la_liste(self):
        self.page.ouvrir_carte("Factures", "Liste des factures")
        return [nombre(t) for t in self.page.faire("const l=await G.trouve('#tbody-factures tr', '99TST');"
                                                   " return [...l.cells].slice(5,8).map(c=>c.textContent);")]

    def test_facture_neuve(self):
        """Contrat de 43'020 HT, frais 3 %, acompte de 40 % : 17'208 HT → 18'601.848 TTC, frais 516.25 HT → 558.06625 TTC. Écrits 18'601.85 et
        558.07 : le total est 19'159.92 (avant, 19'159.91), à la saisie comme dans la liste."""
        self.donnees([contrat(hht=43020, httc=46504.62, frais=3)])
        self.nouvelle("2026-03-10", ff_431b=40)
        self.assertEqual(self.lire("R_tot_httc", "R_tot_fttc", "R_tot_sol"), [18601.85, 558.07, 19159.92])
        self.enregistrer()
        self.assertEqual(self.total_de_la_liste(), [18601.85, 558.07, 19159.92])

    def test_facture_deja_enregistree(self):
        """La même, enregistrée avant cette règle (montants non arrondis, total déjà envoyé 19159.91) : rouverte puis enregistrée, rien ne change."""
        c = contrat(hht=43020, httc=46504.62, frais=3)
        self.donnees([c], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 18601.848, _fttc=558.06625, _brut_ttc=18601.848, _brut_fttc=558.06625,
                                   frais=3, phases={"431b": 40}, base={"contrat": {"hht": 43020, "httc": 46504.62, "phases": c["phases"]}, "facc": 0})])
        self.modifier("FA26.01")
        self.assertEqual(self.lire("R_tot_httc", "R_tot_fttc", "R_tot_sol"), [18601.85, 558.07, 19159.91])
        self.enregistrer()
        self.assertEqual([self.enregistrees()[0][k] for k in ("_ttc", "_fttc")], [18601.848, 558.06625])


class UnZeroEstUneValeur(Factures):
    """0 saisi (taux de TVA, total de frais offerts) : appliqué et gardé, jamais remplacé par la valeur d'office."""

    def test_facture_sans_contrat_sans_tva(self):
        self.donnees([contrat()])
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("await G.cliquer('button', '+ Nouvelle facture'); await G.saisir('#f_typefact', 'nonordinaire');")
        self.saisir(f_date="2026-03-10", f2_affaire="99TST", f2_nom="Fondation Exemple", f2_tva=0)
        self.page.faire("await G.cliquer('#card-hono-facture button', '+ Ligne'); await G.saisir('#hono-body input[placeholder]', 'Conseil');"
                        " for(const [i,v] of [[0,10],[1,100]]){ const n=[...document.querySelectorAll('#hono-body input[type=number]')][i]; n.value=v;"
                        " n.dispatchEvent(new Event('input',{bubbles:true})); }")
        self.assertEqual(self.lire("f_ttc"), [1000])
        self.enregistrer()
        self.modifier("99TST")
        self.assertEqual(self.lire("f_ttc", "f_tva", "f_tva_lbl"), [1000, 0, 0])
        self.enregistrer()
        f = self.enregistrees()[0]
        self.assertEqual((f["tva"], f["_ttc"]), (0, 1000))


    def test_contrat_sans_tva(self):
        """Contrat de 100'000 HT à 0 % de TVA : un acompte de 40 % vaut 40'000."""
        self.donnees([contrat(tva=0, httc=100000)])
        self.nouvelle("2026-03-10", ff_431b=40)
        self.assertEqual(self.lire("f_ttc", "f_tva_lbl"), [40000, 0])
        self.enregistrer()
        self.modifier("99TST")
        self.assertEqual(self.lire("f_ttc"), [40000])


    def test_frais_offerts(self):
        """Contrat à 3 % de frais, acompte de 40 % : total des frais mis à 0 → 43'240.00 en tout, gardé à la réouverture ; « ↺ auto » revient au calcul."""
        self.donnees([contrat(frais=3)])
        self.nouvelle("2026-03-10", ff_431b=40)
        self.assertEqual(self.lire("R_fsol", "R_tot_sol"), [1297.2, 44537.2])
        self.saisir(f_fttc=0)
        self.assertEqual(self.lire("R_fsol", "R_tot_sol"), [0, 43240])
        self.enregistrer()
        self.assertEqual(self.enregistrees()[0]["_fttc"], 0)
        self.modifier("99TST")
        self.assertEqual(self.lire("f_fttc", "R_tot_sol"), [0, 43240])
        self.page.faire("await G.cliquer('#f_fttc_auto');")
        self.assertEqual(self.lire("f_fttc", "R_tot_sol"), [1297.2, 44537.2])
        self.saisir(f_ttc=0)
        self.assertEqual(self.lire("R_sol"), [0])
        self.saisir(f_ttc="")                                      # champ vidé : le calcul
        self.assertEqual(self.lire("R_sol"), [43240])


class SaisieEtAcomptes(Factures):
    def test_date_de_paiement_gardee(self):
        """Facture payée (date saisie dans la liste), puis modifiée : la date de paiement reste."""
        self.donnees([contrat()], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 43240)])
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("await G.saisir('#tbody-factures input[type=date]', '2026-04-02');")
        self.modifier("FA26.01")
        self.enregistrer()
        f = self.enregistrees()[0]
        self.assertEqual((f.get("date_paiement"), f["statut"]), ("2026-04-02", "Payée"))

    def test_ligne_ajoutee_a_un_acompte(self):
        """Acompte 1 : 30 % et une maquette de 10'000 HT. L'acompte 2 la reprend : à 100 %, le total facturé comprend la maquette."""
        self.donnees([contrat(phases={"431b": 100})])
        self.nouvelle("2026-03-10", ff_431b=30)
        self.page.faire("await G.cliquer('#card-hono-facture button', '+ Ligne'); await G.saisir('#hono-body input[placeholder]', 'Maquette');"
                        " const n=[...document.querySelectorAll('#hono-body input[type=number]')]; n[0].value=100; n[0].dispatchEvent(new Event('input',{bubbles:true}));"
                        " n[1].value=100; n[1].dispatchEvent(new Event('input',{bubbles:true}));")
        self.enregistrer()
        self.assertEqual(self.net(0), 43240)                       # (30'000 + 10'000) × 1.081
        self.nouvelle("2026-04-10", ff_431b=100)
        self.assertEqual(self.lire("R_no", "R_sol"), [10000, 75670])
        self.enregistrer()
        self.assertEqual(self.net(0) + self.net(1), 118910)        # contrat 108'100 + maquette 10'810

    def test_date_changee_apres_le_choix_du_contrat(self):
        """Trois factures du contrat ; nouvelle facture, contrat choisi, puis date reculée : acomptes, référence et % repris suivent la date,
        dans les deux sens ; un % déjà saisi à la main reste."""
        self.donnees([contrat()], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 1000, phases={"431b": 10}),
                                   facture("f2", "FA26.02_99TST.AC02", "2026-05-10", 2000, phases={"431b": 20}),
                                   facture("f3", "FA26.03_99TST.AC03", "2026-09-10", 4000, phases={"431b": 30})])
        self.nouvelle("2026-12-01")
        self.assertEqual(self.lire("f_acc", "ff_431b"), [7000, 30])
        self.saisir(f_date="2026-04-01")
        self.assertEqual(self.lire("f_acc", "ff_431b"), [1000, 10])
        self.assertIn("FA26.01", self.champ("prev-inv-lbl"))
        self.saisir(ff_431b=15, f_date="2026-12-01")
        self.assertEqual(self.lire("f_acc", "ff_431b"), [7000, 15])

    def test_note_de_frais_entre_deux_acomptes(self):
        """Contrat à 108'100 TTC, frais 3 %. Un acompte de 10 % (10'810 et 324.30 de frais), puis une note de frais de 500 (son montant est gardé à la place des
        honoraires). Nouvelle facture à 20 % : les 500 sont des frais déjà reçus, jamais des honoraires ; % et référence viennent de l'acompte."""
        self.donnees([contrat(frais=3)], [
            facture("f1", "FA26.01_99TST.AC01", "2026-02-10", 10810, _fttc=324.3, phases={"431b": 10}),
            facture("f2", "FA26.02_99TST.NF01", "2026-03-10", 500, type="Note de frais n°1", hl=[{"lbl": "Copies", "heures": 5, "prix": 100, "amt": 462.5}])])
        self.nouvelle("2026-04-10")
        self.assertEqual(self.lire("ff_431b"), [10])
        self.assertIn("FA26.01", self.champ("prev-inv-lbl"))
        self.saisir(ff_431b=20)
        self.assertEqual(self.lire("f_ttc", "f_acc", "R_sol", "f_facc"), [21620, 10810, 10810, 824.3])
        self.enregistrer()
        self.assertEqual(self.net(2), 10810)

    def test_seconde_note_de_frais(self):
        """Après un acompte de 10 % et une note de frais de 500, une seconde note de frais (numéro « Manuel », une ligne de 100 HT) facture 108.10."""
        self.donnees([contrat()], [facture("f1", "FA26.01_99TST.AC01", "2026-02-10", 10810, phases={"431b": 10}),
                                   facture("f2", "FA26.02_99TST.NF01", "2026-03-10", 500, type="Note de frais n°1")])
        self.nouvelle("2026-04-10")
        self.page.faire("await G.cliquer('#card-hono-facture button', '+ Ligne'); await G.saisir('#hono-body input[placeholder]', 'Copies');"
                        " const n=[...document.querySelectorAll('#hono-body input[type=number]')]; n[0].value=1; n[0].dispatchEvent(new Event('input',{bubbles:true}));"
                        " n[1].value=100; n[1].dispatchEvent(new Event('input',{bubbles:true}));")
        self.saisir(f_num_manuel=True, f_num="FA26.03_99TST.NF02")
        self.assertEqual(self.lire("R_sol", "R_tot_sol"), [108.1, 108.1])

    def test_taux_de_tva_qui_n_est_plus_en_vigueur(self):
        """Contrat de 2022 à 7.7 % : une facture de 2026 l'annonce (le montant n'est pas changé d'office : des prestations d'avant 2024 restent à 7.7 %) ;
        rien pour une facture de 2023, ni pour un contrat à 8.1 % ou sans TVA."""
        for taux, date, dit in ((7.7, "2026-03-10", True), (7.7, "2023-03-10", False), (8.1, "2026-03-10", False), (0, "2026-03-10", False)):
            with self.subTest(taux=taux, date=date):
                self.donnees([contrat(date="2022-05-01", tva=taux)])
                self.nouvelle("2026-12-01", ff_431b=10)
                self.saisir(f_date=date)
                self.assertEqual(self.lire("f_ttc"), [10000 * (100 + taux) / 100])
                self.assertEqual(self.page.affiche("à la date de cette facture, le taux légal est de 8.10 %"), dit)

    def test_ordre_des_numeros_au_dela_de_99(self):
        """Même date : la facture n° 100 vient après la n° 99."""
        self.donnees([contrat()], [facture("f1", "FA26.99_99TST.AC01", "2026-03-10", 1000)])
        self.nouvelle("2026-03-10")
        self.saisir(f_num_manuel=True, f_num="FA26.100_99TST.AC02")
        self.choisir_contrat("99TST")
        self.assertEqual(self.lire("f_acc"), [1000])


class PrestationsDuContrat(Factures):
    def reprendre(self):
        self.page.faire("await G.cliquer('button', 'Reprendre du contrat');")

    def test_contrat_mixte(self):
        """Contrat de 100'000 HT dont 10'000 de prestations non ordinaires : « Reprendre du contrat » les montre à part, sans les compter
        deux fois — à 100 %, la facture vaut le contrat."""
        self.donnees([contrat(nonord=prestations(("Analyse", 10000))["nonord"])])
        self.nouvelle("2026-03-10", ff_431b=40, ff_432a=60)
        self.assertEqual(self.lire("f_ttc"), [108100])
        self.reprendre()
        self.assertEqual(self.lire("R_ho", "R_no", "f_ttc"), [90000, 10000, 108100])
        self.enregistrer()
        self.assertEqual(self.net(0), 108100)

    def test_option_non_facturee(self):
        """Une ligne en option (hors du total du contrat) n'est pas reprise dans la facture."""
        self.donnees([prestations(("Analyse", 10000), ("Variante", 5000, "option"), hht=10000, httc=10810)])
        self.nouvelle("2026-03-10")
        self.assertEqual(self.page.evaluer("[...document.querySelectorAll('#hono-body input[placeholder]')].map(e=>e.value)"), ["Analyse"])
        self.reprendre()
        self.page.faire("if(G.visible(document.getElementById('ch-confirm-ov'))) await G.cliquer('#ch-confirm-ov button', 'Remplacer');")
        self.assertEqual(self.lire("R_ht", "f_ttc"), [10000, 10810])

    def test_deux_prestations_au_meme_libelle(self):
        """« Relevé » 10 h à 100 et « Relevé » 20 h à 150, tout facturé (4'324 TTC), plus un troisième « Relevé » ajouté à la facture (1 h à 200) : la
        facture suivante reprend chaque ligne avec SES heures — cumul 4'540.20, déjà reçus, net 0."""
        releve = lambda heures, prix: {"lbl": "Relevé", "heures": heures, "hUnit": "h", "prix": prix, "pUnit": "Frs/h", "amt": heures * prix}
        lignes = [releve(10, 100), releve(20, 150)]
        self.donnees([prestations(hht=4000, httc=4324, nonord=lignes)],
                     [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 4540.2, phases={}, hl=[dict(l, fromContrat=True) for l in lignes] + [releve(1, 200)])])
        self.nouvelle("2026-04-10")
        self.assertEqual(self.lire("f_ttc", "f_acc", "R_sol"), [4540.2, 4540.2, 0])

    def test_forfait_plus_eleve_que_les_lignes(self):
        """Forfait de 12'972 TTC (12'000 HT) pour 11'000 HT de prestations : tout réalisé, la facture vaut le forfait, frais de 3 % compris (389.16). Une
        prestation pas finie : les heures réalisées seulement, même si l'autre en a davantage que prévu."""
        self.donnees([prestations(("Analyse", 10000), ("Rapport", 1000), hht=12000, httc=12972, frais=3, forfait=True)])
        self.nouvelle("2026-03-10")
        heures = ("for(const [i,v] of %s){ const n=[...document.querySelectorAll('#hono-body tr')].map(t=>t.querySelector('input[type=number]')).filter(Boolean)[i];"
                  " n.value=v; n.dispatchEvent(new Event('input',{bubbles:true})); }")
        self.page.faire(heures % "[[0,100],[1,10]]")
        self.assertEqual(self.lire("f_ttc", "f_fttc"), [12972, 389.16])
        self.page.faire(heures % "[[0,120],[1,5]]")
        self.assertEqual(self.lire("f_ttc"), [13512.5])              # (12'000 + 500) × 1.081

    def test_frais_et_arrondi_du_contrat(self):
        """Prestations non ordinaires : 6'750 HT arrondis à 6'700 au contrat → 7'242.70 TTC à 100 %, jamais plus que le contrat ; frais de
        3 % calculés après rabais, comme au contrat (10'000 − 5 % = 9'500 → frais 285 HT, 308.08 TTC)."""
        self.donnees([prestations(("Étude", 6750), hht=6700, httc=7242.7, frais=3)])
        self.nouvelle("2026-03-10")
        self.reprendre()
        self.page.faire("if(G.visible(document.getElementById('ch-confirm-ov'))) await G.cliquer('#ch-confirm-ov button', 'Remplacer');")
        self.assertEqual(self.lire("f_ttc", "f_fttc"), [7242.7, 217.28])
        self.donnees([prestations(("Étude", 10000), hht=9500, httc=10269.5, rabais=5, frais=3)])
        self.nouvelle("2026-03-10")
        self.reprendre()
        self.page.faire("if(G.visible(document.getElementById('ch-confirm-ov'))) await G.cliquer('#ch-confirm-ov button', 'Remplacer');")
        self.assertEqual(self.lire("f_ttc", "f_fttc"), [10269.5, 308.08])


class ContratEnParties(Factures):
    """Contrat de 458'500 HT en deux parties : 430'900 (mandat complet) et 27'600 (avant-projet seul, 3 % + 6 %). Avant-projet réalisé = 9 % de la première
    et toute la seconde : 38'781 + 27'600 = 66'381 HT, 71'757.86 TTC — quelle que soit la partie affichée quand le contrat a été enregistré."""
    COMPLET = {"431a": 3, "431b": 6, "432a": 13, "432b": 4, "432c": 4, "433": 2.5, "441a": 10, "441b": 8, "451a": 15, "451b": 1, "452a": 6, "452b": 23, "453a": 1,
               "453b": 1, "453c": 1.5, "453d": 1}
    AVANT_PROJET = {"431a": 3, "431b": 6}

    def en_parties(self, affichee, **champs):
        def partie(nom, total, phases):
            return {"name": nom, "H": total, "phases": phases, "detail": {"checks": {"ch_chk_ord": True},
                    "inputs": {"ch_rabais": "0", "ch_tva": "8.1", "ch_res_ht": str(total)}, "dsets": {"ch_res_ht": {"manual": "1"}}}}
        return contrat(hht=458500, httc=495638.5, phases=affichee, ouvrages=[partie("Maison", 430900, self.COMPLET), partie("Commerce", 27600, self.AVANT_PROJET)], **champs)

    def test_avant_projet_realise(self):
        for affichee in (self.COMPLET, self.AVANT_PROJET):
            self.donnees([self.en_parties(affichee)])
            self.nouvelle("2026-03-10", ff_431a=3, ff_431b=6)
            self.assertEqual(self.lire("f_ttc", "fc_431b", "fc_453d"), [71757.86, 6, 1])
            self.enregistrer()
            self.assertEqual(self.net(0), 71757.86)
            self.modifier("99TST")
            self.assertEqual(self.lire("f_ttc"), [71757.86])

    def test_tout_realise(self):
        """100 % de chaque phase = le contrat entier."""
        self.donnees([self.en_parties(self.AVANT_PROJET)])
        self.nouvelle("2026-03-10", **{"ff_" + k: v for k, v in self.COMPLET.items()})
        self.assertEqual(self.lire("f_ttc"), [495638.5])


class StockageEtIdentifiants(Factures):
    def test_stockage_plein(self):
        """Stockage du navigateur plein : la facture n'est pas enregistrée — l'app le dit et garde la saisie ouverte."""
        self.donnees([contrat()])
        self.nouvelle("2026-03-10", ff_431b=40)
        # décor : stockage du navigateur rempli jusqu'au dernier octet
        self.page.evaluer("(()=>{ let n=1<<20, i=0; while(n>=1){ try{ localStorage.setItem('x-plein-'+(i++), 'x'.repeat(n)); }catch(e){ n=n>>1; } } return true; })()")
        self.page.faire("await G.cliquer('#btn-save-facture');")
        self.assertIn("NON enregistré", self.page.visible())
        self.assertTrue(self.page.evaluer("window.__geste.visible(document.getElementById('btn-save-facture'))"))
        self.assertEqual(self.enregistrees(), [])
        self.page.faire("await G.cliquer('#ch-confirm-ov button', 'OK'); for(const k of Object.keys(localStorage)) if(k.startsWith('x-plein-')) localStorage.removeItem(k);")
        self.enregistrer()
        self.assertEqual(self.net(0), 43240)

    def test_deux_factures_au_meme_identifiant(self):
        """Deux factures importées avec le même identifiant : la seconde en reçoit un nouveau, l'app l'annonce (numéro, date, montant),
        et chaque ligne de la liste agit sur sa facture."""
        self.donnees([contrat()], [facture("f1", "FA18.01_99TST.AC01", "2018-03-10", 1111),
                                   facture("f1", "FA18.01_99TST.AC01", "2018-05-10", 2222)])
        self.assertIn("2 222.00", self.page.visible())
        self.assertEqual(len({f["id"] for f in self.enregistrees()}), 2)
        self.page.faire("if(G.visible(document.getElementById('ch-confirm-ov'))) await G.cliquer('#ch-confirm-ov button', 'OK');")
        self.page.ouvrir_carte("Factures", "Liste des factures")
        self.page.faire("const l=await G.trouve('#tbody-factures tr', '2 222.00'); await G.saisir('input[type=date]', '2018-06-01', l);")
        self.assertEqual([f.get("date_paiement") for f in self.enregistrees()], [None, "2018-06-01"])


class DeuxOnglets(Factures):
    """Facturation ouverte dans deux onglets du même navigateur : ce que l'un enregistre, l'autre ne l'efface pas."""

    def setUp(self):
        self.donnees([contrat(id="c1", affaire="99UN"), contrat(id="c2", affaire="99DEUX")], sa_collaborateurs=[], sa_pv_data={})
        self.page.evaluer("localStorage.removeItem('sa_ui_state'), true")    # décor : le second onglet s'ouvre sur l'accueil, pas sur l'écran du test d'avant
        self.autre = self.page.nav.onglet(self.page.pages.url("Facturation.html"))
        self.addCleanup(self.autre.arreter)
        outillage.attendre(lambda: self.autre.evaluer("document.readyState==='complete' && typeof srv7788==='function'"), 60)
        self.autre.poser_gestes()

    def envoye(self, onglet, affaire):
        onglet.evaluer("(async()=>{ const G=window.__geste; %s return true; })()" % (
            "if(!G.visible(document.getElementById('tbody-contrats'))){ if(!G.visible(document.querySelector('#panel-home.on .home-card'))) await G.cliquer('button','Accueil');"
            " await G.cliquer('.panel.on .home-card','Contrats'); await G.cliquer('.panel.on .home-card','Liste des contrats'); }"
            " const l=await G.trouve('#tbody-contrats tr', %s); await G.cliquer('span[title]','Marquer comme envoyé',l);" % json.dumps(affaire)))

    def etats(self):
        return {c["affaire"]: bool(c.get("envoye")) for c in json.loads(self.page.evaluer("localStorage.getItem('sa_contrats')"))}

    def test_deux_contrats(self):
        self.envoye(self.page, "99UN")
        # Chrome transmet le stockage d'un onglet à l'autre en quelques millisecondes : attendre que le second l'ait reçu
        outillage.attendre(lambda: "envoye" in (self.autre.evaluer("localStorage.getItem('sa_contrats')") or ""), 10)
        self.envoye(self.autre, "99DEUX")
        attendu = {"99UN": True, "99DEUX": True}
        self.assertEqual(outillage.attendre_que(self.etats, lambda e: e["99DEUX"], 10), attendu)
        # même contrat modifié des deux côtés : la version du second est gardée, et il en est averti
        self.page.faire("const l=await G.trouve('#tbody-contrats tr','99UN'); await G.cliquer('span[title]','Marquer comme signé',l);")
        outillage.attendre(lambda: "signeLe" in (self.autre.evaluer("localStorage.getItem('sa_contrats')") or ""), 10)
        self.autre.evaluer("(async()=>{ const G=window.__geste, l=await G.trouve('#tbody-contrats tr','99UN'); await G.cliquer('span[title]','Marquer comme annulé',l); return true; })()")
        self.assertIn("autre fenêtre", self.autre.evaluer("(document.getElementById('app-toast')||{}).textContent||''"))


    def test_pv_de_l_un_garde_quand_l_autre_enregistre_un_collaborateur(self):
        """Le second onglet, ouvert avant, n'a jamais touché aux PV : en enregistrant autre chose, il ne remet pas leur ancienne liste."""
        self.page.ouvrir_carte("Affaires", "PV de chantier")
        self.page.faire("await G.cliquer('button','✚'); await G.cliquer('#pv_aff_ls div','99UN');")
        pvs = lambda o: list(json.loads(o.evaluer("localStorage.getItem('sa_pv_data')") or "{}"))
        outillage.attendre(lambda: pvs(self.autre) == ["99UN"], 10)
        self.autre.evaluer("(async()=>{ const G=window.__geste; await G.cliquer('.panel.on .home-card','Admin'); await G.cliquer('.panel.on .home-card','Collaborateurs');"
                           " await G.saisir('#cb_nom','Personne fictive'); await G.saisir('#cb_tarif','100'); await G.cliquer('button','+ Ajouter'); return true; })()")
        noms = lambda: [c["nom"] for c in json.loads(self.page.evaluer("localStorage.getItem('sa_collaborateurs')") or "[]")]
        self.assertEqual(outillage.attendre_que(noms, bool, 10), ["Personne fictive"])
        self.assertEqual(pvs(self.page), ["99UN"])

    def dans(self, onglet, gestes):
        """Suite de gestes dans l'un des deux onglets."""
        onglet.evaluer("(async()=>{ const G=window.__geste; %s return true; })()" % gestes)

    def ecran(self, onglet, *cartes):
        self.dans(onglet, "if(!G.visible(document.querySelector('#panel-home.on .home-card'))) await G.cliquer('button','Accueil');"
                  + "".join(" await G.cliquer('.panel.on .home-card',%s);" % json.dumps(c) for c in cartes))

    def test_pv_ajoutes_dans_les_deux_onglets(self):
        """Chaque onglet, ouvert sur les PV avant l'autre ajout, ajoute une affaire : les deux restent."""
        pvs = lambda: sorted(json.loads(self.page.evaluer("localStorage.getItem('sa_pv_data')") or "{}"))
        for onglet in (self.page, self.autre):
            self.ecran(onglet, "Affaires", "PV de chantier")
        ajouter = "await G.cliquer('button','✚'); await G.cliquer('#pv_aff_ls div','%s');"
        self.dans(self.page, ajouter % "99UN")
        outillage.attendre(lambda: "99UN" in (self.autre.evaluer("localStorage.getItem('sa_pv_data')") or ""), 10)
        self.dans(self.autre, ajouter % "99DEUX")
        self.assertEqual(outillage.attendre_que(pvs, lambda l: "99DEUX" in l, 10), ["99DEUX", "99UN"])

    def test_collaborateurs_ajoutes_dans_les_deux_onglets(self):
        """Même règle pour une liste ; un collaborateur modifié des deux côtés garde la version du second, qui en est averti."""
        lus = lambda: {c["nom"]: c["tarif"] for c in json.loads(self.page.evaluer("localStorage.getItem('sa_collaborateurs')") or "[]")}
        for onglet in (self.page, self.autre):
            self.ecran(onglet, "Admin", "Collaborateurs")
        ajouter = "await G.saisir('#cb_nom','%s'); await G.saisir('#cb_tarif','100'); await G.cliquer('button','+ Ajouter');"
        self.dans(self.page, ajouter % "Un fictif")
        outillage.attendre(lambda: "Un fictif" in (self.autre.evaluer("localStorage.getItem('sa_collaborateurs')") or ""), 10)
        self.dans(self.autre, ajouter % "Deux fictif")
        self.assertEqual(outillage.attendre_que(lus, lambda l: "Deux fictif" in l, 10), {"Un fictif": 100, "Deux fictif": 100})
        tarif = "const l=await G.trouve('#collab-body tr','Un fictif'); await G.cliquer('button','Modifier',l); await G.saisir('#cb_tarif','%d'); await G.cliquer('#cb_save_btn');"
        self.dans(self.page, tarif % 110)
        outillage.attendre(lambda: "110" in (self.autre.evaluer("localStorage.getItem('sa_collaborateurs')") or ""), 10)
        self.dans(self.autre, tarif % 120)
        self.assertEqual(outillage.attendre_que(lus, lambda l: l["Un fictif"] == 120, 10)["Un fictif"], 120)
        self.assertIn("autre fenêtre", self.autre.evaluer("(document.getElementById('app-toast')||{}).textContent||''"))


class RepriseDeLaSaisie(Factures):
    def test_nouvelle_facture_en_cours_et_page_rechargee(self):
        """Une nouvelle facture commencée, puis la page rechargée : la saisie revient comme nouvelle facture ; celle déjà enregistrée n'est pas touchée."""
        self.donnees([contrat()], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 43240, statut="Payée", date_paiement="2026-03-20", phases={"431b": 40})])
        self.nouvelle("2026-04-10", ff_432a=30)
        numero = self.champ("f_num")
        outillage.attendre(lambda: '"ff_432a":"30"' in (self.page.evaluer("localStorage.getItem('sa_fact_draft')") or ""), 10)     # décor : brouillon écrit
        self.page.ouvrir(None)                                    # la page est rechargée deux fois de suite
        self.assertIn("Reprise", outillage.attendre_que(self.page.message, lambda m: "Reprise" in m, 10))
        self.assertEqual((self.champ("f_num"), self.lire("ff_431b", "ff_432a", "f_acc")), (numero, [40, 30, 43240]))
        self.assertTrue(self.page.affiche("Créer la facture"))
        self.assertIn("Nouvelle facture", self.champ("saisie-title"))
        self.assertIn("Immeuble Les Exemples", self.champ("ci-proj"))
        self.enregistrer()
        self.assertEqual([(f["num"], round(f["_ttc"], 2), f.get("date_paiement")) for f in self.enregistrees()],
                         [("FA26.01_99TST.AC01", 43240, "2026-03-20"), (numero, 32430, None)])


class Cockpit(Factures):
    def test_facture_de_frais_seuls(self):
        """Contrat de 108'100 TTC facturé en entier, puis une facture de frais seuls (net d'honoraires : 0) : 108'100 facturés, pas le double."""
        self.donnees([contrat(frais=3)], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 108100),
                                          facture("f2", "FA26.02_99TST.FF", "2026-04-10", 0, ttc=108100, _brut_ttc=108100, _fttc=3243, fttc=3243)])
        self.page.ouvrir_carte("Cockpit", "au format tableur")
        lignes = self.page.evaluer("document.getElementById('panel-cockpit').innerText").split("\n")
        chiffre = lambda titre: nombre(lignes[lignes.index(titre) + 1])
        self.assertEqual([chiffre(t) for t in ("ENGAGÉ DEPUIS CRÉATION", "FACTURÉ DEPUIS CRÉATION", "FACTURES OUVERTES")], [108100] * 3)

    def test_note_de_frais(self):
        """Une note de frais garde son montant à la place des honoraires : c'est un frais, elle ne compte pas dans les honoraires facturés
        (comme dans SUBGestion 3) ; reconnue par son type ou par son numéro."""
        self.donnees([contrat()], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 43240),
                                   facture("f2", "FA26.02_99TST.NF01", "2026-04-10", 500, type="Note de frais n°1"),
                                   facture("f3", "FA26.03_99TST.NFF", "2026-05-10", 581, type="")])
        self.page.ouvrir_carte("Cockpit", "au format tableur")
        lignes = self.page.evaluer("document.getElementById('panel-cockpit').innerText").split("\n")
        self.assertEqual(nombre(lignes[lignes.index("FACTURÉ DEPUIS CRÉATION") + 1]), 43240)


class Dates(Factures):
    def test_echeance_au_passage_a_l_heure_d_ete(self):
        self.donnees([contrat()])
        self.nouvelle("2026-03-10", ff_431b=10)
        self.enregistrer()
        self.assertEqual(self.enregistrees()[0]["ech"], "2026-03-30")


class DateTapeeAuClavier(Factures):
    """Chrome donne une date dès le premier chiffre de l'année (0002) : une date tapée n'est enregistrée qu'à la sortie du champ, ou par Entrée."""

    def taper(self, champ_js, *touches):
        self.page.faire("(await G.attendre(()=>%s)).focus();" % champ_js)
        ordre = self.page.evaluer("new Intl.DateTimeFormat(navigator.language).formatToParts(new Date()).map(x=>x.type)")      # cases du champ : selon la langue
        jour, *fin = touches
        self.page.nav.frapper(*"".join({"day": jour[:2], "month": jour[2:4], "year": jour[4:]}.get(t, "") for t in ordre), *fin)

    def paiements(self):
        return [(f.get("date_paiement"), f["statut"]) for f in self.enregistrees()]

    def test_date_de_paiement(self):
        """Deux dates tapées de suite dans la liste (la seconde après un clic dans son champ), puis une année incomplète : refusée, et dite."""
        self.donnees([contrat()], [facture("f1", "FA26.01_99TST.AC01", "2026-03-10", 1000, ech="2099-01-01"),
                                   facture("f2", "FA26.02_99TST.AC02", "2026-04-10", 1000, ech="2099-01-01", date_paiement="2026-10-05", statut="Payée")])
        self.page.ouvrir_carte("Factures", "Liste des factures")
        champ = "[...document.querySelectorAll('#tbody-factures tr')].find(t=>t.textContent.includes('%s')).querySelector('input[type=date]')"
        self.taper(champ % "FA26.01", "28112026")
        self.assertEqual(self.paiements()[0], (None, "Envoyée"))
        self.taper(champ % "FA26.02", "29112026", "Enter")
        attendu = [("2026-11-28", "Payée"), ("2026-11-29", "Payée")]
        self.assertEqual(outillage.attendre_que(self.paiements, lambda p: p == attendu, 5), attendu)
        self.taper(champ % "FA26.02", "301126", "Enter")
        self.assertIn("Date incomplète", outillage.attendre_que(self.page.message, bool, 5))
        self.assertEqual((self.paiements(), self.page.evaluer((champ % "FA26.02") + ".value")), (attendu, "2026-11-29"))

    def test_date_de_seance_d_un_pv(self):
        """La date est enregistrée quand on passe au champ suivant, qui garde le curseur."""
        pv = {"id": "pv1", "num": 1, "date": "2026-12-01", "redac": "2026-12-01", "heure": "08:30", "statut": "annotation", "presH": {}, "pres": {}, "secs": []}
        self.donnees([contrat()], sa_pv_data={"99TST": {"cfg": {"cfc": ["211"], "ent": {}, "interv": [], "gen": []}, "pvs": [pv]}})
        self.page.ouvrir_carte("Affaires", "PV de chantier")
        self.page.faire("await G.cliquer('#pv_out *', '99TST'); await G.cliquer('#pv_out button', 'Ouvrir');")
        champ = "[...document.querySelectorAll('#pv_out .pv-meta label')].find(l=>l.textContent.startsWith('%s'))?.querySelector('input')"
        self.taper(champ % "Séance du", "28112026")
        self.page.evaluer("(%s).focus(), true" % (champ % "Heure"))
        date = lambda: json.loads(self.page.evaluer("localStorage.getItem('sa_pv_data')"))["99TST"]["pvs"][0]["date"]
        self.assertEqual(outillage.attendre_que(date, lambda d: d == "2026-11-28", 5), "2026-11-28")
        self.assertTrue(self.page.evaluer("document.activeElement===(%s)" % (champ % "Heure")))


class FactureAnnulee(Factures):
    def test_echeance_passee_elle_reste_annulee(self):
        """Ouvrir la liste marque « Impayée » les factures échues ; une facture annulée n'est due par personne."""
        self.donnees([contrat()], [facture("f1", "FA25.01_99TST.AC01", "2025-01-10", 1000, ech="2025-02-10", statut="Annulée"),
                                   facture("f2", "FA25.02_99TST.AC02", "2025-01-10", 1000, ech="2025-02-10")])
        self.page.ouvrir_carte("Factures", "Liste des factures")
        statuts = lambda: {f["id"]: f["statut"] for f in json.loads(self.page.evaluer("localStorage.getItem('sa_factures5')"))}
        self.assertEqual(outillage.attendre_que(statuts, lambda s: s["f2"] == "Impayée", 10), {"f1": "Annulée", "f2": "Impayée"})


if __name__ == "__main__":
    unittest.main()
