"""Brouillons compacts → exercices complets (pipeline/add_exercises.py)."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
import validate as v  # noqa: E402


@pytest.fixture
def content(tmp_path):
    """Copie du cours (content/sr/) ; renvoie son dossier."""
    dst = tmp_path / "content" / "sr"
    shutil.copytree(ROOT / "content" / "sr", dst)
    return dst


def run(content, draft, tmp_path):
    f = tmp_path / "brouillon.yaml"
    f.write_text(yaml.safe_dump(draft, allow_unicode=True), encoding="utf-8")
    return subprocess.run([sys.executable, str(ROOT / "pipeline" / "add_exercises.py"), str(f), "--content", str(content.parent)],
                          capture_output=True, text=True)


def test_brouillon_developpe(content, tmp_path):
    before = json.loads((content / "registre_ids.json").read_text(encoding="utf-8"))["exercises"]
    draft = {"rule": "R05", "exercises": [
        {"t": "choix", "target": "Дечак је ту.", "tr": "Băiatul este aici.", "gap": "Дечак", "wrong": ["Мачка", "Човек"],
         "ins": "Alege „băiatul”.", "ex": "Дечак = băiat."},
        {"t": "ordre", "target": "Моја мачка спава.", "tr": "Pisica mea doarme.", "ex": "Мачка = pisică."},
        {"t": "vers_source", "target": "Мачка је ту.", "tr": "Pisica este aici.", "also": ["Pisica e aici."], "ex": "Мачка = pisică."},
    ]}
    r = run(content, draft, tmp_path)
    assert r.returncode == 0, r.stderr
    reg = json.loads((content / "registre_ids.json").read_text(encoding="utf-8"))["exercises"]
    assert len(reg) == len(before) + 3
    items = {e["id"]: e for e in yaml.safe_load((content / "exercises" / "R05.yaml").read_text(encoding="utf-8"))}
    choix, ordre, lire = (items[i] for i in reg[-3:])
    assert choix["prompt"] == "___ је ту." and sorted(choix["choices"]) == ["Дечак", "Мачка", "Човек"]
    assert choix["accepted_answers"] == ["Дечак"] and choix["status"] == "a_relire"
    assert choix["review"]["reviewer"] == "non_fait"
    assert ordre["tokens"] == ["Моја", "мачка", "спава"]
    assert ordre["instruction"] == "Pune cuvintele în ordine ca să spui „Pisica mea doarme”."
    assert lire["accepted_answers"] == ["Pisica este aici.", "Pisica e aici."]
    assert lire["type"] == "traduction_cible_source" and len(lire["word_ids"]) == 3
    problems, reports, _ = v.validate(content)
    assert problems == []
    assert all(not reports[i].issues for i in reg[-3:])


def test_trou_absent_refuse(content, tmp_path):
    draft = {"rule": "R05", "exercises": [
        {"t": "trou", "target": "Мачка је ту.", "tr": "Pisica este aici.", "gap": "Дечак", "ins": "x", "ex": "y"}]}
    r = run(content, draft, tmp_path)
    assert r.returncode == 1 and "une seule fois" in r.stderr
