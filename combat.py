# -*- coding: utf-8 -*-
"""
COMBAT - points de vie, coups de poing, bagarres et score de MADNESS.

- PV : 100. On ne perd des PV QUE quand quelqu'un nous frappe (les chutes ne coutent rien).
  Les PV remontent tout seuls apres quelques secondes sans coup. A 0 : assomme, on se reveille
  plus tard sur le trottoir (et quelqu'un en a profite pour te faire les poches).
- Frapper (touche R) : met un petit KO a la personne en face. Chacun reagit selon son caractere :
  certains fuient, d'autres pleurent, d'autres rendent les coups (bagarre), la mamie sort son sac.
  Frapper le videur, c'est une tres mauvaise idee.
- MADNESS : un score qui monte a chaque truc fou (boire, cul sec, vomir, frapper, voler, figures a
  velo, pisser dans la rue...). Il donne un titre de plus en plus absurde.
"""
import math
import random
from ursina import color, Vec3, invoke

G = None
rng = random.Random(77)

PV = dict(pv=100.0, max=100.0, dernier_coup=99.0, assomme=0.0, flash=0.0)
MAD = dict(score=0, titre=0, hist=[])
TITRES = [(0, 'Citoyen modèle'), (100, 'Gendre idéal en sursis'), (300, 'Petit chenapan'), (700, 'Électron libre'),
          (1200, 'Menace pour les pigeons'), (2000, 'Légende du PMU'), (3200, 'Chaos sur pattes'),
          (5000, 'Cauchemar des videurs'), (8000, 'Mythe urbain'), (12000, 'Divinité du caniveau')]
BAGARRES = []       # [perso, temps, coups_recus]
COUP_LINES = ["PAF !", "BIM !", "POW !", "SBAM !", "TCHAK !"]


def init(g):
    global G
    G = g


# ---------------------------------------------------------------------------
#  MADNESS
# ---------------------------------------------------------------------------
def titre_madness(score=None):
    s = MAD['score'] if score is None else score
    t = TITRES[0][1]
    for seuil, nom in TITRES:
        if s >= seuil:
            t = nom
    return t


def prochain_seuil():
    for seuil, nom in TITRES:
        if MAD['score'] < seuil:
            return seuil
    return None


def madness(pts, label=''):
    if pts <= 0 or not G.game['started']:
        return
    avant = titre_madness()
    MAD['score'] += int(pts)
    MAD['hist'].append(label)
    G.sauvegarde.noter_madness(label, MAD['score'])
    G.nuit.noter(label, pts)
    G.competences.gagner_xp('debrouille', pts * .15)      # la folie de la rue apprend la debrouille
    G.UI.popup_madness(int(pts), label)
    G.UI.montrer('madness', 2.5)
    apres = titre_madness()
    if apres != avant:
        G.UI.banniere('NOUVEAU TITRE DE MADNESS', apres, '%d points de folie' % MAD['score'], '#ff8a3d')


# ---------------------------------------------------------------------------
#  POINTS DE VIE
# ---------------------------------------------------------------------------
def degats(n, par=None, txt=None, cause=None):
    j = G.joueur
    if PV['assomme'] > 0 or PV.get('mort'):
        return
    PV['pv'] = max(0.0, PV['pv'] - n)
    PV['dernier_coup'] = 0.0
    PV['flash'] = .35
    G.UI.montrer('pv', 3.0)
    G.secousse(.6)
    G.son.jouer('coup', (j.x, 1.4, j.z), 1.0, rate=.9)
    if txt:
        G.son_bulle(Vec3(j.x, 1.9, j.z), txt, '#ff6b6b')
    if PV['pv'] <= 0:
        if cause is None and par is not None:
            ind = getattr(par, 'ind', None)
            import gens
            cause = 'Tabassé par %s' % (gens.nom_complet(ind) if ind else 'quelqu\'un')
        mourir(cause or 'Trop de coups')


def perdre(n, cause):
    """perdre des PV sans coup (dents serrées...) : on peut en mourir aussi."""
    if PV.get('mort'):
        return
    PV['pv'] = max(0.0, PV['pv'] - n)
    PV['flash'] = max(PV['flash'], .15)
    G.UI.montrer('pv', 2.0)
    if PV['pv'] <= 0:
        mourir(cause)


def mourir(cause):
    """0 PV : c'est fini. Écran de fin, on recommence la soirée (ou on quitte)."""
    if PV.get('mort'):
        return
    j = G.joueur
    if G.TEST_MODE:                                  # en test : on note et on continue
        G.TEST_MORTS = getattr(G, 'TEST_MORTS', 0) + 1
        PV['pv'] = PV['max']
        return
    PV['mort'] = True
    PV['pv'] = 0.0
    G.sauvegarde.mort()
    a = rng.uniform(0, 6.28)
    if j.etat == 'ko':
        j.ko_t = 9999.0
    else:
        j.ko(9999.0, (math.sin(a) * 2, 2, math.cos(a) * 2))
    for b in list(BAGARRES):
        b[0].dire(rng.choice(["Euh... il bouge plus.", "Oh non. Oh non non non.", "Appelez les pompiers !"]), 3.0)
        fin_bagarre(b[0])
    G.UI.notif(cause, color.hex('#ff5a5a'), 3.0)
    invoke(G.nuit.finir, 'mort', cause, delay=2.4)          # V19 : réveil aux urgences, écran du lendemain


def assomme():
    j = G.joueur
    PV['assomme'] = 4.0
    a = rng.uniform(0, 6.28)
    j.ko(5.0, (math.sin(a) * 3, 3, math.cos(a) * 3))
    j.reste_mou = True
    G.UI.gros('K.O. !', 'Tu vois des étoiles... et des pigeons.', color.hex('#ff6b6b'), 3.5)
    madness(100, 'Se faire mettre K.O.')
    for b in list(BAGARRES):
        b[0].dire(rng.choice(["Et voilà.", "Bien fait.", "Fallait pas me chercher."]), 2.5)
        fin_bagarre(b[0])


def reveil():
    import magasin
    j = G.joueur
    j.reste_mou = False
    PV['pv'] = 60.0
    perte = round(magasin.ETAT['argent'] * .5, 2)
    G.au_depart()
    if perte > 0:
        magasin.payer_argent(perte)
        G.UI.gros('Réveil difficile', "Quelqu'un t'a fait les poches pendant ta sieste : -%s" % (
            ('%.2f €' % perte).replace('.', ',')), color.hex('#ffd166'), 4)
    else:
        G.UI.gros('Réveil difficile', "Heureusement, t'avais plus un sou. Rien à voler.", color.hex('#ffd166'), 4)


def maj(dt):
    PV['dernier_coup'] += dt
    PV['flash'] = max(0.0, PV['flash'] - dt)
    if PV['assomme'] > 0:
        PV['assomme'] -= dt
        if PV['assomme'] <= 0:
            reveil()
        return
    # plus de PV qui remontent tout seuls (100 PV max, on peut mourir) : manger en rend
    for b in list(BAGARRES):
        maj_bagarre(b, dt)


# ---------------------------------------------------------------------------
#  LE JOUEUR FRAPPE
# ---------------------------------------------------------------------------
def frapper():
    j = G.joueur
    if j.etat != 'ok' or G.JS['sitting'] or G.JS['arrete'] or G.objets.monture():
        return
    if j.geste == 'coup' and j.gt < .3:
        return
    if G.taz.calin_auto():                         # V15 : sous taz, tout le monde est ton ami : pas de coup
        if j.btime <= 0:
            j.dire(rng.choice(["Frapper ? Non... je vous aime trop.", "Viens plutôt là, câlin !",
                               "La violence, c'est pas mon délire ce soir."]), 1.8, '#ff9ad0')
        j.geste, j.gt, j.geste_dur = 'calin', 0.0, 1.6
        return
    j.yaw = G.lerp_angle(j.yaw, G.cam_state['yaw'], .7)
    j.geste, j.gt, j.geste_dur = 'coup', 0.0, .36
    G.son.jouer('whoosh', (j.x, 1.2, j.z), .6)
    a = math.radians(j.yaw)
    fx, fz = math.sin(a), math.cos(a)
    f = G.soiree.fx()
    portee = 1.55
    best, bs = None, -1
    for p in G.NPCS:
        if p.etat != 'ok' or not p.actif or p.role in ('danseur',) and not G.JS['in_club']:
            continue
        dx, dz = p.x - j.x, p.z - j.z
        d = math.hypot(dx, dz)
        if 1e-3 < d < portee:
            al = (dx * fx + dz * fz) / d
            if al > .25:
                sc = al - d * .3
                if sc > bs:
                    best, bs = p, sc
    # rate son coup quand on est tres bourre
    if best is not None and rng.random() < f['trebuche'] * .35:
        j.dire(rng.choice(["Raté !", "Woups...", "Il bouge tout le temps !"]), 1.4)
        if rng.random() < .5:
            j.ko(1.0, (fx * 3, 1.5, fz * 3))
        return
    if best is None:
        G.objets.coup_de_pied(j, fx, fz)
        return
    j.yaw = math.degrees(math.atan2(best.x - j.x, best.z - j.z))
    toucher(best, fx, fz)


def toucher(p, fx, fz):
    import gens
    import magasin
    G.son_bulle(Vec3(p.x, 1.7, p.z), rng.choice(COUP_LINES), '#ffd166')
    G.son.jouer('coup', (p.x, 1.4, p.z), 1.0)
    G.secousse(.35)
    if p is G.bouncer:
        madness(300, 'Frapper le videur')
        p.secouer((fx * 2, 0, fz * 2))
        p.dire("... T'as vraiment fait ça ?", 2.2, '#ff6b6b')
        G.dialogues.ETAT['videur']['banni'] = 300.0
        G.dialogues.ETAT['videur']['humeur'] -= 5
        j = G.joueur
        j.ko(2.5, (-fx * 12, 7, -fz * 12))
        degats(35, p, '* PROJETÉ *')
        G.boite.sortir_file()
        return
    if p.role == 'flic':
        madness(250, 'Frapper un policier')
        p.ko(1.8, (fx * 7, 3, fz * 7), par_joueur=True)
        G.police.appeler(G, 'outrage') if hasattr(G.police, 'appeler') else None
        return
    if p is G.gerant:
        madness(200, 'Frapper le gérant')
        p.ko(2.0, (fx * 7, 3, fz * 7), par_joueur=True)
        magasin.GS['susp'] = 1.0
        magasin.GS['banni'] = 240.0
        G.combat_appel_police = True
        return
    ind = getattr(p, 'ind', None)
    p.ko(1.6, (fx * 7.5, 3.2, fz * 7.5), par_joueur=True)
    G.compter_ko(p)
    madness(60, 'Frapper un inconnu')
    G.dialogues.rep(-1.2)
    if ind is not None:
        ind['relation'] = max(-5, ind['relation'] - 4)
        ind['colere'] = 1.0
        A = gens.ARCH[ind['arch']]
        p.dire(A['frappe'], 2.6, '#ff9a9a')
        riposte = ind['agr'] > .45 or ind['arch'] in ('sportif', 'punk', 'mamie') or gens.a_trait(ind, 'Susceptible')
        if riposte:
            p.riposte_t = 1.7
            if p not in [b[0] for b in BAGARRES]:
                BAGARRES.append([p, 0.0, 0])
        elif getattr(p, 'groupe', None) is not None:
            G.gens.GROUPES[p.groupe]['hostile'] = True
    else:
        p.dire(rng.choice(G.AIE_LINES), 1.8, '#ff9a9a')
    alerte_voisins(p, 'coup')


def alerte_voisins(p, kind):
    """les temoins reagissent ; parfois quelqu'un appelle la police."""
    import gens
    n = 0
    appel = False
    for q in G.NPCS:
        if q is p or not q.actif or q.etat != 'ok' or q.role in ('danseur', 'dj', 'flic', 'videur'):
            continue
        d = math.hypot(q.x - G.joueur.x, q.z - G.joueur.z)
        if d < 9:
            n += 1
            if rng.random() < .35 and not q.bul:
                q.dire(rng.choice(["Oh là là !", "Mais il est fou !", "Appelez quelqu'un !", "Hé ! Arrête !"]), 2.2)
            ind = getattr(q, 'ind', None)
            if ind and ind['arch'] in ('cadre', 'mamie', 'bobo') and rng.random() < .25:
                appel = True
    if appel and not G.police.P['actif'] and kind == 'coup':
        G.UI.notif("Quelqu'un a appelé la police !", color.hex('#ff6b6b'))
        G.police.appeler()


# ---------------------------------------------------------------------------
#  BAGARRES : le PNJ rend les coups
# ---------------------------------------------------------------------------
def bagarre(p):
    if p not in [b[0] for b in BAGARRES]:
        BAGARRES.append([p, 0.0, 0])
        p.riposte_t = .6


def fin_bagarre(p):
    for b in list(BAGARRES):
        if b[0] is p:
            BAGARRES.remove(b)
    p.retour = True
    p.poursuit = False


def frappe_pnj(p, dmg=None, nom=None):
    """p donne un coup au joueur s'il est a portee."""
    import gens
    j = G.joueur
    d = math.hypot(j.x - p.x, j.z - p.z)
    p.geste, p.gt, p.geste_dur = 'coup', 0.0, .36
    if d > 1.6 or j.etat != 'ok' or PV['assomme'] > 0 or G.minijeu():
        return False
    ind = getattr(p, 'ind', None)
    if dmg is None:
        dmg = 14
        if ind:
            dmg = {'sportif': 24, 'punk': 16, 'mamie': 8, 'cadre': 10, 'teufeur': 11, 'gothique': 10}.get(ind['arch'], 12)
    a = math.atan2(j.x - p.x, j.z - p.z)
    txt = rng.choice(COUP_LINES) if not (ind and ind['arch'] == 'mamie') else '* COUP DE SAC *'
    degats(dmg, p, txt)
    gi = getattr(p, 'groupe', None)
    if gi is not None and G.gens.GROUPES[gi].get('volee') and G.gens.a_enceinte_de(gi) is not None:
        G.gens.reprendre_enceinte(gi, p)           # il t'a eu : il reprend leur enceinte
    if PV['pv'] > 0:
        k = 3.5 + dmg * .2
        if rng.random() < .35 + dmg / 60:
            j.ko(1.1, (math.sin(a) * k, 2.4, math.cos(a) * k))
        else:
            j.secouer((math.sin(a) * k, 0, math.cos(a) * k))
    return True


def maj_bagarre(b, dt):
    p = b[0]
    b[1] += dt
    j = G.joueur
    if not p.actif:
        fin_bagarre(p)
        return
    if p.etat != 'ok':
        if p.etat == 'ko' and p.par_joueur:
            b[2] += 1
            p.par_joueur = False
            if b[2] >= 2:
                madness(120, 'Gagner une bagarre')
                p.ind and p.dire(rng.choice(["Ok, ok, t'as gagné !", "J'abandonne !", "Pitié !"]), 2.5)
                fin_bagarre(p)
        return
    d = math.hypot(j.x - p.x, j.z - p.z)
    if b[1] > 22 or d > 16 or PV['assomme'] > 0:
        p.dire(rng.choice(["Et reviens pas !", "Lâche !", "Pfff. Pas la peine."]), 2.2)
        fin_bagarre(p)
        return
    p.retour = False
    if d > 1.1:
        p.aller_vers(j.x, j.z, 3.9, dt, poursuite=True)
    else:
        p.vit = 0.0
        p.yaw = math.degrees(math.atan2(j.x - p.x, j.z - p.z))
    p.riposte_t = getattr(p, 'riposte_t', 1.0) - dt
    if p.riposte_t <= 0 and d < 1.5:
        p.riposte_t = rng.uniform(.9, 1.5)
        frappe_pnj(p)


def en_bagarre(p):
    return any(b[0] is p for b in BAGARRES)
