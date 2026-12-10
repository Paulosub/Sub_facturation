# -*- coding: utf-8 -*-
"""Tâches ouvertes dans SUBGestion 3, en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app
dans un Chrome sans fenêtre, connectée comme un poste du bureau. Tout par des gestes (menu de gauche) et ce que la page affiche.

Spec R9 « cohérents dans le menu, les écrans » + une seule règle dans toute l'app (commentaire de sgTacheOuverte / sgTacheReglee, sg3.js :
« tâche d'un projet en cours ; ouverte = en traitement ; la date de réglage n'entre pas en compte » ; CLAUDE.md, « Tâche ouverte /
réglée ») : une tâche « en traitement » d'un projet en cours, attribuée à l'utilisateur, figure dans la liste Tâches ▸ En cours ; elle est
donc comptée partout de la même façon — pastille du menu, Cockpit (« Mes tâches à exécuter »), vue d'ensemble Projets — même si une date
de réglage a été saisie sans que son état change : aussi dans la tuile « Tâches » de la page du projet (« 1 ouverte sur 1 ») et dans la
colonne « Délai » de la liste (délai passé = en rouge, comme les chiffres « En retard »)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

TACHE, SUJET = 9851, "Tâche fictive en traitement"
DELAI, DELAI_AFFICHE = "2026-01-30", "30.01.2026"     # délai passé : la tâche, ouverte, est en retard
ROUGE_CHARTE = "rgb(189, 30, 66)"                   # #BD1E42, rouge de la charte (états)


def base_tache_datee():
    """Base de la feuille de l'administrateur (membre lié, affaire fictive en cours dont il est collaborateur) et une tâche « en
    traitement » qui lui est attribuée, avec une date de réglage saisie (état inchangé)."""
    return outillage.ajouter(outillage.base_feuille("admin"), "projecttask", {
        "ID": TACHE, "PROJECT_ID": outillage.PROJET_FH, "STAFF_ID": outillage.STAFF_FH, "SUBJECT": SUJET, "PROJECTTASKSTATECODE": 1,
        "ISURGENT": 0, "STARTDATE": "2026-01-05", "DEADLINE": DELAI, "DONEDATE": "2026-02-02"})


class TacheEnTraitementCompteePartout(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(base_tache_datee()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def ouvrir_projets(self):
        """Clic sur le nom du chapitre Projets : sa vue d'ensemble, entrées du menu dépliées."""
        self.p.cliquer("#nx-nav .nx-gt", "Projets")

    def test_la_liste_des_taches_en_cours_la_montre(self):
        """Référence : la liste Tâches ▸ En cours (celle qu'ouvrent la pastille et les chiffres)."""
        self.p.ouvrir_par_le_menu("taches-encours")
        self.assertIn(SUJET, self.p.texte(SUJET))

    def test_la_pastille_du_menu_la_compte(self):
        self.ouvrir_projets()
        vu = outillage.attendre_que(lambda: self.p.evaluer(
            "[...document.querySelectorAll('#nx-nav .nx-sgt[data-sg=\"projets:Tâches\"] .sg-pt.v')].map(e=>e.textContent).join('')"),
            lambda t: t, 10)
        self.assertEqual(vu, "1")

    def test_le_cockpit_la_montre_dans_mes_taches_a_executer(self):
        self.p.ouvrir_par_le_menu("nx-home")
        carte = outillage.attendre_que(lambda: self.p.evaluer(
            "([...document.querySelectorAll('#main .nx-card')].find(c=>/Mes tâches à exécuter/.test(c.innerText))||{}).innerText||''"),
            lambda t: SUJET in t, 10)
        self.assertIn(SUJET, carte)

    def test_la_vue_d_ensemble_projets_la_compte_en_cours(self):
        self.ouvrir_projets()
        vu = outillage.attendre_que(lambda: self.p.evaluer(
            "[...document.querySelectorAll('#main .sg-pv-tk .pts .sg-pt.v')].map(e=>e.textContent).join('')"),
            lambda t: t and t != "0", 10)
        self.assertEqual(vu, "1")

    def test_la_liste_des_taches_en_cours_marque_son_delai_passe_en_rouge(self):
        self.p.ouvrir_par_le_menu("taches-encours")
        self.p.texte(SUJET)
        couleur = outillage.attendre_que(lambda: self.p.evaluer(
            "(()=>{ const tr=[...document.querySelectorAll('#main tbody tr')].find(r=>r.innerText.includes(%r)); if(!tr) return '';"
            " const e=[...tr.querySelectorAll('td, td *')].filter(x=>x.textContent.trim()===%r).pop(); return e?getComputedStyle(e).color:''; })()"
            % (SUJET, DELAI_AFFICHE)), lambda t: t, 10)
        self.assertEqual(couleur, ROUGE_CHARTE)

    def test_la_page_du_projet_la_compte_ouverte_dans_la_tuile_taches(self):
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.cliquer("#main tr[data-go]", "88ESS")
        self.p.geste("const h=await G.trouve('#main .sg-pgrp-h','Suivi du projet'); if(h.getAttribute('aria-expanded')!=='true') h.click();")
        # la tuile affiche le chiffre en grand, puis son libellé en petit : lus séparément
        vu = outillage.attendre_que(lambda: self.p.evaluer(
            "(()=>{ const e=document.querySelector('#main .sg-tile[data-dom=\"Tâches\"] .nb'); if(!e) return '';"
            " return [...e.children].map(x=>x.textContent.trim()).join(' | '); })()"),
            lambda t: t, 10)
        self.assertEqual(vu, "1 | ouverte sur 1")


if __name__ == "__main__":
    unittest.main()
