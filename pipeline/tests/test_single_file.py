"""Version en un seul fichier : tout est dans la page, rien n'est chargé ailleurs."""

import base64
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from single_file import single_file  # noqa: E402

PAGE = """<!doctype html><html lang="fr"><head><link rel="icon" href="./icons/icon.svg" type="image/svg+xml" />
<link rel="manifest" href="./manifest.webmanifest"><title>Azbuka</title>
<script type="module" crossorigin src="./assets/a.js"></script><link rel="stylesheet" crossorigin href="./assets/a.css"></head>
<body><div id="app"></div></body></html>"""


@pytest.fixture
def dist(tmp_path):
    for name, data in {"index.html": PAGE, "assets/a.js": 'const x = "</script><!--\\n";', "assets/a.css": "p { color: red }", "icons/icon.svg": "<svg/>",
                       "content/index.json": "{}", "content/sr.json": json.dumps({"a": "</script>Ж"}, ensure_ascii=False), "audio/index.json": "{}"}.items():
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(data, encoding="utf-8")
    (tmp_path / "audio" / "R01.mp3").write_bytes(b"ID3\x00\xff")
    return tmp_path


def test_tout_est_dans_la_page(dist):
    html = single_file(dist)
    assert not re.search(r'(?:src|href)="(?!data:)', html)
    assert "p { color: red }" in html and "manifest" not in html
    blocks = dict(re.findall(r'<script type="[^"]+" id="fichier:([^"]+)">(.*?)</script>', html, re.S))
    assert set(blocks) == {"content/index.json", "content/sr.json", "audio/index.json", "audio/R01.mp3"}
    assert json.loads(blocks["content/sr.json"]) == {"a": "</script>Ж"}
    assert base64.b64decode(blocks["audio/R01.mp3"]) == b"ID3\x00\xff"
    assert html.count("<script") == html.count("</script>") == 6  # rien ne ferme une balise trop tôt


def test_page_construite_pour_une_autre_adresse_refusee(dist):
    (dist / "index.html").write_text(PAGE.replace("./", "/azbuka/"), encoding="utf-8")
    with pytest.raises(ValueError, match="BASE_PATH"):
        single_file(dist)
