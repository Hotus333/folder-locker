#!/bin/bash
# Crée une application Mac autonome (.app) pour le verrouilleur de dossier
# À exécuter dans le dossier du projet

set -e

echo "Installation de PyInstaller..."
pip3 install pyinstaller

echo "Construction de l'application..."
pyinstaller --windowed \
  --name "Verrouillage Dossier" \
  --icon NONE \
  --add-data "watcher.py:." \
  folder_locker.py

echo ""
echo "Terminé !"
echo "L'application se trouve dans : dist/Verrouillage Dossier.app"
echo ""
echo "Vous pouvez la glisser dans le dossier Applications."
echo "Pour la lancer : double-cliquez dessus."
