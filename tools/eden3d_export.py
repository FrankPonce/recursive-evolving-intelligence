"""Build the browser version of the 3D planet (eden/planet3d -> eden/planet3d/web), served by tools/eden_ui.py at /3d/.

    py -3.12 tools/eden3d_export.py --godot <Godot_v4.7.2-stable_win64.exe> --templates <Godot_v4.7.2-stable_export_templates.tpz>

Uses the official 4.7.2 web template without threads (no cross-origin isolation headers needed), the Compatibility
renderer, and a generated export_presets.cfg pointing at the extracted template (nothing is installed into the user's
Godot folders). Run it once after changing the Godot project; it is not part of any loop.
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJ = ROOT / 'eden' / 'planet3d'
TEMPLATE = 'templates/web_nothreads_release.zip'

PRESET = '''[preset.0]

name="Web"
platform="Web"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter="data/*.jsonl, data/*.json, PLACES_*.json"
exclude_filter="web/*"
export_path="web/index.html"
patches=PackedStringArray()
encryption_include_filters=""
encryption_exclude_filters=""
seed=0
encrypt_pck=false
encrypt_directory=false
script_export_mode=2

[preset.0.options]

custom_template/debug="{tpl}"
custom_template/release="{tpl}"
variant/extensions_support=false
variant/thread_support=false
vram_texture_compression/for_desktop=true
vram_texture_compression/for_mobile=false
html/export_icon=true
html/custom_html_shell=""
html/head_include=""
html/canvas_resize_policy=2
html/focus_canvas_on_start=true
html/experimental_virtual_keyboard=false
progressive_web_app/enabled=false
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--godot', required=True); ap.add_argument('--templates', required=True)
    a = ap.parse_args()
    tpz = Path(a.templates); out = tpz.parent / 'web_nothreads_release.zip'
    if not out.exists():
        with zipfile.ZipFile(tpz) as z:
            out.write_bytes(z.read(TEMPLATE))
    (PROJ / 'export_presets.cfg').write_text(PRESET.format(tpl=out.as_posix()), encoding='utf-8', newline='\n')
    (PROJ / 'web').mkdir(exist_ok=True)
    run = lambda *args: subprocess.run([a.godot, '--headless', '--path', str(PROJ), *args], check=True)  # noqa: E731
    run('--import')
    run('--export-release', 'Web', 'web/index.html')
    print('built', sorted(p.name for p in (PROJ / 'web').iterdir()))


if __name__ == '__main__':
    sys.exit(main())
