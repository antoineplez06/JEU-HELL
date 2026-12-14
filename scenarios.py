# -*- coding: utf-8 -*-
"""
SCENARIOS - le moteur des conversations à embranchements.

Chaque PNJ a une IDENTITÉ fixe (tirée une fois, elle ne change jamais) : son vrai métier (absurde), son
obsession, son tic de langage, la façon dont il t'appelle, un secret, un rêve. Les répliques s'en
servent : deux étudiants ne parlent jamais pareil.

Une conversation = un scénario (scenarios_texte.py) : des noeuds (ce que dit le PNJ) et des choix
(ce que tu réponds). Un choix peut : mener plus loin, changer la relation, rendre amoureux, coûter
ou rapporter de l'argent, te faire boire, te donner un objet, te PRÉSENTER à quelqu'un d'autre (qui
arrive et enchaîne avec sa propre conversation), lancer un événement, te faire virer...
Certains choix n'apparaissent que si tu es bourré, sapé, puant, fauché, connu du videur...

Les scénarios déjà joués ne reviennent pas ; chaque PNJ garde la mémoire de ce que vous vous êtes dit.
"""
import random

G = None
rng = random.Random()
VUS = set()                 # scenarios deja joues (toute la partie)
PILE = []                   # pour revenir au fil d'une conversation


def init(g):
    global G
    G = g


# ====================================================================== IDENTITÉS
METIERS = {
    'hipster': ["sommelier de kombucha", "barista de cafés qui n'existent pas encore", "illustrateur de pochettes de vinyles imaginaires",
                "consultant en moustaches", "potier de tasses non fonctionnelles", "DJ de brunch", "torréfacteur de graines oubliées"],
    'cadre': ["Head of Synergies chez une start-up de chaussettes connectées", "trader junior (il a perdu 40 000 € hier)",
              "consultant en transformation de transformations", "fondateur d'une appli de rendez-vous pour plantes",
              "Chief Happiness Officer (il est triste)", "growth hacker de la mayonnaise", "chef de projet d'un projet abandonné"],
    'etudiant': ["étudiant en 7e année de licence de socio", "stagiaire non payé dans une agence de pub",
                 "livreur à vélo pendant ses partiels", "étudiant en master de philosophie du kebab",
                 "étudiant en droit qui ne connaît aucun droit", "étudiant en psycho (il va t'analyser)", "redoublant professionnel"],
    'teufeur': ["ingénieur du son autoproclamé", "monteur de chapiteaux de free party", "vendeur de bracelets fluo",
                "ancien DJ de mariage reconverti", "réparateur d'enceintes à l'oreille", "chauffeur de camion à basses"],
    'influenceur': ["influenceur fitness (il ne fait pas de sport)", "créatrice de contenu « lifestyle du lundi »",
                    "coach en manifestation de jets privés", "ambassadrice d'une marque de thé détox", "tiktokeur de recettes ratées"],
    'gothique': ["thanatopracteur stagiaire", "vendeur dans une boutique de bougies noires", "poète maudit en CDI",
                 "restaurateur de cercueils anciens", "organiste d'église le dimanche"],
    'punk': ["mécanicien de mobylettes volées", "chanteur d'un groupe nommé « Les Pets Foirés »", "tatoueur au stylo bille",
             "squatteur professionnel", "réparateur de rangers"],
    'touriste': ["expert-comptable en vacances depuis 3 jours", "professeur de géo perdu", "retraité de la SNCF en voyage organisé",
                 "dentiste belge en goguette"],
    'mamie': ["retraitée des Postes", "ancienne championne de belote", "présidente du club de tricot extrême",
              "doyenne du karaoké du quartier"],
    'sportif': ["coach de CrossFit (il te le dira)", "pompier volontaire (il te le dira aussi)", "rugbyman amateur du dimanche",
                "vendeur de protéines en poudre"],
}
OBSESSIONS = ["les cryptos", "son ex", "les complots de pigeons", "la retraite à 25 ans", "son chat Bernard", "le yoga du kebab",
              "les horoscopes", "sa start-up imaginaire", "les playlists de 2009", "la tarte au citron", "les signes astrologiques des DJ",
              "le camping", "les moustaches", "son ancien groupe de rock", "les trottinettes électriques", "le Bitcoin", "les vikings",
              "le pastis", "son prochain tatouage", "le régime cétogène", "ses plantes vertes", "les théories sur Atlantis",
              "les poneys", "les jeux de société", "le Mans 1987", "la mayonnaise maison", "les chaussettes dépareillées"]
TICS = ["genre", "en vrai", "c'est un truc de fou", "je dis ça je dis rien", "carrément", "de ouf", "wallah", "concrètement",
        "tu vois ce que je veux dire ?", "c'est ma vérité", "c'est validé", "à la base", "j'avoue", "bref", "littéralement",
        "c'est pas faux", "en termes de vibe", "dans l'absolu", "frérot", "c'est cosmique"]
ADRESSES = {
    'hipster': ["l'ami", "toi l'âme sensible", "mon pote"], 'cadre': ["mon grand", "chef", "jeune homme"],
    'etudiant': ["frérot", "mec", "gros"], 'teufeur': ["frangin", "mon reuf", "l'ami de la teuf"],
    'influenceur': ["chéri", "mon cœur", "bébé"], 'gothique': ["mortel", "toi"], 'punk': ["camarade", "mec"],
    'touriste': ["monsieur", "l'ami"], 'mamie': ["mon petit", "mon poussin", "mon lapin"], 'sportif': ["champion", "bro"],
}
SECRETS = ["il est fauché et fait semblant d'avoir un Uber Black", "elle est venue pour l'ex de quelqu'un ici",
           "il a mis les chaussures de son père", "elle a menti sur son âge au videur (dans l'autre sens)",
           "il ne sait pas danser et a peur qu'on le découvre", "elle a 14 notifications de sa mère",
           "il a vomi dans la plante verte de l'entrée", "elle a volé le parfum de sa coloc (comme toi)",
           "il est là pour rendre jaloux quelqu'un qui n'est pas venu", "elle travaille demain à 7h", "il est le cousin du DJ",
           "elle a un tatouage du nom de son ex", "il a payé sa place avec des tickets resto"]
REVES = ["ouvrir un bar à soupes", "devenir DJ à Ibiza", "vivre dans une yourte connectée", "épouser un footballeur",
         "monter un groupe de rap médiéval", "gagner à Questions pour un champion", "créer une religion basée sur le fromage",
         "faire le tour du monde en trottinette", "avoir 10 000 abonnés", "racheter le Pakpak"]


def identite(ind):
    """identité fixe du PNJ (créée une seule fois)."""
    idt = ind.get('idt')
    if idt is not None:
        return idt
    r = random.Random(hash(ind.get('prenom', '')) * 31 + int(ind.get('graine', 0) * 1000) + len(ind.get('traits', [])))
    arch = ind.get('arch', 'etudiant')
    idt = dict(metier=r.choice(METIERS.get(arch, METIERS['etudiant'])), obsession=r.choice(OBSESSIONS), tic=r.choice(TICS),
               adresse=r.choice(ADRESSES.get(arch, ["toi"])), secret=r.choice(SECRETS), reve=r.choice(REVES),
               statut=G.gens.ARCH.get(arch, {}).get('statut', 1) if G else 1)
    ind['idt'] = idt
    return idt


# ====================================================================== contexte et texte
def lieu_joueur():
    js = G.JS
    j = G.joueur
    if js.get('in_club'):
        if j.x < -28.5 and (9 < j.z < 15 or 29 < j.z < 36):
            return 'vip'
        if j.z < 13.5 and -30 < j.x < -20:
            return 'bar'
        return 'boite'
    if js.get('in_pak'):
        return 'pakpak'
    if -12 < j.x < -4 and 14 < j.z < 34:
        return 'file'
    return 'rue'


def contexte(p):
    import apparence as AP
    ind = p.ind
    idt = identite(ind)
    e = G.soiree.IV.etat
    return dict(p=p, ind=ind, idt=idt, lieu=lieu_joueur(), ivre=e, style=AP.style(), odeur=AP.odeur(), flow=AP.flow(),
                regard=AP.regard(ind), argent=G.magasin.ETAT['argent'], rel=ind.get('relation', 0),
                arch=ind.get('arch'), traits=ind.get('traits', []), sexe=ind.get('sexe', 'M'),
                vip=bool(G.JS.get('vip')), rep=G.dialogues.ETAT.get('rep', 0), presente_par=ind.get('presente_par'),
                **_contexte_v24(p))


def _contexte_v24(p):
    """V24 : la nuit (type, heure), la mémoire (ce PNJ se souvient-il de toi ?) et la gueule de bois."""
    try:
        soir = G.programme.soir()['cle']
    except Exception:
        soir = 'classique'
    try:
        heure = G.nuit.minutes()
        gueule = G.nuit.gueule_restante()
    except Exception:
        heure, gueule = 25 * 60, 0
    souv = getattr(p, 'souvenir', None) or {}
    return dict(soir=soir, heure=heure, gueule=gueule, souvenir=bool(souv), souv_tags=set(souv.get('tags') or []),
                souv_quand=(G.memoire.quand(souv) if souv else ''))


class _Fmt(dict):
    def __missing__(self, k):
        return '{' + k + '}'


def texte(t, C):
    import apparence as AP
    ind, idt = C['ind'], C['idt']
    d = _Fmt(prenom=ind.get('prenom', '?'), toi=idt['adresse'], metier=idt['metier'], obsession=idt['obsession'],
             quand=C.get('souv_quand') or "l'autre soir",
             tic=idt['tic'], secret=idt['secret'], reve=idt['reve'], pote=C.get('presente_par') or 'quelqu\'un',
             etat=G.IVM.ETATS[C['ivre']][1] if hasattr(G, 'IVM') else '', argent='%.2f €' % C['argent'],
             look=AP.resume()[0], odeur=AP.resume()[1])
    try:
        return t.format_map(d)
    except Exception:
        return t


# ====================================================================== moteur
def candidats(p):
    import scenarios_texte as ST
    C = contexte(p)
    out = []
    for sc in ST.SCENARIOS:
        if sc['id'] in C['ind'].setdefault('sc_vus', set()):
            continue
        if sc['id'] in VUS and not sc.get('par_pnj'):
            continue
        if 'ou' in sc and C['lieu'] not in sc['ou']:
            continue
        if 'arch' in sc and C['arch'] not in sc['arch']:
            continue
        if 'trait' in sc and not (set(sc['trait']) & set(C['traits'])):
            continue
        si = sc.get('si')
        try:
            if si is not None and not si(C):
                continue
        except Exception:
            continue
        out.append((sc.get('poids', 1.0) * (2.5 if 'arch' in sc or 'trait' in sc else 1.0), sc))
    return out, C


def ouvrir(p, force=None):
    """lance une conversation avec p. Renvoie False s'il n'y a plus rien de neuf à raconter."""
    import scenarios_texte as ST
    if force is not None:
        sc = ST.PAR_ID.get(force)
        C = contexte(p)
        if sc is None:
            return False
    else:
        cands, C = candidats(p)
        if not cands:
            return False
        tot = sum(w for w, s in cands)
        x = rng.random() * tot
        sc = cands[-1][1]
        for w, s in cands:
            x -= w
            if x <= 0:
                sc = s
                break
    VUS.add(sc['id'])
    C['ind']['sc_vus'].add(sc['id'])
    C['sc'] = sc
    noeud(C, sc.get('debut', 'n0'))
    return True


def _choix_ok(eff, C):
    si = eff.get('si')
    if si is None:
        return True
    try:
        return bool(si(C))
    except Exception:
        return False


def noeud(C, nid):
    sc = C['sc']
    n = sc['noeuds'].get(nid)
    if n is None:
        G.dialogues.fermer()
        return
    txt, choix = n[0], n[1]
    if callable(txt):
        txt = txt(C)
    if isinstance(txt, (list, tuple)):
        txt = rng.choice(txt)
    txt = texte(txt, C)
    ch = []
    for lab, eff in choix:
        if not _choix_ok(eff, C):
            continue
        if callable(lab):
            lab = lab(C)
        ch.append((texte(lab, C), (lambda e=eff: appliquer(C, e))))
    if not ch:
        ch = [('…', G.dialogues.fermer)]
    G.dialogues.ouvrir(C['p'], txt, ch)


def appliquer(C, eff):
    """effets d'un choix, puis la suite."""
    import apparence as AP
    p, ind = C['p'], C['ind']
    D = G.dialogues
    if 'chance' in eff:
        pc = eff['chance'](C) if callable(eff['chance']) else eff['chance']
        pc += (C['flow'] - 5) * .02
        eff = dict(eff)
        if rng.random() < pc:
            eff.update(eff.get('reussi', {}))
        else:
            eff.update(eff.get('rate', {}))
    if eff.get('argent'):
        a = eff['argent']
        if a == 'tout':
            a = -G.magasin.ETAT['argent']
        if a < 0 and G.magasin.ETAT['argent'] < -a:
            D.ouvrir(p, texte(rng.choice(["Ah... t'as pas les sous, {toi}. Gênant.", "T'es à découvert, toi. Ça se voit."]), C),
                     [('*fouille ses poches vides*', D.fermer)])
            return
        if a < 0:
            G.magasin.payer_argent(-a)
        else:
            G.magasin.gagner(a)
    if eff.get('rel'):
        D.relation(p, eff['rel'])
    if eff.get('crush'):
        ind['crush'] = ind.get('crush', 0) + eff['crush']
        if eff['crush'] > 0:
            G.gens.coeurs(p.x, p.z, 3)
    if eff.get('mad'):
        pts, lab = eff['mad']
        G.combat.madness(pts, lab)
    if eff.get('flow'):
        AP.ETAT['flow_bonus'] += eff['flow']
    if eff.get('rep'):
        D.ETAT['rep'] = D.ETAT.get('rep', 0) + eff['rep']
    if eff.get('boire'):
        G.soiree.IV.ingerer(eff['boire'], culsec=eff.get('culsec', False), degre=eff.get('degre', 12.0))
        G.son.jouer('gorgee', None, .7)
    if eff.get('donne'):
        _donner(eff['donne'])
    if eff.get('son'):
        G.son.jouer(eff['son'], (p.x, 1.4, p.z), .9)
    if eff.get('geste'):
        p.geste, p.gt, p.geste_dur = eff['geste'], 0.0, 1.5
    if eff.get('noter'):
        ind.setdefault('notes', set()).add(eff['noter'])
    if eff.get('vire'):
        D.fermer()
        G.boite.ejecter(texte(eff['vire'], C))
        return
    if eff.get('ko'):
        D.fermer()
        G.combat.frappe_pnj(p, eff['ko'])
        return
    if eff.get('evenement'):
        try:
            G.club.lancer(eff['evenement'], p)
        except Exception:
            pass
    if eff.get('presente'):
        D.fermer()
        presenter(C, eff['presente'], eff.get('presente_sc'))
        return
    if eff.get('scenario'):
        ouvrir(p, force=eff['scenario'])
        return
    if eff.get('va'):
        noeud(C, eff['va'])
        return
    fin = eff.get('fin')
    if fin:
        if isinstance(fin, (list, tuple)):
            fin = rng.choice(fin)
        D.dire_et_fermer(p, texte(fin, C), 3.5)
    else:
        D.fermer()


def _donner(cle):
    import boissons as BO
    pr = BO.PAR_KEY.get(cle)
    if pr is None:
        return
    j = G.joueur
    o = G.magasin.Objet(pr, (j.x, 1, j.z), paye=True)
    if not G.magasin.ajouter(o):
        o.detruire()


def presenter(C, filtre, sc_force=None):
    """le PNJ te présente quelqu'un : un autre PNJ arrive et enchaîne."""
    p = C['p']
    autres = []
    for q in G.NPCS:
        ind = getattr(q, 'ind', None)
        if q is p or ind is None or not q.actif or q.etat != 'ok' or q.role in ('videur', 'flic', 'gerant', 'barman', 'dj'):
            continue
        if filtre.get('arch') and ind.get('arch') not in filtre['arch']:
            continue
        if filtre.get('sexe') and ind.get('sexe') != filtre['sexe']:
            continue
        d = abs(q.x - p.x) + abs(q.z - p.z)
        if d > filtre.get('dist', 40):
            continue
        autres.append((d, q))
    if not autres:
        G.dialogues.dire_et_fermer(p, texte("Bon, il est parti fumer. Une autre fois, {toi}.", C), 3)
        return
    autres.sort(key=lambda x: x[0])
    q = autres[0][1]
    q.ind['presente_par'] = C['ind'].get('prenom')
    q.ind['relation'] = max(q.ind.get('relation', 0), C['ind'].get('relation', 0) - 1)
    # il vient vers toi
    j = G.joueur
    q.x, q.z = j.x + rng.uniform(-1.2, 1.2), j.z + rng.uniform(.9, 1.4)
    q.corps.placer((q.x, 0, q.z), 0)
    p.dire(rng.choice(["Hé %s ! Viens voir, je te présente quelqu'un !", "%s ! Viens, il est trop marrant lui."])
           % q.ind.get('prenom', ''), 2.5)
    G.combat.madness(15, 'Se faire présenter à %s' % q.ind.get('prenom', 'quelqu\'un'))

    def suite():
        ok = ouvrir(q, force=sc_force) if sc_force else ouvrir(q)
        if not ok:
            G.dialogues.parler(q)
    G.invoke(suite, delay=.9)


def discuter(p):
    """point d'entrée depuis le menu de dialogue."""
    if not ouvrir(p):
        return False
    return True
