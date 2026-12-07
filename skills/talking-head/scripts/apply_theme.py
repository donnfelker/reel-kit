"""Write a theme into a reel folder: copies the font files and writes theme.css (Display/Body/Mono @font-face + color vars).

Usage: python3 apply_theme.py <theme name or path> <dest dir> [<dest dir> ...]
  Each dest gets assets/fonts/<files> and theme.css (fonts referenced as assets/fonts/...).
Theme lookup by name: $REEL_KIT_HOME/themes/<name>.json (default ~/.config/reel-kit), then <skill>/themes/<name>.json.
In theme files, $SKILL expands to this skill's folder, $STATE to the state folder and ~ to the home directory.
"""
import json, os, shutil, sys, pathlib
SKILL = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL.parent / "reel-kit"))
from reelkit.core import STATE as HOME, CARD_STYLES   # same state folder the kit uses
def find(name):
    p = pathlib.Path(name).expanduser()
    if p.suffix == ".json" and p.exists(): return p
    for d in (HOME / "themes", SKILL / "themes"):
        if (d / f"{name}.json").exists(): return d / f"{name}.json"
    sys.exit(f"theme not found: {name}")
def expand(s): return os.path.expanduser(s.replace("$SKILL", str(SKILL)).replace("$STATE", str(HOME)))
t = json.load(open(find(sys.argv[1])))
c = t["colors"]
for dest in map(pathlib.Path, sys.argv[2:]):
    (dest / "assets/fonts").mkdir(parents=True, exist_ok=True)
    faces = []
    for f in t["fonts"]:
        src = pathlib.Path(expand(f["file"])); shutil.copy(src, dest / "assets/fonts" / src.name)
        faces.append(f'@font-face {{ font-family: "{f["family"]}"; src: url("assets/fonts/{src.name}"); font-weight: {f.get("weight", "400")}; }}')
    card = t.get("card", "lifted")
    if card not in CARD_STYLES: sys.exit(f"theme {t['name']}: card {card!r} is not one of {', '.join(CARD_STYLES)}")
    vars_ = " ".join(f"--{k}: {v};" for k, v in {**c, **{k.lstrip("-"): v for k, v in CARD_STYLES[card].items()}}.items())
    css = "\n".join(faces) + f'\n:root, #root {{ {vars_} --display-weight: {t.get("display_weight", 900)}; --caption-case: {t.get("caption_case", "uppercase")}; }}\n'
    (dest / "theme.css").write_text(css)
    print(f"{t['name']} -> {dest}/theme.css")
