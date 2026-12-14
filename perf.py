# -*- coding: utf-8 -*-
"""
OPTIMISATIONS ET MESURE DES PERFORMANCES.

1. Corrige des lenteurs d'Ursina (le moteur) :
   - chaque nouveau texte rechargeait la police, vidait son cache de lettres et rallongeait
     la liste des dossiers ou Panda3D cherche les fichiers ;
   - chaque nouvel objet 'sphere' / 'quad' / 'cube' refaisait une recherche de fichier sur le disque ;
   - la boucle d'Ursina passait sur TOUS les objets du jeu a chaque image (environ 900),
     alors qu'une poignee seulement a quelque chose a faire ;
   - le shader par defaut d'Ursina mettait a jour la position de la camera pour ~350 objets
     a chaque image, pour un brouillard qui n'est jamais utilise.
2. Mesure le temps de chaque partie du jeu, l'affiche avec F3 et l'ecrit dans perf.txt
   (a envoyer a Claude si le jeu rame).
"""
import os
import time as _time
import builtins
from panda3d.core import getModelPath, FontPool, ClockObject

_FONTS = {}
_DIRS = set()
_BAM = {}
T = {}                 # temps cumules par partie du jeu (secondes)
STATS = dict(frames=0, t0=0.0, dt=0.0, rendu=0.0, avant=0.0, t_debut=0.0, t_avant=0.0, last_write=0.0,
             hist=[], geoms=0, gpu='?', fichier=None, pire=0.0)


# ---------------------------------------------------------------------------
#  1. TEXTES : une seule mise en place par police
# ---------------------------------------------------------------------------
def _font_setter(self, value):
    from ursina import application
    from ursina.text import _search_for_file
    font = _FONTS.get(value)
    if font is None:
        types = ('.ttf', '.otf') if '.' not in value else ('',)
        folders = (application.fonts_folder, application.asset_folder, application.internal_fonts_folder)
        p = _search_for_file(value, folders, types)
        if not p:
            print('police introuvable :', value)
            return
        d = str(p.parent.resolve())
        if d not in _DIRS:
            getModelPath().append_path(d)
            _DIRS.add(d)
        font = FontPool.load_font(p.name)
        if not font:
            return
        self._font = font
        font.clear()
        font.setPixelsPerUnit(self.resolution)
        font.setLineHeight(self.line_height)
        _FONTS[value] = font
    self._font = font
    if self.text:
        self.text = self.raw_text


def _res_setter(self, value):
    f = getattr(self, '_font', None)
    if f is None:
        return
    if abs(f.getPixelsPerUnit() - value) > 1e-6:      # ne vide le cache de lettres que si la taille change
        f.clear()
        f.setPixelsPerUnit(value)


# ---------------------------------------------------------------------------
#  2. MODELES DE BASE : recherche du fichier une seule fois
# ---------------------------------------------------------------------------
def _patch_load_model():
    import ursina.mesh_importer as MI
    import ursina.entity as EN
    import ursina
    from ursina import application
    orig = MI.load_model

    def load_model(name, folder=None, file_types=('.bam', '.ursinamesh', '.obj', '.glb', '.gltf', '.blend'),
                   use_deepcopy=False, *a, **k):
        if (folder is None and isinstance(name, str) and '.' not in name and not use_deepcopy
                and name not in MI.imported_meshes and file_types and file_types[0] == '.bam'):
            p = _BAM.get(name, 0)
            if p == 0:
                p = None
                for f in (application.models_compressed_folder, application.asset_folder,
                          application.internal_models_compressed_folder):
                    try:
                        for fp in f.glob('**/%s.bam' % name):
                            p = fp
                            break
                    except Exception:
                        pass
                    if p is not None:
                        break
                _BAM[name] = p
            if p is not None:
                return builtins.loader.loadModel(p)
        return orig(name, folder, file_types, use_deepcopy, *a, **k)
    MI.load_model = load_model
    EN.load_model = load_model
    ursina.load_model = load_model


# ---------------------------------------------------------------------------
#  3. BOUCLE D'URSINA : seulement les objets qui ont quelque chose a faire
# ---------------------------------------------------------------------------
_C = dict(n=-1, last=None, lst=[], k=0)


def _a_faire(e):
    try:
        if callable(getattr(e, 'update', None)):
            return True
        if getattr(e, 'scripts', None):
            return True
        sh = e.shader
        return bool(sh is not None and getattr(sh, 'continuous_input', None))
    except Exception:
        return False


def _souris(mouse, application):
    """souris capturee (on joue) : seulement le mouvement pour la camera, sans lancer de rayon a travers
    toute la scene ni parcourir les ~1000 objets pour le survol (ca ne sert qu'aux menus)."""
    from ursina import Vec3
    m = mouse
    if not m.locked or application.window_type != 'onscreen':
        m.update()
        return
    if not m.enabled or not m._mouse_watcher.has_mouse() or m._locked_mouse_last_frame:
        m.velocity = Vec3(0, 0, 0)
        m._locked_mouse_last_frame = False
        return
    m.moving = m.x + m.y != m.prev_x + m.prev_y
    if m.moving:
        m.velocity = m.position
        m.position = (0, 0)
    else:
        m.velocity = Vec3(0, 0, 0)
    m.prev_x = m.x
    m.prev_y = m.y


def _boucle(app):
    import __main__
    from ursina import application, scene, mouse, time
    from ursina.main import _audio_manager
    clock = ClockObject.getGlobalClock()

    def _update(task=None):
        if application.calculate_dt:
            time.dt_unscaled = clock.getDt()
            time.dt = time.dt_unscaled * application.time_scale
        t0 = _time.perf_counter()
        _souris(mouse, application)
        _ajoute('ursina : souris', t0)
        if hasattr(__main__, 'update') and __main__.update and not application.paused:
            __main__.update()
        for seq in application.sequences:
            seq.update()
        if scene._entities_marked_for_removal:
            scene.entities = [e for e in scene.entities if e not in scene._entities_marked_for_removal]
            scene._entities_marked_for_removal.clear()
        t1 = _time.perf_counter()
        ents = scene.entities
        _C['k'] += 1
        if len(ents) != _C['n'] or (ents and ents[-1] is not _C['last']) or _C['k'] >= 20:
            _C['lst'] = [e for e in ents if _a_faire(e)]
            _C['n'] = len(ents)
            _C['last'] = ents[-1] if ents else None
            _C['k'] = 0
        marked = scene._entities_marked_for_removal
        for e in _C['lst']:
            if not e or e in marked:
                continue
            if not e.enabled or e.ignore:
                continue
            if application.paused and e.ignore_paused is False:
                continue
            if e.has_disabled_ancestor():
                continue
            if hasattr(e, 'update') and callable(e.update):
                e.update()
            if not e:
                continue
            if hasattr(e, 'scripts'):
                for script in e.scripts:
                    if script.enabled and hasattr(script, 'update') and callable(script.update):
                        script.update()
            if not e:
                continue
            if e.shader and getattr(e.shader, 'continuous_input', None):
                for key, value in e.shader.continuous_input.items():
                    e.set_shader_input(key, value())
        _audio_manager.update()
        _ajoute('ursina : objets', t1)
        return task.cont if task is not None else None

    try:
        app.taskMgr.remove(app._update_task)
    except Exception:
        app.taskMgr.remove('update')
    app._update_task = app.taskMgr.add(_update, 'update')


# ---------------------------------------------------------------------------
#  4. MESURES
# ---------------------------------------------------------------------------
def _ajoute(nom, t0):
    T[nom] = T.get(nom, 0.0) + _time.perf_counter() - t0


def chrono(nom, f, *a, **k):
    t0 = _time.perf_counter()
    r = f(*a, **k)
    T[nom] = T.get(nom, 0.0) + _time.perf_counter() - t0
    return r


def _taches_temps(app):
    def debut(task):
        STATS['t_debut'] = _time.perf_counter()
        return task.cont

    def avant_rendu(task):
        STATS['t_avant'] = _time.perf_counter()
        STATS['avant'] += STATS['t_avant'] - STATS['t_debut']
        return task.cont

    def apres_rendu(task):
        t = _time.perf_counter()
        STATS['rendu'] += t - STATS['t_avant']
        STATS['frames'] += 1
        dt = ClockObject.getGlobalClock().getDt()
        STATS['dt'] += dt
        STATS['pire'] = max(STATS['pire'], dt)
        if t - STATS['last_write'] > 5.0:
            ecrire(t)
        return task.cont
    app.taskMgr.add(debut, 'perf_debut', sort=-1000)
    app.taskMgr.add(avant_rendu, 'perf_avant_rendu', sort=49)
    app.taskMgr.add(apres_rendu, 'perf_apres_rendu', sort=60)


def resume():
    """texte court pour l'affichage F3."""
    n = max(1, STATS['frames'])
    fps = n / max(1e-6, STATS['dt'])
    lignes = ['%d fps  ·  image %.1f ms (pire %.0f ms)' % (fps, STATS['dt'] / n * 1000, STATS['pire'] * 1000),
              'calculs %.1f ms  ·  rendu %.1f ms  ·  %d objets dessinés' % (STATS['avant'] / n * 1000,
                                                                          STATS['rendu'] / n * 1000, STATS['geoms']),
              STATS['gpu']]
    top = sorted(T.items(), key=lambda kv: -kv[1])[:7]
    lignes += ['%s : %.1f ms' % (k, v / n * 1000) for k, v in top]
    return lignes


def ecrire(t=None):
    t = t if t is not None else _time.perf_counter()
    n = max(1, STATS['frames'])
    try:
        from ursina import scene
        from panda3d.core import NodePath
        import builtins as B
        STATS['geoms'] = B.render.find_all_matches('**/+GeomNode').get_num_paths()
        nent = len(scene.entities)
    except Exception:
        nent = -1
    ligne = '%s  %5.1f fps  image %5.1f ms  pire %5.0f ms  calculs %5.1f  rendu %5.1f  geoms %d  entites %d  |  %s' % (
        _time.strftime('%H:%M:%S'), n / max(1e-6, STATS['dt']), STATS['dt'] / n * 1000, STATS['pire'] * 1000,
        STATS['avant'] / n * 1000, STATS['rendu'] / n * 1000, STATS['geoms'], nent,
        '  '.join('%s %.1f' % (k, v / n * 1000) for k, v in sorted(T.items(), key=lambda kv: -kv[1])[:12]))
    STATS['hist'].append(ligne)
    STATS['hist'] = STATS['hist'][-120:]
    if STATS['fichier']:
        try:
            with open(STATS['fichier'], 'w', encoding='utf-8') as f:
                f.write('Nuit en ville - mesures de performance (moyennes sur 5 s, en millisecondes)\n')
                f.write('GPU : %s\n' % STATS['gpu'])
                f.write('\n'.join(STATS['hist']) + '\n')
        except Exception:
            pass
    # remise a zero de la fenetre de mesure
    STATS.update(frames=0, dt=0.0, rendu=0.0, avant=0.0, pire=0.0, last_write=t)
    T.clear()


def _patch_destroy():
    """Ursina ne detruit pas les enfants d'une entite detruite : ils restaient dans scene.entities pour
    toujours (fond des bulles, textes des notifications, cartes...). Sur une longue partie ca montait a des
    milliers d'entites et le jeu ralentissait avec le temps. On les detruit maintenant avec leur parent."""
    import sys
    import ursina  # noqa
    UD = sys.modules['ursina.destroy']
    if getattr(UD, '_patch_enfants', False):
        return
    orig = UD._destroy

    def _destroy(entity, force_destroy=False):
        try:
            enfants = list(getattr(entity, '_children', None) or [])
        except Exception:
            enfants = []
        for c in enfants:
            try:
                if c is not None and not getattr(c, 'eternal', False):
                    _destroy(c, force_destroy)
            except Exception:
                pass
        orig(entity, force_destroy)
    UD._destroy = _destroy
    UD._patch_enfants = True


_ENABLED_ORIG = [None]


def _enabled_setter(self, value):
    """V16 : Ursina refaisait tout (cacher/montrer, enfants...) même quand rien ne changeait ; l'interface met
    ces valeurs à chaque image. Si l'état est déjà le bon, on ne fait rien."""
    if getattr(self, '_enabled', True) == value:
        try:
            if bool(value) != self.is_stashed():
                self._enabled = value                # Ursina relit _enabled ailleurs (changement de parent)
                return
        except Exception:
            pass
    _ENABLED_ORIG[0](self, value)


def installer(app, dossier):
    _patch_destroy()
    from ursina import Text, Entity
    Text.font = property(Text.font_getter, _font_setter)
    Text.resolution = property(Text.resolution_getter, _res_setter)
    _ENABLED_ORIG[0] = Entity.enabled_setter
    Entity.enabled = property(Entity.enabled_getter, _enabled_setter)
    _patch_load_model()
    try:
        # shader par defaut d'Ursina : son brouillard n'est jamais utilise, mais il mettait a jour la
        # position de la camera pour ~500 objets a chaque image
        Entity.default_shader.continuous_input.clear()
        from ursina.shaders.unlit_with_fog_shader import unlit_with_fog_shader as _uf
        _uf.continuous_input.clear()
    except Exception as e:
        print('perf : shader par defaut non modifie :', e)
    _boucle(app)
    _taches_temps(app)
    STATS['fichier'] = os.path.join(dossier, 'perf.txt')
    try:
        gsg = app.win.get_gsg()
        STATS['gpu'] = '%s  (%s, OpenGL %s)' % (gsg.get_driver_renderer(), gsg.get_driver_vendor(),
                                               gsg.get_driver_version())
    except Exception:
        STATS['gpu'] = 'GPU inconnu'
    print('Carte graphique utilisée :', STATS['gpu'], flush=True)
