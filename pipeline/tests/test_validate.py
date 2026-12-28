"""Tests de validate.py : contrôles communs, avec des exercices volontairement faux.

Les contrôles propres au serbe (lettres vues, accords, sons, lexique) sont dans test_sr.py."""

import json
import shutil
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate as v  # noqa: E402
from schemas_util import ROOT  # noqa: E402

COURSE = ROOT / "content" / "sr"


# --------------------------------------------------------------------------- outils

@pytest.fixture
def content(tmp_path):
    """Copie du cours dans un dossier temporaire ; renvoie le dossier du cours."""
    dst = tmp_path / "content" / "sr"
    shutil.copytree(COURSE, dst)
    return dst


def base_exercise(**changes):
    ex = {
        "id": "E09000", "rule_id": "R05", "word_ids": ["W0097", "W0008", "W0011"], "type": "traduction_source_cible",
        "instruction": "Tradu în sârbă.", "target": "Мачка је тамо.", "translation": "Pisica este acolo.",
        "accepted_answers": ["Мачка је тамо."], "explanation": "Мачка = pisică.", "status": "valide",
        "review": {"lexicon": "non_fait", "back_translation": "non_fait", "reviewer": "ok", "human": "non_fait"},
    }
    ex.update(changes)
    return ex


def add_exercises(content_dir: Path, *exercises):
    path = content_dir / "exercises" / "R05.yaml"
    items = yaml.safe_load(path.read_text(encoding="utf-8")) + list(exercises)
    v.dump_exercises(path, items)
    reg_path = content_dir / "registre_ids.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    reg["exercises"] += [e["id"] for e in exercises if e["id"] not in reg["exercises"]]
    reg_path.write_text(json.dumps(reg), encoding="utf-8")


def messages(content_dir, ex_id="E09000"):
    problems, reports, _ = v.validate(content_dir)
    assert problems == []
    return [i.message for i in reports[ex_id].issues]


# --------------------------------------------------------------------------- le cours réel et le vocabulaire

def test_le_contenu_reel_ne_leve_aucune_erreur():
    problems, reports, _ = v.validate(COURSE)
    assert problems == []
    assert {i: r.issues for i, r in reports.items() if r.issues} == {}


def test_phrase_juste_sans_fausse_alerte(content):
    add_exercises(content, base_exercise())
    assert messages(content) == []


def test_mot_invente_refuse(content):
    add_exercises(content, base_exercise(target="Мачкица је тамо.", accepted_answers=["Мачкица је тамо."]))
    assert any("« мачкица » n'est pas dans le vocabulaire" in m for m in messages(content))


def test_variante_acceptee_aussi_controlee(content):
    add_exercises(content, base_exercise(accepted_answers=["Мачка је тамо.", "Мачкица је тамо."]))
    assert any("мачкица" in m for m in messages(content))


# --------------------------------------------------------------------------- cohérence des exercices

def test_trou_qui_ne_redonne_pas_la_phrase(content):
    add_exercises(content, base_exercise(type="phrase_a_trou", prompt="___ је тамо.", accepted_answers=["Дечак"]))
    assert any("ne redonne pas la phrase" in m for m in messages(content))


def test_trou_controle_dans_sa_phrase():
    ex = {"type": "phrase_a_trou", "target": "Мој пас је ту.", "prompt": "___ пас је ту.", "accepted_answers": ["Мој"]}
    assert v.target_sentences(ex) == ["Мој пас је ту.", "Мој пас је ту."]


def test_etiquettes_differentes_de_la_phrase(content):
    add_exercises(content, base_exercise(type="remise_en_ordre", tokens=["Мачка", "је", "ту"]))
    assert any("étiquettes" in m for m in messages(content))


def test_deux_bons_choix(content):
    add_exercises(content, base_exercise(type="choix_multiple", prompt="___ је тамо.", choices=["Мачка", "Дечак"],
                                         accepted_answers=["Мачка", "Дечак"]))
    assert any("exactement un bon choix" in m for m in messages(content))


def test_doublon(content):
    add_exercises(content, base_exercise(), base_exercise(id="E09001"))
    assert any("doublon de E09000" in m for m in messages(content, "E09001"))


def test_cedille_refusee(content):
    add_exercises(content, base_exercise(translation="Pisica cite\u015fte."))
    problems, _, _ = v.validate(content)
    assert any("interdit « ş »" in p for p in problems)


# --------------------------------------------------------------------------- statut et écriture

def test_statut_valide_exige_le_relecteur():
    rep = v.ExerciseReport("x", lexicon="ok")
    assert v.decide_status({"status": "a_relire", "review": {"reviewer": "ok"}}, rep) == "valide"
    assert v.decide_status({"status": "valide", "review": {"reviewer": "doute"}}, rep) == "a_relire"
    assert v.decide_status({"status": "rejete", "review": {"reviewer": "ok"}}, rep) == "rejete"


def test_ecart_ou_echec_bloquent():
    ok_review = {"status": "valide", "review": {"reviewer": "ok"}}
    assert v.decide_status(ok_review, v.ExerciseReport("x", lexicon="echec")) == "a_relire"
    assert v.decide_status(ok_review, v.ExerciseReport("x", back_translation="ecart")) == "a_relire"
    assert v.decide_status({"status": "valide", "review": {"reviewer": "ok", "human": "a_corriger"}},
                           v.ExerciseReport("x")) == "a_relire"


def test_write_repasse_en_relecture_un_exercice_faux(content):
    add_exercises(content, base_exercise(target="Мачкица је тамо.", accepted_answers=["Мачкица је тамо."]))
    _, reports, _ = v.validate(content)
    v.write_back(content, reports)
    path = content / "exercises" / "R05.yaml"
    bad = next(e for e in yaml.safe_load(path.read_text(encoding="utf-8")) if e["id"] == "E09000")
    assert bad["status"] == "a_relire"
    assert any("мачкица" in n for n in bad["review"]["notes"])
    # l'en-tête du fichier est conservé, et le contenu reste valide
    assert path.read_text(encoding="utf-8").startswith("#")
    problems, _, _ = v.validate(content)
    assert problems == []


def test_mode_rapide_bloque_une_erreur(content, monkeypatch, capsys):
    add_exercises(content, base_exercise(target="Мачкица је тамо.", accepted_answers=["Мачкица је тамо."]))
    monkeypatch.setattr(sys, "argv", ["validate.py", "--content", str(content.parent), "--quick", "x"])
    assert v.main() == 1
    assert "мачкица" in capsys.readouterr().err


# --------------------------------------------------------------------------- cours sans module de langue

def minimal_course(root: Path, code="es") -> Path:
    """Un petit cours d'espagnol, sans module pipeline/langs/es/ : seuls les contrôles communs."""
    d = root / code
    (d / "rules").mkdir(parents=True)
    (d / "exercises").mkdir()
    (d / "langue.yaml").write_text(
        f"language: {code}\nsource_language: fr\nname: Espagnol\nspeech_lang: es-ES\nkeyboard: [ñ, á]\n", encoding="utf-8")
    rule = yaml.safe_load((ROOT / "content" / "sr" / "rules" / "R01.yaml").read_text(encoding="utf-8"))
    rule.update(id="R01", order=1, prerequisites=[], review_status="valide")
    (d / "rules" / "R01.yaml").write_text(yaml.safe_dump(rule, allow_unicode=True), encoding="utf-8")
    words = [
        {"id": "W0001", "lemma": "niño", "translations": ["enfant"], "category": "nom", "gender": "m",
         "available_from_rule": "R01", "forms": {"sg.def": "el niño"}},
        {"id": "W0002", "lemma": "comer", "translations": ["manger"], "category": "verbe",
         "available_from_rule": "R01", "forms": {"pres.3sg": "come"}},
    ]
    (d / "words.yaml").write_text(yaml.safe_dump(words, allow_unicode=True), encoding="utf-8")
    ex = base_exercise(id="E00001", rule_id="R01", word_ids=["W0001", "W0002"], target="El niño come.", accepted_answers=["El niño come."],
                       translation="L'enfant mange.")
    (d / "exercises" / "R01.yaml").write_text(yaml.safe_dump([ex], allow_unicode=True, sort_keys=False), encoding="utf-8")
    (d / "registre_ids.json").write_text(
        json.dumps({"rules": ["R01"], "words": ["W0001", "W0002"], "exercises": ["E00001"]}), encoding="utf-8")
    return d


def test_cours_sans_module_controles_communs_seulement(tmp_path):
    d = minimal_course(tmp_path)
    problems, reports, content = v.validate(d)
    assert problems == []
    rep = reports["E00001"]
    # pas de détecteur de règle : ce n'est pas un doute, c'est un contrôle non fait (annoncé dans le rapport)
    assert rep.issues == []
    assert rep.lexicon == "non_fait"
    assert "Pas de lexique de référence" in rep.lexicon_notes[0]
    assert "Contrôles non faits" in v.report_text(problems, reports, content)
    assert v.decide_status({"status": "a_relire", "review": {"reviewer": "ok"}}, rep) == "valide"


def test_cours_sans_module_controle_le_vocabulaire(tmp_path):
    d = minimal_course(tmp_path)
    path = d / "exercises" / "R01.yaml"
    items = yaml.safe_load(path.read_text(encoding="utf-8"))
    items[0]["target"] = items[0]["accepted_answers"][0] = "El niño bebe."
    path.write_text(yaml.safe_dump(items, allow_unicode=True, sort_keys=False), encoding="utf-8")
    _, reports, _ = v.validate(d)
    assert any("« bebe » n'est pas dans le vocabulaire" in i.message for i in reports["E00001"].issues)


# --------------------------------------------------------------------------- textes à lire

def base_text(**changes):
    text = {
        "id": "T90", "level": "A1", "order": 90, "title": "Мачка", "title_translation": "Pisica", "rules": ["R07"],
        "paragraphs": [[{"target": "Мачка је тамо.", "translation": "Pisica este acolo."}, {"target": "Она спава.", "translation": "Ea doarme."}]],
        "words": [{"form": "Мачка", "lemma": "мачка", "translation": "pisică"}],
        "questions": [{"question": "Unde este pisica?", "choices": ["Acolo", "Aici"], "answer": "Acolo", "explanation": "Мачка је тамо."}],
        "status": "a_relire", "review": {"lexicon": "non_fait", "reviewer": "ok", "human": "non_fait"},
    }
    return {**text, **changes}


def text_notes(**changes):
    return v.check_text(base_text(**changes), {"R07"}, v.langs.load("sr"))


def test_texte_juste_sans_remarque():
    assert text_notes() == []


@pytest.mark.parametrize("changes, expected", [
    ({"rules": ["R99"]}, "leçon R99 inconnue"),
    ({"words": [{"form": "пас", "lemma": "пас", "translation": "câine"}]}, "n'est pas dans le texte"),
    ({"words": [{"form": "Мачка", "lemma": "мачка", "translation": "pisică"}, {"form": "спава", "lemma": "мачка", "translation": "a dormi"}]}, "deux fois"),
    ({"questions": [{"question": "Unde?", "choices": ["Aici", "Sus"], "answer": "Acolo", "explanation": "Тамо."}]}, "n'est pas dans les choix"),
    ({"paragraphs": [[{"target": "Мачка је тамо.", "translation": "a"}, {"target": "Мачка је тамо.", "translation": "b"}]]}, "phrase en double"),
])
def test_texte_faux_signale(changes, expected):
    assert any(expected in n for n in text_notes(**changes))


def test_un_texte_n_est_publie_que_relu_et_sans_remarque():
    assert v.decide_text_status(base_text(), []) == "valide"
    assert v.decide_text_status(base_text(), ["remarque"]) == "a_relire"
    assert v.decide_text_status(base_text(review={"reviewer": "non_fait"}), []) == "a_relire"
    assert v.decide_text_status(base_text(review={"reviewer": "ok", "human": "a_corriger"}), []) == "a_relire"
    assert v.decide_text_status(base_text(status="rejete"), []) == "rejete"
