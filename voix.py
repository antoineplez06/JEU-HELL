# -*- coding: utf-8 -*-
"""
VOIX DES PERSONNAGES - chaque perso parle avec sa propre voix de synthese.

On utilise les voix neuronales francaises de Microsoft (celles de « Lecture a voix haute » d'Edge),
via le module edge-tts : elles sonnent tres humain, mais il faut une connexion internet.
Chaque perso recoit une voix qui correspond a son sexe dans le jeu (12 voix : France, Belgique,
Suisse, Quebec), avec sa propre hauteur et son propre debit, donc personne n'a exactement la meme.
Les phrases deja dites sont gardees dans le dossier voix_cache (plus besoin d'internet pour elles).

Sans internet (ou sans edge-tts), on essaie les voix de Windows (hors ligne, plus robotiques) ;
s'il n'y a pas de voix du bon sexe, le perso reste muet plutot que de parler avec une voix qui ne
lui correspond pas.
"""
import os
import re
import queue
import hashlib
import threading
import math

G = None
VOIX_F = ['fr-FR-DeniseNeural', 'fr-FR-VivienneMultilingualNeural', 'fr-BE-CharlineNeural', 'fr-CA-SylvieNeural',
          'fr-CH-ArianeNeural']
VOIX_M = ['fr-FR-HenriNeural', 'fr-FR-RemyMultilingualNeural', 'fr-BE-GerardNeural', 'fr-CA-AntoineNeural',
          'fr-CA-JeanNeural', 'fr-CA-ThierryNeural', 'fr-CH-FabriceNeural']
# voix des persos sans fiche (videur, gerant, barman, flics, joueur...)
ROLES = {'videur': ('M', -14, -8), 'gerant': ('M', -4, 2), 'barman': ('M', 4, 6), 'dj': ('M', 8, 12),
         'flic': ('M', -8, -2), 'joueur': ('M', 6, 4), 'assis': ('M', -18, -12)}
ETAT = dict(backend=None, erreurs=0, prevenu=False, actifs=[], dossier=None, sapi=None, attente={}, derniere={})
Q = queue.Queue()
PRETS = []
LOCK = threading.Lock()


def init(g, dossier):
    global G
    G = g
    ETAT['dossier'] = os.path.join(dossier, 'voix_cache')
    try:
        os.makedirs(ETAT['dossier'], exist_ok=True)
    except Exception:
        pass
    try:
        import edge_tts  # noqa: F401
        ETAT['backend'] = 'edge'
    except Exception:
        ETAT['backend'] = 'sapi' if _init_sapi() else None
    if ETAT['backend']:
        for _ in range(2):
            threading.Thread(target=_travail, daemon=True).start()
    print('Voix des persos :', {'edge': 'voix neuronales (internet)', 'sapi': 'voix de Windows',
                               None: 'aucune (installe edge-tts)'}[ETAT['backend']], flush=True)


def _init_sapi():
    try:
        import pyttsx3
        e = pyttsx3.init()
        vs = e.getProperty('voices')
        fr = [v for v in vs if 'fr' in (str(v.languages) + v.id + v.name).lower()]
        F_ = [v.id for v in fr if any(n in v.name for n in ('Hortense', 'Julie', 'Denise', 'Caroline'))]
        M_ = [v.id for v in fr if any(n in v.name for n in ('Paul', 'Claude', 'Henri'))]
        if not fr:
            return False
        ETAT['sapi'] = dict(F=F_, M=M_)
        return True
    except Exception:
        return False


def _nettoie(t):
    t = re.sub(r'\*[^*]*\*', '', t)                    # les actions entre etoiles ne se disent pas
    t = re.sub(r'[«»"]', '', t)
    t = t.replace('·', ',').strip()
    return t if re.search(r'[A-Za-zÀ-ÿ]', t) else ''


def _profil(p):
    """(sexe, voix, debit, hauteur) stables pour ce perso."""
    ind = getattr(p, 'ind', None)
    if ind:
        sexe = ind.get('sexe', 'M')
        n = ind.get('id', id(p))
        arch = ind.get('arch', '')
        deb = (n // 7) % 26 - 10
        hau = (n // 11) % 21 - 10
        deb += {'mamie': -12, 'vieux_beau': -8, 'influenceur': 10, 'etudiant': 5, 'cadre': 4, 'gothique': -6,
                'teufeur': 6, 'sportif': 2}.get(arch, 0)
        hau += {'mamie': -6, 'vieux_beau': -8, 'influenceur': 6}.get(arch, 0)
    else:
        role = 'joueur' if p is G.joueur else getattr(p, 'role', '')
        sexe, deb, hau = ROLES.get(role, ('M', 0, 0))
        n = abs(hash(role)) + 3
    liste = VOIX_F if sexe == 'F' else VOIX_M
    return sexe, liste[n % len(liste)], int(max(-25, min(30, deb))), int(max(-20, min(20, hau)))


def dire(p, texte):
    if not ETAT['backend'] or not G.CFG.get('voix', True):
        return
    if G.TEST_MODE:
        return
    j = G.joueur
    d = math.hypot(p.x - j.x, p.z - j.z)
    if d > 14:
        return
    t = _nettoie(texte)
    if not t or len(t) > 220:
        return
    # pas plus d'une phrase en attente par perso, et 3 au total
    if ETAT['attente'].get(id(p), 0) > 0 or Q.qsize() > 3:
        return
    sexe, v, deb, hau = _profil(p)
    if ETAT['backend'] == 'sapi':
        ids = ETAT['sapi'][sexe]
        if not ids:
            return          # pas de voix du bon sexe : on reste muet
        v = ids[abs(hash(v)) % len(ids)]
    cle = hashlib.md5(('%s|%s|%d|%d|%s' % (ETAT['backend'], v, deb, hau, t)).encode('utf-8')).hexdigest()[:16]
    ext = '.mp3' if ETAT['backend'] == 'edge' else '.wav'
    path = os.path.join(ETAT['dossier'], cle + ext)
    ETAT['attente'][id(p)] = ETAT['attente'].get(id(p), 0) + 1
    if os.path.exists(path):
        with LOCK:
            PRETS.append((p, path))
    else:
        Q.put((p, t, v, deb, hau, path))


def _travail():
    import asyncio
    while True:
        p, t, v, deb, hau, path = Q.get()
        try:
            if not os.path.exists(path):
                tmp = path + '.part'
                if ETAT['backend'] == 'edge':
                    import edge_tts
                    com = edge_tts.Communicate(t, v, rate='%+d%%' % deb, pitch='%+dHz' % hau)
                    asyncio.run(com.save(tmp))
                else:
                    import pyttsx3
                    e = pyttsx3.init()
                    e.setProperty('voice', v)
                    e.setProperty('rate', 175 + deb * 2)
                    e.save_to_file(t, tmp)
                    e.runAndWait()
                os.replace(tmp, path)
            with LOCK:
                PRETS.append((p, path))
            ETAT['erreurs'] = 0
        except Exception as ex:
            ETAT['erreurs'] += 1
            ETAT['derniere_erreur'] = str(ex)[:120]
            with LOCK:
                PRETS.append((p, None))


def maj(dt):
    if not ETAT['backend']:
        return
    with LOCK:
        prets = PRETS[:]
        PRETS.clear()
    j = G.joueur
    vol_g = G.CFG.get('volume_voix', .8)
    for p, path in prets:
        ETAT['attente'][id(p)] = max(0, ETAT['attente'].get(id(p), 1) - 1)
        if path is None:
            continue
        try:
            import builtins
            snd = builtins.loader.loadSfx(path)
            d = math.hypot(p.x - j.x, p.z - j.z)
            snd.setVolume(max(0.0, min(1.0, 1.15 - d / 14.0)) * vol_g)
            snd.play()
            ETAT['actifs'].append((snd, p))
        except Exception as ex:
            ETAT['derniere_erreur'] = str(ex)[:120]
    # volume qui suit la distance pendant que ca parle, et menage
    reste = []
    for snd, p in ETAT['actifs']:
        try:
            if snd.status() == snd.PLAYING:
                d = math.hypot(p.x - j.x, p.z - j.z)
                snd.setVolume(max(0.0, min(1.0, 1.15 - d / 14.0)) * vol_g)
                reste.append((snd, p))
        except Exception:
            pass
    ETAT['actifs'] = reste
    if ETAT['erreurs'] >= 3 and not ETAT['prevenu']:
        ETAT['prevenu'] = True
        G.UI.notif("Voix des persos : pas de connexion internet ? Ils restent muets pour l'instant.",
                   color_hex('#c8bfae'), 5)


def color_hex(h):
    from ursina import color
    return color.hex(h)
