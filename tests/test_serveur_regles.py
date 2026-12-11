# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive). Règles de droits du serveur qui n'avaient aucun test (contrôle du
11.12.2026 : retirées ensemble, la suite passait). Le comportement était déjà juste : chaque test a été vu échouer sur une copie du serveur où
sa règle est retirée. Une classe par sujet ; spec R1 à R5 et R9."""
import hashlib, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage
from outillage import PROJET_FH, STAFF_FH, HEURE_FH

C = outillage.COMPTES_FICTIFS
CACHEE = 9703                                        # affaire où le collaborateur a des heures sans être de l'équipe : hors de « ses projets »
APPROUVEE, REFUSEE, ANCIENNE = 9811, 9812, 9813      # ses inscriptions : approuvée, refusée, sur l'affaire cachée
ENTITE, ADRESSE = 9861, 9862                         # une entreprise de l'annuaire
ENTITE_COLLEGUE, PERS_COLLEGUE, STAFF_COLLEGUE = 9863, 9552, 9503
NAISSANCE, AVS = "1980-01-02", "756.0000.0000.00"    # fictifs


def fiche_de_fichier(projet, nom, contenu=b""):
    """Enregistrement d'un fichier déposé dans une affaire ; contenu : celui dont il cite l'empreinte."""
    dossier = "ProjectDocuments/Documents/%d/Documents/General" % projet
    return {"ID": dossier + "/" + nom, "PROJECT_ID": projet, "DOSSIER": dossier, "NOM": nom, "EXT": nom.rsplit(".", 1)[1],
            "TAILLE": len(contenu), "SHA256": hashlib.sha256(contenu).hexdigest()}


def base():
    """Collaborateur membre de l'affaire 88ESS, qui a aussi une inscription sur une affaire dont il n'est pas (88ANC) ; une collègue, une entreprise."""
    b = outillage.base_feuille("collab")
    outillage.ajouter(b, "project", {"ID": CACHEE, "NUMBER": "88ANC", "TITLE": "Autre affaire fictive", "PROJECTSTATECODE": 2})
    outillage.inscription(b, APPROUVEE, TIMELOGSTATECODE=3)
    outillage.inscription(b, REFUSEE, TIMELOGSTATECODE=1)
    outillage.inscription(b, ANCIENNE, PROJECT_ID=CACHEE)
    outillage.ajouter(b, "projectnote", *[{"ID": i, "PROJECT_ID": p, "TITLE": "Note fictive"} for i, p in ((9871, PROJET_FH), (9872, CACHEE))])
    outillage.ajouter(b, "staff", {"ID": STAFF_COLLEGUE, "INITIALS": "EFC", "ISACTIVE": 1, "PERSON_ID": PERS_COLLEGUE})
    outillage.ajouter(b, "contactowner", {"ID": ENTITE, "NAME1": "Entreprise fictive"},
                      {"ID": ENTITE_COLLEGUE, "NAME1": "Collègue fictive", "BIRTHDAY": NAISSANCE, "SOCIALSECURITYNUMBER": AVS})
    return outillage.ajouter(b, "contact", {"ID": ADRESSE, "CONTACTOWNER_ID": ENTITE, "LOCATION": "Exempleville"},
                             {"ID": PERS_COLLEGUE, "CONTACTOWNER_ID": ENTITE_COLLEGUE})


class _Regles(unittest.TestCase):
    """Serveur, administrateur, collaborateur et chef de projet communs ; DROITS : réglages de Profils et accès, {profil: {droit: niveau}}."""
    DROITS = {}

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base=base()).demarrer()
        cls.adm = cls.nas.admin_fictif()
        cls.collab = cls.nas.compte_actif(cls.adm, "collab", ip="10.0.0.101")
        cls.cdp = cls.nas.compte_actif(cls.adm, "cdp", ip="10.0.0.102")
        for p, d in cls.DROITS.items():
            cls.nas.donner_droits(cls.adm, p, d)

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def lire(self, t, i):
        """Enregistrement en base (vu par l'administrateur), ou None."""
        return (self.nas.table(self.adm, t).get(str(i)) or {}).get("v")

    def ecrire(self, client, t, i, v, bseq=None):
        if bseq is None:
            bseq = (self.nas.table(self.adm, t).get(str(i)) or {}).get("s") or 0
        return self.nas.commit(client, [{"t": t, "id": i, "bseq": bseq, "val": v}])

    def changer(self, client, t, i, **champs):
        return self.ecrire(client, t, i, dict(self.lire(t, i), **champs))

    def refuse(self, client, t, i, v):
        """L'écriture est refusée et la base n'a pas changé."""
        avant = self.lire(t, i)
        r = self.ecrire(client, t, i, v)
        self.assertEqual(r.statut, 403, r.texte)
        self.assertEqual(self.lire(t, i), avant)

    def permis(self, r):
        self.assertEqual(r.statut, 200, r.texte)


class EtatDeSesHeures(_Regles):
    """Approuver, refuser, réinitialiser : le contrôle des heures seulement. Le collaborateur est l'auteur de toutes ces inscriptions."""

    def test_n_approuve_pas_ses_propres_heures(self):
        self.refuse(self.collab, "timelog", HEURE_FH, dict(self.lire("timelog", HEURE_FH), TIMELOGSTATECODE=3))
        self.refuse(self.collab, "timelog", 9890, dict(self.lire("timelog", HEURE_FH), ID=9890, TIMELOGSTATECODE=3))      # ni à la création

    def test_une_inscription_approuvee_n_est_plus_modifiee_ni_rouverte_ni_supprimee(self):
        v = self.lire("timelog", APPROUVEE)
        self.refuse(self.collab, "timelog", APPROUVEE, dict(v, DESCRIPTION="texte changé"))
        self.refuse(self.collab, "timelog", APPROUVEE, dict(v, TIMELOGSTATECODE=0))
        self.refuse(self.collab, "timelog", APPROUVEE, None)

    def test_corrige_une_inscription_refusee(self):
        self.permis(self.changer(self.collab, "timelog", REFUSEE, DESCRIPTION="texte corrigé", TIMELOGSTATECODE=2))


class ContenuDesFichiers(_Regles):
    """Contenu du dépôt, demandé par son empreinte : servi s'il est cité par une donnée que la personne voit, ou déposé par elle."""

    def ranger(self, client, contenu):
        self.permis(client.post("/fichiers/ranger", contenu))
        return hashlib.sha256(contenu).hexdigest()

    def lectures(self, client, sha):
        """Réponses des deux routes qui rendent un contenu par son empreinte."""
        return [client.get(x + "sha=" + sha).statut for x in ("/fichiers/lire?", "/api/file?nom=note.txt&")]

    def test_contenu_cite_par_une_affaire_cachee_comme_absent(self):
        contenu = b"contenu fictif d'une affaire cachee"
        sha, f = self.ranger(self.adm, contenu), fiche_de_fichier(CACHEE, "note.txt", contenu)
        self.permis(self.ecrire(self.adm, "depotfichier", f["ID"], f))
        self.assertEqual(self.nas.client().get("/fichiers/lire?sha=" + sha).statut, 401)
        self.assertEqual(self.lectures(self.collab, sha), [404, 404])
        self.assertEqual(self.lectures(self.adm, sha), [200, 200])

    def test_contenu_jamais_cite_lu_par_son_auteur_seulement(self):
        sha = self.ranger(self.cdp, b"contenu fictif tout juste depose")
        self.assertEqual(self.lectures(self.collab, sha), [404, 404])
        self.assertEqual(self.lectures(self.cdp, sha), [200, 200])

    def test_contenu_cite_par_son_affaire_servi(self):
        contenu = b"contenu fictif de son affaire"
        sha, f = self.ranger(self.adm, contenu), fiche_de_fichier(PROJET_FH, "note.txt", contenu)
        self.permis(self.ecrire(self.adm, "depotfichier", f["ID"], f))
        self.assertEqual(self.lectures(self.collab, sha), [200, 200])


class DepotDeFichiers(_Regles):
    """« Documents : lecture » pour le collaborateur, « dépôt » pour le chef de projet."""
    DROITS = {"collab": {"documents": "lecture"}}

    def test_sans_le_droit_de_depot_rien_n_est_range(self):
        contenu = b"contenu fictif refuse"
        for chemin in ("/fichiers/ranger", "/api/file?nom=note.txt"):
            r = self.collab.post(chemin, contenu)
            self.assertEqual(r.statut, 403, (chemin, r.texte))
        self.assertEqual(self.adm.get("/fichiers/lire?sha=" + hashlib.sha256(contenu).hexdigest()).statut, 404)

    def test_avec_le_droit_le_fichier_est_range(self):
        self.permis(self.cdp.post("/fichiers/ranger", b"contenu fictif admis"))


class AffaireCachee(_Regles):
    """Affaire où le collaborateur a des heures sans être de l'équipe : de quoi lire et corriger ses heures, rien d'autre."""

    def test_l_affaire_est_servie_sans_ses_notes(self):
        self.assertIn(str(CACHEE), self.nas.table(self.collab, "project"))
        self.assertIn(str(ANCIENNE), self.nas.table(self.collab, "timelog"))
        self.assertEqual(set(self.nas.table(self.collab, "projectnote")), {"9871"})                   # celle de son affaire seulement

    def test_une_suppression_n_y_revele_pas_le_nom_du_fichier(self):
        mien, cache = (fiche_de_fichier(p, "Plan.pdf") for p in (PROJET_FH, CACHEE))
        for f in (mien, cache):
            self.permis(self.ecrire(self.adm, "depotfichier", f["ID"], f))
            self.permis(self.ecrire(self.adm, "depotfichier", f["ID"], None))
        servis = lambda cl: (cl.get("/api/changes?since=0").json["tables"].get("depotfichier") or {})
        self.assertEqual(set(servis(self.adm)), {mien["ID"], cache["ID"]})
        self.assertEqual(set(servis(self.collab)), {mien["ID"]})
        self.assertIsNone(servis(self.collab)[mien["ID"]]["v"])


class ConflitEntrePostes(_Regles):
    """Poste en retard (409) : la version du serveur est jointe, sans ce que le profil ne peut pas lire."""

    def test_la_version_jointe_ne_donne_ni_la_naissance_ni_le_numero_avs(self):
        self.permis(self.changer(self.adm, "contactowner", ENTITE_COLLEGUE, NAME1="Collègue renommée"))
        r = self.ecrire(self.cdp, "contactowner", ENTITE_COLLEGUE, {"ID": ENTITE_COLLEGUE, "NAME1": "Autre nom"}, bseq=0)
        self.assertEqual(r.statut, 409, r.texte)
        self.assertEqual(r.json["conflicts"][0]["val"], {"ID": ENTITE_COLLEGUE, "NAME1": "Collègue renommée"})
        self.assertEqual(self.lire("contactowner", ENTITE_COLLEGUE)["BIRTHDAY"], NAISSANCE)           # garde : la donnée existe bien


class IndiceDuPlanning(_Regles):
    """Un indice émis est une archive : personne ne le modifie ni ne le supprime, administrateur compris."""

    def archive(self, sorte, suffixe):
        i = "%d:projet:%s" % (PROJET_FH, suffixe)
        self.permis(self.ecrire(self.adm, "sgplanningarch", i, {"ID": i, "PROJECT_ID": PROJET_FH, "SORTE": sorte, "MOTIF": "motif fictif"}))
        return i

    def test_indice_emis_fige_pour_l_administrateur(self):
        i = self.archive("indice", "i1")
        self.refuse(self.adm, "sgplanningarch", i, dict(self.lire("sgplanningarch", i), MOTIF="autre motif"))
        self.refuse(self.adm, "sgplanningarch", i, dict(self.lire("sgplanningarch", i), SORTE="auto"))
        self.refuse(self.adm, "sgplanningarch", i, None)

    def test_copie_automatique_supprimee(self):
        self.permis(self.ecrire(self.adm, "sgplanningarch", self.archive("auto", "a20261210"), None))


class ReglagesEtSignatures(_Regles):
    DROITS = {"cdp": {"bibliotheque": "ecriture"}}

    def test_un_reglage_du_bureau_reste_a_l_administrateur(self):
        v = {"ID": 9881, "SETTINGNAME": "reglage.fictif", "SETTINGVALUE": "1"}
        for cl in (self.collab, self.cdp):
            self.refuse(cl, "setting", 9881, v)
        self.permis(self.ecrire(self.adm, "setting", 9881, v))
        # le nom envoyé ne fait pas oublier celui du réglage en base
        self.refuse(self.cdp, "setting", 9881, {"ID": 9881, "SETTINGNAME": "ds.tplGroup.fictif", "SETTINGVALUE": "2"})

    def test_le_groupe_de_modeles_par_defaut_suit_le_droit_bibliotheque(self):
        v = {"ID": 9882, "SETTINGNAME": "ds.tplGroup.fictif", "SETTINGVALUE": "1"}
        self.refuse(self.collab, "setting", 9882, v)
        self.permis(self.ecrire(self.cdp, "setting", 9882, v))

    def test_chacun_n_ecrit_que_sa_signature(self):
        signature = lambda cle: (C[cle]["ID"], {"ID": C[cle]["ID"], "PNG": "image fictive"})
        self.refuse(self.collab, "appusersignature", *signature("cdp"))
        self.refuse(self.cdp, "appusersignature", *signature("admin"))
        self.permis(self.ecrire(self.collab, "appusersignature", *signature("collab")))


class CompteBancaire(_Regles):
    """« Contacts : écriture » : l'annuaire se modifie ; un compte bancaire, jamais par un collaborateur (décision du 10.12.2026)."""
    DROITS = {"collab": {"contacts": "ecriture"}}

    def test_le_collaborateur_modifie_l_adresse_pas_le_compte_bancaire(self):
        v = {"ID": 9865, "CONTACTOWNER_ID": ENTITE, "IBAN": "CH00 0000 0000 0000 0000 0"}
        self.permis(self.changer(self.collab, "contact", ADRESSE, LOCATION="Exempleville-Gare"))
        self.refuse(self.collab, "bankaccount", 9865, v)
        self.permis(self.ecrire(self.cdp, "bankaccount", 9865, v))


class CompteModifieParLAdministrateur(unittest.TestCase):
    """Compte désactivé, renommé ou supprimé, puis rétabli : rien de ce qui ouvrait l'app avant ne l'ouvre encore."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()
        cls.adm = cls.nas.admin_fictif()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def ecrire(self, cle, v):
        i = C[cle]["ID"]
        e = self.nas.table(self.adm, "appuser").get(str(i)) or {}
        r = self.nas.commit(self.adm, [{"t": "appuser", "id": i, "bseq": e.get("s") or 0, "val": v}])
        self.assertEqual(r.statut, 200, r.texte)

    def fiche(self, cle):
        return self.nas.table(self.adm, "appuser")[str(C[cle]["ID"])]["v"]

    def connexion(self, cle, ip):
        return self.nas.client(ip=ip).post("/api/login", {"userid": C[cle]["USERID"], "password": C[cle]["mdp"], "override": True}).statut

    def test_desactive_puis_reactive_ni_session_ni_code_d_avant(self):
        cl = self.nas.compte_actif(self.adm, "collab", ip="10.0.0.111")
        code = self.nas.code_activation(self.adm, C["collab"]["ID"])
        v = self.fiche("collab")
        self.assertEqual(cl.get("/api/snapshot?t=project").statut, 200)
        self.ecrire("collab", dict(v, ISENABLED=0))
        self.ecrire("collab", v)
        self.assertEqual(cl.get("/api/snapshot?t=project").statut, 401)
        r = self.nas.client(ip="10.0.0.112").post("/api/activation", {"userid": C["collab"]["USERID"], "code": code, "new": "Nouveau-Banc-2026!",
                                                                      "confirm": "Nouveau-Banc-2026!"})
        self.assertEqual(r.statut, 401, r.texte)
        self.assertEqual(self.connexion("collab", "10.0.0.113"), 200)                                 # son mot de passe, lui, reste le sien

    def test_renomme_ou_supprime_puis_retabli_le_mot_de_passe_d_avant_ne_vaut_plus(self):
        for n, entre_temps in enumerate((lambda v: dict(v, USERID="essai.autre"), lambda v: None)):
            self.nas.compte_actif(self.adm, "cdp", ip="10.0.0.12%d" % n)
            v = self.fiche("cdp")
            self.ecrire("cdp", entre_temps(v))
            self.ecrire("cdp", v)
            self.assertEqual(self.connexion("cdp", "10.0.0.13%d" % n), 401)


class _PosteDuReseau:
    """Frontière du système (réseau) : dans la COPIE du serveur seulement, chaque connexion est vue comme venant d'un poste du bureau, et non de
    la machine elle-même (d'où le relais local transmet)."""

    @staticmethod
    def prelude():
        return ("import socket as _ps\n_pa = _ps.socket.accept\n"
                "def _paccept(self):\n    s, a = _pa(self)\n    return s, ('192.168.1.50', a[1])\n"
                "_ps.socket.accept = _paccept\n")


class ConnexionEnClair(unittest.TestCase):
    """HTTPS réglé, certificat pas encore là : aucun mot de passe ni code n'est accepté en clair depuis le réseau du bureau."""
    HTTPS = {"DELTASUB_TLS_CERT": "/absent/certificat.pem", "DELTASUB_TLS_KEY": "/absent/cle.pem"}

    def serveur(self, **k):
        nas = outillage.ServeurNAS(base="fictive", **k).demarrer()
        self.addCleanup(nas.arreter)
        nas.administrateur(C["admin"]["USERID"], C["admin"]["mdp"])
        return nas

    def connexion(self, nas):
        return nas.client().post("/api/login", {"userid": C["admin"]["USERID"], "password": C["admin"]["mdp"]})

    def test_poste_du_reseau_refuse_meme_avec_le_bon_mot_de_passe(self):
        nas = self.serveur(env=self.HTTPS, reseau=_PosteDuReseau())
        activation = nas.client().post("/api/activation", {"userid": C["collab"]["USERID"], "code": "AAAA-BBBB-CCCC", "new": C["collab"]["mdp"],
                                                           "confirm": C["collab"]["mdp"]})
        for r in (self.connexion(nas), activation):
            self.assertEqual((r.statut, r.json.get("error"), r.entetes.get("set-cookie")), (403, "clair", None), r.texte)

    def test_relais_local_et_serveur_sans_https_admis(self):
        for k in ({"env": self.HTTPS}, {"reseau": _PosteDuReseau()}):
            r = self.connexion(self.serveur(**k))
            self.assertEqual(r.statut, 200, (k, r.texte))


class RelaisOuvertSurInternet(unittest.TestCase):
    """Tailscale Funnel publierait l'app sur internet : tout est refusé, page de connexion et bon mot de passe compris."""

    def test_rien_n_est_servi_par_funnel(self):
        nas = outillage.ServeurNAS(base="fictive").demarrer()
        self.addCleanup(nas.arreter)
        nas.administrateur(C["admin"]["USERID"], C["admin"]["mdp"])
        corps = {"userid": C["admin"]["USERID"], "password": C["admin"]["mdp"]}
        cl, funnel = nas.client(ip="100.64.0.7"), {"Tailscale-Funnel-Request": "?1"}
        for r in (cl.get("/", entetes=funnel), cl.get("/api/ping", entetes=funnel), cl.post("/api/login", corps, entetes=funnel)):
            self.assertEqual((r.statut, r.entetes.get("set-cookie")), (403, None), r.texte[:200])
        self.assertEqual(cl.post("/api/login", corps).statut, 200)                                    # même poste par le VPN : admis


if __name__ == "__main__":
    unittest.main()
