# -*- coding: utf-8 -*-
"""Couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre. Fiche projet ▸ Vue
d'ensemble : calendrier des heures (22.12.2026). Le contrat est comparé à TOUTES les heures du mandat, pas aux derniers mois. Données fictives."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

MOI, PROJET, SANS, PHASE = 9701, 9710, 9711, 9720


def heure(i, projet, phase, annee, mois, h):
    return {"ID": i, "PROJECT_ID": projet, "STAFF_ID": MOI, "PHASE_ID": phase, "TIMEYEAR": annee, "TIMEMONTH": mois, "TIMEDAY": 4,
            "TIMEPERIOD": h, "TIMEHOUR1": 8, "TIMEMINUTE1": 0, "TIMEHOUR2": 8 + h, "TIMEMINUTE2": 0, "ISCHARGEABLE": 1}


def base():
    """99ESS : 12 h prévues ; 10 h en mars 2023, 5 h en juin 2023 (contrat dépassé ce mois-là), 1 h en novembre 2026. 99TOP : 3 h, rien de prévu."""
    b = outillage.base_avec(
        project=[{"ID": PROJET, "NUMBER": "99ESS", "TITLE": "Immeuble fictif", "PROJECTSTATECODE": 2},
                 {"ID": SANS, "NUMBER": "99TOP", "TITLE": "Villa fictive", "PROJECTSTATECODE": 2}],
        projectphase=[{"ID": PHASE, "PROJECT_ID": PROJET, "NUMBER": 3, "NAMEFR": "Étude du projet", "TIMEBUDGET": 12}],
        timelog=[heure(9790, PROJET, PHASE, 2023, 2, 10), heure(9791, PROJET, PHASE, 2023, 5, 5), heure(9792, PROJET, None, 2026, 10, 1),
                 heure(9793, SANS, None, 2026, 10, 3)])
    outillage.fiche_liee(b, "admin", MOI, 9751)
    return b


class HonorairesTravailEtFactures(unittest.TestCase):
    """Onglet Contrat : le graphique compare le coût de revient aux honoraires et au facturé, tous hors taxes. 16 h à 100 CHF = 1'600 ; contrat 1'000 HT ;
    une facture de 2023 de 538.50 TTC (500 HT au taux de l'époque, 7,7 %), une annulée, une note de frais (jamais des honoraires)."""

    def test_valeurs_du_graphique(self):
        b = base()
        outillage.ajouter(b, "staffrate", {"ID": 9770, "STAFF_ID": MOI, "VALIDFROM": "2020-01-01", "RATE": 100})
        p = outillage.PosteBureau(b).demarrer()
        self.addCleanup(p.arreter)
        p.nas.deposer_kv(p.adm, "sa_contrats", [{"id": "c1", "affaire": "99ESS", "projet": "Immeuble fictif", "nom": "Client fictif", "hht": 1000, "httc": 1081,
                                                 "tva": 8.1, "date": "2023-01-15", "phases": {"431a": 100}}])
        f = {"contrat_id": "c1", "type": "Acompte 1", "date": "2023-04-01", "ech": "2023-04-30", "_ttc": 538.5, "_fttc": 0, "statut": "Payée"}
        p.nas.deposer_kv(p.adm, "sa_factures5", [dict(f, id="f1", num="FA23.01_99ESS.AC01"), dict(f, id="f2", num="FA23.02_99ESS.AC02", statut="Annulée"),
                                                 dict(f, id="f3", num="FA23.03_99ESS.NF01", type="Note de frais 1", _ttc=99)])
        p.connecter("admin")
        p.ouvrir_par_la_recherche("Immeuble fictif")
        p.cliquer(".sg-onglets button", "Contrat")
        t = outillage.attendre_que(lambda: p.evaluer("(document.querySelector('.sgtj svg')||{getAttribute(){return ''}}).getAttribute('aria-label')"), bool, 20)
        self.assertEqual(t, "Honoraires 1'000 CHF HT, coût de revient 1'600 CHF, facturé 500 CHF HT")
        self.assertIn("honoraires dépassés en juin 2023", p.evaluer("document.querySelector('.sgtj').textContent"))


class MontantDuContratManquant(unittest.TestCase):
    """Onglet Contrat (22.12.2026) : des contrats enregistrés sans montant ne donnent ni marge ni honoraires / h (avant : marge = − coût de revient), et ne sont
    pas annoncés comme « Pas de contrat relié ». 46 h à 100 CHF = 4'600 CHF de coût de revient."""

    def onglet_contrat(self, contrats):
        b = base()
        outillage.ajouter(b, "staffrate", {"ID": 9770, "STAFF_ID": MOI, "VALIDFROM": "2020-01-01", "RATE": 100})
        for i in range(3):
            outillage.ajouter(b, "timelog", dict(heure(9795 + i, PROJET, PHASE, 2024, i, 10)))
        p = outillage.PosteBureau(b).demarrer()
        self.addCleanup(p.arreter)
        p.nas.deposer_kv(p.adm, "sa_contrats", contrats)
        self.p = p
        p.connecter("admin")
        p.ouvrir_par_la_recherche("Immeuble fictif")
        p.cliquer(".sg-onglets button", "Contrat")
        p.texte("Coût de revient moyen", 20)
        return (" ".join(p.evaluer("document.querySelector('#sg-onglet').innerText").split()),
                p.evaluer("[...document.querySelectorAll('.sg-phk')].map(e=>e.innerText.replace(/\\s+/g,' ').trim())"),
                p.evaluer("[...document.querySelectorAll('.sg-phc tr.tot td')].map(e=>e.innerText.trim())"))

    CONTRAT = {"affaire": "99ESS", "projet": "Immeuble fictif", "nom": "Client fictif", "tva": 8.1, "date": "2023-01-15", "phases": {"431a": 100}}

    def test_contrats_sans_montant(self):
        t, chiffres, total = self.onglet_contrat([dict(self.CONTRAT, id="c1", hht=0, httc=0), dict(self.CONTRAT, id="c2", hht=0, httc=0)])
        self.assertIn("Marge bénéficiaire montant du contrat manquant", chiffres)
        self.assertIn("Gain par heure —", chiffres)
        self.assertNotRegex(t, r"[-−]4.600")
        self.assertNotIn("Pas de contrat relié", t)
        self.assertIn("Montant du contrat manquant (46.00 h saisies)", t)
        self.assertEqual((total[5], total[6], total[7]), ("4'600", "—", "—"), total)

    def test_contrat_avec_montant(self):
        t, chiffres, total = self.onglet_contrat([dict(self.CONTRAT, id="c1", hht=1000, httc=1081)])
        self.assertIn("Marge bénéficiaire -3'600 CHF", [x.replace("CHF", " CHF").replace("  ", " ") for x in chiffres])
        self.assertNotIn("ontant du contrat manquant", t)
        self.assertEqual(total[6], "-3'600", total)

    def test_contrat_sans_repartition_par_phase(self):
        """Montant sans % par phase : la marge du projet est juste, celle des phases est inconnue (avant : − coût de revient de chaque phase)."""
        t, chiffres, total = self.onglet_contrat([dict(self.CONTRAT, id="c1", hht=1000, httc=1081, phases={})])
        self.assertEqual(total[6], "-3'600", total)
        phase = self.p.evaluer("[...[...document.querySelectorAll('.sg-phc tr')].find(r=>/tude du projet/.test(r.textContent)).children].map(e=>e.innerText.trim())")
        self.assertEqual((phase[5], phase[6], phase[7]), ("4'500", "—", "—"), phase)
        self.assertEqual(self.p.evaluer("document.querySelectorAll('.sg-phc tr:not(.tot) .sg-db').length"), 0)
        self.assertIn("Répartition par phase manquante", t)

    def test_aucun_contrat(self):
        t, chiffres, total = self.onglet_contrat([])
        self.assertIn("Pas de contrat relié (46.00 h saisies)", t)
        self.assertNotRegex(t, r"[-−]4.600")
        self.assertIn("Marge bénéficiaire —", chiffres)


class CalendrierDesHeures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def vue(self, projet, attendu):
        self.p.ouvrir_par_la_recherche(projet)
        self.p.cliquer(".sg-onglets button", "Vue d’ensemble")
        t = " ".join(self.p.texte(attendu, 20).split())
        self.assertIn(attendu, t)
        return t

    def test_heures_au_dela_du_contrat_et_mois_du_depassement(self):
        t = self.vue("Immeuble fictif", "Au-delà du contrat depuis juin 2023")
        for x in ("Heures saisies 16.00", "Prévues au contrat 12.00", "+4.00"):
            self.assertIn(x, t)

    def test_projet_sans_heures_prevues_jamais_en_depassement(self):
        t = self.vue("Villa fictive", "Prévues au contrat aucune".split(" aucune")[0])
        self.assertIn("Prévues au contrat aucune", t)
        self.assertIn("Heures saisies 3.00", t)
        self.assertNotIn("Au-delà", t)


if __name__ == "__main__":
    unittest.main()
