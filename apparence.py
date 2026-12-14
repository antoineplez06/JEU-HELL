# -*- coding: utf-8 -*-
"""
APPARENCE - ta dégaine, ton odeur, ton flow... et ce que les autres en pensent.

Tout part de l'appart étudiant (appart.py) : tu t'habilles avec ce que tu as (pas grand-chose),
tu prends une douche (ou pas), du parfum (ou trop), tu te brosses les dents (ou pas)...
Pendant la soirée ça évolue (sueur, clopes, vomi, pipi raté...).

Chaque archétype de PNJ te juge à sa façon : un hipster adore ta chemise de grand-père, un jeune cadre
méprise ton jogging, un teufeur se fiche que tu sentes la bière (il sent pire). Plus tu leur ressembles,
plus ils t'intègrent.
"""
import random

G = None
rng = random.Random()

# ------------------------------------------------------------------ garde-robe (pas chère)
# cle : (nom, style 0-4, tribus, morceau de look, petite phrase)
HAUTS = {
    'sweat_orange': ("Ton sweat orange de tous les jours", 1, ('etudiant',),
                     dict(tenue='sweat', haut='#e8772e', second='#c9611f'), "Confortable. Invisible. Toi."),
    'chemise_froissee': ("Chemise blanche froissée", 2, ('cadre', 'hipster'),
                         dict(tenue='polo', haut='#eeeae0', second='#d9d2c2'), "Le fer est cassé depuis 2023."),
    'chemise_hawai': ("Chemise hawaïenne de tonton", 2, ('touriste', 'hipster', 'teufeur'),
                      dict(tenue='hawai', haut='#2fa3a0', second='#ffd166'), "Elle a vu des choses à Palavas."),
    'tshirt_metal': ("T-shirt de groupe de métal (troué)", 1, ('teufeur', 'gothique', 'punk'),
                     dict(tenue='tshirt', haut='#1d1d22', second='#b8463a'), "Tu ne connais aucune de leurs chansons."),
    'polo_rose': ("Polo rose saumon col relevé", 3, ('cadre', 'influenceur'),
                  dict(tenue='polo', haut='#f19a9a', second='#ffffff'), "Le col relevé, c'est une attitude."),
    'chemise_carreaux': ("Chemise à carreaux du marché", 2, ('hipster', 'etudiant'),
                         dict(tenue='carreaux', haut='#a8402f', second='#2b2b30'), "Bûcheron de centre-ville."),
    'veste_cuir': ("Veste en simili-cuir qui gratte", 3, ('punk', 'gothique', 'teufeur'),
                   dict(tenue='cuir', haut='#24232a', second='#4a4a55'), "Elle sent le plastique chaud."),
    'costume_mariage': ("Le costume du mariage de ton cousin (trop grand)", 3, ('cadre',),
                        dict(tenue='costume', haut='#2c3346', second='#e9e6dc'), "Il y a encore des grains de riz."),
    'debardeur': ("Débardeur « gym » (tu n'y vas jamais)", 1, ('teufeur', 'influenceur'),
                  dict(tenue='tshirt', haut='#f2f0ea', second='#d9d6cc', manches='courtes'), "Les bras à l'air, la honte au cœur."),
    'pull_mamie': ("Pull tricoté par ta mamie (renne compris)", 1, ('hipster', 'mamie'),
                   dict(tenue='cardigan', haut='#b8463a', second='#efe3c8'), "Ironiquement stylé. Ou pas ironiquement."),
    # V28 : nouvelles pièces
    'doudoune': ("Doudoune « bibendum » (il fait 12°)", 2, ('etudiant', 'influenceur', 'teufeur'),
                 dict(tenue='doudoune', haut='#30457a', second='#24345c'), "Tu transpires déjà. Mais tu es iconique."),
    'bomber': ("Bomber kaki du surplus militaire", 3, ('teufeur', 'hipster', 'skateur', 'punk'),
               dict(tenue='bomber', haut='#3f4a34', second='#ff8a2a'), "La doublure orange, c'est pour qu'on te retrouve."),
    'veste_jean': ("Veste en jean de ton père (1994)", 2, ('hipster', 'punk', 'bobo', 'etudiant'),
                   dict(tenue='veste_jean', haut='#3f5f8a', second='#f2f0ea'), "Elle sent encore l'after-shave du siècle dernier."),
    'maillot_foot': ("Maillot de foot floqué « 10 »", 1, ('sportif', 'etudiant', 'teufeur'),
                     dict(tenue='maillot', haut='#2a5fb0', second='#f2f0f5', numero=10),
                     "Tu n'as pas touché un ballon depuis le collège."),
    # V20 : fringues à débloquer (programme.py)
    'veste_aube': ("La veste trouvée sur un banc (pas à toi)", 3, ('teufeur', 'hipster', 'punk'),
                   dict(tenue='cuir', haut='#6b4a32', second='#3a2a20'), "Elle n'est pas à toi. Elle te va très bien."),
    'tshirt_techno': ("T-shirt « Hard Techno Only »", 2, ('teufeur', 'punk', 'gothique'),
                      dict(tenue='tshirt', haut='#141418', second='#ff2a2a'), "150 BPM minimum, sinon tu dors."),
    'sweat_velours': ("Sweat « Le Velours » (cadeau de la boîte)", 3, ('etudiant', 'teufeur', 'influenceur'),
                      dict(tenue='sweat', haut='#5a1e3c', second='#ffd166'), "Momo te fait un petit signe de tête."),
}
A_DEBLOQUER = ('veste_aube', 'tshirt_techno', 'sweat_velours')      # visibles une fois débloquées


def disponible(k):
    if k not in A_DEBLOQUER:
        return True
    try:
        import programme
        return programme.debloque(k)
    except Exception:
        return False
BAS = {          # V28 : chaque bas a sa coupe (persos.rayon_membre / membre_mesh)
    'jean_troue': ("Jean troué (pas exprès)", 1, ('etudiant', 'punk'), dict(bas='#3c4a6e', coupe='troue'), ""),
    'jogging': ("Jogging gris « de sortie »", 0, ('teufeur', 'etudiant'), dict(bas='#7a7d86', coupe='jogging'), ""),
    'chino': ("Chino beige taché de sauce", 2, ('cadre', 'hipster'), dict(bas='#c9b48a', coupe='droit'), ""),
    'pantalon_costume': ("Pantalon de costume brillant aux genoux", 3, ('cadre',), dict(bas='#2c3346', coupe='pince'), ""),
    'short_bain': ("Short de bain (en décembre)", 0, ('touriste',), dict(bas='#2fa3a0', coupe='short'), ""),
    'jean_slim': ("Jean slim qui coupe la circulation", 2, ('hipster', 'influenceur'), dict(bas='#22283a', coupe='slim'), ""),
    'cargo': ("Cargo à 14 poches (toutes vides)", 1, ('teufeur', 'skateur', 'touriste'),
              dict(bas='#5a5a46', coupe='cargo'), ""),
    'baggy': ("Baggy XXL (tu marches dessus)", 1, ('skateur', 'teufeur'), dict(bas='#2f3550', coupe='large'), ""),
}
CHAUSSURES = {   # V28 : chaque paire a sa forme (persos.chaussure)
    'baskets_blanches': ("Baskets blanches (grises en vrai)", 2, ('etudiant', 'influenceur'),
                         dict(chaussures='#d9d6cc', pompes='basket'), ""),
    'claquettes': ("Claquettes-chaussettes", 0, ('teufeur', 'touriste'),
                   dict(chaussures='#2a2a36', pompes='claquette', chaussettes='#efedf2'), ""),
    'mocassins': ("Mocassins de papy", 2, ('cadre', 'hipster'), dict(chaussures='#6a4028', pompes='mocassin'), ""),
    'rangers': ("Rangers usées", 2, ('punk', 'gothique', 'teufeur'), dict(chaussures='#141418', pompes='rangers'), ""),
    'chaussures_ville': ("Chaussures de ville cirées au beurre", 3, ('cadre',),
                         dict(chaussures='#1c1c22', pompes='ville'), ""),
    'bottines': ("Bottines en faux daim (vrai prix)", 2, ('hipster', 'bobo', 'influenceur'),
                 dict(chaussures='#8a6040', pompes='bottine'), ""),
}
COIFFURES = {
    'decoiffe': ("Décoiffé « naturel »", 0, (), dict(coiffure='meches'), ""),
    'bonnet': ("Ton bonnet bleu (il cache tout)", 1, ('etudiant', 'teufeur'), dict(coiffure='bonnet'), ""),
    'gel': ("Gel « effet mouillé » (beaucoup trop)", 2, ('cadre', 'influenceur'), dict(coiffure='gomina'), ""),
    'casquette': ("Casquette à l'envers", 1, ('teufeur', 'etudiant'), dict(coiffure='casquette_inv'), ""),
    'chignon': ("Chignon d'artiste", 2, ('hipster',), dict(coiffure='chignon'), ""),
}
ACCESSOIRES = {
    'rien': ("Rien", 0, (), set(), ""),
    'lunettes_soleil': ("Lunettes de soleil (il fait nuit)", 1, ('influenceur', 'cadre'), {'lunettes_soleil'}, ""),
    'echarpe': ("Écharpe en soie de ta tante", 1, ('hipster',), {'echarpe'}, ""),
    'sac': ("Sacoche banane en bandoulière", 1, ('teufeur', 'touriste'), {'sac'}, ""),
    'noeud': ("Nœud papillon clipsable", 2, ('cadre', 'hipster'), {'noeud'}, ""),
}
CATEGORIES = [('haut', 'Haut', HAUTS), ('bas', 'Bas', BAS), ('chaussures', 'Chaussures', CHAUSSURES),
              ('coiffure', 'Coiffure', COIFFURES), ('acc', 'Accessoire', ACCESSOIRES)]
CATEGORIES_D = [(c, t) for c, n, t in CATEGORIES]

# ------------------------------------------------------------------ salle de bain & préparatifs
SOINS = {
    'douche': [('non', "Pas de douche (t'en as pris une mardi)"), ('froide', "Douche froide (le ballon est mort)"),
               ('chaude', "Douche chaude de 40 min (désolé le coloc)")],
    'dents': [('non', "Pas brossées"), ('oui', "Brossées"), ('bain', "Brossées + bain de bouche goût « glacier »")],
    'deo': [('non', "Pas de déo"), ('oui', "Un coup de déo"), ('axe', "Déo « Apocalypse Musk » (toute la bombe)")],
    'parfum': [('non', "Pas de parfum"), ('super', "Eau de toilette du supermarché"),
               ('coloc', "Le parfum de luxe de ton coloc (en douce)"), ('overdose', "Le parfum du coloc (12 pschitts)")],
    'rasage': [('non', "Barbe de 4 jours « négligée »"), ('oui', "Rasé de près (2 coupures)")],
    'repassage': [('non', "On repasse rien"), ('oui', "Repasser la chemise avec une poêle")],
}
PREPA = {
    'pates': "Manger des pâtes au beurre (ça éponge)",
    'apero': "Boire une bière tiède du frigo",
    'tirelire': "Casser la tirelire cochon",
    'clope_coloc': "Piquer 2 clopes au coloc",
    'miroir': "Se parler dans le miroir (« t'es un tigre »)",
}

# état courant
ETAT = dict(haut='sweat_orange', bas='jean_troue', chaussures='baskets_blanches', coiffure='bonnet', acc='rien',
            douche='non', dents='non', deo='non', parfum='non', rasage='non', repassage='non',
            prepa=set(), sueur=0.0, salete=0.0, haleine_clope=0.0, nuage=0.0, flow_bonus=0.0, brulure=False)


def init(g):
    global G
    G = g


# ------------------------------------------------------------------ calculs
def look_joueur(base):
    """renvoie le dictionnaire de look du perso (pour persos.py) selon ce qu'on a mis."""
    L = dict(base)
    L['acc'] = set()
    for cle, nom, table in CATEGORIES:
        item = table[ETAT[cle]]
        if cle == 'acc':
            L['acc'] |= set(item[3])
        else:
            L.update(item[3])
    if L.get('coiffure') != 'bonnet':
        L.pop('bonnet_col', None)
    if ETAT['rasage'] == 'non':
        L['acc'].add('barbe3')
    return L


def style():
    s = 0.0
    for cle, nom, table in CATEGORIES:
        s += table[ETAT[cle]][1]
    if ETAT['haut'] == 'chemise_froissee' and ETAT['repassage'] == 'oui' and not ETAT['brulure']:
        s += 2
    if ETAT['brulure']:
        s -= 1
    if ETAT['rasage'] == 'oui':
        s += 1
    s -= ETAT['salete'] * 3
    return max(0.0, min(10.0, s * .7))


def odeur():
    """-5 (infect) ... +5 (frais). 'nuage' = trop de parfum (ça pique les yeux)."""
    o = {'non': -2.0, 'froide': 1.5, 'chaude': 2.0}[ETAT['douche']]
    o += {'non': -.5, 'oui': 1.0, 'axe': 1.0}[ETAT['deo']]
    o += {'non': 0.0, 'super': .8, 'coloc': 1.8, 'overdose': .5}[ETAT['parfum']]
    o -= ETAT['sueur'] * 2.0 + ETAT['salete'] * 4.0
    o -= ETAT.get('odeur_malus', 0.0)                 # V15 : un « accident » aux toilettes...
    try:
        o -= 1.5 * G.corps.S['sueur']                 # V15 : il transpire (taz, danse, chaleur)
    except Exception:
        pass
    return max(-5.0, min(5.0, o))


def haleine():
    h = {'non': -1.5, 'oui': .5, 'bain': 1.5}[ETAT['dents']]
    h -= ETAT['haleine_clope'] * 1.5
    if 'pates' in ETAT['prepa']:
        h -= .2
    return max(-3.0, min(2.0, h))


def nuage():
    n = (1.0 if ETAT['deo'] == 'axe' else 0.0) + (1.0 if ETAT['parfum'] == 'overdose' else 0.0)
    return max(0.0, n - ETAT['sueur'] * .3)


def tribus():
    c = {}
    for cle, nom, table in CATEGORIES:
        for t in table[ETAT[cle]][2]:
            c[t] = c.get(t, 0) + 1
    return c


def flow():
    """confiance en soi (0-10) : look + odeur + préparation + ce qui s'est passé dans la soirée."""
    f = 3.0 + style() * .35 + odeur() * .35 + haleine() * .3
    if ETAT['douche'] == 'froide':
        f += .8
    if 'miroir' in ETAT['prepa']:
        f += 1.2
    f += ETAT['flow_bonus']
    return max(0.0, min(10.0, f))


NOMS_STYLE = [(0, "Sorti du lit"), (2, "Effort invisible"), (3.5, "Passable de nuit"), (5, "Propre sur lui"),
              (6.5, "Beau gosse de quartier"), (8, "Dangereusement sapé"), (9.5, "Icône de la mode (au Lidl)")]
NOMS_ODEUR = [(-5, "Poubelle tiède"), (-3, "Chien mouillé"), (-1.5, "Vestiaire de foot"), (-.3, "Neutre-ish"),
              (1, "Savon de Marseille"), (2.5, "Frais comme un gardon"), (4, "Pub pour un gel douche")]
NOMS_FLOW = [(0, "Escargot timide"), (2.5, "Mal assuré"), (4, "Ça peut le faire"), (5.5, "Confiant"),
             (7, "Le roi du trottoir"), (8.5, "Arrogance divine")]


def _nom(table, v):
    n = table[0][1]
    for seuil, nom in table:
        if v >= seuil:
            n = nom
    return n


def resume():
    s = "%s (%d/10)" % (_nom(NOMS_STYLE, style()), round(style()))
    o = _nom(NOMS_ODEUR, odeur())
    if nuage() >= 1:
        o += " + nuage toxique de parfum"
    if haleine() < -1:
        o += ", haleine de chacal"
    return s, o, _nom(NOMS_FLOW, flow())


# ------------------------------------------------------------------ ce que les PNJ en pensent
# affinités : quels archetypes aiment quoi (style compte plus ou moins, odeur tolérée ou pas)
GOUTS = {
    'hipster': dict(style=.6, odeur=.8, ivre=-.2, tribus=('hipster', 'etudiant')),
    'cadre': dict(style=1.2, odeur=1.0, ivre=-.5, tribus=('cadre', 'influenceur')),
    'etudiant': dict(style=.2, odeur=.4, ivre=.3, tribus=('etudiant', 'teufeur')),
    'teufeur': dict(style=-.2, odeur=.1, ivre=.6, tribus=('teufeur', 'punk', 'etudiant')),
    'influenceur': dict(style=1.4, odeur=.9, ivre=-.1, tribus=('influenceur', 'cadre')),
    'gothique': dict(style=.3, odeur=.3, ivre=.1, tribus=('gothique', 'punk')),
    'punk': dict(style=-.4, odeur=.0, ivre=.4, tribus=('punk', 'gothique', 'teufeur')),
    'touriste': dict(style=.3, odeur=.5, ivre=.2, tribus=('touriste',)),
    'mamie': dict(style=.5, odeur=1.2, ivre=-.8, tribus=('mamie', 'cadre')),
    'sportif': dict(style=.4, odeur=.9, ivre=-.3, tribus=('teufeur', 'influenceur')),
}


def regard(ind):
    """ce que ce PNJ pense de toi au premier coup d'oeil : -3 (dégoûté) ... +3 (fasciné)."""
    arch = ind.get('arch', 'etudiant')
    g = GOUTS.get(arch, dict(style=.5, odeur=.6, ivre=0.0, tribus=()))
    s = (style() - 4.0) * .35 * g['style']
    s += min(1.0, odeur()) * .45 * g['odeur'] if odeur() > 0 else odeur() * .45 * max(.15, g['odeur'])
    s -= nuage() * .6 * max(.3, g['odeur'])
    tr = tribus()
    s += sum(.7 for t in g['tribus'] if tr.get(t))
    try:
        e = G.soiree.IV.etat
    except Exception:
        e = 0
    s += (min(e, 6) - 2) * .15 * g['ivre']
    return max(-3.0, min(3.0, s))


def remarque(ind):
    """une petite remarque (moqueuse ou flatteuse) sur ta dégaine, selon qui te regarde."""
    r = regard(ind)
    arch = ind.get('arch', 'etudiant')
    o, n, h = odeur(), nuage(), haleine()
    if n >= 1 and rng.random() < .6:
        return rng.choice(["Ouh là... t'as pris un bain de parfum ? Mes yeux pleurent.",
                           "Tu sens comme un rayon Sephora qui aurait pris feu.",
                           "Recule un peu, ton parfum me fait tousser."])
    if o <= -2.5 and rng.random() < .7:
        return rng.choice(["Je dis ça gentiment mais... tu sens le chien qui a dormi sous la pluie.",
                           "C'est toi qui sens la soupe ou c'est le caniveau ?",
                           "Il y a une odeur de vestiaire ici. Ah non, c'est toi.",
                           "T'as un parfum original. « Fond de poubelle, édition limitée » ?"])
    if h <= -1.5 and rng.random() < .4:
        return rng.choice(["Parle-moi de côté s'il te plaît, ton haleine fait des dégâts.",
                           "T'as mangé un chacal mort au dîner ?"])
    if r >= 1.8:
        return {
            'hipster': "Ton look... c'est soit génial, soit un accident. J'adore.",
            'cadre': "Pas mal la tenue. Tu bosses dans quoi ? Non, laisse, je m'en fiche.",
            'influenceur': "Ok ton outfit est validé, on peut faire une story ensemble.",
            'teufeur': "T'as une dégaine de légende, frérot.",
            'mamie': "Comme tu es propre ! Ta mère doit être fière.",
        }.get(arch, "T'as fait un effort, ça se voit. Respect.")
    if r <= -1.5:
        return {
            'cadre': "Ah. Tu es... venu habillé comme ça. Exprès.",
            'influenceur': "Désolée mais là je peux pas être vue avec toi.",
            'hipster': "C'est pas du second degré, ça. C'est juste du premier degré raté.",
            'mamie': "Mon pauvre... tu n'as personne pour s'occuper de toi ?",
            'gothique': "Tu es trop... coloré. Ça me fait mal à l'âme.",
        }.get(arch, "Mmh. T'es sorti en catastrophe, toi.")
    return None


# ------------------------------------------------------------------ pendant la soirée
def maj(dt):
    j = G.joueur
    if G.JS.get('danse'):
        ETAT['sueur'] = min(2.0, ETAT['sueur'] + dt * .012)
    elif j.vit > 5:
        ETAT['sueur'] = min(2.0, ETAT['sueur'] + dt * .004)
    else:
        ETAT['sueur'] = max(0.0, ETAT['sueur'] - dt * .0015)
    ETAT['haleine_clope'] = max(0.0, ETAT['haleine_clope'] - dt * .002)


def a_fume():
    ETAT['haleine_clope'] = min(1.5, ETAT['haleine_clope'] + .12)


def sali(k):
    """vomi, pipi raté, chute dans une flaque..."""
    ETAT['salete'] = min(1.5, ETAT['salete'] + k)
