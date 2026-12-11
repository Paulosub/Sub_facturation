# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, feuille d'heures d'un chef de projet qui a le contrôle des heures : couture (1) serveur du NAS par HTTP
(copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau.

Spec R9 « Droits cohérents dans le menu, les écrans et le serveur » + contrat d'activation (état d'une inscription changé seulement par le
contrôle des heures, « et le projet dans son périmètre ») : la feuille d'heures ne propose Approuver / Refuser / Réinitialiser que pour des
inscriptions que le serveur laissera changer."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

VACANCES = 9803   # inscription de vacances du chef de projet : sans affaire, donc hors de tout périmètre de projets


APPROBATION = {"Approuver", "Refuser", "Réinitialiser"}


class ChefDeProjetControleurDansSaFeuille(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        base = outillage.inscription(outillage.base_controleur(), VACANCES, PROJECT_ID=None, ISHOLIDAY=1, STARTHOUR=14, ENDHOUR=15,
                                     TIMEPERIOD=1, DESCRIPTION="vacances fictives")
        cls.p = outillage.PosteBureau(base).demarrer("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_inscription_de_son_affaire_avec_approbation(self):
        """Garde : sur son affaire, le serveur le laisse approuver ; la feuille le propose."""
        menu = self.p.menu_de_l_inscription(outillage.HEURE_FH)
        self.assertIsInstance(menu, list, menu)
        self.assertEqual(APPROBATION & set(menu), APPROBATION)

    def test_ses_vacances_sans_approbation(self):
        """Vacances (aucune affaire) : le serveur refuse l'approbation à qui n'a pas « toutes les heures » ; la feuille ne la propose pas."""
        menu = self.p.menu_de_l_inscription(VACANCES)
        self.assertIsInstance(menu, list, menu)
        self.assertEqual(APPROBATION & set(menu), set())


class ChefDeProjetControleurPeriodeBloquee(unittest.TestCase):
    """Saisie bloquée (fiche du collaborateur) : l'inscription s'affiche, ni son état ni son contenu ne changent — règle de l'Analyse des
    heures, et du serveur."""

    @classmethod
    def setUpClass(cls):
        base = outillage.base_controleur()
        outillage.enregistrement(base, "staff", outillage.STAFF_FH).update(ISTIMELOGFROZEN=1, TIMELOGFREEZINGDATE="2099-12-31")
        cls.p = outillage.PosteBureau(base).demarrer("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_inscription_bloquee_sans_approbation(self):
        menu = self.p.menu_de_l_inscription(outillage.HEURE_FH)
        self.assertIsInstance(menu, list, menu)
        self.assertIn("Afficher l’inscription", menu)
        self.assertEqual(APPROBATION & set(menu), set())


class DeplacementsRapproches(unittest.TestCase):
    """Un seul poste, réseau lent : la même inscription glissée deux fois de suite, la seconde avant la réponse à la première."""

    def setUp(self):
        self.p = outillage.PosteBureau(outillage.base_feuille("collab")).demarrer("collab")

    def tearDown(self):
        self.p.arreter()

    def debut(self):
        v = self.p.nas.table(self.p.adm, "timelog")[str(outillage.HEURE_FH)]["v"]
        return v.get("TIMEHOUR1"), v.get("TIMEMINUTE1") or 0

    def test_le_second_deplacement_est_enregistre_sans_conflit(self):
        self.p.ouvrir_par_le_menu("h-saisie")
        self.p.nav.ws.cmd("Network.enable")
        self.p.nav.ws.cmd("Network.emulateNetworkConditions", offline=False, latency=600, downloadThroughput=-1, uploadThroughput=-1)
        h, m = self.debut()
        # deux glissers d'une heure vers le bas, à 0,2 s (rythme de la main) : la première demande est partie, sa réponse n'est pas arrivée
        self.p.geste("""const bloc=()=>document.querySelector('#main .tlb[data-id="%d"]'); await G.attendre(()=>G.visible(bloc()));
          const heure=(bloc().offsetHeight+1)/2;                  /* inscription de deux heures */
          const glisser=()=>{ const b=bloc(), r=b.getBoundingClientRect(), x=r.left+10, y=r.top+8, e=(t,y)=>new MouseEvent(t,{bubbles:true,cancelable:true,button:0,clientX:x,clientY:y});
            b.dispatchEvent(e('mousedown',y)); window.dispatchEvent(e('mousemove',y+heure)); window.dispatchEvent(e('mouseup',y+heure)); };
          glisser(); await new Promise(r=>setTimeout(r,200)); glisser();""" % outillage.HEURE_FH)
        # fenêtre d'observation de 4 s, arrêtée dès que l'app annonce un conflit
        self.assertEqual(outillage.attendre_que(lambda: [x for x in self.p.messages_affiches() if "entre-temps" in x], delai=4), [])
        self.assertEqual(self.debut(), (h + 2, m))


if __name__ == "__main__":
    unittest.main()
