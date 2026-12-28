# Cours de serbe (depuis le roumain) : règles propres

Complète le `CLAUDE.md` de la racine, qui reste la référence pour tout ce qui est commun.

## Public et but

- Une personne qui lit le **roumain** et découvre le serbe. Fiches, consignes, traductions et glossaire sont en **roumain** (ș et ț à virgule) ; l'interface de l'appli reste en français.
- Premier but demandé : **apprendre à lire l'alphabet cyrillique en apprenant de nouveaux mots**, en entendant chaque mot et en le voyant écrit. La grammaire vient ensuite.
- Serbe standard de Serbie, prononciation ékavienne (*млеко*, *дете*), registre courant.

## Alphabet : les règles à ne pas casser

- Six leçons, 30 lettres : R01 А Е Ј К М О Т (comme en roumain) ; R02 В Н Р С У Х (faux amis) ; R03 Б Д И Л П ; R04 Г Ж З Ф ; R05 Ц Ч Ш ; R06 Ђ Ћ Љ Њ Џ. Le champ `letters` de la fiche et `LETTERS` dans `pipeline/langs/sr/` disent la même chose.
- **Une leçon n'emploie que des lettres déjà vues**, partout : mots, tableaux, exemples, explications, entrées du glossaire ouvertes depuis la fiche, exercices et mauvais choix.
- **Pas de lettre latine dans un mot cyrillique** (а/a, е/e, о/o, ј/j, с/c, р/p, х/x, у/y, к/k, м/m, т/t se ressemblent), pas de lettre russe. Le contrôle le refuse.
- La lecture en lettres latines est l'écriture latine officielle du serbe (`transliteration` dans `langue.yaml`), jamais une notation inventée. Colonne « Alfabetul latin » des fiches : contrôlée automatiquement.
- Ne pas mettre de cyrillique en italique : г, д, и, п et т y changent de forme. Dans les fiches, utiliser le **gras**.
- YAML : mettre entre guillemets les transcriptions que YAML prend pour autre chose (`"on"`, `"no"`).

## Exercices des leçons d'alphabet

- Types à privilégier : `ecoute_choix` (entendre, choisir le mot écrit), `lecture_son` (lire, choisir le son), `dictee` (entendre, écrire), puis `traduction_cible_source` (lire, comprendre).
- Les mauvais choix sont de vrais mots du cours, déjà vus, et ils obligent à lire la lettre visée (*сат / сок / стар*). Jamais deux choix qui ne diffèrent que par ч/ћ ou џ/ђ.
- Traductions vers le roumain : accepter la forme avec et sans article (*mamă*, *mama*, *o mamă*), « este », « e » et « -i », le pronom sujet omis (*Este aici*), et les synonymes.
- Dans les leçons d'alphabet : nominatif seulement, et « је ». Pas d'accusatif avant sa règle (R10). *Хлеб, молим* convient (forme identique), *вода, молим* est faux (*воду*). Le contrôle le refuse.
- Chaque mot est entendu au moins une fois, et travaillé au moins une fois pour son sens (traduction, phrase à compléter). Un test le vérifie : si on retire un exercice, regarder quels mots il portait.
- La correction ignore toute la ponctuation : pas de phrase dont le sens repose sur une virgule (« Nu, e aici » serait lu comme « Nu e aici »).

## Contrôles automatiques propres au serbe (`pipeline/langs/sr/`)

- Lettres vues, écriture, translittération, accord en genre (adjectif et nom, attribut après « је »), commande avec « молим » à l'accusatif, sons trop proches.
- Lexique de référence : dictionnaire orthographique serbe (la forme existe) et table de lemmes de spaCy, peu fiable pour les mots courts. Commande : `python3 pipeline/lexicon.py --fetch --lang sr`. Les écarts justifiés sont dans `lexique_homographes.yaml`.
- Limite : le lexique dit qu'un mot existe, pas que sa traduction roumaine est juste. Cela repose sur le relecteur et la relecture humaine.
- Fiches et glossaire : chaque mot serbe existe dans le dictionnaire (`check_sheets`), sauf les fautes citées exprès (`wrong`) et les exceptions justifiées de `SHEET_WORDS_OK`.
- Une nouvelle règle doit avoir son détecteur (`detect_rule`), sinon ses exercices restent « à relire ».

## Relecture

- Sous-agent : `relecteur-serbe` (`.claude/agents/relecteur-serbe.md`).
- Page de relecture humaine : `app/public/relecture/sr/` (générée), pour une personne qui parle serbe et roumain.

## Programme, de A1 à C1

Demandé par la personne qui suit le cours : des exercices de tous les niveaux, jusqu'à C1, la grammaire **et** le vocabulaire de chaque niveau, et cinq textes à lire par niveau. 97 leçons (`kind` : `alphabet`, `grammaire` ou `vocabulaire`), rangées par `order` ; les sources sont dans `docs/niveaux.md`.

Grammaire :

- **A1** : R01 à R06 alphabet ; R07 genre et adjectif ; R08 *бити* ; R09 présent ; R10 accusatif et *имати* ; R11 pluriel ; R12 locatif et direction ; R13 génitif ; R14 passé ; R48 mots interrogatifs ; R49 nombres, heure, jours.
- **A2** : R15 futur ; R16 datif ; R17 instrumental ; R18 pronoms courts ; R19 *хоћу да, могу да, треба да* ; R20 aspect ; R21 nombres ; R22 comparaison ; R23 impératif ; R57 vocatif ; R58 double négation ; R59 ordinaux et dates ; R60 prépositions de lieu.
- **B1** : R24 adjectif dans tous les cas ; R25 cas au pluriel ; R26 ordre des enclitiques ; R27 conditionnel ; R28 *који* ; R29 verbes de mouvement ; R30 *свој, себе, се* ; R69 pronoms dans tous les cas ; R70 liens entre phrases ; R71 indéfinis ; R72 formation des mots.
- **B2** : R31 trois conditions ; R32 passif ; R33 discours indirect ; R34 gérondifs ; R35 noms verbaux ; R36 numéraux collectifs ; R37 aoriste ; R81 but et concession ; R82 préfixes des verbes.
- **C1** : R38 temps du récit ; R39 régime des verbes ; R40 nuances du génitif ; R41 particules ; R42 argumenter ; R43 ordre des mots ; R44 registres ; R45 expressions.

Vocabulaire par thèmes : A1 R46, R47, R50 à R56 ; A2 R61 à R68 ; B1 R73 à R80 ; B2 R83 à R89 ; C1 R90 à R97.

Une fiche reste `a_relire` tant que la personne qui suit le cours ne l'a pas trouvée claire. Pas d'exercice pour une leçon avant cela. R01 à R45 sont `valide` ; R46 à R97 attendent sa réponse. Un niveau dans l'appli veut dire « grammaire de ce niveau », pas un niveau certifié.

## Textes à lire (`texts/T01.yaml` à `T25.yaml`)

- Cinq par niveau. Longueur visée : 75 à 90 mots en A1, 115 à 130 en A2, 160 à 190 en B1, 210 à 230 en B2, 345 à 375 en C1. Genres variés : messages, annonces, lettre, recette, réclamation, interview, article, nouvelle.
- Chaque phrase a sa traduction roumaine. Les mots à apprendre (`words`) donnent la forme du texte, le mot de base et le sens ; la forme doit se trouver telle quelle dans le texte.
- Questions en roumain jusqu'en A2, puis en serbe. Une seule bonne réponse, justifiée par une phrase du texte.
- Pas de personne réelle. Un fait cité (loi, étude, histoire de la langue) doit être vérifiable.
- Un texte devient `valide` comme un exercice : contrôles automatiques, puis relecteur. Les mots justes mais absents du dictionnaire sont justifiés un par un dans `TEXT_WORDS_OK`.

Avant d'écrire les exercices d'une leçon de grammaire :

- ajouter les mots et toutes leurs formes utiles à `words.yaml` (cas, personnes, participes), chaque forme vérifiée dans le dictionnaire ;
- écrire le détecteur de la leçon (`detect_rule`) et les contrôles qui vont avec (cas demandé par une préposition, accord dans tous les cas).

La leçon R01 donne « је » comme un mot à part (W0008) ; il deviendra « бити » avec R08, en gardant son id.
