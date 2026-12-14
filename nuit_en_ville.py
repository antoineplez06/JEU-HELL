# -*- coding: utf-8 -*-
"""
NUIT EN VILLE - Niveau 1
Petit jeu 3D en 3e personne (Python + Ursina), ambiance de nuit, persos en
ragdoll facon Totally Accurate Battle Simulator, style "livre d'images".

Lancer :  double-clic sur "Lancer le jeu.bat"   (ou : python nuit_en_ville.py)
Fichiers :
    nuit_en_ville.py  -> le jeu (ce fichier) : persos, joueur, camera, voitures, taches
    magasin.py        -> objets, inventaire, porte-monnaie, le Pakpak, le gerant, le vol
    soiree.py         -> boire, ivresse, vomi, coma, effets d'ecran
    ivresse.py        -> modele d'alcoolemie, etats, shader d'ecran
    boissons.py       -> catalogue des boissons + modeles 3D
    police.py         -> la police (voiture, flics, arrestation)
    vie.py            -> feux tricolores, pigeons, chat, vapeur, papillons
    physique.py       -> squelettes physiques (ragdoll actif) + poses animees
    persos.py         -> apparence des personnages (morphologies, tenues, accessoires)
    gens.py           -> archetypes satiriques, traits de caractere, groupes, megots
    dialogues.py      -> dialogues a choix multiples qui changent le monde
    combat.py         -> points de vie, coups, bagarres, score de madness
    objets.py         -> objets physiques, velos, skates, modules du skatepark
    boite.py          -> file d'attente du Velours, doubler, table VIP
    decor.py          -> la carte et tous les decors
    formes.py         -> fabrique de formes arrondies (meshes)
    rendu.py          -> shaders (eclairage) et lumieres
    interface.py      -> HUD, menus, parametres
    reglages.py       -> parametres sauvegardes dans reglages.json
"""
import sys
import os
import math
from types import SimpleNamespace
import random

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
os.chdir(ICI)
if getattr(sys, 'frozen', False):
    # V26 : version .exe (sans console) : les messages et les erreurs vont dans journal.txt, à côté du jeu
    try:
        sys.stdout = sys.stderr = open(os.path.join(ICI, 'journal.txt'), 'w', encoding='utf-8', buffering=1)
    except Exception:
        pass
try:
    import numpy as np
except ImportError:
    print("Il manque 'numpy'. Lance 'Lancer le jeu.bat' (il l'installe tout seul) ou tape :")
    print("    python -m pip install numpy")
    input('Entree pour fermer...')
    sys.exit(1)

from ursina import *
from panda3d.core import Filename, AntialiasAttrib, loadPrcFileData, TransparencyAttrib
import reglages as RG

CFG = RG.charger()
TEST_MODE = '--test' in sys.argv
import programme                                  # V20 : le programme du Velours (type de nuit, déblocages)
import memoire                                    # V20 : les gens se souviennent de toi
programme.preparer(TEST_MODE)
memoire.preparer(programme.ETAT['stats'])
# limite d'images : 'ecran' = synchro verticale ; '144' / '240' = plafond ; 'illimite' = le plus possible
_SYNC = CFG.get('limite_fps') == 'ecran' and not TEST_MODE
# depth-bits 24 : le rendu passe par une texture (shader d'écran) ; sans ça, certains pilotes donnent un tampon de
# profondeur 16 bits et les façades / trottoirs scintillent (z-fighting) dès quelques mètres
loadPrcFileData('', 'framebuffer-multisample 1\nmultisamples 4\ndepth-bits 24\nsync-video %s\n' % (
    'true' if _SYNC else 'false'))
app = Ursina(size=(256, 144) if '--petit' in sys.argv else None, title='Nuit en ville - Niveau 1', borderless=False,
             development_mode=False,
             fullscreen=bool(CFG['plein_ecran']) and not TEST_MODE)
app.render.set_antialias(AntialiasAttrib.M_multisample)
import perf
perf.installer(app, ICI)
import clavier
clavier.installer(app)          # AZERTY / QWERTY : les touches suivent ton clavier


def appliquer_limite_fps():
    from panda3d.core import ClockObject
    clk = ClockObject.get_global_clock()
    lim = CFG.get('limite_fps', 'illimite')
    if lim in ('60', '144', '240') and not TEST_MODE:
        clk.set_mode(ClockObject.M_limited)
        clk.set_frame_rate(int(lim))
    elif lim == 'ecran' and not _SYNC and not TEST_MODE:
        # V16 : la vraie synchro verticale ne s'allume qu'au lancement ; d'ici là, on plafonne à la fréquence de l'écran
        clk.set_mode(ClockObject.M_limited)
        clk.set_frame_rate(frequence_ecran())
    else:
        clk.set_mode(ClockObject.M_normal)


def appliquer_detail_persos():
    PS.LOD_DIST = {'proche': 8.0, 'normal': 12.0, 'loin': 18.0}.get(CFG.get('detail_persos', 'normal'), 12.0)


def frequence_ecran():
    try:
        di = base.pipe.get_display_information()
        i = di.get_current_display_mode_index()
        f = di.get_display_mode_refresh_rate(i) if i >= 0 else 0
        return int(f) if 30 <= f <= 500 else 60
    except Exception:
        return 60


appliquer_limite_fps()
window.color = color.hex('#0d161c')
for _attr in ('entity_counter', 'collider_counter'):
    try:
        getattr(window, _attr).enabled = False
    except Exception:
        pass
try:
    window.exit_button.visible = False
    window.cog_button.enabled = False
except Exception:
    pass
Text.default_font = 'Baloo2.ttf'
camera.clip_plane_far = 1200
camera.clip_plane_near = .2
render = app.render

import rendu as RD
RD.init(app.render)
RD.tache_lumieres(camera)
render.set_shader_input('trame', .28 if CFG.get('style_bd', True) else 0.0)
import formes as F
import physique as Ph
import persos as PS
appliquer_detail_persos()
import decor as D
from interface import Interface
import ivresse as IVM
import boissons as BO

random.seed(7)
D.construire()

# --- noeuds statiques
monde_root = Entity(shader=RD.MONDE)
print('decor : %d triangles eclaires, %d lumineux' % (sum(len(v) for v in D.W.V) // 3, sum(len(v) for v in D.G.V) // 3))
D.W.node('decor').reparent_to(monde_root)
lum_root = Entity(shader=RD.LUMINEUX)
D.G.node('lumineux').reparent_to(lum_root)
CROIX = []
for _mb in D.DATA.get('croix', []):
    _e = Entity(shader=RD.LUMINEUX)
    _mb.node('croix').reparent_to(_e)
    CROIX.append(_e)
club_roof = Entity(shader=RD.MONDE)
D.DATA['club_roof'].node('toit_club').reparent_to(club_roof)
# plafond de la boite (visible de l'interieur ; le toit, lui, est cache quand on est dedans)
_pl = F.MB()
_pl.box((-22.0, 7.72, 22.0), (19.6, .12, 27.6), '#22132e')
for _xx in (-29.0, -22.0, -15.0):
    _pl.box((_xx, 7.5, 22.0), (.22, .3, 27.4), '#3a3346')          # poutres metalliques
for _zz in range(10, 36, 4):
    _pl.box((-22.0, 7.42, float(_zz)), (19.4, .14, .14), '#2e2a3a')
_pl_lum = F.MB()
for _k in range(90):
    _pl_lum.box((random.uniform(-31.5, -12.5), 7.64, random.uniform(8.5, 35.5)), (.07, .02, .07),
                random.choice(['#ff8fd0', '#7fd0ff', '#fff27a', '#ffffff']))
club_plafond = Entity(shader=RD.MONDE)
_pl.node('plafond_club').reparent_to(club_plafond)
_plf = Entity(parent=club_plafond, shader=RD.LUMINEUX)
_pl_lum.node('plafond_leds').reparent_to(_plf)
club_plafond.enabled = False
pak_roof = Entity(shader=RD.MONDE)
D.DATA['pak_roof'].node('toit_pak').reparent_to(pak_roof)
verre_np = D.DATA['verre'].node('verre')
verre_root = Entity(shader=RD.MONDE)
verre_np.reparent_to(verre_root)
for c_ in D.DATA['verre'].C:
    pass
verre_np.set_transparency(TransparencyAttrib.M_alpha)
verre_np.set_depth_write(False)
verre_np.set_bin('fixed', 12)
verre_np.set_color_scale(1, 1, 1, .22)
club_door = D.DATA['club_door']
CLUB, PAK = D.DATA['CLUB'], D.DATA['PAK']
SOLIDS, CIRCLES, CAM_BOXES, BANCS = D.SOLIDS, D.CIRCLES, D.CAM_BOXES, D.BANCS

ciel, loin, lune, halo, etoiles = D.DATA['ciel']
sky_root = Entity(shader=RD.CIEL)
for i, mb in enumerate((ciel, etoiles, lune, halo)):
    n = mb.node('ciel%d' % i)
    n.reparent_to(sky_root)
    n.set_bin('background', i)
    n.set_depth_write(False)
    n.set_depth_test(False)
    if mb is halo:
        n.set_transparency(TransparencyAttrib.M_alpha)
loin_root = Entity(shader=RD.CIEL)
loin.node('loin').reparent_to(loin_root)

# piste de danse (dalles qui changent de couleur) + boule a facettes + faisceaux
_tile = F.MB()
_tile.rbox((0, 0, 0), (1.97, .05, 1.97), .03, '#17141f')                 # cadre sombre (reste sombre quand ca s'allume)
_tile.rbox((0, .012, 0), (1.62, .05, 1.62), .06, '#9a98b0')               # dalle LED
_tile.rbox((0, .02, 0), (.92, .05, .92), .1, '#ffffff')                   # coeur plus lumineux
for _k in range(4):                                                         # 4 coins en verre
    _tile.rbox(((-.56, .56)[_k % 2], .022, (-.56, .56)[_k // 2]), (.16, .05, .16), .03, '#d8d6ea')
_tile_np = _tile.node('dalle')
dance_root = Entity(shader=RD.LUMINEUX)
DANCE_TILES = []
for ix in range(5):
    for iz in range(7):
        t = _tile_np.copy_to(dance_root)
        t.set_pos(-27 + ix * 2.0, .05, 19.0 + iz * 2.0)
        DANCE_TILES.append(t)
DANCE_COLS = programme.couleurs_piste([color.hex(c) for c in ('#ff4fd8', '#4fe6ff', '#ffe04f', '#8a4fff', '#4fff9a',
                                                                '#ff6f4f')])
_disco = F.MB()
_disco.ell((0, 0, 0), .9, '#dfe6ff', seg=14, rings=9)
for k in range(40):
    a, b = random.uniform(0, 6.28), random.uniform(-1.3, 1.3)
    _disco.box((math.cos(a) * math.cos(b) * .9, math.sin(b) * .9, math.sin(a) * math.cos(b) * .9), (.18, .18, .18),
               random.choice(['#ffffff', '#bcd0ff', '#ffd6f0']))
disco = Entity(position=(-22, 6.8, 25), shader=RD.MONDE)
_disco.node('disco').reparent_to(disco)
Entity(model='cube', position=(-22, 7.5, 25), scale=(.04, 1.4, .04), color=color.hex('#555566'))
_beam = F.MB()
_beam.cone((0, -6.6, 0), 1.6, 6.6, '#ffffff', seg=16)
beams = []
for (x, z) in ((-26, 19), (-26, 31), (-18, 19), (-18, 31)):
    e = Entity(position=(x, 7.6, z), shader=RD.LUMINEUX)
    n = _beam.node('faisceau')
    n.reparent_to(e)
    n.set_transparency(TransparencyAttrib.M_alpha)
    n.set_depth_write(False)
    n.set_two_sided(True)
    n.set_bin('fixed', 10)
    beams.append(e)


PISTE = dict(motif=0, mesure=-1, cols=None)


def maj_piste():
    """la piste suit le tempo du morceau : damier, vagues, lignes, pluie de couleurs (motif change toutes les 8 temps)."""
    try:
        bpm = son.musique_bpm()
        tm = son.temps_musique()
    except Exception:
        bpm, tm = 124.0, None
    if tm is None or not bpm:
        bpm, tm = 124.0, game['t']
    b = tm * bpm / 60.0
    mesure = int(b // 8)
    if mesure != PISTE['mesure']:
        PISTE['mesure'] = mesure
        PISTE['motif'] = (PISTE['motif'] + 1 + random.randrange(3)) % 4
        a, b2 = random.sample(range(len(DANCE_COLS)), 2)
        PISTE['cols'] = (DANCE_COLS[a], DANCE_COLS[b2])
    ca, cb = PISTE['cols']
    fb = b % 1.0
    env = math.exp(-fb * 3.2)                     # le coup de grosse caisse
    nb = int(b)
    m = PISTE['motif']
    if club.ETAT.get('noir', 0) > 0:              # coupure de courant : piste eteinte
        for t in DANCE_TILES:
            t.set_color_scale(.04, .04, .05, 1)
        return
    if nuit.ferme():                              # V19 : 5 h, lumières rallumées : la piste s'éteint
        for t in DANCE_TILES:
            t.set_color_scale(.42, .41, .44, 1)
        return
    for i, t in enumerate(DANCE_TILES):
        ix, iz = i // 7, i % 7
        if m == 0:
            on = (ix + iz + nb) % 2 == 0
            c, k = (ca if on else cb), (.3 + .7 * env if on else .18)
        elif m == 1:
            d = math.hypot(ix - 2, iz - 3)
            ph = (b * .9 - d * .45) % 1.0
            c, k = (ca if (nb // 2) % 2 == 0 else cb), .15 + .85 * math.exp(-ph * 4.0)
        elif m == 2:
            on = iz == nb % 7 or iz == 6 - nb % 7
            c, k = (ca if on else cb), (.35 + .65 * env if on else .12)
        else:
            r = (i * 7919 + nb * 104729) % 97 / 97.0
            c, k = (ca if r < .5 else cb), (.2 + .8 * env) if r < .7 else .1
        t.set_color_scale(c[0] * k, c[1] * k, c[2] * k, 1)


# ---------------------------------------------------------------------------
#  PERSONNAGES
# ---------------------------------------------------------------------------
G = sys.modules[__name__]
perso_root = Entity(shader=RD.MONDE)
perso_root.set_shader_input('rim_str', .42)
ombre_root = Entity(shader=RD.LUMINEUX)
PERSO_OFFS = [None]
RIG_RAPIDE = '--rig-classique' not in sys.argv
if RIG_RAPIDE:
    try:
        PS.OMBRES = PS.OmbresBatch(ombre_root, RD.OMBRES)
        PS.OMBRES_OBJ = PS.OmbresObjets(ombre_root, RD.OMBRES)
    except Exception as _e:
        print('Ombres groupees indisponibles :', _e)
        PS.OMBRES = None
MONDE = Ph.Monde()
PERSOS = []
QUEUE = []
rng = random.Random(11)

QUEUE_LINES = ["Ça fait une heure qu'on attend...", "Il caille ce soir.", "Tu crois qu'il va nous laisser rentrer ?",
               "J'ai mis mes plus belles chaussures.", "Le DJ est trop fort ce soir, paraît-il.",
               "T'as ta carte d'identité ?", "Je sens plus mes pieds.", "Allez, ça avance !"]
STARTLE_LINES = ["AAH !", "Hé ! Ça va pas ?!", "Tu m'as fait peur !", "Mais t'es qui toi ?", "Calme-toi !", "Quoi ?!"]
AIE_LINES = ["Aïe !", "Ouille !", "Hé !!", "Mais euh !", "Waaah !", "Ma coiffure !", "Pourquoiii ?!"]
RELEVE_LINES = ["Pfff...", "Bon.", "Qui a fait ça ?", "Ça va, ça va...", "J'ai rien vu venir."]
BOUSCULE_LINES = ["Hé, doucement !", "Regarde où tu vas !", "Oh ! Ça va pas ?", "Pardon... ou pas."]


from bulles import (bulle, fond_bulle, taille_bulle, son_bulle, eclats, pieces_volantes, maj_effets)


BULLES_LIBRES = []


PARTICULES = []


def lerp_angle(a, b, t):
    diff = (b - a + 180) % 360 - 180
    return a + diff * min(1, max(0, t))


# V16 : grille de collision. Avant, chaque perso testait TOUS les murs et TOUS les gens à chaque image ; maintenant
# seulement ceux de sa case (4 m pour le décor, 2 m pour les gens). Même résultat, ~10 fois moins de calcul.
_GR = dict(cle=None, s={}, c={}, p={}, frame=-1)
_GR_M = 1.5                   # marge (rayon du perso + ce qu'il peut bouger pendant la résolution)


from collisions import (_grille_decor, _grille_gens, resolve, _resolve_complet, obstacle_haut, inside, ray_box)
import collisions                                   # V29 : évitement, séparation (G.collisions)


from personnages import (Perso)


def look(**kw):
    return PS.look(rng, **kw)


import magasin
import soiree
import police
import vie
import gens
import dialogues
import combat
import sauvegarde
import objets
import boite
import competences
import substances
import voix
import parole
import son
import visage
import levres
import expressions
import roulage
import papiers
import telephone
import cannabis
import nuit
import trace_coke
import cle_coke
import briquet
import livraison
import demarche
import delires
import activites
import minijeu_bulle
import vue_fp
import apparence
import appart
import club
import inventaire
import pharmacie                                  # V31 : la cuillère du SDF, Zauzeil, la pharmacie
import corps
import taz
import taz_jeu
import nicotine
import toilettes
import scenarios
gens.G = G
boite.G = G

# --- le joueur
SPAWN = (1.5, -29.0)
JOUEUR_LOOK = dict(peau='#f3cfae', haut='#e8772e', bas='#2b3550', cheveux='#4a3024', chaussures='#f2f0f5',
                   coiffure='bonnet', tenue='sweat', acc=set(), large=1.0, manches='longues', second='#c9611f',
                   nez=True, bonnet_col='#2f6fe0', pompon='#ffffff')
joueur = Perso(JOUEUR_LOOK, SPAWN[0], SPAWN[1], 0, role='joueur', taille=.85)
joueur.radius = .36

# --- la file d'attente devant la boite (des gens tres differents)
_FILE_ARCH = ['influenceur', 'etudiant', 'cadre', 'teufeur', 'hipster', 'touriste', 'etudiant', 'gothique',
              'vieux_beau', 'sportif']
rng.shuffle(_FILE_ARCH)
for i in range(10):
    ind = gens.generer(gens.rng, _FILE_ARCH[i])
    p = Perso(ind['L'], -10.5 + rng.uniform(-.15, .15), 24.0 - i * 2.05, 0, role='file', taille=ind['taille'])
    p.ind = ind
    p.talk_lines = None
    QUEUE.append(p)
bouncer = Perso(look(peau='#8d5a3b', haut='#1d1d26', bas='#1d1d26', tenue='costume', coiffure='chauve',
                     acc={'lunettes_soleil', 'oreillette'}, large=1.25, chaussures='#141418', nez=True,
                     manches='longues', cravate='#1d1d26'), -10.6, 27.0, 90, role='videur', taille=1.22, lourd=4.0)
bouncer.radius = .62
# le gerant du Pakpak
gerant = Perso(look(haut='#2e86de', tenue='tablier', second='#d9433b', coiffure='casquette', casquette_col='#d9433b',
                    cheveux='#1b1b1b', acc={'badge', 'moustache'}, moustache_col='#1b1b1b', peau='#c98e62',
                    manches='courtes'), 17.0, 30.4, 180, role='gerant', taille=1.05)
gerant.talk_lines = ["Bonsoir ! Fais pas de bêtises, hein.", "Les spiritueux, c'est derrière moi : demande.",
                     "Ouvert toute la nuit, 7 jours sur 7 !", "Le café est à la machine, dans le frigo des softs."]
cashier = gerant
gerant.talk_lines = None
gerant.nom_pnj = 'Rachid'
_CHEMINS = [
    [(3, -30), (3, 36)],
    [(7, 34), (7, -30)],
    [(-5, -30), (-5, 36), (5, 37), (5, -30)],
    [(-60, 39.8), (60, 39.8)],
    [(60, 55.0), (-60, 55.0)],
    [(-2, -4), (-12.5, 3.5), (-28, 3.5), (-40, -9), (-48, -2), (-28, 3.5), (-12.5, 3.5)],
    [(16.5, -31), (30.5, -31), (30.5, -5), (16.5, -5)],
    [(-55, 55.2), (55, 55.2)],
    [(7.5, 18), (12.6, 25.5), (17.5, 25.5), (12.6, 25.5), (7.5, 32), (1, 32)],
    [(-8, -33), (-8, 1.5), (9, 1.5), (9, -33)],
    [(40, 39.8), (-40, 39.8)],
]
_PASS_ARCH = ['etudiant', 'cadre', 'touriste', 'mamie', 'bobo', 'skateur', 'sportif', 'vieux_beau', 'teufeur',
              'hipster', 'influenceur']
walkers = []
for k, ch in enumerate(_CHEMINS):
    ind = gens.generer(gens.rng, _PASS_ARCH[k % len(_PASS_ARCH)])
    w = Perso(ind['L'], ch[0][0], ch[0][1], role='passant', taille=ind['taille'])
    w.ind = ind
    w.path = ch
    w.speed = rng.uniform(1.1, 1.6) * (.75 if ind['arch'] == 'mamie' else 1.0)
    walkers.append(w)
walkers[2].path_i = 1
old = Perso(look(cheveux='#eeeeee', haut='#8a6a4e', tenue='gilet', second='#efe3c8', coiffure='gapette',
                 casquette_col='#6b5a48', acc={'moustache', 'lunettes'}, moustache_col='#eeeeee', bas='#4a4a5a',
                 chaussures='#5a3a2a'), -10.9, -18, 90, role='assis')
old.talk_lines = None
old.nom_pnj = 'Papi Lucien'
papi = old
dancers = []
_SOIR = programme.soir()                          # V20 : la foule de la boîte dépend de la nuit (la rue reste la même)
_rs = programme.rng_soir()
# V29 : une boîte qui a l'air pleine (avant : 8 danseurs perdus sur la piste) ; 20 places, un peu en quinconce
places = [(-26.0 + ix * 2.1 + (1.05 if iz % 2 else 0.0) * .5 + _rs.uniform(-.3, .3), 19.5 + iz * 2.9 + _rs.uniform(-.3, .3))
          for ix in range(5) for iz in range(4)]
_rs.shuffle(places)
_souv = memoire.danseurs(3)                       # ceux dont tu te souviens reviennent danser
for k in range(min(len(places), _SOIR['danseurs'])):
    if k < len(_souv):
        ind = memoire.ind_de(_souv[k], gens, _rs)
    else:
        ind = gens.generer(_rs, _rs.choice(_SOIR['archs']))
    d_ = Perso(ind['L'], places[k][0], places[k][1], _rs.uniform(0, 360), role='danseur', taille=ind['taille'])
    d_.ind = ind
    d_.role_orig = 'danseur'
    if k < len(_souv):
        d_.souvenir = _souv[k]
    dancers.append(d_)
dj = Perso(look(haut='#1d1d26', tenue='tshirt', second='#ff4fd8', coiffure='casquette_inv', casquette_col='#ff4fd8',
                acc={'casque'}), -30.9, 22, 90, role='dj')
barman = Perso(look(haut='#2a2a36', tenue='gilet', second='#f4f2f8', coiffure='gomina', acc={'noeud', 'moustache'},
                    cheveux='#2a2230'), -16.7, 9.7, 0, role='barman')
barman.talk_lines = None
barman.nom_pnj = 'Barman'
dj.talk_lines = ["BOUM BOUM BOUM !", "Tu veux une dédicace ?"]
vestiairiste = Perso(look(haut='#1a1a22', tenue='gilet', second='#e0b44c', coiffure='chignon', acc={'lunettes'},
                          cheveux='#3a2a20'), -14.6, 34.4, 180, role='barman')
vestiairiste.talk_lines = None
vestiairiste.nom_pnj = 'Josiane (vestiaire)'
marl = club.creer_marl(Perso, RD.MONDE)          # V15 : Marl, l'habitué du carré VIP et sa 6 L de Grey Gouse
toilettes.G = G
femmes_wc = toilettes.creer_pnj(Perso, gens)     # V15 : deux filles au miroir des toilettes des femmes
gens.creer_groupes()
gens.creer_riders()
livraison.init(G)
activites.init(G)
minijeu_bulle.init(G)
activites.creer(Perso)
pharmacie.init(G)
pharmacie.creer(Perso)                            # V31 : Baltazar, Zauzeil, Sylvie (+ l'intérieur)
demarche.init(G)
delires.init(G)
livraison.creer_livreur(Perso, look)
boite.creer_arrivants()
police.creer_flics(G)
substances.init(G)
substances.creer_dealer()
NPCS = [p for p in PERSOS if p is not joueur]

MONDE.finaliser()
activites.creer_objets()
pharmacie.creer_objets()
for p in PERSOS:
    p.corps.placer((p.x, 0, p.z), p.yaw)
MONDE.ronds = np.array([(c[0], c[1], c[2], c[3]) for c in CIRCLES], dtype=np.float64)


def maj_boites():
    bx = [(s[0], s[1], s[2], s[3], s[5]) for s in SOLIDS if s[4]]
    for d in D.DATA.get('plateformes', []):           # le carré VIP : les corps K.O. tombent dessus, pas à travers
        x0, x1, z0, z1 = d['rect']
        if d.get('rampe'):
            for k in range(4):
                xa = x0 + (x1 - x0) * k / 4
                bx.append((xa, xa + (x1 - x0) / 4, z0, z1, d['h'] * (1 - (k + .5) / 4)))
        else:
            bx.append((x0, x1, z0, z1, d['h']))
    MONDE.boites = np.array(bx, dtype=np.float64)


maj_boites()

# ---------------------------------------------------------------------------
#  VOITURES
# ---------------------------------------------------------------------------
CAR_COLS = ['#e8735a', '#3f7dd6', '#f2c230', '#efe3c8', '#3fa77a', '#8e5a9b', '#f29a3a', '#3fb7b0', '#5a6a9a']
_CAR_CACHE = {}
STOP = {1: -7.6, -1: 9.6}       # ligne d'arret avant le passage pieton (selon le sens)


from voitures import (car_nodes, build_car, Car, chocs_voitures)


CARS = []
for i in range(5):
    CARS.append(Car(0, -80 + i * 34 + random.uniform(0, 8)))
for i in range(5):
    CARS.append(Car(1, 80 - i * 34 - random.uniform(0, 8)))
# V15 : 64 lumières en tout (le shader n'en voit que les 16 utiles) : 6 places pour gyrophare et phares
CAR_LIGHT_SLOTS = [RD.add_light((0, -50, 0), (0, 0, 0), .1, 0.0) for _ in range(6)]
for (x, z, r, col) in ((19, 6, 0, '#8a96a8'), (27, 12.5, 180, '#c94f5f')):
    pc = Entity(position=(x, 0, z), rotation_y=r, shader=RD.MONDE)
    build_car(pc, col)
    o = PS.ombre(pc)
    o.set_scale(2.0, 1, 4.2)
    D.solid(x - 1, x + 1, z - 2.15, z + 2.15, 1.5)
    CAM_BOXES.append([x - 1, 0, z - 2.1, x + 1, 1.4, z + 2.1, None])
maj_boites()

# ---------------------------------------------------------------------------
#  ETAT DU JOUEUR
# ---------------------------------------------------------------------------
JS = dict(vy=0.0, sitting=None, deaths=0, shout_cd=0.0, in_pak=False, in_club=False, allowed=False, danse=False,
          vip=False, saut_velo=False, danse_t=0.0, pote=False,
          road_north=False, door_cd=0.0, all_done=False, coyote=0.0, jump_buf=0.0, run_toggle=False, ko_count=0,
          bonus_done=False, moved=0.0, cam_moved=0.0, pushed=False, run_used=False, jump_used=False, drank=False,
          immobile=0.0, arrete=False, trebuche_cd=0.0)
BONUS_N = 10
game = dict(started=TEST_MODE, paused=False, t=0.0, tile_t=0.0, shake=0.0)

# ---------------------------------------------------------------------------
#  CAMERA
# ---------------------------------------------------------------------------
cam_pivot = Entity(position=(SPAWN[0], 1.3, SPAWN[1]))
camera.parent = cam_pivot
camera.position = (0, 0, -7)
camera.rotation = (0, 0, 0)
camera.fov = CFG['fov']
cam_state = dict(yaw=0.0, pitch=18.0, dist=float(CFG['distance_camera']), idle=0.0, orbit=0.0)


from camera_jeu import (secousse, _degagement_cam, _rayon_cam, camera_fp, basculer_vue, cacher_pres_camera,
    maj_camera)


VUE = dict(tete_cachee=False)


_CACHES = {}


CAM_TEST = [None]          # (position, point vise) : camera libre des tests automatiques


# ---------------------------------------------------------------------------
#  TACHES / INTERFACE
# ---------------------------------------------------------------------------
TASKS = [
    ('pakpak', "Entrer dans le Pakpak"),
    ('achat', "Acheter un truc à boire"),
    ('vol', "Piquer un truc sans te faire choper"),
    ('banc', "S'asseoir sur un banc du parc"),
    ('crier', "Faire sursauter la file d'attente"),
    ('route', "Traverser la route (aller-retour)"),
    ('boite', "Entrer dans la boîte de nuit"),
    ('figure', "Plaquer une figure au skatepark"),
    ('pote', "Se faire un pote dans la rue"),
]
DONE = {k: False for k, _ in TASKS}


from partie import (on_change, jouer, quitter, recommencer, au_depart, teleporter_joueur, mouse_reprendre,
    changer_look_joueur, resume_pause, ouvrir_competences, complete, compter_ko, objectif)


UI = Interface(CFG, on_change, jouer, quitter, au_depart, IVM.ETATS)
UI.set_taches(TASKS, 'Bonus : faire tomber %d personnes (0/%d)' % (BONUS_N, BONUS_N))
UI.maj_aide()
import demarrage
demarrage.lancer(G)          # tous les modules, dans l'ordre écrit dans demarrage.py


UI.resume = resume_pause


# ---------------------------------------------------------------------------
#  TOUCHES
# ---------------------------------------------------------------------------
from actions import (tient, est, relache, nt, dist_j, minijeu, nearest_interaction, parler, sit, stand_up,
    talk_bouncer, crier, lancer_objet, pousser, renverse_joueur, ntc, peut_rouler_ici, aides_contexte)


# ---------------------------------------------------------------------------
#  INTERACTIONS
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
#  OBJECTIF SUIVANT (fleche)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
#  BOUCLE DE JEU
# ---------------------------------------------------------------------------


from boucle import (maj_joueur, _maj_joueur, maj_zones, chocs_dominos, update, _update, maj_perf_aff, input)


_perf = dict(n=0, t=0.0)


_COURT = {'left mouse': 'Clic G', 'right mouse': 'Clic D', 'middle mouse': 'Clic M', 'scroll down': 'Molette',
          'scroll up': 'Molette', 'space': 'Espace', 'left shift': 'Maj', 'tab': 'Tab'}


PERF_AFF = Text(parent=camera.ui, text='', position=(window.aspect_ratio / 2 - .02, .47), origin=(.5, .5), scale=.85,
                color=color.hex('#ffd166'), enabled=False, z=-20)
PERF_AFF.t = 0.0


if not TEST_MODE:
    mouse.locked = False
    UI.hud(False)
    if nuit.NUIT['suite'] and papiers.PROFIL.get('prenom'):    # V19 : « Soirée suivante » : direct dans l'appart
        jouer()
    else:
        UI.titre()
__import__('cache_modeles').fin_chargement()      # V18 : les persos apparus ensuite ne vont pas dans le cache

# ---------------------------------------------------------------------------
#  MODE TEST (captures d'ecran automatiques puis quitte)
# ---------------------------------------------------------------------------
if TEST_MODE:
    exec(open(os.path.join(ICI, 'test_jeu.py'), encoding='utf-8').read())

app.run()
