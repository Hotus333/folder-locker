# Verrouillage de dossier AES (Mac)

Application desktop simple pour chiffrer / déchiffrer tous les fichiers d'un dossier avec un mot de passe (chiffrement fort AES via Fernet).

## Installation sur Mac

```bash
# Cloner ou mettre à jour
git clone https://github.com/Hotus333/folder-locker.git
cd folder-locker

# Installer la dépendance
pip3 install -r requirements-locker.txt

# Lancer
python3 folder_locker.py
```

## Utilisation

1. Cliquez sur **Choisir un dossier**
2. Entrez un mot de passe (et confirmez-le pour verrouiller)
3. Cliquez sur **Verrouiller le dossier** → les fichiers sont chiffrés et les originaux supprimés
4. Pour déverrouiller : choisissez le même dossier, entrez le mot de passe, cliquez sur **Déverrouiller**

Les fichiers chiffrés ont l'extension `.locked`. Un fichier caché `.folder_lock_salt` stocke le sel nécessaire.

## Important

- Conservez bien votre mot de passe. Sans lui, les fichiers sont irrécupérables.
- Testez d'abord sur un dossier de copie.
- Le chiffrement est fort (AES-128 via Fernet + PBKDF2).
