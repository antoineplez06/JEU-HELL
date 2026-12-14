# -*- coding: utf-8 -*-
"""
SON - musique de la boite, ambiances et bruitages.

- Musique : les morceaux du dossier « musique » (tes propres MP3/OGG/WAV/FLAC) passent en priorite ;
  s'il est vide, ce sont les morceaux pop originaux du jeu (sons/musique). Chaque morceau existe en
  deux versions jouees ensemble : normale (dans la boite) et etouffee (depuis la rue, a travers les murs).
  Pour tes MP3, la version etouffee est fabriquee une fois (en arriere-plan) dans musique_cache/.
- Bruitages : sons courts, places en 3D autour de la camera (gauche/droite) avec un volume qui baisse
  avec la distance.
- Boucles : moteurs, roues, sirene, pipi... a rafraichir a chaque image tant qu'elles doivent jouer.

Tout est fait pour couter presque rien : pas d'allocation par image, mise a jour des boucles a 30 Hz.
"""
import os
import json
import math
import random
import threading
import builtins

G = None
ICI = os.path.dirname(os.path.abspath(__file__))
D_BRUITS = os.path.join(ICI, 'sons', 'bruits')
D_MUSIQUE = os.path.join(ICI, 'sons', 'musique')
D_TECHNO = os.path.join(ICI, 'sons', 'musique_techno')
D_PERSO = os.path.join(ICI, 'musique')
D_CACHE = os.path.join(ICI, 'musique_cache')
EXTS = ('.mp3', '.ogg', '.wav', '.flac', '.m4a', '.opus')

ETAT = dict(ok=False, t=0.0, acc=0.0, lis=None, mgr=None, mm=None)
POOL = {}            # nom -> [AudioSound, ...]
VARIANTES = {}       # 'pas_rue' -> ['pas_rue_1', ...]
BOUCLES = {}         # cle -> dict(snd, nom, vol, cible, rate, pos, vu)
AMB = {}
MUS = dict(liste=[], i=-1, son=None, et=None, titre='', v_in=0.0, v_out=0.0, attente=0.0, annonce=None,
           pret_et={}, bpm=120.0, t0=0.0)
_RNG = random.Random(4)
NB_POOL = 4


def _vol(cle, d=1.0):
    try:
        return float(G.CFG.get(cle, d))
    except Exception:
        return d


# ------------------------------------------------------------------ initialisation
def init(g):
    global G
    G = g
    if getattr(g, 'TEST_MODE', False) and not os.environ.get('JEU_SON_TEST'):
        return
    try:
        base = builtins.base
        mgr = base.sfxManagerList[0]
        mm = base.musicManager
        if not mgr.is_valid():
            print('son : pas de carte son utilisable')
            return
        mgr.audio_3d_set_drop_off_factor(0.0)
        mgr.audio_3d_set_distance_factor(1.0)
        mgr.audio_3d_set_doppler_factor(0.0)
        mgr.audio_3d_set_listener_attributes(0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1)
        mgr.set_concurrent_sound_limit(40)
        mm.set_concurrent_sound_limit(4)        # par defaut Panda n'autorise qu'UNE musique a la fois
        ETAT.update(mgr=mgr, mm=mm, ok=True)
    except Exception as e:
        print('son indisponible :', e)
        return
    if os.path.isdir(D_BRUITS):
        for f in sorted(os.listdir(D_BRUITS)):
            if not f.endswith('.ogg'):
                continue
            nom = f[:-4]
            if nom.startswith(('ambiance_', 'boucle_', 'sirene')):
                continue
            racine = nom.rstrip('0123456789').rstrip('_')
            if racine != nom:
                VARIANTES.setdefault(racine, []).append(nom)
    # ambiances (stereo, non placees)
    for k in ('ambiance_ville', 'ambiance_foule', 'ambiance_file'):
        s = _charger(k, positional=False)
        if s is not None:
            s.set_loop(True)
            s.set_volume(0.0)
            s.play()
            AMB[k] = [s, 0.0]
    _preparer_musique()


def _chemin(nom):
    return os.path.join(D_BRUITS, nom + '.ogg')


def _charger(nom, positional=True):
    from panda3d.core import Filename
    p = _chemin(nom)
    if not os.path.exists(p):
        return None
    try:
        return ETAT['mgr'].get_sound(Filename.from_os_specific(p), positional)
    except Exception:
        return None


def _instance(nom):
    lst = POOL.get(nom)
    if lst is None:
        lst = POOL[nom] = []
    for s in lst:
        if s.status() != 2:          # 2 = en train de jouer
            return s
    if len(lst) < NB_POOL:
        s = _charger(nom)
        if s is not None:
            lst.append(s)
        return s
    return lst[0] if lst else None


# ------------------------------------------------------------------ position par rapport a la camera
def _ecoute():
    """(position, droite, avant, haut) de la camera, mis a jour une fois par image."""
    return ETAT['lis']


def _maj_ecoute():
    try:                                      # V15 : pendant un mini-jeu, on entend depuis le perso (bulle.py)
        o = G.minijeu_bulle.oreille()
    except Exception:
        o = None
    if o is not None:
        ETAT['lis'] = o
        return
    cam = G.camera
    p = cam.world_position
    r, f, u = cam.right, cam.forward, cam.up
    ETAT['lis'] = ((p[0], p[1], p[2]), (r[0], r[1], r[2]), (f[0], f[1], f[2]), (u[0], u[1], u[2]))


def _place(s, pos, ref=4.0, maxd=40.0):
    """oriente le son selon la camera ; renvoie le gain du a la distance."""
    lis = ETAT['lis']
    if pos is None or lis is None:
        s.set_3d_attributes(0, 1, 0, 0, 0, 0)
        return 1.0
    (cx, cy, cz), r, f, u = lis
    dx, dy, dz = pos[0] - cx, pos[1] - cy, pos[2] - cz
    d = math.sqrt(dx * dx + dy * dy + dz * dz)
    if d >= maxd:
        return 0.0
    if d < 1e-3:
        s.set_3d_attributes(0, 1, 0, 0, 0, 0)
        return 1.0
    x = -(dx * r[0] + dy * r[1] + dz * r[2]) / d          # (repere de Panda inverse : verifie a l'oreille... et au micro)
    y = (dx * f[0] + dy * f[1] + dz * f[2]) / d
    z = (dx * u[0] + dy * u[1] + dz * u[2]) / d
    # tout pres : moins de gauche/droite (sinon un son a 1 m sonne dans une seule oreille)
    k = min(1.0, d / 3.0)
    s.set_3d_attributes(x * k, y * k + (1 - k), z * k, 0, 0, 0)
    g = ref / max(ref, d)
    fin = 1.0 - max(0.0, (d - maxd * .6) / (maxd * .4))
    return g * fin


# ------------------------------------------------------------------ API
def jouer(nom, pos=None, vol=1.0, var=.06, ref=4.0, maxd=40.0, rate=1.0):
    """bruitage ponctuel. nom peut etre une famille ('pas_rue', 'coup') : une variante au hasard."""
    if not ETAT['ok']:
        return
    if nom in VARIANTES:
        nom = _RNG.choice(VARIANTES[nom])
    if ETAT['lis'] is None:
        _maj_ecoute()
    s = _instance(nom)
    if s is None:
        return
    g = _place(s, pos, ref, maxd)
    if g <= .01:
        return
    s.set_volume(min(1.0, g * vol * _vol('volume_effets', .9)))
    s.set_play_rate(rate * (1.0 + _RNG.uniform(-var, var)))
    s.play()


def boucle(cle, nom, pos=None, vol=1.0, rate=1.0, ref=5.0, maxd=45.0):
    """a appeler a chaque image tant que la boucle doit jouer (sinon elle s'eteint en douceur)."""
    if not ETAT['ok']:
        return
    b = BOUCLES.get(cle)
    if b is None:
        s = _charger(nom)
        if s is None:
            return
        s.set_loop(True)
        s.set_volume(0.0)
        s.play()
        b = BOUCLES[cle] = dict(snd=s, vol=0.0, cible=0.0, rate=rate, pos=pos, ref=ref, maxd=maxd, vu=0.0, v=vol)
    b['pos'], b['rate'], b['v'], b['vu'] = pos, rate, vol, ETAT['t']


def musique_bpm():
    return MUS['bpm']


def temps_musique():
    """temps ecoule dans le morceau en cours (pour caler les danseurs sur le rythme)."""
    s = MUS['son']
    if s is None:
        return None
    try:
        return s.get_time()
    except Exception:
        return None


# ------------------------------------------------------------------ musique
def _preparer_musique():
    lst = []
    if os.path.isdir(D_PERSO):
        for f in sorted(os.listdir(D_PERSO)):
            if f.lower().endswith(EXTS):
                nom = os.path.splitext(f)[0]
                lst.append(dict(chemin=os.path.join(D_PERSO, f), titre=nom.replace('_', ' '), artiste='', bpm=120.0,
                                et=os.path.join(D_CACHE, nom + '.wav'), perso=True))
    if not lst:
        dm = D_MUSIQUE
        try:
            import programme                    # V20 : la nuit hard techno a ses propres morceaux
            if programme.soir().get('musique') == 'techno' and os.path.isdir(D_TECHNO):
                dm = D_TECHNO
        except Exception:
            pass
        try:
            meta = json.load(open(os.path.join(dm, 'morceaux.json'), encoding='utf-8'))
        except Exception:
            meta = {}
        for k, m in meta.items():
            p = os.path.join(dm, k + '.ogg')
            if os.path.exists(p):
                lst.append(dict(chemin=p, titre=m.get('titre', k), artiste=m.get('artiste', ''),
                                bpm=float(m.get('bpm', 120)), et=os.path.join(dm, k + '_etouffe.ogg'),
                                perso=False))
    _RNG.shuffle(lst)
    MUS['liste'] = lst
    a_faire = [m for m in lst if m['perso'] and not os.path.exists(m['et'])]
    if a_faire:
        threading.Thread(target=_fabriquer_etouffes, args=(a_faire,), daemon=True).start()
    if lst:
        _suivant()


def _fabriquer_etouffes(lst):
    """version etouffee de tes MP3 (une seule fois) : basses seulement, comme a travers un mur."""
    import numpy as np
    import wave
    from panda3d.core import MovieAudio, Filename, Datagram
    os.makedirs(D_CACHE, exist_ok=True)
    for m in lst:
        try:
            c = MovieAudio.get(Filename.from_os_specific(m['chemin'])).open()
            if c is None:
                continue
            rate, ch = c.audio_rate(), c.audio_channels()
            n = int(c.length() * rate)
            parts = []
            left = n
            while left > 0:
                k = min(left, rate * 4)
                dg = Datagram()
                c.read_samples(k, dg)
                b = bytes(dg.get_message())
                if not b:
                    break
                parts.append(np.frombuffer(b, '<i2'))
                left -= k
            x = np.concatenate(parts).astype(np.float32).reshape(-1, ch).mean(1)
            # 11 kHz puis trois moyennes glissantes = passe-bas doux (~250 Hz)
            q = max(1, rate // 11025)
            x = x[:len(x) // q * q].reshape(-1, q).mean(1)
            sr = rate // q
            for w in (18, 18, 12):
                cs = np.cumsum(np.concatenate([[0.0], x]))
                x = (cs[w:] - cs[:-w]) / w
                x = np.concatenate([x, np.zeros(w - 1)])
            x = x / max(1.0, np.abs(x).max()) * 30000
            tmp = m['et'] + '.tmp'
            with wave.open(tmp, 'wb') as wv:
                wv.setnchannels(1)
                wv.setsampwidth(2)
                wv.setframerate(sr)
                wv.writeframes(x.astype('<i2').tobytes())
            os.replace(tmp, m['et'])
            MUS['pret_et'][m['chemin']] = True
        except Exception as e:
            print('musique etouffee impossible pour', m['titre'], ':', e)


def _suivant():
    from panda3d.core import Filename
    lst = MUS['liste']
    if not lst:
        return
    for s in (MUS['son'], MUS['et']):
        if s is not None:
            s.stop()
    MUS['i'] = (MUS['i'] + 1) % len(lst)
    m = lst[MUS['i']]
    mm = ETAT['mm']
    try:
        s = mm.get_sound(Filename.from_os_specific(m['chemin']), False)
    except Exception:
        s = None
    et = None
    if os.path.exists(m['et']):
        try:
            et = mm.get_sound(Filename.from_os_specific(m['et']), False)
        except Exception:
            et = None
    MUS.update(son=s, et=et, titre=m['titre'] + ((' — ' + m['artiste']) if m['artiste'] else ''),
               bpm=m['bpm'], annonce=True, attente=0.0, t0=ETAT['t'])
    for x in (s, et):
        if x is not None:
            x.set_loop(False)
            x.set_volume(0.0)
    if s is not None:
        s.play()
    MUS['et_a_lancer'] = et is not None      # lance a l'image suivante (evite un a-coup : 2 demarrages d'un coup)


def _dist_club(x, z):
    c = G.D.DATA.get('CLUB')
    if not c:
        return 99.0
    x0, x1, z0, z1 = c
    dx = max(x0 - x, 0.0, x - x1)
    dz = max(z0 - z, 0.0, z - z1)
    return math.sqrt(dx * dx + dz * dz)


def _maj_musique(dt):
    s = MUS['son']
    if s is None:
        return
    j = G.joueur
    dedans = G.JS['in_club']
    vm = _vol('volume_musique', .8) * MUS.get('mult', 1.0) * MUS.get('mult_nuit', 1.0)      # coupure de courant, slow, demande en mariage...
    vm *= 1.0 - .45 * _duck()                     # V29 : on parle avec quelqu'un : la musique baisse (-5 dB)
    d = _dist_club(j.x, j.z)
    porte = G.D.DATA.get('club_porte_xz', (-12.0, 27.0))
    dp = math.hypot(j.x - porte[0], j.z - porte[1])
    if dedans:
        v_in, v_out = vm, 0.0
    else:
        k = max(0.0, 1.0 - d / 48.0) ** 1.6
        v_out = vm * (.25 + .75 * k) * k
        v_in = vm * .22 * max(0.0, 1.0 - dp / 9.0)             # la porte s'ouvre : un peu d'aigus
        if G.JS.get('in_pak'):
            v_out *= .35
            v_in = 0.0
    if MUS['et'] is None and not dedans:
        v_in = max(v_in, v_out * .4)                           # pas encore de version etouffee
        v_out = 0.0
    if MUS.get('et_a_lancer'):
        MUS['et_a_lancer'] = False
        et = MUS['et']
        et.play()
        try:
            et.set_time(s.get_time())
        except Exception:
            pass
    a = min(1.0, dt * 3.0)
    MUS['v_in'] += (v_in - MUS['v_in']) * a
    MUS['v_out'] += (v_out - MUS['v_out']) * a
    s.set_volume(MUS['v_in'])
    if MUS['et'] is not None:
        MUS['et'].set_volume(MUS['v_out'])
    # fin du morceau : le suivant
    if s.status() != 2 and ETAT['t'] - MUS['t0'] > 2.0:
        _suivant()
    if MUS['annonce'] and (dedans or d < 6.0):
        MUS['annonce'] = None
        ui = getattr(G, 'UI', None)
        if ui is not None and hasattr(ui, 'morceau'):
            ui.morceau(MUS['titre'])


FONDUS = []         # V29 : sons qu'on arrête en douceur (une voix qu'on interrompt ne doit pas « claquer »)


def fondu(s, duree=.12):
    try:
        FONDUS.append([s, s.get_volume(), duree, duree])
    except Exception:
        try:
            s.stop()
        except Exception:
            pass


def _duck():
    """V29 : 0..1, à quel point on baisse la musique et l'ambiance parce qu'on parle avec quelqu'un."""
    try:
        return G.parole.ETAT['duck']
    except Exception:
        return 0.0


# ------------------------------------------------------------------ mise a jour
def maj(dt):
    if not ETAT['ok']:
        return
    ETAT['t'] += dt
    _maj_ecoute()
    for f in list(FONDUS):
        f[3] -= dt
        try:
            if f[3] <= 0:
                f[0].stop()
                FONDUS.remove(f)
            else:
                f[0].set_volume(f[1] * f[3] / f[2])
        except Exception:
            FONDUS.remove(f)
    ETAT['acc'] += dt
    if ETAT['acc'] < 1 / 30:
        return
    dtt = ETAT['acc']
    ETAT['acc'] = 0.0
    t = ETAT['t']
    a = min(1.0, dtt * 8.0)
    ve = _vol('volume_effets', .9)
    mort = []
    for cle, b in BOUCLES.items():
        s = b['snd']
        actif = t - b['vu'] < .2
        if actif:
            g = _place(s, b['pos'], b['ref'], b['maxd'])
            b['cible'] = g * b['v'] * ve
            s.set_play_rate(max(.3, b['rate']))
        else:
            b['cible'] = 0.0
        b['vol'] += (b['cible'] - b['vol']) * a
        s.set_volume(min(1.0, b['vol']))
        if not actif and b['vol'] < .005:
            s.stop()
            mort.append(cle)
    for cle in mort:
        del BOUCLES[cle]
    # ambiances
    js = G.JS
    va = _vol('volume_ambiance', .7) * (1.0 - .4 * _duck())
    dedans = js['in_club'] or js.get('in_pak')
    j = G.joueur
    porte = G.D.DATA.get('club_porte_xz', (-12.0, 27.0))
    dq = math.hypot(j.x - (porte[0] + 3.0), j.z - (porte[1] - 3.0))
    cibles = {'ambiance_ville': va * (.12 if dedans else .5),
              'ambiance_foule': va * (.55 if js['in_club'] else 0.0),
              'ambiance_file': va * (0.0 if dedans else .55 * max(0.0, 1.0 - dq / 14.0))}
    for k, (s, v) in AMB.items():
        v += (cibles.get(k, 0.0) - v) * min(1.0, dtt * 2.5)
        AMB[k][1] = v
        s.set_volume(v)
    _maj_musique(dtt)


def couper():
    """quand on quitte le jeu."""
    for s in (MUS['son'], MUS['et']):
        if s is not None:
            s.stop()
