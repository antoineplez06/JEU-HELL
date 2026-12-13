# -*- coding: utf-8 -*-
"""
MODE TEST : python nuit_en_ville.py --test [dossier] [--scenes nom1,nom2]
Prend des captures d'ecran de plusieurs scenes, verifie la physique et les reglages, puis quitte.
(ce fichier est execute a l'interieur de nuit_en_ville.py)
"""
_out = sys.argv[sys.argv.index('--test') + 1] if len(sys.argv) > sys.argv.index('--test') + 1 else '.'
if _out.startswith('--'):
    _out = '.'
mouse.locked = False
_LOG = []


def _tp(x, z, yaw=0.0):
    joueur.etat = 'ok'
    joueur.reste_mou = False
    joueur.corps.force = 1.0
    joueur.x, joueur.z, joueur.yaw = x, z, yaw
    joueur.vx = joueur.vz = 0
    joueur.corps.placer((x, 0, z), yaw)
    cam_pivot.position = Vec3(x, 1.15, z)


def _cam(yaw, pitch, dist):
    cam_state.update(yaw=yaw, pitch=pitch, dist=dist, idle=0.0)


def _keys(**k):
    for a, v in k.items():
        held_keys[a.replace('_', ' ')] = v


def s_titre():
    game['started'] = False
    UI.hud(False)
    UI.titre()


def s_rue():
    UI.fermer()
    UI.hud(True)
    game['started'] = True
    _tp(1.5, -26, 0)
    _cam(0, 16, 8)


def s_rue2():
    _tp(1.0, 8, 0)
    _cam(-30, 12, 9)


def s_route_feu():
    _tp(-1.0, 39.5, 0)
    _cam(20, 14, 10)


def s_boite_bas():
    JS['allowed'] = True
    club_door[4] = False
    maj_boites()
    _tp(-21, 22, -90)
    _cam(-110, -12, 6)


def s_pak():
    _tp(16.0, 25.5, 90)
    JS['in_pak'] = True
    _cam(80, 22, 6)


def s_pak2():
    _tp(25.0, 27.5, 90)
    _cam(130, 30, 7)


def s_vody():
    _tp(27.6, 28.2, 90)
    _cam(70, 8, 3.2)


def s_catalogue():
    r = [r for r in D.DATA['RAYONS'] if r['nom'] == 'Mur Vody'][0]
    magasin.ouvrir_rayon(r)


def s_prise():
    r = [r for r in D.DATA['RAYONS'] if r['nom'] == 'Mur Vody'][0]
    magasin.prendre(BO.PAR_KEY['vody_lemon'], r)
    _cam(160, 12, 3.5)


def s_tient():
    magasin.prendre(BO.PAR_KEY['costaude'], [r for r in D.DATA['RAYONS'] if r['nom'] == 'Frigo des bières fortes'][0])


def s_boire():
    soiree.appuyer()
    soiree.relacher()
    _cam(140, 8, 3)


def s_culsec():
    soiree.appuyer()
    soiree.ETAT['press'] = game['t'] - 1


def s_culsec_fin():
    soiree.relacher()
    _LOG.append('apres cul sec : %.2f g/L, nausee %.2f, estomac %.1f g' % (soiree.IV.bac, soiree.IV.nausee,
                                                                            soiree.IV.estomac))


def s_payer():
    _tp(17.0, 28.0, 0)
    magasin.payer()
    _cam(200, 15, 5)


def _ivre(b):
    soiree.IV.bac = b
    soiree.IV.estomac = 0
    soiree.IV.nausee = 0
    _tp(0.0, -20.0, 0)
    _cam(0, 14, 7)
    _keys(z=1)


def s_iv1():
    _ivre(0.7)


def s_iv2():
    _ivre(1.6)


def s_iv3():
    _ivre(2.6)


def s_iv4():
    _ivre(3.5)


def s_vomi():
    _keys(z=0)
    soiree.IV.bac = 1.2
    _tp(3.0, -8.0, 0)
    _cam(-80, 10, 5)
    soiree.vomir()


def s_vol():
    _keys(z=0)
    soiree.IV.bac = 0.0
    magasin.GS['etat'] = 'caisse'
    magasin.GS['t'] = 30
    _tp(16.2, 25.5, -90)
    o = magasin.Objet(BO.PAR_KEY['vodka_flasque'], (16, 1, 25), paye=False)
    magasin.ajouter(o)
    _cam(60, 18, 7)


def s_vol_sortie():
    _tp(13.4, 25.5, -90)


def s_police():
    _tp(6.0, 36.0, 0)
    _cam(160, 22, 14)


def s_police2():
    _cam(200, 25, 16)


def s_arrest():
    f = police.FLICS[0]
    if f.actif:
        _tp(f.x + .8, f.z, 0)


def s_bonk():
    _tp(-6.0, -18.0, -90)
    _cam(-90, 16, 6)
    _keys(z=1, left_shift=1)


def s_bonk_fin():
    _keys(z=0, left_shift=0)
    _LOG.append('bonk : joueur %s' % joueur.etat)


def s_bouscule():
    w = walkers[2]
    w.retour = False
    w.etat = 'ok'
    w.x, w.z = 0.0, 3.0
    w.corps.placer((0, 0, 3.0), 180)
    w.speed = 0
    _tp(0.0, -2.0, 0)
    _cam(0, 12, 7)
    _keys(z=1, left_shift=1)


def s_bouscule_fin():
    _keys(z=0, left_shift=0)
    _LOG.append('bousculade : passant %s, joueur %s' % (walkers[2].etat, joueur.etat))


def s_menu_son():
    UI.parametres('pause', 'son')


def s_menu_aff():
    game['paused'] = True
    UI.parametres('pause', 'affichage')
    sl = [w for w in UI.widgets if isinstance(w, type(UI.widgets[-2])) and getattr(w, 'key', '') == 'taille_ui']
    from interface import Slider
    for w in UI.widgets:
        if isinstance(w, Slider):
            for k in (0.0, .5, 1.0):
                p = w.bar.get_pos(camera.ui)
                sx = w.bar.get_sx(camera.ui)
                w.drag_to(p[0] - sx / 2 + sx * k, p[1])
                _LOG.append('curseur %s a %.0f%% -> %s' % (w.key, k * 100, CFG[w.key]))
            w.drag_to(w.bar.get_pos(camera.ui)[0], w.bar.get_pos(camera.ui)[1])


def s_menu_touches():
    UI.parametres('pause', 'touches')


def s_fin_menu():
    UI.fermer()
    game['paused'] = False
    CFG['taille_ui'] = 1.0
    CFG['effets_ivresse'] = 1.0
    UI.appliquer_echelle()


def s_coma():
    soiree.IV.bac = 4.05
    _tp(2.0, -15.0, 0)


def s_skatepark():
    UI.fermer()
    UI.hud(True)
    game['started'] = True
    _keys(z=0, left_shift=0)
    soiree.IV.bac = 0.0
    _tp(-28.0, 3.0, -90)
    _cam(-110, 24, 16)


def s_halfpipe():
    _tp(-44.0, -14.0, 200)
    _cam(-140, 14, 9)


def s_ruelle():
    _tp(-6.0, 3.0, -90)
    _cam(-100, 10, 7)


def s_velo():
    v = [v for v in objets.VELOS if v.kind == 'bmx' and v.pnj is None][0]
    v.couche = False
    v.lean = 0
    _tp(v.x + .5, v.z, 0)
    objets.monter(v)
    v.yaw = 90
    _cam(60, 12, 7)
    _keys(z=1)


def s_velo2():
    _LOG.append('velo : monte=%s vitesse=%.1f y=%.2f' % (objets.ETAT['monte'] is not None,
                                                         objets.ETAT['monte'].speed if objets.ETAT['monte'] else 0,
                                                         joueur.y))
    JS['saut_velo'] = True
    _keys(z=1, d=1)


def s_velo3():
    _keys(z=0, d=0)
    _LOG.append('velo apres saut : monte=%s madness=%d' % (objets.ETAT['monte'] is not None, combat.MAD['score']))
    if objets.ETAT['monte']:
        objets.descendre()


def s_skate():
    v = [v for v in objets.VELOS if v.kind == 'skate' and v.pnj is None][0]
    v.couche = False
    v.lean = 0
    k = [m for m in objets.RAMPES if m.kind == 'kicker'][0]
    _tp(k.x - k.f[0] * 6, k.z - k.f[1] * 6, k.yaw)
    v.x, v.z = joueur.x, joueur.z
    objets.monter(v)
    v.yaw = k.yaw
    v.speed = 6.0
    _cam(k.yaw + 70, 10, 7)
    _keys(z=1)


def s_skate2():
    _keys(z=0)
    _LOG.append('skate : monte=%s y=%.2f madness=%d' % (objets.ETAT['monte'] is not None, joueur.y, combat.MAD['score']))


def s_dialogue():
    _keys(z=0, d=0)
    if objets.ETAT['monte']:
        objets.descendre()
    p = gens.GROUPES[0]['membres'][0]
    _tp(p.x + 1.2, p.z, -90)
    _cam(-60, 10, 5)
    dialogues.parler(p)


def s_dialogue2():
    p = gens.GROUPES[0]['membres'][0]
    dialogues.menu_sujets(p, list(p.ind['sujets'])[:1] + ['la mort', 'le compost'])


def s_videur():
    dialogues.fermer()
    _tp(-9.6, 25.5, -60)
    _cam(-40, 8, 5)
    dialogues.vip_debut()


def s_file():
    dialogues.fermer()
    n = len(boite.F['liste'])
    x, z = boite.pos_rang(n)
    _tp(x, z - .2, 0)
    boite.rejoindre()
    _cam(-30, 14, 9)


def s_pisser():
    boite.sortir_file()
    _tp(-1.0, -10.0, 0)
    soiree.ETAT['vessie'] = 1.0
    soiree.IV.bac = 1.0
    _cam(60, 8, 5)
    soiree.pisser()


def s_frapper():
    w = walkers[0]
    w.retour = False
    w.etat = 'ok'
    w.x, w.z = 2.0, -12.0
    w.corps.placer((2.0, 0, -12.0), 180)
    w.speed = 0
    _tp(2.0, -13.2, 0)
    _cam(40, 10, 5)
    combat.frapper()


def s_tab():
    UI.tab = True
    UI.montrer('pv', 5)
    UI.montrer('argent', 5)
    UI.montrer('madness', 5)
    UI.montrer('inv', 5)
    _LOG.append('madness %d (%s), pv %.0f' % (combat.MAD['score'], combat.titre_madness(), combat.PV['pv']))



def s_dlg_tous():
    """parle a TOUT le monde et clique chaque reponse (1er et 2e niveau) : log des plantages."""
    import traceback
    G.magasin.ETAT['argent'] = 60.0
    vus, err, n = set(), 0, 0

    def essayer(f, quoi):
        nonlocal err, n
        n += 1
        try:
            f()
            return True
        except Exception:
            err += 1
            if quoi not in vus:
                vus.add(quoi)
                _LOG.append('PLANTE ' + quoi + ' :: ' + traceback.format_exc().strip().splitlines()[-1])
                for l in traceback.format_exc().strip().splitlines()[-6:-1]:
                    _LOG.append('   ' + l.strip())
            return False

    def ouvrir_pres(p):
        _tp(p.x + 1.2, p.z, -90)
        joueur.etat = 'ok'
        inter = nearest_interaction()
        if inter is None:
            return None
        inter[1]()
        return inter[0]

    cibles = [p for p in G.NPCS if p.actif and p.etat == 'ok']
    for i, p in enumerate(cibles):
        nom = getattr(p, 'ind', None) and p.ind.get('arch') or p.role
        lab = []
        if not essayer(lambda: lab.append(ouvrir_pres(p)), 'ouvrir %s' % nom):
            continue
        if UI.page != 'dialogue':
            UI.fermer()
            continue
        nb = len(UI._choix or [])
        for k in range(nb):
            UI.fermer()
            if p.etat != 'ok':
                break
            if not essayer(lambda: ouvrir_pres(p), 'rouvrir %s' % nom) or UI.page != 'dialogue' or k >= len(UI._choix or []):
                break
            l1, cb1 = UI._choix[k][0], UI._choix[k][1]
            essayer(cb1, '%s > %s' % (nom, l1))
            if UI.page == 'dialogue' and i % 3 == 0:
                for l2, cb2 in list(UI._choix or [])[:6]:
                    essayer(cb2, '%s > %s > %s' % (nom, l1, l2))
                    if UI.page != 'dialogue':
                        break
        UI.fermer()
        for b in list(G.combat.BAGARRES):
            essayer(lambda: G.combat.fin_bagarre(b[0]) if hasattr(G.combat, 'fin_bagarre') else None, 'fin_bagarre')
        G.combat.PV['pv'] = 100
    _LOG.append('DIALOGUES : %d personnes, %d appels, %d plantages' % (len(cibles), n, err))
    # frapper et pousser chaque type de personne (role / archetype)
    faits = set()
    for p in list(G.NPCS):
        cle = (p.role, getattr(p, 'ind', None) and p.ind.get('arch'))
        if cle in faits or not p.actif or p.etat != 'ok':
            continue
        faits.add(cle)
        for action, f in (('frapper', lambda: G.combat.frapper()), ('pousser', lambda: pousser())):
            _tp(p.x - .9 * math.sin(math.radians(0)), p.z - .9, 0)
            joueur.yaw = math.degrees(math.atan2(p.x - joueur.x, p.z - joueur.z))
            essayer(f, '%s %s' % (action, cle))
            for _k in range(3):
                essayer(lambda: G.combat.maj(1 / 30), 'combat.maj apres %s %s' % (action, cle))
        UI.fermer()
        G.combat.PV['pv'] = 100
    _LOG.append('FRAPPER/POUSSER : %d types, %d appels, %d plantages au total' % (len(faits), n, err))
    UI.fermer()


def s_perf():
    """mesure des performances (avec --petit, la fenetre minuscule rend le rendu logiciel negligeable)."""
    from ursina import scene as SC
    gn = render.find_all_matches('**/+GeomNode')
    _LOG.append('PERF noeuds=%d geomnodes=%d entities=%d textes=%d persos=%d' % (
        render.find_all_matches('**').get_num_paths(), gn.get_num_paths(), len(SC.entities),
        sum(1 for e in SC.entities if isinstance(e, Text)), len(NPCS)))
    from collections import Counter
    cnt = Counter()
    for i in range(gn.get_num_paths()):
        np_ = gn.get_path(i)
        # ancetre direct sous render
        anc = np_
        while anc.get_parent().get_name() != 'scene' and anc.get_parent() != render and not anc.get_parent().is_empty():
            anc = anc.get_parent()
        nm = anc.get_name()
        cnt[(nm[:18] + '/' + np_.get_name()[:10])] += 1
    _LOG.append('PERF geomnodes par racine : ' + ', '.join('%s=%d' % kv for kv in cnt.most_common(25)))
    from collections import Counter as _Cn
    lst = perf._C['lst']
    _LOG.append('PERF boucle ursina : %d objets a mettre a jour : %s' % (len(lst), ', '.join(
        '%s=%d' % kv for kv in _Cn(type(e).__name__ + ('/' + (e.name or '')[:14]) + ('/upd' if callable(getattr(e, 'update', None)) else '') + ('/sh' if (e.shader is not None and getattr(e.shader, 'continuous_input', None)) else '') for e in lst).most_common(14))))
    from ursina import scene as _SC
    _perf_t['ents0'] = _Cn(type(e).__name__ + '/' + str(getattr(e, 'name', ''))[:16] + '/' + str(e.parent.__class__.__name__ if e.parent else '') for e in _SC.entities)
    _tp(14.0, 22.0, 200)
    perf.T.clear()
    perf.STATS['last_write'] = time.perf_counter() + 1e9      # pas de remise a zero pendant la mesure
    mouse.locked = True                                        # comme en jeu (souris capturee)
    _perf_t.update(t0=time.perf_counter(), f0=_ts['frames'], c0=_perf['t'], n0=_perf['n'])


def s_perf_fin():
    mouse.locked = False
    dt = time.perf_counter() - _perf_t['t0']
    nf = max(1, _ts['frames'] - _perf_t['f0'])
    _LOG.append('PERF image=%.1f ms  jeu=%.1f ms  (sur %d images)' % (
        dt / nf * 1000, (_perf['t'] - _perf_t['c0']) / max(1, _perf['n'] - _perf_t['n0']) * 1000, nf))
    for k, v in sorted(perf.T.items(), key=lambda kv: -kv[1])[:16]:
        _LOG.append('T %-26s %6.2f ms' % (k, v / nf * 1000))
    _LOG.append('LISTES megots=%d objs=%d bulles_libres=%d particules=%d fumees=%d velos=%d' % (len(gens.MEGOTS), len(objets.OBJS), len(BULLES_LIBRES), len(PARTICULES), len(gens.FUMEES), len(objets.VELOS)))
    from ursina import scene as _SC
    from collections import Counter as _Cn
    _orph = [e for e in _SC.entities if e.parent is scene and not e.children and e.model is None]
    _LOG.append('ENTITES orphelines sans modele ni enfant : %d' % len(_orph))
    _dbg = _Cn()
    for e in _SC.entities:
        if e.parent is scene:
            nm = e.model.name if e.model is not None and hasattr(e.model, 'name') else str(e.model)[:20]
            kids = ','.join(sorted(set(c.name if hasattr(c, 'name') else '?' for c in e.children)))[:30]
            np_kids = ','.join(sorted(set(e.get_children()[i].get_name() for i in range(e.get_children().get_num_paths()))))[:40]
            _dbg[(nm, np_kids)] += 1
    _LOG.append('SCENE racines : ' + ' | '.join('%s:%s=%d' % (k[0], k[1], v) for k, v in _dbg.most_common(14)))
    e1 = _Cn(type(e).__name__ + '/' + str(getattr(e, 'name', ''))[:16] + '/' + str(e.parent.__class__.__name__ if e.parent else '') for e in _SC.entities)
    diff = {k: e1[k] - _perf_t['ents0'].get(k, 0) for k in set(e1) | set(_perf_t['ents0'])}
    _LOG.append('ENTITES +%d : %s' % (sum(e1.values()) - sum(_perf_t['ents0'].values()),
                ', '.join('%s %+d' % kv for kv in sorted(diff.items(), key=lambda kv: -abs(kv[1]))[:10] if kv[1])))


_perf_t = {}


def s_trott():
    objets.descendre() if objets.ETAT['monte'] else None
    _keys(z=0, d=0, q=0)
    v = [v for v in objets.VELOS if v.kind == 'trottinette'][0]
    _tp(v.x + .6, v.z, -90)
    it = objets.interactions(joueur)
    _LOG.append('trott interactions : ' + ' | '.join(i[1] for i in it))
    objets.louer(v)
    v.yaw = 0
    _cam(140, 12, 6)
    _keys(z=1)


def s_trott2():
    m = objets.ETAT['monte']
    _LOG.append('trott : monte=%s vitesse=%.1f' % (m.kind if m else None, m.speed if m else 0))
    _keys(z=0)


def s_moby():
    objets.descendre() if objets.ETAT['monte'] else None
    _keys(z=0, d=0)
    v = [v for v in objets.VELOS if v.kind == 'mobylette'][0]
    _tp(v.x + .7, v.z, -90)
    it = objets.interactions(joueur)
    _LOG.append('moby sans competence : ' + ' | '.join(i[1] for i in it))
    competences.RANGS['crochetage'] = 1
    competences.RANGS['cablage'] = 1
    it = objets.interactions(joueur)
    _LOG.append('moby avec competences : ' + ' | '.join(i[1] for i in it))
    v.verrou = False
    if v.verrou_ent:
        v.verrou_ent.enabled = False
    objets.monter(v)
    v.yaw = 180
    _cam(-60, 10, 6)
    _keys(z=1)


def s_moby2():
    m = objets.ETAT['monte']
    _LOG.append('moby : monte=%s vitesse=%.1f  hist=%s  pos=%s' % (m.kind if m else None, m.speed if m else 0, combat.MAD['hist'][-3:],
                [(round(v.x, 1), round(v.z, 1)) for v in objets.VELOS if v.kind == 'mobylette'][:1]))
    _keys(z=0, left_shift=0)


def s_arrache():
    objets.descendre() if objets.ETAT['monte'] else None
    competences.RANGS['pilote'] = 1
    competences.RANGS['arrache'] = 2
    p = gens.RIDERS[0]
    _tp(p.x + 1.0, p.z, -90)
    joueur.y = p.velo.y
    it = objets.interactions(joueur)
    _LOG.append('arrache interactions : ' + ' | '.join(i[1] for i in it))
    _r = objets.rng.random
    objets.rng.random = lambda: 0.0
    objets.arracher(p)
    objets.rng.random = _r
    _LOG.append('arrache : monte=%s riders restants=%d' % (objets.ETAT['monte'].kind if objets.ETAT['monte'] else None,
                                                          len(gens.RIDERS)))
    _cam(30, 14, 7)


def s_moby_vue():
    objets.descendre() if objets.ETAT['monte'] else None
    _keys(z=0, d=0, q=0)
    v = [v for v in objets.VELOS if v.kind == 'mobylette'][1]
    _tp(v.x + 2.2, v.z - 1.5, -60)
    _cam(-40, 12, 3.2)


def s_trott_vue():
    v = [v for v in objets.VELOS if v.kind == 'trottinette'][2]
    _tp(v.x + 1.8, v.z - 1.2, -60)
    _cam(-40, 12, 3.2)


def _vider_inv():
    magasin.vider_vole()
    while magasin.INV:
        o = magasin.INV[0]
        magasin.retirer(o)
        o.detruire()


def _donner(key, n=None):
    o = magasin.Objet(BO.PAR_KEY[key], (joueur.x, 1, joueur.z), paye=True)
    if n is not None:
        o.cl = n
    magasin.ajouter(o)
    return o


def s_dealer():
    UI.fermer()
    objets.descendre() if objets.ETAT['monte'] else None
    _keys(z=0, d=0, q=0, s=0)
    d = substances.DEALER
    _tp(d.x - 1.2, d.z, 90)
    magasin.ETAT['argent'] = 200.0
    inter = nearest_interaction()
    _LOG.append('dealer interaction : %s' % (inter[0] if inter else None))
    substances.parler_dealer(d)
    _cam(-70, 12, 5)


def s_drogues():
    UI.fermer()
    _vider_inv()
    d = substances.DEALER
    for prod in substances.DEALER_MENU:
        substances.acheter_dealer(d, prod)
        UI.fermer()
    _LOG.append('apres achats : argent %.0f, inventaire %s' % (magasin.ETAT['argent'], [o.p.key for o in magasin.INV]))
    _vider_inv()
    _donner('briquet')
    j = _donner('royal')
    for _ in range(4):
        substances.S['fume_cd'] = 0
        substances.utiliser(j)
    _LOG.append('joint : tafs %.0f yeux %.2f' % (substances.S['tafs'], substances.k_joint()))
    c = _donner('coke')
    substances.S['trace_cd'] = 0
    substances.utiliser(c)
    _LOG.append('coke : traces %.0f vitesse x%.2f saut x%.2f chat %.2f' % (substances.S['coke_traces'], substances.mult_vitesse(),
                substances.mult_saut(), substances.yeux_chat()))
    p = _donner('poppers')
    substances.utiliser(p)
    tz = _donner('taz')
    substances.utiliser(tz)
    _LOG.append('cartes : %s' % [c[0] + ':' + c[3] for c in substances.cartes()])
    _tp(10.0, 40.0, 180)
    _cam(180, 5, 1.6)


def s_lsd():
    l = _donner('lsd')
    substances.utiliser(l)
    substances.S['lsd_t'] = substances.DUREE_LSD - 60
    UI.tab = True
    _cam(150, -25, 6)


def s_calecon():
    UI.tab = False
    _vider_inv()
    substances.S.update(lsd_t=0.0, pop_t=0.0, pop_tete=0.0, taz_t=0.0, coke_t=0.0, coke_chat=0.0, tafs=0.0)
    p = _donner('poppers')
    substances.cacher()
    _LOG.append('calecon : %s, inventaire %s' % ([o.p.key for o in substances.CALECON], [o.p.key for o in magasin.INV]))
    j = _donner('joint')
    r = substances.fouille()
    _LOG.append('fouille avec un joint visible : %s' % (r[:40] if r else None))
    r = substances.fouille()
    _LOG.append('fouille ensuite (calecon seulement) : %s' % (r[:40] if r else 'passe'))


def s_od():
    _vider_inv()
    substances.S['coke_traces'] = 9.2
    c = _donner('coke')
    substances.S['trace_cd'] = 0
    substances.utiliser(c)


def s_od2():
    _LOG.append('apres overdose : traces %.1f, noir %.2f' % (substances.S['coke_traces'], soiree.ETAT['noir']))


def s_danse():
    _vider_inv()
    JS['danse'] = False
    JS['style'] = 'hakken'
    JS['danse'] = True
    soiree.IV.bac = 2.4
    _tp(-22.0, 22.0, 0)
    _cam(160, 10, 4)


def s_danse2():
    JS['style'] = 'macarena'
    soiree.IV.bac = 0.0


def s_drague():
    JS['danse'] = False
    cand = [q for q in NPCS if getattr(q, 'ind', None) and q.ind.get('sexe') == 'F' and q.role in ('groupe', 'file', 'passant')
            and q.actif and q.etat == 'ok' and not getattr(q, 'dealer', False)]
    q = cand[0]
    q.ind['attire'] = {'M'}
    _tp(q.x + 1.0, q.z, -90)
    _r = dialogues.rng.random
    dialogues.rng.random = lambda: 0.0
    dialogues.draguer(q, 'poetique', 'Tes yeux brillent plus que les néons du Velours.')
    dialogues.draguer(q, 'direct', "J'ai traversé toute la rue rien que pour te parler.")
    dialogues.embrasser(q)
    dialogues.rng.random = _r
    _LOG.append('drague : %s crush %s relation %s' % (q.ind['prenom'], q.ind.get('crush'), q.ind['relation']))
    _cam(-60, 8, 4)


def s_yeux():
    soiree.ETAT['noir'] = 0.0
    substances.S.update(noir_t=-1.0, tafs=19.0, coke_chat=0.0, taz_t=0.0, pop_t=0.0, lsd_t=0.0)
    _tp(10.0, 30.0, 180)
    _cam(0, 4, 1.4)


def s_yeux2():
    substances.S.update(tafs=0.0, coke_chat=8.0, pop_t=14.0)


def s_voix():
    import voix as VX, hashlib, subprocess
    G_test = TEST_MODE
    globals()['TEST_MODE'] = False
    q = [p for p in NPCS if getattr(p, 'ind', None) and p.actif][0]
    _tp(q.x + 1.0, q.z, -90)
    sexe, v, deb, hau = VX._profil(q)
    texte = "Salut, ça va ?"
    cle = hashlib.md5(('%s|%s|%d|%d|%s' % (VX.ETAT['backend'], v, deb, hau, VX._nettoie(texte))).encode('utf-8')).hexdigest()[:16]
    path = os.path.join(VX.ETAT['dossier'], cle + '.mp3')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'quiet', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=0.5', path])
    VX.dire(q, texte)
    VX.dire(q, "Une autre phrase pas encore en cache.")
    VX.maj(.016)
    _LOG.append('voix : backend=%s profil=%s actifs=%d attente=%s' % (VX.ETAT['backend'], (sexe, v, deb, hau),
                len(VX.ETAT['actifs']), dict(list(VX.ETAT['attente'].items())[:2])))
    # verif du sexe des voix
    nf = sum(1 for p in NPCS if getattr(p, 'ind', None) and p.ind.get('sexe') == 'F' and VX._profil(p)[1] in VX.VOIX_F)
    nfa = sum(1 for p in NPCS if getattr(p, 'ind', None) and p.ind.get('sexe') == 'F')
    nm = sum(1 for p in NPCS if getattr(p, 'ind', None) and p.ind.get('sexe') == 'M' and VX._profil(p)[1] in VX.VOIX_M)
    nma = sum(1 for p in NPCS if getattr(p, 'ind', None) and p.ind.get('sexe') == 'M')
    _LOG.append('voix : femmes %d/%d voix feminines, hommes %d/%d voix masculines, voix differentes : %d' % (
        nf, nfa, nm, nma, len(set(VX._profil(p) for p in NPCS if getattr(p, 'ind', None)))))
    globals()['TEST_MODE'] = G_test


def s_voix2():
    import voix as VX
    VX.maj(.016)
    _LOG.append('voix apres : erreurs=%d derniere=%s' % (VX.ETAT['erreurs'], VX.ETAT.get('derniere_erreur')))

def s_vitrines():
    _tp(30.0, 53.0, 0)
    _cam(0, 4, 12)


def s_facades():
    _tp(5.0, 26.0, 90)
    _cam(-120, 8, 13)


def s_objets():
    _tp(-4.4, -18.0, 180)
    _cam(160, 18, 7)
    _keys(s=1, left_shift=1)


def s_objets2():
    _keys(s=0, left_shift=0)


def s_rayons():
    _tp(23.3, 21.0, 90)
    JS['in_pak'] = True
    _cam(-90, 4, 2.8)


def s_megot():
    m = gens.MEGOTS[0]
    _tp(m.x + .5, m.z, -90)
    m.ramasser()
    o = magasin.Objet(BO.PAR_KEY['briquet'], (m.x, 1, m.z), paye=True)
    magasin.ajouter(o)
    magasin.selectionner(0)
    soiree.appuyer()
    _cam(-40, 8, 4)


def s_megot2():
    soiree.ETAT['fume_cd'] = 0
    soiree.appuyer()


def s_pause():
    game['paused'] = True
    UI.pause()


def s_comp():
    competences.gagner_xp('nicotine', 400)
    competences.gagner_xp('alcool', 300)
    competences.ameliorer('gorge')
    competences.ameliorer('estomac')
    UI.competences()


def s_comp2():
    UI._ameliorer('doigts')
    UI._ameliorer('pieds')


def s_tabac():
    UI.fermer()
    game['paused'] = False
    _tp(17.0, 28.0, 0)
    magasin.ouvrir_tabac()


def s_fumer():
    UI.fermer()
    magasin.fermer_catalogue()
    _tp(2.0, -6.0, 0)
    magasin.vider_vole()
    while magasin.INV:
        o = magasin.INV[0]
        magasin.retirer(o)
        o.detruire()
    pk = magasin.Objet(BO.PAR_KEY['dunhil'], (2, 1, -6), paye=True)
    magasin.ajouter(pk)
    br = magasin.Objet(BO.PAR_KEY['briquet'], (2, 1, -6), paye=True)
    magasin.ajouter(br)
    magasin.selectionner(0)
    soiree.ETAT['fume_cd'] = 0
    soiree.appuyer()
    soiree.ETAT['fume_cd'] = 0
    soiree.appuyer()
    for _ in range(9):
        soiree.ETAT['fume_cd'] = 0
        soiree.appuyer()
    competences.trou_boulette()
    competences.trou_boulette()
    _cam(170, 8, 3.2)


def s_trous():
    UI.tab = False
    for _ in range(4):
        competences.trou_boulette()
    _cam(178, 6, 2.2)


def s_fumer2():
    N = competences.NIC
    _LOG.append('nicotine : conc %.2f sang %.2f tete %.2f aura %.1f trous %d nausee %.2f xp_nic %.0f' % (
        N['conc'], N['sang'], N['tete'], N['aura'], N['trous'], soiree.IV.nausee, competences.PTS['nicotine']['total']))
    UI.tab = True


def s_dialogue_bonus():
    p = gens.GROUPES[1]['membres'][0]
    _tp(p.x + 1.2, p.z, -90)
    _cam(-60, 10, 5)
    dialogues.parler(p)


def s_fp():
    UI.fermer()
    game['paused'] = False
    CFG['premiere_personne'] = True
    _tp(1.0, 8.0, 0)
    _cam(0, 5, 7)


def s_fp2():
    _cam(-35, 12, 7)


def _fp_objet(cle):
    UI.fermer()
    game['paused'] = False
    while magasin.INV:
        o = magasin.INV[0]
        magasin.retirer(o)
        o.detruire()
    if cle:
        o = magasin.Objet(BO.PAR_KEY[cle], (joueur.x, 1, joueur.z), paye=True)
        magasin.ajouter(o)
        magasin.selectionner(0)


def s_fpv_repos():
    CFG['premiere_personne'] = True
    _tp(2.0, -6.0, 0)
    _fp_objet('costaude')
    cam_state['pitch'] = 5


def s_fpv_boire():
    joueur.geste, joueur.gt, joueur.geste_dur = 'boire', .5, 99


def s_fpv_culsec():
    joueur.geste, joueur.gt, joueur.geste_dur = 'culsec', .6, 99


def s_fpv_coup():
    joueur.geste, joueur.gt, joueur.geste_dur = 'coup', .16, 99


def s_fpv_clope():
    _fp_objet('cigarette')
    joueur.geste, joueur.gt, joueur.geste_dur = 'fume', .45, 99


def s_fpv_vide():
    _fp_objet(None)
    joueur.geste, joueur.geste_dur = None, 0.0


def s_fpv_fin():
    CFG['premiere_personne'] = False
    joueur.geste, joueur.geste_dur = None, 0.0


def _compte_entites():
    from ursina import scene as _SC
    from collections import Counter as _Cn
    c = _Cn()
    for e in _SC.entities:
        if e.is_empty():
            c['VIDE:' + type(e).__name__ + '/' + str(getattr(e, 'name', ''))[:14]] += 1
            continue
        try:
            par = e.parent
            pn = '-' if par is None else (type(par).__name__ + '/' + ('VIDE' if par.is_empty() else str(par.name)[:12]))
            mn = ''
            try:
                mn = e.model.name[:12] if e.model is not None else ''
            except Exception:
                pass
            c[type(e).__name__ + '/' + str(e.name)[:14] + '{' + mn + '}<' + pn] += 1
        except Exception:
            c['ERR:' + type(e).__name__] += 1
    return c


def s_fuite():
    _tp(1.0, 8.0, 0)
    _perf_t['fuite0'] = _compte_entites()
    _perf_t['fuite_n0'] = len(__import__('ursina').scene.entities)


def s_fuite_fin():
    c1 = _compte_entites()
    c0 = _perf_t['fuite0']
    d = {k: c1[k] - c0.get(k, 0) for k in set(c1) | set(c0)}
    top = sorted(d.items(), key=lambda kv: -kv[1])[:12]
    _LOG.append('FUITE entites %d -> %d : %s' % (_perf_t['fuite_n0'], len(__import__('ursina').scene.entities),
                                               ', '.join('%s %+d' % kv for kv in top)))


def s_appart():
    UI.fermer()
    appart.entrer()


def s_appart2():
    import apparence as AP
    AP.ETAT.update(haut='chemise_hawai', bas='short_bain', chaussures='claquettes', coiffure='gel', acc='lunettes_soleil')
    appart._soin('parfum', ['non', 'super', 'coloc', 'overdose'], 3)
    appart._onglet('bain')
    _LOG.append('APPART resume=%s regard_cadre=%.2f regard_teufeur=%.2f' % (
        AP.resume(), AP.regard(dict(arch='cadre')), AP.regard(dict(arch='teufeur'))))


def s_appart3():
    import apparence as AP
    AP.ETAT.update(haut='costume_mariage', bas='pantalon_costume', chaussures='chaussures_ville', coiffure='gel',
                   acc='noeud', parfum='coloc', douche='chaude', dents='bain', deo='oui', rasage='oui')
    appart._mannequin()
    appart._onglet('prepa')
    appart._prepa('miroir')
    _LOG.append('APPART2 resume=%s regard_cadre=%.2f' % (AP.resume(), AP.regard(dict(arch='cadre'))))


def s_appart_sortie():
    appart.sortir()
    _cam(90, 8, 6)


def s_scen_tous():
    """joue CHAQUE scenario, et CHAQUE choix de chaque noeud (en profondeur), avec plusieurs PNJ : log des plantages."""
    import traceback
    import scenarios_texte as ST
    G.magasin.ETAT['argent'] = 2000.0
    err, n, vus = 0, 0, set()
    pnjs = [p for p in G.NPCS if getattr(p, 'ind', None) and p.actif and p.etat == 'ok']

    def essayer(f, quoi):
        nonlocal err, n
        n += 1
        try:
            f()
        except Exception:
            err += 1
            if quoi not in vus:
                vus.add(quoi)
                _LOG.append('PLANTE ' + quoi + ' :: ' + traceback.format_exc().strip().splitlines()[-1])
                for l in traceback.format_exc().strip().splitlines()[-5:-1]:
                    _LOG.append('   ' + l.strip())

    for k, sc in enumerate(ST.SCENARIOS):
        for ni, (nid, nd) in enumerate(sc['noeuds'].items()):
            p = pnjs[(k * 7 + ni) % len(pnjs)]
            p.etat = 'ok'
            joueur.etat = 'ok'
            G.combat.PV['pv'] = 100
            C = G.scenarios.contexte(p)
            C['sc'] = sc
            for ci in range(len(nd[1])):
                UI.fermer()
                essayer(lambda: G.scenarios.noeud(C, nid), 'noeud %s/%s' % (sc['id'], nid))
                ch = list(UI._choix or [])
                if ci < len(ch):
                    essayer(ch[ci][1], 'choix %s/%s/%d' % (sc['id'], nid, ci))
            UI.fermer()
        for b in list(G.combat.BAGARRES):
            essayer(lambda: G.combat.fin_bagarre(b[0]), 'fin_bagarre')
    G.scenarios.VUS.clear()
    _LOG.append('SCENARIOS : %d scenarios, %d appels, %d plantages' % (len(ST.SCENARIOS), n, err))
    G.magasin.ETAT['argent'] = 20.0


def s_club_bar():
    UI.fermer()
    JS['allowed'] = True
    _tp(-25.0, 11.4, 180)
    JS['in_club'] = True
    G.magasin.ETAT['argent'] = 1000.0
    club.menu_bar()


def s_ev_tous():
    """lance CHAQUE événement de boîte, joue ses choix, le termine : log des plantages."""
    import traceback
    UI.fermer()
    JS['allowed'] = True
    _tp(-23.0, 18.0, 0)
    JS['in_club'] = True
    G.magasin.ETAT['argent'] = 1000.0
    err, n = 0, 0
    for nom in club.EVENEMENTS:
        try:
            club.ETAT['ev'] = None
            ok = club.lancer(nom)
            e = club.ETAT['ev']
            n += 1
            if e is not None:
                # le joueur va au centre de l'événement et essaie tous les choix
                for cle in ('star', 'a', 'b'):
                    q = e.get(cle)
                    if q is not None:
                        _tp(q.x + .8, q.z, 0)
                        break
                for _ in range(3):
                    for d, lab, f in club.interactions_evenement(joueur):
                        f()
                        n += 1
                for _ in range(40):
                    club.maj_evenements(1 / 20.0)
                club.finir()
            _LOG.append('EV %s lance=%s' % (nom, ok))
        except Exception:
            err += 1
            _LOG.append('PLANTE EV ' + nom + ' :: ' + traceback.format_exc().strip().splitlines()[-1])
            for l in traceback.format_exc().strip().splitlines()[-6:-1]:
                _LOG.append('   ' + l.strip())
    _LOG.append('LOG EVENEMENTS : %d appels, %d plantages' % (n, err))
    _tp(-23.0, 18.0, 0)
    club.lancer('coupure')


def s_ev_coupure_fin():
    pass


def s_ev_anniv():
    club.finir()
    club.ETAT['noir'] = 0
    club.lancer('anniv')


def s_ev_chenille():
    club.finir()
    club.lancer('chenille')


def s_ev_fumee():
    club.finir()
    club.lancer('fumee')


def s_club_offrir():
    club.commander('shot')
    club.menu_offrir()


def s_club_vip():
    UI.fermer()
    _tp(-29.8, 31.0, -90)
    club.menu_vip()


def s_club_parade():
    club.commander_bouteille('mathu')


def s_vol_bouteille():
    UI.fermer()
    o = club.ETAT['bouteilles'][0]
    _tp(o.x + .8, o.z, -90)
    magasin.ramasser(o)
    _LOG.append('VOL bouteille tenue=%s vitesse=%.2f' % (club.porte_bouteille() is not None, club.mult_vitesse()))


def s_vol_bouteille2():
    _LOG.append('VOL apres : tenue=%s vu=%.2f in_club=%s' % (club.porte_bouteille() is not None, club.ETAT['vu'], JS['in_club']))


_PORTRAIT = []


def _portrait_gens(n=4):
    if not _PORTRAIT:
        vus = set()
        for q in G.NPCS:
            if q.role in ('passant', 'groupe', 'idle', 'file') and q.etat == 'ok' and getattr(q, 'ind', None) is not None:
                cle = (q.L.get('tenue'), q.L.get('haut'))
                if cle in vus:
                    continue
                vus.add(cle)
                _PORTRAIT.append(q)
            if len(_PORTRAIT) >= n:
                break
    return _PORTRAIT


def _aligner(yaw_pnj, gestes=None, dz=4.2):
    """aligne quelques PNJ face a la camera (1re personne du joueur) pour juger les modeles de pres."""
    UI.fermer()
    CFG['premiere_personne'] = True
    x0, z0 = -2.0, 6.0
    _tp(x0, z0, 0)
    cam_state.update(yaw=0.0, pitch=-4.0)
    for i, q in enumerate(_portrait_gens()):
        x = x0 - 1.35 + i * .9
        q.role, q.retour, q.fige = 'idle', False, 999.0
        q.x, q.z, q.yaw = x, z0 + dz, yaw_pnj
        q.home = (q.x, q.z, q.yaw)
        q.corps.placer((q.x, 0, q.z), q.yaw)
        q.vx = q.vz = 0.0
        if gestes:
            g = gestes[i % len(gestes)]
            q.geste, q.gt, q.geste_dur = g, .6, 999.0
            if g in ('boire', 'tient', 'culsec') and q.tient is None:
                G.gens._donner_boisson(q, BO.PAR_KEY['heinikan'])
            G.gens.lacher_main(q)
            if g.rstrip('_g') in ('telephone', 'selfie', 'mobile') or g in ('telephone_g', 'selfie_g'):
                G.gens.objet_main(q, 'telephone')
            elif g.startswith('fume'):
                G.gens.objet_main(q, 'clope')
        else:
            q.geste = None


def s_portrait():
    G.CAM_TEST[0] = None
    camera.fov = CFG.get('fov', 72)
    _aligner(180.0)


def _visages_expr(noms):
    import expressions as EX
    _aligner(180.0, dz=4.2)
    CFG['premiere_personne'] = False
    gs = _portrait_gens()
    for i, q in enumerate(gs):
        q.x = -2.0 - .84 + i * .56
        q.home = (q.x, q.z, q.yaw)
        q.corps.placer((q.x, 0, q.z), q.yaw)
    xm = sum(q.x for q in gs) / len(gs)
    hm = sum(1.6 * q.taille for q in gs) / len(gs)
    G.CAM_TEST[0] = ((xm, hm + .02, gs[0].z - 3.6), (xm, hm - .06, gs[0].z), 34)
    for q, n in zip(_portrait_gens(), noms):
        EX.humeur(q, n, 99.0)
        q._blink = 0.0
        q._cligne = 99.0


def s_visages_expr():
    _visages_expr(['joie', 'colere', 'surprise', 'triste'])


def s_visages_expr2():
    _visages_expr(['rire', 'degout', 'ivre', 'seduit'])


def s_visages_neutre():
    _visages_expr(['neutre', 'blase', 'mefiant', 'cri'])


def s_portrait_gestes():
    G.CAM_TEST[0] = None
    _portrait_gestes_()


def _portrait_gestes_():
    _aligner(180.0, ['boire', 'telephone_g', 'parle', 'fume_g'])
    _cam_gestes()


def _cam_gestes(yaw=180.0):
    gs = _portrait_gens()
    _tp(gs[0].x + 5.0, gs[0].z - 2.0, 0)
    xm = sum(q.x for q in gs) / len(gs)
    CFG['premiere_personne'] = False
    G.CAM_TEST[0] = ((xm, 1.3, gs[0].z - 5.2), (xm, .98, gs[0].z), 46)


def s_portrait_gestes2():
    _aligner(180.0, ['selfie_g', 'mobile', 'gratte', 'poches'])
    _cam_gestes()


def s_portrait_assis():
    _aligner(270.0)
    _cam_gestes()
    gs = _portrait_gens()
    for q in gs[:2]:
        q.assis = True
    b = [b for b in BANCS if b.in_park][0]
    _tp(b.x + b.fwd[0], b.z + b.fwd[2], b.rot)
    sit(b)
    CFG['premiere_personne'] = False


def s_portrait_profil():
    _aligner(270.0, ['boire', 'telephone_g', 'parle', 'fume_g'])
    _cam_gestes()


def s_portrait_marche():
    _aligner(180.0)
    _cam_gestes()
    for i, q in enumerate(_portrait_gens()):
        q.fige = 0.0
        q.role = 'idle'
        q.home = (q.x + 3, q.z, 90.0)
        q.retour = True


def _roul_donner(clipper=False):
    mg = G.magasin
    for o in list(mg.INV):
        mg.retirer(o)
    for key in ('feuilles', 'puebla', 'beuh', 'grinder', 'clipper' if clipper else 'briquet', 'shit'):
        o = mg.Objet(BO.PAR_KEY[key], (joueur.x, 1, joueur.z), paye=True)
        mg.ajouter(o)


def _roul_assis():
    b = [b for b in BANCS if b.in_park][0]
    _tp(b.x + b.fwd[0], b.z + b.fwd[2], b.rot)
    sit(b)


def _roul_neuf(clipper=False):
    import roulage as RL
    UI.fermer()
    if RL.actif():
        RL.sortir()
    _roul_donner(clipper)
    _roul_assis()
    RL.entrer()
    RL.ETAT['touches_test'] = None


def _roul_souris(nom):
    import roulage as RL
    RL.ETAT['souris_test'] = RL._centre(nom) if isinstance(nom, str) else nom


def s_roul_1():
    """au début : le plateau, les objets ; on survole le grinder (il s'éclaire, nom + touches)."""
    _roul_neuf()
    _roul_souris('grinder')


def s_roul_2():
    """feuille posée, tabac + beuh + shit dessus ; une pincée en main au-dessus de la feuille (cible verte)."""
    import roulage as RL
    _roul_neuf()
    RL.auto('tas')
    RL._prendre('tabac')
    _roul_souris('feuille')


def s_roul_3():
    """la tête dans le grinder, R maintenu : les deux mains tournent le grinder."""
    import roulage as RL
    _roul_neuf()
    RL.auto('feuille')
    RL._prendre('beuh')
    RL._poser_sur('grinder', 0, 0)
    _roul_souris('grinder')
    RL.ETAT['touches_test'] = {'r': 1}


def s_roul_4():
    """le tonc au bout, R maintenu : on roule à deux mains."""
    import roulage as RL
    _roul_neuf()
    RL.auto('tonc')
    _roul_souris('feuille')
    RL.ETAT['touches_test'] = {'r': 1}


def s_roul_5():
    """à la bouche : la langue sur la colle (qui fonce là où c'est léché)."""
    import roulage as RL
    _roul_neuf()
    RL.auto('lecher')
    RL.ETAT['souris_test'] = (.04, -.05)


def s_roul_6():
    """tasser à la verticale avec la tige du Clipper (Espace maintenu sur le bout)."""
    import roulage as RL
    _roul_neuf(clipper=True)
    RL.auto('colle')
    RL._prendre('briquet')
    _roul_souris('bout')
    RL.ETAT['touches_test'] = {'space': 1}


def s_roul_7():
    """capuchon (R maintenu sur le bout) : on tortille le papier."""
    import roulage as RL
    RL.ETAT['touches_test'] = None
    RL._actions(.05, False, False)
    RL._poser_sur(None, -.218, -.02)
    _roul_souris('bout')
    RL.ETAT['touches_test'] = {'r': 1}


def s_roul_8():
    import roulage as RL
    RL.ETAT['touches_test'] = None
    RL._actions(.05, False, False)
    RL._prendre('briquet') if RL.MAIN['tient'] is None else None
    _roul_souris('bout')
    RL._clic_droit(0, 0)


def _roul_pas(n=10, dt=.05):
    import roulage as RL
    for _ in range(n):
        RL.ETAT['t'] += dt
        RL._verse(dt)
        RL._visuels(dt)


def s_roul_a1():
    """le grinder ouvert, renversé au-dessus de la feuille : on tapote, la beuh tombe."""
    import roulage as RL
    _roul_neuf()
    RL.auto('feuille')
    RL._prendre('beuh'); RL._poser_sur('grinder', 0, 0)
    RL.MAIN['survol'] = 'grinder'
    for _ in range(70):
        RL._actions(.05, True, False)
    RL._actions(.05, False, False)
    RL._prendre('grinder'); RL._clic_droit(0, 0)
    _roul_pas(8)
    RL._poser_sur('feuille', RL.FX, RL.FZ)
    _roul_souris('feuille')


def s_roul_a2():
    """le shit chauffé au briquet (briquet dans l'autre main, clic droit maintenu)."""
    import roulage as RL
    _roul_neuf()
    RL.auto('feuille')
    RL._prendre('shit')
    _roul_souris((.0, .03))
    RL._clic_droit(0, 0)


def s_roul_a3():
    """le carton plié en accordéon (Espace maintenu), forme W."""
    import roulage as RL
    RL._feu_off(); RL._poser_sur(None, .1, .078)
    RL._prendre('carton')
    _roul_souris((-.02, -.1))
    RL.ETAT['touches_test'] = {'space': 1}


def s_roul_a4():
    """une clope cassée au-dessus de la feuille (Espace maintenu)."""
    import roulage as RL
    RL.ETAT['touches_test'] = None
    RL._actions(.05, False, False)
    RL._poser_sur(None, -.05, .1) if RL.MAIN['tient'] else None
    sh = next((x for x in G.magasin.INV if x.p.key == 'shit'), None)
    if sh is not None:
        G.magasin.retirer(sh)
    o = G.magasin.Objet(BO.PAR_KEY['wynfeld'], (joueur.x, 1, joueur.z), paye=True)
    G.magasin.ajouter(o)
    RL.OBJ['paquet']['present'] = True
    RL.OBJ['paquet']['e'].enabled = True
    RL._prendre('paquet')
    _roul_souris('feuille')
    RL.ETAT['touches_test'] = {'space': 1}


def s_roul_a5():
    """la transition réussie : les pouces rentrent le bord sous le boudin."""
    import roulage as RL
    _roul_neuf()
    RL.auto('gouttiere')
    RL.MAIN['survol'] = 'feuille'
    RL._touche_t()
    RL.QTE['pos'] = sum(RL.QTE['zone']) / 2
    RL._touche_t()
    _roul_souris('feuille')
    RL.ETAT['souris_test'] = None
    RL.ETAT['souris_test'] = RL._centre('feuille')


def s_roul_a6():
    """coller : le doigt presse la feuille tout le long de la colle."""
    import roulage as RL
    _roul_neuf()
    RL.auto('lecher')
    RL._actions(.05, False, True)
    RL._actions(.05, False, False)
    _roul_souris('feuille')


def s_roul_a7():
    """fin : le joint allumé, levé pour le regarder (avant la carte)."""
    import roulage as RL
    RL.ETAT['souris_test'] = RL._centre('bout')
    RL._finir(True)


def s_roul_perf():
    """coût CPU du mini-jeu par image (survol, rouler, mélanger, lécher)."""
    import roulage as RL
    _roul_neuf()
    RL.auto('tas')
    res = []
    for nom, souris, touches in (('survol', 'grinder', None), ('melanger', 'feuille', {'space': 1}),
                                 ('rouler', 'feuille', {'r': 1})):
        _roul_souris(souris)
        RL.ETAT['touches_test'] = touches
        if nom == 'melanger':
            RL.F['mix'] = 0.0
            RL.F['forme'] = 0.0
        t0 = time.perf_counter()
        for _ in range(90):
            RL.maj(1 / 60.0)
        res.append('%s %.2f ms' % (nom, (time.perf_counter() - t0) / 90 * 1000))
        RL.ETAT['touches_test'] = None
        RL.maj(1 / 60.0)
    _LOG.append('PERF ROULAGE (CPU par image) : ' + ', '.join(res))


def s_roul_fin():
    import roulage as RL
    inv = [(o.p.key, round(getattr(o, 'cl', 0), 1), round(getattr(o, 'puissance', 0), 2), getattr(o, 'note20', None))
           for o in G.magasin.INV]
    _LOG.append('ROULAGE inventaire apres : %s  skill_xp=%.1f  carte=%s' % (inv, RL.ETAT['skill_xp'],
                                                                           RL.ETAT['note_ui'] is not None))


def s_roul_drag():
    """glisser : on déplace la beuh (déjà posée) au milieu du plateau ; elle se pose à côté de la feuille."""
    import roulage as RL
    RL.entree('left mouse down') if RL.ETAT['note_ui'] is not None else None
    _roul_neuf()
    RL.auto('feuille')
    _roul_souris('beuh')
    RL.MAIN['survol'] = 'beuh'
    RL.MAIN['x'], RL.MAIN['z'] = RL._centre('beuh')
    RL.entree('left mouse down')
    RL.ETAT['souris_test'] = (RL.FX + .02, RL.FZ + .01)   # on la lâche SUR la feuille


def s_roul_drag2():
    import roulage as RL
    RL.entree('left mouse up')
    o = RL.OBJ['beuh']
    sup = abs(o['x'] - RL.FX) < RL.LONG / 2 + o['hx'] and abs(o['z'] - RL.FZ) < RL.LARG / 2 + o['hz']
    _LOG.append('ROULAGE glisser : beuh en (%.3f, %.3f), chevauche la feuille : %s' % (o['x'], o['z'], sup))
    RL.ETAT['souris_test'] = (.0, -.16)


def s_roul_tous():
    """plein de roulages avec des réglages différents (colle à l'envers, transitions ratées...) : 0 plantage ?"""
    import traceback
    import roulage as RL
    err = n = 0
    notes = []
    for k in range(12):
        try:
            _roul_neuf(clipper=(k % 2 == 0))
            et = ['tout', 'tout', 'roule', 'transition', 'tonc', 'tout'][k % 6]
            note = RL.auto(et, colle_haut=(k % 3 != 1), transition_ok=(k % 4 != 2), tasser=(k % 3 == 0))
            if RL.actif():
                if RL.F['colle'] is not None:
                    RL._finir(k % 2 == 0)
                    for _ in range(30):
                        RL.ETAT['t'] += .05
                        RL._visuels(.05)
                    if RL.ETAT['note_ui'] is not None:
                        RL.entree('space')
                    if RL.actif():
                        RL.sortir()
                else:
                    RL.sortir()
            if note is not None:
                notes.append(round(note * 20, 1))
            n += 1
        except Exception:
            err += 1
            _LOG.append('PLANTE ROULAGE ' + traceback.format_exc().strip().splitlines()[-1])
            for l in traceback.format_exc().strip().splitlines()[-6:-1]:
                _LOG.append('   ' + l.strip())
            if RL.actif():
                RL.sortir()
    for o in list(G.magasin.INV):
        if o.p.key in ('joint_maison', 'clope_roulee'):
            for _ in range(4):
                try:
                    G.substances.S['fume_cd'] = 0
                    soiree.ETAT['fume_cd'] = 0
                    o.allumee = True
                    G.substances.taffe(o) if o.p.key == 'joint_maison' else soiree.fumer(o)
                except Exception:
                    err += 1
                    _LOG.append('PLANTE FUMER ' + traceback.format_exc().strip().splitlines()[-1])
                    break
    _LOG.append('LOG ROULAGE : %d roulages, %d plantages, niveau %d, notes /20 : %s' % (n, err, RL.niveau(), notes))
    G.substances.S['tafs'] = 0


def s_visages():
    G.CAM_TEST[0] = None
    camera.fov = CFG.get('fov', 72)
    CFG['premiere_personne'] = False
    UI.fermer()
    _tp(-7.6, 20.5, 0)
    _cam(180, 4, 2.6)


def s_assis():
    CFG['premiere_personne'] = False
    b = [b for b in BANCS if b.in_park][0]
    _tp(b.x + b.fwd[0], b.z + b.fwd[2], b.rot)
    sit(b)
    o = magasin.Objet(BO.PAR_KEY['heinikan'], (b.x, 1, b.z), paye=True)
    magasin.ajouter(o)
    soiree.appuyer()
    soiree.relacher()
    _cam(b.rot + 160, 10, 4)


SCENES_V4 = [
    (s_voix, 20, 'voix'), (s_voix2, 2, 'voix2'),
    (s_dealer, 10, 'dealer'), (s_drogues, 25, 'drogues'), (s_lsd, 50, 'lsd'), (s_calecon, 5, 'calecon'), (s_od, 60, 'od'), (s_od2, 3, 'od2'), (s_danse, 30, 'danse'), (s_danse2, 30, 'danse2'), (s_drague, 20, 'drague'), (s_yeux, 15, 'yeux'), (s_yeux2, 15, 'yeux2'),
    (s_trott, 50, 'trott'), (s_trott2, 2, 'trott2'), (s_moby, 60, 'moby'), (s_moby2, 2, 'moby2'), (s_arrache, 20, 'arrache'), (s_moby_vue, 15, 'moby_vue'), (s_trott_vue, 15, 'trott_vue'),
    (s_scen_tous, 3, 'scen_tous'), (s_club_bar, 10, 'club_bar'), (s_ev_tous, 30, 'ev_tous'), (s_ev_coupure_fin, 2, 'ev_coupure'), (s_ev_anniv, 90, 'ev_anniv'), (s_ev_chenille, 120, 'ev_chenille'), (s_ev_fumee, 90, 'ev_fumee'), (s_club_offrir, 10, 'club_offrir'), (s_club_vip, 10, 'club_vip'), (s_club_parade, 20, 'club_parade'), (s_vol_bouteille, 10, 'vol_bouteille'), (s_vol_bouteille2, 300, 'vol_bouteille2'), (s_roul_1, 25, 'roul_1'), (s_roul_2, 25, 'roul_2'), (s_roul_3, 25, 'roul_3'), (s_roul_4, 20, 'roul_4'), (s_roul_5, 12, 'roul_5'), (s_roul_6, 22, 'roul_6'), (s_roul_7, 30, 'roul_7'), (s_roul_8, 22, 'roul_8'), (None, 60, 'roul_carte'), (s_roul_fin, 3, 'roul_fin'), (s_roul_a1, 12, 'roul_a1'), (s_roul_a2, 16, 'roul_a2'), (s_roul_a3, 12, 'roul_a3'), (s_roul_a4, 14, 'roul_a4'), (s_roul_a5, 6, 'roul_a5'), (s_roul_a6, 9, 'roul_a6'), (s_roul_a7, 14, 'roul_a7'), (None, 30, 'roul_a7b'), (s_roul_drag, 12, 'roul_drag'), (s_roul_drag2, 20, 'roul_drag2'), (s_roul_perf, 5, 'roul_perf'), (s_roul_tous, 5, 'roul_tous'), (s_visages, 30, 'visages'), (s_portrait, 40, 'portrait'), (s_visages_expr, 30, 'visages_expr'), (s_visages_expr2, 30, 'visages_expr2'), (s_visages_neutre, 30, 'visages_neutre'), (s_portrait_gestes, 40, 'portrait_gestes'), (s_portrait_gestes2, 40, 'portrait_gestes2'), (s_portrait_assis, 40, 'portrait_assis'), (s_portrait_profil, 40, 'portrait_profil'), (s_portrait_marche, 25, 'portrait_marche'), (s_appart, 20, 'appart'), (s_appart2, 10, 'appart2'), (s_appart3, 10, 'appart3'), (s_appart_sortie, 25, 'appart_sortie'), (s_fpv_repos, 25, 'fpv_repos'), (s_fpv_boire, 4, 'fpv_boire'), (s_fpv_culsec, 4, 'fpv_culsec'), (s_fpv_coup, 2, 'fpv_coup'), (s_fpv_clope, 6, 'fpv_clope'), (s_fpv_vide, 6, 'fpv_vide'), (s_fpv_fin, 4, 'fpv_fin'), (s_fp, 20, 'fp'), (s_fp2, 15, 'fp2'), (s_assis, 12, 'assis'),
    (s_pause, 10, 'pause'), (s_comp, 25, 'competences'), (s_comp2, 6, 'competences2'), (s_tabac, 12, 'tabac'), (s_fumer, 30, 'fumer'),
    (s_trous, 12, 'trous'), (s_fumer2, 20, 'fumer2'), (s_dialogue_bonus, 12, 'dialogue_bonus'),
    (s_skatepark, 40, 'skatepark'), (s_halfpipe, 40, 'halfpipe'), (s_ruelle, 30, 'ruelle'),
    (s_velo, 30, 'velo'), (s_velo2, 30, 'velo2'), (s_velo3, 10, 'velo3'), (s_skate, 18, 'skate'),
    (None, 16, 'skate_air'), (s_skate2, 10, 'skate2'),
    (s_dialogue, 15, 'dialogue'), (s_dialogue2, 10, 'dialogue2'), (s_videur, 15, 'videur'), (s_file, 30, 'file'),
    (s_pisser, 30, 'pisser'), (s_frapper, 25, 'frapper'), (s_tab, 10, 'tab'), (s_dlg_tous, 5, 'dlg_tous'), (s_perf, 200, 'perf'), (s_fuite, 600, 'fuite'), (s_fuite_fin, 2, 'fuite_fin'), (s_perf_fin, 2, 'perf_fin'), (s_vitrines, 30, 'vitrines'),
    (s_facades, 30, 'facades'), (s_objets, 22, 'objets'), (s_objets2, 20, 'objets2'), (s_rayons, 25, 'rayons'),
    (s_megot, 15, 'megot'), (s_megot2, 15, 'megot2'),
]

SCENES = [
    (s_titre, 40, 'titre'), (s_rue, 45, 'rue'), (s_rue2, 40, 'rue2'), (s_route_feu, 50, 'feu'),
    (s_boite_bas, 40, 'boite_bas'),
    (s_pak, 40, 'pak'), (s_pak2, 30, 'pak2'), (s_vody, 30, 'vody'), (s_catalogue, 15, 'catalogue'),
    (s_prise, 6, 'prise'), (None, 20, 'prise2'), (s_tient, 25, 'tient'), (s_boire, 9, 'boire'),
    (None, 20, 'boire2'), (s_culsec, 25, 'culsec'), (s_culsec_fin, 20, 'culsec2'), (s_payer, 25, 'payer'),
    (s_iv1, 40, 'ivresse1'), (s_iv2, 40, 'ivresse2'), (s_iv3, 40, 'ivresse3'), (s_iv4, 40, 'ivresse4'),
    (s_vomi, 22, 'vomi'), (None, 30, 'vomi2'),
    (s_vol, 30, 'vol'), (s_vol_sortie, 50, 'vol2'), (s_police, 120, 'police'), (s_police2, 60, 'police2'),
    (s_arrest, 30, 'arrest'), (None, 60, 'arrest2'),
    (s_bonk, 14, 'bonk'), (s_bonk_fin, 25, 'bonk2'), (s_bouscule, 16, 'bouscule'), (s_bouscule_fin, 20, 'bouscule2'),
    (s_menu_aff, 15, 'menu_affichage'), (s_menu_son, 15, 'menu_son'), (s_menu_touches, 15, 'menu_touches'), (s_fin_menu, 5, 'fin_menu'),
    (s_coma, 60, 'coma'), (None, 120, 'coma2'),
] + SCENES_V4
if '--scenes' in sys.argv:
    _keep = sys.argv[sys.argv.index('--scenes') + 1].split(',')
    SCENES = [sc for sc in SCENES if sc[2] in _keep]
_ts = dict(i=0, f=0, frames=0, t0=None)


def _test_tick():
    st = _ts
    st['frames'] += 1
    if st['i'] >= len(SCENES):
        X = MONDE.X
        for l in _LOG:
            print('LOG', l, flush=True)
        print('NAN', bool(np.isnan(X).any()), 'KO', JS['ko_count'], 'MORTS', JS['deaths'], 'ARGENT',
              round(magasin.ETAT['argent'], 2), 'BAC', round(soiree.IV.bac, 2), flush=True)
        print('TEMPS_MOYEN_MS', (time.time() - st['t0']) / max(1, st['frames']) * 1000, flush=True)
        print('CPU_UPDATE_MS', _perf['t'] / max(1, _perf['n']) * 1000, flush=True)
        application.quit()
        return
    fn, wait, name = SCENES[st['i']]
    if st['f'] == 0:
        if st['t0'] is None:
            st['t0'] = time.time()
        if fn:
            if G.CAM_TEST[0] is not None and not name.startswith(('portrait', 'visages_')):
                G.CAM_TEST[0] = None
                camera.fov = CFG.get('fov', 72)
                CFG['premiere_personne'] = False
            fn()
    st['f'] += 1
    if st['f'] >= wait:
        ok = app.win.saveScreenshot(Filename.fromOsSpecific(os.path.join(_out, 'shot_%02d_%s.png' % (st['i'], name))))
        print('SHOT', st['i'], name, ok, 'bac=%.2f' % soiree.IV.bac, flush=True)
        st['i'] += 1
        st['f'] = 0


Entity(update=_test_tick, ignore_paused=True)
