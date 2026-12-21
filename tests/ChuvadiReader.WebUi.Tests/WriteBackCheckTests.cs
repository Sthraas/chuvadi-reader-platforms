using ChuvadiReader.Core.Reader;
using ChuvadiReader.Platform;
using ChuvadiReader.Ui.Components.Platform;
using Xunit;

namespace ChuvadiReader.WebUi.Tests;

/// <summary>P-11 (AT-34): a save into the opened file asks the host first, so a refused save writes nothing at all.</summary>
public sealed class WriteBackCheckTests
{
    [Fact]
    public async Task A_host_that_finds_the_file_replaced_stops_the_save_with_SourceGuards_sentence()
    {
        var host = new Refusing(new SourceChangedException(false, SourceGuard.ReplacedMessage));

        var ex = await Assert.ThrowsAsync<SourceChangedException>(() => host.CheckSourceOrThrowAsync("/work/open/a.pdf"));

        Assert.False(ex.Missing);
        Assert.Equal(SourceGuard.ReplacedMessage, ex.Message);
        Assert.Equal(["/work/open/a.pdf"], host.Checked);
    }

    [Fact]
    public async Task A_host_that_finds_the_file_gone_says_it_moved()
    {
        var host = new Refusing(new SourceChangedException(true, SourceGuard.MovedMessage));

        var ex = await Assert.ThrowsAsync<SourceChangedException>(() => host.CheckSourceOrThrowAsync("/work/open/b.pdf"));

        Assert.True(ex.Missing);
        Assert.Equal(SourceGuard.MovedMessage, ex.Message);
    }

    [Fact]
    public async Task Desktop_hosts_have_nothing_to_check()
    {
        await new NoFileWriteBack().CheckSourceOrThrowAsync("C:/docs/a.pdf");   // returns, never throws
    }

    [Fact]
    public async Task A_host_without_its_own_check_lets_the_save_go_on()
    {
        IFileWriteBack host = new DeliversOnly();

        await host.CheckSourceOrThrowAsync("/work/open/c.pdf");   // the interface's default: nothing to add
    }

    [Fact]
    public async Task No_path_no_check()
    {
        var host = new Refusing(new SourceChangedException(false, SourceGuard.ReplacedMessage));

        await host.CheckSourceOrThrowAsync(null);
        await host.CheckSourceOrThrowAsync("  ");

        Assert.Empty(host.Checked);
    }

    private sealed class Refusing(Exception refusal) : IFileWriteBack
    {
        public List<string> Checked { get; } = [];

        public bool IsNeeded => true;

        public Task<WriteBackResult> CommitAsync(string localPath, CancellationToken ct = default)
            => Task.FromResult(new WriteBackResult(WriteBackOutcome.Done));

        public Task CheckSourceAsync(string localPath, CancellationToken ct = default)
        {
            Checked.Add(localPath);
            return Task.FromException(refusal);
        }
    }

    private sealed class DeliversOnly : IFileWriteBack
    {
        public bool IsNeeded => true;

        public Task<WriteBackResult> CommitAsync(string localPath, CancellationToken ct = default)
            => Task.FromResult(new WriteBackResult(WriteBackOutcome.Done));
    }
}
