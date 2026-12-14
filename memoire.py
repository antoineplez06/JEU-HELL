# -*- coding: utf-8 -*-
"""
LES GENS SE SOUVIENNENT DE TOI (V20).
- Pendant la nuit, on note ce que tu fais avec qui : parler, offrir un verre, danser, un bisou (ou un râteau),
  une insulte, une bagarre gagnée ou perdue, quelqu'un que tu mets K.O....
- À la fin de la nuit, les gens qui comptent (jusqu'à 10, les plus récents d'abord) sont gardés dans la sauvegarde.
- Les nuits suivantes : ceux de la rue sont toujours là (c'est ton quartier) et ceux de la boîte reviennent danser.
  Ils te reconnaissent quand tu passes près d'eux, avec une phrase selon ce qui s'est passé, et leur relation avec
  toi repart de là où elle en était.
- Le personnel aussi : Momo le videur (sorti par lui ou frappé : pas d'entrée avant 0 h 30 ; le café : il t'adore),
  Rachid du Pakpak (pipi, vol, coup : il te surveille), Marl (tu as bu à sa 6 L : vous êtes potes pour la vie).
"""
import math
import random

G = None
rng = random.Random()
STAFF = ('videur', 'flic', 'gerant', 'barman', 'dj', 'joueur')
MEM = dict(gens=[], videur={}, gerant={}, marl={})
LIENS = {}
NUIT = dict(n=1, staff=dict(videur=set(), gerant=set(), marl=set()), salues=set(), t=0.0, pak_vu=False,
            marl_vu=False, souv=[])
# (bout du nom de l'action, mot-clé, poids)
TAGS = [('Bisou refusé', 'bisou_refuse', 1), ('Râteau', 'rateau', 1), ('Câlin refusé', 'calin_refuse', 1),
        ('Câlin à un inconnu', 'calin', 2), ('Insulter un inconnu', 'insulte', 3),
        ('Gagner une bagarre', 'bagarre_gagnee', 4), ('Se faire mettre K.O.', 'ko_subi', 3),
        ('Raconter sa vie', 'discute', 1), ('Philosophie de comptoir', 'discute', 1),
        ('Se faire présenter', 'presente', 1), ('Chanter pour un inconnu', 'chante', 2)]
POIDS = {'bisou': 4, 'verre': 3, 'danse': 3, 'ko_donne': 4, 'parle': 1}


def preparer(stats):
    """au tout début (avant la création du monde) : la mémoire de la sauvegarde."""
    m = (stats or {}).get('memoire') or {}
    MEM['gens'] = [r for r in (m.get('gens') or []) if isinstance(r, dict) and r.get('L')]
    for k in ('videur', 'gerant', 'marl'):
        MEM[k] = m.get(k) or {}
    NUIT['n'] = int((stats or {}).get('soirees', 0) or 0) + 1


def init(g):
    global G
    G = g
    for p in getattr(G, 'NPCS', []):
        if getattr(p, 'souvenir', None) is None and _ok(p):
            r = _par_cle().get(cle(p))
            if r is not None:
                attacher(p, r)
    for p in getattr(G, 'NPCS', []):
        if getattr(p, 'souvenir', None) is not None and p not in [x for x, _ in NUIT['souv']]:
            attacher(p, p.souvenir)
    V = G.dialogues.ETAT['videur']
    vt = set(MEM['videur'].get('tags') or [])
    if MEM['videur'].get('nuit') == NUIT['n'] - 1:
        if vt & {'frappe', 'ejecte'}:
            V['banni_nuit'] = True
            V['humeur'] -= 1
        if 'cafe' in vt:
            V['humeur'] += 2
            V['cafe_souvenir'] = True


# ------------------------------------------------------------------ outils
def cle(p):
    """qui c'est : rôle, prénom, archétype, sexe et 3 couleurs du look (deux « Léa étudiantes » ne se mélangent pas)."""
    ind = getattr(p, 'ind', None) or {}
    L = getattr(p, 'L', None) or ind.get('L') or {}
    return '%s:%s:%s:%s:%s:%s:%s' % (getattr(p, 'role_orig', p.role), ind.get('prenom', '?'), ind.get('arch', '?'),
                                     ind.get('sexe', '?'), L.get('haut', ''), L.get('peau', ''), L.get('cheveux', ''))


def _ok(p):
    if p is None or p is getattr(G, 'joueur', None):
        return False
    ind = getattr(p, 'ind', None)
    if not ind or not ind.get('prenom') or getattr(p, 'role', '') in STAFF:
        return False
    try:
        if p is G.club.MARL['p']:
            return False
    except Exception:
        pass
    return True


def _par_cle():
    return {r.get('cle'): r for r in MEM['gens']}


def ser_L(L):
    out = {}
    for k, v in L.items():
        if isinstance(v, (set, frozenset)):
            out[k] = {'__set__': sorted(str(x) for x in v)}
        elif isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v
        elif isinstance(v, (list, tuple)):
            out[k] = list(v)
    return out


def deser_L(d):
    L = {}
    for k, v in (d or {}).items():
        L[k] = set(v['__set__']) if isinstance(v, dict) and '__set__' in v else v
    return L


def danseurs(n=3):
    """les gens de la boîte dont tu te souviens (ils reviennent danser)."""
    return [r for r in MEM['gens'] if r.get('role') == 'danseur'][:n]


def ind_de(r, gens, rr):
    """un individu complet refait à partir du souvenir (même tête, même prénom)."""
    ind = gens.generer(rr, r.get('arch') if r.get('arch') in gens.ARCH else None, prenom=r.get('prenom'),
                       sexe=r.get('sexe'))
    ind['L'] = deser_L(r['L'])
    ind['L']['_acc14'] = True
    if r.get('taille'):
        ind['taille'] = float(r['taille'])
    if r.get('traits'):
        ind['traits'] = list(r['traits'])
    return ind


def attacher(p, r):
    p.souvenir = r
    ind = p.ind
    ind['relation'] = max(-3, min(3, int(r.get('relation', 0))))
    if r.get('crush'):
        ind['crush'] = int(r['crush'])
    NUIT['souv'].append((p, r))


# ------------------------------------------------------------------ pendant la nuit
def lien(p, tag, poids=None):
    if not _ok(p) or G.nuit.NUIT['fin'] is not None:
        return
    d = LIENS.setdefault(id(p), dict(p=p, tags={}))
    d['tags'][tag] = d['tags'].get(tag, 0) + 1


def parle(p):
    lien(p, 'parle')


def noter(label, pts):
    if not label:
        return
    st = NUIT['staff']
    if label.startswith('Se faire sortir de la boîte'):
        st['videur'].add('ejecte')
    elif label == 'Frapper le videur':
        st['videur'].add('frappe')
    elif label.startswith('Soudoyer le videur'):
        st['videur'].add('cafe')
    elif label in ('Pisser dans le Pakpak', 'Frapper le gérant') or label.startswith("Vol à l'") or \
            label.startswith('Partir sans payer') or (label.startswith('Voler ') and G.JS.get('in_pak')):
        st['gerant'].add('mefiant')
    elif label.startswith('Boire à la 6 L'):
        st['marl'].add('pote')
    if label == 'Bisou':
        tag = 'bisou'
    else:
        tag = next((t for s, t, _ in TAGS if label.startswith(s)), None)
    if tag is None:
        return
    p = None
    if tag in ('bagarre_gagnee', 'ko_subi'):
        try:
            p = G.combat.BAGARRES[0][0] if G.combat.BAGARRES else None
        except Exception:
            p = None
    if p is None:
        p = G.dialogues.ETAT.get('avec')
    lien(p, tag)


def maj(dt):
    NUIT['t'] += dt
    if NUIT['t'] < .3 or not G.game.get('started'):
        return
    NUIT['t'] = 0.0
    j = G.joueur
    if getattr(G.UI, 'ouvert', False):
        return
    for p, r in NUIT['souv']:
        if id(p) in NUIT['salues'] or not p.actif or p.etat != 'ok' or not getattr(p.rig, 'visible', True):
            continue
        if math.hypot(p.x - j.x, p.z - j.z) < 3.2:
            NUIT['salues'].add(id(p))
            txt, col = salut(r)
            p.dire(txt, 4.5, col)
            G.nuit.rencontre(p)
            break
    # Rachid se méfie
    gt = set(MEM['gerant'].get('tags') or [])
    if not NUIT['pak_vu'] and G.JS.get('in_pak') and 'mefiant' in gt and NUIT['n'] - MEM['gerant'].get('nuit', -9) <= 2:
        NUIT['pak_vu'] = True
        try:
            G.gerant.dire(rng.choice(["Toi... Je t'ai à l'œil ce soir.", "Encore toi ? Les mains où je les vois.",
                                      "Je me souviens de toi. Les caméras aussi."]), 4.0, '#ff8a3d')
            G.magasin.GS['susp'] = max(G.magasin.GS['susp'], .35)
        except Exception:
            pass
    # Marl, ton pote de la 6 L
    if not NUIT['marl_vu'] and 'pote' in set(MEM['marl'].get('tags') or []):
        try:
            m = G.club.MARL['p']
            if m is not None and math.hypot(m.x - j.x, m.z - j.z) < 4.0:
                NUIT['marl_vu'] = True
                m.dire(rng.choice(["MON POTE DE LA 6 L ! Viens là, assieds-toi !",
                                   "Ah ! Le seul qui a su boire à ma grosse ! Bienvenue au carré !"]), 4.5, '#ffd166')
        except Exception:
            pass


def quand(r):
    if r.get('nuit') == NUIT['n'] - 1:
        return 'hier soir'
    return '%s soir' % r.get('jour', "l'autre")


def salut(r):
    t = set(r.get('tags') or [])
    q = quand(r)
    rel = r.get('relation', 0)
    de_q = ("d'" + q) if q[:1] in 'aeiouhé' else ('de ' + q)
    if 'bisou' in t:
        return "Tiens, tiens... Le bisou %s, et même pas un message ?" % de_q, '#ff9ad5'
    if t & {'ko_donne', 'bagarre_gagnee'}:
        return "Toi ! Tu m'as mis par terre %s. Je t'ai pas oublié." % q, '#ff6b6b'
    if 'insulte' in t:
        return "C'est toi qui m'as insulté %s. Passe ton chemin." % q, '#ff6b6b'
    if 'ko_subi' in t:
        return "Ah, c'est toi ! Ça va la mâchoire depuis %s ?" % q, '#ffd166'
    if 'danse' in t:
        return "Mon binôme de danse %s ! On remet ça ?" % de_q, '#7dffb0'
    if 'verre' in t:
        return "Eh, c'est toi qui m'as payé un verre %s ! Trop gentil." % q, '#7dffb0'
    if t & {'rateau', 'bisou_refuse', 'calin_refuse'}:
        return "Ah... toi. Encore. C'est toujours non.", '#c8bfae'
    if rel >= 1:
        return "Eh ! On s'est parlé %s ! Ça va depuis ?" % q, '#7dffb0'
    if rel <= -1:
        return "Oh non, pas toi... Pas encore.", '#c8bfae'
    return "Toi, je t'ai déjà vu quelque part. %s, non ?" % q.capitalize(), '#f6e9cf'


# ------------------------------------------------------------------ fin de la nuit
def fin_de_nuit(b):
    """garde dans la sauvegarde les gens qui comptent. Renvoie les nouveaux souvenirs de la nuit."""
    n = b.get('n', NUIT['n'])
    jour = b.get('jour', '')
    anciens = _par_cle()
    nouveaux = []
    for d in LIENS.values():
        p = d['p']
        if not _ok(p):
            continue
        ind = p.ind
        tags = dict(d['tags'])
        score = sum(POIDS.get(k, next((w for _, t, w in TAGS if t == k), 1)) * v for k, v in tags.items())
        rel = int(ind.get('relation', 0))
        score += abs(rel)
        k = cle(p)
        ancien = anciens.get(k)
        if score < 3 and ancien is None:
            continue
        tous = sorted(set(tags) | set((ancien or {}).get('tags') or []) - {'parle'})
        if not tous and abs(rel) < 2:
            continue
        r = dict(cle=k, role=getattr(p, 'role_orig', p.role), prenom=ind.get('prenom'), arch=ind.get('arch'),
                 sexe=ind.get('sexe'), taille=round(float(getattr(p, 'taille', ind.get('taille', 1.0)) or 1.0), 3),
                 L=ser_L(getattr(p, 'L', None) or ind.get('L') or {}), traits=list(ind.get('traits') or [])[:4],
                 relation=max(-3, min(3, rel)), crush=int(ind.get('crush', 0) or 0), tags=tous, nuit=n, jour=jour,
                 score=score)
        anciens[k] = r
        nouveaux.append(r)
    gens = [r for r in anciens.values() if n - int(r.get('nuit', 0)) <= 6]
    gens.sort(key=lambda r: (-int(r.get('nuit', 0)), -float(r.get('score', 0))))
    MEM['gens'] = gens[:10]
    st = NUIT['staff']
    if G.JS.get('allowed'):
        st['videur'].add('entre')
    MEM['videur'] = dict(tags=sorted(st['videur']), nuit=n)
    if st['gerant']:
        MEM['gerant'] = dict(tags=sorted(st['gerant']), nuit=n)
    if st['marl'] or MEM['marl']:
        MEM['marl'] = dict(tags=sorted(st['marl'] | set(MEM['marl'].get('tags') or [])), nuit=n)
    try:
        G.sauvegarde.STATS['memoire'] = dict(gens=MEM['gens'], videur=MEM['videur'], gerant=MEM['gerant'],
                                             marl=MEM['marl'])
    except Exception:
        pass
    nouveaux.sort(key=lambda r: -r['score'])
    return nouveaux


def resume_souvenir(r):
    t = set(r.get('tags') or [])
    for k, mot in (('bisou', 'bisou'), ('bagarre_gagnee', 'bagarre'), ('ko_donne', 'K.O.'), ('ko_subi', 'bagarre'),
                   ('insulte', 'insulte'), ('danse', 'danse'), ('verre', 'verre offert'), ('rateau', 'râteau'),
                   ('bisou_refuse', 'râteau')):
        if k in t:
            return mot
    return 'amitié' if r.get('relation', 0) >= 1 else ('froid' if r.get('relation', 0) <= -1 else 'discussion')
