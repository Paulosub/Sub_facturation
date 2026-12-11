# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Demandes qui se croisent pendant un changement de mot de passe ou une
activation (calcul d'empreinte : quelques dixièmes de seconde). Contrat (activation.md) : mot de passe changé = toutes les autres sessions du
compte fermées, l'ancien ne sert plus ; code d'activation à usage unique ; code annulé = refusé ; un nouveau code remplace le précédent.
Plusieurs essais à des décalages différents : la course ne tombe pas toujours au même instant."""
import os, sys, threading, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

ANCIEN, NEUF, AUTRE = "Pluie-Verte-2026", "Neige-Bleue-2026", "Sable-Clair-2026"
DECALAGES = (0.1, 0.15, 0.2, 0.25)


class _Croisees(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def compte(self):
        """Compte fictif neuf et adresses à lui (les échecs sont comptés par compte et par adresse) → (ID, nom, adresse, autre adresse)."""
        type(self).n += 1
        n, u = self.n, "essai.croise%d" % self.n
        return self.nas.creer_compte(self.adm, u, "Essai Croisé %d" % n, "C%d" % n), u, "10.0.2.%d" % n, "10.0.3.%d" % n

    def ensemble(self, *demandes):
        """demandes = [(décalage en secondes, fonction)] lancées en même temps → leurs résultats, dans l'ordre."""
        out = [None] * len(demandes)
        def faire(k, attente, f):
            time.sleep(attente)                                     # décalage du croisement simulé, pas une attente de résultat
            out[k] = f()
        fils = [threading.Thread(target=faire, args=(k, a, f)) for k, (a, f) in enumerate(demandes)]
        for t in fils:
            t.start()
        for t in fils:
            t.join()
        return out

    def ouverte(self, client):
        return client.get("/api/session").statut == 200


class ChangementDeMotDePasse(_Croisees):
    def test_l_ancien_mot_de_passe_n_ouvre_aucune_session_qui_survive(self):
        for d in DECALAGES:
            i, u, ip, ip2 = self.compte()
            titulaire, tiers = self.nas.activer(u, self.nas.code_activation(self.adm, i), ANCIEN, ip=ip), self.nas.client(ip=ip2)
            change, _ = self.ensemble((0, lambda: titulaire.post("/api/password", {"old": ANCIEN, "new": NEUF, "confirm": NEUF})),
                                      (d, lambda: tiers.post("/api/login", {"userid": u, "password": ANCIEN, "override": True})))
            if change.statut == 200:
                self.assertEqual((self.ouverte(titulaire), self.ouverte(tiers)), (True, False), d)

    def test_activation_l_ancien_mot_de_passe_n_ouvre_aucune_session_qui_survive(self):
        for d in DECALAGES:
            i, u, ip, ip2 = self.compte()
            self.nas.activer(u, self.nas.code_activation(self.adm, i), ANCIEN, ip=ip)
            code, tiers, titulaire = self.nas.code_activation(self.adm, i), self.nas.client(ip=ip2), self.nas.client(ip=ip)
            active, _ = self.ensemble((0, lambda: titulaire.post("/api/activation", {"userid": u, "code": code, "new": NEUF, "confirm": NEUF})),
                                      (d, lambda: tiers.post("/api/login", {"userid": u, "password": ANCIEN, "override": True})))
            self.assertEqual(active.statut, 200, active.texte)
            self.assertEqual((self.ouverte(titulaire), self.ouverte(tiers)), (True, False), d)


class CodeDActivation(_Croisees):
    def activer(self, u, code, mdp, ip):
        cl = self.nas.client(ip=ip)
        return lambda: (cl.post("/api/activation", {"userid": u, "code": code, "new": mdp, "confirm": mdp}), cl)

    def test_un_code_envoye_deux_fois_en_meme_temps_ne_sert_qu_une_fois(self):
        for d in (0, 0.1, 0.2):
            i, u, ip, ip2 = self.compte()
            code = self.nas.code_activation(self.adm, i)
            R = self.ensemble((0, self.activer(u, code, NEUF, ip)), (d, self.activer(u, code, AUTRE, ip2)))
            self.assertEqual(sorted(r.statut for r, _ in R), [200, 401], d)
            self.assertEqual([self.ouverte(cl) for _, cl in R], [r.statut == 200 for r, _ in R], d)

    def test_code_annule_pendant_son_emploi(self):
        # l'administrateur lit « annulé » : le code n'a donc pas servi
        for d in DECALAGES:
            i, u, ip, _ = self.compte()
            code = self.nas.code_activation(self.adm, i)
            (r, cl), a = self.ensemble((0, self.activer(u, code, NEUF, ip)),
                                       (d, lambda: self.adm.post("/api/activation/annuler", {"appuser_id": str(i)})))
            self.assertEqual((r.statut, self.ouverte(cl)), (401, False) if a.json["annule"] else (200, True), d)

    def test_nouveau_code_cree_pendant_l_emploi_de_l_ancien_reste_valable(self):
        for d in (0, 0.05, 0.1):
            i, u, ip, ip2 = self.compte()
            code = self.nas.code_activation(self.adm, i)
            _, neuf = self.ensemble((0, self.activer(u, code, NEUF, ip)), (d, lambda: self.nas.code_activation(self.adm, i)))
            r, _ = self.activer(u, neuf, AUTRE, ip2)()
            self.assertEqual(r.statut, 200, (d, r.texte))


if __name__ == "__main__":
    unittest.main()
