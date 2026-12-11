# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Écriture des heures et des notes de frais par un profil qui n'a pas
le contrôle (spec R9, « droits cohérents dans le menu, les écrans et le serveur ») : le serveur refuse ce que la feuille d'heures, les notes
de frais et leurs analyses ne proposent pas, et accepte ce qu'elles proposent."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import PROJET_FH, STAFF_FH, HEURE_FH, COLLEGUE_FH, HEURE_COLLEGUE_FH

STAFF_CDP, ANCIEN = 9506, 9703                       # fiche du chef de projet ; affaire dont personne ici n'est plus membre
NOTE, NOTE_COLLEGUE, NOTE_ANCIENNE, NOTE_CDP, NOTE_CDP_ANCIENNE = 9821, 9822, 9823, 9824, 9825
BLOQUEE = 9831                                       # inscription de janvier 2026, saisie bloquée jusqu'au 31.01.2026


def note(ident, staff, projet=PROJET_FH):
    return {"ID": ident, "STAFF_ID": staff, "PROJECT_ID": projet, "DATEYEAR": 2026, "DATEMONTH": 2, "DATEDAY": 4, "QUANTITY": 1, "UNITPRICE": 10,
            "COSTCATEGORYGROUP_ID": 9841, "COSTCATEGORY_ID": 9842, "PROJECTCOSTSTATECODE": 0, "ISCHARGEABLE": 1, "ISCHARGED": 0, "ISREFUNDABLE": 1,
            "ISREFUNDED": 0}


def base():
    """Collaborateur, chef de projet et collègue, tous trois membres de l'affaire 88ESS ; une inscription ou une note chacun ; des notes du
    collaborateur et du chef de projet sur une ancienne affaire (88ANC)."""
    b = outillage.base_feuille("collab")
    fiche = outillage.enregistrement(b, "staff", STAFF_FH)
    fiche.update(ISTIMELOGFROZEN=1, TIMELOGFREEZINGDATE="2026-01-31")
    outillage.fiche_liee(b, "cdp", STAFF_CDP, 9556)
    outillage.ajouter(b, "staff", {"ID": COLLEGUE_FH, "INITIALS": "EFC", "ISACTIVE": 1, "PERSON_ID": outillage.PERS_COLLEGUE_FH})
    outillage.ajouter(b, "projectmember", *[{"ID": 9920 + n, "PROJECT_ID": PROJET_FH, "TEAMROLECODE": 12, "RESPCONTACT_ID": p, "CONTACT_ID": p}
                                            for n, p in enumerate((9556, outillage.PERS_COLLEGUE_FH))])
    outillage.ajouter(b, "project", {"ID": ANCIEN, "NUMBER": "88ANC", "TITLE": "Ancienne affaire fictive", "PROJECTSTATECODE": 2})
    outillage.ajouter(b, "projectcostcategorygroup", {"ID": 9851, "PROJECT_ID": ANCIEN, "NAMEFR": "Groupe fictif"})
    outillage.ajouter(b, "projectcostcategory", {"ID": 9852, "PROJECTCOSTCATEGORYGROUP_ID": 9851, "NAMEFR": "Genre fictif"})
    outillage.ajouter(b, "projectcost", note(NOTE, STAFF_FH), note(NOTE_COLLEGUE, COLLEGUE_FH), note(NOTE_ANCIENNE, STAFF_FH, ANCIEN),
                      note(NOTE_CDP, STAFF_CDP), note(NOTE_CDP_ANCIENNE, STAFF_CDP, ANCIEN))
    outillage.inscription(b, HEURE_COLLEGUE_FH, STAFF_ID=COLLEGUE_FH)
    return outillage.inscription(b, BLOQUEE, TIMEYEAR=2026, TIMEMONTH=0, TIMEDAY=15)


class _Ecritures(unittest.TestCase):
    """Serveur, comptes et gestes communs ; DROITS : réglages de Profils et accès, {profil: {droit: niveau}}."""
    DROITS = {}

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=base()).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.collab = cls.nas.compte_actif(cls.adm, "collab", ip="10.0.0.81")
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.82")
        for p, d in cls.DROITS.items():
            cls.nas.donner_droits(cls.adm, p, d)

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def lire(self, t, i):
        """Enregistrement en base (vu par l'administrateur), ou None."""
        return (((self.adm.get("/api/snapshot?t=" + t).json["tables"]).get(t) or {}).get(str(i)) or {}).get("v")

    def ecrire(self, client, t, i, v):
        e = ((self.adm.get("/api/snapshot?t=" + t).json["tables"]).get(t) or {}).get(str(i)) or {}
        return self.nas.commit(client, [{"t": t, "id": i, "bseq": e.get("s") or 0, "val": v}])

    def changer(self, client, t, i, **champs):
        return self.ecrire(client, t, i, dict(self.lire(t, i), **champs))

    def refuse(self, r, t, i, avant):
        self.assertEqual(r.statut, 403, r.texte)
        self.assertEqual(self.lire(t, i), avant)

    def permis(self, r):
        self.assertEqual(r.statut, 200, r.texte)


class NotesDeFraisDUneCollegue(_Ecritures):
    """Droits par défaut, sans le contrôle des frais."""
    def test_chef_de_projet_ne_les_cree_ni_ne_les_modifie_ni_ne_les_supprime(self):
        avant = self.lire("projectcost", NOTE_COLLEGUE)
        self.refuse(self.changer(self.cdp, "projectcost", NOTE_COLLEGUE, UNITPRICE=999), "projectcost", NOTE_COLLEGUE, avant)
        self.refuse(self.ecrire(self.cdp, "projectcost", NOTE_COLLEGUE, None), "projectcost", NOTE_COLLEGUE, avant)
        self.refuse(self.ecrire(self.cdp, "projectcost", 9890, note(9890, COLLEGUE_FH)), "projectcost", 9890, None)

    def test_chef_de_projet_ecrit_les_siennes(self):
        self.permis(self.changer(self.cdp, "projectcost", NOTE_CDP, UNITPRICE=12))
        self.permis(self.ecrire(self.cdp, "projectcost", 9891, note(9891, STAFF_CDP)))
        self.permis(self.ecrire(self.cdp, "projectcost", 9891, None))


class PeriodeBloquee(_Ecritures):
    """« Saisie bloquée jusqu'au 31.01.2026 » sur la fiche du collaborateur : la feuille d'heures n'y laisse rien saisir, modifier ni supprimer."""
    def test_aucune_ecriture_dans_la_periode_bloquee(self):
        avant, libre = self.lire("timelog", BLOQUEE), self.lire("timelog", HEURE_FH)
        self.refuse(self.changer(self.collab, "timelog", BLOQUEE, TIMEPERIOD=9), "timelog", BLOQUEE, avant)
        self.refuse(self.ecrire(self.collab, "timelog", BLOQUEE, None), "timelog", BLOQUEE, avant)
        self.refuse(self.changer(self.collab, "timelog", BLOQUEE, TIMEMONTH=1), "timelog", BLOQUEE, avant)              # en sortir
        janvier = dict(libre, TIMEYEAR=2026, TIMEMONTH=0, TIMEDAY=31)
        self.refuse(self.ecrire(self.collab, "timelog", HEURE_FH, janvier), "timelog", HEURE_FH, libre)                # y entrer
        self.refuse(self.ecrire(self.collab, "timelog", 9892, dict(janvier, ID=9892)), "timelog", 9892, None)

    def test_date_qui_n_en_est_pas_une(self):
        # la page lit ces valeurs comme un jour de la période bloquée (10 ou 31 janvier 2026), ou n'y lit aucune date
        libre = self.lire("timelog", HEURE_FH)
        for a, m, j in ((2026, "0.0", 10), (2026, 0, "10.0"), (2026, 1, -20), (2026, 1, 0), (2027, -12, 10), (2026, None, 10), (2026, 1, 30)):
            d = {"TIMEYEAR": a, "TIMEMONTH": m, "TIMEDAY": j}
            for i in (9895, HEURE_FH):                                                              # nouvelle inscription ; inscription déplacée
                r = self.ecrire(self.collab, "timelog", i, dict(libre, ID=i, **d))
                self.assertEqual((r.statut, "date" in r.texte), (400, True), (d, r.texte))
        self.assertEqual((self.lire("timelog", 9895), self.lire("timelog", HEURE_FH)), (None, libre))

    def test_le_lendemain_de_la_periode_est_libre(self):
        self.permis(self.ecrire(self.collab, "timelog", 9893, dict(self.lire("timelog", HEURE_FH), ID=9893, TIMEYEAR=2026, TIMEMONTH=1, TIMEDAY=1)))


class PeriodeBloqueeEtControle(_Ecritures):
    """Chef de projet qui a le contrôle : dans une période bloquée, l'état et le contenu ne changent plus (règle de l'Analyse des heures) ;
    « facturé » reste possible, la facture est faite après la clôture des heures."""
    @classmethod
    def setUpClass(cls):
        b = outillage.jeu_de_privileges(base(), "4,8;", "cdp")
        cls.nas = outillage.ServeurNAS(base=b).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.83")

    def test_etat_fige_facturation_permise(self):
        avant = self.lire("timelog", BLOQUEE)
        self.refuse(self.changer(self.cdp, "timelog", BLOQUEE, TIMELOGSTATECODE=3), "timelog", BLOQUEE, avant)
        self.permis(self.changer(self.cdp, "timelog", BLOQUEE, ISCHARGED=1, CHARGEDDATE="2026-02-10"))
        self.permis(self.changer(self.cdp, "timelog", HEURE_FH, TIMELOGSTATECODE=3))


class MarquesDeFacturation(_Ecritures):
    """« Facturable », « facturé », « remboursé » : posés par le contrôle, pas par l'auteur des heures ou des frais."""
    def test_l_auteur_ne_change_pas_facturable_ni_facture_sur_ses_heures(self):
        avant = self.lire("timelog", HEURE_FH)
        for champs in ({"ISCHARGEABLE": 0}, {"ISCHARGED": 1}, {"CHARGEDDATE": "2026-12-01"}):
            self.refuse(self.changer(self.collab, "timelog", HEURE_FH, **champs), "timelog", HEURE_FH, avant)
        self.refuse(self.ecrire(self.collab, "timelog", 9894, dict(avant, ID=9894, ISCHARGED=1)), "timelog", 9894, None)
        self.permis(self.changer(self.collab, "timelog", HEURE_FH, DESCRIPTION="texte corrigé"))

    def test_l_auteur_ne_marque_pas_ses_frais_factures_ni_rembourses(self):
        for cl, i in ((self.collab, NOTE), (self.cdp, NOTE_CDP)):
            avant = self.lire("projectcost", i)
            for champs in ({"ISCHARGED": 1}, {"ISREFUNDED": 1}):
                self.refuse(self.changer(cl, "projectcost", i, **champs), "projectcost", i, avant)
        self.permis(self.changer(self.collab, "projectcost", NOTE, ISCHARGEABLE=0, ISREFUNDABLE=0))      # cases de sa fenêtre de saisie

    def test_heures_et_frais_factures_ne_sont_plus_a_l_auteur(self):
        heure, frais = dict(self.lire("timelog", HEURE_FH), ID=9895, ISCHARGED=1), dict(note(9896, STAFF_FH), ISCHARGED=1)
        self.permis(self.ecrire(self.adm, "timelog", 9895, heure))
        self.permis(self.ecrire(self.adm, "projectcost", 9896, frais))
        self.refuse(self.ecrire(self.collab, "timelog", 9895, None), "timelog", 9895, heure)
        self.refuse(self.ecrire(self.collab, "projectcost", 9896, None), "projectcost", 9896, frais)
        self.refuse(self.changer(self.collab, "projectcost", 9896, UNITPRICE=999), "projectcost", 9896, frais)


class HeuresEtFraisDeToutLeBureauEnLecture(_Ecritures):
    """« Heures : toutes », « Notes de frais : toutes » : « ce que la personne voit (elle ne saisit que les siennes) » — sans le contrôle, rien de plus
    à l'écriture."""
    DROITS = {p: {"heures": "toutes", "frais": "tous"} for p in ("collab", "cdp")}

    def test_les_inscriptions_des_collegues_ne_sont_ni_modifiees_ni_supprimees(self):
        for cl in (self.collab, self.cdp):
            for t, i, champ in (("timelog", HEURE_COLLEGUE_FH, "TIMEPERIOD"), ("projectcost", NOTE_COLLEGUE, "UNITPRICE")):
                avant = self.lire(t, i)
                self.refuse(self.changer(cl, t, i, **{champ: 7}), t, i, avant)
                self.refuse(self.ecrire(cl, t, i, None), t, i, avant)

    def test_les_siennes_restent_a_lui(self):
        self.permis(self.changer(self.collab, "timelog", HEURE_FH, TIMEPERIOD=3))
        self.permis(self.changer(self.cdp, "projectcost", NOTE_CDP, UNITPRICE=11))


class HeuresTaguees(_Ecritures):
    """Feuille d'heures ▸ Fonctions ▸ « Taguer les heures » : chacun déclare ses propres heures complètes jusqu'à une date, rien d'autre."""
    def test_chacun_tague_ses_heures(self):
        for cl, i in ((self.collab, STAFF_FH), (self.cdp, STAFF_CDP)):
            self.permis(self.changer(cl, "staff", i, TIMELOGCOMPLETEDDATE="2026-12-06"))
            self.assertEqual(self.lire("staff", i)["TIMELOGCOMPLETEDDATE"], "2026-12-06")
            self.permis(self.changer(cl, "staff", i, TIMELOGCOMPLETEDDATE=None))

    def test_le_reste_de_la_fiche_et_les_fiches_des_collegues_restent_a_l_administrateur(self):
        avant = self.lire("staff", STAFF_FH)
        self.refuse(self.changer(self.collab, "staff", STAFF_FH, TIMELOGCOMPLETEDDATE="2026-12-06", ISTIMELOGFROZEN=0), "staff", STAFF_FH, avant)
        self.refuse(self.ecrire(self.collab, "staff", STAFF_FH, None), "staff", STAFF_FH, avant)
        avant = self.lire("staff", COLLEGUE_FH)
        self.refuse(self.changer(self.cdp, "staff", COLLEGUE_FH, TIMELOGCOMPLETEDDATE="2026-12-06"), "staff", COLLEGUE_FH, avant)


class NotesSurUneAncienneAffaire(_Ecritures):
    """Sa note de frais sur une affaire dont il n'est plus membre (et où il n'a pas d'heures) : l'app la lui montre et la laisse modifier."""
    def servis(self, client, t):
        return set((client.get("/api/snapshot?t=" + t).json["tables"].get(t) or {}))

    def test_de_quoi_la_lire_et_la_corriger(self):
        for t, i in (("project", ANCIEN), ("projectcostcategorygroup", 9851), ("projectcostcategory", 9852)):
            self.assertIn(str(i), self.servis(self.collab, t))

    def test_ne_rend_pas_l_affaire_saisissable_en_heures(self):      # des heures rouvriraient l'affaire au chef de projet (« ses projets »)
        i = 9897
        self.refuse(self.ecrire(self.cdp, "timelog", i, dict(self.lire("timelog", HEURE_FH), ID=i, STAFF_ID=STAFF_CDP, PROJECT_ID=ANCIEN)), "timelog", i, None)

    def test_modifiee_puis_supprimee_par_son_auteur(self):
        for cl, i in ((self.collab, NOTE_ANCIENNE), (self.cdp, NOTE_CDP_ANCIENNE)):
            self.permis(self.changer(cl, "projectcost", i, UNITPRICE=14))
            self.permis(self.ecrire(cl, "projectcost", i, None))
            self.assertIsNone(self.lire("projectcost", i))


if __name__ == "__main__":
    unittest.main()
