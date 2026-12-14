#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Serveur de la base partagée de SUBGestion (moteur DeltaSub) — app de bureau de Substances Architectes.

Base de données PARTAGÉE par tout le bureau : sur le NAS (conteneur, voir nas/LISEZMOI.md) ou, pour les essais, sur un Mac.
Modèle de données : une COLLECTION par table (project, contact, staff, timelog…), un enregistrement par ligne, noms de colonnes en
MAJUSCULES (ex. PROJECT.TITLE). Reprise des données de l'ancien logiciel (Mac seulement) : --importer-deltaproject <dossier>.

Concurrence : chaque enregistrement porte un numéro de séquence ; un poste qui modifie un enregistrement indique la séquence qu'il
avait lue (bseq). Si quelqu'un l'a modifié entre-temps, l'écriture est refusée (409) et le poste reçoit la version à jour — personne
n'écrase le travail d'un autre sans le savoir. Les postes suivent les modifications via /api/changes (toutes les 4 s).

Base : SQLite sur un disque local. Sauvegarde horaire (si modifiée), 48 copies conservées ; copie « avant_import_<date> » avant
tout import qui remplace la base. Bibliothèque standard de Python uniquement.

Ouverture de session : TOUJOURS exigée pour la base du bureau (page servie ≠ DeltaSub.html) ; premier mot de passe d'un
collaborateur par code d'activation à usage unique remis par un administrateur. Commandes locales (terminal du conteneur sur le
NAS ; elles exigent un accès au NAS) :

    python3 serveur_deltasub.py --importer-base FICHIER [--remplacer]           (base exportée par SUBGestion, .json.gz)
    python3 serveur_deltasub.py --mot-de-passe <USERID> [--administrateur]       (mot de passe demandé deux fois ; sessions fermées)
"""
import argparse, csv, datetime, glob, gzip, hashlib, ipaddress, json, os, re, socket, sqlite3, ssl, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, urlsplit

PORT = 7790
HERE = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.expanduser("~/Library/Application Support/DeltaSub")
DB_PATH = os.environ.get("DELTASUB_DB") or os.path.join(DB_DIR, "deltasub.sqlite")   # DELTASUB_DB = base de test
BACKUP_DIR = os.environ.get("DELTASUB_SAUVEGARDES") or os.path.join(HERE, "Sauvegarde DeltaSub")
# Base du bureau sur le NAS (07.10.2026) : DELTASUB_PAGE = page servie à « / » (SUBGestion3.html), DELTASUB_APP = dossier des pages
# (le mode bureau vient de DELTASUB_MODE=bureau, ou d'une page autre que DeltaSub.html : voir MODE_BUREAU)
PAGE = os.environ.get("DELTASUB_PAGE") or "DeltaSub.html"
APP_DIR = os.environ.get("DELTASUB_APP") or HERE
# HTTPS (NAS, 07.10.2026) : certificat Let's Encrypt du domaine (renouvelé par le conteneur « certificat ») ; port chiffré
# DELTASUB_TLS_PORT ; le port HTTP renvoie alors vers DELTASUB_URL (adresse publique https://…)
TLS_CERT = os.environ.get("DELTASUB_TLS_CERT")
TLS_KEY = os.environ.get("DELTASUB_TLS_KEY")
TLS_PORT = int(os.environ.get("DELTASUB_TLS_PORT") or 7443)
PUBLIC_URL = (os.environ.get("DELTASUB_URL") or "").rstrip("/")
TLS_ACTIF = threading.Event()
STATIC = {"/": PAGE, "/" + PAGE: PAGE}
if PAGE == "DeltaSub.html" or not os.environ.get("DELTASUB_PAGE"):
    STATIC["/DeltaSub.html"] = "DeltaSub.html"
VERSION = 1

# Tables Deltaproject NON reprises : licences, compteurs internes, propriétés système.
SKIP_TABLES = {"APPLICENCE", "APPACTIVATEDLICENCE", "DATALICENCE", "DATAACTIVATEDLICENCE",
               "KEY_GENERATOR", "SYSTEMPROPERTY", "DOCUMENTLOCK"}
SKIP_COLUMNS = {"APPUSER": {"PASSWORD", "LOGINLOCALUSER", "LOGINLOCALHOST", "LOGINTIMESTAMP"}}
# Collections saisies dans DeltaSub (honoraires, facturation, tâches, avancement) : un ré-import Deltaproject
# (--force) ne les efface PAS ; il n'ajoute que les enregistrements Deltaproject absents de DeltaSub.
# Collections ABSENTES de l'extraction (propres à DeltaSub / SUBGestion : commissions d'apport, contrats de travail, coût de revient,
# bouclement, profils d'accès, notes, sg_meta…) : jamais touchées par la reprise, compteurs next_id compris (collections_extraction, 18.10.2026).
PROTECTED = {"projectfee", "projectfeecalculation", "projectfeecalculationamount", "projectfeetimeitem",
             "projectfeecostitem", "projectfeeadditionalitem", "projectcontract", "projectscheduledpayment",
             "projectpayment", "projectinvoice", "projectinvoicepos", "qrbill", "qrbillaccount",
             "projectimplementation", "projecttask", "projecttasknote",
             "planningsubproject", "planningrole", "planningroletemplate", "planningcostfactor", "planningmonth",
             "planningtime", "planningassignment", "planningstaff", "planningstafftime",
             "projecttenderer", "devisdocument", "soumission", "soumissiondoc", "soumissionhist"}
PROTECTED |= {"hfdoc"}   # CH-11 : documents d'honoraires et de facturation (offre, contrat, facture) créés dans DeltaSub
PROTECTED |= {"depotfichier"}   # CH-03 : métadonnées du dépôt de fichiers (jamais vidées au ré-import)
PROTECTED |= {"costestimatehist"}   # CH-02 lot 4 : historique des devis

# ── eCCC lot 0 ── Documents Bâtiment : un document MODIFIÉ ou CRÉÉ dans DeltaSub (dernier auteur ≠
# IMPORT_WHO) est conservé au ré-import (--force) ; un document encore tel qu'importé est remplacé par sa nouvelle
# conversion (ex. planifications v1 → v2). S'applique à l'en-tête (…document) et au contenu, chacun pour son compte.
# Reprise forcée (facultatif) : DELTASUB_REPRENDRE="costplanning:202 costcontrol:3601" remplace ces documents (en-tête
# et contenu) par la version Deltaproject même s'ils ont été modifiés dans DeltaSub (ex. planification restée en v1).
IMPORT_WHO = "import Deltaproject"
PROTECTED_IF_EDITED = {"costplanningdocument", "costplanning", "costestimatedocument", "costestimate",
                       "costcontroldocument", "costcontrol"}
# ── eCCC lot 3 ── Valeurs référentielles du bureau (aussi saisies dans DeltaSub : Mes estimations
# eCCC ▸ Valeurs référentielles ▾) et propositions CFC apprises (« ebkptobkp », collection créée par DeltaSub) : un
# enregistrement modifié ou créé dans DeltaSub est conservé au ré-import (--force), les autres sont remplacés par Deltaproject.
PROTECTED_IF_EDITED |= {"statisticalvalue", "constructionpart", "constructioncomponent", "ebkpelement", "ebkptobkp"}
# ── CH-08 lot 1 ── Utilisateurs, fonctions, jeux de privilèges et réglages : un enregistrement touché dans
# DeltaSub (dernier auteur ≠ IMPORT_WHO), vivant OU supprimé, est conservé tel quel au ré-import (--force) ; les autres sont
# rafraîchis depuis Deltaproject. Les mots de passe de Deltaproject ne sont jamais repris (SKIP_COLUMNS inchangé).
CH08_PIT = {"appuser", "appuser_staff", "appuser_appcompanyrole", "appcompanyrole", "appcompanyrole_approle", "approle", "setting"}
PROTECTED |= {"appusersignature"}   # CH-08 : signatures PNG des comptes (collection propre à DeltaSub, lot 3)
PROTECTED |= {"svbiblio", "sgcgmodele"}   # bibliothèque d'articles des appels d'offres (18.10.2026), écrite dans SUBGestion : jamais vidée au ré-import
CH08_CLE = {"appuser": "USERID", "setting": "SETTINGNAME"}   # même ID des deux côtés, mais autre compte / autre réglage


def _ch08_touched(c):
    """{(t, id)} des collections CH08_PIT dont le dernier auteur n'est pas l'import, suppressions comprises (val NULL)."""
    pit, out, dels = sorted(CH08_PIT), set(), 0
    for t, i, v in c.execute("SELECT t, id, val FROM rec WHERE t IN (%s) AND COALESCE(who,'')<>?" % ",".join("?" * len(pit)), (*pit, IMPORT_WHO)):
        out.add((t, i)); dels += v is None
    if out:
        print("Utilisateurs, droits et réglages modifiés dans DeltaSub, conservés tels quels : %d enregistrement(s), dont %d suppression(s)."
              % (len(out), dels))
    return out


def _ch08_warn(t, rid, rec, c):
    """Enregistrement conservé dont l'identifiant désigne, dans Deltaproject, un AUTRE compte (USERID) ou réglage (SETTINGNAME)."""
    k = CH08_CLE.get(t)
    if not k:
        return
    row = c.execute("SELECT val FROM rec WHERE t=? AND id=?", (t, rid)).fetchone()
    if not row or row[0] is None:
        return
    try:
        v = json.loads(row[0])
    except ValueError:
        return
    if str(v.get(k)) != str(rec.get(k)):
        print("⚠ %s %s NON repris : l'identifiant est déjà pris dans DeltaSub (%s DeltaSub %s, Deltaproject %s)." % (t, rid, k, v.get(k), rec.get(k)))


# ── fin CH-08 lot 1 ──
CH08_PIT |= {"contactowner", "contact", "bankaccount", "contact_property", "contactnote", "contactgroup",
             "contactgroup_contact", "contactquery", "projectmember", "projectactivity_staff"}   # CH-04 lot 1 : adresses et participations touchées dans DeltaSub
CH08_CLE.update({"contactowner": "CREATED", "contact": "CONTACTOWNER_ID", "bankaccount": "CONTACTOWNER_ID",
                 "contactnote": "CONTACT_ID", "contactgroup": "NAME", "contactquery": "NAME", "projectmember": "PROJECT_ID"})   # CH-04 : collisions d'identifiant
PROTECTED_IF_EDITED |= {"modele", "modelegroupe", "formtemplate", "formtemplategroup"}   # CH-10 lot 2 : anciens modèles modifiés ou importés dans DeltaSub
PROTECTED_IF_EDITED |= {"costestimatedpdoc"}   # CH-02 lot 3 : documents .dpdoc des devis
PROTECTED_IF_EDITED |= {"cocodoc"}   # CH-01 : documents du contrôle des coûts créés ou modifiés dans DeltaSub (conservés au ré-import)
PROTECTED_IF_EDITED |= {"image", "arriereplan"}   # modeles.json : images (logos) ajoutées et arrière-plans dupliqués ou modifiés dans l'app, conservés au ré-import (18.10.2026)
PROTECTED_IF_EDITED |= {"projectcatalog", "projectcatalogpos"}   # plan CFC de l'affaire copié dans l'app (bloc 65, 09.12.2026) ou adapté (import d'un devis) : conservé au ré-import
REF_CLE = {"projectcatalogpos": "PROJECTCATALOG_ID", "statisticalvalue": "EBKPELEMENT_ID", "constructionpart": "EBKPELEMENT_ID",
           "constructioncomponent": "CONSTRUCTIONPART_ID", "ebkpelement": "CODE"}


def _autre_ref(t, v, rec):
    """Valeur référentielle conservée (modifiée ou créée dans DeltaSub) dont l'identifiant désigne, dans Deltaproject, un
    enregistrement d'un AUTRE élément eCCC / sous-élément / code (identifiant attribué des deux côtés) → texte d'avertissement."""
    k = REF_CLE.get(t)
    if not k:
        return None
    try:
        v = json.loads(v) if isinstance(v, str) else (v or {})
    except ValueError:
        return None
    return None if str(v.get(k)) == str(rec.get(k)) else "%s DeltaSub %s, Deltaproject %s" % (k, v.get(k), rec.get(k))
# ── fin eCCC lot 3 ──


def _reprendre():
    out = set()
    for tok in re.split(r"[\s,;]+", os.environ.get("DELTASUB_REPRENDRE", "")):
        m = re.fullmatch(r"(costplanning|costestimate|costcontrol)(?:document)?:(\d+)", tok.strip().lower())
        if m:
            out |= {(m.group(1), m.group(2)), (m.group(1) + "document", m.group(2))}
    return out


def _batiment_edites(c):
    """{(t, id): val JSON} des documents Bâtiment vivants dont le dernier auteur n'est pas l'import (hors reprise forcée)."""
    pie, rep = sorted(PROTECTED_IF_EDITED), _reprendre()
    return {(t, i): v for t, i, w, v in c.execute("SELECT t, id, who, val FROM rec WHERE val IS NOT NULL AND t IN (%s)"
                                                  % ",".join("?" * len(pie)), tuple(pie))
            if (w or "") != IMPORT_WHO and (t, i) not in rep}


def _projet(v):
    try:
        v = json.loads(v) if isinstance(v, str) else (v or {})
        return v.get("PROJECT_ID", v.get("projetId"))
    except (ValueError, AttributeError):
        return None
# ── fin eCCC lot 0 ──

_wlock = threading.Lock()


# ── CH-08 ── Ouverture de session et mots de passe. Tables auth_* HORS de rec : jamais servies aux postes (/api/snapshot et
# /api/changes ne lisent que rec). Empreinte PBKDF2-HMAC-SHA256, 600 000 itérations, sel de 16 octets ; jeton
# secrets.token_urlsafe dont seul le SHA-256 est stocké, remis dans le cookie ds_session (HttpOnly, SameSite=Strict, Secure en
# HTTPS). Une empreinte et une session sont liées au couple (numéro du compte, nom d'utilisateur) : un import qui renumérote
# les comptes ne donne jamais les droits d'un compte à un autre. Aucun mot de passe de l'ancien logiciel n'est repris.
# Base du bureau (MODE_BUREAU : DELTASUB_MODE=bureau, ou page servie ≠ DeltaSub.html) : ouverture de session TOUJOURS exigée ; aucun mode sans mot de
# passe, aucune identité déclarée par le poste, aucun compte à droits d'office. Premier mot de passe d'un collaborateur : CODE
# D'ACTIVATION à usage unique (7 jours) créé par un administrateur (POST /api/activation/code) et saisi avec le nom d'utilisateur
# sur la page de connexion (POST /api/activation). Premier administrateur d'une base neuve : commande locale sur le NAS
# (--mot-de-passe USERID --administrateur). DeltaSub.html servie par le Mac (base d'essai) : ouverture de session facultative ;
# sans elle, seuls les appels venus de ce Mac (127.0.0.1, sans relais) sont servis.
import base64, getpass, hashlib, hmac, secrets

# Mode donné explicitement par le conteneur (DELTASUB_MODE=bureau, nas/docker-compose.yml) : base du bureau même si la variable de la
# page manque ou change. Sans ce réglage, la page servie décide (DeltaSub.html = base d'essai du Mac).
MODE_BUREAU = (os.environ.get("DELTASUB_MODE") or "").strip().lower() == "bureau" or PAGE != "DeltaSub.html"
CH08_ITER = 600000
CH08_RELEVES = {("GET", "/api/changes"), ("GET", "/api/kv"), ("GET", "/api/ping"), ("GET", "/api/session")}   # relevés automatiques de la page : pas une activité
#   de la personne (la page ouverte relève /api/session toutes les 5 s) ; tout nouveau relevé automatique d'une page s'ajoute ici
CH08_TTL, CH08_TTL_LONG = 12 * 3600, 30 * 86400          # sans activité ; avec « Mémoriser les informations »
CH08_MAX, CH08_MAX_LONG = 24 * 3600, 30 * 86400          # durée maximale depuis l'ouverture, même si le poste reste actif
CH08_FAIL_WIN = 24 * 3600                                # échecs comptés sur 24 h
CH08_FAIL_N_IP, CH08_FAIL_N_COMPTE = 10, 5               # seuils : par adresse ; par compte (essais venus d'adresses inconnues du compte)
CH08_BLOC, CH08_BLOC_MAX = 60, 1800                      # blocage : 60 s, doublé à chaque nouveau palier d'échecs, 30 min au plus
CH08_CONNU = 90 * 86400                                  # adresse « connue » d'un compte : connexion réussie depuis elle dans les 90 jours
CH08_MINLEN, CH08_MAXLEN = 8, 200   # ⚠ JUMELLE de CH08D_MDP_MIN / CH08D_MDP_MAX (DeltaSub.html) : les modifier ensemble (message et page de connexion d'ici : d'après CH08_MINLEN)
CH08_CODE_TTL = 7 * 86400                                # code d'activation : 7 jours, usage unique
CH08_CODE_ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"     # sans 0/O ni 1/I : se dicte et se recopie sans erreur (60 bits)
CH08_COOKIE = "ds_session"                               # en https : « __Host-ds_session » (ch08_cookie_nom)
# comptes qui ne se connectent jamais, quel que soit leur état (ni mot de passe, ni code d'activation, ni nouveau compte de ce nom) :
# réglage du conteneur, noms séparés par des virgules, vide par défaut. D'ordinaire, désactiver plutôt le compte (Gestion des utilisateurs).
CH08_BLOQUES = frozenset(x.strip() for x in os.environ.get("DELTASUB_COMPTES_BLOQUES", "").split(",") if x.strip())
CH08_GET = {"/api/session", "/api/auth", "/api/sessions", "/api/comptes", "/api/journal"}
CH08_POST = {"/api/login", "/api/logout", "/api/password", "/api/password/first", "/api/password/reset", "/api/auth",
             "/api/sessions/reject", "/api/activation", "/api/activation/code", "/api/activation/annuler"}
CH08_ADMIN_T = {"appuser", "appuser_appcompanyrole", "appuser_staff", "appcompanyrole", "appcompanyrole_approle", "approle"}
CH08_SELF = {"INITIALS", "PHONE", "EMAIL", "JOBTITLE", "JOBFUNCTION"}   # Préférences ▸ Utilisateur du compte lui-même
CH08_SET_GEN = {"genCountryPos", "mainCurrency", "genVatRatePos", "areBauadDocsLocked", "isModuleFormVisible",
                "isProjectMenuFilesVisible"}                           # + standardFont*, standardTableFont* : admin et adminGeneral
CH08_SET_ADR = {"displayNameFormat", "countryCodeSeparator", "areaCodeSeparator"}   # + displayPhone* : admin et adminAddresses
CH08_CODES = {"superadmin": (0, 0), "admin": (1, 0), "adminGeneral": (1, 1), "adminAddresses": (1, 2), "userAdmin": (2, 0),
              "projectTime": (4, 8), "projectCosts": (4, 13)}   # contrôle des heures / des frais d'une affaire (approbation, 09.12.2026)
CH08_COURANTS = {"12345678", "123456789", "1234567890", "87654321", "11111111", "00000000", "password", "password1", "motdepasse",
                 "motdepasse1", "azertyui", "azertyuiop", "qwertyui", "qwertyuiop", "qwertzui", "qwertzuiop", "abcdefgh", "abcd1234",
                 "substances", "substance", "subgestion", "architecte", "architectes", "bienvenue", "bonjour1", "soleil123",
                 "iloveyou", "admin123", "administrateur", "changeme", "secret123"}
_CH08_OUBLI = "Mot de passe oublié : créez un nouveau code d'activation (Réglages ▸ Gestion des utilisateurs"
CH08_MSG = {"old": "Mot de passe erroné.", "new": "Le nouveau mot de passe n'est pas valable (%d caractères au moins, saisis deux fois à l'identique)." % CH08_MINLEN,
            "faible": "Mot de passe trop facile à deviner : évitez votre nom d'utilisateur, votre nom et les mots de passe courants.",
            "login": "Echec d'ouverture de session", "droits": "Vous n'avez pas les droits nécessaires.",
            "identique": "Le nouveau mot de passe doit être différent de l'ancien.",
            "reset": "Ce compte a déjà un mot de passe : seule la personne peut le changer. " + _CH08_OUBLI + ", ouverture de session active).",
            "remise": _CH08_OUBLI + ") ; la personne choisira elle-même son mot de passe.",   # base du bureau (clé « activation »)
            "mode": "Mode sans mot de passe.", "session": "Session requise.",
            "code": "Nom d'utilisateur ou code d'activation incorrect, ou code échu.",
            "activation": "La première connexion se fait avec le code d'activation remis par l'administrateur.",
            "trop": "Trop d'essais : réessayez dans quelques minutes.",
            "bureau": "L'ouverture de session par mot de passe est obligatoire sur la base du bureau.",
            "clair": "Connexion chiffrée requise : ouvrez l'adresse https du bureau ou passez par le VPN.",
            "local": "Base d'essai sans mot de passe : accessible depuis ce Mac seulement.",
            "compte": "Compte introuvable.", "inactif": "Ce compte est désactivé (ou bloqué par le réglage du serveur) : aucun code d'activation.",
            "requete": "Requête invalide.", "serveur": "Erreur du serveur."}
_ch08_rc = {"seq": None, "d": None}
_ch08_calcul = threading.BoundedSemaphore(3)             # calculs d'empreinte simultanés (≈ 0,2 s chacun) : le reste attend
_ch08_tours = [threading.Lock() for _ in range(512)]     # un essai à la fois par compte et par adresse (verrous par seaux)


def ch08_hash(pw, salt=None, it=CH08_ITER):
    """Empreinte « pbkdf2_sha256$<itérations>$<sel base64>$<empreinte base64> » (itérations lues à la vérification)."""
    salt = salt if salt is not None else secrets.token_bytes(16)
    with _ch08_calcul:
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, it, 32)
    return "pbkdf2_sha256$%d$%s$%s" % (it, base64.b64encode(salt).decode("ascii"), base64.b64encode(dk).decode("ascii"))


def ch08_verify(pw, stored):
    try:
        alg, it, s, d = stored.split("$")
        if alg != "pbkdf2_sha256":
            return False
        want = base64.b64decode(d)
        with _ch08_calcul:
            got = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), base64.b64decode(s), int(it), len(want))
    except (ValueError, AttributeError, TypeError):
        return False
    return hmac.compare_digest(got, want)


def ch08_meta(c, name, default):
    r = c.execute("SELECT value FROM meta WHERE name=?", (name,)).fetchone()
    return r[0] if r else default


def ch08_set_meta(c, name, value):
    with _wlock:
        c.execute("INSERT INTO meta VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (name, value))
        c.commit()


def ch08_auth_on(c):
    """Base du bureau : toujours. Base d'essai du Mac : selon le réglage (activé par un administrateur)."""
    return MODE_BUREAU or ch08_meta(c, "auth_enabled", "0") == "1"


def ch08_bloque(uid):
    """compte interdit de connexion par le réglage du conteneur (CH08_BLOQUES)"""
    return str(uid or "") in CH08_BLOQUES


def ch08_actif(u):
    """Compte qui peut ouvrir une session : existant, activé, non bloqué par le réglage du conteneur."""
    return bool(u) and u.get("ISENABLED") not in (None, 0, False, "0", "", "false") and not ch08_bloque(u.get("USERID"))


def ch08_rec(c, t, i):
    r = c.execute("SELECT val FROM rec WHERE t=? AND id=? AND val IS NOT NULL", (t, str(i))).fetchone()
    try:
        v = json.loads(r[0]) if r else None
    except ValueError:
        return None
    return v if isinstance(v, dict) else None


def ch08_user(c, uid):
    """Compte dont l'USERID est exactement uid (sensible à la casse), ou None ; « ID » = identifiant de l'enregistrement."""
    if not uid:
        return None
    for i, v in c.execute("SELECT id, val FROM rec WHERE t='appuser' AND val IS NOT NULL"):
        try:
            x = json.loads(v)
        except ValueError:
            continue
        if isinstance(x, dict) and x.get("USERID") == uid:
            return dict(x, ID=x.get("ID", i))
    return None


def ch08_pw(c, appuser_id, userid):
    """Empreinte du mot de passe du compte, seulement si elle a été posée pour ce même nom d'utilisateur."""
    r = c.execute("SELECT hash, userid FROM auth_pw WHERE appuser_id=?", (str(appuser_id),)).fetchone()
    return r[0] if r and userid and r[1] == userid else None


def ch08_set_pw(c, appuser_id, pw, userid, ancien=None, code=None):
    """Pose le mot de passe (lié au nom d'utilisateur) ; un code d'activation en attente ne sert plus. → son empreinte, ou None (rien n'est
    changé) si la preuve vérifiée ne vaut plus au moment d'écrire : ancien = empreinte du mot de passe remplacé, code = empreinte du code
    d'activation employé (servi, annulé ou remplacé pendant le calcul)."""
    hv = ch08_hash(pw)
    with _wlock:
        if ancien is not None and ch08_pw(c, appuser_id, userid) != ancien:
            return None
        if code is not None and not c.execute("DELETE FROM auth_code WHERE appuser_id=? AND hash=?", (str(appuser_id), code)).rowcount:
            c.rollback()
            return None
        c.execute("INSERT INTO auth_pw(appuser_id, hash, changed, userid) VALUES(?,?,?,?) ON CONFLICT(appuser_id) DO UPDATE SET "
                  "hash=excluded.hash, changed=excluded.changed, userid=excluded.userid",
                  (str(appuser_id), hv, datetime.datetime.now().isoformat(timespec="seconds"), userid))
        c.execute("DELETE FROM auth_code WHERE appuser_id=?", (str(appuser_id),))
        c.commit()
    return hv


def ch08_parse(s):
    """APPROLE.RIGHTS « m,i;m,i; » → {(m, i)} ; lecture tolérante, même règle que ch08aRightsParse de la page."""
    out = set()
    for p in str(s if s is not None else "").split(";"):
        q = p.split(",")
        if len(q) >= 2 and re.fullmatch(r"[+-]?\d+", q[0].strip()) and re.fullmatch(r"[+-]?\d+", q[1].strip()):
            out.add((int(q[0].strip()), int(q[1].strip())))
    return out


def ch08_rights_data(c):
    """(jeux {id: codes}, fonction → [jeux], compte → [fonctions]) sur rec, recalculés quand la séquence change."""
    s = cur_seq(c)
    if _ch08_rc["seq"] != s:
        def live(t):
            for i, v in c.execute("SELECT id, val FROM rec WHERE t=? AND val IS NOT NULL", (t,)):
                try:
                    x = json.loads(v)
                except ValueError:
                    continue
                if isinstance(x, dict):
                    yield i, x
        roles = {i: ch08_parse(x.get("RIGHTS")) for i, x in live("approle")}
        c2r, u2c = {}, {}
        for _, x in live("appcompanyrole_approle"):
            c2r.setdefault(str(x.get("APPCOMPANYROLE_ID")), []).append(str(x.get("APPROLES_ID")))
        for _, x in live("appuser_appcompanyrole"):
            u2c.setdefault(str(x.get("APPUSER_ID")), []).append(str(x.get("APPCOMPANYROLES_ID")))
        _ch08_rc.update(seq=s, d=(roles, c2r, u2c))
    return _ch08_rc["d"]


def ch08_profil(c, u):
    """Profil SUBGestion enregistré pour ce compte (collection « sgacces », réservée à l'administrateur), ou None."""
    if not u:
        return None
    p = (ch08_rec(c, "sgacces", "user:" + str(u.get("ID"))) or {}).get("PROFIL")
    return p if p in ("admin", "concepteur", "cdp", "collab") else None


def ch08_can(c, u, key, auth=None):
    """Droit des fonctions du compte (jeux de privilèges, superadmin (0,0) donne tout). Ouverture de session active (ou auth=True) :
    rien sans compte actif ; profil administrateur (ou concepteur) enregistré dans « sgacces » = tous les droits ; base SANS jeux de
    privilèges = aucun droit pour les autres comptes (jamais « tout le monde administrateur »). Aucun droit ne dépend du nom d'un compte.
    Base d'essai du Mac sans ouverture de session (appels de ce Mac seulement) : base sans jeux = tout permis (amorçage)."""
    roles, c2r, u2c = ch08_rights_data(c)
    if not (ch08_auth_on(c) if auth is None else auth):
        if not roles:
            return True
        if not u:
            return False
    else:
        if not ch08_actif(u):
            return False
        if ch08_profil(c, u) in ("admin", "concepteur"):
            return True
        if not roles:
            return False
    fs = u2c.get(str(u.get("ID")))
    if not fs:
        return False
    have = set()
    for f in fs:
        for r in c2r.get(f, []):
            have |= roles.get(r, set())
    return CH08_CODES[key] in have or (0, 0) in have


# Réglages réservés : (droit exigé en plus de « admin », son libellé, noms, débuts de noms). Une seule table : un droit ajouté ici a
# toujours son libellé. ⚠ JUMELLE de CH08A_RIGHTS (DeltaSub.html ; libellés d'adminGeneral et d'adminAddresses) : les modifier ensemble.
CH08_SET_DROITS = (("adminGeneral", "Réglages : paramètres du système", CH08_SET_GEN, ("standardFont", "standardTableFont")),
                   ("adminAddresses", "Réglages : paramètres des adresses", CH08_SET_ADR, ("displayPhone",)))


def ch08_set_right(n):
    """(droit exigé en plus de « admin », son libellé) pour écrire le réglage n, ou None (réglage libre)."""
    for k, lib, noms, debuts in CH08_SET_DROITS:
        if n in noms or n.startswith(debuts):
            return k, lib
    return None


def ch08_refuse(c, ops, u, admin=True):
    """Règles d'écriture des comptes, signatures et réglages : (collection, message à afficher) du premier refus, ou None. Le message
    est choisi là où la règle décide (nom bloqué, droits du compte, signature d'un autre, réglage réservé). admin = profil
    administrateur SUBGestion (contexte sans filtrage) : la gestion des comptes exige ce profil EN PLUS du droit « gestion des
    utilisateurs »."""
    for op in ops:
        t, i, v = op.get("t"), str(op.get("id")), op.get("val")
        if t in CH08_ADMIN_T:
            if t == "appuser" and isinstance(v, dict) and ch08_bloque(v.get("USERID")):
                old = ch08_rec(c, "appuser", i)
                if not old or old.get("USERID") != v.get("USERID"):
                    return t, "Nom de compte réservé : il ne peut être donné à aucun compte."   # nom d'un compte bloqué
            if t == "appuser" and u and i == str(u.get("ID")) and isinstance(v, dict):
                old = ch08_rec(c, "appuser", i)
                if old is not None and all(old.get(k) == v.get(k) for k in set(old) | set(v) if k not in CH08_SELF):
                    continue   # Préférences ▸ Utilisateur : le compte lui-même, 5 champs seulement
            if not (admin and ch08_can(c, u, "userAdmin")):
                return t, "Comptes d'utilisateurs : réservés à l'administrateur (gestion des utilisateurs)."
        elif t == "appusersignature":
            if not (u and i == str(u.get("ID"))) and not (admin and ch08_can(c, u, "userAdmin")):
                return t, "Signature : seule la vôtre se modifie, les autres sont réservées à l'administrateur."
        elif t == "setting":
            old = ch08_rec(c, "setting", i) or {}
            for n in {str(old.get("SETTINGNAME") or ""), str((v if isinstance(v, dict) else {}).get("SETTINGNAME") or "")}:
                d = ch08_set_right(n)
                if d and not ch08_can(c, u, "admin"):
                    return t, "Paramètres système : réservés à l'administrateur."
                if d and not ch08_can(c, u, d[0]):   # administrateur sans le droit particulier : nommer ce droit (libellé de la page)
                    return t, "Paramètres système : il vous faut aussi le droit « %s »." % d[1]
    return None


def ch08_send(h, code, obj, cookie=None, entetes=None):
    b = js(obj).encode("utf-8")
    h.send_response(code)
    h.send_header("Content-Type", "application/json; charset=utf-8")
    h.send_header("Content-Length", str(len(b)))
    h.send_header("Cache-Control", "no-store")
    if cookie:
        h.send_header("Set-Cookie", cookie)
    for k, v in (entetes or {}).items():
        h.send_header(k, v)
    h.end_headers()
    h.wfile.write(b)
    return False


def ch08_err(h, code, e, msg=None):
    """Refus : clé e du contrat et son texte (CH08_MSG) ; msg = clé d'un autre texte quand la même clé a deux sens."""
    return ch08_send(h, code, {"ok": False, "error": e, "msg": CH08_MSG.get(msg or e, e)})


def ch08_trop(h, attente):
    """429 pendant un blocage (même réponse que le compte existe ou non)."""
    attente = max(1, int(attente))
    return ch08_send(h, 429, {"ok": False, "error": "trop", "attente": attente,
                              "msg": "Trop d'essais : réessayez dans %s." % ("%d s" % attente if attente < 120 else "%d min" % ((attente + 59) // 60))})


def ch08_cookie_nom(h):
    """(nom du cookie de session, suffixe) : en https (HTTPS du serveur, ou relais local en HTTPS : Tailscale serve), préfixe « __Host- » —
    le navigateur n'accepte un tel cookie que posé par ce nom exact (Secure, Path=/, sans Domain) : la page d'un nom voisin du même domaine
    ne peut ni le poser ni le remplacer par celui d'un autre compte."""
    return ("__Host-" + CH08_COOKIE, "; Secure") if TLS_ACTIF.is_set() or relais_https(h) else (CH08_COOKIE, "")


def ch08_cookie(tok, remember, h):
    nom, sur = ch08_cookie_nom(h)
    return "%s=%s; Path=/; HttpOnly; SameSite=Strict%s%s" % (nom, tok, "; Max-Age=%d" % CH08_TTL_LONG if remember else "", sur)


def ch08_efface(h):
    """en-tête Set-Cookie qui efface le cookie de session de ce navigateur"""
    nom, sur = ch08_cookie_nom(h)
    return "%s=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0%s" % (nom, sur)


def ch08_token(h):
    """Jeton du cookie de session, ou None : aucun, ou plusieurs (un autre site du domaine en a posé un : lequel est le bon ne se sait pas)."""
    nom = ch08_cookie_nom(h)[0]
    paires = [x.strip().partition("=") for x in "; ".join(h.headers.get_all("Cookie") or []).split(";")]
    vus = [v.strip() for k, _, v in paires if k.strip() == nom]
    return vus[0] if len(vus) == 1 and vus[0] else None


def ch08_th(tok):
    return hashlib.sha256(tok.encode("utf-8")).hexdigest()


def ch08_valid(s, now):
    """Session non révoquée, active récemment, et ouverte depuis moins de 24 h (30 jours si « Mémoriser »)."""
    rem = bool(s[7])
    return (not s[8] and now - (s[6] or 0) <= (CH08_TTL_LONG if rem else CH08_TTL)
            and now - (s[5] or 0) <= (CH08_MAX_LONG if rem else CH08_MAX))


CH08_COLS = "token_hash, appuser_id, userid, ip, ua, created, last, remember, revoked"


def ch08_session(h, c, touch=True):
    """Session valide du poste (cookie ds_session) → dict (avec « user » = APPUSER), sinon None et h.ch08_reason =
    aucune | expire | reprise | rejet | mdp | session (compte supprimé, désactivé, renommé ou bloqué)."""
    h.ch08_reason = "aucune"
    tok = ch08_token(h)
    if not tok:
        return None
    r = c.execute("SELECT %s FROM auth_session WHERE token_hash=?" % CH08_COLS, (ch08_th(tok),)).fetchone()
    now = time.time()
    if not r:
        h.ch08_reason = "expire"
        return None
    if r[8]:
        h.ch08_reason = r[8]
        return None
    if not ch08_valid(r, now):
        h.ch08_reason = "expire"
        return None
    u = ch08_rec(c, "appuser", r[1])
    if not ch08_actif(u) or u.get("USERID") != r[2]:   # session liée au compte ET à son nom d'utilisateur
        h.ch08_reason = "session"
        return None
    if touch and now - (r[6] or 0) > 60:   # « last » mis à jour une fois par minute au plus
        with _wlock:
            c.execute("UPDATE auth_session SET last=? WHERE token_hash=?", (now, r[0]))
            c.commit()
    s = dict(zip(CH08_COLS.split(", "), r))
    s["user"] = dict(u, ID=u.get("ID", r[1]))
    return s


def ch08_sessions_of(c, appuser_id, now):
    return [r for r in c.execute("SELECT %s FROM auth_session WHERE appuser_id=? AND revoked IS NULL" % CH08_COLS, (str(appuser_id),))
            if ch08_valid(r, now)]


def ch08_revoke(c, appuser_id, why, keep=None):
    """Révoque les sessions valides d'un compte (motif gardé 24 h) ; keep = jeton (haché) à épargner. → nombre."""
    now = time.time()
    n = 0
    with _wlock:
        for r in ch08_sessions_of(c, appuser_id, now):
            if r[0] != keep:
                c.execute("UPDATE auth_session SET revoked=?, last=? WHERE token_hash=?", (why, now, r[0]))
                n += 1
        c.commit()
    return n


def ch08_purge(c):
    now = time.time()
    with _wlock:
        c.execute("DELETE FROM auth_session WHERE (revoked IS NOT NULL AND last<?)"
                  " OR (revoked IS NULL AND COALESCE(remember,0)=0 AND (last<? OR created<?))"
                  " OR (revoked IS NULL AND remember=1 AND (last<? OR created<?))",
                  (now - 86400, now - CH08_TTL, now - CH08_MAX, now - CH08_TTL_LONG, now - CH08_MAX_LONG))
        c.execute("DELETE FROM auth_fail WHERE ts<?", (now - CH08_FAIL_WIN,))
        c.execute("DELETE FROM auth_code WHERE expire<?", (now,))
        c.execute("DELETE FROM auth_connu WHERE ts<?", (now - CH08_CONNU,))
        c.execute("DELETE FROM journal WHERE ts<?", (now - 400 * 86400,))
        c.commit()


def _ch08_attente(ts, seuil):
    """Échecs (instants) de la fenêtre → secondes d'attente : 0 sous le seuil ; puis 60 s, doublées tous les « seuil » échecs de plus."""
    if len(ts) < seuil:
        return 0
    palier = min((len(ts) - seuil) // seuil, 10)
    return max(0, int(max(ts) + min(CH08_BLOC * (2 ** palier), CH08_BLOC_MAX) - time.time() + 0.999))


def ch08_attente(c, uid, ip, connu):
    """Attente imposée (secondes, 0 = libre) : par adresse toujours ; par compte seulement pour une adresse que ce compte n'a jamais
    utilisée (un tiers ne bloque pas un collègue sur son poste habituel ; seuls ses propres essais de là-bas comptent pour lui)."""
    now = time.time()
    a = _ch08_attente([t for (t,) in c.execute("SELECT ts FROM auth_fail WHERE ip=? AND ts>?", (ip, now - CH08_FAIL_WIN))], CH08_FAIL_N_IP)
    if not connu:
        a = max(a, _ch08_attente([t for (t,) in c.execute("SELECT ts FROM auth_fail WHERE userid=? AND ts>? AND COALESCE(connu,0)=0",
                                                         (uid, now - CH08_FAIL_WIN))], CH08_FAIL_N_COMPTE))
    return a


def ch08_fail(c, uid, ip, connu=False):
    with _wlock:
        c.execute("INSERT INTO auth_fail(userid, ts, ip, connu) VALUES(?,?,?,?)", (uid, time.time(), ip, 1 if connu else 0))
        c.commit()


def ch08_ip_connue(c, appuser_id, ip):
    r = c.execute("SELECT ts FROM auth_connu WHERE appuser_id=? AND ip=?", (str(appuser_id), ip)).fetchone()
    return bool(r) and time.time() - (r[0] or 0) <= CH08_CONNU


class _Tour:
    """Un essai à la fois pour ce compte et cette adresse : le contrôle du blocage et l'inscription de l'échec ne se croisent pas."""
    def __init__(self, uid, ip):
        n = len(_ch08_tours)
        self.v = sorted({hash(("u", uid)) % n, hash(("i", ip)) % n})
        self.pris = []

    def __enter__(self):
        for k in self.v:
            if not _ch08_tours[k].acquire(timeout=20):
                self.__exit__()
                return False
            self.pris.append(_ch08_tours[k])
        return True

    def __exit__(self, *a):
        while self.pris:
            self.pris.pop().release()


def ch08_local(h):
    """Appel venu de cette machine sans relais (essais, outils locaux)."""
    return (h.client_address[0] in ("127.0.0.1", "::1") and not h.headers.get("X-Forwarded-For")
            and not h.headers.get("Tailscale-User-Login") and not h.headers.get("Forwarded"))


def ch08_canal_ok(h):
    """Mot de passe ou code jamais reçu en clair sur le réseau : HTTPS du serveur, relais local (Tailscale serve, proxy de DSM) ou
    serveur sans HTTPS configuré (essais). HTTPS configuré mais certificat pas encore là : connexion refusée en HTTP."""
    return not (TLS_CERT and TLS_KEY) or bool(getattr(h.server, "tls", False)) or relais_local(h)


def ch08_ua_desc(ua):
    """« Chrome · macOS » : navigateur et système du poste (« Document verrouillé », « Utilisateurs actifs »)."""
    ua = ua or ""
    b = next((n for k, n in (("Edg/", "Edge"), ("OPR/", "Opera"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"), ("Safari/", "Safari"))
              if k in ua), "Navigateur")
    s = next((n for k, n in (("iPhone", "iOS"), ("iPad", "iPadOS"), ("Android", "Android"), ("Mac OS X", "macOS"), ("Windows", "Windows"),
                             ("Linux", "Linux")) if k in ua), "")
    return b + (" · " + s if s else "")


def ch08_iso(ts):
    return datetime.datetime.fromtimestamp(ts or 0).isoformat(timespec="seconds")


def journal(h, evt, compte="", detail=""):
    """Journal de sécurité : ligne horodatée dans le journal du conteneur + table « journal » (400 jours ; administrateur)."""
    ip = ip_client(h) if h is not None else "ligne de commande"
    now = time.time()
    compte, detail = (re.sub(r"[\x00-\x1f\x7f-\x9f  ]+", " ", str(x)) for x in (compte, detail))   # un événement = une ligne
    print("SÉCURITÉ %s %s %s %s %s" % (ch08_iso(now), ip, evt, compte[:80], detail[:200]), file=sys.stderr)
    try:
        c = db()
        try:
            with _wlock:
                c.execute("INSERT INTO journal(ts, ip, evt, compte, detail) VALUES(?,?,?,?,?)", (now, ip, evt, compte[:80], detail[:200]))
                c.commit()
        finally:
            c.close()
    except Exception as e:
        print("Journal de sécurité impossible :", e, file=sys.stderr)


def ch08_connu(c, uid):
    """nom écrit au journal pour un nom tapé sur la page de connexion : celui d'un compte, sinon « compte inconnu » (souvent une faute de
    frappe, parfois un mot de passe tapé dans le mauvais champ)"""
    return uid if ch08_user(c, uid) else "compte inconnu"


def ch08_open(h, c, u, remember, preuve, effacees=(), reprises=()):
    """Nouvelle session du compte u → valeur de l'en-tête Set-Cookie. L'ancienne session de ce navigateur (autre compte) est effacée ;
    l'adresse devient « connue » du compte. preuve = empreinte du mot de passe vérifié : s'il a été changé entre-temps, aucune session n'est
    ouverte ni fermée (None). Sessions du compte (jetons hachés) que celle-ci remplace : effacees (même poste), reprises (autre poste, motif
    gardé)."""
    tok, now = secrets.token_urlsafe(32), time.time()
    old, ip = ch08_token(h), ip_client(h)
    with _wlock:
        if ch08_pw(c, u["ID"], u.get("USERID")) != preuve:
            return None
        for th in effacees:
            c.execute("DELETE FROM auth_session WHERE token_hash=?", (th,))
        for th in reprises:
            c.execute("UPDATE auth_session SET revoked='reprise', last=? WHERE token_hash=?", (now, th))
        if old:
            c.execute("DELETE FROM auth_session WHERE token_hash=?", (ch08_th(old),))
        c.execute("INSERT INTO auth_session VALUES(?,?,?,?,?,?,?,?,NULL)",
                  (ch08_th(tok), str(u["ID"]), u.get("USERID"), ip, (h.headers.get("User-Agent") or "")[:300],
                   now, now, 1 if remember else 0))
        c.execute("INSERT INTO auth_connu VALUES(?,?,?) ON CONFLICT(appuser_id, ip) DO UPDATE SET ts=excluded.ts", (str(u["ID"]), ip, now))
        c.execute("DELETE FROM auth_fail WHERE userid=? AND ip=?", (u.get("USERID"), ip))
        c.commit()
    return ch08_cookie(tok, remember, h)


def ch08_body(h):
    try:
        n = int(h.headers.get("Content-Length") or 0)
    except ValueError:
        raise ValueError("longueur invalide")
    if n < 0 or n > 65536:
        raise ValueError("requête trop grande")
    b = json.loads(h.rfile.read(n).decode("utf-8") or "{}") if n else {}
    return b if isinstance(b, dict) else {}


def ch08_mdp_refus(new, conf, u=None):
    """None si le nouveau mot de passe est accepté ; sinon « new » (différents, trop court ou trop long : CH08_MINLEN, CH08_MAXLEN) ou « faible » (nom
    d'utilisateur, nom, initiales, mot de passe courant, un ou deux caractères répétés)."""
    if not isinstance(new, str) or new != conf or len(new) < CH08_MINLEN or len(new) > CH08_MAXLEN:
        return "new"
    b = new.lower()
    if b in CH08_COURANTS or len(set(b)) < 3 or re.fullmatch(r"(substances?|motdepasse|password|azerty|qwert[yz]|admin|bienvenue)\W?\d{0,4}\W?", b):
        return "faible"
    for x in ((u or {}).get("USERID"), (u or {}).get("NAME"), (u or {}).get("INITIALS")):
        x = re.sub(r"\s+", "", str(x or "").lower())
        if len(x) >= 3 and re.sub(r"\s+", "", b).rstrip("0123456789!.?-_ ") in (x, x[::-1]):
            return "faible"
    return None


def ch08_login(h, c, b):
    """Blocage (adresse, compte), compte (exact, actif, non bloqué), empreinte, autre session (409 / reprise).
    Compte inconnu, désactivé, sans mot de passe ou mot de passe faux : même réponse, même durée, échec compté."""
    if not ch08_auth_on(c):
        return ch08_err(h, 400, "mode")
    if not ch08_canal_ok(h):
        return ch08_err(h, 403, "clair")
    ch08_purge(c)
    uid, pw = str(b.get("userid") or "")[:120], str(b.get("password") or "")[:CH08_MAXLEN]
    ip = ip_client(h)
    with _Tour(uid, ip) as libre:
        if not libre:
            return ch08_trop(h, 20)
        u = ch08_user(c, uid)
        connu = bool(u) and ch08_ip_connue(c, u["ID"], ip)
        att = ch08_attente(c, uid, ip, connu)
        if att:
            journal(h, "connexion_bloquee", ch08_connu(c, uid), "%d s" % att)
            return ch08_trop(h, att)
        hp = ch08_pw(c, u["ID"], uid) if ch08_actif(u) else None
        if hp is None:
            ch08_hash(pw)   # même durée qu'un mot de passe faux
        if hp is None or not ch08_verify(pw, hp):
            ch08_fail(c, uid, ip, connu)
            journal(h, "connexion_refusee", ch08_connu(c, uid))
            return ch08_err(h, 401, "login")
    now, ua = time.time(), (h.headers.get("User-Agent") or "")[:300]
    others = ch08_sessions_of(c, u["ID"], now)
    same = [r for r in others if r[3] == ip and r[4] == ua]            # même poste : reprise silencieuse
    other = [r for r in others if r not in same]
    if other and not b.get("override"):
        r = max(other, key=lambda x: x[5] or 0)
        return ch08_send(h, 409, {"ok": False, "locked": {"user": ch08_ua_desc(r[4]), "host": r[3], "since": ch08_iso(r[5])}})
    ck = ch08_open(h, c, u, bool(b.get("remember")), hp, [r[0] for r in same], [r[0] for r in other])
    if ck is None:   # mot de passe changé pendant la vérification
        ch08_fail(c, uid, ip, connu)
        journal(h, "connexion_refusee", uid)
        return ch08_err(h, 401, "login")
    journal(h, "connexion", uid)
    return ch08_send(h, 200, {"ok": True, "user": {"ID": u["ID"], "USERID": uid}}, ck)


def ch08_actor(h, c, b):
    """Compte qui agit : celui de la session (mode avec mot de passe) ; base d'essai du Mac sans mot de passe (appels de ce Mac
    seulement) : celui dont l'USERID est « who »."""
    if ch08_auth_on(c):
        s = ch08_session(h, c)
        return (s["user"] if s else None), s
    return ch08_user(c, str(b.get("who") or "")), None


def ch08_password(h, c, b):
    """Modifier son mot de passe : ancien mot de passe = preuve, nouveau saisi deux fois. Ouverture de session active : session du
    compte exigée ; toutes ses sessions sont fermées, puis une nouvelle est ouverte sur ce poste (nouveau jeton). Nouveau identique à
    l'ancien : refusé (« identique ») — ici seulement, pas à l'activation ni à la remise : ce refus y révélerait l'ancien."""
    old = str(b.get("old") or "")[:CH08_MAXLEN]
    new, conf = str(b.get("new") or ""), str(b.get("confirm") or "")
    if ch08_auth_on(c):
        s = ch08_session(h, c)
        if not s:
            return ch08_send(h, 401, {"ok": False, "error": "session", "reason": h.ch08_reason})
        u = s["user"]
        uid = str(u.get("USERID") or "")
        if b.get("userid") not in (None, "", uid):
            return ch08_err(h, 403, "droits")
        ip = ip_client(h)
        with _Tour(uid, ip) as libre:
            if not libre:
                return ch08_trop(h, 20)
            att = ch08_attente(c, uid, ip, True)
            if att:
                return ch08_trop(h, att)
            hp = ch08_pw(c, u["ID"], uid)
            if hp is None or not ch08_verify(old, hp):
                ch08_fail(c, uid, ip, True)
                journal(h, "changement_mdp_refuse", uid)
                return ch08_err(h, 403, "old")
        e = ch08_mdp_refus(new, conf, u)
        if e:
            return ch08_err(h, 403, e)
        if new == old:
            return ch08_err(h, 403, "identique")
        hv = ch08_set_pw(c, u["ID"], new, uid, ancien=hp)
        n = ch08_revoke(c, u["ID"], "mdp") if hv else 0
        ck = ch08_open(h, c, u, bool(s["remember"]), hv) if hv else None
        if ck is None:   # mot de passe changé ailleurs au même moment : l'ancien ne vaut plus
            return ch08_err(h, 403, "old")
        journal(h, "mot_de_passe_change", uid, "%d autre(s) session(s) fermée(s)" % n)
        return ch08_send(h, 200, {"ok": True, "closed": n}, ck)
    # base d'essai du Mac sans ouverture de session (appels de ce Mac seulement)
    uid = str(b.get("userid") or "")
    u = ch08_user(c, uid)
    if not ch08_actif(u):
        ch08_hash(old)
        return ch08_err(h, 403, "old")
    hp = ch08_pw(c, u["ID"], uid)
    if hp is not None:
        if not ch08_verify(old, hp):
            return ch08_err(h, 403, "old")
    elif old:
        return ch08_err(h, 403, "old")
    e = ch08_mdp_refus(new, conf, u)
    if e:
        return ch08_err(h, 403, e)
    if new == old:
        return ch08_err(h, 403, "identique")
    ch08_set_pw(c, u["ID"], new, uid)
    return ch08_send(h, 200, {"ok": True})


def ch08_first(h, c, b):
    """Ancienne « première connexion libre » (le premier venu choisissait le mot de passe) : supprimée, remplacée par le code d'activation."""
    return ch08_err(h, 410, "activation")


def ch08_gestionnaire(h, c):
    """Session d'un administrateur SUBGestion (profil sans filtrage) qui a le droit « gestion des utilisateurs » → session ;
    sinon réponse déjà envoyée (400, 401 ou 403) et None."""
    if not ch08_auth_on(c):
        ch08_err(h, 400, "mode")
        return None
    s = ch08_session(h, c)
    if not s:
        ch08_send(h, 401, {"ok": False, "error": "session", "reason": h.ch08_reason})
        return None
    h.ch08_user = s
    if not ch08_can(c, s["user"], "userAdmin") or sg_contexte(h, c) is not None:
        ch08_err(h, 403, "droits")
        return None
    return s


def ch08_reset(h, c, b):
    """Premier mot de passe d'un compte QUI N'EN A PAS, choisi par l'administrateur : base d'essai du Mac seulement, avec ou sans
    ouverture de session. Un mot de passe choisi par une personne n'est jamais remplacé (403 « reset »), le sien compris. Aucune session
    à fermer : sans mot de passe, un compte n'en a pas. Base du bureau : toujours refusé (403 « activation ») — la personne choisit
    elle-même son mot de passe (oublié = nouveau code d'activation ; le changer = POST /api/password, ancien exigé)."""
    if MODE_BUREAU:
        return ch08_err(h, 403, "activation", "remise")
    on = ch08_auth_on(c)
    if on:
        s = ch08_gestionnaire(h, c)
        if not s:
            return False
    else:
        actor, s = ch08_actor(h, c, b)
        if not ch08_can(c, actor, "userAdmin"):
            return ch08_err(h, 403, "droits")
    aid = str(b.get("appuser_id") or "")
    u = ch08_rec(c, "appuser", aid)
    if not u or ch08_bloque(u.get("USERID")):
        return ch08_err(h, 403, "droits")
    u = dict(u, ID=u.get("ID", aid))
    uid = str(u.get("USERID") or "")
    if ch08_pw(c, aid, uid) is not None:
        return ch08_err(h, 403, "reset")
    e = ch08_mdp_refus(str(b.get("new") or ""), str(b.get("confirm") or ""), u)
    if e:
        return ch08_err(h, 403, e)
    ch08_set_pw(c, aid, str(b.get("new")), uid)
    if on:
        journal(h, "premier_mot_de_passe", uid, "par " + str(s["user"].get("USERID")))
    return ch08_send(h, 200, {"ok": True})


def ch08_code_neuf():
    return "-".join("".join(secrets.choice(CH08_CODE_ALPHA) for _ in range(4)) for _ in range(3))


def ch08_code_norm(code):
    return re.sub(r"[^A-Z0-9]", "", str(code or "").upper())[:40]


def ch08_code_post(h, c, b):
    """POST /api/activation/code {appuser_id} (administrateur) → code à usage unique, valable 7 jours, affiché UNE fois (seule son
    empreinte est gardée). Un nouveau code remplace le précédent ; le mot de passe actuel éventuel reste valable jusqu'à son emploi."""
    s = ch08_gestionnaire(h, c)
    if not s:
        return False
    aid = str(b.get("appuser_id") or "")
    u = ch08_rec(c, "appuser", aid)
    if not u:
        return ch08_err(h, 404, "compte")
    u = dict(u, ID=u.get("ID", aid))
    if not ch08_actif(u):
        return ch08_err(h, 409, "inactif")
    code, now = ch08_code_neuf(), time.time()
    hv = ch08_hash(ch08_code_norm(code))
    with _wlock:
        c.execute("INSERT INTO auth_code VALUES(?,?,?,?,?,?) ON CONFLICT(appuser_id) DO UPDATE SET userid=excluded.userid, "
                  "hash=excluded.hash, cree=excluded.cree, expire=excluded.expire, par=excluded.par",
                  (aid, u.get("USERID"), hv, now, now + CH08_CODE_TTL, str(s["user"].get("USERID") or "")))
        c.commit()
    journal(h, "code_activation_cree", u.get("USERID"), "par " + str(s["user"].get("USERID")))
    return ch08_send(h, 200, {"ok": True, "appuser_id": aid, "userid": u.get("USERID"), "code": code,
                              "expire": ch08_iso(now + CH08_CODE_TTL), "mot_de_passe": ch08_pw(c, aid, u.get("USERID")) is not None})


def ch08_code_annuler(h, c, b):
    """POST /api/activation/annuler {appuser_id} (administrateur) : code en attente supprimé."""
    s = ch08_gestionnaire(h, c)
    if not s:
        return False
    aid = str(b.get("appuser_id") or "")
    with _wlock:
        n = c.execute("DELETE FROM auth_code WHERE appuser_id=?", (aid,)).rowcount
        c.commit()
    if n:
        journal(h, "code_activation_annule", aid, "par " + str(s["user"].get("USERID")))
    return ch08_send(h, 200, {"ok": True, "annule": bool(n)})


def ch08_activation(h, c, b):
    """POST /api/activation {userid, code, new, confirm, remember} (sans session) : première connexion (ou mot de passe oublié) avec le
    code remis par l'administrateur → mot de passe posé, code effacé, autres sessions du compte fermées, session ouverte."""
    if not ch08_auth_on(c):
        return ch08_err(h, 400, "mode")
    if not ch08_canal_ok(h):
        return ch08_err(h, 403, "clair")
    ch08_purge(c)
    uid, code = str(b.get("userid") or "")[:120], ch08_code_norm(b.get("code"))
    new, conf = str(b.get("new") or ""), str(b.get("confirm") or "")
    e = ch08_mdp_refus(new, conf, {"USERID": uid})   # avant toute vérification : la réponse ne dit rien du code
    if e:
        return ch08_err(h, 400, e)
    ip = ip_client(h)
    with _Tour(uid, ip) as libre:
        if not libre:
            return ch08_trop(h, 20)
        att = ch08_attente(c, uid, ip, False)
        if att:
            journal(h, "activation_bloquee", ch08_connu(c, uid), "%d s" % att)
            return ch08_trop(h, att)
        u = ch08_user(c, uid)
        r = c.execute("SELECT hash, expire, userid FROM auth_code WHERE appuser_id=?", (str(u["ID"]),)).fetchone() if u else None
        if not r:
            ch08_hash(code or "-")   # même durée qu'un code faux
        if not (r and ch08_actif(u) and r[2] == uid and (r[1] or 0) > time.time() and ch08_verify(code, r[0])):
            ch08_fail(c, uid, ip, False)
            journal(h, "activation_refusee", ch08_connu(c, uid))
            return ch08_err(h, 401, "code")
    e = ch08_mdp_refus(new, conf, u)
    if e:
        return ch08_err(h, 400, e)   # code gardé : le collaborateur choisit un autre mot de passe
    hv = ch08_set_pw(c, u["ID"], new, uid, code=r[0])   # efface aussi le code, une seule fois
    n = ch08_revoke(c, u["ID"], "mdp") if hv else 0
    ck = ch08_open(h, c, u, bool(b.get("remember")), hv) if hv else None
    if ck is None:   # code servi, annulé ou remplacé entre-temps : même réponse qu'un code faux
        ch08_fail(c, uid, ip, False)
        journal(h, "activation_refusee", uid)
        return ch08_err(h, 401, "code")
    journal(h, "activation", uid, "%d autre(s) session(s) fermée(s)" % n)
    return ch08_send(h, 200, {"ok": True, "user": {"ID": u["ID"], "USERID": uid}}, ck)


def ch08_comptes(h, c):
    """GET /api/comptes (administrateur) : état de chaque compte (mot de passe, code d'activation en attente, aucun) sans aucun secret."""
    s = ch08_gestionnaire(h, c)
    if not s:
        return False
    ch08_purge(c)
    now = time.time()
    pw = {a: (ch, uid) for a, ch, uid in c.execute("SELECT appuser_id, changed, userid FROM auth_pw")}
    codes = {a: (cree, exp, par, uid) for a, cree, exp, par, uid in c.execute("SELECT appuser_id, cree, expire, par, userid FROM auth_code")}
    sess = {}
    for r in c.execute("SELECT %s FROM auth_session WHERE revoked IS NULL" % CH08_COLS):
        if ch08_valid(r, now):
            sess[r[1]] = sess.get(r[1], 0) + 1
    out = []
    for i, v in _sg_lignes(c, "appuser"):
        uid = v.get("USERID")
        a_pw = i in pw and pw[i][1] == uid
        cd = codes.get(i)
        cd = cd if cd and cd[3] == uid and cd[1] > now else None
        out.append({"ID": v.get("ID", i), "USERID": uid, "NAME": v.get("NAME"), "actif": ch08_actif(v), "support": ch08_bloque(uid),
                    "profil": sg_profil_de(c, dict(v, ID=v.get("ID", i))),
                    "etat": "code" if cd else ("mot_de_passe" if a_pw else "aucun"), "mot_de_passe": a_pw,
                    "mot_de_passe_le": pw[i][0] if a_pw else None,
                    "code": {"cree": ch08_iso(cd[0]), "expire": ch08_iso(cd[1]), "par": cd[2]} if cd else None,
                    "sessions": sess.get(str(i), 0)})
    out.sort(key=lambda x: str(x["USERID"] or "").lower())
    return ch08_send(h, 200, {"ok": True, "comptes": out, "code_jours": CH08_CODE_TTL // 86400})


def ch08_journal_get(h, c, q):
    """GET /api/journal?n=200 (administrateur) : derniers événements de sécurité (connexions, échecs, blocages, codes, imports…)."""
    s = ch08_gestionnaire(h, c)
    if not s:
        return False
    try:
        n = max(1, min(1000, int((q.get("n") or ["200"])[0])))
    except ValueError:
        n = 200
    rows = c.execute("SELECT ts, ip, evt, compte, detail FROM journal ORDER BY ts DESC LIMIT ?", (n,)).fetchall()
    return ch08_send(h, 200, {"ok": True, "evenements": [{"le": ch08_iso(t), "ip": ip, "evt": e, "compte": u, "detail": d} for t, ip, e, u, d in rows]})


def ch08_auth_get(h, c):
    on = ch08_auth_on(c)
    if on and not ch08_gestionnaire(h, c):
        return False
    now = time.time()
    n = sum(1 for r in c.execute("SELECT %s FROM auth_session WHERE revoked IS NULL" % CH08_COLS) if ch08_valid(r, now)) if on else 0
    return ch08_send(h, 200, {"ok": True, "auth": on, "bureau": MODE_BUREAU, "firstFree": False, "sessions": n,
                              "withPassword": [i for (i,) in c.execute("SELECT appuser_id FROM auth_pw ORDER BY appuser_id")]})


def ch08_auth_post(h, c, b):
    """Base du bureau : rien à régler (ouverture de session obligatoire). Base d'essai du Mac : activer (compte « gestion des
    utilisateurs » avec mot de passe vérifié → session ouverte) ou désactiver (session d'un administrateur)."""
    if MODE_BUREAU:
        return ch08_err(h, 400, "bureau")
    en = bool(b.get("enable"))
    if ch08_auth_on(c):
        s = ch08_gestionnaire(h, c)
        if not s:
            return False
        if not en:
            ch08_set_meta(c, "auth_enabled", "0")
            with _wlock:
                c.execute("DELETE FROM auth_session")
                c.commit()
            return ch08_send(h, 200, {"ok": True, "auth": False}, ch08_efface(h))
        return ch08_send(h, 200, {"ok": True, "auth": True})
    if not en:
        return ch08_send(h, 200, {"ok": True, "auth": False})
    uid = str(b.get("userid") or "")
    u = ch08_user(c, uid)
    if not ch08_actif(u) or not ch08_can(c, u, "userAdmin", auth=True):   # règle « avec mot de passe » : jamais par défaut
        return ch08_err(h, 403, "droits")
    ip = ip_client(h)
    with _Tour(uid, ip) as libre:
        if not libre:
            return ch08_trop(h, 20)
        att = ch08_attente(c, uid, ip, True)
        if att:
            return ch08_trop(h, att)
        hp = ch08_pw(c, u["ID"], uid)
        if hp is None or not ch08_verify(str(b.get("password") or ""), hp):
            ch08_fail(c, uid, ip, True)
            return ch08_err(h, 403, "old")
    ch08_set_meta(c, "auth_enabled", "1")
    ck = ch08_open(h, c, u, bool(b.get("remember")), hp)
    if ck is None:
        return ch08_err(h, 403, "old")
    return ch08_send(h, 200, {"ok": True, "auth": True, "user": {"ID": u["ID"], "USERID": uid}}, ck)


def ch08_sessions(h, c, reject=None):
    """« Utilisateurs actifs » et « Rejeter un utilisateur » (motif « rejet ») : administrateur."""
    s = ch08_gestionnaire(h, c)
    if not s:
        return False
    if reject is not None:
        aid = str(reject.get("appuser_id") or "")
        n = ch08_revoke(c, aid, "rejet")
        journal(h, "sessions_rejetees", aid, "par " + str(s["user"].get("USERID")))
        return ch08_send(h, 200, {"ok": True, "closed": n})
    now, out = time.time(), []
    for r in c.execute("SELECT %s FROM auth_session WHERE revoked IS NULL ORDER BY created" % CH08_COLS).fetchall():
        if ch08_valid(r, now):
            u = ch08_rec(c, "appuser", r[1]) or {}
            out.append({"appuser_id": r[1], "userid": r[2], "name": u.get("NAME") or r[2], "user": ch08_ua_desc(r[4]), "host": r[3],
                        "since": ch08_iso(r[5]), "current": r[0] == s["token_hash"]})
    return ch08_send(h, 200, {"ok": True, "sessions": out})


def ch08_route(h, c, method, path):
    if method == "GET":
        if path == "/api/session":
            if not ch08_auth_on(c):
                return ch08_send(h, 200, {"ok": True, "auth": False})
            s = ch08_session(h, c, touch=(method, path) not in CH08_RELEVES)
            if not s:
                return ch08_send(h, 401, {"ok": False, "error": "session", "reason": h.ch08_reason})
            ck = ch08_cookie(ch08_token(h), True, h) if s["remember"] else None   # 30 jours glissants (durée maximale : ch08_valid)
            h.ch08_user = s
            return ch08_send(h, 200, {"ok": True, "auth": True, "user": {"ID": s["user"]["ID"], "USERID": s["user"].get("USERID")},
                                      "acces": sg_session_info(h, c)}, ck)
        if path == "/api/auth":
            return ch08_auth_get(h, c)
        if path == "/api/sessions":
            return ch08_sessions(h, c)
        if path == "/api/comptes":
            return ch08_comptes(h, c)
        if path == "/api/journal":
            return ch08_journal_get(h, c, parse_qs(urlparse(h.path).query))
        return ch08_send(h, 405, {"ok": False, "error": "méthode"})
    if path not in CH08_POST:
        return ch08_send(h, 405, {"ok": False, "error": "méthode"})
    b = ch08_body(h)
    if path == "/api/login":
        return ch08_login(h, c, b)
    if path == "/api/logout":
        tok = ch08_token(h)
        if tok:
            s = ch08_session(h, c, touch=False)
            with _wlock:
                c.execute("DELETE FROM auth_session WHERE token_hash=?", (ch08_th(tok),))
                c.commit()
            if s:
                journal(h, "deconnexion", s["user"].get("USERID"))
        # cache HTTP du navigateur vidé (fichiers et relevés gardés en cache) ; PAS « storage » : la page garde sur le poste le code
        # d'accès et les réglages d'affichage, et purge elle-même les données du bureau (sgPurgerPoste) ; PAS « cookies » : la directive
        # vaut pour tout le domaine enregistrable (autres sites du bureau), le cookie de session est déjà effacé par ch08_efface (09.12.2026)
        return ch08_send(h, 200, {"ok": True}, ch08_efface(h), {"Clear-Site-Data": '"cache"'})
    if path == "/api/password":
        return ch08_password(h, c, b)
    if path == "/api/password/first":
        return ch08_first(h, c, b)
    if path == "/api/password/reset":
        return ch08_reset(h, c, b)
    if path == "/api/auth":
        return ch08_auth_post(h, c, b)
    if path == "/api/activation":
        return ch08_activation(h, c, b)
    if path == "/api/activation/code":
        return ch08_code_post(h, c, b)
    if path == "/api/activation/annuler":
        return ch08_code_annuler(h, c, b)
    return ch08_sessions(h, c, reject=b)


def ch08_page_connexion(h):
    b = LOGIN_PAGE.encode("utf-8")
    h.send_response(200)
    h.send_header("Content-Type", "text/html; charset=utf-8")
    h.send_header("Content-Length", str(len(b)))
    h.send_header("Cache-Control", "no-store")
    h.send_header("X-Frame-Options", "DENY")
    h.send_header("Content-Security-Policy", LOGIN_CSP)
    h.end_headers()
    h.wfile.write(b)
    return False


def ch08_gate(h, method):
    """Contrôle de session, appelé après les contrôles d'hôte, d'origine et de réseau. True = la requête suit son cours ;
    False = réponse déjà envoyée. Routes de session traitées ici (chacune contrôle ses droits). Base du bureau sans session : page de
    connexion à la place de l'app, /api/ping réduit à {ok, auth}, tout le reste 401. Base d'essai du Mac sans mot de passe : appels
    de ce Mac seulement."""
    h.ch08_user, h.ch08_reason = None, "aucune"
    path = urlparse(h.path).path
    c = db()
    try:
        if path in CH08_GET or path in CH08_POST:
            if not ch08_auth_on(c) and not ch08_local(h):
                return ch08_err(h, 403, "local")
            try:
                ch08_route(h, c, method, path)
            except ValueError as e:
                ch08_send(h, 400, {"ok": False, "error": "requete", "msg": str(e)[:200]})
            except Exception as e:
                print("Erreur %s %s : %r" % (method, path, e), file=sys.stderr)
                ch08_err(h, 500, "serveur")
            return False
        if not ch08_auth_on(c):
            if ch08_local(h):
                return True
            return ch08_err(h, 403, "local")
        s = ch08_session(h, c, touch=(method, path) not in CH08_RELEVES)
        if s:
            h.ch08_user = s
            return True
        if method == "GET" and path in STATIC:
            if MODE_BUREAU:   # base du bureau (NAS) : l'app n'est servie qu'après connexion
                return ch08_page_connexion(h)
            return True
        if method == "GET" and path == "/api/ping":
            return ch08_send(h, 200, {"ok": True, "auth": True})
        return ch08_send(h, 401, {"ok": False, "error": "session", "reason": h.ch08_reason})
    finally:
        c.close()


def ch08_who(h, c, body):
    """/api/commit : auteur (USERID de la session ; base d'essai du Mac sans mot de passe : « who » déclaré) après les règles
    d'écriture des comptes et réglages ; None = 403 envoyé."""
    ops = body.get("ops") or []
    if ch08_auth_on(c):
        s = getattr(h, "ch08_user", None)
        if not s:
            ch08_send(h, 401, {"ok": False, "error": "session", "reason": getattr(h, "ch08_reason", "aucune")})
            return None
        u, who = s["user"], str(s["user"].get("USERID") or s["userid"])
        admin = sg_contexte(h, c) is None
    else:
        who = str(body.get("who") or ip_client(h))
        u, admin = ch08_user(c, str(body.get("who") or "")), True
    refus = ch08_refuse(c, ops, u, admin)
    if refus:
        t, msg = refus
        ch08_send(h, 403, {"ok": False, "error": "droits", "t": t, "msg": msg})
        return None
    return who[:80]


def ch08_after_commit(c, ops):
    """Compte supprimé : empreinte, code, sessions et adresses connues effacés. Compte renommé : empreinte et code effacés, sessions
    fermées. Compte désactivé : sessions fermées, code effacé."""
    for op in ops:
        if op.get("t") != "appuser":
            continue
        i, v = str(op.get("id")), op.get("val")
        if v is None:
            with _wlock:
                for tb in ("auth_pw", "auth_session", "auth_code", "auth_connu"):
                    c.execute("DELETE FROM %s WHERE appuser_id=?" % tb, (i,))
                c.commit()
            continue
        if not isinstance(v, dict):
            continue
        row = c.execute("SELECT userid FROM auth_pw WHERE appuser_id=?", (i,)).fetchone()
        if row and row[0] != v.get("USERID"):
            with _wlock:
                c.execute("DELETE FROM auth_pw WHERE appuser_id=?", (i,))
                c.execute("DELETE FROM auth_code WHERE appuser_id=?", (i,))
                c.commit()
            ch08_revoke(c, i, "session")
        if not ch08_actif(v):
            with _wlock:
                c.execute("DELETE FROM auth_code WHERE appuser_id=?", (i,))
                c.commit()
            ch08_revoke(c, i, "session")


def ch08_cli(c, a):
    """Commandes locales (terminal du conteneur sur le NAS, ou Mac) : --importer-base FICHIER [--remplacer] ;
    --mot-de-passe USERID [--administrateur] (mot de passe demandé deux fois, ou deux lignes sur l'entrée standard ; --administrateur
    réactive aussi un compte désactivé)."""
    try:
        if a.importer_base:
            with open(a.importer_base, "rb") as f:
                raw = f.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            n, copie, fact = base_import(c, lire_json(raw.decode("utf-8")), a.remplacer, facturation=a.facturation)
            journal(None, "import_base", "", "%d enregistrements (ligne de commande)" % n)
            print("Base importée : %d enregistrements%s. Sessions fermées ; mots de passe gardés pour les comptes identiques (même numéro, "
                  "même nom d'utilisateur)." % (n, " ; copie de la base d'avant : %s" % copie if copie else ""))
            if fact["reprises"]:
                print("Données de Facturation reprises du fichier : %s." % ", ".join(fact["reprises"]))
            if fact["gardees"]:
                print("Données de Facturation du fichier NON reprises (celles du bureau sont gardées ; pour les remplacer : "
                      "--facturation) : %s." % ", ".join(fact["gardees"]))
        if a.mot_de_passe:
            u = ch08_user(c, a.mot_de_passe)
            if not u:
                sys.exit("Compte introuvable (le nom d'utilisateur distingue majuscules et minuscules). Base vide : importez d'abord la base "
                         "(--importer-base FICHIER).")
            if ch08_bloque(u.get("USERID")):
                sys.exit("Compte bloqué par le réglage du conteneur : aucune ouverture de session possible.")
            if not ch08_actif(u) and not a.administrateur:
                sys.exit("Ce compte est désactivé : activez-le d'abord (Gestion des utilisateurs), ou ajoutez --administrateur pour le réactiver "
                         "comme administrateur.")
            lire = getpass.getpass if sys.stdin.isatty() else (lambda p: (sys.stdin.readline() or "").rstrip("\r\n"))
            p1, p2 = lire("Nouveau mot de passe : "), lire("Confirmation : ")
            e = ch08_mdp_refus(p1, p2, u)
            if e:
                sys.exit(CH08_MSG[e])
            ch08_set_pw(c, u["ID"], p1, u["USERID"])
            n = ch08_revoke(c, u["ID"], "mdp")
            if a.administrateur and not ch08_actif(u):   # plus aucun administrateur ne pouvait entrer : seule porte de secours
                commit(c, [{"t": "appuser", "id": u["ID"], "val": dict(u, ISENABLED=1)}], "ligne de commande", check=False)
            if a.administrateur and ch08_profil(c, u) not in ("admin", "concepteur"):
                k = "user:%s" % u["ID"]
                commit(c, [{"t": "sgacces", "id": k, "val": {"ID": k, "APPUSER_ID": u["ID"], "PROFIL": "admin"}}], "ligne de commande", check=False)
            journal(None, "mot_de_passe_ligne_de_commande", u["USERID"], "administrateur" if a.administrateur else "")
            print("Mot de passe enregistré pour le compte %s (%s)%s ; %d session(s) fermée(s)." % (
                u["ID"], u["USERID"], " ; profil administrateur" if a.administrateur else "", n))
    finally:
        c.close()
# ── fin CH-08 ──


def js(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


class NombreRefuse(ValueError):
    """nombre qui n'existe pas en JSON (400)"""


def _nombre_refuse(x):
    raise NombreRefuse("nombre refusé (« %s ») : rien n'est enregistré" % x[:40])


def _nombre_reel(x):
    v = float(x)
    return v if v not in (float("inf"), float("-inf")) else _nombre_refuse(x)


def lire_json(txt):
    """JSON reçu d'un poste ou d'un fichier importé. Python accepte NaN et Infinity (et lit 1e999 comme l'infini), pas les navigateurs : une seule
    valeur de ce genre dans la base empêcherait les postes qui la reçoivent de s'ouvrir. NombreRefuse (ValueError)."""
    return json.loads(txt, parse_constant=_nombre_refuse, parse_float=_nombre_reel)


def refuser_nombres(txt):
    """même contrôle pour une donnée Facturation (texte, JSON ou non)"""
    try:
        lire_json(txt)
    except NombreRefuse:
        raise
    except ValueError:
        pass   # texte simple : gardé tel quel


def db():
    c = sqlite3.connect(DB_PATH, timeout=30)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=NORMAL")
    return c


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS rec(t TEXT NOT NULL, id TEXT NOT NULL, val TEXT, seq INTEGER NOT NULL,
                                   who TEXT, ts TEXT, PRIMARY KEY(t, id));
    CREATE INDEX IF NOT EXISTS rec_seq ON rec(seq);
    CREATE TABLE IF NOT EXISTS meta(name TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE IF NOT EXISTS lock(t TEXT, id TEXT, who TEXT, ts REAL, PRIMARY KEY(t, id));
    CREATE TABLE IF NOT EXISTS auth_pw(appuser_id TEXT PRIMARY KEY, hash TEXT NOT NULL, changed TEXT);
    CREATE TABLE IF NOT EXISTS auth_session(token_hash TEXT PRIMARY KEY, appuser_id TEXT NOT NULL, userid TEXT,
        ip TEXT, ua TEXT, created REAL, last REAL, remember INTEGER, revoked TEXT);
    CREATE TABLE IF NOT EXISTS auth_fail(userid TEXT, ts REAL);
    CREATE TABLE IF NOT EXISTS auth_code(appuser_id TEXT PRIMARY KEY, userid TEXT, hash TEXT NOT NULL, cree REAL, expire REAL, par TEXT);
    CREATE TABLE IF NOT EXISTS auth_connu(appuser_id TEXT, ip TEXT, ts REAL, PRIMARY KEY(appuser_id, ip));
    CREATE TABLE IF NOT EXISTS journal(ts REAL, ip TEXT, evt TEXT, compte TEXT, detail TEXT);
    CREATE INDEX IF NOT EXISTS journal_ts ON journal(ts);
    CREATE TABLE IF NOT EXISTS depot_auteur(sha TEXT, appuser_id TEXT, ts REAL, PRIMARY KEY(sha, appuser_id));
    CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT, ver INTEGER NOT NULL, who TEXT, ts TEXT);
    CREATE INDEX IF NOT EXISTS kv_ver ON kv(ver);
    CREATE TABLE IF NOT EXISTS perimetre(appuser_id TEXT, seq INTEGER, kv INTEGER NOT NULL, projets TEXT NOT NULL, PRIMARY KEY(appuser_id, seq));
    CREATE TABLE IF NOT EXISTS rattachement(t TEXT, id TEXT, seq INTEGER, etat TEXT NOT NULL, PRIMARY KEY(t, id, seq));
    CREATE INDEX IF NOT EXISTS rattachement_seq ON rattachement(seq);
    """)
    c.execute("INSERT OR IGNORE INTO meta VALUES('seq','0')")
    cols = lambda tb: {r[1] for r in c.execute("PRAGMA table_info(%s)" % tb)}
    if "ip" not in cols("auth_fail"):                      # échecs comptés aussi par adresse
        c.execute("ALTER TABLE auth_fail ADD COLUMN ip TEXT")
    if "connu" not in cols("auth_fail"):
        c.execute("ALTER TABLE auth_fail ADD COLUMN connu INTEGER")
    c.execute("CREATE INDEX IF NOT EXISTS auth_fail_u ON auth_fail(userid, ts)")
    c.execute("CREATE INDEX IF NOT EXISTS auth_fail_ip ON auth_fail(ip, ts)")
    if "userid" not in cols("auth_pw"):                    # empreinte liée au nom d'utilisateur (un compte renuméroté ne l'hérite pas)
        c.execute("ALTER TABLE auth_pw ADD COLUMN userid TEXT")
    comptes = {}
    for i, v in c.execute("SELECT id, val FROM rec WHERE t='appuser' AND val IS NOT NULL"):
        try:
            comptes[str(i)] = json.loads(v).get("USERID")
        except (ValueError, AttributeError):
            pass
    for (a,) in c.execute("SELECT appuser_id FROM auth_pw WHERE userid IS NULL").fetchall():
        if comptes.get(str(a)):
            c.execute("UPDATE auth_pw SET userid=? WHERE appuser_id=?", (comptes[str(a)], a))
        else:
            c.execute("DELETE FROM auth_pw WHERE appuser_id=?", (a,))
    c.execute("DELETE FROM meta WHERE name='auth_first_free'")   # première connexion libre : supprimée (code d'activation)
    if MODE_BUREAU:
        c.execute("INSERT INTO meta VALUES('auth_enabled','1') ON CONFLICT(name) DO UPDATE SET value='1'")
    c.commit()
    return c


def cur_seq(c):
    return int(c.execute("SELECT value FROM meta WHERE name='seq'").fetchone()[0])


class Conflict(Exception):
    def __init__(self, items):
        self.items = items


# seconde barrière (R5) : un identifiant ne porte jamais de code de page ; dans ces collections il contient un nom de fichier ou de modèle (guillemets
# permis par macOS) : seuls les caractères de commande y sont refusés
ID_NOMS = {"depotfichier", "image", "arriereplan", "modele", "modeledocument", "modelegroupe"}
ID_CODE, ID_COMMANDE = re.compile(r'[<>"`\x00-\x1f\x7f]'), re.compile(r"[\x00-\x1f\x7f]")


def id_refuse(t, i):
    """identifiant i de la collection t refusé (caractères interdits)"""
    return bool((ID_COMMANDE if t in ID_NOMS else ID_CODE).search(str(i)))


IDS_INVALIDES = {"undefined", "null", "nan", "none", "[object object]", "infinity", "-infinity", "inf", "-inf"}


def commit(c, ops, who, check=True, completer=None):
    """ops = [{t, id, val (objet ou null=supprimé), bseq (séquence lue par le poste, 0 = création)}]. ValueError (400) si une
    opération est mal formée (collection [a-z0-9_]{1,64}, identifiant texte ou entier de 1 à 1024 caractères, jamais « undefined »,
    « null », « NaN » : identifiant manquant côté page, qui ferait écrire plusieurs fiches dans une seule ; champ « ID » de la fiche, s'il y est,
    différent de l'identifiant) : rien n'est écrit.
    completer(ops) : appelé sous le verrou d'écriture, juste avant l'écriture (champs personnels cachés au profil : sg_completer).
    SgRefus (403) si l'écriture retirait le dernier administrateur capable de se connecter (compte désactivé, renommé, supprimé, profil ou
    fonctions retirés) : rien n'est écrit."""
    for op in ops:
        if not isinstance(op, dict) or not re.fullmatch(r"[a-z0-9_]{1,64}", str(op.get("t") or "")):
            raise ValueError("opération invalide")
        i = op.get("id")
        if isinstance(i, bool) or not isinstance(i, (str, int, float)) or not 0 < len(str(i)) <= 1024 \
                or str(i).strip().lower() in IDS_INVALIDES:
            raise ValueError("opération invalide : identifiant manquant")
        if op.get("val") is not None and id_refuse(op["t"], i):   # la suppression reste possible
            raise ValueError("opération invalide : identifiant refusé (caractères interdits)")
        j = op["val"].get("ID") if isinstance(op.get("val"), dict) else None
        if j is not None and str(j) != str(i):   # la page écrit d'après ce champ : la fiche en remplacerait une autre
            raise ValueError("opération invalide : la fiche porte un autre identifiant que l'enregistrement")
    now = datetime.datetime.now().isoformat(timespec="seconds")
    envoi = None
    if ch08_auth_on(c):   # profils : ce dont dépend la lecture d'une fiche est noté quand une écriture le change (_sg_noter_rattachements)
        SG_IDX.construire(c)
        envoi = SG_IDX.projets_envoi(c, ops)
    with _wlock:
        if check:
            conflicts = []
            for op in ops:
                if "bseq" not in op:
                    continue
                row = c.execute("SELECT val, seq FROM rec WHERE t=? AND id=?", (op["t"], str(op["id"]))).fetchone()
                cur = row[1] if row else 0
                if row and row[0] is None and int(op["bseq"] or 0) == 0:
                    continue   # création sur un enregistrement supprimé : rien n'est écrasé (le poste ne connaît pas l'ancienne séquence)
                if cur > int(op["bseq"] or 0):
                    conflicts.append({"t": op["t"], "id": str(op["id"]), "seq": cur,
                                      "val": json.loads(row[0]) if row and row[0] else None})
            if conflicts:
                raise Conflict(conflicts)
        if completer:
            completer(ops)
        comptes = any(op["t"] in CH08_ADMIN_T or op["t"] == "sgacces" for op in ops) and ch08_auth_on(c) and bool(ch08_administrateurs(c))
        numero = lambda v: v.get("NUMBER") if isinstance(v, dict) else None
        if any(op["t"] == "project" and numero(op.get("val")) != numero(ch08_rec(c, "project", op["id"])) for op in ops):
            _kv_rattache(c, _kv_version(c))   # ses contrats, factures et PV la suivent par son numéro
        seq = cur_seq(c) + 1
        if envoi is not None:
            _sg_noter_rattachements(c, ops, envoi, seq)
        ecrits = []
        for op in ops:
            t, i = op["t"], str(op["id"])
            val = None if op.get("val") is None else js(op["val"])
            c.execute("INSERT INTO rec VALUES(?,?,?,?,?,?) ON CONFLICT(t,id) DO UPDATE SET "
                      "val=excluded.val, seq=excluded.seq, who=excluded.who, ts=excluded.ts",
                      (t, i, val, seq, who, now))
            ecrits.append((t, i, val))
        c.execute("UPDATE meta SET value=? WHERE name='seq'", (str(seq),))
        if comptes and not ch08_administrateurs(c):
            c.rollback()
            _ch08_rc["seq"] = None   # droits lus dans l'écriture annulée : oubliés
            raise SgRefus("C'est le dernier administrateur qui peut se connecter : modification annulée. Donnez d'abord ce profil à un autre compte "
                          "actif, qui a déjà choisi son mot de passe.")
        c.commit()
        SG_IDX.maj(c, ecrits, seq)   # profils d'accès : rattachement des enregistrements écrits
        return seq


SG_RETIRE = object()   # réponse d'un filtre de dump_json : enregistrement que ce poste a reçu et ne doit plus voir


def dump_json(c, since=None, tables=None, exclude=None, garder=None, plus=(), seq_max=None, vides=()):
    """{"seq":n,"tables":{t:{id:{"s":seq,"v":{…}|null}}}} — valeurs insérées telles quelles (déjà du JSON).
    tables = seulement celles-ci ; exclude = toutes sauf celles-ci (catalogues lourds chargés à la demande) ;
    garder(t, id, val) = filtre du profil d'accès (sg_filtre_dump) : False = omis, True = tel quel, texte = valeur réduite (champs
    personnels retirés), SG_RETIRE = à retirer du poste ; pour une suppression (val None) : transmise seulement si le profil voyait l'enregistrement ;
    plus = [(t, id, valeur déjà filtrée ou None, seq)] servis en plus (sg_entrees) ; seq_max = version du profil employé pour filtrer (contexte) :
    ce qui a été écrit après est relu au relevé suivant ; vides = collections annoncées même sans enregistrement servi (la page ne suit que celles
    de son premier chargement : sans cela, la première affaire attribuée à une personne qui n'en a aucune n'apparaîtrait pas)."""
    seq = cur_seq(c) if seq_max is None else min(cur_seq(c), seq_max)
    q, args = "SELECT t, id, val, seq FROM rec WHERE ", []
    if since is None:
        q += "val IS NOT NULL"
    else:
        q += "seq>?"; args.append(since)
    if tables:
        q += " AND t IN (%s)" % ",".join("?" * len(tables)); args += tables
    if exclude:
        q += " AND t NOT IN (%s)" % ",".join("?" * len(exclude)); args += exclude
    q += " ORDER BY t"
    out, cur, first, restent = [], None, True, {t for t in vides if (not tables or t in tables) and t not in (exclude or ())}
    lignes = ((t, i, val, s, garder is not None) for t, i, val, s in c.execute(q, args))
    if plus:
        lignes = sorted(list(lignes) + [x + (False,) for x in plus], key=lambda x: x[0])
    for t, i, val, s, filtrer in lignes:
        if filtrer:
            g = garder(t, i, val)
            if g is False or g is None:
                continue
            if isinstance(g, str):
                val = g
            elif g is SG_RETIRE:
                val = None
        if t != cur:
            out.append(("}," if cur is not None else "") + js(t) + ":{")
            cur, first = t, True
            restent.discard(t)
        out.append(("" if first else ",") + js(i) + ":" + ('{"s":%d,"v":%s}' % (s, val) if val is not None else '{"s":%d,"v":null}' % s))
        first = False
    if cur is not None:
        out.append("}" + ("," if restent else ""))
    out.append(",".join(js(t) + ":{}" for t in sorted(restent)))
    return '{"seq":%d,"tables":{%s}}' % (seq, "".join(out))


IDS_MAX = 100000   # copie d'un catalogue de projet : plus de 10 000 positions d'un coup ; borne contre un compteur épuisé exprès


def new_ids(c, t, n):
    """Identifiants entiers uniques, réservés côté serveur pour tous les postes. Collection [a-z0-9_]{1,64}, 1 à IDS_MAX à la fois ;
    le compteur ne recule jamais (au moins le plus grand identifiant numérique de la collection + 1). ValueError = 400."""
    if not re.fullmatch(r"[a-z0-9_]{1,64}", t or ""):
        raise ValueError("collection invalide")
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= IDS_MAX:
        raise ValueError("nombre d'identifiants invalide (1 à %d)" % IDS_MAX)
    with _wlock:
        name = "next_id:" + t
        row = c.execute("SELECT value FROM meta WHERE name=?", (name,)).fetchone()
        stocke = int(row[0]) if row and re.fullmatch(r"\d{1,18}", str(row[0])) else 0
        mx = c.execute("SELECT MAX(CAST(id AS INTEGER)) FROM rec WHERE t=? AND id GLOB '[0-9]*' AND id NOT GLOB '*[^0-9]*'"
                       " AND length(id)<=15", (t,)).fetchone()[0] or 0
        nxt = max(stocke, int(mx) + 1, 1)
        if nxt + n > 2 ** 53 - 1:
            raise ValueError("compteur d'identifiants épuisé")
        c.execute("INSERT INTO meta VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (name, str(nxt + n)))
        c.commit()
    return list(range(nxt, nxt + n))


# ─────────── Reprise des données Deltaproject (sortie de outils_deltaproject/extraire.sh) ───────────
def parse_schema(path):
    types, cur = {}, None
    for line in open(path, encoding="utf-8"):
        m = re.match(r"== APP\.(\w+) ", line)
        if m:
            cur = m.group(1); types[cur] = {}; continue
        m = re.match(r"   (\w+) (\w+)\(", line)
        if m and cur:
            types[cur][m.group(1)] = m.group(2)
    return types


def conv(v, ty):
    if v == "" or v is None:
        return None
    if ty in ("INTEGER", "SMALLINT", "BIGINT"):
        return int(v)
    if ty in ("DOUBLE", "DECIMAL", "REAL", "FLOAT", "NUMERIC"):
        return float(v)
    if v.startswith("<blob "):
        return None
    return v


def collections_extraction(folder, schema):
    """Collections qu'alimente une extraction Deltaproject (18.10.2026) : tables de schema.txt en minuscules (vides et SKIP_TABLES
    comprises), tables des CSV et collections des documents convertis (documents/*.json, lus ici une première fois : un fichier
    illisible arrête la reprise AVANT toute écriture). La reprise ne remplace que ces collections ; les autres sont propres à
    DeltaSub / SUBGestion (sgapport, sgcontrattravail, sgcoutrevient, sgbouclement, sgacces, sganalyse, sg_meta…) et restent telles
    quelles, comme PROTECTED : enregistrements et compteurs next_id."""
    out = {t.lower() for t in schema}
    out |= {os.path.basename(p)[4:-4].lower() for p in glob.glob(os.path.join(folder, "tables", "APP.*.csv"))}
    for path in glob.glob(os.path.join(folder, "documents", "*.json")):
        if path.endswith(".rapport.json"):
            continue
        with open(path, encoding="utf-8") as f:
            out |= {k for k, v in json.load(f).items() if re.fullmatch(r"[a-z0-9_]+", k) and isinstance(v, dict)}
    return out


def import_deltaproject(c, folder, force=False):
    schema = parse_schema(os.path.join(folder, "schema.txt"))
    have = c.execute("SELECT COUNT(*) FROM rec").fetchone()[0]
    if have and not force:
        sys.exit("La base DeltaSub contient déjà des données — ajoutez --force pour les REMPLACER par cette extraction.")
    alim = sorted(collections_extraction(folder, schema))   # seules collections remplacées ; les autres (propres à l'app) sont gardées
    with _wlock:   # anciennes lignes → « supprimées » (et non effacées) : les postes ouverts le voient via /api/changes
        seq = cur_seq(c) + 1
        prot = sorted(PROTECTED)
        # eCCC lot 0 : kept2 calculé AVANT l'UPDATE, qui remplace « who » par IMPORT_WHO
        pie = sorted(PROTECTED_IF_EDITED | CH08_PIT)   # CH-08 : utilisateurs, droits, réglages touchés dans DeltaSub
        kept2 = _batiment_edites(c)
        c.execute("UPDATE rec SET val=NULL, seq=?, who='import Deltaproject' WHERE val IS NOT NULL AND t IN (%s) AND t NOT IN (%s)"
                  " AND NOT (t IN (%s) AND COALESCE(who,'')<>?)" % (",".join("?" * len(alim)), ",".join("?" * len(prot)), ",".join("?" * len(pie))),
                  (seq, *alim, *prot, *pie, IMPORT_WHO))
        c.execute("UPDATE meta SET value=? WHERE name='seq'", (str(seq),))
        raz = [t for t in alim if t not in PROTECTED]   # compteurs recalculés par new_ids ; ceux des collections propres à l'app restent
        c.execute("DELETE FROM meta WHERE name IN (%s)" % ",".join("?" * len(raz)), tuple("next_id:" + t for t in raz)); c.commit()
    kept = {(t, i) for t, i in c.execute("SELECT t, id FROM rec WHERE val IS NOT NULL AND (t IN (%s) OR t NOT IN (%s))"
                                         % (",".join("?" * len(prot)), ",".join("?" * len(alim))), (*prot, *alim))}
    kept |= set(kept2)   # eCCC lot 0 : documents Bâtiment modifiés dans DeltaSub, ni l'en-tête CSV ni le contenu converti ne les remplacent
    kept |= _ch08_touched(c)   # CH-08 : vivants ou supprimés, dernier auteur ≠ import
    conflits = []        # eCCC lot 0 : (t, id, affaire DeltaSub, affaire Deltaproject) — même identifiant, autre document
    total, ntab = 0, 0
    for path in sorted(glob.glob(os.path.join(folder, "tables", "APP.*.csv"))):
        table = os.path.basename(path)[4:-4]
        if table in SKIP_TABLES:
            continue
        if table.lower() in PROTECTED_IF_EDITED:   # eCCC lot 0 : enregistrements pendant la reprise (postes ouverts)
            kept2.update(_batiment_edites(c)); kept |= set(kept2)
        types, skip = schema.get(table, {}), SKIP_COLUMNS.get(table, set())
        ops = []
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f, delimiter=";"):
                rec = {k: conv(v, types.get(k, "VARCHAR")) for k, v in row.items() if k not in skip}
                rid = rec.get("ID")
                if rid is None:   # tables de liaison sans ID : clé composée
                    rid = "-".join(str(rec[k]) for k in sorted(rec) if k.endswith("_ID"))
                if (table.lower(), str(rid)) in kept:   # déjà saisi / modifié dans DeltaSub : conservé
                    _ch08_warn(table.lower(), str(rid), rec, c)   # CH-08 : collision d'identifiant
                    if (table.lower(), str(rid)) in kept2 and _projet(kept2[(table.lower(), str(rid))]) not in (None, rec.get("PROJECT_ID")):
                        conflits.append((table.lower(), str(rid), _projet(kept2[(table.lower(), str(rid))]), rec.get("PROJECT_ID")))
                    m3 = (table.lower(), str(rid)) in kept2 and _autre_ref(table.lower(), kept2[(table.lower(), str(rid))], rec)   # eCCC lot 3
                    if m3:
                        print("⚠ %s %s NON repris : l'identifiant est déjà pris dans DeltaSub par une autre valeur référentielle (%s)." % (table.lower(), rid, m3))
                    continue
                ops.append({"t": table.lower(), "id": str(rid), "val": rec})
        commit(c, ops, "import Deltaproject", check=False)
        total += len(ops); ntab += 1
    # Documents Bâtiment convertis (devis, contrôles des coûts, planifications) :
    # <dossier>/documents/*.json = {"<collection>": {"<id>": {...}}} (outils_deltaproject/convertir_*.py)
    for path in sorted(glob.glob(os.path.join(folder, "documents", "*.json"))):
        if path.endswith(".rapport.json"):
            continue
        data = json.load(open(path, encoding="utf-8"))
        for coll, items in data.items():
            if not re.fullmatch(r"[a-z0-9_]+", coll) or not isinstance(items, dict):
                continue
            if coll in PROTECTED_IF_EDITED:   # eCCC lot 0 : enregistrements pendant la reprise (postes ouverts)
                kept2.update(_batiment_edites(c)); kept |= set(kept2)
                conflits += [(coll, str(k), _projet(kept2[(coll, str(k))]), _projet(v)) for k, v in items.items()
                             if (coll, str(k)) in kept2 and _projet(kept2[(coll, str(k))]) not in (None, _projet(v))]
            ops = [{"t": coll, "id": str(k), "val": v} for k, v in items.items() if (coll, str(k)) not in kept]
            commit(c, ops, "import Deltaproject", check=False)
            total += len(ops); ntab += 1
    propres = c.execute("SELECT t, COUNT(*) FROM rec WHERE val IS NOT NULL AND t NOT IN (%s) GROUP BY t ORDER BY t"
                        % ",".join("?" * len(alim)), alim).fetchall()   # collections propres à l'app, gardées (18.10.2026)
    with _wlock:
        c.execute("INSERT INTO meta VALUES('import_deltaproject',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value",
                  (js({"dossier": folder, "le": datetime.datetime.now().isoformat(timespec="seconds"), "tables": ntab, "lignes": total,
                       "conserves": len(kept2), "conservesListe": sorted("%s %s" % x for x in kept2),
                       "conflits": ["%s %s" % x[:2] for x in conflits], "propres": dict(propres)}),))
        c.commit()
    print("Reprise Deltaproject : %d tables, %d enregistrements." % (ntab, total))
    if propres:
        print("Collections propres à DeltaSub / SUBGestion (absentes de l'extraction), gardées telles quelles : %s"
              % ", ".join("%s %d" % x for x in propres))
    if kept2:   # eCCC lot 0
        print("Documents Bâtiment modifiés ou créés dans DeltaSub, conservés tels quels (%d en-têtes ou contenus) : %s%s"
              % (len(kept2), ", ".join("%s %s" % x for x in sorted(kept2)[:20]), "…" if len(kept2) > 20 else ""))
        print("  (pour reprendre un document depuis Deltaproject malgré tout : DELTASUB_REPRENDRE=\"costplanning:<ID> …\")")
    for t, i, a, b in conflits:
        print("⚠ %s %s NON repris : l'identifiant est déjà pris dans DeltaSub par un document de l'affaire %s "
              "(Deltaproject : affaire %s)." % (t, i, a, b))


# ─────────── Sauvegardes ───────────
def fermer_fichiers():
    """Base, copies et fichiers joints lisibles par le seul compte du serveur : masque des fichiers à venir, puis droits de ceux qu'une
    version d'avant avait créés lisibles par tous (les fichiers joints : par leur dossier)."""
    os.umask(0o077)
    vus = [(DB_PATH + x, 0o600) for x in ("", "-wal", "-shm")] + [(CH03_FICHIERS, 0o700), (CH03_SAUV, 0o700)]
    try:
        vus += [(os.path.join(BACKUP_DIR, x), 0o600) for x in os.listdir(BACKUP_DIR) if x.endswith(".sqlite")]
    except OSError:   # pas encore de dossier de sauvegardes
        pass
    for f, droits in vus:
        try:
            if f and os.path.exists(f):
                os.chmod(f, droits)
        except OSError as e:   # fichier d'un autre compte (chown du mode d'emploi pas fait) : signalé, le serveur démarre quand même
            print("Droits inchangés : %s (%s)" % (os.path.basename(f), e.strerror), file=sys.stderr)
SAUV_ERREUR = {"v": None}   # dernière copie horaire impossible : {"le", "quoi"} ; None dès qu'une copie réussit (ou que rien n'a changé)


def sauvegardes_etat():
    """GET /api/sauvegardes (administrateur) : {derniere: {nom, le} | None (dernière copie horaire présente), erreur: {le, quoi} | None}."""
    try:
        noms = [x for x in os.listdir(BACKUP_DIR) if x.startswith(("subgestion_", "deltasub_")) and x.endswith(".sqlite")]
    except OSError:
        noms = []
    nom = max(noms, key=lambda x: x.split("_", 1)[1]) if noms else None
    le = datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(BACKUP_DIR, nom))).isoformat(timespec="seconds") if nom else None
    return {"ok": True, "derniere": {"nom": nom, "le": le} if nom else None, "erreur": SAUV_ERREUR["v"]}


def backup_loop():
    last = None
    while True:
        try:
            c = db()
            seq = (cur_seq(c), ch08_meta(c, "kvseq", "0"))   # base de gestion ; données de Facturation (contrats, factures, PV)
            if seq != last:
                os.makedirs(BACKUP_DIR, exist_ok=True)
                nom = "subgestion_%s.sqlite" if MODE_BUREAU else "deltasub_%s.sqlite"   # Mac : nom lu par les outils de reprise
                dst = sqlite3.connect(os.path.join(BACKUP_DIR, nom % datetime.datetime.now().strftime("%Y%m%d_%H%M")))
                c.backup(dst); dst.close()
                olds = sorted((x for x in os.listdir(BACKUP_DIR) if x.startswith(("subgestion_", "deltasub_")) and x.endswith(".sqlite")),
                              key=lambda x: x.split("_", 1)[1])   # par date : copies d'avant et d'après le changement de nom
                for x in olds[:-48]:
                    os.remove(os.path.join(BACKUP_DIR, x))
                ch03_sauvegarde()   # CH-03 : copie incrémentale des fichiers du dépôt (n'échoue jamais)
                last = seq
            SAUV_ERREUR["v"] = None
            ch08_purge(c)   # sessions, échecs, codes d'activation et adresses connues échus
            c.close()
        except Exception as e:
            SAUV_ERREUR["v"] = {"le": datetime.datetime.now().isoformat(timespec="seconds"), "quoi": str(e)[:200]}
            print("Sauvegarde impossible :", e, file=sys.stderr)
        time.sleep(3600)


# ── CH-10 lot 2 ── Fichier ▸ Importer les modèles … : POST /api/modeles/zip (base d'essai du Mac seulement).
# Corps = octets d'une archive .zip d'anciens modèles DESIGN (<catégorie>/<groupe>/<type>/<nom…>/<langue>/<page>.xml) ; chaque page est lue
# par outils_deltaproject/convertir_modeles.page (même normalisation que la reprise). AUCUNE écriture en base : la page fusionne (jamais
# d'écrasement) et enregistre en un seul DS.commit. Réponse {"pages":[{categorie,groupe,type,nom,ft,langue,page,val}],"ignores":n,"erreurs":n}
# (ft = 4e segment du chemin : nom du formulaire créé).
CH10_CATEGORIES = {"addressTemplates", "expensesTemplates", "labelTemplates", "managementTemplates",
                   "projectTemplates", "staffTemplates", "timeTemplates"}
CH10_ZIP_MAX = 50 * 1024 * 1024


def ch10_modeles_zip(h):
    import io, zipfile
    if MODE_BUREAU:
        h._send(404, js({"ok": False, "error": "Import des anciens modèles : non disponible sur la base du bureau."}))
        return _ch03_vider(h)
    if getattr(h, "ch08_user", None) is None and not ch08_local(h):
        return h._send(403, js({"ok": False, "error": "droits"}))
    try:
        n = int(h.headers.get("Content-Length") or 0)
    except ValueError:
        n = 0
    if n > CH10_ZIP_MAX:
        reste = min(n, 64 * 1024 * 1024)      # corps lu et jeté avant la réponse : sinon le navigateur reçoit une coupure, pas le 413
        while reste > 0:
            b = h.rfile.read(min(reste, 1 << 20))
            if not b:
                break
            reste -= len(b)
        return h._send(413, js({"ok": False, "error": "archive trop volumineuse (50 Mo au plus)"}))
    data = h.rfile.read(n)
    outils = os.path.join(HERE, "outils_deltaproject")
    if outils not in sys.path:
        sys.path.insert(0, outils)
    try:
        import convertir_modeles as cm
    except ImportError:
        return h._send(500, js({"ok": False, "error": "convertisseur des modèles introuvable sur ce serveur"}))
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, ValueError):
        return h._send(400, js({"ok": False, "error": "archive .zip illisible"}))
    pages, ign, err = [], 0, 0
    for zi in z.infolist():
        if zi.is_dir():
            continue
        nom = zi.filename
        if not zi.flag_bits & 0x800:          # noms UTF-8 sans l'indicateur (Finder, ditto, zip) : lus en UTF-8
            try:
                nom = nom.encode("cp437").decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                pass
        p = nom.split("/")
        # catégorie des 7 familles, dossier de langue connu, page .xml ; nom = segments entre le type et la langue (règle du convertisseur)
        if len(p) < 5 or p[0] not in CH10_CATEGORIES or p[-2] not in cm.LANGUES or not p[-1].endswith(".xml") or not all(p[1:3]) or len(p[-1]) <= 4:
            ign += 1          # arrière-plans, images, .DS_Store, __MACOSX, dossier racine « Templates/ » : rien ne les lirait (E10)
            continue
        try:
            with z.open(zi) as f:
                pg = cm.page(f)
        except Exception as e:           # page illisible : comptée, pas bloquante
            pg = None
            print("  ! modèle illisible %s : %s" % (nom, e), file=sys.stderr)
        if not pg:
            err += 1
            continue
        pages.append({"categorie": p[0], "groupe": p[1], "type": p[2], "nom": "/".join(p[3:-2]), "ft": p[3],
                      "langue": cm.LANGUES[p[-2]], "page": p[-1][:-4], "val": pg})
    return h._send(200, js({"ok": True, "pages": pages, "ignores": ign, "erreurs": err}))
# ── fin CH-10 lot 2 ──


# ── CH-03 ── Dépôt de fichiers, génération et outils PDF ─────────────────────────────────────────
# Contenus rangés par empreinte dans dirname(DB_PATH)/fichiers/objets/<2>/<sha256> (écriture atomique, déduplication) ; tmp/ =
# fichiers de travail et aperçus, purgé après 24 h. L'arborescence visible est la collection « depotfichier », écrite par les
# postes (DS.commit) et protégée au ré-import. PDF : Chrome déjà installé, sans fenêtre ; fusion et superposition : PDFKit et
# Quartz de macOS (osascript -l JavaScript). Réseau local seulement (lan_ok) ; session : contrôlée en tête de do_GET et de do_POST
# (H._avant), donc avant ces routes ; ce bloc ne l'appelle pas lui-même.
import hashlib, pathlib, plistlib, secrets, shutil, signal, subprocess, unicodedata
import html as _ch03_html
from urllib.parse import quote as _ch03_quote

CH03_FICHIERS = os.path.join(os.path.dirname(DB_PATH), "fichiers")
CH03_OBJETS = os.path.join(CH03_FICHIERS, "objets")
CH03_TMP = os.path.join(CH03_FICHIERS, "tmp")
# copie incrémentale des contenus : au bureau à côté des copies horaires de la base ; base d'essai (DELTASUB_DB) : à côté
# de la base, jamais dans la sauvegarde du bureau (BACKUP_DIR dérive du dossier du script, pas de la base)
CH03_SAUV = (os.path.join(BACKUP_DIR, "fichiers") if os.environ.get("DELTASUB_SAUVEGARDES") or not os.environ.get("DELTASUB_DB")
             else os.path.join(os.path.dirname(DB_PATH), "Sauvegarde DeltaSub", "fichiers"))   # NAS : dans le dossier de sauvegardes
CH03_MAX = 25 << 20          # 25 Mo par fichier
CH03_HTML_MAX = 16 << 20     # 16 Mo de HTML pour /api/pdf
CH03_LIBRE = 2 << 30         # 2 Go libres au minimum sur le disque du dépôt
CH03_VIDANGE = 64 << 20      # corps refusé : lu et jeté jusqu'à 64 Mo, pour que le poste reçoive la réponse
CH03_ATTENTE = 60            # secondes : attente de Chrome (un seul à la fois) puis 503, et délai de génération puis 504
CH03_POST = {"/api/file", "/api/pdf", "/api/file/fusion", "/api/file/superposer"}
_CH03_PK = lambda b: b.startswith(b"PK\x03\x04")
# extension → (type MIME, affiché dans le navigateur, contrôle de la signature ou None) ; EC-2 lot 4 pourra allonger la liste
CH03_TYPES = {
    "pdf": ("application/pdf", True, lambda b: b"%PDF-" in b[:1024]),
    "png": ("image/png", True, lambda b: b.startswith(b"\x89PNG")),
    "jpg": ("image/jpeg", True, lambda b: b.startswith(b"\xff\xd8\xff")),
    "jpeg": ("image/jpeg", True, lambda b: b.startswith(b"\xff\xd8\xff")),
    "gif": ("image/gif", True, lambda b: b.startswith(b"GIF8")),
    "dpdoc": ("application/zip", False, _CH03_PK),
    "zip": ("application/zip", False, _CH03_PK),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", False, _CH03_PK),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", False, _CH03_PK),
    "csv": ("text/csv", False, None),
    "txt": ("text/plain", False, None),
    "doc": ("application/msword", False, None),
    "xls": ("application/vnd.ms-excel", False, None),
}
CH03_MSG = {   # messages des routes de fichiers
    "sha": "Empreinte invalide.", "absent": "Fichier introuvable dans le dépôt.", "apercu": "Aperçu expiré.",
    "nom": "Nom de fichier invalide.", "gros": "Fichier trop volumineux (25 Mo au plus).", "type": "Type de fichier refusé.",
    "disque": "Espace disque insuffisant sur le Mac Studio.", "vide": "Document vide.",
    "html": "Document trop volumineux (16 Mo au plus).",
    "chrome": "Génération des PDF indisponible : Chrome introuvable sur le Mac Studio.",
    "occupe": "Serveur occupé, réessayez.", "delai": "La génération du PDF a échoué (délai dépassé).",
    "fusion": "Fusion impossible : un des fichiers est illisible ou protégé.", "outils": "Outils PDF de macOS indisponibles.",
    "annexes": "Annexes externes non autorisées sur ce serveur (réglage DELTASUB_ANNEXES).",
    "ref": "Le fichier {0} n'existe pas.",
}
# navigateurs de type Chrome, dans l'ordre (DELTASUB_CHROME d'abord) ; relus à chaque démarrage (Chrome se met à jour seul)
CH03_CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
                "/Applications/Chromium.app/Contents/MacOS/Chromium"]
CH03_OSASCRIPT = "/usr/bin/osascript"
# politique de sécurité du HTML envoyé à Chrome : scripts, réseau, cadres et fichiers locaux coupés ; polices local() permises
CH03_CSP = ('<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
            'img-src data:; style-src \'unsafe-inline\'; font-src data:">')
_CH03_DOCTYPE = re.compile(r"(?i)^\ufeff?(?:[\t\n\f\r ]|<!--(?!-?>)[^>]*?-->)*<!doctype[^>]*>")
_CH03_REFRESH = re.compile(r"""(?is)<meta\b[^>]*http-equiv\s*=\s*["']?\s*refresh[^>]*>""")
_CH03_META = re.compile(r"""(?is)<meta\b(?:[^>"']|"[^"]*"|'[^']*')*>""")
_CH03_REFRESH2 = re.compile(r"""(?is)http-equiv\s*=\s*["']?\s*refresh""")
# toute autre balise <meta> du document devient un <link> inerte : le début d'une balise se reconnaît sans ambiguïté (« <meta »
# suivi d'un blanc, « / » ou « > »), alors que sa fin dépend des guillemets (<meta a=b" http-equiv=&#114;efresh …> échappait
# aux deux expressions ci-dessus et Chrome suivait le refresh : 504 au lieu d'un PDF)
_CH03_METATAG = re.compile(r"(?i)<meta(?=[\t\n\f\r />])")
_ch03_pdflock = threading.Lock()   # un seul Chrome à la fois
_ch03_moteur = {}                   # cache de ch03_chrome()

# Outils PDF de macOS : pages <f…> ; fusion <sortie> <f1> <f2>… ; superposer <sortie> <base> <calque> (page 1 du calque sur la
# dernière page de la base). Superposition : seule la dernière page est redessinée par Quartz (base + calque, même MediaBox), puis
# remise par PDFKit à sa place avec la rotation, la CropBox et les annotations d'origine ; les autres pages restent intactes
# (redessiner toutes les pages perdait /Rotate, liens et annotations).
# Pièges mesurés : CGPDFDocumentGetNumberOfPages rend une chaîne ; la boîte se passe en données (4 doubles
# little-endian en base64) sous la clé « MediaBox ».
CH03_JXA = r"""ObjC.import('Quartz'); ObjC.import('CoreGraphics');
function doc(p){ const d=$.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(p)); if(!d||d.isNil()) throw new Error('illisible'); if(d.isLocked) throw new Error('protégé'); return d; }
function boite(r){ const b=new ArrayBuffer(32), v=new DataView(b); [r.origin.x,r.origin.y,r.size.width,r.size.height].forEach((x,i)=>v.setFloat64(i*8,+x,true));
  const u=new Uint8Array(b), A='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'; let s='';
  for(let i=0;i<u.length;i+=3){ const n=(u[i]<<16)|((u[i+1]||0)<<8)|(u[i+2]||0); s+=A[n>>18&63]+A[n>>12&63]+(i+1<u.length?A[n>>6&63]:'=')+(i+2<u.length?A[n&63]:'='); }
  return $.NSData.alloc.initWithBase64EncodedStringOptions($(s),0); }
function run(argv){ const op=argv[0];
  if(op==='pages') return argv.slice(1).map(p=>{ try{ return String(doc(p).pageCount); }catch(e){ return ''; } }).join('\n');
  if(op==='fusion'){ const out=argv[1], ins=argv.slice(2), R=doc(ins[0]);
    for(let i=1;i<ins.length;i++){ const d=doc(ins[i]); for(let k=0;k<d.pageCount;k++) R.insertPageAtIndex(d.pageAtIndex(k), R.pageCount); }
    if(!R.writeToFile(out)) throw new Error('écriture impossible'); return String(R.pageCount); }
  if(op==='superposer'){ const out=argv[1], base=argv[2], cal=argv[3], R=doc(base); doc(cal);
    const B=$.CGPDFDocumentCreateWithURL($.NSURL.fileURLWithPath(base)), O=$.CGPDFDocumentCreateWithURL($.NSURL.fileURLWithPath(cal));
    const n=+$.CGPDFDocumentGetNumberOfPages(B); if(!(n>0)||+R.pageCount!==n||!(+$.CGPDFDocumentGetNumberOfPages(O)>0)) throw new Error('illisible');
    const der=out+'.der.pdf', pg=$.CGPDFDocumentGetPage(B,n), r=$.CGPDFPageGetBoxRect(pg,$.kCGPDFMediaBox);
    const ctx=$.CGPDFContextCreateWithURL($.NSURL.fileURLWithPath(der), null, null);
    $.CGPDFContextBeginPage(ctx, $.NSDictionary.dictionaryWithObjectForKey(boite(r), $('MediaBox')));
    $.CGContextDrawPDFPage(ctx,pg); $.CGContextDrawPDFPage(ctx,$.CGPDFDocumentGetPage(O,1));
    $.CGPDFContextEndPage(ctx); $.CGPDFContextClose(ctx);
    const L=doc(der), np=L.pageAtIndex(0), vp=R.pageAtIndex(n-1), an=vp.annotations;
    np.rotation=vp.rotation; np.setBoundsForBox(vp.boundsForBox($.kPDFDisplayBoxCropBox), $.kPDFDisplayBoxCropBox);
    for(let i=+an.count-1;i>=0;i--){ const a=an.objectAtIndex(i); vp.removeAnnotation(a); np.addAnnotation(a); }
    R.insertPageAtIndex(np, n); R.removePageAtIndex(n-1);
    const ok=R.writeToFile(out); $.NSFileManager.defaultManager.removeItemAtPathError($(der), null);
    if(!ok) throw new Error('écriture impossible'); return String(R.pageCount); }
  throw new Error('opération inconnue'); }"""


class CH03_Erreur(Exception):
    """Refus d'une route de fichiers : code HTTP et message."""
    def __init__(self, code, msg):
        Exception.__init__(self, msg)
        self.code = code


def _ch03_dossiers():
    os.makedirs(CH03_OBJETS, exist_ok=True)
    os.makedirs(CH03_TMP, exist_ok=True)


def _ch03_objet(sha):
    return os.path.join(CH03_OBJETS, sha[:2], sha)


RE_EMPREINTE = re.compile(r"[0-9a-f]{64}")   # empreinte SHA-256 d'un contenu (dépôt par empreinte), en minuscules


def sha_valide(sha):
    """Empreinte reçue → en minuscules si elle est valable, sinon None (routes qui répondent « absent » plutôt que 400)."""
    sha = (sha or "").lower()
    return sha if RE_EMPREINTE.fullmatch(sha) else None


def _ch03_sha(sha):
    """Empreinte reçue → en minuscules, ou erreur 400 « empreinte » (routes du dépôt)."""
    sha = sha_valide(sha)
    if not sha:
        raise CH03_Erreur(400, CH03_MSG["sha"])
    return sha


def _ch03_existant(sha):
    p = _ch03_objet(_ch03_sha(sha))
    if not os.path.isfile(p):
        raise CH03_Erreur(404, CH03_MSG["absent"])
    return p


def _ch03_libre():
    _ch03_dossiers()
    if shutil.disk_usage(CH03_FICHIERS).free < CH03_LIBRE:
        raise CH03_Erreur(507, CH03_MSG["disque"])


def ch03_nom(nom):
    """Nom de fichier accepté par le serveur → (nom NFC, extension) ; 400 ou 415 sinon."""
    nom = unicodedata.normalize("NFC", nom or "")
    if (not nom or len(nom) > 128 or "/" in nom or "\\" in nom or nom.startswith(".")
            or any(unicodedata.category(ch) == "Cc" for ch in nom)):
        raise CH03_Erreur(400, CH03_MSG["nom"])
    ext = nom.rsplit(".", 1)[1].lower() if "." in nom else ""
    if ext not in CH03_TYPES:
        raise CH03_Erreur(415, CH03_MSG["type"])
    return nom, ext


def _ch03_purger():
    """tmp/ : fichiers et profils de plus de 24 h (aperçus expirés, restes d'un arrêt brutal)."""
    lim = time.time() - 86400
    try:
        noms = os.listdir(CH03_TMP)
    except OSError:
        return
    for n in noms:
        p = os.path.join(CH03_TMP, n)
        try:
            if os.lstat(p).st_mtime < lim:
                if os.path.isdir(p) and not os.path.islink(p):
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    os.remove(p)
        except OSError:
            pass


def _ch03_empreinte(p):
    h, n = hashlib.sha256(), 0
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b); n += len(b)
    return h.hexdigest(), n


def _ch03_ranger(tmp, sha):
    """Fichier de travail → objets/<2>/<sha> : renommage atomique ; contenu déjà présent : rien n'est réécrit."""
    dst = _ch03_objet(sha)
    if os.path.isfile(dst):
        os.remove(tmp)
        return dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    os.replace(tmp, dst)
    return dst


def _ch03_resultat(tmp, pages):
    sha, taille = _ch03_empreinte(tmp)
    _ch03_ranger(tmp, sha)
    return {"sha": sha, "taille": taille, "pages": pages}


def ch03_outils_ok():
    return sys.platform == "darwin" and os.path.isfile(CH03_OSASCRIPT)


def ch03_outil(op, sortie, entrees):
    """CH03_JXA par osascript → texte rendu ; 503 sans osascript, 422 si un fichier est illisible ou protégé."""
    if not ch03_outils_ok():
        raise CH03_Erreur(503, CH03_MSG["outils"])
    args = [CH03_OSASCRIPT, "-l", "JavaScript", "-e", CH03_JXA, op] + ([sortie] if sortie else []) + list(entrees)
    try:
        r = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        raise CH03_Erreur(422, CH03_MSG["fusion"])
    if r.returncode != 0:
        raise CH03_Erreur(422, CH03_MSG["fusion"])
    return r.stdout.decode("utf-8", "replace").strip()


def ch03_pages(p):
    """Nombre de pages d'un PDF (PDFKit), None s'il est illisible ou si les outils manquent."""
    try:
        n = ch03_outil("pages", None, [p])
    except CH03_Erreur:
        return None
    return int(n) if n.isdigit() else None


def _ch03_version(chemin):
    try:   # Info.plist de l'application : rien n'est lancé
        with open(os.path.join(os.path.dirname(os.path.dirname(chemin)), "Info.plist"), "rb") as f:
            v = plistlib.load(f).get("CFBundleShortVersionString")
        if v:
            return str(v)
    except Exception:
        pass
    try:
        r = subprocess.run([chemin, "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=20)
        m = re.search(r"\d+(?:\.\d+)+", r.stdout.decode("utf-8", "replace"))
        return m.group(0) if m else "?"
    except Exception:
        return "?"


def ch03_chrome():
    """(chemin, version) du navigateur de type Chrome de ce Mac, cherché une fois ; (None, None) s'il manque."""
    if "chrome" not in _ch03_moteur:
        chemin = next((p for p in [os.environ.get("DELTASUB_CHROME")] + CH03_CHROMES
                       if p and os.path.isfile(p) and os.access(p, os.X_OK)), None)
        _ch03_moteur.update(chrome=chemin, version=_ch03_version(chemin) if chemin else None)
    return _ch03_moteur["chrome"], _ch03_moteur["version"]


def ch03_info():
    """Ligne d'information au démarrage du serveur."""
    chemin, version = ch03_chrome()
    try:
        _ch03_dossiers()
    except OSError as e:
        return "Fichiers : %s — dossier impossible à créer (%s)" % (CH03_FICHIERS, e)
    return "Fichiers : %s — PDF : %s" % (CH03_FICHIERS, "Chrome " + version if chemin else "impression du navigateur")


def ch03_nettoyer_html(html):
    """Balises <meta http-equiv=refresh> retirées, toute autre <meta> rendue inerte ; politique CSP juste après le doctype de tête
    (après BOM, blancs et commentaires), sinon tout au début — jamais après <head> : un iframe placé avant <head> y échappait."""
    html = _CH03_REFRESH.sub("", html)
    html = _CH03_META.sub(lambda m: "" if _CH03_REFRESH2.search(_ch03_html.unescape(m.group(0))) else m.group(0), html)
    html = _CH03_METATAG.sub("<link", html)   # balises <meta> restantes (charset, viewport…) : inertes ; la politique reste la seule <meta>
    m = _CH03_DOCTYPE.match(html)
    k = m.end() if m else (1 if html.startswith("\ufeff") else 0)
    return html[:k] + CH03_CSP + html[k:]


def _ch03_complet(pdf):
    try:
        with open(pdf, "rb") as f:
            f.seek(0, 2); n = f.tell()
            if n < 16:
                return False
            f.seek(max(0, n - 1024))
            return f.read().rstrip().endswith(b"%%EOF")
    except OSError:
        return False


def _ch03_arreter(p):
    """Chrome ne s'arrête pas seul après l'écriture : SIGTERM à tout son groupe de processus, SIGKILL à ce qui vit encore
    après 3 s ; rend quand le groupe a disparu (au plus 5 s), pour que le profil jetable puisse être effacé."""
    fin = time.time() + 3
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(p.pid, sig)
        except OSError:
            pass
        while time.time() < fin:
            p.poll()
            try:
                os.killpg(p.pid, 0)   # reste-t-il un processus du groupe ?
            except OSError:
                return
            time.sleep(0.05)
        fin = time.time() + 2
    try:
        p.wait(1)
    except subprocess.TimeoutExpired:
        pass


def _ch03_imprimer(html, jeton, chrome, delai=None):
    """HTML (déjà nettoyé) → tmp/<jeton>.pdf par Chrome sans fenêtre, profil jetable ; 504 si rien n'est écrit à temps."""
    src, pdf = os.path.join(CH03_TMP, jeton + ".html"), os.path.join(CH03_TMP, jeton + ".pdf")
    prof, p, ok = os.path.join(CH03_TMP, "chrome-" + jeton), None, False
    with open(src, "w", encoding="utf-8") as f:
        f.write(html)
    try:
        p = subprocess.Popen([chrome, "--headless", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                              "--disable-extensions", "--disable-background-networking", "--disable-sync",
                              "--disable-component-update", "--use-mock-keychain", "--password-store=basic",
                              "--no-pdf-header-footer", "--user-data-dir=" + prof, "--print-to-pdf=" + pdf,
                              pathlib.Path(src).as_uri()],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
        fin = time.time() + (delai or CH03_ATTENTE)
        while time.time() < fin:
            if _ch03_complet(pdf):
                ok = True; break
            if p.poll() is not None:
                ok = _ch03_complet(pdf); break
            time.sleep(0.05)
    except OSError:
        ok = False
    finally:
        if p is not None:
            _ch03_arreter(p)
        for _ in range(10):   # profil jetable : un sous-processus peut encore y écrire en se terminant
            shutil.rmtree(prof, ignore_errors=True)
            if not os.path.exists(prof):
                break
            time.sleep(0.1)
        for x in ((src,) if ok else (src, pdf)):
            try:
                os.remove(x)
            except OSError:
                pass
    if not ok:
        raise CH03_Erreur(504, CH03_MSG["delai"])
    return pdf


def ch03_pdf(html, apercu=False):
    """HTML complet → PDF : {sha, taille, pages} rangé dans objets/, ou {apercu, taille, pages} laissé dans tmp/."""
    if not isinstance(html, str) or not html.strip():
        raise CH03_Erreur(400, CH03_MSG["vide"])
    b = html.encode("utf-8", "replace")   # demi-paire UTF-16 isolée (texte coupé par slice au milieu d'un émoji) : « ? », pas un 500
    if len(b) > CH03_HTML_MAX:
        raise CH03_Erreur(413, CH03_MSG["html"])
    html = b.decode("utf-8")
    chrome, _ = ch03_chrome()
    if not chrome:
        raise CH03_Erreur(503, CH03_MSG["chrome"])
    _ch03_libre(); _ch03_purger()
    if not _ch03_pdflock.acquire(timeout=CH03_ATTENTE):
        raise CH03_Erreur(503, CH03_MSG["occupe"])
    try:
        jeton = secrets.token_hex(16)
        pdf = _ch03_imprimer(ch03_nettoyer_html(html), jeton, chrome)
    finally:
        _ch03_pdflock.release()
    pages = ch03_pages(pdf)
    if apercu:
        return {"apercu": jeton, "taille": os.path.getsize(pdf), "pages": pages}
    return _ch03_resultat(pdf, pages)


def _ch03_assembler(op, chemins):
    """Fusion ou superposition par CH03_JXA → {sha, taille, pages} ; 422 si le résultat manque."""
    _ch03_libre()
    sortie = os.path.join(CH03_TMP, secrets.token_hex(16) + ".pdf")
    try:
        n = ch03_outil(op, sortie, chemins)
        if not _ch03_complet(sortie):
            raise CH03_Erreur(422, CH03_MSG["fusion"])
        return _ch03_resultat(sortie, int(n) if n.isdigit() else ch03_pages(sortie))
    finally:
        for x in (sortie, sortie + ".der.pdf"):   # .der.pdf : dernière page redessinée (superposition), normalement déjà effacée
            if os.path.exists(x):
                os.remove(x)


def ch03_fusion(shas):
    """Pages des PDF dans l'ordre donné (au moins deux empreintes)."""
    if not isinstance(shas, list) or len(shas) < 2 or not all(isinstance(s, str) for s in shas):
        raise CH03_Erreur(400, CH03_MSG["sha"])
    return _ch03_assembler("fusion", [_ch03_existant(s) for s in shas])


def ch03_superposer(base, calque):
    """Page 1 du calque dessinée par-dessus la dernière page de la base (fond du calque transparent : rien n'est masqué)."""
    if not isinstance(base, str) or not isinstance(calque, str):
        raise CH03_Erreur(400, CH03_MSG["sha"])
    return _ch03_assembler("superposer", [_ch03_existant(base), _ch03_existant(calque)])


def ch03_sauvegarde():
    """Copie des contenus absents de CH03_SAUV/objets (contenus immuables) et purge de tmp/ ; n'échoue jamais."""
    try:
        _ch03_purger()
        if not os.path.isdir(CH03_OBJETS):
            return 0
        n = 0
        for d in sorted(os.listdir(CH03_OBJETS)):
            sd = os.path.join(CH03_OBJETS, d)
            if len(d) != 2 or not os.path.isdir(sd):
                continue
            for s in os.listdir(sd):
                dst = os.path.join(CH03_SAUV, "objets", d, s)
                if not RE_EMPREINTE.fullmatch(s) or os.path.exists(dst):
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(sd, s), dst + ".part")
                os.replace(dst + ".part", dst)
                n += 1
        return n
    except Exception as e:
        print("Sauvegarde des fichiers impossible :", e, file=sys.stderr)
        return -1


def _ch03_envoyer(h, chemin, nom, dl, cache):
    """Octets d'un fichier, lus par blocs, jamais compressés ; inline (pdf, images) ou attachment ; nom en filename*=UTF-8''."""
    ext = nom.rsplit(".", 1)[1].lower() if "." in nom else ""
    ctype, inline, _ = CH03_TYPES.get(ext, ("application/octet-stream", False, None))
    try:
        f = open(chemin, "rb")
    except OSError:
        raise CH03_Erreur(404, CH03_MSG["absent"])
    with f:
        h.send_response(200)
        h.send_header("Content-Type", ctype)
        h.send_header("Content-Length", str(os.fstat(f.fileno()).st_size))
        h.send_header("Content-Disposition", "%s; filename*=UTF-8''%s"
                      % ("inline" if inline and not dl else "attachment", _ch03_quote(nom, safe="")))
        h.send_header("Cache-Control", cache)
        h.send_header("X-Content-Type-Options", "nosniff")
        h.end_headers()
        try:
            for b in iter(lambda: f.read(1 << 18), b""):
                h.wfile.write(b)
        except (BrokenPipeError, ConnectionResetError):
            pass


def _ch03_ref(h, ref, dl):
    """R8 : annexe externe en lecture seule, seulement sous la racine DELTASUB_ANNEXES (chemin réel, sans « .. »)."""
    racine = os.environ.get("DELTASUB_ANNEXES")
    if not racine:
        raise CH03_Erreur(403, CH03_MSG["annexes"])
    if (not ref or "\x00" in ref or not os.path.isabs(ref)
            or ".." in ref.replace("\\", "/").split("/")):
        raise CH03_Erreur(403, CH03_MSG["annexes"])
    rr, p = os.path.realpath(racine), os.path.realpath(ref)
    if os.path.commonpath([rr, p]) != rr:
        raise CH03_Erreur(403, CH03_MSG["annexes"])
    if not os.path.isfile(p):
        raise CH03_Erreur(404, CH03_MSG["ref"].format(ref))
    return _ch03_envoyer(h, p, os.path.basename(p), dl, "no-store")


def ch03_seq(i):
    """R9 : {seq, supprime} de l'enregistrement « depotfichier » d'identifiant i, supprimé compris (seq 0 : jamais écrit).
    Le snapshot du démarrage omet les enregistrements supprimés (val IS NOT NULL) : un poste chargé après la suppression d'un
    fichier ne connaît pas sa séquence et recréerait le même nom (ID = <DOSSIER>/<NOM>) avec bseq 0, d'où un 409 parasite."""
    c = db()
    try:
        r = c.execute("SELECT val IS NULL, seq FROM rec WHERE t='depotfichier' AND id=?", (str(i),)).fetchone()
    finally:
        c.close()
    return {"seq": int(r[1]) if r else 0, "supprime": bool(r[0]) if r else False}


def ch03_get(h, u, q):
    """R1 (sha), R2 (apercu), R8 (ref), R9 (version) : GET /api/file ; R4 : GET /api/pdf (moteurs, cache du démarrage)."""
    v = lambda k: (q.get(k) or [None])[0]
    try:
        if u.path == "/api/pdf":
            chrome, version = ch03_chrome()
            return h._send(200, js({"ok": True, "chrome": version if chrome else None, "outils": ch03_outils_ok()}))
        if v("version") is not None:
            return h._send(200, js(dict(ok=True, **ch03_seq(v("version")))))
        dl = v("dl") == "1"
        if v("ref") is not None:
            return _ch03_ref(h, v("ref"), dl)
        if v("apercu") is not None:
            jeton = v("apercu") or ""
            p = os.path.join(CH03_TMP, jeton + ".pdf")
            if not re.fullmatch(r"[0-9a-f]{32}", jeton) or not os.path.isfile(p):
                raise CH03_Erreur(404, CH03_MSG["apercu"])
            return _ch03_envoyer(h, p, ch03_nom(v("nom"))[0], dl, "no-store")
        sha = _ch03_sha(v("sha"))
        nom = ch03_nom(v("nom"))[0]
        return _ch03_envoyer(h, _ch03_existant(sha), nom, dl, "private, max-age=31536000, immutable")
    except CH03_Erreur as e:
        return h._send(e.code, js({"ok": False, "error": str(e)}))


def _ch03_longueur(h):
    try:
        return max(0, int(h.headers.get("Content-Length") or 0))
    except ValueError:
        return 0


def _ch03_lire(h, n):
    b = h.rfile.read(n)
    h._ch03_lu += len(b)
    return b


def _ch03_json(h, maxi, code, msg):
    n = _ch03_longueur(h)
    if n > maxi:
        raise CH03_Erreur(code, msg)
    try:
        d = json.loads(_ch03_lire(h, n).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        d = None
    return d if isinstance(d, dict) else {}


def _ch03_recevoir(h, q):
    """R3 : octets bruts → objets/ (contrôle du nom, de la taille annoncée, de l'espace libre et de la signature)."""
    nom, ext = ch03_nom((q.get("nom") or [None])[0])
    n = _ch03_longueur(h)
    if n > CH03_MAX:
        raise CH03_Erreur(413, CH03_MSG["gros"])   # Content-Length lu avant le corps : rien n'est gardé
    _ch03_libre()
    tmp = os.path.join(CH03_TMP, secrets.token_hex(16) + ".part")
    sha, tete, reste = hashlib.sha256(), b"", n
    try:
        with open(tmp, "wb") as f:
            while reste > 0:
                b = _ch03_lire(h, min(1 << 18, reste))
                if not b:
                    raise CH03_Erreur(400, CH03_MSG["vide"])
                if len(tete) < 1024:
                    tete += b[:1024 - len(tete)]
                sha.update(b); f.write(b); reste -= len(b)
            f.flush(); os.fsync(f.fileno())
        controle = CH03_TYPES[ext][2]
        if controle and not controle(tete):
            raise CH03_Erreur(415, CH03_MSG["type"])
        pages = ch03_pages(tmp) if ext == "pdf" else None
        s = sha.hexdigest()
        _ch03_ranger(tmp, s)
        return {"sha": s, "taille": n, "pages": pages}
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _ch03_vider(h):
    """Corps refusé avant lecture : jeté par blocs (64 Mo au plus) après la réponse, pour que le poste la reçoive."""
    reste = _ch03_longueur(h) - getattr(h, "_ch03_lu", 0)
    if 0 < reste <= CH03_VIDANGE:
        try:
            h.connection.settimeout(10)
            while reste > 0:
                b = h.rfile.read(min(1 << 18, reste))
                if not b:
                    break
                reste -= len(b)
        except OSError:
            pass
    h.close_connection = True


def ch03_post(h, chemin):
    """R3, R5, R6, R7. Hôte, origine, réseau et session ont déjà été contrôlés (H._avant, en tête de do_POST) ; le droit
    « documents : dépôt » l'est aussi pour /api/file."""
    h._ch03_lu = 0
    try:
        if chemin == "/api/file":
            r = _ch03_recevoir(h, parse_qs(urlparse(h.path).query))
        elif chemin == "/api/pdf":
            d = _ch03_json(h, 2 * CH03_HTML_MAX + (1 << 16), 413, CH03_MSG["html"])
            r = ch03_pdf(d.get("html"), bool(d.get("apercu")))
        elif chemin == "/api/file/fusion":
            r = ch03_fusion(_ch03_json(h, 1 << 20, 400, CH03_MSG["sha"]).get("shas"))
        else:
            d = _ch03_json(h, 1 << 20, 400, CH03_MSG["sha"])
            r = ch03_superposer(d.get("base"), d.get("calque"))
        if r.get("sha"):   # l'auteur peut relire ce contenu avant que la fiche du fichier soit enregistrée
            c = db()
            try:
                depot_auteur(c, r["sha"], getattr(h, "ch08_user", None))
            finally:
                c.close()
        h._send(200, js(dict(ok=True, **r)))
    except CH03_Erreur as e:
        h._send(e.code, js({"ok": False, "error": str(e)}))
    except Exception as e:
        print("Erreur %s : %r" % (chemin, e), file=sys.stderr)
        h._send(500, js({"ok": False, "error": "Erreur du serveur."}))
    finally:
        _ch03_vider(h)
# ── fin CH-03 ──


# ─────────── HTTP ───────────
# ─────────── Base du bureau sur le NAS (07.10.2026) : données Facturation partagées, import / export de la base ───────────
KV_KEY = re.compile(r"(sa_|sg3_)[A-Za-z0-9_]{1,80}$")


def kv_since(c, since):
    """{"seq":n,"items":{clé:{"v":texte|null,"ver":n}}} : entrées modifiées après « since » (0 = toutes)."""
    row = c.execute("SELECT value FROM meta WHERE name='kvseq'").fetchone()
    items = {k: {"v": v, "ver": ver} for k, v, ver in c.execute("SELECT k, v, ver FROM kv WHERE ver>?", (since,))}
    return {"seq": int(row[0]) if row else 0, "items": items}


def _kv_version(c):
    """version suivante des données Facturation (sous _wlock, sans commit)"""
    r0 = c.execute("SELECT value FROM meta WHERE name='kvseq'").fetchone()
    ver = (int(r0[0]) if r0 else 0) + 1
    c.execute("INSERT INTO meta VALUES('kvseq',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (str(ver),))
    return ver


def _kv_rattache(c, ver):
    """à cette version, des contrats, factures ou PV ont changé d'affaire sans changer eux-mêmes (sous _wlock, sans commit) : sg_kv_ver"""
    c.execute("INSERT INTO meta VALUES('kvrattache',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (str(ver),))


def _kv_poser(c, k, v, who):
    """entrée écrite avec la version suivante (sous _wlock, sans commit) → version"""
    ver = _kv_version(c)
    if k == "sg3_liens":
        _kv_rattache(c, ver)
    elif k == "sa_contrats":   # une facture suit l'affaire de son contrat : affaire changée, contrat supprimé, contrat arrivé après sa facture
        avant, apres = ({str(o.get("id")): (o.get("affaire"),) for o in L if isinstance(o, dict)} if isinstance(L, list) else {}
                        for L in (_sg_kv_json(c, k, []), _sg_texte_json(v, [])))
        changes = {i for i in set(avant) | set(apres) if avant.get(i) != apres.get(i)}
        factures = _sg_kv_json(c, "sa_factures5", []) if changes else []
        if any(isinstance(o, dict) and str(o.get("contrat_id")) in changes for o in (factures if isinstance(factures, list) else [])):
            _kv_rattache(c, ver)
    c.execute("INSERT INTO kv VALUES(?,?,?,?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v, ver=excluded.ver, who=excluded.who, ts=excluded.ts",
              (k, v, ver, who[:80], datetime.datetime.now().isoformat(timespec="seconds")))
    return ver


def _kv_importer(c, kv, remplacer):
    """Données de Facturation d'un fichier d'export (« kv » : contrats, factures, PV, liens contrat-projet…), sous _wlock, sans commit : rendues
    à une base qui ne les a pas (clé absente ou vide) ; celles du bureau ne sont remplacées que si « remplacer » (demandé expressément).
    → {"reprises": [clés], "gardees": [clés du fichier non reprises]}"""
    out = {"reprises": [], "gardees": []}
    for k, v in sorted((kv if isinstance(kv, dict) else {}).items()):
        if not KV_KEY.match(k) or not isinstance(v, str):
            continue
        r = c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        ici = (r[0] if r else None) or ""
        if ici == v:
            continue
        if remplacer or ici.strip() in ("", "[]", "{}", "null"):
            _kv_poser(c, k, v, "import")
            out["reprises"].append(k)
        else:
            out["gardees"].append(k)
    return out


def kv_put(c, k, v, base, who):
    """Écrit une entrée si personne ne l'a modifiée depuis la version « base » lue par le poste ; sinon, ou sans version lue, Conflict."""
    if not KV_KEY.match(k or ""):
        raise ValueError("clé refusée")
    with _wlock:
        row = c.execute("SELECT v, ver FROM kv WHERE k=?", (k,)).fetchone()
        if row and base != row[1]:
            raise Conflict([{"k": k, "v": row[0], "ver": row[1]}])
        ver = _kv_poser(c, k, v, who)
        c.commit()
        return ver


SAUV_AVANT_GARDE, SAUV_IMPORT_GARDE, SAUV_INTERVALLE = 20, 10, 300   # copies « avant_* » gardées ; « avant_import_* » ; même motif : 5 min


def sauvegarde_avant(c, motif):
    """Copie immédiate de la base « avant_<motif>_<date>.sqlite » dans les sauvegardes (hors rotation horaire) → nom du fichier.
    OSError si l'espace libre ne suffit pas (la base fois deux, plus 256 Mo) ou si la copie échoue. Les plus anciennes copies sont
    retirées : 20 copies « avant_* » et 10 copies « avant_import_* » gardées."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    taille = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    if shutil.disk_usage(BACKUP_DIR).free < 2 * taille + (256 << 20):
        raise OSError("espace disque insuffisant pour la copie de sécurité")
    base = "avant_%s_%s" % (motif, datetime.datetime.now().strftime("%Y%m%d_%H%M%S"))
    nom, k = base + ".sqlite", 1
    while os.path.exists(os.path.join(BACKUP_DIR, nom)):
        k += 1
        nom = "%s_%d.sqlite" % (base, k)
    dst = sqlite3.connect(os.path.join(BACKUP_DIR, nom))
    try:
        c.backup(dst)
    finally:
        dst.close()
    copies = sorted((x for x in os.listdir(BACKUP_DIR) if x.startswith("avant_") and x.endswith(".sqlite")),
                    key=lambda x: os.path.getmtime(os.path.join(BACKUP_DIR, x)))
    imp = [x for x in copies if x.startswith("avant_import_")]
    autres = [x for x in copies if not x.startswith("avant_import_")]
    for x in imp[:-SAUV_IMPORT_GARDE] + autres[:-SAUV_AVANT_GARDE]:
        try:
            os.remove(os.path.join(BACKUP_DIR, x))
        except OSError:
            pass
    return nom


def ch08_administrateurs(c):
    """comptes administrateurs (ou concepteurs) qui peuvent se connecter : actifs, avec un mot de passe"""
    comptes = [dict(u, ID=u.get("ID", i)) for i, u in _sg_lignes(c, "appuser")]
    return [u for u in comptes if ch08_actif(u) and ch08_pw(c, u["ID"], u.get("USERID")) and sg_profil_de(c, u) in ("admin", "concepteur")]


def _plage_reprise(d):
    """(début, fin) des versions que la dernière reprise des données a écrites dans ce fichier (marque sg_meta/import), ou None : sans marque, ou
    marque qui ne vaut plus (elle porte toujours la dernière version de sa plage ; un import d'avant le 11.12.2026 changeait les versions)."""
    m = (d["tables"].get("sg_meta") or {}).get("import") or {}
    try:
        a, b = int(m["v"]["SEQ_DEBUT"]), int(m["v"]["SEQ_FIN"])
        return (a, b) if int(m.get("s") or 0) == b else None
    except (KeyError, TypeError, ValueError):
        return None


def base_import(c, d, remplacer, par=None, facturation=False):
    """Base exportée par DeltaSub / SUBGestion (« deltasub-base ») → base du bureau. Refusé si la base contient déjà des données,
    sauf « remplacer » ; dans ce cas une copie « avant_import_<date>.sqlite » est faite d'abord (import refusé si elle échoue).
    Tous les enregistrements reçoivent une nouvelle séquence : les postes ouverts rechargent ; ceux qui ne sont pas dans le fichier restent notés comme supprimés. Deux numéros : ce qu'a apporté la dernière reprise des
    données, puis le reste (saisi ou modifié par le bureau) ; la marque sg_meta/import les suit, pour la reprise suivante (reprise_subgestion.py). Comptes : toutes les sessions sont
    fermées ; une empreinte de mot de passe n'est gardée que si le même numéro de compte porte le même nom d'utilisateur. Refusé (base
    inchangée) : fichier sans enregistrement ou sans compte actif. par = compte de l'administrateur connecté qui importe : si plus aucun
    administrateur ne pouvait se connecter ensuite, il garde son profil ; s'il n'est pas dans le fichier, l'import est refusé.
    Données de Facturation du fichier : _kv_importer (facturation = remplacer aussi celles du bureau).
    → (nombre d'enregistrements, nom de la copie ou None, données de Facturation reprises et gardées)."""
    if not isinstance(d, dict) or not isinstance(d.get("tables"), dict):
        raise ValueError("ce fichier n'est pas une base SUBGestion")
    lus = {t: {str(i): x["v"] for i, x in e.items() if isinstance(x, dict) and x.get("v") is not None}
           for t, e in d["tables"].items() if re.fullmatch(r"[a-z0-9_]+", t or "") and isinstance(e, dict)}
    if not any(lus.values()):
        raise ValueError("ce fichier ne contient aucun enregistrement : base inchangée")
    mauvais = next((t for t, e in lus.items() if any(id_refuse(t, i) for i in e)), None)
    if mauvais:
        raise ValueError("ce fichier contient un identifiant refusé (caractères interdits, collection « %s ») : base inchangée" % mauvais)
    for x in (d["kv"].values() if isinstance(d.get("kv"), dict) else ()):
        if isinstance(x, str):
            refuser_nombres(x)
    if ch08_auth_on(c) and not any(isinstance(u, dict) and u.get("USERID") and ch08_actif(u) for u in lus.get("appuser", {}).values()):
        raise ValueError("ce fichier ne contient aucun compte d'utilisateur actif (plus personne ne pourrait se connecter) : base inchangée")
    copie = None
    with _wlock:
        n0 = c.execute("SELECT COUNT(*) FROM rec WHERE val IS NOT NULL").fetchone()[0]
        if n0 and not remplacer:
            raise ValueError("la base du bureau contient déjà %d enregistrements" % n0)
        if n0:
            copie = sauvegarde_avant(c, "import")
        profil = ch08_profil(c, par) or "admin"
        seq = cur_seq(c) + 1
        plage, repris = _plage_reprise(d), seq
        if plage:
            seq += 1
        marque = lus.get("sg_meta", {}).get("import")
        if isinstance(marque, dict):
            lus["sg_meta"]["import"] = dict(marque, SEQ_DEBUT=repris if plage else 0, SEQ_FIN=repris if plage else -1)
        apport = lambda t, i: plage and plage[0] <= int((d["tables"][t].get(i) or {}).get("s") or 0) <= plage[1]
        now = datetime.datetime.now().isoformat(timespec="seconds")
        # anciennes lignes → « supprimées » (et non effacées) : ce qui n'est pas dans le fichier n'est pas recréé par une page encore ouverte (conflit)
        c.execute("UPDATE rec SET val=NULL, seq=?, who='import', ts=? WHERE val IS NOT NULL", (seq, now))
        c.execute("DELETE FROM meta WHERE name LIKE 'next_id:%'")
        n = 0
        for t, e in lus.items():
            rows = [(t, i, js(v), repris if apport(t, i) else seq, "import", now) for i, v in e.items()]
            c.executemany("INSERT OR REPLACE INTO rec VALUES(?,?,?,?,?,?)", rows)
            n += len(rows)
        for t, nx in (d.get("ids") or {}).items():
            if re.fullmatch(r"[a-z0-9_]+", t or "") and str(nx).isdigit():
                c.execute("INSERT INTO meta VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", ("next_id:" + t, str(nx)))
        c.execute("UPDATE meta SET value=? WHERE name='seq'", (str(seq),))
        c.execute("INSERT INTO meta VALUES('import_base',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value",
                  (js({"source": str(d.get("source") or "")[:200], "le": now, "enregistrements": n}),))
        comptes = {}
        for i, v in c.execute("SELECT id, val FROM rec WHERE t='appuser' AND val IS NOT NULL"):
            try:
                comptes[str(i)] = json.loads(v).get("USERID")
            except (ValueError, AttributeError):
                pass
        for a, uid in c.execute("SELECT appuser_id, userid FROM auth_pw").fetchall():
            if not uid or comptes.get(str(a)) != uid:
                c.execute("DELETE FROM auth_pw WHERE appuser_id=?", (a,))
        if par and not ch08_administrateurs(c):
            moi = ch08_rec(c, "appuser", par["ID"])
            if not ch08_actif(moi) or not ch08_pw(c, par["ID"], moi.get("USERID")):
                c.rollback()
                _ch08_rc["seq"] = None   # droits des comptes du fichier refusé : oubliés
                raise ValueError("après cet import, plus aucun administrateur ne pourrait se connecter (votre compte n'est pas dans ce fichier) : base inchangée")
            k = "user:%s" % par["ID"]
            c.execute("INSERT OR REPLACE INTO rec VALUES('sgacces',?,?,?,'import',?)", (k, js({"ID": k, "APPUSER_ID": par["ID"], "PROFIL": profil}), seq, now))
        for tb in ("auth_session", "auth_fail", "auth_code", "auth_connu"):
            c.execute("DELETE FROM %s" % tb)
        fact = _kv_importer(c, d.get("kv"), facturation)
        c.commit()
    SG_IDX.reset(); _sg_ctx_cache.clear()
    return n, copie, fact


def base_export(c):
    """Même format que « Exporter la base locale » de DeltaSub, plus les données Facturation partagées (« kv »)."""
    ids = {name[8:]: int(v) for name, v in c.execute("SELECT name, value FROM meta WHERE name LIKE 'next_id:%'") if str(v).isdigit()}
    kv = {k: v for k, v in c.execute("SELECT k, v FROM kv WHERE v IS NOT NULL")}
    body = dump_json(c)
    head = '{"format":"deltasub-base","version":1,"source":"Base du bureau (NAS)","exported":%s,"ids":%s,"kv":%s,' % (
        js(datetime.datetime.now().isoformat(timespec="seconds")), js(ids), js(kv))
    return head + body[1:]


def nas_admin(h, c):
    """Export, import : administrateur SUBGestion (profil sans filtrage) avec le droit « gestion des utilisateurs ». Base d'essai du
    Mac sans mot de passe : appels de ce Mac seulement (contrôlé par ch08_gate)."""
    if not ch08_auth_on(c):
        return ch08_local(h)
    s = getattr(h, "ch08_user", None)
    return bool(s) and ch08_can(c, s["user"], "userAdmin") and sg_contexte(h, c) is None


# Page servie = aucune session ouverte : la fin de son script efface du poste les données que le compte précédent y a laissées (page rechargée
# après la fin de la session, base importée…), sauf s'il y reste une modification pas encore envoyée (marque sg3_kv_att, copie sg3_desc_sec ; les
# repères techniques ne comptent pas) — elle part à la reconnexion du même compte, un autre compte l'efface. Clés : ⚠ JUMELLE de
# SG_POSTE_CLES (subgestion3/sg3_plus.js) : les modifier ensemble.
LOGIN_PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SUBGestion — Connexion</title><style>
/* page de connexion (07.10.2026) : comme l'écran de démarrage de l'app (logo blanc sur noir), deux champs à la manière d'Apple */
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;display:flex;align-items:center;justify-content:center;background:#1d1d1b;color:#fff;
font-family:"SUB Akkurat",Akkurat,"Akkurat Pro",-apple-system,Helvetica,Arial,sans-serif;-webkit-font-smoothing:antialiased}
main{width:min(340px,88vw);display:flex;flex-direction:column;align-items:center;gap:46px}
.logo svg{width:min(340px,80vw);height:auto;display:block}.logo .L{fill:#fff}.logo .g{fill:#9d9d9c}.logo .G{opacity:.5}
form{width:100%;display:flex;flex-direction:column;align-items:center;gap:14px}
.grp{width:100%;border:1px solid rgba(255,255,255,.22);border-radius:12px;background:rgba(255,255,255,.06);overflow:hidden}
.grp input{display:block;width:100%;border:0;background:transparent;color:#fff;font:inherit;font-size:16px;padding:14px 52px 14px 16px;outline:none}
.grp input::placeholder{color:rgba(255,255,255,.45)}.grp .sep{height:1px;background:rgba(255,255,255,.16);margin:0 0 0 16px}
.grp:focus-within{border-color:rgba(255,255,255,.55);background:rgba(255,255,255,.09)}
.mdp{position:relative}
.go{position:absolute;right:9px;top:50%;transform:translateY(-50%);width:32px;height:32px;border-radius:50%;border:1px solid rgba(255,255,255,.55);
background:transparent;color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0;transition:.15s}
.go:disabled{opacity:.3;cursor:default}.go:not(:disabled):hover{background:#fff;color:#1d1d1b}.go svg{width:15px;height:15px}
#m{min-height:20px;font-size:13px;text-align:center;color:#ff8fa3;line-height:1.4}#m.info{color:#fff266}
.lien{background:none;border:0;padding:4px;color:rgba(255,255,255,.62);font:inherit;font-size:13px;text-decoration:underline;cursor:pointer}
.lien:hover{color:#fff}.n{display:none!important}</style></head><body><main>
<div class="logo"><svg xmlns="http://www.w3.org/2000/svg" version="1.1" viewBox="600 1690 7050 1210" aria-label="Substances Architectes" role="img"> <g> <path class="L" d="M2267.99,2124.28c-33.99,25.94-74.75,29.65-116.76,29.65h-174.15v-438.55h174.15c35.21,0,71.66,4.94,101.31,24.07,32.12,21,50.66,57.45,50.66,95.15s-16.67,75.97-53.75,92.63c41.37,19.18,63,58.06,63,98.83s-12.96,74.14-44.46,98.22M2154.32,1783.93h-98.2v109.94h100.07c35.83,0,66.1-12.96,66.1-54.35s-32.14-55.59-67.97-55.59M2156.81,1960.6h-100.69v121.69h98.2c37.07,0,77.22-13.6,77.22-58.08,0-46.94-32.74-63.62-74.73-63.62"/> <polygon class="L" points="4646.59 2870.49 4646.59 2432.56 4958.51 2432.56 4958.51 2504.82 4726.28 2504.82 4726.28 2606.74 4878.83 2606.74 4878.83 2678.38 4726.28 2678.38 4726.28 2798.2 4958.51 2798.2 4958.51 2870.49 4646.59 2870.49"/> <path class="L" d="M6926.23,1931.6c-21.49-18.89-49.9-30.57-80.6-34.94-14.77-1.9-32.33-3.65-49.74-5.52-16.09-1.71-32.02-3.52-45.39-5.58-25.94-4.33-44.48-19.14-44.48-47.55,0-16.09,5.56-27.2,14.83-37.09,17.92-18.54,46.32-24.07,71.04-24.07h8.02c24.72,0,53.13,5.54,71.04,24.07,9.27,9.89,14.83,21,14.83,37.09,0,1.88-.1,3.75-.25,5.54h80.46c.02-1.03.08-2.04.08-3.09,0-34.59-15.43-63.62-38.28-86.48-29.05-28.41-77.24-46.3-128.47-46.3h-6.82c-51.26,0-99.43,17.9-128.47,46.3-22.85,22.87-38.28,51.9-38.28,86.48,0,40.46,15.6,70.59,39.83,91.13,19.43,16.5,44.4,26.78,71.35,31.17,17.58,3.01,38.57,4.64,58.97,6.68,13.29,1.36,26.31,2.87,38.01,5.05,27.17,4.94,51.86,19.78,51.86,51.88,0,21.02-7.41,31.52-17.29,42.01-16.03,16.65-43.52,23-72.57,23.45-29.03-.44-56.53-6.8-72.55-23.45-9.89-10.49-17.31-20.98-17.31-42.01,0-4.2.44-8.08,1.24-11.71h-81.26c-.16,2.84-.27,5.69-.27,8.65,0,40.74,14.83,69.8,36.45,91.42,32.39,32.39,81.67,46.15,133.7,46.91,52.05-.76,101.33-14.51,133.72-46.91,21.62-21.63,36.45-50.68,36.45-91.42s-15.51-70.3-39.83-91.71"/> <path class="L" d="M2939.54,1931.6c-21.49-18.89-49.9-30.57-80.6-34.94-14.77-1.9-32.35-3.65-49.74-5.52-16.11-1.71-32.02-3.52-45.39-5.58-25.94-4.33-44.48-19.14-44.48-47.55,0-16.09,5.56-27.2,14.83-37.09,17.92-18.54,46.3-24.07,71.04-24.07h8.02c24.72,0,53.13,5.54,71.04,24.07,9.25,9.89,14.83,21,14.83,37.09,0,1.88-.1,3.75-.27,5.54h80.48c.02-1.03.08-2.04.08-3.09,0-34.59-15.43-63.62-38.28-86.48-29.05-28.41-77.24-46.3-128.47-46.3h-6.82c-51.26,0-99.43,17.9-128.47,46.3-22.85,22.87-38.28,51.9-38.28,86.48,0,40.46,15.6,70.59,39.83,91.13,19.43,16.5,44.4,26.78,71.33,31.17,17.6,3.01,38.59,4.64,58.99,6.68,13.29,1.36,26.31,2.87,38.01,5.05,27.17,4.94,51.86,19.78,51.86,51.88,0,21.02-7.41,31.52-17.29,42.01-16.03,16.65-43.52,23-72.57,23.45-29.03-.44-56.53-6.8-72.55-23.45-9.89-10.49-17.31-20.98-17.31-42.01,0-4.2.44-8.08,1.22-11.71h-81.24c-.16,2.84-.27,5.69-.27,8.65,0,40.74,14.83,69.8,36.43,91.42,32.41,32.39,81.69,46.15,133.72,46.91,52.05-.76,101.33-14.51,133.72-46.91,21.63-21.63,36.45-50.68,36.45-91.42s-15.51-70.3-39.83-91.71"/> <path class="L" d="M946.19,1931.6c-21.49-18.89-49.9-30.57-80.6-34.94-14.77-1.9-32.33-3.65-49.74-5.52-16.09-1.71-32.02-3.52-45.39-5.58-25.94-4.33-44.48-19.14-44.48-47.55,0-16.09,5.56-27.2,14.83-37.09,17.92-18.54,46.32-24.07,71.04-24.07h8.02c24.72,0,53.13,5.54,71.04,24.07,9.27,9.89,14.83,21,14.83,37.09,0,1.88-.1,3.75-.25,5.54h80.46c.02-1.03.08-2.04.08-3.09,0-34.59-15.43-63.62-38.28-86.48-29.05-28.41-77.24-46.3-128.47-46.3h-6.82c-51.26,0-99.43,17.9-128.47,46.3-22.85,22.87-38.28,51.9-38.28,86.48,0,40.46,15.6,70.59,39.83,91.13,19.43,16.5,44.4,26.78,71.35,31.17,17.58,3.01,38.57,4.64,58.97,6.68,13.29,1.36,26.31,2.87,38.01,5.05,27.17,4.94,51.86,19.78,51.86,51.88,0,21.02-7.41,31.52-17.29,42.01-16.03,16.65-43.52,23-72.57,23.45-29.03-.44-56.53-6.8-72.55-23.45-9.89-10.49-17.31-20.98-17.31-42.01,0-4.2.44-8.08,1.24-11.71h-81.26c-.16,2.84-.27,5.69-.27,8.65,0,40.74,14.83,69.8,36.45,91.42,32.39,32.39,81.67,46.15,133.7,46.91,52.05-.76,101.33-14.51,133.72-46.91,21.63-21.63,36.45-50.68,36.45-91.42s-15.51-70.3-39.83-91.71"/> <polygon class="L" points="6171.3 2506.66 6171.3 2870.49 6091.62 2870.49 6091.62 2506.66 5961.9 2506.66 5961.9 2432.57 6301 2432.57 6301 2506.66 6171.3 2506.66"/> <polygon class="L" points="4177.95 2506.66 4177.95 2870.49 4098.27 2870.49 4098.27 2506.66 3968.55 2506.66 3968.55 2432.57 4307.67 2432.57 4307.67 2506.66 4177.95 2506.66"/> <polygon class="L" points="3513.5 1789.8 3513.5 2153.62 3433.82 2153.62 3433.82 1789.8 3304.1 1789.8 3304.1 1715.69 3643.22 1715.69 3643.22 1789.8 3513.5 1789.8"/> <polygon class="L" points="4899.22 1715.69 4899.22 2012.17 4712.07 1715.69 4627.44 1715.69 4627.44 2153.61 4705.89 2153.61 4705.89 1852.83 4895.51 2153.61 4977.66 2153.61 4977.66 1715.69 4899.22 1715.69"/> <polygon class="L" points="5975.49 2153.61 5975.49 1715.69 6287.41 1715.69 6287.41 1787.97 6055.18 1787.97 6055.18 1889.86 6207.73 1889.86 6207.73 1961.5 6055.18 1961.5 6055.18 2081.35 6287.41 2081.35 6287.41 2153.61 5975.49 2153.61"/> <path class="L" d="M7590.68,2648.48c-21.49-18.91-49.9-30.58-80.6-34.94-14.77-1.9-32.33-3.67-49.74-5.54-16.09-1.71-32.02-3.5-45.39-5.58-25.94-4.33-44.48-19.14-44.48-47.54,0-16.09,5.56-27.2,14.83-37.09,17.92-18.52,46.32-24.08,71.04-24.08h8.02c24.72,0,53.13,5.56,71.04,24.08,9.25,9.89,14.83,21,14.83,37.09,0,1.9-.1,3.75-.25,5.54h80.46c.02-1.03.08-2.04.08-3.07,0-34.61-15.43-63.64-38.28-86.51-29.05-28.41-77.24-46.3-128.47-46.3h-6.82c-51.26,0-99.43,17.9-128.47,46.3-22.85,22.87-38.28,51.9-38.28,86.51,0,40.44,15.6,70.57,39.83,91.13,19.43,16.48,44.4,26.76,71.35,31.17,17.58,2.99,38.57,4.63,58.97,6.66,13.29,1.36,26.31,2.87,38.01,5.07,27.17,4.91,51.86,19.76,51.86,51.86,0,21.02-7.41,31.52-17.29,42.03-16.03,16.63-43.52,22.98-72.57,23.43-29.03-.44-56.53-6.8-72.55-23.43-9.89-10.51-17.31-21-17.31-42.03,0-4.2.44-8.08,1.24-11.72h-81.26c-.16,2.84-.27,5.69-.27,8.65,0,40.76,14.83,69.82,36.45,91.42,32.39,32.39,81.67,46.15,133.7,46.91,52.05-.76,101.33-14.51,133.72-46.91,21.62-21.6,36.45-50.66,36.45-91.42s-15.51-70.3-39.83-91.69"/> <polygon class="L" points="6639.94 2870.49 6639.94 2432.56 6951.86 2432.56 6951.86 2504.82 6719.63 2504.82 6719.63 2606.74 6872.18 2606.74 6872.18 2678.38 6719.63 2678.38 6719.63 2798.2 6951.86 2798.2 6951.86 2870.49 6639.94 2870.49"/> <path class="L" d="M884.57,2504.21l-25.16-71.64h-87.09l-25.16,71.64-128.63,366.28h80.31l28.41-84.02h174.18l28.41,84.02h83.39l-128.65-366.28h0ZM751.94,2714.82l62.39-184.67,62.37,184.67h-124.76,0Z"/> <path class="L" d="M4206.82,1787.33l-25.16-71.64h-87.11l-25.16,71.64-128.63,366.28h80.31l28.42-84h174.16l28.43,84h83.38l-128.63-366.28h-.01ZM4074.19,1997.96l62.39-184.67,62.37,184.67h-124.76,0Z"/> <path class="L" d="M1562.12,2870.4l-72.85-165.47h-96.96v165.47h-80.27v-437.79h184.63c104.34,0,151.89,65.46,151.89,135.84,0,58.68-32.1,104.98-80.27,122.9l80.27,179.05h-86.44ZM1496.68,2502.39h-104.96v130.9h106.19c45.08,0,71.02-23.45,71.02-64.84,0-35.17-27.17-66.06-72.24-66.06"/> <polygon class="L" points="2899.05 2603.66 2899.05 2432.61 2978.72 2432.61 2978.72 2870.42 2899.05 2870.42 2899.05 2679.61 2719.36 2679.61 2719.36 2870.42 2639.71 2870.42 2639.71 2432.61 2719.36 2432.61 2719.36 2603.66 2899.05 2603.66"/> <rect class="L" x="3433.21" y="2432.61" width="80.89" height="437.79"/> <path class="L" d="M5557.56,2570.3c-4.41-16.81-11.58-32.35-23.24-44.48-17.27-18.54-42.01-29.03-67.33-29.03s-50.01,10.49-67.3,29.03c-30.27,31.5-30.27,85.84-30.27,125.99s0,94.53,30.27,126.03c17.29,18.54,42.01,29.03,67.3,29.03s50.05-10.49,67.33-29.03c12.24-12.74,19.53-29.19,23.86-46.94h82.03c-6.47,37.29-20.33,70.07-49.06,98.83-33.36,33.34-77.24,48.79-124.16,48.79s-90.78-15.45-124.14-48.79c-47.56-47.56-54.35-106.25-54.35-177.9s6.78-130.32,54.35-177.88c33.36-33.34,77.22-49.41,124.14-49.41s90.8,16.07,124.16,49.41c28.1,28.12,41.97,60.12,48.61,96.38h-82.21,0Z"/> <path class="L" d="M2235.31,2570.3c-4.41-16.81-11.56-32.35-23.22-44.48-17.29-18.54-42.03-29.03-67.32-29.03s-50.03,10.49-67.32,29.03c-30.25,31.5-30.25,85.84-30.25,125.99s0,94.53,30.25,126.03c17.29,18.54,42.01,29.03,67.32,29.03s50.03-10.49,67.32-29.03c12.22-12.74,19.51-29.19,23.84-46.94h82.03c-6.47,37.29-20.33,70.07-49.06,98.83-33.36,33.34-77.22,48.79-124.14,48.79s-90.8-15.45-124.14-48.79c-47.58-47.56-54.37-106.25-54.37-177.9s6.78-130.32,54.37-177.88c33.34-33.34,77.22-49.41,124.14-49.41s90.78,16.07,124.14,49.41c28.12,28.12,41.99,60.12,48.61,96.38h-82.21,0Z"/> <path class="L" d="M5557.56,1853.44c-4.41-16.81-11.58-32.35-23.24-44.48-17.27-18.54-42.01-29.03-67.33-29.03s-50.01,10.49-67.3,29.03c-30.27,31.5-30.27,85.84-30.27,125.99s0,94.53,30.27,126.03c17.29,18.54,42.01,29.03,67.3,29.03s50.05-10.49,67.33-29.03c12.24-12.74,19.53-29.2,23.86-46.94h82.03c-6.47,37.27-20.33,70.07-49.06,98.83-33.36,33.34-77.24,48.79-124.16,48.79s-90.78-15.45-124.14-48.79c-47.56-47.56-54.35-106.25-54.35-177.9s6.78-130.32,54.35-177.88c33.36-33.34,77.22-49.41,124.14-49.41s90.8,16.07,124.16,49.41c28.1,28.1,41.97,60.12,48.61,96.38h-82.21,0Z"/> <path class="L" d="M1480.31,2157.63c-113.02,0-171.71-71.66-171.71-176.04v-269.91h79.69v268.66c0,62.41,28.41,105,92.02,105s92.04-42.59,92.04-105v-268.66h79.69v269.91c0,104.38-58.68,176.04-171.73,176.04"/> <g class="G"> <path class="g" d="M4878.83,2798.33c.04-19.67.04-273.7,0-293.5h79.69v293.36l-79.69.14Z"/> <path class="g" d="M6841.3,1885.57c-13.35,2.06-29.3,3.86-45.39,5.58,17.39,1.86,34.96,3.61,49.72,5.52,30.7,4.37,59.11,16.05,80.6,34.94,23.61-19.99,38.98-49.16,39.75-88.04h-80.46c-2.29,24.79-20.01,37.99-44.22,42.01"/> <path class="g" d="M6757.91,1974.5c11.7-2.18,24.72-3.69,37.99-5.05-20.4-2.04-41.39-3.67-58.99-6.68-26.93-4.39-51.9-14.67-71.33-31.17-22.56,19.82-37.48,47.55-39.56,83.07h81.26c5.28-24.1,27.03-35.87,50.64-40.16"/> <path class="g" d="M2854.61,1885.57c-13.35,2.06-29.3,3.86-45.39,5.58,17.37,1.86,34.96,3.61,49.72,5.52,30.7,4.37,59.11,16.05,80.6,34.94,23.59-19.99,38.98-49.16,39.75-88.04h-80.48c-2.27,24.79-19.99,37.99-44.2,42.01"/> <path class="g" d="M2771.22,1974.5c11.68-2.18,24.72-3.69,37.99-5.05-20.4-2.04-41.39-3.67-58.99-6.68-26.93-4.39-51.9-14.67-71.33-31.17-22.56,19.82-37.48,47.55-39.58,83.07h81.26c5.3-24.1,27.05-35.87,50.66-40.16"/> <path class="g" d="M861.26,1885.57c-13.35,2.06-29.3,3.86-45.39,5.58,17.39,1.86,34.96,3.61,49.72,5.52,30.7,4.37,59.11,16.05,80.6,34.94,23.61-19.99,38.98-49.16,39.75-88.04h-80.46c-2.29,24.79-20.01,37.99-44.22,42.01"/> <path class="g" d="M777.87,1974.5c11.7-2.18,24.72-3.69,37.99-5.05-20.4-2.04-41.39-3.67-58.99-6.68-26.93-4.39-51.9-14.67-71.33-31.17-22.56,19.82-37.48,47.55-39.56,83.07h81.26c5.28-24.1,27.03-35.87,50.64-40.16"/> <rect class="g" x="5961.9" y="2796.38" width="129.72" height="74.11"/> <rect class="g" x="6171.3" y="2796.38" width="129.7" height="74.11"/> <rect class="g" x="3968.54" y="2796.38" width="129.72" height="74.11"/> <rect class="g" x="4177.95" y="2796.38" width="129.72" height="74.11"/> <rect class="g" x="3304.1" y="2079.51" width="129.72" height="74.09"/> <rect class="g" x="3513.5" y="2079.51" width="129.72" height="74.09"/> <polygon class="g" points="4899.22 1794.13 4899.22 1715.69 4712.07 1715.69 4761.59 1794.13 4899.22 1794.13"/> <polygon class="g" points="4705.89 2075.18 4705.89 2153.61 4895.51 2153.61 4846.06 2075.18 4705.89 2075.18"/> <path class="g" d="M6207.73,2081.45c.04-19.64.04-273.68,0-293.48h79.69v293.36l-79.69.12Z"/> <path class="g" d="M7505.75,2602.43c-13.35,2.08-29.3,3.86-45.39,5.58,17.39,1.86,34.96,3.63,49.72,5.54,30.7,4.35,59.11,16.03,80.6,34.94,23.59-20.01,38.98-49.18,39.75-88.06h-80.46c-2.29,24.79-20.01,37.99-44.22,42.01"/> <path class="g" d="M7422.36,2691.38c11.7-2.2,24.72-3.71,37.99-5.07-20.4-2.04-41.39-3.67-58.99-6.66-26.93-4.41-51.9-14.69-71.33-31.17-22.56,19.8-37.48,47.55-39.58,83.04h81.28c5.28-24.1,27.03-35.87,50.64-40.14"/> <path class="g" d="M6872.18,2798.33c.04-19.67.04-273.7,0-293.5h79.69v293.36l-79.69.14Z"/> <polygon class="g" points="859.41 2432.56 884.57 2504.22 1013.22 2504.22 1013.22 2432.56 859.41 2432.56"/> <polygon class="g" points="618.52 2432.54 618.52 2504.2 747.15 2504.2 772.31 2432.56 618.52 2432.54"/> <polygon class="g" points="4181.66 1715.69 4206.82 1787.34 4335.45 1787.34 4335.45 1715.69 4181.66 1715.69"/> <polygon class="g" points="3940.76 1715.69 3940.76 1787.34 4069.39 1787.34 4094.55 1715.69 3940.76 1715.69"/> <polygon class="g" points="1391.71 2800.64 1391.71 2870.41 1562.13 2870.41 1531.4 2800.64 1391.71 2800.64"/> <rect class="g" x="2769.39" y="2432.61" width="79.65" height="171.05"/> <rect class="g" x="3303.58" y="2432.61" width="129.64" height="73.78"/> <rect class="g" x="3514.1" y="2796.63" width="129.62" height="73.78"/> <path class="g" d="M5558.17,2730.89c6.41-26.17,6.41-55.15,6.41-79.06s0-54.74-7.03-81.53h82.21c4.61,25.09,5.75,52.23,5.75,81.53s-1.07,54.66-5.3,79.06h-82.04Z"/> <path class="g" d="M2235.94,2730.89c6.41-26.17,6.41-55.15,6.41-79.06s0-54.74-7.03-81.53h82.21c4.61,25.09,5.73,52.23,5.73,81.53s-1.07,54.66-5.28,79.06h-82.04Z"/> <path class="g" d="M5558.17,2014.03c6.41-26.17,6.41-55.15,6.41-79.06s0-54.74-7.03-81.53h82.21c4.61,25.09,5.75,52.23,5.75,81.53s-1.07,54.66-5.3,79.06h-82.04Z"/> <rect class="g" x="1388.27" y="1711.67" width="184.08" height="79.69"/> </g> </g> </svg></div>
<form id="f" autocomplete="on" novalidate>
<div class="grp" id="g1"><input id="u" type="text" placeholder="Nom d'utilisateur" autocomplete="username" autocapitalize="none" spellcheck="false" aria-label="Nom d'utilisateur">
<div class="sep" id="s1"></div><div class="mdp" id="pr"><input id="p" type="password" placeholder="Mot de passe" autocomplete="current-password" aria-label="Mot de passe">
<button id="b" class="go" type="submit" aria-label="Se connecter" disabled><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5"/></svg></button></div></div>
<div class="grp n" id="nv"><input id="c" type="text" placeholder="Code d'activation (XXXX-XXXX-XXXX)" autocomplete="one-time-code" autocapitalize="characters" spellcheck="false" aria-label="Code d'activation">
<div class="sep"></div><input id="p1" type="password" placeholder="Nouveau mot de passe (@MDP_MIN@ caractères au moins)" autocomplete="new-password" aria-label="Nouveau mot de passe">
<div class="sep"></div><div class="mdp"><input id="p2" type="password" placeholder="Confirmer le nouveau mot de passe" autocomplete="new-password" aria-label="Confirmer le nouveau mot de passe">
<button id="b2" class="go" type="button" aria-label="Activer le compte" disabled><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5"/></svg></button></div></div>
<div id="m" role="status"></div>
<button id="t" class="lien" type="button">Première connexion : j'ai un code d'activation</button></form></main>
<script>
const $=i=>document.getElementById(i), m=$("m"); let act=false, reprise=false;
const msg=(t,info)=>{ m.textContent=t||""; m.className=info?"info":""; };
const pret=()=>{ const u=!!$("u").value.trim(); $("b").disabled=!(u&&$("p").value); $("b2").disabled=!(u&&$("c").value.trim()&&$("p1").value&&$("p2").value); };
["u","p","c","p1","p2"].forEach(i=>$(i).addEventListener("input",pret));
const mode=a=>{ act=a; reprise=false; $("nv").classList.toggle("n",!a); $("pr").classList.toggle("n",a); $("s1").classList.toggle("n",a);
  $("t").textContent=a?"J'ai déjà un mot de passe":"Première connexion : j'ai un code d'activation";
  msg(a?"Saisissez le code remis par l'administrateur, puis choisissez votre mot de passe.":"",true); pret(); ($("u").value.trim()?$(a?"c":"p"):$("u")).focus(); };
$("t").onclick=()=>mode(!act);
$("c").addEventListener("keydown",e=>{ if(e.key==="Enter"){ e.preventDefault(); $("p1").focus(); } });
$("p1").addEventListener("keydown",e=>{ if(e.key==="Enter"){ e.preventDefault(); $("p2").focus(); } });
$("p2").addEventListener("keydown",e=>{ if(e.key==="Enter"){ e.preventDefault(); if(!$("b2").disabled) $("f").requestSubmit(); } });
$("b2").onclick=()=>{ if(!$("b2").disabled) $("f").requestSubmit(); };
async function post(u,o){ const r=await fetch(u,{method:"POST",headers:{"Content-Type":"application/json"},credentials:"same-origin",body:JSON.stringify(o)}); let d={}; try{ d=await r.json(); }catch(e){} return [r.status,d]; }
$("f").onsubmit=async e=>{ e.preventDefault(); const userid=$("u").value.trim(); if(!userid){ $("u").focus(); return; } msg(""); $("b").disabled=$("b2").disabled=true;
  try{
    if(act){ const n=$("p1").value, c=$("p2").value;
      if(n.length<@MDP_MIN@||n!==c){ msg("Les deux mots de passe doivent être identiques et compter @MDP_MIN@ caractères au moins."); return; }
      const [s,d]=await post("/api/activation",{userid,code:$("c").value,new:n,confirm:c,remember:false});
      if(s===200&&d.ok){ location.reload(); return; }
      msg(d.msg||"Activation refusée."); return; }
    if(!$("p").value){ $("p").focus(); return; }
    const [s,d]=await post("/api/login",{userid,password:$("p").value,remember:false,override:reprise});
    if(s===200&&d.ok){ location.reload(); return; }
    if(s===409&&d.locked){ reprise=true; msg("Ce compte est déjà ouvert sur un autre appareil ("+(d.locked.user||"")+"). Appuyez à nouveau sur la flèche pour reprendre la session ici.",true); return; }
    msg(s!==401&&d.msg?d.msg:"Nom d'utilisateur ou mot de passe incorrect."); $("p").select();
  }catch(err){ msg("Serveur injoignable."); } finally{ pret(); } };
$("u").focus();
(()=>{ try{ const L=Object.keys(localStorage); if(L.some(k=>/^sg3_(kv_att|desc_sec):/.test(k)&&!/:sa_(seed_ver|phases_pct_migrated|import_ok|last_tva)$/.test(k))) return;
  L.filter(k=>/^(sa_|sg3_kv_(att|base):)/.test(k)||["sg3_liens","sg3_heures_reprises","sg3_kv_user","ds_ch08d_login","ds_user","sg3_vue_arg","sg3_view","sg3_carte_geo","sg3_deco"].includes(k)
    ||/^nx_(recent|pins|arg)/.test(k)||/^sg3_(mesp|fiche|fact|frais|rap|annu|adrl|agl|ag_|listep|sit|apport_staff|dif_sel|cat_sel|docsub_sel|cmp_|ah|coco_pres|tab|sauvegarde|minuteur|essai)/.test(k)).forEach(k=>localStorage.removeItem(k));
  sessionStorage.clear(); indexedDB.deleteDatabase("SUBGestion"); if(window.caches) caches.keys().then(K=>K.forEach(k=>caches.delete(k))).catch(()=>{}); }catch(e){} })();
</script></body></html>""".replace("@MDP_MIN@", str(CH08_MINLEN))
_lp_script = LOGIN_PAGE[LOGIN_PAGE.index("<script>") + 8:LOGIN_PAGE.index("</script>")]
LOGIN_CSP = ("default-src 'none'; script-src 'sha256-%s'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; "
             "form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
             % base64.b64encode(hashlib.sha256(_lp_script.encode("utf-8")).digest()).decode("ascii"))
# page de l'app : beaucoup de scripts en ligne et un cadre de même origine ; la politique empêche l'encadrement par un autre site,
# les plug-ins et la réécriture de l'adresse de base, sans toucher aux scripts
APP_CSP = "frame-ancestors 'self'; object-src 'none'; base-uri 'self'"


# ═══ Profils d'accès SUBGestion (07.10.2026) ═════════════════════════════════════════════════════════════════════════
# Trois profils : administrateur (tout), chef de projet (« cdp »), collaborateur (« collab »). Les droits des deux derniers
# se règlent dans SUBGestion ▸ Réglages ▸ Profils et accès, collection « sgacces » :
#   « role:cdp » / « role:collab » {ID, DROITS:{droit: niveau}} ; « user:<APPUSER.ID> » {ID, APPUSER_ID, PROFIL}.
# Appliqués ICI dès que l'ouverture de session est active — toujours sur la base du bureau (base d'essai du Mac sans mot de passe :
# personne n'est identifié, tout est servi à ce Mac seulement) : chaque poste ne reçoit que les données de son profil (/api/snapshot, /api/changes, /api/kv),
# les écritures non permises sont refusées (403 « droits »), les contrats et factures Facturation modifiés au niveau
# « validation » passent « à valider » (champ _validation, posé par le serveur seulement ; décision : /api/valider).
# ⚠ JUMELLE de SG_DROITS / SG_DEFAUTS (subgestion3/sg3_plus.js) : les modifier ensemble.
import unicodedata as _sg_ud

SG_DROITS = {   # niveaux, du plus faible au plus fort
    "projets_voir": ("siens", "tous"),
    "projets_modifier": ("aucun", "siens", "tous"),
    "heures": ("siennes", "projets", "toutes"),
    "frais": ("siens", "projets", "tous"),
    "chantier": ("aucun", "lecture", "ecriture"),
    "pv": ("aucun", "lecture", "saisie", "validation"),
    "documents": ("lecture", "depot"),
    "contacts": ("lecture", "ecriture"),
    "equipe": ("liste", "taux"),
    "contrats": ("aucun", "lecture", "validation", "edition"),
    "factures": ("aucune", "lecture", "validation", "edition"),
    "finances": ("aucune", "projets", "toutes"),
    "bibliotheque": ("aucune", "lecture", "ecriture"),   # « aucune » (03.12.2026) : chapitre masqué dans l'app, données gardées (impressions)
    "reglages": ("non", "oui"),
}
SG_DEFAUTS = {
    "cdp": {"projets_voir": "siens", "projets_modifier": "siens", "heures": "projets", "frais": "projets", "chantier": "ecriture",
            "pv": "validation", "documents": "depot", "contacts": "ecriture", "equipe": "liste", "contrats": "validation",
            "factures": "validation", "finances": "projets", "bibliotheque": "lecture", "reglages": "non"},
    "collab": {"projets_voir": "siens", "projets_modifier": "aucun", "heures": "siennes", "frais": "siens", "chantier": "lecture",
               "pv": "saisie", "documents": "depot", "contacts": "lecture", "equipe": "liste", "contrats": "aucun",
               "factures": "aucune", "finances": "aucune", "bibliotheque": "lecture", "reglages": "non"},
}
SG_TOUT = {k: v[-1] for k, v in SG_DROITS.items()}

# collections par famille (le reste : rattaché à un projet par PROJECT_ID / projetId ou par son parent, sinon donnée générale)
SG_T_CONTRATS = {"projectfee", "projectfeecalculation", "projectfeecalculationamount", "projectfeetimeitem", "projectfeecostitem",
                 "projectfeeadditionalitem", "projectcontract", "hfdoc"}
SG_T_FACTURES = {"projectinvoice", "projectinvoicepos", "projectpayment", "projectscheduledpayment", "qrbill", "qrbillaccount"}
SG_T_CHANTIER = {"costestimate", "costestimatedocument", "costestimatedpdoc", "costestimatehist", "costcontrol", "costcontroldocument",
                 "cocodoc", "costplanning", "costplanningdocument", "projectcatalog", "projectcatalogpos", "projecttenderer", "devisdocument",
                 "soumission", "soumissiondoc", "soumissionhist", "sgcontratent",
                 "sgestimdoc", "sgdocphase"}   # documents des estimations, phase des devis / estimations : « chantier : écriture », comme la page
SG_T_CONTACTS = {"contactowner", "contact", "contact_property", "contactnote", "contactgroup", "contactgroup_contact", "contactquery", "contactqueryclause",
                 "bankaccount", "documentrecipient"}
SG_T_BIBLIO = {"modele", "modeledocument", "modelegroupe", "doctemplate", "doctemplategroup", "formtemplate", "formtemplategroup",
               "arriereplan", "image", "catalog", "catalogpos", "boilerplategroup", "boilerplateitem", "template", "templatefield",
               "templategroup", "textstyleset", "rowstyleset"}
SG_T_VERROU = {"costestimatedocument", "costcontroldocument", "costplanningdocument"}   # documents à verrou d'ouverture. ⚠ JUMELLE de CH10C_DOCS (DeltaSub.html) : les modifier ensemble
SG_T_SALAIRES = {"staffrate", "sgcoutrevient", "sgbouclement", "sgcontrattravail", "sgapport"}   # taux internes, coût de revient, bouclement, contrats de travail, commissions : administrateur seulement (sg_salaires)
SG_T_COUTS = {"planningrole": {"INTERNALRATE"}, "planningroletemplate": {"INTERNALRATE"}, "planningtime": {"INTERNALRATE"},
              "planningstaff": {"STAFFRATE"}, "planningcostfactor": {"INTERNALCOSTFACTOR"}, "planningmonth": {"INTERNALCOSTFACTOR"}}   # planification du temps : coûts horaires et frais internes, champs retirés à tout profil filtré (sg_salaires)
SG_T_BANQUE = {"bankaccount", "qrbill", "qrbillaccount"}   # collections faites de comptes bancaires : sg_bancaire
SG_T_BANQUE_DOC = {"costcontrol", "cocodoc"}   # contrôle des coûts : banque copiée dans les paiements et les ordres, comptes du maître de l'ouvrage
SG_BANQUE_CLES = {"banque", "comptesMO", "comptes"}
SG_COCO_LISTES = {"listeColonnes", "listePresentations", "listePresActive"}   # colonnes et présentations des listes : « comptes » y nomme la liste des entreprises
RE_DOSSIER_BANQUE = re.compile(r"/coco/(payments|paymentorder|entrepreneurInvoices)(/|$)")   # PDF des bons et ordres de paiement, factures des entreprises
SG_T_SAISIE = {"project", "projectphase", "projectsubphase", "projectactivitygroup", "projectactivity", "projectactivity_staff",
               "subproject", "projectcostcategorygroup", "projectcostcategory"}   # configuration de saisie d'un projet (heures, frais) : servie aussi pour un projet où l'on a des heures ou des frais
SG_T_LIBRES = {"appusersignature", "sgpresentation"} | CH08_ADMIN_T   # règles propres (comptes : ch08_refuse) ; sgpresentation (15.11.2026) : présentations des tableaux (colonnes affichées), communes au bureau, enregistrables par tout profil
SG_T_PERSO_STAFF = {"HOLIDAYS", "HOLIDAYBALANCE", "HOLIDAYBALANCEYEAR", "HOLIDAYBALANCECHANGEDDATE", "REMARK", "HOMECONTACT_ID"}   # fiche « staff » d'un collègue : retirés sans « équipe : taux »
SG_T_PERSO_CIBLE = {"TARGETTIMEREDUCTION", "REMARK"}   # heures dues d'un collègue (chef de projet, contrôle des heures) : report d'heures sup. et remarque retirés
SG_T_PERSO_OWNER = {"BIRTHDAY", "SOCIALSECURITYNUMBER"}   # date de naissance, n° AVS : seulement avec « équipe : taux » et « réglages » (ou la personne elle-même)
SG_APPUSER_VU = {"ID", "USERID", "NAME", "INITIALS", "ISENABLED", "LANGUAGECODE"}   # comptes des autres : nom affiché seulement
SG_CONTACT_VU = {"ID", "CONTACTOWNER_ID", "CONTACTRELATION_ID", "CONTACTSTATE_ID", "NAME1", "NAME2", "NAME3", "SHORTLABEL", "CODELABEL", "SALUTATION1",
                 "PROFESSION", "COMPANYROLE", "BKP", "LANGUAGECODE", "ADDRESSTYPECODE", "EXTERNALREFERENCE", "ISHIDDEN", "CREATED", "UPDATED"}
#   contact d'un collègue qui est aussi son adresse privée : le nom, la société et la fonction ; ni rue, ni localité, ni téléphones, ni courriel
# données générales du bureau : jamais rattachées à un projet, même si l'enregistrement écrit par un poste porte un numéro de projet ou de subdivision
# (sinon l'IBAN d'un collègue, sa fiche, un modèle… deviendraient modifiables avec le projet, et cachés aux autres)
SG_T_BUREAU = (SG_T_CONTACTS - {"documentrecipient"}) | SG_T_BIBLIO | SG_T_LIBRES | {
    "setting", "systemproperty", "sg_meta", "sganalyse", "svbiblio", "sgcgmodele", "staff", "staffrate", "stafftargettime", "staffprojecttime",
    "targettime", "publicholiday", "contactstate", "property", "propertygroup", "projectkind", "projectgroup", "phase", "subphase", "activity",
    "activitygroup", "rate", "costcategory", "costcategorygroup", "task", "taskgroup", "meetingtype", "plangroup", "plantype", "invoicecondition",
    "invoiceconditiongroup", "invoicepos", "invoiceposgroup", "bidcriterion", "bidcriteriongroup", "constructioncomponent", "constructionpart",
    "ebkpelement", "statisticalvalue", "defaultpath", "filenamerule", "planningcostfactor", "planningroletemplate"}
# parents explicites (enfant → (champ, parent)) ; sinon CHAMP_ID → collection « champ » si elle est rattachée à un projet
SG_PARENTS = {"projectsubphase": ("PROJECTPHASE_ID", "projectphase"), "projectactivity": ("PROJECTACTIVITYGROUP_ID", "projectactivitygroup"),
              "projectactivity_staff": ("PROJECTACTIVITY_ID", "projectactivity"), "projectcatalogpos": ("PROJECTCATALOG_ID", "projectcatalog"),
              "projectcostcategory": ("PROJECTCOSTCATEGORYGROUP_ID", "projectcostcategorygroup"),
              "projectfeecalculation": ("PROJECTFEE_ID", "projectfee"), "projectrate": ("PROJECTRATEGROUP_ID", "projectrategroup"),
              "projectplantype": ("PROJECTPLANGROUP_ID", "projectplangroup"), "projecttasknote": ("PROJECTTASK_ID", "projecttask"),
              "documentrecipient": ("DOCUMENT_ID", "document"), "projectinvoicepos": ("PROJECTINVOICE_ID", "projectinvoice"),
              "soumissiondoc": ("DOCUMENT_ID", "devisdocument"), "projectfeetimeitem": ("PROJECTFEETIMECALC_ID", "projectfeecalculation"),
              "projectfeecostitem": ("PROJECTFEECOSTCALC_ID", "projectfeecalculation"),
              "projectfeeadditionalitem": ("PROJECTFEEADDITIONALCALC_ID", "projectfeecalculation")}
# liens dans l'autre sens : la fiche ne dit pas à qui elle est, c'est une autre qui la désigne (collection → {champ: collection désignée}) ; elle suit
# l'affaire de celle-là
SG_DESIGNE = {"projectfeecalculation": {"TIMECALCULATIONAMOUNT_ID": "projectfeecalculationamount", "COSTCALCULATIONAMOUNT_ID": "projectfeecalculationamount"},
              "projectcontract": {"PROJECTFEECALCULATION_ID": "projectfeecalculation"},
              "projectinvoice": {"QRBILL_ID": "qrbill", "PROJECTPAYMENT_ID": "projectpayment"}}
SG_FK_GLOBALES = {"CONTACT_ID", "RESPCONTACT_ID", "SUPPLIERCONTACT_ID", "STAFF_ID", "STAFFS_ID", "PHASE_ID", "SUBPHASE_ID",
                  "ACTIVITY_ID", "ACTIVITYGROUP_ID", "COSTCATEGORY_ID", "COSTCATEGORYGROUP_ID", "DOCUMENTLOCK_ID", "APPUSER_ID",
                  "PROJECTKINDS_ID", "TEMPLATEGROUP_ID", "CONTACTOWNER_ID", "PERSON_ID", "COMPANYCONTACT_ID", "HOMECONTACT_ID"}


def _sg_s(x):
    return None if x is None or x == "" else str(x)


RE_SHA = re.compile(r'"([0-9a-f]{64})"')          # empreinte = valeur JSON entière


def _shas(val):
    s = set(RE_SHA.findall(val))
    if "sha" in val or "SHA" in val:   # empreinte dans un texte (adresse, …), cherchée si le mot « sha » paraît
        s |= set(RE_EMPREINTE.findall(val))
    return s


def _sg_interne(v):   # ⚠ JUMELLE de sgInterne (subgestion3/sg3_plus.js) : les modifier ensemble
    """affaire interne du bureau (même règle que sgInterne de l'app) : ISINTERNAL, numéro SUBSTANCES / SUB, « Affaire bureau / modèle »"""
    try:
        if int(float(v.get("ISINTERNAL") or 0)):
            return True
    except (TypeError, ValueError):
        pass
    return bool(re.fullmatch(r"SUBSTANCES|SUB", str(v.get("NUMBER") or ""))
                or re.fullmatch(r"(?i)affaire (bureau|mod[eè]le)", str(v.get("TITLE") or "").strip()))


def _sg_designees(t, v):
    """fiches que désigne l'enregistrement v de la collection t (SG_DESIGNE) : {(collection, identifiant)}"""
    return {(pt, str(v[f])) for f, pt in SG_DESIGNE.get(t, {}).items() if isinstance(v, dict) and _sg_s(v.get(f))}


class _SgIndex:
    """Rattachement de chaque enregistrement à un projet (et, pour les heures et les frais, à un collaborateur), construit à la
    première demande puis tenu à jour à chaque écriture (commit) ; reconstruit après un import, ou si un autre processus a écrit dans
    la base (commande locale pendant que le serveur tourne : séquence inattendue). Tient aussi : personnes et adresses privées du
    personnel, affaires internes, empreintes de fichiers citées par chaque enregistrement, projet des enregistrements supprimés."""
    def __init__(self):
        self.lock = threading.RLock()
        self.pret = False
        self.seq = None

    def reset(self):
        with self.lock:
            self.pret = False

    def _extraire(self, t, i, v):
        if t == "project":
            return str(i), None, ()
        if t in SG_T_BUREAU:
            return None, None, ()
        p = _sg_s(v.get("PROJECT_ID")) or _sg_s(v.get("projetId"))
        parents = ()
        if not p:
            if t in SG_PARENTS:
                f, pt = SG_PARENTS[t]
                parents = ((pt, _sg_s(v.get(f))),)
            else:
                parents = tuple((k[:-3].lower(), _sg_s(x)) for k, x in v.items()
                                if k.endswith("_ID") and k not in SG_FK_GLOBALES and _sg_s(x))
            parents += tuple(sorted(self.designants.get((t, str(i)), ())))
        s = _sg_s(v.get("STAFF_ID")) if t in ("timelog", "projectcost") else None
        return p, s, parents

    def _annexes(self, t, i, v, val):
        k = (t, str(i))
        if t == "staff":
            if isinstance(v, dict):
                self.personnel[str(i)] = (_sg_s(v.get("PERSON_ID")), _sg_s(v.get("HOMECONTACT_ID")))
            else:
                self.personnel.pop(str(i), None)
        if t == "project":
            if isinstance(v, dict) and _sg_interne(v):
                self.internes.add(str(i))
            else:
                self.internes.discard(str(i))
        for cible in self.designe.pop(k, ()):
            self.designants[cible].discard(k)
        cibles = _sg_designees(t, v)
        if cibles:
            self.designe[k] = cibles
            for cible in cibles:
                self.designants.setdefault(cible, set()).add(k)
        for sha in self.sha_de.pop(k, ()):
            e = self.sha.get(sha)
            if e:
                e.discard(k)
                if not e:
                    del self.sha[sha]
        if val:
            shas = _shas(val)
            if shas:
                self.sha_de[k] = shas
                for sha in shas:
                    self.sha.setdefault(sha, set()).add(k)

    def _poser(self, t, i, v, val):
        k = (t, str(i))
        if not isinstance(v, dict):   # suppression : projet gardé pour ne transmettre la suppression qu'aux postes qui le voyaient
            self.tombes[k] = self.proj[k] if k in self.proj else ("?" if t in self.tables_projet else None)
        else:
            self.tombes.pop(k, None)
        self._oter(k)
        self._annexes(t, i, v, val)
        if not isinstance(v, dict):
            return
        p, s, parents = self._extraire(t, i, v)
        if not p:
            for pt, pid in parents:
                if pid and (pt, pid) in self.proj:
                    p = self.proj[(pt, pid)]
                    break
        if p:
            self._attacher(k, p)
        if s:
            self.staff[k] = s
            if p:
                d = self.saisies[t].setdefault(s, {})
                d[p] = d.get(p, 0) + 1
        if t == "projectmember":
            self.membres[str(i)] = (p, _sg_s(v.get("RESPCONTACT_ID")), _sg_s(v.get("CONTACT_ID")))

    def _attacher(self, k, p):
        """la fiche k est à l'affaire p ; celles qu'elle désigne et qui n'en ont pas encore la suivent"""
        self.proj[k] = p
        self.tables_projet.add(k[0])
        for cible in self.designe.get(k, ()):
            if cible not in self.proj:
                self._attacher(cible, p)

    def _oter(self, k):
        p = self.proj.pop(k, None)
        s = self.staff.pop(k, None)
        d = self.saisies[k[0]].get(s) if s and p else None
        if d and p in d:
            d[p] -= 1
            if d[p] <= 0:
                del d[p]
        if k[0] == "projectmember":
            self.membres.pop(k[1], None)

    def construire(self, c):
        with _wlock:   # séquence lue hors d'une écriture en cours (commit puis maj se font sous _wlock) ; jamais sous self.lock
            seq = cur_seq(c)
        with self.lock:
            if self.pret and self.seq is not None and self.seq >= seq:
                return
            self.proj, self.staff, self.membres = {}, {}, {}
            self.saisies = {"timelog": {}, "projectcost": {}}   # {collection: {collaborateur: {projet: nombre}}}
            self.personnel, self.internes, self.sha, self.sha_de = {}, set(), {}, {}
            self.designe, self.designants = {}, {}   # SG_DESIGNE : {fiche: celles qu'elle désigne}, et l'inverse
            if not self.pret:
                self.tombes = {}
            rows = []
            for t, i, val in c.execute("SELECT t, id, val FROM rec WHERE val IS NOT NULL"):
                try:
                    v = json.loads(val)
                except ValueError:
                    continue
                if isinstance(v, dict):
                    self._annexes(t, i, v, val)
                    p, s, parents = self._extraire(t, i, v)
                    rows.append((t, i, p, s, parents, (_sg_s(v.get("RESPCONTACT_ID")), _sg_s(v.get("CONTACT_ID"))) if t == "projectmember" else None))
            attente = []
            for t, i, p, s, parents, m in rows:   # 1er passage : rattachements directs
                if p:
                    self.proj[(t, str(i))] = p
                else:
                    attente.append((t, i, parents + tuple(sorted(self.designants.get((t, str(i)), ())))))   # toutes les fiches sont lues
            for _ in range(4):                     # parents en cascade (phase → phase partielle → …)
                reste = []
                for t, i, parents in attente:
                    q = next((self.proj[(pt, pid)] for pt, pid in parents if pid and (pt, pid) in self.proj), None)
                    if q:
                        self.proj[(t, str(i))] = q
                    else:
                        reste.append((t, i, parents))
                if len(reste) == len(attente):
                    break
                attente = reste
            self.tables_projet = {t for t, _ in self.proj}
            for t, i, p, s, parents, m in rows:
                k = (t, str(i))
                if s:
                    self.staff[k] = s
                    if k in self.proj:
                        d = self.saisies[t].setdefault(s, {})
                        d[self.proj[k]] = d.get(self.proj[k], 0) + 1
                if m is not None:
                    self.membres[str(i)] = (self.proj.get(k), m[0], m[1])
            self.pret, self.seq = True, seq

    def maj(self, c, ecrits, seq):
        """ecrits = [(t, id, valeur JSON écrite ou None)] du commit de séquence seq."""
        with self.lock:
            if not self.pret:
                return
            if self.seq is not None and seq > self.seq + 1:   # écriture d'un autre processus entre-temps : reconstruction
                self.pret = False
                return
            lus = []
            for t, i, val in ecrits:
                try:
                    v = json.loads(val) if val else None
                except ValueError:
                    v = None
                self._poser(t, str(i), v, val)
                lus.append((t, str(i), v, val))
            for _ in range(4):   # enfant écrit avant son parent dans le même envoi : rattaché une fois le parent posé (cascade)
                reste = [x for x in lus if isinstance(x[2], dict) and (x[0], x[1]) not in self.proj
                         and any((pt, pid) in self.proj for pt, pid in self._extraire(*x[:3])[2])]
                if not reste:
                    break
                for x in reste:
                    self._poser(*x)
            self.seq = max(seq, self.seq or 0)

    def projet(self, c, t, i):
        self.construire(c)
        return self.proj.get((t, str(i)))

    def projet_de(self, c, t, i, v, envoi=None):
        """projet d'un enregistrement (valeur à écrire) sans l'enregistrer ; envoi (projets_envoi) : parents écrits dans le même envoi"""
        self.construire(c)
        if not isinstance(v, dict):
            return None
        p, s, parents = self._extraire(t, i, v)
        if p:
            return p
        for pt, pid in parents:
            q = (envoi or {}).get((pt, pid)) or self.proj.get((pt, pid)) if pid else None
            if q:
                return q
        return None

    def projets_envoi(self, c, ops):
        """{(collection, identifiant): projet} des enregistrements que cet envoi écrit, parents en cascade compris (séance créée avec sa
        série, ses participants et ses points) : un enfant suit son parent tel qu'il sera après l'envoi. Chaque opération reste jugée
        pour elle-même : le parent aussi doit être permis."""
        ecrits, out = [(op.get("t"), str(op.get("id")), op.get("val")) for op in ops if isinstance(op.get("val"), dict)], {}
        for _ in range(5):
            avant = dict(out)
            for t, i, v in ecrits:
                p = self.projet_de(c, t, i, v, out)
                if p:
                    out[(t, i)] = p
            if out == avant:
                break
        return out


SG_IDX = _SgIndex()
_sg_ctx_cache = {}


def _sg_lignes(c, t):
    for i, val in c.execute("SELECT id, val FROM rec WHERE t=? AND val IS NOT NULL", (t,)):
        try:
            v = json.loads(val)
        except ValueError:
            continue
        if isinstance(v, dict):
            yield str(i), v


def sg_droits_roles(c):
    """{profil: droits} en vigueur (défauts + réglages enregistrés, niveaux inconnus ignorés)"""
    out = {p: dict(d) for p, d in SG_DEFAUTS.items()}
    for p in out:
        r = ch08_rec(c, "sgacces", "role:" + p) or {}
        for k, n in (r.get("DROITS") or {}).items():
            if k in SG_DROITS and n in SG_DROITS[k]:
                out[p][k] = n
    return out


SG_AUCUN = {"profil": "aucun", "droits": {k: v[0] for k, v in SG_DROITS.items()}, "user": {}, "userid": "", "staffs": set(),
            "personnes": set(), "entites": set(), "voir": set(), "modif": set(), "heures_p": frozenset(), "saisie_p": frozenset(), "internes": frozenset(), "personnel": {}, "seq": None, "kv": 0}   # ouverture de session active sans session : rien n'est servi ni écrit


def sg_profil_de(c, u):
    """Profil d'un compte : celui enregistré par l'administrateur (sgacces), sinon administrateur seulement si ses fonctions lui donnent
    « superadmin » ou « gestion des utilisateurs » (jeux de privilèges réels ; base sans jeux : collaborateur), sinon collaborateur."""
    p = ch08_profil(c, u)
    if p:
        return p
    return "admin" if (ch08_can(c, u, "superadmin", auth=True) or ch08_can(c, u, "userAdmin", auth=True)) else "collab"


def _sg_entites(c, contacts):
    """entités (contactowner : naissance, n° AVS, comptes bancaires) de ces contacts ; une fiche « staff » désigne un CONTACT (PERSON_ID)"""
    return {_sg_s((ch08_rec(c, "contact", x) or {}).get("CONTACTOWNER_ID")) for x in contacts if x} - {None}


SG_T_AUTOUR = {"appuser_staff", "stafftargettime", "staffprojecttime"}   # collections dont une fiche peut arriver sans affaire : le compte relié à une personne
SG_AUTOUR = ("staffs", "personnes", "internes", "personnel")   # contexte d'un compte, hors ses projets et ses droits, dont dépendent sg_garder et sg_reduire


def _sg_perimetre(c, uid, ctx, seq):
    """Note le périmètre d'un compte quand il change (affaire attribuée ou retirée ; fiche de collaborateur reliée, adresse privée d'un collègue, affaire
    interne : SG_AUTOUR) : la page ouverte, elle, ne connaît que sa version, et les fiches concernées n'ont pas changé. Ligne {seq : version de la base,
    projets : [visibles, saisie_p, SG_AUTOUR], kv : version à laquelle ses données Facturation lui sont relues, si ses projets ont changé}.
    → kv (0 : rien n'a changé depuis la première visite) ; None si une version plus récente est déjà notée (contexte à refaire)."""
    projets = [None if ctx["voir"] is None else sorted(ctx["voir"]), sorted(ctx["saisie_p"])]
    etat = js(projets + [{"staffs": sorted(ctx["staffs"]), "personnes": sorted(ctx["personnes"]), "internes": sorted(ctx["internes"]),
                          "personnel": dict(sorted(ctx["personnel"].items()))}])
    lire = lambda: c.execute("SELECT kv, projets FROM perimetre WHERE appuser_id=? AND seq<=? ORDER BY seq DESC LIMIT 1", (uid, seq)).fetchone()
    r = lire()
    if r and r[1] == etat:
        return r[0]
    with _wlock:
        r = lire()
        if r and r[1] == etat:
            return r[0]
        if c.execute("SELECT 1 FROM perimetre WHERE appuser_id=? AND seq>?", (uid, seq)).fetchone():
            return None
        kv = 0 if not r else r[0] if json.loads(r[1])[:2] == projets else _kv_version(c)
        c.execute("INSERT OR REPLACE INTO perimetre VALUES(?,?,?,?)", (uid, seq, kv, etat))
        c.execute("DELETE FROM perimetre WHERE appuser_id=? AND seq NOT IN (SELECT seq FROM perimetre WHERE appuser_id=? ORDER BY seq DESC LIMIT 200)", (uid, uid))
        c.commit()
        return kv


SG_CHAMPS_LECTURE = ("STAFF_ID", "CONTACTOWNER_ID", "DOSSIER", "NOM", "TYPE_DOC")   # champs d'une fiche, en plus de son affaire, dont dépend sg_garder


def _sg_rattachement(t, v, p):
    """ce dont dépend la lecture de la fiche v, à l'affaire p : [affaire, champs SG_CHAMPS_LECTURE]"""
    return [p, {k: v[k] for k in SG_CHAMPS_LECTURE if _sg_s(v.get(k))}]


def _sg_noter_rattachements(c, ops, envoi, seq):
    """Fiches que cet envoi (version seq) fait passer à une autre affaire, à un autre collaborateur, à un autre genre de fichier : leur état d'avant
    est gardé. Une page ouverte qui les avait reçues, et à qui elles sont cachées maintenant, saura les retirer (sg_contexte_avant)."""
    n = 0
    for op in ops:
        t, i, v = op["t"], str(op["id"]), op.get("val")
        old = ch08_rec(c, t, i) if isinstance(v, dict) else None
        if not isinstance(old, dict):
            continue
        avant = _sg_rattachement(t, old, SG_IDX.proj.get((t, i)))
        if js(avant) != js(_sg_rattachement(t, v, envoi.get((t, i)))):
            c.execute("INSERT OR IGNORE INTO rattachement VALUES(?,?,?,?)", (t, i, seq, js(avant)))
            n += 1
    if n:
        c.execute("DELETE FROM rattachement WHERE seq < (SELECT seq FROM rattachement ORDER BY seq DESC LIMIT 1 OFFSET 20000)")


def sg_contexte(h, c):
    """Profil de la session : None = administrateur (ou base d'essai du Mac sans mot de passe) : aucun filtrage ; sinon dict
    {profil, droits, user, staffs, personnes (ses contacts), entites (celles de ces contacts), equipe (projets qui lui sont attribués), voir
    (projets visibles), modif (projets modifiables ; None = tous), internes et personnel (_SgIndex), seq (version de la base à laquelle tout cela vaut), kv (_sg_perimetre)}."""
    if not ch08_auth_on(c):
        return None
    s = getattr(h, "ch08_user", None)
    if not s:
        return SG_AUCUN
    u = s["user"]
    uid = str(u.get("ID"))
    while True:
        seq = cur_seq(c)
        hit = _sg_ctx_cache.get(uid)
        if hit and hit[0] == seq:
            return hit[1]
        ctx = _sg_contexte(c, u)
        if cur_seq(c) != seq:
            continue   # base modifiée pendant la lecture : le périmètre doit être celui d'une version précise
        if ctx is not None:
            ctx["seq"], ctx["kv"] = seq, _sg_perimetre(c, uid, ctx, seq)
            if ctx["kv"] is None:
                continue
        _sg_ctx_cache[uid] = (seq, ctx)
        return ctx


def _sg_contexte(c, u):
    uid, profil = str(u.get("ID")), sg_profil_de(c, u)
    if profil in ("admin", "concepteur"):   # concepteur (04.12.2026) : droits de l'administrateur + chapitre Proposition (app)
        return None
    droits = sg_droits_roles(c)[profil]
    staffs = {_sg_s(v.get("STAFFS_ID")) for _, v in _sg_lignes(c, "appuser_staff") if _sg_s(v.get("APPUSER_ID")) == uid} - {None}
    personnes = set()
    for sid in staffs:
        st = ch08_rec(c, "staff", sid) or {}
        personnes |= {x for x in (_sg_s(st.get("PERSON_ID")),) if x}   # numéros de contacts (comme RESPCONTACT_ID d'un intervenant)
    SG_IDX.construire(c)
    with SG_IDX.lock:
        equipe = {p for p, resp, ct in SG_IDX.membres.values() if p and ((resp and resp in personnes) or (ct and ct in personnes))}
        internes, personnel = frozenset(SG_IDX.internes), dict(SG_IDX.personnel)
        heures, frais = (set().union(*(SG_IDX.saisies[t].get(sid, {}) for sid in staffs)) for t in ("timelog", "projectcost"))   # projets où il a saisi
    # ⚠ JUMELLE de sgMesProjets / sgProjetsAssignes / sgProjetModifiable (subgestion3/sg3_plus.js) : les modifier ensemble.
    # « ses projets » : chef de projet = équipe + projets où il a saisi des heures (sgMesProjets de la page) ; collaborateur = équipe du
    # projet seulement (sgProjetsAssignes, 18.10.2026 ; aligné le 09.12.2026). Projets où il a des heures ou des notes de frais sans qu'ils
    # soient visibles : seulement le projet et sa configuration de saisie (saisie_p, SG_T_SAISIE), pour lire et corriger ses propres
    # inscriptions. Écrire des HEURES y demande d'en avoir déjà (heures_p) : des heures rouvriraient le projet au chef de projet.
    siens = equipe if profil == "collab" else equipe | heures
    voir = None if droits["projets_voir"] == "tous" else siens
    # « modifiables : tous » avec « visibles : les siens » : ceux qu'il voit, et ceux qu'il crée (sg_refus_ecriture) ; sinon il entrerait de
    # lui-même dans l'équipe d'une affaire cachée, et en lirait tout
    modif = None if droits["projets_modifier"] == "tous" else (siens if droits["projets_modifier"] == "siens" else set())
    if voir is not None:
        modif = voir if modif is None else modif & voir
    heures_p, saisie_p = (frozenset(x - voir) if voir is not None else frozenset() for x in (heures, heures | frais))
    return {"profil": profil, "droits": droits, "user": u, "userid": str(u.get("USERID") or ""), "staffs": staffs,
            "personnes": personnes, "entites": _sg_entites(c, personnes), "equipe": equipe, "voir": voir, "modif": modif, "heures_p": heures_p, "saisie_p": saisie_p,
            "internes": internes, "personnel": personnel}


def sg_niv(ctx, k, niveau):
    """droit k au moins au niveau donné"""
    n = SG_DROITS[k]
    return n.index(ctx["droits"][k]) >= n.index(niveau)


def sg_salaires(ctx):   # ⚠ JUMELLE de sgSalairesVisibles (subgestion3/sg3_plus.js) : les modifier ensemble
    """Montants liés aux salaires (taux internes, coût de revient, marge, contrats de travail, bouclement, commissions d'apport) :
    administrateur et concepteur seulement, quels que soient les droits réglés dans Profils et accès (décision de Paulo, 10.12.2026)."""
    return ctx is None


def sg_bancaire(ctx):   # ⚠ JUMELLE de sgBancaireVisible (subgestion3/sg3_plus.js) : les modifier ensemble
    """Coordonnées bancaires (IBAN des clients, des entreprises et des personnes). Collaborateur : jamais, quels que soient ses droits, ni
    dans le contrôle des coûts, ses PDF, les QR-factures ou Facturation (décision de Paulo, 10.12.2026). Chef de projet : s'il lit les
    factures ou modifie les adresses (Annuaire ▸ Coordonnées bancaires) ; la banque copiée dans les paiements du contrôle des coûts lui
    est toujours servie (ordres et bons de paiement)."""
    return ctx["profil"] != "collab" and (sg_niv(ctx, "factures", "lecture") or sg_niv(ctx, "contacts", "ecriture"))


def _sg_rendre_banque(old, v):
    """remet dans v (écrit par un collaborateur) les coordonnées bancaires de old qu'il n'a pas reçues ; éléments d'une liste reconnus par « id »"""
    if isinstance(old, dict) and isinstance(v, dict):
        for k, y in old.items():
            if k in SG_BANQUE_CLES:
                v[k] = y
            elif k in v and k not in SG_COCO_LISTES:
                _sg_rendre_banque(y, v[k])
    elif isinstance(old, list) and isinstance(v, list):
        par_id = {str(y["id"]): y for y in old if isinstance(y, dict) and y.get("id") is not None}
        for y in v:
            if isinstance(y, dict) and str(y.get("id")) in par_id:
                _sg_rendre_banque(par_id[str(y["id"])], y)


def _sg_sans_banque(x):
    """copie d'une valeur JSON sans les coordonnées bancaires copiées dans un document (clés SG_BANQUE_CLES, à tous les niveaux)"""
    if isinstance(x, dict):
        return {k: y if k in SG_COCO_LISTES else _sg_sans_banque(y) for k, y in x.items() if k not in SG_BANQUE_CLES}
    if isinstance(x, list):
        return [_sg_sans_banque(y) for y in x]
    return x


# types des fichiers déposés (contrôle des coûts ▸ Documents), reconnus au nom dans cet ordre. ⚠ JUMELLE de FT_MOTS et ftType
# (subgestion3/sg3_coco.js) : les modifier ensemble. Ici, une image est aussi jugée à son nom (la photo d'une facture porte le même IBAN).
SG_FICHIERS_BANQUE = {"factures d'entreprise", "bons et ordres de paiement"}
SG_FICHIERS_MOTS = [(t, re.compile(m, re.I)) for t, m in (
    ("garanties", r"garantie|caution"),
    ("bons et ordres de paiement", r"bons?[ _-]*de[ _-]*paiement|ordres?[ _-]*de[ _-]*paiement|(^|[ _.-])BOP([ _.-]|$)"),
    ("arrêtés de compte", r"arr[êe]t[ée]s?[ _-]*de[ _-]*compte|d[ée]compte[ _-]*final"),
    ("plans", r"(^|[ _.-])plans?([ _.-]|$)|coupe|fa[çc]ade"),
    ("factures d'entreprise", r"facture|situation|acompte|d[ée]compte"))]


def _sg_fichier_bancaire(r):
    """fichier qui porte en principe un compte bancaire : bons et ordres de paiement, factures d'entreprise (dossiers des paiements ; fichiers
    déposés de ces types : type choisi à la main, sinon sous-dossier, sinon nom)"""
    dos = str((r or {}).get("DOSSIER") or "")
    if RE_DOSSIER_BANQUE.search(dos):
        return True
    m = re.search(r"/coco/documents(?:/(.*))?$", dos)
    if not m:
        return False
    nom = _sg_ud.normalize("NFC", str(r.get("NOM") or ""))
    t = str(r.get("TYPE_DOC") or "").strip() or (m.group(1) or "").split("/")[0] or next((t for t, mots in SG_FICHIERS_MOTS if mots.search(nom)), "")
    return _sg_ud.normalize("NFC", t).replace("’", "'").lower() in SG_FICHIERS_BANQUE


def _sg_fichier_droit(ctx, i, r):   # ⚠ JUMELLE de ch03aDossier (DeltaSub.html) et de fichierOk (subgestion3/sg3_essai.js) : les modifier ensemble
    """droit de lire ce fichier déposé d'après son dossier : documents du chantier, contrats et calculs d'honoraires, factures ; les autres : l'affaire"""
    dos = str((r or {}).get("DOSSIER") or i)
    if dos.startswith("Construction/"):
        return sg_niv(ctx, "chantier", "lecture")
    m = re.match(r"ProjectDocuments/Documents/[^/]+/(Contracts|FeeCalculations|Invoices)(/|$)", dos)
    return m is None or sg_niv(ctx, "factures" if m.group(1) == "Invoices" else "contrats", "lecture")


def _sg_adresse_privee(ctx, i):
    """Ce contact est-il l'adresse privée d'un collègue ? None : non (ou « équipe : taux », ou son propre contact) ; sinon « cachee », ou « reduite »
    quand il est aussi le contact de la personne (PERSON_ID) : il porte son nom, que la page affiche partout (équipe, intervenants, procès-verbaux).
    Fiche sans adresse privée à part (HOMECONTACT_ID vide) : le contact de la personne en tient lieu (11.12.2026)."""
    if sg_niv(ctx, "equipe", "taux") or str(i) in ctx["personnes"]:
        return None
    if not any((maison or pers) == str(i) and sid not in ctx["staffs"] for sid, (pers, maison) in ctx["personnel"].items()):
        return None
    return "reduite" if any(pers == str(i) for pers, _ in ctx["personnel"].values()) else "cachee"


def sg_garder(ctx, c, t, i):
    """l'enregistrement (t, i) est-il servi à ce profil ?"""
    if ctx["profil"] == "aucun":
        return False
    if t == "sgacces":
        return str(i).startswith("role:") or str(i) == "couleurs"   # droits des profils, couleurs des PV (lecture) ; affectations : administrateur
    if t in SG_T_SALAIRES and not sg_salaires(ctx):
        return False
    if t in SG_T_CONTRATS and not sg_niv(ctx, "contrats", "lecture"):
        return False
    if t in SG_T_FACTURES and not sg_niv(ctx, "factures", "lecture"):
        return False
    if t in SG_T_CHANTIER and not sg_niv(ctx, "chantier", "lecture"):
        return False
    if t == "appusersignature":   # signature : seulement la sienne (une signature d'un autre servirait à imiter ses documents)
        return str(i) == str(ctx["user"].get("ID"))
    if t == "sganalyse" and not (sg_niv(ctx, "contrats", "lecture") and sg_niv(ctx, "factures", "lecture")):
        return False
    if t in SG_T_BANQUE and not sg_bancaire(ctx):
        return False
    anc = (ctx.get("fiches") or {}).get((t, str(i)))   # contexte d'avant (sg_contexte_avant) : la fiche telle qu'elle était alors
    fiche = lambda: anc[1] if anc else ch08_rec(c, t, i)
    if t == "depotfichier":
        r = fiche()
        if not _sg_fichier_droit(ctx, i, r) or (ctx["profil"] == "collab" and _sg_fichier_bancaire(r)):
            return False
    taux = sg_niv(ctx, "equipe", "taux")
    with SG_IDX.lock:
        if t in ("stafftargettime", "staffprojecttime"):   # heures dues, disponibilités : les siennes ; d'un collègue selon les droits
            sid = None
            r = fiche()
            if r:
                sid = _sg_s(r.get("STAFF_ID"))
            if sid in ctx["staffs"] or taux:
                return True
            return t == "stafftargettime" and sg_niv(ctx, "heures", "projets")   # contrôle des heures du chef de projet : heures prévues
        if t == "contact" and _sg_adresse_privee(ctx, i) == "cachee":
            return False
        if t == "bankaccount" and not taux:   # compte bancaire d'un collègue
            r = fiche()
            own = _sg_s((r or {}).get("CONTACTOWNER_ID"))
            if own and own not in ctx["entites"] and own in _sg_entites(c, {pers for pers, _ in ctx["personnel"].values()}):
                return False
        p = anc[0] if anc else SG_IDX.proj.get((t, str(i)))
        if t in ("timelog", "projectcost"):
            s = _sg_s(anc[1].get("STAFF_ID")) if anc else SG_IDX.staff.get((t, str(i)))
            if s and s in ctx["staffs"]:
                return True   # ses heures, ses frais : toujours
            d = ctx["droits"]["heures" if t == "timelog" else "frais"]
            if d in ("toutes", "tous"):
                return True
            if d in ("siennes", "siens"):
                return False
            if p is None or p in ctx["internes"]:   # sans projet (vacances) ou affaire interne (absences, maladie, formation…) : jamais celles des collègues
                return False
    if p is None:
        return True           # donnée générale (adresses, modèles, réglages…)
    if ctx["voir"] is None or p in ctx["voir"]:
        return True
    return p in ctx["saisie_p"] and t in SG_T_SAISIE   # projet où il a des heures ou des frais sans en être : de quoi lire et corriger les siens


SG_T_REDUITES = {"appuser", "staff", "stafftargettime", "contactowner", "contact"} | set(SG_T_COUTS) | SG_T_BANQUE_DOC   # tables dont sg_reduire retire des champs (sg_completer les rétablit)


def sg_reduire(ctx, c, t, i, val):
    """Valeur servie à ce profil : champs personnels d'un collègue et coûts horaires retirés (texte JSON), sinon True (telle quelle)."""
    if t not in SG_T_REDUITES:
        return True
    if t in SG_T_BANQUE_DOC and ctx["profil"] != "collab":
        return True
    if t == "contactowner" and '"SOCIALSECURITYNUMBER"' not in val and '"BIRTHDAY"' not in val:
        return True
    if t == "contact" and _sg_adresse_privee(ctx, i) != "reduite":
        return True
    try:
        v = json.loads(val)
    except ValueError:
        return True
    if not isinstance(v, dict):
        return True
    if t == "appuser":
        if str(i) == str(ctx["user"].get("ID")):
            return True
        x = {k: v[k] for k in SG_APPUSER_VU if k in v}
    elif t in SG_T_BANQUE_DOC:
        x = _sg_sans_banque(v)
        return js(x) if x != v else True
    elif t == "contact":
        x = {k: y for k, y in v.items() if k in SG_CONTACT_VU}
    elif t in SG_T_COUTS:
        x = {k: y for k, y in v.items() if k not in SG_T_COUTS[t] or sg_salaires(ctx)}
    elif t == "staff":
        if str(i) in ctx["staffs"] or sg_niv(ctx, "equipe", "taux"):
            return True
        x = {k: y for k, y in v.items() if k not in SG_T_PERSO_STAFF}
    elif t == "stafftargettime":
        if _sg_s(v.get("STAFF_ID")) in ctx["staffs"] or sg_niv(ctx, "equipe", "taux"):
            return True
        x = {k: y for k, y in v.items() if k not in SG_T_PERSO_CIBLE}
    else:
        if str(i) in ctx["entites"] or (sg_niv(ctx, "equipe", "taux") and sg_niv(ctx, "reglages", "oui")):
            return True
        x = {k: y for k, y in v.items() if k not in SG_T_PERSO_OWNER}
    return js(x) if len(x) != len(v) else True


def sg_completer(ctx, c, ops):
    """Écriture d'un profil filtré : les champs que sg_reduire lui retire (date de naissance, n° AVS, soldes de vacances, report
    d'heures sup., remarques, champs d'un compte) gardent leur valeur en base. Le poste renvoie l'objet entier tel qu'il l'a reçu
    (sans ces champs, ou avec null si un formulaire les a lus) : sans ce complément, modifier un téléphone effacerait la date de
    naissance. Les champs cachés ne sont jamais modifiés par ce profil ; une création (aucune valeur en base) est écrite telle quelle.
    Appelé sous le verrou d'écriture de commit (valeur en base lue juste avant l'écriture)."""
    if ctx is None:
        return
    for op in ops:
        t, v = op.get("t"), op.get("val")
        if t not in SG_T_REDUITES or not isinstance(v, dict):
            continue
        i = str(op.get("id"))
        row = c.execute("SELECT val FROM rec WHERE t=? AND id=?", (t, i)).fetchone()
        if not row or not row[0]:
            continue
        g = sg_reduire(ctx, c, t, i, row[0])
        if not isinstance(g, str):
            continue
        try:
            old, vu = json.loads(row[0]), json.loads(g)
        except ValueError:
            continue
        if t in SG_T_BANQUE_DOC:
            _sg_rendre_banque(old, v)
            continue
        for k in old:
            if k not in vu:
                v[k] = old[k]


def sg_tombe(ctx, c, t, i):
    """suppression transmise à ce profil ? Projet connu au moment de la suppression : selon le périmètre ; donnée générale : oui ;
    inconnu (suppression d'avant le démarrage, base remplacée) : seulement pour un identifiant numérique (aucun nom de fichier ni libellé)."""
    if ctx["profil"] == "aucun":
        return False
    with SG_IDX.lock:
        k = (t, str(i))
        p = SG_IDX.tombes[k] if k in SG_IDX.tombes else ("?" if t in SG_IDX.tables_projet or t == "depotfichier" else None)
    if p is None:
        return True
    if p == "?":
        return bool(re.fullmatch(r"-?\d{1,18}", str(i)))
    return ctx["voir"] is None or p in ctx["voir"] or (p in ctx["saisie_p"] and t in SG_T_SAISIE | {"timelog", "projectcost"})


def sg_contexte_avant(ctx, c, since):
    """contexte de ce compte à la version « since » (celle de sa page) : son périmètre d'alors (_sg_perimetre), et « fiches » {(collection, identifiant): _sg_rattachement}
    de celles dont la lecture en a changé depuis ; None si rien de cela n'a changé, ou inconnu"""
    if ctx is None or ctx["profil"] == "aucun":
        return None
    r = c.execute("SELECT projets FROM perimetre WHERE appuser_id=? AND seq<=? ORDER BY seq DESC LIMIT 1", (str(ctx["user"].get("ID")), since)).fetchone()
    if not r:
        return None
    voir, saisie, *autour = json.loads(r[0])   # ligne d'avant le 11.12.2026 : projets seulement
    if (voir is None) != (ctx["voir"] is None):   # « tous les projets » : droits changés, la page se recharge d'elle-même
        return None
    avant = dict(ctx, voir=None if voir is None else set(voir), saisie_p=frozenset(saisie),   # fiches : l'état le plus ancien depuis « since »
                 fiches={(t, i): json.loads(e) for t, i, e in c.execute("SELECT t, id, etat FROM rattachement WHERE seq>? ORDER BY seq DESC", (since,))})
    if autour:
        avant.update({k: set(autour[0][k]) for k in ("staffs", "personnes", "internes")},
                     personnel={sid: tuple(x) for sid, x in autour[0]["personnel"].items()}, entites=_sg_entites(c, autour[0]["personnes"]))
    return avant if avant["fiches"] or any(avant[k] != ctx[k] for k in ("voir", "saisie_p") + SG_AUTOUR) else None


def sg_filtre_dump(ctx, c, avant=None):
    """filtre de dump_json pour ce profil ; avant : sg_contexte_avant"""
    if ctx is None:
        return None
    SG_IDX.construire(c)

    def garder(t, i, val):
        if val is None:
            return sg_tombe(ctx, c, t, i) or (avant is not None and (sg_garder(avant, c, t, i) if (t, str(i)) in avant["fiches"] else sg_tombe(avant, c, t, i)))
        if not sg_garder(ctx, c, t, i):
            return SG_RETIRE if avant is not None and sg_garder(avant, c, t, i) else False
        return sg_reduire(ctx, c, t, i, val)
    return garder


def sg_entrees(ctx, c, avant, since):
    """Enregistrements qui n'ont pas changé depuis « since » (version de la page), mais que le périmètre d'alors (avant) et celui d'aujourd'hui ne montrent
    pas de la même façon : à lui donner, ou à lui retirer (None), avec leur vraie version → [(t, id, valeur réduite ou None, seq)] pour dump_json."""
    if avant is None:
        return []
    ecart = {k: set(ctx[k] or ()) ^ set(avant[k] or ()) for k in ("voir", "saisie_p", "staffs", "personnes", "internes", "entites")}
    with SG_IDX.lock:
        cles = {k for k, p in SG_IDX.proj.items() if p in ecart["voir"] or p in ecart["saisie_p"] or (p in ecart["internes"] and k[0] in ("timelog", "projectcost"))}
        cles |= {k for k, s in SG_IDX.staff.items() if s in ecart["staffs"]}
    if any(avant[k] != ctx[k] for k in ("staffs", "personnes", "personnel")):   # ce qui touche au personnel : peu de fiches, toutes relues
        cles |= {("staff", s) for s in ecart["staffs"]} | {("contactowner", e) for e in ecart["entites"]}
        cles |= {("contact", x) for x in ecart["personnes"].union(*ctx["personnel"].values(), *avant["personnel"].values()) if x}
        cles |= set(c.execute("SELECT t, id FROM rec WHERE t IN ('stafftargettime','staffprojecttime','bankaccount') AND val IS NOT NULL"))
    out = []
    for t, i in cles:
        vu, vu_avant = sg_garder(ctx, c, t, i), sg_garder(avant, c, t, i)
        if vu == vu_avant and not (vu and t in SG_T_REDUITES):
            continue
        r = c.execute("SELECT val, seq FROM rec WHERE t=? AND id=?", (t, i)).fetchone()
        if r and r[0] is not None and r[1] <= since:
            g = sg_reduire(ctx, c, t, i, r[0]) if vu else None
            if not vu_avant or g != sg_reduire(avant, c, t, i, r[0]):
                out.append((t, i, r[0] if g is True else g, r[1]))
    return out


def sg_valeur_vue(ctx, c, t, i, v):
    """valeur d'un enregistrement (objet) telle que ce profil peut la voir (conflit 409, …) : None si elle lui est cachée"""
    if ctx is None or v is None:
        return v
    SG_IDX.construire(c)
    if not sg_garder(ctx, c, t, str(i)):
        return None
    r = sg_reduire(ctx, c, t, str(i), js(v))
    return json.loads(r) if isinstance(r, str) else v


_sg_kv_sha = {"ver": None, "d": {}}


def sg_sha_permis(ctx, c, sha):
    """contenu du dépôt lisible par ce profil : empreinte citée par un enregistrement qu'il voit, par une donnée Facturation qu'il
    peut lire, ou fichier qu'il a lui-même déposé. Administrateur : tout."""
    if ctx is None:
        return True
    if ctx["profil"] == "aucun":
        return False
    SG_IDX.construire(c)
    with SG_IDX.lock:
        refs = list(SG_IDX.sha.get(sha, ()))
    if any(sg_garder(ctx, c, t, i) for t, i in refs):
        return True
    if c.execute("SELECT 1 FROM depot_auteur WHERE sha=? AND appuser_id=?", (sha, str(ctx["user"].get("ID")))).fetchone():
        return True
    r0 = c.execute("SELECT value FROM meta WHERE name='kvseq'").fetchone()
    ver = r0[0] if r0 else "0"
    if _sg_kv_sha["ver"] != ver:
        d = {}
        for k, v in c.execute("SELECT k, v FROM kv WHERE v IS NOT NULL"):
            for x in _shas(v):
                d.setdefault(x, set()).add(k)
        _sg_kv_sha.update(ver=ver, d=d)
    return any(sg_kv_lire(ctx, c, {k: {"v": None, "ver": 0}}) for k in _sg_kv_sha["d"].get(sha, ()))


def sg_depot_ok(ctx):
    """dépôt de fichiers (contenus) : droit « documents : dépôt »"""
    return ctx is None or (ctx["profil"] != "aucun" and sg_niv(ctx, "documents", "depot"))


from collections import namedtuple as _sg_nt
_SgEtat = _sg_nt("_SgEtat", "champ droit_controle droit_profil tout libelle marques")   # champ d'état, droit de contrôle des fonctions du
#   compte (ch08_can), droit du profil SUBGestion (sg_niv), niveau « tout » de ce droit du profil, libellé, marques de facturation posées par
#   le contrôle seulement (« facturable » d'une note de frais : case de la fenêtre de saisie, donc à l'auteur)
SG_ETAT = {
    "timelog": _SgEtat("TIMELOGSTATECODE", "projectTime", "heures", "toutes", "heures", ("ISCHARGEABLE", "ISCHARGED", "CHARGEDDATE")),
    "projectcost": _SgEtat("PROJECTCOSTSTATECODE", "projectCosts", "frais", "tous", "notes de frais", ("ISCHARGED", "CHARGEDDATE", "ISREFUNDED")),
}


def _sg_etat(x):
    try:
        return int(x or 0)
    except (TypeError, ValueError):
        return -1


def sg_controleur(ctx, c, t, ps):   # ⚠ JUMELLE de sgControleLigne (subgestion3/sg3_plus.js) : les modifier ensemble
    """Peut approuver, refuser, réinitialiser (ou modifier une fois approuvées) les heures / notes de frais de ces projets, les siennes comme
    celles des collègues : profil autre que collaborateur, droit du profil « de ses projets » au moins, droit de contrôle des fonctions du
    compte (analyse des heures / frais de l'affaire), puis « toutes » ou, sinon, un projet au moins et tous dans le périmètre (une
    inscription sans projet — vacances — est donc réservée à « toutes »). L'administrateur (contexte None) n'arrive pas ici : tout lui est
    permis. Règle unique de la page : sgControleLigne, appelée par l'analyse des heures (ecritLigne) et la feuille d'heures
    (hsLigneControle) ; l'analyse des heures refuse en plus les périodes bloquées. Inscriptions non servies au profil : refusées par sg_refus_ecriture."""
    e = SG_ETAT[t]
    if ctx["profil"] == "collab" or not sg_niv(ctx, e.droit_profil, "projets") or not ch08_can(c, ctx["user"], e.droit_controle):
        return False
    if ctx["droits"][e.droit_profil] == e.tout:
        return True
    return bool(ps) and (ctx["voir"] is None or all(p in ctx["voir"] for p in ps))


def _sg_seul_controle(t, old, v):
    """modification qui ne touche que l'état et les marques de facturation (approuver, refuser, « facturable », « facturé »)"""
    if not isinstance(old, dict) or not isinstance(v, dict):
        return False
    permis = {SG_ETAT[t].champ, "ISCHARGEABLE", "ISCHARGED", "CHARGEDDATE"}
    return all(old.get(k) == v.get(k) for k in (set(old) | set(v)) - permis)


def sg_refus_etat(ctx, c, t, i, v, ps):
    """État d'une inscription d'heures / d'une note de frais (0 saisi, 1 refusé, 2 corrigé, 3 approuvé) : changé seulement par le contrôle
    (09.12.2026). Sans ce droit : création à l'état « saisi », modification à état inchangé, « refusé » → « corrigé » (la fenêtre de saisie le
    pose quand l'auteur corrige) ; une inscription approuvée n'est plus ni modifiée ni supprimée."""
    champ, nom = SG_ETAT[t].champ, SG_ETAT[t].libelle
    old = ch08_rec(c, t, i)
    e0 = _sg_etat(old.get(champ)) if old else None
    if isinstance(v, dict):
        e1 = _sg_etat(v.get(champ))
        libre = e1 == 0 if old is None else ((e1 == e0 and e0 != 3) or (e0 == 1 and e1 == 2))
    else:
        libre = old is None or e0 != 3
    if libre or sg_controleur(ctx, c, t, ps):
        return None
    if e0 == 3 and (not isinstance(v, dict) or e1 == 3):
        return "%s approuvées : plus modifiables ni supprimables (réservé au contrôle des %s)." % (nom[0].upper() + nom[1:], nom)
    return "Approbation des %s (approuver, refuser, réinitialiser) : réservée au contrôle des %s de l'affaire." % (nom, nom)


def sg_refus_marques(ctx, c, t, i, v, ps):
    """« Facturable », « facturé », « remboursé » : posés par le contrôle. Sans lui, l'auteur n'y touche pas (à la création : ni facturé ni
    remboursé), ne supprime plus une inscription facturée et ne modifie plus une note de frais facturée, comme dans la page."""
    e, old = SG_ETAT[t], ch08_rec(c, t, i)
    if old and old.get("ISCHARGED") and (v is None or t == "projectcost"):
        m = "%s facturées : plus modifiables ni supprimables (réservé au contrôle des %s)." % (e.libelle[0].upper() + e.libelle[1:], e.libelle)
    elif isinstance(v, dict) and any((v.get(k) or 0) != ((old or {}).get(k) or 0) for k in e.marques if old or k != "ISCHARGEABLE"):
        m = "« Facturable », « facturé », « remboursé » : réservés au contrôle des %s de l'affaire." % e.libelle
    else:
        return None
    return None if sg_controleur(ctx, c, t, ps) else m


def _sg_jour(r):
    """jour d'une inscription d'heures (TIMEMONTH : 0 à 11) ; None si l'année, le mois et le jour ne sont pas des entiers qui font une vraie date
    (la page, elle, lit « 0.0 » ou le jour −20 comme un autre jour)"""
    a, m, j = (r.get(k) for k in ("TIMEYEAR", "TIMEMONTH", "TIMEDAY"))
    try:
        return datetime.date(a, m + 1, j) if type(a) is type(m) is type(j) is int else None
    except (ValueError, OverflowError):
        return None


def sg_heures_bloquees(c, r):
    """inscription d'heures dans une période bloquée (« saisie bloquée jusqu'au … » de la fiche du collaborateur) ?
    Date illisible : oui. ⚠ JUMELLE de hsFrozen (DeltaSub.html) et de bloquee (subgestion3/sg3_analyse_heures.js) : les modifier ensemble"""
    st = ch08_rec(c, "staff", _sg_s((r or {}).get("STAFF_ID"))) or {}
    if not st.get("ISTIMELOGFROZEN") or not st.get("TIMELOGFREEZINGDATE"):
        return False
    j = _sg_jour(r)
    return j is None or j.isoformat() <= str(st["TIMELOGFREEZINGDATE"])[:10]


def sg_refus_bloquee(ctx, c, t, i, v, ps):
    """Période bloquée : aucune inscription d'heures n'y entre, n'en sort, n'y change (état compris) — sauf « facturable » et « facturé », posés
    par le contrôle : la facture est faite après la clôture des heures. L'administrateur (contexte None) n'arrive pas ici."""
    if t != "timelog":
        return None
    old = ch08_rec(c, t, i)
    if not any(sg_heures_bloquees(c, r) for r in (old, v) if isinstance(r, dict)):
        return None
    if old and isinstance(v, dict) and all(old.get(k) == v.get(k) for k in set(old) | set(v) if k not in SG_ETAT[t].marques):
        return None   # marques seules : règle de sg_refus_marques
    return "Heures en période bloquée : elles ne sont plus ni saisies, ni modifiées, ni supprimées."


# affaire désignée par l'identifiant d'une fiche : « <projet> » ou « <projet>:… » ; fiche d'un document : « <document> » ou « <document>/… »
SG_ID_PROJET = {"sgfaisa", "sgfaisatexte", "sgsurfaces", "sgcgprojet", "sgplanning", "sgplanningarch", "sgpermis", "sgcontratent"}
SG_ID_DOCUMENT = {"costcontrol": "costcontroldocument", "cocodoc": "costcontroldocument", "costestimate": "costestimatedocument",
                  "costestimatedpdoc": "costestimatedocument", "costplanning": "costplanningdocument", "sgestimdoc": "costplanningdocument",
                  "soumission": "devisdocument", "soumissionhist": "devisdocument"}
RE_DOSSIER_PROJET = re.compile(r"(?:ProjectDocuments/Documents|Construction/(?:Costcontrol|Costestimate|Costplanning|Devis/[^/]+))/([^/]+)(?:/|$)")   # ⚠ JUMELLE de ch03aDossier (DeltaSub.html) : les modifier ensemble


def _sg_projets_designes(c, t, i, v, envoi):
    """affaires que désignent l'identifiant d'une fiche et le dossier d'un fichier déposé : la page range et retrouve par eux, PROJECT_ID ou non ;
    affaires des fiches qu'elle désigne (SG_DESIGNE) : elles lui seraient rattachées"""
    if t in SG_DESIGNE:
        return {SG_IDX.projet(c, *k) for k in _sg_designees(t, v)} - {None}
    if t in SG_ID_PROJET:
        return {i.split(":")[0]}
    if t == "depotfichier":
        chemins = (i, str((v if isinstance(v, dict) else {}).get("DOSSIER") or ""))
        return {m.group(1) for m in map(RE_DOSSIER_PROJET.match, chemins) if m}
    doc = tuple(i.partition(":")[::2]) if t == "sgdocphase" else (SG_ID_DOCUMENT.get(t), i.split("/")[0])
    return {envoi.get(doc) or SG_IDX.projet(c, *doc)} - {None} if doc[0] else set()


def sg_projets_crees(c, ops):
    """identifiants des projets que cet envoi crée"""
    return {str(op.get("id")) for op in ops if op.get("t") == "project" and isinstance(op.get("val"), dict)
            and SG_IDX.projet(c, "project", str(op.get("id"))) is None}


# ── Tâches d'un projet (projecttask) et leurs notes (projecttasknote) : réponse de Paulo du 11.12.2026 (« oui si autorisé par admin ou chef de projet.
# il doit pouvoir aussi créer ses propres tâches »). Administrateur, Concepteur et chef de projet qui peut modifier le projet : tout, dont
# l'autorisation COLLABAUTORISE. Les autres, et toujours le profil collaborateur, sur un projet visible et une tâche dont ils sont le responsable :
# - COLLABAUTORISE : la régler, la rouvrir, y ajouter des notes ;  - PROPRE (leur compte) : en disposer ;  - sinon : lecture seule.
# Réglage : entre « En cours » et « Réglée » seulement ; annulée ou en brouillon (posé par le chef de projet), l'état ne change plus de leur main.
# PROPRE est posé par le serveur seul (sg_tache_auteur), à la création par la personne pour elle-même ; il tombe dès que le responsable ou le projet
# change. « Créé par » (USERNAME, aussi dans les tâches reprises) n'est qu'un texte : il ne donne aucun droit.
SG_TACHE_REGLER = {"PROJECTTASKSTATECODE", "DONEDATE", "ISUNTOUCHED"}
SG_TACHE_TEXTE = SG_TACHE_REGLER | {"SUBJECT", "DESCRIPTION", "DEADLINE", "ISURGENT", "PROJECTTASKPRIORITYCODE"}
SG_TACHE_NEUVE = SG_TACHE_TEXTE | {"ID", "PROJECT_ID", "STAFF_ID", "STARTDATE", "USERNAME", "PROPRE"}
SG_TACHE_LECTURE = "Tâche en lecture seule : pour la régler ou la commenter, demandez à l'administrateur ou au chef de projet de vous y autoriser."
RE_JOUR = re.compile(r"\d{4}-\d{2}-\d{2}")


def sg_tache_droit(ctx, v):   # ⚠ JUMELLE de sgTacheDroit (subgestion3/sg3_plus.js) : les modifier ensemble
    """« propre », « autorisee » ou « lecture » : tâche v (enregistrée) pour un profil qui n'a pas la main sur le projet"""
    p = _sg_s(v.get("PROJECT_ID"))
    if _sg_s(v.get("STAFF_ID")) not in ctx["staffs"] or (ctx["voir"] is not None and p not in ctx["voir"]):
        return "lecture"
    if v.get("PROPRE") and str(v["PROPRE"]) == str(ctx["user"].get("ID")):
        return "propre"
    return "autorisee" if v.get("COLLABAUTORISE") and _sg_etat(v.get("PROJECTTASKSTATECODE")) in (1, 3) else "lecture"


def sg_refus_tache(ctx, c, i, v):   # création : ⚠ JUMELLE de sgTacheCreer (subgestion3/sg3_plus.js) : les modifier ensemble
    """Tâche écrite ou supprimée par un profil qui n'a pas la main sur le projet : message du refus, ou None"""
    old = ch08_rec(c, "projecttask", i)
    if old is None and v is None:
        return None   # déjà supprimée
    if old is None:
        if _sg_s(v.get("PROJECT_ID")) not in ctx["equipe"] or (ctx["voir"] is not None and _sg_s(v.get("PROJECT_ID")) not in ctx["voir"]):
            return "Nouvelle tâche : seulement sur un projet qui vous est attribué."
        if _sg_s(v.get("STAFF_ID")) not in ctx["staffs"]:
            return "Nouvelle tâche : seulement pour vous-même ; une tâche est donnée à un collègue par l'administrateur ou le chef de projet."
        if {k for k in v if v[k] not in (None, "", 0)} - SG_TACHE_NEUVE or _sg_etat(v.get("PROJECTTASKSTATECODE")) != 1 or v.get("DONEDATE"):
            return "Nouvelle tâche : texte, délai, priorité, urgence et notes seulement, à l'état « En cours »."
        change = {k for k in v if k not in ("PROPRE", "USERNAME")}   # remplacés par le serveur (sg_tache_auteur)
    else:
        droit = sg_tache_droit(ctx, old)
        if droit == "lecture":
            return SG_TACHE_LECTURE
        if v is None:
            return None if droit == "propre" else "Suppression d'une tâche reçue : réservée à l'administrateur et au chef de projet."
        change = {k for k in set(old) | set(v) if old.get(k) != v.get(k)}
        if change - (SG_TACHE_TEXTE if droit == "propre" else SG_TACHE_REGLER):
            return "Votre tâche : texte, délai, priorité, urgence, réglage et notes seulement ; ni le responsable, ni le projet." if droit == "propre" \
                else "Tâche reçue : vous pouvez seulement la régler, la rouvrir et y ajouter des notes."
        if "PROJECTTASKSTATECODE" in change:   # ⚠ JUMELLE de « figee » (ptEditCourt, DeltaSub.html) : les modifier ensemble
            if _sg_etat(old.get("PROJECTTASKSTATECODE")) not in (1, 3):
                return "Tâche annulée ou en brouillon : son état est changé par l'administrateur ou le chef de projet."
            if _sg_etat(v.get("PROJECTTASKSTATECODE")) not in (1, 3):
                return "Tâche : « En cours » ou « Réglée » seulement avec votre profil."
    if any(isinstance(v.get(k), (dict, list)) for k in change) or any(v.get(k) and not RE_JOUR.fullmatch(str(v[k])) for k in change & {"DEADLINE", "DONEDATE", "STARTDATE"}):
        return "Tâche : date ou texte illisible."
    return None


def sg_refus_note_tache(ctx, c, i, v, ops):   # ⚠ JUMELLE de ptNotesEditor (DeltaSub.html) : les modifier ensemble
    """Note d'une tâche, profil qui n'a pas la main sur le projet : à son nom, sur une tâche réglable ou à lui, seulement ses notes ; celles des autres
    partent avec sa propre tâche quand il la supprime"""
    old = ch08_rec(c, "projecttasknote", i)
    if old is None and v is None:
        return None
    taches = {str(op.get("id")): op.get("val") for op in ops if op.get("t") == "projecttask"}   # jugées pour elles-mêmes (sg_refus_tache)
    for x in (old, v):
        if x is None:
            continue
        k = str(x.get("PROJECTTASK_ID"))
        t = ch08_rec(c, "projecttask", k)
        if t is None and not isinstance(taches.get(k), dict):
            return SG_TACHE_LECTURE
        if t is not None and sg_tache_droit(ctx, t) == "lecture":
            return SG_TACHE_LECTURE
    if v is None and str(old.get("PROJECTTASK_ID")) in taches and taches[str(old.get("PROJECTTASK_ID"))] is None:
        return None
    if any(str(x.get("OWNER") or "") != ctx["userid"] for x in (old, v) if x is not None):
        return "Notes d'une tâche : vous ne pouvez ajouter, modifier ou supprimer que vos notes, à votre nom."
    return None


def sg_tache_auteur(h, ctx, c, ops):
    """Tâches : auteur établi par le serveur, quel que soit le profil. À la création : « Créé par » = le nom du compte, PROPRE = le compte s'il n'a pas la
    main sur le projet (il n'a pu la créer que pour lui-même). Ensuite : « Créé par » ne change plus ; PROPRE ne vient que de la base et tombe si le
    responsable ou le projet change. Base d'essai sans session : « Créé par » à la création reste celui de la page."""
    u = (getattr(h, "ch08_user", None) or {}).get("user") or {}
    for op in ops:
        v = op.get("val")
        if op.get("t") != "projecttask" or not isinstance(v, dict):
            continue
        old = ch08_rec(c, "projecttask", str(op.get("id")))
        if old is None:
            if u:
                v["USERNAME"] = u.get("NAME") or u.get("USERID") or ""
            p = _sg_s(v.get("PROJECT_ID"))
            garde = u.get("ID") if ctx is not None and p in ctx["equipe"] and _sg_s(v.get("STAFF_ID")) in ctx["staffs"] and not sg_tache_libre(ctx, {p}) else None
        else:
            if old.get("USERNAME") != v.get("USERNAME"):
                v["USERNAME"] = old.get("USERNAME")
            garde = old.get("PROPRE") if all(_sg_s(old.get(k)) == _sg_s(v.get(k)) for k in ("STAFF_ID", "PROJECT_ID")) else None
        if garde:
            v["PROPRE"] = garde
        else:
            v.pop("PROPRE", None)


def sg_tache_libre(ctx, ps):
    """profil qui a la main sur les tâches de ces projets : modifiables, et jamais le collaborateur"""
    return ctx["profil"] != "collab" and (ctx["modif"] is None or all(p in ctx["modif"] for p in ps))


def sg_refus_ecriture(ctx, c, ops):
    """Règles d'écriture du profil (après celles de CH-08) : None = permis, sinon message du premier refus ; ValueError (400) : inscription d'heures
    sans vraie date (la période bloquée en dépend)."""
    if ctx is None:
        return None
    if ctx["profil"] == "aucun":
        return "Session requise."
    envoi = SG_IDX.projets_envoi(c, ops)
    voir, modif = ctx["voir"], ctx["modif"]
    if ctx["droits"]["projets_modifier"] == "tous" and modif is not None:   # projets créés par cet envoi : les siens le temps de l'envoi
        crees = sg_projets_crees(c, ops)
        voir, modif = voir | crees, modif | crees
    dans = lambda ens, ps: ens is None or all(p in ens for p in ps)
    for op in ops:
        t, i, v = op.get("t"), str(op.get("id")), op.get("val")
        if t in SG_T_LIBRES:
            continue
        if t == "setting":   # réglages du bureau ; groupe de modèles par défaut : bibliothèque en écriture
            old = ch08_rec(c, "setting", i) or {}
            noms = {str(old.get("SETTINGNAME") or ""), str((v if isinstance(v, dict) else {}).get("SETTINGNAME") or "")} - {""}
            if sg_niv(ctx, "reglages", "oui") or (noms and all(n.startswith("ds.tplGroup.") for n in noms) and sg_niv(ctx, "bibliotheque", "ecriture")):
                continue
            return "Réglages du bureau : réservés à l'administrateur."
        if t == "documentlock":   # verrou d'ouverture : posé à son nom sur un document visible ; levé par son auteur ou par qui peut modifier le document
            old = ch08_rec(c, "documentlock", i)
            cible = tuple(i.partition(":")[::2])   # « <collection>:<document> » (ch10cKey de la page) : seul repère du document, les champs le répètent
            pdoc = (envoi.get(cible) or SG_IDX.projet(c, *cible)) if cible[0] in SG_T_VERROU else None
            if isinstance(v, dict):
                if str(v.get("USERID") or "") == ctx["userid"] and (str(v.get("T")), str(v.get("DOCUMENT_ID"))) == cible \
                        and pdoc is not None and (voir is None or pdoc in voir) \
                        and (old is None or str(old.get("USERID") or "") == ctx["userid"] or dans(modif, {pdoc})):
                    continue
                return "Verrou d'ouverture : seulement à votre nom, sur un document de vos projets."
            if old is None or str(old.get("USERID") or "") == ctx["userid"] or (pdoc is not None and dans(modif, {pdoc})):
                continue
            return "Verrou d'ouverture d'un autre utilisateur : seul qui peut modifier ce document le lève."
        if t == "sgacces":
            return "Profils et accès : réservé à l'administrateur."
        if t in SG_T_SALAIRES and not sg_salaires(ctx):   # taux internes, contrats de travail, coût de revient, bouclement, commissions d'apport
            return "Données du personnel (contrats, salaires, commissions) : réservées à l'administrateur."
        if t == "svbiblio":   # bibliothèque d'articles des appels d'offres (18.10.2026) : alimentée en écrivant les soumissions
            if sg_niv(ctx, "chantier", "ecriture") or sg_niv(ctx, "bibliotheque", "ecriture"):
                continue
            return "Bibliothèque d'articles des appels d'offres : lecture seule pour votre profil."
        if t == "sgcgmodele":   # modèle du bureau des conditions de l'appel d'offres (07.11.2026, cahier de soumission)
            if sg_niv(ctx, "chantier", "ecriture") or sg_niv(ctx, "bibliotheque", "ecriture"):
                continue
            return "Modèle des conditions de l'appel d'offres : lecture seule pour votre profil."
        p0 = SG_IDX.projet(c, t, i)
        p1 = SG_IDX.projet_de(c, t, i, v, envoi) if v is not None else None
        ps = {p for p in (p0, p1) if p} | _sg_projets_designes(c, t, i, v, envoi)
        if t in ("timelog", "projectcost"):
            if t == "timelog" and isinstance(v, dict) and _sg_jour(v) is None:
                raise ValueError("date de l'inscription d'heures illisible : rien n'est enregistré")
            m = sg_refus_etat(ctx, c, t, i, v, ps) or sg_refus_bloquee(ctx, c, t, i, v, ps) or sg_refus_marques(ctx, c, t, i, v, ps)
            if m:   # approbation, marques de facturation : réservées au contrôle ; période bloquée
                return m
            old = ch08_rec(c, t, i)
            if old is None and v is None:
                continue   # déjà supprimée
            auteurs = {_sg_s(x.get("STAFF_ID")) for x in (old, v) if isinstance(x, dict)} - {None}
            perso = bool(auteurs) and auteurs <= ctx["staffs"]
            if perso and (dans(voir, ps) or ps <= ctx["heures_p" if t == "timelog" else "saisie_p"]):   # les siennes : aussi sur un projet où il en a déjà
                continue
            # celles des collègues : le contrôle seulement, quel que soit le niveau du droit « heures » / « frais » (ce que la personne VOIT) ; jamais
            # une inscription non servie à ce profil (absence d'un collègue sur une affaire interne) ; contenu : projet modifiable, ou « toutes »
            # ⚠ JUMELLE de ecritContenu (subgestion3/sg3_analyse_heures.js) et de sgSaisieProjets (subgestion3/sg3_plus.js) : les modifier ensemble
            cachee = old is not None and not sg_garder(ctx, c, t, i)
            if not cachee and sg_controleur(ctx, c, t, ps) and (ctx["droits"][SG_ETAT[t].droit_profil] == SG_ETAT[t].tout or dans(modif, ps)
                                                                or _sg_seul_controle(t, old, v)):
                continue
            if perso:   # ses propres inscriptions : le motif du refus est le projet
                return ("Heures" if t == "timelog" else "Frais") + " : ce projet n'est pas dans vos projets, saisie impossible."
            return "Vous ne pouvez saisir que vos propres " + ("heures." if t == "timelog" else "frais.")
        if t == "staff" and i in ctx["staffs"] and isinstance(v, dict):   # « Taguer les heures » : ses heures déclarées complètes jusqu'à une date
            old = ch08_rec(c, t, i) or {}
            if {k for k in set(old) | set(v) if old.get(k) != v.get(k)} <= {"TIMELOGCOMPLETEDDATE"}:
                continue
        if t == "depotfichier":
            if ctx["profil"] == "collab" and isinstance(v, dict) and any(RE_DOSSIER_BANQUE.search(x) for x in (i, str(v.get("DOSSIER") or ""))):
                return "Bons, ordres de paiement et factures d'entreprise du contrôle des coûts : dépôt non permis avec votre profil."
            if sg_niv(ctx, "documents", "depot") and ps and dans(voir, ps) and (not isinstance(v, dict) or _sg_fichier_droit(ctx, i, v)):
                if ch08_rec(c, t, i) is None or sg_garder(ctx, c, t, i):
                    continue
                return "Un fichier de ce nom existe déjà parmi les documents réservés (paiements, factures d'entreprise) : choisissez un autre nom."
            return "Dépôt de documents non permis pour ce projet."
        if t in ("sgfaisa", "sgfaisatexte"):   # Parcelle & règlements (faisabilité, 20.10.2026) : même règle que le dépôt de documents
            if sg_niv(ctx, "documents", "depot") and ps and dans(voir, ps):
                continue
            return "Analyse de faisabilité (parcelle, règlements, contraintes) : écriture non permise pour ce projet avec votre profil."
        if t in SG_T_CHANTIER:   # ⚠ JUMELLE de sgChantierModifiable (sg3_plus.js) : les modifier ensemble
            if not sg_niv(ctx, "chantier", "ecriture"):
                return "Chantier (descriptifs, devis, coûts) : lecture seule pour votre profil."
            if dans(modif, ps):
                continue
            return "Chantier (descriptifs, devis, coûts) : ce projet n'est pas modifiable avec votre profil (droit « Projets modifiables » de Profils et accès)."
        if t in SG_T_CONTRATS or t in SG_T_FACTURES:
            k = "contrats" if t in SG_T_CONTRATS else "factures"
            if sg_niv(ctx, k, "edition") and dans(modif, ps):
                continue
            return "Honoraires et facturation du moteur : réservés à l'administrateur (utilisez Facturation)."
        if t == "project":
            if p0 is None and v is not None:   # nouveau projet
                if ctx["droits"]["projets_modifier"] == "tous":
                    continue
                return "Création de projets : réservée à l'administrateur."
            if v is not None and _sg_interne(v if isinstance(v, dict) else {}) != _sg_interne(ch08_rec(c, "project", i) or {}):   # case, numéro ou titre : en dépendent les absences servies (sg_garder)
                return "Affaire interne du bureau (case « interne », numéro, titre) : modification réservée à l'administrateur."
            if dans(modif, ps or {i}):
                continue
            return "Ce projet n'est pas modifiable avec votre profil."
        if t in ("projecttask", "projecttasknote") and (ctx["profil"] == "collab" or not (ps and dans(modif, ps))):
            if v is not None and not isinstance(v, dict):
                return "Tâche illisible."
            m = sg_refus_tache(ctx, c, i, v) if t == "projecttask" else sg_refus_note_tache(ctx, c, i, v, ops)
            if m:
                return m
            continue
        if ps:
            if dans(modif, ps):
                continue
            return "Ce projet n'est pas modifiable avec votre profil."
        if t in SG_T_CONTACTS:
            if t in ("bankaccount", "contact") and ch08_rec(c, t, i) is not None and not sg_garder(ctx, c, t, i):
                return "Adresse ou coordonnée bancaire non modifiable avec votre profil."   # enregistrement caché à ce profil
            if t == "bankaccount" and not sg_bancaire(ctx):
                return "Coordonnées bancaires : non modifiables avec votre profil."
            if sg_niv(ctx, "contacts", "ecriture"):
                continue
            return "Adresses : lecture seule pour votre profil."
        if t in SG_T_BIBLIO:
            if sg_niv(ctx, "bibliotheque", "ecriture"):
                continue
            return "Bibliothèque (modèles) : lecture seule pour votre profil."
        if sg_niv(ctx, "reglages", "oui"):
            continue
        return "Paramètres du bureau (« %s ») : réservés à l'administrateur." % t
    return sg_refus_numero(ctx, c, ops)


SG_URL_WEB = re.compile(r"https?://[^\s\x00-\x1f\x7f]+", re.I)   # ⚠ JUMELLE de SG_URL_WEB (subgestion3/sg3_plus.js, sgOuvrirWeb) : les modifier ensemble


def sg_refus_valeurs(ops):
    """Contenus refusés quel que soit le profil (09.12.2026) : adresse d'une source de Parcelle & règlements (sgfaisa.SOURCES[].URL)
    qui n'est pas une adresse web http(s) — jamais « javascript: », « data: », « file: »… (la page l'ouvre par un lien). http accepté
    comme la page : les liens des lois repris de l'extrait RDPPF n'ont pas tous https, et un seul refus bloquerait tout l'enregistrement."""
    for op in ops:
        if op.get("t") != "sgfaisa" or not isinstance(op.get("val"), dict):
            continue
        src = op["val"].get("SOURCES")
        if src is None:
            continue
        if not isinstance(src, list):
            return "Parcelle & règlements : liste des sources illisible."
        for x in src:
            if not isinstance(x, dict):
                return "Parcelle & règlements : source illisible."
            u = x.get("URL")
            if u is None or u == "":
                continue
            if not isinstance(u, str) or len(u) > 4000 or not SG_URL_WEB.fullmatch(u):
                return "Parcelle & règlements : adresse de source non valable (« %s ») — seules les adresses web https:// (ou http://) " \
                       "sont admises." % str(x.get("TITRE") or "sans titre")[:60]
    return None


def sg_refus_fige(c, ops):
    """Indices émis du planning (sgplanningarch, SORTE « indice », 02.11.2026) : figés, ni modifiés ni supprimés, par personne
    (administrateur compris, avec ou sans ouverture de session) ; None = permis."""
    for op in ops:
        if op.get("t") != "sgplanningarch":
            continue
        row = c.execute("SELECT val FROM rec WHERE t=? AND id=?", ("sgplanningarch", str(op.get("id")))).fetchone()
        if not row or not row[0]:
            continue
        try:
            v = json.loads(row[0])
        except ValueError:
            v = {}
        if isinstance(v, dict) and v.get("SORTE") == "indice":
            return "Planning : un indice émis est archivé, il ne peut être ni modifié ni supprimé."
    return None


# contenu qui interdit de supprimer une affaire (collections rattachées par PROJECT_ID) ; contrats, factures et PV de Facturation : contrôlés à part.
# ⚠ JUMELLE de PROJ_CONTENU (DeltaSub.html) : les modifier ensemble. Enregistrement resté sans contenu (planning effacé…) : la page le retire dans le
# même envoi (projSansContenu) ; s'il en reste un, la suppression est refusée.
SG_PROJET_CONTENU = ("timelog", "projectcost", "costestimatedocument", "costcontroldocument", "costplanningdocument", "devisdocument", "projecttask",
                     "projectnote", "meetingsequence", "depotfichier", "sgcontratent", "sgpermis", "sgplanning", "sgplanningarch",
                     "sgavancement", "sgfaisa", "sgcgprojet", "sgsurfaces", "sgapport")


def sg_refus_suppression(c, ops):
    """Affaire supprimée alors qu'il lui reste des données que l'envoi ne supprime pas aussi (10.12.2026) : la page refuse déjà, mais elle ne
    connaît que ce qui est servi au profil (contrats, factures, PV cachés). Vaut pour tous les profils ; None = permis."""
    partis = {str(op.get("id")) for op in ops if op.get("t") == "project" and op.get("val") is None}
    partis = {i for i in partis if ch08_rec(c, "project", i) is not None}
    if not partis:
        return None
    retires = {(op.get("t"), str(op.get("id"))) for op in ops if op.get("val") is None}
    msg = "Suppression impossible : cette affaire contient encore des données (contrats, factures, PV, heures, documents…). Certaines peuvent ne pas " \
          "vous être montrées : voyez l'administrateur."
    for p in partis:
        for t, i, v in c.execute("SELECT t, id, val FROM rec WHERE val IS NOT NULL AND t IN (%s) AND (instr(val, ?) OR instr(val, ?))"
                                 % ",".join("?" * len(SG_PROJET_CONTENU)), SG_PROJET_CONTENU + ('"PROJECT_ID":%s' % p, '"PROJECT_ID":"%s"' % p)):
            if (t, i) not in retires and _sg_s(json.loads(v).get("PROJECT_ID")) == p:
                return msg
    P = _sg_portee({"voir": partis}, c)
    if any(P[k](o) for k in ("sa_contrats", "sa_factures5") for o in _sg_kv_json(c, k, []) or []) \
            or any(P["sa_pv_data"](a) and isinstance(x, dict) and x.get("pvs") for a, x in (_sg_kv_json(c, "sa_pv_data", {}) or {}).items()):
        return msg
    return None


# ── Données Facturation partagées (kv) selon le profil ──
SG_KV_FILTRES = {"sa_contrats": "contrats", "sa_factures5": "factures", "sa_pv_data": "pv"}
SG_KV_AFFAIRES = {"sa_affaires", "sa_affaires_statut"}   # affaires saisies à la main dans Facturation : liste [{code…}], statuts {code: statut}
SG_KV_PARTIELLES = set(SG_KV_FILTRES) | SG_KV_AFFAIRES   # données dont un profil ne reçoit que la partie de ses projets
SG_KV_LECTURE = {"sa_adr", "sa_cfc_edits", "sa_cond_groupes", "sa_seed_ver", "sa_phases_pct_migrated",
                 "sa_last_tva", "sa_import_ok", "sa_dv_catoff"}
# Données RH de Facturation (solde de vacances initial, heures par jour de chaque collaborateur) : même règle que les soldes de
# vacances du moteur (SG_T_PERSO_STAFF) — lecture avec « équipe : taux » ; écriture : administrateur.
SG_KV_RH = {"sa_rap_vacinit", "sa_rap_hjour"}
SG_KV_FACTURATION = {"sa_banques", "sa_banques_ent", "sg3_liens"}   # lecture si contrats ou factures ≥ lecture (sa_banques_ent : en plus
#                                                                    sg_bancaire, comme bankaccount) ; écriture : admin


def sg_cle(s):
    s = _sg_ud.normalize("NFD", str(s if s is not None else ""))
    s = "".join(ch for ch in s if not _sg_ud.combining(ch)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _sg_texte_json(v, defaut):
    try:
        return json.loads(v) if v else defaut
    except ValueError:
        return defaut


def _sg_kv_json(c, k, defaut):
    r = c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return _sg_texte_json(r[0] if r else None, defaut)


class _SgAffaires:
    """code d'affaire (contrat Facturation, PV) → projet : même règle que sgProjetDuContrat (lien manuel, code exact, préfixe) ;
    projets : fiches de projet à la place de celles de la base {id: fiche ou None} (état d'après une écriture : _sg_decouvre)"""
    def __init__(self, c, projets=None):
        fiches = dict(_sg_lignes(c, "project"), **(projets or {}))
        self.projets = [(i, sg_cle(v.get("NUMBER")), len(str(v.get("NUMBER") or ""))) for i, v in fiches.items() if isinstance(v, dict) and v.get("NUMBER")]
        self.exact = {k: i for i, k, _ in self.projets if k}
        liens = _sg_kv_json(c, "sg3_liens", {})
        self.liens = {str(a): str(b) for a, b in (liens.items() if isinstance(liens, dict) else []) if b}

    def code(self, code):
        k = sg_cle(code)
        if not k:
            return None
        if k in self.exact:
            return self.exact[k]
        best = None
        for i, pk, n in self.projets:
            if pk and k.startswith(pk + " ") and (best is None or n > best[1]):
                best = (i, n)
        return best[0] if best else None

    def contrat(self, ctr):
        if not isinstance(ctr, dict):
            return None
        l = self.liens.get(str(ctr.get("id")))
        return l or self.code(ctr.get("affaire"))


def _sg_portee(ctx, c, projets=None, contrats=None):
    """fonctions « dans le périmètre » pour les contrats, factures et PV (projets visibles) ; projets, contrats : état d'après une écriture
    (_sg_decouvre), sinon celui de la base"""
    A = _SgAffaires(c, projets)
    voir = ctx["voir"]
    vis = lambda p: p is not None and (voir is None or p in voir)
    contrats = _sg_kv_json(c, "sa_contrats", []) if contrats is None else contrats
    ctr_proj = {str(x.get("id")): A.contrat(x) for x in (contrats if isinstance(contrats, list) else []) if isinstance(x, dict)}
    # ⚠ JUMELLE de facturesDe (subgestion3/sg3_offres.js) : les modifier ensemble. Facture d'un contrat : à l'affaire du contrat (contrat
    # disparu : à personne) ; sans contrat : à l'affaire de son code, sinon du code écrit dans son numéro
    def facture(o):
        if o.get("contrat_id") and not o.get("sansContrat"):
            return ctr_proj.get(str(o["contrat_id"]))
        m = re.search(r"_(\d{2}[A-Za-z][A-Za-z0-9]*)", str(o.get("num") or ""))
        return A.contrat({"id": "facture:%s" % o.get("id"), "affaire": o.get("cl_affaire") or (m.group(1) if m else "")})
    return {
        "sa_contrats": lambda o: isinstance(o, dict) and vis(A.contrat(o)),
        "sa_factures5": lambda o: isinstance(o, dict) and vis(facture(o)),
        "sa_pv_data": lambda code: vis(A.code(code)),
        "_A": A, "_ctr_proj": ctr_proj,
    }


def _sg_decouvre(ctx, c, avant, apres):
    """Une écriture de ce profil lui ferait-elle lire un contrat, une facture ou un PV enregistré qui lui est caché ? Le rattachement d'une
    facture (identifiant de son contrat) et d'un contrat ou d'un PV (code d'affaire) passe par des champs que le profil écrit : contrat leurre
    portant l'identifiant attendu, affaire renommée au numéro d'une autre… avant, apres : _sg_portee avec l'état d'avant et d'après.
    Profil qui voit tous les projets : rien à lui cacher."""
    if ctx["voir"] is None:
        return False
    for k in SG_KV_FILTRES:
        if any(apres[k](o) and not avant[k](o) for o in _sg_kv_json(c, k, [])):   # sa_pv_data : les clés (codes d'affaire)
            return True
    return False


def sg_refus_numero(ctx, c, ops):
    """Numéro d'un projet changé (projet créé, supprimé) : refusé s'il rattache aux projets visibles (ou créés par l'envoi) des données
    Facturation cachées au profil, ou si un projet caché le porte déjà (deux projets au même numéro : ses contrats iraient au dernier)"""
    neufs = {}
    for op in ops:
        if op.get("t") == "project":
            i, v = str(op.get("id")), op.get("val")
            if (v if isinstance(v, dict) else {}).get("NUMBER") != (ch08_rec(c, "project", i) or {}).get("NUMBER"):
                neufs[i] = v
    if not neufs or ctx["voir"] is None:
        return None
    pris = {k for j, k, _ in _SgAffaires(c).projets if k and j not in ctx["voir"] and j not in neufs}
    if any(isinstance(v, dict) and sg_cle(v.get("NUMBER")) in pris for v in neufs.values()) \
            or _sg_decouvre(ctx, c, _sg_portee(ctx, c), _sg_portee(dict(ctx, voir=ctx["voir"] | sg_projets_crees(c, ops)), c, projets=neufs)):
        return "Numéro d'affaire déjà employé par des contrats, factures ou PV hors de votre périmètre : modification réservée à l'administrateur."
    return None


def sg_kv_depuis(ctx, c):
    """version du dernier changement qui a pu faire entrer des contrats, factures ou PV dans ce que voit ce compte, ou les en faire sortir, sans qu'ils
    changent eux-mêmes : ses projets visibles (_sg_perimetre), leur affaire (_kv_rattache)"""
    r = c.execute("SELECT value FROM meta WHERE name='kvrattache'").fetchone()
    return max(ctx["kv"], int(r[0]) if r else 0)


def sg_kv_ver(ctx, c, k, ver):
    """version d'une donnée pour ce compte : la sienne, ou celle de sg_kv_depuis si elle est plus récente. La partie servie à ce compte a alors changé :
    elle lui est rendue au relevé suivant, et ce qu'il enregistre d'après l'ancienne est un conflit (sa page réunit), jamais la suppression de ce qu'il
    n'a pas reçu"""
    return max(ver, sg_kv_depuis(ctx, c)) if ctx is not None and k in SG_KV_PARTIELLES else ver


RE_NUM_FACTURE = re.compile(r"FA(\d{2})\.(\d+)")   # numéro d'ordre « FA<année>.<n°> » d'une facture ; ⚠ JUMELLE de nextSeqForYear et faNumeroPris (Facturation.html) : les modifier ensemble


def _sg_num_facture(o):
    """(année sur deux chiffres, numéro d'ordre) d'une facture, None sans numéro de cette forme"""
    m = RE_NUM_FACTURE.match(str(o.get("num") or "")) if isinstance(o, dict) else None
    return (m.group(1), int(m.group(2))) if m else None


def _sg_num_derniers(factures):
    """dernier numéro d'ordre de chaque année : {"26": 14}"""
    out = {}
    for a, n in filter(None, map(_sg_num_facture, factures)):
        out[a] = max(n, out.get(a, 0))
    return out


def sg_numeros_libres(avant, v):
    """Factures à enregistrer (texte v) : une facture NEUVE au numéro d'ordre déjà pris — par une autre du bureau, que son poste ne voit pas
    forcément — reçoit le suivant de son année ; une facture enregistrée garde toujours le sien. → (texte, [[id, numéro envoyé, numéro donné]…])"""
    avant, L, changes = _sg_texte_json(avant, []), _sg_texte_json(v, []), []
    connues = {_sg_cle_obj(o) for o in avant if isinstance(o, dict)} if isinstance(avant, list) else set()
    if not connues or not isinstance(L, list):   # premières factures du bureau (liste d'un poste reprise telle quelle)
        return v, []
    neuves = [o for o in L if isinstance(o, dict) and _sg_cle_obj(o) not in connues]
    pris = [_sg_num_facture(o) for o in L if not any(o is x for x in neuves)]
    for o in neuves:
        n = _sg_num_facture(o)
        if n and n in pris and not o.get("num_manuel"):   # case « Manuel » : numéro voulu par la personne
            num, libre = str(o["num"]), _sg_num_derniers(L)[n[0]] + 1
            o["num"] = "FA%s.%02d%s" % (n[0], libre, num[RE_NUM_FACTURE.match(num).end():])
            changes.append([o.get("id"), num, o["num"]])
            n = (n[0], libre)
        pris.append(n)
    return (js(L), changes) if changes else (v, [])


def sg_kv_releve(h, c, since):
    """relevé /api/kv de cette session. Le contexte est lu APRÈS les données : un périmètre changé entre-temps est repris au relevé suivant.
    « numeros » (factures changées, profil qui peut en créer) : dernier numéro d'ordre de chaque année, toutes affaires du bureau, rien d'autre"""
    d = kv_since(c, since)
    ctx = sg_contexte(h, c)
    f = d["items"].get("sa_factures5")
    if f and (ctx is None or (ctx["profil"] != "aucun" and sg_niv(ctx, "factures", "validation"))):
        L = _sg_texte_json(f["v"], [])
        d["numeros"] = _sg_num_derniers(L if isinstance(L, list) else [])
    if ctx is not None and sg_kv_depuis(ctx, c) > since:
        d["items"].update({k: {"v": v, "ver": ver} for k, v, ver in c.execute("SELECT k, v, ver FROM kv WHERE k IN (%s)" % ",".join("?" * len(SG_KV_PARTIELLES)),
                                                                             tuple(SG_KV_PARTIELLES))})
    d["items"] = sg_kv_lire(ctx, c, {k: dict(it, ver=sg_kv_ver(ctx, c, k, it["ver"])) for k, it in d["items"].items()})
    return d


def _sg_affaires_partie(v, garder):
    """partie de sa_affaires (liste) ou de sa_affaires_statut (objet) dont le code d'affaire est gardé"""
    if isinstance(v, dict):
        return {a: x for a, x in v.items() if garder(a)}
    return [o for o in v if isinstance(o, dict) and garder(o.get("code"))] if isinstance(v, list) else v


def sg_kv_lire(ctx, c, items):
    """relevé /api/kv filtré : clés cachées retirées, listes et PV réduits aux projets visibles"""
    if ctx is None:
        return items
    if ctx["profil"] == "aucun":
        return {}
    out, P = {}, None
    for k, it in items.items():
        if k in SG_KV_FILTRES:
            if not sg_niv(ctx, SG_KV_FILTRES[k], "lecture"):
                continue
            if it.get("v") is None:
                out[k] = it
                continue
            P = P or _sg_portee(ctx, c)
            try:
                v = json.loads(it["v"])
            except ValueError:
                continue
            if k == "sa_pv_data" and isinstance(v, dict):
                v = {a: x for a, x in v.items() if P[k](a)}
            elif isinstance(v, list):
                v = [o for o in v if P[k](o)]
            else:
                continue
            out[k] = {"v": json.dumps(v, ensure_ascii=False, separators=(",", ":")), "ver": it["ver"]}
        elif k in SG_KV_AFFAIRES:
            P = P or _sg_portee(ctx, c)
            out[k] = {"v": it["v"] and js(_sg_affaires_partie(_sg_texte_json(it["v"], None), P["sa_pv_data"])), "ver": it["ver"]}
        elif k in SG_KV_LECTURE:
            out[k] = it
        elif k in SG_KV_RH:
            if sg_niv(ctx, "equipe", "taux"):
                out[k] = it
        elif k in SG_KV_FACTURATION:
            if k == "sa_banques_ent" and not sg_bancaire(ctx):   # IBAN des entreprises : même règle que les comptes du moteur
                continue
            if k == "sa_banques" and ctx["profil"] == "collab":
                continue
            if sg_niv(ctx, "contrats", "lecture") or sg_niv(ctx, "factures", "lecture"):
                out[k] = it
        # autres clés (collaborateurs, coûts, heures et vacances de Facturation, archives…) : administrateur seulement
    return out


class SgRefus(Exception):
    """Refus d'écriture (403). permanent = le profil n'a aucun droit d'écriture sur cette donnée (la page la met en lecture seule pour la
    séance) ; sinon refus ponctuel (élément hors du périmètre, suppression réservée, identifiant en double…) : seule cette modification
    est annulée, les suivantes sont envoyées normalement (09.12.2026)."""
    def __init__(self, msg, permanent=False):
        Exception.__init__(self, msg)
        self.permanent = bool(permanent)


# Réponse 403 de /api/kv : « permanent » dit si le refus est permanent ; « lecture_seule » n'est donné qu'aux refus permanents. La page
# (sg3_plus.js, sgKvEnvoi, 10.12.2026) lit « permanent » et traite tout 403 « droits » comme « annuler sans réessayer ».
def sg_refus_json(e):
    perm = bool(getattr(e, "permanent", False))
    return js({"ok": False, "error": "droits", "msg": str(e), "permanent": perm, "lecture_seule": perm})


def _sg_norm(x):
    if isinstance(x, float):
        return round(x, 6)
    if isinstance(x, dict):
        return {a: _sg_norm(b) for a, b in x.items()}
    if isinstance(x, list):
        return [_sg_norm(b) for b in x]
    return x


def _sg_sans_calc(o):
    """contenu comparé pour la validation : tout sauf « _validation » (posée par le serveur) ; montants TTC (_ttc, _fttc…) compris ;
    nombres arrondis au millionième (écarts d'arrondi du calcul sans effet)"""
    if not isinstance(o, dict):
        return json.dumps(o)
    return json.dumps(_sg_norm({a: b for a, b in o.items() if a != "_validation"}), sort_keys=True, ensure_ascii=False)


def _sg_impayee_auto(old, o):
    """Facture échue que la page passe d'elle-même à « Impayée » : ⚠ JUMELLE du marquage de renderFacturesList (Facturation.html) : les
    modifier ensemble. Rien d'autre ne change : ce n'est pas une modification de la personne, donc rien à valider."""
    return (o.get("statut") == "Impayée" and old.get("statut") not in ("Payée", "Impayée") and not re.search("annul", str(old.get("statut") or ""), re.I)
            and not old.get("date_paiement") and "0" < str(old.get("ech") or "")[:10] < datetime.date.today().isoformat()
            and _sg_sans_calc(dict(old, statut="Impayée")) == _sg_sans_calc(o))


def _sg_offre_marquee(old, o):
    """Offre que l'administrateur n'a pas à relire (validée, ou faite par lui) et que la personne marque seulement « envoyée » ou « signée » : le
    contenu est celui qui a été validé, la validation reste (11.12.2026). ⚠ JUMELLE de chSetContratFlag (Facturation.html) : les modifier ensemble —
    signer lève aussi « signedV » (avenant en cours) et date la dernière version, créée d'après l'offre si elle n'en avait pas. Retirer un état,
    annuler, terminer : à valider, comme toute autre modification."""
    pose = lambda e: bool(o.get(e)) and not old.get(e)
    if (old.get("_validation") or {}).get("etat") in ("a_valider", "refuse") or not (pose("envoye") or pose("signe")) or old.get("annule") or o.get("annule"):
        return False
    avant, apres = ({k: x for k, x in d.items() if k not in ("envoye", "signe", "annule", "signedV", "versions")} for d in (old, o))
    va, vb = (d.get("versions") if isinstance(d.get("versions"), list) else [] for d in (old, o))
    if pose("signe"):
        if o.get("signedV"):
            return False
        if vb and isinstance(vb[-1], dict):
            vb = vb[:-1] + [{k: x for k, x in vb[-1].items() if k != "signeLe"}]
        if not va and len(vb) == 1 and isinstance(vb[0], dict) and isinstance(vb[0].get("data"), dict):
            va = [{"v": 1, "comment": "", "date": old.get("date") or "", "data": {k: old.get(k) for k in vb[0]["data"]}}]
        elif va and isinstance(va[-1], dict):
            va = va[:-1] + [{k: x for k, x in va[-1].items() if k != "signeLe"}]
    elif o.get("signedV") != old.get("signedV"):
        return False
    return not (old.get("envoye") and not o.get("envoye")) and not (old.get("signe") and not o.get("signe")) \
        and _sg_sans_calc(avant) == _sg_sans_calc(apres) and _sg_norm(va) == _sg_norm(vb)


def _sg_cle_obj(o):
    """identifiant d'un contrat / d'une facture : id, sinon num, code, ID (même ordre que sgKvFusion de la page) ; « None » sans aucun"""
    if not isinstance(o, dict):
        return None
    for f in ("id", "num", "code", "ID"):
        if o.get(f) is not None:
            return str(o[f])
    return "None"


def _sg_rangs(liste):
    """clé de chaque élément : son identifiant, et pour un homonyme son rang (« id#2 », « id#3 »…) — même règle que sgKvFusion de la
    page (09.12.2026) : deux anciennes factures au même identifiant restent distinctes. Renvoie (clés, nombre d'occurrences par id)."""
    n, out = {}, []
    for o in liste:
        b = _sg_cle_obj(o)
        n[b] = n.get(b, 0) + 1
        out.append(b if n[b] == 1 else "%s#%d" % (b, n[b]))
    return out, n


def _sg_doublons(n_avant, n_apres, retrait_permis):
    """identifiants dont le nombre d'homonymes change alors qu'il y en a deux ou plus : un doublon ajouté (toujours refusé), ou un
    doublon retiré (ambigu : les rangs ne se correspondent plus ; permis seulement à l'administrateur, qui corrige ainsi les données)"""
    out = []
    for b in set(n_avant) | set(n_apres):
        x, y = n_avant.get(b, 0), n_apres.get(b, 0)
        if b in (None, "None") or x == y or max(x, y) < 2:
            continue
        if y > x or not retrait_permis:
            out.append(b)
    return sorted(out)


def _sg_refus_doublons(ids, quoi):
    l = ", ".join("« %s »" % x[:40] for x in ids[:3])
    return SgRefus("%s : identifiant en double (%s). Deux éléments ne peuvent pas porter le même numéro : modification annulée, changez "
                   "le numéro ; un doublon déjà enregistré se corrige par l'administrateur." % (quoi, l))


def _sg_refus_pv(avant, apres, moi, nom):
    """PV d'une affaire enregistrés par une personne sans le droit « validation » (moi = son USERID, nom = son nom) : SgRefus si un PV devient
    définitif, si un PV envoyé change, si deux PV portent le même identifiant (la page montre le premier), si un PV, une section ou une ligne
    disparaît sans être à elle. avant : {} pour une affaire qui n'a encore aucun PV. ⚠ JUMELLE de pvSupprimable, pvAjoutDe, pvSecDel, pvLineDel, pvMarque et pvMarqueEnt
    (Facturation.html ; suppression d'une section ou d'une ligne = marque _sup) : les modifier ensemble. « À elle » = son AJOUT, marque « _a » à son nom
    sans « mod » (« mod » : élément d'un autre qu'elle a modifié) ; le serveur ne croit pas le poste : l'auteur d'un PV (_par) reste celui d'avant — elle, pour un nouveau PV —, et
    « mod » est remis à ce qui existait déjà (valeurs corrigées dans « apres »). Une section n'a pas d'identifiant : reconnue à son titre ou à son CFC ;
    un titre qui manque peut être une section renommée, qui porte alors la marque de la personne. Lignes : comptées (elles n'ont pas d'identifiant non
    plus) ; remplacer le TEXTE d'une ligne reste permis, marqué à son nom. Marques (11.12.2026) : ce qui change ou s'ajoute sans la marque de la personne
    (« _a » d'une ligne ou d'une section, « _ent » pour les autres champs du PV) la reçoit ici ; une marque à valider qui manque à l'arrivée est remise."""
    marque = lambda: {"u": moi, "n": nom, "le": datetime.datetime.now().isoformat(timespec="minutes")}
    a_moi = lambda o, m: isinstance(o.get(m), dict) and str(o[m].get("u") or "") == moi

    def garder(o, avant_o, marques):
        """o a le même contenu qu'avant : ses marques d'avant restent, sauf celles que la personne y met elle-même."""
        for m in marques:
            if not a_moi(o, m) and o.get(m) != avant_o.get(m):
                if avant_o.get(m):
                    o[m] = avant_o[m]
                elif m == "_sup" and o.get(m):
                    o[m] = marque()
                else:
                    o.pop(m, None)

    def signer(o, m="_a"):
        if not a_moi(o, m):
            o[m] = marque()

    def signer_lignes(avant_l, apres_l):
        libres, restent = list(avant_l), []
        for l in apres_l:   # lignes inchangées d'abord, marques comprises
            if l in libres:
                libres.remove(l)
            else:
                restent.append(l)
        for l in restent:
            o = next((x for x in libres if contenu(x) == contenu(l)), None)
            if o is None:
                signer(l)
            else:
                libres.remove(o)
                garder(l, o, ("_a", "_sup"))
    dicts = lambda l: [p for p in l if isinstance(p, dict)] if isinstance(l, list) else []
    pvs = lambda d: dicts(d.get("pvs") if isinstance(d, dict) else None)
    sienne = lambda o: isinstance(o.get("_a"), dict) and str(o["_a"].get("u") or "") == moi
    ajout = lambda o: sienne(o) and not o["_a"].get("mod")
    titre = lambda s: (str(s.get("cfc") or ""), str(s.get("t") or ""))
    contenu = lambda l: {k: x for k, x in l.items() if k not in ("_a", "_sup")}
    reste = lambda s: {k: x for k, x in s.items() if k not in ("_a", "_sup", "lines")}                  # section sans ses lignes
    entete = lambda p: {k: x for k, x in p.items() if k not in ("_a", "_ent", "_par", "secs")}

    def lignes(avant_l, apres_l):
        manque = sum(not ajout(l) for l in avant_l) - sum(not ajout(l) for l in apres_l)
        if manque <= 0:
            return
        siens, autres, changees = [contenu(l) for l in avant_l if ajout(l)], [contenu(l) for l in avant_l if not ajout(l)], []
        for l in apres_l:
            if ajout(l):
                if contenu(l) in siens:
                    siens.remove(contenu(l))
                else:
                    changees.append(l)
        if manque > len(changees):
            raise SgRefus("Suppression d'une ligne du PV : elle reste barrée jusqu'à la décision du chef de projet ou de l'administrateur.")
        for l in sorted(changees, key=lambda l: contenu(l) not in autres)[:manque]:
            l["_a"]["mod"] = 1
    ids, ids0 = ([str(p.get("id")) for p in pvs(d)] for d in (apres, avant))
    if any(ids.count(i) > max(1, ids0.count(i)) for i in ids):
        raise SgRefus("Deux PV portent le même identifiant (en double) : modification annulée.")
    ici = {str(p.get("id")): p for p in pvs(apres)}
    anciens = {str(p.get("id")): p for p in pvs(avant)}
    for i, p in ici.items():   # un PV ne devient définitif (envoyé) que par un validateur
        if p.get("statut") == "definitif" and (anciens.get(i) or {}).get("statut") != "definitif":
            raise SgRefus("L'envoi du PV (définitif) est réservé au chef de projet ou à l'administrateur.")
        par = p.get("_par") if isinstance(p.get("_par"), dict) else {}
        if i not in anciens and str(par.get("u") or "") != moi:
            p["_par"] = dict(par, u=moi, n=nom)
    for i, p in anciens.items():
        n, envoye = ici.get(i), p.get("statut") == "definitif"
        if n is None:
            if envoye or not isinstance(p.get("_par"), dict) or str(p["_par"].get("u") or "") != moi:
                raise SgRefus("Suppression de ce PV : réservée au chef de projet ou à l'administrateur.")
            continue
        if envoye and _sg_norm(n) != _sg_norm(p):
            raise SgRefus("Ce PV est envoyé (définitif) : il ne se modifie plus.")
        if "_par" in p:
            n["_par"] = p["_par"]   # à sa place : un champ déplacé passerait, sur le poste, pour la modification d'un autre
        else:
            n.pop("_par", None)
        anciennes, restent, paires = dicts(p.get("secs")), dicts(n.get("secs")), []
        for meme in (lambda a, b: a == b, lambda a, b: titre(a) == titre(b)):   # sections inchangées d'abord (deux sections peuvent avoir le même titre)
            for s in list(anciennes):
                j = next((j for j, x in enumerate(restent) if meme(s, x)), None)
                if j is not None:
                    paires.append((s, restent.pop(j)))
                    del anciennes[next(q for q, x in enumerate(anciennes) if x is s)]
        perdues = [s for s in anciennes if not (ajout(s) and all(not l.get("_a") or sienne(l) for l in dicts(s.get("lines"))))]
        for x in restent:
            signer(x)
        renommees = sorted(restent, key=ajout)
        if len(perdues) > len(renommees):
            raise SgRefus("Suppression d'une section du PV : elle reste barrée jusqu'à la décision du chef de projet ou de l'administrateur.")
        for s, x in paires:
            if reste(s) == reste(x):
                garder(x, s, ("_a", "_sup"))
            else:
                signer(x)
        if entete(n) == entete(p):
            garder(n, p, ("_ent",))
        else:
            signer(n, "_ent")
        for s, x in paires + list(zip(perdues, renommees)):
            signer_lignes(dicts(s.get("lines")), dicts(x.get("lines")))
            if ajout(x) and not ajout(s):
                x["_a"]["mod"] = 1
            lignes(dicts(s.get("lines")), dicts(x.get("lines")))


def sg_kv_ecrire(ctx, c, k, v, who):
    """valeur (texte) envoyée par un poste → valeur complète à enregistrer (fusion avec la partie hors périmètre, marque « à valider »).
    ctx None : inchangée, sauf _validation qui reste celle du serveur (élément que le serveur n'a pas : celle du fichier restauré).
    SgRefus = 403."""
    now = datetime.datetime.now().isoformat(timespec="seconds")
    if k not in SG_KV_FILTRES:
        if ctx is None:
            return v
        if k in SG_KV_LECTURE or k in SG_KV_AFFAIRES:
            if k == "sa_adr" and not sg_niv(ctx, "contacts", "ecriture"):
                raise SgRefus("Carnet d'adresses : lecture seule pour votre profil.", True)
            # ⚠ JUMELLE de sgKvMarquesOk (subgestion3/sg3_plus.js) : les modifier ensemble
            if k != "sa_adr" and not (sg_niv(ctx, "contrats", "validation") or sg_niv(ctx, "factures", "validation")):
                raise SgRefus("Données de Facturation (« %s ») : lecture seule pour votre profil." % k, True)
            if k in SG_KV_AFFAIRES:   # ce que le poste n'a pas reçu reste ; il n'écrit pas sur une affaire cachée
                vide, P = [] if k == "sa_affaires" else {}, _sg_portee(ctx, c)
                neuf, actuel = _sg_texte_json(v, vide), _sg_kv_json(c, k, vide)
                if not isinstance(neuf, type(vide)):
                    raise SgRefus("valeur illisible")
                cache = _sg_affaires_partie(actuel if isinstance(actuel, type(vide)) else vide, lambda a: not P["sa_pv_data"](a))
                codes = lambda x: {str(a if isinstance(x, dict) else a.get("code")) for a in x if isinstance(x, dict) or isinstance(a, dict)}
                if codes(neuf) & codes(cache) or any(P["_A"].code(a) and not P["sa_pv_data"](a) for a in codes(neuf)):
                    raise SgRefus("Affaire hors de votre périmètre.")
                return js(cache + neuf if k == "sa_affaires" else dict(cache, **neuf))
            return v
        raise SgRefus("Données réservées à l'administrateur.", True)
    try:
        neuf = json.loads(v) if v is not None else None
    except ValueError:
        raise SgRefus("valeur illisible")
    actuel = _sg_kv_json(c, k, {} if k == "sa_pv_data" else [])
    droit = SG_KV_FILTRES[k]
    if k == "sa_pv_data":
        if ctx is None:
            return v
        if not sg_niv(ctx, "pv", "lecture"):
            raise SgRefus("PV de chantier : aucun accès pour votre profil (données réservées à l'administrateur et aux profils autorisés).", True)
        if not sg_niv(ctx, "pv", "saisie"):
            raise SgRefus("PV de chantier : lecture seule pour votre profil.", True)
        P = _sg_portee(ctx, c)
        neuf = neuf if isinstance(neuf, dict) else {}
        actuel = actuel if isinstance(actuel, dict) else {}
        for a in neuf:
            if not P[k](a):
                raise SgRefus("PV d'un projet hors de votre périmètre.")
        for a, x in actuel.items():
            if P[k](a) and a not in neuf and not sg_niv(ctx, "pv", "validation"):
                raise SgRefus("Suppression de PV : réservée au validateur.")
        if not sg_niv(ctx, "pv", "validation"):
            for a, x in neuf.items():
                _sg_refus_pv(actuel.get(a) or {}, x, ctx["userid"], str(ctx["user"].get("NAME") or ctx["userid"]))
        res = {a: x for a, x in actuel.items() if not P[k](a)}
        res.update(neuf)
        return json.dumps(res, ensure_ascii=False, separators=(",", ":"))
    # contrats, factures : listes d'objets {id…} ; chaque élément reconnu par son identifiant ET son rang parmi ses homonymes (_sg_rangs)
    neuf = neuf if isinstance(neuf, list) else []
    actuel = actuel if isinstance(actuel, list) else []
    quoi = "Contrats d'honoraires" if droit == "contrats" else "Factures"
    if ctx is None:   # administrateur : _validation n'est changée que par /api/valider ; doublon ajouté refusé, doublon retiré permis
        k_act, n_act = _sg_rangs([o for o in actuel if isinstance(o, dict)])
        k_neuf, n_neuf = _sg_rangs([o for o in neuf if isinstance(o, dict)])
        d = _sg_doublons(n_act, n_neuf, True)
        if d:
            raise _sg_refus_doublons(d, quoi)
        objs = [o for o in actuel if isinstance(o, dict)]
        par_cle = dict(zip(k_act, objs))
        # doublon retiré : les rangs ne se correspondent plus ; chaque homonyme gardé reprend la marque de l'ancien au même contenu
        homo = {b: [o for o in objs if _sg_cle_obj(o) == b] for b in n_act if n_act[b] != n_neuf.get(b, 0)}
        out, kn = [], iter(k_neuf)
        for o in neuf:
            if isinstance(o, dict):
                o = dict(o)
                kk, b = next(kn), _sg_cle_obj(o)
                if b in homo:
                    old = next((x for x in homo[b] if _sg_sans_calc(x) == _sg_sans_calc(o)), None) or (homo[b][0] if homo[b] else None)
                    if old is not None:
                        homo[b].remove(old)
                else:
                    old = par_cle.get(kk)
                if old is not None and "_validation" in old:
                    o["_validation"] = old["_validation"]
                elif old is not None or not isinstance(o.get("_validation"), dict) or o["_validation"].get("etat") not in ("a_valider", "refuse", "valide"):
                    o.pop("_validation", None)   # élément absent du bureau (restauration d'une sauvegarde) : la marque du fichier est gardée
            out.append(o)
        return json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    niv = ctx["droits"][droit]
    if not sg_niv(ctx, droit, "lecture"):   # message de la page (sgKvEnvoi) : « réservées à l'administrateur » = refus permanent
        raise SgRefus(quoi + " : aucun accès pour votre profil (données réservées à l'administrateur et aux profils autorisés).", True)
    if not sg_niv(ctx, droit, "validation"):
        raise SgRefus(quoi + " : lecture seule pour votre profil.", True)
    P = _sg_portee(ctx, c)
    dans = P[k]
    if any(not isinstance(o, dict) for o in neuf):
        raise SgRefus("élément illisible")
    vis_act = [o for o in actuel if isinstance(o, dict) and dans(o)]
    k_vis, n_vis = _sg_rangs(vis_act)
    k_neuf, n_neuf = _sg_rangs(neuf)
    d = _sg_doublons(n_vis, n_neuf, False)
    if d:
        raise _sg_refus_doublons(d, quoi)
    caches = {_sg_cle_obj(o) for o in actuel if isinstance(o, dict) and not dans(o)}
    vis_old = dict(zip(k_vis, vis_act))
    vus, sortie_vis = set(), {}
    for kk, o in zip(k_neuf, neuf):
        old = vis_old.get(kk)
        if old is None and _sg_cle_obj(o) in caches:
            raise SgRefus("Cet élément appartient à un projet hors de votre périmètre.")
        if not dans(o):
            raise SgRefus("Projet hors de votre périmètre (vérifiez le code d'affaire).")
        o = dict(o)
        change = old is None or (_sg_sans_calc(o) != _sg_sans_calc(old) and not (_sg_impayee_auto(old, o) if k == "sa_factures5" else _sg_offre_marquee(old, o)))
        if change and niv == "validation":
            o["_validation"] = {"etat": "a_valider", "par": who, "le": now, "nouveau": old is None or bool((old.get("_validation") or {}).get("nouveau"))}
        elif old is not None and "_validation" in old:
            o["_validation"] = old["_validation"]
        else:
            o.pop("_validation", None)
        vus.add(kk)
        sortie_vis[kk] = o
    for kk, old in vis_old.items():   # ⚠ JUMELLE de sgSupprimable (subgestion3/sg3_plus.js) : les modifier ensemble
        if kk not in vus and niv != "edition":
            val = old.get("_validation") or {}
            if not (val.get("nouveau") and val.get("etat") in ("a_valider", "refuse")):
                raise SgRefus("Suppression d'un élément validé : réservée à l'administrateur.")
    if k == "sa_contrats" and _sg_decouvre(ctx, c, P, _sg_portee(ctx, c, contrats=[o for o in actuel if not dans(o)] + neuf)):
        raise SgRefus("Identifiant de contrat déjà employé par des factures hors de votre périmètre : modification annulée, voyez l'administrateur.")
    out, kv_iter = [], iter(k_vis)
    for o in actuel:   # ordre d'origine ; éléments visibles remplacés (ou supprimés), autres gardés
        if isinstance(o, dict) and dans(o):
            kk = next(kv_iter)
            if kk in sortie_vis:
                out.append(sortie_vis.pop(kk))
        else:
            out.append(o)
    out += [sortie_vis.pop(kk) for kk in k_neuf if kk in sortie_vis]   # nouveaux, dans l'ordre du poste (valeur traitée : marque « à valider » du serveur)
    return json.dumps(out, ensure_ascii=False, separators=(",", ":"))


class SgChange(Exception):
    """décision demandée sur un élément qui n'est plus celui que la personne a lu (409)"""


def sg_valider(ctx, c, k, ident, decision, motif, who, le=None):
    """Décision sur un contrat / une facture « à valider » : administrateur, ou profil au niveau « édition » sur ce projet. le = date de la
    demande de validation que la personne a sous les yeux (_validation.le) : modifié ou décidé depuis, l'élément doit être relu (SgChange)."""
    if k not in ("sa_contrats", "sa_factures5") or decision not in ("valide", "refuse"):
        raise ValueError("demande invalide")
    if ctx is not None:
        droit = "contrats" if k == "sa_contrats" else "factures"
        if not sg_niv(ctx, droit, "edition"):
            raise SgRefus("La validation est réservée à l'administrateur.", True)
    with _wlock:
        row = c.execute("SELECT v, ver FROM kv WHERE k=?", (k,)).fetchone()
        liste = json.loads(row[0]) if row and row[0] else []
        objs = [o for o in liste if isinstance(o, dict)]
        cles, nb = _sg_rangs(objs)
        ident = str(ident)
        if nb.get(ident, 0) > 1:   # identifiant en double (anciennes données) : celui qui attend une décision ; sinon préciser « id#2 »
            cand = [o for o in objs if _sg_cle_obj(o) == ident and isinstance(o.get("_validation"), dict)
                    and o["_validation"].get("etat") == "a_valider"]
        else:
            cand = [o for kk, o in zip(cles, objs) if kk == ident]
        if len(cand) != 1:
            raise ValueError("élément introuvable" if not cand else "identifiant en double : précisez « %s#2 »" % ident)
        trouve = cand[0]
        if ctx is not None and not _sg_portee(ctx, c)[k](trouve):
            raise SgRefus("Projet hors de votre périmètre.")
        val = dict(trouve.get("_validation") or {})
        if le is not None and (str(val.get("le") or "") != str(le) or val.get("etat") != "a_valider"):
            raise SgChange("Cet élément a été modifié ou décidé depuis son affichage : relisez-le avant de décider.")
        val.update({"etat": decision, "decision_par": who, "decision_le": datetime.datetime.now().isoformat(timespec="seconds"),
                    "motif": (motif or "")[:500] if decision == "refuse" else ""})
        if decision == "valide":
            val["nouveau"] = False
        trouve["_validation"] = val
        r0 = c.execute("SELECT value FROM meta WHERE name='kvseq'").fetchone()
        ver = (int(r0[0]) if r0 else 0) + 1
        c.execute("INSERT INTO meta VALUES('kvseq',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (str(ver),))
        c.execute("UPDATE kv SET v=?, ver=?, who=?, ts=? WHERE k=?", (json.dumps(liste, ensure_ascii=False, separators=(",", ":")), ver,
                                                                    who[:80], datetime.datetime.now().isoformat(timespec="seconds"), k))
        c.commit()
    return ver


def sg_couts(ctx, c):
    """coût du temps par projet et par phase (taux internes appliqués aux heures) : administrateur seulement (10.12.2026) — avec les heures
    que le chef de projet reçoit, ces coûts donnaient le taux de chaque collègue"""
    if not sg_salaires(ctx):
        raise SgRefus("Coût de revient : réservé à l'administrateur.", True)
    taux = {}
    for _, r in _sg_lignes(c, "staffrate"):
        if r.get("VALIDFROM"):
            taux.setdefault(str(r.get("STAFF_ID")), []).append((str(r["VALIDFROM"])[:10], float(r.get("RATE") or 0)))
    for a in taux.values():
        a.sort()
    def tx(sid, d):
        a = taux.get(sid)
        if not a:
            return 0.0
        r = a[0][1]
        for f, x in a:
            if f <= d:
                r = x
            else:
                break
        return r
    out = {}
    for _, r in _sg_lignes(c, "timelog"):
        p = _sg_s(r.get("PROJECT_ID"))
        if not p:
            continue
        try:
            d = "%04d-%02d-%02d" % (int(r.get("TIMEYEAR")), int(r.get("TIMEMONTH")) + 1, int(r.get("TIMEDAY")))
        except (TypeError, ValueError):
            continue
        h = float(r.get("TIMEPERIOD") or 0)
        x = h * tx(str(r.get("STAFF_ID")), d)
        e = out.setdefault(p, {"cout": 0.0, "phases": {}})
        e["cout"] += x
        ph = _sg_s(r.get("PHASE_ID"))
        if ph:
            e["phases"][ph] = e["phases"].get(ph, 0.0) + x
    return out


def sg_session_info(h, c):
    """profil et droits de la session (pour SUBGestion)"""
    ctx = sg_contexte(h, c)
    if ctx is None:
        p = "admin"
        s = getattr(h, "ch08_user", None)
        if s and ch08_auth_on(c):
            reg = ch08_rec(c, "sgacces", "user:" + str(s["user"].get("ID"))) or {}
            if reg.get("PROFIL") == "concepteur":
                p = "concepteur"
        return {"profil": p, "droits": SG_TOUT, "staffs": []}
    return {"profil": ctx["profil"], "droits": ctx["droits"], "staffs": sorted(ctx["staffs"]),
            "projets": None if ctx["voir"] is None else sorted(ctx["voir"])}


VPN_NET = ipaddress.ip_network("100.64.0.0/10")


def lan_ok(ip):
    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a.is_loopback or a.is_link_local or a in VPN_NET   # VPN_NET : Tailscale (iPad hors du bureau)
    except ValueError:
        return False


# ── Relais local (10.10.2026) : Tailscale serve (https://nas-substances.….ts.net) ou proxy inversé de DSM transmettent les
#    requêtes depuis la machine elle-même (127.0.0.1). L'adresse réelle du poste est alors la DERNIÈRE de X-Forwarded-For
#    (ajoutée par le relais ; celles placées avant ont pu être inventées par le client). L'internet public est toujours refusé,
#    même par un relais : Tailscale Funnel (en-tête Tailscale-Funnel-Request) ou proxy ouvert sur internet (adresse publique).
def relais_local(h):
    return h.client_address[0] in ("127.0.0.1", "::1")


def ip_client(h):
    if relais_local(h):
        xff = [x.strip() for x in (h.headers.get("X-Forwarded-For") or "").split(",") if x.strip()]
        if xff:
            return xff[-1][:64]
    return h.client_address[0]


def relais_https(h):
    return relais_local(h) and (h.headers.get("X-Forwarded-Proto", "").lower() == "https" or bool(h.headers.get("Tailscale-User-Login")))


def acces_ok(h):
    if h.headers.get("Tailscale-Funnel-Request"):
        return False
    return lan_ok(ip_client(h))


# ── Hôtes et origines admis (anti « DNS rebinding », requêtes venues d'un autre site). Noms : DELTASUB_HOTES (liste séparée par
#    des virgules, p. ex. « gestion.substances.ch,nas-substances.tail7f12b9.ts.net »), l'hôte de DELTASUB_URL et localhost ; base
#    d'essai du Mac : aussi le nom de ce Mac. Adresses IP écrites telles quelles : seulement celles du réseau local, du VPN ou de la
#    machine (une page d'un autre site ne peut pas se présenter sous une adresse IP). Tout autre en-tête Host : 421.
def _hotes_noms():
    n = {"localhost"}
    n |= {x.strip().lower().rstrip(".") for x in re.split(r"[,\s]+", os.environ.get("DELTASUB_HOTES", "")) if x.strip()}
    n = {(urlsplit("//" + x).hostname or "") for x in n} - {""}
    if PUBLIC_URL and urlsplit(PUBLIC_URL).hostname:
        n.add(urlsplit(PUBLIC_URL).hostname.lower())
    if not MODE_BUREAU:
        nom = (os.uname().nodename or "").lower().rstrip(".")
        if nom:
            n |= {nom, nom.split(".")[0], nom.split(".")[0] + ".local"}
    return n


HOTES_NOMS = _hotes_noms()


def _hote_de(valeur):
    """« nom:port » ou « [v6]:port » → (nom en minuscules, port ou None) ; None si illisible."""
    try:
        s = urlsplit("//" + (valeur or "").strip())
        return (s.hostname or "").lower().rstrip("."), s.port
    except ValueError:
        return None


def hote_admis(nom):
    if not nom:
        return False
    if nom in HOTES_NOMS:
        return True
    try:
        return lan_ok(nom)
    except ValueError:
        return False


def hote_requete(h):
    """Hôte demandé par le poste : Host ; derrière un relais local, X-Forwarded-Host s'il est donné."""
    v = (h.headers.get("X-Forwarded-Host") or "").split(",")[0].strip() if relais_local(h) else ""
    return _hote_de(v or h.headers.get("Host") or "")


def origine_ok(h, method):
    """Requêtes qui écrivent (POST…) : Sec-Fetch-Site « same-origin » quand le navigateur l'envoie ; Origin, quand il est présent,
    = un hôte admis et la même adresse que la requête, port compris (un autre service du NAS — même nom, autre port — reçoit le cookie
    de session, mais il n'est pas la page). Derrière un relais local, l'adresse de la requête = X-Forwarded-Host, sinon Host
    (hote_requete) ; relais qui réécrit Host sans donner X-Forwarded-Host : admis seulement si le navigateur a lui-même comparé les
    adresses (Sec-Fetch-Site « same-origin »), donc jamais par une adresse http.
    Base du bureau (contrat d'activation, « Origine ») : Origin exigé sur toute requête qui écrit, et Sec-Fetch-Site « same-origin »
    exigé aussi dès que l'adresse de l'app est https (Origin en https, ou connexion en https : serveur TLS, relais local en https) ou
    locale (localhost, 127.0.0.1, ::1, tout nom en « .localhost ») — un navigateur l'y envoie toujours ; il ne l'envoie jamais à une
    adresse http du réseau local (serveur sans HTTPS configuré, proxy de DSM en http) : là, Origin seul. Connexion en https : Origin
    en https exigé (l'app n'y a pas d'adresse http). Base d'essai (Mac) : sans ces en-têtes, admis.
    GET des données : refusé s'il vient d'une page d'un autre site (Sec-Fetch-Site cross-site / same-site), sauf la page elle-même."""
    sfs = (h.headers.get("Sec-Fetch-Site") or "").lower()
    path = urlparse(h.path).path
    if method == "GET":
        return not (sfs in ("cross-site", "same-site") and path not in STATIC)
    if sfs and sfs != "same-origin":
        return False
    o = h.headers.get("Origin")
    if o is None:
        return not MODE_BUREAU
    try:
        so = urlsplit(o)
        on, op = (so.hostname or "").lower().rstrip("."), so.port or (443 if so.scheme == "https" else 80)
    except ValueError:
        return False
    if so.scheme not in ("http", "https") or not hote_admis(on):
        return False
    sur = bool(getattr(h.server, "tls", False) or relais_https(h))   # connexion en https (serveur TLS, relais local en https)
    if sur and so.scheme != "https":
        return False   # l'app servie en https n'a pas d'adresse http : cette Origin n'est pas la page
    if MODE_BUREAU and not sfs and (sur or so.scheme == "https" or on in ("localhost", "127.0.0.1", "::1") or on.endswith(".localhost")):
        return False   # adresse sûre pour le navigateur (https, locale) : il y envoie toujours Sec-Fetch-Site
    hr = hote_requete(h)
    if not hr:
        return False
    hn, hp = hr
    if (on, op) == (hn, hp or (443 if so.scheme == "https" else 80)):
        return True
    return relais_local(h) and not h.headers.get("X-Forwarded-Host") and sfs == "same-origin" and on in HOTES_NOMS


# Route /api/proxy (SUBGestion ▸ Parcelle & règlements, 20.10.2026) : session exigée (ch08_gate), réseau du bureau (acces_ok),
# appel fetch de l'app seulement ; voir la route.
# ── relais commun : début ────────────────────────────────────────────────────────────────────────────────────────────
#    Relais internet de SUBGestion (module Parcelle & règlements : cadastre RDPPF, règlements communaux en PDF, lois), pour les
#    sites qui ne répondent pas au navigateur (pas de CORS). Texte IDENTIQUE dans fact_backup_server.py (route /proxy) et
#    serveur_deltasub.py (route /api/proxy), d'un repère « relais commun » à l'autre : toute modification se fait en recopiant
#    le bloc entier dans l'autre fichier. Ce qui est propre à chaque route (clé ou session, en-têtes de la réponse) reste dans la
#    route ; les deux routes appellent proxy_navigation, proxy_lire, proxy_types et proxy_en_tete.
#    Règles de proxy_lire : https sur le port 443 seulement, sans identifiants, sans caractère de contrôle (CR, LF…), 4096 signes
#    au plus ; le nom est résolu UNE fois et toutes ses adresses doivent être publiques (ni locale, ni privée, ni 100.64/10, ni
#    nom en .local…) ; la connexion ne se fait qu'à ces adresses-là (essayées l'une après l'autre, 8 s chacune), certificat
#    contrôlé sur le nom ; redirections vers https seulement, chacune contrôlée de même (6 au plus) ; 30 s en tout ; 30 Mo au
#    plus ; type d'origine rendu tel quel (proxy_types dit comment le servir).
import http.client, ipaddress, re, socket, ssl, time, urllib.parse

PROXY_MAX = 30 * 1024 * 1024        # octets
PROXY_DELAI = 30                    # secondes pour tout le relais, redirections comprises
PROXY_DELAI_CONNEXION = 8           # secondes par adresse : une adresse IPv6 sans route ne retient pas l'adresse IPv4
PROXY_REDIRECTIONS = 6
PROXY_URL_MAX = 4096
PROXY_UA = "SUBGestion/1.0 (relais du bureau ; +https://substances.ch)"
PROXY_NOMS_LOCAUX = (".local", ".localhost", ".internal", ".lan", ".home", ".arpa")
PROXY_RESEAUX_REFUSES = (ipaddress.ip_network("100.64.0.0/10"),)   # partage d'adresses des opérateurs, Tailscale
PROXY_DEST_PAGE = ("document", "iframe", "frame", "embed", "object", "fencedframe")
PROXY_TYPES_SURS = {"application/pdf", "application/json", "application/geo+json", "application/vnd.geo+json", "text/plain", "text/csv",
                    "image/png", "image/jpeg", "image/gif", "image/webp", "image/tiff", "application/zip", "application/octet-stream"}
PROXY_TYPES_PDF = {"application/x-pdf", "application/acrobat", "application/vnd.pdf", "text/pdf", "text/x-pdf"}   # anciens noms du PDF
_PROXY_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_PROXY_SSL = ssl.create_default_context()


def _proxy_refus(hote, raison="adresse locale, privée ou introuvable"):
    return ValueError("Hôte refusé : %s (%s)." % (str(hote)[:120], raison))


def _proxy_publique(a):
    """True si l'adresse IP est publique, ainsi que l'adresse IPv4 qu'elle contient éventuellement (IPv6 : ::ffff:…, 6to4, Teredo,
    NAT64)."""
    liees = [a]
    if a.version == 6:
        liees += [x for x in (a.ipv4_mapped, a.sixtofour, (a.teredo or (None, None))[1]) if x is not None]
        if a in _PROXY_NAT64:
            liees.append(ipaddress.IPv4Address(int(a) & 0xFFFFFFFF))
    for x in liees:
        if (not x.is_global or x.is_private or x.is_loopback or x.is_link_local or x.is_multicast or x.is_reserved
                or x.is_unspecified or any(x.version == n.version and x in n for n in PROXY_RESEAUX_REFUSES)):
            return False
    return True


def proxy_adresses(hote):
    """Résolution UNIQUE du nom → adresses IP (texte) ; ValueError si l'une d'elles n'est pas publique, ou si le nom est local ou
    introuvable."""
    h = (hote or "").strip("[]").rstrip(".").lower()
    if not h or "." not in h or h.endswith(PROXY_NOMS_LOCAUX):
        raise _proxy_refus(hote)
    try:
        infos = socket.getaddrinfo(h, 443, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP)
    except (OSError, UnicodeError):
        raise _proxy_refus(hote)
    ips = []
    for info in infos:
        if info[0] not in (socket.AF_INET, socket.AF_INET6):
            raise _proxy_refus(hote)
        try:
            a = ipaddress.ip_address(str(info[4][0]).split("%")[0])
        except ValueError:
            raise _proxy_refus(hote)
        if not _proxy_publique(a):
            raise _proxy_refus(hote)
        if str(a) not in ips:
            ips.append(str(a))
    if not ips:
        raise _proxy_refus(hote, "introuvable")
    return ips


class _ProxyConnexion(http.client.HTTPSConnection):
    """Connexion https aux SEULES adresses vérifiées par proxy_adresses (aucune autre résolution du nom), essayées l'une après
    l'autre ; SNI et certificat contrôlés sur le nom demandé ; échéance commune à tout le relais."""

    def __init__(self, hote, ips, echeance):
        super().__init__(hote, 443, timeout=PROXY_DELAI, context=_PROXY_SSL)
        self._ips, self._echeance = list(ips), echeance

    def reste(self):
        r = self._echeance - time.monotonic()
        if r <= 0:
            raise TimeoutError("Délai du relais dépassé (%d s)." % PROXY_DELAI)
        return r

    def connect(self):
        derniere = None
        for ip in self._ips:
            try:
                s = socket.create_connection((ip, 443), min(PROXY_DELAI_CONNEXION, self.reste()))
            except OSError as e:
                derniere = e
                continue
            try:
                s.settimeout(self.reste())
                self.sock = self._context.wrap_socket(s, server_hostname=self.host)
            except Exception:
                s.close()
                raise
            return
        raise derniere or OSError("Hôte injoignable.")


def proxy_navigation(en_tetes):
    """True si la requête est une navigation (page, cadre, objet) : le relais ne répond qu'aux appels de l'app (fetch)."""
    mode = (en_tetes.get("Sec-Fetch-Mode") or "").lower()
    dest = (en_tetes.get("Sec-Fetch-Dest") or "").lower()
    return mode == "navigate" or dest in PROXY_DEST_PAGE


def proxy_lire(url):
    """→ (code, type d'origine, octets, adresse finale). ValueError = refus (adresse, redirection, taille) ; autre exception =
    réseau (hôte injoignable, délai, certificat)."""
    echeance = time.monotonic() + PROXY_DELAI
    for n in range(PROXY_REDIRECTIONS + 1):
        if not isinstance(url, str) or len(url) > PROXY_URL_MAX or any(ord(ch) < 32 or ord(ch) == 127 for ch in url):
            raise ValueError("Adresse refusée (caractère de contrôle ou adresse trop longue).")
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or not u.hostname:
            raise ValueError("Redirection vers une adresse non https refusée." if n else "Seules les adresses https:// sont relayées.")
        if u.username is not None or u.password is not None:
            raise ValueError("Adresse avec identifiants refusée.")
        try:
            port = u.port
        except ValueError:
            raise ValueError("Port invalide.")
        if port not in (None, 443):
            raise ValueError("Seul le port 443 (https) est relayé.")
        try:
            hote = u.hostname.encode("idna").decode("ascii")
        except UnicodeError:
            raise ValueError("Nom d'hôte invalide.")
        if not re.fullmatch(r"[a-z0-9.-]+", hote, re.A):
            raise ValueError("Nom d'hôte invalide.")
        ips = proxy_adresses(hote)
        chemin = urllib.parse.quote(u.path or "/", safe="/%:@!$&'()*+,;=~-._")
        if u.query:
            chemin += "?" + urllib.parse.quote(u.query, safe="/%:@!$&'()*+,;=?~-._")
        c = _ProxyConnexion(hote, ips, echeance)
        try:
            c.request("GET", chemin, headers={"User-Agent": PROXY_UA, "Accept": "*/*", "Accept-Encoding": "identity",
                                              "Accept-Language": "fr-CH,fr;q=0.9,de;q=0.5", "Connection": "close"})
            s = c.sock
            s.settimeout(c.reste())
            r = c.getresponse()
            if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"):
                url = urllib.parse.urljoin(url, r.getheader("Location").strip())
                continue
            ctype = r.getheader("Content-Type") or "application/octet-stream"
            if r.status >= 400:
                return r.status, ctype, b"", url
            try:
                annonce = int(r.getheader("Content-Length") or 0)
            except ValueError:
                annonce = 0
            if annonce > PROXY_MAX:
                raise ValueError("Document trop volumineux (plus de %d Mo)." % (PROXY_MAX >> 20))
            morceaux, total = [], 0
            while not r.isclosed():     # réponse lue en entier : http.client a déjà fermé la socket
                s.settimeout(c.reste())
                bloc = r.read(1 << 18)
                if not bloc:
                    break
                total += len(bloc)
                if total > PROXY_MAX:
                    raise ValueError("Document trop volumineux (plus de %d Mo)." % (PROXY_MAX >> 20))
                morceaux.append(bloc)
            return r.status, ctype, b"".join(morceaux), url
        finally:
            c.close()
    raise ValueError("Trop de redirections (plus de %d)." % PROXY_REDIRECTIONS)


def proxy_types(ctype, corps=b""):
    """(type servi, type d'origine nettoyé) : types sûrs gardés ; anciens noms du PDF (encore envoyés par des serveurs communaux)
    et « application/octet-stream » qui commence par %PDF- servis en application/pdf (le module Parcelle & règlements reconnaît
    un règlement à ce type) ; tout autre type (HTML, SVG, XML, scripts…) servi en text/plain, jamais interprété."""
    m = re.fullmatch(r"\s*([\w.+-]+/[\w.+-]+)\s*(?:;\s*charset=\"?([\w-]{1,40})\"?)?.*", ctype or "", re.S | re.A)
    base, cs = (m.group(1).lower(), m.group(2)) if m else ("application/octet-stream", None)
    propre = base + ("; charset=" + cs if cs else "")
    if base in PROXY_TYPES_PDF or (base == "application/octet-stream" and corps[:5] == b"%PDF-"):
        return "application/pdf", propre
    if base in PROXY_TYPES_SURS:
        return propre, propre
    return "text/plain; charset=" + (cs or "utf-8"), propre


def proxy_en_tete(v, maxi=2000):
    """Valeur d'en-tête sûre (ASCII imprimable, sans retour à la ligne), pour X-Relais-URL."""
    return urllib.parse.quote(str(v or ""), safe=":/?#[]@!$&'()*+,;=%-._~ ")[:maxi]
# ── relais commun : fin ──────────────────────────────────────────────────────────────────────────────────────────────


CORPS_MAX = {"/api/commit": 32 << 20, "/api/kv": 32 << 20, "/api/valider": 1 << 16, "/api/sauvegarder": 1 << 16, "/api/import": 512 << 20}


class CorpsTropGros(Exception):
    pass


BLOC_ENVOI = 1 << 18


def ecrire_par_blocs(h, b):
    """Corps de réponse envoyé par blocs de 256 Ko : le délai du socket (H.timeout, 30 s) porte sur chaque bloc et non sur tout
    l'envoi (sendall et l'écriture TLS l'appliquent à la durée TOTALE d'un appel). Un poste lent (iPad, VPN, Wi-Fi chargé) reçoit
    ainsi un relevé de plusieurs Mo ; seul un poste qui ne lit plus rien pendant 30 s est coupé."""
    m = memoryview(b)
    for k in range(0, len(m), BLOC_ENVOI):
        h.wfile.write(m[k:k + BLOC_ENVOI])


def lire_corps(h, maxi):
    """Corps de la requête, refusé (CorpsTropGros → 413) au-delà de maxi octets annoncés ; lecture bornée par le délai du socket."""
    try:
        n = int(h.headers.get("Content-Length") or 0)
    except ValueError:
        raise ValueError("longueur invalide")
    if n < 0:
        raise ValueError("longueur invalide")
    if n > maxi:
        raise CorpsTropGros("Requête trop volumineuse (%d Mo au plus)." % max(1, maxi >> 20))
    return h.rfile.read(n) if n else b""


class H(BaseHTTPRequestHandler):
    server_version = "SUBGestion/%d" % VERSION
    sys_version = ""
    timeout = 30   # délai par lecture ou écriture : une connexion lente ou muette est fermée (ne bloque pas un fil sans fin)

    def log_message(self, fmt, *args):
        if "/api/changes" not in (getattr(self, "path", "") or ""):
            sys.stderr.write("%s %s\n" % (ip_client(self) if hasattr(self, "headers") and self.headers else self.address_string(),
                                          (fmt % args)[:500]))

    def _send(self, code, body, ctype="application/json; charset=utf-8", entetes=None):
        b = body.encode("utf-8") if isinstance(body, str) else body
        gz = len(b) > 2048 and "gzip" in (self.headers.get("Accept-Encoding") or "")
        if gz:   # JSON compressé ~10× : chargement rapide des postes en Wi-Fi
            b = gzip.compress(b, 5)
        self.send_response(code)
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (entetes or {}).items():
            self.send_header(k, v)
        self.end_headers()
        ecrire_par_blocs(self, b)

    def _vers_https(self):
        """HTTPS actif : une requête reçue en clair est renvoyée vers l'adresse chiffrée (308 : méthode et corps conservés)."""
        if not TLS_ACTIF.is_set() or getattr(self.server, "tls", False) or not PUBLIC_URL:
            return False
        if relais_local(self):   # relais local déjà chiffré (Tailscale serve, proxy DSM) : pas de renvoi
            return False
        self.send_response(308)
        self.send_header("Location", PUBLIC_URL + (self.path or "/"))
        self.send_header("Content-Length", "0")
        self.end_headers()
        return True

    def end_headers(self):
        if getattr(self.server, "tls", False):
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        BaseHTTPRequestHandler.end_headers(self)

    def _avant(self, method):
        """Contrôles communs, dans l'ordre : hôte admis (421), réseau du bureau (403), renvoi vers HTTPS (308), origine (403),
        session (ch08_gate). True = la requête suit son cours."""
        hr = hote_requete(self)
        if not hr or not hote_admis(hr[0]):
            self.close_connection = True
            self._send(421, js({"ok": False, "error": "hote", "msg": "Adresse du serveur non reconnue."}))
            return False
        if not acces_ok(self):
            self._send(403, js({"ok": False, "error": "réseau du bureau uniquement"}))
            return False
        if self._vers_https():
            return False
        if not origine_ok(self, method):
            self.close_connection = True
            self._send(403, js({"ok": False, "error": "origine", "msg": "Requête refusée : elle ne vient pas de l'app."}))
            return False
        return ch08_gate(self, method)

    def do_GET(self):
        if not self._avant("GET"):
            return
        u = urlparse(self.path); q = parse_qs(u.query)
        c = db()
        try:
            if u.path == "/api/ping":
                imp = c.execute("SELECT value FROM meta WHERE name='import_deltaproject'").fetchone()
                imp = json.loads(imp[0]) if imp else None
                if imp and MODE_BUREAU:
                    imp = {"le": imp.get("le")}   # NAS : pas de chemin de dossier
                return self._send(200, js({"ok": True, "seq": cur_seq(c), "version": VERSION, "import": imp, "aide": False,
                                           "auth": ch08_auth_on(c), "bureau": True, "page": PAGE}))
            if u.path == "/api/proxy":   # relais internet (bloc « relais commun ») : jamais servi comme page, même règles que /proxy
                if proxy_navigation(self.headers):
                    return self._send(403, js({"ok": False, "error": "Relais réservé aux appels de l'app."}))
                url = ((q.get("url") or [""])[0]).strip()
                try:
                    code, ctype, corps, fin = proxy_lire(url)
                except ValueError as e:
                    return self._send(400, js({"ok": False, "error": str(e)[:300]}))
                except Exception as e:
                    print("Relais : %r" % e, file=sys.stderr)
                    return self._send(502, js({"ok": False, "error": "Hôte injoignable."}))
                if code >= 400:
                    return self._send(502, js({"ok": False, "error": "Réponse %d de %s" % (code, urlsplit(fin).hostname or "l'hôte")}))
                servi, origine = proxy_types(ctype, corps)
                self.send_response(200)
                self.send_header("Content-Type", servi)
                self.send_header("X-Relais-Type", origine)
                self.send_header("X-Relais-URL", proxy_en_tete(fin))
                self.send_header("Content-Length", str(len(corps)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Disposition", "attachment")
                self.send_header("Content-Security-Policy", "sandbox; default-src 'none'")
                self.send_header("Cross-Origin-Resource-Policy", "same-origin")
                self.end_headers()
                ecrire_par_blocs(self, corps)
                return
            ctx = sg_contexte(self, c)
            if u.path == "/api/snapshot":
                tabs = [x for x in (q.get("t") or [""])[0].split(",") if x]
                excl = [x for x in (q.get("x") or [""])[0].split(",") if x]
                f = sg_filtre_dump(ctx, c)
                return self._send(200, dump_json(c, None, tabs or None, excl or None, f, seq_max=ctx and ctx["seq"],
                                                 vides=(SG_IDX.tables_projet | SG_T_AUTOUR) - SG_T_SALAIRES if f and ctx["profil"] != "aucun" else ()))
            if u.path == "/api/changes":
                try:
                    since = int((q.get("since") or ["0"])[0])
                except ValueError:
                    return self._send(400, js({"ok": False, "error": "since invalide"}))
                avant = sg_contexte_avant(ctx, c, since)
                return self._send(200, dump_json(c, since, garder=sg_filtre_dump(ctx, c, avant), plus=sg_entrees(ctx, c, avant, since),
                                                 seq_max=ctx and ctx["seq"]))
            if u.path == "/api/couts":   # coût du temps agrégé par projet et par phase : administrateur seulement
                try:
                    return self._send(200, js({"ok": True, "projets": sg_couts(ctx, c)}))
                except SgRefus as e:
                    return self._send(403, js({"ok": False, "error": "droits", "msg": str(e)}))
            if u.path == "/api/ids":
                try:
                    return self._send(200, js(new_ids(c, (q.get("t") or [""])[0], int((q.get("n") or ["1"])[0]))))
                except ValueError as e:
                    return self._send(400, js({"ok": False, "error": str(e)[:200]}))
            if u.path == "/fichiers/lire":   # contenu d'un fichier joint de SUBGestion (même dépôt que CH-03)
                sha = sha_valide((q.get("sha") or [""])[0])
                f = _ch03_objet(sha) if sha else None
                if not f or not os.path.isfile(f) or not sg_sha_permis(ctx, c, sha):   # hors périmètre : même réponse qu'absent
                    return self._send(404, '{"ok":false,"error":"Fichier absent du dépôt."}')
                with open(f, "rb") as fh:
                    return self._send(200, fh.read(), "application/octet-stream", {"Content-Disposition": "attachment"})
            if u.path == "/api/kv":   # données Facturation partagées (NAS)
                try:
                    since = int((q.get("since") or ["0"])[0])
                except ValueError:
                    return self._send(400, js({"ok": False, "error": "since invalide"}))
                return self._send(200, js(sg_kv_releve(self, c, since)))
            if u.path == "/api/sauvegardes":   # copies horaires : la dernière, et l'échec s'il y en a un
                if ctx is not None:
                    return self._send(403, js({"ok": False, "error": "Réservé aux administrateurs."}))
                return self._send(200, js(sauvegardes_etat()))
            if u.path == "/api/export":   # sauvegarde complète téléchargée (.json.gz)
                if not nas_admin(self, c):
                    return self._send(403, js({"ok": False, "error": "Réservé aux administrateurs."}))
                s = getattr(self, "ch08_user", None)
                journal(self, "export_base", (s or {}).get("userid", ""))
                b = gzip.compress(base_export(c).encode("utf-8"), 6)
                self.send_response(200)
                self.send_header("Content-Type", "application/gzip")
                self.send_header("Content-Disposition", 'attachment; filename="base_bureau_%s.json.gz"' % datetime.datetime.now().strftime("%Y%m%d_%H%M"))
                self.send_header("Content-Length", str(len(b)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                ecrire_par_blocs(self, b)
                return
            if u.path in ("/api/file", "/api/pdf"):   # CH-03 : fichiers du dépôt, moteurs PDF
                v = lambda k: (q.get(k) or [None])[0]
                if u.path == "/api/file" and ctx is not None:
                    if v("version") is not None:   # séquence d'un fichier : seulement s'il est visible (sinon comme jamais écrit)
                        r = ch03_seq(v("version"))
                        SG_IDX.construire(c)
                        vis = r["seq"] and not r["supprime"] and sg_garder(ctx, c, "depotfichier", str(v("version")))
                        return self._send(200, js({"ok": True, "seq": r["seq"] if vis else 0, "supprime": False}))
                    if v("sha") is not None and v("apercu") is None and v("ref") is None:
                        sha = sha_valide(v("sha"))
                        if sha and not sg_sha_permis(ctx, c, sha):
                            return self._send(404, js({"ok": False, "error": CH03_MSG["absent"]}))
                return ch03_get(self, u, q)
            f = STATIC.get(u.path)
            if f and os.path.exists(os.path.join(APP_DIR, f)):
                with open(os.path.join(APP_DIR, f), "rb") as fh:
                    return self._send(200, fh.read(), "text/html; charset=utf-8",
                                      {"Content-Security-Policy": APP_CSP, "X-Frame-Options": "SAMEORIGIN"})
            self._send(404, '{"error":"introuvable"}')
        finally:
            c.close()

    def do_POST(self):
        if not self._avant("POST"):
            return
        chemin = urlparse(self.path).path
        if chemin == "/api/modeles/zip":
            return ch10_modeles_zip(self)   # CH-10 lot 2 (base d'essai du Mac seulement)
        if chemin in CH03_POST:   # CH-03 : dépôt, génération, fusion, superposition
            if chemin == "/api/file":
                c = db()
                try:
                    ctx = sg_contexte(self, c)
                finally:
                    c.close()
                if not sg_depot_ok(ctx):
                    self._send(403, js({"ok": False, "error": "Dépôt de fichiers non permis pour votre profil."}))
                    return _ch03_vider(self)
            return ch03_post(self, chemin)
        if chemin == "/fichiers/ranger":
            return self._nas_ranger(urlparse(self.path))
        if chemin in ("/api/kv", "/api/import", "/api/valider", "/api/sauvegarder"):
            return self._nas_post(urlparse(self.path))
        if chemin != "/api/commit":
            return self._send(404, '{"error":"introuvable"}')
        c = db()
        try:
            body = lire_json(lire_corps(self, CORPS_MAX["/api/commit"]).decode("utf-8") or "{}")
            if not isinstance(body, dict) or not isinstance(body.get("ops") or [], list):
                raise ValueError("requête invalide")
            ops = [op for op in (body.get("ops") or []) if isinstance(op, dict)]
            who = ch08_who(self, c, body)   # CH-08 : session (base d'essai sans mot de passe : identité déclarée) ; None = 403 déjà envoyé
            if who is None:
                return
            ctx = sg_contexte(self, c)
            m = sg_refus_ecriture(ctx, c, ops) or sg_refus_fige(c, ops) or sg_refus_valeurs(ops) or sg_refus_suppression(c, ops)   # profils d'accès ; indices émis ; adresses ; affaire avec contenu
            if m:
                return self._send(403, js({"ok": False, "error": "droits", "msg": m}))
            seq = commit(c, ops, who, completer=lambda o: (sg_completer(ctx, c, o), sg_tache_auteur(self, ctx, c, o)))   # champs personnels cachés : gardés ; auteur des tâches
            ch08_after_commit(c, ops)
            self._send(200, js({"ok": True, "seq": seq}))
        except SgRefus as e:
            self._send(403, js({"ok": False, "error": "droits", "msg": str(e)}))
        except Conflict as e:   # version du serveur telle que ce profil peut la voir
            ctx = sg_contexte(self, c)
            items = [dict(it, val=sg_valeur_vue(ctx, c, it["t"], it["id"], it.get("val"))) for it in e.items]
            self._send(409, js({"ok": False, "conflicts": items}))
        except CorpsTropGros as e:
            self._send(413, js({"ok": False, "error": str(e)}))
            _ch03_vider(self)
        except (ValueError, KeyError, TypeError) as e:
            self._send(400, js({"ok": False, "error": str(e)[:200]}))
        except Exception as e:
            print("Erreur /api/commit : %r" % e, file=sys.stderr)
            self._send(500, js({"ok": False, "error": "Erreur du serveur."}))
        finally:
            c.close()


def _nas_post(self, u):
    """POST /api/kv {k, v, base[, import]} → {ok, ver[, v][, numeros : factures neuves renumérotées]} | 409 {conflit} ; POST /api/import[?remplacer=1][&facturation=1] (corps .json.gz ou .json,
    administrateur) → {ok, n, copie, facturation: {reprises, gardees}} ; POST /api/valider {k, id, decision, motif, le} → {ok, ver} | 409
    « change » si l'élément n'est plus celui que la personne a lu (le : son _validation.le) ; POST /api/sauvegarder {motif} → {ok, nom}
    (administrateur : copie « avant_<motif>_<date>.sqlite » dans les sauvegardes ; une seule par motif toutes les 5 minutes). Droits
    contrôlés AVANT la lecture du corps ; corps plafonnés (CORPS_MAX)."""
    c = db()
    try:
        s = getattr(self, "ch08_user", None)
        if ch08_auth_on(c) and not s:
            return self._send(401, js({"ok": False, "error": "session"}))
        who = str(s["user"].get("USERID") or s["userid"]) if s else ip_client(self)
        ctx = sg_contexte(self, c)
        if u.path == "/api/import" and not nas_admin(self, c):
            self._send(403, js({"ok": False, "error": "Réservé aux administrateurs."}))
            return _ch03_vider(self)
        if u.path == "/api/sauvegarder" and ctx is not None:   # profil administrateur (la copie reste sur le serveur)
            return self._send(403, js({"ok": False, "error": "Réservé aux administrateurs."}))
        raw = lire_corps(self, CORPS_MAX[u.path])
        if u.path == "/api/sauvegarder":   # copie immédiate de la base avant une opération de masse (07.10.2026) ; hors rotation des 48
            motif = re.sub(r"[^a-z0-9]+", "_", str((json.loads(raw.decode("utf-8") or "{}") or {}).get("motif") or "manuelle").lower()).strip("_")[:30] or "manuelle"
            os.makedirs(BACKUP_DIR, exist_ok=True)
            recentes = [x for x in os.listdir(BACKUP_DIR) if x.startswith("avant_%s_" % motif) and x.endswith(".sqlite")
                        and time.time() - os.path.getmtime(os.path.join(BACKUP_DIR, x)) < SAUV_INTERVALLE]
            if recentes:
                return self._send(200, js({"ok": True, "nom": max(recentes), "recente": True}))
            try:
                nom = sauvegarde_avant(c, motif)
            except OSError as e:
                return self._send(507, js({"ok": False, "error": "Copie impossible : %s" % e}))
            journal(self, "copie_base", who, nom)
            return self._send(200, js({"ok": True, "nom": nom}))
        if u.path == "/api/valider":   # contrats / factures « à valider » : décision de l'administrateur
            body = json.loads(raw.decode("utf-8"))
            ver = sg_valider(ctx, c, str(body.get("k") or ""), str(body.get("id") or ""), str(body.get("decision") or ""), body.get("motif"), who,
                             body.get("le"))
            return self._send(200, js({"ok": True, "ver": ver}))
        if u.path == "/api/kv":
            body = json.loads(raw.decode("utf-8"))
            k, v = str(body.get("k") or ""), body.get("v")
            v = None if v is None else str(v)
            if v is not None:
                refuser_nombres(v)
            auteur = who if ch08_auth_on(c) else str(body.get("who") or who)   # avec mot de passe : l'auteur est celui de la session
            base, refus = None if body.get("base") is None else int(body["base"]), None
            row = c.execute("SELECT v, ver FROM kv WHERE k=?", (k,)).fetchone()
            try:
                v2 = sg_kv_ecrire(ctx, c, k, v, auteur)   # profils d'accès : fusion, « à valider »
            except SgRefus as e:
                if e.permanent:
                    raise
                refus = e
            # poste en retard (l'ajout d'un collègue, une affaire qui vient de lui être attribuée ne sont pas des suppressions), ou qui n'a jamais
            # reçu cette donnée (sans version)
            if row and base != sg_kv_ver(ctx, c, k, row[1]):
                raise Conflict([{"k": k, "v": row[0], "ver": row[1]}])
            if refus:
                raise refus
            numeros = []
            if k == "sa_factures5" and body.get("import") is not True:   # sauvegarde importée : ses numéros, tels quels
                v2, numeros = sg_numeros_libres(row[0] if row else None, v2)
            ver = kv_put(c, k, v2, row[1] if row else base, auteur)
            vue = sg_kv_lire(sg_contexte(self, c), c, {k: {"v": v2, "ver": ver}}).get(k, {}).get("v")
            return self._send(200, js(dict({"ok": True, "ver": ver}, **({"v": vue} if vue != v else {}), **({"numeros": numeros} if numeros else {}))))
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        oui = lambda nom: (parse_qs(u.query).get(nom) or ["0"])[0] == "1"
        n, copie, fact = base_import(c, lire_json(raw.decode("utf-8")), oui("remplacer"), s["user"] if s else None, oui("facturation"))
        journal(self, "import_base", who, "%d enregistrements%s%s" % (n, " ; copie " + copie if copie else "",
                                                                     " ; Facturation : " + ", ".join(fact["reprises"]) if fact["reprises"] else ""))
        return self._send(200, js({"ok": True, "n": n, "copie": copie, "facturation": fact}))
    except SgRefus as e:
        return self._send(403, sg_refus_json(e))
    except SgChange as e:
        return self._send(409, js({"ok": False, "error": "change", "msg": str(e)}))
    except Conflict as e:
        it = e.items[0]
        if "k" in it:   # version du serveur réduite au périmètre du poste
            ctx = sg_contexte(self, c)
            it = dict(it, ver=sg_kv_ver(ctx, c, it["k"], it["ver"]), v=sg_kv_lire(ctx, c, {it["k"]: {"v": it["v"], "ver": it["ver"]}}).get(it["k"], {}).get("v"))
        return self._send(409, js({"ok": False, "conflit": it}))
    except CorpsTropGros as e:
        self._send(413, js({"ok": False, "error": str(e)}))
        return _ch03_vider(self)
    except OSError as e:
        print("Erreur %s : %r" % (u.path, e), file=sys.stderr)
        return self._send(507, js({"ok": False, "error": "Opération impossible : copie de sécurité ou disque (%s)." % (e.strerror or e)}))
    except (ValueError, KeyError, TypeError) as e:
        return self._send(400, js({"ok": False, "error": str(e)[:300]}))
    except Exception as e:
        print("Erreur %s : %r" % (u.path, e), file=sys.stderr)
        return self._send(500, js({"ok": False, "error": "Erreur du serveur."}))
    finally:
        c.close()


H._nas_post = _nas_post


def _nas_ranger(self, u):
    """POST /fichiers/ranger?sha=… (corps = contenu) : rangé par empreinte dans le dépôt CH-03 (fichiers/objets/<2>/<sha>).
    Droit « documents : dépôt » ; espace libre contrôlé ; auteur noté (il peut relire ce qu'il a déposé avant d'enregistrer la fiche)."""
    c = db()
    try:
        ctx = sg_contexte(self, c)
        if not sg_depot_ok(ctx):
            self._send(403, js({"ok": False, "error": "Dépôt de fichiers non permis pour votre profil."}))
            return _ch03_vider(self)
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if n < 0 or n > CH03_MAX:
            self._send(413, js({"ok": False, "error": "Fichier trop volumineux (25 Mo au plus)."}))
            return _ch03_vider(self)
        try:
            _ch03_libre()
        except CH03_Erreur as e:
            self._send(e.code, js({"ok": False, "error": str(e)}))
            return _ch03_vider(self)
        data = self.rfile.read(n)
        sha = hashlib.sha256(data).hexdigest()
        if ((parse_qs(u.query).get("sha") or [sha])[0]).lower() != sha:
            return self._send(400, js({"ok": False, "error": "Empreinte incorrecte."}))
        f = _ch03_objet(sha)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if not os.path.exists(f):
            tmp = f + ".%s.tmp" % secrets.token_hex(6)
            with open(tmp, "wb") as fh:
                fh.write(data)
            os.replace(tmp, f)
        depot_auteur(c, sha, getattr(self, "ch08_user", None))
        return self._send(200, js({"ok": True, "sha": sha, "taille": len(data)}))
    finally:
        c.close()


H._nas_ranger = _nas_ranger


def depot_auteur(c, sha, s):
    """note qui a déposé ce contenu (lecture permise à son auteur avant que la fiche du fichier soit enregistrée)"""
    sha = sha_valide(sha)
    if not s or not sha:
        return
    with _wlock:
        c.execute("INSERT INTO depot_auteur VALUES(?,?,?) ON CONFLICT(sha, appuser_id) DO UPDATE SET ts=excluded.ts",
                  (sha, str(s["user"].get("ID")), time.time()))
        c.commit()


class ServeurBorne(ThreadingHTTPServer):
    """Nombre de connexions simultanées borné (128 en tout, 24 par adresse hors relais local) : au-delà, la connexion est fermée
    aussitôt (une avalanche de connexions lentes n'épuise ni les fils ni la mémoire)."""
    daemon_threads = True
    places_max, places_ip = 128, 24

    def __init__(self, *a, **k):
        self._places = threading.BoundedSemaphore(self.places_max)
        self._par_ip, self._par_ip_lock = {}, threading.Lock()
        ThreadingHTTPServer.__init__(self, *a, **k)

    def process_request(self, request, client_address):
        ip = client_address[0] if client_address else ""
        local = ip in ("127.0.0.1", "::1")
        with self._par_ip_lock:
            if not local and self._par_ip.get(ip, 0) >= self.places_ip:
                self.shutdown_request(request)
                return
            if not self._places.acquire(blocking=False):
                self.shutdown_request(request)
                return
            if not local:
                self._par_ip[ip] = self._par_ip.get(ip, 0) + 1
        try:
            ThreadingHTTPServer.process_request(self, request, client_address)
        except Exception:
            self._liberer(ip, local)
            raise

    def _liberer(self, ip, local):
        with self._par_ip_lock:
            if not local:
                n = self._par_ip.get(ip, 1) - 1
                if n > 0:
                    self._par_ip[ip] = n
                else:
                    self._par_ip.pop(ip, None)
        self._places.release()

    def process_request_thread(self, request, client_address):
        ip = client_address[0] if client_address else ""
        try:
            ThreadingHTTPServer.process_request_thread(self, request, client_address)
        finally:
            self._liberer(ip, ip in ("127.0.0.1", "::1"))


class ServeurTLS(ServeurBorne):
    """HTTPS : la négociation TLS se fait dans le fil de la requête (un poste lent ne bloque pas les autres)."""
    tls = True

    def __init__(self, adresse, handler, ctx):
        self.ctx = ctx
        ServeurBorne.__init__(self, adresse, handler)

    def finish_request(self, request, client_address):
        request.settimeout(30)
        try:
            request = self.ctx.wrap_socket(request, server_side=True)
        except (ssl.SSLError, OSError):
            return
        ServeurBorne.finish_request(self, request, client_address)   # délai de 30 s par opération reposé par le gestionnaire (H.timeout)


def tls_boucle():
    """Attend le certificat (premier envoi par le conteneur « certificat »), démarre HTTPS, recharge le certificat toutes les 6 h."""
    ctx, srv = None, None
    while True:
        try:
            if os.path.isfile(TLS_CERT) and os.path.isfile(TLS_KEY):
                if ctx is None:
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
                ctx.load_cert_chain(TLS_CERT, TLS_KEY)   # les nouvelles connexions prennent le certificat renouvelé
                if srv is None:
                    srv = ServeurTLS(("0.0.0.0", TLS_PORT), H, ctx)
                    threading.Thread(target=srv.serve_forever, daemon=True).start()
                    TLS_ACTIF.set()
                    print("HTTPS actif : %s (port %d)" % (PUBLIC_URL or "https://…", TLS_PORT), file=sys.stderr)
                time.sleep(6 * 3600)
                continue
            print("HTTPS : certificat attendu (%s) ; d'ici là, connexion seulement par le VPN (relais local)." % TLS_CERT, file=sys.stderr)
        except Exception as e:
            print("HTTPS impossible :", e, file=sys.stderr)
        time.sleep(60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--importer-deltaproject", metavar="DOSSIER_EXTRACTION", help="reprise d'une extraction (Mac seulement)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--importer-base", metavar="FICHIER",
                    help="importer une base exportée par SUBGestion (.json.gz ou .json) ; base non vide : ajouter --remplacer")
    ap.add_argument("--remplacer", action="store_true", help="avec --importer-base : remplacer la base (copie de sécurité faite avant)")
    ap.add_argument("--mot-de-passe", metavar="USERID",
                    help="définir le mot de passe d'un compte (demandé deux fois) ; ses sessions sont fermées (secours, accès au NAS requis)")
    ap.add_argument("--administrateur", action="store_true",
                    help="avec --mot-de-passe : donner à ce compte le profil administrateur (premier administrateur d'une base)")
    ap.add_argument("--facturation", action="store_true",
                    help="avec --importer-base : remplacer aussi les données de Facturation du bureau par celles du fichier")
    a = ap.parse_args()
    if a.administrateur and not a.mot_de_passe:
        ap.error("--administrateur s'emploie avec --mot-de-passe USERID")
    if a.remplacer and not a.importer_base:
        ap.error("--remplacer s'emploie avec --importer-base FICHIER")
    if a.facturation and not a.importer_base:
        ap.error("--facturation s'emploie avec --importer-base FICHIER")
    fermer_fichiers()
    c = init_db()
    if a.importer_base or a.mot_de_passe:
        return ch08_cli(c, a)   # commandes locales (terminal du conteneur sur le NAS, ou Mac)
    if a.importer_deltaproject:
        return import_deltaproject(c, a.importer_deltaproject, a.force)
    if MODE_BUREAU:
        if not ch08_administrateurs(c):
            print("⚠ Aucun administrateur ne peut se connecter. Dans le terminal du conteneur : python3 /app/serveur_deltasub.py "
                  "--mot-de-passe <NOM_D_UTILISATEUR> --administrateur  (base vide : d'abord --importer-base <fichier>).", file=sys.stderr)
        print("Hôtes admis : %s, adresses IP du réseau local et du VPN." % ", ".join(sorted(HOTES_NOMS)), file=sys.stderr)
    c.close()
    threading.Thread(target=backup_loop, daemon=True).start()
    if TLS_CERT and TLS_KEY:
        threading.Thread(target=tls_boucle, daemon=True).start()   # HTTPS dès que le certificat est là
    srv = ServeurBorne(("0.0.0.0", a.port), H)
    print("SUBGestion — http://%s.local:%d/   (base : %s)" % (os.uname().nodename.split(".")[0], a.port, DB_PATH))
    print(ch03_info())   # CH-03
    srv.serve_forever()


if __name__ == "__main__":
    main()
