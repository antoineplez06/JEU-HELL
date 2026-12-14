# -*- coding: utf-8 -*-
"""
SNUS ET PUFFS (V15) - achetés dans la VITRINE du Pakpak.

SNUS : on ouvre la boîte, on prend un sachet (ou plusieurs : rappuyer vite = un sachet de plus, jusqu'à 5), on
soulève la lèvre du haut avec un doigt et on les cale sous la gencive. La nicotine passe par la gencive pendant
~45 s de jeu (~40 min), puis on les recrache. La puissance se choisit à l'achat (4 à 50 mg par sachet) : les forts
sont BIEN plus forts qu'une clope ou une puff. Trop de nicotine : tête qui tourne, sueurs froides, salive, hoquet,
nausée... et vomi (très vite avec les plus forts si on n'a pas l'habitude).
PUFF : une taffe = un peu de nicotine (moins qu'une bouffée de clope) et un gros nuage de la couleur du goût.
Les réglages viennent de vrais effets (buzz, vertige, nausée) ; les chiffres sont des règles de jeu.
"""
import math
import random
from ursina import color, Vec3

G = None
rng = random.Random(46)
ETAT = dict(prise=None, levre=[], nuage=[], hoquet_t=0.0, msg_t=0.0, sueur_dit=False, crache_t=0.0)
DUREE_SNUS = 45.0                 # ~40 min de vraie vie
SANG_PAR_MG = .1                  # mg absorbés -> jauge « sang » (une clope entière ≈ 0,9 ; un 50 mg ≈ 2 clopes)
ABSORPTION = .4                   # part de la nicotine du sachet qui passe vraiment


def init(g):
    global G
    G = g


def k_snus():
    """0..1+ : l'intensité nicotinique en cours sous la lèvre (pour corps.py)."""
    return min(2.0, sum(s['mg'] for s in ETAT['levre']) / 20.0)


# ---------------------------------------------------------------------------------------------- SNUS
def snus(o):
    """appui sur « utiliser » avec une boîte de snus : premier appui = ouvrir et prendre un sachet ; les appuis
    suivants (vite) en prennent d'autres ; puis il les met tous d'un coup sous la lèvre."""
    j = G.joueur
    if j.etat != 'ok' or o.cl < 1:
        if o.cl < 1:
            j.dire("Boîte vide...", 1.4)
        return
    pr = ETAT['prise']
    if pr is None:
        ETAT['prise'] = dict(o=o, n=1, t=0.0, dernier=0.0)
        j.geste, j.gt, j.geste_dur = 'snus_boite', 0.0, 1.0
        G.son.jouer('ui_clic', (j.x, 1.4, j.z), .5, rate=.7)
        j.dire("*ouvre la boîte*", 1.0)
        return
    if pr['n'] < min(5, int(o.cl)):
        pr['n'] += 1
        pr['dernier'] = pr['t']
        j.geste, j.gt, j.geste_dur = 'snus_boite', .2, 1.0
        G.UI.notif('%d sachets dans les doigts' % pr['n'], color.hex('#9fe0ff'), 1.2)


def _caler(pr):
    """il soulève la lèvre et cale les sachets sous la gencive."""
    j = G.joueur
    o, n = pr['o'], pr['n']
    n = min(n, int(o.cl))
    if n <= 0:
        return
    o.cl -= n
    mg = getattr(o.p, 'mg', 8)
    for _ in range(n):
        ETAT['levre'].append(dict(mg=mg, t=0.0, pris=0.0))
    j.geste, j.gt, j.geste_dur = 'snus', 0.0, 1.5
    G.combat.madness(8 * n + (10 if mg >= 24 else 0), 'Snus sous la lèvre' + (' (x%d)' % n if n > 1 else ''))
    lignes = {1: ["*cale le snus sous la lèvre*", "*lève la lèvre, glisse le sachet*", "Hop. Discret."],
              2: ["*deux d'un coup*", "Double dose. On est des Suédois."],
              3: ["*trois sachets, la lèvre déformée*", "Trois. Ma gencive est un parking."]}
    j.dire(rng.choice(lignes.get(min(3, n), lignes[3]) if n <= 3 else ["*la lèvre ressemble à un hamster*"]), 1.6)
    if mg * n >= 40:
        G.UI.notif("%d mg sous la lèvre. C'est énorme : ça va taper fort, et vite." % (mg * n), color.hex('#ff9a4d'), 4)
    try:
        G.competences.gagner_xp('nicotine', 6 * n)
    except Exception:
        pass
    if o.cl < 1:
        G.magasin.retirer(o)
        o.detruire()
        G.UI.notif('Boîte de snus vide !', color.hex('#c8bfae'), 2)


# ---------------------------------------------------------------------------------------------- PUFF
def puff(o):
    j = G.joueur
    if j.etat != 'ok' or G.soiree.ETAT.get('fume_cd', 0) > 0:
        return
    if o.cl < 1:
        j.dire("Elle est vide. Elle clignote même plus.", 1.6)
        return
    if G.club.fumer_interdit():
        return
    G.soiree.ETAT['fume_cd'] = .9
    o.cl -= 1
    j.geste, j.gt, j.geste_dur = 'fume', 0.0, 1.0
    G.son.jouer('taffe', (j.x, 1.6, j.z), .45, rate=1.25)
    NIC = G.competences.NIC
    NIC['sang'] = min(6.0, NIC['sang'] + .075)
    NIC['conc'] = min(1.0, NIC['conc'] + .25)
    ETAT['nuage'].append(dict(t=0.0, col=getattr(o.p, 'vapeur', '#e8e8f0'), fait=False))
    G.combat.madness(4, 'Une taffe de puff')
    G.apparence.a_fume() if hasattr(G.apparence, 'a_fume') else None
    if G.magasin.ETAT['dans_pak']:
        G.magasin.boit_dans_pak(fume=True)
    try:
        G.competences.gagner_xp('nicotine', 2)
    except Exception:
        pass
    if o.cl < 1:
        j.dire("*la puff clignote... morte*", 1.6)


# ---------------------------------------------------------------------------------------------- une frame
def maj(dt):
    j = G.joueur
    pr = ETAT['prise']
    if pr is not None:
        pr['t'] += dt
        if pr['t'] - pr['dernier'] > .9 and pr['t'] > .8:       # plus d'appui : il les cale
            ETAT['prise'] = None
            _caler(pr)
    NIC = G.competences.NIC
    # la nicotine passe par la gencive
    reste = []
    for s in ETAT['levre']:
        s['t'] += dt
        if s['t'] < DUREE_SNUS:
            part = s['mg'] * ABSORPTION * dt / DUREE_SNUS * (1.6 if s['t'] < DUREE_SNUS * .4 else .6)
            s['pris'] += part
            NIC['sang'] = min(6.0, NIC['sang'] + part * SANG_PAR_MG)
            NIC['conc'] = min(1.0, NIC['conc'] + part * .02)
            reste.append(s)
        else:
            ETAT['crache_t'] = .5
    if len(reste) < len(ETAT['levre']):
        if j.btime <= 0:
            j.dire(rng.choice(["*recrache le snus*", "*crache le sachet discrètement*"]), 1.2)
    ETAT['levre'] = reste
    # au-delà d'une clope et demie de nicotine : ça devient désagréable (et dangereux pour l'estomac)
    s_ = NIC['sang']
    if s_ > 1.5:
        NIC['sang'] -= dt * (s_ - 1.5) * .006                 # élimination plus rapide quand c'est énorme
    if s_ > 1.2 and not G.minijeu():
        R = G.competences.rang
        k = (s_ - 1.2) * (1 - .3 * R('suedois')) * (1 - .25 * R('coeur'))
        IV = G.soiree.IV
        IV.nausee = min(1.2, IV.nausee + dt * .16 * k ** 1.2)
        NIC['tete'] = max(NIC.get('tete', 0.0), min(1.0, .25 * k))
        ETAT['hoquet_t'] -= dt
        if ETAT['hoquet_t'] <= 0 and k > .3:
            ETAT['hoquet_t'] = rng.uniform(4, 9) / min(3.0, k)
            G.son.jouer('hoquet', (j.x, 1.6, j.z), .6)
            if j.btime <= 0:
                j.dire(rng.choice(["*hic*", "J'ai la tête qui tourne...", "Je salive de ouf...", "Sueurs froides...",
                                   "Pourquoi j'ai pris le 50 mg ?!", "Je suis tout blanc, non ?"]), 1.6, '#c8f0c8')
        if not ETAT['sueur_dit'] and k > 1.0:
            ETAT['sueur_dit'] = True
            G.UI.notif("Trop de nicotine : sueurs froides, salive, la tête tourne... ça va finir en vomi.",
                       color.hex('#9fe0a0'), 4)
    elif s_ < 1.0:
        ETAT['sueur_dit'] = False
    # les nuages de vapeur (un peu après la taffe : on garde, on recrache)
    for n in list(ETAT['nuage']):
        n['t'] += dt
        if n['t'] > .75 and not n['fait']:
            n['fait'] = True
            m = j.rig.main_d
            try:
                tete = G.MONDE.X[j.corps.o + 2]
                pos = (float(tete[0]), float(tete[1]) - .05, float(tete[2]))
            except Exception:
                pos = (m[0], m[1] + .1, m[2])
            G.gens.fumee(pos, 7, n['col'], echelle=1.9)
            ETAT['nuage'].remove(n)


def fx(f):
    """trop de nicotine : pâle et un peu vert (sueurs froides), la tête qui tourne."""
    s_ = G.competences.NIC['sang']
    if s_ > 1.2:
        k = min(1.0, (s_ - 1.2) / 3.0)
        f = dict(f)
        f['pale'] = max(f.get('pale', 0.0), k)
        f['roulis'] = min(1.0, f.get('roulis', 0.0) + .35 * k)
        f['vague'] = min(1.0, f.get('vague', 0.0) + .25 * k)
    return f


def sous_levre():
    return len(ETAT['levre'])
