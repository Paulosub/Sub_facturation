#!/bin/bash
# Prépare (ou met à jour) l'app sur le NAS : reconstruit SUBGestion 3, puis nettoie (nas/nettoyer.py) la page, le serveur et
# docker-compose.yml avant de les copier. Rien n'est copié si un contrôle échoue (traces de l'ancien logiciel, données du bureau,
# gabarits PDF non approuvés, sites externes).
# À lancer par « bash » : une copie du dossier (partage réseau, clone) ne garde pas forcément le droit d'exécution.
#   bash nas/preparer.sh                 → copie dans /Volumes/subgestion/app si le partage est monté, sinon dans nas/a_copier/app
#   bash nas/preparer.sh <dossier>       → copie dans ce dossier
#   bash nas/preparer.sh --retirer-ancien [<dossier>]
#                                        → APRÈS « Construire » : retire le lanceur de transition (ancien nom du fichier du serveur)
# Prérequis : nas/controle_donnees.txt (liste locale des données interdites, hors de git) — voir nas/nettoyer.py --extraire-donnees.
# Serveur déployé : serveur_subgestion.py (copie nettoyée de serveur_deltasub.py), variables SUBGESTION_* dans docker-compose.yml.
# Passage à serveur_subgestion.py (09.12.2026) : le conteneur garde sa configuration (ancienne commande, anciennes variables) tant
# que le projet n'est pas reconstruit. Pour que « Redémarrer » ou un redémarrage du NAS n'échoue pas d'ici là, l'ancien fichier du
# serveur est REMPLACÉ par un lanceur de transition (nettoyer.py --relais) qui démarre serveur_subgestion.py avec ces réglages.
# Après un changement de docker-compose.yml : Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ Construire (« Redémarrer » ne
# relit pas docker-compose.yml) ; après un changement du serveur seul, « Redémarrer » suffit. Une nouvelle page est servie tout de suite.
set -e
ICI="$(cd "$(dirname "$0")/.." && pwd)"
ANCIEN=serveur_deltasub.py            # nom du fichier que lance l'ancienne configuration du conteneur
G=$'\033[1m'; N=$'\033[0m'; [ -t 1 ] || { G=; N=; }
dest_defaut() {
  if [ -d /Volumes/subgestion ]; then echo /Volumes/subgestion/app; else echo "$ICI/nas/a_copier/app"; fi
}

if [ "${1:-}" = "--retirer-ancien" ]; then
  DEST="${2:-$(dest_defaut)}"
  if [ ! -e "$DEST/$ANCIEN" ]; then echo "✓ Rien à retirer : $DEST/$ANCIEN n'existe pas."; exit 0; fi
  if ! grep -q "/app/serveur_subgestion.py" "$DEST/docker-compose.yml" 2>/dev/null; then
    echo "✗ $DEST/docker-compose.yml ne lance pas encore serveur_subgestion.py : lancez d'abord bash nas/preparer.sh." >&2; exit 1
  fi
  echo "${G}Le lanceur de transition $ANCIEN ne doit être retiré qu'APRÈS :${N}"
  echo "  Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ Construire, puis l'app ouverte et la connexion vérifiée."
  printf "Construire est-il fait et l'app répond-elle ? Tapez « oui » pour retirer %s : " "$ANCIEN"
  read -r REP || REP=
  if [ "$REP" != "oui" ]; then echo "✗ Rien n'a été retiré."; exit 1; fi
  rm -f "$DEST/$ANCIEN"
  echo "✓ $DEST/$ANCIEN retiré."
  exit 0
fi

DEST="${1:-$(dest_defaut)}"
case "$DEST" in --*) echo "✗ option inconnue : $DEST" >&2; exit 2;; esac
bandeau() {   # rappel en tête et en fin de sortie
  echo "${G}════════════════════════════════════════════════════════════════════════════════════════════════════${N}"
  echo "${G}⚠ À FAIRE SUR LE NAS : Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ CONSTRUIRE (pas « Redémarrer »).${N}"
  echo "${G}  $1${N}"
  if [ -e "$DEST/$ANCIEN" ]; then
    echo "${G}  Ensuite seulement (app ouverte, connexion vérifiée) : bash nas/preparer.sh --retirer-ancien  (retire $ANCIEN).${N}"
  fi
  echo "${G}════════════════════════════════════════════════════════════════════════════════════════════════════${N}"
}
# versions servies : d'abord préparées à part, copiées seulement si toutes passent les contrôles
PRET="$(mktemp -d "${TMPDIR:-/tmp}/subgestion_nas.XXXXXX")"
trap 'rm -rf "$PRET"' EXIT
python3 -I "$ICI/nas/nettoyer.py" --compose "$ICI/nas/docker-compose.yml" "$PRET/docker-compose.yml" serveur_subgestion.py
COMPOSE_CHANGE=0
if [ -e "$DEST/docker-compose.yml" ] && ! cmp -s "$PRET/docker-compose.yml" "$DEST/docker-compose.yml"; then COMPOSE_CHANGE=1; fi
if [ -e "$DEST/$ANCIEN" ]; then
  bandeau "Le conteneur lance encore $ANCIEN (ancienne configuration) : la nouvelle configuration n'est prise qu'à « Construire »."
elif [ "$COMPOSE_CHANGE" = 1 ]; then
  bandeau "docker-compose.yml va changer."
fi
python3 "$ICI/subgestion3/construire.py"
python3 -I "$ICI/nas/nettoyer.py" "$ICI/SUBGestion3.html" "$PRET/SUBGestion3.html"
python3 -I "$ICI/nas/nettoyer.py" --serveur "$ICI/serveur_deltasub.py" "$PRET/serveur_subgestion.py"
python3 -I "$ICI/nas/nettoyer.py" --relais "$PRET/relais.py" "$PRET/serveur_subgestion.py"
mkdir -p "$DEST"
cp "$PRET/SUBGestion3.html" "$PRET/serveur_subgestion.py" "$PRET/docker-compose.yml" "$DEST/"
rm -f "$DEST/DeltaSub.html"   # jamais servie depuis le NAS (non nettoyée)
if [ -e "$DEST/$ANCIEN" ]; then   # ancien serveur (ou lanceur d'une copie précédente) → lanceur de transition, jamais supprimé ici
  cp "$PRET/relais.py" "$DEST/$ANCIEN"
fi
mkdir -p "$DEST/../donnees" "$DEST/../sauvegardes" "$DEST/../certificats" 2>/dev/null || true
# jeton Infomaniak (HTTPS) : modèle créé une seule fois, jamais écrasé ; à compléter sur le NAS (voir nas/LISEZMOI.md)
if [ ! -e "$DEST/../certificats/infomaniak.env" ]; then
  printf '%s\n' "# Jeton API Infomaniak (droits sur les domaines) pour le certificat HTTPS de gestion.substances.ch." \
    "# Remplacer la ligne ci-dessous par : INFOMANIAK_API_TOKEN=le_jeton   (sans espace ni guillemets)" \
    "INFOMANIAK_API_TOKEN=" > "$DEST/../certificats/infomaniak.env"
fi
echo "✓ App copiée dans : $DEST"
ls -la "$DEST"
if [ -e "$DEST/$ANCIEN" ]; then
  bandeau "$ANCIEN est maintenant un lanceur de transition : « Redémarrer » ou un redémarrage du NAS démarrent serveur_subgestion.py."
elif [ "$COMPOSE_CHANGE" = 1 ]; then
  bandeau "docker-compose.yml a changé (serveur_subgestion.py, variables SUBGESTION_*). La base reste /donnees/deltasub.sqlite."
fi
