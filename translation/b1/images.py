"""English recipes for Bistro 1 pictures with Japanese lettering (applied by tools/b1/images.py).

English only: boxes, text, fonts and colours. The pictures themselves come from the player's game folder
at build time. Parsed with ast.literal_eval (never executed): only NAME = literal assignments.

Coordinates are pixels in the frame, x0, y0, x1, y1 (x1/y1 exclusive), top-left origin.
Ops (see docs/images_b1.md):
  ("fill", box, rgb | "edge")            solid fill; "edge" = most common colour just outside the box
  ("heal", box[, sel])                   re-grow background over the box (or selected pixels), dithered
                                         sel: {"near": rgb or [rgb...], "tol": n} or {"far": rgb, "tol": n},
                                              "grow": n (widen selection), "noise": n (texture)
  ("copy", box, dx, dy[, sel])           copy existing pixels (sel "poly" in destination coordinates)
  ("text", box, "text\\nline 2", style)  draw text in box (aligned, must fit unless "overflow")
  ("replace", box, "text", style[, text_box])   fill box with edge colour, then text
  ("radial", box, sel, sample_box, sample_sel)   erase selected pixels and continue a radial dithered
                                         gradient fitted to the sample pixels (centre found automatically)
  ("recolor", box, sel, rgb)             set selected pixels to one colour (flat 16-colour icons)
  ("checker", box, sel, rgb1, rgb2)      1-pixel checkerboard of two colours (dithered sign faces)
  ("line", (x0, y0), (x1, y1), rgb[, w])  straight line (restores thin outlines lettering was painted over)
  any sel may also carry "poly": [[x, y], ...] to keep only pixels inside that polygon (slanted signs)
  ("pixels", x, y, "TEXT", font, rgb)    hand-made pixel letters from PIXEL_FONTS (icons)
Each record carries "sha1" (first 12 hex of the original file / icon resource): a different source is an
error instead of a misplaced label.
Style keys: font, px, weight|bold, italic, ss (supersampling, 1 = crisp), width, spacing, angle,
  chars ([angle, dy] per letter), color (rgb or [top, bottom]), outline [rgb, w], shadow [dx, dy, rgb],
  threshold (crisp cut for ss > 1), align l|c|r, valign t|m|b, lh (line pitch), fit/min_px, dx/dy, overflow,
  shear (vertical shear: letters stay upright, the baseline drops by shear px per px; isometric wall signs).
"""

STYLES = {
    # floor plans (R_PVxx frame 1): notes like the original's small type, crisp
    "plan": {"font": "Tahoma", "px": 11, "color": (16, 16, 16), "align": "l", "valign": "t", "lh": 12},
    # title screen LOGO.DAR: red block capitals like the original katakana (and its "THE"), crisp edges
    "logo_big": {"font": "Impact", "px": 205, "width": 58, "spacing": 6, "ss": 4, "threshold": 0.5,
                 "outline": [(206, 0, 49), 1],
                 "color": (206, 0, 49), "chars": [[3, 0], [-2, 4], [2, -2], [-3, 3], [2, 0], [-2, 2]]},
    "logo_sub": {"font": "Tahoma", "px": 24, "bold": True, "ss": 4, "threshold": 0.5,
                 "color": (255, 231, 214)},
    # event pictures (85x65)
    "land_sign": {"font": "Arial Black", "px": 20, "width": 5,
                  "color": (156, 0, 49)},
    "rank": {"font": "Small Fonts", "px": 8, "color": (49, 49, 49), "align": "l", "valign": "t"},
    "rank_us": {"base": "rank", "color": (255, 49, 49)},
    "letter": {"font": "Times New Roman", "px": 11, "width": 4, "bold": True, "ss": 4, "angle": 12, "lh": 14,
               "color": (0, 0, 0)},
    "rival_sign": {"font": "Arial", "px": 8, "bold": True, "ss": 4, "threshold": 0.5, "angle": -52,
                   "color": (191, 0, 0)},
    "plan_room": {"font": "Tahoma", "px": 11, "bold": True, "spacing": 2, "color": (0, 0, 0)},
    # magazine covers (80x100): Arial Black titles, Trebuchet MS Bold headlines, Small Fonts blurbs
    "mag_big": {"font": "Arial Black", "px": 14, "outline": [(0, 0, 0), 1],
                "fit": True, "min_px": 9},
    "mag_head": {"font": "Trebuchet MS", "px": 10, "bold": True, "fit": True, "min_px": 9},
    "mag_tiny": {"font": "Small Fonts", "px": 8, "align": "l", "valign": "t", "lh": 7},
    # town scenery (shop lots, overlays, property photos)
    "bill": {"font": "Arial Black", "px": 19, "lh": 22, "valign": "t", "outline": [(255, 255, 255), 2],
             "shadow": [2, 2, (66, 66, 66)]},
    "dir": {"font": "Arial", "px": 9, "bold": True, "angle": 90, "fit": True, "min_px": 7},
}

IMAGES = [
    # ---------------------------------------------------------------- title screen
    {"file": "Logo.dar", "sha1": "d97ff68bb446", "group": "logo", "ops": [
        # erase the katakana, then rebuild the sign's radial yellow-orange gradient fitted to its own pixels
        ("radial", (110, 145, 535, 336), {"near": (206, 0, 49), "tol": 8, "grow": 1},
         (90, 50, 550, 350), {"near": [(255, 255, 0), (255, 255, 49), (255, 206, 0), (255, 206, 49), (255, 156, 0),
                                       (255, 156, 49), (255, 99, 0), (255, 99, 49), (255, 49, 0)], "tol": 4}),
        ("text", (140, 150, 505, 332), "BISTRO", "logo_big"),
        ("heal", (44, 362, 598, 402)),
        ("text", (40, 362, 600, 402), "Western Restaurant Management Simulation", "logo_sub")]},
    # ---------------------------------------------------------------- magazine covers (80x100)
    # Titles follow the magazine names in translation/b1/scripts_names.tsv. Blurbs too small to read in the
    # original are replaced by short generic English headlines.
    {"file": "Image/AKIB_MG.DAR", "sha1": "4e2a9ba9a215", "group": "covers", "ops": [
        ("heal", (1, 1, 79, 29)),
        ("text", (3, 1, 40, 9), "MY", {"base": "mag_big", "px": 9, "align": "l", "color": (255, 206, 0)}),
        ("text", (1, 9, 79, 29), "AKIHABARA", {"base": "mag_big", "px": 16, "color": (255, 206, 0)}),
        ("heal", (1, 82, 79, 98)),
        ("text", (1, 82, 79, 98), "LUNCH IS HERE!", {"base": "mag_head", "color": (255, 0, 0),
                                                      "outline": [(0, 0, 0), 1]})]},
    {"file": "Image/AOYA_MG.DAR", "sha1": "cce5166339c3", "group": "covers", "ops": [
        ("heal", (3, 7, 78, 22)),
        ("text", (2, 7, 78, 22), "AOYAMA LIFE", {"base": "mag_head", "px": 11, "spacing": 1,
                                                 "color": (255, 206, 0)}),
        ("heal", (3, 25, 44, 40)),
        ("text", (4, 26, 44, 40), "Adult cafes", {"base": "mag_tiny", "color": (255, 255, 255)})]},
    {"file": "Image/ASAK_MG.DAR", "sha1": "79e902178445", "group": "covers", "ops": [
        ("heal", (4, 1, 24, 79)),
        ("text", (2, 2, 15, 79), "ASAKUSA", {"base": "mag_big", "px": 13, "angle": 90, "outline": None,
                                             "color": (255, 0, 128)}),
        ("text", (15, 2, 26, 79), "INFO BOOK", {"base": "mag_head", "px": 10, "angle": 90, "color": (255, 0, 128)}),
        ("heal", (41, 35, 70, 46)),
        ("text", (40, 35, 71, 46), "SOBA", {"base": "mag_head", "color": (0, 0, 0)})]},
    {"file": "Image/EBIS_MG.DAR", "sha1": "f41b39defd7d", "group": "covers", "ops": [
        ("heal", (18, 12, 62, 27)),
        ("text", (12, 12, 68, 27), "EBISU", {"font": "Georgia", "px": 16, "bold": True, "ss": 4, "threshold": 0.5,
                                             "color": (66, 33, 0)}),
        ("heal", (8, 54, 62, 68)),
        ("text", (9, 54, 72, 68), "Lunch spots\nby the station", {"base": "mag_tiny", "color": (66, 33, 0)}),
        ("heal", (25, 83, 35, 96)),
        ("heal", (50, 83, 60, 96)),
        ("text", (20, 86, 35, 95), "No.", {"base": "mag_tiny", "align": "r", "valign": "b", "color": (66, 33, 0)})]},
    {"file": "Image/GINZ_MG.DAR", "sha1": "7db4f2e9e1b1", "group": "covers", "ops": [
        ("heal", (39, 5, 76, 13)),
        ("text", (36, 5, 79, 13), "Ginza guide", {"base": "mag_tiny", "px": 7, "align": "r",
                                                        "color": (49, 49, 49)}),
        ("heal", (24, 72, 79, 97)),
        ("text", (26, 72, 79, 80), "Star picks:", {"base": "mag_tiny", "align": "r", "color": (99, 66, 0)}),
        ("text", (26, 81, 79, 97), "HIDDEN\nGEMS", {"base": "mag_head", "px": 9, "lh": 8, "align": "r",
                                                     "color": (255, 99, 0)}),
        ("heal", (13, 89, 26, 97)),
        ("text", (15, 90, 32, 97), "SEP", {"base": "mag_tiny", "px": 7, "color": (49, 49, 49)})]},
    {"file": "Image/GMAG.DAR", "sha1": "47a64ee34dbc", "group": "covers", "ops": [
        ("fill", (4, 2, 76, 33), "edge"),
        ("text", (3, 3, 77, 32), "GOURMET", {"base": "mag_big", "px": 18, "ss": 4, "threshold": None,
                                             "outline": None, "color": (255, 255, 156)}),
        ("fill", (6, 33, 74, 61), "edge"),
        ("text", (2, 34, 78, 60), "TONIGHT'S PICK:\nTHE HOT SPOT", {"base": "mag_head", "px": 10, "lh": 12,
                                                                   "color": (255, 0, 49)})]},
    {"file": "Image/IKEB_MG.DAR", "sha1": "2642d83d6d2b", "group": "covers", "ops": [
        ("heal", (3, 1, 72, 15)),
        ("text", (3, 1, 72, 15), "IKEBUKURO", {"base": "mag_big", "px": 10, "align": "l", "color": (255, 255, 0)}),
        ("heal", (17, 37, 61, 99)),
        ("text", (6, 38, 74, 60), "THE TALK\nOF THE TOWN", {"base": "mag_head", "px": 10, "lh": 11,
                                                            "color": (255, 0, 0), "outline": [(0, 0, 0), 1]}),
        ("text", (6, 61, 74, 98), "THIS\nSHOP!", {"base": "mag_big", "px": 17, "lh": 18,
                                                  "color": (255, 206, 0)})]},
    {"file": "Image/KAND_MG.DAR", "sha1": "2caec1f78f8a", "group": "covers", "ops": [
        ("heal", (5, 5, 36, 19)),
        ("heal", (16, 6, 62, 42), {"near": [(231, 214, 165), (255, 239, 189), (206, 189, 140)], "tol": 40,
                                   "grow": 1}),
        ("heal", (40, 37, 77, 50), {"near": [(231, 214, 165), (255, 239, 189), (206, 189, 140)], "tol": 40,
                                    "grow": 1}),
        ("text", (5, 4, 40, 15), "KANDA", {"base": "mag_head", "align": "l", "color": (239, 222, 173)}),
        ("text", (8, 15, 74, 38), "TOWN", {"font": "Georgia", "px": 19, "bold": True, "italic": True, "ss": 4,
                                           "threshold": 0.5, "color": (239, 222, 173),
                                           "shadow": [1, 1, (0, 0, 0)]}),
        ("text", (36, 38, 78, 50), "GUIDE", {"base": "mag_head", "px": 11, "align": "r", "spacing": 1,
                                             "color": (239, 222, 173)}),
        ("heal", (2, 59, 21, 70)),
        ("heal", (2, 70, 58, 80)),
        ("heal", (10, 81, 76, 98)),
        ("text", (3, 60, 40, 68), "SPECIAL", {"base": "mag_tiny", "color": (255, 255, 255)}),
        ("text", (3, 70, 70, 79), "Stars recommend:", {"base": "mag_tiny", "color": (255, 255, 255)}),
        ("text", (3, 81, 78, 98), "TASTY SHOPS", {"base": "mag_big", "px": 12, "outline": None,
                                                  "color": (255, 255, 255)})]},
    {"file": "Image/KIBA_MG.DAR", "sha1": "ddc7f55a3a4a", "group": "covers", "ops": [
        ("heal", (4, 4, 78, 24)),
        ("text", (3, 4, 78, 24), "KIBA FLASH", {"base": "mag_head", "px": 14, "color": (140, 66, 16),
                                                "shadow": [1, 1, (189, 165, 140)]})]},
    {"file": "Image/KITI_MG.DAR", "sha1": "b3994a7d7001", "group": "covers", "ops": [
        ("heal", (18, 13, 79, 33)),
        ("text", (18, 13, 79, 33), "KICHIJOJI", {"base": "mag_big", "px": 13, "color": (255, 255, 0)}),
        ("heal", (10, 73, 79, 99)),
        ("text", (28, 73, 79, 84), "FOR TWO:", {"base": "mag_head", "px": 9, "align": "r", "color": (255, 0, 0),
                                                "outline": [(255, 255, 255), 1]}),
        ("text", (8, 84, 79, 99), "QUIET SHOPS", {"base": "mag_big", "px": 11, "align": "r", "color": (255, 0, 0),
                                                   "outline": [(255, 255, 255), 1]})]},
    {"file": "Image/LOCMAG.DAR", "sha1": "af49c2499c74", "group": "covers", "ops": [
        ("heal", (0, 20, 28, 100), {"near": [(255, 0, 0), (255, 255, 0), (206, 0, 0), (255, 99, 99), (255, 206, 0)],
                                    "tol": 50, "grow": 1}),
        ("heal", (60, 0, 80, 8)),
        ("heal", (50, 88, 80, 100)),
        ("text", (1, 20, 28, 99), "YOSHOKU\nRANKING", {"base": "mag_big", "px": 12, "lh": 13, "angle": 90,
                                                      "color": (255, 0, 0), "outline": None,
                                                      "shadow": [1, 1, (255, 255, 0)]})]},
    {"file": "Image/ODAB_MG.DAR", "sha1": "677258bb7e5c", "group": "covers", "ops": [
        ("heal", (16, 5, 64, 44)),
        ("text", (8, 5, 72, 44), "ODAIBA\nCLUB", {"base": "mag_big", "px": 16, "lh": 18, "color": (255, 255, 0)})]},
    {"file": "Image/OHTE_MG.DAR", "sha1": "16877f4d4982", "group": "covers", "ops": [
        ("heal", (46, 5, 76, 68)),
        ("text", (45, 4, 78, 68), "OTEMACHI", {"base": "mag_big", "px": 16, "angle": -90, "color": (99, 255, 99)}),
        ("heal", (0, 7, 21, 74)),
        ("text", (0, 7, 22, 74), "WHICH ONE?\nLUNCH POLL", {"base": "mag_head", "px": 9, "lh": 10, "angle": -90,
                                                             "color": (255, 0, 0), "outline": [(0, 0, 0), 1]})]},
    {"file": "Image/SHIB_MG.DAR", "sha1": "500b8b90f0a5", "group": "covers", "ops": [
        ("heal", (1, 68, 74, 79)),
        ("text", (1, 68, 76, 79), "Meet the stars!", {"base": "mag_head", "px": 9, "align": "l",
                                                      "color": (99, 255, 255), "outline": [(0, 0, 0), 1]}),
        ("heal", (3, 80, 77, 98)),
        ("text", (1, 80, 79, 98), "SHOP HOPPING", {"base": "mag_big", "px": 11, "color": (255, 0, 0),
                                                   "outline": [(255, 255, 255), 1]})]},
    {"file": "Image/SINB_MG.DAR", "sha1": "6d6dbae47554", "group": "covers", "ops": [
        ("heal", (4, 10, 77, 30)),
        ("text", (2, 10, 78, 21), "SHINBASHI", {"base": "mag_big", "px": 12, "outline": None,
                                                "color": (255, 255, 0)}),
        ("text", (2, 21, 78, 30), "REPORT", {"base": "mag_head", "px": 9, "spacing": 3, "color": (255, 255, 0)})]},
    {"file": "Image/SINJ_MG.DAR", "sha1": "9ebf32d9490c", "group": "covers", "ops": [
        ("heal", (15, 3, 56, 15)),
        ("text", (3, 1, 56, 15), "SHINTOSHIN", {"font": "Arial Black", "px": 10, "width": 4,
                                                "color": (206, 206, 49),
                                                "outline": [(0, 0, 0), 1]}),
        ("heal", (1, 80, 40, 89)),
        ("text", (2, 80, 50, 89), "Look here!!", {"base": "mag_tiny", "color": (255, 255, 0)}),
        ("heal", (1, 89, 79, 100)),
        ("text", (0, 89, 80, 100), "OUR TOP PICK!", {"base": "mag_head", "px": 9, "color": (255, 255, 255),
                                                          "outline": [(0, 0, 0), 1]})]},
    {"file": "Image/TAKA_MG.DAR", "sha1": "7f8dfdbac104", "group": "covers", "ops": [
        ("heal", (12, 42, 79, 61)),
        ("heal", (58, 60, 79, 98)),
        ("heal", (3, 77, 70, 98)),
        ("text", (8, 42, 79, 61), "Shops worth\na second visit", {"base": "mag_head", "px": 9, "lh": 9,
                                                                  "align": "r", "color": (255, 255, 255)}),
        ("text", (3, 77, 72, 98), "REDISCOVER\nBACK STREETS", {"base": "mag_head", "px": 9, "lh": 10,
                                                               "align": "l", "color": (255, 255, 255)})]},
    {"file": "Image/TESTMAG.DAR", "sha1": "a243d2d2c938", "group": "covers", "ops": [
        ("heal", (3, 85, 74, 98)),
        ("text", (1, 85, 79, 98), "EAT THE TOWN!", {"base": "mag_head", "px": 10, "color": (206, 0, 49)})]},
    # ---------------------------------------------------------------- event pictures (85x65)
    {"file": "Image/LAND.DAR", "sha1": "f7877d231e1f", "group": "events", "ops": [
        ("heal", (12, 15, 60, 38), {"near": [(156, 0, 49), (206, 0, 49), (156, 49, 49), (191, 0, 0), (239, 0, 0),
                                             (206, 49, 49), (206, 49, 0)], "tol": 24, "grow": 1}),
        ("text", (13, 16, 61, 35), "BISTRO", "land_sign")]},
    # magazine ranking: the player's restaurant in red (names are joke names, romanised/loosely Englished)
    {"file": "Image/RANK.DAR", "sha1": "c35beefe6c1b", "group": "events", "ops": [
        ("heal", (20, 8, 70, 65), {"far": (165, 156, 156), "tol": 45}),
        ("text", (22, 8, 76, 15), "Hello Diner", "rank"),
        ("text", (22, 15, 76, 22), "Pleasure", "rank"),
        ("text", (22, 22, 76, 29), "Iyaan Bakaan", "rank"),
        ("text", (22, 29, 76, 36), "THE BISTRO", "rank_us"),
        ("text", (22, 36, 76, 43), "Kuronpa", "rank"),
        ("text", (22, 43, 76, 50), "Atai-sama", "rank"),
        ("text", (22, 50, 76, 57), "Usohanto", "rank"),
        ("text", (22, 57, 76, 64), "Gourmet Yama", "rank")]},
    # resignation letter: brush kanji on a tilted card
    {"file": "Image/JIHYO.DAR", "sha1": "3871d6a35320", "group": "events", "ops": [
        ("heal", (30, 18, 70, 60), {"far": (255, 231, 214), "tol": 40, "grow": 1}),
        ("text", (20, 16, 72, 62), "Letter of\nResignation", "letter")]},
    # rival restaurant: tiny tilted roof sign (katakana unreadable even in the original; generic English)
    {"file": "Image/RIVAL.DAR", "sha1": "d28472e40e79", "group": "events", "ops": [
        ("heal", (55, 13, 75, 34), {"near": [(191, 0, 0), (206, 49, 0), (255, 206, 0), (255, 255, 0), (206, 99, 0),
                                             (255, 206, 49)], "tol": 10}),
        ("text", (56, 15, 75, 34), "DINER", "rival_sign")]},
    # ---------------------------------------------------------------- floor plans (property viewer)
    {"file": "Image/R_PV01.DAR", "sha1": "0e6e3e6cc4db", "frame": 1, "group": "plans", "ops": [
        ("replace", (2, 2, 88, 46), "Ginza 4-chome, shop use\n21 tsubo (69 m2)\nWater, power\nCity gas", "plan",
         (3, 3, 178, 48)),
        ("replace", (110, 136, 146, 149), "SHOP", "plan_room", (100, 136, 156, 149))]},
    {"file": "Image/R_PV02.DAR", "sha1": "cd5653804c05", "frame": 1, "group": "plans", "ops": [
        ("replace", (3, 3, 124, 41), "Shibuya, shop lot\nCity gas, power, water\n32 tsubo (106 m2)", "plan",
         (4, 4, 176, 44)),
        ("replace", (91, 133, 127, 146), "SHOP", "plan_room", (81, 133, 137, 146))]},
    {"file": "Image/R_PV03.DAR", "sha1": "7b8e8ec971a3", "frame": 1, "group": "plans", "ops": [
        ("replace", (3, 58, 133, 107), "Otemachi, shop use\nApprox. 34 tsubo (112 m2)\nCity gas, water, power\n"
         "Commercial", "plan", (4, 59, 138, 107)),
        ("replace", (88, 165, 125, 178), "SHOP", "plan_room", (78, 165, 135, 178))]},
    {"file": "Image/R_PV04.DAR", "sha1": "f047b1bd59fa", "frame": 1, "group": "plans", "ops": [
        ("replace", (5, 5, 75, 39), "Kanda, shop use\nGas, power, water\n28 tsubo (93 m2)", "plan", (6, 6, 180, 40)),
        ("replace", (93, 170, 130, 183), "SHOP", "plan_room", (83, 170, 140, 183))]},
    {"file": "Image/R_PV05.DAR", "sha1": "c630fdb3338a", "frame": 1, "group": "plans", "ops": [
        ("replace", (13, 8, 100, 52), "Akihabara\nDiner/shop property\n23 tsubo (76 m2)\nGas, power, water", "plan",
         (14, 9, 175, 57)),
        ("replace", (93, 175, 130, 188), "SHOP", "plan_room", (83, 175, 140, 188))]},
    {"file": "Image/R_PV06.DAR", "sha1": "b3a911e4000a", "frame": 1, "group": "plans", "ops": [
        ("replace", (8, 99, 70, 132), "Roppongi, shop use\n30 tsubo (99 m2)\nGas, power, water", "plan",
         (9, 80, 120, 115)),
        ("replace", (98, 177, 135, 190), "SHOP", "plan_room", (88, 177, 145, 190))]},
    {"file": "Image/R_PV07.DAR", "sha1": "a54c25de3f2c", "frame": 1, "group": "plans", "ops": [
        ("replace", (126, 7, 208, 40), "Ikebukuro, shop use\nGas, power, water\n29 tsubo (96 m2)", "plan",
         (110, 8, 229, 42)),
        ("replace", (98, 151, 135, 164), "SHOP", "plan_room", (88, 151, 145, 164))]},
    {"file": "Image/R_PV08.DAR", "sha1": "7a8b9df22713", "frame": 1, "group": "plans", "ops": [
        ("replace", (125, 15, 227, 48), "Shinbashi, retail shop\n27 tsubo (89 m2)\nCity gas, power, water", "plan",
         (100, 16, 229, 50)),
        ("replace", (106, 152, 143, 165), "SHOP", "plan_room", (96, 152, 153, 165))]},
    {"file": "Image/R_PV09.DAR", "sha1": "96e6ce38b0af", "frame": 1, "group": "plans", "ops": [
        ("replace", (5, 7, 107, 52), "Shinjuku Nishiguchi\nShop in Odakyu HALC\n37 tsubo (122 m2)\nGas, power, water",
         "plan", (6, 8, 112, 57)),
        ("replace", (98, 161, 135, 174), "SHOP", "plan_room", (88, 161, 145, 174))]},
    {"file": "Image/R_PV10.DAR", "sha1": "aad7eda22e89", "frame": 1, "group": "plans", "ops": [
        ("replace", (3, 4, 65, 48), "Odaiba, restaurant property\nGas, water, power\n36 tsubo (119 m2)",
         {"base": "plan", "lh": 11}, (4, 2, 150, 36)),
        ("replace", (117, 134, 154, 147), "SHOP", "plan_room", (107, 134, 164, 147))]},
    {"file": "Image/R_PV11.DAR", "sha1": "a08566e722b7", "frame": 1, "group": "plans", "ops": [
        ("replace", (10, 41, 82, 74), "Aoyama shop property\n28 tsubo (93 m2)\nGas, water, power", "plan",
         (5, 42, 119, 76)),
        ("replace", (130, 156, 167, 169), "SHOP", "plan_room", (120, 156, 177, 169))]},
    {"file": "Image/R_PV12.DAR", "sha1": "556321359f20", "frame": 1, "group": "plans", "ops": [
        ("replace", (11, 14, 73, 47), "Asakusa, shop use\n27 tsubo (89 m2)\nGas, water, power", "plan",
         (12, 15, 160, 49)),
        ("replace", (111, 145, 148, 158), "SHOP", "plan_room", (101, 145, 158, 158))]},
    {"file": "Image/R_PV13.DAR", "sha1": "466d83d93102", "frame": 1, "group": "plans", "ops": [
        ("replace", (84, 32, 146, 65), "Takadanobaba, shop use\n27 tsubo (89 m2)\nGas, water, power", "plan",
         (68, 4, 229, 41)),
        ("replace", (96, 167, 133, 180), "SHOP", "plan_room", (86, 167, 143, 180))]},
    {"file": "Image/R_PV14.DAR", "sha1": "73ef9b3eb7bc", "frame": 1, "group": "plans", "ops": [
        ("replace", (4, 75, 125, 108), "Ebisu\nShop in Garden Place\n45 tsubo (149 m2)", "plan", (5, 76, 170, 110)),
        ("replace", (126, 146, 163, 159), "SHOP", "plan_room", (116, 146, 173, 159))]},
    {"file": "Image/R_PV15.DAR", "sha1": "b4ea53e42c66", "frame": 1, "group": "plans", "ops": [
        ("replace", (2, 6, 64, 39), "Kichijoji, shop use\nGas, power, water\n30 tsubo (99 m2)", "plan",
         (95, 4, 186, 40)),
        ("replace", (98, 161, 135, 174), "SHOP", "plan_room", (88, 161, 145, 174))]},
    {"file": "Image/R_PV16.DAR", "sha1": "23494a7d6f3e", "frame": 1, "group": "plans", "ops": [
        ("replace", (3, 4, 90, 37), "Kiba, shop lot\nGas, power, water & sewer\n10 tsubo (33 m2)", "plan",
         (4, 5, 200, 40))]},
    # ---------------------------------------------------------------- town scenery
    # Shop lots (R_BKxx), their foreground overlays (R_TRxx) and the property photos (R_PVxx frame 0).
    # Legible signs are re-lettered in English; illegible specks of signage texture are left (see
    # docs/images_b1.md). Slanted signs use "shear" (isometric walls) and "poly" selections.
    {"file": "Image/R_TR05.DAR", "sha1": "a7937d66dcdd", "group": "scenery", "ops": [
        # electrical-shop billboard: repaint the red/cream dithered face, then five upright columns
        ("checker", (439, 205, 632, 480), {"poly": [[441, 211], [629, 352], [629, 480], [592, 480], [441, 363]]},
         (191, 0, 0), (255, 251, 240)),
        ("text", (443, 226, 475, 362), "A\nI\nR\nC\nO\nN", {"base": "bill", "color": (0, 99, 255)}),
        ("text", (478, 242, 510, 378), "F\nR\nI\nD\nG\nE", {"base": "bill", "color": (0, 0, 255)}),
        ("text", (512, 266, 544, 378), "V\nI\nD\nE\nO", {"base": "bill", "color": (0, 173, 0)}),
        ("text", (546, 275, 578, 387), "A\nU\nD\nI\nO", {"base": "bill", "color": (255, 206, 0)}),
        ("text", (580, 290, 614, 470), "C\nO\nM\nP\nU\nT\nE\nR", {"base": "bill", "color": (239, 0, 0)}),
        # orange shop sign below: "home electronics" + a large katakana -> "TV" / "SALE"
        ("heal", (385, 428, 421, 480), {"near": [(255, 255, 255), (255, 251, 240), (239, 239, 239)], "tol": 40,
                                        "grow": 1}),
        ("recolor", (388, 413, 405, 442), {"poly": [[389, 425], [404, 415], [404, 431], [389, 440]]},
         (255, 206, 0)),
        ("recolor", (406, 400, 422, 427), {"poly": [[407, 410], [421, 401], [421, 417], [407, 425]]},
         (255, 206, 0)),
        ("text", (389, 417, 404, 438), "T", {"font": "Arial Black", "px": 12, "color": (206, 99, 0)}),
        ("text", (407, 403, 421, 424), "V", {"font": "Arial Black", "px": 12, "color": (206, 99, 0)}),
        ("text", (386, 438, 421, 474), "SALE", {"font": "Arial Black", "px": 10, "shear": -0.45,
                                                "color": (255, 255, 255)})]},
    {"file": "Image/R_TR08.DAR", "sha1": "d9daa29f8bda", "group": "scenery", "ops": [
        # green bar sign "Uchide no Kozuchi" (lucky mallet) + a small yellow line; the mallet picture stays
        ("checker", (474, 270, 631, 440), {"poly": [[476, 277], [627, 388], [627, 432], [476, 318]]},
         (0, 82, 0), (49, 99, 49)),
        ("text", (478, 277, 627, 432), "LUCKY MALLET", {"font": "Arial Black", "px": 15, "shear": 0.745,
                                                        "color": (255, 49, 49), "outline": [(255, 251, 240), 1],
                                                        "dy": -5}),
        ("text", (478, 277, 627, 432), "snack & karaoke", {"font": "Arial", "bold": True, "px": 9,
                                                            "shear": 0.745, "color": (255, 206, 0), "dy": 12})]},
    {"file": "Image/R_TR12.DAR", "sha1": "6eaf72086c1a", "group": "scenery", "ops": [
        # floor directory (8F English school, 7F offices, 6F a company, 5F karaoke); 4F/3F are English already
        ("checker", (470, 77, 490, 138), {"poly": [[471, 91], [488, 79], [488, 124], [471, 136]]},
         (255, 206, 49), (206, 206, 49)),
        ("text", (471, 80, 489, 135), "ENGLISH", {"base": "dir", "color": (255, 49, 0)}),
        ("checker", (470, 137, 490, 198), {"poly": [[471, 151], [488, 139], [488, 184], [471, 196]]},
         (206, 156, 49), (255, 156, 49)),
        ("text", (471, 140, 489, 195), "OFFICES", {"base": "dir", "color": (99, 49, 33)}),
        ("checker", (470, 197, 490, 258), {"poly": [[471, 211], [488, 199], [488, 244], [471, 256]]},
         (206, 99, 49), (231, 123, 82)),
        ("text", (471, 200, 489, 255), "MEIKO", {"base": "dir", "color": (99, 49, 33)}),
        ("checker", (470, 257, 490, 318), {"poly": [[471, 271], [488, 259], [488, 304], [471, 316]]},
         (206, 49, 49), (255, 49, 49)),
        ("text", (471, 260, 489, 315), "KARAOKE", {"base": "dir", "color": (255, 206, 0)}),
        # big red band across the glass front: yellow katakana "karaoke" (the window mullions stay)
        ("heal", (490, 182, 640, 340), {"near": [(255, 255, 156), (255, 255, 99), (255, 255, 0), (255, 206, 49),
                                                 (206, 206, 99), (206, 156, 99), (206, 156, 49),
                                                 (231, 123, 82), (255, 156, 49), (255, 206, 0)], "tol": 30,
                                        "grow": 1}),
        ("text", (494, 186, 640, 336), "KARAOKE", {"font": "Arial", "bold": True, "px": 20, "spacing": 1,
                                                   "shear": 0.75, "color": (255, 255, 156)})]},
    {"file": "Image/R_TR13.DAR", "sha1": "a8a8d3ca2670", "group": "scenery", "ops": [
        # blue vertical sign at the left edge ("student loans")
        ("checker", (0, 290, 25, 480), {"poly": [[0, 311], [23, 294], [23, 480], [0, 480]]},
         (0, 99, 206), (49, 156, 255)),
        ("text", (0, 300, 24, 480), "L\nO\nA\nN\nS", {"font": "Arial Black", "px": 19, "lh": 32,
                                                     "color": (255, 206, 0), "outline": [(0, 0, 0), 1]}),
        # red roof sign cut by the right edge
        ("checker", (620, 40, 640, 206), {"poly": [[621, 45], [640, 58], [640, 203], [621, 189]]},
         (206, 49, 49), (156, 49, 49)),
        ("text", (621, 62, 640, 192), "H\nO\nT\nE\nL", {"font": "Arial Black", "px": 13, "lh": 24,
                                                       "color": (255, 251, 240)}),
        # small yellow sign low on the building
        ("checker", (446, 400, 463, 480), {"poly": [[447, 413], [462, 402], [462, 480], [447, 480]]},
         (206, 206, 49), (191, 191, 0)),
        ("text", (447, 410, 463, 480), "C\nA\nF\nE", {"font": "Arial Black", "px": 11, "lh": 16,
                                                     "color": (206, 0, 0)})]},
    {"file": "Image/R_TR06.DAR", "sha1": "1b81bd2b6a4b", "group": "scenery", "ops": [
        # drinks poster on the bridge, cut by the left edge: red brush lettering
        ("heal", (0, 418, 52, 480), {"near": [(191, 0, 0), (206, 49, 49), (156, 0, 0), (239, 0, 0),
                                              (231, 123, 82), (206, 99, 99), (255, 99, 99)], "tol": 45,
                                     "grow": 1, "noise": 12}),
        ("text", (0, 418, 44, 466), "Cheers!", {"font": "Arial", "px": 11, "bold": True, "italic": True,
                                                "shear": -0.5, "color": (191, 0, 0)})]},
    {"file": "Image/R_BK04.DAR", "sha1": "95015babc14e", "group": "scenery", "ops": [
        # vertical shop sign on the brick building ("Nagata Bookshop")
        ("checker", (1, 46, 17, 139), {"poly": [[1, 59], [16, 49], [16, 127], [1, 138]]},
         (239, 239, 239), (255, 251, 240)),
        ("text", (1, 58, 16, 137), "B\nO\nO\nK\nS", {"font": "Arial Black", "px": 12, "lh": 16,
                                                    "color": (66, 66, 66)})]},
    {"file": "Image/R_BK05.DAR", "sha1": "390e93a354c7", "group": "scenery", "ops": [
        # vertical red-on-white sign at the left edge ("Nakagami Electric")
        ("checker", (0, 12, 14, 137), {"poly": [[1, 22], [13, 14], [13, 127], [1, 135]]},
         (255, 251, 240), (239, 239, 239)),
        ("text", (1, 22, 14, 133), "E\nL\nE\nC\nT\nR\nI\nC", {"font": "Arial Black", "px": 11, "lh": 13,
                                                              "color": (239, 0, 0)}),
        # yellow wall sign: used PCs, outlet, big stock clearance, we buy, Kobayashi & Co.
        ("recolor", (569, 4, 632, 113), {"poly": [[570, 7], [632, 55], [632, 112], [570, 66]]}, (255, 206, 0)),
        ("text", (573, 9, 629, 110), "USED PCs\nOUTLET\nWE BUY!", {"font": "Arial", "px": 10, "bold": True,
                                                                  "lh": 13, "shear": 0.74, "align": "l",
                                                                  "color": (239, 0, 0), "dy": -7}),
        ("text", (573, 9, 629, 110), "KOBAYASHI", {"font": "Arial", "px": 9, "bold": True, "shear": 0.74,
                                                   "align": "l", "color": (0, 0, 0), "dy": 19})]},
    {"file": "Image/R_BK06.DAR", "sha1": "a711084dea4f", "group": "scenery", "ops": [
        # cream building on the right: "karaoke" (red, yellow rim, painted across a white band and its edge
        # line, cut by the top edge) and "sushi" on the green band
        ("recolor", (556, 0, 640, 62), {"near": [(255, 156, 0), (191, 0, 0), (255, 206, 0), (206, 49, 0), (206, 156, 49), (255, 49, 0), (239, 0, 0), (255, 99, 0), (206, 99, 0), (156, 0, 0), (255, 206, 49), (206, 156, 0), (255, 156, 49), (189, 189, 148), (198, 156, 132), (206, 206, 49), (206, 206, 156)], "tol": 20, "poly": [[561, 0], [640, 0], [640, 56]]},
         (255, 251, 240)),
        ("recolor", (556, 0, 640, 62), {"near": [(255, 156, 0), (191, 0, 0), (255, 206, 0), (206, 49, 0), (206, 156, 49), (255, 49, 0), (239, 0, 0), (255, 99, 0), (206, 99, 0), (156, 0, 0), (255, 206, 49), (206, 156, 0), (255, 156, 49), (189, 189, 148), (198, 156, 132), (206, 206, 49), (206, 206, 156)], "tol": 20,
                                        "poly": [[556, 0], [561, 0], [640, 56], [640, 62], [556, 62]]},
         (255, 222, 189)),
        ("line", (562, -1), (640, 55), (192, 192, 192)),
        ("line", (562, 0), (640, 56), (66, 57, 49)),
        ("line", (562, 1), (640, 57), (123, 99, 82)),
        ("text", (560, 0, 640, 62), "KARAOKE", {"font": "Arial Black", "px": 12, "shear": 0.72, "dy": -14,
                                                "overflow": True, "color": (191, 0, 0),
                                                "outline": [(255, 206, 0), 1]}),
        ("recolor", (546, 48, 640, 152), {"poly": [[547, 50], [640, 122], [640, 150], [547, 78]]}, (49, 206, 99)),
        ("recolor", (546, 36, 640, 165), {"near": (0, 0, 0), "tol": 50,
                                          "poly": [[546, 38], [640, 110], [640, 122], [546, 50]]}, (255, 251, 240)),
        ("recolor", (546, 36, 640, 165), {"near": (0, 0, 0), "tol": 50,
                                          "poly": [[546, 78], [640, 150], [640, 162], [546, 90]]}, (255, 251, 240)),
        ("text", (548, 52, 640, 148), "SUSHI", {"font": "Arial Black", "px": 17, "shear": 0.773,
                                                "color": (0, 0, 0)})]},
    {"file": "Image/R_BK08.DAR", "sha1": "ed9484f27a62", "group": "scenery", "ops": [
        # yellow vertical sign at the left edge (cheap tickets, buying, stamps)
        ("checker", (0, 5, 17, 166), {"poly": [[0, 18], [16, 7], [16, 153], [0, 165]]},
         (206, 206, 49), (255, 255, 49)),
        ("text", (0, 16, 16, 156), "T\nI\nC\nK\nE\nT\nS", {"font": "Arial Black", "px": 11, "lh": 19,
                                                          "color": (49, 49, 0)}),
        # tilted label on the canned-drink poster ("oolong tea!!")
        ("recolor", (56, 12, 100, 75), {"poly": [[57, 54], [95, 13], [98, 33], [61, 73]]}, (255, 206, 0)),
        ("text", (58, 14, 98, 72), "OOLONG!", {"font": "Arial", "px": 10, "bold": True, "italic": True,
                                               "angle": 46, "color": (239, 0, 0)})]},
    {"file": "Image/R_BK12.DAR", "sha1": "953a67f58a75", "group": "scenery", "ops": [
        # three white tiles on the corner, one katakana each ("hotel")
        ("heal", (40, 0, 58, 112), {"near": [(0, 0, 0), (49, 49, 49), (66, 66, 66), (99, 99, 99), (128, 128, 128), (115, 115, 115)], "tol": 30, "grow": 1,
                                    "poly": [[40, 0], [58, 0], [58, 17], [40, 31]]}),
        ("heal", (40, 0, 58, 112), {"near": [(0, 0, 0), (49, 49, 49), (66, 66, 66), (99, 99, 99), (128, 128, 128), (115, 115, 115)], "tol": 30, "grow": 1,
                                    "poly": [[40, 42], [58, 28], [58, 57], [40, 71]]}),
        ("heal", (40, 0, 58, 112), {"near": [(0, 0, 0), (49, 49, 49), (66, 66, 66), (99, 99, 99), (128, 128, 128), (115, 115, 115)], "tol": 30, "grow": 1,
                                    "poly": [[40, 82], [58, 68], [58, 97], [40, 111]]}),
        ("text", (40, 0, 58, 20), "I", {"font": "Arial Black", "px": 14, "color": (0, 0, 0)}),
        ("text", (40, 38, 58, 60), "N", {"font": "Arial Black", "px": 14, "color": (0, 0, 0)}),
        ("text", (40, 78, 58, 100), "N", {"font": "Arial Black", "px": 14, "color": (0, 0, 0)})]},
    {"file": "Image/R_BK13.DAR", "sha1": "cda08688ce0b", "group": "scenery", "ops": [
        # big red hiragana "medicine" painted on the grey wall: patch the wall from 80 px lower (the tile
        # pattern repeats every 40 px), then paint "DRUGS" the same way, rising along the wall
        ("copy", (36, 80, 156, 140), 0, -80),
        ("copy", (36, 140, 110, 154), 0, -80),
        ("text", (38, 0, 156, 74), "DRUGS", {"font": "Arial Black", "px": 24, "shear": -0.75, "dy": -6,
                                             "overflow": True, "color": (239, 0, 0),
                                             "outline": [(140, 0, 0), 1], "shadow": [-3, 3, (66, 66, 66)]}),
        # orange vertical sign cut by the left edge ("... snack")
        ("checker", (0, 26, 12, 154), {"poly": [[0, 38], [12, 29], [12, 142], [0, 151]]},
         (255, 156, 0), (255, 99, 0)),
        ("text", (0, 36, 12, 144), "S\nN\nA\nC\nK", {"font": "Arial Black", "px": 11, "lh": 20,
                                                    "color": (191, 0, 0)}),
        # shop windows on the right (same isometric lattice as the clean window below them: one mullion
        # every 20 px across, 15 px down; one floor = 80 px, 90 px at the top right): glass patched from that window, new lettering,
        # mullions redrawn in front of it
        ("copy", (526, 104, 640, 234), -160, -120, {"poly": [[366, -16], [501, 88], [501, 129], [366, 25]]}),
        ("copy", (540, 114, 561, 175), -60, -45, {"poly": [[366, -16], [501, 88], [501, 129], [366, 25]]}),
        ("text", (368, 0, 500, 126), "RENTAL VIDEO", {"font": "Arial Black", "px": 15, "shear": 0.75, "dy": -3,
                                                     "fit": True, "min_px": 12, "color": (255, 206, 0),
                                                     "outline": [(34, 9, 0), 1]}),
        ("line", (367, 1), (367, 23), (255, 255, 255)),
        ("line", (386, 7), (386, 38), (255, 255, 255)),
        ("line", (406, 22), (406, 53), (255, 255, 255)),
        ("line", (426, 37), (426, 68), (255, 255, 255)),
        ("line", (446, 52), (446, 83), (255, 255, 255)),
        ("line", (466, 67), (466, 98), (255, 255, 255)),
        ("line", (486, 82), (486, 113), (255, 255, 255)),
        ("copy", (521, 102, 640, 234), 0, -80, {"poly": [[521, 22], [640, 112], [640, 153], [521, 63]]}),
        ("text", (528, 20, 640, 155), "DYNAMITE PREP", {"font": "Arial Black", "px": 17, "shear": 0.75,
                                                       "align": "l", "dy": 4, "overflow": True,
                                                       "color": (255, 156, 0), "outline": [(115, 0, 0), 1]}),
        ("line", (526, 32), (526, 63), (255, 255, 255)),
        ("line", (546, 47), (546, 78), (255, 255, 255)),
        ("line", (566, 62), (566, 93), (255, 255, 255)),
        ("line", (586, 77), (586, 108), (255, 255, 255)),
        ("line", (606, 92), (606, 123), (255, 255, 255)),
        ("line", (626, 107), (626, 138), (255, 255, 255)),
        # the two windows one floor up (cut by the top edge) carry green lettering: plain glass instead
        ("copy", (526, 190, 640, 252), -160, -200, {"poly": [[366, -96], [501, 8], [501, 49], [366, -55]]}),
        ("copy", (540, 114, 561, 175), -60, -125, {"poly": [[366, -96], [501, 8], [501, 49], [366, -55]]}),
        ("line", (486, 0), (486, 33), (255, 255, 255)),
        ("copy", (521, 102, 640, 234), 0, -170, {"poly": [[521, -68], [640, 22], [640, 63], [521, -27]]}),
        ("line", (586, 0), (586, 18), (255, 255, 255)),
        ("line", (606, 2), (606, 33), (255, 255, 255)),
        ("line", (626, 17), (626, 48), (255, 255, 255))]},
    {"file": "Image/R_BK15.DAR", "sha1": "93f0b1b6f3fe", "group": "scenery", "ops": [
        # dark wooden signboard with brushed lettering at the left edge
        ("checker", (0, 62, 38, 138), {"poly": [[0, 87], [36, 65], [36, 107], [0, 136]]},
         (66, 57, 49), (99, 49, 33)),
        ("text", (0, 62, 36, 130), "BEEF", {"font": "Georgia", "px": 12, "bold": True, "shear": -0.6,
                                            "color": (198, 156, 132)})]},
    {"file": "Image/R_BK01.DAR", "sha1": "6713ec6a7f8b", "group": "scenery", "ops": [
        # stone nameplate beside the gate at the left edge (five worn characters)
        ("heal", (4, 100, 12, 170), {"near": [(66, 66, 66), (99, 99, 99), (128, 128, 128), (49, 49, 49),
                                              (0, 0, 0)], "tol": 20, "grow": 1}),
        ("text", (4, 101, 12, 168), "O\nF\nF\nI\nC\nE", {"font": "Arial", "px": 9, "bold": True, "lh": 11,
                                                        "color": (66, 66, 66)})]},
    {"file": "Image/R_PV13.DAR", "sha1": "466d83d93102", "frame": 0, "group": "scenery", "ops": [
        # property photo: small red-on-white shop sign above the counter (two characters)
        ("heal", (26, 32, 46, 44), {"near": [(206, 49, 49), (189, 82, 90), (214, 140, 115), (206, 115, 99),
                                             (247, 156, 123), (255, 206, 206), (239, 0, 0), (191, 0, 0)],
                                    "tol": 20}),
        ("text", (26, 32, 46, 44), "SAKE", {"font": "Arial", "px": 9, "bold": True, "fit": True, "min_px": 8, "color": (206, 49, 49)})]},
    # (end of town scenery)
]

# Hand-made pixel letters for the 16-colour EXE icons (too small for any TrueType font).
PIXEL_FONTS = {
    "icon9": {
        "B": ["###.", "##.#", "##.#", "##.#", "###.", "##.#", "##.#", "##.#", "###."],
        "I": ["##", "##", "##", "##", "##", "##", "##", "##", "##"],
        "S": [".###", "##..", "##..", "##..", ".##.", "..##", "..##", "..##", "###."],
        "T": ["####", ".##.", ".##.", ".##.", ".##.", ".##.", ".##.", ".##.", ".##."],
        "R": ["###.", "##.#", "##.#", "##.#", "###.", "##.#", "##.#", "##.#", "##.#"],
        "O": [".##.", "##.#", "##.#", "##.#", "##.#", "##.#", "##.#", "##.#", ".##."],
    },
    "icon5": {
        "B": ["##.", "#.#", "##.", "#.#", "##."],
        "I": ["#", "#", "#", "#", "#"],
        "S": [".##", "#..", ".#.", "..#", "##."],
    },
    "icon4": {
        "T": ["###", ".#.", ".#.", ".#."],
        "R": ["##.", "#.#", "##.", "#.#"],
        "O": ["###", "#.#", "#.#", "###"],
    },
}

# Bistro.exe RT_ICON images (group 128 = the program icon): the katakana on the sign becomes BISTRO.
ICONS = [
    {"id": 1, "sha1": "2ac7ac26f966", "sha1_en": "1f4eed5cdf40", "ops": [  # 32x32, 16 colours
        ("recolor", (2, 11, 30, 22), {"near": (255, 0, 0), "tol": 10}, (255, 255, 0)),
        ("pixels", 2, 12, "BISTRO", "icon9", (255, 0, 0))]},
    {"id": 2, "sha1": "7e1cce211596", "sha1_en": "8df12a4988ab", "ops": [  # 16x16: THE bar + katakana -> BIS / TRO
        ("recolor", (2, 3, 14, 13), {"near": (255, 0, 0), "tol": 10}, (255, 255, 0)),
        ("pixels", 4, 3, "BIS", "icon5", (255, 0, 0)),
        ("pixels", 3, 9, "TRO", "icon4", (255, 0, 0))]},
]
