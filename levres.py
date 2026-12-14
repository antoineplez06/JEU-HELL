# -*- coding: utf-8 -*-
"""
V30 : LE LIP SYNC (la bouche dit vraiment les mots).
Recette (modèle JALI, Edwards et al. 2016, et les systèmes des jeux) :
  1. le texte de la phrase -> phonèmes français (règles de lecture : « ou », « on », « an », « ch », « gn », lettres
     muettes en fin de mot...) -> VISÈMES (formes de bouche : m/b/p lèvres fermées, f/v lèvre sous les dents, ch/j
     lèvres en avant, s/z dents serrées, l/t/d/n langue en haut, a ouvert, i étiré, o / ou / u arrondis...) ;
  2. les durées sont réparties sur la voix, puis recalées sur le VOLUME réel du son (alignement « DTW » : chaque
     voyelle tombe sur une bosse de la voix, chaque pause sur un silence) ;
  3. co-articulation : chaque visème commence 120 ms avant le son (150 ms pour les lèvres arrondies), tient jusqu'à
     75 % du phonème puis retombe en 120 ms ; les lèvres arrondies (ou, o, ch) « débordent » sur les voisins ;
     m/b/p doivent fermer les lèvres, f/v poser la lèvre sous les dents ; l/t/d/n/k/r ne touchent pas aux lèvres
     (elles gardent la forme des voisins) ;
  4. la mâchoire suit en plus le volume du son à chaque instant (plus fort = plus ouvert, silence = fermé).
Sortie : une piste à 100 images/s des canaux de la bouche (visage.py), échantillonnée par expressions.py.
"""
import math
import re
import unicodedata

import numpy as np

import visage as VS

CANAUX = [VS.C_MACHOIRE, VS.C_ETIRE, VS.C_AVANCE, VS.C_ENTONNOIR, VS.C_SERRE, VS.C_RENTRE, VS.C_MORD, VS.C_ECARTE,
          VS.C_LANGUE_HAUT]
_K = {c: i for i, c in enumerate(CANAUX)}
FPS = 100.0

#          mâchoire, étire, avance, entonnoir, serre, rentre, mord, écarte, langue en haut
VIS = {
    'X': (.04, 0, 0, 0, .05, 0, 0, 0, 0),
    'M': (.03, 0, 0, 0, 1.0, .1, 0, 0, 0),
    'F': (.07, 0, 0, 0, 0, 0, 1.0, .25, 0),
    'CH': (.08, 0, .85, .7, 0, 0, 0, .55, 0),
    'S': (.05, .35, 0, 0, 0, 0, 0, .5, 0),
    'T': (.16, 0, 0, 0, 0, 0, 0, 0, 1.0),
    'K': (.2, 0, 0, 0, 0, 0, 0, 0, 0),
    'A': (.72, .12, 0, 0, 0, 0, 0, 0, 0),
    'E': (.42, .45, 0, 0, 0, 0, 0, 0, 0),
    'I': (.14, .8, 0, 0, 0, 0, 0, .35, 0),
    'O': (.42, -.5, .55, .45, 0, 0, 0, 0, 0),
    'U': (.12, -.95, 1.0, .25, 0, 0, 0, 0, 0),
    'EU': (.28, -.45, .5, .3, 0, 0, 0, 0, 0),
    'AN': (.55, -.12, .2, 0, 0, 0, 0, 0, 0),
    'ON': (.3, -.65, .75, .35, 0, 0, 0, 0, 0),
    'IN': (.38, .35, 0, 0, 0, 0, 0, 0, 0),
}
VOYELLES_V = {'A', 'E', 'I', 'O', 'U', 'EU', 'AN', 'ON', 'IN'}
ARRONDIS = {'CH', 'O', 'U', 'EU', 'ON'}               # lèvres qui débordent sur les voisins
LANGUE_SEULE = {'T', 'K'}                             # pas d'effet sur les lèvres
FERMANTS = {'M', 'F'}                                 # doivent fermer / poser les lèvres
SIFFLANTES = {'S', 'CH'}
ENERGIE = {'A': .95, 'E': .9, 'I': .85, 'O': .9, 'U': .8, 'EU': .85, 'AN': .9, 'ON': .85, 'IN': .85, 'M': .45,
           'T': .35, 'K': .35, 'S': .3, 'CH': .35, 'F': .25, 'X': 0.0}
MOTS_OUTILS = {'le', 'la', 'les', 'de', 'du', 'des', 'un', 'une', 'et', 'a', 'à', 'je', 'tu', 'il', 'elle', 'on', 'ce',
               'que', 'qui', 'ne', 'me', 'te', 'se', 'en', 'y', 'au', 'aux', 'mon', 'ton', 'son', 'ma', 'ta', 'sa', 'j',
               'l', 'd', 'c', 'qu', 'n', 's', 't', 'm'}
_VOY = set('aeiouyàâäéèêëîïôöùûüœ')


def _sans_accent(c):
    return unicodedata.normalize('NFD', c)[0]


SPECIAUX = {'est': ['E'], 'es': ['E'], 'et': ['E'], 'les': ['T', 'E'], 'des': ['T', 'E'], 'mes': ['M', 'E'],
            'tes': ['T', 'E'], 'ses': ['S', 'E'], 'ces': ['S', 'E'], 'eh': ['E'], 'oh': ['O'], 'ah': ['A'],
            'ouais': ['U', 'E'], 'mdr': ['E', 'M', 'T', 'E', 'K'], 'ptdr': ['M', 'E', 'T', 'E', 'T', 'E', 'K'],
            'pas': ['M', 'A'], 'mais': ['M', 'E'], 'vous': ['F', 'U'], 'nous': ['T', 'U'], 'tout': ['T', 'U'],
            'trop': ['T', 'K', 'O'], 'beaucoup': ['M', 'O', 'K', 'U'], 'monsieur': ['M', 'EU', 'S', 'I', 'EU'],
            'femme': ['F', 'A', 'M'], 'oui': ['U', 'I'], 'aime': ['E', 'M'], 'fils': ['F', 'I', 'S'],
            'plus': ['M', 'T', 'U'], 'sept': ['S', 'E', 'T'], 'huit': ['U', 'I', 'T'], 'dix': ['T', 'I', 'S'],
            'six': ['S', 'I', 'S'], 'ok': ['O', 'K', 'E'], 'wesh': ['U', 'E', 'CH'], 'gars': ['K', 'A'],
            'meuf': ['M', 'EU', 'F'], 'frère': ['F', 'K', 'E', 'K'], 'frérot': ['F', 'K', 'E', 'K', 'O']}


def _mot(w):
    if w in SPECIAUX:
        return list(SPECIAUX[w])
    """un mot -> liste de visèmes (règles de lecture du français, simplifiées : les visèmes regroupent déjà
    beaucoup de sons, une petite erreur ne se voit pas)."""
    out = []
    n = len(w)
    i = 0

    def voy(j):
        return 0 <= j < n and w[j] in _VOY

    while i < n:
        c = w[i]
        r = w[i:]
        nxt = w[i + 1] if i + 1 < n else ''
        if c == 'h':
            i += 1
            continue
        if r.startswith('eau'):
            out.append('O'); i += 3; continue
        if r.startswith(('oin',)) and not voy(i + 3):
            out += ['U', 'IN']; i += 3; continue
        if r.startswith(('oi', 'oî', 'oy')):
            out += ['U', 'A']; i += 2; continue
        if r.startswith(('ou', 'où', 'oû')):
            out.append('U'); i += 2; continue
        if r.startswith('au'):
            out.append('O'); i += 2; continue
        if r.startswith(('ain', 'ein', 'aim', 'eim')) and not voy(i + 3) and w[i + 3:i + 4] not in ('n', 'm'):
            out.append('IN'); i += 3; continue
        if r.startswith(('ai', 'ei', 'aî', 'ay')):
            out.append('E'); i += 2; continue
        if r.startswith(('eu', 'œu')):
            out.append('EU'); i += 2; continue
        if r.startswith('œ'):
            out.append('EU'); i += 1; continue
        if r.startswith(('ien',)) and not voy(i + 3) and w[i + 3:i + 4] not in ('n', 'm'):
            out += ['I', 'IN']; i += 3; continue
        if c in 'ae' and nxt in ('n', 'm') and not voy(i + 2) and w[i + 2:i + 3] not in ('n', 'm'):
            out.append('AN'); i += 2; continue
        if c == 'o' and nxt in ('n', 'm') and not voy(i + 2) and w[i + 2:i + 3] not in ('n', 'm'):
            out.append('ON'); i += 2; continue
        if c in 'iyu' and nxt in ('n', 'm') and not voy(i + 2) and w[i + 2:i + 3] not in ('n', 'm'):
            out.append('IN'); i += 2; continue
        if r.startswith('tion'):
            out += ['S', 'I', 'ON']; i += 4; continue
        if r.startswith('gn'):
            out += ['T', 'I']; i += 2; continue
        if r.startswith('ch') or r.startswith('sh'):
            out.append('CH'); i += 2; continue
        if r.startswith('ph'):
            out.append('F'); i += 2; continue
        if r.startswith('qu'):
            out.append('K'); i += 2; continue
        if r.startswith('gu') and w[i + 2:i + 3] in ('e', 'i', 'é', 'è', 'ê'):
            out.append('K'); i += 2; continue
        if r.startswith('ill') and i > 0:
            out.append('I'); i += 3; continue
        if c in 'gc' and nxt in ('e', 'i', 'y', 'é', 'è', 'ê'):
            out.append('CH' if c == 'g' else 'S'); i += 1; continue
        if c == 'ç':
            out.append('S'); i += 1; continue
        # fins de mots muettes
        fin = i == n - 1
        if fin and c in 'stdxzp' and n > 1:
            i += 1
            continue
        if c == 'e' and fin and n > 2:
            i += 1
            continue
        if c == 'e' and n > 2 and w[i:] in ('es', 'ent') and i > 0 and not voy(i - 1):
            break
        if c == 'e' and i == n - 2 and nxt in 'rz' and n > 2:
            out.append('E'); i += 2; continue
        if c == 'e' and i + 2 < n and not voy(i + 1) and not voy(i + 2) and w[i + 1] == w[i + 2]:
            out.append('E'); i += 1; continue
        if c in 'aàâä':
            out.append('A')
        elif c in 'éèêë':
            out.append('E')
        elif c == 'e':
            out.append('EU')
        elif c in 'iîïy':
            out.append('I')
        elif c in 'oôö':
            out.append('O')
        elif c in 'uûùü':
            out.append('U')
        elif c in 'pbm':
            out.append('M')
        elif c in 'fvw':
            out.append('F')
        elif c in 'jg' and c == 'j':
            out.append('CH')
        elif c in 'sz':
            out.append('S')
        elif c == 'x':
            out += ['K', 'S']
        elif c in 'tdnl':
            out.append('T')
        elif c in 'kcgqr':
            out.append('K')
        i += 1
    # deux consonnes identiques collées : une seule
    res = []
    for v in out:
        if res and res[-1] == v and v not in VOYELLES_V:
            continue
        res.append(v)
    return res


def phonemes(texte):
    """texte -> [(visème, poids de durée, amplitude, énergie)]."""
    t = texte.lower().replace('’', "'")
    t = re.sub(r'\*[^*]*\*', ' ', t)                      # les actions entre astérisques ne se disent pas
    morceaux = re.findall(r"[a-zàâäéèêëîïôöùûüçœ]+|[,;:]|[.!?…]+|\d+", t)
    out = []
    for k, m in enumerate(morceaux):
        if m in (',', ';', ':'):
            out.append(['X', 1.6, 0.0])
            continue
        if m[0] in '.!?…':
            out.append(['X', 2.4, 0.0])
            continue
        if m.isdigit():
            vs = ['A', 'T', 'E'] * max(1, len(m))
        else:
            vs = _mot(m)
        amp = .5 if m in MOTS_OUTILS else .78
        for v in vs:
            if v in VOYELLES_V:
                out.append([v, 1.05 if v in ('AN', 'ON', 'IN') else .95, amp])
            else:
                out.append([v, .78 if v in SIFFLANTES else .62, amp])
    # accent de fin de groupe (français) : la dernière voyelle avant une pause est plus longue et plus forte
    for i in range(len(out)):
        if out[i][0] in VOYELLES_V:
            j = i + 1
            while j < len(out) and out[j][0] not in VOYELLES_V and out[j][0] != 'X':
                j += 1
            if j >= len(out) or out[j][0] == 'X':
                out[i][1] *= 1.45
                out[i][2] = 1.0
    return [(v, d, a, ENERGIE[v] * (.6 + .4 * a)) for v, d, a in out]


# ------------------------------------------------------------------------------------------------ calage sur la voix
def _dtw(p, e, bande):
    """chemin d'alignement (DTW) entre l'énergie prévue p et le volume réel e -> pour chaque i, le j aligné."""
    n, m = len(p), len(e)
    D = np.full((n + 1, m + 1), np.inf)
    D[0, 0] = 0.0
    C = np.abs(p[:, None] - e[None, :])
    for i in range(1, n + 1):
        jc = i * m / n
        j0, j1 = max(1, int(jc - bande)), min(m, int(jc + bande) + 1)
        row = D[i]
        prev = D[i - 1]
        for j in range(j0, j1 + 1):
            a = prev[j - 1]
            b = prev[j]
            c = row[j - 1]
            mn = a if a < b else b
            if c < mn:
                mn = c
            row[j] = C[i - 1, j - 1] + mn
    i, j = n, m
    carte = np.zeros(n)
    while i > 0 and j > 0:
        carte[i - 1] = j - 1
        a, b, c = D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]
        if a <= b and a <= c:
            i, j = i - 1, j - 1
        elif b <= c:
            i -= 1
        else:
            j -= 1
    return carte


def _temps(ph, duree, env):
    """débuts et fins des phonèmes (s) sur la durée de la voix ; recalés sur le volume si on l'a."""
    if not ph:
        return np.zeros(0), np.zeros(0)
    w = np.array([d for _, d, _, _ in ph])
    t0, t1 = .04, max(.1, duree - .04)
    if env is not None and len(env) > 4:
        e = np.asarray(env, float)
        voix = np.where(e > .12)[0]
        if len(voix) > 2:
            t0 = max(0.0, voix[0] / 40.0 - .02)
            t1 = min(duree, (voix[-1] + 1) / 40.0)
    # les pauses du début et de la fin ne comptent pas dans la voix
    debut = np.concatenate([[0.0], np.cumsum(w)[:-1]]) / w.sum()
    fin = np.cumsum(w) / w.sum()
    s = t0 + debut * (t1 - t0)
    f = t0 + fin * (t1 - t0)
    if env is not None and len(env) > 8 and len(ph) > 2:
        try:
            e = np.asarray(env, float)
            i0, i1 = int(t0 * 40), max(int(t0 * 40) + 4, int(t1 * 40))
            ee = e[i0:i1]
            m = len(ee)
            pt = np.linspace(0, 1, m)
            en = np.array([x for _, _, _, x in ph])
            pr = np.zeros(m)
            for k in range(len(ph)):
                a, b = int(debut[k] * m), max(int(debut[k] * m) + 1, int(fin[k] * m))
                pr[a:b] = en[k]
            pr = np.convolve(pr, np.ones(3) / 3, 'same')
            if ee.max() > 1e-3:
                ee = ee / np.percentile(ee, 92)
            # (optimisation : alignement calculé à 20 images/s, puis ramené à 40)
            pr2, ee2 = pr[::2], np.clip(ee, 0, 1.2)[::2]
            carte = _dtw(pr2, ee2, max(3, int(len(ee2) * .22))) * 2.0
            carte = np.interp(np.arange(m) / 2.0, np.arange(len(carte)), carte)
            carte = np.maximum.accumulate(np.clip(carte, 0, m - 1))
            ta = (i0 + carte) / 40.0
            def warp(x):
                return np.interp(x * (m - 1), np.arange(m), ta)
            s = warp(debut)
            f = np.maximum(s + .03, warp(fin))
        except Exception:
            pass
    return s, f


_CACHE = {}


def piste(texte, duree, env=None):
    """la piste des canaux de la bouche (n, len(CANAUX)) à 100 im/s, + l'énergie prévue (pour les textes sans voix)
    et les accents (pour les sourcils)."""
    cle = (texte, round(duree, 2), None if env is None else (len(env), float(np.sum(env))))
    if cle in _CACHE:
        return _CACHE[cle]
    ph = phonemes(texte)
    n = max(2, int(duree * FPS) + 2)
    out = np.zeros((n, len(CANAUX)))
    acc = np.zeros(n)
    ener = np.zeros(n)
    if ph:
        s, f = _temps(ph, duree, env)
        t = np.arange(n) / FPS
        num = np.zeros((n, len(CANAUX)))
        den = np.zeros((n, len(CANAUX)))
        for k, (v, d, a, en) in enumerate(ph):
            tg = np.array(VIS[v], float)
            on = .15 if v in ARRONDIS else .12
            off = on
            dur = max(.03, f[k] - s[k])
            apex_fin = s[k] + .75 * dur
            if v == 'X':
                on, off = .1, .14
            w = np.clip((t - (s[k] - on)) / on, 0, 1)
            w = w * w * (3 - 2 * w)
            w2 = np.clip(1 - (t - apex_fin) / off, 0, 1)
            w2 = w2 * w2 * (3 - 2 * w2)
            w = np.minimum(w, np.where(t > apex_fin, w2, 1.0))
            if not w.any():
                continue
            # dominance par canal : lèvres fermées / sous les dents > arrondis > le reste ; la langue seule ne vote
            # pas pour les lèvres
            dl = 6.0 if v in FERMANTS else 2.6 if v in ARRONDIS else 1.6 if v in SIFFLANTES else .8 if v == 'X' else \
                0.0 if v in LANGUE_SEULE else 1.0
            dom = np.full(len(CANAUX), dl)
            dom[_K[VS.C_MACHOIRE]] = (3.0 if v in FERMANTS else .7 if v in LANGUE_SEULE else 1.0)
            dom[_K[VS.C_LANGUE_HAUT]] = 1.0 if v == 'T' else .35
            amp = np.ones(len(CANAUX))
            amp[_K[VS.C_MACHOIRE]] = .62 + .45 * a if v in VOYELLES_V else 1.0
            ww = w[:, None] * dom[None, :]
            num += ww * (tg * amp)[None, :]
            den += ww
            if v in VOYELLES_V and a >= .99:
                acc += np.exp(-((t - (s[k] + .3 * dur)) / .09) ** 2)
            ener += w * en
        out = np.where(den > 1e-4, num / np.maximum(den, 1e-6), 0.0)
        out[:, _K[VS.C_MACHOIRE]] = np.where(den[:, _K[VS.C_MACHOIRE]] > 1e-4, out[:, _K[VS.C_MACHOIRE]], .04)
        # m/b/p : les lèvres se ferment même si la voyelle d'à côté est ouverte (elles se pincent un peu plus)
    r = (out, np.clip(ener, 0, 1), np.clip(acc, 0, 1))
    if len(_CACHE) > 400:
        _CACHE.clear()
    _CACHE[cle] = r
    return r


def echantillon(pst, t, env_now=None, env_ref=1.0):
    """les canaux de la bouche à l'instant t (s depuis le début de la phrase) -> dict canal -> valeur, accent."""
    out, ener, acc = pst
    i = t * FPS
    i0 = int(max(0, min(len(out) - 1, math.floor(i))))
    i1 = min(len(out) - 1, i0 + 1)
    f = min(1.0, max(0.0, i - i0))
    v = out[i0] * (1 - f) + out[i1] * f
    if env_now is None:
        e = float(ener[i0])
    else:
        e = min(1.3, env_now / max(.05, env_ref))
    res = {c: float(v[k]) for k, c in enumerate(CANAUX)}
    # la mâchoire suit le volume de la voix (JALI : plus fort = plus ouvert ; silence = fermé)
    j = res[VS.C_MACHOIRE]
    res[VS.C_MACHOIRE] = j * (.42 + .78 * e) if e > .06 else min(j, .05)
    return res, float(acc[i0])
