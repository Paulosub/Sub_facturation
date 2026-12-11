# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, liaison lente et un seul poste : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3)
l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Règle : des gestes faits avant la réponse du serveur s'ajoutent les uns
aux autres, rien n'est perdu ni annulé sans un mot ; « Modifié sur un autre poste » n'est dit que si c'est vrai."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class LiaisonLente(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(cls.base()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.ralentir(0)
        self.p.oublier_les_messages()

    def serveur(self, table, ident):
        return self.p.nas.table(self.p.adm, table)[str(ident)]["v"]

    def conflits(self):
        return [m for m in self.p.messages_affiches() if "entre-temps" in m or "autre poste" in m]


class EcrituresSaisiesALaSuite(LiaisonLente):
    """Contrôle des coûts : chaque provision est validée, puis la fenêtre de la suivante s'ouvre aussitôt, avant la réponse du serveur."""

    @staticmethod
    def base():
        return outillage.fiche_liee(outillage.base_controle_des_couts(positions=[{"cfc": "211", "texte": "Position fictive", "dgTTC": 100000}]),
                                    "admin", 9764, 9765)

    def test_toutes_sont_enregistrees_dans_l_ordre(self):
        self.p.ouvrir_controle_des_couts()
        self.p.geste("await G.trouve('#main button','Contrôles du projet'); await G.trouve('#main button','Nouvelle écriture');")
        self.p.ralentir(700)
        # 0,25 s entre « Valider » et l'écriture suivante : rythme de la main
        self.p.geste("for(let n=1;n<=8;n++){ await G.insister(()=>G.trouver('.dlg button','Valider'),()=>{ const b=G.trouver('#main button','Nouvelle écriture'); b.click();"
                     "   const m=G.trouver('.menu div','Provisions'); if(m) m.click(); });"
                     " const d=G.trouver('.dlg',''); const s=[...d.querySelectorAll('select')].find(x=>[...x.options].some(o=>o.value==='211'));"
                     " s.value='211'; s.dispatchEvent(new Event('change',{bubbles:true}));"
                     " await G.saisir('input[type=number]',String(n*100),d); await G.cliquer('button','Valider',d);"
                     " await G.attendre(()=>!document.querySelector('.dlg')); await new Promise(r=>setTimeout(r,250)); }")
        lire = lambda: [e["ht"] for e in self.serveur("costcontrol", outillage.DOC_CC)["ecritures"]]
        attendu = [100, 200, 300, 400, 500, 600, 700, 800]
        self.assertEqual(outillage.attendre_que(lire, lambda v: v == attendu, 12), attendu)
        self.assertEqual(self.conflits(), [])


class ArreteRouvertAvantLaReponse(LiaisonLente):
    """Contrôle des coûts ▸ Arrêtés de compte : l'arrêté est corrigé puis rouvert aussitôt ; la réponse au premier enregistrement arrive pendant
    que la fenêtre est ouverte. Ce n'est pas un autre poste : la seconde correction est enregistrée elle aussi."""

    @staticmethod
    def base():
        ctr = {"id": "c1", "type": "contrat", "numero": "1", "designation": "Contrat", "date": "2026-01-15", "statut": "definitif", "contactId": None,
               "lot": {"numero": "211", "texte": "Lot fictif"}, "prioritaireSurDevis": True, "saisie": "brut",
               "lignes": [{"cfc": "211", "ouvrage": "", "localisation": "", "refCond": "", "brut": 1000, "net": 1081, "tva": 81}],
               "conditions": [{"niveau": 1, "reference": 0, "kind": 6, "genre": "tva", "libelle": "TVA", "refCond": "", "valeur": 8.1, "appliquee": True}]}
        arr = dict(ctr, id="d1", refNum=1, contratId="c1", numero="7", commentaire="avant", description="avant", statut="etabli",
                   garantie={"genre": "banque", "genreCode": 1, "montant": 100, "debut": "2026-01-15", "fin": "2028-01-14"})
        return outillage.fiche_liee(outillage.base_controle_des_couts(positions=[{"cfc": "211", "texte": "Position fictive"}], contrats=[ctr], arretes=[arr]),
                                    "admin", 9764, 9765)

    def test_les_deux_corrections_sont_enregistrees(self):
        self.p.ouvrir_controle_des_couts()
        self.p.geste("await G.trouve('#main button','Contrôles du projet'); await G.cliquer('#main button','Arrêtés de compte'); await G.trouve('#main td','Banque');")
        self.p.ralentir(900)
        corriger = ("await G.cliquer('#main td','Banque'); await G.cliquer('#main button','Fonctions'); await G.cliquer('.menu div','Éditer l’écriture'); d=await G.attendre(()=>G.trouver('.dlg','Arrêté de compte'));"
                    " t=[...d.querySelectorAll('input,textarea')].filter(x=>x.value==='avant')[0]; t.value=%s; t.dispatchEvent(new Event('input',{bubbles:true}));")
        ok = (" await G.cliquer('button','OK',d); for(let b; (b=await G.attendre(()=>G.trouver('.dlg button','Oui')||!d.isConnected))!==true;) b.click();")
        # décor : la réponse au premier enregistrement est arrivée dans la page (rien ne le montre à l'écran, la fenêtre est ouverte)
        version, recue = ("DS.S.costcontrol['%d']" % outillage.DOC_CC), " if(!await G.attendre(()=>%s>v0)) throw new Error('réponse'); "
        self.p.geste("let d,t; const v0=%s; " % version + corriger % "'description corrigée'" + ok + corriger % "'commentaire corrigé'" + recue % version + ok)
        lire = lambda: sorted(self.serveur("costcontrol", outillage.DOC_CC)["arretes"][0][k] for k in ("description", "commentaire"))
        self.assertEqual(outillage.attendre_que(lire, lambda v: "avant" not in v, 8), ["commentaire corrigé", "description corrigée"], self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])


class SecondeModificationAvantLaReponse(LiaisonLente):
    """Une fiche est modifiée d'un clic, puis ouverte 0,3 s après, avant la réponse du serveur : la fenêtre part de la fiche déjà modifiée ; son
    OK n'annule pas la première modification."""
    TYPE, SERIE, SEANCE, RUBRIQUE, QUESTION = 9801, 9802, 9803, 9804, 9805
    PROJET = outillage.PROJET_FH

    @classmethod
    def base(cls):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "projectmeetingtype", {"ID": cls.TYPE, "PROJECT_ID": cls.PROJET, "SORTORDER": 0, "NAMEFR": "PV MO"})
        outillage.ajouter(b, "meetingsequence", {"ID": cls.SERIE, "PROJECT_ID": cls.PROJET, "PROJECTMEETINGTYPE_ID": cls.TYPE, "NUMBER": "31", "SUBJECT": "Avant-projet"})
        outillage.ajouter(b, "meeting", {"ID": cls.SEANCE, "MEETINGSEQUENCE_ID": cls.SERIE, "MEETINGNUMBER": "1", "MEETINGDATE": "2026-11-02", "ISDRAFT": 1})
        outillage.ajouter(b, "meetingitem",
                          {"ID": cls.RUBRIQUE, "MEETING_ID": cls.SEANCE, "STRUCTURINGLEVEL": 0, "ITEMCATEGORYCODE": 0, "NUMBER": "1", "SORTORDER": 0, "TITLE": "Rubrique fictive"},
                          {"ID": cls.QUESTION, "MEETING_ID": cls.SEANCE, "STRUCTURINGLEVEL": 1, "ITEMCATEGORYCODE": 4, "NUMBER": "1.1", "SORTORDER": 1,
                           "TITLE": "Question fictive", "ISDONE": 0})
        return b

    def ouvrir_le_proces_verbal(self):
        """Mes projets ▸ l'affaire ▸ Projet ▸ PV MO ▸ Ouvrir (il reste ouvert d'un test à l'autre)."""
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.ouvrir_dans_le_projet("88ESS", "Projet", "PV MO")
        self.p.geste("const r=await G.attendre(()=>G.trouver('#main td','Question fictive')||G.trouver('#main button','Ouvrir')); if(r.tagName==='BUTTON') r.click();"
                     " await G.trouve('#main td','Question fictive');")

    def test_question_reglee_puis_reponse_ecrite(self):
        self.ouvrir_le_proces_verbal()
        self.p.ralentir(900)
        self.p.geste("await G.cliquer('#main button[data-a=regle]',''); await new Promise(r=>setTimeout(r,300)); await G.cliquer('#main td','Question fictive');"
                     " const d=await G.trouve('.dlg','Modifier le point'); await G.saisir('[data-k=x]','Réponse fictive',d); await G.cliquer('button','OK',d);")
        lire = lambda: [self.serveur("meetingitem", self.QUESTION).get(k) for k in ("ISDONE", "TEXT")]
        self.assertEqual(outillage.attendre_que(lire, lambda v: v[1], 10), [1, "Réponse fictive"], self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])

    def test_modification_pas_arrivee_la_fiche_reste_celle_du_serveur(self):
        """Garde : réseau coupé, la question n'est pas réglée ; la fenêtre ouverte ensuite la montre telle qu'elle est sur le serveur."""
        self.ouvrir_le_proces_verbal()
        avant = self.serveur("meetingitem", self.QUESTION)["ISDONE"]
        self.p.nav.hors_ligne(True)
        try:
            self.p.cliquer("#main button[data-a=regle]", "")
            self.assertIn("injoignable", self.p.message("injoignable"))
            coche = self.p.geste("await G.cliquer('#main td','Question fictive'); const d=await G.trouve('.dlg','Modifier le point'); const c=d.querySelector('[data-k=f]').checked;"
                                 " await G.cliquer('button','Annuler',d); return c;")
        finally:
            self.p.nav.hors_ligne(False)
        self.assertEqual((coche, self.serveur("meetingitem", self.QUESTION)["ISDONE"]), (bool(avant), avant))

    def test_heure_approuvee_puis_ouverte(self):
        """Une inscription approuvée s'ouvre en lecture seule, dès le clic sur « Approuver » : aucun OK ne peut la remettre à « Saisi »."""
        # décor : le contrôle de l'affaire demandé directement (menu : sous les tuiles de l'analyse des heures)
        self.p.ouvrir_ecran("nx-ah", "%d|ctlh" % self.PROJET)
        self.p.geste("await G.trouve('#main button[data-fn=ap1]','');")
        self.p.ralentir(900)
        ouverte = self.p.geste("await G.cliquer('#main button[data-fn=ap1]',''); await new Promise(r=>setTimeout(r,300)); await G.double('#main tr[data-id] td','inscription fictive');"
                               " const d=await G.trouve('.dlg',''), c=[...d.querySelectorAll('input')].find(x=>x.value==='inscription fictive');"
                               " const r=[!!c,c&&c.disabled,d.innerText.includes('Approuvé')]; await G.cliquer('button','Fermer',d); return r;")
        self.assertEqual(ouverte, [True, True, True])
        etat = lambda: self.serveur("timelog", outillage.HEURE_FH)["TIMELOGSTATECODE"]
        self.assertEqual(outillage.attendre_que(etat, lambda v: v == 3, 8), 3)
        self.assertEqual(self.conflits(), [])


class OptionsDUneEstimationALaSuite(LiaisonLente):
    """Estimation ouverte ▸ Éléments ▸ Affichage : trois options cochées l'une après l'autre, avant la réponse du serveur."""
    ESTIMATION = 9762
    OPTIONS = ("remarques", "notesInternes", "execution")

    @classmethod
    def base(cls):
        b = outillage.base_controle_des_couts()
        outillage.ajouter(b, "costplanningdocument", {"ID": cls.ESTIMATION, "PROJECT_ID": outillage.PROJET_CC, "VERSION": "Estimation fictive", "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costplanning", {"ID": cls.ESTIMATION, "schema": 2, "id": cls.ESTIMATION, "projetId": outillage.PROJET_CC, "elements": [], "quantitesReferentielles": []})
        return outillage.fiche_liee(b, "admin", 9764, 9765)

    def test_les_trois_sont_enregistrees_sans_faux_conflit(self):
        self.p.ouvrir_par_la_recherche("Estimations")
        self.p.cliquer("#main td", "Estimation fictive")
        self.p.geste("await G.cliquer('#main .sg-onglets button','Éléments'); await G.trouve('#main button','Affichage');")
        self.p.ralentir(900)
        self.p.geste("for(const t of ['Afficher les remarques','Afficher les notes internes','Afficher le type d’exécution']){"
                     " await G.insister(()=>G.trouver('.menu div',t),()=>{ const b=G.trouver('#main button','Affichage'); if(b) b.click(); });"
                     " G.trouver('.menu div',t).click(); await new Promise(r=>setTimeout(r,500)); }")
        lire = lambda: [o for o in self.OPTIONS if (self.serveur("costplanning", self.ESTIMATION).get("affichage") or {}).get(o)]
        self.assertEqual(outillage.attendre_que(lire, lambda v: len(v) == 3, 10), list(self.OPTIONS), self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])


class PdfValidePuisCommente(LiaisonLente):
    """Devis ▸ Documents ▸ Fichiers PDF : un PDF est validé, puis commenté avant la réponse du serveur. Un seul poste : les deux sont enregistrés."""
    DEVIS = 9761
    DOSSIER = "Construction/Costestimate/%d/%d/documents/archive" % (outillage.PROJET_CC, DEVIS)

    @classmethod
    def base(cls):
        b = outillage.base_controle_des_couts()
        outillage.ajouter(b, "costestimatedocument", {"ID": cls.DEVIS, "PROJECT_ID": outillage.PROJET_CC, "VERSION": "Devis fictif", "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costestimate", {"ID": cls.DEVIS, "positions": [], "ouvrages": [], "reglages": {}, "remarques": []})
        outillage.enregistrement(b, "costestimate", cls.DEVIS).pop("ID")
        outillage.ajouter(b, "depotfichier", {"ID": cls.DOSSIER + "/Essai.pdf", "PROJECT_ID": outillage.PROJET_CC, "DOSSIER": cls.DOSSIER, "NOM": "Essai.pdf", "EXT": "pdf",
                                              "TAILLE": 2048, "SHA256": "0" * 64, "GENRE_DOC": "devis"})
        return outillage.fiche_liee(b, "admin", 9764, 9765)

    def test_les_deux_sont_enregistres(self):
        self.p.ouvrir_par_la_recherche("Descriptifs & devis")
        self.p.cliquer("#main td", "Devis fictif")
        self.p.cliquer("#main .sg-onglets button, #main button", "Documents")
        self.p.geste("await G.trouve('#main td','Essai.pdf');")
        self.p.ralentir(900)
        self.p.geste("await G.cliquer('#main .sgpdf-act','Valider'); await G.cliquer('.menu div','Valider'); await new Promise(r=>setTimeout(r,200));"
                     " await G.droit('#main td','Essai.pdf'); await G.cliquer('.menu div','Modifier le commentaire'); const d=await G.trouve('.dlg','Commentaire du PDF');"
                     " await G.saisir('textarea','Remarque fictive',d); await G.cliquer('button','OK',d);")
        lire = lambda: [self.serveur("depotfichier", self.DOSSIER + "/Essai.pdf").get(k) for k in ("ETAT_PDF", "COMMENTAIRE")]
        self.assertEqual(outillage.attendre_que(lire, all, 8), ["valide", "Remarque fictive"], self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])


class SaisiePendantUnEnvoiDontLaReponseSePerd(LiaisonLente):
    """Écrans qui enregistrent d'eux-mêmes : une première valeur part, le serveur la reçoit ; une seconde est tapée avant que sa réponse se perde.
    Un seul poste : la seconde est enregistrée elle aussi, sans annoncer un « autre poste »."""
    PROJET = outillage.PROJET_FH
    CONTRAT = "%d:ce1" % outillage.PROJET_FH

    @classmethod
    def base(cls):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "sgcontratent", {"ID": cls.CONTRAT, "PROJECT_ID": cls.PROJET, "N": 1, "CFC": "271", "LOT": "Plâtrerie fictive", "CONTACT_ID": None,
                                              "ETAT": "brouillon", "DATE": "2026-11-02", "GENRE": "Prix unitaires", "POSITIONS": [], "CONDITIONS": [], "HT": 0, "TVA": 8.1,
                                              "REMARQUE": "avant", "AVENANTS": [], "TEXTE": []})
        outillage.ajouter(b, "sgfaisa", {"ID": str(cls.PROJET), "PROJECT_ID": cls.PROJET, "PARCELLE": {}, "SOURCES": [], "CONCLUSION": "", "CONTRAINTES": [
            {"ID": i, "THEME": "zone", "TITRE": "Contrainte fictive " + i, "REGLE": "", "REPONSE": r, "STATUT": "a_traiter"} for i, r in (("c1", "Un"), ("c2", "Deux"))]})
        return b

    def tearDown(self):
        self.p.evaluer("(DS._polling=false,true)")

    def saisir_pendant_l_envoi(self, premiere, seconde):
        """Décor : la réponse du prochain enregistrement se perd une fois la seconde saisie faite (frontière du réseau) ; puis les deux saisies."""
        self.p.evaluer("(()=>{ DS._polling=true; const f=window.__fetch0||(window.__fetch0=window.fetch); let une=true; window.__recu=window.__suite=false;"
                       " window.fetch=(u,o)=>une&&/api\\/commit/.test(String(u))?(une=false,f(u,o).then(async()=>{ window.__recu=true;"
                       " await window.__geste.attendre(()=>window.__suite,10000); throw new TypeError('Failed to fetch'); })):f(u,o); return true; })()")
        self.p.geste("%s if(!await G.attendre(()=>window.__recu)) throw new Error('envoi'); %s window.__suite=true;" % (premiere, seconde))
        self.assertIn("injoignable", self.p.message("injoignable"))
        self.p.evaluer("(DS._polling=false,true)")

    def test_remarque_d_un_contrat_d_entreprise(self):
        champ = "#main [data-f=REMARQUE]"
        self.p.ouvrir_dans_le_projet("88ESS", "Chantier", "Contrats d’entreprise")
        self.p.geste("await G.insister(()=>[...document.querySelectorAll('%s')].find(G.visible),()=>{ const t=G.trouver('#main tr[data-id] td','Plâtrerie'); if(t) t.click(); });" % champ)
        self.saisir_pendant_l_envoi("await G.saisir('%s','première');" % champ, "await G.saisir('%s','première et seconde');" % champ)
        lire = lambda: self.serveur("sgcontratent", self.CONTRAT)["REMARQUE"]
        self.assertEqual(outillage.attendre_que(lire, lambda v: v == "première et seconde", 15), "première et seconde", self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])

    def test_deux_reponses_de_parcelle_et_reglements(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Faisabilité", "Parcelle & règlements")
        self.saisir_pendant_l_envoi("await G.saisir('#main textarea[data-cid=c1]','Alpha');", "await G.saisir('#main textarea[data-cid=c2]','Beta');")
        lire = lambda: [c["REPONSE"] for c in self.serveur("sgfaisa", self.PROJET)["CONTRAINTES"]]
        self.assertEqual(outillage.attendre_que(lire, lambda v: v == ["Alpha", "Beta"], 15), ["Alpha", "Beta"], self.p.messages_affiches())
        self.assertEqual(self.conflits(), [])


class ReponsePerduePuisSecondClic(LiaisonLente):
    """Fenêtre de création : le serveur a enregistré, sa réponse se perd, l'app dit « injoignable » et la fenêtre reste ; le second clic n'en crée pas un autre."""
    DEVIS = 9761
    PROJET = outillage.PROJET_FH

    @classmethod
    def base(cls):
        b = outillage.base_feuille("admin")
        outillage.ajouter(b, "costestimatedocument", {"ID": cls.DEVIS, "PROJECT_ID": cls.PROJET, "VERSION": "Devis fictif", "VERSIONNUMBER": 1, "STATECODE": 1})
        outillage.ajouter(b, "costestimate", {"ID": cls.DEVIS, "positions": [{"cfc": "271", "texte": "Position fictive", "parts": []}], "ouvrages": [], "reglages": {}, "remarques": []})
        outillage.enregistrement(b, "costestimate", cls.DEVIS).pop("ID")
        outillage.ajouter(b, "taskgroup", {"ID": 9781, "NAMEFR": "Groupe fictif", "SORTORDER": 1})
        outillage.ajouter(b, "task", {"ID": 9782, "TASKGROUP_ID": 9781, "NAMEFR": "Tâche type un", "SORTORDER": 1},
                          {"ID": 9783, "TASKGROUP_ID": 9781, "NAMEFR": "Tâche type deux", "SORTORDER": 2})
        return b

    def valeurs(self, table, champ):
        return sorted(e["v"][champ] for e in self.p.nas.table(self.p.adm, table).values())

    def creer_un_devis(self, nom, geste):
        """Page du projet ▸ Devis général ▸ « geste » ouvre la fiche, nommée « nom » et validée deux fois → versions enregistrées, sans celle du départ."""
        self.p.ouvrir_dans_le_projet("88ESS", "Chantier", "Devis général")
        self.p.geste("await G.trouve('#main td','Devis fictif'); %s const d=await G.trouve('.dlg','N° de version'); await G.saisir('input[maxlength=\"64\"]','%s',d);" % (geste, nom))
        self.assertEqual(self.p.valider_deux_fois("N° de version", "OK"), [])
        # absence : fenêtre d'observation de 2 s, arrêtée dès qu'un second devis arrive
        return outillage.attendre_que(lambda: [v for v in self.valeurs("costestimatedocument", "VERSION") if v == nom], lambda L: len(L) > 1, 2)

    def test_nouveau_devis_general(self):
        self.assertEqual(self.creer_un_devis("Variante neuve", "await G.cliquer('#main button','Nouveau devis');"), ["Variante neuve"])

    def test_devis_general_duplique(self):
        geste = "await G.droit('#main td','Devis fictif'); await G.cliquer('.menu div','Dupliquer…');"
        self.assertEqual(self.creer_un_devis("Variante copiée", geste), ["Variante copiée"])

    def test_taches(self):
        ouvrir = "await G.cliquer('#main button','Nouvelle tâche'); const d=await G.trouve('.dlg','Sélection des tâches');"
        self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
        self.p.geste(ouvrir + " await G.cliquer('button','Nouveau',d); const t=await G.trouve('.dlg','Concerne'); await G.saisir('input[maxlength=\"255\"]','Tâche fictive',t);"
                     " const s=[...t.querySelectorAll('select')].find(x=>[...x.options].some(o=>o.text==='En traitement')); s.value='1'; s.dispatchEvent(new Event('change',{bubbles:true}));")
        self.assertEqual(self.p.valider_deux_fois("Concerne", "OK"), [])
        self.assertEqual(self.valeurs("projecttask", "SUBJECT"), ["Tâche fictive"])
        self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
        self.p.geste(ouvrir + " await G.cliquer('td','Groupe fictif',d); await G.cliquer('td','Tâche type un',d); const x=await G.trouve('td','Tâche type deux',d);"
                     " x.dispatchEvent(new MouseEvent('click',{bubbles:true,metaKey:true}));")
        self.assertEqual(self.p.valider_deux_fois("Sélection des tâches", "OK"), [])
        self.assertEqual(self.valeurs("projecttask", "SUBJECT"), ["Tâche fictive", "Tâche type deux", "Tâche type un"])


if __name__ == "__main__":
    unittest.main()
