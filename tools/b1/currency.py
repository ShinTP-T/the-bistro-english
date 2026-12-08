"""Money in the English Bistro 1 reads '¥1,234' / '-¥1,234' (owner request 2026-12-07; docs/style_b1.md, Currency).

The game is ANSI (MFC 4.2, *A APIs), and English must work under every Windows code page, so '¥' never travels as
a code-page byte (0xA5 is '¥' only in cp1252; in cp1250 it is 'Ą', in Big5/GBK/UHC a DBCS lead byte):

  * dialog/menu resources are UTF-16: '¥' is written as itself (translation/b1/exe_ui.tsv, dlg:* rows);
  * ANSI text carries the marker byte 0x7F (YEN_MARK) instead: script text (translation '¥' -> 0x7F at build time),
    the money formatter below and the Loan dialog's combo strings. 0x7F is ASCII, survives FormatMessage, sprintf,
    the script tokenizer and every code page, and is never part of a DBCS character (no lead/trail byte is 0x7F);
  * the four ANSI->UTF-16 doors that money text goes through are hooked (call sites patched to stubs): when the
    string contains 0x7F, the stub converts it with MultiByteToWideChar(CP_ACP) (so user text in any code page stays
    right), turns U+007F into U+00A5 and calls the W function; otherwise it jumps to the original A function.

EXE facts (VERIFIED by disassembly of TW Gold Bistro.exe, 2026-12-07):
  FMT_MONEY 0x45C220  cdecl CString* (CString* ret, int value, int unused): '%d' -> GetCurrencyFormatA(LOCALE_USER_DEFAULT,
            LOCALE_NOUSEROVERRIDE), skip to the first digit, cut at the first '.', then '%s' / '-%s'. 88 call sites; all
            show money (status panel funds/sales, daily/monthly/yearly reports, rent/deposit, build/item prices, upkeep,
            wages asked, loan repayments, renovation costs, stock value, order total, 'General Settings (Funds %s)');
            guest and dish counts use '%d' instead. Replaced (head -> jmp) by a locale-free formatter that writes
            '-' + YEN_MARK + comma-grouped digits. (The original also gave wrong text on locales whose currency format
            differs from 1,234.00, e.g. de-DE '1.234,00 €' -> '1'.)
  ANSI doors: CWnd::SetDlgItemText -> SetDlgItemTextA at 0x49A974 (event dialog, status panel, most money statics);
            CWnd::SetWindowText -> SetWindowTextA at 0x49AA57 (sheet title 'General Settings (Funds %s)', D145);
            AfxSetWindowText -> SetWindowTextA at 0x4A098D (every DDX_Text value: reports, Restaurant Data);
            CWnd::ExecuteDlgInit -> SendDlgItemMessageA at 0x49A32A (LB_/CB_ADDSTRING from RT_DLGINIT).
  Loan (D173): credit limit = [this+0xDC] / 10000 shown as 'x 10k yen' (cdq/idiv at 0x425302); the division is
            removed so the full amount shows. Combo: RT_DLGINIT 173, ten ' N00 x10,000-yen' strings (Big5); the code only reads the
            selection index (CB_GETCURSEL), amount = (index+1) * 1,000,000.
  Numbers the game reads back with GetWindowText + atoi (0x42F1C0, D145 'Cost' 0x480 and the price/wage edits 0x453)
  stay plain digits; their '¥' is a separate UTF-16 static placed right before them (dialog()).
"""
import copy
import struct

import pepatch

YEN = "¥"
YEN_MARK = "\x7f"
BASE = pepatch.BASE

FMT_MONEY = 0x45C220
CSTRING_FROM_SZ = 0x495108          # CString::CString(LPCSTR), thiscall, ret 4 (VERIFIED)
CREDIT_DIV = 0x425302               # cdq / idiv ecx  (99 F7 F9)
SITES = {  # call [IAT] sites: A import, W name, number of stack args, index of the string arg, message filter
    0x49A974: ("SetDlgItemTextA", "SetDlgItemTextW", 3, 2, None),
    0x49AA57: ("SetWindowTextA", "SetWindowTextW", 2, 1, None),
    0x4A098D: ("SetWindowTextA", "SetWindowTextW", 2, 1, None),
    0x49A32A: ("SendDlgItemMessageA", "SendDlgItemMessageW", 5, 4, (0x143, 0x180)),  # CB_/LB_ADDSTRING
}
MAX_LEN = 1998                      # longer strings pass through unconverted (stack buffer stays < 4 KB)
LOAN_AMOUNTS = [f"{YEN_MARK}{n * 1000000:,}" for n in range(1, 11)]


# ------------------------------------------------------------------ translation text
def encode_text(prefix, uid, en):
    """Called by build.Text for every English unit. Script text ('s'): '¥' -> YEN_MARK. EXE text ('e'): '¥' only in
    dialog/menu resources (UTF-16); string-table and .data strings are read as ANSI (LoadStringA would turn '¥'
    into a code-page byte), so '¥' there is an error. Returns (text, error or None)."""
    if YEN not in en:
        return en, None
    if YEN_MARK in en:
        return en, f"{uid}: contains the 0x7F yen marker"
    if prefix == "s":
        return en.replace(YEN, YEN_MARK), None
    if uid.startswith(("dlg:", "menu:")):
        return en, None
    return en, f"{uid}: '{YEN}' is only allowed in dialogs, menus and script text"


def plain(en):
    """Text with the allowed yen sign removed, for the ASCII check."""
    return en.replace(YEN, "")


# ------------------------------------------------------------------ dialogs (UTF-16 resources)
SS_TYPE = 0x1F
SS_RIGHT = 0x2
WS_VISIBLE = 0x10000000


def _hide(d, ident, i, log, expect=("yen",)):
    it = d.items[i]
    assert it.title in expect, f"{ident} #{i}: expected {expect}, found {it.title!r}"
    it.style &= ~WS_VISIBLE
    it.title = ""
    log.append(f"{ident} #{i}: unit hidden (money shows '{YEN}')")


def _sign_before(d, ident, ref, log, item=None):
    """A right-aligned '¥' static that ends where control `ref` starts (reuse `item` or append a copy of a static)."""
    r = d.items[ref]
    src = d.items[item] if item is not None else next(x for x in d.items if x.cls == 0x82 and isinstance(x.title, str))
    s = src if item is not None else copy.copy(src)
    s.style = (s.style & ~SS_TYPE & ~0x4000) | SS_RIGHT | WS_VISIBLE
    s.title, s.cx, s.cy = YEN, 7, 8
    s.x = r.x - 7
    s.y = r.y + 2 if r.cls == 0x81 else r.y   # edit box: its text sits about 2 dlu inside the border
    if item is None:
        s.id = 0xFFFFFFFF if d.ex else 0xFFFF
        d.items.append(s)
    log.append(f"{ident}: '{YEN}' before #{ref}")
    return s


def _left(it):
    it.style &= ~SS_TYPE  # SS_LEFT


def dialog(d, ident, log):
    """Per-dialog money layout; runs after dlgfit.widen() and dialog_layout.finish() (build.py hook)."""
    it = d.items
    if ident in ("D149", "D150"):          # wage edit (read back as a number): '¥' left of the box, no 'yen' after it
        lab, edit, unit = (13, 14, 16) if ident == "D149" else (11, 12, 14)
        assert it[unit].title in ("yen", YEN), (ident, it[unit].title)
        _sign_before(d, ident, edit, log, item=unit)
        it[lab].cx = min(it[lab].cx, it[edit].x - 8 - it[lab].x)
    elif ident == "D145":                  # dish card: cost (static, read back) and price (edit)
        cost, price = 7, 9
        lab_cost, lab_price = 6, 8
        it[lab_cost].cx = min(it[lab_cost].cx, it[cost].x - it[lab_cost].x)
        sign = _sign_before(d, ident, cost, log)
        _left(it[cost])                    # the digits follow the sign: '¥350'
        sign.y = it[cost].y
        _sign_before(d, ident, price, log)
        it[lab_price].cx = min(it[lab_price].cx, it[price].x - 8 - it[lab_price].x)
    elif ident in ("D151", "D152"):
        _hide(d, ident, 12, log)
    elif ident == "D155":
        _hide(d, ident, 12, log)
        _hide(d, ident, 14, log)
        _hide(d, ident, 13, log, expect=(" ",))
        for i in (8, 9, 10):               # funds / guests / sales end at the panel's right margin
            it[i].cx = 316 - it[i].x
    elif ident == "D170":
        _hide(d, ident, 13, log)
    elif ident == "D171":
        for i in (14, 15, 16, 17):
            _hide(d, ident, i, log)
    elif ident == "D173":
        _hide(d, ident, 2, log, expect=("x10k yen",))
        for i in (10, 18, 19, 20):
            _hide(d, ident, i, log)
        it[1].x, it[1].cx = it[0].x, 70    # credit limit, full amount, under its label
        _left(it[1])
        right = 247                        # repayments end where 'yen' ended
        it[9].cx = right - it[9].x
        for i in (15, 16, 17):
            it[i].x, it[i].cx = 206, right - 206
    elif ident in ("D143", "D175"):        # Power / Supplies / Misc (/ Claims) values: 2 dlu more for the sign
        for i in ((15, 17, 19) if ident == "D143" else (18, 20, 22, 24)):
            if it[i].cx == 36 and it[i].style & SS_TYPE == SS_RIGHT:
                it[i].x, it[i].cx = it[i].x - 2, 38
                log.append(f"{ident} #{i}: 2 dlu wider (left) for '{YEN}'")
    elif ident in ("D182", "D183"):        # monthly grid: cells 35 -> 38 dlu, right edges (and month headers) kept
        for i in list(range(13, 31)) + list(range(34, 52)):
            assert it[i].cx == 35 and it[i].style & SS_TYPE == SS_RIGHT, (ident, i, it[i].cx)
            it[i].x, it[i].cx = it[i].x - 3, 38
        log.append(f"{ident}: grid cells 3 dlu wider (left) for '{YEN}'")
    elif ident == "D174":
        assert it[17].title == "100,000", it[17].title   # A/C renovation cost: fixed text, never set by code
        it[17].title = YEN + "100,000"


# ------------------------------------------------------------------ EXE code
def _asm_fmt(va):
    """cdecl CString* fmt(CString* ret, int v, int): '-'? YEN_MARK digits with ',' every 3."""
    h = bytes.fromhex
    c = bytearray()
    c += h("55 8BEC 83EC20 53 57 56")                 # push ebp; mov ebp,esp; sub esp,32; push ebx/edi/esi
    c += h("8B450C 8D7DFF C60700 8BD8")                # eax=v; edi=ebp-1; [edi]=0; ebx=v
    c += h("85C0 7D02 F7D8")                           # test; jge +2; neg eax
    c += h("33C9 BE0A000000")                          # ecx=0 (digits in group); esi=10
    loop = len(c)
    c += h("83F903 7506 4F C6072C 33C9")               # cmp ecx,3; jne +6; dec edi; mov [edi],','; xor ecx,ecx
    c += h("33D2 F7F6 80C230 4F 8817 41 85C0")         # xor edx; div esi; add dl,'0'; dec edi; [edi]=dl; inc ecx; test
    c += b"\x75" + bytes([(loop - (len(c) + 2)) & 0xFF])  # jnz loop
    c += h("4F C6077F")                                # dec edi; [edi]=0x7F
    c += h("85DB 7D04 4F C6072D")                      # test ebx; jge +4; dec edi; [edi]='-'
    c += h("57 8B4D08")                                # push edi; ecx=ret
    c += b"\xE8" + struct.pack("<i", CSTRING_FROM_SZ - (va + len(c) + 5))
    c += h("8B4508 5E 5F 5B 8BE5 5D C3")               # eax=ret; pop; leave; ret
    return bytes(c)


class Code:
    def __init__(self, va):
        self.va, self.b, self.fix = va, bytearray(), []

    def here(self):
        return self.va + len(self.b)

    def raw(self, hx):
        self.b += bytes.fromhex(hx)

    def imm(self, v):
        self.b += struct.pack("<I", v & 0xFFFFFFFF)

    def rel(self, op, target):                      # target: int VA or label name (fixed later)
        self.raw(op)
        self.fix.append((len(self.b), target))
        self.b += b"\0\0\0\0"

    def done(self, labels):
        for at, t in self.fix:
            t = labels[t] if isinstance(t, str) else t
            struct.pack_into("<i", self.b, at, t - (self.va + at + 4))
        return bytes(self.b)


def patch_exe(p, log):
    """build.py hook (after resources are rewritten): formatter, ANSI doors, Loan credit limit and combo."""
    h = bytes.fromhex
    imp = {i.name.decode(): i.address for e in p.pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}

    def at(va, n):
        o = p.off(va - BASE)
        return o, bytes(p.b[o:o + n])

    # 1. money formatter
    o, old = at(FMT_MONEY, 6)
    assert old == h("64A100000000"), "currency: unexpected formatter head"
    new_fmt = p.alloc_code(_asm_fmt)
    p.b[o:o + 6] = b"\xE9" + struct.pack("<i", new_fmt - (FMT_MONEY + 5)) + b"\x90"
    log.append(f"money formatter 0x{FMT_MONEY:X} -> 0x{new_fmt:X} (sign + grouped digits, locale-free)")

    # 2. data: W-function slots (resolved on first use), their names, 'USER32.dll'
    wnames = sorted({s[1] for s in SITES.values()})
    slots = BASE + p.alloc(bytes(4 * len(wnames)))
    names = [BASE + p.alloc(n.encode("ascii") + b"\0") for n in wnames]
    name_tab = BASE + p.alloc(b"".join(struct.pack("<I", n) for n in names))
    user32 = BASE + p.alloc(b"USER32.dll\0")

    def helpers(va):
        a = Code(va); L = {}
        # getfn: in eax = index; out eax = function or 0. Keeps ebx/esi/edi.
        L["getfn"] = a.here()
        a.raw("53 8D1C85"); a.imm(slots)                         # push ebx; lea ebx,[eax*4+slots]
        a.raw("8B03 85C0"); a.rel("0F85", "g_done")              # mov eax,[ebx]; test; jnz done
        a.raw("68"); a.imm(user32); a.raw("FF15"); a.imm(imp["GetModuleHandleA"])
        a.raw("85C0"); a.rel("0F84", "g_done")
        a.raw("8BCB 81E9"); a.imm(slots)                         # ecx = ebx - slots (= 4*index)
        a.raw("FFB1"); a.imm(name_tab)                           # push [ecx+name_tab]
        a.raw("50 FF15"); a.imm(imp["GetProcAddress"])
        a.raw("8903")                                            # mov [ebx],eax
        L["g_done"] = a.here()
        a.raw("5B C3")
        # scan: esi = string; out eax = length if it holds 0x7F and is short enough, else -1. Uses ecx/edx.
        L["scan"] = a.here()
        a.raw("81FE00000100"); a.rel("0F82", "s_no")             # cmp esi,0x10000; jb no (NULL / resource id)
        a.raw("33C0 33D2")
        L["s_loop"] = a.here()
        a.raw("8A0C06 84C9"); a.rel("0F84", "s_end")             # mov cl,[esi+eax]; test; jz end
        a.raw("80F97F 7501 42 40")                               # cmp cl,7F; jne +1; inc edx; inc eax
        a.raw("3D"); a.imm(MAX_LEN); a.rel("0F87", "s_no")
        a.rel("E9", "s_loop")
        L["s_end"] = a.here()
        a.raw("85D2"); a.rel("0F84", "s_no"); a.raw("C3")
        L["s_no"] = a.here()
        a.raw("83C8FF C3")
        # conv: esi = src, edi = dst, ecx = chars incl. NUL. MultiByteToWideChar(CP_ACP), then U+007F -> U+00A5.
        L["conv"] = a.here()
        a.raw("66C70700 00")                                     # mov word [edi],0
        a.raw("51 57 6AFF 56 6A00 6A00 FF15"); a.imm(imp["MultiByteToWideChar"])
        a.raw("8BD7")
        L["c_loop"] = a.here()
        a.raw("668B02 6685C0"); a.rel("0F84", "c_end")
        a.raw("6683F87F 7505 66C702A500 83C202"); a.rel("E9", "c_loop")
        L["c_end"] = a.here()
        a.raw("C3")
        return a, L

    box = {}

    def build_helpers(va):
        a, box["L"] = helpers(va)
        return a.done(box["L"])
    p.alloc_code(build_helpers)
    getfn, scan, conv = box["L"]["getfn"], box["L"]["scan"], box["L"]["conv"]

    stubs = {}
    for site, (aname, wname, nargs, si, msgs) in sorted(SITES.items()):
        key = (aname, wname, nargs, si, msgs)
        if key not in stubs:
            def stub(va, aname=aname, wname=wname, nargs=nargs, si=si, msgs=msgs):
                s = Code(va); arg = lambda i: f"{8 + 4 * i:02X}"
                s.raw("55 8BEC 56 57")
                if msgs:
                    s.raw("8B45" + arg(2))                       # mov eax,[ebp+msg]
                    for m in msgs:
                        s.raw("3D"); s.imm(m); s.rel("0F84", "go")
                    s.rel("E9", "pass")
                    s.labels = {"go": s.here()}
                else:
                    s.labels = {}
                s.raw("8B75" + arg(si))                          # mov esi,[ebp+str]
                s.rel("E8", scan)
                s.raw("83F8FF"); s.rel("0F84", "pass")
                s.raw("8D4801 8D044D03000000 83E0FC 2BE0 8BFC")   # ecx=len+1; eax=(2ecx+3)&~3; sub esp; edi=esp
                s.rel("E8", conv)
                s.raw("B8"); s.imm(wnames.index(wname)); s.rel("E8", getfn)
                s.raw("85C0"); s.rel("0F84", "pass")
                for i in reversed(range(nargs)):
                    s.raw("57" if i == si else "FF75" + arg(i))
                s.raw("FFD0 8D65F8 5F 5E 5D C2"); s.b += struct.pack("<H", 4 * nargs)
                s.labels["pass"] = s.here()
                s.raw("8D65F8 5F 5E 5D FF25"); s.imm(imp[aname])
                return s.done(s.labels)
            sva = p.alloc_code(stub)
            stubs[key] = BASE + p.alloc(struct.pack("<I", sva))  # pointer slot for 'call [slot]'
        o, old = at(site, 6)
        assert old == b"\xFF\x15" + struct.pack("<I", imp[aname]), f"currency: unexpected call at {site:X}"
        struct.pack_into("<I", p.b, o + 2, stubs[key])
        log.append(f"0x{site:X}: {aname} -> yen-aware stub ({wname} when the text holds the yen marker)")

    # 3. Loan: credit limit in full yen
    o, old = at(CREDIT_DIV, 3)
    assert old == h("99F7F9"), "currency: unexpected credit-limit division"
    p.b[o:o + 3] = b"\x90\x90\x90"
    log.append("D173 credit limit: full amount (no /10000)")

    # 4. Loan combo strings (RT_DLGINIT 173)
    patch_dlginit(p, log)


def patch_dlginit(p, log):
    for t in p.pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id != 240:
            continue
        for e in t.directory.entries:
            if e.id != 173:
                continue
            for lang in e.directory.entries:
                ds = lang.data.struct
                old = p.pe.get_data(ds.OffsetToData, ds.Size)
                recs, q = [], 0
                while q + 2 <= len(old) and struct.unpack_from("<H", old, q)[0]:
                    ctl, msg, n = struct.unpack_from("<HHI", old, q)
                    recs.append((ctl, msg, old[q + 8:q + 8 + n])); q += 8 + n
                assert len(recs) == 10 and all(r[0] == 0x522 for r in recs), "D173 DLGINIT: unexpected layout"
                new = b"".join(struct.pack("<HHI", c, m, len(s) + 1) + s.encode("ascii") + b"\0"
                               for (c, m, _), s in zip(recs, LOAN_AMOUNTS)) + b"\0\0"
                if len(new) <= ds.Size:
                    o = p.off(ds.OffsetToData)
                    p.b[o:o + ds.Size] = new + bytes(ds.Size - len(new))
                else:
                    struct.pack_into("<I", p.b, ds.get_file_offset(), p.alloc(new))
                struct.pack_into("<I", p.b, ds.get_file_offset() + 4, len(new))
                log.append("D173 loan amounts: yen sign + full amount")
