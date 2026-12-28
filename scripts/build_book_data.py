#!/usr/bin/env python3
"""
Builds a clean, verified, structured JSON representation of:
  Rites et cérémonies de l'Église arménienne (Venise, 1876)
  P. Jacques Dr. Issaverdenz

Combines:
- OCR scans in l0082498262/ (printed pp. 5-53, 56-57, 60-167)
- Verbatim transcriptions of the 4 pages missing from OCR (printed pp. 54-55, 58-59; PDF pp. 57-58, 61-62)
- Verified reconstructions of complex pages (Ch. VI vestments with 10 engravings,
  Ch. VIII conditions list, Ch. XX Armenian calendar table, Ch. XXIII-XXIV canonical lists)
- All footnotes extracted cleanly (including multi-page footnotes pp. 44->45) and numbered
  continuously per chapter with verified 1-to-1 inline call anchors.
- French typography normalization (œ, ’, «\u00A0…\u00A0», \u00A0 before : ; ! ?, em-dashes,
  liturgical crosses ✠, italics on Armenian/Greek/Latin terms) while preserving 1876 spelling.
"""

import glob
import json
import os
import re
from collections import defaultdict

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
SCAN_DIR = os.path.join(WORKSPACE_DIR, "l0082498262")
OUTPUT_JSON = os.path.join(WORKSPACE_DIR, "book_structured.json")

NBSP = "\u00A0"

# ---------------------------------------------------------------------------
# Verbatim transcriptions of pages missing from OCR (54, 55, 58, 59)
# AND OCR-garbled liturgy pages (52, 53) verified directly from the PDF
# ---------------------------------------------------------------------------
MISSING_PAGES_TEXT = {
    # Printed p. 52 (PDF p. 55) — exact transcription fixing stacked OCR speakers
    52: [
        "__DIALOGUE__Seul Saint, seul Seigneur Jésus-Christ dans la gloire de Dieu le Père. Ainsi soit-il.",
        "__BR__",
        "__INLINE_SPK__Diacre.|Bénissez, Père.",
        "__INLINE_SPK__Prêtre.|Béni soit le Père saint, vrai Dieu.",
        "__INLINE_SPK__Clercs.|Amen.",
        "__INLINE_SPK__Diacre.|Bénissez, Père.",
        "__INLINE_SPK__Prêtre.|Béni soit le Fils saint, vrai Dieu.",
        "__INLINE_SPK__Clercs.|Amen.",
        "__INLINE_SPK__Diacre.|Bénissez, Père.",
        "__INLINE_SPK__Prêtre.|Béni soit l’Esprit-Saint, vrai Dieu.",
        "__INLINE_SPK__Clercs.|Amen.",
        "__INLINE_SPK__Diacre.|Bénissez, Père.",
        "__BR__",
        "Et le prêtre élevant le calice dit :",
        "__BR__",
        "__DIALOGUE__Bénédiction et gloire au Père, et au Fils, et à l’Esprit-Saint, maintenant et dans les siècles des siècles.",
        "__BR__",
        "__INLINE_SPK__Clercs.|Amen. Père saint, Fils saint, Esprit-Saint ; bénédiction au Père, et au Fils, et à l’Esprit-Saint, maintenant, et dans les siècles des siècles.",
        "__BR__",
        "Pendant que les clercs chantent, le célébrant récite des prières à voix basse ; et ensuite invité par le diacre à donner la bénédiction, il prend le saint Sacrement ; tenant d’une main la sainte hostie, de l’autre le saint calice, et se tournant vers le peuple il fait le signe de la croix et dit à haute voix :",
        "__BR__",
        "__DIALOGUE__Goûtons saintement au saint, saint et précieux corps et sang de notre Seigneur et Rédempteur",
    ],
    # Printed p. 53 (PDF p. 56) — exact transcription with 6th cross ✠ and Alleluja verses
    53: [
        "__JOIN__Jésus-Christ, qui descendu du ciel, est distribué parmi nous ; il est la vie, ✠ l’espérance de la résurrection, l’expiation et le pardon des péchés. Psalmodiez au Seigneur notre Dieu, psalmodiez à notre roi immortel assis sur le trône que portent les Chérubins.",
        "__BR__",
        "Tous se prosternent humblement et adorent le très-saint Sacrement, et le diacre ajoute immédiatement :",
        "__BR__",
        "__DIALOGUE__Psalmodiez, ô clercs, au Seigneur notre Dieu, du ton le plus suave dites des cantiques spirituels, parce qu’à lui conviennent les psaumes et les bénédictions, l’*alleluja* et les cantiques spirituels. Dites, ô ministres, des psaumes dans votre chant, et bénissez le Seigneur dans les cieux.",
        "__BR__",
        "Et le chœur en même temps répondant à l’invitation du diacre, chante d’un ton suave :",
        "__BR__",
        "__VERSE__— Le Christ immolé est distribué parmi nous. *Alleluja.*",
        "__VERSE__Il nous donne son corps en nourriture, et il répand son divin sang sur nous. *Alleluja.*",
        "__VERSE__Approchez-vous du Seigneur et remplissez-vous de sa lumière. *Alleluja.*",
        "__VERSE__Goûtez et voyez combien le Seigneur est doux. *Alleluja.*",
        "__VERSE__Bénissez le Seigneur dans les cieux. *Alleluja.*",
        "__VERSE__Bénissez-le sur les hauteurs. *Alleluja.*",
        "__VERSE__Bénissez-le, tous les Anges de sa cour. *Alleluja.*",
        "__VERSE__Bénissez-le, toutes ses Vertus. *Alleluja.*",
    ],
    # Printed p. 54 (PDF p. 57)
    54: [
        "__H2_ID__sec_c06_communion|La Communion",
        "Quand les clercs commencent à chanter le dernier cantique, on tire le petit rideau, et le célébrant divisant au-dessus du calice la sainte hostie en quatre parties, en plonge trois dans le calice, et tenant la quatrième dans la main, récite quelques prières à voix basse et à la fin dit :",
        "__BR__",
        "— Je crois fermement en la très-sainte Trinité : Père, Fils et Esprit-Saint.",
        "__BR__",
        "Et ce disant, il se communie avec cette partie qu’il tient dans la main, en ajoutant à l’action ces paroles :",
        "__BR__",
        "— Je goûte avec foi ton Corps saint et vivificateur, ô mon Dieu, Jésus-Christ, pour la rémission de mes péchés.",
        "__BR__",
        "Ensuite il boit une partie du calice en disant :",
        "__BR__",
        "— Je bois avec foi ton Sang vivificateur, ô Jésus mon Dieu, pour la rémission de mes péchés.",
        "__BR__",
        "Puis il fait le signe de la croix sur sa bouche et continue de dire :",
        "__BR__",
        "— Que votre Corps incorruptible soit pour moi ✠ une source de vie ; et votre sacré Sang une source de propitiation et de rémission de mes péchés.",
        "__BR__",
        "__CONT__Il divise ensuite en particules le reste de la sainte",
    ],
    # Printed p. 55 (PDF p. 58)
    55: [
        "__JOIN__Hostie dans le calice, et le petit rideau étant ouvert, il se tourne vers le peuple en tenant le saint Sacrement, pendant que le diacre dit à haute voix :",
        "__BR__",
        "— Approchez-vous avec crainte et avec foi, et communiez saintement.",
        "__BR__",
        "Les clercs répondent :",
        "__BR__",
        "— Notre Dieu, notre Seigneur nous est apparu. Béni soit celui qui est venu au nom du Seigneur.",
        "__H2_ID__sec_c06_communion_peuple|Communion du Peuple",
        "Le clergé, ainsi que ceux du peuple qui sont préparés pour la Communion, s’avancent à l’entrée du Sanctuaire. Le célébrant vient vers eux et prenant de petites particules du calice qui sont déjà baignées du sang sacré, il les dépose sur la langue des fidèles.",
        "__BR__",
        "Quant aux diacres, il les place sur la paume de leur main, selon le rite des chrétiens des premiers siècles.",
        "__BR__",
        "Pour les prêtres, s’il y en a quelques-uns pour se communier, ils prennent eux-mêmes avec leurs propres mains du calice des particules, et boivent aussi quelque peu du précieux Sang.",
        "__BR__",
        "Pendant la communion du peuple le chœur chante une hymne très-belle qui commence par ces mots :",
        "__BR__",
        "__CONT__« O Eglise, mère de la foi, asile de noces sacrées,",
    ],
    # Printed p. 58 (PDF p. 61)
    58: [
        "Le célébrant en faisant le signe de la croix sur le peuple dit :",
        "__BR__",
        "— Soyez bénis ✠ par la grâce de l’Esprit-Saint ; allez en paix, et que le Seigneur soit avec vous tous ! Amen.",
        "__H2_ID__sec_c06_pain_benit|Distribution du pain bénit",
        "C’est ainsi que finit la liturgie. On passe alors à la distribution du pain bénit que nous avons mentionné plus haut, usage qui est commun dans toutes les églises d’Orient.",
        "__BR__",
        "Ce pain est aussi préparé par le prêtre officiant, comme nous avons dit plus haut, avec l’hostie pour la sainte Eucharistie. Et quand, au commencement de la messe, le célébrant s’approche de la niche à droite de l’autel où est placé le calice, pour préparer le pain et le vin qui doivent être consacrés, le diacre lui présente dans un plateau d’argent les hosties qu’il bénit et il en prend une pour la consacrer ; les autres, il les laisse dans le plateau d’argent pour être distribuées au peuple.",
        "__BR__",
        "L’origine de cet usage est très-ancien.",
        "__BR__",
        "__CONT__Dans les premiers siècles, lorsque la ferveur du christianisme était dans toute sa force, toute la congrégation présente à la cérémonie sainte, participait au saint Sacrement en recevant la communion, et c’était seulement aux catéchumènes qu’on distri-",
    ],
    # Printed p. 59 (PDF p. 62)
    59: [
        "__JOIN__buait un morceau de pain bénit, comme pour les préparer à la sainte communion. Mais dans les siècles suivants, la ferveur des fidèles diminuant continuellement, très-rares étaient ceux qui méritaient de participer à la sainte communion. De sorte que l’Eglise, pour conserver le souvenir d’un usage aussi pieux, commença à distribuer le pain bénit à toute la congrégation présente, entendant exprimer par cet acte son désir de faire participer spirituellement à la cérémonie sainte tout le peuple présent.",
    ],
}

# ---------------------------------------------------------------------------
# Chapter metadata (24 chapters, exact titles & original 1876 arguments)
# ---------------------------------------------------------------------------
CHAPTER_META = {
    1: {
        "roman": "I",
        "part_title": "LES RITES SACRÉS DES ARMÉNIENS",
        "title": "Le Rituel de l’Église arménienne",
        "argument": None,
        "start_page": 5,
        "end_page": 7,
    },
    2: {
        "roman": "II",
        "title": "Églises",
        "argument": "Le Sanctuaire. — La Sacristie. — L’usage des rideaux devant l’autel. — La Niche pour les offrandes. — Objets qu’on place sur l’autel. — Note : Respect des Arméniens envers les Saints et les reliques. — Église, Chœur et Nef.",
        "start_page": 8,
        "end_page": 13,
    },
    3: {
        "roman": "III",
        "title": "Administration du saint Sacrement de Baptême selon le rite arménien",
        "argument": "Cérémonies au porche de l’Église. — Entrée dans l’Église. — Bénédiction de l’eau. — Respect des Arméniens pour le saint chrême. — L’acte du Baptême.",
        "start_page": 14,
        "end_page": 22,
    },
    4: {
        "roman": "IV",
        "title": "Le saint Sacrement de la Confirmation",
        "argument": "Acte réel de la Confirmation. — Conclusion de la Confirmation. — Communion des enfants nouvellement baptisés. — Cérémonie du quarantième jour après le baptême de l’enfant.",
        "start_page": 23,
        "end_page": 27,
    },
    5: {
        "roman": "V",
        "title": "Le saint Sacrement de Pénitence",
        "argument": "Acte de Confession du Pénitent. — Formule de l’absolution. — Temps de confession dans l’année.",
        "start_page": 28,
        "end_page": 31,
    },
    6: {
        "roman": "VI",
        "title": "Le saint Sacrement de la Communion et Liturgie de l’Église arménienne",
        "argument": "Liturgie. — Usages et règles que l’officiant est obligé d’observer dans la célébration de la messe. — Jours destinés à la célébration de la messe. — Discipline concernant le prêtre célébrant. — Préparation de l’hostie pour la sainte Eucharistie. — Pain bénit pour être distribué à la fin de la messe.",
        "start_page": 32,
        "end_page": 59,
    },
    7: {
        "roman": "VII",
        "title": "Le saint Sacrement de l’Extrême-Onction",
        "argument": None,
        "start_page": 60,
        "end_page": 63,
    },
    8: {
        "roman": "VIII",
        "title": "Le Sacrement du Sacerdoce ou les Ordres sacrés",
        "argument": "Cérémonie du jour qui précède celui de l’ordination. — Promotion aux ordres.",
        "start_page": 64,
        "end_page": 72,
    },
    9: {
        "roman": "IX",
        "title": "Promotion aux Ordres majeurs",
        "argument": "Cinquième ordre : Sous-Diaconat. — Sixième ordre : Le Diaconat.",
        "start_page": 73,
        "end_page": 80,
    },
    10: {
        "roman": "X",
        "title": "Le Sacerdoce",
        "argument": "Septième ordre. — Cérémonie de l’ordination.",
        "start_page": 81,
        "end_page": 89,
    },
    11: {
        "roman": "XI",
        "title": "Consécration de l’Évêque",
        "argument": "Examen des évêques proposés. — Examen fait par le Pontife au candidat à l’épiscopat.",
        "start_page": 90,
        "end_page": 93,
    },
    12: {
        "roman": "XII",
        "title": "Cérémonie de la Consécration de l’Évêque",
        "argument": "Introduction à la cérémonie. — Les figures symboliques. — Respects envers le Pontife. — Présentation du candidat. — Interrogations faites au candidat. — La Promotion. — L’Onction.",
        "start_page": 94,
        "end_page": 108,
    },
    13: {
        "roman": "XIII",
        "title": "Consécration du Catholicos ou grand Pontife des Arméniens",
        "argument": None,
        "start_page": 109,
        "end_page": 112,
    },
    14: {
        "roman": "XIV",
        "title": "De l’ordre des Vartabieds ou Docteurs en théologie",
        "argument": "Division de l’ordre. — Devoirs de l’ordre des Vartabieds.",
        "start_page": 113,
        "end_page": 115,
    },
    15: {
        "roman": "XV",
        "title": "Le Sacrement de Mariage",
        "argument": "Pratiques exercées dans les négociations pour le mariage. — La célébration du mariage. — Cérémonie qu’on fait dans la maison de l’époux. — Cérémonie du huitième jour du mariage. — Cérémonie du mariage des veufs. — Jours dans lesquels le mariage est célébré.",
        "start_page": 116,
        "end_page": 126,
    },
    16: {
        "roman": "XVI",
        "title": "Moralité des Arméniens et leurs sentiments religieux",
        "argument": "Sentiments politiques des Arméniens. — Dévotion religieuse. — Devoirs du clergé à l’égard de son ministère. — Taxe pour la messe. — Jeûne des prêtres pendant leur ministère. — Conservation du très-saint Sacrement de l’Eucharistie. — Reliques, intercession des Saints.",
        "start_page": 127,
        "end_page": 132,
    },
    17: {
        "roman": "XVII",
        "title": "Jeûnes des Arméniens",
        "argument": "Division des jeûnes : Bahk, Dzuòm et Navagadik. — Abstinence pendant le carême. — Abstinences en d’autres jours de l’année.",
        "start_page": 133,
        "end_page": 135,
    },
    18: {
        "roman": "XVIII",
        "title": "Cérémonies funéraires des personnes de condition laïque",
        "argument": "Cérémonies dans l’église. — Cérémonies dans le cimetière. — Pieux usages de la famille du défunt.",
        "start_page": 136,
        "end_page": 139,
    },
    19: {
        "roman": "XIX",
        "title": "Funérailles des personnes ecclésiastiques",
        "argument": "Cérémonies préparatoires. — Cérémonies dans la maison du défunt. — Habillement du corps. — Accompagnement du corps à l’Église. — Cérémonies dans l’Église. — Onction du cadavre. — Les adieux. — Cérémonies dans le vestibule de l’Église. — Au cimetière.",
        "start_page": 140,
        "end_page": 145,
    },
    20: {
        "roman": "XX",
        "title": "Le Calendrier arménien",
        "argument": "Noms des mois arméniens. — Correction du calendrier arménien.",
        "start_page": 146,
        "end_page": 148,
    },
    21: {
        "roman": "XXI",
        "title": "Fêtes de l’Église arménienne",
        "argument": "Fêtes célébrées le jour qu’elles arrivent. — Autres fêtes. — Distribution des fêtes des Saints.",
        "start_page": 149,
        "end_page": 152,
    },
    22: {
        "roman": "XXII",
        "title": "La Bible arménienne",
        "argument": "St. Isaac entreprend la traduction de la Bible. — Élèves envoyés à Constantinople. — Mission de St. Mesrob et le manuscrit grec de la Bible. — Mérite de la traduction arménienne. — Collaborateurs dans la traduction de la Bible en arménien. — Éditions de la Bible.",
        "start_page": 153,
        "end_page": 159,
    },
    23: {
        "roman": "XXIII",
        "title": "Livres canoniques",
        "argument": None,
        "start_page": 160,
        "end_page": 165,
    },
    24: {
        "roman": "XXIV",
        "title": "Témoignage de Sergius-le-Gracieux",
        "argument": None,
        "start_page": 166,
        "end_page": 167,
    },
}

# ---------------------------------------------------------------------------
# Verified footnotes for the entire book (chapter_num -> list of dicts)
# Each footnote: {anchor_regex, text, note_key}
# ---------------------------------------------------------------------------
FOOTNOTES_BY_CHAPTER = {
    2: [
        {
            "anchor": r"prêtre et diacres\s*¹?\.",
            "insert_before": ".",
            "text": "Pendant le carême ce rideau voile l’autel pour quarante jours consécutifs, et alors le service s’accomplit derrière le rideau. Cela symbolise l’expulsion de nos premiers parents du Paradis terrestre.",
        },
        {
            "anchor": r"Vertanés, l’an 340\s*¹?\.",
            "insert_before": ".",
            "text": "Canon 8ᵉ. — L’autel doit être pourvu d’un rideau ; de même un rideau doit être tiré devant le Sanctuaire, où les seuls ministres officiants doivent entrer ; les autres ministres présents doivent prendre place en dehors du Sanctuaire chacun selon son rang. *Hist. Eccl.*, p. 46.",
        },
        {
            "anchor": r"dévotion du peuple\s*¹?\.",
            "insert_before": ".",
            "text": "Et ici il faut noter la dévotion que les Arméniens ont pour les saints dont ils invoquent constamment l’intercession. En premier lieu c’est la Madone ; la dévotion des Arméniens à la mère de Dieu est telle, qu’il n’y a pas de service de l’Église, ni presque de prière, dans laquelle son intercession ne soit sollicitée. Puis viennent St. Jean-Baptiste, St. Etienne Protomartyr, St. Grégoire l’Illuminateur, St. Sergius, et plusieurs autres saints de l’Église arménienne, ainsi que de celle des Grecs. Les reliques des saints sont hautement honorées, et le peuple par dévotion les porte sur la poitrine. En outre, des pèlerinages fréquents se font aux tombeaux et aux sanctuaires où les restes des bienheureux sont déposés ; ils sont ardemment invoqués par la foi des fidèles, et il n’est pas rare que ces actes de piété opèrent des guérisons miraculeuses.",
        },
        {
            "anchor": r"est une terre sainte\s*\.?\s*¹?\s*»",
            "insert_before": "»",
            "text": "Exode III, 5.",
        },
    ],
    3: [
        {
            "anchor": r"sorti de ses entrailles\s*¹?\.",
            "insert_before": ".",
            "text": "Ps. XXII, 10.",
        },
        {
            "anchor": r"traite du baptême\s*¹?\s*;",
            "insert_before": ";",
            "text": "Ch. XXVIII, 16-20.",
        },
        {
            "anchor": r"tirées des prophéties\s*¹?\s*et",
            "insert_before": " et",
            "text": "Isaïe, 55, 1. — Ézéchiel, 36, 25.",
        },
        {
            "anchor": r"aux Galates\s*2?\s*;",
            "insert_before": ";",
            "text": "Ch. 3, v. 23.",
        },
        {
            "anchor": r"selon St\.\s*Jean\s*3?\.",
            "insert_before": ".",
            "text": "Ch. 3, v. 1-8.",
        },
        {
            "anchor": r"selon St\.\s*Matthieu\s*¹?, qui relate",
            "insert_before": ", qui relate",
            "text": "Ch. III, 13-17.",
        },
    ],
    4: [
        {
            "anchor": r"la cérémonie finit\s*1?\.",
            "insert_before": ".",
            "text": "Voici comment on administre la sainte Communion aux enfants nouvellement baptisés. On administre ordinairement le baptême pendant le service de la sainte messe. En conséquence l’enfant est porté à l’autel au moment où le célébrant communie ; celui-ci trempant son doigt dans le saint calice, le met dans la bouche de l’enfant en disant : « Plénitude du Saint-Esprit. » Cependant si la cérémonie du baptême est exécutée à un moment où l’on ne célèbre point de messe, le prêtre, après avoir porté l’enfant à l’autel, prend une parcelle des saintes Espèces conservées dans le Tabernacle, et en signe en forme de croix la bouche de l’enfant, en disant les mêmes paroles. Après quoi il replace la sainte Parcelle à sa place. Les Arméniens appellent cette cérémonie : « Communion par les lèvres. »",
        },
    ],
    6: [
        {
            "anchor": r"attaché à la ceinture\s*¹?\.",
            "insert_before": ".",
            "text": "Cet ornement pontifical semble être l’emblème du linge que Notre-Seigneur mit autour de lui, lorsqu’il lava les pieds de ses disciples : voulant ainsi signifier que celui qui est grand par sa dignité ne doit pas oublier qu’il est le serviteur de tous. C’est un ornement commun dans toutes les églises d’Orient.",
        },
        {
            "anchor": r"trouvée très-agréable[’'¹]?\s*\.",
            "insert_before": ".",
            "text": "La musique de la liturgie arménienne, mise en notes européennes, a été publiée par la Congrégation des Mekhitharistes de St. Lazare, Venise.",
        },
        {
            "anchor": r"psaume 42ᵉ\s*1?\s*\.",
            "insert_before": ".",
            "text": "Cette partie préparatoire de la Liturgie arménienne, telle qu’elle est en usage à présent dans l’église arménienne, a été introduite, à ce qu’il paraît, après le douzième siècle, de la Liturgie latine. Car St. Nersès de Lampron, un saint du douzième siècle, nous ayant laissé son ouvrage précieux intitulé : *Commentaires de la Liturgie arménienne*, qu’il a écrit après beaucoup de recherches, ne fait pas même mention de cette partie du commencement. Sa liturgie commence comme il suit : « Quand le célébrant doit célébrer la sainte messe, il entre, en compagnie de ses diacres, dans la sacristie, et ces derniers s’étant revêtus de leurs habits, le célébrant commence à réciter alternativement avec eux le psaume : *Seigneur, souvenez-vous de David*, et ensuite les autres prières préparatoires ; celles-ci finies, il commence à revêtir ses propres ornements sacerdotaux, en disant pour chacun des prières symboliques adaptées. Si le célébrant est évêque, il s’approche de l’autel, se met à genoux et récite les deux prières adressées au Saint-Esprit. Mais s’il n’est que prêtre, il s’avance immédiatement à l’autel, prend l’hostie — qui n’est que du pain — des mains du diacre, et la dépose sur la patène en disant : *Commémoraison de notre Seigneur Jésus-Christ.* Puis prenant le vin, il en verse dans le calice en forme de croix et dit : *En mémoire de l’Incarnation salutaire du Seigneur notre Dieu et Rédempteur Jésus-Christ.* Ensuite il récite sur les oblations une prière de St. Jean-Chrysostôme, à la fin de laquelle il couvre le calice, prend l’encensoir, encense l’autel et les oblations, et ensuite descend dans l’église, encense le peuple, et de nouveau remonte à l’autel, lorsque le diacre dit… » etc. Le reste, avec quelque différence, se poursuit comme dans la liturgie en usage.",
        },
        {
            "anchor": r"mention, est fermé\s*¹?",
            "insert_after": "mention, est fermé",
            "text": "Si le célébrant est évêque, avant de fermer le rideau, il s’agenouille devant l’autel avec ses diacres, dont deux passent derrière lui et lui soulèvent la mitre, et en même temps il récite à voix basse deux belles prières en l’honneur de l’Esprit-Saint, consommateur des saints mystères. L’auteur de ces deux prières est le célèbre docteur St. Grégoire Naregatzi, du dixième siècle.",
        },
        {
            "anchor": r"dans le calice\s*2?\s+en récitant",
            "insert_before": " en récitant",
            "text": "Les Arméniens catholiques romains, suivant le rite latin, ajoutent au vin dans le calice quelques gouttes d’eau.",
        },
        {
            "anchor": r"saint et immortel\s*¹?,",
            "insert_before": ",",
            "text": "Le *Trisagion* est adressé par l’Église arménienne à Jésus-Christ, l’auteur divin des Évangiles. C’est pourquoi les Arméniens, à ce point, et selon la fête du jour, ajoutent : *vous qui avez été crucifié pour nous* ; ou bien : *qui êtes ressuscité des morts, ayez pitié de nous* ; ou : *qui êtes monté avec gloire aux cieux vers le Père, ayez pitié de nous* ; ou : *qui êtes venu et qui reviendrez*, etc. Il est donc évident, par ces mêmes additions, que ce n’est pas à la Sainte-Trinité que le Trisagion est adressé, et c’est par suite de l’ignorance de leurs adversaires qu’ils ont été accusés d’hérésie, comme si par ces additions ils entendaient que la Très-sainte Trinité fût morte et ressuscitée. Par conséquent les Arméniens catholiques se conformant à un ordre de Rome pour éloigner tout scandale et tout ennui, supprimèrent ces dernières additions et chantent le Trisagion comme nous l’avons exposé plus haut.",
        },
        {
            "anchor": r"qui jusque[- ]là tenait sa tête couverte",
            "insert_after": "couronne sacerdotale,",
            "text": "S’il est évêque, en cet instant on tire le grand rideau, et il se dépouille de tous les vêtements d’honneur, tels que le pallium, la mitre, la croix, la bague ; et ensuite on ouvre de nouveau le rideau, et l’évêque se présente au peuple avec l’extérieur d’un simple prêtre.",
        },
        {
            "anchor": r"et pardon des péchés\s*¹?\.",
            "insert_before": ".",
            "text": "À l’égard de la transsubstantiation la croyance de l’Église arménienne est la même que celle des Églises latine et grecque. Elle croit qu’en vertu de ces paroles, prononcées par le prêtre célébrant, le pain est changé dans le vrai corps de notre Seigneur, et le vin en son vrai sang.",
        },
        {
            "anchor": r"selon Saint-Jean[’'¹]?,\s*ch\.\s*1,\s*jusqu’au v\.\s*18\.",
            "insert_before": ".",
            "text": "Cette partie de la conclusion de la messe est une autre addition prise de la liturgie latine et introduite après le douzième siècle. Avant cette époque la messe arménienne terminait ici avec le premier verset du 34ᵉ psaume que les clercs chantent : *Je bénirai en tout temps le Seigneur*, etc.",
        },
    ],
    7: [
        {
            "anchor": r"de ce Sacrement\s*¹?\.",
            "insert_before": ".",
            "text": "Ch. V, 14-20.",
        },
        {
            "anchor": r"avec de l’huile\s*2?\.?",
            "insert_before": ".",
            "text": "St. Marc, VI, 7-13.",
        },
    ],
    9: [
        {
            "anchor": r"prophétie d’Isaïe\s*¹?,",
            "insert_before": ",",
            "text": "Ch. VI, 1-10.",
        },
        {
            "anchor": r"épître aux Hébreux\s*2?,",
            "insert_before": ",",
            "text": "Ch. II, 14-18.",
        },
        {
            "anchor": r"selon St\.\s*Marc\s*3?\.",
            "insert_before": ".",
            "text": "Ch. X, 13-16.",
        },
    ],
    10: [
        {
            "anchor": r"prises des prophéties\s*¹?,",
            "insert_before": ",",
            "text": "Ézéch. 33, 7-9 ; — Mal. 2, 5-7 ; Isaïe 61, 1-6.",
        },
        {
            "anchor": r"des épîtres\s*2?",
            "insert_after": "des épîtres",
            "text": "1ʳᵉ St. Pierre 5, 1-4 ; — I Timothée 1, 11-17.",
        },
        {
            "anchor": r"et des évangiles\s*3?,",
            "insert_before": ",",
            "text": "Luc 4, 14-22 (imprimé 14-12 dans l’édition de 1876).",
        },
        {
            "anchor": r"jusqu’au coude\s*4?\s*;",
            "insert_before": ";",
            "text": "Voir figures au chapitre VI (pages 37 et suivantes de l’édition originale).",
        },
    ],
    13: [
        {
            "anchor": r"maison de Torgome\s*1?,",
            "insert_before": ",",
            "text": "Les Arméniens sont aussi désignés sous la dénomination de Fils de Torgome.",
        },
        {
            "anchor": r"lecture des épîtres\s*1?",
            "insert_after": "lecture des épîtres",
            "text": "1ʳᵉ St. Pierre, V, 1-11.",
        },
        {
            "anchor": r"et d’une autre des évangiles\s*2?\.",
            "insert_before": ".",
            "text": "St. Jean XXI, 15-19.",
        },
    ],
    15: [
        {
            "anchor": r"ce que Dieu a joint\s*¹?\.",
            "insert_before": ".",
            "text": "Matt. 19, 6.",
        },
        {
            "anchor": r"de l’aurore\s*¹?\s*\.",
            "insert_before": ".",
            "text": "Ps. XLVI, 5.",
        },
    ],
    17: [
        {
            "anchor": r"célébration de la messe\s*¹?,",
            "insert_before": ",",
            "text": "Selon l’usage national, la veille de Noël et de Pâques, on chante la messe après les Vêpres ; c’est-à-dire de cinq à sept heures du soir, le célébrant étant à jeun depuis vingt-quatre heures.",
        },
    ],
    18: [
        {
            "anchor": r"espèce de gâteau\s*¹?,",
            "insert_before": ",",
            "text": "Usage très-commun parmi les Grecs.",
        },
    ],
    24: [
        {
            "anchor": r"par les Pères arméniens\s*¹?\s*\.",
            "insert_before": ".",
            "text": "Les Pères de l’Église arménienne par Esdras entendent les trois livres canoniques y compris Néhémie.",
        },
    ],
}

# ---------------------------------------------------------------------------
# Direct OCR text replacements (exact 1876 fidelity, fixing OCR typos)
# ---------------------------------------------------------------------------
EXACT_REPLACEMENTS = [
    ("service .divin", "service divin"),
    ("Machedo!z", "Machedotz"),
    ("trés-beau", "très-beau"),
    ("trésbeau", "très-beau"),
    (" 21717-23", ""),
    ("21717-23 ", ""),
    ("21717-23", ""),
    ("consćcutifs", "consécutifs"),
    ("consć-", "consé-"),
    ("communić", "communié"),
    ("sacerdo!aux", "sacerdotaux"),
    ("mystėres", "mystères"),
    ("mystė-", "mysté-"),
    ("évêqne", "évêque"),
    ("c'est-àdire", "c’est-à-dire"),
    ("c'est- à-dire", "c’est-à-dire"),
    ("réél", "réel"),
    ("tantòt", "tantôt"),
    ("sá patrie", "sa patrie"),
    ("ò vous", "ô vous"),
    ("´bénite", "bénite"),
    ("´gie", "gie"),
    ("´arménienne", "arménienne"),
    ("libérafité", "libéralité"),
    ("libéra-fité", "libéralité"),
    ("Seigncur", "Seigneur"),
    ("pasoublier", "pas oublier"),
    ("de 1 Eglise", "de l’Église"),
    ("de 1'Eglise", "de l’Église"),
    ("de 1'Église", "de l’Église"),
    ("parcequ'à", "parce qu’à"),
    ("parcequ’à", "parce qu’à"),
    ("doit dans le saint calice", "doigt dans le saint calice"),
    ("au- tres", "autres"),
    ("en- fant", "enfant"),
    ("d' hémicycle", "d’hémicycle"),
    ("parderrière", "par-derrière"),
    ("trés-touchante", "très-touchante"),
    ("appar-tient", "appartient"),
    ("au-tel", "autel"),
    ("au-tres", "autres"),
    ("disci-pline", "discipline"),
    ("doci-lité", "docilité"),
    ("gau-che", "gauche"),
    ("par-mi", "parmi"),
    ("par-vient", "parvient"),
    ("partici-pation", "participation"),
    ("princi-paux", "principaux"),
    ("psau-mes", "psaumes"),
    ("psau-me", "psaume"),
    ("renon-cer", "renoncer"),
    ("c'està-dire", "c’est-à-dire"),
    ("c’està-dire", "c’est-à-dire"),
    ("està-dire", "est-à-dire"),
    ("au-alternativement", "alternativement"),
    ("après avoir bénit", "après avoir béni"),
    ("par-devant et parderrière", "par-devant et par-derrière"),
    ("très-saint", "très-saint"),
    ("Dzuòm", "Dzuòm"),
    ("St.Thaddé", "St. Thaddée"),
    ("St-Grégoire", "St. Grégoire"),
    ("St-Basile", "St. Basile"),
    ("St.-Athanase", "St. Athanase"),
    ("St-Jean", "St. Jean"),
    ("ammené", "amené"),
    ("prétre", "prêtre"),
    ("pré- tre", "prêtre"),
    ("fétent", "fêtent"),
    ("romp le jeûne", "rompt le jeûne"),
    ("mêches", "mèches"),
    ("d'où", "d’où"),
    ("d'ou", "d’où"),
    ("aussi tôt", "aussitôt"),
    ("à jeûn", "à jeun"),
    ("jusque là", "jusque-là"),
    ("c'est pourquoi", "c’est pourquoi"),
    ("d'une manière", "d’une manière"),
    ("l'évangile", "l’Évangile"),
    ("l'Evangile", "l’Évangile"),
    ("des Evangiles", "des Évangiles"),
    ("les Evangiles", "les Évangiles"),
    ("l'Eglise", "l’Église"),
    ("d'Eglise", "d’Église"),
    ("l'Ecriture", "l’Écriture"),
    ("Ecriture Sainte", "Écriture Sainte"),
    ("les Ecritures", "les Écritures"),
    ("l'Epître", "l’Épître"),
    ("Epître", "Épître"),
    ("l'Epiphanie", "l’Épiphanie"),
    ("l'Eucharistie", "l’Eucharistie"),
    ("l'Evêque", "l’Évêque"),
    ("d'Elie", "d’Élie"),
    ("l'Ecclésiaste", "l’Ecclésiaste"),
    ("l'Exaltation", "l’Exaltation"),
    ("d'Egypte", "d’Égypte"),
    ("les Egyptiens", "les Égyptiens"),
    ("l'Est", "l’Est"),
    ("l'Orient", "l’Orient"),
    ("l'Occident", "l’Occident"),
    ("Eglise", "Église"),
    ("Eglises", "Églises"),
    ("Evêque", "Évêque"),
    ("évêques", "évêques"),
    ("Epîtres", "Épîtres"),
    ("Ecritures", "Écritures"),
    ("Epiphanie", "Épiphanie"),
    ("Evangile", "Évangile"),
    ("Evangiles", "Évangiles"),
    ("Exode 111, 5", "Exode III, 5"),
    ("Etats", "États"),
    ("Etat", "État"),
    ("Etienne", "Étienne"),
    ("Egypte", "Égypte"),
    ("Ezéchiel", "Ézéchiel"),
    ("Ezechiel", "Ézéchiel"),
    ("Euthag", "Euthag"),
    ("Edition de la Bible", "Édition de la Bible"),
    ("Editions de la Bible", "Éditions de la Bible"),
    ("siéges", "sièges"),
    ("règlementaire", "réglementaire"),
    ("siécles", "siècles"),
    ("cortége", "cortège"),
    ("privilége", "privilège"),
    ("collége", "collège"),
    ("protége", "protège"),
    ("d'àprès", "d’après"),
    ("a près", "après"),
    ("de la main", "de la main"),
    ("en ôtant", "en ôtant"),
    ("un nouveau", "un nouveau"),
    ("de nos", "de nos"),
    ("O mystère", "Ô mystère"),
    ("O Seigneur", "Ô Seigneur"),
    ("O Église", "Ô Église"),
    ("O Eglise", "Ô Église"),
    ("O Père", "Ô Père"),
    ("O Dieu", "Ô Dieu"),
    ("O très-", "Ô très-"),
    ("O Marie", "Ô Marie"),
    ("O Vierge", "Ô Vierge"),
    ("O Christ", "Ô Christ"),
    ("O Jésus", "Ô Jésus"),
    ("O Saint", "Ô Saint"),
    ("O saints", "Ô saints"),
    ("O mes", "Ô mes"),
    ("O vous", "Ô vous"),
    ("132 me", "132ᵉ"),
    ("100 me", "100ᵉ"),
    ("42me", "42ᵉ"),
    ("34me", "34ᵉ"),
    ("32me", "32ᵉ"),
    ("22me", "22ᵉ"),
    ("20me", "20ᵉ"),
    ("18me", "18ᵉ"),
    ("12me", "12ᵉ"),
    ("6me", "6ᵉ"),
    ("8me", "8ᵉ"),
    ("7me", "7ᵉ"),
    ("5me", "5ᵉ"),
    ("4me", "4ᵉ"),
    ("3me", "3ᵉ"),
    ("2me", "2ᵉ"),
    ("1re", "1ʳᵉ"),
    ("1er", "1ᵉʳ"),
    ("xivme", "XIVᵉ"),
    ("XIIme", "XIIᵉ"),
    ("x.me", "Xᵉ"),
    ("XII.me", "XIIᵉ"),
    ("x11.me", "XIIᵉ"),
    ("122me", "122ᵉ"),
    ("puisqu'il", "puisqu’il"),
    ("splendide chambre nuptiale!, etc.", "splendide chambre nuptiale ! » etc."),
    ("etc. -par laquelle", "etc. — par laquelle"),
    ("etc. - par laquelle", "etc. — par laquelle"),
    ("Renonces-tu vraiA laquelle", "Renonces-tu vraiment ?\n\nÀ laquelle"),
    ("t’être un bouclier de salut, avec être capable d’éteindre tous les malin.", "t’être un bouclier de salut, avec lequel tu puisses être capable d’éteindre tous les dards de feu du malin."),
    ("t'être un bouclier de salut, avec être capable d'éteindre tous les malin.", "t’être un bouclier de salut, avec lequel tu puisses être capable d’éteindre tous les dards de feu du malin."),
    ("bénit, ✈", "bénit, ✠"),
    ("ayant pris le calice, il le bénit, rendit grâces", "ayant pris le calice, il le bénit, ✠ rendit grâces"),
    ("Que le Seigneur vous bénisse de Sion", "Que le Seigneur vous bénisse ✠ de Sion"),
    ("de toute celles d'Orient", "de toutes celles d’Orient"),
    ("de toute celles d’Orient", "de toutes celles d’Orient"),
    ("toute celles d’Orient", "toutes celles d’Orient"),
    ("d'avoir", "d’avoir"),
    ("clot la bénédiction", "clôt la bénédiction"),
    ("à present", "à présent"),
    ("au milieu du choeur", "au milieu du chœur"),
    ("dé quelques courtes prières", "de quelques courtes prières"),
    ("EspritSaint", "Esprit-Saint"),
    ("SaintEsprit", "Saint-Esprit"),
    ("JésusChrist", "Jésus-Christ"),
    ("toutpuissant", "tout-puissant"),
    ("trèssaint", "très-saint"),
    ("trèssainte", "très-sainte"),
    ("trèspeu", "très-peu"),
    ("trèslong", "très-long"),
    ("trèsportés", "très-portés"),
    ("sousdiacres", "sous-diacres"),
    ("celuici", "celui-ci"),
    ("sagefemme", "sage-femme"),
    ("JeanBaptiste", "Jean-Baptiste"),
    ("c'est adire", "c’est-à-dire"),
    ("c’esta dire", "c’est-à-dire"),
    ("c'esta-dire", "c’est-à-dire"),
    ("c’esta-dire", "c’est-à-dire"),
    ("encore. plus", "encore plus"),
    ("tout. ému", "tout ému"),
    ("cierge. et", "cierge et"),
    ("hautes. charges", "hautes charges"),
    ("linges. de", "linges de"),
    ("main. droite", "main droite"),
    ("approchant. du", "approchant du"),
    ("ordre. suivant", "ordre suivant"),
    ("dans. leurs", "dans leurs"),
    ("bénédictions. spirituelles", "bénédictions spirituelles"),
    ("relatives. au", "relatives au"),
    ("donne. aussi", "donne aussi"),
    ("mois. arméniens", "mois arméniens"),
    ("autres. nations", "autres nations"),
    ("livres. grecs", "livres grecs"),
    ("temps. après", "temps après"),
    ("l'influencé", "l’influence"),
    ("l’influencé", "l’influence"),
    ("  ", " "),
]

# Ligatures (œ / Œ)
LIGATURE_PATTERNS = [
    (r"\b([Cc])oeur(s?)\b", lambda m: ("Cœ" if m.group(1) == "C" else "cœ") + "ur" + m.group(2)),
    (r"\b([Cc])hoeur(s?)\b", lambda m: ("Chœ" if m.group(1) == "C" else "chœ") + "ur" + m.group(2)),
    (r"\b([Oo])euvre(s?)\b", lambda m: ("Œ" if m.group(1) == "O" else "œ") + "uvre" + m.group(2)),
    (r"\b([Ss])oeur(s?)\b", lambda m: ("Sœ" if m.group(1) == "S" else "sœ") + "ur" + m.group(2)),
    (r"\b([Vv])oeu(x?)\b", lambda m: ("Vœ" if m.group(1) == "V" else "vœ") + "u" + m.group(2)),
    (r"\b([Mm])oeurs\b", lambda m: ("Mœ" if m.group(1) == "M" else "mœ") + "urs"),
]

# Hyphen prefixes to preserve when rejoining end-of-line hyphenated words
KEEP_HYPHEN_PREFIXES = {
    "très", "saint", "sainte", "saints", "saintes", "peut", "sous", "au", "ci",
    "tout", "demi", "non", "vis", "avant", "après", "contre", "entre",
    "quasi", "semi", "auto", "bien", "mal", "haut", "bas", "mi", "nu", "sans",
    "elle", "lui", "eux", "moi", "toi", "nous", "vous", "celui", "celle",
    "ceux", "celles", "quelques", "vingt", "trente", "quarante", "cinquante",
    "soixante", "quatre", "dix", "jusque", "jusqu", "sergius", "jean",
    "jésu", "jésus", "porte", "sage", "grand", "arrière", "arc", "chef",
    "faux", "nord", "sud", "est", "ouest", "extrême", "dame", "père",
}

# Foreign/Armenian/Greek/Latin terms to italicize (applied carefully outside existing *...*)
ITALIC_TERMS = [
    r"Machedotz",
    r"saghavard",
    r"chabigue",
    r"pasban",
    r"ourare",
    r"gonker",
    r"epigonation",
    r"enchirion",
    r"vagas",
    r"chourtchar",
    r"omophoron",
    r"kechotz",
    r"zinzgha",
    r"flabellum",
    r"flabelles",
    r"Daghavar",
    r"Bahk",
    r"Dzuòm",
    r"Navagadik",
    r"Is polà éti Despota",
    r"Agnus Dei",
    r"Alleluja",
    r"Credo",
    r"Pater",
    r"Trisagion",
    r"in-folio",
    r"Hist\. Eccl\.",
]


def normalize_raw_line(line: str) -> str:
    """Basic per-line normalization of scanner artifacts."""
    line = line.replace("\u03a7", "X").replace("\u03c7", "x")  # Greek Chi
    line = line.replace("\u0399", "I").replace("\u03b9", "i")  # Greek Iota
    line = line.replace("\u200b", "")  # zero-width space
    line = line.replace("‘", "'").replace("’", "'").replace("`", "'").replace("´", "")
    line = line.replace("―", "—").replace("–", "—")
    line = line.replace("∙", "").replace("•", "")
    line = line.replace("·", "")
    line = line.replace("<<", "« ").replace(">>", " »")
    line = re.sub(r"\s+", " ", line).strip()
    return line


def polish_french_typography(text: str) -> str:
    """Fix OCR typos, restore 1876 typography, ligatures, quotes, NBSP, italics."""
    # Exact OCR fixes
    for old, new in EXACT_REPLACEMENTS:
        if old in text:
            text = text.replace(old, new)

    # Fix broken hyphenated prefixes like "c’est- à-dire" or "très- sainte"
    text = re.sub(r"-\s+([a-zà-öø-ÿ])", r"-\1", text)

    # Fix stray leading single quote or OCR artifact around apostrophes
    text = text.replace("'", "’")
    text = re.sub(r"([djlmnstDcJLMT])’\s+", r"\1’", text)
    text = re.sub(r"\bqu’\s+", "qu’", text)
    text = re.sub(r"\bjusqu’\s+", "jusqu’", text)
    text = re.sub(r"\blorsqu’\s+", "lorsqu’", text)
    text = re.sub(r"\bpuisqu’\s+", "puisqu’", text)

    # Apply French ligatures
    for pat, repl in LIGATURE_PATTERNS:
        text = re.sub(pat, repl, text)

    # Normalize ordinal suffixes
    text = re.sub(r"(\d+)\s*me\b", r"\1ᵉ", text)
    text = re.sub(r"\b1\s*er\b", "1ᵉʳ", text)
    text = re.sub(r"\b1\s*re\b", "1ʳᵉ", text)

    # Normalize spaces around punctuation (protecting [[FN:...]] tokens)
    fn_tokens = []
    def _save_fn(m):
        fn_tokens.append(m.group(0))
        return f"@@FNTOK{len(fn_tokens)-1}@@"
    text = re.sub(r"\[\[FN:[^\]]+\]\]", _save_fn, text)

    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r"\s+\.", ".", text)
    # Restore NBSP before high punctuation (universal e-reader compatibility)
    text = re.sub(r"\s*([:;!?])", lambda m: NBSP + m.group(1), text)
    # Avoid NBSP inside URL/time/ratio or right after opening tag
    text = re.sub(r"(\d)" + NBSP + r":(\d)", r"\1:\2", text)
    # Fix missing space after punctuation before letters (except decimals/abbrevs)
    text = re.sub(r"([;!?])([A-ZÀ-ÖÉÈÊËÎÏÔÙÛÜ])", r"\1 \2", text)

    for idx_tok, tok in enumerate(fn_tokens):
        text = text.replace(f"@@FNTOK{idx_tok}@@", tok)
    # Fix leading/trailing straight quotes used by OCR for French guillemets
    text = re.sub(r'^"\s*([A-ZÀ-ÖÉÈÊËÎÏÔÙÛÜ])', f'«{NBSP}\\1', text)
    text = re.sub(r'\s+"([A-ZÀ-ÖÉÈÊËÎÏÔÙÛÜ])', f' «{NBSP}\\1', text)
    text = re.sub(r'([\.!\?])\s*"', f'\\1{NBSP}»', text)
    text = re.sub(r'[\u00A0 ]+"', f'{NBSP}»', text)
    text = text.replace('"', f'{NBSP}»')
    # Normalize French guillemets
    text = re.sub(r"«\s*", f"«{NBSP}", text)
    text = re.sub(r"\s*»", f"{NBSP}»", text)
    # Fix leading em-dash spacing (and collapse any double dash like "— -")
    text = re.sub(r"^(?:—\s*)+[-—]\s*", f"—{NBSP}", text)
    text = re.sub(r"^—\s*", f"—{NBSP}", text)
    text = re.sub(r"__SPK__(.*?)__/SPK__\s*(?:—\s*)+[-—]\s*", rf"__SPK__\1__/SPK__ —{NBSP}", text)
    text = re.sub(r"__SPK__(.*?)__/SPK__\s*—\s*", rf"__SPK__\1__/SPK__ —{NBSP}", text)
    text = re.sub(r"\s+—\s+", f" —{NBSP}", text)
    # Collapse stray multiple spaces
    text = re.sub(r"[ ]{2,}", " ", text).strip()

    # Keep known italicized terms marked with *...* (convert later to <em>...</em>)
    # Do not nest inside existing *...*
    def italicize_outside(s: str) -> str:
        # Protect __SPK__...__/SPK__ and [[FN:...]] tokens
        prot = []
        def _save_p(m):
            prot.append(m.group(0))
            return f"@@PRT{len(prot)-1}@@"
        s = re.sub(r"__SPK__.*?__/SPK__|\[\[FN:[^\]]+\]\]", _save_p, s)
        parts = re.split(r"(\*[^*]+\*)", s)
        for i in range(0, len(parts), 2):
            seg = parts[i]
            for term in ITALIC_TERMS:
                seg = re.sub(rf"(?<!\*)\b({term})\b(?!\*)", r"*\1*", seg)
            parts[i] = seg
        s = "".join(parts)
        for idx_p, tok in enumerate(prot):
            s = s.replace(f"@@PRT{idx_p}@@", tok)
        return s

    text = italicize_outside(text)
    return text


def should_keep_hyphen(prev_text: str) -> bool:
    """Decide whether a trailing '-' at end of a printed line is a real hyphen."""
    last_token = prev_text.split()[-1] if prev_text.split() else ""
    stem = last_token.rstrip("-").lower()
    # Remove leading punctuation/quotes
    stem = re.sub(r"^[^a-zà-öø-ÿ]+", "", stem)
    if stem in KEEP_HYPHEN_PREFIXES:
        return True
    if stem.endswith(("’", "'")) and stem[:-1] in {"c", "d", "l"}:
        return False
    # Check compound prefixes like "c'est-à-"
    if prev_text.rstrip().endswith(("très-", "tout-à-", "par-", "au-", "sous-", "non-", "ci-", "demi-", "saint-", "sainte-", "Jésus-", "Jean-", "St.-", "grand-", "avant-", "après-", "bien-", "mal-", "jusque-", "extra-", "semi-", "quasi-")):
        return True
    return False


def join_lines_into_paragraphs(lines):
    """Assemble physical lines from OCR into clean semantic blocks, preserving all dialogues & verses."""
    blocks = []
    curr = ""
    curr_type = "p"
    next_is_dialogue = False

    def flush():
        nonlocal curr, curr_type
        if curr.strip():
            txt = curr.strip()
            # Clean any stray OCR leading dash glued to a word on dialogue blocks
            if curr_type == "dialogue" and not txt.startswith("__SPK__"):
                txt = re.sub(r"^(?:[-—]\s*)+", "", txt)
                txt = f"— {txt}"
            blocks.append({"type": curr_type, "text": txt})
        curr = ""
        curr_type = "p"

    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        # Explicit directives
        if line == "__BR__":
            flush()
            next_is_dialogue = False
            continue
        if line == "__NEXT_IS_DIALOGUE__":
            flush()
            next_is_dialogue = True
            continue
        if line.startswith("__H2__"):
            flush()
            next_is_dialogue = False
            blocks.append({"type": "h2", "text": line[6:].strip()})
            continue
        if line.startswith("__H3__"):
            flush()
            next_is_dialogue = False
            blocks.append({"type": "h3", "text": line[6:].strip()})
            continue
        if line.startswith("__VERSE__"):
            flush()
            next_is_dialogue = False
            blocks.append({"type": "verse", "text": line[9:].strip()})
            continue
        if line.startswith("__INLINE_SPK__"):
            flush()
            next_is_dialogue = False
            spk, rest = line[14:].split("|", 1)
            blocks.append({"type": "dialogue", "text": f"__SPK__{spk.strip()}__/SPK__ — {rest.strip()}"})
            continue
        if line.startswith("__DIALOGUE__"):
            flush()
            next_is_dialogue = False
            curr = re.sub(r"^(?:[-—]\s*)+", "", line[12:].strip())
            curr = f"— {curr}"
            curr_type = "dialogue"
            continue
        if line.startswith("__SPEAKER__"):
            flush()
            next_is_dialogue = False
            # Remember speaker so the next reply merges cleanly on one line
            spk_txt = line[11:].strip().rstrip(":").strip()
            if not spk_txt.endswith("."):
                spk_txt += "."
            curr = f"__SPK__{spk_txt}__/SPK__ — "
            curr_type = "dialogue"
            continue
        if line.startswith("__CONT__"):
            flush()
            next_is_dialogue = False
            curr = line[8:].strip()
            curr_type = "p"
            continue
        if line.startswith("__JOIN__"):
            next_is_dialogue = False
            txt = line[8:].strip()
            if curr:
                if curr.endswith("-"):
                    curr = curr[:-1] + txt
                else:
                    curr = curr + " " + txt
            elif blocks and blocks[-1]["type"] in ("p", "dialogue"):
                if blocks[-1]["text"].endswith("-"):
                    blocks[-1]["text"] = blocks[-1]["text"][:-1] + txt
                else:
                    blocks[-1]["text"] = blocks[-1]["text"] + " " + txt
            else:
                curr = txt
                curr_type = "p"
            continue

        # Skip pure multi-dash / separator lines (single dash was converted earlier)
        if re.match(r"^[-—_\.\*\s]+$", line):
            continue

        # Detect inline speaker tags like "DIACRE. Bénissez, Père." or "PRÊTRE. — Béni soit..."
        m_spk = re.match(r"^(PRÊTRE|DIACRE|CLERCS|LES CLERCS|LE DIACRE|CÉLÉBRANT|LE CÉLÉBRANT|ÉVÊQUE|PONTIFE|ARCHIDIACRE)\.\s*(?:[-—]\s*)?(.*)$", line)
        if m_spk:
            flush()
            next_is_dialogue = False
            spk_raw = m_spk.group(1).strip()
            spk_map = {
                "LES CLERCS": "Les clercs.",
                "LE DIACRE": "Le diacre.",
                "LE CÉLÉBRANT": "Le célébrant.",
                "PRÊTRE": "Prêtre.",
                "DIACRE": "Diacre.",
                "CLERCS": "Clercs.",
                "CÉLÉBRANT": "Célébrant.",
                "ÉVÊQUE": "Évêque.",
                "PONTIFE": "Pontife.",
                "ARCHIDIACRE": "Archidiacre.",
            }
            spk_label = spk_map.get(spk_raw, spk_raw.capitalize() + ".")
            rest = m_spk.group(2).strip()
            if rest:
                curr = f"__SPK__{spk_label}__/SPK__ — {rest}"
                curr_type = "dialogue"
            else:
                curr = f"__SPK__{spk_label}__/SPK__ — "
                curr_type = "dialogue"
            continue

        # If previous line was a standalone dash, start a clean dialogue block!
        if next_is_dialogue:
            next_is_dialogue = False
            flush()
            curr = re.sub(r"^(?:[-—]\s*)+", "", line)
            curr = f"— {curr}"
            curr_type = "dialogue"
            continue

        # Detect dialogue line starting with em-dash, "- ", or "-Capital" (e.g. "-Je demande", "-Seul Saint")
        if re.match(r"^—\s*", line) or re.match(r"^-\s+[A-ZÀ-Ö«(]", line) or re.match(r"^-[A-ZÀ-Ö]", line):
            # If we just opened an inline speaker waiting for its text, append right there
            if curr_type == "dialogue" and curr.endswith("— "):
                curr = curr + re.sub(r"^(?:[-—]\s*)+", "", line)
                continue
            flush()
            curr = re.sub(r"^(?:[-—]\s*)+", "", line)
            curr = f"— {curr}"
            curr_type = "dialogue"
            continue

        # If we just opened an inline speaker waiting for its text, attach this line directly
        if curr_type == "dialogue" and curr.endswith("— "):
            curr = curr + line
            continue

        # Detect numbered list item (only when not a page footnote)
        if re.match(r"^\d+\.\s+", line):
            flush()
            curr = line
            curr_type = "list_item"
            continue

        # Break out of a list_item once the previous sentence ended and a new capitalized line begins
        if curr_type == "list_item" and re.search(r"[\.\!\?¹²³⁴⁵⁶⁷⁸⁹]\s*$", curr) and re.match(r"^[A-ZÀ-Ö«]", line):
            flush()
            curr = line
            curr_type = "p"
            continue

        if not curr:
            curr = line
            curr_type = "p"
            continue

        # Join hyphenated line break
        if curr.endswith("-"):
            if should_keep_hyphen(curr):
                curr = curr + line
            else:
                curr = curr[:-1] + line
        else:
            # Only split after ":" if next line clearly starts a quote/prayer/formula
            if curr.endswith(":") and re.match(r"^[A-ZÀ-Ö«\(—]", line):
                flush()
                curr = line
                curr_type = "p"
            else:
                curr = curr + " " + line

    flush()
    return _promote_implicit_dialogues(blocks)


SPEECH_INTRO_RE = re.compile(
    r"(?:\b(?:dit|disant|répond|répondent|ajoute|ajoutent|ajoutant|chante|chantent|crient|écriant|"
    r"demandant|demande|prononce|prononçant|suit|suivantes|mots|termes|paroles|exhorte|réplique|"
    r"interroge|commence ainsi|débute ainsi|voix basse|haute voix|trois fois|le prêtre|le parrain|"
    r"le diacre|les clercs|l’évêque|l'évêque|le pontife|l’officiant|l'officiant|le célébrant|"
    r"le peuple|le chœur|le choeur|le candidat|la rubrique)\s*:)$",
    re.IGNORECASE,
)


def _promote_implicit_dialogues(blocks: list) -> list:
    """
    When a paragraph introduces direct speech (ends with 'dit :', 'disant :', 'répond :', etc.)
    and the following paragraph is a short/spoken formula without a dash or opening guillemet,
    format it cleanly as a dialogue block starting with '— '.
    """
    for i in range(len(blocks) - 1):
        b = blocks[i]
        nxt = blocks[i + 1]
        # Remember both p and dialogue can introduce a following spoken reply
        if b["type"] not in ("p", "dialogue") or nxt["type"] != "p":
            continue
        bt = b["text"].strip()
        nt = nxt["text"].strip()
        if not SPEECH_INTRO_RE.search(bt):
            continue
        if nt.startswith(("«", '"', "—", "__SPK__", "1.", "2.")):
            continue
        # Avoid promoting narrative continuations that clearly describe an action
        if re.match(r"^(Cela fait|Ensuite|Alors|Cependant|Pendant|Lorsqu|Lorsque|Après|C’est ainsi|C'est ainsi|Telles sont|Les voici|On |Il |Elle |Ils |Elles )", nt):
            # Keep prayers like "Il nous donne..." only if explicitly in verse blocks (handled elsewhere)
            if not re.match(r"^(On |Il |Elle |Ils |Elles )", nt) or len(nt) > 220:
                continue
        if len(nt) <= 1800:
            nxt["type"] = "dialogue"
            nxt["text"] = f"— {nt}"
    return blocks


def load_raw_ocr_page(page_num: int):
    """Map printed page number to OCR file path and return cleaned lines."""
    if 5 <= page_num <= 53:
        file_idx = page_num + 4
    elif 56 <= page_num <= 57:
        file_idx = page_num + 2
    elif 60 <= page_num <= 167:
        file_idx = page_num
    else:
        return None

    path = os.path.join(SCAN_DIR, f"UCAL_L0082498262_{file_idx:08d}.txt")
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = [normalize_raw_line(l) for l in f]
    raw = [l for l in raw if l]
    return raw


def strip_headers_footers(page_num: int, lines: list) -> list:
    """Remove printed page numbers, library stamps, and printer signature marks."""
    if not lines:
        return lines

    if page_num == 5:
        # Skip library call numbers before chapter I
        idx = 0
        while idx < len(lines) and lines[idx] != "I":
            idx += 1
        return lines[idx:]

    # Strip leading page number / noise
    while lines:
        l0 = lines[0]
        if (
            re.match(r"^\d+$", l0)
            or l0 in {"*", "M", "Rotar", "J", '""9', "1273", "333", "778", "1*", "2*", "3*", "4*", "5*", "44", "45", "1."}
            or (len(l0) <= 3 and re.match(r"^[\d\*\"'\-\.]+$", l0))
        ):
            lines = lines[1:]
        else:
            break

    # Strip trailing printer signature mark (e.g., "2", "3*", "4*", "5", "21717-23")
    while lines:
        last = lines[-1]
        if (
            re.match(r"^\d+\*?$", last) and len(last) <= 2
            or re.match(r"^\d+-\d+$", last)
            or last in {"-", "--", "---", "my", "ry*", "Bund", "1*", "2*", "3*", "4*", "5*"}
        ):
            lines = lines[:-1]
        else:
            break

    return lines


def strip_known_footnotes_from_page(page_num: int, lines: list) -> list:
    """Remove footer footnote lines from pages whose footnotes are handled authoritatively."""
    # Pages where footnotes are replaced by verified structured FOOTNOTES_BY_CHAPTER
    cuts = {
        9: lambda ls: [l for l in ls if not re.match(r"^1\s+Pendant le car", l) and "expulsion de nos premiers" not in l and "derrière le rideau. Cela symbolise" not in l],
        10: lambda ls: _cut_from_prefix(ls, "1 Canon 8"),
        11: lambda ls: _cut_from_prefix(ls, "1 Et ici il faut noter"),
        12: lambda ls: _cut_from_prefix(ls, "1 Exode"),
        15: lambda ls: _cut_from_prefix(ls, "1 Ps. XXII"),
        17: lambda ls: _cut_from_prefix(ls, "1 Ch. xxvIII"),
        18: lambda ls: _cut_from_prefix(ls, "1 Isaïe, 55"),
        22: lambda ls: _cut_from_prefix(ls, "1 Ch. 1, 13-17"),
        26: lambda ls: _cut_from_prefix(ls, "1 Voici comment on administre"),
        39: lambda ls: _cut_from_prefix(ls, "1 Cet ornement pontifical"),
        42: lambda ls: _cut_from_prefix(ls, "1 La musique de la liturgie"),
        44: lambda ls: _cut_from_prefix(ls, "1 Cette partie préparatoire"),
        45: lambda ls: _cut_between(ls, "leurs habits, le célébrant commence", "2 Les Arméniens catholiques", keep_after=False),
        47: lambda ls: _cut_after_prefix(ls, "Le Trisagion fini, les diacres et les clercs récitent"),
        49: lambda ls: _cut_from_prefix(ls, "1 S'il est évêqne"),
        50: lambda ls: _cut_from_prefix(ls, "1 A l'égard de la transsubstantiation"),
        57: lambda ls: _cut_from_prefix(ls, "1 Cette partie de la conclusion"),
        60: lambda ls: _cut_from_prefix(ls, "1 Ch. v. 14-20"),
        73: lambda ls: _cut_from_prefix(ls, "1 Ch. vi, 4-10"),
        85: lambda ls: _cut_from_prefix(ls, "1 Ezéch. 33, 7-9"),
        110: lambda ls: _cut_from_prefix(ls, "1 Les Arméniens sont aussi"),
        112: lambda ls: _cut_from_prefix(ls, "1 Ire St. Pierre"),
        119: lambda ls: _cut_from_prefix(ls, "1 Matt. 19, 6"),
        122: lambda ls: _cut_from_prefix(ls, "1 Ps. XLVI, 5"),
        134: lambda ls: _cut_from_prefix(ls, "1 Selon l'usage national"),
        139: lambda ls: _cut_from_prefix(ls, "1 Usage très-commun"),
        166: lambda ls: _cut_from_prefix(ls, "1 Les Pères de l'Eglise"),
    }
    if page_num in cuts:
        return cuts[page_num](lines)
    return lines


def _cut_from_prefix(lines: list, prefix: str) -> list:
    norm_p = prefix.lower()
    for i, l in enumerate(lines):
        if l.lower().startswith(norm_p):
            return lines[:i]
    return lines


def _cut_after_prefix(lines: list, prefix: str) -> list:
    norm_p = prefix.lower()
    for i, l in enumerate(lines):
        if l.lower().startswith(norm_p):
            return lines[: i + 1]
    return lines


def _cut_between(lines: list, start_prefix: str, end_prefix: str, keep_after=False) -> list:
    s = start_prefix.lower()
    for i, l in enumerate(lines):
        if l.lower().startswith(s):
            return lines[:i]
    return lines


def split_paragraph_breaks_from_ocr(page_num: int, lines: list, next_page_first: str = "") -> list:
    """
    Use physical OCR line files (with indentation preserved) when available
    to detect paragraph breaks naturally, keeping text faithful to the 1876 book.
    """
    return lines


def build_chapter_vi_vestments():
    """Authoritative, verified reconstruction of Ch. VI 'Vêtements d’église' (pp. 37-41) with all 10 engravings."""
    return [
        {"type": "h2", "id": "sec_c06_vetements", "text": "Vêtements d’église"},
        {
            "type": "p",
            "text": "Quand le temps de commencer la célébration de la messe arrive, le célébrant se retire dans la sacristie et fait sa préparation en récitant le 132ᵉ psaume et quelques autres prières. Cela fini, il commence à se revêtir des ornements sacerdotaux, qui sont très-somptueux.",
        },
        {
            "type": "figure",
            "src": "images/fig_01_couronne.png",
            "alt": "Gravure de la couronne arménienne (saghavard)",
            "caption": "La couronne (saghavard)",
        },
        {
            "type": "p",
            "text": "*La couronne.* — Le diacre qui aide le célébrant à se revêtir des ornements, commence par lui mettre sur la tête le *saghavard* ou casque, qui est un bonnet rond avec une couronne richement brodée en or et en perles ; sur le sommet il y a une figure du monde faite d’émail, d’or ou de diamants, et surmontée d’une petite croix.",
        },
        {
            "type": "p",
            "text": "Les évêques portent la mitre latine, qui a été introduite dans le douzième siècle, lorsqu’une correspondance s’étant établie entre le Pontife arménien Grégoire et le Pape Lucius, ce dernier envoya au premier une mitre richement brodée et un pallium. Jusqu’alors les évêques arméniens se servaient du casque ou de la couronne grecque ; mais en commençant à faire usage de la mitre latine, ils passèrent la couronne grecque aux prêtres.",
        },
        {
            "type": "p",
            "text": "*L’aube.* — Le diacre revêt ensuite le célébrant du *chabigue* ou aube qui n’est pas aussi large que celui des Latins, et est fait ordinairement de lin ou de diverses étoffes.",
        },
        {
            "type": "figure",
            "src": "images/fig_02_manches.png",
            "alt": "Gravure des manches liturgiques (pasban)",
            "caption": "Les manches (pasban)",
        },
        {
            "type": "p",
            "text": "*Les manches.* — Ensuite il lui passe à chacun des bras les *pasban* ou manches qui les lui couvrent jusqu’au coude, et qui sont faites de la même étoffe que le reste des vêtements.",
        },
        {
            "type": "figure",
            "src": "images/fig_03_etole.png",
            "alt": "Gravure de l’étole sacerdotale (ourare)",
            "caption": "L’étole (ourare)",
        },
        {
            "type": "p",
            "text": "*L’étole.* — Il lui passe ensuite au cou l’*ourare* ou étole toute brodée de croix qui, au contraire de celle des Latins, est unie de manière à ne laisser qu’un espace pour la passer au cou ; elle tombe par-devant jusqu’aux pieds.",
        },
        {
            "type": "figure",
            "src": "images/fig_04_ceinture.png",
            "alt": "Gravure de la ceinture sacerdotale",
            "caption": "La ceinture",
        },
        {
            "type": "p",
            "text": "*La ceinture.* — L’étole, ainsi que l’aube, est serrée par la boucle d’or de la ceinture, ou par deux franges attachées aux extrémités de cette dernière.",
        },
        {
            "type": "figure",
            "src": "images/fig_05_ecu.png",
            "alt": "Gravure de l’écu épiscopal (gonker)",
            "caption": "L’écu (gonker)",
        },
        {
            "type": "p",
            "text": "*L’écu.* — Si le célébrant est un évêque, il porte aussi du côté droit le *gonker* ou écu — l’*epigonation* ou l’*enchirion* des Grecs, — attaché à la ceinture ¹.",
        },
        {
            "type": "figure",
            "src": "images/fig_06_superhumeral.png",
            "alt": "Gravure du superhuméral (vagas)",
            "caption": "Le superhuméral (vagas)",
        },
        {
            "type": "p",
            "text": "*Le superhuméral.* — Le diacre ensuite met sur les épaules du prêtre le *vagas* ou superhuméral, large collier d’étoffe précieuse, qui repose sur les épaules et au bout duquel est attaché l’amict.",
        },
        {
            "type": "figure",
            "src": "images/fig_07_chape.png",
            "alt": "Gravure de la chape arménienne (chourtchar)",
            "caption": "La chape (chourtchar)",
        },
        {
            "type": "p",
            "text": "*La chape.* — À la fin, le diacre couvre le prêtre du *chourtchar* ou chape, manteau long et large en forme d’hémicycle, comme le pluvial latin, et qui n’est pas fermé par-devant comme celui des Grecs.",
        },
        {
            "type": "p",
            "text": "Le prêtre, en revêtant ces différents ornements, récite des prières adaptées à la signification mystique de chacun.",
        },
        {
            "type": "p",
            "text": "Les évêques portent aussi le pallium long — l’*omophoron* des Grecs, — qui pend par-devant et par-derrière, en passant par-dessus les épaules.",
        },
        {
            "type": "p",
            "text": "Toutes les couleurs, à l’exception du noir, sont en usage dans l’église arménienne, sans aucune distinction de jour.",
        },
        {
            "type": "p",
            "text": "*Enseignes.* — Les évêques portent une crosse comme celle des Latins.",
        },
        {
            "type": "figure",
            "src": "images/fig_08_crosse_vartabied.png",
            "alt": "Gravure de la crosse des Vartabieds aux deux serpents entrelacés",
            "caption": "La crosse des Vartabieds",
        },
        {
            "type": "p",
            "text": "Les Vartabieds ou Prêtres docteurs en théologie, portent aussi une crosse particulière, formée de deux serpents enroulés l’un dans l’autre au bout d’une longue baguette, le serpent étant l’emblème de la prudence, vertu indispensable à ceux qui annoncent la parole de Dieu. Ces insignes symboliques, ainsi que la croix et le blason du diocèse, précèdent le célébrant quand il se dirige vers l’autel, et quand il en descend pour encenser le peuple. Les jeunes clercs qui portent les enseignes, avec ceux qui portent le pallium et la mitre, se rangent sur les gradins de l’autel durant toute la messe.",
        },
        {
            "type": "p",
            "text": "Pendant la liturgie on allume nombre de cierges et de lampes, dont une brûle toujours devant le Sanctuaire.",
        },
        {
            "type": "figure",
            "src": "images/fig_09_aube_diacre.png",
            "alt": "Gravure de l’aube des diacres servants",
            "caption": "L’aube des diacres",
        },
        {
            "type": "p",
            "text": "*Diacres servants.* — Ordinairement, selon le rang du célébrant et la solennité du jour, il y a deux, quatre, six diacres et plus encore qui accompagnent le célébrant à l’autel. Ils portent des aubes faites d’étoffe précieuse qui leur descendent jusqu’aux talons, et qui portent des croix brodées sur le dos, la poitrine et les épaules.",
        },
        {
            "type": "figure",
            "src": "images/fig_10_etole_diacre.png",
            "alt": "Gravure de l’étole des diacres",
            "caption": "L’étole des diacres",
        },
        {
            "type": "p",
            "text": "Sur cette aube il y a une étole brodée de croix : elle est mise obliquement et va de l’épaule gauche sous le bras droit.",
        },
        {
            "type": "p",
            "text": "Les sous-diacres portent des aubes et l’étole sur leur bras droit ; les clercs portent seulement des aubes sans étole.",
        },
        {
            "type": "p",
            "text": "*Musique.* — Il n’y a point d’instruments de musique ou plutôt point d’orgue dans l’église arménienne. Les chants sont composés dans un style musical conforme au génie et au goût des peuples orientaux. Cette musique, exclusivement vocale, est si naturelle et harmonieuse que beaucoup de voyageurs qui ont eu l’occasion d’assister au service divin, l’ont trouvée très-agréable'. Cependant les Arméniens accompagnent quelquefois leurs chants de quelques instruments métalliques appelés *kechotz*, *zinzgha*, etc. Le premier est l’instrument nommé en latin *flabellum* ; c’est un Chérubin à plusieurs ailes, chargé de petites sonnettes ; il est attaché au bout d’une longue baguette que l’on secoue à différents endroits de la messe, dans le même but que les clochettes latines dont il tient lieu. Le second instrument se compose de deux plaques de bronze, comme les cymbales des musiques militaires, qui donnent un son éclatant quand on les frappe l’une contre l’autre.",
        },
    ]


def build_chapter_xx_calendar_table():
    """Authoritative Armenian calendar table (printed p. 147 / PDF p. 150)."""
    return {
        "type": "table",
        "headers": ["Mois arménien", "Début dans le calendrier vulgaire"],
        "rows": [
            ["1ᵉʳ Navassart", "11 Août"],
            ["2ᵉ Hori", "10 Septembre"],
            ["3ᵉ Sahmi", "10 Octobre"],
            ["4ᵉ Dré", "9 Novembre"],
            ["5ᵉ Kaghotz", "9 Décembre"],
            ["6ᵉ Aratz", "8 Janvier"],
            ["7ᵉ Méhégan", "7 Février"],
            ["8ᵉ Arék", "9 Mars"],
            ["9ᵉ Ahégan", "8 Avril"],
            ["10ᵉ Maréri", "8 Mai"],
            ["11ᵉ Markatz", "7 Juin"],
            ["12ᵉ Hroditz", "7 Juillet"],
            ["Avéliatz (épagomènes)", "5 jours"],
        ],
    }


def build_chapter_xxiii():
    """Authoritative reconstruction of Ch. XXIII 'Livres canoniques' (pp. 160-165) with exact notes."""
    footnotes = [
        {"id": "fn_c23_1", "ref_id": "ref_c23_1", "num": 1, "text": "De ce livre St. Niersès de Lampron du XIIᵉ siècle dit que, dans le principe, il n’était accueilli dans la liste des livres saints que comme douteux ; mais qu’à présent (en parlant de son temps) il est hors de doute qu’il appartient à la liste des livres saints, à l’égal desquels il est vénéré. St. Nersès Glajetzi, également de la même époque, s’exprime de la même manière sur ce sujet."},
        {"id": "fn_c23_2", "ref_id": "ref_c23_2", "num": 2, "text": "Les Pères de l’Église arménienne produisent des citations de ce livre comme d’un des livres de la sainte Bible, témoin St. Grégoire de Nareg, Moïse de Chorène, etc. Nous trouvons aussi mentionné ce livre dans la note canonique du Synode de Bardave. — Voir *Hist. de l’Égl. armén.*, p. 127."},
        {"id": "fn_c23_3", "ref_id": "ref_c23_3", "num": 3, "text": "Dans les manuscrits arméniens, ces trois livres se suivent par des chapitres successifs sans autre division, comme formant tous les trois un seul livre."},
        {"id": "fn_c23_4", "ref_id": "ref_c23_4", "num": 4, "text": "St. Matthieu, chap. 28, verset 18. L’Arménien contient de plus : « Tout pouvoir… et sur la terre. *Comme mon Père m’a envoyé, moi aussi je vous envoie.* Allez donc, » etc."},
        {"id": "fn_c23_5", "ref_id": "ref_c23_5", "num": 5, "text": "Le dernier chapitre de St. Marc, à partir du 9ᵉ verset : « Or, Jésus se levant du tombeau, » jusqu’à la fin, se trouve reproduit séparément à la fin, dans les manuscrits arméniens, avec l’inscription : « Évangile selon St. Marc » en tête. Dans quelques manuscrits même on ne trouve pas de trace. Cependant plusieurs des anciens Pères de l’Église arménienne donnent des citations de ce chapitre."},
        {"id": "fn_c23_6", "ref_id": "ref_c23_6", "num": 6, "text": "Pour le fait de la sueur de gouttes de sang de notre Seigneur, St. Luc 22, 44, un Père de l’Église arménienne s’efforce d’en prouver la vérité contre les adversaires, en apportant des citations des livres des Pères de l’Église grecque."},
        {"id": "fn_c23_7", "ref_id": "ref_c23_7", "num": 7, "text": "L’histoire de la femme adultère qu’on lit au chap. VIII, dans les manuscrits arméniens, on la trouve à la fin de l’Évangile selon St. Jean, écrite à part, portant en tête cette inscription : « Le fait de la femme adultère, » chap. VIII ; et c’est dans le même ordre qu’elle a été aussi imprimée. Cependant Grégoire de Nareg au Xᵉ siècle produit des citations de ce chapitre, comme appartenant à la sainte Écriture."},
        {"id": "fn_c23_8", "ref_id": "ref_c23_8", "num": 8, "text": "Dans le chap. 5ᵉ, 7ᵉ verset (imprimé *47.me* dans l’édition de 1876) : « Il y en a trois qui rendent témoignage dans le ciel : le Père, le Verbe, et le Saint-Esprit, » manque dans les manuscrits arméniens. Cependant il a été introduit du latin par Vartabied Osgan, dans sa première édition de la Bible à Amsterdam. Dans l’édition de Venise on ne le trouve pas."},
        {"id": "fn_c23_9", "ref_id": "ref_c23_9", "num": 9, "text": "Une première traduction de ce livre avait été faite anciennement par quelque élève des saints Traducteurs (St. Isaac et ses disciples), qui ne l’avaient pas crue digne eux-mêmes d’être ajoutée à la fin de leur traduction de la Bible. C’est que de leur temps on controversait ardemment sur l’authenticité de ce livre, ou plutôt sur son véritable auteur. Cependant dans les siècles suivants, la question s’étant éclaircie, St. Niersès de Lampron au XIIᵉ siècle en fit une nouvelle traduction du grec, témoignant clairement que ce livre aussi appartient à la catégorie du Nouveau Testament dans l’Écriture Sainte, et que son auteur est le même St. Jean l’Évangéliste."},
        {"id": "fn_c23_10", "ref_id": "ref_c23_10", "num": 10, "text": "Cette prière est insérée dans le Bréviaire arménien et fait partie du service pendant la période du carême ; on la récite à genoux, et elle est regardée par les Arméniens comme appartenant à la sainte Écriture."},
        {"id": "fn_c23_11", "ref_id": "ref_c23_11", "num": 11, "text": "Ces deux Épîtres ont été traduites par Lord Byron en anglais, dans le cours de ses études arméniennes à St. Lazare à Venise, et publiées à l’imprimerie du Monastère."},
    ]
    blocks = [
        {"type": "p", "text": "Dans notre histoire de l’Église arménienne, nous avons déjà donné la note des livres canoniques de l’Ancien Testament, selon qu’elle a été décrétée dans le Synode national tenu à Bardave l’an 767. Néanmoins il est nécessaire que nous renouvelions ici la liste des livres canoniques des deux Testaments, en prenant pour règle la dernière édition de la Bible publiée à Venise."},
        {"type": "h2", "id": "sec_c23_at", "text": "Livres canoniques de l’Ancien Testament"},
        {"type": "p", "text": "L’Église arménienne accepte comme livres canoniques de l’Ancien Testament les suivants :"},
        {
            "type": "ol",
            "items": [
                "La Genèse.",
                "L’Exode.",
                "Le Lévitique.",
                "Les Nombres.",
                "Le Deutéronome.",
                "Josué.",
                "Les Juges.",
                "Ruth.",
                "1ᵉʳ livre Des Rois (Samuel).",
                "2ᵉ livre Des Rois (Samuel).",
                "3ᵉ livre Des Rois.",
                "4ᵉ livre Des Rois.",
                "1ᵉʳ livre Des Paralipomènes.",
                "2ᵉ livre Des Paralipomènes.",
                "1ᵉʳ livre d’Esdras *(correspondant, avec le suivant, au 1ᵉʳ livre d’Esdras de la Bible latine)*.",
                "2ᵉ livre d’Esdras.",
                "Néhémie ou 3ᵉ Esdras.",
                "Esther.",
                "Judith.",
                "Tobie.",
                "1ᵉʳ Machabées.",
                "2ᵉ Machabées.",
                "3ᵉ Machabées.",
                "Les Psaumes.",
                "Les Proverbes.",
                "L’Ecclésiaste.",
                "Le Cantique des Cantiques.",
                "La Sagesse de Salomon.[[FN:fn_c23_1:ref_c23_1:1]]",
                "Sirach ou l’Ecclésiastique.[[FN:fn_c23_2:ref_c23_2:2]]",
                "Job.",
                "Isaïe.",
                "Osée.",
                "Amos.",
                "Michée.",
                "Joël.",
                "Abdias.",
                "Jonas.",
                "Nahum.",
                "Habacuc.",
                "Sophonias.",
                "Aggée.",
                "Zacharie.",
                "Malachie.",
                "Jérémie *(regroupé avec Baruch et les Lamentations en un seul livre dans les manuscrits arméniens)*.[[FN:fn_c23_3:ref_c23_3:3]]",
                "Baruch.",
                "Lamentations.",
                "Daniel.",
                "Ézéchiel.",
            ],
        },
        {"type": "h2", "id": "sec_c23_nt", "text": "Nouveau Testament"},
        {"type": "p", "text": "Du Nouveau Testament les livres reçus comme canoniques sont les suivants :"},
        {
            "type": "ol",
            "items": [
                "Évangile selon St. Matthieu.[[FN:fn_c23_4:ref_c23_4:4]]",
                "Évangile selon St. Marc.[[FN:fn_c23_5:ref_c23_5:5]]",
                "Évangile selon St. Luc.[[FN:fn_c23_6:ref_c23_6:6]]",
                "Évangile selon St. Jean.[[FN:fn_c23_7:ref_c23_7:7]]",
                "Actes des Apôtres.",
                "Épître de St. Jacques.",
                "1ʳᵉ épître de St. Pierre.",
                "2ᵉ épître de St. Pierre.",
                "1ʳᵉ épître de St. Jean.[[FN:fn_c23_8:ref_c23_8:8]]",
                "2ᵉ épître de St. Jean.",
                "3ᵉ épître de St. Jean.",
                "Épître de St. Jude.",
                "Épître de St. Paul aux Romains.",
                "1ʳᵉ épître de St. Paul aux Corinthiens.",
                "2ᵉ épître de St. Paul aux Corinthiens.",
                "Épître de St. Paul aux Galates.",
                "Épître de St. Paul aux Éphésiens.",
                "Épître de St. Paul aux Philippiens.",
                "Épître de St. Paul aux Colossiens.",
                "1ʳᵉ épître de St. Paul aux Thessaloniciens.",
                "2ᵉ épître de St. Paul aux Thessaloniciens.",
                "Épître de St. Paul aux Hébreux.",
                "1ʳᵉ épître de St. Paul à Timothée.",
                "2ᵉ épître de St. Paul à Timothée.",
                "Épître de St. Paul à Tite.",
                "Épître de St. Paul à Philémon.",
                "L’Apocalypse.[[FN:fn_c23_9:ref_c23_9:9]]",
            ],
        },
        {"type": "h2", "id": "sec_c23_apocryphes", "text": "Les Apocryphes"},
        {"type": "p", "text": "Quelques autres livres qu’on trouve aussi dans la Bible arménienne, publiés aussi à la fin, sont cependant considérés comme apocryphes ; ce sont les suivants :"},
        {
            "type": "ol",
            "items": [
                "Prière du Roi Manassès.[[FN:fn_c23_10:ref_c23_10:10]]",
                "Lettre de Jérémie.",
                "Épître des Corinthiens à St. Paul et la réponse de ce dernier.[[FN:fn_c23_11:ref_c23_11:11]]",
                "Mort de St. Jean l’Évangéliste.",
                "Prière d’Euthagée.",
            ],
        },
        {"type": "p", "text": "On trouve aussi dans quelques manuscrits l’histoire de Joseph et d’Assaneth, qui n’est autre qu’une addition au livre de la Genèse, ainsi que les Testaments des douze Patriarches, qu’on trouve aussi chez les Latins et les Grecs."},
        {"type": "p", "text": "Quant au 4ᵉ livre d’Esdras et au 4ᵉ des Machabées, ils n’ont jamais été traduits par les Pères de l’Église arménienne."},
    ]
    return blocks, footnotes


# Subheading definitions (exact OCR uppercase/marker -> clean title + anchor id)
SUBHEADING_MAP = {
    # Ch. VI
    "INTRODUCTION A LA SAINTE MESSE.": ("sec_c06_intro", "Introduction à la sainte messe", "h2"),
    "COMMENCEMENT DE LA MESSE.": ("sec_c06_commencement", "Commencement de la messe", "h2"),
    "LA PRÉPARATION.": ("sec_c06_preparation", "La Préparation", "h2"),
    "LE CANON.": ("sec_c06_canon", "Le Canon", "h2"),
    "LA CONCLUSION.": ("sec_c06_conclusion", "La Conclusion", "h2"),
    # Ch. VIII
    "CÉRÉMONIE DE LA TONSURE.": ("sec_c08_tonsure", "Cérémonie de la Tonsure", "h2"),
    "PREMIER ORDRE": ("sec_c08_ordre1", "Premier ordre : Le Portier", "h2"),
    "DEUXIÈME ORDRE": ("sec_c08_ordre2", "Deuxième ordre : Le Lecteur", "h2"),
    "TROISIÈME ORDRE": ("sec_c08_ordre3", "Troisième ordre : L’Exorciste", "h2"),
    "QUATRIÈME ORDRE": ("sec_c08_ordre4", "Quatrième ordre : L’Acolyte", "h2"),
    "RÈGLES POUR LE MARIAGE DU CLERGÉ": ("sec_c08_mariage", "Règles pour le mariage du clergé arménien", "h2"),
    # Ch. IX
    "CINQUIÈME ORDRE": ("sec_c09_ordre5", "Cinquième ordre : Le Sous-Diaconat", "h2"),
    "SIXIÈME ORDRE": ("sec_c09_ordre6", "Sixième ordre : Le Diaconat", "h2"),
    # Ch. X
    "SEPTIÈME ORDRE": ("sec_c10_ordre7", "Septième ordre : Le Sacerdoce", "h2"),
    "CÉRÉMONIE DE L'ORDINATION.": ("sec_c10_ordination", "Cérémonie de l’ordination", "h2"),
}

# Skip redundant subtitle lines immediately following a mapped subheading
SKIP_AFTER_SUBHEADING = {
    "Le Portier.", "Le Lecteur.", "L'Exorciste.", "L'Acolyte.",
    "Sous-Diaconat.", "Le Diaconat.", "ARMÉNIEN.",
}

# Chapter opening body start triggers (skip noisy OCR title/argument lines cleanly!)
CHAPTER_BODY_STARTS = {
    1: "Le livre qui contient",
    2: "L'arrangement intérieur",
    3: "Les Arméniens ordinairement administrent",
    4: "Immédiatement après le baptême",
    5: "Le Sacrement de Pénitence",
    6: "La confession des fidèles",
    7: "Sur ce sujet la doctrine",
    8: "L'Eglise arménienne, de toute",
    9: "L'Eglise arménienne, comme la latine",
    10: "Le Sacerdoce étant au premier rang",
    11: "Après avoir exposé",
    12: "Le lendemain, après le service",
    13: "Le plus grand dignitaire",
    14: "Le nom de Vartabied",
    15: "Les Arméniens appellent ce Sacrement",
    16: "Je compte donner dans ce chapitre",
    17: "Sous ce rapport, les Arméniens",
    18: "Lorsqu'une personne de condition",
    19: "Plus solennels encore sont les rites",
    20: "Dans l'ancienne histoire",
    21: "Les Arméniens distribuent",
    22: "Nous avons déjà raconté brièvement",
    23: "Dans notre histoire",
    24: "Sergius-le-Gracieux",
}


def find_body_start(ch_num: int, lines: list) -> int:
    """Find the index of the first genuine body line on a chapter's opening page."""
    # First try exact known trigger
    trigger = CHAPTER_BODY_STARTS.get(ch_num, "")
    if trigger:
        for i, l in enumerate(lines):
            if l.lower().startswith(trigger.lower()):
                return i

    # Fallback: skip roman numeral, uppercase title lines, and short argument lines
    i = 0
    while i < len(lines):
        l = lines[i]
        if (
            l.replace(".", "").strip() == CHAPTER_META[ch_num]["roman"]
            or l.isupper()
            or re.match(r"^[-—_\.\*\s]+$", l)
        ):
            i += 1
            continue
        break
    return i


def build_chapter(ch_num: int):
    meta = CHAPTER_META[ch_num]

    # Special authoritative chapter: XXIII
    if ch_num == 23:
        blocks, footnotes = build_chapter_xxiii()
        # Polish text inside blocks and footnotes
        for b in blocks:
            if "text" in b:
                b["text"] = polish_french_typography(b["text"])
            if "items" in b:
                b["items"] = [polish_french_typography(it) for it in b["items"]]
        for fn in footnotes:
            fn["text"] = polish_french_typography(fn["text"])
        return {
            "num": ch_num,
            "roman": meta["roman"],
            "title": meta["title"],
            "argument": meta["argument"],
            "blocks": blocks,
            "footnotes": footnotes,
        }

    # Collect cleaned lines across the chapter's printed page range
    all_lines = []
    for p in range(meta["start_page"], meta["end_page"] + 1):
        # Chapter VI: replace pp. 37-41 verbatim with our illustrated vestments builder
        if ch_num == 6 and 37 <= p <= 41:
            if p == 37:
                all_lines.append("__VESTMENTS_BLOCK__")
            continue

        # Chapter VI: insert our verbatim PDF transcriptions for the 4 missing pages
        if p in MISSING_PAGES_TEXT:
            for ml in MISSING_PAGES_TEXT[p]:
                if ml.startswith("__H2_ID__"):
                    all_lines.append(ml)
                else:
                    all_lines.append(ml)
            continue

        raw = load_raw_ocr_page(p)
        if not raw:
            continue
        lines = strip_headers_footers(p, raw)
        lines = strip_known_footnotes_from_page(p, lines)

        # On chapter opening page, skip the title & printed argument block
        if p == meta["start_page"]:
            start_idx = find_body_start(ch_num, lines)
            # For chapters whose opening phrase might differ slightly, verify
            if ch_num in (15, 16, 19, 22) and start_idx == 0:
                # Find first sentence after dashes/uppercase
                for i, l in enumerate(lines):
                    if i >= 3 and re.match(r"^[A-ZÀ-Ö][a-zà-ö].*,", l) and not l.isupper():
                        start_idx = i
                        break
            lines = lines[start_idx:]
            # Restore order subheadings skipped by find_body_start on Ch. IX & X
            if ch_num == 9:
                all_lines.append("__H2_ID__sec_c09_ordre5|Cinquième ordre : Le Sous-Diaconat")
            elif ch_num == 10:
                all_lines.append("__H2_ID__sec_c10_ordre7|Septième ordre : Le Sacerdoce")

        # Chapter VI special transition on p. 33 ("LITURGIE DE L'ÉGLISE ARMÉNIENNE" argument)
        if ch_num == 6 and p == 33:
            idx_lit = 0
            for i, l in enumerate(lines):
                if l.startswith("Il n'est pas de doute"):
                    idx_lit = i
                    break
            all_lines.append("__H2_ID__sec_c06_liturgie|Liturgie de l’Église arménienne")
            lines = lines[idx_lit:]

        # Chapter XX calendar table on p. 147
        if ch_num == 20 and p == 147:
            keep_before = []
            keep_after = []
            mode = "before"
            for l in lines:
                if l.startswith("1er Navassart"):
                    mode = "skip"
                    continue
                if l.startswith("Ce système de mesurer"):
                    mode = "after"
                if mode == "before":
                    keep_before.append(l)
                elif mode == "after":
                    keep_after.append(l)
            all_lines.extend(keep_before)
            all_lines.append("__CALENDAR_TABLE__")
            all_lines.extend(keep_after)
            continue

        # Chapter VI p. 42 continues "Musique." already included in vestments block
        if ch_num == 6 and p == 42:
            # Drop everything on p. 42 (its body is the end of Musique, already in vestments block!)
            continue

        # Chapter VI p. 56 starts with end of Communion hymn before "La communion du peuple étant finie"
        if ch_num == 6 and p == 56:
            all_lines.append("__JOIN__" + lines[0])
            lines = lines[1:]

        # Chapter III p. 16 OCR swapped line ("ment ?" / "Renonces-tu vraiA laquelle")
        if ch_num == 3 and p == 16:
            fixed = []
            i = 0
            while i < len(lines):
                if lines[i].startswith("ment ?") or lines[i].startswith("Renonces-tu?"):
                    fixed.append("— Renonces-tu ? Renonces-tu ? Renonces-tu vraiment ?")
                    fixed.append("__BR__")
                    # Skip until "A laquelle demande"
                    while i < len(lines) and "A laquelle demande" not in lines[i]:
                        i += 1
                    if i < len(lines):
                        pos = lines[i].find("A laquelle demande")
                        fixed.append("À laquelle demande" + lines[i][pos + len("A laquelle demande"):])
                    i += 1
                    continue
                fixed.append(lines[i])
                i += 1
            lines = fixed

        # Chapter IV p. 25 OCR swapped line ("bouclier de salut")
        if ch_num == 4 and p == 25:
            fixed = []
            i = 0
            while i < len(lines):
                if "bouclier de salut" in lines[i]:
                    fixed.append("— Puisse ce sceau, au nom de Jésus-Christ, t’être un bouclier de salut, avec lequel tu puisses être capable d’éteindre tous les dards de feu du malin.")
                    fixed.append("__BR__")
                    while i < len(lines) and "malin." not in lines[i]:
                        i += 1
                    i += 1
                    continue
                fixed.append(lines[i])
                i += 1
            lines = fixed

        # Chapter V p. 31 OCR swapped line ("tion nationale est telle sur ce")
        if ch_num == 5 and p == 31:
            lines = [
                "ayant communié, retourne chez lui et rompt le jeûne avec du laitage et du poisson seulement.",
                "__BR__",
                "Dans les autres trois fêtes, la confession n’est pas aussi obligatoire que dans les deux premières, mais le peuple est exhorté à le faire. Cependant la dévotion nationale est telle sur ce point, qu’il est très-peu d’âmes sur lesquelles les ministres de l’Église aient lieu d’exercer l’influence de leurs exhortations.",
            ]

        # Chapter VI p. 51 OCR swapped speaker line ("LE DIACRE. / tifs. / Proschume...")
        if ch_num == 6 and p == 51:
            fixed = []
            i = 0
            while i < len(lines):
                if lines[i] == "LE DIACRE.":
                    fixed.append("__INLINE_SPK__Le diacre.|Proschume, *signifiant soyez attentifs.*")
                    fixed.append("__BR__")
                    while i < len(lines) and "Et le prêtre prenant" not in lines[i]:
                        i += 1
                    continue
                fixed.append(lines[i])
                i += 1
            lines = fixed

        # Chapter VIII p. 69 OCR swapped line order ("messager de la pa-" before "Recevez ce livre")
        if ch_num == 8 and p == 69:
            fixed = []
            i = 0
            while i < len(lines):
                if lines[i] == "messager" and i + 2 < len(lines) and "Recevez ce livre" in lines[i + 2]:
                    fixed.append("— Recevez ce livre et soyez le messager de la parole de Dieu dont vous devez vous instruire ; et si")
                    while i < len(lines) and "vous remplissez vos devoirs" not in lines[i]:
                        i += 1
                    continue
                fixed.append(lines[i])
                i += 1
            lines = fixed

        # Map subheadings and clean speaker tags + preserve real paragraph breaks
        # via printed line length heuristic (median prose line length is ~46-52 chars)
        body_lens = [len(x) for x in lines if 20 <= len(x) <= 65 and not x.isupper()]
        median_len = sorted(body_lens)[len(body_lens) // 2] if body_lens else 48
        break_threshold = max(34, int(median_len * 0.80))

        for li, l in enumerate(lines):
            if l in SUBHEADING_MAP:
                sid, stitle, slevel = SUBHEADING_MAP[l]
                all_lines.append(f"__H2_ID__{sid}|{stitle}")
            elif l in SKIP_AFTER_SUBHEADING:
                continue
            elif l == "LES CLERCS." or l == "CLERCS.":
                all_lines.append("__SPEAKER__Les clercs :")
            elif l == "LE DIACRE." or l == "DIACRE.":
                all_lines.append("__SPEAKER__Le diacre :")
            elif l == "PRÊTRE.":
                all_lines.append("__SPEAKER__Le prêtre :")
            elif l == "CÉLÉBRANT.":
                all_lines.append("__SPEAKER__Le célébrant :")
            elif l in ("-", "—"):
                # Preserve standalone dialogue dash when followed by text on next line!
                if li + 1 < len(lines) and lines[li + 1] not in ("-", "—", "--", "---", "___", "__BR__"):
                    all_lines.append("__NEXT_IS_DIALOGUE__")
                continue
            elif l.startswith(("__BR__", "__INLINE_SPK__", "__DIALOGUE__", "__VERSE__")):
                all_lines.append(l)
            else:
                all_lines.append(l)
                # Detect genuine end-of-paragraph (short line ending sentence punctuation)
                if (
                    len(l) < break_threshold
                    and l.endswith((".", "!", "?", ":", "»"))
                    and not re.match(r"^(St|Ste|Ch|v|p|pag|Ps|cf)\.$", l.split()[-1])
                    and li + 1 < len(lines)
                ):
                    all_lines.append("__BR__")

        # Always break between p. 50 (end of Sanctus hymn) and p. 51 (narrative)
        if ch_num == 6 and p == 50:
            all_lines.append("__BR__")

    # Now build blocks while preserving special placeholders
    blocks = []
    buffer = []

    def flush_buffer():
        nonlocal buffer
        if buffer:
            blocks.extend(join_lines_into_paragraphs(buffer))
            buffer = []

    for l in all_lines:
        if l == "__VESTMENTS_BLOCK__":
            flush_buffer()
            blocks.extend(build_chapter_vi_vestments())
        elif l == "__CALENDAR_TABLE__":
            flush_buffer()
            blocks.append(build_chapter_xx_calendar_table())
        elif l.startswith("__H2_ID__"):
            flush_buffer()
            sid, stitle = l[9:].split("|", 1)
            blocks.append({"type": "h2", "id": sid, "text": stitle})
        else:
            buffer.append(l)
    flush_buffer()

    # Post-process blocks: polish typography and split inline special cases
    # Clean Chapter VI p. 32 ending / Ch. III stray headers / Ch. VIII 10 conditions list
    blocks = _structure_special_lists(ch_num, blocks)

    # Fix polish_french_typography on every text block
    for b in blocks:
        if "text" in b:
            b["text"] = polish_french_typography(b["text"])
        if "items" in b:
            b["items"] = [polish_french_typography(it) for it in b["items"]]
        if "caption" in b:
            b["caption"] = polish_french_typography(b["caption"])

    # Attach verified footnotes for this chapter
    footnotes = []
    spec_fns = FOOTNOTES_BY_CHAPTER.get(ch_num, [])
    for idx, fspec in enumerate(spec_fns, start=1):
        fn_id = f"fn_c{ch_num:02d}_{idx}"
        ref_id = f"ref_c{ch_num:02d}_{idx}"
        marker = f"[[FN:{fn_id}:{ref_id}:{idx}]]"

        matched = False
        anchor_re = re.compile(fspec["anchor"], re.IGNORECASE)
        for b in blocks:
            if b["type"] not in ("p", "dialogue", "list_item"):
                continue
            m = anchor_re.search(b["text"])
            if m:
                span_txt = m.group(0)
                if "insert_before" in fspec:
                    tok = fspec["insert_before"]
                    pos = span_txt.rfind(tok)
                    # Strip any existing OCR footnote digit/superscript right before tok
                    before = re.sub(r"\s*[¹²³⁴⁵⁶⁷⁸⁹1-4']\s*$", "", span_txt[:pos])
                    new_span = before + marker + span_txt[pos:]
                elif "insert_after" in fspec:
                    tok = fspec["insert_after"]
                    pos = span_txt.find(tok) + len(tok)
                    new_span = span_txt[:pos] + marker + span_txt[pos:]
                else:
                    new_span = span_txt + marker
                b["text"] = b["text"][:m.start()] + new_span + b["text"][m.end():]
                matched = True
                break

        if not matched:
            print(f"  [WARN] Unmatched footnote anchor in Ch. {ch_num} #{idx}: {fspec['anchor']}")

        fn_text = polish_french_typography(fspec["text"])
        footnotes.append({
            "id": fn_id,
            "ref_id": ref_id,
            "num": idx,
            "text": fn_text,
            "matched": matched,
        })

    # Clean any stray OCR superscript/digit remnants right before [[FN:...]]
    for b in blocks:
        if "text" in b:
            b["text"] = re.sub(r"\s*\[\[FN:", "[[FN:", b["text"])

    return {
        "num": ch_num,
        "roman": meta["roman"],
        "part_title": meta.get("part_title"),
        "title": meta["title"],
        "argument": meta["argument"],
        "blocks": blocks,
        "footnotes": footnotes,
    }


def _structure_special_lists(ch_num: int, blocks: list) -> list:
    """Turn known OCR-flattened lists into proper ordered lists (<ol>) and fix minor ordering."""
    if ch_num == 8:
        # Clean the 10 ordination conditions (printed pp. 64-65)
        out = []
        i = 0
        while i < len(blocks):
            txt = blocks[i].get("text", "")
            if "Ces conditions sont au nombre de dix:" in txt or "Ces conditions sont au nombre de dix" in txt:
                # Split intro from inline OCR list items 1..10
                head = txt.split("Ces conditions sont au nombre de dix")[0] + "Ces conditions sont au nombre de dix :"
                out.append({"type": "p", "text": head})
                out.append({
                    "type": "ol",
                    "items": [
                        "Instruction nécessaire.",
                        "Foi catholique et orthodoxe.",
                        "Bonne conduite et vie vertueuse.",
                        "Âge réglementaire qui, selon les canons, est celui de trente ans.",
                        "Naissance légitime.",
                        "Favorable témoignage des précepteurs.",
                        "Conviction intime de la sublimité du sacerdoce chrétien.",
                        "Assurance que le candidat n’est pas déterminé dans son désir de participer aux Ordres sacrés, par quelque intérêt déshonnête, ni par la vanité de commander, ou par tout autre objet humain.",
                        "Vraie disposition à s’assujettir à toutes les rigueurs, veilles, jeûnes et autres peines compatibles avec une vie de mortification.",
                        "Constance de persévérer dans un système de vie réglée, sobre et exemplaire, comme il est nécessaire à quiconque désire être la lumière du monde, le sel de la terre, le guide du peuple et la pierre du Sanctuaire.",
                    ],
                })
                # Skip until "Tous ces points étant examinés"
                while i < len(blocks) and "Tous ces points étant examinés" not in blocks[i].get("text", ""):
                    i += 1
                if i < len(blocks):
                    rest = blocks[i]["text"]
                    pos = rest.find("Tous ces points étant examinés")
                    if pos >= 0:
                        out.append({"type": "p", "text": rest[pos:]})
                i += 1
                continue
            out.append(blocks[i])
            i += 1
        return out

    if ch_num == 21:
        # Clean the 6 fixed feasts list (printed p. 150) — works whether merged or split across blocks
        out = []
        i = 0
        while i < len(blocks):
            txt = blocks[i].get("text", "")
            if "Les voici :" in txt or "Les voici\u00a0:" in txt:
                out.append({"type": "p", "text": txt})
                # Consume the 6 feast blocks up to "A part ces sept fêtes"
                i += 1
                while i < len(blocks) and "A part ces sept fêtes" not in blocks[i].get("text", "") and "À part ces sept fêtes" not in blocks[i].get("text", ""):
                    i += 1
                out.append({
                    "type": "ul",
                    "items": [
                        "13 Janvier, la Circoncision.",
                        "14 Février, la Présentation au Temple.",
                        "7 Avril, l’Annonciation de la Ste-Vierge.",
                        "8 Septembre, la Nativité de la très-Ste-Vierge.",
                        "21 Novembre, la Présentation de la Ste-Vierge.",
                        "9 Décembre, la Conception Immaculée de la Ste-Vierge.",
                    ],
                })
                if i < len(blocks):
                    t_after = blocks[i]["text"]
                    pos = t_after.find("A part ces sept fêtes")
                    if pos < 0:
                        pos = t_after.find("À part ces sept fêtes")
                    if pos >= 0:
                        out.append({"type": "p", "text": t_after[pos:]})
                i += 1
                continue
            out.append(blocks[i])
            i += 1
        return out

    if ch_num == 1:
        # Split the 5 sacred books nicely into a clean <ol>
        out = []
        i = 0
        while i < len(blocks):
            txt = blocks[i].get("text", "")
            if "les cinq livres suivants" in txt:
                pos = txt.find("les cinq livres suivants")
                out.append({"type": "p", "text": txt[: pos + len("les cinq livres suivants :")]})
                out.append({
                    "type": "ol",
                    "items": [
                        "Le Bréviaire qui, plus tard, a été complété par leurs disciples Kude et Jean Mantagouni.",
                        "Le Calendrier, qui a été augmenté et mis en ordre plus tard par d’autres.",
                        "La Liturgie, qui plus tard a été enrichie par Jean Mantagouni.",
                        "L’Hymnaire, qu’ensuite Moïse de Khoren et d’autres ont augmenté.",
                        "Le Rituel ou le livre contenant les règlements pour l’administration du baptême et d’autres sacrements et cérémonies, autrement dit *Machedotz*. Ce dernier a été complété par St. Mesrob qui, au moyen de ses disciples, ayant recueilli l’ordre des prières et les lectures saintes dont se servaient les anciens Pères, et y ayant ajouté plusieurs autres de son propre, forma le Rituel arménien qui a été sanctionné par l’autorité du Pontife St. Isaac.",
                    ],
                })
                # Skip the 5 inline items until "C'est ainsi que les Arméniens"
                while i < len(blocks) and "C'est ainsi que les Arméniens" not in blocks[i].get("text", "") and "C’est ainsi que les Arméniens" not in blocks[i].get("text", ""):
                    i += 1
                if i < len(blocks):
                    t2 = blocks[i]["text"]
                    p2 = t2.find("C'est ainsi")
                    if p2 < 0:
                        p2 = t2.find("C’est ainsi")
                    if p2 >= 0:
                        out.append({"type": "p", "text": t2[p2:]})
                i += 1
                continue
            out.append(blocks[i])
            i += 1
        return out

    return blocks


def main():
    print("=" * 68)
    print(" CONSTRUCTION DU CORPUS STRUCTURÉ (book_structured.json)")
    print("=" * 68)

    chapters = []
    total_fns = 0
    unmatched_fns = 0
    for ch_num in range(1, 25):
        ch = build_chapter(ch_num)
        chapters.append(ch)
        nf = len(ch["footnotes"])
        nm = sum(1 for f in ch["footnotes"] if f.get("matched", True))
        total_fns += nf
        unmatched_fns += nf - nm
        fig_cnt = sum(1 for b in ch["blocks"] if b["type"] == "figure")
        h2_cnt = sum(1 for b in ch["blocks"] if b["type"] == "h2")
        extra = ""
        if fig_cnt:
            extra += f"  figs={fig_cnt}"
        if h2_cnt:
            extra += f"  h2={h2_cnt}"
        if nf:
            extra += f"  notes={nm}/{nf}"
        print(f"Ch. {ch['roman']:4s} ({len(ch['blocks']):3d} blocs){extra:24s} — {ch['title']}")

    data = {
        "metadata": {
            "title": "Rites et cérémonies de l’Église arménienne",
            "author": "P. Jacques Dr. Issaverdenz",
            "author_file_as": "Issaverdenz, Jacques",
            "author_desc": "Membre de l’Académie arménienne des Mekhitharistes",
            "publisher": "Imprimerie arménienne de Saint-Lazare",
            "city": "Venise",
            "date": "1876",
            "language": "fr",
            "rights": "Domaine public",
            "subject": "Église arménienne — Liturgie et rituels",
            "description": "Exposé historique et liturgique des sacrements, cérémonies, ordres sacrés, fêtes, calendrier et livres canoniques de l’Église arménienne, d’après l’édition originale de Venise (1876).",
        },
        "chapters": chapters,
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("-" * 68)
    print(f"Chapitres écrits : {len(chapters)}/24")
    print(f"Notes de bas de page : {total_fns} (non appariées : {unmatched_fns})")
    print(f"Sortie : {OUTPUT_JSON} ({os.path.getsize(OUTPUT_JSON):,} octets)")


if __name__ == "__main__":
    main()
