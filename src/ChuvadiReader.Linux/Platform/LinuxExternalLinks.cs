using System.Diagnostics;
using ChuvadiReader.Core.Window;

namespace ChuvadiReader.Linux.Platform;

/// <summary>Opens http, https and mailto links with the desktop's default handler (xdg-open,
/// part of every Ubuntu desktop).</summary>
public sealed class LinuxExternalLinks : IExternalLinks
{
    public bool IsAvailable => true;

    /// <summary>The opener (xdg-open; the tests give a stand-in).</summary>
    public string Opener { get; init; } = "xdg-open";

    /// <summary>How long to wait for the opener's answer; one still running then has handed the link on.</summary>
    public TimeSpan AnswerWithin { get; init; } = TimeSpan.FromSeconds(10);

    /// <summary>Opens <paramref name="url"/> with the desktop's handler. True only when the opener says it worked
    /// (exit 0) or is still running after <see cref="AnswerWithin"/> (B-43: a failing xdg-open counted as success,
    /// so "Couldn't open …" never showed).</summary>
    public async Task<bool> OpenAsync(string url)
    {
        if (!IExternalLinks.IsAllowed(url))
        {
            return false;
        }

        try
        {
            var psi = new ProcessStartInfo(Opener) { UseShellExecute = false };
            psi.ArgumentList.Add(url);
            using var p = Process.Start(psi);
            if (p is null)
            {
                return false;
            }

            using var wait = new CancellationTokenSource(AnswerWithin);
            try
            {
                await p.WaitForExitAsync(wait.Token).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                return true;   // still running: the desktop has it
            }

            return p.ExitCode == 0;
        }
        catch
        {
            return false;
        }
    }
}
