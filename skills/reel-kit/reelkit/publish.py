"""Post copy lint and the Postiz upload. Posting itself goes through the Postiz MCP
(integrationSchedulePostTool) with the uploaded path, only after the user has reviewed the copy."""
import json, pathlib, re, subprocess
from .core import die, profile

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


def key_file():
    pr = profile()
    cands = [(pr.get("publish") or {}).get("key_file"), pr.get("postiz", {}).get("key_file"),
             "~/.config/postiz/api_key"]
    for c in cands:
        if c and pathlib.Path(c).expanduser().is_file():
            return pathlib.Path(c).expanduser()
    die("no Postiz key file (profile publish.key_file or ~/.config/postiz/api_key); get one from Postiz Settings > Public API")


def upload(path):
    """Upload a local file to Postiz (the MCP only takes URLs). Returns the hosted path to attach to the post."""
    pr = profile()
    api = ((pr.get("publish") or {}).get("api") or pr.get("postiz", {}).get("api") or "").rstrip("/")
    if not api:
        die("no Postiz API URL (profile publish.api)")
    key = key_file().read_text().strip()
    # the header goes in on stdin so the key never shows in the process list
    r = subprocess.run(["curl", "-sS", "-X", "POST", f"{api}/public/v1/upload", "-H", "@-",
                        "-F", f"file=@{path};type=video/mp4", "--max-time", "900"],
                       input=f"Authorization: {key}\n", capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except ValueError:
        die(f"upload failed: {r.stdout[:300]} {r.stderr[:300]}")
    if "path" not in d:
        die(f"upload failed: {d}")
    return d
