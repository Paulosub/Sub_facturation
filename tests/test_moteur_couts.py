# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, contrôle des coûts partagé : couture (1) serveur du NAS par HTTP (copie locale, base fictive) +
couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class AuteurDeLaDerniereModification(unittest.TestCase):
    """Contrôle des coûts d'une collègue, modifié par quelqu'un d'autre : la date de modification est enregistrée avec le compte qui modifie
    (CHANGEDBY) ; le document reste à son auteur (USERID : « Mes contrôles », protection « auteur uniquement »)."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_controle_des_couts(mutations=[{
            "id": "m1", "numero": 1, "date": "2026-01-15", "type": "variation", "code": "M2", "genreTexte": "Plus-value", "statut": "valide",
            "ttc": 100, "remarque": "mutation fictive"}])
        outillage.enregistrement(b, "costcontroldocument", outillage.DOC_CC).update(USERID="essai.cdp", CHANGEDDATE="2026-05-01")
        cls.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_le_compte_qui_modifie_est_enregistre_l_auteur_reste(self):
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Mutations", "mutation fictive")
        self.p.geste("await G.droit('#main td','mutation fictive'); await G.cliquer('.menu div','Supprimer l’écriture');")
        self.assertTrue(self.p.dialogue("Voulez-vous vraiment supprimer cette écriture", "Supprimer"))

        def entete():
            return self.p.adm.get("/api/snapshot?t=costcontroldocument").json["tables"]["costcontroldocument"][str(outillage.DOC_CC)]["v"]
        v = outillage.attendre_que(entete, lambda v: v["CHANGEDDATE"] != "2026-05-01", 10)
        self.assertEqual((v.get("CHANGEDBY"), v["USERID"]), ("essai.admin", "essai.cdp"))
        self.assertRegex(self.p.texte("par essai.admin"), r"modifié le \d\d\.\d\d\.\d{4} par essai\.admin")            # bandeau du document ouvert
        self.p.cliquer("#main button", "Contrôles du projet")                                                        # liste du projet : colonne « Par »
        ligne = self.p.geste("const t=await G.attendre(()=>[...document.querySelectorAll('#main tr')].find(x=>G.visible(x)&&x.textContent.includes(%r)));"
                             " return t?t.textContent:'';" % outillage.VARIANTE_CC)
        self.assertIn("essai.admin", ligne)


def devis(b, ident, nom, positions):
    """Devis général validé de l'affaire fictive : positions {CFC: montant HT, ou None pour un totalisateur}, TVA 8.1 %."""
    outillage.ajouter(b, "costestimatedocument", {"ID": ident, "PROJECT_ID": outillage.PROJET_CC, "VERSION": nom, "VERSIONNUMBER": 1, "STATECODE": 2})
    outillage.ajouter(b, "costestimate", {"ID": ident, "ouvrages": [], "reglages": {}, "remarques": [], "positions": [
        {"cfc": c, "texte": "Position " + c, "parts": [] if ht is None else [{"ouv": None, "mode": "inclure", "lignes": [{"formule": "", "qte": 0, "prixHT": ht, "tva": 8.1}]}]}
        for c, ht in positions.items()]})


class DevisGeneralReattribue(unittest.TestCase):
    """Paramètres ▸ « Attribuer le devis général validé » : le devis général du contrôle est celui du devis choisi, aussi à la seconde attribution et
    quand une position chiffrée a des sous-positions. Les écritures du contrôle restent."""

    def setUp(self):
        b = outillage.base_controle_des_couts(mutations=[{
            "id": "m1", "centre": 1, "numero": 1, "date": "2026-01-15", "genre": "variation", "code": "M2", "genreTexte": "Plus-value", "statut": "acceptee",
            "ht": 1000, "tauxTVA": 8.1, "tva": 81, "ttc": 1081, "remarque": "mutation fictive", "destination": {"cfc": "271", "contactId": None, "ouvrage": "", "localisation": ""}}])
        devis(b, 9771, "Devis un", {"2": None, "21": None, "211": 100000, "27": None, "271": 50000})
        devis(b, 9772, "Devis deux", {"2": None, "21": None, "211": None, "211.1": 60000, "211.6": 50000, "27": None, "272": 10000})
        devis(b, 9773, "Devis trois", {"2": None, "21": None, "211": 1000, "211.1": 200})
        self.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")
        self.p.ouvrir_controle_des_couts()

    def tearDown(self):
        self.p.arreter()

    def attribuer(self, nom):
        self.p.cliquer("#main button", "Paramètres")
        self.p.cliquer(".menu div", "Attribuer le devis général validé")
        self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Attribuer le devis général')||G.trouver('.dlg','Un devis a déjà été attribué'));"
                     " if(d.innerText.includes('Un devis a déjà')) await G.cliquer('button','Poursuivre',d);"
                     " await G.cliquer('.dlg td',%s); await G.cliquer('.dlg button','OK');" % repr(nom))
        return outillage.attendre_que(lambda: self.serveur(), lambda c: c.get("devisSourceId") == {"Devis un": 9771, "Devis deux": 9772, "Devis trois": 9773}[nom], 10)

    def serveur(self):
        return self.p.nas.table(self.p.adm, "costcontrol")[str(outillage.DOC_CC)]["v"]

    def total_affiche(self):
        """Ligne « Total général » de l'onglet Contrôle du coût."""
        self.p.cliquer("#main button", "Contrôle du coût")
        return self.p.geste("return (await G.attendre(()=>[...document.querySelectorAll('#main tr')].find(x=>G.visible(x)&&x.textContent.includes('Total général')))).innerText;")

    def test_seconde_attribution(self):
        self.attribuer("Devis un")
        self.assertIn("162'150.00", self.total_affiche())
        c = self.attribuer("Devis deux")
        self.assertIn("129'720.00", self.total_affiche())
        dg = {x["cfc"]: x.get("dgTTC") for x in c["positions"] if x.get("dgTTC")}
        self.assertEqual(dg, {"211.1": 64860, "211.6": 54050, "272": 10810})
        self.assertIn("271", [x["cfc"] for x in c["positions"]])                                    # elle porte une écriture : gardée, sans devis
        self.assertEqual([m["id"] for m in c["mutations"]], ["m1"])

    def test_position_chiffree_qui_a_des_sous_positions(self):
        """Une position calculée elle-même, à laquelle une sous-position a été ajoutée ensuite : son montant propre, sans celui de la sous-position."""
        c = self.attribuer("Devis trois")
        self.assertIn("1'297.20", self.total_affiche())
        self.assertEqual({x["cfc"]: x.get("dgTTC") for x in c["positions"] if x.get("dgTTC")}, {"211": 1081, "211.1": 216.2})


class EcritureRouverteSansRienChanger(unittest.TestCase):
    """Liste des écritures : ouvrir une écriture et cliquer OK sans rien changer ne change ni son ouvrage, ni sa localisation, ni son genre, ni les
    totaux du contrôle des coûts — même quand ses libellés ne sont pas ceux de la liste des genres du document."""
    MUTATIONS = [{"id": "m1", "centre": 1, "numero": 1, "date": "2026-01-15", "genre": "variation", "code": "M2", "genreTexte": "Plus-value", "statut": "acceptee",
                  "ht": 18501.39, "tauxTVA": 8.1, "tva": 1498.61, "ttc": 20000, "remarque": "variation fictive",
                  "destination": {"cfc": "211", "contactId": None, "ouvrage": "A", "localisation": "L1"}},
                 {"id": "m2", "centre": 1, "numero": 2, "date": "2026-01-16", "genre": "transfert", "code": "T1", "genreTexte": "Transfert", "statut": "acceptee",
                  "ht": 100, "tauxTVA": 0, "tva": 0, "ttc": 100, "remarque": "transfert fictif",
                  "origine": {"cfc": "211", "contactId": None, "ouvrage": "B", "localisation": "L2"},
                  "destination": {"cfc": "271", "contactId": None, "ouvrage": "B", "localisation": "L3"}}]
    LIGNE = {"cfc": "271", "ouvrage": "", "localisation": "", "refCond": ""}
    PAIEMENT = {"id": "p1", "contratId": None, "genre": "horsContrat", "genreCode": 3, "genreTexte": "Paiement", "dernier": False, "numero": "5", "numeroFacture": "",
                "dateFacture": "2026-02-01", "datePaiement": "2026-03-01", "statut": "libere", "commentaire": "paiement fictif", "description": "", "contactId": None,
                "lot": {"numero": "271", "texte": "Lot fictif"}, "saisie": "net", "lignes": [dict(LIGNE, brut=1000, net=1081, tva=81)],
                "conditions": [{"niveau": 1, "reference": 0, "kind": 6, "genre": "tva", "libelle": "TVA", "refCond": "", "valeur": 8.1, "appliquee": True}], "banque": {}, "annexes": []}

    @classmethod
    def setUpClass(cls):
        ouv = lambda o, m: {"ouvrage": o, "localisation": "", "dgHT": m, "dgTVA": 0, "dgTTC": m, "actif": True}
        ctr = {"id": "c1", "type": "contrat", "numero": "1", "designation": "Contrat", "date": "2026-01-15", "statut": "definitif", "contactId": None, "prioritaireSurDevis": True,
               "lot": {"numero": "211", "texte": "Lot fictif"}, "saisie": "brut", "conditions": [],
               "lignes": [{"cfc": "211", "ouvrage": "A", "localisation": "", "refCond": "", "brut": 130000, "net": 130000, "tva": 0}]}
        b = outillage.base_controle_des_couts(
            positions=[{"cfc": "211", "libelle": "Position fictive", "dgHT": 150000, "dgTVA": 0, "dgTTC": 150000, "parOuvrage": [ouv("A", 100000), ouv("B", 50000)]},
                       {"cfc": "271", "libelle": "Autre position fictive", "dgHT": 0, "dgTVA": 0, "dgTTC": 0, "parOuvrage": []}],
            contrats=[ctr], mutations=cls.MUTATIONS, paiements=[cls.PAIEMENT],
            genresMutation=[{"code": "T1", "texte": "Mutation", "genre": "transfert", "actif": True}, {"code": "M2", "texte": "Plus-value", "genre": "variation", "actif": True}],
            genresPaiement=[{"code": "AC", "texte": "acompte", "genre": "surContrat"}, {"code": "AZ", "texte": "facture finale", "genre": "surContratFinal"},
                            {"code": "GC", "texte": "paiement", "genre": "horsContrat"}])
        cls.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")
        cls.p.ouvrir_controle_des_couts()

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def contenu(self):
        return self.p.nas.table(self.p.adm, "costcontrol")[str(outillage.DOC_CC)]

    def rouvrir(self, liste, texte):
        """Double-clic sur l'écriture, OK ; attend l'enregistrement → contenu du contrôle des coûts sur le serveur."""
        version = self.contenu()["s"]
        self.p.liste_des_ecritures(liste, texte)
        self.p.geste("await G.droit('#main td',%r); await G.cliquer('.menu div','Éditer l’écriture'); const d=await G.trouve('.dlg','');"
                     " await G.cliquer('button','OK',d);" % texte)
        return outillage.attendre_que(self.contenu, lambda e: e["s"] > version, 10)["v"]

    def cout_probable(self):
        """Chiffre « Coût probable TTC » du bandeau."""
        return self.p.geste("const k=await G.attendre(()=>[...document.querySelectorAll('#main .nx-kpi')].find(x=>G.visible(x)&&x.textContent.includes('Coût probable')));"
                            " return k.innerText.trim().split(String.fromCharCode(10)).pop();")

    def test_mutation_d_un_ouvrage(self):
        avant = self.cout_probable()
        m = self.rouvrir("Mutations", "variation fictive")["mutations"][0]
        self.assertEqual(m["destination"], self.MUTATIONS[0]["destination"])
        self.assertEqual(outillage.attendre_que(self.cout_probable, lambda v: v != avant, 2), avant)

    def test_transfert(self):
        m = self.rouvrir("Mutations", "transfert fictif")["mutations"][1]
        self.assertEqual((m["origine"], m["destination"], m["code"], m["genreTexte"]),
                         (self.MUTATIONS[1]["origine"], self.MUTATIONS[1]["destination"], "T1", "Transfert"))

    def test_paiement(self):
        x = self.rouvrir("Paiements", "Lot fictif")["paiements"][0]
        self.assertEqual((x["genre"], x["genreCode"], x["genreTexte"]), ("horsContrat", 3, "Paiement"))


def condition(niveau, kind, genre, libelle, valeur):
    return {"niveau": niveau, "reference": niveau - 1, "kind": kind, "genre": genre, "libelle": libelle, "refCond": "", "valeur": valeur, "appliquee": True}


TVA = condition(1, 6, "tva", "TVA", 8.1)


def ligne(cfc, brut, net, tva, **champs):
    return dict({"cfc": cfc, "ouvrage": "", "localisation": "", "refCond": "", "brut": brut, "net": net, "tva": tva}, **champs)


def situation(n, ht_anterieur, lignes, **champs):
    """Situation n du contrat fictif : brut cumulé, retenue de garantie 10 %, « Paiements à ce jour », TVA 8.1 %."""
    return dict({"id": "p%d" % n, "contratId": "c1", "genre": "surContrat", "genreCode": 1, "genreTexte": "acompte fictif %d" % n, "dernier": False, "numero": str(n),
                 "numeroFacture": "", "dateFacture": "2026-02-0%d" % n, "datePaiement": "2026-03-0%d" % n, "statut": "libere", "commentaire": "", "description": "",
                 "contactId": None, "lot": {"numero": "211", "texte": "Lot fictif"}, "saisie": "brut", "lignes": lignes, "banque": {}, "annexes": [],
                 "conditions": [condition(1, 4, "retenueGarantie", "Retenue de garantie (%)", -10),
                                condition(2, 20, "paiementsAnterieurs", "Paiements à ce jour", ht_anterieur), dict(TVA, niveau=3, reference=2)]}, **champs)


class MontantsParCFC(unittest.TestCase):
    """Contrat fictif à deux CFC : 211 = 100'000 et 271 = 50'000 HT, TVA 8.1 % ; le devis a aussi la position 281, hors du contrat."""

    def ouvrir(self, *paiements, **contenu):
        ctr = {"id": "c1", "type": "contrat", "numero": "1", "designation": "Contrat fictif", "date": "2026-01-15", "statut": "definitif", "contactId": None,
               "prioritaireSurDevis": True, "lot": {"numero": "211", "texte": "Lot fictif"}, "saisie": "brut", "conditions": [TVA],
               "lignes": [ligne("211", 100000, 108100, 8100), ligne("271", 50000, 54050, 4050)]}
        pos = [{"cfc": c, "libelle": t, "dgHT": m, "dgTVA": m * .081, "dgTTC": m * 1.081, "parOuvrage": []}
               for c, t, m in (("211", "Maçonnerie fictive", 100000), ("271", "Plâtrerie fictive", 50000), ("281", "Sols fictifs", 20000))]
        b = outillage.base_controle_des_couts(positions=pos, contrats=[ctr] + contenu.pop("avenants", []), paiements=list(paiements), **contenu)
        self.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")
        self.addCleanup(self.p.arreter)
        self.p.ouvrir_controle_des_couts()

    def contenu(self):
        return self.p.nas.table(self.p.adm, "costcontrol")[str(outillage.DOC_CC)]["v"]

    def saisir(self, champ, **valeurs):
        """Fenêtre de l'écriture : montant (« brut » ou « net ») des lignes {CFC: valeur}."""
        for cfc, v in valeurs.items():
            self.p.geste("const d=await G.trouve('.dlg',''), l=()=>[...d.querySelectorAll('tr')].find(t=>{ const s=t.querySelector('select'); return s&&s.value===%r; });"
                         " const c=(await G.attendre(l)).querySelectorAll('input[type=number]')[%d]; if(c.disabled) throw new Error('champ bloqué');"
                         " c.focus(); c.value=%r; c.dispatchEvent(new Event('change',{bubbles:true}));" % (cfc.strip("_"), {"brut": 0, "net": 1}[champ], str(v)))

    def saisie(self, sorte):
        """« Saisie du brut | du net » de la fenêtre."""
        self.p.geste("const d=await G.trouve('.dlg',''), s=[...d.querySelectorAll('select')].find(x=>x.options.length===2&&[...x.options].some(o=>o.value==='net'));"
                     " s.value=%r; s.dispatchEvent(new Event('change',{bubbles:true}));" % sorte)

    def rouvrir_le_paiement(self, texte):
        self.p.liste_des_ecritures("Paiements", texte)
        self.p.geste("await G.droit('#main td',%r); await G.cliquer('.menu div','Éditer l’écriture'); await G.trouve('.dlg','');" % texte)

    def nouvelle_ecriture(self, *entrees):
        """Onglet Contrôle du coût, position 211 choisie ▸ clic droit ▸ Nouvelle écriture ▸ entrées du menu."""
        self.p.geste("await G.insister(()=>G.trouver('.menu div','Nouvelle écriture'),()=>{ const t=G.trouver('#main td','Maçonnerie fictive');"
                     " if(t){ t.click(); t.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:400,clientY:400})); } });")
        self.p.geste("for(const t of %s){ const e=await G.trouve('.menu div',t); e.dispatchEvent(new MouseEvent('mouseenter',{bubbles:true})); e.dispatchEvent(new MouseEvent('mouseover',{bubbles:true})); e.click(); }"
                     " await G.trouve('.dlg','');" % (["Nouvelle écriture"] + list(entrees)))

    def valider(self, lire, condition):
        self.p.geste("await G.cliquer('button','OK',await G.trouve('.dlg',''));")
        return outillage.attendre_que(lire, condition, 10)

    @staticmethod
    def nets(x):
        return {l["cfc"]: round(l["net"], 2) for l in x["lignes"]}


class PaiementReprisCorrige(MontantsParCFC):
    """Un paiement repris porte la part de chaque ligne dans ses conditions : corriger une ligne ne change pas la part des autres, et la déduction
    totale des paiements antérieurs reste celle de la condition."""
    P1 = situation(1, 0, [ligne("211", 40000, 38916, 2916), ligne("271", 0, 0, 0)])
    P2 = situation(2, 36000, [ligne("211", 40000, 0, 0, partsForfaits={"2": -36000}), ligne("271", 20000, 19458, 1458, partsForfaits={"2": 0})])

    def corriger(self, champ, valeur):
        self.ouvrir(self.P1, self.P2)
        self.rouvrir_le_paiement("acompte fictif 2")
        self.saisie(champ)
        self.saisir(champ, _271=valeur)
        return self.valider(lambda: self.contenu()["paiements"][1], lambda x: self.nets(x)["271"] != 19458)

    def test_brut_d_une_ligne_corrige(self):
        x = self.corriger("brut", 21000)
        self.assertEqual(self.nets(x), {"211": 0, "271": 20430.9})                                   # 21'000 − 10 % + TVA
        self.assertEqual([c["montant"] for c in x["conditions"] if c["kind"] == 20], [-36000])

    def test_net_d_une_ligne_corrige(self):
        x = self.corriger("net", 20430.9)
        self.assertEqual(self.nets(x), {"211": 0, "271": 20430.9})
        self.assertEqual({l["cfc"]: l["brut"] for l in x["lignes"]}, {"211": 40000, "271": 21000})

    def test_brut_cumule_dont_le_calcul_porte_sur_ce_paiement_seul(self):
        """Ligne au brut cumulé de 40'000, dont 10'000 pour ce paiement : 1'000 de plus donnent 11'000 pour ce paiement."""
        self.ouvrir(self.P1, situation(2, 0, [ligne("211", 40000, 10810, 810, brutCalcul=10000), ligne("271", 0, 0, 0)], conditions=[TVA]))
        self.rouvrir_le_paiement("acompte fictif 2")
        self.saisir("brut", _211=41000)
        x = self.valider(lambda: self.contenu()["paiements"][1], lambda x: self.nets(x)["211"] != 10810)
        self.assertEqual(self.nets(x), {"211": 11891, "271": 0})

    def test_valeur_d_une_condition_corrigee(self):
        """La valeur de la condition « Paiements à ce jour » corrigée à la main est celle qui est déduite."""
        self.ouvrir(self.P1, self.P2)
        self.rouvrir_le_paiement("acompte fictif 2")
        self.p.geste("const d=await G.trouve('.dlg',''), c=[...d.querySelectorAll('input')].find(x=>+x.value===36000&&!x.disabled); c.focus(); c.value='35000'; c.dispatchEvent(new Event('change',{bubbles:true}));")
        x = self.valider(lambda: self.contenu()["paiements"][1], lambda x: x["conditions"][1]["valeur"] != 36000)
        self.assertEqual(self.nets(x), {"211": 1081, "271": 19458})


class ArreteDeCompteReprisCorrige(MontantsParCFC):

    def test_brut_d_une_ligne_corrige_la_deduction_totale_reste(self):
        """Déduction forfaitaire de 1'000 : 300 sur le 211, 700 sur le 271."""
        arr = {"id": "d1", "refNum": 1, "contratId": "c1", "contactId": None, "numero": "7", "date": "2026-04-01", "statut": "etabli", "saisie": "brut", "commentaire": "",
               "description": "", "annexes": [], "garantie": {"genre": "banque", "genreCode": 1, "montant": 100, "debut": "2026-01-15", "fin": "2028-01-14"},
               "lignes": [ligne("211", 10000, 10485.7, 785.7, partsForfaits={"1": -300}), ligne("271", 20000, 20863.3, 1563.3, partsForfaits={"1": -700})],
               "conditions": [condition(1, 2, "deduction", "Déduction", -1000), dict(TVA, niveau=2, reference=1)]}
        self.ouvrir(arretes=[arr])
        self.p.geste("await G.cliquer('#main button','Arrêtés de compte'); await G.cliquer('#main td','Banque'); await G.cliquer('#main button','Fonctions');"
                     " await G.cliquer('.menu div','Éditer l’écriture'); const d=await G.trouve('.dlg','Arrêté de compte');"
                     " const t=[...d.querySelectorAll('tr')].find(x=>x.cells.length&&x.cells[0].textContent==='271'), c=t.querySelector('input[type=number]');"
                     " c.value='21000'; c.dispatchEvent(new Event('change',{bubbles:true}));"
                     " await G.cliquer('button','OK',d); for(let b; (b=await G.attendre(()=>G.trouver('.dlg button','Oui')||!d.isConnected))!==true;) b.click();")
        x = outillage.attendre_que(lambda: self.contenu()["arretes"][0], lambda x: self.nets(x)["271"] != 20863.3, 10)
        self.assertEqual(self.nets(x), {"211": 10485.7, "271": 21944.3})                             # (21'000 − 700) + TVA


class NouvelleSituation(MontantsParCFC):
    """Nouvelle situation d'un contrat à plusieurs CFC : chaque ligne déduit ce qui a déjà été payé sur elle, pas une part du total."""

    def situation(self, **bruts):
        n = len(self.contenu()["paiements"])
        self.nouvelle_ecriture("Paiement sur contrat")
        self.saisie("brut")
        self.saisir("brut", **bruts)
        return self.nets(self.valider(lambda: self.contenu()["paiements"], lambda L: len(L) > n)[-1])

    def test_avancement_different_d_un_cfc_a_l_autre(self):
        self.ouvrir()
        self.p.cliquer("#main button", "Contrôle du coût")
        self.assertEqual(self.situation(_211=40000), {"211": 38916, "271": 0})
        self.assertEqual(self.situation(_271=20000), {"211": 0, "271": 19458})
        self.assertEqual(self.situation(_211=60000), {"211": 19458, "271": 0})


class AvenantSurUnAutreCFC(MontantsParCFC):
    """Avenant sur un CFC que le contrat n'a pas : il ne serait compté ni dans « Contrats + avenants », ni dans le coût probable. L'app le dit et
    propose d'ajouter la position au contrat (montant 0.00) ; sinon rien n'est enregistré."""

    def saisir_l_avenant(self):
        self.ouvrir()
        self.p.cliquer("#main button", "Contrôle du coût")
        self.nouvelle_ecriture("Avenant")
        self.p.geste("await G.double('.dlg [role=option]','Sols fictifs');")
        self.saisir("brut", _281=10000)
        self.p.geste("await G.cliquer('button','OK',await G.trouve('.dlg',''));")

    def total_general(self):
        return self.p.geste("return (await G.attendre(()=>[...document.querySelectorAll('#main tr')].find(x=>G.visible(x)&&x.textContent.includes('Total général')))).innerText;")

    def test_position_ajoutee_au_contrat_l_avenant_est_compte(self):
        self.saisir_l_avenant()
        self.assertTrue(self.p.dialogue("CFC 281", "Ajouter au contrat", 5))
        c = outillage.attendre_que(self.contenu, lambda c: len(c["contrats"]) == 2, 10)
        self.assertEqual([self.nets(x) for x in c["contrats"]], [{"211": 108100, "271": 54050, "281": 0}, {"281": 10810}])
        self.assertIn("172'960.00", outillage.attendre_que(self.total_general, lambda t: "172'960.00" in t, 8))

    def test_refus_la_fenetre_reste_et_rien_n_est_enregistre(self):
        self.saisir_l_avenant()
        self.assertTrue(self.p.dialogue("CFC 281", "Annuler", 5))
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>{ const d=G.trouver('.dlg',''); return d&&[...d.querySelectorAll('select')].some(s=>s.value==='281'); });"))
        self.assertEqual(len(self.contenu()["contrats"]), 1)


if __name__ == "__main__":
    unittest.main()
