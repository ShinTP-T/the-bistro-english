"""Find Big5 strings in an EXE's .data/.rdata and every relocated pointer to them.

Each row: va, bytes, room (bytes usable in place: string + NUL padding up to the next pointer target or
non-NUL byte), refs (VAs of relocated dwords equal to the string VA), text.
English that fits in `room` is written in place; longer English is moved to the new section and every
ref is repointed (safe only because each ref is a relocation entry, i.e. a real absolute pointer).

usage: python -I datastr.py <exe> <out.tsv>    (venv: needs pefile)
"""
import hashlib
import re
import struct
import sys
from collections import defaultdict

import pefile

BIG5 = re.compile(rb"[\xa1-\xf9][\x40-\x7e\xa1-\xfe]")


def relocated_dwords(pe):
    """Map target VA -> list of VAs where a relocated dword points to it."""
    out = defaultdict(list)
    base = pe.OPTIONAL_HEADER.ImageBase
    img = pe.get_memory_mapped_image()
    for blk in pe.DIRECTORY_ENTRY_BASERELOC:
        for e in blk.entries:
            if e.type == 3:  # HIGHLOW
                v = struct.unpack_from("<I", img, e.rva)[0]
                out[v].append(base + e.rva)
    return out


def scan(path):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    refs = relocated_dwords(pe)
    targets = set(refs)
    rows = []
    for s in pe.sections:
        if s.Name.rstrip(b"\0") not in (b".data", b".rdata"):
            continue
        d = s.get_data()
        for m in re.finditer(rb"[^\x00]{2,}\x00", d):
            b = m.group()[:-1]
            if not BIG5.search(b):
                continue
            try:
                t = b.decode("big5")
            except UnicodeDecodeError:
                continue
            if sum(1 for c in t if ord(c) > 0x3000) < 2 or any(ord(c) < 32 and c not in "\r\n" for c in t):
                continue
            va = base + s.VirtualAddress + m.start()
            if va not in targets:
                continue  # only strings reached through a pointer
            end = m.end()
            while end < len(d) and d[end] == 0 and (base + s.VirtualAddress + end) not in targets:
                end += 1
            rows.append({"va": va, "bytes": len(b), "room": end - m.start() - 1, "refs": refs[va], "text": t})
    return rows


def main(exe, out):
    rows = scan(exe)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("id\tkind\tsha1\tsource\n")
        for r in rows:
            h = hashlib.sha1(r["text"].encode("big5")).hexdigest()[:12]
            src = r["text"].replace("\r", "").replace("\n", "\\n")
            fh.write(f"data:{r['va']:06X}\troom{r['room']}:refs{len(r['refs'])}\t{h}\t{src}\n")
    print(f"{len(rows)} pointer-referenced Big5 strings -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
