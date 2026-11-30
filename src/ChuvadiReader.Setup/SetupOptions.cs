namespace ChuvadiReader.Setup;

/// <summary>What the person (or a script) asked for on the command line.</summary>
/// <remarks>
/// Setup:     (nothing) shows the window; /quiet installs without one; /allusers installs for everyone (administrator);
///            /noopenwith leaves "Open with" alone.
/// Uninstall: /uninstall [/allusers] [/quiet] [/removesettings]. "Uninstall Chuvadi.exe" run with nothing uninstalls.
/// Inside:    /continue (the administrator copy goes straight to installing), /fromdir "…" and /tempcopy (the
///            uninstaller's copy in the temp folder, so the installed one can be deleted).
/// </remarks>
internal sealed record SetupOptions
{
    public bool Quiet { get; init; }
    public bool AllUsers { get; init; }
    public bool OpenWith { get; init; } = true;
    public bool Uninstall { get; init; }
    public bool RemoveSettings { get; init; }
    public bool Continue { get; init; }
    public bool TempCopy { get; init; }
    public string? FromDir { get; init; }
    public IReadOnlyList<string> Unknown { get; init; } = [];

    public static SetupOptions Parse(IEnumerable<string> args)
    {
        var o = new SetupOptions();
        var unknown = new List<string>();
        using var e = args.GetEnumerator();
        while (e.MoveNext())
        {
            var a = e.Current.Trim();
            var key = a.TrimStart('/', '-').ToLowerInvariant();
            switch (key)
            {
                case "quiet": case "q": case "silent": case "s": o = o with { Quiet = true }; break;
                case "allusers": o = o with { AllUsers = true }; break;
                case "noopenwith": o = o with { OpenWith = false }; break;
                case "uninstall": case "u": o = o with { Uninstall = true }; break;
                case "removesettings": o = o with { RemoveSettings = true }; break;
                case "keepsettings": o = o with { RemoveSettings = false }; break;
                case "continue": o = o with { Continue = true }; break;
                case "tempcopy": o = o with { TempCopy = true }; break;
                case "fromdir":
                    if (e.MoveNext()) o = o with { FromDir = e.Current };
                    break;
                default: unknown.Add(a); break;
            }
        }
        return o with { Unknown = unknown };
    }

    /// <summary>The arguments that carry these choices to a second copy of setup (administrator or temp copy).</summary>
    public string ToArguments()
    {
        var parts = new List<string>();
        if (Uninstall) parts.Add("/uninstall");
        if (AllUsers) parts.Add("/allusers");
        if (Quiet) parts.Add("/quiet");
        if (!OpenWith) parts.Add("/noopenwith");
        if (RemoveSettings) parts.Add("/removesettings");
        if (Continue) parts.Add("/continue");
        if (TempCopy) parts.Add("/tempcopy");
        if (FromDir is not null) { parts.Add("/fromdir"); parts.Add(Quote(FromDir)); }
        return string.Join(' ', parts);
    }

    internal static string Quote(string s) => "\"" + s.TrimEnd('\\') + "\"";
}
