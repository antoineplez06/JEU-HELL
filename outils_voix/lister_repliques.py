# -*- coding: utf-8 -*-
"""
Fabrique outils_voix/repliques.json : les répliques connues à l'avance (phrases des archétypes, de Marl, drague du
joueur...), avec la voix qui les dira et le nom du fichier en cache. Le serveur de voix les dit pendant l'installation
(--preparer), pour que les persos répondent tout de suite en jeu. À lancer avec le Python du JEU (pas celui du venv) :

    python outils_voix/lister_repliques.py
"""
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
JEU = os.path.dirname(ICI)
sys.path.insert(0, JEU)
os.chdir(JEU)
sys.argv = [sys.argv[0]]

import voix_personas as VP  # noqa: E402
import voix  # noqa: E402
import gens  # noqa: E402
import club  # noqa: E402
import dialogues  # noqa: E402

CLES = ('ambiance', 'salut', 'sujet_ok', 'feu_oui', 'feu_non', 'insulte', 'frappe')


def lignes(v):
    return [v] if isinstance(v, str) else [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


def main():
    out, vus = [], set()

    def ajoute(persona, texte):
        t = voix._nettoie(texte)
        if not t or len(t) > 220 or '{' in t:
            return
        nom = VP.cle(persona, t)
        if nom in vus:
            return
        vus.add(nom)
        out.append(dict(persona=persona, texte=t, nom=nom))

    for arch, d in gens.ARCH.items():
        if arch not in VP.ARCHETYPES:
            continue
        textes = [t for k in CLES for t in lignes(d.get(k))] + lignes(club.OFFRIR.get(arch))
        for sexe in ('M', 'F'):
            for k in range(VP.N_VARIANTES):
                for t in textes:
                    ajoute('%s_%s_%d' % (arch, sexe, k), t)
    for t in club.MARL_AMBIANCE:
        ajoute('marl', t)
    for liste in dialogues.PHRASES.values():
        for t in liste:
            ajoute('joueur', t)
    # V29 : ce que NOTRE perso dit maintenant à voix haute (répliques choisies dans les dialogues, insultes,
    # philosophie, sa vie, poèmes) : préparées à l'avance pour qu'il réponde tout de suite
    import re
    import parole
    for t in dialogues.INSULTES + dialogues.PHILO + dialogues.VIE + [p_.replace('\n', ' ') for p_ in dialogues.POEMES]:
        ajoute('joueur', t)
    for f in ('dialogues.py', 'scenarios_texte.py', 'scenarios.py', 'club.py', 'boite.py', 'cannabis.py', 'magasin.py',
              'substances.py', 'activites.py', 'police.py', 'papiers.py'):
        try:
            src = open(os.path.join(JEU, f), encoding='utf-8').read()
        except OSError:
            continue
        for m in re.finditer(r"[\'\"](«[^«»\n]{1,120}»)[\'\"]", src):
            t = parole.texte_parle(m.group(1).replace("\\'", "'").replace('\\"', '"'))
            if t:
                ajoute('joueur', t)
    with open(os.path.join(ICI, 'repliques.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    print('%d répliques listées' % len(out))


if __name__ == '__main__':
    main()
