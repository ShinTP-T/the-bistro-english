"""Make, apply, verify and leak-check the Bistro 1 English patch ("bistro-english-patch/1").

The patch is one JSON file; it carries no game data, only hashes and our own bytes:
  base     [[path, size, sha256], ...]  every file of the clean TW Gold build (= manifests/b1_tw_gold.csv).
           Setup finds these in whatever the player has and checks each one before writing anything.
  files    one entry per file our build changes or adds: name, orig_sha256 (null = new file), new_sha256, size,
           copies [dst, src, len] (ranges of the player's own original) and runs [offset, hex] (our new bytes).
  repairs  known damaged copies that can be turned back into the clean original, e.g. the hard-disk copy's
           Event/Event01.evt (the clean Big5/Shift-JIS bytes read as code page 932 and saved as UTF-8):
           name, from_sha256, from_size, transform ("utf8-cp932": decode UTF-8, encode cp932), copies, runs
           (applied to the transformed bytes; result = the clean original, checked against base).
The same arithmetic is in installer/setup.cs (PatchData). Setup applies the patch; this tool is for building and
for checking Setup's result.

Safety rules (make/apply):
- every original is checked against its hash first; the output is a NEW folder; the original is only read;
- a new file may only be one of our own text documents (NEW_OK), so no game data can enter as a "new" file;
- `check`: no 32+ byte piece of any literal run occurs in any original file (needs numpy: use B:\\Tools\\re-venv).
  Fill patterns (a pattern of 1 to FILL_PERIOD bytes repeated over 8+ bytes, e.g. a flat background in a picture we
  drew) are not counted as a match and they end a piece: they turn up everywhere and carry no game content.

What a changed file costs (always copies + runs; only a NEW_OK file is stored whole):
  Bistro.exe  our code, English strings, icons, dialog layouts = runs; everything else = copies of the player's EXE.
  *.dar       the English pictures' changed pixels = runs; unchanged pixels and entries = copies.
  scripts     (*.evt, *.itm, *.men, ...) English text = runs; the script structure = copies.

usage:
  python -I tools/b1/patchkit.py make   --orig <base> --new <english build> --out patch.json [--repairs r.json]
  python -I tools/b1/patchkit.py repair --clean <file> --damaged <file> --name <rel path> --out r.json
  python -I tools/b1/patchkit.py apply  --orig <base> --patch patch.json --out <new folder>
  python -I tools/b1/patchkit.py verify --patch patch.json --out <patched folder> [--except Movie/Great.avi]
  python -I tools/b1/patchkit.py check  --orig <base> --patch patch.json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "manifests" / "b1_tw_gold.csv"
FORMAT = "bistro-english-patch/1"
NEW_OK = {".txt", ".htm", ".html", ".manifest"}
TRANSFORMS = {"utf8-cp932": lambda b: b.decode("utf-8").encode("cp932")}
LEAK_LIMIT = 32
FILL_PERIOD = 4      # leak check: a run of one 1-4 byte pattern repeated (a flat fill) carries no game content
MIN_COPY = 16


class PatchError(Exception):
    pass


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_manifest() -> list[list]:
    with open(MANIFEST, encoding="utf-8") as fh:
        return [[r["path"], int(r["size"]), r["sha256"]] for r in csv.DictReader(fh)]


def ops(old: bytes, new: bytes) -> tuple[list[list], list[list]]:
    """(copies, runs) that rebuild `new` from `old`: copies [dst, src, length] take bytes from the player's own
    original (also when they moved), runs [offset, hex] hold the remaining new bytes. A copy at a new delta needs a
    MIN_COPY-byte match; at the current delta any length is copied."""
    index: dict[bytes, int] = {}
    for j in range(len(old) - MIN_COPY, -1, -1):           # first occurrence wins
        index[old[j:j + MIN_COPY]] = j
    copies, lits, i, n, delta = [], [], 0, len(new), 0
    lit_start = None
    while i < n:
        src = i - delta
        if not (0 <= src < len(old) and old[src] == new[i]):
            src = index.get(new[i:i + MIN_COPY], -1)
        if src < 0:
            if lit_start is None:
                lit_start = i
            i += 1
            continue
        if lit_start is not None:
            lits.append([lit_start, new[lit_start:i].hex()])
            lit_start = None
        k = 1
        while i + k < n and src + k < len(old) and old[src + k] == new[i + k]:
            k += 1
        copies.append([i, src, k])
        delta = i - src
        i += k
    if lit_start is not None:
        lits.append([lit_start, new[lit_start:].hex()])
    return copies, lits


def rebuild(f: dict, data: bytes | None) -> bytes:
    buf = bytearray(f["size"])
    for dst, src, k in f["copies"]:
        buf[dst:dst + k] = data[src:src + k]
    for off, hx in f["runs"]:
        b = bytes.fromhex(hx)
        buf[off:off + len(b)] = b
    return bytes(buf)


def make(orig: Path, new: Path, label: str = "", repairs: list | None = None) -> dict:
    base = load_manifest()
    known = {p.lower(): (p, s, h) for p, s, h in base}
    for p, s, h in base:
        if sha((orig / p).read_bytes()) != h:
            raise PatchError(f"{p}: the base folder is not the clean TW Gold build (run prepare.py)")
    files = []
    for p in sorted(new.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(new).as_posix()
        b = p.read_bytes()
        if rel.lower() not in known:
            if p.suffix.lower() not in NEW_OK:
                raise PatchError(f"{rel}: new file of a type a patch may not add (only {sorted(NEW_OK)})")
            files.append({"name": rel, "orig_sha256": None, "new_sha256": sha(b), "size": len(b),
                          "copies": [], "runs": [[0, b.hex()]] if b else []})
            continue
        name, _, h = known[rel.lower()]
        a = (orig / name).read_bytes()
        if a == b:
            continue
        copies, lits = ops(a, b)
        files.append({"name": name, "orig_sha256": h, "new_sha256": sha(b), "size": len(b),
                      "copies": copies, "runs": lits})
    missing = [p for p, _, _ in base if not (new / p).is_file()]
    if missing:
        raise PatchError(f"the English build lacks {len(missing)} base files, e.g. {missing[:3]}")
    return {"format": FORMAT, "label": label, "base": base, "files": files, "repairs": repairs or []}


def make_repair(clean: bytes, damaged: bytes, name: str, transform: str = "utf8-cp932") -> dict:
    t = TRANSFORMS[transform](damaged)
    copies, runs = ops(t, clean)
    r = {"name": name, "from_sha256": sha(damaged), "from_size": len(damaged), "transform": transform,
         "size": len(clean), "new_sha256": sha(clean), "copies": copies, "runs": runs}
    if rebuild(r, t) != clean:
        raise PatchError("repair does not reproduce the clean file")
    return r


def apply(orig: Path, patch: dict, out: Path) -> list[str]:
    if patch.get("format") != FORMAT:
        raise PatchError("unknown patch format")
    for p, s, h in patch["base"]:
        if sha((orig / p).read_bytes()) != h:
            raise PatchError(f"{p}: not the expected original")
    plan = []
    for f in patch["files"]:
        data = (orig / f["name"]).read_bytes() if f["orig_sha256"] else None
        res = rebuild(f, data)
        if sha(res) != f["new_sha256"]:
            raise PatchError(f"{f['name']}: result hash mismatch")
        plan.append((f["name"], res))
    if out.exists() and any(out.iterdir()):
        raise PatchError(f"{out} is not empty")
    for p, _, _ in patch["base"]:
        (out / p).parent.mkdir(parents=True, exist_ok=True)
        (out / p).write_bytes((orig / p).read_bytes())
    for name, res in plan:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(res)
    return verify(patch, out)


def expected(patch: dict) -> dict[str, str]:
    want = {p: h for p, _, h in patch["base"]}
    want.update({f["name"]: f["new_sha256"] for f in patch["files"]})
    return want


def verify(patch: dict, out: Path, skip: set[str] = frozenset()) -> list[str]:
    bad = [n for n, h in expected(patch).items()
           if n not in skip and (not (out / n).is_file() or sha((out / n).read_bytes()) != h)]
    if bad:
        raise PatchError(f"{len(bad)} files differ from the English build, e.g. {bad[:5]}")
    return [f"verified: {len(expected(patch)) - len(skip)} files ({len(patch['files'])} patched)"]


def check(orig: Path, patch: dict) -> tuple[int, str]:
    """The longest piece of any literal run (files and repairs) that also occurs in an original file (any file under
    `orig`, at any offset), and where; fill patterns are skipped (see the module notes). Exact for pieces of 8 bytes
    or more; '< 8' is reported as 7."""
    import numpy as np
    datas = [(p.relative_to(orig).as_posix(), p.read_bytes()) for p in sorted(orig.rglob("*")) if p.is_file()]

    def windows(b: bytes):                          # the 8-byte little-endian value at every offset
        n = len(b) - 7
        if n <= 0:
            return np.zeros(0, dtype="<u8")
        w = np.empty(n, dtype="<u8")
        for o in range(8):
            k = (len(b) - o) // 8
            w[o::8] = np.frombuffer(b, dtype="<u8", count=k, offset=o)[:len(range(o, n, 8))]
        return w

    def fill_windows(b: bytes):                     # 8-byte windows that are a fill pattern (period <= FILL_PERIOD)
        a = np.frombuffer(b, dtype=np.uint8)
        n = len(b) - 7
        out = np.zeros(max(n, 0), dtype=bool)
        for p in range(1, FILL_PERIOD + 1):
            if len(a) <= p:
                break
            eq = np.concatenate(([0], np.cumsum(a[:-p] == a[p:])))   # eq[i]: count of a[k]==a[k+p], k < i
            m = 8 - p                                                 # window i is periodic: all k in [i, i+m)
            out |= (eq[m:m + n] - eq[:n]) == m
        return out

    keys = np.unique(np.concatenate([windows(d) for _, d in datas]))
    best, where = 7, "no piece of 8+ bytes"
    for f in patch["files"] + patch.get("repairs", []):
        for off, hx in f["runs"]:
            r = bytes.fromhex(hx)
            w = windows(r)
            if not len(w):
                continue
            pos = np.searchsorted(keys, w)
            hit = (pos < len(keys)) & (keys[np.minimum(pos, len(keys) - 1)] == w) & ~fill_windows(r)
            i = 0
            while i < len(hit):                 # stretches of consecutive 8-byte hits: candidate pieces
                if not hit[i]:
                    i += 1
                    continue
                j = i
                while j < len(hit) and hit[j]:
                    j += 1
                if j - i + 7 > best:            # exact longest piece inside r[i:j+7]
                    for s in range(i, j):
                        L = best + 1
                        while s + L <= j + 7 and any(r[s:s + L] in d for _, d in datas):
                            best, where = L, f"{f['name']} run at {off}+{s}"
                            L += 1
                i = j
    return best, where


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("make", "repair", "apply", "verify", "check"))
    ap.add_argument("--orig", type=Path)
    ap.add_argument("--new", type=Path)
    ap.add_argument("--patch", type=Path)
    ap.add_argument("--label", default="")
    ap.add_argument("--repairs", type=Path)
    ap.add_argument("--clean", type=Path)
    ap.add_argument("--damaged", type=Path)
    ap.add_argument("--name")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--except", dest="skip", action="append", default=[])
    a = ap.parse_args()
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    try:
        if a.cmd == "make":
            p = make(a.orig, a.new, a.label, load(a.repairs) if a.repairs else [])
            a.out.write_text(json.dumps(p, separators=(",", ":")), encoding="utf-8")
            lit = sum(len(hx) // 2 for f in p["files"] for _, hx in f["runs"])
            print(f"{len(p['files'])} files, {lit:,} literal bytes -> {a.out} ({a.out.stat().st_size:,} bytes)")
        elif a.cmd == "repair":
            r = make_repair(a.clean.read_bytes(), a.damaged.read_bytes(), a.name)
            a.out.write_text(json.dumps([r], indent=1) + "\n", encoding="utf-8", newline="\n")
            print(f"{a.name}: {len(r['copies'])} copies, {sum(len(h) // 2 for _, h in r['runs'])} literal bytes")
        elif a.cmd == "apply":
            print("\n".join(apply(a.orig, load(a.patch), a.out)))
        elif a.cmd == "verify":
            print("\n".join(verify(load(a.patch), a.out, set(a.skip))))
        else:
            n, where = check(a.orig, load(a.patch))
            ok = n < LEAK_LIMIT
            print(f"leak check {'OK' if ok else 'FAILED'}: longest literal piece found in an original file: "
                  f"{n if n >= 8 else '< 8'} bytes ({where}); limit {LEAK_LIMIT}")
            return 0 if ok else 1
    except PatchError as exc:
        sys.exit(f"patch failed: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
