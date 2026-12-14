# -*- coding: utf-8 -*-
"""Tâches du collaborateur dans SUBGestion 3, mode bureau : coutures (1) serveur du NAS par HTTP et (3) l'app dans un Chrome sans fenêtre. Tout par des gestes.

Réponse de Paulo du 11.12.2026 : « oui si autorisé par admin ou chef de projet. il doit pouvoir aussi créer ses propres tâches » (spec, Comments,
question 7) — « Nouvelle tâche » dans Projets ▸ Tâches et dans la page du projet, fenêtre courte sans responsable ; tâche reçue : lecture seule, dit dans la
fenêtre, sauf case « Le collaborateur peut la régler et la commenter », posée par le chef de projet. Interdictions du serveur : test_serveur_taches."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import COMPTES_FICTIFS, PROJET_FH, STAFF_FH, attendre_que

CASE = "Le collaborateur peut la régler et la commenter"
DEMANDER = "demandez à l’administrateur ou au chef de projet"
AUTRE = 9705                                          # affaire en cours où le collaborateur n'est pas


def tache(ident, sujet, **champs):
    return dict({"ID": ident, "PROJECT_ID": PROJET_FH, "STAFF_ID": STAFF_FH, "SUBJECT": sujet, "PROJECTTASKSTATECODE": 1, "STARTDATE": "2026-12-01",
                 "USERNAME": "Essai Chef de projet", "ISURGENT": 0, "ISUNTOUCHED": 1, "PROJECTTASKPRIORITYCODE": 0}, **champs)


def base(compte, *taches):
    b = outillage.base_feuille(compte)
    outillage.ajouter(b, "project", {"ID": AUTRE, "NUMBER": "88AUT", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
    return outillage.ajouter(b, "projecttask", *taches) if taches else b


class _Poste(unittest.TestCase):
    COMPTE, TACHES, NOTES, DROITS = "collab", (), (), None       # DROITS : réglage du profil (Profils et accès), sinon les droits d'office

    @classmethod
    def setUpClass(cls):
        b = outillage.ajouter(base(cls.COMPTE, *cls.TACHES), "projecttasknote", *cls.NOTES)
        if cls.DROITS:
            outillage.ajouter(b, "sgacces", {"ID": "role:" + cls.COMPTE, "DROITS": cls.DROITS})
        cls.p = outillage.PosteBureau(b).demarrer(cls.COMPTE)

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def taches(self, sujet=None, table="projecttask"):
        """tâches (ou notes) enregistrées sur le serveur, vues par l'administrateur de vérification"""
        return [e["v"] for e in self.p.nas.table(self.p.adm, table).values() if sujet is None or e["v"].get("SUBJECT") == sujet]

    def ouvrir_la_tache(self, liste, sujet):
        self.p.ouvrir_par_le_menu(liste)
        self.p.cliquer("#main tr[data-t]", sujet)
        self.fenetre()

    def fenetre(self):
        """texte de la fenêtre ouverte"""
        return attendre_que(lambda: self.p.evaluer("(()=>{ const d=[...document.querySelectorAll('.dlg')].pop(); return d?d.innerText:''; })()"), lambda t: t, 8)

    def saisir(self, sel, valeur):
        self.p.geste("await G.saisir('.dlg '+%s,%s);" % (json.dumps(sel), json.dumps(valeur)))

    def fenetre_fermee(self):
        self.assertTrue(self.p.geste("return !!await G.attendre(()=>!G.visible(document.querySelector('.dlg')),8000);"), self.p.messages_affiches())

    def nouvelle_depuis_la_liste(self, sujet):
        self.p.ouvrir_par_le_menu("taches-encours")
        self.p.cliquer("#main button", "Nouvelle tâche")
        self.saisir("select", str(PROJET_FH))
        self.saisir("input[maxlength='255']", sujet)


class SesPropresTaches(_Poste):

    def test_creee_depuis_la_liste_du_bureau_sur_un_de_ses_projets(self):
        self.p.ouvrir_par_le_menu("taches-encours")
        self.p.cliquer("#main button", "Nouvelle tâche")
        vu = self.fenetre()
        self.assertEqual(self.p.evaluer("[...document.querySelectorAll('.dlg select')][0].innerText.trim().split('\\n').map(x=>x.trim())"),
                         ["Choisir le projet …", "88ESS Affaire fictive des tests"])          # l'autre affaire n'est pas proposée
        self.assertNotIn("Responsable", vu)
        for champ in ("Concerne", "Description", "Délai", "Urgent", "Priorité", "Notes"):
            self.assertIn(champ, vu)
        self.saisir("select", str(PROJET_FH))
        self.saisir("input[maxlength='255']", "Ma tâche du bureau")
        self.assertTrue(self.p.dialogue("Nouvelle tâche", "OK"))
        self.fenetre_fermee()
        self.assertIn("Ma tâche du bureau", self.p.texte("Ma tâche du bureau"))
        t, = self.taches("Ma tâche du bureau")
        self.assertEqual((t["PROJECT_ID"], t["STAFF_ID"], t["PROJECTTASKSTATECODE"], t["PROPRE"], t["USERNAME"]),
                         (PROJET_FH, STAFF_FH, 1, COMPTES_FICTIFS["collab"]["ID"], COMPTES_FICTIFS["collab"]["NAME"]))
        # pastille du menu, sans attendre ni recharger
        nombre = str(len([x for x in self.taches() if x["PROJECTTASKSTATECODE"] == 1]))
        self.assertEqual(attendre_que(lambda: self.p.evaluer("(document.querySelector('#nx-nav [data-go=\"taches-encours\"] .sg-pt')||{}).textContent||''"),
                                      lambda x: x == nombre, 4), nombre)
        self.p.ouvrir_par_le_menu("nx-home")
        self.assertIn("Ma tâche du bureau", self.p.texte("Ma tâche du bureau"))

    def test_reponse_perdue_une_seule_tache(self):
        self.nouvelle_depuis_la_liste("Tâche deux clics")
        self.assertEqual(self.p.valider_deux_fois("Nouvelle tâche", "OK"), [])
        self.assertEqual(len(self.taches("Tâche deux clics")), 1)

    def test_reglee_puis_supprimee_dans_la_page_du_projet(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
        self.p.cliquer("#main button", "Nouvelle tâche")                              # pas de catalogue : la fenêtre courte, aussitôt
        self.saisir("input[maxlength='255']", "Ma tâche du projet")
        self.assertTrue(self.p.dialogue("Nouvelle tâche", "OK"))
        self.fenetre_fermee()
        self.p.cliquer("#main .sgd-it", "Ma tâche du projet")
        self.assertIn("sa propre tâche", self.p.texte("sa propre tâche"))
        self.p.cliquer("#main button", "Modifier")
        self.saisir("input[maxlength='255']", "Ma tâche corrigée")
        self.p.cliquer(".dlg label", "Réglé")
        self.assertTrue(self.p.dialogue("Tâche", "OK"))
        self.fenetre_fermee()
        self.assertEqual([x["PROJECTTASKSTATECODE"] for x in self.taches("Ma tâche corrigée")], [3])
        self.p.cliquer("#main button", "Supprimer")
        self.assertTrue(self.p.dialogue("vraiment supprimer", "Supprimer"))
        self.assertEqual(attendre_que(lambda: self.taches("Ma tâche corrigée"), lambda x: not x, 5), [])


class ProjetVisibleMaisNonAttribue(_Poste):
    DROITS = {"projets_voir": "tous"}

    def test_absent_du_choix_de_projet(self):
        self.assertIn("Autre affaire fictive", " ".join(self.p.resultats_de_recherche("88AUT")))     # ce compte la voit bien
        self.p.ouvrir_par_le_menu("taches-encours")
        self.p.cliquer("#main button", "Nouvelle tâche")
        self.fenetre()
        self.assertEqual(self.p.evaluer("[...document.querySelectorAll('.dlg select')][0].innerText.trim().split('\\n').map(x=>x.trim())"),
                         ["Choisir le projet …", "88ESS Affaire fictive des tests"])


class SaTacheArreteeParLeChefDeProjet(_Poste):
    SIENNE = {"PROPRE": COMPTES_FICTIFS["collab"]["ID"], "USERNAME": COMPTES_FICTIFS["collab"]["NAME"]}
    TACHES = (tache(9441, "Ma tâche annulée", PROJECTTASKSTATECODE=2, **SIENNE), tache(9442, "Ma tâche en brouillon", PROJECTTASKSTATECODE=0, **SIENNE))

    def test_une_note_ne_change_pas_l_etat_et_la_fenetre_le_dit(self):
        for ident, groupe, sujet, etat, code in ((9441, "Annul", "Ma tâche annulée", "Annulé", 2), (9442, "Brouillon", "Ma tâche en brouillon", "Brouillon", 0)):
            with self.subTest(etat=etat):
                self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
                self.p.geste("const it=()=>G.trouver('#main .sgd-it',%s); if(!it()) await G.cliquer('#main .sgd-gt',%s); await G.cliquer('#main .sgd-it',%s);"
                             % (json.dumps(sujet), json.dumps(groupe), json.dumps(sujet)))
                self.p.texte("Tâche · " + etat)
                self.p.cliquer("#main button", "Modifier")
                vu = self.fenetre()
                self.assertIn(etat, vu)
                self.assertIn("chef de projet", vu)
                self.assertNotIn("Réglé", vu)
                self.p.cliquer(".dlg button", "Nouvelle note")
                self.saisir("input[maxlength='64']", "Vu")
                self.assertTrue(self.p.dialogue("Nouvelle note", "OK"))
                self.assertTrue(self.p.dialogue("Concerne", "OK"))
                self.fenetre_fermee()
                self.assertEqual([x["PROJECTTASKSTATECODE"] for x in self.taches(sujet)], [code])
                self.assertEqual([n["SUBJECT"] for n in self.taches(table="projecttasknote") if n["PROJECTTASK_ID"] == ident], ["Vu"])


class TachesRecues(_Poste):
    TACHES = (tache(9421, "Reçue sans autorisation", USERNAME=COMPTES_FICTIFS["collab"]["NAME"]), tache(9422, "Reçue et autorisée", COLLABAUTORISE=1),
              tache(9423, "Reçue avec une note", COLLABAUTORISE=1), tache(9424, "Reprise par le chef", PROPRE=COMPTES_FICTIFS["collab"]["ID"]))
    NOTES = ({"ID": 9451, "PROJECTTASK_ID": 9423, "SUBJECT": "Note du chef", "CONTENT": "texte fictif", "CHANGEDDATE": "2026-12-01", "OWNER": COMPTES_FICTIFS["cdp"]["USERID"]},)

    def test_note_du_chef_de_projet_ni_modifiee_ni_supprimee(self):
        self.ouvrir_la_tache("taches-encours", "Reçue avec une note")
        self.p.geste("await G.double('.dlg td','Note du chef');")
        self.assertIn("Note de " + COMPTES_FICTIFS["cdp"]["USERID"], attendre_que(self.fenetre, lambda t: "Note de " in t, 4))     # lecture : ni champ ni OK
        self.assertEqual(self.p.evaluer("[...[...document.querySelectorAll('.dlg')].pop().querySelectorAll('input,textarea,button')].map(x=>x.textContent)"), ["Fermer"])
        self.p.cliquer(".dlg button", "Fermer")
        self.p.cliquer(".dlg td", "Note du chef")
        self.p.oublier_les_messages()
        self.p.cliquer(".dlg button", "Supprimer la note")
        self.assertIn("que vos notes", self.p.message("que vos notes"))
        self.assertTrue(self.p.dialogue("Reçue avec une note", "OK"))
        self.fenetre_fermee()
        self.assertEqual([n["SUBJECT"] for n in self.taches(table="projecttasknote") if n["PROJECTTASK_ID"] == 9423], ["Note du chef"])

    def test_tache_reprise_pendant_que_son_menu_est_ouvert_suppression_refusee(self):
        """Le menu propose « Supprimer… » (c'était la sienne) ; le chef de projet la reprend et la lui rend avant le clic : c'est une tâche reçue."""
        self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
        self.p.cliquer("#main .sgd-it", "Reprise par le chef")
        menu = self.p.geste("return await G.menuDe('#main .sgd-it.on');")
        self.assertIn("Supprimer…", [x["t"] for x in menu])
        for staff in (None, STAFF_FH):
            e = self.p.nas.table(self.p.adm, "projecttask")["9424"]
            self.assertEqual(self.p.nas.commit(self.p.adm, [{"t": "projecttask", "id": 9424, "val": dict(e["v"], STAFF_ID=staff)}]).statut, 200)
        self.p.relever()
        self.p.oublier_les_messages()
        self.p.cliquer(".menu div", "Supprimer…")
        self.assertIn("tâche reçue", self.p.message("tâche reçue"))
        self.assertFalse(self.p.evaluer("!!document.querySelector('.dlg')"))               # aucune confirmation demandée
        self.assertEqual(len(self.taches("Reprise par le chef")), 1)

    def test_sans_autorisation_lecture_seule_et_la_fenetre_le_dit(self):
        self.ouvrir_la_tache("taches-encours", "Reçue sans autorisation")
        self.assertIn(DEMANDER, self.fenetre())
        self.assertEqual(self.p.evaluer("[...document.querySelectorAll('.dlg input,.dlg select,.dlg textarea,.dlg button')].map(x=>x.textContent)"), ["Fermer"])
        self.p.cliquer(".dlg button", "Fermer")
        self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
        self.p.cliquer("#main .sgd-it", "Reçue sans autorisation")
        self.assertIn(DEMANDER, self.p.texte(DEMANDER))
        self.assertFalse(self.p.evaluer("[...document.querySelectorAll('#main button')].some(b=>/^(Modifier|Supprimer|Régler)/.test(b.textContent.trim()))"))

    def test_autorisee_commentee_et_reglee(self):
        self.ouvrir_la_tache("taches-encours", "Reçue et autorisée")
        self.assertEqual(self.p.evaluer("document.querySelectorAll('.dlg input[maxlength=\"255\"],.dlg select,.dlg textarea').length"), 0)
        self.p.cliquer(".dlg button", "Nouvelle note")
        self.saisir("input[maxlength='64']", "Vu sur place")
        self.assertTrue(self.p.dialogue("Nouvelle note", "OK"))
        self.p.cliquer(".dlg label", "Réglé")
        self.assertTrue(self.p.dialogue("Reçue et autorisée", "OK"))
        self.fenetre_fermee()
        self.assertEqual([x["PROJECTTASKSTATECODE"] for x in self.taches("Reçue et autorisée")], [3])
        self.assertEqual([(n["OWNER"], n["SUBJECT"]) for n in self.taches(table="projecttasknote") if n["PROJECTTASK_ID"] == 9422], [(COMPTES_FICTIFS["collab"]["USERID"], "Vu sur place")])
        self.p.ouvrir_par_le_menu("taches-regle")
        self.assertIn("Reçue et autorisée", self.p.texte("Reçue et autorisée"))


class AutorisationParLeChefDeProjet(_Poste):
    COMPTE, TACHES = "cdp", (tache(9431, "Tâche donnée"),)

    def test_case_non_cochee_d_office_posee_puis_visible_dans_la_fiche(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Tâches")
        self.assertIn("non autorisé", self.p.texte("non autorisé"))
        self.p.cliquer("#main button", "Modifier")
        coche = "window.__geste.trouver('.dlg label',%s).querySelector('input').checked" % json.dumps(CASE)
        self.assertIn(CASE, self.fenetre())
        self.assertFalse(self.p.evaluer(coche))
        self.p.cliquer(".dlg label", CASE)
        self.assertTrue(self.p.dialogue("Edition", "OK"))
        self.fenetre_fermee()
        self.assertEqual([x.get("COLLABAUTORISE") for x in self.taches("Tâche donnée")], [1])
        self.assertNotIn("non autorisé", attendre_que(lambda: self.p.texte("Réglage par le collaborateur"), lambda t: "non autorisé" not in t, 5))


class EssaiDuProfilCollaborateur(_Poste):
    COMPTE = "admin"

    def test_rien_n_est_ecrit(self):
        self.p.essai("collab", STAFF_FH)
        self.nouvelle_depuis_la_liste("Tâche pendant l'essai")
        self.p.dialogue("Nouvelle tâche", "OK")
        self.p.message("essai")
        self.assertEqual(self.taches(), [])


if __name__ == "__main__":
    unittest.main()
