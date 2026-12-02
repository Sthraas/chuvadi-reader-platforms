namespace ChuvadiReader.Core.Documents;

/// <summary>PS13 (D-236): the Settings choice "Name new files".</summary>
public enum NewFileNaming
{
    /// <summary>"-marked": each tool adds its own word (-edited, -stamped, -redacted, -pressed, " (signed)").</summary>
    ToolWord,

    /// <summary>"(copy)": every new file is "name (copy)".</summary>
    Copy,
}

/// <summary>PS13 (D-236): the one place the name of a new file is made, so the "Name new files" setting governs every
/// suffix the Reader writes. The source's own name is kept exactly as it is; only the ending is added.</summary>
public static class NewFileNames
{
    /// <summary>The words each tool adds under <see cref="NewFileNaming.ToolWord"/>.</summary>
    public const string Edited = "-edited", Stamped = "-stamped", Redacted = "-redacted", Pressed = "-pressed", Signed = " (signed)";

    /// <summary>The name without its extension: the source's own name with the chosen ending.</summary>
    public static string Stem(string sourcePath, string toolWord, NewFileNaming naming) =>
        Path.GetFileNameWithoutExtension(sourcePath) + (naming == NewFileNaming.Copy ? " (copy)" : toolWord);

    /// <summary>The suggested file name, with <paramref name="extension"/> (no dot).</summary>
    public static string Suggest(string sourcePath, string toolWord, NewFileNaming naming, string extension = "pdf") =>
        Stem(sourcePath, toolWord, naming) + "." + extension;
}
