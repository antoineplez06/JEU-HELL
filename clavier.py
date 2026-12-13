# -*- coding: utf-8 -*-
"""
CLAVIER : le jeu suit la disposition de TON clavier (AZERTY, QWERTY, QWERTZ...).

Ursina lit les touches par leur POSITION sur un clavier américain (Z d'un AZERTY = « w »).
Au lancement, on demande à Panda3D la vraie lettre de chaque touche et on traduit : appuyer sur Z envoie bien « z ».
Seules les lettres sont traduites (les chiffres restent par position : la touche 1/& donne « 1 »).
Si Panda3D ne sait pas (rare), sous Windows on regarde la langue du clavier (français = AZERTY).
"""
import sys

AZERTY = {'q': 'a', 'a': 'q', 'w': 'z', 'z': 'w', ';': 'm', 'm': ','}
ETAT = dict(traduites={}, source='aucune')


def _lettre(n):
    return len(n) == 1 and (n.isalpha() or n in ',;')


def _depuis_panda(base):
    km = base.win.get_keyboard_map()
    out = {}
    for i in range(km.get_num_buttons()):
        raw = km.get_raw_button(i).get_name()
        vb = km.get_mapped_button(i).get_name()
        if raw.startswith('raw-'):
            raw = raw[4:]
        if raw != vb and _lettre(raw) and _lettre(vb):
            out[raw] = vb
    return out


def _depuis_windows():
    if sys.platform != 'win32':
        return {}
    import ctypes
    lang = ctypes.windll.user32.GetKeyboardLayout(0) & 0xFFFF
    if lang in (0x040C, 0x080C, 0x140C, 0x180C):          # français (France, Belgique, Luxembourg, Monaco)
        return dict(AZERTY)
    return {}


def installer(base):
    from ursina import input_handler
    tr = {}
    try:
        tr = _depuis_panda(base)
        if tr:
            ETAT['source'] = 'panda3d'
    except Exception:
        tr = {}
    if not tr:
        try:
            tr = _depuis_windows()
            if tr:
                ETAT['source'] = 'windows'
        except Exception:
            tr = {}
    for raw, vb in tr.items():
        input_handler.rebinds[raw] = (vb,)
        input_handler.rebinds[raw + ' up'] = (vb + ' up',)
        input_handler.rebinds[raw + ' hold'] = (vb + ' hold',)
    ETAT['traduites'] = tr
    if tr:
        print('Clavier : disposition locale détectée (%s), %d touches traduites (ex. %s)' % (
            ETAT['source'], len(tr), ', '.join('%s->%s' % kv for kv in list(tr.items())[:4])))
    return tr
