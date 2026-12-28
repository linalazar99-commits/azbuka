"""Contrôles propres au serbe en cyrillique (cours content/sr/).

- alphabet : une leçon n'emploie que des lettres déjà vues (LETTERS), dans les mots, les fiches et les exercices ;
- écriture : pas de lettre latine cachée dans un mot cyrillique (а/a, с/c, р/p… se ressemblent), pas de lettre russe ;
- exercices sonores : pas de choix que l'oreille d'un débutant ne peut pas départager (ч/ћ, џ/ђ) ;
- accords simples : adjectif ou possessif et nom, attribut après « је » ;
- lexique de référence : dictionnaire Hunspell serbe + table de lemmes de spaCy (lexicon.py).
"""

from __future__ import annotations

import re

from core import SOUND_TYPES, TARGET_ANSWER_TYPES, ExerciseReport, Vocabulary, subtokens

NAME = "serbe"
HAS_RULE_DETECTORS = True

# Correspondance officielle entre les deux alphabets serbes, dans l'ordre de l'alphabet cyrillique (azbuka).
LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž", "з": "z", "и": "i",
    "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n", "њ": "nj", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "ћ": "ć", "у": "u", "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
}
# Lettres introduites par chaque leçon d'alphabet (les autres règles supposent tout l'alphabet connu).
LETTERS = {
    "R01": "аејкмот",
    "R02": "внрсух",
    "R03": "бдилп",
    "R04": "гжзф",
    "R05": "цчш",
    "R06": "ђћљњџ",
}
# En-tête des colonnes « alphabet latin » des fiches (écrites en roumain) : contrôlées lettre à lettre.
LATIN_HEADER = "Alfabetul latin"
# Sons très proches pour un débutant : pas dans deux choix d'un même exercice sonore.
CLOSE_SOUNDS = str.maketrans({"ћ": "ч", "ђ": "џ"})

_CYRILLIC = re.compile(r"[\u0400-\u04ff]")
_LATIN = re.compile(r"[A-Za-z\u00c0-\u024f]")
_WORD = re.compile(r"[^\W\d_]+")


# --------------------------------------------------------------------------- alphabet

def transliterate(text: str) -> str:
    """Écriture latine officielle : « Књига » → « Knjiga », « ЉУБАВ » → « LJUBAV »."""
    out = []
    for i, ch in enumerate(text):
        latin = LATIN.get(ch.lower())
        if latin is None:
            out.append(ch)
        elif ch == ch.lower():
            out.append(latin)
        else:
            around = text[i + 1:i + 2] or text[max(0, i - 1):i]
            capitals = around != around.lower()
            out.append(latin.upper() if capitals else latin[0].upper() + latin[1:])
    return "".join(out)


def known_letters(rule_id: str) -> set[str]:
    """Lettres déjà vues à cette leçon (toutes, après l'alphabet)."""
    if rule_id not in LETTERS:
        return set(LATIN)
    return {c for rid, letters in LETTERS.items() if rid <= rule_id for c in letters}


def script_problems(text: str) -> list[str]:
    """Mots qui mélangent les deux alphabets, et lettres cyrilliques qui n'existent pas en serbe."""
    out = []
    for word in _WORD.findall(text.replace("*", "")):
        if _CYRILLIC.search(word) and _LATIN.search(word):
            out.append(f"« {word} » mélange des lettres latines et cyrilliques")
        foreign = sorted({c for c in word.lower() if _CYRILLIC.match(c) and c not in LATIN})
        if foreign:
            out.append(f"« {word} » : {', '.join(foreign)} n'existe pas en serbe")
    return out


def unknown_letters(text: str, rule_id: str) -> list[str]:
    known = known_letters(rule_id)
    return sorted({c for c in text.lower() if c in LATIN and c not in known})


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value)


def _no_parentheses(text: str) -> str:
    return re.sub(r"\([^)]*\)", " ", text)


def _spoken_texts(rule: dict) -> list[str]:
    """Textes d'une fiche lus par la voix serbe : ils doivent être en cyrillique (hors parenthèses, non lues)."""
    out = [e["target"] for e in rule.get("examples", [])]
    out += [e["right"] for e in rule.get("typical_errors", [])]
    out += [p["example"] for p in rule.get("pronunciation", [])]
    for table in [rule.get("forms_table") or {}, *(rule.get("more_tables") or [])]:
        out += [row[c] for row in table.get("rows", []) for c in table.get("target_columns", []) if c < len(row)]
    return out


def check_content(content: dict) -> list[str]:
    problems = []
    course = content.get("course") or {}
    if course.get("transliteration") != LATIN:
        problems.append("langue.yaml : transliteration ne correspond pas à l'alphabet latin serbe officiel")

    glossary = {entry.get("id"): entry for entry in content.get("glossary", [])}
    for term_id, entry in glossary.items():
        for text in _strings(entry):
            problems += [f"glossaire {term_id} : {p}" for p in script_problems(text)]

    for word in content.get("words", []):
        rule_id = word.get("available_from_rule", "")
        for text in [word.get("lemma", ""), *(word.get("forms") or {}).values()]:
            problems += [f"words {word.get('id')} : {p}" for p in script_problems(text)]
            if _LATIN.search(text):
                problems.append(f"words {word.get('id')} : « {text} » doit être écrit en cyrillique")
            for letter in unknown_letters(text, rule_id):
                problems.append(f"words {word.get('id')} : « {text} » contient « {letter} », pas encore vue en {rule_id}")

    for rule in content.get("rules", []):
        rid = rule.get("id", "?")
        if rid in LETTERS and "".join(rule.get("letters") or []).lower() != LETTERS[rid]:
            problems.append(f"rules {rid} : « letters » doit valoir {', '.join(LETTERS[rid].upper())}")
        for text in _strings(rule):
            problems += [f"rules {rid} : {p}" for p in script_problems(text)]
            for letter in unknown_letters(text, rid):
                problems.append(f"rules {rid} : « {letter} » n'est pas encore vue ({text.strip()[:50]}…)")
        for term_id in rule.get("glossary_terms") or []:  # ouvert depuis la fiche : mêmes lettres que la leçon
            for text in _strings(glossary.get(term_id) or {}):
                for letter in unknown_letters(text, rid):
                    problems.append(f"glossaire {term_id} : « {letter} » n'est pas encore vue en {rid}, qui l'utilise")
        for text in _spoken_texts(rule):
            if _LATIN.search(_no_parentheses(text)):
                problems.append(f"rules {rid} : « {text} » est lu à voix haute et doit être en cyrillique")
        for table in [rule.get("forms_table") or {}, *(rule.get("more_tables") or [])]:
            if LATIN_HEADER not in table.get("headers", []):
                continue
            col = table["headers"].index(LATIN_HEADER)
            for row in table.get("rows", []):
                if transliterate(row[0]) != row[col]:
                    problems.append(f"rules {rid} : « {row[0]} » s'écrit « {transliterate(row[0])} » en latin, pas « {row[col]} »")
    return problems


# Formes justes que le dictionnaire ne connaît pas, et fragments cités dans une explication.
SHEET_WORDS_OK = {
    "написасте": "aoriste de написати, « vous » : forme régulière et rare",
    "пљ": "groupe de lettres cité dans l'explication du passif (п → пљ)",
}
_SHEET_WORD = re.compile(r"(?<![\w-])[\u0400-\u04ff]{2,}(?![\w-])")  # pas les terminaisons (« -ама »)


def _sheet_strings(node, key: str | None = None):
    """Textes d'une fiche, sauf les fautes citées exprès (typical_errors.wrong)."""
    if key == "wrong":
        return
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, value in node.items():
            yield from _sheet_strings(value, k)
    elif isinstance(node, list):
        for value in node:
            yield from _sheet_strings(value)


def check_sheets(content: dict, lexicon) -> list[str]:
    """Chaque mot serbe des fiches et du glossaire existe dans le dictionnaire (il ne juge pas le sens)."""
    problems = []
    for item in [*content.get("rules", []), *content.get("glossary", [])]:
        words = {w for text in _sheet_strings(item) for w in _SHEET_WORD.findall(text.replace("*", ""))}
        problems += [f"fiche {item.get('id')} : « {w} » absent du dictionnaire de référence"
                     for w in sorted(words) if w not in SHEET_WORDS_OK and not lexicon.exists(w)]
    return problems


def check_exercise(ex: dict, vocab: Vocabulary, rep: ExerciseReport, order: int | None = None):
    texts = [ex["target"], *(ex.get("choices") or []), *(ex.get("tokens") or [])]
    if ex["type"] in TARGET_ANSWER_TYPES:
        texts += ex["accepted_answers"]
    for text in dict.fromkeys(texts):
        for p in script_problems(text):
            rep.add("erreur", p)
        letters = unknown_letters(text, ex["rule_id"])
        if letters:
            rep.add("erreur", f"« {text} » : lettre(s) pas encore vue(s) en {ex['rule_id']} : {', '.join(letters)}")
    explanation = ex.get("explanation") or ""  # écrite en roumain, avec des mots serbes : mêmes lettres que la leçon
    for p in script_problems(explanation):
        rep.add("erreur", f"explication : {p}")
    letters = unknown_letters(explanation, ex["rule_id"])
    if letters:
        rep.add("erreur", f"explication : lettre(s) pas encore vue(s) en {ex['rule_id']} : {', '.join(letters)}")
    for text in dict.fromkeys(texts):
        check_request(text, vocab, rep, order)
    if ex["type"] in SOUND_TYPES:
        heard = [c.lower().translate(CLOSE_SOUNDS) for c in ex.get("choices") or []]
        if len(set(heard)) != len(heard):
            rep.add("doute", "deux choix ne diffèrent que par ч/ћ ou џ/ђ : trop proches à l'oreille pour un débutant")


# --------------------------------------------------------------------------- règle visée et accords

def detect_rule(rule_id: str, sentence_analyses, toks: list[str]) -> bool | None:
    """Leçon d'alphabet : la phrase contient au moins une des lettres de la leçon."""
    if rule_id in LETTERS:
        return any(c in LETTERS[rule_id] for t in toks for c in t)
    return None


PRONOUN_GENDER = {"он": "m", "она": "f", "то": "n"}


def _agrees(adjectives, genders: set[str]) -> bool:
    return any(a.key.split(".")[0] in genders for a in adjectives)


def check_agreement(sentence: str, vocab: Vocabulary, rep: ExerciseReport, order: int | None = None):
    """Accord en genre au nominatif singulier : « моја мама », « кафа је добра ». Chaque phrase est contrôlée à part."""
    for part in re.split(r"(?<=[.?!…])\s+", sentence):
        toks = subtokens(part)
        groups = [vocab.analyses(t, order) or vocab.analyses(t) for t in toks]
        nouns = [{a.gender for a in g if a.category == "nom"} for g in groups]
        adjs = [[a for a in g if a.category == "adjectif"] for g in groups]
        for i, t in enumerate(toks):
            if not adjs[i] or nouns[i]:
                continue
            nxt = i + 1
            while nxt < len(toks) and adjs[nxt] and not nouns[nxt]:
                nxt += 1
            if nxt < len(toks) and nouns[nxt]:  # épithète : « мој тата »
                if not _agrees(adjs[i], nouns[nxt]):
                    rep.add("erreur", f"accord : « {t} » ne s'accorde pas avec « {toks[nxt]} »")
                continue
            if i == 0 or toks[i - 1] != "је":
                continue
            for j in range(i - 2, -1, -1):  # attribut : « кафа је добра »
                genders = nouns[j] or ({PRONOUN_GENDER[toks[j]]} if toks[j] in PRONOUN_GENDER else set())
                if genders:
                    if not _agrees(adjs[i], genders):
                        rep.add("erreur", f"accord : « {t} » ne s'accorde pas avec « {toks[j]} »")
                    break


def check_request(sentence: str, vocab: Vocabulary, rep: ExerciseReport, order: int | None = None):
    """Commande avec « молим » : le nom est à l'accusatif. Un féminin en -а y change (вода → воду), les autres
    noms de choses non ; tant que l'accusatif n'est pas vu, « вода, молим » serait une faute enseignée."""
    for part in re.split(r"(?<=[.?!…])\s+", sentence):
        toks = subtokens(part)
        if "молим" not in toks or "је" in toks:
            continue
        for t in toks:
            for a in vocab.analyses(t, order) or vocab.analyses(t):
                if a.category == "nom" and a.gender == "f" and a.key == "sg.nom" and t.endswith("а"):
                    rep.add("erreur", f"« {t} » avec « молим » : il faut l'accusatif ({t[:-1]}у)")


# --------------------------------------------------------------------------- lexique de référence

def load_lexicon():
    from .lexicon import load

    return load()


def fetch_lexicon():
    from .lexicon import fetch

    return fetch()
