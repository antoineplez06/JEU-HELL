# -*- coding: utf-8 -*-
"""
DIALOGUES - conversations a choix multiples.

On parle a quelqu'un avec la touche Interagir : une fenetre s'ouvre avec ce qu'il dit
et 2 a 7 reponses possibles (touches 1-7 ou clic). Chaque reponse a un effet sur le monde :
  - relation avec la personne (pote / ennemi) et reputation dans le quartier ;
  - infos recuperees (prenom du videur, son chat, le nom de la table VIP, le DJ...)
    qui debloquent de nouvelles repliques ailleurs (videur, serveur, file d'attente) ;
  - bagarres, vols de briquet ou de boisson, cadeaux, place dans la file, etc.
Les reponses disponibles dependent aussi de ton etat d'ivresse (calin, poeme, philosophie).
"""
import math
import random
from ursina import color, Vec3

G = None
rng = random.Random(41)

# etat du monde influence par les dialogues
ETAT = dict(rep=0.0, infos=set(), videur=dict(humeur=0, remarques=0, banni=0.0, cred=0, vip_vrai=False, vus=set()),
            gerant_humeur=0)
INFOS = {
    'videur_nom': "Le videur s'appelle Momo.",
    'videur_chat': "Momo le videur adore son chat, Pistache.",
    'videur_cafe': "Le videur craque pour un café.",
    'nom_vip': "La table VIP est réservée au nom de Kévin-Alexandre.",
    'faux_vip': "La table VIP serait au nom de « Jean-Michel Jarre ».",
    'dj': "Le DJ de ce soir, c'est DJ Krokmou.",
    'gerant_foot': "Le gérant du Pakpak est fan de foot (l'OM).",
}

POEMES = [
    "Ô trottoir, mon frère,\nTu es froid comme ma bière,\nMais toi, tu ne me juges pas.",
    "La lune est un kebab\nQue personne n'a mangé.\nJe pleure. Sauce blanche.",
    "Le Pakpak est ouvert,\nMon cœur, lui, est fermé.\nAh non, c'est l'inverse.",
    "Pigeon, pigeon,\nToi aussi tu marches de travers,\nNous sommes pareils.",
]
PHILO = ["Tu crois que les pigeons savent qu'ils sont des pigeons ?",
         "Si le Pakpak est ouvert 24h/24... quand est-ce qu'il dort, le Pakpak ?",
         "On est tous des canettes, en vrai. Un jour pleines, un jour vides.",
         "Et si c'était le trottoir qui bougeait, pas moi ?"]
VIE = ["Alors en CE2, j'avais un hamster qui s'appelait Gilbert...",
       "Et là, mon ex me dit : « T'as changé ». Mais NON ! J'ai juste une nouvelle casquette !",
       "Mon rêve, c'était d'être astronaute. Ou boulanger. Les deux, en fait."]


def init(g):
    global G
    G = g


def iv():
    return G.soiree.IV.etat


def rep(d):
    ETAT['rep'] = max(-10.0, min(10.0, ETAT['rep'] + d))


def geste(q, nom, d=1.2):
    """V29 : un geste à soi pour chaque action (physique.py : préparation, temps fort, retour)."""
    if q is not None and getattr(q, 'etat', 'ok') == 'ok':
        q.geste, q.gt, q.geste_dur = nom, 0.0, d


INSULTES = ["T'as une tête de pigeon mouillé, toi.", "Ton style, c'est un accident de machine à laver.",
            "Toi, t'es le genre à applaudir quand l'avion atterrit.", "T'as l'air d'un mot de passe oublié.",
            "Même ton ombre a honte de te suivre."]


def info(k):
    if k in ETAT['infos']:
        return
    ETAT['infos'].add(k)
    G.UI.notif('Info notée : ' + INFOS[k], color.hex('#9fe0d8'), 4.5)


def ouvrir(p, texte, choix, titre=None, col='#ffd166'):
    import gens
    G.nuit.rencontre(p)                         # V19 : les gens croisés de la nuit (pour le lendemain)
    try:
        G.telephone.fermer()                    # on range le téléphone pour parler
    except Exception:
        pass
    if titre is None:
        ind = getattr(p, 'ind', None)
        titre = gens.nom_complet(ind) if ind else getattr(p, 'nom_pnj', '...')
    j = G.joueur
    if ETAT.get('avec') is not None and ETAT['avec'] is not p:
        G.parole.couper(ETAT['avec'], fenetre_seule=True)
    ETAT['avec'] = p                              # V14 : il te regarde dans les yeux (expressions.py)
    j.yaw = math.degrees(math.atan2(p.x - j.x, p.z - j.z))
    G.son.jouer('ui_ouvre', None, .45, var=0)
    # V29 : il s'arrête de marcher et se tourne vers nous (en douceur : personnages.ia, conv_t)
    p.conv_t = max(getattr(p, 'conv_t', 0.0), 2.0)
    p.vx = p.vz = 0.0
    p.vit = 0.0
    traits = None
    ind = getattr(p, 'ind', None)
    if ind:
        traits = [(t, gens.TRAITS[t]['col']) for t in ind['traits']]
        if ind['relation'] >= 2:
            traits.append(('ton pote', '#7dffb0'))
        elif ind['relation'] <= -2:
            traits.append(('te déteste', '#ff6b6b'))
    G.UI.dialogue(titre, texte, choix, col, traits, G.competences.libelle_bonus(), attendre=True)
    # V29 : le texte s'écrit au rythme de sa voix, après que notre perso a fini sa phrase ; les choix arrivent ensuite
    G.UI.sur_choix = G.parole.choix_joueur
    G.parole.dire(p, texte, cible=G.UI._dlg_txt, fin_cb=G.UI.montrer_choix)
    # V29b : les répliques que notre perso pourra dire sont fabriquées pendant que l'autre parle
    for lab, _f in choix:
        t_ = G.parole.texte_parle(lab)
        if t_:
            G.voix.preparer(G.joueur, t_, 1)


def fermer():
    G.parole.couper(ETAT.get('avec'), fenetre_seule=True)
    G.UI.fermer()
    G.mouse_reprendre()
    G.son.jouer('ui_ferme', None, .35, var=0)


def dire_et_fermer(p, texte, dur=3.5, col='#ffffff'):
    fermer()
    p.dire(texte, dur, col)


def relation(p, d):
    ind = getattr(p, 'ind', None)
    if ind is None:
        return
    ind['relation'] = max(-5, min(5, ind['relation'] + d))
    rep(d * .4)
    import gens
    gens._PLAQUE['p'] = None        # rafraichit le cartouche


def temoins(p, r=8.0):
    n = 0
    for q in G.NPCS:
        if q is p or not q.actif or q.etat != 'ok' or q.role in ('danseur', 'dj'):
            continue
        if math.hypot(q.x - G.joueur.x, q.z - G.joueur.z) < r:
            n += 1
    return n


# ---------------------------------------------------------------------------
#  PERSONNE ORDINAIRE (archetype + traits)
# ---------------------------------------------------------------------------
def parler(p):
    import gens
    ind = p.ind
    A = gens.ARCH[ind['arch']]
    if ind['relation'] <= -3:
        txt = rng.choice(["Toi, dégage.", "Je te parle pas.", "Encore toi ?!"])
    elif ind['relation'] >= 2:
        txt = rng.choice(["Hé, mon pote ! Ça va ?", "Ah, te revoilà ! Trop bien.", "Mon frère de soirée !"])
    elif G.competences.NIC['aura'] > 45 and rng.random() < .4:
        txt = rng.choice(["Wow... t'as la classe avec ta clope, toi.", "T'as un truc, toi. Une aura.",
                          "Toi, t'as l'air de quelqu'un qui sait des choses."])
        relation(p, 1) if 'aura' not in ind['deja'] else None
        ind['deja'].add('aura')
    elif 'salut' not in ind['deja']:
        pret = ind.pop('accueil_pret', None)       # V29b : choisi (et sa voix fabriquée) quand on s'est approché
        if pret is not None and pret[0] == 'salut':
            txt = pret[1]
        else:
            txt = rng.choice(A['salut'])
            rq = G.apparence.remarque(ind)
            if rq:
                txt = txt + '\n' + rq                  # V29b : le salut (voix déjà prête) d'abord, la remarque ensuite
        ind['deja'].add('salut')
        geste(p, 'salut', 1.3)                    # V29 : petit coucou au premier contact
        r = G.apparence.regard(ind)
        if r >= 1.5:
            relation(p, 1)
        elif r <= -1.5:
            relation(p, -1)
    else:
        pret = ind.pop('accueil_pret', None)
        txt = pret[1] if pret is not None and pret[0] == 'ligne' else gens.ligne(ind)
    menu(p, txt)


def preparer_accueil(p):
    """V29b : on s'approche de quelqu'un : on choisit déjà ce qu'il dira en premier et on fait fabriquer sa voix,
    pour qu'il réponde tout de suite quand on lui parle (la voix met 1 à 4 s à être fabriquée)."""
    import gens
    ind = getattr(p, 'ind', None)
    if ind is None or ind.get('accueil_pret') is not None or ind.get('arch') not in gens.ARCH:
        return
    A = gens.ARCH[ind['arch']]
    if 'salut' not in ind['deja']:
        txt = rng.choice(A['salut'])
        rq = G.apparence.remarque(ind)
        if rq:
            txt = txt + '\n' + rq                      # le salut d'abord : sa voix est déjà prête
        ind['accueil_pret'] = ('salut', txt)
    else:
        txt = gens.ligne(ind)
        ind['accueil_pret'] = ('ligne', txt)
    G.voix.preparer(p, txt, 2)


def menu(p, txt):
    import gens
    import magasin
    ind = p.ind
    ch = []
    ch.append(('Discuter', lambda: discuter(p)))
    uniques = p.choix_uniques() if hasattr(p, 'choix_uniques') else []    # V15 : Marl et ses 2 interactions à lui
    ch += uniques
    t = magasin.tenu()
    clope = t is not None and t.p is not None and t.p.key == 'clope'
    if clope and not getattr(t, 'allumee', False) and not magasin.a_briquet():
        ch.append(('« T\'as du feu ? »', lambda: feu(p)))
    if getattr(p, 'pret_briquet', False):
        ch.append(('Lui rendre son briquet', lambda: rendre_briquet(p)))
    if ind['fume'] and 'gratte' not in ind['deja']:
        ch.append(('« Je peux te gratter une clope ? »', lambda: gratter(p)))
    if _a_clope_a_offrir() and ind['fume'] and 'clope_offerte' not in ind['deja']:
        ch.append(('Lui offrir une clope', lambda: offrir_clope(p)))
    if p in G.boite.file_pnjs():
        ch += G.boite.choix_file(p)
    if ind['detourne'] < .5:
        sujets = list(ind['sujets'])
        autres = [s for k, a in gens.ARCH.items() for s in a['sujets'] if s not in sujets]
        opts = [rng.choice(sujets)] + rng.sample(autres, 2)
        rng.shuffle(opts)
        ch.append(('Détourner son attention…', lambda: menu_sujets(p, opts)))
    else:
        cible = 'son briquet' if ind['briquet'] else ('sa boisson' if p.tient else None)
        if cible:
            pc = chance_vol(p)
            ch.append(('Lui piquer %s  (%d %%)' % (cible, round(pc * 100)), lambda: voler(p)))
    if t is not None and t.p is not None and t.p.alcool and not t.p.special:
        ch.append(('Lui offrir ta boisson', lambda: offrir(p)))
    if p.tient and 'gorgee' not in ind['deja']:
        ch.append(('« Je peux goûter ? »', lambda: gouter(p)))
    e = iv()
    if e >= 3:
        ch.append(('Philosopher sur la vie', lambda: philosopher(p)))
    if e >= 4 or G.taz.calin_auto():
        ch.append(('Lui faire un câlin', lambda: calin(p)))
    if e >= 6:
        ch.append(('Lui réciter un poème', lambda: poeme(p)))
    elif e >= 5:
        ch.append(('Lui raconter toute ta vie', lambda: raconter(p)))
    if ind.get('crush', 0) >= 2 and 'bisou_non' not in ind['deja']:
        ch.append(("L'embrasser", lambda: embrasser(p)))
    elif ind['relation'] > -2 and 'drague_non' not in ind['deja'] and p.role != 'flic':
        ch.append(('Draguer', lambda: menu_drague(p)))
    if not G.papiers.ETAT['cles'] and 'cle_non' not in ind['deja'] and _a_coke() \
            and not G.substances.S.get('cle_pretee'):
        ch.insert(1 + len(uniques), ('Demander une clé pour se remplir les narines', lambda: demander_cle(p)))
        uniques = uniques + [ch[1 + len(uniques)]]          # toujours gardé dans le menu
    if 'roulage' not in ind['deja'] and (G.roulage.a_de_quoi_rouler() or G.roulage.ETAT['roules'] < 3):
        ch.append(('« Tu sais rouler ? »', lambda: demander_rouler(p)))
    if G.cannabis.peut_faire_tirer() and 'tirer' not in ind['deja']:
        ch.append(('« Tu veux tirer ? »', lambda: G.cannabis.faire_tirer(p)))
    ch.append(("L'insulter", lambda: insulter(p)))
    ch.append(('Partir', fermer))
    if len(ch) > 7 + len(uniques):
        n0 = 1 + len(uniques)
        ch = ch[:n0] + ch[-6:]         # on garde toujours « Discuter » (et les choix uniques)
    ouvrir(p, txt, ch)


def _a_coke():
    import magasin
    return next((o for o in magasin.INV if o.p is not None and o.p.special == 'coke' and o.cl > 0), None)


CLE_ARCH = {'teufeur': .45, 'etudiant': .25, 'punk': .35, 'skateur': .3, 'influenceur': .1, 'hipster': .15,
            'gothique': .15, 'cadre': -.15, 'mamie': -.4, 'touriste': -.1, 'vieux_beau': .05, 'sportif': -.2}


def demander_cle(p):
    """V15 : on a perdu ses clés : on demande la sienne à quelqu'un pour taper (la clé ou la ligne sur le tel)."""
    ind = p.ind
    o = _a_coke()
    ch = .3 + .12 * ind['relation'] + CLE_ARCH.get(ind['arch'], 0.0) + .1 * G.competences.rang('discret') \
        if hasattr(G.competences, 'rang') else .3
    ch = max(.05, min(.92, ch))
    if o is None:
        fermer()
        return
    if rng.random() < ch:
        G.substances.S['cle_pretee'] = p
        relation(p, 1) if ind['arch'] in ('teufeur', 'punk') else None
        ouvrir(p, rng.choice(["Ah ouais, je vois le genre... Tiens. Mais tu me la rends, hein.",
                              "Vas-y, tape. Mais la clé, elle revient direct dans ma main.",
                              "*te tend son trousseau* Prends la petite, la grosse c'est celle de ma boîte aux lettres."]),
              [('*prend la clé*', lambda: (fermer(), G.substances.trace(o)))])
        G.combat.madness(20, 'Emprunter une clé pour taper')
    else:
        ind['deja'].add('cle_non')
        relation(p, -1) if ind['arch'] in ('mamie', 'cadre', 'sportif') else None
        ouvrir(p, rng.choice(["Ma clé ? Pour ton nez ? Non mais t'es sérieux ?", "Non. Et je vais faire semblant d'avoir "
                              "rien entendu.", "Mes clés restent dans MA poche. Va voir ailleurs."]), [('Ok...', fermer)])


# ---------------------------------------------------------------------------
#  DRAGUE ET BISOUS
# ---------------------------------------------------------------------------
PHRASES = {
    'poetique': ["Tes yeux brillent plus que les néons du Velours.", "Je crois que la lune est jalouse ce soir.",
                 "Si tu étais une étoile, je ferais un vœu."],
    'cringe': ["T'es pas un ticket de métro ? Parce que j'ai envie de te composter.",
               "Ton père est voleur ? Parce qu'il a volé les étoiles pour te faire les yeux.",
               "T'es comme mon Wi-Fi : je capte rien mais je reste là."],
    'direct': ["Je te trouve vraiment mignon·ne. Voilà, c'est dit.", "Tu veux qu'on aille danser, juste toi et moi ?",
               "J'ai traversé toute la rue rien que pour te parler."],
    'bourre': ["T'ES BELLE COMME UN KEBAB À 4 H DU MAT'.", "Je t'aime. Enfin je crois. C'est quoi ton prénom déjà ?",
               "On se marie ? J'ai un Vody Black, c'est presque une bague."],
}


def _attire(ind):
    if 'attire' not in ind:
        r = rng.random()
        oppose = 'M' if ind.get('sexe', 'M') == 'F' else 'F'
        ind['attire'] = {oppose} if r < .7 else ({ind.get('sexe', 'M')} if r < .85 else {'M', 'F'})
    return ind['attire']


def menu_drague(p):
    ind = p.ind
    e = iv()
    styles = ['poetique', 'cringe', 'direct'] if e < 5 else ['bourre', 'cringe', 'bourre']
    ch = []
    for st in styles:
        ph = rng.choice(PHRASES[st])
        ch.append(('« %s »' % ph, lambda st=st, ph=ph: draguer(p, st, ph)))
    ch.append(('Laisse tomber', fermer))
    ouvrir(p, rng.choice(["Oui ?", "Hmm ?", "Tu voulais me dire un truc ?"]), ch)


def draguer(p, style, phrase):
    import gens
    ind = p.ind
    j = G.joueur
    j.dire(phrase, 3.0, '#ffb3e6', geste=('drague', 2.4))
    ind['deja'].add('drague')
    if 'M' not in _attire(ind):
        ind['deja'].add('drague_non')
        relation(p, 0)
        ouvrir(p, rng.choice(["C'est mignon, mais je suis pas branché·e mecs. Par contre on peut être potes.",
                              "Désolé·e, t'es pas du tout mon genre. Mais t'as du courage, je respecte."]),
               [('Ok, potes alors !', fermer)])
        G.combat.madness(20, 'Râteau (pas son genre)')
        return
    pc = .32 + .1 * ind['relation'] + G.competences.bonus_tchatche() + G.competences.NIC['aura'] * .002
    tr = ind['traits']
    pc += {'poetique': .18 if 'Romantique' in tr else 0, 'cringe': .2 if ('Fêtard' in tr or 'Bourré' in tr) else
           (-.2 if 'Snob' in tr else -.05), 'direct': .05, 'bourre': -.15 + (.25 if 'Bourré' in tr else 0)}[style]
    if 'Timide' in tr:
        pc -= .08
    pc -= .05 * G.competences.NIC.get('trous', 0)
    AP = G.apparence
    pc += AP.regard(ind) * .07 + (AP.flow() - 5) * .025 + min(0.0, AP.haleine()) * .06
    e = iv()
    pc -= max(0, e - 3) * .06
    if rng.random() < max(.05, min(.85, pc)):
        ind['crush'] = ind.get('crush', 0) + 1
        relation(p, 1)
        G.combat.madness(40, 'Drague réussie')
        if ind['crush'] >= 2:
            txt = rng.choice(["Toi, t'es vraiment... spécial. Dans le bon sens.", "Arrête, tu me fais rougir...",
                              "Ok. Tu me plais bien, toi."])
        else:
            txt = rng.choice(["Haha, t'es drôle. Continue.", "Pas mal, pas mal...", "Hmm. T'as du culot. J'aime bien."])
        ouvrir(p, txt, [('*sourire*', lambda: menu(p, rng.choice(["Alors ?", "Tu disais ?"])))], col='#ffb3e6')
    else:
        relation(p, -1)
        if rng.random() < .4:
            ind['deja'].add('drague_non')
        G.combat.madness(25, 'Râteau')
        ouvrir(p, rng.choice(["... Non.", "T'as sorti ça d'un calendrier de la Poste ?", "Ouais non, ça va pas le faire.",
                              "Je vais faire comme si j'avais rien entendu."]), [('*part dignement*', fermer)])


def embrasser(p):
    ind = p.ind
    j = G.joueur
    pc = .55 + .12 * (ind.get('crush', 0) - 2) + .05 * ind['relation']
    if rng.random() < min(.95, pc):
        fermer()
        G.son.jouer('bisou', (p.x, 1.6, p.z), .9)
        p.geste, p.gt, p.geste_dur = 'calin', 0.0, 2.0
        j.geste, j.gt, j.geste_dur = 'calin', 0.0, 2.0
        p.yaw = math.degrees(math.atan2(j.x - p.x, j.z - p.z))
        G.son_bulle(Vec3((p.x + j.x) / 2, 1.9, (p.z + j.z) / 2), 'SMACK !', '#ff8fd0')
        G.gens.coeurs((p.x + j.x) / 2, (p.z + j.z) / 2)
        relation(p, 2)
        ind['crush'] = 3
        G.combat.madness(150, 'Bisou')
        G.complete('pote') if hasattr(G, 'complete') else None
        for q in G.NPCS:
            if q is not p and q.actif and q.etat == 'ok' and getattr(q, 'ind', None) and \
                    math.hypot(q.x - j.x, q.z - j.z) < 7 and rng.random() < .5:
                q.dire(rng.choice(["OUUUUH !", "Ahhh l'amour...", "Prenez une chambre !", "Trop mignons !"]), 2.2)
                break
        p.dire(rng.choice(["*rougit*", "Wow.", "On se revoit tout à l'heure ?"]), 2.5, '#ffb3e6')
    else:
        ind['deja'].add('bisou_non')
        ind['crush'] = 1
        relation(p, -2)
        G.combat.madness(30, 'Bisou refusé')
        G.combat.degats(4) if hasattr(G.combat, 'degats') else None
        G.son_bulle(Vec3(j.x, 1.7, j.z), 'PAF !', '#ff6b6b')
        ouvrir(p, rng.choice(["Hop hop hop, on se calme. On se connaît à peine.",
                              "Euh NON. Pas comme ça, pas maintenant."]), [('Pardon...', fermer)])


def discuter(p):
    import gens
    ind = p.ind
    # d'abord une vraie conversation (scenarios.py), sinon la petite discussion habituelle
    if G.scenarios.discuter(p):
        return
    first = 'discute' not in ind['deja']
    ind['deja'].add('discute')
    txt = gens.ligne(ind)
    if first and ind['relation'] > -2:
        relation(p, 1)
    # infos que certains lachent
    a = ind['arch']
    r = rng.random()
    if ind['mytho'] and r < .5:
        txt = rng.choice(["Psst... la table VIP ce soir ? Au nom de Jean-Michel Jarre. Je te jure.",
                          "Le videur, c'est mon cousin. Dis-lui que tu viens de ma part, ça marche à tous les coups."])
        if 'Jarre' in txt:
            info('faux_vip')
    elif a == 'teufeur' and r < .8:
        txt = "Ce soir c'est DJ Krokmou aux platines ! Si tu le connais, t'entres comme une star."
        info('dj')
    elif a == 'mamie' and r < .7:
        txt = "Le videur ? C'est le petit Momo ! Je le connais depuis tout petit. Il ne parle que de son chat, Pistache."
        info('videur_nom')
        info('videur_chat')
    elif a in ('etudiant', 'punk') and r < .5:
        txt = "Le videur, il s'appelle Momo. Il laisse passer personne... sauf si tu lui ramènes un café, apparemment."
        info('videur_nom')
        info('videur_cafe')
    elif a == 'cadre' and ind.get('vip'):
        txt = "Moi ? J'ai une table VIP ce soir. Mais je fais attendre, c'est une stratégie."
    ch = []
    if a == 'cadre' and ind.get('vip') and 'nom_vip' not in ETAT['infos']:
        ch.append(('« Wow, t\'as l\'air important, toi. »', lambda: flatter_vip(p)))
    ch.append(('Continuer', lambda: menu(p, gens.ligne(ind))))
    ch.append(('Partir', fermer))
    ouvrir(p, txt, ch)


def flatter_vip(p):
    relation(p, 1)
    info('nom_vip')
    ouvrir(p, "Important ? Je suis INDISPENSABLE. D'ailleurs ma table est réservée au nom de Kévin-Alexandre. "
              "Avec un trait d'union. C'est plus classe.",
           [('« Impressionnant. »', fermer)])


def menu_sujets(p, opts):
    c = G.competences.NIC['conc']
    intuition = c > .25 and rng.random() < .25 + c * .6
    ch = []
    for s in opts:
        lab = 'Parler de ' + s
        if intuition and s in p.ind['sujets']:
            lab += '   (intuition : ça a l\'air de l\'intéresser)'
        ch.append((lab, lambda s=s: detourner(p, s)))
    ch.append(('Laisse tomber', lambda: menu(p, '...')))
    ouvrir(p, "(De quoi tu lui parles pour détourner son attention ?)", ch)


def detourner(p, sujet):
    import gens
    ind = p.ind
    geste(G.joueur, 'pointe' if rng.random() < .5 else 'raconte', 1.6)
    A = gens.ARCH[ind['arch']]
    if sujet in ind['sujets']:
        ind['detourne'] = 1.0
        relation(p, 1)
        txt = A['sujet_ok']
        p.fige = 0.0
    else:
        ind['detourne'] = .55 if gens.a_trait(ind, 'Bavard') else .3
        txt = rng.choice(["Hein ? Euh... ouais, si tu veux.", "Pourquoi tu me parles de ça ?", "Bof. Bon. Et alors ?"])
        if gens.a_trait(ind, 'Râleur'):
            txt = "Mais on s'en fiche de ça ! Sérieux..."
            relation(p, -1)
    menu(p, txt)


def chance_vol(p):
    ind = p.ind
    pc = .78 - ind['vig'] * .6 + ind['detourne'] * .42 - temoins(p) * .05 - iv() * .03 + G.competences.bonus_tchatche()
    if 'gentil' in ind['deja']:
        pc += .05
    pc += G.club.bonus_vol()                       # coupure de courant, baston, fumée : personne ne regarde
    return max(.05, min(.97, pc))


def voler(p):
    import magasin
    import boissons as BO
    import gens
    ind = p.ind
    pc = chance_vol(p)
    ind['detourne'] = 0.0
    geste(G.joueur, 'pique', .95)                 # V29 : la main file, puis se cache dans le dos
    if rng.random() < pc:
        if ind['briquet']:
            ind['briquet'] = False
            o = magasin.Objet(BO.PAR_KEY['briquet'], (p.x, 1, p.z), paye=True)
            magasin.ajouter(o)
            G.combat.madness(70, 'Piquer un briquet')
            fermer()
            p.dire(rng.choice(["... et donc voilà. Hein ? T'es où ?", "Bref. Attends, il est où mon briquet ?"]), 3)
        else:
            e, prod = p.tient
            p.rig.tenir(None)
            e.enabled = False
            p.tient = None
            o = magasin.Objet(prod, (p.x, 1, p.z), paye=True)
            o.cl = prod.cl * rng.uniform(.3, .8)
            magasin.ajouter(o)
            G.combat.madness(80, 'Piquer la boisson de quelqu\'un')
            fermer()
            p.dire("Hé... elle est passée où ma " + prod.nom.split(' ')[0] + " ?", 3)
        rep(-.3)
        return
    relation(p, -3)
    rep(-1)
    fermer()
    G.combat.madness(20, 'Vol raté')
    G.club.vol_rate_en_boite()
    if ind['agr'] > .5:
        p.dire(rng.choice(["TU ME PRENDS POUR UN CON ?!", "Ah ouais ?! Viens là !"]), 2.5, '#ff6b6b')
        G.combat.bagarre(p)
    else:
        p.dire(rng.choice(["HÉ ! Voleur !", "Mais ça va pas ?! Je t'ai vu !", "Rends ça ! Au voleur !"]), 3, '#ff9a9a',
               geste=('insulte', 1.6))
        G.combat.alerte_voisins(p, 'vol')


def feu(p):
    import magasin
    import boissons as BO
    import gens
    ind = p.ind
    A = gens.ARCH[ind['arch']]
    t = magasin.tenu()
    if not ind['briquet'] or ind['relation'] <= -2:
        ouvrir(p, A['feu_non'] if ind['relation'] > -2 else "Du feu ? Pour toi ? Jamais.",
               [('Tant pis', lambda: menu(p, '...'))])
        return
    if ind['gen'] > .78 and ind['arch'] in ('teufeur', 'punk', 'touriste') and ind['relation'] >= 0:
        ind['briquet'] = False
        o = magasin.Objet(BO.PAR_KEY['briquet'], (p.x, 1, p.z), paye=True)
        magasin.ajouter(o)
        magasin.selectionner(magasin.INV.index(t)) if t in magasin.INV else None
        relation(p, 1)
        geste(p, 'tend', 1.1)
        ouvrir(p, A['feu_oui'] + " Garde-le, je t'en fais cadeau.", [('« Merci, t\'es un vrai ! »', fermer)])
        return
    if ind['gen'] + G.competences.bonus_tchatche() > .35 or ind['relation'] >= 1:
        G.soiree.allumer(t)
        relation(p, 1)
        geste(p, 'briquet', 1.4)                  # V29 : il tend la flamme (avant : il faisait semblant de fumer)
        ouvrir(p, A['feu_oui'], [('« Merci ! »', fermer),
                                  ('Lui demander de te prêter le briquet', lambda: preter(p))])
        return
    ouvrir(p, gens.ligne(ind, 'feu_non') if rng.random() < .5 else "Non. Achète-toi un briquet au Pakpak.",
           [('Tant pis', lambda: menu(p, '...'))])


def preter(p):
    import magasin
    import boissons as BO
    ind = p.ind
    if ind['gen'] < .55 and ind['relation'] < 2:
        ouvrir(p, "Te le prêter ? Et puis quoi encore. Je te connais pas.", [('Ok...', fermer)])
        return
    ind['briquet'] = False
    o = magasin.Objet(BO.PAR_KEY['briquet'], (p.x, 1, p.z), paye=True)
    o.pret = p
    p.pret_briquet = True
    magasin.ajouter(o)
    geste(p, 'tend', 1.1)
    ouvrir(p, "Ok, mais tu me le rends, hein. Je te surveille.", [('« Promis ! »', fermer)])


def rendre_briquet(p):
    import magasin
    for o in list(magasin.INV):
        if getattr(o, 'pret', None) is p:
            magasin.retirer(o)
            o.detruire()
            break
    p.pret_briquet = False
    p.ind['briquet'] = True
    geste(G.joueur, 'tend', 1.0)
    geste(p, 'attrape', .8)
    relation(p, 2)
    p.ind['deja'].add('gentil')
    ouvrir(p, "Ah, t'es honnête toi. C'est rare ce soir.", [('De rien', fermer)])


def _a_clope_a_offrir():
    """(V15 : jamais la clope du bonheur, ni la dernière du paquet si c'est elle)"""
    import magasin
    return any(o.p is not None and (o.p.special == 'paquet' and o.cl >= (2 if getattr(o, 'bonheur', False) else 1)
                                    or (o.p.key == 'cigarette' and not getattr(o, 'bonheur', False)))
               for o in magasin.INV)


def gratter(p):
    import magasin
    import boissons as BO
    import gens
    ind = p.ind
    ind['deja'].add('gratte')
    b = G.competences.bonus_tchatche()
    ok = ind['relation'] >= 1 or ind['gen'] + b > .5 or (ind['arch'] in ('teufeur', 'punk') and ind['gen'] + b > .3)
    if gens.a_trait(ind, 'Radin') and ind['relation'] < 2:
        ok = False
    if not ok:
        relation(p, -1)
        ouvrir(p, rng.choice(["Une clope ? Achète-toi un paquet.", "Ça coûte 13 balles le paquet, mec. Non.",
                              "Je fume pas pour les autres, moi."]), [('Radin...', fermer)])
        return
    if len(magasin.INV) >= 6:
        ouvrir(p, "Ok... mais t'as même plus de place dans les mains, toi.", [('Ah oui', fermer)])
        return
    marque = BO.PAR_KEY.get(BO.MARQUE_ARCH.get(ind['arch'], 'wynfeld'))
    c = magasin.Objet(BO.PAR_KEY['cigarette'], (p.x, 1, p.z), paye=True)
    c.bouffees = 7
    c.prestige = getattr(marque, 'aura', .5)
    c.marque = marque.nom if marque else 'Cigarette'
    magasin.ajouter(c)
    geste(p, 'tend', 1.0)                          # V29 : il nous tend la clope
    G.combat.madness(10, 'Gratter une clope')
    txt = rng.choice(["Tiens. Une %s, rien que ça." % marque.nom, "Allez, tiens. Mais c'est la dernière.",
                      "Vas-y, sers-toi. C'est des %s." % marque.nom])
    ch = [('« Merci ! »', fermer)]
    if not magasin.a_briquet() and ind['briquet']:
        ch.insert(0, ('« Et... t\'aurais du feu ? »', lambda: feu(p)))
    ouvrir(p, txt, ch)


def offrir_clope(p):
    import magasin
    p.ind['deja'].add('clope_offerte')
    for o in list(magasin.INV):
        if o.p is not None and o.p.key == 'cigarette' and not getattr(o, 'bonheur', False):
            magasin.retirer(o)
            o.detruire()
            break
        if o.p is not None and o.p.special == 'paquet' and o.cl >= (2 if getattr(o, 'bonheur', False) else 1):
            o.cl -= 1
            if o.cl < 1:
                magasin.retirer(o)
                o.detruire()
            break
    relation(p, 2)
    rep(.6)
    p.ind['fume'] = True
    p.ind['deja'].add('gentil')
    G.combat.madness(10, 'Offrir une clope')
    fermer()
    geste(G.joueur, 'tend', 1.0)                   # V29 : on lui tend la clope, il l'attrape
    geste(p, 'attrape', .8)
    p.dire(rng.choice(["Oh, merci ! T'es un vrai.", "Trop gentil, je te revaudrai ça.", "Ah, enfin quelqu'un de partageur !"]),
           2.8, '#7dffb0')


def offrir(p):
    import magasin
    import gens
    ind = p.ind
    t = magasin.tenu()
    if ind['arch'] == 'sportif' and t.p.degre > 20:
        ouvrir(p, "Du " + t.p.nom + " ? Mon coach va me tuer... Bon allez, juste pour toi.", [('Santé !', lambda: _donner(p, t))])
        return
    if gens.a_trait(ind, 'Snob') and t.p.prix < 3:
        relation(p, -1)
        ouvrir(p, "Une " + t.p.nom + " ?! Je bois pas ça, moi. Je suis pas un étudiant.", [('Vexant...', fermer)])
        return
    _donner(p, t)


def _donner(p, t):
    import magasin
    import gens
    geste(G.joueur, 'tend', 1.0)
    geste(p, 'attrape', .8)
    magasin.retirer(t)
    if p.tient:
        p.tient[0].enabled = False
        p.rig.tenir(None)
    gens._donner_boisson(p, t.p)
    t.detruire()
    relation(p, 3)
    rep(1)
    p.ind['deja'].add('gentil')
    G.combat.madness(15, 'Offrir à boire')
    fermer()
    p.dire(rng.choice(["Trop sympa ! Santé !", "T'es un ange !", "Toi, t'es mon pote maintenant !"]), 3, '#7dffb0')


def gouter(p):
    import gens
    ind = p.ind
    ind['deja'].add('gorgee')
    if ind['gen'] + G.competences.bonus_tchatche() > .55 or ind['relation'] >= 2:
        prod = p.tient[1]
        g = prod.grammes(min(prod.gorgee_cl(), 8))
        G.soiree.IV.ingerer(g, False, prod.degre)
        G.soiree.vessie_plus(min(prod.gorgee_cl(), 8))
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'boire', 0.0, 1.0
        ouvrir(p, "Vas-y, une gorgée. Une seule, hein !", [('*glou*  Merci !', fermer)])
    else:
        relation(p, -1)
        ouvrir(p, "Non mais t'es sérieux ? Achète-toi la tienne." if not gens.a_trait(ind, 'Radin') else
               "Ça m'a coûté " + ('%.2f' % p.tient[1].prix).replace('.', ',') + " €, ça. Non.", [('Radin...', fermer)])


def demander_rouler(p):
    ind = p.ind
    ind['deja'].add('roulage')
    txt, vrai = G.roulage.conseil(p)
    if vrai:
        relation(p, 1)
    ouvrir(p, txt, [('Merci du conseil.', fermer), ("C'est bon, je le savais.", fermer)])


def philosopher(p):
    import gens
    ind = p.ind
    q = rng.choice(PHILO)
    G.combat.madness(10, 'Philosophie de comptoir')
    if ind['arch'] in ('gothique', 'hipster') or gens.a_trait(ind, 'Bourré'):
        relation(p, 1)
        rep_ = rng.choice(["... C'est profond. Trop profond. J'ai le vertige.", "Mec. MEC. T'as tout compris à la vie."])
    elif ind['arch'] == 'cadre':
        rep_ = "Le sens de la vie, c'est le retour sur investissement. Next question."
    else:
        rep_ = rng.choice(["Euh... t'as bu combien, toi ?", "Ok. D'accord. Je vais aller par là."])
    # V29 : c'est notre perso qui dit la phrase (sa voix), puis l'autre répond (avant : tout dans la bouche du PNJ)
    G.joueur.dire(q, 3.0, geste=('reflechit', 3.0))
    ouvrir(p, rep_, [('Hocher la tête gravement', fermer)])


def calin(p):
    import gens
    ind = p.ind
    ok = (gens.a_trait(ind, 'Généreux') or gens.a_trait(ind, 'Fêtard') or gens.a_trait(ind, 'Romantique')
          or ind['arch'] in ('teufeur', 'touriste', 'mamie') or ind['relation'] >= 2
          or (G.taz.calin_auto() and rng.random() < (.6 + .3 * G.competences.rang('love'))))   # V15 : sous taz
    no = gens.a_trait(ind, 'Parano') or gens.a_trait(ind, 'Snob') or ind['relation'] <= -2
    fermer()
    j = G.joueur
    if ok and not no:
        j.geste, j.gt, j.geste_dur = 'calin', 0.0, 2.2
        p.geste, p.gt, p.geste_dur = 'calin', 0.0, 2.2
        relation(p, 2)
        G.combat.madness(40, 'Câlin à un inconnu')
        p.dire(rng.choice(["Ooooh... toi aussi je t'aime !", "Câlin collectif !", "Comme mon Roger..."]
                          if ind['arch'] == 'mamie' else ["Ooooh, viens là toi !", "Câlin collectif !", "T'es trop chou !"]),
               2.8, '#ff9ab8')
        j.dire('Câliiin !', 1.5, '#ff9ab8')
    else:
        relation(p, -1)
        G.combat.madness(20, 'Câlin refusé')
        p.dire(rng.choice(["Ne me touche pas !", "Wow wow wow, distance !", "Euh... non."]), 2.5, '#ff9a9a')
        if no and ind['agr'] > .4:
            a = math.radians(p.yaw)
            j.ko(1.0, (math.sin(a) * 5, 2.5, math.cos(a) * 5))


def poeme(p):
    import gens
    ind = p.ind
    v = rng.choice(POEMES)
    G.combat.madness(30, 'Poésie du caniveau')
    if ind['arch'] in ('gothique', 'hipster', 'mamie') or gens.a_trait(ind, 'Romantique'):
        relation(p, 2)
        r = "*larme* ... C'est la plus belle chose que j'aie jamais entendue."
    else:
        r = rng.choice(["... Ok. Je vais faire semblant d'avoir rien entendu.", "T'as besoin d'eau. Beaucoup d'eau."])
    G.joueur.dire(v.replace('\n', ' '), 5.0, '#c9b6ff', geste=('declame', 4.5))
    ouvrir(p, r, [('S\'incliner', fermer)])


def raconter(p):
    import gens
    ind = p.ind
    G.combat.madness(15, 'Raconter sa vie')
    if gens.a_trait(ind, 'Bavard') or gens.a_trait(ind, 'Romantique'):
        relation(p, 1)
        r = "Mais nooon ! Et après ? Raconte !"
    else:
        relation(p, -1)
        r = rng.choice(["Mmh mmh. Fascinant. Bon, je dois y aller.", "*regarde son téléphone*"])
    G.joueur.dire(rng.choice(VIE), 4.0, geste=('raconte', 4.0))
    ouvrir(p, r, [('Continuer quand même', fermer)])


def insulter(p):
    import gens
    ind = p.ind
    A = gens.ARCH[ind['arch']]
    if G.taz.calin_auto():                         # V15 : sous taz, impossible d'être méchant
        relation(p, 1)
        ouvrir(p, "(Tu ouvres la bouche pour l'insulter... et il sort : « T'as des yeux magnifiques, tu sais ? »)",
               [('*câlin*', lambda: calin(p)), ('Partir', fermer)])
        return
    relation(p, -3)
    rep(-1)
    G.combat.madness(25, 'Insulter un inconnu')
    fermer()
    # V29 : on l'insulte vraiment (doigt pointé), puis il répond
    G.joueur.dire(rng.choice(INSULTES), 2.6, '#ffb08a', geste=('insulte', 1.8))
    p.dire(A['insulte'], 3, '#ff9a9a', geste=('insulte', 1.6))
    if ind['agr'] > .55 or (gens.a_trait(ind, 'Susceptible') and rng.random() < .7):
        G.combat.bagarre(p)
    elif getattr(p, 'groupe', None) is not None:
        G.gens.GROUPES[p.groupe]['hostile'] = True


# ---------------------------------------------------------------------------
#  LE VIDEUR (Momo)
# ---------------------------------------------------------------------------
def parler_videur():
    b = G.bouncer
    V = ETAT['videur']
    JS = G.JS
    if JS['allowed']:
        ouvrir(b, rng.choice(["Vas-y, entre. Amuse-toi bien.", "T'es encore là ? Allez, rentre."]),
               [('Merci', fermer)], titre='Momo  ·  Videur')
        return
    if V.get('banni_nuit') and G.nuit.minutes() < 24 * 60 + 30:      # V20 : il se souvient de la dernière fois
        ouvrir(b, "Toi... Je me souviens de toi. T'as fait le malin la dernière fois. Pas avant minuit et demi.",
               [('« Mais j\'ai changé ! »', lambda: dire_et_fermer(b, "Moi aussi. J'ai changé d'avis : non.")),
                ('Partir', fermer)], titre='Momo  ·  Videur', col='#ff6b6b')
        return
    if V['banni'] > 0:
        ch = [('« Pardon... »', lambda: dire_et_fermer(b, "Pardon rien du tout. Dégage."))]
        if 'videur_chat' in ETAT['infos'] and 'chat' not in V['vus']:
            ch.append(('« Comment va Pistache ? »', chat_pistache))
        ch.append(('Partir', fermer))
        ouvrir(b, "Toi, t'es blacklisté pour ce soir. Fais demi-tour.", ch, titre='Momo  ·  Videur')
        return
    premier = G.boite.est_premier()
    if premier:
        txt = rng.choice(["Suivant. Bonsoir. Tu viens pour quoi ?", "Ouais ? C'est à toi. Je t'écoute."])
        if V.get('cafe_souvenir') and not V.get('cafe_dit'):
            V['cafe_dit'] = True
            txt = "Ah ! Le gars au café de la dernière fois ! T'es un bon, toi. " + txt
    else:
        txt = rng.choice(["Hop, hop. La file, c'est derrière.", "Tu fais la queue comme tout le monde.",
                          "T'es pas en tête de file, toi. Tu veux quoi ?"])
    ch = []
    if premier:
        ch.append(('« Bonsoir, une personne. »', entree_normale))
    import magasin
    t = magasin.tenu()
    if t and t.p and t.p.key == 'cafe':
        ch.append(('Lui tendre le café', G.talk_bouncer))
    if 'videur_nom' in ETAT['infos'] and 'nom' not in V['vus']:
        ch.append(('« Salut Momo ! »', salut_momo))
    if 'videur_chat' in ETAT['infos'] and 'chat' not in V['vus']:
        ch.append(('« Comment va Pistache ? »', chat_pistache))
    if 'vip' not in V['vus']:
        ch.append(('« J\'ai réservé une table VIP. »', vip_debut))
    if magasin.ETAT['argent'] >= 20 and 'billet' not in V['vus']:
        ch.append(('Glisser discrètement 20 €', billet))
    if iv() >= 4 and 'star' not in V['vus']:
        ch.append(('« Tu sais pas qui je suis ?! »', star))
    ch.append(('« Rien, je regardais. »', fermer))
    ouvrir(b, txt, ch, titre='Momo  ·  Videur')


def entree_normale():
    b = G.bouncer
    V = ETAT['videur']
    e = iv()
    if e >= 6:
        V['humeur'] -= 1
        ouvrir(b, "Toi, t'es beaucoup trop bourré. Même pas en rêve. Recule.", [('*hic*', fermer)], titre='Momo  ·  Videur')
        G.boite.renvoyer_fin()
        return
    AP = G.apparence
    pc = .45 + V['humeur'] * .12 + ETAT['rep'] * .03 - e * .07 + G.competences.bonus_tchatche()
    pc += (AP.style() - 4) * .05 + min(0.0, AP.odeur()) * .08 - AP.nuage() * .08 + (AP.flow() - 5) * .02
    if AP.odeur() <= -3 and rng.random() < .6:
        V['humeur'] -= 1
        ouvrir(b, "Tu sens la poubelle mouillée, mon gars. Ici c'est une boîte, pas une déchetterie.",
               [('« C\'est mon parfum naturel... »', fermer)], titre='Momo  ·  Videur')
        G.boite.renvoyer_fin()
        return
    if AP.style() < 2 and rng.random() < .5:
        V['humeur'] -= 1
        ouvrir(b, rng.choice(["En jogging ? Ici ? Retourne te changer, Usain Bolt.",
                              "Les claquettes-chaussettes, c'est un non définitif.",
                              "On a un dress code. Et toi t'as un dress... rien."]),
               [('« C\'est du streetwear... »', fermer)], titre='Momo  ·  Videur')
        G.boite.renvoyer_fin()
        return
    if rng.random() < pc:
        accepte("Ok. Pas de bêtises. Entre.")
    else:
        V['humeur'] -= 1
        ouvrir(b, rng.choice(["Pas ce soir. C'est complet. Pour toi.", "Hmm... non. Tes chaussures.",
                              "Ce soir c'est soirée privée. Pour les gens que j'aime bien."]),
               [('« Mais... »', fermer)], titre='Momo  ·  Videur')
        G.boite.renvoyer_fin()


def accepte(texte, carte_vue=False):
    b = G.bouncer
    if not carte_vue and not G.papiers.ETAT['controle_ok']:
        # avant d'entrer : la carte d'identité (pas de carte = pas d'entrée ; une fausse peut passer... ou pas)
        G.papiers.controle(lambda: accepte(texte, True), lambda: (fermer(), G.boite.renvoyer_fin()))
        return
    refus = G.substances.fouille()
    if refus:
        ETAT['videur']['humeur'] -= 1
        ouvrir(b, refus, [('« Mais... c\'est à un pote ! »', fermer)], titre='Momo  ·  Videur', col='#ff6b6b')
        G.boite.renvoyer_fin()
        return
    G.JS['allowed'] = True
    G.club_door[4] = False
    G.maj_boites()
    b.home = (-10.4, 29.8, 180)
    b.retour = True
    G.UI.notif('Le videur te laisse passer !', color.hex('#ffb3a0'))
    G.boite.sortir_file()
    ouvrir(b, texte, [('Entrer dans la boîte', fermer)], titre='Momo  ·  Videur', col='#7dffb0')


def salut_momo():
    V = ETAT['videur']
    V['vus'].add('nom')
    V['humeur'] += 1
    ouvrir(G.bouncer, "... Tu me connais, toi ? On s'est déjà vus ? ... Bon. Salut.",
           [('Continuer', parler_videur)], titre='Momo  ·  Videur')


def chat_pistache():
    V = ETAT['videur']
    V['vus'].add('chat')
    V['humeur'] += 3
    V['banni'] = 0.0
    if iv() >= 7:
        ouvrir(G.bouncer, "Pistache ?! Tu connais Pistache ? ... Mais t'es trop bourré, mon grand. Reviens plus tard.",
               [('*hic*', fermer)], titre='Momo  ·  Videur')
        return
    G.combat.madness(60, 'Amadouer le videur')
    accepte("PISTACHE ?! Elle va trop bien, elle a mangé une plante hier ! Toi, t'es quelqu'un de bien. Allez, entre !")


def billet():
    import magasin
    V = ETAT['videur']
    V['vus'].add('billet')
    if rng.random() < .55 + V['humeur'] * .1 + G.competences.bonus_tchatche():
        magasin.payer_argent(20)
        G.combat.madness(50, 'Corrompre le videur')
        accepte("*empoche le billet* ... J'ai rien vu. Pas même ta carte. Entre vite.", carte_vue=True)
    else:
        V['humeur'] -= 1
        ouvrir(G.bouncer, "Tu me prends pour qui ? Range ça.", [('Oups', fermer)], titre='Momo  ·  Videur')


def star():
    V = ETAT['videur']
    V['vus'].add('star')
    if rng.random() < .15 + G.competences.bonus_tchatche() * .5:
        G.combat.madness(120, 'Bluff de star')
        accepte("... Attends. T'es le mec de la télé ?! Euh... entrez, monsieur. Désolé.")
    else:
        V['humeur'] -= 2
        V['remarques'] += 1
        ouvrir(G.bouncer, "Si. Un mec bourré qui va reculer. Tout de suite.", [('*recule*', fermer)], titre='Momo  ·  Videur')


def vip_debut():
    V = ETAT['videur']
    V['vus'].add('vip')
    V['cred'] = 0
    V['preuves'] = set()
    ouvrir(G.bouncer, "Une table VIP ? Toi ? ... Ah ouais ? Prouve-le.", vip_choix(), titre='Momo  ·  Videur', col='#ffd166')


def vip_choix():
    import magasin
    V = ETAT['videur']
    P = V['preuves']
    ch = []
    if 'nom' not in P:
        if 'nom_vip' in ETAT['infos']:
            ch.append(('« C\'est au nom de Kévin-Alexandre. »', lambda: vip_preuve('nom', 2, "Kévin-Alexandre... Ouais, y'a bien "
                                                                              "une table à ce nom-là. Hmm.", vrai=True)))
        if 'faux_vip' in ETAT['infos']:
            ch.append(('« C\'est au nom de Jean-Michel Jarre. »', lambda: vip_preuve('nom', -2, "Jean-Michel Jarre ? "
                                                                                     "Sérieux ? Il est passé hier, "
                                                                                     "Jean-Michel Jarre.")))
        ch.append(('« C\'est au nom de... euh... moi. »', lambda: vip_preuve('nom', -1, "« Moi ». Bien sûr. Y'a pas de "
                                                                             "table au nom de « moi ».")))
    t = magasin.tenu()
    if 'bouteille' not in P and t and t.p and t.p.key in ('champagne', 'greygoose', 'bourbon', 'bombay', 'mousseux'):
        ch.append(('Brandir ta bouteille de ' + t.p.nom, lambda: vip_preuve('bouteille', 1, "Hmm. C'est vrai que ça fait VIP, "
                                                                                           "une bouteille comme ça.")))
    if 'argent' not in P and magasin.ETAT['argent'] >= 40:
        ch.append(('Montrer tes billets', lambda: vip_preuve('argent', 1, "Ok, t'as de quoi payer la bouteille au moins.")))
    if 'dj' not in P and 'dj' in ETAT['infos']:
        ch.append(('« Je suis un pote de DJ Krokmou. »', lambda: vip_preuve('dj', 1, "Krokmou ? Ah ouais, c'est mon cousin. "
                                                                              "Enfin, tout le monde dit ça.")))
    if 'serveur' not in P:
        ch.append(('« Appelle le serveur, il me connaît. »', vip_serveur))
    ch.append(('« Laisse tomber. »', fermer))
    return ch


def vip_preuve(k, pts, texte, vrai=False):
    V = ETAT['videur']
    V['preuves'].add(k)
    V['cred'] += pts
    if vrai:
        V['vip_vrai'] = True
    vip_suite(texte)


def vip_suite(texte):
    V = ETAT['videur']
    if V['cred'] >= 2:
        G.JS['vip'] = True
        G.combat.madness(400, 'Arnaque à la table VIP')
        G.boite.debut_vip(V['vip_vrai'])
        accepte(texte + "\n\nBon... Ok. Le serveur va t'installer. Table VIP, au fond à gauche.")
        return
    if V['cred'] <= -2:
        V['humeur'] -= 2
        V['banni'] = 90.0
        G.combat.madness(60, 'Bluff VIP grillé')
        ouvrir(G.bouncer, texte + "\n\nTu te fous de moi. Dégage, t'es blacklisté.", [('Fuir avec dignité', fermer)],
               titre='Momo  ·  Videur', col='#ff6b6b')
        G.boite.renvoyer_fin()
        return
    ouvrir(G.bouncer, texte + ("\n\nC'est pas assez. Autre chose ?" if V['cred'] < 2 else ''), vip_choix(),
           titre='Momo  ·  Videur', col='#ffd166')


def vip_serveur():
    V = ETAT['videur']
    V['preuves'].add('serveur')
    if 'nom_vip' in ETAT['infos']:
        V['cred'] += 2
        V['vip_vrai'] = True
        vip_suite("*Le serveur sort*  « La réservation est à quel nom ? »  — « Kévin-Alexandre. »  "
                  "« ... Ah oui, très bien monsieur, on vous attendait. »")
    else:
        V['cred'] -= 1
        vip_suite("*Le serveur sort*  « La réservation est à quel nom ? »  — « Euh... »  « Je ne connais pas ce "
                  "monsieur. » *il repart*")


# ---------------------------------------------------------------------------
#  LE GERANT DU PAKPAK
# ---------------------------------------------------------------------------
def parler_gerant():
    import magasin
    g = G.gerant
    GS = magasin.GS
    if GS.get('banni', 0) > 0:
        ouvrir(g, "Toi ! DEHORS ! Je t'ai dit de plus revenir !", [('Fuir', fermer)], titre='Rachid  ·  Gérant du Pakpak',
               col='#ff6b6b')
        return
    ch = [('Acheter un spiritueux (derrière le comptoir)', lambda: (fermer(), magasin.ouvrir_spiritueux())),
          ('« Vous auriez des clopes ? »', tabac_gerant)]
    if magasin.du() > 0:
        ch.append(('Payer ce que tu as pris (%s)' % ('%.2f €' % magasin.du()).replace('.', ','), lambda: (fermer(), magasin.payer())))
    if 'gerant_foot' in ETAT['infos'] and 'foot' not in GS.setdefault('vus', set()):
        ch.append(('« Alors, l\'OM ce week-end ? »', foot_gerant))
    if GS.get('avert', 0) > 0:
        ch.append(('« Désolé pour tout à l\'heure... »', excuses_gerant))
    ch.append(('« Vous auriez pas un briquet ? »', lambda: ouvrir(g, "Briquet Bik, 1 € 50, rayon snacks. Je fais pas crédit.",
                                                                    [('Ok', fermer)], titre='Rachid  ·  Gérant du Pakpak')))
    ch.append(('Partir', fermer))
    txt = rng.choice(["Bonsoir ! Fais pas de bêtises, hein.", "Ouvert 24h sur 24, 7 jours sur 7. Moi aussi, d'ailleurs.",
                      "Les spiritueux c'est derrière moi, tu demandes."])
    if ETAT['gerant_humeur'] >= 2:
        txt = "Ah, mon client préféré ! Pour toi, -10 % sur tout."
    elif ETAT['gerant_humeur'] <= -2:
        txt = "Toi... je te surveille."
    ouvrir(g, txt, ch, titre='Rachid  ·  Gérant du Pakpak')


def tabac_gerant():
    import magasin
    ouvrir(G.gerant, "*regarde à gauche, à droite* ... C'est pas un tabac ici, hein. Mais pour toi, sous le comptoir.",
           [('Voir ce qu\'il a', lambda: (fermer(), magasin.ouvrir_tabac())), ('Non merci', fermer)],
           titre='Rachid  ·  Gérant du Pakpak')


def foot_gerant():
    import magasin
    magasin.GS['vus'].add('foot')
    ETAT['gerant_humeur'] += 2
    ouvrir(G.gerant, "L'OM ?! Ah mon frère, tu connais ! On a gagné 3-0, quel match ! Pour toi, -10 % sur tout ce soir.",
           [('« Allez l\'OM ! »', fermer)], titre='Rachid  ·  Gérant du Pakpak', col='#7dffb0')


def excuses_gerant():
    import magasin
    GS = magasin.GS
    GS['avert'] = max(0, GS['avert'] - 1)
    ETAT['gerant_humeur'] += 1
    ouvrir(G.gerant, "Mouais. Ça va pour cette fois. Mais tu bois DEHORS.", [('Promis', fermer)],
           titre='Rachid  ·  Gérant du Pakpak')


# ---------------------------------------------------------------------------
#  LE VIEUX DU BANC, LE SERVEUR, LE DJ
# ---------------------------------------------------------------------------
def parler_vieux():
    o = G.old
    ch = [('« Vous connaissez le videur ? »', lambda: (info('videur_nom'), info('videur_chat'),
                                                       ouvrir(o, "Le petit Momo ? Bien sûr ! Un dur, mais un cœur d'or. "
                                                                 "Parle-lui de son chat, Pistache, il fond comme du beurre.",
                                                              [('Merci, papi !', fermer)], titre='Papi Lucien'))),
          ('« Et le gérant du Pakpak ? »', lambda: (info('gerant_foot'),
                                                    ouvrir(o, "Rachid ? Un fou de l'OM. Parle-lui foot, il te fait des "
                                                              "prix.", [('Bien noté', fermer)], titre='Papi Lucien'))),
          ('« C\'était comment, avant ? »', lambda: ouvrir(o, "Avant ? La boîte, c'était une boulangerie. Et le Pakpak, "
                                                              "une boulangerie aussi. Tout était des boulangeries.",
                                                           [('Fascinant', fermer)], titre='Papi Lucien')),
          ('Partir', fermer)]
    ouvrir(o, rng.choice(["Assieds-toi, petit. Tu veux un conseil ?", "Fais attention aux voitures, petit."]), ch,
           titre='Papi Lucien  ·  Habitué du banc')


def parler_serveur():
    b = G.barman
    if G.JS.get('vip'):
        ch = [('« La bouteille est offerte, c\'est ça ? »', lambda: ouvrir(b, "Offerte par la maison, monsieur. "
                                                                              "Elle vous attend sur votre table.",
                                                                           [('Parfait', fermer)], titre='Serveur'))]
        ch.append(('Partir', fermer))
        ouvrir(b, "Monsieur est bien installé ? Votre table est au fond, sur les banquettes.", ch, titre='Serveur VIP')
        return
    ouvrir(b, rng.choice(["Qu'est-ce que je te sers ? Ah, t'as pas de bracelet. Désolé.", "Le DJ, c'est mon cousin."]),
           [('Ok', fermer)], titre='Barman')
