using System.Security.Claims;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Web.Files;
using ChuvadiReader.Web.Hosting;
using Microsoft.AspNetCore.Components.Authorization;
using Microsoft.Extensions.Options;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// WT-34 (security) and D-230: an Arrange session file the person downloads carries no server folders, and one
/// the person opens never opens a path it names: each file is found by name among this session's uploads only.
/// </summary>
[System.Runtime.Versioning.UnsupportedOSPlatform("windows")]
public sealed class SessionFilePathsTests : IDisposable
{
    private sealed class As(string sub) : AuthenticationStateProvider
    {
        public override Task<AuthenticationState> GetAuthenticationStateAsync()
            => Task.FromResult(new AuthenticationState(new ClaimsPrincipal(new ClaimsIdentity([new Claim("sub", sub)], "test"))));
    }

    private readonly string _root = SpaceLayoutTests.NewTempDir();
    private readonly SessionSpace _space;
    private readonly SessionService _sessions;

    public SessionFilePathsTests()
    {
        _space = TestSessions.Space(new As("person-a"), Options.Create(new PortalOptions { DataRoot = _root }));
        _space.EnsureAsync().GetAwaiter().GetResult();
        _sessions = new SessionService(null, new PortalSessionFiles(_space));
    }

    public void Dispose()
    {
        _space.Delete();
        _space.Dispose();
        try { Directory.Delete(_root, recursive: true); } catch (IOException) { }
    }

    private string Upload(string folder, string name, string text = "%PDF-1.4")
    {
        var dir = Path.Combine(_space.Uploads, folder);
        Directory.CreateDirectory(dir);
        var path = Path.Combine(dir, name);
        File.WriteAllText(path, text);
        return path;
    }

    private static BenchSessionDto Session(string source, string? image = null) => new()
    {
        Sources = { new SessionSourceDto { Index = 0, Path = source, FileName = Path.GetFileName(source) } },
        Desks =
        {
            new SessionDeskDto
            {
                Name = "Desk 1",
                Pages =
                {
                    new SessionPageDto { SourceIndex = 0, OriginalIndex = 0, SourcePath = source, SourceName = Path.GetFileName(source) },
                    new SessionPageDto { IsImage = true, ImagePath = image },
                },
            },
        },
    };

    private async Task<BenchSessionDto> OpenAsync(string json)
    {
        var file = Upload("picked", "bench-session.json", json);
        return await _sessions.LoadSessionAsync(file);
    }

    [Fact]
    public async Task A_saved_session_names_its_files_without_the_servers_folders()
    {
        var pdf = Upload("u1", "sample.pdf");
        var png = Upload("u2", "photo.png");
        var file = Path.Combine(_space.Root, "outbox-session.json");

        await _sessions.SaveSessionAsync(file, Session(pdf, png));

        var json = await File.ReadAllTextAsync(file);
        Assert.DoesNotContain(_root, json, StringComparison.Ordinal);
        Assert.DoesNotContain("person-a", json, StringComparison.Ordinal);
        Assert.DoesNotContain(_space.SessionId, json, StringComparison.Ordinal);
        var saved = await new SessionService().LoadSessionAsync(file);   // as written, no host rule
        Assert.All(saved.Sources.Select(x => x.Path).Concat(saved.Desks.SelectMany(d => d.Pages).Select(x => x.SourcePath ?? string.Empty))
            .Concat(saved.Desks.SelectMany(d => d.Pages).Select(x => x.ImagePath ?? string.Empty)), v => Assert.False(v.Contains('/') || v.Contains('\\'), v));
        Assert.Contains("\"Path\": \"sample.pdf\"", json, StringComparison.Ordinal);
        Assert.Contains("\"ImagePath\": \"photo.png\"", json, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Opening_a_session_finds_each_file_by_name_among_this_sessions_uploads()
    {
        var pdf = Upload("u1", "sample.pdf");
        var png = Upload("u2", "photo.png");

        var dto = await OpenAsync("""{ "Sources": [ { "Index": 0, "Path": "sample.pdf", "FileName": "sample.pdf" } ], "Desks": [ { "Name": "D", "Pages": [ { "SourcePath": "sample.pdf", "SourceName": "sample.pdf" }, { "IsImage": true, "ImagePath": "photo.png" } ] } ] }""");

        Assert.Equal(pdf, dto.Sources[0].Path);
        Assert.Equal(pdf, dto.Desks[0].Pages[0].SourcePath);
        Assert.Equal(png, dto.Desks[0].Pages[1].ImagePath);
    }

    [Fact]
    public async Task A_session_from_before_or_from_the_desktop_with_full_paths_still_finds_its_reuploaded_files()
    {
        var pdf = Upload("u9", "sample.pdf");

        var dto = await OpenAsync("""{ "Sources": [ { "Index": 0, "Path": "/old/workers/k/data/users/k/sessions/s/uploads/x/sample.pdf", "FileName": "sample.pdf" } ], "Desks": [ { "Name": "D", "Pages": [ { "SourcePath": "/old/workers/k/data/users/k/sessions/s/uploads/x/sample.pdf", "SourceName": "sample.pdf" } ] } ] }""");

        Assert.Equal(pdf, dto.Sources[0].Path);
        Assert.Equal(pdf, dto.Desks[0].Pages[0].SourcePath);
    }

    [Fact]
    public async Task A_path_in_an_opened_session_is_never_opened_even_when_the_file_is_there()
    {
        // Someone else's file on the same server, this session's own kept desks, and a name that exists
        // relative to the process's folder: none of them is an upload of this session.
        var outside = Path.Combine(_root, "other-person", "secret.pdf");
        Directory.CreateDirectory(Path.GetDirectoryName(outside)!);
        File.WriteAllText(outside, "%PDF-1.4 secret");
        var kept = Path.Combine(_space.Root, "appdata", "arrange-kept.json");
        Directory.CreateDirectory(Path.GetDirectoryName(kept)!);
        File.WriteAllText(kept, "{}");
        var here = Path.GetFileName(typeof(SessionFilePathsTests).Assembly.Location);

        var json = $$"""
            { "Sources": [
                { "Index": 0, "Path": {{System.Text.Json.JsonSerializer.Serialize(outside)}}, "FileName": "" },
                { "Index": 1, "Path": "../../appdata/arrange-kept.json", "FileName": "../../appdata/arrange-kept.json" },
                { "Index": 2, "Path": {{System.Text.Json.JsonSerializer.Serialize(here)}}, "FileName": {{System.Text.Json.JsonSerializer.Serialize(here)}} } ],
              "Desks": [ { "Name": "D", "Pages": [
                { "SourcePath": {{System.Text.Json.JsonSerializer.Serialize(outside)}}, "SourceName": "secret.pdf" },
                { "IsImage": true, "ImagePath": "/etc/passwd" } ] } ] }
            """;
        var dto = await OpenAsync(json);

        Assert.All(dto.Sources, s => Assert.Equal(string.Empty, s.Path));
        Assert.Equal(string.Empty, dto.Desks[0].Pages[0].SourcePath);
        Assert.Null(dto.Desks[0].Pages[1].ImagePath);
    }

    [Fact]
    public async Task Of_two_uploads_with_the_same_name_the_latest_is_used()
    {
        var first = Upload("u1", "sample.pdf");
        File.SetLastWriteTimeUtc(first, DateTime.UtcNow.AddMinutes(-5));
        var second = Upload("u2", "sample.pdf");

        var dto = await OpenAsync("""{ "Sources": [ { "Index": 0, "Path": "sample.pdf", "FileName": "sample.pdf" } ], "Desks": [] }""");

        Assert.Equal(second, dto.Sources[0].Path);
    }

    [Fact]
    public async Task A_file_not_uploaded_in_this_session_is_left_for_Arrange_to_skip_and_name()
    {
        var dto = await OpenAsync("""{ "Sources": [ { "Index": 0, "Path": "sample.pdf", "FileName": "sample.pdf" } ], "Desks": [ { "Name": "D", "Pages": [ { "SourcePath": "sample.pdf", "SourceName": "sample.pdf" } ] } ] }""");

        Assert.Equal(string.Empty, dto.Sources[0].Path);
        Assert.Equal("sample.pdf", dto.Sources[0].FileName);   // Arrange says which file to upload again
    }

    [Fact]
    public async Task Desks_kept_on_the_server_keep_their_own_paths()
    {
        var pdf = Upload("u1", "sample.pdf");
        var withPaths = new SessionService(new ChuvadiReader.Web.Platform.SessionAppPaths(_space), new PortalSessionFiles(_space));

        await withPaths.KeepDesksAsync(Session(pdf));
        var back = await withPaths.LoadKeptDesksAsync();

        Assert.Equal(pdf, back!.Sources[0].Path);
    }
}
