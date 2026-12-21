using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-202, engine step 1, pieces 3 and 4: a tab whose file stopped the reader gets the bar, is never reopened
/// by itself (no loops), and opens again only on Try again. The engine's password question is the same as the
/// library's.</summary>
public class EngineStoppedTabTests
{
    private sealed class Stopping : IPdfReader
    {
        public int Opens;
        public Func<Exception?> Next = () => null;

        public async Task<IPdfSession> OpenAsync(string path, string fileName, string? password = null, CancellationToken cancellationToken = default, bool transparentBackground = false)
        {
            Opens++;
            if (Next() is { } ex) throw ex;
            return await new ChuvadiPdfReader().OpenAsync(path, fileName, password, cancellationToken, transparentBackground);
        }
    }

    [Fact]
    public async Task A_stop_gives_the_bar_nothing_reopens_it_and_Try_again_does()
    {
        var reader = new Stopping { Next = () => new EngineStoppedException("time", "slow.pdf") };
        var tabs = new TabsService(reader, new MemoryStorage());
        var tab = await tabs.OpenAsync(TestPdf.TextPage("Slow"), "slow.pdf", DocumentFormat.Pdf);

        Assert.NotNull(tab.EngineStopped);
        Assert.Equal("It took too long.", tab.EngineStopped!.Detail);
        Assert.False(tab.EngineStopped.EachTime);
        Assert.Null(tab.Session);
        Assert.Null(tab.Error);   // not the "couldn't open" state

        var opens = reader.Opens;
        await tabs.ActivateAsync(tab.Id);   // switching to it doesn't open it again by itself
        Assert.Equal(opens, reader.Opens);

        reader.Next = () => null;
        await tabs.TryAgainAfterStopAsync(tab.Id);
        Assert.Null(tab.EngineStopped);
        Assert.NotNull(tab.Session);
    }

    [Fact]
    public async Task The_engines_password_question_is_the_password_card()
    {
        var reader = new Stopping { Next = () => new PasswordNeededException(supplied: true) };
        var tabs = new TabsService(reader, new MemoryStorage());
        var tab = await tabs.OpenAsync(TestPdf.TextPage("Locked"), "l.pdf", DocumentFormat.Pdf);
        Assert.True(tab.NeedsPassword);
        Assert.Equal(TabsService.WrongPassword, tab.PasswordError);
    }

    [Fact]
    public void The_bar_says_why_in_plain_words()
    {
        Assert.Equal("It needed too much memory.", EngineStop.From(new EngineStoppedException("memory", "m.pdf")).Detail);
        Assert.Equal("The reader stopped while reading it.", EngineStop.From(new EngineStoppedException("stopped", "s.pdf")).Detail);
        Assert.Equal(EngineStop.EachTimeText, EngineStop.From(new EngineStoppedException("stopped", "s.pdf", times: 2)).Text);
    }
}
