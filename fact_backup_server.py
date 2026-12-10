#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Serveur de sauvegarde local — Substances Architectes / Facturation et SUBGestion
================================================================================

Permet aux apps (Facturation.html, SUBGestion, DeltaSub) d'écrire de vraies sauvegardes sur le disque du Mac, d'enregistrer
et d'ouvrir les PDF, d'ouvrir les annexes, de préparer un brouillon Apple Mail, de créer un PDF à partir d'une page HTML
(Chrome sans fenêtre) et de relayer quelques sites publics (module Parcelle & règlements).

LANCEMENT (toujours en mode isolé) :
    python3 -I fact_backup_server.py
    python3 -I fact_backup_server.py --oublier     retire toutes les autorisations données aux pages (clés) et les fichiers
                                                   autorisés, puis s'arrête ; le serveur en marche en tient compte aussitôt

Le serveur n'écoute que sur 127.0.0.1:7788. Laissez cette fenêtre ouverte pendant que vous utilisez l'app.

SÉCURITÉ (09.12.2026, contrat « serveur de sauvegarde du Mac » version 2, précisions du 10.12.2026) :
  - chaque requête, sauf GET /ping et POST /appairer, porte l'en-tête « X-SG-Cle: <clé> » ; sans clé valide : 401
    {"erreur":"cle"} ;
  - une page obtient sa clé par POST /appairer : le Mac affiche « Autoriser <origine> à utiliser le serveur de sauvegarde ? » ;
    la clé (aléatoire, une par origine) est gardée dans ~/Library/Application Support/SUBGestion/ (droits 0600) ;
  - CORS : seulement les origines utiles (page ouverte par double-clic « null », ports d'aperçu de localhost / 127.0.0.1,
    adresses du NAS), jamais « * » ; en-tête Host contrôlé (rebinding DNS) ;
  - chemins limités : sauvegardes et PDF dans leurs dossiers ; CONTENU d'une annexe (/rawpath, /copypath) seulement pour un
    fichier choisi dans le Finder (/pickfile) ou accepté une fois dans la fenêtre du Mac « … demande à lire le contenu de … »,
    et pour la page (ORIGINE) qui l'a choisi ou accepté seulement : une autre origine repasse par la fenêtre ou par un nouveau
    choix (une annexe choisie dans Facturation ouverte par double-clic ne vaut pas pour SUBGestion 3 servi par le NAS) ;
    un même dossier reste le même dossier quelle que soit son écriture (autre casse, « /System/Volumes/Data/… ») : forme
    unique lue sur le disque (celle du plus proche dossier existant pour un chemin absent) ;
    OUVRIR / MONTRER une annexe (/openpath, /revealpath) aussi sous les dossiers de projets (/Volumes, ~/Documents,
    ~/Desktop) ; ailleurs, fenêtre du Mac ; jamais de fichier caché, de bibliothèque d'un compte (…/Users/<nom>/Library, sauf
    iCloud Drive et CloudStorage, avec la fenêtre) ni de dossier système d'un autre disque ;
  - fenêtres du Mac : « Refuser » cliqué → attente 1, 5 puis 15 min avant une nouvelle fenêtre pour la même page ; fenêtre
    restée sans réponse → 1 min (ne compte pas comme un refus) ; fenêtre impossible (automatisation refusée par macOS) → 503
    {"erreur":"fenetre"} avec la marche à suivre ;
  - écritures atomiques (fichier temporaire du même dossier, puis nom définitif d'un coup) ;
  - aucun écrasement silencieux : PDF, sauvegardes et copies prennent un nom libre (« nom (2).pdf ») ; remplacement d'un PDF
    seulement sur demande (remplace=1), l'ancienne version étant gardée dans « Anciennes versions » ;
  - /html2pdf : la page est servie une seule fois en http par ce serveur avec une CSP stricte (ni script, ni ressource autre
    que data:), Chrome sans réseau (ni fichiers locaux, ni réseau local, ni internet) ;
  - /proxy : https sur le port 443 seulement, adresses vérifiées puis utilisées telles quelles (une seule résolution DNS),
    redirections https seulement, jamais servi comme page (navigation refusée, « Content-Disposition: attachment », CSP
    sandbox, HTML / SVG / XML / scripts servis en text/plain) ; même relais que /api/proxy du serveur du NAS (bloc commun).

DOSSIERS :
    Sauvegardes Facturation : « Sauvegarde Facturation » à côté de ce fichier (variable FACT_BACKUP_DIR pour le changer).
    Base de gestion         : « Sauvegarde Gestion » à côté de ce fichier (variable GESTION_BACKUP_DIR).
    Clés et chemins choisis : ~/Library/Application Support/SUBGestion (variable SG_CLE_DIR).
    Dossiers des annexes    : /Volumes, ~/Documents, ~/Desktop (variable SG_ANNEXES_RACINES, chemins séparés par « : »).
    Port                    : 7788 (variable FACT_BACKUP_PORT, pour les essais sur une copie).
    Origines supplémentaires: variable SG_ORIGINES (séparées par des virgules ; la clé reste obligatoire).
"""

import errno
import fcntl
import glob
import hashlib
import hmac
import http.client
import http.server
import ipaddress
import json
import mimetypes
import os
import re
import secrets
import shutil
import signal
import socket
import socketserver
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import zlib
from contextlib import contextmanager
from html import unescape as _sans_entites

# ─────────────────────────── CONFIG ───────────────────────────
PORT = int(os.environ.get("FACT_BACKUP_PORT", "7788"))
_HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.environ.get("FACT_BACKUP_DIR", os.path.join(_HERE, "Sauvegarde Facturation"))
PREFIX = "facturation_data_"          # préfixe des fichiers de sauvegarde Facturation
GESTION_DIR = os.environ.get("GESTION_BACKUP_DIR", os.path.join(_HERE, "Sauvegarde Gestion"))
FICHIERS_DIR = os.path.join(GESTION_DIR, "fichiers")          # contenus des fichiers joints, rangés par empreinte
ANCIEN_DEPOT = os.path.join(_HERE, "Sauvegarde DeltaSub", "fichiers", "objets")   # ancien dépôt (lecture)
GESTION_PREFIX = "deltasub_base_"
GESTION_MOTIF = GESTION_PREFIX + "*.json.gz"                                            # liste, rotation
RX_NOM_GESTION = re.compile(re.escape(GESTION_PREFIX) + r"\d{8}_\d{4,6}\.json\.gz")    # /gestion/lire
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CLE_DIR = os.environ.get("SG_CLE_DIR") or os.path.expanduser("~/Library/Application Support/SUBGestion")
CLES_FICHIER = os.path.join(CLE_DIR, "cles_serveur_sauvegarde.json")
CHOIX_FICHIER = os.path.join(CLE_DIR, "chemins_choisis_serveur_sauvegarde.json")
VERSION = 2

# Origines admises (CORS). « null » = page ouverte par double-clic (file://). La clé reste toujours exigée.
PORTS_APERCU = (7654, 7655, 7656, 7790, 7791, 7792, 7796, 7797, 7798, 7799, 7801, 7802, 7803)
ORIGINES_NAS = ("https://gestion.substances.ch:7443", "https://nas-substances.tail7f12b9.ts.net")
ORIGINES = {"null"}
ORIGINES.update("http://%s:%d" % (h, p) for h in ("localhost", "127.0.0.1") for p in PORTS_APERCU)
ORIGINES.update(ORIGINES_NAS)
ORIGINES.update(o.strip().rstrip("/") for o in os.environ.get("SG_ORIGINES", "").split(",") if o.strip())

# Tailles maximales des corps reçus (octets)
MAX_SAVE = 100 << 20            # sauvegarde Facturation (JSON)
MAX_SAVEAS = 100 << 20
MAX_PDF = 200 << 20
MAX_GESTION = 500 << 20         # base de gestion compressée
MAX_GESTION_DECOMP = 4 << 30    # … une fois décompressée
MAX_FICHIER = 30 << 20          # fichier joint (l'app en accepte 25 Mo)
MAX_HTML = 50 << 20
MAX_LECTURE = 200 << 20         # fichier d'annexe servi par /rawpath
EXT_SAVEAS = (".json", ".csv", ".tsv", ".txt", ".rtf", ".pdf")
# Types jamais ouverts par /openpath (applications, scripts, raccourcis, pages actives…)
EXT_ACTIFS = {
    ".app", ".command", ".tool", ".sh", ".zsh", ".bash", ".csh", ".ksh", ".fish", ".py", ".pyc", ".pyw", ".pl", ".rb",
    ".php", ".js", ".mjs", ".jse", ".jar", ".class", ".scpt", ".scptd", ".applescript", ".workflow", ".wflow", ".action",
    ".terminal", ".term", ".fileloc", ".inetloc", ".webloc", ".url", ".pkg", ".mpkg", ".dmg", ".iso", ".img",
    ".sparseimage", ".sparsebundle", ".prefpane", ".kext", ".plugin", ".bundle", ".framework", ".dylib", ".so", ".exe",
    ".bat", ".cmd", ".com", ".vbs", ".ps1", ".lnk", ".desktop", ".definition", ".shortcut", ".mobileconfig",
    ".configprofile", ".osax", ".xpc", ".service", ".appex", ".saver", ".qlgenerator", ".mdimporter", ".widget", ".wdgt",
    ".systemextension", ".ipa", ".html", ".htm", ".xhtml", ".shtml", ".svg", ".svgz", ".mht", ".mhtml", ".webarchive",
    ".xml", ".plist", ".install", ".dist", ".slpkg", ".zshrc", ".scr", ".msi", ".appimage", ".run", ".bin",
    # raccourcis réseau du Finder (montent un partage, ouvrent un partage d'écran)
    ".afploc", ".smbloc", ".ftploc", ".vncloc", ".atloc", ".nfsloc", ".davloc",
    # import dans le trousseau, Calendrier, Contacts ; documents à macros ; extensions de Mail ; applications Java
    ".cer", ".crt", ".der", ".pem", ".p7b", ".p7c", ".p12", ".pfx", ".keychain", ".ics", ".vcs", ".vcf",
    ".docm", ".dotm", ".xlsm", ".xltm", ".xlam", ".pptm", ".potm", ".ppam", ".mailbundle", ".jnlp",
    # diaporama et classeurs à macros (ouverts directement), compléments Excel, profils d'installation, fichier du trousseau
    ".ppsm", ".sldm", ".xlsb", ".xla", ".xlm", ".mobileprovision", ".provisionprofile", ".keychain-db",
}
# Types servis en texte brut par /rawpath (jamais interprétés)
TYPES_ACTIFS = ("text/html", "application/xhtml+xml", "image/svg+xml", "text/xml", "application/xml",
                "application/javascript", "text/javascript", "application/x-javascript", "text/x-javascript")
# ───────────────────────────────────────────────────────────────

os.makedirs(BASE_DIR, exist_ok=True)


def _ts():
    return time.strftime("%Y%m%d_%H%M%S")


def _journal(*a):
    """Petit journal dans la fenêtre du serveur (jamais de contenu, seulement l'événement)."""
    try:
        print(time.strftime("%H:%M:%S"), *a, flush=True)
    except Exception:
        pass


def _erreur_os(e):
    """Message d'erreur sans chemin (pas de divulgation)."""
    return getattr(e, "strerror", None) or e.__class__.__name__


# ── Dossier privé : clés et chemins choisis (0700 / 0600) ─────────────────────────────────────────────────────────────
_VERROU_STOCK = threading.Lock()


def _dossier_prive():
    os.makedirs(CLE_DIR, mode=0o700, exist_ok=True)
    st = os.lstat(CLE_DIR)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise RuntimeError("Dossier des clés refusé (lien, autre propriétaire) : %s" % CLE_DIR)
    if stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(CLE_DIR, 0o700)


def _lire_json(f, defaut):
    try:
        st = os.lstat(f)
        if stat.S_ISLNK(st.st_mode) or st.st_uid != os.getuid():
            return defaut
        with open(f, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, type(defaut)) else defaut
    except (OSError, ValueError):
        return defaut


def _ecrire_json(f, obj):
    _dossier_prive()
    _remplacer_atomique(f, json.dumps(obj, ensure_ascii=False, indent=1).encode("utf-8"), 0o600)   # créé en 0600


def _origine_normale(o):
    if o is None:
        return None
    o = o.strip()
    if o in ("null", "file://"):
        return "null"
    return o.rstrip("/")


_CLES = {}       # origine → clé
_CHOIX = {"dossiers": [], "fichiers": []}   # (origine, chemin réel) autorisés : choisis dans le Finder (/pickdir, /pickfile)
                                            # ou acceptés dans la fenêtre « … demande à lire / ouvrir le fichier … », pour la
                                            # page (origine) qui l'a fait SEULEMENT ; entrées sans origine ignorées
_SIG = {"cles": None, "choix": None}         # état des deux fichiers au dernier chargement (relus s'ils changent)
CHOIX_MAX = 10000          # chemins retenus par genre (les plus récemment UTILISÉS sont gardés, voir _utiliser_choix)
CHOIX_RECENTS = 200        # un chemin parmi les 200 derniers n'est pas réécrit à chaque usage (pas d'écriture à chaque lecture)


def _signature(f):
    try:
        st = os.lstat(f)
    except OSError:
        return None
    return (st.st_ino, st.st_size, st.st_mtime_ns)


def _rafraichir_stock():
    """À appeler sous _VERROU_STOCK. Relit les clés et les chemins choisis s'ils ont changé sur le disque (« --oublier » lancé
    pendant que le serveur tourne, autre instance) ; fichier absent = aucune clé / aucun chemin. La mémoire n'est jamais la
    référence : c'est toujours le fichier."""
    global _CLES, _CHOIX
    s = _signature(CLES_FICHIER)
    if s != _SIG["cles"]:
        d = _lire_json(CLES_FICHIER, {})
        cles = {}
        for o, v in ((d.get("cles") if isinstance(d.get("cles"), dict) else None) or {}).items():
            c = v.get("cle") if isinstance(v, dict) else None
            if isinstance(c, str) and len(c) >= 32:
                cles[o] = c
        _CLES, _SIG["cles"] = cles, s
    s = _signature(CHOIX_FICHIER)
    if s != _SIG["choix"]:
        c = _lire_json(CHOIX_FICHIER, {})
        _CHOIX = {g: [tuple(p) for p in (c.get(g) or []) if isinstance(p, list) and len(p) == 2
                      and all(isinstance(x, str) for x in p)][-CHOIX_MAX:] for g in ("dossiers", "fichiers")}
        _SIG["choix"] = s


def _charger_stock():
    _dossier_prive()
    with _VERROU_STOCK:
        _SIG["cles"] = _SIG["choix"] = None
        _rafraichir_stock()
    for f in (CLES_FICHIER, CHOIX_FICHIER):
        if os.path.isfile(f) and not os.path.islink(f) and stat.S_IMODE(os.stat(f).st_mode) != 0o600:
            os.chmod(f, 0o600)


def _cle_de(origine, creer=False):
    with _VERROU_STOCK:
        _rafraichir_stock()
        c = _CLES.get(origine)
        if c or not creer:
            return c
        c = secrets.token_urlsafe(32)
        d = _lire_json(CLES_FICHIER, {})
        cles = d.get("cles") if isinstance(d.get("cles"), dict) else {}
        cles[origine] = {"cle": c, "le": time.strftime("%Y-%m-%dT%H:%M:%S")}
        _ecrire_json(CLES_FICHIER, {"version": 1, "cles": cles})
        _SIG["cles"] = None          # relu depuis le fichier à la prochaine requête
        _rafraichir_stock()
        return c


def _ecrire_choix():
    """Sous _VERROU_STOCK : écrit le registre des chemins puis le relit (le fichier reste la référence)."""
    _ecrire_json(CHOIX_FICHIER, _CHOIX)
    _SIG["choix"] = None
    _rafraichir_stock()


def _autorisation(origine, reel):
    """Entrée du registre des chemins autorisés : (origine de la page, chemin réel sous sa forme unique)."""
    return (origine, reel)


def _noter_choix(genre, chemin, origine):
    reel = _chemin_reel(chemin) or os.path.realpath(chemin)
    e = _autorisation(origine, reel)
    with _VERROU_STOCK:
        _rafraichir_stock()          # repartir du fichier (« --oublier » a pu le retirer)
        _CHOIX[genre] = ([p for p in _CHOIX[genre] if p != e] + [e])[-CHOIX_MAX:]
        _ecrire_choix()
    return reel


def _est_choisi(reel, origine, genres=("fichiers", "dossiers")):
    """Chemin autorisé pour CETTE page (origine) : un accord ne vaut jamais pour une autre page."""
    with _VERROU_STOCK:
        _rafraichir_stock()
        return any(_autorisation(origine, reel) in _CHOIX[g] for g in genres)


def _utiliser_choix(reel, origine):
    """Un chemin autorisé vient de servir : il remonte en tête du registre (ordre d'usage récent), sans écriture s'il est déjà
    parmi les plus récents."""
    e = _autorisation(origine, reel)
    with _VERROU_STOCK:
        _rafraichir_stock()
        for g in ("fichiers", "dossiers"):
            lst = _CHOIX[g]
            if e in lst and e not in lst[-CHOIX_RECENTS:]:
                _CHOIX[g] = [p for p in lst if p != e] + [e]
                _ecrire_choix()
                return


def _racines():
    brut = os.environ.get("SG_ANNEXES_RACINES")
    lst = brut.split(":") if brut else ["/Volumes", "~/Documents", "~/Desktop"]
    out = []
    for r in lst:
        r = r.strip()
        if r:
            out.append(_chemin_reel(r) or os.path.realpath(os.path.expanduser(r)))
    return out


def _sous(chemin, racine):
    try:
        return os.path.commonpath([chemin, racine]) == racine
    except ValueError:
        return False


SYSTEME = ("library", "system", "private", "usr", "bin", "sbin", "etc", "var", "cores", "opt")   # en minuscules (casefold)


NUAGE = ("mobile documents", "cloudstorage")   # iCloud Drive, Dropbox / OneDrive / Google Drive (dans ~/Library), minuscules


ALIAS_DONNEES = "/System/Volumes/Data"      # macOS : /System/Volumes/Data/… est le même dossier que /…
_O_EVENEMENTS = getattr(os, "O_EVTONLY", 0x8000 if sys.platform == "darwin" else 0)   # ouvrir sans lire (ni droit de lecture)


def _sans_alias(chemin):
    a = ALIAS_DONNEES.casefold() + os.sep
    return chemin[len(ALIAS_DONNEES):] if chemin.casefold().startswith(a) else chemin


def _comparable(chemin):
    """Écriture de comparaison d'un chemin, comme le disque du Mac le compare : sans la casse, accents sous une seule forme (« é »
    d'un bloc, NFC : clavier, page web ; ou « e » suivi de son accent, NFD : noms créés par d'anciens logiciels) et sans l'alias
    « /System/Volumes/Data ». Pour comparer seulement, jamais pour ouvrir un fichier."""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", _sans_alias(chemin)).casefold())


def _chemin_sensible(reel):
    """Fichier ou dossier caché, bibliothèque d'un compte (…/Users/<nom>/Library : navigateur, trousseau…, sauf les dossiers
    de documents en nuage ~/Library/Mobile Documents et ~/Library/CloudStorage) ou dossier système d'un autre disque monté
    (/Volumes/<disque>/Library, /System…). Le chemin reçu est d'ordinaire déjà sous sa forme unique (_forme_unique) ; la
    comparaison reste SANS la casse et sans l'alias « /System/Volumes/Data » (_sans_alias) pour les cas où le disque n'a pas
    pu la donner (noms absents du disque, gardés tels qu'écrits ; lien dur ; chemin spécial) : le disque du Mac ignore la
    casse (« library » = « Library »)."""
    parts = [c.casefold() for c in _sans_alias(reel).split(os.sep) if c]
    if any(c.startswith(".") for c in parts):
        return True
    for i, c in enumerate(parts):
        if c == "library" and i >= 2 and parts[i - 2] == "users":
            if not (i + 1 < len(parts) and parts[i + 1] in NUAGE):
                return True
    if len(parts) >= 3 and parts[0] == "volumes" and parts[2] in SYSTEME:
        return True
    return False


def _forme_unique(reel):
    """Forme unique d'un chemin réel : casse et forme des accents du disque, sans l'alias de macOS « /System/Volumes/Data »
    (os.path.realpath garde l'écriture reçue et l'alias). Les registres, les dossiers de projets et les dossiers de destination
    comparent donc un même dossier, quelle que soit la façon de l'écrire. Chemin absent : forme unique de son plus proche
    dossier existant, suivie des noms qui manquent tels qu'écrits (un fichier absent d'un dossier de projets est reconnu
    comme tel : 404 « Fichier introuvable. »)."""
    tete, reste = reel, []
    while not os.path.lexists(tete):
        haut, nom = os.path.split(tete)
        if haut == tete:
            return reel
        tete, reste = haut, [nom] + reste
    base = _forme_existante(tete)
    return os.path.join(base, *reste) if reste else base


def _forme_existante(reel):
    """Forme unique d'un chemin réel EXISTANT (fichier ou dossier), lue sur le disque. Gardée seulement si le disque rend le
    même chemin à l'écriture près (_comparable ; jamais un autre nom du même fichier, par exemple un lien dur) ; sinon, ou pour un
    chemin spécial, le chemin tel quel."""
    if not hasattr(fcntl, "F_GETPATH"):
        return reel
    try:
        st = os.lstat(reel)
        if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
            return reel
        fd = os.open(reel, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | _O_EVENEMENTS)
        try:
            brut = fcntl.fcntl(fd, fcntl.F_GETPATH, bytes(1024))
        finally:
            os.close(fd)
        canon = os.fsdecode(brut.split(b"\0", 1)[0])
    except (OSError, ValueError):
        return reel
    if canon and _comparable(canon) == _comparable(reel):
        return canon
    return reel


def _chemin_reel(brut):
    """Chemin absolu réel (liens résolus, forme unique : voir _forme_unique) d'un chemin reçu, ou None."""
    if not isinstance(brut, str):
        return None
    brut = brut.strip()
    if not brut or "\x00" in brut or len(brut) > 4096:
        return None
    p = os.path.expanduser(brut)
    if not os.path.isabs(p):
        return None
    try:
        return _forme_unique(os.path.realpath(p))
    except (OSError, ValueError):
        return None


RACINES = _racines()


def _existe(reel, genre):
    if genre == "fichier":
        return os.path.isfile(reel)
    if genre == "dossier":
        return os.path.isdir(reel)
    return os.path.exists(reel)


def _chemin_admis(brut, genre, usage, origine):
    """→ (chemin réel ou None, état).
    genre : « fichier » (fichier existant), « dossier » (dossier existant), « tout » (fichier ou dossier existant).
    usage : « lire » (le CONTENU est rendu à la page : /rawpath, source de /copypath) — admis seulement si le chemin a été
            autorisé POUR CETTE ORIGINE (choisi dans le Finder par /pickfile ou /pickdir, ou accepté dans la fenêtre du Mac) ;
            « ouvrir » / « montrer » (/openpath, /revealpath, destination d'une copie : rien n'est rendu) — admis aussi sous les
            dossiers de projets (RACINES).
    état : « ok », « introuvable », « protege » (fichier caché, bibliothèque du compte, dossier système),
           « a_confirmer » (existe, mais doit être accepté dans une fenêtre du Mac),
           « absent » (n'existe pas, et aurait dû être accepté dans une fenêtre : pendant l'attente qui suit un refus, il
           répond comme un fichier présent, pour qu'une page ne puisse pas sonder l'existence des fichiers)."""
    reel = _chemin_reel(brut)
    if not reel:
        return None, "introuvable"
    if _est_choisi(reel, origine):
        return (reel, "ok") if _existe(reel, genre) else (None, "introuvable")
    if _chemin_sensible(reel):
        return None, "protege"
    sans_question = usage != "lire" and any(_sous(reel, r) for r in RACINES)
    if not _existe(reel, genre):
        return None, ("introuvable" if sans_question else "absent")
    return reel, ("ok" if sans_question else "a_confirmer")


def _dossier_destination(brut, origine):
    """Dossier de destination admis (/copypath, /copypdf) : dossier choisi par /pickdir, ou sous les dossiers de projets."""
    reel, etat = _chemin_admis(brut, "dossier", "ouvrir", origine)
    return reel if etat == "ok" else None


def _ouvrable(reel):
    """/openpath : refuse applications, scripts, raccourcis, pages actives et fichiers sans extension."""
    nom = os.path.basename(reel.rstrip("/"))
    ext = os.path.splitext(nom)[1].lower()
    if ext in EXT_ACTIFS:
        return False
    if os.path.isdir(reel):
        return True        # un dossier s'ouvre dans le Finder (les paquets .app… sont refusés plus haut)
    if not ext:
        return False       # fichier sans extension : peut être un exécutable lancé par le Terminal
    return True


def _nom_libre(dossier, nom):
    """« nom.pdf », sinon « nom (2).pdf », « nom (3).pdf »… (jamais un nom existant, même lien cassé)."""
    base, ext = os.path.splitext(nom)
    for i in range(1, 1000):
        n = nom if i == 1 else "%s (%d)%s" % (base, i, ext)
        if not os.path.lexists(os.path.join(dossier, n)):
            yield n
    raise OSError("Aucun nom libre.")


_VERROU_ECRITURE = threading.Lock()   # choix du nom + mise en place d'un fichier écrit (jamais deux à la fois)
TMP_PREFIXE = ".tmp_sg_"
# Systèmes de fichiers sans liens durs (partage SMB du NAS, exFAT…) : repli sur un renommage contrôlé
_SANS_LIEN = {errno.EPERM, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EXDEV, errno.EMLINK, errno.ENOSYS, errno.EINVAL,
              errno.EACCES}


def _temp_meme_dossier(dossier, donnees, mode):
    """Écrit les données dans un fichier temporaire caché du dossier (fsync) ; → chemin du temporaire."""
    fd, tmp = tempfile.mkstemp(prefix=TMP_PREFIXE, suffix=".part", dir=dossier)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as fh:
            if isinstance(donnees, (bytes, bytearray, memoryview)):
                fh.write(donnees)
            else:
                shutil.copyfileobj(donnees, fh, 1 << 20)
            fh.flush()
            os.fsync(fh.fileno())
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return tmp


def _remplacer_atomique(final, donnees, mode):
    """Écrit « final » d'un seul coup (temporaire caché du même dossier, puis renommage) : jamais tronqué sous son nom ; un
    fichier ou un lien à cet emplacement est remplacé, jamais suivi."""
    tmp = _temp_meme_dossier(os.path.dirname(final), donnees, mode)
    try:
        os.replace(tmp, final)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _nettoyer_temps(dossier):
    """Temporaires laissés par une écriture interrompue (Mac arrêté…) depuis plus de 24 h : retirés."""
    limite = time.time() - 86400
    for f in glob.glob(os.path.join(glob.escape(dossier), TMP_PREFIXE + "*.part")):
        try:
            st = os.lstat(f)
            if stat.S_ISREG(st.st_mode) and st.st_mtime < limite:
                os.unlink(f)
        except OSError:
            pass


def _ecrire_exclusif(dossier, nom, donnees, mode=0o644, noms=None):
    """Écrit sans jamais écraser ni suivre de lien, de façon ATOMIQUE : les données vont d'abord dans un fichier temporaire
    caché du même dossier, puis il reçoit son nom définitif d'un seul coup (lien dur, qui échoue si le nom existe ; sinon
    renommage sous verrou après contrôle) ; un fichier interrompu ne porte donc jamais le nom final. → nom réellement utilisé.
    noms : suite de noms à essayer (par défaut « nom », « nom (2) »…)."""
    tmp = _temp_meme_dossier(dossier, donnees, mode)
    try:
        with _VERROU_ECRITURE:
            for n in (noms if noms is not None else _nom_libre(dossier, nom)):
                final = os.path.join(dossier, n)
                try:
                    os.link(tmp, final)
                except FileExistsError:
                    continue
                except OSError as e:
                    if e.errno not in _SANS_LIEN:
                        raise
                    if os.path.lexists(final):
                        continue
                    os.rename(tmp, final)       # le nom est libre (contrôlé sous verrou) ; un lien n'est jamais suivi
                    tmp = None
                    return n
                return n
        raise OSError(errno.EEXIST, "Aucun nom libre.")
    finally:
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        _nettoyer_temps(dossier)


def _dans(dossier, nom):
    """Chemin d'un fichier ordinaire (pas un lien) directement dans dossier, ou None."""
    nom = os.path.basename((nom or "").strip())
    if not nom or nom.startswith(".") or "\x00" in nom:
        return None
    f = os.path.join(dossier, nom)
    try:
        st = os.lstat(f)
    except OSError:
        return None
    if not stat.S_ISREG(st.st_mode):
        return None
    return f


def _backups(folder):
    """Liste des sauvegardes Facturation d'un dossier, de la plus récente à la plus ancienne."""
    files = [f for f in glob.glob(os.path.join(folder, PREFIX + "*.json")) if os.path.isfile(f) and not os.path.islink(f)]
    files.sort(key=os.path.getmtime, reverse=True)
    return files


# Route /proxy (SUBGestion ▸ Parcelle & règlements) : clé du serveur et appel fetch de l'app exigés ; voir la route.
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


_en_tete_sur = proxy_en_tete     # valeur d'en-tête sûre (X-Backup-Name, X-Type-Origine) : une seule règle, celle du relais


# ── Adresses e-mail (/mailpdf) ───────────────────────────────────────────────────────────────────────────────────────
RX_LOCAL = r"[^@\s\"<>,;:\\()\[\]]{1,64}"
RX_DOMAINE = r"(?:[^\W_](?:[\w-]{0,61}[^\W_])?\.)+[^\W\d_]{2,63}"      # lettres accentuées admises (domaines IDN)
RX_ADRESSE = re.compile(RX_LOCAL + "@" + RX_DOMAINE)


def _decouper_adresses(brut):
    """« a@b.ch, Jean Dupont <jd@x.ch>; c@d.ch » → liste (les virgules entre guillemets ne coupent pas)."""
    out, cur, guill = [], "", False
    for ch in str(brut or "")[:20000]:
        if ch == '"':
            guill = not guill
        if ch in ",;\n" and not guill:
            if cur.strip():
                out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out[:200]


def _adresse_mail(x):
    """→ (nom, adresse) si reconnue (« a@b.ch », « Jean Dupont <a@b.ch> », « mailto:a@b.ch », point final retiré), sinon None."""
    x = re.sub(r"[\x00-\x1f\x7f]", "", x or "").strip()
    nom = ""
    m = re.fullmatch(r'(.*?)<\s*([^<>]+?)\s*>', x)
    if m:
        nom, x = m.group(1).strip().strip('"').strip(), m.group(2)
    if x.lower().startswith("mailto:"):
        x = x[7:]
    x = x.strip().rstrip(".").strip()
    if len(x) > 320 or not RX_ADRESSE.fullmatch(x):
        return None
    return (re.sub(r"\s+", " ", nom)[:120], x)


# ── Base de gestion et fichiers joints ───────────────────────────────────────────────────────────────────────────────
def _rotation(dossier):
    """Garde toutes les sauvegardes des 48 dernières heures, une par jour pendant 60 jours, une par mois au-delà."""
    fs = sorted(glob.glob(os.path.join(dossier, GESTION_MOTIF)), key=os.path.getmtime, reverse=True)
    now, vus, garder = time.time(), set(), set()
    for f in fs:
        age = now - os.path.getmtime(f)
        t = time.localtime(os.path.getmtime(f))
        if age < 48 * 3600:
            garder.add(f)
            continue
        cle = time.strftime("%Y%m%d", t) if age < 60 * 86400 else time.strftime("%Y%m", t)
        if cle not in vus:
            vus.add(cle)
            garder.add(f)
    for f in fs:
        if f not in garder:
            try:
                os.remove(f)
            except OSError:
                pass


_VERROU_GESTION = threading.Lock()


def _noms_gestion():
    """Noms successifs d'une sauvegarde de gestion : seconde en cours, puis les suivantes (même motif que /gestion/liste,
    /gestion/lire et la rotation)."""
    precedent = None
    nouveau = lambda: GESTION_PREFIX + time.strftime("%Y%m%d_%H%M%S") + ".json.gz"   # noqa: E731
    for _ in range(12):
        nom = nouveau()
        if nom == precedent:
            time.sleep(1.02 - (time.time() % 1))
            nom = nouveau()
        precedent = nom
        yield nom


def _fichier_joint(sha):
    """Chemin du contenu d'empreinte sha (dépôt SUBGestion, sinon ancien dépôt), ou None."""
    if not re.fullmatch(r"[0-9a-f]{64}", sha or ""):
        return None
    for base in (FICHIERS_DIR, ANCIEN_DEPOT):
        f = os.path.join(base, sha[:2], sha)
        if os.path.isfile(f) and not os.path.islink(f):
            return f
    return None


def _gestion_valide(data):
    """True si data est un gzip complet (CRC vérifié) d'une base « deltasub-base » (décompression par morceaux, bornée)."""
    if data[:2] != b"\x1f\x8b":
        return False
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)
    debut, total, pos, morceau = b"", 0, 0, 1 << 20
    try:
        while not d.eof:
            if d.unconsumed_tail:
                entree = d.unconsumed_tail
            elif pos < len(data):
                entree, pos = data[pos:pos + morceau], pos + morceau
            else:
                entree = b""
            sortie = d.decompress(entree, 1 << 22)
            if len(debut) < 64:
                debut += sortie[:64 - len(debut)]
            total += len(sortie)
            if total > MAX_GESTION_DECOMP:
                return False
            if not entree and not sortie:
                break
    except zlib.error:
        return False
    return d.eof and re.match(rb'\s*\{\s*"format"\s*:\s*"deltasub-base"', debut) is not None


# ── Dialogues du Mac ─────────────────────────────────────────────────────────────────────────────────────────────────
_DIALOGUE = threading.Lock()          # une seule fenêtre à la fois (appairage, fichier, Finder)
_REFUS = {}                           # sujet → (heure du dernier refus CLIQUÉ, nombre de refus récents)
_ABANDONS = {}                        # sujet → heure de la dernière fenêtre restée sans réponse
REFUS_ATTENTES = (60, 300, 900)       # après un clic sur « Refuser » : 1 min, puis 5 min, puis 15 min (refus répétés en 1 h)
ABANDON_PAUSE = 60                    # après une fenêtre restée sans réponse (fermée seule) : 1 min, sans escalade
# sujet = origine (appairage) ou « fichier|<origine> » (fenêtre « … demande à lire le fichier … »)


@contextmanager
def _une_fenetre():
    """Une seule fenêtre du serveur à la fois sur le Mac (appairage, fichier, Finder) : Refus 409 (occupe) sinon."""
    if not _DIALOGUE.acquire(blocking=False):
        raise Refus(409, "occupe", "Une autre fenêtre du serveur est déjà ouverte sur le Mac : répondez-y d'abord.")
    try:
        yield
    finally:
        _DIALOGUE.release()


def _attente_refus(sujet):
    """Secondes à attendre avant une nouvelle fenêtre pour ce sujet (0 = permise)."""
    maintenant = time.time()
    reste = 0
    t, n = _REFUS.get(sujet, (0, 0))
    if n:
        reste = t + REFUS_ATTENTES[min(n, len(REFUS_ATTENTES)) - 1] - maintenant
    ta = _ABANDONS.get(sujet)
    if ta:
        reste = max(reste, ta + ABANDON_PAUSE - maintenant)
    return max(0, int(reste + 0.999))


def _refuser_si_attente(sujet):
    """Refus 429 (attendre) si une fenêtre récente pour ce sujet a été refusée ou laissée sans réponse."""
    reste = _attente_refus(sujet)
    if reste:
        raise Refus(429, "attendre",
                    "Une demande d'autorisation vient d'être refusée ou laissée sans réponse sur le Mac (peut-être pour une "
                    "autre page que celle-ci) : réessayez dans %d s. Si vous n'avez rien demandé, une page ouverte dans le "
                    "navigateur essaie d'utiliser le serveur de sauvegarde : fermez-la." % reste, dans=reste)


def _noter_refus(sujet):
    t, n = _REFUS.get(sujet, (0, 0))
    n = n + 1 if time.time() - t < 3600 else 1
    _REFUS[sujet] = (time.time(), n)


def _noter_abandon(sujet):
    _ABANDONS[sujet] = time.time()      # ne compte PAS comme un refus (l'utilisateur n'a rien refusé)


def _noter_accord(sujet):
    _REFUS.pop(sujet, None)
    _ABANDONS.pop(sujet, None)


def _texte_applescript(s):
    """Texte sûr dans une chaîne AppleScript (guillemets, barres obliques inverses, caractères de contrôle)."""
    s = re.sub(r"[\x00-\x1f\x7f]", " ", str(s))
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _osascript(lignes, delai):
    args = ["osascript"]
    for ligne in lignes:
        args += ["-e", ligne]
    r = subprocess.run(args, capture_output=True, text=True, timeout=delai)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


class FenetreImpossible(Exception):
    """macOS n'a pas laissé le serveur afficher sa fenêtre ou piloter une app (Automatisation refusée -1743 / -1744, osascript
    absent ou bloqué, délai dépassé). Ce n'est PAS un refus de l'utilisateur."""

    def __init__(self, app="System Events", detail=""):
        super().__init__(detail or app)
        self.app, self.detail = app, detail

    def aide(self):
        qui = "« Mail »" if self.app == "Mail" else "« System Events »"
        return ("Le Mac n'a pas pu %s : macOS bloque l'automatisation de %s pour le serveur de sauvegarde. "
                "Réglages Système ▸ Confidentialité et sécurité ▸ Automatisation : autorisez %s pour l'app qui lance le "
                "serveur (« Terminal », ou « Serveur Sauvegarde Facturation »), puis réessayez. Rien n'a été refusé."
                % ("préparer le brouillon dans Mail" if self.app == "Mail" else "afficher la fenêtre du serveur de sauvegarde",
                   qui, qui))


RX_AUTOMATISATION = re.compile(r"-17(43|44)\b|not authori[sz]ed|n.est pas autoris|non autoris|nicht berechtigt", re.I)


def _applescript(lignes, delai, app="System Events"):
    """osascript qui DISTINGUE une fenêtre impossible (FenetreImpossible) d'une réponse. → (code, sortie, erreur)."""
    try:
        code, out, err = _osascript(lignes, delai)
    except subprocess.TimeoutExpired:
        raise FenetreImpossible(app, "délai dépassé")
    except OSError as e:
        raise FenetreImpossible(app, _erreur_os(e))
    if code != 0 and RX_AUTOMATISATION.search(err or ""):
        raise FenetreImpossible(app, "automatisation refusée")
    return code, out, err


def _fenetre_question(question, details):
    """Fenêtre Refuser / Autoriser (Refuser par défaut), fermée seule après 2 min.
    → « ok » (Autoriser cliqué), « refus » (Refuser cliqué), « abandon » (sans réponse) ou « impossible » (pas de fenêtre)."""
    texte = _texte_applescript(question) + '" & return & return & "' + _texte_applescript(details)
    lignes = [
        'tell application "System Events"',
        '  activate',
        '  try',
        '    with timeout of 140 seconds',
        '      set r to display dialog "%s" with title "Serveur de sauvegarde" buttons {"Refuser", "Autoriser"} '
        'default button "Refuser" cancel button "Refuser" with icon caution giving up after 120' % texte,
        '    end timeout',
        '    if gave up of r then return "__ABANDON__"',
        '    if button returned of r is "Autoriser" then return "__OK__"',
        '    return "__REFUS__"',
        '  on error number -128',
        '    return "__REFUS__"',
        '  end try',
        'end tell',
    ]
    try:
        code, out, err = _applescript(lignes, 150)
    except FenetreImpossible as e:
        _journal("fenêtre impossible (%s)" % e.detail)
        return "impossible"
    if code != 0:
        _journal("fenêtre impossible (osascript %d : %s)" % (code, (err or "")[-120:]))
        return "impossible"
    return {"__OK__": "ok", "__REFUS__": "refus", "__ABANDON__": "abandon"}.get(out, "impossible")


def demander_autorisation(origine):
    """Fenêtre sur le Mac : « Autoriser <origine> à utiliser le serveur de sauvegarde ? ».
    → « ok », « refus », « abandon » ou « impossible » (voir _fenetre_question)."""
    if origine == "null":
        # Dans le navigateur, TOUTES les pages ouvertes depuis le disque (file://) ont la même origine et la même mémoire :
        # la clé donnée ici leur sera commune. On le dit tel quel.
        question = ("Autoriser TOUTES les pages HTML ouvertes depuis le disque dans ce navigateur (fichiers file://) à "
                    "utiliser le serveur de sauvegarde ?")
        details = ("Facturation et SUBGestion ouverts par double-clic, mais aussi tout autre fichier HTML ouvert depuis le "
                   "disque (par exemple une pièce jointe reçue par e-mail ou un fichier déposé sur le partage) : ces pages "
                   "partagent la même autorisation. Elles pourront lire et écrire les sauvegardes et les PDF du bureau, lire "
                   "les annexes déjà choisies et préparer des brouillons Mail. Refusez si vous n'êtes pas en train d'ouvrir "
                   "SUBGestion ou Facturation, ou si un autre fichier HTML est ouvert dans le navigateur.")
    else:
        question = "Autoriser « %s » à utiliser le serveur de sauvegarde ?" % origine
        details = ("La page pourra lire et écrire les sauvegardes et les PDF du bureau, lire les annexes déjà choisies et "
                   "préparer des brouillons Mail. Refusez si vous n'êtes pas en train d'ouvrir SUBGestion ou Facturation.")
    return _fenetre_question(question, details)


def demander_fichier(origine, reel, usage):
    """Fenêtre sur le Mac : la page demande à lire (ou ouvrir) un fichier qui n'a jamais été choisi dans le Finder.
    → « ok », « refus », « abandon » ou « impossible »."""
    qui = ("une page ouverte depuis le disque" if origine == "null" else "la page « %s »" % origine)
    action = {"lire": "lire le contenu de", "ouvrir": "ouvrir", "montrer": "montrer dans le Finder"}.get(usage, "utiliser")
    genre = "le dossier" if os.path.isdir(reel) else "le fichier"
    question = "Autoriser %s à %s %s « %s » ?" % (qui, action, genre, os.path.basename(reel.rstrip("/")) or reel)
    details = ("Emplacement : %s. Autorisez seulement si vous venez de le demander dans SUBGestion ou Facturation (« Montrer », "
               "« Exporter » ou « Ouvrir » une annexe) ; il restera ensuite accessible sans nouvelle question."
               % os.path.dirname(reel.rstrip("/")))
    return _fenetre_question(question, details)


def _choisir(lignes, app="System Events"):
    """Sélecteur du Finder : → texte choisi, None si annulé (ou laissé ouvert plus de 15 min) ; FenetreImpossible si macOS
    empêche la fenêtre."""
    code, out, err = _applescript(lignes, 910, app)
    if code == 0:
        return None if not out or out == "__CANCELLED__" else out
    if re.search(r"-1712\b|timed out|délai", err or "", re.I):
        return None
    raise FenetreImpossible(app, "osascript %d" % code)


def _script_choix(commande):
    return ['tell application "System Events"', '  activate', '  try', '    with timeout of 900 seconds',
            '      set f to ' + commande, '    end timeout', '    return POSIX path of f', '  on error number -128',
            '    return "__CANCELLED__"', '  end try', 'end tell']


def choisir_dossier():
    return _choisir(_script_choix('choose folder with prompt "Choisir le dossier de destination"'))


def choisir_fichier():
    return _choisir(_script_choix('choose file with prompt "Choisir le fichier de l\'annexe"'))


def choisir_nom(prompt, nom):
    return _choisir(_script_choix('choose file name with prompt "%s" default name "%s"'
                                  % (_texte_applescript(prompt), _texte_applescript(nom))))


# ── PDF à partir d'une page HTML (Chrome sans fenêtre, ni JavaScript, ni réseau, ni fichiers locaux) ───────────────────
_RENDUS = {}                          # jeton → (octets, échéance) : page servie une seule fois par /rendu/<jeton>
_VERROU_RENDUS = threading.Lock()
_VERROU_PDF = threading.Lock()        # une création de PDF à la fois
CSP_RENDU = ("default-src 'none'; style-src 'unsafe-inline' data:; img-src data: blob:; font-src data:; script-src 'none'; "
             "object-src 'none'; frame-src 'none'; child-src 'none'; worker-src 'none'; connect-src 'none'; "
             "media-src 'none'; manifest-src 'none'; base-uri 'none'; form-action 'none'")


# Balise <meta …> découpée comme le fait le navigateur : un nom d'attribut s'arrête à un blanc, « / », « > » ou « = » (un
# guillemet y est un caractère comme un autre) ; un guillemet ne délimite une valeur qu'après « = » ; une valeur entre
# guillemets non refermée va jusqu'à la fin du texte. Blancs = ceux du HTML (pas \s de Python).
_BL = "\t\n\f\r "
RX_META_DEBUT = re.compile(r"<meta\b", re.I)
RX_META = re.compile(r"""<meta(?:[%s/]+|[^%s/>][^%s/>=]*(?:[%s]*=[%s]*(?:"[^"]*"?|'[^']*'?|[^%s>]*))?)*>?"""
                     % ((_BL,) * 6), re.I)
RX_REFRESH = re.compile(r"""http-equiv\s*=\s*["']?\s*refresh""", re.I)


def _sans_redirection_html(html):
    """Retire toute balise <meta http-equiv=refresh>, aussi écrite avec des entités (« &#114;efresh ») que le navigateur
    décode. Chaque « <meta » est examiné pour lui-même (même s'il tombe dans une balise trouvée avant, par exemple dans un
    commentaire) : la vraie balise est toujours découpée à partir de son propre début, comme le navigateur le fait."""
    zones = []
    budget = 8 * len(html) + (2 << 20)    # caractères relus au total : linéaire (une page normale en est très loin)
    for d in RX_META_DEBUT.finditer(html):
        m = RX_META.match(html, d.start())
        if not m:
            continue
        budget -= m.end() - m.start()
        if budget < 0:
            raise Refus(400, "contenu", "Page HTML refusée : balises <meta> anormales (trop nombreuses ou non refermées).")
        if RX_REFRESH.search(_sans_entites(m.group(0))):
            zones.append((m.start(), m.end()))
            if m.end() >= len(html):
                break                         # tout le reste est retiré
    if not zones:
        return html
    morceaux, pos = [], 0
    for a, b in sorted(zones):
        if b <= pos:
            continue
        morceaux.append(html[pos:max(a, pos)])
        pos = b
    morceaux.append(html[pos:])
    return "".join(morceaux)


def html_vers_pdf(html):
    """→ octets du PDF, ou None si Chrome n'a pas produit de PDF."""
    jeton = secrets.token_urlsafe(32)
    with _VERROU_RENDUS:
        maintenant = time.time()
        for j in [j for j, v in _RENDUS.items() if v[1] < maintenant]:
            _RENDUS.pop(j, None)
        _RENDUS[jeton] = (_sans_redirection_html(html).encode("utf-8"), maintenant + 120)
    tmpd = tempfile.mkdtemp(prefix="sg_pdf_")
    try:
        out = os.path.join(tmpd, "doc.pdf")
        url = "http://127.0.0.1:%d/rendu/%s" % (PORT, jeton)
        # Réseau : tout passe par un relais inexistant (127.0.0.1:9), sauf CE serveur (page à usage unique ; le reste exige
        # la clé). JavaScript interdit par la CSP de la page (script-src 'none' : l'option --blink-settings=scriptEnabled=false
        # empêche Chrome 137 sans fenêtre d'imprimer). Une page http ne peut charger aucun fichier file://.
        pr = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                               "--no-pdf-header-footer", "--disable-extensions", "--disable-background-networking",
                               "--disable-sync", "--disable-component-update", "--disable-default-apps", "--mute-audio",
                               "--proxy-server=127.0.0.1:9",
                               "--proxy-bypass-list=<-loopback>;127.0.0.1:%d" % PORT,
                               "--user-data-dir=" + os.path.join(tmpd, "profil"), "--print-to-pdf=" + out, url],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        fin = time.time() + 90
        try:
            while time.time() < fin and pr.poll() is None:
                time.sleep(0.25)
                if os.path.exists(out) and os.path.getsize(out) > 0:
                    with open(out, "rb") as fh:
                        fh.seek(max(0, os.path.getsize(out) - 64))
                        if b"%%EOF" in fh.read():
                            break
        finally:
            try:
                os.killpg(pr.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                pr.wait(5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(pr.pid, signal.SIGKILL)
                except OSError:
                    pass
        if not os.path.exists(out):
            return None
        with open(out, "rb") as fh:
            return fh.read()
    finally:
        with _VERROU_RENDUS:
            _RENDUS.pop(jeton, None)
        shutil.rmtree(tmpd, ignore_errors=True)


def _dossier_temp_pdf():
    """Dossier privé (0700) des PDF « juste ouverts » ; un sous-dossier par PDF ; nettoyé après 24 h."""
    base = os.path.join(tempfile.gettempdir(), "SUBGestion PDF")
    os.makedirs(base, mode=0o700, exist_ok=True)
    st = os.lstat(base)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise OSError("Dossier temporaire refusé.")
    os.chmod(base, 0o700)
    limite = time.time() - 86400
    for d in os.listdir(base):
        f = os.path.join(base, d)
        try:
            if os.path.isdir(f) and not os.path.islink(f) and os.path.getmtime(f) < limite:
                shutil.rmtree(f, ignore_errors=True)
        except OSError:
            pass
    return tempfile.mkdtemp(prefix="pdf_", dir=base)


# ── Serveur HTTP ─────────────────────────────────────────────────────────────────────────────────────────────────────
class Refus(Exception):
    def __init__(self, code, erreur, message, cors=True, **extra):
        super().__init__(message)
        self.code, self.erreur, self.message, self.cors, self.extra = code, erreur, message, cors, extra


ROUTES_SANS_CLE = {("GET", "/ping"), ("POST", "/appairer")}


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "SauvegardeSUBGestion/%d" % VERSION
    sys_version = ""
    timeout = 120
    error_content_type = "text/plain; charset=utf-8"
    error_message_format = "%(code)d %(message)s\n"

    def log_message(self, *args):
        pass  # silence

    # -- contrôle commun : Host, Origin, clé --
    def _controler(self, methode, chemin):
        self._org = None          # origine admise (normalisée) ou None
        self._org_brute = None
        hote = (self.headers.get("Host") or "").strip().lower()
        if hote not in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT):
            raise Refus(403, "hote", "Hôte refusé.", cors=False)
        o = self.headers.get("Origin")
        if o is not None:
            n = _origine_normale(o)
            if n not in ORIGINES:
                raise Refus(403, "origine", "Origine refusée.", cors=False)
            self._org, self._org_brute = n, o.strip()
        if methode == "OPTIONS" or (methode, chemin) in ROUTES_SANS_CLE or (methode == "GET" and chemin.startswith("/rendu/")):
            return
        donnee = self.headers.get("X-SG-Cle") or ""
        attendu = _cle_de(self._org) if self._org else None
        if not attendu or not hmac.compare_digest(donnee.encode("utf-8", "replace"), attendu.encode("utf-8")):
            raise Refus(401, "cle", "Clé du serveur de sauvegarde absente ou invalide : autorisez la page (appairage).")

    def _cors(self):
        if not self._org:
            return
        self.send_header("Access-Control-Allow-Origin", self._org_brute if self._org_brute != "file://" else "null")
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Expose-Headers", "X-Backup-Name, X-Relais-URL, X-Relais-Type, X-Type-Origine, "
                                                          "Content-Type, Content-Length")

    def _securite(self, csp="default-src 'none'; frame-ancestors 'none'; sandbox"):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if csp:
            self.send_header("Content-Security-Policy", csp)

    def _json(self, code, obj, extra=None, cors=True):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        if cors:
            self._cors()
        self._securite()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _octets(self, data, ctype, extra=None):
        self.send_response(200)
        self._cors()
        self._securite()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", "attachment")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _erreur(self, code, erreur, message, cors=True, extra=None):
        obj = {"ok": False, "erreur": erreur, "error": message}
        obj.update(extra or {})
        self._json(code, obj, cors=cors)

    def _corps(self, maxi):
        cl = self.headers.get("Content-Length")
        if cl is None or not cl.strip().isdigit():
            raise Refus(411, "taille", "Longueur du contenu manquante.")
        n = int(cl)
        if n > maxi:
            raise Refus(413, "taille", "Contenu trop volumineux (plus de %d Mo)." % (maxi >> 20))
        morceaux, reste = [], n
        while reste > 0:
            b = self.rfile.read(min(reste, 1 << 20))
            if not b:
                raise Refus(400, "corps", "Contenu incomplet.")
            morceaux.append(b)
            reste -= len(b)
        return b"".join(morceaux)

    def _executer(self, methode):
        u = urllib.parse.urlparse(self.path)
        self._org = None
        try:
            self._controler(methode, u.path)
            q = urllib.parse.parse_qs(u.query)
            if methode == "OPTIONS":
                return self._options()
            if methode == "GET":
                return self._get(u.path, q)
            return self._post(u.path, q)
        except Refus as r:
            if r.erreur in ("hote", "origine", "cle", "navigation"):
                _journal("refus", r.erreur, methode, u.path, "origine=%s" % (self.headers.get("Origin") or "-"))
            try:
                self._erreur(r.code, r.erreur, r.message, cors=r.cors, extra=r.extra)
            except OSError:
                pass
        except FenetreImpossible as e:
            _journal("FENÊTRE IMPOSSIBLE (%s, %s) —" % (e.app, e.detail), e.aide())
            try:
                self._erreur(503, "fenetre", e.aide())
            except OSError:
                pass
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                self._erreur(500, "interne", "Erreur du serveur : %s" % _erreur_os(e))
            except OSError:
                pass

    # -- fenêtres du Mac (appairage, fichier non choisi) : attente après un refus, une seule à la fois --
    def _fenetre(self, sujet, demande):
        """→ « ok », « refus » ou « abandon » ; Refus 429 (attendre), 409 (occupé) ; FenetreImpossible (503 fenetre)."""
        _refuser_si_attente(sujet)
        with _une_fenetre():
            rep = demande()
        if rep == "impossible":
            raise FenetreImpossible("System Events", "fenêtre non affichée")
        if rep == "ok":
            _noter_accord(sujet)
        elif rep == "abandon":
            _noter_abandon(sujet)
        else:
            rep = "refus"
            _noter_refus(sujet)
        return rep

    def _annexe(self, brut, genre, usage, controle=None):
        """Chemin réel d'une annexe utilisable par la page (voir _chemin_admis), au besoin après accord dans une fenêtre du
        Mac (le chemin est alors retenu) ; sinon Refus (404 chemin, 403 non_autorise, 403 sans_reponse, 429, 409) ou 503.
        controle(reel) : refus propre à la route (type de /openpath), qui ne doit pas dépendre de l'existence du fichier ; il
        est appliqué après les refus tirés du nom (dossier protégé) et, pour un chemin qui demande une fenêtre, après l'attente
        et le verrou de la fenêtre : une page ne peut pas savoir, sans fenêtre, si un fichier existe. Refait après l'accord."""
        reel, etat = _chemin_admis(brut, genre, usage, self._org)
        if etat == "protege":
            raise Refus(403, "non_autorise", "Ce fichier se trouve dans un dossier protégé du Mac (fichier caché, bibliothèque "
                                             "du compte) : choisissez-le de nouveau avec le bouton « … » (Finder).")
        org = self._org or "?"
        if etat in ("absent", "a_confirmer"):
            # Mêmes refus pour un fichier présent ou absent, dans le même ordre : 429 pendant l'attente, 409 si une fenêtre du
            # serveur est déjà ouverte ; seulement ensuite le contrôle de la route, puis 404 ou la fenêtre.
            _refuser_si_attente("fichier|" + org)
            with _une_fenetre():
                pass
        if controle:
            controle(reel or _chemin_reel(brut))
        if etat == "ok":
            _utiliser_choix(reel, self._org)
            return reel
        if etat in ("introuvable", "absent"):
            raise Refus(404, "chemin", "Fichier introuvable.")
        rep = self._fenetre("fichier|" + org, lambda: demander_fichier(org, reel, usage))
        if rep == "ok":
            _noter_choix("dossiers" if os.path.isdir(reel) else "fichiers", reel, org)
            _journal("fichier autorisé dans la fenêtre du Mac, origine=%s" % org)
            if controle:
                controle(reel)        # le disque a pu changer pendant la fenêtre (dossier remplacé par un fichier…)
            return reel
        if rep == "abandon":
            raise Refus(403, "sans_reponse", "La fenêtre d'autorisation du Mac est restée sans réponse : réessayez, ou "
                                             "choisissez de nouveau le fichier avec le bouton « … » (Finder).")
        raise Refus(403, "non_autorise", "Accès au fichier refusé sur le Mac. Pour l'utiliser, choisissez-le de nouveau avec "
                                         "le bouton « … » (Finder).")

    def do_OPTIONS(self):
        self._executer("OPTIONS")

    def do_GET(self):
        self._executer("GET")

    def do_POST(self):
        self._executer("POST")

    def _options(self):
        if not self._org:
            raise Refus(403, "origine", "Origine refusée.", cors=False)
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-SG-Cle, Content-Type, Cache-Control, Pragma")
        self.send_header("Access-Control-Max-Age", "600")
        if (self.headers.get("Access-Control-Request-Private-Network") or "").lower() == "true":
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Length", "0")
        self.end_headers()

    # ───────────────────────────── GET ─────────────────────────────
    def _get(self, p, q):
        a = lambda k, d="": (q.get(k, [d])[0] or "")   # noqa: E731

        if p == "/ping":
            return self._json(200, {"ok": True})

        if p.startswith("/rendu/"):      # page à imprimer, servie UNE fois à Chrome sans fenêtre (voir html_vers_pdf)
            with _VERROU_RENDUS:
                v = _RENDUS.pop(p[len("/rendu/"):], None)
            if not v or v[1] < time.time():
                raise Refus(404, "inconnu", "Ressource inconnue.")
            self.send_response(200)
            self._securite(CSP_RENDU)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(v[0])))
            self.end_headers()
            self.wfile.write(v[0])
            return

        if p == "/info":
            return self._json(200, {"ok": True, "version": VERSION, "base": BASE_DIR, "gestion": GESTION_DIR,
                                    "pdf": os.path.exists(CHROME), "relais": True})

        if p == "/gestion/liste":
            os.makedirs(GESTION_DIR, exist_ok=True)
            fs = sorted([f for f in glob.glob(os.path.join(GESTION_DIR, GESTION_MOTIF)) if not os.path.islink(f)],
                        key=os.path.getmtime, reverse=True)
            return self._json(200, {"ok": True, "dossier": GESTION_DIR, "fichiers": [
                {"nom": os.path.basename(f), "taille": os.path.getsize(f), "mtime": int(os.path.getmtime(f))} for f in fs]})

        if p == "/gestion/lire":   # une sauvegarde de la liste (restauration depuis SUBGestion)
            nom = os.path.basename(a("nom"))
            f = _dans(GESTION_DIR, nom) if RX_NOM_GESTION.fullmatch(nom) else None
            if not f:
                raise Refus(404, "chemin", "Sauvegarde introuvable.")
            with open(f, "rb") as fh:
                return self._octets(fh.read(), "application/gzip")

        if p == "/fichiers/lire":
            f = _fichier_joint(a("sha").lower())
            if not f:
                raise Refus(404, "chemin", "Fichier absent du dépôt.")
            with open(f, "rb") as fh:
                return self._octets(fh.read(), "application/octet-stream")

        if p == "/proxy":   # relais internet (bloc « relais commun ») : jamais servi comme page, même règles que /api/proxy
            if proxy_navigation(self.headers):
                raise Refus(403, "navigation", "Le relais ne s'ouvre pas comme une page.")
            url = a("url").strip()
            try:
                code, ctype, corps, fin = proxy_lire(url)
            except ValueError as e:
                raise Refus(400, "relais", str(e)[:300])
            except Exception as e:
                raise Refus(502, "relais", "Hôte injoignable : %s" % (str(e)[:160] or e.__class__.__name__))
            if code >= 400:
                raise Refus(502, "relais", "Réponse %d de %s" % (code, urllib.parse.urlsplit(fin).hostname or "l'hôte"))
            servi, origine = proxy_types(ctype, corps)
            self.send_response(200)
            self._cors()
            self._securite("sandbox; default-src 'none'")
            self.send_header("Content-Type", servi)
            self.send_header("X-Relais-Type", origine)
            self.send_header("X-Relais-URL", proxy_en_tete(fin))
            self.send_header("Content-Disposition", "attachment")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
            return

        if p == "/list":
            files = _backups(BASE_DIR)
            return self._json(200, {"ok": True, "base": BASE_DIR, "files": [
                {"name": os.path.basename(f), "size": os.path.getsize(f), "mtime": int(os.path.getmtime(f))} for f in files]})

        if p == "/latest":
            files = _backups(BASE_DIR)
            if not files:
                raise Refus(404, "chemin", "Aucune sauvegarde dans le dossier de base.")
            with open(files[0], "rb") as fh:
                data = fh.read()
            return self._octets(data, "application/json; charset=utf-8", {"X-Backup-Name": _en_tete_sur(os.path.basename(files[0]))})

        if p in ("/pickdir", "/pickfile"):
            # Sélecteur natif du Finder ; le chemin choisi est retenu (il pourra être lu, ouvert ou servir de destination).
            with _une_fenetre():
                choix = choisir_dossier() if p == "/pickdir" else choisir_fichier()   # FenetreImpossible → 503 fenetre
            if not choix:
                return self._json(200, {"ok": True, "cancelled": True})
            if p == "/pickdir":
                _noter_choix("dossiers", choix, self._org)
                return self._json(200, {"ok": True, "dir": choix})
            _noter_choix("fichiers", choix, self._org)
            return self._json(200, {"ok": True, "path": choix})

        if p in ("/openpdf", "/getpdf"):
            f = _dans(os.path.join(BASE_DIR, "PDF Devis"), a("name"))
            if not f or not f.lower().endswith(".pdf"):
                raise Refus(404, "chemin", "Fichier introuvable.")
            if p == "/getpdf":
                with open(f, "rb") as fh:
                    return self._octets(fh.read(), "application/pdf")
            subprocess.Popen(["open", "-a", "Preview", f])
            return self._json(200, {"ok": True})

        if p == "/rawpath":
            # Contenu d'un fichier d'annexe (fenêtre « Montrer ») : seulement un fichier choisi dans le Finder (/pickfile) ou
            # accepté une fois dans la fenêtre du Mac (« … demande à lire le contenu de … ») ; jamais un fichier quelconque des
            # dossiers de projets sans question (la clé « null » est commune à toutes les pages ouvertes depuis le disque).
            f = self._annexe(a("path"), "fichier", "lire")
            if os.path.getsize(f) > MAX_LECTURE:
                raise Refus(413, "taille", "Fichier trop volumineux pour être affiché.")
            ctype = mimetypes.guess_type(f)[0] or "application/octet-stream"
            servi = "text/plain; charset=utf-8" if ctype.split(";")[0].strip().lower() in TYPES_ACTIFS else ctype
            with open(f, "rb") as fh:
                return self._octets(fh.read(), servi, {"X-Type-Origine": _en_tete_sur(ctype, 200)})

        if p == "/copypath":
            # Copie d'un fichier d'annexe vers un dossier choisi (jamais d'écrasement : « nom (2).ext »).
            # La source d'abord (fenêtre éventuelle comprise) : une source absente répond de même, que le dossier de
            # destination existe ou non (pas de sondage silencieux des dossiers de projets).
            src = self._annexe(a("path"), "fichier", "lire")
            dest = _dossier_destination(a("dest"), self._org)
            if not dest:
                raise Refus(404, "chemin", "Dossier de destination introuvable ou non autorisé : choisissez-le avec « … ».")
            with open(src, "rb") as fh:
                n = _ecrire_exclusif(dest, os.path.basename(src), fh)
            out = os.path.join(dest, n)
            subprocess.Popen(["open", "-R", out])
            return self._json(200, {"ok": True, "path": out, "name": n})

        if p == "/calc":
            subprocess.Popen(["open", "-a", "Calculator"])
            return self._json(200, {"ok": True})

        if p in ("/openpath", "/revealpath"):
            # Ouvre (ou montre dans le Finder) un fichier d'annexe.
            def type_ouvrable(reel):
                if reel and not _ouvrable(reel):     # d'après le nom (un chemin absent sans extension est refusé aussi)
                    raise Refus(403, "type", "Ce type de fichier ne s'ouvre pas depuis l'app (application, script ou page) : "
                                             "utilisez « Afficher » pour le montrer dans le Finder.")
            f = self._annexe(a("path"), "tout", "ouvrir" if p == "/openpath" else "montrer",
                             type_ouvrable if p == "/openpath" else None)
            subprocess.Popen(["open", "-R", f] if p == "/revealpath" else ["open", f])
            return self._json(200, {"ok": True})

        if p == "/copypdf":
            # Copie d'un PDF de « PDF Devis » vers un dossier choisi ; &reveal=1 → le montre dans le Finder.
            f = _dans(os.path.join(BASE_DIR, "PDF Devis"), a("name"))
            if not f or not f.lower().endswith(".pdf"):
                raise Refus(404, "chemin", "Fichier introuvable.")
            dest = _dossier_destination(a("dest"), self._org)
            if not dest:
                raise Refus(400, "chemin", "Dossier de destination introuvable ou non autorisé : choisissez-le avec « … ».")
            with open(f, "rb") as fh:
                n = _ecrire_exclusif(dest, os.path.basename(f), fh)
            out = os.path.join(dest, n)
            if a("reveal", "0") == "1":
                subprocess.Popen(["open", "-R", out])
            return self._json(200, {"ok": True, "path": out, "name": n})

        if p == "/mailpdf":
            return self._mailpdf(q)

        raise Refus(404, "inconnu", "Ressource inconnue.")

    def _mailpdf(self, q):
        # Brouillon visible dans Apple Mail avec le ou les PDF en pièces jointes (plusieurs name=).
        noms = [os.path.basename(n.strip()) for n in q.get("name", []) if n.strip()][:30]
        dossier = os.path.join(BASE_DIR, "PDF PV" if (q.get("dossier", [""])[0]).strip() == "pv" else "PDF Devis")
        fulls = [_dans(dossier, n) for n in noms]
        if not noms or any(f is None or not f.lower().endswith(".pdf") for f in fulls):
            raise Refus(404, "chemin", "Fichier introuvable : %s" % (", ".join(n for n, f in zip(noms, fulls) if not f) or "(aucun)"))
        # Adresses : celles qui ne sont pas reconnues sont ÉCARTÉES (et renvoyées dans « ignorees » pour que l'app les
        # signale), jamais tout le brouillon refusé ; le brouillon reste visible dans Mail, rien n'est envoyé sans clic.
        dests, ignorees = [], []
        for x in _decouper_adresses(q.get("to", [""])[0]):
            adr_ok = _adresse_mail(x)
            if adr_ok and len(dests) < 50 and adr_ok not in dests:
                dests.append(adr_ok)
            elif not adr_ok or len(dests) >= 50:
                ignorees.append(re.sub(r"[\x00-\x1f\x7f]", "", x)[:120])
        sujet = re.sub(r"\s+", " ", (q.get("subject", [""])[0])).strip()[:500]
        corps = (q.get("body", [""])[0]).replace("\r", "")
        if len(corps) > 50000:
            raise Refus(400, "taille", "Texte du courriel trop long.")
        corps = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", corps)
        lignes = [
            'tell application "Mail"',
            '  activate',
            # échapper d'abord, puis convertir les retours à la ligne en « " & return & " »
            '  set m to make new outgoing message with properties {subject:"%s", content:"%s" & return & return, visible:true}' % (
                _texte_applescript(sujet), "\" & return & \"".join(_texte_applescript(l) for l in corps.split("\n"))),
        ]
        for nom_d, adr in dests:
            if nom_d:
                lignes.append('  tell m to make new to recipient at end of to recipients with properties {name:"%s", address:"%s"}'
                              % (_texte_applescript(nom_d), _texte_applescript(adr)))
            else:
                lignes.append('  tell m to make new to recipient at end of to recipients with properties {address:"%s"}' % _texte_applescript(adr))
        for full in fulls:
            lignes.append('  tell content of m to make new attachment with properties {file name:POSIX file "%s"} at after last paragraph' % _texte_applescript(full))
        lignes.append('end tell')
        code, _out, err = _applescript(lignes, 60, "Mail")       # automatisation de Mail refusée → 503 fenetre
        if code != 0:
            raise Refus(500, "mail", "Apple Mail n'a pas pu préparer le brouillon.")
        rep = {"ok": True}
        if ignorees:
            rep["ignorees"] = ignorees
            rep["message"] = ("Adresse(s) non reconnue(s), non ajoutée(s) au brouillon : %s. Ajoutez-les à la main dans Mail."
                              % ", ".join(ignorees))
        return self._json(200, rep)

    # ───────────────────────────── POST ─────────────────────────────
    def _post(self, p, q):
        a = lambda k, d="": (q.get(k, [d])[0] or "")   # noqa: E731

        if p == "/appairer":
            if not self._org:
                raise Refus(403, "origine", "Origine refusée.", cors=False)
            o = self._org
            rep = self._fenetre(o, lambda: demander_autorisation(o))     # 429 attendre, 409 occupe, 503 fenetre
            if rep == "abandon":
                _journal("appairage sans réponse :", o)
                raise Refus(403, "sans_reponse", "La fenêtre d'autorisation du Mac est restée sans réponse : réessayez.")
            if rep != "ok":
                _journal("appairage refusé :", o)
                raise Refus(403, "refuse", "Autorisation refusée sur le Mac.")
            _journal("appairage accepté :", o)
            return self._json(200, {"ok": True, "cle": _cle_de(o, creer=True)})

        if p == "/saveas":
            # Fenêtre Finder « Enregistrer sous » puis écriture du corps reçu à l'emplacement choisi.
            nom = os.path.basename(a("name", "export.txt").strip() or "export.txt")
            nom = re.sub(r"[\x00-\x1f\x7f/:]", "_", nom)[:200]
            ext = os.path.splitext(nom)[1].lower()
            if ext not in EXT_SAVEAS:
                raise Refus(400, "type", "Type de fichier non admis (%s)." % ", ".join(EXT_SAVEAS))
            invite = re.sub(r"\s+", " ", a("prompt", "Enregistrer sous")).strip()[:200] or "Enregistrer sous"
            data = self._corps(MAX_SAVEAS)
            with _une_fenetre():
                out = choisir_nom(invite, nom)
            if not out:
                return self._json(200, {"ok": True, "cancelled": True})
            if not out.lower().endswith(ext):
                # extension retirée par l'utilisateur : on la remet, sans jamais écraser un autre fichier
                n = _ecrire_exclusif(os.path.dirname(out), os.path.basename(out) + ext, data)
                out = os.path.join(os.path.dirname(out), n)
            else:
                # le Finder a déjà demandé « Remplacer ? » si le fichier existait
                _remplacer_atomique(out, data, 0o644)
            return self._json(200, {"ok": True, "path": out})

        if p == "/pdf":
            # Reçoit un PDF et l'ouvre dans Aperçu (macOS).
            #   ?name=<fichier.pdf>  &mode=open (dossier temporaire privé) | save (« PDF Devis ») | pv (« PDF PV »)
            #   &open=0 : ne pas ouvrir ; &remplace=1 : remplacer un PDF du même nom (l'ancien va dans « Anciennes versions »)
            nom = os.path.basename(a("name", "document.pdf").strip() or "document.pdf")
            nom = re.sub(r"[\x00-\x1f\x7f/:]", "_", nom).lstrip(".")[:200] or "document.pdf"
            if not nom.lower().endswith(".pdf"):
                nom += ".pdf"
            mode = a("mode", "open").strip()
            ouvrir = a("open", "1").strip() != "0"
            data = self._corps(MAX_PDF)
            if not data.startswith(b"%PDF-"):      # un PDF commence par %PDF- (jamais un fichier « polyglotte »)
                raise Refus(400, "type", "Le contenu reçu n'est pas un PDF.")
            ancienne = None
            if mode in ("save", "pv"):
                cible = os.path.join(BASE_DIR, "PDF Devis" if mode == "save" else "PDF PV")
                os.makedirs(cible, exist_ok=True)
                if a("remplace", "0") == "1" and os.path.lexists(os.path.join(cible, nom)):
                    existant = os.path.join(cible, nom)
                    if os.path.islink(existant) or not os.path.isfile(existant):
                        raise Refus(409, "chemin", "Le fichier existant ne peut pas être remplacé.")
                    arch = os.path.join(cible, "Anciennes versions")
                    os.makedirs(arch, exist_ok=True)
                    base, ext = os.path.splitext(nom)
                    for n in _nom_libre(arch, "%s (remplacé le %s)%s" % (base, _ts(), ext)):
                        ancienne = n
                        break
                    os.rename(existant, os.path.join(arch, ancienne))
            else:
                cible = _dossier_temp_pdf()
            reel = _ecrire_exclusif(cible, nom, data)
            full = os.path.join(cible, reel)
            ouvert = False
            if ouvrir:
                try:
                    subprocess.Popen(["open", "-a", "Preview", full])
                    ouvert = True
                except Exception:
                    try:
                        subprocess.Popen(["open", full])
                        ouvert = True
                    except Exception:
                        pass
            rep = {"ok": True, "name": reel, "path": full, "saved": mode == "save", "opened": ouvert, "renomme": reel != nom}
            if ancienne:
                rep["ancienne"] = ancienne
            return self._json(200, rep)

        if p == "/gestion/sauver":   # base de gestion (.json.gz produit par SUBGestion)
            data = self._corps(MAX_GESTION)
            if not _gestion_valide(data):
                raise Refus(400, "contenu", "Sauvegarde refusée : ce n'est pas une base SUBGestion complète (gzip attendu).")
            os.makedirs(GESTION_DIR, exist_ok=True)
            # Nom « deltasub_base_AAAAMMJJ_HHMMSS.json.gz » choisi SOUS VERROU au moment de la mise en place (écriture
            # atomique) : deux sauvegardes simultanées prennent deux secondes différentes, jamais « … .json (2).gz ».
            with _VERROU_GESTION:
                try:
                    nom = _ecrire_exclusif(GESTION_DIR, "", data, noms=_noms_gestion())
                except OSError as e:
                    if e.errno == errno.EEXIST:
                        raise Refus(503, "occupe", "Sauvegarde impossible pour l'instant (nom déjà pris) : réessayez.")
                    raise
                _rotation(GESTION_DIR)
            return self._json(200, {"ok": True, "nom": nom, "dossier": GESTION_DIR, "taille": len(data)})

        if p == "/fichiers/ranger":   # copie disque d'un fichier joint (dédupliquée par empreinte)
            data = self._corps(MAX_FICHIER)
            sha = hashlib.sha256(data).hexdigest()
            if a("sha", sha).lower() != sha:
                raise Refus(400, "contenu", "Empreinte incorrecte.")
            d = os.path.join(FICHIERS_DIR, sha[:2])
            os.makedirs(d, exist_ok=True)
            if not os.path.lexists(os.path.join(d, sha)):
                _remplacer_atomique(os.path.join(d, sha), data, 0o644)
            return self._json(200, {"ok": True, "sha": sha, "taille": len(data)})

        if p == "/html2pdf":   # HTML complet → PDF (Chrome sans fenêtre, polices du Mac)
            if not os.path.exists(CHROME):
                raise Refus(501, "chrome", "Google Chrome est introuvable sur ce Mac.")
            data = self._corps(MAX_HTML)
            try:
                html = json.loads(data.decode("utf-8")).get("html", "")
            except (ValueError, AttributeError, UnicodeDecodeError):
                raise Refus(400, "contenu", "Corps JSON {\"html\": …} attendu.")
            if not isinstance(html, str) or not html.strip():
                raise Refus(400, "contenu", "Page HTML vide.")
            if not _VERROU_PDF.acquire(timeout=180):
                raise Refus(503, "occupe", "Création de PDF déjà en cours : réessayez.")
            try:
                pdf = html_vers_pdf(html)
            finally:
                _VERROU_PDF.release()
            if not pdf:
                raise Refus(500, "pdf", "La création du PDF a échoué.")
            return self._octets(pdf, "application/pdf")

        if p == "/save":
            # Sauvegarde Facturation : dossier de base, ou dossier choisi par /pickdir. Jamais d'écrasement.
            data = self._corps(MAX_SAVE)
            try:
                d = json.loads(data.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise Refus(400, "contenu", "Sauvegarde refusée : JSON invalide.")
            if not isinstance(d, dict) or not isinstance(d.get("sa_contrats"), list) or not isinstance(d.get("sa_factures5"), list):
                raise Refus(400, "contenu", "Sauvegarde refusée : « sa_contrats » et « sa_factures5 » requis.")
            brut = a("dir").strip()
            if brut:
                reel = _chemin_reel(brut)
                base = _chemin_reel(BASE_DIR) or os.path.realpath(BASE_DIR)
                admis = reel and (_est_choisi(reel, self._org, ("dossiers",)) or _sous(reel, base))
                if not admis or not os.path.isdir(reel):
                    raise Refus(400, "chemin", "Dossier non autorisé : choisissez-le avec le bouton « … » (Finder).")
                cible = reel
            else:
                cible = BASE_DIR
                os.makedirs(cible, exist_ok=True)
            n = _ecrire_exclusif(cible, PREFIX + _ts() + ".json", data)
            return self._json(200, {"ok": True, "name": n, "path": os.path.join(cible, n)})

        raise Refus(404, "inconnu", "Ressource inconnue.")


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    _places = threading.BoundedSemaphore(32)      # requêtes simultanées au plus

    def process_request(self, request, client_address):
        if not self._places.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._places.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._places.release()


def main(argv):
    if "--oublier" in argv:
        _dossier_prive()
        for f in (CLES_FICHIER, CHOIX_FICHIER):
            try:
                os.remove(f)
            except FileNotFoundError:
                pass
        print("Autorisations retirées : chaque page devra être autorisée à nouveau, et les fichiers choisis le seront de nouveau.")
        print("Le serveur en marche en tient compte dès sa requête suivante (il relit ces fichiers ; pas besoin de le redémarrer).")
        return 0
    _charger_stock()
    print("─" * 64)
    print(" Serveur de sauvegarde — Substances Architectes / Facturation et SUBGestion")
    print(" URL       : http://127.0.0.1:%d (pages autorisées seulement)" % PORT)
    print(" Dossier   : %s" % BASE_DIR)
    print(" Gestion   : %s" % GESTION_DIR)
    print(" Clés      : %s (%d page(s) autorisée(s))" % (CLES_FICHIER, len(_CLES)))
    print("             retirer toutes les autorisations : python3 -I fact_backup_server.py --oublier")
    print(" (laissez cette fenêtre ouverte ; Ctrl+C pour arrêter)")
    print("─" * 64)
    with Server(("127.0.0.1", PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nArrêt du serveur.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
