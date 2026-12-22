// The Bistro - English Edition Setup (see docs/DESIGN.md).
// One self-contained EXE: reads the player's own copy of the Taiwanese Gold release (the Wise installer EXE, which is a
// ZIP, and/or the installed "hard-disk" folder), checks every file against the patch's base list, writes the English
// build into a NEW folder, and registers shortcuts, the game's registry values and an uninstaller (all per user).
// C# 5 (the .NET Framework 4.x csc.exe): no newer syntax.
//
// Command line (testing / scripting):
//   setup.exe /source <path> /target <path> /quiet [/desktop] [/nostartmenu] [/keepmovie] [/log <file>]
//   setup.exe /uninstall [/dir <install folder>] [/quiet] [/log <file>]
// Exit codes: 0 ok, 1 failed, 2 bad arguments.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("The Bistro - English Edition Setup")]
[assembly: AssemblyProduct("The Bistro - English Edition")]
[assembly: AssemblyDescription("Installs the English fan translation of The Bistro from your own copy of the game")]
[assembly: AssemblyCompany("The Bistro English fan translation")]
[assembly: AssemblyCopyright("Fan translation; game (c) PSD")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

namespace BistroSetup
{
    public class SetupError : Exception { public SetupError(string m) : base(m) { } }

    public static class App
    {
        public const string Title = "The Bistro - English Edition Setup";
        public const string Product = "The Bistro - English Edition";
        public const string Version = "1.0.0";
        // Default install folder: %LOCALAPPDATA%\Programs\<DefaultFolderName>.
        public const string DefaultFolderName = "The Bistro English";
        public const string SuggestedTarget = @"C:\Games\The Bistro English";   // offered when the default is unusable
        public const int MaxTargetLength = 150;          // the 1998 ANSI game builds longer paths from it
        public const string GameExe = "Bistro.exe";
        public const string UninstallExe = "Uninstall.exe";
        public const string RecordFile = "Uninstall.dat";
        public const string ReadMe = "README.txt";      // player notes, written by tools/b1/release.py (a new file in the patch)
        public const string Manual = "Manual.html";     // player's manual, written by tools/b1/release.py (a new file in the patch)
        public const string RecordHeader = "The Bistro - English Edition install record v1";
        public const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\TheBistroEnglish";
        public const string PsdKey = @"Software\PSD";
        public const string GameKey = @"Software\PSD\The Bistro";     // = string 57344 of our Bistro.exe
        public const string ShortcutName = "The Bistro (English).lnk";
        public const string ManualShortcutName = "The Bistro Manual.lnk";
        public const long MinInstallerSize = 5000000;

        public static string DefaultTarget
        {
            get
            {
                return Path.Combine(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                                 "Programs"), DefaultFolderName);
            }
        }
    }

    // ---------------------------------------------------------------- utilities
    public static class Util
    {
        public static string Hex(byte[] b)
        {
            StringBuilder sb = new StringBuilder(b.Length * 2);
            foreach (byte x in b) sb.Append(x.ToString("x2"));
            return sb.ToString();
        }

        public static byte[] FromHex(string s)
        {
            byte[] b = new byte[s.Length / 2];
            for (int i = 0; i < b.Length; i++) b[i] = (byte)(Nib(s[2 * i]) << 4 | Nib(s[2 * i + 1]));
            return b;
        }

        static int Nib(char c) { return c <= '9' ? c - '0' : (c | 0x20) - 'a' + 10; }

        public static string Sha(byte[] b)
        {
            HashAlgorithm h;
            try { h = new SHA256Cng(); } catch (Exception) { h = SHA256.Create(); }
            using (h) return Hex(h.ComputeHash(b));
        }

        public static string N(long n) { return n.ToString("#,0"); }

        public static string Local(string rel) { return rel.Replace('/', '\\'); }

        public static byte[] ReadAll(Stream s)
        {
            using (MemoryStream m = new MemoryStream()) { s.CopyTo(m); return m.ToArray(); }
        }

        public static bool IsUnder(string path, string dir)
        {
            string p = Path.GetFullPath(path).TrimEnd('\\') + "\\", d = Path.GetFullPath(dir).TrimEnd('\\') + "\\";
            return p.StartsWith(d, StringComparison.OrdinalIgnoreCase);
        }
    }

    // ---------------------------------------------------------------- the patch (bistro-english-patch/1)
    public class FileOp
    {
        public string Name, OrigSha, NewSha;
        public int Size;
        public int[][] Copies;
        public List<KeyValuePair<int, byte[]>> Runs;

        public static FileOp From(Dictionary<string, object> d, FileOp f)
        {
            f.Name = (string)d["name"];
            f.OrigSha = d.ContainsKey("orig_sha256") ? d["orig_sha256"] as string : null;
            f.NewSha = (string)d["new_sha256"];
            f.Size = Convert.ToInt32(d["size"]);
            object[] cp = (object[])d["copies"];
            f.Copies = new int[cp.Length][];
            for (int i = 0; i < cp.Length; i++)
            {
                object[] c = (object[])cp[i];
                f.Copies[i] = new int[] { Convert.ToInt32(c[0]), Convert.ToInt32(c[1]), Convert.ToInt32(c[2]) };
            }
            f.Runs = new List<KeyValuePair<int, byte[]>>();
            foreach (object o in (object[])d["runs"])
            {
                object[] r = (object[])o;
                f.Runs.Add(new KeyValuePair<int, byte[]>(Convert.ToInt32(r[0]), Util.FromHex((string)r[1])));
            }
            return f;
        }

        public byte[] Rebuild(byte[] data)
        {
            byte[] buf = new byte[Size];
            foreach (int[] c in Copies) Buffer.BlockCopy(data, c[1], buf, c[0], c[2]);
            foreach (KeyValuePair<int, byte[]> r in Runs) Buffer.BlockCopy(r.Value, 0, buf, r.Key, r.Value.Length);
            return buf;
        }
    }

    public class Repair : FileOp
    {
        public string FromSha, Transform;
        public long FromSize;

        public byte[] Apply(byte[] damaged)
        {
            byte[] t;
            if (Transform == "utf8-cp932")
            {
                string s = new UTF8Encoding(false, true).GetString(damaged);
                t = Encoding.GetEncoding(932, EncoderFallback.ExceptionFallback, DecoderFallback.ExceptionFallback).GetBytes(s);
            }
            else throw new SetupError("unknown repair " + Transform);
            return Rebuild(t);
        }
    }

    public class BaseFile
    {
        public string Path, Sha;
        public long Size;
        public string Upper { get { return Path.Substring(Path.LastIndexOf('/') + 1).ToUpperInvariant(); } }
    }

    public class PatchData
    {
        public string Label;
        public List<BaseFile> Base = new List<BaseFile>();
        public Dictionary<string, FileOp> Files = new Dictionary<string, FileOp>(StringComparer.OrdinalIgnoreCase);
        public List<Repair> Repairs = new List<Repair>();
        public long TotalSize;

        public static PatchData Load()
        {
            Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("patch.json.gz");
            if (s == null) throw new SetupError("this Setup has no patch inside (build it with tools/b1/release.py)");
            string json;
            using (GZipStream gz = new GZipStream(s, CompressionMode.Decompress))
                json = Encoding.UTF8.GetString(Util.ReadAll(gz));
            JavaScriptSerializer js = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
            Dictionary<string, object> d = (Dictionary<string, object>)js.DeserializeObject(json);
            if ((string)d["format"] != "bistro-english-patch/1") throw new SetupError("unknown patch format");
            PatchData p = new PatchData();
            p.Label = d["label"] as string;
            foreach (object o in (object[])d["base"])
            {
                object[] r = (object[])o;
                BaseFile b = new BaseFile { Path = (string)r[0], Size = Convert.ToInt64(r[1]), Sha = (string)r[2] };
                p.Base.Add(b);
            }
            foreach (object o in (object[])d["files"])
            {
                FileOp f = FileOp.From((Dictionary<string, object>)o, new FileOp());
                p.Files[f.Name] = f;
            }
            foreach (object o in (object[])d["repairs"])
            {
                Dictionary<string, object> r = (Dictionary<string, object>)o;
                Repair rp = (Repair)FileOp.From(r, new Repair());
                rp.FromSha = (string)r["from_sha256"];
                rp.FromSize = Convert.ToInt64(r["from_size"]);
                rp.Transform = (string)r["transform"];
                p.Repairs.Add(rp);
            }
            foreach (BaseFile b in p.Base)
            {
                FileOp f;
                p.TotalSize += p.Files.TryGetValue(b.Path, out f) ? f.Size : b.Size;
            }
            foreach (FileOp f in p.Files.Values) if (f.OrigSha == null) p.TotalSize += f.Size;
            return p;
        }

        public BaseFile Find(string path)
        {
            foreach (BaseFile b in Base) if (string.Equals(b.Path, path, StringComparison.OrdinalIgnoreCase)) return b;
            return null;
        }
    }

    // ---------------------------------------------------------------- the player's copy
    public abstract class Item
    {
        public string Where;          // for messages
        public long Size;
        public abstract byte[] Read();
    }

    public class DiskItem : Item
    {
        public string FilePath;
        public override byte[] Read() { return File.ReadAllBytes(FilePath); }
    }

    public class ZipItem : Item
    {
        public ZipArchiveEntry Entry;
        public string Installer;
        public override byte[] Read()
        {
            lock (Entry.Archive) using (Stream s = Entry.Open()) return Util.ReadAll(s);
        }
    }

    public class RepairedItem : Item
    {
        public Item From;
        public Repair Fix;
        public override byte[] Read() { return Fix.Apply(From.Read()); }
    }

    // Finds and checks every base file in whatever the player pointed at (a folder searched recursively, the
    // installer EXE, or Bistro.exe of an installed copy). Files are matched by name and accepted only by size + SHA-256.
    public class SourceSet : IDisposable
    {
        public Dictionary<string, Item> Found = new Dictionary<string, Item>(StringComparer.OrdinalIgnoreCase);
        public List<string> Problems = new List<string>();
        public List<string> Notes = new List<string>();
        public List<string> Roots = new List<string>();      // folders/files we read from (never written to)
        public bool Complete;
        public string Summary;
        readonly List<ZipArchive> zips = new List<ZipArchive>();
        readonly List<string> installers = new List<string>();
        readonly List<string> gameFolders = new List<string>();

        public void Dispose() { foreach (ZipArchive z in zips) z.Dispose(); zips.Clear(); }

        public static bool LooksLikeInstaller(string path)
        {
            try
            {
                FileInfo fi = new FileInfo(path);
                if (fi.Length < App.MinInstallerSize) return false;
                using (FileStream fs = File.OpenRead(path))
                using (ZipArchive z = new ZipArchive(fs, ZipArchiveMode.Read))
                    return z.GetEntry("BISTRO.EXE") != null;
            }
            catch (Exception) { return false; }
        }

        static IEnumerable<string> Walk(string dir, int depth)
        {
            string[] files, dirs;
            try { files = Directory.GetFiles(dir); dirs = Directory.GetDirectories(dir); }
            catch (Exception) { yield break; }
            foreach (string f in files) yield return f;
            if (depth <= 0) yield break;
            foreach (string d in dirs)
            {
                try { if ((File.GetAttributes(d) & FileAttributes.ReparsePoint) != 0) continue; }
                catch (Exception) { continue; }
                foreach (string f in Walk(d, depth - 1)) yield return f;
            }
        }

        public static SourceSet Scan(string input, PatchData patch, Action<string> status)
        {
            SourceSet s = new SourceSet();
            try { s.DoScan(input, patch, status); }
            catch (Exception) { s.Dispose(); throw; }
            return s;
        }

        void DoScan(string input, PatchData patch, Action<string> status)
        {
            input = Path.GetFullPath(input.Trim().Trim('"'));
            Dictionary<string, List<Item>> cands = new Dictionary<string, List<Item>>();
            HashSet<string> wanted = new HashSet<string>();
            foreach (BaseFile b in patch.Base) wanted.Add(b.Upper);
            foreach (Repair r in patch.Repairs) wanted.Add(r.Name.Substring(r.Name.LastIndexOf('/') + 1).ToUpperInvariant());

            List<string> files = new List<string>();
            if (File.Exists(input))
            {
                if (LooksLikeInstaller(input)) files.Add(input);
                else if (Path.GetFileName(input).Equals(App.GameExe, StringComparison.OrdinalIgnoreCase))
                    input = Path.GetDirectoryName(input);
                else if (Array.IndexOf(new[] { ".rar", ".zip", ".7z" }, Path.GetExtension(input).ToLowerInvariant()) >= 0)
                    throw new SetupError(Path.GetFileName(input) + " is an archive. Extract it first (for example with 7-Zip), " +
                                         "then choose the extracted folder.");
                else
                    throw new SetupError(Path.GetFileName(input) + " is not the game's installer or Bistro.exe.\r\n" + Expected());
            }
            if (Directory.Exists(input)) files.AddRange(Walk(input, 6));
            else if (files.Count == 0) throw new SetupError("Not found: " + input);
            Roots.Add(input);

            foreach (string f in files)
            {
                string up = Path.GetFileName(f).ToUpperInvariant();
                long len;
                try { len = new FileInfo(f).Length; } catch (Exception) { continue; }
                if (up.EndsWith(".EXE") && len >= App.MinInstallerSize && LooksLikeInstaller(f))
                {
                    status("Reading " + Path.GetFileName(f) + " ...");
                    ZipArchive z = new ZipArchive(File.OpenRead(f), ZipArchiveMode.Read);
                    zips.Add(z);
                    installers.Add(f);
                    foreach (ZipArchiveEntry e in z.Entries)
                    {
                        string n = e.FullName.Substring(e.FullName.LastIndexOfAny(new char[] { '/', '\\' }) + 1).ToUpperInvariant();
                        if (wanted.Contains(n))
                            Add(cands, n, new ZipItem { Entry = e, Installer = f, Size = e.Length, Where = Path.GetFileName(f) + " > " + e.FullName });
                    }
                    continue;
                }
                if (wanted.Contains(up))
                {
                    Add(cands, up, new DiskItem { FilePath = f, Size = len, Where = f });
                    if (up == App.GameExe.ToUpperInvariant()) gameFolders.Add(Path.GetDirectoryName(f));
                }
            }
            if (cands.Count == 0)
                throw new SetupError("No files of The Bistro were found in " + input + ".\r\n" + Expected());

            status("Checking the game files ...");
            int bad = 0;
            foreach (BaseFile b in patch.Base)
            {
                List<Item> list;
                if (!cands.TryGetValue(b.Upper, out list)) continue;
                list.Sort(delegate(Item x, Item y) { return (x is ZipItem ? 1 : 0) - (y is ZipItem ? 1 : 0); });
                foreach (Item it in list)
                {
                    if (it.Size != b.Size) continue;
                    if (Util.Sha(it.Read()) == b.Sha) { Found[b.Path] = it; break; }
                }
            }
            foreach (Repair r in patch.Repairs)
            {
                BaseFile b = patch.Find(r.Name);
                List<Item> list;
                if (b == null || Found.ContainsKey(b.Path) || !cands.TryGetValue(b.Upper, out list)) continue;
                foreach (Item it in list)
                {
                    if (it.Size != r.FromSize) continue;
                    byte[] d = it.Read();
                    if (Util.Sha(d) != r.FromSha) continue;
                    try { if (Util.Sha(r.Apply(d)) != b.Sha) continue; }
                    catch (Exception) { continue; }
                    Found[b.Path] = new RepairedItem { From = it, Fix = r, Size = b.Size, Where = it.Where + " (repaired)" };
                    Notes.Add(Util.Local(b.Path) + " in your copy is damaged (a known fault of the hard-disk copy); Setup repairs it.");
                    break;
                }
            }
            List<BaseFile> order = new List<BaseFile>(patch.Base);   // Bistro.exe first: the most telling problem
            order.Sort(delegate(BaseFile x, BaseFile y) { return (x.Upper == "BISTRO.EXE" ? 0 : 1) - (y.Upper == "BISTRO.EXE" ? 0 : 1); });
            foreach (BaseFile b in order)
            {
                if (Found.ContainsKey(b.Path)) continue;
                bad++;
                if (Problems.Count >= 8) continue;
                List<Item> list;
                if (!cands.TryGetValue(b.Upper, out list))
                    Problems.Add(Util.Local(b.Path) + ": missing.");
                else
                {
                    Item it = list[0];
                    Problems.Add(Util.Local(b.Path) + ": found (" + it.Where + "), but it is not the expected file: " +
                                 (it.Size != b.Size ? Util.N(it.Size) + " bytes, expected " + Util.N(b.Size) + " bytes."
                                                    : "same size, different content (SHA-256 should start " + b.Sha.Substring(0, 12) + ")."));
                }
            }
            Complete = bad == 0;
            if (Complete)
            {
                List<string> from = new List<string>();
                foreach (Item it0 in Found.Values)
                {
                    Item it = it0 is RepairedItem ? ((RepairedItem)it0).From : it0;
                    string w;
                    if (it is ZipItem) w = "the installer " + Path.GetFileName(((ZipItem)it).Installer);
                    else
                    {
                        string fp = ((DiskItem)it).FilePath;
                        string g = gameFolders.Find(delegate(string x) { return Util.IsUnder(fp, x); });
                        w = "the game folder " + (g ?? Path.GetDirectoryName(fp));
                    }
                    if (!from.Contains(w)) from.Add(w);
                }
                Summary = "All " + Util.N(patch.Base.Count) + " game files found and verified" +
                          (from.Count > 0 ? " (from " + string.Join(" and ", from.ToArray()) + ")." : ".");
            }
            else
            {
                Summary = Util.N(bad) + " of " + Util.N(patch.Base.Count) + " game files are missing or don't match the " +
                          "Taiwanese Gold release" + (bad > Problems.Count ? " (first " + Problems.Count + " listed)" : "") + ".";
                FileOp exe;
                BaseFile be = patch.Find(App.GameExe);
                if (be != null && !Found.ContainsKey(be.Path) && cands.ContainsKey(be.Upper))
                {
                    patch.Files.TryGetValue(be.Path, out exe);
                    foreach (Item it in cands[be.Upper])
                        if (exe != null && it.Size == exe.Size)
                        { Notes.Add("This looks like a folder where the English edition is already installed; pick your original copy instead."); break; }
                    if (Notes.Count == 0)
                        Notes.Add("Bistro.exe must be the unmodified Gold Version 1.0 (" + Util.N(be.Size) + " bytes). If you applied another patch to it, point Setup at the installer EXE instead.");
                }
            }
        }

        static void Add(Dictionary<string, List<Item>> d, string k, Item it)
        {
            List<Item> l;
            if (!d.TryGetValue(k, out l)) d[k] = l = new List<Item>();
            l.Add(it);
        }

        public static string Expected()
        {
            return "Expected: the Taiwanese Gold release (Wayi, Bistro.exe Version 1.0): its Wise installer EXE " +
                   "(about 20.5 MB), the installed / hard-disk game folder, or the folder you extracted the download into.";
        }

        // Look for a copy in the usual places (next to Setup, Downloads, Desktop, Documents). Returns a path or null.
        public static string AutoDetect()
        {
            List<string> roots = new List<string>();
            try { roots.Add(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location)); } catch (Exception) { }
            string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            roots.Add(Path.Combine(home, "Downloads"));
            roots.Add(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory));
            roots.Add(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments));
            Stopwatch sw = Stopwatch.StartNew();
            string folderHit = null;
            foreach (string r in roots)
            {
                if (string.IsNullOrEmpty(r) || !Directory.Exists(r)) continue;
                foreach (string f in Walk(r, 3))
                {
                    if (sw.ElapsedMilliseconds > 8000) return folderHit;
                    string n = Path.GetFileName(f);
                    if (!n.EndsWith(".exe", StringComparison.OrdinalIgnoreCase)) continue;
                    long len;
                    try { len = new FileInfo(f).Length; } catch (Exception) { continue; }
                    if (len >= App.MinInstallerSize && LooksLikeInstaller(f))
                        return Path.GetDirectoryName(f);     // the folder: also uses a hard-disk copy next to it
                    if (folderHit == null && n.Equals(App.GameExe, StringComparison.OrdinalIgnoreCase) && len == 1044992)
                        folderHit = Path.GetDirectoryName(f);
                }
            }
            return folderHit;
        }
    }

    // ---------------------------------------------------------------- install / uninstall
    public class Options
    {
        public bool StartMenu = true, Desktop = true, KeepMovie;
    }

    public static class Installer
    {
        public static string CheckTarget(string target, SourceSet src)
        {
            string hint = " Choose another folder, for example " + App.SuggestedTarget + ".";
            if (string.IsNullOrWhiteSpace(target)) return "Choose a folder to install to.";
            string full;
            try
            {
                if (!Path.IsPathRooted(target) || target.StartsWith(@"\\")) return "Choose a folder on a local drive, for example " + App.SuggestedTarget + ".";
                full = Path.GetFullPath(target.Trim()).TrimEnd('\\');
            }
            catch (Exception) { return "This is not a valid folder path." + hint; }
            Encoding ansi = Encoding.Default;
            byte[] ab = ansi.GetBytes(full);
            if (ansi.GetString(ab) != full)
                return "This folder path contains characters the 1998 game can't read on this PC (code page " +
                       ansi.CodePage + "), for example from your Windows user name." + hint;
            if (ab.Length > App.MaxTargetLength)
                return "This folder path is too long for the 1998 game (" + ab.Length + " characters; at most " +
                       App.MaxTargetLength + ")." + hint;
            if (full.Length <= 3) return "Don't install into the root of a drive." + hint;
            if (src != null)
                foreach (string r in src.Roots)
                {
                    string rd = Directory.Exists(r) ? r : Path.GetDirectoryName(r);
                    if (Util.IsUnder(full, rd) || Util.IsUnder(rd, full))
                        return "Install into a new folder, outside your original copy of the game (" + rd + ").";
                }
            if (File.Exists(full)) return "A file with this name exists." + hint;
            if (Directory.Exists(full) && Directory.GetFileSystemEntries(full).Length > 0 && !IsOurInstall(full))
                return "This folder is not empty. Choose a new or empty folder.";
            try
            {
                string root = Path.GetPathRoot(full);
                DriveInfo di = new DriveInfo(root);
                if (!di.IsReady) return "Drive " + root + " is not ready.";
                // estimate before the patch is loaded is fine: the game is about 56 MB
                if (di.AvailableFreeSpace < 80L * 1024 * 1024) return "Not enough free space on " + root + " (about 60 MB needed).";
            }
            catch (Exception) { }
            return null;
        }

        public static bool IsOurInstall(string dir)
        {
            string rec = Path.Combine(dir, App.RecordFile);
            try { return File.Exists(rec) && File.ReadAllLines(rec)[0] == App.RecordHeader; }
            catch (Exception) { return false; }
        }

        public static string PreviousInstall()
        {
            using (RegistryKey k = Registry.CurrentUser.OpenSubKey(App.UninstallKey))
            {
                string loc = k == null ? null : k.GetValue("InstallLocation") as string;
                return loc != null && IsOurInstall(loc) ? loc : null;
            }
        }

        // Writes everything; on failure (or cancel) removes what a fresh install wrote. Returns warnings.
        public static List<string> Run(PatchData p, SourceSet src, string target, Options o, Action<string> say,
                                       Action<int> progress, Func<bool> cancelled)
        {
            List<string> warnings = new List<string>();
            string err = CheckTarget(target, src);
            if (err != null) throw new SetupError(err);
            target = Path.GetFullPath(target.Trim()).TrimEnd('\\');
            bool fresh = !IsOurInstall(target);
            List<string> written = new List<string>();
            List<string> createdDirs = new List<string>();
            long done = 0;
            try
            {
                if (!Directory.Exists(target)) { Directory.CreateDirectory(target); createdDirs.Add(target); }
                say("Installing the English edition ...");
                List<string> record = new List<string>();
                foreach (BaseFile b in p.Base)
                {
                    if (cancelled()) throw new SetupError("Setup was cancelled.");
                    Item it;
                    if (!src.Found.TryGetValue(b.Path, out it)) throw new SetupError(Util.Local(b.Path) + ": not in your copy.");
                    byte[] data = it.Read();
                    if (Util.Sha(data) != b.Sha) throw new SetupError(Util.Local(b.Path) + " changed while Setup was running (" + it.Where + ").");
                    FileOp f;
                    if (p.Files.TryGetValue(b.Path, out f))
                    {
                        data = f.Rebuild(data);
                        if (Util.Sha(data) != f.NewSha) throw new SetupError(Util.Local(b.Path) + ": the English file came out wrong.");
                    }
                    Write(target, b.Path, data, written, createdDirs);
                    record.Add(b.Path);
                    done += data.Length;
                    progress((int)(done * 90 / p.TotalSize));
                }
                foreach (FileOp f in p.Files.Values)
                {
                    if (f.OrigSha != null) continue;
                    byte[] data = f.Rebuild(null);
                    if (Util.Sha(data) != f.NewSha) throw new SetupError(f.Name + ": the English file came out wrong.");
                    Write(target, f.Name, data, written, createdDirs);
                    record.Add(f.Name);
                }

                bool movieConverted = false;
                IMovieConverter conv = o.KeepMovie ? null : MovieHook.Create();
                if (conv != null && p.Find(MovieHook.MoviePath) != null)
                {
                    say("Converting the ending movie ...");
                    string mv = Path.Combine(target, Util.Local(MovieHook.MoviePath)), tmp = mv + ".new";
                    try
                    {
                        if (File.Exists(tmp)) File.Delete(tmp);
                        conv.Convert(mv, tmp, delegate(int pc) { progress(90 + Math.Max(0, Math.Min(100, pc)) * 7 / 100); });
                        File.Copy(tmp, mv, true);
                        File.Delete(tmp);
                        movieConverted = true;
                    }
                    catch (Exception ex)
                    {
                        try { if (File.Exists(tmp)) File.Delete(tmp); } catch (Exception) { }
                        warnings.Add("The ending movie could not be converted (" + ex.Message + "); the original file was installed.");
                    }
                }

                say("Checking the installed files ...");
                foreach (BaseFile b in p.Base)
                {
                    if (movieConverted && string.Equals(b.Path, MovieHook.MoviePath, StringComparison.OrdinalIgnoreCase)) continue;
                    FileOp f;
                    string want = p.Files.TryGetValue(b.Path, out f) ? f.NewSha : b.Sha;
                    if (Util.Sha(File.ReadAllBytes(Path.Combine(target, Util.Local(b.Path)))) != want)
                        throw new SetupError(Util.Local(b.Path) + ": the installed file does not match.");
                }
                progress(98);

                say("Creating the uninstaller and shortcuts ...");
                string self = Assembly.GetExecutingAssembly().Location;
                string un = Path.Combine(target, App.UninstallExe);
                if (!string.Equals(Path.GetFullPath(self), un, StringComparison.OrdinalIgnoreCase))
                {
                    if (File.Exists(un)) File.SetAttributes(un, FileAttributes.Normal);
                    File.Copy(self, un, true);
                    written.Add(un);
                }
                List<string> lines = new List<string>();
                lines.Add(App.RecordHeader);
                lines.Add("version=" + App.Version);
                foreach (string r in record) lines.Add("file=" + r);
                string recPath = Path.Combine(target, App.RecordFile);
                File.WriteAllLines(recPath, lines.ToArray(), Encoding.UTF8);
                written.Add(recPath);

                GameRegistry();
                string exe = Path.Combine(target, App.GameExe);
                if (o.StartMenu) Shortcuts.Create(StartMenuLink(), exe, target);
                else Shortcuts.Delete(StartMenuLink());
                string manual = Path.Combine(target, App.Manual);
                if (o.StartMenu && File.Exists(manual))
                    Shortcuts.Create(ManualLink(), manual, target, "The Bistro - English Edition: player's manual", null);
                else Shortcuts.Delete(ManualLink());
                if (o.Desktop) Shortcuts.Create(DesktopLink(), exe, target);
                else Shortcuts.Delete(DesktopLink());
                RegisterUninstall(target, p.TotalSize);
                progress(100);
                say("Done.");
                return warnings;
            }
            catch (Exception)
            {
                if (fresh)
                {
                    foreach (string w in written) try { File.SetAttributes(w, FileAttributes.Normal); File.Delete(w); } catch (Exception) { }
                    RemoveEmptyDirs(target);
                }
                throw;
            }
        }

        static void Write(string target, string rel, byte[] data, List<string> written, List<string> dirs)
        {
            string dst = Path.Combine(target, Util.Local(rel));
            string d = Path.GetDirectoryName(dst);
            if (!Directory.Exists(d)) { Directory.CreateDirectory(d); dirs.Add(d); }
            if (File.Exists(dst)) File.SetAttributes(dst, FileAttributes.Normal);
            try { File.WriteAllBytes(dst, data); }
            catch (IOException ex) { throw new SetupError(Util.Local(rel) + ": can't write (" + ex.Message.TrimEnd('.') + "). Is the game running?"); }
            written.Add(dst);
        }

        public static string StartMenuLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), App.ShortcutName);
        }

        public static string ManualLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), App.ManualShortcutName);
        }

        public static string DesktopLink()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), App.ShortcutName);
        }

        // The game's own settings. Without "time" it crashes at the first month-end; "Directory" caches its data
        // folders on first run and would keep pointing at an older install.
        public static void GameRegistry()
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(App.GameKey + @"\time"))
            {
                k.SetValue("date", 7, RegistryValueKind.DWord);
                string[] t = { "070000 112959 30", "113000 135959 180", "140000 182959 40", "183000 215959 120",
                               "220000 235959 10", "000000 065959 1" };
                for (int i = 0; i < t.Length; i++) k.SetValue("time" + (i + 1), t[i], RegistryValueKind.String);
            }
            Registry.CurrentUser.DeleteSubKeyTree(App.GameKey + @"\Directory", false);
        }

        static void RegisterUninstall(string target, long size)
        {
            using (RegistryKey k = Registry.CurrentUser.CreateSubKey(App.UninstallKey))
            {
                string un = Path.Combine(target, App.UninstallExe);
                k.SetValue("DisplayName", App.Product);
                k.SetValue("DisplayVersion", App.Version);
                k.SetValue("Publisher", "The Bistro English fan translation");
                k.SetValue("InstallLocation", target);
                k.SetValue("DisplayIcon", Path.Combine(target, App.GameExe) + ",0");
                k.SetValue("UninstallString", "\"" + un + "\" /uninstall");
                k.SetValue("QuietUninstallString", "\"" + un + "\" /uninstall /quiet");
                k.SetValue("InstallDate", DateTime.Now.ToString("yyyyMMdd"));
                k.SetValue("EstimatedSize", (int)(size / 1024 + 600), RegistryValueKind.DWord);
                k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
            }
        }

        public static void RemoveEmptyDirs(string dir)
        {
            if (!Directory.Exists(dir)) return;
            foreach (string d in Directory.GetDirectories(dir)) RemoveEmptyDirs(d);
            try { if (Directory.GetFileSystemEntries(dir).Length == 0) Directory.Delete(dir); } catch (Exception) { }
        }

        // Removes our files, shortcuts, registry entries. Files the player made (saves) are kept. Returns a message.
        public static string Uninstall(string dir, Action<string> say)
        {
            dir = Path.GetFullPath(dir).TrimEnd('\\');
            if (!IsOurInstall(dir)) throw new SetupError(dir + " is not an install of " + App.Product + ".");
            string[] lines = File.ReadAllLines(Path.Combine(dir, App.RecordFile));
            List<string> files = new List<string>();
            foreach (string l in lines) if (l.StartsWith("file=")) files.Add(l.Substring(5));
            say("Removing the game files ...");
            foreach (string rel in files)
            {
                string f = Path.Combine(dir, Util.Local(rel));
                if (!Util.IsUnder(f, dir) || !File.Exists(f)) continue;
                try { File.SetAttributes(f, FileAttributes.Normal); File.Delete(f); }
                catch (IOException ex) { throw new SetupError("Can't remove " + Util.Local(rel) + " (" + ex.Message + "). Close the game and try again."); }
                string mt = f + ".new";
                if (File.Exists(mt)) File.Delete(mt);
            }
            string un = Path.Combine(dir, App.UninstallExe);
            try { if (File.Exists(un)) File.Delete(un); } catch (Exception) { }
            File.Delete(Path.Combine(dir, App.RecordFile));
            RemoveEmptyDirs(dir);
            Shortcuts.Delete(StartMenuLink());
            Shortcuts.Delete(ManualLink());
            Shortcuts.Delete(DesktopLink());
            Registry.CurrentUser.DeleteSubKeyTree(App.GameKey, false);
            bool empty;
            using (RegistryKey psd = Registry.CurrentUser.OpenSubKey(App.PsdKey))
                empty = psd != null && psd.SubKeyCount == 0 && psd.ValueCount == 0;
            if (empty) Registry.CurrentUser.DeleteSubKey(App.PsdKey, false);
            Registry.CurrentUser.DeleteSubKeyTree(App.UninstallKey, false);
            if (Directory.Exists(dir))
                return App.Product + " was removed. Files you created (such as saved games) were kept in " + dir + ".";
            return App.Product + " was removed.";
        }
    }

    // ---------------------------------------------------------------- shortcuts (IShellLinkW)
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    class ShellLinkCo { }

    [ComImport, InterfaceType(ComInterfaceType.InterfaceIsIUnknown), Guid("000214F9-0000-0000-C000-000000000046")]
    interface IShellLinkW
    {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder f, int cch, IntPtr fd, int flags);
        void GetIDList(out IntPtr pidl);
        void SetIDList(IntPtr pidl);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetHotkey(out short k);
        void SetHotkey(short k);
        void GetShowCmd(out int c);
        void SetShowCmd(int c);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int cch, out int i);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, int r);
        void Resolve(IntPtr hwnd, int flags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
    }

    public static class Shortcuts
    {
        public static void Create(string lnk, string exe, string workDir)
        {
            Create(lnk, exe, workDir, "Play The Bistro in English", exe);
        }

        // icon == null: the target's own icon (for a document, the icon of the program that opens it).
        public static void Create(string lnk, string target, string workDir, string description, string icon)
        {
            IShellLinkW l = (IShellLinkW)new ShellLinkCo();
            l.SetPath(target);
            l.SetWorkingDirectory(workDir);
            l.SetDescription(description);
            if (icon != null) l.SetIconLocation(icon, 0);
            Directory.CreateDirectory(Path.GetDirectoryName(lnk));
            ((System.Runtime.InteropServices.ComTypes.IPersistFile)l).Save(lnk, true);
            Marshal.ReleaseComObject(l);
        }

        public static void Delete(string lnk) { try { if (File.Exists(lnk)) File.Delete(lnk); } catch (Exception) { } }
    }
}
