# -*- coding: utf-8 -*-
"""Nouvelle affaire créée dans la Liste des affaires : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un
Chrome sans fenêtre. Une affaire créée doit pouvoir recevoir des heures : phases et activités du dossier standard du bureau posées à la création."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def base():
    """Base de la feuille d'heures du collaborateur + le dossier standard du bureau (fictif) : deux phases, une phase partielle, deux groupes d'activités."""
    b = outillage.base_feuille("collab")
    outillage.ajouter(b, "phase", {"ID": 1, "NUMBER": 3, "NAMEFR": "Étude fictive"}, {"ID": 2, "NUMBER": 5, "NAMEFR": "Réalisation fictive"})
    outillage.ajouter(b, "subphase", {"ID": 11, "PHASE_ID": 1, "NUMBER": 31, "NAMEFR": "Avant-projet fictif"})
    outillage.ajouter(b, "activitygroup", {"ID": 21, "NAMEFR": "Affaire", "SORTORDER": 0}, {"ID": 22, "NAMEFR": "Séance", "SORTORDER": 1})
    outillage.ajouter(b, "activity", {"ID": 31, "ACTIVITYGROUP_ID": 21, "NAMEFR": "Projet", "SORTORDER": 0},
                      {"ID": 32, "ACTIVITYGROUP_ID": 21, "NAMEFR": "Maquette", "SORTORDER": 1}, {"ID": 33, "ACTIVITYGROUP_ID": 22, "NAMEFR": "Réunion", "SORTORDER": 0})
    return b


class NouvelleAffaire(unittest.TestCase):
    NUMERO = "98ESS"

    def creer_puis_saisir(self, cle):
        """« cle » crée l'affaire et y coche le collaborateur ; celui-ci y saisit une heure → les inscriptions du serveur sur cette affaire."""
        p = outillage.PosteBureau(base()).demarrer()
        self.addCleanup(p.arreter)
        if cle == "cdp":
            p.compte("cdp", "cdp")
            p.nas.donner_droits(p.adm, "cdp", {"projets_voir": "tous", "projets_modifier": "tous"})
        p.compte("collab", "collab")
        p.connecter(cle)
        p.ouvrir_par_le_menu("affd-gestion")
        p.cliquer("#main button", "Nouveau projet")
        p.geste("const d=await G.trouve('.dlg','Créer l’affaire'); await G.saisir('[data-k=NUMBER]','%s',d); await G.saisir('[data-k=TITLE]','Villa fictive',d);"
                " await G.saisir('[data-k=PROJECTSTATECODE]','2',d); const c=await G.attendre(()=>[...d.querySelectorAll('[data-sec] label, [data-sec] button')].find(x=>/EFH/.test(x.textContent)));"
                " const i=c.querySelector('input')||c; if(!i.checked) i.click(); await G.cliquer('button','Créer l’affaire',d);" % self.NUMERO)
        self.assertIn("Affaire enregistrée", p.message("Affaire enregistrée", 20))
        p.connecter("collab")
        p.ouvrir_par_la_recherche("Saisie de temps rapide")
        choix = p.geste("const d=await G.trouve('.dlg','Commentaire'), S=[...d.querySelectorAll('select')], P=S.find(s=>[...s.options].some(o=>/%s/.test(o.textContent)));"
                        " P.value=[...P.options].find(o=>/%s/.test(o.textContent)).value; P.dispatchEvent(new Event('change',{bubbles:true}));"
                        " const L=S.slice(S.indexOf(P)+1).map(s=>[...s.options].filter(o=>o.value).map(o=>o.textContent));"
                        " S.slice(S.indexOf(P)+1).forEach(s=>{ const o=[...s.options].find(x=>x.value); if(o){ s.value=o.value; s.dispatchEvent(new Event('change',{bubbles:true})); } });"
                        " const t=[...d.querySelectorAll('input[type=time]')]; t[0].value='18:00'; t[1].value='19:00'; t.forEach(x=>x.dispatchEvent(new Event('change',{bubbles:true})));"
                        " d.querySelector('textarea,input[placeholder^=Ce]').value='essai'; return L;" % (self.NUMERO, self.NUMERO))
        p.dialogue("Commentaire", "Enregistrer")
        p.message("enregistrées sur", 10)
        pid = next(x["v"]["ID"] for x in p.nas.table(p.adm, "project").values() if x["v"]["NUMBER"] == self.NUMERO)
        return choix, [x["v"] for x in p.nas.table(p.adm, "timelog").values() if x["v"]["PROJECT_ID"] == pid]

    def verifier(self, cle):
        choix, heures = self.creer_puis_saisir(cle)
        self.assertEqual(choix[0], ["Affaire › Projet", "Affaire › Maquette"])
        self.assertEqual(choix[1], ["Étude fictive › Avant-projet fictif", "Réalisation fictive"])
        self.assertEqual([h["TIMEPERIOD"] for h in heures], [1])

    def test_creee_par_l_administrateur_le_collaborateur_y_saisit_ses_heures(self):
        self.verifier("admin")

    def test_creee_par_un_chef_de_projet(self):
        self.verifier("cdp")


class ReponsePerduePuisSecondClic(unittest.TestCase):
    """La création est arrivée au serveur, pas sa réponse : la fenêtre reste ouverte avec « serveur injoignable », la personne reclique — rien n'est créé deux fois."""

    @classmethod
    def setUpClass(cls):
        b = base()
        outillage.fiche_liee(b, "admin", 9508, 9558)
        outillage.ajouter(b, "projectmember", {"ID": 9912, "PROJECT_ID": outillage.PROJET_FH, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9558, "CONTACT_ID": 9558})
        cls.p = outillage.PosteBureau(b).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def compte(self, *tables):
        return [len(self.p.nas.table(self.p.adm, t)) for t in tables]

    def deux_clics(self, titre, bouton, releve):
        self.assertEqual(self.p.valider_deux_fois(titre, bouton, releve), [])

    def creer_l_affaire(self, numero, releve):
        T = ("project", "projectphase", "projectsubphase", "projectactivitygroup", "projectactivity", "projectmember")
        self.p.ouvrir_par_le_menu("affd-gestion")
        avant = self.compte(*T)
        self.p.cliquer("#main button", "Nouveau projet")
        self.p.geste("const d=await G.trouve('.dlg','Créer l’affaire'); await G.saisir('[data-k=NUMBER]','%s',d); await G.saisir('[data-k=TITLE]','Villa fictive',d);"
                     " const c=await G.attendre(()=>[...d.querySelectorAll('[data-sec] label, [data-sec] button')].find(x=>/EFH/.test(x.textContent)));"
                     " const i=c.querySelector('input')||c; if(!i.checked) i.click();" % numero)
        self.deux_clics("Créer l’affaire", "Créer l’affaire", releve)
        return [n - a for n, a in zip(self.compte(*T), avant)]

    def test_nouvelle_affaire(self):
        self.assertEqual(self.creer_l_affaire("98UNE", False), [1, 2, 1, 1, 2, 1])
        self.assertEqual(self.creer_l_affaire("98DEU", True), [1, 2, 1, 1, 2, 1])

    def test_nouveau_pv_mo(self):
        T = ("meeting", "meetingsequence", "meetingitem")
        for n, releve in enumerate((False, True), 1):
            self.p.ouvrir_dans_le_projet("88ESS", "Projet", "PV MO")
            avant = self.compte(*T)
            self.p.geste("const npm=()=>[...document.querySelectorAll('#main [data-a=npm]')].find(G.visible);"      # la page rouvre le dernier PV : retour à la liste
                         " (await G.insister(npm,()=>{ const b=G.trouver('#main [data-a=liste]','Liste'); if(b) b.click(); })).click();")
            self.p.geste("const d=await G.trouve('.dlg','Nouveau PV MO'); await G.saisir('[data-k=ph]','%d',d);" % (30 + n))
            self.deux_clics("Nouveau PV MO", "OK", releve)
            self.assertEqual([x - a for x, a in zip(self.compte(*T), avant)], [1, 1, 7])            # sept rubriques types

    def test_nouvel_engagement(self):
        T = ("staff", "contactowner", "contact", "sgcontrattravail")
        self.p.ouvrir_par_le_menu("nx-contrats-travail")
        avant = self.compte(*T)
        self.p.cliquer("#main button", "Nouvel engagement")
        self.p.geste("const d=await G.trouve('.dlg','Enregistrer'); for(const [k,v] of [['nom','Fictive'],['prenom','Essai'],['DEBUT','2026-12-01'],['SALAIRE','5000']]) await G.saisir('[data-k='+k+']',v,d);")
        self.deux_clics("Nouveau contrat de travail", "Enregistrer", False)
        self.assertEqual([x - a for x, a in zip(self.compte(*T), avant)], [1, 1, 2, 1])

    def test_nouvelle_rubrique_d_un_pv_mo(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Projet", "PV MO")
        self.p.geste("const npm=()=>[...document.querySelectorAll('#main [data-a=npm]')].find(G.visible);"
                     " (await G.insister(npm,()=>{ const b=G.trouver('#main [data-a=liste]','Liste'); if(b) b.click(); })).click();"
                     " const d=await G.trouve('.dlg','Nouveau PV MO'); await G.saisir('[data-k=ph]','41',d); await G.cliquer('button','OK',d);"
                     " (await G.attendre(()=>[...document.querySelectorAll('#main [data-a=addrub]')].find(G.visible))).click();"
                     " await G.trouve('.dlg','Nouvelle rubrique'); await G.saisir('.dlg [data-k=t]','Rubrique fictive');")
        avant = self.compte("meetingitem")
        self.deux_clics("Nouvelle rubrique", "OK", False)
        self.assertEqual(self.compte("meetingitem")[0] - avant[0], 1)

    def test_apport_de_projet_puis_versement(self):
        self.p.ouvrir_par_le_menu("nx-apports")
        self.p.cliquer("#main button", "Nouvel apport")
        self.p.geste("const d=await G.trouve('.dlg','Nouvel apport'); for(const k of ['STAFF_ID','PROJECT_ID']){ const s=d.querySelector('[data-k='+k+']');"
                     " await G.saisir('[data-k='+k+']',[...s.options].map(o=>o.value).find(Boolean),d); }")
        self.deux_clics("Nouvel apport", "Enregistrer", True)
        self.p.cliquer("#main button", "Nouveau versement")
        self.p.geste("const d=await G.trouve('.dlg','Nouveau versement'), s=d.querySelector('[data-k=STAFF_ID]');"
                     " await G.saisir('[data-k=STAFF_ID]',[...s.options].map(o=>o.value).find(Boolean),d); await G.saisir('[data-k=MONTANT]','250',d);")
        self.deux_clics("Nouveau versement", "Enregistrer", True)
        self.assertEqual(sorted(x["v"]["TYPE"] for x in self.p.nas.table(self.p.adm, "sgapport").values()), ["apport", "versement"])

    def test_nouveau_contrat_d_entreprise(self):
        """Pas de fenêtre ici : le bouton de la liste crée le contrat et l'ouvre."""
        for n, releve in enumerate((False, True), 1):
            self.p.ouvrir_dans_le_projet("88ESS", "Chantier", "Contrats d’entreprise")
            self.p.geste("await G.insister(()=>G.trouver('#main [data-a=new]',''),()=>{ const b=G.trouver('#main button','Contrats du projet'); if(b) b.click(); });")
            self.p.oublier_les_messages()
            self.p.perdre_une_reponse()
            self.p.cliquer("#main [data-a=new]", "")
            self.assertIn("injoignable", self.p.message("injoignable"))
            if releve:
                self.p.relever()
            self.p.oublier_les_messages()
            self.p.cliquer("#main [data-a=new]", "")
            self.p.geste("await G.trouve('#main button','Contrats du projet');")
            self.p.evaluer("(DS._polling=false,true)")
            self.assertEqual([m for m in self.p.messages_affiches() if "autre poste" in m or "non créé" in m], [])
            self.assertEqual(self.compte("sgcontratent"), [n])


class AffaireDejaCreeeSansActivite(unittest.TestCase):
    """Affaire créée avant cette règle, sans phase ni activité : « Éditer l'affaire » ▸ Enregistrer les pose, une seule fois."""

    def test_enregistrer_pose_le_dossier_standard_une_seule_fois(self):
        p = outillage.PosteBureau(base()).demarrer("admin")
        self.addCleanup(p.arreter)
        noms = lambda: sorted(x["v"]["NAMEFR"] for x in p.nas.table(p.adm, "projectactivity").values())
        for _ in range(2):
            p.ouvrir_par_le_menu("affd-gestion")
            p.cliquer("#main td", "88ESS")
            p.oublier_les_messages()
            p.cliquer("#main button", "Éditer le projet")
            self.assertTrue(p.dialogue("88ESS", "Enregistrer"))
            self.assertIn("Affaire enregistrée", p.message("Affaire enregistrée", 20))
            self.assertEqual(noms(), ["Maquette", "Projet"])


if __name__ == "__main__":
    unittest.main()
