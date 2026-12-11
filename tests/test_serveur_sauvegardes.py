# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Copies de sécurité (nas/LISEZMOI.md, « Sauvegardes et restauration ») :
« toutes les heures s'il y a eu des modifications », données de Facturation comprises ; noms sans l'ancien préfixe sur le serveur du
bureau ; fichiers lisibles par le seul compte du serveur."""
import datetime, json, os, sqlite3, stat, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class HorlogeRapide:
    """Frontière du système : dans la copie du serveur seulement, l'attente d'une heure entre deux copies dure un tiers de seconde
    (placé avant la copie du serveur, comme le réseau simulé des relais)."""
    def prelude(self):
        return "import time as _th\n_s0 = _th.sleep\n_th.sleep = lambda n: _s0(0.3 if n == 3600 else n)\n"


class CopieHoraire(unittest.TestCase):
    def setUp(self):
        self.nas = outillage.ServeurNAS(base="fictive", reseau=HorlogeRapide()).demarrer()
        self.addCleanup(self.nas.arreter)
        self.adm = self.nas.admin_fictif()
        self.dos = os.path.join(self.nas.dossier, "sauvegardes")

    def horaires(self):
        return sorted(x for x in os.listdir(self.dos) if x.endswith(".sqlite") and not x.startswith("avant_"))

    def contrats_copies(self):
        """contrats de la dernière copie horaire (None : pas encore de copie lisible)"""
        try:
            c = sqlite3.connect(os.path.join(self.dos, self.horaires()[-1]))
            try:
                r = c.execute("SELECT v FROM kv WHERE k='sa_contrats'").fetchone()
            finally:
                c.close()
            return json.loads(r[0]) if r else None
        except (IndexError, sqlite3.Error):
            return None

    def test_un_contrat_modifie_seul_est_copie(self):
        outillage.attendre(lambda: self.horaires(), 20)                       # copie du démarrage : sans contrat
        for n in (1, 2):
            contrats = [{"id": "C%d" % n, "affaire": "99ESS"}]
            self.nas.deposer_kv(self.adm, "sa_contrats", contrats)
            self.assertEqual(outillage.attendre_que(self.contrats_copies, lambda v: v == contrats, 10), contrats)


    def test_nom_des_copies_et_rotation_des_anciennes(self):
        # nouvelles copies « subgestion_… » ; 48 gardées, les plus récentes d'après leur date, quel que soit leur nom
        anciennes = ["subgestion_20240101_0000.sqlite"] + ["deltasub_20250101_00%02d.sqlite" % n for n in range(50)]
        outillage.attendre(lambda: self.horaires(), 20)
        for x in anciennes:
            open(os.path.join(self.dos, x), "wb").close()
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "C1"}])
        reste = outillage.attendre_que(self.horaires, lambda l: len(l) <= 48, 10)
        neuves = [x for x in reste if x not in anciennes]
        self.assertTrue(neuves and all(x.startswith("subgestion_") for x in neuves), reste)
        self.assertEqual([x for x in reste if x in anciennes], anciennes[-(48 - len(neuves)):])

    def test_l_administrateur_sait_si_la_derniere_copie_a_reussi(self):
        etat = lambda: self.adm.get("/api/sauvegardes").json or {}
        e = outillage.attendre_que(etat, lambda e: e.get("derniere"), 10)
        self.assertIsNone(e["erreur"])
        self.assertEqual(e["derniere"]["nom"], self.horaires()[-1])
        self.assertLess(abs(datetime.datetime.fromisoformat(e["derniere"]["le"]).timestamp() - os.path.getmtime(os.path.join(self.dos, e["derniere"]["nom"]))), 2)
        self.addCleanup(os.chmod, self.dos, 0o755)
        os.chmod(self.dos, 0o555)                                             # dossier impossible à écrire
        self.nas.deposer_kv(self.adm, "sa_contrats", [{"id": "C9"}])
        e = outillage.attendre_que(etat, lambda e: e.get("erreur"), 10)
        self.assertTrue(e["erreur"]["le"])
        self.assertTrue(e["derniere"]["le"])                                  # la dernière réussie reste connue
        os.chmod(self.dos, 0o755)
        self.assertIsNone(outillage.attendre_que(etat, lambda e: not e.get("erreur"), 10)["erreur"])
        col = self.nas.compte_actif(self.adm, "collab", ip="10.0.0.23")
        self.assertEqual(col.get("/api/sauvegardes").statut, 403)


class FichiersLisiblesParLeSeulServeur(unittest.TestCase):
    """La base et ses copies contiennent tout (comptes, données personnelles) : aucun droit pour les autres comptes du NAS."""

    def test_base_copies_et_fichiers_joints(self):
        ancien = os.umask(0o022)                                   # comme dans un conteneur
        self.addCleanup(os.umask, ancien)
        nas = outillage.ServeurNAS(base="fictive").demarrer()
        self.addCleanup(nas.arreter)
        adm = nas.admin_fictif()
        def ouverts():
            """fichiers de données accessibles à un autre compte → noms"""
            out = []
            for d in ("donnees", "sauvegardes"):
                for racine, _, noms in os.walk(os.path.join(nas.dossier, d)):
                    out += [x for x in noms if stat.S_IMODE(os.stat(os.path.join(racine, x)).st_mode) & 0o077]
            return sorted(out)
        self.assertEqual(adm.post("/fichiers/ranger", b"contenu fictif").statut, 200)
        self.assertEqual(adm.post("/api/sauvegarder", {"motif": "essai"}).statut, 200)
        self.assertEqual(ouverts(), [])
        # base et copies écrites par une version d'avant : refermées au démarrage
        for d in ("donnees", "sauvegardes"):
            for x in os.listdir(os.path.join(nas.dossier, d)):
                if x.endswith(".sqlite"):
                    os.chmod(os.path.join(nas.dossier, d, x), 0o644)
        nas.redemarrer()
        self.assertEqual(ouverts(), [])


if __name__ == "__main__":
    unittest.main()
