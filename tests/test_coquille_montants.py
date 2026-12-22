# -*- coding: utf-8 -*-
"""Montants facturés d'une affaire dans la coquille : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un
Chrome sans fenêtre. Honoraires et frais sont séparés partout (décision du 01.11.2026) : une note de frais est un frais, jamais des honoraires —
les mêmes chiffres dans la page Factures, le tableau de bord, la Rentabilité et la fiche de l'affaire."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

CONTRAT = {"id": "c-88ESS", "affaire": "88ESS", "nom": "Client fictif", "projet": "Affaire fictive", "hht": 100000, "httc": 108100, "tva": 8.1,
           "date": "2026-01-05", "signe": True}
ACOMPTE = {"id": "f1", "num": "FA99.01_88ESS.AC01", "type": "Acompte", "contrat_id": "c-88ESS", "statut": "Payée", "date": "2026-02-02",
           "date_paiement": "2026-02-20", "_ttc": 43240, "_fttc": 0}
NOTE = {"id": "f2", "num": "FA99.02_88ESS.NFF", "type": "Note de frais finale", "contrat_id": "c-88ESS", "statut": "Payée", "date": "2026-03-02",
        "date_paiement": "2026-03-20", "_ttc": 1081}

# facture de frais seuls : net d'honoraires 0 ; « ttc » y est le cumul avant acomptes, jamais un montant facturé
FRAIS_SEULS = {"id": "f3", "num": "FA99.03_88ESS.AC02", "type": "Acompte", "contrat_id": "c-88ESS", "statut": "Payée", "date": "2026-04-02",
               "date_paiement": "2026-04-20", "ttc": 43240, "_ttc": 0, "_fttc": 540}


class FraisEtHonoraires(unittest.TestCase):
    """100'000 HT (108'100 TTC) ; facturé : un acompte de 40'000 HT (43'240 TTC), une note de frais de 1'081 TTC et une facture de 540 de frais
    seuls ; 20 h à 100 CHF/h."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("admin")
        outillage.enregistrement(b, "timelog", outillage.HEURE_FH).update(TIMEPERIOD=20)
        outillage.ajouter(b, "staffrate", {"ID": 9101, "STAFF_ID": outillage.STAFF_FH, "VALIDFROM": "2020-01-01", "RATE": 100})
        cls.p = outillage.PosteBureau(b).demarrer()
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [CONTRAT])
        cls.p.nas.deposer_kv(cls.p.adm, "sa_factures5", [ACOMPTE, NOTE, FRAIS_SEULS])
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def texte(self, contient):
        """Texte de l'écran, espaces et apostrophes des montants ramenés à une seule forme."""
        return " ".join(self.p.texte(contient, 30).replace("’", "'").split())

    def test_tableau_de_bord_factures(self):
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.cliquer("#main tr[data-go]", "88ESS")
        self.p.cliquer("#main button", "Tableau de bord du projet")
        self.p.cliquer("#main .sg-onglets button", "Factures")
        t = self.texte("SOLDE À FACTURER")
        self.assertIn("43'240", t)
        self.assertIn("64'860", t)
        self.assertNotIn("44'321", t)
        self.assertNotIn("86'480", t)

    def test_rentabilite(self):
        self.p.ouvrir_par_le_menu("nx-renta")
        t = self.texte("88ESS")
        self.assertIn("40'000", t)                                  # facturé HT
        self.assertIn("38'000", t)                                  # marge = facturé HT − coût de revient (2'000)
        self.assertNotIn("41'000", t)

    def test_fiche_de_l_affaire(self):
        self.p.ouvrir_par_le_menu("affd-gestion")
        self.assertIn("108'100 40 % facturé", self.texte("40 % facturé"))          # colonne Honoraires TTC, remplie dès que Facturation est lue
        self.p.cliquer("#main td", "88ESS")
        t = self.texte("Honoraires facturés")
        self.assertIn("43'240 TTC · 40 %", t)
        self.assertIn("Frais facturés 1'621 TTC", t)


class ContratSansTva(unittest.TestCase):
    """Contrat à TVA 0 % (maître de l'ouvrage à l'étranger) enregistré sans montant hors taxe : 50'000, dont 20'000 facturés. Hors taxe = TTC :
    0 est un taux, jamais « taux habituel »."""

    def test_rentabilite(self):
        p = outillage.PosteBureau(outillage.base_feuille("admin")).demarrer()
        self.addCleanup(p.arreter)
        p.nas.deposer_kv(p.adm, "sa_contrats", [dict(CONTRAT, tva=0, hht=0, httc=50000)])
        p.nas.deposer_kv(p.adm, "sa_factures5", [dict(ACOMPTE, _ttc=20000)])
        p.connecter("admin")
        p.ouvrir_par_le_menu("nx-renta")
        t = " ".join(p.texte("88ESS", 30).replace("’", "'").split())
        self.assertIn("50'000", t)
        self.assertIn("20'000 40 %", t.replace("·", " ").replace("  ", " "))
        self.assertNotIn("46'253", t)                               # 50'000 ÷ 1.081
        self.assertNotIn("18'501", t)                               # 20'000 ÷ 1.081


def partie(nom, ht, phases):
    """Partie d'ouvrage d'un contrat, Total HT arrêté à la main."""
    return {"name": nom, "H": ht, "phases": phases, "detail": {"checks": {"ch_chk_ord": True}, "inputs": {"ch_rabais": "0", "ch_tva": "8.1", "ch_res_ht": str(ht)},
            "dsets": {"ch_res_ht": {"manual": "1"}}}}


class ContratEnParties(unittest.TestCase):
    """200'000 HT en deux parties de 100'000 : Maison (avant-projet 50 %, exécution 50 %) et Commerce (exécution seule). Avant-projet = 50'000,
    exécution = 150'000 : la répartition de la facture, partout. 40 h d'avant-projet saisies sur 100 au contrat, rien de facturé :
    40 % de 50'000 = 20'000 HT, 21'620 TTC."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "projectphase", {"ID": 8101, "PROJECT_ID": outillage.PROJET_FH, "NUMBER": 3, "NAMEFR": "Étude du projet", "TIMEBUDGET": 100},
                          {"ID": 8102, "PROJECT_ID": outillage.PROJET_FH, "NUMBER": 5, "NAMEFR": "Réalisation", "TIMEBUDGET": 300})
        outillage.ajouter(b, "projectsubphase", {"ID": 8111, "PROJECTPHASE_ID": 8101, "NUMBER": 31, "NAMEFR": "Avant-projet", "TIMEBUDGET": 100},
                          {"ID": 8112, "PROJECTPHASE_ID": 8102, "NUMBER": 51, "NAMEFR": "Projet d’exécution", "TIMEBUDGET": 300})
        outillage.enregistrement(b, "timelog", outillage.HEURE_FH).update(TIMEPERIOD=40, PHASE_ID=8101, SUBPHASE_ID=8111)
        cls.p = outillage.PosteBureau(b).demarrer()
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [dict(CONTRAT, hht=200000, httc=216200, phases={"431b": 50, "451a": 100}, ouvrages=[
            partie("Maison", 100000, {"431b": 50, "451a": 50}), partie("Commerce", 100000, {"451a": 100})])])
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def texte(self, contient):
        return " ".join(self.p.texte(contient, 30).replace("’", "'").split())

    def test_phases_contrat_du_tableau_de_bord(self):
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.cliquer("#main tr[data-go]", "88ESS")
        self.p.cliquer("#main button", "Tableau de bord du projet")
        self.p.cliquer("#main .sg-onglets button", "Contrat")
        t = self.texte("Phases contrat")
        self.assertIn("150'000", t)
        self.assertIn("50'000", t.replace("150'000", ""))
        self.assertNotIn("66'667", t)

    def test_situation_des_factures(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        t = self.texte("21'620")
        self.assertIn("21'620", t)
        self.assertNotIn("150 %", t)
        self.assertIn("Total 100 %", t)

    def test_situation_apres_un_acompte(self):
        """Acompte de la moitié de l'avant-projet (25 % sur 50 %) : 25'000 HT, 12,5 % du mandat, 50 h facturées sur les 100 du contrat."""
        self.addCleanup(self.p.nas.deposer_kv, self.p.adm, "sa_factures5", [])
        self.p.nas.deposer_kv(self.p.adm, "sa_factures5", [dict(ACOMPTE, _ttc=27025, phases={"431b": 25})])
        self.p.connecter("admin")
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        self.assertRegex(self.texte("du mandat"), r"31 Avant-projet 25 % .*50\.00 h.*50 % 12.50 % du mandat")

    def test_parts_de_l_avancement(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Avancement des prestations")
        t = self.texte("Avant-projet")
        self.assertIn("phases comprises : 100 % du mandat", t)
        self.assertIn("31 Avant-projet 25 % du mandat", t)


class ContratDUnLotAdjuge(unittest.TestCase):
    """Exemple de soumission (CFC 271) : 81'544.00 brut, rabais 3 %, escompte 2 %, TVA 8.1 % → offre de 83'794.50 TTC, dont 6'278.75 de TVA. Le contrat établi de
    cette offre porte le même total."""

    def test_meme_total_que_l_offre(self):
        p = outillage.PosteBureau(outillage.base_feuille("admin")).demarrer("admin")
        self.addCleanup(p.arreter)
        p.ouvrir_dans_le_projet("88ESS", "Chantier", "Soumission")
        p.geste("const b=await G.attendre(()=>[...document.querySelectorAll('#main [data-a=ex]')].find(G.visible)); b.click();")
        p.message("Exemple créé", 15)
        p.ouvrir_dans_le_projet("88ESS", "Chantier", "Contrats d’entreprise")
        texte = lambda contient: " ".join(p.texte(contient, 15).replace("’", "'").split())
        self.assertIn("83'794.50", texte("Établir le contrat"))
        p.cliquer("#main button", "Établir le contrat")
        t = texte("Brouillon")
        self.assertIn("83'794.50", t)
        self.assertIn("6'278.75", t)
        self.assertNotIn("83'794.55", t)
        p.cliquer("#main button", "Contrats du projet")
        self.assertNotIn("83'794.55", texte("Plâtrerie"))
        self.assertIn("83'794.50", texte("Plâtrerie"))


def lu(p, contient, delai=30):
    """Texte de l'écran, espaces et apostrophes des montants ramenés à une seule forme."""
    return " ".join(p.texte(contient, delai).replace("’", "'").split())


def chiffre(p, libelle):
    """Valeur d'un chiffre du bandeau, d'après son libellé."""
    return " ".join(p.evaluer("(([...document.querySelectorAll('#main .nx-kpi')].find(k=>k.textContent.includes(%s))||document).querySelector('.v')||{textContent:''})"
                              ".textContent" % json.dumps(libelle)).replace("’", "'").split())


class TauxDesFacturesEtApport(unittest.TestCase):
    """Contrat à 8.1 % aujourd'hui, deux acomptes de 2023 de 43'080 TTC à 7.7 % : 40'000 HT chacun. Le premier porte son taux ; le second, plus ancien,
    porte un montant en francs : taux légal à sa date. Travaux du calcul d'honoraires : CFC 2 de 2'500'000 dont 800'000 non inclus, entre 2 et 8 mio,
    donc commission de 4 % sur 80'000 = 3'200."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "sgapport", {"ID": 9901, "TYPE": "apport", "STAFF_ID": outillage.STAFF_FH, "PROJECT_ID": outillage.PROJET_FH, "DATE": "2023-01-05"})
        cls.p = outillage.PosteBureau(b).demarrer()
        detail = {"inputs": {"ch_cfc1": "0", "ch_cfc2": "1 700 000.00", "ch_cfc2_ded": "800 000.00", "ch_cfc4": "0", "ch_cfc5": "0", "ch_cfc9": "0"},
                  "checks": {"ch_cfc2_ni": True}, "dsets": {"ch_cfc2": {"gross": "2500000"}, "ch_cfc2_ded": {"init": "1"}}}
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [dict(CONTRAT, detail=detail)])
        cls.p.nas.deposer_kv(cls.p.adm, "sa_factures5", [dict(ACOMPTE, date="2023-02-02", date_paiement="2023-02-20", _ttc=43080, tva=7.7),
                                                         dict(ACOMPTE, id="f2", num="FA99.02_88ESS.AC02", date="2023-03-02", date_paiement="2023-03-20", _ttc=43080, tva=3080)])
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_facture_hors_taxe_de_la_rentabilite(self):
        self.p.ouvrir_par_le_menu("nx-renta")
        t = lu(self.p, "88ESS")
        self.assertIn("80'000", t)
        self.assertNotIn("79'704", t)                               # 86'160 ÷ 1.081

    def test_montant_des_travaux_et_palier_de_la_commission(self):
        self.p.ouvrir_par_le_menu("nx-apports")
        self.p.cliquer("#main .sg-nav button", "Projets apportés")
        t = lu(self.p, "88ESS")
        self.assertIn("2'500'000", t)
        self.assertNotIn("1'700'000", t)
        self.assertIn("4 %", t)
        self.assertIn("3'200", t)
        self.p.cliquer("#main .sg-nav button", "Évolution")
        self.assertIn("2023 3'200", lu(self.p, "2023"))             # même commission, mois par mois


class AvenantsDUnContratDEntreprise(unittest.TestCase):
    """1'000.30 HT, deux avenants de 100.30 HT, TVA 8.1 % : les montants imprimés ligne par ligne sont 1'081.30, 108.40 et 108.40 ; le total est leur somme."""

    def test_le_total_est_la_somme_des_montants_montres(self):
        b = outillage.base_feuille("admin")
        av = lambda n: {"id": "a%d" % n, "n": n, "date": "2026-03-0%d" % n, "objet": "Avenant fictif", "ht": 100.30, "signe": False}
        outillage.ajouter(b, "sgcontratent", {"ID": "%s:essai" % outillage.PROJET_FH, "PROJECT_ID": outillage.PROJET_FH, "N": 1, "CFC": "271", "LOT": "Lot fictif", "ETAT": "brouillon",
                                              "DATE": "2026-02-01", "GENRE": "Prix unitaires", "HT": 1000.30, "TVA": 8.1, "AVENANTS": [av(1), av(2)], "TEXTE": []})
        p = outillage.PosteBureau(b).demarrer("admin")
        self.addCleanup(p.arreter)
        p.ouvrir_dans_le_projet("88ESS", "Chantier", "Contrats d’entreprise")
        self.assertRegex(lu(p, "Lot fictif"), r"1'081\.30 216\.80 1'298\.10")
        p.cliquer("#main td", "Lot fictif")
        lu(p, "Contrats du projet")
        self.assertEqual([chiffre(p, k) for k in ("Contrat TTC", "Avenants TTC", "Total TTC")], ["1'081.30", "216.80", "1'298.10"])


class OffreSansConditionDeTva(unittest.TestCase):
    """Offre proposée de 9'000.00 sans condition de TVA : la liste des lots adjugés montre le montant TTC que portera le contrat établi."""

    def test_meme_montant_avant_et_apres(self):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "contactowner", {"ID": 9951, "CONTACTOWNERTYPECODE": 0, "NAME1": "Entreprise fictive"})
        outillage.ajouter(b, "contact", {"ID": 9952, "CONTACTOWNER_ID": 9951, "CITY": "Exempleville"})
        outillage.ajouter(b, "devisdocument", {"ID": 9953, "PROJECT_ID": outillage.PROJET_FH, "BKP": "271", "AWARDINGTEXT": "Plâtrerie fictive"})
        outillage.ajouter(b, "soumission", {"ID": 9953, "unites": {}, "entreprises": [{"contactId": 9952, "proposee": True, "bref": {
            "offre": {"brut": 9000, "net": 9000, "tva": 0, "conditions": []}}}]})
        p = outillage.PosteBureau(b).demarrer("admin")
        self.addCleanup(p.arreter)
        p.ouvrir_dans_le_projet("88ESS", "Chantier", "Contrats d’entreprise")
        t = lu(p, "Établir le contrat")
        self.assertIn("9'729.00", t)
        self.assertNotIn("9'000.00", t)
        p.cliquer("#main button", "Établir le contrat")
        lu(p, "Brouillon")
        self.assertEqual(chiffre(p, "Contrat TTC"), "9'729.00")


class HonorairesDuDevisPendantUnAvenant(unittest.TestCase):
    """Contrat signé en deux parties : Maison 60'000 HT pour 60 % des prestations, Commerce 100'000 HT pour 100 % ; 160'000 HT sur 200'000 pour 100 %. Un avenant
    pas encore signé est en préparation : la version signée fait foi, le devis en cours reste à 200'000 HT (216'200 TTC)."""

    def test_la_version_signee_fait_foi(self):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "costestimatedocument", {"ID": 9761, "PROJECT_ID": outillage.PROJET_FH, "VERSION": "Devis fictif", "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costestimate", {"ID": 9761, "positions": [], "ouvrages": [], "reglages": {}, "remarques": []})
        p = outillage.PosteBureau(b).demarrer()
        self.addCleanup(p.arreter)
        parties = [partie("Maison", 60000, {"431b": 30, "432a": 30}), partie("Commerce", 100000, {"431b": 30, "432a": 30, "451a": 40})]
        montants = {"hht": 160000, "httc": 172960, "phases": {"431b": 30, "432a": 30, "451a": 40}}
        version = dict(montants, ouvrages=parties)
        p.nas.deposer_kv(p.adm, "sa_contrats", [dict(CONTRAT, signe=False, **version, signedV=dict(montants, v=1),
                                                     versions=[{"v": 1, "date": "2026-01-05", "data": version}, {"v": 2, "date": "2026-03-05", "avenant": True, "data": version}])])
        p.connecter("admin")
        p.ouvrir_dans_le_projet("88ESS", "Chantier", "Devis général")
        p.geste("await G.insister(()=>G.trouver('#main button','Paramètres'),()=>{ const t=G.trouver('#main td','Devis fictif'); if(t) t.click(); });")
        self.assertEqual(outillage.attendre_que(lambda: chiffre(p, "Honoraires HT"), lambda v: v == "200'000.00", 10), "200'000.00")
        ligne = lambda: [l["ttc"] for x in p.nas.table(p.adm, "costestimate")["9761"]["v"]["positions"] if x["cfc"] == "291" for y in x["parts"] for l in y["lignes"]]
        self.assertEqual(outillage.attendre_que(ligne, bool, 10), [216200])


class NoteDeFraisEnMonnaieEtrangere(unittest.TestCase):
    """2 × 100.00 EUR au cours de 0.9 = 180.00 CHF, aussi dans la colonne des collaborateurs du rapport des notes de frais (Archives)."""

    def test_total_de_l_annee(self):
        b = outillage.base_feuille("admin")
        a = datetime.date.today()
        outillage.ajouter(b, "projectcost", {"ID": 9811, "STAFF_ID": outillage.STAFF_FH, "PROJECT_ID": outillage.PROJET_FH, "DATEYEAR": a.year, "DATEMONTH": a.month - 1, "DATEDAY": 1,
                                             "QUANTITY": 2, "UNITPRICE": 100, "FOREIGNCURRENCYCODE": "EUR", "FOREIGNCURRENCYRATE": 0.9, "EXTERNALRATE": 1, "PROJECTCOSTSTATECODE": 0})
        app = outillage.App(concepteur=True, base=b).demarrer()
        self.addCleanup(app.arreter)
        app.ouvrir_par_le_menu("frais-rapport")
        self.assertIn("1 note · 180.00 CHF", lu(app, "1 note"))
        # le tableau à côté : 180.00 sont des francs, la monnaie étrangère est dite avec son cours
        tab = app.geste("const t=(await G.trouve('#main table','Genre de frais')); return {titres:[...t.querySelectorAll('th')].map(x=>x.textContent.trim()),ligne:[...t.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.textContent.trim()))};")
        i = tab["titres"].index("Monnaie")
        self.assertEqual((tab["titres"][i - 1], tab["ligne"][0][i - 1:i + 1]), ("Montant CHF", ["180.00", "EUR · cours 0.9"]), tab)


if __name__ == "__main__":
    unittest.main()
