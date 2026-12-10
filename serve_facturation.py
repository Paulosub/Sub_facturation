#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Serveur d'aperçu local pour Facturation.html — http://localhost:7654 (127.0.0.1 seulement).

AUTO-RÉPARATION : /tmp est effacé au redémarrage du Mac. Ce script vit dans le dossier de l'application (persistant) et, à
chaque démarrage, recopie Facturation.html depuis la source vers le dossier d'aperçu (/tmp/fact_preview).

SÉCURITÉ (09.12.2026) : n'écoute que sur 127.0.0.1 et ne sert QUE la page Facturation.html — jamais la liste d'un dossier,
ni .git, ni un fichier caché, ni une sauvegarde, ni ce script. Lancement : python3 -I serve_facturation.py
Variables pour les essais : FACT_APERCU_PORT (port), FACT_APERCU_DIR (dossier d'aperçu).
"""
import http.server
import os
import shutil
import socketserver
import stat
import tempfile

PORT = int(os.environ.get("FACT_APERCU_PORT", "7654"))
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "Facturation.html")                       # fichier source (persistant)
ROOT = os.environ.get("FACT_APERCU_DIR", "/tmp/fact_preview")      # dossier d'aperçu (volatil)
PAGE = "Facturation.html"
ADRESSES = {"/": PAGE, "/" + PAGE: PAGE}                            # seules adresses servies


def _preparer():
    """Dossier d'aperçu à soi (pas un lien, pas un dossier d'un autre compte), puis copie de la dernière version de la page."""
    os.makedirs(ROOT, mode=0o700, exist_ok=True)
    st = os.lstat(ROOT)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise SystemExit("Dossier d'aperçu refusé (lien ou autre propriétaire) : %s" % ROOT)
    os.chmod(ROOT, 0o700)
    dest = os.path.join(ROOT, PAGE)
    try:
        if not os.path.exists(SRC):
            print("ATTENTION : source introuvable : %s" % SRC)
        elif not (os.path.exists(dest) and os.path.samefile(SRC, dest)):
            fd, tmp = tempfile.mkstemp(prefix=".tmp_", dir=ROOT)
            with os.fdopen(fd, "wb") as fh, open(SRC, "rb") as src:
                shutil.copyfileobj(src, fh, 1 << 20)
            os.chmod(tmp, 0o600)
            os.replace(tmp, dest)       # remplace aussi un éventuel lien, sans le suivre
            print("Aperçu synchronisé depuis la source : %s" % SRC)
    except OSError as e:
        print("Avertissement (copie source -> aperçu) :", e)


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "Apercu"
    sys_version = ""

    def log_message(self, *args):
        pass  # silence

    def _servir(self, corps):
        chemin = self.path.split("?", 1)[0].split("#", 1)[0]
        nom = ADRESSES.get(chemin)
        hote = (self.headers.get("Host") or "").lower()
        if hote not in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT):
            nom = None              # rebinding DNS : seul localhost
        f = os.path.join(ROOT, nom) if nom else None
        try:
            if not f or not stat.S_ISREG(os.lstat(f).st_mode):
                raise FileNotFoundError
            with open(f, "rb") as fh:
                data = fh.read()
        except OSError:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", "13")
            self.end_headers()
            if corps:
                self.wfile.write(b"Introuvable.\n")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        # Pas de cache : chaque rechargement récupère la dernière version.
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if corps:
            self.wfile.write(data)

    def do_GET(self):
        self._servir(True)

    def do_HEAD(self):
        self._servir(False)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    _preparer()
    with Server(("127.0.0.1", PORT), Handler) as httpd:
        print("Aperçu Facturation servi sur http://localhost:%d (page seule, dossier %s)" % (PORT, ROOT))
        httpd.serve_forever()
