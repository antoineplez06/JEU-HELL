# -*- coding: utf-8 -*-
"""
PAROLE (V29) - qui parle, quand, et comment on l'entend.

Avant, chaque bulle lançait sa voix tout de suite : tout le monde parlait en même temps, au même volume, et la
réponse du PNJ partait pendant que notre perso parlait encore. Les règles viennent maintenant de ce qui se fait
dans les jeux et de ce qu'on sait des vraies conversations :

- TOUR DE PAROLE : une seule personne parle à la fois dans une conversation. L'autre attend la fin de la
  réplique, puis répond après un petit blanc (entre humains, environ 200 ms ; ici 0,3 à 0,45 s, plus posé).
  Quand on choisit une réplique dans un dialogue, notre perso la dit d'abord ; le PNJ répond ensuite.
- LE TEXTE SUIT LA VOIX : le texte s'écrit au rythme du son (machine à écrire calée sur la durée de la voix).
  Une voix qui arrive trop tard n'est pas jouée : on n'entend jamais une phrase après qu'elle a été affichée.
  Les choix du dialogue arrivent quand le PNJ a fini (Espace ou clic pour aller plus vite).
- DISTANCE : volume en 1/distance au-delà de 1,2 m (la distance d'une conversation), comme le son réel (-6 dB à
  chaque fois qu'on double la distance), jusqu'au silence vers 15 m ; quelqu'un qui parle dos à nous s'entend un
  peu moins ; à travers les murs de la boîte, presque plus. La voix vient de la gauche ou de la droite.
- BAVARDAGES : « loi des deux et demi » des monteurs son : au-delà de deux voix en même temps, on ne comprend
  plus rien. Donc 2 voix d'ambiance au plus, la plus proche d'abord, 0,9 s entre deux départs, 6 s de repos par
  personne. Pendant un dialogue, les bavardages et la musique baissent (ducking) et ceux de loin se taisent.
- DANS UN GROUPE, un seul parle à la fois ; les autres le regardent, et répondent quand il a fini.
- UN PNJ À QUI ON PARLE S'ARRÊTE, se tourne vers nous, et reste encore un peu après la fin (puis repart).
- LA BOUCHE suit le volume de la voix (lip sync au volume) ; sans voix, elle bouge pendant que le texte s'écrit.
"""
import math
from ursina import destroy

G = None
GAP = (.3, .45)                 # blanc entre deux tours de parole
GAP_MEME = .35                  # entre deux phrases de la même personne
CPS = 52.0                      # caractères par seconde sans voix
ATTENTE_VOIX = {'conv': 2.6, 'proche': .9, 'ambiance': .45}
ATTENTE_SUITE = 2.5             # V29b : au plus 2,5 s de silence entre deux phrases d'une réplique
PAUSE_PHRASE = .14              # le petit blanc naturel entre deux phrases
MAX_AMBIANCE = 2
ECART_AMBIANCE = .9
REPOS = 6.0
REF, MAXD = 1.2, 15.0
BASE = {'conv': 1.0, 'proche': .95, 'ambiance': .8}
PRIO = {'conv': 0, 'proche': 1, 'ambiance': 3}

LIGNES = []                     # répliques en train d'être dites (une par perso)
FILE = []                       # répliques qui attendent leur tour
ETAT = dict(t=0.0, dern_amb=-9.0, duck=0.0, part_t=-99.0, fin={}, rng=None, pre_t=0.0)


def init(g):
    global G
    G = g
    import random
    ETAT['rng'] = random.Random(29)


class Ligne:
    __slots__ = ('p', 'texte', 'dur', 'col', 'cat', 'cible', 'fin_cb', 'tk', 'etat', 't_cree', 't_debut', 't_parle',
                 't_fin', 'snd', 'duree', 'env', 'apres', 'max_attente', 'n_vis', 'bul', 'nodes', 'rev', 'cb_fait',
                 'sans_voix', 'vol', 'geste', 'mx', 'tot_v', 'm_t0', 'm_dur', 'fait_v', 'm_att', 'spc', 'v_fin')

    def __init__(s, p, texte, dur, col, cat, cible, fin_cb):
        s.p, s.texte, s.dur, s.col, s.cat, s.cible, s.fin_cb = p, texte, dur, col, cat, cible, fin_cb
        s.tk = None
        s.etat = 'file'
        s.t_cree = ETAT['t']
        s.t_debut = s.t_parle = s.t_fin = 0.0
        s.snd = None
        s.duree = 0.0
        s.env = None
        s.apres = []
        s.max_attente = 30.0
        s.n_vis = -1
        s.bul = None
        s.nodes = None
        s.rev = 1.0
        s.cb_fait = False
        s.sans_voix = False
        s.vol = 0.0
        s.geste = None
        s.mx = [1]                  # V29b : la réplique en morceaux (phrases) : leurs longueurs
        s.tot_v = 1
        s.m_t0 = s.m_dur = 0.0      # le morceau en cours : départ, durée
        s.fait_v = 0                # lettres déjà dites (morceaux finis)
        s.m_att = None              # depuis quand on attend le morceau suivant
        s.spc = .07                 # secondes par lettre (mesuré sur le premier morceau)
        s.v_fin = False             # la voix a fini (tous les morceaux)


# ------------------------------------------------------------------ qui est qui
def dialogue_ouvert():
    ui = getattr(G, 'UI', None)
    return ui is not None and ui.ouvert and getattr(ui, 'page', '') == 'dialogue'


def partenaire():
    """la personne avec qui on parle (fenêtre de dialogue ouverte, ou fermée il y a moins de 5 s)."""
    a = G.dialogues.ETAT.get('avec')
    if a is None:
        return None
    if dialogue_ouvert() or ETAT['t'] - ETAT['part_t'] < 5.0:
        return a
    return None


def _dist(p):
    j = G.joueur
    return math.hypot(p.x - j.x, p.z - j.z)


def categorie(p):
    if p is G.joueur or p is partenaire():
        return 'conv'
    return 'proche' if _dist(p) < 3.5 else 'ambiance'


def _groupe(p):
    g = getattr(p, 'groupe', None)
    if g is None or getattr(p, 'role', '') != 'groupe':
        return None
    return g


def parle(p):
    """vrai si p est en train de dire quelque chose (ou attend son tour pour le dire)."""
    return any(l.p is p for l in LIGNES) or any(l.p is p for l in FILE)


def locuteur_groupe(g):
    """celui du groupe g qui parle en ce moment (les autres le regardent)."""
    for l in LIGNES:
        if l.etat == 'parle' and _groupe(l.p) == g:
            return l.p
    return None


# ------------------------------------------------------------------ dire
def dire(p, texte, dur=3.0, col='#ffffff', cible=None, fin_cb=None, geste=None):
    """p dit texte : bulle (ou fenêtre de dialogue si cible), voix, au bon moment.
    geste=(nom, durée) : le geste part avec la phrase (un geste précède ou accompagne la parole, jamais après)."""
    now = ETAT['t']
    for l in LIGNES + FILE:          # même phrase à l'instant (choix du dialogue + code qui la redit) : une fois
        if l.p is p and l.texte == texte and now - l.t_cree < 1.5 and cible is None:
            if col != '#ffffff':
                l.col = col
            return l
    cat = categorie(p)
    l = Ligne(p, texte, dur, col, cat, cible, fin_cb)
    l.geste = geste
    j = G.joueur
    if cat == 'conv':
        autre = partenaire() if p is j else j
        l.apres = [q for q in (p, autre) if q is not None]
    else:
        g = _groupe(p)
        l.apres = [p]
        if cat == 'proche':
            l.apres.append(j)                # tout près de nous : il attend qu'on ait fini de parler
            l.max_attente = 2.5
        if g is not None:
            grs = getattr(G.gens, 'GROUPES', [])
            if 0 <= g < len(grs):
                l.apres += [q for q in grs[g].get('membres', []) if q is not p]
            l.max_attente = 3.0              # une réaction qui arrive trop tard n'a plus de sens
        else:
            # bavardage : si la personne parlait déjà, la nouvelle phrase remplace l'ancienne
            for o in [o for o in LIGNES if o.p is p and o.cat != 'conv' and o.cible is None]:
                _finir(o, couper=True)
            FILE[:] = [o for o in FILE if not (o.p is p and o.cat != 'conv')]
            l.max_attente = 2.0
    l.tk = G.voix.demander(p, texte, PRIO[cat])        # on la fabrique tout de suite, même si elle attend son tour
    if cible is not None:
        l.nodes = _noeuds(cible)
        _montrer(l, 0, attente=True)                   # la fenêtre s'ouvre : « … » le temps que ce soit son tour
    FILE.append(l)
    _avancer_file()
    return l


def _bloque(l):
    """(bloquée ?, heure de départ possible) : attend que les autres aient fini, puis le petit blanc."""
    t_ok = 0.0
    for q in l.apres:
        for o in LIGNES:
            if o.p is q:
                return True, 0.0
        for o in FILE:
            if o is l:
                break
            if o.p is q:
                return True, 0.0
        f = ETAT['fin'].get(id(q))
        if f is not None:
            gap = GAP_MEME if q is l.p else ETAT['rng'].uniform(*GAP)
            t_ok = max(t_ok, f + gap)
    return False, t_ok


def _avancer_file():
    now = ETAT['t']
    for l in list(FILE):
        if (l.cible is not None and not _cible_vivante(l)) or now - l.t_cree > l.max_attente:
            FILE.remove(l)
            if l.fin_cb and not l.cb_fait:
                l.cb_fait = True
                l.fin_cb()
            continue
        b, t_ok = _bloque(l)
        if b:
            continue
        if now + 1e-6 < t_ok:
            continue
        FILE.remove(l)
        _lancer(l)


# ------------------------------------------------------------------ texte qui s'écrit
def _noeuds(t):
    try:
        return [(tn, tn.node().getText()) for tn in t.text_nodes]
    except Exception:
        return []


def _montrer(l, n, attente=False):
    """affiche les n premiers caractères (le cadre de la bulle garde sa taille : rien ne saute)."""
    if l.nodes is None:
        return
    if n == l.n_vis and not attente:
        return
    l.n_vis = n
    try:
        reste = n
        for i, (tn, full) in enumerate(l.nodes):
            if attente:
                tn.node().setText('…' if i == 0 else '')
                continue
            k = max(0, min(len(full), reste))
            tn.node().setText(full[:k])
            reste -= len(full)
    except Exception:
        l.nodes = None


def _total(l):
    return sum(len(f) for _, f in l.nodes) if l.nodes else len(l.texte)


def _cible_vivante(l):
    if l.cible is None:
        return l.bul is not None and l.p.bul is l.bul
    ui = G.UI
    return dialogue_ouvert() and getattr(ui, '_dlg_txt', None) is l.cible


# ------------------------------------------------------------------ une réplique commence, vit, finit
def _lancer(l):
    p = l.p
    for o in [o for o in LIGNES if o.p is p]:
        _finir(o, couper=True)
    l.t_debut = ETAT['t']
    if l.cible is None:
        if p.bul:
            destroy(p.bul)
        p.bul = G.bulle(l.texte, l.col)
        p.btime = 999.0
        l.bul = p.bul
        l.nodes = _noeuds(p.bul)
    elif l.nodes is None:
        l.nodes = _noeuds(l.cible)        # (déjà lu à l'ouverture de la fenêtre, avant d'y mettre « … »)
    st = G.voix.etat(l.tk) if l.tk is not None else 'echec'
    if st == 'echec':
        _parler(l, None)
    else:
        l.etat = 'voix'
        _montrer(l, 0, attente=True)
    LIGNES.append(l)
    try:
        G.expressions.sur_dire(p, l.texte)
    except Exception:
        pass
    if p is not G.joueur and l.cat in ('conv', 'proche') and getattr(p, 'role', '') == 'passant':
        p.conv_t = max(getattr(p, 'conv_t', 0.0), 1.0)      # il s'arrête pour nous parler


def _voix_permise(l):
    if l.cat == 'conv':
        return True
    p = l.p
    d = _dist(p)
    if dialogue_ouvert() and d > 5.0:
        return False                    # on parle avec quelqu'un : ceux de loin se taisent
    # loi des deux et demi : au-delà de 2 voix de PNJ en même temps, on ne comprend plus rien
    autres = [o for o in LIGNES if o.snd is not None and o.p is not G.joueur]
    if len(autres) >= MAX_AMBIANCE:
        return False
    if l.cat == 'proche':
        return d < 6.0
    now = ETAT['t']
    n = sum(1 for o in autres if o.cat == 'ambiance')
    if n >= MAX_AMBIANCE or now - ETAT['dern_amb'] < ECART_AMBIANCE:
        return False
    if now - getattr(p, '_voix_amb_t', -99.0) < REPOS:
        return False
    return gain(p, 'ambiance') > .05


def _txt_morceau(l):
    tk = l.tk
    try:
        if isinstance(tk, dict) and 'morceaux' in tk:
            return tk['morceaux'][tk['i']]['texte']
    except Exception:
        pass
    return l.texte


def _lier_bouche(l, now, texte=None, duree=None):
    """V30 : la bouche du perso va articuler ce morceau (lip sync, expressions.py / levres.py)."""
    env = l.env
    ref = 1.0
    if env is not None and len(env) > 4:
        try:
            import numpy as np
            ref = max(.2, float(np.percentile(env, 90)))
        except Exception:
            pass
    if str(l.texte).startswith('*'):
        l.p._parole = None
        return
    l.p._parole = (texte if texte is not None else _txt_morceau(l), now, duree if duree is not None else l.m_dur,
                   env, ref)


def _parler(l, son):
    """la réplique démarre vraiment (avec sa voix si son, sinon le texte seul)."""
    now = ETAT['t']
    l.etat = 'parle'
    l.t_parle = now
    n = _total(l)
    if son is not None:
        l.snd, l.m_dur, l.env = son
        l.m_t0 = now
        l.mx = G.voix.longueurs(l.tk) or [max(1, len(l.texte))]
        l.tot_v = max(1, sum(l.mx))
        l.spc = l.m_dur / max(1, l.mx[0])
        l.duree = l.m_dur + sum(l.mx[1:]) * l.spc + PAUSE_PHRASE * (len(l.mx) - 1)     # estimation
        l.rev = max(.3, l.duree * .92 - .1)
        if l.cat == 'ambiance':
            ETAT['dern_amb'] = now
            l.p._voix_amb_t = now
        _placer(l, 0.0)
        l.snd.play()
        _lier_bouche(l, now)
    else:
        l.sans_voix = True
        l.rev = max(.25, n / CPS)
        l.env = None
        _lier_bouche(l, now, l.texte, max(.4, l.rev))
        # sans voix, on laisse le temps de lire avant que l'autre réponde
        l.duree = l.rev + (.35 + n * .012 if l.cat == 'conv' else .2)
    l.t_fin = now + l.duree
    _montrer(l, 0)
    p = l.p
    if l.geste and p.etat == 'ok':
        p.geste, p.gt, p.geste_dur = l.geste[0], 0.0, l.geste[1]
    elif p is not G.joueur and l.cat in ('conv', 'proche') and p.etat == 'ok' and p.geste is None:
        p.geste, p.gt, p.geste_dur = 'parle', 0.0, max(1.2, min(3.5, l.duree))


def _mi(l):
    tk = l.tk
    return tk.get('i', 0) if isinstance(tk, dict) else 0


def _morceau_suivant(l, now):
    """V29b : la phrase en cours est finie. On enchaîne la suivante dès qu'elle est prête (après un petit blanc) ;
    si elle tarde trop, la fin de la réplique s'écrit sans voix (on n'entend jamais une phrase après coup)."""
    if l.m_att is None:
        l.fait_v += l.mx[min(len(l.mx) - 1, _mi(l))]
        l.m_att = now
        if not G.voix.suivant(l.tk):
            l.v_fin = True
            l.snd = None
            return
    st = G.voix.etat(l.tk)
    if st == 'ok' and now - l.m_att >= PAUSE_PHRASE:
        son = G.voix.ouvrir_son(l.tk) if (l.cat == 'conv' or _voix_permise_suite(l)) else None
        if son is not None:
            l.snd, l.m_dur, l.env = son
            l.m_t0 = now
            l.m_att = None
            _placer(l, 0.0)
            l.snd.play()
            _lier_bouche(l, now)
            return
        st = 'echec'
    if st == 'echec' or now - l.m_att > ATTENTE_SUITE:
        _sans_voix_suite(l, now)


def _voix_permise_suite(l):
    return gain(l.p, l.cat) > .03


def _sans_voix_suite(l, now):
    """la voix s'arrête là : le reste du texte s'écrit au rythme de lecture."""
    n = _total(l)
    deja = max(0, l.n_vis)
    reste = max(0, n - deja)
    l.snd = None
    l.sans_voix = True
    l.rev = max(.25, n / CPS)
    l.t_parle = now - l.rev * (deja / max(1, n))
    l.t_fin = now + reste / CPS + (.35 + n * .012 if l.cat == 'conv' else .2)
    # V30 : la bouche articule ce qui reste à écrire
    try:
        txt = str(l.texte)
        l.env = None
        _lier_bouche(l, now, txt[min(len(txt), deja):] if deja < len(txt) else txt[-20:], max(.3, reste / CPS))
    except Exception:
        l.p._parole = None


def _finir(l, couper=False):
    if l in LIGNES:
        LIGNES.remove(l)
    now = ETAT['t']
    if l.snd is not None:
        if couper:
            G.son.fondu(l.snd, .12) if hasattr(G.son, 'fondu') else l.snd.stop()
        l.snd = None
    if couper and l.tk is not None and not l.v_fin:
        try:
            G.voix.annuler(l.tk)                   # V29b : ses phrases pas encore faites ne servent plus
        except Exception:
            pass
    if l.nodes is not None and _cible_vivante(l):
        _montrer(l, 10 ** 6)
    if l.fin_cb and not l.cb_fait:
        l.cb_fait = True
        try:
            l.fin_cb()
        except Exception:
            pass
    p = l.p
    p._bouche = None
    p._parole = None
    ETAT['fin'][id(p)] = now
    if l.cible is None and l.bul is not None and p.bul is l.bul:
        # la bulle reste un peu, le temps de finir de lire (et au moins la durée demandée)
        p.btime = .5 if couper else max(1.0, min(2.5, .6 + len(l.texte) * .02), l.dur - (now - l.t_debut))
    if l.cat == 'conv' and p is not G.joueur:
        p.conv_t = max(getattr(p, 'conv_t', 0.0), 1.2)


def couper(p, fenetre_seule=False):
    """p s'arrête de parler tout de suite (on l'interrompt, ou la fenêtre de dialogue se ferme)."""
    if p is None:
        return
    for l in [l for l in LIGNES if l.p is p and (l.cible is not None or not fenetre_seule)]:
        _finir(l, couper=True)
    FILE[:] = [l for l in FILE if not (l.p is p and (l.cible is not None or not fenetre_seule))]


def passer():
    """Espace / clic pendant que le PNJ parle : tout le texte s'affiche et les choix arrivent (la voix continue).
    Si c'est encore notre perso qui parle, il s'arrête et le PNJ enchaîne."""
    for l in FILE:
        if l.cible is not None:
            couper(G.joueur)
            ETAT['fin'][id(G.joueur)] = ETAT['t'] - 1.0
            _avancer_file()
            return True
    for l in LIGNES:
        if l.cible is not None and l.etat == 'voix':
            _parler(l, None)
        if l.cible is not None and l.etat == 'parle':
            l.rev = 1e-3
            l.t_parle = ETAT['t'] - 1.0
            _montrer(l, 10 ** 6)
            if l.fin_cb and not l.cb_fait:
                l.cb_fait = True
                l.fin_cb()
            return True
    return False


VERBES = {'discuter', 'partir', 'lui', "l'insulter", "l'embrasser", 'demander', 'draguer', 'philosopher',
          'détourner', 'continuer', 'laisse', 'laisser', 'rendre', 'offrir', 'payer', 'prendre', 'donner', 'entrer',
          'retourner', 'partir.', 'fuir', 'ignorer', 'refuser', 'accepter', 'acheter', 'goûter', 'boire', 'fumer',
          'montrer', 'mentir', 'attendre', 'regarder', 'repartir', 'sortir', 'tendre', 'raconter', 'réciter',
          'faire', 'aller', 'rester', 'dire', 'proposer', 'insister', 'appeler', 'voler', 'glisser', 'tenter'}


def texte_parle(label):
    """la phrase que notre perso dit en choisissant ce choix (None si c'est une action : « Partir », « *sourit* »)."""
    if not label:
        return None
    s = label.strip()
    if s.startswith('*') or '%' in s or '(' in s:
        return None
    if '«' in s and '»' in s:
        t = s[s.index('«') + 1:s.rindex('»')].strip()
        return t or None
    if s.endswith(('!', '?', '...', '…', '.')) and len(s) < 70:
        w = s.split()[0].lower().strip(',.!?…')
        return None if w in VERBES else s
    return None


def choix_joueur(label):
    """on a cliqué un choix du dialogue : le PNJ se tait (on lui coupe la parole) et notre perso dit sa phrase."""
    a = partenaire()
    couper(a, fenetre_seule=True)
    t = texte_parle(label)
    if t:
        G.joueur.dire(t, 2.6)


def en_attente_fenetre():
    """vrai tant que la réplique de la fenêtre de dialogue n'a pas fini de s'écrire (choix pas encore là)."""
    return any(l.cible is not None and not l.cb_fait for l in LIGNES + FILE)


def reaction_foule(x, z, rayon, lignes, col='#ffffff', geste=None, n_voix=2, proba=1.0, filtre=None, dur=2.2):
    """V29 : une foule réagit à quelque chose (on vomit, on pisse, on tombe...). Avant, TOUT LE MONDE parlait en
    même temps. Maintenant les 2 plus proches le disent (chacun son tour si c'est un groupe), les autres réagissent
    seulement avec le corps : ils s'arrêtent, regardent, font le geste. Renvoie le nombre de témoins."""
    rng = ETAT['rng']
    gens_ = []
    for q in G.NPCS:
        if q is G.joueur or not q.actif or q.etat != 'ok' or q.role in ('danseur', 'dj'):
            continue
        if filtre is not None and not filtre(q):
            continue
        d = math.hypot(q.x - x, q.z - z)
        if d < rayon:
            gens_.append((d, q))
    gens_.sort(key=lambda e: e[0])
    parle_ = 0
    for d, q in gens_:
        if parle_ < n_voix and rng.random() < proba:
            parle_ += 1
            q.dire(rng.choice(lignes), dur, col, geste=(geste, 1.6) if geste else None)
        elif geste and rng.random() < .7:
            q.geste, q.gt, q.geste_dur = geste, -rng.uniform(0.0, .4), 1.5      # pas tous au même instant
        if getattr(q, 'role', '') == 'passant':
            q.conv_t = max(getattr(q, 'conv_t', 0.0), 1.4)      # il s'arrête pour regarder
    return len(gens_)


# ------------------------------------------------------------------ son : où, combien fort
def _dedans(x, z):
    D = G.D.DATA
    for k in ('CLUB', 'PAK'):
        r = D.get(k)
        if r and r[0] <= x <= r[1] and r[2] <= z <= r[3]:
            return k
    return None


def gain(p, cat):
    j = G.joueur
    if p is j:
        return 1.0
    d = math.hypot(p.x - j.x, p.z - j.z)
    if d >= MAXD:
        return 0.0
    g = REF / max(REF, d)
    k = max(0.0, min(1.0, (d - MAXD * .5) / (MAXD * .5)))
    g *= 1.0 - k * k * (3 - 2 * k)
    a = math.radians(getattr(p, 'yaw', 0.0))
    c = ((j.x - p.x) * math.sin(a) + (j.z - p.z) * math.cos(a)) / max(d, 1e-3)
    g *= .72 + .28 * (.5 + .5 * c)                    # on entend mieux quelqu'un qui parle vers nous
    if _dedans(p.x, p.z) != _dedans(j.x, j.z):
        g *= .12                                       # les murs
    return g


def _placer(l, dt):
    p = l.p
    g = gain(p, l.cat) * BASE[l.cat]
    if l.cat != 'conv':
        g *= 1.0 - .65 * ETAT['duck']
    v = g * float(G.CFG.get('volume_voix', .8))
    l.vol = v if dt <= 0 else l.vol + (v - l.vol) * min(1.0, dt * 10.0)
    try:
        if p is G.joueur:
            l.snd.set3dAttributes(0, 1, 0, 0, 0, 0)
        else:
            G.son._place(l.snd, (p.x, 1.6 * getattr(p, 'taille', 1.0), p.z), 999.0, 9999.0)
        l.snd.setVolume(max(0.0, min(1.0, l.vol)))
    except Exception:
        pass


def _preparer_proches():
    """V29b : la personne vers qui on va (moins de 7 m, devant nous) : ce qu'elle dira si on lui parle est déjà choisi
    et sa voix fabriquée (sinon il fallait attendre 1 à 4 s que la voix soit faite, et elle arrivait trop tard)."""
    if dialogue_ouvert() or not G.voix.actif():
        return
    j = G.joueur
    a = math.radians(j.yaw)
    fx, fz = math.sin(a), math.cos(a)
    cands = []
    for q in G.NPCS:
        if not q.actif or q.etat != 'ok' or getattr(q, 'ind', None) is None or q.ind.get('accueil_pret') is not None:
            continue
        dx, dz = q.x - j.x, q.z - j.z
        d = math.hypot(dx, dz)
        if d < 7.0 and (dx * fx + dz * fz) / max(d, 1e-3) > (.2 if d < 3.0 else .55):
            cands.append((d, q))
    cands.sort(key=lambda c: c[0])
    for _, q in cands[:1]:
        G.dialogues.preparer_accueil(q)


# ------------------------------------------------------------------ chaque image
def maj(dt):
    ETAT['t'] += dt
    now = ETAT['t']
    ETAT['pre_t'] -= dt
    if ETAT['pre_t'] <= 0.0:
        ETAT['pre_t'] = .3
        try:
            _preparer_proches()
        except Exception:
            pass
    if dialogue_ouvert():
        ETAT['part_t'] = now
        a = G.dialogues.ETAT.get('avec')
        if a is not None:
            a.conv_t = max(getattr(a, 'conv_t', 0.0), 1.8)     # il reste là, tourné vers nous
    _avancer_file()
    conv_voix = False
    # les répliques qui attendent leur voix : la plus proche d'abord
    for l in sorted([l for l in LIGNES if l.etat == 'voix'], key=lambda o: _dist(o.p)):
        if not _cible_vivante(l):
            _finir(l, couper=True)
            continue
        st = G.voix.etat(l.tk)
        if st == 'ok':
            son = G.voix.ouvrir_son(l.tk) if _voix_permise(l) else None
            _parler(l, son)
        elif st == 'echec' or now - l.t_debut > ATTENTE_VOIX[l.cat]:
            _parler(l, None)              # trop tard : texte seul, la voix ne viendra plus pour cette fois
    for l in list(LIGNES):
        if l.etat != 'parle':
            continue
        if not _cible_vivante(l):
            _finir(l, couper=True)
            continue
        p = l.p
        e = now - l.t_parle
        joue = False
        if l.snd is not None:
            try:
                joue = l.snd.status() == l.snd.PLAYING
            except Exception:
                joue = False
        if not l.sans_voix and not l.v_fin and not joue and l.snd is not None:
            _morceau_suivant(l, now)                 # la phrase est finie : la suivante (ou on attend qu'elle soit prête)
            try:
                joue = l.snd is not None and l.snd.status() == l.snd.PLAYING
            except Exception:
                joue = False
        if l.sans_voix:
            k = min(1.0, e / l.rev)
        elif l.v_fin:
            k = 1.0
        else:
            dit = l.fait_v + (l.mx[min(len(l.mx) - 1, _mi(l))] * min(1.0, (now - l.m_t0) / max(.05, l.m_dur))
                              if joue else 0)
            k = min(1.0, dit / l.tot_v)
        _montrer(l, int(math.ceil(_total(l) * k)))
        if k >= 1.0 and l.fin_cb and not l.cb_fait:
            l.cb_fait = True
            l.fin_cb()
        if p is not G.joueur and l.cat != 'ambiance' and getattr(p, 'role', '') == 'passant':
            p.conv_t = max(getattr(p, 'conv_t', 0.0), .6)       # il ne repart pas au milieu de sa phrase
        if joue:
            _placer(l, dt)
            if l.cat == 'conv':
                conv_voix = True
        # la bouche
        if joue and l.env is not None:
            i = int((now - l.m_t0) * 40.0)
            v = float(l.env[i]) if 0 <= i < len(l.env) else 0.0
            p._bouche = .06 + .5 * v
            p._parle_t = .1
        elif (joue or (l.sans_voix and k < 1.0)) and not str(l.texte).startswith('*'):
            p._bouche = None
            p._parle_t = .1
        else:
            p._bouche = None
        if l.sans_voix:
            if now >= l.t_fin:
                _finir(l)
        elif l.v_fin:
            _finir(l)
    cible = 1.0 if (conv_voix or dialogue_ouvert()) else 0.0
    ETAT['duck'] += (cible - ETAT['duck']) * min(1.0, dt * (8.0 if cible > ETAT['duck'] else 1.5))
