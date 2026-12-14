# -*- coding: utf-8 -*-
"""
IVRESSE - alcoolemie du joueur, etats (aux noms absurdes), effets sur le corps et
sur l'ecran, nausee / vomi, coma.

Modele (simplifie mais inspire du reel) :
 - ce qu'on boit va d'abord dans l'estomac (grammes d'alcool pur),
 - l'estomac passe dans le sang petit a petit (plus vite si on a bu cul sec),
 - taux dans le sang (g/L) = grammes absorbes / (poids x 0,68)  [formule de Widmark],
 - le corps elimine un peu chaque seconde (temps du jeu accelere).
Une canette de 33 cl a 5 % ~ 0,3 g/L : on est a peine guilleret.
"""
import math
from ursina import Shader

POIDS = 65.0
R_WIDMARK = .68
ABSORPTION = .085        # part de l'estomac qui passe dans le sang par seconde
ELIMINATION = .0045      # g/L elimines par seconde
COMA = 4.0
NAUSEE_MONTE = .6          # V15 (demande d'Enzo) : la barre de vomi monte moins vite...
NAUSEE_DESCEND = 1.8       # ... et redescend plus vite

# (seuil en g/L, nom, petite description, couleur)
ETATS = [
    (0.00, 'Frais comme un gardon', "Tout va bien. Pour l'instant.", '#7dffb0'),
    (0.15, 'Légèrement guilleret', 'Tu souris aux lampadaires.', '#b6ff7d'),
    (0.35, 'Pompette distinguée', 'Tu parles un peu plus fort. Avec élégance.', '#e2ff6a'),
    (0.60, 'Philosophe de comptoir', 'Tu as une théorie sur tout.', '#ffe45f'),
    (0.85, "Meilleur ami de l'univers", "Tu aimes tout le monde. Même le videur.", '#ffc94d'),
    (1.10, 'Danseur incompris', 'Tes pieds ont leur propre playlist.', '#ffa64d'),
    (1.40, 'Poète du caniveau', "Les trottoirs t'inspirent.", '#ff8a4d'),
    (1.70, 'Pirate en perdition', 'Le sol tangue. Moussaillon !', '#ff6a4d'),
    (2.00, 'Boussole cassée', "Le nord est partout. Le sud aussi.", '#ff4d6a'),
    (2.40, 'Hélicoptère intérieur', 'Ferme les yeux et tout tourne.', '#e8384a'),
    (2.80, 'Limace philosophale', 'Avancer est une notion abstraite.', '#c02a3a'),
    (3.30, 'Statue de la rue', "Tu t'endors debout entre deux pas.", '#8e2030'),
    (4.00, 'Coma éthylique', 'Les secours arrivent...', '#5a1820'),
]

# V15 : trois stades cachés au-delà du 12e, qu'on ne découvre qu'en buvant à la 6 L de Grey Goose de Marl
STADES_MARL = [
    (3.60, 'Je me connais', "Tu connais tes limites. Elles sont loin derrière toi.", '#a0204a'),
    (3.90, "À l'aide", "Quelqu'un ? N'importe qui ? Le sol, peut-être ?", '#7a1648'),
    (4.20, 'Au bord du coma', "Un verre de plus et c'est le noir complet.", '#55123e'),
]
COMA_MARL = 4.55
MARL = dict(debloque=False)


def debloquer_stades():
    """ajoute les stades 13, 14 et 15 (le coma passe derrière). Renvoie True la première fois."""
    global COMA
    if MARL['debloque']:
        return False
    MARL['debloque'] = True
    coma = ETATS.pop()
    ETATS.extend(STADES_MARL)
    ETATS.append((COMA_MARL, coma[1], coma[2], coma[3]))
    COMA = COMA_MARL
    return True


PAROLES = {
    3: ["Tu sais ce qui est fou ? Les pigeons.", "En vrai... la vie c'est un Pakpak.", "J'ai une théorie."],
    4: ["Je t'aime bien toi.", "On est tous frères !", "Viens on fait un câlin collectif."],
    5: ["Écoute ce son dans ma tête !", "C'est MA chanson !!", "Regarde mes pas de danse."],
    6: ["Ô lampadaire, toi seul me comprends.", "Le bitume est si doux ce soir...", "Je vais écrire un livre."],
    7: ["Hissez la grand-voile !", "Terre ! Terre ! ...ah non, trottoir.", "Moussaillon, où est mon bateau ?"],
    8: ["C'est par où chez moi ?", "Le Pakpak a bougé.", "Qui a déplacé la route ?"],
    9: ["Ça tourne...", "Arrêtez le manège.", "Pourquoi le ciel est en bas ?"],
    10: ["Je... suis... une limace.", "Lentement... mais sûrement...", "Encore... un pas..."],
    11: ["Zzz...", "Je me repose deux secondes.", "...hein ? quoi ?"],
    12: ["JE ME CONNAIS. Je gère.", "T'inquiète, je connais mon corps.", "Encore un et j'arrête. Je me connais."],
    13: ["À l'aide...", "Quelqu'un... appelez ma mère...", "Je vois mes ancêtres. Ils me disent de boire de l'eau."],
    14: ["...", "*gargouille*", "C'est... joli... le noir..."],
}

REACTIONS = {
    2: ["T'as bu un coup toi, non ?", "Tu sens la bière."],
    4: ["Ça va mon grand ?", "Rentre chez toi, il est tard.", "T'es tout rouge."],
    6: ["Oula, t'es dans un sale état.", "Recule, tu sens le pastis.", "Bois de l'eau, sérieux."],
    9: ["Il tient plus debout lui.", "Appelez quelqu'un !", "Il va finir par terre."],
}


def etat(bac):
    i = 0
    for k, e in enumerate(ETATS):
        if bac >= e[0]:
            i = k
    return i


def lisse(a, b, x):
    if x <= a:
        return 0.0
    if x >= b:
        return 1.0
    t = (x - a) / (b - a)
    return t * t * (3 - 2 * t)


class Ivresse:
    def __init__(self):
        self.estomac = 0.0       # g d'alcool pas encore passe dans le sang
        self.bac = 0.0           # g/L
        self.nausee = 0.0        # 0..1 (1 = vomi)
        self.cale = 0.0          # secondes d'estomac "cale" (snack)
        self.vite = 0.0          # bonus d'absorption apres un cul sec
        self.max_bac = 0.0
        self.total_g = 0.0
        self.mult_nausee = 1.0   # competence "Estomac blinde"
        self.mult_elim = 1.0     # competence "Recup express"

    # --- boire
    def ingerer(self, g, culsec=False, degre=0.0):
        if g <= 0:
            return
        self.estomac += g
        self.total_g += g
        f = (.4 if self.cale > 0 else 1.0) * self.mult_nausee
        if culsec:
            self.vite = min(1.0, self.vite + g / 40)
            self.nausee += g * (.011 + .009 * self.bac) * (1 + degre / 22) * f * NAUSEE_MONTE
        else:
            self.nausee += g * (.003 + .003 * self.bac) * (1 + degre / 40) * f * NAUSEE_MONTE

    def manger(self):
        self.cale = 60.0
        self.nausee = max(0.0, self.nausee - .25)

    def a_venir(self):
        """g/L qui vont encore monter (alcool pas encore passe dans le sang)."""
        return self.estomac / (POIDS * R_WIDMARK)

    def vomir(self):
        """on rend tout ce qui etait encore dans l'estomac (l'alcool a venir est perdu)
        + un peu d'alcool deja dans le sang. Renvoie (g/L a venir perdus, g/L perdus tout de suite)."""
        perdu = self.a_venir()
        self.estomac = 0.0
        direct = min(self.bac, .08 + .04 * min(1.0, perdu * 2))
        self.bac -= direct
        self.nausee = 0.0
        self.vite = 0.0
        return perdu, direct

    # --- une frame
    def maj(self, dt):
        k = ABSORPTION * (1 + 1.6 * self.vite) * (.6 if self.cale > 0 else 1.0)
        a = self.estomac * min(1.0, k * dt)
        self.estomac -= a
        self.bac += a / (POIDS * R_WIDMARK)
        self.bac = max(0.0, self.bac - ELIMINATION * self.mult_elim * dt)
        self.vite = max(0.0, self.vite - dt * .05)
        self.cale = max(0.0, self.cale - dt)
        self.nausee = max(0.0, self.nausee - dt * .06 * NAUSEE_DESCEND)
        self.nausee += dt * max(0.0, self.bac - 2.3) * .03 * self.mult_nausee * NAUSEE_MONTE
        self.max_bac = max(self.max_bac, self.bac)

    @property
    def etat(self):
        return etat(self.bac)

    # --- intensite des effets (0..1), tous progressifs
    def fx(self):
        b = self.bac
        return dict(
            balance=lisse(.3, 3.2, b),            # corps qui oscille
            derive=lisse(.7, 3.3, b),             # la direction part toute seule
            inertie=lisse(.5, 3.0, b),            # controles qui glissent
            mou=lisse(.6, 3.6, b),                # muscles plus mous
            trebuche=lisse(1.0, 3.0, b),          # risque de trebucher en marchant
            chute=lisse(1.6, 3.4, b),             # un faux pas devient une chute
            lent=lisse(2.4, 3.8, b),              # on avance plus lentement
            hoquet=lisse(.5, 2.0, b),
            ecran=lisse(.25, 3.6, b),             # effets d'ecran
            double=lisse(.9, 3.6, b),
            vague=lisse(.5, 3.4, b),
            flou=lisse(1.4, 3.9, b),
            tunnel=.8 * lisse(2.0, 3.8, b),       # V15 : vision en tunnel quand on est très bourré
            roulis=lisse(.6, 3.5, b),
            endormi=lisse(3.1, 3.9, b),
        )


# ---------------------------------------------------------------------------
#  SHADER D'ECRAN (anticrenelage FXAA + effets d'ivresse)
# ---------------------------------------------------------------------------
ECRAN = Shader(name='ecran', language=Shader.GLSL, vertex='''
#version 140
in vec4 p3d_Vertex;
uniform mat4 p3d_ViewMatrixInverse;
in vec2 p3d_MultiTexCoord0;
out vec2 uv;
void main() {
    gl_Position = p3d_ViewMatrixInverse * p3d_Vertex;
    uv = p3d_MultiTexCoord0;
}
''', fragment='''
#version 140
uniform sampler2D tex;
uniform vec2 texel;
uniform float t;
uniform float fxaa_on;
uniform float double_v;
uniform float vague;
uniform float flou;
uniform float vign;
uniform float sat;
uniform float teinte;
uniform float flash;
uniform vec3 flash_col;
uniform float noir;
uniform float psy;
uniform float chat;
uniform float weed;
uniform float pulse;
uniform float blanc;
uniform float tourne;
uniform float strobe;
uniform vec2 strobe_v;
uniform float nystag;
uniform float eblouit;
uniform float contraste;
uniform float tunnel;
uniform float glisse;
uniform float trainee;
uniform float chaleur;
uniform float trouble;
uniform sampler2D dtex;
uniform vec2 nf;
uniform float encre;
uniform float grain;
uniform float echelle;
in vec2 uv;
out vec4 color;
const vec3 LUMA = vec3(0.299, 0.587, 0.114);

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

float lind(vec2 q) {
    float z = texture(dtex, q).r * 2.0 - 1.0;
    return 2.0 * nf.x * nf.y / (nf.y + nf.x - z * (nf.y - nf.x));
}

// encrage facon BD : contours (profondeur) + plis + changements de couleur, trait qui tremble un peu
vec3 encrer(vec2 p, vec3 col) {
    if (encre < 0.01) return col;
    float fr = floor(t * 8.0);
    vec2 cell = floor(p / (texel * 28.0));
    vec2 jit = (vec2(hash12(cell + fr), hash12(cell.yx + fr * 1.7)) - 0.5) * texel * 1.3 * echelle;
    vec2 q = p + jit;
    vec2 o = texel * max(1.0, 1.3 * echelle);
    float dc = lind(q);
    float dl = lind(q - vec2(o.x, 0.0));
    float dr = lind(q + vec2(o.x, 0.0));
    float du = lind(q + vec2(0.0, o.y));
    float dd = lind(q - vec2(0.0, o.y));
    float dmax = max(max(dl, dr), max(du, dd));
    float sil = smoothstep(0.03, 0.08, (dmax - dc) / dc);
    float wc = 1.0 / dc;
    float lap = abs(1.0 / dl + 1.0 / dr + 1.0 / du + 1.0 / dd - 4.0 * wc) / wc;
    float pli = smoothstep(0.012, 0.04, lap);
    vec3 cl = texture(tex, q - vec2(o.x, 0.0)).rgb;
    vec3 cr = texture(tex, q + vec2(o.x, 0.0)).rgb;
    vec3 cu = texture(tex, q + vec2(0.0, o.y)).rgb;
    vec3 cd = texture(tex, q - vec2(0.0, o.y)).rgb;
    float ce = length(cl - cr) + length(cu - cd);
    float cou = smoothstep(0.20, 0.40, ce) * (1.0 - smoothstep(22.0, 45.0, dc));
    float e = max(sil, max(pli * 0.8, cou * 0.5));
    e *= 1.0 - smoothstep(50.0, 125.0, dc) * 0.85;
    return mix(col, vec3(0.07, 0.055, 0.05), clamp(e, 0.0, 1.0) * encre);
}

vec3 fxaa(vec2 p) {
    vec3 m = texture(tex, p).rgb;
    if (fxaa_on < 0.5) return m;
    vec3 nw = texture(tex, p + vec2(-1.0, -1.0) * texel).rgb;
    vec3 ne = texture(tex, p + vec2(1.0, -1.0) * texel).rgb;
    vec3 sw = texture(tex, p + vec2(-1.0, 1.0) * texel).rgb;
    vec3 se = texture(tex, p + vec2(1.0, 1.0) * texel).rgb;
    float lm = dot(m, LUMA), lnw = dot(nw, LUMA), lne = dot(ne, LUMA), lsw = dot(sw, LUMA), lse = dot(se, LUMA);
    float lmin = min(lm, min(min(lnw, lne), min(lsw, lse)));
    float lmax = max(lm, max(max(lnw, lne), max(lsw, lse)));
    if (lmax - lmin < 0.04) return m;
    vec2 dir = vec2(-((lnw + lne) - (lsw + lse)), ((lnw + lsw) - (lne + lse)));
    float red = max((lnw + lne + lsw + lse) * 0.03125, 1.0 / 128.0);
    float rcp = 1.0 / (min(abs(dir.x), abs(dir.y)) + red);
    dir = clamp(dir * rcp, -8.0, 8.0) * texel;
    vec3 a = 0.5 * (texture(tex, p + dir * (1.0 / 3.0 - 0.5)).rgb + texture(tex, p + dir * (2.0 / 3.0 - 0.5)).rgb);
    vec3 b = a * 0.5 + 0.25 * (texture(tex, p + dir * -0.5).rgb + texture(tex, p + dir * 0.5).rgb);
    float lb = dot(b, LUMA);
    return (lb < lmin || lb > lmax) ? a : b;
}

vec3 hue(vec3 c, float a) {
    const vec3 k = vec3(0.57735);
    float ca = cos(a);
    return c * ca + cross(k, c) * sin(a) + k * dot(k, c) * (1.0 - ca);
}

void main() {
    vec2 c0 = uv - 0.5;
    vec2 p = uv;
    if (psy > 0.001) {
        // LSD : l'image ondule et respire
        p += vec2(sin(p.y * 9.0 + t * 1.7), cos(p.x * 7.0 + t * 1.3)) * 0.006 * psy;
        p = 0.5 + (p - 0.5) * (1.0 + 0.02 * psy * sin(t * 0.9));
    }
    if (tourne > 0.001) {
        // alcool + joint : le monde tourne lentement sur lui-même
        float a = tourne * (0.05 * sin(t * 0.37) + 0.03 * sin(t * 1.11) + 0.025);
        vec2 q = (p - 0.5) * vec2(1.7778, 1.0);
        q = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a));
        p = 0.5 + q / vec2(1.7778, 1.0) * (1.0 - 0.05 * tourne);
    }
    if (pulse > 0.001) {
        // mal de crâne : ça cogne au rythme du cœur
        float bt = pow(max(0.0, sin(t * 7.2)), 12.0) + 0.6 * pow(max(0.0, sin(t * 7.2 - 0.9)), 12.0);
        p = 0.5 + (p - 0.5) * (1.0 - 0.012 * pulse * bt);
    }
    if (nystag > 0.001) {
        // taz (et grosse dose de coke) : les yeux qui tremblent tout seuls, l'image vibre de côté
        p.x += sin(t * 47.0) * 0.0024 * nystag * (0.6 + 0.4 * sin(t * 3.1));
    }
    if (chaleur > 0.001) {
        // hyperthermie : l'air ondule comme au-dessus d'une route en été
        p += vec2(sin(p.y * 40.0 + t * 6.0), cos(p.x * 33.0 + t * 5.0)) * 0.0012 * chaleur;
    }
    if (trouble > 0.001) {
        // confusion : l'image glisse et se dédouble lentement
        p += vec2(sin(t * 0.9 + p.y * 3.0), cos(t * 0.7 + p.x * 2.0)) * 0.008 * trouble;
    }
    p += vec2(sin(p.y * 6.0 + t * 1.3) + 0.5 * sin(p.y * 13.0 - t * 2.1),
              cos(p.x * 5.0 + t * 1.1)) * vague * 0.0045;
    p = 0.5 + (p - 0.5) * (1.0 - 0.012 * vague * (0.5 + 0.5 * sin(t * 0.7)));
    vec3 col = fxaa(p);
    col = encrer(p, col);
    if (double_v > 0.001) {
        vec2 off = vec2(sin(t * 0.83), 0.35 * cos(t * 0.61)) * double_v * 0.016;
        vec3 g1 = texture(tex, p + off).rgb;
        vec3 g2 = texture(tex, p - off * 0.6).rgb;
        col = mix(col, (g1 + g2) * 0.5, 0.45 * clamp(double_v * 1.6, 0.0, 1.0));
    }
    if (flou > 0.001) {
        float r = flou * (0.004 + 0.006 * length(c0));
        vec3 b = vec3(0.0);
        b += texture(tex, p + vec2(r, 0.0)).rgb;
        b += texture(tex, p - vec2(r, 0.0)).rgb;
        b += texture(tex, p + vec2(0.0, r)).rgb;
        b += texture(tex, p - vec2(0.0, r)).rgb;
        b += texture(tex, p + vec2(r, r) * 0.7).rgb;
        b += texture(tex, p - vec2(r, r) * 0.7).rgb;
        b += texture(tex, p + vec2(r, -r) * 0.7).rgb;
        b += texture(tex, p - vec2(r, -r) * 0.7).rgb;
        col = mix(col, b / 8.0, clamp(flou, 0.0, 1.0) * 0.75);
    }
    if (weed > 0.001) {
        // beuh : couleurs plus chaudes et plus belles, un léger halo doux
        vec3 g = (texture(tex, p + vec2(texel.x * 3.0, 0.0)).rgb + texture(tex, p - vec2(texel.x * 3.0, 0.0)).rgb +
                  texture(tex, p + vec2(0.0, texel.y * 3.0)).rgb + texture(tex, p - vec2(0.0, texel.y * 3.0)).rgb) * 0.25;
        col = mix(col, max(col, g), 0.35 * weed);
        col *= mix(vec3(1.0), vec3(1.06, 1.02, 0.94), weed);
    }
    if (eblouit > 0.001) {
        // pupilles dilatées : la lumière éblouit, halo autour de tout ce qui est clair
        vec2 r6 = texel * 7.0 * echelle;
        vec3 b4 = (texture(tex, p + vec2(r6.x, 0.0)).rgb + texture(tex, p - vec2(r6.x, 0.0)).rgb +
                   texture(tex, p + vec2(0.0, r6.y)).rgb + texture(tex, p - vec2(0.0, r6.y)).rgb) * 0.25;
        col += b4 * smoothstep(0.5, 1.0, dot(b4, LUMA)) * 0.4 * eblouit;
    }
    if (contraste > 0.001) {
        // cannabis : un léger voile, moins de contraste
        col = mix(col, 0.42 + (col - 0.42) * 0.78, contraste);
    }
    if (glisse > 0.001) {
        // LSD : les couleurs glissent doucement d'une teinte à l'autre (rotation de teinte en YIQ)
        float a = glisse * (1.4 * sin(t * 0.45) + 1.2 * p.y + 0.9 * p.x);
        mat3 toY = mat3(0.299, 0.596, 0.211, 0.587, -0.274, -0.523, 0.114, -0.322, 0.312);
        mat3 toR = mat3(1.0, 1.0, 1.0, 0.956, -0.272, -1.106, 0.621, -0.647, 1.703);
        vec3 yiq = toY * col;
        float ca = cos(a), sa = sin(a);
        yiq = vec3(yiq.x, ca * yiq.y - sa * yiq.z, sa * yiq.y + ca * yiq.z);
        col = mix(col, toR * yiq, clamp(glisse * 1.4, 0.0, 1.0));
    }
    float l = dot(col, LUMA);
    col = mix(vec3(l), col, 1.0 + sat + 0.35 * weed - 0.5 * blanc);
    col *= mix(vec3(1.0), vec3(1.07, 0.97, 0.92), teinte);
    float v = smoothstep(0.32, 0.9, length(c0 * vec2(1.25, 1.0)));
    col *= 1.0 - v * vign;
    if (tunnel > 0.001) {
        // alcool fort : vision en tunnel, on ne voit plus bien sur les côtés
        float tv = smoothstep(0.16, 0.78, length(c0 * vec2(1.3, 1.0)));
        col *= 1.0 - tv * tunnel * 0.5;
    }
    if (pulse > 0.001) {
        float bt2 = pow(max(0.0, sin(t * 7.2)), 12.0);
        col *= 1.0 - v * pulse * (0.25 + 0.35 * bt2);
        col = mix(col, col * vec3(1.08, 0.92, 0.92), v * pulse * 0.6);
    }
    if (blanc > 0.001) {
        // crise blanche : tout devient pâle et froid, comme si on allait tomber dans les pommes
        vec3 pale = vec3(0.86, 0.9, 0.95) * (0.55 + 0.6 * dot(col, LUMA)) + 0.08;
        col = mix(col, pale, clamp(blanc, 0.0, 1.0) * (0.55 + 0.1 * sin(t * 1.7)));
    }
    col = mix(col, flash_col, clamp(flash, 0.0, 1.0));
    if (psy > 0.001) {
        // couleurs completement folles
        vec3 h = hue(col, t * 1.4 + length(c0) * 6.0 * psy);
        h = mix(vec3(dot(h, LUMA)), h, 1.0 + 0.9 * psy);
        col = mix(col, h, clamp(psy, 0.0, 1.0));
        col += 0.06 * psy * vec3(sin(t * 2.0 + uv.x * 10.0), sin(t * 2.3 + uv.y * 12.0), sin(t * 1.7)) ;
    }
    if (nystag > 0.001) {
        vec3 jit = texture(tex, p + vec2(0.0032 * nystag * sin(t * 47.0 + 1.6), 0.0)).rgb;
        col = mix(col, jit, 0.3 * clamp(nystag, 0.0, 1.0));
    }
    if (strobe > 0.001 || trainee > 0.001) {
        // taz : traînées stroboscopiques. Des copies NETTES de l'image, décalées dans le sens du mouvement, qui
        // clignotent (comme sous un stroboscope). Même immobile, un léger tremblé.
        // LSD : les mêmes traînées, mais douces et continues (« tracers »).
        float flick = mix(1.0, 0.55 + 0.45 * step(0.5, fract(t * 7.5)), strobe / (strobe + trainee + 0.0001));
        float sk = max(strobe, trainee);
        vec2 v = strobe_v + vec2(0.0016 * sin(t * 1.3), 0.0011 * cos(t * 1.7));
        vec3 acc = vec3(0.0);
        float ws = 0.0;
        for (int i = 1; i <= 4; i++) {
            float w = (5.0 - float(i)) / 4.0;
            acc += texture(tex, p - v * float(i) * 2.4).rgb * w;
            ws += w;
        }
        col = mix(col, max(col, acc / ws), clamp(sk, 0.0, 1.0) * 0.38 * flick);
        col *= 1.0 + 0.03 * strobe * flick;
    }
    if (chaleur > 0.001) {
        float bord = smoothstep(0.25, 0.75, length(c0));
        col = mix(col, col * vec3(1.14, 0.88, 0.8), chaleur * (0.25 + 0.6 * bord));
    }
    if (trouble > 0.001) {
        vec3 g3 = texture(tex, p + vec2(0.012, 0.004) * trouble).rgb;
        col = mix(col, (col + g3) * 0.5, 0.5 * trouble);
    }
    if (chat > 0.001) {
        // yeux de chat : on voit mieux dans le noir
        col = mix(col, pow(col, vec3(0.75)) * vec3(1.02, 1.06, 0.92), clamp(chat, 0.0, 1.0) * 0.8);
    }
    // grain de papier (fixe, tres leger)
    col *= 1.0 + (hash12(floor(uv / texel / max(1.0, 1.5 * echelle))) - 0.5) * grain;
    col *= 1.0 - clamp(noir, 0.0, 1.0);
    color = vec4(col, 1.0);
}
''')
