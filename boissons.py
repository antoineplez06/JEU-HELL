# -*- coding: utf-8 -*-
"""
BOISSONS - le catalogue du Pakpak (epicerie de nuit) et les modeles 3D des produits.

Les produits s'inspirent de ce qu'on trouve vraiment dans une epicerie de nuit,
avec des noms parodiques (Heinikan, Ricardo, Jack Danyel's...) et des degres
proches des vrais. La gamme Vody reprend la photo envoyee.

Chaque produit a un "dessin" : une forme de contenant (profil tourne pour les
canettes et bouteilles, boites pour le reste) + une liste de decors (bandes,
etiquette avant, embleme, lignes de texte, capsule...). Le meme dessin sert :
  - au modele 3D (rayons, main du joueur, objets lances) ;
  - a l'icone 2D du catalogue (dessinee avec PIL) -> le catalogue colle aux rayons.

L'abus d'alcool est dangereux pour la sante, a consommer avec moderation.
"""
import math
import numpy as np
from formes import MB, dark, mix, rgb
import formes as F

CATEGORIES = [
    ('bieres', 'Bières'),
    ('fortes', 'Bières fortes'),
    ('vody', 'Vody'),
    ('premix', 'Prémix & cocktails'),
    ('vins', 'Vins & bulles'),
    ('aperos', 'Apéritifs & liqueurs'),
    ('spiritueux', 'Spiritueux'),
    ('softs', 'Softs & café'),
    ('snacks', 'Snacks & divers'),
    ('nourriture', 'Nourriture'),
]


class Produit:
    def __init__(self, key, nom, cat, cl, degre, prix, forme, c1, c2='#f4f2f8', c3=None, desc='',
                 deco=None, cap=None, manger=False, special=None):
        self.key, self.nom, self.cat = key, nom, cat
        self.cl, self.degre, self.prix = cl, degre, prix
        self.forme, self.c1, self.c2 = forme, c1, c2
        self.c3 = c3 or '#%02x%02x%02x' % tuple(int(v * 255) for v in dark(c1, .7))
        self.desc = desc
        self.deco = deco
        self.cap = cap
        self.manger = manger
        self.special = special

    @property
    def alcool(self):
        return self.degre > 0.05

    def grammes(self, cl=None):
        """grammes d'alcool pur dans cl centilitres (densite de l'ethanol : 0,8)."""
        cl = self.cl if cl is None else cl
        return cl * 10 * self.degre / 100 * .8

    def gorgee_cl(self):
        if self.manger:
            return self.cl / 4
        if self.degre >= 30:
            return 4.0
        if self.degre >= 15:
            return 6.0
        if self.cl >= 70:
            return 12.0
        return max(5.0, self.cl / 5)

    def label(self):
        if self.manger or self.special:
            return self.nom
        return '%s  ·  %g cl  ·  %s%%' % (self.nom, self.cl, ('%g' % self.degre).replace('.', ','))


P = Produit
OR = '#e0b44c'
BL = '#f6f3ea'
NO = '#1c1b24'
VERT_B = '#2f6a3a'      # verre vert biere
BRUN = '#6a3a1a'        # verre brun
CLAIR = '#e6eedf'       # verre clair (+ biere blonde)
BLONDE = '#f2d27a'

# decors : ('b', f0, f1, col) bande  /  ('e', f0, f1, col) etiquette avant  /  ('d'|'s'|'l'|'t'|'h'|'r', f, taille, col)
# embleme avant (disque, etoile, losange, triangle, hexagone, anneau)  /  ('w', f, largeur, col, n) lignes de texte
# ('x', f0, f1, col) bande diagonale avant  /  ('v', f0, f1, col) bande verticale avant  /  ('o', col) collerette
# ('c',) quartier de citron  /  ('m', col) sombrero  /  ('p', f, col) trois pois
PRODUITS = [
    # ============================= BIERES =============================
    P('blonde', 'Kronenbräu', 'bieres', 33, 4.2, 1.90, 'canette', BL, '#d6262f', '#1f3f8f',
      'La blonde des soirées sans budget. En promo, évidemment.',
      [('b', .28, .6, '#d6262f'), ('d', .44, .55, OR), ('w', .44, .5, BL, 1), ('b', .66, .7, '#1f3f8f')]),
    P('heinikan', 'Heinikan', 'bieres', 33, 5.0, 2.80, 'bouteille33', VERT_B, BL, '#d6262f',
      'Bouteille verte, étoile rouge. Le classique de toutes les soirées.',
      [('e', .2, .48, BL), ('s', .38, .4, '#d6262f'), ('w', .27, .7, '#2f6a3a', 2), ('e', .6, .66, BL)], cap='#2f6a3a'),
    P('heinikan50', 'Heinikan (50 cl)', 'bieres', 50, 5.0, 3.50, 'canette50', '#2f7a3a', BL, '#d6262f',
      'La même, en plus grand. Pour ceux qui ont soif.',
      [('b', .3, .58, BL), ('s', .48, .3, '#d6262f'), ('w', .38, .55, '#2f6a3a', 2), ('b', .62, .66, '#c0c4cc')]),
    P('blanche', '1666 Blanche', 'bieres', 33, 5.0, 2.90, 'bouteille33', '#cfe0f0', '#2f5fae', BL,
      'Bière blanche aux notes d\'agrumes. Bleue comme un lundi.',
      [('e', .18, .5, '#2f5fae'), ('r', .38, .45, BL), ('w', .25, .6, BL, 1), ('o', '#2f5fae')], cap='#2f5fae'),
    P('desperados', 'Desperadoss', 'bieres', 33, 5.9, 3.20, 'bouteille33', '#d9e6c8', BL, '#c82a2a',
      'Bière aromatisée tequila. Le choix des désespérés.',
      [('e', .2, .5, BL), ('d', .4, .45, '#c82a2a'), ('w', .27, .7, NO, 2), ('o', '#2f8f4f')], cap='#2f8f4f'),
    P('corona', 'Coronna Extra', 'bieres', 35.5, 4.5, 3.40, 'bouteille33', BLONDE, BL, '#1f4fa8',
      'Avec son quartier de citron coincé dans le goulot.',
      [('e', .22, .5, BL), ('t', .4, .4, OR), ('w', .28, .7, '#1f4fa8', 2), ('c',)], cap='#e6e6ea'),
    P('leffe', 'Laffe Blonde', 'bieres', 33, 6.6, 3.20, 'bouteille33_trapue', BRUN, '#efe3c8', '#a8183a',
      'Bière d\'abbaye. L\'abbé n\'est pas au courant.',
      [('e', .16, .5, '#efe3c8'), ('h', .36, .5, '#a8183a'), ('d', .36, .25, OR), ('o', OR)], cap=OR),
    P('grimbergen', 'Grimbergé Double', 'bieres', 33, 6.5, 3.30, 'bouteille33_trapue', BRUN, '#5a1220', OR,
      'Le phénix renaît de ses cendres. Toi, demain matin, moins sûr.',
      [('e', .16, .5, '#5a1220'), ('s', .36, .45, OR), ('w', .22, .6, OR, 1), ('o', '#5a1220')], cap=OR),
    P('stella', 'Stela Artoise (25 cl)', 'bieres', 25, 5.2, 2.40, 'bouteille25', '#3f6a3a', BL, '#c82a2a',
      'La petite blonde belge qui se boit en trois gorgées.',
      [('e', .18, .52, BL), ('l', .36, .45, '#c82a2a'), ('w', .25, .5, OR, 1), ('o', OR)], cap='#c82a2a'),
    P('pelforth', 'Pelfort Brune', 'bieres', 33, 5.8, 2.90, 'bouteille33', '#4a2414', '#c82a2a', OR,
      'Une brune au goût caramel, avec un pélican dessus.',
      [('e', .2, .5, '#c82a2a'), ('d', .38, .42, OR), ('w', .27, .6, BL, 1)], cap=OR),
    P('skol', 'Skøl Lemon Vodka', 'bieres', 33, 6.0, 3.20, 'bouteille33', CLAIR, '#ffd23a', NO,
      'Bière aromatisée citron-vodka. Vikings du dimanche.',
      [('e', .2, .5, '#ffd23a'), ('t', .38, .45, NO), ('w', .26, .6, NO, 2)], cap='#ffd23a'),
    P('ipa', 'Brew Dogue Punk IPA', 'bieres', 33, 5.4, 3.60, 'canette', '#2aa7d8', BL, NO,
      'IPA anarchiste. Elle a des tatouages.',
      [('x', .25, .55, BL), ('w', .65, .6, NO, 2), ('b', .14, .18, NO)]),
    P('cidre', 'Cidre Breizh Brut', 'bieres', 33, 4.5, 3.10, 'bouteille33', '#2f4a1a', '#ff8a2a', BL,
      'De la pomme bretonne qui pétille.',
      [('e', .2, .5, '#ff8a2a'), ('h', .38, .42, BL), ('w', .25, .6, '#2f4a1a', 1)], cap='#ff8a2a'),
    P('panache', 'Panaché Twist', 'bieres', 33, 0.9, 1.70, 'canette', '#ffe36a', '#3fb7a0', BL,
      'Presque de la limonade. Presque.',
      [('b', .3, .55, '#3fb7a0'), ('p', .43, BL), ('b', .62, .66, '#ff8a2a')]),
    P('sansalc', 'Heinikan 0.0', 'bieres', 33, 0.0, 2.20, 'canette', '#2f7a3a', '#3fa7e8', BL,
      '0,0 %. Le goût sans les regrets.',
      [('b', .3, .6, '#3fa7e8'), ('s', .46, .45, '#d6262f'), ('w', .36, .55, BL, 1)]),
    # ============================= BIERES FORTES =============================
    P('costaude', 'Bavarossa 8.6 Original', 'fortes', 50, 7.9, 2.90, 'canette50', '#d2d5de', '#c82a2a', NO,
      'La reine des bancs publics. 8.6 sur la canette, 7,9 % dedans.',
      [('b', .25, .62, '#c82a2a'), ('w', .42, .6, BL, 2), ('d', .52, .3, BL), ('b', .68, .72, NO)]),
    P('bavarossa_red', 'Bavarossa 8.6 Red', 'fortes', 50, 7.9, 3.10, 'canette50', '#7a1020', OR, NO,
      'La même en rouge foncé. Plus de caractère, dit-on.',
      [('b', .3, .58, NO), ('w', .44, .55, OR, 2), ('b', .64, .68, OR)]),
    P('maximatrix', 'Amstertam Maximatrix', 'fortes', 50, 11.6, 3.40, 'canette50', NO, '#d6262f', OR,
      '11,6 %. Le nom dit tout. Ta soirée aussi.',
      [('x', .3, .6, '#d6262f'), ('w', .7, .55, OR, 2), ('b', .18, .22, OR)]),
    P('navigator', 'Amstertam Navigatør', 'fortes', 50, 8.4, 3.30, 'canette50', '#1a2a5a', OR, BL,
      'Pour naviguer entre deux trottoirs.',
      [('b', .35, .55, OR), ('l', .45, .35, '#1a2a5a'), ('w', .66, .5, BL, 2)]),
    P('tenants', 'Tenant\'s Super', 'fortes', 50, 9.0, 3.40, 'canette50', BL, '#c82a2a', OR,
      'Un grand T rouge, un grand tournis.',
      [('v', .3, .7, '#c82a2a'), ('b', .22, .26, OR), ('w', .76, .5, '#c82a2a', 1)]),
    P('faxo', 'Faxø Strong 10 %', 'fortes', 50, 10.0, 3.50, 'canette50', '#b8bcc8', '#c82a2a', NO,
      'Viking en canette. Le casque à cornes est offert (dans ta tête).',
      [('b', .3, .5, '#c82a2a'), ('t', .4, .4, BL), ('w', .6, .6, NO, 2)]),
    P('kasteel', 'Kastelle Triple', 'fortes', 33, 11.0, 4.20, 'bouteille33_trapue', '#1a1410', OR, '#5a1220',
      'Triple belge, 11 %. Un château fort dans une bouteille.',
      [('e', .16, .52, OR), ('h', .34, .45, '#5a1220'), ('w', .22, .55, NO, 1), ('o', OR)], cap=OR),
    P('delirium', 'Délire Tremblant', 'fortes', 33, 8.5, 4.50, 'bouteille33', '#f2f0ea', '#2f6fc8', '#ff8fc0',
      'La bouteille blanche avec l\'éléphant rose. Tu le verras bientôt en vrai.',
      [('e', .18, .52, '#2f6fc8'), ('d', .36, .4, '#ff8fc0'), ('o', '#2f6fc8')], cap='#2f6fc8'),
    P('trolls', 'La Cuvée du Troll', 'fortes', 33, 7.0, 3.90, 'bouteille33_trapue', BRUN, '#8fd14f', '#5a2a1a',
      'Brassée par un troll. Il a l\'air sympa sur l\'étiquette.',
      [('e', .16, .5, '#8fd14f'), ('d', .34, .45, '#5a2a1a'), ('w', .22, .55, '#5a2a1a', 1)], cap='#8fd14f'),
    # ============================= VODY =============================
    P('vody_lemon', 'Vody Lemon', 'vody', 33, 5.5, 2.50, 'canette_slim', '#f7e04a', '#f2b632', '#7a9a2a',
      'Citron pétillant + vodka. Le jaune du frigo.',
      [('b', .3, .58, '#f2b632'), ('d', .44, .55, BL), ('d', .44, .35, '#f7e04a'), ('w', .7, .55, '#7a9a2a', 1)]),
    P('vody_fruity', 'Vody Fruity Fun', 'vody', 33, 5.5, 2.50, 'canette_slim', '#ff5f8f', '#ff9a3a', '#ffd166',
      'Fruits rouges et bonne humeur garantie.',
      [('x', .3, .58, '#ff9a3a'), ('s', .46, .45, '#ffd166'), ('w', .72, .55, BL, 1)]),
    P('vody_peche', 'Vody Iced-Tea Pêche', 'vody', 33, 7.0, 2.80, 'canette_slim', '#ff9a3a', '#3a1a2a', '#ffd166',
      'Thé glacé pêche + vodka. Trop facile à boire.',
      [('b', .32, .6, '#3a1a2a'), ('d', .46, .5, '#ffd166'), ('w', .72, .55, '#3a1a2a', 1)]),
    P('vody_rouge', 'Vody Fruits Rouges', 'vody', 33, 7.0, 2.80, 'canette_slim', '#e8436a', '#3a1a2a', '#8fd14f',
      'La rose du bas du frigo.',
      [('b', .32, .6, '#3a1a2a'), ('p', .46, '#e8436a'), ('l', .7, .35, '#8fd14f')]),
    P('vody_mojito', 'Vody Mojito', 'vody', 33, 6.0, 2.70, 'canette_slim', '#8fe36a', '#2f8f4f', BL,
      'Menthe, citron vert, et vodka.',
      [('v', .25, .65, '#2f8f4f'), ('d', .45, .35, BL), ('w', .76, .5, '#2f8f4f', 1)]),
    P('vody_passion', 'Vody Passion', 'vody', 33, 6.0, 2.70, 'canette_slim', '#ffb03a', '#b8327a', '#ffd166',
      'Fruit de la passion. Passion tout court.',
      [('x', .28, .6, '#b8327a'), ('h', .46, .42, '#ffd166'), ('w', .74, .5, '#b8327a', 1)]),
    P('vody_tropical', 'Vody Mix Tropical (70 cl)', 'vody', 70, 18.0, 8.50, 'bouteille_pet', '#3fd0b0', '#ffd166',
      '#ff5f8f', 'La grande bouteille. À partager (normalement).',
      [('e', .2, .55, '#ffd166'), ('s', .38, .45, '#ff5f8f'), ('w', .26, .6, '#1a5a4a', 2)], cap='#ff5f8f'),
    P('vody_18', 'Vody Strong 18 %', 'vody', 33, 18.0, 3.90, 'canette_slim', '#5a2a8a', '#ff5fd0', '#ffd166',
      'La violette. 18 %. Une canette = quasiment quatre bières.',
      [('b', .28, .6, NO), ('t', .44, .5, '#ff5fd0'), ('w', .72, .55, '#ffd166', 2), ('b', .14, .17, '#ff5fd0')]),
    P('vody_22', 'Vody Black 22 %', 'vody', 33, 22.0, 4.50, 'canette_slim', NO, '#d6262f', OR,
      'La noire. 22 %. Le gérant fait le signe de croix quand tu la prends.',
      [('x', .26, .62, '#d6262f'), ('s', .45, .42, OR), ('w', .74, .55, OR, 2), ('b', .12, .15, OR)]),
    # ============================= PREMIX =============================
    P('smirnoff_ice', 'Smirnov Ice', 'premix', 27.5, 4.0, 3.20, 'bouteille33', CLAIR, '#d6262f', '#c0c4cc',
      'Vodka citronnée en bouteille. L\'apéro de 2004.',
      [('e', .2, .52, '#c0c4cc'), ('b', .36, .42, '#d6262f'), ('w', .27, .55, NO, 1), ('o', '#d6262f')], cap='#c0c4cc'),
    P('eristoff_ice', 'Eristov Ice', 'premix', 27.5, 4.0, 3.10, 'bouteille33', '#dfe6ee', NO, '#2f6fc8',
      'Avec un loup sur l\'étiquette. Ouh-ouh.',
      [('e', .2, .52, NO), ('t', .38, .45, '#2f6fc8'), ('w', .27, .6, BL, 1)], cap=NO),
    P('fruits_vin', 'Fruits & Vin Pamplemousse', 'premix', 75, 6.0, 4.90, 'provence', '#ff9aa8', '#ffd23a', '#ff5f3a',
      'La boisson officielle des apéros de juin.',
      [('e', .16, .48, '#ffd23a'), ('d', .32, .42, '#ff5f3a'), ('w', .22, .6, '#ff5f3a', 2)], cap='#ffd23a'),
    P('spritz', 'Apéroll Spritz (prêt-à-boire)', 'premix', 25, 9.0, 3.40, 'canette25', '#ff7a1a', BL, '#2f8f4f',
      'Orange fluo. Comme les vacances, en canette.',
      [('b', .3, .6, BL), ('d', .45, .5, '#ff7a1a'), ('w', .7, .5, BL, 1)]),
    P('jack_cola', 'Jock & Cola', 'premix', 33, 5.0, 3.40, 'canette', NO, BL, '#c82a2a',
      'Whisky-cola en canette. Deux en un, comme un shampoing.',
      [('b', .32, .6, BL), ('w', .44, .6, NO, 3), ('b', .66, .69, '#c82a2a')]),
    P('malibu_cola', 'Malibou Cola', 'premix', 25, 5.0, 3.20, 'canette25', BL, '#ff5f3a', '#2f8f4f',
      'Coco + cola. La plage dans ta main gauche.',
      [('b', .28, .45, '#ff5f3a'), ('t', .52, .45, '#2f8f4f'), ('w', .72, .5, NO, 1)]),
    P('gin_tonic', 'Gordan\'s Gin Tonic', 'premix', 25, 5.0, 3.40, 'canette25', BL, '#ffd23a', '#2f8f4f',
      'Chic, mais en canette.',
      [('b', .3, .58, '#2f8f4f'), ('d', .44, .4, '#ffd23a'), ('w', .7, .5, '#2f8f4f', 1)]),
    P('mojito', 'Bacardo Mojito', 'premix', 25, 5.0, 3.20, 'canette25', '#8fe36a', BL, NO,
      'Mojito en canette. La chauve-souris est offerte.',
      [('b', .3, .58, BL), ('t', .44, .45, NO), ('w', .7, .5, '#2f8f4f', 1)]),
    P('sangria', 'Sangria Don Simone', 'premix', 100, 7.0, 3.90, 'brique', '#a8183a', '#ffd23a', '#2f8f4f',
      'Un litre de fête espagnole en brique.',
      [('e', .3, .62, '#ffd23a'), ('d', .46, .5, '#a8183a'), ('w', .76, .7, BL, 1)]),
    P('mike_ice', 'Kronenbräu Rosé Litchi', 'premix', 33, 3.0, 2.60, 'canette_slim', '#ffb6c8', '#d6262f', BL,
      'Bière rosée au litchi. Ça existe vraiment (presque).',
      [('b', .3, .58, BL), ('d', .44, .45, '#d6262f'), ('w', .7, .5, '#d6262f', 1)]),
    # ============================= VINS =============================
    P('carton', 'Grand Carton Rouge (1 L)', 'vins', 100, 11.0, 3.50, 'brique', '#6a1028', '#efe3c8', OR,
      'Grand cru de la brique. Millésime : cette semaine.',
      [('e', .3, .66, '#efe3c8'), ('h', .48, .4, '#6a1028'), ('w', .74, .7, OR, 1)]),
    P('cubi', 'Cubi Rosé Fraîcheur (3 L)', 'vins', 300, 11.5, 15.90, 'cubi', '#ffb6c8', BL, '#d6262f',
      'Trois litres de rosé avec un robinet. Le cubi, c\'est la vie.',
      [('e', .25, .7, BL), ('d', .48, .35, '#ff8fb0'), ('w', .3, .7, '#d6262f', 2)]),
    P('rhone', 'Côtes-du-Rhône Les Copains', 'vins', 75, 13.5, 7.90, 'bouteille75', '#2a0c18', '#efe3c8', '#7a1028',
      'Notes de fruits noirs et de mauvaises idées.',
      [('e', .14, .45, '#efe3c8'), ('w', .3, .65, '#7a1028', 3), ('o', '#7a1028')]),
    P('bordeaux', 'Château Lafitte-Pas-Cher', 'vins', 75, 13.0, 9.90, 'bouteille75', '#1a0a12', BL, OR,
      'Un grand château, un petit prix. Cherchez l\'erreur.',
      [('e', .14, .45, BL), ('t', .34, .4, OR), ('w', .22, .6, NO, 2), ('o', OR)]),
    P('rose', 'Rosé Pétale de Provence', 'vins', 75, 12.5, 8.50, 'provence', '#ffb6c8', BL, '#d98aa0',
      'Rosé de Provence (de loin). Bouteille qui fait des courbes.',
      [('e', .14, .38, BL), ('d', .26, .35, '#d98aa0'), ('o', '#e8e2f0')]),
    P('muscadet', 'Muscadet Sèvre-et-Moins', 'vins', 75, 12.0, 6.90, 'bourgogne', '#c8c870', '#efe3c8', '#2f5fae',
      'Blanc sec, copains en option.',
      [('e', .14, .42, '#efe3c8'), ('l', .3, .35, '#2f5fae'), ('w', .2, .6, '#2f5fae', 1), ('o', '#2f5fae')]),
    P('mousseux', 'Kritaire Brut de Brut', 'vins', 75, 11.0, 7.90, 'champagne', '#1a2a1a', OR, NO,
      'Ça pétille, c\'est déjà ça.',
      [('e', .14, .4, OR), ('w', .26, .6, NO, 2), ('o', OR)]),
    P('champagne', 'Moëtte & Chaudron Brut', 'vins', 75, 12.0, 39.90, 'champagne', '#101810', BL, OR,
      'Pour fêter un truc. N\'importe quoi. Vraiment n\'importe quoi.',
      [('e', .14, .38, BL), ('d', .26, .35, '#c82a2a'), ('w', .2, .55, OR, 1), ('o', OR)]),
    P('lambrusco', 'Lambrusco Rosso Amabile', 'vins', 75, 8.0, 5.90, 'bouteille75', '#2a0c18', '#d6262f', BL,
      'Rouge pétillant italien. Sucré comme une sérénade.',
      [('e', .14, .42, BL), ('b', .28, .32, '#d6262f'), ('w', .2, .6, '#2f8f4f', 1), ('o', '#d6262f')]),
    # ============================= APERITIFS & LIQUEURS =============================
    P('pastis', 'Ricardo', 'aperos', 70, 45.0, 24.90, 'bouteille70', '#e8d870', '#ffd23a', '#2f5fae',
      'Un jaune, sans eau. Courageux.',
      [('e', .16, .52, '#2f5fae'), ('d', .34, .45, '#ffd23a'), ('b', .34, .36, '#d6262f'), ('w', .2, .6, BL, 1)],
      cap='#2f5fae'),
    P('pastis_mini', 'Ricardo (20 cl)', 'aperos', 20, 45.0, 8.90, 'mignonnette', '#e8d870', '#ffd23a', '#2f5fae',
      'La version de poche.',
      [('e', .16, .52, '#2f5fae'), ('d', .34, .45, '#ffd23a'), ('w', .2, .6, BL, 1)], cap='#2f5fae'),
    P('pastis52', 'Pastis 52', 'aperos', 70, 45.0, 22.90, 'bouteille70', '#e8d870', '#ffd23a', '#d6262f',
      'Un de plus que l\'autre. Logique.',
      [('e', .16, .52, '#ffd23a'), ('d', .34, .42, '#d6262f'), ('w', .22, .6, '#2f5fae', 2)], cap='#ffd23a'),
    P('vermouth', 'Martino Rosso', 'aperos', 75, 14.4, 12.90, 'bouteille_haute', '#8a1020', BL, '#d6262f',
      'L\'apéro des gens qui ont un salon.',
      [('e', .2, .5, BL), ('b', .34, .38, '#d6262f'), ('w', .26, .55, NO, 2)], cap='#d6262f'),
    P('menthe', 'Got 27', 'aperos', 70, 17.9, 17.90, 'carree', '#2fd07a', BL, '#2f8f4f',
      'Verte. Très verte. Trop verte.',
      [('e', .2, .55, BL), ('d', .4, .4, '#2f8f4f'), ('w', .26, .6, '#2f8f4f', 1)], cap=BL),
    P('cerf', 'Jägermaster', 'aperos', 70, 35.0, 24.90, 'carree', '#1a3a1a', '#ff8a2a', NO,
      'Liqueur aux 56 herbes. Le cerf te regarde.',
      [('e', .22, .6, '#ff8a2a'), ('r', .42, .45, NO), ('t', .42, .3, NO), ('w', .27, .6, NO, 1)], cap='#ff8a2a'),
    P('irlande', 'Beilis Irish Cream', 'aperos', 70, 17.0, 18.90, 'bouteille70', '#3a2418', '#efe3c8', '#a8183a',
      'Douce. Traîtresse. Comme une tante irlandaise.',
      [('e', .18, .55, '#efe3c8'), ('b', .4, .42, '#a8183a'), ('w', .25, .6, '#3a2418', 2)], cap='#3a2418'),
    P('coco', 'Malibou Coco', 'aperos', 70, 21.0, 17.90, 'bouteille70', BL, '#ff8a2a', NO,
      'Blanche comme une noix de coco, avec un coucher de soleil dessus.',
      [('d', .42, .55, '#ff8a2a'), ('t', .4, .35, NO), ('w', .22, .6, NO, 2)], cap=NO),
    P('porto', 'Porto Crouz Tawny', 'aperos', 75, 19.0, 12.90, 'bouteille75', '#2a0c08', NO, OR,
      'Comme chez mamie, en plus fort.',
      [('e', .14, .45, NO), ('h', .3, .35, OR), ('w', .2, .6, OR, 1), ('o', NO)]),
    P('suze', 'Suzette Gentiane', 'aperos', 70, 15.0, 15.90, 'bouteille70', '#f2d23a', BL, '#2f5fae',
      'Jaune et amère. L\'apéritif des grands-pères.',
      [('e', .18, .52, BL), ('l', .35, .4, '#2f5fae'), ('w', .24, .6, '#2f5fae', 1)], cap='#2f5fae'),
    P('pikon', 'Pikon Bière', 'aperos', 70, 18.0, 14.90, 'bouteille70', '#a8541a', BL, '#d6262f',
      'Un trait dans la bière, et la bière devient dangereuse.',
      [('e', .18, .52, BL), ('d', .35, .4, '#d6262f'), ('w', .24, .6, NO, 2)], cap='#d6262f'),
    # ============================= SPIRITUEUX =============================
    P('vodka', 'Poliakoff Vodka', 'spiritueux', 70, 37.5, 15.90, 'bouteille_haute', '#e6eef8', '#d6262f', BL,
      'La vodka des fins de mois.',
      [('e', .2, .5, BL), ('b', .3, .36, '#d6262f'), ('w', .42, .55, NO, 1)], cap='#d6262f'),
    P('vodka_flasque', 'Poliakoff (flasque 20 cl)', 'spiritueux', 20, 37.5, 6.90, 'flasque', '#e6eef8', '#d6262f', BL,
      'Se glisse dans une poche. Hmm.',
      [('e', .25, .65, BL), ('b', .4, .46, '#d6262f')], cap='#d6262f'),
    P('smirnoff', 'Smirnov Red Label', 'spiritueux', 70, 37.5, 21.90, 'bouteille_haute', '#e6eef8', '#d6262f', OR,
      'Étiquette rouge, aigle doré, mal de crâne gris.',
      [('e', .18, .52, '#d6262f'), ('s', .36, .35, OR), ('w', .24, .55, BL, 2)], cap='#d6262f'),
    P('vodka_premium', 'Absolüt Vodka', 'spiritueux', 70, 40.0, 24.90, 'apothicaire', '#dfeaf6', '#2f5fae', BL,
      'Bouteille de pharmacien, écriture bleue. Très design.',
      [('w', .42, .6, '#2f5fae', 3), ('d', .65, .25, '#2f5fae')], cap='#c0c4cc'),
    P('greygoose', 'Givre Blanc Vodka', 'spiritueux', 70, 40.0, 44.90, 'givree', '#e4ebf3', '#1f4fa8', '#c8d2de',
      'Verre givré, bouchon bleu, cristal de glace. Pour frimer au carré VIP.',
      [('b', .76, .87, '#1f4fa8'), ('b', .875, .885, '#c0c4cc'), ('x', .06, .17, '#d4dee9'),
       ('k', .46, .42, '#3f6fc8'), ('d', .46, .1, '#e4ebf3'), ('w', .27, .55, '#1f4fa8', 2), ('w', .2, .3, '#7d8fa8', 1)],
      cap='#2f5fae'),
    P('whisky', 'Label 6 Scotch', 'spiritueux', 70, 40.0, 17.90, 'bouteille70', '#b8641a', NO, '#d6262f',
      'Écossais, d\'après l\'étiquette.',
      [('e', .18, .5, NO), ('b', .34, .38, '#d6262f'), ('w', .24, .6, OR, 2)], cap=NO),
    P('ballantines', 'Balantyne\'s Finest', 'spiritueux', 70, 40.0, 21.90, 'carree', '#b8641a', '#d6262f', BL,
      'Bouteille carrée, blason rouge. Fine, comme son nom l\'indique.',
      [('e', .2, .55, BL), ('h', .4, .4, '#d6262f'), ('w', .27, .6, NO, 1)], cap='#d6262f'),
    P('bourbon', 'Jack Danyel\'s n°8', 'spiritueux', 70, 40.0, 32.90, 'carree', '#8a4a1a', NO, BL,
      'Old n°8. Un de plus que l\'original, donc meilleur.',
      [('e', .2, .58, NO), ('r', .42, .35, BL), ('w', .27, .6, BL, 2)], cap=NO),
    P('jameson', 'Jamesonn Irish', 'spiritueux', 70, 40.0, 28.90, 'bouteille70', '#2f5a2a', '#efe3c8', '#2f6a2a',
      'Irlandais, triple distillé, simple à boire.',
      [('e', .18, .52, '#efe3c8'), ('d', .36, .35, '#2f6a2a'), ('w', .24, .6, '#2f6a2a', 2)], cap='#2f6a2a'),
    P('rhum_blanc', 'Bacardo Carta Blanca', 'spiritueux', 70, 37.5, 18.90, 'bouteille70', '#eef2f6', BL, '#d6262f',
      'Pour les mojitos (ou pas).',
      [('e', .2, .55, BL), ('t', .38, .4, NO), ('b', .26, .28, '#d6262f'), ('w', .48, .5, NO, 1)], cap=NO),
    P('rhum_ambre', 'Capitaine Morgane Spiced', 'spiritueux', 70, 35.0, 21.90, 'bouteille70', '#a8541a', '#efe3c8',
      '#d6262f', 'Le rhum des pirates du dimanche.',
      [('e', .18, .55, '#efe3c8'), ('d', .38, .4, '#d6262f'), ('w', .24, .6, NO, 2)], cap=NO),
    P('havana', 'Havanna Club 3 ans', 'spiritueux', 70, 40.0, 23.90, 'bouteille70', '#f2e6c0', '#d6262f', OR,
      'Cubain, trois ans d\'âge. Plus âgé que ta dernière relation.',
      [('e', .18, .52, '#d6262f'), ('d', .36, .38, OR), ('w', .24, .6, BL, 1)], cap=OR),
    P('gin', 'Gordan\'s London Dry', 'spiritueux', 70, 37.5, 21.90, 'bouteille_haute', '#4a8a3a', '#ffd23a', '#d6262f',
      'Gin à la tête de sanglier.',
      [('e', .18, .5, '#ffd23a'), ('d', .32, .35, '#d6262f'), ('w', .24, .55, NO, 2)], cap='#d6262f'),
    P('bombay', 'Bombai Saphir', 'spiritueux', 70, 40.0, 29.90, 'plate', '#2f6fd8', BL, OR,
      'Bleu saphir. La bouteille la plus jolie du magasin.',
      [('e', .2, .55, BL), ('l', .38, .4, '#2f6fd8'), ('w', .26, .6, OR, 1)], cap='#c0c4cc'),
    P('tequila', 'Tequila Sierro Silver', 'spiritueux', 70, 38.0, 24.90, 'bouteille70', '#eef2f6', '#d6262f', '#ffd23a',
      'Le bouchon est un sombrero. Sel, citron, regrets.',
      [('e', .18, .52, '#d6262f'), ('t', .36, .4, '#ffd23a'), ('w', .24, .6, BL, 1), ('m', '#d6262f')]),
    P('absinthe', 'Absinthe La Fée Verte', 'spiritueux', 50, 68.0, 34.90, 'bouteille70', '#5fe36a', NO, OR,
      '68 %. Les fées existent, tu vas voir.',
      [('e', .18, .52, NO), ('s', .36, .4, OR), ('w', .24, .6, '#5fe36a', 1)], cap=NO),
    P('calva', 'Calvados Pays d\'Auge', 'spiritueux', 70, 40.0, 26.90, 'bourgogne', '#c88a3a', '#2f6a2a', OR,
      'La pomme, mais en beaucoup trop.',
      [('e', .14, .42, '#efe3c8'), ('d', .28, .3, '#2f6a2a'), ('o', '#2f6a2a')]),
    # ============================= SOFTS =============================
    P('cafe', 'Café (machine)', 'softs', 20, 0.0, 1.50, 'gobelet', '#f6f2ea', '#a0663a', '#3a2a30',
      'Le videur adore.', [('b', .3, .6, '#a0663a')]),
    P('eau', 'Cristaline (50 cl)', 'softs', 50, 0.0, 0.90, 'bouteille_eau', '#d6ecff', '#2f7fd8', BL,
      'Bois de l\'eau entre deux verres. Sérieusement.',
      [('b', .32, .52, '#2f7fd8'), ('w', .42, .6, BL, 1)], cap='#2f7fd8'),
    P('cola', 'Coca-Colo', 'softs', 33, 0.0, 1.80, 'canette', '#d6262f', BL, '#d6262f',
      'Du sucre et des bulles. Recette secrète (du sucre).',
      [('x', .38, .46, BL), ('w', .56, .6, BL, 1)]),
    P('cola_zero', 'Coca-Colo Zéro', 'softs', 33, 0.0, 1.80, 'canette', NO, '#d6262f', BL,
      'Zéro sucre, zéro excuse.',
      [('x', .38, .46, '#d6262f'), ('w', .56, .6, BL, 1)]),
    P('energie', 'Rad Bull', 'softs', 25, 0.0, 2.50, 'canette_slim', '#c8ccd8', '#1f3f8f', '#d6262f',
      'Ça donne des ailes. Et des palpitations.',
      [('b', .3, .62, '#1f3f8f'), ('d', .46, .42, '#ffd23a'), ('t', .46, .3, '#d6262f')]),
    P('monster', 'Monstre Energy', 'softs', 50, 0.0, 2.90, 'canette50', NO, '#5fe36a', NO,
      'Trois griffures vertes. Taurine et mauvaises décisions.',
      [('v', .3, .7, '#5fe36a'), ('w', .2, .5, '#5fe36a', 1)]),
    P('oasis', 'Oaziz Tropical', 'softs', 50, 0.0, 2.20, 'bouteille_pet50', '#ff8a2a', '#2f8f4f', '#ffd23a',
      'Des fruits qui font des blagues.',
      [('b', .3, .55, '#2f8f4f'), ('d', .42, .4, '#ffd23a'), ('w', .62, .5, BL, 1)], cap='#2f8f4f'),
    P('icetea', 'Liptun Ice Tea Pêche', 'softs', 50, 0.0, 2.20, 'bouteille_pet50', '#d98a2a', '#ffd23a', '#d6262f',
      'Thé glacé pêche, sans vodka (pour une fois).',
      [('b', .3, .56, '#ffd23a'), ('d', .43, .38, '#d6262f'), ('w', .62, .5, BL, 1)], cap='#ffd23a'),
    P('orangina', 'Orangine', 'softs', 25, 0.0, 2.20, 'boule', '#ff9a2a', '#2f5fae', BL,
      'Secoue-moi, secoue-moi.',
      [('b', .3, .5, '#2f5fae'), ('p', .4, BL)], cap='#2f5fae'),
    P('perrier', 'Pierrier', 'softs', 33, 0.0, 1.90, 'bouteille33', '#3f9a4a', '#ffd23a', BL,
      'Eau gazeuse. Ça fait roter avec élégance.',
      [('e', .2, .45, '#ffd23a'), ('w', .3, .6, '#2f8f4f', 1)], cap='#3f9a4a'),
    P('orange', 'Jus d\'orange', 'softs', 33, 0.0, 1.90, 'brique_petite', '#ff9a2a', '#2f8f4f', BL,
      'Vitamines !', [('e', .3, .65, BL), ('d', .48, .4, '#ff9a2a')]),
    # ============================= SNACKS & DIVERS =============================
    P('chips', 'Lai\'s Nature', 'snacks', 1, 0.0, 2.50, 'sachet', '#ffd23a', '#d6262f', BL,
      'Cale l\'estomac (moins de nausée).', [('d', .55, .5, '#d6262f'), ('b', .52, .58, BL), ('w', .25, .6, '#d6262f', 1)],
      manger=True),
    P('chips_paprika', 'Lai\'s Paprika', 'snacks', 1, 0.0, 2.50, 'sachet', '#d6262f', '#ffd23a', BL,
      'Cale l\'estomac, en plus rouge.', [('d', .55, .5, '#ffd23a'), ('b', .52, .58, '#d6262f'), ('w', .25, .6, BL, 1)],
      manger=True),
    P('pringles', 'Pringel\'s Original', 'snacks', 1, 0.0, 3.90, 'tube', '#d6262f', '#efe3c8', NO,
      'Une fois que ça fait pop... Cale l\'estomac.', [('d', .55, .5, '#efe3c8'), ('d', .55, .2, NO)], manger=True),
    P('cacahuetes', 'Bénénuts Cacahuètes', 'snacks', 1, 0.0, 2.80, 'sachet', '#2f5fae', '#ffd23a', '#d6262f',
      'Cacahuètes grillées. Cale l\'estomac.', [('l', .5, .5, '#ffd23a'), ('w', .25, .6, BL, 2)], manger=True),
    P('bonbons', 'Harribo Croco', 'snacks', 1, 0.0, 1.90, 'sachet_petit', '#2f8f4f', '#ff5f8f', '#ffd23a',
      'Des crocodiles en gélatine.', [('d', .55, .5, '#ffd23a'), ('t', .55, .3, '#2f8f4f')], manger=True),
    P('tagada', 'Harribo Fraises Tagada', 'snacks', 1, 0.0, 1.90, 'sachet_petit', '#ff5f8f', '#d6262f', BL,
      'Des fraises qui n\'ont jamais vu de fraise.', [('d', .55, .45, '#d6262f'), ('p', .3, BL)], manger=True),
    P('kinder', 'Kindre Buono', 'snacks', 1, 0.0, 1.60, 'barre', BL, '#d6262f', '#5a3a1a',
      'Deux barres chocolatées. Cale un peu.', [('v', .2, .8, '#d6262f')], manger=True),
    P('sandwich', 'Sandwich triangle', 'snacks', 1, 0.0, 3.90, 'triangle', '#efe3c8', '#3fa7a0', BL,
      'Jambon-beurre emballé depuis on ne sait quand. Cale bien.', [], manger=True),
    P('chewing', 'Chewing-gum Hollywoud (10)', 'snacks', 10, 0.0, 1.50, 'barre', '#5fd4c8', '#ffffff', '#2a8a7a',
      'Menthe forte. Indispensable quand le taz fait serrer les dents.', [('v', .25, .6, BL)], special='chewing'),
    P('briquet', 'Briquet Bik', 'snacks', 1, 0.0, 1.50, 'briquet', '#ff5f3a', '#c0c4cc', NO,
      'Pour allumer les clopes ramassées par terre. Ou se faire des amis.', [], special='briquet'),
    P('paille', 'Paille rayée', 'snacks', 1, 0.0, 0.05, 'paille', '#f4f2f8', '#e8356a', NO,
      'Pour les cocktails, officiellement.', [], special='paille'),
]
# V15 : la VITRINE du Pakpak : snus (on choisit la puissance) et puffs (plein de goûts et de couleurs).
SNUS = [  # (clé, nom, mg par sachet, prix, couleur du couvercle, couleur du dessous, description)
    ('snus_4', 'Snus Glacier Mint · 4 mg', 4, 6.5, '#9fe0ff', '#f4f8fc', "Léger. Ça pique, ça rafraîchit. Pour débuter."),
    ('snus_8', 'Snus Polar Classic · 8 mg', 8, 7.0, '#5fb0e8', '#eef4fa', "Le classique suédois. Comme une clope, en plus sournois."),
    ('snus_12', 'Snus Viking Strong · 12 mg', 12, 7.5, '#3f6fae', '#e8eef6', "Fort. Ça tape vite dans la tête."),
    ('snus_16', 'Snus Viking Extra · 16 mg', 16, 8.0, '#2a3f7a', '#dfe6f0', "Très fort. Les débutants deviennent verts."),
    ('snus_24', 'Snus Sibérie -80° · 24 mg', 24, 9.0, '#c02a3a', '#f0e8e8', "Extrême. Tu vas transpirer et regretter."),
    ('snus_50', 'Snus Toundra Nucléaire · 50 mg', 50, 12.0, '#141418', '#ffd23a',
     "« Réservé aux Suédois confirmés. » Vomi quasi garanti si tu n'as pas l'habitude."),
]
PUFFS = [  # (clé, nom, couleur 1, couleur 2, couleur de la vapeur)
    ('puff_fraise_kiwi', 'Fraise-kiwi', '#ff5f8f', '#7dd957', '#ffd0e0'),
    ('puff_mangue', 'Mangue glacée', '#ffa53d', '#ffe14a', '#ffe8c8'),
    ('puff_pasteque', 'Pastèque', '#ff4a5a', '#3fa760', '#ffd6dc'),
    ('puff_myrtille', 'Myrtille-glace', '#4f6fe0', '#9fe0ff', '#dce6ff'),
    ('puff_cola', 'Cola cerise', '#6a1a24', '#d9262f', '#f0d8dc'),
    ('puff_menthe', 'Menthe polaire', '#3fd8d0', '#f4fbff', '#e0fbff'),
    ('puff_raisin', 'Raisin', '#7a3fb0', '#c08aff', '#ecdcff'),
    ('puff_barbe', 'Barbe à papa', '#ff9ad6', '#8fd0ff', '#fde4f6'),
    ('puff_citron', 'Citron vert', '#9fe03a', '#f4ff8a', '#effcd4'),
    ('puff_peche', 'Pêche', '#ffb08a', '#ff7a5a', '#ffe8de'),
    ('puff_banane', 'Banane glacée', '#ffe14a', '#fff6c8', '#fffbe4'),
]
for _k, _n, _mg, _px, _c1, _c2, _d in SNUS:
    _p = Produit(_k, _n, 'vitrine', 20, 0.0, _px, 'snus', _c1, _c2, NO, _d + ' 20 sachets.', [], special='snus')
    _p.mg = _mg
    PRODUITS.append(_p)
for _k, _n, _c1, _c2, _cv in PUFFS:
    _p = Produit(_k, 'Puff ' + _n, 'vitrine', 600, 0.0, 9.0, 'puff', _c1, _c2, NO,
                 "Puff jetable goût %s. ~600 taffes. 20 mg/ml de nicotine." % _n.lower(), [], special='puff')
    _p.vapeur = _cv
    PRODUITS.append(_p)
# ---------------------------------------------------------------------------
#  TABAC (vendu "sous le comptoir" par le gerant : le Pakpak n'est pas un tabac...)
#  En France les paquets sont NEUTRES : meme couleur vert-brun, grande photo d'avertissement,
#  nom de la marque en petit. Chaque marque garde son format, sa photo et son prix.
#  aura = prestige de la marque (plus c'est cher et chic, plus ca donne d'aura quand on sait fumer).
# ---------------------------------------------------------------------------
NEUTRE = '#4a412a'


def _paquet(key, nom, prix, aura, forme, photo, sujet, n=20, desc=''):
    deco = [('e', .42, .97, photo), sujet, ('b', .32, .4, '#f4f2ea'), ('w', .365, .72, NO, 1),
            ('e', .05, .2, '#e2ddcf'), ('w', .13, .5, '#3a3428', 1), ('b', .82, .83, '#3a3220')]
    p = P(key, nom, 'tabac', n, 0.0, prix, forme, NEUTRE, '#e2ddcf', '#3a3220', desc, deco, special='paquet')
    p.aura = aura
    return p


TABAC = [
    _paquet('wynfeld', 'Wynfeld Rouge', 11.50, .35, 'paquet', '#8a5a5a', ('d', .7, .5, '#d9a3a0'),
            desc="La moins chère. Ça se sent dans la gorge, et dans l'aura."),
    _paquet('philippe', 'Philippe Moris Bleu', 12.00, .45, 'paquet', '#6a6a7a', ('l', .7, .55, '#c9c6dc'),
            desc="Le classique des pauses de 10 h."),
    _paquet('gauloizes', 'Gauloizes Blondes', 12.20, .55, 'paquet', '#7a5a4a', ('h', .7, .5, '#e8c0a0'),
            desc="Très française. Le casque gaulois a disparu avec le paquet neutre."),
    _paquet('camelle', 'Camelle Filtres', 12.50, .65, 'paquet', '#5a4a6a', ('t', .68, .55, '#d8b080'),
            desc="Un chameau invisible veille sur toi (il est interdit sur le paquet)."),
    _paquet('lucky', 'Lucky Striqe', 12.60, .7, 'paquet', '#8a4a4a', ('d', .7, .45, '#f0d0c0'),
            desc="Le rond rouge, version paquet neutre. La chance, elle, n'est pas fournie."),
    _paquet('marlbourg', 'Marlbourg Rouge', 13.00, .85, 'paquet', '#6a3a3a', ('s', .7, .5, '#e8a0a0'),
            desc="La clope des cow-boys. Il n'y a pas de cheval dans la rue, mais tu y crois."),
    _paquet('vog', 'Vog Slims', 13.50, 1.0, 'paquet_slim', '#7a6a8a', ('d', .72, .4, '#f0c8e0'),
            desc="Fines et longues. Très chic, très « soirée ». Gros bonus d'aura."),
    _paquet('davidof', 'Davidof Classic', 14.20, 1.2, 'paquet', '#4a5a6a', ('l', .7, .5, '#d0d8e0'),
            desc="Pour les gens qui disent « l'apéro dînatoire »."),
    _paquet('dunhil', 'Dunhil International', 15.50, 1.45, 'paquet_long', '#3a3a4a', ('h', .72, .45, '#e0d0b0'),
            desc="Le haut de gamme. Fumer ça, c'est presque un rang social."),
    _paquet('puebla', 'Tabac à rouler Puebla', 13.90, .5, 'blague', '#5a6a4a', ('d', .66, .5, '#c8d8a0'), n=25,
            desc="Pour rouler ses clopes. Les hipsters et les punks valident."),
    _paquet('cigarillos', 'Cigarillos Café Crémo', 9.50, 1.3, 'boite_ciga', '#6a4a3a', ('r', .7, .45, '#e8d0a8'), n=10,
            desc="Petits cigares parfumés. L'aura du vieux beau de Saint-Trop'."),
]
PRODUITS.extend(TABAC)
CATEGORIES.append(('tabac', 'Tabac (sous le comptoir)'))

# objets hors magasin (pas dans une categorie du Pakpak)
CLOPE = P('clope', 'Mégot', 'divers', 1, 0.0, 0.0, 'clope', '#f2efe6', '#e09a4a', '#4a4a4a',
          'Une demi-clope ramassée par terre. Il faut du feu.', [], special='clope')
CLOPE.aura = .25
CIGARETTE = P('cigarette', 'Cigarette', 'divers', 1, 0.0, 0.0, 'clope_neuve', '#f6f4ee', '#e09a4a', '#4a4a4a',
              'Une clope entière. Il faut du feu.', [], special='clope')
CIGARETTE.aura = .5
PRODUITS.append(CLOPE)
PRODUITS.append(CIGARETTE)
ENCEINTE = P('enceinte', 'Enceinte Bluetooth', 'divers', 1, 0.0, 0.0, 'enceinte', '#2a2a36', '#4a4a5a', '#7a7a8a',
             "L'enceinte d'un groupe. Elle n'est pas à toi. Ils le savent.", [], special='enceinte')
PRODUITS.append(ENCEINTE)

# ---------------------------------------------------------------------------
#  NOURRITURE (le rayon du fond du Pakpak) : manger fait baisser l'ivresse et rend des PV
# ---------------------------------------------------------------------------
NOURRITURE = [
    P('n_pizza', 'Part de pizza froide', 'nourriture', 1, 0.0, 2.50, 'pizza', '#e8a04a', '#d6262f', '#f4e2b0',
      'Une part de pizza 4 fromages sous plastique. Froide. Parfaite.', [], manger=True),
    P('n_kebab', 'Kebab sous vide', 'nourriture', 1, 0.0, 4.50, 'kebab', '#d6d4e4', '#e8c88a', '#5fae3a',
      'Un kebab emballé dans de l\'alu. Sauce blanche incluse. Date limite : floue.', [], manger=True),
    P('n_pates', 'Pâtes au pesto (pot)', 'nourriture', 1, 0.0, 3.20, 'pot', '#5fae3a', '#f6f2ea', '#3a6a2a',
      'Des pâtes froides au pesto. Ça cale un bataillon.', [], manger=True),
    P('n_nouilles', 'Nouilles instantanées', 'nourriture', 1, 0.0, 1.20, 'pot', '#ff5f3a', '#ffd23a', '#d6262f',
      'Saveur « bœuf ». Se mange même sèches, à 3 h du matin.', [], manger=True),
    P('n_croque', 'Croque-monsieur', 'nourriture', 1, 0.0, 2.90, 'barquette', '#e8c060', '#f4f2f8', '#c98a3a',
      'Jambon, fromage, pain de mie. Le repas des champions.', [], manger=True),
    P('n_taboule', 'Taboulé', 'nourriture', 1, 0.0, 2.40, 'barquette', '#e8d070', '#f4f2f8', '#5fae3a',
      'Semoule, tomates, menthe. Presque de la salade.', [], manger=True),
    P('n_painchoc', 'Pain au chocolat', 'nourriture', 1, 0.0, 1.10, 'viennoiserie', '#d9a04a', '#5a3a1e', '#f4e2b0',
      'Ou chocolatine. On ne relancera pas le débat ici.', [], manger=True),
    P('n_baguette', 'Demi-baguette', 'nourriture', 1, 0.0, 0.70, 'baguette', '#e0a850', '#c98a3a', '#f4e2b0',
      'Du pain. Juste du pain. Ça éponge.', [], manger=True),
    P('n_banane', 'Banane', 'nourriture', 1, 0.0, 0.60, 'banane', '#ffd23a', '#5a4a1e', '#9ab83a',
      'Potassium. Ta grand-mère serait fière.', [], manger=True),
    P('n_pomme', 'Pomme', 'nourriture', 1, 0.0, 0.50, 'pomme', '#d6262f', '#5fae3a', '#5a3a1e',
      'Une pomme. Au Pakpak. Personne ne sait ce qu\'elle fait là.', [], manger=True),
]
# ce que fait chaque aliment : (alcoolémie en moins en g/L, PV rendus, cale en secondes)
EFFET_MANGER = {'n_pizza': (.08, 12, 70), 'n_kebab': (.14, 20, 110), 'n_pates': (.12, 16, 100),
                'n_nouilles': (.06, 8, 60), 'n_croque': (.09, 12, 80), 'n_taboule': (.07, 9, 70),
                'n_painchoc': (.04, 6, 45), 'n_baguette': (.07, 6, 70), 'n_banane': (.03, 5, 35), 'n_pomme': (.02, 4, 30)}
PRODUITS.extend(NOURRITURE)
MARQUE_ARCH = {'cadre': 'davidof', 'vieux_beau': 'cigarillos', 'influenceur': 'vog', 'etudiant': 'wynfeld',
               'punk': 'puebla', 'hipster': 'puebla', 'teufeur': 'marlbourg', 'gothique': 'camelle',
               'mamie': 'gauloizes', 'touriste': 'lucky', 'skateur': 'philippe', 'bobo': 'puebla', 'sportif': 'wynfeld'}
PAR_KEY = {p.key: p for p in PRODUITS}
assert len(PAR_KEY) == len(PRODUITS)


def par_cat(cats):
    return [p for p in PRODUITS if p.cat in cats]


# ---------------------------------------------------------------------------
#  FORMES DES CONTENANTS (~1,6x la taille reelle ; base en y = 0)
# ---------------------------------------------------------------------------
_ALU = '#d6d4e4'
# profils tournes : liste de (y, rayon) du bas vers le haut ; 'bouchon' = y a partir duquel c'est la capsule
PROFILS = {
    'canette': dict(p=[(0, .043), (.008, .05), (.152, .05), (.17, .041)], alu=True),
    'canette_slim': dict(p=[(0, .031), (.007, .036), (.186, .036), (.2, .031)], alu=True),
    'canette25': dict(p=[(0, .034), (.007, .039), (.17, .039), (.185, .033)], alu=True),
    'canette50': dict(p=[(0, .045), (.008, .052), (.226, .052), (.245, .043)], alu=True),
    'bouteille33': dict(p=[(0, .043), (.006, .046), (.15, .046), (.19, .024), (.205, .018), (.262, .018),
                           (.268, .021), (.28, .021)], bouchon=.262),
    'bouteille33_trapue': dict(p=[(0, .048), (.006, .052), (.12, .052), (.165, .024), (.225, .019),
                                  (.23, .022), (.243, .022)], bouchon=.225),
    'bouteille25': dict(p=[(0, .04), (.006, .043), (.11, .043), (.15, .021), (.195, .017), (.2, .02), (.212, .02)],
                        bouchon=.195),
    'boule': dict(p=[(0, .03), (.015, .045), (.06, .055), (.11, .046), (.15, .022), (.19, .016), (.195, .018),
                     (.207, .018)], bouchon=.19),
    'bouteille75': dict(p=[(0, .05), (.008, .056), (.27, .056), (.305, .032), (.33, .022), (.43, .022)],
                        bouchon=.43, collerette=.37),
    'bourgogne': dict(p=[(0, .054), (.008, .06), (.19, .06), (.29, .03), (.32, .022), (.43, .022)],
                      bouchon=.43, collerette=.37),
    'provence': dict(p=[(0, .046), (.01, .052), (.06, .058), (.2, .05), (.255, .04), (.3, .024), (.33, .021),
                        (.4, .021), (.405, .025), (.42, .025)], bouchon=.4, collerette=.36),
    'champagne': dict(p=[(0, .055), (.01, .062), (.22, .062), (.31, .028), (.34, .025), (.44, .028), (.45, .022)],
                      bouchon=.45, collerette=.35),
    'bouteille70': dict(p=[(0, .054), (.008, .06), (.24, .06), (.28, .03), (.3, .021), (.345, .021), (.35, .025),
                           (.385, .025)], bouchon=.345),
    'bouteille_haute': dict(p=[(0, .046), (.008, .052), (.3, .052), (.33, .03), (.35, .02), (.395, .02),
                               (.4, .024), (.44, .024)], bouchon=.395),
    'givree': dict(p=[(0, .04), (.008, .046), (.285, .046), (.31, .041), (.335, .028), (.355, .019), (.415, .019),
                      (.419, .022), (.47, .022)], bouchon=.417),
    'apothicaire': dict(p=[(0, .058), (.008, .064), (.22, .064), (.25, .05), (.265, .025), (.27, .027),
                           (.31, .027)], bouchon=.268),
    'mignonnette': dict(p=[(y * .62, r * .62) for y, r in [(0, .054), (.008, .06), (.24, .06), (.28, .03),
                                                           (.3, .021), (.345, .021), (.35, .025), (.385, .025)]],
                        bouchon=.345 * .62),
    'bouteille_pet': dict(p=[(0, .05), (.01, .056), (.24, .056), (.3, .03), (.33, .02), (.335, .023),
                             (.36, .023)], bouchon=.333),
    'bouteille_pet50': dict(p=[(0, .04), (.01, .045), (.18, .045), (.22, .025), (.25, .016), (.253, .019),
                               (.275, .019)], bouchon=.252),
    'bouteille_eau': dict(p=[(0, .04), (.01, .045), (.2, .045), (.24, .022), (.26, .016), (.263, .019),
                             (.285, .019)], bouchon=.262),
    'gobelet': dict(p=[(0, .05), (.15, .064)]),
    'tube': dict(p=[(0, .045), (.26, .045)], bouchon=.26),
}
# formes en boite : (largeur, hauteur, profondeur) du corps
BOITES = {
    'carree': (.11, .24, .11), 'plate': (.13, .27, .065), 'flasque': (.11, .2, .045),
    'brique': (.1, .21, .07), 'brique_petite': (.07, .12, .05), 'cubi': (.26, .2, .16),
    'sachet': (.2, .25, .07), 'sachet_petit': (.13, .16, .05), 'triangle': (.16, .14, .05),
    'barre': (.2, .05, .04), 'briquet': (.04, .1, .02), 'paille': (.05, .2, .02), 'snus': (.075, .03, .075),
    'puff': (.035, .16, .02), 'clope': (.03, .1, .03), 'clope_neuve': (.03, .14, .03),
    'paquet': (.088, .14, .036), 'paquet_slim': (.066, .152, .03), 'paquet_long': (.088, .165, .036),
    'blague': (.15, .11, .03), 'boite_ciga': (.12, .14, .022),
    'joint': (.03, .13, .03), 'royal': (.045, .18, .045), 'pochon': (.07, .085, .015), 'cachet': (.036, .046, .008), 'buvard': (.05, .05, .004),
    'fiole': (.035, .085, .035),
    'cuillere': (.035, .17, .012), 'ordonnance': (.105, .15, .004), 'boite_benzo': (.085, .05, .03),
    'boule_rita': (.05, .045, .05),                  # V31 : la cuillère du SDF, l'ordonnance, les benzos, la ritaline
    'enceinte': (.2, .27, .16),
    'pizza': (.17, .03, .15), 'kebab': (.09, .2, .09), 'pot': (.12, .13, .12), 'barquette': (.18, .07, .13),
    'viennoiserie': (.15, .05, .09), 'baguette': (.36, .07, .07), 'banane': (.18, .08, .1), 'pomme': (.08, .09, .08),
}


def hauteur_forme(f):
    if f in PROFILS:
        return PROFILS[f]['p'][-1][0]
    w, h, d = BOITES.get(f, (.1, .2, .1))
    if f in ('carree', 'plate'):
        return h + .12
    if f == 'flasque':
        return h + .07
    return h


def rayon_a(f, y):
    """rayon du profil a la hauteur y (ou demi-profondeur pour les boites)."""
    if f not in PROFILS:
        w, h, d = BOITES.get(f, (.1, .2, .1))
        return d / 2
    pts = PROFILS[f]['p']
    for (y0, r0), (y1, r1) in zip(pts[:-1], pts[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / max(1e-6, y1 - y0)
            return r0 + (r1 - r0) * t
    return pts[-1][1]


def demi_largeur(f, y):
    if f not in PROFILS:
        w, h, d = BOITES.get(f, (.1, .2, .1))
        hb = h
        if f in ('carree', 'plate', 'flasque') and y > hb:
            return .022
        return w / 2
    return rayon_a(f, y)


def prise(p, echelle=1.0):
    """V15 : où la main tient l'objet : (hauteur de la prise depuis le bas, rayon de l'objet à cet endroit).
    Bouteilles : au goulot (ou à l'épaule) si elles en ont un ; canettes : au milieu ; boîtes : par la tranche."""
    f = p.forme
    H = hauteur_forme(f)
    if f in PROFILS:
        best = None
        y = H * .9
        while y > H * .5:                                      # le goulot : le premier endroit fin en descendant
            rr = demi_largeur(f, y)
            if rr <= .024:
                best = (y, rr)
            elif best is not None:
                break
            y -= H * .03
        if best is not None:
            y, rr = best
            return (y - .012) * echelle, rr * echelle
        y = H * .42
        return y * echelle, demi_largeur(f, y) * echelle
    w, h, d = BOITES.get(f, (.06, .1, .03))
    if f in ('cigarette', 'joint', 'royal', 'paille'):
        return h * .3 * echelle, .005 * echelle
    if f == 'snus':
        return h * .5 * echelle, min(w, d) * .5 * echelle
    return h * .42 * echelle, min(w, d) * .5 * echelle


def taille(p):
    return hauteur_forme(p.forme) + .01


def largeur(p):
    f = p.forme
    if f in PROFILS:
        return 2 * max(r for _, r in PROFILS[f]['p']) + .012
    w, h, d = BOITES.get(f, (.1, .2, .1))
    return w + .015


def profondeur(p):
    f = p.forme
    if f in PROFILS:
        return largeur(p)
    w, h, d = BOITES.get(f, (.1, .2, .1))
    return d + .01


# ---------------------------------------------------------------------------
#  MODELE 3D
# ---------------------------------------------------------------------------
def _poly(mb, pts, z, col, M, o, Ml=None):
    """polygone plat (eventail) dans le plan x/y local, a la profondeur z, face vers +z."""
    pts = [(x, y, z) for x, y in pts]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    V, N = [], []
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        V += [(cx, cy, z), a, b]
        N += [(0, 0, 1)] * 3
    V = np.array(V)
    if Ml is not None:
        V = V @ Ml.T
        N = (np.array(N, dtype=float) @ Ml.T)
    if M is not None:
        V = V @ M.T
        N = np.array(N, dtype=float) @ M.T
    mb.add(V, N, col, None, o)


# ---------------------------------------------------------------------------
#  LE CACHET (taz) : diamant bleu biseauté, tampon « tête de diable » en relief, dans un sachet zip
# ---------------------------------------------------------------------------
def _diamant(s):
    """contour du cachet (plat en haut, épaules coupées, pointe en bas), rayon ~ s."""
    return [(-.62 * s, .5 * s), (.62 * s, .5 * s), (s, .12 * s), (0, -.78 * s), (-s, .12 * s)]


def _diable(s):
    """le tampon : deux cornes, une tête, deux yeux en amande, un sourire pointu (polygones 2D, rayon ~ s)."""
    tete = [(-.34 * s, .2 * s), (-.2 * s, .32 * s), (.2 * s, .32 * s), (.34 * s, .2 * s), (.3 * s, -.12 * s),
            (.12 * s, -.36 * s), (0, -.44 * s), (-.12 * s, -.36 * s), (-.3 * s, -.12 * s)]
    corne_g = [(-.3 * s, .24 * s), (-.42 * s, .44 * s), (-.5 * s, .52 * s), (-.36 * s, .46 * s), (-.18 * s, .3 * s)]
    corne_d = [(-x, y) for x, y in corne_g][::-1]
    oeil_g = [(-.24 * s, .08 * s), (-.06 * s, .02 * s), (-.2 * s, -.04 * s)]
    oeil_d = [(-x, y) for x, y in oeil_g][::-1]
    bouche = [(-.18 * s, -.14 * s), (0, -.2 * s), (.18 * s, -.14 * s), (.06 * s, -.26 * s), (0, -.22 * s),
              (-.06 * s, -.26 * s)]
    return tete, [corne_g, corne_d], [oeil_g, oeil_d], bouche


def _prisme(mb, pts, z0, z1, col, col_bord, M, o, inset=0.0):
    """polygone 2D (x, y) extrudé entre z0 et z1 (face avant en z1, réduite de inset pour le biseau)."""
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n
    zb = z1 - (z1 - z0) * .45 if inset > 0 else z1
    face = [(cx + (x - cx) * (1 - inset), cy + (y - cy) * (1 - inset)) for x, y in pts] if inset > 0 else list(pts)
    V, N = [], []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        nx, ny = ey, -ex
        if ((a[0] + b[0]) / 2 - cx) * nx + ((a[1] + b[1]) / 2 - cy) * ny < 0:
            nx, ny = -nx, -ny
        V += [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], zb), (a[0], a[1], z0), (b[0], b[1], zb), (a[0], a[1], zb)]
        N += [(nx, ny, 0)] * 6
        if inset > 0:                                   # le biseau
            fa, fb = face[i], face[(i + 1) % n]
            ln = max(1e-9, math.hypot(nx, ny))
            nb = (nx / ln * .7, ny / ln * .7, 1.0)
            V += [(a[0], a[1], zb), (b[0], b[1], zb), (fb[0], fb[1], z1), (a[0], a[1], zb), (fb[0], fb[1], z1),
                  (fa[0], fa[1], z1)]
            N += [nb] * 6
    for i in range(n):                                  # le dos
        a, b = pts[i], pts[(i + 1) % n]
        V += [(cx, cy, z0), (b[0], b[1], z0), (a[0], a[1], z0)]
        N += [(0, 0, -1)] * 3
    V = np.array(V, dtype=float)
    N = np.array(N, dtype=float)
    if M is not None:
        V = V @ M.T
        N = N @ M.T
    mb.add(V, N, col_bord, None, o)
    _poly(mb, face, z1, col, M, o)


def _pilule(mb, M, o, cx, cy, cz, s, rot, c1, c2, c3, t=.0042):
    """un cachet en volume : diamant épais (~1,3 cm), biseauté devant et derrière, tampon en relief sur le dessus."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def tr(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)
    base = _diamant(s)
    b = t * .36
    rings = [(cz - t / 2, .74), (cz - t / 2 + b, 1.0), (cz + t / 2 - b, 1.0), (cz + t / 2, .74)]
    R = [[(tr(x * k, y * k)[0], tr(x * k, y * k)[1], z) for x, y in base] for z, k in rings]
    V, N, C = [], [], []
    n = len(base)
    cols = [c3, c1, mix(c1, c2, .3)]                 # biseau arrière, flanc, biseau avant (accroche la lumière)
    for r in range(3):
        for i in range(n):
            p0, p1 = R[r][i], R[r][(i + 1) % n]
            q0, q1 = R[r + 1][i], R[r + 1][(i + 1) % n]
            nrm = np.cross(np.subtract(p1, p0), np.subtract(q0, p0))
            mid = np.mean([p0, p1, q0, q1], axis=0)
            if np.dot(nrm, mid - np.array([cx, cy, mid[2]])) < 0:
                nrm = -nrm
            for v in (p0, p1, q1, p0, q1, q0):
                V.append(v)
                N.append(nrm)
            C += [rgb(cols[r] if r != 1 else mix(c1, c3, .35))] * 6
    for r, sg in ((0, -1.0), (3, 1.0)):              # faces avant et arrière
        ring = R[r]
        ctr = np.mean(ring, axis=0)
        for i in range(n):
            a_, b_ = ring[i], ring[(i + 1) % n]
            V += [tuple(ctr), a_, b_] if sg > 0 else [tuple(ctr), b_, a_]
            N += [(0, 0, sg)] * 3
            C += [rgb(c1)] * 3
    V = np.array(V, dtype=float)
    N = np.array(N, dtype=float)
    if M is not None:
        V = V @ M.T
        N = N @ M.T
    mb.add(V, N, np.array(C), None, o)
    # le tampon (tête de diable) en léger relief sur le dessus
    tete, cornes, yeux, bouche = _diable(s * .7)
    zf = cz + t / 2
    for poly in [tete] + cornes:
        _prisme(mb, [tr(x, y) for x, y in poly], zf - .0002, zf + .0007, mix(c1, c2, .7), c3, M, o)
    for poly in yeux + [bouche]:
        _poly(mb, [tr(x, y) for x, y in poly], zf + .00085, c3, M, o)


def _cachet_3d(mb, pt, M, w, h, d, c1, c2, c3, n=1):
    """le sachet zip (plastique laiteux, fermeture rouge) avec n cachets dedans (1 à 10)."""
    import random as _r
    o = np.asarray(pt(0, 0, 0))
    n = max(1, min(10, int(round(n))))
    if n > 1:                                        # un pochtar : plus grand
        w, h, d = w * 1.3, h * 1.25, d * 1.4
    mb.box(pt(0, h * .44, 0), (w, h * .88, d * .5), '#eef3fa', M)
    mb.box(pt(0, h * .93, 0), (w * 1.02, h * .1, d * .62), '#f6f8fc', M)
    mb.box(pt(0, h * .895, 0), (w * 1.03, .0022, d * .68), '#d6262f', M)
    for xx in (-.5, .5):                             # bords soudés, plus clairs
        mb.box(pt(xx * w * .97, h * .44, 0), (w * .04, h * .88, d * .54), '#f4f7fb', M)
    s = .0066
    rr = _r.Random(n * 7 + 3)
    zc = d * .25 + .0022
    if n == 1:
        places = [(0.0, h * .42, rr.uniform(-12, 12))]
    else:
        cols_ = 3
        places = []
        for k in range(n):
            ix, iy = k % cols_, k // cols_
            places.append(((ix - 1) * .0145 + rr.uniform(-.002, .002), h * .74 - iy * .0128 + rr.uniform(-.0015, .0015),
                           rr.uniform(-35, 35)))
    for (x, y, a) in places:
        _pilule(mb, M, o, x, y, zc, s, a, c1, c2, c3)


def _cachet_icone(img, dr, P2, ppm, w, h, p):
    """le « sprite » du taz : le petit sachet zip, et le cachet bleu en volume (épaisseur visible, biseaux, tampon)."""
    import random as _r
    from PIL import ImageDraw, Image
    rr = _r.Random(77)

    def c(col, a=255):
        r, g, b = rgb(col)
        return (int(r * 255), int(g * 255), int(b * 255), a)
    # sachet : plastique laiteux translucide, bords soudés, fermeture rouge
    dr.rounded_rectangle([P2(-w / 2, h * .98), P2(w / 2, 0)], radius=int(.003 * ppm), fill=(228, 235, 246, 120),
                         outline=(248, 250, 255, 220), width=max(2, int(ppm * .001)))
    dr.rectangle([P2(-w / 2, h * .98), P2(w / 2, h * .93)], fill=(238, 242, 250, 160))
    dr.rectangle([P2(-w / 2, h * .915), P2(w / 2, h * .88)], fill=c('#d6262f'))
    dr.line([P2(-w * .38, h * .8), P2(-w * .3, h * .12)], fill=(255, 255, 255, 90), width=max(2, int(ppm * .0015)))
    # le cachet, vu un peu de dessus : on voit son épaisseur
    s = w * .24
    yc = h * .44
    ep = s * .26                                     # épaisseur à l'écran
    out = [P2(x, y + yc) for x, y in _diamant(s)]
    bas = [(x, y + ep * ppm) for x, y in out]
    ins = [P2(x * .78, y * .78 + yc + s * .02) for x, y in _diamant(s)]
    sh = ppm * .0016
    dr.polygon([(x + sh, y + sh * 1.6) for x, y in bas], fill=(10, 20, 50, 90))     # ombre portée
    for i in (1, 2, 3, 4):                           # les flancs visibles (épaisseur), pas celui du haut
        a_, b_ = out[i], out[(i + 1) % len(out)]
        dr.polygon([a_, b_, bas[(i + 1) % len(out)], bas[i]], fill=c(mix(p.c1, p.c3, .45 + .12 * (i in (2, 3)))))
    dr.polygon(out, fill=c(p.c3))
    dr.polygon(ins, fill=c(p.c1))
    dr.polygon([out[0], out[1], ins[1], ins[0]], fill=c(p.c2, 235))              # biseau éclairé (haut)
    dr.polygon([out[1], out[2], ins[2], ins[1]], fill=c(p.c2, 120))
    dr.polygon([out[4], out[0], ins[0], ins[4]], fill=c(p.c2, 170))
    dr.polygon([out[2], out[3], ins[3], ins[2]], fill=c(p.c3))                    # biseaux dans l'ombre (bas)
    dr.polygon([out[3], out[4], ins[4], ins[3]], fill=c(mix(p.c1, p.c3, .6)))
    # grain de poudre compressée
    xs = [q[0] for q in ins]
    ys = [q[1] for q in ins]
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    for _ in range(700):
        x = rr.uniform(min(xs), max(xs))
        y = rr.uniform(min(ys), max(ys))
        col = (255, 255, 255, rr.randint(25, 80)) if rr.random() < .5 else (10, 25, 70, rr.randint(25, 70))
        r_ = rr.uniform(.5, 1.5)
        ld.ellipse([x - r_, y - r_, x + r_, y + r_], fill=col)
    mask = Image.new('L', img.size, 0)
    ImageDraw.Draw(mask).polygon(ins, fill=255)
    img.alpha_composite(Image.composite(lay, Image.new('RGBA', img.size, (0, 0, 0, 0)), mask))
    # tampon en relief : ombre en bas à droite, lumière en haut à gauche
    dr2 = ImageDraw.Draw(img)
    tete, cornes, yeux, bouche = _diable(s * .8)
    dd = ppm * .0009

    def poly(pp, dx=0.0, dy=0.0):
        return [(P2(x, y + yc)[0] + dx, P2(x, y + yc)[1] + dy) for x, y in pp]
    for pp in [tete] + cornes:
        dr2.polygon(poly(pp, dd, dd), fill=c(p.c3, 230))
        dr2.polygon(poly(pp, -dd, -dd), fill=c(p.c2, 210))
        dr2.polygon(poly(pp), fill=c(mix(p.c1, p.c2, .25)))
    for pp in yeux + [bouche]:
        dr2.polygon(poly(pp), fill=c(p.c3))


def _embleme(kind, s):
    """points 2D d'un embleme de rayon s centre en (0, 0)."""
    if kind == 's':
        pts = []
        for i in range(10):
            a = math.pi / 2 + i * math.pi / 5
            rr = s if i % 2 == 0 else s * .45
            pts.append((math.cos(a) * rr, math.sin(a) * rr))
        return pts
    if kind == 'k':                                   # cristal de givre : étoile à 6 branches fines
        pts = []
        for i in range(12):
            a = math.pi / 2 + i * math.pi / 6
            rr = s if i % 2 == 0 else s * .28
            pts.append((math.cos(a) * rr, math.sin(a) * rr))
        return pts
    n = {'d': 16, 'l': 4, 't': 3, 'h': 6, 'r': 16}[kind]
    off = math.pi / 2
    return [(math.cos(off + i * 2 * math.pi / n) * s, math.sin(off + i * 2 * math.pi / n) * s) for i in range(n)]


def decos(p):
    if p.deco is not None:
        return p.deco
    f = p.forme
    if PROFILS.get(f, {}).get('alu'):
        return [('b', .3, .6, p.c2), ('b', .66, .7, p.c3)]
    return [('e', .2, .5, p.c2), ('d', .35, .4, p.c3)]


def modele(p, mb=None, o=(0.0, 0.0, 0.0), M=None, vide=False, seg=14, reste=1.0, allume=False, n=None):
    """ajoute le produit p dans le mesh builder mb (cree s'il n'existe pas). Face avant = +z local."""
    mb = mb or MB()
    o = np.asarray(o, dtype=np.float64)

    def pt(x, y, z):
        v = np.array([x, y, z], dtype=np.float64)
        if M is not None:
            v = M @ v
        return tuple(o + v)

    def Mc(Ml):
        if M is None:
            return Ml
        return M if Ml is None else M @ Ml

    f = p.forme
    c1, c2, c3 = p.c1, p.c2, p.c3
    H = hauteur_forme(f)
    cap = p.cap or c3
    front = []      # (y0, y1) -> pour placer les decors avant
    if f in PROFILS:
        info = PROFILS[f]
        pts = info['p']
        b = info.get('bouchon', 9)
        alu = info.get('alu')
        for (y0, r0), (y1, r1) in zip(pts[:-1], pts[1:]):
            col = c1
            if alu and (y1 <= .0101 or y0 >= H - .025):
                col = _ALU
            if y0 >= b - 1e-6:
                col = cap
            if f == 'gobelet':
                col = c1
            mb.cyl(pt(0, y0, 0), r0, y1 - y0, col, M=M, seg=seg, r2=r1, top=(y1 >= H - 1e-6),
                   bottom=(y0 < 1e-6))
        if alu:
            mb.box(pt(pts[-1][1] * .3, H + .002, 0), (.025, .006, .018), '#b8b6c8', M)
        if 'collerette' in info:
            cy = info['collerette']
            for d in decos(p):
                if d[0] == 'o':
                    mb.cyl(pt(0, cy, 0), rayon_a(f, cy) + .003, b - cy + .004, d[1], M=M, seg=seg, r2=rayon_a(f, b) + .003)
        if f == 'gobelet':
            mb.cyl(pt(0, .15, 0), .067, .018, '#3a2a30', M=M, seg=seg)
        if f == 'tube':
            mb.cyl(pt(0, .26, 0), .047, .02, p.c2, M=M, seg=seg)
    else:
        w, h, d = BOITES.get(f, (.1, .2, .1))
        if f in ('carree', 'plate'):
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .018, c1, M)
            mb.cyl(pt(0, h, 0), min(w, d) * .42, .035, c1, M=M, seg=10, r2=.021)
            mb.cyl(pt(0, h + .035, 0), .02, .045, c1, M=M, seg=10)
            mb.cyl(pt(0, h + .08, 0), .025, .04, cap, M=M, seg=10)
        elif f == 'flasque':
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .02, c1, M)
            mb.cyl(pt(0, h, 0), .018, .04, c1, M=M, seg=8)
            mb.cyl(pt(0, h + .04, 0), .022, .03, cap, M=M, seg=8)
        elif f in ('brique', 'brique_petite'):
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .006, c1, M)
            mb.box(pt(0, h + .01, 0), (w * .9, .02, .01), c1, M)
            mb.cyl(pt(w * .25, h, 0), .012, .02, BL, M=M, seg=6)
        elif f == 'cubi':
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .01, c1, M)
            mb.rbox(pt(0, h - .03, 0), (w * .4, .03, d + .004), .008, dark(c1, .7), M)
            mb.cyl(pt(-w * .3, .03, d / 2), .02, .04, '#d6262f', M=Mc(F.rot_x(90)), seg=8)
        elif f in ('sachet', 'sachet_petit'):
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .03, c1, M)
            mb.box(pt(0, h, 0), (w * 1.02, .02, .03), dark(c1, .85), M)
            mb.box(pt(0, .005, 0), (w * 1.02, .02, .03), dark(c1, .85), M)
        elif f == 'triangle':
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .02, '#e9edf3', M)
            mb.rbox(pt(0, h / 2, 0), (w * .75, h * .7, d + .002), .02, c1, M)
            mb.box(pt(0, h * .2, 0), (w * 1.02, .015, d + .003), c2, M)
        elif f == 'barre':
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .012, c1, M)
            for s_ in (-1, 1):
                mb.box(pt(s_ * w * .49, h / 2, 0), (.012, h * 1.1, d * 1.05), dark(c1, .85), M)
        elif f in ('paquet', 'paquet_slim', 'paquet_long', 'boite_ciga'):
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .005, c1, M)
            mb.box(pt(0, h + .001, 0), (w * .98, .003, d * .98), dark(c1, .8), M)
            if f == 'boite_ciga':
                mb.box(pt(0, h * .5, 0), (w + .003, h * .02, d + .003), '#c9c6dc', M)
        elif f == 'blague':
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .02, c1, M)
            mb.box(pt(0, h * .85, 0), (w * .95, .01, d * 1.05), dark(c1, .75), M)
        elif f == 'clope_neuve':
            mb.cyl(pt(0, 0, 0), .012, .04, '#e09a4a', M=M, seg=8)
            mb.cyl(pt(0, .04, 0), .011, .095, '#f6f4ee', M=M, seg=8)
        elif f == 'clope':
            mb.cyl(pt(0, 0, 0), .012, .035, '#e09a4a', M=M, seg=8)
            mb.cyl(pt(0, .035, 0), .011, .05, '#f2efe6', M=M, seg=8)
            mb.cyl(pt(0, .085, 0), .0105, .008, '#4a4a4a', M=M, seg=8)
        elif f in ('joint', 'royal'):
            # un vrai joint : cône de papier fin (étroit côté tonc, large côté bout), le tonc en carton qui dépasse
            # un peu avec sa spirale, la ligne de colle, des petits plis ; il raccourcit en se consumant
            # (braise et cendre au bout quand il est allumé, petite torsade quand il est neuf)
            big = f == 'royal'
            r0, r1 = (.0056, .0102) if not big else (.0078, .0158)
            Lt = h * .19
            Lp = (h - Lt) * max(.06, min(1.0, reste))
            mb.cyl(pt(0, 0, 0), r0 * .97, Lt, '#e8dcc0', M=M, seg=12)                       # le tonc
            mb.disc(pt(0, -.0004, 0), r0 * .97, '#cdbb92', 12, M=Mc(F.rot_x(180)))
            for a_ in range(3):
                mb.torus(pt(0, -.0006, 0), r0 * (.28 + .27 * a_), .00045, '#9a835e', M=Mc(F.rot_x(180)), seg=12, sides=3)
            n_ = 9
            top_r = r0
            for k_ in range(n_):
                y0, y1 = Lt + Lp * k_ / n_, Lt + Lp * (k_ + 1) / n_
                u0, u1 = (y0 - Lt) / (h - Lt), (y1 - Lt) / (h - Lt)
                w0 = 1 + .035 * math.sin(k_ * 2.3)
                w1 = 1 + .035 * math.sin((k_ + 1) * 2.3)
                ra = (r0 * 1.06 + (r1 - r0 * 1.06) * u0) * w0
                rb = (r0 * 1.06 + (r1 - r0 * 1.06) * u1) * w1
                mb.cyl(pt(0, y0, 0), ra, y1 - y0, c1, M=M, seg=12, r2=rb, top=False, bottom=False)
                top_r = rb
            mb.capsule(pt(r0 * 1.04, Lt + .002, 0), pt(top_r * .99, Lt + Lp - .001, 0), .00065, dark(c1, .82))  # colle
            for k_ in range(4):                                                              # plis du papier
                a_ = 1.3 + k_ * 1.4
                yy = Lt + Lp * (.15 + .2 * k_)
                rr = r0 * 1.06 + (r1 - r0 * 1.06) * ((yy - Lt) / (h - Lt))
                mb.capsule(pt(math.cos(a_) * rr, yy, math.sin(a_) * rr),
                           pt(math.cos(a_ + .25) * rr, yy + Lp * .14, math.sin(a_ + .25) * rr), .0004, dark(c1, .9))
            if allume:
                mb.cyl(pt(0, Lt + Lp, 0), top_r * 1.01, .004, '#ff5a1a', M=M, seg=12)          # la braise
                mb.cyl(pt(0, Lt + Lp + .004, 0), top_r * .97, .005, '#8a8a8e', M=M, seg=10, r2=top_r * .6)   # cendre
            elif reste > .97:
                mb.cone(pt(0, Lt + Lp, 0), top_r * .92, h * .1, c1, M=M, seg=8)              # la torsade
                for k_ in range(3):
                    mb.capsule(pt(top_r * .5, Lt + Lp + h * (.02 + .025 * k_), 0),
                               pt(-top_r * .5, Lt + Lp + h * (.03 + .025 * k_), top_r * .2), .0005, dark(c1, .88))
            else:
                mb.disc(pt(0, Lt + Lp, 0), top_r, '#5a4a32', 12, M=M)
            if big:
                mb.cyl(pt(0, Lt + Lp * .45, 0), (r0 + r1) * .52, h * .05, c3, M=M, seg=12)
        elif f == 'cachet':
            _cachet_3d(mb, pt, M, w, h, d, c1, c2, c3, n=n if n is not None else p.cl)
        elif f == 'pochon':
            mb.box(pt(0, h / 2, 0), (w, h, d), '#eef2f8', M)
            mb.box(pt(0, h - .006, 0), (w * 1.02, .012, d * 1.2), '#d6262f', M)
            mb.box(pt(0, h * .35, 0), (w * .8, h * .5, d * 1.1), c1, M)
        elif f == 'buvard':
            mb.box(pt(0, h / 2, 0), (w, h, d), c1, M)
            mb.cyl(pt(0, h / 2, d / 2), w * .3, .002, c2, M=Mc(F.rot_x(90)), seg=12)
            mb.box(pt(0, h * .38, d / 2 + .002), (w * .3, .004, .002), c3, M)
        elif f == 'fiole':
            mb.cyl(pt(0, 0, 0), w / 2, h * .72, c1, M=M, seg=10)
            mb.cyl(pt(0, h * .72, 0), w * .3, h * .08, c1, M=M, seg=8)
            mb.cyl(pt(0, h * .8, 0), w * .38, h * .2, c3, M=M, seg=8)
        elif f == 'enceinte':
            mb.rbox(pt(0, h * .45, 0), (w, h * .9, d), .03, c1, M)
            for yy in (.28, .62):
                mb.disc(pt(0, h * yy, d * .51), w * .27, c2, 14, M=Mc(F.rot_x(90)))
                mb.disc(pt(0, h * yy, d * .52), w * .11, c3, 10, M=Mc(F.rot_x(90)))
            mb.rbox(pt(0, h * .93, 0), (w * .7, h * .06, d * .2), .01, '#1a1a22', M)
        elif f == 'pizza':
            mb.rbox(pt(0, .004, 0), (w, .008, d), .004, '#c9a26a', M)                       # carton
            for k_ in range(5):                                                             # la part (triangle)
                ww = w * .86 * (1 - k_ / 5.0)
                mb.box(pt(0, .013, -d * .42 + k_ * d * .17), (ww, .01, d * .18), c1, M)
            mb.capsule(pt(-w * .43, .016, -d * .42), pt(w * .43, .016, -d * .42), .009, '#d9a04a')
            for (px, pz) in ((-.03, -.02), (.02, -.035), (0, .02), (.035, -.005)):
                mb.cyl(pt(px, .018, pz), .011, .003, c2, M=M, seg=8)
            mb.rbox(pt(0, .015, 0), (w * 1.02, .024, d * 1.02), .006, '#eef2f8', M)           # film plastique
        elif f == 'kebab':
            mb.cyl(pt(0, 0, 0), w * .42, h * .78, c1, M=M, seg=10, r2=w * .5)               # alu
            mb.ell(pt(0, h * .8, 0), (w * .46, h * .1, w * .4), c2, M=M, seg=10, rings=5)    # pita
            mb.ell(pt(0, h * .86, .006), (w * .32, h * .06, w * .26), c3, M=M, seg=8, rings=4)  # salade
            mb.ell(pt(.01, h * .88, -.004), (w * .22, h * .04, w * .2), '#f4f2ee', M=M, seg=8, rings=4)  # sauce
        elif f == 'pot':
            mb.cyl(pt(0, 0, 0), w * .38, h * .92, c2, M=M, seg=14, r2=w * .48)
            mb.cyl(pt(0, h * .3, 0), w * .44, h * .36, c1, M=M, seg=14, r2=w * .47)          # étiquette
            mb.cyl(pt(0, h * .92, 0), w * .5, h * .06, c3, M=M, seg=14)                     # couvercle
        elif f == 'barquette':
            mb.rbox(pt(0, h * .4, 0), (w, h * .8, d), .012, '#e9eef4', M)                   # plastique
            mb.rbox(pt(0, h * .46, 0), (w * .88, h * .5, d * .82), .01, c1, M)              # la bouffe dedans
            for k_ in range(6):
                mb.ell(pt(-w * .3 + k_ * w * .12, h * .72, (k_ % 2 - .5) * d * .3), .012, c3, M=M, seg=6, rings=3)
            mb.rbox(pt(0, h * .86, 0), (w * 1.02, h * .08, d * 1.02), .01, '#f4f8fc', M)      # couvercle
            mb.box(pt(0, h * .9, d * .3), (w * .5, .004, d * .2), c2, M)
        elif f == 'viennoiserie':
            mb.rbox(pt(0, h * .5, 0), (w, h, d), .02, c1, M)
            for s_ in (-1, 1):
                mb.capsule(pt(s_ * w * .2, h * .98, -d * .4), pt(s_ * w * .2, h * .98, d * .4), .007, c2)
            mb.rbox(pt(0, h * .5, 0), (w * 1.06, h * 1.04, d * 1.06), .02, '#f4f2ee', M)      # sachet papier (léger)
        elif f == 'baguette':
            mb.capsule(pt(-w * .44, h * .5, 0), pt(w * .44, h * .5, 0), h * .5, c1)
            for k_ in range(5):
                xx = -w * .32 + k_ * w * .16
                mb.capsule(pt(xx - .018, h * .98, -.012), pt(xx + .018, h * .98, .012), .006, c3)
        elif f == 'banane':
            # un petit régime de 3 bananes bien courbées, la queue réunie d'un côté
            for b_, (dz, dy, s_) in enumerate(((-d * .28, 0, .95), (0, h * .12, 1.0), (d * .28, 0, .92))):
                pts_ = [(-w * .42 * s_, h * .8), (-w * .22 * s_, h * .32), (0, h * .18), (w * .22 * s_, h * .3),
                        (w * .4 * s_, h * .62)]
                for (x0_, y0_), (x1_, y1_) in zip(pts_[:-1], pts_[1:]):
                    mb.capsule(pt(x0_, y0_ + dy, dz), pt(x1_, y1_ + dy, dz), h * .2, c1)
                mb.ell(pt(w * .41 * s_, h * .64 + dy, dz), (.006, .006, .006), c2, M=M, seg=6, rings=3)
            mb.capsule(pt(-w * .42, h * .82, -d * .28), pt(-w * .5, h * .95, 0), .007, c3)
            mb.capsule(pt(-w * .42, h * .82 + h * .12, 0), pt(-w * .5, h * .95, 0), .007, c3)
            mb.capsule(pt(-w * .42, h * .82, d * .28), pt(-w * .5, h * .95, 0), .007, c3)
        elif f == 'pomme':
            mb.ell(pt(0, h * .45, 0), (w * .5, h * .45, d * .5), c1, M=M, seg=14, rings=8)
            mb.ell(pt(-w * .15, h * .6, d * .3), (w * .14, h * .14, .01), '#ff7a6a', M=M, seg=8, rings=4)
            mb.cyl(pt(0, h * .85, 0), .004, .022, c3, M=M, seg=6)
            mb.ell(pt(.012, h * .97, 0), (.014, .004, .008), c2, M=M, seg=6, rings=3)
        elif f == 'snus':                                       # V15 : la boîte ronde de snus
            mb.cyl(pt(0, 0, 0), w / 2, h * .62, c2, M=M, seg=seg + 4)
            mb.cyl(pt(0, h * .55, 0), w / 2 + .002, h * .45, c1, M=M, seg=seg + 4)
            mb.cyl(pt(0, h * .99, 0), w * .38, .002, mix(c1, '#ffffff', .35), M=M, seg=seg + 4)
            mb.cyl(pt(0, h * .62, 0), w / 2 + .003, .003, dark(c1, .7), M=M, seg=seg + 4)
        elif f == 'puff':                                       # V15 : la puff jetable (deux couleurs, embout)
            mb.rbox(pt(0, h * .42, 0), (w, h * .84, d), .008, c1, M)
            mb.rbox(pt(0, h * .6, 0), (w * 1.01, h * .42, d * 1.01), .008, c2, M)
            mb.rbox(pt(0, h * .92, 0), (w * .62, h * .16, d * .72), .005, '#1c1c24', M)
            mb.box(pt(0, h * .25, d * .51), (w * .6, h * .1, .001), '#ffffff', M)
        elif f == 'cuillere':                                   # V31 : la cuillère tordue du SDF
            mb.cyl(pt(0, 0, 0), .0045, h * .68, '#b9bcc6', M=M, seg=8, r2=.0035)
            mb.ell(pt(0, h * .82, 0), (w * .5, h * .17, .006), '#c9ccd6', M=M, seg=12, rings=6)
            mb.ell(pt(0, h * .8, .002), (w * .38, h * .12, .003), '#8a8e9a', M=M, seg=10, rings=4)
            mb.ell(pt(0, .01, 0), (.007, .014, .004), '#9a9eaa', M=M, seg=8, rings=4)
            mb.ell(pt(0, h * .86, .004), (w * .2, h * .05, .002), '#7a5a3a', M=M, seg=8, rings=3)   # un reste de raviolis
        elif f == 'ordonnance':                                 # V31 : l'ordonnance (fausse) de Zauzeil
            mb.box(pt(0, h / 2, 0), (w, h, d), '#f6f4ee', M)
            mb.box(pt(0, h * .9, d * .55), (w * .8, h * .06, .001), c1, M)
            for k in range(6):
                mb.box(pt(-w * .08 + (k % 2) * w * .05, h * (.7 - k * .09), d * .55), (w * (.62 - .1 * (k % 3)), .004, .001),
                       '#3a4a8a', M)
            mb.box(pt(w * .22, h * .12, d * .55), (w * .3, h * .08, .001), '#2a6ad8', M)        # le tampon (illisible)
        elif f == 'boite_benzo':                                # V31 : la boîte de benzos (blister dedans)
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .003, '#f4f6fa', M)
            mb.box(pt(0, h * .62, d * .51), (w * .9, h * .3, .001), c1, M)
            mb.box(pt(-w * .3, h * .25, d * .51), (w * .3, h * .2, .001), c2, M)
            mb.box(pt(w * .35, h * .3, d * .51), (w * .12, h * .4, .001), '#2bd06a', M)
        elif f == 'boule_rita':                                 # V31 : les boules de Ritaline (blanches, crayeuses)
            nb = max(1, min(3, int(round(n if n is not None else p.cl))))
            for k in range(nb):
                a_ = k * 2.1
                mb.ell(pt(math.cos(a_) * w * .22 * (nb > 1), h * .4, math.sin(a_) * w * .22 * (nb > 1)), (.016, .015, .016),
                       '#f6f6f2', M=M, seg=10, rings=6)
                mb.ell(pt(math.cos(a_) * w * .22 * (nb > 1) + .005, h * .5, math.sin(a_) * w * .22 * (nb > 1)),
                       (.006, .005, .006), '#ffffff', M=M, seg=6, rings=3)
        elif f == 'paille':
            for k in range(3):
                x = (k - 1) * .012
                mb.cyl(pt(x, 0, 0), .0035, h, c1, M=M, seg=8)
                for j in range(6):
                    mb.cyl(pt(x, .01 + j * h / 6, 0), .0037, h / 14, c2, M=M, seg=8)
            mb.rbox(pt(0, h * .4, 0), (w, h * .5, d), .004, '#eaf2ff', M)
        elif f == 'briquet':
            mb.rbox(pt(0, h * .42, 0), (w, h * .84, d), .008, c1, M)
            mb.rbox(pt(0, h * .92, 0), (w * .95, h * .16, d * .95), .004, c2, M)
            mb.cyl(pt(-w * .15, h * .93, 0), .008, .006, '#4a4a5a', M=Mc(F.rot_x(90)), seg=8)
        else:
            mb.rbox(pt(0, h / 2, 0), (w, h, d), .02, c1, M)
    # ------- decors
    for d in decos(p):
        k = d[0]
        if k == 'b' and f in PROFILS:
            y0, y1 = d[1] * H, d[2] * H
            rr = max(rayon_a(f, y0), rayon_a(f, y1), rayon_a(f, (y0 + y1) / 2)) + .0025
            mb.cyl(pt(0, y0, 0), rr, y1 - y0, d[3], M=M, seg=seg, top=False)
        elif k == 'b':
            w, h, dd = BOITES.get(f, (.1, .2, .1))
            y0, y1 = d[1] * H, d[2] * H
            mb.box(pt(0, (y0 + y1) / 2, 0), (w + .004, y1 - y0, dd + .004), d[3], M)
        elif k in ('e', 'x', 'v'):
            y0, y1 = d[1] * H, d[2] * H
            ym = (y0 + y1) / 2
            if f in PROFILS:
                R = max(rayon_a(f, y0), rayon_a(f, y1), rayon_a(f, ym)) + .002
                if k == 'e':
                    for kk in (-1, 0, 1):
                        a = math.radians(kk * 34)
                        wf = 2 * R * math.tan(math.radians(17.5))
                        Ml = F.rot_y(kk * 34)
                        c = (math.sin(a) * (R + .001), ym, math.cos(a) * (R + .001))
                        mb.box(pt(*c), (wf, y1 - y0, .003), d[3], Mc(Ml))
                else:
                    sl = .55 * R
                    if k == 'x':
                        poly = [(-sl, y0), (sl, y0 + (y1 - y0) * .45), (sl, y1), (-sl, y0 + (y1 - y0) * .55)]
                    else:
                        poly = [(-.28 * R, y0), (.28 * R, y0), (.28 * R, y1), (-.28 * R, y1)]
                    _poly(mb, poly, R + .004, d[3], M, o)
            else:
                w, h, dd = BOITES.get(f, (.1, .2, .1))
                ww = w * (.86 if k == 'e' else .3)
                if k == 'x':
                    _poly(mb, [(-w * .45, y0), (w * .45, ym), (w * .45, y1), (-w * .45, ym)], dd / 2 + .003, d[3], M, o)
                else:
                    mb.box(pt(0, ym, dd / 2 + .001), (ww, y1 - y0, .004), d[3], M)
        elif k in ('d', 's', 'l', 't', 'h', 'r', 'k'):
            y = d[1] * H
            R = rayon_a(f, y)
            s = d[2] * (R if f in PROFILS else BOITES.get(f, (.1, .2, .1))[0] / 2)
            pts2 = [(x, yy + y) for x, yy in _embleme(k, s)]
            if k == 'r':
                mb.disc(pt(0, y, R + .005), s, d[3], 16, M=Mc(F.rot_x(90)), r_in=s * .65)
            else:
                _poly(mb, pts2, R + .005, d[3], M, o)
        elif k == 'w':
            y = d[1] * H
            n = d[4] if len(d) > 4 else 1
            for i in range(n):
                yy = y - i * .012
                R = rayon_a(f, yy)
                ww = d[2] * (R if f in PROFILS else BOITES.get(f, (.1, .2, .1))[0] / 2) * (1 - i * .2)
                _poly(mb, [(-ww, yy - .003), (ww, yy - .003), (ww, yy + .003), (-ww, yy + .003)], R + .006, d[3], M, o)
        elif k == 'p':
            y = d[1] * H
            R = rayon_a(f, y)
            for xx in (-.45, 0, .45):
                pts2 = [(x + xx * R, yy + y) for x, yy in _embleme('d', R * .16)]
                _poly(mb, pts2, R * math.cos(xx * .9) + .005, d[2], M, o)
        elif k == 'c':
            b = PROFILS.get(f, {}).get('bouchon', H)
            mb.ell(pt(.012, b + .006, 0), (.022, .012, .016), '#9fd84a', seg=8, rings=4)
        elif k == 'm':
            b = PROFILS.get(f, {}).get('bouchon', H)
            mb.cyl(pt(0, b, 0), .05, .008, d[1], M=M, seg=14, bottom=True)
            mb.cyl(pt(0, b + .008, 0), .026, .045, d[1], M=M, seg=12, r2=.018)
    return mb


# ---------------------------------------------------------------------------
#  ICONES 2D (catalogue) : meme dessin vu de face
# ---------------------------------------------------------------------------
_ICONES = {}


def icone(p, W=56, Hp=112):
    """image PIL RGBA du produit vu de face (meme forme, memes couleurs que le modele 3D)."""
    key = (p.key, W, Hp)
    if key in _ICONES:
        return _ICONES[key]
    from PIL import Image, ImageDraw
    S = 4
    img = Image.new('RGBA', (W * S, Hp * S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    f = p.forme
    H = hauteur_forme(f)
    halfw = largeur(p) / 2
    ppm = min((Hp - 6) / H, (W - 6) / (2 * halfw)) * S
    cx, by = W * S / 2, (Hp - 3) * S

    def P2(x, y):
        return (cx + x * ppm, by - y * ppm)

    def c255(c, a=255):
        r, g, b = rgb(c)
        return (int(r * 255), int(g * 255), int(b * 255), a)

    # --- silhouette
    if f in PROFILS:
        info = PROFILS[f]
        pts = info['p']
        b = info.get('bouchon', 9)
        for (y0, r0), (y1, r1) in zip(pts[:-1], pts[1:]):
            col = p.c1
            if info.get('alu') and (y1 <= .0101 or y0 >= H - .025):
                col = _ALU
            if y0 >= b - 1e-6:
                col = p.cap or p.c3
            dr.polygon([P2(-r0, y0), P2(r0, y0), P2(r1, y1), P2(-r1, y1)], fill=c255(col))
        if 'collerette' in info:
            cy = info['collerette']
            for d in decos(p):
                if d[0] == 'o':
                    r0, r1 = rayon_a(f, cy) + .003, rayon_a(f, b) + .003
                    dr.polygon([P2(-r0, cy), P2(r0, cy), P2(r1, b + .004), P2(-r1, b + .004)], fill=c255(d[1]))
        if f == 'gobelet':
            dr.rectangle([P2(-.067, .168), P2(.067, .15)], fill=c255('#3a2a30'))
        if f == 'tube':
            dr.rectangle([P2(-.047, .28), P2(.047, .26)], fill=c255(p.c2))
    else:
        w, h, d = BOITES.get(f, (.1, .2, .1))
        cap = p.cap or p.c3
        if f in ('carree', 'plate'):
            dr.rounded_rectangle([P2(-w / 2, h), P2(w / 2, 0)], radius=int(.018 * ppm), fill=c255(p.c1))
            dr.polygon([P2(-min(w, d) * .42, h), P2(min(w, d) * .42, h), P2(.021, h + .035), P2(-.021, h + .035)],
                       fill=c255(p.c1))
            dr.rectangle([P2(-.02, h + .08), P2(.02, h + .035)], fill=c255(p.c1))
            dr.rectangle([P2(-.025, h + .12), P2(.025, h + .08)], fill=c255(cap))
        elif f == 'flasque':
            dr.rounded_rectangle([P2(-w / 2, h), P2(w / 2, 0)], radius=int(.02 * ppm), fill=c255(p.c1))
            dr.rectangle([P2(-.018, h + .04), P2(.018, h)], fill=c255(p.c1))
            dr.rectangle([P2(-.022, h + .07), P2(.022, h + .04)], fill=c255(cap))
        elif f == 'triangle':
            dr.rounded_rectangle([P2(-w / 2, h), P2(w / 2, 0)], radius=int(.02 * ppm), fill=c255('#e9edf3'))
            dr.rounded_rectangle([P2(-w * .375, h * .85), P2(w * .375, h * .15)], radius=int(.02 * ppm),
                                 fill=c255(p.c1))
            dr.rectangle([P2(-w / 2, h * .23), P2(w / 2, h * .17)], fill=c255(p.c2))
        elif f in ('joint', 'royal'):
            r1 = .013 if f == 'joint' else .021
            dr.polygon([P2(-.006, 0), P2(.006, 0), P2(r1, h * .88), P2(0, h), P2(-r1, h * .88)], fill=c255(p.c1))
            dr.rectangle([P2(-.007, h * .18), P2(.007, 0)], fill=c255(p.c2))
        elif f == 'fiole':
            dr.rounded_rectangle([P2(-w / 2, h * .72), P2(w / 2, 0)], radius=int(.006 * ppm), fill=c255(p.c1))
            dr.rectangle([P2(-w * .38, h), P2(w * .38, h * .78)], fill=c255(p.c3))
        elif f == 'cachet':
            _cachet_icone(img, dr, P2, ppm, w, h, p)
        elif f == 'snus':
            dr.ellipse([P2(-w / 2, h * 2.2), P2(w / 2, -h * .2)], fill=c255(p.c2))
            dr.ellipse([P2(-w * .47, h * 2.1), P2(w * .47, h * .15)], fill=c255(p.c1))
            dr.ellipse([P2(-w * .2, h * 1.35), P2(w * .2, h * .9)], fill=c255(mix(p.c1, '#ffffff', .4)))
        elif f == 'puff':
            dr.rounded_rectangle([P2(-w / 2, h * .84), P2(w / 2, 0)], radius=int(.008 * ppm), fill=c255(p.c1))
            dr.rounded_rectangle([P2(-w / 2, h * .8), P2(w / 2, h * .4)], radius=int(.008 * ppm), fill=c255(p.c2))
            dr.rounded_rectangle([P2(-w * .3, h), P2(w * .3, h * .84)], radius=int(.004 * ppm), fill=c255('#1c1c24'))
        elif f == 'cuillere':
            dr.rounded_rectangle([P2(-.0045, h * .7), P2(.0045, 0)], radius=int(.003 * ppm), fill=c255('#b9bcc6'))
            dr.ellipse([P2(-w / 2, h), P2(w / 2, h * .64)], fill=c255('#c9ccd6'))
            dr.ellipse([P2(-w * .36, h * .94), P2(w * .36, h * .7)], fill=c255('#8a8e9a'))
        elif f == 'ordonnance':
            dr.rectangle([P2(-w / 2, h), P2(w / 2, 0)], fill=c255('#f6f4ee'))
            dr.rectangle([P2(-w * .4, h * .95), P2(w * .4, h * .86)], fill=c255(p.c1))
            for k in range(5):
                dr.rectangle([P2(-w * .38, h * (.74 - k * .11)), P2(w * (.3 - .08 * (k % 2)), h * (.72 - k * .11))],
                             fill=c255('#3a4a8a'))
            dr.ellipse([P2(w * .08, h * .2), P2(w * .42, 0.02)], outline=c255('#2a6ad8'), width=max(2, int(ppm * .002)))
        elif f == 'boite_benzo':
            dr.rounded_rectangle([P2(-w / 2, h), P2(w / 2, 0)], radius=int(.003 * ppm), fill=c255('#f4f6fa'))
            dr.rectangle([P2(-w * .45, h * .78), P2(w * .45, h * .47)], fill=c255(p.c1))
            dr.rectangle([P2(-w * .45, h * .35), P2(-w * .15, h * .15)], fill=c255(p.c2))
        elif f == 'boule_rita':
            dr.ellipse([P2(-w * .42, h * .95), P2(w * .42, h * .05)], fill=c255('#f6f6f2'), outline=c255('#c9c6bc'),
                       width=max(2, int(ppm * .0015)))
            dr.ellipse([P2(-w * .12, h * .8), P2(w * .08, h * .62)], fill=c255('#ffffff'))
        elif f == 'pochon':
            dr.rectangle([P2(-w / 2, h), P2(w / 2, 0)], fill=c255('#eef2f8'))
            dr.rectangle([P2(-w * .4, h * .6), P2(w * .4, h * .1)], fill=c255(p.c1))
            dr.rectangle([P2(-w / 2, h), P2(w / 2, h - .012)], fill=c255('#d6262f'))
        elif f == 'buvard':
            dr.rectangle([P2(-w / 2, h), P2(w / 2, 0)], fill=c255(p.c1))
            dr.ellipse([P2(-w * .3, h * .8), P2(w * .3, h * .2)], fill=c255(p.c2))
        elif f == 'briquet':
            dr.rounded_rectangle([P2(-w / 2, h * .84), P2(w / 2, 0)], radius=int(.008 * ppm), fill=c255(p.c1))
            dr.rectangle([P2(-w * .47, h), P2(w * .47, h * .84)], fill=c255(p.c2))
        else:
            rad = .03 if f.startswith('sachet') or f == 'blague' else (.004 if 'paquet' in f or f == 'boite_ciga' else .008)
            dr.rounded_rectangle([P2(-w / 2, h), P2(w / 2, 0)], radius=int(rad * ppm), fill=c255(p.c1))
            if f.startswith('sachet'):
                dr.rectangle([P2(-w * .51, h + .01), P2(w * .51, h - .01)], fill=c255(dark(p.c1, .85)))
                dr.rectangle([P2(-w * .51, .015), P2(w * .51, -.005)], fill=c255(dark(p.c1, .85)))
            if f == 'barre':
                dr.rectangle([P2(-w * .5, h * 1.05), P2(-w * .44, -h * .05)], fill=c255(dark(p.c1, .85)))
                dr.rectangle([P2(w * .44, h * 1.05), P2(w * .5, -h * .05)], fill=c255(dark(p.c1, .85)))
    # --- decors
    for d in decos(p):
        k = d[0]
        if k == 'b':
            y0, y1 = d[1] * H, d[2] * H
            hw = max(demi_largeur(f, y0), demi_largeur(f, y1), demi_largeur(f, (y0 + y1) / 2)) + .002
            dr.rectangle([P2(-hw, y1), P2(hw, y0)], fill=c255(d[3]))
        elif k == 'e':
            y0, y1 = d[1] * H, d[2] * H
            hw = min(demi_largeur(f, y0), demi_largeur(f, y1)) * (.82 if f in PROFILS else .86)
            dr.rectangle([P2(-hw, y1), P2(hw, y0)], fill=c255(d[3]))
        elif k == 'x':
            y0, y1 = d[1] * H, d[2] * H
            hw = demi_largeur(f, (y0 + y1) / 2) * (.55 if f in PROFILS else .9)
            ym = (y0 + y1) / 2
            dr.polygon([P2(-hw, y0), P2(hw, y0 + (y1 - y0) * .45), P2(hw, y1), P2(-hw, y0 + (y1 - y0) * .55)],
                       fill=c255(d[3]))
        elif k == 'v':
            y0, y1 = d[1] * H, d[2] * H
            hw = demi_largeur(f, (y0 + y1) / 2) * .28
            dr.rectangle([P2(-hw, y1), P2(hw, y0)], fill=c255(d[3]))
        elif k in ('d', 's', 'l', 't', 'h', 'r', 'k'):
            y = d[1] * H
            R = rayon_a(f, y) if f in PROFILS else BOITES.get(f, (.1, .2, .1))[0] / 2
            s = d[2] * R
            pts2 = [P2(x, yy + y) for x, yy in _embleme('d' if k == 'r' else k, s)]
            if k == 'r':
                dr.polygon(pts2, outline=c255(d[3]), width=max(2, int(s * ppm * .35)))
            else:
                dr.polygon(pts2, fill=c255(d[3]))
        elif k == 'w':
            y = d[1] * H
            n = d[4] if len(d) > 4 else 1
            for i in range(n):
                yy = y - i * .012
                R = rayon_a(f, yy) if f in PROFILS else BOITES.get(f, (.1, .2, .1))[0] / 2
                ww = d[2] * R * (1 - i * .2)
                dr.rectangle([P2(-ww, yy + .003), P2(ww, yy - .003)], fill=c255(d[3]))
        elif k == 'p':
            y = d[1] * H
            R = rayon_a(f, y) if f in PROFILS else BOITES.get(f, (.1, .2, .1))[0] / 2
            for xx in (-.45, 0, .45):
                dr.polygon([P2(x + xx * R, yy + y) for x, yy in _embleme('d', R * .16)], fill=c255(d[2]))
        elif k == 'c':
            b = PROFILS.get(f, {}).get('bouchon', H)
            dr.ellipse([P2(-.01, b + .02), P2(.034, b - .006)], fill=c255('#9fd84a'))
        elif k == 'm':
            b = PROFILS.get(f, {}).get('bouchon', H)
            dr.rectangle([P2(-.05, b + .008), P2(.05, b)], fill=c255(d[1]))
            dr.polygon([P2(-.026, b + .008), P2(.026, b + .008), P2(.018, b + .053), P2(-.018, b + .053)],
                       fill=c255(d[1]))
    # --- ombrage cylindrique + reflet
    a = np.asarray(img).astype(np.float32)
    xs = (np.arange(W * S) - cx) / max(1.0, halfw * ppm)
    if f in PROFILS:
        sh = .7 + .38 * np.cos(np.clip(xs * 1.25 + .35, -1.6, 1.6))
    else:
        sh = np.where(np.abs(xs) > .92, .78, 1.0) * (1.0 - .08 * xs)
    a[:, :, :3] *= sh[None, :, None]
    hl = np.exp(-((xs + .42) / .12) ** 2) * (60 if f in PROFILS else 25)
    a[:, :, :3] += hl[None, :, None] * (a[:, :, 3:4] > 0)
    a = np.clip(a, 0, 255).astype(np.uint8)
    img = Image.fromarray(a, 'RGBA').resize((W, Hp), Image.LANCZOS)
    _ICONES[key] = img
    return img
