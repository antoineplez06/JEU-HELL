# -*- coding: utf-8 -*-
"""
RENDU - shaders et lumieres.

Direction artistique : "diorama de nuit facon livre d'images".
 - lumiere ambiante en degrade (ciel bleu-lilas au-dessus, sol prune en dessous)
 - lune en ombrage doux "dessin anime" (une bande, bords flous)
 - lampadaires chauds qui font des flaques de lumiere ambree
 - liseré bleute sur les personnages pour qu'ils se detachent du decor
 - brouillard violet qui fond le lointain dans le ciel
"""
from ursina import Shader, Vec3
from panda3d.core import PTA_LVecBase4f, LVecBase4f

MAX_L = 32

_VERT = '''
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
out vec3 wpos;
out vec3 wnorm;
out vec4 vcol;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    wpos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    wnorm = mat3(p3d_ModelMatrix) * p3d_Normal;
    vcol = p3d_Color;
}
'''

_FRAG_MONDE = '''
#version 140
uniform vec4 p3d_ColorScale;
uniform vec3 sky_amb;
uniform vec3 gnd_amb;
uniform vec3 moon_dir;
uniform vec3 moon_col;
uniform vec4 lamp_pos[32];
uniform vec4 lamp_col[32];
uniform vec3 cam_pos;
uniform vec3 fog_col;
uniform float fog_near;
uniform float fog_far;
uniform float rim_str;
uniform float trame;
uniform float trame_px;
in vec3 wpos;
in vec3 wnorm;
in vec4 vcol;
out vec4 frag;
void main() {
    vec4 base = p3d_ColorScale * vcol;
    vec3 n = length(wnorm) > 0.0001 ? normalize(wnorm) : vec3(0.0, 1.0, 0.0);
    vec3 light = mix(gnd_amb, sky_amb, n.y * 0.5 + 0.5);
    float w = dot(n, -moon_dir) * 0.5 + 0.5;
    float toon = smoothstep(0.44, 0.56, w);
    light += moon_col * mix(w, toon, 0.85);
    float lampe = 0.0;
    for (int i = 0; i < 32; i++) {
        vec3 d = lamp_pos[i].xyz - wpos;
        float dist = length(d);
        float r = max(lamp_pos[i].w, 0.001);
        float att = clamp(1.0 - dist / r, 0.0, 1.0);
        // flaque de lumiere au bord net (dessin anime) + un peu de degrade
        float flaque = smoothstep(0.28, 0.33, att) * smoothstep(0.4, 0.8, n.y);
        att = att * att * (3.0 - 2.0 * att);
        float nd = dot(n, d / max(dist, 0.001)) * 0.5 + 0.5;
        float k = (att * 0.55 + flaque * 0.45) * (0.2 + 0.8 * smoothstep(0.3, 0.6, nd));
        light += lamp_col[i].rgb * k;
        lampe += k;
    }
    vec3 c = base.rgb * light;
    // trame BD (points) dans les zones d'ombre
    if (trame > 0.001) {
        float s = clamp(1.0 - toon * 0.6 - lampe * 1.4, 0.0, 1.0);
        vec2 g = mat2(0.7071, -0.7071, 0.7071, 0.7071) * gl_FragCoord.xy / trame_px;
        vec2 fq = fract(g) - 0.5;
        float rr = sqrt(s) * 0.48;
        float pt = 1.0 - smoothstep(rr - 0.1, rr + 0.1, length(fq));
        c *= 1.0 - pt * trame * s;
    }
    vec3 v = normalize(cam_pos - wpos);
    float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0) * rim_str;
    c += rim * vec3(0.55, 0.62, 1.0) * (0.35 + base.rgb * 0.65);
    c = c / (1.0 + c * 0.22) * 1.14;
    float dd = length(wpos - cam_pos);
    float f = clamp((dd - fog_near) / (fog_far - fog_near), 0.0, 1.0);
    c = mix(c, fog_col, f * f * (3.0 - 2.0 * f) * 0.92);
    frag = vec4(c, base.a);
}
'''
MONDE = Shader(name='monde', language=Shader.GLSL, vertex=_VERT, fragment=_FRAG_MONDE)

# mains a la 1re personne : meme eclairage, mais profondeur ecrasee tout devant (ne rentrent jamais dans les murs)
_VERT_VM = _VERT.replace('    vcol = p3d_Color;', '''    vcol = p3d_Color;
    gl_Position.z = -gl_Position.w + (gl_Position.z + gl_Position.w) * 0.03;''')
VM = Shader(name='vm', language=Shader.GLSL, vertex=_VERT_VM, fragment=_FRAG_MONDE)

# personnages en un seul morceau : chaque sommet suit un "os" (torse, tete, membres).
# 1 dessin par perso au lieu de 11 (le plus gros gain de performance).
_VERT_SKIN = '''
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
uniform mat4 bones[18];
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
in float bone;
out vec3 wpos;
out vec3 wnorm;
out vec4 vcol;
void main() {
    int bi = int(bone + 0.5);
    mat4 b = bones[bi];
    if (bi >= 10) b = bones[1] * b;      // visage : expression locale, puis la tete
    vec4 v = b * p3d_Vertex;
    gl_Position = p3d_ModelViewProjectionMatrix * v;
    wpos = (p3d_ModelMatrix * v).xyz;
    wnorm = mat3(p3d_ModelMatrix) * (mat3(b) * p3d_Normal);
    vcol = p3d_Color;
}
'''
MONDE_SKIN = Shader(name='monde_skin', language=Shader.GLSL, vertex=_VERT_SKIN, fragment=_FRAG_MONDE)

# toutes les ombres des persos en un seul dessin : (x, z, taille, opacite) par perso
_VERT_OMBRES = '''
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
uniform vec4 ombres[128];
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
in float bone;
out vec3 wpos;
out vec3 wnorm;
out vec4 vcol;
void main() {
    vec4 o = ombres[int(bone + 0.5)];
    vec4 v = vec4(o.x + p3d_Vertex.x * o.z, 0.035, o.y + p3d_Vertex.z * o.z, 1.0);
    gl_Position = p3d_ModelViewProjectionMatrix * v;
    wpos = (p3d_ModelMatrix * v).xyz;
    wnorm = vec3(0.0, 1.0, 0.0);
    vcol = vec4(p3d_Color.rgb, p3d_Color.a * o.w);
}
'''

# objets lumineux (fenetres allumees, neons, ampoules) : pas d'ombrage, juste le brouillard
_FRAG_LUM = '''
#version 140
uniform vec4 p3d_ColorScale;
uniform vec3 cam_pos;
uniform vec3 fog_col;
uniform float fog_near;
uniform float fog_far;
in vec3 wpos;
in vec3 wnorm;
in vec4 vcol;
out vec4 frag;
void main() {
    vec4 base = p3d_ColorScale * vcol;
    float dd = length(wpos - cam_pos);
    float f = clamp((dd - fog_near) / (fog_far - fog_near), 0.0, 1.0);
    vec3 c = mix(base.rgb, fog_col, f * f * 0.6);
    frag = vec4(c, base.a);
}
'''
LUMINEUX = Shader(name='lumineux', language=Shader.GLSL, vertex=_VERT, fragment=_FRAG_LUM)
OMBRES = Shader(name='ombres', language=Shader.GLSL, vertex=_VERT_OMBRES, fragment=_FRAG_LUM)

# ciel : couleurs des sommets telles quelles
CIEL = Shader(name='ciel', language=Shader.GLSL, vertex=_VERT, fragment='''
#version 140
uniform vec4 p3d_ColorScale;
in vec3 wpos;
in vec3 wnorm;
in vec4 vcol;
out vec4 frag;
void main() {
    frag = p3d_ColorScale * vcol;
}
''')

LAMP_POS = PTA_LVecBase4f.empty_array(MAX_L)
LAMP_COL = PTA_LVecBase4f.empty_array(MAX_L)
_state = dict(n=0, render=None)
WARM = (1.0, .55, .2)           # lampadaires au sodium (orange)


def init(render):
    _state['render'] = render
    for i in range(MAX_L):
        LAMP_POS[i] = LVecBase4f(0, -500, 0, 0.001)
        LAMP_COL[i] = LVecBase4f(0, 0, 0, 0)
    R = render
    R.set_shader_input('lamp_pos', LAMP_POS)
    R.set_shader_input('lamp_col', LAMP_COL)
    R.set_shader_input('sky_amb', Vec3(.31, .41, .50))
    R.set_shader_input('gnd_amb', Vec3(.31, .25, .22))
    R.set_shader_input('moon_dir', Vec3(.45, -.62, -.64).normalized())
    R.set_shader_input('moon_col', Vec3(.24, .36, .46))
    R.set_shader_input('fog_col', Vec3(.15, .15, .16))
    R.set_shader_input('trame', .28)
    R.set_shader_input('trame_px', 5.0)
    R.set_shader_input('fog_near', 30.0)
    R.set_shader_input('fog_far', 170.0)
    R.set_shader_input('rim_str', 0.0)
    R.set_shader_input('cam_pos', Vec3(0, 0, 0))


def add_light(pos, col, radius, intensity=1.0):
    i = _state['n']
    _state['n'] += 1
    set_light(i, pos, col, radius, intensity)
    return i


_ATELIER = []


def lumieres_atelier():
    """2 lumières réservées aux mini-jeux vus de près (roulage, trace) : chacun les place en entrant."""
    if not _ATELIER:
        if nb_lights() <= MAX_L - 2:
            _ATELIER.extend([add_light((0, -50, 0), (0, 0, 0), .1, 0.0), add_light((0, -50, 0), (0, 0, 0), .1, 0.0)])
    return list(_ATELIER)


def nb_lights():
    return _state['n']


def set_light(i, pos, col, radius, intensity=1.0):
    LAMP_POS[i] = LVecBase4f(pos[0], pos[1], pos[2], radius)
    LAMP_COL[i] = LVecBase4f(col[0] * intensity, col[1] * intensity, col[2] * intensity, 1)


def set_cam(pos):
    _state['render'].set_shader_input('cam_pos', Vec3(pos[0], pos[1], pos[2]))
