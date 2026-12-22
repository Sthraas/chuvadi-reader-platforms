using System.Collections.Concurrent;

namespace ChuvadiReader.Core.Reader;

/// <summary>
/// D-249 (5), Mac's D-198 §0b item 2: the library's deep work (opening a PDF, drawing a page or a thumbnail) runs on
/// threads made with a stated 16 MB stack, not on the thread pool. On desktop .NET the engine's runtime setting gives
/// every thread 16 MB; Mono (Mac, Android) ignores that setting, and its pool threads keep their small default stack,
/// so a deeply nested page could overflow one: the engine on the Mac, and the whole app where there is no engine yet.
/// A stated stack works on every runtime. One code path, in the app and in the engine, on every host.
/// </summary>
/// <remarks>
/// At most <see cref="MaxThreads"/> threads, made as work arrives and kept (each document draws one page at a time
/// behind its own gate already, so this only bounds how many documents draw at once). Work always runs to its end;
/// its own token stops it, as before.
/// </remarks>
public static class DeepWork
{
    /// <summary>The stack every deep-work thread gets: room for the deepest file (D-202 section 3).</summary>
    public const int StackBytes = DeepWorkPool.StackBytes;

    /// <summary>How many documents may draw at once.</summary>
    public static readonly int MaxThreads = Math.Clamp(Environment.ProcessorCount, 2, 4);

    private static readonly DeepWorkPool Shared = new(MaxThreads);

    /// <summary>Runs <paramref name="work"/> on a deep-work thread and returns its result (or its exception).</summary>
    public static Task<T> RunAsync<T>(Func<T> work) => Shared.RunAsync(work);

    /// <summary>True on a deep-work thread (the tests ask).</summary>
    public static bool OnDeepThread => Thread.CurrentThread.Name == DeepWorkPool.ThreadName;
}

/// <summary>The threads behind <see cref="DeepWork"/>: one queue and up to <see cref="MaxThreads"/> threads with a
/// stated stack. Its own class so a test can have a pool nobody else is using (the shared one is busy with every
/// other test's pages).</summary>
public sealed class DeepWorkPool(int maxThreads)
{
    public const int StackBytes = 16 * 1024 * 1024;
    internal const string ThreadName = "chuvadi-deep-work";

    private readonly BlockingCollection<Action> _queue = new();
    private int _threads, _idle;   // _idle counts threads waiting for work, and threads just made (they will be)

    public int MaxThreads { get; } = Math.Max(1, maxThreads);

    public Task<T> RunAsync<T>(Func<T> work)
    {
        ArgumentNullException.ThrowIfNull(work);
        var done = new TaskCompletionSource<T>(TaskCreationOptions.RunContinuationsAsynchronously);
        _queue.Add(() =>
        {
            try { done.SetResult(work()); }
            catch (Exception ex) { done.SetException(ex); }
        });
        Grow();
        return done.Task;
    }

    // A new thread whenever more work waits than there are threads free to take it, up to the limit. Asking only
    // "is any thread idle?" let a second piece of work wait behind a busy one while a thread could have been made
    // (CI, macOS, patch 47).
    private void Grow()
    {
        while (true)
        {
            var threads = Volatile.Read(ref _threads);
            if (threads >= MaxThreads || _queue.Count <= Volatile.Read(ref _idle)) return;
            if (Interlocked.CompareExchange(ref _threads, threads + 1, threads) != threads) continue;
            Interlocked.Increment(ref _idle);   // counted as free from now, so the next look doesn't make another for the same work
            new Thread(Work, StackBytes) { IsBackground = true, Name = ThreadName }.Start();
        }
    }

    private void Work()
    {
        while (true)
        {
            RunNext();
            Interlocked.Increment(ref _idle);
        }
    }

    // Its own frame, so nothing of the work (its closure: the document, the page, the answer) stays referenced from
    // this thread while it waits for the next: a closed document must be free to go (MemoryAfterCloseTests).
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private void RunNext()
    {
        var next = _queue.Take();
        AfterTakeForTests?.Invoke();
        Interlocked.Decrement(ref _idle);
        // Work that came while this thread had taken its own but was still counted free saw no need for a thread
        // (Mobile UI, a 2-core box: two documents then drew one after the other). Look again now it is busy.
        Grow();
        next();
    }

    /// <summary>For tests: runs between a thread taking work and counting itself busy (the race above).</summary>
    internal Action? AfterTakeForTests { get; set; }
}
