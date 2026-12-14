# -*- coding: utf-8 -*-
"""
DECOR - construction de la carte (meme plan que la version d'origine, nouveau style).

x = est/ouest, z = nord/sud. La route est au nord (z 42..54), la rue pietonne au
centre, la boite de nuit "Le Velours" a l'ouest, le Pakpak a l'est, le parc au sud-est.
"""
import math
import random
import numpy as np
from ursina import Entity, Text, scene, Vec3
import formes as F
from formes import MB, rgb, dark, mix, rot, rot_x, rot_y
import rendu as RD

rnd = random.Random(7)

# ---------------------------------------------------------------------------
#  PALETTE (restreinte : bleus nuit, lilas, rose poudre, jaune lampion)
# ---------------------------------------------------------------------------
PAL = dict(
    sol='#6a655d', trottoir='#7a746a', pave='#827b70', pave2='#787167', joint='#524d47',
    bordure='#b5ac9d', asphalte='#383a3d', asphalte2='#303235', ligne='#efe4c8',
    herbe='#4f8f67', herbe2='#468360', herbe3='#5a9c70', allee='#b09a80', pierre='#a8a092',
    creme='#f0e3c9', toit='#4d5760', metal='#3b4045', bois='#a06e4c', bois2='#8a5c3e',
    vitre='#1d2930', lampe='#ffe2a6', feuille1='#3f7d57', feuille2='#4d9163', feuille3='#5ca86f',
    tronc='#7a5a48',
)
VITRES = ['#ffd27a', '#ffc35e', '#ffe2a8', '#ffb562', '#ffd27a', '#ffcb70', '#9fd0ff', '#ffe9c2']
ACCENTS = ['#e8735a', '#3fa7a0', '#e0b045', '#8e5a9b', '#6fa8dc', '#e48aa8', '#4f7a4f']

W = MB(ao=True)     # decor eclaire (un seul gros mesh)
G = MB()            # lumineux
SOLIDS = []         # [x0, x1, z0, z1, actif, haut]
CAM_BOXES = []      # [x0, y0, z0, x1, y1, z1, tag]
CIRCLES = []        # (x, z, r, haut)
BANCS = []
DATA = {}           # tout ce dont le jeu a besoin ensuite


def solid(x0, x1, z0, z1, haut=3.0):
    s = [min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), True, haut]
    SOLIDS.append(s)
    return s


def cam(x0, y0, z0, x1, y1, z1, tag=None):
    CAM_BOXES.append([x0, y0, z0, x1, y1, z1, tag])


def bloc(x0, x1, y0, y1, z0, z1, col, r=0.0, mb=None, solide=True, camera=True, tag=None):
    mb = mb or W
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = (x1 - x0, y1 - y0, z1 - z0)
    if r > 0:
        mb.rbox(c, s, r, col)
    else:
        mb.box(c, s, col)
    out = None
    if solide and y0 < 1.6:
        out = solid(x0, x1, z0, z1, y1)
    if camera:
        cam(x0, y0, z0, x1, y1, z1, tag)
    return out


def enseigne(text, pos, rot_y_, scale, col='#ffffff', police=None, halo=False):
    kw = dict(font=police) if police else {}
    t = Text(parent=scene, text=text, position=pos, rotation_y=rot_y_, scale=scale, origin=(0, 0),
             color=F_col(col), double_sided=True, **kw)
    if halo:
        from ursina import color as _c
        r, g, b = rgb(col)
        a = math.radians(rot_y_)
        back = (-math.sin(a) * .015, 0, -math.cos(a) * .015)
        h = Text(parent=scene, text=text, position=(pos[0] + back[0], pos[1], pos[2] + back[2]), rotation_y=rot_y_,
                 scale=scale * 1.06, origin=(0, 0), color=_c.rgba(r, g, b, .3), double_sided=True, **kw)
    return t


def F_col(c):
    from ursina import color as _c
    r, g, b = rgb(c)
    return _c.rgba(r, g, b, 1)


# ---------------------------------------------------------------------------
#  FACADES : repere local (u le long du mur, y vers le haut, out vers l'exterieur)
# ---------------------------------------------------------------------------
_FA = {
    'S': ((1, 0, 0), (0, 0, -1)),
    'N': ((1, 0, 0), (0, 0, 1)),
    'W': ((0, 0, 1), (-1, 0, 0)),
    'E': ((0, 0, 1), (1, 0, 0)),
}
_TEXT_ROT = {'S': 0, 'N': 180, 'W': 90, 'E': -90}


class Fa:
    def __init__(self, face, fixed):
        U, OUT = _FA[face]
        self.face = face
        self.M = np.column_stack([U, (0, 1, 0), OUT]).astype(np.float64)
        if face in 'SN':
            self.O = np.array([0, 0, fixed], dtype=np.float64)
        else:
            self.O = np.array([fixed, 0, 0], dtype=np.float64)
        self.text_rot = _TEXT_ROT[face]

    def p(self, u, y, out):
        return self.O + self.M @ np.array([u, y, out])

    def box(self, mb, u, y, out, su, sy, so, col, r=0.0, tilt=0.0):
        M = self.M if tilt == 0 else self.M @ rot_x(tilt)
        c = self.p(u, y, out)
        if r > 0:
            mb.rbox(c, (su, sy, so), r, col, M)
        else:
            mb.box(c, (su, sy, so), col, M)

    def ell(self, mb, u, y, out, radii, col, seg=10, rings=6):
        mb.ell(self.p(u, y, out), radii, col, self.M, seg, rings)

    def text(self, txt, u, y, out, scale, col, police=None, halo=False):
        return enseigne(txt, tuple(self.p(u, y, out)), self.text_rot, scale, col, police, halo)

    def disc(self, mb, u, y, out, r, col, seg=20, r_in=0.0):
        mb.disc(self.p(u, y, out), r, col, seg, M=self.M @ rot_x(90), r_in=r_in)

    def poly(self, mb, pts, out, col):
        V, N = [], []
        cu = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        n = self.M @ np.array([0, 0, 1.0])
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            V += [self.p(cu, cy, out), self.p(a[0], a[1], out), self.p(b[0], b[1], out)]
            N += [n] * 3
        mb.add(V, N, col)


def fenetre(fa, u, y, trim, lit_p=.5, volet=None, w=1.15, h=1.55, balcon=False, rideau=True):
    lit = rnd.random() < lit_p
    fa.box(W, u, y, .04, w + .26, h + .26, .12, trim)
    if lit:
        col = rnd.choice(VITRES)
        fa.box(G, u, y, .105, w, h, .03, col)
        if rideau and rnd.random() < .5:
            side = rnd.choice((-1, 1))
            fa.box(G, u + side * w * .3, y, .122, w * .36, h, .01, mix(col, '#b35a5a', .35))
    else:
        fa.box(W, u, y, .105, w, h, .03, PAL['vitre'])
    fa.box(W, u, y, .125, .07, h, .03, trim)
    fa.box(W, u, y + h * .18, .125, w, .07, .03, trim)
    fa.box(W, u, y - h / 2 - .14, .13, w + .42, .1, .26, trim)
    if volet:
        for s in (-1, 1):
            fa.box(W, u + s * (w / 2 + .33), y, .08, .46, h + .12, .06, volet)
            for k in range(4):
                fa.box(W, u + s * (w / 2 + .33), y - h / 2 + .25 + k * .38, .115, .4, .04, .02, dark(volet, .8))
    if balcon:
        by = y - h / 2 - .25
        fa.box(W, u, by, .5, w + 1.0, .14, 1.0, trim, r=.05)
        fa.box(W, u, by + .95, .96, w + 1.0, .06, .06, PAL['metal'])
        for k in range(7):
            fa.box(W, u - (w + .9) / 2 + k * (w + .9) / 6, by + .5, .96, .04, .9, .04, PAL['metal'])
        for s in (-1, 1):
            fa.box(W, u + s * (w + .97) / 2, by + .5, .5, .04, .9, .95, PAL['metal'])
        if rnd.random() < .6:
            px = u + rnd.uniform(-.4, .4)
            fa.box(W, px, by + .25, .75, .3, .3, .3, '#b0644a', r=.06)
            fa.ell(W, px, by + .55, .75, (.28, .25, .28), rnd.choice([PAL['feuille2'], PAL['feuille3'], '#d86b8a']))
    elif rnd.random() < .12:
        fa.box(W, u, y - h / 2 - .02, .3, w * .8, .16, .18, '#b0644a')
        for k in range(3):
            fa.ell(W, u - w * .3 + k * w * .3, y - h / 2 + .14, .3, (.14, .12, .12),
                   rnd.choice(['#e48aa8', '#ffd166', '#ffffff', PAL['feuille3']]))


def fenetres(fa, a0, a1, top, ystart, trim, step_u=3.0, step_y=3.2, lit_p=.5, volet=None, balcon_p=0.0,
             skip_ground=False):
    n = int((a1 - a0 - 1.0) // step_u)
    if n <= 0:
        return
    start = (a0 + a1) / 2 - (n - 1) * step_u / 2
    y = ystart
    floor = 0
    while y + .78 + .7 < top - .5:
        if not (skip_ground and floor == 0):
            bal = floor > 0 and rnd.random() < balcon_p
            for i in range(n):
                fenetre(fa, start + i * step_u, y, trim, lit_p, volet, balcon=bal and i % 2 == 0)
        y += step_y
        floor += 1


def porte(fa, u, col_door, trim, lampe=True, h=2.4, w=1.3):
    fa.box(W, u, h / 2 + .06, .05, w + .32, h + .2, .14, trim)
    fa.box(W, u, h / 2, .1, w, h, .06, col_door, r=.04)
    fa.box(W, u, h * .75, .135, w * .7, h * .25, .02, dark(col_door, .8))
    fa.box(W, u, h * .32, .135, w * .7, h * .38, .02, dark(col_door, .8))
    fa.box(G, u + w * .33, h * .47, .15, .07, .07, .05, '#ffe6a0')
    fa.box(W, u, .07, .4, w + .7, .14, .8, PAL['pierre'])
    if lampe:
        fa.box(G, u, h + .45, .2, .26, .32, .2, '#ffe0a0')
        fa.box(W, u, h + .67, .2, .36, .08, .28, PAL['metal'])
        fa.box(W, u, h + .45, .06, .06, .3, .12, PAL['metal'])


# ---------------------------------------------------------------------------
#  IMMEUBLES « BD satirique » : facades de pierre/brique/enduit, balcons filants en fer forge,
#  toits mansardes en zinc avec lucarnes et cheminees un peu de travers (comme dessines a la main)
# ---------------------------------------------------------------------------
FACADES = ['#d8c7a3', '#cbb48e', '#e3d6b9', '#bfa47e', '#c98062', '#ad6448', '#d9aa60', '#a3b2ae', '#cfbf9f',
           '#e1c8a4', '#b8a888', '#c59a76']
ZINC = '#5e6c76'
ZINC_SOMBRE = '#4c5760'
BRIQUE = '#9a4a36'
POT = '#c96c3d'
FER = '#24282c'


def _facade_col(col):
    """couleur d'origine (pastel/lilas) -> vraie facade de ville (pierre, brique, enduit)."""
    if not F.PALETTE_NUIT:
        return col
    h = 0
    for ch in str(col):
        h = (h * 31 + ord(ch)) & 0xffff
    return FACADES[h % len(FACADES)]


def _quad2(mb, a, b, c, d, col):
    """quadrilatere visible des deux cotes (normale calculee)."""
    a, b, c, d = (np.asarray(p, dtype=np.float64) for p in (a, b, c, d))
    n = np.cross(b - a, d - a)
    ln = np.linalg.norm(n)
    n = n / ln if ln > 1e-9 else np.array([0, 1.0, 0])
    mb.add([a, b, c, a, c, d, a, c, b, a, d, c], [n] * 6 + [n] * 6, col)


def mansarde(x0, x1, z0, z1, y, hr, ins, col=ZINC, mb=None):
    """toit a la Mansart : 4 pans en zinc tres pentus + terrasson presque plat."""
    mb = mb or W
    e = .12
    b = [(x0 - e, y, z0 - e), (x1 + e, y, z0 - e), (x1 + e, y, z1 + e), (x0 - e, y, z1 + e)]
    t = [(x0 + ins, y + hr, z0 + ins), (x1 - ins, y + hr, z0 + ins), (x1 - ins, y + hr, z1 - ins), (x0 + ins, y + hr, z1 - ins)]
    for i in range(4):
        j = (i + 1) % 4
        _quad2(mb, b[i], b[j], t[j], t[i], col)
    _quad2(mb, t[0], t[1], t[2], t[3], ZINC_SOMBRE)
    # bandes de zinc (joints debout) : quelques lignes plus sombres sur les pans
    for i in range(4):
        j = (i + 1) % 4
        A, B = np.array(b[i]), np.array(b[j])
        Ta, Tb = np.array(t[i]), np.array(t[j])
        L = np.linalg.norm(B - A)
        nb = int(L / 1.1)
        for k in range(1, nb):
            f = k / nb
            p0 = A + (B - A) * f
            p1 = Ta + (Tb - Ta) * f
            mid = (p0 + p1) / 2
            d = p1 - p0
            ln = np.linalg.norm(d)
            if ln < 1e-6:
                continue
            up = d / ln
            out = np.cross(B - A, up)
            out = out / max(np.linalg.norm(out), 1e-9)
            if np.dot(out, mid - np.array([(x0 + x1) / 2, mid[1], (z0 + z1) / 2])) < 0:
                out = -out
            rt = np.cross(up, out)
            M = np.column_stack([rt, up, out])
            mb.box(tuple(mid + out * .03), (.05, ln, .04), ZINC_SOMBRE, M)


def lucarne(fa, u, y, w=1.0, h=1.15, out_base=-.9):
    """fenetre de toit (lucarne) : petite maison avec fronton, posee sur le pan de zinc."""
    fa.box(W, u, y + h / 2, out_base + .35, w + .3, h + .1, .9, '#e6dcc6')
    lit = rnd.random() < .45
    fa.box(G if lit else W, u, y + h / 2 - .02, out_base + .82, w - .2, h - .3, .03,
           rnd.choice(VITRES) if lit else PAL['vitre'])
    # fronton triangulaire + petit toit
    fa.poly(W, [(u - w / 2 - .2, y + h + .05), (u + w / 2 + .2, y + h + .05), (u, y + h + .62)], out_base + .81,
            '#e6dcc6')
    fa.box(W, u, y + h + .1, out_base + .35, w + .55, .12, 1.0, ZINC_SOMBRE)


def cheminee(x, z, y, s=1.0):
    """souche de cheminee en brique, avec ses pots en terre, un peu penchee."""
    M = rot(x=rnd.uniform(-4, 4), z=rnd.uniform(-4, 4))
    hgt = rnd.uniform(1.3, 2.1) * s
    w = rnd.uniform(.9, 1.6) * s
    c = np.array([x, y + hgt / 2, z])
    W.box(tuple(c), (w, hgt, .7 * s), BRIQUE, M)
    W.box(tuple(c + M @ np.array([0, hgt / 2 + .06, 0])), (w + .16, .12, .86 * s), dark(BRIQUE, .7), M)
    n = max(1, int(w / .38))
    for k in range(n):
        off = M @ np.array([-w / 2 + .22 + k * (w - .44) / max(1, n - 1) if n > 1 else 0, hgt / 2 + .1, 0])
        W.cyl(tuple(c + off), .11 * s, .42 * s, POT, M=M, seg=7)


def toiture(x0, x1, z0, z1, h, col, mb=None, faces=''):
    mb = mb or W
    w, d = x1 - x0, z1 - z0
    hr = rnd.uniform(2.4, 3.1)
    ins = min(1.25, w * .2, d * .2)
    mansarde(x0, x1, z0, z1, h + .2, hr, ins, mb=mb)
    # lucarnes sur les facades visibles
    for f in faces:
        if f == 'S':
            fa, a0, a1 = Fa('S', z0), x0, x1
        elif f == 'N':
            fa, a0, a1 = Fa('N', z1), x0, x1
        elif f == 'W':
            fa, a0, a1 = Fa('W', x0), z0, z1
        else:
            fa, a0, a1 = Fa('E', x1), z0, z1
        n = int((a1 - a0 - 2) // 3.4)
        st = (a0 + a1) / 2 - (n - 1) * 3.4 / 2
        for i in range(n):
            if rnd.random() < .8:
                lucarne(fa, st + i * 3.4 + rnd.uniform(-.15, .15), h + .55)
    # cheminees le long du faitage
    for _ in range(max(1, int((w + d) / 12))):
        cheminee(rnd.uniform(x0 + ins + .6, x1 - ins - .6), rnd.uniform(z0 + ins + .5, z1 - ins - .5), h + .2 + hr)
    if rnd.random() < .55:
        px = rnd.uniform(x0 + ins + .5, x1 - ins - .5)
        pz = rnd.uniform(z0 + ins + .5, z1 - ins - .5)
        Mt = rot_x(rnd.uniform(-6, 6))
        mb.cyl((px, h + hr, pz), .04, 2.6, PAL['metal'], M=Mt, seg=5)
        mb.box((px, h + hr + 2.1, pz), (1.3, .04, .04), PAL['metal'])
        mb.box((px, h + hr + 1.7, pz), (.9, .04, .04), PAL['metal'])
        G.ell((px, h + hr + 2.65, pz), .09, '#ff4a5a', seg=6, rings=4)


def balcon_filant(fa, a0, a1, y, prof=.75):
    """balcon qui court sur toute la facade, garde-corps en fer forge (signature des immeubles de ville)."""
    L = a1 - a0
    mid = (a0 + a1) / 2
    fa.box(W, mid, y, prof / 2, L - .2, .16, prof, '#d9cfbb')
    fa.box(W, mid, y - .14, prof / 2 - .05, L - .3, .1, prof - .1, dark('#d9cfbb', .78))
    fa.box(W, mid, y + .95, prof - .03, L - .2, .06, .06, FER)
    fa.box(W, mid, y + .18, prof - .03, L - .2, .04, .04, FER)
    nb = int((L - .2) / .2)
    for k in range(nb + 1):
        u = a0 + .1 + k * (L - .2) / max(1, nb)
        fa.box(W, u, y + .56, prof - .03, .028, .76, .028, FER)
    for k in range(int(L / 1.6)):
        u = a0 + .8 + k * 1.6
        fa.ell(W, u, y + .56, prof - .03, (.17, .17, .02), FER, seg=8, rings=3)


def immeuble(x0, x1, z0, z1, h, col, faces='', ystart=3.7, volet=None, balcon_p=0.0, lit_p=.5,
             skip_ground='', step_u=3.0):
    w, d = x1 - x0, z1 - z0
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    col = _facade_col(col)
    W.box((cx, h / 2, cz), (w, h, d), col)
    solid(x0, x1, z0, z1, h)
    cam(x0, 0, z0, x1, h + 3.3, z1)
    pierre = rnd.random() < .6 or col in FACADES[:4]
    trim = mix(col, PAL['creme'], .55) if pierre else mix(col, '#f2e8d4', .7)
    # soubassement : rez-de-chaussee en pierre a refends (bandes horizontales)
    rdc = ystart - 1.0
    # jz : chaque immeuble déborde un peu différemment de ses voisins, pour que les soubassements, bandeaux et
    # corniches de deux immeubles collés ne soient jamais dans le même plan (sinon ça scintille à la jonction)
    jz = (abs(hash((round(x0, 1), round(z0, 1), round(h, 1)))) % 51) / 1000.0    # sans toucher au tirage rnd
    W.box((cx, rdc / 2, cz), (w + .2 + jz, rdc, d + .2 + jz), dark(trim, .93))
    yb = .45
    while yb < rdc - .1:
        W.box((cx, yb, cz), (w + .26 + jz, .035, d + .26 + jz), dark(trim, .72))
        yb += .55
    W.box((cx, rdc + .1 + jz * .2, cz), (w + .38 + jz, .24, d + .38 + jz), trim)            # grosse corniche du rez
    # bandeaux d'etage
    yb = ystart - 1.4 + 3.2
    while yb < h - 1.2:
        W.box((cx, yb, cz), (w + .12 + jz, .12, d + .12 + jz), trim)
        yb += 3.2
    # corniche du haut
    W.box((cx, h - .12, cz), (w + .5 + jz, .3, d + .5 + jz), trim)
    W.box((cx, h + .08, cz), (w + .7 + jz, .14, d + .7 + jz), dark(trim, .85))
    # chaines d'angle (pierres en harpe) sur les facades visibles
    for (ax, az) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        y = rdc + .3
        k = 0
        while y < h - .6:
            lw = .7 if k % 2 == 0 else .45
            W.box((ax, y + .2, az), (lw, .36, lw), trim)
            y += .42
            k += 1
    toiture(x0, x1, z0, z1, h, col, faces=faces)
    for f in faces:
        if f == 'S':
            fa, a0, a1 = Fa('S', z0), x0, x1
        elif f == 'N':
            fa, a0, a1 = Fa('N', z1), x0, x1
        elif f == 'W':
            fa, a0, a1 = Fa('W', x0), z0, z1
        else:
            fa, a0, a1 = Fa('E', x1), z0, z1
        fenetres(fa, a0, a1, h, ystart, trim, step_u=step_u, lit_p=lit_p, volet=volet if not pierre else None,
                 balcon_p=0.0, skip_ground=f in skip_ground)
        # balcons filants au 2e etage et au dernier etage (comme dans les vraies rues de ville)
        nb_et = int((h - ystart) // 3.2)
        if pierre and nb_et >= 2:
            balcon_filant(fa, a0 + .3, a1 - .3, ystart + 3.2 - 1.03)
            if nb_et >= 3:
                balcon_filant(fa, a0 + .3, a1 - .3, ystart + 3.2 * (nb_et - 1) - 1.03, prof=.6)
        elif balcon_p > 0 and nb_et >= 2:
            balcon_filant(fa, a0 + .3, a1 - .3, ystart + 3.2 - 1.03, prof=.6)
    return trim


def rideau_de_fer(fa, a0, a1, h=2.5):
    """rideau metallique baisse (boutique fermee la nuit), tague evidemment."""
    mid = (a0 + a1) / 2
    L = a1 - a0
    fa.box(W, mid, h / 2 + .05, .1, L, h, .05, '#8d9296')
    y = .25
    while y < h:
        fa.box(W, mid, y, .135, L, .035, .02, '#6d7276')
        y += .16
    fa.box(W, mid, h + .2, .2, L + .1, .4, .3, '#5c6165')
    for _ in range(rnd.randint(1, 3)):
        tag(fa, rnd.uniform(a0 + 1, a1 - 1), rnd.uniform(.8, 1.9), rnd.choice(['#e84a5f', '#3fd0c9', '#ffd166',
                                                                                   '#f2f2f2', '#7ae05a']))


def carotte_tabac(fa, u, y):
    """la « carotte » rouge des bureaux de tabac, perpendiculaire a la facade."""
    p = fa.p(u, y, .9)
    n = fa.M @ np.array([0, 0, 1.0])
    W.box(tuple(fa.p(u, y, .35)), (.06, .06, .06), PAL['metal'])
    fa.box(W, u, y, .45, .06, .06, .9, PAL['metal'])
    Mr = fa.M
    G.cone(tuple(p), .36, .55, '#e0312b', M=Mr, seg=4)
    G.cone(tuple(p), .36, .55, '#e0312b', M=Mr @ rot_x(180), seg=4)
    G.box(tuple(p), (.04, .5, .04), '#ff5a4a')
    enseigne('TABAC', tuple(p + n * .0 + fa.M @ np.array([0, 0, .0])), fa.text_rot + 90, 22, '#fff1d0',
             'BebasNeue-Regular.ttf')


def croix_pharmacie(fa, u, y):
    """croix verte lumineuse (elle clignote dans le jeu)."""
    mb = MB()
    p = fa.p(u, y, 1.0)
    fa.box(W, u, y, .5, .07, .07, 1.0, PAL['metal'])
    Mr = fa.M @ rot_y(90)
    mb.box(tuple(p), (.12, 1.0, .34), '#2bff7a', Mr)
    mb.box(tuple(p), (.12, .34, 1.0), '#2bff7a', Mr)
    mb.box(tuple(p), (.08, 1.1, .4), '#0f6a35', Mr)
    DATA.setdefault('croix', []).append(mb)


def boutique(fa, a0, a1, nom, neon, rayures=('#e8735a', '#f0e3c9'), trim='#f0e3c9', ferme=False):
    mid = (a0 + a1) / 2
    L = a1 - a0
    fa.box(W, mid, 1.55, .05, L - .6, 2.5, .12, trim)
    if ferme:
        rideau_de_fer(fa, a0 + .45, a1 - .45, 2.45)
    else:
        fa.box(G, mid, 1.45, .1, L - 1.2, 2.1, .04, mix(neon, '#fff3d8', .65))
        for k in range(1, 3):
            fa.box(W, a0 + .6 + (L - 1.2) * k / 3, 1.45, .13, .08, 2.1, .03, trim)
    fa.box(W, mid, .25, .2, L - .6, .5, .3, dark(trim, .8))
    fa.box(W, mid, 3.35, .12, L - .4, .75, .18, '#2b2944', r=.06)
    fa.box(G, mid, 3.35, .22, L - .8, .05, .02, neon)
    n = max(2, int((L - .6) / .62))
    sw = (L - .6) / n
    for k in range(n):
        u = a0 + .3 + sw * (k + .5)
        fa.box(W, u, 2.82, .62, sw + .01, .05, 1.2, rayures[k % 2], tilt=-24)
        fa.ell(W, u, 2.53, 1.2, (sw * .5, .12, .06), rayures[k % 2], seg=8, rings=4)
    style = STYLES.get(nom)
    if style:
        txt, police, taille, logo_k = style
        fa.text(txt, mid + .45, 3.36, .25, taille, neon, police, halo=True)
        logo(fa, logo_k, a0 + 1.05, 3.35, .24, neon)
        DATA.setdefault('boutiques', []).append((nom, fa.p(mid, 0, 1.6)))
    else:
        fa.text(nom, mid, 3.38, .25, 40, neon)


STYLES = {
    'KEBAB': ('KEBAB DU COIN', 'BebasNeue-Regular.ttf', 44, 'kebab'),
    'LAVERIE': ("LAV'O MATIC", 'Fredoka.ttf', 36, 'laverie'),
    'PHARMACIE': ('PHARMACIE', 'BebasNeue-Regular.ttf', 46, 'croix'),
    'BAR': ('Le Zinc', 'Lobster-Regular.ttf', 46, 'cocktail'),
    'BOULANGERIE': ('Au Pain Doré', 'Pacifico-Regular.ttf', 34, 'pain'),
}


def logo(fa, k, u, y, out, neon):
    """petits logos en volume sur les enseignes (aplats + neons)."""
    if k == 'kebab':
        for i, (yy, rr) in enumerate(((y + .2, .1), (y + .07, .14), (y - .07, .15), (y - .2, .12))):
            fa.ell(W, u, yy, out + .04, (rr, .08, .06), ('#b8642a', '#9a4f22')[i % 2], seg=10, rings=5)
        fa.box(G, u, y, out + .1, .025, .62, .02, '#ffd166')
        fa.box(W, u, y - .3, out + .04, .3, .04, .08, '#c9c6dc')
    elif k == 'laverie':
        fa.box(W, u, y, out + .03, .52, .56, .06, '#f2f0f5', r=.06)
        fa.disc(G, u, y - .03, out + .07, .17, '#5fd0ff', 20)
        fa.disc(W, u, y - .03, out + .068, .21, '#9a98ae', 20, r_in=.17)
        fa.box(G, u + .17, y + .21, out + .07, .06, .04, .01, '#ff5f7d')
    elif k == 'croix':
        for uu in (u, ):
            fa.box(G, uu, y, out + .06, .14, .5, .03, '#3dff8a')
            fa.box(G, uu, y, out + .06, .5, .14, .03, '#3dff8a')
        # enseigne drapeau en croix verte, perpendiculaire au mur (comme les vraies pharmacies)
        fa.box(W, u + 3.2, 3.9, .45, .06, .06, .9, '#3a3d5a')
        fa.box(G, u + 3.2, 3.6, .85, .1, .62, .2, '#3dff8a')
        fa.box(G, u + 3.2, 3.6, .85, .1, .2, .62, '#3dff8a')
        RD_add = None
    elif k == 'cocktail':
        fa.poly(G, [(u - .22, y + .2), (u + .22, y + .2), (u, y - .06)], out + .06, neon)
        fa.box(G, u, y - .17, out + .06, .03, .22, .02, neon)
        fa.box(G, u, y - .28, out + .06, .2, .03, .02, neon)
        fa.ell(G, u + .07, y + .1, out + .08, .04, '#9fd84a', seg=8, rings=4)
    elif k == 'pain':
        fa.box(W, u, y + .08, out + .05, .58, .1, .08, '#d9a441', r=.05)
        for i in range(3):
            fa.box(W, u - .17 + i * .17, y + .13, out + .1, .08, .02, .01, '#f6dc9a')
        for i in range(5):
            a = math.pi * (.15 + .7 * i / 4)
            fa.ell(W, u + math.cos(a) * .17, y - .14 + math.sin(a) * .06, out + .05, (.06, .05, .05),
                   '#e0a84a', seg=8, rings=4)


def logo_pakpak(fa, u, y, out):
    """le sac de courses qui sourit."""
    fa.box(W, u, y - .05, out, .62, .6, .08, '#fff27a', r=.08)
    fa.box(W, u, y + .27, out + .005, .64, .07, .085, '#e8c547')
    fa.disc(G, u - .13, y + .38, out + .05, .03, '#d9433b', 10)
    fa.disc(G, u + .13, y + .38, out + .05, .03, '#d9433b', 10)
    for i in range(9):
        a = math.pi * i / 8
        fa.box(G, u - math.cos(a) * .14, y + .37 + math.sin(a) * .11, out + .05, .035, .035, .01, '#d9433b')
    fa.disc(G, u - .12, y + .02, out + .05, .045, '#2a2a36', 12)
    fa.disc(G, u + .12, y + .02, out + .05, .045, '#2a2a36', 12)
    for i in range(9):
        a = math.pi * (1 + i / 8)
        fa.box(G, u + math.cos(a) * .17, y - .12 + math.sin(a) * .1, out + .05, .04, .03, .01, '#d9433b')


def logo_levres(fa, u, y, out):
    fa.ell(G, u - .1, y + .04, out + .05, (.14, .06, .03), '#ff3f7f', seg=12, rings=5)
    fa.ell(G, u + .1, y + .04, out + .05, (.14, .06, .03), '#ff3f7f', seg=12, rings=5)
    fa.ell(G, u, y - .05, out + .05, (.22, .07, .03), '#ff5f9f', seg=14, rings=5)
    fa.box(G, u, y, out + .07, .3, .012, .01, '#5a0a2a')


def lampadaire(x, z, ax=0.0, az=0.0, h=4.4, light=True):
    m = PAL['metal']
    DATA.setdefault('poteaux', []).append((x, z))
    W.cyl((x, 0, z), .2, .42, m, seg=10)
    W.cyl((x, .42, z), .08, h - .42, m, seg=8, r2=.055)
    W.ell((x, h, z), .09, m, seg=8, rings=4)
    if ax or az:
        W.capsule((x, h, z), (x + ax * .35, h + .32, z + az * .35), .045, m, seg=6, rings=4)
        W.capsule((x + ax * .35, h + .32, z + az * .35), (x + ax, h + .22, z + az), .045, m, seg=6, rings=4)
        lx, ly, lz = x + ax, h + .02, z + az
    else:
        lx, ly, lz = x, h + .32, z
    W.cyl((lx, ly + .08, lz), .3, .16, m, seg=12, r2=.07)
    G.ell((lx, ly - .07, lz), (.2, .17, .2), PAL['lampe'], seg=10, rings=6)
    W.cyl((lx, ly - .27, lz), .09, .06, m, seg=8)
    CIRCLES.append((x, z, .22, h))
    DATA.setdefault('lampes', []).append((lx, ly - .1, lz))
    if light:
        RD.add_light((lx, ly - .35, lz), RD.WARM, 12.5, 1.3)


def arbre(x, z, s=1.0):
    DATA.setdefault('arbres', []).append((x, z, s))
    W.cyl((x, 0, z), .17 * s, 2.0 * s, PAL['tronc'], seg=8, r2=.11 * s)
    W.capsule((x, 1.4 * s, z), (x + .45 * s, 2.1 * s, z - .1 * s), .07 * s, PAL['tronc'], seg=6, rings=4)
    tint = rnd.uniform(-.06, .06)
    g1 = mix(PAL['feuille1'], '#2f6a5f', .3 + tint)
    g2 = mix(PAL['feuille2'], '#5f8f4f', .2 + tint)
    g3 = mix(PAL['feuille3'], '#9fcf7a', .15 + tint)
    W.ell((x, 2.65 * s, z), (1.3 * s, 1.05 * s, 1.3 * s), g1, seg=14, rings=8)
    W.ell((x + .6 * s, 3.1 * s, z - .25 * s), .82 * s, g2, seg=12, rings=7)
    W.ell((x - .55 * s, 3.05 * s, z + .35 * s), .78 * s, g2, seg=12, rings=7)
    W.ell((x + .05 * s, 3.6 * s, z + .05 * s), .66 * s, g3, seg=12, rings=7)
    W.disc((x, .032, z), 1.1 * s, dark(PAL['herbe'], .78), 16)
    CIRCLES.append((x, z, .32 * s, 2.2 * s))


def haie(x0, x1, z0, z1, h=1.15):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    W.rbox((cx, h / 2, cz), (x1 - x0, h, z1 - z0), .38, '#3d7b52')
    W.rbox((cx, h - .08, cz), (x1 - x0 - .12, .2, z1 - z0 - .12), .1, '#4c9161')
    solid(x0, x1, z0, z1, h)
    n = int(max(x1 - x0, z1 - z0) / 1.3)
    for k in range(n):
        t = (k + .5) / n
        px = x0 + (x1 - x0) * t if x1 - x0 > z1 - z0 else rnd.uniform(x0 + .1, x1 - .1)
        pz = z0 + (z1 - z0) * t if z1 - z0 >= x1 - x0 else rnd.uniform(z0 + .1, z1 - .1)
        if rnd.random() < .35:
            G.ell((px, h + .02, pz), .07, rnd.choice(['#ffd6e6', '#fff0b3', '#ffffff']), seg=6, rings=4)


class Banc:
    def __init__(self, x, z, rotation, in_park, libre=True, style='parc'):
        self.x, self.z, self.rot, self.in_park = x, z, rotation, in_park
        M = rot_y(rotation)
        o = np.array([x, 0, z])
        bois, metal = PAL['bois'], PAL['metal']
        if style == 'velours':                     # banquette de boîte (fumoir)
            W.rbox(o + M @ (0, .22, -.02), (1.95, .44, .62), .08, '#5a1d43', M)
            W.rbox(o + M @ (0, .5, 0), (1.9, .14, .56), .07, '#8f3a75', M)
            W.rbox(o + M @ (0, .82, -.27), (1.9, .62, .16), .07, '#7a2c63', M)
            for lx in (-.5, .5):
                W.ell(o + M @ (lx, .85, -.18), (.02, .02, .015), '#3a1030', M, 6, 3)
            if rotation % 180 == 0:
                solid(x - 1.0, x + 1.0, z - .35, z + .35, .55)
            else:
                solid(x - .35, x + .35, z - 1.0, z + 1.0, .55)
            f = math.radians(rotation)
            self.fwd = (math.sin(f), 0.0, math.cos(f))
            if libre:
                BANCS.append(self)
            return
        for i in range(3):
            W.rbox(o + M @ (0, .5, -.17 + i * .17), (1.95, .07, .15), .03, bois, M)
        for i in range(2):
            W.rbox(o + M @ (0, .74 + i * .17, -.3), (1.95, .13, .05), .02, bois, M)
        for lx in (-.82, .82):
            W.rbox(o + M @ (lx, .25, -.03), (.07, .5, .5), .03, metal, M)
            W.rbox(o + M @ (lx, .7, -.29), (.07, .55, .06), .02, metal, M)
            W.rbox(o + M @ (lx, .62, .02), (.08, .05, .42), .02, metal, M)
        if rotation % 180 == 0:
            solid(x - 1.05, x + 1.05, z - .35, z + .35, .55)
        else:
            solid(x - .35, x + .35, z - 1.05, z + 1.05, .55)
        f = math.radians(rotation)
        self.fwd = (math.sin(f), 0.0, math.cos(f))
        if libre:
            BANCS.append(self)


def poubelle(x, z):
    W.cyl((x, 0, z), .3, .85, '#4f7f6a', seg=12)
    W.torus((x, .85, z), .29, .04, '#3f6a58', seg=12, sides=4)
    W.ell((x, .9, z), (.27, .1, .27), '#3f6a58', seg=10, rings=4)
    for k in range(4):
        a = k * math.pi / 2
        W.box((x + math.cos(a) * .3, .45, z + math.sin(a) * .3), (.05, .6, .05), '#3f6a58')
    CIRCLES.append((x, z, .32, .9))


def borne(x, z):
    W.cyl((x, 0, z), .12, .6, PAL['metal'], seg=8)
    W.ell((x, .6, z), .12, PAL['metal'], seg=8, rings=4)
    W.torus((x, .45, z), .12, .025, '#ffd166', seg=8, sides=4)
    CIRCLES.append((x, z, .14, .6))


def jardiniere(x, z, s=.85):
    W.rbox((x, .32, z), (1.5, .64, 1.5), .14, '#9d98b8')
    W.box((x, .62, z), (1.25, .04, 1.25), '#5a4636')
    arbre(x, z, s)
    CIRCLES.pop()
    solid(x - .75, x + .75, z - .75, z + .75, .65)


# ---------------------------------------------------------------------------
#  DETAILS DE LA VILLE
# ---------------------------------------------------------------------------
def feu_tricolore(x, z, rot_deg):
    """poteau + boitier ; les ampoules (qui changent de couleur) sont creees par le jeu."""
    M = rot_y(rot_deg)
    o = np.array([x, 0, z])
    W.cyl((x, 0, z), .16, .3, PAL['metal'], seg=10)
    W.cyl((x, .3, z), .07, 3.0, PAL['metal'], seg=8)
    W.rbox(o + M @ (0, 3.2, .15), (.42, 1.15, .32), .08, '#2a2b40', M)
    for k in range(3):
        W.cyl(o + M @ (0, 3.58 - k * .37, .32), .17, .05, '#1a1a26', M=M @ rot_x(90), seg=12)
        W.box(o + M @ (0, 3.67 - k * .37, .38), (.34, .03, .14), '#2a2b40', M)
    W.rbox(o + M @ (0, 2.2, -.12), (.3, .55, .22), .05, '#2a2b40', M)
    W.rbox(o + M @ (0, 1.05, .1), (.18, .25, .14), .04, '#e0b44c', M)
    CIRCLES.append((x, z, .18, 3.5))
    DATA.setdefault('feux', []).append((x, z, rot_deg))


def arret_bus(x0, x1, z0, z1):
    cx = (x0 + x1) / 2
    W.rbox((cx, 2.55, (z0 + z1) / 2), (x1 - x0 + .4, .14, z1 - z0 + .3), .06, '#3a3d5a')
    for xx in (x0, x1):
        W.cyl((xx, 0, z1 - .1), .05, 2.5, PAL['metal'], seg=8)
        W.cyl((xx, 0, z0 + .2), .05, 2.5, PAL['metal'], seg=8)
    DATA['verre'].box((cx, 1.35, z1 - .1), (x1 - x0, 2.2, .03), '#cfe6ff')
    DATA['verre'].box((x0, 1.35, (z0 + z1) / 2), (.03, 2.2, z1 - z0 - .3), '#cfe6ff')
    G.box((x1 - .05, 1.4, (z0 + z1) / 2 + .2), (.05, 1.6, 1.0), '#ffb6cf')
    G.box((x1 - .08, 1.5, (z0 + z1) / 2 + .2), (.02, .5, .6), '#5fb7ff')
    W.rbox((cx, .5, z1 - .45), (x1 - x0 - .6, .08, .45), .03, PAL['bois'])
    for xx in (x0 + .5, x1 - .5):
        W.box((xx, .25, z1 - .45), (.06, .5, .4), PAL['metal'])
    W.cyl((x0 - .6, 0, z0 + .3), .05, 2.8, PAL['metal'], seg=8)
    W.rbox((x0 - .6, 2.75, z0 + .3), (.5, .5, .06), .1, '#3f7dd6')
    enseigne('BUS 67', (x0 - .6, 2.75, z0 + .26), 0, 12, '#ffffff', 'BebasNeue-Regular.ttf')
    solid(x0 + .2, x1 - .2, z1 - .7, z1 - .2, .55)
    solid(x0 - .06, x0 + .06, z0 + .15, z1 - .1, 2.4)
    solid(x0, x1, z1 - .16, z1 - .04, 2.4)
    CIRCLES.append((x0 - .6, z0 + .3, .08, 2.8))
    for xx in (x0, x1):
        CIRCLES.append((xx, z0 + .2, .07, 2.5))


def velo(x, z, rot_deg, col):
    M = rot_y(rot_deg)
    o = np.array([x, 0, z])
    for dz in (-.5, .5):
        W.torus(o + M @ (0, .34, dz), .3, .035, '#1c1c28', M @ F.rot_z(90), seg=18, sides=5)
        W.cyl(o + M @ (-.03, .34, dz), .04, .06, '#b8b5cc', M=M @ F.rot_z(90), seg=6)
    pts = [(0, .34, -.5), (0, .72, -.05), (0, .34, .05), (0, .74, .42), (0, .34, .5)]
    W.capsule(o + M @ pts[0], o + M @ pts[1], .025, col, seg=6, rings=3)
    W.capsule(o + M @ pts[1], o + M @ pts[2], .025, col, seg=6, rings=3)
    W.capsule(o + M @ pts[2], o + M @ pts[0], .025, col, seg=6, rings=3)
    W.capsule(o + M @ pts[1], o + M @ pts[3], .025, col, seg=6, rings=3)
    W.capsule(o + M @ pts[3], o + M @ pts[4], .025, col, seg=6, rings=3)
    W.capsule(o + M @ pts[2], o + M @ pts[3], .022, col, seg=6, rings=3)
    W.rbox(o + M @ (0, .8, -.08), (.12, .05, .22), .02, '#2a2a36', M)
    W.capsule(o + M @ (-.25, .92, .42), o + M @ (.25, .92, .42), .02, '#2a2a36', seg=6, rings=3)


def scooter(x, z, rot_deg, col):
    M = rot_y(rot_deg)
    o = np.array([x, 0, z])
    for dz in (-.55, .55):
        W.cyl(o + M @ (.08, .2, dz), .2, .16, '#1c1c28', M=M @ F.rot_z(90), seg=14, bottom=True)
    W.rbox(o + M @ (0, .45, -.15), (.42, .4, .9), .16, col, M)
    W.rbox(o + M @ (0, .7, -.2), (.36, .1, .62), .05, '#2a2a36', M)
    W.rbox(o + M @ (0, .55, .5), (.36, .5, .2), .08, col, M)
    W.capsule(o + M @ (0, .75, .55), o + M @ (0, 1.05, .45), .04, '#3a3b55', seg=6, rings=3)
    W.capsule(o + M @ (-.3, 1.05, .45), o + M @ (.3, 1.05, .45), .03, '#2a2a36', seg=6, rings=3)
    G.ell(o + M @ (0, .85, .62), (.08, .06, .03), '#fff6d6', M=M, seg=8, rings=4)
    solid(x - .5, x + .5, z - .5, z + .5, 1.0)


def sacs(x, z, n=4):
    for _ in range(n):
        px, pz = x + rnd.uniform(-.6, .6), z + rnd.uniform(-.5, .5)
        r = rnd.uniform(.22, .32)
        c = rnd.choice(['#2a2c40', '#333650', '#3a3d5a'])
        W.ell((px, r * .8, pz), (r, r * .85, r * .95), c, seg=10, rings=6)
        W.ell((px, r * 1.65, pz), (.06, .07, .06), c, seg=6, rings=4)


def escalier_secours(xc, h, z=58.0):
    m = PAL['metal']
    y = 4.8
    k = 0
    while y < h - 1.5:
        W.box((xc, y - .9, z - .55), (3.2, .06, 1.1), m)
        W.box((xc, y + .05, z - 1.08), (3.2, .05, .05), m)
        for i in range(9):
            W.box((xc - 1.55 + i * .39, y - .45, z - 1.08), (.03, .9, .03), m)
        if y + 3.2 < h - 1.5:
            sgn = 1 if k % 2 == 0 else -1
            ang = math.degrees(math.atan2(3.2, 2.4))
            W.box((xc, y + .7, z - .55), (2.8, .08, .7), m)
            W.box((xc + sgn * .1, y + .7, z - .55), (.06, .06, .06), m)
            W.box((xc, y + .7, z - .55), (.1, 3.6, .1), m, F.rot_z(sgn * (90 - ang)))
        y += 3.2
        k += 1
    W.box((xc + 1.3, 2.6, z - 1.05), (.05, 3.6, .05), m)
    W.box((xc + 1.7, 2.6, z - 1.05), (.05, 3.6, .05), m)
    for i in range(10):
        W.box((xc + 1.5, .9 + i * .36, z - 1.05), (.45, .03, .03), m)


def affiche(fa, u, y, w, h, c1, c2, motif):
    fa.box(W, u, y, .04, w + .08, h + .08, .02, '#efe3c8')
    fa.box(G, u, y, .055, w, h, .01, c1)
    if motif == 'rond':
        fa.ell(G, u, y + h * .12, .07, (w * .28, w * .28, .01), c2, seg=16, rings=6)
    elif motif == 'rayures':
        for k in range(3):
            fa.box(G, u, y - h * .25 + k * h * .2, .065, w * .8, h * .08, .01, c2)
    else:
        fa.box(G, u, y + h * .15, .065, w * .7, h * .35, .01, c2, tilt=0)
    fa.box(G, u, y - h * .36, .067, w * .6, h * .07, .01, '#ffffff')


def flaque(x, z, s=1.0):
    W.disc((x, .033, z), .9 * s, '#3a4170', 18)
    W.disc((x + .15 * s, .035, z - .1 * s), .55 * s, '#4f5a92', 14)
    G.disc((x - .25 * s, .037, z + .2 * s), .12 * s, '#8fa0e0', 8)


def tag(fa, u, y, col):
    for _ in range(6):
        fa.ell(G, u + rnd.uniform(-.8, .8), y + rnd.uniform(-.3, .3), .05,
               (rnd.uniform(.15, .4), rnd.uniform(.06, .15), .01), col, seg=10, rings=4)


# ---------------------------------------------------------------------------
#  VOITURES (mesh partage par le jeu)
# ---------------------------------------------------------------------------
def _loft_z(mb, stations, colfn, seg=24):
    """V21 : volume lisse le long de z : à chaque station (z, demi-largeur, y bas, y haut, exposant) une section en
    super-ellipse (2 = ovale, 4 = carré arrondi). Couleur par sommet (colfn(x, y, z))."""
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    V = np.zeros((len(stations), seg, 3))
    for i, (z, hw, yb, yt, n) in enumerate(stations):
        cx = np.sign(ca) * np.abs(ca) ** (2 / n)
        sy = np.sign(sa) * np.abs(sa) ** (2 / n)
        V[i, :, 0] = hw * cx
        V[i, :, 1] = (yb + yt) / 2 + (yt - yb) / 2 * sy
        V[i, :, 2] = z
    dz = np.gradient(V, axis=0)
    da = np.roll(V, -1, axis=1) - np.roll(V, 1, axis=1)
    N = np.cross(dz, da)
    cen = V.mean(axis=1, keepdims=True)
    sgn = np.sign(np.sum(N * (V - cen), axis=2, keepdims=True))
    N = N * np.where(sgn == 0, 1, sgn)
    n = len(stations)
    i0 = np.arange(n - 1)[:, None]
    k0 = np.arange(seg)[None, :]
    k1 = (k0 + 1) % seg
    idx = [(i0, k0), (i0 + 1, k0), (i0 + 1, k1), (i0, k0), (i0 + 1, k1), (i0, k1)]
    Vt = np.stack([V[ii, kk] for ii, kk in idx], 2).reshape(-1, 3)
    Nt = np.stack([N[ii, kk] for ii, kk in idx], 2).reshape(-1, 3)
    C = np.array([rgb(colfn(*p)) for p in Vt])
    mb.add(Vt, Nt, C)
    for i, sens in ((0, -1.0), (n - 1, 1.0)):                       # les deux bouts fermés
        c = V[i].mean(axis=0)
        vs = []
        for k in range(seg):
            k2 = (k + 1) % seg
            vs += [V[i, k], V[i, k2], c] if sens > 0 else [V[i, k], c, V[i, k2]]
        vs = np.array(vs)
        mb.add(vs, np.tile([0, 0, sens], (len(vs), 1)), np.array([rgb(colfn(*p)) for p in vs]))
    return mb


CORPS_VOITURE = [(-2.13, .78, .32, .76, 3.2), (-2.06, .93, .27, .86, 3.4), (-1.7, .975, .25, .92, 3.6),
                 (-.5, .98, .24, .93, 3.6), (.8, .98, .24, .92, 3.6), (1.6, .97, .25, .87, 3.6),
                 (1.98, .92, .28, .8, 3.4), (2.12, .76, .33, .72, 3.0)]


def bande_voiture(mb, y0, y1, col, marge=.006):
    """V22 : une bande (bandes de la police...) qui suit exactement la carrosserie."""
    st = []
    for (z, hw, yb, yt, n) in CORPS_VOITURE[1:-1]:
        st.append((z, hw + marge, y0, y1, 6.0))
    return _loft_z(mb, st, lambda x, y, z: col)


def voiture_mesh(col):
    """V21 : carrosserie modelée (bas de caisse arrondi, capot qui descend, habitacle aux vitres inclinées,
    passages de roue) au lieu de boîtes empilées."""
    mb = MB()
    d = dark(col, .78)
    verre = '#24284a'
    _loft_z(mb, CORPS_VOITURE, lambda x, y, z: col)
    cab = [(-1.42, .7, .86, .96, 3.0), (-1.28, .8, .86, 1.36, 3.0), (-1.0, .83, .86, 1.47, 3.0), (.25, .83, .86, 1.5, 3.0),
           (.7, .81, .86, 1.43, 3.0), (1.12, .77, .86, 1.0, 3.0)]
    zs = [c[0] for c in cab]
    tops = [c[3] for c in cab]

    def couleur_cab(x, y, z):
        top = float(np.interp(z, zs, tops))
        if y < 1.0 or y > top - .05:
            return col                                          # bas de caisse et toit
        if abs(z + .2) < .06 and abs(x) > .5:
            return col                                          # montant central
        return verre
    _loft_z(mb, cab, couleur_cab)
    mb.rbox((0, .42, 2.1), (1.86, .2, .16), .08, '#c9c6dc')            # pare-chocs
    mb.rbox((0, .42, -2.1), (1.86, .2, .16), .08, '#c9c6dc')
    mb.rbox((0, .72, 0), (1.99, .035, 3.5), .015, d)                    # ligne de caisse
    for sx in (-.86, .86):
        for sz in (-1.35, 1.35):
            out = -1 if sx < 0 else 1
            mb.disc((out * .992, .36, sz), .41, '#141420', 18, M=F.rot_z(90 if out < 0 else -90))   # passage de roue
            mb.cyl((sx + .16, .34, sz), .34, .32, '#1c1c28', M=F.rot_z(90), seg=16, bottom=True)
            mb.disc((sx + out * .166, .34, sz), .19, '#b8b5cc', 14, M=F.rot_z(90 if out < 0 else -90))
            mb.disc((sx + out * .168, .34, sz), .07, '#6a6878', 10, M=F.rot_z(90 if out < 0 else -90))
    lum = MB()
    for sx in (-.6, .6):
        lum.ell((sx, .68, 2.11), (.19, .1, .06), '#fff6d6', seg=10, rings=4)
        lum.rbox((sx, .7, -2.13), (.34, .13, .05), .03, '#ff3a4a')
    return mb, lum


# ---------------------------------------------------------------------------
#  BATIMENTS OU L'ON PEUT ENTRER
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
#  LE VELOURS (V14) : plan d'Enzo. Piste au centre, DJ contre le mur ouest, carré VIP en hauteur (sud-ouest)
#  avec son escalier, bar le long du mur sud (sud-est), vestiaire au nord-est, et une aile à l'ouest :
#  fumoir, toilettes hommes, toilettes femmes (qui dépassent au nord).
# ---------------------------------------------------------------------------
CLUB_ZONES = {                       # x0, x1, z0, z1 (intérieur)
    'salle': (-31.6, -12.4, 8.4, 35.6),
    'fumoir': (-43.7, -32.0, 19.8, 30.6),          # V15 : l'aile s'agrandit vers l'ouest (toilettes plus grandes)
    'wc_h': (-43.7, -32.0, 30.9, 35.2),
    'wc_f': (-43.7, -28.9, 35.5, 38.1),
}
VIP_RECT = (-31.6, -21.2, 8.4, 16.5)
VIP_H = 1.0
ESCALIER = (-21.2, -18.4, 12.6, 14.4)          # monte vers l'ouest
ANNEXE_H = 3.4


def zone_club(x, z):
    """dans quelle pièce de la boîte on est (ou None)."""
    for k in ('wc_f', 'wc_h', 'fumoir', 'salle'):
        x0, x1, z0, z1 = CLUB_ZONES[k]
        if x0 - .05 <= x <= x1 + .05 and z0 - .05 <= z <= z1 + .05:
            return k
    # dans l'épaisseur d'une porte de l'aile ouest
    if -32.05 <= x <= -31.55 and (28.8 <= z <= 30.2 or 33.0 <= z <= 34.2):
        return 'salle'
    if -31.4 <= x <= -30.2 and 35.55 <= z <= 36.05:
        return 'salle'
    return None


def dans_club(x, z):
    return zone_club(x, z) is not None


def plafond_club(x, z):
    k = zone_club(x, z)
    return 8.0 if k in (None, 'salle') else ANNEXE_H


def club_interieur():
    VEL, VEL2, BOIS, METAL, OR = '#5c1d43', '#4a1636', '#2a1622', '#8f8ea0', '#e0b44c'
    ROSE, CYAN = '#ff4fb8', '#4fd8ff'
    H, T = ANNEXE_H, .3

    def capitons(fa, u0, u1, y0=0.0):
        n = max(1, int(round((u1 - u0) / 1.1)))
        w = (u1 - u0) / n
        for k in range(n):
            u = u0 + w * (k + .5)
            fa.box(W, u, y0 + .72, .05, w - .05, 1.2, .1, VEL if k % 2 == 0 else VEL2, r=.045)
            for yy in (.45, .98):
                for du in (-.22, .22):
                    fa.ell(W, u + du * (w / 1.1), y0 + yy, .1, (.022, .022, .015), dark(VEL, .55), seg=6, rings=3)
        fa.box(W, (u0 + u1) / 2, y0 + 1.36, .08, u1 - u0, .08, .16, BOIS, r=.02)
        fa.box(G, (u0 + u1) / 2, y0 + 1.42, .1, u1 - u0, .025, .03, ROSE)

    def leds(fa, us, y0=3.0, y1=7.2):
        for i, u in enumerate(us):
            fa.box(W, u, (y0 + y1) / 2, .03, .14, y1 - y0, .04, '#1c1424')
            fa.box(G, u, (y0 + y1) / 2, .06, .05, y1 - y0 - .1, .03, ROSE if i % 2 == 0 else CYAN)

    nord, sud = Fa('S', 35.55), Fa('N', 8.45)
    ouest, est = Fa('E', -31.55), Fa('W', -12.45)
    # ---------------------------------------------------------------- murs de la salle
    capitons(nord, -30.0, -16.9)
    capitons(ouest, 25.9, 28.6)
    capitons(ouest, 30.4, 32.8)
    capitons(ouest, 8.6, 16.3, y0=VIP_H)                 # au-dessus du carré VIP
    capitons(sud, -31.4, -21.4, y0=VIP_H)
    capitons(est, 8.6, 25.3)
    capitons(est, 28.7, 32.0)
    leds(nord, [-29.0 + k * 3.0 for k in range(5)])
    leds(sud, [-30.0 + k * 3.2 for k in range(4)], y0=VIP_H + 2.2)
    leds(ouest, [10.0, 13.2, 31.4])
    leds(est, [10.0, 13.2, 16.4, 19.6, 22.8, 31.0])
    # chambranles dorés des portes de l'aile ouest et des toilettes des femmes
    for a, b in ((28.8, 30.2), (33.0, 34.2)):
        for zz in (a - .05, b + .05):
            W.box((-31.55, 1.25, zz), (.12, 2.5, .1), OR)
        W.box((-31.55, 2.55, (a + b) / 2), (.12, .1, b - a + .2), OR)
    for xx in (-31.45, -30.15):
        W.box((xx, 1.25, 35.55), (.1, 2.5, .12), OR)
    W.box((-30.8, 2.55, 35.55), (1.4, .1, .12), OR)
    ouest.text('FUMOIR', 29.5, 2.95, .1, 9, '#ffd36a', 'BebasNeue-Regular.ttf', halo=True)
    ouest.text('HOMMES', 33.6, 2.95, .1, 9, '#7fd0ff', 'BebasNeue-Regular.ttf', halo=True)
    nord.text('FEMMES', -30.8, 2.95, .1, 9, '#ff9fd6', 'BebasNeue-Regular.ttf', halo=True)

    # ---------------------------------------------------------------- enseigne géante + cabine du DJ
    ouest.box(W, 22.0, 4.7, .05, 7.6, 2.3, .08, '#140c1c', r=.08)
    for yy in (3.62, 5.78):
        ouest.box(G, 22.0, yy, .1, 7.4, .05, .03, ROSE)
    for uu in (18.25, 25.75):
        ouest.box(G, uu, 4.7, .1, .05, 2.2, .03, ROSE)
    ouest.text('VELOURS', 22.0, 4.75, .12, 30, '#ff7fd8', 'Monoton-Regular.ttf', halo=True)
    ouest.text('· le club de ta vie (ou de ta nuit) ·', 22.0, 3.95, .12, 7, '#9fe8ff', 'BebasNeue-Regular.ttf')
    bloc(-30.6, -29.0, 0, 1.2, 18.5, 25.5, '#1c1c28', r=.1)
    G.box((-28.98, .35, 22), (.03, .1, 7.0), '#ff2fd0')
    G.box((-28.98, .65, 22), (.03, .05, 7.0), '#5fe9ff')
    for zd in (20.6, 23.4):
        W.cyl((-29.8, 1.2, zd), .32, .06, '#2b2b36', seg=16)
        G.disc((-29.8, 1.27, zd), .1, '#ff5fb7', 10)
    W.rbox((-29.8, 1.25, 22), (.5, .1, .9), .03, '#333344')
    pal = ['#ff4fb8', '#ff6fa0', '#c86fff', '#8a7dff', '#4fa8ff', '#4fd8ff', '#4fffd0']
    for row in range(3):
        for col in range(14):
            c = pal[min(len(pal) - 1, (col + row) * len(pal) // 16)]
            G.box((-28.96, .24 + row * .3, 18.86 + col * .5), (.02, .22, .4), c)
    G.box((-28.97, 1.17, 22.0), (.03, .04, 7.0), ROSE)
    W.rbox((-30.32, 1.215, 22.0), (.26, .025, .36), .01, '#2a2a33')
    W.rbox((-30.47, 1.37, 22.0), (.02, .28, .36), .01, '#2a2a33', M=F.rot_z(-12))
    G.ell((-30.43, 1.38, 22.0), (.012, .045, .045), '#f4f2f8', seg=8, rings=4)
    for zz in (18.2, 25.8):
        W.cyl((-30.25, 0, zz), .045, 3.45, METAL, seg=8)
        W.cyl((-30.25, 0, zz), .16, .04, '#3a3a46', seg=10)
    for yy in (3.3, 3.5):
        W.box((-30.25, yy, 22.0), (.05, .05, 7.7), METAL)
    for zz in (19.2, 20.9, 23.1, 24.8):
        W.cyl((-30.2, 3.0, zz), .1, .26, '#22222a', seg=10)
        G.disc((-30.08, 3.13, zz), .07, '#fff2c0', 10, M=F.rot_z(-90))
    for zz in (17.35, 27.1):                             # enceintes géantes
        bloc(-31.6, -30.2, 0, 2.8, zz - .7, zz + .7, '#15151d', r=.12)
        for yy in (.8, 2.0):
            W.disc((-30.18, yy, zz), .42, '#2c2c3a', 16, M=F.rot_z(90))
            W.disc((-30.17, yy, zz), .2, '#4a4a5a', 12, M=F.rot_z(90))

    # ---------------------------------------------------------------- piste (les dalles lumineuses sont animées par le jeu)
    W.box((-23.0, .008, 25.0), (10.6, .008, 14.6), '#120a18')
    # pont lumineux au-dessus de la piste
    def chord(a, b):
        ax, az = a
        bx, bz = b
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(L / .5))
        M = rot_y(math.degrees(math.atan2(bx - ax, bz - az)))
        for yy in (7.12, 7.36):
            W.box(((ax + bx) / 2, yy, (az + bz) / 2), (.05, .05, L), METAL, M=M)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            W.capsule((ax + (bx - ax) * t0, 7.12, az + (bz - az) * t0), (ax + (bx - ax) * t1, 7.36, az + (bz - az) * t1),
                      .012, METAL, seg=4, rings=2)
    for a, b in (((-26, 19), (-18, 19)), ((-18, 19), (-18, 31)), ((-18, 31), (-26, 31)), ((-26, 31), (-26, 19))):
        chord(a, b)
    for x, z in ((-26, 19), (-26, 31), (-18, 19), (-18, 31)):
        W.cyl((x, 7.3, z), .19, .36, '#1e1e26', seg=12, bottom=True)
        W.torus((x, 7.3, z), .19, .025, METAL, seg=12, sides=4)
        W.cyl((x, 7.36, z), .02, .3, METAL, seg=4)
    for x, z in ((-22, 19), (-22, 31), (-26, 25), (-18, 25)):
        W.cyl((x, 6.9, z), .13, .22, '#1e1e26', seg=10, bottom=True)
        W.box((x, 7.12, z), (.3, .03, .03), METAL)
        G.disc((x, 6.895, z), .09, '#ffe7b0', 10, M=rot_x(180))

    # ---------------------------------------------------------------- carré VIP en hauteur + escalier
    x0, x1, z0, z1 = VIP_RECT
    W.box(((x0 + x1) / 2, VIP_H / 2 - .01, (z0 + z1) / 2), (x1 - x0, VIP_H - .02, z1 - z0), '#24101f')
    W.box(((x0 + x1) / 2, VIP_H - .01, (z0 + z1) / 2), (x1 - x0, .02, z1 - z0), '#3a1430')      # moquette
    for yy in (.18, .82):                                    # liserés LED sur la façade du carré
        G.box(((x0 + x1) / 2, yy, z1 + .012), (x1 - x0, .03, .02), OR)
        for a, b in ((z0, ESCALIER[2]), (ESCALIER[3], z1)):
            G.box((x1 + .012, yy, (a + b) / 2), (.02, .03, b - a), OR)
    Fa('N', z1).text('CARRÉ VIP', (x0 + x1) / 2 - 1.5, .5, .03, 9, '#ffd36a', 'Monoton-Regular.ttf', halo=True)
    ouest.text('VIP', 12.4, 3.9, .1, 26, '#ffd36a', 'Monoton-Regular.ttf', halo=True)
    ouest.box(G, 12.4, 3.25, .09, 2.4, .03, .03, '#ffd36a')
    # garde-corps (verre + poteaux + main courante dorée), sauf devant l'escalier
    def garde_corps(p0, p1):
        (ax, az), (bx, bz) = p0, p1
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(L / 1.25))
        for k in range(n + 1):
            x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
            W.cyl((x, VIP_H, z), .03, 1.0, METAL, seg=6)
        M = rot_y(math.degrees(math.atan2(bx - ax, bz - az)))
        W.box(((ax + bx) / 2, VIP_H + .5, (az + bz) / 2), (.02, .78, L), '#5f7f9a', M=M)
        W.box(((ax + bx) / 2, VIP_H + 1.02, (az + bz) / 2), (.07, .05, L + .05), OR, M=M)
    garde_corps((x0 + .05, z1 - .05), (x1 - .05, z1 - .05))
    garde_corps((x1 - .05, z1 - .05), (x1 - .05, ESCALIER[3]))
    garde_corps((x1 - .05, ESCALIER[2]), (x1 - .05, z0 + .05))
    solid(x0, x1, z1 - .1, z1 + .02, VIP_H + 1.05)
    solid(x1 - .1, x1 + .02, z0, ESCALIER[2], VIP_H + 1.05)
    solid(x1 - .1, x1 + .02, ESCALIER[3], z1, VIP_H + 1.05)
    # l'escalier (5 marches) + rampes
    ex0, ex1, ez0, ez1 = ESCALIER
    nm = 5
    for k in range(nm):
        xa = ex0 + (ex1 - ex0) * k / nm
        xb = ex0 + (ex1 - ex0) * (k + 1) / nm
        hh = VIP_H * (nm - k) / nm
        W.box(((xa + xb) / 2, hh / 2, (ez0 + ez1) / 2), (xb - xa, hh, ez1 - ez0), '#2a1426')
        G.box((xb - .03, hh - .005, (ez0 + ez1) / 2), (.04, .02, ez1 - ez0), OR)
    for zz in (ez0 - .05, ez1 + .05):
        W.capsule((ex1, .95, zz), (ex0, VIP_H + 1.0, zz), .025, OR, seg=6, rings=3)
        for xx in (ex1, (ex0 + ex1) / 2):
            hh = VIP_H * (xx - ex1) / (ex0 - ex1)
            W.cyl((xx, hh, zz), .025, .95, METAL, seg=6)
        solid(ex0, ex1, zz - .04, zz + .04, 1.0)
    DATA['plateformes'] = [dict(rect=VIP_RECT, h=VIP_H), dict(rect=ESCALIER, h=VIP_H, rampe='x-')]
    # mobilier VIP : banquettes en U, tables basses, seaux à glace
    for (bx0, bx1, bz0, bz1, dos) in ((-31.5, -30.6, 9.3, 16.0, 'W'), (-30.6, -23.0, 8.5, 9.4, 'S')):
        bloc(bx0, bx1, VIP_H, VIP_H + .45, bz0, bz1, '#7a2c63', r=.15)
        if dos == 'W':
            W.rbox((bx0 + .12, VIP_H + .8, (bz0 + bz1) / 2), (.25, .7, bz1 - bz0), .12, '#8f3a75')
        else:
            W.rbox(((bx0 + bx1) / 2, VIP_H + .8, bz0 + .12), (bx1 - bx0, .7, .25), .12, '#8f3a75')
    for (tx, tz) in ((-28.5, 11.6), (-24.6, 11.2)):
        W.cyl((tx, VIP_H, tz), .1, .4, '#1a1a22', seg=10)
        W.cyl((tx, VIP_H + .4, tz), .45, .04, '#101016', seg=16)
        G.torus((tx, VIP_H + .44, tz), .44, .012, '#ffd36a', seg=16, sides=4)
        W.cyl((tx + .15, VIP_H + .44, tz - .1), .1, .2, '#c9c6dc', seg=10, r2=.12)
        W.cyl((tx + .15, VIP_H + .6, tz - .1), .03, .3, '#0e2a1a', seg=8)
        for dz in (.12, .22):
            G.cyl((tx - .2, VIP_H + .44, tz + dz), .025, .1, '#ffe9a8', seg=6)
        CIRCLES.append((tx, tz, .48, VIP_H + .45))
    DATA['vip_tables'] = [(-28.5, VIP_H + .44, 11.6), (-24.6, VIP_H + .44, 11.2)]
    # V15 : le guéridon de Marl, juste à sa droite (sa 6 L de Grey Gouse est posée dessus)
    mx, mz = -26.3, 9.85
    W.cyl((mx, VIP_H, mz), .05, .44, '#1a1a22', seg=8)
    W.cyl((mx, VIP_H, mz), .16, .02, '#101016', seg=12)
    W.cyl((mx, VIP_H + .42, mz), .24, .03, '#101016', seg=16)
    G.torus((mx, VIP_H + .45, mz), .235, .008, '#ffd36a', seg=16, sides=4)
    CIRCLES.append((mx, mz, .25, VIP_H + .45))
    DATA['marl_table'] = (mx, VIP_H + .45, mz)

    # ---------------------------------------------------------------- bar (mur sud, côté est)
    bloc(-21.0, -12.4, 0, 1.1, 10.6, 11.4, '#5a3a2e', r=.12)
    W.rbox((-16.7, 1.15, 11.0), (8.75, .1, 1.05), .04, '#24222e')
    G.box((-16.7, .95, 11.42), (8.5, .05, .03), '#5fe9ff')
    G.box((-16.7, .1, 11.42), (8.5, .03, .03), ROSE)
    W.box((-16.7, 2.05, 8.47), (8.4, 1.35, .02), '#43506e')                    # miroir
    G.box((-16.7, 2.76, 8.5), (8.4, .03, .02), ROSE)
    W.rbox((-16.7, 2.2, 8.75), (8.4, .08, .5), .02, '#3a2a30')
    W.rbox((-16.7, 1.6, 8.75), (8.4, .08, .5), .02, '#3a2a30')
    for xx in np.arange(-20.6, -12.8, .38):
        for sy in (1.64, 2.24):
            if rnd.random() < .8:
                c = rnd.choice(['#ffcc66', '#66ffcc', '#ff6699', '#99ccff', '#c9ff7a'])
                hh = rnd.uniform(.25, .42)
                G.cyl((xx, sy, 8.75), .05, hh, c, seg=6)
                G.cyl((xx, sy + hh, 8.75), .02, .1, c, seg=4)
    for x in (-19.4, -18.4, -17.4):
        W.cyl((x, 1.2, 10.8), .045, .34, '#c9c6dc', seg=8)
        W.capsule((x, 1.5, 10.8), (x, 1.5, 11.02), .025, '#c9c6dc', seg=6, rings=3)
        W.capsule((x, 1.54, 10.8), (x, 1.72, 10.76), .022, '#1a1a22', seg=6, rings=3)
        G.disc((x, 1.42, 10.855), .03, rnd.choice(['#ffd36a', '#7dffb0', ROSE]), 8, M=rot_x(90))
    W.rbox((-13.4, 1.33, 10.75), (.42, .24, .36), .03, '#2a2a36')
    G.box((-13.4, 1.4, 10.945), (.26, .1, .01), '#7dffb0')
    sud.text('BAR', -16.7, 3.3, .1, 22, '#5fe9ff', 'Monoton-Regular.ttf', halo=True)
    for xx in (-18.0, -16.0, -14.0):                     # tabourets
        W.cyl((xx, 0, 12.1), .2, .05, PAL['metal'], seg=10)
        W.cyl((xx, 0, 12.1), .05, .75, PAL['metal'], seg=6)
        W.cyl((xx, .75, 12.1), .24, .1, '#c23a6a', seg=12)
        CIRCLES.append((xx, 12.1, .25, .8))

    # ---------------------------------------------------------------- vestiaire (coin nord-est)
    bloc(-16.8, -12.4, 0, 1.05, 32.3, 32.75, '#4a2a3a', r=.08)
    bloc(-16.8, -16.35, 0, 1.05, 32.75, 34.6, '#4a2a3a', r=.08)
    W.rbox((-14.6, 1.08, 32.52), (4.5, .06, .55), .02, '#24222e')
    W.rbox((-16.57, 1.08, 33.67), (.55, .06, 1.9), .02, '#24222e')
    G.box((-14.6, .9, 32.28), (4.3, .03, .02), OR)
    rr_ = random.Random(31)
    for (a, b, fixe, axe) in ((-16.1, -12.8, 35.2, 'x'), (32.9, 35.2, -12.8, 'z')):
        if axe == 'x':
            W.capsule((a, 1.75, fixe), (b, 1.75, fixe), .018, METAL, seg=5, rings=2)
        else:
            W.capsule((fixe, 1.75, a), (fixe, 1.75, b), .018, METAL, seg=5, rings=2)
        u = a + .15
        while u < b - .1:
            c = rr_.choice(['#2a2a36', '#5a3a2a', '#1f2a4a', '#7a2c3a', '#3f6a58', '#c9b38a', '#141418', '#6a5a8a'])
            hh = rr_.uniform(.75, 1.05)
            if axe == 'x':
                W.rbox((u, 1.72 - hh / 2, fixe - .05), (.34, hh, .14), .05, c)
            else:
                W.rbox((fixe - .05, 1.72 - hh / 2, u), (.14, hh, .34), .05, c)
            u += rr_.uniform(.2, .32)
    nord.text('VESTIAIRE', -14.6, 2.75, .1, 12, '#ffd36a', 'BebasNeue-Regular.ttf', halo=True)
    DATA['vestiaire'] = (-14.6, 33.9)

    # ---------------------------------------------------------------- l'aile ouest : murs, sols, plafonds
    xa0, xa1 = -44.0, -32.0
    col_ext = '#7a2843'
    bloc(xa0, xa0 + T, 0, H, 19.5, 38.4, col_ext)                              # mur ouest
    bloc(xa0, xa1, 0, H, 19.5, 19.5 + T, col_ext)                              # mur sud
    bloc(xa0, -28.6, 0, H, 38.4 - T, 38.4, col_ext)                            # mur nord (toilettes F)
    bloc(-28.6 - T, -28.6, 0, H, 36.0, 38.4 - T, col_ext)                      # mur est des toilettes F
    bloc(xa0 + T, xa1, 0, H, 30.6, 30.9, '#3a2a36')                            # fumoir | toilettes H
    bloc(xa0 + T, xa1, 0, H, 35.2, 35.5, '#3a2a36')                            # toilettes H | toilettes F
    roof = DATA['club_roof']
    roof.rbox(((xa0 + xa1) / 2, H + .12, (19.5 + 38.4) / 2), (xa1 - xa0 + .3, .26, 38.4 - 19.5 + .3), .06, '#5a1d33')
    roof.rbox(((-32.0 - 28.6) / 2, H + .12, (36.0 + 38.4) / 2), (3.7, .26, 2.7), .06, '#5a1d33')
    for xx in np.arange(xa0 + .8, xa1, 2.4):                                   # bouches d'aération sur le toit
        roof.cyl((xx, H + .25, 25.0), .25, .4, '#8a8a96', seg=10)
    cam(xa0, H, 19.5, xa1, H + .4, 38.4, 'club')
    cam(-32.0, H, 36.0, -28.6, H + .4, 38.4, 'club')
    # entre l'aile et l'immeuble raccourci : on bouche la fente
    bloc(-44.6, xa0, 0, H, 20.0, 38.4, dark(col_ext, .8))
    # sols et plafonds
    W.ground(-43.7, -32.0, 19.8, 30.6, '#3a2c22', .006)                       # fumoir : parquet sombre
    for zz in np.arange(19.8, 30.6, .45):
        W.ground(-43.7, -32.0, zz, zz + .02, '#2a2018', .009)
    for k, (zx0, zx1, zz0, zz1) in enumerate(((-43.7, -32.0, 30.9, 35.2), (-43.7, -28.9, 35.5, 38.1))):
        W.ground(zx0, zx1, zz0, zz1, '#d8d4dc' if k == 0 else '#f0d8e4', .006)  # carrelage
        xx = zx0
        i = 0
        while xx < zx1 - .01:
            zz = zz0
            j = 0
            while zz < zz1 - .01:
                if (i + j) % 2 == 0:
                    W.ground(xx, min(zx1, xx + .5), zz, min(zz1, zz + .5), '#2a2a32' if k == 0 else '#c86a9a', .009)
                zz += .5
                j += 1
            xx += .5
            i += 1
    W.box(((xa0 + xa1) / 2, H - .02, (19.8 + 38.1) / 2), (xa1 - xa0, .04, 38.1 - 19.8), '#1e1820')
    W.box(((-32.0 - 28.9) / 2, H - .02, (36.0 + 38.1) / 2), (3.1, .04, 2.1), '#1e1820')
    # ------------- le fumoir
    fu = Fa('S', 30.6 - .005)
    fu.text('FUMOIR', -36.7, 2.55, .06, 18, '#ffb84a', 'Monoton-Regular.ttf', halo=True)
    fu.text('ici, et nulle part ailleurs', -36.7, 2.0, .06, 6, '#ffe2b0', 'BebasNeue-Regular.ttf')
    Fa('E', -43.7 + .005).text('LA FUMÉE TUE (LENTEMENT)', 25.2, 2.6, .05, 6, '#c9c6dc', 'BebasNeue-Regular.ttf')
    for zz in (21.6, 24.4, 27.2):
        Banc(-43.25, zz, 90, False, style='velours')
    for xx in (-38.6, -35.6):
        Banc(xx, 20.3, 0, False, style='velours')
    for (tx, tz) in ((-36.8, 24.6), (-34.6, 27.6), (-37.6, 28.6)):
        W.cyl((tx, 0, tz), .22, .04, METAL, seg=10)
        W.cyl((tx, 0, tz), .045, 1.05, METAL, seg=6)
        W.cyl((tx, 1.05, tz), .32, .04, '#2a1e18', seg=14)
        W.cyl((tx, 1.09, tz), .09, .03, '#9a9aa8', seg=10)                     # cendrier
        for _k in range(3):
            W.capsule((tx + rnd.uniform(-.05, .05), 1.12, tz + rnd.uniform(-.05, .05)),
                      (tx + rnd.uniform(-.07, .07), 1.13, tz + rnd.uniform(-.07, .07)), .006, '#efe3c8', seg=4, rings=2)
        CIRCLES.append((tx, tz, .33, 1.1))
    for (fx, fz) in ((-38.8, 23.0), (-35.0, 23.0), (-38.8, 28.5), (-35.0, 28.5)):  # extracteurs
        W.cyl((fx, H - .12, fz), .4, .1, '#5a5a66', seg=14)
        for k in range(4):
            W.box((fx, H - .175, fz), (.72, .015, .06), '#2a2a32', M=rot_y(k * 45))
    DATA['fumoir_centre'] = (-36.7, 25.6)
    # ------------- V15 : les toilettes refaites (plus grandes, vraies cabines avec portes, voir toilettes.py)
    toilettes_decor(W, G)
    # lumières
    RD.add_light((-36.7, 3.0, 25.6), (1.0, .78, .5), 9.5, 1.05)
    RD.add_light((-38.0, 3.1, 33.0), (.9, .95, 1.0), 9.0, 1.35)          # toilettes des hommes
    RD.add_light((-38.5, 3.1, 36.8), (1.0, .92, .96), 8.0, 1.3)          # toilettes des femmes
    RD.add_light((-31.5, 3.1, 36.8), (1.0, .92, .96), 5.0, .9)


# ---------------------------------------------------------------------------------------------- V15 : toilettes
# Les cabines : (zone, x0, x1, z0, z1, côté de la porte 'S' ou 'N'). La porte (qui s'ouvre, se ferme, se verrouille)
# est créée par toilettes.py ; ici : les murs des cabines, les cuvettes, les urinoirs, les lavabos, les miroirs.
CABINES = [('wc_h', -43.7 + k * 1.55, -43.7 + (k + 1) * 1.55, 33.75, 35.2, 'S') for k in range(3)] + \
          [('wc_f', -43.7 + k * 1.55, -43.7 + (k + 1) * 1.55, 36.75, 38.1, 'S') for k in range(5)]
URINOIRS = [(-43.55, z) for z in (31.55, 32.35, 33.15)]
LAVABOS = {'wc_h': [(-38.6, 31.1), (-37.4, 31.1), (-36.2, 31.1)],
           'wc_f': [(-42.0, 35.75), (-40.8, 35.75), (-39.6, 35.75), (-38.4, 35.75)]}


def toilettes_decor(W, G):
    """le décor fixe des toilettes (les portes des cabines sont à part : elles bougent)."""
    for zone, x0, x1, z0, z1, cote in CABINES:
        cf = '#6a6a78' if zone == 'wc_h' else '#8a6a7a'
        bloc(x1 - .03, x1 + .03, 0, 2.05, z0, z1, cf)                           # cloison
        W.box(((x0 + x1) / 2, 2.05, z0 + .02), (x1 - x0, .06, .05), cf)        # linteau au-dessus de la porte
        cx = (x0 + x1) / 2
        # la cuvette : pied, cuvette, abattant relevé, réservoir, bouton de chasse
        W.rbox((cx, .2, z1 - .38), (.34, .4, .44), .1, '#f4f2f8')
        W.cyl((cx, .4, z1 - .4), .2, .03, '#e2e0ea', seg=14)
        W.cyl((cx, .405, z1 - .4), .15, .01, '#9fc8e8', seg=14)                 # l'eau au fond
        W.rbox((cx, .62, z1 - .14), (.38, .42, .04), .02, '#ecebf2')           # abattant relevé
        W.rbox((cx, .82, z1 - .07), (.42, .36, .14), .04, '#f4f2f8')           # réservoir
        W.cyl((cx, 1.0, z1 - .07), .03, .015, '#c9c6dc', seg=10)               # bouton de chasse
        W.cyl((cx + .45, .75, z1 - .05), .055, .1, '#f8f8fc', seg=10, M=rot_x(90))  # papier toilette
        W.box((cx + .45, .75, z1 - .02), (.02, .02, .06), '#9a98a8')
        SOLIDS.append([cx - .2, cx + .2, z1 - .6, z1, True, .45])                # on ne marche pas dans la cuvette
    for (ux, uz) in URINOIRS:                                                   # urinoirs (mur ouest des hommes)
        W.rbox((ux + .1, .95, uz), (.2, .62, .44), .08, '#f4f2f8')
        W.rbox((ux + .17, .7, uz), (.12, .12, .32), .05, '#e8e6ee')
        W.cyl((ux + .05, 1.4, uz), .02, .18, '#9a9aa8', seg=6)
        W.box((ux + .3, 1.05, uz + .4), (.5, .9, .03), '#9a9aa8')              # séparation
    for zone, lv in LAVABOS.items():                                           # lavabos + robinets + miroir
        for (lx, lz) in lv:
            s = 1 if zone == 'wc_h' else 1
            W.rbox((lx, .82, lz + .05), (.6, .14, .44), .05, '#f4f2f8')
            W.cyl((lx, .87, lz + .07), .17, .02, '#d8e2ec', seg=14)              # la vasque
            W.cyl((lx, .9, lz - .1), .02, .2, '#b9bcc9', seg=6)                  # le robinet
            W.box((lx, 1.08, lz - .03), (.03, .03, .16), '#b9bcc9')
            W.rbox((lx + .25, .98, lz - .1), (.07, .12, .07), .02, '#ff9ad0' if zone == 'wc_f' else '#7fd0ff')  # savon
            W.box((lx, .4, lz - .05), (.08, .8, .08), '#cfd2dc')                 # le pied
        x0 = min(p[0] for p in lv) - .5
        x1 = max(p[0] for p in lv) + .5
        zm = {'wc_h': 30.915, 'wc_f': 35.515}[zone] + .013          # collé à la face du mur (plus dans le mur)
        W.box(((x0 + x1) / 2, 1.65, zm), (x1 - x0, .95, .02), '#9fb3c8' if zone == 'wc_h' else '#b8a8c8')
        for xx in np.arange(x0 + .25, x1, .45):
            G.ell((xx, 2.18, zm + .02), .03, '#fff2d6', seg=6, rings=3)
    W.box((-34.4, 1.05, 31.0), (.3, .55, .2), '#c9cdd6')                       # sèche-mains (hommes)
    W.box((-30.4, 1.05, 37.95), (.3, .55, .2), '#c9cdd6')                      # sèche-mains (femmes)
    Fa('E', -43.7 + .005).text('HOMMES', 34.3, 2.6, .05, 9, '#7fd0ff', 'BebasNeue-Regular.ttf', halo=True)
    Fa('S', 38.1 - .005).text('FEMMES', -31.0, 2.6, .05, 9, '#ff9fd6', 'BebasNeue-Regular.ttf', halo=True)
    DATA['cabines'] = CABINES
    DATA['urinoirs'] = URINOIRS
    DATA['lavabos'] = LAVABOS


def _morceaux(a0, a1, trous):
    """découpe [a0, a1] autour des ouvertures : renvoie (pleins, trous) ; trous = (b0, b1, hauteur)."""
    pleins, cur = [], a0
    for b0, b1, hp in sorted(trous):
        if b0 > cur + 1e-6:
            pleins.append((cur, b0))
        cur = max(cur, b1)
    if a1 > cur + 1e-6:
        pleins.append((cur, a1))
    return pleins


def creux(x0, x1, z0, z1, h, col, cote_porte, d0, d1, tag, interieur, door_h=3.0, t=.4, ouvertures=()):
    """murs + toit separe (cache quand on est dedans). Retourne (toit, solide_porte, Fa_facade).
    ouvertures : portes en plus dans les autres murs, (cote, a0, a1, hauteur) avec cote 'N', 'S', 'W' ou 'E'
    (a0, a1 : le long du mur)."""
    if cote_porte == 'W':
        fx0, fx1, ox0, ox1 = x0, x0 + t, x1 - t, x1
    else:
        fx0, fx1, ox0, ox1 = x1 - t, x1, x0, x0 + t
    cote_o = 'E' if cote_porte == 'W' else 'W'
    tr = {k: [(a, b, hp) for (c, a, b, hp) in ouvertures if c == k] for k in 'NSEW'}
    bloc(fx0, fx1, 0, h, z0, d0, col)
    bloc(fx0, fx1, 0, h, d1, z1, col)
    bloc(fx0, fx1, door_h, h, d0, d1, col, solide=False)
    door = solid(fx0, fx1, d0, d1, 3.0)
    door[4] = False
    for a, b in _morceaux(z0, z1, tr[cote_o]):
        bloc(ox0, ox1, 0, h, a, b, col)
    for a, b, hp in tr[cote_o]:
        bloc(ox0, ox1, hp, h, a, b, col, solide=False)
    for a, b in _morceaux(x0, x1, tr['S']):
        bloc(a, b, 0, h, z0, z0 + t, col)
    for a, b, hp in tr['S']:
        bloc(a, b, hp, h, z0, z0 + t, col, solide=False)
    for a, b in _morceaux(x0, x1, tr['N']):
        bloc(a, b, 0, h, z1 - t, z1, col)
    for a, b, hp in tr['N']:
        bloc(a, b, hp, h, z1 - t, z1, col, solide=False)
    # habillage interieur
    e = .03
    if cote_porte == 'W':
        W.box(((fx1 + e / 2 + .005), h / 2, (z0 + d0) / 2), (e, h, d0 - z0 - 2 * t), interieur)
        W.box(((fx1 + e / 2 + .005), h / 2, (d1 + z1) / 2), (e, h, z1 - d1 - 2 * t), interieur)
        xo_in = ox0 - e / 2 - .005
    else:
        W.box((fx0 - e / 2 - .005, h / 2, (z0 + d0) / 2), (e, h, d0 - z0 - 2 * t), interieur)
        W.box((fx0 - e / 2 - .005, h / 2, (d1 + z1) / 2), (e, h, z1 - d1 - 2 * t), interieur)
        xo_in = ox1 + e / 2 + .005
    for a, b in _morceaux(z0 + t, z1 - t, tr[cote_o]):
        W.box((xo_in, h / 2, (a + b) / 2), (e, h, b - a), interieur)
    for a, b, hp in tr[cote_o]:
        W.box((xo_in, (hp + h) / 2, (a + b) / 2), (e, h - hp, b - a), interieur)
    for zz, k in ((z0 + t + e / 2 + .005, 'S'), (z1 - t - e / 2 - .005, 'N')):
        for a, b in _morceaux(x0 + t, x1 - t, tr[k]):
            W.box(((a + b) / 2, h / 2, zz), (b - a, h, e), interieur)
        for a, b, hp in tr[k]:
            W.box(((a + b) / 2, (hp + h) / 2, zz), (b - a, h - hp, e), interieur)
    pc = dark(col, .7)
    e2 = .09
    for zz, k in ((z0 - e2 / 2, 'S'), (z1 + e2 / 2, 'N')):
        for a, b in _morceaux(x0 - e2, x1 + e2, tr[k]):
            W.box(((a + b) / 2, .45, zz), (b - a, .9, e2), pc)
    xo = x1 + e2 / 2 if cote_porte == 'W' else x0 - e2 / 2
    for a, b in _morceaux(z0, z1, tr[cote_o]):
        W.box((xo, .45, (a + b) / 2), (e2, .9, b - a), pc)
    xf = x0 - e2 / 2 if cote_porte == 'W' else x1 + e2 / 2
    W.box((xf, .45, (z0 + d0) / 2), (e2, .9, d0 - z0), pc)
    W.box((xf, .45, (d1 + z1) / 2), (e2, .9, z1 - d1), pc)
    roof = MB(ao=True)
    roof.rbox(((x0 + x1) / 2, h - .05, (z0 + z1) / 2), (x1 - x0 + .44, .34, z1 - z0 + .44), .12,
              mix(col, PAL['creme'], .5))
    toiture(x0, x1, z0, z1, h, col, mb=roof)
    cam(x0, h, z0, x1, h + .4, z1, tag)
    fa = Fa(cote_porte, fx0 if cote_porte == 'W' else fx1)
    return roof, door, fa


# ---------------------------------------------------------------------------
#  CONSTRUCTION
# ---------------------------------------------------------------------------
def remplir_rayon(prods, niveaux, u0, u1, pos_avant, pos_arriere, M, bord, seed=0, axe='x'):
    """remplit une etagere comme dans un vrai magasin : chaque produit a plusieurs facings cote a cote,
    une rangee devant + une derriere, quelques trous (rupture), de petites rotations, et une etiquette de prix
    au bord de l'etagere sous chaque groupe. Les plus grands produits vont en bas."""
    import boissons as BO
    r = random.Random(seed)
    items = sorted(prods, key=lambda p: -BO.taille(p))
    L = u1 - u0
    gap = .012
    avail = L * len(niveaux)
    S = sum(BO.largeur(p) + gap for p in items)
    base = max(1, int(avail * .9 / S))
    plan = [[p, max(1, min(7, base + r.choice((-1, 0, 0, 1))))] for p in items]

    def placer(plan):
        out, lv, u = [], 0, u0
        for p, f in plan:
            w = BO.largeur(p) + gap
            grp = []
            for _ in range(f):
                if u + w > u1:
                    lv += 1
                    u = u0
                    if lv >= len(niveaux):
                        return None
                grp.append((lv, u + w / 2))
                u += w
            out.append((p, grp))
        return out

    res = placer(plan)
    while res is None:
        big = max(plan, key=lambda e: e[1])
        if big[1] <= 1:
            plan = plan[:-1]
        else:
            big[1] -= 1
        res = placer(plan)
    # agrandit si on a de la place
    for _ in range(40):
        e = r.choice(plan)
        e[1] += 1
        t = placer(plan)
        if t is None:
            e[1] -= 1
        else:
            res = t
    for p, grp in res:
        for i, (lv, u) in enumerate(grp):
            y = niveaux[lv]
            for rang, fn in ((0, pos_avant), (1, pos_arriere)):
                if r.random() < (.05 if rang == 0 else .1):
                    continue        # rupture de stock
                jit = r.uniform(-7, 7) if not BO.PROFILS.get(p.forme, {}).get('alu') else r.uniform(-25, 25)
                BO.modele(p, W, fn(u, y), M @ rot_y(jit), seg=10)
        # etiquette de prix au bord, sous le premier facing du groupe
        lv, u = grp[0]
        y = niveaux[lv]
        c = pos_avant(u, y)
        bx, bz = bord
        promo = r.random() < .18
        ex, ey, ez = c[0] + bx, y - .035, c[2] + bz
        if axe == 'z':
            W.box((ex, ey, ez), (.012, .045, .085), '#ffe14a' if promo else '#f6f6f2')
            W.box((ex + (.004 if bx > 0 else -.004), ey - .012, ez), (.006, .012, .07), '#d6262f' if promo else '#2f5fae')
        else:
            W.box((ex, ey, ez), (.085, .045, .012), '#ffe14a' if promo else '#f6f6f2')
            W.box((ex, ey - .012, ez + (.004 if bz > 0 else -.004)), (.07, .012, .006), '#d6262f' if promo else '#2f5fae')


def passage_et_skatepark():
    """une ruelle entre l'immeuble et la boite mene au skatepark, ou on boit avant la boite."""
    # ruelle
    W.ground(-26, -12, -1, 8, '#4c4a62', .009)
    for xx in np.arange(-25, -12, 2.0):
        W.ground(xx, xx + .06, -1, 8, '#5c5a74', .014)
    fn = Fa('N', -1)
    fs = Fa('S', 8)
    for (u, y, c) in ((-23.5, 1.2, '#ff5fb7'), (-19.0, 1.0, '#5fe9ff'), (-15.2, 1.3, '#ffd166')):
        tag(fn, u, y, c)
    for (u, y, c) in ((-24.0, 1.1, '#8fd14f'), (-20.4, 1.3, '#ff8a2a')):
        tag(fs, u, y, c)
    affiche(fn, -17.2, 1.7, 1.2, 1.6, '#5f8fff', '#ffd166', 'rond')
    # neon "SKATEPARK" + fleche sur le mur de la boite, visible depuis la rue
    fs.box(W, -15.5, 4.1, .06, 4.6, 1.2, .1, '#1c1b2a', r=.08)
    fs.text('SKATEPARK', -15.0, 4.12, .12, 46, '#7dffb0', 'BebasNeue-Regular.ttf', halo=True)
    fs.poly(G, [(-17.55, 4.12), (-17.1, 4.45), (-17.1, 3.8)], .13, '#7dffb0')
    fs.box(G, -16.95, 4.12, .13, .35, .16, .01, '#7dffb0')
    for u in (-22.0, -14.0):
        fs.box(W, u, 3.2, .18, .16, .16, .3, '#3a3d5a')
        fs.ell(G, u, 3.1, .3, (.12, .07, .12), '#ffe6a0', seg=8, rings=4)
    # --- le skatepark
    X0, X1, Z0, Z1 = -66.0, -26.0, -33.0, 19.0
    # V26 : béton plus sombre et taché (avant : presque blanc sous les projecteurs, on aurait dit une patinoire)
    W.ground(X0, X1, Z0, Z1, '#66647a', .009)
    for xx in np.arange(X0 + 4, X1, 4.0):
        W.ground(xx, xx + .06, Z0, Z1, '#4f4d62', .014)
    for zz in np.arange(Z0 + 4, Z1, 4.0):
        W.ground(X0, X1, zz, zz + .06, '#4f4d62', .014)
    for _ in range(70):                                     # taches, traces de roues, chewing-gums
        x, z = rnd.uniform(X0 + 1, X1 - 1), rnd.uniform(Z0 + 1, Z1 - 1)
        W.disc((x, .011, z), rnd.uniform(.15, .9), mix('#66647a', rnd.choice(['#3e3c4c', '#7a7890', '#4a4858']), rnd.uniform(.3, .6)), 10)
    # mur de graffitis au sud
    bloc(X0, X1, 0, 2.7, -33.4, -32.9, '#9a96ad', r=.06)
    fg = Fa('N', -32.9)
    couleurs = ['#ff5fb7', '#5fe9ff', '#ffd166', '#8fd14f', '#ff8a2a', '#b37aff', '#ff5f5f']
    u = X0 + 2.0
    while u < X1 - 2:
        c1, c2 = rnd.sample(couleurs, 2)
        fg.box(W, u, 1.3, .02, rnd.uniform(2.2, 3.6), rnd.uniform(1.2, 2.0), .02, mix(c1, '#2a2a36', .15), r=.4)
        for _ in range(4):
            fg.ell(W, u + rnd.uniform(-1.2, 1.2), 1.3 + rnd.uniform(-.5, .5), .05,
                   (rnd.uniform(.2, .45), rnd.uniform(.15, .35), .03), c2, seg=10, rings=4)
        tag(fg, u + rnd.uniform(-.6, .6), rnd.uniform(.9, 1.6), rnd.choice(couleurs))
        u += rnd.uniform(3.6, 5.0)
    fg.text('SKATE OR DIE', -46.0, 2.2, .07, 40, '#ffffff', 'BebasNeue-Regular.ttf')
    # grillage a l'ouest
    for zz in np.arange(Z0, Z1 + .1, 2.6):
        W.cyl((X0, 0, zz), .05, 2.4, '#6a6a80', seg=6)
    for y in (.1, 1.2, 2.35):
        W.box((X0, y, (Z0 + Z1) / 2), (.04, .04, Z1 - Z0), '#6a6a80')
    for zz in np.arange(Z0, Z1, .65):
        W.box((X0, 1.2, zz), (.015, 2.3, .015), '#55556a')
    solid(X0 - .15, X0 + .15, Z0, Z1, 2.4)
    # projecteurs (vraies lumieres)
    for (x, z) in ((-40.0, -14.0), (-58.0, 4.0), (-36.0, 11.0)):
        W.cyl((x, 0, z), .2, .4, PAL['metal'], seg=10)
        W.cyl((x, .4, z), .1, 5.6, PAL['metal'], seg=8, r2=.07)
        W.rbox((x, 6.05, z), (.9, .3, .5), .06, '#3a3d5a')
        G.box((x, 5.88, z), (.75, .04, .38), '#f4fbff')
        CIRCLES.append((x, z, .22, 6))
        RD.add_light((x, 5.4, z), (.85, .92, 1.0), 15, .62)
    # rail de grind
    W.capsule((-52.0, .42, -4.0), (-52.0, .42, 4.0), .04, '#c9c6dc', seg=8, rings=3)
    for zz in (-3.6, 0.0, 3.6):
        W.box((-52.0, .21, zz), (.06, .42, .06), '#9a98ae')
    solid(-52.08, -51.92, -4.0, 4.0, .45)
    # table de pique-nique (on boit avant la boite)
    for (x, z) in ((-30.6, -24.5), (-62.5, 12.0)):
        W.rbox((x, .74, z), (1.8, .07, .8), .02, PAL['bois'])
        for s_ in (-1, 1):
            W.rbox((x, .44, z + s_ * .7), (1.8, .05, .3), .02, PAL['bois'])
            W.box((x + s_ * .7, .37, z), (.07, .74, 1.6), '#6a5a48')
        solid(x - .9, x + .9, z - .85, z + .85, .78)
        for k in range(3):
            BO_ = __import__('boissons')
            BO_.modele(BO_.PAR_KEY[rnd.choice(['vody_lemon', 'heinikan50', 'costaude', 'carton', 'vody_fruity'])], W,
                       (x + rnd.uniform(-.7, .7), .775, z + rnd.uniform(-.25, .25)), seg=8)
    Banc(-29.6, -12.0, 270, False)
    Banc(-62.8, -3.0, 90, False)
    Banc(-46.0, 16.6, 180, False)
    DATA['SKATEPARK'] = (X0, X1, Z0, Z1)


def construire():
    # ===================== SOLS =====================
    W.ground(-90, 90, -60, 90, PAL['sol'], 0.0)
    # rue pietonne : grandes dalles
    W.ground(-12, 14, -35, 38.5, PAL['joint'], .006)
    zz = -35.0
    row = 0
    T = 1.0
    while zz < 38.5:
        xx = -12.0 - (T / 2 if row % 2 else 0)
        while xx < 14:
            a = max(xx, -12.0) + .045
            b = min(xx + T, 14.0) - .045
            if b > a:
                col = mix(PAL['pave'], PAL['pave2'], rnd.random())
                if rnd.random() < .06:
                    col = mix(col, '#8a86ad', .5)
                W.ground(a, b, zz + .045, min(zz + T, 38.5) - .045, col, .013)
            xx += T
        zz += T
        row += 1
    # bande de dalles claires le long des facades
    for xb in (-11.6, 13.6):
        W.ground(xb - .4, xb + .4, -35, 38.5, mix(PAL['pave'], '#a9a5c6', .35), .02)
    # caniveau central decoratif
    for zc in range(-34, 38, 6):
        W.disc((1.0, .02, zc + 2.0), .4, '#55526f', 14)
        W.disc((1.0, .027, zc + 2.0), .32, '#6a6789', 14)
    # route
    W.ground(-90, 90, 42, 54, PAL['asphalte'], .006)
    for k in range(40):
        x = rnd.uniform(-80, 80)
        W.ground(x, x + rnd.uniform(1, 4), 42.5 + rnd.uniform(0, 10), 42.5 + rnd.uniform(0, 10) + .6,
                 PAL['asphalte2'], .013)
    for xx in range(-88, 88, 6):
        W.ground(xx, xx + 3, 47.9, 48.1, PAL['ligne'], .02)
    W.ground(-90, 90, 42.35, 42.5, PAL['ligne'], .02)
    W.ground(-90, 90, 53.5, 53.65, PAL['ligne'], .02)
    # passage pieton : bandes paralleles a la route, alignees en travers (comme en vrai)
    zb = 43.0
    while zb < 53.0:
        W.ground(-4.5, 6.5, zb, zb + .5, '#e9e1cf', .02)
        zb += 1.0
    for xx in (-30, 30):
        W.disc((xx, .027, 45), .45, '#2a2c46', 14)
        W.disc((xx, .034, 45), .37, '#3c3e60', 14)
    # trottoirs + bordures
    W.ground(-90, 90, 38.5, 42, PAL['trottoir'], .006)
    W.ground(-90, 90, 54, 58, PAL['trottoir'], .006)
    for zb in (42.05, 53.95):
        W.rbox((0, .07, zb), (180, .14, .16), .04, PAL['bordure'])
    for xx in range(-88, 90, 3):
        W.ground(xx, xx + .05, 38.5, 42, dark(PAL['trottoir'], .9), .013)
        W.ground(xx, xx + .05, 54, 58, dark(PAL['trottoir'], .9), .013)
    # parc
    W.ground(14, 32, -35, -2.6, PAL['herbe'], .006)
    for _ in range(26):
        x, z = rnd.uniform(15, 31), rnd.uniform(-34, -4)
        W.disc((x, .013, z), rnd.uniform(.6, 1.6), rnd.choice([PAL['herbe2'], PAL['herbe3']]), 14)
    W.ground(14, 32, -19.6, -14.4, PAL['allee'], .02)
    W.ground(21, 25, -35, -2.6, PAL['allee'], .02)
    for zb in (-19.6, -14.4):
        W.ground(14, 32, zb - .08, zb + .08, PAL['pierre'], .027)
    for xb in (21, 25):
        W.ground(xb - .08, xb + .08, -35, -2.6, PAL['pierre'], .027)
    for _ in range(70):
        x, z = rnd.uniform(15, 31), rnd.uniform(-34, -4)
        if 20.5 < x < 25.5 or -20 < z < -14:
            continue
        G.ell((x, .1, z), (.06, .06, .06), rnd.choice(['#ffd6e6', '#fff0b3', '#ffffff', '#c9b6ff']), seg=6, rings=3)
        W.cyl((x, 0, z), .012, .1, PAL['feuille2'], seg=4)
    # parking
    W.ground(14, 32, -2.6, 16, '#3a3c5c', .006)
    for xx in (17, 21, 25, 29):
        W.ground(xx, xx + .12, 3, 9, PAL['ligne'], .013)
        W.ground(xx, xx + .12, 10, 15.5, PAL['ligne'], .013)
    for xx in (19, 23, 27):
        for zs in (3.4, 15.1):
            W.rbox((xx, .07, zs), (1.4, .14, .22), .05, '#a9a5c6')

    # ===================== LA BOITE : LE VELOURS =====================
    club_col = '#8e2f4d'
    roof, door, fa = creux(-32, -12, 8, 36, 8.0, club_col, 'E', 25.5, 28.5, 'club', '#3b2046',
                           ouvertures=[('W', 28.8, 30.2, 2.5), ('W', 33.0, 34.2, 2.5), ('N', -31.4, -30.2, 2.5)])
    DATA['club_roof'] = roof
    DATA['club_door'] = door
    DATA['CLUB'] = (-32, -12, 8, 36)
    W.ground(-31.6, -12.4, 8.4, 35.6, '#241830', .006)
    # pilastres sur la facade
    for z in (9.5, 13.5, 17.5, 21.5, 31.5, 34.5):
        fa.box(W, z, 4.0, .08, .6, 8.0, .16, dark(club_col, .8), r=.05)
    # marquise + neon
    fa.box(W, 27.0, 3.25, .9, 5.2, .22, 1.8, '#2a1530', r=.08)
    fa.box(G, 27.0, 3.12, 1.8, 5.2, .05, .04, '#ff5fb7')
    for k in range(9):
        fa.ell(G, 24.6 + k * .6, 3.05, 1.75, .06, '#ffe6a0', seg=6, rings=4)
    for z in (25.3, 28.7):
        fa.box(G, z, 1.5, .06, .1, 3.0, .06, '#ff5fb7')
    fa.box(G, 27.0, 3.0, .06, 3.5, .1, .06, '#ff5fb7')
    fa.box(W, 27.0, 5.2, .1, 10.0, 2.2, .14, '#2a1030', r=.12)
    fa.box(G, 27.0, 4.12, .19, 10.0, .07, .03, '#ff5fb7')
    fa.box(G, 27.0, 6.28, .19, 10.0, .07, .03, '#ff5fb7')
    for k in range(17):
        fa.ell(G, 22.3 + k * .59, 6.5, .2, .07, '#ffe6a0', seg=6, rings=4)
    fa.text('Le Velours', 27.6, 5.3, .22, 58, '#ff8fd0', 'Pacifico-Regular.ttf', halo=True)
    logo_levres(fa, 23.3, 5.25, .22)
    fa.text('CLUB', 27.0, 4.5, .22, 18, '#ffd1ee', 'Monoton-Regular.ttf', halo=True)
    RD.add_light((-10.6, 3.4, 27), (1.0, .3, .75), 9, 1.4)
    W.ground(-12, -9.0, 25.5, 28.5, '#9a1f38', .02)
    W.ground(-12, -9.0, 25.4, 25.5, '#e0b44c', .027)
    W.ground(-12, -9.0, 28.5, 28.6, '#e0b44c', .027)
    # cordon de la file d'attente (poteaux dores + corde de velours)
    posts = [3 + i * 3.5 for i in range(7)] + [24.5]
    for zz in posts:
        W.cyl((-9.0, 0, zz), .16, .08, '#c9a227', seg=10)
        W.cyl((-9.0, 0, zz), .045, 1.0, '#d9b23a', seg=8)
        W.ell((-9.0, 1.04, zz), .085, '#f0cc55', seg=8, rings=5)
    for a, b in zip(posts[:-1], posts[1:]):
        mid = (a + b) / 2
        W.capsule((-9.0, .95, a), (-9.0, .72, mid), .04, '#a8183a', seg=6, rings=3)
        W.capsule((-9.0, .72, mid), (-9.0, .95, b), .04, '#a8183a', seg=6, rings=3)
    solid(-9.12, -8.88, 3, 24.5, 1.0)
    CIRCLES.append((-9.0, 3, .15, 1.0))
    # interieur (V14, plan d'Enzo) : voir club_interieur()
    DATA['club_lights'] = [RD.add_light((x, 6.5, z), (1, 0, 1), 10, 1.2)
                           for x, z in ((-26, 19), (-26, 31), (-18, 19), (-18, 31))]
    club_interieur()

    # ===================== IMMEUBLE A L'OUEST DE LA RUE =====================
    trim = immeuble(-26, -12, -35, -1, 13, '#9a8fb8', 'E', 4.6, volet='#5f7fae', balcon_p=.4, lit_p=.55)
    passage_et_skatepark()
    fa = Fa('E', -12)
    for z in (-30, -22, -14, -7.5):
        porte(fa, z + .8, rnd.choice(['#4f6f9e', '#7d4a6a', '#3f7a6a', '#9a5a3a']), trim)
    for z in (-26, -10):
        fa.box(G, z, 1.8, .1, 1.6, 2.0, .02, rnd.choice(['#ffb6cf', '#a9d8ff', '#ffe08a']))
        fa.box(W, z, 1.8, .06, 1.8, 2.2, .04, '#efe3c8')

    # ===================== LE PAKPAK =====================
    import boissons as BO
    pak_col = '#e8c547'
    roof, door, fa = creux(14, 30, 16, 36, 5.0, pak_col, 'W', 24, 27, 'pak', '#f3ead5')
    DATA['pak_roof'] = roof
    DATA['pak_door'] = door
    DATA['PAK'] = (14, 30, 16, 36)
    for ix, xx in enumerate(np.arange(14.4, 29.6, 1.0)):
        for iz, zz in enumerate(np.arange(16.4, 35.6, 1.0)):
            col = '#e9e2d0' if (ix + iz) % 2 == 0 else '#9cc3c0'
            W.ground(xx, min(xx + 1, 29.6), zz, min(zz + 1, 35.6), col, .006)
    W.ground(14.4, 17.0, 24.0, 27.0, '#6a6789', .013)
    # vitrines + enseigne + stores (facade ouest)
    for (a, b) in ((17.0, 23.4), (27.6, 35.0)):
        fa.box(W, (a + b) / 2, 1.85, .05, b - a + .3, 2.6, .12, '#f7f2e4')
        fa.box(G, (a + b) / 2, 1.85, .1, b - a, 2.3, .04, '#fff6d2')
        for k in range(1, 3):
            fa.box(W, a + (b - a) * k / 3, 1.85, .13, .08, 2.3, .03, '#f7f2e4')
    for u_ in (23.93, 27.07):
        fa.box(W, u_, 1.5, .04, .14, 3.05, .1, '#f7f2e4')
    fa.box(W, 25.5, 3.02, .04, 3.3, .12, .1, '#f7f2e4')
    fa.box(W, 26.0, 4.0, .1, 19.6, 1.3, .18, '#d9433b', r=.08)
    fa.box(G, 26.0, 3.33, .2, 19.6, .05, .03, '#fff27a')
    fa.box(G, 26.0, 4.67, .2, 19.6, .05, .03, '#fff27a')
    fa.text('PAKPAK', 27.4, 4.02, .22, 78, '#fff27a', 'Baloo2.ttf', halo=True)
    logo_pakpak(fa, 21.6, 4.0, .2)
    logo_pakpak(fa, 33.2, 4.0, .2)
    # neon "ouvert 24/7" dans la vitrine + autocollants
    fa.box(W, 31.3, 2.55, .12, 1.7, .55, .03, '#1c1b2a', r=.05)
    fa.text('OUVERT 24/7', 31.3, 2.55, .15, 15, '#5fe9ff', 'Monoton-Regular.ttf', halo=True)
    fa.box(W, 20.2, 2.35, .12, 1.5, .5, .03, '#1c1b2a', r=.05)
    fa.text('ÉPICERIE · ALCOOL\nSNACKS · CB DÈS 1 €', 20.2, 2.35, .15, 9, '#ffb04d', 'BebasNeue-Regular.ttf')
    fa.box(W, 28.4, .95, .12, .32, .32, .02, '#ffffff', r=.15)
    fa.box(W, 28.4, .95, .13, .26, .26, .02, '#d9433b', r=.12)
    fa.text('-18', 28.4, .95, .145, 9, '#ffffff', 'BebasNeue-Regular.ttf')
    fa.box(W, 22.6, .95, .12, .42, .28, .02, '#2f5fae', r=.04)
    fa.text('CB', 22.6, .95, .135, 10, '#ffffff', 'BebasNeue-Regular.ttf')
    n = 12
    for k in range(n):
        u = 17.0 + k * (6.4 / n) + 3.2 / n
        fa.box(W, u, 3.18, .45, 6.4 / n + .01, .05, .9, ('#d9433b', '#f6efe0')[k % 2], tilt=-25)
        u2 = 27.6 + k * (7.4 / n) + 3.7 / n
        fa.box(W, u2, 3.18, .45, 7.4 / n + .01, .05, .9, ('#d9433b', '#f6efe0')[k % 2], tilt=-25)
    RD.add_light((12.5, 3.4, 25.5), (1.0, .9, .6), 8, 1.0)
    DATA['pak_lights'] = [RD.add_light((19, 4.6, 24), (.85, .95, 1.0), 11, .36),     # V26 : un peu moins cramé
                          RD.add_light((26, 4.6, 26), (.85, .95, 1.0), 11, .36)]
    for xx in (17.5, 21.0, 24.5, 27.5):
        G.rbox((xx, 4.75, 25.5), (.25, .08, 17), .03, '#f4fbff')
        W.box((xx, 4.83, 25.5), (.35, .06, 17.2), '#c9cdd6')
    VERRE = MB()
    DATA['verre'] = VERRE
    # --- distributeur de billets (facade sud, cote parking)
    fs = Fa('S', 16)
    fs.box(W, 18.5, 1.2, .1, .9, 1.6, .2, '#3a3d5a', r=.06)
    fs.box(G, 18.5, 1.45, .21, .5, .35, .01, '#7fd0ff')
    fs.box(W, 18.5, 1.05, .25, .6, .06, .12, '#c9c6dc')
    fs.box(G, 18.5, .9, .22, .3, .03, .01, '#3dff8c')
    fs.box(W, 18.5, 2.15, .22, .9, .25, .06, '#3f7dd6')
    fs.text('DAB', 18.5, 2.15, .26, 18, '#ffffff')
    DATA['dab'] = (18.5, 15.2)
    # --- comptoir (pres de l'entree, cote nord) + zone du gerant
    bloc(15.0, 19.0, 0, 1.0, 28.7, 29.6, '#5d7f9a', r=.08)
    W.rbox((17.0, 1.03, 29.15), (4.1, .07, 1.0), .03, '#efefef')
    W.rbox((15.9, 1.25, 29.25), (.5, .38, .42), .06, '#2f3040')
    G.box((15.9, 1.33, 29.03), (.32, .14, .02), '#3dff8c')
    W.rbox((15.9, 1.08, 28.95), (.42, .04, .2), .01, '#4a4b5e')
    W.rbox((18.45, 1.48, 29.3), (.55, .9, .5), .08, '#22232e')
    G.ell((18.45, 1.62, 29.04), .06, '#ff9933', seg=6, rings=4)
    W.rbox((18.45, 1.12, 29.0), (.3, .04, .2), .01, '#4a4b5e')
    for k in range(5):
        W.cyl((18.95, 1.07 + k * .055, 29.35), .04, .05, '#f6f2ea', seg=8, r2=.045)
    W.rbox((17.1, .55, 28.62), (1.7, .88, .12), .03, '#d9433b')
    for k in range(14):
        W.rbox((16.35 + (k % 7) * .23, .3 + (k // 7) * .35, 28.55), (.18, .25, .06), .02,
               rnd.choice(['#ffd166', '#8fd14f', '#ff5f8f', '#5fb7ff', '#ffffff']))
    W.rbox((19.5, .55, 29.15), (.95, .9, .06), .03, '#8fa2b8')
    W.cyl((19.02, 0, 29.15), .03, 1.0, PAL['metal'], seg=6)
    bloc(20.0, 20.35, 0, 1.25, 28.7, 35.6, '#8fa2b8', r=.05)
    for k in range(8):
        W.rbox((20.18, 1.3 + (k % 2) * .12, 31 + k * .55), (.25, .1, .4), .02, rnd.choice(['#efe3c8', '#d9433b', '#2a2a36']))
    # etagere des spiritueux (mur nord, derriere le comptoir)
    bloc(14.6, 19.8, 0, 2.4, 35.05, 35.6, '#6a4a3a', r=.04)
    G.box((17.2, 1.4, 35.08), (5.0, 2.0, .02), '#ffe6c8')
    remplir_rayon(BO.par_cat(['spiritueux']), (.5, 1.05, 1.6, 2.15), 14.85, 19.6,
                  lambda u, y: (u, y, 34.82), lambda u, y: (u, y, 35.0), rot_y(180), (0, -.2), seed=11)
    for lvl in (.5, 1.05, 1.6, 2.15):
        W.box((17.2, lvl - .02, 34.85), (5.2, .04, .45), '#4a3328')
    W.rbox((14.47, 2.5, 32.0), (.08, .6, 1.0), .03, '#1a1a22')
    G.box((14.52, 2.5, 32.0), (.02, .48, .86), '#5f8fff')
    W.cyl((14.8, 0, 31.6), .2, .6, '#3a3b55', seg=10)
    W.cyl((14.8, .6, 31.6), .26, .08, '#d9433b', seg=12)
    G.ell((29.2, 4.3, 16.8), .12, '#ff4a5a', seg=6, rings=4)
    W.ell((29.4, 4.2, 35.3), (.3, .3, .1), '#c9e0ff', seg=12, rings=6)
    # --- frigos le long du mur est
    FRIGOS = [(17.0, 22.0, 'bieres'), (22.2, 25.6, 'fortes'), (25.8, 30.6, 'vody'), (30.8, 35.0, 'softs')]
    for (z0, z1, cat) in FRIGOS:
        zc = (z0 + z1) / 2
        solid(28.95, 29.6, z0, z1, 2.4)
        cam(28.95, 0, z0, 29.6, 2.4, z1)
        W.box((29.55, 1.2, zc), (.1, 2.4, z1 - z0), '#a8b4c0')
        W.rbox((29.27, 2.36, zc), (.68, .12, z1 - z0), .03, '#a8b4c0')
        W.box((29.27, .05, zc), (.66, .1, z1 - z0), '#8f9aa6')
        for zs in (z0 + .03, z1 - .03):
            W.box((29.27, 1.2, zs), (.66, 2.4, .06), '#a8b4c0')
        G.box((29.49, 1.25, zc), (.02, 2.1, z1 - z0 - .2), '#e4f6ff')
        W.rbox((29.0, 2.55, (z0 + z1) / 2), (.12, .3, z1 - z0), .04, '#d9433b' if cat != 'vody' else '#2a1a3a')
        lvls = (.12, .62, 1.12, 1.62)
        for lvl in lvls:
            W.box((29.25, lvl - .02, (z0 + z1) / 2), (.6, .035, z1 - z0 - .15), '#c9d3dc')
        remplir_rayon(BO.par_cat([cat]), lvls, z0 + .1, z1 - .1, lambda u, y: (29.12, y, u),
                      lambda u, y: (29.34, y, u), rot_y(-90), (-.18, 0), seed=int(z0 * 7), axe='z')
        nd = max(2, int(round((z1 - z0) / 1.2)))
        for d in range(nd + 1):
            zz = z0 + (z1 - z0) * d / nd
            W.box((28.93, 1.2, zz), (.06, 2.35, .06), '#8f9aa6')
        for d in range(nd):
            za = z0 + (z1 - z0) * d / nd
            zb = z0 + (z1 - z0) * (d + 1) / nd
            VERRE.box((28.92, 1.2, (za + zb) / 2), (.02, 2.3, zb - za - .06), '#dff4ff')
            W.box((28.88, 1.2, zb - .18 if d % 2 == 0 else za + .18), (.04, .5, .04), '#c9c6dc')
        label = dict(BO.CATEGORIES)[cat]
        enseigne(label.upper(), (28.92, 2.55, (z0 + z1) / 2), 90, 16, '#ffffff' if cat != 'vody' else '#ffd166')
    # --- gondoles
    GONDOLES = [(21.4, 22.6, 'vins', 'aperos'), (24.9, 26.1, 'snacks', 'premix')]
    for (x0, x1, cat_w, cat_e) in GONDOLES:
        bloc(x0, x1, 0, 1.75, 18.0, 26.0, '#8fa2b8', r=.08)
        W.rbox(((x0 + x1) / 2, 1.82, 22.0), (x1 - x0 + .1, .1, 8.1), .04, '#d9433b')
        for cat, xs, side in ((cat_w, x0 - .05, -1), (cat_e, x1 + .05, 1)):
            lv = (.1, .62, 1.14)
            for lvl in lv:
                W.box((xs + side * .14, lvl - .02, 22.0), (.32, .04, 7.9), '#7b8ea4')
            remplir_rayon(BO.par_cat([cat]), lv, 18.12, 25.88,
                          lambda u, y, xs=xs, side=side: (xs + side * .22, y, u),
                          lambda u, y, xs=xs, side=side: (xs + side * .07, y, u),
                          rot_y(90 * side), (side * .085, 0), seed=int(xs * 13), axe='z')
            enseigne(dict(BO.CATEGORIES)[cat], (xs + side * .02, 1.97, 22.0), -90 * side, 14, '#ffffff')
        for zc in (17.85, 26.15):
            W.rbox(((x0 + x1) / 2, .8, zc), (x1 - x0 + .2, 1.6, .25), .06, '#d9433b')
            G.box(((x0 + x1) / 2, 1.3, zc + (-.13 if zc < 20 else .13)), (.8, .35, .01), '#fff27a')
    # --- le rayon NOURRITURE (au fond, côté frigo des softs) : bien reconnaissable (vert, gros panneau)
    x0, x1, z0, z1 = 23.2, 24.4, 29.7, 34.3
    zc, zl = (z0 + z1) / 2, z1 - z0
    bloc(x0, x1, 0, 1.75, z0, z1, '#6fa86a', r=.08)
    W.rbox(((x0 + x1) / 2, 1.82, zc), (x1 - x0 + .1, .1, zl + .1), .04, '#3f8a3a')
    for xs, side in ((x0 - .05, -1), (x1 + .05, 1)):
        lv = (.1, .62, 1.14)
        for lvl in lv:
            W.box((xs + side * .14, lvl - .02, zc), (.32, .04, zl - .1), '#5a8a56')
            G.box((xs + side * .3, lvl + .015, zc), (.012, .05, zl - .12), '#fff27a')        # bandeau prix
        remplir_rayon(BO.par_cat(['nourriture']), lv, z0 + .12, z1 - .12,
                      lambda u, y, xs=xs, side=side: (xs + side * .22, y, u),
                      lambda u, y, xs=xs, side=side: (xs + side * .07, y, u),
                      rot_y(90 * side), (side * .085, 0), seed=int(xs * 17) + 5, axe='z')
        enseigne('Nourriture', (xs + side * .02, 1.97, zc), -90 * side, 14, '#ffffff')
    for zz in (z0 - .15, z1 + .15):
        W.rbox(((x0 + x1) / 2, .8, zz), (x1 - x0 + .2, 1.6, .25), .06, '#3f8a3a')
        G.box(((x0 + x1) / 2, 1.3, zz + (-.13 if zz < zc else .13)), (.8, .35, .01), '#fff27a')
    # panneau suspendu NOURRITURE (on le voit de toute la boutique)
    W.cyl(((x0 + x1) / 2 - .5, 3.0, zc), .012, 1.9, PAL['metal'], seg=6)
    W.cyl(((x0 + x1) / 2 + .5, 3.0, zc), .012, 1.9, PAL['metal'], seg=6)
    W.rbox(((x0 + x1) / 2, 2.75, zc), (1.5, .42, .06), .05, '#3f8a3a')
    G.box(((x0 + x1) / 2, 2.75, zc + .035), (1.36, .3, .01), '#5fd46a')
    G.box(((x0 + x1) / 2, 2.75, zc - .035), (1.36, .3, .01), '#5fd46a')
    enseigne('NOURRITURE', ((x0 + x1) / 2, 2.75, zc - .05), 0, 22, '#ffffff')
    try:
        RD.add_light(((x0 + x1) / 2, 4.4, zc), (.95, 1.0, .9), 7, .3)      # le rayon est bien éclairé
    except Exception:
        pass
    DATA['rayon_nourriture'] = dict(centre=((x0 + x1) / 2, 1.0, zc), boite=(x0 - .4, x1 + .4, z0, z1))
    # palette de la pyramide promo (les canettes sont creees par le jeu)
    bloc(16.3, 17.7, 0, .14, 20.3, 21.7, '#b08a5a', r=.02)
    G.box((17.0, 1.55, 21.0), (.9, .4, .03), '#ff5f3a')
    W.cyl((17.0, 0, 21.72), .025, 1.4, PAL['metal'], seg=6)
    enseigne('PROMO !', (17.0, 1.55, 20.97), 0, 14, '#ffffff')
    DATA['pyramide'] = (17.0, .14, 21.0)
    DATA['RAYONS'] = [
        dict(nom='Frigo des bières', cats=['bieres'], zone=(27.5, 28.95, 17.0, 22.0), pt=(28.95, 1.2, 19.5)),
        dict(nom='Frigo des bières fortes', cats=['fortes'], zone=(27.5, 28.95, 22.2, 25.6), pt=(28.95, 1.2, 23.9)),
        dict(nom='Mur Vody', cats=['vody'], zone=(27.5, 28.95, 25.8, 30.6), pt=(28.95, 1.2, 28.2)),
        dict(nom='Frigo des softs', cats=['softs'], zone=(27.5, 28.95, 30.8, 35.0), pt=(28.95, 1.2, 32.9)),
        dict(nom='Rayon vins & bulles', cats=['vins'], zone=(20.2, 21.4, 18.0, 26.0), pt=(21.4, 1.0, 22.0)),
        dict(nom='Rayon apéritifs', cats=['aperos'], zone=(22.6, 23.7, 18.0, 26.0), pt=(22.6, 1.0, 22.0)),
        dict(nom='Rayon snacks', cats=['snacks'], zone=(23.8, 24.9, 18.0, 26.0), pt=(24.9, 1.0, 22.0)),
        dict(nom='Rayon prémix', cats=['premix'], zone=(26.1, 27.3, 18.0, 26.0), pt=(26.1, 1.0, 22.0)),
        dict(nom='Rayon nourriture', cats=['nourriture'], zone=(21.9, 23.2, 29.7, 34.3), pt=(23.2, 1.0, 32.0)),
        dict(nom='Rayon nourriture', cats=['nourriture'], zone=(24.4, 25.7, 29.7, 34.3), pt=(24.4, 1.0, 32.0)),
        dict(nom='Étagère des spiritueux', cats=['spiritueux'], zone=(14.6, 19.8, 33.2, 35.05), pt=(17.2, 1.3, 35.0),
             derriere=True),
    ]
    DATA['comptoir'] = (15.0, 19.0, 27.4, 28.7)
    # V15 : la vitrine des snus et des puffs, au bout du comptoir (meuble bas, dessus en verre, éclairé)
    bloc(19.15, 20.55, 0, .82, 28.75, 29.55, '#2a2d3e', r=.04)
    W.rbox((19.85, .84, 29.15), (1.44, .04, .84), .02, '#c9cdd6')
    VERRE.box((19.85, 1.08, 28.76), (1.38, .44, .015), '#dff4ff')                  # la vitre devant
    VERRE.box((19.85, 1.3, 29.15), (1.38, .015, .8), '#dff4ff')                    # le dessus vitré
    for sx in (19.17, 20.53):
        W.box((sx, 1.08, 29.15), (.03, .46, .82), '#c9cdd6')
    import boissons as BO_
    snus = [p for p in BO_.PRODUITS if p.special == 'snus']
    puffs = [p for p in BO_.PRODUITS if p.special == 'puff']
    for k, p in enumerate(snus):                                                    # les boîtes, en escalier
        x = 19.33 + k * .2
        G.cyl((x, .86, 28.98), .055, .022, p.c2, seg=12)
        G.cyl((x, .878, 28.98), .057, .014, p.c1, seg=12)
        G.cyl((x, .9, 29.2), .055, .022, p.c2, seg=12)
        G.cyl((x, .918, 29.2), .057, .014, p.c1, seg=12)
    for k, p in enumerate(puffs):                                                   # les puffs debout au fond
        x = 19.3 + k * .105
        G.rbox((x, .97, 29.42), (.04, .17, .025), .008, p.c1)
        G.rbox((x, 1.0, 29.42), (.041, .08, .026), .008, p.c2)
        G.rbox((x, 1.07, 29.42), (.024, .025, .016), .004, '#1c1c24')
    G.box((19.85, 1.24, 29.5), (1.3, .02, .02), '#9fe0ff')                          # la réglette lumineuse
    enseigne('SNUS · PUFF', (19.85, 1.42, 28.76), 0, 12, '#9fe0ff')
    DATA['vitrine_zone'] = (19.0, 20.8, 27.6, 28.75)
    DATA['zone_gerant'] = (14.4, 20.0, 29.6, 35.6)
    DATA['vue_bloque'] = [(21.4, 22.6, 18.0, 26.0), (24.9, 26.1, 18.0, 26.0), (16.3, 17.7, 20.3, 21.7),
                          (23.2, 24.4, 29.7, 34.3)]
    DATA['tv'] = (14.5, 32.0)

    # ===================== IMMEUBLES DU TOUR =====================
    immeuble(-80, -44.6, 20, 38, 11, '#7d6f9e', 'N', 3.8, lit_p=.45)     # raccourci (V14-V15) : l'aile ouest de la boîte
    immeuble(-60, -26, -46, -35, 14, '#6f86a8', 'N', 3.8, volet='#c47b5a')
    immeuble(-26, 0, -48, -35, 15, '#b86b77', 'N', 4.6, volet='#efe3c8', balcon_p=.5)
    immeuble(0, 22, -48, -35, 12, '#6f9a8a', 'N', 4.6, balcon_p=.3)
    immeuble(22, 46, -48, -35, 16, '#c08a5a', 'N', 4.6, volet='#5f7fae')
    immeuble(32, 46, -35, 16, 14, '#8a7bb0', 'W', 3.6, lit_p=.55)
    immeuble(30, 46, 16, 38, 9, '#b07a8e', 'N')
    immeuble(46, 80, 20, 38, 12, '#6a7fa0', 'N')
    # rangee de l'autre cote de la route (boutiques au rez-de-chaussee)
    xx = -80
    cols = ['#b86b77', '#6f86a8', '#d1a54a', '#7f9c84', '#8f7bb0', '#c47b5a', '#5d8f9e', '#b07a8e', '#d8c6a5']
    shops = {2: ('KEBAB', '#ff9a3a', ('#e8735a', '#f0e3c9')), 4: ('LAVERIE', '#5fd0ff', ('#3fa7a0', '#f0e3c9')),
             6: ('PHARMACIE', '#3dff8a', ('#4f9a6a', '#f0e3c9')), 8: ('BAR', '#ff5f7d', ('#8e5a9b', '#f0e3c9')),
             9: ('BOULANGERIE', '#ffd27a', ('#d1a54a', '#f6efe0'))}
    k = 0
    while xx < 80:
        w = rnd.choice([10, 12, 14, 16])
        h = rnd.choice([10, 13, 16, 19, 22])
        col = cols[k % len(cols)]
        shop = shops.get(k)
        escalier = (not shop) and k in (1, 5, 11) and h >= 13
        trim = immeuble(xx, xx + w, 58, 72, h, col, 'S', 4.8, volet=rnd.choice([None, '#efe3c8', '#5f7fae']),
                        balcon_p=0.0 if escalier else .35, skip_ground='S' if shop else '')
        fa = Fa('S', 58)
        if shop:
            name, neon, stripes = shop
            boutique(fa, xx + 1, xx + w - 1, name, neon, stripes, trim,
                     ferme=name == 'BOULANGERIE')      # V31 : la pharmacie (de garde) est ouverte, on y entre
            if name == 'PHARMACIE':
                DATA['pharmacie'] = (xx + 1, xx + w - 1)
                mid_ = xx + w / 2
                fa.box(W, mid_, 1.15, .15, 1.3, 2.3, .04, '#1c3a2a')          # la porte vitrée
                fa.box(G, mid_, 1.2, .18, 1.06, 2.04, .02, '#c8ffe0')
                fa.box(W, mid_ + .38, 1.1, .21, .05, .3, .04, '#d8dde6')       # la poignée
                fa.text('DE GARDE', mid_ + 2.6, 1.95, .2, 16, '#3dff8a', 'BebasNeue-Regular.ttf', halo=True)
            if name == 'BAR':
                carotte_tabac(fa, xx + w - 1.6, 4.3)
            if name == 'PHARMACIE':
                croix_pharmacie(fa, xx + 1.2, 4.6)
            RD_glow = mix(neon, '#ffffff', .3)
        else:
            porte(fa, xx + w / 2, rnd.choice(['#4f6f9e', '#7d4a6a', '#3f7a6a']), trim)
            if k in (1, 5, 11) and h >= 13:
                escalier_secours(xx + w * .3, h)
        xx += w
        k += 1
    solid(-80, 80, 57.8, 58, 30)
    solid(-80, 80, -35.2, -35, 30)

    # ===================== PARKING =====================
    bloc(30, 31.6, 0, 1.5, 1, 3.4, '#4f7f6a', r=.15)
    W.rbox((30.8, 1.58, 2.2), (1.75, .12, 2.55), .05, '#3f6a58')
    W.box((30.8, 1.0, 3.42), (1.2, .1, .05), '#3f6a58')

    # ===================== PARC =====================
    for z0, z1 in ((-35, -19.6), (-14.4, -2.6)):
        haie(13.6, 14.6, z0, z1)
    haie(14.6, 32, -3.2, -2.4)
    for z0 in (-19.6, -14.4):
        W.rbox((14.1, .85, z0), (.6, 1.7, .6), .1, PAL['pierre'])
        G.ell((14.1, 1.86, z0), .2, PAL['lampe'], seg=10, rings=6)
        W.cyl((14.1, 1.68, z0), .26, .06, PAL['metal'], seg=10)
    # fontaine
    W.cyl((23, 0, -17), 2.3, .5, '#9c97b6', seg=28)
    W.torus((23, .5, -17), 2.18, .17, '#b6b1cd', seg=28, sides=6)
    W.disc((23, .43, -17), 2.05, '#5a9fd6', 28)
    W.cyl((23, 0, -17), .38, 1.5, '#9c97b6', seg=12)
    W.cyl((23, 1.5, -17), 1.0, .18, '#9c97b6', seg=18)
    W.torus((23, 1.68, -17), .95, .08, '#b6b1cd', seg=18, sides=5)
    W.disc((23, 1.66, -17), .9, '#7fc0ee', 18)
    G.ell((23, 2.05, -17), (.1, .38, .1), '#d6f0ff', seg=8, rings=6)
    for a in range(8):
        ang = a * math.pi / 4
        G.capsule((23, 2.3, -17), (23 + math.cos(ang) * .7, 1.75, -17 + math.sin(ang) * .7), .025, '#d6f0ff',
                  seg=5, rings=3)
    CIRCLES.append((23, -17, 2.35, .7))
    RD.add_light((23, 1.2, -17), (.35, .7, 1.0), 6, .9)
    for (x, z, r_) in ((18.6, -17, 90), (27.4, -17, -90), (23, -12.6, 180), (23, -21.4, 0), (18.5, -30, 0)):
        Banc(x, z, r_, True)
    for (x, z, s) in ((17, -6.5, 1.0), (29, -6.5, 1.15), (17.5, -26, 1.1), (29, -28, 1.0), (29.5, -12, .9),
                      (27.5, -33, .9)):
        arbre(x, z, s)
    for (x, z) in ((16, -10), (30.5, -24), (19.5, -33.5), (29.5, -9.5)):
        W.ell((x, .35, z), (.8, .55, .7), '#3d7b52', seg=12, rings=6)
        W.ell((x + .3, .55, z - .2), (.5, .4, .45), '#4c9161', seg=10, rings=6)
        CIRCLES.append((x, z, .6, .8))
    lampadaire(16.2, -11, 0, 0, 3.6)
    lampadaire(30.5, -20, 0, 0, 3.6)
    lampadaire(23.2, -30, 0, 0, 3.6)

    # ===================== MOBILIER DE LA RUE =====================
    for zz in (-24, -8, 6):
        jardiniere(12.4, zz, .8)
    Banc(-10.9, -18, 90, False, libre=False)
    Banc(-10.9, -4, 90, False)
    for zz in (-28, -14, 0):
        lampadaire(-11.3, zz, .9, 0)
    for zz in (-28, -12, 3, 21, 34):
        lampadaire(12.8 if zz != 21 else 13.2, zz, -.9, 0)
    for xx in (-45, -20, 22, 48):
        lampadaire(xx, 41.2, 0, .9, light=xx in (-20, 22))
    for xx in (-32, -6, 18, 44):
        lampadaire(xx, 56.2, 0, -.9, light=xx in (-6, 18))
    for xx in (-8, -6.5, 8, 9.5):
        borne(xx, 38.9)
    # boite aux lettres jaune
    W.rbox((10.9, .55, 20), (.45, .7, .4), .12, '#f2c230')
    W.cyl((10.9, 0, 20), .05, .3, PAL['metal'], seg=6)
    W.rbox((10.9, .62, 20.21), (.25, .04, .02), .01, '#1f2340')
    CIRCLES.append((10.9, 20, .3, 1.0))
    # bouche a incendie
    W.cyl((-10.6, 0, 37), .15, .6, '#d9433b', seg=10)
    W.ell((-10.6, .6, 37), .15, '#d9433b', seg=10, rings=5)
    W.cyl((-10.6, .35, 36.9), .06, .25, '#b8323a', M=F.rot_x(90), seg=6)
    CIRCLES.append((-10.6, 37, .18, .8))
    # ===================== DETAILS DE LA VILLE =====================
    feu_tricolore(-6.2, 41.3, 180)
    feu_tricolore(8.2, 54.7, 0)
    arret_bus(-24.5, -20.5, 55.7, 57.85)
    for dz in (-17.8, -16.9, -16.0, -15.1):
        W.torus((12.75, .02, dz + .4), .38, .03, PAL['metal'], F.rot_x(90), seg=12, sides=4)
        CIRCLES.append((12.75, dz + .4, .04, .4))
    # (la mobylette garee ici est maintenant un vrai vehicule : voir objets.py)
    fa = Fa('E', -12)
    affiche(fa, -33.5, 1.6, 1.3, 1.8, '#ff5f8f', '#ffd166', 'rond')
    affiche(fa, -31.6, 1.6, 1.3, 1.8, '#5fb7ff', '#ffffff', 'rayures')
    affiche(fa, -18.2, 1.6, 1.3, 1.8, '#8fd14f', '#2a2a36', 'carre')
    affiche(fa, -2.4, 1.6, 1.3, 1.8, '#ffd166', '#e8735a', 'rond')
    tag(fa, -4.2, 1.0, '#5fe9ff')
    tag(fa, -24.6, 1.1, '#ff5fb7')
    fs = Fa('S', 16)
    affiche(fs, 22.5, 1.8, 1.2, 1.6, '#e8735a', '#fff27a', 'rayures')
    affiche(fs, 26.0, 1.8, 1.2, 1.6, '#3fa7a0', '#ffffff', 'rond')
    for (fx, fz, fs_) in ((-3.0, 42.6, 1.0), (10.5, 53.2, .8), (-40.0, 42.8, 1.2), (25.0, 53.0, .9), (5.0, 37.6, .7),
                          (-7.0, -10.0, .8), (9.0, 12.0, .6)):
        flaque(fx, fz, fs_)
    DATA['vapeur'] = [(-30, 45), (30, 45), (1.0, 2.0)]
    DATA['pigeons'] = [(20.0, -24.0), (-2.0, -12.0), (6.0, 30.0), (-30.0, 40.0)]
    DATA['chat'] = (30.8, 1.66, 2.2)
    DATA['pieces'] = [(4.0, -22.0, 1), (-8.0, 10.0, 2), (18.5, -27.0, 2), (27.0, -8.0, 1), (29.5, 13.0, 5),
                      (-11.2, -25.0, 1), (10.0, 39.5, 2), (-35.0, 39.5, 1), (40.0, 56.0, 2), (-22.0, 56.5, 5),
                      (24.0, 4.0, 1), (16.0, -33.0, 10), (-6.0, 36.0, 1), (29.0, .5, 2)]
    DATA['static_lights'] = RD.nb_lights()

    # ===================== CIEL =====================
    ciel = MB()
    D = F._sphere_tpl(32, 16)
    V = D * 420
    y = np.clip(D[:, 1], -0.2, 1)
    t = np.clip(y / .55, 0, 1) ** .6
    # ciel de ville : halo orange des lampadaires a l'horizon, bleu petrole puis presque noir
    horizon = np.array((.30, .22, .17))
    milieu = np.array((.07, .14, .19))
    zenith = np.array((.02, .055, .08))
    col = np.where((t < .35)[:, None], horizon + (milieu - horizon) * (t / .35)[:, None],
                   milieu + (zenith - milieu) * ((t - .35) / .65)[:, None])
    ciel.add(V, -D, col)
    # silhouette de la ville au loin
    loin = MB()
    for k in range(70):
        a = k / 70 * 2 * math.pi + rnd.uniform(-.03, .03)
        r = rnd.uniform(150, 190)
        w = rnd.uniform(10, 22)
        h = rnd.uniform(14, 45)
        x, z = math.cos(a) * r, math.sin(a) * r + 10
        c = mix((.10, .12, .14), (.13, .14, .15), rnd.random())
        M = F.rot_y(math.degrees(-a))
        loin.box((x, h / 2, z), (w, h, w), c, M)
        inward = np.array([-math.cos(a), 0, -math.sin(a)])
        tang = np.array([-math.sin(a), 0, math.cos(a)])
        for _ in range(int(h / 5)):
            if rnd.random() < .6:
                wx = rnd.uniform(-w / 2.6, w / 2.6)
                wy = rnd.uniform(3, h - 2)
                p = np.array([x, wy, z]) + inward * (w / 2 + .1) + tang * wx
                loin.box(tuple(p), (1.3, 1.0, 1.3), mix((1.0, .78, .45), (.25, .22, .2), .45), M)
    lune = MB()
    lune.ell((-150, 175, 270), 22, '#f6f0d6', seg=24, rings=16)
    lune.ell((-158, 182, 262), 4, '#e3dcbd', seg=10, rings=6)
    lune.ell((-140, 168, 262), 3, '#e3dcbd', seg=10, rings=6)
    halo = MB()
    mp = np.array([-150.0, 175, 270])
    up = -mp / np.linalg.norm(mp)
    rt = np.cross(up, np.array([0, 1.0, 0]))
    rt /= np.linalg.norm(rt)
    fw = np.cross(rt, up)
    Mh = np.stack([rt, up, fw], 1)
    for r, a_ in ((32, .18), (46, .09), (64, .045)):
        hb = MB()
        hb.disc((0, 0, 0), r, '#f6f0d6', 40, M=Mh)
        for v_, n_, c_ in zip(hb.V, hb.N, hb.C):
            c_[:, 3] = a_
            halo.V.append(v_ + mp - up * 8)
            halo.N.append(n_)
            halo.C.append(c_)
    etoiles = MB()
    for _ in range(320):
        th = rnd.uniform(0, 2 * math.pi)
        ph = rnd.uniform(.16, 1.45)
        d = np.array([math.cos(th) * math.cos(ph), math.sin(ph), math.sin(th) * math.cos(ph)]) * 380
        s = rnd.uniform(.5, 1.5)
        etoiles.ell(tuple(d), s, rnd.choice(['#ffffff', '#cfd8ff', '#fff1c9', '#ffd6f0']), seg=4, rings=2)
    DATA['ciel'] = (ciel, loin, lune, halo, etoiles)
