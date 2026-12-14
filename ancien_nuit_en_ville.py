# -*- coding: utf-8 -*-
"""
NUIT EN VILLE - Niveau 1
Petit jeu 3D en 3e personne (Python + Ursina), ambiance de nuit.

Lancer :  python nuit_en_ville.py   (ou double-clic sur "Lancer le jeu.bat")
"""
import sys
import math
import random

from ursina import *
from ursina.shaders import unlit_shader
from panda3d.core import PTA_LVecBase4f, LVecBase4f, Filename

TEST_MODE = '--test' in sys.argv
random.seed(7)

app = Ursina(title='Nuit en ville - Niveau 1', borderless=False, development_mode=False)
window.color = color.hex('#0e1430')
for attr in ('fps_counter', 'entity_counter', 'collider_counter'):
    try:
        getattr(window, attr).enabled = False
    except Exception:
        pass
try:
    window.exit_button.visible = False
except Exception:
    pass

# ---------------------------------------------------------------------------
#  SHADER "nuit" : lumiere ambiante + lune + jusqu'a 32 lampadaires (points)
# ---------------------------------------------------------------------------
night_shader = Shader(name='night_shader', language=Shader.GLSL, vertex='''
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec2 p3d_MultiTexCoord0;
in vec4 p3d_Color;
out vec3 wpos;
out vec3 wnorm;
out vec2 uv;
out vec4 vcol;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    wpos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    wnorm = transpose(inverse(mat3(p3d_ModelMatrix))) * p3d_Normal;
    uv = p3d_MultiTexCoord0;
    vcol = p3d_Color;
}
''', fragment='''
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
uniform vec3 ambient;
uniform vec3 moon_dir;
uniform vec3 moon_col;
uniform vec4 lamp_pos[32];
uniform vec4 lamp_col[32];
uniform vec3 cam_pos;
uniform vec3 fog_col;
uniform float fog_far;
in vec3 wpos;
in vec3 wnorm;
in vec2 uv;
in vec4 vcol;
out vec4 frag;
void main() {
    vec4 base = texture(p3d_Texture0, uv) * p3d_ColorScale * vcol;
    vec3 n = length(wnorm) > 0.0001 ? normalize(wnorm) : vec3(0.0, 1.0, 0.0);
    vec3 light = ambient + moon_col * max(dot(n, -moon_dir), 0.0);
    for (int i = 0; i < 32; i++) {
        vec3 d = lamp_pos[i].xyz - wpos;
        float dist = length(d);
        float r = max(lamp_pos[i].w, 0.001);
        float att = clamp(1.0 - dist / r, 0.0, 1.0);
        att *= att;
        float nd = max(dot(n, d / max(dist, 0.001)), 0.0);
        light += lamp_col[i].rgb * att * (0.35 + 0.65 * nd);
    }
    vec3 c = base.rgb * light;
    float f = clamp(length(wpos - cam_pos) / fog_far, 0.0, 1.0);
    c = mix(c, fog_col, f * f * 0.85);
    frag = vec4(c, base.a);
}
''')
LIT = night_shader
R = app.render

MAX_L = 32
LAMP_POS = PTA_LVecBase4f.empty_array(MAX_L)
LAMP_COL = PTA_LVecBase4f.empty_array(MAX_L)
for _i in range(MAX_L):
    LAMP_POS[_i] = LVecBase4f(0, -500, 0, 0.001)
    LAMP_COL[_i] = LVecBase4f(0, 0, 0, 0)
R.set_shader_input('lamp_pos', LAMP_POS)
R.set_shader_input('lamp_col', LAMP_COL)
R.set_shader_input('ambient', Vec3(.40, .43, .62))
_md = Vec3(.42, -.6, -.68).normalized()
R.set_shader_input('moon_dir', _md)
R.set_shader_input('moon_col', Vec3(.30, .34, .52))
R.set_shader_input('fog_col', Vec3(.06, .08, .19))
R.set_shader_input('fog_far', 150.0)
R.set_shader_input('cam_pos', Vec3(0, 0, 0))

light_count = 0
WARM = (1.0, .72, .42)


def add_light(pos, col, radius, intensity=1.0):
    global light_count
    i = light_count
    light_count += 1
    set_light(i, pos, col, radius, intensity)
    return i


def set_light(i, pos, col, radius, intensity=1.0):
    LAMP_POS[i] = LVecBase4f(pos[0], pos[1], pos[2], radius)
    LAMP_COL[i] = LVecBase4f(col[0] * intensity, col[1] * intensity, col[2] * intensity, 1)


# ---------------------------------------------------------------------------
#  Outils de construction
# ---------------------------------------------------------------------------
def C(c):
    return color.hex(c) if isinstance(c, str) else c


def shade(c, f):
    c = C(c)
    return Color(c[0] * f, c[1] * f, c[2] * f, 1)


class Batch:
    """Regroupe plein de boites statiques dans un seul mesh (beaucoup plus rapide)."""

    def __init__(self, lit=True):
        self.v, self.n, self.c = [], [], []
        self.lit = lit

    def box(self, center, size, col, rot=0, pivot=(0, 0, 0)):
        col = C(col)
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        px, py, pz = pivot
        cx, cy, cz = center
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2

        def tf(x, y, z):
            x += cx
            y += cy
            z += cz
            return Vec3(px + x * cr + z * sr, py + y, pz - x * sr + z * cr)

        def td(x, y, z):
            return Vec3(x * cr + z * sr, y, -x * sr + z * cr)

        for axis in range(3):
            for sgn in (-1, 1):
                nrm = [0, 0, 0]
                nrm[axis] = sgn
                u, w = (axis + 1) % 3, (axis + 2) % 3
                pts = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [0, 0, 0]
                    p[axis] = sgn
                    p[u] = a
                    p[w] = b
                    pts.append(tf(p[0] * hx, p[1] * hy, p[2] * hz))
                nw = td(*nrm)
                for k in (0, 1, 2, 0, 2, 3):
                    self.v.append(pts[k])
                    self.n.append(nw)
                    self.c.append(col)

    def ground(self, x0, x1, z0, z1, col, y=0.0):
        col = C(col)
        pts = [Vec3(x0, y, z0), Vec3(x1, y, z0), Vec3(x1, y, z1), Vec3(x0, y, z1)]
        for k in (0, 1, 2, 0, 2, 3):
            self.v.append(pts[k])
            self.n.append(Vec3(0, 1, 0))
            self.c.append(col)

    def sphere(self, center, radius, col, seg=9, rings=6):
        col = C(col)
        rx, ry, rz = radius if isinstance(radius, (tuple, list)) else (radius, radius, radius)
        cx, cy, cz = center

        def pt(i, j):
            th = math.pi * i / rings
            ph = 2 * math.pi * j / seg
            d = Vec3(math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
            return Vec3(cx + d.x * rx, cy + d.y * ry, cz + d.z * rz), d

        for i in range(rings):
            for j in range(seg):
                a, na = pt(i, j)
                b, nb = pt(i + 1, j)
                c_, nc = pt(i + 1, j + 1)
                d, nd = pt(i, j + 1)
                for p, nn in ((a, na), (b, nb), (c_, nc), (a, na), (c_, nc), (d, nd)):
                    self.v.append(p)
                    self.n.append(nn)
                    self.c.append(col)

    def cyl(self, base, r, h, col, seg=12):
        col = C(col)
        bx, by, bz = base
        for j in range(seg):
            a0 = 2 * math.pi * j / seg
            a1 = 2 * math.pi * (j + 1) / seg
            n0 = Vec3(math.cos(a0), 0, math.sin(a0))
            n1 = Vec3(math.cos(a1), 0, math.sin(a1))
            p0 = Vec3(bx + n0.x * r, by, bz + n0.z * r)
            p1 = Vec3(bx + n1.x * r, by, bz + n1.z * r)
            q0 = p0 + Vec3(0, h, 0)
            q1 = p1 + Vec3(0, h, 0)
            for p, nn in ((p0, n0), (p1, n1), (q1, n1), (p0, n0), (q1, n1), (q0, n0)):
                self.v.append(p)
                self.n.append(nn)
                self.c.append(col)
            top = Vec3(bx, by + h, bz)
            for p in (top, q0, q1):
                self.v.append(p)
                self.n.append(Vec3(0, 1, 0))
                self.c.append(col)

    def build(self, **kw):
        if not self.v:
            return Entity(**kw)
        m = Mesh(vertices=self.v, normals=self.n if self.lit else None, colors=self.c, mode='triangle', static=True)
        return Entity(model=m, shader=LIT if self.lit else unlit_shader, double_sided=True, **kw)


LITB = Batch(True)     # decor eclaire
GLOWB = Batch(False)   # neons, fenetres allumees, etoiles

SOLIDS = []            # rectangles bloquants [x0, x1, z0, z1, actif]
CIRCLES = []           # obstacles ronds statiques (x, z, r)
CAM_BOXES = []         # boites pour empecher la camera de traverser les murs


def add_solid(x0, x1, z0, z1):
    s = [min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1), True]
    SOLIDS.append(s)
    return s


def block(x0, x1, y0, y1, z0, z1, col, solid=True, cam=True, tag=None, batch=None):
    (batch or LITB).box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), col)
    s = None
    if solid and y0 < 1.6:
        s = add_solid(x0, x1, z0, z1)
    if cam:
        CAM_BOXES.append([x0, y0, z0, x1, y1, z1, tag])
    return s


def glow(x0, x1, y0, y1, z0, z1, col):
    GLOWB.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), col)


def part(parent, model, pos, scale, col, rot=(0, 0, 0), lit=True):
    return Entity(parent=parent, model=model, position=pos, scale=scale, color=C(col),
                  rotation=rot, shader=LIT if lit else unlit_shader)


def sign(text, pos, rot_y, scale, col='#ffffff'):
    return Text(parent=scene, text=text, position=pos, rotation_y=rot_y, scale=scale,
                origin=(0, 0), color=C(col), double_sided=True)


WINDOW_COLS = ['#ffd98a', '#ffc46b', '#ffe9b8', '#9fd3ff', '#1a2035', '#1a2035', '#222840']


def windows(face, a0, a1, fixed, h, y_start=3.8, step_y=3.2, step_a=3.0):
    """Fenetres sur une facade. face: 'S','N','W','E' ; a0..a1 = etendue le long de la facade."""
    y = y_start
    while y + 1.6 < h - .6:
        a = a0 + 1.4
        while a + 1.0 < a1 - .6:
            col = random.choice(WINDOW_COLS)
            if face in 'SN':
                off = -.06 if face == 'S' else .06
                glow(a, a + 1.2, y, y + 1.5, fixed + off - .04, fixed + off + .04, col)
            else:
                off = -.06 if face == 'W' else .06
                glow(fixed + off - .04, fixed + off + .04, y, y + 1.5, a, a + 1.2, col)
            a += step_a
        y += step_y


def building(x0, x1, z0, z1, h, col, faces='', y_start=3.8):
    block(x0, x1, 0, h, z0, z1, col)
    LITB.box(((x0 + x1) / 2, h + .2, (z0 + z1) / 2), (x1 - x0 + .4, .4, z1 - z0 + .4), shade(col, .6))
    for f in faces:
        if f == 'S':
            windows('S', x0, x1, z0, h, y_start)
        elif f == 'N':
            windows('N', x0, x1, z1, h, y_start)
        elif f == 'W':
            windows('W', z0, z1, x0, h, y_start)
        elif f == 'E':
            windows('E', z0, z1, x1, h, y_start)


def hollow(x0, x1, z0, z1, h, col, door_side, d0, d1, tag, door_h=3.0, t=.4, roof_col='#2b2c36'):
    """Batiment dans lequel on peut entrer. Retourne (toit, solide_de_la_porte)."""
    if door_side == 'W':
        fx0, fx1, ox0, ox1 = x0, x0 + t, x1 - t, x1
    else:
        fx0, fx1, ox0, ox1 = x1 - t, x1, x0, x0 + t
    block(fx0, fx1, 0, h, z0, d0, col)
    block(fx0, fx1, 0, h, d1, z1, col)
    block(fx0, fx1, door_h, h, d0, d1, col, solid=False)
    door_solid = add_solid(fx0, fx1, d0, d1)
    door_solid[4] = False
    block(ox0, ox1, 0, h, z0, z1, col)
    block(x0, x1, 0, h, z0, z0 + t, col)
    block(x0, x1, 0, h, z1 - t, z1, col)
    rb = Batch(True)
    rb.box(((x0 + x1) / 2, h + .15, (z0 + z1) / 2), (x1 - x0 + .5, .3, z1 - z0 + .5), roof_col)
    rb.box(((x0 + x1) / 2, h + .5, (z0 + z1) / 2), (x1 - x0 - 3, .5, z1 - z0 - 3), shade(roof_col, .8))
    roof = rb.build()
    CAM_BOXES.append([x0, h, z0, x1, h + .3, z1, tag])
    return roof, door_solid


def street_lamp(x, z, ax=0.0, az=0.0, h=4.6, light=True):
    LITB.box((x, h / 2, z), (.16, h, .16), '#2d2f36')
    LITB.box((x, .15, z), (.4, .3, .4), '#2d2f36')
    LITB.box((x + ax / 2, h, z + az / 2), (abs(ax) + .12, .1, abs(az) + .12), '#2d2f36')
    glow(x + ax - .25, x + ax + .25, h - .22, h - .02, z + az - .25, z + az + .25, '#ffe2a8')
    CIRCLES.append((x, z, .25))
    if light:
        add_light((x + ax, h - .4, z + az), WARM, 13, 1.25)


def tree(x, z, s=1.0):
    LITB.box((x, 1.1 * s, z), (.32 * s, 2.2 * s, .32 * s), '#5a3d2b')
    LITB.sphere((x, 2.9 * s, z), (1.45 * s, 1.25 * s, 1.45 * s), '#2f6b3a')
    LITB.sphere((x + .6 * s, 3.5 * s, z - .3 * s), .9 * s, '#3b7d45')
    LITB.sphere((x - .5 * s, 3.4 * s, z + .4 * s), .85 * s, '#285d33')
    CIRCLES.append((x, z, .35 * s))


BENCHES = []


class Bench:
    def __init__(self, x, z, rot, in_park, free=True):
        self.x, self.z, self.rot, self.in_park, self.free = x, z, rot, in_park, free
        wood, metal = '#8a5a34', '#26272d'
        pv = (x, 0, z)
        for lx in (-.85, .85):
            LITB.box((lx, .25, 0), (.08, .5, .5), metal, rot, pv)
            LITB.box((lx, .6, -.27), (.08, .7, .07), metal, rot, pv)
        LITB.box((0, .5, 0), (2.0, .08, .55), wood, rot, pv)
        LITB.box((0, .78, -.29), (2.0, .14, .05), wood, rot, pv)
        LITB.box((0, .98, -.29), (2.0, .14, .05), wood, rot, pv)
        if rot % 180 == 0:
            add_solid(x - 1.05, x + 1.05, z - .33, z + .33)
        else:
            add_solid(x - .33, x + .33, z - 1.05, z + 1.05)
        f = math.radians(rot)
        self.fwd = Vec3(math.sin(f), 0, math.cos(f))
        if free:
            BENCHES.append(self)


# ---------------------------------------------------------------------------
#  LA CARTE  (x = est/ouest, z = nord/sud ; la route est au nord)
# ---------------------------------------------------------------------------
# --- sols
LITB.ground(-80, 80, -50, 80, '#4a4d57', 0.0)                 # trottoirs / beton
LITB.ground(-12, 14, -35, 38.5, '#676a75', .01)               # la rue pietonne (gris)
for zz in range(-34, 38, 3):                                  # joints de paves
    LITB.ground(-12, 14, zz, zz + .08, '#565863', .015)
LITB.ground(-80, 80, 42, 54, '#24252b', .02)                  # route
for xx in range(-80, 80, 6):                                  # ligne centrale
    glow(xx, xx + 3, .03, .05, 47.9, 48.1, '#d9d9c8')
glow(-80, 80, .03, .05, 42.3, 42.45, '#cfcfbf')
glow(-80, 80, .03, .05, 53.55, 53.7, '#cfcfbf')
for xx in range(-5, 7, 2):                                    # passage pieton
    glow(xx, xx + 1, .03, .05, 42.8, 53.2, '#e4e4d8')
LITB.ground(-80, 80, 38.5, 42, '#5b5e69', .012)               # trottoir sud de la route
LITB.box((0, .08, 42.05), (160, .16, .1), '#7b7e88')          # bordures
LITB.box((0, .08, 53.95), (160, .16, .1), '#7b7e88')
LITB.ground(14, 32, -35, -2.6, '#2e6a33', .02)                # parc (herbe)
LITB.ground(14, 32, -19.6, -14.4, '#8f7f60', .025)            # allees du parc
LITB.ground(21, 25, -35, -2.6, '#8f7f60', .026)
LITB.ground(14, 32, -2.6, 16, '#32333a', .02)                 # parking
for xx in (17, 21, 25, 29):
    glow(xx, xx + .12, .03, .05, 3, 9, '#cfcfcf')
    glow(xx, xx + .12, .03, .05, 10, 15.5, '#cfcfcf')

# --- LA BOITE (rouge) : porte a l'est, cote rue
CLUB = (-32, -12, 8, 36)
club_roof, club_door = hollow(-32, -12, 8, 36, 8.0, '#8e1b2a', 'E', 25.5, 28.5, 'club')
LITB.ground(-31.6, -12.4, 8.4, 35.6, '#1b1220', .03)
for zz in (9.5, 35):
    pass
# neon autour de la porte + enseigne
glow(-11.65, -11.55, 0, 3.15, 25.3, 25.45, '#ff3fb4')
glow(-11.65, -11.55, 0, 3.15, 28.55, 28.7, '#ff3fb4')
glow(-11.65, -11.55, 3.05, 3.2, 25.3, 28.7, '#ff3fb4')
glow(-11.7, -11.58, 4.0, 6.2, 20.5, 33.5, '#2a0b24')
glow(-11.72, -11.6, 3.95, 4.05, 20.5, 33.5, '#ff3fb4')
glow(-11.72, -11.6, 6.15, 6.25, 20.5, 33.5, '#ff3fb4')
sign('LE VELOURS', (-11.5, 5.1, 27), -90, 70, '#ff7fd0')
sign('club', (-11.5, 4.35, 27), -90, 30, '#ffd1ee')
add_light((-10.6, 3.6, 27), (1.0, .25, .75), 9, 1.4)
LITB.ground(-12, -9.2, 25.5, 28.5, '#7d1020', .035)           # tapis rouge
# cordon de la file d'attente
for zz in [3 + i * 3.5 for i in range(7)] + [24.5]:
    LITB.cyl((-9.0, 0, zz), .07, 1.0, '#c9a227', 8)
    LITB.sphere((-9.0, 1.05, zz), .1, '#e0bb3a', 6, 4)
LITB.box((-9.0, .82, 13.75), (.06, .06, 21.5), '#b3122d')
add_solid(-9.12, -8.88, 3, 24.5)
CIRCLES.append((-9.0, 3, .15))
for xx, zz in ((-31.6, 9), (-31.6, 35)):
    pass

# interieur de la boite : bar, DJ, piste
block(-30, -20, 0, 1.1, 10.0, 11.0, '#3b2618')
LITB.box((-25, 1.15, 10.5), (10.2, .08, 1.2), '#1b1b1f')
glow(-30, -20, .9, .97, 10.98, 11.04, '#00e5ff')
for xx in range(-29, -20, 2):
    glow(xx, xx + .25, 1.6, 2.2, 8.45, 8.55, random.choice(['#ffcc66', '#66ffcc', '#ff6699', '#99ccff']))
block(-30.4, -29.2, 0, 1.2, 18.5, 25.5, '#18181f')
glow(-29.22, -29.15, .3, .5, 18.5, 25.5, '#ff2fd0')
LITB.box((-29.8, 1.25, 20.5), (.6, .1, .6), '#333333')
LITB.box((-29.8, 1.25, 23.5), (.6, .1, .6), '#333333')
for zz in (17.6, 26.4):
    block(-31.5, -30.5, 0, 2.6, zz - .5, zz + .5, '#101014')
    glow(-30.48, -30.44, .4, 2.3, zz - .35, zz + .35, '#2a2a33')
club_lights = [add_light((x, 6.5, z), (1, 0, 1), 10, 1.2) for x, z in ((-26, 14), (-26, 30), (-18, 14), (-18, 30))]
DANCE_TILES = []
for ix in range(5):
    for iz in range(7):
        t = Entity(model='cube', position=(-27 + ix * 2.0, .04, 15.5 + iz * 2.0), scale=(1.9, .04, 1.9),
                   shader=unlit_shader, color=color.black)
        DANCE_TILES.append(t)
disco = Entity(model='sphere', position=(-22, 6.8, 22), scale=.9, color=C('#d8e6ff'), shader=unlit_shader)

# --- immeuble blanc sous la boite (cote ouest)
building(-26, -12, -35, 8, 13, '#77798a', 'E', 1.2)
for zz in (-30, -22, -14, -6, 2):
    glow(-11.94, -11.88, 0, 2.6, zz, zz + 1.6, '#3a2c20')  # portes d'immeuble
    glow(-11.95, -11.86, 2.7, 2.85, zz - .2, zz + 1.8, '#ffcf80')

# --- PAKPAK (superette de nuit, jaune) : porte a l'ouest, cote rue
PAK = (14, 30, 16, 36)
pak_roof, pak_door = hollow(14, 30, 16, 36, 5.0, '#e3c22a', 'W', 24, 27, 'pak')
LITB.ground(14.4, 29.6, 16.4, 35.6, '#a9aca4', .03)
for zz in range(17, 36, 2):
    LITB.ground(14.4, 29.6, zz, zz + .05, '#bfc1b8', .035)
glow(13.9, 13.98, .7, 3.0, 17.0, 23.5, '#fff4c2')            # vitrines
glow(13.9, 13.98, .7, 3.0, 27.5, 35.0, '#fff4c2')
glow(13.88, 13.96, 3.3, 4.7, 18.5, 33.5, '#c4161c')          # enseigne
sign('PAKPAK', (13.8, 4.15, 26), 90, 75, '#fff27a')
sign('ouvert 24/7', (13.8, 3.55, 26), 90, 28, '#ffffff')
add_light((12.5, 3.5, 25.5), (1.0, .9, .55), 8, 1.0)
pak_lights = [add_light((19, 4.6, 26), (.85, .95, 1.0), 11, .42), add_light((26, 4.6, 26), (.85, .95, 1.0), 11, .42)]
# comptoir + caisse
block(16.3, 17.6, 0, 1.0, 29, 34.5, '#5d6b78')
LITB.box((16.95, 1.03, 31.75), (1.4, .06, 5.6), '#e9e9e9')
LITB.box((17.0, 1.25, 30.2), (.5, .4, .4), '#2b2b2b')
glow(16.98, 17.02, 1.2, 1.4, 29.95, 30.45, '#3dff8c')
LITB.box((17.0, 1.4, 33.6), (.6, .8, .5), '#202020')            # machine a cafe
glow(16.68, 16.72, 1.5, 1.7, 33.4, 33.8, '#ff9933')
# rayons
PRODUCT_COLS = ['#e74c3c', '#f1c40f', '#3498db', '#2ecc71', '#e67e22', '#9b59b6', '#ecf0f1', '#ff6b9a']
for sx in (20.5, 23.5, 26.5):
    block(sx - .45, sx + .45, 0, 1.7, 19, 31, '#8f969c')
    for sy in (.42, .92, 1.42):
        LITB.box((sx, sy - .03, 25), (1.2, .05, 12), '#7c838a')
    for lvl in (.42, .92, 1.42):
        zz = 19.2
        while zz < 30.7:
            w = random.uniform(.25, .45)
            hh = random.uniform(.2, .38)
            c = random.choice(PRODUCT_COLS)
            LITB.box((sx - .53, lvl + hh / 2, zz + w / 2), (.16, hh, w), c)
            LITB.box((sx + .53, lvl + hh / 2, zz + w / 2), (.16, hh, w), random.choice(PRODUCT_COLS))
            zz += w + .05
# frigos
block(29.0, 29.6, 0, 2.4, 17.0, 35.0, '#9aa4ad')
for zz in range(17, 35, 2):
    glow(28.95, 28.99, .2, 2.2, zz + .1, zz + 1.9, '#bfeaff')

# --- immeubles autour (bordures du niveau)
building(-80, -32, 20, 38, 11, '#5b4f66', 'E', 1.5)
building(-60, -26, -46, -35, 14, '#5d6a75', 'N')
building(-26, 0, -48, -35, 15, '#6c6478', 'N', 4.5)
building(0, 22, -48, -35, 12, '#596d7b', 'N', 4.5)
building(22, 46, -48, -35, 16, '#6e5f5c', 'N', 4.5)
building(32, 46, -35, 16, 14, '#5f6573', 'W', 3.0)
building(30, 46, 16, 38, 9, '#71667a', 'N')
building(46, 80, 20, 38, 12, '#57606b', 'N')
# rangee de l'autre cote de la route
xx = -80
_cols = ['#6a5f7a', '#5a6b78', '#7a6a5a', '#5f7366', '#6c5d6e', '#566275', '#7b6f63']
_shops = {2: ('KEBAB', '#ff8a2a'), 4: ('LAVERIE', '#55c8ff'), 6: ('PHARMACIE', '#3dff7a'), 8: ('BAR', '#ff4f6d')}
_k = 0
while xx < 80:
    w = random.choice([10, 12, 14, 16])
    h = random.choice([10, 13, 16, 19, 22])
    building(xx, xx + w, 58, 72, h, _cols[_k % len(_cols)], 'S', 4.0)
    if _k in _shops:
        name, col = _shops[_k]
        glow(xx + 1, xx + w - 1, .4, 2.8, 57.9, 57.96, shade(col, .45))
        glow(xx + 1, xx + w - 1, 3.0, 3.25, 57.88, 57.94, col)
        sign(name, (xx + w / 2, 3.7, 57.8), 0, 45, col)
    xx += w
    _k += 1
add_solid(-80, 80, 57.8, 58)
add_solid(-80, 80, -35.2, -35)

# --- PARKING (zone blanche entre Pakpak et parc)
block(30, 31.6, 0, 1.5, 1, 3.4, '#2f5d3a')                    # benne
LITB.box((30.8, 1.55, 2.2), (1.7, .1, 2.5), '#244a2e')

# --- PARC (vert)
for z0, z1 in ((-35, -19.6), (-14.4, -2.6)):                  # haie cote rue avec entree
    block(13.6, 14.6, 0, 1.2, z0, z1, '#21512a', cam=False)
    LITB.sphere((14.1, 1.2, (z0 + z1) / 2), (.55, .3, (z1 - z0) / 2), '#2a6234')
block(14.6, 32, 0, 1.2, -3.2, -2.4, '#21512a', cam=False)       # haie cote parking (avec passage)
for z0 in (-19.6, -14.4):                                      # piliers de l'entree
    LITB.box((14.1, .8, z0), (.6, 1.6, .6), '#77736b')
    LITB.sphere((14.1, 1.75, z0), .22, '#ffd98a')
# fontaine
LITB.cyl((23, 0, -17), 2.2, .55, '#8a8780', 16)
LITB.cyl((23, 0, -17), 1.9, .5, '#2a5f8a', 16)
LITB.cyl((23, 0, -17), .35, 1.6, '#8a8780', 10)
LITB.cyl((23, 1.6, -17), .9, .2, '#8a8780', 12)
glow(22.9, 23.1, 1.8, 2.3, -17.1, -16.9, '#bfe6ff')
CIRCLES.append((23, -17, 2.25))
add_light((23, 1.2, -17), (.35, .7, 1.0), 6, .9)
# bancs autour de la fontaine
Bench(18.6, -17, 90, True)
Bench(27.4, -17, -90, True)
Bench(23, -12.6, 180, True)
Bench(23, -21.4, 0, True)
Bench(18.5, -30, 0, True)
for (x, z, s) in ((17, -6.5, 1.0), (29, -6.5, 1.15), (17.5, -26, 1.1), (29, -28, 1.0), (29.5, -12, .9), (27.5, -33, .9)):
    tree(x, z, s)
street_lamp(16.2, -11, 0, 0, 3.6)
street_lamp(30.5, -20, 0, 0, 3.6)
street_lamp(23.2, -30, 0, 0, 3.6)

# --- mobilier de la rue
for zz in (-24, -8, 6):
    LITB.box((12.4, .3, zz), (1.4, .6, 1.4), '#5a5c63')
    tree(12.4, zz, .8)
Bench(-10.9, -18, 90, False, free=False)      # banc ou un vieux monsieur est assis
Bench(-10.9, -4, 90, False)
for zz in (-12, 34):
    LITB.cyl((11.9, 0, zz), .3, .9, '#2c4a3a', 10)
    CIRCLES.append((11.9, zz, .32))
for zz in (-28, -14, 0):
    street_lamp(-11.3, zz, .9, 0)
for zz in (-28, -12, 3, 21, 34):
    street_lamp(12.8 if zz != 21 else 13.2, zz, -.9, 0)
for xx in (-45, -20, 22, 48):
    street_lamp(xx, 41.2, 0, .9)
for xx in (-32, -6, 18, 44):
    street_lamp(xx, 56.2, 0, -.9)
STATIC_LIGHTS = light_count

# --- ciel : lune + etoiles
Entity(model='sphere', position=(-140, 170, 260), scale=24, color=C('#f3efd2'), shader=unlit_shader)
for _ in range(220):
    th = random.uniform(0, 2 * math.pi)
    ph = random.uniform(.18, 1.45)
    d = Vec3(math.cos(th) * math.cos(ph), math.sin(ph), math.sin(th) * math.cos(ph)) * 320
    s = random.uniform(.6, 1.4)
    GLOWB.box((d.x, d.y, d.z), (s, s, s), random.choice(['#ffffff', '#cfd8ff', '#fff1c9']))

LITB.build()
GLOWB.build()

# ---------------------------------------------------------------------------
#  PERSONNAGES
# ---------------------------------------------------------------------------
SKINS = ['#f1c7a1', '#e0ac7e', '#c68b59', '#8d5a3b', '#5c3a24']
SHIRTS = ['#d64545', '#3f7dd6', '#45b36b', '#e0b03a', '#9b59b6', '#e67e22', '#ecf0f1', '#2c3e50', '#e84393', '#16a085']
PANTS = ['#2c3e50', '#34495e', '#1f2a44', '#5d4037', '#212121', '#7f8c8d']
HAIRS = ['#1b1b1b', '#3e2723', '#795548', '#d7b46a', '#b71c1c', '#eeeeee']

PEOPLE = []
QUEUE = []

QUEUE_LINES = ["Ca fait une heure qu'on attend...", "Il caille ce soir.", "Tu crois qu'il va nous laisser rentrer ?",
               "J'ai mis mes plus belles chaussures.", "Le DJ est trop fort ce soir parait-il.",
               "T'as ta carte d'identite ?", "Je sens plus mes pieds.", "Allez, ca avance !"]
STARTLE_LINES = ["AAH !", "He ! Ca va pas ?!", "Tu m'as fait peur !", "Mais t'es qui toi ?", "Calme-toi !", "Quoi ?!"]


def make_bubble(text, col='#ffffff', scale=14):
    return Text(parent=scene, text=text, billboard=True, origin=(0, 0), scale=scale,
                background=True, color=C(col), always_on_top=True)


class Person(Entity):
    def __init__(self, x, z, facing=0, kind='idle', big=False, shirt=None, pants=None, skin=None, hair=None,
                 solid=True, glasses=False, bald=False, size=.92):
        super().__init__(position=(x, 0, z), rotation_y=facing)
        self.kind = kind
        self.body = Entity(parent=self, scale=size * (1.12 if big else 1))
        w = 1.4 if big else 1.0
        shirt = shirt or random.choice(SHIRTS)
        pants = pants or random.choice(PANTS)
        skin = skin or random.choice(SKINS)
        hair = hair or random.choice(HAIRS)
        b = self.body
        self.hips = []
        for sx in (-.12, .12):
            hp = Entity(parent=b, position=(sx * w, .9, 0))
            part(hp, 'cube', (0, -.45, 0), (.18 * w, .9, .2 * w), pants)
            part(hp, 'cube', (0, -.86, .06), (.2 * w, .1, .32), '#1d1d1d')
            self.hips.append(hp)
        part(b, 'cube', (0, 1.25, 0), (.5 * w, .75, .3 * w), shirt)
        self.arms = []
        for sx in (-1, 1):
            sh = Entity(parent=b, position=(sx * (.25 * w + .08), 1.57, 0))
            part(sh, 'cube', (0, -.3, 0), (.13 * w, .62, .15 * w), shirt)
            part(sh, 'sphere', (0, -.65, 0), .13, skin)
            self.arms.append(sh)
        self.head = Entity(parent=b, position=(0, 1.86, 0))
        part(self.head, 'sphere', (0, 0, 0), .4, skin)
        if not bald:
            part(self.head, 'sphere', (0, .09, -.03), (.42, .28, .42), hair)
        for sx in (-.08, .08):
            part(self.head, 'cube', (sx, .02, .185), (.05, .07, .03), '#111111')
        if glasses:
            part(self.head, 'cube', (0, .03, .2), (.3, .08, .03), '#050505')
        self.shadow = Entity(parent=self, model=Circle(16), color=color.rgba(0, 0, 0, .45), rotation_x=90,
                             y=.03, scale=.9 * w, shader=unlit_shader, double_sided=True)
        self.t = random.uniform(0, 10)
        self.vy = 0.0
        self.hop = 0.0
        self.bubble = None
        self.btime = 0.0
        self.solid = solid
        self.radius = .42 * w
        self.base_y = 0.0
        self.path = None
        self.path_i = 0
        self.speed = 1.3
        self.chat_cd = random.uniform(4, 14)
        self.talk_lines = None
        self.dance_dir = random.choice([-1, 1])
        if kind == 'sit':
            for hp in self.hips:
                hp.rotation_x = -90
            self.body.y = -.33
            self.base_y = -.33
        PEOPLE.append(self)

    def say(self, text, dur=3.0, col='#ffffff'):
        if self.bubble:
            destroy(self.bubble)
        self.bubble = make_bubble(text, col)
        self.btime = dur

    def startle(self):
        if self.hop <= 0:
            self.vy = 4.5
        self.say(random.choice(STARTLE_LINES), 2.2, '#ffd34d')

    def update(self):
        dt = min(time.dt, .05)
        self.t += dt
        if self.vy != 0 or self.hop > 0:
            self.vy -= 15 * dt
            self.hop += self.vy * dt
            if self.hop <= 0:
                self.hop, self.vy = 0, 0
        k = self.kind
        if k == 'walker' and self.path:
            tgt = self.path[self.path_i]
            d = Vec3(tgt[0] - self.x, 0, tgt[1] - self.z)
            dist = d.length()
            if dist < .3:
                self.path_i = (self.path_i + 1) % len(self.path)
            else:
                d = d / dist
                # s'arrete si le joueur est juste devant
                pd = Vec3(player.x - self.x, 0, player.z - self.z)
                if not (pd.length() < 1.3 and pd.dot(d) > 0):
                    self.position += d * self.speed * dt
                    ph = self.t * 7
                    self.hips[0].rotation_x = math.sin(ph) * 28
                    self.hips[1].rotation_x = -math.sin(ph) * 28
                    self.arms[0].rotation_x = -math.sin(ph) * 22
                    self.arms[1].rotation_x = math.sin(ph) * 22
                self.rotation_y = lerp_angle(self.rotation_y, math.degrees(math.atan2(d.x, d.z)), dt * 6)
            self.body.y = self.base_y + self.hop
        elif k == 'dancer':
            self.body.y = abs(math.sin(self.t * 5)) * .25 + self.hop
            self.rotation_y += dt * 50 * self.dance_dir
            self.arms[0].rotation_x = -150 + math.sin(self.t * 10) * 25
            self.arms[1].rotation_x = -150 - math.sin(self.t * 10) * 25
            self.hips[0].rotation_x = math.sin(self.t * 10) * 15
            self.hips[1].rotation_x = -math.sin(self.t * 10) * 15
        elif k == 'dj':
            self.head.rotation_x = math.sin(self.t * 9) * 12
            self.arms[0].rotation_x = -60 + math.sin(self.t * 9) * 15
            self.arms[1].rotation_x = -70 + math.cos(self.t * 7) * 15
            self.body.y = self.base_y + self.hop
        else:
            self.body.y = self.base_y + self.hop + math.sin(self.t * 1.6) * .015
            self.head.rotation_y = math.sin(self.t * .5) * 25
            if k == 'queue':
                self.chat_cd -= dt
                if self.chat_cd <= 0:
                    self.chat_cd = random.uniform(8, 20)
                    if distance_xz(self, player) < 16 and not self.bubble:
                        self.say(random.choice(QUEUE_LINES), 3.5)
        if self.bubble:
            self.btime -= dt
            self.bubble.position = self.world_position + Vec3(0, 2.25 + self.hop, 0)
            if self.btime <= 0:
                destroy(self.bubble)
                self.bubble = None


def lerp_angle(a, b, t):
    diff = (b - a + 180) % 360 - 180
    return a + diff * min(1, max(0, t))


def distance_xz(a, b):
    return math.hypot(a.x - b.x, a.z - b.z)


# --- la file d'attente devant la boite
for i in range(10):
    p = Person(-10.5 + random.uniform(-.15, .15), 24.0 - i * 2.05, facing=0, kind='queue')
    p.talk_lines = QUEUE_LINES
    QUEUE.append(p)
# le videur
bouncer = Person(-10.6, 27.0, facing=90, kind='idle', big=True, shirt='#141414', pants='#141414',
                 skin='#8d5a3b', glasses=True, bald=True)
# la caissiere du Pakpak
cashier = Person(15.3, 31.5, facing=90, kind='idle', shirt='#2e86de', hair='#1b1b1b')
# passants
walkers = [
    Person(3, -30, kind='walker'), Person(7, 20, kind='walker'), Person(-5, -5, kind='walker'),
    Person(-40, 40, kind='walker'), Person(30, 56.5, kind='walker'),
]
walkers[0].path = [(3, -30), (3, 36)]
walkers[1].path = [(7, 34), (7, -30)]
walkers[2].path = [(-5, -30), (-5, 36), (5, 37), (5, -30)]
walkers[3].path = [(-60, 40), (60, 40)]
walkers[4].path = [(60, 56.5), (-60, 56.5)]
walkers[2].path_i = 1
for w in walkers:
    w.speed = random.uniform(1.1, 1.6)
# vieux monsieur assis sur un banc
old = Person(-10.9, -18, facing=90, kind='sit', hair='#eeeeee', shirt='#6d4c41')
old.talk_lines = ["De mon temps, la boite c'etait une boulangerie.", "Fais attention aux voitures, petit.",
                  "Le Pakpak, il est ouvert toute la nuit tu sais."]
# dans la boite
dancers = [Person(-27 + random.uniform(0, 8), random.uniform(16, 27), facing=random.uniform(0, 360), kind='dancer')
           for _ in range(8)]
dj = Person(-30.9, 22, facing=90, kind='dj', shirt='#111111', glasses=True)
barman = Person(-25, 9.3, facing=0, kind='idle', shirt='#ffffff')
barman.talk_lines = ["Qu'est-ce que je te sers ? Ah, t'es trop petit toi.", "Le DJ, c'est mon cousin."]
dj.talk_lines = ["BOUM BOUM BOUM !", "Tu veux une dedicace ?"]

# ---------------------------------------------------------------------------
#  VOITURES
# ---------------------------------------------------------------------------
CAR_COLS = ['#c0392b', '#2980b9', '#f1c40f', '#ecf0f1', '#27ae60', '#8e44ad', '#d35400', '#1abc9c', '#34495e']


def build_car(parent, col):
    part(parent, 'cube', (0, .55, 0), (1.9, .6, 4.2), col)
    part(parent, 'cube', (0, 1.1, -.25), (1.66, .55, 2.1), shade(col, .85))
    part(parent, 'cube', (0, 1.13, -.25), (1.6, .38, 2.16), '#1a2130')
    part(parent, 'cube', (0, 1.13, -.25), (1.69, .38, 1.8), '#1a2130')
    for sx in (-.88, .88):
        for sz in (-1.35, 1.35):
            part(parent, 'cube', (sx, .32, sz), (.3, .62, .62), '#111111')
    for sx in (-.6, .6):
        part(parent, 'cube', (sx, .62, 2.11), (.38, .18, .05), '#fff8dc', lit=False)
        part(parent, 'cube', (sx, .62, -2.11), (.38, .16, .05), '#ff2020', lit=False)


class Car(Entity):
    def __init__(self, lane, x):
        super().__init__()
        self.dir = 1 if lane == 0 else -1
        self.lane_z = 45.2 if lane == 0 else 50.8
        build_car(self, random.choice(CAR_COLS))
        Entity(parent=self, model='quad', color=color.rgba(1, .95, .75, .09), rotation_x=90, scale=(2.8, 9),
               position=(0, .06, 6.5), shader=unlit_shader, double_sided=True)
        self.shadow = Entity(parent=self, model='quad', color=color.rgba(0, 0, 0, .4), rotation_x=90,
                             scale=(2.1, 4.6), y=.04, shader=unlit_shader, double_sided=True)
        self.max_speed = random.uniform(11, 18)
        self.speed = self.max_speed
        self.cx = x
        self.rotation_y = 90 if self.dir == 1 else -90
        self.position = (self.cx, 0, self.lane_z)
        self.honk_cd = 0
        self.bubble = None
        self.btime = 0

    def respawn(self):
        self.max_speed = random.uniform(11, 19)
        self.speed = self.max_speed
        start = -90 * self.dir - random.uniform(0, 30) * self.dir
        for c in CARS:
            if c is not self and c.dir == self.dir and abs(c.cx - start) < 9:
                start -= 12 * self.dir
        self.cx = start

    def update(self):
        dt = min(time.dt, .05)
        ahead = None
        best = 1e9
        for c in CARS:
            if c is self or c.dir != self.dir:
                continue
            gap = (c.cx - self.cx) * self.dir
            if 0 < gap < best:
                best, ahead = gap, c
        target = self.max_speed
        if ahead and best < 9:
            target = min(target, ahead.speed * .95)
        self.speed = lerp(self.speed, target, min(1, dt * 3))
        self.cx += self.dir * self.speed * dt
        if self.cx * self.dir > 90:
            self.respawn()
        self.position = (self.cx, 0, self.lane_z)
        # klaxon si le joueur est sur la voie devant
        self.honk_cd -= dt
        if not player_state['dead'] and abs(player.z - self.lane_z) < 2.2:
            dx = (player.x - self.cx) * self.dir
            if 3 < dx < 20 and self.honk_cd <= 0:
                self.honk_cd = 3
                self.say('TUUUT !')
        if self.bubble:
            self.btime -= dt
            self.bubble.position = self.world_position + Vec3(0, 2.6, 0)
            if self.btime <= 0:
                destroy(self.bubble)
                self.bubble = None

    def say(self, text):
        if self.bubble:
            destroy(self.bubble)
        self.bubble = make_bubble(text, '#ff5555', 16)
        self.btime = 1.2


CARS = []
for i in range(5):
    CARS.append(Car(0, -80 + i * 34 + random.uniform(0, 8)))
for i in range(5):
    CARS.append(Car(1, 80 - i * 34 - random.uniform(0, 8)))
CAR_LIGHT_SLOTS = list(range(STATIC_LIGHTS, MAX_L))

# voitures garees sur le parking (decor)
for (x, z, r, col) in ((19, 6, 0, '#7f8c8d'), (27, 12.5, 180, '#a83232')):
    pc = Entity(position=(x, 0, z), rotation_y=r)
    build_car(pc, col)
    add_solid(x - 1, x + 1, z - 2.15, z + 2.15)
    CAM_BOXES.append([x - 1, 0, z - 2.1, x + 1, 1.4, z + 2.1, None])

# ---------------------------------------------------------------------------
#  OBJETS A PORTER
# ---------------------------------------------------------------------------
ITEMS = []


class Item(Entity):
    def __init__(self, key, name, pos, builder, shop=False):
        super().__init__(position=pos)
        self.key, self.name, self.home = key, name, Vec3(pos)
        builder(self)
        self.shop = shop
        self.paid = False
        self.carried = False
        ITEMS.append(self)

    def reset(self):
        self.parent = scene
        self.position = self.home
        self.rotation = (0, 0, 0)
        self.carried = False
        self.paid = False


def mk_cafe(e):
    part(e, 'cube', (0, .11, 0), (.15, .22, .15), '#f4f1ea')
    part(e, 'cube', (0, .1, 0), (.16, .07, .16), '#8b5a2b')
    part(e, 'cube', (0, .235, 0), (.16, .04, .16), '#3a2416')


def mk_chips(e):
    part(e, 'cube', (0, .18, 0), (.28, .36, .1), '#f2c230')
    part(e, 'cube', (0, .2, .052), (.2, .1, .01), '#d63031')


def mk_canette(e):
    part(e, 'cube', (0, .12, 0), (.12, .24, .12), '#d62a2a')
    part(e, 'cube', (0, .245, 0), (.1, .02, .1), '#cccccc')


def mk_plot(e):
    for i, (s, c) in enumerate(((.42, '#ff6a00'), (.32, '#ffffff'), (.24, '#ff6a00'), (.14, '#ff6a00'))):
        part(e, 'cube', (0, .06 + i * .16, 0), (s, .16, s), c)
    part(e, 'cube', (0, .02, 0), (.5, .04, .5), '#ff6a00')


cafe = Item('cafe', 'le cafe', (16.95, 1.06, 32.6), mk_cafe, shop=True)
chips = Item('chips', 'les chips', (24.0, 1.72, 30.6), mk_chips, shop=True)
canette = Item('canette', 'la canette', (28.4, 0, 20.0), mk_canette, shop=True)
plot = Item('plot', 'le plot', (16.0, 0, 0.0), mk_plot)
LITB2 = Batch(True)
LITB2.box((28.4, .45, 20.0), (.6, .9, .6), '#cfd3d6')            # petit presentoir sous la canette
LITB2.build()
add_solid(28.1, 28.7, 19.7, 20.3)
canette.home = Vec3(28.4, .92, 20.0)
canette.position = canette.home

# ---------------------------------------------------------------------------
#  LE JOUEUR
# ---------------------------------------------------------------------------
SPAWN = Vec3(1.5, 0, -29)
player = Entity(position=SPAWN)
pm = Entity(parent=player)          # le modele (aplati quand on se fait ecraser)
P_HIPS, P_ARMS = [], []
part(pm, 'sphere', (0, .72, 0), (.78, .82, .66), '#e8772e')       # sweat
part(pm, 'sphere', (0, 1.02, -.24), (.56, .34, .3), '#c9611f')    # capuche
part(pm, 'cube', (0, .62, .31), (.36, .16, .05), '#c9611f')       # poche
part(pm, 'sphere', (0, 1.27, 0), .56, '#f1c7a1')                  # tete
part(pm, 'sphere', (0, 1.45, -.02), (.58, .34, .58), '#2f6fe0')   # bonnet
part(pm, 'cube', (0, 1.36, 0), (.6, .08, .6), '#1f4fb0')
part(pm, 'sphere', (0, 1.66, -.02), .17, '#ffffff')               # pompon
for sx in (-.11, .11):
    part(pm, 'cube', (sx, 1.29, .265), (.07, .11, .04), '#111111')
part(pm, 'sphere', (0, 1.2, .28), (.09, .07, .06), '#e8a98a')     # nez
for sx in (-.16, .16):
    hp = Entity(parent=pm, position=(sx, .4, 0))
    part(hp, 'cube', (0, -.19, 0), (.18, .38, .2), '#2b3550')
    part(hp, 'cube', (0, -.37, .05), (.22, .1, .3), '#f2f2f2')
    P_HIPS.append(hp)
for sx in (-1, 1):
    sh = Entity(parent=pm, position=(sx * .38, .88, 0))
    part(sh, 'cube', (0, -.2, 0), (.14, .42, .16), '#e8772e')
    part(sh, 'sphere', (0, -.43, 0), .13, '#f1c7a1')
    P_ARMS.append(sh)
p_shadow = Entity(parent=player, model=Circle(16), color=color.rgba(0, 0, 0, .5), rotation_x=90, y=.03,
                  scale=.95, shader=unlit_shader, double_sided=True)

player_state = dict(vel=Vec3(0, 0, 0), vy=0.0, y=0.0, dead=False, dead_t=0.0, sitting=None, carry=None,
                    phase=0.0, deaths=0, shout_cd=0.0, bubble=None, btime=0.0,
                    in_pak=False, in_club=False, allowed=False, road_north=False, door_cd=0.0, all_done=False)
P_RADIUS = .38

# ---------------------------------------------------------------------------
#  CAMERA
# ---------------------------------------------------------------------------
cam_pivot = Entity(position=SPAWN + Vec3(0, 1.3, 0))
camera.parent = cam_pivot
camera.position = (0, 0, -8)
camera.rotation = (0, 0, 0)
camera.fov = 68
cam_state = dict(yaw=0.0, pitch=22.0, dist=8.0)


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


# ---------------------------------------------------------------------------
#  INTERFACE
# ---------------------------------------------------------------------------
TASKS = [
    ('pakpak', "Entrer dans le Pakpak"),
    ('vol', "Piquer un truc au Pakpak"),
    ('banc', "S'asseoir sur un banc du parc"),
    ('crier', "Faire sursauter la file d'attente"),
    ('route', "Traverser la route (aller-retour)"),
    ('boite', "Entrer dans la boite de nuit"),
]
DONE = {k: False for k, _ in TASKS}

Text(parent=camera.ui, text='NIVEAU 1  -  La rue, la nuit', position=window.top_left + Vec2(.03, -.03),
     origin=(-.5, .5), scale=1.3, color=C('#ffd34d'))
deaths_txt = Text(parent=camera.ui, text='', position=window.top_left + Vec2(.03, -.08), origin=(-.5, .5),
                  scale=1.0, color=C('#ff8080'))
panel = Entity(parent=camera.ui, model='quad', color=color.rgba(0, 0, 0, .5), origin=(.5, .5),
               position=window.top_right + Vec2(-.02, -.02), scale=(.5, .05 + .042 * (len(TASKS) + 1)))
Text(parent=camera.ui, text='A faire :', position=window.top_right + Vec2(-.5, -.035), origin=(-.5, .5),
     scale=1.2, color=C('#ffffff'))
task_txts = {}
for i, (k, label) in enumerate(TASKS):
    task_txts[k] = Text(parent=camera.ui, text='[  ]  ' + label, origin=(-.5, .5), scale=1.0,
                        position=window.top_right + Vec2(-.49, -.085 - i * .042), color=C('#e8e8e8'))
Text(parent=camera.ui, origin=(-.5, -.5), position=window.bottom_left + Vec2(.02, .02), scale=.85,
     color=C('#c8cce0'),
     text='ZQSD / WASD / fleches : bouger   Souris : camera   Molette : zoom   Shift : courir\n'
          'Espace : sauter   E : interagir / porter / s\'asseoir   F : crier   Echap : liberer la souris')
prompt_txt = Text(parent=camera.ui, text='', origin=(0, 0), position=(0, -.33), scale=1.4,
                  background=True, color=C('#ffffff'))
notif_txt = Text(parent=camera.ui, text='', origin=(0, 0), position=(-.1, .2), scale=1.4, color=C('#7dff9a'))
big_txt = Text(parent=camera.ui, text='', origin=(0, 0), position=(0, .08), scale=4, color=C('#ff3b3b'))
sub_txt = Text(parent=camera.ui, text='', origin=(0, 0), position=(0, -.02), scale=1.4, color=C('#ffffff'))
ui_state = dict(notif_t=0.0)


def notify(text, col='#7dff9a', dur=3.0):
    notif_txt.text = text
    notif_txt.color = C(col)
    ui_state['notif_t'] = dur


def complete(key):
    if DONE[key]:
        return
    DONE[key] = True
    label = dict(TASKS)[key]
    t = task_txts[key]
    t.text = '[X]  ' + label
    t.color = C('#7dff9a')
    notify('Tache accomplie : ' + label)
    if all(DONE.values()):
        player_state['all_done'] = True
        big_txt.text = 'NIVEAU 1 TERMINE !'
        big_txt.color = C('#7dff9a')
        sub_txt.text = 'Bravo ! Tu peux continuer a te balader.'
        invoke(lambda: (setattr(big_txt, 'text', ''), setattr(sub_txt, 'text', '')), delay=6)


def player_say(text, col='#ffffff', dur=1.5):
    s = player_state
    if s['bubble']:
        destroy(s['bubble'])
    s['bubble'] = make_bubble(text, col, 18)
    s['btime'] = dur


# ---------------------------------------------------------------------------
#  INTERACTIONS
# ---------------------------------------------------------------------------
def nearest_interaction():
    s = player_state
    if s['dead']:
        return None
    if s['sitting']:
        return ('Se lever', stand_up)
    pos = player.position
    carry = s['carry']
    best, bd = None, 1e9
    d = distance_xz(player, bouncer)
    if d < 2.6:
        label = 'Donner ' + carry.name + ' au videur' if carry and not s['allowed'] else 'Parler au videur'
        best, bd = (label, talk_bouncer), d - .8
    d = distance_xz(player, cashier)
    if d < 2.9 and d < bd:
        best, bd = ('Parler a la caissiere', talk_cashier), d
    for it in ITEMS:
        if it.carried or carry:
            continue
        d = math.hypot(it.x - pos.x, it.z - pos.z)
        if d < 1.5 and d < bd:
            best, bd = ('Prendre ' + it.name, lambda it=it: pick_item(it)), d
    for b in BENCHES:
        d = math.hypot(b.x - pos.x, b.z - pos.z)
        if d < 1.7 and d < bd:
            best, bd = ("S'asseoir", lambda b=b: sit(b)), d
    for p in PEOPLE:
        if p.talk_lines and p is not bouncer:
            d = distance_xz(player, p)
            if d < 1.9 and d < bd:
                best, bd = ('Parler', lambda p=p: p.say(random.choice(p.talk_lines), 3.5)), d
    if best is None and carry:
        return ('Poser ' + carry.name, drop_item)
    return best


def pick_item(it):
    s = player_state
    it.carried = True
    it.parent = pm
    it.position = (0, .72, .5)
    it.rotation = (0, 0, 0)
    s['carry'] = it


def drop_item():
    s = player_state
    it = s['carry']
    if not it:
        return
    s['carry'] = None
    it.carried = False
    wp = player.position + player.forward * .7
    it.parent = scene
    it.position = (wp.x, 0, wp.z)
    it.rotation = (0, player.rotation_y, 0)


def sit(b):
    s = player_state
    if s['carry']:
        drop_item()
    s['sitting'] = b
    s['vel'] = Vec3(0, 0, 0)
    player.position = Vec3(b.x, 0, b.z) + b.fwd * .05
    player.rotation_y = b.rot
    for hp in P_HIPS:
        hp.rotation_x = -80
    pm.y = .14
    if b.in_park:
        complete('banc')


def stand_up():
    s = player_state
    b = s['sitting']
    if not b:
        return
    s['sitting'] = None
    player.position = Vec3(b.x, 0, b.z) + b.fwd * .85
    for hp in P_HIPS:
        hp.rotation_x = 0
    pm.y = 0


def talk_bouncer():
    s = player_state
    if s['allowed']:
        bouncer.say('Vas-y, entre. Amuse-toi bien.', 3)
        return
    it = s['carry']
    if it and it.key == 'cafe':
        s['carry'] = None
        destroy(it)
        ITEMS.remove(it)
        bouncer.say("Un cafe ! T'es un bon, toi. Vas-y, entre.", 4, '#7dff9a')
        s['allowed'] = True
        club_door[4] = False
        bouncer.animate_position(Vec3(-10.4, 0, 29.6), duration=1.0)
        bouncer.animate_rotation_y(180, duration=1.0)
        notify('Le videur te laisse passer !', '#ff9de0')
    elif it:
        bouncer.say("C'est quoi ca ? Moi je veux un CAFE.", 3.5)
    else:
        bouncer.say("Pas ce soir. Ramene-moi un cafe du Pakpak, on en reparle.", 4.5)


def talk_cashier():
    s = player_state
    it = s['carry']
    if it and it.shop and not it.paid:
        it.paid = True
        cashier.say("Allez, cadeau pour cette fois. Il est tard.", 3.5)
    else:
        cashier.say(random.choice(["Bonsoir ! Fais pas de betises, hein.", "Le cafe est sur le comptoir.",
                                   "Ouvert toute la nuit, 7 jours sur 7 !"]), 3.5)


def shout():
    s = player_state
    if s['shout_cd'] > 0 or s['dead']:
        return
    s['shout_cd'] = .8
    player_say('HE !', '#ffd34d', 1.0)
    pm.animate_scale(Vec3(1.15, 1.15, 1.15), duration=.08)
    invoke(lambda: pm.animate_scale(Vec3(1, 1, 1) if not s['dead'] else Vec3(1.4, .12, 1.4), duration=.12), delay=.1)
    scared_queue = False
    for p in PEOPLE:
        if distance_xz(player, p) < 7:
            p.startle()
            if p in QUEUE:
                scared_queue = True
    if scared_queue:
        complete('crier')


def die():
    s = player_state
    if s['dead']:
        return
    if s['sitting']:
        stand_up()
    s['dead'] = True
    s['dead_t'] = 2.4
    s['deaths'] += 1
    pm.scale = Vec3(1.4, .12, 1.4)
    pm.y = 0
    big_txt.text = 'ECRASE !'
    big_txt.color = C('#ff3b3b')
    sub_txt.text = 'Regarde avant de traverser...'
    deaths_txt.text = 'Ecrase %d fois' % s['deaths']
    s['road_north'] = False
    if s['carry']:
        it = s['carry']
        s['carry'] = None
        it.reset()


def respawn():
    s = player_state
    s['dead'] = False
    pm.scale = Vec3(1, 1, 1)
    player.position = SPAWN
    player.rotation_y = 0
    s['vel'] = Vec3(0, 0, 0)
    s['vy'] = 0
    cam_state['yaw'] = 0
    big_txt.text = ''
    sub_txt.text = ''


# ---------------------------------------------------------------------------
#  COLLISIONS
# ---------------------------------------------------------------------------
def resolve(pos, r):
    for _ in range(2):
        for s in SOLIDS:
            if not s[4]:
                continue
            x0, x1, z0, z1 = s[0], s[1], s[2], s[3]
            cx = min(max(pos.x, x0), x1)
            cz = min(max(pos.z, z0), z1)
            dx, dz = pos.x - cx, pos.z - cz
            d2 = dx * dx + dz * dz
            if d2 < r * r:
                if d2 > 1e-10:
                    d = math.sqrt(d2)
                    pos.x += dx / d * (r - d)
                    pos.z += dz / d * (r - d)
                else:
                    pens = [(pos.x - x0 + r, -1, 0), (x1 - pos.x + r, 1, 0), (pos.z - z0 + r, 0, -1), (z1 - pos.z + r, 0, 1)]
                    p, sx, sz = min(pens)
                    pos.x += sx * p
                    pos.z += sz * p
        circles = CIRCLES + [(p.x, p.z, p.radius) for p in PEOPLE if p.solid and p.kind != 'dancer']
        for (cx, cz, cr) in circles:
            dx, dz = pos.x - cx, pos.z - cz
            rr = r + cr
            d2 = dx * dx + dz * dz
            if d2 < rr * rr:
                d = math.sqrt(d2) if d2 > 1e-10 else 1e-5
                if d2 <= 1e-10:
                    dx, dz = 1, 0
                pos.x += dx / d * (rr - d)
                pos.z += dz / d * (rr - d)
    pos.x = min(max(pos.x, -70), 70)
    pos.z = min(max(pos.z, -34.6), 57.4)
    return pos


def inside(rect, pos, m=0.0):
    return rect[0] + m < pos.x < rect[1] - m and rect[2] + m < pos.z < rect[3] - m


# ---------------------------------------------------------------------------
#  BOUCLE DE JEU
# ---------------------------------------------------------------------------
mouse.locked = not TEST_MODE
world_t = dict(t=0.0, tile_t=0.0)
DANCE_COLS = [C(c) for c in ('#ff2fd0', '#2fe6ff', '#ffe02f', '#7a2fff', '#2fff7a', '#ff4f2f')]


def key_down(*names):
    return any(held_keys[n] for n in names)


def update():
    dt = min(time.dt, .05)
    s = player_state
    world_t['t'] += dt

    # --- camera (souris)
    if mouse.locked:
        cam_state['yaw'] += mouse.velocity[0] * 220
        cam_state['pitch'] -= mouse.velocity[1] * 160
    if key_down('j'):
        cam_state['yaw'] -= 90 * dt
    if key_down('l'):
        cam_state['yaw'] += 90 * dt

    # --- joueur
    if s['dead']:
        s['dead_t'] -= dt
        if s['dead_t'] <= 0:
            respawn()
    elif s['sitting']:
        if key_down('w', 'z', 's', 'a', 'q', 'd', 'up arrow', 'down arrow', 'left arrow', 'right arrow'):
            stand_up()
    else:
        mz = key_down('w', 'z', 'up arrow') - key_down('s', 'down arrow')
        mx = key_down('d', 'right arrow') - key_down('a', 'q', 'left arrow')
        yaw = math.radians(cam_state['yaw'])
        fwd = Vec3(math.sin(yaw), 0, math.cos(yaw))
        right = Vec3(math.cos(yaw), 0, -math.sin(yaw))
        wish = fwd * mz + right * mx
        if wish.length() > 0:
            wish = wish.normalized()
        run = key_down('shift', 'left shift', 'right shift')
        speed = 7.2 if run else 4.0
        s['vel'] = lerp(s['vel'], wish * speed, min(1, dt * 10))
        pos = player.position + s['vel'] * dt
        pos.y = 0
        pos = resolve(pos, P_RADIUS)
        # saut
        s['vy'] -= 20 * dt
        s['y'] = max(0.0, s['y'] + s['vy'] * dt)
        if s['y'] <= 0:
            s['vy'] = 0
        player.position = Vec3(pos.x, 0, pos.z)
        pm.y = s['y']
        sp = s['vel'].length()
        if sp > .3:
            target = math.degrees(math.atan2(s['vel'].x, s['vel'].z))
            player.rotation_y = lerp_angle(player.rotation_y, target, dt * 12)
            s['phase'] += dt * sp * 2.6
            a = math.sin(s['phase']) * min(40, sp * 8)
            P_HIPS[0].rotation_x, P_HIPS[1].rotation_x = a, -a
            P_ARMS[0].rotation_x, P_ARMS[1].rotation_x = -a * .8, a * .8
            pm.rotation_z = math.sin(s['phase']) * 6      # dandinement
        else:
            for e in P_HIPS + P_ARMS:
                e.rotation_x = lerp(e.rotation_x, 0, dt * 10)
            pm.rotation_z = lerp(pm.rotation_z, 0, dt * 10)
        p_shadow.scale = .95 / (1 + s['y'] * .5)

        # --- voitures
        for c in CARS:
            if abs(player.x - c.cx) < 2.25 and abs(player.z - c.lane_z) < 1.15 and s['y'] < 1.2:
                die()
                break

        # --- zones / taches
        was_pak = s['in_pak']
        s['in_pak'] = inside(PAK, player.position)
        if s['in_pak']:
            complete('pakpak')
        if was_pak and not s['in_pak'] and s['carry'] and s['carry'].shop and not s['carry'].paid:
            cashier.say('HE ! VOLEUR ! REVIENS ICI !', 3.5, '#ff5555')
            complete('vol')
        s['in_club'] = inside(CLUB, player.position)
        if s['in_club']:
            complete('boite')
        if player.z > 54.5:
            if not s['road_north']:
                notify("De l'autre cote ! Maintenant reviens...", '#ffd34d')
            s['road_north'] = True
        if s['road_north'] and player.z < 41.5:
            complete('route')
        # le videur bloque les resquilleurs
        s['door_cd'] -= dt
        if not s['allowed'] and math.hypot(player.x + 11.5, player.z - 27) < 2.0 and s['door_cd'] <= 0:
            s['door_cd'] = 4
            bouncer.say(random.choice(['Hop hop hop, pas si vite !', "Derriere, la file d'attente !",
                                       "T'es sur la liste ? Non."]), 3)

    s['shout_cd'] -= dt

    # --- toits caches quand on est dedans
    club_roof.enabled = not s['in_club']
    pak_roof.enabled = not s['in_pak']

    # --- camera : suit le joueur, evite les murs
    indoor = s['in_club'] or s['in_pak']
    pmin = 42 if indoor else 5
    cam_state['pitch'] = min(max(cam_state['pitch'], pmin), 80)
    target_dist = min(cam_state['dist'], 9 if indoor else 30)
    cam_pivot.position = lerp(cam_pivot.position, player.position + Vec3(0, 1.3 + s['y'] * .5, 0), min(1, dt * 12))
    cam_pivot.rotation = (cam_state['pitch'], cam_state['yaw'], 0)
    o = cam_pivot.world_position
    back = -cam_pivot.forward
    hit = target_dist
    for b in CAM_BOXES:
        if b[6] == 'club' and s['in_club']:
            continue
        if b[6] == 'pak' and s['in_pak']:
            continue
        t = ray_box(o, back, b)
        if t is not None and t < hit:
            hit = t
    camera.z = lerp(camera.z, -max(1.2, hit - .35), min(1, dt * 15)) if hit >= target_dist else -max(1.2, hit - .35)
    R.set_shader_input('cam_pos', camera.world_position)

    # --- lumieres dynamiques : phares des voitures les plus proches
    cars = sorted(CARS, key=lambda c: abs(c.cx - player.x) + abs(c.lane_z - player.z))
    for slot, c in zip(CAR_LIGHT_SLOTS, cars):
        set_light(slot, (c.cx + c.dir * 4.0, .9, c.lane_z), (1.0, .93, .75), 10, 1.4)
    # boite : spots qui changent de couleur, piste de danse
    tt = world_t['t']
    for i, li in enumerate(club_lights):
        h = (tt * 60 + i * 90) % 360
        col = color.hsv(h, 1, 1)
        set_light(li, ((-26, -26, -18, -18)[i], 6.5, (14, 30, 14, 30)[i]), (col[0], col[1], col[2]), 10, 1.3)
    world_t['tile_t'] -= dt
    if world_t['tile_t'] <= 0:
        world_t['tile_t'] = .35
        for tile in DANCE_TILES:
            tile.color = random.choice(DANCE_COLS)
    disco.rotation_y += dt * 90

    # --- bulles / UI
    if s['bubble']:
        s['btime'] -= dt
        s['bubble'].position = player.world_position + Vec3(0, 2.2, 0)
        if s['btime'] <= 0:
            destroy(s['bubble'])
            s['bubble'] = None
    inter = nearest_interaction()
    prompt_txt.text = ('[E]  ' + inter[0]) if inter else ''
    prompt_txt.enabled = bool(inter)
    if ui_state['notif_t'] > 0:
        ui_state['notif_t'] -= dt
        if ui_state['notif_t'] <= 0:
            notif_txt.text = ''


def input(key):
    s = player_state
    if key == 'escape':
        mouse.locked = not mouse.locked
    elif key == 'left mouse down' and not mouse.locked and not TEST_MODE:
        mouse.locked = True
    elif key == 'e':
        inter = nearest_interaction()
        if inter:
            inter[1]()
    elif key == 'f':
        shout()
    elif key == 'space':
        if not s['dead'] and not s['sitting'] and s['y'] <= 0:
            s['vy'] = 7.0
    elif key == 'scroll up':
        cam_state['dist'] = max(3.0, cam_state['dist'] - 1.0)
    elif key == 'scroll down':
        cam_state['dist'] = min(18.0, cam_state['dist'] + 1.0)


# ---------------------------------------------------------------------------
#  MODE TEST (captures d'ecran automatiques puis quitte)
# ---------------------------------------------------------------------------
if TEST_MODE:
    import os
    out_dir = sys.argv[sys.argv.index('--test') + 1] if len(sys.argv) > sys.argv.index('--test') + 1 else '.'
    shots = [
        ((1.5, -29), 0, 18, 9),
        ((-6, 18), -60, 20, 9),
        ((10, 25.5), 90, 20, 8),
        ((22, 27), 60, 50, 8),
        ((20, -12), 150, 25, 9),
        ((0, 40), 20, 15, 9),
        ((-20, 22), 0, 50, 8),
    ]
    test_state = dict(i=0, f=0)

    def test_tick():
        st = test_state
        st['f'] += 1
        if st['i'] >= len(shots):
            if st['f'] == 2:
                player.position = Vec3(17.5, 0, 32.6)
                print('INTER', nearest_interaction()[0], flush=True)
                print('INTER0', nearest_interaction()[0], flush=True)
                pick_item(cafe)
                player_state['allowed'] = False
                club_door[4] = True
                player.position = Vec3(-9.6, 0, 27)
                print('INTER2', nearest_interaction()[0], flush=True)
                talk_bouncer()
                print('ALLOWED', player_state['allowed'], club_door[4], flush=True)
                player.position = Vec3(23, 0, -11.9)
                print('INTER3', nearest_interaction()[0], flush=True)
                nearest_interaction()[1]()
                print('BANC', DONE['banc'], flush=True)
                stand_up()
            if st['f'] == 4:
                c = CARS[0]
                player.position = Vec3(c.cx + 1, 0, c.lane_z)
            if st['f'] == 8:
                print('DEAD', player_state['dead'], player_state['deaths'], flush=True)
            if st['f'] > 10:
                app.userExit()
            return
        (x, z), yaw, pitch, dist = shots[st['i']]
        if st['f'] == 1:
            player.position = Vec3(x, 0, z)
            cam_pivot.position = player.position + Vec3(0, 1.3, 0)
            cam_state.update(yaw=yaw, pitch=pitch, dist=dist)
            if st['i'] == 6:
                player_state['allowed'] = True
                club_door[4] = False
        if st['f'] == 25:
            ok = app.win.saveScreenshot(Filename.fromOsSpecific(os.path.join(out_dir, 'shot_%d.png' % st['i'])))
            print('SHOT', st['i'], ok, flush=True)
            st['i'] += 1
            st['f'] = 0

    Entity(update=test_tick)

app.run()
