# -*- coding: utf-8 -*-
"""Écrans de la coquille qui enregistrent d'eux-mêmes, en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) +
couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Règle commune : à un seul poste, aucune saisie n'est perdue —
ni quand deux modifications se suivent avant la réponse du serveur, ni quand le serveur ne répond pas (réseau coupé, session fermée) : elle reste à
l'écran, l'app dit « Pas encore enregistré », et elle part d'elle-même. « Modifié sur un autre poste » n'est dit que si c'est vrai."""
import datetime, json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C, AN = outillage.COMPTES_FICTIFS, datetime.date.today().year
P, P_NUM = outillage.PROJET_FH, "88ESS"


class Envois(unittest.TestCase):
    """Poste du bureau ouvert une fois par classe ; chaque test part d'un réseau normal."""
    TABLES, COMPTE = {}, "admin"

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille(cls.COMPTE)
        for t, recs in cls.TABLES.items():
            outillage.ajouter(b, t, *recs)
        cls.p = outillage.PosteBureau(b).demarrer(cls.COMPTE)

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def setUp(self):
        self.reseau(False)
        self.p.ralentir(0)
        self.p.oublier_les_messages()

    # ── le serveur ne répond plus, ou tard
    def reseau(self, coupe):
        self.p.nav.hors_ligne(coupe)

    def fermer_la_session(self):
        self.p.evaluer("(DS._polling=true)")      # décor : relevé suspendu, la page n'a pas encore vu la fermeture
        r = self.p.adm.post("/api/sessions/reject", {"appuser_id": str(C["admin"]["ID"])})
        self.assertEqual(r.statut, 200, r.texte)

    def se_reconnecter(self):
        self.p.evaluer("(DS._polling=false,true)")
        self.p.geste("const d=await G.attendre(()=>G.trouver('.dlg','Ouverture de session'),10000);"
                     " d.querySelector('input[type=password]').value=%s;"
                     " await G.attendre(()=>[...d.querySelectorAll('button')].some(b=>b.textContent==='OK'&&!b.disabled));"
                     " await G.cliquer('button','OK',d);" % json.dumps(C["admin"]["mdp"]))

    # ── gestes du clavier
    def ordre(self, jour, mois, annee):
        """Chiffres dans l'ordre des cases du champ date : celui de la langue de Chrome."""
        return "".join({"day": jour, "month": mois, "year": annee}.get(t, "") for t in self.p.evaluer(
            "new Intl.DateTimeFormat(navigator.language).formatToParts(new Date()).map(x=>x.type)"))

    # ── ce que le serveur a, ce que l'app dit
    def table(self, nom):
        return {k: e["v"] for k, e in self.p.nas.table(self.p.adm, nom).items()}

    def attendre_serveur(self, lire, attendu, delai=12):
        self.assertEqual(outillage.attendre_que(lire, lambda v: v == attendu, delai), attendu)

    def annonce(self, presente):
        """Mention « Pas encore enregistré … » à l'écran."""
        vu = outillage.attendre_que(lambda: self.p.evaluer("window.__geste.affiche('Pas encore enregistré')"), lambda v: v == presente, 12)
        self.assertEqual(vu, presente)

    def sans_faux_conflit(self):
        self.assertEqual([m for m in self.p.messages_affiches() if "autre poste" in m], [])

    def jamais_dit_enregistre(self):
        """Absence : après un conflit ou un refus, « Modifications enregistrées » ne vient pas."""
        # la page se recharge d'elle-même quand les droits ont changé : plus de gestes, donc plus de messages relevés
        dits = lambda: self.p.evaluer("window.__geste?window.__geste.messages.filter(m=>m.includes('Modifications enregistrées')):[]")
        self.assertEqual(outillage.attendre_que(dits, bool, 5), [])

    def autre_poste(self, table, ident, **champs):
        e = self.p.nas.table(self.p.adm, table)[str(ident)]
        r = self.p.nas.commit(self.p.adm, [{"t": table, "id": str(ident), "bseq": e["s"], "val": dict(e["v"], **champs)}])
        self.assertEqual(r.statut, 200, r.texte)

    def page_a_jour(self, table, ident):
        """Décor : la page a relevé la version du serveur."""
        s = self.p.nas.table(self.p.adm, table)[str(ident)]["s"]
        self.p.geste("if(!await G.attendre(()=>((DS.S[%s]||{})[%s]||0)>=%d,12000)) throw new Error('relevé');" % (json.dumps(table), json.dumps(str(ident)), s))


# ───────────────────────────── page du projet ▸ Chantier ▸ Contrats d'entreprise ─────────────────────────────
CONTRAT_ENT = "%s:ce1" % P


class ContratDEntreprise(Envois):
    TABLES = {"sgcontratent": [{"ID": CONTRAT_ENT, "PROJECT_ID": P, "N": 1, "CFC": "271", "LOT": "Plâtrerie fictive", "CONTACT_ID": None,
                                "ETAT": "brouillon", "DATE": "2026-11-02", "GENRE": "Prix unitaires", "POSITIONS": [{"id": "p1", "cfc": "271",
                                "lib": "Plâtrerie fictive", "ouv": "", "brut": 1000}], "CONDITIONS": [], "HT": 1000, "TVA": 8.1, "REMARQUE": "en ligne",
                                "AVENANTS": [], "TEXTE": []}]}
    CHAMP = "#main [data-f=REMARQUE]"

    def ouvrir(self):
        self.p.ouvrir_dans_le_projet(P_NUM, "Chantier", "Contrats d’entreprise")
        self.p.geste("await G.insister(()=>[...document.querySelectorAll('%s')].find(G.visible),()=>{ const t=G.trouver('#main tr[data-id] td','Plâtrerie'); if(t) t.click(); });"
                     % self.CHAMP)

    def ecrire(self, texte):
        self.p.geste("await G.saisir('%s',%s);" % (self.CHAMP, json.dumps(texte)))

    def remarque(self):
        return self.table("sgcontratent")[CONTRAT_ENT]["REMARQUE"]

    def test_saisie_sans_reseau_gardee_puis_envoyee_meme_fiche_quittee(self):
        self.ouvrir()
        self.reseau(True)
        self.ecrire("hors ligne 1")
        self.annonce(True)
        self.p.ouvrir_par_le_menu("nx-mesprojets")                  # la fiche est quittée avant le retour du réseau
        self.reseau(False)
        self.attendre_serveur(self.remarque, "hors ligne 1")
        self.annonce(False)
        self.ouvrir()
        self.assertEqual(self.p.evaluer("document.querySelector('%s').value" % self.CHAMP), "hors ligne 1")
        self.sans_faux_conflit()

    def test_session_fermee_la_saisie_part_apres_la_reconnexion(self):
        self.ouvrir()
        self.fermer_la_session()
        self.ecrire("session fermée")
        self.annonce(True)
        self.se_reconnecter()
        self.attendre_serveur(self.remarque, "session fermée")
        self.annonce(False)
        self.sans_faux_conflit()

    def test_modifie_entre_temps_ailleurs_rien_n_est_ecrase_et_c_est_dit(self):
        self.ouvrir()
        self.reseau(True)
        self.ecrire("saisie de ce poste")
        self.annonce(True)
        self.autre_poste("sgcontratent", CONTRAT_ENT, REMARQUE="saisie de l'autre poste")
        self.reseau(False)
        self.assertIn("autre poste", self.p.message("autre poste", 15))
        self.annonce(False)
        self.assertEqual(self.remarque(), "saisie de l'autre poste")
        self.jamais_dit_enregistre()

    def test_fermer_la_page_aussitot_apres_une_saisie_pose_la_question_et_l_envoie(self):
        self.ouvrir()
        self.ecrire("tapé puis fermé")
        # ce que fait le navigateur quand on ferme ou recharge l'onglet : la page retient-elle la fermeture ?
        self.assertTrue(self.p.evaluer("(()=>{ const e=new Event('beforeunload',{cancelable:true}); window.dispatchEvent(e); return e.defaultPrevented; })()"))
        self.attendre_serveur(self.remarque, "tapé puis fermé")


class SeDeconnecterAuRetourDuReseau(Envois):
    """Réseau revenu, relevé suivant pas encore fait : la saisie gardée part avant la fermeture de la session, comme l'app l'annonce."""
    TABLES = ContratDEntreprise.TABLES
    CHAMP, ouvrir, ecrire, remarque = ContratDEntreprise.CHAMP, ContratDEntreprise.ouvrir, ContratDEntreprise.ecrire, ContratDEntreprise.remarque

    def test_la_saisie_part_avant_la_fermeture(self):
        self.ouvrir()
        self.reseau(True)
        self.ecrire("avant déconnexion")
        self.annonce(True)
        self.p.evaluer("(DS._polling=true)")                        # décor : le relevé suivant n'est pas encore venu
        self.reseau(False)
        self.p.cliquer("#nx-side button", "Se déconnecter")
        self.p.cliquer(".menu div", "Se déconnecter")
        self.assertTrue(self.p.dialogue("Fermer la session", "Se déconnecter"))
        titre = lambda: self.p.nav.evaluer("document.title+(document.body&&document.body.innerText.includes('les perdre')?' PERDRE':'')")
        self.assertIn("Connexion", outillage.attendre_que(titre, lambda t: "Connexion" in (t or "") or "PERDRE" in (t or ""), 20))
        self.assertEqual(self.remarque(), "avant déconnexion")


class DroitRetirePendantLaCoupure(Envois):
    """La saisie gardée pendant une coupure est refusée au retour : la personne a perdu son droit entre-temps."""
    COMPTE = "cdp"
    TABLES = ContratDEntreprise.TABLES
    CHAMP, ouvrir, ecrire, remarque = ContratDEntreprise.CHAMP, ContratDEntreprise.ouvrir, ContratDEntreprise.ecrire, ContratDEntreprise.remarque

    def test_le_refus_est_dit_pas_la_reussite(self):
        self.ouvrir()
        self.p.evaluer("(DS._polling=true)")      # décor : relevé suspendu, la page garde ses droits d'avant jusqu'à la réponse du serveur
        self.reseau(True)
        self.ecrire("refusée")
        self.annonce(True)
        self.p.nas.donner_droits(self.p.adm, "cdp", {"chantier": "lecture"})
        self.reseau(False)
        self.p.evaluer("(DS._polling=false,true)")
        self.annonce(False)
        self.jamais_dit_enregistre()
        self.assertEqual(self.remarque(), "en ligne")


# ───────────────────────────── page du projet ▸ Faisabilité ▸ Parcelle & règlements ─────────────────────────────
class ParcelleEtReglements(Envois):
    TABLES = {"sgfaisa": [{"ID": str(P), "PROJECT_ID": P, "PARCELLE": {}, "SOURCES": [], "CONCLUSION": "", "CONTRAINTES": [
        {"ID": i, "THEME": "zone", "TITRE": "Contrainte fictive " + i, "REGLE": "", "REPONSE": r, "STATUT": "a_traiter"}
        for i, r in (("c1", "Un"), ("c2", "Deux"), ("c3", "Trois"))]}]}

    def setUp(self):
        super().setUp()
        v = self.table("sgfaisa")[str(P)]
        if self.serveur() != ["Un", "Deux", "Trois"]:               # laissé par le test précédent
            self.autre_poste("sgfaisa", P, CONTRAINTES=[dict(c, REPONSE=r) for c, r in zip(v["CONTRAINTES"], ("Un", "Deux", "Trois"))])
            self.page_a_jour("sgfaisa", P)
        self.p.ouvrir_dans_le_projet(P_NUM, "Faisabilité", "Parcelle & règlements")
        self.assertEqual(outillage.attendre_que(self.ecran, lambda v: v == ["Un", "Deux", "Trois"], 12), ["Un", "Deux", "Trois"])

    def ecran(self):
        return self.p.evaluer("[...document.querySelectorAll('#main textarea[data-k=REPONSE]')].map(t=>t.value)")

    def serveur(self):
        return [c["REPONSE"] for c in self.table("sgfaisa")[str(P)]["CONTRAINTES"]]

    def test_deux_reponses_de_suite_sont_toutes_les_deux_enregistrees(self):
        self.p.ralentir(500)                                          # la seconde part avant la réponse à la première
        self.p.geste("await G.saisir('#main textarea[data-cid=c1]','Alpha'); await G.saisir('#main textarea[data-cid=c2]','Beta');")
        self.attendre_serveur(self.serveur, ["Alpha", "Beta", "Trois"])
        self.sans_faux_conflit()
        self.assertEqual(self.ecran(), ["Alpha", "Beta", "Trois"])

    def test_reponse_sans_reseau_gardee_et_envoyee_ecran_quitte(self):
        self.reseau(True)
        self.p.geste("await G.saisir('#main textarea[data-cid=c1]','Hors ligne');")
        self.annonce(True)
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.reseau(False)
        self.attendre_serveur(self.serveur, ["Hors ligne", "Deux", "Trois"])
        self.annonce(False)

    def test_reponse_session_fermee_part_apres_la_reconnexion(self):
        self.fermer_la_session()
        self.p.geste("await G.saisir('#main textarea[data-cid=c3]','Gamma');")
        self.annonce(True)
        self.se_reconnecter()
        self.attendre_serveur(self.serveur, ["Un", "Deux", "Gamma"])
        self.annonce(False)


# ───────────────────────────── page du projet ▸ Chantier ▸ Conditions générales ─────────────────────────────
class ConditionsGenerales(Envois):
    TABLES = {"sgcgprojet": [{"ID": str(P), "PROJECT_ID": P, "entete": {"g1": P_NUM}, "MODIFIE": "2026-11-02 10:00:00", "PAR": "",
                              "blocs": [{"id": "l1", "t": "txt", "x": "Ligne fictive"}, {"id": "l2", "t": "txt", "x": "Autre ligne fictive"}]}]}

    def ouvrir(self):
        self.p.ouvrir_dans_le_projet(P_NUM, "Chantier", "Conditions générales")
        self.p.geste("if(!await G.attendre(()=>G.trouver('#main .sgdp-l[data-id=l1]'),15000)) throw new Error('feuille');")

    def ecrire(self, texte):
        self.p.geste("const e=await G.trouve('#main .sgdp-l[data-id=l1]'); e.focus(); e.textContent=%s; e.dispatchEvent(new InputEvent('input',{bubbles:true}));"
                     % json.dumps(texte))

    def ecran(self):
        return self.p.evaluer("(document.querySelector('#main .sgdp-l[data-id=l1]')||{}).textContent")

    def lignes(self):
        return [b["x"] for b in self.table("sgcgprojet")[str(P)]["blocs"]]

    def test_saisie_sans_reseau_gardee_puis_envoyee(self):
        self.ouvrir()
        self.reseau(True)
        self.ecrire("Texte hors ligne")
        self.annonce(True)
        self.reseau(False)
        self.attendre_serveur(self.lignes, ["Texte hors ligne", "Autre ligne fictive"])
        self.annonce(False)
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.ouvrir()
        self.assertEqual(self.ecran(), "Texte hors ligne")
        self.sans_faux_conflit()

    def test_session_fermee_la_saisie_reste_et_part_apres_la_reconnexion(self):
        self.ouvrir()
        self.fermer_la_session()
        self.ecrire("Texte session fermée")
        self.annonce(True)
        self.assertEqual(self.ecran(), "Texte session fermée")
        self.se_reconnecter()
        self.attendre_serveur(self.lignes, ["Texte session fermée", "Autre ligne fictive"])
        self.sans_faux_conflit()

    def test_modifiees_ailleurs_la_version_a_jour_est_affichee(self):
        self.ouvrir()
        self.p.evaluer("(DS._polling=true)")      # décor : relevé suspendu, la page ne sait pas encore
        self.autre_poste("sgcgprojet", P, 
                         blocs=[{"id": "l1", "t": "txt", "x": "Texte de l'autre poste"}, {"id": "l2", "t": "txt", "x": "Autre ligne fictive"}])
        self.ecrire("Texte de ce poste")
        self.assertIn("autre poste", self.p.message("autre poste", 15))
        self.p.evaluer("(DS._polling=false,true)")
        self.assertEqual(outillage.attendre_que(self.ecran, lambda t: t == "Texte de l'autre poste", 8), "Texte de l'autre poste")
        self.assertEqual(self.lignes(), ["Texte de l'autre poste", "Autre ligne fictive"])


# ───────────────────────────── Ressources humaines ▸ Coût de revient ─────────────────────────────
class CoutDeRevient(Envois):
    CLE = "staff:%d" % outillage.STAFF_FH
    DEPART = {"ID": CLE, "STAFF_ID": outillage.STAFF_FH, "SALAIRE": 5000, "MOIS": 13, "OCC": 100, "VAC": 5, "ABS": 5, "PROD": 75, "DIRECTS": 0}
    TABLES = {"sgcoutrevient": [dict(DEPART)]}

    def setUp(self):
        super().setUp()
        self.autre_poste("sgcoutrevient", self.CLE, **self.DEPART)
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.page_a_jour("sgcoutrevient", self.CLE)
        self.p.ouvrir_par_le_menu("nx-coutrevient")
        self.p.cliquer("#main button", "Collaborateurs")
        self.p.geste("await G.trouve('#main [data-s][data-k=SALAIRE]');")

    def valeurs(self):
        v = self.table("sgcoutrevient")[self.CLE]
        return {k: v[k] for k in ("SALAIRE", "MOIS", "OCC", "VAC")}

    def ecran(self, k):
        return self.p.evaluer("document.querySelector('#main [data-s][data-k=%s]').value" % k)

    def test_saisie_au_clavier_de_champ_en_champ(self):
        """Valeur, Tab, valeur, Tab… comme dans un tableur : chaque valeur est enregistrée et le curseur reste dans le tableau."""
        ws = self.p.nav.ws
        self.p.geste("(await G.trouve('#main [data-s][data-k=SALAIRE]')).select();")
        for v in ("6000", "12", "80", "6"):
            ws.cmd("Input.insertText", text=v)
            for t in ("rawKeyDown", "keyUp"):
                ws.cmd("Input.dispatchKeyEvent", type=t, key="Tab", code="Tab", windowsVirtualKeyCode=9)
            # la personne voit le curseur dans le champ suivant avant de taper
            self.p.geste("await G.attendre(()=>document.activeElement.matches('#main input[data-s]'),1500);")
        self.attendre_serveur(self.valeurs, {"SALAIRE": 6000, "MOIS": 12, "OCC": 80, "VAC": 6})
        self.assertEqual(self.p.evaluer("document.activeElement.dataset.k"), "ABS")

    def test_deux_champs_avant_la_reponse_du_serveur(self):
        self.p.ralentir(400)
        self.p.geste("await G.saisir('#main [data-s][data-k=MOIS]','12'); await G.saisir('#main [data-s][data-k=VAC]','6');")
        self.attendre_serveur(self.valeurs, {"SALAIRE": 5000, "MOIS": 12, "OCC": 100, "VAC": 6})
        self.sans_faux_conflit()
        self.assertEqual((self.ecran("MOIS"), self.ecran("VAC")), ("12", "6"))

    def test_saisie_sans_reseau_gardee_et_envoyee(self):
        self.reseau(True)
        self.p.geste("await G.saisir('#main [data-s][data-k=SALAIRE]','7000');")
        self.annonce(True)
        self.reseau(False)
        self.attendre_serveur(self.valeurs, {"SALAIRE": 7000, "MOIS": 13, "OCC": 100, "VAC": 5})
        self.annonce(False)
        self.p.geste("await G.saisir('#main [data-s][data-k=MOIS]','12');")
        self.attendre_serveur(self.valeurs, {"SALAIRE": 7000, "MOIS": 12, "OCC": 100, "VAC": 5})
        self.assertEqual(self.ecran("SALAIRE"), "7000")

    def test_parametres_du_bureau_deux_champs_de_suite(self):
        self.p.cliquer("#main button", "Paramètres")
        self.p.ralentir(400)
        self.p.geste("await G.saisir('#main [data-ch=avs]','5.5'); await G.saisir('#main [data-ch=lpp]','7.5');")
        lire = lambda: {k: v for k, v in (self.table("sgcoutrevient").get("param") or {"CHARGES": {}})["CHARGES"].items() if k in ("avs", "lpp")}
        self.attendre_serveur(lire, {"avs": 5.5, "lpp": 7.5})
        self.sans_faux_conflit()


# ───────────────────────────── Ressources humaines ▸ Heures dues et vacances ─────────────────────────────
MEMBRES = [9521, 9522, 9523, 9524]


class HeuresDues(Envois):
    """Taux d'occupation et dates de naissance, saisis de suite au clavier (vraies touches, vrais clics)."""
    TABLES = {"contactowner": [{"ID": i + 100, "TYPECODE": 1, "NAME1": "Fictive %d" % i, "NAME2": "Essai"} for i in MEMBRES],
              "contact": [{"ID": i + 200, "CONTACTOWNER_ID": i + 100} for i in MEMBRES],
              "staff": [{"ID": i, "INITIALS": "F%d" % (i - 9520), "ISACTIVE": 1, "SORTORDER": i, "PERSON_ID": i + 200, "JOININGDATE": "2020-01-01"} for i in MEMBRES]}

    def setUp(self):
        super().setUp()
        for i in MEMBRES:
            if self.naissance(i):                                   # laissée par le test précédent
                self.autre_poste("contactowner", i + 100, BIRTHDAY=None)
                self.page_a_jour("contactowner", i + 100)
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.ouvrir_par_le_menu("nx-cct")
        self.p.geste("await G.trouve('#main [data-occ=\"%d\"]');" % MEMBRES[0])

    def souris(self, sel, fois=1):
        """Vrai clic (bouton enfoncé, puis relâché 80 ms plus tard) au milieu de l'élément ; fois=3 : tout le champ est choisi."""
        x, y = self.p.evaluer("(()=>{ const e=document.querySelector(%s); e.scrollIntoView({block:'nearest'}); const b=e.getBoundingClientRect();"
                              " return [b.left+Math.min(b.width/2,20),b.top+b.height/2]; })()" % json.dumps(sel))
        for n in range(1, fois + 1):
            self.p.nav.ws.cmd("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=n)
            self.p.evaluer("new Promise(r=>setTimeout(r,80,true))")     # rythme de la main
            self.p.nav.ws.cmd("Input.dispatchMouseEvent", type="mouseReleased", x=x, y=y, button="left", buttons=0, clickCount=n)

    def taux(self):
        t = self.table("sgcoutrevient")
        return [(t.get("staff:%d" % i) or {}).get("OCC") for i in MEMBRES]

    def naissance(self, i):
        return self.table("contactowner")[str(i + 100)].get("BIRTHDAY")

    def taper_les_taux(self, *taux):
        for i, t in zip(MEMBRES, taux):
            self.souris('#main [data-occ="%d"]' % i, 3)
            self.p.nav.frapper(*str(t), rythme=0.12)
        self.p.nav.frapper("Tab", rythme=0.12)

    def test_de_champ_en_champ_avec_la_touche_tab(self):
        """Taux, Tab, naissance (trois cases et le calendrier), Tab : chaque valeur est enregistrée entière et le curseur avance."""
        i = MEMBRES[0]
        self.p.geste("const e=await G.trouve('#main [data-occ=\"%d\"]'); e.focus(); e.select();" % i)
        self.p.nav.frapper("6", "5", "Tab")
        self.p.nav.frapper(*self.ordre("15", "03", "1985"))
        self.assertEqual(self.p.evaluer("document.activeElement.dataset.nais"), str(i))
        self.p.nav.frapper("Tab", "Tab")
        self.attendre_serveur(lambda: (self.taux()[0], self.naissance(i)), (65, "1985-03-15"))
        self.assertIn(self.p.evaluer("document.activeElement.tagName"), ("INPUT", "BUTTON"))
        self.assertEqual(self.p.evaluer("document.querySelector('#main [data-nais=\"%d\"]').value" % i), "1985-03-15")

    def test_date_de_naissance_corrigee_au_clavier(self):
        i = MEMBRES[1]
        self.autre_poste("contactowner", i + 100, BIRTHDAY="1980-05-06")
        self.page_a_jour("contactowner", i + 100)
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.ouvrir_par_le_menu("nx-cct")
        self.p.geste("(await G.trouve('#main [data-nais=\"%d\"]')).focus();" % i)
        self.p.nav.frapper(*self.ordre("15", "03", "1985"), "Enter")
        self.attendre_serveur(lambda: self.naissance(i), "1985-03-15")
        self.p.geste("(await G.trouve('#main [data-nais=\"%d\"]')).focus();" % i)
        self.p.nav.frapper(*self.ordre("15", "03", "19"), "Enter")
        self.assertIn("Date incomplète", self.p.message("Date incomplète", 5))
        self.assertEqual(self.p.evaluer("document.querySelector('#main [data-nais=\"%d\"]').value" % i), "1985-03-15")
        self.assertEqual(self.naissance(i), "1985-03-15")

    def test_appliquer_aussitot_apres_avoir_tape_un_taux(self):
        """Le clic sur « Appliquer » quitte le champ : il agit, et avec le taux qu'on vient de taper."""
        dues = lambda: sum(v["TARGETHOURS%d" % m] for v in self.table("stafftargettime").values()
                           if v["STAFF_ID"] == MEMBRES[3] and v["TARGETTIMEYEAR"] == AN for m in range(12))
        self.p.geste("const e=await G.trouve('#main [data-occ=\"%d\"]'); e.closest('tr').querySelector('button').click();" % MEMBRES[3])
        self.assertIn("1 collaborateur(s)", self.p.message("1 collaborateur(s)", 10))
        plein = dues()                                              # à 100 %, le taux d'office
        self.souris('#main [data-occ="%d"]' % MEMBRES[3], 3)
        self.p.nav.frapper("5", "0", rythme=0.12)
        self.p.evaluer("(document.querySelector('#main [data-occ=\"%d\"]').closest('tr').querySelector('button').id='appliquer-essai')" % MEMBRES[3])
        self.souris("#appliquer-essai")
        self.assertAlmostEqual(outillage.attendre_que(dues, lambda h: h < plein * 0.6, 10), plein / 2, delta=1)

    def test_taux_tapes_de_suite_sur_une_liaison_lente(self):
        self.p.ralentir(400)
        self.taper_les_taux(69, 70, 71)
        self.attendre_serveur(lambda: self.taux()[:3], [69, 70, 71])
        self.sans_faux_conflit()

    def test_un_taux_puis_un_autre_ecran_l_app_y_reste(self):
        self.p.ralentir(300)
        self.souris('#main [data-occ="%d"]' % MEMBRES[0], 3)
        self.p.nav.frapper("5", "5", rythme=0.12)
        self.souris('#nx-nav [data-go="nx-contrats-travail"]')
        ecran = lambda: self.p.titre()
        self.assertEqual(outillage.attendre_que(ecran, lambda t: t == "Contrats de travail", 5), "Contrats de travail")
        self.attendre_serveur(lambda: self.taux()[0], 55)
        self.assertEqual(outillage.attendre_que(ecran, lambda t: t != "Contrats de travail", 2), "Contrats de travail")


# ───────────────────────────── dates tapées au clavier ─────────────────────────────
DEVIS = 9761
REMARQUE = "Ce devis correspond aux plans datés du [date à compléter]."


class DatesTapeesAuClavier(Envois):
    """Une date tapée chiffre par chiffre est enregistrée une fois, entière, et le curseur ne quitte pas le champ avant la fin."""
    TABLES = {"costestimatedocument": [{"ID": DEVIS, "PROJECT_ID": P, "VERSION": "Devis fictif", "VERSIONNUMBER": 1, "STATECODE": 1, "CHANGEDDATE": "2026-11-02"}],
              "costestimate": [{"ID": DEVIS, "positions": [], "ouvrages": [], "reglages": {}, "remarques": [{"nom": "Réserves", "texte": REMARQUE}]}]}

    def devis(self):
        return self.table("costestimate")[str(DEVIS)]

    def test_date_des_plans_d_un_devis(self):
        self.p.ouvrir_dans_le_projet(P_NUM, "Chantier", "Devis général")
        self.p.geste("await G.insister(()=>G.trouver('#main button','Paramètres'),()=>{ const t=G.trouver('#main td','Devis fictif'); if(t) t.click(); });"
                     " await G.cliquer('#main button','Paramètres'); (await G.trouve('#main [data-k=datePlans]')).focus();")
        self.p.nav.frapper(*self.ordre("28", "11", "2026"))
        self.assertEqual(self.p.evaluer("document.activeElement.dataset.k"), "datePlans")
        self.p.nav.frapper("Tab", "Tab")
        self.attendre_serveur(lambda: self.devis()["reglages"].get("datePlans"), "2026-11-28")
        self.assertEqual(self.devis()["remarques"][0]["texte"], "Ce devis correspond aux plans datés du 28 novembre 2026.")
        self.assertEqual(self.p.evaluer("document.activeElement.dataset.k"), "pourcentageSur")      # champ suivant

    def test_periode_de_la_situation_des_heures(self):
        self.p.ouvrir_par_le_menu("nx-situation")
        self.p.cliquer("#main button", "Dates…")
        self.p.geste("(await G.trouve('#sit-de')).focus();")
        self.p.nav.frapper(*self.ordre("05", "02", "2026"), "Tab", "Tab")
        self.assertIn("du 05.02.2026 au …", self.p.texte("05.02.2026", 5))
        self.assertEqual(self.p.evaluer("document.activeElement.id"), "sit-a")
        self.p.nav.frapper(*self.ordre("28", "11", "2026"), "Enter")
        self.assertIn("du 05.02.2026 au 28.11.2026", self.p.texte("28.11.2026", 5))


# ───────────────────────────── Réglages ▸ Profils et accès ─────────────────────────────
class DroitsDesProfils(Envois):
    """L'écran montre toujours les droits que le serveur applique ; une modification qui attend son envoi est annoncée."""
    TABLES = {"sgacces": [{"ID": "role:collab", "DROITS": {"documents": "lecture", "chantier": "lecture"}}]}

    def setUp(self):
        super().setUp()
        self.autre_poste("sgacces", "role:collab", DROITS={"documents": "lecture", "chantier": "lecture"})
        self.page_a_jour("sgacces", "role:collab")
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        self.p.ouvrir_par_le_menu("nx-profils")
        self.assertEqual(outillage.attendre_que(self.ecran, lambda v: v == ("lecture", "lecture"), 8), ("lecture", "lecture"))

    def choisir(self, droit, niveau):
        self.p.geste("await G.saisir('#main select[data-role=collab][data-k=%s]','%s');" % (droit, niveau))

    def ecran(self):
        return tuple(self.p.evaluer("['documents','chantier'].map(k=>(document.querySelector('#main select[data-role=collab][data-k='+k+']')||{}).value)"))

    def serveur(self):
        d = self.table("sgacces")["role:collab"]["DROITS"]
        return d["documents"], d["chantier"]

    def test_deux_droits_changes_de_suite_sont_enregistres(self):
        self.p.ralentir(400)
        self.choisir("documents", "depot")
        self.choisir("chantier", "aucun")
        self.attendre_serveur(self.serveur, ("depot", "aucun"))
        self.assertEqual(self.ecran(), ("depot", "aucun"))
        self.sans_faux_conflit()
        self.assertIn("enregistrés", self.p.message("enregistrés"))

    def test_droit_retire_sans_reseau_annonce_puis_envoye(self):
        self.reseau(True)
        self.choisir("chantier", "aucun")
        self.annonce(True)
        self.assertEqual([t for t in self.p.messages_affiches() if "enregistrés." in t], [])
        self.reseau(False)
        self.attendre_serveur(self.serveur, ("lecture", "aucun"))
        self.annonce(False)

    def test_regle_ailleurs_entre_temps_la_liste_reprend_la_valeur_du_serveur(self):
        self.p.evaluer("(DS._polling=true)")      # décor : relevé suspendu, la page ne sait pas encore
        self.autre_poste("sgacces", "role:collab", DROITS={"documents": "depot", "chantier": "lecture"})
        self.choisir("chantier", "aucun")
        self.assertIn("autre poste", self.p.message("autre poste"))
        self.p.evaluer("(DS._polling=false,true)")
        self.assertEqual(outillage.attendre_que(self.ecran, lambda v: v == ("depot", "lecture"), 8), ("depot", "lecture"))
        self.assertEqual(self.serveur(), ("depot", "lecture"))


# ───────────────────────────── page du projet ▸ Projet ▸ Planning ─────────────────────────────
PLANNING = "%d:projet" % P
ETAPES = [("e1", "2026-11-02", "2026-11-15"), ("e2", "2026-11-02", "2026-11-22"), ("e3", "2026-11-23", "2026-12-13"), ("e4", "2026-12-14", "2027-03-28")]


class PlanningDuProjet(Envois):
    """Barres glissées à la souris (vrais gestes de Chrome)."""
    LIGNES = [{"id": i, "t": "tache", "lib": "Étape fictive " + i, "d": d, "f": f} for i, d, f in ETAPES]
    TABLES = {"sgplanning": [{"ID": PLANNING, "PROJECT_ID": P, "TYPE": "projet", "LIGNES": LIGNES, "MODIFIE": "2026-11-02T08:00:00.000Z", "PAR": None}]}

    def setUp(self):
        super().setUp()
        self.autre_poste("sgplanning", PLANNING, LIGNES=self.LIGNES)
        self.page_a_jour("sgplanning", PLANNING)
        self.p.ouvrir_dans_le_projet(P_NUM, "Projet", "Planning du projet")
        self.p.geste("if(!await G.attendre(()=>document.querySelectorAll('#main .sgpl-b.ed').length===4,12000)) throw new Error('planning');")

    def souris(self, type_, x, y):
        self.p.nav.ws.cmd("Input.dispatchMouseEvent", type=type_, x=x, y=y, button="left", buttons=0 if type_ == "mouseReleased" else 1, clickCount=1)

    def prendre(self, i):
        """Bouton de la souris enfoncé au milieu de la barre i → sa position."""
        r = self.p.evaluer("(()=>{ const e=document.querySelector('#main .sgpl-b.ed[data-i=\"%d\"]'); e.scrollIntoView({block:'nearest'});"
                           " const b=e.getBoundingClientRect(); return [b.left+b.width/2,b.top+b.height/2]; })()" % i)
        self.souris("mousePressed", *r)
        return r

    def tirer(self, pos, dx):
        for n in range(1, 5):
            self.souris("mouseMoved", pos[0] + dx * n / 4, pos[1])

    def lacher(self, pos, dx):
        self.souris("mouseReleased", pos[0] + dx, pos[1])

    def glisser(self, i, dx):
        pos = self.prendre(i)
        self.tirer(pos, dx)
        self.lacher(pos, dx)

    def deplacees(self):
        """Étapes dont le serveur a d'autres dates qu'au départ."""
        return [x["id"] for x in self.table("sgplanning")[PLANNING]["LIGNES"] if (x["id"], x["d"], x["f"]) not in ETAPES]

    def test_seconde_barre_glissee_pendant_l_enregistrement_de_la_premiere(self):
        self.p.ralentir(600)
        self.glisser(0, 90)
        self.glisser(1, 90)
        self.attendre_serveur(self.deplacees, ["e1", "e2"])
        self.sans_faux_conflit()

    def test_barre_tenue_pendant_que_la_page_recoit_des_donnees(self):
        """La page se redessine après un enregistrement ou le relevé d'un autre poste : la barre tenue par la souris n'est pas lâchée."""
        self.glisser(0, 90)
        pos = self.prendre(1)
        self.tirer(pos, 45)
        self.attendre_serveur(self.deplacees, ["e1"])
        self.autre_poste("project", P, LOCATION="Exempleville")
        self.page_a_jour("project", P)
        self.tirer(pos, 90)
        self.lacher(pos, 90)
        self.attendre_serveur(self.deplacees, ["e1", "e2"])
        self.assertEqual(self.p.evaluer("document.querySelectorAll('.sgpl-tip').length"), 0)
        self.assertEqual(outillage.attendre_que(lambda: self.p.evaluer("document.querySelectorAll('#main .sgpl-b.ed').length"), lambda n: n == 4, 5), 4)


# ───────────────────────────── page du projet ▸ Projet ▸ Surfaces et volumes ─────────────────────────────
class SurfacesEtVolumes(Envois):
    def test_volume_tape_sans_reseau_reste_dans_le_champ_et_part(self):
        self.p.ouvrir_dans_le_projet(P_NUM, "Projet", "Surfaces et volumes")
        self.p.geste("await G.trouve('#main [data-k=vb]');")
        self.reseau(True)
        self.p.geste("const i=await G.trouve('#main [data-k=vb]'); i.focus(); i.value='12345'; G.touche(i,'Enter');")
        self.annonce(True)
        self.assertEqual(self.p.evaluer("document.querySelector('#main [data-k=vb]').value"), "12'345")
        self.reseau(False)
        self.attendre_serveur(lambda: (self.table("sgsurfaces").get(str(P)) or {}).get("VB"), 12345)
        self.annonce(False)


if __name__ == "__main__":
    unittest.main()
