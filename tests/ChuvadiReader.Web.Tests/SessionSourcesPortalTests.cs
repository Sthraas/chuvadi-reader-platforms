using System.Security.Claims;
using ChuvadiReader.Platform;
using ChuvadiReader.Web.Files;
using ChuvadiReader.Web.Hosting;
using Microsoft.AspNetCore.Components.Authorization;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// WT-34 (security) and D-230 on the portal: the files Arrange may take a session file's PDFs and pictures from are
/// this session's uploads and nothing else, newest first; and the portal's rule is the one Arrange gets.
/// (Patch 37's own tests cover how Arrange matches names against them and writes no paths.)
/// </summary>
[System.Runtime.Versioning.UnsupportedOSPlatform("windows")]
public sealed class SessionSourcesPortalTests : IDisposable
{
    private sealed class As(string sub) : AuthenticationStateProvider
    {
        public override Task<AuthenticationState> GetAuthenticationStateAsync()
            => Task.FromResult(new AuthenticationState(new ClaimsPrincipal(new ClaimsIdentity([new Claim("sub", sub)], "test"))));
    }

    private readonly string _root = SpaceLayoutTests.NewTempDir();
    private readonly List<SessionSpace> _spaces = new();

    public void Dispose()
    {
        foreach (var s in _spaces)
        {
            s.Delete();
            s.Dispose();
        }

        try { Directory.Delete(_root, recursive: true); } catch (IOException) { }
    }

    private SessionSpace Space(string sub, bool ensure = true)
    {
        var space = TestSessions.Space(new As(sub), Options.Create(new PortalOptions { DataRoot = _root }));
        if (ensure) space.EnsureAsync().GetAwaiter().GetResult();
        _spaces.Add(space);
        return space;
    }

    private static string Put(string folder, string name, DateTime? when = null)
    {
        Directory.CreateDirectory(folder);
        var path = Path.Combine(folder, name);
        File.WriteAllText(path, "%PDF-1.4");
        if (when is { } w) File.SetLastWriteTimeUtc(path, w);
        return path;
    }

    [Fact]
    public void The_portal_never_trusts_a_path_in_a_session_file()
        => Assert.False(new PortalSessionSources(Space("person-a")).TrustsPaths);

    [Fact]
    public void The_persons_files_are_this_sessions_uploads_newest_first()
    {
        var space = Space("person-a");
        var now = DateTime.UtcNow;
        var older = Put(Path.Combine(space.Uploads, "u1"), "sample.pdf", now.AddMinutes(-5));
        var photo = Put(Path.Combine(space.Uploads, "u2"), "photo.png", now.AddMinutes(-2));
        var newer = Put(Path.Combine(space.Uploads, "u3"), "sample.pdf", now);

        Assert.Equal([newer, photo, older], new PortalSessionSources(space).PersonsFiles());
    }

    [Fact]
    public void Nothing_outside_this_sessions_uploads_is_the_persons()
    {
        var mine = Space("person-a");
        var theirs = Space("person-b");
        var upload = Put(Path.Combine(mine.Uploads, "u1"), "sample.pdf");
        Put(Path.Combine(theirs.Uploads, "u1"), "secret.pdf");                 // another person's upload
        Put(Path.Combine(mine.Root, "appdata"), "arrange-kept.json");          // this session's own server files
        Put(mine.Outbox, "bench-session.json");
        Put(_root, "server.pdf");                                              // anything else on the server

        Assert.Equal([upload], new PortalSessionSources(mine).PersonsFiles());
    }

    [Fact]
    public void A_link_inside_the_uploads_is_not_followed_out_of_them()
    {
        var mine = Space("person-a");
        var theirs = Space("person-b");
        Put(Path.Combine(theirs.Uploads, "u1"), "secret.pdf");
        Directory.CreateDirectory(mine.Uploads);
        Directory.CreateSymbolicLink(Path.Combine(mine.Uploads, "link"), theirs.Uploads);
        File.CreateSymbolicLink(Path.Combine(mine.Uploads, "secret.pdf"), Path.Combine(theirs.Uploads, "u1", "secret.pdf"));

        Assert.Empty(new PortalSessionSources(mine).PersonsFiles());
    }

    [Fact]
    public void Before_anything_is_uploaded_or_the_session_is_set_up_there_is_nothing()
    {
        Assert.Empty(new PortalSessionSources(Space("person-a")).PersonsFiles());
        Assert.Empty(new PortalSessionSources(Space("person-c", ensure: false)).PersonsFiles());
    }

    [Fact]
    public void Arrange_on_the_portal_gets_the_portals_rule()
    {
        var services = new ServiceCollection();
        Program.AddReader(services);

        var last = services.Last(d => d.ServiceType == typeof(ISessionSources));
        Assert.Equal(typeof(PortalSessionSources), last.ImplementationType);
        Assert.Equal(ServiceLifetime.Scoped, last.Lifetime);
    }
}
