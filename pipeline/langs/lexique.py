"""Outils communs aux lexiques de référence : téléchargement vérifié et recherche d'une forme."""

from __future__ import annotations

import hashlib
import urllib.request
from dataclasses import dataclass


class LexiconError(Exception):
    pass


def download(url: str, sha256: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as r:  # noqa: S310 (URL fixe)
        data = r.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != sha256:
        raise LexiconError(f"empreinte inattendue pour {url} : {digest}")
    return data


@dataclass
class FormCheck:
    form: str
    exists: bool
    lemma: str | None  # mot de base selon la table, None si la forme n'y est pas


class Lexicon:
    """Interroge les deux sources. `spell` et `lemmas` sont injectables pour les tests."""

    def __init__(self, spell, lemmas: dict[str, str], info: dict | None = None):
        self._spell = spell  # objet avec .lookup(mot) -> bool
        self._lemmas = lemmas
        self.info = info or {}
        self._cache: dict[str, bool] = {}

    def exists(self, form: str) -> bool:
        if form not in self._cache:
            self._cache[form] = bool(self._spell.lookup(form)) or bool(self._spell.lookup(form.lower()))
        return self._cache[form]

    def lemma(self, form: str) -> str | None:
        return self._lemmas.get(form) or self._lemmas.get(form.lower())

    def check(self, form: str) -> FormCheck:
        return FormCheck(form, self.exists(form), self.lemma(form))
