# Third-party code

| File | Origin | Licence |
|---|---|---|
| `installer/Indeo3.cs` | C# port of FFmpeg `libavcodec/indeo3.c` + `indeo3data.h` (Intel Indeo 3 decoder, (c) 2009-2011 Maxim Poliakovski) | LGPL-2.1-or-later |

`installer/Indeo3.cs` is kept as a separate source file with its LGPL notice in the header.
Anyone may replace or modify it and rebuild the installer with the stock .NET Framework 4 `csc.exe`
(see `tools/video/build.ps1` and `docs/video_b1.md`). All other files under `installer/` and
`tools/video/` are original project code.

FFmpeg itself (`C:\ffmpeg`) is used only as a development oracle; it is not part of the release.
