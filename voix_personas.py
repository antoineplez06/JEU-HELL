# -*- coding: utf-8 -*-
"""
VOIX DES PERSOS (V25) - la liste des « personas » vocales, partagée par le jeu (voix.py) et par le serveur de voix
(outils_voix/serveur_voix.py). Données seulement, aucun import du jeu.

Chaque persona est une voix INVENTÉE à partir d'une description (âge, timbre, caractère, manière de parler) : aucune
voix de vraie personne n'est copiée. La phrase d'essai est dite une fois par le modèle VoiceDesign ; ensuite chaque
réplique du jeu est dite en imitant cet extrait (timbre ET façon de parler), donc un perso garde sa voix.

- le personnel et les persos uniques ont leur voix à eux (videur, gérant, barman, DJ, flic, Marl, le papi du banc,
  le joueur) ;
- chaque archétype a DEUX voix par sexe (timbres différents), et chaque perso parle en plus un peu plus vite ou plus
  lentement que son voisin (voix.py) : deux étudiantes ne sonnent pas pareil.
"""
import hashlib

# timbres possibles (anglais : le modèle de voix comprend mieux les descriptions en anglais)
TIMBRES = {
    'M': ["a deep, warm, slightly gravelly voice", "a light, slightly nasal voice",
          "a husky, low, smoky voice", "a bright, clear tenor voice"],
    'F': ["a warm, low alto voice", "a high, light, airy voice",
          "a slightly husky, breathy voice", "a clear, bright, crisp voice"],
}

# archetype : (âge, caractère, manière de parler, phrase d'essai homme, phrase d'essai femme)
ARCHETYPES = {
    'etudiant': ("around twenty", "a relaxed, slightly tired student who uses slang and jokes a lot",
                 "casually, a bit mumbled, with lots of energy when excited",
                 "Franchement, j'ai un partiel demain à huit heures. Mais bon, on est jeudi, tu vois ? C'est sacré, le jeudi.",
                 "Attends, t'es sérieux ? Non mais j'adore ! J'ai un partiel demain, mais là, il passe trop ma chanson !"),
    'cadre': ("in their mid thirties", "an arrogant, self-important businessperson, condescending and impatient",
              "fast, loud and nasal, constantly talking about work",
              "Moi, je bosse dans la finance. Enfin, la finance disruptive. Tu peux pas comprendre, c'est très pointu.",
              "Trois réunions, deux visios et un séminaire avant le dîner. Alors ce soir, on ne me parle pas boulot, merci."),
    'hipster': ("in their late twenties", "an ironic, slightly pretentious hipster who finds everything too mainstream",
                "softly and slowly, with a knowing, amused tone",
                "C'est marrant, j'écoutais ce DJ bien avant qu'il soit connu. Maintenant, c'est un peu trop mainstream pour moi.",
                "Cette IPA a des notes de pin et de mélancolie. Enfin, c'est subtil. Tout le monde ne le sent pas."),
    'teufeur': ("in their mid twenties", "a laid-back raver who has been dancing and shouting all night",
                "slowly, hoarse and worn-out, a little spaced out but friendly",
                "Ouais mec... cent cinquante BPM, minimum. En dessous, je dors debout. T'aurais pas une clope, par hasard ?",
                "On sort du hangar, là. J'ai plus de voix, plus de batterie, mais j'ai jamais été aussi bien, je te jure."),
    'influenceur': ("in their early twenties", "an upbeat influencer who talks as if filming a story for followers",
                    "very expressive, upbeat and dramatic, like a showman selling something",
                    "Salut la team ! Code promo VELOURS, moins dix pour cent. Lien dans ma bio, comme d'hab, les gars !",
                    "Coucou mes chéris ! Alors là, je suis au Velours, et franchement, la vibe est incroyable, genre vraiment !"),
    'vieux_beau': ("in their late fifties", "a flirtatious old-school charmer who thinks it is still 1987",
                   "slowly and velvety, theatrical, like a crooner",
                   "Mademoiselle... vous savez, en quatre-vingt-sept, j'étais le roi de cette piste. Le roi, je vous dis.",
                   "Mon chéri... à mon époque, on dansait en robe de soirée. Et les hommes savaient encore offrir un verre."),
    'gothique': ("in their early twenties", "a gloomy, sarcastic goth who is unimpressed by everything",
                 "low, slow and monotone, completely deadpan",
                 "La fête, c'est juste la mort qui danse en attendant son tour. Mais bon, la musique est correcte.",
                 "Le rose, c'est une couleur pour les gens qui ont encore de l'espoir. Moi, je préfère le noir. Toujours."),
    'punk': ("in their mid twenties", "a rowdy, rebellious punk who hates the system and loves cheap beer",
             "loud, rough and raspy, half shouting, with a mocking laugh",
             "Le système, je le crache, mec ! Et ta bière à neuf balles, pareil ! Allez, viens, on fait un pogo !",
             "Ta boîte de bourges, je la crache ! Neuf balles la bière, c'est du vol ! Allez, viens, on fait un pogo !"),
    'mamie': ("in their late seventies", "a lively, kind and mischievous elderly person who loves to chat",
              "slightly shaky but very lively, chatty, with a little laugh",
              "Oh, mon petit ! De mon temps, on dansait jusqu'à l'aube, et le lendemain, on allait travailler aux champs !",
              "Oh, mon petit ! De mon temps, on dansait jusqu'à l'aube, et le lendemain, on allait quand même à la messe !"),
    'sportif': ("in their mid twenties", "an enthusiastic sporty person obsessed with training and protein",
                "loud and positive, slightly out of breath, very energetic",
                "Moi, demain, sept heures, footing, dix bornes ! Ce soir, c'est juste une petite bière. Ou deux, allez.",
                "Demain, sept heures, crossfit ! Ce soir, je fais une exception. Une seule. Bon, peut-être deux."),
    'skateur': ("around nineteen", "a chill, carefree skater who finds everything cool",
                "relaxed and drawling, lots of slang, easy laugh",
                "Wesh, tranquille ? J'ai cassé ma planche sur les marches de la mairie. Mais t'inquiète, c'était stylé.",
                "Wesh, tranquille ? Je me suis encore vautrée sur la rampe. Mais t'inquiète, c'était trop stylé."),
    'bobo': ("in their mid thirties", "a dreamy bohemian who loves organic food, yoga and good intentions",
             "softly, warmly and enthusiastically, a little spacey",
             "Tu savais que le kombucha, ça équilibre les chakras ? Moi, ça a changé ma vie. Enfin, ma digestion.",
             "Tu savais que le kombucha, ça équilibre les chakras ? Moi, ça a changé ma vie. Enfin, surtout ma digestion."),
    'touriste': ("in their thirties", "an enthusiastic American tourist, a little lost, delighted by everything",
                 "French with a strong, cheerful American accent, slowly and carefully",
                 "Excusez-moi ! Où est le... comment dit-on... la boîte de nuit ? Je suis très excité, c'est ma première fois !",
                 "Excusez-moi ! Où est la... comment dit-on... la boîte de nuit ? Je suis très contente, c'est ma première fois !"),
}

# persos uniques : (description complète, phrase d'essai)
UNIQUES = {
    'videur': ("A French man in his forties with a very deep, slow, calm voice. A night-club bouncer: tired, bored, "
               "unimpressed, speaks with quiet authority in short sentences.",
               "Hop hop hop. La file, c'est derrière. Non, j'ai dit non. Tu reviendras quand t'auras des vraies chaussures."),
    'gerant': ("A warm, chatty French corner-shop owner in his fifties with a deep, low, slightly raspy male voice and "
               "a popular Parisian accent. Talks quickly and cheerfully, a bit of a joker.",
               "Ah, te revoilà ! Le café, c'est à la machine, mon frère. Et les chips, c'est deux pour trois euros, profites-en !"),
    'barman': ("A French bartender in his thirties with a smooth, relaxed, ironic voice. Dry humour, a little "
               "sarcastic, never in a hurry.",
               "Bonsoir. La carte est là, les prix sont là. Les larmes, c'est gratuit. Qu'est-ce que je te sers ?"),
    'dj': ("A hyped young French DJ shouting over loud music. Very loud, ecstatic, energetic, slightly hoarse.",
           "Ouais ! Les mains en l'air, le Velours ! On monte le son ! Je vous entends paaas !"),
    'flic': ("A stern French police officer in his forties. Firm, dry, official tone, clear articulation, no emotion.",
             "Bonsoir. Contrôle de police. Vos papiers, s'il vous plaît. Et on évite les gestes brusques."),
    'marl': ("A booming, jovial French party animal in his thirties, a bit drunk, a big laugh in his voice, generous "
             "and theatrical.",
             "Viens là, mon pote ! Six litres de bonheur, ma grosse ! Une gorgée, juste une, pour l'amitié !"),
    'papi': ("A French man in his eighties with a slow, gravelly, tender voice. Nostalgic, takes his time, kind.",
             "Assieds-toi, petit. Tu vois ce banc ? Je m'y assois depuis soixante ans. Il en a vu, des choses, ce banc."),
    'joueur': ("A French young man in his early twenties with a natural, friendly, slightly cheeky voice. Casual, "
               "spontaneous, a bit tipsy and amused.",
               "Bon, ce soir, je sors. Juste un verre. Enfin, on dit ça à chaque fois, mais cette fois, c'est vrai."),
}
ROLE_PERSONA = {'videur': 'videur', 'gerant': 'gerant', 'barman': 'barman', 'dj': 'dj', 'flic': 'flic',
                'assis': 'papi', 'joueur': 'joueur'}
SEXE_AGE = {'M': 'man', 'F': 'woman'}
N_VARIANTES = 2


def _variantes(arch, sexe):
    """deux timbres différents par archétype et par sexe, choisis de façon stable."""
    h = int(hashlib.md5((arch + sexe).encode('utf-8')).hexdigest(), 16)
    t = TIMBRES[sexe]
    a = h % len(t)
    b = (a + 1 + (h // 7) % (len(t) - 1)) % len(t)
    return [t[a], t[b]]


def toutes():
    """{id: (description, phrase d'essai)} : la liste complète des voix à inventer."""
    out = dict(UNIQUES)
    for arch, (age, cara, maniere, ph_m, ph_f) in ARCHETYPES.items():
        for sexe in ('M', 'F'):
            for k, timbre in enumerate(_variantes(arch, sexe)):
                desc = ("A French %s %s with %s. Personality: %s. Speaks %s." %
                        (SEXE_AGE[sexe], age.replace('their', 'his' if sexe == 'M' else 'her'), timbre, cara, maniere))
                out['%s_%s_%d' % (arch, sexe, k)] = (desc, ph_m if sexe == 'M' else ph_f)
    return out


def persona(role, prenom=None, arch=None, sexe='M', n=0):
    """quelle voix pour ce perso."""
    if prenom == 'Marl':
        return 'marl'
    if arch in ARCHETYPES:
        return '%s_%s_%d' % (arch, 'F' if sexe == 'F' else 'M', n % N_VARIANTES)
    return ROLE_PERSONA.get(role, 'etudiant_%s_%d' % ('F' if sexe == 'F' else 'M', n % N_VARIANTES))


def cle(persona_id, texte, moteur='qwen'):
    """nom du fichier en cache pour cette réplique dite par cette voix (et ce moteur de voix)."""
    return hashlib.md5(('%s|%s|%s' % (moteur, persona_id, texte)).encode('utf-8')).hexdigest()[:16] + '.wav'
