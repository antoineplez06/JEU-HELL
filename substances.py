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
TAZ = P('taz', 'Taz', 'illicite', 1, 0.0, 5.0, 'cachet', '#4f86f0', '#c4dcff', '#26489c',
        "Un cachet bleu en forme de diamant, avec une tête de diable gravée dessus.", [], special='taz')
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
    rita_t=0.0, rita_dur=0.0, rita_prises=0,          # V31 : la ritaline (pharmacie.py)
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
DUREE_LSD = 720.0          # LSD : ~10 h dans la vraie vie -> 12 min de jeu (montée ~1 min)
DUREE_TAZ = 420.0          # MDMA : 3 à 6 h -> 7 min (montée ~45 s, redescente ~1 min 30)
DUREE_COKE = 110.0         # cocaïne sniffée : 20 à 40 min -> ~2 min par trace (on peut relancer, jusqu'à 4 min)
DUREE_POP = 35.0           # poppers : 1 à 2 min -> 35 s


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
        lab = '%s  —  %s' % (prod.nom + (' (1 cachet)' if prod is TAZ else ''), BO_euros(prod.prix))
        ch.append((lab, (lambda prod=prod: acheter_dealer(p, prod)) if arg >= prod.prix
                   else (lambda prod=prod: pas_assez(p, prod))))
        if prod is TAZ:
            ch.append(('Un pochtar de taz (2 à 10, moins cher à la pièce)...', lambda: menu_pochtar(p)))
    ch.append(("C'est quoi la différence entre le joint et le Royal ?", lambda: expliquer(p)))
    ch.append(('Rien, je passais.', d.fermer))
    d.ouvrir(p, txt + '\n(Tu as %s)' % BO_euros(arg), ch, titre='Jordan  ·  « Le Pharmacien »', col='#9fe0d8')


def prix_pochtar(n):
    """plus tu en prends, moins c'est cher à la pièce : 1 = 5 €, 2 = 9 €, 5 = 19 €, 10 = 33 €."""
    return float(round(TAZ.prix * n ** .82))


def menu_pochtar(p, page=0):
    d = G.dialogues
    arg = G.magasin.ETAT['argent']
    ch = []
    ns = range(2, 7) if page == 0 else range(7, 11)
    for n in ns:
        pr = prix_pochtar(n)
        lab = '%d taz  —  %s  (%s pièce)' % (n, BO_euros(pr), BO_euros(pr / n))
        ch.append((lab, (lambda n=n: acheter_dealer(p, TAZ, n)) if arg >= pr else (lambda: pas_assez(p, TAZ))))
    ch.append(('Plus...' if page == 0 else 'Moins...', lambda: menu_pochtar(p, 1 - page)))
    ch.append(('Retour', lambda: menu_dealer(p, "Autre chose ?")))
    d.ouvrir(p, "Combien t'en veux dans le pochtar ? Dix max, je suis pas grossiste.\n(Tu as %s)" % BO_euros(arg), ch,
             titre='Jordan  ·  « Le Pharmacien »', col='#9fe0d8')


def remodeler_taz(o):
    """le pochtar se vide : on redessine le sachet avec les cachets qui restent."""
    try:
        n = max(1, int(round(o.cl)))
        if getattr(o, '_mod', None) == n:
            return
        o._mod = n
        import formes as F
        mb = F.MB()
        BO.modele(o.p, mb, n=n)
        o.node.remove_node()
        o.node = mb.node('objet')
        o.node.reparent_to(o.ent)
    except Exception:
        pass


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


def acheter_dealer(p, prod, n=1):
    mg = G.magasin
    if len(mg.INV) >= mg.MAX_INV:
        G.dialogues.ouvrir(p, "T'as les mains pleines, frère. Range un truc.", [('Ah oui.', G.dialogues.fermer)],
                           titre='Jordan  ·  « Le Pharmacien »')
        return
    prix = prix_pochtar(n) if (prod is TAZ and n > 1) else prod.prix
    mg.ETAT['argent'] -= prix
    G.UI.popup_argent(-prix)
    o = mg.Objet(prod, (G.joueur.x, 1, G.joueur.z), paye=True)
    if n > 1:
        o.cl = n
        remodeler_taz(o)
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
    """ce que le videur et la police confisquent s'ils le trouvent (dans la barre ou les poches)."""
    return o is not None and o.p is not None and o.p.special in ILLICITES and o.paye


def planquable(o):
    """V15 : le caleçon prend tous les petits trucs (7 places), pas seulement l'illicite."""
    return o is not None and o.p is not None and G.inventaire.rentre_calecon(o)


def cacher():
    mg = G.magasin
    j = G.joueur
    o = mg.tenu()
    if planquable(o):
        if len(CALECON) >= G.inventaire.MAX_CALECON:
            G.UI.notif("Ton caleçon est plein. Il y a des limites.", color.hex('#ffd166'), 3)
            return
        mg.retirer(o)
        o.montrer(False)
        CALECON.append(o)
        j.geste, j.gt, j.geste_dur = 'planque', 0.0, 1.1          # V29 : la main plonge, on regarde autour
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
        if len(mg.INV) >= mg.MAX_INV:
            G.UI.notif('Ta barre est pleine.', color.hex('#ff6b6b'))
            return
        o = CALECON.pop()
        mg.ajouter(o)
        o.montrer(True)
        j.geste, j.gt, j.geste_dur = 'planque', 0.0, .9
        j.dire(rng.choice(['*ressort le truc du caleçon*', 'Il est encore tiède.']), 1.6)
        return
    j.dire(rng.choice(["J'ai rien à planquer.", "Mon caleçon est vide. Triste."]), 1.4)


def fouille():
    """appele par le videur quand il va laisser entrer : renvoie un texte de refus, ou None."""
    mg = G.magasin
    vus = [o for o in mg.INV if cachable(o)]
    poches = [o.p.nom for o in G.inventaire.POCHES if cachable(o)]
    if vus or poches:
        for o in vus:
            mg.retirer(o)
            o.detruire()
        for o in [x for x in G.inventaire.POCHES if cachable(x)]:
            G.inventaire.POCHES.remove(o)
            o.detruire()
        noms = ', '.join(sorted(set([o.p.nom for o in vus] + poches)))
        G.combat.madness(40, 'Se faire confisquer son matos')
        return ("Fouille. Il vide tes poches... C'est quoi ça ? (%s) Ça rentre pas. Je garde. Et toi tu recules." % noms)
    if CALECON:                                    # V15 : le caleçon, il ne le trouve jamais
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


def macher(o):
    """un chewing-gum : pendant 4 minutes, la mâchoire travaille dessus au lieu de serrer les dents."""
    j = G.joueur
    S['gum_t'] = 240.0
    o.cl -= 1
    j.geste, j.gt, j.geste_dur = 'mange', 0.0, 1.0               # V29 : avant, il « buvait » son chewing-gum
    j.dire(rng.choice(["*mâche*", "Menthe forte. Ça pique les yeux.", "*mâche la bouche ouverte*"]), 1.4)
    if o.cl <= 0:
        _fini(o)


def _dents(dt):
    """le taz fait serrer les dents : -5 PV par minute (20 PV max par taz), sauf avec un chewing-gum."""
    j = G.joueur
    S['gum_t'] = max(0.0, S.get('gum_t', 0.0) - dt)
    if k_taz() < .15:
        return
    if S['gum_t'] > 0:
        if rng.random() < dt / 25.0 and j.btime <= 0:
            j.dire(rng.choice(["*mâche frénétiquement*", "*mâche, mâche, mâche*", "Ce chewing-gum, c'est ma vie."]), 1.4)
        return
    if S.get('dents_perdu', 0.0) >= 20.0:
        return
    S['dents_acc'] = S.get('dents_acc', 0.0) + dt * 5.0 / 60.0 * (1 - .4 * G.competences.rang('machoire'))
    if S['dents_acc'] >= 1.0:
        S['dents_acc'] -= 1.0
        S['dents_perdu'] = S.get('dents_perdu', 0.0) + 1.0
        G.combat.perdre(1, 'Mâchoire en vrac (dents serrées sous taz)')
        if rng.random() < .25 and j.btime <= 0:
            j.dire(rng.choice(["*grince des dents*", "Ma mâchoire... je serre trop...", "J'ai mal aux dents.",
                               "Il me faudrait un chewing-gum."]), 1.8)


def _fini(o):
    G.magasin.retirer(o)
    o.detruire()


def taffe(o):
    """une taffe de joint : voir cannabis.py (combustion, montée, effets beuh / shit)."""
    G.cannabis.taffe(o)


def trace(o):
    j = G.joueur
    if S.get('trace_cd', 0) > 0:
        return
    S['trace_cd'] = 1.5
    if not G.TEST_MODE or S.get('trace_jeu_test'):    # V14 : deux mini-jeux selon la situation
        if mode_trace() == 'ligne' or not G.papiers.a_une_cle():
            # V31 : plus de clés ? Pas de « coup de clé » : on se pose une ligne sur le téléphone, et on sniffe à la
            # paille ou au billet (on écrase avec la cuillère si on en a une, sinon avec la tranche de la carte)
            G.trace_coke.entrer(o)                 # posé (assis, banc) ou aux toilettes : la ligne sur le téléphone
        else:
            G.cle_coke.entrer(o)                   # debout, un peu caché : vite fait sur la clé
        return
    o.cl -= 1
    if o.cl <= 0:
        _fini(o)
    appliquer_trace(1.0)


def mode_trace():
    """'ligne' (téléphone posé, le grand mini-jeu) si on est assis ou aux toilettes ; sinon 'cle' (debout, vite fait)."""
    j = G.joueur
    if G.JS.get('sitting') or getattr(j, 'assis', False):
        return 'ligne'
    try:
        if G.D.zone_club(j.x, j.z) in ('wc_h', 'wc_f'):
            return 'ligne'
    except Exception:
        pass
    return 'cle'


def appliquer_trace(dose, finesse_finale=.8):
    """les effets d'une trace : dose = ce qui a vraiment été sniffé (1 = une trace normale)."""
    j = G.joueur
    if dose <= 0:
        return
    j.geste, j.gt, j.geste_dur = 'renifle', .3, 1.0          # V30 : la tête qui remonte, le nez qui pique
    G.son.jouer('renifler', (j.x, 1.6, j.z), .8)
    j.dire(rng.choice(['*sniiiif*', '*SNIF*', 'Hmpf !']) if dose > .3 else '*renifle*', 1.2)
    try:
        G.expressions.apres_trace(j, finesse_finale > .7)       # poudre sous le nez, reniflements qui reviennent
    except Exception:
        pass
    S['coke_traces'] += dose
    k = min(1.6, dose)
    D = DUREE_COKE * (1 + .15 * G.competences.rang('flair'))
    S['coke_t'] = min(D * 2.2, (S['coke_t'] + D * .55 * k) if S['coke_t'] > 0 else D * k)
    G.competences.gagner_xp('coke', 8 + 14 * k)
    S['coke_monte'] = 6.0 if S['coke_t'] <= DUREE_COKE else 0.0
    S['coke_chat'] = 20.0 * k
    G.combat.madness(int(50 * max(.3, k)), 'Une trace')
    G.secousse(.4 * k)
    if finesse_finale < .55 and rng.random() < .5:      # des cailloux dans le nez...
        j.dire(rng.choice(["Aïe, ça brûle le nez...", "*saigne un peu du nez*", "J'ai un caillou dans la narine."]), 2.2)
    n = int(round(S['coke_traces']))
    seuil = int(round(G.corps.seuil_od_coke())) + G.competences.rang('coeur_coke')
    if n >= seuil:
        overdose()
    elif n >= seuil - 2:
        G.UI.notif('Ton cœur fait de la techno hardcore. %d traces : encore une et c\'est l\'hôpital.' % n,
                   color.hex('#ff5f52'), 4.5)


def avaler_taz(o):
    """V15 : le mini-jeu du taz (couper, choisir, avaler avec une boisson) : voir taz_jeu.py et taz.py."""
    if not G.TEST_MODE or S.get('taz_jeu_test'):
        G.taz_jeu.entrer(o)
        return
    G.taz.avaler(1.0)                      # (tests rapides : un cachet entier)
    o.cl -= 1
    if getattr(o, 'morceaux', None):
        o.morceaux = o.morceaux[1:]
    if o.cl <= 0:
        _fini(o)
    else:
        remodeler_taz(o)


def _avaler_taz_ancien(o):
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'avale', 0.0, 1.2
    S['taz_prises'] += 1
    force = max(0.0, 1.0 - S['taz_tol'])
    S['taz_tol'] = min(1.2, S['taz_tol'] + .3)
    if force <= .02:
        j.dire(rng.choice(["... Rien. Ça marche plus.", "J'en ai pris combien déjà ?", "Bof. Plus rien."]), 2)
        G.UI.notif("Le taz ne te fait plus rien : ton corps est saturé.", color.hex('#c8bfae'), 3.5)
    else:
        j.dire(rng.choice(["*gloups*", "Allez hop.", "Le diable bleu est dans la place."]), 1.4)
        S['dents_perdu'] = 0.0                 # chaque taz : on serre les dents (-5 PV/min, 20 PV max, sauf chewing-gum)
        S['taz_force'] = max(S['taz_force'] * min(1.0, S['taz_t'] / 90.0), force)
        S['taz_t'] = DUREE_TAZ if S['taz_t'] <= 0 else min(DUREE_TAZ * 1.3, S['taz_t'] + DUREE_TAZ * .45)
    G.combat.madness(40, 'Avaler un taz')
    o.cl -= 1
    if o.cl <= 0:
        _fini(o)
    else:
        remodeler_taz(o)
        G.UI.notif('Encore %d taz dans le pochtar' % round(o.cl), color.hex('#a9c8ff'), 2.0)


def buvard(o):
    j = G.joueur
    j.geste, j.gt, j.geste_dur = 'langue', 0.0, 1.1
    j.dire(rng.choice(["*le pose sur la langue*", "Ça a un goût de papier.", "Bon. Et maintenant ?"]), 1.8)
    if S['lsd_t'] > 0:                         # un 2e buvard : plus long, plus fort
        S['lsd_t'] = min(DUREE_LSD * 1.5, S['lsd_t'] + DUREE_LSD * .4)
        S['lsd_dur'] = max(S['lsd_dur'], S['lsd_t'])
    else:
        S['lsd_t'] = S['lsd_dur'] = DUREE_LSD
    G.combat.madness(70, 'Un buvard')
    G.competences.gagner_xp('lsd', 30)
    _fini(o)


def renifler(o):
    j = G.joueur
    if S.get('pop_cd', 0) > 0:
        return
    S['pop_cd'] = 1.2
    j.geste, j.gt, j.geste_dur = 'renifle', 0.0, 1.1             # V29 : la fiole sous le nez, la tête qui part
    G.son.jouer('renifler', (j.x, 1.6, j.z), .9, rate=.85)
    try:
        G.expressions.apres_poppers(j)
    except Exception:
        pass
    j.dire(rng.choice(["*SNIIIF*", "Ouh là là...", "WOOOAH"]), 1.4)
    S['pop_t'] = DUREE_POP * (1 + .2 * G.competences.rang('souffle'))
    S['pop_tete'] = 14.0
    o.cl -= 1
    G.combat.madness(30, 'Poppers')
    G.competences.gagner_xp('poppers', 12)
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
            G.taz.reinit()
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
    if S['coke_t'] <= 0:
        return 0.0
    monte = 1.0 - min(1.0, S.get('coke_monte', 0.0) / 6.0)
    return min(1.0, S['coke_t'] / 20.0) * (.25 + .75 * monte)


def k_taz():
    """V15 : l'intensité du taz vient de taz.py (latence, montée vers 1 h, plateau, redescente, tolérance)."""
    try:
        return min(1.0, G.taz.k_effet())
    except Exception:
        return 0.0


def k_lsd():
    if S['lsd_t'] <= 0:
        return 0.0
    ecoule = S['lsd_dur'] - S['lsd_t']
    return min(1.0, max(0.0, (ecoule - 30) / 60.0)) * min(1.0, S['lsd_t'] / 90.0)


def k_pop():
    return min(1.0, S['pop_t'] / 12.0) if S['pop_t'] > 0 else 0.0


def k_descente_coke():
    return min(1.0, S.get('coke_down', 0.0) / 60.0)


def yeux_chat():
    """(V15 : le taz ne donne plus des yeux de chat, mais de vraies pupilles dilatées - expressions.py)"""
    return min(1.0, S['coke_chat'] / 2.0)


def mult_vitesse():
    R = G.competences.rang
    b = (.42 + (.1 if R('roi_nuit') else 0)) * k_coke() + .36 * k_taz() + .16 * (1 + .25 * R('rush')) * k_pop() \
        - .1 * k_joint() - .08 * k_descente_coke()
    return 1.0 + max(-.1, min(.75, b)) + .45 * k_rita()          # V31 : la ritaline s'ajoute par-dessus


def mult_saut():
    b = .55 * k_coke() + .5 * k_taz() + .22 * (1 + .25 * G.competences.rang('rush')) * k_pop()
    return 1.0 + min(.95, b) + .9 * k_rita()                     # V31 : ritaline : on saute bien plus haut


def jauge_coke():
    """V31 (demande d'Enzo) : la barre de la coke monte de 50 % par trace (une trace = la moitié de la barre)."""
    return min(1.0, S['coke_traces'] * .5)


def k_rita():
    """V31 : l'effet de la ritaline (0..1) : montée en ~15 s, plateau, et ça retombe sur la dernière minute."""
    if S['rita_t'] <= 0:
        return 0.0
    ecoule = S['rita_dur'] - S['rita_t']
    return min(1.0, ecoule / 15.0, S['rita_t'] / 60.0)


def fx(f):
    """modifie le dictionnaire d'effets (ivresse + nicotine) avec les substances."""
    kj, kp, kl = k_joint(), k_pop(), k_lsd()
    tete = min(1.0, S['pop_tete'] / 4.0) if S['pop_tete'] > 0 else 0.0
    f = dict(f)
    R = G.competences.rang
    ancre = 1 - .15 * R('ancre')
    tete *= 1 - .25 * R('flush')
    f['vague'] = min(1.0, f.get('vague', 0) + .8 * tete + .45 * kl * ancre)
    f['roulis'] = min(1.0, f.get('roulis', 0) + .9 * tete + .2 * kl * ancre)
    f['balance'] = min(1.0, f.get('balance', 0) + .5 * tete + .1 * kj)
    f['ecran'] = min(1.0, f.get('ecran', 0) + .25 * kj + .3 * kl)
    f['lent'] = min(1.0, f.get('lent', 0) + .15 * kj)
    oeil = 1 + .2 * R('oeil')
    f['psy'] = min(1.0, kl * oeil)
    f['chat'] = yeux_chat() * .5
    # V15 : effets visuels d'après les descriptions réelles (et dosés, sans exagérer)
    kc, kt = k_coke(), k_taz()
    f['pupille'] = min(1.0, kt * 1.2 + .55 * kc)
    f['eblouit'] = .35 * f['pupille']                              # pupilles dilatées : la lumière éblouit
    f['contraste'] = .35 * kj                                      # cannabis : un voile, moins de contraste
    f['hue'] = .45 * kl * oeil                                     # LSD : les couleurs glissent
    f['trainee'] = .5 * kl * oeil                                  # LSD : traînées douces derrière ce qui bouge
    f['couleurs'] = .12 * kt + .22 * kl                            # taz / LSD : couleurs plus vives
    nyst = 0.0
    try:
        if G.taz.phase() == 'plateau':
            nyst = kt * min(1.0, .3 + .35 * G.taz.dose_active())    # taz : les yeux qui tremblent (« eye wiggles »)
    except Exception:
        pass
    if S['coke_traces'] > 4:
        nyst = max(nyst, .2 * kc)
    f['nystag'] = min(.8, nyst)
    f['pulse'] = max(f.get('pulse', 0.0), .5 * kp)                  # poppers : ça cogne dans la tête
    f['flou'] = min(1.0, f.get('flou', 0.0) + .25 * kp)
    f['teinte'] = min(1.0, f.get('teinte', 0.0) + .6 * kp)          # poppers : bouffée de chaleur
    return G.cannabis.fx(f)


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
        rouge.enabled = False                      # V30 : les yeux rougis sont de vrais vaisseaux (visage.py)
        chat.enabled = False                       # V15 : plus d'yeux jaunes : le blanc reste blanc, la pupille grandit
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
    if G.competences.rang('licornes'):                      # Ami des licornes : elles viennent à plusieurs
        items += [(_licorne(), 2.2, 'licorne', 7.0), (_meduse(), 1.8, 'meduse', 4.5)]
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
        S['pigeon_cd'] = rng.uniform(5, 9) * (.6 if G.competences.rang('licornes') else 1.0)
        G.competences.gagner_xp('lsd', 2)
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
    out = list(G.cannabis.cartes())
    if S['coke_traces'] > .3 or S['coke_t'] > 0:
        out.append(('coke', 'COCAÏNE', '#e9f0ff', NJ.nom(NJ.COKE, S['coke_traces']), jauge_coke(),
                    '%d / 10 traces%s' % (round(S['coke_traces']), ('  ·  boost %d s' % S['coke_t']) if S['coke_t'] > 0 else
                                          ('  ·  descente %d s' % S.get('coke_down', 0) if S.get('coke_down', 0) > 0 else ''))))
    if S['rita_t'] > 0:                       # V31 : la ritaline (courir plus vite, sauter plus haut)
        out.append(('ritaline', 'RITALINE', '#f6f6f2', 'Turbo scolaire' if k_rita() < .6 else 'Lapin de Duracell',
                    k_rita(), '%d s  ·  vitesse +%d %%  ·  saut +%d %%' % (S['rita_t'], 100 * .45 * k_rita(),
                                                                         100 * .9 * k_rita())))
    TZ = G.taz
    ph = TZ.phase()
    if ph != 'rien':
        a = TZ.dose_active()
        nom_ph = {'latence': 'ça se digère...', 'montee': 'la montée', 'plateau': 'en pétard', 'descente': 'redescente'}[ph]
        extra = ('  ·  chewing-gum %d s' % S['gum_t'] if S.get('gum_t', 0) > 0 else
                 ('  ·  dents serrées -%d PV' % S.get('dents_perdu', 0) if S.get('dents_perdu', 0) > 0 else ''))
        out.append(('taz', 'TAZ', '#ff5f52' if a > TZ.SEUIL_SYNDROME else '#ff8fd0', nom_ph, min(1.0, TZ.k_effet()),
                    '%s taz actifs  ·  %s%s' % (TZ._fr(round(a, 2)), nom_ph, extra)))
    if S['lsd_t'] > 0:
        ecoule = S['lsd_dur'] - S['lsd_t']
        out.append(('lsd', 'LSD', '#ffd166', NJ.nom(NJ.LSD, ecoule / max(1.0, S['lsd_dur'])),
                    S['lsd_t'] / max(1.0, S['lsd_dur']), '%d s' % S['lsd_t']))
    ct = G.toilettes.carte() if hasattr(G, 'toilettes') else None
    if ct is not None:
        out.append(ct)
    if S['pop_t'] > 0:
        out.append(('poppers', 'POPPERS', '#ff5f52', NJ.nom(NJ.POPPERS, S['pop_t']), min(1.0, S['pop_t'] / DUREE_POP),
                    '%d s' % S['pop_t']))
    return out


# ---------------------------------------------------------------------------
#  UNE FRAME
# ---------------------------------------------------------------------------
def maj(dt):
    S['fume_cd'] = max(0.0, S['fume_cd'] - dt)
    S['trace_cd'] = max(0.0, S.get('trace_cd', 0) - dt)
    S['pop_cd'] = max(0.0, S.get('pop_cd', 0) - dt)
    # cannabis : longue descente, d'autant plus longue qu'on a fumé (un joint ~5 min, beaucoup ~12 min)
    S['tafs'] = max(0.0, S['tafs'] - dt * (1 / 45.0 + S['tafs'] / 1800.0))
    S['coke_traces'] = max(0.0, S['coke_traces'] - dt / 240.0)
    fin_coke = S['coke_t'] > 0 and S['coke_t'] - dt <= 0
    S['coke_t'] = max(0.0, S['coke_t'] - dt)
    S['coke_monte'] = max(0.0, S.get('coke_monte', 0.0) - dt)
    if fin_coke:
        S['coke_down'] = (60.0 + 10.0 * min(6.0, S['coke_traces'])) * (1 - .25 * G.competences.rang('descente_douce'))
        G.joueur.dire(rng.choice(["Oh... la descente...", "Je me sens tout mou d'un coup.", "Encore une ? Non. Si ?"]), 2.0)
    S['coke_down'] = max(0.0, S.get('coke_down', 0.0) - dt)
    S['coke_chat'] = max(0.0, S['coke_chat'] - dt)
    S['rita_t'] = max(0.0, S['rita_t'] - dt)
    S['taz_tol'] = max(0.0, S['taz_tol'] - dt / 900.0)
    S['lsd_t'] = max(0.0, S['lsd_t'] - dt)
    S['pop_t'] = max(0.0, S['pop_t'] - dt)
    S['pop_tete'] = max(0.0, S['pop_tete'] - dt)
    G.cannabis.maj(dt)
    _dents(dt)
    _maj_noir(dt)
    _maj_perso()
    _maj_hallus(dt, k_lsd())
    G.UI.set_substances(cartes(), dt)
