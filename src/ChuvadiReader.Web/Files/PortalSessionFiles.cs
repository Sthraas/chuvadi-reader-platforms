using ChuvadiReader.Core.Reader;

namespace ChuvadiReader.Web.Files;

/// <summary>
/// WT-34 and D-230 on the portal (<see cref="ISessionFiles"/>). A session file the person downloads names its
/// files by name only, so the server's folders (person key, session id) never leave the server. A session file
/// the person opens is theirs and may say anything, so no path in it is ever opened: each file it names is
/// looked for, by name, among the files the person uploaded in this session, and only there (D-230: upload the
/// PDF again, then open the session). Several uploads of the same name: the latest. Scoped, one per connection.
/// </summary>
public sealed class PortalSessionFiles : ISessionFiles
{
    private readonly SessionSpace _space;

    public PortalSessionFiles(SessionSpace space) => _space = space;

    public string ToFile(string path) => SpaceLayout.SafeFileName(path, string.Empty);

    public string? FromFile(string stored, string fileName)
    {
        var name = SpaceLayout.SafeFileName(string.IsNullOrWhiteSpace(fileName) ? stored : fileName, string.Empty);
        if (name.Length == 0)
        {
            return null;
        }

        var uploads = _space.Uploads;
        if (!Directory.Exists(uploads))
        {
            return null;
        }

        FileInfo? latest = null;
        try
        {
            foreach (var file in new DirectoryInfo(uploads).EnumerateFiles("*", new EnumerationOptions { RecurseSubdirectories = true, AttributesToSkip = FileAttributes.ReparsePoint, IgnoreInaccessible = true }))
            {
                if (string.Equals(file.Name, name, StringComparison.OrdinalIgnoreCase) && SpaceLayout.IsInside(uploads, file.FullName)
                    && (latest is null || file.LastWriteTimeUtc > latest.LastWriteTimeUtc))
                {
                    latest = file;
                }
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            return null;
        }

        return latest?.FullName;
    }
}
