using ChuvadiReader.Core.Window;
using ChuvadiReader.Linux.Platform;
using Xunit;

namespace ChuvadiReader.Linux.Tests;

/// <summary>B-43: a link that escaped a viewer asks first (BUG-01), and an opener that fails says so.</summary>
public class LinkOutTests
{
    private sealed record Asked(string Text, bool IsError, string? Label, Func<Task>? Action);

    [Fact]
    public async Task An_escaped_link_asks_first_and_opens_only_on_Open()
    {
        var asked = new List<Asked>();
        var opened = new List<string>();
        var guard = new EscapedLinkGuard(IExternalLinks.IsAllowed, (t, e, l, a) => asked.Add(new(t, e, l, a)),
            url => { opened.Add(url); return Task.FromResult(true); });

        guard.OnLinkRequested("https://example.org/chvd-link-test");
        Assert.Empty(opened);   // nothing opens by itself
        var q = Assert.Single(asked);
        Assert.Equal("Open example.org/chvd-link-test in your browser?", q.Text);
        Assert.Equal("Open", q.Label);

        await q.Action!();
        Assert.Equal(["https://example.org/chvd-link-test"], opened);
        Assert.Single(asked);   // no error after a good open
    }

    [Fact]
    public async Task A_failed_open_says_it_could_not()
    {
        var asked = new List<Asked>();
        var guard = new EscapedLinkGuard(IExternalLinks.IsAllowed, (t, e, l, a) => asked.Add(new(t, e, l, a)), _ => Task.FromResult(false));
        guard.OnLinkRequested("mailto:someone@example.org");
        Assert.Equal("Open someone@example.org in your browser?", asked[0].Text);
        await asked[0].Action!();
        Assert.Equal(new Asked("Couldn't open someone@example.org.", true, null, null), asked[1]);
    }

    [Fact]
    public void A_link_not_allowed_out_is_dropped_without_a_question()
    {
        var asked = new List<Asked>();
        var guard = new EscapedLinkGuard(IExternalLinks.IsAllowed, (t, e, l, a) => asked.Add(new(t, e, l, a)), _ => Task.FromResult(true));
        guard.OnLinkRequested("file:///etc/passwd");
        guard.OnLinkRequested("javascript:alert(1)");
        Assert.Empty(asked);
    }

    [System.Runtime.Versioning.SupportedOSPlatform("linux")]
    private static string Opener(string body)
    {
        var path = Path.Combine(Path.GetTempPath(), $"chvd-opener-{Guid.NewGuid():N}.sh");
        File.WriteAllText(path, "#!/bin/sh\n" + body + "\n");
        File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        return path;
    }

    [Fact]
    [System.Runtime.Versioning.SupportedOSPlatform("linux")]
    public async Task The_opener_s_answer_decides()
    {
        Assert.True(await new LinuxExternalLinks { Opener = Opener("exit 0") }.OpenAsync("https://example.org/"));
        Assert.False(await new LinuxExternalLinks { Opener = Opener("exit 3") }.OpenAsync("https://example.org/"));   // xdg-open: tool not found
        Assert.False(await new LinuxExternalLinks { Opener = "/no/such/opener" }.OpenAsync("https://example.org/"));
        Assert.True(await new LinuxExternalLinks { Opener = Opener("sleep 5"), AnswerWithin = TimeSpan.FromMilliseconds(300) }.OpenAsync("https://example.org/"));
        Assert.False(await new LinuxExternalLinks { Opener = Opener("exit 0") }.OpenAsync("file:///etc/passwd"));
    }
}
