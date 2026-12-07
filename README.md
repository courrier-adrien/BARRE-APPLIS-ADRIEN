# BARRE APPLIS ADRIEN

Une barre avec **vos fenêtres ouvertes**, qui range chaque fenêtre dans **une moitié d'écran d'un seul clic**.

![Icône](ICONES/barre_applis.png)

Pour Windows 10 et 11. Gratuit, sans installation, sans publicité.

## Télécharger

👉 **[Dernière version](https://github.com/courrier-adrien/BARRE-APPLIS-ADRIEN/releases/latest)** : fichier `BARRE.APPLIS.ADRIEN.x.x.zip`.

1. Décompressez le zip où vous voulez (par exemple dans `Documents`).
2. Ouvrez le dossier **BARRE APPLIS ADRIEN** et lancez **BARRE APPLIS ADRIEN.exe**.
3. La barre apparaît en haut de l'écran. Windows lui réserve sa place : les fenêtres agrandies s'arrêtent juste à côté.

Au premier lancement, Windows peut afficher « Windows a protégé votre ordinateur » (le programme n'est pas signé) : cliquez sur **Informations complémentaires**, puis **Exécuter quand même**.

## Mode d'emploi

Chaque fenêtre ouverte a son bouton dans la barre.

| Geste sur le bouton d'une fenêtre | Effet |
|---|---|
| **Clic gauche** | la fenêtre prend la **moitié gauche** de l'écran |
| **Clic droit** | la fenêtre prend la **moitié droite** de l'écran |
| **Molette tournée vers soi** | la fenêtre s'affiche au premier plan |
| **Molette tournée vers l'extérieur** | la fenêtre est réduite |
| **Appuyer et glisser** | change l'ordre des boutons (gardé d'une fois à l'autre) |

Deux mini-boutons aux extrémités :

- **W** : fait apparaître la barre des tâches de Windows quand elle est masquée automatiquement (sans ouvrir le menu Démarrer).
- **✕** : ferme la barre. Windows rend alors la place qu'elle occupait.

### Placer la barre en haut, en bas, à gauche ou à droite

Clic droit sur la **partie vide** de la barre, ou sur **W** ou **✕** → **Placer la barre** → choisissez le côté. Le choix est gardé.

En haut ou en bas, les boutons sont côte à côte ; à gauche ou à droite, ils sont les uns sous les autres.

### Lancer la barre avec Windows

1. Appuyez sur **Windows + R**, tapez `shell:startup` puis **Entrée** : le dossier Démarrage s'ouvre.
2. Dans un autre dossier, faites un clic droit sur **BARRE APPLIS ADRIEN.exe** → **Envoyer vers** → **Bureau (créer un raccourci)**.
3. Déplacez ce raccourci du bureau vers le dossier Démarrage.

### Bon à savoir

- Une seule barre peut tourner à la fois : la relancer ne fait rien si elle est déjà ouverte.
- Une fenêtre qui a une largeur minimale plus grande que la moitié de l'écran déborde : elle est alors calée contre le bord.
- Les réglages (côté de l'écran, ordre des boutons) sont dans `%LOCALAPPDATA%\BARRE APPLIS ADRIEN`.
- Le numéro de version est dans **À propos…** (clic droit sur la partie vide, W ou ✕).

## Désinstaller

Fermez la barre (✕), puis supprimez le dossier **BARRE APPLIS ADRIEN** et, si vous voulez, le dossier `%LOCALAPPDATA%\BARRE APPLIS ADRIEN`. Rien d'autre n'est installé.

## Licence

Copyright Stéphane Grannec-Besson. [PolyForm Noncommercial 1.0.0](LICENSE) : code ouvert, modifiable et partageable, **usage commercial interdit**.

Le programme utilise Qt for Python (PySide6), sous licence LGPL v3 ; ses bibliothèques sont fournies à part dans le dossier `_internal`.

## Construire depuis le code

Python 3.13, puis :

```
cd BUILD_DIFFUSION
python -m venv venv_build
venv_build\Scripts\pip install PySide6-Essentials pyinstaller
build.bat
```
