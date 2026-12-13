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
PTS = {k: dict(xp=0.0, niv=1, pts=0, total=0.0) for k in ('alcool', 'nicotine', 'debrouille')}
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
    return 55 + 40 * n


def gagner_xp(cle, n):
    if n <= 0:
        return
    P = PTS[cle]
    P['xp'] += n
    P['total'] += n
    while P['xp'] >= xp_niveau(P['niv']):
        P['xp'] -= xp_niveau(P['niv'])
        G.son.jouer('niveau', None, .7, var=0)
        P['niv'] += 1
        P['pts'] += 1
        nom = {'alcool': 'Alcool', 'nicotine': 'Nicotine', 'debrouille': 'Débrouille'}.get(cle, cle)
        import noms_jauges
        G.UI.notif('%s niveau %d : « %s » !  +1 point  [%s]' % (nom, P['niv'], noms_jauges.titre_niveau(cle, P['niv']),
                                                              G.nt('competences')),
                   color.hex({'alcool': '#ffb03a', 'nicotine': '#7fd0ff'}.get(cle, '#7dffb0')), 5)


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
        IV.nausee = min(1.2, IV.nausee + .09 * sens)
        NIC['nausee'] += .09 * sens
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


def trou_boulette():
    """une braise tombe sur tes habits : un petit trou brule (pour toujours)."""
    import formes as F
    j = G.joueur
    if NIC['trous'] >= 14:
        return
    NIC['trous'] += 1
    mb = F.MB()
    r = rng.uniform(.014, .024)
    mb.disc((0, 0, 0), r * 1.5, '#5a3a24', 12, M=F.rot_x(90))
    mb.disc((0, 0, .001), r * 1.15, '#2a1a10', 12, M=F.rot_x(90))
    mb.disc((0, 0, .002), r * .75, '#0e0a08', 10, M=F.rot_x(90))
    e = Entity(shader=G.RD.MONDE)
    n = mb.node('trou')
    n.reparent_to(e)
    lw = j.L.get('large', 1.0)
    try:
        e.reparent_to(j.rig.torse)
    except Exception:
        e.parent = j.rig.torse
    y = rng.uniform(.25, .47)
    e.setPos(rng.uniform(-.15, .15) * lw, y, .226)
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
    NIC['nausee'] = max(0.0, min(NIC['nausee'] - dt * .06, G.soiree.IV.nausee))
    IV = G.soiree.IV
    IV.mult_nausee = mult_nausee()
    IV.mult_elim = mult_elim()
