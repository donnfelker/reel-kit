"""Post copy lint. The kit does not post; the user posts the files in final/ by hand."""
import pathlib, re
from .core import profile

def rules():
    """Writing rules from profile.json -> writing_rules: {"no_dashes": bool, "banned": [words or phrases], "notes": str}.
    A plain string (old profiles) is treated as notes only."""
    r = profile().get("writing_rules") or {}
    return r if isinstance(r, dict) else {"notes": r}


def lint(path, limit=None):
    """The user's writing rules (profile writing_rules) plus an optional character limit."""
    text = pathlib.Path(path).read_text()
    r, probs = rules(), []
    for n, line in enumerate(text.splitlines(), 1):
        if r.get("no_dashes") and ("—" in line or "–" in line):
            probs.append(f"line {n}: em/en dash")
        for w in r.get("banned", []):
            if re.search(rf"\b{re.escape(w)}\b", line, re.I):
                probs.append(f"line {n}: banned '{w}'")
    chars = len(text)
    if limit and chars > limit:
        probs.append(f"{chars} characters, limit {limit}")
    return {"file": str(path), "chars": chars, "problems": probs, "rules_notes": r.get("notes", "")}

