# Azbuka

Une petite appli pour apprendre à lire le **serbe en cyrillique**, à partir du **roumain** : on écoute un mot (enregistré dans l'appli), on le reconnaît, on l'écrit, on le comprend. 97 leçons de A1 à C1 (alphabet, grammaire, vocabulaire), 570 exercices pour l'alphabet et la grammaire A1 (R01 à R14), et 25 textes à lire et à écouter, cinq par niveau. Les exercices des leçons suivantes viendront ensuite. Hors ligne après la première ouverture, sans compte ni serveur.

- Règles du projet : [`CLAUDE.md`](CLAUDE.md), et celles du cours : [`content/sr/CLAUDE.md`](content/sr/CLAUDE.md)
- Fonctionnement : [`docs/architecture.md`](docs/architecture.md)
- Ce que chaque niveau demande et ce que le cours couvre : [`docs/niveaux.md`](docs/niveaux.md)

La base technique (appli, contrôles, formats) vient de [FreeLingo](https://github.com/ZeM0nBou/FreeLingo). Les deux applis sont indépendantes : chacune a son adresse, ses réglages et sa progression.

## Lancer l'appli en local

```bash
pip install -r pipeline/requirements.txt
cd app && npm install && npm run dev
```

## Tout dans un seul fichier (ordinateur)

```bash
cd app && BASE_PATH=./ npm run build && cd ..
python3 pipeline/single_file.py app/dist Azbuka.html
```

`Azbuka.html` (environ 63 Mo, sons compris) s'ouvre d'un double-clic, sans réseau ni installation. La progression reste dans le navigateur, liée à ce fichier : ne pas le déplacer ni le renommer, et exporter une sauvegarde de temps en temps. Essayé avec Chromium seulement. Sur téléphone, passer par l'adresse GitHub Pages : un fichier local n'y garde pas toujours la progression.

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
