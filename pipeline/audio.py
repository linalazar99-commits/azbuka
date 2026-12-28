#!/usr/bin/env python3
"""Enregistrements livrés avec l'appli : un MP3 par texte serbe que l'appli peut faire entendre, un paquet par leçon
et par texte à lire.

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
import tempfile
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
    text = re.sub(r"[«»„“”\"]", " ", text)
    text = re.sub(r"\s*[→;:]\s*", ", ", text)
    text = re.sub(r"\s*/\s*", ", ", text)
    return re.sub(r"\s+", " ", text).strip(" ,")


def sound_key(text: str) -> str:
    """Comme soundKey dans app/src/lib/recordings.svelte.ts."""
    text = re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).lower())
    return re.sub(r"[\s.!…]+$", "", text).strip()


def lesson_texts(content: dict) -> dict[str, dict[str, str]]:
    """Leçon ou texte à lire → {clé : texte à dire}. Ce qui est partagé est rangé dans la première leçon qui l'emploie."""
    rules = sorted(content["rules"], key=lambda r: r["order"])
    found: dict[str, list[str]] = {r["id"]: [] for r in rules}
    for word in content["words"]:
        found[word["available_from_rule"]].append(word["lemma"])
    for ex in content["exercises"]:
        if ex["status"] == "valide":
            found[ex["rule_id"]] += [ex["target"], *(ex.get("choices") or [] if ex["type"] == "lecture_son" else [])]
    for rule in rules:
        mine = found[rule["id"]]
        for table in [rule.get("forms_table") or {}, *(rule.get("more_tables") or [])]:
            columns = table.get("target_columns") or []
            mine += [str(row[i]) for row in table.get("rows") or [] for i in columns if i < len(row)]
        mine += [e["target"] for e in rule.get("examples") or []]
        mine += [e["right"] for e in rule.get("typical_errors") or []]
        mine += [p["example"] for p in rule.get("pronunciation") or [] if p.get("example")]
    for text in sorted(content["texts"], key=lambda t: t["order"]):  # un paquet par texte à lire
        if text["status"] == "valide":
            found[text["id"]] = [text["title"], *(s["target"] for p in text["paragraphs"] for s in p), *(w["lemma"] for w in text["words"])]
    seen: set[str] = set()
    out: dict[str, dict[str, str]] = {}
    for rid, items in found.items():
        for text in map(clean, items):
            key = sound_key(text)
            if CYRILLIC.search(text) and key not in seen:
                seen.add(key)
                out.setdefault(rid, {})[key] = text
    return out


def texts(content: dict) -> dict[str, str]:
    """Clé → texte à dire, pour tout ce que l'appli peut faire entendre."""
    return {k: t for mine in lesson_texts(content).values() for k, t in mine.items()}


def read_packs(folder: Path) -> dict[str, bytes]:
    """Sons déjà fabriqués : clé → MP3, relus dans les paquets d'après index.json."""
    index = folder / "index.json"
    if not index.is_file():
        return {}
    packs: dict[str, bytes] = {}
    out = {}
    for key, (name, start, length) in json.loads(index.read_text(encoding="utf-8")).items():
        if name not in packs:
            packs[name] = (folder / name).read_bytes()
        out[key] = packs[name][start:start + length]
    return out


def write_packs(folder: Path, lessons: dict[str, dict[str, str]], sounds: dict[str, bytes]) -> None:
    """Un paquet par leçon (les MP3 à la suite), et index.json : clé → [paquet, début, longueur]."""
    folder.mkdir(parents=True, exist_ok=True)
    index: dict[str, list] = {}
    for rid, mine in lessons.items():
        data = b""
        for key in sorted(mine):
            index[key] = [f"{rid}.mp3", len(data), len(sounds[key])]
            data += sounds[key]
        (folder / f"{rid}.mp3").write_bytes(data)
    for old in folder.glob("*.mp3"):
        if old.stem not in lessons:
            old.unlink()
    lines = ",\n".join(f"{json.dumps(k, ensure_ascii=False)}: {json.dumps(v)}" for k, v in index.items())
    (folder / "index.json").write_text("{\n" + lines + "\n}\n", encoding="utf-8")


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
    parser.add_argument("--all", action="store_true", help="refaire aussi les sons déjà fabriqués")
    parser.add_argument("--engine", help="chemin de RHVoice-test")
    parser.add_argument("--voice", default="Dragana")
    parser.add_argument("--content", type=Path, default=COURSE)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    lessons = lesson_texts(load_content(args.content))
    wanted = {k: t for mine in lessons.values() for k, t in mine.items()}
    sounds = {} if args.all else read_packs(args.out)
    missing = {k: t for k, t in wanted.items() if k not in sounds}
    if args.generate:
        if not args.engine:
            print("Préciser --engine (chemin de RHVoice-test).", file=sys.stderr)
            return 1

        def make(item: tuple[str, str]) -> tuple[str, bytes]:
            dest = Path(tmp) / file_name(item[0])
            record(item[1], dest, args.engine, args.voice)
            return item[0], dest.read_bytes()

        with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
            sounds.update(pool.map(make, missing.items()))
        write_packs(args.out, lessons, sounds)
        missing = {}
    if args.list:
        print("\n".join(missing.values()))
    print(f"{len(wanted)} texte(s) à faire entendre, {len(missing)} sans enregistrement.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
