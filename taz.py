# -*- coding: utf-8 -*-
"""
TAZ (MDMA) - V15, tout refait à la demande d'Enzo.

Temps : 1 h de vraie vie ≈ 72 s de jeu (comme le LSD : 10 h -> 12 min).
  - on avale (mini-jeu taz_jeu : couper, choisir les morceaux, avaler avec une boisson) ;
  - ~35 s : rien (ça se digère) ; la MONTÉE arrive vers 1 h (≈ 75 s) ; si on en a trop pris, pendant la montée
    on n'arrive plus vraiment à parler ;
  - PLATEAU (~2 h 30 ≈ 3 min) : « en pétard » : il veut parler à tout le monde, câliner tout le monde (tout le monde
    est son ami), il danse comme un fou et mieux que les autres, il court plus vite, il se sent super léger, il
    parle vite, ses pupilles sont grandes ouvertes, et il serre les dents (ou mâche son chewing-gum comme une vache) ;
    l'écran a un flou stroboscopique (des traînées nettes derrière ce qui bouge) ;
  - REDESCENTE (~1 h 15 ≈ 1 min 30) : fatigue, coup de blues, mâchoire en vrac.
Doses (en « taz » : 1 = un cachet entier ; on peut en couper) : au-delà de 3 taz actifs en même temps, risque de
SYNDROME SÉROTONINERGIQUE (agitation, tremblements, raideur, fièvre, confusion) : dans le jeu, il a de grandes
chances d'en mourir. Les reprises font de moins en moins planer (tolérance)... mais la toxicité, elle, s'additionne.
Hyperthermie et eau : voir corps.py.
C'est un jeu : ces chiffres sont des règles de jeu inspirées des vrais effets et des vrais dangers.
"""
import math
import random
from ursina import color

G = None
rng = random.Random(1983)
H = 72.0                         # 1 h de vraie vie
LATENCE = 35.0                   # rien avant ~30 min
MONTEE = 75.0                    # montée finie vers 1 h
PLATEAU = MONTEE + 180.0         # ~2 h 30 de plateau
FIN = PLATEAU + 90.0             # redescente ~1 h 15
SEUIL_SYNDROME = 3.0
PRISES = []                      # [dict(t=, dose=, testee=False)]
S = dict(tol=0.0, total=0.0, syndrome=None, syndrome_t=0.0, parle_t=8.0, deja=set(), ligne_t=0.0, phase='rien',
         ancienne_phase='rien', strobe=0.0, cam_prev=None, strobe_v=(0.0, 0.0), descente_dit=False, calins=0)

LIGNES_PLATEAU = ["T'es trop beau, sérieux. Non mais vraiment.", "Je t'aime, mec. Je vous aime TOUS.",
                  "Elle est incroyable cette soirée, non ?! NON ?!", "Viens on fait un câlin, ça va être trop bien.",
                  "On est tous connectés en vrai, t'as remarqué ?", "Ton pull ! Il est trop doux ! Je peux toucher ?",
                  "Cette musique... elle me parle à MOI.", "T'es mon meilleur pote. On se connaît pas mais t'es mon meilleur pote.",
                  "Faut qu'on se revoie, toi et moi. Genre demain. Genre toute la vie."]
LIGNES_MONTEE = ["Oh... ça monte...", "Wouah. Wouah wouah wouah.", "J'ai chaud aux mains, c'est normal ?",
                 "Je sens mes cheveux. Tous.", "Attends attends attends... OUI."]
MUMBLE = ["Hhhh... wouah... je...", "*souffle* ...attends...", "C'est... c'est... hhh...", "Je... *mâchoire qui claque*",
          "Mmh... ouais... non... hhh.", "*n'arrive pas à finir sa phrase*"]
LIGNES_DESCENTE = ["Je redescends... j'ai le seum.", "Pourquoi tout est triste d'un coup ?", "Ma mâchoire... aïe.",
                   "J'ai envie de rentrer. Et de pleurer. Et de rentrer."]
REPONSES = ["Haha, merci ! Toi aussi !", "Euh... ok, câlin rapide alors.", "Trop mignon. T'as pris quoi, toi ?",
            "Moi aussi je t'aime, inconnu !", "T'es chelou... mais t'es gentil.", "Ouais, la soirée est ouf !"]


def init(g):
    global G
    G = g


# ---------------------------------------------------------------------------------------------- pharmaco
def _courbe(a):
    """intensité d'UNE prise, a secondes après l'avoir avalée."""
    if a < LATENCE:
        return 0.0
    if a < MONTEE:
        u = (a - LATENCE) / (MONTEE - LATENCE)
        return u * u * (3 - 2 * u)
    if a < PLATEAU:
        return 1.0
    if a < FIN:
        u = 1 - (a - PLATEAU) / (FIN - PLATEAU)
        return u * u * (3 - 2 * u)
    return 0.0


def _now():
    return G.game['t']


def dose_active():
    """somme des doses en train d'agir (en taz) : c'est elle qui compte pour la toxicité."""
    t = _now()
    return sum(p['dose'] * _courbe(t - p['t']) for p in PRISES)


def dose_qui_monte():
    t = _now()
    return sum(p['dose'] for p in PRISES if LATENCE * .6 <= t - p['t'] < MONTEE)


def k_effet():
    """intensité ressentie (0..1+) : la tolérance émousse l'euphorie des reprises."""
    a = dose_active()
    if a <= 0:
        return 0.0
    k = 1 - math.exp(-1.6 * a)                       # 1 taz ≈ .8 ; 2 ≈ .96
    return k * max(.15, 1 - S['tol'])


def phase():
    if not PRISES:
        return 'rien'
    t = _now()
    ages = [t - p['t'] for p in PRISES if t - p['t'] < FIN]
    if not ages:
        return 'rien'
    if any(MONTEE <= a < PLATEAU for a in ages):
        return 'plateau'
    if any(LATENCE <= a < MONTEE for a in ages):
        return 'montee'
    if any(PLATEAU <= a for a in ages):
        return 'descente'
    return 'latence'


def avaler(dose):
    """appelé par le mini-jeu quand on a avalé des morceaux (dose en taz)."""
    if dose <= 0:
        return
    PRISES.append(dict(t=_now(), dose=dose, testee=False))
    S['total'] += dose
    S['tol'] = min(.75, S['tol'] + .14 * dose * (1 - .25 * G.competences.rang('atterrissage')))
    S['descente_dit'] = False
    G.combat.madness(int(30 + 25 * dose), 'Avaler %s taz' % _fr(dose))
    try:
        G.competences.gagner_xp('taz', 12 + 10 * dose)
    except Exception:
        pass
    try:
        G.substances.S['dents_perdu'] = 0.0
    except Exception:
        pass


def _fr(x):
    return ('%.2f' % x).rstrip('0').rstrip('.').replace('.', ',')


def total_avale_actif():
    """ce qui est avalé et pas encore éliminé (pour prévenir le joueur dans le mini-jeu)."""
    t = _now()
    return sum(p['dose'] for p in PRISES if t - p['t'] < PLATEAU)


# ---------------------------------------------------------------------------------------------- syndrome sérotoninergique
def syndrome_actif():
    return S['syndrome'] is not None


def _tester_syndrome():
    """quand une prise arrive au bout de sa montée : au-delà de 3 taz actifs, on peut faire le syndrome."""
    t = _now()
    for p in PRISES:
        if not p['testee'] and t - p['t'] >= MONTEE:
            p['testee'] = True
            a = dose_active()
            if a > SEUIL_SYNDROME and S['syndrome'] is None:
                ch = min(.92, .3 + .35 * (a - SEUIL_SYNDROME) + G.corps.risque_serotonine())
                if rng.random() < ch:
                    S['syndrome'] = 'debut'
                    S['syndrome_t'] = 0.0
                    G.UI.gros('SYNDROME SÉROTONINERGIQUE', 'Beaucoup trop de taz : ton corps s\'emballe.',
                              color.hex('#ff5f52'), 5)
                else:
                    G.UI.notif('%s taz actifs : ton cœur cogne, tu trembles... tu passes à côté du pire. Cette fois.'
                               % _fr(a), color.hex('#ff9a4d'), 5)


def _maj_syndrome(dt):
    if S['syndrome'] is None:
        return
    S['syndrome_t'] += dt
    t = S['syndrome_t']
    j = G.joueur
    if t < 16:                                              # agitation, tremblements, sueurs
        G.secousse(.08 + .01 * t)
        if rng.random() < dt * .5:
            j.dire(rng.choice(["Je... tremble...", "J'ai TROP chaud.", "Mon cœur... il va exploser...",
                               "*claque des dents*"]), 1.6, '#ff9a9a')
    elif t < 34:                                            # raideur, secousses musculaires, confusion
        G.secousse(.25)
        if rng.random() < dt * .7:
            j.ko(.6, (rng.uniform(-1, 1), 1.0, rng.uniform(-1, 1)))
    elif S['syndrome'] != 'fin':
        S['syndrome'] = 'fin'
        if rng.random() < .72:
            G.combat.mourir('Syndrome sérotoninergique (plus de 3 taz)')
        else:
            G.UI.gros('RÉANIMATION', "Les secours t'ont refroidi et sédaté à temps. Une chance sur quatre. "
                                     "Ne refais jamais ça.", color.hex('#ff9a4d'), 6)
            G.au_depart()
            reinit()
        S['syndrome'] = None


def reinit():
    del PRISES[:]
    S.update(syndrome=None, syndrome_t=0.0, phase='rien', strobe=0.0)
    try:
        G.corps.reinit()
    except Exception:
        pass


# ---------------------------------------------------------------------------------------------- parler
def parole_bloquee():
    """pendant la montée, s'il en a trop pris (> 1,5 taz qui montent), il n'arrive plus à parler."""
    return phase() in ('latence', 'montee') and dose_qui_monte() > 1.5 and k_effet() > .15


def filtre_parole(txt, dur):
    """ce que dit le joueur passe par ici : bloqué pendant une grosse montée, accéléré au plateau."""
    if txt.startswith('*'):
        return txt, dur
    if parole_bloquee():
        return rng.choice(MUMBLE), dur
    k = k_effet()
    if phase() == 'plateau' and k > .5:
        if rng.random() < .3:
            txt = rng.choice(["En vrai, ", "Attends attends, ", "Non mais sérieux, "]) + txt[0].lower() + txt[1:]
        return txt, max(.8, dur * (1 - .35 * k))           # il parle vite
    return txt, dur


def mult_danse():
    """amplitude de la danse : sous taz, il danse mieux et plus fort que tout le monde."""
    return 1.0 + .45 * (1 + .15 * G.competences.rang('danseur')) * k_effet() if phase() == 'plateau' else 1.0


def excite():
    """0..1 : à quel point il ne tient pas en place (plateau : selon la dose ; montée : un peu)."""
    ph = phase()
    if ph == 'plateau':
        return min(1.0, .35 + .4 * dose_active()) * min(1.0, k_effet() / .5)
    if ph == 'montee':
        return .4 * k_effet()
    return 0.0


def calin_auto():
    return phase() == 'plateau' and k_effet() > .45


# ---------------------------------------------------------------------------------------------- une frame
def maj(dt):
    if not PRISES and S['syndrome'] is None:
        S['strobe'] = max(0.0, S['strobe'] - dt)
        return
    t = _now()
    while PRISES and t - PRISES[0]['t'] > FIN + 5:
        PRISES.pop(0)
    _tester_syndrome()
    _maj_syndrome(dt)
    ph = phase()
    if ph != S['ancienne_phase']:
        _annonce(ph)
        S['ancienne_phase'] = ph
    k = k_effet()
    S['strobe'] += ((k if ph == 'plateau' else .3 * k) - S['strobe']) * min(1.0, dt * .8)
    j = G.joueur
    if j.etat != 'ok' or G.minijeu():
        return
    S['parle_t'] -= dt
    if ph == 'plateau' and k > .45 and S['parle_t'] <= 0:
        S['parle_t'] = rng.uniform(7, 13)
        _aller_vers_les_gens()
    elif ph == 'montee' and S['parle_t'] <= 0 and k > .1:
        S['parle_t'] = rng.uniform(9, 15)
        if j.btime <= 0:
            j.dire(rng.choice(LIGNES_MONTEE), 2.0, '#ff9ad0')
    elif ph == 'descente' and not S['descente_dit'] and k < .4:
        S['descente_dit'] = True
        j.dire(rng.choice(LIGNES_DESCENTE), 2.6, '#9fb0ff')


def _annonce(ph):
    msg = {'montee': ("Le taz commence à monter...", '#ff9ad0'),
           'plateau': ("Tu es EN PÉTARD : tout le monde est ton ami, tu veux danser et parler à tout le monde.", '#ff5fd0'),
           'descente': ("Tu redescends doucement...", '#9fb0ff')}.get(ph)
    if msg:
        G.UI.notif(msg[0], color.hex(msg[1]), 4)


def _aller_vers_les_gens():
    """au plateau : il parle à la personne la plus proche, lui fait des compliments, parfois un câlin."""
    j = G.joueur
    best, bd = None, 4.5
    for p in G.NPCS:
        ind = getattr(p, 'ind', None)
        if ind is None or not p.actif or p.etat != 'ok' or p.role in ('flic',):
            continue
        d = math.hypot(p.x - j.x, p.z - j.z)
        if d < bd:
            best, bd = p, d
    if j.btime <= 0:
        j.dire(rng.choice(LIGNES_PLATEAU), 2.2, '#ff9ad0')
    if best is not None:
        j.yaw = math.degrees(math.atan2(best.x - j.x, best.z - j.z))
        if id(best) not in S['deja'] and best.ind['relation'] < 2:
            S['deja'].add(id(best))
            G.dialogues.relation(best, 1)
        if not best.bul:
            best.dire(rng.choice(REPONSES), 2.4)
        if rng.random() < .35 and j.geste is None:
            j.geste, j.gt, j.geste_dur = 'calin', 0.0, 2.0
            best.geste, best.gt, best.geste_dur = 'calin', 0.0, 2.0
            S['calins'] += 1
            G.combat.madness(15, 'Câlin sous taz')


# ---------------------------------------------------------------------------------------------- écran
def maj_strobe():
    """vitesse de l'image (pour les traînées stroboscopiques) : d'après la rotation de la caméra."""
    from ursina import camera
    cs = getattr(G, 'cam_state', None) or {}
    yaw, pitch = cs.get('yaw', 0.0), cs.get('pitch', 0.0)
    prev = S['cam_prev']
    S['cam_prev'] = (yaw, pitch)
    if prev is None:
        return (0.0, 0.0)
    dy = ((yaw - prev[0] + 180) % 360) - 180
    dp = pitch - prev[1]
    fov = max(30.0, float(camera.fov))
    v = (-dy / (fov * 1.78), dp / fov)
    S['strobe_v'] = (S['strobe_v'][0] * .6 + v[0] * .4, S['strobe_v'][1] * .6 + v[1] * .4)
    return S['strobe_v']


def fx(f):
    f = dict(f)
    k = k_effet()
    f['strobe'] = S['strobe']
    if S['syndrome'] is not None:
        f['trouble'] = max(f.get('trouble', 0.0), min(1.0, S['syndrome_t'] / 20))
        f['flou'] = min(1.0, f.get('flou', 0.0) + .4)
    if phase() == 'montee':
        f['vague'] = min(1.0, f.get('vague', 0.0) + .25 * k)
    if parole_bloquee():
        f['flou'] = min(1.0, f.get('flou', 0.0) + .25)
    return f
