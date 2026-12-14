# -*- coding: utf-8 -*-
"""
ACTIONS DU JOUEUR : touches, interactions (parler, s'asseoir, crier, pousser, lancer), aides.
Sorti de nuit_en_ville.py en version 17. « G » est le module principal : G.joueur, G.PERSOS, G.JS...
"""
import sys
import os
import math
from types import SimpleNamespace
import random
from ursina import *
from panda3d.core import Filename, AntialiasAttrib, loadPrcFileData, TransparencyAttrib
import reglages as RG
import perf
import rendu as RD
import formes as F
import physique as Ph
import persos as PS
import decor as D
import ivresse as IVM
import boissons as BO
import numpy as np

G = sys.modules['__main__']


def tient(action):
    for k in G.CFG['touches'][action]:
        if k and held_keys[k]:
            return True
    return False


def est(action, key):
    k = key[:-5] if key.endswith(' down') and not key.startswith('scroll') else key
    return k in G.CFG['touches'][action] and k != ''


def relache(action, key):
    if key in ('scroll up',) or not key.endswith(' up'):
        return False
    k = key[:-3]
    return k in G.CFG['touches'][action] and k != ''


def nt(action):
    return RG.nom_touche(G.CFG['touches'][action][0])


def dist_j(p):
    return math.hypot(G.joueur.x - p.x, G.joueur.z - p.z)


def minijeu():
    """V15 : dans un mini-jeu, on est dans sa bulle (personne ne peut t'interrompre)."""
    return G.minijeu_bulle.actif()


def nearest_interaction():
    j = G.joueur
    if G.roulage.actif() or G.trace_coke.actif() or G.cle_coke.actif() or G.taz_jeu.actif() or G.delires.actif():
        return None
    if j.etat != 'ok' or G.JS['arrete'] or G.soiree.ETAT['vomi_t'] > 0:
        return None
    if G.JS['sitting']:
        return ('Se lever', stand_up)
    if G.objets.ETAT['monte'] is not None:
        return ('Descendre', G.objets.descendre)
    cands = list(G.magasin.interactions(j)) + G.objets.interactions(j) + G.boite.interactions(j)
    cands += G.club.interactions(j)
    cands += G.toilettes.interactions(j)
    cands += G.papiers.interactions(j)
    cands += G.livraison.interactions(j)
    cands += G.activites.interactions(j)
    cands += G.pharmacie.interactions(j)          # V31 : Baltazar, la porte de la pharmacie
    if G.appart.pres_de_la_porte(j):
        if G.papiers.ETAT['cles']:
            cands.append((.3, 'Rentrer chez toi', lambda: G.appart.entrer(retour=True)))
        else:
            cands.append((.3, 'Rentrer chez toi (tu n\'as plus tes clés)', lambda: G.papiers.pas_de_cles('rentrer')))
    cands += G.gens.interactions_enceintes(j)
    t = G.magasin.tenu()
    m, dm = G.gens.megot_proche(j)
    if m is not None:
        cands.append((dm, 'Ramasser le mégot (pas encore fini)', m.ramasser))
    d = dist_j(G.bouncer)
    if d < 2.8 and G.bouncer.etat == 'ok':
        cands.append((d - .8, 'Parler au videur', G.dialogues.parler_videur))
    for b in G.BANCS:
        d = math.hypot(b.x - j.x, b.z - j.z)
        if d < 1.7:
            cands.append((d, "S'asseoir", lambda b=b: sit(b)))
    for p in G.NPCS:
        if p is G.bouncer or p is G.gerant or p.etat != 'ok' or not p.actif or G.combat.en_bagarre(p):
            continue
        d = dist_j(p)
        marl = getattr(p, 'marl', False)
        if marl and d < 2.8:                          # V31 : Marl, assis derrière sa table : on lui parle par-dessus
            cands.append((d - .9, 'Parler à Marl', lambda p=p: G.dialogues.parler(p)))
            continue
        if d < 2.1:
            if getattr(p, 'ind', None) is not None and p.role != 'danseur' or (p.role == 'danseur' and G.JS['in_club']):
                if getattr(p, 'dealer', False):
                    cands.append((d + .3, 'Parler au type louche (Jordan)', lambda p=p: G.substances.parler_dealer(p)))
                elif getattr(p, 'ind', None) is not None:
                    cands.append((d + .3, 'Parler à ' + p.ind['prenom'], lambda p=p: G.dialogues.parler(p)))
            elif p is G.old:
                cands.append((d + .3, 'Parler à Papi Lucien', G.dialogues.parler_vieux))
            elif p is G.barman:
                cands.append((d + .3, 'Parler au barman', G.dialogues.parler_serveur))
            elif p.talk_lines:
                cands.append((d + .3, 'Parler', lambda p=p: parler(p)))
    if cands:
        c = min(cands, key=lambda c: c[0])
        return (c[1], c[2])
    if t:
        return ('Poser ' + t.nom_affiche(), G.magasin.poser)
    return None


def parler(p):
    r = G.soiree.reaction_pnj(p)
    p.dire(r if r else G.rng.choice(p.talk_lines), 3.5)
    p.geste, p.gt, p.geste_dur = 'parle', 0.0, 2.5


def sit(b):
    G.JS['sitting'] = b
    j = G.joueur
    j.vx = j.vz = 0
    j.x, j.z = b.x + b.fwd[0] * .05, b.z + b.fwd[2] * .05
    j.yaw = b.rot
    j.assis = True
    if b.in_park:
        G.complete('banc')


def stand_up():
    b = G.JS['sitting']
    if not b:
        return
    G.JS['sitting'] = None
    G.joueur.assis = False
    G.joueur.x, G.joueur.z = b.x + b.fwd[0] * .9, b.z + b.fwd[2] * .9


def talk_bouncer():
    if G.nuit.entree_fermee() and not G.JS['allowed']:          # V19 : plus personne n'entre après 4 h 30
        G.bouncer.dire(G.rng.choice(["C'est fini pour ce soir. Rentre chez toi.", "Complet. On ferme bientôt.",
                                     "Il est quelle heure, là ? Voilà. Rentre."]), 3)
        return
    if G.JS['allowed']:
        G.bouncer.dire('Vas-y, entre. Amuse-toi bien.', 3)
        return
    t = G.magasin.tenu()
    if t and t.p and t.p.key == 'cafe':
        t.detruire()
        G.magasin._equiper()
        G.bouncer.dire("Un café ! T'es un bon, toi. Vas-y, entre.", 4, '#7dffb0')
        G.JS['allowed'] = True
        G.club_door[4] = False
        G.maj_boites()
        G.bouncer.home = (-10.4, 29.8, 180)
        G.bouncer.retour = True
        G.boite.sortir_file()
        G.dialogues.fermer()
        G.combat.madness(30, 'Soudoyer le videur avec un café')
        G.UI.notif('Le videur te laisse passer !', color.hex('#ffb3a0'))
    elif G.soiree.IV.etat >= 6:
        G.bouncer.dire("Toi, t'es beaucoup trop bourré pour rentrer. Même avec un café.", 3.5)
    elif t:
        G.bouncer.dire("C'est quoi ça ? Moi je veux un CAFÉ.", 3.5)
    else:
        G.bouncer.dire("Pas ce soir. Ramène-moi un café du Pakpak, on en reparle.", 4.5)


def crier():
    if G.JS['shout_cd'] > 0 or G.joueur.etat != 'ok':
        return
    G.JS['shout_cd'] = .8
    e = G.soiree.IV.etat
    G.joueur.dire('HÉ !' if e < 4 else G.rng.choice(['HÉÉÉÉ !!', 'WOUHOUUU !', 'JE VOUS AIIIME !', 'YOUHOU !',
                                                 'LA NUIT EST À NOUUUS !', 'JE SUIS LE ROI DU TROTTOIIIR !',
                                                 'ON VA TOUS AU VELOURS !']), 1.4, '#ffd34d')
    G.combat.madness(3 if e < 4 else 8, 'Crier dans la rue')
    # V29 : mains en porte-voix (ou poing levé quand on est bourré) au lieu du sursaut
    G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = ('crie', 0.0, 1.1) if e < 4 else ('crie_joie', 0.0, 1.4)
    scared_queue = False
    for p in G.NPCS:
        if dist_j(p) < 7 and p.actif:
            p.sursaut()
            if p in G.QUEUE:
                scared_queue = True
    if scared_queue:
        G.complete('crier')
    if G.magasin.ETAT['dans_pak']:
        G.magasin.attention(3.0, "Oh ! On crie pas dans mon magasin !")


def lancer_objet():
    j = G.joueur
    if j.etat != 'ok' or G.JS['sitting'] or G.JS['arrete']:
        return
    if G.magasin.tenu() is None:
        G.UI.notif("Tu ne tiens rien à lancer.", color.hex('#c8bfae'), 1.6)
        return
    j.yaw = G.cam_state['yaw']
    G.son.jouer('whoosh', (j.x, 1.4, j.z), .5, rate=1.2)
    G.magasin.lancer()


def pousser():
    j = G.joueur
    if j.etat != 'ok' or G.JS['sitting'] or G.JS['arrete']:
        return
    j.yaw = G.lerp_angle(j.yaw, G.cam_state['yaw'], .7)
    G.JS['pushed'] = True
    j.geste, j.gt, j.geste_dur = 'pousse', 0.0, .35
    a = math.radians(j.yaw)
    fx, fz = math.sin(a), math.cos(a)
    if math.hypot(j.x - D.DATA['pyramide'][0], j.z - D.DATA['pyramide'][2]) < 1.6:
        G.magasin.pyramide_tombe(fx * 4, fz * 4)
    best, bs = None, -1
    for p in G.NPCS:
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
        G.objets.coup_de_pied(j, fx, fz)
        return
    j.yaw = math.degrees(math.atan2(best.x - j.x, best.z - j.z))
    a = math.radians(j.yaw)
    fx, fz = math.sin(a), math.cos(a)
    if best.lourd > 1.5:
        best.secouer((fx * 3, 0, fz * 3))
        best.dire(G.rng.choice(["Tu fais quoi là ?", "Non.", "Essaie encore pour voir."]), 2.5)
        j.ko(2.0, (-fx * 9, 5, -fz * 9))
        G.secousse(1.0)
        G.combat.madness(80, 'Pousser le videur')
        G.dialogues.ETAT['videur']['humeur'] -= 2
        return
    if best.ko(2.3, (fx * 8.5, 3.6, fz * 8.5), par_joueur=True):
        best.dire(G.rng.choice(G.AIE_LINES), 1.8, '#ff9a9a')
        G.compter_ko(best)
        G.combat.madness(15, 'Pousser quelqu\'un')
        if getattr(best, 'ind', None):
            best.ind['relation'] -= 1
            if best.ind['agr'] > .6 and G.rng.random() < .5:
                G.combat.bagarre(best)
        G.secousse(.35)
        if best is G.gerant:
            G.magasin.GS['susp'] = 1.0
        if best.role == 'flic':
            best.dire("Outrage à agent !", 2, '#a0d8ff')


def renverse_joueur():
    G.combat.degats(50, None, '* BOUM *', cause='Renversé par une voiture')
    G.JS['deaths'] += 1
    G.JS['road_north'] = False
    G.UI.notif('BOUM ! Regarde avant de traverser...', color.hex('#ff6b6b'), 2.4)
    G.UI.morts.text = 'Renversé %d fois' % G.JS['deaths']
    G.secousse(1.4)
    t = G.magasin.tenu()
    if t:
        G.magasin.retirer(t)
        m = G.joueur.rig.main_d
        t.ent.scale = 1
        t.lancer(Vec3(m[0], m[1], m[2]), Vec3(random.uniform(-4, 4), 7, random.uniform(-4, 4)))


def ntc(action):
    k = G.CFG['touches'][action][0]
    return G._COURT.get(k, RG.nom_touche(k))


def peut_rouler_ici():
    """rouler : assis sur un banc avec le matos, ou debout si on a assez d'expérience."""
    if G.joueur.etat != 'ok' or G.objets.ETAT.get('monte') or not G.roulage.a_de_quoi_rouler():
        return False
    return bool(G.JS['sitting']) or G.roulage.peut_rouler_debout()


def aides_contexte():
    """petites aides en bas de l'ecran : ce que font les touches MAINTENANT (objet en main, vehicule...)."""
    j = G.joueur
    if j.etat != 'ok' or G.soiree.ETAT['coma']:
        return ()
    if G.JS['sitting']:
        return ((ntc('rouler'), 'Rouler'),) if peut_rouler_ici() else ()
    v = G.objets.ETAT['monte']
    if v is not None:
        return ((ntc('crier'), 'Klaxon' if v.moby else ('Crier' if v.skate else 'Sonnette')),)
    out = []
    o = G.magasin.tenu()
    if o is not None and getattr(o, 'p', None) is not None:
        p = o.p
        nom = p.nom.split(' (')[0]
        sp = p.special
        if sp == 'clope':
            out.append((ntc('boire'), 'Fumer' if getattr(o, 'allumee', False) else
                        ('Allumer' if G.magasin.a_briquet() else 'Allumer (il te faut du feu)')))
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
        elif sp == 'benzo':                           # V31 : pharmacie.py
            out.append((ntc('boire'), 'Avaler un benzo'))
        elif sp == 'ritaline':
            out.append((ntc('boire'), 'Écraser et sniffer' if G.pharmacie.a_cuillere() else
                        'Écraser (il te faut une cuillère)'))
        elif sp == 'ordonnance':
            out.append((ntc('boire'), 'Lire l\'ordonnance'))
        elif G.briquet.est_briquet(o):
            out.append((ntc('boire') + ' maintenu', 'Flamme  ·  essence %s' % G.briquet.etiquette(o)))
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
    nd = G.delires.nb_dispo()
    if G.delires.actif():
        out.append((ntc('interagir'), 'Arrêter le délire'))
    elif nd:
        out.append((ntc('delire'), 'Délire (%d idée%s)' % (nd, 's' if nd > 1 else '')))
    if G.soiree.ETAT['vessie'] >= .5 and G.soiree.ETAT['pisse_t'] <= 0:
        out.append((ntc('pisser'), 'Pisser'))
    return tuple(out)
