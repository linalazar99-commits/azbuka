"""Lexique de référence du serbe (cyrillique, prononciation ékavienne), pour vérifier les mots du contenu.

Deux sources libres, téléchargées une fois dans pipeline/cache/lexicon/sr/ (non commité) :

1. **dictionnaire orthographique serbe** (Hunspell, celui de LibreOffice et Firefox), paquet npm « dictionary-sr ».
   C'est une simple liste de 264 000 formes, sans règles d'affixes : on la lit directement.
2. **table de lemmes de spaCy** (paquet PyPI « spacy-lookups-data »), tirée du lexique srLex.
   Elle est peu sûre pour les mots courts (мама y est rattaché à « мам ») : les écarts
   justifiés sont listés dans content/sr/lexique_homographes.yaml.

Les fichiers sont vérifiés par leur empreinte SHA-256.
"""

from __future__ import annotations

import gzip
import io
import json
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from langs.lexique import Lexicon, LexiconError, download

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "pipeline" / "cache" / "lexicon" / "sr"

SOURCES = {
    "hunspell": {
        "description": "Dictionnaire orthographique serbe cyrillique (Hunspell), paquet npm dictionary-sr 4.0.0",
        "licence": "GPL-2.0 OU LGPL-2.1 OU MPL-1.1 OU CC-BY-SA-3.0",
        "url": "https://registry.npmjs.org/dictionary-sr/-/dictionary-sr-4.0.0.tgz",
        "sha256": "25c506a46b984227bdc1a64bfb2e8afd918fa9f84bfe1b28cc9619cc772ed53b",
    },
    "lemmes": {
        "description": "Table de lemmes serbes de spaCy (srLex), paquet PyPI spacy-lookups-data 1.0.5",
        "licence": "Apache-2.0",
        "url": "https://files.pythonhosted.org/packages/9f/9e/"
        "dae3acaacc7cbe8140acb181e09b9920f8b3ee81d2f1cd838d160c78f0c2/"
        "spacy_lookups_data-1.0.5-py2.py3-none-any.whl",
        "sha256": "466f21f087e4144bc93800679437ec5a17be7d0888734b1ba880b3ecb0978bc6",
    },
}

DIC, LEMMAS, INFO = "sr.dic", "sr_lemmes.json.gz", "sources.json"


class WordList:
    """Dictionnaire réduit à sa liste de formes (le .dic serbe n'a aucune règle d'affixe).

    Le contrôle cherche les mots en minuscules ; les noms propres y sont en majuscule (Србија, Београд)."""

    def __init__(self, words):
        self._words = set(words)

    def lookup(self, word: str) -> bool:
        return word in self._words or word.capitalize() in self._words


def read_dic(text: str) -> WordList:
    lines = text.splitlines()[1:]  # la première ligne est le nombre de mots
    if any("/" in line for line in lines):
        raise LexiconError("le dictionnaire serbe a maintenant des règles d'affixes : lexicon.py est à adapter")
    return WordList(line.strip() for line in lines if line.strip())


def fetch(cache: Path = CACHE) -> Path:
    """Télécharge et extrait les deux sources dans `cache`."""
    cache.mkdir(parents=True, exist_ok=True)

    src = SOURCES["hunspell"]
    with tarfile.open(fileobj=io.BytesIO(download(src["url"], src["sha256"])), mode="r:gz") as tar:
        member = tar.extractfile("package/index.dic")
        if member is None:
            raise LexiconError("package/index.dic absent de l'archive dictionary-sr")
        (cache / DIC).write_bytes(member.read())

    src = SOURCES["lemmes"]
    with zipfile.ZipFile(io.BytesIO(download(src["url"], src["sha256"]))) as whl:
        (cache / LEMMAS).write_bytes(whl.read("spacy_lookups_data/data/sr_lemma_lookup.json.gz"))

    info = {"date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": SOURCES}
    (cache / INFO).write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return cache


def load(cache: Path = CACHE) -> Lexicon | None:
    """None si le lexique n'a pas été téléchargé (le contrôle sera alors « non_fait »)."""
    if not all((cache / f).is_file() for f in (DIC, LEMMAS)):
        return None
    with gzip.open(cache / LEMMAS, "rt", encoding="utf-8") as f:
        lemmas = json.load(f)
    info = json.loads((cache / INFO).read_text(encoding="utf-8")) if (cache / INFO).is_file() else {}
    return Lexicon(read_dic((cache / DIC).read_text(encoding="utf-8")), lemmas, info)
