"""Contrôles propres au serbe (pipeline/langs/sr/) et exercices sonores, avec des erreurs volontaires.

Les exercices de ces tests sont des essais : ils ne font pas partie du cours."""

import json
import shutil
import sys
from pathlib import Path

import functools

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import add_exercises as add  # noqa: E402
import langs  # noqa: E402
import validate as v  # noqa: E402
from langs import sr  # noqa: E402
from langs.lexique import Lexicon, LexiconError  # noqa: E402
from langs.sr.lexicon import read_dic  # noqa: E402
from schemas_util import ROOT, errors  # noqa: E402

COURSE = ROOT / "content" / "sr"


@pytest.fixture
def content(tmp_path):
    """Copie du cours sans ses exercices : chaque test y met le sien."""
    dst = tmp_path / "content" / "sr"
    shutil.copytree(COURSE, dst, ignore=shutil.ignore_patterns("exercises"))
    reg = dst / "registre_ids.json"
    data = json.loads(reg.read_text(encoding="utf-8"))
    reg.write_text(json.dumps({**data, "exercises": []}, ensure_ascii=False), encoding="utf-8")
    return dst


def exercise(**changes):
    ex = {
        "id": "E09000", "rule_id": "R02", "word_ids": ["W0020"], "type": "ecoute_choix",
        "instruction": "Ascultă, apoi alege ce ai auzit.", "target": "рука", "translation": "mână",
        "choices": ["рука", "храна", "нос"], "accepted_answers": ["рука"], "explanation": "Р se citește r.",
        "status": "a_relire",
        "review": {"lexicon": "non_fait", "back_translation": "non_fait", "reviewer": "ok", "human": "non_fait"},
    }
    ex.update(changes)
    return ex


def report(content_dir, ex, **kw):
    path = content_dir / "exercises" / f"{ex['rule_id']}.yaml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(yaml.safe_dump([ex], allow_unicode=True), encoding="utf-8")
    reg = content_dir / "registre_ids.json"
    data = json.loads(reg.read_text(encoding="utf-8"))
    data["exercises"] = [ex["id"]]
    reg.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    problems, reports, _ = v.validate(content_dir, **kw)
    assert problems == []
    return reports[ex["id"]]


def messages(content_dir, ex):
    return [i.message for i in report(content_dir, ex).issues]


def edit(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


# --------------------------------------------------------------------------- le cours réel

def test_le_cours_reel_est_correct():
    problems, _, _ = v.validate(COURSE)
    assert problems == []


def test_les_six_lecons_couvrent_tout_l_alphabet_une_seule_fois():
    letters = "".join(sr.LETTERS.values())
    assert len(letters) == 30 and set(letters) == set(sr.LATIN)


def test_chaque_mot_du_cours_est_dans_la_fiche_de_sa_lecon():
    """On n'exerce que des mots montrés dans la fiche (tableaux, exemples ou explication)."""
    data = v.load_content(COURSE)
    for rule in data["rules"]:
        text = " ".join(sr._strings(rule)).replace("*", "").lower()
        seen = set(v.tokens(text))
        for w in data["words"]:
            if w["available_from_rule"] != rule["id"]:
                continue
            forms = {t for f in [w["lemma"], *w["forms"].values()] for t in v.tokens(f)}
            assert forms & seen, f"{w['id']} {w['lemma']} absent de la fiche {rule['id']}"


# --------------------------------------------------------------------------- alphabet

def test_chaque_mot_est_entendu_et_compris():
    """Le but du cours : chaque mot est travaillé à l'oreille, et aussi pour son sens (leçons qui ont leurs exercices)."""
    content = v.load_content(COURSE)
    ready = {e["rule_id"] for e in content["exercises"]}
    heard, understood = set(), set()
    for e in content["exercises"]:
        (heard if e["type"] in v.SOUND_TYPES else understood).update(e["word_ids"])
    words = {w["id"]: w["lemma"] for w in content["words"] if w["available_from_rule"] in ready}
    assert [lemma for i, lemma in words.items() if i not in heard] == []
    assert [lemma for i, lemma in words.items() if i not in understood] == []


def test_expression_comptee_seulement_si_elle_est_entiere():
    """L'aide de « Џем је добар » ne doit pas montrer « добар дан : bună ziua »."""
    vocab = v.make_vocabulary(v.load_content(COURSE), langs.load("sr"))
    order = vocab.order_of("R06")
    assert "W0045" in add.word_ids("Добар дан!", vocab, order)
    assert add.word_ids("Џем је добар.", vocab, order) == ["W0121", "W0008", "W0042"]
    assert add.word_ids("ноћ", vocab, order) == ["W0108"]


@pytest.mark.parametrize("cyrillic, latin", [
    ("Књига", "Knjiga"), ("љубав", "ljubav"), ("ЉУБАВ", "LJUBAV"), ("Џем је добар.", "Džem je dobar."),
    ("Ђак", "Đak"), ("РЕСТОРАН", "RESTORAN"), ("Где је пошта?", "Gde je pošta?"),
])
def test_translitteration(cyrillic, latin):
    assert sr.transliterate(cyrillic) == latin


def test_lettre_latine_cachee_reperee():
    assert sr.script_problems("мaма")  # « a » latin
    assert sr.script_problems("мама (mama)") == []


def test_lettre_russe_reperee():
    assert any("n'existe pas en serbe" in p for p in sr.script_problems("чай"))


def test_mot_avec_une_lettre_pas_encore_vue_refuse(content):
    edit(content / "words.yaml", "{id: W0040, lemma: да, translations: [da], category: adverbe, available_from_rule: R03",
         "{id: W0040, lemma: да, translations: [da], category: adverbe, available_from_rule: R02")
    problems, _, _ = v.validate(content)
    assert any("« д », pas encore vue en R02" in p for p in problems)


def test_fiche_avec_une_lettre_pas_encore_vue_refusee(content):
    edit(content / "rules" / "R01.yaml", "target: Мама је тамо.", "target: Мама је добра.")
    problems, _, _ = v.validate(content)
    assert any("rules R01 : « д » n'est pas encore vue" in p for p in problems)


def test_glossaire_avec_une_lettre_pas_encore_vue_refuse(content):
    edit(content / "glossaire.yaml", "Varianta sârbească are 30 de litere.", "Varianta sârbească se numește ћирилица.")
    problems, _, _ = v.validate(content)
    assert any("glossaire alfabet_chirilic : « ћ » n'est pas encore vue en R01" in p for p in problems)


def test_mauvaise_ecriture_latine_refusee(content):
    edit(content / "rules" / "R05.yaml", "[улица, ulica, stradă]", "[улица, ulița, stradă]")
    problems, _, _ = v.validate(content)
    assert any("s'écrit « ulica » en latin" in p for p in problems)


def test_texte_lu_a_voix_haute_en_latin_refuse(content):
    edit(content / "rules" / "R01.yaml", "target: Ко је то?", "target: Ko je to?")
    problems, _, _ = v.validate(content)
    assert any("doit être en cyrillique" in p for p in problems)


# --------------------------------------------------------------------------- exercices sonores

def test_exercice_sonore_juste_sans_fausse_alerte(content):
    assert messages(content, exercise()) == []
    assert messages(content, exercise(type="lecture_son")) == []


def test_dictee_sans_choix(content):
    ex = exercise(type="dictee")
    del ex["choices"]
    assert errors("exercise", ex) == []
    assert messages(content, ex) == []


@pytest.mark.parametrize("kind", ["ecoute_choix", "lecture_son"])
def test_choix_obligatoires(kind):
    ex = exercise(type=kind)
    del ex["choices"]
    assert errors("exercise", ex)


def test_bon_choix_absent(content):
    assert any("exactement un bon choix" in m for m in messages(content, exercise(choices=["храна", "нос"])))


def test_faux_mot_dans_les_choix(content):
    assert any("choix « рурка »" in m for m in messages(content, exercise(choices=["рука", "рурка"])))


def test_choix_avec_une_lettre_pas_encore_vue(content):
    msgs = messages(content, exercise(choices=["рука", "вода"]))
    assert any("pas encore vue(s) en R02 : д" in m for m in msgs)


def test_explication_avec_une_lettre_pas_encore_vue(content):
    msgs = messages(content, exercise(explanation="Р se citește r: рука. Apa este вода."))
    assert any("explication : lettre(s) pas encore vue(s) en R02 : д" in m for m in msgs)


def test_choix_trop_proches_a_l_oreille(content):
    """кућа / куча : même son pour un débutant. Le faux mot est signalé, et la paire aussi."""
    ex = exercise(rule_id="R06", word_ids=["W0107"], target="кућа", translation="casă",
                  choices=["кућа", "куча"], accepted_answers=["кућа"])
    assert any("ч/ћ" in m for m in messages(content, ex))


def test_brouillon_des_types_sonores():
    data = v.load_content(COURSE)
    lang = langs.load("sr")
    vocab = v.make_vocabulary(data, lang)
    ins = data["course"]["default_instructions"]

    def expand(**d):
        return add.expand({"target": "сок", "tr": "suc", "ex": "С = s.", **d}, "E09001", "R02", vocab, 2, lang, ins)

    listen = expand(t="ecoute", wrong=["сат", "нос"])
    assert listen["type"] == "ecoute_choix" and sorted(listen["choices"]) == ["нос", "сат", "сок"]
    assert listen["instruction"] == "Ascultă, apoi alege ce ai auzit." and listen["accepted_answers"] == ["сок"]
    assert expand(t="lecture", wrong=["сат"])["type"] == "lecture_son"
    dictation = expand(t="dictee")
    assert "choices" not in dictation
    for ex in (listen, dictation):
        assert errors("exercise", ex) == []


# --------------------------------------------------------------------------- accords

def translation_exercise(target, rule="R04"):
    return exercise(rule_id=rule, type="traduction_source_cible", target=target, accepted_answers=[target], translation="…")


@pytest.mark.parametrize("target", [
    "Кафа је добра.", "Филм је добар.", "Где је моја жена?", "Он је мој брат.", "То је мој тата.", "Београд је велики.",
    "Јаје је мало.", "Добар дан!", "Добро је, хвала. Где је мој телефон?",
])
def test_accords_justes(content, target):
    ex = translation_exercise(target)
    assert [m for m in messages(content, ex) if m.startswith("accord")] == []


@pytest.mark.parametrize("target", [
    "Кафа је добар.", "Где је мој жена?", "То је моја тата.", "Ауто је нова.", "Она је стар.",
])
def test_accords_faux_reperes(content, target):
    assert any(m.startswith("accord") for m in messages(content, translation_exercise(target)))


def test_commande_sans_accusatif_reperee(content):
    """« Пиво и вода, молим » : un Serbe dit « воду »."""
    ex = translation_exercise("Пиво и вода, молим.", rule="R03")
    assert any("il faut l'accusatif (воду)" in m for m in messages(content, ex))
    choice = exercise(rule_id="R03", target="Хлеб и млеко, молим.", accepted_answers=["Хлеб и млеко, молим."],
                      choices=["Хлеб и млеко, молим.", "Пиво и вода, молим."], explanation="И = și.")
    assert any("il faut l'accusatif (воду)" in m for m in messages(content, choice))


def test_commande_juste_sans_fausse_alerte(content):
    assert messages(content, translation_exercise("Хлеб и млеко, молим.", rule="R03")) == []


def test_lettre_de_la_lecon_obligatoire(content):
    ex = translation_exercise("То је мама.", rule="R02")
    assert any("la règle visée (R02) n'apparaît pas" in m for m in messages(content, ex))


# --------------------------------------------------------------------------- lexique

def test_ecart_de_lemme_justifie_et_non_justifie(content):
    spell = read_dic("3\nнова\nкафа\nје\n")
    ex = translation_exercise("Кафа је нова.")
    assert report(content, ex, lexicon=Lexicon(spell, {"нова": "нова"})).lexicon == "ok"  # noté dans la liste
    assert report(content, ex, lexicon=Lexicon(spell, {"нова": "новац"})).lexicon == "echec"  # la table a changé


def test_forme_absente_de_la_table_mais_justifiee(content):
    ex = translation_exercise("Ружа је жута.")
    assert report(content, ex, lexicon=Lexicon(read_dic("3\nружа\nје\nжута\n"), {})).lexicon == "ok"


def test_mot_absent_du_dictionnaire(content):
    ex = translation_exercise("Кафа је нова.")
    assert report(content, ex, lexicon=Lexicon(read_dic("2\nкафа\nје\n"), {"нова": "нова"})).lexicon == "echec"


def test_nom_propre_trouve_dans_le_dictionnaire():
    words = read_dic("2\nСрбија\nкафа\n")
    assert words.lookup("србија") and words.lookup("кафа")
    assert not words.lookup("београд")


def test_dictionnaire_avec_affixes_refuse():
    with pytest.raises(LexiconError):
        read_dic("1\nкафа/A\n")


def test_mot_de_fiche_absent_du_dictionnaire_repere():
    """La faute citée exprès (wrong), les terminaisons et les formes justifiées ne comptent pas."""
    sheet = {"id": "R07", "explanation": "**градови**, terminaison **-ама**, п → пљ",
             "typical_errors": [{"wrong": "гради", "right": "градова", "why": "x"}]}
    lexicon = Lexicon(read_dic("2\nградови\nкућа\n"), {})
    assert sr.check_sheets({"rules": [sheet], "glossary": []}, lexicon) == [
        "fiche R07 : « градова » absent du dictionnaire de référence"]


def test_programme_de_a1_a_c1():
    """Chaque leçon s'appuie sur des leçons déjà vues, et les niveaux montent dans l'ordre du programme."""
    rules = sorted(v.load_content(COURSE)["rules"], key=lambda r: r["order"])
    seen, levels = set(), []
    for rule in rules:
        assert set(rule["prerequisites"]) <= seen, rule["id"]
        seen.add(rule["id"])
        levels.append(rule["level"])
    assert levels == sorted(levels) and set(levels) == {"A1", "A2", "B1", "B2", "C1"}


# --------------------------------------------------------------------------- grammaire A1

@pytest.mark.parametrize("sentence, expected", [
    ("Ово је мој сестра.", "accord"), ("Имам нови књигу.", "accord"), ("Кафа је добар.", "accord"),
    ("Столови су нова.", "accord"), ("Мама је радио.", "accord"), ("Они су радио.", "accord"),
    ("Кафа без шећер.", "cas"), ("Причамо о књигу.", "cas"), ("Живим у Београд.", "cas"), ("Идем у школи.", "cas"),
    ("Мама је у кухињу.", "cas"), ("Имам сестра.", "cas"), ("Читам књига.", "cas"), ("Нема хлеб.", "cas"),
    ("Ја радиш данас.", "conjugaison"), ("Они ради у школи.", "conjugaison"), ("Ти је добар.", "conjugaison"),
    ("Сам Ана.", "ordre"), ("Се вратила касно.", "ordre"),
])
def test_faute_de_grammaire_a1_refusee(sentence, expected):
    assert any(m.startswith(expected) for m in grammar_errors(sentence)), sentence


@pytest.mark.parametrize("sentence", [
    "Ово је моја сестра.", "Имам нову књигу.", "Столови су нови.", "Мама је радила.", "Они су радили.",
    "Кафа без шећера.", "Причамо о књизи.", "Живим у Београду.", "Идем у школу.", "Мама је у кухињи.",
    "Имам сестру и брата.", "Нема хлеба.", "Шта ради Ана?", "Чија је ово књига?", "Да ли је Ана код куће?",
    "Врата су отворена.", "У суботу идем у биоскоп.", "Моја ћерка воли сладолед.", "Деца су мала.",
    "Ана и Марко су дошли.", "Синоћ сам гледала филм.", "Ја радим, а она спава.", "Твоје очи су плаве.",
    "Мој отац је лекар.", "Ниси била на послу.", "Вратила сам се касно.", "Да ли имате сладолед?", "Воз је дошао.",
])
def test_phrase_a1_juste_acceptee(sentence):
    assert grammar_errors(sentence) == [], sentence


@functools.lru_cache(maxsize=1)
def _vocabulary():
    from core import Vocabulary
    from langs import sr
    data = v.load_content(COURSE)
    return Vocabulary(data["words"], {r["id"]: r["order"] for r in data["rules"]}, sr.FORM_MIN_RULE)


def grammar_errors(sentence):
    from core import ExerciseReport
    from langs import sr
    rep = ExerciseReport("E00000")
    sr.check_agreement(sentence, _vocabulary(), rep)
    return [issue.message for issue in rep.issues]


def test_texte_a_lire_mots_controles():
    lexicon = sr.load_lexicon()
    if lexicon is None:
        pytest.skip("lexique de référence absent : lancer pipeline/lexicon.py --fetch")
    text = {"title": "Мачка", "paragraphs": [[{"target": "Мачка је тамо."}]], "words": [{"form": "Мачка", "lemma": "мачка"}],
            "questions": [{"question": "Unde?", "choices": ["Acolo"], "explanation": "Тамо."}]}
    assert sr.check_text_words(text, lexicon) == []
    assert any("маччка" in p for p in sr.check_text_words({**text, "paragraphs": [[{"target": "Моја маччка је тамо."}]]}, lexicon))
    assert any("cyrillique" in p for p in sr.check_text_words({**text, "paragraphs": [[{"target": "Мачка je тамо."}]]}, lexicon))
