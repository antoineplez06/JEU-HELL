# -*- coding: utf-8 -*-
"""
LA NUIT (V19) : l'heure qui tourne, de 22 h 30 (dans ton appart) à 6 h (le soleil se lève).
- Les moments de la nuit : la boîte se remplit (jusqu'à 0 h 30), l'apogée, les gens qui commencent à rentrer
  (3 h 30), plus personne n'entre (4 h 30), dernier morceau (4 h 45), lumières rallumées et fermeture (5 h),
  le videur fait sortir les derniers, puis l'aube (le ciel pâlit, les étoiles s'éteignent).
- Les fins de soirée : rentrer te coucher, t'endormir sur un banc au lever du soleil, le coma, tomber à 0 PV.
  Chacune mène à l'écran du lendemain (lendemain.py).
- Le carnet de la nuit : ce qui s'est passé (les points de madness et leur nom), l'alcool bu, l'argent, les gens
  croisés, la distance, le temps sur la piste... et la pellicule : tes photos et des souvenirs pris tout seuls aux
  moments forts (« des photos que tu ne te rappelles pas avoir prises »).
- La gueule de bois du lendemain, gardée pour la soirée suivante (moins de PV au départ, à soigner dans l'appart).
"""
import math
import random

from ursina import Entity, Text, camera, color, invoke, mouse

G = None
rng = random.Random()

DEBUT = 22 * 60 + 30            # 22 h 30, en minutes depuis minuit la veille
FIN = 30 * 60                   # 6 h du matin
DUREES = {'courte': 35.0, 'normale': 55.0, 'longue': 85.0}     # minutes réelles pour toute la nuit
H_PLEINE = 24 * 60 + 30         # 0 h 30 : la boîte est pleine
H_DEPARTS = 27 * 60 + 30        # 3 h 30 : les gens commencent à rentrer
H_COMPLET = 28 * 60 + 30        # 4 h 30 : plus personne n'entre
H_DERNIER = 28 * 60 + 45        # 4 h 45 : dernier morceau
H_FERME = 29 * 60               # 5 h : lumières rallumées, fermeture
H_DEHORS = 29 * 60 + 6          # le videur fait sortir les derniers
H_AUBE = 28 * 60 + 50           # le ciel commence à pâlir
JOURS = ['jeudi', 'vendredi', 'samedi']
NOMS_GUEULE = ['Frais comme un gardon', 'Petite tête', 'Bonne gueule de bois', 'Gueule de bois sévère',
               'Mort-vivant']
DESC_GUEULE = ["Tu te lèves en sifflant. C'est suspect.",
               "Un léger voile. Un grand verre d'eau et ça repart.",
               "La lumière fait mal, le frigo est loin, ta bouche a un goût de cendrier.",
               "Chaque battement de cœur résonne dans ton crâne. Tu promets de ne plus jamais boire.",
               "Tu n'es plus une personne. Tu es une gueule de bois avec des jambes."]

NUIT = dict(m=float(DEBUT), gel=False, fin=None, fin_m=None, faits=set(), phase='debut', aube=0.0,
            argent0=None, alcool0=0.0, bac_max=0.0, dist=0.0, piste=0.0, px=None, pz=None, gens=set(),
            journal=[], pellicule=[], capt=None, capt_t=-999.0, t=0.0, lumieres=[], horloge=None, gueule=0,
            gueule_soin=0, test_ui=False, ferme_vu=False, suite=False, rentre_m=None, cause=None)


def init(g):
    global G
    G = g
    NUIT['gel'] = bool(G.TEST_MODE)
    if G.TEST_MODE:
        NUIT['m'] = 24 * 60 + 45                 # tests : l'heure ne tourne pas, 0 h 45 (la boîte est pleine)
        NUIT['faits'].add(24 * 60)
    try:
        lg = (G.sauvegarde.STATS.get('lendemain') or {}) if not G.TEST_MODE else {}
        NUIT['gueule'] = int(lg.get('gueule', 0)) if lg.get('a_appliquer') else 0
    except Exception:
        NUIT['gueule'] = 0
    NUIT['suite'] = '--suite' in __import__('sys').argv and not G.TEST_MODE
    if NUIT['suite']:                              # « Soirée suivante » : on garde le prénom de la veille
        try:
            p = (G.sauvegarde.STATS.get('lendemain') or {}).get('prenom')
            if p:
                G.papiers.choisir_prenom(p)
        except Exception:
            pass
    _ciel_aube()
    _lumieres_fermeture()
    _horloge()


# ------------------------------------------------------------------ l'heure
def minutes():
    return NUIT['m']


def heure_txt(m=None):
    m = int(NUIT['m'] if m is None else m) % (24 * 60)
    return '%02d:%02d' % (m // 60, m % 60)


def heure_longue(m=None):
    m = int(NUIT['m'] if m is None else m) % (24 * 60)
    return '%dh%02d' % (m // 60, m % 60)


def regler_heure(m):
    """pour les tests (et le poste de police) : on saute à une heure donnée."""
    NUIT['m'] = float(m)
    for k in [k for k in NUIT['faits'] if isinstance(k, int) and k > m]:
        NUIT['faits'].discard(k)


def arrestation():
    """une nuit au poste, ça prend du temps : 1 h 15 de moins pour faire la fête."""
    NUIT['arrete'] = True
    avancer(75)
    return heure_longue()


def avancer(minutes_):
    NUIT['m'] = min(FIN - 1.0, NUIT['m'] + minutes_)


def jour():
    try:
        n = max(1, int(G.sauvegarde.STATS.get('soirees', 1)))
    except Exception:
        n = 1
    return JOURS[(n - 1) % len(JOURS)], n


def ferme():
    return NUIT['m'] >= H_FERME


def entree_fermee():
    """après 4 h 30, le videur ne fait plus entrer personne."""
    return NUIT['m'] >= H_COMPLET


def phase():
    m = NUIT['m']
    if m < H_PLEINE:
        return 'debut'
    if m < H_DEPARTS:
        return 'apogee'
    if m < H_FERME:
        return 'fin'
    return 'fermeture' if m < H_DEHORS + 10 else 'aube'


def debut():
    """la soirée commence vraiment (on sort de l'appart) : on note d'où on part."""
    NUIT['argent0'] = G.magasin.ETAT['argent']
    try:
        NUIT['deja'] = set(G.sauvegarde.STATS.get('exploits', []))
        lg = G.sauvegarde.STATS.get('lendemain')
        if lg:
            lg['a_appliquer'] = False                  # la gueule de bois est « consommée » par cette soirée
    except Exception:
        NUIT['deja'] = set()


def bloque():
    """la nuit est finie : plus aucune touche ne compte (l'écran du lendemain est là)."""
    return NUIT['fin'] is not None


def _vitesse():
    d = DUREES.get(G.CFG.get('duree_nuit', 'normale'), DUREES['normale'])
    return (FIN - DEBUT) / (d * 60.0)


# ------------------------------------------------------------------ chaque image
def maj(dt):
    if NUIT['fin'] is not None:
        return
    g = G.game
    if not g.get('started') and not G.appart.actif():
        return
    if g.get('paused') and not G.appart.actif():
        return
    NUIT['t'] += dt
    if not NUIT['gel']:
        NUIT['m'] = min(float(FIN), NUIT['m'] + dt * _vitesse())
    _carnet(dt)
    _moments()
    _foule(dt)
    _aube_maj()
    _maj_horloge()
    _souvenir_maj()
    if NUIT['m'] >= FIN and not NUIT['gel'] and not G.minijeu():
        finir('lit' if G.appart.actif() else 'aube')


def _carnet(dt):
    j = G.joueur
    if NUIT['argent0'] is None and g_started():
        debut()
    try:
        NUIT['bac_max'] = max(NUIT['bac_max'], G.soiree.IV.bac)
    except Exception:
        pass
    if NUIT['px'] is not None and not G.appart.actif():
        d = math.hypot(j.x - NUIT['px'], j.z - NUIT['pz'])
        if d < 3.0:                                 # une téléportation ne compte pas comme une marche
            NUIT['dist'] += d
    NUIT['px'], NUIT['pz'] = j.x, j.z
    if G.JS.get('danse') or (getattr(j, 'danse_ev', None) and G.JS.get('in_club')):
        NUIT['piste'] += dt


def g_started():
    return bool(G.game.get('started'))


def _une_fois(cle):
    if cle in NUIT['faits']:
        return False
    NUIT['faits'].add(cle)
    return True


def _dans_club():
    return bool(G.JS.get('in_club'))


def _moments():
    m = NUIT['m']
    dedans = _dans_club()
    if m >= 24 * 60 and _une_fois(24 * 60) and dedans:
        G.dj.dire("IL EST MINUIIIIT ! Les mains en l'air !", 3.5, '#ff4fd8')
    if m >= H_COMPLET and _une_fois(H_COMPLET):
        if not dedans and math.hypot(G.joueur.x - G.bouncer.x, G.joueur.z - G.bouncer.z) < 20:
            G.bouncer.dire("C'est complet pour ce soir. Rentrez chez vous.", 3.5)
    if m >= H_DERNIER and _une_fois(H_DERNIER) and dedans:
        G.dj.dire("Allez, DERNIER MORCEAU ! Donnez tout !", 4.0, '#ff4fd8')
        G.UI.notif('Dernier morceau.', color.hex('#ff4fd8'), 3.0)
    if m >= H_FERME and _une_fois(H_FERME):
        _fermeture()
    if m >= H_DEHORS and _une_fois(H_DEHORS):
        _faire_sortir()
    # musique : un peu moins fort en tout début de soirée, coupée à la fermeture
    try:
        if m >= H_FERME:
            cible = 0.0
        elif m < H_PLEINE:
            cible = .75 + .25 * (m - DEBUT) / (H_PLEINE - DEBUT)
        else:
            cible = 1.0
        mus = G.son.MUS
        mus['mult_nuit'] = mus.get('mult_nuit', 1.0) + (cible - mus.get('mult_nuit', 1.0)) * .02
    except Exception:
        pass
    # lumières de fin de soirée
    k = max(0.0, min(1.0, (m - H_FERME) / 1.5))
    for i, pos in NUIT['lumieres']:
        G.RD.set_light(i, pos, (1.0, .97, .9), 13.0, 1.6 * k)


def _fermeture():
    if _dans_club():
        G.UI.gros('5 H : LES LUMIÈRES SE RALLUMENT', 'La musique s\'arrête. Tout le monde a une sale tête.',
                  color.hex('#f6e9cf'), 4.0)
        G.dj.dire("Merci la team ! Bonne nuit, rentrez bien !", 4.0, '#ff4fd8')
    for p in list(getattr(G, 'dancers', [])):
        if p.etat == 'ok':
            p.role = 'idle'
            p.home = (p.x, p.z, p.yaw)
    # la file d'attente se disperse dans la rue
    try:
        F = G.boite.F
        chemins = [[(-5, 30), (-5, -30), (3, -30), (3, 36)], [(-5, 36), (5, 37), (5, -30)], [(3, 36), (3, -30)]]
        for i, p in enumerate(list(F['liste'])):
            if p is G.joueur:
                continue
            F['liste'].remove(p)
            p.cible_file = None
            p.role = 'passant'
            p.path = chemins[i % len(chemins)]
            p.path_i = 0
            p.speed = rng.uniform(1.0, 1.4)
            p.retour = False
        G.boite.placer_cibles()
    except Exception:
        pass


def _faire_sortir():
    if _dans_club() and not G.appart.actif():
        if G.minijeu():
            NUIT['faits'].discard(H_DEHORS)          # on attend la fin du mini-jeu
            return
        G.teleporter_joueur(-7.8, 27.0)
        G.UI.gros('DEHORS', 'Le videur te pousse gentiment vers la sortie. La boîte est fermée.',
                  color.hex('#c8bfae'), 3.5)
    G.JS['allowed'] = False
    G.JS['vip'] = False
    try:
        G.club_door[4] = True
        G.maj_boites()
    except Exception:
        pass
    for p in list(getattr(G, 'dancers', [])):
        p.actif = False
        p.rig.cacher(True)


def _foule(dt):
    """la boîte se remplit jusqu'à 0 h 30 et se vide à partir de 3 h 30 (sans que tu voies personne disparaître)."""
    if NUIT['gel'] and not NUIT.get('foule_test'):
        return
    ds = list(getattr(G, 'dancers', []))
    if not ds or NUIT['m'] >= H_DEHORS:
        return
    m = NUIT['m']
    if m < H_PLEINE:
        frac = .4 + .6 * (m - DEBUT) / (H_PLEINE - DEBUT)
    elif m < H_DEPARTS:
        frac = 1.0
    else:
        frac = 1.0 - .55 * (m - H_DEPARTS) / (H_FERME - H_DEPARTS)
    voulu = max(1, int(round(frac * len(ds))))
    actifs = [p for p in ds if p.actif]
    if len(actifs) == voulu:
        return
    j = G.joueur
    dedans = _dans_club()
    for p in (ds if len(actifs) < voulu else reversed(ds)):
        loin = not dedans or math.hypot(p.x - j.x, p.z - j.z) > 14
        if not loin or p.etat != 'ok':
            continue
        if len(actifs) < voulu and not p.actif:
            p.actif = True
            p.rig.cacher(False)
            return
        if len(actifs) > voulu and p.actif:
            p.actif = False
            p.rig.cacher(True)
            return


# ------------------------------------------------------------------ aube
_NUIT_AMB = dict(sky_amb=(.31, .41, .50), gnd_amb=(.31, .25, .22), fog_col=(.15, .15, .16), moon_col=(.24, .36, .46))
_AUBE_AMB = dict(sky_amb=(.60, .60, .66), gnd_amb=(.46, .40, .38), fog_col=(.58, .52, .55), moon_col=(.62, .46, .34))


def _ciel_aube():
    import numpy as np
    import formes as F
    from panda3d.core import TransparencyAttrib
    try:
        D = F._sphere_tpl(32, 16)
        V = D * 410
        y = np.clip(D[:, 1], -0.2, 1)
        t = np.clip(y / .6, 0, 1) ** .7
        horizon = np.array((.98, .66, .46))
        milieu = np.array((.78, .70, .74))
        zenith = np.array((.40, .52, .72))
        col = np.where((t < .3)[:, None], horizon + (milieu - horizon) * (t / .3)[:, None],
                       milieu + (zenith - milieu) * ((t - .3) / .7)[:, None])
        mb = F.MB()
        mb.add(V, -D, col)
        n = mb.node('aube')
        n.reparent_to(G.sky_root)
        n.set_bin('background', 0)
        n.set_depth_write(False)
        n.set_depth_test(False)
        n.set_transparency(TransparencyAttrib.M_alpha)
        n.set_alpha_scale(0.0)
        n.hide()
        for c in G.sky_root.children:
            if c.name == 'ciel0':
                c.set_bin('background', -1)
            if c.name in ('ciel1', 'ciel2'):
                c.set_transparency(TransparencyAttrib.M_alpha)
        NUIT['aube_n'] = n
    except Exception as e:
        print('aube indisponible :', e)
        NUIT['aube_n'] = None


def _aube_maj():
    m = NUIT['m']
    k = max(0.0, min(1.0, (m - H_AUBE) / (FIN - H_AUBE)))
    k = k * k * (3 - 2 * k)
    if abs(k - NUIT['aube']) < .002:
        return
    NUIT['aube'] = k
    n = NUIT.get('aube_n')
    if n is not None:
        if k > 0:
            n.show()
        n.set_alpha_scale(k)
    for c in G.sky_root.children:
        if c.name in ('ciel1', 'ciel2', 'ciel3'):
            c.set_alpha_scale(max(0.0, 1 - k * 1.4))
    R = G.RD._state['render']
    from ursina import Vec3
    for cle in _NUIT_AMB:
        a, b = _NUIT_AMB[cle], _AUBE_AMB[cle]
        R.set_shader_input(cle, Vec3(*[a[i] + (b[i] - a[i]) * k for i in range(3)]))


def _lumieres_fermeture():
    """3 néons blancs au plafond de la boîte, éteints jusqu'à 5 h."""
    NUIT['lumieres'] = []
    for pos in ((-22.0, 4.2, 25.0), (-17.0, 4.2, 15.0), (-27.0, 4.2, 15.5)):
        try:
            i = G.RD.add_light(pos, (1.0, .97, .9), 13.0, 0.0)
            NUIT['lumieres'].append((i, pos))
        except Exception:
            pass


# ------------------------------------------------------------------ l'horloge (petite, en haut à droite)
def _horloge():
    try:
        import interface as IF
        e = Entity(parent=G.UI.tr, z=-.01)
        IF.carte(e, (0, 0), (.118, .046), IF.NUIT, IF.CREME, R=.016, origin=(.5, .5), epais=.0025, alpha=.88)
        NUIT['horloge_t'] = IF._txt(e, '', (-.059, -.0235), .95, IF.CREME, origin=(0, 0), font=IF.F_ETIQ)
        NUIT['horloge'] = e
        e.enabled = False
    except Exception as ex:
        print('horloge indisponible :', ex)
        NUIT['horloge'] = None


def _maj_horloge():
    e = NUIT['horloge']
    if e is None:
        return
    UI = G.UI
    on = bool(getattr(UI, '_hud_on', False)) and not getattr(UI, 'tab', False) and not G.appart.actif()
    if e.enabled != on:
        e.enabled = on
    if on:
        t = heure_txt()
        if NUIT['horloge_t'].text != t:
            NUIT['horloge_t'].text = t
            NUIT['horloge_t'].color = color.hex('#ffb38a') if NUIT['m'] >= H_DERNIER else color.hex('#f6e9cf')


# ------------------------------------------------------------------ le carnet
def noter(label, pts):
    if not label or NUIT['fin'] is not None:
        return
    NUIT['journal'].append((NUIT['m'], label, int(pts)))
    try:
        G.memoire.noter(label, pts)
    except Exception:
        pass
    if pts >= 30 and label not in ('Prendre une photo',) and len(NUIT['pellicule']) < 14:
        if NUIT['t'] - NUIT['capt_t'] > 40.0:
            NUIT['capt'] = label


def rencontre(p):
    try:
        if p is not None and p is not G.joueur and getattr(p, 'role', '') not in ('flic',):
            NUIT['gens'].add(id(p))
            G.memoire.parle(p)
    except Exception:
        pass


def photo_joueur(tex):
    if tex is not None and len([x for x in NUIT['pellicule'] if x[2]]) < 6:
        NUIT['pellicule'].append((_reduire(tex), 'Ta photo, %s' % heure_longue(), True, NUIT['m']))


def _reduire(tex, w=480, h=270):
    try:
        from panda3d.core import PNMImage, Texture
        src = PNMImage()
        tex.store(src)
        img = PNMImage(w, h)
        img.quick_filter_from(src)
        t = Texture('souvenir')
        t.load(img)
        return t
    except Exception:
        return tex


def _souvenir_maj():
    lab = NUIT['capt']
    if lab is None:
        return
    if G.appart.actif() or G.soiree.ETAT.get('noir', 0) > .3 or G.soiree.ETAT.get('coma'):
        return
    NUIT['capt'] = None
    NUIT['capt_t'] = NUIT['t']
    tex = capturer_sans_interface()
    if tex is not None:
        NUIT['pellicule'].append((tex, lab, False, NUIT['m']))


def capturer_sans_interface():
    try:
        app = G.app
        ui = camera.ui
        ui.hide()
        app.graphicsEngine.render_frame()
        tex = app.win.get_screenshot()
        ui.show()
        return _reduire(tex) if tex is not None else None
    except Exception:
        try:
            camera.ui.show()
        except Exception:
            pass
        return None


# ------------------------------------------------------------------ la gueule de bois
def calcul_gueule(cause):
    """0 à 4, d'après l'alcool, le taux maximum, les mélanges, l'eau, l'heure du coucher et l'endroit."""
    try:
        g_alc = max(0.0, getattr(G.soiree.IV, 'total_g', 0.0) - NUIT['alcool0'])
    except Exception:
        g_alc = 0.0
    s = NUIT['bac_max'] * 1.1 + g_alc / 10.0 * .12
    drogues = ('taz', 'Poppers', 'trace', 'joint', 'Souffler', 'gencives', 'champignon', 'MD', 'coke')
    s += .45 * len({d for _, lab, _ in NUIT['journal'] for d in drogues if d.lower() in lab.lower()})
    try:
        eau = G.corps.S['eau']
        s += max(0.0, .85 - eau) * 1.6
    except Exception:
        pass
    m = NUIT['fin_m'] or NUIT['m']
    if m > 27 * 60:
        s += .4
    if cause in ('aube', 'coma'):
        s += .8
    if cause == 'mort':
        s += 1.0
    if g_alc < 5 and NUIT['bac_max'] < .2 and s < 1:
        return 0
    return int(max(0, min(4, round(s))))


def appliquer_gueule():
    """au départ de la soirée suivante (dans l'appart) : moins de PV."""
    n = NUIT['gueule'] - NUIT['gueule_soin']
    if n <= 0:
        return
    try:
        P = G.combat.PV
        P['max'] = max(60.0, 100.0 - 8.0 * n)
        P['pv'] = min(P['pv'], P['max'])
    except Exception:
        pass


def soigner_gueule(n=1):
    if NUIT['gueule'] - NUIT['gueule_soin'] <= 0:
        return False
    NUIT['gueule_soin'] += n
    try:
        P = G.combat.PV
        P['max'] = min(100.0, P['max'] + 8.0 * n)
        P['pv'] = min(P['max'], P['pv'] + 8.0 * n)
    except Exception:
        pass
    return True


def gueule_restante():
    return max(0, NUIT['gueule'] - NUIT['gueule_soin'])


# ------------------------------------------------------------------ la fin de la nuit
TITRES_FIN = {
    'lit': ('AU LIT', "Tu t'écroules tout habillé à %s."),
    'aube': ('LE SOLEIL SE LÈVE', "Tu t'assois deux minutes sur un banc... et tu t'endors."),
    'coma': ('COMA ÉTHYLIQUE', "Les secours t'emmènent."),
    'mort': ('TOUT DEVIENT NOIR', "%s"),
}


def finir(cause, detail=''):
    """fin de la soirée. Renvoie True si l'écran du lendemain prend la main."""
    if NUIT['fin'] is not None:
        return True
    if G.TEST_MODE and not NUIT['test_ui']:
        NUIT.setdefault('fins_test', []).append(cause)
        return False
    NUIT['fin'] = cause
    NUIT['fin_m'] = NUIT['m']
    NUIT['detail'] = detail
    if cause == 'lit' or G.appart.actif():
        NUIT['rentre_m'] = NUIT['m']
    bilan_ = bilan()
    try:
        bilan_['deblocages'] = G.programme.nouveaux_deblocages(bilan_)
        bilan_['souvenirs'] = G.memoire.fin_de_nuit(bilan_)
    except Exception as e:
        print('fin de nuit (mémoire, déblocages) :', e)
        bilan_.setdefault('deblocages', [])
        bilan_.setdefault('souvenirs', [])
    try:
        S = G.sauvegarde.STATS
        S['lendemain'] = dict(gueule=bilan_['gueule'], a_appliquer=True, cause=cause, nuit=bilan_['n'],
                              prenom=G.papiers.PROFIL.get('prenom'))
        G.sauvegarde.sauver(force=True)
    except Exception:
        pass
    titre, sous = TITRES_FIN.get(cause, TITRES_FIN['lit'])
    if '%s' in sous:
        sous = sous % (heure_longue() if cause == 'lit' else (detail or 'Tu tombes et tout devient noir.'))
    if cause != 'coma':
        G.UI.gros(titre, sous, color.hex('#ffd166'), 3.2)
    mouse.locked = False
    invoke(_montrer_lendemain, bilan_, delay=.4 if cause == 'coma' else 2.8)
    return True


def _montrer_lendemain(b):
    try:
        if G.appart.ETAT.get('ui') is not None:
            from ursina import destroy
            destroy(G.appart.ETAT['ui'])
            G.appart.ETAT['ui'] = None
    except Exception:
        pass
    G.game['paused'] = True
    G.UI.hud(False)
    mouse.locked = False
    import lendemain
    lendemain.montrer(b)


def bilan():
    cause = NUIT['fin'] or 'lit'
    jour_, n = jour()
    try:
        g_alc = max(0.0, getattr(G.soiree.IV, 'total_g', 0.0) - NUIT['alcool0'])
    except Exception:
        g_alc = 0.0
    try:
        argent = G.magasin.ETAT['argent']
    except Exception:
        argent = 0.0
    labs = [lab for _, lab, _ in NUIT['journal']]
    try:
        mad = G.combat.MAD['score']
        titre = G.combat.titre_madness()
    except Exception:
        mad, titre = 0, ''
    try:
        ko = G.JS.get('ko_count', 0)
    except Exception:
        ko = 0
    gueule = calcul_gueule(cause)
    return dict(cause=cause, jour=jour_, n=n, fin_m=NUIT['fin_m'] or NUIT['m'], rentre_m=NUIT['rentre_m'],
                verres=g_alc / 10.0, bac_max=NUIT['bac_max'], argent0=NUIT['argent0'] if NUIT['argent0'] is not None
                else argent, argent=argent, gens=len(NUIT['gens']), ko=ko, mad=mad, titre=titre,
                dist=NUIT['dist'], piste=NUIT['piste'], labels=labs, journal=list(NUIT['journal']),
                pellicule=list(NUIT['pellicule']), gueule=gueule, detail=NUIT.get('detail', ''),
                ko_subi=labs.count('Se faire mettre K.O.'), arrete=bool(NUIT.get('arrete')),
                premieres=[l_ for l_ in dict.fromkeys(labs) if l_ not in NUIT.get('deja', set())
                           and l_ != 'Test de sauvegarde'])
