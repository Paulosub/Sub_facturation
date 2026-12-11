# -*- coding: utf-8 -*-
"""Données Facturation partagées (contrats, factures, PV) entre les postes du bureau : couture (1) serveur du NAS par HTTP (copie locale, base
fictive) + couture (3) l'app dans un Chrome sans fenêtre. Règle commune : une modification enregistrée dans Facturation arrive au serveur, ou
l'utilisateur est averti — réseau coupé ou lent, page rechargée, deux onglets, deux postes, import d'une sauvegarde, session fermée."""
import datetime, json, os, sys, unittest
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
    COMPTES, EQUIPE = ("admin",), "cdp"                             # EQUIPE : compte de l'équipe de l'affaire 88ESS

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille(cls.EQUIPE)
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


class ReponsePerdue(Base):
    """Envoi reçu et gardé par le serveur, réponse perdue en route : ce n'est pas la modification d'un autre poste."""

    def setUp(self):
        super().setUp()
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        # décor : le prochain envoi de données partagées arrive au serveur, sa réponse se perd et le réseau reste coupé jusqu'à reseau_revenu() (frontière du réseau)
        self.p.evaluer("(()=>{ const f=window.fetch, non=()=>{ throw new TypeError('Failed to fetch'); }; let n=0; window.__revenu=false;"
                       " window.fetch=async(u,o)=>{ const post=o&&o.method==='POST'; if(window.__revenu||!/\\/api\\/kv/.test(String(u))||(post&&!/sa_contrats/.test(o.body))) return f(u,o);"
                       " if(!post||n++) non(); await f(u,o); non(); }; return true; })()")
        marquer(self.p, A)
        self.assertIn("injoignable", self.p.message("injoignable", 15))
        self.assertEqual(self.etats(), {A: ["envoye"], B: []})

    def reseau_revenu(self):
        self.p.evaluer("(window.__revenu=true)")

    def test_la_modification_suivante_du_meme_contrat_est_enregistree(self):
        marquer(self.p, A, "signé")
        self.reseau_revenu()
        self.attendre_etats({A: ["envoye", "signe"], B: []}, 20)
        self.assertFalse(self.p.evaluer("window.__geste.affiche('Conflit')"))

    def test_un_vrai_conflit_reste_annonce(self):
        """Le même contrat, signé ici après la réponse perdue, est modifié entre-temps par un autre poste : rien n'est écrasé."""
        self.autre_poste(A, nom="Autre poste fictif")
        marquer(self.p, A, "signé")
        self.reseau_revenu()
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('Conflit')"), delai=20))
        c = next(c for c in self.serveur() if c["affaire"] == A)
        self.assertEqual((c["nom"], c.get("envoye"), bool(c.get("signe"))), ("Autre poste fictif", True, False))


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

    def test_la_modification_d_un_onglet_ferme_sans_reseau_survit_a_celle_d_un_autre_poste(self):
        """« Votre modification est gardée sur ce poste et partira dès son retour » : vrai aussi quand l'onglet est fermé, qu'un autre onglet reste
        ouvert et qu'un autre poste enregistre la même liste entre-temps."""
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        b = self.p.second_onglet()
        self.ouvrir_les_contrats(b)
        self.p.nav.couper("*/api/kv*")
        b.nav.couper("*/api/kv*")
        marquer(b, B)
        self.assertIn("gardée", b.message("gardée", 15))
        b.fermer_onglet()
        self.autre_poste(A, envoye=True)
        self.p.nav.couper()
        self.p.geste("if(!await G.attendre(()=>JSON.parse(SGKV.base.sa_contrats).some(c=>c.envoye),15000)) throw new Error('relevé');")
        # décor : plus de deux minutes ont passé (l'onglet resté ouvert reprend alors ce qu'un onglet disparu n'a pas envoyé)
        self.p.evaluer("(()=>{ const k='sg3_kv_att:sa_contrats', m=JSON.parse(localStorage.getItem(k)); m.t-=130000; localStorage.setItem(k,JSON.stringify(m)); return true; })()")
        self.attendre_etats({A: ["envoye"], B: ["envoye"]}, 25)

    def test_un_onglet_ne_reprend_pas_la_modification_d_un_onglet_encore_ouvert(self):
        """Coupure de plus d'une minute : la modification reste à l'onglet qui l'a faite, sa modification suivante du même contrat arrive aussi."""
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        b = self.p.second_onglet()
        try:
            self.p.nav.couper("*/api/kv*")
            b.nav.couper("*/api/kv*")
            marquer(self.p, A)
            self.assertIn("gardée", self.p.message("gardée", 15))
            # décor : la coupure a commencé il y a plusieurs minutes ; le premier onglet, toujours ouvert, continue ses essais (un toutes les 5 s)
            self.p.evaluer("(()=>{ const k='sg3_kv_att:sa_contrats', m=JSON.parse(localStorage.getItem(k)); m.t-=200000; localStorage.setItem(k,JSON.stringify(m)); return true; })()")
            self.p.geste("const t=Date.now(); await G.attendre(()=>Date.now()-t>6000,8000);")
            b.nav.couper()                                          # le réseau revient d'abord pour le second onglet
            self.assertEqual(outillage.attendre_que(self.etats, lambda e: e[A], 8), {A: [], B: []})     # rien ne part à la place du premier
            self.p.nav.couper()
            marquer(self.p, A, "signé")
            self.attendre_etats({A: ["envoye", "signe"], B: []}, 20)
        finally:
            b.fermer_onglet()


class ModificationPerdueAnnoncee(Base):
    """« Votre dernière modification n'a pas été enregistrée » reste à l'écran jusqu'à ce que la personne ferme le bandeau."""

    def test_un_autre_enregistrement_du_bureau_ne_remplace_pas_l_annonce(self):
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        affiche = lambda t: self.p.evaluer("window.__geste.affiche(%s)" % json.dumps(t))
        self.p.nav.couper("*/api/kv?since*")                        # le poste n'a pas encore relevé la version de l'autre
        self.autre_poste(A, projet="Titre d'un autre poste")
        marquer(self.p, A)
        self.assertTrue(outillage.attendre_que(lambda: affiche("Conflit : « contrats »"), delai=15))
        self.p.nav.couper()
        self.p.nas.deposer_kv(self.p.adm, "sa_pv_data", {"88ESS": {"cfg": {}, "pvs": [pv("pv1", 1, "soleil")]}})
        self.assertTrue(outillage.attendre_que(lambda: affiche("des modifications ont été faites sur un autre poste"), delai=15))
        self.assertTrue(affiche("Conflit : « contrats »"))
        self.p.cliquer("button", "Actualiser")
        self.assertFalse(outillage.attendre_que(lambda: affiche("Conflit : « contrats »") or affiche("des modifications ont été faites"), lambda v: not v, 5))


class ImprimerApresUneModificationDuBureau(Base):
    """Un autre poste enregistre un contrat, ou « Actualiser » est cliqué : le cadre Facturation est refait. Les documents s'impriment comme avant."""

    def setUp(self):
        super().setUp()
        self.deposer(contrat(A), contrat(B))
        self.p.connecter("admin")

    def imprimer(self):
        """Heures ▸ Rapport des heures ▸ Imprimer → nombre de pages affiché par la fenêtre (« — » : le document n'est pas arrivé)."""
        self.p.ouvrir_par_le_menu("h-rapport")
        self.p.cliquer("#tools button, #main button", "Imprimer")
        pages = outillage.attendre_que(lambda: self.p.evaluer("(document.querySelector('.sgdv-np')||{textContent:'—'}).textContent"), lambda t: t.isdigit(), 15)
        self.assertRegex(pages, r"^\d+$")

    def fermer(self):
        self.p.geste("const b=[...document.querySelectorAll('.sglv-btn')].find(G.visible); b.click(); if(!await G.attendre(()=>!document.querySelector('.sgdv-np'))) throw new Error('fenêtre du document');")

    def cadre_refait(self):
        self.p.geste("if(!await G.attendre(()=>window.__cadre0!==document.getElementById('fx-frame'),20000)) throw new Error('cadre');")     # décor : la page a relevé la modification

    def marquer_le_cadre(self):
        self.p.evaluer("(window.__cadre0=document.getElementById('fx-frame'),!!window.__cadre0)")

    def test_relevee_pendant_qu_on_est_dans_les_heures(self):
        self.imprimer()
        self.fermer()
        self.marquer_le_cadre()
        self.autre_poste(A, envoye=True)
        self.cadre_refait()
        self.imprimer()

    def test_apres_actualiser(self):
        self.imprimer()
        self.fermer()
        self.ouvrir_les_contrats()
        self.marquer_le_cadre()
        self.autre_poste(B, envoye=True)
        self.p.geste("await G.attendre(()=>G.trouver('button','Plus tard'),15000); await G.cliquer('button','Actualiser');")
        self.cadre_refait()
        self.imprimer()

    def test_document_reste_lisible_s_il_est_ouvert_a_ce_moment(self):
        self.imprimer()
        self.autre_poste(A, note="relevée")
        self.p.geste("if(!await G.attendre(()=>(localStorage.getItem('sa_contrats')||'').includes('relevée'),15000)) throw new Error('relevé');")       # décor
        self.p.geste("const z=()=>document.querySelector('.sglp-zm').textContent, z0=z(); await G.cliquer('.sglp-bt','Agrandir');"
                     " if(!await G.attendre(()=>z()!==z0,5000)) throw new Error('zoom');")
        page = "(()=>{ const c=document.querySelector('.sglp-pages canvas'); return !!c; })()"
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer(page), delai=6))


class PremierEnregistrementDuBureau(unittest.TestCase):
    """Base neuve : une liste n'existe pas encore sur le serveur, deux postes y enregistrent leur premier contrat presque en même temps."""

    def test_les_deux_premiers_contrats_sont_gardes(self):
        p = outillage.PosteBureau(outillage.base_feuille("cdp")).demarrer("admin")
        self.addCleanup(p.arreter)
        p.ouvrir_par_le_menu("fx-contrats")
        p.geste("if(!await G.attendre(()=>{ const f=document.getElementById('fx-frame'); return f&&f.contentWindow.persist&&typeof SGKV==='object'&&SGKV.on; },30000))"
                " throw new Error('Facturation');")                 # décor : Facturation prête, premier relevé fait
        self.assertIsNone(p.kv("sa_contrats").get("v"))
        p.nav.couper("*/api/kv?since*")                             # la page n'a pas encore relevé l'enregistrement de l'autre poste
        p.nas.deposer_kv(p.adm, "sa_contrats", [contrat(A)])
        # décor : ce que fait Facturation quand elle enregistre son premier contrat
        p.evaluer("(document.getElementById('fx-frame').contentWindow.localStorage.setItem('sa_contrats',%s), true)" % json.dumps(json.dumps([contrat(B)])))
        lire = lambda: sorted(c["affaire"] for c in json.loads(p.kv("sa_contrats").get("v") or "[]"))
        self.assertEqual(outillage.attendre_que(lire, lambda v: B in v, 15), [A, B])


class StockageDuPostePlein(Base):
    """Plus de place dans le navigateur : les listes des autres postes ne peuvent plus être gardées ici. L'app le dit, et se rattrape dès qu'il y a de la place."""

    def test_l_app_dit_que_la_liste_n_est_plus_a_jour(self):
        self.deposer(contrat(A))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        # décor : stockage rempli, il reste environ 1'500 caractères
        self.p.evaluer("(()=>{ let n=4194304; for(;n>=1;n=Math.floor(n/2)) for(;;) try{ localStorage.setItem('remplissage',(localStorage.getItem('remplissage')||'')+'x'.repeat(n)); }catch(_){ break; }"
                       " localStorage.setItem('remplissage',localStorage.getItem('remplissage').slice(1500)); return true; })()")
        self.autre_poste(A, note="y" * 4000)
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('plein')"), delai=15))
        self.assertTrue(self.p.evaluer("window.__geste.affiche('contrats')"))
        self.p.evaluer("(localStorage.removeItem('remplissage'), true)")
        lire = lambda: self.p.evaluer("(localStorage.getItem('sa_contrats')||'').length>4000")
        self.assertTrue(outillage.attendre_que(lire, delai=15))
        self.assertFalse(outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('plein')"), lambda v: not v, 8))


class PosteNeufStockageTropPetit(Base):
    """Données du bureau plus grandes que la place d'un navigateur neuf (environ 5 millions de caractères) : ce que le poste n'a pas pu garder n'est jamais
    remplacé sur le serveur par la liste vide, plus un élément, qu'il a à la place."""
    EQUIPE = "admin"

    def tearDown(self):
        self.p.evaluer("(localStorage.clear(), true)")
        for cle, vide in (("sa_pv_data", {}), ("sa_contrats", [])):
            self.p.nas.deposer_kv(self.p.adm, cle, vide)

    def poste_neuf(self):
        self.p.connecter("admin")
        self.p.evaluer("(localStorage.clear(), true)")              # décor : poste neuf
        self.recharger()
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('plein')"), delai=15))

    def test_un_pv_commence_sur_un_poste_neuf_ne_remplace_pas_les_pv_du_bureau(self):
        gros = {a: {"cfg": {"cfc": [], "interv": [], "gen": [], "ent": {}, "numDeb": 0},
                    "pvs": [dict(pv("pv-%s-%d" % (a, i), i, "init"), secs=[{"t": "IMAGES", "lines": [{"k": "t", "v": "x" * 250000}]}]) for i in range(n)]}
                for a, n in ((A, 12), (B, 9))}                      # plus que la place d'un navigateur (environ 5 millions de caractères)
        self.p.nas.deposer_kv(self.p.adm, "sa_pv_data", gros)
        self.poste_neuf()
        self.p.ouvrir_dans_le_projet("88ESS", "Chantier", "PV de chantier")
        self.p.cliquer("button", "Commencer les PV de chantier")
        lire = lambda: {a: len(x["pvs"]) for a, x in json.loads(self.p.kv("sa_pv_data")["v"]).items()}
        self.assertEqual(outillage.attendre_que(lire, lambda v: "88ESS" in v, 25), {A: 12, B: 9, "88ESS": 0})
        self.assertTrue(self.p.evaluer("window.__geste.affiche('plein')"))     # le poste n'a toujours pas tout : c'est encore dit

    def test_un_contrat_ajoute_sur_un_poste_neuf_ne_remplace_pas_ceux_du_bureau(self):
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [contrat(A, note="x" * 5300000), contrat(B)])
        self.poste_neuf()
        self.p.ouvrir_par_le_menu("fx-contrats")
        # décor : ce que fait « Enregistrer » d'un nouveau contrat — la liste du cadre, plus un, écrite dans son stockage
        self.p.geste("const f=await G.attendre(()=>{ const x=document.getElementById('fx-frame'); try{ return x&&x.contentWindow.eval('Array.isArray(contrats)')&&x; }catch(_){ return null; } },30000);"
                     " f.contentWindow.eval(%s);" % json.dumps("contrats.push(%s); localStorage.setItem('sa_contrats',JSON.stringify(contrats))" % json.dumps(contrat(N))))
        lire = lambda: [c["affaire"] for c in self.serveur()]
        self.assertEqual(outillage.attendre_que(lire, lambda v: N in v, 25), [A, B, N])


class ChefDeProjetAValider(Base):
    """Droits par défaut du chef de projet : le serveur ajoute « à valider » à ce qu'il modifie."""
    COMPTES = ("admin", "cdp")

    def setUp(self):
        super().setUp()
        self.p.nas.donner_droits(self.p.adm, "cdp", {"projets_voir": "tous"})

    def ouvrir_les_contrats_du_chef_de_projet(self):
        self.p.connecter("cdp")
        self.p.ouvrir_ecran("fx-contrats")                          # décor : l'écran n'est dans aucun menu du chef de projet

    def retirer_envoye(self, affaire):
        """Liste des contrats : clic sur « ENVOYÉ … — cliquer pour retirer l'état »."""
        self.p.geste((outillage.JS_MARQUER_ENVOYE % json.dumps(affaire)).replace("Marquer comme envoyé", "ENVOYÉ"))

    def test_sa_seconde_modification_n_annule_pas_celle_d_un_autre(self):
        self.deposer(contrat(A, envoye=True), contrat(B), contrat(N, envoye=True))
        self.ouvrir_les_contrats_du_chef_de_projet()
        self.autre_poste(B, envoye=True)
        self.retirer_envoye(A)
        self.assertIn("validation", self.p.message("validation", 10))     # il sait que l'administrateur doit valider
        self.retirer_envoye(N)
        self.attendre_etats({A: [], B: ["envoye"], N: []})
        self.assertEqual({c["affaire"] for c in self.serveur() if c.get("_validation")}, {A, N})
        self.p.oublier_les_messages()
        marquer(self.p, A, "annulé")                                # le même contrat une seconde fois : ni conflit, ni fausse « autre fenêtre »
        self.assertTrue(outillage.attendre_que(lambda: next(c for c in self.serveur() if c["affaire"] == A).get("annule"), delai=10))
        self.assertNotIn("autre", " ".join(self.p.messages_affiches()))
        self.assertNotIn("Conflit", self.p.evaluer("document.body.innerText"))

    def test_offre_envoyee_puis_signee_sans_nouvelle_validation(self):
        """L'offre est prête à partir : la marquer « envoyée », puis « signée », ne la remet pas « à valider » (le PDF resterait bloqué)."""
        self.deposer(contrat(A, date="2026-11-02", hht=1000))
        self.ouvrir_les_contrats_du_chef_de_projet()
        self.p.oublier_les_messages()
        marquer(self.p, A)
        self.attendre_etats({A: ["envoye"]})
        marquer(self.p, A, "signé")
        self.attendre_etats({A: ["envoye", "signe"]})
        self.assertNotIn("_validation", self.serveur()[0])
        self.assertEqual([m for m in self.p.messages_affiches() if "validation" in m], [])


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
    def importer(self, sauvegarde):
        """Import / Export ▸ « Depuis un fichier », confirmé."""
        self.p.geste("const d=document.getElementById('fx-frame').contentDocument, i=d.getElementById('importFile'), t=new DataTransfer();"
                     " t.items.add(new File([%s],'sauvegarde.json',{type:'application/json'})); i.files=t.files;"
                     " i.dispatchEvent(new Event('change',{bubbles:true}));" % json.dumps(json.dumps(sauvegarde)))
        self.assertTrue(self.p.dialogue("REMPLACE", "Importer"))

    def test_l_import_remet_ce_qu_un_autre_poste_a_efface(self):
        self.deposer(contrat(A), contrat(B), factures=[facture(1, A), facture(2, B)])
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        self.p.ouvrir_par_le_menu("fx-backup")
        self.deposer(contrat(A), factures=[facture(1, A)])          # un autre poste efface un contrat et une facture
        self.p.geste("await G.attendre(()=>!(localStorage.getItem('sa_contrats')||'').includes('99BBB'),15000);")
        self.p.oublier_les_messages()
        self.importer({"sa_contrats": [contrat(A), contrat(B)], "sa_factures5": [facture(1, A), facture(2, B)]})
        self.attendre_etats({A: [], B: []})
        self.assertEqual([f["id"] for f in self.serveur("sa_factures5")], ["f1", "f2"])
        self.assertIn("2 contrat(s), 2 facture(s)", self.p.message("Import réussi", 20))

    def test_des_heures_d_une_ancienne_provenance_sont_importees_et_c_est_dit(self):
        """Heures d'un ancien fichier : leur provenance est récrite « csv » ; l'import annoncé est celui que le serveur a reçu."""
        self.deposer(contrat(A))
        self.p.connecter("admin")
        self.ouvrir_les_contrats()
        self.p.ouvrir_par_le_menu("fx-backup")
        self.p.oublier_les_messages()
        h = {"collab": "k1", "affaire": A, "date": "2026-11-03", "heures": 4, "desc": "Essai"}
        self.importer({"sa_contrats": [contrat(A), contrat(B)], "sa_factures5": [facture(1, A)],
                       "sa_heures": [dict(h, id="h1", source="ancien"), dict(h, id="h2", source="fh"), dict(h, id="h3")]})
        outillage.attendre_que(lambda: [t for t in self.p.messages_affiches() if "Import" in t], bool, 30)
        dits = [t for t in self.p.messages_affiches() if "Import" in t]
        self.assertEqual(len(dits), 1)
        self.assertIn("Import réussi", dits[0])
        self.assertIn("2 contrat(s), 1 facture(s)", dits[0])
        self.assertEqual([(x["id"], x.get("source")) for x in self.serveur("sa_heures")], [("h1", "csv"), ("h2", "fh"), ("h3", None)])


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


class FactureRenumerotee(unittest.TestCase):
    """Le numéro d'une facture neuve est pris au même instant par une facture que le chef de projet ne voit pas : le serveur donne le suivant. La modification
    suivante de cette facture, sans « Actualiser », est enregistrée : personne d'autre n'y a touché."""

    CADRE = ("const D=await G.attendre(()=>{ const f=document.getElementById('fx-frame'); return f&&G.visible(f)&&f.contentDocument; },30000);"
             " if(!D) throw new Error('Facturation pas affichée'); ")

    def test_modification_suivante_enregistree(self):
        an = datetime.date.today().strftime("%y")
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "project", {"ID": 9711, "NUMBER": "99BBB", "TITLE": "Essai 99BBB", "PROJECTSTATECODE": 2})
        p = outillage.PosteBureau(b).demarrer("cdp")
        self.addCleanup(p.arreter)
        c = lambda a: {"id": "c-" + a, "affaire": a, "nom": "Client fictif", "projet": "Essai " + a, "date": "2026-01-15", "hht": 100000, "httc": 108100, "tva": 8.1, "rabais": 0,
                       "frais": 0, "nonord": [], "phases": {"431b": 100}, "detail": {"inputs": {}, "checks": {"ch_chk_ord": True}, "dsets": {}}}
        autre = lambda n: {"id": "f%d-99BBB" % n, "num": "FA%s.0%d_99BBB.AC01" % (an, n), "type": "Demande d'acompte n°1", "contrat_id": "c-99BBB", "date": "2026-03-01",
                           "statut": "Envoyée", "_ttc": 21620, "_fttc": 0, "ttc": 21620, "fttc": 0, "tva": 8.1, "rabais": 0, "frais": 0, "hl": [], "phases": {"431b": 20}}
        p.nas.deposer_kv(p.adm, "sa_contrats", [c("88ESS"), c("99BBB")])
        p.nas.deposer_kv(p.adm, "sa_factures5", [autre(1)])
        p.connecter("cdp")
        p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        p.cliquer("#main button", "Nouvelle facture")
        p.geste(self.CADRE + "await G.attendre(()=>G.visible(D.getElementById('f_contrat'))); const o=[...D.getElementById('f_contrat').options].find(o=>o.text.includes('88ESS'));"
                " await G.saisir('#f_contrat', o.value, D); await G.saisir('#ff_431b', '40', D);")
        p.nav.couper("*/api/kv?since*")
        p.nas.deposer_kv(p.adm, "sa_factures5", [autre(1), autre(2)])
        p.geste(self.CADRE + "await G.cliquer('#btn-save-facture', '', D);")
        p.geste("if(!await G.attendre(()=>document.body.innerText.includes('votre facture porte le numéro'),15000)) throw new Error('renumérotation pas annoncée');")
        p.nav.couper()
        outillage.attendre(lambda: p.evaluer("sgNumeroFacture('%s')" % an) == 3, 20)                # décor : relevés repris
        p.ouvrir_ecran("fx-factures")                                                               # décor : liste hors du menu de ce profil
        p.geste(self.CADRE + "const s=await G.attendre(()=>[...D.querySelectorAll('select[onchange*=updateStatut]')].find(G.visible),30000);"
                " s.value='Payée'; s.dispatchEvent(new Event('change',{bubbles:true}));")
        lue = lambda: [(f["num"], f["statut"]) for f in json.loads(p.kv("sa_factures5")["v"]) if f["contrat_id"] == "c-88ESS"]
        attendu = [("FA%s.03_88ESS.AC01" % an, "Payée")]
        self.assertEqual(outillage.attendre_que(lue, lambda l: l == attendu, 15), attendu)
        self.assertNotIn("Conflit", p.evaluer("document.body.innerText"))


if __name__ == "__main__":
    unittest.main()
