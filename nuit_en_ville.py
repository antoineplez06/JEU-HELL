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
    else:
        clk.set_mode(ClockObject.M_normal)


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
render.set_shader_input('trame', .28 if CFG.get('style_bd', True) else 0.0)
import formes as F
import physique as Ph
import persos as PS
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
DANCE_COLS = [color.hex(c) for c in ('#ff4fd8', '#4fe6ff', '#ffe04f', '#8a4fff', '#4fff9a', '#ff6f4f')]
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


def bulle(text, col='#ffffff', scale=10):
    t = Text(parent=scene, text=text, billboard=True, origin=(0, 0), scale=scale, color=color.hex(col),
             always_on_top=True)
    fond_bulle(t)
    return t


def fond_bulle(t, pad=(.05, .03), rad=.018, col=None):
    """fond arrondi d'une bulle 3D, toujours DERRIERE le texte."""
    t.create_background(padding=pad, radius=rad, color=col or color.rgba(.09, .1, .11, .86))
    t.background_entity.set_bin('fixed', -5)
    t.background_entity.set_depth_test(False)
    t.background_entity.set_depth_write(False)


def taille_bulle(t, base):
    """garde les bulles lisibles : plus petites quand la camera est tout pres."""
    d = (t.world_position - camera.world_position).length()
    t.scale = base * min(1.0, max(.13, d / 13.0))


BULLES_LIBRES = []


def son_bulle(pos, text, col='#ffffff'):
    """petite bulle de bruitage qui monte et disparait (CLING, Pop, +2 EUR...)."""
    t = Text(parent=scene, text=text, billboard=True, origin=(0, 0), scale=10, color=color.hex(col),
             always_on_top=True, position=Vec3(pos[0], pos[1] + .3, pos[2]))
    BULLES_LIBRES.append([t, 1.2])


PARTICULES = []


def eclats(pos, col):
    for _ in range(12):
        e = Entity(model='cube', scale=rng.uniform(.03, .07), color=color.hex(col), position=pos, shader=RD.MONDE,
                   rotation=(rng.uniform(0, 360), rng.uniform(0, 360), 0))
        PARTICULES.append([e, Vec3(rng.uniform(-3, 3), rng.uniform(1, 4), rng.uniform(-3, 3)), 1.2])


def pieces_volantes(j, cible):
    m = j.rig.main_d
    for k in range(5):
        e = Entity(model='sphere', scale=(.08, .02, .08), color=color.hex('#ffd166'), shader=RD.LUMINEUX,
                   position=Vec3(m[0], m[1], m[2]))
        PARTICULES.append([e, (cible - e.position) * 1.6 + Vec3(rng.uniform(-.4, .4), 2.5 + k * .3, 0), .7])


def maj_effets(dt):
    for b in list(BULLES_LIBRES):
        b[1] -= dt
        b[0].y += dt * .6
        taille_bulle(b[0], 10)
        if b[1] <= 0:
            destroy(b[0])
            BULLES_LIBRES.remove(b)
    for p in list(PARTICULES):
        p[1].y -= 14 * dt
        p[0].position += p[1] * dt
        p[2] -= dt
        if p[0].y < .04:
            p[0].y = .04
            p[1] *= .3
        if p[2] <= 0:
            destroy(p[0])
            PARTICULES.remove(p)


def lerp_angle(a, b, t):
    diff = (b - a + 180) % 360 - 180
    return a + diff * min(1, max(0, t))


def resolve(x, z, r, ignore=None):
    for _ in range(2):
        for s in SOLIDS:
            if not s[4]:
                continue
            cx = min(max(x, s[0]), s[1])
            cz = min(max(z, s[2]), s[3])
            dx, dz = x - cx, z - cz
            d2 = dx * dx + dz * dz
            if d2 < r * r:
                if d2 > 1e-10:
                    d = math.sqrt(d2)
                    x += dx / d * (r - d)
                    z += dz / d * (r - d)
                else:
                    pens = [(x - s[0] + r, -1, 0), (s[1] - x + r, 1, 0), (z - s[2] + r, 0, -1), (s[3] - z + r, 0, 1)]
                    p, sx, sz = min(pens)
                    x += sx * p
                    z += sz * p
        for (cx, cz, cr, _h) in CIRCLES:
            dx, dz = x - cx, z - cz
            rr = r + cr
            d2 = dx * dx + dz * dz
            if d2 < rr * rr:
                d = math.sqrt(d2) if d2 > 1e-10 else 1e-5
                if d2 <= 1e-10:
                    dx, dz = 1, 0
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
        for p in PERSOS:
            if p is ignore or p.etat != 'ok' or not p.solide or p.role == 'danseur' or not p.actif:
                continue
            dx, dz = x - p.x, z - p.z
            rr = r + p.radius
            d2 = dx * dx + dz * dz
            if d2 < rr * rr and d2 > 1e-10:
                d = math.sqrt(d2)
                x += dx / d * (rr - d)
                z += dz / d * (rr - d)
    return min(max(x, -70), 70), min(max(z, -34.6), 57.4)


def obstacle_haut(x, z, r):
    """hauteur de l'obstacle qui touche le cercle (x, z, r), ou None."""
    best = None
    for s in SOLIDS:
        if not s[4]:
            continue
        cx = min(max(x, s[0]), s[1])
        cz = min(max(z, s[2]), s[3])
        if (x - cx) ** 2 + (z - cz) ** 2 < (r + .12) ** 2:
            best = s[5] if best is None else max(best, s[5])
    for (cx, cz, cr, h) in CIRCLES:
        if (x - cx) ** 2 + (z - cz) ** 2 < (r + cr + .12) ** 2:
            best = h if best is None else max(best, h)
    return best


class Perso:
    def __init__(self, L, x, z, yaw=0.0, role='idle', taille=1.0, lourd=1.0):
        self.L = L
        self.corps = MONDE.ajouter(taille, lourd)
        self.taille, self.lourd = taille, lourd
        self.x, self.z, self.yaw = x, z, yaw
        self.home = (x, z, yaw)
        self.role = role
        self.vx = self.vz = 0.0
        self.y = self.vy = 0.0
        self.vit = 0.0
        self.course = 0.0
        self.phase = rng.uniform(0, 6)
        self.t = rng.uniform(0, 10)
        self.graine = rng.uniform(0, 6)
        self.etat = 'ok'
        self.ko_t = self.rel_t = 0.0
        self.geste, self.gt, self.geste_dur = None, 0.0, 0.0
        self.geste_force = None
        self.stagger = 0.0
        self.bul, self.btime = None, 0.0
        self.talk_lines = None
        self.path, self.path_i = None, 0
        self.speed = 1.3
        self.chat_cd = rng.uniform(4, 14)
        self.retour = False
        self.retour_t = 0.0
        self.retour_rang = None
        self.invuln = 0.0
        # valeurs par defaut pour tout le monde (les groupes, la file, les bagarres les modifient)
        self.tient = None           # (entite, produit) si la personne a une boisson en main
        self.groupe = None
        self.pret_briquet = False
        self.riposte_t = 0.0
        self.fige = 0.0
        self.cible_file = None
        self.poursuit = False
        self.car_cd = 0.0
        self.bouscule_cd = 0.0
        self.porte = False
        self.assis = role == 'assis'
        self.solide = True
        self.actif = True
        self.radius = .38 * taille * L.get('large', 1.0)
        self.dance_dir = rng.choice([-1, 1])
        if RIG_RAPIDE and role != 'joueur':
            self.rig = PS.SkinRig(perso_root, L, taille, ombre_root, RD.MONDE_SKIN)
        else:
            self.rig = PS.Rig(perso_root, L, taille, ombre_root)
        self.reste_mou = False
        self.par_joueur = False
        PERSOS.append(self)

    # --- paroles
    def dire(self, text, dur=3.0, col='#ffffff'):
        if self.bul:
            destroy(self.bul)
        self.bul = bulle(text, col)
        self.btime = dur
        voix.dire(self, text)
        expressions.sur_dire(self, text)

    # --- chocs
    def ko(self, duree=2.0, v=None, par_joueur=False):
        if self.lourd > 1.5:
            self.secouer(v)
            return False
        if self.etat == 'ok':
            son.jouer('chute', (self.x, .3, self.z), .9)
        if v is not None:
            self.corps.impulsion(v)
            spin = (rng.uniform(-2, 2), rng.uniform(0, 1.5), rng.uniform(-2, 2))
            self.corps.impulsion(spin, [Ph.TETE, Ph.MAING, Ph.MAIND])
        if self.etat == 'ko':
            self.ko_t = max(self.ko_t, duree * .6)
            return False
        self.etat = 'ko'
        self.ko_t = duree
        self.corps.force = 0.0
        self.porte = False
        self.assis = False
        self.par_joueur = par_joueur
        if self.role not in ('joueur', 'flic'):
            self.retour = True
        if self is G.joueur:
            G.soiree.ETAT['mode'] = None
            G.soiree.ETAT['gorgee'] = None
            JS['danse'] = False
            papiers.a_chute(self)                     # bourré ou défoncé : la carte peut glisser de la poche
            v = objets.ETAT['monte']
            if v is not None:
                objets.ETAT['monte'] = None
                v.couche = True
                v.lean = 80
                v.pitch = v.flip = v.spin = v.kick = 0.0
                v.vert = False
                v.y = objets.hauteur_sol(v.x, v.z)
                v.affiche()
                self.y = 0.0
            if JS['sitting']:
                JS['sitting'] = None
        return True

    def secouer(self, v=None):
        self.stagger = .55
        if v is not None:
            self.corps.impulsion(np.asarray(v) * .35, [Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD])

    def commencer_releve(self):
        b = self.corps
        pel = b.point(Ph.BASSIN)
        f, u = self.rig.fwd, self.rig.up
        d = u if abs(f[1]) > .65 else f
        if abs(d[0]) + abs(d[2]) > .05:
            self.yaw = math.degrees(math.atan2(d[0], d[2]))
        self.x, self.z = resolve(float(pel[0]), float(pel[2]), self.radius, self)
        self.y = self.vy = 0.0
        self.vx = self.vz = 0.0
        self.etat = 'releve'
        self.rel_t = 0.0

    # --- deplacement simple (PNJ)
    def aller_vers(self, tx, tz, speed, dt, poursuite=False):
        dx, dz = tx - self.x, tz - self.z
        d = math.hypot(dx, dz)
        if d < .25:
            self.vx = self.vz = 0.0
            self.vit = 0.0
            return True
        dx, dz = dx / d, dz / d
        if not poursuite and self is not joueur:
            pdx, pdz = joueur.x - self.x, joueur.z - self.z
            if math.hypot(pdx, pdz) < 1.2 and pdx * dx + pdz * dz > 0:
                self.vx = self.vz = 0.0
                self.vit = 0.0
                return False
        nx, nz = resolve(self.x + dx * speed * dt, self.z + dz * speed * dt, self.radius, self)
        self.vx, self.vz = (nx - self.x) / max(dt, 1e-4), (nz - self.z) / max(dt, 1e-4)
        self.x, self.z = nx, nz
        self.vit = math.hypot(self.vx, self.vz)
        self.yaw = lerp_angle(self.yaw, math.degrees(math.atan2(dx, dz)), dt * 6)
        return False

    # --- une frame
    def maj(self, dt):
        self.t += dt
        self.invuln = max(0.0, self.invuln - dt)
        self.car_cd = max(0.0, self.car_cd - dt)
        self.bouscule_cd = max(0.0, self.bouscule_cd - dt)
        b = self.corps
        if self.bul:
            self.btime -= dt
            if self.btime <= 0:
                destroy(self.bul)
                self.bul = None
        if self.etat == 'ko':
            self.ko_t -= dt
            pel = b.point(Ph.BASSIN)
            self.x, self.z = float(pel[0]), float(pel[2])
            if self.ko_t <= 0 and not self.reste_mou:
                self.commencer_releve()
            return
        maxf = 1.0
        if self is joueur:
            maxf = 1.0 - .5 * soiree.fx()['mou']
        if self.etat == 'releve':
            self.rel_t += dt
            k = min(1.0, self.rel_t / 1.0)
            b.force = maxf * k * k * (3 - 2 * k)
            if self.rel_t >= 1.0:
                self.etat = 'ok'
                self.invuln = 1.2
                if self.role not in ('joueur', 'flic') and rng.random() < .5:
                    self.dire(rng.choice(RELEVE_LINES), 2.0)
        else:
            self.stagger = max(0.0, self.stagger - dt * 1.4)
            b.force = min(maxf - self.stagger, b.force + dt * 4)
        if self.geste_dur > 0:
            self.gt += dt
            if self.gt >= self.geste_dur:
                self.geste, self.geste_dur = None, 0.0
        if self.role not in ('joueur', 'gerant', 'flic') and self.etat == 'ok':
            self.ia(dt)
        self.cibles(dt)

    def pose_courante(self):
        if self.etat == 'releve' and self.rel_t < .45:
            return 'releve'
        pa = getattr(self, 'pose_act', None)          # V14 : activités des PNJ (activites.py)
        if pa is not None and self.etat == 'ok':
            return pa
        if self is joueur and delires.ETAT['actif'] is not None:
            return delires.pose_joueur()
        if self is joueur and objets.ETAT['monte'] is not None:
            return objets.etat_pose()
        if self.role == 'rider' and getattr(self, 'velo', None) is not None and not self.retour:
            return objets.etat_pose(self.velo)
        if self is joueur and soiree.ETAT['vomi_t'] > 0:
            return 'vomi'
        if self is joueur and soiree.ETAT['pisse_t'] > 0:
            return 'pisse'
        if self is joueur and JS.get('danse'):
            return 'danse:' + JS.get('style', 'tecktonik')
        if self.assis:
            return 'assis'
        if self.y > .05 + (objets.hauteur_sol(self.x, self.z) if self is joueur else 0):
            return 'air'
        if getattr(self, 'danse_ev', None) and not self.retour and self.vit < .3:
            return 'danse:' + self.danse_ev
        if self.role == 'danseur' and not self.retour:
            if getattr(self, 'style_t', 0) <= self.t:
                self.style = rng.choice(Ph.DANSES)[0]
                self.style_t = self.t + rng.uniform(14, 30)
                if not hasattr(self, 'ivre'):
                    self.ivre = rng.choice([0.0, .15, .3, .5, .8])
            return 'danse:' + self.style
        if self is joueur and soiree.IV.etat == 5 and self.vit < .2 and JS['immobile'] > 2.5:
            return 'danse:' + JS.get('style', 'disco')
        return 'debout'

    def cibles(self, dt):
        if self is not joueur and self.etat == 'ok' and -32.0 < self.x < -18.0 and 8.0 < self.z < 17.0:
            self.y = objets.hauteur_plateforme(self.x, self.z)        # PNJ sur le carré VIP ou l'escalier
        if self.vit > .1:
            self.phase += dt * (2.3 * self.vit + 3.2)
        # hors de l'ecran : on ne recalcule pas la pose, on deplace juste l'ancienne avec le perso
        if getattr(self, 'rig_cache', False) and self is not joueur and self.etat == 'ok' \
                and getattr(self, '_cx', None) is not None and self.role != 'rider':
            dx, dz = self.x - self._cx, self.z - self._cz
            if dx or dz:
                o = self.corps.o
                MONDE.T[o:o + 15, 0] += dx
                MONDE.T[o:o + 15, 2] += dz
                self._cx, self._cz = self.x, self.z
            return
        geste = self.geste or self.geste_force
        if geste is None:
            geste = {'videur': 'bras_croises', 'dj': 'platines'}.get(self.role)
            if self.role == 'gerant' and magasin.GS['etat'] == 'caisse' and self.vit < .2:
                geste = 'comptoir'
            if self.retour or self.vit > .3:
                geste = None
            if self is joueur and magasin.tenu() is not None and self.vit < 6:
                geste = 'tient'
        etat_p = self.pose_courante()
        self._pose_vue = etat_p
        if etat_p.startswith('danse'):
            Ph.IVRE[0] = min(1.0, soiree.IV.bac / 2.6) if self is joueur else getattr(self, 'ivre', 0.0)
        gd = self.geste_dur if (geste is not None and geste == self.geste and self.geste_dur > 0) else None
        P = Ph.pose(etat_p, self.t, self.phase, self.vit, self.course, self.porte, geste, self.gt,
                    self.graine, gd)
        if getattr(self, '_parle_t', 0.0) > 0 and self.etat == 'ok':      # V14 : on hoche la tête en parlant
            P[Ph.TETE][1] += math.sin(self.t * 6.5 + self.graine) * .008
            P[Ph.TETE][2] += math.sin(self.t * 3.1 + self.graine) * .01
            P[Ph.TETE][0] += math.sin(self.t * 1.7 + self.graine) * .008
        if self is joueur and self.vit < 1.2 and self.etat == 'ok' and delires.ETAT['actif'] is None \
                and objets.ETAT['monte'] is None and not etat_p.startswith('danse') and not CFG['premiere_personne']:
            rel = math.radians(cam_state['yaw'] - self.yaw)            # il tourne la tête là où tu regardes
            rel = (rel + math.pi) % (2 * math.pi) - math.pi
            if abs(rel) < 2.2:
                P[Ph.TETE][0] += math.sin(max(-1.1, min(1.1, rel))) * .07
        if self is joueur:
            f = soiree.fx()
            bal = f['balance']
            if bal > 0:
                t = self.t
                sx = (math.sin(t * 1.3) * .7 + math.sin(t * 2.9 + 1) * .3) * .14 * bal
                sz = (math.sin(t * .9 + 2) * .6 + math.sin(t * 2.1) * .4) * .07 * bal
                for i in (Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD, Ph.COUDEG, Ph.COUDED, Ph.MAING, Ph.MAIND):
                    h = P[i][1] - .8
                    P[i][0] += sx * h
                    P[i][2] += sz * h
                P[Ph.TETE][0] += math.sin(t * 2.4) * .05 * bal
                P[Ph.MAING][0] -= .08 * bal
                P[Ph.MAIND][0] += .08 * bal
                for i in (Ph.GENOUG, Ph.GENOUD):
                    P[i][2] += .04 * bal
        elif self.etat == 'ok':
            # les gens tournent la tete vers toi quand tu passes pres d'eux (ou quand tu leur parles)
            dxj, dzj = joueur.x - self.x, joueur.z - self.z
            dj = dxj * dxj + dzj * dzj
            if dj < 20.0 and not etat_p.startswith('danse'):
                rel = math.atan2(dxj, dzj) - math.radians(self.yaw)
                rel = (rel + math.pi) % (2 * math.pi) - math.pi
                if abs(rel) < 2.0:
                    k = (1.0 - dj / 20.0) * (1.0 if abs(rel) < 1.2 else (2.0 - abs(rel)) / .8)
                    P[Ph.TETE][0] += math.sin(max(-1.2, min(1.2, rel))) * .075 * k
                    P[Ph.TETE][2] -= .015 * k
        L = P * self.taille
        if self is joueur and delires.ETAT['rot'] is not None:
            L = delires.transformer(L)
        o = self.corps.o
        v = objets.ETAT['monte'] if self is joueur else (getattr(self, 'velo', None) if self.role == 'rider' else None)
        if v is not None and not v.couche and self.etat == 'ok':
            MONDE.T[o:o + 15] = objets.pose_cycliste(L, v)
            return
        a = math.radians(self.yaw)
        c, s = math.cos(a), math.sin(a)
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        MONDE.T[o:o + 15] = L @ R.T + np.array([self.x + self.vx * .05, self.y, self.z + self.vz * .05])
        self._cx, self._cz = self.x, self.z

    # --- comportement des PNJ
    def ia(self, dt):
        r = self.role
        if r == 'rider' or combat.en_bagarre(self) or self is cannabis.DEM['p']:
            return
        if r == 'scene':
            if getattr(self, 'fige', 0) > 0:
                self.fige -= dt
                self.vit = 0.0
                return
            activites.ia(self, dt)
            return
        if getattr(self, 'fige', 0) > 0 and r != 'groupe':
            self.fige -= dt
            self.vit = 0.0
            return
        if r in ('file', 'idle') and self.vit < .2 and not self.retour:
            gens.geste_attente(self, dt)
        if r == 'groupe' and not self.retour:
            gens.ia_groupe(self, dt)
            return
        if r == 'file' and not self.retour and getattr(self, 'cible_file', None):
            tx, tz = self.cible_file
            if math.hypot(tx - self.x, tz - self.z) > .25:
                self.aller_vers(tx, tz, 1.3, dt)
                return
        if self.retour:
            hx, hz, hyaw = self.home
            self.retour_t += dt
            if r == 'passant' and self.path:
                hx, hz = self.path[self.path_i]
            arrived = self.aller_vers(hx, hz, 1.6, dt)
            if r == 'assis' and math.hypot(hx - self.x, hz - self.z) < 1.1:
                self.x, self.z = hx, hz
                arrived = True
            if arrived or self.retour_t > 14:
                if self.retour_t > 14 and not arrived:
                    self.x, self.z = hx, hz
                    self.corps.placer((hx, 0, hz), hyaw)
                self.retour = False
                self.retour_t = 0.0
                self.vit = 0.0
                if r == 'assis':
                    self.assis = True
                    self.yaw = hyaw
            return
        if r == 'passant' and self.path:
            tx, tz = self.path[self.path_i]
            if self.aller_vers(tx, tz, self.speed, dt):
                self.path_i = (self.path_i + 1) % len(self.path)
        elif r == 'danseur':
            self.yaw += dt * 40 * self.dance_dir
            self.vit = 0.0
        else:
            self.vit = 0.0
            self.vx = self.vz = 0.0
            hyaw = self.home[2]
            if r in ('file', 'videur', 'dj', 'barman', 'assis'):
                self.yaw = lerp_angle(self.yaw, hyaw, dt * 3)
            if r == 'file':
                self.chat_cd -= dt
                if self.chat_cd <= 0:
                    self.chat_cd = rng.uniform(8, 20)
                    if math.hypot(self.x - joueur.x, self.z - joueur.z) < 16 and not self.bul:
                        self.dire(rng.choice(QUEUE_LINES), 3.5)
                        self.geste, self.gt, self.geste_dur = 'parle', 0.0, 2.5
            elif r == 'barman' and rng.random() < dt * .1:
                self.geste, self.gt, self.geste_dur = 'parle', 0.0, 2.0

    def sursaut(self):
        if self.etat != 'ok':
            return
        if self.y <= 0 and not self.assis:
            self.corps.impulsion((0, 4.0, 0))
        self.geste, self.gt, self.geste_dur = 'sursaut', 0.0, .9
        self.dire(rng.choice(STARTLE_LINES), 2.2, '#ffd34d')


def look(**kw):
    return PS.look(rng, **kw)


import magasin
import soiree
import police
import vie
import gens
import dialogues
import combat
import objets
import boite
import competences
import substances
import voix
import son
import expressions
import roulage
import papiers
import telephone
import cannabis
import trace_coke
import cle_coke
import briquet
import livraison
import demarche
import delires
import activites
import vue_fp
import apparence
import appart
import club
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
places = [(-26.0 + ix * 2.6 + rng.uniform(-.4, .4), 19.5 + iz * 3.3 + rng.uniform(-.4, .4))
          for ix in range(4) for iz in range(4)]
rng.shuffle(places)
for k in range(8):
    ind = gens.generer(gens.rng, rng.choice(['influenceur', 'teufeur', 'etudiant', 'cadre', 'hipster', 'vieux_beau']))
    d_ = Perso(ind['L'], places[k][0], places[k][1], rng.uniform(0, 360), role='danseur', taille=ind['taille'])
    d_.ind = ind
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
gens.creer_groupes()
gens.creer_riders()
livraison.init(G)
activites.init(G)
activites.creer(Perso)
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


def car_nodes(col):
    if col not in _CAR_CACHE:
        mb, lum = D.voiture_mesh(col)
        _CAR_CACHE[col] = (mb.node('voiture'), lum.node('phares'))
    return _CAR_CACHE[col]


def build_car(parent, col):
    body, lights = car_nodes(col)
    b = body.copy_to(parent)
    b.set_shader(RD.MONDE._shader)
    l = lights.copy_to(parent)
    l.set_shader(RD.LUMINEUX._shader)


class Car(Entity):
    def __init__(self, lane, x):
        super().__init__(shader=RD.MONDE)
        self.dir = 1 if lane == 0 else -1
        self.lane_z = 45.2 if lane == 0 else 50.8
        build_car(self, random.choice(CAR_COLS))
        o = PS.ombre(self)
        o.set_scale(2.0, 1, 4.2)
        o.set_pos(0, .03, 0)
        cone = F.MB()
        cone.disc((0, 0, 0), 1.0, '#fff2c8', 20)
        for c_ in cone.C:
            c_[:, 3] = .07
        cn = cone.node('pinceau')
        cn.reparent_to(self)
        cn.set_scale(1.6, 1, 5.5)
        cn.set_pos(0, .05, 6.8)
        cn.set_transparency(TransparencyAttrib.M_alpha)
        cn.set_depth_write(False)
        cn.set_shader(RD.LUMINEUX._shader)
        self.max_speed = random.uniform(11, 18)
        self.speed = self.max_speed
        self.cx = x
        self.rotation_y = 90 if self.dir == 1 else -90
        self.position = (self.cx, 0, self.lane_z)
        self.honk_cd = 0
        self.bul = None
        self.btime = 0
        self.cambox = [x - 2.15, 0, self.lane_z - 1.0, x + 2.15, 1.55, self.lane_z + 1.0, None]
        CAM_BOXES.append(self.cambox)

    def respawn(self):
        self.max_speed = random.uniform(11, 19)
        self.speed = self.max_speed
        start = -90 * self.dir - random.uniform(0, 30) * self.dir
        for c in CARS:
            if c is not self and c.dir == self.dir and abs(c.cx - start) < 9:
                start -= 12 * self.dir
        self.cx = start

    def maj(self, dt):
        ahead, best = None, 1e9
        for c in CARS:
            if c is self or c.dir != self.dir:
                continue
            gap = (c.cx - self.cx) * self.dir
            if 0 < gap < best:
                best, ahead = gap, c
        lv = livraison.ETAT                     # V14 : le livreur en mob' roule sur la voie : on le suit
        if self.dir == 1 and lv['v'] is not None and lv['etape'] in ('arrive', 'attend', 'remise', 'repart') \
                and abs(lv['v'].z - self.lane_z) < 1.3:
            gap = lv['v'].x - self.cx
            if 0 < gap < best:
                best, ahead = gap, SimpleNamespace(cx=lv['v'].x, speed=lv['v'].speed)
        target = self.max_speed
        if ahead and best < 16:
            # on garde une vraie distance : arret complet a ~6,3 m (centre a centre)
            target = min(target, max(0.0, (best - 6.3) * 1.3) + ahead.speed * .5 * (best > 7))
        if ahead and best < 5.2:
            self.cx = ahead.cx - self.dir * 5.2
        # feu rouge : on s'arrete avant le passage pieton
        if vie.feu_voitures():
            avant = self.cx + self.dir * 2.2
            gap = (STOP[self.dir] - avant) * self.dir
            if -0.3 < gap < 28 and not (vie.FEU['phase'] == 'orange' and gap < 4):
                target = min(target, max(0.0, (gap - .3) * 1.1))
        if police.P['actif'] and police.P['car'].enabled and self.dir == 1:
            gap = (police.P['x'] - 2.6 - (self.cx + 2.2))
            if 0 < gap < 14:
                target = min(target, max(0.0, gap - 1.5))
        self.speed = lerp(self.speed, target, min(1, dt * (3 if target < self.speed else 1.5)))
        self.cx += self.dir * self.speed * dt
        if self.cx * self.dir > 90:
            self.respawn()
        self.position = (self.cx, 0, self.lane_z)
        self.cambox[0], self.cambox[3] = self.cx - 2.15, self.cx + 2.15
        self.honk_cd -= dt
        if joueur.etat == 'ok' and abs(joueur.z - self.lane_z) < 2.2:
            dx = (joueur.x - self.cx) * self.dir
            if 3 < dx < 20 and self.honk_cd <= 0 and self.speed > 3:
                self.honk_cd = 3
                self.klaxon()
        if self.bul:
            self.btime -= dt
            self.bul.position = self.world_position + Vec3(0, 2.6, 0)
            taille_bulle(self.bul, 12)
            if self.btime <= 0:
                destroy(self.bul)
                self.bul = None

    def klaxon(self):
        son.jouer('klaxon_voiture', (self.cx, 1.0, self.lane_z), 1.0, ref=8.0, maxd=60.0)
        if self.bul:
            destroy(self.bul)
        self.bul = bulle('TUUUT !', '#ffd166', 16)
        self.btime = 1.2


CARS = []
for i in range(5):
    CARS.append(Car(0, -80 + i * 34 + random.uniform(0, 8)))
for i in range(5):
    CARS.append(Car(1, 80 - i * 34 - random.uniform(0, 8)))
CAR_LIGHT_SLOTS = list(range(D.DATA['static_lights'], RD.MAX_L))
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


def ray_box(o, d, b):
    tmin, tmax = -1e9, 1e9
    for i in range(3):
        lo, hi = b[i], b[i + 3]
        oi, di = o[i], d[i]
        if abs(di) < 1e-9:
            if oi < lo or oi > hi:
                return None
        else:
            t1, t2 = (lo - oi) / di, (hi - oi) / di
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return None
    if tmax < 0 or tmin < 0:
        return None
    return tmin


def secousse(k):
    if CFG['tremblements']:
        game['shake'] = max(game['shake'], k)


def _degagement_cam(o, back, d, marge=.32):
    """recule la caméra vers le perso tant que le plan proche de l'objectif frôle un mur (vue en biais) :
    sinon on voit à travers les bâtiments."""
    if d <= .45:
        return d
    e = marge + .05
    ex = (o.x, o.x + back.x * d)
    ey = (o.y, o.y + back.y * d)
    ez = (o.z, o.z + back.z * d)
    bx0, bx1 = min(ex) - e, max(ex) + e
    by0, by1 = min(ey) - e, max(ey) + e
    bz0, bz1 = min(ez) - e, max(ez) + e
    proches = []
    for b in CAM_BOXES:
        if b[6] == 'club' and JS['in_club'] or b[6] == 'pak' and JS['in_pak']:
            continue
        if b[3] < bx0 or b[0] > bx1 or b[4] < by0 or b[1] > by1 or b[5] < bz0 or b[2] > bz1:
            continue
        proches.append(b)
    if not proches:
        return d
    while d > .45:
        px, py, pz = o.x + back.x * d, o.y + back.y * d, o.z + back.z * d
        ok = True
        for b in proches:
            dx = max(b[0] - px, 0.0, px - b[3])
            dy = max(b[1] - py, 0.0, py - b[4])
            dz = max(b[2] - pz, 0.0, pz - b[5])
            if dx * dx + dy * dy + dz * dz < marge * marge:
                ok = False
                break
        if ok:
            return d
        d -= .12
    return .45


def _rayon_cam(o, back, dist):
    hit = dist
    for b in CAM_BOXES:
        if b[6] == 'club' and JS['in_club']:
            continue
        if b[6] == 'pak' and JS['in_pak']:
            continue
        t = ray_box(o, back, b)
        if t is not None and t < hit:
            hit = t
    return hit


VUE = dict(tete_cachee=False)


def camera_fp(dt):
    """vue a la premiere personne : la camera est dans la tete du perso (la tete est cachee)."""
    cs = cam_state
    if not VUE['tete_cachee']:
        VUE['tete_cachee'] = True
        joueur.rig.tete.hide()
        camera.clip_plane_near = .05
    cs['pitch'] = min(max(cs['pitch'], -70), 75)
    pt = MONDE.X[joueur.corps.o + Ph.TETE]
    a = math.radians(cs['yaw'])
    tgt = Vec3(float(pt[0]) + math.sin(a) * .1, float(pt[1]) + .06, float(pt[2]) + math.cos(a) * .1)
    cam_pivot.position = lerp(cam_pivot.position, tgt, min(1, dt * 22))
    roll, dfov, dyaw = soiree.camera_ivre(game['t'])
    cam_pivot.rotation = (cs['pitch'], cs['yaw'] + dyaw, 0)
    sh = game['shake']
    camera.position = (random.uniform(-1, 1) * sh * .08, random.uniform(-1, 1) * sh * .08, 0) if sh > 0 else (0, 0, 0)
    game['shake'] = max(0.0, sh - dt * 2.5)
    camera.rotation_z = roll * 1.2
    camera.fov = CFG['fov'] + dfov
    # le corps regarde la ou on regarde
    if joueur.etat == 'ok' and not JS['sitting'] and objets.ETAT['monte'] is None and not JS['danse']:
        joueur.yaw = lerp_angle(joueur.yaw, cs['yaw'], min(1, dt * 14))
    RD.set_cam(camera.world_position)


def basculer_vue():
    CFG['premiere_personne'] = not CFG.get('premiere_personne', False)
    RG.sauver(CFG)
    UI.notif('Vue à la première personne' if CFG['premiere_personne'] else 'Vue à la troisième personne',
             color.hex('#7fd0ff'), 2)


_CACHES = {}


def cacher_pres_camera():
    """tout ce qui passe a moins d'une petite distance de la camera disparait (sinon il traverse l'ecran)."""
    cp = camera.world_position
    cx, cy, cz = cp[0], cp[1], cp[2]

    def regle(cle, np_, x, y, z, r):
        d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
        cache = d < r
        if _CACHES.get(cle, False) != cache:
            _CACHES[cle] = cache
            if cache:
                np_.hide()
            else:
                np_.show()
    for o in objets.OBJS:
        regle(id(o), o.root, o.x, o.y + o.h * .5, o.z, o.r + o.h * .5 + .45)
    for v in objets.VELOS:
        if v is objets.ETAT['monte']:
            continue
        regle(id(v), v.root, v.x, v.y + .4, v.z, 1.1)
    for p in PERSOS:
        if p is joueur or not p.actif:
            continue
        np_ = getattr(p.rig, 'np', None)
        if np_ is not None and p.rig.visible:
            regle(id(p), np_, p.x, p.y + .8 * p.taille, p.z, .95 * p.taille)


CAM_TEST = [None]          # (position, point vise) : camera libre des tests automatiques


def maj_camera(dt):
    cs = cam_state
    if CAM_TEST[0] is not None:
        pos, vise = CAM_TEST[0][:2]
        if len(CAM_TEST[0]) > 2:
            camera.fov = CAM_TEST[0][2]
        cam_pivot.position = Vec3(*pos)
        dx, dy, dz = vise[0] - pos[0], vise[1] - pos[1], vise[2] - pos[2]
        cam_pivot.rotation = (math.degrees(math.atan2(-dy, math.hypot(dx, dz))), math.degrees(math.atan2(dx, dz)), 0)
        camera.position = (0, 0, 0)
        camera.rotation = (0, 0, 0)
        return
    if appart.actif():
        appart.camera_appart(dt)
        return
    if roulage.actif():
        roulage.camera_roulage(dt)
        return
    if trace_coke.actif():
        trace_coke.camera_trace(dt)
        return
    if cle_coke.actif():
        cle_coke.camera_cle(dt)
        return
    if delires.camera(dt):
        return
    if not game['started']:
        cs['orbit'] += dt * 6
        cam_pivot.position = lerp(cam_pivot.position, Vec3(1.0, 3.0, 2.0), min(1, dt * 2))
        cam_pivot.rotation = (16, cs['orbit'] + 160, 0)
        camera.z = lerp(camera.z, -34, min(1, dt * 2))
        camera.x = camera.y = 0
        camera.rotation_z = 0
        RD.set_cam(camera.world_position)
        return
    if mouse.locked and not UI.ouvert:
        mv = mouse.velocity
        sens = CFG['sensibilite']
        inv = -1 if CFG['inverser_y'] else 1
        cs['yaw'] += mv[0] * 200 * sens
        cs['pitch'] -= mv[1] * 150 * sens * inv
        moved = abs(mv[0]) + abs(mv[1])
        if moved > 1e-4:
            cs['idle'] = 0.0
            JS['cam_moved'] += moved * 200
    cs['idle'] += dt
    if CFG.get('premiere_personne'):
        camera_fp(dt)
        return
    if VUE['tete_cachee']:
        VUE['tete_cachee'] = False
        joueur.rig.tete.show()
        camera.clip_plane_near = .2
    if CFG['camera_auto'] and cs['idle'] > 1.4 and joueur.vit > 1.5 and joueur.etat == 'ok' and not JS['sitting']:
        cs['yaw'] = lerp_angle(cs['yaw'], joueur.yaw, dt * .9)
    # on peut lever / baisser la camera partout (meme dans la boite)
    cs['pitch'] = min(max(cs['pitch'], -35), 80)
    indoor = JS['in_club'] or JS['in_pak']
    target_dist = min(cs['dist'], 9.0 if indoor else 18.0)
    # camera « par-dessus l'epaule » pendant une action avec les mains : on voit bien ce que fait le perso
    act = joueur.etat == 'ok' and joueur.geste in ('boire', 'culsec', 'fume', 'payer', 'attrape', 'telephone', 'lance')
    cs['epaule'] = cs.get('epaule', 0.0) + ((1.0 if act else 0.0) - cs.get('epaule', 0.0)) * min(1, dt * 3.5)
    target_dist *= 1 - .3 * cs['epaule']
    if joueur.etat == 'ko':
        pel = joueur.corps.point(Ph.BASSIN)
        tgt = Vec3(float(pel[0]), float(pel[1]) + .6, float(pel[2]))
    else:
        tgt = Vec3(joueur.x, 1.15 + joueur.y * .5, joueur.z)
    if cs['epaule'] > .01:
        tgt = tgt + cam_pivot.right * (.62 * cs['epaule']) + Vec3(0, .15 * cs['epaule'], 0)
    cam_pivot.position = lerp(cam_pivot.position, tgt, min(1, dt * 10))
    roll, dfov, dyaw = soiree.camera_ivre(game['t'])
    cam_pivot.rotation = (cs['pitch'], cs['yaw'] + dyaw, 0)
    o = cam_pivot.world_position
    back = -cam_pivot.forward
    right = cam_pivot.right
    up = cam_pivot.up
    hit = target_dist
    for off in (Vec3(0, 0, 0), right * .35, right * -.35, up * .3):
        hit = min(hit, _rayon_cam(o + off, back, target_dist))
    if back.y < -1e-4:
        hit = min(hit, (o.y - .35) / -back.y)
    if indoor and back.y > 1e-4:
        ceil = D.plafond_club(joueur.x, joueur.z) if JS['in_club'] else 5.0
        hit = min(hit, max(.5, (ceil - .45 - o.y) / back.y))
    want = -_degagement_cam(o, back, max(.45, hit - .4))
    camera.z = lerp(camera.z, want, min(1, dt * 10)) if want < camera.z else want
    sh = game['shake']
    if sh > 0:
        camera.x = random.uniform(-1, 1) * sh * .25
        camera.y = random.uniform(-1, 1) * sh * .25
        game['shake'] = max(0.0, sh - dt * 2.5)
    else:
        camera.x = camera.y = 0
    camera.rotation_z = roll
    camera.fov = CFG['fov'] + dfov
    RD.set_cam(camera.world_position)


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


def on_change(key):
    if key == 'plein_ecran':
        window.fullscreen = CFG['plein_ecran']
    elif key == 'distance_camera':
        cam_state['dist'] = float(CFG['distance_camera'])
    elif key == 'limite_fps':
        appliquer_limite_fps()
    elif key == 'style_bd':
        render.set_shader_input('trame', .28 if CFG.get('style_bd', True) else 0.0)
    UI.maj_aide()
    UI.appliquer_echelle()


def jouer():
    if not game['started'] and appart.ETAT['premiere'] and not TEST_MODE:
        appart.ETAT['premiere'] = False         # la soiree commence dans ta chambre
        appart.entrer()
        return
    UI.hud(True)
    game['t_start'] = game['t']
    game['started'] = True
    game['paused'] = False
    mouse.locked = True
    UI.set_prompt('')


def quitter():
    application.quit()


def recommencer():
    """après la mort : on relance le jeu pour une nouvelle soirée."""
    import subprocess
    args = [sys.executable, os.path.join(ICI, 'nuit_en_ville.py')] + [a for a in sys.argv[1:] if not a.startswith('--test')]
    try:
        subprocess.Popen(args, cwd=ICI)
    except Exception as e:
        print('Impossible de relancer le jeu :', e)
    application.quit()


def au_depart():
    j = joueur
    if JS['sitting']:
        stand_up()
    j.etat = 'ok'
    j.reste_mou = False
    j.corps.force = 1.0
    j.x, j.z, j.yaw = SPAWN[0], SPAWN[1], 0
    j.vx = j.vz = 0.0
    j.corps.placer((j.x, 0, j.z), 0)
    cam_state['yaw'] = 0
    cam_pivot.position = Vec3(j.x, 1.15, j.z)


def teleporter_joueur(x, z):
    j = joueur
    j.x, j.z = x, z
    j.vx = j.vz = 0.0
    j.y = 0.0
    if j.etat == 'ok':
        j.corps.placer((x, 0, z), j.yaw)


def mouse_reprendre():
    if game['started'] and not game['paused'] and not TEST_MODE:
        mouse.locked = True


UI = Interface(CFG, on_change, jouer, quitter, au_depart, IVM.ETATS)
UI.set_taches(TASKS, 'Bonus : faire tomber %d personnes (0/%d)' % (BONUS_N, BONUS_N))
UI.maj_aide()
papiers.init(G)
telephone.init(G)
cannabis.init(G)
magasin.init(G)
soiree.init(G)
police.init(G)
vie.init(G)
gens.init(G)
dialogues.init(G)
combat.init(G)
objets.init(G)
boite.init(G)
competences.init(G)
substances.init(G)
voix.init(G, ICI)
son.init(G)
expressions.init(G)
roulage.init(G)
trace_coke.init(G)
cle_coke.init(G)
briquet.init(G)
vue_fp.init(G)
apparence.init(G)
appart.init(G)
club.init(G)
scenarios.init(G)
club.creer_bouteilles()


def changer_look_joueur(L):
    """refait le perso du joueur avec une nouvelle tenue (en sortant de l'appart)."""
    j = joueur
    old = j.rig
    tenu_ = old.prop
    for n in [old.torse, old.tete, old.ombre] + [l[0] for l in old.limbs]:
        n.remove_node()
    j.L = L
    j.rig = PS.Rig(perso_root, L, j.taille, ombre_root)
    if tenu_ is not None:
        j.rig.tenir(tenu_, old.prop_dy)
    if vue_fp.ETAT.get('init'):
        destroy(vue_fp.ETAT['root'])
        vue_fp.ETAT.update(init=False, actif=False, objet=None)
    magasin._equiper()


def resume_pause():
    e = soiree.IV.etat
    n, nom, desc, col = IVM.ETATS[e]
    return (nom, col, '%.2f g/L  ·  %s' % (soiree.IV.bac, magasin.BO_euros(magasin.ETAT['argent'])),
            combat.titre_madness(), 'Madness %d  ·  %d PV' % (combat.MAD['score'], combat.PV['pv']))


UI.resume = resume_pause


def ouvrir_competences():
    if not game['started'] or UI.ouvert:
        return
    game['paused'] = True
    mouse.locked = False
    UI.competences()


def complete(key):
    if DONE[key]:
        return
    DONE[key] = True
    UI.cocher(key)
    UI.notif('Tâche accomplie : ' + dict(TASKS)[key])
    if all(DONE.values()):
        JS['all_done'] = True
        UI.gros('NIVEAU 1 TERMINÉ !', 'Bravo ! Tu peux continuer à te balader.', color.hex('#7dffb0'), 6)


def compter_ko(p):
    if p is joueur or p.role == 'flic':
        return
    JS['ko_count'] += 1
    n = min(JS['ko_count'], BONUS_N)
    if JS['ko_count'] >= BONUS_N and not JS['bonus_done']:
        JS['bonus_done'] = True
        UI.notif('Bonus accompli : quel chaos !', color.hex('#ffd166'))
    UI.bonus('Bonus : faire tomber %d personnes (%d/%d)' % (BONUS_N, n, BONUS_N), JS['bonus_done'])


# ---------------------------------------------------------------------------
#  TOUCHES
# ---------------------------------------------------------------------------
def tient(action):
    for k in CFG['touches'][action]:
        if k and held_keys[k]:
            return True
    return False


def est(action, key):
    k = key[:-5] if key.endswith(' down') and not key.startswith('scroll') else key
    return k in CFG['touches'][action] and k != ''


def relache(action, key):
    if key in ('scroll up',) or not key.endswith(' up'):
        return False
    k = key[:-3]
    return k in CFG['touches'][action] and k != ''


def nt(action):
    return RG.nom_touche(CFG['touches'][action][0])


# ---------------------------------------------------------------------------
#  INTERACTIONS
# ---------------------------------------------------------------------------
def dist_j(p):
    return math.hypot(joueur.x - p.x, joueur.z - p.z)


def nearest_interaction():
    j = joueur
    if roulage.actif() or trace_coke.actif() or cle_coke.actif() or delires.actif():
        return None
    if j.etat != 'ok' or JS['arrete'] or soiree.ETAT['vomi_t'] > 0:
        return None
    if JS['sitting']:
        return ('Se lever', stand_up)
    if objets.ETAT['monte'] is not None:
        return ('Descendre', objets.descendre)
    cands = list(magasin.interactions(j)) + objets.interactions(j) + boite.interactions(j)
    cands += club.interactions(j)
    cands += papiers.interactions(j)
    cands += livraison.interactions(j)
    cands += activites.interactions(j)
    if appart.pres_de_la_porte(j):
        if papiers.ETAT['cles']:
            cands.append((.3, 'Rentrer chez toi', lambda: appart.entrer(retour=True)))
        else:
            cands.append((.3, 'Rentrer chez toi (tu n\'as plus tes clés)', lambda: papiers.pas_de_cles('rentrer')))
    cands += gens.interactions_enceintes(j)
    t = magasin.tenu()
    m, dm = gens.megot_proche(j)
    if m is not None:
        cands.append((dm, 'Ramasser le mégot (pas encore fini)', m.ramasser))
    d = dist_j(bouncer)
    if d < 2.8 and bouncer.etat == 'ok':
        cands.append((d - .8, 'Parler au videur', dialogues.parler_videur))
    for b in BANCS:
        d = math.hypot(b.x - j.x, b.z - j.z)
        if d < 1.7:
            cands.append((d, "S'asseoir", lambda b=b: sit(b)))
    for p in NPCS:
        if p is bouncer or p is gerant or p.etat != 'ok' or not p.actif or combat.en_bagarre(p):
            continue
        d = dist_j(p)
        if d < 2.1:
            if getattr(p, 'ind', None) is not None and p.role != 'danseur' or (p.role == 'danseur' and JS['in_club']):
                if getattr(p, 'dealer', False):
                    cands.append((d + .3, 'Parler au type louche (Jordan)', lambda p=p: substances.parler_dealer(p)))
                elif getattr(p, 'ind', None) is not None:
                    cands.append((d + .3, 'Parler à ' + p.ind['prenom'], lambda p=p: dialogues.parler(p)))
            elif p is old:
                cands.append((d + .3, 'Parler à Papi Lucien', dialogues.parler_vieux))
            elif p is barman:
                cands.append((d + .3, 'Parler au barman', dialogues.parler_serveur))
            elif p.talk_lines:
                cands.append((d + .3, 'Parler', lambda p=p: parler(p)))
    if cands:
        c = min(cands, key=lambda c: c[0])
        return (c[1], c[2])
    if t:
        return ('Poser ' + t.nom_affiche(), magasin.poser)
    return None


def parler(p):
    r = soiree.reaction_pnj(p)
    p.dire(r if r else rng.choice(p.talk_lines), 3.5)
    p.geste, p.gt, p.geste_dur = 'parle', 0.0, 2.5


def sit(b):
    JS['sitting'] = b
    j = joueur
    j.vx = j.vz = 0
    j.x, j.z = b.x + b.fwd[0] * .05, b.z + b.fwd[2] * .05
    j.yaw = b.rot
    j.assis = True
    if b.in_park:
        complete('banc')


def stand_up():
    b = JS['sitting']
    if not b:
        return
    JS['sitting'] = None
    joueur.assis = False
    joueur.x, joueur.z = b.x + b.fwd[0] * .9, b.z + b.fwd[2] * .9


def talk_bouncer():
    if JS['allowed']:
        bouncer.dire('Vas-y, entre. Amuse-toi bien.', 3)
        return
    t = magasin.tenu()
    if t and t.p and t.p.key == 'cafe':
        t.detruire()
        magasin._equiper()
        bouncer.dire("Un café ! T'es un bon, toi. Vas-y, entre.", 4, '#7dffb0')
        JS['allowed'] = True
        club_door[4] = False
        maj_boites()
        bouncer.home = (-10.4, 29.8, 180)
        bouncer.retour = True
        boite.sortir_file()
        dialogues.fermer()
        combat.madness(30, 'Soudoyer le videur avec un café')
        UI.notif('Le videur te laisse passer !', color.hex('#ffb3a0'))
    elif soiree.IV.etat >= 6:
        bouncer.dire("Toi, t'es beaucoup trop bourré pour rentrer. Même avec un café.", 3.5)
    elif t:
        bouncer.dire("C'est quoi ça ? Moi je veux un CAFÉ.", 3.5)
    else:
        bouncer.dire("Pas ce soir. Ramène-moi un café du Pakpak, on en reparle.", 4.5)


def crier():
    if JS['shout_cd'] > 0 or joueur.etat != 'ok':
        return
    JS['shout_cd'] = .8
    e = soiree.IV.etat
    joueur.dire('HÉ !' if e < 4 else rng.choice(['HÉÉÉÉ !!', 'WOUHOUUU !', 'JE VOUS AIIIME !', 'YOUHOU !',
                                                 'LA NUIT EST À NOUUUS !', 'JE SUIS LE ROI DU TROTTOIIIR !',
                                                 'ON VA TOUS AU VELOURS !']), 1.4, '#ffd34d')
    combat.madness(3 if e < 4 else 8, 'Crier dans la rue')
    joueur.geste, joueur.gt, joueur.geste_dur = 'sursaut', 0.0, .4
    scared_queue = False
    for p in NPCS:
        if dist_j(p) < 7 and p.actif:
            p.sursaut()
            if p in QUEUE:
                scared_queue = True
    if scared_queue:
        complete('crier')
    if magasin.ETAT['dans_pak']:
        magasin.attention(3.0, "Oh ! On crie pas dans mon magasin !")


def lancer_objet():
    j = joueur
    if j.etat != 'ok' or JS['sitting'] or JS['arrete']:
        return
    if magasin.tenu() is None:
        UI.notif("Tu ne tiens rien à lancer.", color.hex('#c8bfae'), 1.6)
        return
    j.yaw = cam_state['yaw']
    son.jouer('whoosh', (j.x, 1.4, j.z), .5, rate=1.2)
    magasin.lancer()


def pousser():
    j = joueur
    if j.etat != 'ok' or JS['sitting'] or JS['arrete']:
        return
    j.yaw = lerp_angle(j.yaw, cam_state['yaw'], .7)
    JS['pushed'] = True
    j.geste, j.gt, j.geste_dur = 'pousse', 0.0, .35
    a = math.radians(j.yaw)
    fx, fz = math.sin(a), math.cos(a)
    if math.hypot(j.x - D.DATA['pyramide'][0], j.z - D.DATA['pyramide'][2]) < 1.6:
        magasin.pyramide_tombe(fx * 4, fz * 4)
    best, bs = None, -1
    for p in NPCS:
        if p.etat != 'ok' or not p.actif:
            continue
        dx, dz = p.x - j.x, p.z - j.z
        d = math.hypot(dx, dz)
        if 1e-3 < d < 2.1:
            al = (dx * fx + dz * fz) / d
            if al > .35:
                score = al - d * .3
                if score > bs:
                    best, bs = p, score
    j.invuln = .6
    if not best:
        objets.coup_de_pied(j, fx, fz)
        return
    j.yaw = math.degrees(math.atan2(best.x - j.x, best.z - j.z))
    a = math.radians(j.yaw)
    fx, fz = math.sin(a), math.cos(a)
    if best.lourd > 1.5:
        best.secouer((fx * 3, 0, fz * 3))
        best.dire(rng.choice(["Tu fais quoi là ?", "Non.", "Essaie encore pour voir."]), 2.5)
        j.ko(2.0, (-fx * 9, 5, -fz * 9))
        secousse(1.0)
        combat.madness(80, 'Pousser le videur')
        dialogues.ETAT['videur']['humeur'] -= 2
        return
    if best.ko(2.3, (fx * 8.5, 3.6, fz * 8.5), par_joueur=True):
        best.dire(rng.choice(AIE_LINES), 1.8, '#ff9a9a')
        compter_ko(best)
        combat.madness(15, 'Pousser quelqu\'un')
        if getattr(best, 'ind', None):
            best.ind['relation'] -= 1
            if best.ind['agr'] > .6 and rng.random() < .5:
                combat.bagarre(best)
        secousse(.35)
        if best is gerant:
            magasin.GS['susp'] = 1.0
        if best.role == 'flic':
            best.dire("Outrage à agent !", 2, '#a0d8ff')


def renverse_joueur():
    combat.degats(50, None, '* BOUM *', cause='Renversé par une voiture')
    JS['deaths'] += 1
    JS['road_north'] = False
    UI.notif('BOUM ! Regarde avant de traverser...', color.hex('#ff6b6b'), 2.4)
    UI.morts.text = 'Renversé %d fois' % JS['deaths']
    secousse(1.4)
    t = magasin.tenu()
    if t:
        magasin.retirer(t)
        m = joueur.rig.main_d
        t.ent.scale = 1
        t.lancer(Vec3(m[0], m[1], m[2]), Vec3(random.uniform(-4, 4), 7, random.uniform(-4, 4)))


# ---------------------------------------------------------------------------
#  OBJECTIF SUIVANT (fleche)
# ---------------------------------------------------------------------------
def objectif():
    j = joueur
    if police.P['actif']:
        return ('Fuis la police !', j.x - (police.FLICS[0].x - j.x), j.z - (police.FLICS[0].z - j.z))
    lv = livraison.objectif()
    if lv is not None:
        return lv
    cands = []
    t = magasin.tenu()
    if not DONE['pakpak']:
        cands.append(('Pakpak', 13.0, 25.5))
    if not DONE['achat']:
        if magasin.du() > 0 and magasin.ETAT['dans_pak']:
            cands.append(('Payer au comptoir', 17.0, 28.0))
        else:
            cands.append(('Boissons du Pakpak', 28.0, 28.2))
    if not DONE['vol']:
        if magasin.du() > 0 and magasin.ETAT['dans_pak']:
            cands.append(('Sortir sans te faire voir', 12.0, 25.5))
        else:
            cands.append(('Un truc à piquer', 24.0, 22.0))
    if not DONE['banc']:
        cands.append(('Banc du parc', 23.0, -12.6))
    if not DONE['crier']:
        cands.append(("File d'attente", -10.5, 14.0))
    if not DONE['route']:
        cands.append(('Passage piéton' if not JS['road_north'] else 'Reviens !', 1.0,
                      56.0 if not JS['road_north'] else 39.5))
    if not DONE['figure']:
        cands.append(('Skatepark (par la ruelle)', -19.0 if j.x > -26 else -45.0, 3.5 if j.x > -26 else 0.0))
    if not DONE['boite']:
        if JS['allowed']:
            cands.append(('Entrée de la boîte', -13.0, 27.0))
        elif t and t.p and t.p.key == 'cafe':
            cands.append(('Le videur', -10.6, 27.0))
        elif boite.F['legit'] is None:
            cands.append(("La file d'attente", -10.5, 3.5))
    if not cands:
        return None
    return min(cands, key=lambda c: math.hypot(c[1] - j.x, c[2] - j.z))


# ---------------------------------------------------------------------------
#  ASTUCES POUR DEBUTER
# ---------------------------------------------------------------------------
TUTO = dict(i=0, t=0.0)


def maj_astuces(dt):
    if not CFG['astuces'] or not game['started'] or TEST_MODE:
        UI.set_astuce('')
        return
    t = CFG['touches']
    TUTO['t'] += dt
    i = TUTO['i']
    steps = [
        ('Avance avec %s %s %s %s' % tuple(RG.nom_touche(t[a][0]) for a in ('avancer', 'gauche', 'reculer', 'droite')),
         lambda: JS['moved'] > 3),
        ('Bouge la souris pour tourner la caméra', lambda: JS['cam_moved'] > 40),
        ('%s : courir   ·   %s : sauter' % (nt('courir'), nt('sauter')),
         lambda: (JS['run_used'] and JS['jump_used']) or TUTO['t'] > 8),
        ('%s : interagir. Le message en bas te dit toujours ce que ça va faire.' % nt('interagir'),
         lambda: TUTO['t'] > 7),
        ('Tu as 20 €. Va au Pakpak, approche-toi d\'un rayon et appuie sur %s.' % nt('interagir'),
         lambda: DONE['achat'] or bool(magasin.INV) or TUTO['t'] > 10),
        ('%s : utiliser ce que tu tiens (boire, fumer...).  Maintenir : cul sec' % nt('boire'),
         lambda: JS['drank'] or TUTO['t'] > 12),
        ('%s : changer d\'objet en main   ·   %s : le lancer' % (RG.nom_touche(t['objet_suivant'][0]), nt('lancer')),
         lambda: TUTO['t'] > 7),
        ('%s : frapper   ·   %s : pousser   (les gens rendent les coups !)' % (nt('frapper'), nt('pousser')),
         lambda: JS['pushed'] or TUTO['t'] > 8),
        ('Maintiens %s pour tout voir : PV, argent, madness, tâches' % nt('afficher_hud'),
         lambda: UI.tab or TUTO['t'] > 8),
        ('Suis la flèche jaune en haut pour trouver ta prochaine tâche', lambda: TUTO['t'] > 6),
        ('Échap : pause et paramètres', lambda: TUTO['t'] > 5),
    ]
    if i >= len(steps):
        UI.set_astuce('')
        return
    text, done = steps[i]
    UI.set_astuce(text)
    if done():
        TUTO['i'] += 1
        TUTO['t'] = 0.0


# ---------------------------------------------------------------------------
#  BOUCLE DE JEU
# ---------------------------------------------------------------------------
def inside(rect, x, z, m=0.0):
    return rect[0] + m < x < rect[1] - m and rect[2] + m < z < rect[3] - m


def maj_joueur(dt):
    if appart.actif() or roulage.actif() or trace_coke.actif() or cle_coke.actif():
        return
    if delires.actif():
        delires.maj_joueur(dt)
        maj_zones(joueur, dt)
        return
    _maj_joueur(dt)


def _maj_joueur(dt):
    j = joueur
    JS['shout_cd'] -= dt
    JS['trebuche_cd'] -= dt
    f = soiree.fx()
    if soiree.ETAT['coma']:
        j.vit = 0.0
        return
    j.reste_mou = (tient('tomber') and game['started'] and not UI.ouvert) or soiree.ETAT['coma']
    if j.etat == 'ok' and j.reste_mou and not JS['sitting']:
        j.ko(.3, None)
    if j.etat != 'ok':
        j.vit = 0.0
        return
    if JS['sitting']:
        j.vit = 0.0
        if any(tient(a) for a in ('avancer', 'reculer', 'gauche', 'droite')) or held_keys['up arrow'] or \
                held_keys['down arrow']:
            stand_up()
        return
    active = game['started'] and not UI.ouvert and not JS['arrete'] and soiree.ETAT['vomi_t'] <= 0 \
        and soiree.ETAT['dodo'] <= 0 and soiree.ETAT['pisse_t'] <= 0 and combat.PV['assomme'] <= 0
    mz = mx = 0
    if active:
        mz = (tient('avancer') or held_keys['up arrow']) - (tient('reculer') or held_keys['down arrow'])
        mx = (tient('droite') or held_keys['right arrow']) - (tient('gauche') or held_keys['left arrow'])
    if objets.ETAT['monte'] is not None:
        run = (JS['run_toggle'] if CFG['courir_bascule'] else tient('courir')) and active
        saut = JS['saut_velo'] and active
        JS['saut_velo'] = False
        objets.conduire(dt, mz, mx, run, saut, active)
        maj_zones(j, dt)
        return
    if JS['danse']:
        if mz or mx or not active:
            JS['danse'] = False
        else:
            JS['danse_t'] += dt
            j.vx = j.vz = 0.0
            j.vit = 0.0
            if JS['danse_t'] > 1.0:
                JS['danse_t'] = 0.0
                combat.madness(3 if soiree.IV.etat < 4 else 6, 'Danser' + (' comme un fou' if soiree.IV.etat >= 5 else ''))
                for p in NPCS:
                    ind = getattr(p, 'ind', None)
                    if ind and p.etat == 'ok' and dist_j(p) < 6 and (gens.a_trait(ind, 'Fêtard') or ind['arch'] in
                                                                    ('teufeur', 'touriste')) and rng.random() < .25:
                        p.geste, p.gt, p.geste_dur = 'danse_ivre', 0.0, 4.0
                        if not p.bul:
                            p.dire(rng.choice(["Ouais, danse !", "Il est chaud lui !", "Allez, on danse !"]), 2)
                    elif ind and p.etat == 'ok' and dist_j(p) < 5 and gens.a_trait(ind, 'Snob') and rng.random() < .15:
                        p.dire(rng.choice(["La honte...", "Il se croit où ?"]), 2)
            maj_zones(j, dt)
            return
    yaw = math.radians(cam_state['yaw'])
    fwd = (math.sin(yaw), math.cos(yaw))
    right = (math.cos(yaw), -math.sin(yaw))
    wx = fwd[0] * mz + right[0] * mx
    wz = fwd[1] * mz + right[1] * mx
    wl = math.hypot(wx, wz)
    if wl > 0:
        wx, wz = wx / wl, wz / wl
        JS['immobile'] = 0.0
    else:
        JS['immobile'] += dt
    # ivresse : la direction part toute seule, on derive meme sans toucher aux touches
    t = game['t']
    assist = .5 if CFG.get('controles_assistes') else 1.0
    der = f['derive'] * assist
    if der > 0 and wl > 0:
        ang = (math.sin(t * .41) * .6 + math.sin(t * 1.13 + 2) * .4) * der * math.radians(55)
        c, s = math.cos(ang), math.sin(ang)
        wx, wz = wx * c - wz * s, wx * s + wz * c
    errance = max(0.0, der - .55) * 1.6
    if errance > 0 and active:
        wx += math.sin(t * .31) * errance * .35
        wz += math.cos(t * .37 + 1) * errance * .35
    if CFG['courir_bascule']:
        run = JS['run_toggle']
    else:
        run = tient('courir') and active
    if run and wl > 0:
        JS['run_used'] = True
    if club.porte_bouteille() is not None:
        run = False                       # avec une bouteille de 6 L on ne court pas
    # V14 : la demarche depend de ce qu'on a pris (demarche.py)
    wx, wz, wl, dm_v, dm_k = demarche.appliquer(j, wx, wz, wl, run, dt, active, f)
    speed = (9.0 if run else 4.4) * (1 - .45 * f['lent']) * substances.mult_vitesse() * club.mult_vitesse() * dm_v
    k = 1 - math.exp(-dt * (11 * (1 - .65 * f['inertie']) * dm_k if j.y <= 0 else 4))
    j.vx += (wx * speed - j.vx) * k
    j.vz += (wz * speed - j.vz) * k
    spd = math.hypot(j.vx, j.vz)
    seuil = 6.6 - 2.2 * f['trebuche']
    # bousculades : on rentre dans quelqu'un
    for p in NPCS:
        if p.etat != 'ok' or not p.actif or p.role == 'danseur' and not JS['in_club']:
            continue
        d = math.hypot(p.x - j.x, p.z - j.z)
        if d < j.radius + p.radius + .1 and spd > 2.6:
            vers = ((p.x - j.x) * j.vx + (p.z - j.z) * j.vz) / max(d * spd, 1e-4)
            if vers < .3:
                continue
            if spd > seuil:
                if p.ko(2.0, (j.vx * .85, 3.2, j.vz * .85), par_joueur=True):
                    p.dire(rng.choice(AIE_LINES), 1.8, '#ff9a9a')
                    compter_ko(p)
                elif p.lourd > 1.5:
                    p.dire("Tu me fonces dessus ?", 2)
                j.ko(1.4, (j.vx * .5, 2.6, j.vz * .5))
                j.dire(rng.choice(['AÏE !', 'OUPS !', 'Pardooon !']), 1.4, '#ffd166')
                secousse(.7)
                if p is gerant:
                    magasin.attention(4.0, "Mais il est complètement fou lui !")
                return
            elif p.bouscule_cd <= 0:
                p.bouscule_cd = 1.5
                p.secouer((j.vx * 1.2, 0, j.vz * 1.2))
                p.corps.impulsion((j.vx * .5, .5, j.vz * .5), [Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD, Ph.BASSIN])
                if rng.random() < .6:
                    p.dire(rng.choice(BOUSCULE_LINES), 1.6)
                j.vx *= .5
                j.vz *= .5
    # la pyramide de canettes
    pyr = D.DATA['pyramide']
    if spd > 2.5 and math.hypot(j.x - pyr[0], j.z - pyr[2]) < 1.15:
        if magasin.pyramide_tombe(j.vx, j.vz) and spd > seuil:
            j.ko(1.2, (j.vx * .6, 2.5, j.vz * .6))
            return
    ox, oz = j.x, j.z
    wantx, wantz = j.x + j.vx * dt, j.z + j.vz * dt
    j.x, j.z = resolve(wantx, wantz, j.radius, j)
    h0 = objets.hauteur_sol(ox, oz)
    h1 = objets.hauteur_sol(j.x, j.z)
    dd = math.hypot(j.x - ox, j.z - oz)
    if dd > 1e-4 and (h1 - h0) / dd > 1.3 and h1 > j.y + .25:
        j.x, j.z = ox, oz
        j.vx *= .3
        j.vz *= .3
    moved = math.hypot(j.x - ox, j.z - oz)
    JS['moved'] += moved
    # on fonce dans un mur / un banc / un lampadaire
    if spd > seuil and moved < spd * dt * .35:
        h = obstacle_haut(wantx, wantz, j.radius)
        if h is not None:
            if h < .8:
                j.ko(1.6, (j.vx * .8, 4.2, j.vz * .8))
                j.dire(rng.choice(['WOUAAAH !', 'Oh nooon !']), 1.4, '#ffd166')
            else:
                j.ko(1.8, (-j.vx * .35, 2.2, -j.vz * .35))
                j.dire('BONK !', 1.2, '#ffd166')
                son_bulle(Vec3(wantx, 1.6, wantz), '* BONK *', '#ffffff')
                secousse(.8)
            if magasin.ETAT['dans_pak']:
                magasin.attention(3.0, "Doucement ! Tu vas tout casser !")
            return
    # trebucher quand on est bourre
    if spd > 1.5 and f['trebuche'] > 0 and JS['trebuche_cd'] <= 0 and rng.random() < dt * f['trebuche'] * .4 * assist:
        JS['trebuche_cd'] = 2.0
        if rng.random() < f['chute']:
            j.ko(1.4, (j.vx * .6, 2.0, j.vz * .6))
            j.dire(rng.choice(['Wouh...', 'Oups.', "Qui a mis le sol là ?"]), 1.6)
            if magasin.ETAT['dans_pak']:
                magasin.attention(2.5)
            return
        j.secouer((j.vz * .6, 0, -j.vx * .6))
        j.dire(rng.choice(['Oula.', 'Hop hop hop...', 'Ça va, ça va.']), 1.2)
    sol = objets.hauteur_sol(j.x, j.z)
    JS['coyote'] = .12 if j.y <= sol + .01 else JS['coyote'] - dt
    JS['jump_buf'] -= dt
    if JS['jump_buf'] > 0 and JS['coyote'] > 0:
        j.vy = 7.2 * math.sqrt(substances.mult_saut())
        JS['jump_buf'] = 0
        JS['coyote'] = 0
        JS['jump_used'] = True
        son.jouer('pas_boite' if JS['in_club'] else 'pas_rue', (j.x, sol, j.z), .5)
    j.vy -= 22 * dt
    j.y = max(sol, j.y + j.vy * dt)
    if j.y <= sol:
        if j.vy < -4.0:
            son.jouer('atterrissage', (j.x, sol, j.z), min(1.0, -j.vy / 9.0))
        j.vy = 0.0
        # bruits de pas
        if j.vit > .6:
            JS['pas_d'] = JS.get('pas_d', 0.0) + j.vit * dt
            if JS['pas_d'] > .78 + .3 * j.course:
                JS['pas_d'] = 0.0
                son.jouer('pas_boite' if JS['in_club'] else 'pas_rue', (j.x, sol, j.z), .35 + .35 * min(1.0, j.vit / 6))
    j.vit = math.hypot(j.vx, j.vz)
    j.course += ((1.0 if run and j.vit > 5 else 0.0) - j.course) * min(1, dt * 6)
    if j.vit > .3 and not CFG.get('premiere_personne'):
        j.yaw = lerp_angle(j.yaw, math.degrees(math.atan2(j.vx, j.vz)), dt * 12 * (1 - .6 * f['inertie']))
    maj_zones(j, dt)


def maj_zones(j, dt):
    was_pak = JS['in_pak']
    was_club = JS['in_club']
    JS['in_pak'] = inside(PAK, j.x, j.z)
    if JS['in_pak'] != was_pak or D.dans_club(j.x, j.z) != was_club:
        son.jouer('porte', (j.x, 1.0, j.z), .8)
    if JS['in_pak']:
        complete('pakpak')
    if was_pak and not JS['in_pak']:
        magasin.sortie_pak()
    JS['in_club'] = D.dans_club(j.x, j.z)             # la salle + l'aile ouest (fumoir, toilettes)
    if JS['in_club']:
        complete('boite')
    if j.z > 54.5:
        if not JS['road_north']:
            UI.notif("De l'autre côté ! Maintenant reviens...", color.hex('#ffd34d'))
        JS['road_north'] = True
    if JS['road_north'] and j.z < 41.5:
        complete('route')
    JS['door_cd'] -= dt
    if not JS['allowed'] and math.hypot(j.x + 11.5, j.z - 27) < 2.0 and JS['door_cd'] <= 0 and not UI.ouvert:
        JS['door_cd'] = 4
        bouncer.dire(rng.choice(['Hop hop hop, pas si vite !', "Derrière, la file d'attente !",
                                 "T'es sur la liste ? Non."]), 3)
    if not JS['pote']:
        for p in NPCS:
            ind = getattr(p, 'ind', None)
            if ind and ind['relation'] >= 2:
                JS['pote'] = True
                complete('pote')
                break


def chocs_voitures():
    for c in CARS:
        if c.speed < 2:
            continue
        for p in PERSOS:
            if p.car_cd > 0 or (p is joueur and p.invuln > 0 and p.etat == 'ok') or not p.actif:
                continue
            if p.z < 40.5:
                continue
            pel = p.corps.point(Ph.BASSIN)
            if abs(p.x - c.cx) < 2.3 and abs(p.z - c.lane_z) < 1.2 and pel[1] < 1.4:
                side = 1 if p.z > c.lane_z else -1
                v = (c.dir * c.speed * .85 + random.uniform(-1, 1), 6 + c.speed * .3,
                     side * random.uniform(1, 3))
                was_ok = p.etat == 'ok'
                if was_ok:
                    son.jouer('coup', (p.x, 1.0, p.z), 1.0, rate=.7)
                    son.jouer('klaxon_voiture', (c.cx, 1.0, c.lane_z), 1.0)
                p.ko(2.6, v)
                p.car_cd = .8
                c.klaxon()
                c.speed *= .6
                if p is joueur:
                    renverse_joueur()
                elif was_ok:
                    p.dire(rng.choice(AIE_LINES), 1.8, '#ff9a9a')
                    compter_ko(p)


def chocs_dominos():
    acteurs = [(p.corps, p.x, p.z, p.radius, 1.7 * p.taille) for p in PERSOS
               if p.etat == 'ok' and p.invuln <= 0 and not p.assis and p.actif]
    for corps, v in MONDE.chocs(acteurs):
        p = PERSOS[corps.k]
        vv = (v[0] * .55, max(2.0, v[1] * .4 + 2.0), v[2] * .55)
        if p.ko(1.9, vv):
            if p is joueur:
                UI.figure('OUPS !')
            else:
                p.dire(rng.choice(AIE_LINES), 1.6, '#ff9a9a')
                compter_ko(p)


_perf = dict(n=0, t=0.0)


def update():
    _t0 = time.perf_counter()
    _update()
    _perf['n'] += 1
    _perf['t'] += time.perf_counter() - _t0


def _update():
    dt = min(time.dt, .05)
    game['t'] += dt
    game['frame'] = game.get('frame', 0) + 1
    perf.chrono('interface', UI.maj, dt)
    maj_perf_aff(dt)
    if game['paused']:
        maj_camera(dt)
        soiree.appliquer_ecran(0.0)
        return
    perf.chrono('joueur', maj_joueur, dt)
    joueur.maj(dt)
    if objets.ETAT['monte'] is not None:
        joueur.cibles(0.0)
    pos_j = (joueur.x, joueur.z)
    _t_pnj = perf._time.perf_counter()
    for p in NPCS:
        if not p.actif:
            continue
        loin_ = math.hypot(p.x - pos_j[0], p.z - pos_j[1]) > (38 if p.role == 'scene' else 55) and p.etat == 'ok' \
            and p.role not in ('gerant', 'flic')
        if loin_ and not p.retour:
            p.t += dt
            continue
        # les gens loin réfléchissent moins souvent (on ne voit pas la différence) : 1 image sur 2 au-delà de
        # 18 m, 1 sur 3 au-delà de 32 m (V14 : plus de monde dans les rues, même coût)
        dm_ = abs(p.x - pos_j[0]) + abs(p.z - pos_j[1])
        if p.role not in ('gerant', 'flic', 'videur') and dm_ > 18 and not combat.en_bagarre(p):
            p._lod_acc = getattr(p, '_lod_acc', 0.0) + dt
            if (game['frame'] + (id(p) >> 4)) % (2 if dm_ <= 32 else 3):
                continue
            dtp, p._lod_acc = min(.12, p._lod_acc), 0.0
            p.maj(dtp)
            continue
        p.maj(dt)
    perf.T['persos : cerveaux'] = perf.T.get('persos : cerveaux', 0.0) + perf._time.perf_counter() - _t_pnj
    _t = perf._time.perf_counter()
    jx_, jz_ = joueur.x, joueur.z
    for c in CARS:
        c.maj(dt)
    # moteurs : seulement les 2 voitures les plus proches
    if son.ETAT['ok']:
        proches = sorted(CARS, key=lambda c: abs(c.cx - jx_) + abs(c.lane_z - jz_))[:2]
        for c in proches:
            if c.speed > .5 and abs(c.cx - jx_) + abs(c.lane_z - jz_) < 45:
                son.boucle(('voiture', id(c)), 'boucle_voiture', (c.cx, .8, c.lane_z), .55,
                           rate=.7 + c.speed / 14.0, ref=6.0, maxd=45.0)
    chocs_voitures()
    perf._ajoute('voitures', _t)
    perf.chrono('physique', MONDE.pas, dt)
    chocs_dominos()
    _t = perf._time.perf_counter()
    X_ = MONDE.X
    # on ne recalcule le squelette que des persos visibles (ou tout pres), et tous d'un coup (numpy)
    cp = camera.world_position
    cf = camera.forward
    PS.CAM_POS[0], PS.CAM_POS[1], PS.CAM_POS[2] = cp[0], cp[1], cp[2]
    offs = PERSO_OFFS[0]
    if offs is None or len(offs) != len(PERSOS):
        offs = PERSO_OFFS[0] = np.array([p.corps.o for p in PERSOS])
    Dv = X_[offs] - np.array([cp[0], cp[1], cp[2]])
    d2 = (Dv * Dv).sum(1)
    vis = (d2 <= 16.0) | (((Dv @ np.array([cf[0], cf[1], cf[2]])) / np.sqrt(np.maximum(d2, 1e-6)) >= .35) & (d2 <= 9000.0))
    lot, lot_o = [], []
    for k, p in enumerate(PERSOS):
        if not p.actif:
            continue
        o = offs[k]
        if p is not joueur and not vis[k]:
            p.rig_cache = True
            continue
        p.rig_cache = False
        if isinstance(p.rig, PS.SkinRig):
            lot.append(p.rig)
            lot_o.append(o)
        else:
            p.rig.maj(X_[o:o + 15].tolist())
        if p.bul:
            pt = X_[o + Ph.TETE]
            p.bul.position = Vec3(pt[0], pt[1] + .34 * p.taille + .1, pt[2])
            taille_bulle(p.bul, 10)
    PS.maj_lot(lot, lot_o, X_)
    perf._ajoute('persos : squelettes', _t)
    perf.chrono('magasin', magasin.maj, dt)
    perf.chrono('soiree', soiree.maj, dt)
    perf.chrono('police', police.maj, dt)
    perf.chrono('vie', vie.maj, dt)
    perf.chrono('objets', objets.maj, dt)
    perf.chrono('gens', gens.maj, dt)
    perf.chrono('combat', combat.maj, dt)
    perf.chrono('boite', boite.maj, dt)
    perf.chrono('competences', competences.maj, dt)
    perf.chrono('substances', substances.maj, dt)
    perf.chrono('voix', voix.maj, dt)
    perf.chrono('son', son.maj, dt)
    perf.chrono('mains 1re pers.', vue_fp.maj, dt)
    apparence.maj(dt)
    perf.chrono('expressions', expressions.maj, dt)
    roulage.maj(dt)
    trace_coke.maj(dt)
    cle_coke.maj(dt)
    briquet.maj(dt)
    livraison.maj(dt)
    perf.chrono('activites', activites.maj, dt)
    papiers.maj(dt)
    telephone.maj(dt)
    cannabis.maj_demandes(dt)
    perf.chrono('club', club.maj, dt)
    _t = perf._time.perf_counter()
    UI.tab = tient('afficher_hud') and game['started'] and not UI.ouvert
    UI.viseur.enabled = bool(CFG.get('premiere_personne')) and game['started'] and not UI.ouvert
    UI.set_pv(combat.PV['pv'], combat.PV['max'], combat.PV['flash'])
    prochain = combat.prochain_seuil()
    avant = max([s_ for s_, _n in combat.TITRES if s_ <= combat.MAD['score']])
    UI.set_madness(combat.MAD['score'], combat.titre_madness(), prochain, avant)
    perf._ajoute('interface', _t)
    maj_effets(dt)
    club_roof.enabled = not JS['in_club']
    club_plafond.enabled = JS['in_club']
    pak_roof.enabled = not JS['in_pak']
    perf.chrono('camera', maj_camera, dt)
    perf.chrono('camera', cacher_pres_camera)
    sky_root.position = camera.world_position
    # lumieres : gyrophare + phares des voitures les plus proches + spots de la boite
    used = police.lumieres(CAR_LIGHT_SLOTS)
    cars = sorted(CARS, key=lambda c: abs(c.cx - joueur.x) + abs(c.lane_z - joueur.z))
    for slot, c in zip(CAR_LIGHT_SLOTS[used:], cars):
        RD.set_light(slot, (c.cx + c.dir * 4.0, .9, c.lane_z), (1.0, .93, .75), 10, 1.4)
    tt = game['t']
    kn = .04 if club.ETAT['noir'] > 0 else 1.0                 # coupure de courant
    for i, li in enumerate(D.DATA['club_lights']):
        h = (tt * 60 + i * 90) % 360
        col = color.hsv(h, .9, 1)
        pos = ((-26, -26, -18, -18)[i], 6.5, (19, 31, 19, 31)[i])
        RD.set_light(li, pos, (col[0] * kn, col[1] * kn, col[2] * kn), 10, 1.3)
        beams[i].set_color_scale(col[0], col[1], col[2], .16 * kn)
        beams[i].rotation = (math.sin(tt * .9 + i) * 22, 0, math.cos(tt * .7 + i * 2) * 22)
    game['tile_t'] -= dt
    if game['tile_t'] <= 0 and JS['in_club']:
        game['tile_t'] = 1 / 30.0
        maj_piste()
    disco.rotation_y += dt * 60
    if CROIX:
        k_ = 1.0 if int(game['t'] * 2.2) % 4 else .25           # la croix de la pharmacie clignote
        if getattr(CROIX[0], '_k', None) != k_:
            for e_ in CROIX:
                e_.set_color_scale(k_, k_, k_, 1)
                e_._k = k_
    # interface
    if game['started'] and not UI.ouvert:
        inter = perf.chrono('interactions', nearest_interaction)
        UI.set_prompt(('[%s]  %s' % (nt('interagir'), inter[0])) if inter else '')
        UI.set_aides(aides_contexte())
        ob = objectif()
        if ob and joueur.etat == 'ok':
            ang = math.degrees(math.atan2(ob[1] - joueur.x, ob[2] - joueur.z)) - cam_state['yaw']
            d = math.hypot(ob[1] - joueur.x, ob[2] - joueur.z)
            # distance arrondie (moins de texte qui clignote, et moins de travail)
            dd = int(d // 5 * 5) if d >= 10 else int(d)
            UI.set_fleche(-ang, '%s  ·  %d m' % (ob[0], dd) if not police.P['actif'] else ob[0])
        else:
            UI.set_fleche(None, '')
    else:
        UI.set_prompt('')
        UI.set_aides(())
        UI.set_fleche(None, '')
    maj_astuces(dt)


_COURT = {'left mouse': 'Clic G', 'right mouse': 'Clic D', 'middle mouse': 'Clic M', 'scroll down': 'Molette',
          'scroll up': 'Molette', 'space': 'Espace', 'left shift': 'Maj', 'tab': 'Tab'}


def ntc(action):
    k = CFG['touches'][action][0]
    return _COURT.get(k, RG.nom_touche(k))


def peut_rouler_ici():
    """rouler : assis sur un banc avec le matos, ou debout si on a assez d'expérience."""
    if joueur.etat != 'ok' or objets.ETAT.get('monte') or not roulage.a_de_quoi_rouler():
        return False
    return bool(JS['sitting']) or roulage.peut_rouler_debout()


def aides_contexte():
    """petites aides en bas de l'ecran : ce que font les touches MAINTENANT (objet en main, vehicule...)."""
    j = joueur
    if j.etat != 'ok' or soiree.ETAT['coma']:
        return ()
    if JS['sitting']:
        return ((ntc('rouler'), 'Rouler'),) if peut_rouler_ici() else ()
    v = objets.ETAT['monte']
    if v is not None:
        return ((ntc('crier'), 'Klaxon' if v.moby else ('Crier' if v.skate else 'Sonnette')),)
    out = []
    o = magasin.tenu()
    if o is not None and getattr(o, 'p', None) is not None:
        p = o.p
        nom = p.nom.split(' (')[0]
        sp = p.special
        if sp == 'clope':
            out.append((ntc('boire'), 'Fumer' if getattr(o, 'allumee', False) else
                        ('Allumer' if magasin.a_briquet() else 'Allumer (il te faut du feu)')))
        elif sp == 'paquet':
            out.append((ntc('boire'), 'Sortir une clope'))
        elif sp == 'joint':
            out.append((ntc('boire'), 'Tirer une taffe' if getattr(o, 'allumee', False) else 'Allumer le joint'))
        elif sp in ('coke',):
            out.append((ntc('boire'), 'Faire une trace'))
        elif sp in ('taz',):
            out.append((ntc('boire'), 'Avaler'))
        elif sp in ('lsd',):
            out.append((ntc('boire'), 'Gober le buvard'))
        elif sp in ('poppers',):
            out.append((ntc('boire'), 'Renifler'))
        elif sp == 'chewing':
            out.append((ntc('boire'), 'Mâcher un chewing-gum'))
        elif briquet.est_briquet(o):
            out.append((ntc('boire') + ' maintenu', 'Flamme  ·  essence %s' % briquet.etiquette(o)))
        elif sp == 'enceinte':
            out.append((ntc('boire'), 'Monter le son' if not getattr(o, 'son', False) else 'Couper le son'))
        elif not sp:
            if o.vide:
                out.append((ntc('boire'), 'Vide'))
            elif p.manger:
                out.append((ntc('boire'), 'Manger : ' + nom))
            else:
                out.append((ntc('boire'), 'Boire : ' + nom))
                out.append(('Maintenir', 'Cul sec'))
        out.append((ntc('lancer'), 'Lancer'))
        out.append((ntc('objet_suivant'), 'Changer'))
    if peut_rouler_ici():
        out.append((ntc('rouler'), 'Rouler'))
    nd = delires.nb_dispo()
    if delires.actif():
        out.append((ntc('interagir'), 'Arrêter le délire'))
    elif nd:
        out.append((ntc('delire'), 'Délire (%d idée%s)' % (nd, 's' if nd > 1 else '')))
    if soiree.ETAT['vessie'] >= .5 and soiree.ETAT['pisse_t'] <= 0:
        out.append((ntc('pisser'), 'Pisser'))
    return tuple(out)


PERF_AFF = Text(parent=camera.ui, text='', position=(window.aspect_ratio / 2 - .02, .47), origin=(.5, .5), scale=.85,
                color=color.hex('#ffd166'), enabled=False, z=-20)
PERF_AFF.t = 0.0


def maj_perf_aff(dt):
    if not PERF_AFF.enabled:
        return
    PERF_AFF.t -= dt
    if PERF_AFF.t <= 0:
        PERF_AFF.t = .5
        PERF_AFF.text = '\n'.join(perf.resume())
        PERF_AFF.background = True


def input(key):
    if key == 'f3':
        PERF_AFF.enabled = not PERF_AFF.enabled
        PERF_AFF.t = 0.0
        return
    if key == 'f11':
        # plein ecran / fenetre, a tout moment
        CFG['plein_ecran'] = not CFG['plein_ecran']
        window.fullscreen = CFG['plein_ecran']
        RG.sauver(CFG)
        return
    if roulage.actif():
        roulage.entree(key)
        return
    if trace_coke.actif():
        trace_coke.entree(key)
        return
    if cle_coke.actif():
        cle_coke.entree(key)
        return
    if telephone.entree(key):
        return
    if UI.input(key):
        if magasin.ETAT['ouvert'] and not UI.ouvert:
            magasin.fermer_catalogue()
        return
    if key == 'escape':
        if game['started']:
            game['paused'] = True
            mouse.locked = False
            UI.pause()
        return
    if not game['started'] or appart.actif():
        return
    if key == 'left mouse down' and not mouse.locked and not TEST_MODE:
        mouse.locked = True
        return
    if relache('boire', key):
        soiree.relacher()
        return
    if JS['arrete'] or soiree.ETAT['coma']:
        return
    if delires.actif():                   # V14 : pendant un délire, E / N / Espace = on arrête
        if est('interagir', key) or est('delire', key) or est('sauter', key):
            if delires.ETAT['actif'] != 'salto':
                delires.arreter()
        elif est('vue', key):
            basculer_vue()
        return
    if est('delire', key):
        delires.menu()
        return
    if est('interagir', key):
        inter = nearest_interaction()
        if inter:
            inter[1]()
    if est('pousser', key) and objets.ETAT['monte'] is None:
        pousser()
    if est('lancer', key) and objets.ETAT['monte'] is None:
        lancer_objet()
    if est('frapper', key) and game['t'] - game.get('t_start', -9) > .3:
        combat.frapper()
    if est('danser', key) and joueur.etat == 'ok' and objets.ETAT['monte'] is None and not JS['sitting']:
        # G : on commence a danser, puis chaque appui passe a la danse suivante ; apres la derniere, on s'arrete
        noms = [d[0] for d in Ph.DANSES]
        if not JS['danse']:
            JS['danse'] = True
            JS['style'] = JS.get('style', noms[0]) if JS.get('style') in noms else noms[0]
        else:
            i = noms.index(JS.get('style', noms[0])) + 1
            if i >= len(noms):
                JS['danse'] = False
                JS['style'] = noms[0]
            else:
                JS['style'] = noms[i]
        if JS['danse']:
            nom = Ph.NOMS_DANSES[JS['style']]
            ivre = soiree.IV.etat >= 4
            UI.figure(nom.upper() + ('  (version bourrée)' if ivre else ''))
            joueur.dire(rng.choice(['Ouh ouh !', 'Regardez-moi !', 'Ça bouge !']) if not ivre else
                        rng.choice(['JE SUIS LE DANCEFLOOR !', 'Personne me comprend...', 'Woooh !']), 1.6, '#ffb3a0')
            combat.madness(6 if not ivre else 15, 'Danser : ' + nom)
    if est('pisser', key):
        soiree.pisser()
    if est('cacher', key) and game['started']:
        substances.cacher()
    if est('competences', key):
        ouvrir_competences()
    if est('telephone', key):
        telephone.basculer()
    if est('rouler', key) and peut_rouler_ici():
        roulage.entrer()
    if est('mains_vides', key):
        magasin.mains_vides()
    if est('papiers', key) and not UI.ouvert:
        telephone.fermer()
        game['paused'] = True
        mouse.locked = False
        papiers.ouvrir_portefeuille()
    if est('vue', key):
        basculer_vue()
    if est('boire', key):
        soiree.appuyer()
        JS['drank'] = True
    if est('objet_suivant', key):
        magasin.suivant()
    if est('objet_precedent', key):
        magasin.suivant(-1)
    if key in ('1', '2', '3', '4', '5', '6', '7', '8', '9', '0'):
        magasin.selectionner((int(key) - 1) % 10, basculer=True)
    if est('crier', key):
        if objets.ETAT['monte'] is not None:
            objets.klaxonner()
        else:
            crier()
    if est('sauter', key):
        if JS['sitting']:
            stand_up()
        elif objets.ETAT['monte'] is not None:
            JS['saut_velo'] = True
        else:
            JS['jump_buf'] = .15
    if est('courir', key) and CFG['courir_bascule']:
        JS['run_toggle'] = not JS['run_toggle']
    # molette : zoom de la camera seulement si elle ne sert pas a changer d'objet
    if key == 'scroll up' and not est('objet_precedent', key) and not est('objet_suivant', key):
        cam_state['dist'] = max(3.0, cam_state['dist'] - 1.0)
    elif key == 'scroll down' and not est('objet_suivant', key) and not est('objet_precedent', key):
        cam_state['dist'] = min(16.0, cam_state['dist'] + 1.0)


if not TEST_MODE:
    mouse.locked = False
    UI.hud(False)
    UI.titre()

# ---------------------------------------------------------------------------
#  MODE TEST (captures d'ecran automatiques puis quitte)
# ---------------------------------------------------------------------------
if TEST_MODE:
    exec(open(os.path.join(ICI, 'test_jeu.py'), encoding='utf-8').read())

app.run()
