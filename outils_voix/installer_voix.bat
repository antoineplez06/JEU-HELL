@echo off
title Nuit en ville - installation des voix hors ligne
cd /d "%~dp0"
set "HF_HOME=%~dp0modeles"
set "HF_HUB_DISABLE_TELEMETRY=1"

echo.
echo  ===  Voix des persos hors ligne (Qwen3-TTS, sur ta carte graphique)  ===
echo.
echo  Tout s'installe dans ce dossier (outils_voix) : rien ailleurs sur le PC.
echo  Telechargements : PyTorch ~2,5 Go + modeles de voix (une partie est retiree a la fin).
echo  Ensuite les 60 voix sont inventees puis les repliques connues sont dites a l'avance
echo  (compte 1 h a 1 h 30 la premiere fois, le PC peut chauffer : c'est normal).
echo  Si tu fermes la fenetre avant la fin : relance ce fichier, il reprend ou il en etait.
echo.

rem ---- 1. Python 3.12 ----
set "PY="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%ProgramFiles%\Python312\python.exe" set "PY=%ProgramFiles%\Python312\python.exe"
if not defined PY for /f "delims=" %%i in ('py -3.12 -c "import sys;print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY (
    echo  Python 3.12 introuvable. Lance d'abord "Lancer le jeu.bat" une fois, il l'installe.
    goto :fin
)

rem ---- 2. Environnement a part (venv) ----
if not exist "venv\Scripts\python.exe" (
    echo  Creation de l'environnement des voix...
    "%PY%" -m venv venv
    if errorlevel 1 goto :rate
)
set "VPY=%~dp0venv\Scripts\python.exe"
"%VPY%" -m pip install --upgrade pip >nul

rem ---- 3. PyTorch avec CUDA (carte graphique NVIDIA) ----
"%VPY%" -c "import torch,sys;sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>&1
if not errorlevel 1 goto :qwen
echo.
echo  Installation de PyTorch (CUDA)...
"%VPY%" -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu126
if errorlevel 1 goto :rate

:qwen
rem ---- 4. Qwen3-TTS ----
"%VPY%" -c "import qwen_tts" >nul 2>&1
if not errorlevel 1 goto :xtts
echo.
echo  Installation de Qwen3-TTS...
"%VPY%" -m pip install qwen-tts==0.1.1 soundfile
if errorlevel 1 goto :rate

:xtts
rem ---- 4b. XTTS v2 (Coqui) : le moteur rapide qui dit les repliques en direct ----
rem      Licence du modele : Coqui Public Model License, usage NON commercial (acceptee par Enzo le 14/12/2026)
set "COQUI_TOS_AGREED=1"
set "TTS_HOME=%~dp0modeles"
"%VPY%" -c "import TTS.api" >nul 2>&1
if not errorlevel 1 goto :verif
echo.
echo  Installation du moteur de voix rapide (XTTS v2)...
"%VPY%" -m pip install coqui-tts==0.28.0 six
if errorlevel 1 goto :rate

:verif
"%VPY%" -c "import torch;print(' Carte graphique :', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'AUCUNE (CUDA indisponible)')"
"%VPY%" -c "import torch,sys;sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>&1
if errorlevel 1 (
    echo  PyTorch ne voit pas la carte graphique. Mets a jour le pilote NVIDIA puis relance ce fichier.
    goto :fin
)

rem ---- 5. Liste des repliques connues (avec le Python du jeu) ----
"%PY%" lister_repliques.py

rem ---- 6. Inventer les voix et preparer les repliques ----
echo.
echo  Invention des voix et preparation des repliques...
"%VPY%" serveur_voix.py --preparer
if errorlevel 1 goto :rate
echo.
echo  C'est pret ! Lance le jeu normalement : il demarre les voix tout seul.
goto :fin

:rate
echo.
echo  Quelque chose a rate. Copie le message au-dessus et envoie-le a Claude.

:fin
echo.
pause
