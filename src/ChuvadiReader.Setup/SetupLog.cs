namespace ChuvadiReader.Setup;

/// <summary>%TEMP%\Chuvadi-Setup.log: what setup did, for when something goes wrong. Never holds document content.</summary>
internal static class SetupLog
{
    private static readonly object Gate = new();
    public static string Path { get; } = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "Chuvadi-Setup.log");

    public static void Write(string line)
    {
        try
        {
            lock (Gate) File.AppendAllText(Path, $"{DateTime.Now:yyyy-MM-dd HH:mm:ss} [{Environment.ProcessId}] {line}{Environment.NewLine}");
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }
}
