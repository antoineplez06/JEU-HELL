# -*- coding: utf-8 -*-
"""
CORPS (V15) - la physiologie commune à toutes les substances, et la POLYCONSOMMATION.

On calcule à chaque instant la dose de chaque produit dans le corps (alcool en g/L, nicotine, cannabis, cocaïne,
cocaéthylène, taz, LSD, poppers) et on en tire :
  - la température du corps (hyperthermie : surtout taz + danse/course + pas d'eau ; très dur à atteindre),
  - l'hydratation et le sodium (boire trop d'eau sous taz : hyponatrémie ; très dur à atteindre aussi),
  - le cœur (pouls : stimulants, cocaéthylène, effort ; palpitations au-delà de 150),
  - les INTERACTIONS entre produits, inspirées du réel et dosées (chaque effet monte avec les deux doses) :
      alcool + cocaïne   -> cocaéthylène (le foie fabrique un 3e produit) : plus d'euphorie, plus agressif, cœur
                            qui force, effet de « fausse sobriété » (on se sent moins bourré qu'on ne l'est), et
                            l'overdose de coke arrive plus tôt ;
      alcool + cannabis  -> le joint tape plus fort, la tête tourne, nausée (« bad trip » de l'alcool + beuh) ;
      alcool + taz       -> déshydratation et surchauffe plus rapides, l'alcool se sent moins ;
      cocaïne + taz      -> cœur et température qui grimpent, risque sérotoninergique un peu plus haut ;
      LSD + taz          -> visuels et euphorie plus forts (« candyflip ») ;
      LSD + cannabis     -> visuels plus forts, parano ;
      poppers + alcool   -> la tension chute : voile noir, on peut tomber ;
      poppers + stimulants -> le cœur s'emballe ;
      nicotine + alcool  -> on fume plus vite, la nicotine écœure plus vite.
C'est un jeu : ces règles s'inspirent de vrais effets (et de leurs dangers), les chiffres sont des règles de jeu.
"""
import math
import random
from ursina import color

G = None
rng = random.Random(37)
S = dict(temp=37.0, eau=1.0, na=140.0, coeur=72.0, ce=0.0, msg_t=0.0, palier_t=-1, palier_e=-1, palier_n=-1,
         crise=None, crise_t=0.0, effort=0.0, vu=set(), inter=[], fausse_sob=0.0, sueur=0.0)
# paliers de température / de sodium (texte, couleur)
PALIERS_T = [(38.5, "Tu as très chaud. Une pause et de l'eau, peut-être ?", '#ffd166'),
             (39.5, "Coup de chaleur qui arrive : la tête tourne, tu transpires à grosses gouttes.", '#ff9a4d'),
             (40.5, "HYPERTHERMIE : tu ne penses plus droit. Arrête-toi, mets-toi au frais, bois (un peu).", '#ff5f52')]
PALIERS_NA = [(133.0, "Mal de crâne, nausée... tu as bu énormément d'eau.", '#9fe0d8'),
              (128.0, "Tu es confus, tu as envie de vomir : trop d'eau, le sel du sang chute.", '#7fd0ff'),
              (124.0, "Tu tiens à peine debout. Arrête de boire de l'eau !", '#5fa0ff')]


def init(g):
    global G
    G = g


# ---------------------------------------------------------------------------------------------- les doses
def doses():
    """les doses en cours, chacune sur son échelle (alcool en g/L ; les autres 0..1+ = intensité)."""
    SU = G.substances
    try:
        kt, dt_ = G.taz.k_effet(), G.taz.dose_active()
    except Exception:
        kt, dt_ = 0.0, 0.0
    return dict(alcool=G.soiree.IV.bac, nicotine=G.competences.NIC['sang'], cannabis=SU.k_joint(),
                coke=SU.k_coke(), coke_traces=SU.S['coke_traces'], ce=S['ce'], taz=kt, taz_dose=dt_,
                lsd=SU.k_lsd(), poppers=SU.k_pop(), snus=G.nicotine.k_snus() if hasattr(G, 'nicotine') else 0.0)


def _lim(x):
    return max(0.0, min(1.0, x))


def interactions(d=None):
    """[(clé, intensité 0..1, nom, description)] des mélanges actifs."""
    d = d or doses()
    a = _lim(d['alcool'] / 1.2)
    out = []

    def add(k, v, nom, desc):
        if v > .05:
            out.append((k, min(1.0, v), nom, desc))
    add('cocaethylene', _lim(d['ce'] / .6), 'Alcool + cocaïne',
        "Ton foie fabrique du cocaéthylène : euphorie, agressivité, le cœur force, tu te crois moins bourré.")
    add('crossfade', a * d['cannabis'] * 1.3, 'Alcool + cannabis', "Le joint tape plus fort, la tête tourne, ça écœure.")
    add('taz_alcool', a * d['taz'] * 1.2, 'Alcool + taz', "Tu te déshydrates et tu chauffes plus vite.")
    add('coke_taz', d['coke'] * d['taz'] * 1.5, 'Cocaïne + taz', "Le cœur et la température grimpent.")
    add('candyflip', d['lsd'] * d['taz'] * 1.4, 'LSD + taz', "Les couleurs et l'euphorie explosent.")
    add('lsd_beuh', d['lsd'] * d['cannabis'] * 1.4, 'LSD + cannabis', "Les visuels redoublent... et la parano avec.")
    add('poppers_alcool', d['poppers'] * a * 1.3, 'Poppers + alcool', "La tension chute : voile noir, attention à la chute.")
    add('poppers_stim', d['poppers'] * max(d['coke'], d['taz']) * 1.5, 'Poppers + stimulants',
        "Le cœur s'emballe.")
    add('nicotine_alcool', _lim(d['nicotine'] / .6) * a, 'Nicotine + alcool',
        "Tu fumes plus vite et la nicotine t'écœure plus vite.")
    return out


def k_inter(cle):
    for k, v, _, _ in S['inter']:
        if k == cle:
            return v
    return 0.0


def mult_cannabis():
    """alcool + cannabis : le joint tape plus fort."""
    return 1.0 + .45 * k_inter('crossfade')


def mult_psy():
    return 1.0 + .35 * k_inter('candyflip') + .3 * k_inter('lsd_beuh')


def seuil_od_coke():
    """avec le cocaéthylène, l'overdose de coke arrive plus tôt (10 traces -> jusqu'à 8)."""
    return 10.0 - 2.0 * _lim(S['ce'] / .8)


def fausse_sobriete():
    """0..1 : de combien les effets VISIBLES de l'alcool sont masqués (coke, taz)."""
    return S['fausse_sob']


def risque_serotonine():
    """bonus de risque de syndrome sérotoninergique (cocaïne + taz)."""
    return .12 * k_inter('coke_taz')


# ---------------------------------------------------------------------------------------------- boire
def boire(cl, degre, cle=''):
    """une gorgée : l'eau hydrate (et dilue le sodium si on boit beaucoup trop, surtout sous taz) ;
    l'alcool déshydrate un peu (il fait pisser)."""
    if cl <= 0:
        return
    eau = cl * (1 - degre / 100.0)
    alcool = cl * degre / 100.0
    S['eau'] = min(1.45, S['eau'] + eau / 140.0 * (1 + .2 * G.competences.rang('gorgee_eau')) - alcool / 25.0)
    try:
        kt = G.taz.k_effet()
    except Exception:
        kt = 0.0
    if S['eau'] > 1.05:                                     # au-delà de ce dont le corps a besoin : ça dilue
        S['na'] -= eau * (.012 + .045 * min(1.0, kt))
    S['temp'] -= eau * .004 * (1.0 if cle == 'eau' else .6)  # une boisson fraîche rafraîchit un peu


# ---------------------------------------------------------------------------------------------- une frame
def _activite():
    j = G.joueur
    if G.JS.get('danse'):
        return .8
    v = getattr(j, 'vit', 0.0)
    if v > 3.2:
        return 1.0
    if v > .5:
        return .25
    return 0.0


def maj(dt):
    if G.combat.PV.get('mort') or G.minijeu():
        return
    d = doses()
    S['inter'] = interactions(d)
    kt, kc, a = d['taz'], d['coke'], d['alcool']
    act = _activite()
    S['effort'] += (act - S['effort']) * min(1.0, dt * .5)
    club = .25 if G.JS.get('in_club') else 0.0
    # --- cocaéthylène : se forme quand alcool et cocaïne sont là en même temps, s'élimine lentement
    S['ce'] = max(0.0, S['ce'] + dt * (.004 * min(a, 2.5) * kc) - dt * S['ce'] * .004)
    S['fausse_sob'] = _lim(.35 * kc + .25 * kt + .3 * _lim(S['ce'] / .6))
    # --- température
    prod = (S['effort'] + club * .3) * .009 * (1 + 1.6 * kt * (1 - .12 * G.competences.rang('thermostat'))
                                              + .6 * kc + .4 * k_inter('taz_alcool') + .5 * k_inter('coke_taz'))
    refroid = (S['temp'] - 37.0) * .012 * (.25 + .75 * min(1.0, S['eau'])) * (1 - .35 * kt)
    if S['temp'] < 37.0:
        refroid = (S['temp'] - 37.0) * .02
    S['temp'] += dt * (prod - refroid)
    if G.taz.syndrome_actif():
        S['temp'] += dt * .055                                # le syndrome sérotoninergique fait flamber
    # --- eau : on transpire (effort, chaleur, taz), l'alcool fait pisser
    perte = .28 * (.00025 + .0022 * S['effort'] + .0016 * max(0.0, S['temp'] - 37.2)) * (1 + .8 * kt) * \
        (1 + .25 * min(a, 2.0) + .6 * k_inter('taz_alcool'))
    S['eau'] = max(0.0, S['eau'] - dt * perte)
    S['sueur'] = _lim((S['temp'] - 37.6) / 2.0)
    # --- sodium : les reins rattrapent tout doucement (presque pas sous taz : l'hormone qui retient l'eau)
    S['na'] += (140.0 - S['na']) * dt * .006 * (1 - .85 * min(1.0, kt))
    # --- cœur
    cible = 72 + 34 * kc + 30 * kt + 30 * _lim(S['ce'] / .6) + 14 * _lim(d['nicotine'] / .8) + 22 * d['poppers'] \
        + 42 * S['effort'] + 6 * min(a, 2.5) + 25 * k_inter('coke_taz') + 30 * k_inter('poppers_stim') \
        + 18 * max(0.0, S['temp'] - 38.5) - 4 * d['cannabis']
    S['coeur'] += (cible - S['coeur']) * min(1.0, dt * .6)
    # --- poppers + alcool : voile noir
    vp = k_inter('poppers_alcool') * (.3 if G.competences.rang('tension') else 1.0)
    if vp > .3 and rng.random() < dt * .08 * vp and G.joueur.etat == 'ok':
        G.soiree.ETAT['flash'] = .8
        G.soiree.ETAT['flash_col'] = (0.0, 0.0, 0.0)
        G.joueur.dire(rng.choice(["Woh... tout est noir...", "*voile noir*", "Je... je vais tomber..."]), 1.8)
        if rng.random() < .4:
            G.joueur.ko(1.2, (0, 0, 0))
    _paliers()
    _crises(dt)
    _nouvelles_interactions()


def _paliers():
    t = S['temp']
    i = max([k for k, (s, _, _) in enumerate(PALIERS_T) if t >= s] or [-1])
    if i > S['palier_t']:
        G.UI.notif(PALIERS_T[i][1], color.hex(PALIERS_T[i][2]), 4.5)
        G.joueur.dire(rng.choice(["Il fait CHAUD.", "J'ai trop chaud...", "*s'essuie le front*", "J'étouffe..."]), 2)
    S['palier_t'] = i if i > S['palier_t'] or t < (PALIERS_T[S['palier_t']][0] - .5 if S['palier_t'] >= 0 else 0) \
        else S['palier_t']
    n = S['na']
    k = max([q for q, (s, _, _) in enumerate(PALIERS_NA) if n <= s] or [-1])
    if k > S['palier_n']:
        G.UI.notif(PALIERS_NA[k][1], color.hex(PALIERS_NA[k][2]), 4.5)
    S['palier_n'] = k if k > S['palier_n'] or n > (PALIERS_NA[S['palier_n']][0] + 2 if S['palier_n'] >= 0 else 999) \
        else S['palier_n']


def _nouvelles_interactions():
    for k, v, nom, desc in S['inter']:
        if v > .35 and k not in S['vu']:
            S['vu'].add(k)
            G.UI.banniere('MÉLANGE', nom, desc, '#ff8fd0')
            try:
                G.competences.gagner_xp('melanges', 25)
            except Exception:
                pass


# ---------------------------------------------------------------------------------------------- crises
def _crises(dt):
    """coup de chaleur (> 41,5 °C) ou hyponatrémie (< 122) : on s'effondre ; grande chance d'y rester."""
    c = S['crise']
    if S.get('sans_crise'):                                     # (tests des courbes)
        return
    if c is None:
        if S['temp'] >= 41.5:
            _debut('chaleur')
        elif S['na'] <= 122.0:
            _debut('eau')
        return
    S['crise_t'] += dt
    t = S['crise_t']
    j = G.joueur
    if t < 6.0:
        j.reste_mou = True
        G.secousse(.25)
        return
    if not S.get('crise_fin'):
        S['crise_fin'] = True
        mort = rng.random() < (.6 if c == 'chaleur' else .5)
        cause = ('Hyperthermie : coup de chaleur (taz, danse, pas assez d\'eau)' if c == 'chaleur'
                 else "Hyponatrémie : beaucoup trop d'eau bue sous taz")
        if mort:
            G.combat.mourir(cause)
        else:
            G.UI.gros('HÔPITAL', 'Les pompiers te récupèrent juste à temps. ' +
                      ('Couverture de survie, glace, perfusion.' if c == 'chaleur' else 'Perfusion de sel, scanner.') +
                      ' Tu as eu énormément de chance.', color.hex('#ff9a4d'), 5.5)
            G.au_depart()
            reinit()
        j.reste_mou = False
        S['crise'] = None
        S['crise_fin'] = False


def _debut(c):
    S['crise'] = c
    S['crise_t'] = 0.0
    j = G.joueur
    j.ko(5.0, (0, 0, 0))
    j.reste_mou = True
    G.UI.gros('COUP DE CHALEUR' if c == 'chaleur' else 'CONVULSIONS',
              'Ton corps lâche : %s' % ('41,5 °C' if c == 'chaleur' else "le sel du sang s'est effondré"),
              color.hex('#ff5f52'), 5.0)


def reinit():
    S.update(temp=37.0, eau=1.0, na=140.0, coeur=72.0, ce=0.0, palier_t=-1, palier_n=-1, effort=0.0)


# ---------------------------------------------------------------------------------------------- écran et HUD
def fx(f):
    """ce que le corps ajoute à l'écran : chaleur (bords rouges, air qui ondule), confusion, cœur qui cogne."""
    f = dict(f)
    ch = _lim((S['temp'] - 38.6) / 2.6)
    f['chaleur'] = max(f.get('chaleur', 0.0), ch)
    tr = max(_lim((133.0 - S['na']) / 9.0), _lim((S['temp'] - 40.2) / 1.2))
    f['trouble'] = max(f.get('trouble', 0.0), tr)
    f['flou'] = min(1.0, f.get('flou', 0.0) + .4 * tr + .3 * ch)
    if S['coeur'] > 150:
        f['pulse'] = max(f.get('pulse', 0.0), _lim((S['coeur'] - 150) / 50))
    f['tourne'] = min(1.0, f.get('tourne', 0.0) + .35 * k_inter('crossfade'))
    # fausse sobriété : la coke et le taz masquent une partie des effets visibles de l'alcool
    m = 1 - .55 * S['fausse_sob']
    for k in ('double', 'vague', 'roulis', 'tunnel'):
        if k in f:
            f[k] *= m
    return f


def infos_hud():
    """(température, eau 0..1, pouls) pour la jauge du corps (affichée quand ça devient intéressant)."""
    return S['temp'], min(1.0, S['eau']), S['coeur'], S['na']


def interessant():
    return S['temp'] > 37.9 or S['eau'] < .6 or S['coeur'] > 120 or S['na'] < 136 or bool(S['inter'])
