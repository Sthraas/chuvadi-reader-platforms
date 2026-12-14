using ChuvadiReader.Core.Engine;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Android's engine proofs (run 113): an engine that ended for memory, then a new engine that crashes. The
/// second stop is "stopped" (the reader stopped), not "memory": the reason comes from the dying engine's own last
/// words, never the one before.</summary>
public class EngineReasonPerEngineTests
{
    [Fact]
    public async Task A_crash_after_a_memory_stop_is_said_as_a_crash()
    {
        var host = new SequenceHost(["Out of memory: the engine used 900 MB (stop at 768 MB)", ""]);
        using var engine = new EngineConnection(host, new EngineStart(0, 0, "view"));
        var first = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "a.pdf"));
        Assert.Equal("memory", first.Reason);

        var second = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(20), "b.pdf"));
        Assert.Equal("stopped", second.Reason);
    }

    /// <summary>Each start gives an engine that answers nothing and dies, saying the next line as its last words.</summary>
    private sealed class SequenceHost(string[] lastWords) : IParseEngineHost
    {
        private int _next;

        public bool HasEngine => true;

        public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default) =>
            Task.FromResult<IEngineProcess>(new Dying(lastWords[Math.Min(_next++, lastWords.Length - 1)]));
    }

    private sealed class Dying : IEngineProcess
    {
        private readonly TaskCompletionSource _exited = new();

        public Dying(string lastWords)
        {
            Errors = new StringReader(lastWords);
            Output = new UntilEnded(_exited.Task);
            if (lastWords.Length == 0) _exited.TrySetResult();   // a crash: gone with no words, its pipe closes
        }

        public Stream Input { get; } = new MemoryStream();

        /// <summary>No answer: the read ends only when the engine does, as a pipe's does.</summary>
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
