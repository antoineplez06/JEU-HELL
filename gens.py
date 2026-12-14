# -*- coding: utf-8 -*-
"""
GENS - les habitants de la nuit : archetypes satiriques, traits de caractere, morphologies,
groupes qui trainent devant la boite, megots et briquets.

Le style d'une personne (sa tenue) donne son archetype ; l'archetype decide ce qu'elle boit,
comment elle parle, son statut aupres du videur et ce qui l'interesse. Par-dessus, chaque
individu tire 1 ou 2 traits de caractere (Snob, Mytho, Genereux, Susceptible...) bien visibles :
un petit cartouche au-dessus de la tete les affiche quand on s'approche.
La couleur de peau est tiree a part et n'a aucun lien avec l'archetype.
"""
import math
import random
import numpy as np
from ursina import Entity, Text, Vec3, color, destroy, scene, camera

G = None
rng = random.Random(23)

# ---------------------------------------------------------------------------
#  MORPHOLOGIES
# ---------------------------------------------------------------------------
MORPHOS = {
    'mince': dict(large=.84, membres=.82, taille=1.0),
    'normal': dict(large=1.0, membres=1.0, taille=1.0),
    'costaud': dict(large=1.22, membres=1.28, taille=1.06),
    'rond': dict(large=1.18, membres=1.06, taille=.97, ventre=True),
    'petit': dict(large=.95, membres=.95, taille=.86),
    'grand': dict(large=.95, membres=.95, taille=1.14),
}

# ---------------------------------------------------------------------------
#  TRAITS DE CARACTERE (bien identifiables)
# ---------------------------------------------------------------------------
TRAITS = {
    'Snob': dict(vig=.1, agr=.05, col='#c9b6ff', ton='snob'),
    'Mytho': dict(mytho=True, col='#ffb36b'),
    'Généreux': dict(gen=.45, col='#7dffb0'),
    'Radin': dict(gen=-.4, radin=True, col='#d9d27a'),
    'Susceptible': dict(agr=.35, col='#ff7a7a'),
    'Bavard': dict(bavard=.35, vig=-.15, col='#7fd0ff'),
    'Parano': dict(vig=.35, col='#b0b0c8'),
    'Fêtard': dict(fete=True, gen=.15, col='#ff8fe0'),
    'Timide': dict(timide=True, agr=-.2, col='#d8c8b0'),
    'Bourré': dict(bourre=True, vig=-.25, col='#9cff6a'),
    'Romantique': dict(romant=True, col='#ff9ab8'),
    'Complotiste': dict(compl=True, col='#c8ff5f'),
    'Naïf': dict(naif=True, vig=-.2, col='#ffe08a'),
    'Râleur': dict(agr=.15, raleur=True, col='#ff9a6b'),
}

# ---------------------------------------------------------------------------
#  ARCHETYPES (satiriques)
# ---------------------------------------------------------------------------
ARCH = {
    'hipster': dict(
        nom='Hipster', statut=2,
        prenoms=['Jean-Eude', 'Baptiste', 'Gaspard', 'Côme', 'Margaux', 'Apolline', 'Félix', 'Romane'],
        morpho=['mince', 'mince', 'normal', 'grand'],
        boissons=['ipa', 'rose', 'trolls', 'cidre'], fume=.55, briquet=.85, vig=.35, agr=.1,
        traits=['Snob', 'Bavard', 'Râleur', 'Généreux', 'Romantique'],
        sujets=['les vinyles', 'la bière artisanale', 'le quartier "avant"'],
        ambiance=["J'écoutais ce DJ avant qu'il soit connu.", "Cette IPA a des notes de pin et de mélancolie.",
                  "Je fais mon pain au levain. Et mon levain s'appelle Gérard.", "Le mainstream, très peu pour moi.",
                  "J'ai un vélo à pignon fixe. Il n'a pas de freins. Comme moi."],
        salut=["Salut... t'as un style intéressant, genre involontaire.", "Yo. On se connaît pas ? T'as une tête de vinyle."],
        sujet_ok="Ah, enfin quelqu'un de cultivé ! Alors tu vois, le pressage original de 1974...",
        feu_oui="Tiens, mon Zippo vintage. Il a appartenu à un poète. Enfin, à un mec sur Vinted.",
        feu_non="Désolé, je roule mes clopes au tabac bio, j'ai pas de briquet sur moi.",
        insulte="Wow. C'est tellement... premier degré.",
        frappe="AÏE ! Mes lunettes sans verres !",
        look=dict(tenue=['carreaux', 'cardigan', 'tshirt'], coiffure=['meches', 'chignon', 'bonnet', 'court'],
                  acc_oblig=['barbe|lunettes'], acc=['tote', 'lunettes', 'chapeau', 'echarpe'],
                  haut=['#c47b5a', '#4f7a4f', '#d9b36a', '#8a5a3a', '#5a6a8a'], bas=['#4a3a30', '#2f3550', '#6b5a48'])),
    'cadre': dict(
        nom='Jeune cadre', statut=3,
        prenoms=['Kévin-Alexandre', 'Charles-Henri', 'Thibault', 'Edouard', 'Constance', 'Bérénice', 'Arnaud'],
        morpho=['normal', 'grand', 'mince'],
        boissons=['champagne', 'greygoose', 'gin_tonic', 'bordeaux'], fume=.25, briquet=.6, vig=.55, agr=.2,
        traits=['Snob', 'Mytho', 'Radin', 'Parano', 'Bavard'],
        sujets=['les cryptos', 'ma start-up', 'mon Uber Black'],
        ambiance=["Je pivote ma start-up vers la blockchain du kebab.", "Moi je dors 3 heures. C'est du mindset.",
                  "J'ai réservé une table VIP. Évidemment.", "On est en train de lever 2 millions. Enfin, 2 000.",
                  "Je fais du networking, là. Toi, t'es dans quelle boîte ?"],
        salut=["Bonsoir. Tu es dans la finance ? Non ? Ah. D'accord.", "Salut ! On se tutoie, on est dans le même écosystème."],
        sujet_ok="Alors écoute bien : le Bitcoin, c'est pas une monnaie, c'est une PHILOSOPHIE. Je t'explique...",
        feu_oui="Tiens, mon Dupont en or. Fais attention, il vaut plus que toi.",
        feu_non="Du feu ? Je fume que des cigares, et c'est mon chauffeur qui a le briquet.",
        insulte="Tu sais à qui tu parles ? J'ai un MBA !",
        frappe="Mon costume ! J'appelle mon avocat !",
        look=dict(tenue=['costume', 'costume', 'polo'], coiffure=['gomina', 'court', 'chignon'],
                  acc=['lunettes', 'noeud'], haut=['#1f2a4a', '#2a2a36', '#3a3a4a', '#d9d6ea'],
                  bas=['#1f2a4a', '#2a2a36'])),
    'etudiant': dict(
        nom='Étudiant fauché', statut=0,
        prenoms=['Lucas', 'Inès', 'Théo', 'Manon', 'Yanis', 'Léa', 'Hugo', 'Sarah'],
        morpho=['mince', 'normal', 'normal', 'petit', 'rond'],
        boissons=['blonde', 'vody_lemon', 'carton', 'costaude'], fume=.5, briquet=.35, vig=.2, agr=.1,
        traits=['Fêtard', 'Bourré', 'Naïf', 'Généreux', 'Timide', 'Bavard'],
        sujets=['les partiels', 'la CAF', 'le resto U'],
        ambiance=["J'ai 3 € et un rêve.", "Demain j'ai partiel à 8h. Ça va bien se passer.",
                  "On a fait une cagnotte pour une Vody. Une seule.", "Mon loyer c'est 900 € pour 9 m². Ça va.",
                  "J'ai mangé des pâtes au ketchup pendant un mois pour ce soir."],
        salut=["Wesh ! T'aurais pas une clope ? Non ? Une pièce ? Non plus ?", "Salut ! Tu fais quoi comme études ?"],
        sujet_ok="Mec, les partiels, j'en parle même pas... Bon, si, j'en parle. Alors en stats...",
        feu_oui="Ouais tiens, c'est le briquet de mon coloc. Enfin, je crois.",
        feu_non="J'ai pas de briquet, frère. J'ai même pas de clope. J'ai même pas d'argent.",
        insulte="Ok... déjà que ma vie est dure.",
        frappe="AÏE ! J'ai même pas de mutuelle !",
        look=dict(tenue=['sweat', 'jogging', 'tshirt', 'sweat'], coiffure=['court', 'casquette', 'queue', 'meches', 'afro'],
                  acc=['sac_dos', 'lunettes'], haut=['#6fa8dc', '#e8735a', '#5fb7a0', '#8e5a9b', '#3a3a4a'])),
    'teufeur': dict(
        nom='Teufeur', statut=0,
        prenoms=['Kiki', 'Jordan', 'Mélo', 'Rémi', 'Lola', 'Steph', 'Kader'],
        morpho=['mince', 'normal', 'costaud'],
        boissons=['costaude', 'maximatrix', 'navigator', 'vody_18'], fume=.85, briquet=.95, vig=.15, agr=.15,
        traits=['Fêtard', 'Bourré', 'Généreux', 'Bavard', 'Complotiste'],
        sujets=['la free party', 'le son', 'les basses'],
        ambiance=["Ça tabasse ce soir ou quoi ?", "La teuf de samedi, j'en suis toujours pas revenu.",
                  "Le DJ ce soir c'est DJ Krokmou. Une légende.", "Moi le son, je le ressens dans mes dents.",
                  "BOUM. BOUM. BOUM. Tu l'entends ?"],
        salut=["Hé l'ami ! T'as l'air bien toi ! On est tous frères ce soir !", "Ça va ou quoi ? Viens on danse !"],
        sujet_ok="LES BASSES, FRÈRE ! Le caisson qui fait trembler le champ, la rosée du matin... t'as compris.",
        feu_oui="Tiens frère, garde-le même, j'en ai douze.",
        feu_non="J'ai paumé mon briquet dans un champ en 2019.",
        insulte="Pas cool, frère. Vraiment pas cool.",
        frappe="AÏEEE ! Pourquoi la violence, frère ?!",
        look=dict(tenue=['jogging', 'hawai', 'tshirt', 'sweat'], coiffure=['crete', 'queue', 'casquette_inv', 'afro', 'meches'],
                  acc=['bandana', 'sac_dos', 'chaine'], haut=['#2a2a36', '#8fd14f', '#ff8a2a', '#6a3a8a'])),
    'mamie': dict(
        nom='Mamie noctambule', statut=1,
        prenoms=['Huguette', 'Ginette', 'Odette', 'Simone', 'Paulette', 'Raymonde'],
        morpho=['petit', 'petit', 'rond'],
        boissons=['porto', 'vermouth', 'suze', 'mousseux'], fume=.3, briquet=.9, vig=.7, agr=.45,
        traits=['Râleur', 'Bavard', 'Généreux', 'Parano', 'Romantique'],
        sujets=['mon défunt Roger', 'le prix du pain', 'les jeunes de maintenant'],
        ambiance=["En 68, on faisait des barricades. Vous, vous faites des stories.", "Mon Roger, lui, il savait danser.",
                  "Le pain à 1 € 40 ! On aura tout vu.", "Je sors tous les soirs depuis 1962, jeune homme.",
                  "Le porto, ça conserve. Regarde-moi."],
        salut=["Bonsoir jeune homme. Tu as mangé ? Tu es tout maigre.", "Oh, un jeune ! Viens là que je te raconte."],
        sujet_ok="Ah, mon Roger ! Quel homme ! En 1971 on était allés à Palavas, et là...",
        feu_oui="Tiens, j'ai des allumettes. Le briquet, c'est pour les frimeurs.",
        feu_non="Fumer tue, mon petit. Moi j'ai arrêté en 1998. Ou 2003.",
        insulte="Malpoli ! Si j'avais encore mon parapluie...",
        frappe="VOYOU ! Tiens, prends ça ! *coup de sac*",
        look=dict(tenue=['cardigan', 'manteau', 'robe'], coiffure=['chignon', 'chignon', 'court'],
                  acc=['lunettes', 'sac', 'echarpe'], cheveux=['#e8e4dc', '#d8d4cc', '#c8c8d0', '#b8a0c8'],
                  haut=['#c94f5f', '#8e5a9b', '#4f7a4f', '#d9b36a'])),
    'sportif': dict(
        nom='Sportif de salle', statut=1,
        prenoms=['Dylan', 'Bryan', 'Kevin', 'Jessica', 'Steven', 'Mehdi', 'Anthony'],
        morpho=['costaud', 'costaud', 'grand'],
        boissons=['energie', 'monster', 'eau', 'vodka'], fume=.05, briquet=.1, vig=.4, agr=.6,
        traits=['Susceptible', 'Naïf', 'Généreux', 'Fêtard', 'Râleur'],
        sujets=['la salle', 'les protéines', 'le jour des jambes'],
        ambiance=["Demain c'est jour de jambes. Je bois léger.", "Un Rad Bull-vodka, c'est presque un shaker protéiné.",
                  "J'ai pas de cou. C'est voulu.", "Touche mon biceps. Non, vas-y, touche.",
                  "Le cardio ? Connais pas."],
        salut=["Yo champion ! Tu soulèves combien ?", "Wesh, t'es tout mou toi. Faut venir à la salle."],
        sujet_ok="LES PROTÉINES, FRÈRE ! 2 grammes par kilo, minimum. Moi j'en mets dans mes céréales.",
        feu_oui="Tiens, mais fume pas trop, ça fait perdre la masse.",
        feu_non="Moi je fume pas, mon corps c'est un temple. Un temple avec des haltères.",
        insulte="Répète ça, pour voir ?",
        frappe="T'AS FAIT QUOI LÀ ?!",
        look=dict(tenue=['tshirt', 'tshirt', 'jogging'], coiffure=['court', 'casquette', 'chauve', 'gomina'],
                  acc=['chaine'], manches='courtes', haut=['#ffffff', '#2a2a36', '#d9433b', '#3f7dd6'])),
    'influenceur': dict(
        nom='Influenceur·se', statut=3,
        prenoms=['Lou-Ann', 'Shana', 'Enzo-Lucas', 'Ines_Off', 'Kenza', 'Maxence', 'Chloé'],
        morpho=['mince', 'normal', 'grand'],
        boissons=['spritz', 'fruits_vin', 'rose', 'champagne'], fume=.2, briquet=.4, vig=.1, agr=.15,
        traits=['Snob', 'Mytho', 'Fêtard', 'Bavard', 'Naïf'],
        sujets=['mes abonnés', 'le placement de produit', 'la lumière pour les stories'],
        ambiance=["Attends je filme. Refais ta chute ?", "J'ai 14 000 abonnés. Enfin 13 980, il y a eu un drama.",
                  "Ce spritz est sponsorisé. Mais je l'aime vraiment, hein.", "La lumière est trop belle ici, bouge pas.",
                  "Lien en bio pour mes lunettes de soleil de nuit."],
        salut=["Coucou ! Tu veux être dans ma story ? Souris !", "Oh, t'as un truc. Une vibe. Une vibe un peu nulle, mais une vibe."],
        sujet_ok="Alors l'algorithme, faut le nourrir, tu vois ? Story le matin, réel à midi...",
        feu_oui="Tiens, mais filme pas mes mains, j'ai pas fait mes ongles.",
        feu_non="Je fume pas, c'est pas bon pour mon image. Sauf en soirée. Mais pas en photo.",
        insulte="Ok, ça va en story, ça. Avec ton visage.",
        frappe="AAAH ! Je filmais ! Tout le monde va voir ça !",
        look=dict(tenue=['robe_soiree', 'robe_soiree', 'costume', 'cuir'], coiffure=['queue', 'chignon', 'meches', 'gomina'],
                  acc_oblig=['lunettes_soleil'], acc=['sac', 'rouge'],
                  haut=['#e48aa8', '#ffd166', '#ffffff', '#c9b6ff', '#1d1d26'])),
    'gothique': dict(
        nom='Gothique', statut=1,
        prenoms=['Morgane', 'Damien', 'Lilith', 'Vlad', 'Corbeau', 'Elvire'],
        morpho=['mince', 'grand', 'normal'],
        boissons=['absinthe', 'cerf', 'pelforth', 'lambrusco'], fume=.7, briquet=.9, vig=.4, agr=.15,
        traits=['Timide', 'Romantique', 'Râleur', 'Bavard', 'Complotiste'],
        sujets=['la mort', 'les chauves-souris', 'le noir (c\'est une couleur)'],
        ambiance=["La nuit est mon seul véritable amour. Et le Jäger.", "Le soleil ? Une rumeur.",
                  "J'ai mis mes plus belles chaussures de deuil.", "Ma playlist s'appelle « Pluie, cercueil et pâtes »."],
        salut=["... Bonsoir, mortel.", "Tu as l'aura d'un lundi pluvieux. J'aime bien."],
        sujet_ok="Les chauves-souris sont incomprises, comme moi. Savais-tu qu'elles...",
        feu_oui="Tiens. Une flamme dans les ténèbres. Ça fait 2 € de location. Je rigole. Je rigole jamais.",
        feu_non="J'ai offert mon briquet à la lune.",
        insulte="Tes mots sont aussi vides que mon âme. C'est-à-dire beaucoup.",
        frappe="La douleur... je la connaissais déjà. Mais quand même, AÏE.",
        look=dict(tenue=['cuir', 'manteau', 'robe_soiree', 'tshirt'], coiffure=['crete', 'queue', 'meches', 'chignon'],
                  acc=['chaine', 'rouge'], haut=['#1d1d26', '#1d1d26', '#3a1a2a', '#2a2a36'], bas=['#1d1d26', '#2a2a36'],
                  cheveux=['#1b1b1b', '#3b2a4a', '#1b1b1b', '#a8183a'], chaussures=['#141418'])),
    'touriste': dict(
        nom='Touriste perdu', statut=1,
        prenoms=['John', 'Hiroshi', 'Klaus', 'Gemma', 'Brad', 'Ingrid', 'Paolo'],
        morpho=['rond', 'normal', 'grand'],
        boissons=['heinikan', 'stella', 'corona', 'eau'], fume=.2, briquet=.6, vig=.1, agr=.05,
        traits=['Naïf', 'Généreux', 'Bavard', 'Fêtard'],
        sujets=['la Tour Eiffel', 'les croissants', 'la série Emily in Paris'],
        ambiance=["Excuse me, ze Tour Eiffel, it is where ?", "In my country, ze bars close at 9 PM.",
                  "Ze French are so... how you say... grumpy !", "I take photo of ze poubelle. Very authentic."],
        salut=["Bonjour ! Baguette ! Hmm... Croissant !", "Hello ! You are local ? Very good ! Photo ?"],
        sujet_ok="Oh yes ! Emily in Paris ! I came here because of zis show ! Where is ze boulangerie of Emily ?",
        feu_oui="Yes yes, take ! Take ! French people, always ze cigarette !",
        feu_non="Sorry, no fire. Only map. Wrong map.",
        insulte="Oh... zis is ze famous French rudeness ! Very authentic !",
        frappe="OUCH ! Zis is NOT in ze guide !",
        look=dict(tenue=['hawai', 'hawai', 'tshirt', 'polo'], coiffure=['court', 'chauve', 'casquette'],
                  acc_oblig=['appareil'], acc=['chapeau', 'sac_dos', 'lunettes_soleil'], bas=['#d9c69a', '#6b7590'])),
    'punk': dict(
        nom='Punk', statut=0,
        prenoms=['Sid', 'Nadège', 'Rato', 'Mimi', 'Fred', 'Clebs'],
        morpho=['mince', 'normal'],
        boissons=['faxo', 'tenants', 'maximatrix', 'costaude'], fume=.9, briquet=.95, vig=.3, agr=.45,
        traits=['Râleur', 'Généreux', 'Susceptible', 'Bourré', 'Complotiste'],
        sujets=['le système', 'les keufs', 'la musique de maintenant'],
        ambiance=["Anarchie ! ... T'aurais pas 2 balles ?", "Le système nous ment. Et le Pakpak aussi, sur les prix.",
                  "Mon chien s'appelle Prolétaire.", "No future ! Bon, rendez-vous demain à 14h quand même."],
        salut=["Ouais ? Tu veux quoi, toi ?", "Salut camarade. T'as une tête de rebelle. Un peu."],
        sujet_ok="LE SYSTÈME, mec ! Ils veulent qu'on bosse, qu'on consomme, qu'on paye la Vody 2 € 50...",
        feu_oui="Tiens. Le feu, c'est la révolution. Rends-le quand même.",
        feu_non="Je l'ai donné à un camarade. Partage des moyens de production.",
        insulte="Toi t'es un vendu du système !",
        frappe="AH OUAIS ?! TU VEUX LA GUERRE ?!",
        look=dict(tenue=['cuir', 'cuir', 'tshirt'], coiffure=['crete', 'crete', 'meches'],
                  acc=['chaine', 'bandana'], haut=['#1d1d26', '#2a2a36', '#d9433b'],
                  cheveux=['#ff4fd8', '#4fe6ff', '#8fd14f', '#d9433b', '#ffe04f'], bas=['#2a2a36', '#3a3a4a'])),
    'bobo': dict(
        nom='Bobo écolo', statut=2,
        prenoms=['Capucine', 'Hector', 'Clémence', 'Augustin', 'Ambre', 'Victor'],
        morpho=['mince', 'normal', 'grand'],
        boissons=['rose', 'muscadet', 'blanche', 'eau'], fume=.15, briquet=.3, vig=.45, agr=.1,
        traits=['Snob', 'Généreux', 'Râleur', 'Bavard', 'Naïf'],
        sujets=['le compost', 'mon vélo cargo', 'le marché bio'],
        ambiance=["C'est sans gluten, ta Vody ?", "Mon vélo cargo, c'est ma voiture. Mais en mieux.",
                  "Je bois que du vin nature. Ça a un goût de cidre raté, mais c'est NATURE.",
                  "On a un compost collectif dans l'immeuble. On l'a appelé Pierre."],
        salut=["Hello ! Tu es à vélo ? Non ? Ah... d'accord.", "Coucou ! T'as une énergie... solaire. J'adore."],
        sujet_ok="Le compost, c'est la vie ! Enfin, c'est la mort, puis la vie. Le cycle, tu vois ?",
        feu_oui="Oui tiens, mais c'est un briquet rechargeable, hein. Zéro déchet.",
        feu_non="Je fume pas, je fais du yoga. Bon, je fume en yoga parfois.",
        insulte="Wow. Je vais méditer là-dessus. Négativement.",
        frappe="AÏE ! C'est pas très bienveillant, ça !",
        look=dict(tenue=['cardigan', 'carreaux', 'manteau'], coiffure=['chignon', 'meches', 'court', 'queue'],
                  acc_oblig=['casque_velo|tote'], acc=['tote', 'lunettes', 'echarpe'],
                  haut=['#7f9c84', '#d9c69a', '#c47b5a', '#5d8f9e'])),
    'skateur': dict(
        nom='Skateur', statut=0,
        prenoms=['Tony', 'Nolan', 'Zoé', 'Bilal', 'Max', 'Jade', 'Kylian'],
        morpho=['mince', 'mince', 'normal', 'petit'],
        boissons=['heinikan50', 'vody_lemon', 'costaude', 'monster'], fume=.6, briquet=.8, vig=.25, agr=.15,
        traits=['Fêtard', 'Bavard', 'Généreux', 'Mytho', 'Bourré', 'Naïf'],
        sujets=['les tricks', 'les vieilles Vans', 'le spot sous le pont'],
        ambiance=["J'ai plaqué mon kickflip. Dans ma tête, mais je l'ai plaqué.", "Le half-pipe, c'est ma maison.",
                  "On boit un coup ici avant la boîte, c'est moins cher qu'à l'intérieur.",
                  "Mes Vans ont 6 ans. Elles ont plus de vécu que moi.", "Tu skates ? Non ? Prends ma planche, vas-y."],
        salut=["Yo ! Bienvenue au spot.", "Wesh, t'as vu mon 360 tout à l'heure ? Non ? Dommage, c'était le seul."],
        sujet_ok="Alors le kickflip, c'est tout dans la cheville, tu vois ? Tu flick, et là... BAM.",
        feu_oui="Tiens, mon briquet. Il a survécu à 400 chutes.",
        feu_non="J'ai perdu mon briquet dans le bowl.",
        insulte="Ok boomer.",
        frappe="AÏE ! Même le béton tape moins fort !",
        look=dict(tenue=['tshirt', 'sweat', 'carreaux'], coiffure=['casquette_inv', 'bonnet', 'meches', 'queue'],
                  acc=['bandana', 'sac_dos', 'chaine'], haut=['#2a2a36', '#d9433b', '#ffd166', '#5fb7a0', '#8e5a9b'],
                  bas=['#6b7590', '#2a2a36', '#4a3a30'])),
    'vieux_beau': dict(
        nom='Vieux beau', statut=2,
        prenoms=['Jean-Claude', 'Patrick', 'Gérard', 'Daniel', 'Gilbert'],
        morpho=['rond', 'normal', 'grand'],
        boissons=['whisky', 'champagne', 'bourbon', 'pastis'], fume=.6, briquet=.9, vig=.3, agr=.25,
        traits=['Mytho', 'Romantique', 'Snob', 'Généreux', 'Bavard'],
        sujets=['Saint-Tropez', 'ma Porsche (en leasing)', 'les années 80'],
        ambiance=["À ton âge, moi je fermais les boîtes de Saint-Trop'.", "J'ai connu Johnny. Enfin, j'ai vu Johnny.",
                  "Ma Porsche est garée juste là. Enfin, elle est au garage.", "Le bronzage, c'est un état d'esprit."],
        salut=["Salut jeunot ! Tu veux des conseils de séduction ?", "Bonsoir ! Tu sais qui je suis ? Non ? Normal."],
        sujet_ok="Saint-Tropez, 1986 ! Les Caves du Roy ! J'avais une chemise en soie et une Ferrari de location...",
        feu_oui="Tiens, un briquet plaqué or. Le plaqué, c'est l'or du pauvre, mais chut.",
        feu_non="J'ai arrêté. Le docteur a dit que c'était ça ou le pastis.",
        insulte="Petit insolent ! De mon temps, on respectait les anciens bronzés !",
        frappe="MA CHEMISE EN SOIE !",
        look=dict(tenue=['costume', 'hawai', 'polo'], coiffure=['gomina', 'gomina', 'chauve'],
                  acc_oblig=['chaine'], acc=['lunettes_soleil', 'moustache'], cheveux=['#e8e4dc', '#c8c0b0', '#2a2230'],
                  haut=['#ffffff', '#f2a65a', '#e8735a', '#efe3c8'])),
}

PEAUX = ['#f3cfae', '#e8b993', '#c98e62', '#9a6440', '#6b4329', '#d9a37a']
CHAUSS = ['#f2f0f5', '#2a2a36', '#8a5a3a', '#d9433b', '#3f6fae', '#141418']


def _choix(r, v):
    return r.choice(v) if isinstance(v, (list, tuple)) else v


# V28 : chaque tribu a ses coupes de pantalon, ses chaussures, et parfois une des nouvelles pièces (doudoune, bomber,
# veste en jean, maillot de foot). Tiré avec un dé à part (graine = le perso) : le reste du perso ne bouge pas.
#            coupes                              chaussures                                   (proba, nouvelles pièces)
STYLE = {
    'etudiant': (['droit', 'troue', 'jogging', 'large'], ['basket', 'basket', 'basket', 'claquette'],
                 (.3, ['doudoune', 'bomber', 'maillot', 'veste_jean'])),
    'hipster': (['slim', 'troue', 'droit', 'slim'], ['bottine', 'basket', 'mocassin'], (.3, ['veste_jean', 'bomber'])),
    'cadre': (['pince', 'pince', 'slim'], ['ville', 'ville', 'mocassin'], (.12, ['doudoune'])),
    'teufeur': (['cargo', 'large', 'jogging', 'cargo'], ['basket', 'rangers', 'claquette'],
                (.3, ['bomber', 'doudoune', 'maillot'])),
    'mamie': (['droit', 'large'], ['mocassin', 'basket', 'bottine'], (.15, ['doudoune'])),
    'sportif': (['jogging', 'short', 'jogging'], ['basket'], (.35, ['maillot', 'maillot', 'doudoune'])),
    'influenceur': (['slim', 'troue', 'pince'], ['basket', 'bottine', 'ville'], (.25, ['bomber', 'doudoune'])),
    'gothique': (['slim', 'droit'], ['rangers', 'bottine', 'rangers'], (.15, ['bomber'])),
    'touriste': (['short', 'cargo', 'short'], ['claquette', 'basket', 'claquette'], (.2, ['maillot', 'doudoune'])),
    'punk': (['troue', 'slim', 'troue'], ['rangers', 'rangers', 'basket'], (.2, ['veste_jean', 'bomber'])),
    'bobo': (['droit', 'slim', 'large'], ['bottine', 'basket', 'mocassin'], (.25, ['veste_jean', 'doudoune'])),
    'skateur': (['large', 'cargo', 'troue'], ['basket'], (.3, ['bomber', 'veste_jean', 'doudoune'])),
    'vieux_beau': (['pince', 'droit'], ['mocassin', 'ville', 'bottine'], (.12, ['veste_jean'])),
}
_COUL_POMPES = {'rangers': ['#141418', '#2a2022', '#4a3426'], 'ville': ['#141418', '#3a2418', '#2a1a14'],
                'mocassin': ['#6a4028', '#4a2a20', '#7a2e2e', '#2a2a36'], 'bottine': ['#8a6040', '#2a2224', '#5a3a28'],
                'claquette': ['#1d1d26', '#2a3a6a', '#3a3a46']}
_COUL_NEUF = {'doudoune': ['#1d1d26', '#2a3a6a', '#d9433b', '#efe3c8', '#3f5a4a', '#e0b045'],
              'bomber': ['#3f4a34', '#1d1d26', '#2a3a6a', '#7a2e3e'],
              'veste_jean': ['#3f5f8a', '#5a7aa6', '#2f4366'],
              'maillot': ['#d9433b', '#2a5fb0', '#f2f0f5', '#1d8a5a', '#f2c230']}


def habiller(L, arch, prenom, force=None):
    """V28 : coupe, chaussures, nouvelle pièce éventuelle, numéro de maillot (sans toucher au dé principal)."""
    import zlib
    force = force or {}
    rr = random.Random(zlib.crc32(('%s|%s|%s|%s' % (arch, prenom, L.get('haut'), L.get('peau'))).encode()))
    coupes, pompes, (p_neuf, neufs) = STYLE.get(arch, (['droit'], ['basket'], (0.0, [])))
    if 'tenue' not in force and neufs and rr.random() < p_neuf:
        t = rr.choice(neufs)
        L['tenue'] = t
        L['haut'] = rr.choice(_COUL_NEUF[t])
        if t == 'veste_jean':
            L['second'] = rr.choice(['#f2f0f5', '#1d1d26', '#d9433b', '#efe3c8'])
        elif t == 'maillot':
            L['second'] = rr.choice(['#f2f0f5', '#1d1d26', '#f2c230'])
    if 'coupe' not in force:
        L['coupe'] = 'jogging' if L['tenue'] == 'jogging' else rr.choice(coupes)
    if 'pompes' not in force:
        L['pompes'] = rr.choice(pompes)
        if L['pompes'] in _COUL_POMPES and 'chaussures' not in force:
            L['chaussures'] = rr.choice(_COUL_POMPES[L['pompes']])
    L['chaussettes'] = rr.choice(['#efedf2', '#efedf2', '#2a2a36', '#d9433b', '#c9c6dc'])
    L['numero'] = rr.choice([7, 9, 10, 10, 11, 23, 4, 17])
    return L


PRENOMS_F = {'Ambre', 'Apolline', 'Bérénice', 'Capucine', 'Chloé', 'Clémence', 'Constance', 'Elvire', 'Gemma', 'Ginette',
             'Huguette', 'Ines_Off', 'Ingrid', 'Inès', 'Jade', 'Jessica', 'Kenza', 'Lilith', 'Lola', 'Lou-Ann', 'Léa',
             'Manon', 'Margaux', 'Mimi', 'Morgane', 'Nadège', 'Odette', 'Paulette', 'Raymonde', 'Romane', 'Sarah',
             'Shana', 'Simone', 'Zoé', 'Kiki', 'Mélo'}
PRENOMS_X = {'Steph', 'Corbeau', 'Clebs', 'Rato'}        # surnoms : homme ou femme au hasard


def sexe_de(prenom, r=None):
    if prenom in PRENOMS_F:
        return 'F'
    if prenom in PRENOMS_X:
        return (r or rng).choice('MF')
    return 'M'


def generer(r=None, arch=None, **force):
    """tire un individu : archetype, prenom, traits, morphologie, look, ce qu'il boit/fume."""
    import persos as PS
    r = r or rng
    arch = arch or r.choice(list(ARCH))
    A = ARCH[arch]
    lk = A['look']
    prenom = force.get('prenom') or r.choice(A['prenoms'])
    sexe = force.get('sexe') or sexe_de(prenom, r)
    morpho = force.pop('morpho', None) or r.choice(A['morpho'])
    M = MORPHOS[morpho]
    acc = set()
    for a in lk.get('acc_oblig', []):
        acc.add(r.choice(a.split('|')))
    for a in lk.get('acc', []):
        if r.random() < .33:
            acc.add(a)
    if 'barbe' in acc and r.random() < .5:
        acc.add('moustache')
    if sexe == 'F':
        acc -= {'barbe', 'moustache'}
    kw = dict(peau=r.choice(PEAUX), tenue=_choix(r, lk.get('tenue', 'tshirt')),
              coiffure=_choix(r, lk.get('coiffure', 'court')), acc=acc, large=M['large'], membres=M['membres'])
    for k in ('haut', 'bas', 'cheveux', 'chaussures', 'manches'):
        if k in lk:
            kw[k] = _choix(r, lk[k])
    if M.get('ventre'):
        kw['ventre'] = True
    kw['tote_col'] = r.choice(['#efe3c8', '#d9c69a', '#2a2a36', '#7f9c84'])
    kw['sac_col'] = r.choice(['#3f6fae', '#2a2a36', '#d9433b', '#5fb7a0', '#f2a65a'])
    kw['bandana_col'] = r.choice(['#d9433b', '#2f6fae', '#1d1d26'])
    kw['chapeau_col'] = r.choice(['#efe3c8', '#2a2a36', '#8a5a3a'])
    kw['casque_col'] = r.choice(['#5fb7a0', '#ffd166', '#ff8a2a', '#3f7dd6'])
    kw['casquette_col'] = r.choice(['#d9433b', '#2a2a36', '#3f7dd6', '#ffffff', '#4f7a4f'])
    kw['bonnet_col'] = r.choice(['#d9433b', '#2a2a36', '#ffd166', '#5fb7a0'])
    kw['moustache_col'] = kw.get('cheveux', '#2a2230')
    if sexe == 'F' and kw['coiffure'] in ('court', 'chauve', 'gomina', 'crete') and r.random() < .75:
        kw['coiffure'] = r.choice(['longs', 'longs', 'carre', 'queue', 'chignon', 'boucles', 'raie_milieu'])
    elif sexe == 'F' and kw['coiffure'] in ('meches', 'queue', 'chignon') and r.random() < .35:
        kw['coiffure'] = r.choice(['longs', 'carre', 'boucles'])
    elif sexe == 'M' and kw['coiffure'] in ('court', 'meches') and r.random() < .18:
        kw['coiffure'] = r.choice(['raie_milieu', 'boucles', 'longs'])
    force_look = force.pop('look', {})
    kw.update(force_look)
    kw['sexe'] = sexe
    L = PS.look(r, **kw)
    habiller(L, arch, prenom, force_look)
    if arch in ('skateur', 'teufeur', 'etudiant', 'punk', 'sportif') and L['tenue'] in ('jogging', 'sweat', 'cuir', 'manteau') \
            and r.random() < .35:
        L['ecusson'] = True                       # écusson de manche (streetwear)
    if sexe == 'F':
        L['acc'] -= {'barbe', 'moustache'}
    if L['coiffure'] in ('casquette', 'bonnet', 'casquette_inv') and ('chapeau' in L['acc'] or 'casque_velo' in L['acc']):
        L['coiffure'] = 'court'
    import details                                 # V14 : montres, bijoux, piercings, tatouages, écouteurs...
    details.accessoires(L, sexe, arch)
    L['_acc14'] = True
    traits = r.sample(A['traits'], 2 if r.random() < .55 else 1)
    T = [TRAITS[t] for t in traits]
    ind = dict(arch=arch, prenom=prenom, sexe=sexe, traits=traits, morpho=morpho, L=L,
               taille=M['taille'] * r.uniform(.96, 1.04),
               boisson=r.choice(A['boissons']), fume=r.random() < A['fume'],
               briquet=r.random() < A['briquet'],
               vig=min(1.0, max(0.0, A['vig'] + sum(t.get('vig', 0) for t in T))),
               agr=min(1.0, max(0.0, A['agr'] + sum(t.get('agr', 0) for t in T))),
               gen=min(1.0, max(0.0, .5 + sum(t.get('gen', 0) for t in T))),
               sujets=list(A['sujets']), relation=0, deja=set(), detourne=0.0, colere=0.0,
               mytho=any(t.get('mytho') for t in T), statut=A['statut'], id=r.randrange(10 ** 9))
    ind.update(force)
    return ind


def nom_complet(ind):
    return '%s  ·  %s' % (ind['prenom'], ind.get('metier') or ARCH[ind['arch']]['nom'])   # V31 : un métier imposé


def a_trait(ind, t):
    return ind is not None and t in ind['traits']


def ligne(ind, cle='ambiance'):
    A = ARCH[ind['arch']]
    v = A.get(cle)
    if isinstance(v, list):
        s = rng.choice(v)
    else:
        s = v or '...'
    if a_trait(ind, 'Bourré') and rng.random() < .5:
        s = s.replace('s', 'sh').replace('S', 'Sh') + ' *hic*'
    if a_trait(ind, 'Complotiste') and rng.random() < .2:
        s = rng.choice(["Tu savais que les pigeons sont des drones ?", "Le Pakpak, c'est un front des Illuminati.",
                        "La 5G, ça rend bourré. C'est prouvé. Par moi."])
    return s


# ---------------------------------------------------------------------------
#  CARTOUCHE AU-DESSUS DE LA TETE (nom + archetype + traits)
# ---------------------------------------------------------------------------
_PLAQUE = dict(ent=None, p=None)


def maj_plaque(dt):
    j = G.joueur
    best, bd = None, 4.2
    if j.etat == 'ok' and not G.UI.ouvert:
        for p in G.NPCS:
            ind = getattr(p, 'ind', None)
            if ind is None or not p.actif or p.etat != 'ok':
                continue
            d = math.hypot(p.x - j.x, p.z - j.z)
            if d < bd:
                best, bd = p, d
    if best is not _PLAQUE['p']:
        if _PLAQUE['ent']:
            destroy(_PLAQUE['ent'])
            _PLAQUE['ent'] = None
        _PLAQUE['p'] = best
        if best is not None:
            ind = best.ind
            tr = '  '.join('<%s>%s<default>' % (TRAITS[t]['col'], t) for t in ind['traits'])
            rel = ''
            if ind['relation'] >= 2:
                rel = '  <#7dffb0>(ton pote)'
            elif ind['relation'] <= -2:
                rel = '  <#ff6b6b>(te déteste)'
            t = Text(parent=scene, text='<#ffd166>%s<default>  ·  %s%s\n%s' % (ind['prenom'],
                                                                              ind.get('metier') or ARCH[ind['arch']]['nom'],
                                                                              rel, tr),
                     billboard=True, origin=(0, 0), scale=8, color=color.white, always_on_top=True)
            G.fond_bulle(t, (.04, .02), .015, color.rgba(.08, .09, .1, .82))
            _PLAQUE['ent'] = t
    if _PLAQUE['ent'] and best is not None:
        o = best.corps.o
        pt = G.MONDE.X[o + 1]
        dy = .95 * best.taille + (.35 if best.bul else 0)
        _PLAQUE['ent'].position = Vec3(float(pt[0]), float(pt[1]) + dy, float(pt[2]))
        G.taille_bulle(_PLAQUE['ent'], 8)


# ---------------------------------------------------------------------------
#  GROUPES QUI TRAINENT DEVANT LA BOITE
# ---------------------------------------------------------------------------
GROUPES = []
# (centre x, z, rayon, archetypes possibles, enceinte)
DEF_GROUPES = [
    ((-4.6, 14.0), 1.35, ['etudiant', 'etudiant', 'teufeur', 'teufeur', 'touriste'], True),
    ((-5.6, 31.6), 1.2, ['punk', 'gothique', 'hipster', 'hipster', 'mamie'], False),
    ((5.2, 36.6), 1.3, ['cadre', 'influenceur', 'vieux_beau', 'bobo', 'cadre'], False),
    # au skatepark : on boit et on fume avant la boite
    ((-33.4, -12.6), 1.35, ['skateur', 'skateur', 'etudiant', 'teufeur', 'punk'], True),
    ((-60.2, -3.4), 1.2, ['skateur', 'gothique', 'etudiant', 'hipster'], False),
    ((-31.0, -21.6), 1.1, ['etudiant', 'etudiant', 'skateur'], False),
    # V14 : au fumoir de la boîte
    ((-36.4, 26.0), 1.15, ['teufeur', 'etudiant', 'gothique', 'punk'], False),
]
RIDERS = []


def creer_riders():
    """skateurs et BMX qui tournent dans le skatepark (avant MONDE.finaliser)."""
    for k, kind in enumerate(('skate', 'bmx', 'skate')):
        ind = generer(rng, 'skateur')
        p = G.Perso(ind['L'], -44.0, -1.0 - k * 3, 0, role='rider', taille=ind['taille'])
        p.ind = ind
        p.talk_lines = None
        p.monture_kind = kind
        p.circuit = 'halfpipe' if k == 2 else 'boucle'
        RIDERS.append(p)


def creer_groupes():
    """cree les membres des groupes (avant MONDE.finaliser)."""
    for gi, ((cx, cz), R, archs, enceinte) in enumerate(DEF_GROUPES):
        n = len(archs) - (1 if gi == 2 else 0)
        membres = []
        for k in range(n):
            a = 2 * math.pi * k / n + rng.uniform(-.2, .2)
            x, z = cx + math.cos(a) * R, cz + math.sin(a) * R
            yaw = math.degrees(math.atan2(cx - x, cz - z))
            force = {}
            if gi == 2 and k == 0:
                force = dict(prenom='Kévin-Alexandre', vip=True, traits=['Snob', 'Bavard'])
            if gi == 2 and archs[k] == 'bobo':
                force = dict(prenom='Hector', velo_cargo=True)
            ind = generer(rng, archs[k], **force)
            p = G.Perso(ind['L'], x, z, yaw, role='groupe', taille=ind['taille'])
            p.ind = ind
            p.groupe = gi
            p.talk_lines = None
            p.act, p.act_t = 'parle', rng.uniform(1, 6)
            p.tient = None
            membres.append(p)
        GROUPES.append(dict(c=(cx, cz), R=R, membres=membres, enceinte=enceinte, son=enceinte, t=0.0,
                            hostile=False, notes=[]))
    return GROUPES


def init(g):
    global G
    G = g
    import magasin
    import boissons as BO
    for gr in GROUPES:
        for p in gr['membres']:
            k = p.ind['boisson']
            if k in BO.PAR_KEY and rng.random() < .8:
                _donner_boisson(p, BO.PAR_KEY[k])
        if gr['enceinte']:
            _enceinte(gr)
    for (x, z) in [(-3.9, 13.2), (-5.2, 15.1), (-6.1, 31.0), (-4.9, 32.5), (6.2, 35.8), (-9.4, 3.8), (-8.6, 12.0),
                   (11.8, 24.3), (-22.4, 54.8), (-20.9, 56.1), (2.4, -20.5), (-7.8, 23.4)]:
        Megot((x + rng.uniform(-.3, .3), z + rng.uniform(-.3, .3)))


def _donner_boisson(p, prod):
    import formes as F
    import boissons as BO
    mb = F.MB()
    BO.modele(prod, mb, seg=10)
    e = Entity(shader=G.RD.MONDE)
    n = mb.node('boisson_pnj')
    n.reparent_to(e)
    e.scale = .8
    dy_, r_ = BO.prise(prod, .8)
    p.rig.tenir(e, dy_, r_)
    p.tient = (e, prod)


def _enceinte(gr):
    import formes as F
    cx, cz = gr['c']
    mb = F.MB()
    mb.rbox((0, .22, 0), (.32, .44, .26), .06, '#2a2a36')
    for y in (.13, .32):
        mb.disc((0, y, .135), .085, '#4a4a5a', 14, M=F.rot_x(90))
        mb.disc((0, y, .137), .035, '#7a7a8a', 10, M=F.rot_x(90))
    mb.rbox((0, .46, 0), (.22, .04, .05), .02, '#1a1a22')
    e = Entity(position=(cx, 0, cz), shader=G.RD.MONDE)
    mb.node('enceinte').reparent_to(e)
    gr['enceinte_ent'] = e
    G.CIRCLES.append((cx, cz, .24, .5))


# ---------------------------------------------------------------------------
#  VOLER L'ENCEINTE D'UN GROUPE (ils te courent après et te frappent ; s'ils te touchent, ils la reprennent)
# ---------------------------------------------------------------------------
def interactions_enceintes(j):
    out = []
    for gi, gr in enumerate(GROUPES):
        e = gr.get('enceinte_ent')
        if e is None or gr.get('volee'):
            continue
        d = math.hypot(e.x - j.x, e.z - j.z)
        if d < 1.4:
            out.append((d + .1, "Voler l'enceinte", lambda gi=gi: voler_enceinte(gi)))
    return out


def voler_enceinte(gi):
    import boissons as BO
    mg = G.magasin
    gr = GROUPES[gi]
    j = G.joueur
    if len(mg.INV) >= mg.MAX_INV:
        G.UI.notif('Tes poches sont pleines !', color.hex('#ffd166'))
        return
    o = mg.Objet(BO.PAR_KEY['enceinte'], (j.x, 1, j.z), paye=True)
    o.groupe = gi
    o.son = False
    mg.ajouter(o)
    gr['volee'] = True
    gr['son'] = False
    gr['enceinte_ent'].enabled = False
    G.combat.madness(80, "Voler l'enceinte d'un groupe")
    j.dire(rng.choice(["*attrape l'enceinte et court*", "Elle est à moi maintenant !", "Merci pour le son !"]), 1.6)
    for p in gr['membres']:
        if p.etat == 'ok' and p.actif:
            p.dire(rng.choice(["HÉ ! NOTRE ENCEINTE !", "AU VOLEUR !", "Rends-la, toi !", "Attrapez-le !"]), 2.2,
                   '#ff9a9a')
            G.combat.bagarre(p)


def a_enceinte_de(gi):
    return next((o for o in G.magasin.INV if o.p is not None and o.p.special == 'enceinte'
                 and getattr(o, 'groupe', None) == gi), None)


def reprendre_enceinte(gi, p=None):
    gr = GROUPES[gi]
    o = a_enceinte_de(gi)
    if o is not None:
        G.magasin.retirer(o)
        o.detruire()
    gr['volee'] = False
    gr['son'] = gr['enceinte']
    if gr.get('enceinte_ent') is not None:
        gr['enceinte_ent'].enabled = True
    if p is not None:
        p.dire(rng.choice(["Elle est à NOUS. Merci.", "Et la prochaine fois, c'est la tête.", "Rends ça, voleur !"]), 2.2)
    G.UI.notif('Ils ont repris leur enceinte.', color.hex('#ff9a9a'), 2.5)
    for m in gr['membres']:
        G.combat.fin_bagarre(m)


def _musique_joueur(dt):
    """l'enceinte volée allumée : des notes de musique autour de toi."""
    st = _MUS_J
    st['t'] -= dt
    j = G.joueur
    on = any(getattr(o, 'son', False) for o in G.magasin.INV if o.p is not None and o.p.special == 'enceinte')
    if on and st['t'] <= 0:
        st['t'] = .45
        t = Entity(position=Vec3(j.x, 1.1, j.z), billboard=True, shader=G.RD.LUMINEUX)
        _note_node().copy_to(t)
        c = color.hsv(rng.uniform(0, 360), .6, 1)
        t.set_color_scale(c[0], c[1], c[2], 1)
        st['notes'].append([t, 1.6, rng.uniform(-.5, .5), rng.uniform(-.5, .5)])
    for n in list(st['notes']):
        n[1] -= dt
        n[0].position += Vec3(n[2] * dt, dt * .9, n[3] * dt)
        if n[1] <= 0:
            destroy(n[0])
            st['notes'].remove(n)


_MUS_J = dict(t=0.0, notes=[])
_OBJ_MAIN = {}


def objet_main(p, quoi):
    """clope ou telephone dans la main gauche du perso (un exemplaire par perso, garde ensuite)."""
    d = getattr(p, '_objets_main', None)
    if d is None:
        d = p._objets_main = {}
    e = d.get(quoi)
    if e is None:
        import formes as F
        if quoi not in _OBJ_MAIN:
            mb = F.MB()
            if quoi == 'clope':               # un peu plus grosse que nature : on la voit de loin
                mb.cyl((0, 0, -.012), .0065, .085, '#f8f6f0', M=F.rot_x(90), seg=8)
                mb.cyl((0, 0, -.034), .0068, .025, '#d98a3a', M=F.rot_x(90), seg=8)
                mb.ell((0, 0, .074), .0078, '#ff6a20', seg=6, rings=3)
            else:
                mb.rbox((0, .0, .0), (.085, .17, .013), .014, '#16161c')
                mb.rbox((0, .0, .0072), (.076, .154, .002), .007, '#bff0ff')
                mb.rbox((0, .0, -.0072), (.076, .154, .002), .007, '#2a2a36')
                mb.cyl((.025, .064, -.009), .007, .005, '#4a4a56', M=F.rot_x(90), seg=6)
            _OBJ_MAIN[quoi] = mb.node('obj_' + quoi)
        e = Entity(shader=G.RD.MONDE)
        _OBJ_MAIN[quoi].copy_to(e)
        d[quoi] = e
    p.rig.tenir_g(e, .0 if quoi == 'clope' else .02)
    p.rig.prop_g_clope = quoi == 'clope'
    return e


def lacher_main(p):
    if getattr(p.rig, 'prop_g', None) is not None:
        p.rig.tenir_g(None)
    p.rig.prop_g_clope = False


# petits gestes de gens qui attendent (file, persos plantes la) : on voit ce qu'ils font
GESTES_ATTENTE = [('poches', 4.0, None), ('montre', 2.2, None), ('gratte', 1.8, None), ('mobile', 5.0, 'telephone'),
                  ('telephone_g', 5.5, 'telephone'), ('hausse', 1.4, None), ('bras_croises', 5.0, None),
                  ('selfie_g', 3.0, 'telephone')]


def geste_attente(p, dt):
    if p.geste is not None:
        return
    if getattr(p.rig, 'prop_g', None) is not None and getattr(p, 'act', '') != 'fume':
        lacher_main(p)
    t = getattr(p, '_attente_t', None)
    if t is None:
        p._attente_t = rng.uniform(2, 9)
        return
    p._attente_t = t - dt
    if p._attente_t > 0:
        return
    p._attente_t = rng.uniform(5, 13)
    ind = getattr(p, 'ind', None)
    choix = GESTES_ATTENTE
    if ind is not None and ind.get('arch') in ('influenceur', 'etudiant', 'hipster'):
        choix = choix + [('selfie_g', 3.0, 'telephone'), ('mobile', 6.0, 'telephone')]
    g, d, obj = rng.choice(choix)
    if obj is not None:
        objet_main(p, obj)
    p.geste, p.gt, p.geste_dur = g, 0.0, d * rng.uniform(.8, 1.3)


def ia_groupe(p, dt):
    """comportement d'un membre de groupe : boire, fumer, parler, rire, danser si la musique joue."""
    gr = GROUPES[p.groupe]
    cx, cz = gr['c']
    p.vit = 0.0
    p.vx = p.vz = 0.0
    j = G.joueur
    loc = G.parole.locuteur_groupe(p.groupe)
    if gr['hostile'] and math.hypot(j.x - p.x, j.z - p.z) < 6 and j.etat == 'ok':
        p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(j.x - p.x, j.z - p.z)), dt * 4)
    elif loc is not None and loc is not p:
        # V29 : quelqu'un du groupe parle : les autres le regardent
        p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(loc.x - p.x, loc.z - p.z)), dt * 3)
    else:
        p.yaw = G.lerp_angle(p.yaw, math.degrees(math.atan2(cx - p.x, cz - p.z)), dt * 2)
    if getattr(p, 'fige', 0) > 0:
        p.fige -= dt
        return
    p.act_t -= dt
    if p.act_t > 0:
        if p.act == 'danse' and gr['son']:
            p.geste_force = 'danse_ivre'
        return
    p.geste_force = None
    lacher_main(p)
    pres = math.hypot(j.x - p.x, j.z - p.z) < 18
    r = rng.random()
    ind = p.ind
    if p.tient and r < .3:
        p.act, p.act_t = 'boit', rng.uniform(2, 4)
        p.geste, p.gt, p.geste_dur = 'boire', 0.0, rng.uniform(1.4, 2.4)
    elif ind['fume'] and r < .5:
        p.act, p.act_t = 'fume', rng.uniform(3, 6)
        p.geste, p.gt, p.geste_dur = 'fume_g', 0.0, p.act_t
        objet_main(p, 'clope')
        fumee_de(p)
        if rng.random() < .25:
            Megot((p.x + rng.uniform(-.6, .6), p.z + rng.uniform(-.6, .6)))
    elif gr['son'] and (a_trait(ind, 'Fêtard') or ind['arch'] in ('teufeur', 'etudiant')) and r < .75:
        p.act, p.act_t = 'danse', rng.uniform(4, 8)
    elif r < .62 and ind['arch'] in ('influenceur', 'etudiant', 'hipster', 'cadre', 'skateur'):
        p.act, p.act_t = 'tel', rng.uniform(3, 6)
        g = 'selfie_g' if ind['arch'] == 'influenceur' else rng.choice(['mobile', 'telephone_g'])
        p.geste, p.gt, p.geste_dur = g, 0.0, p.act_t
        objet_main(p, 'telephone')
    elif r < .7:
        p.act, p.act_t = 'rire', rng.uniform(1.5, 2.5)
        p.geste, p.gt, p.geste_dur = 'rire', 0.0, p.act_t
        if pres and not p.bul:
            p.dire(rng.choice(['HAHAHA !', 'Mdr !', 'Hihihi', 'PTDR']), 1.6)
    else:
        p.act, p.act_t = 'parle', rng.uniform(3, 7)
        p.geste, p.gt, p.geste_dur = 'parle', 0.0, 2.5
        if pres and not p.bul and rng.random() < .55:
            if G.parole.locuteur_groupe(p.groupe) is not None or rng.random() < .3:     # V29 : on réagit à celui qui parle
                p.dire(rng.choice(['HAHAHA !', 'Mdr !', 'Non mais grave !', 'C\'est clair.', 'Trop pas !']), 1.8)
            else:
                p.dire(ligne(ind), 3.6)


FUMEES = []
_NOTE = []


def _note_node():
    """petite note de musique (croche) en volume, pour les enceintes."""
    if not _NOTE:
        import formes as F
        mb = F.MB()
        mb.ell((0, 0, 0), (.07, .055, .02), '#ffffff', seg=10, rings=4)
        mb.box((.06, .14, 0), (.018, .28, .02), '#ffffff')
        mb.box((.11, .26, 0), (.1, .03, .02), '#ffffff', F.rot_z(-30))
        _NOTE.append(mb.node('note'))
    return _NOTE[0]


_FUM_LIBRES = []
COEURS = []
_COEUR = []


def _coeur_node():
    if not _COEUR:
        import formes as F
        mb = F.MB()
        mb.ell((-.05, .05, 0), (.065, .065, .03), '#ff5f8f', seg=10, rings=6)
        mb.ell((.05, .05, 0), (.065, .065, .03), '#ff5f8f', seg=10, rings=6)
        mb.cone((0, .03, 0), .1, .12, '#ff5f8f', M=F.rot_x(180), seg=10)
        _COEUR.append(mb.node('coeur'))
    return _COEUR[0]


def coeurs(x, z, n=6):
    """petits coeurs qui s'envolent (bisou)."""
    for _ in range(n):
        e = Entity(position=Vec3(x + rng.uniform(-.3, .3), 1.6 + rng.uniform(0, .3), z + rng.uniform(-.3, .3)),
                   billboard=True, shader=G.RD.LUMINEUX, scale=rng.uniform(.8, 1.4))
        _coeur_node().copy_to(e)
        COEURS.append([e, rng.uniform(1.4, 2.2), rng.uniform(-.3, .3), rng.uniform(-.3, .3)])


def fumee(pos, n=3, col='#d8d8e4', echelle=1.0):
    for k in range(n):
        if len(FUMEES) > 45:
            return
        if _FUM_LIBRES:
            e = _FUM_LIBRES.pop()
            e.enabled = True
        else:
            e = Entity(model='sphere', shader=G.RD.LUMINEUX)
        e.color = color.hex(col)
        e.scale = .06 * echelle
        e.position = Vec3(*pos) + Vec3(rng.uniform(-.05, .05), k * .04, rng.uniform(-.05, .05))
        e.alpha = .45
        FUMEES.append([e, 1.6 + k * .2, Vec3(rng.uniform(-.15, .15), .45, rng.uniform(-.15, .15))])


def souffle(pos, av, p=None, n=4, col=None):
    """V30 : la fumée qu'on SOUFFLE : elle sort de la bouche, part devant (et un peu vers le bas) puis monte."""
    if math.hypot(pos[0] - G.joueur.x, pos[2] - G.joueur.z) > 25:
        return
    if col is None:
        col = '#dcdce6'
        try:
            if p is G.joueur and G.nicotine.ETAT['nuage']:
                col = G.nicotine.ETAT['nuage'][-1].get('col', col)
        except Exception:
            pass
    for k in range(n):
        if len(FUMEES) > 45:
            return
        if _FUM_LIBRES:
            e = _FUM_LIBRES.pop()
            e.enabled = True
        else:
            e = Entity(model='sphere', shader=G.RD.LUMINEUX)
        e.color = color.hex(col)
        e.scale = .028 + .012 * k
        e.position = Vec3(pos[0] + av[0] * .015 * k, pos[1] - .006 * k, pos[2] + av[2] * .015 * k)
        e.alpha = .5
        v = .5 - .07 * k
        FUMEES.append([e, 1.3 + k * .25, Vec3(av[0] * v + rng.uniform(-.04, .04), -.05 + .09 * k,
                                               av[2] * v + rng.uniform(-.04, .04))])


def fumee_de(p):
    if math.hypot(p.x - G.joueur.x, p.z - G.joueur.z) > 25:
        return
    m = p.rig.main_d
    fumee((m[0], m[1] + .05, m[2]), 3)


def maj(dt):
    maj_plaque(dt)
    cp = camera.world_position
    for f in list(FUMEES):
        f[1] -= dt
        f[0].position += f[2] * dt
        f[0].scale += Vec3(dt * .18, dt * .18, dt * .18)
        # la fumée s'efface quand elle passe juste devant la caméra (sinon gros ronds blancs à l'écran)
        dc = (f[0].position - cp).length()
        f[0].alpha = max(0.0, min(.45, f[1] * .3)) * max(0.0, min(1.0, (dc - 1.2) / 2.5))
        if f[1] <= 0:
            f[0].enabled = False
            FUMEES.remove(f)
            _FUM_LIBRES.append(f[0])
    for gr in GROUPES:
        if not gr['son']:
            continue
        gr['t'] -= dt
        if gr['t'] <= 0 and math.hypot(G.joueur.x - gr['c'][0], G.joueur.z - gr['c'][1]) < 30:
            gr['t'] = .45
            cx, cz = gr['c']
            t = Entity(position=Vec3(cx, .7, cz), billboard=True, shader=G.RD.LUMINEUX)
            _note_node().copy_to(t)
            c = color.hsv(rng.uniform(0, 360), .6, 1)
            t.set_color_scale(c[0], c[1], c[2], 1)
            gr['notes'].append([t, 1.6, rng.uniform(-.5, .5), rng.uniform(-.5, .5)])
        for n in list(gr['notes']):
            n[1] -= dt
            n[0].position += Vec3(n[2] * dt, dt * .9, n[3] * dt)
            if n[1] <= 0:
                destroy(n[0])
                gr['notes'].remove(n)
    _musique_joueur(dt)
    for m in list(MEGOTS):
        m.maj(dt)
    for c in list(COEURS):
        c[1] -= dt
        c[0].position += Vec3(c[2] * dt, dt * .8, c[3] * dt)
        if c[1] <= 0:
            destroy(c[0])
            COEURS.remove(c)


# ---------------------------------------------------------------------------
#  MEGOTS PAR TERRE
# ---------------------------------------------------------------------------
MEGOTS = []


class Megot:
    def __init__(self, pos):
        import formes as F
        if len(MEGOTS) > 28:
            return
        mb = F.MB()
        l = rng.uniform(.04, .07)
        mb.cyl((0, 0, 0), .012, l, '#f2efe6', M=F.rot_z(90), seg=6)
        mb.cyl((0, 0, 0), .0125, .03, '#e09a4a', M=F.rot_z(-90), seg=6)
        mb.cyl((l, 0, 0), .0115, .006, '#4a4a4a', M=F.rot_z(90), seg=6)
        self.ent = Entity(position=(pos[0], .014, pos[1]), rotation_y=rng.uniform(0, 360), shader=G.RD.MONDE)
        mb.node('megot').reparent_to(self.ent)
        self.ent.scale = 2.0
        self.x, self.z = pos
        self.bouffees = rng.randint(2, 5)
        MEGOTS.append(self)

    def maj(self, dt):
        pass

    def ramasser(self):
        import magasin
        import boissons as BO
        if len(magasin.INV) >= 6:
            G.UI.notif('Tes mains sont pleines.', color.hex('#ff6b6b'))
            return
        o = magasin.Objet(BO.PAR_KEY['clope'], (self.x, .1, self.z), paye=True)
        o.bouffees = self.bouffees
        magasin.ajouter(o)
        G.joueur.geste, G.joueur.gt, G.joueur.geste_dur = 'ramasse', 0.0, 1.0      # V29 : on se baisse
        destroy(self.ent)
        MEGOTS.remove(self)
        G.combat.madness(20, 'Ramasser un mégot par terre')
        G.joueur.dire(rng.choice(["Il est encore bon !", "Hygiène : zéro. Économie : cent.", "La règle des 5 secondes."]),
                      2.0)


def megot_proche(j):
    best, bd = None, 1.4
    for m in MEGOTS:
        d = math.hypot(m.x - j.x, m.z - j.z)
        if d < bd:
            best, bd = m, d
    return best, bd
