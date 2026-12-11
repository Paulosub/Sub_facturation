#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Retire d'une base reprise ce que le NAS ne doit pas servir aux postes (demande de Paulo du 09.12.2026 : aucune trace de l'ancien
logiciel) : noms de classes de programme dans les documents types, chemins de l'ancien volume,
libellés d'origine des groupes de modèles et des dossiers.

Seul endroit où ces règles sont écrites ; appelé par reprise_subgestion.py et exporter_base_deltasub.py (tout le
fichier produit) et par les convertisseurs.
Les textes saisis par le bureau (tâches, heures…) ne sont jamais touchés. Bibliothèque standard de Python uniquement.

Base déjà en service (une seule fois) : exporter la base (administrateur), puis
    python3 -I sans_noms_internes.py <export .json.gz> [<sortie .json.gz>]
et importer la sortie à la place (nas/LISEZMOI.md ▸ « Base reprise avant le 10.12.2026 »). L'export n'est pas modifié."""
import gzip, json, os, re, sys

# « paquet.Classe$Genre|champ » (clé « f » d'un champ, d'un tableau ou d'une image) → « x|champ » : l'app ne lit que le nom qui suit
# la barre (svField, split('|') dans DeltaSub.html, sg3_docsub.js, sg3_impressions.js) ; « x| » est déjà sa forme neutre (ch11aFlat).
CHAMP = re.compile(r"^[\w.]+\$\w+\|(?=.)")

# Libellés d'origine → les mêmes libellés que la conversion de la page (⚠ JUMELLE de FR_TRACES et frSeulOps, DeltaSub.html : les modifier
# ensemble). Reconnus par leur place, pas par leur texte : le groupe « Default » est verrouillé (personne ne le renomme dans l'app) et
# aucun écran ne montre ni ne modifie les dossiers par défaut.
GROUPE_ORIGINE = "Substances Originaux"                        # choix de Paulo, 18.10.2026
DOSSIERS = {0: "Fichiers", 1: "Modèles", 2: "Affaires"}        # defaultpath.TYPECODE


def champs(x):
    """Noms de classes retirés des champs d'un document (modifié sur place) → le document."""
    if isinstance(x, list):
        for v in x:
            champs(v)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k == "f" and isinstance(v, str):
                x[k] = CHAMP.sub("x|", v)
            else:
                champs(v)
    return x


def enregistrement(t, v):
    """Enregistrement « v » de la collection « t » prêt à être servi (modifié sur place) → lui-même."""
    champs(v)
    if not isinstance(v, dict):
        return v
    if t == "defaultpath" and v.get("PATH"):                  # aucun écran ne lit ces chemins
        v["PATH"] = ""
    if t == "defaultpath" and v.get("TYPECODE") in DOSSIERS:
        v["NAMEFR"] = DOSSIERS[v["TYPECODE"]]
    if t == "modelegroupe" and v.get("groupe") == "Default":
        v["libelle"] = GROUPE_ORIGINE
    if t == "formtemplategroup" and v.get("NAME") == "Default":
        v["NAMEFR"] = GROUPE_ORIGINE
    if t == "sg_meta":
        v.pop("SOURCE", None)                                 # nom du dossier d'extraction (marque des reprises d'avant le 10.12.2026)
    if t == "costestimate" and isinstance(v.get("source"), dict) and v["source"].get("fichier"):   # ni la provenance du devis
        v["source"]["fichier"] = ""
    return v


def main(argv):
    if len(argv) not in (2, 3):
        print(__doc__)
        return 2
    entree = argv[1]
    sortie = argv[2] if len(argv) == 3 else re.sub(r"(\.json)?(\.gz)?$", "", entree) + "_propre.json.gz"
    if os.path.abspath(sortie) == os.path.abspath(entree):
        sys.exit("La sortie doit être un autre fichier que l'export.")
    with gzip.open(entree, "rt", encoding="utf-8") as f:
        base = json.load(f)
    if not isinstance(base, dict) or not isinstance(base.get("tables"), dict):
        sys.exit("Ce fichier n'est pas un export de base.")
    n = 0
    for t, lignes in base["tables"].items():
        for r in lignes.values():
            avant = json.dumps(r.get("v"))
            n += json.dumps(enregistrement(t, r.get("v"))) != avant
    with gzip.open(sortie, "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(base, f, ensure_ascii=False, separators=(",", ":"))
    print("%d enregistrement(s) corrigé(s) → %s" % (n, sortie))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
