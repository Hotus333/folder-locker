#!/usr/bin/env python3
"""
Verrouilleur de dossier AES - Version Mac
Chiffrement fort + surveillance des nouveaux fichiers.
"""

import os
import sys
import threading
from pathlib import Path
from tkinter import Tk, Frame, Label, Button, Entry, Text, Scrollbar, filedialog, messagebox, ttk

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False

SALT_FILE = ".folder_lock_salt"
ENCRYPTED_EXT = ".locked"


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key


class NewFileHandler(FileSystemEventHandler):
    def __init__(self, app):
        self.app = app

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.name == SALT_FILE or path.name.endswith(ENCRYPTED_EXT):
            return
        # Nouveau fichier détecté
        self.app.root.after(0, lambda: self.app.prompt_encrypt_new(path))


class FolderLockerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Verrouillage de dossier (AES)")
        self.root.geometry("700x600")
        self.root.configure(bg="#2b2b2b")

        self.folder_path = None
        self.observer = None
        self.current_password = None
        self.is_watching = False

        self.create_widgets()

    def create_widgets(self):
        Label(self.root, text="Verrouillage de dossier AES", font=("Helvetica", 18, "bold"),
              bg="#2b2b2b", fg="white").pack(pady=(15, 5))

        Label(self.root, text="Chiffrement fort + proposition automatique pour les nouveaux fichiers",
              font=("Helvetica", 11), bg="#2b2b2b", fg="#aaaaaa").pack(pady=(0, 12))

        btn_frame = Frame(self.root, bg="#2b2b2b")
        btn_frame.pack(fill="x", padx=40, pady=5)

        Button(btn_frame, text="Choisir un dossier", command=self.select_folder,
               bg="#1f6aa5", fg="white", relief="flat", padx=12, pady=6).pack(side="left", expand=True)

        self.lbl_folder = Label(self.root, text="Aucun dossier sélectionné", bg="#2b2b2b", fg="#cccccc", wraplength=620)
        self.lbl_folder.pack(pady=4)

        Label(self.root, text="Mot de passe :", bg="#2b2b2b", fg="white").pack(pady=(10, 2))
        self.entry_pass = Entry(self.root, show="•", width=40, font=("Helvetica", 12))
        self.entry_pass.pack(pady=2)

        Label(self.root, text="Confirmer le mot de passe (pour verrouiller) :", bg="#2b2b2b", fg="white").pack(pady=(6, 2))
        self.entry_pass2 = Entry(self.root, show="•", width=40, font=("Helvetica", 12))
        self.entry_pass2.pack(pady=2)

        action_frame = Frame(self.root, bg="#2b2b2b")
        action_frame.pack(fill="x", padx=40, pady=12)

        Button(action_frame, text="Verrouiller le dossier", command=self.start_lock,
               bg="#c0392b", fg="white", relief="flat", padx=10, pady=8).pack(side="left", expand=True, padx=(0, 5))
        Button(action_frame, text="Déverrouiller le dossier", command=self.start_unlock,
               bg="#27ae60", fg="white", relief="flat", padx=10, pady=8).pack(side="left", expand=True)

        self.lbl_watch = Label(self.root, text="Surveillance : inactive", bg="#2b2b2b", fg="#888888")
        self.lbl_watch.pack(pady=4)

        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=40, pady=6)

        self.lbl_status = Label(self.root, text="", bg="#2b2b2b", fg="#aaaaaa")
        self.lbl_status.pack()

        log_frame = Frame(self.root, bg="#2b2b2b")
        log_frame.pack(fill="both", expand=True, padx=40, pady=8)

        self.log_box = Text(log_frame, height=10, bg="#1e1e1e", fg="#dddddd", font=("Menlo", 11),
                            relief="flat", insertbackground="white")
        scrollbar = Scrollbar(log_frame, command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scrollbar.set)
        self.log_box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.log("Prêt. Choisissez un dossier et un mot de passe.")
        if not WATCHDOG_AVAILABLE:
            self.log("Note : installez 'watchdog' pour la surveillance automatique des nouveaux fichiers.")

    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.root.update_idletasks()

    def select_folder(self):
        path = filedialog.askdirectory(title="Choisir le dossier")
        if path:
            self.folder_path = Path(path)
            self.lbl_folder.config(text=str(self.folder_path))
            self.log(f"Dossier sélectionné : {self.folder_path.name}")
            self.stop_watching()

    def get_password(self, confirm=False):
        pwd = self.entry_pass.get()
        if not pwd:
            messagebox.showwarning("Mot de passe", "Veuillez entrer un mot de passe.")
            return None
        if confirm:
            if pwd != self.entry_pass2.get():
                messagebox.showerror("Erreur", "Les mots de passe ne correspondent pas.")
                return None
        return pwd

    def start_lock(self):
        if not self.folder_path:
            messagebox.showwarning("Dossier", "Choisissez d'abord un dossier.")
            return
        pwd = self.get_password(confirm=True)
        if not pwd:
            return
        self.current_password = pwd
        threading.Thread(target=self.lock_folder, args=(pwd,), daemon=True).start()

    def start_unlock(self):
        if not self.folder_path:
            messagebox.showwarning("Dossier", "Choisissez d'abord un dossier.")
            return
        pwd = self.get_password(confirm=False)
        if not pwd:
            return
        self.stop_watching()
        threading.Thread(target=self.unlock_folder, args=(pwd,), daemon=True).start()

    def start_watching(self):
        if not WATCHDOG_AVAILABLE or not self.folder_path or self.is_watching:
            return
        self.stop_watching()
        event_handler = NewFileHandler(self)
        self.observer = Observer()
        self.observer.schedule(event_handler, str(self.folder_path), recursive=True)
        self.observer.start()
        self.is_watching = True
        self.lbl_watch.config(text="Surveillance : active (nouveaux fichiers détectés)", fg="#27ae60")
        self.log("Surveillance du dossier activée.")

    def stop_watching(self):
        if self.observer:
            self.observer.stop()
            self.observer.join(timeout=1)
            self.observer = None
        self.is_watching = False
        self.lbl_watch.config(text="Surveillance : inactive", fg="#888888")

    def prompt_encrypt_new(self, path: Path):
        if not path.exists():
            return
        answer = messagebox.askyesno(
            "Nouveau fichier détecté",
            f"Le fichier « {path.name} » a été ajouté.\n\nVoulez-vous le chiffrer maintenant ?"
        )
        if answer and self.current_password:
            threading.Thread(target=self.encrypt_single_file, args=(path, self.current_password), daemon=True).start()

    def encrypt_single_file(self, file_path: Path, password: str):
        folder = self.folder_path
        salt_path = folder / SALT_FILE
        if not salt_path.exists():
            self.log("Sel manquant, impossible de chiffrer.")
            return
        salt = salt_path.read_bytes()
        try:
            key = derive_key(password, salt)
            fernet = Fernet(key)
            data = file_path.read_bytes()
            encrypted = fernet.encrypt(data)
            locked_path = file_path.with_suffix(file_path.suffix + ENCRYPTED_EXT)
            locked_path.write_bytes(encrypted)
            file_path.unlink()
            self.log(f"✓ Nouveau fichier chiffré : {file_path.name}")
        except Exception as e:
            self.log(f"✗ Échec chiffrement {file_path.name} : {e}")

    def lock_folder(self, password: str):
        folder = self.folder_path
        salt_path = folder / SALT_FILE

        if salt_path.exists():
            salt = salt_path.read_bytes()
        else:
            salt = os.urandom(16)
            salt_path.write_bytes(salt)

        try:
            key = derive_key(password, salt)
            fernet = Fernet(key)
        except Exception as e:
            self.log(f"Erreur clé : {e}")
            return

        files = [p for p in folder.rglob("*") if p.is_file() and p.name != SALT_FILE and not str(p).endswith(ENCRYPTED_EXT)]
        if not files:
            self.log("Aucun fichier à chiffrer.")
            self.start_watching()
            return

        total = len(files)
        self.progress["value"] = 0
        self.log(f"Verrouillage de {total} fichier(s)...")

        success = 0
        for i, file_path in enumerate(files):
            try:
                data = file_path.read_bytes()
                encrypted = fernet.encrypt(data)
                locked_path = Path(str(file_path) + ENCRYPTED_EXT)
                locked_path.write_bytes(encrypted)
                file_path.unlink()
                success += 1
                self.log(f"✓ {file_path.name}")
            except Exception as e:
                self.log(f"✗ {file_path.name} : {e}")

            self.progress["value"] = ((i + 1) / total) * 100
            self.lbl_status.config(text=f"{i+1}/{total}")

        self.lbl_status.config(text="Terminé")
        self.log(f"Verrouillage terminé : {success}/{total} fichiers chiffrés.")
        messagebox.showinfo("Terminé", f"{success} fichier(s) verrouillé(s).")
        self.start_watching()

    def unlock_folder(self, password: str):
        folder = self.folder_path
        salt_path = folder / SALT_FILE

        if not salt_path.exists():
            self.log("Aucun sel trouvé.")
            messagebox.showerror("Erreur", "Dossier non verrouillé ou sel manquant.")
            return

        salt = salt_path.read_bytes()
        try:
            key = derive_key(password, salt)
            fernet = Fernet(key)
        except Exception as e:
            self.log(f"Erreur clé : {e}")
            return

        locked_files = [p for p in folder.rglob(f"*{ENCRYPTED_EXT}") if p.is_file()]
        if not locked_files:
            self.log("Aucun fichier verrouillé trouvé.")
            return

        total = len(locked_files)
        self.progress["value"] = 0
        self.log(f"Déverrouillage de {total} fichier(s)...")

        success = 0
        for i, locked_path in enumerate(locked_files):
            try:
                encrypted = locked_path.read_bytes()
                data = fernet.decrypt(encrypted)
                original_path = Path(str(locked_path)[:-len(ENCRYPTED_EXT)])
                original_path.write_bytes(data)
                locked_path.unlink()
                success += 1
                self.log(f"✓ {original_path.name}")
            except Exception as e:
                self.log(f"✗ {locked_path.name} : {e}")

            self.progress["value"] = ((i + 1) / total) * 100
            self.lbl_status.config(text=f"{i+1}/{total}")

        self.lbl_status.config(text="Terminé")
        self.log(f"Déverrouillage terminé : {success}/{total} fichiers restaurés.")
        if success == total:
            messagebox.showinfo("Terminé", "Dossier déverrouillé avec succès.")
        else:
            messagebox.showwarning("Partiel", f"{success}/{total} fichiers déverrouillés.")


def main():
    root = Tk()
    app = FolderLockerApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (app.stop_watching(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
