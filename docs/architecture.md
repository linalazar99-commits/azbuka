# Fonctionnement

Deux parties séparées, liées par un contrat (`schemas/*.schema.json`).

1. **Contenu et contrôles** : `content/sr/` (écrit à la main en YAML) et `pipeline/` (scripts Python qui vérifient le contenu et produisent du JSON).
2. **Appli** : `app/` (Vite, TypeScript, Svelte, vite-plugin-pwa, Dexie, ts-fsrs). Elle ne lit que `app/public/content/index.json` et `sr.json`, produits par le pipeline et non commités.

```
content/sr/        langue.yaml, words.yaml, glossaire.yaml, rules/, exercises/, texts/, registre_ids.json, lexique_homographes.yaml
pipeline/          build.py, validate.py, add_exercises.py, review_page.py, apply_review.py, back_translate.py, lexicon.py, audio.py, single_file.py
pipeline/langs/    lexique.py (outils communs), generic.py (valeurs par défaut), sr/ (contrôles du serbe)
schemas/           formats du contenu et de la sauvegarde
app/src/           écrans (components/) et logique (lib/)
```

## Vie d'un exercice

1. Un brouillon compact est développé par `add_exercises.py` : id suivant du registre, mots utilisés, choix, réponses acceptées. Statut `a_relire`.
2. `validate.py` vérifie (et, pour les fiches, que chaque mot serbe est dans le dictionnaire) : schéma, ids, doublons, vocabulaire, lettres déjà vues, écriture (pas de lettre latine dans un mot cyrillique), accord en genre, commande avec « молим », sons trop proches, existence des mots dans le dictionnaire.
3. Le sous-agent `relecteur-serbe` relit avec un contexte vierge. Sans doute de sa part, `review.reviewer` passe à `ok`.
4. `validate.py --write` rend `valide` ce qui passe tout. Seuls les exercices `valide` sont publiés.
5. Une personne qui parle serbe et roumain peut remplir la page `app/public/relecture/sr/`. Ses retours sont relus par `apply_review.py`.

Lexique de référence (`lexicon.py --fetch`, non commité, vérifié par empreinte) : dictionnaire orthographique `dictionary-sr` (la forme existe-t-elle ?) et table de lemmes de spaCy (indicative : ses écarts justifiés sont dans `lexique_homographes.yaml`).

## Appli

- **Types sonores** : `ecoute_choix` (entendre, choisir le mot écrit), `lecture_son` (lire, choisir le son), `dictee` (entendre, écrire avec le clavier cyrillique, limité aux lettres déjà vues). Le son vient d'abord d'un enregistrement livré avec l'appli (`app/public/audio/`, fabriqué par `pipeline/audio.py` : un paquet MP3 par leçon et par texte, et `index.json` qui dit où commence chaque son), sinon de la voix de l'appareil (Web Speech API, `sr-RS`). Si rien ne sort en 3 secondes, ou après « Je n'entends rien », la lecture en lettres latines remplace le son.
- **Voix des enregistrements** : voix de synthèse « Dragana » de [RHVoice](https://github.com/RHVoice/RHVoice) (équipe serbe : Darko Milosevic, Zvonimir Stanecic), domaine public ([CC0](https://github.com/RHVoice/dragana-srp)). Pas de voix humaine, et aucune personne parlant serbe n'a encore écouté le résultat. Le moteur n'est pas dans ce dépôt. Pour refaire les sons : cloner RHVoice avec ses sous-modules `external/libs/boost/libs/*`, `external/libs/sonic`, `src/third-party/cldr`, `data/languages/Serbian`, `data/voices/dragana`, puis `scons languages=serbian audio_libs=` ; le programme est `build/linux/test/RHVoice-test` (variables `RHVOICE_DATA_PATH` et `LD_LIBRARY_PATH`).
- **Fiches sur téléphone** : un tableau trop large se resserre (on touche le mot au lieu de l'icône), puis devient une carte par ligne (`lib/fitTable.ts`). La traduction reste toujours visible.
- **Niveaux** : l'accueil montre d'abord les leçons du niveau en cours (A1 au départ) ; les boutons A1 à C1 changent ce choix.
- **Textes à lire** : onglet de l'accueil. Toucher une phrase la fait entendre et montre sa traduction et ses mots ; « Écouter » lit tout le texte ; questions de compréhension, puis tour de dix mots où une erreur revient plus tard (`TextReader.svelte`, `WordRound.svelte`, `lib/reading.ts`). Les mots travaillés comptent pour la journée.
- **Correction** : casse et ponctuation ignorées, diacritiques roumains oubliés tolérés avec un avertissement, variantes dans `accepted_answers`.
- **Progression** : base IndexedDB `azbuka-progress`, séparée du contenu ; réglages dans `localStorage` (`azbuka-…`). Accès par l'interface `ProgressStore` seulement. Export et import en JSON.
- **Révisions** : FSRS, par un autre exercice de la même leçon.
- **Rythme** : `daily_goal` (8 réponses) valide la journée. Séance du jour en un geste, série qui pardonne un jour manqué, vrai point d'arrêt. Pas de classement, pas de vies, pas de message culpabilisant.
- **Hors ligne** : tout est mis en cache à la première ouverture ; une mise à jour attend un appui sur « Mettre à jour ».

## Formats

Les identifiants internes de format (`freelingo-content`, `freelingo-progress`…) sont ceux de FreeLingo, dont vient la base technique. Ils ne sont pas affichés ; les garder permet de reprendre ses améliorations. Toute évolution passe par le schéma, un numéro de version, une migration et un test. Versions actuelles : contenu 4 (textes à lire), sauvegarde 3 et base Dexie 3 (table `readings`) ; les sauvegardes plus anciennes s'importent toujours.
