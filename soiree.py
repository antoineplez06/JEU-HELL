# -*- coding: utf-8 -*-
"""
SOIREE - boire (gorgee ou cul sec), l'ivresse qui monte, le hoquet, les paroles de
bourre, le vomi (et ses flaques glissantes), le coma ethylique, et les effets d'ecran.
"""
import math
import random
from ursina import Entity, Vec3, color, camera, destroy, window, time
from panda3d.core import TransparencyAttrib
import ivresse as IVM
import formes as F
import boissons as BO

G = None
IV = IVM.Ivresse()
ETAT = dict(press=None, mode=None, t=0.0, gorgee=None, vomi_t=0.0, coma_t=0.0, coma=False, noir=0.0, flash=0.0,
            flash_col=(0.4, .9, .3), etat=0, parle_cd=12.0, hoquet_cd=0.0, glou_cd=0.0, dodo=0.0, verse=0.0,
            dernier_etat=0, banniere_cd=0.0, slip_cd=0.0, vessie=0.0, pisse_t=0.0, accident_t=0.0,
            fume_cd=0.0, pisse_info=False)
FLAQUES = []
PARTS = []
rng = random.Random(4)


def init(g):
    global G
    G = g
    try:
        camera.shader = IVM.ECRAN
        appliquer_ecran(0.0)
        ETAT['ecran_ok'] = True
    except Exception as e:
        print("Effets d'ecran indisponibles :", e)
        ETAT['ecran_ok'] = False


_FX = dict(frame=-1, val=None)


def fx():
    # calcule une seule fois par image (beaucoup de modules le demandent)
    fr = G.game.get('frame', 0)
    if _FX['frame'] != fr or _FX['val'] is None:
        f = G.substances.fx(G.competences.fx(IV.fx()))
        f = G.taz.fx(G.corps.fx(G.nicotine.fx(f)))    # V15 : nicotine forte, taz (strobo), corps (chaleur, eau)
        if 'psy' in f:
            f['psy'] = min(1.0, f['psy'] * G.corps.mult_psy())
        _FX['val'] = f
        _FX['frame'] = fr
    return _FX['val']


# ---------------------------------------------------------------------------
#  BOIRE
# ---------------------------------------------------------------------------
def peut_boire():
    j = G.joueur
    o = G.magasin.tenu()
    return o is not None and o.buvable and j.etat == 'ok' and ETAT['vomi_t'] <= 0 and not G.JS.get('arrete')


def appuyer():
    o = G.magasin.tenu()
    if o is None:
        G.joueur.dire("J'ai rien à boire...", 1.5)
        return
    if o.p and o.p.special in ('clope', 'paquet'):
        fumer(o)
        return
    if o.p and o.p.special == 'chewing':
        G.substances.macher(o)
        return
    if o.p and o.p.special == 'snus':                # V15 : snus (un ou plusieurs sous la lèvre)
        G.nicotine.snus(o)
        return
    if o.p and o.p.special == 'puff':                # V15 : puff (gros nuage de la couleur du goût)
        G.nicotine.puff(o)
        return
    if G.briquet.est_briquet(o):                     # V14 : la flamme tant qu'on maintient
        G.briquet.flamme(o, True)
        return
    if o.p and o.p.special == 'enceinte':
        o.son = not getattr(o, 'son', False)
        G.joueur.dire(rng.choice(["*monte le son à fond*", "C'EST MA SOIRÉE !", "*boum boum boum*"]) if o.son
                      else "*coupe le son*", 1.6)
        if o.son:
            G.combat.madness(20, "Mettre le son de l'enceinte volée")
        return
    if o.p and o.p.special in ('joint', 'coke', 'taz', 'lsd', 'poppers'):
        G.substances.utiliser(o)
        return
    if o.p and o.p.special in ('beuh', 'shit', 'feuilles', 'tabac_rouler', 'grinder'):
        if G.roulage.a_de_quoi_rouler():
            G.roulage.entrer()
        else:
            G.joueur.dire(rng.choice(["Il me manque des trucs pour rouler...", "Avec quoi je roule, moi ?"]), 1.8)
        return
    if o.p and o.p.special in ('benzo', 'ritaline', 'ordonnance', 'cuillere'):   # V31 : pharmacie.py
        G.pharmacie.utiliser(o)
        return
    if o.p and o.p.special == 'paille':
        G.joueur.dire(rng.choice(["Une paille. Pour les cocktails. Officiellement.",
                                  "*souffle dans la paille* ... Ouais, elle marche."]), 1.8)
        return
    if o.p and o.p.special:
        G.joueur.dire(rng.choice(["Ça se boit pas, ça.", "Non."]), 1.2)
        return
    if o.vide:
        G.joueur.dire('Vide !', 1.2)
        return
    if not peut_boire():
        return
    if o.p.manger:
        manger(o)
        return
    ETAT['press'] = G.game['t']
    ETAT['mode'] = 'attente'


def relacher():
    o = G.magasin.tenu()
    if o is not None and G.briquet.est_briquet(o) and getattr(o, 'flamme_on', False):
        G.briquet.flamme(o, False)
        return
    if ETAT['mode'] == 'attente':
        commencer_gorgee()
    elif ETAT['mode'] == 'culsec':
        fin_culsec()
    ETAT['mode'] = None
    ETAT['press'] = None


def commencer_gorgee():
    if ETAT['gorgee'] or not peut_boire():
        return
    o = G.magasin.tenu()
    ETAT['gorgee'] = dict(o=o, t=0.0, bu=False)
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'boire', 0.0, .95


def _boire(o, cl, culsec):
    cl = min(cl, o.cl)
    if cl <= 0:
        return 0.0
    o.cl -= cl
    g = o.p.grammes(cl)
    IV.ingerer(g, culsec=culsec, degre=o.p.degre)
    G.corps.boire(cl, o.p.degre, o.p.key)          # V15 : hydratation, sodium, température
    G.competences.a_bu(g)
    vessie_plus(cl)
    if G.magasin.ETAT['dans_pak']:
        G.magasin.boit_dans_pak()
    if o.p.alcool and not culsec:
        G.combat.madness(2 if o.p.degre < 15 else 6, 'Une gorgée de ' + o.p.nom.split(' (')[0])
    if o.p.key == 'eau':
        IV.nausee = max(0.0, IV.nausee - .05 * cl / 10)
        try:
            G.cannabis.a_bu_eau()
        except Exception:
            pass
    if o.p.key == 'cafe' and not o.paye is False:
        pass
    return cl


def manger(o):
    """manger : ça cale (l'alcool monte moins vite), ça fait baisser l'ivresse et ça rend des PV."""
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'mange', 0.0, 1.3              # V29 : on croque (avant : il « buvait » son kebab)
    IV.manger()
    moins, pv, cale = BO.EFFET_MANGER.get(o.p.key, (.03, 4, 45))
    IV.cale = max(IV.cale, cale)
    perdu = min(IV.bac, moins)
    IV.bac -= perdu
    IV.estomac *= .8                                  # la bouffe éponge un peu ce qui n'est pas encore passé
    C = G.combat.PV
    avant = C['pv']
    C['pv'] = min(C['max'], C['pv'] + pv)
    G.son.jouer('gorgee', (j.x, 1.6, j.z), .5, rate=.7)
    try:
        G.cannabis.a_mange(o.p.key)
    except Exception:
        pass
    if o.p.key in BO.EFFET_MANGER:
        j.dire(rng.choice(['Miam.', 'Ça fait du bien...', 'Je revis.', '*mâche bruyamment*', 'Ça éponge.']), 1.6)
        G.UI.notif('%s : -%.2f g/L%s' % (o.p.nom, perdu, ('  ·  +%d PV' % round(C['pv'] - avant)) if C['pv'] > avant else ''),
                   color.hex('#9be36a'), 2.6)
        G.UI.montrer('pv', 2.5)
    else:
        j.dire(rng.choice(['Miam.', 'Ça cale.', 'Crunch crunch.']), 1.5)
    if not o.paye:
        G.magasin.planquer(o)
    G.magasin.retirer(o)
    o.detruire()


def fin_culsec():
    j = G.joueur
    j.geste, j.geste_dur = None, 0.0
    o = G.magasin.tenu()
    if o and o.vide:
        j.dire(rng.choice(['CUL SEC !', 'Et HOP !', 'Fini !']), 1.6, '#ffd166')
        G.UI.notif('Cul sec : %s' % o.p.nom, color.hex('#ffd166'), 2)
        if o.p.alcool:
            G.combat.madness(int(15 + o.p.grammes() * 1.2), 'Cul sec : ' + o.p.nom.split(' (')[0])


def maj_boire(dt):
    j = G.joueur
    if ETAT['mode'] == 'attente' and ETAT['press'] is not None:
        if G.game['t'] - ETAT['press'] > .35 and peut_boire():
            ETAT['mode'] = 'culsec'
            j.geste, j.gt, j.geste_dur = 'culsec', 0.0, 99
    if ETAT['mode'] == 'culsec':
        o = G.magasin.tenu()
        if not peut_boire() or o is None or o.vide:
            fin_culsec()
            ETAT['mode'] = None
        else:
            vit = 26.0 if o.p.degre < 9 else (12.0 if o.p.degre < 25 else 6.0)
            _boire(o, vit * dt, True)
            ETAT['glou_cd'] -= dt
            if ETAT['glou_cd'] <= 0:
                ETAT['glou_cd'] = .8
                G.son.jouer('gorgee', (j.x, 1.5, j.z), .9, rate=1.15)
                j.dire(rng.choice(['GLOU GLOU GLOU', 'glouglouglou...', 'GLOUUUP']), .8, '#9fe0d8')
            if not o.paye:
                G.magasin.attention(1.5)
    g = ETAT['gorgee']
    if g:
        g['t'] += dt
        if g['t'] > .45 and not g['bu']:
            g['bu'] = True
            o = g['o']
            if o in G.magasin.INV and not o.vide:
                _boire(o, o.p.gorgee_cl(), False)
                G.son.jouer('gorgee', (j.x, 1.5, j.z), .8)
                if o.p.alcool and IV.bac > .8 and rng.random() < .12:
                    G.son.jouer('rot', (j.x, 1.5, j.z), .8)
                if rng.random() < .3:
                    j.dire(rng.choice(['Ahh.', 'Mmh !', 'Ça fait du bien.', '*gloup*']), 1.0)
                if not o.paye and G.magasin.ETAT['dans_pak'] and G.magasin.GS['voit']:
                    G.magasin.GS['susp'] = min(1.0, G.magasin.GS['susp'] + .5)
                    G.magasin.gerant_dit("Hé ! On boit pas avant de payer !", 2.5, '#ffd166')
        if g['t'] > .95:
            ETAT['gorgee'] = None


# ---------------------------------------------------------------------------
#  VOMI
# ---------------------------------------------------------------------------
def vomir():
    j = G.joueur
    if ETAT['vomi_t'] > 0 or j.etat == 'ko':
        return
    ETAT['vomi_t'] = 2.6
    ETAT['mode'] = None
    ETAT['gorgee'] = None
    j.geste, j.geste_dur = None, 0.0
    j.dire(rng.choice(['BLEEUUARGH', 'BWAAARGH', 'HUUURGH']), 2.2, '#9cff6a')
    G.son.jouer('vomi', (j.x, 1.2, j.z), 1.0)
    G.apparence.sali(.25)
    G.club.vomi(j.x, j.z)
    ETAT['flash'] = .35
    ETAT['flash_col'] = (.45, .85, .3)
    perdu, direct = IV.vomir()
    G.UI.notif("Vomi : %s g/L d'alcool qui allait monter évacués, -%s g/L tout de suite" % (
        ('%.2f' % perdu).replace('.', ','), ('%.2f' % direct).replace('.', ',')), color.hex('#9cff6a'), 4)
    G.UI.vomi_jauge()
    G.competences.a_vomi()
    G.combat.madness(40, 'Vomir en public')
    # V29 : les plus proches le disent, les autres reculent avec une main devant le nez
    G.parole.reaction_foule(j.x, j.z, 7.0, ['Beurk !', 'Dégueu !', "Oh non, pas sur mes chaussures !",
                                           'Mais quelle horreur !'], '#9cff6a', 'degout')
    if G.magasin.ETAT['dans_pak']:
        G.magasin.expulser("NON ! PAS DANS MON MAGASIN ! DEHORS !")
    G.secousse(.3)


def _flaque(x, z):
    e = Entity(position=(x, .04, z), shader=G.RD.MONDE)
    mb = F.MB()
    mb.disc((0, 0, 0), .55, '#a8c24a', 16)
    for _ in range(5):
        mb.disc((rng.uniform(-.4, .4), .004, rng.uniform(-.4, .4)), rng.uniform(.12, .25), '#c9d86a', 10)
    mb.node('flaque').reparent_to(e)
    e.scale = .2
    e.animate_scale(1, duration=.6)
    FLAQUES.append(dict(e=e, x=x, z=z, t=60.0))


def maj_vomi(dt):
    j = G.joueur
    if ETAT['vomi_t'] > 0:
        ETAT['vomi_t'] -= dt
        a = math.radians(j.yaw)
        f = (math.sin(a), math.cos(a))
        if 2.3 > ETAT['vomi_t'] > .5 and rng.random() < .85:
            pt = j.corps.point(G.Ph.TETE)
            for _ in range(2):
                p = Entity(model='sphere', scale=rng.uniform(.05, .11), shader=G.RD.MONDE,
                           color=color.hex(rng.choice(['#a8c24a', '#c9d86a', '#8fae3a'])),
                           position=(float(pt[0]) + f[0] * .2, float(pt[1]) - .1, float(pt[2]) + f[1] * .2))
                PARTS.append([p, Vec3(f[0] * rng.uniform(1.5, 2.6), rng.uniform(-.5, .8), f[1] * rng.uniform(1.5, 2.6)),
                              1.5])
        if ETAT['vomi_t'] <= .5 and not ETAT.get('flaque_faite'):
            ETAT['flaque_faite'] = True
            _flaque(j.x + f[0] * .9, j.z + f[1] * .9)
        if ETAT['vomi_t'] <= 0:
            ETAT['flaque_faite'] = False
    elif IV.nausee >= 1.0:
        vomir()
    for p in list(PARTS):
        p[1].y -= 14 * dt
        p[0].position += p[1] * dt
        p[2] -= dt
        if p[0].y < .05 or p[2] <= 0:
            destroy(p[0])
            PARTS.remove(p)
    # flaques glissantes
    ETAT['slip_cd'] -= dt
    for fl in list(FLAQUES):
        fl['t'] -= dt
        if fl['t'] <= 0:
            destroy(fl['e'])
            FLAQUES.remove(fl)
            continue
        for p in G.PERSOS:
            if p.etat != 'ok' or p.vit < 2.2 or p.invuln > 0:
                continue
            if math.hypot(p.x - fl['x'], p.z - fl['z']) < .5:
                a = math.radians(p.yaw)
                p.ko(1.6, (math.sin(a) * 3, 3.5, math.cos(a) * 3))
                p.corps.impulsion((math.sin(a) * 5, 2, math.cos(a) * 5), [G.Ph.PIEDG, G.Ph.PIEDD, G.Ph.GENOUG,
                                                                         G.Ph.GENOUD])
                p.dire('WOUAAAH !' if p is j else rng.choice(['AAAH !', 'Ça glisse !!']), 1.6, '#ffd166')
                if p is not j:
                    G.compter_ko(p)


# ---------------------------------------------------------------------------
#  VESSIE ET PIPI
# ---------------------------------------------------------------------------
PISSE_PARTS = []
PISSE_LIBRES = []


def vessie_plus(cl):
    ETAT["vessie"] = min(1.0, ETAT["vessie"] + cl / 280.0 * G.competences.mult_vessie())


def peut_pisser():
    j = G.joueur
    return ETAT['vessie'] >= .5 and j.etat == 'ok' and ETAT['pisse_t'] <= 0 and ETAT['vomi_t'] <= 0 \
        and not G.JS['sitting'] and not G.objets.monture()


def pisser():
    j = G.joueur
    if not peut_pisser():
        if ETAT['vessie'] < .5 and j.etat == 'ok':
            j.dire(rng.choice(["J'ai pas envie, là.", "Pas encore...", "Rien ne vient."]), 1.4)
            G.UI.notif('Pas encore envie (vessie à %d %%). Bois encore un peu...' % int(ETAT['vessie'] * 100),
                       color.hex('#ffe14a'), 2.5)
        return
    ETAT['pisse_t'] = 3.2
    ETAT['mode'] = None
    ETAT['gorgee'] = None
    j.vx = j.vz = 0.0
    # une barre d'alcoolemie en moins (un etat de la jauge)
    e = IV.etat
    bas = IVM.ETATS[e][0]
    haut = IVM.ETATS[min(e + 1, len(IVM.ETATS) - 1)][0]
    perte = max(.12, haut - bas) if e > 0 else IV.bac
    IV.bac = max(0.0, IV.bac - perte)
    ETAT['vessie'] = 0.0
    j.dire(rng.choice(['Aaaaah...', 'Ça fait du bien...', 'Enfin...', 'Pschhhhh']), 2.4, '#ffe14a')
    G.UI.notif("Pipi : une barre d'alcoolémie en moins (-%s g/L)" % ('%.2f' % perte).replace('.', ','),
               color.hex('#ffe14a'), 3.5)
    zone = G.D.zone_club(j.x, j.z) if G.JS['in_club'] else None
    if zone in ('wc_h', 'wc_f'):                     # aux toilettes : enfin propre
        if zone == 'wc_f':
            G.combat.madness(40, 'Pisser dans les toilettes des femmes')
            for p in G.NPCS:
                if p.etat == 'ok' and p.actif and math.hypot(p.x - j.x, p.z - j.z) < 6 and getattr(p, 'ind', None):
                    p.dire(rng.choice(["Euh... c'est les toilettes des FEMMES ici !", "Sors d'ici !", "Il se croit où, lui ?"]),
                           2.4, '#ff9fd6')
                    break
        else:
            j.dire(rng.choice(["Enfin des vraies toilettes.", "Comme un gentleman.", "Ahh, la civilisation."]), 2.0)
            G.combat.madness(5, 'Aller aux toilettes comme un adulte')
        return
    # qui regarde ?
    temoins = G.parole.reaction_foule(j.x, j.z, 7.0, ['Beurk !', 'Non mais ça va pas ?!', 'Mais va aux toilettes !',
                                                      'La honte...', 'Oh ! Devant tout le monde ?!'], '#ffe14a',
                                      'degout', proba=.8, dur=2.4)
    for p in G.NPCS:
        if p.etat == 'ok' and p.actif and p.role not in ('danseur', 'dj') and math.hypot(p.x - j.x, p.z - j.z) < 7:
            ind = getattr(p, 'ind', None)
            if ind:
                ind['relation'] = max(-5, ind['relation'] - 1)
    G.dialogues.rep(-.4 * min(temoins, 4))
    if G.magasin.ETAT['dans_pak']:
        G.combat.madness(150, 'Pisser dans le Pakpak')
        G.magasin.expulser("MAIS T'ES MALADE ?! DANS MON MAGASIN ?! DEHORS !")
    elif G.JS['in_club']:
        G.combat.madness(150, 'Pisser sur la piste de danse')
        G.boite.ejecter("Sur ma piste de danse ?! DEHORS !")
    else:
        G.combat.madness(60 + 20 * min(temoins, 5), 'Pisser dans la rue' + (' devant tout le monde' if temoins > 2 else ''))


def maj_pisse(dt):
    j = G.joueur
    # la vessie ne se remplit QUE quand on boit (vessie_plus) : sinon elle reste où elle est
    if ETAT['vessie'] >= .5 and not ETAT['pisse_info']:
        ETAT['pisse_info'] = True
        G.UI.notif('Envie pressante ! [%s] pour pisser (une barre d\'alcoolémie en moins)' % G.nt('pisser'),
                   color.hex('#ffe14a'), 4.5)
    if ETAT['vessie'] < .5:
        ETAT['pisse_info'] = False
    if ETAT['vessie'] >= 1.0 and ETAT['pisse_t'] <= 0 and j.etat == 'ok':
        ETAT['accident_t'] += dt
        if ETAT['accident_t'] > 25:
            ETAT['accident_t'] = 0.0
            j.dire("Oh non... trop tard.", 2.5, '#ffe14a')
            G.combat.madness(120, 'Accident de pantalon')
            G.apparence.sali(.6)
            pisser()
    else:
        ETAT['accident_t'] = 0.0
    if ETAT['pisse_t'] > 0:
        ETAT['pisse_t'] -= dt
        j.vx = j.vz = 0.0
        if 2.9 > ETAT['pisse_t'] > .3:
            a = math.radians(j.yaw)
            f = (math.sin(a), math.cos(a))
            pel = j.corps.point(G.Ph.BASSIN)
            G.son.boucle('pisse', 'boucle_pisse', (j.x, .5, j.z), .7)
            if rng.random() < .9:
                pos = (float(pel[0]) + f[0] * .2, float(pel[1]) - .02, float(pel[2]) + f[1] * .2)
                if PISSE_LIBRES:
                    p = PISSE_LIBRES.pop()
                    p.position = pos
                    p.enabled = True
                else:
                    p = Entity(model='sphere', scale=.035, color=color.hex('#ffe14a'), shader=G.RD.LUMINEUX,
                               position=pos)
                PISSE_PARTS.append([p, Vec3(f[0] * 2.2, 1.2, f[1] * 2.2), 1.2])
        if ETAT['pisse_t'] <= 1.2 and not ETAT.get('pisse_flaque'):
            ETAT['pisse_flaque'] = True
            a = math.radians(j.yaw)
            e = Entity(position=(j.x + math.sin(a) * 1.0, .035, j.z + math.cos(a) * 1.0), shader=G.RD.MONDE)
            mb = F.MB()
            mb.disc((0, 0, 0), .35, '#e8d23a', 14)
            mb.disc((.1, .003, .05), .18, '#f6e86a', 10)
            mb.node('pipi').reparent_to(e)
            e.scale = .3
            e.animate_scale(1, duration=1.0)
            FLAQUES.append(dict(e=e, x=e.x, z=e.z, t=40.0))
        if ETAT['pisse_t'] <= 0:
            ETAT['pisse_flaque'] = False
    for p in list(PISSE_PARTS):
        p[1].y -= 12 * dt
        p[0].position += p[1] * dt
        p[2] -= dt
        if p[0].y < .04 or p[2] <= 0:
            p[0].enabled = False
            PISSE_LIBRES.append(p[0])
            PISSE_PARTS.remove(p)


# ---------------------------------------------------------------------------
#  CLOPES
# ---------------------------------------------------------------------------
def allumer(o):
    if o is None:
        return
    o.allumee = True
    G.joueur.dire('*tchk*', 1.0)
    G.son.jouer('briquet', (G.joueur.x, 1.5, G.joueur.z), .8)
    G.gens.fumee(G.joueur.rig.main_d, 2)


VOEUX = ["Je veux qu'il pleuve des nuggets. Que sur moi.", "Je souhaite que les pigeons me saluent le matin.",
         "Je fais le vœu de devenir le meilleur ami d'un lampadaire.", "Je veux un chat qui parle. Mais qui parle mal.",
         "Je souhaite que le Pakpak ouvre une succursale dans ma chambre.", "Je veux que mon ex devienne une mouette.",
         "Je souhaite pouvoir respirer sous la bière.", "Je fais le vœu que Marl me lègue sa 6 L.",
         "Je veux que le videur me fasse un câlin. Un vrai.", "Je souhaite que les escaliers montent tout seuls. Même chez les autres.",
         "Je veux avoir le pouvoir de transformer l'eau en Vody.", "Je fais le vœu de gagner un concours de danse contre un robot.",
         "Je souhaite que ma mère comprenne la tecktonik.", "Je veux un dragon. Petit. Qui tient dans la poche."]


def sortir_clope(paquet):
    """prendre une clope dans le paquet (elle va dans la main). V15 : un paquet NEUF s'ouvre d'abord (on arrache
    le papier argenté, et on peut retourner une clope : la clope du bonheur). Celle-là se fume en DERNIER : on ne la
    prend pas tant qu'il en reste d'autres, et on ne la donne jamais."""
    j = G.joueur
    mg = G.magasin
    if paquet.cl < 1:
        j.dire('Paquet vide...', 1.4)
        return
    if getattr(paquet, 'neuf', True) and paquet.cl >= int(paquet.p.cl):
        ouvrir_paquet(paquet)
        return
    if len(mg.INV) >= mg.MAX_INV:
        G.UI.notif('Ta barre est pleine.', color.hex('#ff6b6b'))
        return
    bonheur = getattr(paquet, 'bonheur', False) and paquet.cl < 1.5          # la dernière : la clope du bonheur
    paquet.cl -= 1
    c = mg.Objet(BO.PAR_KEY['cigarette'], (j.x, 1, j.z), paye=True)
    c.bouffees = 7 if paquet.p.key != 'cigarillos' else 9
    c.prestige = getattr(paquet.p, 'aura', .5)
    c.marque = paquet.p.nom
    c.bonheur = bonheur
    mg.ajouter(c)
    j.geste, j.gt, j.geste_dur = 'sortir_clope', 0.0, 1.1
    if bonheur:
        j.dire(rng.choice(["La clope du bonheur. Enfin. *la retourne*", "*sort la dernière, celle à l'envers*",
                           "La dernière... la clope du bonheur."]), 2.0, '#ffd166')
        G.UI.notif('La clope du bonheur : fume-la bourré ou défoncé, et fais un vœu.', color.hex('#ffd166'), 3.5)
    else:
        j.dire(rng.choice(['*tapote le paquet et en sort une*', 'Allez, une petite.', '*sort une clope du bout des doigts*']), 1.3)
    if paquet.cl < 1:
        mg.retirer(paquet)
        paquet.detruire()
        G.UI.notif('Paquet vide !', color.hex('#c8bfae'), 2)


def ouvrir_paquet(paquet):
    """un paquet neuf : on ouvre, on arrache le papier alu, et on peut retourner une clope (la clope du bonheur)."""
    j = G.joueur
    paquet.neuf = False
    j.geste, j.gt, j.geste_dur = 'dechirer', 0.0, 1.6
    G.son.jouer('alu', (j.x, 1.4, j.z), .7)
    j.dire(rng.choice(["*ouvre le paquet et arrache le papier argenté*", "*crrrch* le papier alu...",
                       "*déchire l'alu et le jette*"]), 1.8)
    _alu_tombe()

    def oui():
        G.dialogues.fermer()
        paquet.bonheur = True
        j.geste, j.gt, j.geste_dur = 'sortir_clope', 0.0, 1.2
        j.dire(rng.choice(["*retourne une clope* Celle-là, c'est pour la fin.", "*en retourne une* La clope du bonheur."]),
               2.0, '#ffd166')
        G.combat.madness(10, 'Retourner la clope du bonheur')

    def non():
        G.dialogues.fermer()
    G.UI.dialogue('Paquet neuf', "Retourner une clope ? (la clope du bonheur : tu la fumes en dernier, tu ne la donnes "
                                 "jamais... et si tu es bourré ou défoncé quand tu la fumes, tu fais un vœu)",
                  [('Retourner une clope', oui), ('Non', non)], '#ffd166', None, '')


def _alu_tombe():
    """le petit bout de papier argenté qui tombe par terre."""
    try:
        import formes as F
        from ursina import Entity
        j = G.joueur
        mb = F.MB()
        mb.box((0, 0, 0), (.05, .002, .035), '#d8dce6')
        e = Entity(shader=G.RD.MONDE, position=Vec3(j.x + .2, 1.1, j.z + .2))
        mb.node('alu').reparent_to(e)
        ETAT.setdefault('alus', []).append([e, 0.0])
    except Exception:
        pass


def clope_du_bonheur_fumee(o):
    """la dernière bouffée de la clope du bonheur : bourré ou défoncé, il fait un vœu absurde."""
    j = G.joueur
    S = G.substances
    defonce = max(S.k_joint(), S.k_coke(), S.k_taz(), S.k_lsd(), S.k_pop())
    if IV.etat >= 4 or defonce > .3:
        v = rng.choice(VOEUX)
        j.dire(v, 4.0, '#ffd166')
        G.UI.banniere('UN VŒU', 'La clope du bonheur', v, '#ffd166')
        G.combat.madness(60, 'Faire un vœu absurde (clope du bonheur)')
    else:
        j.dire(rng.choice(["La clope du bonheur... bof, je suis trop sobre pour faire un vœu.",
                           "Fini la clope du bonheur. Faut être perché pour faire un vœu, j'aurais dû attendre."]), 2.6)


def fumer(o):
    j = G.joueur
    if j.etat != 'ok' or ETAT['fume_cd'] > 0:
        return
    if o.p.special == 'paquet':
        sortir_clope(o)
        return
    if not getattr(o, 'allumee', False):
        if G.briquet.utiliser_pour_allumer():
            allumer(o)
            G.combat.madness(10, 'Allumer une clope')
            return
        j.dire(rng.choice(["Il me faut du feu...", "Quelqu'un a du feu ?"]), 1.8)
        G.UI.notif("Pas de feu ! Achète un briquet au Pakpak, ou demande à quelqu'un (Interagir).",
                   color.hex('#ffd166'), 3.5)
        return
    ETAT['fume_cd'] = 1.1
    if G.club.fumer_interdit():                     # dans la boîte : seulement au fumoir
        return
    j.geste, j.gt, j.geste_dur = 'fume', 0.0, 1.0
    G.son.jouer('taffe', (j.x, 1.6, j.z), .6)
    G.apparence.a_fume()
    G.gens.fumee(j.rig.main_d, 2)                 # (V30 : la grosse bouffée sort de la bouche ensuite)
    o.bouffees = getattr(o, 'bouffees', 3) - 1
    G.competences.bouffee(getattr(o, 'prestige', getattr(o.p, 'aura', .3)))
    G.combat.madness(5 if o.p.key == 'cigarette' else 8,
                     'Fumer une clope' if o.p.key == 'cigarette' else 'Fumer un mégot ramassé par terre')
    if G.magasin.ETAT['dans_pak']:
        G.magasin.boit_dans_pak(fume=True)
    if o.bouffees <= 0:
        j.dire(rng.choice(['Fini.', '*écrase la clope*', 'Ahh.']) if o.p.key == 'cigarette' else 'Fini. Il était dégueu.', 1.6)
        G.competences.fin_clope()
        if getattr(o, 'bonheur', False):
            clope_du_bonheur_fumee(o)
        G.magasin.retirer(o)
        o.detruire()
        G.gens.Megot((j.x + rng.uniform(-.4, .4), j.z + rng.uniform(-.4, .4)))


# ---------------------------------------------------------------------------
#  COMA
# ---------------------------------------------------------------------------
def coma():
    j = G.joueur
    ETAT['coma'] = True
    ETAT['coma_t'] = 0.0
    ETAT['mode'] = None
    ETAT['gorgee'] = None
    j.ko(3.0, (0, 0, 0))
    j.reste_mou = True
    G.UI.gros('COMA ÉTHYLIQUE', '', color.hex('#7fd0ff'), 7)


def maj_coma(dt):
    ETAT['coma_t'] += dt
    t = ETAT['coma_t']
    j = G.joueur
    j.reste_mou = True
    ETAT['noir'] = min(1.0, t / 2.5) if t < 6.5 else max(0.0, 1 - (t - 6.5) / 1.5)
    if 3.0 < t and not ETAT.get('coma_fait'):
        ETAT['coma_fait'] = True
        if G.nuit.finir('coma'):                # V19 : la nuit s'arrête là, réveil aux urgences
            return
        G.UI.gros('COMA ÉTHYLIQUE', 'Les secours arrivent... Tu te réveilles 8 heures plus tard à l\'hôpital.',
                  color.hex('#7fd0ff'), 4.0)
        IV.bac = .6
        IV.estomac = 0.0
        IV.nausee = 0.0
        ETAT['vessie'] = 0.0
        G.combat.madness(500, 'Coma éthylique')
        G.au_depart()
        j.ko(1.5, (0, 0, 0))
    if t > 8.0:
        ETAT['coma'] = False
        ETAT['coma_fait'] = False
        j.reste_mou = False
        G.UI.notif("Mal de crâne... L'abus d'alcool est dangereux pour la santé.", color.hex('#c8bfae'), 5)


# ---------------------------------------------------------------------------
#  UNE FRAME
# ---------------------------------------------------------------------------
def _maj_alus(dt):
    for a in list(ETAT.get('alus', [])):
        e = a[0]
        a[1] += dt
        if e.y > .012:
            e.y = max(.012, e.y - dt * 1.4)
            e.rotation_y += dt * 200
            e.rotation_x = math.sin(a[1] * 9) * 25
        else:
            e.rotation_x = 0
        if a[1] > 25:
            from ursina import destroy as _d
            _d(e)
            ETAT['alus'].remove(a)


def maj(dt):
    j = G.joueur
    _maj_alus(dt)
    IV.maj(dt)
    if ETAT['coma']:
        maj_coma(dt)
        appliquer_ecran(dt)
        G.UI.set_ivresse(IV.bac, IV.etat, IV.nausee, dt, IV.a_venir(), ETAT['vessie'], 0.0)
        return
    if IV.bac >= IVM.COMA:
        coma()
    maj_boire(dt)
    maj_vomi(dt)
    maj_pisse(dt)
    ETAT['fume_cd'] = max(0.0, ETAT['fume_cd'] - dt)
    e = IV.etat
    ETAT['banniere_cd'] -= dt
    G.competences.nouvel_etat(e)
    if e > ETAT['dernier_etat'] and e < len(IVM.ETATS) - 1:
        n, nom, desc, col = IVM.ETATS[e]
        G.UI.banniere('NOUVEL ÉTAT', nom, desc, col)
        ETAT['banniere_cd'] = 3
    elif e < ETAT['dernier_etat'] and ETAT['banniere_cd'] <= 0:
        G.UI.notif('Tu dessoûles un peu : %s' % IVM.ETATS[e][1], color.hex('#c8bfae'), 2.5)
    ETAT['dernier_etat'] = e
    f = IV.fx()
    if j.etat == 'ok' and not G.JS['sitting']:
        ETAT['hoquet_cd'] -= dt
        if ETAT['hoquet_cd'] <= 0 and rng.random() < dt * f['hoquet'] * .12:
            ETAT['hoquet_cd'] = 2.0
            j.dire('Hic !', .9, '#ffd166')
            G.son.jouer('hoquet', (j.x, 1.6, j.z), .8)
            j.corps.impulsion((0, 1.6, 0), [G.Ph.TORSE, G.Ph.TETE, G.Ph.EPG, G.Ph.EPD])
            if G.magasin.ETAT['dans_pak']:
                G.magasin.attention(2.0)
        ETAT['parle_cd'] -= dt
        if ETAT['parle_cd'] <= 0 and e >= 3:
            ETAT['parle_cd'] = rng.uniform(9, 18)
            lignes = IVM.PAROLES.get(min(e, 11))
            if lignes and not j.bul:
                j.dire(rng.choice(lignes), 2.6, IVM.ETATS[e][3])
        ETAT['dodo'] = max(0.0, ETAT['dodo'] - dt)
        if ETAT['dodo'] <= 0 and rng.random() < dt * f['endormi'] * .08:
            ETAT['dodo'] = rng.uniform(1.0, 2.0)
            j.dire('Zzz...', ETAT['dodo'], '#c8bfae')
    N = G.competences.NIC
    G.UI.set_ivresse(IV.bac, e, IV.nausee, dt, IV.a_venir(), ETAT['vessie'], N['nausee'])
    G.UI.set_nicotine(N['sang'], N['conc'], N['conc'] * G.competences.duree_conc(), N['tete'], N['aura'],
                      G.competences.detente(), G.competences.etat_nic(), dt)
    appliquer_ecran(dt)


def reaction_pnj(p):
    """phrase d'un PNJ a qui on parle, selon l'etat du joueur (ou None)."""
    try:
        r = G.cannabis.reaction_pnj()
        if r:
            return r
    except Exception:
        pass
    e = IV.etat
    best = None
    for k in sorted(IVM.REACTIONS):
        if e >= k:
            best = IVM.REACTIONS[k]
    if best and rng.random() < .6:
        return rng.choice(best)
    return None


_SI = {}


def _si(k, v):
    """V16 : on n'envoie au shader d'écran que les valeurs qui ont changé (une trentaine par image avant)."""
    if _SI.get(k) != v:
        _SI[k] = v
        camera.set_shader_input(k, v)


def appliquer_ecran(dt):
    if not ETAT.get('ecran_ok'):
        return
    f = fx()
    k = G.CFG['effets_ivresse']
    ETAT['flash'] = max(0.0, ETAT['flash'] - dt * .7)
    t = G.game['t']
    w, h = window.size
    _si('texel', (1.0 / max(1, w), 1.0 / max(1, h)))
    _si('t', t)
    _si('fxaa_on', 1.0 if G.CFG['fxaa'] else 0.0)
    _si('double_v', f['double'] * .75 * k)
    _si('vague', f['vague'] * k)
    _si('flou', f['flou'] * .62 * k)
    c = G.competences.NIC['conc']
    _si('vign', max(0.0, .05 + f['ecran'] * .35 * k - .03 * c))
    # V15 : l'alcool ternit un peu les couleurs ; le taz et le LSD les font ressortir (légèrement)
    _si('sat', .04 + .06 * c + (f.get('couleurs', 0.0) - .2 * IVM.lisse(1.6, 3.6, IV.bac)
                                                    - .15 * f.get('pale', 0.0)) * k)
    _si('nystag', f.get('nystag', 0.0) * k)
    _si('eblouit', f.get('eblouit', 0.0) * k)
    _si('contraste', f.get('contraste', 0.0) * k)
    _si('tunnel', f.get('tunnel', 0.0) * k)
    _si('glisse', f.get('hue', 0.0) * max(.35, k))
    _si('trainee', f.get('trainee', 0.0) * max(.35, k))
    _si('teinte', max(f['ecran'] * .55, f.get('teinte', 0.0)) * k)
    _si('flash', ETAT['flash'])
    _si('flash_col', ETAT['flash_col'])
    _si('noir', ETAT['noir'])
    _si('psy', f.get('psy', 0.0) * max(.35, k))
    _si('weed', f.get('weed', 0.0) * k)
    _si('pulse', f.get('pulse', 0.0) * k)
    _si('blanc', f.get('blanc', 0.0) * max(.5, k))
    _si('tourne', f.get('tourne', 0.0) * k)
    _si('chat', f.get('chat', 0.0))
    sv = G.taz.maj_strobe()                          # V15 : traînées stroboscopiques sous taz
    _si('strobe', f.get('strobe', 0.0) * max(.4, k))
    _si('strobe_v', (sv[0], sv[1]))
    _si('chaleur', f.get('chaleur', 0.0) * max(.5, k))
    _si('trouble', f.get('trouble', 0.0) * max(.5, k))
    bd = 1.0 if G.CFG.get('style_bd', True) else 0.0
    _si('encre', .9 * bd)
    _si('grain', .06 * bd)
    _si('echelle', max(1.0, h / 1080.0))
    _si('nf', (float(camera.clip_plane_near), float(camera.clip_plane_far)))


def camera_ivre(t):
    """roulis + respiration de la camera (degres, fov en plus)."""
    f = fx()
    k = G.CFG['effets_ivresse']
    r = f['roulis'] * k
    roll = (math.sin(t * .63) * 5.0 + math.sin(t * 1.71) * 1.5) * r
    dfov = math.sin(t * .8) * 3.0 * r
    dyaw = math.sin(t * .37) * 2.0 * r
    return roll, dfov, dyaw
