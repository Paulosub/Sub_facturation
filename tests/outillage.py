# -*- coding: utf-8 -*-
"""Outillage commun des tests de SUBGestion (Python 3.9, bibliothèque standard seulement).

Trois coutures, et seulement elles (décision de Paulo, 09.12.2026) :
  (1) serveur du NAS par HTTP, sur une COPIE locale de serveur_deltasub.py (127.0.0.1, port libre, base temporaire) ;
  (2) serveur du Mac par HTTP, sur une COPIE locale de fact_backup_server.py (dossiers temporaires ; fenêtres du Mac et
      commande « open » simulées : frontière du système) ;
  (3) l'app SUBGestion 3 dans un Chrome sans fenêtre (profil temporaire, téléchargements refusés), page servie en http ;
      tout appel d'une page au port 7788 est retenu par l'outillage (AiguillageMac) ou envoyé à une copie du (2) : jamais le
      vrai serveur du Mac (ni appairage, ni fenêtre sur le Mac de Paulo).
Aides communes : bases fictives (base_avec, fiche_liee, jeu_de_privileges, base_feuille, base_controleur, base_controle_des_couts,
verrou_d_un_autre_poste), poste du bureau (PosteBureau : (1)+(3)), page Facturation face au Mac (PageFacturation : (2)+(3)), gestes de
l'utilisateur (_JS_GESTES, GestesDeLaCoquille), comptes activés (ServeurNAS.compte_actif), page appairée (ServeurMac.page_appairee),
attentes sur condition (attendre, attendre_que).

Aucune donnée réelle : bases fictives fabriquées ici, ou base de test lue HORS du dépôt (variable SG_BASE_TEST, défaut
/tmp/subgestion_apercu/base_test.json.gz ; test sauté si elle manque). Tout ce qui est créé (dossiers, processus) l'est hors
du dépôt et retiré par arreter_tout() (appelée aussi à la sortie de Python). Mode d'emploi : tests/LISEZMOI.md.
"""
import atexit, base64, copy, datetime, gzip, http.client, json, os, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time
import unittest, urllib.parse, urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = sys.executable or "python3"
CHROME = os.environ.get("SG_CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BASE_TEST = os.environ.get("SG_BASE_TEST") or "/tmp/subgestion_apercu/base_test.json.gz"
# Ports d'aperçu qui ouvrent l'app en Concepteur (liste SG_APERCU_CLAUDE de sg3_plus.js, sans 7797 : aperçu de Paulo).
PORTS_CONCEPTEUR = (7796, 7798, 7799, 7801, 7802, 7803)
PORTS_INTERDITS = (7797, 7788)   # aperçu de Paulo ; vrai serveur de sauvegarde du Mac
MAC_REPONSES = ("accepter", "refuser", "abandon", "impossible")

# ───────────────────────────── ressources : dossiers et processus, tous retirés à la fin ─────────────────────────────
_DOSSIERS, _PROCESSUS, _SERVEURS, _VERROU = [], [], [], threading.Lock()   # _SERVEURS : objets qui ont .arreter()


def dossier_temp(prefixe="sgtests_"):
    """Dossier temporaire HORS du dépôt (retiré par arreter_tout)."""
    d = tempfile.mkdtemp(prefix=prefixe)
    with _VERROU:
        _DOSSIERS.append(d)
    return d


def _suivre(p):
    with _VERROU:
        _PROCESSUS.append(p)
    return p


def arreter_processus(p, delai=8):
    """Arrêt propre d'un processus lancé par l'outillage (et de son groupe : Chrome a des processus enfants)."""
    if p is None or p.poll() is not None:
        return
    try:
        os.killpg(p.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            p.terminate()
        except OSError:
            pass
    try:
        p.wait(delai)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            p.kill()
        p.wait(5)


def arreter_tout():
    """Arrête tous les processus lancés et efface tous les dossiers temporaires (copies de base comprises)."""
    with _VERROU:
        ps, ds, ss = list(_PROCESSUS), list(_DOSSIERS), list(_SERVEURS)
        _PROCESSUS.clear()
        _DOSSIERS.clear()
        _SERVEURS.clear()
    for x in ss:
        try:
            x.arreter()
        except Exception:
            pass
    for p in reversed(ps):
        try:
            arreter_processus(p)
        except Exception:
            pass
    for d in ds:
        shutil.rmtree(d, ignore_errors=True)


atexit.register(arreter_tout)


def lancer(args, env=None, journal=None, cwd=None):
    """Processus suivi (groupe propre, sortie dans le fichier « journal »)."""
    sortie = open(journal, "ab") if journal else subprocess.DEVNULL
    try:
        p = subprocess.Popen(args, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=sortie, stderr=subprocess.STDOUT,
                             start_new_session=True)
    finally:
        if journal:
            sortie.close()
    return _suivre(p)


def _port_pris(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def port_libre(exclus=()):
    """Port TCP libre sur 127.0.0.1, jamais 7797 ni 7788 ni un port de « exclus »."""
    for _ in range(50):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]
        s.close()
        if p not in PORTS_INTERDITS and p not in exclus:
            return p
    raise RuntimeError("aucun port libre")


def port_concepteur():
    """Premier port libre de la liste qui ouvre l'app en Concepteur (jamais 7797)."""
    for p in PORTS_CONCEPTEUR:
        if not _port_pris(p):
            return p
    raise unittest.SkipTest("aucun port d'aperçu libre pour ouvrir l'app en Concepteur (%s)" % ", ".join(map(str, PORTS_CONCEPTEUR)))


def attendre(condition, delai=30, pas=0.2, message="délai dépassé"):
    """Appelle condition() jusqu'à une valeur vraie (rendue) ; sinon TimeoutError(message). Pour PRÉPARER un test."""
    fin = time.time() + delai
    while time.time() < fin:
        r = condition()
        if r:
            return r
        time.sleep(pas)
    raise TimeoutError(message)


def attendre_que(valeur, condition=bool, delai=20, pas=0.2):
    """Appelle valeur() jusqu'à ce que condition(v) soit vraie, au plus « delai » secondes → dernière valeur lue (jamais
    d'exception : le test l'affirme ensuite, avec un message utile). Pour VÉRIFIER : on attend l'état attendu, pas une durée.
    Absence (« rien n'est créé ») : condition = ce qui ne doit PAS arriver ; « delai » est alors la fenêtre d'observation, qui
    s'arrête dès que l'anomalie se voit. Exemple : attendre_que(lambda: p.kv("sa_affaires").get("v"), lambda v: "99ESS" in (v or ""))"""
    fin = time.time() + delai
    while True:
        v = valeur()
        if condition(v) or time.time() >= fin:
            return v
        time.sleep(pas)


def q(texte):
    """Valeur pour un paramètre d'adresse (« /openpath?path= » + q(chemin))."""
    return urllib.parse.quote(texte, safe="")


# ───────────────────────────── page SUBGestion 3 et bases ─────────────────────────────
_PAGE = {}


def construire_page(version="3"):
    """SUBGestion3.html (version="1" : SUBGestion.html) construit HORS du dépôt, une fois par séance de tests → chemin."""
    if version not in _PAGE or not os.path.isfile(_PAGE[version]):
        n = "" if version == "1" else version
        sortie = os.path.join(dossier_temp("sgtests_page_"), "SUBGestion%s.html" % n)
        r = subprocess.run([PYTHON, "-I", os.path.join(RACINE, "subgestion" + n, "construire.py"), "-o", sortie], cwd=RACINE,
                           capture_output=True, text=True, timeout=300)
        if r.returncode or not os.path.isfile(sortie):
            raise RuntimeError("construction de SUBGestion%s impossible :\n" % n + (r.stdout + r.stderr)[-2000:])
        _PAGE[version] = sortie
    return _PAGE[version]


def base_test_chemin():
    """Base de test (hors du dépôt) ou None."""
    return BASE_TEST if os.path.isfile(BASE_TEST) else None


def base_test_ou_sauter():
    """Chemin de la base de test ; sinon le test est sauté (unittest.SkipTest)."""
    c = base_test_chemin()
    if not c:
        raise unittest.SkipTest("base de test absente (%s) : variable SG_BASE_TEST" % BASE_TEST)
    return c


# Comptes FICTIFS de la base minimale (aucun nom réel). Mots de passe d'essai : acceptés par les règles du serveur.
COMPTES_FICTIFS = {
    "admin": {"ID": 9001, "USERID": "essai.admin", "NAME": "Essai Administrateur", "INITIALS": "EAD", "mdp": "Banc-Essai-Adm-2026!"},
    "cdp": {"ID": 9002, "USERID": "essai.cdp", "NAME": "Essai Chef de projet", "INITIALS": "ECP", "mdp": "Banc-Essai-Cdp-2026!"},
    "collab": {"ID": 9003, "USERID": "essai.collab", "NAME": "Essai Collaborateur", "INITIALS": "ECO", "mdp": "Banc-Essai-Col-2026!"},
}


def base_fictive():
    """Base « deltasub-base » minimale et fictive : les trois comptes de COMPTES_FICTIFS (activés, sans profil ni mot de passe)."""
    users = {}
    for c in COMPTES_FICTIFS.values():
        users[str(c["ID"])] = {"v": {"ID": c["ID"], "USERID": c["USERID"], "NAME": c["NAME"], "INITIALS": c["INITIALS"],
                                     "ISENABLED": 1, "LANGUAGECODE": 2}}
    return {"format": "deltasub-base", "version": 1, "source": "base fictive des tests", "ids": {"appuser": 9100},
            "tables": {"appuser": users}}


def ajouter(base, table, *enregistrements):
    """Enregistrements fictifs ajoutés à une table de la base (clé : leur « ID » ; remplacés s'ils y sont déjà) → la base."""
    t = base["tables"].setdefault(table, {})
    for v in enregistrements:
        t[str(v["ID"])] = {"v": v}
    return base


def base_avec(**tables):
    """base_fictive() + tables en plus : base_avec(project=[{"ID": …}], timelog=[…])."""
    b = base_fictive()
    for t, recs in tables.items():
        ajouter(b, t, *recs)
    return b


def enregistrement(base, table, ident):
    """Enregistrement d'une base fictive (le dict lui-même, modifiable)."""
    return base["tables"][table][str(ident)]["v"]


def fiche_liee(base, cle, staff_id, person_id, **champs):
    """Fiche de collaborateur (staff) du compte fictif « cle », active, liée à son compte : ses heures et ses frais sont « à lui »
    → la base. (Sur un serveur déjà lancé : ServeurNAS.lier_staff.)"""
    ajouter(base, "staff", dict({"ID": staff_id, "INITIALS": COMPTES_FICTIFS[cle]["INITIALS"], "ISACTIVE": 1, "SORTORDER": 1,
                                 "PERSON_ID": person_id, "JOININGDATE": "2020-01-01"}, **champs))
    i = COMPTES_FICTIFS[cle]["ID"]
    return ajouter(base, "appuser_staff", {"ID": i + 900, "APPUSER_ID": i, "STAFFS_ID": staff_id})


def jeu_de_privileges(base, droits, cle=None):
    """Jeu de privilèges fictif (« droits » : codes du serveur, ex. « 4,8; » = contrôle des heures) → la base. cle : compte fictif qui le
    reçoit par une fonction fictive ; sans cle, la base a un jeu que personne n'a. Un second appel remplace le premier."""
    ajouter(base, "approle", {"ID": 9601, "NAME": "Jeu fictif", "NAMEFR": "Jeu fictif des tests", "RIGHTS": droits})
    if cle:
        ajouter(base, "appcompanyrole", {"ID": 9602, "NAME": "Fonction fictive", "NAMEFR": "Fonction fictive des tests"})
        ajouter(base, "appcompanyrole_approle", {"ID": 9603, "APPCOMPANYROLE_ID": 9602, "APPROLES_ID": 9601})
        ajouter(base, "appuser_appcompanyrole", {"ID": 9604, "APPUSER_ID": COMPTES_FICTIFS[cle]["ID"], "APPCOMPANYROLES_ID": 9602})
    return base


# Droits de Profils et accès, tous au plus haut (le cas le plus large : ce qui reste caché l'est quels que soient les réglages)
DROITS_AU_PLUS_HAUT = {"projets_voir": "tous", "projets_modifier": "tous", "heures": "toutes", "frais": "tous", "chantier": "ecriture",
                       "pv": "validation", "documents": "depot", "contacts": "ecriture", "equipe": "taux", "contrats": "edition",
                       "factures": "edition", "finances": "toutes", "bibliotheque": "ecriture", "reglages": "oui"}

# Base de la feuille d'heures : le membre lié au compte, son affaire (en cours) et son inscription d'heures à contrôler
STAFF_FH, PERS_FH, PROJET_FH, HEURE_FH = 9502, 9551, 9701, 9801
COLLEGUE_FH, PERS_COLLEGUE_FH, HEURE_COLLEGUE_FH = 9503, 9552, 9804


def base_feuille(compte, jour=None):
    """Base fictive : un membre de l'équipe lié au compte donné, une affaire en cours (« 88ESS ») dont il est collaborateur, une
    inscription d'heures saisie (à contrôler) de 8 h à 10 h, le jour donné (défaut : lundi de la semaine en cours)."""
    auj = datetime.date.today()
    j = jour or auj - datetime.timedelta(days=auj.weekday())
    b = base_avec(
        project=[{"ID": PROJET_FH, "NUMBER": "88ESS", "TITLE": "Affaire fictive des tests", "PROJECTSTATECODE": 2}],
        projectmember=[{"ID": 9911, "PROJECT_ID": PROJET_FH, "TEAMROLECODE": 12, "RESPCONTACT_ID": PERS_FH, "CONTACT_ID": PERS_FH}],
        timelog=[{"ID": HEURE_FH, "STAFF_ID": STAFF_FH, "PROJECT_ID": PROJET_FH, "TIMEYEAR": j.year, "TIMEMONTH": j.month - 1,
                  "TIMEDAY": j.day, "STARTHOUR": 8, "STARTMINUTE": 0, "ENDHOUR": 10, "ENDMINUTE": 0, "TIMEHOUR1": 8, "TIMEMINUTE1": 0,
                  "TIMEHOUR2": 10, "TIMEMINUTE2": 0, "TIMEPERIOD": 2, "TIMELOGSTATECODE": 0, "ISCHARGEABLE": 1, "ISCHARGED": 0,
                  "DESCRIPTION": "inscription fictive"}])
    return fiche_liee(b, compte, STAFF_FH, PERS_FH, INITIALS="EFH")


def inscription(base, ident, **champs):
    """Autre inscription d'heures : copie de celle de base_feuille (HEURE_FH), champs changés → la base."""
    return ajouter(base, "timelog", dict(copy.deepcopy(enregistrement(base, "timelog", HEURE_FH)), ID=ident, **champs))


def base_controleur(jour=None):
    """base_feuille du chef de projet + le contrôle des heures d'affaire (jeu de privilèges « 4,8 ») + une collègue qui a une inscription
    (HEURE_COLLEGUE_FH) sur son affaire, le même jour."""
    b = jeu_de_privileges(base_feuille("cdp", jour), "4,8;", "cdp")
    ajouter(b, "staff", {"ID": COLLEGUE_FH, "INITIALS": "EFC", "ISACTIVE": 1, "PERSON_ID": PERS_COLLEGUE_FH, "JOININGDATE": "2020-01-01"})
    return inscription(b, HEURE_COLLEGUE_FH, STAFF_ID=COLLEGUE_FH, DESCRIPTION="inscription fictive de la collègue")


# Base d'un contrôle des coûts : une affaire en cours (configuration) et son document
PROJET_CC, DOC_CC, VARIANTE_CC = 9741, 9751, "Variante fictive des tests"


def base_controle_des_couts(**contenu):
    """Base fictive : une affaire (« 88CCO ») et un contrôle des coûts de cette affaire (VARIANTE_CC) ; contenu : listes du document
    (mutations=[…], contrats=[…], paiements=[…]…), les autres vides."""
    doc = {"ID": DOC_CC, "id": DOC_CC, "projetId": PROJET_CC, "entete": {}, "parametres": {}}
    doc.update({k: [] for k in ("positions", "entreprises", "ecritures", "contrats", "mutations", "paiements", "ordresPaiement",
                                "arretes", "annexes")})
    doc.update(contenu)
    return base_avec(
        project=[{"ID": PROJET_CC, "NUMBER": "88CCO", "TITLE": "Affaire fictive des coûts", "PROJECTSTATECODE": 2}],
        costcontroldocument=[{"ID": DOC_CC, "PROJECT_ID": PROJET_CC, "VERSION": VARIANTE_CC, "VERSIONNUMBER": 1, "STATECODE": 1}],
        costcontrol=[doc])


AUTRE_SESSION = "autre-poste-fictif"


def verrou_d_un_autre_poste(table, doc):
    """Verrou d'ouverture posé par une autre session (COMPTE_VERIF) sur un document → enregistrement de « documentlock »."""
    return {"ID": "%s:%s" % (table, doc), "T": table, "DOCUMENT_ID": doc, "USERID": COMPTE_VERIF["USERID"],
            "MODIFIED": "2026-12-01T08:00:00", "SESSION": AUTRE_SESSION}


# ───────────────────────────── client HTTP (cookies, Host, Origin réglables) ─────────────────────────────
class Reponse:
    def __init__(self, statut, entetes, corps):
        self.statut, self.entetes, self.corps = statut, entetes, corps

    @property
    def texte(self):
        return self.corps.decode("utf-8", "replace")

    @property
    def json(self):
        """Corps JSON décodé, ou None."""
        try:
            return json.loads(self.corps.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None

    def __repr__(self):
        return "<Reponse %d %s>" % (self.statut, self.texte[:120])


class ClientHTTP:
    """Client HTTP minimal vers 127.0.0.1:port. Chaque requête porte Host (défaut « 127.0.0.1:port »), et selon le réglage :
    Origin (POST seulement, ou toutes les requêtes si origine_get), Sec-Fetch-Site, X-Forwarded-For (ip : simule un autre poste
    derrière le relais local), les en-têtes de « entetes_defaut », puis les cookies reçus. Les « entetes » d'une requête
    s'ajoutent en dernier ; une valeur None retire l'en-tête."""

    def __init__(self, port, hote=None, origine=None, origine_get=False, sec_fetch_site=None, ip=None, entetes_defaut=None):
        self.port = port
        self.hote = hote or "127.0.0.1:%d" % port
        self.origine, self.origine_get, self.sec_fetch_site, self.ip = origine, origine_get, sec_fetch_site, ip
        self.entetes_defaut = dict(entetes_defaut or {})
        self.cookies = {}

    def requete(self, methode, chemin, corps=None, entetes=None, delai=60):
        H = {"Host": self.hote}
        if self.sec_fetch_site:
            H["Sec-Fetch-Site"] = self.sec_fetch_site
        if self.origine is not None and (methode != "GET" or self.origine_get):
            H["Origin"] = self.origine
        if self.ip:
            H["X-Forwarded-For"] = self.ip
        H.update(self.entetes_defaut)
        if self.cookies:
            H["Cookie"] = "; ".join("%s=%s" % kv for kv in self.cookies.items())
        if corps is not None and not isinstance(corps, (bytes, bytearray)):
            corps = json.dumps(corps).encode("utf-8")
            H["Content-Type"] = "application/json"
        if corps is not None:
            H["Content-Length"] = str(len(corps))
        elif methode == "POST":
            H["Content-Length"] = "0"
        H.update(entetes or {})
        H = {k: v for k, v in H.items() if v is not None}
        cx = http.client.HTTPConnection("127.0.0.1", self.port, timeout=delai)
        try:
            cx.putrequest(methode, chemin, skip_host=True, skip_accept_encoding=True)
            for k, v in H.items():
                cx.putheader(k, v)
            cx.endheaders(corps)
            r = cx.getresponse()
            d = r.read()
            if (r.getheader("Content-Encoding") or "").lower() == "gzip":
                d = gzip.decompress(d)
            for sc in r.msg.get_all("Set-Cookie") or []:
                nom, _, reste = sc.partition("=")
                val = reste.split(";", 1)[0]
                if "max-age=0" in sc.lower().replace(" ", "") or not val:
                    self.cookies.pop(nom.strip(), None)
                else:
                    self.cookies[nom.strip()] = val
            return Reponse(r.status, {k.lower(): v for k, v in r.getheaders()}, d)
        finally:
            cx.close()

    def get(self, chemin, **k):
        return self.requete("GET", chemin, **k)

    def post(self, chemin, corps=None, **k):
        return self.requete("POST", chemin, corps, **k)


# ───────────────────────────── (1) serveur du NAS : copie de serveur_deltasub.py ─────────────────────────────
_LANCEUR_NAS = r'''# Lanceur d'essai (outillage des tests) : la copie du serveur du NAS, liée à 127.0.0.1 seulement.
import importlib.util, sys
chemin, port = sys.argv[1], int(sys.argv[2])
spec = importlib.util.spec_from_file_location("serveur_essai", chemin)
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
_Base = S.ServeurBorne
class _Local(_Base):
    def __init__(self, adresse, *a, **k):
        _Base.__init__(self, ("127.0.0.1", adresse[1]), *a, **k)
S.ServeurBorne = _Local
sys.argv = [chemin, "--port", str(port)]
S.main()
'''
# Horloge de la copie avancée de N secondes (redemarrer(avance_jours=…)) : frontière du système, placée avant la copie du serveur.
_PRELUDE_HORLOGE = "import time as _t\n_t0 = _t.time\n_t.time = lambda: _t0() + %d\n"


class ServeurNAS:
    """Copie de serveur_deltasub.py sur 127.0.0.1:<port libre>, base temporaire (DELTASUB_DB), page SUBGestion3 construite hors
    du dépôt (mode bureau : ouverture de session exigée).
        nas = ServeurNAS(base="fictive")        # "fictive" (base_fictive()), "test" (base de test hors dépôt), None (vide) ou un dict
        nas.demarrer()                          # import de la base par la commande locale, puis serveur
        nas.administrateur("essai.admin", mdp)  # premier administrateur : commande locale --mot-de-passe … --administrateur
        adm = nas.connecter("essai.admin", mdp) # ClientHTTP avec le cookie de session
        nas.arreter()
    env : variables en plus (ex. {"DELTASUB_COMPTES_BLOQUES": "x"}). Utilisable avec « with »."""

    def __init__(self, base="fictive", env=None, page=None, reseau=None):
        self.base, self.env_sup, self.page, self.reseau = base, dict(env or {}), page, reseau
        self.dossier = self.port = self.proc = None

    # -- préparation --
    def _env(self):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("DELTASUB_", "SUBGESTION_"))}
        e.update(DELTASUB_DB=os.path.join(self.dossier, "donnees", "base.sqlite"), DELTASUB_PAGE="SUBGestion3.html",
                 DELTASUB_APP=os.path.join(self.dossier, "app"), DELTASUB_SAUVEGARDES=os.path.join(self.dossier, "sauvegardes"),
                 TMPDIR=os.path.join(self.dossier, "tmp"))
        e.update(self.env_sup)
        return e

    def commande(self, *args, entree=None, delai=300):
        """Commande locale de la copie (comme dans le terminal du conteneur) → subprocess.CompletedProcess (texte)."""
        return subprocess.run([PYTHON, "-I", self.copie] + list(args), input=entree, env=self._env(), capture_output=True,
                              text=True, timeout=delai, cwd=self.dossier)

    def _importer_cli(self, donnees):
        if isinstance(donnees, str):
            f = donnees
        else:
            f = os.path.join(self.dossier, "tmp", "base_import.json.gz")
            with gzip.open(f, "wt", encoding="utf-8") as g:
                json.dump(donnees, g)
        r = self.commande("--importer-base", f)
        if r.returncode:
            raise RuntimeError("import de la base refusé :\n" + (r.stdout + r.stderr)[-1500:])

    def demarrer(self):
        if self.base == "test":
            base = base_test_ou_sauter()
        elif self.base == "fictive":
            base = base_fictive()
        else:
            base = self.base
        self.dossier = dossier_temp("sgtests_nas_")
        for x in ("app", "donnees", "sauvegardes", "tmp"):
            os.makedirs(os.path.join(self.dossier, x))
        self.copie = os.path.join(self.dossier, "app", "serveur_deltasub.py")
        shutil.copy(os.path.join(RACINE, "serveur_deltasub.py"), self.copie)
        shutil.copy(self.page or construire_page(), os.path.join(self.dossier, "app", "SUBGestion3.html"))
        if base is not None:
            self._importer_cli(base)
        self.port = port_libre()
        self.journal = os.path.join(self.dossier, "serveur.log")
        return self._lancer()

    def redemarrer(self, avance_jours=0):
        """Arrête puis relance la copie sur la MÊME base et le même port ; avance_jours : horloge du serveur avancée d'autant."""
        self.arreter()
        return self._lancer(avance_jours)

    def _lancer(self, avance_jours=0):
        lanceur = os.path.join(self.dossier, "lanceur_nas.py")
        with open(lanceur, "w", encoding="utf-8") as f:
            f.write((_PRELUDE_HORLOGE % (avance_jours * 86400) if avance_jours else "")
                    + (self.reseau.prelude() if self.reseau else "") + _LANCEUR_NAS)
        self.proc = lancer([PYTHON, "-I", lanceur, self.copie, str(self.port)], env=self._env(), journal=self.journal,
                           cwd=self.dossier)
        def pret():
            if self.proc.poll() is not None:
                raise RuntimeError("le serveur du NAS s'est arrêté :\n" + self.lire_journal()[-2000:])
            try:
                return self.client().get("/api/ping", delai=2).statut == 200
            except OSError:
                return False
        attendre(pret, 60, message="serveur du NAS injoignable")
        return self

    def lire_journal(self):
        try:
            with open(self.journal, encoding="utf-8", errors="replace") as f:
                return f.read()
        except (OSError, TypeError):
            return ""

    def arreter(self):
        arreter_processus(self.proc)

    def __enter__(self):
        return self.demarrer()

    def __exit__(self, *a):
        self.arreter()

    # -- clients et comptes --
    @property
    def url(self):
        return "http://127.0.0.1:%d" % self.port

    def client(self, hote=None, origine="auto", sec_fetch_site="same-origin", ip=None):
        """Client qui se comporte comme un fetch de la page : Sec-Fetch-Site same-origin ; Origin = l'adresse de l'app sur les
        POST. origine=None ou sec_fetch_site=None : en-tête absent ; ip : poste simulé (X-Forwarded-For du relais local)."""
        h = hote or "127.0.0.1:%d" % self.port
        return ClientHTTP(self.port, hote=h, origine=("http://" + h) if origine == "auto" else origine,
                          sec_fetch_site=sec_fetch_site, ip=ip)

    def administrateur(self, userid, mdp):
        """Premier administrateur : commande locale --mot-de-passe USERID --administrateur (mot de passe sur l'entrée standard)."""
        r = self.commande("--mot-de-passe", userid, "--administrateur", entree="%s\n%s\n" % (mdp, mdp))
        if r.returncode:
            raise RuntimeError("commande --administrateur refusée : " + (r.stdout + r.stderr)[-800:])
        return r

    def mot_de_passe(self, userid, mdp):
        """Mot de passe posé par la commande locale (sans changer le profil)."""
        r = self.commande("--mot-de-passe", userid, entree="%s\n%s\n" % (mdp, mdp))
        if r.returncode:
            raise RuntimeError("commande --mot-de-passe refusée : " + (r.stdout + r.stderr)[-800:])
        return r

    def connecter(self, userid, mdp, ip=None, client=None):
        """POST /api/login (override: true) → ClientHTTP muni du cookie de session ; AssertionError si refusé."""
        cl = client or self.client(ip=ip)
        r = cl.post("/api/login", {"userid": userid, "password": mdp, "override": True})
        if r.statut != 200 or "ds_session" not in cl.cookies:
            raise AssertionError("connexion de %s refusée : %r" % (userid, r))
        return cl

    def admin_fictif(self):
        """Base fictive : « essai.admin » devient administrateur (commande locale) → client connecté."""
        c = COMPTES_FICTIFS["admin"]
        self.administrateur(c["USERID"], c["mdp"])
        return self.connecter(c["USERID"], c["mdp"])

    def ids(self, admin, table, n=1):
        r = admin.get("/api/ids?t=%s&n=%d" % (table, n))
        if r.statut != 200:
            raise AssertionError("identifiants refusés : %r" % r)
        return r.json

    def commit(self, client, ops):
        """POST /api/commit {ops} → Reponse."""
        return client.post("/api/commit", {"ops": ops})

    def creer_compte(self, admin, userid, nom, initiales="", actif=True):
        """Nouveau compte (appuser) créé par l'API avec la session d'un administrateur → ID."""
        i = self.ids(admin, "appuser")[0]
        r = self.commit(admin, [{"t": "appuser", "id": i, "bseq": 0, "val": {"ID": i, "USERID": userid, "NAME": nom,
                                 "INITIALS": initiales, "ISENABLED": 1 if actif else 0, "LANGUAGECODE": 2}}])
        if r.statut != 200:
            raise AssertionError("création du compte refusée : %r" % r)
        return i

    def donner_profil(self, admin, appuser_id, profil):
        """Profil SUBGestion (admin, concepteur, cdp, collab) enregistré par l'API (collection sgacces)."""
        k = "user:%s" % appuser_id
        snap = admin.get("/api/snapshot?t=sgacces").json or {}
        bseq = 0
        try:
            bseq = int((((snap.get("tables") or {}).get("sgacces") or {}).get(k) or {}).get("s") or 0)
        except (AttributeError, TypeError, ValueError):
            bseq = 0
        r = self.commit(admin, [{"t": "sgacces", "id": k, "bseq": bseq,
                                 "val": {"ID": k, "APPUSER_ID": int(appuser_id), "PROFIL": profil}}])
        if r.statut != 200:
            raise AssertionError("profil refusé : %r" % r)
        return r

    def donner_droits(self, admin, profil, droits):
        """Réglages ▸ Profils et accès : droits du profil (« cdp », « collab ») enregistrés par l'API (les autres gardent leur défaut)."""
        k = "role:" + profil
        e = (((admin.get("/api/snapshot?t=sgacces").json or {}).get("tables") or {}).get("sgacces") or {}).get(k) or {}
        r = self.commit(admin, [{"t": "sgacces", "id": k, "bseq": e.get("s") or 0, "val": {"ID": k, "DROITS": droits}}])
        if r.statut != 200:
            raise AssertionError("droits refusés : %r" % r)

    def deposer_kv(self, client, cle, valeur):
        """Donnée Facturation partagée (POST /api/kv) remplacée par « valeur », sur la version servie à ce client."""
        r = client.post("/api/kv", {"k": cle, "v": json.dumps(valeur), "base": self.kv(client, cle).get("ver")})
        if r.statut != 200:
            raise AssertionError("donnée « %s » refusée : %r" % (cle, r))

    def code_activation(self, admin, appuser_id):
        """POST /api/activation/code → code (texte) ; AssertionError si refusé."""
        r = admin.post("/api/activation/code", {"appuser_id": str(appuser_id)})
        if r.statut != 200:
            raise AssertionError("code refusé : %r" % r)
        return r.json["code"]

    def activer(self, userid, code, mdp, ip=None):
        """Première connexion par code (POST /api/activation) → ClientHTTP connecté ; AssertionError si refusé."""
        cl = self.client(ip=ip)
        r = cl.post("/api/activation", {"userid": userid, "code": code, "new": mdp, "confirm": mdp})
        if r.statut != 200:
            raise AssertionError("activation refusée : %r" % r)
        return cl

    def compte_actif(self, admin, cle, profil=None, ip=None):
        """Compte de COMPTES_FICTIFS (« cdp », « collab »…) : profil SUBGestion (défaut : la clé), code d'activation, première connexion
        → ClientHTTP connecté. ip : poste simulé (les essais sont comptés par adresse : un ip par compte)."""
        c = COMPTES_FICTIFS[cle]
        self.donner_profil(admin, c["ID"], profil or cle)
        return self.activer(c["USERID"], self.code_activation(admin, c["ID"]), c["mdp"], ip=ip)

    def lier_staff(self, admin, appuser_id, staff=None):
        """Fiche de collaborateur (staff) liée au compte (appuser_staff) : ses heures et frais sont « à lui » → ID du staff.
        staff : champs en plus (défaut {"SORTORDER": 1})."""
        st, lien = self.ids(admin, "staff")[0], self.ids(admin, "appuser_staff")[0]
        r = self.commit(admin, [{"t": "staff", "id": st, "bseq": 0, "val": dict({"ID": st, "SORTORDER": 1}, **(staff or {}))},
                                {"t": "appuser_staff", "id": lien, "bseq": 0,
                                 "val": {"ID": lien, "APPUSER_ID": int(appuser_id), "STAFFS_ID": st}}])
        if r.statut != 200:
            raise AssertionError("fiche de collaborateur refusée : %r" % r)
        return st

    def table(self, client, table):
        """Enregistrements d'une table tels que le serveur les sert à ce client → {identifiant: {"s": version, "v": valeur}}, sans les supprimés."""
        r = client.get("/api/snapshot?t=" + table)
        if r.statut != 200:
            raise AssertionError("table « %s » illisible : %r" % (table, r))
        return {i: e for i, e in (r.json["tables"].get(table) or {}).items() if e.get("v")}

    def kv(self, client, cle):
        """Donnée Facturation partagée telle que le serveur la sert à ce client (GET /api/kv?since=0) → {"v", "ver", …} ou {}."""
        return ((client.get("/api/kv?since=0").json or {}).get("items") or {}).get(cle) or {}


# ───────────────────────────── (2) serveur du Mac : copie de fact_backup_server.py ─────────────────────────────
# Fenêtres du Mac simulées : « osascript » et « open » remplacés, dans le PATH du serveur, par ces petits scripts. Réponse aux
# fenêtres (fichier « reponse ») : accepter | refuser | abandon | impossible (automatisation refusée par macOS, -1743).
# Sélecteur du Finder (« choose file / folder ») : chemin du fichier « choix » si la réponse est « accepter », sinon annulé.
_FAUX_OSASCRIPT = r'''#!/bin/sh
D="$(cd "$(dirname "$0")/.." && pwd)"
printf '%s\n' "$*" | tr '\n' ' ' >> "$D/osascript.log"; printf '\n' >> "$D/osascript.log"
R=$(cat "$D/reponse" 2>/dev/null || echo accepter)
S=$(cat "$D/retard" 2>/dev/null); if [ -n "$S" ]; then sleep "$S"; fi
if [ "$R" = impossible ]; then
  echo "execution error: Not authorized to send Apple events to System Events. (-1743)" >&2; exit 1
fi
case "$*" in
  *"choose folder"*|*"choose file"*)
    C=$(cat "$D/choix" 2>/dev/null)
    if [ "$R" = accepter ] && [ -n "$C" ]; then echo "$C"; else echo "__CANCELLED__"; fi; exit 0;;
  *"display dialog"*)
    case "$R" in accepter) echo "__OK__";; refuser) echo "__REFUS__";; *) echo "__ABANDON__";; esac; exit 0;;
esac
exit 0
'''
_FAUX_OPEN = r'''#!/bin/sh
D="$(cd "$(dirname "$0")/.." && pwd)"
printf '%s\n' "$*" >> "$D/open.log"
exit 0
'''


class ServeurMac:
    """Copie de fact_backup_server.py sur 127.0.0.1:<port libre> ; dossiers temporaires (FACT_BACKUP_DIR, GESTION_BACKUP_DIR,
    SG_CLE_DIR, SG_ANNEXES_RACINES, TMPDIR) ; fenêtres du Mac et « open » simulées.
        mac = ServeurMac(reponse="accepter").demarrer()
        cl = mac.client()                 # origine « null » (page ouverte par double-clic), sans clé
        cl.get("/info")                   # 401 {"erreur":"cle"}
        mac.appairer(cl)                  # POST /appairer (fenêtre simulée) ; la clé est mise sur le client
        mac.repondre("refuser"); mac.retarder(4); mac.choisir("/chemin") ; mac.fenetres() ; mac.ouvertures()
        mac.arreter()
    origines : origines admises en plus (SG_ORIGINES)."""

    def __init__(self, reponse="accepter", origines=(), env=None, reseau=None):
        assert reponse in MAC_REPONSES
        self.reponse0, self.origines, self.env_sup, self.reseau = reponse, tuple(origines), dict(env or {}), reseau
        self.dossier = self.port = self.proc = None

    def chemin(self, *p):
        return os.path.join(self.dossier, *p)

    def demarrer(self):
        self.dossier = dossier_temp("sgtests_mac_")
        for x in ("sauvegardes", "gestion", "cles", "annexes", "tmp", "bin", "app"):
            os.makedirs(self.chemin(x))
        os.chmod(self.chemin("cles"), 0o700)
        for nom, txt in (("osascript", _FAUX_OSASCRIPT), ("open", _FAUX_OPEN)):
            with open(self.chemin("bin", nom), "w") as f:
                f.write(txt)
            os.chmod(self.chemin("bin", nom), 0o755)
        self.repondre(self.reponse0)
        self.copie = self.chemin("app", "fact_backup_server.py")
        shutil.copy(os.path.join(RACINE, "fact_backup_server.py"), self.copie)
        self.port = port_libre()
        e = dict(os.environ)
        e.update(FACT_BACKUP_PORT=str(self.port), FACT_BACKUP_DIR=self.chemin("sauvegardes"),
                 GESTION_BACKUP_DIR=self.chemin("gestion"), SG_CLE_DIR=self.chemin("cles"),
                 SG_ANNEXES_RACINES=self.chemin("annexes"), TMPDIR=self.chemin("tmp"),
                 SG_ORIGINES=",".join(self.origines), PATH=self.chemin("bin") + os.pathsep + os.environ.get("PATH", ""))
        e.update(self.env_sup)
        self.journal = self.chemin("serveur.log")
        args = [PYTHON, "-I", self.copie]
        if self.reseau:   # réseau simulé : la copie est lancée après le prélude (DNS, routes, certificat d'essai)
            lanceur = self.chemin("lanceur_mac.py")
            with open(lanceur, "w", encoding="utf-8") as f:
                f.write(self.reseau.prelude() + _LANCEUR_MAC)
            args = [PYTHON, "-I", lanceur, self.copie]
        self.proc = lancer(args, env=e, journal=self.journal, cwd=self.chemin("app"))
        def pret():
            if self.proc.poll() is not None:
                raise RuntimeError("le serveur du Mac s'est arrêté :\n" + self.lire_journal()[-2000:])
            try:
                return ClientHTTP(self.port).get("/ping", delai=2).statut == 200
            except OSError:
                return False
        attendre(pret, 30, message="serveur du Mac injoignable")
        return self

    def lire_journal(self):
        try:
            with open(self.journal, encoding="utf-8", errors="replace") as f:
                return f.read()
        except (OSError, TypeError):
            return ""

    def arreter(self):
        arreter_processus(self.proc)

    def __enter__(self):
        return self.demarrer()

    def __exit__(self, *a):
        self.arreter()

    # -- fenêtres du Mac simulées --
    def repondre(self, reponse):
        """Réponse des prochaines fenêtres : accepter | refuser | abandon | impossible."""
        assert reponse in MAC_REPONSES, reponse
        with open(self.chemin("reponse"), "w") as f:
            f.write(reponse)

    def retarder(self, secondes):
        """Les prochaines fenêtres restent ouvertes « secondes » avant de répondre (0 : réponse immédiate)."""
        with open(self.chemin("retard"), "w") as f:
            f.write(str(secondes) if secondes else "")

    def choisir(self, chemin):
        """Fichier ou dossier rendu par le sélecteur du Finder (None : annulé)."""
        with open(self.chemin("choix"), "w") as f:
            f.write(chemin or "")

    def _lignes(self, nom):
        try:
            with open(self.chemin(nom), encoding="utf-8", errors="replace") as f:
                return [x for x in f.read().splitlines() if x.strip()]
        except OSError:
            return []

    def _attendre_lignes(self, nom, au_moins, delai):
        fin = time.time() + delai
        while True:
            L = self._lignes(nom)
            if len(L) >= au_moins or time.time() >= fin:
                return L
            time.sleep(0.05)

    def fenetres(self, au_moins=0, delai=5):
        """Appels d'osascript reçus (texte des scripts AppleScript, un par appel) ; attend d'en avoir « au_moins »."""
        return self._attendre_lignes("osascript.log", au_moins, delai)

    def ouvertures(self, au_moins=0, delai=5):
        """Appels de la commande « open » (arguments, un appel par ligne ; « open » est lancé sans attendre par le serveur :
        passer au_moins=1 pour attendre le premier)."""
        return self._attendre_lignes("open.log", au_moins, delai)

    # -- clients --
    def client(self, origine="null", cle=None, hote=None):
        """Client d'une page : Origin envoyé sur toutes les requêtes (fetch CORS) ; « cle » → en-tête X-SG-Cle."""
        cl = ClientHTTP(self.port, hote=hote, origine=origine, origine_get=True)
        if cle:
            cl.entetes_defaut["X-SG-Cle"] = cle
        return cl

    def appairer(self, client):
        """POST /appairer ; si accepté, la clé est posée sur le client. → Reponse."""
        r = client.post("/appairer")
        if r.statut == 200 and (r.json or {}).get("cle"):
            client.entetes_defaut["X-SG-Cle"] = r.json["cle"]
        return r

    def page_appairee(self, origine="null"):
        """Client d'une page déjà appairée (fenêtre « Autoriser » acceptée) ; AssertionError si l'appairage est refusé."""
        cl = self.client(origine=origine)
        r = self.appairer(cl)
        if r.statut != 200 or "X-SG-Cle" not in cl.entetes_defaut:
            raise AssertionError("appairage refusé : %r" % r)
        return cl


# ───────────────────────────── (1)+(2) réseau simulé : faux site https pour les relais internet ─────────────────────────────
# Frontière du système pour les essais des relais (/proxy du Mac, /api/proxy du NAS), sans internet : un faux site https tourne
# dans le processus des tests (127.0.0.1, certificat d'essai fait par openssl) ; dans la COPIE du serveur seulement, un prélude
# détourne la résolution DNS (noms fictifs → adresses données), les connexions (adresse:443 du site → 127.0.0.1:<port du site>,
# toute autre adresse détournée → refusée, jamais internet) et ajoute le certificat d'essai à la confiance de ssl.
_LANCEUR_MAC = r"""
import runpy, sys
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")
"""

_PRELUDE_RESEAU = r"""# Prélude d'essai (outillage des tests) : réseau simulé dans CE processus seulement.
import json as _rj, socket as _rs, ssl as _rssl
_RC = _rj.loads(%r)
_RNOMS = {k.lower(): list(v) for k, v in _RC["noms"].items()}
_RROUTES = {k: (v[0], int(v[1])) for k, v in _RC["routes"].items()}
_RDET = {ip for v in _RNOMS.values() for ip in v}
_r_gai = _rs.getaddrinfo
def _r_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    h = (host.decode("ascii", "replace") if isinstance(host, bytes) else str(host or "")).rstrip(".").lower()
    if h in _RNOMS:
        p = int(port or 0)
        return [(_rs.AF_INET, _rs.SOCK_STREAM, _rs.IPPROTO_TCP, "", (ip, p)) for ip in _RNOMS[h]]
    return _r_gai(host, port, family, type, proto, flags)
def _r_route(adresse):
    if isinstance(adresse, tuple) and len(adresse) >= 2:
        cle = "%%s:%%s" %% (adresse[0], adresse[1])
        if cle in _RROUTES:
            return _RROUTES[cle]
        if str(adresse[0]) in _RDET:
            raise ConnectionRefusedError("adresse simulée injoignable : " + cle)
    return adresse
class _RSocket(_rs.socket):
    def connect(self, adresse):
        return super().connect(_r_route(adresse))
    def connect_ex(self, adresse):
        return super().connect_ex(_r_route(adresse))
_rs.getaddrinfo = _r_getaddrinfo
_rs.socket = _RSocket
_r_cdc = _rssl.create_default_context
def _r_create_default_context(*a, **k):
    c = _r_cdc(*a, **k)
    c.load_verify_locations(_RC["ca"])
    return c
_rssl.create_default_context = _r_create_default_context
"""

_CNF_CERT = """[req]
distinguished_name=dn
x509_extensions=ext
prompt=no
[dn]
CN=site d'essai du relais
[ext]
basicConstraints=critical,CA:TRUE
keyUsage=digitalSignature,keyCertSign
extendedKeyUsage=serverAuth
subjectAltName=%s
"""


class ReseauSimule:
    """Faux site https local + résolution DNS détournée dans la copie du serveur (frontière du système).
        reseau = ReseauSimule(
            noms={"doc.essai-relais.ch": ["1.2.3.4"], "prive.essai-relais.ch": ["192.168.1.20"]},   # résolution simulée
            site=("1.2.3.4",),                       # adresses (port 443) qui mènent au faux site ; les autres sont injoignables
            pages={"/a.pdf": (200, {"Content-Type": "application/x-pdf"}, b"%PDF-…")}).demarrer()
        nas = ServeurNAS(reseau=reseau).demarrer() ; mac = ServeurMac(reseau=reseau).demarrer()
        reseau.requetes()                            # chemins reçus par le faux site
    Le certificat du site couvre tous les noms de « noms » ; seul le processus du serveur lui fait confiance."""

    def __init__(self, noms, site=(), pages=None):
        self.noms = {k.lower(): list(v) for k, v in noms.items()}
        self.site, self.pages = tuple(site), dict(pages or {})
        self.serveur = self.port = None
        self._requetes = []

    def demarrer(self):
        import http.server, ssl
        d = dossier_temp("sgtests_reseau_")
        cnf, cle, cert = (os.path.join(d, x) for x in ("cert.cnf", "cle.pem", "cert.pem"))
        with open(cnf, "w", encoding="utf-8") as f:
            f.write(_CNF_CERT % ",".join("DNS:" + n for n in self.noms))
        r = subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", cle, "-out", cert, "-days", "2",
                            "-config", cnf], capture_output=True, text=True, timeout=60)
        if r.returncode or not os.path.isfile(cert):
            raise RuntimeError("certificat d'essai impossible :\n" + (r.stdout + r.stderr)[-1000:])
        self.ca = cert
        reseau = self

        class Page(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                with _VERROU:
                    reseau._requetes.append(self.path)
                statut, entetes, corps = reseau.pages.get(self.path.split("?", 1)[0], (404, {"Content-Type": "text/plain"}, b"absent"))
                self.send_response(statut)
                for k, v in entetes.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(corps)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(corps)

            def log_message(self, *a):
                pass

        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, cle)
        self.serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Page)
        self.serveur.socket = ctx.wrap_socket(self.serveur.socket, server_side=True)
        self.serveur.daemon_threads = True
        self.port = self.serveur.server_address[1]
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        return self

    def prelude(self):
        """Code Python placé avant la copie du serveur (lanceur) : DNS, routes et confiance simulés."""
        conf = {"noms": self.noms, "routes": {"%s:443" % ip: ["127.0.0.1", self.port] for ip in self.site}, "ca": self.ca}
        return _PRELUDE_RESEAU % json.dumps(conf)

    def requetes(self):
        with _VERROU:
            return list(self._requetes)

    def arreter(self):
        if self.serveur:
            self.serveur.shutdown()
            self.serveur.server_close()
            self.serveur = None

    def __enter__(self):
        return self.demarrer()

    def __exit__(self, *a):
        self.arreter()


# ───────────────────────────── (3) Chrome sans fenêtre (protocole de débogage) ─────────────────────────────
class _WS:
    """Websocket client minimal (texte), écrit à la main. Les événements reçus pendant l'attente d'une réponse sont gardés."""

    def __init__(self, url, delai=60):
        assert url.startswith("ws://")
        hp, chemin = url[5:].split("/", 1)
        hote, port = hp.rsplit(":", 1)
        self.s = socket.create_connection((hote, int(port)), timeout=delai)
        cle = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (chemin, hp, cle)).encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            d = self.s.recv(4096)
            if not d:
                raise EOFError("websocket refusé")
            buf += d
        tete, self.buf = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in tete.split(b"\r\n", 1)[0]:
            raise RuntimeError("websocket refusé : %r" % tete[:200])
        self.n, self.evenements = 0, []

    def _lire(self, n):
        while len(self.buf) < n:
            d = self.s.recv(1 << 20)
            if not d:
                raise EOFError
            self.buf += d
        r, self.buf = self.buf[:n], self.buf[n:]
        return r

    def envoyer(self, texte):
        d, m = texte.encode("utf-8"), os.urandom(4)
        n = len(d)
        h = b"\x81" + (bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n))
        self.s.sendall(h + m + bytes(b ^ m[i % 4] for i, b in enumerate(d)))

    def recevoir(self):
        msg = b""
        while True:
            a, b = self._lire(2)
            fin, op, n = a & 0x80, a & 0x0F, b & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._lire(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._lire(8))[0]
            d = self._lire(n)
            if op == 8:
                raise EOFError
            if op in (9, 10):
                continue
            msg += d
            if fin:
                return msg.decode("utf-8", "replace")

    def cmd(self, methode, delai=60, **params):
        self.n += 1
        i = self.n
        self.envoyer(json.dumps({"id": i, "method": methode, "params": params}))
        self.s.settimeout(delai)
        while True:
            r = json.loads(self.recevoir())
            if r.get("id") == i:
                if "error" in r:
                    raise RuntimeError("%s : %s" % (methode, r["error"]))
                return r.get("result", {})
            if "method" in r:
                self.evenements.append(r)

    def fermer(self):
        try:
            self.s.close()
        except OSError:
            pass


class AiguillageMac:
    """Destination, dans le Chrome d'essai, de TOUT appel d'une page vers le port 7788 (Chrome l'y envoie : --host-rules), quel que
    soit l'hôte écrit (127.0.0.1, localhost…) et quelle que soit la page ou l'onglet : jamais le vrai serveur du Mac.
    Sans copie branchée, l'appel est retenu (noté dans « bloques », réponse 503 sans CORS : pour la page, serveur injoignable).
    vers(mac) : appels transmis à la copie (ServeurMac), en-tête Host récrit pour elle ; vers(None) : de nouveau retenus."""
    _SAUTES = ("host", "connection", "keep-alive", "proxy-connection", "transfer-encoding", "content-length", "upgrade", "te",
               "server", "date")

    def __init__(self):
        import http.server
        self.mac_port, self.bloques = None, []
        ai = self

        class Relais(http.server.BaseHTTPRequestHandler):
            def _traiter(self):
                n = int(self.headers.get("Content-Length") or 0)
                corps = self.rfile.read(n) if n else None
                port = ai.mac_port
                if not port:
                    with _VERROU:
                        ai.bloques.append("%s %s" % (self.command, self.path))
                    self._repondre(503, [("Content-Type", "application/json")], b'{"erreur":"bloque_par_les_tests"}')
                    return
                H = {k: v for k, v in self.headers.items() if k.lower() not in AiguillageMac._SAUTES}
                H["Host"] = "127.0.0.1:%d" % port
                if corps is not None:
                    H["Content-Length"] = str(len(corps))
                cx = http.client.HTTPConnection("127.0.0.1", port, timeout=300)
                try:
                    cx.request(self.command, self.path, body=corps, headers=H)
                    r = cx.getresponse()
                    d = r.read()
                    self._repondre(r.status, [(k, v) for k, v in r.getheaders() if k.lower() not in AiguillageMac._SAUTES], d)
                except OSError:
                    self._repondre(502, [("Content-Type", "text/plain")], b"copie du serveur du Mac injoignable")
                finally:
                    cx.close()

            def _repondre(self, statut, entetes, corps):
                self.send_response(statut)
                for k, v in entetes:
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(corps)))
                self.send_header("Connection", "close")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(corps)

            do_GET = do_POST = do_PUT = do_DELETE = do_OPTIONS = do_HEAD = do_PATCH = _traiter

            def log_message(self, *a):
                pass

        self.serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Relais)
        self.serveur.daemon_threads = True
        self.port = self.serveur.server_address[1]
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        with _VERROU:
            _SERVEURS.append(self)

    def vers(self, mac):
        """Copie du serveur du Mac qui reçoit désormais les appels au port 7788 (None : appels retenus)."""
        self.mac_port = mac.port if mac is not None else None

    def regles_chrome(self):
        r = "MAP *:7788 127.0.0.1:%d" % self.port
        return ["--host-rules=" + r, "--host-resolver-rules=" + r]

    def arreter(self):
        if self.serveur:
            self.serveur.shutdown()
            self.serveur.server_close()
            self.serveur = None


class ErreurJS(Exception):
    """Exception levée par une expression évaluée dans la page."""


class Navigateur:
    """Chrome sans fenêtre, profil temporaire, téléchargements refusés, piloté par le protocole de débogage.
        nav = Navigateur().demarrer()
        nav.ouvrir("http://127.0.0.1:7802/SUBGestion3.html")
        nav.evaluer("document.title")             # valeur JSON ; promesses attendues ; ErreurJS si exception
        nav.erreurs_js()                          # exceptions non rattrapées de la page (et promesses rejetées)
        nav.messages()                            # console et journal du navigateur (niveau, texte)
        nav.capturer("/tmp/x.png") ; nav.arreter()"""

    def __init__(self, taille="1500,1050"):
        self.taille = taille
        self.proc = self.ws = None

    def demarrer(self):
        if not os.path.isfile(CHROME):
            raise unittest.SkipTest("Chrome absent (%s) : variable SG_CHROME" % CHROME)
        self.dossier = dossier_temp("sgtests_chrome_")
        self.telechargements = os.path.join(self.dossier, "telechargements")
        os.makedirs(self.telechargements)
        self.port = port_libre()
        self.aiguillage = AiguillageMac()            # port 7788 : jamais le vrai serveur du Mac (voir AiguillageMac)
        self.proc = lancer([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                            "--hide-scrollbars", "--disable-extensions", "--disable-sync", "--disable-background-networking",
                            "--disable-component-update", "--use-mock-keychain", "--password-store=basic",
                            "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
                            "--disable-renderer-backgrounding", "--window-size=" + self.taille,
                            "--user-data-dir=" + os.path.join(self.dossier, "profil"),
                            "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=%d" % self.port]
                           + self.aiguillage.regles_chrome() + ["about:blank"],
                           journal=os.path.join(self.dossier, "chrome.log"))

        def page():
            if self.proc.poll() is not None:
                raise RuntimeError("Chrome s'est arrêté")
            try:
                L = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % self.port, timeout=1).read())
            except Exception:
                return None
            pg = [x for x in L if x.get("type") == "page"]
            return pg[0]["webSocketDebuggerUrl"] if pg else None
        self.ws = _WS(attendre(page, 30, 0.25, "Chrome injoignable"))
        for m in ("Page.enable", "Runtime.enable", "Log.enable"):
            self.ws.cmd(m)
        try:
            self.ws.cmd("Page.setDownloadBehavior", behavior="deny")
        except RuntimeError:
            pass
        try:
            v = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/version" % self.port, timeout=2).read())
            b = _WS(v["webSocketDebuggerUrl"])
            b.cmd("Browser.setDownloadBehavior", behavior="deny")
            b.fermer()
        except Exception:
            pass
        return self

    def onglet(self, url="about:blank"):
        """Second onglet du MÊME Chrome (même profil : cookies et stockage local partagés, comme deux onglets d'un poste) → objet qui
        a les mêmes méthodes (ouvrir, evaluer, erreurs_js, messages, capturer) ; arreter() ne ferme que sa connexion."""
        v = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json/version" % self.port, timeout=2).read())
        b = _WS(v["webSocketDebuggerUrl"])
        try:
            cible = b.cmd("Target.createTarget", url="about:blank")["targetId"]
        finally:
            b.fermer()

        def page():
            L = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/json" % self.port, timeout=1).read())
            pg = [x for x in L if x.get("id") == cible]
            return pg[0]["webSocketDebuggerUrl"] if pg else None
        o = Navigateur.__new__(Navigateur)
        o.taille, o.proc, o.port, o.aiguillage = self.taille, None, self.port, self.aiguillage
        o.ws = _WS(attendre(page, 30, 0.25, "onglet introuvable"))
        for m in ("Page.enable", "Runtime.enable", "Log.enable"):
            o.ws.cmd(m)
        if url != "about:blank":
            o.ouvrir(url)
        return o

    def ouvrir(self, url):
        """Navigue (la liste des événements est vidée) ; attend l'événement de chargement."""
        self.ws.evenements = []
        self.ws.cmd("Page.navigate", url=url)
        attendre(lambda: (self._pomper(), any(e.get("method") == "Page.loadEventFired" for e in self.ws.evenements))[1], 60, 0.2,
                 "page non chargée : " + url)

    def _pomper(self):
        self.ws.cmd("Runtime.evaluate", expression="0")   # les événements émis avant la réponse sont recueillis

    def evaluer(self, expression, attente=120):
        """Évalue une expression (portée globale de la page ; les promesses sont attendues) → valeur JSON."""
        r = self.ws.cmd("Runtime.evaluate", delai=attente + 30, expression=expression, awaitPromise=True, returnByValue=True,
                        userGesture=False)
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            raise ErreurJS(((d.get("exception") or {}).get("description") or d.get("text") or json.dumps(d))[:1500])
        return r.get("result", {}).get("value")

    def erreurs_js(self):
        """Exceptions non rattrapées de la page depuis la dernière ouverture (textes)."""
        self._pomper()
        out = []
        for e in self.ws.evenements:
            if e.get("method") == "Runtime.exceptionThrown":
                d = e["params"]["exceptionDetails"]
                out.append(((d.get("exception") or {}).get("description") or d.get("text") or "")[:1500])
        return out

    def messages(self):
        """Console et journal du navigateur depuis la dernière ouverture → [(niveau, texte)]."""
        self._pomper()
        out = []
        for e in self.ws.evenements:
            if e.get("method") == "Runtime.consoleAPICalled":
                p = e["params"]
                out.append((p.get("type"), " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", []))))
            elif e.get("method") == "Log.entryAdded":
                p = e["params"]["entry"]
                out.append((p.get("level"), p.get("text", "")))
        return out

    def appels_bloques(self):
        """Appels des pages de ce navigateur vers le port 7788 (« MÉTHODE chemin »), retenus avant le vrai serveur du Mac."""
        with _VERROU:
            return list(self.aiguillage.bloques)

    def vers_mac(self, mac):
        """Appels des pages au port 7788 envoyés à cette copie du serveur du Mac (None : de nouveau retenus)."""
        self.aiguillage.vers(mac)

    def couper(self, *motifs):
        """Réseau du navigateur : les adresses données (« * » permis) ne répondent plus ; sans motif : réseau rétabli."""
        self.ws.cmd("Network.enable")
        self.ws.cmd("Network.setBlockedURLs", urls=list(motifs))

    def hors_ligne(self, coupe=True):
        """Tout le réseau du navigateur coupé (True) ou rétabli (False), requêtes en cours comprises."""
        self.ws.cmd("Network.enable")
        self.ws.cmd("Network.emulateNetworkConditions", offline=coupe, latency=0, downloadThroughput=-1, uploadThroughput=-1)

    def capturer(self, fichier):
        r = self.ws.cmd("Page.captureScreenshot", format="png")
        with open(fichier, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        return fichier

    def choisir_fichier(self, selecteur, fichier):
        """Fichier choisi dans un champ « fichier » de la page (comme par la fenêtre du navigateur)."""
        racine = self.ws.cmd("DOM.getDocument", depth=0)["root"]["nodeId"]
        noeud = self.ws.cmd("DOM.querySelector", nodeId=racine, selector=selecteur)["nodeId"]
        self.ws.cmd("DOM.setFileInputFiles", files=[fichier], nodeId=noeud)

    def taper(self, champ_js, texte):
        """Focus sur le champ désigné (expression JS qui rend l'élément), vidé, puis texte tapé comme au clavier (Chrome respecte les
        limites du champ, contrairement à une valeur posée par script)."""
        if not self.evaluer("(()=>{ const e=(%s); if(!e) return false; e.focus(); e.value=''; return document.activeElement===e; })()" % champ_js):
            raise AssertionError("champ introuvable : " + champ_js)
        self.ws.cmd("Input.insertText", text=texte)

    def frapper(self, *touches, rythme=0.25):
        """Vraies touches du clavier, une à une au rythme de la main, dans le champ qui a le curseur : un caractère, ou « Enter », « Tab »."""
        for t in touches:
            time.sleep(rythme)
            code = {"Enter": 13, "Tab": 9}.get(t) or ord(t.upper())
            texte = {"text": "\r"} if t == "Enter" else {"text": t} if len(t) == 1 else {}
            self.ws.cmd("Input.dispatchKeyEvent", type="keyDown", key=t, windowsVirtualKeyCode=code, **texte)
            self.ws.cmd("Input.dispatchKeyEvent", type="keyUp", key=t, windowsVirtualKeyCode=code)

    def poser_gestes(self):
        """window.__geste dans la page affichée (à refaire après chaque ouverture : voir _JS_GESTES)."""
        self.evaluer(_JS_GESTES)

    def arreter(self):
        if self.ws:
            self.ws.fermer()
        arreter_processus(self.proc)
        if self.proc is not None and getattr(self, "aiguillage", None):   # onglet (proc None) : l'aiguillage reste au navigateur
            self.aiguillage.arreter()

    def __enter__(self):
        return self.demarrer()

    def __exit__(self, *a):
        self.arreter()


class ServeurPages:
    """Fichiers servis en http sur 127.0.0.1 (http.server de Python, dossier temporaire), port libre ou donné.
        pages = ServeurPages({"Facturation.html": chemin}).demarrer()   # fichiers copiés ; le premier sert à vérifier le service
        pages.url("Facturation.html") ; pages.origine ; pages.ecrire("autre.html", texte) ; pages.arreter()"""

    def __init__(self, fichiers, port=None):
        self.fichiers, self.port = dict(fichiers), port
        self.proc = None

    def demarrer(self):
        self.dossier = dossier_temp("sgtests_pages_")
        self.www = os.path.join(self.dossier, "www")
        os.makedirs(self.www)
        for nom, chemin in self.fichiers.items():
            shutil.copy(chemin, os.path.join(self.www, nom))
        self.port = self.port or port_libre()
        self.proc = lancer([PYTHON, "-I", "-m", "http.server", str(self.port), "--bind", "127.0.0.1", "--directory", self.www],
                           journal=os.path.join(self.dossier, "http.log"))
        premier = next(iter(self.fichiers), "")

        def pret():
            if self.proc.poll() is not None:
                raise RuntimeError("serveur des pages arrêté (port %d)" % self.port)
            try:
                return ClientHTTP(self.port).get("/" + premier, delai=5).statut == 200
            except OSError:
                return False
        attendre(pret, 30, message="pages injoignables (port %d)" % self.port)
        return self

    @property
    def origine(self):
        return "http://127.0.0.1:%d" % self.port

    def url(self, nom):
        return "%s/%s" % (self.origine, nom)

    def ecrire(self, nom, texte):
        """Autre page de la même origine (texte)."""
        with open(os.path.join(self.www, nom), "w", encoding="utf-8") as f:
            f.write(texte)

    def arreter(self):
        arreter_processus(self.proc)


# Gestes de l'utilisateur dans la page (window.__geste) : ils cliquent, tapent et lisent ce qui est VISIBLE, et attendent leur cible
# (8 s au plus) ; aucun ne dort après coup : le geste suivant, ou attendre_que, attend ce que le précédent a produit.
_JS_GESTES = r"""
(() => { const G = window.__geste = {}, D = document;
  G.attendre = async (f, ms=8000) => { const t=Date.now(); for(;;){ const x=f(); if(x) return x; if(Date.now()-t>=ms) return null;
    await new Promise(r=>setTimeout(r,50)); } };
  G.visible = e => !!(e && e.getClientRects().length);
  /* élément visible dont le texte (ou l'infobulle) contient « texte » : le dernier de la page, donc celui de la fenêtre du dessus */
  G.trouver = (sel, texte='', racine) => [...(racine||D).querySelectorAll(sel)].reverse().find(e => G.visible(e)
     && ((e.textContent||'').replace(/\s+/g,' ').trim().includes(texte) || (e.title||'').includes(texte)));
  G.trouve = async (sel, texte='', racine) => { const e = await G.attendre(() => G.trouver(sel, texte, racine));
     if(!e) throw new Error('introuvable : ' + sel + ' « ' + texte + ' »'); return e; };
  const clic = e => { e.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); e.click(); };
  G.cliquer = async (sel, texte, racine) => { clic(await G.trouve(sel, texte, racine)); return true; };
  G.double = async (sel, texte, racine) => { G.deuxClics(await G.trouve(sel, texte, racine)); return true; };
  /* geste refait tant que « fait » n'est pas vrai : un écran qui se redessine encore (éditeur du contrôle des coûts à l'ouverture) perd un clic */
  G.insister = async (fait, geste, ms=15000) => { const x = await G.attendre(() => { const r = fait(); if(r) return r; geste(); return null; }, ms);
     if(!x) throw new Error('geste sans effet : ' + geste); return x; };
  G.deuxClics = e => { if(e){ clic(e); e.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true})); } };
  const droit = e => { const b = e.getBoundingClientRect();
     e.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:b.left+5,clientY:b.top+5})); };
  G.droit = async (sel, texte, racine) => { droit(await G.trouve(sel, texte, racine)); return true; };
  /* bouton reconnu au dessin de son icône */
  G.icone = async trace => { const e = await G.attendre(() => [...D.querySelectorAll('button')].reverse()
       .find(b => G.visible(b) && [...b.querySelectorAll('path')].some(p => p.getAttribute('d') === trace)));
     if(!e) throw new Error('bouton introuvable : icône ' + trace); clic(e); return true; };
  /* valeur saisie dans le premier champ visible (ou choisie dans une liste déroulante) */
  G.saisir = async (sel, valeur, racine) => { const e = await G.attendre(() => [...(racine||D).querySelectorAll(sel)].find(G.visible));
     if(!e) throw new Error('champ introuvable : ' + sel); e.focus(); e.value = valeur;
     e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); return true; };
  G.touche = (cible, key) => { cible.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true})); return true; };
  /* menu contextuel ouvert par un clic droit sur l'élément visible donné (sélecteur) → [{libellé t, permis}] */
  G.menuDe = async sel => { const e = await G.attendre(() => [...D.querySelectorAll(sel)].find(G.visible));
     if(!e) return 'introuvable : ' + sel; droit(e);
     const m = await G.attendre(() => [...D.querySelectorAll('.menu')].filter(G.visible).pop()); if(!m) return 'menu introuvable';
     return [...m.querySelectorAll('div')].map(d => ({t:d.textContent.trim(), permis:!d.classList.contains('dis')})).filter(x => x.t); };
  /* menu de gauche : entrée proposée ? ; l'ouvrir en dépliant son chapitre et son sous-menu par leur flèche, puis clic */
  const entree = v => D.querySelector('#nx-nav [data-go="' + v + '"]');
  G.propose = v => !!entree(v);
  G.menu = async v => { const e = await G.attendre(() => entree(v), 3000); if(!e) return false;
     for(const [boite, bouton] of [['.nx-g','.nx-gt .ch'],['.nx-sg','.nx-sgt']]){ const g = entree(v).closest(boite);
       if(g && !g.classList.contains('open') && !G.visible(entree(v))) g.querySelector(bouton).dispatchEvent(new MouseEvent('click',{bubbles:true})); }
     if(!await G.attendre(() => G.visible(entree(v)))) return false; entree(v).click();
     return !!await G.attendre(() => { const x = entree(v); return x && x.classList.contains('on'); }); };
  /* recherche ⌘K : résultats affichés pour « texte » (groupe, libellé) ; ouvrir le résultat « titre » */
  G.chercher = async texte => { if(!G.visible(D.getElementById('nx-pq'))) clic(D.getElementById('nx-qbtn'));
     const i = await G.attendre(() => { const x = D.getElementById('nx-pq'); return G.visible(x) && x; }); i.value = texte;
     i.dispatchEvent(new Event('input',{bubbles:true})); let g = '';
     return [...D.querySelectorAll('#nx-pres > *')].flatMap(e => { if(e.classList.contains('nx-pg')){ g = e.textContent; return []; }
       const t = e.querySelector('.t'); return t ? [{g, t:t.childNodes[0].textContent.trim(), e}] : []; }); };
  G.fermerRecherche = () => G.touche(D.getElementById('nx-pq'), 'Escape');
  G.recherche = async titre => { const r = (await G.chercher(titre)).find(x => x.t === titre);
     if(!r){ G.fermerRecherche(); return false; } r.e.click(); return true; };
  /* fenêtre de l'app (la dernière dont le texte contient « titre ») : clic sur son bouton au texte exact, dès qu'il est actif */
  G.dialogue = async (titre, bouton, ms) => { const b = await G.attendre(() => { const d = [...D.querySelectorAll('.dlg')].reverse()
       .find(x => G.visible(x) && x.innerText.includes(titre)); return d && [...d.querySelectorAll('button')]
       .find(x => x.textContent.trim() === bouton && !x.disabled); }, ms); if(!b) return false; clic(b); return true; };
  /* messages de l'app (bandeau) : chacun est noté quand il s'affiche — le texte reste dans la page une fois le bandeau effacé */
  G.messages = [];
  new MutationObserver(L => { if(!L.some(m => m.type === 'childList' && /^(app-)?toast$/.test(m.target.id||'')
       || [...m.addedNodes].some(n => /^(app-)?toast$/.test(n.id||'')))) return;
     const t = D.getElementById('toast') || D.getElementById('app-toast');
     if(t && /\b(on|show)\b/.test(t.className) && t.textContent) G.messages.push(t.textContent); })
   .observe(D.body, {childList:true, subtree:true});
  /* « texte » est-il vraiment à l'écran (élément visible, non transparent), pas seulement écrit dans la page ? */
  G.opaque = e => { for(let x = e; x && x.nodeType === 1; x = x.parentElement){ const c = getComputedStyle(x);
       if(c.display === 'none' || c.visibility === 'hidden' || parseFloat(c.opacity) < 0.5) return false; }
     const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
  G.affiche = texte => [...D.querySelectorAll('body *')].some(e =>
     [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.includes(texte)) && G.opaque(e));
  return true; })()
"""

_JS_PRET = ("(async()=>{ for(let i=0;i<200;i++){ await new Promise(r=>setTimeout(r,300));"
            " if(typeof lbImport==='function'&&/base de ce navigateur est vide/i.test(document.body.innerText)) return 'vide';"
            " if(typeof DS!=='undefined'&&document.querySelector('#main')&&document.querySelector('#main').children.length) return 'pret'; }"
            " return 'rien'; })()")


# dans le cadre Facturation (liste des contrats affichée) : « Marquer comme envoyé » sur la ligne de l'affaire donnée (texte JSON)
JS_MARQUER_ENVOYE = ("const l=await G.attendre(()=>{ const f=document.getElementById('fx-frame'), d=f&&f.contentDocument;"
                     " return d&&[...d.querySelectorAll('#tbody-contrats tr')].find(x=>G.visible(x)&&x.textContent.includes(%s)); },20000);"
                     " if(!l) throw new Error('contrat introuvable dans Facturation'); await G.cliquer('span[title]','Marquer comme envoyé',l);")


class GestesDeLaCoquille:
    """Gestes communs à App et PosteBureau (qui donnent evaluer()) : menu de gauche, recherche ⌘K, essai d'un profil, lecture de l'écran."""

    def geste(self, js, attente=120):
        """Suite de gestes (JS asynchrone ; « G » = window.__geste) dans la page → sa valeur (« return … »)."""
        return self.evaluer("(async()=>{ const G=window.__geste; %s })()" % js, attente)

    def cliquer(self, sel, texte):
        """Clic sur l'élément visible (sélecteur CSS) dont le texte ou l'infobulle contient « texte » (attendu jusqu'à 8 s)."""
        self.geste("return await G.cliquer(%s,%s);" % (json.dumps(sel), json.dumps(texte)))

    def dans_le_menu(self, vue):
        """Le menu de gauche propose-t-il cet écran au profil affiché ?"""
        return self.evaluer("window.__geste.propose(%s)" % json.dumps(vue))

    def ouvrir_par_le_menu(self, vue):
        """Menu de gauche : chapitre et sous-menu dépliés au besoin, clic sur l'entrée ; AssertionError si elle n'est pas proposée."""
        if not self.geste("return await G.menu(%s);" % json.dumps(vue)):
            raise AssertionError("menu de gauche : « %s » pas proposé ou pas ouvert" % vue)

    def ouvrir_par_la_recherche(self, titre):
        """Recherche ⌘K : « titre » tapé, puis clic sur le résultat de ce nom ; AssertionError s'il n'est pas proposé."""
        if not self.geste("return await G.recherche(%s);" % json.dumps(titre)):
            raise AssertionError("recherche ⌘K : « %s » pas proposé" % titre)

    def resultats_de_recherche(self, texte):
        """Recherche ⌘K : « texte » tapé → libellés des résultats affichés (recherche refermée)."""
        return self.geste("const r=await G.chercher(%s); G.fermerRecherche(); return r.map(x=>x.t);" % json.dumps(texte))

    def acces(self, vue, titre):
        """Par où l'utilisateur atteint-il cet écran ? {"menu": entrée du menu de gauche, "recherche": résultat « titre » de ⌘K, "ecran":
        son titre est affiché quand on le demande quand même (reprise de session, historique, épinglé : tous passent par go())}."""
        vu = {"menu": self.dans_le_menu(vue), "recherche": titre in self.resultats_de_recherche(titre)}
        self.ouvrir_ecran(vue)
        return dict(vu, ecran=self.titre() == titre)

    def titre(self):
        """Titre de l'écran affiché (en-tête)."""
        return self.evaluer("document.getElementById('nx-title').textContent.trim()")

    def ouvrir_dans_le_projet(self, numero, groupe, tuile):
        """Projets ▸ Mes projets ▸ l'affaire « numero » ▸ groupe (déplié au besoin) ▸ tuile de la page du projet."""
        self.ouvrir_par_le_menu("nx-mesprojets")
        self.cliquer("#main tr[data-go]", numero)
        self.geste("const h=await G.trouve('#main .sg-pgrp-h',%s); if(h.getAttribute('aria-expanded')!=='true') h.click();"
                   " const t=await G.attendre(()=>[...document.querySelectorAll('#main .sg-tile')].find(x=>G.visible(x)&&x.dataset.dom===%s));"
                   " if(!t) throw new Error('tuile introuvable : '+%s); t.click();" % (json.dumps(groupe), json.dumps(tuile), json.dumps(tuile)))

    def dialogue(self, titre, bouton, delai=20):
        """Fenêtre de l'app dont le texte contient « titre » : clic sur son bouton (texte exact) dès qu'elle est là → False si elle ne
        vient pas dans le délai."""
        return self.geste("return await G.dialogue(%s,%s,%d);" % (json.dumps(titre), json.dumps(bouton), delai * 1000))

    def choisir_une_base(self, nom, octets):
        """Configuration ▸ Données & sauvegarde ▸ « Importer », fichier (nom, octets) choisi ; la question ou le refus s'affiche ensuite. Frontière du
        système : la fenêtre du Finder est remplacée par le champ de fichier posé dans la page (le choix passe par Chrome, comme un vrai choix)."""
        f = os.path.join(dossier_temp("sgtests_import_"), nom)
        with open(f, "wb") as g:
            g.write(octets)
        self.evaluer("(()=>{ const c0=HTMLInputElement.prototype.click; HTMLInputElement.prototype.click=function(){ if(this.type!=='file') return c0.call(this);"
                     " const a=document.getElementById('fichier-essai'); if(a) a.remove(); this.id='fichier-essai'; document.body.append(this); }; return true; })()")
        self.ouvrir_par_le_menu("nx-data")
        self.cliquer("#main button", "Importer")
        self.nav.choisir_fichier("#fichier-essai", f)

    def marquer_envoye(self, affaire):
        """Administration ▸ Facturation ▸ Contrats d'honoraires (cadre Facturation) : clic sur « Marquer comme envoyé » du contrat de cette
        affaire — Facturation enregistre aussitôt sa liste des contrats (sa_contrats)."""
        self.ouvrir_par_le_menu("fx-contrats")
        self.geste(JS_MARQUER_ENVOYE % json.dumps(affaire))

    def texte(self, contient="", delai=10):
        """Texte de l'écran affiché (#main), dès qu'il contient « contient » (au plus « delai » s)."""
        return attendre_que(lambda: self.evaluer("document.querySelector('#main').innerText"), lambda t: contient in t, delai)

    def messages_affiches(self):
        """Messages de l'app (bandeau) affichés depuis l'ouverture de la page ou oublier_les_messages()."""
        return self.evaluer("window.__geste.messages.slice()")

    def oublier_les_messages(self):
        self.evaluer("(window.__geste.messages.length=0, true)")

    def message(self, contient, delai=10):
        """Messages affichés, réunis, dès que l'un contient « contient » (au plus « delai » s)."""
        return attendre_que(lambda: " | ".join(self.messages_affiches()), lambda t: contient in t, delai)

    def sonde_piege(self, piege, texte, delai=10):
        """Texte piégé (balise <img src="piege" onerror="window.__pirate=1">) à l'écran → {"execute", "image", "texte"} : son code a été
        exécuté, une balise en a été faite, « texte » est affiché. On attend le texte, ou l'anomalie (une balise se voit aussitôt)."""
        js = ("({execute:!!window.__pirate, image:!!document.querySelector('img[src=\"'+%s+'\"]'), texte:document.querySelector('#main')"
              ".innerText.includes(%s)})" % (json.dumps(piege), json.dumps(texte)))
        return attendre_que(lambda: self.evaluer(js), lambda v: v["texte"] or v["image"] or v["execute"], delai)

    def ouvrir_ecran(self, vue, arg=None):
        """Décor seulement (voir LISEZMOI, « Appels internes ») : écran demandé par go(), l'unique porte de la navigation (menu, recherche,
        historique, reprise de session) → identifiant de l'écran affiché, autre que « vue » s'il est refusé (observé 1,2 s)."""
        appel = json.dumps(vue) + (("," + json.dumps(arg)) if arg is not None else "")
        return self.geste("go(%s); await G.attendre(()=>VIEW&&VIEW.id===%s&&document.querySelector('#main').children.length,1200);"
                          " return VIEW&&VIEW.id;" % (appel, json.dumps(vue)))

    def ouvrir_controle_des_couts(self, variante=VARIANTE_CC):
        """Recherche ⌘K ▸ Contrôle des coûts (liste de tous les projets) ▸ clic sur le document (pas d'attente de l'éditeur)."""
        self.ouvrir_par_la_recherche("Contrôle des coûts")
        self.cliquer("#main td", variante)

    def editeur_des_couts_ouvert(self):
        """L'éditeur d'un contrôle des coûts est-il à l'écran (bouton de retour « Contrôles du projet ») ?"""
        return self.evaluer("!!window.__geste.trouver('#main button,#main a','Contrôles du projet')")

    def liste_des_ecritures(self, liste, contient):
        """Contrôle des coûts ouvert ▸ Liste des écritures ▸ « liste » (Mutations, Paiements, Adjudications), jusqu'à y lire « contient »."""
        self.cliquer("#main button", "Liste des écritures")
        self.geste("await G.insister(()=>G.trouver('#main td',%s),()=>{ const b=G.trouver('#main [data-e]',%s); if(b) b.click(); });"
                   % (json.dumps(contient), json.dumps(liste)))

    def essai(self, profil, membre=None):
        """« Tester l'app comme… » → profil essayé. Hors essai : Réglages ▸ Profils et accès, membre choisi (ID du collaborateur ; None :
        celui proposé), « Voir l'app comme … » ; pendant un essai : listes du bandeau orange. On arrive sur le Cockpit (hors essai) ;
        attend le bandeau et le cadre Facturation rechargé."""
        dedans = self.evaluer("!!document.getElementById('sg-essai')")
        if not dedans:
            self.ouvrir_par_le_menu("nx-profils")
        p, m = json.dumps(profil), json.dumps(None if membre is None else str(membre))
        if dedans:
            self.geste("await G.saisir('#sg-essai [data-e=\"p\"]',%s); if(%s) await G.saisir('#sg-essai [data-e=\"s\"]',%s);" % (p, m, m))
        else:
            self.geste("if(%s) await G.saisir('[data-es=\"'+%s+'\"]',%s); await G.cliquer('[data-eg=\"'+%s+'\"]','Voir l’app comme');"
                       % (m, p, m, p))
        vu = self.geste("const e=await G.attendre(()=>{ const x=document.querySelector('#sg-essai [data-e=\"p\"]');"
                        " return x&&x.value===%s&&x; },15000); %s return e?e.value:'pas d’essai';" % (p, _JS_CADRE_PRET))
        if vu != profil:
            raise AssertionError("essai du profil « %s » : %s" % (profil, vu))
        return vu

    def quitter_essai(self):
        """Bandeau orange ▸ « Quitter l'essai » (rien à faire hors essai) ; attend le bandeau retiré et le cadre Facturation rechargé."""
        if not self.geste("if(!document.getElementById('sg-essai')) return true; await G.cliquer('#sg-essai button','Quitter l’essai');"
                          " const ok=await G.attendre(()=>!document.getElementById('sg-essai'),15000); %s return !!ok;" % _JS_CADRE_PRET):
            raise AssertionError("essai non quitté")


# cadre Facturation rechargé à l'entrée et à la sortie d'un essai : on attend qu'il soit prêt
_JS_CADRE_PRET = "try{ if(typeof FX!=='undefined'&&FX.p) await FX.p; }catch(_){}"


class App(GestesDeLaCoquille):
    """SUBGestion 3 servie en http sur 127.0.0.1 et ouverte dans un Chrome sans fenêtre.
        app = App(concepteur=True, base="test").demarrer()   # base : None (navigateur vide), un dict, ou "test" (sinon test sauté)
        app.etat            # « pret » (données chargées) ou « vide » (écran d'import)
        app.evaluer("SG_ACC.profil") ; app.erreurs_js()
        app.essai("collab", membre=None) ; app.quitter_essai()      # gestes : GestesDeLaCoquille
        app.arreter()
    concepteur=True : port de la liste d'aperçu (l'app s'ouvre en Concepteur) ; False : port hors liste (Administrateur)."""

    def __init__(self, concepteur=True, base=None, page=None):
        self.concepteur, self.base, self.page = concepteur, base, page
        self.proc = self.nav = None

    def demarrer(self):
        base = base_test_ou_sauter() if self.base == "test" else None
        fichiers = {"SUBGestion3.html": self.page or construire_page()}
        if base:
            fichiers["base_test.json.gz"] = base
        if isinstance(self.base, dict):
            base = os.path.join(dossier_temp("sgtests_base_"), "base_test.json.gz")
            with gzip.open(base, "wt", encoding="utf-8") as g:
                json.dump(self.base, g)
            fichiers["base_test.json.gz"] = base
        port = port_concepteur() if self.concepteur else port_libre(PORTS_CONCEPTEUR)
        self.pages = ServeurPages(fichiers, port=port).demarrer()
        self.port, self.proc, self.dossier, self.www = self.pages.port, self.pages.proc, self.pages.dossier, self.pages.www
        self.nav = Navigateur().demarrer()
        self.etat = self.recharger()
        if base and self.etat == "vide":
            self.evaluer("(async()=>{ const b=await (await fetch('/base_test.json.gz')).blob();"
                         " await lbImport(new File([b],'base_test.json.gz')); return true; })()", 600)
            self.etat = self.recharger()
        return self

    @property
    def url(self):
        return "http://127.0.0.1:%d/SUBGestion3.html" % self.port

    def recharger(self):
        """Rouvre la page et attend qu'elle soit prête (gestes posés) → « pret », « vide » ou « rien »."""
        self.nav.ouvrir(self.url)
        etat = self.evaluer(_JS_PRET, 90)
        self.nav.poser_gestes()
        return etat

    def second_onglet(self):
        """L'app ouverte une seconde fois dans le même Chrome (base locale commune), prête → objet aux mêmes méthodes (fermer_onglet())."""
        o = copy.copy(self)
        o.nav = self.nav.onglet(self.url)
        attendre(lambda: o.evaluer("typeof DS!=='undefined'&&!!document.querySelector('#main')&&document.querySelector('#main').children.length>0"), 60,
                 message="second onglet non prêt")
        o.nav.poser_gestes()
        return o

    def fermer_onglet(self):
        self.nav.arreter()

    def evaluer(self, expression, attente=120):
        return self.nav.evaluer(expression, attente)

    def erreurs_js(self):
        return self.nav.erreurs_js()

    def messages(self):
        return self.nav.messages()

    def profil(self):
        return self.evaluer("SG_ACC.profil")

    def arreter(self):
        if self.nav:
            self.nav.arreter()
        arreter_processus(self.proc)

    def __enter__(self):
        return self.demarrer()

    def __exit__(self, *a):
        self.arreter()


# ───────────────────────────── (1)+(3) poste du bureau : copie du serveur du NAS + Chrome connecté ─────────────────────────────
# Second administrateur fictif, pour regarder le serveur par HTTP pendant que le navigateur est connecté (la connexion du navigateur
# ferme les autres sessions de son compte). Hors de base_fictive() : créé par l'API (PosteBureau), quelle que soit la base.
COMPTE_VERIF = {"USERID": "essai.verif", "NAME": "Essai Vérification", "INITIALS": "EVE", "mdp": "Banc-Essai-Ver-2026!"}

# page prête en mode bureau : moteur chargé, profil reçu du serveur, premier écran dessiné (ou cadre Facturation montré, dernier écran repris)
_JS_PRET_BUREAU = ("(async()=>{ for(let i=0;i<300;i++){ await new Promise(r=>setTimeout(r,200));"
                   " try{ if(typeof DS!=='undefined'&&DS.info&&typeof NX!=='undefined'&&NX.booted&&typeof SG_ACC!=='undefined'&&!SG_ACC.attente"
                   " &&(document.querySelector('#main').children.length||document.querySelector('#fx-layer.on'))) return 'pret'; }catch(_){} }"
                   " return document.body?document.body.innerText.slice(0,200):'rien'; })()")

class PosteBureau(GestesDeLaCoquille):
    """Poste du bureau : copie du serveur du NAS (ServeurNAS ; « essai.admin » administrateur, COMPTE_VERIF administrateur pour les
    vérifications par HTTP : self.adm) + Chrome sans fenêtre (self.nav) qui s'y connecte comme un collaborateur.
        p = PosteBureau(base="fictive").demarrer()    # base : comme ServeurNAS ("fictive", dict, chemin…)
        p.compte("cdp", "cdp") ; p.connecter("cdp")    # page de connexion du NAS → app prête ; gestes (window.__geste) posés
        p.ouvrir_par_le_menu("nx-utilisateurs") ; p.cliquer(".dlg button", "OK") ; p.essai("collab") ; p.quitter_essai()
        p.kv("sa_affaires") ; p.verrous() ; p.cles_poste() ; p.evaluer(js) ; p.arreter()      # gestes : GestesDeLaCoquille
        p = PosteBureau(base_feuille("cdp")).demarrer(compte="cdp")     # raccourci : compte du profil du même nom, connecté"""

    def __init__(self, base="fictive", taille="1500,1050", reseau=None):
        self.base, self.taille, self.reseau = base, taille, reseau      # reseau : comme ServeurNAS (frontière du système simulée)

    def demarrer(self, compte=None):
        self.nas = ServeurNAS(base=self.base if self.base is not None else "fictive", reseau=self.reseau).demarrer()
        adm = self.nas.admin_fictif()
        v = COMPTE_VERIF
        i = self.nas.creer_compte(adm, v["USERID"], v["NAME"], v["INITIALS"])
        self.nas.donner_profil(adm, i, "admin")
        self.nas.mot_de_passe(v["USERID"], v["mdp"])
        self.adm = self.nas.connecter(v["USERID"], v["mdp"])
        self.nav = Navigateur(self.taille).demarrer()
        if compte:
            if compte != "admin":
                self.compte(compte, compte)
            self.connecter(compte)
        return self

    def compte(self, cle, profil):
        """Compte fictif prêt à se connecter : mot de passe (commande locale) et profil SUBGestion (API, administrateur de vérification)."""
        c = COMPTES_FICTIFS[cle]
        self.nas.mot_de_passe(c["USERID"], c["mdp"])
        self.nas.donner_profil(self.adm, c["ID"], profil)

    def connecter(self, cle="admin"):
        """Page de connexion du NAS → POST /api/login depuis la page (même origine) → app rouverte et prête (gestes posés)."""
        c = COMPTES_FICTIFS[cle]
        self.nav.ouvrir(self.nas.url + "/")
        ok = self.nav.evaluer("fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',"
                              "body:JSON.stringify({userid:%s,password:%s,override:true})}).then(r=>r.status)"
                              % (json.dumps(c["USERID"]), json.dumps(c["mdp"])))
        if ok != 200:
            raise AssertionError("connexion de %s refusée (%r)" % (c["USERID"], ok))
        self.nav.ouvrir(self.nas.url + "/")
        etat = self.nav.evaluer(_JS_PRET_BUREAU, 90)
        if etat != "pret":
            raise AssertionError("app non prête : %r" % etat)
        self.nav.poser_gestes()

    def second_onglet(self):
        """Second onglet du même poste (cookies et stockage local communs), l'app prête → objet aux mêmes méthodes (fermer_onglet())."""
        o = copy.copy(self)
        o.nav = self.nav.onglet(self.nas.url + "/")
        etat = o.nav.evaluer(_JS_PRET_BUREAU, 90)
        if etat != "pret":
            raise AssertionError("second onglet non prêt : %r" % etat)
        o.nav.poser_gestes()
        return o

    def fermer_onglet(self):
        self.nav.ouvrir("about:blank")
        self.nav.arreter()

    def evaluer(self, expr, attente=120):
        return self.nav.evaluer(expr, attente)

    def ralentir(self, ms):
        """Décor : liaison lente — chaque enregistrement (/api/commit) met « ms » de plus pour arriver au serveur (frontière du réseau) ; 0 : normal."""
        self.evaluer("(()=>{ const f=window.__fetch0||(window.__fetch0=window.fetch); window.fetch=(u,o)=>%d&&/\\/api\\/commit/.test(String(u))"
                     "?new Promise(r=>setTimeout(r,%d)).then(()=>f(u,o)):f(u,o); return true; })()" % (ms, ms))

    def perdre_une_reponse(self):
        """Décor : le prochain enregistrement arrive au serveur, sa réponse se perd (frontière du réseau) ; relevé suspendu (relever() : fait maintenant)."""
        self.evaluer("(()=>{ DS._polling=true; const f=window.__fetch0||(window.__fetch0=window.fetch); let une=true; window.fetch=(u,o)=>une&&/api\\/commit/.test(String(u))"
                     "?(une=false,f(u,o).then(()=>{ throw new TypeError('Failed to fetch'); })):f(u,o); return true; })()")

    def relever(self):
        """Décor : le relevé des autres postes est fait maintenant (et n'est plus suspendu)."""
        self.evaluer("(async()=>{ DS._polling=false; await DS.poll(); return true; })()")

    def valider_deux_fois(self, titre, bouton, releve=False):
        """Fenêtre de création : réponse du serveur perdue au premier clic, la fenêtre reste ouverte, second clic. « releve » : la page a reçu entre-temps
        ce qu'elle a créé. Rend les messages « autre poste » ou « injoignable » qui suivent le second clic (aucun attendu)."""
        self.oublier_les_messages()
        self.perdre_une_reponse()
        if not self.dialogue(titre, bouton) or "injoignable" not in self.message("injoignable"):
            raise AssertionError("la réponse perdue n'est pas annoncée : %r" % self.messages_affiches())
        if releve:
            self.relever()
        self.oublier_les_messages()
        if not self.dialogue(titre, bouton) or not self.geste("return !!await G.attendre(()=>!G.visible(document.querySelector('.dlg')),10000);"):
            raise AssertionError("la fenêtre ne se ferme pas : %r" % self.messages_affiches())
        self.evaluer("(DS._polling=false,true)")
        return [m for m in self.messages_affiches() if "autre poste" in m or "injoignable" in m]

    def menu_de_l_inscription(self, ident):
        """Heures ▸ Feuille d'heures (semaine en cours) : clic droit sur l'inscription → libellés du menu ouvert (ou texte d'erreur)."""
        self.ouvrir_par_le_menu("h-saisie")
        return self.menu_de('#main .tlb[data-id="%s"]' % ident)

    def menu_de(self, selecteur):
        """Clic droit sur l'élément visible → libellés des entrées permises du menu ouvert, refermé ensuite."""
        m = self.geste("return await G.menuDe(%s);" % json.dumps(selecteur))
        if isinstance(m, list):
            self.fermer_menu()
            return [x["t"] for x in m if x["permis"]]
        return m

    def fermer_menu(self):
        """Clic à côté du menu ouvert (comme l'utilisateur), jusqu'à ce qu'il ait disparu."""
        self.geste("if(!await G.attendre(()=>{ document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));"
                   " return ![...document.querySelectorAll('.menu')].some(G.visible); },3000)) throw new Error('menu resté ouvert');")

    def verrous(self):
        """Verrous d'ouverture présents sur le serveur (administrateur de vérification) → {« table:document »: enregistrement}."""
        r = self.adm.get("/api/snapshot?t=documentlock")
        if r.statut != 200:
            raise AssertionError("verrous illisibles : %r" % r)
        return {k: v["v"] for k, v in (r.json["tables"].get("documentlock") or {}).items() if v.get("v")}

    def poser_verrou_ailleurs(self, table, doc):
        """Un autre poste ouvre le document : son verrou (verrou_d_un_autre_poste) arrive sur le serveur, par l'API."""
        v = verrou_d_un_autre_poste(table, doc)
        e = ((self.adm.get("/api/snapshot?t=documentlock").json["tables"].get("documentlock") or {}).get(v["ID"]) or {})
        r = self.nas.commit(self.adm, [{"t": "documentlock", "id": v["ID"], "val": v, "bseq": e.get("s") or 0}])
        if r.statut != 200:
            raise AssertionError("verrou refusé : %r" % r)

    def cles_poste(self):
        """Clés du stockage local de l'origine (lues depuis la page affichée, même origine)."""
        return self.nav.evaluer("Object.keys(localStorage).sort()")

    def kv(self, cle):
        """Donnée Facturation partagée vue par l'administrateur de vérification → {"v", "ver", …} ou {}."""
        return self.nas.kv(self.adm, cle)

    def arreter(self):
        self.nav.arreter()
        self.nas.arreter()


# ───────────────────────────── (2)+(3) page Facturation face à une copie du serveur du Mac ─────────────────────────────
class PageFacturation:
    """Facturation.html servie en http (ServeurPages), ouverte dans un Chrome sans fenêtre dont les appels au port 7788 vont à la
    copie du serveur du Mac donnée à ouvrir() (Navigateur.vers_mac : seule adaptation, l'adresse du serveur ; le vrai 7788 n'est
    jamais touché). L'origine de la page est à admettre dans la copie : ServeurMac(origines=(page.origine,)).
        page = PageFacturation().demarrer() ; page.ouvrir(mac) ; page.evaluer(js) ; page.message() ; page.visible() ; page.arreter()"""

    def __init__(self, taille="1500,1050"):
        self.taille = taille

    def demarrer(self):
        self.pages = ServeurPages({"Facturation.html": os.path.join(RACINE, "Facturation.html")}).demarrer()
        self.port, self.origine = self.pages.port, self.pages.origine
        self.nav = Navigateur(self.taille).demarrer()
        return self

    def fichier(self, nom, texte):
        """Autre page de la même origine (ex. la coquille qui s'appaire en même temps)."""
        self.pages.ecrire(nom, texte)

    def ouvrir(self, mac):
        """Profil sans clé ; appels de 127.0.0.1:7788 envoyés à la copie du serveur (None : retenus, Mac injoignable) ; page prête,
        gestes posés."""
        self.nav.vers_mac(mac)
        self.nav.ouvrir(self.pages.url("Facturation.html"))
        self.evaluer("localStorage.removeItem('sg_cle_7788'), true")
        self.nav.ouvrir(self.pages.url("Facturation.html"))
        attendre(lambda: self.evaluer("document.readyState==='complete' && typeof srv7788==='function'"), 60,
                 message="Facturation non prête")
        self.nav.poser_gestes()

    def faire(self, js):
        """Suite de gestes (JS asynchrone, « G » = gestes) dans la page → sa valeur."""
        return self.evaluer("(async()=>{ const G = window.__geste; %s })()" % js, 60)

    def accueil(self):
        """Retour à l'accueil de la page (bouton « Accueil »), s'il n'y est pas déjà."""
        self.faire("if(!G.visible(document.querySelector('#panel-home.on .home-card'))) await G.cliquer('button', 'Accueil');")

    def ouvrir_carte(self, *cartes):
        """Accueil ▸ carte ▸ carte… (« Affaires », « Carnet d'adresses »)."""
        self.accueil()
        for c in cartes:
            self.faire("await G.cliquer('.panel.on .home-card', %s);" % json.dumps(c))

    def importer(self, sauvegarde):
        """Accueil ▸ Import / Export ▸ « Depuis un fichier » : fichier choisi, « Importer » confirmé ; la page se recharge sur ces données."""
        f = os.path.join(dossier_temp("sgtests_fact_"), "facturation_data_essai.json")
        with open(f, "w", encoding="utf-8") as x:
            json.dump(sauvegarde, x)
        self.nav.choisir_fichier("#importFile", f)
        # __avant : page d'avant le rechargement, où peut rester le message d'un import précédent
        self.evaluer("(window.__avant = 1, window.__geste.cliquer('#ch-confirm-ov button', 'Importer').catch(e => console.error(e)), true)")

        def pret():
            try:
                return self.evaluer("!window.__avant && document.readyState==='complete'"
                                    " && /Import réussi/.test((document.getElementById('app-toast')||{}).textContent||'')")
            except (ErreurJS, RuntimeError):
                return False
        attendre(pret, 30, message="import non terminé")
        self.nav.poser_gestes()

    def evaluer(self, expr, attente=200):
        return self.nav.evaluer(expr, attente)

    def affiche(self, texte):
        """« texte » est-il vraiment à l'écran (élément visible, non transparent), pas seulement écrit dans la page ?"""
        return self.evaluer("window.__geste.affiche(%s)" % json.dumps(texte))

    def message(self):
        """Message du bandeau s'il est à l'écran, sinon « » (le texte reste dans la page une fois le bandeau effacé)."""
        return self.evaluer("(() => { const t = document.getElementById('app-toast');"
                            " return t && window.__geste.opaque(t) ? t.textContent : ''; })()")

    def visible(self):
        """Tout ce que l'utilisateur lit : bandeau affiché et fenêtres de la page ouvertes (erreur, question)."""
        return self.evaluer("""['app-toast', 'ch_err_ov', 'ch-confirm-ov'].map(i => document.getElementById(i))
            .filter(x => x && window.__geste.opaque(x)).map(x => x.innerText || x.textContent).join(' | ')""")

    def arreter(self):
        self.nav.arreter()
        self.pages.arreter()
