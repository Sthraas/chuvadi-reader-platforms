using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>WT-34: <see cref="ISessionFiles"/> decides how a session file the person keeps names its files and
/// which file a name in one may open. Without it (desktop) full paths go in and come out unchanged.</summary>
public sealed class SessionFilesHookTests : IDisposable
{
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "chvd-sessfiles-" + Guid.NewGuid().ToString("N"));

    public SessionFilesHookTests() => Directory.CreateDirectory(_dir);

    public void Dispose()
    {
        try { Directory.Delete(_dir, recursive: true); } catch (IOException) { }
    }

    private sealed class Names : ISessionFiles
    {
        public List<(string Stored, string Name)> Asked { get; } = new();

        public string ToFile(string path) => "name:" + Path.GetFileName(path);

        public string? FromFile(string stored, string fileName)
        {
            Asked.Add((stored, fileName));
            return stored == "name:a.pdf" ? "/found/a.pdf" : null;
        }
    }

    private static BenchSessionDto Session() => new()
    {
        Sources = { new SessionSourceDto { Index = 0, Path = "/server/x/a.pdf", FileName = "a.pdf" }, new SessionSourceDto { Index = 1, Path = "/server/y/b.pdf", FileName = "b.pdf" } },
        Desks =
        {
            new SessionDeskDto
            {
                Pages =
                {
                    new SessionPageDto { SourcePath = "/server/x/a.pdf", SourceName = "a.pdf" },
                    new SessionPageDto { SourcePath = "/server/y/b.pdf", SourceName = "b.pdf" },
                    new SessionPageDto { IsImage = true, ImagePath = "/server/z/c.png" },
                    new SessionPageDto { IsBlank = true },
                },
            },
        },
    };

    [Fact]
    public async Task Saving_and_opening_go_through_the_host_and_unknown_files_come_back_empty()
    {
        var names = new Names();
        var sessions = new SessionService(null, names);
        var file = Path.Combine(_dir, "s.json");

        await sessions.SaveSessionAsync(file, Session());
        var text = await File.ReadAllTextAsync(file);
        Assert.DoesNotContain("/server/", text, StringComparison.Ordinal);

        var back = await sessions.LoadSessionAsync(file);
        Assert.Equal(["/found/a.pdf", ""], back.Sources.Select(s => s.Path));
        Assert.Equal("b.pdf", back.Sources[1].FileName);
        var pages = back.Desks[0].Pages;
        Assert.Equal("/found/a.pdf", pages[0].SourcePath);
        Assert.Equal(string.Empty, pages[1].SourcePath);
        Assert.Null(pages[2].ImagePath);
        Assert.Equal(string.Empty, pages[3].SourcePath);
        Assert.Contains(("name:c.png", string.Empty), names.Asked);
    }

    [Fact]
    public async Task Without_a_host_rule_full_paths_go_in_and_come_out_as_before()
    {
        var sessions = new SessionService();
        var file = Path.Combine(_dir, "s.json");

        await sessions.SaveSessionAsync(file, Session());
        var back = await sessions.LoadSessionAsync(file);

        Assert.Equal(["/server/x/a.pdf", "/server/y/b.pdf"], back.Sources.Select(s => s.Path));
        Assert.Equal("/server/z/c.png", back.Desks[0].Pages[2].ImagePath);
    }

    [Fact]
    public async Task An_opened_session_with_missing_lists_is_read_without_failing()
    {
        var sessions = new SessionService(null, new Names());
        var file = Path.Combine(_dir, "s.json");
        await File.WriteAllTextAsync(file, """{ "Sources": null, "Desks": [ { "Name": "D", "Pages": null } ] }""");

        var back = await sessions.LoadSessionAsync(file);

        Assert.Empty(back.Sources);
        Assert.Empty(back.Desks[0].Pages);
    }
}
