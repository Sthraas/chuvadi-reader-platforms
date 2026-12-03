namespace ChuvadiReader.Core.Documents;

/// <summary>PS13 (D-236): the Settings choice "Name new files".</summary>
public enum NewFileNaming
{
    /// <summary>"-marked": each tool adds its own word (-edited, -stamped, -redacted, -pressed, " (signed)").</summary>
    ToolWord,

    /// <summary>"(copy)": every new file is "name (copy)".</summary>
    Copy,

    /// <summary>"Ask" (D-239 1): the save dialog suggests the file's own name and the person names the new file;
    /// choosing the source itself is refused with "Choose another name". A tool with no dialog (Press) keeps its word.</summary>
    Ask,
}

/// <summary>PS13 (D-236): the one place the name of a new file is made, so the "Name new files" setting governs every
/// suffix the Reader writes. The source's own name is kept exactly as it is; only the ending is added.</summary>
public static class NewFileNames
{
    /// <summary>The words each tool adds under <see cref="NewFileNaming.ToolWord"/>.</summary>
    public const string Edited = "-edited", Stamped = "-stamped", Redacted = "-redacted", Pressed = "-pressed", Signed = " (signed)";

    /// <summary>Said when, under <see cref="NewFileNaming.Ask"/>, the save dialog's choice is the source itself (D-239 1).</summary>
    public const string ChooseAnother = "Choose another name";

    /// <summary>The name without its extension: the source's own name with the chosen ending (none under
    /// <see cref="NewFileNaming.Ask"/>, where the dialog asks).</summary>
    public static string Stem(string sourcePath, string toolWord, NewFileNaming naming) =>
        Path.GetFileNameWithoutExtension(sourcePath) + naming switch
        {
            NewFileNaming.Copy => " (copy)",
            NewFileNaming.Ask => string.Empty,
            _ => toolWord,
        };

    /// <summary>The name a tool with no save dialog writes under: "Ask" has nobody to ask, so the tool's word.</summary>
    public static NewFileNaming WithoutDialog(NewFileNaming naming) => naming == NewFileNaming.Ask ? NewFileNaming.ToolWord : naming;

    /// <summary>D-239 1: under <see cref="NewFileNaming.Ask"/>, true when the dialog's choice is the source itself
    /// (the new file must not land on it).</summary>
    public static bool RefusedAsSource(NewFileNaming naming, string sourcePath, string chosenPath) =>
        naming == NewFileNaming.Ask &&
        string.Equals(Path.GetFullPath(sourcePath), Path.GetFullPath(chosenPath),
            OperatingSystem.IsWindows() || OperatingSystem.IsMacOS() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal);

    /// <summary>The suggested file name, with <paramref name="extension"/> (no dot).</summary>
    public static string Suggest(string sourcePath, string toolWord, NewFileNaming naming, string extension = "pdf") =>
        Stem(sourcePath, toolWord, naming) + "." + extension;
}
