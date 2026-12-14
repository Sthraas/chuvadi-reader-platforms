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
    public const int StackBytes = 16 * 1024 * 1024;

    /// <summary>How many documents may draw at once.</summary>
    public static readonly int MaxThreads = Math.Clamp(Environment.ProcessorCount, 2, 4);

    private static readonly BlockingCollection<Action> Queue = new();
    private static int _threads, _idle;

    /// <summary>Runs <paramref name="work"/> on a deep-work thread and returns its result (or its exception).</summary>
    public static Task<T> RunAsync<T>(Func<T> work)
    {
        ArgumentNullException.ThrowIfNull(work);
        var done = new TaskCompletionSource<T>(TaskCreationOptions.RunContinuationsAsynchronously);
        Queue.Add(() =>
        {
            try { done.SetResult(work()); }
            catch (Exception ex) { done.SetException(ex); }
        });
        Grow();
        return done.Task;
    }

    /// <summary>True on a deep-work thread (the tests ask).</summary>
    public static bool OnDeepThread => Thread.CurrentThread.Name == ThreadName;

    private const string ThreadName = "chuvadi-deep-work";

    private static void Grow()
    {
        while (true)
        {
            var threads = Volatile.Read(ref _threads);
            if (Volatile.Read(ref _idle) > 0 || threads >= MaxThreads) return;
            if (Interlocked.CompareExchange(ref _threads, threads + 1, threads) != threads) continue;
            new Thread(Work, StackBytes) { IsBackground = true, Name = ThreadName }.Start();
            return;
        }
    }

    private static void Work()
    {
        while (true)
        {
            Interlocked.Increment(ref _idle);
            RunNext();
        }
    }

    // Its own frame, so nothing of the work (its closure: the document, the page, the answer) stays referenced from
    // this thread while it waits for the next: a closed document must be free to go (MemoryAfterCloseTests).
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static void RunNext()
    {
        var next = Queue.Take();
        Interlocked.Decrement(ref _idle);
        next();
    }
}
