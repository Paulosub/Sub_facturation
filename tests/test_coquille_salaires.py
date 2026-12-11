# -*- coding: utf-8 -*-
"""Couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un
poste du bureau. Décisions de Paulo du 10.12.2026 (spec, « Comments ») : le chef de projet « garde les heures, mais plus le coût de
revient ni la marge. Seul l'administrateur voit les montants liés aux salaires » ; il garde les honoraires, le facturé et l'encaissé
selon ses droits. Chaque écran est lu deux fois : chef de projet en essai de profil (poste de l'administrateur, toutes les données
chargées) et chef de projet connecté. Toutes les données sont fictives."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
MOI, COLLEGUE, PROJET, PROJET2, PHASE = 9701, 9702, 9710, 9711, 9720
TAUX = 137                     # taux interne fictif : 10 h sur chaque projet → coût de revient 1'370 CHF


def base_avec_couts():
    """Deux projets en cours du chef de projet, 10 h de sa collègue sur chacun, taux interne 137 CHF/h."""
    b = outillage.base_avec(
        staffrate=[{"ID": 9770, "STAFF_ID": COLLEGUE, "VALIDFROM": "2020-01-01", "RATE": TAUX}],
        project=[{"ID": PROJET, "NUMBER": "99ESS", "TITLE": "Immeuble fictif", "PROJECTSTATECODE": 2},
                 {"ID": PROJET2, "NUMBER": "99TOP", "TITLE": "Villa fictive", "PROJECTSTATECODE": 2}],
        projectmember=[{"ID": i, "PROJECT_ID": p, "RESPCONTACT_ID": 9751, "TEAMROLECODE": 12} for i, p in ((9780, PROJET), (9781, PROJET2))],
        projectphase=[{"ID": PHASE, "PROJECT_ID": PROJET, "NUMBER": 3, "NAMEFR": "Étude du projet", "TIMEBUDGET": 8}],
        timelog=[{"ID": i, "PROJECT_ID": p, "STAFF_ID": COLLEGUE, "PHASE_ID": ph, "TIMEYEAR": 2026, "TIMEMONTH": 10, "TIMEDAY": 4,
                  "TIMEPERIOD": 10, "TIMEHOUR1": 8, "TIMEMINUTE1": 0, "TIMEHOUR2": 18, "TIMEMINUTE2": 0, "ISCHARGEABLE": 1}
                 for i, p, ph in ((9790, PROJET, PHASE), (9791, PROJET2, None))])
    outillage.fiche_liee(b, "cdp", MOI, 9751)
    return outillage.ajouter(b, "staff", {"ID": COLLEGUE, "INITIALS": "ECL", "ISACTIVE": 1, "PERSON_ID": 9752, "SORTORDER": 2})


# contrats d'honoraires de Facturation : 2'000 CHF HT (coût de revient à 69 %) et 1'000 CHF HT (coût de revient au-delà) ; 500 CHF HT facturés
CONTRATS = [{"id": "c1", "affaire": "99ESS", "projet": "Immeuble fictif", "nom": "Client fictif", "hht": 2000, "httc": 2162, "tva": 8.1,
             "date": "2026-01-15", "phases": {"431a": 100}, "signe": True},
            {"id": "c2", "affaire": "99TOP", "projet": "Villa fictive", "nom": "Client fictif", "hht": 1000, "httc": 1081, "tva": 8.1,
             "date": "2026-01-15", "phases": {"431a": 100}, "signe": True}]
FACTURES = [{"id": "f1", "num": "FA26.01_99ESS.AC01", "contrat_id": "c1", "type": "Acompte 1", "date": "2026-03-01", "ech": "2026-03-31",
             "_ttc": 540.5, "_fttc": 0, "statut": "Payée", "date_paiement": "2026-03-20"}]

# tout ce que l'écran montre : textes et infobulles de la page affichée, fenêtres ouvertes comprises
_JS_LU = ("[document.querySelector('#main'),...document.querySelectorAll('.ov')].filter(Boolean).map(e=>e.innerText+' '+"
          "[...e.querySelectorAll('[title]')].map(x=>x.title).join(' ')).join(' ').replace(/\\s+/g,' ')")


class Poste(unittest.TestCase):
    """Poste connecté en chef de projet (connecte) ou administrateur qui essaie ce profil (essai)."""

    @classmethod
    def setUpClass(cls):
        p = cls.p = outillage.PosteBureau(base_avec_couts()).demarrer()
        p.nas.deposer_kv(p.adm, "sa_contrats", CONTRATS)
        p.nas.deposer_kv(p.adm, "sa_factures5", FACTURES)
        cls.entrer()

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def lu(self, condition):
        """Textes et infobulles de l'écran, une fois la condition (texte attendu) remplie."""
        t = outillage.attendre_que(lambda: self.p.evaluer(_JS_LU), lambda x: condition in x, 15)
        self.assertIn(condition, t)
        return t

    def onglet(self, projet, nom):
        """Recherche ⌘K ▸ le projet (son tableau de bord) ▸ l'onglet."""
        self.p.ouvrir_par_la_recherche(projet)
        self.p.cliquer(".sg-onglets button", nom)


class EcransDuChefDeProjet:
    def test_contrat_heures_et_honoraires_sans_cout_ni_marge(self):
        self.onglet("Immeuble fictif", "Contrat")
        t = self.lu("Honoraires / h")
        for garde in ("Heures contrat", "Heures saisies", "+2.00", "Contrat HT", "2'000"):
            self.assertIn(garde, t)
        for cache in ("Coût de revient", "Marge", "Gain par heure", "Perte par heure", "Comparaison", "1'370", str(TAUX)):
            self.assertNotIn(cache, t)

    def test_factures_facture_sans_part_consommee_par_le_cout(self):
        self.onglet("Immeuble fictif", "Factures")
        t = self.lu("Dernière facture")
        for garde in ("Facturé (TTC)", "541", "Encaissé (TTC)", "Solde à facturer (TTC)", "25 % des honoraires"):
            self.assertIn(garde, t)
        for cache in ("consommé", "Facturation en retard", "oût de revient", "69"):
            self.assertNotIn(cache, t)

    def test_cockpit_phases_hors_budget_sans_alerte_de_cout(self):
        self.p.ouvrir_par_le_menu("nx-home")
        t = self.lu("1 phase hors budget")
        self.assertIn("99ESS · Immeuble fictif", t)
        # 99TOP : coût de revient au-delà des honoraires, rien d'autre à signaler → absent
        a_traiter = t[t.index("À traiter aujourd’hui"):].split("Mes projets en cours")[0]
        self.assertIn("1 phase hors budget", a_traiter)
        for cache in ("99TOP", "rentabilité", "Coût au-delà", "Coût à", "Facturation en retard", "consommé"):
            self.assertNotIn(cache, a_traiter)


class ChefDeProjetEnEssai(EcransDuChefDeProjet, Poste):
    @classmethod
    def entrer(cls):
        cls.p.connecter("admin")
        cls.p.essai("cdp", MOI)


class PropositionsDuCockpitEnEssai(Poste):
    """Proposition ▸ Cockpit · propositions : ouvertes au Concepteur, qui les regarde comme un chef de projet (pendant l'essai, le chapitre
    n'est pas dans le menu : écrans demandés par go(), décor)."""
    @classmethod
    def entrer(cls):
        cls.p.nas.donner_profil(cls.p.adm, C["admin"]["ID"], "concepteur")
        cls.p.connecter("admin")
        cls.p.essai("cdp", MOI)

    def test_phases_hors_budget_sans_alerte_de_rentabilite(self):
        faux = {}
        for n in range(1, 11):
            self.assertEqual(self.p.ouvrir_ecran("nx-ckp-%d" % n), "nx-ckp-%d" % n)
            t = outillage.attendre_que(lambda: self.p.evaluer(_JS_LU), lambda x: "hors budget" in x or "heures du contrat" in x, 6)
            vus = [m for m in ("entabilité", "oût au-delà", "acturation en retard", "oût, facturation") if m in t]
            if vus:
                faux[n] = (vus, t[max(0, t.index(vus[0]) - 60):t.index(vus[0]) + 80])
        self.assertEqual(faux, {}, str(faux))


class ChefDeProjetConnecte(EcransDuChefDeProjet, Poste):
    @classmethod
    def entrer(cls):
        cls.p.compte("cdp", "cdp")
        cls.p.connecter("cdp")


# tous les écrans permis au profil, puis les pages d'un projet, d'un membre et les domaines de l'ancien chapitre Affaires : ce qui, sur
# chacun, montre un montant lié aux salaires (mots, ou les montants fictifs 137 CHF/h et 1'370 CHF). Décor : go() et les listes d'écrans de
# l'app (VIEWS, DOMAINS), pour n'en oublier aucun ; ce qui est vérifié est le texte affiché, lu quand il ne change plus (trois lectures égales).
_JS_BALAYAGE = r"""(async()=>{ const G=window.__geste, vus=[], trouves=[],
    RX=/coûts? de revient|taux internes?|marge bénéf|rentabilité des projets|alerte de rentabilité|\b137\b|1'370/i, lire=()=>__LU__;
  const stable=async()=>{ let t=null, n=0; await G.attendre(()=>{ const u=lire(); n=u===t?n+1:0; t=u; return n>=3; },1500); return t; };
  const ecran=async(v,arg,nom,apres)=>{ try{ go(v,arg); }catch(e){ return; }
    if(!await G.attendre(()=>VIEW&&VIEW.id===v&&document.querySelector('#main').children.length,1000)) return; if(apres) apres(); const t=await stable();
    vus.push(nom||v); const m=RX.exec(t); if(m) trouves.push((nom||v)+' : …'+t.slice(Math.max(0,m.index-50),m.index+60)+'…'); document.querySelectorAll('.ov').forEach(o=>o.remove()); };
  for(const v of Object.keys(VIEWS)) if(!/^fx-/.test(v)&&sgVueOk(v)) await ecran(v,undefined);
  for(const k of ['vue','factu','temps','fact']) await ecran('nx-projet',__P__,'tableau de bord '+k,()=>{ const b=document.querySelector('[data-fn=o_'+k+']'); if(b) b.click(); });
  await ecran('nx-collab','__S__','fiche membre');
  for(const d of DOMAINS){ await ecran('nx-pdom','__P__|'+d,'page du projet '+d);
    if(sgVueOk('aff-mes')) await ecran('aff-mes',{project:__P__},'affaires '+d,()=>{ AM.dom=d; go('aff-mes',{project:__P__}); }); }
  return {vus,trouves}; })()""".replace("__LU__", _JS_LU).replace("__P__", str(PROJET)).replace("__S__", str(COLLEGUE))


class DroitsAuPlusHaut:
    """Profils et accès : tous les droits du chef de projet au plus haut — les montants liés aux salaires restent masqués."""
    def test_aucun_ecran_ne_montre_un_montant_lie_aux_salaires(self):
        r = self.p.evaluer(_JS_BALAYAGE, 600)
        self.assertGreater(len(r["vus"]), 30, r["vus"])
        self.assertIn("fiche membre", r["vus"])
        self.assertEqual(r["trouves"], [])

    def test_planification_du_temps_d_un_projet_reservee_a_l_administrateur(self):
        # coûts horaires par catégorie et par collaborateur prévu, marge : les deux domaines ne sont plus proposés
        # (décor : l'écran « Mes affaires » n'est plus dans le menu ; on le demande par go(), comme un ancien écran repris)
        self.p.evaluer("(AM.dom='Planification RH',go('aff-mes',{project:%d}),true)" % PROJET)
        t = self.lu("Avancement des prestations")
        self.assertNotIn("lanification RH", t)
        self.assertNotIn("Budget temps", t)


class ProfilsEtAcces(Poste):
    """Poste de l'administrateur : pour lui, rien ne change."""
    @classmethod
    def entrer(cls):
        cls.p.connecter("admin")

    def test_l_administrateur_garde_cout_marge_et_alertes(self):
        self.onglet("Immeuble fictif", "Contrat")
        t = self.lu("Coût de revient moyen")
        for garde in ("+630", "1'370", "137CHF/h", "Gain par heure +63CHF/h"):      # 2'000 − 1'370 ; 200 − 137 CHF/h
            self.assertIn(garde, t)
        self.p.cliquer(".sg-onglets button", "Factures")
        self.lu("Facturation en retard (25 % facturé / 69 % consommé)")
        self.p.ouvrir_par_le_menu("nx-home")
        self.assertIn("Projets en alerte de rentabilité", self.lu("Coût au-delà des honoraires"))

    def test_droits_ne_promettent_plus_taux_ni_cout_de_revient(self):
        self.p.ouvrir_par_le_menu("nx-profils")
        t = self.lu("Finances")
        self.assertIn("Coût de revient, marge et taux internes : administrateur seulement", t)
        for faux in ("Avec taux internes et coûts de revient", "Rentabilité de ses projets (sans les taux)"):
            self.assertNotIn(faux, t)


class ChefDeProjetEnEssaiDroitsAuPlusHaut(DroitsAuPlusHaut, Poste):
    @classmethod
    def entrer(cls):
        cls.p.nas.donner_droits(cls.p.adm, "cdp", outillage.DROITS_AU_PLUS_HAUT)
        cls.p.connecter("admin")
        cls.p.essai("cdp", MOI)


# ───────────────────────────── aucun IBAN au collaborateur ─────────────────────────────
IBAN = "CH00 0000 0000 0000 0000 0"


def base_avec_paiement():
    """Contrôle des coûts du projet du collaborateur : un paiement avec la banque de l'entreprise, liste des paiements qui a la colonne
    « Compte d'entreprise » ; l'entreprise a aussi un compte dans l'annuaire."""
    b = outillage.base_controle_des_couts(comptesMO=[], listeColonnes={"paiements": ["numero", "com", "iban"], "comptes": ["e", "cHT"]}, paiements=[
        {"id": "p1", "refNum": 1, "numero": "1", "genre": "horsContrat", "genreTexte": "Paiement", "statut": "enTraitement",
         "datePaiement": "2026-03-01", "commentaire": "acompte fictif", "lignes": [], "conditions": [],
         "banque": {"nom": "Banque fictive", "iban": IBAN}}])
    outillage.ajouter(b, "projectmember", {"ID": 9780, "PROJECT_ID": outillage.PROJET_CC, "RESPCONTACT_ID": 9751, "TEAMROLECODE": 12})
    outillage.ajouter(b, "contactowner", {"ID": 9801, "NAME1": "Entreprise fictive", "TYPECODE": 2})
    dos = "Construction/Costcontrol/%d/%d/coco/documents" % (outillage.PROJET_CC, outillage.DOC_CC)
    for n, (nom, t) in enumerate((("plan fictif.pdf", None), ("facture fictive.pdf", None), ("scan fictif.pdf", "Bons et ordres de paiement"))):
        outillage.ajouter(b, "depotfichier", dict({"ID": dos + "/" + nom, "PROJECT_ID": outillage.PROJET_CC, "DOSSIER": dos, "NOM": nom, "EXT": "pdf",
                                                   "SHA256": "c%063d" % n, "TAILLE": 10, "MODIFIED": "2026-03-01T08:00:00"}, **({"TYPE_DOC": t} if t else {})))
    outillage.ajouter(b, "bankaccount", {"ID": 9802, "CONTACTOWNER_ID": 9801, "NAME": "Banque fictive", "IBAN": IBAN})
    return outillage.fiche_liee(b, "collab", MOI, 9751)


class AucunIbanAuCollaborateur:
    def test_liste_des_paiements_sans_compte_de_l_entreprise(self):
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Paiements", "acompte fictif")
        t = self.lu("acompte fictif")
        self.assertNotIn(IBAN, t)

    def ouvrir_le_controle(self):
        """Contrôle des coûts ouvert pour ce test ; refermé après lui (« ‹ Contrôles du projet »)."""
        self.p.ouvrir_controle_des_couts()
        self.addCleanup(self.p.cliquer, "#main button", "Contrôles du projet")

    def test_comptes_d_entreprise_garde_les_colonnes_choisies(self):
        self.ouvrir_le_controle()                                  # « comptes » : ici, la liste des entreprises, pas des comptes bancaires
        self.p.cliquer("#main button", "Liste des écritures")
        self.p.geste("await G.insister(()=>G.trouver('#main th','Entreprise')&&!G.trouver('#main th','Statut'),()=>{ const b=G.trouver('#main [data-e]','Comptes'); if(b) b.click(); });")
        self.assertIn("Contrats HT", self.lu("Entreprise"))

    def test_fichiers_deposes_sans_les_factures_ni_les_bons(self):
        self.ouvrir_le_controle()
        self.p.cliquer("#main button", "Documents")
        t = self.lu("plan fictif.pdf")
        self.assertNotIn("facture fictive.pdf", t)
        self.assertNotIn("scan fictif.pdf", t)

    def test_fiche_de_l_entreprise_sans_coordonnees_bancaires(self):
        self.p.ouvrir_par_la_recherche("Entreprise fictive")
        self.p.cliquer("#main button", "Fonctions")
        menu = self.p.geste("return (await G.trouve('.menu','Nouvelle adresse')).innerText;")      # le droit « contacts : écriture » est bien là
        self.p.fermer_menu()
        self.assertNotIn("Coordonnées bancaires", menu)
        self.assertNotIn(IBAN, self.lu("Entreprise fictive"))


class PosteDuCollaborateur(Poste):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_avec_paiement()).demarrer()
        cls.p.nas.donner_droits(cls.p.adm, "collab", outillage.DROITS_AU_PLUS_HAUT)          # quels que soient ses droits (décision c)
        cls.entrer()


class CollaborateurEnEssai(AucunIbanAuCollaborateur, PosteDuCollaborateur):
    @classmethod
    def entrer(cls):
        cls.p.connecter("admin")
        cls.p.essai("collab", MOI)


class CollaborateurConnecte(AucunIbanAuCollaborateur, PosteDuCollaborateur):
    @classmethod
    def entrer(cls):
        cls.p.compte("collab", "collab")
        cls.p.connecter("collab")


class SansChantierNiContrats:
    """Collaborateur réglé sur « Chantier : aucun accès » et « Contrats : aucun » : les fichiers de ces dossiers ne sont pas dans la page Documents
    du projet, comme s'il était connecté (le serveur ne les sert pas)."""

    @classmethod
    def setUpClass(cls):
        b = base_avec_paiement()
        racine = "ProjectDocuments/Documents/%d/" % outillage.PROJET_CC
        for n, (dos, nom) in enumerate(((racine + "Documents", "note fictive.pdf"), (racine + "Contracts", "contrat fictif.pdf"))):
            outillage.ajouter(b, "depotfichier", {"ID": dos + "/" + nom, "PROJECT_ID": outillage.PROJET_CC, "DOSSIER": dos, "NOM": nom, "EXT": "pdf",
                                                  "SHA256": "d%063d" % n, "TAILLE": 10, "MODIFIED": "2026-03-01T08:00:00"})
        cls.p = outillage.PosteBureau(b).demarrer()
        cls.p.nas.donner_droits(cls.p.adm, "collab", {"chantier": "aucun", "contrats": "aucun", "documents": "lecture"})
        cls.entrer()

    def test_documents_du_projet(self):
        self.p.ouvrir_dans_le_projet("88CCO", "Projet", "Documents")
        t = self.lu("note fictive.pdf")
        self.assertNotIn("plan fictif.pdf", t)
        self.assertNotIn("contrat fictif.pdf", t)


class SansChantierEnEssai(SansChantierNiContrats, Poste):
    @classmethod
    def entrer(cls):
        cls.p.connecter("admin")
        cls.p.essai("collab", MOI)


class SansChantierConnecte(SansChantierNiContrats, Poste):
    @classmethod
    def entrer(cls):
        cls.p.compte("collab", "collab")
        cls.p.connecter("collab")


if __name__ == "__main__":
    unittest.main()
