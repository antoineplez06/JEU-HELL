# -*- coding: utf-8 -*-
"""
CACHE DES MODÈLES (V18) : les persos sont construits une fois, puis gardés sur le disque (dossier cache_modeles).
Au lancement suivant, on relit le modèle au lieu de le reconstruire morceau par morceau : le chargement du jeu
passe de plusieurs secondes de construction à quelques dixièmes.
- Une entrée par apparence (clé = l'apparence complète du perso) ; format compact sans perte visible (positions
  exactes, normales sur 16 bits, couleurs sur 8 bits, compressé) : ~300 Ko par perso.
- Si le code qui dessine les persos change (persos.py, details.py, cheveux.py, formes.py), l'ancien cache est
  effacé tout seul et reconstruit.
- Seuls les persos créés pendant le chargement sont gardés (ceux qui apparaissent en cours de partie sont tirés
  au hasard : les garder ferait grossir le dossier pour rien). L'écriture se fait en arrière-plan.
- Le dossier peut être supprimé à tout moment sans risque.
"""
import hashlib
import json
import os
import shutil
import queue
import struct
import threading
import zlib

import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, 'cache_modeles')
SOURCES = ('persos.py', 'details.py', 'cheveux.py', 'formes.py', 'visage.py')
MAGIE = b'NEV3'
OCTETS = 12 + 6 + 4 + 1 + 8             # par sommet : position, normale, couleur, os, os du visage (V30)
MAX_FICHIERS = 300                      # garde-fou : au-delà, les plus anciens partent
ETAT = dict(version=None, dossier=None, lus=0, ecrits=0, actif=True, nettoye=False, ecriture=True)
_FILE = queue.Queue()
_FIL = []
if '--test' in __import__('sys').argv:            # tests : pas de cache, sauf dossier donné exprès (NEV_CACHE)
    RACINE = os.environ.get('NEV_CACHE') or RACINE
    ETAT['actif'] = bool(os.environ.get('NEV_CACHE'))


def _version():
    if ETAT['version'] is None:
        h = hashlib.sha1()
        for f in SOURCES:
            try:
                h.update(open(os.path.join(ICI, f), 'rb').read())
            except Exception:
                h.update(f.encode())
        ETAT['version'] = h.hexdigest()[:12]
        ETAT['dossier'] = os.path.join(RACINE, ETAT['version'])
    return ETAT['version']


def _nettoyer():
    """une seule fois : on efface les caches des anciennes versions du code (seulement dans cache_modeles)."""
    if ETAT['nettoye']:
        return
    ETAT['nettoye'] = True
    v = _version()
    try:
        for f in os.listdir(os.path.join(RACINE, v)):
            if f.endswith('.tmp'):                # écritures coupées par la fermeture du jeu
                os.remove(os.path.join(RACINE, v, f))
    except Exception:
        pass
    try:
        for d in os.listdir(RACINE):
            p = os.path.join(RACINE, d)
            if d != v and os.path.isdir(p) and len(d) == 12:
                shutil.rmtree(p, ignore_errors=True)
    except Exception:
        pass


def _canon(o):
    if isinstance(o, dict):
        return {str(k): _canon(v) for k, v in sorted(o.items(), key=lambda kv: str(kv[0]))}
    if isinstance(o, (set, frozenset)):
        return sorted(str(x) for x in o)
    if isinstance(o, (list, tuple)):
        return [_canon(x) for x in o]
    if isinstance(o, float):
        return round(o, 6)
    if isinstance(o, (int, str, bool)) or o is None:
        return o
    return str(o)


def cle(L):
    return hashlib.sha1(json.dumps(_canon(L), sort_keys=True).encode('utf-8')).hexdigest()[:24]


def _compacter(data):
    """data : (n, 11) float32 = position (3), normale (3), couleur (4), os (1)."""
    pos = data[:, 0:3].astype(np.float32)
    nrm = np.round(np.clip(data[:, 3:6], -1, 1) * 32767).astype(np.int16)
    col = np.round(np.clip(data[:, 6:10], 0, 1) * 255).astype(np.uint8)
    os_ = np.round(data[:, 10]).astype(np.uint8)
    fpk = np.round(data[:, 11:13]).astype(np.uint32)                  # V30 : indices et poids du visage (exacts)
    return pos.tobytes() + nrm.tobytes() + col.tobytes() + os_.tobytes() + fpk.tobytes()


def _decompacter(b, n):
    o = 0
    pos = np.frombuffer(b, np.float32, n * 3, o).reshape(n, 3)
    o += n * 12
    nrm = np.frombuffer(b, np.int16, n * 3, o).reshape(n, 3)
    o += n * 6
    col = np.frombuffer(b, np.uint8, n * 4, o).reshape(n, 4)
    o += n * 4
    os_ = np.frombuffer(b, np.uint8, n, o)
    o += n
    fpk = np.frombuffer(b, np.uint32, n * 2, o).reshape(n, 2)
    data = np.empty((n, 13), np.float32)
    data[:, 0:3] = pos
    data[:, 3:6] = nrm.astype(np.float32) / 32767.0
    data[:, 6:10] = col.astype(np.float32) / 255.0
    data[:, 10] = os_
    data[:, 11:13] = fpk
    return data


def charger(k):
    """renvoie la liste des tableaux de sommets (un par modèle) ou None."""
    if not ETAT['actif']:
        return None
    _version()
    p = os.path.join(ETAT['dossier'], k + '.bin')
    try:
        with open(p, 'rb') as f:
            b = f.read()
    except Exception:
        return None
    try:
        if b[:4] != MAGIE:
            return None
        nb = struct.unpack('<I', b[4:8])[0]
        ns = struct.unpack('<%dI' % nb, b[8:8 + 4 * nb])
        z = zlib.decompress(b[8 + 4 * nb:])
        out, o = [], 0
        for n in ns:
            taille = n * OCTETS
            out.append(_decompacter(z[o:o + taille], n))
            o += taille
        ETAT['lus'] += 1
        return out
    except Exception:
        try:
            os.remove(p)                          # entrée abîmée : on la reconstruira
        except Exception:
            pass
        return None


def fin_chargement():
    """appelé quand le jeu a fini de charger : on ne garde plus les nouveaux persos."""
    ETAT['ecriture'] = False


def sauver(k, tableaux):
    if not (ETAT['actif'] and ETAT['ecriture']):
        return
    _version()
    _FILE.put((k, tableaux))
    if not _FIL:
        t = threading.Thread(target=_ecrivain, name='cache_modeles', daemon=True)
        _FIL.append(t)
        t.start()


def attendre(delai=30.0):
    """pour les tests : attend que tout soit écrit."""
    import time
    fin = time.time() + delai
    while _FILE.unfinished_tasks and time.time() < fin:
        time.sleep(.02)


def _ecrivain():
    _nettoyer()
    while True:
        k, tableaux = _FILE.get()
        try:
            if ETAT['actif']:
                _ecrire(k, tableaux)
        finally:
            _FILE.task_done()


def _ecrire(k, tableaux):
    try:
        os.makedirs(ETAT['dossier'], exist_ok=True)
        corps = zlib.compress(b''.join(_compacter(t) for t in tableaux), 2)
        tete = MAGIE + struct.pack('<I', len(tableaux)) + struct.pack('<%dI' % len(tableaux), *[len(t) for t in tableaux])
        p = os.path.join(ETAT['dossier'], k + '.bin')
        with open(p + '.tmp', 'wb') as f:
            f.write(tete + corps)
        os.replace(p + '.tmp', p)
        ETAT['ecrits'] += 1
        if ETAT['ecrits'] % 50 == 0:
            _limiter()
    except Exception as e:
        if ETAT['ecrits'] == 0:
            print('cache des modèles indisponible :', e)
        ETAT['actif'] = False


def _limiter():
    try:
        d = ETAT['dossier']
        fs = [os.path.join(d, f) for f in os.listdir(d) if f.endswith('.bin')]
        if len(fs) > MAX_FICHIERS:
            fs.sort(key=os.path.getmtime)
            for f in fs[:len(fs) - MAX_FICHIERS]:
                os.remove(f)
    except Exception:
        pass
