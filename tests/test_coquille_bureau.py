# -*- coding: utf-8 -*-
"""Coquille SUBGestion 3 en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un
Chrome sans fenêtre, connectée à ce serveur comme un poste du bureau. Ce que voit et ce qu'écrit chaque profil."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
AFFAIRE = "88ESS"          # affaire fictive de outillage.base_feuille


def _contrat(affaire, **champs):
    return dict({"id": "c-" + affaire, "affaire": affaire, "nom": "Client fictif", "projet": "Projet fictif", "hht": 1000, "httc": 1081,
                 "tva": 8.1, "date": "2026-01-15"}, **champs)


def _valeur_kv(p, cle="sa_contrats"):
    """Valeur (décodée) de la donnée Facturation partagée, lue sur le serveur par l'administrateur de vérification."""
    return json.loads(p.kv(cle).get("v") or "null")


def _envoye(p, affaire):
    """Le contrat de cette affaire est-il marqué « envoyé » sur le serveur ?"""
    return any(c.get("affaire") == affaire and c.get("envoye") for c in _valeur_kv(p) or [])


def _relever(p, cle, contient):
    """Décor : le poste a relevé la donnée partagée (relevé toutes les 5 s) → son stockage local contient ce texte."""
    vu = outillage.attendre_que(lambda: p.evaluer("localStorage.getItem(%s)" % json.dumps(cle)), lambda v: contient in (v or ""), 20)
    assert contient in (vu or ""), "donnée « %s » non relevée par le poste" % cle


class EssaiSansEcritureBureau(unittest.TestCase):
    """Spec R8 : « L'essai d'un profil n'écrit rien, ni dans la base ni dans Facturation. »"""

    REFUS = "rien n’est enregistré"          # dit par l'app à chaque écriture refusée pendant l'essai

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("cdp")).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.p.oublier_les_messages()

    def tearDown(self):
        self.p.quitter_essai()

    def deposer(self, nom, contenu):
        """Page du projet ▸ Documents ▸ « Ajouter des fichiers » : fichier choisi, « Ajouter »."""
        f = os.path.join(outillage.dossier_temp("sgtests_depot_"), nom)
        with open(f, "w", encoding="utf-8") as x:
            x.write(contenu)
        self.p.ouvrir_dans_le_projet(AFFAIRE, "Projet", "Documents")
        self.p.cliquer("#main button", "Ajouter des fichiers")
        self.p.geste("await G.trouve('.dlg .sg-dep-z');")
        self.p.nav.choisir_fichier(".dlg .sg-dep-z input[type=file]", f)
        self.p.geste("await G.trouve('.dlg .sg-dep-r',%s);" % json.dumps(nom))
        self.assertTrue(self.p.dialogue("Ajouter des fichiers", "Ajouter"))

    def test_un_fichier_depose_pendant_l_essai_n_arrive_pas_sur_le_serveur(self):
        self.p.essai("cdp", outillage.STAFF_FH)
        self.deposer("essai.txt", "contenu fictif de l essai 31")
        self.assertIn(self.REFUS, self.p.message(self.REFUS))                 # le dépôt a été tenté, et refusé
        # empreinte SHA-256 du contenu ci-dessus (calculée à part, shasum -a 256)
        r = self.p.adm.get("/fichiers/lire?sha=19c86704524ee627eb6ed941f602ada50dd44b1df21238e30d43b271beacfcce")
        self.assertEqual(r.statut, 404)

    def ecrire_une_note(self, texte):
        """Page du projet ▸ Notes ▸ « Nouvelle note » : texte saisi, « OK »."""
        self.p.ouvrir_dans_le_projet(AFFAIRE, "Suivi du projet", "Notes")
        self.p.cliquer("#main button", "Nouvelle note")
        self.p.geste("await G.saisir('.dlg [data-k=\"CONTENT\"]',%s);" % json.dumps(texte))
        self.assertTrue(self.p.dialogue("Nouvelle note", "OK"))

    def test_une_note_ecrite_pendant_l_essai_ne_consomme_aucun_numero(self):
        avant = self.p.nas.ids(self.p.adm, "projectnote")[0]
        self.p.essai("cdp", outillage.STAFF_FH)
        self.ecrire_une_note("note fictive 37")
        self.assertIn(self.REFUS, self.p.message(self.REFUS))
        apres = self.p.nas.ids(self.p.adm, "projectnote")[0]
        self.assertEqual(apres, avant + 1)                                    # aucun numéro réservé entre les deux demandes

    def test_une_note_ecrite_pendant_l_essai_n_arrive_pas_dans_la_base(self):
        self.p.essai("cdp", outillage.STAFF_FH)
        self.ecrire_une_note("note fictive 38")
        self.assertIn(self.REFUS, self.p.message(self.REFUS))
        self.p.evaluer("(document.querySelectorAll('.ov').forEach(o=>o.remove()), true)")      # fenêtre gardée ouverte par le refus
        self.p.quitter_essai()
        self.assertNotIn("note fictive 38", self.p.adm.get("/api/snapshot?t=projectnote").texte)

    def test_un_contrat_modifie_dans_facturation_pendant_l_essai_n_est_ni_envoye_ni_garde(self):
        depart = [_contrat("99DEP")]
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", depart)
        _relever(self.p, "sa_contrats", "99DEP")
        self.p.essai("admin")
        self.p.marquer_envoye("99DEP")                                        # enregistré par Facturation, dans son cadre
        self.assertIn("rien n’est enregistré (Facturation)", self.p.message(self.REFUS))       # refusé dès l'écriture, et dit
        # fenêtre d'observation : rien ne doit arriver sur le serveur (envoi différé de 700 ms)
        vu = outillage.attendre_que(lambda: _valeur_kv(self.p), lambda v: v != depart, 4)
        self.assertEqual(vu, depart)
        self.p.quitter_essai()
        # de retour au profil réel, rien de l'essai n'est resté sur le poste
        poste = outillage.attendre_que(lambda: json.loads(self.p.evaluer("localStorage.getItem('sa_contrats')")), lambda v: v != depart, 3)
        self.assertEqual(poste, depart)
        self.assertEqual(_valeur_kv(self.p), depart)

    def test_une_ecriture_de_facturation_pendant_le_chargement_de_son_cadre_en_essai_n_est_ni_envoyee_ni_gardee(self):
        # Facturation, en se chargeant, réécrit les heures dont la provenance n'est ni « fh » ni « csv » (marquées « csv ») : écriture faite
        # AU CHARGEMENT du cadre, avant toute action. Pendant l'essai, elle doit être refusée comme une autre (spec R8).
        self.p.essai("collab")                                                # arrive sur le Cockpit
        depart = [{"id": "h91", "source": "provenance fictive 46", "date": "2026-01-05", "heures": 1}]
        self.p.nas.deposer_kv(self.p.adm, "sa_heures", depart)
        # le relevé (5 s) apporte la valeur sur le poste et retire le cadre déjà chargé ; il sera recréé à l'ouverture de Facturation
        outillage.attendre_que(lambda: self.p.evaluer("[localStorage.getItem('sa_heures')||'', !document.getElementById('fx-frame')]"),
                               lambda v: "provenance fictive 46" in v[0] and v[1], 20)
        self.p.essai("admin")                                                 # profil changé depuis le bandeau : Facturation permise
        self.p.ouvrir_par_le_menu("fx-contrats")                              # le cadre se charge pendant l'essai
        self.assertIn("rien n’est enregistré (Facturation)", self.p.message(self.REFUS))
        poste = outillage.attendre_que(lambda: self.p.evaluer("localStorage.getItem('sa_heures')"),
                                       lambda v: "provenance fictive 46" not in (v or ""), 4)
        self.assertEqual(json.loads(poste or "null"), depart)                 # rien n'est gardé sur le poste
        vu = outillage.attendre_que(lambda: _valeur_kv(self.p, "sa_heures"), lambda v: v != depart, 2)
        self.assertEqual(vu, depart)                                          # rien n'est envoyé

    def test_aucune_donnee_facturation_partagee_ecrite_dans_le_cadre_pendant_l_essai_n_est_gardee(self):
        # décor : écriture directe dans le stockage du cadre, ce que fait Facturation à chaque enregistrement (geste vérifié pour les
        # contrats plus haut) — les écrans qui écrivent ces clés ne sont pas tous ouverts à un profil
        self.p.essai("collab")
        self.p.geste("await G.attendre(()=>document.getElementById('fx-frame'),15000);")
        cles = ["sa_factures5", "sa_pv_data", "sa_adr", "sa_devis", "sa_cout", "sa_vacances", "sa_collaborateurs"]
        avant = {k: self.p.evaluer("localStorage.getItem(%s)" % json.dumps(k)) for k in cles}
        for k in cles:
            with self.subTest(cle=k):
                valeur = json.dumps([{"id": "x47", "nom": "Donnée fictive 47"}])
                apres = self.p.evaluer("(()=>{ const w=document.getElementById('fx-frame').contentWindow;"
                                       " w.localStorage.setItem(%s,%s); return w.localStorage.getItem(%s); })()"
                                       % (json.dumps(k), json.dumps(valeur), json.dumps(k)))
                self.assertEqual(apres, avant[k])
        vus = outillage.attendre_que(lambda: [k for k in cles if "Donnée fictive 47" in (self.p.kv(k).get("v") or "")], bool, 3)
        self.assertEqual(vus, [])

    def test_un_contrat_modifie_juste_avant_l_essai_est_enregistre(self):
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [_contrat("99AVA")])
        _relever(self.p, "sa_contrats", "99AVA")
        self.p.ouvrir_par_le_menu("fx-contrats")
        # modification réelle de l'administrateur dans Facturation (envoi différé de 700 ms), puis entrée dans l'essai sans attendre :
        # décor, SGESSAI.appliquer dans le même script (passer par Profils et accès laisserait partir l'envoi avant)
        self.p.geste(outillage.JS_MARQUER_ENVOYE % json.dumps("99AVA") + " SGESSAI.appliquer('collab',null,true);")
        outillage.attendre_que(lambda: _envoye(self.p, "99AVA"), delai=2.5)   # l'envoi différé part pendant l'essai (au plus 2,5 s d'essai)
        self.p.quitter_essai()
        self.assertTrue(outillage.attendre_que(lambda: _envoye(self.p, "99AVA"), delai=15), _valeur_kv(self.p))

    def test_un_contrat_modifie_dans_un_autre_onglet_pendant_l_essai_est_enregistre(self):
        # même poste, second onglet hors essai (l'essai est propre à l'onglet, le stockage local est commun aux deux)
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [_contrat("99ONG")])
        _relever(self.p, "sa_contrats", "99ONG")
        b = self.p.second_onglet()
        try:
            self.p.essai("collab")
            b.marquer_envoye("99ONG")
            self.assertTrue(outillage.attendre_que(lambda: _envoye(self.p, "99ONG"), delai=15), _valeur_kv(self.p))
        finally:
            b.fermer_onglet()


# Données de l'utilisateur sur le poste : ce qui doit avoir disparu quand sa session est terminée (contrat de sgPurgerPoste / CLAUDE.md :
# seuls restent les réglages d'affichage, le code d'accès du poste et la clé du serveur du Mac)
def _cles_utilisateur(cles):
    return [k for k in cles if k.startswith("sa_") or k in ("ds_user", "sg3_kv_user", "nx_recent3", "nx_arg3", "sg3_mesp_q")]


def _donnees_du_compte(p):
    """Clés du compte encore sur le poste (None si la page se recharge à cet instant)."""
    try:
        return _cles_utilisateur(p.cles_poste())
    except (outillage.ErreurJS, RuntimeError):
        return None


def _poste_vide(p, delai=15):
    """Clés du compte restées sur le poste, dès qu'il n'y en a plus (au plus « delai » s) → dernière liste lue."""
    return outillage.attendre_que(lambda: _donnees_du_compte(p), lambda c: c == [], delai)


class SessionTermineePoste(unittest.TestCase):
    """Poste partagé : une fois la session terminée, les données du compte ne restent pas sur le poste."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("collab")).demarrer()
        cls.p.compte("cdp", "cdp")
        cls.p.compte("collab", "collab")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        # donnée Facturation partagée, relevée par le poste à l'ouverture
        self.p.nas.deposer_kv(self.p.adm, "sa_contrats", [_contrat("99SES")])

    def fermer_la_session_de(self, cle):
        """L'administrateur (autre poste) ferme les sessions de ce compte."""
        r = self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C[cle]["ID"])})
        self.assertEqual(r.statut, 200)

    def test_session_fermee_par_l_administrateur_puis_annuler_ne_laisse_rien_sur_le_poste(self):
        self.p.connecter("cdp")
        recues = outillage.attendre_que(lambda: _donnees_du_compte(self.p), bool, 10)
        self.assertNotIn(recues, ([], None))                                  # le poste a bien reçu des données du compte
        self.fermer_la_session_de("cdp")
        # la page s'en aperçoit (relevé) et propose « Ouverture de session » : l'utilisateur annule
        self.assertTrue(self.p.dialogue("Ouverture de session", "Annuler"))
        self.assertEqual(_poste_vide(self.p), [])

    def modifier_session_fermee(self):
        """L'administrateur modifie un contrat dans Facturation alors que sa session vient d'être fermée (envoi refusé, 401), puis annule
        la reconnexion proposée."""
        self.p.connecter("admin")
        _relever(self.p, "sa_contrats", "99SES")
        self.p.ouvrir_par_le_menu("fx-contrats")
        self.p.geste("await G.attendre(()=>{ const f=document.getElementById('fx-frame'); return f&&f.contentDocument"
                     "&&G.visible(f.contentDocument.querySelector('#tbody-contrats tr')); },20000);")
        self.fermer_la_session_de("admin")
        self.p.geste(outillage.JS_MARQUER_ENVOYE % json.dumps("99SES"))
        self.assertTrue(self.p.dialogue("Ouverture de session", "Annuler"))

    def test_annuler_la_reconnexion_ne_perd_pas_une_modification_facturation_en_attente(self):
        self.modifier_session_fermee()
        # il se reconnecte ensuite par le bouton gardé : sa modification part
        self.p.cliquer("button", "Ouvrir une session")
        self.p.geste("await G.saisir('.dlg input[autocomplete=username]',%s); await G.saisir('.dlg input[type=password]',%s);"
                     % (json.dumps(C["admin"]["USERID"]), json.dumps(C["admin"]["mdp"])))
        self.assertTrue(self.p.dialogue("Ouverture de session", "OK"))
        self.assertTrue(outillage.attendre_que(lambda: _envoye(self.p, "99SES"), delai=15), _valeur_kv(self.p))

    def test_annuler_puis_effacer_le_poste_malgre_une_modification_en_attente_ne_laisse_rien(self):
        self.modifier_session_fermee()
        # le poste partagé doit pouvoir être vidé sans se reconnecter : bouton proposé, puis confirmation
        self.p.cliquer("button", "Effacer ce poste")
        self.assertTrue(self.p.dialogue("Effacer ce poste", "Effacer"))
        self.assertEqual(_poste_vide(self.p), [])

    def test_se_deconnecter_ne_laisse_ni_recents_ni_brouillons_facturation(self):
        self.p.connecter("collab")
        # le collaborateur a travaillé : recherche dans Mes projets, page d'un projet (récents), cadre Facturation ouvert par la recherche ⌘K
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.geste("await G.saisir('#sg-mesp-q','88');")
        self.p.cliquer("#main tr[data-go]", AFFAIRE)
        self.p.resultats_de_recherche("fictif")
        self.p.geste("await G.attendre(()=>document.getElementById('fx-frame'),15000);")
        travail = outillage.attendre_que(lambda: _donnees_du_compte(self.p), lambda c: {"nx_recent3", "sg3_mesp_q"} <= set(c or []), 5)
        self.assertLessEqual({"nx_recent3", "sg3_mesp_q"}, set(travail or []))
        # pied du menu ▸ icône de session ▸ « Se déconnecter », confirmé : fermeture, effacement, rechargement → page de connexion
        self.p.cliquer("#nx-side button", "Se déconnecter")
        self.p.cliquer(".menu div", "Se déconnecter")
        self.assertTrue(self.p.dialogue("Fermer la session", "Se déconnecter"))
        self.assertEqual(_poste_vide(self.p), [])


class RechercheSelonDroitsBureau(unittest.TestCase):
    """Spec R9 : la recherche ⌘K ne montre pas des factures à un profil qui n'a aucun droit sur les factures (contrats : lecture)."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer()
        nas, adm = cls.p.nas, cls.p.adm
        nas.deposer_kv(adm, "sa_contrats", [_contrat("99FAC")])
        nas.deposer_kv(adm, "sa_factures5", [{"id": "f99", "num": "FA99.01_99FAC.AC01", "contrat_id": "c-99FAC", "statut": "Envoyée"}])
        nas.donner_droits(adm, "cdp", {"projets_voir": "tous", "contrats": "lecture", "factures": "aucune"})
        cls.p.connecter("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_cdp_qui_lit_les_contrats_sans_droit_sur_les_factures_ne_trouve_pas_les_factures(self):
        self.p.essai("cdp")
        # « 99FAC » cherché de nouveau tant que le contrat n'est pas trouvé (le cadre Facturation se charge)
        vus = " | ".join(outillage.attendre_que(lambda: self.p.resultats_de_recherche("99FAC"), bool, 20))
        self.assertIn("Contrat 99FAC", vus)                                   # les données Facturation sont bien là
        self.assertNotIn("FA99.01", vus)


ECRANS = (("nx-utilisateurs", "Gestion des utilisateurs"), ("nx-parametres", "Paramètres système"))


class DroitsReglagesBureau(unittest.TestCase):
    """Spec R9 : droits cohérents dans le menu, les écrans et le serveur. Le serveur réserve les comptes au PROFIL administrateur (en plus
    du droit « gestion des utilisateurs ») et les paramètres au droit « Réglages ». Compte repris d'un ancien modèle de droits : il porte
    « gestion des utilisateurs » (2,0) et « administrateur » (1,0), mais son profil est « Chef de projet »."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.jeu_de_privileges(outillage.base_fictive(), "2,0;1,0;", "cdp")).demarrer()
        cls.regler()
        cls.p.compte("cdp", "cdp")
        cls.p.connecter("cdp")

    @classmethod
    def regler(cls):
        """Droits par défaut du chef de projet : Réglages « non »."""

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_chef_de_projet_n_ouvre_ni_les_comptes_ni_les_parametres_systeme(self):
        for vue, titre in ECRANS:
            with self.subTest(ecran=vue):
                self.assertEqual(self.p.acces(vue, titre), {"menu": False, "recherche": False, "ecran": False})


class DroitsReglagesOuiBureau(DroitsReglagesBureau):
    """Un chef de projet à qui l'administrateur a donné « Réglages : oui » n'ouvre pas pour autant la gestion des comptes (écran qui ne
    ferait qu'échouer, 403)."""

    @classmethod
    def regler(cls):
        cls.p.nas.donner_droits(cls.p.adm, "cdp", {"reglages": "oui"})

    test_chef_de_projet_n_ouvre_ni_les_comptes_ni_les_parametres_systeme = None      # les paramètres suivent le droit « Réglages »

    def test_chef_de_projet_avec_reglages_n_ouvre_pas_la_gestion_des_utilisateurs(self):
        self.assertEqual(self.p.acces(*ECRANS[0]), {"menu": False, "recherche": False, "ecran": False})


class DroitsReglagesAdminBureau(unittest.TestCase):
    """Contre-épreuve des deux classes précédentes : l'administrateur, lui, ouvre bien ces deux écrans (sinon les refus ci-dessus
    passeraient aussi avec un écran cassé)."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_administrateur_ouvre_les_comptes_et_les_parametres_systeme(self):
        for vue, titre in ECRANS:
            with self.subTest(ecran=vue):
                self.assertEqual(self.p.acces(vue, titre), {"menu": True, "recherche": True, "ecran": True})


if __name__ == "__main__":
    unittest.main()
