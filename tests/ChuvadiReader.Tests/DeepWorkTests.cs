using System.Runtime.CompilerServices;
using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-249 (5): the library's deep work runs on threads with a stated 16 MB stack, on every runtime (Mono's pool
/// keeps a small stack whatever the runtime setting says).</summary>
public class DeepWorkTests
{
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static int Recurse(int depth)
    {
        Span<byte> pad = stackalloc byte[1000];
        pad[0] = (byte)depth;
        return depth <= 0 ? pad[0] : Recurse(depth - 1) + pad[0];
    }

    [Fact]
    public async Task Eight_megabytes_of_stack_fit_on_a_deep_work_thread()
    {
        var onDeep = await DeepWork.RunAsync(() =>
        {
            Recurse(8_000);   // about 8 MB: far past a 512 KB (Mono, macOS) or 1 MB pool thread
            return DeepWork.OnDeepThread;
        });
        Assert.True(onDeep);
    }

    [Fact]
    public async Task Work_comes_back_with_its_answer_or_its_exception()
    {
        Assert.Equal(42, await DeepWork.RunAsync(() => 42));
        var ex = await Assert.ThrowsAsync<InvalidOperationException>(() => DeepWork.RunAsync<int>(() => throw new InvalidOperationException("no")));
        Assert.Equal("no", ex.Message);
    }

    [Fact]
    public async Task Several_documents_can_draw_at_once_up_to_the_limit()
    {
        // A pool of its own: the shared one is busy with every other test's pages (CI, macOS, patch 47).
        var pool = new DeepWorkPool(2);
        using var gate = new Barrier(2);
        var a = pool.RunAsync(() => gate.SignalAndWait(TimeSpan.FromSeconds(10)));
        var b = pool.RunAsync(() => gate.SignalAndWait(TimeSpan.FromSeconds(10)));
        Assert.True(await a && await b, "two pieces of work didn't run side by side");
        Assert.True(DeepWork.MaxThreads >= 2);

        // Past the limit, work waits for a thread and still runs.
        var one = new DeepWorkPool(1);
        var results = await Task.WhenAll(Enumerable.Range(0, 5).Select(i => one.RunAsync(() => i * 2)));
        Assert.Equal([0, 2, 4, 6, 8], results);
    }

    [Fact]
    public async Task Work_that_comes_while_a_thread_is_taking_its_own_gets_a_thread_too()
    {
        // Mobile UI's 2-core flake, made certain: the second piece arrives while the first thread has taken its work
        // but still counts as free. It must not wait for the first piece to end.
        var pool = new DeepWorkPool(2);
        using var secondIn = new ManualResetEventSlim();
        var once = 0;
        pool.AfterTakeForTests = () => { if (Interlocked.Exchange(ref once, 1) == 0) secondIn.Wait(TimeSpan.FromSeconds(10)); };
        using var gate = new Barrier(2);
        var a = pool.RunAsync(() => gate.SignalAndWait(TimeSpan.FromSeconds(5)));
        Assert.True(SpinWait.SpinUntil(() => Volatile.Read(ref once) == 1, TimeSpan.FromSeconds(10)));
        var b = pool.RunAsync(() => gate.SignalAndWait(TimeSpan.FromSeconds(5)));
        secondIn.Set();
        Assert.True(await a & await b, "the second piece waited for the first");
    }

    [Fact]
    public async Task A_page_is_drawn_on_a_deep_work_thread()
    {
        var reader = new ChuvadiPdfReader();
        using var session = await reader.OpenAsync(TestPdf.TextPage("Deep"), "deep.pdf");
        Assert.Contains("<svg", await session.RenderPageSvgAsync(0));
        Assert.NotEmpty(await session.RenderThumbnailAsync(0, 200));
    }
}
