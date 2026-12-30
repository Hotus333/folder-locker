# Verrouillage de dossier AES - Application Mac

## Créer une vraie application (.app)

Dans le Terminal, depuis le dossier du projet :

```bash
cd ~/folder-locker
git pull
chmod +x build_mac_app.sh
./build_mac_app.sh
```

Cela crée :
```
dist/Verrouillage Dossier.app
```

### Installer

1. Ouvrez le Finder
2. Allez dans le dossier `folder-locker/dist/`
3. Glissez **Verrouillage Dossier.app** dans le dossier **Applications**
4. Double-cliquez pour lancer

C’est une application autonome (pas besoin de Terminal).

## Lancer sans packaging (version script)

```bash
pip3 install -r requirements-locker.txt
python3 folder_locker.py
```

## Surveillance permanente

Après avoir verrouillé un dossier, pour que la surveillance continue même application fermée :

```bash
chmod +x install_watcher.sh
./install_watcher.sh "/chemin/vers/votre/dossier"
```
