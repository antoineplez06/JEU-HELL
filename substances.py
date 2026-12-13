# -*- coding: utf-8 -*-
"""
SUBSTANCES - poppers (au Pakpak), et ce que vend le dealer de l'autre cote de la route :
joint, Royal, cocaine, taz, LSD. Chaque substance a ses effets, sa carte dans le HUD, et ils
se cumulent (avec l'alcool et la nicotine aussi).

Regles (demandees par Enzo) :
  - joint 10 EUR : ~5 taffes. Les yeux rougissent a chaque taffe ; 20 taffes = yeux rouges au max ;
    30 taffes = on s'endort et on se fait faire les poches.
  - le Royal 50 EUR : 1 taffe de Royal = 5 taffes de joint.
  - cocaine 50 EUR le gramme (3 traces) : on court plus vite, on saute plus haut, yeux de chat quelques
    secondes. 10 traces dans la soiree = overdose, hopital.
  - taz 5 EUR : on court plus vite et on saute plus haut, yeux de chat longtemps. On peut en reprendre
    autant qu'on veut, mais ca fait de moins en moins effet, puis plus du tout.
  - LSD 10 EUR : couleurs completement folles et hallucinations (licorne dans le ciel...).
  - poppers 12 EUR (Pakpak, sous le comptoir) : la tete tourne 10 secondes, on saute plus haut, on court
    plus vite, on devient tout rouge. Pour rentrer en boite avec, il faut le cacher dans son calecon.
  - cocaine et taz font courir et sauter plus que le poppers.

C'est un jeu : ces chiffres sont des regles de jeu, pas des informations sur les vraies substances.
"""
import math
import random
from ursina import Entity, Vec3, color, destroy, camera
import boissons as BO
import formes as F

G = None
rng = random.Random(420)

P = BO.Produit
JOINT = P('joint', 'Joint', 'illicite', 5, 0.0, 10.0, 'joint', '#f3efe4', '#c9b98a', '#7a6a4a',
          "Roulé par le Pharmacien. 5 taffes. Il faut du feu.", [], special='joint')
JOINT.puissance = 1
ROYAL = P('royal', 'Le Royal', 'illicite', 5, 0.0, 50.0, 'royal', '#f6f0dc', '#d4b26a', '#ffd166',
          "Une taffe = 5 taffes de joint. Le Pharmacien a dit : « doucement ».", [], special='joint')
ROYAL.puissance = 5
COKE = P('coke', 'Cocaïne (1 g)', 'illicite', 3, 0.0, 50.0, 'pochon', '#f4f4f8', '#ffffff', '#c9c6dc',
         "3 traces dans le gramme. Au bout de 10 traces dans la soirée : overdose.", [], special='coke')
TAZ = P('taz', 'Taz', 'illicite', 1, 0.0, 5.0, 'pochon', '#ff8fd0', '#ffffff', '#ff5fa8',
        "Un cachet rose avec un dauphin dessus.", [], special='taz')
LSD = P('lsd', 'Buvard de LSD', 'illicite', 1, 0.0, 10.0, 'buvard', '#ffd166', '#ff5f8f', '#2a2a36',
        "Un petit carré de papier avec un smiley.", [], special='lsd')
POPPERS = P('poppers', 'Poppers « Rush Hour »', 'tabac', 6, 0.0, 12.0, 'fiole', '#6a4220', '#ffd23a', '#d6262f',
            "Une petite fiole qui sent le dissolvant. 6 reniflettes. La boîte n'en veut pas : planque-la.",
            [('b', .3, .62, '#ffd23a')], special='poppers')
POPPERS.aura = 0.0
NOUVEAUX = [JOINT, ROYAL, COKE, TAZ, LSD, POPPERS]
for _p in NOUVEAUX:
    if _p.key not in BO.PAR_KEY:
        BO.PRODUITS.append(_p)
        BO.PAR_KEY[_p.key] = _p
ILLICITES = ('joint', 'coke', 'taz', 'lsd', 'poppers', 'beuh', 'shit')
import roulage as _RL
DEALER_MENU = [_RL.BEUH, _RL.SHIT, COKE, TAZ, LSD]

# etat de la soiree
S = dict(
    tafs=0.0,            # unites de joint (1 taffe de joint = 1, de Royal = 5)
    coke_traces=0.0, coke_t=0.0, coke_chat=0.0,
    taz_t=0.0, taz_force=0.0, taz_tol=0.0, taz_prises=0,
    lsd_t=0.0, lsd_dur=0.0,
    pop_t=0.0, pop_tete=0.0,
    fume_cd=0.0,
    noir_t=-1.0, noir_quoi=None,
    vus=set(),
)
CALECON = []
HALLU = []
YEUX = dict(nodes=None)
DUREE_LSD = 200.0


def init(g):
    global G
    G = g


# ---------------------------------------------------------------------------
#  LE DEALER (de l'autre cote de la route)
# ---------------------------------------------------------------------------
DEALER = None


def creer_dealer():
    """appele avant MONDE.finaliser()."""
    global DEALER
    import gens
    ind = gens.generer(random.Random(77), 'teufeur', prenom='Jordan', sexe='M',
                       look=dict(tenue='jogging', haut='#2a2a36', bas='#2a2a36', coiffure='casquette',
                                 casquette_col='#2a2a36', chaussures='#f2f0f5'))
    ind['L']['acc'] = set(ind['L']['acc']) | {'sac'}
    p = G.Perso(ind['L'], 10.0, 56.4, 90, role='passant', taille=ind['taille'])
    p.ind = ind
    p.dealer = True
    p.path = [(-34.0, 56.4), (30.0, 56.4)]
    p.path_i = 0
    p.speed = .9
    p.talk_lines = None
    DEALER = p
    return p


def parler_dealer(p):
    d = G.dialogues
    if S.get('dealer_vexe', 0) > G.game['t']:
        d.ouvrir(p, "Toi je te connais pas. Circule.", [('...', d.fermer)], titre='Jordan  ·  « Le Pharmacien »')
        return
    pol = G.police.P['actif'] if hasattr(G.police, 'P') else False
    if pol:
        d.ouvrir(p, "T'es fou ?! Y a les keufs partout ! Dégage, on se connaît pas.", [('Ok ok...', d.fermer)],
                 titre='Jordan  ·  « Le Pharmacien »')
        return
    txt = rng.choice(["Psst... T'as besoin de quelque chose ?", "Tranquille ? Je dépanne, si tu veux.",
                      "Ouais ? Fais vite, je suis pas là pour faire la causette."])
    menu_dealer(p, txt)


def menu_dealer(p, txt):
    d = G.dialogues
    arg = G.magasin.ETAT['argent']
    ch = []
    for prod in DEALER_MENU:
        lab = '%s  —  %s' % (prod.nom, BO_euros(prod.prix))
        ch.append((lab, (lambda prod=prod: acheter_dealer(p, prod)) if arg >= prod.prix
                   else (lambda prod=prod: pas_assez(p, prod))))
    ch.append(("C'est quoi la différence entre le joint et le Royal ?", lambda: expliquer(p)))
    ch.append(('Rien, je passais.', d.fermer))
    d.ouvrir(p, txt + '\n(Tu as %s)' % BO_euros(arg), ch, titre='Jordan  ·  « Le Pharmacien »', col='#9fe0d8')


def BO_euros(v):
    return ('%.2f €' % v).replace('.', ',')


def expliquer(p):
    menu_dealer(p, "Le joint, c'est le classique. Le Royal, une taffe ça vaut cinq taffes de joint. "
                   "Si tu tires dessus comme un bœuf, tu vas faire dodo sur le trottoir.")


def pas_assez(p, prod):
    S['dealer_refus'] = S.get('dealer_refus', 0) + 1
    G.dialogues.ouvrir(p, rng.choice(["C'est pas les Restos du cœur ici. Reviens avec la monnaie.",
                                      "T'as pas les sous. Le crédit, c'est mort."]),
                       [('Ok...', G.dialogues.fermer)], titre='Jordan  ·  « Le Pharmacien »')


def acheter_dealer(p, prod):
    mg = G.magasin
    if len(mg.INV) >= 6:
        G.dialogues.ouvrir(p, "T'as les mains pleines, frère. Range un truc.", [('Ah oui.', G.dialogues.fermer)],
                           titre='Jordan  ·  « Le Pharmacien »')
        return
    mg.ETAT['argent'] -= prod.prix
    G.UI.popup_argent(-prod.prix)
    o = mg.Objet(prod, (G.joueur.x, 1, G.joueur.z), paye=True)
    mg.ajouter(o)
    G.combat.madness(60, 'Acheter au dealer')
    G.dialogues.ouvrir(p, rng.choice(["Tiens. On s'est jamais vus.", "Voilà. Et tu le planques, hein.",
                                      "Bonne soirée. Et si on te demande, c'est des bonbons."]),
                       [('Merci...', G.dialogues.fermer)], titre='Jordan  ·  « Le Pharmacien »', col='#9fe0d8')
    # un flic qui passe pas loin ?
    for f in getattr(G.police, 'FLICS', []):
        if f.actif and math.hypot(f.x - p.x, f.z - p.z) < 14 and rng.random() < .5:
            G.police.appeler(G, 'deal') if hasattr(G.police, 'appeler') else None
            break


# ---------------------------------------------------------------------------
#  CALECON : on y planque le poppers (et le reste) pour passer le videur
# ---------------------------------------------------------------------------
def cachable(o):
    return o is not None and o.p is not None and o.p.special in ILLICITES and o.paye


def cacher():
    mg = G.magasin
    j = G.joueur
    o = mg.tenu()
    if cachable(o):
        if len(CALECON) >= 3:
            G.UI.notif("Ton caleçon est plein. Il y a des limites.", color.hex('#ffd166'), 3)
            return
        mg.retirer(o)
        o.montrer(False)
        CALECON.append(o)
        j.geste, j.gt, j.geste_dur = 'attrape', 0.0, .6
        j.dire(rng.choice(['*planque discrètement*', '*regarde à gauche, à droite...*', 'Personne a rien vu.']), 1.8)
        G.UI.notif('Caché dans le caleçon : %s' % o.p.nom, color.hex('#7dffb0'), 3)
        G.combat.madness(15, 'Planquer un truc dans son caleçon')
        if mg.ETAT['dans_pak'] or any(math.hypot(q.x - j.x, q.z - j.z) < 3 and getattr(q, 'ind', None)
                                      for q in G.NPCS if q.actif and q.etat == 'ok'):
            for q in G.NPCS:
                if q.actif and q.etat == 'ok' and getattr(q, 'ind', None) and math.hypot(q.x - j.x, q.z - j.z) < 3:
                    q.dire(rng.choice(["... Il vient de mettre quoi dans son slip, lui ?", "J'ai rien vu. J'ai RIEN vu.",
                                       "Euh... ça va ?"]), 2.5)
                    break
        return
    if CALECON:
        if len(mg.INV) >= 6:
            G.UI.notif('Tes mains sont pleines.', color.hex('#ff6b6b'))
            return
        o = CALECON.pop()
        mg.ajouter(o)
        o.montrer(True)
        j.dire(rng.choice(['*ressort le truc du caleçon*', 'Il est encore tiède.']), 1.6)
        return
    j.dire(rng.choice(["J'ai rien à planquer.", "Mon caleçon est vide. Triste."]), 1.4)


def fouille():
    """appele par le videur quand il va laisser entrer : renvoie un texte de refus, ou None."""
    mg = G.magasin
    vus = [o for o in mg.INV if cachable(o)]
    if vus:
        for o in vus:
            mg.retirer(o)
            o.detruire()
        noms = ', '.join(sorted(set(o.p.nom for o in vus)))
        G.combat.madness(40, 'Se faire confisquer son matos')
        return ("Fouille. ... C'est quoi ça ? (%s) Ça rentre pas. Je garde. Et toi tu recules." % noms)
    if CALECON and rng.random() < .12 * (1 - .4 * G.competences.rang('discret')):
        o = CALECON.pop()
        o.detruire()
        return "Il te palpe... jusqu'au caleçon. « Ah ouais, carrément. » Il confisque ton %s. Recule." % o.p.nom
    if CALECON:
        G.UI.notif("Il te palpe vite fait... il n'a rien trouvé. Ouf.", color.hex('#7dffb0'), 3.5)
        G.combat.madness(80, 'Passer la fouille avec un truc dans le caleçon')
    return None


# ---------------------------------------------------------------------------
#  CONSOMMER (clic droit / B sur l'objet tenu)
# ---------------------------------------------------------------------------
def utiliser(o):
    j = G.joueur
    sp = o.p.special
    if j.etat != 'ok':
        return
    if sp == 'joint':
        taffe(o)
    elif sp == 'coke':
        trace(o)
    elif sp == 'taz':
        avaler_taz(o)
    elif sp == 'lsd':
        buvard(o)
    elif sp == 'poppers':
        renifler(o)


def _fini(o):
    G.magasin.retirer(o)
    o.detruire()


def taffe(o):
    j = G.joueur
    if S['fume_cd'] > 0:
        return
    if not getattr(o, 'allumee', False):
        if G.magasin.a_briquet():
            o.allumee = True
            j.dire('*tchk*', 1.0)
            G.son.jouer('briquet', (j.x, 1.5, j.z), .8)
            G.gens.fumee(j.rig.main_d, 2)
            return
        j.dire("Il me faut du feu...", 1.6)
        G.UI.notif("Pas de feu ! Briquet au Pakpak, ou demande à quelqu'un.", color.hex('#ffd166'), 3)
        return
    S['fume_cd'] = 1.4
    G.son.jouer('taffe', (j.x, 1.6, j.z), .7, rate=.9)
    G.apparence.a_fume()
    j.geste, j.gt, j.geste_dur = 'fume', 0.0, 1.1
    G.gens.fumee(j.rig.main_d, 5, '#cfe6c8')
    pu = getattr(o, 'puissance', getattr(o.p, 'puissance', 1))
    S['tafs'] += pu
    o.cl -= 1
    q = getattr(o, 'q', None)
    if q is not None:                         # joint roule main : ses defauts se sentent
        o.taffes_faites = getattr(o, 'taffes_faites', 0) + 1
        if q['tonc'] is None and rng.random() < .35:
            j.dire(rng.choice(["AÏE ! Du tabac brûlant dans la bouche !", "*tousse* Pas de filtre, mauvaise idée."]), 1.8)
            G.son.jouer('toux', (j.x, 1.6, j.z), .7)
        elif q['tonc'] is not None and q['tonc'].get('serre', .7) > 1.0 and rng.random() < .4:
            j.dire("*aspire comme un fou* Il tire pas, ce tonc est trop serré...", 1.8)
            S['tafs'] -= pu * .5
        elif q.get('tasse', 0) > 2.6 and rng.random() < .35:
            j.dire("*aspire, aspire* Trop tassé, il tire rien...", 1.8)
            S['tafs'] -= pu * .4
        if q['serre'] < .45:
            o.cl -= .6
            if rng.random() < .4:
                j.dire(rng.choice(["Il crame comme un cierge, celui-là.", "*le joint brûle tout seul*"]), 1.6)
        if q['reg'] < .3 and rng.random() < .35:
            o.cl -= .4
            j.dire("Il fait le canoë... il brûle que d'un côté.", 1.8)
        if q['colle'] < .35 and o.taffes_faites >= 1 + int(q['colle'] * 6) and o.cl > 0:
            j.dire(rng.choice(["*le joint se défait dans ses doigts*", "NON ! Il s'ouvre ! Mal collé..."]), 2.0)
            o.cl = 0
    G.competences.gagner_xp('debrouille', 2)
    G.combat.madness(int(8 * max(.5, pu)), 'Taffe de ' + ('Royal' if o.p.key == 'royal' else 'joint'))
    if G.magasin.ETAT['dans_pak']:
        G.magasin.boit_dans_pak(fume=True)
    if S['tafs'] >= 20 and 'yeux20' not in S['vus']:
        S['vus'].add('yeux20')
        G.UI.banniere('CANNABIS', 'Yeux rouges XXL', 'Encore 10 taffes et tu dors.', '#7dd957')
    if o.cl <= 0:
        j.dire(rng.choice(['*écrase le bout*', 'Fini...', "Il est où le reste ?"]), 1.6)
        _fini(o)
    if S['tafs'] >= 30:
        dodo()


def trace(o):
    j = G.joueur
    if S.get('trace_cd', 0) > 0:
        return
    S['trace_cd'] = 1.5
    j.geste, j.gt, j.geste_dur = 'boire', 0.0, .8
    G.son.jouer('renifler', (j.x, 1.6, j.z), .8)
    j.dire(rng.choice(['*sniiiif*', '*SNIF*', 'Hmpf !']), 1.2)
    S['coke_traces'] += 1
    S['coke_t'] = 28.0
    S['coke_chat'] = 9.0
    o.cl -= 1
    G.combat.madness(50, 'Une trace')
    G.secousse(.4)
    if o.cl <= 0:
        _fini(o)
    n = int(round(S['coke_traces']))
    if n >= 10:
        overdose()
    elif n >= 8:
        G.UI.notif('Ton cœur fait de la techno hardcore. %d traces : encore une et c\'est l\'hôpital.' % n,
                   color.hex('#ff5f52'), 4.5)


def avaler_taz(o):
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'boire', 0.0, .7
    S['taz_prises'] += 1
    force = max(0.0, 1.0 - S['taz_tol'])
    S['taz_tol'] = min(1.2, S['taz_tol'] + .3)
    if force <= .02:
        j.dire(rng.choice(["... Rien. Ça marche plus.", "J'en ai pris combien déjà ?", "Bof. Plus rien."]), 2)
        G.UI.notif("Le taz ne te fait plus rien : ton corps est saturé.", color.hex('#c8bfae'), 3.5)
    else:
        j.dire(rng.choice(["*gloups*", "Allez hop.", "Le dauphin est dans la place."]), 1.4)
        S['taz_force'] = max(S['taz_force'] * (S['taz_t'] / 160.0), force)
        S['taz_t'] = 160.0
    G.combat.madness(40, 'Avaler un taz')
    _fini(o)


def buvard(o):
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'boire', 0.0, .7
    j.dire(rng.choice(["*le pose sur la langue*", "Ça a un goût de papier.", "Bon. Et maintenant ?"]), 1.8)
    S['lsd_t'] = max(S['lsd_t'], DUREE_LSD)
    S['lsd_dur'] = DUREE_LSD
    G.combat.madness(70, 'Un buvard')
    _fini(o)


def renifler(o):
    j = G.joueur
    if S.get('pop_cd', 0) > 0:
        return
    S['pop_cd'] = 1.2
    j.geste, j.gt, j.geste_dur = 'boire', 0.0, .6
    G.son.jouer('renifler', (j.x, 1.6, j.z), .9, rate=.85)
    j.dire(rng.choice(["*SNIIIF*", "Ouh là là...", "WOOOAH"]), 1.4)
    S['pop_t'] = 16.0
    S['pop_tete'] = 10.0
    o.cl -= 1
    G.combat.madness(30, 'Poppers')
    if G.magasin.ETAT['dans_pak']:
        G.magasin.boit_dans_pak(fume=True)
    if o.cl <= 0:
        _fini(o)


# ---------------------------------------------------------------------------
#  NOIR : on s'endort (joint) ou overdose (cocaine)
# ---------------------------------------------------------------------------
def dodo():
    if S['noir_t'] >= 0:
        return
    S['noir_t'] = 0.0
    S['noir_quoi'] = 'dodo'
    j = G.joueur
    j.ko(3.0, (0, 0, 0))
    j.reste_mou = True
    G.UI.gros('ZZZ...', 'Tu t\'endors sur le trottoir.', color.hex('#7dd957'), 4)


def overdose():
    if S['noir_t'] >= 0:
        return
    S['noir_t'] = 0.0
    S['noir_quoi'] = 'od'
    j = G.joueur
    j.ko(3.0, (0, 0, 0))
    j.reste_mou = True
    G.UI.gros('OVERDOSE', '', color.hex('#ff5f52'), 6)


def _maj_noir(dt):
    if S['noir_t'] < 0:
        return
    S['noir_t'] += dt
    t = S['noir_t']
    j = G.joueur
    j.reste_mou = True
    G.soiree.ETAT['noir'] = min(1.0, t / 2.0) if t < 6.0 else max(0.0, 1 - (t - 6.0) / 1.5)
    if t > 3.0 and not S.get('noir_fait'):
        S['noir_fait'] = True
        mg = G.magasin
        if S['noir_quoi'] == 'dodo':
            perdu = mg.ETAT['argent'] * .5
            mg.ETAT['argent'] -= perdu
            pris = []
            for o in list(mg.INV):
                if o.paye and rng.random() < .5:
                    pris.append(o.p.nom if o.p else 'un truc')
                    mg.retirer(o)
                    o.detruire()
            G.UI.gros('DEUX HEURES PLUS TARD...', 'Tu te réveilles sur le trottoir. On t\'a pris %s%s.' % (
                BO_euros(perdu), (' et : ' + ', '.join(pris[:3])) if pris else ''), color.hex('#7dd957'), 5)
            S['tafs'] = 12.0
            G.combat.madness(300, "S'endormir défoncé sur le trottoir")
        else:
            frais = min(mg.ETAT['argent'], 80.0)
            mg.ETAT['argent'] -= frais
            G.UI.gros('OVERDOSE', 'Les pompiers te récupèrent. Réveil à l\'hôpital, %s de frais. '
                                  'Ton cœur te dit merci.' % BO_euros(frais), color.hex('#ff5f52'), 5)
            S['coke_traces'] = 0.0
            S['coke_t'] = S['coke_chat'] = 0.0
            S['taz_t'] = 0.0
            G.combat.madness(600, 'Overdose')
            G.au_depart()
        j.ko(1.5, (0, 0, 0))
    if t > 7.5:
        S['noir_t'] = -1.0
        S['noir_fait'] = False
        j.reste_mou = False
        if S['noir_quoi'] == 'od':
            G.UI.notif("Les drogues, c'est vraiment dangereux. Même dans un jeu, t'as eu chaud.", color.hex('#c8bfae'), 5)


# ---------------------------------------------------------------------------
#  EFFETS (se cumulent avec l'alcool et la nicotine)
# ---------------------------------------------------------------------------
def k_joint():
    return min(1.0, S['tafs'] / 20.0)


def k_coke():
    return min(1.0, S['coke_t'] / 8.0) if S['coke_t'] > 0 else 0.0


def k_taz():
    if S['taz_t'] <= 0:
        return 0.0
    monte = min(1.0, (160.0 - S['taz_t']) / 12.0 + .2)
    descend = min(1.0, S['taz_t'] / 25.0)
    return S['taz_force'] * monte * descend


def k_lsd():
    if S['lsd_t'] <= 0:
        return 0.0
    ecoule = S['lsd_dur'] - S['lsd_t']
    return min(1.0, max(0.0, (ecoule - 8) / 25.0)) * min(1.0, S['lsd_t'] / 30.0)


def k_pop():
    return min(1.0, S['pop_t'] / 6.0) if S['pop_t'] > 0 else 0.0


def yeux_chat():
    return max(min(1.0, S['coke_chat'] / 2.0), min(1.0, k_taz() * 1.5))


def mult_vitesse():
    b = .42 * k_coke() + .36 * k_taz() + .16 * k_pop() - .1 * k_joint()
    return 1.0 + max(-.1, min(.75, b))


def mult_saut():
    b = .55 * k_coke() + .5 * k_taz() + .22 * k_pop()
    return 1.0 + min(.95, b)


def fx(f):
    """modifie le dictionnaire d'effets (ivresse + nicotine) avec les substances."""
    kj, kp, kl = k_joint(), k_pop(), k_lsd()
    tete = min(1.0, S['pop_tete'] / 4.0) if S['pop_tete'] > 0 else 0.0
    f = dict(f)
    f['vague'] = min(1.0, f.get('vague', 0) + .8 * tete + .45 * kl)
    f['roulis'] = min(1.0, f.get('roulis', 0) + .9 * tete + .2 * kl)
    f['balance'] = min(1.0, f.get('balance', 0) + .5 * tete + .1 * kj)
    f['ecran'] = min(1.0, f.get('ecran', 0) + .25 * kj + .3 * kl)
    f['lent'] = min(1.0, f.get('lent', 0) + .15 * kj)
    f['psy'] = kl
    f['chat'] = yeux_chat()
    return f


# ---------------------------------------------------------------------------
#  SUR LE PERSO : yeux rouges, yeux de chat, visage rouge
# ---------------------------------------------------------------------------
def _yeux():
    if YEUX['nodes'] is not None:
        return YEUX['nodes']
    tete = G.joueur.rig.tete
    out = []
    for sx in (-1, 1):
        rouge = Entity(parent=tete, position=(sx * .085, .02, .272), shader=G.RD.LUMINEUX)
        mb = F.MB()
        mb.ell((0, 0, 0), (.04, .058, .006), '#ff3030', seg=12, rings=5)
        mb.ell((0, .004, .004), (.014, .02, .004), '#5a0a0a', seg=8, rings=4)
        mb.node('oeil_rouge').reparent_to(rouge)
        rouge.set_transparency(True)
        chat = Entity(parent=tete, position=(sx * .085, .02, .273), shader=G.RD.LUMINEUX)
        mc = F.MB()
        mc.ell((0, 0, 0), (.04, .058, .006), '#ffd23a', seg=12, rings=5)
        mc.ell((0, 0, .005), (.009, .05, .004), '#141414', seg=8, rings=4)
        mc.node('oeil_chat').reparent_to(chat)
        out.append((rouge, chat))
    YEUX['nodes'] = out
    return out


def _maj_perso():
    yr = k_joint()
    yc = yeux_chat()
    for rouge, chat in _yeux():
        rouge.enabled = yr > .03 and yc < .5
        if rouge.enabled:
            rouge.set_color_scale(1, 1, 1, .25 + .7 * yr)
        chat.enabled = yc >= .5
    kp = k_pop()
    tete = G.joueur.rig.tete
    if kp > .01:
        tete.set_color_scale(1 + .25 * kp, 1 - .38 * kp, 1 - .38 * kp, 1)
        S['rouge_mis'] = True
    elif S.get('rouge_mis'):
        tete.clear_color_scale()
        S['rouge_mis'] = False


# ---------------------------------------------------------------------------
#  HALLUCINATIONS (LSD)
# ---------------------------------------------------------------------------
def _licorne():
    mb = F.MB()
    blanc, rose = '#fbf6ff', '#ff8fd0'
    mb.ell((0, 1.2, 0), (.5, .42, .9), blanc, seg=14, rings=8)
    mb.ell((0, 1.75, .85), (.24, .28, .38), blanc, seg=12, rings=7)
    mb.capsule((0, 1.4, .6), (0, 1.75, .8), .2, blanc, seg=10, rings=4)
    mb.cone((0, 2.0, 1.0), .07, .5, '#ffd23a', M=F.rot_x(30), seg=8)
    for sx in (-1, 1):
        for sz in (-1, 1):
            mb.capsule((sx * .25, 1.0, sz * .5), (sx * .27, .35, sz * .55), .09, blanc, seg=8, rings=3)
    for k, c in enumerate(['#ff5f52', '#ffa53d', '#ffe14a', '#7dd957', '#4fc3ff', '#b07dff']):
        mb.capsule((0, 1.95 - k * .07, .55 - k * .12), (0, 1.5 - k * .1, -.2 - k * .1), .07, c, seg=6, rings=3)
    mb.capsule((0, 1.3, -.85), (0, .9, -1.3), .12, rose, seg=8, rings=3)
    return mb


def _meduse():
    mb = F.MB()
    mb.ell((0, 2.0, 0), (1.1, .8, 1.1), '#7fd0ff', seg=16, rings=8)
    for k in range(8):
        a = k / 8 * 6.283
        mb.capsule((math.cos(a) * .6, 1.6, math.sin(a) * .6), (math.cos(a) * .9, .2, math.sin(a) * .9), .05,
                   '#c9a7ff' if k % 2 else '#ffb3e6', seg=6, rings=3)
    return mb


def _poisson(col):
    mb = F.MB()
    mb.ell((0, 0, 0), (.25, .35, .7), col, seg=12, rings=6)
    mb.cone((0, 0, -.8), .32, .35, col, M=F.rot_x(-90), seg=6)
    mb.ell((.18, .12, .45), .06, '#ffffff', seg=6, rings=4)
    mb.ell((-.18, .12, .45), .06, '#ffffff', seg=6, rings=4)
    return mb


def _creer_hallus():
    j = G.joueur
    items = [(_licorne(), 3.0, 'licorne', 9.0), (_meduse(), 2.5, 'meduse', 6.0)]
    for c in ('#ff5f8f', '#ffd23a', '#4fc3ff', '#7dd957'):
        items.append((_poisson(c), 1.2, 'poisson', 3.5))
    for mb, sc, kind, haut in items:
        e = Entity(position=(j.x, haut, j.z), shader=G.RD.LUMINEUX, scale=sc)
        mb.node(kind).reparent_to(e)
        HALLU.append(dict(e=e, kind=kind, a=rng.uniform(0, 6.28), r=rng.uniform(6, 14), h=haut,
                          v=rng.uniform(.25, .5) * rng.choice((-1, 1))))


def _maj_hallus(dt, kl):
    if kl > .05 and not HALLU:
        _creer_hallus()
        S['pigeon_cd'] = 3.0
    if kl <= .05 and HALLU:
        for h in HALLU:
            destroy(h['e'])
        HALLU.clear()
        return
    if not HALLU:
        return
    j = G.joueur
    t = G.game['t']
    for h in HALLU:
        h['a'] += h['v'] * dt
        x = j.x + math.cos(h['a']) * h['r']
        z = j.z + math.sin(h['a']) * h['r']
        y = h['h'] + math.sin(t * 1.3 + h['a']) * .6
        h['e'].position = Vec3(x, y, z)
        h['e'].rotation_y = math.degrees(-h['a']) + (180 if h['v'] < 0 else 0)
        c = color.hsv((t * 60 + h['a'] * 40) % 360, .5, 1)
        h['e'].set_color_scale(c[0], c[1], c[2], kl)
    # les pigeons et les passants disent des choses bizarres
    S['pigeon_cd'] = S.get('pigeon_cd', 3.0) - dt
    if S['pigeon_cd'] <= 0:
        S['pigeon_cd'] = rng.uniform(5, 9)
        pg = [p for p in getattr(G.vie, 'PIGEONS', []) if math.hypot(p.e.x - j.x, p.e.z - j.z) < 14]
        if pg:
            p = rng.choice(pg)
            G.son_bulle(p.e.position + Vec3(0, .5, 0), rng.choice(
                ["Salut frérot.", "Je suis ton père.", "Le sol est en lave.", "Tu sens les couleurs ?",
                 "Je suis le pigeon cosmique.", "Bonne nuit, petit humain."]), '#ffb3e6')


# ---------------------------------------------------------------------------
#  CARTES DU HUD
# ---------------------------------------------------------------------------
def cartes():
    """liste des cartes a afficher : (cle, titre, couleur, etat, valeur 0..1, texte)."""
    import noms_jauges as NJ
    out = []
    if S['tafs'] > .3:
        out.append(('joint', 'CANNABIS', '#7dd957', NJ.nom(NJ.CANNABIS, S['tafs']), min(1.0, S['tafs'] / 30.0),
                    '%d taffes / 30' % round(S['tafs'])))
    if S['coke_traces'] > .3 or S['coke_t'] > 0:
        out.append(('coke', 'COCAÏNE', '#e9f0ff', NJ.nom(NJ.COKE, S['coke_traces']), min(1.0, S['coke_traces'] / 10.0),
                    '%d / 10 traces%s' % (round(S['coke_traces']), ('  ·  boost %d s' % S['coke_t']) if S['coke_t'] > 0 else '')))
    if S['taz_t'] > 0 or S['taz_tol'] > .05:
        out.append(('taz', 'TAZ', '#ff8fd0', NJ.nom(NJ.TAZ, S['taz_tol'] if S['taz_t'] > 0 or S['taz_tol'] < 1 else 2),
                    min(1.0, S['taz_t'] / 160.0), ('%d s' % S['taz_t']) if S['taz_t'] > 0 else 'redescente'))
    if S['lsd_t'] > 0:
        ecoule = S['lsd_dur'] - S['lsd_t']
        out.append(('lsd', 'LSD', '#ffd166', NJ.nom(NJ.LSD, ecoule / max(1.0, S['lsd_dur'])),
                    S['lsd_t'] / max(1.0, S['lsd_dur']), '%d s' % S['lsd_t']))
    if S['pop_t'] > 0:
        out.append(('poppers', 'POPPERS', '#ff5f52', NJ.nom(NJ.POPPERS, S['pop_t']), S['pop_t'] / 16.0,
                    '%d s' % S['pop_t']))
    return out


# ---------------------------------------------------------------------------
#  UNE FRAME
# ---------------------------------------------------------------------------
def maj(dt):
    S['fume_cd'] = max(0.0, S['fume_cd'] - dt)
    S['trace_cd'] = max(0.0, S.get('trace_cd', 0) - dt)
    S['pop_cd'] = max(0.0, S.get('pop_cd', 0) - dt)
    S['tafs'] = max(0.0, S['tafs'] - dt / 40.0)              # une taffe s'en va toutes les 40 s
    S['coke_traces'] = max(0.0, S['coke_traces'] - dt / 240.0)
    S['coke_t'] = max(0.0, S['coke_t'] - dt)
    S['coke_chat'] = max(0.0, S['coke_chat'] - dt)
    S['taz_t'] = max(0.0, S['taz_t'] - dt)
    S['taz_tol'] = max(0.0, S['taz_tol'] - dt / 900.0)
    S['lsd_t'] = max(0.0, S['lsd_t'] - dt)
    S['pop_t'] = max(0.0, S['pop_t'] - dt)
    S['pop_tete'] = max(0.0, S['pop_tete'] - dt)
    _maj_noir(dt)
    _maj_perso()
    _maj_hallus(dt, k_lsd())
    G.UI.set_substances(cartes(), dt)
