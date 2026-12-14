# -*- coding: utf-8 -*-
"""
INTERFACE - HUD, ecran titre, pause, parametres, catalogue du Pakpak, dialogues a choix,
arbre de competences.

Direction artistique : un livre d'images de nuit. Tout est fait de "cartes autocollants"
bleu nuit a lisere creme avec une ombre portee, de pastilles arrondies et de couleurs neon
(jaune Pakpak, rose Velours, menthe, corail). Titres en Pacifico (neon), etiquettes en Bebas,
texte courant en Baloo 2.
"""
import time
import math
from ursina import (Entity, Text, Button, camera, color, window, mouse, held_keys, Quad, Vec2, Vec3, destroy,
                    Mesh, time, Texture, curve)
import reglages as RG
import noms_jauges as NJ

# ---------------------------------------------------------------------------
#  PALETTE ET POLICES
# ---------------------------------------------------------------------------
NUIT = color.hex('#1b1e22')        # asphalte
NUIT2 = color.hex('#272c32')
NUIT3 = color.hex('#363e47')
CREME = color.hex('#f6e9cf')
ENCRE = color.rgba(0, 0, 0, .5)
JAUNE = color.hex('#ffd166')       # jaune Pakpak
ROSE = color.hex('#ff8a3d')        # orange vif (madness)
MENTHE = color.hex('#7dffb0')
CORAIL = color.hex('#ff5f52')
CIEL = color.hex('#7fd0ff')
LILAS = color.hex('#c8bfae')       # sable (texte secondaire)
TEAL = color.hex('#2ec4b6')
COL_FOND = color.rgba(.1, .11, .13, .92)
COL_CARTE = NUIT
COL_BOUTON = NUIT3
COL_SURVOL = color.hex('#48535e')
COL_ACCENT = JAUNE
COL_OK = MENTHE
COL_ROUGE = CORAIL
COL_TEXTE = CREME
COL_DOUX = LILAS
F_ETIQ = 'BebasNeue-Regular.ttf'
F_NEON = 'Pacifico-Regular.ttf'
F_TEXTE = 'Baloo2.ttf'

_QM = {}
from panda3d.core import NodePath as _NP

VERSION_JEU = 'V30b'         # le badge de l'écran titre
_HOLDER = _NP('formes_ui')


def _rrect_mesh(rx, ry, seg=6):
    """rectangle arrondi normalise [-0,5 ; 0,5] (rayons rx, ry relatifs) en eventail."""
    pts = []
    for (cx, cy, a0) in ((.5 - rx, .5 - ry, 0), (-.5 + rx, .5 - ry, 90), (-.5 + rx, -.5 + ry, 180), (.5 - rx, -.5 + ry, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + math.cos(a) * rx, cy + math.sin(a) * ry, 0))
    v = [(0, 0, 0)] + pts
    tri = [(0, i, i + 1) for i in range(1, len(pts))] + [(0, len(pts), 1)]
    return Mesh(vertices=v, triangles=tri, mode='triangle')


def _qm(w, h, R):
    """forme arrondie (rayon R en unites ecran) pour une entite de taille w x h (copie du modele en cache)."""
    R = max(0.0, min(R, w / 2, h / 2))
    rx = round(R / max(w, 1e-5), 3)
    ry = round(R / max(h, 1e-5), 3)
    k = (rx, ry)
    if k not in _QM:
        _QM[k] = _rrect_mesh(rx, ry) if (rx > 0 and ry > 0) else Quad(radius=0)
    return _QM[k].copyTo(_HOLDER)


def _pop(e, de=.82, dur=.28, delay=0.0):
    """petit rebond d'apparition."""
    try:
        s0 = Vec3(e.scale)
        e.scale = s0 * de
        e.animate_scale(s0, duration=dur, delay=delay, curve=curve.out_back)
    except Exception:
        pass


def _st(t, s):
    """change le texte seulement s'il a change (regenerer un texte coute cher)."""
    if getattr(t, 'raw_text', None) != s:
        t.text = s


def _pop_base(e, base, de=.7, dur=.3):
    """rebond qui repart toujours de la taille de base (pas de retrecissement si on l'appelle souvent)."""
    try:
        e.scale = base * de
        e.animate_scale(base, duration=dur, curve=curve.out_back)
    except Exception:
        pass


def _quad(parent, pos, scale, col, radius=.3, origin=(0, 0), z=0, R=None):
    w, h = scale
    m = _qm(w, h, R if R is not None else radius * min(w, h))
    return Entity(parent=parent, model=m, color=col, position=(pos[0], pos[1], z), scale=(w, h), origin=origin)


def carte(parent, pos, size, fond=NUIT, bord=CREME, R=.022, ombre=True, epais=.0035, origin=(0, 0), z=0, alpha=.95):
    """carte 'autocollant' : ombre portee + lisere + fond."""
    w, h = size
    ox, oy = origin
    cx, cy = pos[0] - ox * w, pos[1] - oy * h
    if ombre:
        _quad(parent, (cx + .006, cy - .008), (w + epais * 2, h + epais * 2), ENCRE, R=R + epais, z=z + .02)
    if bord is not None:
        b = color.rgba(bord[0], bord[1], bord[2], .9)
        _quad(parent, (cx, cy), (w + epais * 2, h + epais * 2), b, R=R + epais, z=z + .012)
    f = color.rgba(fond[0], fond[1], fond[2], alpha)
    # le fond est legerement en retrait : un texte pose a la meme profondeur reste net (sinon il se dedouble)
    return _quad(parent, (cx, cy), (w, h), f, R=R, z=z + .004)


def _txt(parent, text, pos, scale=1.0, col=COL_TEXTE, origin=(-.5, 0), **kw):
    return Text(parent=parent, text=text, position=pos, scale=scale, color=col, origin=origin, **kw)


def _ombre_txt(parent, text, pos, scale, col, origin=(0, 0), font=None, ombre=color.rgba(.03, .02, .1, .75), d=.004):
    kw = dict(font=font) if font else {}
    o = Text(parent=parent, text=text, position=(pos[0] + d, pos[1] - d, .01), scale=scale, color=ombre, origin=origin,
             **kw)
    t = Text(parent=parent, text=text, position=(pos[0], pos[1], 0), scale=scale, color=col, origin=origin, **kw)
    t.ombre = o
    return t


def _set_ombre(t, text):
    t.text = text
    if getattr(t, 'ombre', None):
        t.ombre.text = text


def _clic(f):
    """petit 'clic' sonore sur tous les boutons."""
    if not callable(f):
        return f

    def g(*a, **k):
        try:
            import son
            son.jouer('ui_clic', None, .45, var=0)
        except Exception:
            pass
        return f(*a, **k)
    return g


def _etat_voix(cfg):
    """V28 : une ligne qui dit où en sont les voix (hors ligne prêtes, en démarrage, secours par internet...)."""
    try:
        import voix as VX
        if not cfg.get('voix', True):
            return "Voix coupées (mets l'option sur Oui pour entendre les persos)"
        b = VX.ETAT.get('backend')
        if b == 'qwen':
            return 'Voix hors ligne prêtes (sur ta carte graphique)'
        if b is None and VX.ETAT.get('dossier'):
            return 'Voix hors ligne : démarrage en cours...'
        if b == 'edge':
            return 'Voix de secours (internet) : voix hors ligne pas installées'
        if b == 'sapi':
            return 'Voix de secours (Windows) : voix hors ligne pas installées'
        return 'Voix indisponibles'
    except Exception:
        return ''


def _btn(parent, text, pos, scale, on_click, col=None, tsize=1.0, style='normal'):
    """bouton pastille avec lisere creme et ombre ; grossit un peu au survol."""
    on_click = _clic(on_click)
    w, h = scale
    styles = {'normal': (NUIT3, COL_SURVOL, CREME), 'primaire': (color.hex('#ffd166'), color.hex('#ffe08f'), NUIT),
              'danger': (color.hex('#a8372e'), color.hex('#c8463a'), CREME),
              'doux': (NUIT2, NUIT3, LILAS), 'ok': (color.hex('#2f7a5a'), color.hex('#3f9a72'), CREME)}
    base, survol, tcol = styles.get(style, styles['normal'])
    if col is not None:
        base = col
    R = min(h * .5, .02)
    sh = _quad(parent, (pos[0] + .004, pos[1] - .006), (w, h), ENCRE, R=R, z=.02)
    b = Button(parent=parent, text=text, position=pos, scale=scale, color=base, highlight_color=survol,
               pressed_color=survol, model=_qm(w, h, R), text_size=tsize, on_click=on_click,
               highlight_scale=1.06, pressed_scale=.93)
    bord = Entity(parent=b, model=_qm(w + .006, h + .006, R + .003), color=color.rgba(CREME[0], CREME[1], CREME[2], .55),
                  scale=((w + .006) / w, (h + .006) / h), z=.01)
    b.bord = bord
    b.ombre = sh
    if b.text_entity:
        b.text_entity.color = tcol
    b.tcol = tcol
    return b


def _triangle():
    return Mesh(vertices=[(-.5, -.4, 0), (.5, -.4, 0), (0, .6, 0)], triangles=[(0, 1, 2)], mode='triangle')


def _poly(pts):
    v = [(x, y, 0) for x, y in pts]
    tri = [(0, i, i + 1) for i in range(1, len(pts) - 1)]
    return Mesh(vertices=v, triangles=tri, mode='triangle')


def _keycap(parent, pos, lettre, s=1.0, z=-.01):
    """petite touche de clavier dessinee (pour les invites)."""
    w = (.024 + .009 * max(0, len(lettre) - 1)) * s
    _quad(parent, (pos[0], pos[1] - .003 * s), (w, .028 * s), color.hex('#b9a98a'), R=.006 * s, z=z + .002)
    _quad(parent, (pos[0], pos[1]), (w, .026 * s), CREME, R=.006 * s, z=z + .001)
    return _txt(parent, lettre, (pos[0], pos[1] + .001 * s), .72 * s, NUIT, origin=(0, 0), z=z), w


def _coeur(parent, pos, s, col):
    e = Entity(parent=parent, position=(pos[0], pos[1], -.01))
    for dx in (-.25, .25):
        _quad(e, (dx * s, .12 * s), (s * .58, s * .58), col, R=s * .29)
    Entity(parent=e, model=_poly([(-.53, .1), (.53, .1), (0, -.52)]), color=col, scale=s)
    return e


def _goutte(parent, pos, s, col):
    e = Entity(parent=parent, position=(pos[0], pos[1], -.01))
    _quad(e, (0, -.12 * s), (s * .7, s * .7), col, R=s * .35)
    Entity(parent=e, model=_poly([(-.33, -.02), (.33, -.02), (0, .5)]), color=col, scale=s)
    return e


def _eclair(parent, pos, s, col):
    return Entity(parent=parent, model=_poly([(.1, .5), (-.3, -.05), (0, -.05), (-.15, -.5), (.32, .1), (.02, .1)]),
                  color=col, scale=s, position=(pos[0], pos[1], -.01))


def _bouteille(parent, pos, s, col):
    e = Entity(parent=parent, position=(pos[0], pos[1], -.01))
    _quad(e, (0, -.1 * s), (s * .5, s * .7), col, R=s * .12)
    _quad(e, (0, .33 * s), (s * .2, s * .3), col, R=s * .05)
    _quad(e, (0, -.08 * s), (s * .5, s * .22), CREME, R=s * .02, z=-.001)
    return e


_TEX = {}


def _icone_tex(p):
    """texture de l'icone du produit (meme dessin que le modele 3D en rayon)."""
    if p.key not in _TEX:
        import boissons as BO
        _TEX[p.key] = Texture(BO.icone(p))
        _TEX[p.key].filtering = 'mipmap'
    return _TEX[p.key]


def euros(v):
    return ('%.2f' % v).replace('.', ',') + ' €'


# ---------------------------------------------------------------------------
#  WIDGETS DES PARAMETRES
# ---------------------------------------------------------------------------
class Slider:
    """curseur : clic ou glisser sur la barre (calcul dans le repere de la barre)."""

    def __init__(self, ui, parent, y, label, key, vmin, vmax, fmt='{:.1f}', step=0.0):
        self.ui, self.key, self.vmin, self.vmax, self.fmt, self.step = ui, key, vmin, vmax, fmt, step
        carte(parent, (0, y), (.98, .062), NUIT2, None, R=.016, ombre=False, alpha=.7, z=.03)
        _txt(parent, label, (-.46, y), .95)
        self.W = .32
        x0 = .02
        _quad(parent, (x0 + self.W / 2, y), (self.W + .008, .024), color.rgba(CREME[0], CREME[1], CREME[2], .5),
              R=.012, z=.01)
        self.bar = Entity(parent=parent, model=_qm(self.W, .018, .009), color=color.hex('#101214'),
                          position=(x0 + self.W / 2, y), scale=(self.W, .018), collider='box')
        self.fill = Entity(parent=parent, model=_qm(self.W, .018, .009), color=JAUNE, origin=(-.5, 0),
                           position=(x0, y, -.01), scale=(self.W / 2, .018))
        self.knob_o = _quad(parent, (x0, y - .004), (.036, .036), ENCRE, R=.018, z=-.015)
        self.knob = _quad(parent, (x0, y), (.034, .034), CREME, R=.017, z=-.02)
        self.x0 = x0
        _quad(parent, (.43, y), (.09, .036), NUIT, R=.018, z=-.005)
        self.val_t = _txt(parent, '', (.43, y), .9, JAUNE, origin=(0, 0), z=-.01)
        self.bar.on_click = self.start
        self.refresh()

    def start(self):
        self.ui.drag = self
        self.drag_to(mouse.x, mouse.y)

    def k(self):
        v = self.ui.cfg[self.key]
        return min(1.0, max(0.0, (v - self.vmin) / (self.vmax - self.vmin)))

    def refresh(self):
        k = self.k()
        self.fill.scale_x = max(.001, self.W * k)
        self.knob.x = self.x0 + self.W * k
        self.knob_o.x = self.knob.x + .002
        v = self.ui.cfg[self.key]
        self.val_t.text = self.fmt.format(v)

    def drag_to(self, mx, my):
        loc = self.bar.get_relative_point(camera.ui, Vec3(mx, my, 0))
        k = min(1.0, max(0.0, loc[0] + .5))
        v = self.vmin + (self.vmax - self.vmin) * k
        if self.step:
            v = round(v / self.step) * self.step
        if isinstance(self.ui.cfg[self.key], int):
            v = int(round(v))
        else:
            v = float(v)
        if v != self.ui.cfg[self.key]:
            self.ui.set(self.key, v, sauver=False)
        self.refresh()


class Toggle:
    """interrupteur a glissiere."""

    def __init__(self, ui, parent, y, label, key, oui='Oui', non='Non'):
        self.ui, self.key, self.oui, self.non = ui, key, oui, non
        carte(parent, (0, y), (.98, .062), NUIT2, None, R=.016, ombre=False, alpha=.7, z=.03)
        _txt(parent, label, (-.46, y), .95)
        self.x = .3
        self.piste = Button(parent=parent, model=_qm(.1, .044, .022), color=NUIT, position=(self.x, y),
                            scale=(.1, .044), highlight_color=NUIT3, on_click=self.flip)
        self.bouton = _quad(parent, (self.x, y), (.036, .036), CREME, R=.018, z=-.02)
        self.etat_t = _txt(parent, '', (self.x + .07, y), .85, LILAS, origin=(-.5, 0))
        self.b = self.piste
        self.refresh()

    def flip(self):
        self.ui.set(self.key, not self.ui.cfg[self.key])
        self.refresh()

    def refresh(self):
        v = self.ui.cfg[self.key]
        self.piste.color = color.hex('#2f9a6a') if v else NUIT
        self.piste.highlight_color = color.hex('#3fb07c') if v else NUIT3
        self.bouton.x = self.x + (.028 if v else -.028)
        self.etat_t.text = self.oui if v else self.non
        self.etat_t.color = MENTHE if v else LILAS


class Choix:
    """bouton qui fait defiler plusieurs options."""

    def __init__(self, ui, parent, y, label, key, options, note=''):
        self.ui, self.key, self.options = ui, key, options
        carte(parent, (0, y), (.98, .062), NUIT2, None, R=.016, ombre=False, alpha=.7, z=.03)
        _txt(parent, label, (-.46, y), .95)
        if note:
            _txt(parent, note, (-.46, y - .021), .6, LILAS)
        self.b = _btn(parent, '...', (.33, y), (.24, .044), self.suivant, tsize=.85)
        self.refresh()

    def suivant(self):
        ks = [k for k, _ in self.options]
        v = self.ui.cfg.get(self.key)
        i = (ks.index(v) + 1) % len(ks) if v in ks else 0
        self.ui.set(self.key, ks[i])
        self.refresh()

    def refresh(self):
        v = self.ui.cfg.get(self.key)
        lab = dict(self.options).get(v, str(v))
        t = getattr(self.b, 'text_entity', None)
        if t is not None:
            t.text = lab
        else:
            try:
                self.b.text = lab
            except Exception:
                pass


# ---------------------------------------------------------------------------
#  INTERFACE
# ---------------------------------------------------------------------------
class Interface:
    def __init__(self, cfg, on_change, on_jouer, on_quitter, on_depart, etats):
        self.cfg = cfg
        self.on_change = on_change
        self.on_jouer = on_jouer
        self.on_quitter = on_quitter
        self.on_depart = on_depart
        self.etats = etats
        self.drag = None
        self.capture = None
        self.capture_t = 0.0
        self.page = None
        self.menu_root = None
        self.retour = 'pause'
        self._gros_t = self._ban_t = 0.0
        self._aspect = None
        self._fps = [0, 0.0]
        self._popups = []
        self._mad_pops = []
        self._toasts = []
        self._vis = dict(pv=0.0, argent=0.0, madness=0.0, inv=0.0, taches=0.0, iv=0.0)
        self.tab = False
        self._ghost = 0.0
        self._vomi_t = 0.0
        self._fig_t = 0.0
        self._hud_on = True
        self._base_y = -.23
        self.taches = {}
        self.bonus_t = None
        self.resume = None          # fonction qui renvoie un resume (pause)
        self.arbre = None           # module competences (pour l'ecran de l'arbre)
        self._build_hud()
        self.appliquer_echelle()

    # ================================================================== HUD
    def _build_hud(self):
        ui = camera.ui
        self.vignette = Entity(parent=ui, model='quad', texture=self._vignette_tex(), z=50,
                               color=color.rgba(1, 1, 1, .9))
        self.tl = Entity(parent=ui)
        self.tr = Entity(parent=ui)
        self.bc = Entity(parent=ui)
        self.bl = Entity(parent=ui)
        self.tc = Entity(parent=ui)
        self.cc = Entity(parent=ui)
        # --- titre du niveau (avec Tab)
        self.g_titre = Entity(parent=self.tl, position=(0, .018))
        self.titre_niv = _txt(self.g_titre, 'Nuit en ville', (0, 0), 1.2, JAUNE, origin=(-.5, 0), font=F_NEON)
        _txt(self.g_titre, 'NIVEAU 1  ·  LA RUE, LA NUIT', (.19, -.002), .78, LILAS, origin=(-.5, 0), font=F_ETIQ)
        # --- carte d'ivresse (toujours visible)
        W = .41
        self.iv_w = W
        self.iv_carte = Entity(parent=self.tl)
        self._iv_carte(.162)
        self.iv_icone_e = _bouteille(self.tl, (.026, -.06), .04, MENTHE)
        self.iv_titre = _txt(self.tl, 'IVRESSE', (.052, -.058), .85, LILAS, origin=(-.5, 0), font=F_ETIQ)
        self.iv_bac = _txt(self.tl, '0,00 g/L', (W - .014, -.058), .8, LILAS, origin=(.5, 0))
        self.iv_nom = _txt(self.tl, '', (.016, -.09), 1.25, MENTHE, origin=(-.5, 0))
        self.ghost_t = _txt(self.tl, '', (W - .1, -.058), .6, color.rgba(1, 1, 1, .6), origin=(.5, 0))
        self.iv_root = Entity(parent=self.tl, position=(.016, -.124))
        self.iv_segs = []
        _quad(self.iv_root, ((W - .032) / 2 - .002, 0), (W - .026, .026), color.hex('#0e1012'), R=.013, z=.01)
        self.rebatir_segments()
        self.iv_ghost = _quad(self.iv_root, (0, 0), (.01, .016), color.rgba(1, 1, 1, .35), R=.006, origin=(-.5, 0),
                              z=-.01)
        self.iv_curseur = Entity(parent=self.iv_root, model=_triangle(), color=CREME, scale=.018,
                                 position=(0, -.02, -.02), rotation_z=180)

        # sous-jauge sur deux lignes : CATEGORIE ............ nom absurde du palier
        #                              [============barre=========]   valeur
        BW = W - .034 - .078
        self._bw = BW

        class _Ligne:
            pass

        def ligne(parent, y, nom, col, icone, x0=.034):
            r = _Ligne()
            r.e = Entity(parent=parent, position=(0, y))
            r.t = _txt(r.e, nom, (x0, .006), .66, col, origin=(-.5, 0), font=F_ETIQ)
            r.nom = _txt(r.e, '', (W - .014, .0065), .64, CREME, origin=(.5, 0))
            r.fond = _quad(r.e, (x0, -.0095), (BW, .008), color.rgba(col[0], col[1], col[2], .16), R=.004, origin=(-.5, 0))
            r.bar = _quad(r.e, (x0, -.0095), (BW, .008), col, R=.004, origin=(-.5, 0), z=-.01)
            r.v = _txt(r.e, '', (W - .014, -.0095), .56, col, origin=(.5, 0))
            r.ic = icone(r.e, (.02, -.001))
            r.nom_base = Vec3(r.nom.scale)
            return r
        self._ligne_h = .036
        jaune = color.hex('#ffe14a')
        self.L_vessie = ligne(self.tl, -.158, 'VESSIE', jaune, lambda p, xy: _goutte(p, xy, .02, jaune))
        vert = color.hex('#9cff6a')
        self.L_nausee = ligne(self.tl, -.194, 'NAUSÉE', vert, lambda p, xy: _quad(p, xy, (.014, .014), vert, R=.007))
        self.L_nausee.e.enabled = False
        # V23 (phase 4, écran épuré) : la carte d'ivresse se range quand tu es à jeun et que rien ne bouge ;
        # elle revient dès que tu bois, que la vessie se remplit ou que la nausée monte (et toujours avec Tab)
        self.g_iv = Entity(parent=self.tl)
        for e_ in (self.iv_carte, self.iv_icone_e, self.iv_titre, self.iv_bac, self.iv_nom, self.ghost_t, self.iv_root,
                   self.L_vessie.e, self.L_nausee.e):
            e_.parent = self.g_iv
        self._iv_actif = False
        # --- carte NICOTINE (separee, n'apparait que si on a fume)
        self.g_nic = Entity(parent=self.tl)
        self.nic_carte = Entity(parent=self.g_nic)
        self._nic_h = 0
        cig = Entity(parent=self.g_nic, position=(.026, -.026, -.02))
        _quad(cig, (0, 0), (.032, .009), CREME, R=.002)
        _quad(cig, (-.013, 0), (.008, .009), color.hex('#e09a4a'), R=.002, z=-.001)
        self.nic_braise = _quad(cig, (.017, 0), (.005, .009), color.hex('#ff5f2e'), R=.002, z=-.001)
        _txt(self.g_nic, 'NICOTINE', (.05, -.026), .85, LILAS, origin=(-.5, 0), font=F_ETIQ)
        self.nic_etat = _txt(self.g_nic, 'Clean', (W - .014, -.026), .82, CIEL, origin=(.5, 0))
        self.nic_root = Entity(parent=self.g_nic, position=(.016, -.054))
        _quad(self.nic_root, ((W - .032) / 2 - .002, 0), (W - .026, .022), color.hex('#0e1012'), R=.011, z=.01)
        self.nic_segs = []
        import competences as _C
        nn = len(_C.ETATS_NIC)
        self._nic_w = (W - .032) / nn
        for i, (x0_, nom_, c_) in enumerate(_C.ETATS_NIC):
            c = color.hex(c_)
            self.nic_segs.append(_quad(self.nic_root, (i * self._nic_w + self._nic_w / 2, 0), (self._nic_w - .004, .013),
                                       color.rgba(c[0], c[1], c[2], .2), R=.005))
        self.nic_curseur = Entity(parent=self.nic_root, model=_triangle(), color=CREME, scale=.015, position=(0, -.017, -.02),
                                  rotation_z=180)
        self.L_conc = ligne(self.g_nic, 0, 'CONCENTRATION', CIEL, lambda p, xy: _eclair(p, xy, .022, CIEL))
        self.L_aura = ligne(self.g_nic, 0, 'AURA', JAUNE, lambda p, xy: _quad(p, xy, (.016, .016), JAUNE, R=.008))
        rosec = color.hex('#ffa0c8')
        self.L_tete = ligne(self.g_nic, 0, 'TÊTE QUI TOURNE', rosec, lambda p, xy: _quad(p, xy, (.014, .014), rosec, R=.002))
        self.L_detente = ligne(self.g_nic, 0, 'DÉTENTE (+ ALCOOL)', TEAL, lambda p, xy: _quad(p, xy, (.014, .014), TEAL, R=.007))
        self.g_nic.enabled = False
        self._nic_on = False
        self._etat_prec = -1
        # --- PV (quand on se fait taper, ou Tab)
        self.g_pv = Entity(parent=self.tl, position=(0, -.235))
        carte(self.g_pv, (0, 0), (W, .054), NUIT, CREME, R=.018, origin=(-.5, 0), z=.05)
        self.pv_coeur = _coeur(self.g_pv, (.025, .001), .028, CORAIL)
        self.PV_W = W - .064
        _quad(self.g_pv, (.05, -.011), (self.PV_W, .012), color.rgba(1, .3, .35, .18), R=.006, origin=(-.5, 0))
        self.pv_trainee = _quad(self.g_pv, (.05, -.011), (self.PV_W, .012), CREME, R=.006, origin=(-.5, 0), z=-.005)
        self.pv_bar = _quad(self.g_pv, (.05, -.011), (self.PV_W, .012), CORAIL, R=.006, origin=(-.5, 0), z=-.01)
        self._pv_tr = 1.0
        self._pv_k = 1.0
        self._pv_tr_t = 0.0
        self.pv_nom = _txt(self.g_pv, "Intact (pour l'instant)", (.05, .009), .7, CREME, origin=(-.5, 0))
        self.pv_nom_base = Vec3(self.pv_nom.scale)
        self.pv_t = _txt(self.g_pv, '100 PV', (W - .014, .009), .7, CORAIL, origin=(.5, 0), font=F_ETIQ)
        # --- argent
        self.g_argent = Entity(parent=self.tl, position=(0, -.287))
        carte(self.g_argent, (0, 0), (W, .044), NUIT, CREME, R=.018, origin=(-.5, 0), z=.05)
        self.piece = _quad(self.g_argent, (.024, 0), (.028, .028), JAUNE, R=.014, z=-.01)
        _quad(self.g_argent, (.024, 0), (.018, .018), color.hex('#e0a82a'), R=.009, z=-.02)
        _txt(self.g_argent, '€', (.024, .001), .62, color.hex('#fff2c8'), origin=(0, 0), z=-.03)
        self.argent_t = _txt(self.g_argent, '', (.048, 0), 1.1, CREME, origin=(-.5, 0))
        self.argent_nom = _txt(self.g_argent, '', (W - .014, 0), .66, JAUNE, origin=(.5, 0))
        self.argent_nom_base = Vec3(self.argent_nom.scale)
        self.morts = _txt(self.g_argent, '', (W - .014, -.011), .56, CORAIL, origin=(.5, 0))
        # --- madness
        self.g_madness = Entity(parent=self.tl, position=(0, -.339))
        carte(self.g_madness, (0, 0), (W, .05), NUIT, CREME, R=.018, origin=(-.5, 0), z=.05)
        _eclair(self.g_madness, (.022, .002), .032, ROSE)
        self.mad_t = _txt(self.g_madness, 'MADNESS  0', (.042, .007), .85, ROSE, origin=(-.5, 0), font=F_ETIQ)
        self.mad_titre = _txt(self.g_madness, 'Citoyen modèle', (W - .014, .007), .72, CREME, origin=(.5, 0))
        _quad(self.g_madness, (.042, -.012), (.355, .006), color.rgba(1, .5, .85, .2), R=.003, origin=(-.5, 0))
        self.mad_bar = _quad(self.g_madness, (.042, -.012), (.001, .006), ROSE, R=.003, origin=(-.5, 0), z=-.01)
        self.mad_W = .355
        # --- astuce Tab
        self.tab_t = Entity(parent=self.tl, position=(0, -.235))
        _keycap(self.tab_t, (.026, 0), 'Tab', .9)
        _txt(self.tab_t, 'tout afficher', (.054, 0), .68, LILAS, origin=(-.5, 0))
        # --- carte des taches (Tab)
        self.g_taches = Entity(parent=self.tr)
        self.carte_titre = None
        # --- bas : inventaire, invite, astuce, discretion
        self.slots = []
        self.g_inv = Entity(parent=self.bc, scale=.74)
        for i in range(10):
            x = 0
            h = Entity(parent=self.g_inv)
            sel = _quad(h, (x, 0), (.094, .094), JAUNE, R=.022, z=.015)
            sel.enabled = False
            carte(h, (x, 0), (.084, .084), NUIT, None, R=.018, alpha=.92)
            chip = Entity(parent=h, model='quad', position=(x, .006, -.01), scale=(.028, .056))
            bande = _quad(h, (x, .006), (.032, .016), color.white, R=.004, z=-.02)
            niv = _quad(h, (x + .034, -.034), (.008, .06), MENTHE, R=.004, origin=(0, -.5), z=-.02)
            num = _txt(h, str((i + 1) % 10), (x - .036, .031), .58, LILAS, origin=(-.5, 0), z=-.02)
            nom = _txt(h, '', (x, -.031), .5, CREME, origin=(0, 0), z=-.02)
            prix = _txt(h, '', (x, .033), .52, CORAIL, origin=(0, 0), z=-.02)
            h.enabled = False
            self.slots.append(dict(h=h, sel=sel, chip=chip, bande=bande, niv=niv, num=num, nom=nom, prix=prix, x=x))
        self.g_prompt = Entity(parent=self.bc, position=(0, .11))
        self._prompt_txt = ''
        self.prompt = self.g_prompt
        self.aides_e = Entity(parent=self.bc, position=(0, .062))
        self._aides_sig = None
        self.astuce_e = Entity(parent=self.bc, position=(0, .165))
        self._astuce = ''
        self.discret_e = Entity(parent=self.bc, position=(0, .234))
        self._discret = ('', None)
        self.discret_bar = _quad(self.bc, (-.12, .208), (.001, .008), CORAIL, R=.004, origin=(-.5, 0))
        self.progres_e = Entity(parent=self.bc, position=(0, .3))
        self.progres_t = _txt(self.progres_e, '', (0, .012), .95, JAUNE, origin=(0, 0))
        _quad(self.progres_e, (0, -.012), (.3, .012), color.rgba(1, 1, 1, .15), R=.006)
        self.progres_bar = _quad(self.progres_e, (-.15, -.012), (.001, .012), JAUNE, R=.006, origin=(-.5, 0), z=-.01)
        self.progres_e.enabled = False
        # --- centre : gros textes, bannieres, figures
        self.gros_t = _ombre_txt(self.cc, '', (0, .27), 2.4, CORAIL, d=.005)
        self.sous_t = _ombre_txt(self.cc, '', (0, .215), 1.0, CREME)
        self.ban_e = Entity(parent=self.cc, position=(0, .135))
        self.ban_ruban2 = _quad(self.ban_e, (.006, -.008), (.7, .1), ENCRE, R=.024, z=.02)
        self.ban_ruban = _quad(self.ban_e, (0, 0), (.7, .1), ROSE, R=.024, z=.01)
        self.ban_petit = _txt(self.ban_e, '', (0, .078), .9, CREME, origin=(0, 0), font=F_ETIQ)
        self.ban_nom = _txt(self.ban_e, '', (0, .004), 2.3, NUIT, origin=(0, 0))
        self.ban_desc = _txt(self.ban_e, '', (0, -.072), 1.05, CREME, origin=(0, 0))
        self.ban_e.enabled = False
        self.figure_t = _ombre_txt(self.cc, '', (0, .33), 1.6, JAUNE, ombre=color.rgba(.9, .35, .1, .9), d=.004)
        self.figure_t.rotation_z = -4
        self.figure_t.ombre.rotation_z = -4
        self.aide_e = Entity(parent=self.bl)
        self.aide = _txt(self.aide_e, '', (.015, .015), .76, LILAS, origin=(-.5, -.5))
        self.fps_t = _txt(ui, '', (0, 0), .85, MENTHE, origin=(.5, .5))
        self.fleche_o = Entity(parent=self.tc, model=_triangle(), color=ENCRE, scale=.04, position=(.002, -.003, 0))
        self.fleche = Entity(parent=self.tc, model=_triangle(), color=JAUNE, scale=.034, position=(0, 0, -.01))
        self.fleche_e = Entity(parent=self.tc, position=(0, -.043))
        self._fleche_lab = ''
        self.fleche.enabled = self.fleche_o.enabled = False
        self.toast_e = Entity(parent=self.tc, position=(0, -.1))
        self.police_t = _ombre_txt(self.tc, '', (0, -.2), 1.05, CORAIL)
        self.mad_root = Entity(parent=self.tr)
        self.viseur = Entity(parent=ui)
        _quad(self.viseur, (0, 0), (.011, .011), ENCRE, R=.0055, z=.01)
        _quad(self.viseur, (0, 0), (.007, .007), CREME, R=.0035)
        self.viseur.enabled = False
        self._layout()

    def _iv_carte(self, h):
        for c in list(self.iv_carte.children):
            destroy(c)
        carte(self.iv_carte, (0, -.03), (self.iv_w, h), NUIT, CREME, R=.02, origin=(-.5, .5), z=.05)
        self._iv_h = h

    def _layout(self):
        a = window.aspect_ratio
        self._aspect = a
        self.vignette.scale = (a + .02, 1.02)
        self.tl.position = (-a / 2 + .028, .46)
        self.tr.position = (a / 2 - .028, .46)
        self.bc.position = (0, -.44)
        self.bl.position = (-a / 2 + .028, -.475)
        self.tc.position = (0, .44)
        self.fps_t.position = (a / 2 - .02, -.44)
        self.mad_root.position = (0, -.47)

    def _vignette_tex(self):
        from PIL import Image
        import numpy as np
        n = 256
        y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
        d = np.sqrt(x * x * .9 + y * y)
        a = np.clip((d - .62) / .75, 0, 1) ** 1.6 * .55
        img = np.zeros((n, n, 4), dtype=np.uint8)
        img[..., 0] = 6
        img[..., 1] = 8
        img[..., 2] = 10
        img[..., 3] = (a * 255).astype(np.uint8)
        return Texture(Image.fromarray(img, 'RGBA'))

    def hud(self, visible):
        self._hud_on = visible
        for e in (self.tl, self.tr, self.bc, self.tc):
            e.enabled = visible
        self._groupes()

    def appliquer_echelle(self):
        s = self.cfg['taille_ui']
        for e in (self.tl, self.tr, self.bc, self.bl, self.tc, self.cc):
            e.scale = s
        self.fps_t.enabled = self.cfg['afficher_fps']
        try:
            window.fps_counter.enabled = False
        except Exception:
            pass

    def montrer(self, k, dur=2.5):
        self._vis[k] = max(self._vis.get(k, 0.0), dur)

    def _groupes(self):
        on = self._hud_on
        t = self.tab
        v = self._vis
        self.g_pv.enabled = on and (t or v['pv'] > 0)
        self.g_argent.enabled = on and (t or v['argent'] > 0)
        self.g_madness.enabled = on and (t or v['madness'] > 0)
        self.g_inv.enabled = on and (t or v['inv'] > 0)
        self.g_taches.enabled = on and t
        self.g_titre.enabled = on and t
        if hasattr(self, 'g_iv'):
            iv_on = on and (t or v['iv'] > 0 or self._iv_actif)
            if self.g_iv.enabled != iv_on:
                self.g_iv.enabled = iv_on
        self.aide_e.enabled = on and t and self.cfg['aide_touches']
        self.tab_t.enabled = on and not t and not (self.g_pv.enabled or self.g_argent.enabled or self.g_madness.enabled)
        y = self._base_y - .002
        self.tab_t.y = self._base_y - .02
        for g, demi in ((self.g_pv, .027), (self.g_argent, .022), (self.g_madness, .025)):
            if g.enabled:
                g.y = y - demi
                y -= 2 * demi + .008

    # ------------------------------------------------------------- taches
    def set_taches(self, taches, bonus_label):
        destroy(self.g_taches)
        self.g_taches = Entity(parent=self.tr)
        self.taches = {}
        n = len(taches)
        h = .07 + n * .038 + .04
        carte(self.g_taches, (0, 0), (.47, h), NUIT, CREME, R=.02, origin=(.5, .5), z=.05)
        self.carte_titre = _txt(self.g_taches, 'Ce soir', (-.45, -.034), 1.2, JAUNE, origin=(-.5, 0), font=F_NEON)
        _txt(self.g_taches, 'NIVEAU 1', (-.02, -.032), .75, LILAS, origin=(.5, 0), font=F_ETIQ)
        y = -.078
        for k, label in taches:
            box = _quad(self.g_taches, (-.435, y), (.022, .022), color.rgba(1, 1, 1, .14), R=.011)
            t = _txt(self.g_taches, label, (-.412, y), .88, CREME)
            self.taches[k] = (box, t)
            y -= .038
        self.bonus_t = _txt(self.g_taches, bonus_label, (-.435, y - .004), .78, LILAS)
        self._groupes()

    def cocher(self, k):
        box, t = self.taches[k]
        box.color = MENTHE
        t.color = MENTHE
        _txt(box.parent, 'ok', (box.x, box.y + .001), .45, NUIT, origin=(0, 0), z=-.01)

    def bonus(self, text, fini=False):
        self.bonus_t.text = text
        self.bonus_t.color = MENTHE if fini else LILAS

    # ------------------------------------------------------------- messages
    def notif(self, text, col=None, dur=3.0):
        """petite carte 'toast' en haut de l'ecran (3 max, elles s'empilent)."""
        for t in self._toasts:
            if t['txt'] == text:
                t['t'] = dur
                return
        col = col or MENTHE
        e = Entity(parent=self.toast_e, scale=.88)
        tx = _txt(e, text, (.006, 0), .9, CREME, origin=(0, 0), z=-.02)
        w = max(.2, tx.width + .06)
        carte(e, (0, 0), (w, .042), NUIT, None, R=.021, alpha=.93)
        _quad(e, (-w / 2 + .016, 0), (.012, .012), col, R=.006, z=-.01)
        self._toasts.insert(0, dict(e=e, t=dur, txt=text, y=.05))
        _pop(e, .6, .3)
        while len(self._toasts) > 2:
            old = self._toasts.pop()
            destroy(old['e'])

    def fondu_noir(self, duree=.45):
        """V29 : « dip to black » : l'écran passe au noir d'un coup puis revient en douceur ; cache les sauts de
        caméra quand le perso est déplacé (videur qui te sort de la file, expulsions...)."""
        try:
            e = Entity(parent=camera.ui, model='quad', color=color.rgba(0, 0, 0, 1.0),
                       scale=(window.aspect_ratio * 1.2 + .2, 1.3), z=-30)
            e.animate_color(color.rgba(0, 0, 0, 0.0), duration=duree, delay=.06, curve=curve.in_out_sine)
            destroy(e, delay=duree + .12)
        except Exception:
            pass

    def morceau(self, titre):
        """le DJ change de morceau (petit message discret)."""
        self.notif('En ce moment : ' + titre, color.hex('#ff7ac8'), 4.0)

    def gros(self, text, sous='', col=None, dur=2.5):
        _set_ombre(self.gros_t, text)
        self.gros_t.color = col or CORAIL
        _set_ombre(self.sous_t, sous)
        dur = min(dur, 3.0)
        self._gros_t = dur
        self._gros_d = dur

    def banniere(self, petit, nom, desc, col):
        """avant : grand ruban au centre. Maintenant : petite etiquette en haut (ecran epure)."""
        self.notif('%s : %s' % (petit.capitalize(), nom), color.hex(col), 2.6)

    def _banniere_ancienne(self, petit, nom, desc, col):
        self.ban_petit.text = petit
        self.ban_nom.text = nom
        self.ban_desc.text = desc
        c = color.hex(col)
        self.ban_ruban.color = c
        lum = c[0] * .3 + c[1] * .59 + c[2] * .11
        self.ban_nom.color = NUIT if lum > .5 else CREME
        w = max(.6, self.ban_nom.width + .14)
        self.ban_ruban.scale_x = w
        self.ban_ruban2.scale_x = w
        self.ban_e.enabled = True
        self._ban_t = 2.8

    def popup_argent(self, delta):
        self.montrer('argent', 2.5)
        t = _txt(self.g_argent, ('+' if delta > 0 else '') + euros(delta), (.22, 0), 1.0,
                 MENTHE if delta > 0 else CORAIL, origin=(-.5, 0), z=-.03)
        self._popups.append([t, 1.4])

    def popup_madness(self, pts, label):
        for p in self._mad_pops:
            if len(p) > 2 and p[2] == label:
                p[3] += 1
                p[4] += pts
                p[1] = 2.4
                _st(p[5], '+%d  %s  ×%d' % (p[4], label, p[3]))
                _pop_base(p[0], Vec3(.86, .86, .86), 1.12, .2)
                return
        e = Entity(parent=self.mad_root, position=(0, -len(self._mad_pops) * .036), scale=.86)
        t = _txt(e, '+%d  %s' % (pts, label), (-.02, 0), .82, CREME, origin=(.5, 0), z=-.02)
        w = t.width + .06
        carte(e, (-w / 2 + .004, 0), (w, .036), color.hex('#3a2416'), ROSE, R=.018, epais=.0025, alpha=.94)
        _pop(e, 1.35, .3)
        _eclair(e, (-w + .02, 0), .02, ROSE)
        self._mad_pops.append([e, 2.4, label, 1, pts, t])
        while len(self._mad_pops) > 3:
            old = self._mad_pops.pop(0)
            destroy(old[0])
        for i, p in enumerate(self._mad_pops):
            p[0].y = -i * .036

    def figure(self, text):
        _set_ombre(self.figure_t, text)
        self._fig_t = 1.6

    def set_progres(self, text, k=0.0):
        if (text or '') != self.progres_t.text:
            self.progres_t.text = text or ''
        self.progres_e.enabled = bool(text)
        if text:
            self.progres_bar.scale_x = max(.001, .3 * k)

    def vomi_jauge(self):
        self._vomi_t = 1.2

    def _pastille(self, holder, text, col_txt, col_fond=None, scale=1.0, key=None):
        """remplace le contenu d'un conteneur par une pastille de texte (avec touche de clavier optionnelle)."""
        for c in list(holder.children):
            destroy(c)
        if not text:
            return
        t = _txt(holder, text, (0, 0), scale, col_txt, origin=(0, 0), z=-.02)
        w = t.width + .05
        if key:
            kw = (.024 + .009 * max(0, len(key) - 1)) * scale * .95
            w += kw + .014
            xk = -w / 2 + .025 + kw / 2 - .004
            _keycap(holder, (xk, 0), key, scale * .95, z=-.03)
            t.x = (kw + .014) / 2
        carte(holder, (0, 0), (w, .044 * scale + .004), col_fond or NUIT, None, R=.022 * scale, alpha=.9)

    def set_prompt(self, text):
        if (text or '') == self._prompt_txt:
            return
        self._prompt_txt = text or ''
        key = None
        t = text or ''
        if t.startswith('['):
            i = t.find(']')
            key, t = t[1:i], t[i + 1:].strip()
        self._pastille(self.g_prompt, t, CREME, NUIT, 1.12, key)
        if t:
            self.g_prompt.scale = 1
            _pop(self.g_prompt, .75, .25)

    def set_aides(self, items):
        """rangee discrete : [touche] action  ·  [touche] action ... (ce que font les touches en ce moment)."""
        sig = tuple(items)
        if sig == self._aides_sig:
            return
        self._aides_sig = sig
        for c in list(self.aides_e.children):
            destroy(c)
        if not items:
            return
        s = .82
        parts = []
        x = 0.0
        for key, lab in items:
            kw = (.024 + .0085 * max(0, len(key) - 1)) * s
            t = _txt(self.aides_e, lab, (0, 0), .74, CREME, origin=(-.5, 0), z=-.02)
            parts.append((key, kw, t, x))
            x += kw + .008 + t.width + .03
        tot = x - .03
        x0 = -tot / 2
        for key, kw, t, xx in parts:
            _keycap(self.aides_e, (x0 + xx + kw / 2, 0), key, s, z=-.03)
            t.x = x0 + xx + kw + .008
        carte(self.aides_e, (0, 0), (tot + .04, .038), NUIT, None, R=.019, alpha=.62, ombre=False)

    def set_astuce(self, text):
        if (text or '') != self._astuce:
            self._astuce = text or ''
            self._pastille(self.astuce_e, text, JAUNE, color.hex('#2b2a20'), .8)

    def set_discret(self, text, col, susp):
        key = (text or '', tuple(round(c, 2) for c in col) if text else None)
        if key != self._discret:
            self._discret = key
            self._pastille(self.discret_e, text, col, NUIT, .9)
        self.discret_bar.enabled = bool(text) and susp > .02
        self.discret_bar.scale_x = max(.001, .24 * min(1.0, susp))

    def set_police(self, text):
        _set_ombre(self.police_t, text or '')

    def set_fleche(self, angle, label):
        if angle is None or not self.cfg['indicateur']:
            self.fleche.enabled = self.fleche_o.enabled = False
            if self._fleche_lab:
                self._fleche_lab = ''
                self._pastille(self.fleche_e, '', JAUNE)
            return
        self.fleche.enabled = self.fleche_o.enabled = True
        self.fleche.rotation_z = angle
        self.fleche_o.rotation_z = angle
        if label != self._fleche_lab:
            self._fleche_lab = label
            self._pastille(self.fleche_e, label, JAUNE, NUIT, .76)

    def rebatir_segments(self):
        """les cases de la jauge d'ivresse (V15 : refaites quand les stades 13-15 sont découverts)."""
        self._iv_sig = None
        from ursina import destroy as _d
        for s in self.iv_segs:
            _d(s)
        self.iv_segs = []
        W = self.iv_w
        n = len(self.etats) - 1
        w = (W - .032) / n
        self._segw = w
        for i in range(n):
            c = color.hex(self.etats[i][3])
            seg = _quad(self.iv_root, (i * w + w / 2, 0), (w - .004, .016), color.rgba(c[0], c[1], c[2], .22), R=.006)
            self.iv_segs.append(seg)

    # ------------------------------------------------------------- jauges
    def set_ivresse(self, bac, etat_i, nausee, dt, a_venir=0.0, vessie=0.0, nausee_nic=0.0):
        n = len(self.etats) - 1
        w = self._segw

        def pos_de(b):
            for i in range(n):
                a0, a1 = self.etats[i][0], self.etats[i + 1][0]
                if b < a1:
                    return i + max(0.0, (b - a0) / (a1 - a0))
            return float(n)
        sig = (round(bac, 3), n)
        recolorer = sig != getattr(self, '_iv_sig', None)       # V16 : on ne repeint que si le taux a changé
        actif = bac >= .02 or vessie >= .35 or nausee > .02 or nausee_nic > .02 or a_venir > .01
        if actif and not self._iv_actif:
            self._vis['iv'] = max(self._vis.get('iv', 0.0), 4.0)     # elle reste un peu à l'écran en revenant
        if self._iv_actif and not actif:
            self._vis['iv'] = max(self._vis.get('iv', 0.0), 3.0)     # et un peu avant de se ranger
        self._iv_actif = actif
        self._iv_sig = sig
        for i in range(n if recolorer else 0):
            a0 = self.etats[i][0]
            a1 = self.etats[i + 1][0]
            c = color.hex(self.etats[i][3])
            if bac >= a1:
                self.iv_segs[i].color = color.rgba(c[0], c[1], c[2], .95)
            elif bac > a0:
                k = (bac - a0) / (a1 - a0)
                self.iv_segs[i].color = color.rgba(c[0], c[1], c[2], .22 + .73 * k)
            else:
                self.iv_segs[i].color = color.rgba(c[0], c[1], c[2], .18)
        pos = pos_de(bac)
        self.iv_curseur.x += (pos * w - self.iv_curseur.x) * min(1.0, dt * 5)
        p1 = pos_de(bac + a_venir)
        self._ghost += ((p1 - pos) - self._ghost) * min(1.0, dt * 4)
        self.iv_ghost.x = pos * w
        self.iv_ghost.scale_x = max(.001, self._ghost * w)
        if self._vomi_t > 0:
            self._vomi_t -= dt
            self.iv_ghost.color = color.rgba(.55, 1, .35, .5 + .5 * abs(math.sin(time.time() * 12)))
        else:
            self.iv_ghost.color = color.rgba(1, 1, 1, .3 + .1 * math.sin(time.time() * 3))
        _st(self.ghost_t, ('+%.2f à venir' % a_venir).replace('.', ',') if a_venir > .02 else '')
        e = self.etats[etat_i]
        _st(self.iv_nom, e[1])
        cc = color.hex(e[3])
        self.iv_nom.color = cc
        for c in self.iv_icone_e.children[:2]:
            c.color = cc
        _st(self.iv_bac, ('%.2f g/L' % bac).replace('.', ','))
        wob = min(1.0, bac / 3.0)
        self.iv_root.rotation_z = math.sin(time.time() * 2.3) * 2.5 * wob
        self.iv_nom.rotation_z = math.sin(time.time() * 1.7 + 1) * 3 * wob
        jaune = color.hex('#ffe14a')
        L = self.L_vessie
        L.bar.scale_x = max(.001, self._bw * min(1.0, vessie))
        if vessie >= .9:
            L.bar.color = color.rgba(jaune[0], jaune[1], jaune[2], .5 + .5 * abs(math.sin(time.time() * 6)))
            _st(L.v, 'URGENT')
            L.ic.scale = 1 + .2 * abs(math.sin(time.time() * 6))
        elif vessie >= .5:
            L.bar.color = jaune
            _st(L.v, 'dispo')
            L.ic.scale = 1
        else:
            L.bar.color = color.rgba(jaune[0], jaune[1], jaune[2], .45)
            _st(L.v, '')
            L.ic.scale = 1
        self._nom_ligne(L, NJ.nom(NJ.VESSIE, vessie))
        show_n = nausee > .12
        self.L_nausee.e.enabled = show_n
        if show_n:
            N = self.L_nausee
            N.bar.scale_x = max(.001, self._bw * min(1.0, nausee))
            pul = .6 + .4 * abs(math.sin(time.time() * (3 + 6 * nausee)))
            N.bar.color = color.rgba(.6, 1, .4, pul)
            part = nausee_nic / max(.01, nausee)
            _st(N.t, 'NAUSÉE' if part < .2 else ('NAUSÉE (ALCOOL + CLOPE)' if part < .8 else 'NAUSÉE (CLOPE)'))
            _st(N.v, 'VOMI !' if nausee > .85 else '')
            self._nom_ligne(N, NJ.nom(NJ.NAUSEE, nausee))
        h = .162 + (self._ligne_h if show_n else 0)
        if abs(h - self._iv_h) > 1e-4:
            self._iv_carte(h)
        if etat_i != self._etat_prec:
            if self._etat_prec >= 0:
                _pop(self.iv_nom, .6, .35)
                if 0 <= etat_i - 1 < len(self.iv_segs):
                    _pop(self.iv_segs[etat_i - 1], .3, .4)
            self._etat_prec = etat_i
        self._y_nic = -.03 - h - .014

    def _nom_ligne(self, L, n_):
        """nom absurde du palier d'une sous-jauge (rebondit quand il change)."""
        if n_ != L.nom.text:
            L.nom.text = n_
            _pop_base(L.nom, L.nom_base)

    def set_nicotine(self, sang, conc, conc_t, tete, aura, detente, etat, dt):
        actif = sang > .01 or conc > .01 or aura > 1 or tete > .02
        self._nic_on = actif or self.tab
        self.g_nic.enabled = self._hud_on and self._nic_on
        if not self.g_nic.enabled:
            self._base_y = getattr(self, '_y_nic', -.23)
            return
        self.g_nic.y = getattr(self, '_y_nic', -.23)
        _st(self.nic_etat, etat[1])
        self.nic_etat.color = color.hex(etat[2])
        self.nic_braise.color = color.hex('#ff5f2e') if sang > .01 else color.hex('#6a6a6a')
        import competences as _C
        nn = len(_C.ETATS_NIC)
        pos = 0.0
        for i, (x0_, nom_, c_) in enumerate(_C.ETATS_NIC):
            x1_ = _C.ETATS_NIC[i + 1][0] if i + 1 < nn else 1.3
            c = color.hex(c_)
            if sang >= x1_:
                self.nic_segs[i].color = color.rgba(c[0], c[1], c[2], .95)
                pos = i + 1
            elif sang >= x0_:
                k = (sang - x0_) / max(1e-4, x1_ - x0_)
                self.nic_segs[i].color = color.rgba(c[0], c[1], c[2], .25 + .7 * k)
                pos = i + k
            else:
                self.nic_segs[i].color = color.rgba(c[0], c[1], c[2], .18)
        self.nic_curseur.x += (min(pos, nn) * self._nic_w - self.nic_curseur.x) * min(1.0, dt * 5)
        y = -.097
        nb = 0
        for L, val, show, txt, table, v_nom in (
                (self.L_conc, conc, conc > .01, '+%d %%  ·  %d s' % (round(conc * 15), max(0, round(conc_t))), NJ.CONCENTRATION, conc),
                (self.L_aura, aura / 100.0, aura > 1, '%d' % round(aura), NJ.AURA, aura),
                (self.L_tete, tete, tete > .03, '', NJ.TETE, tete),
                (self.L_detente, detente / .22, detente > .01, '-%d %%' % round(detente * 100), NJ.DETENTE, detente / .22)):
            show = show and self.tab           # details seulement avec Tab (ecran plus calme)
            L.e.enabled = show
            if show:
                L.e.y = y
                L.bar.scale_x = max(.001, self._bw * min(1.0, val))
                _st(L.v, txt)
                self._nom_ligne(L, NJ.nom(table, v_nom))
                y -= self._ligne_h
                nb += 1
        h = .078 + nb * self._ligne_h
        if abs(h - self._nic_h) > 1e-4:
            for c in list(self.nic_carte.children):
                destroy(c)
            carte(self.nic_carte, (0, -.006), (self.iv_w, h), NUIT, CREME, R=.02, origin=(-.5, .5), z=.05)
            if self._nic_h == 0:
                _pop(self.g_nic, .85, .3)
            self._nic_h = h
        k = 1.0 if self.tab else .8
        self.g_nic.scale = k
        self._base_y = self.g_nic.y - (.006 + h) * k - .012

    def set_substances(self, cartes, dt):
        """une carte par substance active (cannabis, cocaine, taz, LSD, poppers), sous la carte nicotine."""
        if not hasattr(self, '_sub'):
            self._sub = {}
            self.g_sub = Entity(parent=self.tl)
        self.g_sub.enabled = self._hud_on
        W = self.iv_w
        vus = set()
        y = getattr(self, '_base_y', -.23) + .002
        for cle, titre, col, etat, val, txt in cartes:
            vus.add(cle)
            c = self._sub.get(cle)
            cc = color.hex(col)
            if c is None:
                e = Entity(parent=self.g_sub)
                carte(e, (0, 0), (W, .066), NUIT, CREME, R=.018, origin=(-.5, .5), z=.05)
                _quad(e, (.022, -.019), (.016, .016), cc, R=.008, z=-.01)
                _txt(e, titre, (.038, -.019), .8, cc, origin=(-.5, 0), font=F_ETIQ)
                nom = _txt(e, '', (W - .014, -.019), .72, CREME, origin=(.5, 0))
                fond = _quad(e, (.034, -.043), (W - .112, .009), color.rgba(cc[0], cc[1], cc[2], .18), R=.0045,
                             origin=(-.5, 0))
                bar = _quad(e, (.034, -.043), (W - .112, .009), cc, R=.0045, origin=(-.5, 0), z=-.01)
                v = _txt(e, '', (W - .014, -.043), .58, cc, origin=(.5, 0))
                c = dict(e=e, nom=nom, bar=bar, v=v, base=Vec3(nom.scale))
                self._sub[cle] = c
                _pop(e, .8, .3)
            c['e'].y = y
            k = 1.0 if self.tab else .72          # compact sans Tab
            c['e'].scale = k
            c['nom'].enabled = self.tab
            c['v'].enabled = self.tab
            if getattr(c['nom'], 'raw_text', '') != etat:
                c['nom'].text = etat
                _pop_base(c['nom'], c['base'])
            _st(c['v'], txt)
            c['bar'].scale_x = max(.001, (W - .112) * min(1.0, max(0.0, val)))
            y -= .066 * k + (.012 if self.tab else .006)
        for cle in list(self._sub):
            if cle not in vus:
                destroy(self._sub[cle]['e'])
                del self._sub[cle]
        if cartes:
            self._base_y = y + .012 - .014

    def set_pv(self, pv, pvmax, flash):
        k = max(0.0, pv / pvmax)
        if k < self._pv_k - .005:
            self._pv_tr_t = .45
            _pop(self.g_pv, 1.12, .25)
        self._pv_k = k
        self._pv_tr_t -= time.dt
        if self._pv_tr_t <= 0:
            self._pv_tr += (k - self._pv_tr) * min(1.0, time.dt * 4)
        if self._pv_tr < k:
            self._pv_tr = k
        self.pv_trainee.scale_x = max(.001, self.PV_W * self._pv_tr)
        self.pv_bar.scale_x = max(.001, self.PV_W * k)
        _st(self.pv_t, '%d PV' % round(pv))
        n_ = NJ.nom(NJ.PV, k)
        if n_ != self.pv_nom.text:
            self.pv_nom.text = n_
            _pop_base(self.pv_nom, self.pv_nom_base)
        c = CORAIL if k > .3 else color.hex('#ff2a3a')
        if flash > 0:
            c = color.white
        self.pv_bar.color = c
        self.pv_coeur.scale = 1 + .25 * abs(math.sin(time.time() * (3 + 6 * (1 - k))))
        if k < .35:
            self.montrer('pv', .2)

    def set_madness(self, score, titre, prochain, avant):
        aff = getattr(self, '_mad_aff', score)
        aff += (score - aff) * min(1.0, time.dt * 6)
        if abs(score - aff) < 1:
            aff = score
        self._mad_aff = aff
        _st(self.mad_t, 'MADNESS  %s' % '{:,}'.format(int(round(aff))).replace(',', ' '))
        _st(self.mad_titre, titre)
        k = (score - avant) / max(1, prochain - avant) if prochain else 1.0
        self.mad_bar.scale_x = max(.001, self.mad_W * min(1.0, k))

    def set_argent(self, v):
        aff = getattr(self, '_arg_aff', None)
        if aff is None:
            aff = v
        if abs(v - aff) > .004:
            self.montrer('argent', 2.5)
            aff += (v - aff) * min(1.0, time.dt * 7)
            if abs(v - aff) < .01:
                aff = v
        self._arg_aff = aff
        t = euros(aff)
        if t != self.argent_t.text:
            self.argent_t.text = t
        n_ = NJ.nom(NJ.ARGENT, round(v, 2))
        if n_ != self.argent_nom.text:
            self.argent_nom.text = n_
            _pop_base(self.argent_nom, self.argent_nom_base)
        self.argent_nom.y = .008 if self.morts.text else 0

    def set_inventaire(self, items, sel):
        sig = tuple((it.get('nom'), it.get('tag'), round(it.get('fill') or 0, 2)) for it in items) + (sel,)
        if sig == getattr(self, '_inv_sig', None):
            return
        if getattr(self, '_inv_sig', None) is not None:
            self.montrer('inv', 3.0)
        self._inv_sig = sig
        nb = len(items)
        for i, s in enumerate(self.slots):
            it = items[i] if i < len(items) else None
            s['h'].enabled = it is not None
            s['h'].x = (i - (nb - 1) / 2) * .098
            was = s['sel'].enabled
            s['sel'].enabled = bool(i == sel and it)
            if s['sel'].enabled and not was:
                s['sel'].scale = (.094, .094)
                _pop(s['sel'], .7, .3)
            if it is None:
                for k in ('chip', 'bande', 'niv'):
                    s[k].enabled = False
                s['nom'].text = ''
                s['prix'].text = ''
                continue
            s['chip'].enabled = True
            if it.get('prod') is not None:
                s['chip'].texture = _icone_tex(it['prod'])
                s['chip'].color = color.white
                s['chip'].scale = (.028, .056)
                s['bande'].enabled = False
            else:
                s['chip'].texture = None
                s['chip'].color = color.hex(it['c1'])
                s['chip'].scale = (.022, .056)
                s['bande'].enabled = True
                s['bande'].color = color.hex(it['c2'])
            s['nom'].text = it['nom']
            s['prix'].text = it.get('tag', '')
            s['niv'].enabled = it.get('fill') is not None
            if it.get('fill') is not None:
                s['niv'].scale_y = max(.001, .06 * it['fill'])

    # ------------------------------------------------------------- une frame
    def maj(self, dt):
        if window.aspect_ratio != self._aspect:
            self._layout()
        self._fps[0] += 1
        self._fps[1] += time.dt
        if self._fps[1] > .5:
            self.fps_t.text = '%d FPS' % int(self._fps[0] / self._fps[1])
            self._fps = [0, 0.0]
        for k in self._vis:
            self._vis[k] = max(0.0, self._vis[k] - dt)
        self._groupes()
        for i, t in enumerate(list(self._toasts)):
            t['t'] -= dt
            cible = -i * .044
            t['y'] += (cible - t['y']) * min(1.0, dt * 10)
            t['e'].y = t['y']
            if t['t'] < .5:
                t['e'].scale = .9 + .1 * max(0.0, t['t'] * 2)
            if t['t'] <= 0:
                destroy(t['e'])
                self._toasts.remove(t)
        if self._gros_t > 0:
            self._gros_t -= dt
            age = getattr(self, '_gros_d', 2.5) - self._gros_t
            sc = 2.4 * (1 + max(0.0, .3 - age) * .8)
            self.gros_t.scale = sc
            self.gros_t.ombre.scale = sc
            if self._gros_t <= 0:
                _set_ombre(self.gros_t, '')
                _set_ombre(self.sous_t, '')
        if self._ban_t > 0:
            self._ban_t -= dt
            k = 2.8 - self._ban_t
            self.ban_e.scale = .78 * (1.0 + max(0.0, .35 - k) * 1.0)
            self.ban_e.rotation_z = math.sin(k * 3) * 1.5 * max(0.0, 1 - k)
            if self._ban_t <= 0:
                self.ban_e.enabled = False
        for p in list(self._mad_pops):
            p[1] -= dt
            if p[1] <= 0:
                destroy(p[0])
                self._mad_pops.remove(p)
                for i, q in enumerate(self._mad_pops):
                    q[0].y = -i * .036
        if self._fig_t > 0:
            self._fig_t -= dt
            sc = 1.6 * (1 + max(0.0, self._fig_t - 1.7) * 1.2)
            self.figure_t.scale = sc
            self.figure_t.ombre.scale = sc
            if self._fig_t <= 0:
                _set_ombre(self.figure_t, '')
        for p in list(self._popups):
            p[1] -= dt
            p[0].y += dt * .03
            c = p[0].color
            p[0].color = color.rgba(c[0], c[1], c[2], max(0.0, min(1.0, p[1])))
            if p[1] <= 0:
                destroy(p[0])
                self._popups.remove(p)
        if self.drag:
            if held_keys['left mouse']:
                self.drag.drag_to(mouse.x, mouse.y)
            else:
                RG.sauver(self.cfg)
                self.drag = None
        if self.capture:
            self.capture_t += dt

    # ================================================================== MENUS
    @property
    def ouvert(self):
        return self.menu_root is not None

    def fermer(self):
        if self.menu_root:
            destroy(self.menu_root)
        self.menu_root = None
        self.page = None
        self.capture = None
        self.drag = None

    def _panneau(self, w=.95, h=.78, voile=.55, titre=None, sous=None, col_titre=JAUNE, y=0.0):
        self.fermer()
        root = Entity(parent=camera.ui, z=-10)
        Entity(parent=root, model='quad', color=color.rgba(.04, .03, .1, voile), scale=(window.aspect_ratio + .1, 1.1),
               z=1)
        carte(root, (0, y), (w, h), NUIT, CREME, R=.03, epais=.005)
        if titre:
            _ombre_txt(root, titre, (0, y + h / 2 - .062), 2.3, col_titre, font=F_NEON, d=.005)
        if sous:
            _txt(root, sous, (0, y + h / 2 - .118), .82, LILAS, origin=(0, 0), font=F_ETIQ)
        root.scale = self.cfg['taille_ui']
        self.menu_root = root
        _pop(root, .9, .24)
        return root

    # ------------------------------------------------------------- titre
    def titre(self):
        self.fermer()
        root = Entity(parent=camera.ui, z=-10)
        root.scale = self.cfg['taille_ui']
        self.menu_root = root
        self.page = 'titre'
        a = window.aspect_ratio
        Entity(parent=root, model='quad', color=color.rgba(.04, .03, .1, .35), scale=(a + .1, 1.1), z=1)
        logo = Entity(parent=root, position=(0, .25))
        _txt(logo, 'Nuit en ville', (0, 0, .01), 7.5, color.rgba(1, .55, .2, .3), origin=(0, 0), font=F_NEON)
        _ombre_txt(logo, 'Nuit en ville', (0, 0), 7.0, color.hex('#ffd166'), font=F_NEON, d=.008,
                   ombre=color.rgba(.6, .2, .05, .8))
        _txt(root, 'NIVEAU 1   ·   LA RUE, LA NUIT', (0, .13), 1.25, CREME, origin=(0, 0), font=F_ETIQ)
        e = Entity(parent=root, position=(.34, .33), rotation_z=14)
        carte(e, (0, 0), (.12, .052), JAUNE, NUIT, R=.012, epais=.003)
        _txt(e, VERSION_JEU, (0, .002), 1.2, NUIT, origin=(0, 0), font=F_ETIQ, z=-.01)
        import random as _r
        tag = _r.choice(["Ce soir, tout est possible. Surtout le pire.", "Une canette, deux canettes... trois pigeons.",
                         "Le Pakpak est ouvert. Ton avenir, moins.", "Le videur s'appelle Momo. Retiens-le."])
        _txt(root, tag, (0, .085), .95, LILAS, origin=(0, 0))
        jouer = _btn(root, 'Jouer', (0, -.02), (.32, .074), self._jouer_titre, tsize=1.5, style='primaire')

        def anim():
            t = time.time()
            logo.y = .25 + math.sin(t * 1.3) * .008
            logo.rotation_z = math.sin(t * .9) * 1.2
            if not jouer.hovered:
                k = 1 + .025 * math.sin(t * 3)
                jouer.scale = (.32 * k, .074 * k)
        root.update = anim
        _pop(logo, .7, .5)
        _btn(root, 'Paramètres', (0, -.11), (.32, .056), lambda: self.parametres('titre'), tsize=1.05)
        _btn(root, 'Quitter', (0, -.18), (.32, .056), self.on_quitter, tsize=1.05, style='doux')
        carte(root, (0, -.31), (1.0, .1), NUIT, None, R=.02, alpha=.75)
        _txt(root, self._resume_touches(), (0, -.31), .76, LILAS, origin=(0, 0))
        _txt(root, "L'abus d'alcool est dangereux pour la santé, à consommer avec modération.  ·  Fumer tue.",
             (0, -.42), .68, LILAS, origin=(0, 0))

    def _jouer(self):
        self.fermer()
        self.on_jouer()

    def _jouer_titre(self):
        """premier « Jouer » : on choisit d'abord son prénom (il est écrit sur ta carte d'identité)."""
        import papiers
        if papiers.PROFIL['prenom'] is None:
            self.choix_prenom()
            return
        self._jouer()

    def choix_prenom(self):
        import papiers
        root = self._panneau(.9, .56, titre='Ton prénom', sous="C'EST CE QUI EST ÉCRIT SUR TA CARTE D'IDENTITÉ")
        self.page = 'prenom'
        desc = {'Oxollis': 'Prénom rare, héritage d\'un grand-oncle grec (ou d\'un jeu vidéo).',
                'Tonio': 'Le pote de tout le monde. Connu dans tous les kebabs.',
                'Furituus': 'Personne ne sait l\'écrire. Personne ne sait le prononcer.'}
        for i, p in enumerate(papiers.PRENOMS):
            x = (i - 1) * .27
            _btn(root, p, (x, .02), (.24, .09), lambda p=p: self._prenom_ok(p), tsize=1.45,
                 style='primaire' if i == 1 else 'normal')
            _txt(root, desc[p], (x, -.07), .62, LILAS, origin=(0, .5), wordwrap=24)
        _txt(root, 'Clique sur un prénom pour commencer la soirée', (0, -.22), .72, LILAS, origin=(0, 0))

    def mort(self, cause, score, titre, recommencer, quitter):
        """0 PV : écran de fin de soirée."""
        root = self._panneau(.92, .62, voile=.78, titre="T'ES MORT", sous='LA SOIRÉE EST FINIE',
                             col_titre=color.hex('#ff5a5a'))
        self.page = 'mort'
        mouse.locked = False
        _txt(root, cause, (0, .12), 1.15, CREME, origin=(0, 0), wordwrap=40)
        _txt(root, 'Madness : %d  ·  %s' % (score, titre), (0, .03), .85, LILAS, origin=(0, 0), wordwrap=48)
        _txt(root, '100 PV, pas un de plus. Mange, évite les voitures, et ne vole pas les enceintes.', (0, -.05), .7,
             LILAS, origin=(0, 0), wordwrap=56)
        _btn(root, 'Recommencer la soirée', (-.15, -.18), (.38, .07), recommencer, tsize=1.0, style='primaire')
        _btn(root, 'Quitter', (.2, -.18), (.2, .07), quitter, tsize=1.0)

    def _prenom_ok(self, p):
        import papiers
        papiers.choisir_prenom(p)
        self._jouer()

    def montrer_carte(self, tex, a4=False):
        """la carte que tu tends au videur, en gros à l'écran (2,5 s)."""
        old = getattr(self, '_carte_vue', None)
        if old is not None:
            destroy(old)
        e = Entity(parent=camera.ui, position=(.52, .02), z=-20, rotation_z=-6)
        if a4:
            Entity(parent=e, model='quad', texture=tex, scale=(.3, .424))
        else:
            Entity(parent=e, model='quad', color=color.rgba(0, 0, 0, .35), scale=(.43, .275), position=(.008, -.008, .01))
            Entity(parent=e, model='quad', texture=tex, scale=(.42, .265))
        _pop(e, .6, .3)
        e.animate_rotation_z(3, duration=2.2)
        destroy(e, delay=2.6)
        self._carte_vue = e

    def portefeuille(self, cartes, titre, note=''):
        """ce qu'il y a dans tes poches : papiers et clés (touche Papiers)."""
        root = self._panneau(1.2, .78, titre=titre, sous='TES PAPIERS ET TES CLÉS  ·  ÉCHAP POUR FERMER')
        if note:
            _txt(root, note, (0, .22), .8, CORAIL, origin=(0, 0))
        self.page = 'portefeuille'
        if not cartes:
            _txt(root, "Rien. Tu as perdu ta carte quelque part... (en tombant ?)\nSans carte, le videur ne te laissera pas "
                       "entrer. Une fausse, peut-être ?", (0, 0), .9, CREME, origin=(0, 0))
        n = max(1, len(cartes))
        for i, (nom, tex, a4) in enumerate(cartes):
            x = (i - (n - 1) / 2) * (1.05 / n if n > 1 else 0)
            w = min(.42, 1.0 / n - .02)
            if a4 == 'cles':
                Entity(parent=root, model='quad', texture=tex, scale=(w * .7, w * .7), position=(x, .02, -.01))
            elif a4:
                Entity(parent=root, model='quad', texture=tex, scale=(w * .7, w * .99), position=(x, .02, -.01))
            else:
                Entity(parent=root, model='quad', texture=tex, scale=(w, w * .63), position=(x, .03, -.01))
            _txt(root, nom, (x, -.27), .62, CREME, origin=(0, 0), wordwrap=int(28 * w / .42) + 6)
        _btn(root, 'Fermer', (0, -.34), (.2, .045), self._fermer_jeu, style='doux')

    def inventaire(self, zones, sel, on_clic, msg=''):
        """V15 : la touche R. zones = [(cle, nom, description, items, capacité)] ; sel = (cle, i) ou None."""
        root = self._panneau(1.56, .96, voile=.6, titre='Inventaire',
                             sous="CLIC : PRENDRE UN OBJET  ·  PUIS CLIC SUR UNE AUTRE ZONE  ·  ÉCHAP OU %s : FERMER" %
                                  RG.nom_touche(self.cfg['touches'].get('inventaire', ['r'])[0]).upper())
        self.page = 'inventaire'
        y = .27
        T = .094
        cols = {'barre': JAUNE, 'calecon': color.hex('#ff8fd0'), 'poches': color.hex('#9fe0d8')}
        for (cle, nom, desc, items, cap) in zones:
            rangs = (cap + 9) // 10
            hz = rangs * (T + .012) + .05
            ac = cols.get(cle, CREME)
            fond = Button(parent=root, model=_qm(1.46, hz, .02), color=color.rgba(1, 1, 1, .04),
                          highlight_color=color.rgba(1, 1, 1, .09), pressed_color=color.rgba(1, 1, 1, .12),
                          position=(0, y - hz / 2 + .02, .005), scale=(1.46, hz),
                          on_click=_clic(lambda c=cle: on_clic(c, None)))
            fond.highlight_scale = 1.0
            fond.pressed_scale = 1.0
            _txt(root, '%s  %d / %d' % (nom, len(items), cap), (-.71, y + .005), 1.0, ac, origin=(-.5, 0), font=F_ETIQ,
                 z=-.01)
            _txt(root, desc, (.71, y + .005), .62, LILAS, origin=(.5, 0), z=-.01)
            for k in range(cap):
                r_, c_ = divmod(k, 10)
                x = (c_ - 4.5) * (T + .012)
                yy = y - .045 - T / 2 - r_ * (T + .012)
                it = items[k] if k < len(items) else None
                choisi = sel == (cle, k)
                bord = ac if choisi else color.rgba(1, 1, 1, .16)
                _quad(root, (x, yy), (T + .006, T + .006), bord, R=.014, z=-.01)
                if it is None:
                    _quad(root, (x, yy), (T, T), color.rgba(.06, .05, .12, .9), R=.012, z=-.012)
                    continue
                b = Button(parent=root, model=_qm(T, T, .012), color=NUIT3 if not choisi else NUIT2,
                           highlight_color=COL_SURVOL, pressed_color=COL_SURVOL, position=(x, yy, -.014), scale=(T, T),
                           on_click=_clic(lambda c=cle, i=k: on_clic(c, i)))
                b.highlight_scale = 1.05
                if it.get('prod') is not None:
                    Entity(parent=root, model='quad', texture=_icone_tex(it['prod']), position=(x, yy + .01, -.02),
                           scale=(.04, .062))
                else:
                    _quad(root, (x, yy + .01), (.024, .05), color.hex(it.get('c1', '#ffffff')), R=.006, z=-.02)
                _txt(root, it['nom'][:12], (x, yy - .036), .5, CREME, origin=(0, 0), z=-.02)
                if it.get('tag'):
                    _txt(root, it['tag'], (x + T / 2 - .006, yy + T / 2 - .012), .48, JAUNE, origin=(.5, 0), z=-.02)
            y -= hz + .045
        if msg:
            _txt(root, msg, (0, -.43), .8, CREME, origin=(0, 0), z=-.02)

    def _fermer_jeu(self):
        self.fermer()
        self.on_jouer() if getattr(self, 'on_reprendre', None) is None else self.on_reprendre()

    # ------------------------------------------------------------- pause
    def pause(self):
        root = self._panneau(.74, .72, titre='Pause', sous='LA NUIT CONTINUE SANS TOI')
        self.page = 'pause'
        if self.resume:
            r = self.resume()
            carte(root, (0, .14), (.64, .1), NUIT2, None, R=.02, ombre=False)
            _txt(root, r[0], (-.29, .157), .95, color.hex(r[1]), origin=(-.5, 0))
            _txt(root, r[2], (-.29, .122), .74, LILAS, origin=(-.5, 0))
            _txt(root, r[3], (.29, .157), .95, ROSE, origin=(.5, 0))
            _txt(root, r[4], (.29, .122), .74, LILAS, origin=(.5, 0))
        _btn(root, 'Reprendre', (0, .04), (.36, .068), self._jouer, tsize=1.25, style='primaire')
        _btn(root, 'Compétences', (-.095, -.04), (.17, .056), self.competences)
        _btn(root, 'Paramètres', (.095, -.04), (.17, .056), lambda: self.parametres('pause'))
        _btn(root, 'Revenir au départ', (0, -.11), (.36, .056), self._depart, style='doux')
        _btn(root, 'Quitter le jeu', (0, -.18), (.36, .056), self.on_quitter, style='danger')
        _txt(root, 'Échap : reprendre', (0, -.3), .78, LILAS, origin=(0, 0))

    def _depart(self):
        self.on_depart()
        self._jouer()

    # ------------------------------------------------------------- parametres
    def parametres(self, retour='pause', onglet='controles'):
        root = self._panneau(1.14, .9, titre='Paramètres')
        self.page = 'parametres'
        self.retour = retour
        self.onglet = onglet
        self.widgets = []
        tabs = [('controles', 'Contrôles'), ('camera', 'Caméra'), ('affichage', 'Affichage'), ('qualite', 'Qualité'),
                ('son', 'Son'), ('touches', 'Touches')]
        for i, (k, label) in enumerate(tabs):
            _btn(root, label, (-.45 + i * .18, .3), (.17, .05), lambda k=k: self.parametres(retour, k),
                 style='primaire' if k == onglet else 'normal')
        body = Entity(parent=root)
        y = .21
        W = self.widgets
        if onglet == 'controles':
            W.append(Slider(self, body, y, 'Sensibilité de la souris', 'sensibilite', .2, 3.0, '{:.2f}'))
            W.append(Toggle(self, body, y - .075, "Inverser l'axe vertical", 'inverser_y'))
            W.append(Toggle(self, body, y - .15, 'Courir', 'courir_bascule', 'Basculer', 'Maintenir'))
            W.append(Toggle(self, body, y - .225, "Flèche vers l'objectif", 'indicateur'))
            W.append(Toggle(self, body, y - .3, 'Contrôles bourrés assistés (plus facile)', 'controles_assistes'))
            W.append(Choix(self, body, y - .375, 'Durée d\'une nuit (22 h 30 → 6 h)', 'duree_nuit',
                           [('courte', 'Courte (35 min)'), ('normale', 'Normale (55 min)'), ('longue', 'Longue (85 min)')]))
            import sauvegarde as SV
            st = SV.STATS
            _txt(body, 'Progression gardée : %d soirée(s), record de madness %d, %d titre(s)' % (
                st['soirees'], st['record_madness'], len(st['titres'])), (-.46, y - .47), .72, LILAS)
            self._b_effacer = _btn(body, 'Effacer ma progression', (.3, y - .47), (.3, .042), self._effacer_progression,
                                   tsize=.76, style='danger')
            self._effacer_t = 0.0
        elif onglet == 'camera':
            W.append(Slider(self, body, y, 'Champ de vision', 'fov', 55, 100, '{:d}°', step=1))
            W.append(Slider(self, body, y - .075, 'Distance de la caméra', 'distance_camera', 3.0, 16.0, '{:.1f} m'))
            W.append(Toggle(self, body, y - .15, 'Caméra qui se replace derrière', 'camera_auto'))
            W.append(Toggle(self, body, y - .225, 'Tremblements aux chocs', 'tremblements'))
            W.append(Toggle(self, body, y - .3, 'Vue à la première personne (F5)', 'premiere_personne'))
        elif onglet == 'affichage':
            W.append(Toggle(self, body, y, 'Plein écran (F11)', 'plein_ecran'))
            W.append(Toggle(self, body, y - .075, 'Afficher les FPS', 'afficher_fps'))
            W.append(Toggle(self, body, y - .15, "Aide des touches (avec Tab)", 'aide_touches'))
            W.append(Slider(self, body, y - .225, "Taille de l'interface", 'taille_ui', .8, 1.3, '{:.2f}'))
            W.append(Slider(self, body, y - .3, "Effets d'ivresse à l'écran", 'effets_ivresse', 0.0, 1.0, '{:.0%}'))
        elif onglet == 'qualite':
            W.append(Choix(self, body, y, "Limite d'images par seconde", 'limite_fps',
                           [('illimite', 'Illimitée'), ('240', '240 max'), ('144', '144 max'), ('60', '60 max'),
                            ('ecran', 'Synchro écran')], note='La synchro écran complète s\'active au prochain lancement.'))
            W.append(Choix(self, body, y - .075, 'Persos détaillés (mains, cheveux...)', 'detail_persos',
                           [('proche', 'Tout près (8 m)'), ('normal', 'Normal (12 m)'), ('loin', 'Loin (18 m)')],
                           note='Plus près = plus de fps quand il y a du monde.'))
            W.append(Toggle(self, body, y - .15, 'Anticrénelage (bords lisses)', 'fxaa'))
            W.append(Toggle(self, body, y - .225, 'Style BD (traits d\'encre, trame)', 'style_bd'))
        elif onglet == 'son':
            W.append(Slider(self, body, y, 'Musique', 'volume_musique', 0.0, 1.0, '{:.0%}'))
            W.append(Slider(self, body, y - .075, 'Bruitages', 'volume_effets', 0.0, 1.0, '{:.0%}'))
            W.append(Slider(self, body, y - .15, 'Ambiance (rue, foule)', 'volume_ambiance', 0.0, 1.0, '{:.0%}'))
            W.append(Toggle(self, body, y - .225, 'Voix des personnages', 'voix'))
            W.append(Slider(self, body, y - .3, 'Volume des voix', 'volume_voix', 0.0, 1.0, '{:.0%}'))
            _txt(body, _etat_voix(self.cfg), (0, y - .355), .7, JAUNE, origin=(0, 0))      # V28 : où en sont les voix
            _txt(body, 'Ta musique : mets tes MP3 dans le dossier « musique » du jeu,', (0, y - .4), .72, LILAS,
                 origin=(0, 0))
            _txt(body, 'ils passeront dans la boîte (étouffés depuis la rue).', (0, y - .435), .72, LILAS,
                 origin=(0, 0))
        else:
            self._page_touches(body)
        _btn(root, 'Retour', (0, -.39), (.26, .05), self._retour, style='doux')

    def _page_touches(self, body):
        """V16 : deux colonnes (avant, la liste débordait sous le bouton Retour)."""
        self.key_btns = {}
        n_col = (len(RG.ACTIONS) + 1) // 2
        for c in range(2):
            x0 = -.535 + c * .545
            _txt(body, 'ACTION', (x0, .245), .72, LILAS, font=F_ETIQ)
            _txt(body, 'TOUCHE', (x0 + .355, .245), .72, LILAS, origin=(0, 0), font=F_ETIQ)
            _txt(body, 'AUTRE', (x0 + .465, .245), .72, LILAS, origin=(0, 0), font=F_ETIQ)
        for n, (k, label) in enumerate(RG.ACTIONS):
            c, r = n // n_col, n % n_col
            x0 = -.535 + c * .545
            y = .21 - r * .033
            if r % 2 == 0:
                carte(body, (x0 + .262, y), (.53, .03), NUIT2, None, R=.01, ombre=False, alpha=.6, z=.03)
            _txt(body, RG.COURT.get(k, label), (x0 + .008, y), .7)
            for i in range(2):
                b = _btn(body, RG.nom_touche(self.cfg['touches'][k][i]), (x0 + .355 + i * .11, y), (.1, .025),
                         lambda k=k, i=i: self._capturer(k, i), tsize=.62)
                self.key_btns[(k, i)] = b
        y = .21 - n_col * .033 - .02
        _btn(body, 'Réinitialiser les touches', (.3, y), (.34, .034), self._reset_touches, tsize=.76, style='danger')
        _txt(body, 'Clique une touche puis appuie sur la nouvelle  ·  1 à 0 : objets', (-.535, y), .66, LILAS)

    def _effacer_progression(self):
        """deux clics (le second dans les 4 s) : on repart de zéro (l'ancienne sauvegarde est gardée à côté)."""
        import sauvegarde as SV
        if time.time() - getattr(self, '_effacer_t', 0.0) > 4.0:
            self._effacer_t = time.time()
            self._b_effacer.text = 'Sûr ? Re-clique pour tout effacer'
            return
        SV.effacer()
        self._effacer_t = 0.0
        self.notif('Progression effacée : compétences et records repartent de zéro.', CORAIL, 4)
        self.parametres(self.retour, 'controles')

    def _capturer(self, k, i):
        if self.capture:
            self._fin_capture()
        self.capture = (k, i)
        self.capture_t = 0.0
        b = self.key_btns[(k, i)]
        b.text = 'Appuie...'
        b.color = color.hex('#b0603a')

    def _fin_capture(self):
        for (k, i), b in self.key_btns.items():
            b.text = RG.nom_touche(self.cfg['touches'][k][i])
            b.color = NUIT3
            if b.text_entity:
                b.text_entity.color = CREME
        self.capture = None

    def _reset_touches(self):
        RG.reinitialiser_touches(self.cfg)
        RG.sauver(self.cfg)
        self.on_change('touches')
        self._fin_capture()

    def _retour(self):
        if self.retour == 'titre':
            self.titre()
        else:
            self.pause()

    def set(self, key, v, sauver=True):
        self.cfg[key] = v
        if sauver:
            RG.sauver(self.cfg)
        if key in ('taille_ui', 'afficher_fps', 'aide_touches'):
            self.appliquer_echelle()
        self.on_change(key)

    # ------------------------------------------------------------- catalogue
    def catalogue(self, titre, produits, argent, du, on_prendre, on_fermer, note=''):
        self.fermer()
        root = Entity(parent=camera.ui, z=-10)
        root.scale = self.cfg['taille_ui']
        self.menu_root = root
        self.page = 'catalogue'
        self._cat_fermer = on_fermer
        Entity(parent=root, model='quad', color=color.rgba(.04, .03, .1, .4), scale=(window.aspect_ratio + .1, 1.1), z=1)
        W, H = 1.24, .9
        carte(root, (0, 0), (W, H), NUIT, CREME, R=.03, epais=.005)
        # bandeau facon enseigne du Pakpak
        _quad(root, (0, H / 2 - .056), (W - .03, .086), color.hex('#d9433b'), R=.022, z=-.01)
        _quad(root, (0, H / 2 - .1), (W - .07, .005), JAUNE, R=.002, z=-.02)
        _txt(root, titre.upper(), (-W / 2 + .045, H / 2 - .054), 1.6, color.hex('#fff27a'), origin=(-.5, 0),
             font=F_ETIQ, z=-.02)
        p = Entity(parent=root, position=(W / 2 - .17, H / 2 - .056, -.02))
        carte(p, (0, 0), (.25, .046), NUIT, CREME, R=.023, epais=.0025, ombre=False)
        _quad(p, (-.1, 0), (.026, .026), JAUNE, R=.013, z=-.01)
        _txt(p, euros(argent), (-.075, 0), 1.0, CREME, origin=(-.5, 0), z=-.01)
        y_info = H / 2 - .13
        if du > 0:
            _txt(root, 'À payer au comptoir : ' + euros(du), (W / 2 - .045, y_info), .82, CORAIL, origin=(.5, 0))
        if note:
            _txt(root, note, (-W / 2 + .045, y_info), .78, LILAS, origin=(-.5, 0))
        n = len(produits)
        cols = 1 if n <= 6 else 2
        per = (n + cols - 1) // cols
        cw = (W - .06) / cols
        step = min(.068, (H - .29) / max(1, per))
        sk = step / .068
        self._desc_e = Entity(parent=root, position=(-.07, -H / 2 + .075))
        carte(self._desc_e, (0, 0), (W - .2, .05), NUIT2, None, R=.02, ombre=False, alpha=.9)
        self._desc = _txt(self._desc_e, 'Survole un produit pour lire son étiquette.', (0, 0), .82, LILAS,
                          origin=(0, 0), z=-.01)
        for i, pr in enumerate(produits):
            c, r = i // per, i % per
            x0 = -W / 2 + .03 + c * cw
            y = H / 2 - .18 - r * step
            ligne_e = Entity(parent=root)
            carte(ligne_e, (x0 + cw / 2, y), (cw - .02, step - .008), NUIT2, None, R=.016, ombre=False, alpha=.85)
            Entity(parent=ligne_e, model='quad', texture=_icone_tex(pr), scale=(.026 * sk, .052 * sk),
                   position=(x0 + .028, y, -.01))
            _txt(ligne_e, pr.nom, (x0 + .052, y + .011 * sk), .8 if cols == 2 else .92, CREME, z=-.01)
            if pr.manger:
                tags = [("cale l'estomac", MENTHE)]
            elif pr.special == 'paquet':
                tags = [('%d clopes' % pr.cl, LILAS), ('aura +%d' % round(getattr(pr, 'aura', 1) * 10), JAUNE)]
            elif pr.special:
                tags = [('objet', CIEL)]
            else:
                tags = [('%g cl' % pr.cl, LILAS), ((('%g' % pr.degre).replace('.', ',') + ' %'),
                                                    CORAIL if pr.degre >= 15 else (JAUNE if pr.degre >= 6 else MENTHE))]
            tx = x0 + .052
            for (tt, cc) in tags:
                t = _txt(ligne_e, tt, (tx + .009, y - .013 * sk), .6, cc, z=-.02)
                _quad(ligne_e, (tx + t.width / 2 + .009, y - .013 * sk), (t.width + .018, .02), NUIT, R=.01, z=-.01)
                tx += t.width + .026
            px = x0 + cw - .2
            etq = Entity(parent=ligne_e, position=(px, y, -.01), rotation_z=-3 + (i % 3) * 2.5)
            _quad(etq, (0, 0), (.088, .032), JAUNE, R=.008)
            _quad(etq, (-.047, 0), (.012, .012), NUIT2, R=.006, z=-.01)
            _txt(etq, euros(pr.prix), (.005, 0), .8, NUIT, origin=(0, 0), z=-.02)
            b = _btn(ligne_e, 'Prendre', (x0 + cw - .076, y), (.1, step * .58), lambda pr=pr: on_prendre(pr), tsize=.76,
                     style='ok')
            b.on_mouse_enter = lambda pr=pr, etq=etq: (setattr(self._desc, 'text', pr.desc), _pop(etq, 1.25, .25))
            ligne_e.y = -.03
            ligne_e.animate_y(0, duration=.25, delay=.02 + i * .018, curve=curve.out_back)
        _txt(root, "L'abus d'alcool est dangereux pour la santé, à consommer avec modération.  ·  Fumer tue.",
             (0, -H / 2 + .03), .64, LILAS, origin=(0, 0))
        _btn(root, 'Fermer  (Échap)', (W / 2 - .09, -H / 2 + .075), (.15, .042), self._fermer_catalogue, tsize=.78,
             style='doux')
        _pop(root, .9, .24)

    def _fermer_catalogue(self):
        self.fermer()
        if self._cat_fermer:
            self._cat_fermer()

    # ------------------------------------------------------------- dialogues a choix
    def dialogue(self, titre, texte, choix, col='#ffd166', traits=None, bonus=None, attendre=False):
        """V29 : attendre=True : le texte est écrit par parole.py au rythme de la voix, et les choix n'arrivent
        qu'à la fin (montrer_choix) ; Espace ou clic pour aller plus vite."""
        self.fermer()
        root = Entity(parent=camera.ui, z=-10)
        root.scale = self.cfg['taille_ui']
        self.menu_root = root
        self.page = 'dialogue'
        self._choix = choix
        self._dlg_rows = []
        self._dlg_attente = attendre
        if not attendre:
            self.sur_choix = None
        mouse.locked = False
        n = len(choix)
        W = 1.16
        t = Text(parent=root, text=texte, position=(-W / 2 + .045, 0, -.03), scale=.98, color=CREME, origin=(-.5, .5),
                 wordwrap=64)
        self._dlg_txt = t
        lignes = max(1, t.text.count('\n') + 1)
        h_txt = lignes * .031 + .02
        h = .075 + h_txt + n * .047 + .035
        top = -.02
        cy = top - h / 2
        t.y = top - .045
        carte(root, (0, cy), (W, h), NUIT, CREME, R=.03, epais=.005)
        # petite queue de bulle vers la personne (au-dessus)
        Entity(parent=root, model=_poly([(-.045, 0), (.045, 0), (0, .055)]), color=CREME, position=(-.26, top + .003, .009))
        Entity(parent=root, model=_poly([(-.036, 0), (.036, 0), (0, .044)]), color=NUIT, position=(-.26, top - .002, -.001))
        c = color.hex(col)
        tn = _txt(root, titre, (-W / 2 + .062, top), 1.0, NUIT, origin=(-.5, 0), z=-.04)
        _quad(root, (-W / 2 + .045 + (tn.width + .04) / 2, top), (tn.width + .04, .042), c, R=.021, z=-.03)
        x = -W / 2 + .045 + tn.width + .06
        for (tr, tc) in (traits or []):
            tt = _txt(root, tr, (x + .012, top), .7, color.hex(tc), origin=(-.5, 0), z=-.04)
            _quad(root, (x + .012 + tt.width / 2, top), (tt.width + .026, .03), NUIT2, R=.015, z=-.03)
            x += tt.width + .04
        if bonus:
            bt = _txt(root, bonus, (W / 2 - .05, top), .7, CIEL, origin=(.5, 0), z=-.04)
            _quad(root, (W / 2 - .05 - bt.width / 2, top), (bt.width + .03, .03), NUIT2, R=.015, z=-.03)
        y = top - .045 - h_txt - .01
        for i, (label, fn) in enumerate(choix):
            low = label.lower()
            acc = JAUNE
            if any(k in low for k in ('insulter', 'piquer', 'voler', 'glisser discrètement', 'sais pas qui')):
                acc = CORAIL
            elif any(k in low for k in ('câlin', 'poème', 'philosoph', 'raconter', 'amitié')):
                acc = ROSE
            elif any(k in low for k in ('partir', 'laisse tomber', 'tant pis', 'rien, je')):
                acc = LILAS
            elif any(k in low for k in ('offrir', 'rendre', 'merci', 'payer')):
                acc = MENTHE
            row = Entity(parent=root, position=(-.05, y))
            b = _btn(row, label, (0, 0), (W - .07, .04), lambda fn=fn, lab=label: self._choisir(fn, lab), tsize=.9,
                     col=NUIT2)
            if b.text_entity:
                b.text_entity.origin = (-.5, 0)
                b.text_entity.x = -.44
            _quad(row, (-W / 2 + .066, 0), (.028, .028), acc, R=.014, z=-.03)
            _txt(row, str(i + 1), (-W / 2 + .066, .001), .72, NUIT, origin=(0, 0), z=-.04)
            self._dlg_rows.append(row)
            if attendre:
                row.enabled = False
            else:
                row.animate_x(0, duration=.25, delay=.04 + i * .035, curve=curve.out_back)
            y -= .047
        self._dlg_aide = _txt(root, ('Espace : passer   ·   Échap : partir' if attendre else
                                     '1 - %d  ou clic   ·   Échap : partir' % n),
                              (W / 2 - .04, cy - h / 2 + .018), .6, LILAS, origin=(.5, 0), z=-.03)
        _pop(root, .92, .22)

    def montrer_choix(self):
        """V29 : le PNJ a fini sa phrase : les réponses arrivent."""
        if self.page != 'dialogue' or not getattr(self, '_dlg_attente', False):
            return
        self._dlg_attente = False
        for i, row in enumerate(getattr(self, '_dlg_rows', [])):
            try:
                row.enabled = True
                row.x = -.05
                row.animate_x(0, duration=.22, delay=.02 + i * .03, curve=curve.out_back)
            except Exception:
                pass
        try:
            self._dlg_aide.text = '1 - %d  ou clic   ·   Échap : partir' % len(self._choix)
        except Exception:
            pass

    def _choisir(self, fn, label=None):
        cb = getattr(self, 'sur_choix', None)
        if cb is not None:
            try:
                cb(label)                 # V29 : notre perso dit sa réplique (et coupe la parole au PNJ)
            except Exception:
                pass
        fn()

    # ------------------------------------------------------------- arbre de competences
    def competences(self, page=None):
        A = self.arbre
        if page is not None:
            self._comp_page = page
        pg = getattr(self, '_comp_page', 0)
        tous = A.ARBRES if A is not None else []
        npg = max(1, (len(tous) + 3) // 4)                 # V15 : 4 arbres par page (alcool, nicotine, cannabis...)
        pg = max(0, min(npg - 1, pg))
        self._comp_page = pg
        arbres = tous[pg * 4:pg * 4 + 4]
        na = len(arbres) if A is not None else 2
        ks = 1.0 if na <= 2 else (.8 if na == 3 else .64)    # 3-4 arbres : tout un peu plus petit pour tenir
        sp = .66 if na <= 2 else (.56 if na == 3 else .45)
        WP = 1.36 if na <= 2 else (1.74 if na == 3 else 1.86)
        self._ks = ks
        root = self._panneau(WP, .92, voile=.62, titre='Compétences',
                             sous=None if npg > 1 else 'TES EXPÉRIENCES TE RENDENT (UN PEU) MEILLEUR')
        self.page = 'competences'
        if A is None:
            return
        self._cn, self._cl, self._parts, self._pts_t = {}, [], [], {}
        if npg > 1:
            for k in range(npg):
                noms = ' · '.join(a['nom'] for a in tous[k * 4:k * 4 + 4])
                pts = sum(A.PTS[a['cle']]['pts'] for a in tous[k * 4:k * 4 + 4])
                lab = noms + ('  (+%d)' % pts if pts else '')
                _btn(root, lab, ((k - (npg - 1) / 2) * .78, .335), (.74, .036), (lambda k=k: self.competences(k)),
                     tsize=.62, style='primaire' if k == pg else 'doux')
        for col_i, arbre in enumerate(arbres):
            x0 = (col_i - (na - 1) / 2) * sp
            ac = color.hex(arbre['col'])
            band = Entity(parent=root, position=(x0, .262), scale=ks)
            carte(band, (0, 0), (.62, .072), ac, None, R=.022, ombre=True, alpha=1)
            band.nom_t = _txt(band, arbre['nom'].upper(), (-.29, .006), 1.35, NUIT, origin=(-.5, 0), font=F_ETIQ, z=-.01)
            pil = Entity(parent=band, position=(.2, .006, -.01))
            self._pts_t[arbre['cle']] = (pil, arbre)
            self._maj_pts(arbre['cle'])
            info = A.PTS[arbre['cle']]
            k = info['xp'] / max(1, A.xp_niveau(info['niv']))
            _quad(band, (0, -.024), (.58, .008), color.rgba(0, 0, 0, .3), R=.004, z=-.01)
            xpb = _quad(band, (-.29, -.024), (.58, .008), NUIT, R=.004, origin=(-.5, 0), z=-.02)
            xpb.scale_x = .001
            xpb.animate_scale_x(max(.001, .58 * min(1, k)), duration=.6, delay=.15, curve=curve.out_cubic)
            pos = {}
            for node in arbre['noeuds']:
                pos[node['id']] = (x0 + (node['col'] - 1) * .205 * ks, .262 - (.107 + node['ligne'] * .145) * ks)
            # traits entre les competences (fond + remplissage colore)
            for node in arbre['noeuds']:
                for req in node.get('req', []):
                    (ax_, ay_), (bx_, by_) = pos[req], pos[node['id']]
                    ln = math.hypot(bx_ - ax_, by_ - ay_)
                    ang = math.degrees(math.atan2(by_ - ay_, bx_ - ax_))
                    Entity(parent=root, model='quad', color=color.rgba(0, 0, 0, .5), position=((ax_ + bx_) / 2, (ay_ + by_) / 2, -.004),
                           scale=(ln, .013), rotation_z=-ang)
                    fill = Entity(parent=root, model='quad', color=ac, origin=(-.5, 0), position=(ax_, ay_, -.006),
                                  scale=(.001, .007), rotation_z=-ang)
                    if A.rang(req) > 0:
                        fill.animate_scale_x(ln, duration=.45, delay=.2, curve=curve.out_cubic)
                    self._cl.append((req, node['id'], fill, ln))
            for n_i, node in enumerate(arbre['noeuds']):
                self._noeud(root, node, pos[node['id']], ac, delay=.05 + n_i * .03 + col_i * .1)
        self._comp_desc_e = Entity(parent=root, position=(0, -.355))
        carte(self._comp_desc_e, (0, 0), (WP - .1, .064), NUIT2, None, R=.022, ombre=False, alpha=.92)
        self._comp_desc = _txt(self._comp_desc_e, "Survole une compétence. Tu gagnes des points en expérimentant (boire, "
                                                  "fumer...). Jamais invincible : les effets baissent, sans jamais "
                                                  "disparaître.", (0, 0), .7, LILAS, origin=(0, 0), z=-.01, wordwrap=112)
        _btn(root, 'Retour', (0, -.42), (.22, .042), self.pause, style='doux')
        root.update = self._comp_anim

    def _maj_pts(self, cle):
        pil, arbre = self._pts_t[cle]
        for c in list(pil.children):
            destroy(c)
        info = self.arbre.PTS[cle]
        txt = 'Niv. %d  ·  %d point%s' % (info['niv'], info['pts'], 's' if info['pts'] > 1 else '')
        t = _txt(pil, txt, (0, 0), .78, CREME if info['pts'] else LILAS, origin=(0, 0), z=-.02)
        _quad(pil, (0, 0), (t.width + .03, .034), NUIT, R=.017, z=-.01)
        # titre absurde du niveau, juste sous le nom de l'arbre
        if getattr(pil, 'titre_niv', None):
            destroy(pil.titre_niv)
        band = pil.parent
        x_ = pil.x - (t.width + .03) / 2 - .014
        pil.titre_niv = _txt(band, '« %s »' % NJ.titre_niveau(cle, info['niv']), (x_, .005), .72, NUIT,
                             origin=(.5, 0), z=-.012)

    def _noeud(self, root, node, p, ac, delay=0.0):
        A = self.arbre
        old = self._cn.get(node['id'])
        if old:
            destroy(old['e'])
        e = Entity(parent=root, position=(p[0], p[1], -.03), scale=getattr(self, '_ks', 1.0))
        r = A.rang(node['id'])
        dispo = A.peut(node['id'])
        plein = r >= node['max']
        verrou = bool(node.get('req')) and not all(A.rang(q) for q in node['req'])
        glow = _quad(e, (0, 0), (.205, .13), color.rgba(ac[0], ac[1], ac[2], .35), R=.03, z=.022)
        glow.enabled = dispo
        fond = ac if plein else (NUIT3 if r else NUIT2)
        bord = CREME if (dispo or r) else color.rgba(.5, .5, .5, 1)
        card = carte(e, (0, 0), (.18, .108), fond, bord, R=.02, epais=.003, alpha=1 if not verrou else .75)
        tcol = NUIT if plein else (CREME if not verrou else LILAS)
        _txt(e, node['nom'], (0, .03), .76, tcol, origin=(0, 0), z=-.01)
        dots = []
        for d in range(node['max']):
            cc = (NUIT if plein else ac) if d < r else color.rgba(1, 1, 1, .18)
            dots.append(_quad(e, (-(node['max'] - 1) * .013 + d * .026, .004), (.018, .018), cc, R=.009, z=-.01))
        if verrou:
            cad = Entity(parent=e, position=(0, -.03, -.02))
            _quad(cad, (0, -.003), (.022, .016), LILAS, R=.003)
            _quad(cad, (0, .009), (.014, .014), color.rgba(0, 0, 0, 0), R=.007)
            Entity(parent=cad, model=_qm(.016, .014, .007), color=LILAS, position=(0, .008, .001), scale=(.016, .014))
            Entity(parent=cad, model=_qm(.008, .008, .004), color=fond, position=(0, .007, -.001), scale=(.008, .008))
        elif dispo:
            b = _btn(e, '+ 1 point', (0, -.03), (.1, .026), lambda i=node['id']: self._ameliorer(i), tsize=.6,
                     style='primaire')
            b.z = -.03
            b.on_mouse_enter = lambda node=node: self._desc_comp(node)
        else:
            _txt(e, 'MAX' if plein else 'il faut 1 point', (0, -.03), .58, NUIT if plein else LILAS, origin=(0, 0), z=-.02)
        zone = Button(parent=e, model=_qm(.18, .108, .02), color=color.rgba(0, 0, 0, 0), position=(0, 0, -.015),
                      scale=(.18, .108), highlight_color=color.rgba(1, 1, 1, .06))
        zone.on_mouse_enter = lambda node=node: self._desc_comp(node)
        if dispo:
            zone.on_click = lambda i=node['id']: self._ameliorer(i)
        self._cn[node['id']] = dict(e=e, glow=glow, dots=dots, p=p, ac=ac, node=node, dispo=dispo)
        if delay is not None:
            _pop(e, .5, .35, delay=delay)

    def _comp_anim(self):
        t = time.time()
        for i, n in self._cn.items():
            if n['dispo']:
                k = .5 + .5 * math.sin(t * 4 + n['p'][0] * 7)
                n['glow'].scale = (.205 + .02 * k, .13 + .02 * k)
                c = n['ac']
                n['glow'].color = color.rgba(c[0], c[1], c[2], .2 + .3 * k)
        dt = time.dt
        for prt in list(self._parts):
            e, vx, vy, vie = prt
            prt[3] -= dt
            prt[2] -= dt * .9
            e.x += vx * dt
            e.y += prt[2] * dt
            e.rotation_z += 400 * dt
            e.scale *= (1 - dt * 1.5)
            if prt[3] <= 0:
                destroy(e)
                self._parts.remove(prt)

    def _gerbe(self, p, ac):
        import random as _r
        for k in range(16):
            a = _r.uniform(0, 6.283)
            sp = _r.uniform(.25, .6)
            col = ac if k % 3 else CREME
            e = _quad(self.menu_root, (p[0], p[1]), (.012, .012), col, R=.002, z=-.08)
            self._parts.append([e, math.cos(a) * sp, math.sin(a) * sp + .2, _r.uniform(.5, .9)])
        t = _ombre_txt(self.menu_root, '+1', (p[0], p[1] + .07), 1.6, JAUNE, d=.003)
        t.z = -.09
        t.ombre.z = -.085
        t.animate_y(t.y + .07, duration=.8, curve=curve.out_cubic)
        t.ombre.animate_y(t.ombre.y + .07, duration=.8, curve=curve.out_cubic)
        destroy(t, delay=.8)
        destroy(t.ombre, delay=.8)

    def _desc_comp(self, node):
        r = self.arbre.rang(node['id'])
        self._comp_desc.text = '%s  (%d/%d) : %s' % (node['nom'], r, node['max'], node['desc'])
        self._comp_desc.color = CREME

    def _ameliorer(self, i):
        A = self.arbre
        avant = {k: A.peut(k) for k in self._cn}
        if not A.ameliorer(i):
            return
        n = self._cn[i]
        root = self.menu_root
        self._noeud(root, n['node'], n['p'], n['ac'], delay=None)
        _pop(self._cn[i]['e'], 1.3, .4)
        r = A.rang(i)
        if 0 <= r - 1 < len(self._cn[i]['dots']):
            _pop(self._cn[i]['dots'][r - 1], .2, .45)
        self._gerbe(n['p'], n['ac'])
        # les traits vers les competences suivantes se remplissent
        for (req, nid, fill, ln) in self._cl:
            if req == i and r == 1:
                fill.animate_scale_x(ln, duration=.5, curve=curve.out_cubic)
        # les autres noeuds dont l'etat change (disponible / plus de points)
        for k, m in list(self._cn.items()):
            if k != i and A.peut(k) != avant.get(k):
                self._noeud(root, m['node'], m['p'], m['ac'], delay=None)
                if A.peut(k):
                    _pop(self._cn[k]['e'], .7, .4, delay=.15)
        cle = A.ARBRE_DE[i]
        self._maj_pts(cle)
        _pop(self._pts_t[cle][0], 1.4, .35)
        self._desc_comp(n['node'])

    # ------------------------------------------------------------- touches
    def input(self, key):
        """renvoie True si la touche a ete consommee par le menu."""
        if self.capture:
            if self.capture_t < .2:
                return True
            if key.endswith(' up') and key not in ('scroll up',):
                return True
            if key in ('scroll up', 'scroll down'):
                return True
            if key == 'escape':
                self._fin_capture()
                return True
            k = key[:-5] if key.endswith(' down') else key
            if k in ('left mouse', 'right mouse', 'middle mouse') or not key.endswith(' down'):
                act, i = self.capture
                for a in self.cfg['touches']:
                    for j in range(2):
                        if self.cfg['touches'][a][j] == k and (a, j) != (act, i):
                            self.cfg['touches'][a][j] = ''
                self.cfg['touches'][act][i] = k
                RG.sauver(self.cfg)
                self.on_change('touches')
                self._fin_capture()
                return True
            return True
        if self.ouvert and self.page == 'dialogue':
            if key == 'escape':
                self._choisir(self._choix[-1][1])
            elif getattr(self, '_dlg_attente', False):
                # V29 : il parle encore : Espace, clic ou un chiffre font aller plus vite (sans choisir)
                if key in ('space', 'left mouse down', 'enter') or (len(key) == 1 and key.isdigit()):
                    try:
                        import parole
                        parole.passer()
                    except Exception:
                        self.montrer_choix()
            elif len(key) == 1 and key.isdigit() and 1 <= int(key) <= len(self._choix):
                self._choisir(self._choix[int(key) - 1][1], self._choix[int(key) - 1][0])
            return True
        if self.ouvert and self.page == 'inventaire' and key == self.cfg['touches'].get('inventaire', ['r', ''])[0]:
            self._fermer_jeu()
            return True
        if self.ouvert:
            if key == 'escape':
                if self.page == 'parametres':
                    self._retour()
                elif self.page == 'pause':
                    self._jouer()
                elif self.page == 'competences':
                    self.pause()
                elif self.page == 'catalogue':
                    self._fermer_catalogue()
                elif self.page in ('portefeuille', 'inventaire'):
                    self._fermer_jeu()
                elif self.page == 'prenom':
                    self.titre()
                return True
            return True
        return False

    def _resume_touches(self):
        t = self.cfg['touches']
        n = RG.nom_touche
        move = '/'.join(n(t[a][0]) for a in ('avancer', 'gauche', 'reculer', 'droite'))
        return ('%s : bouger   ·   %s : sauter   ·   %s : courir   ·   %s : interagir\n'
                '%s : utiliser l\'objet   ·   %s : frapper   ·   %s : pousser   ·   Tab : infos' %
                (move, n(t['sauter'][0]), n(t['courir'][0]), n(t['interagir'][0]), n(t['boire'][0]),
                 n(t['frapper'][0]), n(t['pousser'][0])))

    def maj_aide(self):
        n = lambda a: RG.nom_touche(self.cfg['touches'].get(a, [''])[0])
        move = '/'.join(n(a) for a in ('avancer', 'gauche', 'reculer', 'droite'))
        lignes = [
            ('BOUGER', '%s bouger  ·  %s courir  ·  %s sauter' % (move, n('courir'), n('sauter'))),
            ('AGIR', '%s interagir  ·  %s utiliser l\'objet (maintenir : cul sec)  ·  %s / %s changer d\'objet  ·  %s lancer'
             % (n('interagir'), n('boire'), n('objet_precedent'), n('objet_suivant'), n('lancer'))),
            ('OBJETS', '%s inventaire  ·  %s mains vides  ·  %s téléphone  ·  %s papiers' % (
                n('inventaire'), n('mains_vides'), n('telephone'), n('papiers'))),
            ('BASTON', '%s frapper  ·  %s pousser  ·  %s crier / klaxon' % (n('frapper'), n('pousser'), n('crier'))),
            ('SOIRÉE', '%s danser  ·  %s pisser  ·  %s caleçon  ·  %s tomber  ·  %s rouler  ·  %s délire' % (
                n('danser'), n('pisser'), n('cacher'), n('tomber'), n('rouler'), n('delire'))),
            ('MENUS', '%s compétences  ·  %s vue  ·  F3 performances  ·  F11 plein écran  ·  Échap pause' % (
                n('competences'), n('vue'))),
        ]
        self.aide.text = '\n'.join('%-7s %s' % l for l in lignes)
        for c in list(self.aide_e.children):
            if c is not self.aide:
                destroy(c)
        w, h = self.aide.width + .03, self.aide.height + .02
        carte(self.aide_e, (0, 0), (w, h), NUIT, None, R=.016, origin=(-.5, -.5), alpha=.85, z=.02)
