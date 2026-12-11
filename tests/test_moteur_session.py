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


class BaseRemplaceePendantQueLAppEstOuverte(unittest.TestCase):
    """Un administrateur remplace la base du bureau par une sauvegarde : le poste, reconnecté sans être rechargé, ne garde pas les
    enregistrements qui n'y sont plus (les modifier les recréerait). Une simple reconnexion, elle, laisse la page telle quelle."""
    AJOUTEE = 9941

    def setUp(self):
        self.p = outillage.PosteBureau(outillage.base_feuille("collab")).demarrer("collab")
        self.addCleanup(self.p.arreter)

    def heures_affichees(self):
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.geste("await G.trouve('#main .tlb[data-id=\"%d\"]','');" % outillage.HEURE_FH)
        return self.p.evaluer("[...document.querySelectorAll('#main .tlb')].map(e=>+e.dataset.id).sort()")

    def se_reconnecter(self):
        self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),12000);"
                     " d.querySelector('input[type=password]').value=%s;"
                     " await G.attendre(()=>[...d.querySelectorAll('button')].some(b=>b.textContent==='OK'&&!b.disabled));"
                     " await G.cliquer('button','OK',d);" % json.dumps(C["collab"]["mdp"]))
        self.assertTrue(outillage.attendre_que(lambda: not self.p.evaluer("!!window.__geste.trouver('.dlg','Ouverture de session')"), delai=10))

    def test_la_page_repart_de_la_base_importee(self):
        copie = self.p.adm.get("/api/export").corps
        v = self.p.nas.table(self.p.adm, "timelog")[str(outillage.HEURE_FH)]["v"]
        r = self.p.nas.commit(self.p.adm, [{"t": "timelog", "id": self.AJOUTEE, "val": dict(v, ID=self.AJOUTEE, TIMEHOUR1=14, TIMEHOUR2=15, TIMEPERIOD=1, DESCRIPTION="après la copie")}])
        self.assertEqual(r.statut, 200, r.texte)
        self.assertTrue(outillage.attendre_que(lambda: self.AJOUTEE in self.heures_affichees(), delai=12))
        r = self.p.adm.post("/api/import?remplacer=1", copie)
        self.assertEqual(r.statut, 200, r.texte)
        self.se_reconnecter()
        self.assertIn("La base du bureau a été remplacée", self.p.geste("const d=await G.trouve('.dlg','remplacée'); return d.innerText;"))
        self.p.evaluer("(window.__avant=1, window.__geste.cliquer('.dlg button','OK'), true)")

        def rechargee():
            try:
                return self.p.evaluer("!window.__avant&&typeof DS!=='undefined'&&!!document.querySelector('#nx-nav [data-go]')")
            except (outillage.ErreurJS, RuntimeError):
                return False
        self.assertTrue(outillage.attendre_que(rechargee, delai=40))
        self.p.nav.poser_gestes()
        self.assertEqual(self.heures_affichees(), [outillage.HEURE_FH])

    def test_reconnexion_simple_sans_rechargement(self):
        r = self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["collab"]["ID"])})
        self.assertEqual(r.statut, 200, r.texte)
        self.p.evaluer("(window.__avant=1)")
        self.se_reconnecter()
        self.assertFalse(outillage.attendre_que(lambda: self.p.evaluer("!window.__avant||!!window.__geste.trouver('.dlg','remplacée')"), delai=4))


# ───────────────────────────── documents ouverts : une saisie sans réponse du serveur n'est pas perdue ─────────────────────────────
DEVIS, ESTIMATION = 9761, 9762
MUTATION = {"id": "m1", "numero": 1, "date": "2026-01-15", "type": "variation", "code": "M2", "genreTexte": "Plus-value",
            "statut": "valide", "ttc": 100, "remarque": "mutation fictive"}


class DocumentOuvert(unittest.TestCase):
    """Poste de l'administrateur, une affaire avec un contrôle des coûts, un devis et une estimation ; gestes et lectures communs."""

    def setUp(self):
        b = outillage.base_controle_des_couts(mutations=[dict(MUTATION)])
        outillage.ajouter(b, "costestimatedocument", {"ID": DEVIS, "PROJECT_ID": outillage.PROJET_CC, "VERSION": "Devis fictif",
                                                      "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costestimate", {"ID": DEVIS, "positions": [], "ouvrages": [], "reglages": {"marge": "10"}, "remarques": []})
        outillage.enregistrement(b, "costestimate", DEVIS).pop("ID")        # comme dans l'app : le contenu d'un devis ne porte pas son numéro
        outillage.ajouter(b, "costplanningdocument", {"ID": ESTIMATION, "PROJECT_ID": outillage.PROJET_CC, "VERSION": "Estimation fictive",
                                                      "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costplanning", {"ID": ESTIMATION, "schema": 2, "id": ESTIMATION, "projetId": outillage.PROJET_CC, "precision": "±20 %",
                                              "elements": [], "quantitesReferentielles": []})
        outillage.ajouter(b, "projectmember", {"ID": 9766, "PROJECT_ID": outillage.PROJET_CC, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9765, "CONTACT_ID": 9765})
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


class DocumentOuvertSansReponseDuServeur(DocumentOuvert):
    """Contrôle des coûts ou devis ouvert, modification faite quand le serveur ne l'accepte pas (session fermée, réseau coupé) : elle reste à
    l'écran, l'app dit qu'elle n'est pas enregistrée, et elle part d'elle-même après la reconnexion ou au retour du réseau."""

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

    def autre_poste(self, table, ident, **champs):
        e = self.p.nas.table(self.p.adm, table)[str(ident)]
        r = self.p.nas.commit(self.p.adm, [{"t": table, "id": ident, "bseq": e["s"], "val": dict(e["v"], **champs)}])
        self.assertEqual(r.statut, 200, r.texte)

    def test_document_modifie_ailleurs_avant_l_envoi_de_la_saisie(self):
        """Les enregistrements ne passent plus, les relevés si : un autre poste enregistre le même contrôle des coûts. La saisie en attente reste à l'écran,
        document fermé puis rouvert compris ; quand elle part, conflit annoncé, la modification de l'autre poste est gardée."""
        self.ouvrir_mutations()
        self.p.nav.couper("*/api/commit*")
        self.supprimer_la_mutation()
        self.annonce(True)
        self.autre_poste("costcontrol", outillage.DOC_CC, mutations=[dict(MUTATION), dict(MUTATION, id="m2", numero=2, remarque="mutation de l'autre poste")])
        version = max(e["s"] for e in self.p.nas.table(self.p.adm, "costcontrol").values())
        outillage.attendre(lambda: self.p.evaluer("DS.seq") >= version, 15)           # décor : la page a relevé la modification de l'autre poste
        self.p.cliquer("#main button", "Contrôles du projet")
        self.p.geste("await G.double('#main td',%s); await G.cliquer('#main button','Liste des écritures'); await G.cliquer('#main button','Mutations');" % json.dumps(outillage.VARIANTE_CC))
        lu = outillage.attendre_que(lambda: self.p.evaluer("document.querySelector('#main .sgce').innerText"), lambda t: "autre poste" in t, 3)      # absence
        self.assertEqual([t for t in ("mutation fictive", "autre poste") if t in lu], [])
        self.p.oublier_les_messages()
        self.p.nav.couper()
        self.assertIn("entre-temps", self.p.message("entre-temps", 15))
        self.annonce(False)
        self.assertEqual(self.mutations(), ["m1", "m2"])
        self.assertIn("mutation de l'autre poste", self.p.texte("mutation de l'autre poste"))          # version à jour affichée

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


class EnTeteDUnDevisSansReseau(DocumentOuvert):
    """Fiche d'en-tête d'un devis général validée pendant une coupure : l'app le dit et rend la fiche avec la saisie ; OK l'enregistre au retour
    du réseau. Même fiche pour modifier, créer et dupliquer."""

    def liste_des_devis(self):
        self.p.ouvrir_dans_le_projet("88CCO", "Chantier", "Devis général")
        self.p.geste("await G.trouve('#main td','Devis fictif');")

    def ecrire_sans_reseau(self, titre):
        """Remarque tapée dans la fiche, réseau coupé, OK ; la fiche est de nouveau là, avec la remarque. Réseau rétabli."""
        self.p.geste("await G.trouve('.dlg',%s); await G.saisir('.dlg textarea','Remarque tapée');" % json.dumps(titre))
        self.reseau(True)
        self.p.geste("await G.cliquer('.dlg button','OK');")
        self.p.message("injoignable")
        rendue = lambda: self.p.evaluer("(d=>d?d.querySelector('textarea').value:'')(window.__geste.trouver('.dlg',%s))" % json.dumps(titre))
        self.assertEqual(outillage.attendre_que(rendue, delai=6), "Remarque tapée")
        self.reseau(False)

    def notes(self):
        return sorted(e["v"].get("NOTE") or "" for e in self.p.nas.table(self.p.adm, "costestimatedocument").values())

    def valider(self, attendu):
        self.p.geste("await G.cliquer('.dlg button','OK');")
        self.assertEqual(outillage.attendre_que(self.notes, lambda n: n == attendu, 10), attendu, self.p.messages_affiches())

    def test_modifier(self):
        self.liste_des_devis()
        self.p.geste("await G.droit('#main td','Devis fictif'); await G.cliquer('.menu div','Modifier l’en-tête');")
        self.ecrire_sans_reseau("Editer le devis général")
        self.valider(["Remarque tapée"])

    def test_dupliquer(self):
        self.liste_des_devis()
        self.p.geste("await G.droit('#main td','Devis fictif'); await G.cliquer('.menu div','Dupliquer');")
        self.ecrire_sans_reseau("Nouveau devis général")
        self.valider(["", "Remarque tapée"])


class ReponsePerdue(DocumentOuvert):
    """Enregistrement reçu et fait par le serveur, réponse perdue en route : ce n'est pas la modification d'un autre poste. Rien n'est perdu,
    aucun conflit n'est annoncé ; un vrai conflit, lui, n'est jamais suivi de « Modifications enregistrées »."""

    def perdre_la_reponse(self, geste):
        """Fait le geste ; la réponse à l'enregistrement qu'il envoie est coupée (réseau : protocole de débogage de Chrome) ; le reste du
        réseau aussi, jusqu'à self.reseau(False)."""
        ws = self.p.nav.ws
        ws.cmd("Fetch.enable", patterns=[{"urlPattern": "*/api/commit", "requestStage": "Response"}])
        vus = lambda: (self.p.nav._pomper(), [e["params"]["requestId"] for e in ws.evenements if e.get("method") == "Fetch.requestPaused"])[1]
        deja = len(vus())
        geste()
        recues = outillage.attendre_que(lambda: vus()[deja:], delai=10)
        self.assertEqual(len(recues), 1)
        self.p.nav.couper("*/api/*")
        ws.cmd("Fetch.failRequest", requestId=recues[0], errorReason="ConnectionReset")
        ws.cmd("Fetch.disable")

    def retablir(self):
        self.p.nav.couper()

    def conflits(self):
        return [m for m in self.p.messages_affiches() if "entre-temps" in m]

    def test_meme_valeur_aucun_conflit(self):
        self.changer_la_marge()
        self.perdre_la_reponse(self.saisir_la_marge)
        self.annonce(True)
        self.assertEqual(self.marge(), "25")
        self.p.oublier_les_messages()
        self.retablir()
        self.annonce(False)
        self.assertEqual((self.marge(), self.conflits()), ("25", []))

    def test_saisie_suivante_gardee(self):
        self.changer_la_marge()
        self.perdre_la_reponse(self.saisir_la_marge)
        self.annonce(True)
        self.p.geste("await G.saisir('#main [data-k=marge]','30');")           # encore hors réseau
        self.retablir()
        self.assertEqual(outillage.attendre_que(self.marge, lambda m: m == "30", 12), "30", self.p.messages_affiches())
        self.annonce(False)
        self.assertEqual(self.p.evaluer("document.querySelector('#main [data-k=marge]').value"), "30")
        self.assertEqual(self.conflits(), [])

    def test_controle_des_couts_aucun_conflit(self):
        self.ouvrir_mutations()
        self.perdre_la_reponse(self.supprimer_la_mutation)
        self.annonce(True)
        self.p.oublier_les_messages()
        self.retablir()
        self.annonce(False)
        self.assertEqual((self.mutations(), self.conflits()), ([], []))

    def test_nouvelle_note_second_ok(self):
        """Fenêtre restée ouverte faute de réponse : le second « OK » l'enregistre et la ferme, sans conflit ni doublon."""
        self.p.ouvrir_dans_le_projet("88CCO", "Suivi du projet", "Notes")
        self.p.cliquer("#main button", "Nouvelle note")
        self.p.geste("const d=await G.trouve('.dlg',''); [...d.querySelectorAll('input.inp:not([type=date]),textarea')].filter(G.visible)"
                     ".forEach(i=>{ i.value='Note fictive'; i.dispatchEvent(new Event('input',{bubbles:true})); });")
        ok = lambda: self.p.geste("await G.cliquer('.dlg button.pri','OK');")
        self.p.evaluer("(DS._polling=true)")                # décor : relevé suspendu, le second « OK » vient avant lui
        self.perdre_la_reponse(ok)
        self.p.message("injoignable")
        self.retablir()
        ok()
        self.assertTrue(outillage.attendre_que(lambda: self.p.evaluer("!document.querySelector('.dlg')"), delai=8), self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])
        self.assertEqual(len([e for e in self.p.nas.table(self.p.adm, "projectnote").values() if e["v"]]), 1)

    def autre_poste(self, table, ident, **champs):
        e = self.p.nas.table(self.p.adm, table)[str(ident)]
        r = self.p.nas.commit(self.p.adm, [{"t": table, "id": ident, "bseq": e["s"], "val": dict(e["v"], **champs)}])
        self.assertEqual(r.statut, 200, r.texte)

    def test_vrai_conflit_pas_annonce_enregistre(self):
        """Saisie gardée pendant la coupure, document modifié entre-temps par un autre poste : conflit annoncé, travail de l'autre gardé."""
        self.changer_la_marge()
        self.reseau(True)
        self.saisir_la_marge()
        self.annonce(True)
        self.autre_poste("costestimate", DEVIS, reglages={"marge": "40"})
        self.reseau(False)
        self.annonce(False)
        self.assertEqual((self.marge(), len(self.conflits())), ("40", 1))
        self.assertEqual([m for m in self.p.messages_affiches() if "Modifications enregistrées" in m], [])

    def test_vrai_conflit_controle_des_couts(self):
        """Même règle pour un document que le relevé relit : la saisie gardée n'est pas remplacée sans un mot par la version de l'autre poste."""
        self.ouvrir_mutations()
        self.reseau(True)
        self.supprimer_la_mutation()
        self.annonce(True)
        self.autre_poste("costcontrol", outillage.DOC_CC, mutations=[dict(MUTATION), dict(MUTATION, id="m2", numero=2, remarque="autre poste")])
        self.reseau(False)
        self.annonce(False)
        self.assertEqual((self.mutations(), len(self.conflits())), (["m1", "m2"], 1))
        self.assertEqual([m for m in self.p.messages_affiches() if "Modifications enregistrées" in m], [])


if __name__ == "__main__":
    unittest.main()
