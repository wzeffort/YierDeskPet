using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

internal sealed class IndexedFile {
    public string path { get; set; }
    public string hash { get; set; }
    public long offset { get; set; }
    public long packed { get; set; }
    public long size { get; set; }
    public int method { get; set; }
}
internal sealed class FileIndex {
    public string archive { get; set; }
    public IndexedFile[] files { get; set; }
}
internal static partial class Launcher {
    static long downloadTotal;
    static byte[] ReadSmall(string url, int limit) {
        using (var response = Open(url))
        using (var src = response.GetResponseStream())
        using (var data = new MemoryStream()) {
            var buffer = new byte[8192];
            int n;
            while ((n = src.Read(buffer, 0, buffer.Length)) > 0) {
                if (data.Length + n > limit) throw new InvalidDataException("更新索引过大。");
                data.Write(buffer, 0, n);
            }
            return data.ToArray();
        }
    }
    static string FileHash(string path) {
        using (var h = SHA256.Create())
        using (var stream = File.OpenRead(path))
            return BitConverter.ToString(h.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }
    static void FetchMember(Release r, IndexedFile f, string output) {
        using (var dest = File.Create(output)) {
            if (f.packed > 0) {
                long last = f.offset + f.packed - 1;
                using (var res = Open("v" + r.version + ".zip", f.offset, last)) {
                    string range = String.Format(CultureInfo.InvariantCulture, "bytes {0}-{1}/{2}", f.offset, last, r.size);
                    if ((int)res.StatusCode != 206 || res.Headers["Content-Range"] != range || res.ContentLength != f.packed)
                        throw new InvalidDataException("文件下载区间无效。");
                    using (var body = res.GetResponseStream())
                    using (Stream input = f.method == 8 ? (Stream)new DeflateStream(body, CompressionMode.Decompress) : body) {
                        var buf = new byte[65536];
                        int n;
                        while ((n = input.Read(buf, 0, buf.Length)) > 0) {
                            if (dest.Length + n > f.size) throw new InvalidDataException("解压长度无效。");
                            dest.Write(buf, 0, n);
                        }
                    }
                }
            }
        }
        if (new FileInfo(output).Length != f.size || FileHash(output) != f.hash)
            throw new InvalidDataException("文件校验失败：" + f.path);
        Interlocked.Add(ref received, f.packed);
    }

    static void AssembleDelta(string old, string expanded, Release r) {
        string prefix = "v" + r.version + ".files";
        var bytes = ReadSmall(prefix + ".json", 2 * 1024 * 1024);
        VerifySignature(bytes, Convert.ToBase64String(ReadSmall(prefix + ".sig", 1024)));
        var index = new JavaScriptSerializer().Deserialize<FileIndex>(Encoding.UTF8.GetString(bytes));
        if (index.archive != r.sha256 || index.files == null || index.files.Length == 0)
            throw new InvalidDataException("更新索引与版本不匹配。");
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var changed = new List<IndexedFile>();
        foreach (var f in index.files) {
            if (f.path == null || !(f.path == Pet || f.path.StartsWith("_internal/", StringComparison.Ordinal))
                || f.path.Split('/').Any(p => p.Length == 0 || p.EndsWith(".") || p.EndsWith(" ") || p.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0)
                || !seen.Add(f.path) || !Regex.IsMatch(f.hash, "^[0-9a-f]{64}$")
                || f.offset < 0 || f.packed < 0 || f.offset > r.size - f.packed || f.size < 0 || (f.method != 0 && f.method != 8))
                throw new InvalidDataException("更新文件条目无效。");
            string src = Path.Combine(old, f.path), dst = Path.Combine(expanded, f.path);
            Directory.CreateDirectory(Path.GetDirectoryName(dst));
            if (File.Exists(src) && new FileInfo(src).Length == f.size) {
                File.Copy(src, dst);
                if (FileHash(dst) == f.hash) continue;
            }
            changed.Add(f);
        }
        Interlocked.Exchange(ref downloadTotal, changed.Sum(f => f.packed));
        Parallel.ForEach(changed, new ParallelOptions { MaxDegreeOfParallelism = 6 },
            f => FetchMember(r, f, Path.Combine(expanded, f.path)));
    }
}
