# -*- coding: utf-8 -*-
"""
CANNABIS : fumer un joint (ça prend du temps), et ce que ça fait.

Fumer :
- un joint allumé se consume tout seul, même entre deux taffes : mieux il est roulé, plus il dure
  (un joint parfait se consume ~2,5 fois moins vite qu'un raté) ; chaque taffe le fait brûler plus vite ;
- une taffe, c'est une vraie inspiration (presque 2 secondes) puis on recrache la fumée ;
- mal roulé : des braises tombent -> trous de boulette sur tes habits ;
- tu peux faire tirer les gens (« Tu veux tirer ? ») : ils te disent ce qu'ils en pensent.

Les effets (d'après les effets décrits par Drogues Info Service et Santé Canada, adaptés au temps du jeu :
une montée en ~25 s, un plateau, puis une longue descente de plusieurs minutes, plus longue si on a beaucoup fumé) :
- la BEUH détend : le corps oscille moins quand on est bourré, on rigole pour rien, les couleurs sont plus
  belles et plus chaudes, on parle plus facilement aux gens, et ça donne la dalle ;
- le SHIT tape plus au crâne : un peu PARANO (pensées bizarres, tout le monde te regarde, moins bon en dialogue)
  et MAL DE CRÂNE (l'image cogne au rythme du cœur) ;
- un joint avec les deux mélange les deux (ça reste du cannabis : des effets proches) ;
- trop fumer quand on n'a pas l'habitude : CRISE BLANCHE (tout devient pâle, vertiges, nausée, on peut vomir) ;
  il faut s'asseoir, boire de l'eau ou manger un truc ;
- beaucoup d'alcool + beaucoup de joint : LE MONDE TOURNE (l'image tourne lentement sur elle-même), nausée.
Arbre de compétences « Cannabis » : on gagne de l'XP en fumant.
"""
import math
import random

from ursina import color

G = None
rng = random.Random(4207)
C = dict(attente=0.0, part_shit=0.0, parano=0.0, crane=0.0, faim=0.0, blanc=0.0, blanc_t=0.0, tourne=0.0,
         pensee_cd=8.0, rire_cd=6.0, faim_cd=30.0, crane_cd=14.0, blanc_vu=False, vomi_cd=0.0, souffle=[],
         dernier_seuil=0.0)

PENSEES_PARANO = ["Pourquoi il me regarde, lui ?", "Ils parlent de moi, là. Je le sens.", "C'est des flics en civil. Sûr.",
                  "J'ai fermé ma porte ? J'ai une porte ?", "Tout le monde sait que je suis défoncé.",
                  "Ce pigeon me suit depuis tout à l'heure.", "Faut que j'aie l'air normal. Normal. NORMAL.",
                  "Mon cœur bat trop fort, non ?", "Et si le videur avait vu ?"]
RIRES = ["*rire niais*", "Hihihi... t'as vu le pigeon ?", "Pfffff... pourquoi je rigole ?", "Le mot « trottoir », c'est drôle.",
         "*sourit au lampadaire*", "On est bien, là. Non ?", "J'ai oublié ce que je disais. Hihi."]
FAIM = ["J'ai trop la dalle...", "Un kebab. Là. Maintenant.", "Le rayon nourriture du Pakpak m'appelle.",
        "Je mangerais un pneu.", "Ça sent la frite quelque part, non ?"]
CRANE = ["Aïe, ma tête...", "Ça cogne là-dedans.", "J'ai le crâne qui pulse.", "De l'eau... il me faut de l'eau."]
BLANC = ["Oh non... je me sens pas bien...", "J'ai chaud. Non, j'ai froid. Non, j'ai chaud.", "Tout est blanc...",
         "Faut que je m'assoie. Vite.", "Je vais pas bien du tout là..."]
TOURNE = ["Arrêtez de faire tourner le monde...", "Ça tourne... ça tourne...", "Le trottoir bouge tout seul.",
          "Je crois que j'ai trop mélangé..."]


def init(g):
    global G
    G = g


def S():
    return G.substances.S


def rang(i):
    try:
        return G.competences.rang(i)
    except Exception:
        return 0


def tolerance():
    """habitude du cannabis (0 = jamais fumé, 1 = vieux briscard), vient en fumant."""
    try:
        return min(1.0, G.competences.PTS['cannabis']['total'] / 380.0)
    except Exception:
        return 0.0


def k():
    return min(1.0, S()['tafs'] / 20.0)


def part_shit_objet(o):
    ps = getattr(o, 'part_shit', None)
    if ps is not None:
        return ps
    key = getattr(o.p, 'key', '')
    return .5 if key == 'royal' else 0.0


# ---------------------------------------------------------------------------------------------- fumer
def vitesse_combustion(o):
    """unités consumées par seconde, joint allumé, sans tirer dessus."""
    q = getattr(o, 'q', None)
    if q is None:
        return 1 / 16.0
    note = q.get('note', .5)
    v = 1 / 30.0 + (1 - note) * (1 / 13.0)                 # parfait : ~30 s par unité ; raté : ~9 s
    if q.get('serre', 1) < .45:
        v *= 1.5                                           # roulé trop lâche : il crame comme un cierge
    if q.get('reg', 1) < .3:
        v *= 1.2
    return v


def taffe(o):
    """une taffe : on aspire (presque 2 s), puis on recrache. Appelé par substances.taffe."""
    s = S()
    j = G.joueur
    if s['fume_cd'] > 0:
        return
    if not getattr(o, 'allumee', False):
        if G.briquet.utiliser_pour_allumer():
            o.allumee = True
            o.cl0 = getattr(o, 'cl0', None) or max(1.0, o.cl)
            j.dire('*tchk*', 1.0)
            G.son.jouer('briquet', (j.x, 1.5, j.z), .8)
            G.gens.fumee(j.rig.main_d, 2)
            remodeler(o)
            return
        j.dire("Il me faut du feu...", 1.6)
        G.UI.notif("Pas de feu ! Briquet au Pakpak, ou demande à quelqu'un.", color.hex('#ffd166'), 3)
        return
    o.cl0 = getattr(o, 'cl0', None) or max(1.0, o.cl)
    s['fume_cd'] = 3.2
    if G.club.fumer_interdit():                     # dans la boîte : seulement au fumoir
        return
    G.son.jouer('taffe', (j.x, 1.6, j.z), .7, rate=.8)
    G.apparence.a_fume()
    j.geste, j.gt, j.geste_dur = 'fume', 0.0, 1.9
    G.gens.fumee(j.rig.main_d, 3, '#cfe6c8')
    C['souffle'].append(1.6)                               # on recrache la fumée un peu plus tard
    pu = getattr(o, 'puissance', getattr(o.p, 'puissance', 1))
    ps = part_shit_objet(o)
    tot = s['tafs'] + C['attente']
    C['part_shit'] = (C['part_shit'] * tot + ps * pu) / max(1e-6, tot + pu)
    C['attente'] += pu * 1.35                              # V13 : la jauge monte un peu plus à chaque taffe
    o.cl -= .55
    q = getattr(o, 'q', None)
    tol = tolerance()
    # toux (de moins en moins avec l'habitude)
    p_toux = .32 * max(.15, 1 - tol * 1.1) * (1 - .25 * rang('poumons')) + (.1 if ps > .5 else 0)
    if q is not None:
        o.taffes_faites = getattr(o, 'taffes_faites', 0) + 1
        if q['tonc'] is None and rng.random() < .35:
            j.dire(rng.choice(["AÏE ! Du tabac brûlant dans la bouche !", "*tousse* Pas de filtre, mauvaise idée."]), 1.8)
            p_toux = 1.0
        elif q['tonc'] is not None and q['tonc'].get('serre', .7) > 1.0 and rng.random() < .4:
            j.dire("*aspire comme un fou* Il tire pas, ce tonc est trop serré...", 1.8)
            C['attente'] -= pu * .5
        elif q.get('tasse', 0) > 2.6 and rng.random() < .35:
            j.dire("*aspire, aspire* Trop tassé, il tire rien...", 1.8)
            C['attente'] -= pu * .4
        if q['reg'] < .3 and rng.random() < .35:
            o.cl -= .4
            j.dire("Il fait le canoë... il brûle que d'un côté.", 1.8)
        if q['colle'] < .35 and o.taffes_faites >= 1 + int(q['colle'] * 6) and o.cl > 0:
            j.dire(rng.choice(["*le joint se défait dans ses doigts*", "NON ! Il s'ouvre ! Mal collé..."]), 2.0)
            o.cl = 0
        # mal roulé : des braises tombent (trous de boulette)
        note = q.get('note', .5)
        if rng.random() < .03 + .16 * max(0.0, .75 - note) + (.06 if q.get('serre', 1) < .45 else 0):
            G.competences.trou_boulette()
    if rng.random() < p_toux:
        j.dire(rng.choice(['Kof kof !', 'KOF KOF', '*tousse ses poumons*', 'Ça arrache...']), 1.4)
        G.son.jouer('toux', (j.x, 1.6, j.z), .8)
        try:
            j.corps.impulsion((0, 1.0, 0), [G.Ph.TORSE, G.Ph.TETE])
        except Exception:
            pass
    G.competences.gagner_xp('cannabis', 6)
    G.combat.madness(int(8 * max(.5, pu)), 'Taffe de ' + ('Royal' if o.p.key == 'royal' else 'joint'))
    if G.magasin.ETAT['dans_pak']:
        G.magasin.boit_dans_pak(fume=True)
    remodeler(o)
    if o.cl <= 0:
        fini(o)


def fini(o):
    j = G.joueur
    j.dire(rng.choice(['*écrase le bout*', 'Fini...', "Il est où le reste ?", '*jette le tonc*']), 1.6)
    G.competences.gagner_xp('cannabis', 10)
    try:
        G.gens.Megot((j.x + rng.uniform(-.4, .4), j.z + rng.uniform(-.4, .4)))
    except Exception:
        pass
    G.substances._fini(o)


def remodeler(o):
    """le joint raccourcit en se consumant (et rougeoie au bout quand il est allumé)."""
    try:
        frac = max(.05, min(1.0, o.cl / max(1e-6, getattr(o, 'cl0', o.cl) or 1)))
        cle = (round(frac, 1), bool(getattr(o, 'allumee', False)))
        if getattr(o, '_mod', None) == cle:
            return
        o._mod = cle
        import formes as F
        import boissons as BO
        mb = F.MB()
        BO.modele(o.p, mb, reste=frac, allume=cle[1])
        o.node.remove_node()
        o.node = mb.node('objet')
        o.node.reparent_to(o.ent)
    except Exception:
        pass


def joints_allumes():
    return [o for o in G.magasin.INV if o.p is not None and o.p.special == 'joint' and getattr(o, 'allumee', False)]


# ---------------------------------------------------------------------------------------------- faire tirer les gens
VEUT_TIRER = dict(teufeur=.95, punk=.9, skateur=.85, etudiant=.7, hipster=.65, gothique=.6, touriste=.45, bobo=.5,
                  vieux_beau=.35, influenceur=.3, sportif=.15, cadre=.12, mamie=.05)
# quand ils refusent : poliment, en t'insultant, en te prenant pour un fou, ou en partant
REFUS = dict(mamie=["Jeune homme ! Range-moi ça tout de suite !", "De mon temps, on fumait la pipe. Et encore."],
             cadre=["Non merci, j'ai un séminaire demain à 8 h.", "Je suis à un dépistage près de perdre mon job."],
             sportif=["Non merci, je cours un semi demain.", "Mes poumons sont un temple, frérot."],
             influenceur=["Pas devant la caméra !", "Mes abonnés me regardent, là."],
             hipster=["Non merci, je ne fume que de la sauge bio cueillie à la main.", "Ton truc, il est même pas local."],
             touriste=["Euh... no thank you. Is it legal here ?", "Non merci, mon guide a dit de pas accepter."],
             bobo=["Pas ce soir, je fais un détox digitale ET végétale.", "J'ai arrêté depuis que j'ai un potager."],
             vieux_beau=["J'ai passé l'âge, petit. Mais merci.", "Non. Ça me rappelle trop 1987."],
             gothique=["Non. Je ne fume que l'ombre de mes regrets.", "Pas envie. J'ai déjà assez de brouillard dans l'âme."],
             etudiant=["Non merci, j'ai un partiel à 8 h. Enfin, je crois.", "Je peux pas, je dois rester lucide pour rien du tout."])
REFUS_DEF = ["Non merci, ça va.", "T'es malade ? Y'a des flics partout.", "Je fume pas, moi.", "Non merci, je conduis."]
INSULTES = dict(cadre=["Dégage, tocard. Va proposer ça à ta mère.", "Tu sens le pneu brûlé, éloigne-toi de mon costume."],
                sportif=["T'approches encore ton bédo de moi, je te plie en deux.", "Casse-toi, sale fumeur de canapé."],
                punk=["T'appelles ça un joint ? Va te faire voir, toi et ta carotte."],
                influenceur=["Ew. Ne me parle pas. Tu pollues mon feed.", "Tu me grilles devant ma communauté, là. Dégage."],
                mamie=["Petit voyou ! Si j'avais mon sac à main, je te le mettrais dans la figure !"],
                vieux_beau=["Va donc, eh, crevure de baba cool.", "De mon temps, on giflait les gars comme toi."],
                hipster=["Le mainstream du bédo... t'es tellement banal que ça me fait mal."])
INSULTES_DEF = ["Dégage, sale toxico.", "Va crever avec ton joint.", "Lâche-moi, espèce de cramé.", "Tu pues le shit, casse-toi."]
FOU = ["*recule* Mais t'es complètement fou ? On se connaît pas !", "Tu proposes ça à des INCONNUS ? T'es pas net, toi.",
       "*regarde autour* Y'a des caméras ici, t'es malade ou quoi ?", "Il est chelou, lui... Il est chelou, hein ?",
       "Tu me proposes ton joint en pleine rue ? T'as perdu la tête ?"]
FOU_PARANO = ["T'es un flic en civil, c'est ça ? C'est un piège. Je le savais.", "C'est un test ? On me teste ? Qui t'envoie ?"]
PART = ["*s'éloigne sans un mot*", "*fait semblant de ne pas t'avoir entendu et part*", "*traverse la rue pour t'éviter*"]
# ceux qui fument viennent d'eux-mêmes te demander un truc
DEMANDES = {
    'taffe': ["Eh, frère... tu fais tourner ? Juste une taffe.", "Ça sent bon par ici... Tu me fais tirer ?",
              "Pardon, je peux tirer une latte ? Je te rends la pareille un jour.", "Eh, partage, c'est la base, non ?"],
    'feuilles': ["Eh, t'aurais pas une feuille ? J'ai tout sauf ça.", "Une feuille, s'te plaît ? Une seule, promis.",
                 "Excuse... t'as des feuilles ? Les miennes sont trempées de bière."],
    'briquet': ["T'as du feu ? Mon briquet est mort.", "Excuse, t'aurais un briquet ? Je te le rends, juré.",
                "Du feu, s'il te plaît ? J'ai tout perdu ce soir, même mon briquet."],
    'tabac_rouler': ["T'aurais pas un peu de tabac ? Juste pour un spliff.", "Une pincée de tabac, frère ? Je suis à sec.",
                     "Eh, ton tabac à rouler... tu peux me dépanner ?"],
}
STATS = {}
DEM = dict(t=75.0, p=None, quoi=None, t_app=0.0, ouvert=False)


def peut_faire_tirer():
    o = G.magasin.tenu()
    return o is not None and o.p is not None and o.p.special == 'joint' and getattr(o, 'allumee', False) and o.cl >= 1


def faire_tirer(p):
    D = G.dialogues
    o = G.magasin.tenu()
    ind = p.ind
    ind['deja'].add('tirer')
    arch = ind.get('arch', '')
    pc = VEUT_TIRER.get(arch, .4) + .2 * rang('partage') + .05 * ind.get('relation', 0)
    if p.role == 'flic':
        D.ouvrir(p, "... Tu proposes un joint à un POLICIER ? Range ça avant que je change d'avis.",
                 [('« Euh... c\'est une cigarette ! »', D.fermer)])
        G.combat.madness(150, 'Proposer un joint à un flic')
        return
    if rng.random() > pc:
        _refus(p, arch)
        return
    D.geste(G.joueur, 'tend', .9)
    _tire(p, o)


def _refus(p, arch):
    """il ne veut pas : selon qui il est, il refuse poliment, t'insulte, te prend pour un fou, ou s'en va."""
    D = G.dialogues
    ind = p.ind
    agr = ind.get('agr', .2)
    traits = ind.get('traits', [])
    connu = ind.get('relation', 0) >= 2
    w_ins = .05 + agr * .8 + (.12 if arch in INSULTES else 0) + (.2 if 'Râleur' in traits else 0) - (.4 if connu else 0)
    w_fou = .2 + (.45 if arch in ('mamie', 'cadre', 'touriste', 'influenceur', 'bobo') else 0) \
        + (.4 if 'Parano' in traits else 0) - (.6 if connu else 0)
    w_part = .12 + (.25 if 'Timide' in traits else 0)
    w_poli = .6 + (.4 if connu else 0)
    r = rng.random() * (max(0, w_ins) + max(0, w_fou) + w_part + w_poli)
    cat = 'insulte' if r < max(0, w_ins) else ('fou' if r < max(0, w_ins) + max(0, w_fou) else (
        'part' if r < max(0, w_ins) + max(0, w_fou) + w_part else 'poli'))
    STATS[cat] = STATS.get(cat, 0) + 1
    if r < max(0, w_ins):
        D.relation(p, -2)
        p.dire('!!', 1.0, '#ff9a9a')
        G.combat.madness(25, 'Se faire insulter en proposant son joint')
        ch = [('« Calme-toi, c\'était gentil. »', D.fermer), ('« Toi-même. »', lambda: _toi_meme(p))]
        D.ouvrir(p, rng.choice(INSULTES.get(arch, []) + INSULTES_DEF), ch)
    elif r < max(0, w_ins) + max(0, w_fou):
        D.relation(p, -1)
        G.combat.madness(35, 'Passer pour un fou')
        txt = rng.choice(FOU_PARANO if 'Parano' in traits and rng.random() < .6 else FOU)
        D.ouvrir(p, txt, [('« ...C\'était pour rire. »', D.fermer), ('« Je suis juste généreux ! »', D.fermer)])
    elif r < max(0, w_ins) + max(0, w_fou) + w_part:
        D.relation(p, -1)
        p.dire(rng.choice(PART), 2.0)
        p.retour = True
    else:
        D.relation(p, -1 if arch in ('mamie', 'cadre') else 0)
        D.ouvrir(p, rng.choice(REFUS.get(arch, REFUS_DEF)), [('« Tant pis. »', D.fermer)])


def _toi_meme(p):
    D = G.dialogues
    D.relation(p, -1)
    if p.ind.get('agr', .2) > .55 and rng.random() < .6:
        D.dire_et_fermer(p, rng.choice(["Répète un peu pour voir ?!", "Tu me cherches, là ?"]), 2.2)
        G.combat.bagarre(p)
    else:
        D.dire_et_fermer(p, rng.choice(["Pfff. Gamin.", "*lève les yeux au ciel*", "C'est ça, ouais."]), 2.0)


def _tire(p, o, demande=False):
    """p tire sur ton joint et donne son avis."""
    D = G.dialogues
    # il tire dessus
    p.geste, p.gt, p.geste_dur = 'fume', 0.0, 1.8
    try:
        G.gens.fumee(p.rig.main_d, 4, '#cfe6c8')
    except Exception:
        pass
    o.cl -= 1
    remodeler(o)
    q = getattr(o, 'q', None)
    note = getattr(o, 'note20', None)
    ps = part_shit_objet(o)
    pu = getattr(o, 'puissance', getattr(o.p, 'puissance', 1))
    if note is None:
        avis = rng.choice(["Il est pas mal, ton bédo.", "Merci, ça fait du bien."])
    elif note >= 16:
        avis = rng.choice(["Ouh ! Il est roulé comme dans un magazine, ton truc !", "Respect. Le tonc, le roulé... t'es un artiste.",
                           "Ça c'est un joint. Un vrai. Tu me roules le prochain ?"])
    elif note >= 10:
        avis = rng.choice(["Il est correct. Un peu bossu, mais il tire.", "Pas mal. Le collage est moyen, mais ça passe."])
    else:
        avis = rng.choice(["C'est quoi cette carotte écrasée ? Ça tire même pas...", "Il fait le canoë, ton joint, frère.",
                           "*le regarde* T'as roulé ça avec tes pieds ?"])
    if q is not None and q.get('tonc') is None:
        avis += " Et mets un tonc, la prochaine fois, ça brûle la bouche."
    if ps > .6:
        avis += rng.choice([" Ouh, c'est du shit... ça tape direct au crâne.", " Ton shit, il sent le pneu, mais il tape."])
    elif ps < .2 and pu > .9:
        avis += rng.choice([" Elle est bonne ta beuh, ça sent les agrumes.", " Ah ouais, la beuh est de qualité."])
    elif ps >= .2:
        avis += " Un mélange beuh et shit ? Audacieux."
    if pu > 1.5:
        avis = "*tousse* Il est CHARGÉ ton truc ! " + avis
    if demande:
        avis = rng.choice(["*souffle* Merci, t'es un vrai. ", "Ahh... merci frère. "]) + avis
    D.relation(p, 1 + rang('partage') + (1 if demande else 0))
    G.combat.madness(15, 'Faire tourner son joint')
    G.competences.gagner_xp('cannabis', 3)
    D.ouvrir(p, avis, [('« Tranquille. »', D.fermer)])


# ---------------------------------------------------------------------------------------------- on vient te demander
def _objet(special):
    return next((o for o in G.magasin.INV if o.p is not None and o.p.special == special and o.cl > 0), None)


def _demandeur_ok(q, j):
    ind = getattr(q, 'ind', None)
    if ind is None or not q.actif or q.etat != 'ok' or getattr(q, 'assis', False):
        return False
    if q.role in ('videur', 'flic', 'gerant', 'barman', 'dj', 'danseur', 'joueur') or G.combat.en_bagarre(q):
        return False
    if VEUT_TIRER.get(ind.get('arch', ''), .4) < .45 or ind.get('relation', 0) < -1:
        return False
    if 'demande' in ind['deja'] or getattr(q, 'cible_file', None) is not None:
        return False
    if G.D.zone_club(q.x, q.z) != G.D.zone_club(j.x, j.z):     # pas à travers un mur : même pièce
        return False
    zone = G.PAK
    if (zone[0] < q.x < zone[1] and zone[2] < q.z < zone[3]) != (zone[0] < j.x < zone[1] and zone[2] < j.z < zone[3]):
        return False
    return 3.0 < math.hypot(q.x - j.x, q.z - j.z) < 13.0


def _peut_demander():
    j = G.joueur
    if G.TEST_MODE and not DEM.get('test'):
        return False
    return (G.game['started'] and not G.UI.ouvert and j.etat == 'ok' and not G.minijeu()
            and not G.police.P['actif'] and not G.combat.PV.get('mort') and not G.telephone.actif())


def maj_demandes(dt):
    j = G.joueur
    d = DEM
    if d['p'] is not None:
        p = d['p']
        if d['ouvert']:
            if not G.UI.ouvert:                       # dialogue fermé : il repart
                p.retour = True
                d.update(p=None, ouvert=False, t=rng.uniform(90, 170))
            return
        d['t_app'] += dt
        dist = math.hypot(p.x - j.x, p.z - j.z)
        if not _peut_demander() or p.etat != 'ok' or not p.actif or d['t_app'] > 22 or dist > 18:
            p.retour = True
            d.update(p=None, t=rng.uniform(40, 80))
            return
        p.retour = False
        if dist > 1.25:
            p.aller_vers(j.x, j.z, 1.5, dt)
            if d['t_app'] > .6 and not d.get('appel'):
                d['appel'] = True
                p.dire(rng.choice(["Eh ! Eh, toi !", "Psst ! Attends !", "Excuse, deux secondes !"]), 1.6)
        else:
            p.vit = 0.0
            _demander(p, d['quoi'])
        return
    d['t'] -= dt * (2.0 if (peut_faire_tirer() or joints_allumes()) else 1.0)
    if d['t'] > 0 or not _peut_demander():
        return
    d['t'] = rng.uniform(25, 45)                     # personne autour : on réessaie bientôt
    cands = [q for q in G.NPCS if _demandeur_ok(q, j)]
    if not cands:
        return
    q = min(cands, key=lambda q: math.hypot(q.x - j.x, q.z - j.z) + rng.uniform(0, 4))
    if peut_faire_tirer() and rng.random() < .65:
        quoi = 'taffe'
    else:
        quoi = rng.choice(['feuilles', 'briquet', 'briquet', 'tabac_rouler'])
    q.ind['deja'].add('demande')
    d.update(p=q, quoi=quoi, t_app=0.0, ouvert=False, appel=False)


def _demander(p, quoi):
    D = G.dialogues
    DEM['ouvert'] = True
    ligne = rng.choice(DEMANDES[quoi])
    non = ('« Non, désolé. »', lambda: _dit_non(p, quoi))
    if quoi == 'taffe':
        if peut_faire_tirer():
            D.ouvrir(p, ligne, [('« Vas-y, tire. »', lambda: _tire(p, G.magasin.tenu(), demande=True)),
                               ('« Non, c\'est le mien. »', lambda: _dit_non(p, quoi))])
        else:
            D.ouvrir(p, ligne, [('« Il est éteint, désolé. »', lambda: _dit_non(p, quoi))])
        return
    if quoi == 'briquet':
        o = next((x for x in G.magasin.INV if x.p is not None and (x.p.key in ('briquet', 'clipper')
                                                                    or x.p.special == 'briquet')), None)
    else:
        o = _objet(quoi)
    if o is None:
        D.ouvrir(p, ligne, [('« J\'en ai pas, désolé. »', lambda: _dit_non(p, quoi, menteur=False))])
        return
    oui = {'feuilles': '« Tiens, une feuille. »', 'briquet': '« Tiens, du feu. »',
           'tabac_rouler': '« Tiens, sers-toi. »'}[quoi]
    D.ouvrir(p, ligne, [(oui, lambda: _donne(p, quoi, o)), non])


def _dit_non(p, quoi, menteur=True):
    D = G.dialogues
    arch = p.ind.get('arch', '')
    if quoi == 'taffe' and menteur:
        if p.ind.get('agr', .2) > .5 and rng.random() < .5:
            D.relation(p, -2)
            D.dire_et_fermer(p, rng.choice(["Radin. Tu fumeras tout seul en enfer.", "Égoïste. Je retiens ta tête.",
                                            "Wow. Même pas une taffe. Sale rat."]), 2.4)
        else:
            D.relation(p, -1)
            D.dire_et_fermer(p, rng.choice(["Ok, ok... pas de souci.", "Dommage. Bonne soirée quand même.",
                                            "Tant pis, je vais demander au pigeon."]), 2.2)
        return
    if menteur and rng.random() < .35:
        D.relation(p, -1)
        D.dire_et_fermer(p, rng.choice(["Je t'ai vu l'avoir, menteur.", "T'en as plein les poches, je le vois. Pff."]), 2.4)
        return
    D.dire_et_fermer(p, rng.choice(["Pas grave, merci quand même.", "Ok, je vais voir ailleurs.",
                                    "Ah. Bon. La soirée continue." if arch != 'gothique' else "Comme d'habitude. Rien."]), 2.2)


def _donne(p, quoi, o):
    D = G.dialogues
    mg = G.magasin
    D.geste(G.joueur, 'tend', 1.0)                  # V29 : on lui tend le truc, il l'attrape
    D.geste(p, 'attrape', .8)
    D.relation(p, 2)
    G.combat.madness(10, 'Dépanner un inconnu')
    G.competences.gagner_xp('cannabis', 3)
    if quoi == 'feuilles':
        o.cl -= 1
        if o.cl <= 0:
            mg.retirer(o)
            o.detruire()
        txt = rng.choice(["Merci, t'es un sauveur.", "Grand seigneur. Je m'en souviendrai."])
    elif quoi == 'tabac_rouler':
        o.cl -= max(1.0, o.p.cl * .06)
        if o.cl <= 0:
            mg.retirer(o)
            o.detruire()
        txt = rng.choice(["Merci frère, ça me sauve la soirée.", "Une pincée, c'est tout ce qu'il me fallait."])
    else:
        p.geste, p.gt, p.geste_dur = 'fume', 0.0, 1.6
        if rng.random() < .15:                      # le grand classique : le briquet ne revient jamais
            mg.retirer(o)
            o.detruire()
            G.combat.madness(20, 'Se faire piquer son briquet')
            txt = rng.choice(["Merci ! *le met dans sa poche sans y penser et repart*",
                              "*allume, garde le briquet, s'en va* Merci, bonne soirée !"])
        else:
            txt = rng.choice(["*allume sa clope* Merci. Tiens, je te le rends.", "*tchk* Merci, t'es cool."])
    if rng.random() < .2:                           # parfois il te rend la pareille
        mg.ETAT['argent'] += 1.0
        txt += " Tiens, 1 € pour le service."
    D.dire_et_fermer(p, txt, 2.6)


def reaction_pnj():
    """ce que les gens remarquent quand tu leur parles défoncé (ou None)."""
    s = S()
    if C['blanc_t'] > 0:
        return rng.choice(["T'es tout blanc, toi. Ça va ? Assieds-toi.", "Oh là, t'as fait une crise blanche, toi."])
    if C['parano'] > .35 and rng.random() < .5:
        return rng.choice(["Pourquoi tu regardes partout comme ça ?", "Détends-toi, personne te surveille.",
                           "T'as l'air parano, ça va ?"])
    if s['tafs'] > 8 and rng.random() < .5:
        return rng.choice(["T'as les yeux tout rouges, toi...", "Tu sens le joint à dix mètres.", "T'es perché, toi, non ?"])
    return None


# ---------------------------------------------------------------------------------------------- effets
def bonus_dialogue():
    """beuh : on parle plus facilement ; parano : beaucoup moins."""
    kk = k()
    return .05 * kk * (1 - C['part_shit']) * (1 + .25 * rang('planeur')) - .12 * C['parano'] - .08 * min(1.0, C['blanc'] * 2)


def detente():
    return k() * (1 - C['part_shit']) * (1 + .25 * rang('planeur'))


def fx(f):
    """effets visuels et sur le corps (ajoutés à l'alcool, la nicotine et les autres drogues)."""
    kk = k()
    w = 1 - C['part_shit']
    f['balance'] = max(0.0, f.get('balance', 0) * (1 - .35 * detente()))
    f['weed'] = min(1.0, .7 * kk * w * (1 + .25 * rang('planeur')) + .25 * kk * (1 - w))
    f['pulse'] = min(1.0, C['crane'] + .5 * C['parano'] * .6)
    f['blanc'] = min(1.0, C['blanc'])
    f['tourne'] = min(1.0, C['tourne'])
    f['balance'] = min(1.0, f['balance'] + .45 * C['blanc'] + .2 * C['tourne'])
    f['vague'] = min(1.0, f.get('vague', 0) + .25 * C['blanc'] + .3 * C['tourne'])
    f['flou'] = min(1.0, f.get('flou', 0) + .25 * C['crane'] + .3 * C['blanc'])
    return f


def a_bu_eau():
    C['crane'] = max(0.0, C['crane'] - .25)
    if C['blanc_t'] > 0:
        C['blanc_t'] = max(0.0, C['blanc_t'] - 20 * (2 if rang('fringale') else 1))
        G.joueur.dire(rng.choice(["De l'eau... ça va mieux.", "*boit à petites gorgées*"]), 1.6)


def a_mange(key):
    C['faim'] = max(0.0, C['faim'] - .6)
    if C['blanc_t'] > 0:
        C['blanc_t'] = max(0.0, C['blanc_t'] - 25 * (2 if rang('fringale') else 1))
        G.joueur.dire("Du sucre... je reviens à la vie.", 1.6)


def seuil_blanc():
    """à partir de combien de taffes on fait une crise blanche (l'alcool fait baisser le seuil)."""
    try:
        bac = G.soiree.IV.bac
    except Exception:
        bac = 0.0
    return 12.0 + 14.0 * tolerance() + 3.0 * rang('poumons') - 5.0 * min(1.0, bac / 1.2)


def maj(dt):
    s = S()
    j = G.joueur
    # la montée : la fumée passe dans le sang en ~25 s
    if C['attente'] > 0:
        m = min(C['attente'], dt * max(.25, C['attente'] / 25.0) * 1.6)
        C['attente'] -= m
        s['tafs'] += m
    # les joints allumés se consument tout seuls
    for o in joints_allumes():
        o.cl -= dt * vitesse_combustion(o)
        if int(G.game['t'] * 2) != int((G.game['t'] - dt) * 2):
            remodeler(o)
        if o.cl <= 0:
            fini(o)
    # on recrache la fumée
    for i in range(len(C['souffle']) - 1, -1, -1):
        C['souffle'][i] -= dt
        if C['souffle'][i] <= 0:
            C['souffle'].pop(i)
            try:                                   # V30 : la fumée sort de la BOUCHE, soufflée devant
                pos, av = j.rig.bouche_monde()
                G.gens.souffle(pos, av, j, 6, '#d8e8d0')
            except Exception:
                pass
    kk = k()
    ps = C['part_shit']
    if s['tafs'] <= .05 and C['attente'] <= .05:
        C['part_shit'] = 0.0
    # parano et mal de crâne (surtout le shit), lents à venir et à partir
    cible_p = kk * (.25 + .75 * ps) * (1 - .35 * rang('zen')) * (1.3 if G.soiree.IV.bac > .6 else 1.0)
    cible_p = min(1.0, cible_p * (.8 if ps < .2 else 1.0)) if kk > .25 else 0.0
    C['parano'] += (cible_p - C['parano']) * min(1.0, dt * (.08 if cible_p > C['parano'] else .03))
    cible_c = kk * ps * (1 - .35 * rang('tete_dure'))
    C['crane'] += (cible_c - C['crane']) * min(1.0, dt * (.05 if cible_c > C['crane'] else .02))
    C['faim'] = min(1.0, C['faim'] + dt * .004 * kk * (1 - ps))
    # crise blanche quand on a trop fumé pour son habitude
    total = s['tafs'] + C['attente']
    if total > seuil_blanc() and C['blanc_t'] <= 0 and s['tafs'] > C['dernier_seuil'] + 4:
        C['blanc_t'] = min(90.0, 50.0 + 6.0 * (total - seuil_blanc()))
        C['dernier_seuil'] = s['tafs']
        j.dire(rng.choice(BLANC), 2.4, '#e8f4ff')
        if not C['blanc_vu']:
            C['blanc_vu'] = True
            G.UI.banniere('CANNABIS', 'Crise blanche', "Assieds-toi, bois de l'eau, mange un truc sucré.", '#e8f4ff')
        G.combat.madness(60, 'Faire une crise blanche')
    if s['tafs'] < C['dernier_seuil'] - 6:
        C['dernier_seuil'] = max(0.0, s['tafs'])
    if C['blanc_t'] > 0:
        assis = bool(G.JS.get('sitting'))
        C['blanc_t'] = max(0.0, C['blanc_t'] - dt * (2.2 if assis else 1.0))
        C['blanc'] += (min(1.0, .45 + C['blanc_t'] / 80.0) - C['blanc']) * min(1.0, dt * 1.5)
        G.soiree.IV.nausee = min(1.2, G.soiree.IV.nausee + dt * .012 * (1 - tolerance()))
        C['vomi_cd'] -= dt
        if C['vomi_cd'] <= 0 and rng.random() < dt * .025 * (1 - .6 * tolerance()) and not assis:
            C['vomi_cd'] = 20.0
            G.soiree.vomir()
    else:
        C['blanc'] = max(0.0, C['blanc'] - dt * .5)
    # le monde tourne : beaucoup d'alcool + beaucoup de joint
    bac = G.soiree.IV.bac
    cible_t = min(1.0, max(0.0, (bac - .6) * .9) * min(1.0, kk * 1.7)) if s['tafs'] > 4 else 0.0
    C['tourne'] += (cible_t - C['tourne']) * min(1.0, dt * .2)
    if C['tourne'] > .3:
        G.soiree.IV.nausee = min(1.2, G.soiree.IV.nausee + dt * .006 * C['tourne'])
    # ce que dit le perso
    C['pensee_cd'] -= dt
    C['rire_cd'] -= dt
    C['faim_cd'] -= dt
    C['crane_cd'] -= dt
    if j.etat == 'ok' and j.btime <= 0:
        if C['blanc_t'] > 0 and C['pensee_cd'] <= 0:
            C['pensee_cd'] = rng.uniform(7, 12)
            j.dire(rng.choice(BLANC), 2.0, '#e8f4ff')
        elif C['tourne'] > .4 and C['pensee_cd'] <= 0:
            C['pensee_cd'] = rng.uniform(9, 15)
            j.dire(rng.choice(TOURNE), 2.0, '#ffd6a0')
        elif C['parano'] > .3 and C['pensee_cd'] <= 0:
            C['pensee_cd'] = rng.uniform(9, 18) / (.5 + C['parano'])
            j.dire(rng.choice(PENSEES_PARANO), 2.2, '#c9b6ff')
        elif C['crane'] > .3 and C['crane_cd'] <= 0:
            C['crane_cd'] = rng.uniform(14, 24)
            j.dire(rng.choice(CRANE), 1.8, '#ffb0a0')
        elif detente() > .35 and C['rire_cd'] <= 0:
            C['rire_cd'] = rng.uniform(10, 20)
            j.dire(rng.choice(RIRES), 1.8, '#b6ff9a')
        elif C['faim'] > .5 and C['faim_cd'] <= 0:
            C['faim_cd'] = rng.uniform(25, 40)
            j.dire(rng.choice(FAIM), 2.0, '#ffd166')


def cartes():
    """les cartes du HUD (même système que les autres substances)."""
    import noms_jauges as NJ
    s = S()
    out = []
    if s['tafs'] > .3 or C['attente'] > .3:
        phase = 'montée' if C['attente'] > .5 else ('plateau' if s['tafs'] > 6 else 'descente')
        bits = [phase]
        d = detente()
        if d > .1:
            bits.append('détente %d %%' % (100 * min(1, d)))
        if C['parano'] > .1:
            bits.append('parano %d %%' % (100 * C['parano']))
        if C['crane'] > .1:
            bits.append('crâne %d %%' % (100 * C['crane']))
        typ = 'SHIT' if C['part_shit'] > .7 else ('BEUH' if C['part_shit'] < .3 else 'BEUH + SHIT')
        out.append(('joint', 'CANNABIS · ' + typ, '#7dd957', NJ.nom(NJ.CANNABIS, s['tafs']), min(1.0, s['tafs'] / 30.0),
                    '  ·  '.join(bits)))
    if C['blanc_t'] > 0:
        out.append(('blanc', 'CRISE BLANCHE', '#e8f4ff', NJ.nom(NJ.BLANC, C['blanc_t']), min(1.0, C['blanc_t'] / 90.0),
                    "assieds-toi, de l'eau, du sucre  ·  %d s" % C['blanc_t']))
    if C['tourne'] > .15:
        out.append(('tourne', 'LE MONDE TOURNE', '#ffd6a0', NJ.nom(NJ.TOURNIS, C['tourne']), C['tourne'],
                    'alcool + joint'))
    return out


def reset():
    for kk_ in ('attente', 'part_shit', 'parano', 'crane', 'faim', 'blanc', 'blanc_t', 'tourne'):
        C[kk_] = 0.0
