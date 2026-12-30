#!/usr/bin/env python3
"""
Surveillance en arrière-plan pour le verrouillage de dossier.
À lancer via LaunchAgent. Demande le mot de passe via une boîte de dialogue macOS
quand un nouveau fichier est détecté.
"""

import os
import sys
import time
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("Installez watchdog : pip3 install watchdog")
    sys.exit(1)

SALT_FILE = ".folder_lock_salt"
ENCRYPTED_EXT = ".locked"


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


def ask_password_macos(filename: str) -> str:
    """Affiche une boîte de dialogue macOS pour demander le mot de passe."""
    script = f'''
    tell application "System Events"
        set thePassword to text returned of (display dialog "Nouveau fichier détecté : {filename}\\n\\nEntrez le mot de passe pour le chiffrer :" default answer "" with hidden answer buttons {{"Annuler", "Chiffrer"}} default button "Chiffrer" with icon caution)
    end tell
    return thePassword
    '''
    try:
        import subprocess
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return ""


def encrypt_file(file_path: Path, password: str, folder: Path):
    salt_path = folder / SALT_FILE
    if not salt_path.exists():
        return False
    salt = salt_path.read_bytes()
    try:
        key = derive_key(password, salt)
        fernet = Fernet(key)
        data = file_path.read_bytes()
        encrypted = fernet.encrypt(data)
        locked_path = Path(str(file_path) + ENCRYPTED_EXT)
        locked_path.write_bytes(encrypted)
        file_path.unlink()
        return True
    except Exception:
        return False


class NewFileHandler(FileSystemEventHandler):
    def __init__(self, folder: Path):
        self.folder = folder

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.name == SALT_FILE or path.name.endswith(ENCRYPTED_EXT):
            return
        # Attendre un peu que le fichier soit complètement écrit
        time.sleep(0.5)
        if not path.exists():
            return

        password = ask_password_macos(path.name)
        if password:
            if encrypt_file(path, password, self.folder):
                # Notification de succès
                os.system(f'''osascript -e 'display notification "Fichier {path.name} chiffré" with title "Verrouillage de dossier"' ''')
            else:
                os.system('''osascript -e 'display notification "Échec du chiffrement (mot de passe incorrect ?)" with title "Verrouillage de dossier"' ''')


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 watcher.py /chemin/vers/le/dossier")
        sys.exit(1)

    folder = Path(sys.argv[1]).expanduser().resolve()
    if not folder.is_dir():
        print(f"Dossier introuvable : {folder}")
        sys.exit(1)

    if not (folder / SALT_FILE).exists():
        print("Ce dossier ne semble pas verrouillé (sel manquant).")
        sys.exit(1)

    print(f"Surveillance de : {folder}")
    event_handler = NewFileHandler(folder)
    observer = Observer()
    observer.schedule(event_handler, str(folder), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()
