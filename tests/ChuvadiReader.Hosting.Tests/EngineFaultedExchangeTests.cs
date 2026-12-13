using ChuvadiReader.Core.Engine;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>B-46 (D-247 A): the engine dies while the app is still writing a request (Press sends the whole file, so
/// the window is wide). The write fails with "Broken pipe" before the process is seen to end; that is an engine stop,
/// said as one, never the raw "One or more errors occurred".</summary>
public class EngineFaultedExchangeTests
{
    [Fact]
    public async Task A_request_whose_write_fails_is_an_engine_stop()
    {
        var host = new BrokenPipeHost();
        using var engine = new EngineConnection(host, new EngineStart(0, 0, "tool"));
        var stopped = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.RunJob, new byte[4096], TimeSpan.FromSeconds(20), "big.pdf"));
        Assert.Equal("stopped", stopped.Reason);
        Assert.Equal("big.pdf", stopped.FileName);
        Assert.Equal(1, engine.Stops);   // counted, so the usual back-off applies
    }

    private sealed class BrokenPipeHost : IParseEngineHost
    {
        public bool HasEngine => true;

        public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default) => Task.FromResult<IEngineProcess>(new Dying());
    }

    /// <summary>Its input refuses every write; nothing else has noticed yet (no error line, not exited).</summary>
    private sealed class Dying : IEngineProcess
    {
        private readonly TaskCompletionSource _exited = new();

        public Stream Input { get; } = new BrokenPipe();

        public Stream Output { get; } = new MemoryStream();

        public TextReader Errors { get; } = new StringReader("");

        public Task Exited => _exited.Task;

        public void Kill() => _exited.TrySetResult();

        public void Dispose() => _exited.TrySetResult();
    }

    private sealed class BrokenPipe : Stream
    {
        public override bool CanRead => false;
        public override bool CanSeek => false;
        public override bool CanWrite => true;
        public override long Length => 0;
        public override long Position { get => 0; set { } }
        public override void Flush() => throw new IOException("Broken pipe");
        public override int Read(byte[] buffer, int offset, int count) => throw new NotSupportedException();
        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();
        public override void SetLength(long value) => throw new NotSupportedException();
        public override void Write(byte[] buffer, int offset, int count) => throw new IOException("Broken pipe");
        public override void Write(ReadOnlySpan<byte> buffer) => throw new IOException("Broken pipe");
    }
}
