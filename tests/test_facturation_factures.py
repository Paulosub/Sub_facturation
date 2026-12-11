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

    def donnees(self, contrats, factures=()):
        self.page.ouvrir(None)
        self.page.importer({"_app": "Substances Architectes — Facturation", "_version": 2, "sa_contrats": list(contrats),
                            "sa_factures5": list(factures)})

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
        self.donnees([contrat(id="c1", affaire="99UN"), contrat(id="c2", affaire="99DEUX")])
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


class Dates(Factures):
    def test_echeance_au_passage_a_l_heure_d_ete(self):
        self.donnees([contrat()])
        self.nouvelle("2026-03-10", ff_431b=10)
        self.enregistrer()
        self.assertEqual(self.enregistrees()[0]["ech"], "2026-03-30")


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
