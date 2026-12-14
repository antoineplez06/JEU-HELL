# -*- coding: utf-8 -*-
"""
SERVEUR DE VOIX (V25) : les voix des persos fabriquées sur TA carte graphique, sans internet.

- Moteur : Qwen3-TTS (Alibaba, licence Apache 2.0).
- Chaque voix (le videur, le gérant, l'étudiante, le teufeur à la voix cassée, la mamie... 60 en tout, liste dans
  ../voix_personas.py) est d'abord INVENTÉE à partir d'une description écrite (modèle VoiceDesign, une seule fois) :
  aucune voix de vraie personne n'est copiée. L'extrait est gardé dans voix_persos/.
- Ensuite chaque réplique est dite en imitant cet extrait (modèle Base) : un perso garde sa voix d'une phrase à l'autre.
- Le jeu lance ce serveur tout seul (fenêtre cachée) s'il trouve le dossier venv à côté, et l'arrête en quittant.
  Si le serveur n'est pas là, le jeu reprend les voix Microsoft (internet) comme avant.
- Les répliques connues à l'avance (repliques.json) sont dites pendant l'installation (--preparer), par lots de 8.
  Pendant que tu joues, le serveur ne fabrique que les phrases que le jeu lui demande.

  python serveur_voix.py --preparer   invente les voix puis dit à l'avance les répliques connues (repliques.json)
  python serveur_voix.py              sert les voix au jeu sur http://127.0.0.1:5123
  python serveur_voix.py --faux       sans modèle (des bips) : pour tester le branchement
"""
import json
import os
import re
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ICI = os.path.dirname(os.path.abspath(__file__))
JEU = os.path.dirname(ICI)
os.environ.setdefault('HF_HOME', os.path.join(ICI, 'modeles'))      # les modèles restent dans outils_voix/modeles
os.environ.setdefault('TTS_HOME', os.path.join(ICI, 'modeles'))
os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY', '1')
# Licence du modèle XTTS v2 (Coqui Public Model License, usage NON commercial seulement) : acceptée par Enzo le
# 14/12/2026 pour son jeu perso.
os.environ.setdefault('COQUI_TOS_AGREED', '1')
sys.path.insert(0, JEU)
import voix_personas as VP  # noqa: E402

D_REFS = os.path.join(ICI, 'voix_persos')
D_CACHE = os.path.join(JEU, 'voix_cache')
JOURNAL = os.path.join(ICI, 'serveur_voix.log')
PORT = 5123
MODELE_DESIGN = 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
MODELE_BASE = os.environ.get('VOIX_MODELE', 'Qwen/Qwen3-TTS-12Hz-1.7B-Base')
# V26 : moteur qui DIT les répliques. Qwen3-TTS invente les voix (une fois), mais il est trop lent pour parler en
# direct sur une RTX 3060 (10 à 25 s par phrase) : XTTS v2 (Coqui) imite les mêmes voix en 1 à 2 s.
MOTEUR = os.environ.get('VOIX_MOTEUR', 'xtts')
MODELE_XTTS = 'tts_models/multilingual/multi-dataset/xtts_v2'
LANGUE = 'French'
PERSONAS = VP.toutes()
VERROU_N = threading.Lock()
NOM_OK = re.compile(r'^[0-9a-f]{16}\.wav$')
ETAT = dict(modele=None, prompts={}, xtts=None, latents={}, verrou=threading.Lock(), faux=False, faits=0, en_direct=0, duree=0.0,
            prechauffe=0, a_prechauffer=0)


def log(*a):
    msg = ' '.join(str(x) for x in a)
    try:
        print(msg, flush=True)
    except Exception:
        pass                                   # pythonw : pas de console
    try:
        with open(JOURNAL, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%H:%M:%S ') + msg + '\n')
    except Exception:
        pass


def _charger(nom):
    import torch
    from qwen_tts import Qwen3TTSModel
    gpu = torch.cuda.is_available()
    kw = dict(device_map='cuda:0' if gpu else 'cpu', dtype=torch.bfloat16 if gpu else torch.float32)
    if not gpu:
        log('ATTENTION : pas de carte graphique CUDA visible, ce sera très lent.')
    try:
        return Qwen3TTSModel.from_pretrained(nom, attn_implementation='flash_attention_2', **kw)
    except Exception:
        return Qwen3TTSModel.from_pretrained(nom, **kw)          # sans FlashAttention (cas normal sous Windows)


def _wav_bytes(wav, sr):
    import io
    import numpy as np
    a = np.asarray(wav, dtype=np.float32).reshape(-1)
    m = float(np.max(np.abs(a))) if len(a) else 0.0
    if m > 1.0:
        a = a / m * .97
    # petits fondus pour éviter les clics
    f = min(len(a) // 4, int(sr * .012))
    if f > 1:
        r = np.linspace(0, 1, f, dtype=np.float32)
        a[:f] *= r
        a[-f:] *= r[::-1]
    pcm = (np.clip(a, -1, 1) * 32000).astype('<i2')
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(sr))
        w.writeframes(pcm.tobytes())
    return b.getvalue()


def _ecrire(path, data):
    tmp = path + '.part'
    with open(tmp, 'wb') as f:
        f.write(data)
    os.replace(tmp, path)


# --- contrôle de chaque voix inventée : le modèle ne respecte pas toujours le sexe demandé (des « hommes » sortaient
# avec une voix de femme). On mesure la hauteur moyenne (F0) et on refait la voix si elle ne colle pas.
UNIQUES_H = ('videur', 'gerant', 'barman', 'dj', 'flic', 'marl', 'papi', 'joueur')
CRIENT = ('dj', 'marl', 'punk_M_0', 'punk_M_1')          # ils crient : la voix monte, c'est normal
RENFORT = {'M': ' IMPORTANT: this is clearly a MAN with a low-pitched, deep, masculine adult male voice.',
           'F': ' IMPORTANT: this is clearly a WOMAN with a feminine adult female voice.'}


def sexe_de(k):
    return 'F' if '_F_' in k else 'M'


def plage_f0(k):
    if sexe_de(k) == 'M':
        return (70.0, 270.0 if k in CRIENT else 170.0)
    return (150.0 if k.startswith(('gothique', 'teufeur', 'vieux_beau')) else 170.0, 420.0)


def f0_mediane(wav, sr):
    import librosa
    import numpy as np
    y = np.asarray(wav, dtype=np.float32).reshape(-1)
    if sr != 16000:
        y = librosa.resample(y, orig_sr=int(sr), target_sr=16000)
    f0, _, _ = librosa.pyin(y, fmin=60, fmax=450, sr=16000, frame_length=1024, hop_length=160)
    f0 = f0[~np.isnan(f0)]
    return float(np.median(f0)) if len(f0) > 10 else 0.0


def _ecart(k, f0):
    lo, hi = plage_f0(k)
    return 0.0 if lo <= f0 <= hi else min(abs(f0 - lo), abs(f0 - hi))


def reverifier():
    """contrôle la hauteur des voix déjà inventées.
    V28 : une voix trop aiguë (ou trop grave) n'est plus réinventée — ça redemandait le modèle VoiceDesign
    (4,5 Go) sans garantie. On décale la hauteur de son extrait de référence (au plus 7 demi-tons). En baissant
    la hauteur, les formants baissent aussi : la voix sonne plus « grosse », plus masculine — c'est ce qu'on veut.
    XTTS clone ensuite cet extrait corrigé. L'original est gardé (voix_persos/<voix>_orig.wav) et une voix n'est
    corrigée qu'une fois. Les répliques déjà préparées avec elle sont retirées (elles seront refaites)."""
    import math
    import shutil
    import numpy as np
    import soundfile as sf
    corrigees = []
    for k in PERSONAS:
        p = os.path.join(D_REFS, k + '.wav')
        if not os.path.exists(p) or os.path.exists(os.path.join(D_REFS, k + '_orig.wav')):
            continue
        y, sr = sf.read(p)
        f0 = f0_mediane(y, sr)
        if f0 <= 0 or _ecart(k, f0) <= 0:
            continue
        lo, hi = plage_f0(k)
        cible = hi * .92 if f0 > hi else lo * 1.1
        n = max(-7.0, min(7.0, 12 * math.log2(cible / f0)))
        try:
            import librosa
            y = np.asarray(y, dtype=np.float32)
            if y.ndim > 1:
                y = y.mean(axis=1)
            z = librosa.effects.pitch_shift(y, sr=sr, n_steps=n)
            z = z / max(1e-6, float(np.abs(z).max())) * min(.95, float(np.abs(y).max()))
            shutil.copy2(p, os.path.join(D_REFS, k + '_orig.wav'))
            sf.write(p, z, sr)
            f1 = f0_mediane(z, sr)
            corrigees.append(k)
            log('  voix « %s » : %.0f Hz -> %.0f Hz (%+.1f demi-tons ; attendu %.0f-%.0f)' % ((k, f0, f1, n) + (lo, hi)))
        except Exception as e:
            log('  voix « %s » : correction impossible (%s)' % (k, e))
    if corrigees:
        n = 0
        for it in _liste_repliques():
            if it.get('persona') in corrigees:
                for mot in ('qwen', 'xtts'):
                    try:
                        os.remove(os.path.join(D_CACHE, VP.cle(it['persona'], it['texte'], mot)))
                        n += 1
                    except OSError:
                        pass
        log('%d voix corrigées (%d répliques préparées avec elles retirées).' % (len(corrigees), n))
    else:
        log('Toutes les voix ont la bonne hauteur.')
    return corrigees


def inventer_voix():
    """invente les voix qui manquent (VoiceDesign), une seule fois, en contrôlant chacune."""
    os.makedirs(D_REFS, exist_ok=True)
    manquent = [k for k in PERSONAS if not os.path.exists(os.path.join(D_REFS, k + '.wav'))]
    if not manquent:
        log('Les %d voix sont déjà inventées.' % len(PERSONAS))
        return
    log('Invention de %d voix (téléchargement du modèle VoiceDesign, ~4,5 Go, s\'il n\'est pas là)...' % len(manquent))
    m = _charger(MODELE_DESIGN)
    for i, k in enumerate(manquent):
        desc, phrase = PERSONAS[k]
        t0 = time.time()
        meilleur = None
        for essai in range(6):
            d = desc if essai == 0 else desc + RENFORT[sexe_de(k)]
            wavs, sr = m.generate_voice_design(text=phrase, language=LANGUE, instruct=d)
            try:
                f0 = f0_mediane(wavs[0], sr)
            except Exception as e:
                log('  (mesure impossible : %s)' % e)
                f0 = sum(plage_f0(k)) / 2
            e = _ecart(k, f0)
            if meilleur is None or e < meilleur[0]:
                meilleur = (e, wavs[0], sr, f0, essai + 1)
            if e == 0:
                break
        e, w, sr, f0, n = meilleur
        _ecrire(os.path.join(D_REFS, k + '.wav'), _wav_bytes(w, sr))
        with open(os.path.join(D_REFS, k + '.txt'), 'w', encoding='utf-8') as f:
            f.write(phrase)
        log('  [%d/%d] voix « %s » inventée : %.0f Hz%s, %d essai(s), %.0f s' %
            (i + 1, len(manquent), k, f0, '' if e == 0 else ' (HORS PLAGE, la plus proche gardée)', n, time.time() - t0))
    del m
    try:
        import gc
        import torch
        gc.collect()
        torch.cuda.empty_cache()
    except Exception:
        pass
    # le modèle qui invente les voix ne sert qu'une fois : on le retire (4,5 Go). Il se retélécharge tout seul si on
    # ajoute un jour de nouvelles voix dans voix_personas.py.
    if all(os.path.exists(os.path.join(D_REFS, k + '.wav')) for k in PERSONAS) and not os.environ.get('VOIX_GARDER_DESIGN'):
        import shutil
        d = os.path.join(os.environ['HF_HOME'], 'hub', 'models--' + MODELE_DESIGN.replace('/', '--'))
        if os.path.isdir(d) and os.path.abspath(d).startswith(os.path.abspath(ICI)):
            shutil.rmtree(d, ignore_errors=True)
            log('Modèle VoiceDesign retiré (il ne servait qu\'à inventer les voix).')


def _audio_ref(path, sr_voulu):
    """lecture d'un extrait (remplace torchaudio.load, qui réclame torchcodec et FFmpeg sous Windows)."""
    import numpy as np
    import soundfile as sf
    import torch
    import torchaudio
    y, sr = sf.read(path, dtype='float32', always_2d=True)
    a = torch.from_numpy(np.ascontiguousarray(y.mean(axis=1)))[None, :]
    if sr != sr_voulu:
        a = torchaudio.functional.resample(a, sr, sr_voulu)
    return a.clamp(-1, 1)


def _sans_torchcodec():
    """coqui-tts refuse de démarrer sans torchcodec dès PyTorch 2.9 (contrôle dans TTS/__init__.py), alors que
    c'est le SEUL endroit où il s'en sert (vérifié dans coqui-tts 0.28.0). Chez nous il ne sert à rien : les
    extraits de voix sont lus avec soundfile (_audio_ref), rien n'est décodé par torchaudio. Plutôt que
    d'installer torchcodec + les DLL FFmpeg (support Windows encore expérimental), on présente au contrôle un
    module vide — la voie « contourner TorchCodec en donnant l'audio déjà chargé » conseillée pour ce problème."""
    import importlib.machinery
    import importlib.util
    import types
    try:
        if importlib.util.find_spec('torchcodec') is not None:
            return
    except (ImportError, ValueError):
        pass
    m = types.ModuleType('torchcodec')
    m.__spec__ = importlib.machinery.ModuleSpec('torchcodec', None)
    m.__version__ = '0-absent'
    sys.modules['torchcodec'] = m
    try:
        import TTS  # noqa: F401  (seul le contrôle de TTS/__init__.py doit voir le module vide)
    finally:
        # ...puis on le retire : transformers, lui, sait se passer de torchcodec, mais s'il le croit présent il
        # va chercher sa version installée et plante (essai du 14/12 à 16 h 12).
        if sys.modules.get('torchcodec') is m:
            del sys.modules['torchcodec']


def _modules_oublies():
    """coqui-tts 0.28 importe « six » sans le déclarer dans ses dépendances : il arrivait avec python-dateutil,
    qui ne l'apporte plus depuis sa version 4 (vérifié dans les métadonnées du paquet). On l'installe s'il manque
    (11 Ko). Les autres absents (spacy, gruut...) sont optionnels : coqui ne les charge que s'ils sont là."""
    import importlib
    import importlib.util
    import subprocess
    manque = [m for m in ('six',) if importlib.util.find_spec(m) is None]
    if not manque:
        return
    log('Installation de %s (oublié par coqui-tts)...' % ', '.join(manque))
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '-q'] + manque,
                   check=False, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    importlib.invalidate_caches()


def _hf_sans_liens():
    """Windows refuse les liens symboliques sans le « mode développeur » (WinError 1314, essai du 14/12 à 16 h 19).
    huggingface_hub a une solution de repli prévue (il déplace ou copie le fichier au lieu de faire un lien) : on
    lui dit que les liens ne marchent pas. (La variable HF_HUB_DISABLE_SYMLINKS n'existe pas dans la version 0.36.)"""
    try:
        import huggingface_hub.file_download as FD
        FD.are_symlinks_supported = lambda *a, **k: False
    except Exception as e:
        log('  (huggingface_hub : %s)' % e)


def charger_xtts():
    import torch
    _modules_oublies()
    _hf_sans_liens()
    _sans_torchcodec()
    import TTS.tts.models.xtts as XM
    from TTS.api import TTS
    XM.load_audio = _audio_ref
    log('Chargement du moteur XTTS v2 (premier lancement : téléchargement, ~1,9 Go)...')
    t0 = time.time()
    tts = TTS(MODELE_XTTS, progress_bar=False)
    if torch.cuda.is_available():
        tts = tts.to('cuda')
        try:
            # V29b : la RTX 3060 (Ampere) calcule les multiplications de matrices en TF32 : nettement plus vite,
            # sans différence audible (PyTorch ne l'active pas tout seul pour les matmul)
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            torch.set_float32_matmul_precision('high')
        except Exception as e:
            log('  (TF32 : %s)' % e)
    m = tts.synthesizer.tts_model
    for k in PERSONAS:
        ref = os.path.join(D_REFS, k + '.wav')
        if not os.path.exists(ref):
            continue
        try:
            ETAT['latents'][k] = m.get_conditioning_latents(audio_path=[ref])
        except Exception as e:
            log('  voix %s : %s' % (k, e))
    ETAT['xtts'] = m
    log('Prêt (XTTS) : %d voix en %.0f s.' % (len(ETAT['latents']), time.time() - t0))


def charger_voix():
    if MOTEUR == 'xtts':
        return charger_xtts()
    return charger_qwen()


def charger_qwen():
    log('Chargement du modèle de voix (%s)...' % MODELE_BASE)
    m = _charger(MODELE_BASE)
    for k in PERSONAS:
        ref = os.path.join(D_REFS, k + '.wav')
        if not os.path.exists(ref):
            continue
        with open(os.path.join(D_REFS, k + '.txt'), encoding='utf-8') as f:
            txt = f.read().strip()
        try:
            ETAT['prompts'][k] = m.create_voice_clone_prompt(ref_audio=ref, ref_text=txt)
        except Exception as e:
            log('  voix %s : %s' % (k, e))
    ETAT['modele'] = m
    log('Prêt : %d voix.' % len(ETAT['prompts']))


def _prompt(persona):
    p = ETAT['prompts'].get(persona)
    if p is None:
        p = ETAT['prompts'].get(VP.persona('', sexe='F' if '_F_' in persona else 'M'))
    return p


def generer_lot(paires):
    """[(persona, texte), ...] -> [octets .wav, ...]. Le modèle dit plusieurs répliques d'un coup presque aussi vite
    qu'une seule (il est limité par le nombre de pas, pas par le calcul) : on regroupe autant que possible."""
    if ETAT['faux']:
        import numpy as np
        out = []
        for persona, texte in paires:
            sr = 24000
            n = int(sr * min(3.0, .05 * len(texte) + .3))
            t = np.arange(n) / sr
            f0 = 150 + 25 * (sum(map(ord, persona)) % 9)
            out.append(_wav_bytes(.3 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 1.2), sr))
        return out
    if MOTEUR == 'xtts':
        import torch
        out = []
        with ETAT['verrou'], torch.inference_mode():
            t0 = time.time()
            audio = 0.0
            for persona, texte in paires:
                lat = ETAT['latents'].get(persona) or ETAT['latents'].get(
                    VP.persona('', sexe='F' if '_F_' in persona else 'M'))
                r = ETAT['xtts'].inference(texte, 'fr', lat[0], lat[1], temperature=0.7, top_p=0.85, top_k=50,
                                           repetition_penalty=10.0, enable_text_splitting=False)
                audio += len(r['wav']) / 24000.0
                out.append(_wav_bytes(r['wav'], 24000))
            ETAT['duree'] = time.time() - t0
            ETAT['rtf'] = ETAT['duree'] / max(.1, audio)
            ETAT['faits'] += len(paires)
        return out
    items = []
    for persona, _ in paires:
        items += list(_prompt(persona))
    with ETAT['verrou']:
        t0 = time.time()
        wavs, sr = ETAT['modele'].generate_voice_clone(text=[t for _, t in paires], language=[LANGUE] * len(paires),
                                                       voice_clone_prompt=items)
        ETAT['duree'] = time.time() - t0
        ETAT['faits'] += len(paires)
    return [_wav_bytes(w, sr) for w in wavs]


def generer(persona, texte):
    return generer_lot([(persona, texte)])[0]


# --- répliques demandées en direct par le jeu : regroupées quand plusieurs persos parlent en même temps
FILE_DIRECT = []
VERROU_FILE = threading.Condition()
DERNIER_DIRECT = [0.0]


def _travail_direct():
    while True:
        with VERROU_FILE:
            while not FILE_DIRECT:
                VERROU_FILE.wait()
            lot = FILE_DIRECT[:6]
            del FILE_DIRECT[:6]
        try:
            t0 = time.time()
            res = generer_lot([(d['persona'], d['texte']) for d in lot])
            for d, r in zip(lot, res):
                d['wav'] = r
            # V29b : on note chaque fabrication en direct (pour voir ce qui fait attendre le jeu)
            attente = max(time.time() - d['t0'] for d in lot)
            log('en direct : %d réplique(s), %d lettres, fabriquées en %.1f s (%.2f s par seconde de voix), '
                'demandée il y a %.1f s' % (len(lot), sum(len(d['texte']) for d in lot), time.time() - t0,
                                             ETAT.get('rtf', 0.0), attente))
        except Exception as e:
            log('erreur génération :', str(e)[:200])
            for d in lot:
                d['erreur'] = str(e)[:200]
        for d in lot:
            d['fini'].set()


def dire_direct(persona, texte):
    d = dict(persona=persona, texte=texte, fini=threading.Event(), t0=time.time())
    DERNIER_DIRECT[0] = time.time()
    with VERROU_FILE:
        FILE_DIRECT.append(d)
        VERROU_FILE.notify()
    d['fini'].wait(120)
    if 'wav' not in d:
        raise RuntimeError(d.get('erreur', 'trop long'))
    return d['wav']


def prechauffer(liste, en_jeu=False):
    """dit à l'avance les répliques connues, par lots. Pendant que tu joues (en_jeu), seulement quand le jeu n'a rien
    demandé depuis 20 s, par petits lots, pour ne jamais faire attendre une réplique en direct."""
    os.makedirs(D_CACHE, exist_ok=True)
    liste = [dict(it, nom=VP.cle(it['persona'], it['texte'], MOTEUR)) for it in liste if it.get('texte')]
    a_faire = [it for it in liste if not os.path.exists(os.path.join(D_CACHE, it['nom']))]
    ETAT['a_prechauffer'] = len(a_faire)
    if not a_faire:
        return
    log('Répliques à préparer : %d%s' % (len(a_faire), ' (en douce pendant le jeu)' if en_jeu else ''))
    taille = 1 if en_jeu else (4 if MOTEUR == 'xtts' else 8)
    # lots de longueurs voisines : la plus longue réplique d'un lot fixe sa durée ; en jeu, les phrases de notre
    # perso d'abord (il en dit dans chaque dialogue), les plus courtes d'abord
    a_faire.sort(key=lambda it: (it['persona'] != 'joueur' if en_jeu else 0, len(it['texte'])))
    t0 = time.time()
    fait = 0
    for i in range(0, len(a_faire), taille):
        lot = [it for it in a_faire[i:i + taille] if not os.path.exists(os.path.join(D_CACHE, it['nom']))]
        if en_jeu:
            # V29b : seulement quand le jeu ne demande rien depuis 6 s, une réplique à la fois (une réplique demandée
            # en direct n'attend jamais plus que la fin de celle en cours)
            while time.time() - DERNIER_DIRECT[0] < 6 or FILE_DIRECT:
                time.sleep(.5)
        if lot:
            try:
                for it, data in zip(lot, generer_lot([(it['persona'], it['texte']) for it in lot])):
                    _ecrire(os.path.join(D_CACHE, it['nom']), data)
            except Exception as e:
                log('  lot raté : %s' % str(e)[:160])
        fait = min(len(a_faire), i + taille)
        ETAT['prechauffe'] = fait
        if (i // taille) % (50 if en_jeu else 5) == (49 if en_jeu else 4) or fait == len(a_faire):
            reste = (time.time() - t0) / fait * (len(a_faire) - fait)
            log('  %d/%d répliques prêtes (encore ~%d min)' % (fait, len(a_faire), reste // 60 + (1 if reste else 0)))


def _liste_repliques():
    p = os.path.join(ICI, 'repliques.json')
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []


def _surveiller_parent(pid):
    """le serveur s'arrête tout seul quand le jeu est fermé (même s'il a planté)."""
    import ctypes
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x00100000, False, pid)           # SYNCHRONIZE
    if not h:
        return
    while True:
        if k32.WaitForSingleObject(h, 2000) == 0:           # le processus du jeu est terminé
            log('Le jeu est fermé : arrêt du serveur de voix.')
            os._exit(0)


class Serveur(ThreadingHTTPServer):
    # sous Windows, « réutiliser l'adresse » laisserait un deuxième serveur prendre le même port : on l'interdit
    allow_reuse_address = sys.platform != 'win32'
    allow_reuse_port = False
    daemon_threads = True


class Gestion(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, d):
        b = json.dumps(d).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith('/etat'):
            nv = len(PERSONAS) if ETAT['faux'] else len(ETAT['latents'] if MOTEUR == 'xtts' else ETAT['prompts'])
            self._json(200, dict(ok=True, voix=nv, cache=D_CACHE, moteur=MOTEUR,
                                 faits=ETAT['faits'], faux=ETAT['faux'], derniere_duree=round(ETAT['duree'], 2),
                                 prechauffe=ETAT['prechauffe'], a_prechauffer=ETAT['a_prechauffer']))
        else:
            self._json(404, dict(ok=False))

    def do_POST(self):
        if not self.path.startswith('/dire'):
            return self._json(404, dict(ok=False))
        try:
            n = int(self.headers.get('Content-Length', '0'))
            d = json.loads(self.rfile.read(min(n, 20000)).decode('utf-8'))
            data = dire_direct(str(d.get('persona', 'joueur')), str(d['texte'])[:300])
            self.send_response(200)
            self.send_header('Content-Type', 'audio/wav')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            log('erreur /dire :', str(e)[:200])
            try:
                self._json(500, dict(ok=False, erreur=str(e)[:200]))
            except Exception:
                pass



def _retirer_modele(nom):
    import shutil
    d = os.path.join(os.environ['HF_HOME'], 'hub', 'models--' + nom.replace('/', '--'))
    if os.path.isdir(d) and os.path.abspath(d).startswith(os.path.abspath(ICI)):
        shutil.rmtree(d, ignore_errors=True)
        log('Modèle %s retiré (il ne sert plus).' % nom)


def main():
    args = sys.argv[1:]
    if '--parent' in args:
        try:
            pid = int(args[args.index('--parent') + 1])
            threading.Thread(target=_surveiller_parent, args=(pid,), daemon=True).start()
        except Exception:
            pass
    srv = None
    if '--preparer' not in args:
        # on réserve le port tout de suite : si un serveur tourne déjà (ou démarre), celui-ci s'arrête aussitôt
        # au lieu de charger un deuxième modèle sur la carte graphique
        srv = Serveur(('127.0.0.1', PORT), Gestion)
    if '--faux' in args:
        ETAT['faux'] = True
    else:
        if '--preparer' in args:
            reverifier()
        inventer_voix()
        charger_voix()
        if '--preparer' in args:
            prechauffer(_liste_repliques())
            if MOTEUR == 'xtts' and ETAT['latents'] and not os.environ.get('VOIX_GARDER_QWEN'):
                _retirer_modele(MODELE_BASE)       # le Qwen qui disait les répliques ne sert plus (4,5 Go)
            log('Voix prêtes. Tu peux fermer cette fenêtre et lancer le jeu.')
            return
    threading.Thread(target=_travail_direct, daemon=True).start()
    log('Serveur de voix prêt sur http://127.0.0.1:%d' % PORT)
    # V29b : la préparation en douce revient, mais polie : seulement quand le jeu ne demande rien depuis 6 s, une
    # réplique à la fois (avant : par lots, après 20 s, et elle faisait attendre les répliques en direct). Elle finit
    # les répliques connues pas encore faites (les ~640 phrases de notre perso ajoutées en version 29).
    if not ETAT['faux'] and '--sans-prep' not in args:
        threading.Thread(target=lambda: (time.sleep(8.0), prechauffer(_liste_repliques(), en_jeu=True)),
                         daemon=True).start()
    srv.serve_forever()


if __name__ == '__main__':
    try:
        main()
    except OSError as e:
        if getattr(e, 'winerror', None) == 10048 or getattr(e, 'errno', None) in (98, 10048):
            log('Serveur de voix déjà lancé ou port occupé :', e)
        else:
            import traceback
            log('ERREUR (fichiers / disque) :', traceback.format_exc())
    except Exception as e:
        import traceback
        log('ERREUR :', traceback.format_exc())
        raise
