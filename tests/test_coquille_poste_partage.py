# -*- coding: utf-8 -*-
"""Poste du bureau partagé entre plusieurs comptes : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un
Chrome sans fenêtre. Un onglet n'affiche que les données du compte dont la session est ouverte, avec ses droits du moment ; une session qui se
termine ne laisse rien à lire, et une déconnexion qui n'a pas abouti se voit."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
CHAMP_PROJET = "document.getElementById('fx-frame').contentDocument.getElementById('ch_projet')"


def lire(p, js):
    """Valeur lue dans la page, None si elle se recharge à cet instant."""
    try:
        return p.evaluer(js)
    except (outillage.ErreurJS, RuntimeError):
        return None


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "staffrate", {"ID": 9850, "STAFF_ID": outillage.STAFF_FH, "RATE": 77.0, "VALIDFROM": "2020-01-01"})
        outillage.ajouter(b, "sgapport", {"ID": 9851, "TYPE": "versement", "STAFF_ID": outillage.STAFF_FH, "PROJECT_ID": None, "DATE": "2026-11-02", "MONTANT": 100})
        cls.p = outillage.PosteBureau(b).demarrer()
        cls.p.compte("cdp", "cdp")
        cls.p.compte("collab", "collab")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.nav.couper()
        self.p.nas.donner_profil(self.p.adm, C["cdp"]["ID"], "cdp")

    def fermer_la_session_de(self, cle):
        self.assertEqual(self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C[cle]["ID"])}).statut, 200)

    def page_de_connexion(self, delai=20):
        return outillage.attendre_que(lambda: lire(self.p, "document.title"), lambda t: "Connexion" in (t or ""), delai)

    def se_deconnecter(self):
        self.p.cliquer("#nx-side button", "Se déconnecter")
        self.p.cliquer(".menu div", "Se déconnecter")
        self.assertTrue(self.p.dialogue("Fermer la session", "Se déconnecter"))


# la règle porte sur la MÉMOIRE de la page (profil appliqué, taux internes du compte précédent), que l'écran ne montre pas : exception de tests/LISEZMOI.md
MEMOIRE = "({profil:SG_ACC.profil, qui:SG_ACC.userid||null, taux:DS.all('staffrate').length})"


class DeuxOngletsDeuxComptes(Base):
    def test_l_onglet_de_l_administrateur_ne_garde_rien_quand_un_autre_compte_s_est_connecte(self):
        self.p.connecter("admin")
        self.assertEqual(self.p.evaluer(MEMOIRE)["taux"], 1)
        b = self.p.second_onglet()
        try:
            # décor : déconnexion et connexion du chef de projet se suivent sans qu'un relevé du premier onglet tombe entre les deux
            b.evaluer("fetch('/api/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}).then(()=>fetch('/api/login',{method:'POST',"
                      "headers:{'Content-Type':'application/json'},body:JSON.stringify({userid:%s,password:%s,override:true})})).then(r=>r.status)"
                      % (json.dumps(C["cdp"]["USERID"]), json.dumps(C["cdp"]["mdp"])))
            attendu = {"profil": "cdp", "qui": "essai.cdp", "taux": 0}
            self.assertEqual(outillage.attendre_que(lambda: lire(self.p, MEMOIRE), lambda m: m == attendu, 30), attendu)
        finally:
            b.fermer_onglet()

    def test_se_deconnecter_dans_un_onglet_vide_aussi_l_autre(self):
        self.p.connecter("admin")
        b = self.p.second_onglet()
        try:
            b.cliquer("#nx-side button", "Se déconnecter")
            b.cliquer(".menu div", "Se déconnecter")
            b.dialogue("Fermer la session", "Se déconnecter")
            self.assertIn("Connexion", self.page_de_connexion() or "")
        finally:
            b.fermer_onglet()


class DeconnexionRatee(Base):
    """« Se déconnecter » alors que le serveur ne reçoit pas la demande : la session y reste ouverte, il faut le dire et recommencer."""

    def test_l_echec_est_annonce_et_la_deconnexion_refaite(self):
        self.p.connecter("admin")
        self.p.nav.couper("*/api/logout*")
        self.se_deconnecter()
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>document.body.innerText.includes('NON fermée sur le serveur'),15000);"))
        self.p.nav.couper()
        self.p.cliquer("button", "Réessayer")
        self.assertIn("Connexion", self.page_de_connexion() or "")

    def test_l_app_rouverte_ensuite_demande_le_mot_de_passe(self):
        self.p.connecter("admin")
        self.p.nav.couper("*/api/logout*")
        self.se_deconnecter()
        self.p.geste("await G.attendre(()=>document.body.innerText.includes('NON fermée'),15000);")
        self.p.nav.ouvrir("about:blank")                            # la personne s'en va ; le réseau revient ; la suivante ouvre l'app
        self.p.nav.couper()
        self.p.nav.ouvrir(self.p.nas.url + "/")
        self.assertIn("Connexion", self.page_de_connexion() or "")


class SessionFermee(Base):
    def test_rien_n_est_lisible_ni_accessible_derriere_la_fenetre_de_connexion(self):
        self.p.connecter("cdp")
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.texte("88ESS")
        self.fermer_la_session_de("cdp")
        self.p.geste("if(!await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),15000)) throw new Error('fenêtre');")
        # sous chaque point de l'écran, le premier fond opaque est-il celui de l'app ?
        vu = self.p.evaluer("(()=>{ const app=document.getElementById('nx-shell').parentNode, out=[]; for(let x=20;x<innerWidth;x+=60) for(let y=20;y<innerHeight;y+=60){"
                            " const f=document.elementsFromPoint(x,y).find(e=>/^rgb\\(/.test(getComputedStyle(e).backgroundColor));"
                            " if(!f||f===document.body||f===document.documentElement||app.contains(f)) out.push(f?f.id||f.className||f.tagName:'aucun fond'); }"
                            " return [...new Set(out)].slice(0,5); })()")
        self.assertEqual(vu, [])
        # ni par le clavier : la recherche ⌘K ne s'ouvre pas
        self.p.geste("document.body.dispatchEvent(new KeyboardEvent('keydown',{key:'k',metaKey:true,bubbles:true,cancelable:true}));")
        self.assertFalse(self.p.geste("return !!await G.attendre(()=>G.visible(document.getElementById('nx-pq')),1000);"))

    def test_apres_la_reconnexion_l_app_est_de_nouveau_la(self):
        self.p.connecter("cdp")
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.fermer_la_session_de("cdp")
        self.p.geste("await G.attendre(()=>G.trouver('.dlg input[type=password]'),15000);"
                     "await G.saisir('.dlg input[autocomplete=username]',%s); await G.saisir('.dlg input[type=password]',%s);"
                     % (json.dumps(C["cdp"]["USERID"]), json.dumps(C["cdp"]["mdp"])))
        self.assertTrue(self.p.dialogue("Ouverture de session", "OK"))
        self.p.geste("if(!await G.attendre(()=>!document.querySelector('.ov'),8000)) throw new Error('fenêtre restée');")
        self.p.cliquer("#main tr[data-go]", "88ESS")
        self.assertIn("88ESS", self.p.texte("88ESS"))


class ProfilAbaisse(Base):
    def test_une_page_ouverte_suit_le_nouveau_profil_de_son_compte(self):
        self.p.nas.donner_profil(self.p.adm, C["cdp"]["ID"], "admin")
        self.p.connecter("cdp")
        self.assertEqual(self.p.evaluer(MEMOIRE), {"profil": "admin", "qui": "essai.cdp", "taux": 1})
        self.p.nas.donner_profil(self.p.adm, C["cdp"]["ID"], "collab")
        attendu = {"profil": "collab", "qui": "essai.cdp", "taux": 0}
        self.assertEqual(outillage.attendre_que(lambda: lire(self.p, MEMOIRE), lambda m: m == attendu, 30), attendu)


class PosteChangeDeMain(Base):
    """Page fermée sans « Se déconnecter », session terminée, puis un autre compte sur le même poste."""

    def test_ni_brouillon_ni_recherche_du_compte_precedent(self):
        self.p.connecter("admin")
        self.p.ouvrir_par_le_menu("affd-gestion")
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.geste("await G.saisir('#sg-mesp-q','88');")
        self.p.ouvrir_par_le_menu("fx-calchono")
        self.p.geste("const e=await G.attendre(()=>{ try{ const x=%s; return G.visible(x)&&x; }catch(_){ return null; } },30000); e.value='Saisie fictive';"
                     " e.dispatchEvent(new Event('input',{bubbles:true}));" % CHAMP_PROJET)
        self.assertIn("Saisie fictive", outillage.attendre_que(lambda: self.p.evaluer("localStorage.getItem('sa_calc_draft')"), bool, 5) or "")
        self.p.nav.ouvrir("about:blank")
        self.fermer_la_session_de("admin")
        self.p.connecter("collab")
        cles = outillage.attendre_que(lambda: self.p.cles_poste(), lambda k: "sa_calc_draft" not in k and "sg3_mesp_q" not in k, 10)
        self.assertNotIn("sa_calc_draft", cles)
        self.assertNotIn("sg3_mesp_q", cles)


class ChoixDesEcrans(Base):
    CHOIX = ["sg3_apport_staff", "sg3_listep_q", "sg3_sit"]

    def choix_gardes(self):
        return sorted(k for k in self.p.cles_poste() if k in self.CHOIX)

    def choisir(self):
        """Une recherche dans la liste des projets, un projet dans Situation des heures, un collaborateur dans Apports."""
        self.p.connecter("admin")
        self.p.ouvrir_ecran("dom-projets")                          # décor : ouverte par le nom du chapitre, sans entrée à elle dans le menu
        self.p.cliquer("#main [data-go=nx-listeprojets]", "")
        self.p.geste("await G.saisir('#sg-listep-q','recherche fictive');")
        self.p.ouvrir_par_le_menu("nx-situation")
        self.p.geste("const s=await G.attendre(()=>[...document.querySelectorAll('#main select')].find(x=>G.visible(x)&&[...x.options].some(o=>/88ESS/.test(o.textContent))));"
                     " s.value=[...s.options].find(o=>/88ESS/.test(o.textContent)).value; s.dispatchEvent(new Event('change',{bubbles:true}));")
        self.p.ouvrir_par_le_menu("nx-apports")
        self.p.cliquer("#main [data-fn=s_%d]" % outillage.STAFF_FH, "")
        self.assertEqual(self.choix_gardes(), self.CHOIX)           # l'app les a bien gardés pendant la séance

    def test_se_deconnecter_retire_les_recherches_et_les_choix_du_compte(self):
        self.choisir()
        self.se_deconnecter()
        self.page_de_connexion()
        self.assertEqual(self.choix_gardes(), [])

    def test_la_page_de_connexion_les_retire_aussi(self):
        """Séance terminée sans « Se déconnecter » (échue, fermée par l'administrateur), page rouverte."""
        self.choisir()
        self.p.nav.ouvrir("about:blank")
        self.fermer_la_session_de("admin")
        self.p.nav.ouvrir(self.p.nas.url + "/")
        self.assertIn("Connexion", self.page_de_connexion() or "")
        self.assertEqual(outillage.attendre_que(self.choix_gardes, lambda k: not k, 5), [])


class CopieDeSecours(Base):
    def test_se_deconnecter_retire_aussi_la_copie_de_secours_d_un_descriptif(self):
        self.p.connecter("admin")
        # décor : la copie qu'écrit la feuille d'un descriptif fermée avant l'enregistrement de la dernière frappe
        self.p.evaluer("(localStorage.setItem('sg3_desc_sec:1:descriptif','{\"v\":1,\"d\":{\"titre\":\"fictif\"}}'), true)")
        self.se_deconnecter()
        self.page_de_connexion()
        self.assertNotIn("sg3_desc_sec:1:descriptif", self.p.cles_poste())


class PageDeConnexion(Base):
    """Page rouverte une fois la session terminée : la page de connexion ne laisse rien à lire du compte précédent, sauf une modification pas encore
    envoyée (elle part à la reconnexion du même compte)."""

    def rouvrir_sans_session(self, cle):
        self.fermer_la_session_de(cle)
        self.p.nav.ouvrir(self.p.nas.url + "/")
        self.assertIn("Connexion", self.page_de_connexion() or "")

    def cles_du_compte(self):
        return [k for k in self.p.cles_poste() if k.startswith(("sa_", "sg3_kv", "nx_recent", "sg3_vue"))]

    def test_rien_du_compte_ne_reste_sur_le_poste(self):
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [{"id": "c1", "affaire": "88ESS", "nom": "Client fictif"}])
        self.p.connecter("admin")
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        outillage.attendre(lambda: "sa_contrats" in self.p.cles_poste(), 20)                         # décor : données du bureau relevées
        self.p.evaluer("(sessionStorage.setItem('essai-fictif','1'), true)")                         # décor : mémoire de l'onglet
        self.rouvrir_sans_session("admin")
        self.assertEqual(outillage.attendre_que(self.cles_du_compte, lambda k: not k, 10), [])
        self.assertIsNone(self.p.evaluer("sessionStorage.getItem('essai-fictif')"))
        self.assertNotIn("SUBGestion", outillage.attendre_que(
            lambda: self.p.evaluer("indexedDB.databases().then(L=>L.map(d=>d.name))"), lambda n: "SUBGestion" not in n, 10))

    def test_une_modification_pas_encore_envoyee_est_gardee(self):
        self.p.connecter("admin")
        outillage.attendre(lambda: "sa_contrats" in self.p.cles_poste(), 20)
        # décor : marque que pose la page pour une modification que le serveur n'a pas encore reçue
        self.p.evaluer("(localStorage.setItem('sg3_kv_att:sa_contrats',JSON.stringify({o:'x',u:'essai.admin',t:Date.now(),ver:null})), true)")
        self.rouvrir_sans_session("admin")
        absente = outillage.attendre_que(lambda: "sa_contrats" not in self.p.cles_poste(), bool, 2)  # observation : ne doit pas arriver
        self.assertFalse(absente)


if __name__ == "__main__":
    unittest.main()
