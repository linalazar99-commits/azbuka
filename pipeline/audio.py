#!/usr/bin/env python3
"""Enregistrements livrés avec l'appli : un fichier MP3 par texte serbe que l'appli peut faire entendre.

  python3 pipeline/audio.py --list                          textes à enregistrer, et ce qui manque
  python3 pipeline/audio.py --generate --engine <RHVoice-test>   crée les fichiers manquants

Voix : « Dragana » de RHVoice, domaine public (CC0), https://github.com/RHVoice/dragana-srp. Le moteur est un outil
installé à part ; seuls les sons produits sont dans le dépôt (app/public/audio/). Il faut aussi ffmpeg.
Un texte sans enregistrement est lu par la voix de l'appareil : l'appli marche même si cette étape n'est pas faite.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import load_content  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "content" / "sr"
OUT = ROOT / "app" / "public" / "audio"
CYRILLIC = re.compile(r"[\u0400-\u04ff]")


def clean(text: str) -> str:
    """Comme cleanForSpeech dans app/src/lib/speech.svelte.ts : ce qui est vraiment dit."""
    text = re.sub(r"\*\*?", "", text)
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"[«»“”\"]", " ", text)
    text = re.sub(r"\s*[→;:]\s*", ", ", text)
    text = re.sub(r"\s*/\s*", ", ", text)
    return re.sub(r"\s+", " ", text).strip(" ,")


def sound_key(text: str) -> str:
    """Comme soundKey dans app/src/lib/recordings.svelte.ts."""
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).lower())
    return re.sub(r"[\s.!…]+$", "", text).strip()


def texts(content: dict) -> dict[str, str]:
    """Clé → texte à dire, pour tout ce que l'appli peut faire entendre."""
    found: list[str] = [w["lemma"] for w in content["words"]]
    for ex in content["exercises"]:
        if ex["status"] == "valide":
            found += [ex["target"], *(ex.get("choices") or [] if ex["type"] == "lecture_son" else [])]
    for rule in content["rules"]:
        for table in [rule.get("forms_table") or {}, *(rule.get("more_tables") or [])]:
            columns = table.get("target_columns") or []
            found += [str(row[i]) for row in table.get("rows") or [] for i in columns if i < len(row)]
        found += [e["target"] for e in rule.get("examples") or []]
        found += [e["right"] for e in rule.get("typical_errors") or []]
        found += [p["example"] for p in rule.get("pronunciation") or [] if p.get("example")]
    out: dict[str, str] = {}
    for text in map(clean, found):
        if CYRILLIC.search(text):
            out.setdefault(sound_key(text), text)
    return dict(sorted(out.items()))


def file_name(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12] + ".mp3"


def record(text: str, dest: Path, engine: str, voice: str) -> None:
    """Texte → MP3 mono, un peu plus fort (petit haut-parleur), silences du début et de la fin raccourcis."""
    wav = dest.with_suffix(".wav")
    try:
        subprocess.run([engine, "-p", voice, "-r", "85", "-o", str(wav)], input=text, text=True, check=True, capture_output=True)
        trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                        "-af", f"{trim},areverse,{trim},areverse,volume=5dB,alimiter=limit=0.9:level=disabled", "-ar", "24000", "-ac", "1", "-b:a", "40k", str(dest)],
                       check=True, capture_output=True)
    finally:
        wav.unlink(missing_ok=True)
    check(text, dest)


def check(text: str, sound: Path) -> None:
    """Contrôle automatique : le son n'est ni muet, ni trop court ou trop long pour ce texte. Il ne juge pas l'accent."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(sound), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    hours, minutes, seconds = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
    length = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    volume = float(re.search(r"mean_volume: (-?[\d.]+|-inf) dB", out).group(1))
    syllables = max(1, len(re.findall(r"[аеиоу]", text.lower())))
    if volume < -30 or not 0.08 * syllables + 0.1 <= length <= 0.6 * syllables + 1.5:
        sound.unlink()
        raise ValueError(f"son douteux pour « {text} » : {length:.2f} s, {volume:.0f} dB")


def main() -> int:
    parser = argparse.ArgumentParser(description="Enregistrements de l'appli")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--engine", help="chemin de RHVoice-test")
    parser.add_argument("--voice", default="Dragana")
    parser.add_argument("--content", type=Path, default=COURSE)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    wanted = texts(load_content(args.content))
    missing = {k: t for k, t in wanted.items() if not (args.out / file_name(k)).is_file()}
    if args.generate:
        if not args.engine:
            print("Préciser --engine (chemin de RHVoice-test).", file=sys.stderr)
            return 1
        args.out.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda kt: record(kt[1], args.out / file_name(kt[0]), args.engine, args.voice), missing.items()))
        missing = {}
        index = {k: file_name(k) for k in wanted}
        for old in args.out.glob("*.mp3"):
            if old.name not in index.values():
                old.unlink()
        (args.out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    if args.list:
        print("\n".join(missing.values()))
    print(f"{len(wanted)} texte(s) à faire entendre, {len(missing)} sans enregistrement.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
