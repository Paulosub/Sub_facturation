# -*- coding: utf-8 -*-
"""Facturation dans l'app servie par le serveur du bureau, deux postes sur les mêmes données — couture (3) et serveur du NAS (1). Base fictive ;
« un autre poste » = ce que le serveur reçoit d'ailleurs (PosteBureau.nas.deposer_kv)."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

A, B = "99AAA", "99BBB"


def contrat(affaire, **champs):
    """100'000 HT, 108'100 TTC, une phase."""
    return dict({"id": "c-" + affaire, "affaire": affaire, "nom": "Client fictif", "projet": "Essai " + affaire, "date": "2026-01-15", "hht": 100000,
                 "httc": 108100, "tva": 8.1, "rabais": 0, "frais": 0, "nonord": [], "phases": {"431b": 100},
                 "detail": {"inputs": {}, "checks": {"ch_chk_ord": True}, "dsets": {}}}, **champs)


def facture(annee, ordre, affaire, net=21620):
    """Premier acompte de 20 % déjà enregistré, numéro « FA<année>.<ordre>_<affaire>.AC01 »."""
    return {"id": "f-" + affaire, "num": "FA%s.%s_%s.AC01" % (annee, ordre, affaire), "type": "Demande d'acompte n°1", "contrat_id": "c-" + affaire,
            "date": "2026-03-01", "statut": "Envoyée", "_ttc": net, "_fttc": 0, "ttc": net, "fttc": 0, "tva": 8.1, "rabais": 0, "frais": 0, "hl": [],
            "phases": {"431b": 20}}


# suite de gestes dans Facturation, posée dans l'app : « D » = document de son cadre
CADRE = ("const D=await G.attendre(()=>{ const f=document.getElementById('fx-frame'); return f&&G.visible(f)&&f.contentDocument; },30000);"
         " if(!D) throw new Error('Facturation pas affichée'); ")


class DeuxPostes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = outillage.base_fictive()
        outillage.ajouter(b, "project", *[{"ID": 9710 + i, "NUMBER": a, "TITLE": "Essai " + a, "PROJECTSTATECODE": 2} for i, a in enumerate((A, B))])
        cls.p = outillage.PosteBureau(b).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [contrat(A), contrat(B)])
        self.p.nas.deposer_kv(self.p.adm, "sa_factures5", [])
        self.p.connecter("admin")

    def autre_poste(self, cle, valeur):
        """Un autre poste enregistre ; attendre que ce poste-ci l'ait relevé."""
        self.p.nas.deposer_kv(self.p.adm, cle, valeur)
        outillage.attendre(lambda: json.loads(self.p.evaluer("localStorage.getItem('%s')" % cle) or "null") == valeur, 20)      # décor : relevé passé

    def serveur(self, cle):
        return json.loads(self.p.kv(cle).get("v") or "[]")

    def cadre(self, js):
        """Suite de gestes dans Facturation (cadre de l'app : « D »)."""
        return self.p.geste(CADRE + js)

    def test_le_meme_contrat_modifie_sur_deux_postes_un_seul_message(self):
        """Le serveur garde la première version enregistrée : l'app le dit, sans annoncer aussi l'inverse."""
        self.p.ouvrir_par_le_menu("fx-contrats")
        self.cadre("await G.attendre(()=>G.visible(D.querySelector('#tbody-contrats tr')),30000);")
        self.autre_poste("sa_contrats", [contrat(A, projet="Titre d'un autre poste"), contrat(B)])
        self.p.oublier_les_messages()
        self.p.marquer_envoye(A)
        ecran = lambda: self.p.evaluer("document.body.innerText")
        self.assertIn("Votre dernière modification n’a pas été enregistrée", outillage.attendre_que(ecran, lambda t: "Conflit" in t, 20))
        c = self.serveur("sa_contrats")[0]
        self.assertEqual((c["projet"], bool(c.get("envoye"))), ("Titre d'un autre poste", False))
        self.assertNotIn("votre version est gardée", " ".join(self.p.messages_affiches()))

    def facture(self, affaire, net):
        return facture(self.annee(), "01", affaire, net)

    def annee(self):
        """Année en cours sur deux chiffres : celle des numéros de facture."""
        return self.p.evaluer("String(new Date().getFullYear()).slice(2)")

    def nouvelle_facture(self, **pourcents):
        """Administration ▸ Factures ▸ « + Nouvelle facture » sur l'affaire 99AAA, sans l'enregistrer."""
        self.p.ouvrir_par_le_menu("fx-factures")
        self.cadre("await G.cliquer('button', '+ Nouvelle facture', D); await G.attendre(()=>G.visible(D.getElementById('f_contrat')));"
                   " await G.saisir('#f_date', '2026-12-01', D);"
                   " const o=[...D.getElementById('f_contrat').options].find(o=>o.text.includes('99AAA')); await G.saisir('#f_contrat', o.value, D);"
                   + "".join(" await G.saisir('#%s', '%s', D);" % x for x in pourcents.items()))
        return self.cadre("return D.getElementById('f_num').value;")

    def enregistrer_la_facture(self):
        """→ la question posée, confirmée."""
        self.cadre("await G.cliquer('#btn-save-facture', '', D);")
        return self.cadre("const b=await G.attendre(()=>[...document.querySelectorAll('.dlg button')].find(x=>G.visible(x)&&/^Enregistrer/.test(x.textContent.trim())), 3000);"
                          " if(!b) return 'aucune question'; const t=b.closest('.dlg').innerText; b.click(); return t;")

    def numeros(self):
        return sorted(f["num"] for f in self.serveur("sa_factures5"))

    def test_numero_pris_par_un_autre_poste_pendant_la_saisie(self):
        a = self.annee()
        self.assertEqual(self.nouvelle_facture(ff_431b=40), "FA%s.01_99AAA.AC01" % a)
        self.autre_poste("sa_factures5", [self.facture(B, 21620)])
        question = self.enregistrer_la_facture()
        self.assertIn("FA%s.01_99BBB.AC01" % a, question)
        attendu = ["FA%s.01_99BBB.AC01" % a, "FA%s.02_99AAA.AC01" % a]
        self.assertEqual(outillage.attendre_que(self.numeros, lambda n: len(n) == 2, 15), attendu)

    def test_acompte_de_la_meme_affaire_enregistre_ailleurs_pendant_la_saisie(self):
        """L'autre poste vient d'enregistrer un acompte de 21'620 sur le même contrat : la facture en cours devient le deuxième acompte et le déduit."""
        a = self.annee()
        self.nouvelle_facture(ff_431b=40)
        self.autre_poste("sa_factures5", [self.facture(A, 21620)])
        self.assertIn("21 620.00", self.enregistrer_la_facture())
        self.assertEqual(outillage.attendre_que(self.numeros, lambda n: len(n) == 2, 15), ["FA%s.01_99AAA.AC01" % a, "FA%s.02_99AAA.AC02" % a])
        self.assertEqual(round(self.serveur("sa_factures5")[1]["_ttc"], 2), 21620)      # 43'240 − 21'620


    def sans_releve(self, cle, valeur):
        """L'autre poste enregistre encore ; ce poste-ci ne l'a pas relevé."""
        self.p.nav.couper("*/api/kv?since*")
        self.addCleanup(self.p.nav.couper)
        self.p.nas.deposer_kv(self.p.adm, cle, valeur)

    def test_autre_contrat_modifie_deux_fois_sur_un_autre_poste(self):
        """99BBB renommé ailleurs et relevé, puis renommé encore ; ici, 99AAA marqué envoyé : les deux modifications sont réunies, sans conflit."""
        self.p.ouvrir_par_le_menu("fx-contrats")
        self.cadre("await G.attendre(()=>G.visible(D.querySelector('#tbody-contrats tr')),30000);")
        self.autre_poste("sa_contrats", [contrat(A), contrat(B, projet="Premier titre")])
        self.sans_releve("sa_contrats", [contrat(A), contrat(B, projet="Second titre")])
        self.p.marquer_envoye(A)
        lus = lambda: [(c["projet"], bool(c.get("envoye"))) for c in self.serveur("sa_contrats")]
        attendu = [("Essai " + A, True), ("Second titre", False)]
        self.assertEqual(outillage.attendre_que(lus, lambda l: l == attendu, 10), attendu)
        self.assertNotIn("Conflit", self.p.evaluer("document.body.innerText"))

    def test_autre_facture_modifiee_deux_fois_pendant_la_saisie(self):
        """Même règle pour une facture neuve, aussi quand la seconde modification arrive pendant la question « numéro déjà pris »."""
        a = self.annee()
        self.assertEqual(self.nouvelle_facture(ff_431b=40), "FA%s.01_99AAA.AC01" % a)
        autre = self.facture(B, 21620)
        self.autre_poste("sa_factures5", [autre])
        self.cadre("await G.cliquer('#btn-save-facture', '', D);")
        question = "[...document.querySelectorAll('.dlg button')].some(x=>/^Enregistrer/.test(x.textContent.trim()))"
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer(question), bool, 10))
        self.autre_poste("sa_factures5", [dict(autre, statut="En attente")])
        self.sans_releve("sa_factures5", [dict(autre, statut="Payée", date_paiement="2026-04-01")])
        self.p.cliquer(".dlg button", "Enregistrer")
        lues = lambda: sorted((f["num"], f["statut"]) for f in self.serveur("sa_factures5"))
        attendu = [("FA%s.01_99BBB.AC01" % a, "Payée"), ("FA%s.02_99AAA.AC01" % a, "Envoyée")]
        self.assertEqual(outillage.attendre_que(lues, lambda l: l == attendu, 10), attendu)

    def test_facture_renumerotee_et_modifiee_avant_la_reponse_du_serveur(self):
        """Numéro pris au même instant ailleurs ; pendant que la réponse du serveur est en route, la facture neuve change de statut : elle garde son nouveau
        numéro ET son statut, ici comme au bureau."""
        a = self.annee()
        autre = self.facture(B, 21620)
        self.autre_poste("sa_factures5", [autre])
        self.assertEqual(self.nouvelle_facture(ff_431b=40), "FA%s.02_99AAA.AC01" % a)
        self.sans_releve("sa_factures5", [autre, dict(facture(a, "02", B), id="f2-" + B)])
        # décor : la réponse qui donne le nouveau numéro est retenue en route (frontière du réseau)
        self.p.evaluer("(()=>{ const f=window.fetch; window.__retenue=0; window.fetch=async(u,o)=>{ const r=await f(u,o); if(!/\\/api\\/kv$/.test(String(u))) return r;"
                       " if((await r.clone().text()).includes('numeros')){ window.__retenue=1; while(window.__retenue) await new Promise(x=>setTimeout(x,50)); } return r; }; return true; })()")
        self.cadre("await G.cliquer('#btn-save-facture', '', D);")
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("window.__retenue"), bool, 15))
        self.cadre("const l=await G.attendre(()=>[...D.querySelectorAll('tr')].find(x=>G.visible(x)&&x.textContent.includes('_99AAA.AC01')));"
                   " const s=l.querySelector('select'); s.value='En attente'; s.dispatchEvent(new Event('change',{bubbles:true}));")
        self.p.evaluer("(window.__retenue=0,true)")
        lues = lambda: sorted((f["num"], f["statut"]) for f in self.serveur("sa_factures5") if "99AAA" in f["num"])
        attendu = [("FA%s.03_99AAA.AC01" % a, "En attente")]
        self.assertEqual(outillage.attendre_que(lues, lambda l: l == attendu, 10), attendu)
        ecran = lambda: self.p.evaluer("document.body.innerText")
        self.assertIn("votre facture porte le numéro « FA%s.03_99AAA.AC01 »" % a, outillage.attendre_que(ecran, lambda t: "porte le numéro" in t, 10))
        self.assertNotIn("Conflit", ecran())
        ligne = self.cadre("const l=[...D.querySelectorAll('tr')].find(x=>G.visible(x)&&x.textContent.includes('_99AAA.AC01')); return [l.textContent.includes('.03_99AAA'),l.querySelector('select').value];")
        self.assertEqual(ligne, [True, "En attente"])


class NumerosDuBureau(unittest.TestCase):
    """Un chef de projet ne reçoit que les factures de ses affaires : le numéro de sa facture tient pourtant compte de toutes celles du bureau."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")                          # affaire 88ESS, dont il est collaborateur
        outillage.ajouter(b, "project", {"ID": 9711, "NUMBER": B, "TITLE": "Essai " + B, "PROJECTSTATECODE": 2})
        cls.p = outillage.PosteBureau(b).demarrer("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.nav.couper()
        a = self.a = datetime.date.today().strftime("%y")
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [contrat("88ESS"), contrat(B)])
        self.p.nas.deposer_kv(self.p.adm, "sa_factures5", [facture(a, "01", B)])
        self.p.connecter("cdp")

    def cadre(self, js):
        return self.p.geste(CADRE + js)

    def nouvelle_facture(self):
        """Page du projet ▸ Factures ▸ « Nouvelle facture », 40 % ; → numéro proposé."""
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        self.p.cliquer("#main button", "Nouvelle facture")
        self.cadre("await G.attendre(()=>G.visible(D.getElementById('f_contrat'))); const o=[...D.getElementById('f_contrat').options].find(o=>o.text.includes('88ESS'));"
                   " await G.saisir('#f_contrat', o.value, D); await G.saisir('#ff_431b', '40', D);")
        return self.cadre("return D.getElementById('f_num').value;")

    def test_numero_suivant_de_tout_le_bureau(self):
        self.assertEqual(self.nouvelle_facture(), "FA%s.02_88ESS.AC01" % self.a)

    def factures_du_bureau(self):
        return {f["id"]: f["num"] for f in json.loads(self.p.kv("sa_factures5")["v"])}

    def ecran(self, attendu):
        """Tout ce que la page affiche, fenêtres et bandeau compris."""
        return outillage.attendre_que(lambda: self.p.evaluer("document.body.innerText"), lambda t: attendu in t, 15)

    def autre_facture(self, ordre):
        """Un autre poste enregistre une seconde facture sur l'affaire que le chef de projet ne voit pas."""
        self.p.nas.deposer_kv(self.p.adm, "sa_factures5", [facture(self.a, "01", B), dict(facture(self.a, ordre, B), id="f2-" + B)])

    def test_numero_pris_pendant_la_saisie_par_une_facture_qu_il_ne_voit_pas(self):
        self.nouvelle_facture()
        self.autre_facture("02")
        outillage.attendre(lambda: self.p.evaluer("sgNumeroFacture('%s')" % self.a) == 2, 20)       # décor : relevé passé
        self.cadre("await G.cliquer('#btn-save-facture', '', D);")
        self.assertIn("La vôtre prend le numéro « FA%s.03_88ESS.AC01 »" % self.a, self.ecran("La vôtre prend le numéro"))
        self.p.cliquer(".dlg button", "Enregistrer")
        n = outillage.attendre_que(lambda: sorted(self.factures_du_bureau().values()), lambda n: len(n) == 3, 15)
        self.assertEqual(n, ["FA%s.01_99BBB.AC01" % self.a, "FA%s.02_99BBB.AC01" % self.a, "FA%s.03_88ESS.AC01" % self.a])

    def test_deux_postes_au_meme_instant(self):
        """L'autre facture n'est pas encore arrivée sur ce poste : le serveur donne le numéro suivant, la page le dit et le montre."""
        self.nouvelle_facture()
        self.p.nav.couper("*/api/kv?since*")
        self.autre_facture("02")
        self.cadre("await G.cliquer('#btn-save-facture', '', D);")
        self.assertIn("votre facture porte le numéro « FA%s.03_88ESS.AC01 »" % self.a, self.ecran("votre facture porte le numéro"))
        self.assertIn("FA%s.03_88ESS.AC01" % self.a, self.factures_du_bureau().values())
        en_memoire = "document.getElementById('fx-frame').contentWindow.eval('factures').map(f=>f.num)"    # ce que le PDF imprimerait avant « Actualiser »
        self.assertEqual(self.p.evaluer(en_memoire), ["FA%s.03_88ESS.AC01" % self.a])


if __name__ == "__main__":
    unittest.main()
