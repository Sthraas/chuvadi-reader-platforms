using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Portal contract items 1 and 2 (Web's W-3 and W-4): the kit tells the host each engine death, with the file
/// and its fingerprint, and a worker that replaces a dead one carries on from what the gateway kept.</summary>
public sealed class EngineLedgerTests : IDisposable
{
    private readonly string _dir = Directory.CreateTempSubdirectory("chvd-ledger-").FullName;

    public void Dispose() => Directory.Delete(_dir, recursive: true);

    private string File(string name, string text)
    {
        var path = Path.Combine(_dir, name);
        System.IO.File.WriteAllText(path, text);
        return path;
    }

    [Fact]
    public async Task A_death_is_told_with_its_reason_purpose_file_and_fingerprint()
    {
        var bad = File("bad.pdf", "%PDF-hostile");
        var ledger = new EngineLedger();
        var told = new TaskCompletionSource<EngineDeath>();
        ledger.Died += d => told.TrySetResult(d);
        using var engine = new EngineConnection(new DyingHost("Out of memory: 900 MB"), new EngineStart(0, 0, "view"), ledger);

        var stop = await Assert.ThrowsAsync<EngineStoppedException>(() => engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "bad.pdf", default, bad));
        var death = await told.Task.WaitAsync(TimeSpan.FromSeconds(10));

        Assert.Equal("memory", stop.Reason);
        Assert.Equal(("memory", "view", "bad.pdf", bad, 1), (death.Reason, death.Purpose, death.FileName, death.FilePath, death.Times));
        Assert.Equal(EngineLedger.Fingerprint(bad), death.Fingerprint);
        Assert.Equal(64, death.Fingerprint!.Length);
        Assert.True(DateTime.UtcNow - death.At < TimeSpan.FromSeconds(30));
    }

    [Fact]
    public async Task The_viewing_engine_and_a_jobs_engine_count_on_one_ledger()
    {
        var bad = File("bad.pdf", "%PDF-hostile");
        var ledger = new EngineLedger();
        var deaths = new List<EngineDeath>();
        ledger.Died += d => { lock (deaths) deaths.Add(d); };
        using (var view = new EngineConnection(new DyingHost(""), new EngineStart(0, 0, "view"), ledger))
        {
            await Assert.ThrowsAsync<EngineStoppedException>(() => view.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "bad.pdf", default, bad));
        }

        using (var tool = new EngineConnection(new DyingHost(""), new EngineStart(0, 0, "tool"), ledger))
        {
            var second = await Assert.ThrowsAsync<EngineStoppedException>(() => tool.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "bad.pdf", default, bad));
            Assert.Equal(2, second.Times);   // the bar says "each time": a new engine is no fresh try
        }

        await WaitFor(() => { lock (deaths) return deaths.Count == 2; });
        lock (deaths) Assert.Equal(["view", "tool"], deaths.OrderBy(d => d.Times).Select(d => d.Purpose));
        await WaitFor(() => ledger.Refused.Contains(EngineLedger.Fingerprint(bad)));   // stopped twice: refused from now on
    }

    [Fact]
    public async Task A_refused_file_never_reaches_an_engine()
    {
        var bad = File("bad.pdf", "%PDF-hostile");
        var good = File("good.pdf", "%PDF-fine");
        var ledger = new EngineLedger();
        ledger.Seed([], [EngineLedger.Fingerprint(bad).ToUpperInvariant()]);   // as the gateway kept it; case doesn't matter
        var host = new DyingHost("");
        using var engine = new EngineConnection(host, new EngineStart(0, 0, "view"), ledger);

        var refused = await Assert.ThrowsAsync<EngineStoppedException>(() => engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "bad.pdf", default, bad));
        Assert.Equal(("stopped", "bad.pdf", 2), (refused.Reason, refused.FileName, refused.Times));
        Assert.Equal(0, host.Starts);
        Assert.Equal(0, engine.Stops);

        await Assert.ThrowsAsync<EngineStoppedException>(() => engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "good.pdf", default, good));
        Assert.Equal(1, engine.Stops);   // another file still goes to the engine
    }

    [Fact]
    public void A_new_worker_carries_on_the_back_off_where_it_was()
    {
        var ledger = new EngineLedger();
        var now = DateTime.UtcNow;
        ledger.Seed([now.AddSeconds(-20), now.AddSeconds(-10), now.AddSeconds(-5), now.AddMinutes(-5)], []);
        Assert.Equal(3, ledger.RecentDeaths.Count);   // the one five minutes ago no longer counts
        Assert.Equal(TimeSpan.FromSeconds(5), ledger.RestBeforeStart());
        using var engine = new EngineConnection(new DyingHost(""), new EngineStart(0, 0, "view"), ledger);
        Assert.Equal(TimeSpan.FromSeconds(5), engine.RestBeforeStart());

        var fresh = new EngineLedger();
        fresh.Seed([now.AddMinutes(-2)], []);
        Assert.Equal(TimeSpan.Zero, fresh.RestBeforeStart());
    }

    [Fact]
    public async Task A_listener_that_throws_never_reaches_the_reader()
    {
        var ledger = new EngineLedger();
        var second = new TaskCompletionSource();
        ledger.Died += _ => throw new InvalidOperationException("the worker's fault");
        ledger.Died += _ => second.TrySetResult();
        using var engine = new EngineConnection(new DyingHost(""), new EngineStart(0, 0, "view"), ledger);
        var stop = await Assert.ThrowsAsync<EngineStoppedException>(() => engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "a.pdf"));
        Assert.Equal("stopped", stop.Reason);
        await second.Task.WaitAsync(TimeSpan.FromSeconds(10));   // the next listener still hears
    }

    [Theory]
    [InlineData(AppStateLifetime.Process)]
    [InlineData(AppStateLifetime.PerConnection)]
    public void One_ledger_per_process_whatever_the_lifetime(AppStateLifetime lifetime)
    {
        var services = new ServiceCollection();
        services.AddChuvadiReader(lifetime);
        services.AddSingleton<IAppStorage, HostingTests.MemoryStorage>();
        using var sp = services.BuildServiceProvider(new ServiceProviderOptions { ValidateOnBuild = true, ValidateScopes = true });
        using var a = sp.CreateScope();
        using var b = sp.CreateScope();
        Assert.Same(a.ServiceProvider.GetRequiredService<EngineLedger>(), b.ServiceProvider.GetRequiredService<EngineLedger>());
    }

    private static async Task WaitFor(Func<bool> done)
    {
        for (var i = 0; i < 200 && !done(); i++) await Task.Delay(50);
        Assert.True(done());
    }

    /// <summary>Every engine it starts answers nothing and dies at once, saying <c>lastWords</c> ("" for a silent crash).</summary>
    private sealed class DyingHost(string lastWords) : IParseEngineHost
    {
        public int Starts;

        public bool HasEngine => true;

        public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default)
        {
            Interlocked.Increment(ref Starts);
            return Task.FromResult<IEngineProcess>(new Dying(lastWords));
        }
    }

    private sealed class Dying : IEngineProcess
    {
        private readonly TaskCompletionSource _exited = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public Dying(string lastWords)
        {
            Errors = new StringReader(lastWords);
            Output = new UntilEnded(_exited.Task);
            if (lastWords.Length == 0) _exited.TrySetResult();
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
