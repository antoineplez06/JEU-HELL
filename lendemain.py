# -*- coding: utf-8 -*-
"""
LE LENDEMAIN (V19) : l'écran qui suit chaque fin de soirée.
- Où et quand tu te réveilles (ton lit, un banc, les urgences).
- Ta gueule de bois (elle te suit à la soirée suivante : moins de PV, à soigner dans l'appart).
- La nuit en chiffres : heure de retour, alcool (en verres standard), argent, gens croisés, K.O., distance, piste.
- La pellicule : tes photos et les souvenirs pris tout seuls aux moments forts. Elle est aussi gardée dans le
  dossier « souvenirs » du jeu (les 12 dernières nuits).
- Les messages reçus au réveil, écrits d'après ce que tu as fait.
"""
import os
import random

from ursina import Entity, color, destroy, mouse

G = None
rng = random.Random()
ICI = os.path.dirname(os.path.abspath(__file__))
D_SOUVENIRS = os.path.join(ICI, 'souvenirs')
GROUPE = 'Groupe « Les sortants »'
ETAT = dict(root=None, b=None)


def _G():
    return __import__('sys').modules['__main__']


def euros(x):
    try:
        return G.magasin.BO_euros(x)
    except Exception:
        return ('%.2f €' % x).replace('.', ',')


def _a(labels, *subs, exact=False):
    for lab in labels:
        for s in subs:
            if (lab == s) if exact else (s.lower() in lab.lower()):
                return True
    return False


# ------------------------------------------------------------------ réveil
def reveil(b):
    cause = b['cause']
    g = b['gueule']
    r = random.Random(b['n'] * 7 + int(b['fin_m']))
    if cause == 'lit':
        fin = b['fin_m'] % (24 * 60)
        m = fin + 7 * 60 + 20 + g * 35 + r.randint(0, 40)
        m = min(m, 15 * 60 + 40)
        lieu = r.choice(["dans ton lit, tout habillé, une chaussure encore au pied.",
                         "dans ton lit, en travers, la tête là où devraient être les pieds.",
                         "dans ton lit. Enfin, à moitié : l'autre moitié est par terre."])
    elif cause == 'aube':
        m = 9 * 60 + r.randint(5, 50)
        lieu = r.choice(["sur un banc de la rue. Un pigeon te regarde, déçu.",
                         "sur un banc. Quelqu'un t'a posé une veste dessus. Ce n'est pas la tienne.",
                         "sur un banc, un balayeur passe autour de toi sans un mot."])
    elif cause == 'coma':
        m = 13 * 60 + r.randint(0, 59)
        lieu = "aux urgences. Une infirmière te tend un verre d'eau sans dire un mot. Elle n'a pas besoin."
    else:
        m = 15 * 60 + r.randint(0, 59)
        lieu = "aux urgences, couvert de pansements. « Vous avez eu de la chance », dit le médecin."
    return '%dh%02d' % (m // 60, m % 60), lieu


# ------------------------------------------------------------------ messages
def messages(b):
    L = b['labels']
    cause = b['cause']
    out = []

    def add(qui, txt):
        if len(out) < 7 and (qui, txt) not in out:
            out.append((qui, txt))

    if cause == 'coma':
        add('Maman', "Les urgences m'ont appelée à 5 h du matin. Je suis dans le train. On va avoir une longue "
                     "discussion.")
    elif cause == 'mort':
        add('Maman', "L'hôpital m'a appelée. Repose-toi. Et après, on parle.")
    elif cause == 'aube':
        add('Coloc', "t'es où ??? ton lit est vide et t'as laissé la porte de l'appart grande ouverte")
    if _a(L, 'Frapper le videur'):
        add('Le Velours', "Notre videur a un œil au beurre noir. Inutile de revenir ce week-end.")
    elif _a(L, 'Se faire sortir de la boîte'):
        add('Le Velours', "Suite à votre comportement d'hier soir, vous n'êtes plus le bienvenu ce week-end. "
                          "La direction.")
    if b.get('arrete') or _a(L, 'Frapper un policier'):
        add('Commissariat', "Rappel : convocation lundi à 9 h. Pièce d'identité obligatoire. Venez sobre.")
    if _a(L, 'Arnaquer son daron'):
        add('Papa', "J'ai zoomé sur ta photo. Il y a écrit PAKPAK au-dessus du rayon. On en reparle.")
    elif _a(L, 'Mentir à son daron'):
        add('Papa', "Tu dormais chez un pote, hein ? Ta mère t'a vu sur la story d'un inconnu à 3 h du matin.")
    elif _a(L, 'Dire la vérité à son daron'):
        add('Papa', "Merci d'avoir été honnête. Je suis quand même déçu. Mange quelque chose.")
    souv = b.get('souvenirs') or []
    bisou = next((r for r in souv if 'bisou' in (r.get('tags') or [])), None)
    if bisou:
        add(bisou['prenom'], "c'était cool hier :) tu te souviens de mon prénom au moins ? (c'est %s)" % bisou['prenom'])
    elif _a(L, 'Bisou', exact=True):
        add('Numéro inconnu', "c'était cool hier :) tu te souviens de mon prénom au moins ?")
    ami = next((r for r in souv if set(r.get('tags') or []) & {'verre', 'danse'} and r is not bisou), None)
    if ami:
        add(ami['prenom'], "merci pour hier !! on se recroise au Velours ce week-end ?" if 'danse' in ami['tags'] else
            "merci encore pour le verre d'hier, la prochaine c'est moi qui paie (peut-être)")
    if _a(L, 'Gagner une bagarre'):
        add(GROUPE, "ta baston d'hier est sur TikTok, 48k vues. t'es une légende (pas dans le bon sens)")
    elif _a(L, 'Se faire mettre K.O.'):
        add(GROUPE, "t'es vivant ?? t'as pris une droite de fou hier, on t'a ramassé à trois")
    if _a(L, 'Vomir sur la piste'):
        add(GROUPE, "quelqu'un a la vidéo du vomi sur la piste ? demande pour un ami")
    if _a(L, 'Pisser dans le Pakpak'):
        add('Rachid (Pakpak)', "Je t'ai vu sur les caméras. Tu reviens avec une serpillière ou j'affiche ta photo à "
                               "la caisse.")
    elif _a(L, 'Voler ', "Vol à l'"):
        add('Rachid (Pakpak)', "Il manque des trucs dans mes rayons et tu étais le seul client. Coïncidence ?")
    if _a(L, 'Pisser sur la piste'):
        add(GROUPE, "on parle de ce qui s'est passé sur la piste de danse ou ? non ? ok")
    if _a(L, 'Râteau'):
        add(GROUPE, "le râteau d'hier on en parle ou on fait comme si c'était pas arrivé")
    if _a(L, 'Boire à la 6 L de Marl'):
        add('Marl', "Ma grosse t'embrasse. Le carré VIP t'attend quand tu veux.")
    if _a(L, 'Rapporter une bouteille de VIP'):
        add('Coloc', "c'est quoi la bouteille de 3 litres sur ton étagère ??? je pose pas de questions")
    if _a(L, 'Accident de pantalon', 'Faire dans son pantalon'):
        add('Coloc', "j'ai trouvé ton jean dans la baignoire. on n'en parlera jamais. JAMAIS.")
    if _a(L, 'Commander une fausse carte'):
        add('Téléscam', "Votre commande est en cours de livraison. Délai estimé : jamais.")
    if _a(L, 'Avaler un taz'):
        add(GROUPE, "t'as mâché ton chewing-gum pendant 4 heures hier, c'était flippant")
    if b['piste'] > 600:
        add(GROUPE, "LE ROI DE LA PISTE hier soir !! on a filmé toute ta choré, elle sort ce soir")
    if (b['argent0'] or 0) - b['argent'] > 45:
        add('Banque', "Votre solde est de %s. Pensez à vos dépenses de fin de mois." % euros(b['argent']))
    if b['dist'] > 3500:
        add('Appli de pas', "Bravo, %d pas hier. Nouveau record." % int(b['dist'] / .75))
    if b['gueule'] >= 3 and cause == 'lit':
        add('Maman', "Tu as bien mangé hier ? Bois de l'eau. Beaucoup d'eau.")
    for qui, txt in ((GROUPE, "alors cette soirée ?? racontez tout"),
                     ('Opérateur', "Votre forfait internet est épuisé. Rechargez pour 9,99 €."),
                     ('Maman', "Tu rentres manger dimanche ?")):
        if len(out) >= 3:
            break
        add(qui, txt)
    return out[:6]


# ------------------------------------------------------------------ la pellicule
def choisir_photos(b, n=6):
    pel = b['pellicule']
    a_toi = [p for p in pel if p[2]]
    auto = [p for p in pel if not p[2]]
    pts = {}
    for _, lab, pp in b['journal']:
        pts[lab] = max(pts.get(lab, 0), pp)
    auto.sort(key=lambda p: -pts.get(p[1], 0))
    pris = (a_toi[:3] + auto)[:n]
    pris.sort(key=lambda p: p[3])
    return pris


def garder_souvenirs(b, photos):
    """les photos de la nuit vont dans souvenirs/nuit_XXX (on garde les 12 dernières nuits)."""
    if G.TEST_MODE or not photos:
        return None
    try:
        from panda3d.core import Filename
        d = os.path.join(D_SOUVENIRS, 'nuit_%03d_%s' % (b['n'], b['jour']))
        os.makedirs(d, exist_ok=True)
        for i, (tex, lab, _, m) in enumerate(photos):
            nom = '%02d_%s.png' % (i + 1, ''.join(c for c in lab if c.isalnum() or c in ' -')[:40].strip())
            tex.write(Filename.from_os_specific(os.path.join(d, nom)))
        nuits = sorted(x for x in os.listdir(D_SOUVENIRS) if x.startswith('nuit_'))
        import shutil
        for x in nuits[:-12]:
            shutil.rmtree(os.path.join(D_SOUVENIRS, x), ignore_errors=True)
        return d
    except Exception as e:
        print('souvenirs non gardés :', e)
        return None


# ------------------------------------------------------------------ l'écran
def montrer(b):
    global G
    G = _G()
    import interface as IF
    UI = G.UI
    ETAT['b'] = b
    jour, n = b['jour'], b['n']
    try:
        import programme
        nom_soir = programme.soir()['nom'].upper()
    except Exception:
        nom_soir = 'SOIRÉE'
    root = UI._panneau(1.72, .95, voile=.96, titre='Le lendemain',
                       sous='NUIT DE %s  ·  %s  ·  N°%d' % (jour.upper(), nom_soir, n), col_titre=IF.JAUNE)
    UI.page = 'lendemain'
    ETAT['root'] = root
    mouse.locked = False
    # --- colonne de gauche : réveil, gueule de bois, chiffres
    x0 = -.835
    h_rev, lieu = reveil(b)
    IF.carte(root, (-.565, .225), (.54, .135), IF.NUIT2, None, R=.016, alpha=.9)
    IF._txt(root, 'RÉVEIL  ·  ' + h_rev, (x0 + .02, .275), .8, IF.JAUNE, font=IF.F_ETIQ)
    IF._txt(root, lieu.capitalize() if lieu[:1].islower() else lieu, (x0 + .02, .245), .66, IF.CREME,
            origin=(-.5, .5), wordwrap=46)
    g = b['gueule']
    IF.carte(root, (-.565, .07), (.54, .15), IF.NUIT2, None, R=.016, alpha=.9)
    IF._txt(root, 'GUEULE DE BOIS', (x0 + .02, .125), .8, IF.JAUNE, font=IF.F_ETIQ)
    cols = ['#7dffb0', '#c7f27a', '#ffd166', '#ff8a3d', '#ff5f52']
    for i in range(4):
        IF._quad(root, (x0 + .3 + i * .055, .125), (.046, .02), color.hex(cols[min(4, i + 1)]) if i < g
                 else color.rgba(1, 1, 1, .12), R=.008)
    import nuit as NU
    IF._txt(root, NU.NOMS_GUEULE[g], (x0 + .02, .09), .78, color.hex(cols[g]))
    IF._txt(root, NU.DESC_GUEULE[g] + (' (-%d PV max au départ de la soirée suivante)' % (8 * g) if g else ''),
            (x0 + .02, .068), .6, IF.LILAS, origin=(-.5, .5), wordwrap=50)
    # chiffres
    IF.carte(root, (-.565, -.15), (.54, .27), IF.NUIT2, None, R=.016, alpha=.9)
    IF._txt(root, 'LA NUIT EN CHIFFRES', (x0 + .02, -.035), .8, IF.JAUNE, font=IF.F_ETIQ)
    rentre = ('Rentré à ' + NU.heure_longue(b['rentre_m'])) if b['rentre_m'] is not None else 'Pas rentré chez toi'
    lignes = [
        rentre,
        ('Alcool : environ %s verre%s standard' % (('%.1f' % b['verres']).replace('.', ','),
                                                   's' if b['verres'] >= 2 else '') if b['verres'] >= .05
         else 'Alcool : aucun verre') + '  ·  taux max %s g/L' % ('%.2f' % b['bac_max']).replace('.', ','),
        'Argent : %s  →  %s' % (euros(b['argent0'] or 0), euros(b['argent'])),
        'Gens croisés : %d  ·  K.O. donnés : %d  ·  subis : %d' % (b['gens'], b['ko'], b['ko_subi']),
        'Distance : %s km  ·  sur la piste : %d min' % (('%.1f' % (b['dist'] / 1000)).replace('.', ','),
                                                         int(b['piste'] // 60)),
        'Madness : %d  ·  %s' % (b['mad'], b['titre']),
    ]
    y = -.072
    for li in lignes:
        IF._txt(root, li, (x0 + .02, y), .66, IF.CREME)
        y -= .036
    y = -.3
    for cle, label in (b.get('deblocages') or [])[:2]:          # V20 : ce qui vient de se débloquer
        e = IF._txt(root, 'DÉBLOQUÉ : ' + label, (x0, y), .62, IF.JAUNE, origin=(-.5, .5), wordwrap=48)
        y -= .0145 * (e.text.count('\n') + 1) + .008
    souv = b.get('souvenirs') or []
    if souv:
        import memoire
        t = 'Ils se souviendront de toi : ' + ', '.join('%s (%s)' % (r['prenom'], memoire.resume_souvenir(r))
                                                       for r in souv[:3])
        e = IF._txt(root, t, (x0, y), .6, IF.MENTHE, origin=(-.5, .5), wordwrap=50)
        y -= .0145 * (e.text.count('\n') + 1) + .008
    nouv = b.get('premieres') or []
    if nouv and y > -.4:
        t = 'Premières fois : %d  (%s)' % (len(nouv), ', '.join(nouv[:3]) + ('...' if len(nouv) > 3 else ''))
        IF._txt(root, t, (x0, y), .58, IF.LILAS, origin=(-.5, .5), wordwrap=52)
    # --- au milieu : la pellicule
    photos = choisir_photos(b)
    dossier = garder_souvenirs(b, photos)
    IF._txt(root, 'LA PELLICULE', (-.27, .3), .8, IF.JAUNE, font=IF.F_ETIQ)
    if not photos:
        IF._txt(root, "Pellicule vide. Aucune photo... ou alors tu les as toutes effacées.", (.02, .1), .66,
                IF.LILAS, origin=(0, 0), wordwrap=34)
    W, H = .265, .149
    for i, (tex, lab, a_toi, m) in enumerate(photos):
        cx = -.27 + W / 2 + (i % 2) * (W + .025)
        cy = .27 - H / 2 - (i // 2) * (H + .042)
        IF._quad(root, (cx + .005, cy - .006), (W + .012, H + .012), IF.ENCRE, R=.006, z=.01)
        IF._quad(root, (cx, cy), (W + .012, H + .012), IF.CREME, R=.006, z=.008)
        from ursina import Texture as UTex
        Entity(parent=root, model='quad', texture=UTex(tex), scale=(W, H), position=(cx, cy, .004))
        cap = ('Ta photo' if a_toi else lab) + '  ·  ' + NU.heure_longue(m)
        IF._txt(root, cap if len(cap) < 44 else cap[:42] + '...', (cx - W / 2, cy - H / 2 - .016), .5,
                IF.LILAS if not a_toi else IF.MENTHE)
    if photos:
        IF._txt(root, "Des photos que tu ne te rappelles pas avoir prises." + (
            "  (gardées dans le dossier « souvenirs »)" if dossier else ''), (.02, -.335), .52, IF.LILAS,
            origin=(0, 0), wordwrap=60)
    # --- à droite : les messages
    xm = .33
    IF._txt(root, 'MESSAGES', (xm, .3), .8, IF.JAUNE, font=IF.F_ETIQ)
    IF.carte(root, (.585, -.02), (.51, .6), color.hex('#101317'), None, R=.02, alpha=.95)
    y = .245
    for qui, txt in messages(b):
        lignes = len(_couper(txt, 40))
        h = lignes * .0158 + .006
        if y - .018 - h < -.31:
            break
        IF._txt(root, qui, (xm + .02, y), .58, IF.JAUNE if qui in ('Maman', 'Papa') else IF.LILAS)
        IF._txt(root, txt, (xm + .03, y - .022), .6, IF.CREME, origin=(-.5, .5), wordwrap=40)
        IF._quad(root, (xm + .25, y - .02 - h / 2), (.48, h + .014), IF.NUIT3, R=.012, z=.002)
        y -= h + .052
    # --- boutons
    IF._btn(root, 'Soirée suivante', (-.13, -.405), (.34, .062), suivante, tsize=1.0, style='primaire')
    IF._btn(root, 'Quitter', (.17, -.405), (.2, .062), quitter, tsize=1.0)
    return root


def _couper(txt, n):
    """les lignes qu'aura un texte coupé à n caractères (comme le wordwrap d'Ursina)."""
    lignes, cur = [], ''
    for mot in txt.split(' '):
        if cur and len(cur) + 1 + len(mot) > n:
            lignes.append(cur)
            cur = mot
        else:
            cur = (cur + ' ' + mot) if cur else mot
    return lignes + ([cur] if cur else [])


def suivante():
    G.recommencer(suite=True)


def quitter():
    G.quitter()


def fermer():
    if ETAT['root'] is not None:
        destroy(ETAT['root'])
        ETAT['root'] = None
