# -*- coding: utf-8 -*-
r"""Zip « BARRE APPLIS ADRIEN <version>.zip » du dossier dist\BARRE APPLIS ADRIEN."""
import os
import re
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(ICI, "..", "barre_applis.py"), encoding="utf-8").read()
version = re.search(r'^VERSION = "([^"]+)"', src, re.M).group(1)
dossier = os.path.join(ICI, "dist", "BARRE APPLIS ADRIEN")
nom = os.path.join(ICI, f"BARRE APPLIS ADRIEN {version}.zip")
with zipfile.ZipFile(nom, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for racine, _, fichiers in os.walk(dossier):
        for f in fichiers:
            chemin = os.path.join(racine, f)
            z.write(chemin, os.path.join("BARRE APPLIS ADRIEN", os.path.relpath(chemin, dossier)))
print(f"{os.path.basename(nom)} : {os.path.getsize(nom) / 1024 / 1024:.1f} Mo")
