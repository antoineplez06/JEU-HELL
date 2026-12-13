@echo off
title Nuit en ville - lanceur
cd /d "%~dp0"

rem ---- 1. Trouver Python (3.12 de preference) ----
set "PY="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%ProgramFiles%\Python312\python.exe" set "PY=%ProgramFiles%\Python312\python.exe"
if not defined PY for /f "delims=" %%i in ('py -3.12 -c "import sys;print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY for /f "delims=" %%i in ('py -3.13 -c "import sys;print(sys.executable)" 2^>nul') do set "PY=%%i"
if defined PY goto :check_ursina

echo.
echo  Python 3.12 n'est pas installe sur ce PC, et le jeu en a besoin.
echo.
where winget >nul 2>&1
if errorlevel 1 goto :no_winget
choice /c ON /m " Installer Python 3.12 maintenant ? O = oui, N = non"
if errorlevel 2 goto :end_pause
echo.
echo  Installation de Python 3.12...
winget install -e --id Python.Python.3.12 --scope user --source winget
if not exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" goto :install_failed
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"

rem ---- 2. Verifier Ursina (le moteur du jeu) et numpy (la physique) ----
:check_ursina
"%PY%" -c "import ursina, numpy" >nul 2>&1
if not errorlevel 1 goto :launch
echo.
echo  Installation d'Ursina et numpy - une seule fois...
"%PY%" -m pip install ursina numpy
"%PY%" -c "import ursina, numpy" >nul 2>&1
if errorlevel 1 goto :ursina_failed

rem ---- 3. Voix des personnages : module edge-tts, facultatif ----
:launch
"%PY%" -c "import edge_tts" >nul 2>&1
if not errorlevel 1 goto :go
echo.
echo  Installation des voix des personnages - une seule fois...
"%PY%" -m pip install edge-tts
:go
"%PY%" -c "import numba" >nul 2>&1
if not errorlevel 1 goto :go2
echo.
echo  Installation de l'accelerateur de physique (numba) - une seule fois...
"%PY%" -m pip install numba
:go2
echo.
echo  Lancement du jeu...
"%PY%" nuit_en_ville.py
if errorlevel 1 goto :crash
exit /b 0

:crash
echo.
echo  Le jeu a plante. Copie le message d'erreur au-dessus et envoie-le a Claude.
goto :end_pause

:ursina_failed
echo.
echo  Ursina ou numpy n'a pas pu s'installer. Copie le message au-dessus et envoie-le a Claude.
goto :end_pause

:install_failed
echo.
echo  L'installation de Python n'a pas abouti.
goto :manual

:no_winget
echo  Impossible d'installer Python automatiquement sur ce PC.

:manual
echo  Installe Python 3.12 a la main : https://www.python.org/downloads/
echo  Pendant l'installation, coche "Add python.exe to PATH", puis relance ce fichier.

:end_pause
echo.
pause
exit /b 1
