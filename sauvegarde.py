# -*- coding: utf-8 -*-
"""
SAUVEGARDE (V16) : ce qui reste d'une soirée à l'autre, dans sauvegarde.json à côté du jeu.
- les compétences : XP, niveau et points de chaque arbre, rangs de chaque compétence ;
- la madness : record, titres déjà obtenus, exploits faits au moins une fois ;
- des statistiques (soirées jouées, morts, record d'ivresse, temps de jeu...).
(Les trophées de l'appart ont déjà leur fichier, trophees.json.)
Écrite toutes les 20 s si quelque chose a changé, en fin de soirée et en quittant. Écriture « atomique » : un
fichier temporaire puis on remplace, pour ne jamais laisser une sauvegarde à moitié écrite si le jeu plante.
"""
import json
import os
import time

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, 'sauvegarde.json')
VERSION = 1
G = None
STATS_DEFAUT = dict(soirees=0, morts=0, record_madness=0, record_ivresse=0, temps_total=0.0, verres=0, coups=0,
                    titres=[], exploits=[], premiere=None, derniere=None,
                    lendemain={},                    # V19 : la gueule de bois et le prénom, pour la soirée suivante
                    debloques=[], memoire={})        # V20 : ce qui est débloqué, les gens qui se souviennent
STATS = dict(STATS_DEFAUT, titres=[], exploits=[], lendemain={}, debloques=[], memoire={})
ETAT = dict(acc=0.0, sig=None, ok=False, desactive=False, t_soiree=0.0)


def init(g):
    global G
    G = g
    if '--test' in getattr(__import__('sys'), 'argv', []):
        ETAT['desactive'] = True                     # les tests ne touchent jamais la vraie sauvegarde
        return
    charger()
    import atexit
    atexit.register(sauver)                          # fenêtre fermée avec la croix : on sauvegarde quand même


def _comp():
    return G.competences


def donnees():
    C = _comp()
    s = dict(STATS)
    s['titres'] = sorted(set(STATS['titres']))
    s['exploits'] = sorted(set(STATS['exploits']))[:400]
    return dict(version=VERSION,
                competences={k: dict(v) for k, v in C.PTS.items()},
                rangs={k: v for k, v in C.RANGS.items() if v},
                stats=s)


def appliquer(d):
    C = _comp()
    for k, v in (d.get('competences') or {}).items():
        if k in C.PTS and isinstance(v, dict):
            for kk in ('xp', 'niv', 'pts', 'total'):
                if kk in v and isinstance(v[kk], (int, float)):
                    C.PTS[k][kk] = type(C.PTS[k][kk])(v[kk])
    for k, v in (d.get('rangs') or {}).items():
        if k in C.RANGS and isinstance(v, int):
            C.RANGS[k] = max(0, min(v, C.NOEUDS[k]['max']))
    st = d.get('stats') or {}
    for k, v in STATS_DEFAUT.items():
        if k in st and isinstance(st[k], type(v) if v is not None else (str, type(None))):
            STATS[k] = list(st[k]) if isinstance(v, list) else (dict(st[k]) if isinstance(v, dict) else st[k])


def charger():
    ETAT['ok'] = False
    try:
        with open(FICHIER, encoding='utf-8') as f:
            d = json.load(f)
        appliquer(d)
        ETAT['ok'] = True
    except FileNotFoundError:
        ETAT['ok'] = True
    except Exception as e:
        # sauvegarde illisible : on la met de côté (jamais effacée) et on repart de zéro
        print('Sauvegarde illisible, mise de côté :', e)
        try:
            os.replace(FICHIER, FICHIER + '.abimee')
        except Exception:
            pass
        ETAT['ok'] = True
    ETAT['sig'] = _signature()


def _signature():
    try:
        return json.dumps(donnees(), sort_keys=True)
    except Exception:
        return None


def sauver(force=False):
    if ETAT['desactive'] or not ETAT['ok']:
        return False
    sig = _signature()
    if sig is None or (sig == ETAT['sig'] and not force):
        return False
    tmp = FICHIER + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(json.dumps(donnees(), indent=1, ensure_ascii=False))
        os.replace(tmp, FICHIER)
        ETAT['sig'] = sig
        return True
    except Exception as e:
        print('Impossible de sauvegarder :', e)
        return False


def noter_madness(label, score):
    """appelé à chaque point de madness : record, titres, exploits faits au moins une fois."""
    if label:
        STATS['exploits'].append(label) if label not in STATS['exploits'] else None
    STATS['record_madness'] = max(STATS['record_madness'], int(score))
    try:
        t = G.combat.titre_madness(score)
        if t not in STATS['titres']:
            STATS['titres'].append(t)
    except Exception:
        pass


def debut_soiree():
    STATS['soirees'] += 1
    now = time.strftime('%Y-%m-%d %H:%M')
    STATS['premiere'] = STATS['premiere'] or now
    STATS['derniere'] = now
    ETAT['t_soiree'] = 0.0
    sauver()


def mort():
    STATS['morts'] += 1
    sauver(force=True)


def maj(dt):
    if ETAT['desactive']:
        return
    if G.game.get('started') and not G.game.get('paused'):
        STATS['temps_total'] += dt
        ETAT['t_soiree'] += dt
        try:
            STATS['record_ivresse'] = max(STATS['record_ivresse'], int(G.soiree.IV.etat))
        except Exception:
            pass
    ETAT['acc'] += dt
    if ETAT['acc'] >= 20.0:
        ETAT['acc'] = 0.0
        STATS['temps_total'] = round(STATS['temps_total'], 1)
        sauver()


def effacer():
    """repartir de zéro : compétences, stats (l'ancien fichier est gardé en .ancienne)."""
    C = _comp()
    for k in C.PTS:
        C.PTS[k].update(xp=0.0, niv=1, pts=0, total=0.0)
    for k in C.RANGS:
        C.RANGS[k] = 0
    STATS.clear()
    STATS.update(dict(STATS_DEFAUT, titres=[], exploits=[], lendemain={}, debloques=[], memoire={}))
    if not ETAT['desactive']:
        try:
            if os.path.exists(FICHIER):
                os.replace(FICHIER, FICHIER + '.ancienne')
        except Exception:
            pass
    ETAT['sig'] = None
    sauver(force=True)
