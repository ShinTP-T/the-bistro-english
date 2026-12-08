"""Build an English Bistro 1 (TW Gold) game folder.

  base  : clean verified folder from tools/b1/prepare.py
  out   : new folder (must not exist)
  text  : translation/b1/scripts.tsv  (id, sha1, en)   script-file units
          translation/b1/exe.tsv      (id, sha1, en)   EXE menu/dialog/string units
  --pseudo : replace EVERY unit with an ASCII tag (coverage test); real translations ignored

Rules: English must be ASCII. A translation whose sha1 no longer matches the source is an error.
Run with the analysis venv (needs pefile):  B:\\Tools\\re-venv\\Scripts\\python.exe -I build.py base out [--pseudo]
"""
import csv
import hashlib
import os
import re
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "text"))
sys.path.insert(0, os.path.join(ROOT, "tools", "exe"))
import scripts  # noqa: E402
import resfmt  # noqa: E402
import pepatch  # noqa: E402
import datastr  # noqa: E402
import dlgfit  # noqa: E402
sys.path.insert(0, HERE)
import images  # noqa: E402
import display  # noqa: E402
import currency  # noqa: E402  (tools/b1/currency.py: money reads '¥1,234')

# Bistro-specific dialog geometry (dlgfit widens static labels only; buttons are fixed here)
dlgfit.OVERRIDES.update({
    "D137": {24: {"x": 134, "cx": 30}},  # map "Cancel" under the floor plan: 24 dlu clipped the English
    # status panel: values ended 1 dlu before "yen", which sat flush against the right edge
    "D155": {8: {"cx": 58}, 9: {"cx": 58}, 10: {"cx": 58},
             12: {"x": 302, "cx": 14}, 13: {"x": 302}, 14: {"x": 302, "cx": 14}},
    # "Build" buttons (Segoe UI 9 needs 22-24 dlu): grow left into the gap after the scrollbar
    "D134": {5: {"x": 282, "cx": 24}, 10: {"x": 281, "cx": 24}},
    "D135": {5: {"x": 281, "cx": 24}, 10: {"x": 281, "cx": 24}},
})
import dialog_layout  # noqa: E402  (tools/b1/dialog_layout.py: per-dialog geometry from the dialog gallery review)
dlgfit.OVERRIDES.update(dialog_layout.OVERRIDES)

DIALOG_FACE, DIALOG_PT = "Segoe UI", 9  # the Windows Vista-11 UI font (was 9pt PMingLiU)
dlgfit.set_font(DIALOG_FACE, DIALOG_PT)
APP_TITLE = "The Bistro"          # string 57344: window title AND registry key HKCU\Software\PSD\<title>
SRC_ENC = "big5"
DEGREE = "°"                 # allowed in dlg:* rows only (UTF-16 resource), e.g. the room temperature unit


def load_tsv(prefix):
    """Merge translation/b1/<prefix>*.tsv (one file per translator/batch). Duplicate ids are an error."""
    import glob
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "translation", "b1", prefix + "*.tsv"))):
        with open(p, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                if r["id"] in out:
                    sys.exit(f"duplicate id {r['id']} in {p}")
                out[r["id"]] = r
    return out


class Text:
    def __init__(self, table, pseudo, prefix):
        self.t, self.pseudo, self.prefix = table, pseudo, prefix
        self.n = self.used = 0
        self.errors = []

    def __call__(self, uid, src_hash, src_len, fallback):
        self.n += 1
        if self.pseudo:
            tag = f"{self.prefix}{self.n:x}"
            return tag[:max(src_len, 2)]
        r = self.t.get(uid)
        if not r or not r.get("en"):
            return fallback
        if r["sha1"] != src_hash:
            self.errors.append(f"{uid}: source changed (sha1 {r['sha1']} != {src_hash})")
            return fallback
        en = r["en"].replace("\\n", "\n").replace("\\t", "\t")
        en, err = currency.encode_text(self.prefix, uid, en)  # the yen sign is the one allowed non-ASCII character
        plain = currency.plain(en)
        if self.prefix == "e" and uid.startswith("dlg:"):
            plain = plain.replace(DEGREE, "")  # dialog text is UTF-16 (never an ANSI code page): '°C' is safe there
        if err or not plain.isascii():
            self.errors.append(err or f"{uid}: non-ASCII English")
            return fallback
        if self.prefix == "s" and re.search(r"%(?![n%])", en.replace("%%", "")):
            # script text goes through FormatMessage (and event messages through sprintf): anything but %n / %%
            # makes the game throw (docs/overflow_b1.md, VERIFIED)
            self.errors.append(f"{uid}: '%' other than %n or %% in script text: {en!r}")
            return fallback
        self.used += 1
        return en


def build_scripts(base, out, text):
    for rel, p in scripts.game_files(base):
        if rel.upper().endswith(".LST"):
            continue  # developer listings, never loaded (VERIFIED: no ".lst" string in Bistro.exe)
        data = open(p, "rb").read()
        lines = data.split(b"\r\n")
        changed = False
        for ln0, raw in enumerate(lines):
            code, comment = scripts.split_comment(raw)
            spans = list(scripts.units_in_line(code, None))
            if not spans:
                continue
            new = bytearray(code)
            for n, (s, e) in reversed(list(enumerate(spans))):
                src = bytes(code[s:e])
                uid = f"{rel}:{ln0 + 1}:{n}"
                en = text(uid, hashlib.sha1(src).hexdigest()[:12], len(src), None)
                b = en.encode("ascii") if en is not None else src
                quoted = s > 0 and code[s - 1:s] == b'"'
                keyed = code.lstrip().startswith(b"*")
                listed = not keyed and code[e:].strip() != b""  # "LABEL  TOKEN" list line
                if (keyed or listed) and not quoted and b" " in b.strip() and b.isascii():
                    # the game's tokenizer splits on spaces outside quotes (VERIFIED: SPT comment showed 1 word)
                    b = b'"' + b + b'"'
                if b != src:
                    new[s:e] = b
            if bytes(new) != code:
                lines[ln0] = bytes(new) + comment
                changed = True
        if changed:
            with open(os.path.join(out, *rel.split("/")), "wb") as fh:
                fh.write(b"\r\n".join(lines))


OUTLINE_FONT = "Arial"


def patch_outline_font(p, log):
    """The outlined-text routine (0x434786) calls CreateFontA(face "", SHIFTJIS_CHARSET, weight 600).
    On a Western PC with Japanese fonts that draws English in MS Gothic. Ask for Arial / ANSI_CHARSET instead.
    The face operand is relocated and 0x4D23B4 is a shared empty-string constant, so the push gets a new string
    (in our section; the relocation still applies to the new address). VERIFIED by disassembly 2026-12-07."""
    face_push, charset_push = 0x434804, 0x434811
    o, c = p.off(face_push - pepatch.BASE), p.off(charset_push - pepatch.BASE)
    assert bytes(p.b[o:o + 5]) == b"\x68\xb4\x23\x4d\x00", "outline font: unexpected face push"
    assert bytes(p.b[c:c + 5]) == b"\x68\x80\x00\x00\x00", "outline font: unexpected charset push"
    va = pepatch.BASE + p.alloc(OUTLINE_FONT.encode("ascii") + b"\0")
    struct.pack_into("<I", p.b, o + 1, va)
    p.b[c + 1] = 0  # ANSI_CHARSET
    log.append(f"outline font -> {OUTLINE_FONT}, ANSI_CHARSET")


def patch_floating_frame(p, log):
    """MFC CMiniDockFrameWnd::Create (floating control bars: the status panel) uses WS_SYSMENU, so Windows 10/11 draw
    a red close button on the panel; closing it loses the panel for good (the game has no View menu).
    1. Clear WS_SYSMENU (0x00080000) in both style constants (mov eax, 0x80C83B00 / 0x80C83300).
    2. Create() then edits the system menu, using GetSystemMenu's (now NULL) result unchecked (crash at 0x4A4765).
       Skip that: at 0x4A4750 jump over the reloc'd call operand to 0x4A4756, drop GetSystemMenu's two pushed args
       and jump to the CString set-up at 0x4A476E; make the 'Hide' menu block's je at 0x4A478C a jmp.
       ebx (the menu) is not used afterwards. VERIFIED by disassembly 2026-12-07."""
    for at, old in ((0x4A46D4, 0x80C83B00), (0x4A46F0, 0x80C83300)):
        o = p.off(at - pepatch.BASE)
        assert p.b[o] == 0xB8 and struct.unpack_from("<I", p.b, o + 1)[0] == old, f"floating frame: bytes at {at:X}"
        struct.pack_into("<I", p.b, o + 1, old & ~0x00080000)
    for at, old, new in ((0x4A4750, "ff15", "eb04"),               # jmp 0x4A4756
                         (0x4A4756, "50e8546c", "83c408eb13"[:8]),  # add esp,8 / jmp ...
                         (0x4A475A, "ffff", "1390"),               # ... 0x4A476E (rel 0x13 from 0x4A475B)
                         (0x4A478C, "7423", "eb23")):              # skip the 'Hide' menu item
        o = p.off(at - pepatch.BASE)
        assert bytes(p.b[o:o + len(old) // 2]) == bytes.fromhex(old), f"floating frame: bytes at {at:X}"
        p.b[o:o + len(new) // 2] = bytes.fromhex(new)
    log.append("floating frame: no close button")


def patch_panel_title(p, log):
    """The floating status panel's caption is empty (a blank strip). CMiniDockFrameWnd syncs its title from its dock
    bar's window text, which the game never sets. Right after floating the bar (call 0x4AB52D at 0x43CE59),
    detour 'mov ecx,[esi+0xD8]' (bar hwnd) at 0x43CE5E through a cave: dock = GetParent(bar);
    SetWindowTextA(dock, "Status"); SetWindowTextA(GetParent(dock), "Status"). eax/edx are dead there (the next
    instructions reload them). VERIFIED by disassembly 2026-12-07."""
    at, back = 0x43CE5E, 0x43CE64
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 6]) == bytes.fromhex("8b8ed8000000"), "panel title: unexpected bytes"
    imp = {i.name: i.address for e in p.pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    gp, sw = struct.pack("<I", imp[b"GetParent"]), struct.pack("<I", imp[b"SetWindowTextA"])
    title = struct.pack("<I", pepatch.BASE + p.alloc(b"Status" + bytes(1)))
    h = bytes.fromhex

    def cave(va):
        c = h("ffb6d8000000") + h("ff15") + gp            # GetParent(bar) -> dock
        c += h("50") + h("68") + title + h("50") + h("ff15") + sw + h("58")   # SetWindowTextA(dock, title)
        c += h("50") + h("ff15") + gp                     # GetParent(dock) -> mini frame
        c += h("68") + title + h("50") + h("ff15") + sw   # SetWindowTextA(frame, title)
        c += h("8b8ed8000000")                            # the replaced instruction
        c += h("e9") + struct.pack("<i", back - (va + len(c) + 5))
        return c
    va = p.alloc_code(cave)
    p.b[o:o + 6] = h("e9") + struct.pack("<i", va - (at + 5)) + h("90")
    log.append("status panel title: Status")


def patch_caption_painter(p, log):
    """CMainFrame::OnCreate installs a 1997 'gradient caption' painter (MSJ CCaptionPainter style: subclasses the frame,
    paints the title bar and its _/[]/X buttons itself with DrawFrameControl). On Windows Vista-11 this forces the
    classic frame and draws the buttons in the wrong place (over the menu bar). Skip the install call
    (push 0x400 / lea ecx,[esi+0x14C] / push esi / call 0x466640, callee pops both args) so Windows draws the frame.
    VERIFIED by disassembly 2026-12-07."""
    at = 0x43CD47
    o = p.off(at - pepatch.BASE)
    want = bytes.fromhex("6800040000" "8d8e4c010000" "56" "e8e8980200")
    assert bytes(p.b[o:o + len(want)]) == want, "caption painter: unexpected bytes"
    p.b[o:o + len(want)] = b"\x90" * len(want)
    log.append("caption painter install skipped")


def patch_charts(p, log):
    """Restaurant Data bar charts (class vtable 0x4B8718, paint 0x4621E0; Today D139 and This Month D140, control
    1106). Everything in them is drawn by game code in fixed pixels (the game is DPI-unaware: 96 dpi):
      legend (Today only): colour swatch at client width - 80 px, guest type name (string 409-425, Arial 8pt,
        DrawText) in the 70 px up to width - 2 ('Middle-aged woman' needs 97 px)   -> 'sub eax,0x50' at 0x462340
      bars: SetParams 0x462890 (x0, bar width, scale, gap, legend); Today at 0x43F568: bar 6 + gap 4 = 10 px per
        hour, This Month at 0x43FE17: 10 + 4 px per weekday
      axis labels: Arial 7pt (CreatePointFont(70) at 0x46253B), DrawText(DT_CENTER) into a 10 px box centred on each
        bar (0x4625BA sub ecx,5 / 0x4625C5 lea eax,[ecx+10]): '13' is 10 px, so the hours ran together; 'Mon' lost
        a letter.
    Now: Today 11 px per hour (bar 7) so the bars end at 264 px; legend 112 px from the right (text 102 px; the
    chart client is 383 px); axis labels Arial 6pt (two digits 8 px) in 14 px boxes; weekday labels are two
    letters (strings 426-432). VERIFIED by disassembly 2026-12-07."""
    for at, old, new, what in (
            (0x43F578, "6a06", "6a07", "Today chart: bar width 6 -> 7 px (11 px per hour)"),
            (0x462340, "83e850", "83e870", "chart legend: 80 -> 112 px from the right"),
            (0x46253B, "6a46", "6a3c", "chart axis font 7 -> 6 pt"),
            (0x4625BA, "83e905", "83e907", "chart axis label box 10 -> 14 px (1/2)"),
            (0x4625C5, "8d410a", "8d410e", "chart axis label box 10 -> 14 px (2/2)")):
        o = p.off(at - pepatch.BASE)
        assert bytes(p.b[o:o + len(old) // 2]) == bytes.fromhex(old), f"charts: unexpected bytes at {at:X}"
        p.b[o:o + len(new) // 2] = bytes.fromhex(new)
        log.append(what)


MANIFEST = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <assemblyIdentity type="win32" name="TheBistro.English" version="1.0.0.0" processorArchitecture="x86"/>
  <dependency>
    <dependentAssembly>
      <assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0"
                        processorArchitecture="x86" publicKeyToken="6595b64144ccf1df" language="*"/>
    </dependentAssembly>
  </dependency>
</assembly>
"""


def build_exe(base, out, text, log):
    path = os.path.join(base, "Bistro.exe")
    p = pepatch.PE(open(path, "rb").read())

    # program icon: English lettering (tools/b1/images.py; same size, written in place)
    icons = images.icon_patches(bytes(p.b))
    for t in p.pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id != 3:
            continue
        for e in t.directory.entries:
            for lang in e.directory.entries:
                new = icons.pop((3, e.id, lang.id), None)
                if new is not None:
                    ds = lang.data.struct
                    assert len(new) == ds.Size
                    o = p.off(ds.OffsetToData)
                    p.b[o:o + ds.Size] = new
                    log.append(f"icon {e.id}/{lang.id}: English")
    assert not icons, f"icons not found: {list(icons)}"

    def tr(uid, s):
        if not isinstance(s, str) or not s or s.isascii() and not text.pseudo:
            return s
        if s.isascii():
            return s
        h = hashlib.sha1(s.encode("utf-16le")).hexdigest()[:12]
        return text(uid, h, len(s.encode("big5", "replace")), s)

    for t in p.pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id not in (4, 5, 6, 240):
            continue
        for e in t.directory.entries:
            for lang in e.directory.entries:
                ds = lang.data.struct
                orig = p.pe.get_data(ds.OffsetToData, ds.Size)
                if t.id == 240:
                    # RT_DLGINIT: MFC combo/list box start-up items (ctl, msg, len, bytes); 173 = loan amounts,
                    # rewritten by currency.py
                    if e.id == 173:
                        continue
                    recs, q = [], 0
                    while q + 8 <= len(orig) and struct.unpack_from("<H", orig, q)[0]:
                        ctl, msg, n = struct.unpack_from("<HHI", orig, q)
                        recs.append([ctl, msg, orig[q + 8:q + 8 + n]]); q += 8 + n
                    for i, r in enumerate(recs):
                        src = r[2].split(bytes(1))[0].decode("big5", "replace").replace(chr(0xFFFD), "")
                        en = tr(f"dlginit:{e.id}:{i}", src)
                        if en != src:
                            r[2] = en.encode("ascii") + bytes(1)
                    new = b"".join(struct.pack("<HHI", c, m, len(b)) + b for c, m, b in recs) + bytes(2)
                    if all(not r[2].isascii() for r in recs):
                        new = orig
                elif t.id == 4:
                    m = resfmt.parse_menu(orig)
                    for path_, it in resfmt.walk_menu(m["items"]):
                        it.text = tr(f"menu:{e.id}:{'.'.join(map(str, path_))}", it.text)
                    new = resfmt.build_menu(m)
                elif t.id == 5:
                    d = resfmt.parse_dialog(orig)
                    d.title = tr(f"dlg:{e.id}:title", d.title)
                    for i, it in enumerate(d.items):
                        it.title = tr(f"dlg:{e.id}:{i}:{it.id}", it.title)
                    if d.font and not d.font[4].isascii():
                        ps, wt, ital, cs, _face = d.font
                        d.font = (DIALOG_PT if ps == 9 else ps, wt, ital, 0 if cs is not None else None, DIALOG_FACE)
                    log.extend(dlgfit.widen(d, f"D{e.id}"))
                    dialog_layout.finish(d, f"D{e.id}", log)
                    currency.dialog(d, f"D{e.id}", log)
                    new = resfmt.build_dialog(d)
                else:
                    lst = resfmt.parse_strings(orig)
                    for i in range(16):
                        sid = (e.id - 1) * 16 + i
                        if sid == 57344:
                            lst[i] = APP_TITLE
                        elif lst[i]:
                            lst[i] = tr(f"str:{sid}", lst[i])
                    new = resfmt.build_strings(lst)
                if new != orig:
                    if len(new) <= ds.Size:
                        o = p.off(ds.OffsetToData)
                        p.b[o:o + ds.Size] = new + b"\0" * (ds.Size - len(new))
                    else:
                        rva = p.alloc(new)
                        struct.pack_into("<I", p.b, ds.get_file_offset(), rva)
                    struct.pack_into("<I", p.b, ds.get_file_offset() + 4, len(new))
                    log.append(f"res {t.id}/{e.id}: {ds.Size} -> {len(new)}")

    # pointer-referenced Big5 strings in .data (error messages, date format, file filter)
    for r in datastr.scan(path):
        src = r["text"]
        en = text(f"data:{r['va']:06X}", hashlib.sha1(src.encode("big5")).hexdigest()[:12], r["bytes"], None)
        if en is None:
            continue
        b = en.encode("ascii")
        o = p.off(r["va"] - pepatch.BASE)
        if len(b) <= r["room"]:
            p.b[o:o + r["bytes"] + 1] = b"\0" * (r["bytes"] + 1)
            p.b[o:o + len(b)] = b
        else:
            va = pepatch.BASE + p.alloc(b + b"\0")
            for ref in r["refs"]:
                ro = p.off(ref - pepatch.BASE)
                assert struct.unpack_from("<I", p.b, ro)[0] == r["va"], hex(ref)
                struct.pack_into("<I", p.b, ro, va)
            log.append(f"data {r['va']:06X}: moved, {len(r['refs'])} refs")

    patch_outline_font(p, log)
    patch_caption_painter(p, log)
    patch_floating_frame(p, log)
    patch_panel_title(p, log)
    patch_charts(p, log)
    display.patch_display(p, log)  # tools/b1/display.py: maximize/full screen/scaling/timing
    currency.patch_exe(p, log)  # tools/b1/currency.py: '¥' money formatter, yen-aware text APIs, Loan dialog
    with open(os.path.join(out, "Bistro.exe"), "wb") as fh:
        fh.write(p.finish())


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    pseudo = "--pseudo" in sys.argv
    base, out = args
    if os.path.exists(out):
        sys.exit(f"refusing: {out} exists")
    shutil.copytree(base, out)
    # modern (visual-styles) common controls; Bistro.exe has no embedded manifest, so Windows uses this file
    with open(os.path.join(out, "Bistro.exe.manifest"), "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(MANIFEST)
    st = Text(load_tsv("scripts"), pseudo, "s")
    et = Text(load_tsv("exe"), pseudo, "e")
    log = []
    build_scripts(base, out, st)
    build_exe(base, out, et, log)
    img_errors = images.build(base, out, log=log)  # pictures: translation/b1/images.py
    print(f"scripts: {st.n} units, {st.used} translated; exe: {et.n} units, {et.used} translated; "
          f"{len(log)} resources rewritten")
    with open(out.rstrip("/" + chr(92)) + "_log.txt", "w", encoding="utf-8") as fh:
        fh.write(chr(10).join(log) + chr(10))
    for err in st.errors + et.errors + img_errors:
        print("ERROR", err)
    if st.errors or et.errors or img_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
