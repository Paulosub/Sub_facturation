# -*- coding: utf-8 -*-
"""Moteur de l'app (embarqué dans SUBGestion 3) en mode bureau : couture (1) serveur du NAS par HTTP (copie locale,
base fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Ce que voit et ce qu'écrit chaque
profil dans les écrans et fenêtres du moteur."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS


# ───────────────────────────── R5 : aucune injection de script ─────────────────────────────
PIEGE = '<img src="x-piege" onerror="window.__pirate=1">'
MEMBRE = 9501


class DateQuiNEstPasUneDate(unittest.TestCase):
    """Spec R5 « Aucune injection de script » : une date enregistrée qui n'en est pas une s'affiche comme texte, jamais comme code."""

    @classmethod
    def setUpClass(cls):
        base = outillage.base_avec(staff=[{"ID": MEMBRE, "INITIALS": "EPI", "ISACTIVE": 1, "JOININGDATE": PIEGE}])
        cls.p = outillage.PosteBureau(base).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_fiche_membre_montre_la_date_piegee_comme_texte_sans_l_executer(self):
        self.p.ouvrir_par_la_recherche("EPI")
        vu = self.p.sonde_piege("x-piege", "onerror")          # la date piégée est affichée comme texte
        self.assertEqual(vu, {"execute": False, "image": False, "texte": True})


# ───────────────────────────── R8 : l'essai d'un profil n'écrit rien ─────────────────────────────
class EssaiSansEcritureDesComptes(unittest.TestCase):
    """Spec R8 « L'essai d'un profil n'écrit rien » : pendant « Tester l'app comme… », les fenêtres de gestion des comptes du moteur
    ne créent aucun code d'activation sur le serveur."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def etat_compte(self, userid):
        r = self.p.adm.get("/api/comptes")
        return next(c["etat"] for c in r.json["comptes"] if c["USERID"] == userid)

    def test_code_d_activation_demande_pendant_l_essai_n_est_pas_cree(self):
        self.p.essai("admin")
        self.p.ouvrir_par_le_menu("nx-utilisateurs")
        self.p.cliquer("button", "Gérer les comptes")
        self.p.cliquer(".dlg table.g td", C["collab"]["USERID"])
        self.p.cliquer(".dlg button.ib", "Editer")
        self.p.cliquer(".dlg button.ib", "Mot de passe")
        self.p.cliquer(".menu div", "Créer un code")
        # absence : fenêtre d'observation de 1,5 s, arrêtée dès qu'un code apparaît sur le serveur
        etat = outillage.attendre_que(lambda: self.etat_compte(C["collab"]["USERID"]), lambda e: e != "aucun", 1.5)
        self.assertEqual(etat, "aucun")


# ───────────────────────────── R9 : mêmes droits dans la page et sur le serveur ─────────────────────────────
_JS_FENETRES = "[...document.querySelectorAll('.dlg .tt')].filter(e=>e.getClientRects().length).map(e=>e.textContent.trim())"


class AdministrateurSansFonctionsDeComptes(unittest.TestCase):
    """Spec R9 « Droits cohérents dans le menu, les écrans et le serveur » : le serveur laisse un compte au profil Administrateur gérer les
    comptes même si ses fonctions ne le prévoient pas (base qui a des jeux de privilèges) ; la page aussi."""

    @classmethod
    def setUpClass(cls):
        base = outillage.jeu_de_privileges(outillage.base_fictive(), "7,0;")
        cls.p = outillage.PosteBureau(base).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_gerer_les_comptes_ouvre_la_fenetre_des_comptes(self):
        self.p.ouvrir_par_le_menu("nx-utilisateurs")
        self.p.cliquer("button", "Gérer les comptes")
        fenetres = outillage.attendre_que(lambda: self.p.evaluer(_JS_FENETRES), lambda f: "Gestion des utilisateurs" in f, 10)
        self.assertIn("Gestion des utilisateurs", fenetres)


class ChefDeProjetSurBaseSansJeuxDePrivileges(unittest.TestCase):
    """Spec R9 + contrat d'activation (« base sans jeux de privilèges : seuls les comptes au profil administrateur enregistré » gèrent les
    comptes) : un chef de projet à qui l'administrateur ouvre la Configuration ne reçoit pas pour autant la gestion des comptes, ni les
    paramètres système (réglages communs : droit « administrateur » contrôlé par le serveur)."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer()
        cls.p.nas.donner_droits(cls.p.adm, "cdp", {"reglages": "oui"})
        cls.p.compte("cdp", "cdp")
        cls.p.connecter("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def refuse(self, vue, titre, bouton):
        """Ni dans le menu, ni dans la recherche ⌘K ; demandé quand même (comme le ferait une reprise de session), ni l'écran (son bouton)
        ni sa fenêtre n'apparaissent : absence observée 2 s, arrêtée dès que l'un des deux se voit."""
        self.assertEqual(self.p.acces(vue, titre), {"menu": False, "recherche": False, "ecran": False})
        vu = outillage.attendre_que(lambda: (self.p.evaluer(_JS_FENETRES), bouton in self.p.evaluer("document.querySelector('#main').innerText")),
                                    lambda v: any(v), 2)
        self.assertEqual(vu, ([], False))

    def test_gestion_des_utilisateurs_refusee_au_chef_de_projet(self):
        self.refuse("nx-utilisateurs", "Gestion des utilisateurs", "Gérer les comptes")

    def test_parametres_systeme_refuses_au_chef_de_projet(self):
        self.refuse("nx-parametres", "Paramètres système", "Ouvrir les paramètres système")


# Spec R9 + serveur (sg_refus_etat) : l'état d'une inscription d'heures (approuvée, refusée, saisie) ne change que par le contrôle des heures
# (profil autre que collaborateur, avec le droit de contrôle) ; la feuille d'heures n'offre donc pas Approuver / Refuser / Réinitialiser à
# qui ne peut pas contrôler.
APPROBATION = ("Approuver", "Refuser", "Réinitialiser")


class CollaborateurSansApprobationDansSaFeuille(unittest.TestCase):
    """Collaborateur : clic droit sur une de ses saisies dans la feuille d'heures — ni Approuver, ni Refuser, ni Réinitialiser (le
    serveur les refuse : réservés au contrôle des heures) ; Editer l'inscription reste."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("collab")).demarrer("collab")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_menu_de_sa_saisie_sans_approbation(self):
        menu = self.p.menu_de_l_inscription(outillage.HEURE_FH)
        self.assertIsInstance(menu, list, menu)
        self.assertEqual({x for x in APPROBATION + ("Editer l’inscription",) if x in menu}, {"Editer l’inscription"})


class AdministrateurApprouveDansLaFeuille(unittest.TestCase):
    """Garde : l'administrateur (contrôle des heures permis par le serveur) garde Approuver / Refuser / Réinitialiser dans la feuille."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("admin")).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_menu_d_une_saisie_avec_approbation(self):
        menu = self.p.menu_de_l_inscription(outillage.HEURE_FH)
        self.assertIsInstance(menu, list, menu)
        self.assertEqual({x for x in APPROBATION if x in menu}, set(APPROBATION))


class ChefDeProjetSansApprobationSurBaseSansJeux(unittest.TestCase):
    """Chef de projet sur une base sans jeux de privilèges : le serveur ne lui donne aucun droit de fonction (jeux de privilèges repris),
    donc pas le contrôle des heures (seuls les profils administrateur l'ont) ; sa feuille d'heures ne propose pas Approuver / Refuser."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("cdp")).demarrer("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_menu_de_sa_saisie_sans_approbation(self):
        menu = self.p.menu_de_l_inscription(outillage.HEURE_FH)
        self.assertIsInstance(menu, list, menu)
        self.assertEqual({x for x in APPROBATION + ("Editer l’inscription",) if x in menu}, {"Editer l’inscription"})


# ───────────────────────────── Contrat d'activation : aucun compte traité à part d'après son nom ─────────────────────────────
def base_de_test_avec_comptes_fictifs():
    """Base de test (hors du dépôt ; sinon test sauté) + les comptes fictifs des tests."""
    import gzip
    with gzip.open(outillage.base_test_ou_sauter(), "rt", encoding="utf-8") as f:
        b = json.load(f)
    fict = outillage.base_fictive()
    b["tables"].setdefault("appuser", {}).update(fict["tables"]["appuser"])
    ids = b.setdefault("ids", {})
    ids["appuser"] = max(int(ids.get("appuser") or 0), fict["ids"]["appuser"])
    return b


class ComptesOrdinaires(unittest.TestCase):
    """Contrat d'activation : « Aucun droit ne dépend du nom d'un compte » — tous les comptes sont ordinaires, l'administrateur les voit
    tous dans la fenêtre des comptes (pour les désactiver ou leur créer un code)."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_de_test_avec_comptes_fictifs()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_la_fenetre_des_comptes_montre_tous_les_comptes_du_serveur(self):
        serveur = len(self.p.adm.get("/api/comptes").json["comptes"])
        self.p.ouvrir_par_le_menu("nx-utilisateurs")
        self.p.cliquer("button", "Gérer les comptes")
        page = outillage.attendre_que(lambda: self.p.evaluer(
            "(()=>{ const d=[...document.querySelectorAll('.dlg')].find(x=>x.querySelector('.tt').textContent.includes('Gestion des utilisateurs'));"
            " return d?d.querySelectorAll('table.g tr:has(td)').length:-1; })()"), lambda n: n == serveur, 10)
        self.assertEqual(page, serveur)


# ───────────────────────────── Base partagée : les modifications des autres postes arrivent ─────────────────────────────
class ModificationDUnAutrePoste(unittest.TestCase):
    """Base du bureau partagée : les modifications d'un autre poste sont relevées toutes les 4 s — aussi quand la page charge, entre la
    modification et le relevé, une collection tenue à part (ici le contenu d'un contrôle des coûts qu'on ouvre)."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_controle_des_couts()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_un_titre_change_ailleurs_pendant_l_ouverture_d_un_document_est_affiche(self):
        i = outillage.PROJET_CC
        e = self.p.adm.get("/api/snapshot?t=project").json["tables"]["project"][str(i)]
        r = self.p.nas.commit(self.p.adm, [{"t": "project", "id": i, "bseq": e["s"], "val": dict(e["v"], TITLE="Titre changé ailleurs")}])
        self.assertEqual(r.statut, 200, r.texte)
        self.p.ouvrir_controle_des_couts()
        self.assertTrue(outillage.attendre_que(self.p.editeur_des_couts_ouvert, delai=10), "éditeur non ouvert")
        self.p.ouvrir_par_le_menu("affd-gestion")                     # Affaires ▸ Liste des affaires
        self.assertIn("Titre changé ailleurs", self.p.texte("Titre changé ailleurs", 12))


# ───────────────────────────── Mot de passe : la raison d'un refus est montrée ─────────────────────────────
class MotDePasseIdentiqueALAncien(unittest.TestCase):
    """Contrat d'activation (Session, POST /api/password) : un nouveau mot de passe identique à l'ancien est refusé ; la page dit
    pourquoi (« doit être différent de l'ancien »), au lieu d'un message général."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_la_fenetre_dit_que_le_nouveau_doit_etre_different(self):
        m = C["admin"]["mdp"]
        self.p.cliquer("button.sg-deco", "")
        self.p.cliquer(".menu div", "Modifier mon mot de passe")
        self.p.geste("const l=await G.attendre(()=>{ const d=G.trouver('.dlg','Modifier le mot de passe'),"
                     " x=d?[...d.querySelectorAll('input[type=password]')]:[]; return x.length===3?x:null; });"
                     " l.forEach(i=>{ i.value=%s; i.dispatchEvent(new Event('input',{bubbles:true})); }); await G.cliquer('.dlg button','OK');"
                     % json.dumps(m))
        vu = outillage.attendre_que(lambda: self.p.evaluer("[...document.querySelectorAll('.dlg')].filter(window.__geste.visible)"
                                                           ".map(d=>d.innerText).join(' | ')"), lambda t: "différent" in t, 10)
        self.assertIn("différent de l'ancien", vu.replace("\u2019", "'"))


class SonPropreCompteNeSeDesactivePas(unittest.TestCase):
    """Gestion des utilisateurs ▸ son propre compte ▸ « Actif » décoché : refusé avec une explication (comme la suppression de soi-même),
    sinon l'administrateur se ferme l'app, et le bureau n'a plus d'administrateur s'il est seul."""

    @classmethod
    def setUpClass(cls):
        b = outillage.jeu_de_privileges(outillage.base_fictive(), "7,0;", "admin")       # une fonction : la fenêtre en exige une
        cls.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9874, 9875)).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_la_fenetre_refuse_et_le_compte_reste_actif(self):
        u = C["admin"]
        self.p.ouvrir_par_le_menu("nx-utilisateurs")
        self.p.cliquer("button", "Gérer les comptes")
        self.p.geste("await G.double('.dlg td',%s); const d=await G.trouve('.dlg','Modifier l’utilisateur');"
                     " (await G.trouve('label','Actif',d)).querySelector('input').click(); await G.cliquer('button','OK',d);"
                     % json.dumps(u["USERID"]))
        vu = outillage.attendre_que(lambda: self.p.evaluer("[...document.querySelectorAll('.dlg')].map(d=>d.innerText).join(' | ')"),
                                    lambda t: "propre compte" in t or "Ouverture de session" in t, 10)
        self.assertIn("propre compte", vu)
        comptes = self.p.adm.get("/api/comptes").json["comptes"]
        self.assertTrue([c["actif"] for c in comptes if c["USERID"] == u["USERID"]][0])



class CommandesSansEffetPasProposees(unittest.TestCase):
    """Recherche ⌘K sur la base du bureau : une commande que le serveur du bureau ne connaît pas (import d'une archive de modèles, manuel)
    n'est pas proposée ; « A propos de … », du même menu, reste."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.fiche_liee(outillage.base_fictive(), "admin", 9874, 9875)).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_import_des_modeles_et_aide_absents(self):
        vus = {t: t in self.p.resultats_de_recherche(t) for t in ("Importer les modèles", "Aide", "A propos de")}
        self.assertEqual(vus, {"Importer les modèles": False, "Aide": False, "A propos de": True})



if __name__ == "__main__":
    unittest.main()
