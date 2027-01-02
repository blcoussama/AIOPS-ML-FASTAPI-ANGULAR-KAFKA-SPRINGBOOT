#!/usr/bin/env bash
# Télécharge le jeu « Incident management process enriched event log » (UCI, CC BY 4.0)
# dans donnees/brutes/ (non versionné) et vérifie les empreintes de l'archive et du CSV.
# Usage, depuis la racine du dépôt : bash donnees/telecharger.sh
set -euo pipefail

URL="https://archive.ics.uci.edu/static/public/498/incident+management+process+enriched+event+log.zip"
SHA256_ZIP="6294e29a311647306bfdfc85783f7df66517c197b9cd49aa5ee36ba9c525d1d6"
SHA256_CSV="fd184bbfd62329cfe093e99da2ea7071905f2ead91900b448eb2635870821bef"

DOSSIER="$(cd "$(dirname "$0")" && pwd)/brutes"
mkdir -p "$DOSSIER"
cd "$DOSSIER"

if [ ! -f incident_event_log.zip ]; then
  echo "Téléchargement de l'archive…"
  curl -fsSL -o incident_event_log.zip "$URL"
fi
echo "$SHA256_ZIP  incident_event_log.zip" | sha256sum -c -

unzip -o -q incident_event_log.zip incident_event_log.csv
echo "$SHA256_CSV  incident_event_log.csv" | sha256sum -c -
echo "Jeu prêt : $DOSSIER/incident_event_log.csv"
