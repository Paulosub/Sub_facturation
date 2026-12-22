# -*- coding: utf-8 -*-
"""Fenêtre « Nouvelle saisie » / « Modifier la saisie » de la feuille d'heures, en colonnes (proposition 4 choisie par Paulo le 22.12.2026), en
mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre.

La fenêtre pilote celle du moteur, qu'elle masque : ce qui est choisi à l'écran doit être ce que le serveur reçoit."""
import datetime, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

DEUX, ANCIENNE = 9702, 9802          # seconde affaire (« 88DEU ») et inscription plus ancienne du collaborateur sur elle
G1, G2, A11, A21, A22 = 9851, 9852, 9861, 9862, 9863
PH3, PH5, SP31, SP32 = 9871, 9872, 9881, 9882
NOUVELLE = "await G.double('#main table.g tbody tr td','Total du jour'); const d=await G.trouve('.dlg','Nouvelle saisie');"


def base():
    """base_feuille du collaborateur (inscription de 8 h à 10 h aujourd'hui sur 88ESS) + l'affaire 88DEU : deux groupes d'activités, une phase
    aux deux phases partielles (31 terminée), commentaire et phase obligatoires, une inscription d'il y a dix jours."""
    auj = datetime.date.today(); avant = auj - datetime.timedelta(days=10)
    b = outillage.base_feuille("collab", auj)
    aj = lambda t, **v: outillage.ajouter(b, t, v)
    aj("project", ID=DEUX, NUMBER="88DEU", TITLE="Seconde affaire fictive", PROJECTSTATECODE=2, ISTIMEPHASEMANDATORY=1, ISTIMEDESCMANDATORY=1)
    aj("projectmember", ID=9912, PROJECT_ID=DEUX, TEAMROLECODE=12, RESPCONTACT_ID=outillage.PERS_FH, CONTACT_ID=outillage.PERS_FH)
    aj("projectactivitygroup", ID=G1, PROJECT_ID=DEUX, NAMEFR="Groupe un", SORTORDER=1)
    aj("projectactivitygroup", ID=G2, PROJECT_ID=DEUX, NAMEFR="Groupe deux", SORTORDER=2)
    aj("projectactivity", ID=A11, PROJECTACTIVITYGROUP_ID=G1, NAMEFR="Dessin fictif", SORTORDER=1)
    aj("projectactivity", ID=A21, PROJECTACTIVITYGROUP_ID=G2, NAMEFR="Séance fictive", SORTORDER=1)
    aj("projectactivity", ID=A22, PROJECTACTIVITYGROUP_ID=G2, NAMEFR="Visite fictive", SORTORDER=2)
    aj("projectphase", ID=PH3, PROJECT_ID=DEUX, NUMBER=3, NAMEFR="Étude fictive")
    aj("projectphase", ID=PH5, PROJECT_ID=DEUX, NUMBER=5, NAMEFR="Réalisation fictive")
    aj("projectsubphase", ID=SP31, PROJECTPHASE_ID=PH3, NUMBER=31, NAMEFR="Avant-projet fictif", ISTERMINATED=1)
    aj("projectsubphase", ID=SP32, PROJECTPHASE_ID=PH3, NUMBER=32, NAMEFR="Projet fictif", ISTERMINATED=0)
    return outillage.inscription(b, ANCIENNE, PROJECT_ID=DEUX, ACTIVITYGROUP_ID=G2, ACTIVITY_ID=A22, PHASE_ID=PH3, SUBPHASE_ID=SP32, TIMEYEAR=avant.year,
                                 TIMEMONTH=avant.month - 1, TIMEDAY=avant.day, DESCRIPTION="visite fictive du chantier")


class SaisieEnColonnes(unittest.TestCase):

    def setUp(self):
        self.p = outillage.PosteBureau(base()).demarrer("collab")
        self.addCleanup(self.p.arreter)
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.cliquer("#tools button, #tools .ib, #tools span", "Mois")

    def heures(self):
        return {k: e["v"] for k, e in self.p.nas.table(self.p.adm, "timelog").items()}

    def test_ce_qui_est_choisi_est_ce_que_le_serveur_recoit(self):
        """Nouvelle saisie du jour : à la suite de l'inscription de 8 h à 10 h ; l'affaire trouvée par la recherche reprend la dernière activité
        et la dernière phase de la personne sur elle ; il ne manque que le commentaire ; tout arrive au serveur tel qu'affiché."""
        vu = self.p.geste(NOUVELLE + " const v=k=>d.querySelector('[data-i='+k+']').value, de=v('a'), a=v('b');"
                          " await G.saisir('[data-i=q]','seconde',d); G.touche(d.querySelector('[data-i=q]'),'Enter');"
                          " const m=await G.trouve('.sgsc-m','le commentaire',d); const on=[...d.querySelectorAll('.sgsc-o.on')].map(x=>x.textContent.trim());"
                          " return {de,a,manque:m.textContent,on};")
        self.assertEqual((vu["de"], vu["a"], vu["manque"]), ("10:00", "11:00", "Il manque le commentaire"))
        self.assertEqual([next((x for x in vu["on"] if n in x), None) is not None for n in ("88DEU", "Visite fictive", "Projet fictif")], [True] * 3, vu["on"])
        self.p.geste("const d=await G.trouve('.dlg','Nouvelle saisie'); await G.saisir('[data-i=du]','1h30',d); await G.cliquer('.sgsc-o','Séance fictive',d);"
                     " await G.saisir('[data-i=com]','séance fictive des tests',d);")
        self.assertTrue(self.p.dialogue("Nouvelle saisie", "Enregistrer"))
        self.p.message("Inscription enregistrée")
        neuves = [v for k, v in self.heures().items() if int(k) not in (outillage.HEURE_FH, ANCIENNE)]
        self.assertEqual(len(neuves), 1, neuves)
        attendu = dict(PROJECT_ID=DEUX, ACTIVITYGROUP_ID=G2, ACTIVITY_ID=A21, PHASE_ID=PH3, SUBPHASE_ID=SP32, TIMEHOUR1=10, TIMEMINUTE1=0, TIMEHOUR2=11,
                       TIMEMINUTE2=30, TIMEPERIOD=1.5, DESCRIPTION="séance fictive des tests", ISHOLIDAY=0, TIMELOGSTATECODE=0, STAFF_ID=outillage.STAFF_FH)
        self.assertEqual({k: neuves[0].get(k) for k in attendu}, attendu)

    def test_commentaire_obligatoire_et_chevauchement_annonces(self):
        """Champ obligatoire manquant ou heures déjà saisies : le pied le dit, « Enregistrer » n'enregistre rien et la fenêtre reste ouverte.
        Une phase terminée ne se choisit pas."""
        self.p.geste(NOUVELLE + " await G.cliquer('.sgsc-o','88DEU',d); await G.cliquer('.btn','Enregistrer',d);")
        self.p.message("commentaire est obligatoire")
        vu = self.p.geste("const d=await G.trouve('.dlg','Nouvelle saisie'); await G.cliquer('.sgsc-o','Avant-projet fictif',d); const ph=d.querySelector('[data-c=ph].on').textContent;"
                          " await G.saisir('[data-i=com]','texte',d); await G.saisir('[data-i=a]','9:00',d); const m=d.querySelector('.sgsc-m').textContent; await G.cliquer('.btn','Enregistrer',d); return [ph,m];")
        self.assertIn("Projet fictif", vu[0])
        self.assertEqual(vu[1], "Déjà saisi de 08:00 à 10:00")
        self.p.message("chevauchent")
        self.assertTrue(self.p.geste("return !!await G.trouve('.dlg','Nouvelle saisie');"))
        self.assertEqual(len(self.heures()), 2)

    def test_vacances(self):
        """Vacances : plus d'affaire, d'activité ni de phase à l'écran, et rien de cela n'est envoyé."""
        colonnes = self.p.geste(NOUVELLE + " await G.cliquer('button','Vacances',d); return [...d.querySelectorAll('[data-col]')].filter(G.visible).map(x=>x.dataset.col);")
        self.assertEqual(colonnes, ["com"])
        self.assertTrue(self.p.dialogue("Nouvelle saisie", "Enregistrer"))
        self.p.message("Inscription enregistrée")
        neuve = [v for k, v in self.heures().items() if int(k) not in (outillage.HEURE_FH, ANCIENNE)][0]
        self.assertEqual({k: neuve.get(k) for k in ("ISHOLIDAY", "PROJECT_ID", "ACTIVITY_ID", "PHASE_ID")}, {"ISHOLIDAY": 1, "PROJECT_ID": None, "ACTIVITY_ID": None, "PHASE_ID": None})


if __name__ == "__main__":
    unittest.main()
