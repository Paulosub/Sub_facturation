# -*- coding: utf-8 -*-
"""Données Facturation partagées (contrats, factures, PV) entre les postes du bureau : couture (1) serveur du NAS par HTTP (copie locale, base
fictive) + couture (3) l'app dans un Chrome sans fenêtre. Règle commune : une modification enregistrée dans Facturation arrive au serveur, ou
l'utilisateur est averti — réseau coupé ou lent, page rechargée, deux onglets, deux postes, import d'une sauvegarde, session fermée."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
A, B, N = "99AAA", "99BBB", "99NEU"


def contrat(affaire, **champs):
    return dict({"id": "c-" + affaire, "affaire": affaire, "nom": "Client fictif " + affaire, "projet": "Essai " + affaire}, **champs)


def facture(n, affaire):
    return {"id": "f%d" % n, "num": "FA99.0%d_%s.AC01" % (n, affaire), "contrat_id": "c-" + affaire, "statut": "Envoyée"}


def ralentir_les_envois(p, ms):
    """Décor : liaison lente — chaque envoi de la page à /api/kv met « ms » de plus pour arriver au serveur (frontière du réseau) ;
    window.__partis = envois partis de la page."""
    p.evaluer("(()=>{ const f=window.__fetch0||(window.__fetch0=window.fetch); window.fetch=(u,o)=>o&&o.method==='POST'&&/\\/api\\/kv/.test(String(u))"
              "?(window.__partis=(window.__partis||0)+1,new Promise(r=>setTimeout(r,%d)).then(()=>f(u,o))):f(u,o); return true; })()" % ms)


def marquer(p, affaire, etat="envoyé"):
    """Liste des contrats de Facturation affichée : clic sur « Marquer comme envoyé | signé » du contrat de cette affaire."""
    p.geste((outillage.JS_MARQUER_ENVOYE % json.dumps(affaire)).replace("Marquer comme envoyé", "Marquer comme " + etat))


class Base(unittest.TestCase):
    COMPTES = ("admin",)

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "project", *[{"ID": 9710 + i, "NUMBER": a, "TITLE": "Essai " + a, "PROJECTSTATECODE": 2} for i, a in enumerate((A, B, N))])
        cls.p = outillage.PosteBureau(b).demarrer()
        for c in cls.COMPTES:
            if c != "admin":
                cls.p.compte(c, c)

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.nav.couper()

    def deposer(self, *contrats, factures=()):
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", list(contrats))
        self.p.nas.deposer_kv(self.p.adm, "sa_factures5", list(factures))

    def serveur(self, cle="sa_contrats"):
        return json.loads(self.p.kv(cle).get("v") or "null") or []

    def etats(self):
        """Contrats du serveur : affaire → états posés (« envoye », « signe »)."""
        return {c["affaire"]: [e for e in ("envoye", "signe") if c.get(e)] for c in self.serveur()}

    def attendre_etats(self, attendu, delai=15):
        self.assertEqual(outillage.attendre_que(self.etats, lambda e: e == attendu, delai), attendu)

    def autre_poste(self, affaire, **champs):
        """Un autre poste (administrateur de vérification) modifie, ou ajoute, le contrat de cette affaire."""
        L = self.serveur()
        c = next((x for x in L if x["affaire"] == affaire), None)
        if c is None:
            L.append(contrat(affaire, **champs))
        else:
            c.update(champs)
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", L)

    def ouvrir_les_contrats(self, p=None):
        p = p or self.p
        p.ouvrir_par_le_menu("fx-contrats")
        p.geste("if(!await G.attendre(()=>{ const f=document.getElementById('fx-frame'); return f&&f.contentDocument"
                "&&G.visible(f.contentDocument.querySelector('#tbody-contrats tr')); },30000)) throw new Error('liste des contrats');")

    def recharger(self):
        self.p.nav.ouvrir(self.p.nas.url + "/")
        self.assertEqual(self.p.evaluer(outillage._JS_PRET_BUREAU, 90), "pret")
        self.p.nav.poser_gestes()


class OuvertureSansReseau(Base):
    """Premier relevé des données partagées raté à l'ouverture : rien n'est remplacé sur le serveur, et le relevé est refait."""

    def test_un_contrat_marque_apres_une_coupure_a_l_ouverture_ne_remplace_pas_les_listes_du_bureau(self):
        self.deposer(contrat(A), contrat(B), factures=[facture(1, A), facture(2, B)])
        self.p.connecter("admin")                                   # le poste garde les listes de cette séance
        self.p.geste("await G.attendre(()=>(localStorage.getItem('sa_contrats')||'').includes('99BBB'),15000);")
        self.autre_poste(N)                                         # ajouté entre-temps par un autre poste
        self.p.nav.couper("*/api/kv*")
        self.recharger()
        self.p.ouvrir_par_le_menu("fx-contrats")
        self.p.nav.couper()                                              # réseau rétabli une seconde plus tard
        self.ouvrir_les_contrats()
        marquer(self.p, A)
        self.attendre_etats({A: ["envoye"], B: [], N: []}, 25)
        self.assertEqual([f["id"] for f in self.serveur("sa_factures5")], ["f1", "f2"])


class CoupurePendantLEnregistrement(Base):
    def setUp(self):
        super().setUp()
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()

    def test_la_modification_faite_sans_reseau_part_des_son_retour(self):
        self.p.nav.couper("*/api/*")
        marquer(self.p, A)
        self.assertIn("gardée", self.p.message("gardée", 15))       # l'utilisateur sait que rien n'est encore enregistré
        self.autre_poste(B, envoye=True)                            # un autre poste modifie un AUTRE contrat pendant ce temps
        self.p.nav.couper()
        self.attendre_etats({A: ["envoye"], B: ["envoye"]}, 25)

    def test_la_page_rechargee_avant_le_retour_du_reseau_garde_la_modification(self):
        self.p.nav.couper("*/api/kv*")
        marquer(self.p, A)
        self.autre_poste(B, envoye=True)
        self.recharger()
        self.p.nav.couper()
        self.attendre_etats({A: ["envoye"], B: ["envoye"]}, 25)

    def test_la_page_rechargee_aussitot_apres_l_enregistrement_garde_la_modification(self):
        marquer(self.p, A)
        self.recharger()
        self.attendre_etats({A: ["envoye"], B: []})


class LiaisonLente(Base):
    COMPTES = ("admin", "cdp")

    def setUp(self):
        super().setUp()
        self.deposer(contrat(A), contrat(B), contrat(N))

    def test_deux_modifications_de_suite_du_meme_contrat_arrivent_toutes_les_deux(self):
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        ralentir_les_envois(self.p, 1500)
        marquer(self.p, A)
        self.p.geste("if(!await G.attendre(()=>window.__partis)) throw new Error('envoi');")       # la première est en route, pas encore arrivée
        marquer(self.p, A, "signé")
        self.attendre_etats({A: ["envoye", "signe"], B: [], N: []})
        self.assertNotIn("Conflit", self.p.evaluer("document.body.innerText"))

    def test_un_releve_pendant_l_envoi_n_efface_pas_la_modification(self):
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        ralentir_les_envois(self.p, 7000)                           # plus long que l'intervalle des relevés (5 s)
        marquer(self.p, A)
        self.autre_poste(B, envoye=True)
        self.attendre_etats({A: ["envoye"], B: ["envoye"], N: []}, 40)

    def test_annuler_la_reconnexion_pendant_un_envoi_ne_perd_pas_la_modification(self):
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        ralentir_les_envois(self.p, 15000)
        marquer(self.p, A)
        self.assertEqual(self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["admin"]["ID"])}).statut, 200)
        self.assertTrue(self.p.dialogue("Ouverture de session", "Annuler"))
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>G.trouver('button','Effacer ce poste'),5000);"))
        self.p.cliquer("button", "Ouvrir une session")
        self.se_reconnecter("admin")
        self.attendre_etats({A: ["envoye"], B: [], N: []}, 40)

    def se_reconnecter(self, cle):
        self.p.geste("await G.saisir('.dlg input[autocomplete=username]',%s); await G.saisir('.dlg input[type=password]',%s);"
                     % (json.dumps(C[cle]["USERID"]), json.dumps(C[cle]["mdp"])))
        self.assertTrue(self.p.dialogue("Ouverture de session", "OK"))

    def test_un_autre_compte_se_reconnecte_l_app_previent_de_la_modification_en_attente(self):
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        self.assertEqual(self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["admin"]["ID"])}).statut, 200)
        marquer(self.p, A)
        self.p.geste("await G.attendre(()=>G.trouver('.dlg input[type=password]'),15000);")
        self.se_reconnecter("cdp")
        self.assertTrue(self.p.dialogue("pas encore enregistrées", "Revenir"))
        self.se_reconnecter("admin")                                # le premier compte revient : sa modification part
        self.attendre_etats({A: ["envoye"], B: [], N: []}, 25)


class DeuxOnglets(Base):
    def test_le_second_onglet_n_ecrase_pas_la_modification_du_premier(self):
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        b = self.p.second_onglet()
        try:
            self.ouvrir_les_contrats(b)
            marquer(self.p, A)
            self.attendre_etats({A: ["envoye"], B: []})
            # le second onglet est prévenu que sa liste n'est plus à jour ; il continue sans l'actualiser
            b.geste("if(!await G.attendre(()=>G.trouver('button','Plus tard'),12000)) throw new Error('second onglet : pas prévenu');")
            b.cliquer("button", "Plus tard")
            marquer(b, B)
            self.attendre_etats({A: ["envoye"], B: ["envoye"]})
        finally:
            b.fermer_onglet()


class ChefDeProjetAValider(Base):
    """Droits par défaut du chef de projet : le serveur ajoute « à valider » à ce qu'il modifie."""
    COMPTES = ("admin", "cdp")

    def test_sa_seconde_modification_n_annule_pas_celle_d_un_autre(self):
        self.p.nas.donner_droits(self.p.adm, "cdp", {"projets_voir": "tous"})
        self.deposer(contrat(A), contrat(B), contrat(N))
        self.p.connecter("cdp")
        self.p.ouvrir_ecran("fx-contrats")                          # décor : l'écran n'est dans aucun menu du chef de projet
        self.autre_poste(B, envoye=True)
        marquer(self.p, A)
        self.assertIn("validation", self.p.message("validation", 10))     # il sait que l'administrateur doit valider
        marquer(self.p, N)
        self.attendre_etats({A: ["envoye"], B: ["envoye"], N: ["envoye"]})
        self.assertEqual({c["affaire"] for c in self.serveur() if c.get("_validation")}, {A, N})
        self.p.oublier_les_messages()
        marquer(self.p, A, "annulé")                                # le même contrat une seconde fois : ni conflit, ni fausse « autre fenêtre »
        self.assertTrue(outillage.attendre_que(lambda: next(c for c in self.serveur() if c["affaire"] == A).get("annule"), delai=10))
        self.assertNotIn("autre", " ".join(self.p.messages_affiches()))
        self.assertNotIn("Conflit", self.p.evaluer("document.body.innerText"))


class SaisieEnCours(Base):
    def test_un_calcul_non_enregistre_reste_quand_un_autre_poste_enregistre(self):
        self.deposer(contrat(A))
        self.p.connecter("admin")
        self.p.ouvrir_par_le_menu("fx-calchono")
        champ = "document.getElementById('fx-frame').contentDocument.getElementById('ch_projet')"
        self.p.geste("const e=await G.attendre(()=>{ try{ const x=%s; return G.visible(x)&&x; }catch(_){ return null; } },30000); e.focus(); e.value='Saisie fictive';"
                     " e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));" % champ)
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.autre_poste(A, envoye=True)
        self.p.geste("if(!await G.attendre(()=>(localStorage.getItem('sa_contrats')||'').includes('envoye'),15000)) throw new Error('relevé');")
        self.p.ouvrir_par_le_menu("fx-calchono")
        vu = outillage.attendre_que(lambda: self.p.evaluer("(()=>{ try{ return %s.value; }catch(_){ return null; } })()" % champ),
                                    lambda v: v != "Saisie fictive", 3)       # absence : le cadre ne doit pas être rechargé
        self.assertEqual(vu, "Saisie fictive")


class ImportSauvegarde(Base):
    def test_l_import_remet_ce_qu_un_autre_poste_a_efface(self):
        self.deposer(contrat(A), contrat(B), factures=[facture(1, A), facture(2, B)])
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        self.p.ouvrir_par_le_menu("fx-backup")
        self.deposer(contrat(A), factures=[facture(1, A)])          # un autre poste efface un contrat et une facture
        self.p.geste("await G.attendre(()=>!(localStorage.getItem('sa_contrats')||'').includes('99BBB'),15000);")
        self.p.oublier_les_messages()
        sauvegarde = {"sa_contrats": [contrat(A), contrat(B)], "sa_factures5": [facture(1, A), facture(2, B)]}
        self.p.geste("const d=document.getElementById('fx-frame').contentDocument, i=d.getElementById('importFile'), t=new DataTransfer();"
                     " t.items.add(new File([%s],'sauvegarde.json',{type:'application/json'})); i.files=t.files;"
                     " i.dispatchEvent(new Event('change',{bubbles:true}));" % json.dumps(json.dumps(sauvegarde)))
        self.assertTrue(self.p.dialogue("REMPLACE", "Importer"))
        self.attendre_etats({A: [], B: []})
        self.assertEqual([f["id"] for f in self.serveur("sa_factures5")], ["f1", "f2"])
        self.assertIn("2 contrat(s), 2 facture(s)", self.p.message("Import réussi", 20))


def pv(ident, num, meteo):
    return {"id": ident, "num": num, "date": "2026-12-01", "statut": "annotation", "meteo": meteo, "secs": [], "pres": {}}


class PvDuMemeChantier(Base):
    """Deux personnes sur deux PV différents de la même affaire."""

    def meteos(self):
        d = json.loads(self.p.kv("sa_pv_data").get("v") or "{}")
        return {x["id"]: x["meteo"] for x in d.get("88ESS", {}).get("pvs", [])}

    def test_deux_pv_differents_du_meme_chantier_sont_reunis(self):
        d = {"88ESS": {"cfg": {"cfc": ["211"], "interv": [], "gen": [], "ent": {}, "numDeb": 0}, "pvs": [pv("pv1", 1, "init"), pv("pv2", 2, "init")]}}
        self.p.nas.deposer_kv(self.p.adm, "sa_pv_data", d)
        self.p.connecter("admin")
        self.p.ouvrir_ecran("fx-pv-chantier", "pv:88ESS")           # décor : l'écran n'est plus dans le menu (il s'ouvre depuis le projet)
        ecrire = ("const w=document.getElementById('fx-frame').contentWindow; const i=await G.attendre(()=>[...w.document.querySelectorAll('#panel-pv-chantier input')]"
                  ".find(x=>/'meteo'|meteo/.test(x.getAttribute('onchange')||'')&&G.visible(x)),15000); if(!i) throw new Error('champ Météo');"
                  " i.value=%s; i.dispatchEvent(new Event('change',{bubbles:true}));")
        self.p.geste("const f=await G.attendre(()=>{ const x=document.getElementById('fx-frame'); try{ return x&&typeof x.contentWindow.pvOpen==='function'"
                     "&&x.contentWindow.eval('!!_pvAff')&&x; }catch(_){ return null; } },30000); if(!f) throw new Error('PV'); f.contentWindow.pvOpen('pv1');")
        d["88ESS"]["pvs"][1]["meteo"] = "deux"
        self.p.nas.deposer_kv(self.p.adm, "sa_pv_data", d)
        self.p.geste(ecrire % json.dumps("un"))
        attendu = {"pv1": "un", "pv2": "deux"}
        self.assertEqual(outillage.attendre_que(self.meteos, lambda m: m == attendu, 15), attendu)
        self.p.geste(ecrire % json.dumps("un bis"))                 # la suite de sa saisie arrive aussi, sans rien actualiser
        attendu = {"pv1": "un bis", "pv2": "deux"}
        self.assertEqual(outillage.attendre_que(self.meteos, lambda m: m == attendu, 15), attendu)


if __name__ == "__main__":
    unittest.main()
