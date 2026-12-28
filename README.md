# Azbuka

Une petite appli pour apprendre à lire le **serbe en cyrillique**, à partir du **roumain** : on écoute un mot (enregistré dans l'appli), on le reconnaît, on l'écrit, on le comprend. L'alphabet est complet (six leçons, 30 lettres, 123 mots, 281 exercices) ; 39 leçons de grammaire, de A1 à C1, sont écrites, leurs exercices viendront ensuite. Hors ligne après la première ouverture, sans compte ni serveur.

- Règles du projet : [`CLAUDE.md`](CLAUDE.md), et celles du cours : [`content/sr/CLAUDE.md`](content/sr/CLAUDE.md)
- Fonctionnement : [`docs/architecture.md`](docs/architecture.md)

La base technique (appli, contrôles, formats) vient de [FreeLingo](https://github.com/ZeM0nBou/FreeLingo). Les deux applis sont indépendantes : chacune a son adresse, ses réglages et sa progression.

## Lancer l'appli en local

```bash
pip install -r pipeline/requirements.txt
cd app && npm install && npm run dev
```

## Tests

```bash
python3 -m pytest pipeline/tests -q
python3 pipeline/lexicon.py --fetch && python3 pipeline/validate.py
cd app && npm test && npm run check
```

## Mise en ligne (GitHub Pages)

À faire une seule fois, dans le dépôt GitHub : **Settings → Pages → Source : GitHub Actions**. Ensuite, chaque mise à jour de `main` est testée puis publiée à l'adresse `https://<compte>.github.io/<nom du dépôt>/`. Le site demande aux moteurs de recherche de ne pas l'indexer.

## Contre-traduction (facultative)

Copier `.env.example` en `.env` et choisir un fournisseur (par exemple une instance LibreTranslate). Sans fournisseur, ce contrôle est marqué `non_fait`.
