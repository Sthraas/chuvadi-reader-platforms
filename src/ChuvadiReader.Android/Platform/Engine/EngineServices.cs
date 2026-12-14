using ChuvadiReader.Core.Engine;
using global::Android.App;
using global::Android.Content;
using global::Android.OS;
using AProcess = global::Android.OS.Process;

namespace ChuvadiReader.Android.Platform.Engine;

/// <summary>
/// D-202 step 4 (D1, D-249): the parse engine on Android is a service in a process of its own. The app binds it, hands
/// it three pipes over Binder (requests in, answers out, the engine's last words), and from then on the kit talks to
/// it as to the desktop's engine program: <see cref="EngineServer"/> on the pipes, nothing Android-specific in between.
/// <list type="bullet">
/// <item><c>:engine</c> is the long-lived viewing engine; <c>:tool1</c> and <c>:tool2</c> are writing jobs' engines
/// (A2: one per job; two at once, a third job waits for one to finish).</item>
/// <item>One engine per process life: when its input ends (the app quit it, or died) or it fails, the process ends
/// itself, so the next start is always a fresh process with nothing left over.</item>
/// <item>The process runs no Reader: <see cref="MainApplication"/> builds a bare MAUI app there
/// (<see cref="EngineProcess.IsEngine"/>).</item>
/// </list>
/// </summary>
public abstract class EngineServiceBase : Service
{
    public override IBinder OnBind(Intent? intent) => new EngineBinder();
}

[Service(Name = "in.chuvadi.reader.ViewEngine", Process = ":engine", Exported = false)]
public sealed class ViewEngineService : EngineServiceBase
{
}

[Service(Name = "in.chuvadi.reader.ToolEngine1", Process = ":tool1", Exported = false)]
public sealed class ToolEngine1Service : EngineServiceBase
{
}

[Service(Name = "in.chuvadi.reader.ToolEngine2", Process = ":tool2", Exported = false)]
public sealed class ToolEngine2Service : EngineServiceBase
{
}

/// <summary>Which process this is.</summary>
public static class EngineProcess
{
    /// <summary>True in an engine's process (<c>:engine</c>, <c>:tool1</c>, <c>:tool2</c>), where the Reader never starts.</summary>
    public static bool IsEngine
    {
        get
        {
            var name = global::Android.App.Application.ProcessName ?? string.Empty;
            return name.EndsWith(":engine", StringComparison.Ordinal) || name.Contains(":tool", StringComparison.Ordinal)
                || name.EndsWith(":probe", StringComparison.Ordinal);   // the D-202 measuring probe (test builds only)
        }
    }

    /// <summary>VmRSS of a process, in bytes; -1 when it can't be read. Only this process's own is readable on Android
    /// (run 104: another process of the same app reads as -1).</summary>
    public static long ResidentBytes(int pid)
    {
        try
        {
            foreach (var line in File.ReadLines($"/proc/{pid}/status"))
            {
                if (line.StartsWith("VmRSS:", StringComparison.Ordinal))
                {
                    return long.Parse(line[6..].Trim().Split(' ')[0], System.Globalization.CultureInfo.InvariantCulture) * 1024;
                }
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or FormatException)
        {
            // gone, or not ours
        }

        return -1;
    }
}

/// <summary>The engine's Binder: one transaction, <see cref="Start"/>, after which everything goes over the pipes.</summary>
internal sealed class EngineBinder : Binder
{
    /// <summary>In: the request pipe's read end, the answer pipe's write end, the last-words pipe's write end, 1 when the
    /// testing requests are honoured (test builds only), and the whole-process stop in bytes (0: none). Out: this
    /// process's id.</summary>
    public const int Start = 1;

    /// <summary>Test builds only: fills this many MB of memory outside the heap, every page written (the engine's own
    /// "native" test op writes one byte per block, which a resident-size stop can't see).</summary>
    public const int TestFillNative = 2;

    private static readonly List<IntPtr> Filled = [];

    private int _started;

    protected override bool OnTransact(int code, Parcel data, Parcel? reply, int flags)
    {
        if (code == TestFillNative && EngineProof.Allowed)
        {
            var mb = data.ReadInt();
            global::Android.Util.Log.Info("Chuvadi", $"Engine test fill {mb} MB from rss {EngineProcess.ResidentBytes(AProcess.MyPid()) >> 20} MB");
            try
            {
                var ones = new byte[1 << 20];
                Array.Fill(ones, (byte)1);
                for (var i = 0; i < mb; i++)
                {
                    var block = System.Runtime.InteropServices.Marshal.AllocHGlobal(1 << 20);
                    System.Runtime.InteropServices.Marshal.Copy(ones, 0, block, ones.Length);   // every page written: resident
                    lock (Filled) Filled.Add(block);
                }
            }
            catch (Exception ex)
            {
                global::Android.Util.Log.Warn("Chuvadi", $"Engine test fill stopped: {ex}");
            }

            reply!.WriteInt(mb);
            return true;
        }

        if (code != Start)
        {
            return base.OnTransact(code, data, reply, flags);
        }

        var requests = ReadFd(data);
        var answers = ReadFd(data);
        var lastWords = ReadFd(data);
        var tests = data.ReadInt() == 1 && EngineProof.Allowed;
        var stopBytes = data.ReadLong();
        if (Interlocked.Exchange(ref _started, 1) == 1)
        {
            // One engine per process life; a second start means the app lost track of this one.
            reply!.WriteInt(-1);
            return true;
        }

        // D-202 section 3: parsing on a thread with a 16 MB stack, whatever the platform's default.
        new Thread(() => Serve(requests, answers, lastWords, tests, stopBytes), 16 * 1024 * 1024) { Name = "chuvadi-engine", IsBackground = true }.Start();
        reply!.WriteInt(AProcess.MyPid());
        return true;
    }

    private static int ReadFd(Parcel data)
    {
        var pfd = (ParcelFileDescriptor)ParcelFileDescriptor.Creator!.CreateFromParcel(data)!;
        return pfd.DetachFd();
    }

    private static void Serve(int requests, int answers, int lastWords, bool tests, long stopBytes)
    {
        // Plain file descriptors on both ends: Java's stream wrappers moved pages at 1–4 MB/s (D-198 note, part 3).
        using var errors = new StreamWriter(Pipe(lastWords, FileAccess.Write)) { AutoFlush = true };
        if (stopBytes > 0)
        {
            new Thread(() => WatchMemory(errors, stopBytes)) { IsBackground = true, Name = "engine memory" }.Start();
        }

        try
        {
            using var input = Pipe(requests, FileAccess.Read);
            using var output = Pipe(answers, FileAccess.Write);
            new EngineServer(tests).Serve(input, output);
        }
        catch (Exception ex)
        {
            try
            {
                lock (errors) errors.WriteLine("Engine ended: " + ex.GetType().Name + ": " + ex.Message);
            }
            catch (IOException)
            {
                // the app is gone
            }
        }
        finally
        {
            // One engine per process life: nothing of this one is reused.
            AProcess.KillProcess(AProcess.MyPid());
        }
    }

    /// <summary>D-221's whole-process stop, kept by the engine on itself: Android doesn't let the app read another
    /// process's <c>/proc</c> (run 104: the app's watch read nothing), but a process can always read its own. Past the
    /// stop it says so in the runtime's words (the kit then reports "memory") and ends at once.</summary>
    private static void WatchMemory(StreamWriter errors, long stopBytes)
    {
        var reported = 0L;
        while (true)
        {
            var rss = EngineProcess.ResidentBytes(AProcess.MyPid());
            if (rss < 0)
            {
                global::Android.Util.Log.Warn("Chuvadi", "Engine memory stop: can't read this process's resident size; no stop");
                return;
            }

            if (rss - reported >= 128L << 20)
            {
                reported = rss;
                global::Android.Util.Log.Info("Chuvadi", $"Engine rss {rss >> 20} MB (stop {stopBytes >> 20} MB)");
            }

            if (rss > stopBytes)
            {
                try
                {
                    lock (errors) errors.WriteLine($"Out of memory: the engine used {rss >> 20} MB (stop at {stopBytes >> 20} MB)");
                }
                catch (IOException)
                {
                    // the app is gone
                }

                global::Android.Util.Log.Warn("Chuvadi", $"Engine used {rss >> 20} MB, past the stop at {stopBytes >> 20} MB: ending");
                AProcess.KillProcess(AProcess.MyPid());
                return;
            }

            Thread.Sleep(AndroidParseEngineHost.WatchEvery);
        }
    }

    private static FileStream Pipe(int fd, FileAccess access) =>
        new(new Microsoft.Win32.SafeHandles.SafeFileHandle((IntPtr)fd, ownsHandle: true), access, bufferSize: 0);
}

/// <summary>The engine process's MAUI app: no window, no Blazor, no Chuvadi services (MainApplication builds it there).</summary>
internal sealed class EngineApp : Microsoft.Maui.Controls.Application
{
}
