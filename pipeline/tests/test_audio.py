"""Enregistrements : quels textes, quels noms de fichiers, et la fabrication avec un faux moteur de voix."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audio  # noqa: E402
from build import load_content  # noqa: E402
from schemas_util import ROOT  # noqa: E402


def test_cle_comme_dans_l_appli():
    # mêmes cas que app/tests/speech.test.ts
    assert audio.sound_key("Мама  је ту.") == "мама је ту"
    assert audio.sound_key("Ко је то?") == "ко је то?"


def test_chaque_mot_et_chaque_exercice_a_son_texte():
    content = load_content(audio.COURSE)
    keys = audio.texts(content)
    assert {audio.sound_key(w["lemma"]) for w in content["words"]} <= set(keys)
    assert {audio.sound_key(e["target"]) for e in content["exercises"] if e["status"] == "valide"} <= set(keys)
    assert all(audio.CYRILLIC.search(t) and "(" not in t and "*" not in t for t in keys.values())
    assert len({audio.file_name(k) for k in keys}) == len(keys)


def test_enregistrements_livres_complets():
    """S'il y a des enregistrements dans le dépôt, il n'en manque aucun et chaque fichier existe."""
    files = json.loads((audio.OUT / "index.json").read_text(encoding="utf-8"))
    if not files:
        pytest.skip("pas encore d'enregistrements : la voix de l'appareil est utilisée")
    assert set(files) == set(audio.texts(load_content(audio.COURSE)))
    assert all((audio.OUT / f).stat().st_size > 1000 for f in files.values())


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg absent")
def test_fabrication_avec_un_faux_moteur(tmp_path):
    engine = tmp_path / "moteur"
    engine.write_text('#!/bin/sh\ncat > /dev/null\nwhile [ "$1" != "-o" ]; do shift; done\n'
                      'ffmpeg -y -loglevel error -f lavfi -i "sine=frequency=300:duration=0.6" "$2"\n', encoding="utf-8")
    engine.chmod(0o755)
    dest = tmp_path / "a.mp3"
    audio.record("мама", dest, str(engine), "x")
    assert dest.stat().st_size > 1000 and not dest.with_suffix(".wav").exists()
    kind = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(dest)],
                          capture_output=True, text=True)
    assert kind.stdout.strip() == "mp3"
