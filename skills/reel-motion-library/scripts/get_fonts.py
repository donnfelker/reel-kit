#!/usr/bin/env python3
"""Download font pairings from the Google Fonts repo and add them to a looks file.

    python3 get_fonts.py <pairings.json> --out <fonts folder> --options <options.json>

pairings.json: [{"name": "syne-inter", "display": "Syne", "body": "Inter", "mono": "<optional>", "about": "..."}]
Each family goes in <out>/<family>/ with its license (OFL or Apache, the only ones in that repo). Families already
there are not downloaded again. "fonts" in the options file is replaced; its palettes, cards and backgrounds are kept.
A family that isn't in the repo is listed in "failed" and its pairing is left out.
Only font family names go over the network."""
import argparse, concurrent.futures, json, pathlib, re, subprocess, urllib.parse

REPO = "https://raw.githubusercontent.com/google/fonts/main"


def get(path):
    """The file's bytes, or None when it isn't there. curl: it uses the system's certificates on every OS."""
    r = subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "60", f"{REPO}/{urllib.parse.quote(path)}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def family(name, want, out):
    """(file, weight) for one family near the wanted weight. A variable font covers them all in one file."""
    slug = re.sub(r"[^a-z0-9]", "", name.lower())
    for lic_dir, lic in (("ofl", "OFL.txt"), ("apache", "LICENSE.txt")):
        meta = get(f"{lic_dir}/{slug}/METADATA.pb")
        if meta:
            break
    else:
        return None, f"{name}: not in the Google Fonts repo"
    meta = meta.decode()
    cuts = []
    for block in re.findall(r"^fonts \{(.*?)^\}", meta, re.S | re.M):
        f = dict(re.findall(r'^\s*(style|weight|filename):\s*"?([^"\n]+)"?', block, re.M))
        if f.get("style") == "normal":
            cuts.append((int(f["weight"]), f["filename"]))
    if not cuts:
        return None, f"{name}: no upright font file"
    axis = re.search(r'axes \{\s*tag: "wght"\s*min_value: ([\d.]+)\s*max_value: ([\d.]+)', meta)
    if axis:
        weight, fn = min(want, int(float(axis[2]))), cuts[0][1]
    else:
        weight, fn = min(cuts, key=lambda c: (abs(c[0] - want), -c[0]))
    d = out / slug
    d.mkdir(parents=True, exist_ok=True)
    file = d / re.sub(r"\[.*?\]", "", fn)             # Syne[wght].ttf -> Syne.ttf: brackets break CSS urls
    for dst, src in ((file, fn), (d / f"{lic[:-4]}-{slug}.txt", lic)):
        if not dst.exists():
            data = get(f"{lic_dir}/{slug}/{src}")
            if not data:
                return None, f"{name}: {src} did not download"
            dst.write_bytes(data)
    return (str(file), weight), None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairings")
    ap.add_argument("--out", required=True)
    ap.add_argument("--options", required=True)
    o = ap.parse_args()
    out, opts = pathlib.Path(o.out).expanduser().resolve(), pathlib.Path(o.options).expanduser()
    pairs = json.loads(pathlib.Path(o.pairings).read_text())
    # motion graphics set Body at 700 and Display at the theme's display_weight, so ask for a bold body and the heaviest display
    jobs = {(p[k], w) for p in pairs for k, w in (("display", 900), ("body", 700), ("mono", 500)) if p.get(k)}
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        got = dict(zip(jobs, ex.map(lambda j: family(*j, out), jobs)))
    fonts, failed = [], sorted({err for _, err in got.values() if err})
    for p in pairs:
        d, b, m = got[(p["display"], 900)][0], got[(p["body"], 700)][0], got[(p["mono"], 500)][0] if p.get("mono") else None
        if d and b and (m or not p.get("mono")):
            fonts.append({"name": p["name"], "display": d[0], "body": b[0], **({"mono": m[0]} if m else {}), "display_weight": d[1],
                          "about": f'{p["display"]} + {p["body"]}. {p.get("about", "")}'.strip()})
    doc = json.loads(opts.read_text()) if opts.exists() else {}
    opts.parent.mkdir(parents=True, exist_ok=True)
    opts.write_text(json.dumps({**doc, "fonts": fonts}, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({"pairings": len(fonts), "asked": len(pairs), "failed": failed, "options": str(opts), "fonts": str(out)}, indent=1))


if __name__ == "__main__":
    main()
