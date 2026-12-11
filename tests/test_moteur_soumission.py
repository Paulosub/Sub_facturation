# -*- coding: utf-8 -*-
"""Soumission ouverte, en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un Chrome
sans fenêtre, connectée comme un poste du bureau. Règle : une saisie que le serveur n'a pas reçue (réseau coupé, session fermée) est gardée et
part d'elle-même dès qu'il répond, que le document soit resté ouvert ou non ; deux saisies rapprochées du même poste ne sont pas un conflit."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS
SOUM, ENT_A, ENT_B, FICHE_A = 9781, 9782, 9783, 9784
PROJET = outillage.PROJET_CC


def base():
    """Une soumission (CFC 271), deux entreprises fictives ; elle s'ouvre sur Soumissionnaires ▸ Éditer (le suivi des offres). L'entreprise A
    est déjà dans la liste des soumissionnaires de l'affaire, pas l'entreprise B (la fermeture l'y ajoute)."""
    b = outillage.base_controle_des_couts()
    for i, nom in ((ENT_A, "Entreprise fictive A"), (ENT_B, "Entreprise fictive B")):
        outillage.ajouter(b, "contactowner", {"ID": i, "TYPECODE": 0, "NAME1": nom})
        outillage.ajouter(b, "contact", {"ID": i, "CONTACTOWNER_ID": i, "ADDRESSTYPECODE": 1, "LOCATION": "Exempleville"})
    outillage.ajouter(b, "projecttenderer", {"ID": FICHE_A, "PROJECT_ID": PROJET, "BKP": "271", "CONTACT_ID": ENT_A, "ISACCEPTED": 0, "RESPCONTACT_ID": None, "NOTE": None})
    outillage.ajouter(b, "projectmember", {"ID": 9785, "PROJECT_ID": PROJET, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9765, "CONTACT_ID": 9765})
    outillage.ajouter(b, "devisdocument", {"ID": SOUM, "PROJECT_ID": PROJET, "USERID": "essai.admin", "BKP": "271", "AWARDINGTEXT": "Plâtrerie fictive",
                                           "VERSION": "Soumission fictive", "VERSIONNUMBER": 1, "STATECODE": 1})
    outillage.ajouter(b, "soumission", {"ID": SOUM, "DOCUMENT_ID": SOUM, "PROJECT_ID": PROJET, "etape": "B", "dernierNoeud": "SUB", "unites": {},
                                        "entreprises": [{"contactId": ENT_A}, {"contactId": ENT_B}]})
    outillage.enregistrement(b, "soumission", SOUM).pop("ID")           # comme dans l'app : le contenu d'une soumission ne porte pas son numéro
    return outillage.fiche_liee(b, "admin", 9764, 9765)


class SoumissionOuverte(unittest.TestCase):

    def setUp(self):
        self.p = outillage.PosteBureau(base()).demarrer("admin")
        self.p.ouvrir_dans_le_projet("88CCO", "Chantier", "Soumission")
        self.p.cliquer("#main td", "Plâtrerie fictive")
        self.p.geste("await G.trouve('#main button','Soumissions du projet');"
                     " if(!await G.attendre(()=>document.querySelector('#main input[data-sv=relance]'))) throw new Error('suivi des offres');")
        self.p.oublier_les_messages()

    def tearDown(self):
        self.p.arreter()

    # ── gestes et lecture
    def saisir(self, champ, entreprise, jour):
        """Date choisie dans le suivi des offres."""
        self.p.geste("await G.saisir('#main input[data-sv=%s][data-k=\"%d\"]',%s);" % (champ, entreprise, json.dumps(jour)))

    def a_l_ecran(self, champ, entreprise):
        return self.p.evaluer("(document.querySelector('#main input[data-sv=%s][data-k=\"%d\"]')||{}).value||''" % (champ, entreprise))

    def serveur(self, champ, entreprise):
        e = self.p.nas.table(self.p.adm, "soumission")[str(SOUM)]["v"]["entreprises"]
        return ([x for x in e if x["contactId"] == entreprise][0].get("suivi") or {}).get(champ)

    def arrive(self, champ, entreprise, jour):
        """La date finit par arriver sur le serveur."""
        self.assertEqual(outillage.attendre_que(lambda: self.serveur(champ, entreprise), lambda v: v == jour, 12), jour, self.p.messages_affiches())

    def annonce(self, presente):
        """Mention « Pas encore enregistré … » à l'écran."""
        self.assertEqual(outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('Pas encore enregistré')"), lambda v: v == presente, 12), presente)

    def soumissionnaires(self):
        return sorted(e["v"]["CONTACT_ID"] for e in self.p.nas.table(self.p.adm, "projecttenderer").values())

    def verrou(self):
        return self.p.nas.table(self.p.adm, "devisdocument")[str(SOUM)]["v"].get("LOCKUSERID")


class DateTapeeAuClavier(SoumissionOuverte):

    def taper(self, *touches):
        self.p.geste("(await G.attendre(()=>document.querySelector('#main input[data-sv=relance][data-k=\"%d\"]'))).focus();" % ENT_A)
        self.p.nav.frapper(*touches)

    def ordre(self, jour, mois, annee):
        """Chiffres dans l'ordre des cases du champ : celui de la langue de Chrome."""
        return "".join({"day": jour, "month": mois, "year": annee}.get(t, "") for t in self.p.evaluer(
            "new Intl.DateTimeFormat(navigator.language).formatToParts(new Date()).map(x=>x.type)"))

    def test_l_annee_est_tapee_en_entier(self):
        """Le champ donne une date dès le premier chiffre de l'année (0002) : rien n'est enregistré avant la sortie du champ."""
        self.taper(*self.ordre("28", "11", "2026"), "Tab", "Tab")       # le calendrier du champ, puis le champ suivant
        self.arrive("relance", ENT_A, "2026-11-28")
        self.assertEqual(self.a_l_ecran("relance", ENT_A), "2026-11-28")

    def test_deux_dates_tapees_de_suite(self):
        """L'enregistrement de la première ne retire pas le curseur de la seconde."""
        self.taper(*self.ordre("28", "11", "2026"))
        self.p.geste("document.querySelector('#main input[data-sv=relance][data-k=\"%d\"]').focus();" % ENT_B)
        self.p.nav.frapper(*self.ordre("29", "11", "2026"), "Enter")
        self.arrive("relance", ENT_B, "2026-11-29")
        self.arrive("relance", ENT_A, "2026-11-28")

    def test_entree_enregistre(self):
        self.taper(*self.ordre("28", "11", "2026"), "Enter")
        self.arrive("relance", ENT_A, "2026-11-28")

    def test_annee_incomplete_pas_enregistree(self):
        self.taper(*self.ordre("28", "11", "26"), "Enter")
        self.assertIn("Année incomplète", " ".join(outillage.attendre_que(self.p.messages_affiches, bool, 5)))
        self.assertEqual((self.serveur("relance", ENT_A), self.a_l_ecran("relance", ENT_A)), (None, ""))


class SaisieSansReponseDuServeur(SoumissionOuverte):

    def test_reseau_coupe_document_quitte_par_le_menu(self):
        self.p.nav.hors_ligne(True)
        self.saisir("relance", ENT_A, "2026-11-28")
        self.annonce(True)
        self.p.ouvrir_par_le_menu("adr-liste")
        self.p.nav.hors_ligne(False)
        self.arrive("relance", ENT_A, "2026-11-28")
        self.annonce(False)

    def test_reseau_coupe_document_ferme(self):
        """Fermé pendant la coupure : la date part au retour du réseau, avec ce que fait toute fermeture (soumissionnaires de l'affaire, une fois
        chacun ; verrou levé)."""
        self.assertEqual(self.verrou(), "essai.admin")
        self.p.nav.hors_ligne(True)
        self.saisir("relance", ENT_A, "2026-11-28")
        self.annonce(True)
        self.p.cliquer("#main button", "Soumissions du projet")
        self.p.geste("if(!await G.attendre(()=>!document.querySelector('#main input[data-sv]'))) throw new Error('document resté ouvert');")
        self.p.nav.hors_ligne(False)
        self.arrive("relance", ENT_A, "2026-11-28")
        self.annonce(False)
        self.assertEqual((self.soumissionnaires(), self.verrou()), ([ENT_A, ENT_B], None))

    def test_reseau_coupe_document_rouvert_et_complete(self):
        """Fermé puis rouvert après la coupure, avant le relevé suivant : la date est là, la suivante s'y ajoute, rien n'est pris pour un conflit."""
        self.p.nav.hors_ligne(True)
        self.saisir("relance", ENT_A, "2026-11-28")
        self.annonce(True)
        self.p.cliquer("#main button", "Soumissions du projet")
        self.p.geste("if(!await G.attendre(()=>!document.querySelector('#main input[data-sv]'))) throw new Error('document resté ouvert');")
        self.p.evaluer("(DS._polling=true)")                # décor : relevé suspendu, le retour du réseau n'a encore rien renvoyé
        self.p.nav.hors_ligne(False)
        self.p.cliquer("#main td", "Plâtrerie fictive")
        self.p.geste("if(!await G.attendre(()=>document.querySelector('#main input[data-sv=relance]'))) throw new Error('suivi des offres');")
        self.assertEqual(self.a_l_ecran("relance", ENT_A), "2026-11-28")
        self.saisir("relance", ENT_B, "2026-11-29")
        self.p.evaluer("(DS._polling=false,true)")
        self.arrive("relance", ENT_B, "2026-11-29")
        self.assertEqual(self.serveur("relance", ENT_A), "2026-11-28")
        self.annonce(False)
        self.assertEqual([m for m in self.p.messages_affiches() if "entre-temps" in m], [])
        self.assertEqual(self.verrou(), "essai.admin")      # le document est ouvert : son verrou n'est pas levé par la première fermeture

    def test_document_modifie_ailleurs_pendant_l_attente(self):
        """Un autre poste enregistre le même document pendant la coupure : au retour du réseau, la saisie en attente n'est pas remplacée sans un mot et
        n'écrase rien — conflit annoncé, la modification de l'autre poste est gardée."""
        self.p.nav.hors_ligne(True)
        self.saisir("relance", ENT_A, "2026-11-28")
        self.annonce(True)
        e = self.p.nas.table(self.p.adm, "soumission")[str(SOUM)]
        v = dict(e["v"], entreprises=[dict(x, suivi={"invite": "2026-11-02"}) if x["contactId"] == ENT_B else x for x in e["v"]["entreprises"]])
        self.assertEqual(self.p.nas.commit(self.p.adm, [{"t": "soumission", "id": SOUM, "bseq": e["s"], "val": v}]).statut, 200)
        self.p.oublier_les_messages()
        self.p.nav.hors_ligne(False)
        self.assertIn("entre-temps", self.p.message("entre-temps", 15))
        self.annonce(False)
        self.assertEqual((self.serveur("invite", ENT_B), self.serveur("relance", ENT_A)), ("2026-11-02", None))
        self.assertEqual(outillage.attendre_que(lambda: self.a_l_ecran("invite", ENT_B), bool, 10), "2026-11-02")      # version à jour affichée

    def test_session_fermee(self):
        self.p.evaluer("(DS._polling=true)")                # décor : relevé suspendu, la page n'a pas encore vu la fermeture
        r = self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["admin"]["ID"])})
        self.assertEqual(r.statut, 200, r.texte)
        self.saisir("relance", ENT_A, "2026-11-28")
        self.annonce(True)
        self.assertEqual(self.a_l_ecran("relance", ENT_A), "2026-11-28")
        self.p.evaluer("(DS._polling=false,true)")
        self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),10000);"
                     " d.querySelector('input[type=password]').value=%s;"
                     " await G.attendre(()=>[...d.querySelectorAll('button')].some(b=>b.textContent==='OK'&&!b.disabled));"
                     " await G.cliquer('button','OK',d);" % json.dumps(C["admin"]["mdp"]))
        self.arrive("relance", ENT_A, "2026-11-28")
        self.annonce(False)


class SaisiesRapprochees(SoumissionOuverte):

    def test_deux_dates_de_suite_sur_un_reseau_lent(self):
        """Un seul poste : la seconde date est saisie avant que le serveur ait répondu à la première."""
        self.p.nav.ws.cmd("Network.enable")
        self.p.nav.ws.cmd("Network.emulateNetworkConditions", offline=False, latency=600, downloadThroughput=-1, uploadThroughput=-1)
        # 0,2 s entre les deux gestes (rythme de la main) : la première demande est partie, sa réponse n'est pas arrivée
        self.p.geste("const date=(e,j)=>G.saisir('#main input[data-sv=invite][data-k=\"'+e+'\"]',j);"
                     " await date(%d,'2026-11-03'); await new Promise(r=>setTimeout(r,200)); await date(%d,'2026-11-04');" % (ENT_A, ENT_B))
        # fenêtre d'observation de 4 s, arrêtée dès que l'app annonce un conflit
        conflits = lambda: [m for m in self.p.messages_affiches() if "entre-temps" in m]
        self.assertEqual(outillage.attendre_que(conflits, delai=4), [])
        self.assertEqual((self.serveur("invite", ENT_A), self.serveur("invite", ENT_B)), ("2026-11-03", "2026-11-04"))


class ReponsePerduePuisSecondClic(SoumissionOuverte):
    """La création est arrivée au serveur, pas sa réponse : la fenêtre reste ouverte, la personne reclique — une seule soumission est créée."""

    def setUp(self):
        super().setUp()
        self.p.cliquer("#main button", "Soumissions du projet")
        self.p.geste("if(!await G.attendre(()=>!document.querySelector('#main input[data-sv]'))) throw new Error('document resté ouvert');")

    def creees(self):
        """Soumissions et contenus ajoutés à la soumission du départ → [formes]."""
        t = {n: {i: e["v"] for i, e in self.p.nas.table(self.p.adm, n).items() if i != str(SOUM)} for n in ("devisdocument", "soumission")}
        self.assertEqual(set(t["devisdocument"]), set(t["soumission"]))
        return [v.get("mode") for v in t["soumission"].values()]

    def test_nouvelle_soumission_sous_forme_de_descriptif(self):
        for releve in (False, True):
            avant = len(self.creees())
            self.p.cliquer("#main button", "Nouvelle soumission")
            self.p.geste("await G.cliquer('.dlg button','Sous forme de descriptif'); await G.trouve('.dlg','Nouveau document');")
            self.assertEqual(self.p.valider_deux_fois("Nouveau document", "OK", releve), [])
            self.assertEqual(self.creees(), ["descriptif"] * (avant + 1))
            self.p.cliquer("#main button", "Soumissions du projet")

    def test_soumission_dupliquee(self):
        self.p.geste("await G.droit('#main td','Plâtrerie fictive'); await G.cliquer('.menu div','Dupliquer'); await G.trouve('.dlg','Nouveau document');")
        self.assertEqual(self.p.valider_deux_fois("Nouveau document", "OK"), [])
        self.assertEqual(len(self.creees()), 1)


class PrixSaisiHorsReseau(SoumissionOuverte):
    """Comparatif des offres quitté par le menu pendant une coupure : le prix saisi partira de lui-même, le message le dit."""

    def setUp(self):
        super().setUp()
        self.p.cliquer("#main button", "Soumissions du projet")
        self.p.geste("if(!await G.attendre(()=>!document.querySelector('#main input[data-sv]'))) throw new Error('document resté ouvert');")
        self.p.cliquer("#main button", "Fonctions")                 # celui de la liste
        self.p.geste("await G.cliquer('.menu *','Créer un exemple'); await G.cliquer('#main button','Comparatif des offres');"
                     " if(!await G.attendre(()=>document.querySelector('#main input.sgcp-px'),20000)) throw new Error('comparatif des offres');")

    def test_message(self):
        self.p.oublier_les_messages()
        self.p.nav.hors_ligne(True)
        self.p.geste("await G.saisir('#main input.sgcp-px[aria-label^=\"Prix unitaire\"]','77.7');")
        self.p.ouvrir_par_le_menu("adr-liste")
        dit = " ".join(outillage.attendre_que(self.p.messages_affiches, lambda m: any("ne répond pas" in x for x in m), 10))
        self.assertIn("dès qu’il répond", dit)
        self.assertNotIn("non enregistrée :", dit)
        self.p.nav.hors_ligne(False)
        soumissions = lambda: json.dumps([e["v"] for e in self.p.nas.table(self.p.adm, "soumission").values()])
        self.assertIn("77.7", outillage.attendre_que(soumissions, lambda t: "77.7" in t, 15))


if __name__ == "__main__":
    unittest.main()
