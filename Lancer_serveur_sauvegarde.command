#!/bin/bash
# Double-cliquez ce fichier pour démarrer le serveur de sauvegarde de l'app Facturation / SUBGestion.
# Laissez la fenêtre du Terminal ouverte tant que vous utilisez l'application.
# Pour arrêter le serveur : fermez la fenêtre, ou appuyez sur Ctrl+C.
# La première fois qu'une page l'utilise, le Mac demande « Autoriser … à utiliser le serveur de sauvegarde ? ».

cd "$(dirname "$0")" || exit 1
echo "Démarrage du serveur de sauvegarde…"
# -I : mode isolé — aucun module Python déposé dans ce dossier (partagé) n'est chargé à la place des modules standard.
python3 -I "$(pwd)/fact_backup_server.py"
echo ""
echo "Le serveur s'est arrêté. Vous pouvez fermer cette fenêtre."
