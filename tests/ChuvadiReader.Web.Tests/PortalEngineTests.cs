using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// Patch 38 (D-238, engine step 1): the app hosts read PDFs in a separate engine process. The portal registers no
/// engine host yet (its workers come with D-202), so it keeps reading PDFs in its own process, as before.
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
}
