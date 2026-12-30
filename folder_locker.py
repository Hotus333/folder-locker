#!/usr/bin/env python3
"""
Verrouilleur de dossier AES - Version Mac
Chiffrement fort des fichiers d'un dossier avec mot de passe.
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

SALT_FILE = ".folder_lock_salt"
ENCRYPTED_EXT = ".locked"


def derive_key(password: str, salt: bytes) -> bytes:
    """Dérive une clé Fernet à partir du mot de passe et d'un sel."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key


class FolderLockerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Verrouillage de dossier (AES)")
        self.root.geometry("680x560")
        self.root.configure(bg="#2b2b2b")

        self.folder_path = None
        self.create_widgets()

    def create_widgets(self):
        Label(self.root, text="Verrouillage de dossier AES", font=("Helvetica", 18, "bold"),
              bg="#2b2b2b", fg="white").pack(pady=(15, 5))

        Label(self.root, text="Chiffrement fort des fichiers du dossier", font=("Helvetica", 11),
              bg="#2b2b2b", fg="#aaaaaa").pack(pady=(0, 12))

        # Sélection dossier
        btn_frame = Frame(self.root, bg="#2b2b2b")
        btn_frame.pack(fill="x", padx=40, pady=5)

        Button(btn_frame, text="Choisir un dossier", command=self.select_folder,
               bg="#1f6aa5", fg="white", relief="flat", padx=12, pady=6).pack(side="left", expand=True)

        self.lbl_folder = Label(self.root, text="Aucun dossier sélectionné", bg="#2b2b2b", fg="#cccccc", wraplength=600)
        self.lbl_folder.pack(pady=4)

        # Mot de passe
        Label(self.root, text="Mot de passe :", bg="#2b2b2b", fg="white").pack(pady=(10, 2))
        self.entry_pass = Entry(self.root, show="•", width=40, font=("Helvetica", 12))
        self.entry_pass.pack(pady=2)

        Label(self.root, text="Confirmer le mot de passe (pour verrouiller) :", bg="#2b2b2b", fg="white").pack(pady=(6, 2))
        self.entry_pass2 = Entry(self.root, show="•", width=40, font=("Helvetica", 12))
        self.entry_pass2.pack(pady=2)

        # Boutons action
        action_frame = Frame(self.root, bg="#2b2b2b")
        action_frame.pack(fill="x", padx=40, pady=12)

        Button(action_frame, text="Verrouiller le dossier", command=self.start_lock,
               bg="#c0392b", fg="white", relief="flat", padx=10, pady=8).pack(side="left", expand=True, padx=(0, 5))
        Button(action_frame, text="Déverrouiller le dossier", command=self.start_unlock,
               bg="#27ae60", fg="white", relief="flat", padx=10, pady=8).pack(side="left", expand=True)

        # Progression
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=40, pady=6)

        self.lbl_status = Label(self.root, text="", bg="#2b2b2b", fg="#aaaaaa")
        self.lbl_status.pack()

        # Log
        log_frame = Frame(self.root, bg="#2b2b2b")
        log_frame.pack(fill="both", expand=True, padx=40, pady=8)

        self.log_box = Text(log_frame, height=10, bg="#1e1e1e", fg="#dddddd", font=("Menlo", 11),
                            relief="flat", insertbackground="white")
        scrollbar = Scrollbar(log_frame, command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scrollbar.set)
        self.log_box.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.log("Prêt. Choisissez un dossier et un mot de passe.")

    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.root.update_idletasks()

    def select_folder(self):
        path = filedialog.askdirectory(title="Choisir le dossier à verrouiller / déverrouiller")
        if path:
            self.folder_path = Path(path)
            self.lbl_folder.config(text=str(self.folder_path))
            self.log(f"Dossier sélectionné : {self.folder_path.name}")

    def get_password(self, confirm=False):
        pwd = self.entry_pass.get()
        if not pwd:
            messagebox.showwarning("Mot de passe", "Veuillez entrer un mot de passe.")
            return None
        if confirm:
            pwd2 = self.entry_pass2.get()
            if pwd != pwd2:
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
        threading.Thread(target=self.lock_folder, args=(pwd,), daemon=True).start()

    def start_unlock(self):
        if not self.folder_path:
            messagebox.showwarning("Dossier", "Choisissez d'abord un dossier.")
            return
        pwd = self.get_password(confirm=False)
        if not pwd:
            return
        threading.Thread(target=self.unlock_folder, args=(pwd,), daemon=True).start()

    def lock_folder(self, password: str):
        folder = self.folder_path
        salt_path = folder / SALT_FILE

        # Générer ou réutiliser le sel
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

        files = [p for p in folder.rglob("*") if p.is_file() and p.name != SALT_FILE and not p.name.endswith(ENCRYPTED_EXT)]
        if not files:
            self.log("Aucun fichier à chiffrer.")
            return

        total = len(files)
        self.progress["value"] = 0
        self.log(f"Verrouillage de {total} fichier(s)...")

        success = 0
        for i, file_path in enumerate(files):
            try:
                data = file_path.read_bytes()
                encrypted = fernet.encrypt(data)
                locked_path = file_path.with_suffix(file_path.suffix + ENCRYPTED_EXT)
                locked_path.write_bytes(encrypted)
                file_path.unlink()  # supprimer l'original
                success += 1
                self.log(f"✓ {file_path.name}")
            except Exception as e:
                self.log(f"✗ {file_path.name} : {e}")

            self.progress["value"] = ((i + 1) / total) * 100
            self.lbl_status.config(text=f"{i+1}/{total}")

        self.lbl_status.config(text="Terminé")
        self.log(f"Verrouillage terminé : {success}/{total} fichiers chiffrés.")
        messagebox.showinfo("Terminé", f"{success} fichier(s) verrouillé(s).")

    def unlock_folder(self, password: str):
        folder = self.folder_path
        salt_path = folder / SALT_FILE

        if not salt_path.exists():
            self.log("Aucun sel trouvé. Ce dossier n'a peut-être pas été verrouillé avec cette application.")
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
                original_path = locked_path.with_suffix("")  # retire .locked
                # Si le suffixe était .locked ajouté, on retire proprement
                if original_path.suffix == ".locked":
                    original_path = original_path.with_suffix("")
                original_path.write_bytes(data)
                locked_path.unlink()
                success += 1
                self.log(f"✓ {original_path.name}")
            except Exception as e:
                self.log(f"✗ {locked_path.name} : mot de passe incorrect ou fichier corrompu ({e})")

            self.progress["value"] = ((i + 1) / total) * 100
            self.lbl_status.config(text=f"{i+1}/{total}")

        self.lbl_status.config(text="Terminé")
        self.log(f"Déverrouillage terminé : {success}/{total} fichiers restaurés.")
        if success == total:
            messagebox.showinfo("Terminé", "Dossier déverrouillé avec succès.")
        else:
            messagebox.showwarning("Partiel", f"{success}/{total} fichiers déverrouillés. Vérifiez le mot de passe.")


def main():
    root = Tk()
    app = FolderLockerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
