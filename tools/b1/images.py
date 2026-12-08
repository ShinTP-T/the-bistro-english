"""English versions of Bistro 1's pictures with Japanese lettering, made at build time from the player's files.

The recipes live in translation/b1/images.py (English text, boxes, fonts and colours only; no game pixels).
Each recipe is applied to the player's own DAR frame (or EXE icon): Japanese lettering is removed by
filling or "healing" (background re-grown from the surrounding pixels, then dithered), English is drawn
with Windows GDI (tools/b1/gditext.py), and the result is mapped back onto the file's own palette.
Untouched pixels keep their original palette index; the palette itself never changes.

usage: python -I tools/b1/images.py apply   <game folder> <out folder>   write changed DARs into out
       python -I tools/b1/images.py preview <game folder> [out dir] [--only=NAME]
                                                     before/after PNG sheets (default work/b1/img_preview)
       python -I tools/b1/images.py sha1    <game folder>                print the source hash of each recipe
Docs: docs/images_b1.md.
"""
import ast
import hashlib
import math
import os
import random
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "extract"))
import dar as D  # noqa: E402
import gditext  # noqa: E402

SPEC_PATH = os.path.join(ROOT, "translation", "b1", "images.py")


# ------------------------------------------------------------------ spec
def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def load_spec(path=SPEC_PATH):
    """Read the recipe file: top-level NAME = <literal> assignments only (parsed, never executed)."""
    tree = ast.parse(read(path).decode("utf-8"), path)
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue  # docstring
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            raise ValueError(f"{path}:{node.lineno}: only NAME = literal assignments are allowed")
        out[node.targets[0].id] = ast.literal_eval(node.value)
    _check_ascii(out, path)
    return out


def _check_ascii(v, where):
    if isinstance(v, str):
        if not v.isascii():
            raise ValueError(f"{where}: non-ASCII text {v!r}")
    elif isinstance(v, dict):
        for k, x in v.items():
            _check_ascii(k, where)
            _check_ascii(x, where)
    elif isinstance(v, (list, tuple)):
        for x in v:
            _check_ascii(x, where)


def style_of(spec, st):
    """A style is a name in STYLES, or a dict that may name a "base" style to extend."""
    styles = spec.get("STYLES", {})
    if isinstance(st, str):
        st = {"base": st}
    st = dict(st)
    chain = []
    while "base" in st:
        b = st.pop("base")
        if b not in styles:
            raise KeyError(f"unknown style {b!r}")
        chain.append(st)
        st = dict(styles[b])
    for over in reversed(chain):
        st.update(over)
    return {k: v for k, v in st.items() if v is not None}  # None removes an inherited key


def short_sha1(b):
    return hashlib.sha1(b).hexdigest()[:12]


def find_file(base, rel):
    """Case-insensitive lookup of rel (forward slashes) under base; returns the real path or None."""
    p = base
    for part in rel.split("/"):
        try:
            names = {n.lower(): n for n in os.listdir(p)}
        except OSError:
            return None
        if part.lower() not in names:
            return None
        p = os.path.join(p, names[part.lower()])
    return p


# ------------------------------------------------------------------ canvas
_BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def _dist(a, b):
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return 2 * dr * dr + 4 * dg * dg + 3 * db * db


def _inside(poly, x, y):
    """Even-odd point-in-polygon test; poly = [(x, y), ...]."""
    ins = False
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            ins = not ins
    return ins


class Canvas:
    """An indexed image being edited in RGB.  kind: 0 untouched, 1 solid (nearest colour), 2 dithered."""

    def __init__(self, w, h, idx, opaque, pal, allowed):
        self.w, self.h = w, h
        self.idx = list(idx)
        self.opaque = list(opaque)
        self.pal = pal
        self.allowed = allowed  # palette indices new pixels may use
        self.rgb = [list(pal[i]) for i in self.idx]
        self.kind = bytearray(w * h)
        self.rng = random.Random(0)

    # -- pixel helpers
    def put(self, x, y, rgb, a=1.0, kind=1):
        if not (0 <= x < self.w and 0 <= y < self.h) or a <= 0:
            return
        i = y * self.w + x
        if not self.opaque[i]:
            return
        c = self.rgb[i]
        self.rgb[i] = [c[k] * (1 - a) + rgb[k] * a for k in range(3)] if a < 1 else list(rgb)
        self.kind[i] = max(self.kind[i], kind) if a < 1 else kind

    def box(self, b):
        x0, y0, x1, y1 = b
        if not (0 <= x0 < x1 <= self.w and 0 <= y0 < y1 <= self.h):
            raise ValueError(f"box {b} outside {self.w}x{self.h}")
        return x0, y0, x1, y1

    def edge_colour(self, b):
        """Most common original colour on the 1-pixel ring just outside box b (inside the image)."""
        x0, y0, x1, y1 = b
        cnt = {}
        for y in range(y0 - 1, y1 + 1):
            for x in range(x0 - 1, x1 + 1):
                if x0 <= x < x1 and y0 <= y < y1 or not (0 <= x < self.w and 0 <= y < self.h):
                    continue
                c = tuple(self.pal[self.idx[y * self.w + x]])
                cnt[c] = cnt.get(c, 0) + 1
        return max(cnt, key=cnt.get)

    def colour(self, c, b=None):
        if c == "edge":
            return self.edge_colour(b)
        return tuple(c)

    # -- ops
    def op_fill(self, b, c):
        x0, y0, x1, y1 = self.box(b)
        rgb = self.colour(c, b)
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.put(x, y, rgb)

    def _select(self, b, sel):
        """Pixels of box b to heal: all of them, or those near/far from given colours (then grown)."""
        x0, y0, x1, y1 = self.box(b)
        pts = set()
        sel = sel or {}
        near, far, tol = sel.get("near"), sel.get("far"), sel.get("tol", 40)
        if near is not None and not isinstance(near[0], (list, tuple)):
            near = [near]
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = self.rgb[y * self.w + x]
                if near is not None:
                    ok = any(max(abs(c[k] - n[k]) for k in range(3)) <= tol for n in near)
                elif far is not None:
                    ok = max(abs(c[k] - far[k]) for k in range(3)) > tol
                else:
                    ok = True
                if ok:
                    pts.add((x, y))
        for _ in range(sel.get("grow", 0)):
            pts |= {(x + dx, y + dy) for x, y in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if x0 <= x + dx < x1 and y0 <= y + dy < y1}
        if sel.get("poly"):  # keep only pixels whose centre lies inside the polygon (slanted signs)
            pts = {p for p in pts if _inside(sel["poly"], p[0] + 0.5, p[1] + 0.5)}
        return pts

    def op_heal(self, b, sel=None):
        """Re-grow the background over the selected pixels: each one starts from the nearest unselected pixel
        in each of the 4 directions (inverse-square-distance weights, sampled through a 5x5 average so the
        source dither does not streak), then a few smoothing passes; mapped back with ordered dithering."""
        pts = self._select(b, sel)
        if not pts:
            raise ValueError(f"heal {b}: nothing selected")
        w, h = self.w, self.h
        known = {}

        def sample(x, y):
            if (x, y) not in known:
                n, s = 0, [0.0, 0.0, 0.0]
                for yy in range(max(0, y - 2), min(h, y + 3)):
                    for xx in range(max(0, x - 2), min(w, x + 3)):
                        if (xx, yy) not in pts and self.opaque[yy * w + xx]:
                            c = self.rgb[yy * w + xx]
                            s = [s[k] + c[k] for k in range(3)]
                            n += 1
                known[(x, y)] = [v / n for v in s]
            return known[(x, y)]
        new = {}
        for x, y in pts:
            acc, wt = [0.0, 0.0, 0.0], 0.0
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for d in range(1, max(w, h)):
                    xx, yy = x + dx * d, y + dy * d
                    if not (0 <= xx < w and 0 <= yy < h):
                        break
                    if (xx, yy) not in pts and self.opaque[yy * w + xx]:
                        c = sample(xx, yy)
                        k = 1.0 / (d * d)
                        acc = [acc[j] + c[j] * k for j in range(3)]
                        wt += k
                        break
            if wt:
                new[(x, y)] = [a / wt for a in acc]
        for _ in range(sel.get("smooth", 8) if sel else 8):  # Jacobi passes; known pixels are fixed
            nxt = {}
            for (x, y), c in new.items():
                acc, n = [0.0, 0.0, 0.0], 0
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    v = new.get(q)
                    if v is None and 0 <= q[0] < w and 0 <= q[1] < h and self.opaque[q[1] * w + q[0]]:
                        v = sample(*q)
                    if v is not None:
                        acc = [acc[k] + v[k] for k in range(3)]
                        n += 1
                nxt[(x, y)] = [a / n for a in acc] if n else c
            new = nxt
        amp = (sel or {}).get("noise", 0)
        for (x, y), c in new.items():
            if amp:
                c = [v + self.rng.uniform(-amp, amp) for v in c]
            self.put(x, y, c, kind=2)

    def op_radial(self, b, sel, sb, ssel):
        """Re-synthesise a radial gradient over the selected pixels of box b. The gradient's centre and its
        colour-by-radius profile are fitted to the untouched pixels of box sb that match ssel; the result is
        ordered-dithered like the original art."""
        pts = self._select(b, sel)
        if not pts:
            raise ValueError(f"radial {b}: nothing selected")
        w = self.w
        smp = [(x, y, self.rgb[y * w + x]) for x, y in self._select(sb, ssel) if (x, y) not in pts]
        if len(smp) < 100:
            raise ValueError(f"radial {sb}: too few samples ({len(smp)})")
        sub = smp[::max(1, len(smp) // 4000)]

        def cost(cx, cy, bw=6):
            acc = {}
            for x, y, c in sub:
                k = int(math.hypot(x - cx, y - cy) / bw)
                a = acc.setdefault(k, [0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
                a[0] += 1
                for j in range(3):
                    a[1 + j] += c[j]
                    a[4 + j] += c[j] * c[j]
            return sum(a[4 + j] - a[1 + j] ** 2 / a[0] for a in acc.values() for j in range(3))
        x0, y0, x1, y1 = self.box(sb)
        best = min(((cost(cx, cy), cx, cy) for cx in range(x0, x1, 16) for cy in range(y0, y1, 16)))
        for step, span in ((4, 16), (1, 4)):
            _, bx, by = best
            best = min(((cost(cx, cy), cx, cy) for cx in range(bx - span, bx + span + 1, step)
                        for cy in range(by - span, by + span + 1, step)))
        _, cx, cy = best
        bw = 2.0
        prof = {}
        for x, y, c in smp:
            a = prof.setdefault(int(math.hypot(x - cx, y - cy) / bw), [0, 0.0, 0.0, 0.0])
            a[0] += 1
            for j in range(3):
                a[1 + j] += c[j]
        keys = sorted(prof)
        mean = {k: [prof[k][1 + j] / prof[k][0] for j in range(3)] for k in keys}

        dense = []  # one entry per bin from 0 to the last sampled bin, gaps interpolated
        for k in range(keys[-1] + 1):
            lo = max((q for q in keys if q <= k), default=keys[0])
            hi = min((q for q in keys if q >= k), default=keys[-1])
            f = 0 if hi == lo else (k - lo) / (hi - lo)
            dense.append([mean[lo][j] * (1 - f) + mean[hi][j] * f for j in range(3)])

        def at(r):
            t = min(max(r / bw - 0.5, 0), len(dense) - 1)
            i = min(int(t), len(dense) - 2) if len(dense) > 1 else 0
            f = t - i
            return [dense[i][j] * (1 - f) + dense[min(i + 1, len(dense) - 1)][j] * f for j in range(3)]
        # The art is ordered-dithered with a screen-aligned pattern: copy the colour the original uses at the
        # same radius and the same pattern phase (x mod 8, y mod 8), so the texture continues seamlessly.
        votes = {}
        for x, y, c in smp:
            k = ((x % 8, y % 8), int(math.hypot(x - cx, y - cy)))
            v = votes.setdefault(k, {})
            v[tuple(c)] = v.get(tuple(c), 0) + 1
        for x, y in pts:
            r = math.hypot(x - cx, y - cy)
            ph = (x % 8, y % 8)
            got = None
            for span in (1, 2, 3):  # pool neighbouring radii, nearest first, until there are votes
                pool = {}
                for dr in range(-span, span + 1):
                    for col, n in votes.get((ph, int(r) + dr), {}).items():
                        pool[col] = pool.get(col, 0) + n * (span + 1 - abs(dr))
                if pool:
                    got = max(pool, key=pool.get)
                    break
            if got is not None:
                self.put(x, y, got, kind=1)
            else:
                self.put(x, y, at(r), kind=2)
        self.radial_centre = (cx, cy)

    def op_checker(self, b, sel, c1, c2):
        """Fill the selected pixels with a 1-pixel checkerboard of two colours (c1 where x + y is even), like
        the two-colour dithered sign faces of the town scenery."""
        pts = self._select(b, sel)
        if not pts:
            raise ValueError(f"checker {b}: nothing selected")
        for x, y in pts:
            self.put(x, y, tuple(c1) if (x + y) % 2 == 0 else tuple(c2))

    def op_line(self, p0, p1, c, w=1):
        """Straight line from p0 to p1 (pixel centres), w pixels thick (extra pixels go down/right), to
        restore thin outlines that lettering was painted across."""
        (ax, ay), (bx, by) = p0, p1
        n = max(abs(bx - ax), abs(by - ay), 1)
        vert = abs(by - ay) > abs(bx - ax)
        for i in range(n + 1):
            x, y = round(ax + (bx - ax) * i / n), round(ay + (by - ay) * i / n)
            for k in range(w):
                self.put(x + (k if vert else 0), y + (0 if vert else k), tuple(c))

    def op_recolor(self, b, sel, c):
        """Set the selected pixels of box b to one colour (for flat-colour art such as 16-colour icons)."""
        for x, y in self._select(b, sel):
            self.put(x, y, self.colour(c, b))

    def op_pixels(self, x, y, text, font, c, gap=1):
        """Draw text with a hand-made pixel font (glyph rows of '#' and '.'); x, y = top-left."""
        for ch in text:
            rows = font[ch]
            for yy, row in enumerate(rows):
                for xx, p in enumerate(row):
                    if p == "#":
                        self.put(x + xx, y + yy, tuple(c))
            x += len(rows[0]) + gap

    def op_copy(self, b, dx, dy, sel=None):
        """Copy the pixels of box b by (dx, dy); sel {"poly": [...]} keeps only those landing inside the
        polygon (destination coordinates), to patch one slanted window from a clean twin."""
        x0, y0, x1, y1 = self.box(b)
        poly = (sel or {}).get("poly")
        blk = [(x, y, self.rgb[y * self.w + x][:]) for y in range(y0, y1) for x in range(x0, x1)
               if not poly or _inside(poly, x + dx + 0.5, y + dy + 0.5)]
        for x, y, c in blk:
            self.put(x + dx, y + dy, c, kind=1)

    def op_replace(self, b, text, st, tb=None):
        """Fill box b with the colour around it, then draw text in tb (default b)."""
        self.op_fill(b, "edge")
        return self.op_text(tuple(tb or b), text, st)

    def op_text(self, b, text, st):
        x0, y0, x1, y1 = self.box(b)
        px = st["px"]
        # shear: upright letters on a sloping baseline (lettering on an isometric wall). Every pixel moves
        # down by shear * (x - box centre), so all lines of all text ops on one sign stay parallel.
        sh, xc = st.get("shear", 0), (x0 + x1) / 2
        while True:
            lines = [line_glyphs(t, dict(st, px=px)) for t in text.split("\n")]
            lh = st.get("lh", px + 1) * px / st["px"]
            cap_h = max(g.base - g.cap for g in lines)
            lv = lh * math.cos(math.radians(st.get("angle", 0)))  # line step along the page
            block_h = cap_h + lv * (len(lines) - 1)
            inks = [g.ink(st.get("threshold") or 0.02) for g in lines]
            widest = max(i[2] - i[0] for i in inks)
            tall = max(i[3] - i[1] for i in inks) if st.get("angle") else block_h
            tall += abs(sh) * widest
            if not st.get("fit") or (widest <= x1 - x0 and tall <= y1 - y0) or px <= st.get("min_px", 6):
                break
            px -= 1
        va = st.get("valign", "m")
        top = y0 if va == "t" else y1 - block_h if va == "b" else y0 + (y1 - y0 - block_h) / 2
        placed = []
        for n, (g, ink) in enumerate(zip(lines, inks)):
            al = st.get("align", "c")
            iw = ink[2] - ink[0]
            lx = x0 if al == "l" else x1 - iw if al == "r" else x0 + (x1 - x0 - iw) / 2
            # rotated block: lower lines move along the rotated vertical axis
            sk = (n - (len(lines) - 1) / 2) * lh * math.sin(math.radians(st.get("angle", 0)))
            ox = round(lx + sk) - ink[0] + st.get("dx", 0)
            oy = round(top + n * lv - g.cap) + st.get("dy", 0)
            placed.append((g, ox, oy))
            if not st.get("overflow"):
                s0, s1 = sorted((sh * (ox + ink[0] - xc), sh * (ox + ink[2] - 1 - xc)))
                bx = (ox + ink[0], round(oy + ink[1] + s0), ox + ink[2], round(oy + ink[3] + s1))
                if bx[0] < x0 or bx[1] < y0 - 1 or bx[2] > x1 or bx[3] > y1 + 1:
                    raise ValueError(f"text {text!r} ink {bx} does not fit box {b} (px {px})")
        self.draw(placed, dict(st, _xc=xc) if sh else st)
        return px

    def draw(self, placed, st):
        thr = st.get("threshold")
        col = st.get("color", (0, 0, 0))
        sh, xc = st.get("shear", 0), st.get("_xc", 0)
        layers = []
        if "shadow" in st:
            dx, dy, c = st["shadow"]
            ow = st["outline"][1] if "outline" in st else 0
            layers.append((c, ow, dx, dy))
        if "outline" in st:
            c, ow = st["outline"]
            layers.append((c, ow, 0, 0))
        layers.append((col, 0, 0, 0))
        for c, grow, dx, dy in layers:
            for g, ox, oy in placed:
                cov = g.cov if not grow else dilate(g, grow)
                ink = g.ink()
                for yy in range(g.h):
                    for xx in range(g.w):
                        a = cov[yy * g.w + xx]
                        if a <= 0.02:
                            continue
                        if thr is not None:
                            a = 1.0 if a >= thr else 0.0
                        rgb = c
                        if isinstance(c[0], (list, tuple)):  # vertical gradient over the line's ink
                            t = min(1.0, max(0.0, (yy - ink[1]) / max(1, ink[3] - ink[1] - 1)))
                            rgb = [c[0][k] * (1 - t) + c[1][k] * t for k in range(3)]
                        sy = round(sh * (ox + xx - xc)) if sh else 0
                        self.put(ox + xx + dx, oy + yy + dy + sy, rgb, min(a, 1.0), kind=1)

    # -- palette mapping
    def indices(self):
        """Final palette indices: untouched pixels keep theirs; solid pixels take the nearest allowed colour;
        healed pixels mix the two nearest suitable colours with a 4x4 Bayer pattern (like the game's art)."""
        w = self.w
        cache = {}
        pal = self.pal

        def nearest(c):
            k = (round(c[0]), round(c[1]), round(c[2]))
            if k not in cache:
                cache[k] = min(self.allowed, key=lambda i: _dist(pal[i], k))
            return cache[k]
        out = list(self.idx)
        for i in range(w * self.h):
            kd = self.kind[i]
            if not kd:
                continue
            c = self.rgb[i]
            j = nearest(c)
            if kd == 1 and tuple(pal[self.idx[i]]) == tuple(pal[j]):
                j = self.idx[i]
            elif kd == 2:
                p1 = pal[j]
                j2 = nearest([min(255, max(0, c[k] + 2 * (c[k] - p1[k]))) for k in range(3)])
                p2 = pal[j2]
                dd = sum((p2[k] - p1[k]) ** 2 for k in range(3))
                if dd:
                    t = sum((c[k] - p1[k]) * (p2[k] - p1[k]) for k in range(3)) / dd
                    if t > (_BAYER[(i // w) % 4][(i % w) % 4] + 0.5) / 16:
                        j = j2
            out[i] = j
        return out

    def rgba(self, final=True):
        idx = self.indices() if final else self.idx
        out = bytearray(self.w * self.h * 4)
        for i, j in enumerate(idx):
            if self.opaque[i]:
                out[4 * i:4 * i + 4] = bytes(self.pal[j]) + b"\xff"
        return bytes(out)


def dilate(g, r):
    w, h = g.w, g.h
    offs = [(dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if dx * dx + dy * dy <= r * r + r]
    out = [0.0] * (w * h)
    for y in range(h):
        for x in range(w):
            a = g.cov[y * w + x]
            if a <= 0.02:
                continue
            for dx, dy in offs:
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and out[yy * w + xx] < a:
                    out[yy * w + xx] = a
    return out


def line_glyphs(text, st):
    """One line of text as gditext.Glyphs, padded so outlines/shadows have room.
    st["chars"] (optional): per-character list of [angle, dy] for hand-lettered looks."""
    kw = dict(face=st["font"], px=st["px"], weight=st.get("weight", 700 if st.get("bold") else 400),
              italic=st.get("italic", False), ss=st.get("ss", 1), width=st.get("width", 0))
    pad = 2 + st.get("outline", (0, 0))[1] + max(abs(v) for v in st.get("shadow", (0, 0, 0))[:2])
    if "chars" in st:
        parts = []
        x = 0.0
        sp = st.get("spacing", 0)
        for ch, extra in zip(text, st["chars"] + [[0, 0]] * len(text)):
            ang, dy = extra[0], extra[1]
            g = gditext.render(ch, angle=ang, **kw)
            plain = gditext.render(ch, **kw)
            ink = plain.ink() or (0, 0, plain.w // 3, 1)
            parts.append((g, x - g.cx + (ink[0] + ink[2]) / 2, dy, ink))
            x += ink[2] - ink[0] + sp
        ref = gditext.render("H", **kw)
        H = max(g.h for g, *_ in parts) + 2 * pad + 2 * max(abs(p[2]) for p in parts)
        W = int(x) + 2 * pad + max(g.w for g, *_ in parts)
        cov = [0.0] * (W * H)
        cy = H / 2
        for g, gx, dy, _ in parts:
            mid = (g.cap + g.base) / 2
            ox, oy = round(gx + pad), round(cy - mid + dy)
            for yy in range(g.h):
                for xx in range(g.w):
                    a = g.cov[yy * g.w + xx]
                    if a and 0 <= ox + xx < W and 0 <= oy + yy < H:
                        k = (oy + yy) * W + ox + xx
                        cov[k] = min(1.0, cov[k] + a)
        half = (ref.base - ref.cap) / 2
        return gditext.Glyphs(W, H, cov, cy + half, cy - half)
    g = gditext.render(text, spacing=st.get("spacing", 0), angle=st.get("angle", 0), **kw)
    W, H = g.w + 2 * pad, g.h + 2 * pad
    cov = [0.0] * (W * H)
    for y in range(g.h):
        cov[(y + pad) * W + pad:(y + pad) * W + pad + g.w] = g.cov[y * g.w:(y + 1) * g.w]
    return gditext.Glyphs(W, H, cov, g.base + pad, g.cap + pad, g.cx + pad)


def run_ops(cv, spec, ops):
    for op in ops:
        name, args = op[0], list(op[1:])
        if name in ("text", "replace"):
            args[2] = style_of(spec, args[2])
        elif name == "pixels":
            args[3] = spec["PIXEL_FONTS"][args[3]]
        getattr(cv, "op_" + name)(*args)
    return cv


# ------------------------------------------------------------------ DAR recipes
def allowed_entries(dar):
    """Palette entries new pixels may use: skip entries flagged in the palette (HYPOTHESIS: animated /
    reserved, see docs/formats/dar.md) unless nearly all are flagged (LOGO.DAR)."""
    free = [i for i in range(256) if not dar.palflags[i]]
    return free if len(free) >= 64 else list(range(256))


def dar_canvas(dar, frame):
    f = dar.frames[frame]
    return Canvas(f.w, f.h, f.px, f.mask, dar.palette, allowed_entries(dar))


def apply_dar(data, rec, spec):
    """Return (new DAR bytes, before canvas, after canvas)."""
    dar = D.decode(data)
    fr = rec.get("frame", 0)
    cv = run_ops(dar_canvas(dar, fr), spec, rec["ops"])
    f = dar.frames[fr]
    f.px = bytearray(cv.indices())
    out = D.encode(dar)
    if D.encode(D.decode(out)) != out:
        raise AssertionError("re-encode mismatch")
    return out, cv


def build(base, out, spec=None, log=None):
    """Apply every IMAGES recipe: read from base, write the changed DAR into out (same relative path).
    Returns a list of error strings (missing file, changed source, text not fitting).
    Several records may name the same file (one per frame): they are applied one after the other."""
    spec = spec or load_spec()
    errors = []
    done = {}  # source path -> bytes written so far
    for rec in spec.get("IMAGES", []):
        rel = rec["file"]
        p = find_file(base, rel)
        if p is None:
            errors.append(f"{rel}: not found")
            continue
        data = read(p)
        if rec.get("sha1") and short_sha1(data) != rec["sha1"]:
            errors.append(f"{rel}: source changed (sha1 {short_sha1(data)} != {rec['sha1']})")
            continue
        try:
            new, _ = apply_dar(done.get(p, data), rec, spec)
        except Exception as e:  # noqa: BLE001  (report, keep building the rest)
            errors.append(f"{rel}: {e}")
            continue
        done[p] = new
        dst = os.path.join(out, os.path.relpath(p, base))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as fh:
            fh.write(new)
        if log is not None:
            log.append(f"image {rel}")
    return errors


# ------------------------------------------------------------------ EXE icons
def pe_resources(exe):
    """Yield (type, id, lang, file_offset, size) for every resource leaf of a PE file (stdlib only)."""
    pe = struct.unpack_from("<I", exe, 0x3C)[0]
    nsec, optsz = struct.unpack_from("<H", exe, pe + 6)[0], struct.unpack_from("<H", exe, pe + 20)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", exe, opt)[0]
    dd = opt + (96 if magic == 0x10B else 112)
    rsrc_rva = struct.unpack_from("<I", exe, dd + 2 * 8)[0]
    secs = []
    for i in range(nsec):
        s = opt + optsz + 40 * i
        vsz, va, rsz, raw = struct.unpack_from("<IIII", exe, s + 8)
        secs.append((va, max(vsz, rsz), raw))

    def off(rva):
        for va, sz, raw in secs:
            if va <= rva < va + sz:
                return rva - va + raw
        raise ValueError(hex(rva))
    root = off(rsrc_rva)

    def entries(d):
        nn, ni = struct.unpack_from("<HH", exe, root + d + 12)
        for k in range(nn + ni):
            name, ptr = struct.unpack_from("<II", exe, root + d + 16 + 8 * k)
            yield (None if name & 0x80000000 else name), ptr
    for t, p1 in entries(0):
        for n, p2 in entries(p1 & 0x7FFFFFFF):
            for lang, p3 in entries(p2 & 0x7FFFFFFF):
                rva, size = struct.unpack_from("<II", exe, root + p3)
                yield t, n, lang, off(rva), size


class Icon:
    """A 1/4/8-bit RT_ICON image (BITMAPINFOHEADER + palette + XOR bits + AND mask)."""

    def __init__(self, data):
        self.d = bytearray(data)
        hs, self.w, h2, _, self.bpp, comp = struct.unpack_from("<IiiHHI", data, 0)
        if self.bpp not in (1, 4, 8) or comp:
            raise ValueError(f"unsupported icon {self.bpp} bpp")
        self.h = h2 // 2
        ncol = struct.unpack_from("<I", data, 32)[0] or 1 << self.bpp
        self.pal = [(data[hs + 4 * i + 2], data[hs + 4 * i + 1], data[hs + 4 * i]) for i in range(ncol)]
        self.xo = hs + 4 * ncol
        self.xs = ((self.w * self.bpp + 31) // 32) * 4
        self.ao = self.xo + self.xs * self.h
        self.as_ = ((self.w + 31) // 32) * 4

    def _bit(self, y, x):
        o = self.xo + (self.h - 1 - y) * self.xs
        per = 8 // self.bpp
        sh = (per - 1 - x % per) * self.bpp
        return o + x // per, sh

    def get(self, x, y):
        o, sh = self._bit(y, x)
        return (self.d[o] >> sh) & ((1 << self.bpp) - 1)

    def set(self, x, y, v):
        o, sh = self._bit(y, x)
        m = ((1 << self.bpp) - 1) << sh
        self.d[o] = (self.d[o] & ~m) | (v << sh)

    def transparent(self, x, y):
        return (self.d[self.ao + (self.h - 1 - y) * self.as_ + x // 8] >> (7 - x % 8)) & 1

    def canvas(self):
        idx = [self.get(x, y) for y in range(self.h) for x in range(self.w)]
        opq = [0 if self.transparent(x, y) else 1 for y in range(self.h) for x in range(self.w)]
        return Canvas(self.w, self.h, idx, opq, self.pal, list(range(len(self.pal))))

    def store(self, cv):
        for i, v in enumerate(cv.indices()):
            self.set(i % self.w, i // self.w, v)
        return bytes(self.d)


def icon_patches(exe_bytes, spec=None, canvases=None):
    """{(3, id, lang): new RT_ICON bytes} for the ICONS recipes; each is the same size as the original.
    An icon that is already the English version (hash "sha1_en", e.g. an EXE built earlier) is returned
    unchanged. Raises ValueError if a recipe's icon is missing or its source hash is neither."""
    spec = spec or load_spec()
    res = {(t, n, lang): (o, s) for t, n, lang, o, s in pe_resources(exe_bytes) if t == 3}
    out = {}
    for rec in spec.get("ICONS", []):
        hits = [k for k in res if k[1] == rec["id"]]
        if not hits:
            raise ValueError(f"icon {rec['id']}: not in EXE")
        for k in hits:
            o, s = res[k]
            data = exe_bytes[o:o + s]
            if rec.get("sha1_en") and short_sha1(data) == rec["sha1_en"]:
                out[k] = bytes(data)
                if canvases is not None:
                    canvases[k] = (Icon(data).canvas(), Icon(data).canvas())
                continue
            if rec.get("sha1") and short_sha1(data) != rec["sha1"]:
                raise ValueError(f"icon {rec['id']}: source changed (sha1 {short_sha1(data)} != {rec['sha1']})")
            ic = Icon(data)
            cv = run_ops(ic.canvas(), spec, rec["ops"])
            out[k] = ic.store(cv)
            assert len(out[k]) == len(data)
            if rec.get("sha1_en") and short_sha1(out[k]) != rec["sha1_en"]:
                raise ValueError(f"icon {rec['id']}: result {short_sha1(out[k])} != sha1_en {rec['sha1_en']}")
            if canvases is not None:
                canvases[k] = (Icon(data).canvas(), cv)
    return out


# ------------------------------------------------------------------ preview
class Sheet:
    def __init__(self, w, h, bg=(48, 48, 56)):
        self.w, self.h = w, h
        self.b = bytearray(bytes(bg) + b"\xff") * (w * h)

    def paste(self, x, y, w, h, rgba, scale=1):
        for yy in range(h * scale):
            for xx in range(w * scale):
                s = 4 * ((yy // scale) * w + xx // scale)
                p = rgba[s:s + 4]
                if p[3] == 0:  # transparent: checker
                    p = b"\xc0\xc0\xc0\xff" if ((xx // 4 + yy // 4) & 1) else b"\x90\x90\x90\xff"
                d = 4 * ((y + yy) * self.w + x + xx)
                self.b[d:d + 4] = p

    def label(self, x, y, text, rgb=(230, 230, 230)):
        g = gditext.render(text, "Tahoma", 11)
        for yy in range(g.h):
            for xx in range(g.w):
                if g.cov[yy * g.w + xx] and 0 <= x + xx < self.w and 0 <= y + yy < self.h:
                    d = 4 * ((y + yy) * self.w + x + xx)
                    self.b[d:d + 3] = bytes(rgb)

    def save(self, path):
        D.write_png(path, self.w, self.h, bytes(self.b), overwrite=True)


def preview(base, outdir, spec=None, only=None):
    """Write per-group before/after sheets at 1x and 3x (2x for the big ones) (rows of: before | after).
    only: substring of file names / group names to restrict the preview to."""
    spec = spec or load_spec()
    os.makedirs(outdir, exist_ok=True)
    groups = {}
    for rec in spec.get("IMAGES", []):
        if only and only.lower() not in (rec["file"] + " " + rec.get("group", "")).lower():
            continue
        p = find_file(base, rec["file"])
        data = read(p)
        try:
            new, cv = apply_dar(data, rec, spec)
        except Exception as e:  # noqa: BLE001
            print("ERROR", rec["file"], e)
            continue
        before = Canvas(cv.w, cv.h, cv.idx, cv.opaque, cv.pal, cv.allowed)
        groups.setdefault(rec.get("group", "misc"), []).append((rec["file"].split("/")[-1], before, cv))
    exe = find_file(base, "Bistro.exe")
    if exe and spec.get("ICONS") and (not only or only in "icons"):
        cvs = {}
        icon_patches(read(exe), spec, cvs)
        groups["icons"] = [(f"icon {k[1]}", b, a) for k, (b, a) in sorted(cvs.items())]
    written = []
    for gname, items in groups.items():
        for scale in (1, 3) if gname not in ("logo", "scenery") else (1, 2):  # 640x480 frames: 2x is enough
            if gname == "icons":
                scale *= 4
            mw = max(c.w for _, c, _ in items) * scale
            mh = max(c.h for _, c, _ in items) * scale
            cols = max(1, min(len(items), (1400 // (2 * mw + 30)) or 1))
            cw, ch = 2 * mw + 30, mh + 22
            rows = -(-len(items) // cols)
            sh = Sheet(cols * cw + 10, rows * ch + 10)
            for n, (name, b, a) in enumerate(items):
                x, y = 10 + (n % cols) * cw, 10 + (n // cols) * ch
                sh.label(x, y, name)
                sh.paste(x, y + 16, b.w, b.h, b.rgba(final=False), scale)
                sh.paste(x + mw + 8, y + 16, a.w, a.h, a.rgba(), scale)
            path = os.path.join(outdir, f"{gname}_{scale}x.png")
            sh.save(path)
            written.append(path)
    return written


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    cmd, base = sys.argv[1], sys.argv[2]
    spec = load_spec()
    if cmd == "apply":
        errors = build(base, sys.argv[3], spec)
        for e in errors:
            print("ERROR", e)
        return 1 if errors else 0
    if cmd == "preview":
        args = [a for a in sys.argv[3:] if not a.startswith("--only=")]
        only = next((a[7:] for a in sys.argv[3:] if a.startswith("--only=")), None)
        out = args[0] if args else os.path.join(ROOT, "work", "b1", "img_preview")
        for p in preview(base, out, spec, only):
            print("wrote", p)
        return 0
    if cmd == "sha1":
        for rec in spec.get("IMAGES", []):
            p = find_file(base, rec["file"])
            print(rec["file"], short_sha1(read(p)) if p else "MISSING")
        exe = read(find_file(base, "Bistro.exe"))
        for t, n, lang, o, s in pe_resources(exe):
            if t == 3:
                print(f"icon {n} lang {lang}", short_sha1(exe[o:o + s]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
