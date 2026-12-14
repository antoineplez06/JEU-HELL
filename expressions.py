# -*- coding: utf-8 -*-
"""
EXPRESSIONS DES VISAGES (V30 : visage articulé, voir visage.py).
Chaque perso a une humeur (joie, rire, colère, cri, surprise, tristesse, dégoût, peur, ivresse, blasé, séduit,
méfiant, douleur, KO...) décrite en UNITÉS D'ACTION (FACS d'Ekman : AU1 sourcil intérieur, AU4 froncer, AU6 joues,
AU12 coins de la bouche, AU9 nez plissé, AU10 lèvre relevée, AU26 mâchoire...) ; par-dessus :
  - le regard (saccades, il te regarde quand il te parle), les paupières qui suivent le regard, les clignements
    (fermeture rapide, réouverture plus lente, comme les vrais) ;
  - la PAROLE : la bouche articule les mots (levres.py : visèmes français calés sur la voix et son volume), les
    sourcils se lèvent sur les syllabes accentuées et à la fin des questions ;
  - les GESTES qui touchent le visage, image par image : tirer sur la clope (lèvres pincées sur le filtre, joues
    creusées, on garde, puis on souffle en « o »), boire au goulot, croquer et mâcher, avaler un cachet, sortir la
    langue, caler un snus, renifler une trace (narine bouchée, narine ouverte qui aspire, nez plissé, yeux fermés,
    la tête qui remonte) ;
  - les PRODUITS : taz (pupilles dilatées, mâchoire serrée qui grince, « gurning », lèvres mordues, langue qui
    humecte les lèvres sèches, nystagmus à forte dose ; chewing-gum mâché à toute vitesse, bouche ouverte), coke
    (pupilles, reniflements qui reviennent, poudre sous la narine, on se frotte le nez), alcool, joint (yeux
    rouges), descente (cernes), poppers, snus (lèvre gonflée).
Tout est lissé, et les persos loin sont mis à jour moins souvent.
"""
import math
import random

import numpy as np

import visage as VS
import levres as LV

G = None
rng = random.Random(77)
C = VS.CANAL
NE = VS.NB_EXPR


def _v(**kw):
    e = np.zeros(NE)
    for k, x in kw.items():
        if k.endswith('_'):                      # symétrique : sint_ -> sint_g et sint_d
            e[C[k + 'g']] = x
            e[C[k + 'd']] = x
        else:
            e[C[k]] = x
    return e


HUMEURS = {
    'neutre': _v(coin_=.06),
    'joie': _v(coin_=.8, joue_=.55, paupb_=.25, ecarte=.18, machoire=.05, sint_=.1, levre_inf=.1),
    'rire': _v(coin_=1.0, joue_=1.0, paupb_=.55, paup_=.22, machoire=.45, levre_sup=.3, levre_inf=.35, sint_=.25,
               sext_=.2, ecarte=.4),
    'colere': _v(sint_=-1.0, fronce=1.0, paup_=-.15, paupb_=.45, serre=.6, narines=.5, coin_=-.25, levre_inf=-.35,
                 serre_dents=.4, sext_=.1),
    'cri': _v(sint_=-.8, fronce=1.0, machoire=.88, levre_sup=.6, levre_inf=.45, etire=.4, narines=.8, paup_=-.1),
    'surprise': _v(sint_=1.0, sext_=1.0, paup_=-.4, machoire=.42, ecarte=.3),
    'triste': _v(sint_=1.0, sext_=-.3, fronce=.4, coin_=-.75, levre_inf=-.45, paup_=.25),
    'degout': _v(nez=1.0, levre_sup=.75, sint_=-.5, fronce=.5, coin_=-.45, levre_inf=-.3, paupb_=.45, narines=-.2,
                 bouche_x=.1),
    'ivre': _v(paup_=.55, coin_g=.5, coin_d=.2, machoire=.1, sint_=.2, sext_=-.1, bouche_x=.15, ecarte=.15),
    'blase': _v(paup_=.4, sext_=-.2, coin_=-.1, coin_d=.15, serre=.2),
    'seduit': _v(coin_g=.55, coin_d=.35, joue_=.3, paup_=.22, sext_=.25, paupb_=.2, bouche_x=.05),
    'mefiant': _v(sint_=-.45, fronce=.45, paupb_=.5, paup_=.2, serre=.3, coin_=-.15, bouche_x=-.1),
    'peur': _v(sint_=1.0, sext_=.6, fronce=.6, paup_=-.4, etire=.75, machoire=.3, ecarte=.4),
    'ko': _v(paup_=1.0, machoire=.3, coin_=-.2),
    'concentre': _v(fronce=.3, sint_=-.25, paupb_=.3, serre=.35),
    'douleur': _v(fronce=1.0, sint_=-.6, paup_=.6, paupb_=.6, etire=.7, levre_sup=.5, serre_dents=.6, ecarte=.7,
                  joue_=.5),
    'mepris': _v(coin_d=.55, bouche_x=.3, paup_=.25, sext_d=.2),
    'selfie': _v(coin_=1.0, joue_=.8, paupb_=.4, ecarte=.6, levre_sup=.2, sint_=.3, sext_=.3),
}
for _k in HUMEURS:
    HUMEURS[_k][C['paup_g']] += 0.0
GESTE_HUMEUR = {'crie': 'cri', 'crie_joie': 'rire', 'choc': 'surprise', 'degout': 'degout', 'insulte': 'colere',
                'drague': 'seduit', 'pointe_rire': 'rire', 'applaudit': 'joie', 'trinque': 'joie', 'salut': 'joie',
                'reflechit': 'concentre', 'photo': 'selfie', 'selfie': 'selfie', 'selfie_g': 'selfie',
                'planque': 'mefiant', 'fouille': 'concentre', 'poignee': 'joie', 'boire': 'concentre',
                'culsec': 'concentre', 'roule': 'concentre', 'snus_boite': 'concentre', 'raconte': 'joie',
                'declame': 'surprise', 'pique': 'colere'}
_ACC = [0.0]
_A_CALC = []
_TICK = [0]

# vitesse de lissage par canal (par seconde) : la bouche qui parle suit tout de suite, les sourcils vite, les yeux
# très vite, les pupilles lentement, les détails d'état très lentement
VIT = np.full(NE, 11.0)
for _n in ('machoire', 'etire', 'avance', 'entonnoir', 'serre', 'rentre', 'mord', 'ecarte', 'langue_haut', 'langue',
           'langue_x', 'mach_x', 'masseter', 'gonfle_g', 'gonfle_d', 'narines', 'nez', 'levre_sup', 'levre_inf',
           'gum_x', 'mach_av'):
    VIT[C[_n]] = 32.0
VIT[C['regx']] = VIT[C['regy']] = 24.0
VIT[C['pupille']] = 1.3
VIT[C['snus']] = 3.0
VIT[C['poudre']] = 4.0
VIT[C['veines']] = .5
VIT[C['cernes']] = .3
VIT[C['gum']] = 6.0
VIT[C['paup_g']] = VIT[C['paup_d']] = 18.0
MOUTH = [C[n] for n in ('machoire', 'etire', 'avance', 'entonnoir', 'serre', 'rentre', 'mord', 'ecarte', 'langue_haut')]


def init(g):
    global G
    G = g


def humeur(p, nom, duree=2.5):
    """impose une humeur pendant un moment (événements, dialogues, réactions)."""
    p._hum_force, p._hum_t = nom, duree


def sur_dire(p, txt):
    """l'humeur suit ce que le perso dit."""
    t = txt.strip()
    lo = t.lower()
    lettres = [c for c in t if c.isalpha()]
    maj = len(lettres) > 6 and sum(c.isupper() for c in lettres) > .7 * len(lettres)
    if any(w in lo for w in ('haha', 'hihi', 'mdr', 'ptdr', 'lol')):
        humeur(p, 'rire', 2.2)
    elif '?!' in t or '!?' in t or lo.startswith(('quoi', 'hein', 'oh non', 'attends')):
        humeur(p, 'surprise', 1.8)
    elif any(w in lo for w in ('beurk', 'tu pues', 'odeur', 'dégueu', 'vomi', 'pue')):
        humeur(p, 'degout', 2.5)
    elif maj and '!' in t:
        humeur(p, 'cri', 1.8)
    elif any(w in lo for w in ('dégage', 'casse-toi', 'retire', 'répète', 'connard', 'bouffon', 'je vais te')):
        humeur(p, 'colere', 2.8)
    elif any(w in lo for w in ('merci', 'génial', 'trop bien', 'je t\'aime', 'bravo', 'super', 'magnifique', 'santé')):
        humeur(p, 'joie', 2.5)
    elif lo.startswith('...') or any(w in lo for w in ('pleure', 'triste', 'seul', 'snif', 'personne ne')):
        humeur(p, 'triste', 2.8)
    p._parle_t = min(4.0, .35 + len(t) * .055)
    p._question = t.rstrip().endswith('?')


# ---------------------------------------------------------------------------------------------- événements
def apres_trace(p, reussie=True):
    """V30 : juste après une trace de coke : poudre sous la narine, puis reniflements pendant un moment."""
    p._snif_reste = 95.0
    p._snif_t = rng.uniform(1.8, 3.0)
    p._poudre_t = 70.0 if not reussie else rng.uniform(25.0, 60.0)
    p._larmes_t = 2.0


def apres_poppers(p):
    p._snif_reste = max(getattr(p, '_snif_reste', 0.0), 12.0)
    p._snif_t = rng.uniform(1.0, 2.0)


def _repos(p):
    """visage au repos selon le caractère."""
    h = getattr(p, '_hum_repos', None)
    if h is None:
        ind = getattr(p, 'ind', None)
        h = 'neutre'
        if ind is not None:
            tr = set(ind.get('traits', ()))
            arch = ind.get('arch', '')
            if tr & {'Râleur', 'Snob'}:
                h = 'blase'
            elif tr & {'Parano', 'Complotiste'}:
                h = 'mefiant'
            elif tr & {'Fêtard', 'Généreux'} or arch in ('teufeur', 'touriste'):
                h = 'joie'
            elif tr & {'Timide'}:
                h = 'triste' if rng.random() < .3 else 'neutre'
        if getattr(p, 'role', '') in ('videur', 'flic'):
            h = 'mefiant'
        p._hum_repos = h
    return h


def _cible(p, j):
    if p.etat != 'ok':
        return 'ko'
    f = getattr(p, '_hum_force', None)
    if f is not None and p._hum_t > 0:
        return f
    g = p.geste or getattr(p, 'geste_force', None)
    if g == 'sursaut':
        return 'surprise'
    if g in GESTE_HUMEUR:
        return GESTE_HUMEUR[g]
    try:
        if G.combat.en_bagarre(p) or getattr(p, 'poursuit', False):
            return 'colere'
    except Exception:
        pass
    pose = getattr(p, '_pose_vue', '')
    if pose == 'vomi':
        return 'degout'
    if pose.startswith('danse') or g == 'danse_ivre':
        return 'rire' if (int(p.graine * 10) % 3 == 0) else 'joie'
    if getattr(p, 'ivre', 0.0) > .6:
        return 'ivre'
    gr = getattr(p, 'groupe', None)
    if gr is not None:
        try:
            if G.gens.GROUPES[gr]['hostile'] and math.hypot(j.x - p.x, j.z - p.z) < 7:
                return 'mefiant'
        except Exception:
            pass
    ind = getattr(p, 'ind', None)
    if ind is not None and math.hypot(j.x - p.x, j.z - p.z) < 3.5:
        if ind.get('crush', 0) > 0:
            return 'seduit'
        if ind.get('relation', 0) <= -2:
            return 'mefiant'
        if ind.get('relation', 0) >= 3:
            return 'joie'
    return _repos(p)


def _cible_joueur(j):
    if j.etat != 'ok':
        return 'ko'
    f = getattr(j, '_hum_force', None)
    if f is not None and j._hum_t > 0:
        return f
    g = j.geste
    if g in GESTE_HUMEUR:
        return GESTE_HUMEUR[g]
    try:
        bac = G.soiree.IV.bac
    except Exception:
        bac = 0.0
    try:
        if G.taz.phase() == 'plateau' and G.taz.k_effet() > .3:
            return 'joie'                                # V15 : en pétard, il rayonne
        if G.taz.phase() == 'descente' and G.taz.k_effet() < .45:
            return 'triste'
    except Exception:
        pass
    if bac > 1.6:
        return 'ivre'
    if G.JS.get('danse'):
        return 'joie'
    return 'neutre'


# ---------------------------------------------------------------------------------------------- le regard (V14)
_RX, _RY = 1 / math.radians(32), 1 / math.radians(24)


def _vers(p, cible):
    """angles du regard (de -1 à 1) pour regarder le point cible, ou None s'il est derrière.
    (en Python pur : bien plus rapide que numpy pour des vecteurs de 3)"""
    o = p.corps.o
    X = G.MONDE.X
    T, H = X[o + 1].tolist(), X[o + 2].tolist()          # torse, tête
    eg, ed = X[o + 3].tolist(), X[o + 4].tolist()         # épaules
    ux, uy, uz = H[0] - T[0], H[1] - T[1], H[2] - T[2]
    n = math.sqrt(ux * ux + uy * uy + uz * uz) or 1e-6
    ux, uy, uz = ux / n, uy / n, uz / n
    rx, ry, rz = ed[0] - eg[0], ed[1] - eg[1], ed[2] - eg[2]
    k = rx * ux + ry * uy + rz * uz
    rx, ry, rz = rx - ux * k, ry - uy * k, rz - uz * k
    n = math.sqrt(rx * rx + ry * ry + rz * rz) or 1e-6
    rx, ry, rz = rx / n, ry / n, rz / n
    fx, fy, fz = ry * uz - rz * uy, rz * ux - rx * uz, rx * uy - ry * ux
    e = .08 * p.taille
    dx, dy, dz = cible[0] - (H[0] + fx * e), cible[1] - (H[1] + fy * e), cible[2] - (H[2] + fz * e)
    df = dx * fx + dy * fy + dz * fz
    if df < .05:
        return None
    dr = dx * rx + dy * ry + dz * rz
    gx = math.atan2(dr, df) * _RX
    gy = math.atan2(dx * ux + dy * uy + dz * uz, math.hypot(df, dr)) * _RY
    return max(-1.0, min(1.0, gx)), max(-1.0, min(1.0, gy))


def _tete_de(q):
    return G.MONDE.X[q.corps.o + 2].tolist()


def _regard(p, j, dt, joueur=False):
    """où regarde le perso : dans les yeux (la caméra) quand il te parle, toi quand tu passes, celui qui parle
    dans son groupe, ses mains quand il roule ou boit... avec des petites saccades comme de vrais yeux."""
    from ursina import camera
    cam = camera.world_position
    cam = (cam[0], cam[1], cam[2])
    p._reg_t = getattr(p, '_reg_t', 0.0) - dt
    p._sacc_t = getattr(p, '_sacc_t', 0.0) - dt
    if p._sacc_t <= 0:
        p._sacc_t = rng.uniform(.35, 1.6)
        p._sacc = (rng.uniform(-.16, .16), rng.uniform(-.1, .1))
    sx, sy = getattr(p, '_sacc', (0.0, 0.0))
    if p.etat != 'ok':
        return 0.0, -.3
    if not joueur:                                     # au-delà de 12 m on ne voit pas où vont les yeux
        cp = G.cam_pivot.position
        if abs(p.x - cp[0]) + abs(p.z - cp[2]) > 14:
            return sx, sy
    cible = None
    try:
        dlg = G.UI.ouvert and getattr(G.UI, 'page', '') == 'dialogue' and G.dialogues.ETAT.get('avec') is not None
    except Exception:
        dlg = False
    if joueur:
        if dlg:
            q = G.dialogues.ETAT['avec']
            cible = _tete_de(q)
        else:
            for q in G.NPCS:                       # quelqu'un qui parle tout près : on le regarde
                if q.bul and q.actif and abs(q.x - p.x) + abs(q.z - p.z) < 5:
                    cible = _tete_de(q)
                    break
            if cible is None:
                fw = camera.forward
                H = _tete_de(p)
                cible = (H[0] + fw[0] * 8, H[1] + fw[1] * 8, H[2] + fw[2] * 8)
        g = _vers(p, cible)
        if g is None:
            return sx * .5, sy * .5
        return g[0] + sx * .4, g[1] + sy * .4
    if dlg and G.dialogues.ETAT.get('avec') is p:
        cible = cam                                # il te parle : il regarde la caméra (toi)
        sx, sy = sx * .25, sy * .25
    else:
        dj = math.hypot(j.x - p.x, j.z - p.z)
        ind = getattr(p, 'ind', None) or {}
        timide = 'Timide' in ind.get('traits', ())
        hostile = ind.get('relation', 0) <= -2 or getattr(p, 'poursuit', False)
        if p._reg_t <= 0:
            # on te regarde un moment, puis on détourne le regard (plus longtemps si hostile, moins si timide)
            if dj < 7 and not getattr(p, '_reg_toi', False) and rng.random() < (.35 if timide else .75):
                p._reg_toi = True
                p._reg_t = rng.uniform(.8, 1.6) if timide else rng.uniform(1.6, 4.0) * (1.8 if hostile else 1.0)
            else:
                p._reg_toi = False
                p._reg_t = rng.uniform(1.5, 4.5)
        if getattr(p, '_reg_toi', False) and dj < 8:
            cible = _tete_de(j)
            if dj < 3.5 and G.CFG.get('premiere_personne'):
                cible = cam
        else:
            gr = getattr(p, 'groupe', None)
            if gr is not None:
                try:
                    for q in G.gens.GROUPES[gr]['membres']:
                        if q is not p and q.bul:
                            cible = _tete_de(q)
                            break
                except Exception:
                    pass
            if cible is None and getattr(p, 'scene', None) is not None:
                for q in p.scene['m']:
                    if q is not p:
                        cible = _tete_de(q)
                        break
    if cible is None:
        if (p.geste or getattr(p, 'geste_force', None)) in ('mobile', 'roule', 'telephone'):
            return sx * .3, -.85
        if getattr(p, 'ivre', 0.0) > .6:
            return math.sin(p.t * .7 + p.graine) * .5, math.sin(p.t * .5) * .3 - .2
        return sx, sy
    g = _vers(p, cible)
    if g is None:
        return sx, sy
    return g[0] + sx * .3, g[1] + sy * .3


# ---------------------------------------------------------------------------------------------- la parole (lip sync)
def _parole(p):
    """(canaux de la bouche, accent) de ce qu'il est en train de dire, ou None."""
    pr = getattr(p, '_parole', None)
    if pr is None:
        return None
    txt, t0, dur, env, ref = pr
    try:
        now = G.parole.ETAT['t']
    except Exception:
        return None
    t = now - t0
    if t < -.15 or t > dur + .2:
        return None
    pst = LV.piste(txt, dur, env)
    e = None
    if env is not None:
        i = int(t * 40.0)
        e = float(env[i]) if 0 <= i < len(env) else 0.0
    return LV.echantillon(pst, max(0.0, t), e, ref)


def _ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _bosse(a, b, c, d, x):
    """0 avant a, monte jusqu'à b, tient jusqu'à c, redescend jusqu'à d."""
    return _ss(a, b, x) * (1.0 - _ss(c, d, x))


def _met(tgt, k, **kw):
    """mélange vers des valeurs (k : 0 rien .. 1 remplace)."""
    if k <= 0:
        return
    for n, x in kw.items():
        if n.endswith('_'):
            for s in ('g', 'd'):
                i = C[n + s]
                tgt[i] += (x - tgt[i]) * k
        else:
            i = C[n]
            tgt[i] += (x - tgt[i]) * k


def _ajoute(tgt, k, **kw):
    for n, x in kw.items():
        if n.endswith('_'):
            tgt[C[n + 'g']] += x * k
            tgt[C[n + 'd']] += x * k
        else:
            tgt[C[n]] += x * k


# ---------------------------------------------------------------------------------------------- la taffe
TAFFE = 2.4


def _taffe(p, tgt, dt):
    """tirer sur une clope / un joint / une puff, image par image : les lèvres se referment sur le filtre, on tire
    (joues creusées, narines pincées, yeux plissés), on garde, puis on souffle en « o » (la fumée sort de la bouche).
    Renvoie la part de la bouche prise par la taffe (0..1)."""
    g = p.geste
    if g in ('fume', 'fume_g'):
        ci = int(p.gt // 2.2)
        if getattr(p, '_taffe_ci', -1) != ci or getattr(p, '_taffe', None) is None:
            p._taffe_ci = ci
            p._taffe = p.gt % 2.2
            p._souffle_fait = False
    else:
        p._taffe_ci = -1
    u = getattr(p, '_taffe', None)
    if u is None:
        return 0.0
    u += dt
    p._taffe = u if u < TAFFE else None
    if u >= TAFFE:
        return 0.0
    k_app = _ss(0.0, .35, u) * (1 - _ss(.35, .4, u))
    _met(tgt, k_app, avance=.4, etire=-.3, serre=.25, machoire=.05)
    k_tir = _bosse(.3, .42, .95, 1.05, u)
    creux = _ss(.4, .8, u)
    _met(tgt, k_tir, avance=.62, etire=-.62, serre=.62, entonnoir=.06, machoire=.02, ecarte=0.0, rentre=0.0, mord=0.0,
         narines=-.3, paup_=.3, fronce=.25)
    _ajoute(tgt, k_tir, gonfle_=-.95 * creux, sint_=-.12)
    k_garde = _bosse(1.0, 1.08, 1.3, 1.4, u)
    _met(tgt, k_garde, serre=.45, machoire=0.0, avance=.2, gonfle_=-.15, paup_=.12)
    k_souf = _bosse(1.32, 1.45, 2.0, 2.3, u)
    _met(tgt, k_souf, machoire=.17, avance=.55, entonnoir=.68, etire=-.72, serre=0.0, ecarte=.1)
    _ajoute(tgt, k_souf, regy=.22, sint_=.1)
    if u >= 1.4 and not getattr(p, '_souffle_fait', True):
        p._souffle_fait = True
        try:
            pos, av = p.rig.bouche_monde()
            G.gens.souffle(pos, av, p)
        except Exception:
            pass
    return max(k_app * .6, k_tir, k_garde, k_souf)


# ---------------------------------------------------------------------------------------------- gestes au visage
def _gestes(p, tgt, t):
    """les gestes qui touchent la bouche, le nez, les yeux : renvoie la part de la bouche qu'ils prennent."""
    g = p.geste
    gt = getattr(p, 'gt', 0.0)
    if g == 'renifle':
        # la tête plonge (narine bouchée par l'index), ASPIRATION d'un coup, la tête remonte, les yeux pleurent
        k0 = _bosse(0.0, .15, .36, .4, gt)
        _met(tgt, k0, narines=-.35, nez=.2, paup_=.35, regy=-.6, fronce=.25, serre=.4)
        k1 = _bosse(.36, .4, .5, .56, gt)
        _met(tgt, k1, narines=1.15, nez=.95, levre_sup=.6, paup_=.8, sint_=-.5, fronce=.65, etire=.3, serre=.5,
             gonfle_=-.25, joue_=.5, machoire=0.0)
        k2 = _bosse(.52, .6, .85, 1.1, gt)
        _met(tgt, k2, paup_=-.3, sint_=.65, sext_=.5, narines=.45, machoire=.14, nez=.15, regy=.35)
        return max(k1, k0 * .8, k2 * .6)
    if g == 'frotte_nez':
        k = _bosse(.1, .25, .7, .9, gt)
        w = math.sin(gt * 26.0)
        _met(tgt, k, nez=.55 + .25 * w, narines=-.5, levre_sup=.35, paup_=.3, bouche_x=.25 * w, serre=.3)
        return k * .7
    if g in ('boire', 'culsec'):
        # les lèvres autour du goulot / du bord ; on avale par gorgées
        k = _ss(.1, .3, gt)
        gor = max(0.0, math.sin(gt * (7.5 if g == 'culsec' else 5.0))) ** 3
        _met(tgt, k, avance=.38, entonnoir=.22, machoire=.11, serre=.3, etire=-.25, ecarte=0.0)
        _ajoute(tgt, k * gor, serre=.4, levre_inf=-.3, machoire=-.06)
        _met(tgt, k, paup_=.55 if g == 'culsec' else .32)
        if g == 'culsec':
            _ajoute(tgt, k, gonfle_=.25 * gor, sint_=.3)
        return k
    if g == 'mange':
        # la bouche s'ouvre grand quand la main arrive, croque, puis mâche lèvres fermées
        k_ouv = _bosse(.08, .26, .3, .38, gt)
        _met(tgt, k_ouv, machoire=.62, ecarte=.4, levre_sup=.25, levre_inf=.3)
        k_m = _bosse(.38, .45, 1.2, 1.35, gt)
        ph = gt * 2 * math.pi * 1.7
        o = max(0.0, math.sin(ph))
        _met(tgt, k_m, machoire=.04 + .13 * o, serre=.55 * (1 - o) + .2, mach_x=.35 * math.cos(ph), ecarte=0.0)
        _ajoute(tgt, k_m, masseter=.7 * max(0.0, math.sin(ph + 1.2)), gonfle_g=.22 * o)
        return max(k_ouv, k_m)
    if g == 'avale':
        k_o = _bosse(.15, .25, .4, .5, gt)
        _met(tgt, k_o, machoire=.38, ecarte=.3, regy=.5)
        k_a = _bosse(.6, .7, .85, 1.0, gt)
        _met(tgt, k_a, serre=.75, levre_inf=-.45, machoire=0.0, sint_=.3, paup_=.35)
        return max(k_o, k_a)
    if g == 'langue':
        k = _bosse(.12, .25, .75, .9, gt)
        _met(tgt, k, langue=.92, machoire=.4, ecarte=.3, paup_=.2, regy=-.5, sint_=.2)
        return k
    if g == 'snus':
        # l'index soulève la lèvre du haut, le sachet glisse sous la gencive
        k = _bosse(.15, .3, .85, 1.05, gt)
        _met(tgt, k, levre_sup=.75, bouche_x=-.25, coin_g=.3, ecarte=.35, machoire=.05, regy=-.3)
        k2 = _bosse(1.0, 1.1, 1.3, 1.5, gt)
        _met(tgt, k2, serre=.45, rentre=.2)
        return max(k, k2)
    if g == 'drague':
        k = _bosse(.35, .45, .62, .75, gt)
        _ajoute(tgt, k, paup_g=1.1, joue_g=.5, coin_g=.3)
    if g == 'reflechit':
        _met(tgt, .8, regy=.55, regx=.45, bouche_x=.2)
        _ajoute(tgt, .8, mord=.25)
    if g in ('vomi',) or getattr(p, '_pose_vue', '') == 'vomi':
        _met(tgt, 1.0, machoire=.7, langue=.35, levre_sup=.4, nez=.6, paup_=.6)
        return 1.0
    return 0.0


# ---------------------------------------------------------------------------------------------- produits
def _etat_produits(p, joueur):
    """(taz, dose, gum, coke, joint, lsd, poppers, alcool, descente)."""
    if joueur:
        try:
            kt = G.taz.k_effet()
            dose = G.taz.dose_active()
            desc = 1.0 if (G.taz.phase() == 'descente' and kt < .45) else 0.0
        except Exception:
            kt, dose, desc = 0.0, 0.0, 0.0
        S = G.substances
        try:
            kc, kj, kl, kp = S.k_coke(), S.k_joint(), S.k_lsd(), S.k_pop()
            desc = max(desc, S.k_descente_coke())
        except Exception:
            kc = kj = kl = kp = 0.0
        gum = S.S.get('gum_t', 0.0) > 0
        try:
            bac = G.soiree.IV.bac
        except Exception:
            bac = 0.0
        return kt, dose, gum, kc, kj, kl, kp, min(1.0, max(0.0, (bac - .8) / 1.6)), desc
    kt = getattr(p, 'taz_k', 0.0)
    return (kt, kt * 1.4, getattr(p, 'gum', False), getattr(p, 'coke_k', 0.0), getattr(p, 'joint_k', 0.0), 0.0, 0.0,
            max(0.0, getattr(p, 'ivre', 0.0) - .3) / .7, 0.0)


def _produits(p, tgt, joueur, t, dt, parle, occupe):
    kt, dose, gum, kc, kj, kl, kp, ka, desc = _etat_produits(p, joueur)
    tgt[C['pupille']] = min(1.0, kt * 1.25 + .58 * kc + .85 * kl + .2 * kp)
    tgt[C['veines']] = min(1.0, .45 * kc + .85 * kj + .55 * ka + .3 * kt)
    tgt[C['cernes']] = min(1.0, desc * .9 + .25 * ka)
    if joueur:
        try:
            tgt[C['snus']] = min(4.0, float(len(G.nicotine.ETAT['levre'])))
        except Exception:
            pass
    if kj > .2:
        _ajoute(tgt, kj, paup_=.3)
    if kl > .2:
        _ajoute(tgt, kl, paup_=-.15)
        tgt[C['regx']] += math.sin(t * .9 + p.graine * 3) * .25 * kl
    if kp > .1:
        _ajoute(tgt, kp, sint_=.45, paup_=-.3, coin_=.45, joue_=.4, machoire=.12)
    # --- reniflements après une trace (et la poudre sous le nez)
    po = getattr(p, '_poudre_t', 0.0)
    if po > 0:
        p._poudre_t = po - dt
        tgt[C['poudre']] = min(1.0, po / 6.0)
    sr = getattr(p, '_snif_reste', 0.0)
    if sr > 0:
        p._snif_reste = sr - dt
        p._snif_t = getattr(p, '_snif_t', 2.0) - dt
        if p._snif_t <= 0:
            p._snif_t = rng.uniform(2.6, 7.5) * (1.0 + (95.0 - sr) / 60.0)
            p._snif_u = 0.0
            p._snif_n = 0
            if joueur:
                try:
                    G.son.jouer('renifler', (p.x, 1.6, p.z), .35, rate=rng.uniform(1.15, 1.35))
                except Exception:
                    pass
                # de temps en temps il se frotte le nez (et ça enlève la poudre)
                if p.geste is None and rng.random() < .3 and p.etat == 'ok':
                    p.geste, p.gt, p.geste_dur = 'frotte_nez', 0.0, .95
                    p._poudre_t = min(getattr(p, '_poudre_t', 0.0), 1.5)
        u = getattr(p, '_snif_u', None)
        if u is not None:
            u += dt
            p._snif_u = u if u < .55 else None
            k = _bosse(0.0, .05, .1, .16, u) + _bosse(.2, .25, .3, .38, u)
            _ajoute(tgt, min(1.0, k), narines=1.1, nez=.45, levre_sup=.3, paup_=.25)
    la = getattr(p, '_larmes_t', 0.0)
    if la > 0:
        p._larmes_t = la - dt
        if int(la * 7) % 3 == 0:
            _ajoute(tgt, 1.0, paup_=.9)
    if kc > .15 and not parle:
        tgt[C['serre_dents']] += .3 * kc
        tgt[C['mach_x']] += .08 * kc * math.sin(t * 21.0)
    # --- TAZ
    if kt < .08:
        if gum and not parle and not occupe:
            _mache(p, tgt, t, dt, 0.0)
        return
    f = max(0.0, min(1.0, dose / 1.8)) if joueur else min(1.0, kt)
    _ajoute(tgt, f, paup_=-.2, sint_=.12)
    if f > .55:                                                      # nystagmus (les yeux qui tremblent)
        tgt[C['regx']] += .075 * (f - .4) * math.sin(t * 2 * math.pi * 6.5)
    if parle or occupe:
        return
    if gum:
        _mache(p, tgt, t, dt, f)
        return
    # dents serrées, mâchoire qui grince de côté, lèvres tendues qui montrent les dents
    g = p.graine
    _met(tgt, .9, machoire=min(tgt[C['machoire']], .02))
    tgt[C['serre_dents']] = max(tgt[C['serre_dents']], .55 + .45 * f)
    tgt[C['mach_x']] += (.22 + .55 * f) * math.sin(2 * math.pi * .55 * t + g * 6) + \
        (.05 + .12 * f) * math.sin(2 * math.pi * (17 + 12 * f) * t)
    tgt[C['masseter']] += .35 * (.5 + .5 * math.sin(2 * math.pi * 1.3 * t + g))
    _ajoute(tgt, 1.0, ecarte=.3 + .45 * f, etire=.22 + .35 * f, levre_sup=.08 + .22 * f, levre_inf=.12 + .3 * f)
    # « gurning » : par moments tout le bas du visage part (mâchoire en avant, de travers, lèvres étirées)
    gu = getattr(p, '_gurn', None)
    if gu is None:
        p._gurn = gu = [rng.uniform(1.5, 5.0), 0.0, 1.3]
    gu[0] -= dt
    if gu[0] <= 0 and gu[1] <= 0:
        gu[1] = gu[2] = rng.uniform(1.0, 1.7)
        gu[0] = rng.uniform(3.0, 8.0) * (1.4 - .6 * f)
        p._gurn_x = rng.choice((-1.0, 1.0))
    if gu[1] > 0:
        gu[1] -= dt
        x = 1.0 - gu[1] / gu[2]
        k = math.sin(math.pi * min(1.0, x)) * (.5 + .5 * f)
        sw = math.sin(math.pi * 2 * x) * getattr(p, '_gurn_x', 1.0)
        _met(tgt, k, etire=1.0, ecarte=1.0, levre_sup=.55, levre_inf=.75, mach_av=.85, narines=.35)
        _ajoute(tgt, k, mach_x=.9 * sw, gonfle_g=-.35 * sw, gonfle_d=.35 * sw, sint_=.35, paup_=-.25)
        return
    # les lèvres mordues / mâchouillées, et la langue qui humecte les lèvres sèches
    mo = getattr(p, '_mord_t', None)
    if mo is None:
        p._mord_t = mo = rng.uniform(4, 9)
    p._mord_t = mo - dt
    if -1.1 < p._mord_t < 0:
        k = math.sin(math.pi * (-p._mord_t) / 1.1)
        _met(tgt, k, mord=.95, serre=.35, ecarte=.1, etire=.1)
    elif p._mord_t <= -1.1:
        p._mord_t = rng.uniform(5, 11)
    le = getattr(p, '_leche_t', None)
    if le is None:
        p._leche_t = le = rng.uniform(3, 8)
    p._leche_t = le - dt
    if -.85 < p._leche_t < 0:
        x = -p._leche_t / .85
        k = math.sin(math.pi * x)
        _met(tgt, k, machoire=.16, ecarte=.35, langue=.42, langue_haut=.5, serre_dents=0.0, etire=.1)
        tgt[C['langue_x']] = (x * 2 - 1) * k
    elif p._leche_t <= -.85:
        p._leche_t = rng.uniform(4, 10)


def _mache(p, tgt, t, dt, f):
    """le chewing-gum : normal (lèvres fermées, 1,5 mâchée par seconde, la mâchoire qui tourne un peu) ; sous taz
    (vite, bouche ouverte, grands mouvements de travers, on voit le chewing-gum)."""
    hz = 1.45 + 1.4 * f
    ph = getattr(p, '_mach_ph', 0.0) + 2 * math.pi * hz * dt
    p._mach_ph = ph
    cote = getattr(p, '_mach_cote', 1.0)
    if int(ph / (2 * math.pi)) % 7 == 0 and math.sin(ph) > .99:
        p._mach_cote = -cote
    o = max(0.0, math.sin(ph))
    tgt[C['gum']] = 1.0
    if f < .05:
        ouvert = 1.0 if (int(ph / (2 * math.pi)) % 11 == 5) else 0.0         # parfois une mâchée bouche ouverte
        _met(tgt, 1.0, machoire=.03 + .12 * o, serre=(.55 * (1 - o) + .25) * (1 - ouvert), ecarte=.25 * ouvert * o,
             mach_x=.3 * math.cos(ph) * cote)
        _ajoute(tgt, 1.0, masseter=.7 * max(0.0, math.sin(ph + 1.2)))
        tgt[C['gonfle_g' if cote < 0 else 'gonfle_d']] += .14 * o
        tgt[C['gum_x']] = .8 * cote
    else:
        _met(tgt, 1.0, machoire=.08 + (.2 + .3 * f) * o, mach_x=(.4 + .6 * f) * math.cos(ph), ecarte=.3 + .4 * f,
             serre=0.0, etire=.2 * f, serre_dents=0.0)
        _ajoute(tgt, 1.0, masseter=.9 * max(0.0, math.sin(ph + 1.2)))
        tgt[C['gum_x']] = math.sin(ph * .37) * .9
        tgt[C['langue_x']] = math.sin(ph * .37) * .5


# ---------------------------------------------------------------------------------------------- un perso
def _maj_perso(p, j, dt, joueur=False, detail=True):
    rig = p.rig
    if not hasattr(rig, 'expr'):
        return
    if not hasattr(p, '_expr') or len(p._expr) != NE:
        p._expr = np.zeros(NE)
        if not hasattr(p, '_hum_t'):
            p._hum_t, p._hum_force = 0.0, None
        p._cligne = rng.uniform(1, 5)
        p._bl = None
        p._asym = (math.sin(p.graine * 9.1) * .12, math.sin(p.graine * 5.3) * .1)
        if not joueur and getattr(p, 'ind', None) is not None and not hasattr(p, 'taz_k'):
            arch = p.ind.get('arch', '')
            r = random.Random(int(p.graine * 1e6))
            if arch == 'teufeur' and r.random() < .45:
                p.taz_k = r.uniform(.45, 1.0)
                p.gum = r.random() < .4
            elif r.random() < .05:
                p.taz_k = r.uniform(.3, .7)
            if r.random() < .08:
                p.gum = True
    t = p.t
    p._hum_t -= dt
    p._parle_t = max(0.0, getattr(p, '_parle_t', 0.0) - dt)
    nom = _cible_joueur(j) if joueur else _cible(p, j)
    tgt = HUMEURS.get(nom, HUMEURS['neutre']).copy()
    ko = nom == 'ko'
    if nom == 'rire':                                     # « ha ha ha » : la mâchoire saute
        tgt[C['machoire']] += .28 * abs(math.sin(t * 13.0 + p.graine))
    a1, a2 = p._asym
    tgt[C['sint_g']] += a1
    tgt[C['sext_d']] += a2
    tgt[C['coin_g']] += a2 * .5
    if not ko:
        tgt[C['regx']], tgt[C['regy']] = _regard(p, j, dt, joueur)
    # la parole
    s = _parole(p) if not ko else None
    parle = False
    if s is not None:
        bouche, acc = s
        parle = True
        k = .85
        for c_, x in bouche.items():                  # (un peu exagéré : on doit le lire de loin, comme au théâtre)
            x = x * (1.35 if c_ == C['machoire'] else 1.2)
            tgt[c_] = x + tgt[c_] * (1 - k) * (.6 if c_ == C['machoire'] else 1.0)
        if nom == 'cri':
            tgt[C['machoire']] = max(tgt[C['machoire']], .35 * bouche[C['machoire']] + .3)
        tgt[C['sint_g']] += .35 * acc
        tgt[C['sint_d']] += .35 * acc
        tgt[C['sext_g']] += .25 * acc
        tgt[C['sext_d']] += .25 * acc
        pr = p._parole
        if getattr(p, '_question', False) and G.parole.ETAT['t'] - pr[1] > pr[2] - .6:
            _ajoute(tgt, .55, sint_=.6, sext_=.5)
        if acc > .6 and rng.random() < .04:
            p._cligne = min(p._cligne, .02)
    elif p._parle_t > 0 and not ko and getattr(p, '_bouche', None) is None and getattr(p, '_parole', None) is None:
        tt = t * 13.0 + p.graine
        tgt[C['machoire']] = max(tgt[C['machoire']], .12 + .3 * abs(math.sin(tt)) * (.6 + .4 * math.sin(tt * .37)))
    occupe = 0.0
    if detail and not ko:
        occupe = max(_taffe(p, tgt, dt), _gestes(p, tgt, t))
        _produits(p, tgt, joueur, t, dt, parle, occupe > .3)
    # les paupières suivent le regard (on regarde en bas : elles descendent)
    gy = tgt[C['regy']]
    tgt[C['paup_g']] += -.32 * gy
    tgt[C['paup_d']] += -.32 * gy
    if tgt[C['paup_g']] > .5:
        tgt[C['regy']] -= .2
    # clignement : fermeture rapide (75 ms), un instant fermé, réouverture plus lente (160 ms)
    p._cligne -= dt
    if p._cligne <= 0 and p._bl is None:
        p._cligne = rng.uniform(2.0, 5.5) if rng.random() > .15 else .3
        p._bl = 0.0
    b = 0.0
    if p._bl is not None:
        p._bl += dt
        u = p._bl
        b = u / .075 if u < .075 else 1.0 if u < .11 else max(0.0, 1.0 - (u - .11) / .16)
        if u > .27:
            p._bl = None
    e = p._expr
    a = np.minimum(1.0, VIT * dt)
    e += (tgt - e) * a
    if b > 0:
        e[C['paup_g']] = max(e[C['paup_g']], b * 1.02)
        e[C['paup_d']] = max(e[C['paup_d']], b * 1.02)
    if np.abs(rig.expr - e).max() > .008:
        rig.expr[:] = e
        _A_CALC.append(rig)


def maj(dt):
    """30 fois par seconde : visages des persos visibles et proches de la caméra (et du joueur). Les persos à plus
    de 9 m sont mis à jour 3 fois moins souvent, sans les petits détails (on ne les voit pas de là)."""
    _ACC[0] += dt
    if _ACC[0] < 1 / 30.0:
        return
    dt2, _ACC[0] = _ACC[0], 0.0
    _TICK[0] += 1
    j = G.joueur
    cx, cz = j.x, j.z
    try:
        cp = G.cam_pivot.position
        cx, cz = float(cp.x), float(cp.z)
    except Exception:
        pass
    del _A_CALC[:]
    for p in G.PERSOS:
        if p is j:
            _maj_perso(p, j, dt2, joueur=True)
            continue
        if not p.actif or getattr(p, 'rig_cache', False):
            continue
        d = abs(p.x - cx) + abs(p.z - cz)
        if d > 18:                                       # trop loin pour voir un sourcil bouger
            continue
        if d > 9:
            p._ex_acc = getattr(p, '_ex_acc', 0.0) + dt2
            if (_TICK[0] + int(p.graine * 3)) % 3:
                continue
            _maj_perso(p, j, p._ex_acc, detail=False)
            p._ex_acc = 0.0
        else:
            _maj_perso(p, j, dt2 + getattr(p, '_ex_acc', 0.0))
            p._ex_acc = 0.0
    if _A_CALC:
        ML = G.PS.expr_locales(np.array([r.expr for r in _A_CALC]))
        for r, m in zip(_A_CALC, ML):
            r.poser_visage(m)
