# -*- coding: utf-8 -*-
"""Facturation et le serveur de sauvegarde du Mac — coutures (2) et (3) : la page Facturation.html ouverte dans un Chrome
sans fenêtre, qui parle à une COPIE locale du serveur du Mac (fenêtres du Mac simulées).

Tout passe par les gestes de l'utilisateur : ses données arrivent par « Import / Export ▸ Depuis un fichier » (sauvegarde
fictive), puis il clique sur les cartes, les lignes, les boutons et les menus qu'il voit. On regarde ce qu'il lit (bandeau,
fenêtres de la page, état de la page Import / Export, champs affichés) et ce que reçoit le Mac (fichiers, fenêtres).

Seule adaptation : l'adresse du serveur. La page appelle http://127.0.0.1:7788 ; le Chrome d'essai envoie ces appels à la
copie (règle de réseau de l'outillage : Navigateur.vers_mac). Le vrai port 7788 n'est jamais touché.
Les textes attendus sont ceux que le serveur renvoie lui-même (lus par une requête directe), ou ceux du contrat
(serveur_mac.md), jamais refaits comme la page."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

_PLUS = "M7.5 3v9M3 7.5h9"          # icône « ✚ » (nouvelle annexe)


# ── Sauvegardes fictives (format « Import / Export ▸ Exporter ») ──
def donnees(cout=None, pv=None, devis=None, contrats=None):
    return {"_app": "Substances Architectes — Facturation", "_version": 2, "sa_contrats": contrats or [], "sa_factures5": [],
            "sa_cout": cout or {}, "sa_pv_data": pv or {}, "sa_devis": devis or {}}


def cout_avec_paiement(facture=None, annexes=(), sur_contrat=False):
    """Contrôle du coût fictif « 99ESS » : un poste CFC 211 et un paiement (« situation 1 ») — hors contrat, ou sur un contrat
    de l'entreprise — avec, au choix, la facture de l'entreprise et des annexes (chemins enregistrés avant la mise à jour)."""
    p = {"id": "p1", "type": "pay", "ent": "Entreprise Essai", "numP": "1", "mnt": 100, "conds": [],
         "annexes": [{"titre": t, "ref": True, "path": c} for t, c in annexes]}
    ecr = []
    if sur_contrat:
        ecr.append({"id": "k1", "type": "contrat", "num": 1, "lot": "211", "ent": "Entreprise Essai",
                    "pos": [{"cfc": "211", "txt": "Essai", "mnt": 1000}], "conds": []})
        p.update(ref="k1", pos=[{"cfc": "211", "txt": "Essai", "cum": 100}])
    else:
        p.update(hors=True, cfc="211", lot="211", pos=[{"cfc": "211", "txt": "Essai", "brut": 100}])
    if facture:
        p["facture"] = {"titre": "Facture de l’entreprise", "ref": True, "path": facture}
    ecr.append(p)
    return {"99ESS": {"tva": 8.1, "rows": [{"id": "r1", "cfc": "211", "lbl": "Maçonnerie", "ent": "Entreprise Essai", "dg": 1000}],
                      "ecr": ecr}}


def pv_envoye(emails):
    """PV de chantier fictif « 99ESS », déjà envoyé, dont les intervenants « D » ont ces adresses."""
    interv = [{"id": "e%d" % i, "grp": "mo", "role": "Maître de l'ouvrage", "soc": "", "nom": "Essai %d" % i, "email": e, "d": True}
              for i, e in enumerate(emails)]
    return {"99ESS": {"cfg": {"lieu": "", "heure": "08:30", "numDeb": 0, "cfc": ["211"],
                              "ent": {"211": {"soc": "Entreprise Essai", "adj": True, "email": ""}}, "interv": interv, "gen": []},
                      "pvs": [{"id": "pv1", "num": 1, "date": "2026-12-01", "redac": "2026-12-01", "heure": "08:30", "meteo": "",
                               "statut": "definitif", "prochaine": "", "approb": "", "approbMode": "sans", "approbRem": "",
                               "presH": {}, "pres": {"i" + it["id"]: "D" for it in interv},
                               "secs": [{"t": "01. AVANCEMENT DES TRAVAUX", "lines": [{"k": "t", "v": "Ràs."}]}]}]}}


def devis_avec_pdf(nom="essai.pdf"):
    """Devis fictif « 99ESS » : document « Devis général » créé, une pièce jointe PDF listée dans « Fichiers PDF »."""
    return {"99ESS": {"aff": "99ESS", "user": "", "version": "Devis général", "nver": 1, "etat": "Brouillon", "notes": "",
                      "tva": 8.1, "date": "2026-12-01", "statut": "en cours",
                      "pos": [{"id": "x1", "cfc": "211", "lbl": "Maçonnerie", "ttc": ""}],
                      "docs": {"Devis général": {"doc": True, "fichs": [{"nom": nom, "date": 1764600000000}]}}}}


CONTRAT = {"id": "c1", "code": "99ESS", "projet": "Immeuble Essai", "nom": "Maître Essai", "date": "2026-12-01",
           "hht": 1000, "httc": 1081, "tva": 8.1}


def ecrire(chemin, texte="essai"):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w") as f:
        f.write(texte)
    return chemin


def pdf_du_mac(mac, dossier, nom="essai.pdf"):
    os.makedirs(mac.chemin("sauvegardes", dossier), exist_ok=True)
    with open(mac.chemin("sauvegardes", dossier, nom), "wb") as f:
        f.write(b"%PDF-1.4\n%%EOF\n")


class _Base(unittest.TestCase):
    """Une page Facturation par classe ; une copie neuve du serveur du Mac par test (les refus arment une attente)."""

    @classmethod
    def setUpClass(cls):
        cls.page = outillage.PageFacturation().demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.page.arreter()

    def tearDown(self):
        """Retour à l'accueil : la page se rouvre là où on l'a quittée (reprise de session) ; le test suivant part de l'accueil,
        sans la vérification du serveur que ferait la page Import / Export à son ouverture."""
        try:
            self.page.accueil()
        except Exception:
            pass

    def demarrer_mac(self, reponse="accepter"):
        self.mac = outillage.ServeurMac(reponse=reponse, origines=(self.page.origine,)).demarrer()
        self.addCleanup(self.mac.arreter)
        self.page.ouvrir(self.mac)
        return self.mac

    def erreur_du_serveur(self, chemin, methode="GET", cle=True):
        """Texte « error » que le serveur rend lui-même pour cette requête (client « null », origine distincte de la page)."""
        cl = self.mac.page_appairee() if cle else self.mac.client(origine="null")
        r = cl.requete(methode, chemin)
        self.assertTrue((r.json or {}).get("error"), r.texte)
        return r.json["error"]

    # ── gestes ──
    def lancer(self, js):
        """Comme faire(), sans attendre la fin (l'action continue dans la page)."""
        self.page.evaluer("((async()=>{ const G = window.__geste; %s })().catch(e => console.error(e)), true)" % js)

    def import_export(self):
        """Accueil ▸ Import / Export (la page vérifie le serveur et affiche son état)."""
        self.page.ouvrir_carte("Import / Export")

    def etat_du_serveur(self):
        """État affiché en tête de la page Import / Export, une fois la vérification terminée."""
        return outillage.attendre_que(
            lambda: self.page.evaluer("document.getElementById('backup-srv-status').textContent"),
            lambda t: "Vérification" not in t, 20)

    def autoriser_la_page(self):
        """Import / Export : la page s'appaire (fenêtre « Autoriser … ? » acceptée sur le Mac)."""
        self.import_export()
        etat = self.etat_du_serveur()
        self.assertIn("connecté", etat)

    def ouvrir_paiement(self):
        """Accueil ▸ Affaires ▸ Contrôle du coût ▸ 99ESS (double-clic) ▸ écriture « situation 1 » ▸ Éditer l'écriture."""
        self.page.ouvrir_carte("Affaires", "Contrôle du coût")
        self.page.faire("""await G.double('#cc_ls_tb tbody tr', '99ESS');
            await G.cliquer('#cc_out tr', 'situation 1'); await G.cliquer('button[title]', 'Éditer l’écriture sélectionnée');""")

    def menu_du_paiement(self, entree):
        """Fenêtre du paiement : bouton « Coordonnées bancaires, facture, annexes », puis une entrée du menu."""
        self.page.faire("await G.cliquer('button[title]', 'Coordonnées bancaires, facture, annexes'); await G.cliquer('div', %s);"
                   % json.dumps(entree))

    def ouvrir_devis(self):
        """Accueil ▸ Affaires ▸ Devis ▸ 99ESS (double-clic) : le devis, ses documents et ses fichiers PDF."""
        self.page.ouvrir_carte("Affaires", "Devis")
        self.page.faire("await G.double('.panel.on tr', '99ESS');")

    def partager_le_pdf(self, nom="essai.pdf"):
        """Devis ▸ Fichiers PDF : clic droit sur le fichier ▸ « Partager le fichier PDF … »."""
        self.ouvrir_devis()
        self.page.faire("await G.droit('#dv_tb_pdfs tr', %s); await G.cliquer('#dv_ctx_pdf div', 'Partager le fichier PDF');"
                   % json.dumps(nom))

    def facture_de_l_entreprise(self, bouton):
        """Paiement ▸ « Facture de l’entreprise en annexe … » ▸ fenêtre « Fichier » ▸ Montrer | Exporter."""
        self.ouvrir_paiement()
        self.menu_du_paiement("Facture de l’entreprise en annexe")
        self.page.faire("await G.cliquer('button', %s);" % json.dumps(bouton))

    def cliquer_choisir_de_nouveau(self, libelle="Choisir de nouveau"):
        return self.page.faire("""const b = await G.attendre(() => [...document.querySelectorAll('button')]
            .find(x => G.visible(x) && x.textContent.includes(%s))); if(b) b.click(); return !!b;""" % json.dumps(libelle))

    def lu(self, texte, delai=15):
        """Ce que lit l'utilisateur (bandeau, fenêtres de la page), une fois « texte » affiché ou le délai écoulé."""
        return outillage.attendre_que(self.page.visible, lambda t: texte in t, delai)


class AttenteDUneFenetreDuMac(_Base):
    """Contrat serveur_mac.md § 5 : les routes d'annexes peuvent attendre une réponse dans une fenêtre du Mac (jusqu'à 2 min) ;
    la page affiche « En attente du Mac… Répondez à sa fenêtre s'il en ouvre une. » si la réponse tarde, tant qu'elle tarde, et
    le retire à son arrivée. Le texte n'affirme pas qu'une fenêtre est ouverte : le serveur ne le dit pas à la page, et une
    lecture lente sans fenêtre (annexe déjà autorisée, sur un partage) fait aussi tarder la réponse (changement du 10.12.2026)."""

    def test_l_invitation_reste_affichee_tant_que_le_mac_attend_puis_disparait_a_sa_reponse(self):
        mac = self.demarrer_mac()
        f = ecrire(mac.chemin("annexes", "facture.pdf"))
        self.page.importer(donnees(cout=cout_avec_paiement(facture=f)))
        self.autoriser_la_page()
        mac.retarder(9)                                            # la fenêtre du Mac reste ouverte 9 s
        avant = len(mac.fenetres())
        self.facture_de_l_entreprise("Montrer")
        msg = "En attente du Mac… Répondez à sa fenêtre s'il en ouvre une."
        self.assertTrue(outillage.attendre_que(lambda: self.page.affiche(msg), bool, 3.5), "invitation jamais affichée")
        self.assertEqual(len(mac.fenetres(au_moins=avant + 1)), avant + 1, "aucune fenêtre ouverte sur le Mac")
        # 5 s plus tard (≈ 6,5 s après le clic), le Mac attend toujours : l'invitation doit être encore à l'écran
        reste = outillage.attendre_que(lambda: self.page.affiche(msg), lambda v: not v, 5)
        self.assertTrue(reste, "l'invitation a disparu alors que la fenêtre du Mac attend encore sa réponse")
        # la réponse arrive (9 s) : l'invitation est retirée
        parti = outillage.attendre_que(lambda: self.page.affiche(msg), lambda v: not v, 8)
        self.assertFalse(parti, "l'invitation reste affichée après la réponse du Mac")


class AppairageRefuse(_Base):
    def test_le_refus_du_mac_reste_affiche_et_n_est_pas_remplace_par_indisponible(self):
        self.demarrer_mac(reponse="refuser")
        attendu = self.erreur_du_serveur("/appairer", "POST", cle=False)     # « Refuser » cliqué sur le Mac
        self.page.importer(donnees(cout=cout_avec_paiement(sur_contrat=True)))
        self.ouvrir_paiement()
        self.page.faire("await G.cliquer('button[title]', 'Calculette');")
        self.assertIn(attendu, self.lu(attendu))

    def test_la_sauvegarde_automatique_montre_le_refus_du_mac(self):
        self.demarrer_mac(reponse="refuser")
        attendu = self.erreur_du_serveur("/appairer", "POST", cle=False)
        self.page.importer(donnees(contrats=[CONTRAT]))
        self.page.ouvrir_carte("Contrats", "Liste des contrats")
        self.page.faire("await G.cliquer('span[title]', 'Marquer comme envoyé au maître de l’ouvrage');")   # sauvegarde auto
        self.assertIn(attendu, self.lu(attendu))


class EtatDuServeur(_Base):
    def test_page_autorisee_l_etat_donne_le_dossier_de_base(self):
        mac = self.demarrer_mac()
        base = mac.page_appairee().get("/info").json["base"]    # dossier de base selon le serveur lui-même
        self.import_export()
        self.assertIn(base, self.etat_du_serveur())

    def test_page_refusee_l_etat_donne_l_explication_du_mac(self):
        self.demarrer_mac(reponse="refuser")
        attendu = self.erreur_du_serveur("/appairer", "POST", cle=False)
        self.import_export()
        etat = self.etat_du_serveur()
        self.assertIn(attendu, etat)
        self.assertNotIn("connecté", etat)

    def test_fenetre_impossible_l_etat_ne_parle_pas_de_refus(self):
        self.demarrer_mac(reponse="impossible")
        attendu = self.erreur_du_serveur("/appairer", "POST", cle=False)  # 503 « fenetre » : « Rien n'a été refusé. »
        self.import_export()
        etat = self.etat_du_serveur()
        self.assertIn(attendu, etat)
        self.assertNotIn("non autorisée", etat)


class AnnexesDuControleDuCout(_Base):
    def ouvrir_l_annexe(self):
        """Paiement ▸ « Annexe … » ▸ fenêtre « Document » : double-clic sur l'annexe (« Ouvrir l’annexe »)."""
        self.ouvrir_paiement()
        self.menu_du_paiement("Annexe …")
        self.page.faire("await G.double('tr', 'Annexe essai');")

    def test_ouvrir_une_page_html_montre_le_refus_de_type_du_serveur(self):
        mac = self.demarrer_mac()
        f = ecrire(mac.chemin("annexes", "page.html"), "<p>essai</p>")
        attendu = self.erreur_du_serveur("/openpath?path=" + f)          # 403 « type »
        self.page.importer(donnees(cout=cout_avec_paiement(annexes=[("Annexe essai", f)])))
        self.ouvrir_l_annexe()
        self.assertIn(attendu, self.lu(attendu))

    def test_fichier_protege_l_explication_et_choisir_de_nouveau_reprend_le_fichier(self):
        mac = self.demarrer_mac()
        cache, neuf = ecrire(mac.chemin("annexes", ".cache", "x.txt")), ecrire(mac.chemin("annexes", "facture.pdf"))
        attendu = self.erreur_du_serveur("/openpath?path=" + cache)       # 403 « non_autorise »
        self.page.importer(donnees(cout=cout_avec_paiement(annexes=[("Annexe essai", cache)])))
        self.ouvrir_l_annexe()
        self.assertIn(attendu, self.lu(attendu))
        mac.choisir(neuf)                                                 # fichier choisi dans le Finder
        self.assertTrue(self.cliquer_choisir_de_nouveau(), "pas de bouton « Choisir de nouveau »")
        champ = outillage.attendre_que(          # champ « Emplacement » de la fenêtre « Modifier l’annexe »
            lambda: self.page.evaluer("(document.getElementById('anx_p')||{}).value||''"), lambda v: v.endswith("facture.pdf"), 10)
        self.assertEqual(champ, neuf)

    def test_finder_impossible_a_ouvrir_le_choix_d_annexe_donne_la_marche_a_suivre(self):
        mac = self.demarrer_mac()
        self.page.importer(donnees(cout=cout_avec_paiement()))
        self.autoriser_la_page()
        cl = mac.page_appairee()
        mac.repondre("impossible")                                        # macOS refuse d'afficher le Finder
        attendu = cl.get("/pickfile").json["error"]                       # 503 « fenetre », texte du serveur
        self.ouvrir_paiement()
        self.menu_du_paiement("Annexe …")
        self.page.faire("await G.icone(%s); await G.cliquer('button', '…');" % json.dumps(_PLUS))   # ✚, puis « … »
        self.assertIn(attendu, self.lu(attendu))


class FactureDEntreprise(_Base):
    def test_montrer_un_fichier_protege_donne_l_explication_et_propose_de_le_choisir_de_nouveau(self):
        mac = self.demarrer_mac()
        cache = ecrire(mac.chemin("annexes", ".cache", "facture.pdf"))
        attendu = self.erreur_du_serveur("/rawpath?path=" + cache)        # 403 « non_autorise »
        self.page.importer(donnees(cout=cout_avec_paiement(facture=cache)))
        self.facture_de_l_entreprise("Montrer")
        self.assertIn(attendu, self.lu(attendu))
        avant = len(mac.fenetres())
        self.assertTrue(self.cliquer_choisir_de_nouveau(), "pas de bouton « Choisir de nouveau »")
        self.assertIn("choose file", " ".join(mac.fenetres(au_moins=avant + 1)[avant:]))   # le Finder s'ouvre sur le Mac

    def test_apres_choisir_de_nouveau_depuis_montrer_l_ancien_nom_n_est_plus_affiche(self):
        mac = self.demarrer_mac()
        ancien = ecrire(mac.chemin("annexes", ".cache", "ancienne-facture.pdf"))
        neuf = ecrire(mac.chemin("annexes", "nouvelle-facture.pdf"))
        self.page.importer(donnees(cout=cout_avec_paiement(facture=ancien)))
        mac.choisir(neuf)                                                 # fichier choisi dans le Finder
        self.facture_de_l_entreprise("Montrer")
        self.assertTrue(self.cliquer_choisir_de_nouveau(), "pas de bouton « Choisir de nouveau »")
        self.lu("nouvelle-facture")                                       # « Facture ajoutée : nouvelle-facture.pdf »
        self.assertNotIn("ancienne-facture.pdf", self.page.evaluer("document.body.innerText"))

    def test_exporter_un_fichier_protege_donne_l_explication_et_propose_de_le_choisir_de_nouveau(self):
        mac = self.demarrer_mac()
        cache = ecrire(mac.chemin("annexes", ".cache", "facture.pdf"))
        attendu = self.erreur_du_serveur("/rawpath?path=" + cache)        # 403 « non_autorise » (même règle pour le contenu)
        mac.choisir(mac.chemin("tmp"))                                    # dossier de destination choisi dans le Finder
        self.page.importer(donnees(cout=cout_avec_paiement(facture=cache)))
        self.facture_de_l_entreprise("Exporter")
        self.assertIn(attendu, self.lu(attendu))
        avant = len(mac.fenetres())
        self.assertTrue(self.cliquer_choisir_de_nouveau(), "pas de bouton « Choisir de nouveau »")
        self.assertIn("choose file", " ".join(mac.fenetres(au_moins=avant + 1)[avant:]))

    def test_finder_impossible_a_ouvrir_le_choix_de_la_facture_donne_la_marche_a_suivre(self):
        mac = self.demarrer_mac()
        self.page.importer(donnees(cout=cout_avec_paiement()))                  # paiement sans facture
        self.autoriser_la_page()
        cl = mac.page_appairee()
        mac.repondre("impossible")
        attendu = cl.get("/pickfile").json["error"]
        self.ouvrir_paiement()
        self.menu_du_paiement("Facture de l’entreprise en annexe")        # sans facture : le Finder pour la choisir
        self.assertIn(attendu, self.lu(attendu))


class EnvoiDuPV(_Base):
    def envoyer_le_pv(self):
        """Accueil ▸ Affaires ▸ PV de chantier ▸ 99ESS ▸ Ouvrir le PV ▸ « ✉ E-mail »."""
        self.page.ouvrir_carte("Affaires", "PV de chantier")
        self.page.faire("""await G.cliquer('.panel.on tr', '99ESS');
            await G.cliquer('.panel.on button', 'Ouvrir'); await G.cliquer('.panel.on button', 'E-mail');""")

    def test_une_adresse_ecartee_par_le_mac_est_signalee(self):
        self.demarrer_mac()
        self.page.importer(donnees(pv=pv_envoye(["a@essai.ch", "pas-une-adresse"])))
        self.envoyer_le_pv()
        self.assertIn("pas-une-adresse", self.lu("pas-une-adresse", 30))

    def test_mail_bloque_par_macos_l_explication_du_mac_est_affichee(self):
        mac = self.demarrer_mac()
        self.page.importer(donnees(pv=pv_envoye(["a@essai.ch"])))
        self.autoriser_la_page()
        pdf_du_mac(mac, "PDF PV")
        cl = mac.page_appairee()
        mac.repondre("impossible")                                        # automatisation de Mail refusée par macOS
        attendu = cl.get("/mailpdf?dossier=pv&name=essai.pdf&to=a@essai.ch").json["error"]
        self.envoyer_le_pv()
        self.assertIn(attendu, self.lu(attendu, 30))


class ExportDUnTableau(_Base):
    def test_export_refuse_par_le_mac_montre_son_explication_comme_une_erreur(self):
        self.demarrer_mac(reponse="refuser")
        attendu = self.erreur_du_serveur("/appairer", "POST", cle=False)     # « Refuser » cliqué sur le Mac
        self.page.importer(donnees(devis=devis_avec_pdf()))
        self.page.ouvrir_carte("Affaires", "Devis")
        self.page.faire("""await G.cliquer('.panel.on button[title]', 'Paramètres');
            await G.cliquer('.panel.on div', 'Exporter le tableau dans un fichier CSV');""")
        self.assertIn(attendu, self.lu(attendu))
        self.assertTrue(self.page.evaluer("document.getElementById('app-toast').classList.contains('err')"),
                        "l'explication du Mac n'est pas montrée comme une erreur (bandeau rouge)")


class EnvoiDUnDevis(_Base):
    def test_une_adresse_ecartee_par_le_mac_est_signalee(self):
        mac = self.demarrer_mac()
        pdf_du_mac(mac, "PDF Devis")
        self.page.importer(donnees(devis=devis_avec_pdf()))
        self.partager_le_pdf()
        self.page.faire("await G.saisir('#dvs_to', 'a@essai.ch, pas-une-adresse'); await G.cliquer('button', 'Préparer le courrier');"
                   "")
        self.assertIn("pas-une-adresse", self.lu("pas-une-adresse"))

    def test_dossier_saisi_a_la_main_refuse_explication_et_choisir_le_dossier(self):
        mac = self.demarrer_mac()
        pdf_du_mac(mac, "PDF Devis")
        autre = mac.chemin("tmp")                                          # ni choisi dans le Finder, ni dossier de projets
        attendu = self.erreur_du_serveur("/copypdf?name=essai.pdf&reveal=0&dest=" + autre)   # 400 « chemin »
        self.page.importer(donnees(devis=devis_avec_pdf()))
        self.partager_le_pdf()
        self.page.faire("await G.saisir('#dvs_dest', %s); await G.cliquer('button', 'Enregistrer');" % json.dumps(autre))
        self.assertIn(attendu, self.lu(attendu))
        avant = len(mac.fenetres())
        self.assertTrue(self.cliquer_choisir_de_nouveau("Choisir le dossier"), "pas de bouton « Choisir le dossier »")
        self.assertIn("choose folder", " ".join(mac.fenetres(au_moins=avant + 1)[avant:]))

    def creer_le_pdf_joint(self, nom):
        """Devis ▸ Documents : clic droit sur « Devis général » ▸ « Créer un PDF comme jointe au document … », nom saisi, OK ;
        → noms listés dans « Fichiers PDF » une fois le message de la page affiché."""
        self.page.importer(donnees(devis=devis_avec_pdf("autre.pdf")))
        self.ouvrir_devis()
        self.page.faire("""await G.droit('#dv_tb_docs tr', 'Devis général'); await G.cliquer('#dv_ctx_doc div', 'Créer un PDF comme jointe');
            await G.saisir('#dv_nf_in', %s); await G.cliquer('#dv_nf_ov button', 'OK');""" % json.dumps(nom))
        self.lu("PDF", 30)
        return self.page.evaluer("[...document.querySelectorAll('#dv_tb_pdfs tr[data-nom]')].map(t => t.textContent)")

    def test_pdf_joint_enregistre_par_le_mac_est_liste(self):
        mac = self.demarrer_mac()
        self.assertTrue(any("essai-ok.pdf" in t for t in self.creer_le_pdf_joint("essai-ok")))
        self.assertIn("essai-ok.pdf", os.listdir(mac.chemin("sauvegardes", "PDF Devis")))

    def test_pdf_joint_refuse_par_le_mac_n_est_pas_liste_comme_enregistre(self):
        self.demarrer_mac(reponse="refuser")
        self.assertFalse(any("essai-refus" in t for t in self.creer_le_pdf_joint("essai-refus")))


class FenetreImpossiblePourChaqueAction(_Base):
    """macOS empêche le serveur d'afficher la fenêtre d'autorisation (503 « fenetre », aucune attente armée) : quelle que soit
    l'action, l'utilisateur doit lire la marche à suivre du Mac, pas « serveur indisponible ». Chaque action part d'une page
    rechargée (aucun message ancien)."""

    def actions(self):
        return {
            "exporter la facture d'entreprise": lambda: self.facture_de_l_entreprise("Exporter"),
            "vérifier les sauvegardes": lambda: (self.import_export(),
                                                 self.page.faire("await G.cliquer('button', 'Vérifier');")),
            "choisir le dossier de partage du devis": lambda: (self.partager_le_pdf(),
                                                               self.page.faire("await G.cliquer('button[title]', 'Choisir le dossier dans le Finder');")),
            "enregistrer le devis partagé": lambda: (self.partager_le_pdf(),
                                                     self.page.faire("await G.saisir('#dvs_dest', '/x'); await G.cliquer('button', 'Enregistrer');")),
            "ouvrir un PDF du devis": lambda: (self.ouvrir_devis(), self.page.faire("await G.double('#dv_tb_pdfs tr', 'essai.pdf');")),
            "créer le PDF d'un document du devis": lambda: (self.ouvrir_devis(), self.page.faire(
                """await G.droit('#dv_tb_docs tr', 'Devis général'); await G.cliquer('#dv_ctx_doc div', 'Créer un PDF comme jointe');
                   await G.saisir('#dv_nf_in', 'essai-impossible'); await G.cliquer('#dv_nf_ov button', 'OK');""")),
        }

    def test_chaque_action_montre_la_marche_a_suivre_du_mac(self):
        mac = self.demarrer_mac(reponse="impossible")
        attendu = self.erreur_du_serveur("/appairer", "POST", cle=False)
        self.page.importer(donnees(cout=cout_avec_paiement(facture="/x/facture.pdf"), devis=devis_avec_pdf()))
        for nom, action in self.actions().items():
            with self.subTest(action=nom):
                self.page.ouvrir(mac)                                    # page rechargée : aucun message affiché
                action()
                lu = outillage.attendre_que(
                    lambda: self.page.visible() + " | " + self.page.evaluer(
                        "(document.getElementById('backup-files-body')||{}).innerText||''"), lambda t: attendu in t, 30)
                self.assertIn(attendu, lu)


class FinderImpossibleUneFoisLaPageAutorisee(_Base):
    """Page déjà autorisée ; c'est la route de l'action qui répond 503 « fenetre » (le Finder ne peut pas s'afficher) :
    l'utilisateur doit lire la marche à suivre du Mac."""

    def autoriser_puis_finder_impossible(self, sauvegarde=None):
        mac = self.demarrer_mac()
        if sauvegarde:
            self.page.importer(sauvegarde)
        self.autoriser_la_page()
        cl = mac.page_appairee()
        mac.repondre("impossible")
        return cl.get("/pickdir").json["error"]                          # 503 « fenetre », texte du serveur

    def test_choisir_le_dossier_de_partage_du_devis(self):
        attendu = self.autoriser_puis_finder_impossible(donnees(devis=devis_avec_pdf()))
        self.partager_le_pdf()
        self.page.faire("await G.cliquer('button[title]', 'Choisir le dossier dans le Finder');")
        self.assertIn(attendu, self.lu(attendu))

    def test_exporter_la_sauvegarde_dans_un_dossier_au_choix(self):
        attendu = self.autoriser_puis_finder_impossible()
        self.page.faire("await G.cliquer('.panel.on .home-card', 'Dossier spécifique');")
        self.assertIn(attendu, self.lu(attendu))

    def test_exporter_la_facture_d_entreprise(self):
        attendu = self.autoriser_puis_finder_impossible(donnees(cout=cout_avec_paiement(facture="/x/facture.pdf")))
        self.facture_de_l_entreprise("Exporter")
        self.assertIn(attendu, self.lu(attendu))


_AUTRE_PAGE = """<!doctype html><meta charset="utf-8"><script>
window.appairer = async function(){ const a = await fetch('http://127.0.0.1:7788/appairer', {method:'POST'});
  const j = await a.json(); if(j.cle) localStorage.setItem('sg_cle_7788', j.cle); return a.status; };
</script>"""


class AppairageOccupe(_Base):
    """Une autre page de la même origine (ex. la coquille de SUBGestion 3) s'appaire dans un second onglet : sa clé, gardée dans
    le stockage commun, sert à Facturation sans seconde fenêtre sur le Mac."""

    def autre_page(self):
        self.page.fichier("autre.html", _AUTRE_PAGE)
        b = self.page.nav.onglet(self.page.pages.url("autre.html"))
        self.addCleanup(b.arreter)
        return b

    def test_pendant_l_appairage_d_une_autre_page_facturation_attend_sa_cle_et_reussit(self):
        mac = self.demarrer_mac()
        mac.retarder(3)                                             # fenêtre « Autoriser … ? » ouverte 3 s sur le Mac
        autre = self.autre_page()
        autre.evaluer("(window.__autre = appairer(), true)")
        mac.fenetres(au_moins=1)                                    # la fenêtre de l'autre page est ouverte sur le Mac
        self.import_export()
        self.page.faire("await G.cliquer('.panel.on .home-card', 'Dossier de base');")
        json_ = outillage.attendre_que(lambda: [n for n in os.listdir(mac.chemin("sauvegardes")) if n.endswith(".json")],
                                       lambda L: len(L) >= 1, 20)
        self.assertEqual(len(json_), 1, self.page.visible())
        self.assertEqual(len(mac.fenetres()), 1)

    def test_une_cle_posee_par_une_autre_page_pendant_la_requete_sert_sans_nouvelle_fenetre(self):
        ancien = self.demarrer_mac()
        self.autoriser_la_page()                                    # Facturation a une clé… que le Mac oublie (serveur neuf)
        mac = outillage.ServeurMac(origines=(self.page.origine,)).demarrer()
        self.addCleanup(mac.arreter)
        self.page.nav.vers_mac(mac)
        ancien.arreter()
        autre = self.autre_page()
        ws = self.page.nav.ws                                       # « ↻ Vérifier » part avec l'ancienne clé ; on la retient en
        ws.cmd("Fetch.enable", patterns=[{"urlPattern": "*:7788/list*", "requestStage": "Request"}])   # route le temps…
        try:
            self.lancer("await G.cliquer('button', 'Vérifier');")

            def retenue():
                self.page.nav._pomper()
                return [e for e in ws.evenements if e.get("method") == "Fetch.requestPaused"]
            arret = outillage.attendre(retenue, 15, message="« Vérifier » n'a rien envoyé")[0]
            self.assertEqual(autre.evaluer("appairer()"), 200)       # …que l'autre page s'appaire (fenêtre acceptée)
            ws.cmd("Fetch.continueRequest", requestId=arret["params"]["requestId"])
        finally:
            ws.cmd("Fetch.disable")
        liste = outillage.attendre_que(lambda: self.page.evaluer("document.getElementById('backup-files-body').innerText"),
                                       lambda t: "Aucune sauvegarde" in t, 20)
        self.assertIn("Aucune sauvegarde", liste)                   # la liste du serveur (vide), pas une erreur
        self.assertEqual(len(mac.fenetres()), 1)                    # seulement la fenêtre de l'autre page


if __name__ == "__main__":
    unittest.main()
