# -*- coding: utf-8 -*-
"""
PERSONNAGES : la classe Perso (PNJ et joueur) : cerveau, déplacements, paroles, chutes.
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
import locomotion as LO
import persos as PS
import decor as D
import ivresse as IVM
import boissons as BO
import numpy as np

G = sys.modules['__main__']
LO.G = G


class Perso:
    def __init__(self, L, x, z, yaw=0.0, role='idle', taille=1.0, lourd=1.0):
        self.L = L
        self.corps = G.MONDE.ajouter(taille, lourd)
        self.taille, self.lourd = taille, lourd
        self.x, self.z, self.yaw = x, z, yaw
        self.home = (x, z, yaw)
        self.role = role
        self.vx = self.vz = 0.0
        self.y = self.vy = 0.0
        self.vit = 0.0
        self.course = 0.0
        self.phase = G.rng.uniform(0, 6)
        self.t = G.rng.uniform(0, 10)
        self.graine = G.rng.uniform(0, 6)
        self.etat = 'ok'
        self.ko_t = self.rel_t = 0.0
        self.geste, self.gt, self.geste_dur = None, 0.0, 0.0
        self.geste_force = None
        self.stagger = 0.0
        self.bul, self.btime = None, 0.0
        self.talk_lines = None
        self.path, self.path_i = None, 0
        self.speed = 1.3
        self.chat_cd = G.rng.uniform(4, 14)
        self.retour = False
        self.retour_t = 0.0
        self.retour_rang = None
        self.invuln = 0.0
        # valeurs par defaut pour tout le monde (les groupes, la file, les bagarres les modifient)
        self.tient = None           # (entite, produit) si la personne a une boisson en main
        self.groupe = None
        self.pret_briquet = False
        self.riposte_t = 0.0
        self.fige = 0.0
        self.cible_file = None
        self.poursuit = False
        self.car_cd = 0.0
        self.bouscule_cd = 0.0
        self.porte = False
        self.assis = role == 'assis'
        self.solide = True
        self.actif = True
        self.radius = .38 * taille * L.get('large', 1.0)
        self.dance_dir = G.rng.choice([-1, 1])
        if G.RIG_RAPIDE and role != 'joueur':
            self.rig = PS.SkinRig(G.perso_root, L, taille, G.ombre_root, RD.MONDE_SKIN)
        else:
            self.rig = PS.Rig(G.perso_root, L, taille, G.ombre_root)
        self.reste_mou = False
        self.par_joueur = False
        G.PERSOS.append(self)

    # --- paroles
    def dire(self, text, dur=3.0, col='#ffffff', geste=None):
        if self is G.joueur:                          # V15 : sous taz, il parle vite... ou plus du tout (grosse montée)
            text, dur = G.taz.filtre_parole(text, dur)
        if not text:
            return
        # V29 : parole.py décide QUAND il le dit (chacun son tour), affiche la bulle et joue la voix calée sur le texte
        G.parole.dire(self, text, dur, col, geste=geste)

    # --- chocs
    def ko(self, duree=2.0, v=None, par_joueur=False):
        if self.lourd > 1.5:
            self.secouer(v)
            return False
        if self.etat == 'ok':
            G.son.jouer('chute', (self.x, .3, self.z), .9)
        if v is not None:
            self.corps.impulsion(v)
            spin = (G.rng.uniform(-2, 2), G.rng.uniform(0, 1.5), G.rng.uniform(-2, 2))
            self.corps.impulsion(spin, [Ph.TETE, Ph.MAING, Ph.MAIND])
        if self.etat == 'ko':
            self.ko_t = max(self.ko_t, duree * .6)
            return False
        self.etat = 'ko'
        self.ko_t = duree
        self.corps.force = 0.0
        # V27 : en tombant, on met les bras devant pour se rattraper (réflexe), pendant une demi-seconde
        self.protege_t = .55
        self.pousse = None
        self.porte = False
        self.assis = False
        self.par_joueur = par_joueur
        if self.role not in ('joueur', 'flic'):
            self.retour = True
        if self is G.joueur:
            G.soiree.ETAT['mode'] = None
            G.soiree.ETAT['gorgee'] = None
            G.JS['danse'] = False
            G.papiers.a_chute(self)                     # bourré ou défoncé : la carte peut glisser de la poche
            v = G.objets.ETAT['monte']
            if v is not None:
                G.objets.ETAT['monte'] = None
                v.couche = True
                v.lean = 80
                v.pitch = v.flip = v.spin = v.kick = 0.0
                v.vert = False
                v.y = G.objets.hauteur_sol(v.x, v.z)
                v.affiche()
                self.y = 0.0
            if G.JS['sitting']:
                G.JS['sitting'] = None
        return True

    def ivresse_equilibre(self):
        """0..1 : à quel point l'alcool (et le reste) gêne l'équilibre."""
        if self is G.joueur:
            try:
                f = G.soiree.fx()
                return max(0.0, min(1.0, f.get('balance', 0.0) * .8 + f.get('trebuche', 0.0) * .5))
            except Exception:
                return 0.0
        return max(0.0, min(1.0, getattr(self, 'ivre', 0.0) * .8))

    def _reflexe(self, dt, fin=False):
        """V27 : en tombant, les bras partent devant pour amortir (muscles des bras seulement), puis tout lâche."""
        M = G.MONDE
        o = self.corps.o
        bras = (Ph.COUDEG, Ph.COUDED, Ph.MAING, Ph.MAIND)
        t = getattr(self, 'protege_t', 0.0)
        if fin or t <= 0:
            if getattr(self, '_ex_on', False):
                for i in bras + (Ph.TETE,):
                    M.EX[o + i] = 0.0
                self._ex_on = False
            return
        self.protege_t = t - dt
        k = max(0.0, t / .55)
        X = M.X
        tor = X[o + Ph.TORSE]
        v = (X[o + Ph.TORSE] - M.Xp[o + Ph.TORSE]) / max(M.dt_prev, 1e-4)
        vh = math.hypot(float(v[0]), float(v[2]))
        if vh > .3:
            dx, dz = float(v[0]) / vh, float(v[2]) / vh
        else:
            a = math.radians(self.yaw)
            dx, dz = math.sin(a), math.cos(a)
        sx, sz = dz, -dx
        ta = self.taille
        y_main = max(.06 * ta, float(tor[1]) - .55 * ta)
        for side, (c, m) in ((-1, (Ph.COUDEG, Ph.MAING)), (1, (Ph.COUDED, Ph.MAIND))):
            mx = float(tor[0]) + dx * .42 * ta + sx * side * .2 * ta
            mz = float(tor[2]) + dz * .42 * ta + sz * side * .2 * ta
            M.T[o + m] = (mx, y_main, mz)
            M.T[o + c] = ((mx + float(tor[0])) * .5 + sx * side * .1 * ta, (y_main + float(tor[1])) * .5 + .05 * ta,
                          (mz + float(tor[2])) * .5 + sz * side * .1 * ta)
            M.EX[o + m] = .2 * k
            M.EX[o + c] = .14 * k
        M.EX[o + Ph.TETE] = .1 * k                  # on rentre la tête (elle ne tape pas le sol en premier)
        self._ex_on = True

    def secouer(self, v=None):
        self.stagger = .55
        if v is not None:
            self.corps.impulsion(np.asarray(v) * .35, [Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD])
            # V27 : bousculé, le corps part dans le sens de la poussée et un pied va se replacer (pas de rattrapage)
            k = .4 / max(.6, self.lourd)
            pv = getattr(self, 'pousse', None)
            if pv is not None:                       # déjà en train de se rattraper : les élans s'ajoutent
                pv[0] += float(v[0]) * k
                pv[1] += float(v[2]) * k
            else:
                self.pousse = [float(v[0]) * k, float(v[2]) * k]
                self.pas_rattrapage = 0

    def commencer_releve(self):
        b = self.corps
        pel = b.point(Ph.BASSIN)
        f, u = self.rig.fwd, self.rig.up
        d = u if abs(f[1]) > .65 else f
        if abs(d[0]) + abs(d[2]) > .05:
            self.yaw = math.degrees(math.atan2(d[0], d[2]))
        self.x, self.z = G.resolve(float(pel[0]), float(pel[2]), self.radius, self)
        self.y = self.vy = 0.0
        self.vx = self.vz = 0.0
        self.etat = 'releve'
        self.rel_t = 0.0
        # V27 : on ne se relève pas pareil sur le dos (on s'assoit d'abord) et sur le ventre (à quatre pattes)
        try:
            self.releve_dos = float(u[1]) < -.2 if abs(f[1]) > .65 else float(f[1]) > .35
        except Exception:
            self.releve_dos = False
        self.protege_t = 0.0
        self._reflexe(0.0, fin=True)

    # --- deplacement simple (PNJ)
    def aller_vers(self, tx, tz, speed, dt, poursuite=False):
        dx, dz = tx - self.x, tz - self.z
        d = math.hypot(dx, dz)
        if d < .25:
            self.vx = self.vz = 0.0
            self.vit = 0.0
            return True
        dx, dz = dx / d, dz / d
        if not poursuite and self is not G.joueur:
            pdx, pdz = G.joueur.x - self.x, G.joueur.z - self.z
            if math.hypot(pdx, pdz) < 1.2 and pdx * dx + pdz * dz > 0:
                self.vx = self.vz = 0.0
                self.vit = 0.0
                return False
            # V29 : on anticipe les gens qu'on va croiser (collisions.evitement) et on s'écarte un peu, tôt
            fx, fz = G.collisions.evitement(self, dx * speed, dz * speed)
            if fx or fz:
                ex, ez = dx * speed + fx * .55, dz * speed + fz * .55
                n = math.hypot(ex, ez)
                if n > 1e-4:
                    dx, dz = ex / n, ez / n
        nx, nz = G.resolve(self.x + dx * speed * dt, self.z + dz * speed * dt, self.radius, self)
        self.vx, self.vz = (nx - self.x) / max(dt, 1e-4), (nz - self.z) / max(dt, 1e-4)
        self.x, self.z = nx, nz
        self.vit = math.hypot(self.vx, self.vz)
        self.yaw = G.lerp_angle(self.yaw, math.degrees(math.atan2(dx, dz)), dt * 6)
        return False

    # --- une frame
    def maj(self, dt):
        self.t += dt
        self.invuln = max(0.0, self.invuln - dt)
        self.car_cd = max(0.0, self.car_cd - dt)
        self.bouscule_cd = max(0.0, self.bouscule_cd - dt)
        b = self.corps
        if self.bul:
            self.btime -= dt
            if self.btime <= 0:
                destroy(self.bul)
                self.bul = None
        if self.etat == 'ko':
            self.ko_t -= dt
            pel = b.point(Ph.BASSIN)
            self.x, self.z = float(pel[0]), float(pel[2])
            self._reflexe(dt)
            if self.ko_t <= 0 and not self.reste_mou:
                self.commencer_releve()
            return
        if getattr(self, '_ex_on', False):
            self._reflexe(0.0, fin=True)
        pv = getattr(self, 'pousse', None)
        if pv is not None and self.etat == 'ok':
            # V27 : bousculé : le corps part avec l'élan ; les pas de rattrapage (locomotion.py) l'absorbent.
            # Trop d'élan, ou encore trop après 4 pas (bourré : plus vite) : on n'arrive pas à rester debout.
            nx, nz = G.resolve(self.x + pv[0] * dt, self.z + pv[1] * dt, self.radius, self)
            self.x, self.z = nx, nz
            k = math.exp(-dt * 1.2)
            pv[0] *= k
            pv[1] *= k
            n = math.hypot(pv[0], pv[1])
            ivre = self.ivresse_equilibre()
            seuil = (2.6 - 1.3 * ivre) * max(.7, min(1.6, self.lourd))
            if n > seuil or (getattr(self, 'pas_rattrapage', 0) >= 4 - int(2 * ivre) and n > .9 * (1 - .4 * ivre)):
                self.pousse = None
                self.pas_rattrapage = 0
                if self.ko(1.6 + ivre, (pv[0] * 1.5, 1.2, pv[1] * 1.5)):
                    if self is G.joueur:
                        self.dire(G.rng.choice(['Wooouh...', 'Nooon...', 'Ça va pas le faire...']), 1.4, '#ffd166')
            elif n < .25:
                self.pousse = None
                self.pas_rattrapage = 0
        maxf = 1.0
        if self is G.joueur:
            maxf = 1.0 - .5 * G.soiree.fx()['mou']
        if self.etat == 'releve':
            # V27 : on se relève en trois temps (au sol -> accroupi -> debout), avec des muscles qui forcent
            self.rel_t += dt
            k = min(1.0, self.rel_t / 1.5)
            b.force = maxf * (.45 + .55 * k * k * (3 - 2 * k))
            if self.rel_t >= 1.5:
                self.etat = 'ok'
                self.invuln = 1.2
                if self.role not in ('joueur', 'flic') and G.rng.random() < .5:
                    self.dire(G.rng.choice(G.RELEVE_LINES), 2.0)
        else:
            self.stagger = max(0.0, self.stagger - dt * 1.4)
            b.force = min(maxf - self.stagger, b.force + dt * 4)
        if self.geste_dur > 0:
            self.gt += dt
            if self.gt >= self.geste_dur:
                self.geste, self.geste_dur = None, 0.0
        if self.role not in ('joueur', 'gerant', 'flic') and self.etat == 'ok':
            self.ia(dt)
        self.cibles(dt)

    def pose_courante(self):
        if self.etat == 'releve':
            if self.rel_t < .55:
                return 'releve_dos' if getattr(self, 'releve_dos', False) else 'releve_4'
            if self.rel_t < 1.05:
                return 'releve'
        pa = getattr(self, 'pose_act', None)          # V14 : activités des PNJ (activites.py)
        if pa is not None and self.etat == 'ok':
            return pa
        if self is G.joueur and G.delires.ETAT['actif'] is not None:
            return G.delires.pose_joueur()
        if self is G.joueur and G.objets.ETAT['monte'] is not None:
            return G.objets.etat_pose()
        if self.role == 'rider' and getattr(self, 'velo', None) is not None and not self.retour:
            return G.objets.etat_pose(self.velo)
        if self is G.joueur and G.soiree.ETAT['vomi_t'] > 0:
            return 'vomi'
        if self is G.joueur and G.soiree.ETAT['pisse_t'] > 0:
            return 'pisse'
        if self is G.joueur and G.JS.get('danse'):
            return 'danse:' + G.JS.get('style', 'tecktonik')
        if self.assis:
            return 'assis'
        if self.y > .05 + (G.objets.hauteur_sol(self.x, self.z) if self is G.joueur else 0):
            return 'air'
        if getattr(self, 'danse_ev', None) and not self.retour and self.vit < .3:
            return 'danse:' + self.danse_ev
        if self.role == 'danseur' and not self.retour:
            if getattr(self, 'style_t', 0) <= self.t:
                self.style = G.rng.choice(Ph.DANSES)[0]
                self.style_t = self.t + G.rng.uniform(14, 30)
                if not hasattr(self, 'ivre'):
                    self.ivre = G.rng.choice([0.0, .15, .3, .5, .8])
            return 'danse:' + self.style
        if self is G.joueur and G.soiree.IV.etat == 5 and self.vit < .2 and G.JS['immobile'] > 2.5:
            return 'danse:' + G.JS.get('style', 'disco')
        if self is G.joueur and self.vit < .3:
            ex = G.taz.excite()
            if ex > .12:
                Ph.EXCITE[0] = ex
                return 'excite'
        return 'debout'

    def cibles(self, dt):
        if self is not G.joueur and self.etat == 'ok' and -32.0 < self.x < -18.0 and 8.0 < self.z < 17.0:
            self.y = G.objets.hauteur_plateforme(self.x, self.z)        # PNJ sur le carré VIP ou l'escalier
        if self.vit > .1:
            self.phase += dt * (2.3 * self.vit + 3.2)
        # hors de l'ecran : on ne recalcule pas la pose, on deplace juste l'ancienne avec le perso
        if getattr(self, 'rig_cache', False) and self is not G.joueur and self.etat == 'ok' \
                and getattr(self, '_cx', None) is not None and self.role != 'rider':
            dx, dz = self.x - self._cx, self.z - self._cz
            if dx or dz:
                o = self.corps.o
                G.MONDE.T[o:o + 15, 0] += dx
                G.MONDE.T[o:o + 15, 2] += dz
                self._cx, self._cz = self.x, self.z
            return
        geste = self.geste or self.geste_force
        if geste is None:
            geste = {'videur': 'bras_croises', 'dj': 'platines'}.get(self.role)
            if self.role == 'gerant' and G.magasin.GS['etat'] == 'caisse' and self.vit < .2:
                geste = 'comptoir'
            if self.retour or self.vit > .3:
                geste = None
            if self is G.joueur and G.magasin.tenu() is not None and self.vit < 6:
                geste = 'tient'
        etat_p = self.pose_courante()
        self._pose_vue = etat_p
        if etat_p.startswith('danse'):
            Ph.IVRE[0] = (min(1.0, G.soiree.IV.bac / 2.6) * (1 - .8 * G.substances.k_taz())) if self is G.joueur \
                else getattr(self, 'ivre', 0.0)
            Ph.ENERGIE[0] = G.taz.mult_danse() if self is G.joueur else 1.0
        gd = self.geste_dur if (geste is not None and geste == self.geste and self.geste_dur > 0) else None
        # V27 : marche/course pilotées par locomotion.py (pieds posés au sol) : bras et tronc calés sur les vrais pas
        v_ = G.objets.ETAT['monte'] if self is G.joueur else (getattr(self, 'velo', None) if self.role == 'rider' else None)
        loco = etat_p == 'debout' and self.etat == 'ok' and (v_ is None or v_.couche)
        ph_pose = self.phase
        if loco:
            ph_pose = 2 * math.pi * getattr(self, 'loco', {}).get('ph', 0.0) + math.pi / 2
            Ph.LOCO[0] = True
        try:
            P = Ph.pose(etat_p, self.t, ph_pose, self.vit, self.course, self.porte, geste, self.gt,
                        self.graine, gd)
        finally:
            Ph.LOCO[0] = False
        if getattr(self, '_parle_t', 0.0) > 0 and self.etat == 'ok':      # V14 : on hoche la tête en parlant
            P[Ph.TETE][1] += math.sin(self.t * 6.5 + self.graine) * .008
            P[Ph.TETE][2] += math.sin(self.t * 3.1 + self.graine) * .01
            P[Ph.TETE][0] += math.sin(self.t * 1.7 + self.graine) * .008
        if self is G.joueur and self.vit < 1.2 and self.etat == 'ok' and G.delires.ETAT['actif'] is None \
                and G.objets.ETAT['monte'] is None and not etat_p.startswith('danse') and not G.CFG['premiere_personne']:
            rel = math.radians(G.cam_state['yaw'] - self.yaw)            # il tourne la tête là où tu regardes
            rel = (rel + math.pi) % (2 * math.pi) - math.pi
            if abs(rel) < 2.2:
                P[Ph.TETE][0] += math.sin(max(-1.1, min(1.1, rel))) * .07
        if self is G.joueur:
            f = G.soiree.fx()
            bal = f['balance']
            if bal > 0:
                t = self.t
                sx = (math.sin(t * 1.3) * .7 + math.sin(t * 2.9 + 1) * .3) * .14 * bal
                sz = (math.sin(t * .9 + 2) * .6 + math.sin(t * 2.1) * .4) * .07 * bal
                for i in (Ph.TORSE, Ph.TETE, Ph.EPG, Ph.EPD, Ph.COUDEG, Ph.COUDED, Ph.MAING, Ph.MAIND):
                    h = P[i][1] - .8
                    P[i][0] += sx * h
                    P[i][2] += sz * h
                P[Ph.TETE][0] += math.sin(t * 2.4) * .05 * bal
                P[Ph.MAING][0] -= .08 * bal
                P[Ph.MAIND][0] += .08 * bal
                for i in (Ph.GENOUG, Ph.GENOUD):
                    P[i][2] += .04 * bal
        elif self.etat == 'ok':
            # les gens tournent la tete vers toi quand tu passes pres d'eux (ou quand tu leur parles)
            dxj, dzj = G.joueur.x - self.x, G.joueur.z - self.z
            dj = dxj * dxj + dzj * dzj
            if dj < 20.0 and not etat_p.startswith('danse'):
                rel = math.atan2(dxj, dzj) - math.radians(self.yaw)
                rel = (rel + math.pi) % (2 * math.pi) - math.pi
                if abs(rel) < 2.0:
                    k = (1.0 - dj / 20.0) * (1.0 if abs(rel) < 1.2 else (2.0 - abs(rel)) / .8)
                    P[Ph.TETE][0] += math.sin(max(-1.2, min(1.2, rel))) * .075 * k
                    P[Ph.TETE][2] -= .015 * k
        L = P * self.taille
        if self is G.joueur and G.delires.ETAT['rot'] is not None:
            L = G.delires.transformer(L)
        o = self.corps.o
        v = G.objets.ETAT['monte'] if self is G.joueur else (getattr(self, 'velo', None) if self.role == 'rider' else None)
        if v is not None and not v.couche and self.etat == 'ok':
            G.MONDE.T[o:o + 15] = G.objets.pose_cycliste(L, v)
            LO.reset(self)
            return
        a = math.radians(self.yaw)
        c, s = math.cos(a), math.sin(a)
        R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        W = L @ R.T + np.array([self.x + self.vx * .05, self.y, self.z + self.vz * .05])
        W = LO.appliquer(self, W, dt, debout=loco, etat=etat_p)
        G.MONDE.T[o:o + 15] = W
        self._cx, self._cz = self.x, self.z

    # --- comportement des PNJ
    def ia(self, dt):
        r = self.role
        if r == 'rider' or G.combat.en_bagarre(self) or self is G.cannabis.DEM['p']:
            return
        if getattr(self, 'conv_t', 0.0) > 0 and r not in ('danseur', 'dj'):
            # V29 : on lui parle (ou il nous parle) : il s'arrête, se tourne vers nous, et repart un peu après
            self.conv_t -= dt
            self.vx = self.vz = 0.0
            self.vit = 0.0
            if not self.assis:
                j = G.joueur
                self.yaw = G.lerp_angle(self.yaw, math.degrees(math.atan2(j.x - self.x, j.z - self.z)), dt * 5)
            return
        if r == 'scene':
            if getattr(self, 'fige', 0) > 0:
                self.fige -= dt
                self.vit = 0.0
                return
            G.activites.ia(self, dt)
            return
        if getattr(self, 'fige', 0) > 0 and r != 'groupe':
            self.fige -= dt
            self.vit = 0.0
            return
        if r in ('file', 'idle') and self.vit < .2 and not self.retour:
            G.gens.geste_attente(self, dt)
        if r == 'groupe' and not self.retour:
            G.gens.ia_groupe(self, dt)
            return
        if r == 'file' and not self.retour and getattr(self, 'cible_file', None):
            tx, tz = self.cible_file
            if math.hypot(tx - self.x, tz - self.z) > .25:
                self.aller_vers(tx, tz, 1.3, dt)
                return
        if self.retour:
            hx, hz, hyaw = self.home
            self.retour_t += dt
            if r == 'passant' and self.path:
                hx, hz = self.path[self.path_i]
            arrived = self.aller_vers(hx, hz, 1.6, dt)
            if r == 'assis' and math.hypot(hx - self.x, hz - self.z) < 1.1:
                self.x, self.z = hx, hz
                arrived = True
            if arrived or self.retour_t > 14:
                if self.retour_t > 14 and not arrived:
                    self.x, self.z = hx, hz
                    self.corps.placer((hx, 0, hz), hyaw)
                self.retour = False
                self.retour_t = 0.0
                self.vit = 0.0
                if r == 'assis':
                    self.assis = True
                    self.yaw = hyaw
            return
        if r == 'passant' and self.path:
            tx, tz = self.path[self.path_i]
            if self.aller_vers(tx, tz, self.speed, dt):
                self.path_i = (self.path_i + 1) % len(self.path)
        elif r == 'danseur':
            self.yaw += dt * 40 * self.dance_dir
            self.vit = 0.0
        else:
            self.vit = 0.0
            self.vx = self.vz = 0.0
            hyaw = self.home[2]
            if r in ('file', 'videur', 'dj', 'barman', 'assis'):
                self.yaw = G.lerp_angle(self.yaw, hyaw, dt * 3)
            if r == 'file':
                self.chat_cd -= dt
                if self.chat_cd <= 0:
                    self.chat_cd = G.rng.uniform(8, 20)
                    if math.hypot(self.x - G.joueur.x, self.z - G.joueur.z) < 16 and not self.bul:
                        self.dire(G.rng.choice(G.QUEUE_LINES), 3.5)
                        self.geste, self.gt, self.geste_dur = 'parle', 0.0, 2.5
            elif r == 'barman' and G.rng.random() < dt * .1:
                self.geste, self.gt, self.geste_dur = 'parle', 0.0, 2.0

    def sursaut(self):
        if self.etat != 'ok':
            return
        if self.y <= 0 and not self.assis:
            self.corps.impulsion((0, 4.0, 0))
        self.geste, self.gt, self.geste_dur = 'sursaut', 0.0, .9
        self.dire(G.rng.choice(G.STARTLE_LINES), 2.2, '#ffd34d')
