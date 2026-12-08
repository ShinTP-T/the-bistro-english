"""Build a clean, verified Bistro 1 (TW Gold) game folder from whatever the player has.

Accepted inputs (searched recursively under <input>):
  * the Wise installer EXE of the TW Gold release, about 20.5 MB (a ZIP with a stub; read with zipfile)
  * an installed / hard-drive copy (folder containing Bistro.exe)
Files are matched by name (case-insensitive) and accepted only if their SHA-256 matches
manifests/b1_tw_gold.csv. A damaged file in one source is taken from another source.

usage: python -I prepare.py <input-dir-or-file> <out-dir>
"""
import csv
import hashlib
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "..", "..", "manifests", "b1_tw_gold.csv")


def load_manifest():
    with open(MANIFEST, encoding="utf-8") as fh:
        return {r["path"]: (int(r["size"]), r["sha256"]) for r in csv.DictReader(fh)}


def candidates(inp):
    """Yield (upper_name, loader) for every file found in the input."""
    paths = [inp] if os.path.isfile(inp) else [os.path.join(dp, f) for dp, _, fn in os.walk(inp) for f in fn]
    for p in paths:
        name = os.path.basename(p).upper()
        if name.endswith(".EXE") and os.path.getsize(p) > 5_000_000 and zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                for zi in z.infolist():
                    if not zi.is_dir():
                        yield zi.filename.rsplit("/", 1)[-1].upper(), (lambda p=p, n=zi.filename: zipfile.ZipFile(p).read(n))
        yield name, (lambda p=p: open(p, "rb").read())


def main(inp, out):
    man = load_manifest()
    by_name = {}
    for rel, (size, sha) in man.items():
        by_name.setdefault(rel.rsplit("/", 1)[-1].upper(), []).append((rel, size, sha))
    found = {}
    for name, load in candidates(inp):
        for rel, size, sha in by_name.get(name, []):
            if rel in found:
                continue
            data = load()
            if len(data) == size and hashlib.sha256(data).hexdigest() == sha:
                found[rel] = data
    missing = sorted(set(man) - set(found))
    if missing:
        print(f"ERROR: {len(missing)} of {len(man)} files missing or not matching the TW Gold build, e.g. {missing[:5]}")
        print("Expected: Wayi 'Dream Western Restaurant' Gold (Bistro.exe Version 1.0), "
              "e.g. the PTT/MEGA archive with the Wise installer.")
        sys.exit(1)
    if os.path.exists(out) and os.listdir(out):
        sys.exit(f"refusing to write into non-empty {out}")
    for rel, data in found.items():
        dst = os.path.join(out, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "xb") as fh:
            fh.write(data)
    print(f"OK: {len(found)} verified files -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
