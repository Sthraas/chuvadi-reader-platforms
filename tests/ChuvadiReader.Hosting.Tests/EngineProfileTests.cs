using Chuvadi.Pdf.Authoring;
using Chuvadi.Pdf.Graphics;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>W-13 (D-247 (a)): each host registers its engine's limits and start time with its engine host. The desktop
/// starts its engine soon after the first screen under D-219's limits; the portal starts it with the first document,
/// 768 MB heap under a 1 GB cap.</summary>
[Collection("Engine")]
public class EngineProfileTests
{
    private sealed class Owner : IPageImageOwner
    {
        public string Current => "test";
    }

    [Fact]
    public void The_profiles_are_the_decided_numbers()
    {
        Assert.Equal(new EngineStart(1L << 30, 3L << 29), EngineProfile.Desktop.Limits);   // D-219
        Assert.Equal(EngineStartsWhen.SoonAfterFirstScreen, EngineProfile.Desktop.Starts);
        Assert.Equal(new EngineStart(768L * 1024 * 1024, 1L << 30), EngineProfile.Portal.Limits);   // W-13
        Assert.Equal(EngineStartsWhen.FirstDocument, EngineProfile.Portal.Starts);
        Assert.Equal(EngineProfile.Desktop, new Counting(EngineProfile.Desktop).Default);   // a host that says nothing gets the desktop's
        Assert.Equal(EngineProfile.Desktop.Limits, EngineLimits.Desktop);
    }

    [Fact]
    public async Task The_desktop_starts_its_engine_soon_after_the_first_screen()
    {
        var host = new Counting(EngineProfile.Desktop);
        using var reader = new EnginePdfReader(host, new PageImages(), new Owner());
        var until = DateTime.UtcNow.AddSeconds(10);
        while (host.Starts.Count == 0 && DateTime.UtcNow < until) await Task.Delay(50);
        Assert.Equal([EngineProfile.Desktop.Limits], host.Starts);
    }

    [Fact]
    public async Task The_portal_starts_no_engine_until_the_first_document()
    {
        var host = new Counting(EngineProfile.Portal);
        using var reader = new EnginePdfReader(host, new PageImages(), new Owner());
        await Task.Delay(TimeSpan.FromSeconds(3));   // the desktop's would have started after about 1 s
        Assert.Empty(host.Starts);
    }

    [Fact]
    public async Task A_portal_engine_runs_under_the_portal_limits_from_its_first_document()
    {
        var mark = Guid.NewGuid().ToString("N");
        var host = new ProcessParseEngineHost(EngineFolder()) { Profile = EngineProfile.Portal };
        Assert.True(host.HasEngine, "The engine program wasn't built beside the tests: " + EngineFolder());
        host.Environment["CHVD_TEST_MARK"] = mark;
        using var reader = new EnginePdfReader(host, new PageImages(), new Owner());
        await Task.Delay(TimeSpan.FromSeconds(2));
        if (OperatingSystem.IsLinux()) Assert.Null(EngineOf(mark));   // nothing yet (only Linux can tell this engine from the other tests' beside it)

        using var session = await reader.OpenAsync(Pdf(), "p.pdf");
        Assert.Equal(1, session.Document.PageCount);
        if (OperatingSystem.IsLinux())
        {
            var pid = EngineOf(mark);
            Assert.NotNull(pid);
            var environ = File.ReadAllText($"/proc/{pid}/environ").Split('\0');
            Assert.Contains("DOTNET_GCHeapHardLimit=" + (768L << 20).ToString("x"), environ);
            var limits = File.ReadAllLines($"/proc/{pid}/limits").Single(l => l.StartsWith("Max data size", StringComparison.Ordinal));
            Assert.Contains((1L << 30).ToString(System.Globalization.CultureInfo.InvariantCulture), limits);   // E-1's RLIMIT_DATA at the portal's cap
        }
    }

    private static int? EngineOf(string mark) =>
        System.Diagnostics.Process.GetProcessesByName("ChuvadiReader.Engine")
            .Where(p =>
            {
                try { return File.ReadAllText($"/proc/{p.Id}/environ").Split('\0').Contains("CHVD_TEST_MARK=" + mark); }
                catch { return false; }
            })
            .Select(p => (int?)p.Id).FirstOrDefault();

    private static string EngineFolder()
    {
        var here = AppContext.BaseDirectory;
        var config = new DirectoryInfo(here).Parent!.Name;
        var root = Path.GetFullPath(Path.Combine(here, "..", "..", "..", "..", ".."));
        return Path.Combine(root, "src", "ChuvadiReader.Engine", "bin", config, "net10.0");
    }

    private static string Pdf()
    {
        var b = PdfDocumentBuilder.Create();
        b.AddPage(new PageSize(300, 300)).DrawText("Portal 1", 20, 150, "Helvetica-Bold", 24, Color.FromHex("#000000"));
        var path = Path.Combine(Path.GetTempPath(), "chvd-profile-" + Guid.NewGuid().ToString("N") + ".pdf");
        File.WriteAllBytes(path, b.ToByteArray());
        return path;
    }

    /// <summary>Records each start; its engine never answers (these tests only look at when it starts).</summary>
    private sealed class Counting(EngineProfile profile) : IParseEngineHost
    {
        public List<EngineStart> Starts { get; } = [];

        public EngineProfile Default => ((IParseEngineHost)new Plain()).Profile;

        public bool HasEngine => true;

        public EngineProfile Profile => profile;

        public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default)
        {
            lock (Starts) Starts.Add(start);
            return Task.FromResult<IEngineProcess>(new Silent());
        }
    }

    private sealed class Plain : IParseEngineHost
    {
        public bool HasEngine => true;

        public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default) => throw new NotSupportedException();
    }

    private sealed class Silent : IEngineProcess
    {
        private readonly TaskCompletionSource _exited = new();

        public Stream Input { get; } = Stream.Null;

        public Stream Output { get; } = new MemoryStream();

        public TextReader Errors { get; } = new StringReader("");

        public Task Exited => _exited.Task;

        public void Kill() => _exited.TrySetResult();

        public void Dispose() => _exited.TrySetResult();
    }
}
