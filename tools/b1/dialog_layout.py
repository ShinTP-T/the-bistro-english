"""Hand-tuned dialog geometry for Bistro 1 English (Segoe UI 9), checked with tools/b1/dlg_gallery.py.

OVERRIDES has the tools/exe/dlgfit.py format: {"D<id>": {item_index | "dialog": {attr: value}}} in dialog units,
applied after dlgfit's generic widening (dlgfit.space_units still runs afterwards). It repeats the earlier build.py
entries (D134, D135, D137, D155), so dlgfit.OVERRIDES.update(OVERRIDES) is enough.

Worst-case runtime text (Segoe UI 9 at 96 dpi; 1 dlu = 1.75 px across, 1.875 px down):
  dish 'Hamburg and Fried Shrimp' 144 px = 83 dlu      staff 'Masanobu Narayamada' 126 px = 72 dlu
  rival shop 'Tokyo Yoshokudo Otemachi' 151 px = 87 dlu  guest type 'Middle-aged couple' 104 px = 60 dlu
  location 'Shinjuku Nishiguchi' 106 px = 61 dlu         money '-99,999,999' 59 px = 34 dlu
Property pages may grow up to the widest page of their sheet at no cost (the sheet sizes to its largest page):
General Settings sheet D133-D138 (D137 = 329), Restaurant Data D139-D142 (now D139 = 338).
"""

SS_RIGHT_TEXT = 0x50020002  # WS_CHILD|WS_VISIBLE|WS_GROUP|SS_RIGHT
SS_LEFT_TEXT = 0x50020000   # WS_CHILD|WS_VISIBLE|WS_GROUP|SS_LEFT
WS_VISIBLE = 0x10000000
MONTH_LABEL_CX = 56         # 'Balance for Month' (Monthly Report title line)


def _col(items, **geo):
    return {i: dict(geo) for i in items}


def _merge(*parts):
    out = {}
    for p in parts:
        for k, v in p.items():
            out.setdefault(k, {}).update(v)
    return out


# Monthly Report (popup, D143 and D175 are the same layout with different item order). Widened 282 -> 316 dlu
# (window 569 px): the dish column gets 86 dlu for 'Hamburg and Fried Shrimp'; the Profit column 69 -> 83 dlu so
# 'Operating'/'Interest' no longer run into their values; the Power/Supplies/Misc sub-rows start at x 30 so
# 'Supplies' is not clipped by its value. Dish counts 7 -> 8 dlu high (the comma was cut).
# Title line: the month static is filled with Format("%d", month) (VERIFIED for D175 at 0x41137a, D143 at 0x40ffbf),
# so 'Balance for Month' comes first and the number follows it, left-aligned ('Balance for Month 12').
def _monthly(month, month_label, grp_profit, grp_net, grp_change, grp_other, grp_total, grp_guests, grp_dishes,
             profit_vals, box_vals, guests_val, main_labels, sub_labels, sub_vals, dishes, counts):
    o = {"dialog": {"cx": 316}}
    o[month_label] = {"x": 11, "cx": MONTH_LABEL_CX}
    o[month] = {"x": 11 + MONTH_LABEL_CX + 1, "cx": 12, "style": SS_LEFT_TEXT}
    for g in (grp_profit, grp_net, grp_change, grp_other, grp_total):
        o[g] = {"x": 108, "cx": 83}
    for v in profit_vals:
        o[v] = {"x": 147, "cx": 40}
    for v in box_vals:
        o[v] = {"x": 113, "cx": 74}
    o[grp_guests] = {"x": 195, "cx": 116}
    o[grp_dishes] = {"x": 195, "cx": 116}
    o[guests_val] = {"x": 200, "cx": 106}
    for lab in main_labels:  # 'Food'/'Payroll' boxes ended 1 dlu inside their values
        o[lab] = {"cx": 31}
    for lab in sub_labels:
        o[lab] = {"x": 30, "cx": 28}
    for v in sub_vals:
        o[v] = {"x": 60, "cx": 36}
    for n in dishes:
        o[n] = {"x": 198, "cx": 86}
    for c in counts:
        o[c] = {"x": 286, "cx": 20, "cy": 8}
    return o


# Financial Results / Last Year's Results: value cells 7 -> 8 dlu high (commas cut), month names right-aligned
# over their value column (they ended 9 dlu left of the numbers), row labels at one x, money for the top totals.
def _results():
    o = {}
    cols = (32, 73, 114, 155, 196, 237)
    for i in list(range(13, 31)) + list(range(34, 52)):
        o[i] = {"cy": 8}
    months = [12, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62]
    for n, i in enumerate(months):
        o[i] = {"x": cols[n % 6] + 18, "cx": 17}
    for i in (9, 10, 11, 31, 32, 33):
        o[i] = {"x": 2}
    o[1] = {"cy": 8}
    return o


# Magazine rankings: rival names 73 -> 92 dlu ('Tokyo Yoshokudo Otemachi'); dialog 290 -> 306 dlu, the
# 'Your Results' box and OK button move right by 12-16 dlu.
def _ranking(n_results_last, ok_x):
    o = {"dialog": {"cx": 306}, 4: {"cx": 114}, 45: {"x": 199, "cx": 100}, 0: {"x": ok_x}}
    for i in range(5, 44, 2):
        o[i] = {"x": 98, "cx": 92}
    for i in range(46, n_results_last + 1, 3):
        o[i] = {"x": 206}          # label
        o[i + 1] = {"x": 274}      # value
        o[i + 2] = {"x": 284}      # unit
    return o


OVERRIDES = {
    # Floor Layout: labels in one column 4 dlu right of the map (x 241); Item/Type values and the waiter combo
    # 88 dlu wide (x 270-358) so 'Masanobu Narayamada' fits the combo next to its arrow; OK/Cancel 4 dlu in from
    # the right edge (Cancel ended on it)
    "D130": {3: {"x": 243, "cx": 26}, 9: {"x": 243, "cx": 26}, 5: {"x": 243, "cx": 26},
             4: {"x": 270, "cx": 83}, 10: {"x": 270, "cx": 83}, 8: {"x": 270, "cx": 83},
             2: {"x": 263, "cx": 90},                       # legend box ends at 353 like the rest: 7 dlu margin
             6: {"x": 247}, 7: {"x": 247}, 0: {"x": 303}},  # in game the column ran into the right edge
    # General Settings: ON radio no longer overlaps OFF; 'Waiter'/'Waitress' captions on one line
    "D133": {18: {"cx": 30}, 34: {"y": 37}},
    # Change Exterior: 'Build' (from build.py); Cost/Upkeep/Work days values on their labels' baselines,
    # value boxes no longer overlap their labels
    "D134": {5: {"x": 282, "cx": 24}, 10: {"x": 281, "cx": 24}, 13: {"x": 226}, 16: {"y": 28},
             17: {"x": 260, "cx": 47}, 18: {"y": 62}, 23: {"x": 252, "cx": 55}, 24: {"x": 260, "cx": 47},
             4: {"x": 156, "cx": 119}},
    # Change Interior: 'Build' (from build.py); groups aligned; Work days value 4 dlu from 'd'
    "D135": {5: {"x": 281, "cx": 24}, 10: {"x": 281, "cx": 24}, 6: {"x": 150, "cx": 164},
             25: {"x": 284, "cx": 12, "y": 153}, 24: {"x": 262, "cx": 45}},
    # Equipment: map 'Cancel' (from build.py); security grid in two clean columns of three rows, Buy buttons
    # beside the item names (they sat 1-2 dlu off each row)
    "D137": {24: {"x": 134, "cx": 30},
             8: {"x": 173, "y": 120, "cy": 8}, 9: {"x": 173, "y": 130}, 10: {"x": 173, "y": 140},
             11: {"x": 173, "y": 153, "cx": 39, "cy": 8}, 12: {"x": 173, "y": 163}, 13: {"x": 173, "y": 173},
             14: {"x": 244, "y": 120, "cx": 50}, 15: {"x": 244, "y": 130}, 16: {"x": 244, "y": 140},
             17: {"x": 244, "y": 153, "cx": 52}, 18: {"x": 244, "y": 163}, 19: {"x": 244, "y": 173},
             20: {"x": 213, "y": 119, "cx": 22, "cy": 11}, 21: {"x": 213, "y": 152, "cx": 22, "cy": 11},
             22: {"x": 297, "y": 119, "cx": 22, "cy": 11}, 23: {"x": 297, "y": 152, "cx": 22, "cy": 11}},
    # Location (page and popup): 'Rent' on its value's line
    "D138": {9: {"y": 52}},
    "D184": {7: {"x": 110, "y": 51}, 9: {"y": 51}},
    # Today's Data: page 320 -> 338 dlu (the sheet's widest page) so dish names get 84 dlu; dish counts on the
    # names' line; Reservations moved to the same column; money values end at the chart's right edge
    # Reservations: the game fills only the time/count statics (DDX 1287-1291 / 1292-1296, empty when there is no
    # booking); the five 'guests' units (1303-1310) are plain template text that no code touches (VERIFIED), so they
    # showed a bare 'guests' on empty rows. Units hidden; the header names the columns ('Reservations (time, guests)').
    # The chart (control 1106) is drawn by game code: see build.patch_charts.
    "D139": _merge({"dialog": {"cx": 338}, 6: {"x": 229}, 32: {"x": 229, "cx": 100},
                    5: {"x": 160, "cx": 62}, 34: {"x": 160, "cx": 62}, 36: {"x": 160, "cx": 62}},
                   _col(range(7, 12), x=229, cx=84), _col(range(17, 22), x=229),
                   _col(range(22, 27), x=261), _col(range(27, 32), x=274, style=SS_LEFT_TEXT & ~WS_VISIBLE),
                   {12: {"x": 314, "cx": 18, "y": 62}, 13: {"x": 314, "cx": 18, "y": 75},
                    14: {"x": 314, "cx": 18, "y": 88}, 15: {"x": 314, "cx": 18, "y": 101},
                    16: {"x": 314, "cx": 18, "y": 114}}),
    # This Month's Data: page 279 -> 300 dlu; guest types 62, dishes 86 dlu, counts 20 dlu right-aligned
    # guest count (ended 3 dlu before 'Sales') moved left under its label's line end; Sales/Stock/Gross labels and
    # values 12 dlu further right; 'Top 10 Guests' as wide as the guest-type column
    "D140": _merge({"dialog": {"cx": 300}, 10: {"x": 92, "cx": 62}, 31: {"x": 184},
                    2: {"cx": 54}, 4: {"x": 60, "cx": 40}},
                   _col((3, 6, 8), x=112, cx=30), _col((5, 7, 9), x=142, cx=70),
                   _col(range(11, 30, 2), x=92, cx=62), _col(range(12, 31, 2), x=154, cx=20),
                   _col(range(32, 42), x=184, cx=86), _col(range(42, 52), x=272, cx=20)),
    # Overall Data: same columns; 'Total Guests' value no longer overlaps its label
    "D141": _merge({"dialog": {"cx": 300}, 1: {"x": 68, "cx": 40}, 4: {"x": 143}},
                   _col(range(30, 49, 2), x=29, cx=64), _col(range(31, 50, 2), x=93, cx=24),
                   _col([5, 6, 7, 8, 9, 15, 17, 19, 21, 23], x=140, cx=86),
                   _col([10, 11, 12, 13, 14, 16, 18, 20, 22, 24], x=228, cx=24)),
    # Popularity and Rating: place names 61 dlu ('Shinjuku Nishiguchi'), ranking rows in columns, feature
    # labels in one column, guest types 66 dlu.
    # Magazine rows read 'Tokyo Runner ranking: 3' / 'Best ever: 1': the magazine name (1327/1329, set by the game)
    # is right-aligned up to 'ranking:'; the 'In the' prefix statics are hidden ('Asakusa Info Book' = 56 dlu)
    "D142": _merge({"dialog": {"cx": 300}, 31: {"x": 4, "cx": 84, "style": SS_RIGHT_TEXT},
                    38: {"style": SS_LEFT_TEXT & ~WS_VISIBLE}, 39: {"style": SS_LEFT_TEXT & ~WS_VISIBLE},
                    2: {"x": 90, "cx": 52}, 3: {"x": 90, "cx": 52}, 4: {"x": 90, "cx": 52, "y": 101},
                    5: {"x": 90, "cx": 52, "y": 113},
                    6: {"x": 142, "y": 75, "cy": 8}, 7: {"x": 142, "y": 87, "cy": 8},
                    8: {"x": 142, "y": 101, "cy": 8}, 9: {"x": 142, "y": 113, "cy": 8},
                    10: {"x": 162, "cx": 6}, 11: {"x": 162, "y": 87, "cx": 6}, 12: {"x": 162, "cx": 6},
                    13: {"x": 162, "y": 113, "cx": 6}, 36: {"cy": 8}, 37: {"cy": 8}, 1: {"y": 19},
                    32: {"x": 4, "cx": 84, "y": 101, "style": SS_RIGHT_TEXT},
                    14: {"x": 170, "cx": 56}, 15: {"x": 170, "cx": 56, "y": 33},
                    16: {"x": 226, "cx": 16, "y": 18, "cy": 8}, 17: {"x": 226, "cx": 16, "y": 33, "cy": 8},
                    18: {"x": 244}, 19: {"x": 244}, 20: {"x": 170}},
                   _col(range(21, 30, 2), x=170, cx=66), _col(range(22, 31, 2), x=238, cx=24)),
    "D143": _monthly(0, 1, 48, 54, 56, 58, 46, 44, 23, (50, 52, 53), (55, 57, 59, 47), 45, (8, 10), (14, 16, 18),
                     (15, 17, 19), range(24, 43, 2), range(25, 44, 2)),
    "D175": _merge(_monthly(1, 2, 26, 32, 55, 59, 8, 57, 34, (28, 30, 31), (33, 56, 60, 9), 58, (11, 13),
                            (17, 19, 21), (18, 20, 22), range(35, 54, 2), range(36, 55, 2)),
                   {0: {"x": 259}, 23: {"x": 22}, 24: {"x": 60, "cx": 36}, 17: {"y": 132}}),
    # Set Up Menu: category name centred on the combo box line
    "D144": {16: {"y": 15}},
    # Dish Settings: labels in one column, values/edits in one column at x 62, type 60 dlu ('Hamburg Steaks'),
    # cook combo 86 dlu (staff names); rows tightened so the page is 201 dlu high like the rest of its sheet
    "D145": {"dialog": {"cy": 201},
             2: {"x": 68}, 3: {"x": 100, "cx": 66}, 4: {"x": 68}, 5: {"cx": 60},
             6: {"x": 4, "y": 53, "cx": 50}, 7: {"x": 52, "y": 53, "cx": 32, "style": SS_RIGHT_TEXT},
             8: {"x": 4, "y": 68}, 9: {"x": 62, "y": 66, "cx": 35}, 10: {"x": 85, "y": 66},
             18: {"x": 4, "y": 82}, 22: {"x": 62, "y": 82, "cx": 22},
             11: {"x": 4, "y": 96}, 12: {"x": 62, "y": 94, "cx": 86},
             23: {"x": 4, "y": 110}, 24: {"x": 62, "y": 108, "cx": 35}, 25: {"x": 85, "y": 108},
             13: {"x": 4, "y": 124}, 14: {"x": 62, "y": 122, "cx": 35}, 15: {"x": 85, "y": 122},
             29: {"x": 4, "y": 138}, 30: {"x": 62, "y": 138, "cx": 22},
             16: {"x": 4, "y": 155}, 0: {"y": 152}, 17: {"x": 4, "y": 170}, 1: {"y": 167},
             28: {"x": 4, "y": 185}, 27: {"y": 182}},
    # Staff List: names 45 -> 62 dlu centred under each photo, two lines for long full names
    "D148": _merge(_col([1, 5], x=1, cx=62, cy=17), _col([2, 6], x=68, cx=62, cy=17),
                   _col([3, 7], x=134, cx=62, cy=17), _col([4, 8], x=202, cx=62, cy=17)),
    # Waiter / Chef: values end at one right edge, units 3 dlu after them; 'yen' and 'days/yr' clear of the
    # spin buttons; Leave edit as wide as Wage
    "D149": {6: {"cx": 44}, 9: {"x": 166, "cx": 13}, 10: {"x": 182}, 11: {"x": 182}, 12: {"x": 182}, 24: {"x": 192, "cx": 11},
             25: {"x": 206, "cx": 14}, 16: {"x": 199}, 18: {"x": 151, "cx": 30}, 20: {"x": 184},
             22: {"x": 116, "cx": 48}},
    "D150": {6: {"cx": 44}, 9: {"x": 182}, 10: {"x": 182}, 22: {"x": 166, "cx": 13, "y": 56}, 23: {"x": 182, "y": 56},
             24: {"x": 192, "cx": 11, "y": 56}, 25: {"x": 206, "cx": 14}, 12: {"x": 151}, 14: {"x": 199, "y": 98},
             16: {"x": 151, "cx": 30}, 18: {"x": 184}, 20: {"x": 116, "cx": 48}},
    # Hire Waiter / Hire Chef: Age/Experience/Asking values end at one edge on their labels' lines
    "D151": {7: {"x": 160, "cx": 25, "y": 25}, 8: {"x": 160, "cx": 25, "y": 40}, 9: {"x": 160, "cx": 25, "y": 56},
             10: {"x": 189}, 11: {"x": 189}, 12: {"x": 189}},
    "D152": {7: {"x": 160, "cx": 25, "y": 25}, 8: {"x": 160, "cx": 25, "y": 40}, 9: {"x": 160, "cx": 25, "y": 56},
             10: {"x": 189}, 11: {"x": 189}, 12: {"x": 189}},
    # Cleaning Status: cleaner buttons off the page's right edge; both dirt meters in one column; '(h:mm)'
    # clear of the spin button
    # gauge end labels: developer English 'OH NO!!' (ASCII in the source, so set here) -> 'Filthy', right-aligned
    # with the gauge's right end (x 116) like 'Clean' at its left end
    "D153": {6: {"x": 212, "cx": 62}, 7: {"x": 212, "cx": 62}, 16: {"x": 212},
             13: {"x": 9}, 14: {"x": 13}, 12: {"x": 17}, 21: {"x": 215},
             11: {"x": 89, "cx": 27, "style": SS_RIGHT_TEXT, "title": "Filthy"},
             15: {"x": 89, "cx": 27, "style": SS_RIGHT_TEXT, "title": "Filthy"}},
    # Cleaning Company: course description under the course name
    "D154": {6: {"x": 111}},
    # Status panel (from build.py: values end 1 dlu before 'yen'); location 63 dlu ('Shinjuku Nishiguchi')
    "D155": {  # status panel: one 4-dlu grid; rows at the picture's top/middle/bottom; clock centred on them
        "dialog": {"cy": 58, "title": "Status"},
        2: {"x": 4, "y": 4},                                                     # picture 50x32 (4..36)
        0: {"x": 60, "y": 4, "cx": 66}, 3: {"x": 60, "y": 16, "cx": 66}, 4: {"x": 60, "y": 28, "cx": 66},
        11: {"x": 128, "y": 8, "cx": 58, "cy": 25},                              # clock, centre y 20
        5: {"x": 192, "y": 4, "cx": 50}, 6: {"x": 192, "y": 16, "cx": 50}, 7: {"x": 192, "y": 28, "cx": 50},
        8: {"x": 242, "y": 4, "cx": 58}, 9: {"x": 242, "y": 16, "cx": 58}, 10: {"x": 242, "y": 28, "cx": 58},
        12: {"x": 302, "y": 4, "cx": 14}, 13: {"x": 302, "y": 16, "cx": 8}, 14: {"x": 302, "y": 28, "cx": 14},
        # message: plain text under a separator (finish()), was a cramped sunken box; '...' when too long
        1: {"x": 4, "y": 45, "cx": 312, "cy": 9, "style": 0x5002400C},           # SS_LEFTNOWORDWRAP|SS_ENDELLIPSIS
    },
    # Restroom Cleaning Duty: list 90 dlu for full staff names; buttons on one line under it
    "D157": {"dialog": {"cx": 112}, 2: {"x": 11, "cx": 90}, 1: {"x": 11, "y": 102, "cx": 42},
             0: {"x": 59, "y": 102, "cx": 42}},
    # Guest Status: dialog 141 -> 180 dlu so the order list shows dish names (94 dlu); guest type off the left
    # edge; State/Temper values clear of their labels
    "D169": {"dialog": {"cx": 180}, 1: {"x": 4, "cx": 172}, 6: {"x": 80}, 7: {"x": 80, "cx": 94},
             9: {"x": 30, "cx": 46}, 3: {"x": 34, "y": 87, "cx": 40}, 8: {"x": 34, "cx": 14}, 10: {"x": 50},
             0: {"x": 124}},
    # Opening: date reads '12/31 (Wed) Cloudy' instead of '12  /  31    (Wed)'; temperature and stock values
    # end at one edge before their units
    "D170": {2: {"x": 49, "cx": 10, "style": SS_RIGHT_TEXT}, 3: {"x": 59, "cx": 4}, 4: {"x": 62, "cx": 10},
             5: {"x": 76, "cx": 2}, 6: {"x": 79, "cx": 25}, 7: {"x": 106, "cx": 40},
             10: {"x": 128, "cx": 14}, 11: {"x": 145}},
    # Closing: dialog 300 -> 320 dlu; Top 5 dish names 86 dlu
    "D171": _merge({"dialog": {"cx": 320}, 28: {"x": 190, "cx": 124}, 2: {"cx": 305}, 29: {"cx": 284},
                    0: {"x": 264}},
                   _col(range(18, 23), x=196, cx=86), _col(range(23, 28), x=286, cx=22)),
    # Loan: monthly repayment on the 'yen' line
    "D173": {9: {"y": 44}},
    # About: PRIME's line is developer ASCII ('co., ltd.'); company names as 'Co., Ltd.' (Wayi's line: exe_ui.tsv)
    "D100": {1: {"title": "Copyright (C) 1997\rPRIME System Development Co., Ltd."}},
    # Event message (picture + text + OK; OnInitDialog 0x44E100 only sets texts): developer ASCII title 'bistro'
    "D162": {"dialog": {"title": "The Bistro"}},
    # Timed message box (class 0x476500: str 530/543/557/559/560/561/576/611 via 0x40E430; OnInitDialog 0x4766E0
    # sets icon and text, never resizes). The text box was 149x57 dlu (6 lines) for messages of at most 3 lines
    # (longest: str 560, 460 px = 2 lines of 261 px): text 4 lines high, OK button and dialog moved up 25 dlu.
    "D172": {"dialog": {"cy": 68}, 2: {"cy": 34}, 0: {"y": 47}},
    # Renovation: four equal group boxes in a grid; Register/AC contents aligned with Restroom/Kitchen
    "D174": {0: {"cx": 110}, 5: {"cx": 110}, 10: {"x": 152, "cx": 110}, 15: {"x": 152, "y": 110, "cx": 110},
             13: {"y": 51}, 14: {"y": 66}, 18: {"x": 217}},
    "D178": _ranking(64, 249),
    "D179": _ranking(67, 249),
    "D182": _results(),
    "D183": _results(),
}


def finish(d, ident, log):
    """Additions OVERRIDES can't express: new controls. Runs after dlgfit.widen()."""
    if ident == "D155":
        import copy
        sep = copy.copy(d.items[5])
        sep.style, sep.x, sep.y, sep.cx, sep.cy, sep.title = 0x50000010, 4, 41, 312, 1, ""  # SS_ETCHEDHORZ
        d.items.append(sep)
        log.append("D155: separator above the message line")
