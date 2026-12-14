# -*- coding: utf-8 -*-
"""
TÉLÉPHONE : ton smartphone (touche Téléphone, T par défaut). Trois applis pour l'instant :

- Téléscam : un faussaire vend des fausses cartes d'identité, livrées en 30 secondes par un mec en capuche.
    « Débrouille » 1 à 5 € (passe 5 % du temps), « Classique » 20 € (50 %), « Premium » 50 € (100 %).
- Téléphone : appeler ton daron. « Qu'est-ce qu'il t'arrive mon fils ? »
    · la vérité (de l'argent pour te mettre une race) : 3 % de chances. Raté = il ne répond plus pendant 5 minutes.
    · mentir (des courses) : il veut une PREUVE. L'énigme : prendre en photo le rayon nourriture du Pakpak
      avec l'appareil photo, puis la lui envoyer. Il fait un virement de 100 € (à retirer au distributeur).
    Quand il a donné une fois, c'est fini : il ne redonne plus.
- Appareil photo : on vise avec la souris, clic gauche = photo (la vraie image du jeu, gardée dans le téléphone).
"""
import math
import random

from ursina import Entity, Vec3, camera, color, destroy, mouse

G = None
rng = random.Random(2006)
ETAT = dict(ouvert=False, app='accueil', daron='jamais', daron_cd=0.0, appel=None, photo=None, photo_rayon=False,
            photos=0, commande=None, prix_a4=3, msgs=[], visee=False, envoi=None, t=0.0)
UI = dict(root=None, ecran=None, viseur=None)
OFFRES = (('a4', 'Débrouille', "Imprimée maison. « C'est presque toi. »"),
          ('dechiree', 'Classique', 'Une vraie carte, petits défauts.'),
          ('parfaite', 'Premium', '« Même ta mère verrait pas la diff. »'))
W, H = .34, .66                 # le téléphone à l'écran
X0, Y0 = .6, -.02
ECRAN = (.305, .575)


def init(g):
    global G
    G = g


def actif():
    return ETAT['ouvert']


def prix(t):
    return ETAT['prix_a4'] if t == 'a4' else (20 if t == 'dechiree' else 50)


# ---------------------------------------------------------------------------------------------- ouvrir / fermer
def ouvrir():
    if ETAT['ouvert'] or not G.game['started'] or G.UI.ouvert:
        return
    ETAT['ouvert'] = True
    ETAT['app'] = 'accueil'
    ETAT['prix_a4'] = rng.randint(1, 5)
    mouse.locked = False
    j = G.joueur
    try:
        G.gens.objet_main(j, 'telephone')
    except Exception:
        pass
    j.geste, j.gt, j.geste_dur = 'mobile', 0.0, 9999.0
    G.son.jouer('ui_ouvre', None, .5, var=0)
    _construire()


def fermer():
    if not ETAT['ouvert']:
        return
    ETAT['ouvert'] = False
    ETAT['visee'] = False
    for k in ('root', 'viseur'):
        if UI[k] is not None:
            destroy(UI[k])
            UI[k] = None
    UI['ecran'] = None
    j = G.joueur
    if j.geste in ('mobile', 'selfie'):
        j.geste, j.geste_dur = None, 0.0
    try:
        G.gens.lacher_main(j)
    except Exception:
        pass
    if not G.TEST_MODE:
        mouse.locked = True
    G.son.jouer('ui_ferme', None, .4, var=0)


def basculer():
    fermer() if ETAT['ouvert'] else ouvrir()


def entree(key):
    """touches quand le téléphone est sorti. Renvoie True si la touche est prise."""
    if not ETAT['ouvert']:
        return False
    if ETAT['visee']:
        if key == 'left mouse down':
            photo()
            return True
        if key in ('right mouse down', 'escape'):
            _aller('accueil')
            return True
        return False
    if key == 'escape':
        if ETAT['app'] == 'accueil':
            fermer()
        else:
            _aller('accueil')
        return True
    if key in ('left mouse down', 'left mouse up', 'right mouse down', 'right mouse up'):
        return True                 # les clics servent au téléphone (pas à frapper)
    return False


# ---------------------------------------------------------------------------------------------- interface
def _ui():
    import interface as I
    return I


def _construire():
    I = _ui()
    root = UI['root'] = Entity(parent=camera.ui, position=(X0, Y0), z=-30)
    I._quad(root, (.008, -.01), (W + .02, H + .02), color.rgba(0, 0, 0, .45), R=.05, z=.03)
    I._quad(root, (0, 0), (W + .016, H + .016), color.hex('#2a2a33'), R=.048, z=.02)
    I._quad(root, (0, 0), (W, H), color.hex('#0e0e14'), R=.042, z=.015)
    I._quad(root, (0, H / 2 - .022), (.08, .012), color.hex('#1d1d26'), R=.006, z=.005)     # encoche
    UI['ecran'] = Entity(parent=root, z=-.01)
    I._pop(root, .85, .25)
    _rendre()


def _aller(app):
    ETAT['app'] = app
    if app == 'photo_visee':
        ETAT['visee'] = True
        if UI['root'] is not None:
            UI['root'].enabled = False
        _viseur(True)
        mouse.locked = True
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'selfie', 0.0, 9999.0
        return
    if ETAT['visee']:
        ETAT['visee'] = False
        _viseur(False)
        if UI['root'] is not None:
            UI['root'].enabled = True
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'mobile', 0.0, 9999.0
        mouse.locked = False
    _rendre()


def _vider():
    e = UI['ecran']
    for c in list(e.children):
        destroy(c)


def _barre(e, titre=None, col='#ffffff', fond=None):
    I = _ui()
    sw, sh = ECRAN
    if fond:
        I._quad(e, (0, sh / 2 - .045), (sw, .07), color.hex(fond), R=.012, z=.004)
    I._txt(e, _heure(), (-sw / 2 + .012, sh / 2 - .012), .55, color.white, origin=(-.5, .5))
    I._txt(e, 'Pakpak Mobile 4G   37 %', (sw / 2 - .012, sh / 2 - .012), .5, color.white, origin=(.5, .5))
    if titre:
        I._txt(e, titre, (0, sh / 2 - .052), .95, color.hex(col), origin=(0, 0))


def _heure():
    try:
        return G.nuit.heure_txt()               # V19 : la même heure partout (celle de la nuit)
    except Exception:
        return '23:31'


def _rendre():
    if UI['ecran'] is None:
        return
    _vider()
    {'accueil': _accueil, 'telescam': _telescam, 'tel': _contacts, 'appel': _appel, 'photo_vue': _photo_vue}.get(
        ETAT['app'], _accueil)(UI['ecran'])


def _fond(e, haut, bas):
    I = _ui()
    sw, sh = ECRAN
    for k in range(10):
        a = k / 9.0
        c = [haut[i] * (1 - a) + bas[i] * a for i in range(3)]
        I._quad(e, (0, sh / 2 - sh * (k + .5) / 10), (sw, sh / 10 + .002), color.rgb(*c), R=0, z=.01)


def _icone(e, pos, nom, col, dessin, app):
    I = _ui()
    b = I._btn(e, '', pos, (.085, .085), lambda: _aller(app), col=color.hex(col))
    dessin(b)
    I._txt(e, nom, (pos[0], pos[1] - .064), .55, color.white, origin=(0, 0))
    return b


def _d_telescam(b):
    I = _ui()
    I._quad(b, (0, 0), (.6, .6), color.white, R=.3, z=-.01)
    I._quad(b, (.0, .0), (.42, .16), color.hex('#2a8ad6'), R=.06, z=-.02)                       # avion en papier
    I._quad(b, (-.08, .12), (.3, .14), color.hex('#1d1d26'), R=.05, z=-.03)                     # masque de voleur
    for sx in (-1, 1):
        I._quad(b, (-.08 + sx * .07, .12), (.07, .06), color.white, R=.03, z=-.04)


def _d_tel(b):
    I = _ui()
    I._quad(b, (-.1, -.1), (.22, .5), color.white, R=.1, z=-.01)
    b.children[-1].rotation_z = -40
    I._quad(b, (.16, .16), (.18, .14), color.white, R=.06, z=-.02)


def _d_photo(b):
    I = _ui()
    I._quad(b, (0, -.04), (.62, .42), color.hex('#2a2a33'), R=.08, z=-.01)
    I._quad(b, (0, -.04), (.26, .26), color.hex('#c9c6dc'), R=.13, z=-.02)
    I._quad(b, (0, -.04), (.16, .16), color.hex('#3a6ad6'), R=.08, z=-.03)
    I._quad(b, (-.18, .2), (.16, .08), color.hex('#2a2a33'), R=.03, z=-.01)


def _accueil(e):
    I = _ui()
    sw, sh = ECRAN
    _fond(e, (.2, .1, .35), (.9, .45, .25))
    _barre(e)
    I._txt(e, _heure(), (0, .17), 2.6, color.white, origin=(0, 0))
    I._txt(e, 'dimanche 14 décembre', (0, .12), .62, color.rgba(1, 1, 1, .8), origin=(0, 0))
    _icone(e, (-.09, -.02), 'Téléscam', '#2a8ad6', _d_telescam, 'telescam')
    _icone(e, (0, -.02), 'Téléphone', '#3fb35a', _d_tel, 'tel')
    _icone(e, (.09, -.02), 'Photo', '#e9e2d0', _d_photo, 'photo_visee')
    c = ETAT['commande']
    if c is not None:
        I._txt(e, 'Téléscam : livraison dans %d s' % max(0, c['t']), (0, -.15), .55, color.white, origin=(0, 0))
    I._txt(e, 'Échap ou %s : ranger le téléphone' % G.nt('telephone'), (0, -sh / 2 + .03), .5,
           color.rgba(1, 1, 1, .7), origin=(0, 0))


# ---------------------------------------------------------------------------------------------- Téléscam
def _bulle(e, y, texte, moi=False):
    I = _ui()
    sw, _sh = ECRAN
    x = .03 if moi else -.03
    t = I._txt(e, texte, (x, y), .52, color.hex('#1b1e22') if not moi else color.white, origin=(0, .5),
               wordwrap=30)
    w = min(sw - .05, t.width + .03)
    h = t.height + .018
    I._quad(e, (x, y - h / 2 + .008), (w, h), color.hex('#ffffff' if not moi else '#2a8ad6'), R=.014, z=.002)
    return y - h - .012


def _telescam(e):
    I = _ui()
    sw, sh = ECRAN
    I._quad(e, (0, 0), (sw, sh), color.hex('#dfe8f0'), R=.03, z=.01)
    _barre(e, 'FauxPapiers_Express', '#ffffff', fond='#2a8ad6')
    y = sh / 2 - .1
    y = _bulle(e, y, "Yo. Papiers en tout genre. Livraison en 30 s chrono par mon cousin. Paiement en liquide.")
    for m in ETAT['msgs'][-2:]:
        y = _bulle(e, y, m[1], m[0])
    y -= .005
    for t, nom, desc in OFFRES:
        p = prix(t)
        deja = G.papiers.a_carte(t)
        lab = '%s — %d €' % (nom, p) + ('  (déjà)' if deja else '')
        b = I._btn(e, lab, (0, y - .02), (sw - .04, .042), lambda t=t: acheter(t), tsize=.62,
                   style='doux' if deja else 'primaire')
        I._txt(e, desc, (0, y - .052), .46, color.hex('#3a3f4c'), origin=(0, .5))
        y -= .082
    c = ETAT['commande']
    if c is not None:
        I._txt(e, 'Ton colis arrive dans %d s...' % max(0, c['t']), (0, -sh / 2 + .05), .55, color.hex('#2a5a9a'),
               origin=(0, 0))
    I._btn(e, '< Retour', (-sw / 2 + .05, -sh / 2 + .022), (.08, .03), lambda: _aller('accueil'), tsize=.5, style='doux')


def acheter(t):
    mg = G.magasin
    p = prix(t)
    nom = dict((a, b) for a, b, _c in OFFRES)[t]
    if G.papiers.a_carte(t):
        ETAT['msgs'].append((False, "T'en as déjà une comme ça, frérot."))
    elif ETAT['commande'] is not None or G.livraison.en_cours():
        ETAT['msgs'].append((False, "Une commande à la fois. Mon cousin a qu'un scooter."))
    elif mg.ETAT['argent'] + 1e-6 < p:
        ETAT['msgs'].append((True, "Je prends la %s." % nom))
        ETAT['msgs'].append((False, "C'est %d € en liquide. T'as que %s. Va au DAB." % (p, mg.BO_euros(mg.ETAT['argent']))))
    else:
        mg.payer_argent(p)
        ETAT['msgs'].append((True, "Je prends la %s." % nom))
        ETAT['msgs'].append((False, "Reçu %d €. Mon cousin arrive en mob' dans 30 s, au bord de la route. "
                                    "Il attend pas longtemps." % p))
        ETAT['commande'] = dict(type=t, t=30.0)
        G.combat.madness(25, 'Commander une fausse carte sur Téléscam')
    _rendre()


# ---------------------------------------------------------------------------------------------- appeler le daron
def _contacts(e):
    I = _ui()
    sw, sh = ECRAN
    I._quad(e, (0, 0), (sw, sh), color.hex('#f4f4f6'), R=.03, z=.01)
    _barre(e, 'Contacts', '#ffffff', fond='#3fb35a')
    I._quad(e, (0, .12), (sw - .03, .07), color.white, R=.012, z=.005)
    I._quad(e, (-sw / 2 + .05, .12), (.045, .045), color.hex('#5a7ad6'), R=.022, z=.004)
    I._txt(e, 'P', (-sw / 2 + .05, .12), .8, color.white, origin=(0, 0))
    I._txt(e, 'Papa', (-sw / 2 + .085, .128), .8, color.hex('#1b1e22'), origin=(-.5, 0))
    I._txt(e, 'Favori', (-sw / 2 + .085, .104), .48, color.hex('#7a7f8c'), origin=(-.5, 0))
    I._btn(e, 'Appeler', (sw / 2 - .055, .12), (.08, .036), appeler_daron, tsize=.55, style='ok')
    I._txt(e, "(c'est le seul numéro que tu connais par cœur)", (0, .06), .46, color.hex('#7a7f8c'), origin=(0, 0))
    I._btn(e, '< Retour', (-sw / 2 + .05, -sh / 2 + .022), (.08, .03), lambda: _aller('accueil'), tsize=.5, style='doux')


def appeler_daron():
    ETAT['appel'] = dict(phase='sonne', t=1.6, texte=None, choix=[])
    G.son.jouer('sonnette', None, .35, var=0, rate=.8)
    ETAT['app'] = 'appel'
    _rendre()


def _appel(e):
    I = _ui()
    sw, sh = ECRAN
    a = ETAT['appel']
    _fond(e, (.12, .2, .16), (.05, .08, .07))
    _barre(e)
    I._quad(e, (0, .17), (.09, .09), color.hex('#5a7ad6'), R=.045, z=.005)
    I._txt(e, 'P', (0, .17), 1.6, color.white, origin=(0, 0))
    I._txt(e, 'Papa', (0, .1), 1.1, color.white, origin=(0, 0))
    if a['phase'] == 'sonne':
        I._txt(e, 'Appel en cours...', (0, .065), .6, color.rgba(1, 1, 1, .7), origin=(0, 0))
    else:
        I._txt(e, 'En ligne' if a['phase'] != 'fini' else 'Appel terminé', (0, .065), .6, color.rgba(1, 1, 1, .7),
               origin=(0, 0))
    if a.get('texte'):
        t = I._txt(e, '« %s »' % a['texte'], (0, .03), .55, color.white, origin=(0, .5), wordwrap=30)
        y = .03 - t.height - .03
    else:
        y = -.02
    for lab, fn in a.get('choix', []):
        I._btn(e, lab, (0, y), (sw - .04, .05), fn, tsize=.5)
        y -= .062
    I._btn(e, 'Raccrocher', (0, -sh / 2 + .045), (.14, .042), raccrocher, tsize=.6, style='danger')


def raccrocher():
    ETAT['appel'] = None
    _aller('tel')


def _decroche():
    a = ETAT['appel']
    a['phase'] = 'parle'
    st = ETAT['daron']
    if ETAT['daron_cd'] > 0:
        a.update(phase='fini', texte="... Vous êtes bien sur le répondeur de Papa. Je ne peux pas répondre, "
                                     "et pour toi je ne répondrai pas avant un moment.", choix=[])
    elif st == 'donne':
        a.update(texte="Je t'ai déjà envoyé 100 balles. Débrouille-toi maintenant. Bisous.", choix=[], phase='fini')
    elif st == 'preuve':
        a.update(texte="Alors ? Elle arrive cette photo de tes courses ? Prends le rayon en photo et envoie-la-moi.",
                 choix=[], phase='fini')
    else:
        a.update(texte="Qu'est-ce qu'il t'arrive mon fils ?",
                 choix=[("Vérité : « pour me foutre le crâne en l'air »", verite),
                        ("Mentir : « c'est pour des courses »", mensonge)])
    _rendre()


def verite():
    a = ETAT['appel']
    G.combat.madness(30, 'Dire la vérité à son daron')
    if rng.random() < .03:
        ETAT['daron'] = 'donne'
        a.update(texte="... *long silence* ... Tu sais quoi ? Moi aussi, à ton âge. J'apprécie l'honnêteté. "
                       "Je t'envoie 100 €. C'est la dernière fois.", choix=[], phase='fini')
        G.magasin.virement(100.0, 'Papa')
        G.combat.madness(300, 'Le daron a dit oui (3 %)')
    else:
        ETAT['daron_cd'] = 300.0
        a.update(texte=rng.choice(["PARDON ?! Tu m'appelles à cette heure-ci pour ÇA ? Rappelle-moi quand t'auras retrouvé "
                                   "tes esprits.", "Te mettre une race ? Avec MON argent ? *raccroche*",
                                   "Ta mère va entendre parler de ça. Bonne nuit."]), choix=[], phase='fini')
    _rendre()


def mensonge():
    a = ETAT['appel']
    ETAT['daron'] = 'preuve'
    a.update(texte="Des courses ? À cette heure-là ? ... Mouais. Envoie-moi une photo de ce que t'achètes, que je voie "
                   "que t'es bien au magasin. Et pas une photo de bière.", choix=[], phase='fini')
    G.combat.madness(20, 'Mentir à son daron')
    _rendre()


# ---------------------------------------------------------------------------------------------- appareil photo
def _viseur(on):
    I = _ui()
    if UI['viseur'] is not None:
        destroy(UI['viseur'])
        UI['viseur'] = None
    if not on:
        return
    v = UI['viseur'] = Entity(parent=camera.ui, z=-25)
    for sx in (-1, 1):
        for sy in (-1, 1):
            I._quad(v, (sx * .55, sy * .34), (.07, .006), color.white, R=0)
            I._quad(v, (sx * .582, sy * .31), (.006, .065), color.white, R=0)
    I._quad(v, (-.52, .3), (.016, .016), color.hex('#ff3a3a'), R=.008)
    I._txt(v, 'PHOTO', (-.5, .3), .7, color.white, origin=(-.5, 0))
    I._txt(v, 'Clic gauche : prendre la photo   ·   Clic droit : retour', (0, -.42), .75, color.white, origin=(0, 0))
    I._quad(v, (0, 0), (.02, .002), color.rgba(1, 1, 1, .6), R=0)
    I._quad(v, (0, 0), (.002, .02), color.rgba(1, 1, 1, .6), R=0)


def voit_rayon():
    """le rayon nourriture du Pakpak est-il bien cadré (assez près, dans l'image, pas caché par un mur) ?"""
    from panda3d.core import Point3, Point2
    from ursina import scene
    d = G.D.DATA.get('rayon_nourriture')
    if d is None:
        return False
    cx, cy, cz = d['centre']
    cp = camera.world_position
    dist = math.dist((cp.x, cp.y, cp.z), (cx, cy, cz))
    if dist > 8.5:
        return False
    P = G.PAK
    dedans = P[0] <= cp.x <= P[1] and P[2] <= cp.z <= P[3]
    if not dedans:
        return False
    hits = 0
    for dz in (-1.8, -.9, 0, .9, 1.8):
        for dy in (-.5, .3):
            p = camera.get_relative_point(scene, Point3(cx, cy + dy, cz + dz))
            p2 = Point2()
            if camera.lens.project(p, p2) and abs(p2.x) < .85 and abs(p2.y) < .85:
                hits += 1
    return hits >= 4


def photo():
    from ursina import application
    s = G.soiree.ETAT
    s['flash'] = .9
    s['flash_col'] = (1.0, 1.0, 1.0)
    G.son.jouer('photo', None, .8, var=0)
    ETAT['photos'] += 1
    ETAT['photo_rayon'] = voit_rayon()
    try:
        tex = G.app.win.get_screenshot()
        ETAT['photo'] = tex
        G.nuit.photo_joueur(tex)                # V19 : dans la pellicule du lendemain
    except Exception:
        ETAT['photo'] = None
    G.combat.madness(5, 'Prendre une photo')
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'photo', .35, 1.2              # V29 : le téléphone à deux mains, clic
    ETAT['envoi'] = None
    _aller('photo_vue')


def _photo_vue(e):
    I = _ui()
    sw, sh = ECRAN
    I._quad(e, (0, 0), (sw, sh), color.hex('#0a0a0e'), R=.03, z=.01)
    _barre(e, 'Photo', '#ffffff')
    tex = ETAT['photo']
    if tex is not None:
        from ursina import Texture
        Entity(parent=e, model='quad', texture=Texture(tex), scale=(sw - .02, (sw - .02) / 1.78), position=(0, .08, -.005))
    else:
        I._quad(e, (0, .08), (sw - .02, (sw - .02) / 1.78), color.hex('#2a2a33'), R=0, z=.005)
    cap = 'Le rayon nourriture du Pakpak' if ETAT['photo_rayon'] else 'Une photo de la nuit'
    I._txt(e, cap, (0, -.03), .6, color.white, origin=(0, 0))
    y = -.09
    env = ETAT['envoi']
    if env is not None:
        t = I._txt(e, env, (0, y + .02), .5, color.hex('#9be36a'), origin=(0, .5), wordwrap=30)
        y -= t.height + .02
    if ETAT['daron'] == 'preuve' and env is None:
        I._txt(e, 'Envoyer à Papa ?', (0, y), .62, color.white, origin=(0, 0))
        I._btn(e, 'Oui, envoyer', (-.065, y - .045), (.12, .04), envoyer_daron, tsize=.55, style='ok')
        I._btn(e, 'Non', (.075, y - .045), (.08, .04), lambda: _aller('photo_visee'), tsize=.55, style='doux')
    else:
        I._btn(e, 'Reprendre une photo', (0, y - .03), (.2, .04), lambda: _aller('photo_visee'), tsize=.55)
    I._btn(e, '< Retour', (-sw / 2 + .05, -sh / 2 + .022), (.08, .03), lambda: _aller('accueil'), tsize=.5, style='doux')


def envoyer_daron():
    if ETAT['daron'] != 'preuve':
        return
    if ETAT['photo_rayon']:
        ETAT['daron'] = 'donne'
        ETAT['envoi'] = "Papa : « Ah, des courses ! C'est bien mon fils. Je t'envoie 100 €. Et mange des légumes. »"
        G.magasin.virement(100.0, 'Papa')
        G.combat.madness(200, 'Arnaquer son daron avec une photo du rayon')
    else:
        ETAT['envoi'] = "Papa : « C'est quoi ça ? Je vois pas de courses. Envoie-moi une vraie photo du rayon. »"
    G.son.jouer('notif', None, .6, var=0)
    _rendre()


# ---------------------------------------------------------------------------------------------- une frame
def maj(dt):
    ETAT['t'] += dt
    ETAT['daron_cd'] = max(0.0, ETAT['daron_cd'] - dt)
    c = ETAT['commande']
    if c is not None:
        c['t'] -= dt
        if c['t'] <= 0:                        # V14 : il arrive pour de vrai, en mobylette (livraison.py)
            ETAT['commande'] = None
            nom = dict((a, b) for a, b, _c in OFFRES)[c['type']]
            G.livraison.commander(c['type'], nom, 0.0)
            ETAT['msgs'].append((False, "Il arrive. Va au bord de la route, vite."))
            if ETAT['ouvert'] and ETAT['app'] in ('telescam', 'accueil'):
                _rendre()
    a = ETAT['appel']
    if a is not None and a['phase'] == 'sonne':
        a['t'] -= dt
        if a['t'] <= 0:
            _decroche()
    if ETAT['ouvert'] and ETAT['app'] in ('accueil', 'telescam') and int(ETAT['t']) != int(ETAT['t'] - dt):
        if c is not None:
            _rendre()                  # le compte à rebours de la livraison
