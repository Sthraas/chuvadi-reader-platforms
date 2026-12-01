namespace ChuvadiReader.Core.Reader;

/// <summary>
/// WT-34: how an Arrange session file the person keeps names the files its desks use, and which file one of
/// those names may open. A host without one (desktop) writes and opens full paths, as before. The portal
/// writes names only, so the server's folders never leave it, and opens a name only as a file the person
/// uploaded in this session (D-230), so a session file can never reach any other file on the server.
/// </summary>
public interface ISessionFiles
{
    /// <summary>What the session file says for a file the desks use.</summary>
    string ToFile(string path);

    /// <summary>The file to open for one a session file names, or null when there is none the host will open.
    /// <paramref name="stored"/> is what the file says (on the portal any path in it is never used as one);
    /// <paramref name="fileName"/> the name it gives, or empty for the host to take it from <paramref name="stored"/>.</summary>
    string? FromFile(string stored, string fileName);
}
