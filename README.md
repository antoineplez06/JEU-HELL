# Nuit en ville – Niveau 1 (version 31)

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

## Pour les collègues : avoir le jeu comme Enzo (avec les voix)

1. Télécharger le dépôt (bouton vert « Code » → « Download ZIP ») et le dézipper.
2. Lancer **`Lancer le jeu.bat`** : il installe Python et ce qu'il faut, puis lance le jeu.
3. Les voix : les ~1 200 répliques déjà enregistrées sont dans `voix_cache/` et se jouent tout de suite, avec les
   mêmes voix que chez Enzo (les voix de référence sont dans `outils_voix/voix_persos/`).
4. Pour que **toutes** les répliques aient ces voix (celles pas encore enregistrées, et quelques répliques du
   joueur), lancer une fois **`outils_voix/installer_voix.bat`** : il télécharge le moteur de voix XTTS v2 (~2 Go,
   licence Coqui : usage non commercial uniquement, à accepter soi-même). Une carte graphique NVIDIA est conseillée.
   Ensuite le jeu fabrique tout seul les répliques manquantes, avec les mêmes voix.

## Version 31 : la cuillère, Zauzeil et la pharmacie de garde

- **Marl parle enfin** : dans le carré VIP, « Commander une bouteille » passait toujours devant « Parler à Marl ». Maintenant, près de lui, c'est lui d'abord.
- **Baltazar, le SDF de la route** : assis en tailleur sur la ligne blanche du milieu (les voitures passent des deux côtés), il mange ses raviolis froids à la cuillère. Il porte un manteau marron troué, un pantalon bleu troué, des cheveux blancs et une grande barbe.
  - Si tu essaies de lui voler sa cuillère comme ça, il la serre contre lui.
  - Si tu lui donnes une pièce (1 €), il la regarde, la mord et la tourne dans tous les sens pendant 9 secondes. C'est le moment de voler la cuillère.
- **Zauzeil** : blond, tout en noir (débardeur, pantalon, chaussures), il est adossé à un arbre dans le coin sud-ouest du parc.
  - En plus des discussions habituelles, tu peux lui demander une ordonnance de Ritaline ou de benzos.
  - C'est du troc : une ordonnance contre un taz. Sans taz sur toi (barre, poches ou caleçon), il refuse.
- **La pharmacie de garde** (en face de la boîte) est ouverte : E devant la porte pour entrer. Sylvie, la pharmacienne, prend l'ordonnance : **10 benzos** ou **3 boules de Ritaline**.
- **Benzos** : un cachet s'avale comme un demi de bière (mêmes effets que l'alcool).
- **Ritaline** : il faut la cuillère. Tu poses la boule sur le téléphone, tu l'écrases à la cuillère, tu traces à la carte, puis tu sniffes à la paille ou au billet. Effet : environ 2 min 30 où tu cours plus vite et sautes plus haut.
- **Coke** :
  - Une trace remplit maintenant la moitié de la barre.
  - Sans clés, tu peux quand même faire une trace : tu écrases avec la cuillère, ou à défaut avec la tranche de la carte, et tu sniffes à la paille ou au billet.

## Version 30b : vrai nez, vraies joues, vraie forme de tête (et tout optimisé)

Pour TOUS les personnages (le joueur et tous les PNJ : même système de visage).

- **Nez** sculpté dans la peau (arête, pointe, ailes, columelle ; 3 formes d'homme, 3 de femme, tirées au hasard) :
  plus de nez collé. Pointe légèrement rosée, ombre sous le nez, narines sombres. Ombrage « anime » propre (normales
  adoucies sur le nez, plus de facettes noires).
- **Joues** : pommettes en volume (plus hautes et marquées chez l'homme, plus rondes chez la femme), léger creux
  sous la pommette, rougeur peinte dans la peau.
- **Forme de la tête** (méthode Loomis + mesures réelles) : fini la boule. Les côtés et l'arrière du crâne sont
  resserrés (largeur ≈ 80 % de la longueur au lieu de 93 %), les flancs plus plats, tempes creusées ; **mâchoire**
  qui descend presque droite jusqu'à l'**angle** (gonion), puis ligne de la mâchoire en biais jusqu'au **menton**
  (carré chez l'homme, visage en V chez la femme) ; vu de 3/4 la mâchoire est un coin ; de profil le dessous de la
  mâchoire remonte vers l'oreille, le menton avance avec le petit creux sous la lèvre. Cheveux, oreilles, chapeaux,
  lunettes suivent la nouvelle forme (rien ne flotte).
- **Optimisation** : tous les maillages (persos et décor) sont dessinés avec des sommets partagés (indices) :
  ~5 fois moins de sommets à transformer, mémoire du jeu ~2,9 Go → ~2,0 Go ; lip sync 2 fois plus rapide à préparer.

## Version 30 : de vrais visages articulés (expressions, lip sync, produits)

Le visage n'est plus une coque rigide avec des morceaux collés : la peau se déforme (rig à os comme dans les jeux,
`visage.py`, jusqu'à 3 os mélangés par sommet dans le shader).

- **Mâchoire** qui tourne autour de l'articulation : elle emmène le menton, la lèvre du bas, les dents du bas et la
  langue ; elle peut partir de côté (grincer), en avant (gurning), serrer (le masséter gonfle).
- **Vraies lèvres** (arc de Cupidon, lèvre du bas plus pleine, intérieur humide) : la peau est fendue le long de la
  bouche, qui s'ouvre vraiment. Derrière : **dents** du haut et du bas (sillons entre les dents, gencives),
  **langue**, fond de la bouche sombre.
- Joues qui montent, se gonflent ou se **creusent**, **narines** qui s'ouvrent ou se pincent, nez qui se plisse,
  sourcils intérieur / extérieur séparés, paupières du haut (une par oeil : clins d'oeil) et **du bas** (sourire
  des yeux, plisser), **plis** qui apparaissent (front, entre les sourcils, nez, sillons nez-bouche).
- **Expressions en unités d'action FACS** (Ekman) : joie, rire (« ha ha » qui fait sauter la mâchoire), colère,
  cri, surprise, tristesse, dégoût, peur, douleur, mépris, ivresse, méfiance, séduction... Les paupières suivent le
  regard, les clignements ferment vite et rouvrent plus lentement, comme des vrais.
- **Lip sync** (`levres.py`, modèle JALI) : le texte de la réplique est lu en français (« ou », « on », « an »,
  « ch », lettres muettes...), changé en formes de bouche (m/b/p lèvres fermées, f/v lèvre sous les dents, ch/j
  lèvres en avant, o/ou arrondis, i étiré, l/t/d/n langue en haut...), calé sur le volume réel de la voix
  (alignement DTW), avec la co-articulation (chaque forme commence 120 ms avant le son, les lèvres arrondies
  débordent sur les voisins) ; la mâchoire suit le volume à chaque instant. Les sourcils se lèvent sur les
  syllabes accentuées et à la fin des questions.
- **Produits sur le visage** : taz = pupilles très dilatées, dents serrées qu'on voit, mâchoire qui grince de
  côté, « gurning » par moments, lèvre mordue, langue qui humecte les lèvres sèches, yeux qui tremblent à forte
  dose ; chewing-gum normal (lèvres fermées, 1,5 mâchée/s) contre chewing-gum sous taz (vite, bouche ouverte, la
  mâchoire qui tourne) ; coke = poudre sous la narine, reniflements qui reviennent pendant 1 à 2 min, on se
  frotte le nez (ça essuie la poudre) ; joint et alcool = yeux injectés ; descente = cernes ; snus = lèvre gonflée.
- **Gestes au visage, image par image** : la taffe (lèvres pincées sur le filtre, joues creusées, on garde, on
  souffle en « o » et la fumée sort de la bouche), boire au goulot (gorgées), croquer puis mâcher, avaler un
  cachet, sortir la langue, caler un snus (l'index soulève la lèvre), renifler une trace (narine bouchée, l'autre
  qui aspire, nez plissé, yeux fermés, la tête qui remonte). La clope, le joint et l'embout de la puff se posent
  entre les lèvres.
- Les PNJ teufeurs sont parfois sous taz (et mâchent du chewing-gum) : ça se voit dans la boîte.

## Version 29 : un jeu moins brouillon (voix, gestes, collisions, caméra)

Recherches avant de coder : mixage des voix dans les jeux (priorités, « loi des deux et demi », cooldowns des
« barks », ducking), atténuation du son avec la distance, tour de parole entre humains (≈ 200 ms entre deux
répliques), lip sync au volume, phases d'un geste (préparation, temps fort, maintien, retour : McNeill/Kendon),
évitement des piétons (loi du temps avant collision, Karamouzas 2014), ragdolls en sphères, plan « par-dessus
l'épaule » et règle des 180° au cinéma, checklist de « polish » (transitions, retours visuels).

- **Les voix** (nouveau `parole.py`) : une seule personne parle à la fois dans une conversation ; on choisit une
  réponse, **notre perso la dit d'abord** (avec sa voix), puis le PNJ répond après un petit blanc. Le texte
  **s'écrit au rythme de la voix** et les choix arrivent quand il a fini (Espace / clic pour aller plus vite).
  Une voix arrivée trop tard n'est plus jouée. **Volume selon la distance** (comme le vrai son : -6 dB quand la
  distance double), on entend moins quelqu'un qui parle dos à nous, presque plus à travers les murs de la boîte,
  et la voix vient de gauche ou de droite. **Plus de brouhaha** : 2 voix de PNJ au plus en même temps, la plus
  proche d'abord ; pendant un dialogue la musique et les bavardages baissent. Dans un groupe, un seul parle à la
  fois, les autres le regardent puis réagissent. La bouche suit le volume de la voix.
- **Voix à l'heure** (correctif du soir, après le retour d'Enzo : « la plupart des voix arrivent trop tard ou pas
  du tout ») : le journal du serveur montrait qu'une réplique nouvelle met en moyenne ~3,8 s à être fabriquée sur
  la RTX 3060, alors que le jeu n'attendait que 1,6 s. Maintenant : chaque réplique est **coupée en phrases** (la
  première arrive vite, la suite se fabrique pendant qu'elle est dite ; une phrase déjà faite ne l'est plus jamais
  deux fois) ; ce que dira la personne **vers qui on marche** est choisi et fabriqué à l'avance ; **nos réponses
  possibles** sont fabriquées pendant que le PNJ parle ; la conversation passe avant tout (les bavardages autour
  ne prennent plus la carte graphique pendant un dialogue, et les phrases d'une réplique coupée sont annulées) ;
  le serveur calcule en TF32 sur la carte graphique (plus rapide) et prépare en douce, quand le jeu ne lui demande
  rien, les phrases connues pas encore faites ; il note dans `outils_voix/serveur_voix.log` le temps de chaque
  réplique fabriquée en direct.
- **Un PNJ à qui on parle s'arrête**, se tourne vers nous (en douceur), et reste encore un peu après.
- **Un geste pour chaque action** (27 nouveaux) : crier en porte-voix (ou poing levé bourré), insulter (doigt
  pointé), voler (la main file et se cache dans le dos), donner (bras tendu ; l'autre attrape), renifler, manger,
  avaler un cachet, buvard sur la langue, draguer, philosopher (main au menton puis l'index), raconter sa vie,
  réciter un poème (main sur le cœur), montrer du doigt, frapper à une porte, poignée de porte, **se baisser pour
  ramasser**, prendre une photo, coucou, dégoût, se moquer, choqué, trinquer, applaudir, planquer, fouiller ses
  poches. Le geste part avec la phrase. Les foules réagissent sans tous parler en même temps : les deux plus proches
  le disent, les autres le montrent avec le corps.
- **Les gens ne se traversent plus** : les passants anticipent et s'écartent tôt (chacun prend sa droite), ceux qui
  se chevauchent se repoussent en douceur, un corps qui tombe glisse contre les gens debout et deux corps par terre
  ne passent plus l'un dans l'autre. Vraies **lunettes de soleil** (avant : une barre noire de censure), moustache
  plus crédible.
- **Caméra de dialogue** : plan par-dessus l'épaule, le visage de celui qui parle en haut de l'image, contrechamp
  quand c'est nous qui parlons, toujours du même côté (règle des 180°). Petit **passage au noir** quand le perso est
  déplacé d'un coup (file, expulsion). **Boîte plus remplie** (12 à 16 danseurs).
- Philosopher, raconter sa vie, réciter un poème, insulter : c'est maintenant notre perso qui le dit, puis l'autre
  répond (avant, le PNJ lisait nos phrases).

## Version 28 : les fringues (et la cabine d'essayage)

Recherches avant de coder : écrans de perso (Sims, Fortnite, Skate, Diablo), tissu des jeux (veste d'Alan Wake,
« jiggle bones »), anti-clipping (corps caché sous les vêtements, « Garment Support » de Cyberpunk, débattement
nul là où le tissu s'enfoncerait), ombrage propre en cel-shading (normales lissées).

- **Nouvelles pièces** : doudoune matelassée, bomber (doublure orange), veste en jean ouverte, maillot de foot
  floqué (numéro dans le dos). **Coupes de pantalon** : droit, slim, large, cargo (poches), troué (genoux),
  short, jogging (resserré aux chevilles), à pinces (le pli). **Chaussures** : baskets, claquettes-chaussettes,
  rangers, mocassins, chaussures de ville, bottines. Chaque tribu de PNJ a ses coupes et ses pompes.
- **Le tissu vit** : bas des manteaux, robes et tabliers (deux pans, devant / derrière), cordons, bout d'écharpe,
  pendentif, appareil photo, sacoche, tote bag, sac à dos. Ça traîne quand on accélère, part en avant quand on
  freine, s'envole un peu en courant, et la cuisse qui avance pousse le manteau. Rien ne rentre dans le corps.
- **Formes plus douces** : ombrage arrondi du torse et des vêtements (sans un polygone de plus).
- **Tourner sur place** : dès que le corps a tourné d'environ 40°, le pied resté derrière part le premier et
  ouvre la position, l'autre suit (avant, les jambes pouvaient se croiser).
- **La cabine d'essayage** (Fringues, dans l'appart) : la caméra va voir la pièce qu'on change ; le perso fait
  un tour sur lui-même, la nouvelle pièce apparaît dans une bouffée de tissu, puis il prend la pose (bras croisés,
  mains dans les poches, pied en avant pour montrer ses pompes...). Une carte montre le nom et le style.
  Glisser à la souris = le faire tourner, molette = zoom, flèches = un quart de tour. Boutons « Tourne-toi » et
  « Au pif ! ».
- **Voix** : le serveur démarre avec PyTorch 2.9 sans torchcodec ; les voix d'hommes trop aiguës sont descendues
  (au plus 7 demi-tons) au lieu d'être réinventées.

## Version 27 : des corps qui essaient de rester debout (physique façon GTA / Euphoria)

- **Marche et course vraies** (nouveau `locomotion.py`) : chaque pied se pose au sol et y reste pendant que le corps
  passe par-dessus (fini les pieds qui glissent), la longueur et la cadence des pas suivent la vitesse, la course a un
  temps de vol, le bassin monte/descend et se déporte sur le pied d'appui, on se penche en accélérant, on se redresse
  en freinant, on penche dans les virages, les bras pompent coudes pliés en courant. À l'arrêt les pieds restent
  plantés : si on tourne sur place ou qu'on est poussé, un pied va se replacer. On amortit en retombant d'un saut.
- **Vitesses réalistes** : marche rapide 2,2 m/s, course 6,4 m/s (avant 4,4 et 9 : on marchait à la vitesse d'un
  footing). Saut d'environ 75 cm. La police court un peu moins vite que toi en sprint.
- **Bousculé, on essaie de rester debout** (comme Euphoria dans GTA) : le corps part avec l'élan, les bras partent en
  moulinet, on fait des pas de rattrapage vers le « point de capture » (là où poser le pied pour s'arrêter), chaque pas
  absorbe une partie de l'élan ; si quelqu'un est tout près on se rattrape à son épaule. Trop d'élan, ou trop bourré :
  on n'y arrive pas et on tombe. Pendant ce temps tu contrôles moins ton perso.
- **En tombant**, les bras partent devant pour amortir et la tête se rentre ; **pour se relever**, on passe par
  quatre pattes (sur le ventre) ou assis (sur le dos), puis accroupi, puis debout.
- Rentrer dans quelqu'un en courant : lui tombe, toi tu rebondis et tu essaies de rester debout.
- Bruits de pas au moment exact où le pied touche le sol.

## Version 26 : le jeu en .exe, à partager (phase 6, deuxième partie)

- Double-clique sur **`construire_exe.bat`** : il installe PyInstaller (une fois) et fabrique
  **`dist\Nuit en ville\Nuit en ville.exe`**. Le dossier `dist\Nuit en ville` se partage tel quel (zippe-le) :
  tes potes n'ont ni Python ni rien à installer. Chez eux, les voix sont celles de Microsoft (internet) ; sur ton PC,
  le .exe trouve tout seul les voix hors ligne de `outils_voix`.
- Dans le .exe il n'y a pas de fenêtre noire : les messages et les erreurs vont dans `journal.txt`, à côté du jeu.
- Petites corrections vues en rejouant : le badge de l'écran titre affichait encore « V14 » ; le skatepark était
  presque blanc sous les projecteurs (on aurait dit une patinoire) : béton plus sombre et taché, projecteurs plus
  doux ; la lumière du Pakpak un peu moins cramée.

## Version 25 : des voix humaines, sans internet (phase 6, première partie)

- Nouveau dossier **`outils_voix`** : double-clique sur **`installer_voix.bat`** une seule fois. Tout s'installe dans
  ce dossier (PyTorch + le moteur de voix Qwen3-TTS, licence Apache 2.0, ~8 Go une fois fini), puis 60 voix sont
  **inventées** pour le jeu à partir de descriptions écrites (aucune voix de vraie personne n'est copiée) et les
  ~650 répliques connues sont dites à l'avance. Compte 1 h à 1 h 30 la première fois (si tu coupes, relance : il reprend où il en était).
- Chaque perso unique a sa voix (videur blasé à la voix grave, gérant chaleureux un peu éraillé, barman pince-sans-rire,
  DJ qui hurle, flic sec, Marl tonitruant, papi du banc, toi) ; chaque archétype a deux voix par sexe (la gothique
  monocorde, le teufeur à la voix cassée, l'influenceuse surexcitée, la mamie pétillante, le touriste américain...),
  et chaque perso parle un poil plus aigu ou plus grave que son voisin.
- Ensuite, rien à faire : le jeu lance le serveur de voix tout seul (fenêtre cachée) et l'arrête en quittant. Les
  répliques préparées sont dites tout de suite. Une phrase nouvelle met 5 à 20 s à être fabriquée : la première fois
  le perso reste souvent muet (la bulle suffit), et les fois suivantes il la dit. Le cache `voix_cache` grossit au fil
  des parties.
- Pas installé, ou serveur en panne : le jeu reprend les voix Microsoft (internet) comme avant.
- Détails : `voix_personas.py` (les descriptions des voix), `outils_voix/serveur_voix.py`, journal dans
  `outils_voix/serveur_voix.log`.

## Version 24 : du contenu (phase 5)

- 11 nouvelles conversations à embranchements, liées aux nouveautés : les gens qui se souviennent de toi (le bisou
  sans message, la revanche de la baston, le pote de la veille), le jeudi étudiant (les partiels, le beer pong), la
  story du samedi, le teufeur des nuits hard techno, l'after de 4 h, le kebab de l'aube, le dernier métro raté, la
  tête de lendemain si tu ressors avec une gueule de bois.
- La file d'attente parle de la soirée du jour (partiels le jeudi, mojitos à 12 € le samedi, BPM la nuit techno).

## Version 23 : écran épuré (phase 4)

- La carte d'ivresse se range quand tu es à jeun et que rien ne bouge : au début de la soirée l'écran est vide,
  à part l'horloge et la flèche d'objectif. Elle revient dès que tu bois, que ta vessie se remplit ou que la nausée
  monte (et toujours avec Tab). Les PV, l'argent, la madness et l'inventaire faisaient déjà pareil.
- En bas, seulement les touches utiles là, tout de suite (selon ce que tu tiens, où tu es) ; les fonctions cachées
  ne montrent que leur touche.
- Voiture de police : la bande bleue suit la nouvelle carrosserie.

## Version 22 : le look, deuxième partie (jambes, chaussures, silhouettes, cheveux, voitures)

- Bras et jambes suivent un profil (cuisse, genou, mollet, cheville fine, biceps, poignet) au lieu de cônes droits,
  avec des plis là où le tissu se tasse (coude, poignet, genou, bas du pantalon).
- Les baskets sont modelées d'un seul tenant (semelle, bout arrondi, contrefort, lacets et œillets posés dessus).
- Silhouettes homme et femme : épaules, taille et hanches différentes (en plus des morphologies mince, normal,
  costaud, rond, petit, grand).
- Cheveux : des mèches plus épaisses, qui se touchent, d'une couleur plus uniforme (avant : des lamelles fines
  façon papier déchiqueté).
- Marche : le bras qui part devant plie au coude, les mains restent un peu devant le corps.
- Voitures : carrosserie modelée (capot qui descend, habitacle aux vitres inclinées, passages de roue, jantes).

## Version 21 : le look, première partie (corps et mains)

- Les mains, façon animé : paume douce, doigts lisses d'un seul tenant, rapprochés et un peu repliés (avant : des
  « griffes de squelette » avec tendons et jointures). La main qui tient un objet suit le même style.
- Le torse n'est plus une boîte : il s'arrondit vers les côtés, les épaules tombent, le bassin rentre vers les
  cuisses, les manches sont un peu moins gonflées et se fondent dans l'épaule. Poches, cordons, boutons, zips et
  bretelles suivent la nouvelle forme.
- Les bretelles de sac à dos et la bandoulière suivent la surface du vêtement (avant : enfoncées dedans, on n'en
  voyait que des bouts) ; plus de sacoche et de sac à dos portés en même temps.
- Les modèles changent : le premier lancement reconstruit le cache des persos (plus long une fois).

## Version 20 : des nuits différentes, des choses à débloquer, des gens qui se souviennent

- Le programme du Velours : jeudi soirée étudiante (boissons à -40 %, videur détendu, que des étudiants), vendredi
  classique, samedi grosse soirée (boîte blindée, prix +30 %, videur intraitable). Après 3 soirées, un vendredi sur
  deux devient la nuit hard techno : deux morceaux originaux à 150 et 155 BPM (dossier `sons/musique_techno`), piste et
  lumières rouges avec flashs blancs, teufeurs partout. Tes MP3 du dossier `musique` passent toujours en priorité.
  Le flyer de la soirée est affiché dans l'appart ; le DJ l'annonce quand tu entres.
- La foule de la rue reste la même d'une nuit à l'autre (c'est ton quartier) ; celle de la boîte change.
- À débloquer (annoncé sur l'écran du lendemain) : la nuit hard techno, et des fringues dans l'appart : la veste
  trouvée sur un banc, le t-shirt « Hard Techno Only », le sweat « Le Velours ».
- Les gens se souviennent de toi : bisou, râteau, verre offert, danse, insulte, bagarre... Les gens de la rue sont
  toujours là, ceux de la boîte reviennent danser ; ils te reconnaissent et leur relation repart d'où elle en était.
  Momo le videur se souvient (sorti ou frappé : pas d'entrée avant 0 h 30 ; le café : il t'adore), Rachid du Pakpak
  aussi (il te surveille), et Marl (tu as bu à sa 6 L : potes pour la vie).

## Version 19 : la nuit a un début, une fin et un lendemain

- L'heure tourne : de 22 h 30 (dans ton appart) à 6 h. Petite horloge en haut à droite (et sur le téléphone).
  Durée réglable dans Paramètres > Contrôles : courte (35 min), normale (55 min), longue (85 min).
- Les moments de la nuit : la boîte se remplit jusqu'à 0 h 30, se vide à partir de 3 h 30 ; après 4 h 30 le videur ne
  fait plus entrer personne ; dernier morceau à 4 h 45 ; à 5 h les lumières se rallument, la musique s'arrête, la
  file se disperse, puis le videur fait sortir les derniers. Ensuite l'aube : le ciel pâlit, les étoiles s'éteignent.
- Les fins de soirée : « Aller te coucher » dans l'appart, t'endormir sur un banc à 6 h, le coma, tomber à 0 PV
  (réveil aux urgences). Une arrestation fait perdre 1 h 15 au poste.
- L'écran du lendemain : réveil, gueule de bois, la nuit en chiffres (heure de retour, verres standard, argent, gens
  croisés, K.O., distance, temps sur la piste), la pellicule (tes photos + des souvenirs pris tout seuls aux moments
  forts, gardés dans le dossier `souvenirs`), les messages reçus au réveil d'après ce que tu as fait, et « Soirée
  suivante » (le jeu se relance directement dans l'appart).
- La gueule de bois te suit à la soirée suivante (jusqu'à -32 PV max) ; un grand verre d'eau, un café ou une douche
  froide dans l'appart la soignent.

## Version 18 : chargement plus rapide

- Les persos déjà construits sont gardés sur le disque (dossier `cache_modeles`, ~45 Mo) : à partir du 2e
  lancement, le jeu charge environ 35 % plus vite. Le premier lancement après une mise à jour reconstruit le cache
  (en arrière-plan). Le dossier peut être supprimé sans risque ; il est ignoré par git.
- Les visages et les motifs de chemise hawaïenne ne changent plus d'un lancement à l'autre (ils dépendaient d'un
  tirage de Python différent à chaque démarrage).

## Version 17 : le code réorganisé (rien ne change en jeu)

- Le fichier principal `nuit_en_ville.py` passe de 2 686 à 635 lignes : il ne fait plus que créer le monde et
  assembler les modules. Le reste est rangé par sujet : `personnages.py` (la classe Perso), `boucle.py` (ce qui se
  passe à chaque image, les touches), `actions.py` (interactions du joueur), `camera_jeu.py`, `voitures.py`,
  `collisions.py`, `bulles.py`, `partie.py` (jouer, quitter, tâches, objectif).
- `demarrage.py` : l'ordre de mise en route des modules est écrit à un seul endroit et vérifié au lancement.
- Test automatique complet en moins de 4 minutes au lieu de 35 à 40 (`--vite` : seules les images capturées sont
  dessinées, horloge fixe).

## Nouveautés de la version 16 (phase 1 de la refonte : les fondations)

- **Sauvegarde** (`sauvegarde.json`) : l'XP, les niveaux et les compétences de tous les arbres, le record de madness,
  les titres obtenus et des statistiques restent d'une soirée à l'autre. Écrite toutes les 20 s, en fin de soirée et
  en quittant (même avec la croix). Paramètres → Contrôles → « Effacer ma progression » (deux clics) pour repartir de
  zéro ; l'ancienne sauvegarde est gardée à côté.
- **Paramètres revus un par un** : tous vérifiés automatiquement (chaque curseur, interrupteur et choix, appliqué en
  jeu et gardé dans `reglages.json`). Nouvel onglet **Qualité** : limite d'images, distance des persos détaillés,
  anticrénelage, style BD. La synchro écran agit tout de suite (plafond à la fréquence de l'écran), complète au
  prochain lancement. Page des touches sur deux colonnes (avant, elle débordait). L'aide (Tab) liste toutes les touches.
- **Plus d'astuces pour débuter** : le joueur découvre seul ; seules les touches sont rappelées.
- **Performances** : collisions par grille (30 fois plus rapides), interface et effets d'écran mis à jour seulement
  quand ils changent, ombres des objets dessinées d'un seul coup : calcul par image d'environ 8,8 à 7 ms dans le test.

## Nouveautés de la version 15

- **Mini-jeux à part** : pendant la trace, la clé, le taz ou le roulage, tu es dans une bulle (décor flou autour,
  plus de PNJ qui t'interrompent), mais le son de la soirée continue.
- **Coke** : la trace est plus simple (guide vert, zones plus larges) ; avec la clé, il faut remplir **toute la
  fente** de poudre (une dose de clé = 1/20 du pochon). Avec une paille (5 centimes au Pakpak, gratuite au bar de la
  boîte), on peut sniffer. On peut demander une clé à un PNJ.
- **Taz** (mini-jeu en 1re personne, dans ta main) : maintenir le clic pour casser le cachet en 2, 3 ou 4 (à peu
  près, et on ne recolle pas), clic court pour choisir les morceaux, Espace pour avaler **avec une boisson**
  (sinon impossible). Montée après environ 1 h de jeu (≈ 1 min 10 réelle), plateau, descente. Au-delà de 3 taz
  d'un coup : risque de syndrome sérotoninergique (souvent mortel). Pendant la montée avec trop de taz, tu n'arrives
  plus à parler ; au plateau tu parles vite, tu danses mieux que tout le monde, tu cours plus vite, tu veux faire
  des câlins à tout le monde ; pupilles dilatées (le blanc des yeux reste blanc), mâchoire serrée ou chewing-gum
  mâché comme un bœuf (plus ou moins selon la dose), effet stroboscopique quand tu tournes la tête.
- **Le corps** (`corps.py`) : température, eau, sel, cœur. Danser comme un fou sous taz sans boire mène à
  l'hyperthermie ; boire des litres d'eau à l'hyponatrémie (dur à atteindre dans les deux cas). Les mélanges
  comptent (alcool + coke, alcool + taz, cannabis, poppers, nicotine...) selon les doses.
- **Toilettes de la boîte** refaites : hommes et femmes séparées, cabines avec portes qui s'ouvrent et se ferment à
  clé, chasse d'eau, lavabos, pipi, caca. Trop de coke donne la diarrhée. Dans les toilettes des femmes, on te
  crie dessus ; au 4e passage, dehors.
- **Pakpak** : vitrine de **snus** (6 forces, très forts : on peut vomir) et de **puffs** (11 goûts et couleurs).
- **Paquet de clopes** : animation pour sortir une clope, papier alu à déchirer au premier paquet, une clope
  retournée (la clope du bonheur) fumée en dernier, avec un vœu absurde si tu es bourré ou défoncé.
- **Marl**, au carré VIP avec sa bouteille de 6 L : sa version des faits, et il te fait boire si tu es assez
  ivre (niveaux d'ivresse 13 à 15, puis le coma).
- **Inventaire (R)** : barre de 10, caleçon 7 places (jamais trouvé à la fouille), poches 20 places (confisquées).
- **Arbres de compétences** pour toutes les substances (coke, taz, LSD, poppers, nicotine...), on gagne l'XP plus vite.
- **Visages** inspirés des animés : grands yeux avec reflets, petit nez, visage en V et cils marqués pour les femmes,
  mâchoire et sourcils plus marqués pour les hommes ; paupières qui pivotent pour cligner. **Cheveux** mèche par
  mèche (court, mèches, raie au milieu, gominé, longs, carré, queue de cheval, chignon, boucles, afro, crête).
- **Vêtements** : les hauts tombent droit sur le pantalon (plus de ceinture qui dépasse) ; objets tenus bien dans
  la main (poing fermé autour).
- **Performances** : le shader ne calcule plus que les 16 lumières utiles autour de la caméra (au lieu de 32 pour
  chaque pixel), squelettes et cerveaux des PNJ lointains mis à jour moins souvent, feux et ombres redessinés
  seulement quand ils changent.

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
| Crier (sur un véhicule : klaxon ou sonnette) | Y |
| Inventaire (barre, caleçon, poches) | R |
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
Version 20 : `programme.py` (le type de nuit, les déblocages), `memoire.py` (les gens qui se souviennent de toi),
`sons/musique_techno` (les morceaux de la nuit hard techno).
Version 19 : `nuit.py` (l'heure, les moments de la nuit, les fins de soirée, le carnet), `lendemain.py` (l'écran
du lendemain et ses messages).
Version 18 : `cache_modeles.py` (persos gardés sur le disque).
Version 17 : `personnages.py`, `boucle.py`, `actions.py`, `camera_jeu.py`, `voitures.py`, `collisions.py`, `bulles.py`,
`partie.py`, `demarrage.py` (sortis du fichier principal).
Version 16 : `sauvegarde.py` (progression d'une soirée à l'autre).
Version 15 : `minijeu_bulle.py` (mini-jeux à part), `corps.py` (température, eau, mélanges), `taz.py` et
`taz_jeu.py` (taz), `inventaire.py` (touche R), `nicotine.py` (snus, puffs), `toilettes.py`, `cheveux.py` (mèches).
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
