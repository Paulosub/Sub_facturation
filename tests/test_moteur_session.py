# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, session terminée pendant que l'app est ouverte : couture (1) serveur du NAS par HTTP (copie locale, base
fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS


class PosteDuCollaborateur(unittest.TestCase):

    def setUp(self):
        self.p = outillage.PosteBureau().demarrer("collab")

    def tearDown(self):
        self.p.arreter()

    def fermer_la_session(self):
        """L'administrateur ferme la session du collaborateur (Utilisateurs actifs ▸ Rejeter)."""
        r = self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["collab"]["ID"])})
        self.assertEqual((r.statut, r.json["closed"]), (200, 1), r.texte)

    def session_ouverte(self):
        return self.p.evaluer("fetch('/api/session',{cache:'no-store'}).then(r=>r.status)") == 200


class FenetreDeConnexionDansLApp(PosteDuCollaborateur):

    def test_pas_de_changement_de_mot_de_passe_sans_session(self):
        """Le serveur exige une session pour changer un mot de passe : la fenêtre « Ouverture de session » ne le propose pas."""
        self.fermer_la_session()
        boutons = self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),10000);"
                               " return [...d.querySelectorAll('button')].map(b=>b.textContent.trim()||b.title);")
        self.assertIn("OK", boutons)
        self.assertEqual([b for b in boutons if "Fonctions" in b], [])

    def test_modifier_mon_mot_de_passe_apres_la_fermeture_demande_une_session(self):
        """Bon ancien mot de passe, session fermée entre-temps : la page demande d'ouvrir une session, jamais « Mot de passe erroné »."""
        self.p.cliquer("button.sg-deco", "")
        self.p.cliquer(".menu div", "Modifier mon mot de passe")
        self.p.evaluer("(DS._polling=true)")      # décor : relevé suspendu, la page n'a pas encore vu la fermeture
        self.fermer_la_session()
        self.p.geste("const d=await G.trouve('.dlg','Modifier le mot de passe'), l=[...d.querySelectorAll('input[type=password]')];"
                     " %s.forEach((v,i)=>{ l[i].value=v; }); await G.cliquer('button','OK',d);"
                     % json.dumps([C["collab"]["mdp"], "Pluie-Verte-2026", "Pluie-Verte-2026"]))
        vu = outillage.attendre_que(lambda: self.p.evaluer("[...document.querySelectorAll('.dlg')].map(d=>d.innerText).join(' | ')"),
                                    lambda t: "Ouverture de session" in t or "erroné" in t, 10)
        self.assertNotIn("erroné", vu)
        self.assertIn("Ouverture de session", vu)


class SessionRepriseSurUnAutreAppareil(PosteDuCollaborateur):
    """Compte ouvert sur un autre appareil : la fenêtre de l'app dit la même chose que la page de connexion (le compte, pas un document),
    et un seul bouton reprend la session ici."""

    def test_un_seul_bouton_reprend_la_session(self):
        c = C["collab"]
        r = self.p.nas.client(ip="10.0.0.77").post("/api/login", {"userid": c["USERID"], "password": c["mdp"], "override": True})
        self.assertEqual(r.statut, 200, r.texte)
        self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),10000);"
                     " d.querySelector('input[type=password]').value=%s;"
                     " await G.attendre(()=>[...d.querySelectorAll('button')].some(b=>b.textContent==='OK'&&!b.disabled));"
                     " await G.cliquer('button','OK',d);" % json.dumps(c["mdp"]))
        vu = outillage.attendre_que(lambda: self.p.evaluer("[...document.querySelectorAll('.dlg')].map(d=>d.innerText).join(' | ')"),
                                    lambda t: "autre appareil" in t or "document" in t, 10)
        self.assertIn("Ce compte est déjà ouvert sur un autre appareil", vu)
        self.assertNotIn("document", vu)
        self.p.cliquer(".dlg button", "Reprendre la session ici")
        self.assertTrue(outillage.attendre_que(self.session_ouverte, delai=10))
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("!document.querySelector('.dlg')"), delai=10))


# ───────────────────────────── documents ouverts : une saisie sans réponse du serveur n'est pas perdue ─────────────────────────────
DEVIS, ESTIMATION = 9761, 9762
MUTATION = {"id": "m1", "numero": 1, "date": "2026-01-15", "type": "variation", "code": "M2", "genreTexte": "Plus-value",
            "statut": "valide", "ttc": 100, "remarque": "mutation fictive"}


class DocumentOuvertSansReponseDuServeur(unittest.TestCase):
    """Contrôle des coûts ou devis ouvert, modification faite quand le serveur ne l'accepte pas (session fermée, réseau coupé) : elle reste à
    l'écran, l'app dit qu'elle n'est pas enregistrée, et elle part d'elle-même après la reconnexion ou au retour du réseau."""

    def setUp(self):
        b = outillage.base_controle_des_couts(mutations=[dict(MUTATION)])
        outillage.ajouter(b, "costestimatedocument", {"ID": DEVIS, "PROJECT_ID": outillage.PROJET_CC, "VERSION": "Devis fictif",
                                                      "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costestimate", {"ID": DEVIS, "positions": [], "ouvrages": [], "reglages": {"marge": "10"}, "remarques": []})
        outillage.ajouter(b, "costplanningdocument", {"ID": ESTIMATION, "PROJECT_ID": outillage.PROJET_CC, "VERSION": "Estimation fictive",
                                                      "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costplanning", {"ID": ESTIMATION, "schema": 2, "id": ESTIMATION, "projetId": outillage.PROJET_CC, "precision": "±20 %",
                                              "elements": [], "quantitesReferentielles": []})
        self.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")

    def tearDown(self):
        self.p.arreter()

    # ── le serveur ne répond plus
    def reseau(self, coupe):
        self.p.nav.hors_ligne(coupe)

    def fermer_la_session(self):
        self.p.evaluer("(DS._polling=true)")      # décor : relevé suspendu, la page n'a pas encore vu la fermeture
        r = self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["admin"]["ID"])})
        self.assertEqual(r.statut, 200, r.texte)

    def se_reconnecter(self):
        self.p.evaluer("(DS._polling=false,true)")
        self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),10000);"
                     " d.querySelector('input[type=password]').value=%s;"
                     " await G.attendre(()=>[...d.querySelectorAll('button')].some(b=>b.textContent==='OK'&&!b.disabled));"
                     " await G.cliquer('button','OK',d);" % json.dumps(C["admin"]["mdp"]))

    def serveur(self, table, ident):
        return self.p.nas.table(self.p.adm, table)[str(ident)]["v"]

    def annonce(self, presente):
        """Mention « … non enregistré… » à l'écran."""
        vu = outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('Pas encore enregistré')"), lambda v: v == presente, 12)
        self.assertEqual(vu, presente)

    # ── contrôle des coûts
    def ouvrir_mutations(self):
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Mutations", "mutation fictive")

    def supprimer_la_mutation(self):
        self.p.geste("await G.droit('#main td','mutation fictive'); await G.cliquer('.menu div','Supprimer l’écriture');")
        self.assertTrue(self.p.dialogue("Voulez-vous vraiment supprimer cette écriture", "Supprimer"))

    def mutations(self):
        return [m["id"] for m in self.serveur("costcontrol", outillage.DOC_CC)["mutations"]]

    def test_controle_des_couts_session_fermee(self):
        self.ouvrir_mutations()
        self.fermer_la_session()
        self.supprimer_la_mutation()
        self.annonce(True)
        self.assertFalse(self.p.evaluer("document.querySelector('#main').innerText.includes('mutation fictive')"))
        self.assertEqual(self.mutations(), ["m1"])
        self.se_reconnecter()
        self.assertEqual(outillage.attendre_que(self.mutations, lambda m: not m, 12), [])
        self.annonce(False)

    def test_controle_des_couts_reseau_coupe_document_ferme(self):
        self.ouvrir_mutations()
        self.reseau(True)
        self.supprimer_la_mutation()
        self.annonce(True)
        self.p.cliquer("#main button", "Contrôles du projet")          # document fermé avant le retour du réseau
        self.reseau(False)
        self.assertEqual(outillage.attendre_que(self.mutations, lambda m: not m, 12), [])
        self.annonce(False)

    # ── devis
    def changer_la_marge(self):
        self.p.ouvrir_par_la_recherche("Descriptifs & devis")
        self.p.cliquer("#main td", "Devis fictif")
        self.p.cliquer("#main button", "Paramètres")
        self.p.geste("await G.trouve('#main [data-k=marge]','');")

    def marge(self):
        return self.serveur("costestimate", DEVIS)["reglages"].get("marge")

    def saisir_la_marge(self):
        self.p.geste("await G.saisir('#main [data-k=marge]','25');")

    def test_devis_session_fermee(self):
        self.changer_la_marge()
        self.fermer_la_session()
        self.saisir_la_marge()
        self.annonce(True)
        self.assertEqual(self.p.evaluer("document.querySelector('#main [data-k=marge]').value"), "25")
        self.se_reconnecter()
        self.assertEqual(outillage.attendre_que(self.marge, lambda m: m == "25", 12), "25")
        self.annonce(False)

    def test_devis_reseau_coupe(self):
        self.changer_la_marge()
        self.reseau(True)
        self.saisir_la_marge()
        self.annonce(True)
        self.reseau(False)
        self.assertEqual(outillage.attendre_que(self.marge, lambda m: m == "25", 12), "25")
        self.annonce(False)

    # ── estimation
    def changer_la_precision(self, valeur):
        """Estimation ouverte ▸ Paramètres ▸ Document : marge d'approximation."""
        self.p.cliquer("#main button", "Paramètres")
        self.p.cliquer(".menu div", "Document")
        self.p.geste("const d=await G.attendre(()=>[...document.querySelectorAll('.dlg')].find(x=>G.visible(x)&&[...x.querySelectorAll('input')].some(i=>/^±/.test(i.value))));"
                     " const i=[...d.querySelectorAll('input')].find(x=>/^±/.test(x.value)); i.value=%s; i.dispatchEvent(new Event('input',{bubbles:true}));"
                     " await G.cliquer('button','OK',d);" % json.dumps(valeur))

    def precision(self):
        return self.serveur("costplanning", ESTIMATION).get("precision")

    def test_estimation_session_fermee(self):
        self.p.ouvrir_par_la_recherche("Estimations")
        self.p.cliquer("#main td", "Estimation fictive")
        self.p.geste("await G.trouve('#main button','Paramètres');")
        self.fermer_la_session()
        self.changer_la_precision("±12 %")
        self.annonce(True)
        self.assertIn("±12 %", self.p.evaluer("document.querySelector('#main').innerText"))            # la saisie reste à l'écran
        self.assertEqual(self.precision(), "±20 %")
        self.se_reconnecter()
        self.assertEqual(outillage.attendre_que(self.precision, lambda m: m == "±12 %", 12), "±12 %")
        self.annonce(False)


if __name__ == "__main__":
    unittest.main()
