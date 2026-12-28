# Azbuka : règles du projet

PWA personnelle pour apprendre à lire le **serbe en cyrillique**, puis sa grammaire, à partir du **roumain**. Sans compte ni serveur. Fiches, consignes et traductions en roumain ; boutons de l'appli en français pour l'instant.

Le fonctionnement est décrit dans `docs/architecture.md`. **Lire `content/sr/CLAUDE.md` avant de toucher au cours.** La base technique vient de FreeLingo ; les deux projets sont indépendants : ne rien pousser vers FreeLingo depuis ici.

## Public et usage

- Les apprenants sont des **adultes**, de A1 à C1 (programme dans `content/sr/CLAUDE.md`). On enseigne la langue standard, en registre courant, avec quelques phrases d'autres registres signalées comme telles (`register`).
- Usage surtout sur un **téléphone Android**, parfois sur PC. Chacun a son appareil ; pas de synchronisation.
- **Séances courtes** de 5 à 10 minutes, qu'on peut enchaîner.
- Si le dépôt est **public** : n'y committer aucune donnée personnelle.

## Méthode de travail

- Avancer **étape par étape**. À la fin de chaque étape : lancer les tests, résumer ce qui marche et ce qui ne marche pas, puis **attendre la validation** de l'utilisateur avant l'étape suivante.
- L'utilisateur **teste l'appli** plutôt que de lire le code. Chaque étape livre une version qu'il peut ouvrir sur son téléphone, et un résumé sans jargon.
- Pousser sur la branche de travail de la session sans demander. Demander seulement en cas d'hésitation sur une fonctionnalité.
- **Ne jamais inventer un résultat de vérification.** Si une source (lexique, traducteur, relecteur) est indisponible, le dire et marquer les phrases concernées `a_relire`. Un contrôle non fait s'écrit `non_fait`, jamais `ok`.
- Répondre dans la langue de la personne ; documentation et commits en français.

## Branches

- **`main` est la version publiée** (GitHub Pages). Une session travaille sur sa propre branche et propose une demande de fusion ; les tests doivent passer.
- Ne jamais réécrire l'historique de `main` (pas de `push --force`).

## Architecture : deux parties séparées

1. `content/` et `pipeline/` : la source du contenu, écrite à la main en YAML (`content/sr/`), et des scripts Python qui la valident et produisent du JSON.
2. `app/` : la PWA (Vite, TypeScript, Svelte, vite-plugin-pwa, Dexie, ts-fsrs). Elle ne lit **que** le JSON produit (`app/public/content/index.json` et `sr.json`).
- **Aucun appel à une IA ou à une API de traduction depuis l'appli.**
- Le contrat entre les deux parties est fixé par `schemas/*.schema.json` (JSON Schema 2020-12). Tout changement de format passe d'abord par le schéma et ses tests.
- Champs neutres : `target` = phrase dans la langue apprise, `translation` = sa traduction dans la langue source.
- Les contrôles communs sont dans `pipeline/validate.py` ; les contrôles propres à une langue dans `pipeline/langs/sr/`.
- L'appli doit fonctionner **entièrement hors ligne** après la première ouverture, sur mobile comme sur PC.

## Données : règles intangibles

- **Les ids sont permanents** : `R01`, `W0001`, `E00001`. On ne les modifie jamais et on ne les réutilise jamais, même quand on corrige une phrase. Un exercice retiré passe en `rejete` et son id va dans `retired_exercise_ids`. Tous les ids émis sont listés dans `content/sr/registre_ids.json`.
- **La progression est stockée à part du contenu** (base IndexedDB distincte). Une mise à jour du contenu ne doit **jamais** l'effacer. Un exercice disparu du contenu garde son historique.
- Les formats sont versionnés : `schema_version` dans le bundle et dans l'export, version Dexie avec des fonctions de migration. Toute évolution de format s'accompagne d'une migration et d'un test.
- L'accès aux données de progression passe par l'interface `ProgressStore` (pas de Dexie ailleurs), pour pouvoir ajouter une synchronisation plus tard.

## Qualité du contenu : la priorité du projet

Mieux vaut 100 phrases sûres que 1 000 douteuses.

1. Les fiches de règles sont écrites en premier et **relues par l'utilisateur** (`review_status: valide`) avant toute génération de phrases pour cette règle. Si l'utilisateur ne parle pas la langue apprise, il juge la clarté de la fiche, et la langue repose sur les contrôles automatiques et le relecteur.
2. Écrire la phrase **dans la langue apprise d'abord** (`target`), puis la traduire en langue source naturelle (`translation`).
3. N'utiliser que des mots (`available_from_rule`) et des règles déjà introduits. Varier les thèmes, les personnes et les structures. Thèmes privilégiés : la vie de famille et le quotidien.
4. Validation automatique (`pipeline/validate.py`) :
   - contrôles communs : schémas, ids, mots et formes présents dans le vocabulaire autorisé, cohérence de l'exercice, doublons, diacritiques, caractères interdits du cours ;
   - contrôles propres à la langue (`pipeline/langs/sr/`) : lexique de référence, genre, accord et conjugaison, règle visée réellement présente.
5. **Contre-traduction** langue apprise → langue source, sans montrer notre traduction au traducteur. En cas d'écart de sens, statut `a_relire`. Cette étape est **facultative** et le fournisseur est interchangeable (une instance LibreTranslate est envisagée ; Google Cloud est écarté). Sans fournisseur, le pipeline fonctionne et indique `back_translation: non_fait`. Les résultats sont mis en cache (`pipeline/cache/`), et un plafond mensuel de caractères est configurable.
6. Relecture par le sous-agent relecteur du cours (`.claude/agents/relecteur-serbe.md`), qui démarre avec un contexte vierge. Le moindre doute donne `a_relire`.
7. **Seuls les exercices et les textes `valide` entrent dans l'appli.** Un exercice devient `valide` quand tous les contrôles disponibles passent et que le relecteur ne signale aucun doute.
8. **Relecture humaine, occasionnelle et non bloquante** : le pipeline produit une page web de relecture par cours (phrase, traduction, règle, remarques). Un relecteur qui parle la langue la remplit directement, et ses retours sont exportés dans un fichier que le pipeline relit. Un retour négatif fait repasser l'exercice en `a_relire`. Pas de version papier.

## Secrets

- Les clés éventuelles sont dans `.env`, qui n'est **jamais commité** et que Claude ne lit pas. Un hook bloque `.env` ; `.env.example` documente les variables.

## Leçons, exercices et correction

Types d'exercice : choix multiple, phrase à trou, mots à remettre dans l'ordre, transformation, traduction langue apprise → langue source (`traduction_cible_source`), traduction langue source → langue apprise au clavier (`traduction_source_cible`). Exercices sonores, pour apprendre une autre écriture : écouter et choisir (`ecoute_choix`), dictée (`dictee`), lire et choisir le son (`lecture_son`) ; si rien ne peut s'entendre, la lecture en lettres latines remplace le son.

- Chaque leçon commence par la fiche de la règle, qui reste consultable pendant les exercices.
- Dans les fiches, les termes techniques (« enclitique », « neutre »…) sont gardés, avec une **explication simple à portée de main** (glossaire).
- Chaque fiche indique, pour les sons nouveaux, une comparaison simple avec la langue source et la transcription phonétique.
- Pas de traduction des mots par défaut. Un bouton « Aide » permet de voir la traduction d'un mot ; la réponse compte alors comme aidée (`hint_used`).
- Après une erreur, expliquer **pourquoi** en renvoyant à la règle, et montrer **précisément la partie fausse** de la réponse.
- Avant de comparer une réponse :
  - ignorer la casse, la ponctuation finale et les espaces en trop ;
  - remplacer les caractères interdits du cours (`forbidden_characters` ; ş/ţ à cédille → ș/ț à virgule).
- Diacritiques oubliés : la réponse est acceptée avec un avertissement, **sauf** si les diacritiques distinguent deux formes visées par l'exercice (`diacritics_strict`, ex. *casă* / *casa*).
- Accepter les variantes légitimes : pronom sujet omis ou présent, synonymes, ordre des mots, tu ou vous selon le contexte. Elles figurent dans `accepted_answers`, ou sont dérivées par des règles de correction testées.
- Afficher les lettres spéciales du cours (`keyboard` : le clavier cyrillique) au-dessus du champ de saisie.
- Bouton 🔊 pour écouter la langue apprise (fiches, exercices, correction) avec la synthèse vocale de l'appareil (`speech_lang`), sans service externe. Dans les tableaux des fiches, `target_columns` indique les colonnes dans la langue apprise. Pas de lecture qui donnerait la réponse avant qu'elle soit tapée.
- Proposer les boutons « Ma réponse était correcte » et « Signaler ». Ils sont enregistrés dans une liste exportable.

## Progression

- Sauvegarde locale automatique après chaque réponse, et demande de stockage persistant (`navigator.storage.persist()`).
- Export et import de la progression en un fichier JSON (`schemas/progress-export.schema.json`), avec une simple confirmation avant d'écraser des données ou de supprimer un profil.
- Rappel discret si le dernier export date de plus de 30 jours.
- Plusieurs profils locaux, sans mot de passe.
- Toutes les règles sont accessibles. Une règle dont les prérequis ne sont pas acquis est signalée comme « pas encore de ton niveau », sans être bloquée.
- Une règle est **acquise** après au moins 24 réponses (3 séances de 8) avec au moins 80 % de réussite sur les 16 dernières (les 2 dernières séances). Une règle acquise depuis longtemps est revérifiée de temps en temps par quelques exercices rapides.
- FSRS planifie les révisions. Une révision sert **un autre exercice de la même règle**, pour éviter l'apprentissage par cœur. Les règles au taux d'erreur élevé reviennent plus souvent. Pas de plafond quotidien.
- Écran de statistiques : réussite par règle, exercices à revoir aujourd'hui, et une **progression globale rapportée aux niveaux européens** (A1, A2…). Elle indique la part du programme de grammaire couverte à chaque niveau, sans prétendre certifier un niveau.

- **Objectif du jour** (option du cours, `daily_goal`) : séance du jour en un geste, série qui pardonne un jour manqué, et un vrai point d'arrêt une fois l'objectif atteint. Pas de classement, pas de vies à perdre, pas de message culpabilisant.

## Mise en ligne

- Hébergement sur **GitHub Pages**, déployé par GitHub Actions depuis `main`. Site discret : `noindex`, pas de lien public.

## Hors périmètre (pour l'instant)

Notifications, comptes, synchronisation, classements, publication sur un store, voix humaine enregistrée, traduction de l'interface.
Plus tard, en option : sauvegarde automatique vers le serveur de l'utilisateur.

## Commandes

- Tests du pipeline : `python3 -m pytest pipeline/tests -q`
- Lexiques de référence : `python3 pipeline/lexicon.py --fetch`
- Validation du contenu : `python3 pipeline/validate.py` (`--write` pour enregistrer les résultats et les statuts)
- Ajout d'exercices depuis un brouillon : `python3 pipeline/add_exercises.py brouillon.yaml --lang sr`
- Retours du relecteur humain : `python3 pipeline/apply_review.py retours.json`
- Enregistrements (à refaire dès qu'un texte serbe change, un test le vérifie) : `python3 pipeline/audio.py --list`, puis `--generate --engine <RHVoice-test>` ; installation du moteur dans `docs/architecture.md`
- Tests de l'appli : `cd app && npm test` et `npm run check`

## Où en est le cours

97 leçons de A1 à C1. Publiés : 570 exercices (R01 à R14 : alphabet et grammaire A1) et 25 textes à lire (T01 à T25, cinq par niveau). Les fiches R46 à R97 attendent la validation de la personne qui suit le cours. Non faits : exercices de R15 à R97, relecture par une personne qui parle serbe, contre-traduction. Programme : `content/sr/CLAUDE.md` ; comparaison avec les niveaux européens : `docs/niveaux.md`.
