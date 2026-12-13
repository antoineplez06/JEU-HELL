# Nuit en ville – Niveau 1 (version 14)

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
cartons, tabac à rouler, grinder, Clipper (sa tige sert à tasser). Assis (sur un banc...) avec le matos, une
petite aide « J Rouler » apparaît en bas (debout aussi, si tu as la compétence) : J ouvre le
mini-jeu (`roulage.py`), vu de près sur tes genoux, avec tes deux mains :
- survoler un objet : il s'éclaire et une bulle dit ce que c'est et les touches possibles ;
- clic : prendre / poser (poser SUR un objet = mettre dedans) ; glisser : déplacer n'importe quel objet, même posé ;
- R maintenu : tourner le grinder, rouler, remonter, tortiller le bout ; Espace maintenu : pincer le tabac,
  effriter le shit, casser une clope, plier le tonc, mélanger, tasser (à la verticale avec le Clipper ou une clope),
  coller ; clic droit : ouvrir le grinder, retourner la feuille, le feu (maintenu) ; T : la transition (au bon
  moment) ; L : lécher la colle ; molette : forme du tonc ; Échap : ranger.
Chaque geste a sa jauge et sa zone verte. Rien n'est imposé : demande aux gens « Tu sais rouler ? ». À la fin le
joint est noté sur 20 (critère par critère) : mieux il est roulé, plus il tape quand tu le fumes.

## Ton prénom, tes papiers, ton téléphone

Au premier « Jouer », choisis ton prénom : Oxollis, Tonio ou Furituus (il est écrit sur ta carte d'identité).
Tu as ta carte et tes clés sur toi (touche I : tes poches). Si tu tombes bourré ou défoncé, elles peuvent glisser
de ta poche (jamais sobre, 30 % au maximum) : elles restent un moment par terre, ramasse-les vite. Sans tes clés,
tu ne peux plus rentrer chez toi... ni taper de la coke. Le videur la demande :
sans carte, pas d'entrée. Sur ton téléphone (touche T) :
- **Téléscam** : un faussaire vend des fausses cartes. Au bout de 30 s, son cousin arrive **en mobylette**, se gare
  au bord de la route au plus près de toi et t'attend 1 min 15 (flèche d'objectif) : va le voir, E, il te tend
  l'enveloppe. Si tu traînes, il repart... avec ton argent. « Débrouille » 1 à 5 € (imprimée sur une
  feuille A4, et c'est pas toi sur la photo : passe 5 % du temps), « Classique » 20 € (déchirée, né le 43 mars :
  50 %), « Premium » 50 € (parfaite : 100 %). Une fausse repérée est confisquée.
- **Téléphone** : appelle ton daron. La vérité marche 3 % du temps (sinon il ne répond plus pendant 5 min) ; le
  mensonge des courses, il faut le prouver... (indice : l'appareil photo et le Pakpak). Il donne 100 € une fois.
- **Appareil photo** : on vise avec la souris, clic gauche pour la photo.
Ton compte en banque a 120 € : le distributeur (DAB, devant le Pakpak) retire 20 € à chaque fois.

## La boîte (version 14, plan d'Enzo)

Le Velours a été refait : la piste au centre (dalles lumineuses au rythme de la musique), le DJ contre le mur ouest,
le **carré VIP en hauteur** au sud-ouest (escalier à côté du bar, garde-corps, banquettes, bouteilles à voler sur
les tables), le **bar** le long du mur sud, le **vestiaire** au nord-est (Josiane garde tes affaires : 2 € la pièce),
et une aile à l'ouest : le **fumoir** (on ne fume que là : sinon deux avertissements, puis dehors ; on peut s'y asseoir
pour rouler), les **toilettes hommes** et les **toilettes femmes** (pisser aux toilettes, c'est enfin propre).

## La trace (version 14)

Clic droit avec la coke en main (il faut tes clés) : le téléphone posé à plat, vu de près, avec tes mains.
Verser (pochon, Espace au-dessus de l'écran), écraser les cailloux (clés, Espace, pas trop longtemps), tracer la
ligne (carte : glisser), rouler le billet (R, relâcher dans le vert), sniffer (Espace le long de la ligne, à la bonne
vitesse ; relâcher en écartant le billet, sinon tu souffles dedans). Clic droit sur la poudre qui reste : sur les
gencives. Note sur 20 ; l'effet dépend de ce que tu as vraiment sniffé. Devant les gens, on peut te voir (dans la
boîte : dehors) ; dans les toilettes, personne.

## Le briquet, le Clipper et les clopes (version 14)

Avec un briquet ou un Clipper en main, **clic droit maintenu = la flamme** (elle s'éteint quand tu relâches).
L'essence baisse très lentement (25 min de flamme pour un briquet, 40 pour un Clipper) ; vide, il ne sert plus.
Toi et les gens portez vraiment la clope ou le joint à la bouche. Les trous de boulette se voient sur le pull.

## La démarche sous substances (version 14)

Tu bouges différemment selon ce que tu as pris (toujours jouable, juste plus dur) : **alcool** = tu tournes en
retard et tu dépasses, écarts de côté ; **joint** = les touches répondent en retard, tu bloques parfois sur un
détail ; **coke** = nerveux, réponse sèche, tu survires et tu ne tiens pas en place ; **taz** = tu glisses (freinage
mou) et la musique t'attire ; **LSD** = les directions tournent lentement, la vitesse ondule ; **poppers** = gros
roulis de côté, jambes en coton, tu trébuches si tu cours. « Contrôles bourrés assistés » adoucit tout.

## Les délires (touche N, version 14)

Sous substances, la touche **N** ouvre « ta tête te propose » : 25 conneries possibles selon ce que tu as pris et
ce qu'il y a autour de toi. Te cacher dans une poubelle (ça sème même la police), faire une sieste sous une voiture
garée (ça dessoûle un peu), câlin au lampadaire ou à un arbre, « JE SUIS LE ROI DU MONDE » debout sur un banc,
parler à ton reflet dans la fontaine, parler aux pigeons (ils viennent picorer), applaudir les voitures, faire du
stop, grimaces à la vitrine, faire l'avion, compter les étoiles allongé, l'ange sur le bitume, des pompes, un salto
arrière (réussi... ou pas), air guitar, la danse de la poule, hurler à la lune, fixer tes mains, mâchouiller,
tourner jusqu'à tomber, la statue vivante (les gens donnent des pièces), chanter à tue-tête, expliquer le sens de
la vie à quelqu'un, lui masser les épaules. Les gens réagissent. E, N ou Espace pour arrêter.

## Les gens (version 14)

Des scènes de rue qu'on comprend d'un coup d'œil : le balayeur et son chariot, le musicien (donne-lui 1 €), la
joggeuse du parc, la mamie et son chien (il aboie), la touriste qui photographie la fontaine (elle te demande
parfois une photo), le cadre qui s'embrouille au téléphone, le couple qui se dispute, le pote qui vomit dans le
caniveau et celui qui lui tient la tête, la fille qui attend son VTC, Gérard qui fait la manche, la jongleuse, le
mec qui refait ses lacets, le vendeur de roses devant la boîte, Papi Lucien et son journal. Une étiquette discrète
au-dessus de la tête dit ce que fait la personne que tu regardes. De près (moins de 12 m), les gens passent en
version détaillée : vraies mains à cinq doigts (bagues, vernis), cheveux mèche par mèche, oreilles, coutures,
passants, braguette, fermeture éclair, lacets. Chacun a ses petits accessoires (montre, bracelets, boucles
d'oreilles, piercing, écouteurs, collier, sac banane, tatouage, taches de rousseur, bandes sur les baskets...).

**Les regards.** Les yeux bougent vraiment : les gens te regardent quand tu passes (un moment, puis ils détournent
les yeux ; les timides moins longtemps, ceux qui t'en veulent te fixent), regardent celui qui parle dans leur groupe,
baissent les yeux sur leur téléphone. Quand quelqu'un te parle, il te regarde dans les yeux (la caméra). Petites
saccades comme de vrais yeux, clignements, la tête qui hoche quand on parle. Ton perso regarde là où tu regardes,
et la personne qui te parle.

## PV, bagarres et mort

Tu as 100 PV, pas un de plus, et ils ne remontent plus tout seuls (manger en rend). Les coups font perdre des
PV, une voiture -50 PV. À 0 PV, tu meurs : écran de fin, « Recommencer la soirée » ou « Quitter ».
Les groupes posés par terre ont une enceinte : tu peux la voler (E). Tout le groupe te court après et te frappe ;
celui qui te touche la reprend. Avec l'enceinte en main, clic droit : le son à fond.

## Inventaire et Pakpak

10 objets maximum (touches 1 à 9 et 0). Appuyer sur le numéro de l'objet que tu tiens le range : mains vides
(ou touche H, ou la molette). Au Pakpak, le catalogue reste ouvert : prends-en plusieurs d'un coup.
Chewing-gum (rayon snacks) : sous taz, on serre les dents et on perd 5 PV par minute (20 PV au maximum par taz) ;
avec un chewing-gum en bouche (4 minutes), plus rien.

## Manger

Au fond du Pakpak, le rayon **Nourriture** (pizza, kebab, pâtes, nouilles, croque, taboulé, viennoiseries, pain,
fruits) : manger fait baisser l'ivresse, rend des PV et aide à passer une crise blanche.

## Cannabis

Un joint allumé se consume tout seul (moins vite s'il est bien roulé) ; une taffe prend presque 2 secondes. Mal
roulé : trous de boulette. La beuh détend (on rigole, couleurs plus belles, plus à l'aise pour parler, la dalle) ;
le shit rend un peu parano et donne mal au crâne ; les deux ensemble mélangent. Trop fumer sans habitude : crise
blanche (assieds-toi, de l'eau, du sucre). Beaucoup d'alcool + joint : le monde tourne. Tu peux faire tirer les
gens (« Tu veux tirer ? ») : ceux qui acceptent te disent ce qu'ils en pensent ; les autres refusent selon qui ils
sont, poliment, en t'insultant, en te prenant pour un fou, ou en partant. Ceux qui fument viennent parfois
d'eux-mêmes te demander une feuille, du feu, du tabac... ou une taffe (attention, le briquet prêté ne revient pas
toujours). Arbre de compétences « Cannabis ».
Les effets des drogues durent plus longtemps qu'avant, selon la dose (cocaïne ~2 min par trace, taz ~7 min,
LSD ~12 min, poppers 35 s, joint de 5 à 12 min).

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
| Changer d'objet | Molette (ou 1 à 9 et 0) |
| Mains vides | H |
| Rouler (assis, avec le matos) | J |
| Délire (sous substances) | N |
| Crier (sur un véhicule : klaxon ou sonnette) | R |
| Danser (encore = autre danse) / pisser / se laisser tomber | B / X / C |
| Cacher dans le caleçon / ressortir | A |
| Tout afficher (PV, argent, madness, tâches) | Tab (maintenir) |
| Arbre de compétences | K |
| Sortir / ranger le téléphone | T |
| Regarder tes papiers (portefeuille) | I |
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
`noms_jauges.py` (noms des paliers des jauges), `livraison.py` (le livreur Téléscam), `demarche.py` (la démarche
sous substances), `delires.py` et `poses_delires.py` (les délires), `activites.py` (les scènes de rue), `details.py`
(les persos détaillés de près), `briquet.py`, `trace_coke.py`, `cle_coke.py`, `perf.py` (optimisations, F3, perf.txt), `physique_rapide.py` (physique compilée), `son.py` (son), `vue_fp.py` (mains en 1re personne), `expressions.py` (visages), `roulage.py` (mini-jeu de roulage), `apparence.py`, `appart.py`, `scenarios.py`, `scenarios_texte.py`, `club.py`, `substances.py`, `voix.py`, `magasin.py`, `soiree.py`, `ivresse.py`, `boissons.py`, `police.py`, `vie.py`, `physique.py`, `persos.py`,
`decor.py`, `formes.py`, `rendu.py`, `interface.py`, `reglages.py`, `test_jeu.py`.
Les polices du dossier `polices` sont sous licence libre SIL OFL (voir `polices/LICENCES_OFL.txt`).

## Son et musique

- Dans la boîte, le DJ passe les morceaux du dossier **`musique`** : mets-y tes propres MP3 (ou OGG, WAV, FLAC).
  Depuis la rue, ils sont étouffés comme à travers les murs (la version étouffée est fabriquée une fois, dans `musique_cache`).
- Si le dossier est vide, ce sont les 5 morceaux pop originaux du jeu (`sons/musique`), composés pour le jeu.
- Bruitages et ambiances : `sons/bruits`. Volumes dans Paramètres → Son.

## Performances

- Paramètres → Affichage → **Limite d'images** : Illimitée (par défaut), 240, 144, 60 ou synchro écran.
- Les persos lointains gardent un modèle simple ; la version détaillée (mains, coutures...) n'est dessinée que de
  près. Les cerveaux des gens loin de toi tournent moins souvent.
- La physique utilise **numba** (installé par le lanceur) : environ 6 fois plus rapide. Le premier lancement
  après l'installation prend quelques secondes de plus (compilation), ensuite c'est gardé en cache.

Les voix des persos utilisent le module edge-tts (installé par le lanceur) et une connexion internet.

Les marques du jeu sont des parodies. Les drogues du jeu sont une satire : leurs « règles » sont des règles de jeu, pas des informations réelles. L'abus d'alcool est dangereux pour la santé, à consommer avec
modération. Fumer tue.
