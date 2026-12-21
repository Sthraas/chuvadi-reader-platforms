using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// W-13 (D-247 (a)), with patch 44's per-host profile: the portal reads files, and runs its file tools, in engine
/// processes with the portal's limits (768 MB heap under a 1 GB cap), and the viewing engine starts with a person's
/// first document, so a person who opens nothing holds no engine. Until patch 44 the portal had no engine (patch 38).
/// </summary>
[System.Runtime.Versioning.UnsupportedOSPlatform("windows")]
public sealed class PortalEngineTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "chvd-portal-engine-" + Guid.NewGuid().ToString("N"));

    public PortalEngineTests() => Directory.CreateDirectory(_dir);

    public void Dispose()
    {
        try { Directory.Delete(_dir, recursive: true); } catch (IOException) { }
    }

    private static ProcessParseEngineHost PortalHost()
    {
        var services = new ServiceCollection();
        services.AddLogging();
        Program.AddReader(services);
        Assert.Equal(ServiceLifetime.Singleton, services.Last(d => d.ServiceType == typeof(IParseEngineHost)).Lifetime);
        return Assert.IsType<ProcessParseEngineHost>(services.BuildServiceProvider().GetRequiredService<IParseEngineHost>());
    }

    [Fact]
    public void Each_engine_is_offered_to_the_memory_groups_right_after_it_starts()
        => Assert.NotNull(PortalHost().AfterStart);   // W-1 (D-252); CgroupTreeTests covers what placing does

    [Fact]
    public void The_portal_registers_an_engine_with_the_portals_limits_and_start()
    {
        var host = PortalHost();

        Assert.Same(EngineProfile.Portal, host.Profile);
        Assert.Equal(768L << 20, host.Profile.Limits.HeapLimitBytes);
        Assert.Equal(1L << 30, host.Profile.Limits.HardLimitBytes);
        Assert.Equal(EngineStartsWhen.FirstDocument, host.Profile.Starts);
        Assert.True(host.HasEngine, "the engine program must be shipped beside the portal");
    }

    [Fact]
    public async Task No_engine_runs_until_the_first_document_and_then_the_document_is_read_in_one()
    {
        using var reader = new EnginePdfReader(PortalHost(), new PageImages(), new LocalPageImageOwner());
        var engine = Assert.IsType<EngineConnection>(reader.Engine);

        await Task.Delay(TimeSpan.FromSeconds(2.5));   // the desktop's engine would have warmed up by now
        Assert.False(engine.IsRunning);
        Assert.Equal(0, engine.Generation);

        var pdf = Path.Combine(_dir, "one.pdf");
        await File.WriteAllBytesAsync(pdf, SessionKeepsTabsTests.OnePagePdf("hello"));
        using var session = await reader.OpenAsync(pdf, "one.pdf");

        Assert.True(engine.IsRunning);
        Assert.Equal(1, session.Document.PageCount);
        Assert.True(engine.Requests > 0);
    }

    [Fact]
    public void The_file_tools_run_in_engines_on_the_portal_too()
    {
        var jobs = new EngineJobRunner(PortalHost());

        Assert.True(PortalHost().HasEngine);
        Assert.Equal(0, jobs.Jobs);   // none yet: each job starts its own, under the same limits, as "tool"
    }
}
