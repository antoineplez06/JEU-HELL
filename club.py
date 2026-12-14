# -*- coding: utf-8 -*-
"""
CLUB - la vie dans Le Velours : le bar (commander, offrir un verre à quelqu'un), le carré VIP
(commander des bouteilles géantes avec parade d'étincelles), les bouteilles de VIP à voler (3 L, 6 L :
lourdes, lentes, repérables... à ramener en trophée dans l'appart), se faire virer (vol de verre
remarqué, vomir sur la scène ou sur le DJ), et les gens qui viennent t'accoster selon ta dégaine
et ton état.
Et les ÉVÉNEMENTS de boîte (toutes les 1 à 2 minutes) : coupure de courant, anniversaire, tube des mariages,
happy hour, demande en mariage sur la piste, baston de chemises, machine à fumée folle, dédicace du DJ,
slow, chenille d'enterrement de vie de garçon. Chacun propose ses choix quand on est à côté.
"""
import math
import random
from ursina import color, Vec3

G = None
rng = random.Random(5)
BAR = (-16.7, 11.9)                               # devant le comptoir (V14 : bar le long du mur sud, côté est)
VIP_ZONES = [(-31.6, -21.2, 8.4, 16.5)]            # le carré VIP en hauteur (sud-ouest)
DJ = (-29.8, 22.0)
VESTIAIRE = (-14.6, 31.9)                          # devant le comptoir du vestiaire
PLACES_BOUTEILLES = {'mathu': (-28.5, 11.6), 'jero': (-24.6, 11.2)}
ETAT = dict(accoste_t=40.0, vol_t=0.0, vu=0.0, bouteilles=[], parade=0.0, ev=None, ev_t=35.0, noir=0.0,
            fumee=0.0, ev_vus=[], vestiaire=[], fumoir_t=0.0, fume_av=0)

COCKTAILS = [
    ('shot', "Shot de vodka « Kalachnikov »", 4.0, 10.0, 40.0, "Ça brûle jusqu'à l'âme."),
    ('mojito', "Mojito triste (plus de menthe que de rhum)", 9.0, 12.0, 14.0, "Il y a une feuille entière coincée dans la paille."),
    ('sex_pakpak', "Sex on the Pakpak", 10.0, 14.0, 15.0, "Rose fluo. Goût bonbon. Regret garanti."),
    ('jager', "Jägerbomb du désespoir", 7.0, 12.0, 20.0, "Pour les gens qui ont des partiels demain."),
    ('eau', "Un verre d'eau (gratuit, le barman te juge)", 0.0, 0.0, 0.0, "Le barman soupire très fort."),
]
OFFRIR = {
    'cadre': "Un verre ? C'est mignon. D'habitude c'est moi qui paie, mais bon, c'est la crise.",
    'influenceur': "Oh merci ! Attends, je le prends en photo d'abord. Voilà. 3 likes. Merci pour les likes.",
    'hipster': "Un cocktail industriel... C'est tellement ironique. J'adore. Merci.",
    'etudiant': "QUOI ?! Un verre GRATUIT ?! Je t'aime. Je vais l'économiser jusqu'à Noël.",
    'teufeur': "Ah ouais t'es un vrai ! Le prochain c'est moi ! Enfin, si je retrouve mon portefeuille.",
    'gothique': "Merci. Je vais le boire en pensant à la mort. Comme d'habitude. Mais avec toi.",
    'mamie': "Oh, un jeune homme qui m'offre un verre ! Comme en 1971 ! Tu as une moto ?",
    'sportif': "Un verre ? T'as pas de protéine ? Bon, je prends quand même. Merci bro.",
}
BOUTEILLES = [
    ('magnum', "Magnum de Moëtte (1,5 L)", 150.0, 1.5, 1.25),
    ('jero', "Jéroboam de Moëtte (3 L)", 400.0, 3.0, 1.55),
    ('mathu', "Mathusalem de Moëtte (6 L)", 900.0, 6.0, 2.0),
]


def init(g):
    global G
    G = g


def _dans(z, x, zz):
    x0, x1, z0, z1 = z
    return x0 <= x <= x1 and z0 <= zz <= z1


def au_vip(x, z):
    return any(_dans(v, x, z) for v in VIP_ZONES)


# ------------------------------------------------------------------ MARL (V15) : l'habitué du carré VIP
# Demandé par Enzo : raie au milieu, lunettes, pull gris col rond « Marl Island » (badge boussole), sa 6 L de
# Grey Gouse sur son guéridon. Interactions classiques + 2 à lui : « sa version des faits » et « boire dans sa 6 L »
# (il accepte seulement si on a écouté sa version ET qu'on est au moins au niveau 9 d'ivresse). Boire à sa
# bouteille : niveau 12 direct, et on découvre les stades 13 « Je me connais », 14 « À l'aide », 15 « Au bord du
# coma ». Au-delà : coma.
MARL_PLACE = (-26.9, 9.3, 0.0)          # sur la banquette sud du carré, face à la piste
MARL = dict(p=None, bouteille=None, phase='repos', phase_t=0.0, boire_t=9.0, debout_t=0.0, leve_t=260.0,
            parle_t=20.0, gorgees=0, version=False, a_bu=False)
NIVEAU_MARL = 9                          # niveau d'ivresse (1 = Frais comme un gardon) pour qu'il te fasse boire
MARL_AMBIANCE = ["*gloup gloup gloup*", "Ahhh. Elle est fraîche, ma grosse.", "Six litres. C'est un mode de vie.",
                 "Je bouge pas, moi. C'est la fête qui vient à moi.", "Santé, la piste !",
                 "*essuie ses lunettes avec son pull*", "On m'a jamais vu sur la piste. C'est ma force.",
                 "Si on te parle de moi... demande ma version des faits."]


def _m_grey_gouse():
    """une bouteille de 6 L façon Grey Goose : verre dépoli, bandeau bleu, oies qui volent, bouchon argent.
    Repère : le fond en 0, 0,72 m de haut."""
    import formes as F
    mb = F.MB()
    verre, verre2 = '#d9e1ea', '#c6d0dc'
    mb.cyl((0, 0, 0), .088, .46, verre, seg=18)                                   # le corps
    mb.cyl((0, .0, 0), .089, .012, verre2, seg=18)                                # le fond
    mb.ell((0, .46, 0), (.088, .07, .088), verre, seg=18, rings=8)                # l'épaule
    mb.cyl((0, .5, 0), .032, .14, verre, seg=12)                                  # le goulot
    mb.cyl((0, .62, 0), .036, .1, '#b9bdc9', seg=12)                              # la capsule argent
    mb.cyl((0, .715, 0), .037, .006, '#e8ebf2', seg=12)
    mb.cyl((0, .14, 0), .0895, .085, '#2c4a86', seg=18)                           # le bandeau bleu
    mb.cyl((0, .222, 0), .0897, .008, '#e0e4ee', seg=18)                          # le filet argent
    for k in range(3):                                                            # les oies (silhouettes)
        a = math.radians(-25 + k * 22)
        y = .31 + k * .035
        x, z = math.sin(a) * .0905, math.cos(a) * .0905
        mb.ell((x, y, z), (.016, .0035, .003), '#5a6a80', seg=6, rings=3, M=F.rot_y(math.degrees(a)))
        mb.ell((x, y + .003, z), (.004, .007, .003), '#5a6a80', seg=5, rings=3, M=F.rot_y(math.degrees(a)))
    return mb


def creer_marl(Perso, shader):
    """appelé avec les autres PNJ de la boîte."""
    import gens
    from ursina import Entity
    ind = gens.generer(random.Random(606), 'teufeur', prenom='Marl', sexe='M', morpho='normal',
                       look=dict(tenue='pull', haut='#8e8f93', second='#7a7b80', manches='longues',
                                 coiffure='raie_milieu', cheveux='#3a2a20', bas='#2a2a33', chaussures='#f2f0f5'))
    L = ind['L']
    L['acc'] = (set(L['acc']) - {'lunettes_soleil', 'casque', 'bandana', 'chapeau', 'casque_velo', 'barbe', 'echarpe',
                                 'sac_dos', 'sac', 'tote', 'banane', 'piercing', 'bonnet', 'casque_audio'}) | {'lunettes'}
    L['patch'] = 'marl_island'                     # le pull gris « Marl Island », badge boussole sur la manche gauche
    L['ecusson'] = False
    L['logo'] = False
    ind['vip'] = True                              # il voit tout ce qui se passe au carré (vol de bouteille)
    ind['boisson'] = 'vodka'
    ind['fume'] = False
    x, z, yaw = MARL_PLACE
    p = Perso(L, x, z, yaw, role='assis', taille=ind['taille'])
    p.ind = ind
    p.marl = True
    p.talk_lines = None
    p.nom_pnj = 'Marl'
    p.choix_uniques = lambda p=p: choix_marl(p)
    e = Entity(shader=shader)
    _m_grey_gouse().node('grey_gouse_6l').reparent_to(e)
    MARL['bouteille'] = e
    MARL['p'] = p
    _poser_bouteille()
    return p


def _poser_bouteille():
    p, e = MARL['p'], MARL['bouteille']
    if e is None:
        return
    if p is not None:
        p.rig.tenir(None)
        p.rig.prop_goulot = 0.0
        p.tient = None
    import decor as D
    tx, ty, tz = D.DATA.get('marl_table', (-26.3, 1.45, 9.85))
    e.reparent_to(scene_racine())
    e.position = Vec3(tx + .02, ty, tz + .03)
    e.rotation = (0, 30, 0)


def scene_racine():
    from ursina import scene
    return scene


def _prendre_bouteille():
    p, e = MARL['p'], MARL['bouteille']
    p.rig.tenir(e, .5, .045)                       # par le haut de la bouteille (l'épaule), à pleine main
    p.tient = None                                 # pas « Je peux goûter ? » générique : c'est SA bouteille


def maj_marl(dt):
    """Marl bouge presque jamais : il boit à sa 6 L (prendre, boire, reposer), il commente, et toutes les
    4 à 7 min il se lève pour trinquer quelques secondes."""
    p = MARL['p']
    if p is None:
        return
    if p.etat != 'ok':
        if MARL['phase'] != 'repos':
            MARL['phase'] = 'repos'
            _poser_bouteille()
        return
    j = G.joueur
    d = math.hypot(p.x - j.x, p.z - j.z)
    if not G.JS.get('in_club') or d > 30:
        return
    if G.UI.ouvert and G.dialogues.ETAT.get('avec') is p:
        return                                     # il t'écoute (ou il te raconte sa vie)
    if MARL['debout_t'] > 0:                      # debout, la bouteille levée vers la piste
        MARL['debout_t'] -= dt
        p.assis = False
        p.danse_ev = 'disco' if MARL['debout_t'] > 1.5 else None
        if MARL['debout_t'] <= 0:
            p.danse_ev = None
            p.x, p.z = MARL_PLACE[0], MARL_PLACE[1]
            p.assis = True
            p.yaw = MARL_PLACE[2]
        return
    if p.retour:
        return
    p.assis = True
    ph = MARL['phase']
    MARL['phase_t'] += dt
    if ph == 'repos':
        MARL['leve_t'] -= dt
        if MARL['leve_t'] <= 0:
            MARL['leve_t'] = rng.uniform(240, 420)
            MARL['debout_t'] = rng.uniform(8, 12)
            p.assis = False
            p.dire(rng.choice(["SANTÉ LE CARRÉ VIP !", "Allez, je me dégourdis les jambes. Dix secondes.",
                               "C'EST MON SON ! ... Non. Je me rassois."]), 3.0, '#ffd36a')
            return
        MARL['boire_t'] -= dt
        if MARL['boire_t'] <= 0 and p.geste is None:
            MARL['phase'], MARL['phase_t'] = 'prend', 0.0
            p.geste, p.gt, p.geste_dur = 'table_d', 0.0, 1.0
    elif ph == 'prend' and MARL['phase_t'] >= .55:
        _prendre_bouteille()
        p.rig.prop_goulot = .72                    # le goulot aux lèvres pendant qu'il boit
        MARL['phase'], MARL['phase_t'] = 'boit', 0.0
        p.geste, p.gt, p.geste_dur = 'boire_gros', 0.0, rng.uniform(2.4, 3.4)
        MARL['gorgees'] += 1
    elif ph == 'boit' and MARL['phase_t'] >= .35:
        p.rig.prop_goulot = .72 if MARL['phase_t'] < p.geste_dur - .35 else 0.0
        p.rig.prop_goulot_phi = 78 + 30 * min(1.0, (MARL['phase_t'] - .35) / max(.5, p.geste_dur - .8))
        if MARL['phase_t'] >= p.geste_dur or p.geste != 'boire_gros':
            p.rig.prop_goulot = 0.0
            MARL['phase'], MARL['phase_t'] = 'pose', 0.0
            p.geste, p.gt, p.geste_dur = 'table_d', 0.0, 1.0
    elif ph == 'donne' and MARL['phase_t'] >= 2.6:
        MARL['phase'], MARL['phase_t'] = 'pose', 0.0
        p.geste, p.gt, p.geste_dur = 'table_d', 0.0, 1.0
    elif ph == 'pose' and MARL['phase_t'] >= .55:
        _poser_bouteille()
        MARL['phase'], MARL['phase_t'] = 'repos', 0.0
        MARL['boire_t'] = rng.uniform(14, 26)
        if d < 9 and not p.bul and rng.random() < .5:
            p.dire(rng.choice(["Ahhh.", "*rote dans son poing*", "Elle descend toute seule."]), 1.8)
    MARL['parle_t'] -= dt
    if MARL['parle_t'] <= 0 and ph == 'repos':
        MARL['parle_t'] = rng.uniform(18, 35)
        if d < 9 and not p.bul:
            p.dire(rng.choice(MARL_AMBIANCE), 2.6)


def niveau_ivresse():
    """niveau affiché à Enzo : 1 = Frais comme un gardon ... 12 = Statue de la rue (13-15 : stades cachés)."""
    return G.soiree.IV.etat + 1


TITRE_MARL = 'Marl  ·  carré VIP'
VERSION_FAITS = [
    "Ma version des faits ? Assieds-toi. Alors. On raconte que je me suis fait jeter du Pakpak, que j'ai volé le "
    "scooter du livreur et que j'ai fini dans la fontaine du parc. Déjà : la fontaine, elle était VIDE.",
    "Le Pakpak, je me suis pas fait jeter : je suis parti AVANT qu'on me jette. Nuance. Rachid voulait que je paie "
    "les chips que j'avais ouvertes. Je les avais ouvertes pour vérifier qu'elles étaient fraîches. Service public.",
    "Le scooter, je l'ai pas volé : je l'ai EMPRUNTÉ pour livrer la pizza à sa place, il était en retard. "
    "J'ai livré. À moi. Mais j'ai livré. Et tous ceux qui disent le contraire, ils étaient pas là.",
    "Voilà. C'est ça, la vérité. Maintenant tu sais. Et toi, t'es pas comme les autres : tu m'as écouté.",
]


def choix_marl(p):
    """les 2 interactions uniques de Marl, ajoutées au menu classique d'un PNJ."""
    return [("« C'est quoi ta version des faits ? »", lambda: version_faits(p)),
            ("« Je peux boire dans ta 6 L ? »", lambda: boire_marl(p))]


def version_faits(p, k=0):
    d = G.dialogues
    MARL['version'] = True
    if k < len(VERSION_FAITS) - 1:
        d.ouvrir(p, VERSION_FAITS[k], [('« Et après ? »', lambda: version_faits(p, k + 1)), ('Partir', d.fermer)],
                 titre=TITRE_MARL, col='#d8d9de')
    else:
        d.relation(p, 1) if hasattr(d, 'relation') else None
        d.ouvrir(p, VERSION_FAITS[k], [('« Respect, Marl. »', d.fermer)], titre=TITRE_MARL, col='#d8d9de')
    p.geste, p.gt, p.geste_dur = 'parle', 0.0, 3.0


def boire_marl(p):
    d = G.dialogues
    niv = niveau_ivresse()
    if MARL['a_bu']:
        d.ouvrir(p, "Encore ?! T'as déjà goûté à la légende. On n'y goûte qu'une fois. Comme à la vie.",
                 [('...', d.fermer)], titre=TITRE_MARL, col='#d8d9de')
        return
    if niv < NIVEAU_MARL:
        d.ouvrir(p, rng.choice(["Toi ? T'es frais comme un yaourt. Retourne boire de la tise et reviens me voir.",
                                "Ma 6 L, c'est pas pour les débutants. Retourne boire de la tise, petit."]),
                 [('Ok...', d.fermer)], titre=TITRE_MARL, col='#d8d9de')
        return
    if not MARL['version']:
        d.ouvrir(p, "T'es qui fdp ?", [('...', d.fermer)], titre=TITRE_MARL, col='#ff8a8a')
        p.geste, p.gt, p.geste_dur = 'bras_croises', 0.0, 3.0
        return
    d.ouvrir(p, "Toi, t'as écouté ma version, et t'es dans un état honorable. Tu mérites la 6 L. Ouvre grand.",
             [('*ouvre grand*', lambda: _faire_boire(p))], titre=TITRE_MARL, col='#ffd36a')


def _faire_boire(p):
    """il te fait boire au goulot : niveau 12 tout de suite, et les stades 13 à 15 apparaissent."""
    G.dialogues.fermer()
    import ivresse as IVM
    IV = G.soiree.IV
    j = G.joueur
    MARL['a_bu'] = True
    _prendre_bouteille()
    p.geste, p.gt, p.geste_dur = 'attrape', 0.0, 1.2
    j.geste, j.gt, j.geste_dur = 'culsec', 0.0, 2.6
    for k in range(4):
        G.son.jouer('gorgee', (j.x, 1.5, j.z), .9, rate=.9 + k * .05)
    seuil12 = IVM.ETATS[11][0]
    IV.bac = max(IV.bac, seuil12 + .04)
    IV.estomac = max(0.0, IV.estomac)
    neuf = IVM.debloquer_stades()
    if neuf:
        G.UI.rebatir_segments()
        G.UI.banniere('3 STADES DÉCOUVERTS', 'Je me connais  ·  À l\'aide  ·  Au bord du coma',
                      "La 6 L de Marl t'a ouvert les portes du 13e, 14e et 15e stade. Au-delà : le coma.", '#a0204a')
    j.dire(rng.choice(["*GLOUP GLOUP GLOUP GLOUP*", "AAAAAH. Je vois. Je VOIS TOUT.", "*tousse de la vodka*"]), 2.6)
    p.dire("VOILÀ ! Bienvenue de l'autre côté.", 2.8, '#ffd36a')
    G.combat.madness(150, 'Boire à la 6 L de Marl')
    p.geste, p.gt, p.geste_dur = 'attrape', 0.0, 2.6     # il te tend la bouteille au goulot
    MARL['phase'], MARL['phase_t'] = 'donne', 0.0


# ------------------------------------------------------------------ bouteilles de VIP posées (à voler)
def creer_bouteilles():
    import boissons as BO
    for cle, (x, z) in PLACES_BOUTEILLES.items():
        b = next(t for t in BOUTEILLES if t[0] == cle)
        pr = BO.Produit('vip_' + cle, b[1].replace('de Moëtte', 'des VIP'), 'vins', b[3] * 100, 12.0, b[2], 'champagne',
                        '#101810', '#f4f2f8', '#e0b44c', "Le trophée ultime.", BO.PAR_KEY['champagne'].deco,
                        BO.PAR_KEY['champagne'].cap, False, 'bouteille_vip')
        pr.litres = b[3]
        o = G.magasin.Objet(pr, (x, G.D.VIP_H + .44, z), paye=True)    # sur une table basse du carré VIP
        o.ent.scale = b[4]
        o.vip_echelle = b[4]
        ETAT['bouteilles'].append(o)


def porte_bouteille():
    o = G.magasin.tenu()
    return o if (o is not None and o.p is not None and o.p.special == 'bouteille_vip') else None


def mult_vitesse():
    """une bouteille de 6 litres, c'est lourd : on avance comme un pingouin."""
    o = porte_bouteille()
    if o is None:
        return 1.0
    return max(.4, 1.0 - .09 * getattr(o.p, 'litres', 3.0))


# ------------------------------------------------------------------ interactions
def interactions(j):
    if not G.JS.get('in_club'):
        return []
    out = []
    d = math.hypot(j.x - BAR[0], j.z - BAR[1])
    if d < 2.6:
        out.append((d - .4, 'Commander au bar', menu_bar))
    dv = math.hypot(j.x - VESTIAIRE[0], j.z - VESTIAIRE[1])
    if dv < 1.8:
        out.append((dv - .3, 'Vestiaire (%d affaire%s déposée%s)' % (len(ETAT['vestiaire']), 's' * (len(ETAT['vestiaire']) > 1),
                                                                    's' * (len(ETAT['vestiaire']) > 1)), menu_vestiaire))
    if au_vip(j.x, j.z):
        # V31 : priorité plus basse, sinon « Commander une bouteille » passait toujours devant « Parler à Marl »
        out.append((1.5, 'Commander une bouteille (carré VIP)', menu_vip))
    out += interactions_evenement(j)
    return out


# ------------------------------------------------------------------ le vestiaire : on y laisse des affaires (2 €)
def _vestiairiste():
    return getattr(G, 'vestiairiste', None) or G.barman


def menu_vestiaire():
    mg = G.magasin
    t = mg.tenu()
    ch = []
    if t is not None and len(ETAT['vestiaire']) < 6:
        ch.append(('Laisser « %s » (2 €)' % t.p.nom if t.p else 'Laisser ça (2 €)', lambda: _deposer(t)))
    for o in list(ETAT['vestiaire']):
        ch.append(('Reprendre « %s »' % o.p.nom, lambda o=o: _reprendre(o)))
    ch.append(('Rien, merci.', G.dialogues.fermer))
    txt = rng.choice(["Bonsoir. Veste, sac, bouteille suspecte ? C'est 2 € la pièce.",
                      "Tu déposes ou tu reprends ? Je juge pas. Enfin, un peu.",
                      "Le vestiaire, c'est sacré. Ce qui rentre ici ne sort qu'avec le ticket."])
    if not t and not ETAT['vestiaire']:
        txt = "Tu n'as rien en main, mon grand. Reviens avec une veste."
    G.dialogues.ouvrir(_vestiairiste(), txt, ch, titre='Josiane  ·  Vestiaire', col='#ffd36a')


def _deposer(o):
    mg = G.magasin
    if mg.ETAT['argent'] < 2:
        G.dialogues.dire_et_fermer(_vestiairiste(), "2 €. Pas 1,99. Pas « je te les dois ». Deux euros.", 2.6)
        return
    mg.payer_argent(2.0)
    mg.retirer(o)
    o.montrer(False)
    ETAT['vestiaire'].append(o)
    G.dialogues.dire_et_fermer(_vestiairiste(), rng.choice(["Ticket 42. Ne le perds pas. Je n'en ai pas, de ticket.",
                                                            "C'est noté. Dans ma tête.", "Rangé. Entre la doudoune et le mystère."]), 2.6)


def _reprendre(o):
    mg = G.magasin
    if len(mg.INV) >= mg.MAX_INV:
        G.dialogues.dire_et_fermer(_vestiairiste(), "T'as plus de place dans les mains, chéri.", 2.4)
        return
    ETAT['vestiaire'].remove(o)
    o.montrer(True)
    mg.ajouter(o)
    G.dialogues.dire_et_fermer(_vestiairiste(), rng.choice(["Voilà. Intact. Ou presque.", "Tiens. Bonne fin de soirée."]), 2.2)


# ------------------------------------------------------------------ le fumoir : on ne fume que là
def fumer_interdit():
    """appelé quand le joueur fume : dans la boîte, hors du fumoir, un employé le recadre (3e fois : dehors).
    Renvoie True si la cigarette ou le joint est confisqué / la taffe refusée."""
    if not G.JS.get('in_club'):
        return False
    if G.D.zone_club(G.joueur.x, G.joueur.z) == 'fumoir':
        return False
    ETAT['fume_av'] += 1
    n = ETAT['fume_av']
    qui = G.barman if math.hypot(G.joueur.x - G.barman.x, G.joueur.z - G.barman.z) < 9 else G.bouncer
    if n >= 3:
        G.combat.madness(120, 'Fumer sur la piste malgré les avertissements')
        G.boite.ejecter("Trois fois que je te dis : on fume AU FUMOIR. Dehors, fumeur.")
        return True
    msg = ["Eh ! On fume au fumoir, là-bas, à gauche du DJ !", "Ça s'éteint ou ça sort. Le fumoir, c'est fait pour ça."][n - 1]
    try:
        qui.dire(msg, 3.0, '#ffd166')
    except Exception:
        pass
    G.UI.notif('Avertissement %d/2 : on ne fume qu\'au FUMOIR (à gauche du DJ)' % n, color.hex('#ffd166'), 3.5)
    G.combat.madness(30, 'Fumer dans la boîte')
    return False


def _maj_fumoir(dt):
    """le fumoir est enfumé : des volutes montent un peu partout."""
    if G.D.zone_club(G.joueur.x, G.joueur.z) != 'fumoir':
        return
    ETAT['fumoir_t'] -= dt
    if ETAT['fumoir_t'] <= 0:
        ETAT['fumoir_t'] = rng.uniform(.25, .6)
        cx, cz = G.D.DATA.get('fumoir_centre', (-36.7, 25.6))
        try:
            G.gens.fumee((cx + rng.uniform(-4, 4), rng.uniform(1.2, 2.2), cz + rng.uniform(-5, 5)), 2, '#d8d0c0')
        except Exception:
            pass


def _barman():
    return G.barman


def menu_bar():
    b = _barman()
    argent = G.magasin.ETAT['argent']
    ch = []
    for cle, nom, prix, cl, deg, desc in COCKTAILS:
        prix = G.programme.prix(prix)                 # V20 : soirée étudiante moins chère, samedi plus cher
        if cle == 'shot' and _ev() == 'happy':
            prix = 1.0
        lab = '%s — %s' % (nom, ('%.0f €' % prix) if prix else 'gratuit')
        ch.append((lab, (lambda c=cle: commander(c))))
    ch.append(("Offrir un verre à quelqu'un (%.0f €)" % G.programme.prix(8.0), menu_offrir))
    ch.append(("« Je peux avoir une paille ? » (gratuit)", paille_bar))
    ch.append(("« Rien, je regardais. »", G.dialogues.fermer))
    txt = rng.choice(["Je te sers quoi ? Vite, il y a 40 personnes qui crient derrière toi.",
                      "Ouais ? *essuie un verre avec un torchon plus sale que le verre*",
                      "Bonsoir. La carte est là. Les prix sont là. Les larmes, c'est gratuit."])
    if G.apparence.odeur() <= -2:
        txt += "\n(Et recule un peu, s'il te plaît. Ça sent le hamster mort.)"
    G.dialogues.ouvrir(b, txt, ch, titre='Barman')


def paille_bar():
    """V15 : au bar, la paille est gratuite (pour les cocktails. Officiellement)."""
    import boissons as BO
    mg = G.magasin
    if any(o.p is not None and o.p.key == 'paille' for o in mg.INV):
        G.dialogues.dire_et_fermer(_barman(), "T'en as déjà une. Tu veux en faire quoi, de deux pailles ?", 2.6)
        return
    if len(mg.INV) >= mg.MAX_INV:
        G.dialogues.dire_et_fermer(_barman(), "T'as plus de place dans les mains. Range un truc.", 2.4)
        return
    G.dialogues.fermer()
    o = mg.Objet(BO.PAR_KEY['paille'], (G.joueur.x, 1, G.joueur.z), paye=True)
    mg.ajouter(o)
    _barman().dire(rng.choice(["Tiens. Pour ton cocktail, hein.", "Une paille. *te regarde longtemps*",
                               "Gratuite. Comme mon jugement."]), 2.4)


def commander(cle):
    c = next(x for x in COCKTAILS if x[0] == cle)
    _, nom, prix, cl, deg, desc = c
    prix = G.programme.prix(prix)
    if cle == 'shot' and _ev() == 'happy':
        prix = 1.0
    if prix > G.magasin.ETAT['argent']:
        G.dialogues.dire_et_fermer(_barman(), "%.2f € ? T'as %.2f €. Reviens avec un vrai portefeuille." % (prix, G.magasin.ETAT['argent']), 3)
        return
    if prix:
        G.magasin.payer_argent(prix)
    G.dialogues.fermer()
    if cl > 0:
        G.soiree.IV.ingerer(cl * 10 * deg / 100 * .8, culsec=(cle == 'shot'), degre=deg)
        G.competences.a_bu(cl * 10 * deg / 100 * .8)
        G.son.jouer('gorgee', None, .8)
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'boire', 0.0, .95
        G.combat.madness(8 if cle != 'shot' else 15, nom.split(' (')[0])
    G.UI.notif(desc, color.hex('#ffd166'), 3)


def menu_offrir():
    j = G.joueur
    gens = []
    for q in G.NPCS:
        ind = getattr(q, 'ind', None)
        if ind is None or not q.actif or q.etat != 'ok':
            continue
        if not G.JS.get('in_club') or not (-32 < q.x < -12 and 8 < q.z < 36):
            continue
        gens.append((math.hypot(q.x - j.x, q.z - j.z), q))
    gens.sort(key=lambda x: x[0])
    ch = [("%s (%s)" % (G.gens.nom_complet(q.ind), G.gens.ARCH[q.ind['arch']]['nom']), (lambda q=q: offrir_a(q)))
          for d, q in gens[:6]]
    ch.append(("Finalement non.", G.dialogues.fermer))
    G.dialogues.ouvrir(_barman(), "À qui ? Montre-moi du doigt. Discrètement. Pas comme ça. Voilà.", ch, titre='Barman')


def offrir_a(q):
    pv = G.programme.prix(8.0)
    if G.magasin.ETAT['argent'] < pv:
        G.dialogues.dire_et_fermer(_barman(), "Avec quel argent ? Celui du Monopoly ?", 3)
        return
    G.magasin.payer_argent(pv)
    G.memoire.lien(q, 'verre')                    # V20 : il s'en souviendra
    ind = q.ind
    r = G.apparence.regard(ind)
    G.dialogues.relation(q, 2 if r > -1 else 1)
    G.dialogues._attire(ind)
    if 'M' in ind['attire'] or 'F' in ind['attire']:
        ind['crush'] = ind.get('crush', 0) + (1 if r > -.5 else 0)
    G.combat.madness(30, 'Offrir un verre à %s' % ind.get('prenom', 'quelqu\'un'))
    G.gens.coeurs(q.x, q.z, 3 if r > 0 else 1)
    txt = OFFRIR.get(ind['arch'], "Oh, merci ! C'est gentil, ça.")
    if r <= -1.5:
        txt = "Merci... mais je bois pas avec les gens qui sentent « %s ». Je le garde quand même." % G.apparence.resume()[1]
    G.dialogues.fermer()
    G.invoke(lambda: G.dialogues.ouvrir(q, txt, [("« Santé ! »", lambda: (G.dialogues.geste(G.joueur, 'trinque', 1.2),
                                                                          G.dialogues.geste(q, 'trinque', 1.2),
                                                                          G.dialogues.fermer())),
                                                  ("« On danse ? »", lambda: _danser_avec(q))]), delay=.4)


def _danser_avec(q):
    ind = q.ind
    if ind.get('crush', 0) >= 1 or ind.get('relation', 0) >= 2:
        G.dialogues.dire_et_fermer(q, "Allez ! Mais je mène. Toi tu suis. Et tu marches pas sur mes pieds.", 3)
        G.JS['danse'] = True
        G.memoire.lien(q, 'danse')
        G.combat.madness(40, 'Danser avec %s' % ind.get('prenom', ''))
        q.role_sauve = q.role
    else:
        G.dialogues.dire_et_fermer(q, "Danser ? Euh... je vais aux toilettes. Pour toujours.", 3)


def menu_vip():
    argent = G.magasin.ETAT['argent']
    ch = []
    for cle, nom, prix, litres, ech in BOUTEILLES:
        ch.append(('%s — %.0f €' % (nom, prix), (lambda c=cle: commander_bouteille(c))))
    ch.append(("« Je vais réfléchir. » (tu n'as pas les moyens)", G.dialogues.fermer))
    txt = "Bienvenue au carré VIP. Les bouteilles arrivent avec des étincelles, une parade, et l'intégralité de ton loyer."
    if argent < 150:
        txt += "\n(Tu as %.2f €. Le serveur te regarde avec une immense pitié.)" % argent
    G.dialogues.ouvrir(_barman(), txt, ch, titre='Serveur VIP')


def commander_bouteille(cle):
    b = next(t for t in BOUTEILLES if t[0] == cle)
    if G.magasin.ETAT['argent'] < b[2]:
        G.dialogues.dire_et_fermer(_barman(), rng.choice([
            "%.0f €. Tu as %.2f €. Je peux te proposer un bouchon. Il est gratuit." % (b[2], G.magasin.ETAT['argent']),
            "Avec ton budget, je peux t'apporter la bouteille... en photo."]), 3.5)
        G.combat.madness(20, 'Rêver de VIP')
        return
    G.magasin.payer_argent(b[2])
    G.dialogues.fermer()
    G.JS['vip'] = True
    G.soiree.IV.ingerer(min(60.0, b[3] * 10), culsec=False, degre=12.0)
    G.combat.madness(int(b[2] * .8), 'Commander une %s' % b[1].split(' (')[0])
    G.dialogues.ETAT['rep'] = G.dialogues.ETAT.get('rep', 0) + 3
    parade(b[1])


def parade(nom):
    """la parade des bouteilles : musique coupée, étincelles, tout le monde regarde."""
    ETAT['parade'] = 6.0
    G.UI.figure('PARADE : %s !' % nom.split(' (')[0].upper())
    G.son.jouer('niveau', None, .9, var=0)
    j = G.joueur
    for q in G.NPCS:
        if getattr(q, 'ind', None) and q.actif and abs(q.x - j.x) + abs(q.z - j.z) < 14 and rng.random() < .5:
            q.dire(rng.choice(["WOOOOH !", "C'est qui lui ?!", "Il est riche ?!", "Je l'aime.", "Un influenceur ?"]), 2.5)
            q.ind['relation'] = q.ind.get('relation', 0) + 1


# ------------------------------------------------------------------ se faire virer
def vomi(x, z):
    """vomir dans la boîte : sur la piste c'est la honte, sur le DJ c'est la porte."""
    if not G.JS.get('in_club'):
        return
    if math.hypot(x - DJ[0], z - DJ[1]) < 3.2:
        G.combat.madness(400, 'Vomir sur le DJ')
        G.invoke(lambda: G.boite.ejecter("TU AS VOMI SUR LES PLATINES DU DJ. DEHORS. À VIE. ENFIN, 2 MINUTES."), delay=1.2)
    elif -27 < x < -17 and 14 < z < 30:
        G.combat.madness(150, 'Vomir sur la piste de danse')
        if rng.random() < .6:
            G.invoke(lambda: G.boite.ejecter("On vomit pas sur la piste ! Il y a des gens qui DANSENT dedans !"), delay=1.2)


def vol_rate_en_boite():
    if G.JS.get('in_club') and rng.random() < .7:
        G.invoke(lambda: G.boite.ejecter("On vole pas les verres des gens ici. Dehors, Arsène Lupin."), delay=1.0)


# ------------------------------------------------------------------ mise à jour
def maj(dt):
    j = G.joueur
    maj_marl(dt)
    ETAT['parade'] = max(0.0, ETAT['parade'] - dt)
    o = porte_bouteille()
    if o is not None:
        litres = getattr(o.p, 'litres', 3.0)
        if G.JS.get('in_club'):
            # plus la bouteille est grosse, plus on se fait repérer
            gardes = [G.bouncer] + [q for q in G.NPCS if getattr(q, 'ind', None) and q.ind.get('vip')]
            proche = min((math.hypot(q.x - j.x, q.z - j.z) for q in gardes), default=99)
            ETAT['vu'] += dt * (.02 + .025 * litres) * (2.5 if proche < 6 else 1.0) * (1.6 if j.vit > 3 else 1.0) \
                * discretion()
            if ETAT['vu'] > 1.0:
                ETAT['vu'] = 0.0
                G.magasin.retirer(o)
                px, pz = PLACES_BOUTEILLES['mathu' if litres > 4 else 'jero']
                o.ent.position = Vec3(px, G.D.VIP_H + .44, pz)
                o.etat = 'sol'
                o.montrer(True)
                G.combat.madness(120, 'Se faire attraper avec une bouteille de VIP')
                G.boite.ejecter("TOI ! Repose cette bouteille ! Elle coûte plus cher que ta vie. DEHORS !")
            elif ETAT['vu'] > .55 and rng.random() < dt * .6:
                j.dire(rng.choice(["*siffle innocemment*", "C'est mon biberon.", "Je la garde pour un ami."]), 1.5)
        else:
            ETAT['vu'] = 0.0
            if 'bouteille_dehors' not in ETAT:
                ETAT['bouteille_dehors'] = True
                G.UI.notif("T'es sorti avec la bouteille ! Ramène-la chez toi (porte de ton immeuble) pour le trophée.",
                           color.hex('#7dffb0'), 5)
                G.combat.madness(300, 'Sortir une bouteille de VIP de la boîte')
    else:
        ETAT['vu'] = max(0.0, ETAT['vu'] - dt * .1)
        ETAT.pop('bouteille_dehors', None)
    maj_evenements(dt)
    if G.JS.get('in_club'):
        _maj_fumoir(dt)
    # les gens qui viennent te parler (selon ta dégaine et ton état)
    if G.JS.get('in_club') and not G.UI.ouvert and j.etat == 'ok' and ETAT['ev'] is None:
        ETAT['accoste_t'] -= dt
        if ETAT['accoste_t'] <= 0:
            ETAT['accoste_t'] = rng.uniform(45, 90)
            _accoster()


def _accoster():
    j = G.joueur
    cands = []
    for q in G.NPCS:
        ind = getattr(q, 'ind', None)
        if ind is None or not q.actif or q.etat != 'ok' or q.role in ('danseur',):
            continue
        if not G.D.dans_club(q.x, q.z):
            continue
        d = math.hypot(q.x - j.x, q.z - j.z)
        if d > 12:
            continue
        r = G.apparence.regard(ind)
        cands.append((abs(r) + rng.random(), q, r))
    if not cands:
        return
    cands.sort(key=lambda x: -x[0])
    _, q, r = cands[0]
    q.x, q.z = j.x + rng.uniform(-1, 1), j.z + rng.uniform(.9, 1.3)
    q.corps.placer((q.x, 0, q.z), 0)
    q.dire(rng.choice(["Hé, toi !", "Excuse-moi...", "Psst !", "Attends attends attends."]), 1.5)
    G.invoke(lambda: (G.scenarios.ouvrir(q) or G.dialogues.parler(q)), delay=.8)



# ====================================================================== ÉVÉNEMENTS DE BOÎTE
STAFF = ('videur', 'flic', 'gerant', 'barman', 'dj')
PISTE_C = (-22.0, 25.0)


def _ev():
    e = ETAT['ev']
    return e['nom'] if e else None


def _gens(rayon=None, cx=None, cz=None, roles=None):
    out = []
    for q in G.NPCS:
        ind = getattr(q, 'ind', None)
        if ind is None or not q.actif or q.etat != 'ok' or q.role in STAFF:
            continue
        if not (-31.5 < q.x < -12.5 and 8.5 < q.z < 35.5):
            continue
        if roles and q.role not in roles:
            continue
        if rayon is not None and math.hypot(q.x - cx, q.z - cz) > rayon:
            continue
        out.append(q)
    return out


def _prenom(q):
    return q.ind.get('prenom', 'quelqu\'un')


def _dire_plus_tard(q, txt, delai, dur=2.6, col='#ffffff'):
    def f():
        if q.actif and q.etat == 'ok':
            q.dire(txt, dur, col)
    G.invoke(f, delay=delai)


def _rassembler(qs, cx, cz, r=1.6):
    """les gens viennent autour d'un point (ils retournent à leur place à la fin de l'événement)."""
    n = max(1, len(qs))
    for i, q in enumerate(qs):
        if not hasattr(q, '_ev_home'):
            q._ev_home = q.home
        a = 6.283 * i / n + rng.uniform(-.2, .2)
        q.home = (cx + math.cos(a) * r, cz + math.sin(a) * r, (math.degrees(math.atan2(-math.cos(a), -math.sin(a)))))
        q.retour, q.retour_t = True, 0.0


def _liberer(force_place=False):
    for q in G.NPCS:
        if hasattr(q, '_ev_home'):
            q.home = q._ev_home
            del q._ev_home
            q.retour, q.retour_t = True, 0.0
            if force_place:
                q.x, q.z = q.home[0], q.home[1]
                q.corps.placer((q.x, 0, q.z), q.home[2])
                q.retour = False
        if getattr(q, 'danse_ev', None):
            q.danse_ev = None


def _voile(alpha, col=(0, 0, 0)):
    """voile plein écran (noir de la coupure, blanc de la fumée) : un seul quad, créé à la demande."""
    v = ETAT.get('voile')
    if v is None:
        if alpha <= 0:
            return
        from ursina import Entity, camera
        v = ETAT['voile'] = Entity(parent=camera.ui, model='quad', scale=(4, 2), z=50, color=color.rgba(0, 0, 0, 0))
    v.color = color.rgba(col[0], col[1], col[2], max(0.0, min(1.0, alpha)))
    v.enabled = alpha > .01


def discretion():
    """1 = normal ; < 1 = personne ne regarde (noir, fumée, tout le monde filme la baston...)."""
    if ETAT['noir'] > 0:
        return .05
    return {'baston': .35, 'fumee': .3, 'demande': .45, 'anniv': .6, 'connemara': .55, 'chenille': .6}.get(_ev(), 1.0)


def bonus_vol():
    """bonus de réussite pour piquer un verre pendant un événement."""
    if not G.JS.get('in_club'):
        return 0.0
    return (1.0 - discretion()) * .55


# ---------------------------------------------------------------------- les événements
def ev_coupure(e):
    e['dur'] = 8.0
    ETAT['noir'] = 7.0
    G.son.MUS['mult'] = 0.0
    G.son.jouer('chute', None, .5, var=0)
    G.UI.notif("COUPURE DE COURANT ! (personne ne voit rien... profites-en)", color.hex('#ffd166'), 4)
    cris = ["AAAAAH !", "Mon téléphone ! Qui a mon téléphone ?!", "C'est la fin du monde !", "Lucas, t'as débranché quoi ?!",
            "Quelqu'un m'a marché sur le pied !", "*allume la lampe de son téléphone*", "MAMAN ?!", "Ça fait partie du show ?"]
    for i, q in enumerate(rng.sample(_gens(), min(6, len(_gens())))):
        _dire_plus_tard(q, rng.choice(cris), .3 + i * .5, 2.2, '#ffd34d')


def fin_coupure(e):
    G.son.MUS['mult'] = 1.0
    ETAT['noir'] = 0.0
    G.dj.dire(rng.choice(["C'ÉTAIT VOULU. C'était un DROP.", "Désolé, j'ai branché mon chargeur sur la mauvaise prise.",
                          "On repart ! Le premier qui me demande du Jul, je recoupe."]), 3.5)


def ev_anniv(e):
    cands = [q for q in _gens(roles=('danseur', 'groupe'))]
    if len(cands) < 3:
        return False
    star = rng.choice(cands)
    age = rng.randint(24, 44)
    e.update(dur=26.0, star=star, cx=star.x, cz=star.z, age=age)
    potes = [q for q in cands if q is not star][:5]
    _rassembler(potes, star.x, star.z, 1.7)
    elle = star.ind.get('sexe') == 'F'
    G.UI.notif("Anniversaire de %s : %d ans (%s dit %d)." % (_prenom(star), age, 'elle' if elle else 'il', age - rng.randint(5, 9)),
               color.hex('#ffd166'), 4)
    star.dire(rng.choice(["C'est mon anniv ! Personne ne le sait ! Enfin, tout le monde le sait, je l'ai crié.",
                          "J'ai pas voulu de fête. Alors j'ai organisé une fête surprise pour moi-même.",
                          "%d ans ! J'ai l'âge de mon crédit auto !" % age]), 4)
    for i, q in enumerate(potes):
        _dire_plus_tard(q, rng.choice(["JOYEUX ANNIVERSAIRE !", "Joyeux anniv' ! (j'ai rien acheté)", "OUAIIIS !",
                                        "Discours ! Discours !", "Tu fais pas ton âge ! (tu fais plus)"]), 2.5 + i * .7)
    G.son.jouer('niveau', None, .5, var=0)


def ev_connemara(e):
    e['dur'] = 30.0
    G.UI.notif("Le DJ passe le tube des mariages. Toute la boîte hurle. Même le videur.", color.hex('#ffd166'), 4)
    G.dj.dire("POUR LES TONTONS !", 3)
    for q in _gens():
        if q.role in ('danseur', 'groupe') and rng.random() < .85:
            q.danse_ev = rng.choice(['pogo', 'macarena', 'canard', 'disco'])
            if q.role == 'groupe':
                q.fige = 30.0
    for i, q in enumerate(rng.sample(_gens(), min(5, len(_gens())))):
        _dire_plus_tard(q, rng.choice(["MA TANTE ADORE CE SON !", "*fait la chorégraphie du mariage de son cousin*",
                                        "C'est ironique ou c'est sincère ?!", "JE CONNAIS PAS LES PAROLES MAIS JE CHANTE !",
                                        "Ça me rappelle mon baptême !"]), 1 + i * 1.3)


def fin_connemara(e):
    for q in _gens():
        if q.role == 'groupe':
            q.fige = 0.0


def ev_happy(e):
    e['dur'] = 40.0
    G.UI.notif("HAPPY HOUR : le shot « Kalachnikov » à 1 € pendant 40 secondes !", color.hex('#7dffb0'), 4)
    G.barman.dire("SHOTS À 1 BALLE ! J'AI DIT 1 BALLE ! ARRÊTEZ DE ME TOUCHER !", 4)
    qs = [q for q in _gens(roles=('danseur', 'groupe'))][:7]
    for i, q in enumerate(qs):
        if not hasattr(q, '_ev_home'):
            q._ev_home = q.home
        q.home = (-28.5 + i * 1.1 + rng.uniform(-.2, .2), 12.1 + rng.uniform(0, .5), 180.0)
        q.retour, q.retour_t = True, 0.0
        _dire_plus_tard(q, rng.choice(["UN SHOT ! DEUX SHOTS ! DIX SHOTS !", "Pousse-toi, j'ai soif !", "C'est mon dîner.",
                                        "J'ai pris 6 shots pour économiser."]), 1 + i * .8)


def ev_demande(e):
    cands = [q for q in _gens(rayon=7, cx=PISTE_C[0], cz=PISTE_C[1])] or _gens()
    if len(cands) < 2:
        return False
    a, b = rng.sample(cands, 2)
    e.update(dur=22.0, a=a, b=b, cx=a.x, cz=a.z)
    b.x, b.z = a.x + 1.1, a.z
    b.corps.placer((b.x, 0, b.z), 270)
    a.geste, a.gt, a.geste_dur = 'parle', 0.0, 5.0
    G.UI.notif("Une demande en mariage sur la piste. Le DJ baisse le son. Tout le monde filme.", color.hex('#ffd166'), 4)
    G.son.MUS['mult'] = .45
    a.dire("%s... *met un genou à terre* ...veux-tu m'épouser ? J'ai la bague. Enfin, un anneau de canette." % _prenom(b), 5)
    for i, q in enumerate([q for q in _gens() if q not in (a, b)][:4]):
        _dire_plus_tard(q, rng.choice(["OOOOOH !", "*filme*", "Elle va dire non.", "Il est sérieux ?!", "C'est trop beau !"]),
                        1.5 + i * .6)
    rep = rng.choice([("NON.", False), ("Oui... mais pas toi.", False), ("Je suis déjà mariée. Avec lui. *montre le DJ*", False),
                      ("OUIIIIII !!!", True), ("Je réfléchis. Repose-moi la question à jeun.", False)])
    e['rep'] = rep
    _dire_plus_tard(b, rep[0], 6.5, 4, '#ffd34d')


def fin_demande(e):
    G.son.MUS['mult'] = 1.0


def ev_baston(e):
    cands = [q for q in _gens() if q.ind.get('sexe') == 'M']
    if len(cands) < 2:
        return False
    a, b = rng.sample(cands, 2)
    b.x, b.z = a.x + .9, a.z + .2
    b.corps.placer((b.x, 0, b.z), 270)
    e.update(dur=16.0, a=a, b=b, cx=a.x, cz=a.z)
    for q in (a, b):
        if not hasattr(q, '_ev_home'):
            q._ev_home = q.home
        q.fige = 16.0
    G.UI.notif("Baston de chemises près de la piste ! (tout le monde regarde... sauf les verres)", color.hex('#ff9a9a'), 4)
    sujets = ["T'AS MARCHÉ SUR MES STAN SMITH !", "C'EST MOI QUI AI VU LA MEUF AU BONNET EN PREMIER !",
              "TA CHEMISE ELLE EST À MOI ! J'AI LA MÊME !", "TU M'AS TRAITÉ DE « FRÉRO » SUR UN TON BIZARRE !"]
    a.dire(rng.choice(sujets), 3, '#ff6b6b')
    _dire_plus_tard(b, rng.choice(["RÉPÈTE ?!", "Retire ce que t'as dit sur ma mère !", "Je fais du MMA ! (sur la Switch)"]), 2.5, 3, '#ff6b6b')
    _dire_plus_tard(a, "TIENS-MOI SINON JE FAIS UN MALHEUR !", 6, 3, '#ff6b6b')
    _dire_plus_tard(b, "Toi tiens-MOI ! ...Personne ? Bon.", 9, 3)


def fin_baston(e):
    for q in (e.get('a'), e.get('b')):
        if q is not None:
            q.fige = 0.0
            q.dire(rng.choice(["...On se fait un câlin ?", "T'as raison, on est cons.", "Je t'aime, frérot."]), 2.5)


def ev_fumee(e):
    e['dur'] = 18.0
    ETAT['fumee'] = 18.0
    G.UI.notif("La machine à fumée s'est emballée. On ne voit plus ses pieds.", color.hex('#c9d6ff'), 4)
    for i, q in enumerate(rng.sample(_gens(), min(5, len(_gens())))):
        _dire_plus_tard(q, rng.choice(["Je vois plus rien !", "C'est l'au-delà ?", "Qui a mis 4 litres de fumée ?!", "*tousse*",
                                        "Je suis dans un clip de 1998 !"]), .8 + i * 1.2)


def ev_micro(e):
    e['dur'] = 6.0
    AP = G.apparence
    mad = G.combat.MAD['score']
    if AP.ETAT.get('salete', 0) > .3 or AP.odeur() <= -3:
        txt = "Une dédicace pour le gars qui sent « %s » ! Il est là ! Applaudissez-le... de loin !" % AP.resume()[1]
        G.combat.madness(90, 'Dédicace de la honte')
        AP.ETAT['flow_bonus'] = AP.ETAT.get('flow_bonus', 0) - .4
    elif G.JS.get('vip'):
        txt = "Merci au roi du carré VIP ! Il a payé une bouteille avec son loyer ! RESPECT !"
        G.combat.madness(60, 'Dédicace du DJ')
        AP.ETAT['flow_bonus'] = AP.ETAT.get('flow_bonus', 0) + .5
    elif mad > 2500:
        txt = "On m'informe qu'un individu sème le chaos ce soir. Si tu te reconnais... CONTINUE !"
        G.combat.madness(60, 'Dédicace du DJ')
    else:
        txt = rng.choice(["Le propriétaire de la Clio grise garée sur le trottoir : elle est à la fourrière. Bonne soirée !",
                          "Kévin, ta mère est à l'entrée. Elle a ta gourde.", "Le prochain qui me demande du Jul, je le bannis à vie.",
                          "On cherche le propriétaire d'une dent trouvée aux toilettes. Elle est au vestiaire."])
    G.dj.dire(txt, 6)
    G.UI.notif('DJ au micro : « %s »' % (txt if len(txt) < 90 else txt[:87] + '…'), color.hex('#ff8fd0'), 5)


def ev_slow(e):
    e['dur'] = 26.0
    G.son.MUS['mult'] = .55
    G.UI.notif("Le DJ lance un slow. Les couples se forment. Les autres font semblant d'aller au bar.", color.hex('#ff8fd0'), 4)
    G.dj.dire("Les amoureux, c'est votre moment. Les célibataires, c'est le moment de regarder vos chaussures.", 4)
    for q in _gens(roles=('danseur',)):
        if rng.random() < .5:
            q.danse_ev = 'disco'


def fin_slow(e):
    G.son.MUS['mult'] = 1.0


def ev_chenille(e):
    qs = _gens(roles=('danseur', 'groupe'))[:8]
    if len(qs) < 3:
        return False
    e.update(dur=20.0, qs=qs, cx=PISTE_C[0], cz=PISTE_C[1], tour=0.0)
    for q in qs:
        if not hasattr(q, '_ev_home'):
            q._ev_home = q.home
    G.UI.notif("Un enterrement de vie de garçon lance une chenille géante. Le futur marié porte un tutu.", color.hex('#ffd166'), 4)
    qs[0].dire("TCHOU TCHOU ! JE ME MARIE SAMEDI ET J'AI PEUR !", 3.5)


def maj_chenille(e, dt):
    e['tour'] += dt * .45
    for i, q in enumerate(e['qs']):
        a = e['tour'] - i * .38
        q.home = (PISTE_C[0] + math.cos(a) * 3.3, PISTE_C[1] + math.sin(a) * 4.6, 0.0)
        q.retour, q.retour_t = True, 0.0


EVENEMENTS = {
    'coupure': (ev_coupure, fin_coupure, None, 1.0),
    'anniv': (ev_anniv, None, None, 1.2),
    'connemara': (ev_connemara, fin_connemara, None, 1.0),
    'happy': (ev_happy, None, None, 1.0),
    'demande': (ev_demande, fin_demande, None, .8),
    'baston': (ev_baston, fin_baston, None, .9),
    'fumee': (ev_fumee, None, None, .8),
    'micro': (ev_micro, None, None, 1.0),
    'slow': (ev_slow, fin_slow, None, .9),
    'chenille': (ev_chenille, None, maj_chenille, .9),
}


def lancer(nom, p=None):
    """lance un événement (aussi appelé par les scénarios : effet 'evenement')."""
    if ETAT['ev'] is not None or nom not in EVENEMENTS or not G.JS.get('in_club'):
        return False
    e = dict(nom=nom, t=0.0, dur=15.0, p=p)
    ETAT['ev'] = e
    if EVENEMENTS[nom][0](e) is False:
        ETAT['ev'] = None
        _liberer()
        return False
    ETAT['ev_vus'] = (ETAT['ev_vus'] + [nom])[-5:]
    G.combat.madness(10, 'Vivre la nuit')
    return True


def finir():
    e = ETAT['ev']
    if e is None:
        return
    fin = EVENEMENTS[e['nom']][1]
    ETAT['ev'] = None
    if fin is not None:
        try:
            fin(e)
        except Exception:
            pass
    _liberer()
    G.son.MUS['mult'] = 1.0
    ETAT['noir'] = min(ETAT['noir'], .3)
    ETAT['fumee'] = min(ETAT['fumee'], 2.0)


def maj_evenements(dt):
    ETAT['noir'] = max(0.0, ETAT['noir'] - dt)
    ETAT['fumee'] = max(0.0, ETAT['fumee'] - dt)
    # voiles
    if ETAT['noir'] > 0:
        k = min(1.0, (7.0 - ETAT['noir']) * 6, ETAT['noir'] * 2)
        _voile(.86 * k)
    elif ETAT['fumee'] > 0 and G.JS.get('in_club'):
        k = min(1.0, (18.0 - ETAT['fumee']) * .5, ETAT['fumee'] * .4)
        _voile(.5 * k, (.82, .84, .9))
    else:
        _voile(0)
    e = ETAT['ev']
    if not G.JS.get('in_club'):
        if e is not None:
            ETAT['noir'] = ETAT['fumee'] = 0.0
            finir()
            _liberer(force_place=True)
        return
    if e is None:
        if G.UI.ouvert:
            return
        ETAT['ev_t'] -= dt
        if ETAT['ev_t'] <= 0:
            ETAT['ev_t'] = rng.uniform(55, 100)
            noms = [n for n in EVENEMENTS if n not in ETAT['ev_vus']]
            poids = [EVENEMENTS[n][3] for n in noms]
            nom = rng.choices(noms, poids)[0]
            if not lancer(nom):
                ETAT['ev_t'] = 8.0
        return
    e['t'] += dt
    f = EVENEMENTS[e['nom']][2]
    if f is not None:
        f(e, dt)
    if e['nom'] == 'connemara' and G.JS.get('danse') and rng.random() < dt * .25:
        G.combat.madness(25, 'Hurler le tube des mariages')
    if e['t'] >= e['dur']:
        finir()


# ---------------------------------------------------------------------- les choix pendant les événements
def _proche(j, q, r=3.5):
    return q is not None and q.actif and math.hypot(q.x - j.x, q.z - j.z) < r


def interactions_evenement(j):
    e = ETAT['ev']
    if e is None:
        return []
    n, out = e['nom'], []
    if n == 'anniv' and _proche(j, e.get('star'), 4):
        out += [(.3, 'Chanter « Joyeux anniversaire » avec eux', lambda: _anniv('chante')),
                (.31, 'Souffler la bougie à sa place', lambda: _anniv('souffle')),
                (.32, 'Lui offrir un shot (4 €)', lambda: _anniv('shot'))]
    elif n == 'demande' and (_proche(j, e.get('a'), 6) or _proche(j, e.get('b'), 6)):
        out += [(.3, 'Crier « DIS OUI ! »', lambda: _demande('oui')),
                (.31, 'Demander sa main à ta place', lambda: _demande('moi')),
                (.32, 'Applaudir très fort', lambda: _demande('bravo'))]
    elif n == 'baston' and (_proche(j, e.get('a'), 4.5) or _proche(j, e.get('b'), 4.5)):
        out += [(.3, 'Les séparer', lambda: _baston('separer')),
                (.31, 'Parier 5 € sur le plus petit', lambda: _baston('parier')),
                (.32, 'Filmer pour TikTok', lambda: _baston('filmer'))]
    elif n == 'slow':
        out += [(.4, 'Inviter quelqu\'un pour le slow', _slow)]
    elif n == 'chenille' and any(_proche(j, q, 3) for q in e.get('qs', [])):
        out += [(.3, 'Rejoindre la chenille', _chenille)]
    elif n == 'connemara' and not G.JS.get('danse'):
        out += [(.5, 'Hurler le refrain en dansant', _connemara)]
    elif n == 'micro' and math.hypot(j.x - DJ[0], j.z - DJ[1]) < 5:
        out += [(.4, 'Réclamer du Jul au DJ', _jul)]
    return out


def _fini_choix(cle):
    e = ETAT['ev']
    if e is None or cle in e.setdefault('fait', set()):
        return False
    e['fait'].add(cle)
    return True


def _anniv(c):
    e = ETAT['ev']
    if e is None or not _fini_choix('anniv'):
        return
    star = e['star']
    j = G.joueur
    if c == 'chante':
        j.dire("JOYEUX ANNIVERSAIIIIRE !", 2.5)
        G.combat.madness(40, 'Chanter pour un inconnu')
        for q in _gens(4, star.x, star.z):
            q.ind['relation'] = q.ind.get('relation', 0) + 1
        G.gens.coeurs(star.x, star.z, 3)
        _dire_plus_tard(star, "Merci ! Qui es-tu ? Peu importe, t'es invité à mes 40 ans !", 1.5, 3)
    elif c == 'souffle':
        j.dire("*souffle la bougie du gâteau*", 2)
        G.combat.madness(140, 'Voler le vœu d\'anniversaire de quelqu\'un')
        star.ind['relation'] = star.ind.get('relation', 0) - 2
        _dire_plus_tard(star, "MON VŒU ! TU AS VOLÉ MON VŒU ! C'ÉTAIT UN VŒU IMPORTANT !", 1.0, 3.5, '#ff6b6b')
        _dire_plus_tard(j, "J'ai souhaité la paix dans le monde. Et un kebab.", 4.0, 3)
    else:
        if G.magasin.ETAT['argent'] < 4:
            j.dire("*fouille ses poches* ...je t'offre mon amitié, plutôt.", 2.5)
            return
        G.magasin.payer_argent(4)
        star.ind['relation'] = star.ind.get('relation', 0) + 2
        G.dialogues._attire(star.ind)
        star.ind['crush'] = star.ind.get('crush', 0) + 1
        G.combat.madness(50, 'Offrir un shot d\'anniversaire')
        G.gens.coeurs(star.x, star.z, 4)
        _dire_plus_tard(star, "Pour moi ?! *cul sec* T'es la meilleure personne de cette boîte. Après moi.", .8, 3.5)


def _demande(c):
    e = ETAT['ev']
    if e is None or not _fini_choix('demande'):
        return
    j, a, b = G.joueur, e['a'], e['b']
    if c == 'oui':
        j.dire("DIS OUIIII !", 2)
        G.combat.madness(45, 'Encourager une demande en mariage')
        _dire_plus_tard(b, "...Toi tais-toi, je te connais même pas !", 1.5, 3)
    elif c == 'moi':
        j.dire("%s ! Épouse-MOI plutôt ! J'ai un appart de 9 m² !" % _prenom(b), 3)
        G.combat.madness(180, 'Voler une demande en mariage')
        a.ind['relation'] = a.ind.get('relation', 0) - 3
        if rng.random() < .25:
            _dire_plus_tard(b, "...9 m² ? Avec balcon ? ...J'accepte.", 2.5, 3.5, '#ffd34d')
            _dire_plus_tard(a, "QUOI ?! J'AI PAYÉ L'ANNEAU DE CANETTE !", 5.0, 3, '#ff6b6b')
            b.ind['crush'] = b.ind.get('crush', 0) + 2
        else:
            _dire_plus_tard(b, "Non. Ni lui, ni toi. Je retourne danser.", 2.5, 3)
            _dire_plus_tard(a, "Toi, je vais te retrouver.", 4.5, 3, '#ff6b6b')
    else:
        j.dire("*applaudit comme un phoque*", 2)
        G.combat.madness(15, 'Applaudir')


def _baston(c):
    e = ETAT['ev']
    if e is None or not _fini_choix('baston'):
        return
    j, a, b = G.joueur, e['a'], e['b']
    if c == 'separer':
        if rng.random() < .55:
            j.dire("STOP ! On se calme ! On est tous frères ! Surtout ce soir !", 3)
            G.combat.madness(70, 'Casque bleu de la boîte')
            for q in (a, b):
                q.ind['relation'] = q.ind.get('relation', 0) + 2
            _dire_plus_tard(a, "...T'as raison. Il est trop beau ce mec. Je parle de toi.", 2, 3)
            e['dur'] = min(e['dur'], e['t'] + 4)
        else:
            j.dire("STOP ! On se calme ! On...", 1.5)
            G.combat.madness(90, 'Se prendre une claque perdue')
            G.combat.PV['pv'] = max(5, G.combat.PV['pv'] - 12)
            j.sursaut()
            _dire_plus_tard(b, "Oups. C'était pour lui. Bon, c'est fait.", 1.2, 3)
    elif c == 'parier':
        if G.magasin.ETAT['argent'] < 5:
            j.dire("Je parie... mon amitié !", 2)
            return
        if rng.random() < .45:
            G.magasin.gagner(10)
            G.combat.madness(50, 'Gagner un pari de baston')
            G.UI.notif("Le petit a gagné ! +10 €", color.hex('#7dffb0'), 3)
        else:
            G.magasin.payer_argent(5)
            G.combat.madness(25, 'Perdre un pari de baston')
            G.UI.notif("Le petit s'est assis par terre et a pleuré. -5 €", color.hex('#ff9a9a'), 3)
    else:
        j.geste, j.gt, j.geste_dur = 'telephone', 0.0, 3.0
        G.combat.madness(35, 'Filmer une baston pour TikTok')
        G.UI.notif("Ta vidéo : 4 vues. Dont ta mère, deux fois.", color.hex('#c9d6ff'), 3)


def _slow():
    e = ETAT['ev']
    if e is None or not _fini_choix('slow'):
        return
    j = G.joueur
    gens = sorted(_gens(), key=lambda q: math.hypot(q.x - j.x, q.z - j.z))[:4]
    if not gens:
        return
    q = max(gens, key=lambda q: q.ind.get('crush', 0) * 2 + q.ind.get('relation', 0) + G.apparence.regard(q.ind))
    sc = q.ind.get('crush', 0) * .25 + q.ind.get('relation', 0) * .08 + G.apparence.regard(q.ind) * .12 + .2
    if rng.random() < sc:
        q.dire(rng.choice(["Un slow ? ...D'accord. Mais tu sens %s, alors on garde 30 cm." % G.apparence.resume()[1],
                           "Ok. Mais si tu me marches sur les pieds, je te marche sur le cœur."]), 3.5)
        G.JS['danse'] = True
        q.danse_ev = 'disco'
        q.ind['crush'] = q.ind.get('crush', 0) + 1
        G.combat.madness(90, 'Slow avec %s' % _prenom(q))
        G.gens.coeurs(q.x, q.z, 5)
    else:
        q.dire(rng.choice(["Je danse pas les slows. Je danse que dans ma tête.", "Je préfère danser avec mon téléphone.",
                           "Non merci. Mais je te souhaite de trouver quelqu'un. Un jour. Pas ce soir."]), 3.5)
        G.combat.madness(30, 'Râteau de slow')


def _chenille():
    e = ETAT['ev']
    if e is None or not _fini_choix('chenille'):
        return
    G.joueur.dire("TCHOU TCHOUUU !", 2)
    G.JS['danse'] = True
    G.combat.madness(70, 'Rejoindre une chenille d\'EVG')
    G.apparence.ETAT['flow_bonus'] = G.apparence.ETAT.get('flow_bonus', 0) + .3
    e['qs'][0].dire("Toi ! T'es mon témoin maintenant ! C'est décidé !", 3)


def _connemara():
    if not _fini_choix('connemara'):
        return
    G.JS['danse'] = True
    G.joueur.dire("*hurle des paroles approximatives*", 2.5)
    G.combat.madness(40, 'Le tube des mariages')


def _jul():
    if not _fini_choix('jul'):
        return
    G.joueur.dire("EH DJ ! METS DU JUL !", 2)
    G.combat.madness(40, 'Réclamer du Jul')
    _dire_plus_tard(G.dj, rng.choice(["Non.", "Je t'ai entendu. La réponse est dans mes yeux. C'est non.",
                                     "Ok... *met du Jul* ...Je plaisante. Dehors."]), 1.2, 3)
