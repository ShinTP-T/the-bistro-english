"""Compile the self-contained Setup EXE with Windows' own C# compiler (.NET Framework 4.x csc.exe; no SDK needed).
The patch JSON is embedded gzip-compressed as the resource "patch.json.gz".

usage: python -I installer/build_setup.py <patch.json> <out.exe>
"""
import gzip
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Compiled together. MovieConvert.cs, Indeo3.cs (LGPL-2.1), Video1Enc.cs and AviIO.cs are the movie converter
# (see docs/video_b1.md, docs/third_party.md); MovieHook.cs adapts it to Setup.
SOURCES = ["setup.cs", "SetupUI.cs", "MovieHook.cs", "MovieConvert.cs", "Indeo3.cs", "Video1Enc.cs", "AviIO.cs"]
_WIN = Path(r"C:\Windows\Microsoft.NET")
FW = next((d for d in (_WIN / "Framework64" / "v4.0.30319", _WIN / "Framework" / "v4.0.30319") if (d / "csc.exe").exists()),
          _WIN / "Framework64" / "v4.0.30319")
REFS = ["System.dll", "System.Core.dll", "System.Drawing.dll", "System.Windows.Forms.dll", "System.Web.Extensions.dll",
        "System.IO.Compression.dll"]


def build(patch_json: Path, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        gz = Path(td) / "patch.json.gz"
        gz.write_bytes(gzip.compress(patch_json.read_bytes(), compresslevel=9, mtime=0))
        cmd = [str(FW / "csc.exe"), "/nologo", "/optimize+", "/warnaserror+", "/platform:anycpu", "/target:winexe",
               "/debug-", "/out:" + str(out), "/win32manifest:" + str(HERE / "setup.manifest"),
               "/resource:" + str(gz) + ",patch.json.gz"]
        cmd += ["/r:" + str(FW / r) for r in REFS]
        cmd += [str(HERE / s) for s in SOURCES]
        r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("csc failed:\n" + r.stdout + r.stderr)
    return out


if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
