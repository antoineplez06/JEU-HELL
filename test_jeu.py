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
    for k, v in sorted(perf.T.items(), key=lambda kv: -kv[1])[:30]:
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
    papiers.ETAT['cles'] = True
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
    papiers.ETAT['cles'] = True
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


# ============================================================================ V12
def _v12_reset():
    if 'delires' in globals() and delires.actif():
        delires.arreter()
    if 'trace_coke' in globals() and trace_coke.actif():
        trace_coke.sortir()
    if 'cle_coke' in globals() and cle_coke.actif():
        cle_coke.sortir()
    UI.fermer()
    telephone.fermer()
    if roulage.actif():
        roulage.sortir()
    objets.descendre() if objets.ETAT['monte'] else None
    _keys(z=0, d=0, q=0, s=0)
    game['started'] = True
    game['paused'] = False
    UI.hud(True)
    for o in list(magasin.INV):
        magasin.retirer(o)
        o.detruire()
    soiree.IV.bac = 0.0
    soiree.IV.estomac = 0.0
    substances.S['tafs'] = 0.0
    cannabis.reset()


def s_v12_prenom():
    _v12_reset()
    game['started'] = False
    UI.hud(False)
    UI.choix_prenom()


def s_v12_prenom_ok():
    UI._prenom_ok('Oxollis')
    _LOG.append('V12 prénom : %s' % papiers.prenom())


def s_v12_cartes():
    _v12_reset()
    for t in ('a4', 'dechiree', 'parfaite'):
        papiers.ajouter(t)
    game['paused'] = True
    papiers.ouvrir_portefeuille()


def s_v12_videur():
    _v12_reset()
    _tp(bouncer.x, bouncer.z - 1.6, 0)
    _cam(0, 10, 4)
    papiers.controle(lambda: _LOG.append('V12 videur : suite'), lambda: _LOG.append('V12 videur : refus'))


def s_v12_videur2():
    import random as _r
    res = {}
    for t in ('vraie', 'parfaite', 'dechiree', 'a4'):
        ok = 0
        for k in range(400):
            papiers.ajouter(t)
            _keep = papiers.rng.random
            if papiers.rng.random() < papiers.TYPES[t]['passe']:
                ok += 1
        res[t] = ok / 4.0
    papiers.ajouter('dechiree')
    papiers.montrer('dechiree', lambda: _LOG.append('V12 videur : la carte du 43 mars passe'),
                    lambda: _LOG.append('V12 videur : la carte du 43 mars est confisquée'))
    _LOG.append('V12 taux de passage (%%) : %s' % res)


def s_v12_chute():
    _v12_reset()
    UI.fermer()
    papiers.PORTEFEUILLE[:] = ['vraie']
    papiers.ETAT['test_chute'] = True
    _tp(2.0, -20, 0)
    _cam(20, 30, 4)
    soiree.IV.bac = 0.0
    r0 = papiers.risque_perte()
    soiree.IV.bac = 1.2
    r1 = papiers.risque_perte()
    soiree.IV.bac = 3.0
    r2 = papiers.risque_perte()
    perdues = 0
    for k in range(60):
        joueur.etat = 'ok'
        if papiers.a_chute(joueur):
            perdues += 1
            break
    _LOG.append('V12 risque de perte : sobre %.2f, 1,2 g/L %.2f, 3 g/L %.2f ; carte tombée : %s ; au sol : %d'
                % (r0, r1, r2, perdues > 0, len(papiers.AU_SOL)))
    soiree.IV.bac = 0.0


def s_v12_chute2():
    c = papiers.AU_SOL[0] if papiers.AU_SOL else None
    if c:
        _tp(c['e'].x - .6, c['e'].z, 90)
        inter = nearest_interaction()
        _LOG.append('V12 interaction près de la carte : %s' % (inter[0] if inter else None))
        if inter:
            inter[1]()
    _LOG.append('V12 portefeuille après : %s' % papiers.PORTEFEUILLE)
    papiers.ETAT['test_chute'] = False


def s_portrait_rayon():
    _v12_reset()
    _tp(25.2, 27.0, -10)
    G.CAM_TEST[0] = ((25.9, 2.2, 26.4), (23.8, 1.1, 31.5), 62)


def s_portrait_joints():
    """trois joints roulés : neuf (torsade), à moitié fumé (braise), presque fini."""
    _v12_reset()
    stand_up() if JS['sitting'] else None
    _tp(1.5, -27, 0)
    out = []
    for i, (frac, allume) in enumerate(((1.0, False), (.6, True), (.25, True))):
        o = magasin.Objet(roulage.JOINT_M, (3.0, 1.2, -24.0), paye=True)
        o.cl0, o.cl = 8.0, 8.0 * frac
        o.allumee = allume
        o.etat = 'anim'
        cannabis.remodeler(o)
        o.ent.rotation = (0, 0, 90)
        o.ent.position = (2.935, 1.2 + i * .045, -24.0)
        out.append(o)
    G.CAM_TEST[0] = ((3.0, 1.3, -24.42), (3.0, 1.245, -24.0), 30)
    _LOG.append('V12 joints modélisés : %d' % len(out))


def s_v12_manger():
    _tp(22.6, 31.0, 90)
    _cam(-40, 14, 3.2)
    o = _donner('n_kebab')
    magasin.selectionner(magasin.INV.index(o))
    soiree.IV.bac = 1.3
    combat.PV['pv'] = 50.0
    avant = (soiree.IV.bac, combat.PV['pv'])
    soiree.manger(o)
    _LOG.append('V12 manger un kebab : %.2f g/L -> %.2f g/L ; PV %d -> %d' % (avant[0], soiree.IV.bac, avant[1],
                                                                              combat.PV['pv']))
    soiree.IV.bac = 0.0


def s_v12_dab():
    _v12_reset()
    dx, dz = D.DATA['dab']
    _tp(dx, dz - .9, 0)
    magasin.ETAT['banque'] = 120.0
    magasin.ETAT['argent'] = 20.0
    for k in range(7):
        magasin.dab()
    _LOG.append('V12 DAB x7 : argent %.0f €, compte %.0f €' % (magasin.ETAT['argent'], magasin.ETAT['banque']))
    magasin.ETAT['banque'] = 120.0
    magasin.ETAT['argent'] = 20.0


def s_v12_tel():
    _v12_reset()
    _tp(1.5, -26, 0)
    _cam(0, 16, 6)
    telephone.ouvrir()


def s_v12_telescam():
    magasin.ETAT['argent'] = 60.0
    telephone._aller('telescam')
    telephone.acheter('dechiree')


def s_v12_telescam2():
    telephone.ETAT['commande']['t'] = .1 if telephone.ETAT['commande'] else 0
    telephone.maj(.2)
    _LOG.append('V12 Téléscam : portefeuille %s, argent %.0f €' % (papiers.PORTEFEUILLE, magasin.ETAT['argent']))


def s_v12_appel():
    telephone.ETAT['daron'] = 'jamais'
    telephone.ETAT['daron_cd'] = 0
    telephone._aller('tel')
    telephone.appeler_daron()
    telephone.maj(2.0)


def s_v12_appel2():
    telephone.mensonge()
    _LOG.append('V12 daron après le mensonge : %s' % telephone.ETAT['daron'])


def s_v12_verite():
    import random as _r
    ok = 0
    for k in range(2000):
        if telephone.rng.random() < .03:
            ok += 1
    telephone.ETAT['daron'] = 'jamais'
    telephone.appeler_daron()
    telephone.maj(2.0)
    telephone.verite()
    _LOG.append('V12 vérité : %s, rappel dans %d s (taux simulé %.1f %%)' % (telephone.ETAT['daron'],
                                                                            telephone.ETAT['daron_cd'], ok / 20.0))
    telephone.ETAT['daron'] = 'preuve'
    telephone.ETAT['daron_cd'] = 0


def s_v12_photo():
    telephone.fermer()
    _tp(24.95, 28.0, 0)
    _cam(-8, 8, 2.6)
    telephone.ouvrir()
    telephone._aller('photo_visee')


def s_v12_photo2():
    telephone.photo()
    _LOG.append('V12 photo : rayon nourriture cadré = %s' % telephone.ETAT['photo_rayon'])


def s_v12_photo3():
    b0 = magasin.ETAT['banque']
    telephone.envoyer_daron()
    _LOG.append('V12 photo envoyée à papa : %s ; compte %.0f -> %.0f €' % (telephone.ETAT['daron'], b0,
                                                                           magasin.ETAT['banque']))


def s_v12_joint():
    telephone.fermer()
    _v12_reset()
    roulage.ETAT['touches_test'] = None
    _roul_neuf()
    roulage.auto('tout')
    roulage._finir(False)
    for _ in range(30):
        roulage.ETAT['t'] += .05
        roulage._visuels(.05)
    roulage.entree('space')
    o = next((x for x in magasin.INV if x.p.key == 'joint_maison'), None)
    stand_up() if JS['sitting'] else None
    _tp(1.5, -26, 0)
    _cam(160, 6, 2.6)
    if o:
        magasin.selectionner(magasin.INV.index(o))
        substances.S['fume_cd'] = 0
        cannabis.taffe(o)                  # allumer
        cl0 = o.cl
        for k in range(3):
            substances.S['fume_cd'] = 0
            cannabis.taffe(o)
        cl1 = o.cl
        for k in range(200):
            cannabis.maj(.05)
        _LOG.append('V12 joint : note %s/20, %.1f -> %.1f après 3 taffes -> %.1f après 10 s ; THC %.1f (en attente %.1f) ; '
                    'part shit %.2f' % (getattr(o, 'note20', '?'), cl0, cl1, o.cl, substances.S['tafs'],
                                        cannabis.C['attente'], cannabis.C['part_shit']))


def s_portrait_joint():
    j = joueur
    p = MONDE.X[j.corps.o + Ph.MAIND]
    G.CAM_TEST[0] = ((float(p[0]) + .55, float(p[1]) + .25, float(p[2]) + .45), (float(p[0]), float(p[1]), float(p[2])), 30)
    joueur.geste, joueur.geste_dur = None, 0.0


def s_v12_beuh():
    _v12_reset()
    _tp(1.5, -26, 0)
    _cam(0, 14, 7)
    cannabis.C['dernier_seuil'] = 99.0
    substances.S['tafs'] = 15.0
    cannabis.C['part_shit'] = 0.0


def s_v12_shit():
    substances.S['tafs'] = 15.0
    cannabis.C['part_shit'] = 1.0
    cannabis.C['parano'] = .7
    cannabis.C['crane'] = .8


def s_v12_blanc():
    cannabis.C['crane'] = 0.0
    cannabis.C['parano'] = 0.0
    cannabis.C['part_shit'] = .3
    substances.S['tafs'] = 22.0
    cannabis.C['blanc_t'] = 60.0
    cannabis.C['blanc'] = .9


def s_v12_tourne():
    cannabis.C['blanc_t'] = 0.0
    cannabis.C['blanc'] = 0.0
    soiree.IV.bac = 1.6
    substances.S['tafs'] = 16.0
    cannabis.C['tourne'] = .9
    _LOG.append('V12 cartes HUD : %s' % [c[1] + ' / ' + c[3] for c in substances.cartes()])


def s_v12_crise():
    """sans habitude : enchaîner les taffes déclenche une crise blanche."""
    _v12_reset()
    soiree.IV.bac = .9
    substances.S['tafs'] = 0.0
    cannabis.C['attente'] = 24.0
    for k in range(700):
        cannabis.maj(.05)
    _LOG.append('V12 crise blanche : seuil %.1f, THC %.1f, crise %d s, blanc %.2f' % (
        cannabis.seuil_blanc(), substances.S['tafs'], cannabis.C['blanc_t'], cannabis.C['blanc']))
    t0 = substances.S['tafs']
    for k in range(1200):
        substances.maj(.05)
    _LOG.append('V12 descente : THC %.1f -> %.1f en 60 s' % (t0, substances.S['tafs']))
    cannabis.reset()
    substances.S['tafs'] = 0.0
    soiree.IV.bac = 0.0


def s_v12_tirer():
    _v12_reset()
    _donner('joint_maison', 6).allumee = True
    o = magasin.INV[-1]
    o.note20 = 17.5
    o.part_shit = .8
    magasin.selectionner(len(magasin.INV) - 1)
    cand = [p for p in NPCS if getattr(p, 'ind', None) and p.ind.get('arch') == 'teufeur' and p.etat == 'ok']
    cand = cand or [p for p in NPCS if getattr(p, 'ind', None) and p.etat == 'ok' and p.role not in ('flic',)]
    p = cand[0]
    _tp(p.x - 1.2, p.z, 90)
    _cam(60, 10, 4)
    cannabis.VEUT_TIRER[p.ind.get('arch', '')] = 1.0
    cannabis.faire_tirer(p)
    _LOG.append('V12 faire tirer (%s) : joint %.1f taffes' % (p.ind.get('arch'), o.cl))


def s_v12_comp():
    UI.fermer()
    competences.PTS['cannabis']['pts'] = 2
    game['paused'] = True
    UI.competences()


def s_v12_drogues():
    _v12_reset()
    UI.fermer()
    res = []
    for nom, f in (('coke', lambda: substances.trace(_donner('coke'))), ('taz', lambda: substances.avaler_taz(_donner('taz'))),
                   ('lsd', lambda: substances.buvard(_donner('lsd')))):
        f()
        t = 0.0
        while t < 1500:
            substances.maj(1.0)
            t += 1.0
            if nom == 'coke' and substances.S['coke_t'] <= 0:
                break
            if nom == 'taz' and substances.S['taz_t'] <= 0:
                break
            if nom == 'lsd' and substances.S['lsd_t'] <= 0:
                break
        res.append('%s %d s' % (nom, t))
    _LOG.append('V12 durées : ' + ', '.join(res))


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


# ------------------------------------------------------------------ V13
_V13 = {}


def s_v13_inv():
    _v12_reset()
    papiers.ETAT['cles'] = True
    b = [b for b in BANCS if b.in_park][0]
    _tp(b.x + b.fwd[0], b.z + b.fwd[2], b.rot)
    sit(b)
    for k in ('heinikan', 'beuh', 'feuilles', 'briquet', 'chewing', 'coke', 'taz', 'eau', 'n_banane', 'clope'):
        _donner(k)
    _LOG.append('V13 inventaire : %d objets (max %d)' % (len(magasin.INV), magasin.MAX_INV))
    o = magasin.Objet(BO.PAR_KEY['heinikan'], (joueur.x, 1, joueur.z), paye=True)
    _LOG.append('V13 11e objet accepte : %s' % (len(magasin.INV) < magasin.MAX_INV))
    o.detruire()
    magasin.selectionner(3)
    magasin.selectionner(3, basculer=True)
    _LOG.append('V13 mains vides : sel=%s tenu=%s' % (magasin.ETAT['sel'], magasin.tenu()))
    _LOG.append('V13 aides assis : %s' % [a[1] for a in aides_contexte()])
    _cam(b.rot + 160, 10, 4)


def s_v13_debout():
    objets.descendre() if objets.ETAT['monte'] else None
    if joueur.assis:
        stand_up()
    _tp(2.0, -20, 0)
    magasin.selectionner(1)
    _LOG.append('V13 aides debout : %s' % [a[1] for a in aides_contexte()])
    _LOG.append('V13 prompt debout : %s' % (nearest_interaction() or ('',))[0])


def s_v13_pak():
    _v12_reset()
    magasin.ETAT['argent'] = 50.0
    _tp(20.0, 28.0, 90)
    JS['in_pak'] = True
    magasin.ETAT['dans_pak'] = True
    r = next(r for r in D.DATA['RAYONS'] if 'snacks' in r['cats'])
    magasin.ouvrir_rayon(r)
    ps = BO.par_cat(r['cats'])[:3]
    for p in ps:
        magasin.prendre(p, r)
        for _ in range(40):
            magasin.maj(1 / 20.0)
    _LOG.append('V13 Pakpak multi-achat : %d objets, catalogue encore ouvert : %s' % (len(magasin.INV), UI.page))


def s_v13_cles():
    _v12_reset()
    papiers.ETAT['cles'] = True
    papiers.ETAT['test_chute'] = True
    soiree.IV.bac = 3.0
    _tp(2.0, -20, 0)
    for k in range(80):
        joueur.etat = 'ok'
        papiers.a_chute(joueur)
        if not papiers.ETAT['cles']:
            break
    soiree.IV.bac = 0.0
    _LOG.append('V13 clés perdues : %s, au sol : %s' % (not papiers.ETAT['cles'], [t['type'] for t in papiers.AU_SOL]))
    import appart
    _tp(appart.PORTE_RUE[0], appart.PORTE_RUE[1], 0)
    _LOG.append('V13 porte sans clés : %s' % (nearest_interaction() or ('',))[0])
    substances.S['trace_cd'] = 0
    c0 = substances.S['coke_t']
    substances.trace(_donner('coke'))
    _LOG.append('V13 coke sans clés refusée : %s' % (substances.S['coke_t'] == c0))
    papiers.ouvrir_portefeuille()


def s_v13_cles2():
    UI.fermer()
    papiers.ETAT['cles'] = True
    papiers.AU_SOL[:] = [t for t in papiers.AU_SOL if t['type'] != 'cles']


def s_v13_gum():
    _v12_reset()
    combat.PV['pv'] = 100.0
    substances.S['gum_t'] = 0.0
    substances.avaler_taz(_donner('taz'))
    for _ in range(600):
        substances.maj(1.0)
    p1 = combat.PV['pv']
    combat.PV['pv'] = 100.0
    substances.S['taz_t'] = 0
    for _ in range(30):
        substances.maj(10.0)
    substances.avaler_taz(_donner('taz'))
    substances.macher(_donner('chewing'))
    for _ in range(200):
        substances.maj(1.0)
    _LOG.append('V13 taz sans chewing-gum : PV %d (-%d max 20) ; avec chewing-gum : PV %d (gum %.0f s)'
                % (p1, 100 - p1, combat.PV['pv'], substances.S['gum_t']))
    p = next(q for q in NPCS if getattr(q, 'ind', None) and q.etat == 'ok')
    magasin.ETAT['argent'] = 100.0
    n0 = len(magasin.INV)
    substances.menu_pochtar(p)
    substances.menu_pochtar(p, 1)
    substances.acheter_dealer(p, substances.TAZ, 4)
    UI.fermer()
    po = magasin.INV[-1]
    a0 = magasin.ETAT['argent']
    substances.S['taz_tol'] = 0.0
    substances.avaler_taz(po)
    _LOG.append('V13 pochtar de 4 : payé %.0f €, objet %s x%d après un taz (encore dans l\'inventaire : %s)' % (
        100 - a0, po.p.key, po.cl, po in magasin.INV))
    _LOG.append('V13 carte taz : %s' % [c[3] for c in substances.cartes() if 'taz' in c[0].lower() or 'Taz' in c[1]])
    combat.PV['pv'] = 100.0


def s_v13_enceinte():
    _v12_reset()
    combat.PV['pv'] = 100.0
    gi = next(i for i, g in enumerate(gens.GROUPES) if g.get('enceinte_ent') is not None)
    gr = gens.GROUPES[gi]
    e = gr['enceinte_ent']
    _tp(e.x + .9, e.z, -90)
    it = gens.interactions_enceintes(joueur)
    _LOG.append('V13 enceinte : interaction %s' % [x[1] for x in it])
    gens.voler_enceinte(gi)
    _V13['gi'] = gi
    _LOG.append('V13 enceinte volée : inv=%s, en bagarre : %d' % ([o.p.key for o in magasin.INV],
                len([b for b in combat.BAGARRES if getattr(b[0], 'groupe', None) == gi])))
    soiree.appuyer()
    _tp(e.x + 5, e.z + 2, 90)
    _cam(250, 18, 6)


def s_v13_enceinte2():
    gi = _V13['gi']
    _LOG.append('V13 pendant la poursuite (30 s) : PV %d, enceinte déjà reprise : %s' % (
        combat.PV['pv'], not gens.GROUPES[gi].get('volee')))
    if not gens.GROUPES[gi].get('volee'):
        gens.voler_enceinte(gi)
    p = next(p for p in gens.GROUPES[gi]['membres'] if p.etat == 'ok')
    _tp(p.x + 1.0, p.z, -90)
    combat.frappe_pnj(p, 8)
    _LOG.append('V13 frappé par le groupe : PV %d, enceinte reprise : %s' % (
        combat.PV['pv'], gens.a_enceinte_de(gi) is None and not gens.GROUPES[gi].get('volee')))
    combat.PV['pv'] = 100.0


def s_v13_ecrase():
    _v12_reset()
    combat.PV['pv'] = 100.0
    combat.PV['assomme'] = 0
    renverse_joueur()
    _LOG.append('V13 écrasé : PV %d' % combat.PV['pv'])
    m0 = getattr(G, 'TEST_MORTS', 0)
    renverse_joueur()
    renverse_joueur()
    _LOG.append('V13 mort à 0 PV : %s' % (getattr(G, 'TEST_MORTS', 0) > m0))
    combat.PV['pv'] = 100.0


def s_v13_mort():
    UI.mort('Renversé par une voiture', combat.MAD['score'], combat.titre_madness(), lambda: None, lambda: None)


def s_v13_mort2():
    UI.fermer()
    game['started'] = True
    UI.hud(True)


def _joint_en_main():
    o = _donner('joint_maison', 6)
    o.allumee = True
    o.note20 = 14.0
    o.part_shit = .3
    magasin.selectionner(len(magasin.INV) - 1)
    return o


def s_v13_refus():
    _v12_reset()
    o = _joint_en_main()
    res = {}
    for arch in ('cadre', 'mamie', 'sportif', 'teufeur', 'touriste'):
        ps = [p for p in NPCS if getattr(p, 'ind', None) and p.ind.get('arch') == arch and p.etat == 'ok'
              and p.role not in ('flic', 'videur')]
        if not ps:
            continue
        p = ps[0]
        _tp(p.x - 1.2, p.z, 90)
        cannabis.STATS.clear()
        ok = 0
        for k in range(40):
            p.ind['deja'].discard('tirer')
            p.ind['relation'] = 0
            o.cl = 6
            n0 = sum(cannabis.STATS.values())
            cannabis.faire_tirer(p)
            if sum(cannabis.STATS.values()) == n0:
                ok += 1
            UI.fermer()
            combat.fin_bagarre(p)
        res[arch] = 'tire %d/40 %s' % (ok, dict(cannabis.STATS))
    _LOG.append('V13 faire tirer : %s' % res)
    p = next(p for p in NPCS if getattr(p, 'ind', None) and p.ind.get('arch') == 'cadre' and p.etat == 'ok'
             and p.role not in ('flic', 'videur'))
    _tp(p.x - 1.2, p.z, 90)
    _cam(60, 10, 4)
    p.ind['deja'].discard('tirer')
    p.ind['agr'] = .9
    cannabis.VEUT_TIRER['cadre'] = 0.0
    cannabis._refus(p, 'cadre')
    cannabis.VEUT_TIRER['cadre'] = .12


def s_v13_demande():
    _v12_reset()
    _joint_en_main()
    _tp(2.0, -20, 0)
    p = next(p for p in NPCS if getattr(p, 'ind', None) and cannabis._demandeur_ok(p, joueur) is not None
             and cannabis.VEUT_TIRER.get(p.ind.get('arch'), 0) >= .45 and p.etat == 'ok'
             and p.role not in ('flic', 'videur', 'danseur') and not getattr(p, 'assis', False)
             and getattr(p, 'cible_file', None) is None and not (-32 < p.x < -12 and 8 < p.z < 36)
             and not (14 < p.x < 30 and 16 < p.z < 36))
    _tp(p.x - 5.0, p.z, 90)
    for q in NPCS:
        if getattr(q, 'ind', None):
            q.ind['deja'].discard('demande')
    cannabis.DEM.update(test=True, t=0.0, p=None, ouvert=False)
    _V13['dem'] = p
    _cam(70, 14, 6)


def s_v13_demande2():
    d = cannabis.DEM
    _LOG.append('V13 demande spontanée : %s vient demander « %s », dialogue ouvert : %s (page %s)' % (
        d['p'].ind['prenom'] if d['p'] else None, d['quoi'], d['ouvert'], UI.page))


def s_v13_demande3():
    UI.fermer()
    cannabis.DEM.update(test=False, p=None, ouvert=False)
    p = _V13['dem']
    _v12_reset()
    br = _donner('briquet')
    fe = _donner('feuilles')
    tb = _donner('puebla')
    f0, t0 = fe.cl, tb.cl
    out = []
    for quoi, o in (('feuilles', fe), ('tabac_rouler', tb), ('briquet', br)):
        cannabis._demander(p, quoi)
        cannabis._donne(p, quoi, o)
        out.append(quoi)
    cannabis._dit_non(p, 'taffe')
    _LOG.append('V13 dépanner : feuilles %d→%d, tabac %.0f→%.0f, briquet encore là : %s, relation %d' % (
        f0, fe.cl, t0, tb.cl, br in magasin.INV, p.ind['relation']))
    UI.fermer()


def portrait_v13_objets():
    """le taz (sachet + cachet bleu) et la vodka givrée, de près."""
    _v12_reset()
    stand_up() if JS['sitting'] else None
    _tp(1.5, -27, 0)
    out = []
    for i, (cle, x, n) in enumerate((('taz', 2.95, 1), ('taz', 3.01, 10), ('greygoose', 3.12, 0))):
        p = substances.TAZ if cle == 'taz' else BO.PAR_KEY[cle]
        o = magasin.Objet(p, (x, 1.1, -24.0), paye=True)
        if n > 1:
            o.cl = n
            substances.remodeler_taz(o)
        o.etat = 'anim'
        o.ent.rotation = (0, 180, 0)
        o.ent.position = (x, 1.1, -24.0)
        out.append(o)
    G.CAM_TEST[0] = ((3.0, 1.17, -24.55), (3.0, 1.13, -24.0), 22)
    _LOG.append('V13 pochtar : prix 1..10 = %s' % [substances.prix_pochtar(n) for n in range(1, 11)])
    _V13['objets'] = out


def portrait_v13_taz():
    G.CAM_TEST[0] = ((2.83, 1.2, -24.36), (2.95, 1.118, -24.0), 7)


def portrait_v13_ecusson():
    for o in _V13.get('objets', []):
        o.detruire()
    q = next((p for p in NPCS if getattr(p, 'ind', None) and p.ind.get('L', {}).get('ecusson') and p.etat == 'ok'), None)
    if q is None:
        q = next(p for p in NPCS if getattr(p, 'ind', None) and p.etat == 'ok' and p.role not in ('flic',))
    _LOG.append('V13 écusson : PNJ avec écusson trouvé : %s (%d au total)' % (
        bool(q.ind.get('L', {}).get('ecusson')), len([p for p in NPCS if getattr(p, 'ind', None) and p.ind.get('L', {}).get('ecusson')])))
    a = math.radians(q.yaw + 90)
    G.CAM_TEST[0] = ((q.x + math.sin(a) * 1.1, 1.45, q.z + math.cos(a) * 1.1), (q.x, 1.3, q.z), 34)


def portrait_plan_club():
    _v12_reset()
    _tp(-22.0, 20.0, 0)
    JS['in_club'] = True
    G.CAM_TEST[0] = ((-24.0, 70.0, 22.0), (-24.0, 0.0, 22.05), 34)


def portrait_plan_quartier():
    JS['in_club'] = True
    G.CAM_TEST[0] = ((-30.0, 130.0, 25.0), (-30.0, 0.0, 25.05), 50)


def _log_depth():
    try:
        fm = camera.filter_manager
        _LOG.append('DEPTH bits : fenêtre %d, buffer du shader écran %s' % (
            base.win.get_fb_properties().get_depth_bits(),
            [b.get_fb_properties().get_depth_bits() for b in fm.buffers]))
    except Exception as e:
        _LOG.append('DEPTH ? %s' % e)


def portrait_clip_rue():
    """le long des façades, loin (là où les détails collés aux murs peuvent scintiller)."""
    _v12_reset()
    _log_depth()
    camera.clip_plane_near = .05
    G.CAM_TEST[0] = ((-8.0, 1.7, -32.0), (-11.0, 3.0, 30.0), 50)


def portrait_clip_rue2():
    camera.clip_plane_near = .2
    G.CAM_TEST[0] = ((-8.0, 1.7, -32.0), (-11.0, 3.0, 30.0), 50)


def portrait_clip_route():
    camera.clip_plane_near = .05
    G.CAM_TEST[0] = ((-60.0, 1.7, 40.0), (60.0, 4.0, 60.0), 50)


def portrait_clip_fin():
    camera.clip_plane_near = .2


# ------------------------------------------------------------------ V14 (lot 2) : fumer à la bouche, briquet...
def _fumeurs(yaw_pnj=90.0):
    _v12_reset()
    CFG['premiere_personne'] = False
    stand_up() if JS['sitting'] else None
    _tp(2.0, -20.0, 90)
    c = _donner('cigarette')
    c.allumee = True
    magasin.selectionner(len(magasin.INV) - 1)
    joueur.geste, joueur.gt, joueur.geste_dur = 'fume', .55, 999.0
    q = _portrait_gens()[0]
    q.role, q.retour, q.fige = 'idle', False, 999.0
    q.x, q.z, q.yaw = 3.3, -20.0, -90.0
    q.home = (q.x, q.z, q.yaw)
    q.corps.placer((q.x, 0, q.z), q.yaw)
    G.gens.lacher_main(q)
    G.gens.objet_main(q, 'clope')
    q.geste, q.gt, q.geste_dur = 'fume_g', .55, 999.0
    _V13['fumeur'] = q


def portrait_fumer():
    _fumeurs()
    G.CAM_TEST[0] = ((2.65, 1.45, -23.2), (2.65, 1.35, -20.0), 46)


def _cam_visage(p, cote=.45, dist=1.0, h=None):
    if h is None:
        h = float(MONDE.X[p.corps.o + Ph.TETE][1]) - .05
    a = math.radians(p.yaw)
    fx, fz = math.sin(a), math.cos(a)
    sx, sz = fz, -fx
    G.CAM_TEST[0] = ((p.x + fx * dist + sx * cote, h + .08, p.z + fz * dist + sz * cote), (p.x, h - .02, p.z), 32)


def portrait_fumer2():
    joueur.gt = .55
    _V13['fumeur'].gt = .55
    _LOG.append('V14b fumeurs : yaw joueur %.0f, yaw PNJ %.0f, debug %s, prop_clope %s' % (
        joueur.yaw, _V13['fumeur'].yaw, PS.DEBUG_CLOPE, getattr(joueur.rig, 'prop_clope', None)))
    _cam_visage(joueur, cote=-.55, dist=.9)


def portrait_fumer3():
    joueur.gt = .55
    _V13['fumeur'].gt = .55
    _cam_visage(_V13['fumeur'], cote=.55, dist=.9)


def portrait_fumer_fp():
    G.CAM_TEST[0] = None
    CFG['premiere_personne'] = True
    cam_state.update(yaw=90.0, pitch=0.0)


def portrait_fumer_fp2():
    joueur.geste, joueur.gt, joueur.geste_dur = 'fume', .5, 999.0


def portrait_fumer_fin():
    CFG['premiere_personne'] = False
    joueur.geste, joueur.geste_dur = None, 0.0


def s_briquet():
    _v12_reset()
    CFG['premiere_personne'] = False
    _tp(2.0, -20.0, 90)
    b = _donner('briquet')
    b.essence = 1.0
    magasin.selectionner(len(magasin.INV) - 1)
    soiree.appuyer()
    _LOG.append('V14b briquet : flamme %s, aide %s' % (getattr(b, 'flamme_on', None),
                [a[1] for a in aides_contexte()][:1]))
    _V13['briquet'] = b
    hy = float(MONDE.X[joueur.corps.o + Ph.TETE][1])
    _cam_visage(joueur, cote=.5, dist=1.4, h=hy - .25)


def s_briquet2():
    b = _V13['briquet']
    e0 = b.essence
    for _ in range(600):                     # 10 minutes de flamme
        briquet.maj(1.0)
    e1 = b.essence
    soiree.relacher()
    c = _donner('cigarette')
    briquet.utiliser_pour_allumer()
    b.essence = 0.0
    ok = briquet.utiliser_pour_allumer()
    _LOG.append('V14b briquet : essence %.0f %% -> %.0f %% après 10 min de flamme, éteint au relâché %s, vide : allumer %s'
                % (100 * e0, 100 * e1, not getattr(b, 'flamme_on', False), ok))
    b.essence = 1.0


def portrait_trous():
    _v12_reset()
    CFG['premiere_personne'] = False
    _tp(2.0, -20.0, 90)
    competences.NIC['trous'] = 0
    for _ in range(6):
        competences.trou_boulette()
    hy = float(MONDE.X[joueur.corps.o + Ph.TETE][1])
    _cam_visage(joueur, cote=.25, dist=.75, h=hy - .38)


def _livraison_jusqua(etape, tmax=40.0):
    t = 0.0
    while livraison.ETAT['etape'] != etape and t < tmax:
        livraison.maj(1 / 30)
        t += 1 / 30
    return t


def portrait_livraison1():
    _v12_reset()
    CFG['premiere_personne'] = False
    papiers.retirer('a4')
    magasin.ETAT['argent'] = 100.0
    _tp(10.0, 41.4, 0)
    telephone.acheter('a4')
    a0 = magasin.ETAT['argent']
    telephone.maj(31.0)
    _LOG.append('V14c livraison : commande -> étape %s, argent %.0f' % (livraison.ETAT['etape'], a0))
    livraison.maj(.1)                       # il part : la suite se joue en vraies images
    G.CAM_TEST[0] = ((10.0 - 3.6, 1.8, 43.15 - 3.6), (10.2, .8, 43.15), 50)


def portrait_livraison1b():
    v = livraison.ETAT['v']
    _LOG.append('V14c livraison : après les images à x %.2f z %.2f (joueur x %.1f), étape %s, objectif %s, pose %s'
                % (v.x, v.z, joueur.x, livraison.ETAT['etape'], (objectif() or ('?',))[0],
                   livraison.ETAT['p'].pose_courante()))


def portrait_livraison2():
    v = livraison.ETAT['v']
    _tp(v.x + .1, v.z - 1.15, 0)
    its = [c[1] for c in livraison.interactions(joueur)]
    livraison.recuperer()
    for _ in range(12):
        livraison.maj(1 / 30)
    e = livraison.ETAT['enveloppe']
    _LOG.append('V14c livraison : interactions %s, étape %s, enveloppe %s, mains %s / %s' % (
        its, livraison.ETAT['etape'], e and tuple(round(c, 2) for c in e.position),
        tuple(round(c, 2) for c in livraison.ETAT['p'].rig.main_d), tuple(round(c, 2) for c in joueur.rig.main_d)))
    G.CAM_TEST[0] = ((v.x + 2.1, 1.55, v.z - 2.4), (v.x - .1, 1.05, v.z - .5), 40)


def portrait_livraison3():
    for _ in range(40):
        livraison.maj(1 / 30)
    _LOG.append('V14c livraison : carte a4 %s, étape %s' % (papiers.a_carte('a4'), livraison.ETAT['etape']))
    _livraison_jusqua('off')
    _LOG.append('V14c livraison : reparti, étape %s, mob cachée %s' % (livraison.ETAT['etape'],
                not livraison.ETAT['v'].root.enabled))
    papiers.retirer('dechiree')
    magasin.ETAT['argent'] = 100.0
    _tp(-20.0, 41.4, 0)
    telephone.acheter('dechiree')
    telephone.maj(31.0)
    livraison.maj(.1)
    _livraison_jusqua('attend')
    a1 = magasin.ETAT['argent']
    for _ in range(80):
        livraison.maj(1.0)
    _livraison_jusqua('off')
    _LOG.append('V14c livraison ratée : argent %.0f -> %.0f, carte %s, étape %s' % (
        a1, magasin.ETAT['argent'], papiers.a_carte('dechiree'), livraison.ETAT['etape']))
    G.CAM_TEST[0] = None


def _reset_subs():
    S = substances.S
    S.update(tafs=0.0, coke_t=0.0, coke_chat=0.0, taz_t=0.0, taz_force=0.0, lsd_t=0.0, lsd_dur=0.0, pop_t=0.0,
             pop_tete=0.0, coke_down=0.0)


def s_demarche():
    """V14 : reponse de la direction a un virage a 90 degres pour chaque substance."""
    _v12_reset()
    _tp(2.0, -20.0, 0)
    S = substances.S
    profils = [('sobre', {}, {}), ('alcool', {}, dict(derive=.8, trebuche=.3)), ('joint', dict(tafs=20.0), {}),
               ('coke', dict(coke_t=100.0, coke_monte=0.0), {}),
               ('taz', dict(taz_t=substances.DUREE_TAZ - 120, taz_force=1.0), {}),
               ('lsd', dict(lsd_t=500.0, lsd_dur=720.0), {}), ('poppers', dict(pop_t=30.0, pop_tete=4.0), {})]
    t0 = game['t']
    res = []
    for nom, sub, fx_ in profils:
        _reset_subs()
        S.update(sub)
        demarche.ETAT.update(buf=[], d=[0.0, 1.0], dv=[0.0, 0.0], bloque_t=0.0, bloque_cd=999.0)
        f = dict(derive=0.0, trebuche=0.0)
        f.update(fx_)
        dt = 1 / 60
        rep50, maxang, n_ = None, 0.0, 0
        for i in range(180):
            game['t'] = t0 + 1000 + i * dt
            wx, wz = (0.0, 1.0) if i < 60 else (1.0, 0.0)
            joueur.vx = joueur.vz = 0.0
            ox, oz, ol, vm, km = demarche.appliquer(joueur, wx, wz, 1.0, False, dt, True, f)
            if i >= 60:
                a = math.degrees(math.atan2(ox, oz))
                if rep50 is None and a > 45:
                    rep50 = (i - 60) * dt
                maxang = max(maxang, a)
        res.append('%s : 50%% du virage en %s s, angle max %.0f°, vitesse x%.2f, réactivité x%.2f, %s' % (
            nom, '%.2f' % rep50 if rep50 is not None else 'jamais', maxang, vm, km, demarche.resume(f)))
    game['t'] = t0
    _reset_subs()
    for r in res:
        _LOG.append('V14c démarche ' + r)


def portrait_carte():
    _v12_reset()
    G.CAM_TEST[0] = ((0.0, 150.0, 8.0), (0.0, 0.0, 8.5), 75)


def portrait_carte_fin():
    G.CAM_TEST[0] = None


_DEL_POS = dict(poubelle=(11.0, -12.0, 90), sous_voiture=(21.3, 6.0, -90), calin=(16.9, -11.0, -90),
                arbre=(18.0, -6.5, -90), roi=(19.6, -17.0, -90), reflet=(23.0, -19.9, 0), pigeons=(20.0, -21.6, 180),
                applaudir=(5.0, 42.3, 0), stop=(5.0, 42.3, 0))
_DEL_SUBS = dict(poubelle='joint', sous_voiture='alcool', calin='taz', arbre='joint', roi='coke', reflet='lsd',
                 pigeons='joint', applaudir='taz', stop='lsd', vitrine='coke', avion='taz', etoiles='lsd',
                 ange='alcool', pompes='coke', salto='coke', air_guitar='coke', poule='alcool', loup='alcool',
                 mains='lsd', machoire='taz', tourner='taz', statue='joint', chanter='alcool', philo='joint',
                 massage='taz')


def _del_subs(quoi):
    _reset_subs()
    soiree.IV.bac = 0.0
    S = substances.S
    if quoi == 'alcool':
        soiree.IV.bac = 1.3
    elif quoi == 'joint':
        S['tafs'] = 14.0
    elif quoi == 'coke':
        S.update(coke_t=100.0, coke_monte=0.0)
    elif quoi == 'taz':
        S.update(taz_t=substances.DUREE_TAZ - 120, taz_force=1.0)
    elif quoi == 'lsd':
        S.update(lsd_t=500.0, lsd_dur=720.0)


def _del_scene(did, cam=True):
    def f():
        _v12_reset()
        CFG['premiere_personne'] = False
        _del_subs(_DEL_SUBS[did])
        lieu = delires.DEFS[did][2]
        if did in _DEL_POS:
            x, z, y = _DEL_POS[did]
            _tp(x, z, y)
        elif lieu == 'vitrine':
            nom, pos = D.DATA['boutiques'][1]
            best = None
            for dx, dz in ((1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3)):
                x, z = objets.statique(pos[0] + dx, pos[2] + dz, .3)
                if abs(x - pos[0] - dx) + abs(z - pos[2] - dz) < .05:
                    best = (x, z)
                    break
            _tp(best[0], best[1], 0)
        elif lieu == 'pnj':
            cands = [q for q in NPCS if q.role == 'passant' and getattr(q, 'ind', None) and q.etat == 'ok'
                     and abs(q.x) < 40 and q.z < 40]
            q = cands[0]
            q.fige = 30.0
            a = math.radians(q.yaw)
            _tp(q.x + math.sin(a) * 1.2, q.z + math.cos(a) * 1.2, q.yaw + 180)
            if did == 'massage':
                q.ind['relation'] = 2
        else:
            _tp(2.0, -20.0, 0)
        dispo = [d for d, c in delires.disponibles()]
        ok = delires.lancer(did) if did in dispo else False
        _LOG.append('V14d délire %s : proposé %s, lancé %s, %d idées ici' % (did, did in dispo, ok, len(dispo)))
        j = joueur
        if cam:
            a = math.radians(j.yaw)
            for da in (.7, -.7, 1.4, -1.4, 2.4, -2.4, 3.14):
                ex, ez = j.x + math.sin(a + da) * 3.3, j.z + math.cos(a + da) * 3.3
                sx, sz = objets.statique(ex, ez, .4)
                libre = abs(sx - ex) + abs(sz - ez) < .02 and not any(
                    b[0] - .3 < ex < b[3] + .3 and b[2] - .3 < ez < b[5] + .3 and b[4] > 1.2 for b in CAM_BOXES)
                if libre:
                    break
            yc = .9 if did not in ('etoiles', 'ange', 'sous_voiture', 'pompes') else .3
            ey = 1.7
            if did == 'sous_voiture':
                v = delires.ETAT['cible']
                s_ = 1.0 if j.x >= v[0] else -1.0
                ex, ez, ey, yc = j.x + s_ * 2.6, j.z + 1.4, .55, .25
            elif did == 'salto':
                yc = 1.5
            elif did == 'ange':
                ex, ez, ey = j.x + .01, j.z, 3.6
            G.CAM_TEST[0] = ((ex, ey + delires.ETAT['y'], ez), (j.x, yc + delires.ETAT['y'], j.z), 50)
        else:
            G.CAM_TEST[0] = None
    f.__name__ = 'delire_' + did
    return f


def _del_fin():
    if delires.actif():
        _LOG.append('V14d délire fin : %s encore actif à u=%.1f, y %.2f' % (delires.ETAT['actif'], delires.ETAT['u'],
                                                                       joueur.y))
    delires.arreter()
    _reset_subs()
    soiree.IV.bac = 0.0
    G.CAM_TEST[0] = None


SCENES_V14D = [(_del_scene(d), 45 if d not in ('salto', 'tourner') else (15 if d == 'salto' else 70), 'portrait_delire_' + d)
               for d in ('poubelle', 'sous_voiture', 'calin', 'arbre', 'roi', 'reflet', 'pigeons', 'applaudir',
                         'stop', 'vitrine', 'avion', 'etoiles', 'ange', 'pompes', 'salto', 'air_guitar', 'poule',
                         'loup', 'mains', 'machoire', 'tourner', 'statue', 'chanter', 'philo', 'massage')] + \
    [(_del_scene('etoiles', cam=False), 40, 'portrait_delire_ciel'), (_del_fin, 2, 'delire_fin')]


def _pnj_hd():
    cands = [q for q in NPCS if q.role == 'passant' and getattr(q, 'ind', None) and q.etat == 'ok'
             and abs(q.x) < 30 and -30 < q.z < 40 and isinstance(q.rig, PS.SkinRig)]
    return cands[1]


def portrait_hd():
    _v12_reset()
    q = _pnj_hd()
    q.fige = 60.0
    _V13['hd'] = q
    a = math.radians(q.yaw)
    fx, fz = math.sin(a), math.cos(a)
    _tp(q.x + fx * 4.0, q.z + fz * 4.0, q.yaw + 180)
    G.CAM_TEST[0] = ((q.x + fx * 1.9 + fz * .4, 1.3, q.z + fz * 1.9 - fx * .4), (q.x, .85, q.z), 50)


def portrait_hd_main():
    q = _V13['hd']
    md = q.rig.main_d
    a = math.radians(q.yaw)
    fx, fz = math.sin(a), math.cos(a)
    sx, sz = fz, -fx
    G.CAM_TEST[0] = ((md[0] + fx * 1.3 + sx * .7, md[1] + .2, md[2] + fz * 1.3 + sz * .7), (md[0], md[1] - .07, md[2]), 11)
    n_hd = sum(1 for p in PERSOS if isinstance(p.rig, PS.SkinRig) and p.rig.hd)
    n = sum(1 for p in PERSOS if isinstance(p.rig, PS.SkinRig))
    _LOG.append('V14e LOD : %d persos détaillés sur %d (ce PNJ : %s) main %s pnj %.1f %.1f' % (n_hd, n, q.rig.hd, md, q.x, q.z))


def portrait_hd_pieds():
    q = _V13['hd']
    a = math.radians(q.yaw)
    fx, fz = math.sin(a), math.cos(a)
    G.CAM_TEST[0] = ((q.x + fx * .9 + fz * .5, .45, q.z + fz * .9 - fx * .5), (q.x, .12, q.z), 45)


def portrait_hd_loin():
    q = _V13['hd']
    a = math.radians(q.yaw)
    fx, fz = math.sin(a), math.cos(a)
    G.CAM_TEST[0] = ((q.x + fx * 22, 3.0, q.z + fz * 22), (q.x, 1.0, q.z), 50)


def portrait_hd_loin2():
    q = _V13['hd']
    _LOG.append('V14e LOD : de loin, ce PNJ détaillé = %s' % q.rig.hd)
    q.fige = 0.0
    G.CAM_TEST[0] = None


def portrait_joueur_mains():
    _v12_reset()
    CFG['premiere_personne'] = False
    _tp(2.0, -20.0, 0)
    G.CAM_TEST[0] = ((3.4, 1.05, -18.8), (2.36, .78, -19.98), 14)


def portrait_joueur_mains_fin():
    G.CAM_TEST[0] = None


SCENES_V14E = [(portrait_hd, 20, 'portrait_hd'), (portrait_hd_main, 4, 'portrait_hd_main'), (portrait_hd_pieds, 3, 'portrait_hd_pieds'),
               (portrait_hd_loin, 4, 'portrait_hd_loin'), (portrait_hd_loin2, 2, 'portrait_hd_loin2'),
               (portrait_joueur_mains, 12, 'portrait_joueur_mains'), (portrait_joueur_mains_fin, 1, 'portrait_joueur_mains_fin')]


def _act_scene(sid):
    def f():
        _v12_reset()
        if sid == 'papi':
            q = papi
        else:
            q = activites.PAR_ID[sid]['m'][0]
        a = math.radians(q.yaw)
        fx, fz = math.sin(a), math.cos(a)
        _tp(q.x + fx * 5.0 + fz * 1.5, q.z + fz * 5.0 - fx * 1.5, q.yaw + 180)
        G.CAM_TEST[0] = None
        _V13['act'] = q
        _V13['act_sid'] = sid
    f.__name__ = 'act_' + sid
    return f


def _act_cam():
    q = _V13['act']
    sid = _V13['act_sid']
    a = math.radians(q.yaw)
    fx, fz = math.sin(a), math.cos(a)
    d = 3.2 if sid not in ('chien', 'dispute', 'vomi') else 4.2
    ex, ez = q.x + fx * d + fz * 1.6, q.z + fz * d - fx * 1.6
    if sid == 'balayeur':
        ex, ez = q.x + fx * d - fz * 1.8, q.z + fz * d + fx * 1.8
    _LOG.append('V14f cam %s : pnj %.1f %.1f yaw %.0f, joueur %.1f %.1f, rôle %s' % (sid, q.x, q.z, q.yaw, joueur.x, joueur.z, q.role))
    if sid == 'chien':
        sc = activites.PAR_ID['chien']
        mx, mz = (q.x + sc['cx']) / 2, (q.z + sc['cz']) / 2
        G.CAM_TEST[0] = ((mx - 1.0, 2.2, mz - 4.5), (mx, .6, mz), 50)
        return
    G.CAM_TEST[0] = ((ex, 1.75, ez), (q.x, .95 if sid != 'manche' else .5, q.z), 50)


def _act_log():
    q = _V13['act']
    _LOG.append('V14f activité %s : « %s », pose %s, étiquette %s' % (
        getattr(q, 'nom_pnj', '') or q.ind.get('prenom', '?'), activites.activite_de(q), q.pose_act if hasattr(q, 'pose_act') else None,
        activites.ET['lab'].text if activites.ET['lab'] is not None and activites.ET['lab'].enabled else None))
    G.CAM_TEST[0] = None


SCENES_V14F = [sc for sid in ('balayeur', 'musicien', 'joggeur', 'chien', 'touriste', 'telephone', 'dispute', 'vomi',
                              'vtc', 'manche', 'jongleur', 'lacets', 'roses', 'papi')
               for sc in ((_act_scene(sid), 40, 'act_' + sid), (_act_cam, 4, 'portrait_act_' + sid))] + \
    [(_act_log, 1, 'act_fin')]


def portrait_galerie():
    """V14 : 8 PNJ différents côte à côte (diversité, accessoires, pas de clipping), qui te regardent."""
    _v12_reset()
    vus, choix = set(), []
    for q in NPCS:
        ind = getattr(q, 'ind', None)
        if not ind or not isinstance(q.rig, PS.SkinRig) or q.role in ('danseur', 'dj', 'rider'):
            continue
        cle = (ind['arch'], q.L['tenue'])
        if cle in vus:
            continue
        vus.add(cle)
        choix.append(q)
        if len(choix) >= 8:
            break
    _V13['galerie'] = choix
    for k, q in enumerate(choix):
        q.fige = 120.0
        q.x, q.z, q.yaw = -4.2 + k * 1.2, -12.0, 0.0
        q.vx = q.vz = 0.0
        q.corps.placer((q.x, 0, q.z), 0.0)
        q.home = (q.x, q.z, 0.0)
    _tp(0.0, -6.0, 180)
    G.CAM_TEST[0] = ((0.0, 1.55, -6.6), (0.0, 1.0, -12.0), 62)
    _LOG.append('V14g galerie : %s' % [(q.ind['arch'], q.L['tenue'], sorted(a for a in q.L['acc'] if a in (
        'montre', 'bracelets', 'bagues', 'boucles', 'piercing', 'ecouteurs', 'banane', 'collier', 'tatouage',
        'taches', 'grain', 'vernis', 'bandes'))) for q in choix])


def portrait_galerie_dos():
    G.CAM_TEST[0] = ((0.0, 1.55, -17.4), (0.0, 1.0, -12.0), 62)


def portrait_galerie_visages():
    ch = _V13['galerie']
    for k, q in enumerate(ch[:4]):
        expressions.humeur(q, ['joie', 'neutre', 'surprise', 'mefiant'][k], 30)
    q = ch[1]
    G.CAM_TEST[0] = ((q.x + .6, 1.62, -12.0 + 3.0), (q.x + .6, 1.45, -12.0), 24)


def portrait_galerie_visage1():
    q = _V13['galerie'][2]
    hy = float(MONDE.X[q.corps.o + Ph.TETE][1])
    G.CAM_TEST[0] = ((q.x, hy + .02, -12.0 + 1.6), (q.x, hy - .03, -12.0), 22)


def portrait_galerie_mains():
    q = _V13['galerie'][3]
    md = q.rig.main_d
    G.CAM_TEST[0] = ((md[0] + .9, md[1] + .1, md[2] + 1.0), (md[0], md[1] - .07, md[2]), 14)


def portrait_galerie_fin():
    for q in _V13['galerie']:
        q.fige = 0.0
    G.CAM_TEST[0] = None


SCENES_V14G = [(portrait_galerie, 30, 'portrait_galerie'), (portrait_galerie_dos, 4, 'portrait_galerie_dos'),
               (portrait_galerie_visages, 20, 'portrait_galerie_visages'), (portrait_galerie_visage1, 6, 'portrait_galerie_visage1'),
               (portrait_galerie_mains, 4, 'portrait_galerie_mains'), (portrait_galerie_fin, 1, 'portrait_galerie_fin')]


def _pnj_avec(acc, n=0):
    k = 0
    for q in NPCS:
        if getattr(q, 'ind', None) and isinstance(q.rig, PS.SkinRig) and acc in q.L['acc'] and q.role not in (
                'danseur', 'dj', 'rider'):
            if k == n:
                return q
            k += 1
    return None


def _cadrer_acc(acc, dist=1.6, h=.95, fov=30, n=0):
    _v12_reset()
    q = _pnj_avec(acc, n)
    if q is None:
        _LOG.append('V14g personne avec %s' % acc)
        return
    q.fige = 30.0
    xs = {'banane': -3.0, 'collier': 0.5, 'montre': 4.0, 'tatouage': 7.5}
    q.x, q.z, q.yaw = xs.get(acc, 2.0), -14.0, 0.0
    q.vx = q.vz = 0.0
    q.corps.placer((q.x, 0, q.z), 0.0)
    _tp(q.x + .5, q.z + 6.0, 180)
    G.CAM_TEST[0] = ((q.x + .5, h + .25, q.z + dist + 1.2), (q.x, h, q.z), fov * .8)
    _LOG.append('V14g %s : %s %s' % (acc, q.ind['arch'], q.L['tenue']))


def portrait_acc_banane():
    _cadrer_acc('banane', 2.2, .75, 34)


def portrait_acc_collier():
    _cadrer_acc('collier', 1.5, 1.25, 28)


def portrait_acc_montre():
    _cadrer_acc('montre', 1.6, .85, 26)


def portrait_acc_tatouage():
    _cadrer_acc('tatouage', 1.8, 1.1, 30)


def portrait_acc_fin():
    G.CAM_TEST[0] = None


SCENES_V14G += [(portrait_acc_banane, 20, 'portrait_acc_banane'), (portrait_acc_collier, 20, 'portrait_acc_collier'),
                (portrait_acc_montre, 20, 'portrait_acc_montre'), (portrait_acc_tatouage, 20, 'portrait_acc_tatouage'),
                (portrait_acc_fin, 1, 'portrait_acc_fin')]


SCENES_V14C = [(portrait_carte, 4, 'portrait_carte'), (portrait_carte_fin, 1, 'portrait_carte_fin'), (s_demarche, 2, 'demarche'), (portrait_livraison1, 90, 'portrait_livraison1'), (portrait_livraison1b, 160, 'portrait_livraison1b'),
               (portrait_livraison2, 3, 'portrait_livraison2'),
               (portrait_livraison3, 4, 'portrait_livraison3')]


SCENES_V14B = [(portrait_trous, 8, 'portrait_trous'), (s_briquet, 6, 'briquet'), (s_briquet2, 3, 'briquet2'),(portrait_fumer, 12, 'portrait_fumer'), (portrait_fumer2, 3, 'portrait_fumer2'),
               (portrait_fumer3, 3, 'portrait_fumer3'),
               (portrait_fumer_fp, 10, 'portrait_fumer_fp'), (portrait_fumer_fp2, 3, 'portrait_fumer_fp2'),
               (portrait_fumer_fin, 2, 'portrait_fumer_fin')]


# ------------------------------------------------------------------ V14 : la boîte refaite (plan d'Enzo)
def _club_in():
    _v12_reset()
    JS['allowed'] = True
    JS['in_club'] = True


def portrait_v14_salle():
    _club_in()
    _tp(-15.0, 22.0, -90)
    G.CAM_TEST[0] = ((-13.4, 4.2, 22.5), (-24.0, 1.2, 18.0), 62)


def portrait_v14_vip():
    G.CAM_TEST[0] = ((-17.5, 2.6, 19.5), (-25.0, 1.4, 12.0), 58)


def portrait_v14_bar():
    G.CAM_TEST[0] = ((-17.0, 2.0, 16.5), (-16.5, 1.2, 9.0), 60)


def portrait_v14_vestiaire():
    G.CAM_TEST[0] = ((-17.5, 2.0, 28.0), (-14.0, 1.2, 34.5), 60)


def portrait_v14_fumoir():
    G.CAM_TEST[0] = ((-33.0, 2.6, 30.4), (-39.0, .9, 22.5), 66)


def portrait_v14_wch():
    G.CAM_TEST[0] = ((-32.6, 2.5, 32.4), (-40.5, .8, 34.4), 70)


def portrait_v14_wcf():
    G.CAM_TEST[0] = ((-30.0, 2.5, 37.2), (-40.5, .8, 36.6), 72)


def portrait_v14_portes():
    G.CAM_TEST[0] = ((-24.0, 2.0, 31.0), (-31.6, 1.6, 33.0), 64)


def portrait_v14_plan():
    JS['in_club'] = True
    G.CAM_TEST[0] = ((-27.0, 70.0, 23.0), (-27.0, 0.0, 23.05), 62)


def s_v14_escalier():
    G.CAM_TEST[0] = None
    _club_in()
    _tp(-17.6, 13.5, -90)
    _cam(-90, 15, 5)
    _keys(z=1)
    _V13['esc'] = []


def s_v14_escalier2():
    _V13.setdefault('esc', []).append((round(joueur.x, 2), round(joueur.y, 2)))
    _keys(z=0)
    _LOG.append('V14 escalier : position %.2f, %.2f  hauteur du perso %.2f (carré VIP à %.1f m) ; dans le VIP : %s'
                % (joueur.x, joueur.z, joueur.y, D.VIP_H, club.au_vip(joueur.x, joueur.z)))
    _cam(60, 18, 5)


def s_v14_bord():
    """on ne peut pas monter sur le carré par le bord (seulement par l'escalier) ni en tomber."""
    _tp(-20.6, 10.0, -90)
    _cam(-90, 15, 5)
    _keys(z=1)


def s_v14_bord2():
    _keys(z=0)
    _LOG.append('V14 bord du carré : x %.2f (bloqué avant -21.2 : %s), hauteur %.2f' % (joueur.x, joueur.x > -21.25, joueur.y))
    k = next(p.key for p in BO.PRODUITS if p.forme == 'canette' and not p.special)
    o = _donner(k)
    magasin.retirer(o)
    o.lancer(Vec3(-27.0, 1.6, 13.0), Vec3(0, 0, 0))
    _V13['bout'] = o


def s_v14_objets():
    o = _V13['bout']
    try:
        _LOG.append('V14 canette lâchée sur le carré VIP : y = %.2f (sol du carré %.1f), état %s' % (o.ent.y, D.VIP_H, o.etat))
    except Exception:
        _LOG.append('V14 canette lâchée : détruite (%s)' % o.etat)
    zs = {k: D.zone_club(*v) for k, v in (('piste', (-22, 25)), ('fumoir', (-36, 25)), ('wc_h', (-37, 33)),
                                          ('wc_f', (-36, 37)), ('dehors', (-5, 20)), ('porte_fumoir', (-31.8, 29.5)))}
    _LOG.append('V14 zones : %s' % zs)
    grp = [g for g in gens.GROUPES if D.zone_club(*g['c']) == 'fumoir']
    _LOG.append('V14 groupe au fumoir : %d membres' % (len(grp[0]['membres']) if grp else 0))
    vb = [o.ent.position for o in club.ETAT['bouteilles']]
    _LOG.append('V14 bouteilles VIP : %s' % [(round(p.x, 1), round(p.y, 2), round(p.z, 1)) for p in vb])
    _LOG.append('V14 lumières : %d / 32' % RD.nb_lights())


def s_v14_fumer():
    _club_in()
    _tp(-22.0, 25.0, 0)
    club.ETAT['fume_av'] = 0
    c = _donner('cigarette')
    c.allumee = True
    magasin.selectionner(len(magasin.INV) - 1)
    soiree.ETAT['fume_cd'] = 0
    soiree.fumer(c)
    a1 = club.ETAT['fume_av']
    _tp(-36.5, 24.0, 0)
    soiree.ETAT['fume_cd'] = 0
    soiree.fumer(c)
    _LOG.append('V14 fumer : avertissement sur la piste %d, au fumoir %d (pas de nouvel avertissement : %s)'
                % (a1, club.ETAT['fume_av'], club.ETAT['fume_av'] == a1))
    _cam(200, 14, 4)


def s_v14_pisser():
    _tp(-36.5, 33.0, 0)
    soiree.ETAT['vessie'] = 1.0
    soiree.ETAT['pisse_t'] = 0
    m0 = combat.MAD['score']
    soiree.pisser()
    _LOG.append('V14 pisser aux toilettes des hommes : madness +%d, toujours dans la boîte : %s'
                % (combat.MAD['score'] - m0, JS['in_club']))


def s_v14_vestiaire():
    _tp(club.VESTIAIRE[0], club.VESTIAIRE[1] - .4, 0)
    magasin.ETAT['argent'] = 20.0
    o = _donner('heinikan')
    magasin.selectionner(len(magasin.INV) - 1)
    inter = [x[1] for x in club.interactions(joueur)]
    club.menu_vestiaire()
    club._deposer(o)
    n1 = len(club.ETAT['vestiaire'])
    club._reprendre(o)
    _LOG.append('V14 vestiaire : %s ; déposé %d, repris : %s, argent %.0f €' % (inter, n1, o in magasin.INV,
                                                                                magasin.ETAT['argent']))
    UI.fermer()


def s_v14_trace():
    _v12_reset()
    papiers.ETAT['cles'] = True
    _tp(-36.5, 33.0, 0)                 # aux toilettes des hommes : personne ne voit
    _LOG.append('V14 mode de trace : aux toilettes %s' % substances.mode_trace())
    substances.S['trace_jeu_test'] = True
    substances.S['trace_cd'] = 0
    o = _donner('coke')
    magasin.selectionner(len(magasin.INV) - 1)
    substances.trace(o)
    _V13['coke'] = o
    _LOG.append('V14 trace : mini-jeu ouvert %s, surface toilettes %s, témoins %d' % (
        trace_coke.actif(), trace_coke.ETAT['wc'], trace_coke.ETAT['temoins']))


def s_v14_trace_mi():
    trace_coke.jouer_auto(True, jusqua='tracer')
    L, ep, reg = trace_coke.ligne()
    _LOG.append('V14 trace (milieu) : versé %.2f, perdu %.2f, sur l\'écran %.2f, finesse %.2f, ligne %.1f cm ép. %.1f mm rég. %.2f'
                % (trace_coke.ETAT['verse'], trace_coke.ETAT['perdu'], trace_coke.masse_ecran(), trace_coke.finesse(),
                   L * 100, ep * 1000, reg))


def s_v14_trace_fin():
    note = trace_coke.jouer_auto(True, depuis='tracer')
    _LOG.append('V14 trace (fin) : note %s / 20, sniffé %.2f, atchoum %d, soufflé dedans %d' % (
        note, trace_coke.ETAT['absorbe'], trace_coke.ETAT['atchoum'], trace_coke.ETAT['souffle_dedans']))


def s_v14_trace_sortie():
    c0, t0 = substances.S['coke_traces'], substances.S['coke_t']
    trace_coke.sortir(fini=True)
    _LOG.append('V14 trace (effets) : traces %.2f -> %.2f, coke %d s -> %d s, mini-jeu fermé %s, coke restante %.2f' % (
        c0, substances.S['coke_traces'], t0, substances.S['coke_t'], not trace_coke.actif(), _V13['coke'].cl))
    papiers.ETAT['cles'] = False
    substances.S['trace_cd'] = 0
    substances.trace(_V13['coke'])
    _LOG.append('V14 trace sans clés : mini-jeu ouvert %s' % trace_coke.actif())
    papiers.ETAT['cles'] = True
    substances.S['trace_jeu_test'] = False


def s_v14_cle():
    _v12_reset()
    papiers.ETAT['cles'] = True
    stand_up() if JS['sitting'] else None
    _tp(-5.0, 20.0, 0)
    JS['in_club'] = False
    _LOG.append('V14 mode de trace : debout dans la rue %s' % substances.mode_trace())
    substances.S['trace_jeu_test'] = True
    substances.S['trace_cd'] = 0
    o = _donner('coke')
    _V13['coke2'] = o
    substances.trace(o)
    cle_coke.ETAT['souris_test'] = (cle_coke.POCHON[0], cle_coke.POCHON[1])
    cle_coke.ETAT['touches_test'] = {'space': 1}
    _LOG.append('V14 clé : mini-jeu ouvert %s' % cle_coke.actif())


def s_v14_cle2():
    cle_coke.ETAT['touches_test'] = {}
    cle_coke.entree('space up')
    cle_coke.ETAT['souris_test'] = (-.03, 1.43)


def s_v14_cle_fin():
    c0 = substances.S['coke_traces']
    note = cle_coke.jouer_auto(True)
    pris = cle_coke.ETAT['absorbe']
    cle_coke.sortir()
    _LOG.append('V14 clé (fin) : note %s / 20, sniffé %.2f (effet %.2f), traces %.2f -> %.2f, renversé %.2f, mini-jeu fermé %s'
                % (note, pris, pris * cle_coke.EFFET, c0, substances.S['coke_traces'], cle_coke.ETAT['renverse'],
                   not cle_coke.actif()))
    substances.trace(_V13['coke2'])
    cle_coke.ETAT['touches_test'] = {}
    note2 = cle_coke.jouer_auto(False)
    _LOG.append('V14 clé ratée (trop chargée, trop vite) : note %s / 20, renversé %.2f' % (note2, cle_coke.ETAT['renverse']))
    cle_coke.sortir()
    substances.S['trace_jeu_test'] = False


def s_v14_trace_rate():
    _v12_reset()
    substances.S['trace_jeu_test'] = True
    substances.S['trace_cd'] = 0
    o = _donner('coke')
    substances.trace(o)
    if trace_coke.actif():
        note = trace_coke.jouer_auto(False)
        trace_coke.sortir(fini=True)
    else:                                      # debout : c'est le coup de clé
        note = cle_coke.jouer_auto(False) if cle_coke.actif() else None
        if cle_coke.actif():
            cle_coke.sortir()
    _LOG.append('V14 trace ratée (bourré de travers) : note %s / 20' % note)
    substances.S['trace_jeu_test'] = False


SCENES_V14 = [(s_v14_trace, 20, 'v14_trace'), (s_v14_trace_mi, 10, 'v14_trace_mi'), (s_v14_trace_fin, 10, 'v14_trace_fin'),
              (s_v14_trace_sortie, 6, 'v14_trace_sortie'), (s_v14_cle, 20, 'v14_cle'), (s_v14_cle2, 12, 'v14_cle2'),
              (s_v14_cle_fin, 6, 'v14_cle_fin'), (s_v14_trace_rate, 6, 'v14_trace_rate'),
              (portrait_v14_plan, 20, 'portrait_v14_plan'), (portrait_v14_salle, 20, 'portrait_v14_salle'),
              (portrait_v14_vip, 8, 'portrait_v14_vip'), (portrait_v14_bar, 8, 'portrait_v14_bar'),
              (portrait_v14_vestiaire, 8, 'portrait_v14_vestiaire'), (portrait_v14_fumoir, 10, 'portrait_v14_fumoir'),
              (portrait_v14_wch, 8, 'portrait_v14_wch'), (portrait_v14_wcf, 8, 'portrait_v14_wcf'),
              (portrait_v14_portes, 8, 'portrait_v14_portes'),
              (s_v14_escalier, 70, 'v14_escalier'), (s_v14_escalier2, 4, 'v14_escalier2'),
              (s_v14_bord, 40, 'v14_bord'), (s_v14_bord2, 40, 'v14_bord2'), (s_v14_objets, 4, 'v14_objets'),
              (s_v14_fumer, 8, 'v14_fumer'), (s_v14_pisser, 6, 'v14_pisser'), (s_v14_vestiaire, 4, 'v14_vestiaire')]


SCENES_V13 = [(portrait_clip_rue, 15, 'portrait_clip_rue'), (portrait_clip_rue2, 6, 'portrait_clip_rue2'),
              (portrait_clip_route, 10, 'portrait_clip_route'), (portrait_clip_fin, 2, 'portrait_clip_fin'),
              (portrait_plan_club, 20, 'portrait_plan_club'), (portrait_plan_quartier, 20, 'portrait_plan_quartier'),
              (portrait_v13_objets, 15, 'portrait_v13_objets'), (portrait_v13_taz, 6, 'portrait_v13_taz'),
              (portrait_v13_ecusson, 10, 'portrait_v13_ecusson'),
              (s_v13_refus, 10, 'v13_refus'), (s_v13_demande, 150, 'v13_demande'), (s_v13_demande2, 4, 'v13_demande2'),
              (s_v13_demande3, 4, 'v13_demande3'), (s_v13_inv, 12, 'v13_inv'), (s_v13_debout, 6, 'v13_debout'), (s_v13_pak, 10, 'v13_pak'),
              (s_v13_cles, 10, 'v13_cles'), (s_v13_cles2, 2, 'v13_cles2'), (s_v13_gum, 4, 'v13_gum'),
              (s_v13_enceinte, 30, 'v13_enceinte'), (s_v13_enceinte2, 5, 'v13_enceinte2'),
              (s_v13_ecrase, 10, 'v13_ecrase'), (s_v13_mort, 4, 'v13_mort'), (s_v13_mort2, 2, 'v13_mort2')]


SCENES_V4 = [
    (s_voix, 20, 'voix'), (s_voix2, 2, 'voix2'),
    (s_dealer, 10, 'dealer'), (s_drogues, 25, 'drogues'), (s_lsd, 50, 'lsd'), (s_calecon, 5, 'calecon'), (s_od, 60, 'od'), (s_od2, 3, 'od2'), (s_danse, 30, 'danse'), (s_danse2, 30, 'danse2'), (s_drague, 20, 'drague'), (s_yeux, 15, 'yeux'), (s_yeux2, 15, 'yeux2'),
    (s_trott, 50, 'trott'), (s_trott2, 2, 'trott2'), (s_moby, 60, 'moby'), (s_moby2, 2, 'moby2'), (s_arrache, 20, 'arrache'), (s_moby_vue, 15, 'moby_vue'), (s_trott_vue, 15, 'trott_vue'),
    (s_scen_tous, 3, 'scen_tous'), (s_club_bar, 10, 'club_bar'), (s_ev_tous, 30, 'ev_tous'), (s_ev_coupure_fin, 2, 'ev_coupure'), (s_ev_anniv, 90, 'ev_anniv'), (s_ev_chenille, 120, 'ev_chenille'), (s_ev_fumee, 90, 'ev_fumee'), (s_club_offrir, 10, 'club_offrir'), (s_club_vip, 10, 'club_vip'), (s_club_parade, 20, 'club_parade'), (s_vol_bouteille, 10, 'vol_bouteille'), (s_vol_bouteille2, 300, 'vol_bouteille2'), (s_roul_1, 25, 'roul_1'), (s_roul_2, 25, 'roul_2'), (s_roul_3, 25, 'roul_3'), (s_roul_4, 20, 'roul_4'), (s_roul_5, 12, 'roul_5'), (s_roul_6, 22, 'roul_6'), (s_roul_7, 30, 'roul_7'), (s_roul_8, 22, 'roul_8'), (None, 60, 'roul_carte'), (s_roul_fin, 3, 'roul_fin'), (s_roul_a1, 12, 'roul_a1'), (s_roul_a2, 16, 'roul_a2'), (s_roul_a3, 12, 'roul_a3'), (s_roul_a4, 14, 'roul_a4'), (s_roul_a5, 6, 'roul_a5'), (s_roul_a6, 9, 'roul_a6'), (s_roul_a7, 14, 'roul_a7'), (None, 30, 'roul_a7b'), (s_roul_drag, 12, 'roul_drag'), (s_roul_drag2, 20, 'roul_drag2'), (s_roul_perf, 5, 'roul_perf'), (s_roul_tous, 5, 'roul_tous'), (s_v12_prenom, 10, 'v12_prenom'), (s_v12_prenom_ok, 3, 'v12_prenom_ok'), (s_v12_cartes, 10, 'v12_cartes'), (s_v12_videur, 12, 'v12_videur'), (s_v12_videur2, 15, 'v12_videur2'), (s_v12_chute, 25, 'v12_chute'), (s_v12_chute2, 5, 'v12_chute2'), (s_portrait_rayon, 20, 'portrait_rayon'), (s_portrait_joints, 12, 'portrait_joints'), (s_v12_manger, 10, 'v12_manger'), (s_v12_dab, 5, 'v12_dab'), (s_v12_tel, 12, 'v12_tel'), (s_v12_telescam, 10, 'v12_telescam'), (s_v12_telescam2, 5, 'v12_telescam2'), (s_v12_appel, 10, 'v12_appel'), (s_v12_appel2, 8, 'v12_appel2'), (s_v12_verite, 8, 'v12_verite'), (s_v12_photo, 15, 'v12_photo'), (s_v12_photo2, 10, 'v12_photo2'), (s_v12_photo3, 8, 'v12_photo3'), (s_v12_joint, 15, 'v12_joint'), (s_portrait_joint, 20, 'portrait_joint'), (s_v12_beuh, 15, 'v12_beuh'), (s_v12_shit, 15, 'v12_shit'), (s_v12_blanc, 15, 'v12_blanc'), (s_v12_tourne, 25, 'v12_tourne'), (s_v12_crise, 5, 'v12_crise'), (s_v12_tirer, 12, 'v12_tirer'), (s_v12_comp, 10, 'v12_comp'), (s_v12_drogues, 5, 'v12_drogues'), (s_visages, 30, 'visages'), (s_portrait, 40, 'portrait'), (s_visages_expr, 30, 'visages_expr'), (s_visages_expr2, 30, 'visages_expr2'), (s_visages_neutre, 30, 'visages_neutre'), (s_portrait_gestes, 40, 'portrait_gestes'), (s_portrait_gestes2, 40, 'portrait_gestes2'), (s_portrait_assis, 40, 'portrait_assis'), (s_portrait_profil, 40, 'portrait_profil'), (s_portrait_marche, 25, 'portrait_marche'), (s_appart, 20, 'appart'), (s_appart2, 10, 'appart2'), (s_appart3, 10, 'appart3'), (s_appart_sortie, 25, 'appart_sortie'), (s_fpv_repos, 25, 'fpv_repos'), (s_fpv_boire, 4, 'fpv_boire'), (s_fpv_culsec, 4, 'fpv_culsec'), (s_fpv_coup, 2, 'fpv_coup'), (s_fpv_clope, 6, 'fpv_clope'), (s_fpv_vide, 6, 'fpv_vide'), (s_fpv_fin, 4, 'fpv_fin'), (s_fp, 20, 'fp'), (s_fp2, 15, 'fp2'), (s_assis, 12, 'assis'),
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
] + SCENES_V4 + SCENES_V13 + SCENES_V14 + SCENES_V14B + SCENES_V14C + SCENES_V14D + SCENES_V14E + SCENES_V14F + SCENES_V14G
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
