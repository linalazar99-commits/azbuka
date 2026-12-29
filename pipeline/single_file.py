#!/usr/bin/env python3
"""Toute l'appli dans un seul fichier HTML, sons compris : à télécharger et ouvrir d'un double-clic, sans réseau.

  cd app && BASE_PATH=./ npm run build && cd ..
  python3 pipeline/single_file.py app/dist Azbuka.html

L'appli n'est pas modifiée : un petit script placé avant elle répond à ses demandes de fichiers (leçons, sons) avec ce qui
est rangé dans la page. Pas de mise à jour automatique : pour une nouvelle version, refaire et retélécharger le fichier.
"""

from __future__ import annotations

import base64
import re
import sys
from pathlib import Path

# Remplace le réseau par le contenu de la page. Le service worker ne sert à rien ici (et n'existe pas pour un fichier).
SHIM = """
(() => {
  try { delete Navigator.prototype.serviceWorker; } catch {}
  try { localStorage.setItem('azbuka-essai', '1'); localStorage.removeItem('azbuka-essai'); } catch {
    document.addEventListener('DOMContentLoaded', () => {
      document.body.innerHTML = '<p style="font: 18px sans-serif; padding: 24px">Cette application ne peut pas garder ta progression ici. '
        + 'Ouvre ce fichier avec Chrome, Edge ou Firefox, sur un ordinateur.</p>';
    });
  }
  const network = window.fetch.bind(window);
  window.fetch = (input, init) => {
    const name = String(input?.url ?? input).replace(/^\\.\\//, '');
    const node = document.getElementById('fichier:' + name);
    if (!node) return network(input, init);
    if (node.type === 'application/json') return Promise.resolve(new Response(node.textContent, { headers: { 'content-type': 'application/json' } }));
    const text = atob(node.textContent);
    const bytes = new Uint8Array(text.length);
    for (let i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
    return Promise.resolve(new Response(bytes));
  };
})();
"""


def inline(text: str) -> str:
    """Texte sans danger dans une balise <script> : rien n'y ferme la balise ni n'ouvre un commentaire."""
    return re.sub(r"<(?=/script|script|!--)", r"\\x3c", text, flags=re.I)


def inline_json(text: str) -> str:
    return text.replace("<", "\\u003c")


def single_file(dist: Path) -> str:
    html = (dist / "index.html").read_text(encoding="utf-8")
    html = re.sub(r'\s*<link rel="(?:manifest|apple-touch-icon)"[^>]*>', "", html)

    def icon(m: re.Match) -> str:
        data = base64.b64encode((dist / m.group(1)).read_bytes()).decode()
        return f'href="data:image/svg+xml;base64,{data}"'

    html = re.sub(r'href="\./(icons/[^"]+\.svg)"', icon, html)
    html = re.sub(r'<link rel="stylesheet"[^>]*href="\./([^"]+)"[^>]*>',
                  lambda m: "<style>" + (dist / m.group(1)).read_text(encoding="utf-8") + "</style>", html)
    scripts: list[str] = []

    def script(m: re.Match) -> str:
        scripts.append((dist / m.group(1)).read_text(encoding="utf-8"))
        return f"<script>{SHIM}</script>"

    html = re.sub(r'<script type="module"[^>]*src="\./([^"]+)"[^>]*></script>', script, html)
    if len(scripts) != 1 or 'src="./' in html or 'href="./' in html:
        raise ValueError("index.html inattendu : construire l'appli avec BASE_PATH=./")
    parts = [f'<script type="application/json" id="fichier:{p.relative_to(dist).as_posix()}">{inline_json(p.read_text(encoding="utf-8"))}</script>'
             for p in [*sorted((dist / "content").glob("*.json")), dist / "audio" / "index.json"]]
    parts += [f'<script type="text/plain" id="fichier:audio/{p.name}">{base64.b64encode(p.read_bytes()).decode()}</script>'
              for p in sorted((dist / "audio").glob("*.mp3"))]
    parts.append(f'<script type="module">{inline(scripts[0])}</script>')
    head, end, tail = html.rpartition("</body>")
    return head + "\n".join(parts) + "\n" + end + tail


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 1
    out = Path(sys.argv[2])
    out.write_text(single_file(Path(sys.argv[1])), encoding="utf-8")
    print(f"{out} : {out.stat().st_size / 1e6:.0f} Mo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
