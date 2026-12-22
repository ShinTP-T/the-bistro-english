<p align="center">
  <img src="docs/media/banner.png" alt="The Bistro - English Edition" width="100%">
</p>

<p align="center">
  <a href="../../releases/latest"><img alt="Download" src="https://img.shields.io/badge/download-Setup%201.0.0-c9a24d?style=for-the-badge&labelColor=1b1922"></a>
  &nbsp;
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/windows-10%20%7C%2011-3a3846?style=for-the-badge&labelColor=1b1922">
  &nbsp;
  <img alt="Translation 100%" src="https://img.shields.io/badge/translation-100%25-3a3846?style=for-the-badge&labelColor=1b1922">
  &nbsp;
  <a href="LICENSE.md"><img alt="MIT + CC BY" src="https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY-3a3846?style=for-the-badge&labelColor=1b1922"></a>
</p>

<p align="center">
  <a href="#highlights">Highlights</a> &nbsp;&middot;&nbsp;
  <a href="#screenshots">Screenshots</a> &nbsp;&middot;&nbsp;
  <a href="#installing">Install</a> &nbsp;&middot;&nbsp;
  <a href="#getting-your-first-customers">First customers</a> &nbsp;&middot;&nbsp;
  <a href="manual/b1_manual.md">Manual</a> &nbsp;&middot;&nbsp;
  <a href="#how-it-works">How it works</a>
</p>

<br>

**The Bistro** (*THE ビストロ*, PSD, 1997) is a restaurant-management simulation set in Tokyo. Pick a district,
design your dining room, hire cooks and waiters, build a menu of Japanese-style Western dishes (hamburg steak,
omelette rice, croquettes) and climb the magazine rankings to become the Greatest Restaurant of the Year.

It never came out in English. This project changes that: a complete translation of the Taiwanese **Gold** edition
(Wayi, 1998), with the game reworked to look and run properly on Windows 10 and 11.

> [!NOTE]
> This is an unofficial fan project, not affiliated with PSD or Wayi International. **You need your own copy of the
> game.** Nothing from the game is in this repository: Setup builds the English edition from your files.

## Highlights

<table>
<tr>
<td width="50%" valign="top">

### Every word in English
All **2,110 strings** and **53 redrawn pictures**, from the title logo to 19 magazine covers. Prices read
**¥1,000**.

### A cleaner interface
30+ dialogs re-laid out for English, a modern system font, a redesigned **Status** panel and readable charts.

### Safe, one-click Setup
Verifies your copy file by file, never touches your originals, needs no admin rights, uninstalls cleanly and
keeps your saves.

</td>
<td width="50%" valign="top">

### Made for modern Windows
Even 30 fps, real **full screen** (Alt+Enter or F11) and a resizable 4:3 window. No Chinese or Japanese language
settings needed.

### A real manual
A **15,000-word player's manual** from the printed Gold manual, checked against the game's code, with full tables
of districts, dishes and staff.

### Fixes along the way
The ending movie plays again (converted from Indeo), and bonus messages now state what the game actually pays.

</td>
</tr>
</table>

## Screenshots

<p align="center">
  <img src="docs/media/gameplay.png" alt="A small restaurant in Kiba during lunch" width="100%">
  <br><sub>A small shop in Kiba, at 2x as the game draws it at 1280x960.</sub>
</p>

<p align="center">
  <img src="docs/media/status.png" alt="The redesigned Status panel" width="70%">
  <br><sub>The redesigned <b>Status</b> panel</sub>
</p>

<table>
<tr>
<td width="50%" valign="top" align="center">
<img src="docs/media/staff_hire.png" alt="Hiring a waiter" width="100%"><br><sub><b>Staff</b> &middot; Every applicant has a profile, wage and personality.</sub><br><br>
<img src="docs/media/settings_exterior.png" alt="Changing the exterior" width="100%"><br><sub><b>Renovation</b> &middot; Exteriors, entrances, interiors and floors.</sub><br><br>
<img src="docs/media/data_today.png" alt="Restaurant Data: today's guests by type" width="100%"><br><sub><b>Restaurant Data</b> &middot; Guests per hour by type, top dishes, reservations.</sub><br><br>
</td>
<td width="50%" valign="top" align="center">
<img src="docs/media/menu.png" alt="Setting up the menu" width="100%"><br><sub><b>Dishes/Menu</b> &middot; Build the menu one category at a time.</sub><br><br>
<img src="docs/media/settings_equipment.png" alt="Equipment and security" width="100%"><br><sub><b>Equipment</b> &middot; Kitchens, cameras, alarms and guard service.</sub><br><br>
<img src="docs/media/data_popularity.png" alt="Popularity and rating" width="100%"><br><sub><b>Popularity and Rating</b> &middot; Magazine stars and local rankings.</sub><br><br>
</td>
</tr>
</table>

## Installing

| Step | What to do |
|---|---|
| **You need** | Windows 10 or 11 &middot; about 60 MB of disk space &middot; your copy of the Taiwanese Gold edition, *夢幻西餐廳 黃金版* (see step 3) |
| **1. Download** | `TheBistro-English-Setup-1.0.0.exe` from [Releases](../../releases/latest) |
| **2. Run it** | Windows may say "Windows protected your PC" because the installer isn't signed: click **More info**, then **Run anyway**. (If your PC uses **Smart App Control**, it blocks the installer outright, because Smart App Control can't make exceptions for single programs.) |
| **3. Choose your copy** | Give Setup the Gold edition's **installer EXE (about 20.5 MB)** or its **game folder** (installed, "hard-disk version", or extracted from a download). A .rar or .zip download must be extracted first, for example with 7-Zip. Setup often finds your copy by itself, checks every file and tells you if something doesn't match. Your copy is never changed |
| **4. Play** | Start **The Bistro (English)** from the Start menu. **The Bistro Manual** is right next to it |

Running Setup again over an existing install updates it and keeps your saved games.

## Playing

- **Full screen:** **Options > Full Screen**, or press **Alt+Enter** or **F11**. Press **Esc** (or the same key) to
  return to a window. The game fills the screen at its original 4:3 shape.
- **Window:** drag the edges to resize it, or maximize it. The game remembers your choice.
- **Saved games** store the game folder's path. Keep the game where Setup put it; to update, run Setup again into
  the same folder.
- **Restaurant names** are one word: the game does not allow spaces or `" # % ; / \`.

### Getting your first customers

The game explains very little. Three things catch almost every new player:

1. **You seat the guests yourself.** Arriving guests wait inside the door with a number over their heads (the
   size of the group), and the status line says "1 group(s) waiting for a table." **Click the group, then click a
   free table.** Be quick: waiting guests get angry and leave. The waiter with the seating duty (the triangle in
   Floor Layout) also seats guests, but only when free.
2. **Don't press Reserve** in **Settings > Floor Layout** unless guests have booked. A reserved table (marked R) is
   kept empty, and if every table is reserved, nobody comes in. To undo it, click the table and press
   **Unreserve**.
3. **Leave the waiters a path.** When you place items (**Settings > General Settings > Place Items**), keep a
   walkway at least one square wide to the kitchen's serving side, the register, the restroom and every table.
   While dragging an item, **right-click** to turn it so its working side faces open floor. If a waiter is
   blocked, the status line says so ("A waiter can't reach the kitchen").

Before you open, also check:

- **Menu:** **Settings > Dishes/Menu** has some dishes and drinks. Guests won't order from an empty menu.
- **Waiters:** in **Settings > Floor Layout**, click each table, the register and the triangle; the **Waiter** list
  should show a waiter, not "(No one assigned)". The dialog won't close until every table and the register have
  one.
- **Opening hours and day off:** **Settings > General Settings**. Guests only come while you are open.

The full manual covers everything else, from staff skills to the Greatest Restaurant of the Year. It is installed
with the game (**The Bistro Manual** in the Start menu) and is also [in this repository](manual/b1_manual.md).

<details>
<summary><b>Known limitations</b></summary>
<br>

- The game was drawn for 640x480. Pictures are sharpest at a whole-number zoom (for example 1280x960); other sizes
  are smoothed. With display scaling above 100%, Windows smooths the whole window.
- The install folder path must be at most 150 characters and use only characters of your Windows language setting
  (the 1998 game cannot read others). Setup checks this and suggests `C:\Games\The Bistro English` if needed.
- The **Speed** setting stored by the original game has no effect; it never did.

</details>

<details>
<summary><b>Uninstalling</b></summary>
<br>

In **Windows Settings > Apps > Installed apps**, find **The Bistro - English Edition** and choose **Uninstall**. This
removes the files Setup installed, the shortcuts and the game's settings. Saved games and any other files you
created are kept.

</details>

## How it works

```mermaid
flowchart LR
    A["Your copy<br><sub>installer EXE or folder</sub>"] --> B["Verify<br><sub>SHA-256 of every file</sub>"]
    B --> C["Patch<br><sub>English text, pictures,<br>interface and engine fixes</sub>"]
    C --> D["Install<br><sub>per user, no admin</sub>"]
```

The release contains **patches, not game files**. The build turns the English text and tools in this repository
into binary differences against the original files; Setup applies them to your copy. A leak check in the release
build makes sure no piece of the original data longer than 32 bytes ends up in the download.

<details>
<summary><b>What the engine patches do</b></summary>
<br>

| Area | Change |
|---|---|
| Text | Big5 scripts and UTF-16 resources replaced with English; more than 30 dialogs re-laid out to fit English |
| Display | Fractional 4:3 scaling with high-quality filtering, borderless full screen, resizable window, mouse mapping |
| Timing | High-resolution timer for an even 30 fps; the game clock itself is unchanged |
| Currency | The money formatter prints ¥ on any Windows language setting |
| Status panel | Proper title, no close button, cleaner layout |
| Charts | Wider legend and a readable axis font |
| Movie | Indeo 3 ending movie converted to Microsoft Video 1 at install time |

</details>

<details>
<summary><b>Building from source</b></summary>
<br>

Requires Python 3.12 with `pefile` and `numpy`, and the .NET Framework C# compiler that ships with Windows.
A full build (`tools/b1/build.py`, `tools/b1/release.py`) also requires the translation files, which are not published in this
repository.

```powershell
# Build an English game folder from a verified original folder
python -I tools/b1/build.py <original folder> <output folder>

# Build the release: patch set, Manual.html and Setup
python -I tools/b1/release.py --source <your extracted copy or installer EXE>
```

| Folder | Contents |
|---|---|
| `tools/` | Build, dialog layout, display and currency patches, picture recipes, release |
| `installer/` | Setup and uninstaller (C#), including the movie converter |
| `manual/` | The player's manual |
| `manifests/` | Checksums Setup uses to verify your copy of the game |

No Chinese or Japanese source text is stored in this repository.

</details>

## Credits

- **The Bistro** (c) 1997 PSD (PRIME System Development); Taiwanese Gold edition (c) 1998 Wayi International. All
  rights to the game belong to their owners.
- **English edition:** JWS, with Claude (Anthropic) as translator, reviewer and engineer.
- Movie converter based on FFmpeg's Indeo 3 decoder (LGPL-2.1-or-later).

This is a non-commercial fan work. Code: MIT; English text and documents: CC BY 4.0. See [LICENSE.md](LICENSE.md).
Also available: [The Bistro: Challenge Taiwan - English Edition](https://github.com/ShinTP-T/challenge-taiwan-english),
[The Bistro: Masters of Food & Wine (PlayStation) - English Edition](https://github.com/ShinTP-T/the-bistro-ps1-english),
[The Bistro 2 - English Edition](https://github.com/ShinTP-T/the-bistro-2-english),
[Only You: Hostess Club King - English Edition](https://github.com/ShinTP-T/only-you-english) and
[3,000-Year Diner - English Edition](https://github.com/ShinTP-T/3000-year-diner-english).

<p align="center"><sub>Made with care for a small, strange, wonderful 1997 game.</sub></p>
