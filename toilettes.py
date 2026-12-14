# -*- coding: utf-8 -*-
"""
TOILETTES DE LA BOÎTE (V15, demandé par Enzo) - hommes et femmes, plus grandes, vraiment modélisées.
  - portes de cabine qui s'ouvrent, se ferment, se VERROUILLENT de l'intérieur (et une cabine est parfois
    occupée : on peut frapper) ;
  - se laver les mains au lavabo, faire pipi (urinoir ou cuvette), faire caca (assis), tirer la chasse ;
  - aller chez les FEMMES : si une femme te voit (hors d'une cabine fermée), elle t'engueule ; après
    3 avertissements, la sécurité te met dehors ;
  - les INTESTINS : ça monte doucement dans la soirée ; et si on a pris VRAIMENT beaucoup de coke (6 traces et
    plus), diarrhée : la cocaïne accélère le transit chez certaines personnes (urgence, crampes). Il faut trouver
    des toilettes à temps...
"""
import math
import random
from ursina import Entity, Vec3, color, destroy

G = None
rng = random.Random(1515)
PORTES = []                       # une par cabine
ETAT = dict(avert=0, avert_t=0.0, vu_t=0.0, mains_sales=False, action=None, action_t=0.0, siege=None,
            intestins=0.0, diarrhee=False, urgence_t=-1.0, gargouille_t=0.0, accident_t=0.0, remarque_t=0.0,
            femmes=[], chasse_t=0.0, dans_cabine=None)


def init(g):
    global G
    G = g


class Siege:
    """un « banc » d'une place pour s'asseoir sur la cuvette (réutilise s'asseoir / se lever du jeu)."""

    def __init__(self, x, z, rot):
        self.x, self.z, self.rot, self.in_park = x, z, rot, False
        f = math.radians(rot)
        self.fwd = (math.sin(f), 0.0, math.cos(f))


# ---------------------------------------------------------------------------------------------- construire
def creer():
    import formes as F
    import rendu as RD
    D = G.D
    for k, (zone, x0, x1, z0, z1, cote) in enumerate(D.DATA['cabines']):
        w = x1 - x0 - .1
        piv = Entity(position=(x0 + .05, 0, z0 + .02))
        mb = F.MB()
        col = '#7d5a8a' if zone == 'wc_h' else '#c86a9a'
        mb.rbox((w / 2, 1.0, 0), (w, 1.85, .04), .01, col)
        mb.box((w - .1, 1.0, -.03), (.03, .12, .02), '#c9c6dc')            # poignée côté salle
        mb.box((w - .1, 1.0, .03), (.03, .12, .02), '#c9c6dc')             # poignée côté cabine
        mb.box((w - .1, 1.2, -.024), (.05, .03, .01), '#2a2a32')           # le voyant (libre / occupé)
        e = Entity(parent=piv, shader=RD.MONDE)
        mb.node('porte_cabine').reparent_to(e)
        voy = Entity(parent=piv, model='quad', scale=(.05, .028), position=(w - .1, 1.2, -.031), shader=RD.LUMINEUX,
                     color=color.hex('#5fe08a'))
        voy.rotation_y = 180
        sol = D.solid(x0, x1, z0 - .03, z0 + .05, 2.0)
        sol[4] = True
        p = dict(zone=zone, x0=x0, x1=x1, z0=z0, z1=z1, piv=piv, voy=voy, sol=sol, ouverte=False, verrou=False,
                 ang=0.0, cible=0.0, occupee=False, siege=Siege((x0 + x1) / 2, z1 - .42, 180))
        PORTES.append(p)
    # une cabine occupée par toilettes (verrouillée, quelqu'un dedans) dans chaque pièce
    for zone in ('wc_h', 'wc_f'):
        cs = [p for p in PORTES if p['zone'] == zone]
        if cs:
            p = rng.choice(cs)
            p['occupee'] = True
            p['verrou'] = True
    G.maj_boites()


def creer_pnj(Perso, gens):
    """deux filles au miroir des toilettes des femmes (elles se remaquillent, elles te voient entrer)."""
    for k, (x, z) in enumerate(G.D.DATA['lavabos']['wc_f'][1:3]):
        ind = gens.generer(random.Random(880 + k), rng.choice(['influenceur', 'etudiant', 'gothique']), sexe='F',
                           prenom=['Inès', 'Jade'][k])
        p = Perso(ind['L'], x, z + .55, 180, role='barman', taille=ind['taille'])
        p.ind = ind
        p.home = (x, z + .55, 180)
        p.miroir = True
        ETAT['femmes'].append(p)
    return ETAT['femmes']


# ---------------------------------------------------------------------------------------------- utilitaires
def dans_cabine(x, z):
    for p in PORTES:
        if p['x0'] + .04 < x < p['x1'] - .04 and p['z0'] + .06 < z < p['z1']:
            return p
    return None


def cache():
    """vrai si le joueur est dans une cabine porte fermée (personne ne le voit)."""
    j = G.joueur
    p = dans_cabine(j.x, j.z)
    return p is not None and not p['ouverte']


def _porte_pres(j):
    best, bd = None, 1.15
    for p in PORTES:
        cx = (p['x0'] + p['x1']) / 2
        d = math.hypot(cx - j.x, p['z0'] - j.z)
        if d < bd:
            best, bd = p, d
    return best, bd


def _set_porte(p, ouverte):
    p['ouverte'] = ouverte
    p['cible'] = -105.0 if ouverte else 0.0
    p['sol'][4] = not ouverte
    G.son.jouer('porte', ((p['x0'] + p['x1']) / 2, 1.0, p['z0']), .45, rate=1.3 if ouverte else 1.0)
    G.maj_boites()


# ---------------------------------------------------------------------------------------------- actions
def ouvrir_porte(p):
    j = G.joueur
    if p['verrou']:
        if dans_cabine(j.x, j.z) is p:
            j.dire("C'est verrouillé... ah oui, c'est moi.", 1.6)
        j.geste, j.gt, j.geste_dur = 'poignee', 0.0, .8          # V29 : on essaie la poignée
        return
    j.geste, j.gt, j.geste_dur = 'poignee', 0.0, .8
    _set_porte(p, True)


def fermer_porte(p):
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'poignee', 0.0, .8
    _set_porte(p, False)


def verrouiller(p, v=True):
    p['verrou'] = v
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'poignee', 0.0, .7
    G.son.jouer('verrou', ((p['x0'] + p['x1']) / 2, 1.0, p['z0']), .7)
    p['voy'].color = color.hex('#ff5f52' if v else '#5fe08a')
    G.UI.notif('Porte verrouillée : personne ne te voit.' if v else 'Porte déverrouillée.', color.hex('#c8bfae'), 2)


def frapper(p):
    G.son.jouer('coup', ((p['x0'] + p['x1']) / 2, 1.0, p['z0']), .35, rate=1.6)
    G.joueur.dire('*toc toc*', 1.0, geste=('toque', 1.1))      # V29 : le poing qui cogne trois fois
    voix = rng.choice(["OCCUPÉ !", "Y A QUELQU'UN !", "Deux minutes ! ...Bon, dix.", "C'est pris, va à côté !",
                       "*bruits suspects* ... OCCUPÉ."])
    G.son_bulle(Vec3((p['x0'] + p['x1']) / 2, 2.1, (p['z0'] + p['z1']) / 2), voix, '#ffd166')


def laver_mains(pos):
    j = G.joueur
    j.yaw = 180.0 if pos[1] < 33 or pos[1] > 35.6 else 180.0
    j.geste, j.gt, j.geste_dur = 'laver', 0.0, 2.6
    j.vx = j.vz = 0.0
    ETAT['action'], ETAT['action_t'] = 'laver', 2.6
    G.son.jouer('robinet', (pos[0], 1.0, pos[1]), .7)
    ETAT['mains_sales'] = False
    j.dire(rng.choice(["*se lave les mains*", "Savon, eau, on frotte. Comme à la maternelle.", "*se rince la figure*"]), 1.6)
    G.combat.madness(-5, 'Se laver les mains')


def pipi_urinoir(u):
    j = G.joueur
    j.x, j.z = u[0] + .55, u[1]
    j.yaw = 270.0
    G.soiree.pisser()
    ETAT['mains_sales'] = True


def pipi_cuvette(p):
    j = G.joueur
    j.x, j.z = (p['x0'] + p['x1']) / 2, p['z1'] - .95
    j.yaw = 0.0
    G.soiree.pisser()
    ETAT['mains_sales'] = True


def caca(p):
    j = G.joueur
    if ETAT['intestins'] < .25 and not ETAT['diarrhee']:
        j.dire(rng.choice(["Rien ne vient. Fausse alerte.", "Non, en fait ça va.", "*pousse* ... rien."]), 1.8)
        return
    G.sit(p['siege'])
    j.yaw = 180.0
    ETAT['action'], ETAT['action_t'] = 'caca', 7.0 if not ETAT['diarrhee'] else 9.0
    ETAT['siege'] = p
    j.dire(rng.choice(["*s'installe*", "Bon. On y va.", "Enfin..."] if not ETAT['diarrhee'] else
                      ["VITE VITE VITE", "*s'assoit en catastrophe*", "Oh non oh non oh non..."]), 1.8)


def chasse(p):
    j = G.joueur
    if ETAT['chasse_t'] > 0:
        return
    ETAT['chasse_t'] = 3.6
    j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .6
    G.son.jouer('chasse', ((p['x0'] + p['x1']) / 2, .8, p['z1'] - .2), .9)
    p['sale'] = False
    G.combat.madness(-3, 'Tirer la chasse (citoyen modèle)')


# ---------------------------------------------------------------------------------------------- interactions
def interactions(j):
    if not G.JS.get('in_club') or not PORTES:
        return []
    z = G.D.zone_club(j.x, j.z)
    if z not in ('wc_h', 'wc_f') and not (z == 'salle' and j.x < -31.0):
        return []
    out = []
    if ETAT['action'] == 'caca':
        return out
    cab = dans_cabine(j.x, j.z)
    p, d = _porte_pres(j)
    if p is not None:
        dedans = cab is p
        if p['verrou'] and not dedans:
            out.append((d + .1, 'Frapper (c\'est occupé)', lambda p=p: frapper(p)))
        elif p['verrou'] and dedans:
            out.append((d + .1, 'Déverrouiller la porte', lambda p=p: verrouiller(p, False)))
        elif p['ouverte']:
            out.append((d + .2, 'Fermer la porte', lambda p=p: fermer_porte(p)))
        else:
            out.append((d + .2, 'Ouvrir la porte', lambda p=p: ouvrir_porte(p)))
            if dedans:
                out.append((d + .05, 'Verrouiller la porte', lambda p=p: verrouiller(p, True)))
    if cab is not None and not cab.get('occupee'):
        cx, cz = (cab['x0'] + cab['x1']) / 2, cab['z1'] - .42
        dc = math.hypot(cx - j.x, cz - j.z)
        if dc < 1.1:
            out.append((dc - .2, 'Faire caca', lambda c=cab: caca(c)))
            if G.soiree.ETAT['vessie'] >= .5:
                out.append((dc - .15, 'Faire pipi dans la cuvette', lambda c=cab: pipi_cuvette(c)))
            out.append((dc, 'Tirer la chasse', lambda c=cab: chasse(c)))
    for u in G.D.DATA['urinoirs'] if z == 'wc_h' else []:
        du = math.hypot(u[0] + .5 - j.x, u[1] - j.z)
        if du < .8 and G.soiree.ETAT['vessie'] >= .5:
            out.append((du - .1, "Faire pipi à l'urinoir", lambda u=u: pipi_urinoir(u)))
    for (lx, lz) in G.D.DATA['lavabos'].get(z, []):
        dl = math.hypot(lx - j.x, lz + .45 - j.z)
        if dl < .75:
            out.append((dl, 'Se laver les mains', lambda q=(lx, lz): laver_mains(q)))
    return out


# ---------------------------------------------------------------------------------------------- une frame
def maj(dt):
    if not PORTES:
        return
    for p in PORTES:                                                   # les portes pivotent en douceur
        if abs(p['ang'] - p['cible']) > .3:
            p['ang'] += (p['cible'] - p['ang']) * min(1.0, dt * 9)
            p['piv'].rotation_y = p['ang']
    ETAT['chasse_t'] = max(0.0, ETAT['chasse_t'] - dt)
    _maj_action(dt)
    _maj_intestins(dt)
    if G.JS.get('in_club'):
        _maj_femmes(dt)
        _maj_mains(dt)
    for f in ETAT['femmes']:                                           # au miroir : elles se recoiffent
        if f.etat == 'ok' and f.geste is None and rng.random() < dt * .25:
            f.geste, f.gt, f.geste_dur = rng.choice(['selfie', 'gratte', 'telephone']), 0.0, rng.uniform(2, 4)


def _maj_action(dt):
    a = ETAT['action']
    if a is None:
        return
    ETAT['action_t'] -= dt
    j = G.joueur
    if a == 'caca':
        j.vx = j.vz = 0.0
        if rng.random() < dt * (.7 if ETAT['diarrhee'] else .3):
            G.son.jouer('prout', (j.x, .6, j.z), .5, rate=rng.uniform(.8, 1.2))
        if rng.random() < dt * .35 and j.btime <= 0:
            j.dire(rng.choice(["*pousse*", "Hmmmpf...", "*lit les graffitis de la porte*", "Qui a écrit « Kevin = BG » ?"]
                              if not ETAT['diarrhee'] else ["AÏE AÏE AÏE", "Plus jamais de coke. Plus jamais.",
                                                            "*bruits de chantier*", "Mon ventre fait de la techno."]),
                  1.6)
    if ETAT['action_t'] <= 0:
        if a == 'caca':
            ETAT['intestins'] = 0.0
            ETAT['urgence_t'] = -1.0
            fin_diarrhee = ETAT['diarrhee']
            ETAT['diarrhee'] = False
            ETAT['mains_sales'] = True
            p = ETAT['siege']
            if p is not None:
                p['sale'] = True
            G.stand_up()
            j.dire(rng.choice(["Ahhh. Libéré.", "Mieux. Beaucoup mieux.", "Un nouvel homme."] if not fin_diarrhee else
                              ["J'ai perdu trois kilos.", "Ça, c'était la coke. Leçon retenue (ou pas).",
                               "*sort de la cabine les jambes tremblantes*"]), 2.0)
            G.combat.madness(20 if not fin_diarrhee else 60, 'Faire caca à la boîte' if not fin_diarrhee
                             else 'Diarrhée de coke dans les toilettes de la boîte')
        ETAT['action'] = None
        ETAT['siege'] = None


def _maj_intestins(dt):
    """ça monte tout doucement ; avec beaucoup de coke (6 traces et plus), ça devient une urgence."""
    S = G.substances.S
    j = G.joueur
    if ETAT['action'] == 'caca':
        return
    ETAT['intestins'] = min(1.0, ETAT['intestins'] + dt * .00045)
    if not ETAT['diarrhee'] and S['coke_traces'] >= 6.0 and rng.random() < dt / 40.0:
        ETAT['diarrhee'] = True
        G.son.jouer('gargouille', (j.x, .9, j.z), .8)
        j.dire(rng.choice(["Oh. Oh non. Mon ventre...", "Attends... ça gargouille là.", "C'est la coke qui descend... vers le bas."]),
               2.2, '#e0c080')
        G.UI.notif("Beaucoup trop de coke : ton intestin s'emballe. Trouve des toilettes, VITE.", color.hex('#e0c080'), 4.5)
    if ETAT['diarrhee']:
        ETAT['intestins'] = min(1.0, ETAT['intestins'] + dt * .02)
        ETAT['gargouille_t'] -= dt
        if ETAT['gargouille_t'] <= 0:
            ETAT['gargouille_t'] = rng.uniform(4, 8)
            G.son.jouer('gargouille', (j.x, .9, j.z), .7, rate=rng.uniform(.85, 1.15))
            j.geste, j.gt, j.geste_dur = 'gratte', 0.0, 1.0
        if ETAT['intestins'] >= 1.0:
            if ETAT['urgence_t'] < 0:
                ETAT['urgence_t'] = 25.0
                G.UI.notif("URGENCE ! 25 secondes pour trouver une cuvette.", color.hex('#ff9a4d'), 4)
            ETAT['urgence_t'] -= dt
            if ETAT['urgence_t'] <= 0:
                _accident()


def _accident():
    j = G.joueur
    ETAT['diarrhee'] = False
    ETAT['intestins'] = 0.0
    ETAT['urgence_t'] = -1.0
    ETAT['accident_t'] = 120.0
    G.son.jouer('prout', (j.x, .6, j.z), 1.0, rate=.7)
    G.UI.gros('ACCIDENT', "Trop tard. Tu as fait dans ton pantalon. Les gens s'écartent sur ton passage.",
              color.hex('#c8a060'), 5)
    j.dire(rng.choice(["Non. Non non non.", "...personne n'a rien vu. Personne.", "*marche en canard*"]), 2.5)
    G.combat.madness(300, 'Faire dans son pantalon (merci la coke)')
    try:
        G.apparence.ETAT['odeur_malus'] = G.apparence.ETAT.get('odeur_malus', 0) + 3
    except Exception:
        pass


def _maj_femmes(dt):
    """chez les femmes : si une femme te voit (hors d'une cabine fermée), elle t'engueule. 3 fois : dehors."""
    j = G.joueur
    ETAT['avert_t'] = max(0.0, ETAT['avert_t'] - dt)
    if G.D.zone_club(j.x, j.z) != 'wc_f' or cache() or j.etat != 'ok':
        ETAT['vu_t'] = 0.0
        return
    temoin = None
    for q in ETAT['femmes'] + list(G.NPCS):
        ind = getattr(q, 'ind', None)
        if ind is None or ind.get('sexe') != 'F' or q.etat != 'ok' or not q.actif:
            continue
        if G.D.zone_club(q.x, q.z) != 'wc_f' and math.hypot(q.x - j.x, q.z - j.z) > 4:
            continue
        temoin = q
        break
    if temoin is None:
        return
    ETAT['vu_t'] += dt
    if ETAT['vu_t'] < .8 or ETAT['avert_t'] > 0:
        return
    ETAT['avert'] += 1
    ETAT['avert_t'] = 7.0
    ETAT['vu_t'] = 0.0
    n = ETAT['avert']
    temoin.yaw = math.degrees(math.atan2(j.x - temoin.x, j.z - temoin.z))
    temoin.geste, temoin.gt, temoin.geste_dur = 'montre', 0.0, 2.0
    if n <= 3:
        temoin.dire(["Euh ?! C'est les toilettes des FEMMES ici !", "ENCORE toi ?! Sors d'ici ou j'appelle la sécurité !",
                     "DERNIER avertissement ! La prochaine fois, c'est la sécurité !"][n - 1], 3.0, '#ff9fd6')
        G.UI.notif('Toilettes des femmes : avertissement %d / 3' % n, color.hex('#ff9fd6'), 3)
        G.combat.madness(25 * n, 'Se faire engueuler dans les toilettes des femmes')
    else:
        temoin.dire("SÉCURITÉÉÉ ! Il est ENCORE là !", 3.0, '#ff5f52')
        G.boite.ejecter("Quatre fois dans les toilettes des filles ?! T'as un problème, toi. DEHORS.")
        ETAT['avert'] = 0


def _maj_mains(dt):
    """sorti des toilettes sans s'être lavé les mains : quelqu'un l'a vu..."""
    if not ETAT['mains_sales']:
        return
    j = G.joueur
    if G.D.zone_club(j.x, j.z) not in ('salle',):
        return
    ETAT['remarque_t'] -= dt
    if ETAT['remarque_t'] > 0:
        return
    ETAT['remarque_t'] = 999.0
    q = min((q for q in G.NPCS if getattr(q, 'ind', None) and q.actif and q.etat == 'ok'),
            key=lambda q: math.hypot(q.x - j.x, q.z - j.z), default=None)
    if q is not None and math.hypot(q.x - j.x, q.z - j.z) < 5:
        q.dire(rng.choice(["Il s'est même pas lavé les mains... beurk.", "Les mains, mec. LES MAINS.",
                           "Tu me serres pas la main, toi."]), 2.4, '#c8f0a0')


def carte():
    """carte du HUD (avec les substances) quand les intestins se font sentir."""
    i = ETAT['intestins']
    if i < .55 and not ETAT['diarrhee']:
        return None
    txt = ('URGENCE : %d s' % max(0, ETAT['urgence_t'])) if ETAT['urgence_t'] >= 0 else \
        ('diarrhée (coke)' if ETAT['diarrhee'] else 'ça commence à presser')
    return ('intestins', 'INTESTINS', '#e0c080', 'urgence' if ETAT['diarrhee'] else 'envie', min(1.0, i), txt)
