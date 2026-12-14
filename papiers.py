# -*- coding: utf-8 -*-
"""
PAPIERS : ta carte d'identité (et les fausses), le prénom choisi au début, perdre sa carte en tombant.

- Au début du jeu on choisit son prénom : Oxollis, Tonio ou Furituus. Il est écrit sur ta carte.
- Tu as ta vraie carte sur toi. Si tu tombes en étant bourré ou défoncé, elle peut glisser de ta poche
  (jamais quand tu es sobre ; au maximum 30 % de risque, plus tu es fait plus c'est probable).
  Elle reste par terre un moment : si tu la vois, tu peux la ramasser. Sinon quelqu'un la prend.
- Le videur demande la carte. Sans carte : pas d'entrée. Les fausses (commandées sur Téléscam) :
    · « Débrouille » (1 à 5 €) : imprimée sur une feuille A4, et c'est pas toi sur la photo -> passe 5 % du temps ;
    · « Classique » (20 €) : une vraie carte, mais déchirée sur les bords, et tu es né le 43 mars 2006 -> 50 % ;
    · « Premium » (50 €) : impossible à distinguer de la vraie (toi, né le 25 mars 2006, ton prénom) -> 100 %.
  Une fausse repérée est confisquée.
- Touche Papiers (I par défaut) : regarder ce que tu as dans ton portefeuille.
- Tes CLÉS de chez toi : comme la carte, elles peuvent tomber de ta poche quand tu tombes. Sans clés, impossible
  de rentrer chez toi... et plus rien pour taper la cocaïne.
"""
import math
import random

from ursina import Entity, Text, Texture, Vec3, camera, color, destroy

G = None
rng = random.Random(1907)

PRENOMS = ('Oxollis', 'Tonio', 'Furituus')
NOM = 'LAVILLE'
PROFIL = dict(prenom=None)
TYPES = {
    'vraie': dict(nom="Ta carte d'identité", court='Ta vraie carte', passe=1.0, prix=0),
    'a4': dict(nom='Fausse carte « Débrouille » (feuille A4)', court='La carte imprimée sur A4', passe=.05, prix=5),
    'dechiree': dict(nom='Fausse carte « Classique » (née le 43 mars)', court='La carte du 43 mars', passe=.5, prix=20),
    'parfaite': dict(nom='Fausse carte « Premium »', court='La carte premium', passe=1.0, prix=50),
}
ORDRE = ('vraie', 'parfaite', 'dechiree', 'a4')
PORTEFEUILLE = ['vraie']
AU_SOL = []                     # cartes tombées : dict(type, e, t)
_TEX = {}
ETAT = dict(vu=None, perdues=0, controle_ok=False, cles=True)


def init(g):
    global G
    G = g


def prenom():
    return PROFIL['prenom'] or 'Tonio'


def choisir_prenom(p):
    if p in PRENOMS:
        PROFIL['prenom'] = p
        for k in list(_TEX):
            del _TEX[k]                 # les cartes se redessinent avec le bon prénom


def a_carte(t=None):
    return (t in PORTEFEUILLE) if t else bool(PORTEFEUILLE)


def ajouter(t):
    if t not in PORTEFEUILLE:
        PORTEFEUILLE.append(t)
        PORTEFEUILLE.sort(key=ORDRE.index)


def retirer(t):
    if t in PORTEFEUILLE:
        PORTEFEUILLE.remove(t)


# ---------------------------------------------------------------------------------------------- dessin des cartes
def _police(taille, gras=False):
    import os
    from PIL import ImageFont
    ici = os.path.dirname(os.path.abspath(__file__))
    for nom in (('Fredoka.ttf' if gras else 'Baloo2.ttf'), 'Baloo2.ttf'):
        try:
            return ImageFont.truetype(os.path.join(ici, 'polices', nom), taille)
        except Exception:
            continue
    return ImageFont.load_default()


def _visage(dr, box, peau, cheveux, vieux=False):
    """une photo d'identité dessinée : fond gris-bleu, tête de face."""
    x0, y0, x1, y1 = box
    dr.rectangle(box, fill=(196, 206, 214))
    w, h = x1 - x0, y1 - y0
    cx = (x0 + x1) / 2
    dr.rectangle((x0 + w * .12, y0 + h * .78, x1 - w * .12, y1), fill=(60, 64, 84) if not vieux else (92, 70, 52))  # épaules
    dr.rectangle((cx - w * .09, y0 + h * .62, cx + w * .09, y0 + h * .82), fill=peau)                            # cou
    dr.ellipse((cx - w * .29, y0 + h * .16, cx + w * .29, y0 + h * .7), fill=peau)                               # tête
    dr.ellipse((cx - w * .34, y0 + h * .38, cx - w * .24, y0 + h * .52), fill=peau)                              # oreilles
    dr.ellipse((cx + w * .24, y0 + h * .38, cx + w * .34, y0 + h * .52), fill=peau)
    if vieux:
        dr.chord((cx - w * .3, y0 + h * .1, cx + w * .3, y0 + h * .4), 180, 360, fill=(170, 170, 176))
        dr.ellipse((cx - w * .16, y0 + h * .53, cx + w * .16, y0 + h * .6), fill=(120, 120, 126))               # moustache
    else:
        dr.chord((cx - w * .31, y0 + h * .08, cx + w * .31, y0 + h * .44), 180, 360, fill=cheveux)
        dr.rectangle((cx - w * .3, y0 + h * .24, cx - w * .2, y0 + h * .36), fill=cheveux)
        dr.rectangle((cx + w * .2, y0 + h * .24, cx + w * .3, y0 + h * .36), fill=cheveux)
    for sx in (-1, 1):                                                                                          # yeux
        ex = cx + sx * w * .11
        dr.ellipse((ex - w * .045, y0 + h * .4, ex + w * .045, y0 + h * .45), fill=(250, 250, 250))
        dr.ellipse((ex - w * .022, y0 + h * .405, ex + w * .022, y0 + h * .445), fill=(40, 36, 30))
        dr.line((ex - w * .06, y0 + h * .365, ex + w * .05, y0 + h * .36), fill=(60, 44, 30), width=3)          # sourcils
    dr.line((cx, y0 + h * .44, cx - w * .02, y0 + h * .53), fill=(150, 100, 80), width=2)                       # nez
    dr.line((cx - w * .07, y0 + h * .6 if not vieux else y0 + h * .63, cx + w * .07,
             y0 + h * .6 if not vieux else y0 + h * .63), fill=(130, 60, 60), width=3)                          # bouche


def _rgb(hexa):
    h = hexa.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def image_carte(t):
    """l'image (PIL) d'une carte : 'vraie', 'parfaite', 'dechiree' ou 'a4'."""
    from PIL import Image, ImageDraw
    W, H = 640, 404
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((0, 0, W - 1, H - 1), 26, fill=(232, 236, 240, 255))
    for k in range(0, H, 6):                                   # guilloches
        dr.line([(x, k + 6 * math.sin(x / 34.0 + k)) for x in range(0, W, 8)], fill=(214, 222, 236), width=1)
    for k in range(9):
        r = 60 + k * 18
        dr.ellipse((W - 140 - r, H - 90 - r, W - 140 + r, H - 90 + r), outline=(236, 214, 226), width=2)
    dr.rectangle((0, 0, W, 64), fill=(44, 74, 140, 255))
    dr.rectangle((0, 58, W, 64), fill=(230, 60, 70, 255))
    f1, f2, f3, f4 = _police(20), _police(28, True), _police(19), _police(24, True)
    dr.text((22, 6), 'RÉPUBLIQUE FRANÇAISE', font=f1, fill=(255, 255, 255))
    dr.text((22, 26), "CARTE NATIONALE D'IDENTITÉ", font=f2, fill=(255, 255, 255))
    try:
        L = G.joueur.L
        peau, cheveux = _rgb(L['peau']), _rgb(L['cheveux'])
    except Exception:
        peau, cheveux = (224, 180, 150), (60, 40, 30)
    _visage(dr, (26, 82, 206, 312), peau if t != 'a4' else (210, 170, 140), cheveux, vieux=(t == 'a4'))
    dr.rectangle((26, 82, 206, 312), outline=(120, 130, 150), width=2)
    ne = '43.03.2006' if t == 'dechiree' else '25.03.2006'
    champs = (('Nom', NOM), ('Prénom(s)', prenom()), ('Sexe', 'M'), ('Né(e) le', ne), ('à', 'PARIS'))
    y = 84
    for lab, val in champs:
        dr.text((232, y), lab, font=f3, fill=(90, 100, 124))
        dr.text((232, y + 18), val, font=f4, fill=(24, 26, 34))
        y += 46
    dr.text((440, 270), 'Signature', font=f3, fill=(90, 100, 124))
    pts = [(450 + i * 9, 312 + 10 * math.sin(i * 1.3)) for i in range(16)]
    dr.line(pts, fill=(40, 40, 120), width=3)
    mrz = ('IDFRA' + NOM + '<' * 12)[:30] + '\n' + (prenom().upper() + '<<' + ne.replace('.', '') + 'M<<<<<<<<')[:30]
    dr.text((24, 330), mrz, font=_police(22), fill=(40, 40, 50), spacing=2)
    if t == 'dechiree':
        # bords déchirés + un pli
        masque = Image.new('L', (W, H), 0)
        md = ImageDraw.Draw(masque)
        r_ = random.Random(43)
        g = [(r_.randint(4, 26), y_) for y_ in range(0, H + 1, 14)]
        d_ = [(W - r_.randint(4, 30), y_) for y_ in range(H, -1, -14)]
        md.polygon(g + d_, fill=255)
        md.polygon([(W - 120, 0), (W, 0), (W, 70)], fill=0)
        im.putalpha(Image.composite(im.getchannel('A'), Image.new('L', (W, H), 0), masque))
        dr = ImageDraw.Draw(im)
        dr.line([(300, 0), (320, 140), (310, H)], fill=(190, 190, 196), width=3)
    if t == 'a4':
        # imprimée sur une feuille A4 : pixelisée, bandes d'imprimante, découpée nulle part
        petit = im.resize((W // 4, H // 4)).resize((W, H), Image.NEAREST)
        page = Image.new('RGBA', (1240, 1754), (250, 250, 247, 255))
        pd = ImageDraw.Draw(page)
        page.paste(petit.rotate(3, expand=True), (150, 260), petit.rotate(3, expand=True))
        for yy in range(240, 760, 23):
            pd.line((140, yy, 900, yy + 4), fill=(225, 225, 232), width=3)
        pd.line((0, 877, 1240, 877), fill=(214, 214, 214), width=4)           # plis de la feuille
        pd.line((620, 0, 620, 1754), fill=(220, 220, 220), width=4)
        pd.text((160, 820), 'Imprimé avec amour - copie certifiée conforme (presque)', font=_police(30), fill=(140, 140, 150))
        pd.text((160, 1660), 'Page 1/1', font=_police(26), fill=(150, 150, 150))
        return page
    return im


def texture(t):
    tx = _TEX.get(t)
    if tx is None:
        tx = _TEX[t] = Texture(image_carte(t))
    return tx


def modele(t, parent=None):
    """la carte en 3D (un rectangle texturé à la taille réelle ; la fausse A4 est une feuille pliée en quatre)."""
    if t == 'a4':
        e = Entity(parent=parent, model='quad', texture=texture(t), scale=(.105, .148), double_sided=True)
    else:
        e = Entity(parent=parent, model='quad', texture=texture(t), scale=(.0856, .054), double_sided=True)
    return e


# ---------------------------------------------------------------------------------------------- perdre sa carte
def risque_perte():
    """chance de perdre une carte en tombant : 0 sobre, jusqu'à 30 % (alcool et drogues)."""
    try:
        bac = G.soiree.IV.bac
        S = G.substances
        drogue = max(S.k_joint(), S.k_coke(), S.k_taz(), S.k_lsd(), S.k_pop())
    except Exception:
        bac, drogue = 0.0, 0.0
    alcool = max(0.0, min(1.0, (bac - .35) / 1.8))
    k = max(alcool, drogue * .9, min(1.0, alcool + drogue * .6))
    if bac < .35 and drogue < .12:
        return 0.0
    return round(min(.30, .30 * k), 3)


def a_chute(j):
    """appelé quand le joueur tombe : une carte et / ou les clés peuvent glisser de la poche."""
    if G.TEST_MODE and not ETAT.get('test_chute'):
        return None
    p = risque_perte()
    if p <= 0:
        return None
    perdu = None
    if PORTEFEUILLE and rng.random() < p:
        t = rng.choice(PORTEFEUILLE)
        retirer(t)
        ETAT['perdues'] += 1
        e = modele(t)
        if t == 'a4':
            e.scale = (.05, .07)                # la feuille pliée en quatre
        _au_sol(j, t, e)
        perdu = t
    if ETAT['cles'] and rng.random() < p:
        ETAT['cles'] = False
        _au_sol(j, 'cles', modele_cles())
        perdu = perdu or 'cles'
    return perdu


def _au_sol(j, t, e):
    a = rng.uniform(0, 6.283)
    x, z = j.x + math.sin(a) * rng.uniform(.4, .9), j.z + math.cos(a) * rng.uniform(.4, .9)
    e.position = Vec3(x, .012, z)
    if t != 'cles':
        e.rotation = Vec3(90, rng.uniform(0, 360), 0)
    else:
        e.rotation = Vec3(0, rng.uniform(0, 360), 0)
    AU_SOL.append(dict(type=t, e=e, t=90.0))
    G.son.jouer('pieces', (x, .2, z), .25, rate=1.6 if t != 'cles' else 1.1)


def modele_cles():
    """ton trousseau : l'anneau, deux clés et un porte-clés."""
    import formes as F
    mb = F.MB()
    mb.torus((0, .004, 0), .016, .0022, '#c9c6dc', seg=16, sides=5)
    for k, (a, col) in enumerate(((.4, '#d6c27a'), (-.5, '#c9c6dc'))):
        cx, cz = math.cos(a) * .045, math.sin(a) * .045
        mb.cyl((math.cos(a) * .022, .003, math.sin(a) * .022), .009, .004, col, seg=10)
        mb.rbox((cx, .003, cz), (.05, .004, .011), .002, col, M=F.rot_y(-math.degrees(a)))
        for t in range(3):
            mb.box((cx + math.cos(a) * (.008 * t - .004) + math.sin(a) * .007, .003,
                    cz + math.sin(a) * (.008 * t - .004) - math.cos(a) * .007), (.004, .004, .005), col)
    mb.rbox((-.03, .004, .0), (.024, .008, .016), .004, '#ff5f3a')            # le porte-clés
    e = Entity(shader=G.RD.MONDE)
    mb.node('cles').reparent_to(e)
    return e


def a_une_cle():
    """ses clés, ou une clé prêtée par quelqu'un (V15 : « demander une clé pour se remplir les narines »)."""
    return ETAT['cles'] or bool(G.substances.S.get('cle_pretee'))


def rendre_cle_pretee():
    q = G.substances.S.get('cle_pretee')
    if not q:
        return
    G.substances.S['cle_pretee'] = None
    p = q if not isinstance(q, str) else None
    if p is not None and p.etat == 'ok':
        p.dire(rng.choice(["Ma clé. Merci. Et t'essuies pas, hein, je la reprends comme ça.", "Rends-moi ma clé. MERCI.",
                           "Garde-la pas, c'est celle de chez ma mère."]), 2.4)
    G.UI.notif('Tu rends la clé prêtée.', color.hex('#c8bfae'), 2.2)


def pas_de_cles(but='rentrer'):
    j = G.joueur
    if but == 'rentrer':
        j.dire(rng.choice(["Mes clés ?! Où sont mes clés ?!", "*fouille toutes ses poches* ... Non. Non non non.",
                           "Je les ai perdues... je dors où, moi ?"]), 2.4, geste=('fouille', 1.6))
        G.UI.notif("Tu n'as plus tes clés : impossible de rentrer chez toi. Elles sont peut-être tombées quelque part...",
                   color.hex('#ff9a9a'), 4)
    else:
        j.dire(rng.choice(["Il me faut une clé pour taper ça... j'ai perdu mes clés.", "Avec quoi je tape, moi ? Mes clés..."]), 2.2,
               geste=('fouille', 1.4))


def ramasser(c):
    if c in AU_SOL:
        AU_SOL.remove(c)
        destroy(c['e'])
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'ramasse', 0.0, 1.0      # V29 : on se baisse
        if c['type'] == 'cles':
            ETAT['cles'] = True
            G.joueur.dire(rng.choice(["MES CLÉS ! Merci le trottoir.", "Ouf, mes clés...", "*ramasse son trousseau*"]), 1.8)
            G.UI.notif('Tes clés : ramassées', color.hex('#7dffb0'), 2.5)
            return
        ajouter(c['type'])
        G.joueur.dire(rng.choice(["Ma carte ! Elle était par terre...", "Ouf, mes papiers.", "*ramasse sa carte*"]), 1.8)
        G.UI.notif('%s : ramassée' % TYPES[c['type']]['court'], color.hex('#7dffb0'), 2.5)


def interactions(j):
    out = []
    for c in AU_SOL:
        d = math.hypot(c['e'].x - j.x, c['e'].z - j.z)
        if d < 1.3:
            nom = {'a4': 'une feuille pliée', 'cles': 'des clés'}.get(c['type'], 'une carte')
            out.append((d * .8, 'Ramasser : ' + nom, lambda c=c: ramasser(c)))
    return out


def maj(dt):
    for c in list(AU_SOL):
        c['t'] -= dt
        if c['t'] <= 0:                       # quelqu'un l'a ramassée
            AU_SOL.remove(c)
            destroy(c['e'])


# ---------------------------------------------------------------------------------------------- le videur
def controle(suite, refus):
    """le videur demande la carte : on choisit laquelle montrer."""
    D = G.dialogues
    b = G.bouncer
    ch = []
    for t in PORTEFEUILLE:
        ch.append(('Montrer : ' + TYPES[t]['court'].lower(), lambda t=t: montrer(t, suite, refus)))
    if not PORTEFEUILLE:
        ch.append(("« Je l'ai perdue... »", lambda: sans_carte(refus)))
    else:
        ch.append(("« Je l'ai oubliée... »", lambda: sans_carte(refus)))
    D.ouvrir(b, rng.choice(["Ta carte d'identité.", "Carte d'identité, s'il te plaît.", "Papiers ?"]), ch,
             titre='Momo  ·  Videur')


def sans_carte(refus):
    D = G.dialogues
    if PORTEFEUILLE:
        txt = "Pas de carte, pas d'entrée. Même si t'as une tête de majeur."
    else:
        txt = rng.choice(["Pas de carte, pas d'entrée. C'est la loi, mon grand.",
                          "Perdue ? Bah retrouve-la. Sans papiers, tu rentres pas."])
    D.ETAT['videur']['humeur'] -= 1
    D.ouvrir(G.bouncer, txt, [('« ... »', refus)], titre='Momo  ·  Videur', col='#ff6b6b')


def montrer(t, suite, refus):
    D = G.dialogues
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'montre', 0.0, 2.0
    _carte_en_main(t)
    G.UI.montrer_carte(texture(t), t == 'a4')
    ok = rng.random() < TYPES[t]['passe']
    p = prenom()
    if t in ('vraie', 'parfaite'):
        txt = "*regarde la carte, puis toi* ... %s. Né le 25 mars 2006. Ok, c'est bon." % p
    elif t == 'dechiree':
        txt = ("*plisse les yeux* Né le... 43 mars ? ... *soupire* Il fait noir, j'ai la flemme. Passe."
               if ok else "Le 43 MARS ? T'es né sur quelle planète ? Et elle est toute déchirée. C'est une fausse. Je la garde.")
    else:
        txt = ("*déplie la feuille A4* ... C'est imprimé. Et c'est pas toi sur la photo. ... J'ai pas mes lunettes. Allez, entre."
               if ok else "C'est une FEUILLE A4. Et c'est un vieux moustachu sur la photo. Tu me prends pour qui ? Je garde ça.")
    if ok:
        ETAT['controle_ok'] = True
        if t != 'vraie':
            G.combat.madness(120 if t == 'a4' else 60, 'Passer avec une fausse carte')
        D.ouvrir(G.bouncer, txt, [('« Merci ! »', suite)], titre='Momo  ·  Videur', col='#7dffb0')
    else:
        retirer(t)
        D.ETAT['videur']['humeur'] -= 2
        G.combat.madness(40, 'Fausse carte confisquée')
        D.ouvrir(G.bouncer, txt, [('« Mais... »', refus)], titre='Momo  ·  Videur', col='#ff6b6b')


def _carte_en_main(t):
    """la carte dans la main droite du perso (vue de dehors), quelques secondes."""
    try:
        rig = G.joueur.rig
        e = modele(t)
        e.parent = rig.main_d
        e.position = Vec3(0, -.05, .06)
        e.rotation = Vec3(0, 180, 90)
        if t == 'a4':
            e.scale = (.06, .085)
        destroy(e, delay=2.2)
    except Exception:
        pass


# ---------------------------------------------------------------------------------------------- le portefeuille
def ouvrir_portefeuille():
    """la touche Papiers : on regarde ses cartes (Échap ou la touche pour fermer)."""
    cartes = [(TYPES[t]['nom'], texture(t), t == 'a4') for t in PORTEFEUILLE]
    if ETAT['cles']:
        cartes.append(('Tes clés de chez toi', texture_cles(), 'cles'))
    G.UI.portefeuille(cartes, "Tes poches" + ('' if cartes else " (vides)"),
                      '' if ETAT['cles'] else "Tu n'as plus tes clés : impossible de rentrer chez toi.")


def texture_cles():
    tx = _TEX.get('cles')
    if tx is None:
        from PIL import Image, ImageDraw
        im = Image.new('RGBA', (400, 400), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        dr.ellipse((150, 40, 250, 140), outline=(200, 198, 220), width=14)
        for k, (ang, col) in enumerate(((-25, (214, 194, 122)), (25, (200, 198, 220)))):
            key = Image.new('RGBA', (400, 400), (0, 0, 0, 0))
            kd = ImageDraw.Draw(key)
            kd.ellipse((165, 110, 235, 180), fill=col)
            kd.ellipse((188, 133, 212, 157), fill=(0, 0, 0, 0))
            kd.rectangle((190, 175, 210, 350), fill=col)
            for t in range(3):
                kd.rectangle((210, 270 + t * 25, 232, 285 + t * 25), fill=col)
            im.alpha_composite(key.rotate(ang, center=(200, 90)))
        dr.rounded_rectangle((60, 60, 150, 120), 14, fill=(255, 95, 58))
        tx = _TEX['cles'] = Texture(im)
    return tx
