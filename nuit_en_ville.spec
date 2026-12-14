# -*- mode: python ; coding: utf-8 -*-
# V26 : recette PyInstaller du .exe (lancée par construire_exe.bat). Résultat : dist/Nuit en ville/Nuit en ville.exe
# Tout le dossier dist/Nuit en ville se partage tel quel (zip) : rien à installer pour tes potes.
import glob
import os

from PyInstaller.utils.hooks import collect_all

ICI = os.path.abspath(SPECPATH)
EXCLUS_PY = ('ancien_', 'test_', 'nuit_en_ville')
modules = [os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(ICI, '*.py'))
           if not os.path.basename(p).startswith(EXCLUS_PY)]

datas, binaries, caches = [], [], list(modules)
for paquet in ('ursina', 'panda3d', 'direct', 'panda3d_gltf', 'simplepbr', 'edge_tts', 'numba', 'llvmlite'):
    try:
        d, b, h = collect_all(paquet)
        datas += d
        binaries += b
        caches += h
    except Exception as e:
        print('(paquet %s absent : %s)' % (paquet, e))

# les fichiers du jeu (sons, polices, musique d'exemple, mode d'emploi)
for dossier in ('sons', 'polices'):
    datas.append((os.path.join(ICI, dossier), dossier))
for f in ('musique/LISEZ-MOI.txt',):
    if os.path.exists(os.path.join(ICI, f)):
        datas.append((os.path.join(ICI, f), os.path.dirname(f)))
datas.append((os.path.join(ICI, 'README.md'), '.'))

a = Analysis(
    [os.path.join(ICI, 'nuit_en_ville.py')],
    pathex=[ICI],
    binaries=binaries,
    datas=datas,
    hiddenimports=caches,
    excludes=['tkinter', 'matplotlib', 'torch', 'torchaudio', 'qwen_tts', 'transformers', 'PyQt5', 'PyQt6', 'PySide2',
              'PySide6', 'IPython', 'jupyter', 'notebook', 'pytest', 'scipy', 'pandas', 'cv2', 'imageio',
              'imageio_ffmpeg', 'lxml', 'pip', 'setuptools', 'pkg_resources'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Nuit en ville',
    console=False,
    icon=None,
    contents_directory='.',     # tout à côté du .exe : sons, sauvegardes et réglages au même endroit
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name='Nuit en ville',
)
