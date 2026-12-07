using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal sealed class Release {
    public int version { get; set; }
    public long size { get; set; }
    public string sha256 { get; set; }
    public string signature { get; set; }
}

internal static partial class Launcher {
    const string BaseUrl = "https://sportmaxshop.oilu.cn/static/deskpet/";
    const string Pet = "YierDeskPet.exe";
    const string Title = "一二桌宠";
    static readonly string Root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "YierDeskPet", "releases");

    static HttpWebResponse Open(string file, long start = -1, long end = -1) {
        var req = (HttpWebRequest)WebRequest.Create(BaseUrl + file);
        if (start >= 0) req.AddRange(start, end);
        req.AllowAutoRedirect = false;
        req.Timeout = req.ReadWriteTimeout = 30000;
        req.CachePolicy = new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        return (HttpWebResponse)req.GetResponse();
    }

    static Release Latest() {
        using (var response = Open("latest.json"))
            return ReadRelease(response.GetResponseStream());
    }

    static Release ReadRelease(Stream stream) {
        using (var reader = new StreamReader(stream)) {
            var r = new JavaScriptSerializer().Deserialize<Release>(reader.ReadToEnd());
            if (r.version < 1 || r.size <= 0 || r.size > 536870912 || r.sha256 == null || r.sha256.Length != 64)
                throw new InvalidDataException("版本清单无效。");
            string signed = String.Format(CultureInfo.InvariantCulture, "{0}:{1}:{2}", r.version, r.size, r.sha256);
            VerifySignature(Encoding.ASCII.GetBytes(signed), r.signature);
            return r;
        }
    }

    static void VerifySignature(byte[] data, string signature) {
        using (var key = new RSACryptoServiceProvider())
        using (var pub = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("public.xml"))) {
            key.PersistKeyInCsp = false;
            key.FromXmlString(pub.ReadToEnd());
            if (!key.VerifyData(data, "SHA256", Convert.FromBase64String(signature)))
                throw new InvalidDataException("版本签名无效。");
        }
    }

    static string Folder(string root, int v) { return Path.Combine(root, v.ToString(CultureInfo.InvariantCulture)); }
    static int Installed(string root) {
        Directory.CreateDirectory(root);
        return Directory.GetDirectories(root).Select(p => { int n; return Int32.TryParse(Path.GetFileName(p), out n) && File.Exists(Path.Combine(p, Pet)) ? n : 0; }).DefaultIfEmpty(0).Max();
    }
    static long received;
    static void FetchArchive(string path, Release r) {
        const long block = 524288;
        using (var init = File.Create(path)) init.SetLength(r.size);
        Interlocked.Exchange(ref received, 0);
        Parallel.For(0, (int)((r.size + block - 1) / block), new ParallelOptions { MaxDegreeOfParallelism = 8 }, i => {
            long first = block * i, last = Math.Min(first + block, r.size) - 1;
            long position = first;
            for (int attempt = 0; position <= last; attempt++) {
                try {
                    using (var res = Open("v" + r.version + ".zip", position, last)) {
                        string range = String.Format(CultureInfo.InvariantCulture, "bytes {0}-{1}/{2}", position, last, r.size);
                        if (res.StatusCode != HttpStatusCode.PartialContent || res.Headers["Content-Range"] != range)
                            throw new InvalidDataException("更新服务器返回了错误的下载区间。");
                        using (var src = res.GetResponseStream())
                        using (var dest = new FileStream(path, FileMode.Open, FileAccess.Write, FileShare.ReadWrite)) {
                            dest.Position = position;
                            byte[] buf = new byte[32768];
                            while (position <= last) {
                                int n = src.Read(buf, 0, (int)Math.Min(buf.Length, last - position + 1));
                                if (n == 0) throw new EndOfStreamException("下载中断。");
                                dest.Write(buf, 0, n);
                                position += n;
                                Interlocked.Add(ref received, n);
                            }
                        }
                    }
                } catch (WebException) { if (attempt >= 2) throw; }
                  catch (IOException) { if (attempt >= 2) throw; }
            }
        });
    }
    static void Install(string root, Release r, Stream bundled = null) {
        string temp = Path.Combine(root, ".stage-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(temp);
        try {
            string expanded = Path.Combine(temp, "app");
            int previous = Installed(root);
            if (bundled == null && previous > 0 && previous < r.version) {
                AssembleDelta(Folder(root, previous), expanded, r);
            } else {
                string zip = Path.Combine(temp, "release.zip");
                if (bundled == null) FetchArchive(zip, r);
                else {
                    using (var target = File.Create(zip)) bundled.CopyTo(target);
                    Interlocked.Exchange(ref received, r.size);
                }
                using (var hash = SHA256.Create())
                using (var file = File.OpenRead(zip)) {
                    string actual = BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "").ToLowerInvariant();
                    if (actual != r.sha256) throw new InvalidDataException("更新包校验失败。");
                }
                ZipFile.ExtractToDirectory(zip, expanded);
            }
            if (!File.Exists(Path.Combine(expanded, Pet)) || !Directory.Exists(Path.Combine(expanded, "_internal")))
                throw new InvalidDataException("更新包缺少桌宠程序。");
            Directory.Move(expanded, Folder(root, r.version));
        } finally { if (Directory.Exists(temp)) Directory.Delete(temp, true); }
    }

    static Process StartPet(int version) {
        string folder = Folder(Root, version);
        return Process.Start(new ProcessStartInfo(Path.Combine(folder, Pet)) { WorkingDirectory = folder });
    }

    static void Download(string root, Release next, Stream bundled = null) {
        using (var dialog = new Form { Text = Title, Width = 380, Height = 115, ControlBox = false, StartPosition = FormStartPosition.CenterScreen }) {
            var status = new Label { Dock = DockStyle.Fill, TextAlign = System.Drawing.ContentAlignment.MiddleCenter };
            var bar = new ProgressBar { Dock = DockStyle.Bottom };
            dialog.Controls.Add(status);
            dialog.Controls.Add(bar);
            Interlocked.Exchange(ref received, 0);
            Interlocked.Exchange(ref downloadTotal, bundled == null && Installed(root) > 0 ? -1 : next.size);
            using (var timer = new System.Windows.Forms.Timer { Interval = 200 }) {
                timer.Tick += delegate {
                    long done = Interlocked.Read(ref received);
                    long total = Interlocked.Read(ref downloadTotal);
                    bar.Value = total > 0 ? Math.Min(100, (int)(100 * done / total)) : 0;
                    status.Text = total < 0 ? "正在比对本地文件…" : bundled != null || done >= total ? "正在校验并解压…" : String.Format("正在下载 v{0}：{1:F1} / {2:F1} MiB", next.version, done / 1048576.0, total / 1048576.0);
                };
                timer.Start();
                Exception failure = null;
                dialog.Shown += async delegate {
                    try { await Task.Run(() => Install(root, next, bundled)); }
                    catch (Exception e) { failure = e; }
                    finally { dialog.Close(); }
                };
                dialog.ShowDialog();
                if (failure != null) throw failure.GetBaseException();
            }
        }
    }

#if OFFLINE
    static int InstallBundle(string root, int version, bool showProgress) {
        var assembly = Assembly.GetExecutingAssembly();
        var release = ReadRelease(assembly.GetManifestResourceStream("seed.json"));
        if (version >= release.version) return version;
        using (var archive = assembly.GetManifestResourceStream("seed.zip")) {
            if (archive.Length != release.size) throw new InvalidDataException("首装包长度异常。");
            if (showProgress) Download(root, release, archive);
            else Install(root, release, archive);
        }
        return release.version;
    }
#endif

    static void StopForUpdate(Process pet) {
        if (pet.HasExited) return;
        using (var signal = EventWaitHandle.OpenExisting(@"Local\YierDeskPet.Update." + pet.Id,
                System.Security.AccessControl.EventWaitHandleRights.Modify)) {
            signal.Set();
        }
        if (!pet.WaitForExit(15000)) throw new TimeoutException("桌宠仍在退出，未重复启动。");
    }

    static bool UpdatePet(int current, Release next, Process pet) {
        bool acquired;
        using (var gate = new Mutex(true, @"Local\YierDeskPet.UpdateGate", out acquired)) {
            if (!acquired) return false;
            try {
                if (pet.HasExited || next.version <= current) return false;
                bool installed = Installed(Root) >= next.version;
                string question = installed ? "新版已安装，现在重启桌宠吗？" :
                    "发现新版 v" + next.version + "，现在更新吗？安装成功后将自动重启桌宠。";
                if (MessageBox.Show(question, Title, MessageBoxButtons.YesNo) != DialogResult.Yes) return false;
                if (!installed) Download(Root, next);
                if (Installed(Root) < next.version) throw new IOException("未找到已安装的新版本。");
                if (pet.HasExited) return false;
                StopForUpdate(pet);
                return true;
            } finally { gate.ReleaseMutex(); }
        }
    }

    static void ResumeLauncher() {
        using (var mutex = new Mutex(false, @"Local\YierDeskPet.ReleaseLauncher")) {
            bool owner;
            try { owner = mutex.WaitOne(15000); }
            catch (AbandonedMutexException) { owner = true; }
            if (!owner) throw new TimeoutException("旧启动器未退出，请稍后打开桌宠。");
            try { Run(); }
            finally { mutex.ReleaseMutex(); }
        }
    }

    static void Run() {
        int version = Installed(Root);
#if OFFLINE
        version = InstallBundle(Root, version, true);
#endif
        if (version == 0) {
            var next = Latest();
            if (MessageBox.Show("下载并启动一二桌宠 v" + next.version + "？如已打开旧版，请先从托盘退出。", Title, MessageBoxButtons.OKCancel) != DialogResult.OK) return;
            Download(Root, next);
            version = next.version;
        }
        var pet = StartPet(version);
        try {
            while (!pet.WaitForExit(3000)) {
                Release next = null;
                try { next = Latest(); } catch (Exception) { /* Offline or invalid manifest: keep the installed pet running. */ }
                if (pet.HasExited) break;
                if (next != null && next.version > version) {
                    try {
                        if (UpdatePet(version, next, pet)) {
                            version = Installed(Root);
                            var replacement = StartPet(version);
                            pet.Dispose();
                            pet = replacement;
                        }
                    } catch (Exception e) { MessageBox.Show(e.Message, "更新未完成"); }
                }
                if (pet.WaitForExit(10 * 60 * 1000)) break;
            }
        } finally { pet.Dispose(); }
    }

    [STAThread]
    static int Main(string[] args) {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        ServicePointManager.DefaultConnectionLimit = 8;
        Application.EnableVisualStyles();
        try {
#if OFFLINE
            if (args.Length == 2 && args[0] == "--verify-bundle") {
                string testRoot = Path.GetFullPath(args[1]);
                if (Directory.Exists(testRoot)) throw new IOException("验证目录已存在。");
                Directory.CreateDirectory(testRoot);
                int v = InstallBundle(testRoot, 0, false);
                return Installed(testRoot) == v ? 0 : 1;
            }
#endif
            if (args.Length == 2 && args[0] == "--verify-release") {
                string root = Path.GetFullPath(args[1]);
                if (Directory.Exists(root)) throw new IOException("验证目录已存在。");
                Directory.CreateDirectory(root);
                var r = Latest();
                Install(root, r);
                return Installed(root) == r.version ? 0 : 1;
            }
            if (args.Length == 3 && args[0] == "--manual") {
                int current = Int32.Parse(args[1]);
                var next = Latest();
                if (next.version <= current) MessageBox.Show("当前已是最新版 v" + current, Title);
                else {
                    using (var pet = Process.GetProcessById(Int32.Parse(args[2]))) {
                        if (UpdatePet(current, next, pet)) ResumeLauncher();
                    }
                }
                return 0;
            }
            if (args.Length > 0) return 2;
            bool owner;
            using (var mutex = new Mutex(true, "Local\\YierDeskPet.ReleaseLauncher", out owner)) {
                if (owner) Run();
                else { int v = Installed(Root); if (v > 0) StartPet(v).Dispose(); }
            }
            return 0;
        } catch (Exception e) {
            if (args.Length == 0 || args[0] == "--manual") MessageBox.Show(e.Message, Title);
            else Console.Error.WriteLine(e);
            return 1;
        }
    }
}
