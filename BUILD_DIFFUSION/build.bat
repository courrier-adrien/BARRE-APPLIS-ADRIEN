@echo off
rem Construit BARRE APPLIS ADRIEN (dossier dist\BARRE APPLIS ADRIEN) puis le zip.
rem Penser a changer VERSION dans barre_applis.py et dans version_info.txt.
cd /d "%~dp0"
venv_build\Scripts\pyinstaller.exe --noconfirm --clean --windowed --onedir ^
  --name "BARRE APPLIS ADRIEN" --icon "..\ICONES\barre_applis.ico" ^
  --add-data "..\ICONES\barre_applis.ico;ICONES" --version-file version_info.txt ^
  --exclude-module tkinter --exclude-module unittest ^
  "..\barre_applis.py" || exit /b 1
rem Inutile pour une barre en Qt Widgets : OpenGL logiciel, reseau, TLS, traductions
set I=dist\BARRE APPLIS ADRIEN\_internal
del /q "%I%\PySide6\opengl32sw.dll" "%I%\PySide6\Qt6Network.dll" "%I%\libcrypto-3-x64.dll" "%I%\libssl-3-x64.dll" 2>nul
rmdir /s /q "%I%\PySide6\plugins\tls" "%I%\PySide6\plugins\networkinformation" "%I%\PySide6\translations" 2>nul
rem Essai de demarrage hors ecran (3 s) : l'exe doit se fermer tout seul sans erreur
set BARRE_APPLIS_ESSAI=1
set QT_QPA_PLATFORM=offscreen
"dist\BARRE APPLIS ADRIEN\BARRE APPLIS ADRIEN.exe"
if errorlevel 1 (echo ERREUR : l'exe ne demarre pas & exit /b 1)
set BARRE_APPLIS_ESSAI=
set QT_QPA_PLATFORM=
echo Essai de demarrage : OK
copy /y "..\LICENSE" "dist\BARRE APPLIS ADRIEN\LICENSE.txt" >nul
copy /y "..\LISEZMOI.txt" "dist\BARRE APPLIS ADRIEN\LISEZMOI.txt" >nul
venv_build\Scripts\python.exe creer_zip.py
