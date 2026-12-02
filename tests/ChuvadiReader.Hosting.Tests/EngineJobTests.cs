using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.IO;
using Chuvadi.Pdf.Primitives;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Engine step 3, piece 2 (D-202 A2): writing jobs run in a short-lived engine of their own; their output is
/// the app's own, locks are kept, what the job learned comes back, and refusals are the same exceptions.</summary>
[Collection("PdfPasswords")]
public class EngineJobTests : IDisposable
{
    public EngineJobTests()
    {
        PdfPasswords.ForgetAll();
        NewFileLock.ResetForTests();
    }

    public void Dispose()
    {
        PdfPasswords.ForgetAll();
        NewFileLock.ResetForTests();
    }

    private static string Root() => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "..", ".."));

    private static string Rich => Path.Combine(Root(), "tools", "PixelProof", "fixtures", "rich.pdf");

    private static ProcessParseEngineHost Host()
    {
        var config = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Name;
        return new ProcessParseEngineHost(Path.Combine(Root(), "src", "ChuvadiReader.Engine", "bin", config, "net10.0"));
    }

    private sealed class Store : IAppStorage
    {
        private readonly Dictionary<string, string> _v = new();
        public Task<string?> GetAsync(string key, CancellationToken ct = default) => Task.FromResult(_v.TryGetValue(key, out var x) ? x : null);
        public Task SetAsync(string key, string value, CancellationToken ct = default) { _v[key] = value; return Task.CompletedTask; }
    }

    private static string Temp(string ext = "pdf") => Path.Combine(Path.GetTempPath(), $"chvd-job-{Guid.NewGuid():N}.{ext}");

    private static string Folder() => Directory.CreateTempSubdirectory("chvd-job-").FullName;

    private static string Locked(string user, PdfPermissions perms)
    {
        using var doc = PdfDocument.Open(Rich);
        using var ms = new MemoryStream();
        doc.Save(ms, EncryptionOptions.Aes256(user, "own-" + Guid.NewGuid().ToString("N")).WithPermissions(perms));
        var p = Temp();
        File.WriteAllBytes(p, ms.ToArray());
        return p;
    }

    [Fact]
    public async Task Press_in_its_own_engine_writes_the_apps_own_file()
    {
        var jobs = new EngineJobRunner(Host());
        var a = await new PressService(new SaveFolderService(new Store())).PressAsync(Rich, Folder(), PressOptions.For(PressPreset.Balanced));
        var b = await new PressService(new SaveFolderService(new Store()), jobs: jobs).PressAsync(Rich, Folder(), PressOptions.For(PressPreset.Balanced));
        Assert.Equal(1, jobs.Jobs);
        Assert.Equal(Path.GetFileName(a.OutputPath), Path.GetFileName(b.OutputPath));
        Assert.Equal(File.ReadAllBytes(a.OutputPath), File.ReadAllBytes(b.OutputPath));
        Assert.Equal((a.BeforeBytes, a.AfterBytes, a.ImagesRecompressed, a.StreamsCompressed, a.ObjectsRemoved), (b.BeforeBytes, b.AfterBytes, b.ImagesRecompressed, b.StreamsCompressed, b.ObjectsRemoved));
    }

    [Fact]
    public async Task Flatten_in_its_own_engine_writes_the_apps_own_file()
    {
        var jobs = new EngineJobRunner(Host());
        string a = Temp(), b = Temp();
        await new FlattenService().FlattenToFileAsync(Rich, a);
        await new FlattenService(jobs).FlattenToFileAsync(Rich, b);
        Assert.Equal(1, jobs.Jobs);
        Assert.Equal(File.ReadAllBytes(a), File.ReadAllBytes(b));
    }

    [Fact]
    public async Task Merge_with_a_locked_file_keeps_the_lock_as_in_the_app()
    {
        var src = Locked("open-me", PdfPermissions.All);
        PdfPasswords.Remember(src, "open-me");   // given in the app
        var jobs = new EngineJobRunner(Host());
        var output = Temp();
        await new PdfToolsService(jobs).MergeAsync([src, Rich], output);
        Assert.Equal(1, jobs.Jobs);
        Assert.True(PdfDocument.RequiresPassword(output));
        using (var doc = PdfDocument.Open(output, "open-me")) Assert.Equal(2 * PdfDocument.Open(Rich).PageCount, doc.PageCount);
        Assert.Null(PdfPasswords.Both(output).Open);   // as in the app: only a working copy's passwords are noted
    }

    [Fact]
    public void The_apps_state_crosses_to_a_job_and_what_it_adds_comes_back()
    {
        PdfPasswords.Remember("/x/a.pdf", "pa", "oa");
        var sent = System.Text.Json.JsonSerializer.Serialize(JobState.Capture(), JobJson.Default.JobState);
        PdfPasswords.ForgetAll();
        var state = System.Text.Json.JsonSerializer.Deserialize(sent, JobJson.Default.JobState)!;
        state.Made["/x/copy.pdf"] = new PasswordPair("pc", null);   // as a job writing a working copy adds
        state.Apply();
        Assert.Equal(("pa", "oa"), PdfPasswords.Both("/x/a.pdf"));
        Assert.True(NewFileLock.MadeHere("/x/copy.pdf", out var open, out var owner));
        Assert.Equal(("pc", (string?)null), (open, owner));
    }

    [Fact]
    public async Task Split_and_extract_write_the_same_pages()
    {
        var jobs = new EngineJobRunner(Host());
        var f1 = Folder();
        var f2 = Folder();
        var n1 = await new PdfToolsService().SplitToFolderAsync(Rich, f1);
        var n2 = await new PdfToolsService(jobs).SplitToFolderAsync(Rich, f2);
        Assert.Equal(n1, n2);
        Assert.Equal(Directory.GetFiles(f1).Select(Path.GetFileName).Order(), Directory.GetFiles(f2).Select(Path.GetFileName).Order());
        var o = Temp();
        await new PdfToolsService(jobs).ExtractRangeAsync(Rich, o, 0, 1);
        using var doc = PdfDocument.Open(o);
        Assert.Equal(1, doc.PageCount);
        Assert.Equal(2, jobs.Jobs);
    }

    [Fact]
    public async Task A_refused_job_is_the_same_exception_as_in_the_app()
    {
        var src = Locked("open-me", PdfPermissions.Print);   // assembling forbidden
        PdfPasswords.Remember(src, "open-me");
        var a = await Assert.ThrowsAnyAsync<Exception>(() => new PdfToolsService().ExtractRangeAsync(src, Temp(), 0, 1));
        var b = await Assert.ThrowsAnyAsync<Exception>(() => new PdfToolsService(new EngineJobRunner(Host())).ExtractRangeAsync(src, Temp(), 0, 1));
        Assert.Equal(a.GetType(), b.GetType());
        Assert.Equal(a.Message, b.Message);
    }

    [Fact]
    public void A_lock_crosses_and_comes_back_the_same()
    {
        var l = new SaveLock("u", EncryptionOptions.Aes256("u", "o").WithPermissions(PdfPermissions.Print | PdfPermissions.CopyContents).WithEncryptMetadata(false), NewOwnerPassword: true)
        {
            User = "u", Owner = "o", Flags = PdfPermissions.Print | PdfPermissions.CopyContents, Key = "k",
        };
        var back = LockWire.From(l).ToLock();
        Assert.Equal((l.OpenPassword, l.NewOwnerPassword, l.User, l.Owner, l.Flags, l.Key), (back.OpenPassword, back.NewOwnerPassword, back.User, back.Owner, back.Flags, back.Key));
        Assert.Equal((l.Encryption!.Algorithm, l.Encryption.UserPassword, l.Encryption.OwnerPassword, l.Encryption.Permissions, l.Encryption.EncryptMetadata),
                     (back.Encryption!.Algorithm, back.Encryption.UserPassword, back.Encryption.OwnerPassword, back.Encryption.Permissions, back.Encryption.EncryptMetadata));
    }

    private static List<BenchPage> DeskPages(string src) =>
    [
        new() { SourcePath = src, SourceName = "rich.pdf", SourceIndex = 0, OriginalIndex = 1, Rotation = 90 },
        new() { SourcePath = string.Empty, SourceName = string.Empty, SourceIndex = -1, OriginalIndex = -1, IsBlank = true, BackgroundHex = "#FFEEDD" },
        new() { SourcePath = src, SourceName = "rich.pdf", SourceIndex = 0, OriginalIndex = 0, Crop = new CropRect(0.1, 0.1, 0.6, 0.5), CropMode = CropFit.FitPage },
        new() { SourcePath = src, SourceName = "rich.pdf", SourceIndex = 0, OriginalIndex = 1, Margins = new MarginSet(10, 20, 30, 40) },
    ];

    [Fact]
    public async Task Arrange_composes_in_its_own_engine_the_apps_own_bytes()
    {
        var jobs = new EngineJobRunner(Host());
        var a = await new BenchComposer().ComposeAsync(DeskPages(Rich), normalizeSize: "A4");
        var b = await new BenchComposer(null, jobs).ComposeAsync(DeskPages(Rich), normalizeSize: "A4");
        Assert.Equal(1, jobs.Jobs);
        Assert.True(a.Length > 1000);
        Assert.Equal(a, b);
    }

    [Fact]
    public async Task Arrange_writes_a_locked_sources_pages_locked_in_its_own_engine()
    {
        var src = Locked("open-me", PdfPermissions.All);
        PdfPasswords.Remember(src, "open-me");
        var jobs = new EngineJobRunner(Host());
        string a = Temp(), b = Temp();
        await new BenchComposer().ComposeToFileAsync(DeskPages(src), a);
        await new BenchComposer(null, jobs).ComposeToFileAsync(DeskPages(src), b);
        Assert.Equal(1, jobs.Jobs);
        foreach (var f in new[] { a, b })
        {
            Assert.ThrowsAny<Exception>(() => { using var d = PdfDocument.Open(f); _ = d.Pages[0]; });
            using var open = PdfDocument.Open(f, "open-me");
            Assert.Equal(4, open.PageCount);
        }
    }

    [Fact]
    public async Task Combine_N_up_and_booklet_in_their_own_engine_write_the_apps_own_files()
    {
        var jobs = new EngineJobRunner(Host());
        var inApp = new BenchComposer();
        var inJob = new BenchComposer(null, jobs);
        string a = Temp(), b = Temp();
        await inApp.MergeFilesAsync([Rich, Rich], a);
        await inJob.MergeFilesAsync([Rich, Rich], b);
        Assert.Equal(File.ReadAllBytes(a), File.ReadAllBytes(b));
        string c = Temp(), d = Temp();
        await inApp.ImposeNupAsync(Rich, c, 2, 2, 595, 842, 6, 18);
        await inJob.ImposeNupAsync(Rich, d, 2, 2, 595, 842, 6, 18);
        Assert.Equal(File.ReadAllBytes(c), File.ReadAllBytes(d));
        string e = Temp(), f = Temp();
        await inApp.ImposeBookletAsync(Rich, e, 842, 595, 6, 18);
        await inJob.ImposeBookletAsync(Rich, f, 842, 595, 6, 18);
        Assert.Equal(File.ReadAllBytes(e), File.ReadAllBytes(f));
        Assert.Equal(3, jobs.Jobs);
    }

    private static string Pfx(string cn)
    {
        using var key = RSA.Create(2048);
        using var cert = new CertificateRequest($"CN={cn}, O=Chuvadi Test", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1)
            .CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddYears(1));
        var path = Temp("pfx");
        File.WriteAllBytes(path, cert.Export(X509ContentType.Pfx, "pw"));
        return path;
    }

    private static async Task<Exception> Fails(Func<Task> run) => await Assert.ThrowsAnyAsync<Exception>(run);

    [Fact]
    public async Task Password_set_and_removed_in_their_own_engine_as_in_the_app()
    {
        var jobs = new EngineJobRunner(Host());
        var options = new PasswordProtectOptions { OpenPassword = "u", AllowPrint = false, AllowCopy = false };
        string a = Temp(), b = Temp();
        await new PasswordService().ProtectAsync(Rich, a, options);
        await new PasswordService(jobs).ProtectAsync(Rich, b, options);
        foreach (var f in new[] { a, b })
        {
            using var d = PdfDocument.Open(f, "u");
            Assert.Equal(PdfPermissions.All & ~(PdfPermissions.Print | PdfPermissions.PrintHighQuality | PdfPermissions.CopyContents), d.Encryption!.EffectiveFlags);
        }

        string c = Temp(), e = Temp();
        await new PasswordService().RemovePasswordAsync(a, "u", c);
        await new PasswordService(jobs).RemovePasswordAsync(a, "u", e);
        Assert.Equal(File.ReadAllBytes(c), File.ReadAllBytes(e));

        var noChanges = Locked("open-me", PdfPermissions.Print);
        var x = await Fails(() => new PasswordService().RemovePasswordAsync(noChanges, "open-me", Temp()));
        var y = await Fails(() => new PasswordService(jobs).RemovePasswordAsync(noChanges, "open-me", Temp()));
        Assert.Equal((x.GetType(), x.Message), (y.GetType(), y.Message));
        var p = await Fails(() => new PasswordService().RemovePasswordAsync(noChanges, "wrong", Temp()));
        var q = await Fails(() => new PasswordService(jobs).RemovePasswordAsync(noChanges, "wrong", Temp()));
        Assert.IsAssignableFrom<PdfPasswordRequiredException>(p);
        Assert.IsAssignableFrom<PdfPasswordRequiredException>(q);
        Assert.Equal(4, jobs.Jobs);   // set, removed, refused, wrong password
    }

    [Fact]
    public async Task A_wrong_password_in_a_jobs_engine_is_the_librarys_own_exception()
    {
        var src = Locked("open-me", PdfPermissions.All);   // no password given in the app
        var a = await Fails(() => new PdfToolsService().MergeAsync([src, Rich], Temp()));
        var b = await Fails(() => new PdfToolsService(new EngineJobRunner(Host())).MergeAsync([src, Rich], Temp()));
        Assert.IsAssignableFrom<PdfPasswordRequiredException>(a);
        Assert.IsAssignableFrom<PdfPasswordRequiredException>(b);
    }

    [Fact]
    public async Task Export_in_its_own_engine_writes_the_apps_own_pictures()
    {
        var jobs = new EngineJobRunner(Host());
        string a = Folder(), b = Folder();
        var n = await new ExportService().ExportAsync(Rich, a, ExportFormat.Png, allPages: true, 0, 72);
        var m = await new ExportService(jobs).ExportAsync(Rich, b, ExportFormat.Png, allPages: true, 0, 72);
        Assert.Equal(n, m);
        Assert.Equal(1, jobs.Jobs);
        var fa = Directory.GetFiles(a).OrderBy(f => f, StringComparer.Ordinal).ToArray();
        var fb = Directory.GetFiles(b).OrderBy(f => f, StringComparer.Ordinal).ToArray();
        Assert.Equal(fa.Select(Path.GetFileName), fb.Select(Path.GetFileName));
        for (int i = 0; i < fa.Length; i++) Assert.Equal(File.ReadAllBytes(fa[i]), File.ReadAllBytes(fb[i]));
    }

    [Fact]
    public async Task Redact_in_its_own_engine_writes_the_apps_own_file()
    {
        var jobs = new EngineJobRunner(Host());
        var boxes = new Dictionary<int, IReadOnlyList<NormBox>> { [0] = [new NormBox(0.1, 0.1, 0.3, 0.05)] };
        var patterns = RedactService.BuildPatternRules(["[0-9]{4}"]);
        string a = Temp(), b = Temp();
        await new RedactService().ApplyAsync(Rich, a, boxes, patterns, glyphOnly: false, "#000000", 1.5);
        await new RedactService(jobs).ApplyAsync(Rich, b, boxes, patterns, glyphOnly: false, "#000000", 1.5);
        Assert.Equal(1, jobs.Jobs);
        Assert.Equal(File.ReadAllBytes(a), File.ReadAllBytes(b));
    }

    [Fact]
    public async Task Sign_in_its_own_engine_writes_a_signature_that_verifies_as_the_apps()
    {
        var jobs = new EngineJobRunner(Host());
        var pfx = Pfx("A. Shiva");
        var zone = TimeZoneInfo.CreateCustomTimeZone("test-ist", TimeSpan.FromMinutes(330), "India Standard Time", "India Standard Time");
        var options = new CertificateSignOptions
        {
            Reason = "Approved", Location = "Pune", SigningTime = new DateTimeOffset(2026, 12, 3, 9, 0, 0, TimeSpan.Zero), TimeZone = zone,
            Box = new SignatureBox(0, SignatureBox.DefaultSpot, ShowReason: true, ShowPlace: true),
        };
        string a = Temp(), b = Temp();
        await new CertificateSignService().SignWithPfxAsync(Rich, a, pfx, "pw", options);
        await new CertificateSignService(jobs).SignWithPfxAsync(Rich, b, pfx, "pw", options);
        Assert.Equal(1, jobs.Jobs);
        var sa = Assert.Single((await new SignatureCheckService().CheckAsync(a)).Signatures);
        var sb = Assert.Single((await new SignatureCheckService().CheckAsync(b)).Signatures);
        Assert.True(sb.IntegrityVerified);
        Assert.Equal((sa.SignerName, sa.IntegrityVerified), (sb.SignerName, sb.IntegrityVerified));
        var x = await Fails(() => new CertificateSignService().SignWithPfxAsync(Rich, Temp(), pfx, "wrong", options));
        var y = await Fails(() => new CertificateSignService(jobs).SignWithPfxAsync(Rich, Temp(), pfx, "wrong", options));
        Assert.Equal(x.Message, y.Message);
    }

    [Fact]
    public async Task Stamp_in_its_own_engine_lays_the_apps_own_watermark_through_the_lock()
    {
        var src = Locked("open-me", PdfPermissions.All);
        PdfPasswords.Remember(src, "open-me");
        var source = File.ReadAllBytes(src);
        var saveLock = SourceLock.Plan(source, "open-me", null, intoSource: false);
        var wm = new DeskWatermark { Text = "DRAFT", Opacity = 0.3 };
        var hf = new DeskHeaderFooter { FooterEnabled = true, FooterCenter = "Ward 4", FooterRight = "{page}" };
        var jobs = new EngineJobRunner(Host());
        var a = await new StampService().ApplyAsync(source, saveLock, wm, hf, "letter.pdf");
        var b = await new StampService(null, jobs).ApplyAsync(source, saveLock, wm, hf, "letter.pdf");
        Assert.Equal(1, jobs.Jobs);
        foreach (var bytes in new[] { a, b })
        {
            Assert.ThrowsAny<Exception>(() => { using var d = PdfDocument.Open(new MemoryStream(bytes)); _ = d.Pages[0]; });
        }

        string Text(byte[] bytes)
        {
            using var d = PdfDocument.Open(new MemoryStream(bytes), "open-me");
            var x = new Chuvadi.Pdf.Text.TextExtractor(d.Objects, Chuvadi.Pdf.Text.ExtractionStrategy.Layout);
            return string.Join("|", Enumerable.Range(0, d.PageCount).Select(i => x.ExtractText(d.Pages[i])));
        }

        Assert.Equal(Text(a), Text(b));
        Assert.Contains("DRAFT", Text(b));   // the footer waits for the library (D-225), in both
    }

    [Fact]
    public async Task Recovery_in_its_own_engine_repairs_as_the_app_does()
    {
        var whole = File.ReadAllBytes(Rich);
        var damaged = Temp();
        File.WriteAllBytes(damaged, whole[..^120]);   // the trailer is gone
        var jobs = new EngineJobRunner(Host());
        string a = Folder(), b = Folder();
        var x = await new RecoveryService(new SaveFolderService(new Store())).RecoverAsync(damaged, a);
        var y = await new RecoveryService(new SaveFolderService(new Store()), jobs).RecoverAsync(damaged, b);
        Assert.Equal(1, jobs.Jobs);
        Assert.Equal(x with { OutputPath = "" }, y with { OutputPath = "" });
        Assert.Equal(Path.GetFileName(x.OutputPath), Path.GetFileName(y.OutputPath));
        Assert.Equal(File.ReadAllBytes(x.OutputPath), File.ReadAllBytes(y.OutputPath));

        var hopeless = Temp();
        File.WriteAllBytes(hopeless, "not a pdf at all"u8.ToArray());
        var p = await Fails(() => new RecoveryService(new SaveFolderService(new Store())).RecoverAsync(hopeless, Folder()));
        var q = await Fails(() => new RecoveryService(new SaveFolderService(new Store()), jobs).RecoverAsync(hopeless, Folder()));
        Assert.Equal((p.GetType(), p.Message), (q.GetType(), q.Message));
    }

    [Fact]
    public void Bookmarks_written_in_their_own_engine_through_the_tabs_lock_are_the_apps()
    {
        var src = Locked("open-me", PdfPermissions.All);
        var source = File.ReadAllBytes(src);
        var saveLock = SourceLock.Plan(source, "open-me", null, intoSource: false);
        var outline = new OutlineService();
        var nodes = outline.Read(PdfDocument.Open(new MemoryStream(SourceLock.Plain(source, "open-me")))).Select(n => n.Clone()).ToList();
        nodes.Add(new BookmarkNode { Title = "Added in the engine", PageIndex = 0, TopFraction = 0.5 });
        var a = outline.WriteThrough(source, saveLock, nodes);
        var jobs = new EngineJobRunner(Host());
        var b = new OutlineService { Jobs = jobs }.WriteThrough(source, saveLock, nodes);
        Assert.Equal(1, jobs.Jobs);
        string Titles(byte[] bytes)
        {
            using var d = PdfDocument.Open(new MemoryStream(bytes), "open-me");
            return string.Join("|", outline.Read(d).Select(n => n.Title + "@" + n.PageIndex));
        }

        Assert.Equal(Titles(a), Titles(b));
        Assert.Contains("Added in the engine@0", Titles(b));
        Assert.ThrowsAny<Exception>(() => { using var d = PdfDocument.Open(new MemoryStream(b)); _ = d.Pages[0]; });
    }

    private static readonly byte[] Dot = Convert.FromBase64String(
        "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8z8DAwMDAxMDAwMDAAAANHQEDasKb6QAAAABJRU5ErkJggg==");

    private static (Dictionary<int, PageRedaction>, Dictionary<int, PageText>, Dictionary<int, PageImage>, Dictionary<int, PageShape>) Drawn() =>
    (
        new() { [0] = new PageRedaction(0, [new NormBox(0.05, 0.05, 0.2, 0.04)]) },
        new() { [0] = new PageText(0, [new TextAnno(0.3, 0.4, 0.4, 0.05, "Seen by Dr B", "Helvetica", true, false, 12, "#AA0000", "left", 0, 1.2)]) },
        new() { [0] = new PageImage(0, [new ImageAnno(0.6, 0.6, 0.1, 0.1, Dot, 0, 1)]) },
        new() { [0] = new PageShape(0, [
            new ShapeAnno(0.1, 0.7, 0.3, 0.1, ShapeKind.Rectangle, null, "#0000FF", 1.5, 0),
            new ShapeAnno(0.1, 0.8, 0.3, 0.1, ShapeKind.Freehand, null, "#00AA00", 2, 0, Points: [(0.1, 0.8), (0.2, 0.85), (0.4, 0.9)]),
        ]) }
    );

    [Fact]
    public async Task Marks_save_in_its_own_engine_through_the_tabs_lock_is_the_apps()
    {
        var src = Locked("open-me", PdfPermissions.All);
        var source = File.ReadAllBytes(src);
        var saveLock = SourceLock.Plan(source, "open-me", null, intoSource: false);
        var (r, t, im, sh) = Drawn();
        var jobs = new EngineJobRunner(Host());
        var a = await new RedactService().FlattenAsync(source, saveLock, r, "#000000", t, im, sh);
        var b = await new RedactService(jobs).FlattenAsync(source, saveLock, r, "#000000", t, im, sh);
        Assert.Equal(1, jobs.Jobs);
        Assert.Equal(SourceLock.Plain(a, "open-me"), SourceLock.Plain(b, "open-me"));
        Assert.ThrowsAny<Exception>(() => { using var d = PdfDocument.Open(new MemoryStream(b)); _ = d.Pages[0]; });

        string x = Temp(), y = Temp();
        await new RedactService().FlattenToFileAsync(Rich, x, r, "#000000", t, im, sh);
        await new RedactService(jobs).FlattenToFileAsync(Rich, y, r, "#000000", t, im, sh);
        Assert.Equal(File.ReadAllBytes(x), File.ReadAllBytes(y));
        Assert.Equal(2, jobs.Jobs);

        var e1 = await Fails(() => new RedactService().FlattenToFileAsync(Rich, Temp(), new Dictionary<int, PageRedaction>(), "#000000", new Dictionary<int, PageText>()));
        var e2 = await Fails(() => new RedactService(jobs).FlattenToFileAsync(Rich, Temp(), new Dictionary<int, PageRedaction>(), "#000000", new Dictionary<int, PageText>()));
        Assert.Equal((e1.GetType(), e1.Message), (e2.GetType(), e2.Message));   // "Nothing to save", said in the app before any job
    }

    [Fact]
    public async Task Redacts_search_and_tagged_check_in_their_own_engine_are_the_apps()
    {
        var jobs = new EngineJobRunner(Host());
        var inApp = new RedactService();
        var inJob = new RedactService(jobs);
        foreach (var (q, cs, ww) in new[] { ("page", false, false), ("Rich", true, true), ("zzz-none", false, false) })
        {
            var a = await inApp.SearchAsync(Rich, q, cs, ww);
            var b = await inJob.SearchAsync(Rich, q, cs, ww);
            Assert.Equal(System.Text.Json.JsonSerializer.Serialize(a), System.Text.Json.JsonSerializer.Serialize(b));
        }

        Assert.Equal(inApp.IsTagged(Rich), inJob.IsTagged(Rich));
        Assert.False(inJob.IsTagged(Temp()));   // a missing file is "not tagged", as in the app
        Assert.Equal(5, jobs.Jobs);
    }

    [Fact]
    public async Task Arranges_search_in_a_source_in_its_own_engine_is_the_apps()
    {
        var a = await BenchService.SearchPages(Rich, "page", 1, CancellationToken.None);
        var jobs = new EngineJobRunner(Host());
        var answer = EngineJobs.Ask(jobs, EngineJobs.SourceSearch, new TextSearchArgs(Rich, "page", false, false, null, null, 1),
            JobJson.Default.TextSearchArgs, JobJson.Default.ListInt32, "rich.pdf");
        Assert.Equal(a, answer!.ToArray());
        Assert.NotEmpty(a);
    }
}
