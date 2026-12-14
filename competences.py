# -*- coding: utf-8 -*-
"""
COMPETENCES - experience des substances, arbre de competences, et effets de la nicotine.

Experience : on gagne de l'XP "Alcool" en buvant (et en vomissant, on apprend de ses erreurs)
et de l'XP "Nicotine" en fumant. Chaque niveau donne 1 point a depenser dans l'arbre de la
substance. Les competences reduisent PROGRESSIVEMENT les effets negatifs (toux, trous de
boulette, hoquet, vomi, chutes...) mais jamais a zero : on n'est jamais invincible.

Nicotine (a chaque bouffee) :
  - jauge de CONCENTRATION qui redescend sur ~1 minute : jusqu'a +15 % de reussite dans les
    dialogues, et un effet visuel tres discret (image un peu plus nette) ;
  - bourre, la clope DETEND (corps qui oscille un peu moins) ;
  - si on ne sait pas fumer : toux, trous de boulette sur les habits (rare), et si on enchaine
    les clopes : tete qui tourne (effet visuel) puis nausee... jusqu'au vomi ;
  - quand on SAIT fumer (competence "Fumeur aguerri"), chaque bouffee donne de l'AURA, plus
    la marque est prestigieuse : l'aura aide a convaincre les gens.
"""
import math
import random
from ursina import color, Entity, Vec3

G = None
rng = random.Random(303)

ARBRES = [
    dict(cle='alcool', nom='Alcool', col='#ffb03a', noeuds=[
        dict(id='estomac', nom='Estomac blindé', max=3, col=0, ligne=0,
             desc="La nausée monte 12 % moins vite par rang (max -36 %). Le cul sec reste risqué."),
        dict(id='hoquet', nom='Hoquet maîtrisé', max=2, col=1, ligne=0, desc="Hoquet 30 % moins fréquent par rang."),
        dict(id='pieds', nom='Pieds marins', max=3, col=2, ligne=0,
             desc="Trébucher et tomber : 10 % de risque en moins par rang (max -30 %)."),
        dict(id='vessie', nom="Vessie d'acier", max=2, col=0, ligne=1, req=['estomac'],
             desc="La vessie se remplit 15 % moins vite par rang."),
        dict(id='tchatche_alc', nom='Tchatche de comptoir', max=2, col=1, ligne=1, req=['hoquet'],
             desc="Entre « Pompette » et « Pirate », +4 % de réussite en dialogue par rang."),
        dict(id='equilibre', nom='Équilibre', max=2, col=2, ligne=1, req=['pieds'],
             desc="Le corps oscille et la direction dérive 8 % de moins par rang."),
        dict(id='recup', nom='Récup express', max=2, col=1, ligne=2, req=['tchatche_alc'],
             desc="Ton foie élimine l'alcool 8 % plus vite par rang."),
    ]),
    dict(cle='nicotine', nom='Nicotine', col='#7fd0ff', noeuds=[
        dict(id='gorge', nom='Gorge de fumeur', max=3, col=0, ligne=0,
             desc="Toux 22 % moins fréquente par rang (en plus de l'habitude qui vient en fumant)."),
        dict(id='doigts', nom='Doigts de fée', max=2, col=1, ligne=0,
             desc="Trous de boulette sur tes habits 35 % moins fréquents par rang."),
        dict(id='coeur', nom='Cœur accroché', max=2, col=2, ligne=0,
             desc="Tête qui tourne et nausée de la clope 25 % plus faibles par rang."),
        dict(id='pause', nom='Pause clope', max=2, col=0, ligne=1, req=['gorge'],
             desc="Le boost de concentration dure 15 secondes de plus par rang."),
        dict(id='aguerri', nom='Fumeur aguerri', max=1, col=1, ligne=1, req=['gorge', 'doigts'],
             desc="Tu SAIS fumer : chaque bouffée te donne de l'aura (plus la marque est chic, plus ça compte)."),
        dict(id='detente', nom='Détente', max=2, col=2, ligne=1, req=['coeur'],
             desc="Bourré, la clope te détend encore plus : oscillations -5 % par rang."),
        dict(id='charisme', nom='Charisme enfumé', max=2, col=1, ligne=2, req=['aguerri'],
             desc="L'aura monte 25 % plus vite et redescend moins vite, par rang."),
        dict(id='suedois', nom='Lèvre de Suédois', max=2, col=0, ligne=2, req=['pause'],
             desc="Snus : la nausée et le vomi arrivent 30 % moins vite par rang (le fort reste très fort)."),
        dict(id='vapoteur', nom='Nuage de vapoteur', max=2, col=2, ligne=2, req=['detente'],
             desc="Puff : nuages plus gros (+ d'aura) et 20 % de nausée en moins par rang."),
    ]),
    dict(cle='cannabis', nom='Cannabis', col='#7dd957', noeuds=[
        dict(id='poumons', nom='Poumons de dragon', max=3, col=0, ligne=0,
             desc="Toux 25 % moins fréquente par rang, et la crise blanche arrive plus tard (+3 taffes par rang)."),
        dict(id='doigts_or', nom="Doigts d'or", max=2, col=1, ligne=0,
             desc="Mini-jeu de roulage : zones vertes et fenêtre de la transition 10 % plus larges par rang."),
        dict(id='zen', nom='Zen absolu', max=2, col=2, ligne=0,
             desc="La parano (surtout avec le shit) 35 % plus faible par rang."),
        dict(id='tete_dure', nom='Tête dure', max=2, col=0, ligne=1, req=['poumons'],
             desc="Le mal de crâne du shit 35 % plus faible par rang."),
        dict(id='partage', nom='Faire tourner', max=2, col=1, ligne=1, req=['doigts_or'],
             desc="Les gens acceptent plus souvent de tirer sur ton joint (+20 % par rang) et t'apprécient plus."),
        dict(id='fringale', nom='Fringale maîtrisée', max=1, col=2, ligne=1, req=['zen'],
             desc="Manger ou boire de l'eau fait passer la crise blanche deux fois plus vite."),
        dict(id='planeur', nom='Planeur', max=1, col=1, ligne=2, req=['partage'],
             desc="Les bons effets (détente, rires, couleurs, aisance en dialogue) 25 % plus forts."),
    ]),
    dict(cle='coke', nom='Cocaïne', col='#e9f0ff', noeuds=[
        dict(id='narine', nom="Narines d'acier", max=3, col=0, ligne=0,
             desc="Moins d'éternuements et de brûlures au nez : -25 % par rang (trace et clé)."),
        dict(id='main_sure', nom='Main sûre', max=2, col=1, ligne=0,
             desc="La main tremble 30 % moins par rang (mini-jeux de la trace et de la clé)."),
        dict(id='coeur_coke', nom='Cœur solide', max=2, col=2, ligne=0,
             desc="L'overdose arrive une trace plus tard par rang (le cœur cogne quand même)."),
        dict(id='flair', nom='Flair', max=2, col=0, ligne=1, req=['narine'],
             desc="Une trace dure 15 % plus longtemps par rang."),
        dict(id='ni_vu', nom='Ni vu ni connu', max=2, col=1, ligne=1, req=['main_sure'],
             desc="Les gens te remarquent 25 % moins quand tu tapes (par rang)."),
        dict(id='descente_douce', nom='Descente douce', max=2, col=2, ligne=1, req=['coeur_coke'],
             desc="La descente dure 25 % moins longtemps par rang."),
        dict(id='roi_nuit', nom='Roi de la nuit', max=1, col=1, ligne=2, req=['ni_vu'],
             desc="Sous coke, tu cours 10 % plus vite. Et tu le fais savoir."),
    ]),
    dict(cle='taz', nom='Taz', col='#ff8fd0', noeuds=[
        dict(id='machoire', nom='Mâchoire de fer', max=2, col=0, ligne=0,
             desc="Les dents serrées font perdre 40 % de PV en moins par rang."),
        dict(id='thermostat', nom='Thermostat', max=3, col=1, ligne=0,
             desc="Tu chauffes 12 % moins vite par rang quand tu danses ou cours (l'hyperthermie reste possible)."),
        dict(id='decoupe', nom='Découpe nette', max=2, col=2, ligne=0,
             desc="Mini-jeu : les cachets cassent plus droit (morceaux plus réguliers) à chaque rang."),
        dict(id='gorgee_eau', nom="Gorgée d'eau", max=2, col=1, ligne=1, req=['thermostat'],
             desc="L'eau t'hydrate 20 % mieux par rang (sans diluer plus ton sang)."),
        dict(id='danseur', nom='Roi du dancefloor', max=2, col=0, ligne=1, req=['machoire'],
             desc="Sous taz, ta danse est encore plus ample et rapporte 15 % de madness en plus par rang."),
        dict(id='atterrissage', nom='Atterrissage en douceur', max=2, col=2, ligne=1, req=['decoupe'],
             desc="La tolérance monte 25 % moins vite par rang : les reprises font un peu plus d'effet."),
        dict(id='love', nom='Love', max=1, col=1, ligne=2, req=['gorgee_eau'],
             desc="Sous taz, les gens acceptent tes câlins bien plus souvent."),
    ]),
    dict(cle='lsd', nom='LSD', col='#ffd166', noeuds=[
        dict(id='oeil', nom='Troisième œil', max=2, col=0, ligne=0,
             desc="Les visuels sont 20 % plus beaux par rang (couleurs, traînées, ondulations)."),
        dict(id='ancre', nom='Ancrage', max=3, col=1, ligne=0,
             desc="Le monde tangue 15 % moins par rang : tu marches droit, même en plein trip."),
        dict(id='serein', nom='Serein', max=2, col=2, ligne=0,
             desc="Moins d'angoisse : la parano (LSD + beuh) 35 % plus faible par rang."),
        dict(id='licornes', nom='Ami des licornes', max=1, col=0, ligne=1, req=['oeil'],
             desc="Les hallucinations viennent plus souvent te rendre visite."),
        dict(id='guide', nom='Guide intérieur', max=2, col=1, ligne=1, req=['ancre'],
             desc="Sous LSD, +4 % de réussite en dialogue par rang (tu as des choses profondes à dire)."),
    ]),
    dict(cle='poppers', nom='Poppers', col='#ff5f52', noeuds=[
        dict(id='flush', nom='Bouffée maîtrisée', max=2, col=0, ligne=0,
             desc="La tête tourne 25 % moins par rang."),
        dict(id='rush', nom='Rush', max=2, col=1, ligne=0,
             desc="Le boost (saut, course) est 25 % plus fort par rang."),
        dict(id='souffle', nom='Grand souffle', max=2, col=1, ligne=1, req=['rush'],
             desc="L'effet dure 20 % plus longtemps par rang."),
        dict(id='tension', nom='Tension stable', max=1, col=0, ligne=1, req=['flush'],
             desc="Poppers + alcool : beaucoup moins de voiles noirs et de chutes."),
    ]),
    dict(cle='debrouille', nom='Débrouille', col='#7dffb0', noeuds=[
        dict(id='crochetage', nom='Crochetage', max=3, col=0, ligne=0,
             desc="Forcer un antivol, le boîtier d'une trottinette ou la chaîne d'une mobylette. Plus rapide à chaque rang."),
        dict(id='pilote', nom='Pilote du dimanche', max=3, col=1, ligne=0,
             desc="Deux-roues bourré : 12 % de chutes en moins par rang (max -36 %)."),
        dict(id='discret', nom='Discret', max=2, col=2, ligne=0,
             desc="Les témoins te remarquent 15 % moins quand tu voles (vélos, boissons...)."),
        dict(id='cablage', nom="Démarrage à l'ancienne", max=1, col=0, ligne=1, req=['crochetage'],
             desc="Démarrer une mobylette sans la clé (deux fils, une étincelle, et c'est parti)."),
        dict(id='arrache', nom="Vol à l'arraché", max=2, col=1, ligne=1, req=['pilote'],
             desc="Piquer le skate ou le vélo de quelqu'un, même s'il roule dessus. Plus sûr au rang 2."),
        dict(id='equilibriste', nom='Équilibriste', max=2, col=2, ligne=1, req=['discret'],
             desc="Réception des figures plus tolérante (10° de marge en plus par rang)."),
        dict(id='roi', nom='Roi du bitume', max=1, col=1, ligne=2, req=['arrache'],
             desc="Toutes les montures vont 10 % plus vite. Les gens te regardent passer."),
    ]),
]
NOEUDS = {n['id']: n for a in ARBRES for n in a['noeuds']}
ARBRE_DE = {n['id']: a['cle'] for a in ARBRES for n in a['noeuds']}
RANGS = {k: 0 for k in NOEUDS}
PTS = {k: dict(xp=0.0, niv=1, pts=0, total=0.0) for k in ('alcool', 'nicotine', 'cannabis', 'coke', 'taz', 'lsd',
                                                             'poppers', 'debrouille')}
NOMS = {'alcool': 'Alcool', 'nicotine': 'Nicotine', 'cannabis': 'Cannabis', 'coke': 'Cocaïne', 'taz': 'Taz', 'lsd': 'LSD',
        'poppers': 'Poppers', 'debrouille': 'Débrouille'}
COULEURS = {a['cle']: a['col'] for a in ARBRES}
NIC = dict(conc=0.0, sang=0.0, tete=0.0, aura=0.0, trous=0, etats_vus=set(), nausee=0.0)
TROUS = []


def init(g):
    global G
    G = g
    G.UI.arbre = G.competences


# ---------------------------------------------------------------------------
#  XP / POINTS
# ---------------------------------------------------------------------------
def xp_niveau(n):
    return 30 + 22 * n           # V15 : on progresse ~45 % plus vite qu'avant (55 + 40 n)


def gagner_xp(cle, n):
    if n <= 0:
        return
    if cle == 'melanges':        # un mélange découvert : de l'XP dans chaque produit en jeu
        for k, v, _, _ in getattr(G.corps, 'S', {}).get('inter', []):
            for c in {'cocaethylene': ('alcool', 'coke'), 'crossfade': ('alcool', 'cannabis'),
                      'taz_alcool': ('alcool', 'taz'), 'coke_taz': ('coke', 'taz'), 'candyflip': ('lsd', 'taz'),
                      'lsd_beuh': ('lsd', 'cannabis'), 'poppers_alcool': ('poppers', 'alcool'),
                      'poppers_stim': ('poppers', 'coke'), 'nicotine_alcool': ('nicotine', 'alcool')}.get(k, ()):
                gagner_xp(c, n / 2)
        return
    if cle not in PTS:
        return
    P = PTS[cle]
    P['xp'] += n
    P['total'] += n
    while P['xp'] >= xp_niveau(P['niv']):
        P['xp'] -= xp_niveau(P['niv'])
        G.son.jouer('niveau', None, .7, var=0)
        P['niv'] += 1
        P['pts'] += 1
        nom = NOMS.get(cle, cle)
        import noms_jauges
        G.UI.notif('%s niveau %d : « %s » !  +1 point  [%s]' % (nom, P['niv'], noms_jauges.titre_niveau(cle, P['niv']),
                                                              G.nt('competences')),
                   color.hex(COULEURS.get(cle, '#7dffb0')), 5)


def rang(i):
    return RANGS.get(i, 0)


def peut(i):
    n = NOEUDS[i]
    return PTS[ARBRE_DE[i]]['pts'] > 0 and RANGS[i] < n['max'] and all(RANGS[q] > 0 for q in n.get('req', []))


def ameliorer(i):
    if not peut(i):
        return False
    PTS[ARBRE_DE[i]]['pts'] -= 1
    RANGS[i] += 1
    G.UI.notif('%s : rang %d/%d' % (NOEUDS[i]['nom'], RANGS[i], NOEUDS[i]['max']), color.hex('#7dffb0'), 2.5)
    G.son.jouer('ui_valide', None, .8, var=0)
    return True


def tolerance():
    """habitude de fumer (0 = jamais fume, 1 = gros fumeur) : vient toute seule en fumant."""
    return min(1.0, PTS['nicotine']['total'] / 420.0)


# ---------------------------------------------------------------------------
#  MODIFICATEURS (lus par le reste du jeu)
# ---------------------------------------------------------------------------
def mult_nausee():
    return 1.0 - .12 * rang('estomac')


def mult_hoquet():
    return 1.0 - .3 * rang('hoquet')


def mult_chute():
    return 1.0 - .1 * rang('pieds')


def mult_vessie():
    return 1.0 - .15 * rang('vessie')


def mult_elim():
    return 1.0 + .08 * rang('recup')


def detente():
    """bourre + nicotine dans le sang = un peu plus stable (subtil)."""
    if G.soiree.IV.bac < .3:
        return 0.0
    return min(.22, NIC['sang'] * (.14 + .05 * rang('detente')))


def fx(base):
    f = dict(base)
    eq = 1.0 - .08 * rang('equilibre')
    dt_ = 1.0 - detente()
    for k in ('balance', 'derive', 'roulis'):
        f[k] = f[k] * eq * dt_
    for k in ('trebuche', 'chute'):
        f[k] = f[k] * mult_chute()
    f['hoquet'] = f['hoquet'] * mult_hoquet()
    # concentration : image a peine plus nette ; tete qui tourne : vagues + roulis
    c = NIC['conc']
    f['flou'] = f['flou'] * (1 - .15 * c)
    f['double'] = f['double'] * (1 - .12 * c)
    t = NIC['tete']
    f['vague'] = min(1.0, f['vague'] + t * .45)
    f['roulis'] = min(1.0, f['roulis'] + t * .5)
    f['ecran'] = min(1.0, f['ecran'] + t * .25)
    return f


def bonus_tchatche():
    """bonus de reussite dans les dialogues (0 a ~0,3) : concentration (15 % max) + aura + tchatche."""
    b = .15 * NIC['conc'] + NIC['aura'] / 100.0 * .12
    e = G.soiree.IV.etat
    if 2 <= e <= 7:
        b += .04 * rang('tchatche_alc')
    try:
        b += G.cannabis.bonus_dialogue()          # beuh : plus à l'aise ; parano : beaucoup moins
    except Exception:
        pass
    try:
        if G.substances.k_lsd() > .2:
            b += .04 * rang('guide')
    except Exception:
        pass
    return b


def libelle_bonus():
    parts = []
    if NIC['conc'] > .02:
        parts.append('Concentration +%d %%' % round(15 * NIC['conc']))
    if NIC['aura'] > 2:
        parts.append('Aura %d' % round(NIC['aura']))
    e = G.soiree.IV.etat
    if 2 <= e <= 7 and rang('tchatche_alc'):
        parts.append('Tchatche +%d %%' % (4 * rang('tchatche_alc')))
    return '  ·  '.join(parts) if parts else None


# etats de nicotine (seuil de nicotine dans le sang, nom, couleur) : noms volontairement absurdes
ETATS_NIC = [(0.0, 'Poumons de bébé phoque', '#8f9aa6'), (.05, 'Petite vapeur zen', '#5fd3c4'),
             (.3, 'Cow-boy de supérette', '#7fd0ff'), (.55, 'Manège enchanté', '#ffa0c8'),
             (.8, 'Locomotive à vapeur', '#ff8a3d'), (1.0, 'Cendrier humain', '#ff5a4a')]


def etat_nic():
    s_ = NIC['sang']
    e = ETATS_NIC[0]
    for x in ETATS_NIC:
        if s_ >= x[0]:
            e = x
    return e


def duree_conc():
    return 60.0 + 15.0 * rang('pause')


# ---------------------------------------------------------------------------
#  BOUFFEES
# ---------------------------------------------------------------------------
def bouffee(prestige=.3):
    """appelee a chaque bouffee de clope du joueur."""
    j = G.joueur
    IV = G.soiree.IV
    tol = tolerance()
    NIC['conc'] = min(1.0, NIC['conc'] + .34)
    NIC['sang'] = min(1.5, NIC['sang'] + .13)
    gagner_xp('nicotine', 4)
    # trop de clopes d'un coup pour un debutant : tete qui tourne, puis nausee
    sens = (1 - .8 * tol) * (1 - .25 * rang('coeur'))
    if NIC['sang'] > .35:
        NIC['tete'] = min(1.0, NIC['tete'] + .14 * sens)
    if NIC['sang'] > .6:
        IV.nausee = min(1.2, IV.nausee + .09 * sens * .6)
        NIC['nausee'] += .09 * sens * .6
        if sens > .4 and rng.random() < .4:
            j.dire(rng.choice(["Oula... ça tourne...", "J'aurais pas dû enchaîner...", "Ma tête..."]), 1.8, '#ffa0c8')
    # toux (de moins en moins avec l'habitude)
    p_toux = .55 * max(.22, 1 - tol * 1.1) * (1 - .22 * rang('gorge'))
    if rng.random() < p_toux:
        j.dire(rng.choice(['Kof kof !', 'KOF KOF KOF', 'Ça gratte...', '*tousse ses poumons*']), 1.4)
        G.son.jouer('toux', (j.x, 1.6, j.z), .8)
        j.corps.impulsion((0, 1.0, 0), [G.Ph.TORSE, G.Ph.TETE])
        NIC['aura'] = max(0.0, NIC['aura'] - 3)
    # trou de boulette (rare)
    p_trou = .06 * max(.25, 1 - tol) * (1 - .35 * rang('doigts'))
    if rng.random() < p_trou:
        trou_boulette()
    # aura : seulement si on sait fumer
    if rang('aguerri'):
        gain = 3.5 * prestige * (1 + .25 * rang('charisme')) * (.6 + .4 * tol)
        NIC['aura'] = min(100.0, NIC['aura'] + gain)


def fin_clope():
    gagner_xp('nicotine', 6)


_SURF = {}


def _surface_torse(L):
    """les points du devant du sweat (pas la peau, pas le cou) : (positions, normales), repère du torse."""
    key = id(L)
    if key in _SURF:
        return _SURF[key]
    import persos as PS
    import numpy as np
    mb = PS.torse_mesh(L)
    V, N, C = mb.arrays()
    peau = np.array(F_rgb(L['peau']))
    dc = np.abs(C[:, :3] - peau).sum(1)
    ok = (N[:, 2] > .55) & (V[:, 1] > .08) & (V[:, 1] < .42) & (dc > .08) & (np.abs(V[:, 0]) < .2)
    _SURF[key] = (V[ok], N[ok])
    return _SURF[key]


def F_rgb(c):
    import formes as F
    return F.rgb(c)[:3]


def _m_trou(r, rr):
    """un vrai trou de brûlure : le tissu fondu en bord irrégulier, carbonisé, des fibres, et le noir au milieu.
    Dans le plan x/y, face vers +z."""
    import formes as F
    import numpy as np
    mb = F.MB()
    n = 22
    ph = [rr.uniform(0, 6.3) for _ in range(3)]

    def anneau(rayon, irr, z, col):
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            w = .6 * math.sin(2 * a + ph[0]) + .4 * math.sin(3 * a + ph[1]) + .25 * math.sin(5 * a + ph[2])
            k = rayon * (1 + irr * w + rr.uniform(-.05, .05))
            pts.append((math.cos(a) * k, math.sin(a) * k * .85, z))
        cx = cy = 0.0
        V, N = [], []
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            V += [(cx, cy, z), p, q]
            N += [(0, 0, 1)] * 3
        mb.add(np.array(V), np.array(N), col)
    anneau(r * 1.9, .3, .0, '#5a3a22')             # le tissu roussi autour
    anneau(r * 1.35, .28, .0007, '#2a1810')        # le bord carbonisé, bosselé
    anneau(r * 1.08, .22, .0013, '#9a5a22')        # le liseré fondu (orangé)
    anneau(r * .92, .24, .0019, '#100a06')         # le trou
    anneau(r * .5, .2, .0023, '#040302')
    for _ in range(5):                             # des fibres fondues qui dépassent
        a = rr.uniform(0, 2 * math.pi)
        x0, y0 = math.cos(a) * r * .95, math.sin(a) * r * .8
        x1, y1 = math.cos(a) * r * 1.55, math.sin(a) * r * 1.3
        mb.capsule((x0, y0, .0016), (x1, y1, .0016), .0009, '#2a1a10', seg=4, rings=2)
    return mb


def trou_boulette():
    """une braise tombe sur tes habits : un petit trou brûlé, collé au sweat (pour toujours)."""
    j = G.joueur
    if NIC['trous'] >= 14:
        return
    NIC['trous'] += 1
    rr = random.Random(rng.random())
    r = rr.uniform(.006, .011)
    mb = _m_trou(r, rr)
    e = Entity(shader=G.RD.MONDE)
    mb.node('trou').reparent_to(e)
    try:
        e.reparent_to(j.rig.torse)
    except Exception:
        e.parent = j.rig.torse
    try:
        V, N = _surface_torse(j.L)
        i = rr.randrange(len(V))
        p, nrm = V[i], N[i]
    except Exception:
        p, nrm = (rr.uniform(-.12, .12), rr.uniform(.12, .38), .2), (0.0, 0.0, 1.0)
    import numpy as np
    nrm = np.array(nrm, float)
    nrm /= max(1e-6, np.linalg.norm(nrm))
    from panda3d.core import LMatrix4f
    z = nrm
    x = np.cross((0.0, 1.0, 0.0), z)
    if np.linalg.norm(x) < 1e-4:
        x = np.array([1.0, 0.0, 0.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    a = rr.uniform(0, 2 * math.pi)                                    # tourné au hasard autour de la normale
    x, y = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
    o = np.array(p, float) + z * .0022
    e.setMat(LMatrix4f(*x, 0, *y, 0, *z, 0, *o, 1))
    TROUS.append(e)
    j.dire(rng.choice(["AÏE ! Un trou de boulette dans mon sweat !", "Nooon, mon sweat préféré !",
                       "Une braise ! Ça brûle !"]), 2.2, '#ffb04d')
    G.combat.madness(10, 'Trou de boulette dans son sweat')
    G.UI.notif('Trou de boulette ! (%d sur tes habits)  Ça arrive moins quand on sait fumer.' % NIC['trous'],
               color.hex('#ffb04d'), 3.5)


# ---------------------------------------------------------------------------
#  ALCOOL : XP
# ---------------------------------------------------------------------------
def a_bu(grammes):
    gagner_xp('alcool', grammes * .6)


def nouvel_etat(e):
    if e not in NIC['etats_vus'] and e > 0:
        NIC['etats_vus'].add(e)
        gagner_xp('alcool', 12)


def a_vomi():
    gagner_xp('alcool', 10)


# ---------------------------------------------------------------------------
#  UNE FRAME
# ---------------------------------------------------------------------------
def maj(dt):
    NIC['conc'] = max(0.0, NIC['conc'] - dt / duree_conc())
    NIC['sang'] = max(0.0, NIC['sang'] - dt * .0045)
    NIC['tete'] = max(0.0, NIC['tete'] - dt * .045)
    NIC['aura'] = max(0.0, NIC['aura'] - dt * .12 * (1 - .3 * rang('charisme')))
    NIC['nausee'] = max(0.0, min(NIC['nausee'] - dt * .06 * 1.8, G.soiree.IV.nausee))
    IV = G.soiree.IV
    IV.mult_nausee = mult_nausee()
    IV.mult_elim = mult_elim()
