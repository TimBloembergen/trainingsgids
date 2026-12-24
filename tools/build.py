#!/usr/bin/env python3
"""Build index.html from src/template.html and the exercise animations.

    python3 tools/build.py          # writes index.html
    python3 tools/build.py --debug  # also writes debug.html with still frames per exercise
"""
import hashlib
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rig import build, defs_svg  # noqa: E402
from exercises import EXERCISES, BY_ID  # noqa: E402
from training import rest_badge, log_block  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent


def anim_box(ex, svg):
    # a rendered video in media/<id>.mp4 (tools/blender) replaces the drawn animation
    if (ROOT / "media" / f"{ex['id']}.mp4").exists():
        svg = (f'<video src="media/{ex["id"]}.mp4" muted loop playsinline preload="auto" '
               f'aria-label="{ex["aria"]}"></video>')
    return (f'<label class="anim-box">\n'
            f'                <input type="checkbox" class="pause" aria-label="Animatie {ex["caption"]} pauzeren">\n'
            f'                <span class="anim-state" aria-hidden="true"></span>\n'
            f'                {svg}\n'
            f'                <span class="anim-label">{ex["caption"]}</span>\n'
            f'                <span class="anim-tempo">Tempo: {ex["tempo"]}</span>\n'
            f'            </label>')


def script_version():
    """SCRIPT_VERSION of the Apps Script; warns when Code.gs changed since main without raising it."""
    path = "tools/apps-script/Code.gs"
    code = (ROOT / path).read_text()
    version = int(re.search(r"var SCRIPT_VERSION = (\d+);", code).group(1))
    try:
        main_code = subprocess.run(["git", "show", "origin/main:" + path], cwd=ROOT, capture_output=True,
                                   text=True, check=True).stdout
        m = re.search(r"var SCRIPT_VERSION = (\d+);", main_code)
        if main_code != code and m and int(m.group(1)) >= version:
            print(f"WARNING: {path} differs from main but SCRIPT_VERSION is still {version}: raise it, "
                  "or the script in the sheet will not update itself")
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return version


def check_sections(template):
    """Stops the build when a page's <div>s do not close inside its <section>: an extra </div> ends the
    section early in the browser, and the cards after it then show on every tab."""
    bad = []
    for m in re.finditer(r'<section id="([^"]+)".*?</section>', template, re.S):
        depth = low = 0
        for tag in re.finditer(r"<(/?)div\b", m.group(0)):
            depth += -1 if tag.group(1) else 1
            low = min(low, depth)
        if depth or low:
            bad.append(f"{m.group(1)} ({depth:+d})")
    if bad:
        sys.exit("unbalanced <div> in section " + ", ".join(bad))


def main():
    template = (ROOT / "src" / "template.html").read_text()
    check_sections(template)
    css_all = []

    def fill(m):
        ex = BY_ID[m.group(1)]
        svg, css = build(ex)
        css_all.append(css)
        return anim_box(ex, svg)

    names = {m.group(1): re.sub(r"^\d+\.\s*", "", m.group(2))
             for m in re.finditer(r"\{\{anim:([a-z0-9-]+)\}\}.*?<h3>(.*?)</h3>", template, re.S)}
    html = re.sub(r"\{\{anim:([a-z0-9-]+)\}\}", fill, template)
    html = re.sub(r"\{\{rest:([a-z0-9-]+)\}\}", lambda m: rest_badge(m.group(1)), html)
    html = re.sub(r"\{\{log:([a-z0-9-]+)\}\}", lambda m: log_block(m.group(1), names[m.group(1)]), html)
    html = html.replace("/*{{keyframes}}*/", "\n".join(css_all))
    html = html.replace("<!--{{figdefs}}-->", defs_svg())
    html = html.replace("/*{{walkjs}}*/", (ROOT / "src" / "walk.js").read_text().strip())
    html = html.replace("/*{{neoncss}}*/", (ROOT / "src" / "neon.css").read_text().rstrip())
    html = html.replace("{{scriptversion}}", str(script_version()))
    version = hashlib.sha1(html.encode()).hexdigest()[:8]
    html = html.replace("{{version}}", version)
    (ROOT / "index.html").write_text(html)
    print(f"index.html: {len(html) / 1024:.0f} KB, {len(css_all)} animations")

    if "--debug" in sys.argv:
        from rig import sample
        style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
        out = ROOT / "debug"
        out.mkdir(exist_ok=True)
        for ex in EXERCISES:
            total, frames, _, _ = sample(ex)
            n = len(frames) - 1
            cells = "".join(f'<div class="cell">{build(ex, round(n * i / 8))[0]}<small>{total * i / 8:.1f}s</small></div>'
                            for i in range(8))
            (out / f'{ex["id"]}.html').write_text(
                f'<!doctype html><meta charset="utf-8"><style>{style}'
                '.row{display:grid;grid-template-columns:repeat(4,1fr);gap:4px;padding:4px}'
                '.cell{background:var(--stage);border:1px solid var(--border);text-align:center}'
                f'</style><body>{defs_svg()}<div class="row">{cells}</div>')
        print("debug/*.html written")


if __name__ == "__main__":
    main()
