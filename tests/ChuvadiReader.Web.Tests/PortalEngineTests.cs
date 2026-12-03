using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// Patch 38 (D-238, engine step 1) and patches 39 to 42 (steps 2 and 3): the app hosts read files and run their tools in
/// separate engine processes. The portal registers no engine host yet (its workers come with D-202), so it keeps doing
/// both in its own process, as before.
/// </summary>
public sealed class PortalEngineTests
{
    [Fact]
    public void The_portal_has_no_parse_engine_yet_so_PDFs_are_read_in_its_own_process()
    {
        var services = new ServiceCollection();
        Program.AddReader(services);

        var host = services.Last(d => d.ServiceType == typeof(IParseEngineHost));
        Assert.Equal(typeof(NoParseEngineHost), host.ImplementationType);

        using var reader = new EnginePdfReader(new NoParseEngineHost(), new PageImages(), new LocalPageImageOwner());
        Assert.Null(reader.Engine);
    }

    [Fact]
    public void With_no_engine_the_file_tools_run_in_the_portals_own_process_as_before()
    {
        // Patches 39 to 42 (engine steps 2 and 3): every file tool runs in a short-lived engine where the host has one.
        // The runner answers "no engine" here, and the tool then does the job itself.
        var jobs = new EngineJobRunner(new NoParseEngineHost());

        Assert.Null(jobs.RunJob(new ChuvadiReader.Core.Engine.JobRequest("press", "{}", ChuvadiReader.Core.Engine.JobState.Capture()), ReadOnlyMemory<byte>.Empty, "x.pdf", CancellationToken.None));
        Assert.Equal(0, jobs.Jobs);
    }
}
