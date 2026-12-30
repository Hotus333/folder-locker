#!/bin/bash
# Installe la surveillance en arrière-plan pour un dossier
# Usage : ./install_watcher.sh /chemin/vers/le/dossier

if [ -z "$1" ]; then
  echo "Usage: $0 /chemin/vers/le/dossier/verrouillé"
  exit 1
fi

FOLDER=$(cd "$1" && pwd)
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
WATCHER="$SCRIPT_DIR/watcher.py"
PLIST_NAME="com.hotus333.folderlocker.plist"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_NAME"

# Vérifier que le dossier est verrouillé
if [ ! -f "$FOLDER/.folder_lock_salt" ]; then
  echo "Erreur : le dossier ne semble pas verrouillé (fichier .folder_lock_salt manquant)."
  exit 1
fi

mkdir -p "$HOME/Library/LaunchAgents"

cat > "$PLIST_PATH" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.hotus333.folderlocker</string>
    <key>ProgramArguments</key>
    <array>
        <string>$(which python3)</string>
        <string>$WATCHER</string>
        <string>$FOLDER</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/folderlocker.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/folderlocker.err</string>
</dict>
</plist>
EOF

# Charger l'agent
launchctl unload "$PLIST_PATH" 2>/dev/null
launchctl load "$PLIST_PATH"

echo "Surveillance installée pour : $FOLDER"
echo "Elle démarrera automatiquement au login et tournera en arrière-plan."
echo "Pour l'arrêter : launchctl unload $PLIST_PATH"
