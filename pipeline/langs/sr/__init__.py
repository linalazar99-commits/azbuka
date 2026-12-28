"""Contrôles propres au serbe en cyrillique (cours content/sr/).

- alphabet : une leçon n'emploie que des lettres déjà vues (LETTERS), dans les mots, les fiches et les exercices ;
- écriture : pas de lettre latine cachée dans un mot cyrillique (а/a, с/c, р/p… se ressemblent), pas de lettre russe ;
- exercices sonores : pas de choix que l'oreille d'un débutant ne peut pas départager (ч/ћ, џ/ђ) ;
- grammaire A1 : accord (genre, nombre, cas), cas demandé par une préposition, objet à l'accusatif, personne du verbe,
  forme courte jamais en tête de phrase ;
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

# La table de spaCy ne contient presque aucune forme avec ж, ч ou ш (школу, чекам, живите…) : quand elle se tait, on
# s'en tient au dictionnaire orthographique. Quand elle donne un autre mot, l'écart est signalé.
SILENT_TABLE_OK = True

# Formes qui supposent une leçon déjà vue, même si le mot est connu avant : l'accusatif avec R10, le pluriel avec R11…
FORM_MIN_RULE = (
    ("sg.acc", "R10"), ("sg.loc", "R12"), ("sg.gen", "R13"), ("pl.", "R11"), ("part.", "R14"),
    ("pres.1", "R09"), ("pres.2", "R09"), ("pres.3pl", "R09"),
    ("m.sg.def", "R07"), ("m.sg.acc", "R10"), ("f.sg.acc", "R10"),
    ("m.sg.loc", "R12"), ("n.sg.loc", "R12"), ("f.sg.loc", "R12"),
    ("m.sg.gen", "R13"), ("n.sg.gen", "R13"), ("f.sg.gen", "R13"),
    ("m.pl", "R11"), ("f.pl", "R11"), ("n.pl", "R11"),
)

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
        for key, text in [("lemme", word.get("lemma", "")), *(word.get("forms") or {}).items()]:
            problems += [f"words {word.get('id')} : {p}" for p in script_problems(text)]
            if _LATIN.search(text):
                problems.append(f"words {word.get('id')} : « {text} » doit être écrit en cyrillique")
            if key.startswith(tuple(prefix for prefix, _ in FORM_MIN_RULE)):
                continue  # forme vue après l'alphabet (cas, pluriel, personnes…)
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
    "бакиним": "adjectif possessif de бака, au locatif pluriel",
    "Клужу": "Cluj, ville de Roumanie, au locatif",
    "двокреветна": "adjectif composé régulier : два + кревет", "једнокреветна": "adjectif composé régulier : један + кревет",
    "титл": "singulier de титлови, connu du dictionnaire", "хонораран": "masculin court de хонорарни",
    "чесници": "locatif de чесница, connu du dictionnaire", "презасићена": "пре + засићена",
    "претраживач": "formé sur претраживати", "претраживање": "nom verbal de претраживати",
    # féminins réguliers de noms de métier ou de fonction
    "пацијенткиња": "féminin de пацијент", "градоначелница": "féminin de градоначелник", "приправница": "féminin de приправник",
    # formes régulières de verbes que le dictionnaire ne donne qu'à d'autres personnes
    "усисавам": "présent de усисавати", "усисавај": "impératif de усисавати", "загађивати": "verbe du nom загађивање",
    "загађујем": "présent de загађивати", "преседнем": "présent de пресести", "Распаковали": "participe de распаковати",
    "штрајкујем": "présent de штрајковати", "Отплаћујемо": "présent de отплаћивати", "појефтинити": "infinitif : појефтини",
    "удвостручим": "présent de удвостручити", "оверим": "présent de оверити", "починим": "présent de починити",
    "устручавајте": "impératif de устручавати се", "прошапћем": "présent de прошаптати", "демантовало": "participe de демантовати",
    "огорчим": "présent de огорчити", "преувеличам": "présent de преувеличати",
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
    """Chaque mot serbe des fiches, du glossaire et des textes existe dans l'une des deux sources (dictionnaire
    orthographique, ou table de lemmes tirée de srLex). Aucune des deux ne juge le sens."""
    problems = []
    for item in [*content.get("rules", []), *content.get("glossary", [])]:
        words = {w for text in _sheet_strings(item) for w in _SHEET_WORD.findall(text.replace("*", ""))}
        problems += [f"fiche {item.get('id')} : « {w} » absent du dictionnaire de référence"
                     for w in sorted(words) if w not in SHEET_WORDS_OK and not lexicon.exists(w) and lexicon.lemma(w) is None]
    return problems


# Mots justes des textes à lire que les deux sources ignorent.
TEXT_WORDS_OK = {
    "окречимо": "présent de окречити", "заказујете": "présent de заказивати", "кашљете": "présent de кашљати",
    "зарежао": "participe de зарежати", "застаревају": "présent de застаревати", "утрче": "présent de утрчати",
    "вежбаћу": "futur de вежбати", "штрецнуло": "participe de штрецнути",
    "цимерка": "féminin de цимер", "приповедачица": "féminin de приповедач", "кнедла": "mot courant, du même nom que le plat",
    "прихватилиште": "nom formé sur прихватити", "прихватилишта": "génitif de прихватилиште",
    "савладавање": "nom verbal de савладавати", "савладавању": "locatif de савладавање",
    "ослобађајућој": "locatif de ослобађајући (ослобађајућа пресуда : terme juridique)", "калкулатору": "locatif de калкулатор", "закомпликовао": "participe de закомпликовати", "квачице": "accusatif pluriel de квачица",
    "изостављају": "présent de изостављати", "извештавали": "participe de извештавати", "непримерени": "не + примерени",
    "Стефановићу": "nom propre : Вук Стефановић Караџић, au datif",
}


def check_text_words(text: dict, lexicon) -> list[str]:
    """Mots serbes d'un texte : écrits en cyrillique, présents dans le dictionnaire ; mot de base des mots à apprendre."""
    serbian = [text["title"], *(s["target"] for p in text["paragraphs"] for s in p), *(x for w in text["words"] for x in (w["form"], w["lemma"]))]
    problems = [f"« {t} » doit être écrit en cyrillique" for t in serbian if _LATIN.search(t)]
    everything = [*serbian, *(x for q in text["questions"] for x in (q["question"], *q["choices"], q["explanation"]))]
    problems += [p for t in everything for p in script_problems(t)]
    words = {w for t in everything for w in _SHEET_WORD.findall(t)}
    problems += [f"« {w} » absent du dictionnaire de référence" for w in sorted(words)
                 if w not in TEXT_WORDS_OK and w not in SHEET_WORDS_OK and not lexicon.exists(w) and lexicon.lemma(w) is None]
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


# --------------------------------------------------------------------------- règle visée et grammaire A1

GOVERNS = {  # préposition → cas possibles du nom qui suit
    **{p: {"gen"} for p in ("без", "од", "из", "до", "код", "после", "пре", "поред", "испред", "због")},
    "у": {"acc", "loc"}, "на": {"acc", "loc"}, "о": {"loc"}, "за": {"acc"},
}
TRANSITIVE = {  # verbes A1 dont l'objet est à l'accusatif
    "имати", "куповати", "чекати", "видети", "читати", "пити", "јести", "волети", "гледати", "слушати", "носити",
    "желети", "кувати", "учити", "говорити", "писати", "знати", "разумети",
}
MOTION, STATIC = {"ићи", "доћи", "путовати"}, {"живети"}
DAYS = {"понедељак", "среда", "петак", "субота", "недеља", "викенд"}
BE = {"сам": "1sg", "си": "2sg", "је": "3sg", "смо": "1pl", "сте": "2pl", "су": "3pl",
      "нисам": "1sg", "ниси": "2sg", "није": "3sg", "нисмо": "1pl", "нисте": "2pl", "нису": "3pl"}
SHORT = {"сам", "си", "је", "смо", "сте", "су", "се"}
SUBJECTS = {"ја": "1sg", "ти": "2sg", "он": "3sg", "она": "3sg", "ми": "1pl", "ви": "2pl", "они": "3pl", "оне": "3pl"}
PRONOUN_FEATURES = {"он": {("m", "sg")}, "она": {("f", "sg")}, "то": {("n", "sg")}, "ја": {("m", "sg"), ("f", "sg")},
                    "ти": {("m", "sg"), ("f", "sg")}, "ми": {("m", "pl"), ("f", "pl")}, "ви": {("m", "pl")},
                    "они": {("m", "pl")}, "оне": {("f", "pl")}}
FEMININE_PLURAL = {"очи", "уши"}  # neutres au singulier (око, уво), féminins au pluriel


def _adj(a) -> tuple[str, str, str]:
    """« f.sg.acc » → (f, sg, acc) ; « m.sg » et « m.sg.def » → (m, sg, nom)."""
    parts = a.key.split(".")
    return parts[0], parts[1], parts[2] if len(parts) > 2 and parts[2] != "def" else "nom"


def _noun(a, token: str) -> tuple[str, str, str]:
    number, _, case = a.key.partition(".")
    return "f" if token in FEMININE_PLURAL else a.gender, number, case


class _Clause:
    """Une phrase analysée : pour chaque mot, ses lectures comme nom, adjectif et verbe."""

    def __init__(self, text: str, vocab: Vocabulary, order: int | None = None):
        self.toks = subtokens(text)
        groups = [vocab.analyses(t, order) or vocab.analyses(t) for t in self.toks]
        every = [vocab.analyses(t) for t in self.toks]
        self.known = [{_noun(a, t) for a in g if a.category == "nom"} for g, t in zip(groups, self.toks)]
        self.nouns = [{_noun(a, t) for a in g if a.category == "nom"} for g, t in zip(every, self.toks)]
        self.adjs = [{_adj(a) for a in g if a.category == "adjectif"} for g in every]
        self.verbs = [[a for a in g if a.category == "verbe"] for g in groups]
        self.other = [{a.category for a in g} for g in every]

    def lemmas(self) -> set[str]:
        return {a.lemma for g in self.verbs for a in g}

    def head(self, i: int) -> int | None:
        """Le nom d'un groupe « adjectif(s) + nom » qui commence en i."""
        while i < len(self.toks) and self.adjs[i] and not self.nouns[i]:
            i += 1
        return i if i < len(self.toks) and self.nouns[i] else None


def _clauses(sentence: str) -> list[str]:
    return re.split(r"(?<=[.?!…,;:])\s+", sentence)


def detect_rule(rule_id: str, sentence_analyses, toks: list[str]) -> bool | None:
    """La phrase montre-t-elle bien ce que la leçon enseigne ? None : pas encore de détecteur pour cette leçon."""
    if rule_id in LETTERS:  # au moins une des lettres de la leçon
        return any(c in LETTERS[rule_id] for t in toks for c in t)
    nouns = [{a.key for a in g if a.category == "nom"} for g in sentence_analyses]
    verbs = [{a.key for a in g if a.category == "verbe"} for g in sentence_analyses]
    adjs = [any(a.category == "adjectif" for a in g) for g in sentence_analyses]
    lemmas = {a.lemma for g in sentence_analyses for a in g if a.category == "verbe"}
    if rule_id == "R07":  # adjectif ou possessif à côté d'un nom, ou attribut
        return any(adjs) and any(nouns)
    if rule_id == "R08":
        return bool(lemmas & {"бити", "је"})
    if rule_id == "R09":
        return any(k.startswith("pres.") for g, keys in zip(sentence_analyses, verbs) for k in keys if "је" not in {a.lemma for a in g})
    if rule_id == "R10":
        return any("sg.acc" in k for k in nouns) and bool(lemmas & (TRANSITIVE | {"немати"}) or {"за", "молим"} & set(toks))
    if rule_id == "R11":
        return any(any(x.startswith("pl.") for x in k) and "sg.nom" not in k for k in nouns)
    if rule_id == "R12":
        return bool({"кући", "куда"} & set(toks)) or any(
            t in ("у", "на", "о") and any(k & {"sg.loc", "sg.acc"} for k in nouns[i + 1:i + 4]) for i, t in enumerate(toks))
    if rule_id == "R13":
        return any("sg.gen" in k for k in nouns)
    if rule_id == "R14":
        return any(x.startswith("part.") for k in verbs for x in k)
    return None


def check_agreement(sentence: str, vocab: Vocabulary, rep: ExerciseReport, order: int | None = None):
    """Grammaire de niveau A1, phrase par phrase. Chaque contrôle laisse passer ce qu'il ne sait pas juger."""
    for part in _clauses(sentence):
        c = _Clause(part, vocab, order)
        for check in (_check_epithets, _check_attributes, _check_prepositions, _check_objects, _check_person, _check_short_forms):
            for message in check(c):
                rep.add("erreur", message)


def _check_epithets(c: _Clause):
    """« нова књига », « мог брата » : même genre, même nombre, même cas."""
    for i, t in enumerate(c.toks):
        if not c.adjs[i] or c.nouns[i] or (t == "ово" and i and c.toks[i - 1] in ("је", "су")):  # « Чија је ово књига? »
            continue
        head = c.head(i)
        if head is not None and "adverbe" in c.other[i] and any(case == "gen" for _, _, case in c.nouns[head]):
            continue  # « мало воде » : un peu d'eau
        if head is not None and not c.adjs[i] & c.nouns[head]:
            yield f"accord : « {t} » ne s'accorde pas avec « {c.toks[head]} »"


def _subjects(c: _Clause, positions, number: str) -> list[tuple[str, set]]:
    out = []
    for j in positions:
        t = c.toks[j]
        if t in PRONOUN_FEATURES:
            out.append((t, PRONOUN_FEATURES[t]))
        elif j and c.toks[j - 1] in GOVERNS:
            continue
        else:
            found = {(g, n) for g, n, case in c.nouns[j] if case == "nom" and n == number}
            if found:
                out.append((t, found))
    return out


def _check_attributes(c: _Clause):
    """« Кафа је добра », « Деца су мала » ; participe passé : « Мама је радила »."""
    for i, t in enumerate(c.toks):
        be = next((j for j in range(i - 1, max(-1, i - 3), -1) if c.toks[j] in BE), None)
        if c.adjs[i] and not c.nouns[i] and c.head(i) is None and be is not None and t not in ("један",):
            number = BE[c.toks[be]][1:]
            subjects = _subjects(c, range(be - 1, -1, -1), number)
            if subjects and not any((g, n) in subjects[0][1] for g, n, case in c.adjs[i] if case == "nom"):
                yield f"accord : « {t} » ne s'accorde pas avec « {subjects[0][0]} »"
            elif not subjects and not any(n == number for _, n, case in c.adjs[i] if case == "nom"):
                yield f"accord : « {t} » n'est pas au bon nombre après « {c.toks[be]} »"
        parts = {tuple(a.key.split(".")[1:3]) for a in c.verbs[i] if a.key.startswith("part.")}
        if parts:
            aux = [BE[x][1:] for x in c.toks if x in BE]
            numbers = set(aux) or {"sg", "pl"}
            if aux and not any(n in numbers for _, n in parts):
                yield f"accord : le participe « {t} » n'est pas au bon nombre"
                continue
            spoken = {BE[x][0] for x in c.toks if x in BE} & {"1", "2"}  # « гледала сам филм » : le sujet est « ја »
            takes_object = any(a.lemma in TRANSITIVE for a in c.verbs[i])
            candidates = [j for j in range(len(c.toks)) if j != i and (c.toks[j] in PRONOUN_FEATURES or not (
                spoken or (j > i and takes_object and any(case == "acc" for _, _, case in c.nouns[j]))))]
            subjects = [s for n in numbers for s in _subjects(c, candidates, n)]
            if subjects and not any(parts & features for _, features in subjects):
                yield f"accord : le participe « {t} » ne s'accorde pas avec « {subjects[0][0]} »"


def _check_prepositions(c: _Clause):
    """« без шећера », « у школи » / « у школу » : le cas demandé par la préposition, puis par le verbe."""
    places = []
    for i, t in enumerate(c.toks):
        head = c.head(i + 1) if t in GOVERNS else None
        if head is None:
            continue
        cases = {case for _, _, case in c.nouns[head]}
        if not cases & GOVERNS[t]:
            yield f"cas : « {t} » ne va pas avec « {c.toks[head]} » (attendu : {' ou '.join(sorted(GOVERNS[t]))})"
        elif t in ("у", "на") and c.toks[head] not in DAYS | {"суботу", "среду", "недељу"}:
            places.append((t, c.toks[head], cases))
    if len(places) != 1:
        return
    t, noun, cases = places[0]
    lemmas = c.lemmas()
    resting = lemmas & STATIC or (lemmas & {"бити", "је"} and not any(a.key.startswith("part.") for g in c.verbs for a in g))
    if lemmas & MOTION and "acc" not in cases:
        yield f"cas : on va « {t} » + accusatif, pas « {t} {noun} »"
    elif resting and not lemmas & MOTION and "loc" not in cases:
        yield f"cas : on est « {t} » + locatif, pas « {t} {noun} »"


def _check_objects(c: _Clause):
    """« Читам књигу », « Имам брата » : pas de nominatif après un verbe qui demande l'accusatif ; « нема » + génitif."""
    if c.toks[:1] == ["нема"] and (head := c.head(1)) is not None:
        if not any(case == "gen" for _, _, case in c.nouns[head]):
            yield f"cas : « нема » demande le génitif, pas « {c.toks[head]} »"
    for i, _t in enumerate(c.toks):
        if not any(a.lemma in TRANSITIVE | {"немати"} for a in c.verbs[i]):
            continue
        third = all(a.key in ("pres.3sg", "pres.3pl", "inf") or a.key.startswith("part.") for a in c.verbs[i])
        head = c.head(i + 1)
        before = [t for n in ("sg", "pl") for t, _ in _subjects(c, range(i), n)]
        object_first = any(case == "acc" for j in range(i) for _, _, case in c.nouns[j])
        if head is None or (third and (not before or object_first)):
            continue  # « Шта ради Ана? », « Српски учи ћерка » : à la 3e personne, le nom qui suit peut être le sujet
        if not any(case in ("acc", "gen") for _, _, case in c.nouns[head]):
            yield f"cas : l'objet « {c.toks[head]} » devrait être à l'accusatif"


def _check_person(c: _Clause):
    """« ја радим », « они раде »."""
    for i, t in enumerate(c.toks):
        if t not in SUBJECTS or (i and c.toks[i - 1] in ("и", "а", "да")):
            continue
        for j in range(i + 1, min(i + 5, len(c.toks))):
            if c.toks[j] in ("и", "а", "јер", "да"):
                break
            persons = {BE[c.toks[j]]} if c.toks[j] in BE else {a.key.split(".")[1] for a in c.verbs[j] if a.key.startswith("pres.")}
            if persons:
                if SUBJECTS[t] not in persons:
                    yield f"conjugaison : « {c.toks[j]} » ne va pas avec « {t} »"
                break


def _check_short_forms(c: _Clause):
    """сам, си, је, се… ne commencent jamais une phrase (sauf « Је ли…? »)."""
    if len(c.toks) > 1 and c.toks[0] in SHORT and c.toks[:2] != ["је", "ли"]:
        yield f"ordre : « {c.toks[0]} » ne peut pas être le premier mot"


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
