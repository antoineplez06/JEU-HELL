# -*- coding: utf-8 -*-
"""
LA PARTIE : jouer, quitter, recommencer, réglages appliqués, tâches, objectif (flèche).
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


def on_change(key):
    if key == 'plein_ecran':
        window.fullscreen = G.CFG['plein_ecran']
    elif key == 'distance_camera':
        G.cam_state['dist'] = float(G.CFG['distance_camera'])
    elif key == 'limite_fps':
        G.appliquer_limite_fps()
    elif key == 'style_bd':
        G.render.set_shader_input('trame', .28 if G.CFG.get('style_bd', True) else 0.0)
    elif key == 'detail_persos':
        G.appliquer_detail_persos()
    G.UI.maj_aide()
    G.UI.appliquer_echelle()


def jouer():
    if not G.game['started'] and G.appart.ETAT['premiere'] and not G.TEST_MODE:
        G.appart.ETAT['premiere'] = False         # la soiree commence dans ta chambre
        G.appart.entrer()
        return
    G.UI.hud(True)
    G.game['t_start'] = G.game['t']
    if not G.game['started']:
        G.sauvegarde.debut_soiree()
        G.nuit.debut()
    G.game['started'] = True
    G.game['paused'] = False
    mouse.locked = True
    G.UI.set_prompt('')


def quitter():
    G.sauvegarde.sauver(force=True)
    application.quit()


def recommencer(suite=False):
    """on relance le jeu pour une nouvelle soirée (V19 : « suite » = on se réveille direct dans l'appart)."""
    import subprocess
    G.sauvegarde.sauver(force=True)
    args = [sys.executable, os.path.join(G.ICI, 'nuit_en_ville.py')] + [a for a in sys.argv[1:]
                                                                       if not a.startswith('--test') and a != '--suite']
    if suite:
        args.append('--suite')
    try:
        subprocess.Popen(args, cwd=G.ICI)
    except Exception as e:
        print('Impossible de relancer le jeu :', e)
    application.quit()


def au_depart():
    j = G.joueur
    if G.JS['sitting']:
        G.stand_up()
    j.etat = 'ok'
    j.reste_mou = False
    j.corps.force = 1.0
    j.x, j.z, j.yaw = G.SPAWN[0], G.SPAWN[1], 0
    j.vx = j.vz = 0.0
    j.corps.placer((j.x, 0, j.z), 0)
    G.cam_state['yaw'] = 0
    G.cam_pivot.position = Vec3(j.x, 1.15, j.z)


def teleporter_joueur(x, z, fondu=True):
    j = G.joueur
    if fondu and math.hypot(j.x - x, j.z - z) > 2.5:
        G.UI.fondu_noir()                         # V29 : le saut est caché par un petit passage au noir
    j.x, j.z = x, z
    j.vx = j.vz = 0.0
    j.y = 0.0
    if j.etat == 'ok':
        j.corps.placer((x, 0, z), j.yaw)


def mouse_reprendre():
    if G.game['started'] and not G.game['paused'] and not G.TEST_MODE:
        mouse.locked = True


def changer_look_joueur(L):
    """refait le perso du joueur avec une nouvelle tenue (en sortant de l'appart)."""
    j = G.joueur
    old = j.rig
    tenu_ = old.prop
    old.detruire()                               # V28 : avec les morceaux de tissu mobiles
    j.L = L
    j.rig = PS.Rig(G.perso_root, L, j.taille, G.ombre_root)
    if tenu_ is not None:
        j.rig.tenir(tenu_, old.prop_dy, getattr(old, 'prop_r', .02))
    if G.vue_fp.ETAT.get('init'):
        destroy(G.vue_fp.ETAT['root'])
        G.vue_fp.ETAT.update(init=False, actif=False, objet=None)
    G.magasin._equiper()


def resume_pause():
    e = G.soiree.IV.etat
    n, nom, desc, col = IVM.ETATS[e]
    return (nom, col, '%.2f g/L  ·  %s' % (G.soiree.IV.bac, G.magasin.BO_euros(G.magasin.ETAT['argent'])),
            G.combat.titre_madness(), 'Madness %d  ·  %d PV' % (G.combat.MAD['score'], G.combat.PV['pv']))


def ouvrir_competences():
    if not G.game['started'] or G.UI.ouvert:
        return
    G.game['paused'] = True
    mouse.locked = False
    G.UI.competences()


def complete(key):
    if G.DONE[key]:
        return
    G.DONE[key] = True
    G.UI.cocher(key)
    G.UI.notif('Tâche accomplie : ' + dict(G.TASKS)[key])
    if all(G.DONE.values()):
        G.JS['all_done'] = True
        G.UI.gros('NIVEAU 1 TERMINÉ !', 'Bravo ! Tu peux continuer à te balader.', color.hex('#7dffb0'), 6)


def compter_ko(p):
    if p is G.joueur or p.role == 'flic':
        return
    G.memoire.lien(p, 'ko_donne')                 # V20 : il s'en souviendra
    G.JS['ko_count'] += 1
    n = min(G.JS['ko_count'], G.BONUS_N)
    if G.JS['ko_count'] >= G.BONUS_N and not G.JS['bonus_done']:
        G.JS['bonus_done'] = True
        G.UI.notif('Bonus accompli : quel chaos !', color.hex('#ffd166'))
    G.UI.bonus('Bonus : faire tomber %d personnes (%d/%d)' % (G.BONUS_N, n, G.BONUS_N), G.JS['bonus_done'])


def objectif():
    j = G.joueur
    if G.police.P['actif']:
        return ('Fuis la police !', j.x - (G.police.FLICS[0].x - j.x), j.z - (G.police.FLICS[0].z - j.z))
    lv = G.livraison.objectif()
    if lv is not None:
        return lv
    cands = []
    t = G.magasin.tenu()
    if not G.DONE['pakpak']:
        cands.append(('Pakpak', 13.0, 25.5))
    if not G.DONE['achat']:
        if G.magasin.du() > 0 and G.magasin.ETAT['dans_pak']:
            cands.append(('Payer au comptoir', 17.0, 28.0))
        else:
            cands.append(('Boissons du Pakpak', 28.0, 28.2))
    if not G.DONE['vol']:
        if G.magasin.du() > 0 and G.magasin.ETAT['dans_pak']:
            cands.append(('Sortir sans te faire voir', 12.0, 25.5))
        else:
            cands.append(('Un truc à piquer', 24.0, 22.0))
    if not G.DONE['banc']:
        cands.append(('Banc du parc', 23.0, -12.6))
    if not G.DONE['crier']:
        cands.append(("File d'attente", -10.5, 14.0))
    if not G.DONE['route']:
        cands.append(('Passage piéton' if not G.JS['road_north'] else 'Reviens !', 1.0,
                      56.0 if not G.JS['road_north'] else 39.5))
    if not G.DONE['figure']:
        cands.append(('Skatepark (par la ruelle)', -19.0 if j.x > -26 else -45.0, 3.5 if j.x > -26 else 0.0))
    if not G.DONE['boite']:
        if G.JS['allowed']:
            cands.append(('Entrée de la boîte', -13.0, 27.0))
        elif t and t.p and t.p.key == 'cafe':
            cands.append(('Le videur', -10.6, 27.0))
        elif G.boite.F['legit'] is None:
            cands.append(("La file d'attente", -10.5, 3.5))
    if not cands:
        return None
    return min(cands, key=lambda c: math.hypot(c[1] - j.x, c[2] - j.z))
