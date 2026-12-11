# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive), et (1)+(3) la page du poste du bureau dans Chrome. Durée d'une session (nas/LISEZMOI.md : « fermée après 12 h sans activité et
24 h au plus ») : les relevés automatiques d'une page laissée ouverte (toutes les 4 à 5 s) ne sont pas une activité de la personne."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class HorlogeReglable:
    """Frontière du système : horloge de la copie du serveur avancée de « heures », sans redémarrage (lue dans un fichier ; placée avant la
    copie du serveur, comme le réseau simulé des relais)."""
    def __init__(self):
        self.fichier = os.path.join(outillage.dossier_temp("sgtests_horloge_"), "avance")
        self.heures(0)

    def heures(self, n):
        with open(self.fichier, "w") as f:
            f.write(str(int(n * 3600)))

    def prelude(self):
        return "import time as _th\n_t0h = _th.time\n_th.time = lambda: _t0h() + int(open(%r).read() or 0)\n" % self.fichier


class SessionSansActivite(unittest.TestCase):
    def setUp(self):
        self.horloge = HorlogeReglable()
        self.nas = outillage.ServeurNAS(base="fictive", reseau=self.horloge).demarrer()
        self.addCleanup(self.nas.arreter)
        self.adm = self.nas.admin_fictif()

    def etat(self):
        r = self.adm.get("/api/session")
        return r.statut, (r.json or {}).get("reason")

    def test_page_laissee_ouverte_fermee_apres_12_h(self):
        for h in range(1, 13):
            self.horloge.heures(h - 0.5)
            for chemin in ("/api/changes?since=0", "/api/kv?since=0", "/api/session"):
                self.assertEqual(self.adm.get(chemin).statut, 200, h)
        self.horloge.heures(12.1)
        self.assertEqual(self.etat(), (401, "expire"))

    def test_poste_utilise_garde_sa_session_24_h_au_plus(self):
        for h in (11, 22):
            self.horloge.heures(h)
            self.assertEqual(self.nas.commit(self.adm, [{"t": "project", "id": h, "val": {"ID": h, "NUMBER": "99T%d" % h}}]).statut, 200)
        self.horloge.heures(23.9)
        self.assertEqual(self.etat(), (200, None))
        self.horloge.heures(24.1)
        self.assertEqual(self.etat(), (401, "expire"))


class PosteLaisseOuvert(unittest.TestCase):
    """Le vrai poste, sans un geste : TOUS les appels que la page fait d'elle-même comptent, quels qu'ils soient."""
    RELEVES = {"/api/changes", "/api/kv", "/api/session"}

    def tour(self):
        """La page a refait ses relevés depuis cet appel → adresses du serveur qu'elle a demandées (décor : savoir quand avancer l'horloge)."""
        self.p.evaluer("performance.clearResourceTimings()")
        lus = lambda: set(self.p.evaluer("performance.getEntriesByType('resource').map(e=>new URL(e.name)).filter(u=>u.origin===location.origin).map(u=>u.pathname)"))
        vus = outillage.attendre_que(lus, lambda v: self.RELEVES <= v, 25)
        self.assertLessEqual(self.RELEVES, vus)
        return vus

    def test_la_page_demande_une_nouvelle_connexion_apres_12_h(self):
        horloge = HorlogeReglable()
        self.p = p = outillage.PosteBureau(reseau=horloge)
        self.addCleanup(p.arreter)
        p.demarrer("collab")
        outillage.attendre_que(self.tour, lambda v: v == self.RELEVES, 60)      # chargements de l'ouverture terminés
        for h in (5, 10):
            horloge.heures(h)
            self.tour()
            self.assertFalse(p.evaluer("window.__geste.affiche('Ouverture de session')"), h)
        horloge.heures(12.2)
        self.assertTrue(p.geste("return !!await G.attendre(()=>G.affiche('Ouverture de session'),20000);"))


if __name__ == "__main__":
    unittest.main()
