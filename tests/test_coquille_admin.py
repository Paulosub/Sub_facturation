# -*- coding: utf-8 -*-
"""Écrans de l'administrateur : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre
(poste du bureau, ou base locale ouverte seule). Données & sauvegarde, heures dues, bouclement annuel, liens contrat ↔ projet, code d'accès."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

AN = datetime.date.today().year
AFF = "document.querySelector('#main').innerText"


class DonneesEtSauvegardeBureau(unittest.TestCase):
    """Configuration ▸ Données & sauvegarde sur la base du bureau : l'écran dit ce que le serveur a vraiment fait."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer("admin")
        cls.dossier = os.path.join(cls.p.nas.dossier, "sauvegardes")

    @classmethod
    def tearDownClass(cls):
        os.chmod(cls.dossier, 0o755)
        cls.p.arreter()

    def setUp(self):
        os.chmod(self.dossier, 0o755)
        self.p.ouvrir_par_le_menu("nx-data")
        self.p.oublier_les_messages()

    def test_0_derniere_copie_horaire_affichee(self):
        self.assertRegex(self.p.texte("Dernière copie horaire"), r"Dernière copie horaire : \d\d\.\d\d\.\d{4} à \d\d:\d\d")

    def test_1_dossier_impossible_a_ecrire_l_echec_est_affiche(self):
        self.assertNotIn("instant", self.p.texte("Version"))         # rien n'a encore été sauvegardé d'ici
        os.chmod(self.dossier, 0o555)
        self.p.cliquer("#main button", "Sauvegarder maintenant")
        self.assertIn("impossible", self.p.message("impossible", 15))
        t = self.p.texte("Dernier incident")
        self.assertIn("Dernier incident", t)
        self.assertNotIn("instant", t)
        self.assertNotIn("À jour", t)

    def test_2_sauvegarder_maintenant_cree_une_copie_sur_le_serveur(self):
        self.p.cliquer("#main button", "Sauvegarder maintenant")
        copies = outillage.attendre_que(lambda: [f for f in os.listdir(self.dossier) if f.startswith("avant_manuelle")], bool, 15)
        self.assertEqual(len(copies), 1)
        self.assertIn(copies[0], self.p.texte(copies[0]))            # nommée à l'écran

    def test_3_les_textes_parlent_de_la_base_du_bureau(self):
        t = self.p.texte("Version")
        self.assertNotIn("dans ce navigateur", t)
        self.assertNotIn("base de ce navigateur", t)
        self.assertNotIn("Mac Studio", t)
        self.assertIn("tous les postes", t)
        self.assertNotIn("locale", self.p.evaluer("document.querySelector('#nx-who .nx-av').title"))


class ImporterDansLaBaseDuBureau(unittest.TestCase):
    """Configuration ▸ Données & sauvegarde ▸ Importer, sur la base du bureau : la question dit ce que deviennent les contrats et les factures ; ceux du
    bureau ne sont remplacés que si on le demande."""

    def setUp(self):
        self.p = outillage.PosteBureau(outillage.base_avec(project=[{"ID": 1, "NUMBER": "99ESS"}])).demarrer("admin")
        self.addCleanup(self.p.arreter)
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [{"id": "C1", "affaire": "99ESS"}])
        fichier = self.p.adm.get("/api/export").corps                                               # sauvegarde complète, avec le contrat C1
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [{"id": "C2", "affaire": "99ESS"}])        # fait depuis
        self.p.oublier_les_messages()
        self.p.choisir_une_base("base_bureau.json.gz", fichier)
        self.assertIn("Facturation", self.p.geste("const d=await G.trouve('.dlg','base_bureau.json.gz'); return d.innerText;"))

    def contrats_apres(self):
        self.p.nas.mot_de_passe(outillage.COMPTE_VERIF["USERID"], outillage.COMPTE_VERIF["mdp"])    # l'import ferme toutes les sessions
        adm = self.p.nas.connecter(outillage.COMPTE_VERIF["USERID"], outillage.COMPTE_VERIF["mdp"])
        return [c["id"] for c in json.loads(self.p.nas.kv(adm, "sa_contrats")["v"])]

    def test_contrats_du_bureau_gardes_et_c_est_dit(self):
        self.assertTrue(self.p.dialogue("base_bureau.json.gz", "Remplacer"))
        self.assertRegex(self.p.message("importés", 20), r"contrats.*gardés")
        self.assertEqual(self.contrats_apres(), ["C2"])

    def test_contrats_du_fichier_repris_sur_demande(self):
        self.p.geste("const d=await G.trouve('.dlg','base_bureau.json.gz'); const c=await G.attendre(()=>d.querySelector('input[type=checkbox]')); c.click();")
        self.assertTrue(self.p.dialogue("base_bureau.json.gz", "Remplacer"))
        self.assertRegex(self.p.message("importés", 20), r"contrats.*repris")
        self.assertEqual(self.contrats_apres(), ["C1"])


def base_rh(*staffs):
    """Heures dues générales du bureau (8,5 h par jour ouvré, en gros : 180 h par mois) pour l'année passée et celle-ci."""
    b = outillage.base_fictive()
    outillage.ajouter(b, "targettime", *[dict({"ID": 100 + i, "TARGETTIMEYEAR": a}, **{"TARGETHOURS%d" % m: 180 for m in range(12)})
                                         for i, a in enumerate((AN - 1, AN))])
    for i, s in enumerate(staffs):
        outillage.ajouter(b, "contactowner", {"ID": 9600 + i, "TYPECODE": 1, "NAME1": s["nom"], "NAME2": "Essai"})
        outillage.ajouter(b, "contact", {"ID": 9620 + i, "CONTACTOWNER_ID": 9600 + i})
        outillage.ajouter(b, "staff", dict({"ID": 9640 + i, "INITIALS": s["nom"][:3].upper(), "ISACTIVE": 1, "SORTORDER": i, "PERSON_ID": 9620 + i}, **s["fiche"]))
    return b


class Bouclement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_rh({"nom": "Ancienne", "fiche": {"JOININGDATE": "%d-01-01" % (AN - 5)}},
                                              {"nom": "Nouvelle", "fiche": {"JOININGDATE": "%d-12-31" % AN}})).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def bouclement(self, annee):
        self.p.ouvrir_par_le_menu("nx-bouclement")
        self.p.geste("await G.trouve('#main .sg-nch button, #main button, #main [data-fn=an]',%s);" % json.dumps(str(annee)))
        self.p.geste("const e=[...document.querySelectorAll('#main [data-fn=\"an\"]')].find(x=>x.dataset.arg===%s); if(e) e.click();" % json.dumps(str(annee)))
        return self.p.texte("Heures supplémentaires et vacances — %d" % annee)

    def test_une_personne_engagee_l_annee_suivante_n_est_pas_bouclee(self):
        t = self.bouclement(AN - 1)
        self.assertIn("Ancienne", t)
        self.assertNotIn("Nouvelle", t)

    def test_la_date_de_validation_est_celle_du_bureau_pas_l_heure_universelle(self):
        # décor : horloge de la page juste après minuit (heure du Mac), au 11 décembre
        self.p.evaluer("(()=>{ const D=window.__D0||(window.__D0=Date), t0=new D(%d,11,11,0,30).getTime()-D.now(); window.Date=class extends D{ constructor(...a){"
                       " if(a.length) super(...a); else super(D.now()+t0); } static now(){ return D.now()+t0; } }; return true; })()" % AN)
        self.bouclement(AN - 1)
        self.p.cliquer("#bcl-t button", "Valider")
        self.assertIn("essai.admin 11.12.%d" % AN, self.p.texte("essai.admin 1"))


class BouclementDejaTransfere(unittest.TestCase):
    """Année passée : 1'200 h dues, 1'250 h saisies dont 100 h de vacances, droit aux vacances 212,5 h → 50 h sup., 112,5 h de vacances restantes.
    Transfert (heures sup. compensées en vacances) : 112,5 + 50 + 212,5 de droit annuel (5 semaines) = 375 h pour l'année en cours."""

    def test_revalider_puis_retransferer_sans_changement_ne_perd_rien(self):
        y = AN - 1
        b = base_rh({"nom": "Ancienne", "fiche": {"JOININGDATE": "%d-01-01" % (AN - 5), "HOLIDAYS": 212.5, "HOLIDAYBALANCE": 212.5, "HOLIDAYBALANCEYEAR": y}})
        outillage.ajouter(b, "stafftargettime", dict({"ID": 1, "STAFF_ID": 9640, "TARGETTIMEYEAR": y, "TARGETTIMEREDUCTION": 0}, **{"TARGETHOURS%d" % m: 100 for m in range(12)}))
        outillage.ajouter(b, "timelog", *[{"ID": 1 + i, "STAFF_ID": 9640, "PROJECT_ID": None, "TIMEYEAR": y, "TIMEMONTH": 2 + i, "TIMEDAY": 3, "TIMEPERIOD": h, "ISHOLIDAY": v,
                                           "TIMEHOUR1": 8, "TIMEMINUTE1": 0, "TIMELOGSTATECODE": 3} for i, (h, v) in enumerate(((1150, 0), (100, 1)))])
        p = outillage.PosteBureau(b).demarrer("admin")
        self.addCleanup(p.arreter)
        solde = lambda: [p.nas.table(p.adm, "staff")["9640"]["v"].get(k) for k in ("HOLIDAYBALANCE", "HOLIDAYBALANCEYEAR")]
        bouclement = lambda: p.nas.table(p.adm, "sgbouclement").get("%d:9640" % y) or {"s": 0, "v": {}}
        p.ouvrir_par_le_menu("nx-bouclement")
        p.cliquer("#main button", str(y))
        p.texte("Heures supplémentaires et vacances — %d" % y)
        for _ in range(2):
            p.oublier_les_messages()
            avant = bouclement()["s"]
            p.cliquer("#main button", "Tout valider")
            self.assertTrue(p.dialogue("de tous les collaborateurs", "Confirmer"))
            self.assertEqual(outillage.attendre_que(bouclement, lambda e: e["s"] != avant, 8)["v"].get("VAC"), 112.5)
            p.cliquer("#main button", "Transférer sur")
            self.assertTrue(p.dialogue("VALIDÉS", "Confirmer"))
            self.assertIn("transféré(s)", p.message("transféré(s)"))
            self.assertEqual(solde(), [375, AN])
            t = p.texte("transféré")
            self.assertIn("112.50", t)
            self.assertNotIn("modifié", t)


class HeuresDuesDeuxPostes(unittest.TestCase):
    """Deux postes administrateur ouverts au même moment : les heures dues de l'année suivante ne sont créées qu'une fois."""

    def test_un_seul_enregistrement_par_collaborateur_et_par_annee(self):
        b = base_rh({"nom": "Ancienne", "fiche": {"JOININGDATE": "%d-01-01" % (AN - 5)}})
        outillage.ajouter(b, "stafftargettime", dict({"ID": 1, "STAFF_ID": 9640, "TARGETTIMEYEAR": AN}, **{"TARGETHOURS%d" % m: 180 for m in range(12)}))
        p = outillage.PosteBureau(b).demarrer("admin")
        self.addCleanup(p.arreter)
        crees = lambda: [v["v"]["STAFF_ID"] for v in (p.adm.get("/api/snapshot?t=stafftargettime").json["tables"].get("stafftargettime") or {}).values()
                         if v.get("v") and v["v"]["TARGETTIMEYEAR"] == AN + 1]
        # second onglet = second poste ; décor : ni l'un ni l'autre ne relève les changements pendant ces quelques secondes
        a = p.second_onglet()
        for x in (p, a):
            x.nav.couper("*/api/changes*")
        outillage.attendre_que(lambda: len(crees()), lambda n: n == 2, 15)
        for x in (p, a):
            x.nav.couper()
        self.assertEqual(outillage.attendre_que(crees, lambda L: L == [9640], 20), [9640])
        a.fermer_onglet()


class LiensContratProjetLocal(unittest.TestCase):
    """App ouverte seule (base de ce navigateur) : un contrat relié à la main à un projet fait partie de la base de gestion (donc de ses sauvegardes)."""

    def test_le_lien_manuel_revient_avec_la_base(self):
        app = outillage.App(concepteur=False, base=outillage.base_avec(
            project=[{"ID": 501, "NUMBER": "99TST", "TITLE": "Immeuble fictif", "PROJECTSTATECODE": 2}])).demarrer()
        self.addCleanup(app.arreter)
        # décor : un contrat dont le code d'affaire ne correspond à aucun projet
        app.evaluer("(localStorage.setItem('sa_contrats',%s), true)" % json.dumps(json.dumps([{"id": "c1", "affaire": "ZZZ", "nom": "Client fictif"}])))
        app.recharger()
        app.ouvrir_ecran("nx-reunir")
        app.geste("const s=await G.trouve('#main select[data-lien]','',null); s.value='501'; s.dispatchEvent(new Event('change',{bubbles:true}));")
        self.assertIn("Contrat relié", app.message("relié"))
        # décor : même base dans un navigateur neuf (le stockage de l'ancien n'y est pas)
        app.geste("await G.attendre(()=>DS.get('sg_meta','liens'),5000); localStorage.removeItem('sg3_liens');")
        app.recharger()
        app.geste("await G.attendre(()=>localStorage.getItem('sg3_liens'),5000);")
        app.ouvrir_ecran("nx-reunir")
        self.assertIn("Tous les contrats sont reliés", app.texte("Tous les contrats sont reliés", 15))


class CodeDAccesOublie(unittest.TestCase):
    """Réglages ▸ Accès protégé : la marche à suivre pour un code oublié est écrite là, entière, et elle marche."""

    def test_la_marche_a_suivre_affichee_retire_la_protection(self):
        app = outillage.App(concepteur=False, base=outillage.base_feuille("admin")).demarrer()
        self.addCleanup(app.arreter)
        app.ouvrir_par_le_menu("nx-acces")
        self.assertNotIn(".md", app.texte("Code oublié"))            # aucun renvoi à un fichier que le poste n'a pas
        app.cliquer("#main button", "Définir un code")
        app.geste("const d=await G.trouve('.dlg','Définir un code'); [...d.querySelectorAll('input')].forEach(i=>i.value='1234');"
                  " await G.dialogue('Définir un code','Enregistrer',5000); await G.attendre(()=>localStorage.getItem('sg3_acces'),8000);")
        self.assertIn("hash", app.evaluer("localStorage.getItem('sg3_acces')"))
        app.evaluer(app.evaluer("document.querySelector('#main code').textContent"))
        app.recharger()
        self.assertIn("Définir un code", app.geste("go('nx-acces'); await G.trouve('#main button','Définir un code'); return " + AFF))


class CodeDAccesPendantLEssai(unittest.TestCase):
    """L'essai d'un profil n'enregistre rien : ni code d'accès, ni minuteur."""

    def test_definir_un_code_ou_lancer_le_minuteur_est_refuse(self):
        app = outillage.App(concepteur=True, base=outillage.base_feuille("admin")).demarrer()
        self.addCleanup(app.arreter)
        app.essai("admin")
        app.ouvrir_par_le_menu("nx-acces")
        app.oublier_les_messages()
        app.cliquer("#main button", "Définir un code")
        app.geste("const d=await G.attendre(()=>G.trouver('.dlg','Définir un code'),1500); if(d){ [...d.querySelectorAll('input')].forEach(i=>i.value='1234');"
                  " await G.dialogue('Définir un code','Enregistrer',2000); await G.attendre(()=>!document.querySelector('.dlg'),5000); }")
        app.ouvrir_par_la_recherche("Démarrer le minuteur")
        app.geste("const m=await G.attendre(()=>[...document.querySelectorAll('.menu div')].find(x=>G.visible(x)&&x.textContent.includes('88ESS')),3000); if(m) m.click();")
        self.assertEqual(app.evaluer("[localStorage.getItem('sg3_acces'),localStorage.getItem('sg3_minuteur')].map(x=>x&&/hash|projet/.test(x)?'enregistré':'')"), ["", ""])


class CompteSansCollaborateur(unittest.TestCase):
    """Profils et accès : le chemin indiqué pour lier un compte à un collaborateur mène à un écran du menu."""

    def test_chemin_indique(self):
        p = outillage.PosteBureau().demarrer("admin")
        self.addCleanup(p.arreter)
        p.ouvrir_par_le_menu("nx-profils")
        self.assertIn("aucun — à lier (Réglages ▸ Gestion des utilisateurs)", p.texte("à lier"))
        p.ouvrir_par_le_menu("nx-utilisateurs")
        self.assertIn("Gestion des utilisateurs", p.titre())


if __name__ == "__main__":
    unittest.main()
