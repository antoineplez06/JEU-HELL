# -*- coding: utf-8 -*-
"""
BOITE - la file d'attente du Velours, l'art de doubler, et l'arnaque a la table VIP.

- La file avance : toutes les 30 s environ, le videur fait entrer la personne en tete
  (elle part danser dans la boite) et de nouveaux arrivants se mettent au bout.
- On peut faire la queue normalement (Interagir au bout de la file).
- On peut doubler petit a petit : se glisser devant quelqu'un. Les gens qu'on double peuvent
  le remarquer (selon leur vigilance, s'ils sont distraits, si ce sont tes potes, combien de
  places tu sautes d'un coup). Repere 3 fois : le videur te sort de la file.
- Pretextes en dialogue : "je rejoins mon pote devant", "je peux passer, c'est urgent",
  acheter sa place 5 EUR...
- Table VIP : si le videur te croit, tu entres... mais le vrai proprietaire de la table
  (ou l'addition) peut arriver plus tard.
"""
import math
import random
from ursina import color, Vec3

G = None
rng = random.Random(55)
F = dict(liste=[], legit=None, t=32.0, remarques=0, interdit=0.0, cand=None, cand_t=0.0, notice_cd=0.0,
         arrivants=[], entrants=[], vip=None, attente_premier=0.0, info_cd=0.0)
TETE = (-10.5, 24.0)
PAS = 2.05
COULOIR = (-11.95, -9.12, 2.0, 25.6)


def pos_rang(i):
    return (TETE[0], TETE[1] - i * PAS)


def creer_arrivants():
    """appele avant MONDE.finaliser() : des gens qui arriveront plus tard dans la file (caches)."""
    import gens
    for k in range(5):
        ind = gens.generer(gens.rng, rng.choice(['etudiant', 'influenceur', 'cadre', 'teufeur', 'hipster', 'touriste',
                                                 'skateur', 'vieux_beau']))
        p = G.Perso(ind['L'], 62 + k * 1.5, -32, 0, role='file', taille=ind['taille'])
        p.ind = ind
        p.talk_lines = None
        F['arrivants'].append(p)


def init(g):
    global G
    G = g
    F['liste'] = list(G.QUEUE)
    for p in F['arrivants']:
        p.rig.cacher(True)
        p.actif = False
    placer_cibles()


def file_pnjs():
    return F['liste']


def dans_couloir(x, z):
    return COULOIR[0] < x < COULOIR[1] and COULOIR[2] < z < COULOIR[3]


def rang_geo():
    """rang du joueur d'apres sa position (nombre de personnes devant lui)."""
    j = G.joueur
    return sum(1 for p in F['liste'] if p.z > j.z + .25)


def placer_cibles():
    lg = F['legit']
    for i, p in enumerate(F['liste']):
        r = i + (1 if lg is not None and i >= lg else 0)
        x, z = pos_rang(r)
        p.cible_file = (x + ((p.ind['id'] % 30) - 15) / 100.0 if getattr(p, 'ind', None) else x, z)
        p.home = (p.cible_file[0], z, 0)


def est_premier():
    j = G.joueur
    return F['legit'] == 0 and math.hypot(j.x - TETE[0], j.z - TETE[1]) < 3.2


def rejoindre():
    F['legit'] = len(F['liste'])
    placer_cibles()
    G.UI.notif("Tu fais la queue (%de). Patience... ou double les gens discrètement." % (F['legit'] + 1),
               color.hex('#ffb3a0'), 4)


def sortir_file():
    F['legit'] = None
    F['cand'] = None
    placer_cibles()


def renvoyer_fin():
    if F['legit'] is not None:
        F['legit'] = len(F['liste'])
        placer_cibles()
        G.UI.notif('Retour à la fin de la file...', color.hex('#ffb04d'), 3)


def interactions(j):
    out = []
    if G.JS['allowed'] or F['interdit'] > 0 or G.nuit.entree_fermee():
        return out
    if F['legit'] is None:
        n = len(F['liste'])
        ex, ez = pos_rang(n)
        d = math.hypot(j.x - ex, j.z - ez)
        if d < 2.6:
            out.append((d - .5, 'Faire la queue', rejoindre))
    return out


def choix_file(p):
    """options de dialogue propres aux gens de la file."""
    import gens
    ch = []
    if p not in F['liste'] or G.JS['allowed']:
        return ch
    i = F['liste'].index(p)
    lg = F['legit']
    if lg is None or lg > i:
        ch.append(('« Je peux passer devant toi ? »', lambda: demander_passer(p)))
        amis_devant = [q for q in F['liste'][:i] if q.ind['relation'] >= 2]
        ch.append(('« Je rejoins mon pote juste devant. » (prétexte)', lambda: pretexte(p, bool(amis_devant))))
        if G.magasin.ETAT['argent'] >= 5:
            ch.append(('Lui proposer 5 € pour sa place', lambda: acheter_place(p)))
    return ch


def _prendre_place(p):
    i = F['liste'].index(p)
    gagne = (F['legit'] if F['legit'] is not None else len(F['liste'])) - i
    F['legit'] = i
    placer_cibles()
    j = G.joueur
    x, z = pos_rang(i)
    G.teleporter_joueur(x + .05, z)
    if gagne > 0:
        G.combat.madness(40 * gagne, 'Doubler dans la file')
    G.UI.notif('Te voilà %de dans la file !' % (i + 1), color.hex('#7dffb0'), 3)


def demander_passer(p):
    import gens
    ind = p.ind
    urgence = G.soiree.ETAT['vessie'] > .7
    ok = ind['relation'] >= 2 or ind['gen'] > .72 or (urgence and ind['gen'] > .4) or \
        (gens.a_trait(ind, 'Naïf') and ind['gen'] > .5)
    if ok:
        txt = "Vas-y, passe. Ça a l'air urgent." if urgence else rng.choice(["Ok, vas-y, passe.", "Allez, passe devant, je suis gentil ce soir."])
        G.dialogues.ouvrir(p, txt, [('« Merci ! »', lambda: (G.dialogues.fermer(), _prendre_place(p)))])
    else:
        G.dialogues.relation(p, -1)
        G.dialogues.ouvrir(p, rng.choice(["Non. J'attends depuis une heure.", "Et puis quoi encore ?", "La queue, c'est derrière."]),
                           [('Tant pis', G.dialogues.fermer)])


def pretexte(p, vrai_pote):
    import gens
    ind = p.ind
    if vrai_pote:
        G.dialogues.ouvrir(p, "Ah, t'es avec eux ? Ok, vas-y.", [('« Merci ! »', lambda: (G.dialogues.fermer(), _prendre_place(p)))])
        return
    pc = .35 + (.25 if gens.a_trait(ind, 'Naïf') else 0) - (.3 if gens.a_trait(ind, 'Parano') or gens.a_trait(ind, 'Snob') else 0) \
        - .04 * G.soiree.IV.etat + (.15 if gens.a_trait(ind, 'Timide') else 0)
    if rng.random() < pc:
        G.dialogues.ouvrir(p, rng.choice(["Ah ok... vas-y alors.", "Ton pote ? Bon, d'accord."]),
                           [('« Merci ! »', lambda: (G.dialogues.fermer(), _prendre_place(p)))])
    else:
        G.dialogues.relation(p, -2)
        G.dialogues.fermer()
        reperer(p, "Ton pote ? Quel pote ? Hé, il veut doubler !")


def acheter_place(p):
    import gens
    ind = p.ind
    if gens.a_trait(ind, 'Radin') or ind['arch'] in ('etudiant', 'punk') or ind['gen'] < .4 or rng.random() < .3:
        G.magasin.payer_argent(5)
        G.dialogues.ouvrir(p, "5 balles ? Vendu ! Je reprendrai une place derrière.", [('Marché conclu', lambda: (G.dialogues.fermer(), _prendre_place(p)))])
    else:
        G.dialogues.relation(p, -1)
        G.dialogues.ouvrir(p, "Ma place n'est pas à vendre. J'ai des principes. Et pas soif d'argent.", [('Ok...', G.dialogues.fermer)])


def reperer(p, phrase=None):
    F['remarques'] += 1
    G.dialogues.ETAT['videur']['remarques'] += 1
    F['cand'] = None
    p.dire(phrase or rng.choice(["Hé ! Y'a une queue !", "Oh ! Il double, lui !", "Derrière, comme tout le monde !"]), 2.8,
           '#ff9a9a')
    for q in F['liste']:
        if q is not p and abs(q.z - p.z) < 5 and q.etat == 'ok':
            q.yaw = math.degrees(math.atan2(G.joueur.x - q.x, G.joueur.z - q.z))
            q.fige = 2.0
    if F['remarques'] >= 3:
        G.bouncer.dire("Toi ! Ça fait trois fois. Dehors de ma file !", 3.5, '#ff6b6b')
        F['legit'] = None
        F['interdit'] = 60.0
        F['remarques'] = 0
        G.teleporter_joueur(-7.6, 1.5)
        G.combat.madness(50, 'Se faire sortir de la file')
        placer_cibles()
    else:
        G.UI.notif('Repéré ! (%d/3)  Reprends ta place (%de) ou sois plus discret...' % (
            F['remarques'], (F['legit'] or len(F['liste'])) + 1), color.hex('#ffb04d'), 3.5)


def maj_doubler(dt):
    j = G.joueur
    if G.JS['allowed'] or j.etat != 'ok' or F['interdit'] > 0:
        return
    if not dans_couloir(j.x, j.z):
        if F['legit'] is not None:
            sx, sz = pos_rang(F['legit'])
            if math.hypot(j.x - sx, j.z - sz) > 4.5:
                F['legit'] = None
                placer_cibles()
                G.UI.notif('Tu as quitté la file : place perdue.', color.hex('#c8bfae'), 2.5)
        return
    if abs(j.x - TETE[0]) > 1.0:
        return
    legit = F['legit'] if F['legit'] is not None else len(F['liste'])
    r = rang_geo()
    if r >= legit:
        F['cand'] = None
        return
    # en train de doubler : les gens doubles peuvent le remarquer
    sautes = legit - r
    if F['cand'] != r:
        F['cand'] = r
        F['cand_t'] = 0.0
    F['cand_t'] += dt
    F['notice_cd'] -= dt
    for q in F['liste'][r:legit]:
        if q.etat != 'ok' or math.hypot(q.x - j.x, q.z - j.z) > 4.5:
            continue
        ind = q.ind
        pnote = (ind['vig'] * .55 + .2 * (sautes - 1) + .08) * (1 - ind['detourne'] * .85)
        if ind['relation'] >= 2:
            pnote *= .25
        pnote *= 1.0 + j.vit * .12 + G.soiree.IV.etat * .05
        if F['notice_cd'] <= 0 and rng.random() < dt * pnote:
            F['notice_cd'] = 2.0
            reperer(q)
            return
    if F['cand_t'] > 3.5:
        F['legit'] = r
        F['cand'] = None
        placer_cibles()
        G.combat.madness(40 * sautes, 'Doubler %d personne%s dans la file' % (sautes, 's' if sautes > 1 else ''))
        G.UI.notif('Personne n\'a rien vu : te voilà %de !' % (r + 1), color.hex('#7dffb0'), 3)


def faire_entrer():
    """le videur fait entrer la personne en tete (si ce n'est pas le joueur)."""
    if not F['liste']:
        return
    if F['legit'] == 0:
        return
    p = F['liste'].pop(0)
    if F['legit'] is not None:
        F['legit'] -= 1
    p.cible_file = None
    F['entrants'].append([p, 0.0])
    G.bouncer.dire(rng.choice(["Vas-y.", "Bonne soirée.", "Suivant !", "Entre."]), 1.6)
    placer_cibles()
    if F['arrivants']:
        q = F['arrivants'].pop(0)
        q.actif = True
        q.rig.cacher(False)
        q.x, q.z = -6.0, -4.0
        q.corps.placer((q.x, 0, q.z), 0)
        F['liste'].append(q)
        placer_cibles()


def maj_entrants(dt):
    for e in list(F['entrants']):
        p, t = e
        e[1] += dt
        if p.etat != 'ok':
            continue
        if e[1] < 6 and p.x > -11.4:
            p.aller_vers(-11.7, 27.0, 1.6, dt, poursuite=True)
        elif p.x > -14.5 and e[1] < 9:
            p.aller_vers(-15.0, 27.0, 1.6, dt, poursuite=True)
        else:
            # il part danser
            x, z = rng.uniform(-26.5, -17.5), rng.uniform(19.0, 31.0)
            p.role = 'danseur'
            p.x, p.z = x, z
            p.home = (x, z, rng.uniform(0, 360))
            p.corps.placer((x, 0, z), p.yaw)
            F['entrants'].remove(e)


# ---------------------------------------------------------------------------
#  TABLE VIP
# ---------------------------------------------------------------------------
def debut_vip(vrai):
    import magasin
    import boissons as BO
    F['vip'] = dict(vrai=vrai, t=0.0, phase='install', annonce=False)
    o = magasin.Objet(BO.PAR_KEY['champagne'], (-28.1, G.D.VIP_H + .46, 11.4), paye=True)
    o.vip = True
    G.UI.notif('Table VIP : une bouteille de champagne t\'attend en haut du carré VIP (escalier à côté du bar).',
               color.hex('#ffd166'), 5)


def ejecter(msg):
    if G.minijeu():                              # V15 : on finit son mini-jeu, le videur attend à la sortie
        G.minijeu_bulle.ETAT['apres'] = lambda m=msg: ejecter(m)
        return
    j = G.joueur
    b = G.bouncer
    b.dire(msg, 3.5, '#ff6b6b')
    G.teleporter_joueur(-7.8, 27.0)
    j.ko(1.8, (7, 4, 0))
    G.JS['allowed'] = False
    G.papiers.ETAT['controle_ok'] = False
    G.JS['vip'] = False
    G.club_door[4] = True
    G.maj_boites()
    b.x, b.z = -10.6, 27.0
    b.home = (-10.6, 27.0, 90)
    b.corps.placer((b.x, 0, b.z), 90)
    b.retour = False
    b.poursuit = False
    G.dialogues.ETAT['videur']['banni'] = 120.0
    F['vip'] = None
    F['legit'] = None
    G.combat.madness(150, 'Se faire sortir de la boîte par le videur')
    G.UI.gros('DEHORS !', 'Le videur t\'a jeté sur le trottoir.', color.hex('#ff6b6b'), 3)


def maj_vip(dt):
    V = F['vip']
    if V is None:
        return
    j = G.joueur
    b = G.bouncer
    V['t'] += dt
    if V['phase'] == 'install' and V['t'] > (75 if V['vrai'] else 85):
        if V['vrai']:
            V['phase'] = 'proprio'
            V['t2'] = 0.0
            G.UI.notif("Le VRAI Kévin-Alexandre vient d'arriver à l'entrée... Il cherche sa table.",
                       color.hex('#ff6b6b'), 5)
            vip = next((p for gr in G.gens.GROUPES for p in gr['membres'] if p.ind.get('vip')), None)
            V['proprio'] = vip
        else:
            V['phase'] = 'addition'
            G.UI.notif("Le serveur arrive avec l'addition de la bouteille...", color.hex('#ffd166'), 4)
    elif V['phase'] == 'proprio':
        V['t2'] += dt
        vip = V.get('proprio')
        if vip is not None and vip.etat == 'ok':
            vip.retour = False
            if math.hypot(vip.x + 9.5, vip.z - 26.0) > .6:
                vip.aller_vers(-9.5, 26.0, 2.2, dt, poursuite=True)
            elif not V['annonce']:
                V['annonce'] = True
                vip.dire("C'EST MOI KÉVIN-ALEXANDRE ! QUI A PRIS MA TABLE ?!", 4, '#ff6b6b')
        if V['t2'] > 9:
            V['phase'] = 'videur'
            b.dire("Bouge pas, toi. J'arrive.", 2.5, '#ff6b6b')
    elif V['phase'] == 'videur':
        if not G.JS['in_club']:
            V['phase'] = 'fini'
            G.JS['allowed'] = False
            G.papiers.ETAT['controle_ok'] = False
            G.club_door[4] = True
            G.maj_boites()
            G.dialogues.ETAT['videur']['banni'] = 120.0
            b.x, b.z = -10.6, 27.0
            b.corps.placer((b.x, 0, b.z), 90)
            b.home = (-10.6, 27.0, 90)
            G.UI.notif("Tu t'es échappé à temps... mais t'es blacklisté du Velours.", color.hex('#ffb04d'), 4)
            F['vip'] = None
            return
        b.retour = False
        d = math.hypot(j.x - b.x, j.z - b.z)
        if d > 1.2:
            b.aller_vers(j.x, j.z, 4.4, dt, poursuite=True)
        else:
            ejecter("Le vrai Kévin-Alexandre, c'est lui. Toi, DEHORS !")
    elif V['phase'] == 'addition':
        if not G.JS['in_club']:
            return
        s = G.barman
        s.retour = False
        d = math.hypot(j.x - s.x, j.z - s.z)
        if d > 1.6:
            s.aller_vers(j.x, j.z, 2.6, dt, poursuite=True)
        elif not G.UI.ouvert:
            V['phase'] = 'note'
            addition()


def addition():
    import magasin
    s = G.barman
    ch = []
    if magasin.ETAT['argent'] >= 180:
        ch.append(('Payer 180 €', lambda: (magasin.payer_argent(180), G.dialogues.fermer(),
                                           s.dire("Merci monsieur. Excellente soirée.", 3), fin_vip())))
    ch.append(('« C\'est offert par la maison, non ? »', lambda: (G.dialogues.fermer(), ejecter("Offert ? Par ta tête, oui. DEHORS !"))))
    ch.append(('« Je vais au distributeur et je reviens. »', distributeur))
    ch.append(('Partir en courant', lambda: (G.dialogues.fermer(), fuite())))
    G.dialogues.ouvrir(s, "Monsieur. L'addition pour la table et la bouteille : 180 €. Carte ou espèces ?", ch,
                       titre='Serveur VIP', col='#ffd166')


def distributeur():
    G.dialogues.fermer()
    if rng.random() < .5:
        G.barman.dire("Très bien... je vous attends.", 2.5)
        F['vip'] = dict(vrai=False, t=0.0, phase='fuite_douce')
        G.combat.madness(120, 'Disparaître avant l\'addition')
        fin_vip()
    else:
        ejecter("Le distributeur, c'est ça. Momo ! Il veut partir sans payer !")


def fuite():
    G.combat.madness(200, 'Partir sans payer la bouteille VIP')
    G.barman.dire("MOMO ! IL PART SANS PAYER !", 3, '#ff6b6b')
    F['vip'] = dict(vrai=False, t=0.0, phase='videur')


def fin_vip():
    G.JS['vip'] = False
    if F['vip'] and F['vip'].get('phase') not in ('videur',):
        F['vip'] = None
    G.barman.retour = True


def ejecter_si(msg):
    ejecter(msg)


def maj(dt):
    F['interdit'] = max(0.0, F['interdit'] - dt)
    V = G.dialogues.ETAT['videur']
    V['banni'] = max(0.0, V['banni'] - dt)
    # la file avance
    F['t'] -= dt
    if F['t'] <= 0:
        F['t'] = rng.uniform(26, 38)
        if F['legit'] == 0:
            F['attente_premier'] += 1
            if F['attente_premier'] >= 2:
                G.bouncer.dire("Bon, tu rentres ou pas ? Parle-moi ! Sinon, suivant.", 3)
            if F['attente_premier'] >= 3:
                F['legit'] = 1
                F['attente_premier'] = 0
                placer_cibles()
                faire_entrer() if False else None
        else:
            F['attente_premier'] = 0
            faire_entrer()
    maj_entrants(dt)
    maj_doubler(dt)
    maj_vip(dt)
    # info quand on est dans la file
    j = G.joueur
    if F['legit'] is not None and not G.JS['allowed'] and not G.magasin.ETAT['dans_pak']:
        import noms_jauges
        n_file = len(F['liste']) + 1
        txt = 'Dans la file : %de sur %d  ·  %s' % (F['legit'] + 1, n_file,
                                                   noms_jauges.nom(noms_jauges.FILE, F['legit'] / max(1, n_file - 1)))
        if F['legit'] == 0:
            txt += "  ·  C'est à toi : parle au videur !"
        elif F['cand'] is not None:
            txt = 'En train de doubler... reste discret (%d s)' % max(0, int(3.6 - F['cand_t']))
        G.UI.set_discret(txt, color.hex('#ffb3a0'), 0)
        F['info_cd'] = .5
    elif F['info_cd'] > 0:
        F['info_cd'] -= dt
        if F['info_cd'] <= 0 and not G.magasin.ETAT['dans_pak']:
            G.UI.set_discret('', color.white, 0)
