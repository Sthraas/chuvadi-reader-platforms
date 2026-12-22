using System.Net;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using ChuvadiReader.Web.Files;
using ChuvadiReader.Web.Hosting;
using ChuvadiReader.Web.Hosting.Workers;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>W-3 and W-4 (D-202 section 6; Foundation contract items 1 and 2, patch 47): the gateway's per-person crash
/// ledger, the worker's bridge to the kit's engine ledger, and refusing at upload a file that stopped the reader twice.</summary>
public sealed class CrashLedgerTests : IDisposable
{
    private const string Key = "abcd1234ef567890abcd1234ef567890";
    private static readonly string PrintA = new('a', 64);
    private static readonly string PrintB = new('b', 64);
    private readonly string _dir = Directory.CreateTempSubdirectory("chvd-w3-").FullName;

    public void Dispose() => Directory.Delete(_dir, recursive: true);

    // ── the gateway's ledger ────────────────────────────────────────────────

    [Fact]
    public void Under_three_stops_in_a_minute_a_worker_starts_at_once()
    {
        var time = new ManualTime();
        var ledger = new CrashLedger(time);
        ledger.WorkerDied(Key);
        ledger.EngineDied(Key, time.GetUtcNow(), null);
        Assert.Null(ledger.RestUntil(Key));
        Assert.Null(ledger.RestUntil("someone-else"));
    }

    [Fact]
    public void Three_stops_in_a_minute_wait_5_then_20_then_60_seconds_and_no_more()
    {
        var time = new ManualTime();
        var ledger = new CrashLedger(time);
        ledger.WorkerDied(Key);
        ledger.EngineDied(Key, time.GetUtcNow(), null);   // engine stops count too
        ledger.WorkerDied(Key);

        Assert.Equal(time.GetUtcNow() + TimeSpan.FromSeconds(5), ledger.RestUntil(Key));
        time.Advance(TimeSpan.FromSeconds(5));
        Assert.Null(ledger.RestUntil(Key));   // the wait is over: it starts
        Assert.Null(ledger.RestUntil(Key));   // and that run of stops has had its wait

        ledger.WorkerDied(Key);
        Assert.Equal(time.GetUtcNow() + TimeSpan.FromSeconds(20), ledger.RestUntil(Key));
        time.Advance(TimeSpan.FromSeconds(20));
        Assert.Null(ledger.RestUntil(Key));

        ledger.WorkerDied(Key);
        Assert.Equal(time.GetUtcNow() + TimeSpan.FromSeconds(60), ledger.RestUntil(Key));
        time.Advance(TimeSpan.FromSeconds(30));
        ledger.WorkerDied(Key);
        Assert.Equal(time.GetUtcNow() + TimeSpan.FromSeconds(60), ledger.RestUntil(Key));   // 60 s at most
    }

    [Fact]
    public void A_quiet_minute_starts_the_waits_again_from_five_seconds()
    {
        var time = new ManualTime();
        var ledger = new CrashLedger(time);
        for (var i = 0; i < 3; i++) ledger.WorkerDied(Key);
        time.Advance(TimeSpan.FromSeconds(5));
        Assert.Null(ledger.RestUntil(Key));

        time.Advance(TimeSpan.FromMinutes(2));
        Assert.Null(ledger.RestUntil(Key));
        for (var i = 0; i < 3; i++) ledger.WorkerDied(Key);
        Assert.Equal(time.GetUtcNow() + TimeSpan.FromSeconds(5), ledger.RestUntil(Key));
    }

    [Fact]
    public void A_file_is_refused_on_its_second_stop_for_that_person_only()
    {
        var time = new ManualTime();
        var ledger = new CrashLedger(time);
        Assert.False(ledger.EngineDied(Key, time.GetUtcNow(), PrintA));
        Assert.False(ledger.EngineDied(Key, time.GetUtcNow(), PrintB));
        Assert.Empty(ledger.Refused(Key));

        Assert.True(ledger.EngineDied(Key, time.GetUtcNow(), PrintA));    // newly refused: the gateway tells the worker
        Assert.False(ledger.EngineDied(Key, time.GetUtcNow(), PrintA));   // already refused
        Assert.Equal([PrintA], ledger.Refused(Key));
        Assert.Empty(ledger.Refused("someone-else"));

        Assert.False(ledger.EngineDied(Key, time.GetUtcNow(), "not-a-fingerprint"));
        Assert.False(ledger.EngineDied(Key, time.GetUtcNow(), "not-a-fingerprint"));
        Assert.Equal([PrintA], ledger.Refused(Key));
    }

    [Fact]
    public void A_new_worker_is_seeded_with_the_last_minutes_stops_and_the_refused_files()
    {
        var time = new ManualTime();
        var ledger = new CrashLedger(time);
        Assert.Null(ledger.SeedFor(Key));

        ledger.WorkerDied(Key);
        time.Advance(TimeSpan.FromMinutes(2));
        ledger.EngineDied(Key, time.GetUtcNow(), PrintA);
        ledger.EngineDied(Key, time.GetUtcNow(), PrintA);

        var seed = CrashLedger.ParseSeed(ledger.SeedFor(Key));
        Assert.Equal(2, seed.Deaths.Length);   // the worker death two minutes ago no longer counts
        Assert.Equal([PrintA], seed.Refused);
        Assert.All(seed.Deaths, d => Assert.Equal(time.GetUtcNow().UtcDateTime, d));
    }

    [Fact]
    public void Ending_the_persons_worker_on_purpose_forgets_them()
    {
        var time = new ManualTime();
        var ledger = new CrashLedger(time);
        ledger.EngineDied(Key, time.GetUtcNow(), PrintA);
        ledger.EngineDied(Key, time.GetUtcNow(), PrintA);
        ledger.Forget(Key);
        Assert.Empty(ledger.Refused(Key));
        Assert.Null(ledger.SeedFor(Key));
        Assert.Equal(0, ledger.People);
    }

    [Fact]
    public void A_death_line_carries_the_time_reason_and_fingerprint_and_nothing_else()
    {
        var at = new DateTime(2026, 12, 15, 1, 2, 3, DateTimeKind.Utc);
        var line = CrashLedger.DeathLine(at, "memory", PrintA);

        Assert.StartsWith(CrashLedger.DeathLinePrefix, line);
        Assert.DoesNotContain('\n', line);
        Assert.Equal(new CrashLedger.DeathReport(at, "memory", PrintA), CrashLedger.ParseDeathLine(line));
        Assert.Null(CrashLedger.ParseDeathLine("info: ChuvadiReader[0] " + line));   // only at the start of a line
        Assert.Null(CrashLedger.ParseDeathLine(CrashLedger.DeathLinePrefix + "{not json"));
        Assert.Null(CrashLedger.ParseDeathLine(CrashLedger.DeathLinePrefix + new string('x', 600)));
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("{broken")]
    [InlineData("{\"deaths\":null,\"refused\":null}")]
    public void A_missing_or_broken_seed_is_an_empty_one(string? text)
    {
        var seed = CrashLedger.ParseSeed(text);
        Assert.Empty(seed.Deaths);
        Assert.Empty(seed.Refused);
    }

    [Fact]
    public void A_seed_keeps_only_real_fingerprints()
        => Assert.Equal([PrintA], CrashLedger.ParseSeed($"{{\"deaths\":[],\"refused\":[\"{PrintA}\",\"../etc/passwd\",\"{PrintA.ToUpperInvariant()}\"]}}").Refused);

    // ── the gateway's page ──────────────────────────────────────────────────

    [Fact]
    public async Task The_resting_page_says_for_how_long_and_comes_back_by_itself()
    {
        var http = new DefaultHttpContext();
        http.Request.Path = "/library";
        http.Request.QueryString = new QueryString("?x=1");
        http.Response.Body = new MemoryStream();

        await GatewayRelay.RestingPageAsync(http, DateTimeOffset.UtcNow + TimeSpan.FromSeconds(19.2));

        http.Response.Body.Position = 0;
        var text = await new StreamReader(http.Response.Body).ReadToEndAsync();
        Assert.Equal(StatusCodes.Status503ServiceUnavailable, http.Response.StatusCode);
        Assert.Equal("20", http.Response.Headers.RetryAfter.ToString());
        Assert.Equal("20", http.Response.Headers["Refresh"].ToString());
        Assert.Equal("no-store", http.Response.Headers.CacheControl.ToString());
        Assert.Contains("The reader is taking a short break", text);
        Assert.Contains("It will be ready in 20 seconds; this page tries again by itself.", text);
        Assert.DoesNotContain("UTC", text);   // WT-41: the server doesn't know the person's time zone
        Assert.Contains("<a href=\"/library?x=1\">Try again</a>", text);
    }

    // ── the worker's bridge to the kit ──────────────────────────────────────

    [Fact]
    public async Task The_worker_starts_the_kits_ledger_from_the_seed_and_reports_each_death_without_the_file_name()
    {
        var bad = Path.Combine(_dir, "salary-letter-asha.pdf");
        File.WriteAllText(bad, "%PDF-hostile");
        var kit = new EngineLedger();
        var output = new StringWriter();
        var seed = new CrashLedger.LedgerSeed([DateTime.UtcNow.AddSeconds(-10)], [PrintB]);
        var portal = Options.Create(new PortalOptions { LedgerSeed = System.Text.Json.JsonSerializer.Serialize(seed, CrashLedger.Json) });
        var bridge = new WorkerLedgerBridge(kit, portal, output);
        await bridge.StartAsync(default);

        Assert.Equal([PrintB], kit.Refused);
        Assert.Single(kit.RecentDeaths);

        var told = new TaskCompletionSource();
        kit.Died += _ => told.TrySetResult();
        using (var engine = new EngineConnection(new DyingHost("Out of memory: 900 MB"), new EngineStart(0, 0, "view"), kit))
        {
            await Assert.ThrowsAsync<EngineStoppedException>(() => engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "salary-letter-asha.pdf", default, bad));
        }

        await told.Task.WaitAsync(TimeSpan.FromSeconds(10));
        await bridge.StopAsync(default);
        var line = output.ToString().Trim();
        var report = CrashLedger.ParseDeathLine(line);
        Assert.NotNull(report);
        Assert.Equal(("memory", EngineLedger.Fingerprint(bad)), (report!.Reason, report.Print));
        Assert.DoesNotContain("salary", line);
        Assert.DoesNotContain(_dir, line);
    }

    [Fact]
    public async Task A_broken_seed_starts_the_worker_with_an_empty_ledger()
    {
        var kit = new EngineLedger();
        await new WorkerLedgerBridge(kit, Options.Create(new PortalOptions { LedgerSeed = "{nonsense" }), new StringWriter()).StartAsync(default);
        Assert.Empty(kit.Refused);
        Assert.Empty(kit.RecentDeaths);
    }

    // ── W-4: refused at upload ──────────────────────────────────────────────

    [Fact]
    public async Task A_file_refused_for_this_sign_in_is_refused_at_upload_whatever_its_name()
    {
        var bytes = "%PDF-1.7\nhostile"u8.ToArray();
        var original = Path.Combine(_dir, "first.pdf");
        await File.WriteAllBytesAsync(original, bytes);
        var kit = new EngineLedger();
        kit.Seed([], [EngineLedger.Fingerprint(original)]);
        var registry = new TransferRegistry(TimeProvider.System, kit);
        var uploads = Path.Combine(_dir, "uploads");
        Directory.CreateDirectory(uploads);
        var ticket = registry.CreateUpload("user", "sid", uploads, PickKind.Pdf, multiple: true, 5, 1 << 20, TimeSpan.FromMinutes(5));

        var (renamed, _) = ticket.Begin("renamed copy.pdf", bytes.Length);
        var error = await renamed!.AppendAsync(0, new MemoryStream(bytes), 1 << 20, default);
        Assert.Equal(TransferRegistry.RefusedFile, error);
        Assert.True(renamed.IsRejected);
        Assert.False(File.Exists(renamed.Path));

        var other = "%PDF-1.7\nfine"u8.ToArray();
        var (fine, _) = ticket.Begin("fine.pdf", other.Length);
        Assert.Null(await fine!.AppendAsync(0, new MemoryStream(other), 1 << 20, default));
        Assert.True(fine.IsComplete);
    }

    [Fact]
    public async Task Without_refused_files_an_upload_is_not_read_again()
    {
        var registry = new TransferRegistry(TimeProvider.System, new EngineLedger());
        var uploads = Path.Combine(_dir, "uploads");
        Directory.CreateDirectory(uploads);
        var bytes = "%PDF-1.7\nfine"u8.ToArray();
        var (f, _) = registry.CreateUpload("user", "sid", uploads, PickKind.Pdf, multiple: false, 1, 1 << 20, TimeSpan.FromMinutes(5)).Begin("a.pdf", bytes.Length);
        Assert.Null(await f!.AppendAsync(0, new MemoryStream(bytes), 1 << 20, default));
        Assert.True(f.IsComplete);
    }

    // ── a dying engine, as the Foundation's own tests make one ──────────────

    private sealed class DyingHost(string lastWords) : IParseEngineHost
    {
        public bool HasEngine => true;

        public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default)
            => Task.FromResult<IEngineProcess>(new Dying(lastWords));
    }

    private sealed class Dying : IEngineProcess
    {
        private readonly TaskCompletionSource _exited = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public Dying(string lastWords)
        {
            Errors = new StringReader(lastWords);
            Output = new UntilEnded(_exited.Task);
        }

        public Stream Input { get; } = new MemoryStream();
        public Stream Output { get; }
        public TextReader Errors { get; }
        public Task Exited => _exited.Task;
        public void Kill() => _exited.TrySetResult();
        public void Dispose() => _exited.TrySetResult();
    }

    private sealed class UntilEnded(Task ended) : Stream
    {
        public override bool CanRead => true;
        public override bool CanSeek => false;
        public override bool CanWrite => false;
        public override long Length => 0;
        public override long Position { get => 0; set { } }
        public override void Flush() { }

        public override int Read(byte[] buffer, int offset, int count)
        {
            ended.Wait();
            return 0;
        }

        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();
        public override void SetLength(long value) => throw new NotSupportedException();
        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
    }
}

/// <summary>W-3 and W-4 with real worker processes behind the gateway.</summary>
[Collection("gateway")]
[System.Runtime.Versioning.UnsupportedOSPlatform("windows")]
public class CrashLedgerGatewayTests(GatewayFixture gateway) : IClassFixture<GatewayFixture>, IAsyncLifetime
{
    private static readonly string PrintA = new('a', 64);

    public async Task InitializeAsync()
    {
        foreach (var w in gateway.Pool.Running.ToList())
        {
            await gateway.Pool.StopAsync(w.Key);
        }
    }

    public Task DisposeAsync() => Task.CompletedTask;

    private static HttpRequestMessage Visit(string path)
    {
        var r = new HttpRequestMessage(HttpMethod.Get, path);
        r.Headers.Add("Sec-Fetch-Mode", "navigate");
        r.Headers.Add("Accept", "text/html");
        return r;
    }

    [Fact]
    public async Task Three_worker_deaths_in_a_minute_and_the_next_start_waits_with_a_page_that_says_so()
    {
        using var c = gateway.Client("w3-asha");
        for (var i = 0; i < 3; i++)
        {
            Assert.Equal(HttpStatusCode.OK, (await c.SendAsync(Visit("/"))).StatusCode);   // the lost page, or a fresh worker
            if (gateway.Pool.Running.All(w => w.Key != UserKey.FromSub("w3-asha")))
            {
                Assert.Equal(HttpStatusCode.OK, (await c.SendAsync(Visit("/"))).StatusCode);
            }

            var w = gateway.WorkerOf("w3-asha");
            w.Process.Kill();
            await w.Process.WaitForExitAsync();
            Assert.True(await gateway.Pool.NoticeEndAsync(w, GatewayRelay.LostWait));
        }

        Assert.Contains("Your documents were closed", await (await c.SendAsync(Visit("/"))).Content.ReadAsStringAsync());   // W-2 first
        var resting = await c.SendAsync(Visit("/"));
        Assert.Equal(HttpStatusCode.ServiceUnavailable, resting.StatusCode);
        Assert.Contains("The reader is taking a short break", await resting.Content.ReadAsStringAsync());
        Assert.NotNull(resting.Headers.RetryAfter);
        Assert.DoesNotContain(gateway.Pool.Running, w => w.Key == UserKey.FromSub("w3-asha"));

        using var ravi = gateway.Client("w3-ravi");   // nobody else waits
        Assert.Equal(HttpStatusCode.OK, (await ravi.GetAsync("/")).StatusCode);
    }

    [Fact]
    public async Task A_new_worker_starts_from_what_the_gateway_kept()
    {
        var key = UserKey.FromSub("w3-mira");
        gateway.Pool.Ledger.EngineDied(key, DateTimeOffset.UtcNow, PrintA);
        gateway.Pool.Ledger.EngineDied(key, DateTimeOffset.UtcNow, PrintA);

        using var c = gateway.Client("w3-mira");
        Assert.Equal(HttpStatusCode.OK, (await c.GetAsync("/")).StatusCode);
        var health = await gateway.Pool.HealthOfAsync(gateway.WorkerOf("w3-mira"));
        Assert.Equal((1, 2), (health!.Refused, health.Stops));
    }

    [Fact]
    public async Task A_death_the_worker_reports_reaches_the_ledger_and_the_second_stop_is_passed_back_to_the_worker()
    {
        using var c = gateway.Client("w3-dev");
        Assert.Equal(HttpStatusCode.OK, (await c.GetAsync("/")).StatusCode);
        var worker = gateway.WorkerOf("w3-dev");
        var line = CrashLedger.DeathLine(DateTime.UtcNow, "time", PrintA);

        gateway.Pool.OnWorkerOutput(worker.Key, worker, NullLogger.Instance, line);
        Assert.Empty(gateway.Pool.Ledger.Refused(worker.Key));
        gateway.Pool.OnWorkerOutput(worker.Key, worker, NullLogger.Instance, line);
        Assert.Equal([PrintA], gateway.Pool.Ledger.Refused(worker.Key));

        var deadline = DateTime.UtcNow + TimeSpan.FromSeconds(10);
        while ((await gateway.Pool.HealthOfAsync(worker))!.Refused == 0 && DateTime.UtcNow < deadline)
        {
            await Task.Delay(100);
        }

        Assert.Equal(1, (await gateway.Pool.HealthOfAsync(worker))!.Refused);
    }

    [Fact]
    public async Task Ending_a_worker_on_purpose_forgets_the_person()
    {
        using var c = gateway.Client("w3-kai");
        Assert.Equal(HttpStatusCode.OK, (await c.GetAsync("/")).StatusCode);
        var key = UserKey.FromSub("w3-kai");
        gateway.Pool.Ledger.EngineDied(key, DateTimeOffset.UtcNow, PrintA);

        await gateway.Pool.StopAsync(key);   // idle with no session, sign-in over
        Assert.Null(gateway.Pool.Ledger.SeedFor(key));
    }
}
