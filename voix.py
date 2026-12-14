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

V25 : VOIX HORS LIGNE SUR LA CARTE GRAPHIQUE. Si le dossier outils_voix/venv existe (installé par
outils_voix/installer_voix.bat), le jeu lance tout seul le serveur de voix Qwen3-TTS (fenêtre cachée, arrêté quand le
jeu se ferme). Chaque perso parle alors avec une des 60 voix inventées pour le jeu (voix_personas.py) : une par perso
unique (videur, gérant, barman, DJ, flic, Marl, papi, joueur) et deux par archétype et par sexe, chaque perso un poil
plus aigu ou plus grave que son voisin. Tant que le serveur démarre (ou s'il plante), on garde les voix Microsoft.

V29 : ce module ne fait plus que FABRIQUER et CHARGER les voix (demander, etat, ouvrir_son). C'est parole.py qui
décide quand chacun parle (chacun son tour), à quel volume (distance, murs, gauche/droite) et qui cale le texte
sur la voix. Les répliques de la conversation passent avant les bavardages (deux files, un fil réservé).
"""
import os
import re
import queue
import itertools
import hashlib
import threading
import math
import time
import json
import subprocess
import urllib.request

import voix_personas as VP

G = None
VOIX_F = ['fr-FR-DeniseNeural', 'fr-FR-VivienneMultilingualNeural', 'fr-BE-CharlineNeural', 'fr-CA-SylvieNeural',
          'fr-CH-ArianeNeural']
VOIX_M = ['fr-FR-HenriNeural', 'fr-FR-RemyMultilingualNeural', 'fr-BE-GerardNeural', 'fr-CA-AntoineNeural',
          'fr-CA-JeanNeural', 'fr-CA-ThierryNeural', 'fr-CH-FabriceNeural']
# voix des persos sans fiche (videur, gerant, barman, flics, joueur...)
ROLES = {'videur': ('M', -14, -8), 'gerant': ('M', -4, 2), 'barman': ('M', 4, 6), 'dj': ('M', 8, 12),
         'flic': ('M', -8, -2), 'joueur': ('M', 6, 4), 'assis': ('M', -18, -12)}
ETAT = dict(backend=None, erreurs=0, prevenu=False, actifs=[], dossier=None, sapi=None, attente={}, derniere={},
            secours=None, serveur=None, qwen_erreurs=0, moteur='qwen')
URL = 'http://127.0.0.1:5123'
Q_HAUT = queue.PriorityQueue()     # V29 : répliques de la conversation
Q_MOY = queue.PriorityQueue()      # V29b : quelqu'un tout près, et ce qu'on prépare à l'avance (choix, salut)
Q_BAS = queue.PriorityQueue()      # bavardages autour
BAS_LIBRE = threading.Semaphore(1)  # un seul bavardage fabriqué à la fois
_SEQ = itertools.count()
DEMANDES = {}                      # chemin du son -> 'attente' | 'ok' | 'echec'
DEMANDES_PRIO = {}                 # chemin -> la priorité la plus haute demandée
EN_VOL = set()                     # chemins en train d'être fabriqués
ANNULES = set()                    # phrases d'une réplique coupée : plus la peine de les fabriquer


def _trouver_qwen(dossier):
    """(python du venv, dossier outils_voix) si les voix hors ligne sont installées, sinon (None, None).
    outils_voix est à côté du jeu, ou deux crans au-dessus (le .exe est rangé dans dist/Nuit en ville)."""
    if os.environ.get('NEV_VOIX_PY'):
        return os.environ['NEV_VOIX_PY'], os.path.join(dossier, 'outils_voix')
    for base in (dossier, os.path.dirname(dossier), os.path.dirname(os.path.dirname(dossier))):
        d = os.path.join(base, 'outils_voix')
        for cand in (os.path.join(d, 'venv', 'Scripts', 'pythonw.exe'), os.path.join(d, 'venv', 'bin', 'python')):
            if os.path.exists(cand):
                return cand, d
    return None, None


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
    ETAT['secours'] = ETAT['backend']
    threading.Thread(target=_travail, daemon=True).start()
    threading.Thread(target=_travail, args=(True,), daemon=True).start()     # toujours libre pour la conversation
    py, dv = (None, None)
    if not getattr(G, 'TEST_MODE', False) or os.environ.get('NEV_VOIX_QWEN'):
        py, dv = _trouver_qwen(dossier)
    if py:
        # V26 : voix hors ligne installées : on attend leur serveur sans parler avec les voix Microsoft entre-temps
        # (sinon le même perso changerait de voix, et une voix Microsoft bloquée retenait toute la file)
        ETAT['backend'] = None
        threading.Thread(target=_demarrer_qwen, args=(py, dv), daemon=True).start()
    print('Voix des persos :', 'voix hors ligne (démarrage)' if py else
          {'edge': 'voix neuronales (internet)', 'sapi': 'voix de Windows',
           None: 'aucune (installe edge-tts)'}[ETAT['secours']], flush=True)


def _etat_serveur(delai=.6):
    try:
        with urllib.request.urlopen(URL + '/etat', timeout=delai) as r:
            return json.loads(r.read().decode('utf-8'))
    except Exception:
        return None


def _demarrer_qwen(py, dv):
    """V25 : lance le serveur de voix hors ligne, puis bascule dessus quand il est prêt."""
    e = _etat_serveur()
    if not e:
        cmd = [py, os.path.join(dv, 'serveur_voix.py'), '--parent', str(os.getpid())]
        if os.environ.get('NEV_VOIX_FAUX'):
            cmd.append('--faux')
        try:
            ETAT['serveur'] = subprocess.Popen(cmd, cwd=dv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            import atexit
            atexit.register(_arreter_serveur)
        except Exception as ex:
            print('Serveur de voix : impossible de le lancer (%s)' % ex, flush=True)
            ETAT['backend'] = ETAT['secours']
            return
        print('Voix des persos : démarrage des voix hors ligne (carte graphique)...', flush=True)
        t0 = time.time()
        while time.time() - t0 < 1800:                           # 1er lancement : il invente d'abord les voix
            time.sleep(2.0)
            e = _etat_serveur()
            if e or (ETAT['serveur'] and ETAT['serveur'].poll() is not None):
                break
    if e and e.get('ok') and e.get('voix'):
        c = e.get('cache')
        if c and os.path.isdir(c):
            ETAT['dossier'] = c                                  # les répliques préparées par le serveur
        ETAT['moteur'] = e.get('moteur', 'qwen')
        ETAT['backend'] = 'qwen'
        ETAT['qwen_erreurs'] = 0
        print('Voix des persos : voix hors ligne prêtes (%d voix, moteur %s)' % (e['voix'], ETAT['moteur']), flush=True)
    else:
        ETAT['backend'] = ETAT['secours']
        print('Voix des persos : le serveur de voix ne répond pas (voir outils_voix/serveur_voix.log) : voix Microsoft',
              flush=True)


def _arreter_serveur():
    try:
        if ETAT['serveur'] is not None and ETAT['serveur'].poll() is None:
            ETAT['serveur'].terminate()
    except Exception:
        pass


def persona(p):
    """V25 : quelle voix (voix_personas) pour ce perso."""
    ind = getattr(p, 'ind', None)
    if ind:
        return VP.persona(getattr(p, 'role', ''), ind.get('prenom'), ind.get('arch'), ind.get('sexe', 'M'),
                          ind.get('id', id(p)))
    role = 'joueur' if p is G.joueur else getattr(p, 'role', '')
    return VP.persona(role, getattr(p, 'prenom', None))


def vitesse(p):
    """V25 : chaque perso parle un poil plus vite/aigu ou plus lentement/grave que son voisin (même voix de base)."""
    ind = getattr(p, 'ind', None)
    if not ind:
        return 1.0
    n = ind.get('id', 0)
    return .94 + ((n * 37) % 13) / 12.0 * .12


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


def actif():
    return bool(ETAT['backend']) and G is not None and G.CFG.get('voix', True) and \
        not (G.TEST_MODE and not os.environ.get('NEV_VOIX_QWEN'))


_FIN_PHRASE = re.compile(r'(?<=[.!?…])\s+')


def morceaux(t):
    """V29b : une réplique coupée en phrases (et les phrases très longues à une virgule). Chaque morceau est fabriqué
    et gardé à part : la première phrase arrive vite (la suite se fabrique pendant qu'elle est dite), et une même
    phrase dans deux répliques différentes n'est fabriquée qu'une fois. Les morceaux trop courts (« Ok. »)
    restent collés à la phrase d'après (sinon la voix hache)."""
    bruts = [m.strip() for m in _FIN_PHRASE.split(t.replace('\n', ' ')) if m.strip()]
    out = []
    for m in bruts:
        while len(m) > 120:
            i = m.find(', ', 50, 110)
            if i < 0:
                break
            out.append(m[:i + 1])
            m = m[i + 2:]
        out.append(m)
    fus = []
    for m in out:
        if fus and len(fus[-1]) < 14:
            fus[-1] = fus[-1] + ' ' + m
        else:
            fus.append(m)
    if len(fus) > 1 and len(fus[-1]) < 8:
        dern = fus.pop()
        fus[-1] = fus[-1] + ' ' + dern
    # la première phrase, si elle est longue, est coupée à sa première virgule : c'est elle qu'on attend, elle doit
    # arriver vite (le reste se fabrique pendant qu'elle est dite)
    if fus and len(fus[0]) > 45:
        i = fus[0].find(', ', 12, len(fus[0]) - 10)
        if i > 0:
            fus[0:1] = [fus[0][:i + 1], fus[0][i + 2:]]
    return fus or [t]


def demander(p, texte, prio=2):
    """V29 : demande la voix d'une réplique (sans la jouer). Renvoie un ticket, ou None (pas de voix pour elle).
    prio 0 : conversation avec le joueur ; 1 : quelqu'un tout près, choix du dialogue préparés ; 2 : salut préparé
    en s'approchant ; 3 : bavardage autour.
    Le son est fabriqué en arrière-plan ; parole.py le joue quand c'est le tour de la personne.
    V29b : la réplique est coupée en phrases (morceaux) ; parole.py les enchaîne."""
    if not actif():
        return None
    t = _nettoie(texte)
    if not t or len(t) > 600:
        return None
    # V29b : pendant une conversation, seuls notre perso et la personne à qui on parle font fabriquer leur voix ;
    # les autres (bavardages, gens qui passent) ne prennent pas la carte graphique aux répliques qu'on attend
    calme = True
    if _conversation():
        try:
            calme = p is G.joueur or p is G.parole.partenaire()
        except Exception:
            calme = prio < 2
    # les répliques collées (« salut » + remarque) sont d'abord séparées : chaque partie déjà dite en entier (préparée
    # à l'avance) est reprise telle quelle ; les autres sont coupées en phrases
    sous = []
    for seg in [x.strip() for x in t.split('\n') if x.strip()]:
        if len(seg) <= 240:
            entiere = _demander_un(p, seg, prio, demande=False)
            if entiere is not None and entiere['etat'] == 'ok':
                sous.append(entiere)
                continue
        # V29b : pendant une conversation, on ne fait pas fabriquer les bavardages autour (ils prendraient la
        # carte graphique aux répliques qu'on attend) : s'ils ne sont pas déjà prêts, ils restent en texte
        for m in morceaux(seg):
            s_ = _demander_un(p, m, prio, demande=calme)
            if s_ is not None:
                sous.append(s_)
    if not sous:
        return None
    if not calme and any(s_['etat'] != 'ok' for s_ in sous):
        return None
    return dict(p=p, texte=t, morceaux=sous, i=0)


def _conversation():
    try:
        return G.parole.dialogue_ouvert() or G.parole.partenaire() is not None
    except Exception:
        return False


def annuler(tk):
    """V29b : la réplique est coupée (on a répondu avant la fin) : ses phrases pas encore fabriquées ne servent plus,
    on ne les fait pas (la carte graphique passe tout de suite à la suite de la conversation)."""
    if not tk or 'morceaux' not in tk:
        return
    for m in tk['morceaux'][tk['i'] + 1:]:
        pa = m.get('path')
        if pa and DEMANDES.get(pa) == 'attente' and pa not in EN_VOL:
            ANNULES.add(pa)


def preparer(p, texte, prio=1):
    """V29b : fait fabriquer la voix d'une réplique à l'avance, sans la jouer (choix du dialogue affichés,
    salut de quelqu'un dont on s'approche...) : quand elle sera dite, elle sera prête."""
    try:
        demander(p, texte, prio)
    except Exception:
        pass


def _demander_un(p, t, prio, demande=True):
    if len(t) > 240:
        return None
    now = time.time()
    if ETAT['backend'] == 'qwen':
        pid = persona(p)
        path = os.path.join(ETAT['dossier'], VP.cle(pid, t, ETAT.get('moteur', 'qwen')))
        prm, rate = pid, vitesse(p)
    else:
        sexe, v, deb, hau = _profil(p)
        # V30b : sans le serveur de voix (moteur pas installé), on joue quand même les répliques déjà fabriquées
        # par les voix hors ligne (voix_cache) : mêmes voix que chez Enzo pour tout ce qui est préparé
        pid = persona(p)
        px = os.path.join(ETAT['dossier'], VP.cle(pid, t, 'xtts'))
        if os.path.exists(px):
            tk = dict(path=px, p=p, texte=t, t0=now, prio=prio, rate=vitesse(p), etat='ok')
            DEMANDES[px] = 'ok'
            return tk
        if ETAT['backend'] == 'sapi':
            ids = ETAT['sapi'][sexe]
            if not ids:
                return None          # pas de voix du bon sexe : on reste muet
            v = ids[abs(hash(v)) % len(ids)]
        cle = hashlib.md5(('%s|%s|%d|%d|%s' % (ETAT['backend'], v, deb, hau, t)).encode('utf-8')).hexdigest()[:16]
        path = os.path.join(ETAT['dossier'], cle + ('.mp3' if ETAT['backend'] == 'edge' else '.wav'))
        prm, rate = (v, deb, hau), 1.0
    tk = dict(path=path, p=p, texte=t, t0=now, prio=prio, rate=rate, etat='attente')
    st = DEMANDES.get(path)
    if st == 'ok' or (st is None and os.path.exists(path)):
        DEMANDES[path] = 'ok'
        tk['etat'] = 'ok'
        return tk
    if not demande:
        return tk
    if st == 'attente' and prio <= 0 and DEMANDES_PRIO.get(path, 9) > 0 and path not in EN_VOL:
        # V29b : préparée à l'avance (priorité basse) mais pas encore commencée, et c'est maintenant qu'on la dit :
        # elle passe devant tout le monde
        DEMANDES_PRIO[path] = 0
        ANNULES.discard(path)
        Q_HAUT.put((0, next(_SEQ), (ETAT['backend'], t, prm, path, now, 0)))
        return tk
    if st == 'attente' and path in ANNULES:
        ANNULES.discard(path)                     # redemandée : on la fait finalement
    if st != 'attente':
        DEMANDES_PRIO[path] = prio
        DEMANDES[path] = 'attente'
        q_ = Q_HAUT if prio <= 0 else (Q_MOY if prio <= 2 else Q_BAS)
        q_.put((prio, next(_SEQ), (ETAT['backend'], t, prm, path, now, prio)))
    return tk


def etat(tk):
    """'attente' (en fabrication), 'ok' (prêt à jouer) ou 'echec', pour le morceau en cours du ticket."""
    if tk is None:
        return 'echec'
    if 'morceaux' in tk:
        if tk['i'] >= len(tk['morceaux']):
            return 'echec'
        return etat(tk['morceaux'][tk['i']])
    if tk['etat'] == 'attente':
        st = DEMANDES.get(tk['path'])
        if st == 'ok':
            tk['etat'] = 'ok'
        elif st == 'echec' or st is None:
            tk['etat'] = 'ok' if os.path.exists(tk['path']) else 'echec'
    return tk['etat']


def _enveloppe(path, rate):
    """V29 : volume de la voix 40 fois par seconde (0..1), pour que la bouche s'ouvre avec le son (lip sync au
    volume, comme dans beaucoup de jeux : on mesure le niveau en dB entre -42 et -6)."""
    if not path.endswith('.wav'):
        return None
    try:
        import wave
        import numpy as np
        with wave.open(path, 'rb') as w:
            n, sr, sw, nc = w.getnframes(), w.getframerate(), w.getsampwidth(), w.getnchannels()
            if sw != 2:
                return None
            a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
        if nc > 1:
            a = a.reshape(-1, nc).mean(axis=1)
        pas = max(1, sr // 40)
        m = len(a) // pas
        if m <= 0:
            return None
        rms = np.sqrt((a[:m * pas].reshape(m, pas) ** 2).mean(axis=1) + 1e-10)
        db = 20.0 * np.log10(rms)
        env = np.clip((db + 42.0) / 36.0, 0.0, 1.0)
        if rate and abs(rate - 1.0) > .01:        # V30 : rejoué plus vite / plus lentement : 40 valeurs par seconde jouée
            m2 = max(2, int(round(m / rate)))
            env = np.interp(np.linspace(0, m - 1, m2), np.arange(m), env)
        return env
    except Exception:
        return None


def suivant(tk):
    """passe au morceau suivant ; vrai s'il en reste un."""
    if tk is None or 'morceaux' not in tk:
        return False
    tk['i'] += 1
    return tk['i'] < len(tk['morceaux'])


def longueurs(tk):
    """nombre de lettres de chaque morceau (pour caler le texte affiché sur la voix)."""
    if tk is None:
        return []
    return [len(m['texte']) for m in tk['morceaux']] if 'morceaux' in tk else [len(tk['texte'])]


def ouvrir_son(tk):
    """charge le son d'un ticket prêt. Renvoie (son, durée en s, enveloppe) ou None.
    Le son est « positionnel » (OpenAL) : parole.py le place à gauche/droite selon où est la personne."""
    if tk is not None and 'morceaux' in tk:
        if tk['i'] >= len(tk['morceaux']):
            return None
        tk = tk['morceaux'][tk['i']]
    try:
        import builtins
        from panda3d.core import Filename
        fn = Filename.from_os_specific(tk['path'])      # V28 : Panda3D veut des chemins « à la Unix »
        mgr = getattr(G.son, 'ETAT', {}).get('mgr')
        snd = mgr.get_sound(fn, True) if mgr is not None else builtins.loader.loadSfx(fn)
        if snd is None or snd.length() <= 0:
            raise RuntimeError('son illisible : %s' % tk['path'])
        rate = tk['rate'] if tk['path'].endswith('.wav') else 1.0
        snd.setPlayRate(rate)
        snd.setVolume(0.0)
        return snd, snd.length() / max(.5, rate), _enveloppe(tk['path'], rate)
    except Exception as ex:
        ETAT['derniere_erreur'] = str(ex)[:120]
        return None


def dire(p, texte):
    """ancienne entrée (V28) : passe maintenant par parole.py (tour de parole, distance, texte calé sur la voix)."""
    G.parole.dire(p, texte)


def _qwen(t, pid, path):
    req = urllib.request.Request(URL + '/dire', data=json.dumps(dict(persona=pid, texte=t)).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=150) as r:
        data = r.read()
    if data[:4] != b'RIFF':
        raise RuntimeError('réponse du serveur de voix inattendue')
    tmp = path + '.part'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


def _prendre(haut_seul):
    """la prochaine réplique à fabriquer : d'abord celles de la conversation ; un fil leur est réservé. L'autre fil
    fait ensuite ce qu'on prépare à l'avance, puis les bavardages : une réplique qu'on attend n'est jamais coincée
    derrière plus d'une autre."""
    while True:
        try:
            return Q_HAUT.get(timeout=.05), False
        except queue.Empty:
            pass
        if haut_seul or not BAS_LIBRE.acquire(blocking=False):
            continue
        for q_ in (Q_MOY, Q_BAS):
            try:
                return q_.get_nowait(), True
            except queue.Empty:
                pass
        BAS_LIBRE.release()
        time.sleep(.03)


def _travail(haut_seul=False):
    import asyncio
    while True:
        (prio, _, (backend, t, prm, path, t0, pr)), bas = _prendre(haut_seul)
        if path in ANNULES and DEMANDES_PRIO.get(path, 9) > 0 or path in EN_VOL or DEMANDES.get(path) == 'ok':
            if path in ANNULES:
                ANNULES.discard(path)
                DEMANDES.pop(path, None)
            if bas:
                BAS_LIBRE.release()
            continue                                  # (déjà en route par l'autre fil, ou réplique coupée)
        EN_VOL.add(path)
        try:
            if os.path.exists(path):
                DEMANDES[path] = 'ok'
                continue
            if (pr >= 3 and time.time() - t0 > 5.0 and Q_BAS.qsize() > 1) or (pr >= 2 and _conversation()) or \
                    (pr in (1, 2) and time.time() - t0 > 20.0):
                DEMANDES.pop(path, None)            # bavardage périmé : on ne fait pas attendre les autres pour lui
                continue
            if backend != ETAT['backend'] and ETAT['backend'] == 'qwen':
                raise RuntimeError('réplique d\'avant le passage aux voix hors ligne')
            tmp = path + '.part'
            if backend == 'qwen':
                try:
                    _qwen(t, prm, path)
                    ETAT['qwen_erreurs'] = 0
                except Exception:
                    # une réplique trop longue à fabriquer n'est pas une panne : on ne lâche les voix hors ligne
                    # que si le serveur ne répond vraiment plus
                    ETAT['qwen_erreurs'] += 1
                    if ETAT['qwen_erreurs'] >= 2 and ETAT['backend'] == 'qwen' and not _etat_serveur(3.0):
                        ETAT['backend'] = ETAT['secours']        # serveur planté : retour aux voix Microsoft
                        print('Voix des persos : serveur hors ligne perdu, retour aux voix Microsoft', flush=True)
                    raise
            elif backend == 'edge':
                import edge_tts
                v, deb, hau = prm
                com = edge_tts.Communicate(t, v, rate='%+d%%' % deb, pitch='%+dHz' % hau)
                asyncio.run(asyncio.wait_for(com.save(tmp), 15))     # V26 : plus jamais bloqué sur internet
                os.replace(tmp, path)
            else:
                import pyttsx3
                v, deb, hau = prm
                e = pyttsx3.init()
                e.setProperty('voice', v)
                e.setProperty('rate', 175 + deb * 2)
                e.save_to_file(t, tmp)
                e.runAndWait()
                os.replace(tmp, path)
            DEMANDES[path] = 'ok'
            ETAT['erreurs'] = 0
        except Exception as ex:
            ETAT['erreurs'] += 1
            ETAT['derniere_erreur'] = str(ex)[:120]
            DEMANDES[path] = 'echec'
        finally:
            EN_VOL.discard(path)
            if bas:
                BAS_LIBRE.release()


def maj(dt):
    """les voix elles-mêmes sont jouées par parole.py ; ici, seulement le message si internet manque."""
    if not ETAT['backend']:
        return
    if ETAT['erreurs'] >= 3 and not ETAT['prevenu'] and ETAT['backend'] != 'qwen':
        ETAT['prevenu'] = True
        G.UI.notif("Voix des persos : pas de connexion internet ? Ils restent muets pour l'instant.",
                   color_hex('#c8bfae'), 5)


def color_hex(h):
    from ursina import color
    return color.hex(h)
