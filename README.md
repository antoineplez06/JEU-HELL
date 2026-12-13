# Nuit en ville – Niveau 1 (version 11)

Jeu 3D en Python (moteur Ursina) : une rue la nuit, une épicerie de nuit (le Pakpak), une boîte (Le Velours)
avec sa file d'attente et son videur, un skatepark derrière une ruelle, des gens qui ont tous leur caractère.
Persos en ragdoll façon TABS, style « livre d'images la nuit ».

## Début de partie

Tu commences dans ta chambre d'appart étudiant (en bazar) : choisis ta tenue, douche ou pas, déo, parfum,
dents, rasage, pâtes, bière tiède, tirelire... Ta dégaine (style, odeur, flow) change ce que les gens pensent
de toi, le videur compris. « Sortir de l'appart » : tu arrives devant ton immeuble, à l'ouest de la rue
(« Rentrer chez toi » devant la même porte ; les bouteilles de VIP volées y deviennent des trophées).

Dans la boîte : bar (commander, offrir un verre), carré VIP (bouteilles géantes), bouteilles de VIP à voler,
gens qui viennent te parler. « Discuter » lance des conversations à embranchements (scenarios_texte.py).

Toutes les 1 à 2 minutes, il se passe quelque chose dans la boîte (club.py) : coupure de courant, anniversaire,
tube des mariages, happy hour, demande en mariage sur la piste, baston de chemises, machine à fumée folle,
dédicace du DJ, slow, chenille d'enterrement de vie de garçon. Approche-toi : E propose les choix du moment.
Pendant le noir, la fumée ou la baston, personne ne regarde ses verres (ni les bouteilles du carré VIP).
Certaines conversations déclenchent elles-mêmes ces événements.

Les persos ont des proportions d'adulte et un vrai visage (yeux, paupières, sourcils, bouche) qui change
d'expression : joie, rire, colère, surprise, tristesse, dégoût, ivresse, méfiance... (`expressions.py`).
Ils clignent des yeux, bougent la bouche quand ils parlent, tournent la tête vers toi quand tu passes,
fument avec une vraie clope, regardent leur téléphone, font des selfies, mettent les mains dans les poches...

## Rouler (joints et clopes roulées)

Le dealer vend de la beuh et du shit (plus de joints tout faits). Au Pakpak (sous le comptoir) : feuilles avec
cartons, tabac à rouler, grinder, Clipper (sa tige sert à tasser). Assis (sur un banc...), « Rouler » ouvre le
mini-jeu (`roulage.py`), vu de près sur tes genoux, avec tes deux mains :
- survoler un objet : il s'éclaire et une bulle dit ce que c'est et les touches possibles ;
- clic : prendre / poser (poser SUR un objet = mettre dedans) ; glisser : déplacer n'importe quel objet, même posé ;
- R maintenu : tourner le grinder, rouler, remonter, tortiller le bout ; Espace maintenu : pincer le tabac,
  effriter le shit, casser une clope, plier le tonc, mélanger, tasser (à la verticale avec le Clipper ou une clope),
  coller ; clic droit : ouvrir le grinder, retourner la feuille, le feu (maintenu) ; T : la transition (au bon
  moment) ; L : lécher la colle ; molette : forme du tonc ; Échap : ranger.
Chaque geste a sa jauge et sa zone verte. Rien n'est imposé : demande aux gens « Tu sais rouler ? ». À la fin le
joint est noté sur 20 (critère par critère) : mieux il est roulé, plus il tape quand tu le fumes.

## Lancer

Double-clic sur **`Lancer le jeu.bat`** (Windows). Il installe Python 3.12, Ursina et numpy si besoin.
Sinon : `python nuit_en_ville.py`.

## Touches par défaut (réassignables dans Paramètres → Touches)

Une touche = une action. En bas de l'écran, une petite aide dit ce que font les touches en ce moment.
Le clavier suit la disposition de Windows : sur un clavier AZERTY, Z avance et A est bien A (`clavier.py`).

| Action | Touche |
|---|---|
| Bouger / courir / sauter | ZQSD (ou flèches) / Maj / Espace |
| Interagir : parler, prendre, acheter, monter, s'asseoir | E |
| Frapper | Clic gauche |
| Utiliser ce que tu tiens (boire, fumer...) ; maintenir = cul sec | Clic droit |
| Pousser / lancer ce que tu tiens | F / G |
| Changer d'objet | Molette (ou 1 à 6) |
| Crier (sur un véhicule : klaxon ou sonnette) | R |
| Danser (encore = autre danse) / pisser / se laisser tomber | B / X / C |
| Cacher dans le caleçon / ressortir | A |
| Tout afficher (PV, argent, madness, tâches) | Tab (maintenir) |
| Arbre de compétences | K |
| Vue 1re / 3e personne | V (ou F5) |
| Plein écran / fenêtre | F11 |
| Mesures de performance (fps, ce qui rame) | F3 |
| Pause | Échap |

À vélo ou en skate : Avancer = pédaler, Reculer = freiner ou wheelie, Sauter = saut ; en l'air,
Gauche/Droite = 360, Reculer = backflip (vélo) ou kickflip (skate), Avancer = Superman ou grab.

En 1re personne, on voit ses mains et ce qu'on tient (boire, fumer, frapper...).

## Style

« BD satirique la nuit » : traits d'encre, trame de points, lampadaires au sodium, immeubles à toits de zinc.
Paramètres → Affichage → « Style BD » pour couper ces effets.

## Fichiers

`nuit_en_ville.py` (le jeu), `gens.py`, `dialogues.py`, `combat.py`, `objets.py`, `boite.py`, `competences.py`,
`noms_jauges.py` (noms des paliers des jauges), `perf.py` (optimisations, F3, perf.txt), `physique_rapide.py` (physique compilée), `son.py` (son), `vue_fp.py` (mains en 1re personne), `expressions.py` (visages), `roulage.py` (mini-jeu de roulage), `apparence.py`, `appart.py`, `scenarios.py`, `scenarios_texte.py`, `club.py`, `substances.py`, `voix.py`, `magasin.py`, `soiree.py`, `ivresse.py`, `boissons.py`, `police.py`, `vie.py`, `physique.py`, `persos.py`,
`decor.py`, `formes.py`, `rendu.py`, `interface.py`, `reglages.py`, `test_jeu.py`.
Les polices du dossier `polices` sont sous licence libre SIL OFL (voir `polices/LICENCES_OFL.txt`).

## Son et musique

- Dans la boîte, le DJ passe les morceaux du dossier **`musique`** : mets-y tes propres MP3 (ou OGG, WAV, FLAC).
  Depuis la rue, ils sont étouffés comme à travers les murs (la version étouffée est fabriquée une fois, dans `musique_cache`).
- Si le dossier est vide, ce sont les 5 morceaux pop originaux du jeu (`sons/musique`), composés pour le jeu.
- Bruitages et ambiances : `sons/bruits`. Volumes dans Paramètres → Son.

## Performances

- Paramètres → Affichage → **Limite d'images** : Illimitée (par défaut), 240, 144, 60 ou synchro écran.
- La physique utilise **numba** (installé par le lanceur) : environ 6 fois plus rapide. Le premier lancement
  après l'installation prend quelques secondes de plus (compilation), ensuite c'est gardé en cache.

Les voix des persos utilisent le module edge-tts (installé par le lanceur) et une connexion internet.

Les marques du jeu sont des parodies. Les drogues du jeu sont une satire : leurs « règles » sont des règles de jeu, pas des informations réelles. L'abus d'alcool est dangereux pour la santé, à consommer avec
modération. Fumer tue.
