#!/usr/bin/env python3
"""Check the plugin before a commit or PR.

    python3 scripts/validate.py

- manifests: plugin.json and marketplace.json parse and agree on name and version
- every skill: SKILL.md frontmatter (name matches the folder, description 1 to 1024 chars), under 500 lines
- portability: no hard-coded home paths, no ~/.claude/skills paths (use ${CLAUDE_PLUGIN_ROOT}), pbcopy has a Linux fallback
- privacy: nothing from one creator's state (names, brand colors, API hosts) ships in the plugin; terms in scripts/private-terms.txt
- python: every .py compiles
Errors fail the run; warnings print for review.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
errors, warnings = [], []
rel = lambda p: p.relative_to(ROOT)

pj = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
mj = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
if mj["metadata"].get("version") != pj.get("version"):
    errors.append(f"version mismatch: plugin.json {pj.get('version')} vs marketplace.json {mj['metadata'].get('version')}")
if pj["name"] not in [p["name"] for p in mj["plugins"]]:
    errors.append(f"marketplace.json doesn't list plugin {pj['name']}")

for md in sorted(SKILLS.glob("*/SKILL.md")):
    text = md.read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        errors.append(f"{rel(md)}: missing frontmatter")
        continue
    fm = dict(re.findall(r"^(\w[\w-]*):\s*(.*)$", m.group(1), re.M))
    name, desc = fm.get("name", "").strip(), fm.get("description", "").strip()
    if name != md.parent.name:
        errors.append(f"{rel(md)}: name '{name}' doesn't match folder '{md.parent.name}'")
    if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?", name) or "--" in name:
        errors.append(f"{rel(md)}: invalid name '{name}'")
    if not 1 <= len(desc) <= 1024:
        errors.append(f"{rel(md)}: description is {len(desc)} chars (1 to 1024)")
    if len(text.splitlines()) > 500:
        warnings.append(f"{rel(md)}: {len(text.splitlines())} lines; move detail into references/")
for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
    if not (d / "SKILL.md").exists():
        errors.append(f"{rel(d)}: no SKILL.md")

terms_file = ROOT / "scripts/private-terms.txt"
terms = [t.strip() for t in terms_file.read_text().splitlines() if t.strip() and not t.startswith("#")] if terms_file.exists() else []
for f in sorted(SKILLS.rglob("*")):
    if not f.is_file() or "__pycache__" in f.parts or f.suffix not in {".md", ".py", ".json", ".html", ".css", ".sh", ".txt", ""}:
        continue
    try:
        text = f.read_text()
    except UnicodeDecodeError:
        continue
    for n, line in enumerate(text.splitlines(), 1):
        w = f"{rel(f)}:{n}"
        if re.search(r"/Users/|/home/\w", line):
            errors.append(f"{w}: absolute home path")
        if re.search(r"~/\.claude/skills/", line):
            errors.append(f"{w}: ~/.claude/skills path; use ${{CLAUDE_PLUGIN_ROOT}}/skills/...")
        for t in terms:
            if re.search(rf"\b{re.escape(t)}\b", line, re.I):
                errors.append(f"{w}: private term '{t}' (one creator's data belongs in their state folder)")
    if f.suffix == ".md" and re.search(r"\bpbcopy\b", text) and not re.search(r"wl-copy|xclip", text):
        warnings.append(f"{rel(f)}: pbcopy without a Linux fallback")
    if f.suffix == ".py":
        try:
            compile(text, str(f), "exec")
        except SyntaxError as e:
            errors.append(f"{rel(f)}:{e.lineno}: {e.msg}")

for w in warnings:
    print(f"warning: {w}")
for e in errors:
    print(f"error: {e}")
print(f"{len(list(SKILLS.glob('*/SKILL.md')))} skills, {len(errors)} errors, {len(warnings)} warnings")
sys.exit(1 if errors else 0)
