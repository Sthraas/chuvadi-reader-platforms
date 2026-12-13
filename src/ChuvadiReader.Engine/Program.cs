using System.Runtime.InteropServices;
using ChuvadiReader.Core.Engine;

namespace ChuvadiReader.Engine;

/// <summary>
/// D-202, engine step 1. Started by the app with its limits in the environment (D-219: DOTNET_GCHeapHardLimit for the
/// managed heap; DOTNET_DefaultStackSize = 16 MB, so every thread the runtime makes, the thread pool's included, has
/// room for the deepest file). Its first acts make a crash quick to notice and impossible to outlive the app.
/// </summary>
public static partial class Program
{
    public static int Main()
    {
        Quieten();
        var stdin = Console.OpenStandardInput();
        var stdout = Console.OpenStandardOutput();
        var tests = Environment.GetEnvironmentVariable("CHVD_ENGINE_TESTS") == "1";
        Exception? failed = null;
        var thread = new Thread(() =>
        {
            try { new EngineServer(tests).Serve(stdin, stdout); }
            catch (Exception ex) { failed = ex; }
        }, 16 * 1024 * 1024) { Name = "chuvadi-engine" };
        thread.Start();
        thread.Join();
        if (failed is not null)
        {
            Console.Error.WriteLine("Engine ended: " + failed.GetType().Name + ": " + failed.Message);
            return 1;
        }

        return 0;
    }

    /// <summary>Windows: no fault dialog and no error-reporting round (a dying process was held 5–7 s while it ran,
    /// section 12). Linux: the kernel ends the engine the moment the app dies (PR_SET_PDEATHSIG), and an engine whose
    /// app has already gone ends at once; and the whole process is capped (RLIMIT_DATA, E-1/D-240), as the Windows job
    /// object caps it: memory a library takes outside .NET counts too.</summary>
    private static void Quieten()
    {
        try
        {
            if (OperatingSystem.IsWindows())
            {
                const uint SEM_FAILCRITICALERRORS = 0x0001, SEM_NOGPFAULTERRORBOX = 0x0002, SEM_NOOPENFILEERRORBOX = 0x8000;
                SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX);
                const uint WER_FAULT_REPORTING_NO_UI = 0x20, WER_FAULT_REPORTING_FLAG_DISABLE_THREAD_SUSPENSION = 0x4;
                _ = WerSetFlags(WER_FAULT_REPORTING_NO_UI | WER_FAULT_REPORTING_FLAG_DISABLE_THREAD_SUSPENSION);
            }
            else if (OperatingSystem.IsLinux())
            {
                const int PR_SET_PDEATHSIG = 1, SIGKILL = 9;
                _ = prctl(PR_SET_PDEATHSIG, SIGKILL, 0, 0, 0);
                if (int.TryParse(Environment.GetEnvironmentVariable("CHVD_ENGINE_PARENT"), out var parent) && getppid() != parent)
                {
                    Environment.Exit(3);   // the app died before the line above took effect
                }

                // E-1 (D-240): D-219's hard cap on everything the engine reserves (heap, native, stacks). A request
                // past it fails as "memory" and the engine stays up. Measured: 786 MB at most on the heaviest UI steps.
                if (ulong.TryParse(Environment.GetEnvironmentVariable("CHVD_ENGINE_HARD_LIMIT"), out var hard) && hard > 0)
                {
                    const int RLIMIT_DATA = 2;
                    var limit = new RLimit { Current = hard, Max = hard };
                    _ = setrlimit(RLIMIT_DATA, ref limit);
                }
            }
        }
        catch (Exception ex) when (ex is DllNotFoundException or EntryPointNotFoundException)
        {
            // Not fatal: the app still watches the engine and ends it.
        }
    }

    [LibraryImport("kernel32.dll")]
    private static partial uint SetErrorMode(uint mode);

    [LibraryImport("kernel32.dll")]
    private static partial int WerSetFlags(uint flags);

    [LibraryImport("libc", SetLastError = true)]
    private static partial int prctl(int option, ulong arg2, ulong arg3, ulong arg4, ulong arg5);

    [LibraryImport("libc")]
    private static partial int getppid();

    [StructLayout(LayoutKind.Sequential)]
    private struct RLimit
    {
        public ulong Current;
        public ulong Max;
    }

    [LibraryImport("libc", SetLastError = true)]
    private static partial int setrlimit(int resource, ref RLimit limit);
}
