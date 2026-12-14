@echo off
title Nuit en ville - fabrication du .exe
cd /d "%~dp0"

echo.
echo  ===  Fabrication de "Nuit en ville.exe"  ===
echo.
echo  Le resultat va dans dist\Nuit en ville : ce dossier se partage tel quel
echo  (zippe-le), tes potes n'ont rien a installer.
echo.

set "PY="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%ProgramFiles%\Python312\python.exe" set "PY=%ProgramFiles%\Python312\python.exe"
if not defined PY for /f "delims=" %%i in ('py -3.12 -c "import sys;print(sys.executable)" 2^>nul') do set "PY=%%i"
if not defined PY (
    echo  Python 3.12 introuvable. Lance d'abord "Lancer le jeu.bat" une fois.
    goto :fin
)

"%PY%" -c "import PyInstaller" >nul 2>&1
if not errorlevel 1 goto :build
echo  Installation de PyInstaller - une seule fois...
"%PY%" -m pip install pyinstaller
if errorlevel 1 goto :rate

:build
echo.
echo  Fabrication en cours (quelques minutes)...
"%PY%" -m PyInstaller --noconfirm --clean nuit_en_ville.spec > construire_exe.log 2>&1
if errorlevel 1 goto :rate
if not exist "dist\Nuit en ville\Nuit en ville.exe" goto :rate
echo.
echo  C'est pret : dist\Nuit en ville\Nuit en ville.exe
echo  (les voix hors ligne marchent aussi depuis le .exe sur ce PC ;
echo   chez tes potes, ce sont les voix Microsoft, avec internet)
goto :fin

:rate
echo.
echo  La fabrication a rate. Le detail est dans construire_exe.log : envoie-le a Claude.

:fin
echo.
pause
