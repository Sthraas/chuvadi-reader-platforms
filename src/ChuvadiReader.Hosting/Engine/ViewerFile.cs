using ChuvadiReader.Core.Documents;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// B-45 (D-247 B): the app reads a viewer file's bytes itself, with a cancel and a time limit, and sends them to the
/// engine to parse. A file that never delivers (a hung network share, a dying USB drive) then holds only its own tab:
/// the engine never waits on a disk, so every other file goes on opening. The engine stays the guard against what
/// the bytes contain.
/// </summary>
internal static class ViewerFile
{
    /// <summary>How long one file's read may take before it is given up (the engine's own open limit).</summary>
    public static TimeSpan Limit { get; set; } = EngineLimits.Open;

    /// <summary>The file's bytes, or <paramref name="tooLarge"/>'s refusal past <paramref name="maxBytes"/>. Cancelled
    /// (the tab closed, Stop opening, the viewer's own limit) it throws <see cref="OperationCanceledException"/> at once;
    /// past <see cref="Limit"/>, an <see cref="IOException"/> the viewer words as "couldn't read this file". A read
    /// stuck in the system is left behind on its thread pool thread; nothing waits for it.</summary>
    public static byte[] Read(string path, long maxBytes, Func<long, Exception> tooLarge, CancellationToken cancellationToken)
    {
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        limit.CancelAfter(Limit);
        var reading = Task.Run(() => ReadAll(path, maxBytes, tooLarge, limit.Token), CancellationToken.None);
        try
        {
            return reading.WaitAsync(limit.Token).GetAwaiter().GetResult();
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            _ = reading.ContinueWith(static t => _ = t.Exception, TaskContinuationOptions.OnlyOnFaulted);
            throw new IOException($"Reading the file took longer than {Limit.TotalSeconds:0} seconds. The drive or network share may not be answering.");
        }
        catch (OperationCanceledException)
        {
            _ = reading.ContinueWith(static t => _ = t.Exception, TaskContinuationOptions.OnlyOnFaulted);
            throw;
        }
    }

    private static byte[] ReadAll(string path, long maxBytes, Func<long, Exception> tooLarge, CancellationToken ct)
    {
        using var file = SharedRead.Open(path);   // shared, so a file open in Word or Excel still reads
        if (file.CanSeek && file.Length > maxBytes) throw tooLarge(file.Length);
        using var into = new MemoryStream(file.CanSeek ? (int)Math.Min(file.Length, int.MaxValue) : 0);
        var buffer = new byte[1 << 16];
        int n;
        while ((n = file.Read(buffer, 0, buffer.Length)) > 0)
        {
            ct.ThrowIfCancellationRequested();
            if (into.Length + n > maxBytes) throw tooLarge(into.Length + n);   // grew while read, or a pipe
            into.Write(buffer, 0, n);
        }

        return into.ToArray();
    }
}
