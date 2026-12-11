# -*- coding: utf-8 -*-
"""Ce que fait l'app pour un collaborateur et un chef de projet : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3)
l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Chaque commande proposée aboutit, chaque chiffre affiché est juste pour ce
que le profil reçoit."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import PROJET_FH, STAFF_FH, HEURE_FH, PROJET_CC, DOC_CC

AUJ = datetime.date.today()


def double_clic(p, sel, texte):
    """Vrai double-clic de souris (Chrome : pas d'événement « dblclick » si la ligne a été remplacée entre les deux clics)."""
    r = p.geste("const e=await G.trouve(%s,%s); e.scrollIntoView({block:'center'}); const b=e.getBoundingClientRect(); return [b.left+Math.min(20,b.width/2),b.top+b.height/2];"
                % (json.dumps(sel), json.dumps(texte)))
    for n in (1, 2):
        for t in ("mousePressed", "mouseReleased"):
            p.nav.ws.cmd("Input.dispatchMouseEvent", type=t, x=r[0], y=r[1], button="left", clickCount=n)


def touche(p, key, code):
    for t in ("keyDown", "keyUp"):
        p.nav.ws.cmd("Input.dispatchKeyEvent", type=t, key=key, code=key, windowsVirtualKeyCode=code)


def base_collaborateur():
    """Le collaborateur a 2 h sur la phase « Étude » de 88ESS (10 h prévues) ; une collègue y a 30 h. Une note de frais à lui, une tâche à lui."""
    b = outillage.base_feuille("collab")
    outillage.ajouter(b, "projectphase", {"ID": 9101, "PROJECT_ID": PROJET_FH, "NUMBER": 3, "NAMEFR": "Étude du projet", "TIMEBUDGET": 10})
    outillage.enregistrement(b, "timelog", HEURE_FH)["PHASE_ID"] = 9101
    outillage.ajouter(b, "staff", {"ID": 9503, "INITIALS": "EFC", "ISACTIVE": 1, "PERSON_ID": 9552, "JOININGDATE": "2020-01-01"})
    outillage.inscription(b, 9804, STAFF_ID=9503, TIMEPERIOD=30)
    outillage.ajouter(b, "projectcost", {"ID": 9811, "STAFF_ID": STAFF_FH, "PROJECT_ID": PROJET_FH, "DATEYEAR": AUJ.year, "DATEMONTH": AUJ.month - 1, "DATEDAY": 2,
                                         "QUANTITY": 1, "UNITPRICE": 12, "PROJECTCOSTSTATECODE": 0, "DESCRIPTION": "frais fictif", "CURRENCY": "CHF"})
    outillage.ajouter(b, "projecttask", {"ID": 9821, "PROJECT_ID": PROJET_FH, "STAFF_ID": STAFF_FH, "SUBJECT": "Tâche fictive", "PROJECTTASKSTATECODE": 1})
    return b


class Collaborateur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_collaborateur()).demarrer("collab")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.oublier_les_messages()

    def test_la_page_du_projet_dit_que_ce_sont_ses_heures(self):
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.cliquer("#main tr[data-go]", "88ESS")
        t = self.p.texte("2.00")
        self.assertIn("mes heures", t)
        self.assertNotIn("heures au total", t)
        self.assertNotIn("phase actuelle", t)

    def test_le_tableau_de_bord_ne_compare_pas_ses_heures_au_budget_du_projet(self):
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.cliquer("#main tr[data-go]", "88ESS")
        self.p.cliquer("#main button", "Tableau de bord")
        t = self.p.texte("Étude du projet")
        self.assertIn("Étude du projet", t)
        self.assertIn("Mes heures", t)
        for mot in ("Écart", "hors budget", "en cours"):
            self.assertNotIn(mot, t)

    def test_un_double_clic_ouvre_la_note_de_frais(self):
        self.p.ouvrir_par_le_menu("frais")
        double_clic(self.p, "tr[data-nfid]", "frais fictif")
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>document.querySelector('.dlg'),4000);"))
        self.p.geste("await G.cliquer('.dlg button','Annuler');")

    def test_echap_ferme_la_fenetre_d_une_inscription(self):
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.geste("G.deuxClics(await G.trouve('#main .tlb[data-id=\"%d\"]'));" % HEURE_FH)
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>G.trouver('.dlg','inscription'),5000);"))
        touche(self.p, "Escape", 27)
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>!document.querySelector('.dlg'),3000);"))

    def test_une_tache_du_cockpit_mene_aux_taches_du_projet(self):
        self.p.ouvrir_par_le_menu("nx-home")
        self.p.cliquer("#main .nx-row", "Tâche fictive")
        self.p.geste("if(!await G.attendre(()=>VIEW.id!=='nx-home',5000)) throw new Error('rien ne s’ouvre');")
        self.assertIn("Tâche fictive", self.p.texte("Tâche fictive"))


class ObjectifDeLaSemaine(unittest.TestCase):
    def test_le_cockpit_et_la_feuille_d_heures_ont_le_meme_objectif(self):
        b = outillage.base_feuille("collab")
        # 180 h dues ce mois-ci ; un jour ouvré du mois est férié, hors de la semaine en cours
        lundi = AUJ - datetime.timedelta(days=AUJ.weekday())
        j = datetime.date(AUJ.year, AUJ.month, 1)
        while j.weekday() > 4 or lundi <= j < lundi + datetime.timedelta(days=7):
            j += datetime.timedelta(days=1)
        outillage.ajouter(b, "stafftargettime", dict({"ID": 1, "STAFF_ID": STAFF_FH, "TARGETTIMEYEAR": AUJ.year}, **{"TARGETHOURS%d" % m: 180 for m in range(12)}))
        outillage.ajouter(b, "publicholiday", {"ID": 1, "NAMEFR": "Férié fictif", "TYPECODE": 0, "DATEDAY": j.day, "DATEMONTH": j.month - 1, "DATEYEAR": -1,
                                               "NOFDAYSEASTERSUNDAY": -1, "ISON": 1, "OFFTYPECODE": 0})
        p = outillage.PosteBureau(b).demarrer("collab")
        self.addCleanup(p.arreter)
        p.ouvrir_par_le_menu("h-saisie")
        prevues = p.geste("const k=await G.trouve('#main .sgfh-kp *','Heures prévues'); return k.parentElement.innerText.match(/[\\d’'.]+(?= ?h)/)[0];")
        p.ouvrir_par_le_menu("nx-home")
        self.assertIn("/ %s h" % prevues, p.geste("const k=await G.trouve('#main .nx-kpi','Mon temps cette semaine'); return k.innerText.replace(/\\s+/g,' ');"))


def base_couts(compte):
    """Contrôle des coûts d'une affaire dont le compte fait partie, avec un paiement ; modèle de document fictif."""
    b = outillage.base_controle_des_couts(positions=[{"cfc": "211", "libelle": "Travaux fictifs", "kv": 1000}],
                                          paiements=[{"id": "p1", "numero": 1, "date": "2026-01-10", "montant": 100, "commentaire": "acompte fictif", "lignes": [], "conditions": []}])
    outillage.fiche_liee(b, compte, STAFF_FH, 9551)
    outillage.ajouter(b, "projectmember", {"ID": 9912, "PROJECT_ID": PROJET_CC, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9551, "CONTACT_ID": 9551})
    outillage.ajouter(b, "doctemplategroup", {"ID": 2, "GROUPNAME": "Group.project", "TEMPLATEFOLDERID": "1"})
    for i, t in enumerate(("costControlOverview", "costControlMutationList", "costControlPaymentList")):
        outillage.ajouter(b, "doctemplate", {"ID": 650 + i, "DESCRIPTION": "Modèle fictif", "DOCUMENTTYPEKEY": t, "FILENAME": t + "-fr.dpdoc", "LANGUAGEKEY": "fr",
                                             "ISHIDDEN": 0, "ISLOCKED": 1, "TEMPLATEFOLDERID": "1"})
        b["tables"].setdefault("modeledocument", {})["1/%s-fr.dpdoc" % t] = {"v": {
            "ID": "1/%s-fr.dpdoc" % t, "jeu": "1", "fichier": t + "-fr.dpdoc", "type": t, "langue": "fr", "description": "Modèle fictif",
            "report": {"reportType": t, "reportTitle": "Contrôle des coûts", "rowStyleSet": "Costcontrol", "textStyleSet": "Default", "pageTemplates": [], "sections": []}}}
    outillage.ajouter(b, "costestimatedocument", {"ID": 9761, "PROJECT_ID": PROJET_CC, "VERSION": "Devis fictif", "VERSIONNUMBER": 1, "STATECODE": 1})
    outillage.ajouter(b, "costestimate", {"ID": 9761, "id": 9761, "projetId": PROJET_CC, "positions": [], "reglages": {}, "ouvrages": [], "remarques": []})
    outillage.ajouter(b, "costplanningdocument", {"ID": 9762, "PROJECT_ID": PROJET_CC, "VERSION": "Estimation fictive", "VERSIONNUMBER": 1, "STATECODE": 1})
    outillage.ajouter(b, "costplanning", {"ID": 9762, "id": 9762, "projetId": PROJET_CC, "schema": 2, "elements": [], "quantitesReferentielles": []})
    outillage.ajouter(b, "devisdocument", {"ID": 9763, "PROJECT_ID": PROJET_CC, "USERID": "essai.admin", "BKP": "271", "AWARDINGTEXT": "Plâtrerie fictive",
                                           "VERSION": "Soumission fictive", "VERSIONNUMBER": 1, "STATECODE": 1})
    outillage.ajouter(b, "soumission", {"ID": 9763, "DOCUMENT_ID": 9763, "PROJECT_ID": PROJET_CC, "etape": "B", "unites": {}})
    outillage.ajouter(b, "sgfaisa", {"ID": str(PROJET_CC), "PROJECT_ID": PROJET_CC, "CONCLUSION": "Conclusion fictive"})      # groupe Faisabilité de la page du projet
    b["tables"].setdefault("sgestimdoc", {})["9762/element"] = {"v": {
        "ID": "9762/element", "DOCUMENT_ID": 9762, "PROJECT_ID": PROJET_CC, "genre": "element",
        "doc": {"nom": "Estimation des coûts", "type": "costPlanningDocument", "jeu": "1", "fichier": "fictif.dpdoc",
                "report": {"reportType": "costPlanningDocument", "reportTitle": "Estimation des coûts", "rowStyleSet": "Default", "textStyleSet": "Default",
                           "pageTemplates": [], "sections": []}}}}
    return b


class LecteurDesCouts(unittest.TestCase):
    """Collaborateur : « chantier : lecture »."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_couts("collab")).demarrer("collab")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def ouvrir(self):
        self.p.evaluer("CCV.open=null")                             # décor : liste affichée même si le test précédent a laissé le document ouvert
        self.p.ouvrir_controle_des_couts()
        self.p.geste("if(!await G.attendre(()=>G.trouver('#main button','Contrôles du projet'),15000)) throw new Error('éditeur');")
        self.p.oublier_les_messages()

    def test_imprimer_ouvre_le_document_sans_rien_enregistrer(self):
        self.ouvrir()
        self.p.cliquer("#main button", "Contrôle du coût")
        self.p.cliquer("#main button", "Imprimer")
        self.p.cliquer(".menu div", "Contrôle des coûts (PDF)")
        ouvert = self.p.geste("return !!await G.attendre(()=>G.trouver('.ov','Document PDF'),20000);")
        self.assertEqual(self.p.messages_affiches(), [])
        self.assertTrue(ouvert)
        self.p.geste("await G.cliquer('.ov button','Fermer'); await G.attendre(()=>!document.querySelector('.ov'));")
        t = self.p.adm.get("/api/snapshot?t=cocodoc").json["tables"].get("cocodoc") or {}
        self.assertEqual([k for k, v in t.items() if v.get("v")], [])

    def test_aucune_commande_d_ecriture_n_est_active(self):
        self.ouvrir()
        actifs = self.p.geste("await G.trouve('#main .sgce-bar button','Imprimer'); return [...document.querySelectorAll('#main button')].filter(b=>G.visible(b)&&!b.disabled)"
                              ".map(b=>(b.textContent||b.title).trim());")
        for mot in ("Nouvelle écriture", "Paramètres"):
            self.assertFalse([a for a in actifs if mot in a], actifs)

    def test_un_double_clic_sur_un_paiement_n_ouvre_pas_sa_saisie(self):
        self.ouvrir()
        self.p.liste_des_ecritures("Paiements", "acompte fictif")
        # l'éditeur ignore un double-clic juste après son ouverture : geste refait jusqu'à ce que l'app y réponde (« lecture seule »)
        self.p.geste("await G.insister(()=>G.messages.some(m=>/lecture seule|consultation/i.test(m))||document.querySelector('.dlg'),()=>G.deuxClics(G.trouver('#main td','acompte fictif')));")
        self.assertFalse(self.p.geste("return !!await G.attendre(()=>G.trouver('.dlg'),1500);"))

    def test_devis_documents_ne_propose_pas_de_creer_le_document(self):
        self.p.ouvrir_par_la_recherche("Descriptifs & devis")
        self.p.cliquer("#main td", "Devis fictif")
        self.p.cliquer("#main button", "Documents")
        self.assertTrue(self.p.geste("const b=await G.trouve('#main button','Créer le document'); return b.disabled;"))

    def test_lire_une_soumission_n_ecrit_rien_et_ne_signale_aucune_erreur(self):
        self.p.ouvrir_dans_le_projet("88CCO", "Chantier", "Conditions générales")
        self.p.oublier_les_messages()
        version = lambda: self.p.nas.table(self.p.adm, "devisdocument")["9763"]["s"]
        avant = version()
        self.p.cliquer("#main .sgcgm-tb td", "Plâtrerie fictive")
        self.assertTrue(self.p.geste("return !!await G.trouve('#main *','Lecture seule');"))
        self.assertEqual((self.p.messages_affiches(), version()), ([], avant))

    def test_estimation_creer_le_pdf_reste_permis_a_qui_depose_des_documents(self):
        """« documents : dépôt » : le contenu de l'estimation reste en lecture seule, le PDF du document créé par l'administrateur s'enregistre."""
        self.p.ouvrir_dans_le_projet("88CCO", "Faisabilité", "Calcul des coûts")
        self.p.cliquer("#main td", "Estimation fictive")
        self.p.cliquer("#main button", "Documents")
        etats = self.p.geste("await G.trouve('#main .sgec button','Créer le PDF'); return Object.fromEntries([...document.querySelectorAll('#main .sgec button')]"
                             ".filter(G.visible).map(b=>[b.textContent.replace('▼','').trim(),!b.disabled]));")
        self.assertEqual((etats.get("Créer le PDF"), etats.get("Supprimer")), (True, False), etats)
        self.p.cliquer("#main .sgec button", "Créer le PDF")
        self.assertTrue(self.p.dialogue("Nom du fichier", "OK"), self.p.messages_affiches())
        noms = lambda: [e["v"]["NOM"] for e in self.p.nas.table(self.p.adm, "depotfichier").values() if "Costplanning" in e["v"]["DOSSIER"]]
        self.assertEqual(len(outillage.attendre_que(noms, delai=40)), 1, self.p.messages_affiches())


def contrat(affaire, i, **champs):
    return dict({"id": "c%d-%s" % (i, affaire), "affaire": affaire, "nom": "Client fictif %d" % i, "httc": 1000, "hht": 925, "phases": {}}, **champs)


class ChefDeProjet(unittest.TestCase):
    """Droits d'office ; fonction sans les anciens privilèges des offres et de l'avancement (14,0 et 14,1), comme la fonction ordinaire du bureau."""

    @classmethod
    def setUpClass(cls):
        b = outillage.jeu_de_privileges(outillage.base_feuille("cdp"), "4,17;4,8;1,1;", "cdp")
        racine = "ProjectDocuments/Documents/%d/Documents" % PROJET_FH
        for i, (dos, nom) in enumerate(((racine + "/Général", "Plan fictif.pdf"), (racine + "/Général", "Depose par erreur.pdf"), (racine + "/Général", "Ancien format.dpdoc"),
                                        ("Construction/Costcontrol/%d/1/coco" % PROJET_FH, "Controle.dpdoc"))):
            outillage.ajouter(b, "depotfichier", {"ID": 9901 + i, "PROJECT_ID": PROJET_FH, "DOSSIER": dos, "NOM": nom, "EXT": nom.rsplit(".", 1)[1], "TAILLE": 2048, "SHA256": "%064d" % i})
        cls.p = outillage.PosteBureau(b).demarrer()
        cls.p.nas.deposer_kv(cls.p.adm, "sa_contrats", [
            contrat("88ESS", 1, signe=True, envoye=True), contrat("88ESS", 2, envoye=True),
            contrat("88ESS", 3, _validation={"etat": "a_valider", "par": "essai.cdp", "le": "2026-01-02T10:00", "nouveau": True})])   # le seul qu'il peut supprimer
        cls.p.nas.deposer_kv(cls.p.adm, "sa_factures5", [
            {"id": "f1", "num": "FA99.01_88ESS.AC01", "contrat_id": "c1-88ESS", "statut": "Envoyée", "_ttc": 100, "date": "2026-01-01",
             "_validation": {"etat": "a_valider", "par": "essai.cdp", "le": "2026-01-02T10:00", "nouveau": True}}])
        cls.p.compte("cdp", "cdp")
        cls.p.connecter("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.oublier_les_messages()

    def liste_des_contrats(self):
        """Lignes de la liste des contrats (cadre Facturation) posée dans la page du projet → [texte, corbeille proposée]"""
        return self.p.geste("const l=await G.attendre(()=>{ const f=document.getElementById('fx-frame'), d=f&&f.contentDocument, L=d?[...d.querySelectorAll('#tbody-contrats tr')].filter(G.visible):[]; return L.length&&L; },25000);"
                            " return (l||[]).map(x=>[x.textContent.replace(/\\s+/g,' '),[...x.querySelectorAll('[title^=\"Supprimer définitivement\"]')].some(G.visible)]);")

    def test_offres_d_honoraires_proposees_et_toutes_listees(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Offres d’honoraires")
        self.assertEqual(len(self.liste_des_contrats()), 3)

    def test_avancement_des_prestations_propose(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Avancement des prestations")
        self.assertIn("Avancement", self.p.texte("Avancement"))

    def test_la_corbeille_n_est_pas_proposee_pour_un_contrat_que_le_serveur_garde(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Offres d’honoraires")
        corbeilles = lambda: {next(n for n in "123" if "Client fictif " + n in t): c for t, c in self.liste_des_contrats()}
        attendu = {"1": False, "2": False, "3": True}
        self.assertEqual(outillage.attendre_que(corbeilles, lambda c: c == attendu, 10), attendu)

    def test_une_facture_a_valider_le_dit_dans_la_liste_de_l_affaire(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Honoraires et facturation", "Factures")
        self.p.texte("FA99.01", 25)
        ligne = self.p.geste("return (await G.trouve('#main tr','FA99.01')).innerText;")
        self.assertIn("À valider", ligne)

    def test_un_fichier_depose_par_erreur_se_supprime(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Projet", "Documents")
        self.p.texte("Depose par erreur")
        self.p.geste("await G.droit('#main .nx-row','Depose par erreur'); await G.cliquer('.menu div','Supprimer');")
        self.p.geste("const b=await G.attendre(()=>[...document.querySelectorAll('.dlg button')].reverse().find(x=>G.visible(x)&&/^(Oui|OK|Supprimer)$/.test(x.textContent.trim()))); b.click();")
        restes = lambda: sorted(v["v"]["NOM"] for v in self.p.adm.get("/api/snapshot?t=depotfichier").json["tables"]["depotfichier"].values() if v.get("v"))
        self.assertNotIn("Depose par erreur.pdf", outillage.attendre_que(restes, lambda L: "Depose par erreur.pdf" not in L, 10))
        self.assertIn("Plan fictif.pdf", restes())

    def test_les_fichiers_de_l_ancien_format_ne_sont_pas_listes(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Projet", "Documents")
        t = self.p.texte("Plan fictif")
        self.assertIn("Plan fictif", t)
        self.assertNotIn(".dpdoc", t)


if __name__ == "__main__":
    unittest.main()
