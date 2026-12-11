#!/bin/zsh
# Reprend dans DeltaSub les données de la DERNIÈRE sauvegarde nocturne de Deltaproject.
# ⚠ REMPLACE toutes les données de DeltaSub par celles de Deltaproject (à utiliser pendant la
#   transition, tant que Deltaproject reste l'outil de référence).
# Lecture seule côté Deltaproject : seule une copie de la sauvegarde est ouverte.
# À lancer par « zsh outils_deltaproject/importer_dans_deltasub.sh » (une copie du dossier ne garde pas forcément le droit d'exécution).
set -e
HERE=${0:A:h}; APP=${HERE:h}
BK=$(ls -d /Volumes/SUBSTANCES/Deltaproject/Backup/*/ | sort | tail -1)
OUT=$APP/extraction_deltaproject
echo "Sauvegarde Deltaproject utilisée : $BK"
# outil d’extraction : son chemin n’est écrit que dans reprise_subgestion.py (EXTRAIRE), qui le donne ici
EXTRAIRE=$(python3 -I "$HERE/reprise_subgestion.py" --outil-extraction)
[ -f "$EXTRAIRE" ] || { echo "Outil d’extraction introuvable : $EXTRAIRE" >&2; exit 1; }
/bin/zsh "$EXTRAIRE" "${BK%/}" "$OUT"   # par zsh : extraire.sh n’a pas le droit d’exécution (ses copies ne le gardent pas)
python3 "$APP/serveur_deltasub.py" --importer-deltaproject "$OUT" --force
echo "Terminé. Rechargez DeltaSub sur les postes ouverts."
