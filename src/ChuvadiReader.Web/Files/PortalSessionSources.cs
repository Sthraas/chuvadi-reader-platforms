using ChuvadiReader.Platform;

namespace ChuvadiReader.Web.Files;

/// <summary>
/// WT-34 and D-230 on the portal (<see cref="ISessionSources"/>, patch 37). A session file is something the person
/// hands in, so no path in it is trusted: Arrange matches each file it names by file name to one of
/// <see cref="PersonsFiles"/>, and writes no paths into a session file for download. The person's files are what they
/// uploaded in this session, and only those: never another session's, another person's, or anything else on the server.
/// Scoped, one per connection.
/// </summary>
public sealed class PortalSessionSources : ISessionSources
{
    private static readonly EnumerationOptions Walk = new()
    {
        RecurseSubdirectories = true,
        AttributesToSkip = FileAttributes.ReparsePoint,   // a link could point out of the uploads; the portal makes none
        IgnoreInaccessible = true,
    };

    private readonly SessionSpace _space;

    public PortalSessionSources(SessionSpace space) => _space = space;

    public bool TrustsPaths => false;

    /// <summary>This session's uploads, newest first (D-230: of two uploads with one name, the later one).</summary>
    public IReadOnlyList<string> PersonsFiles()
    {
        string uploads;
        try
        {
            uploads = _space.Uploads;
        }
        catch (InvalidOperationException)
        {
            return [];   // no session space yet: nothing of the person's to match
        }

        if (!Directory.Exists(uploads))
        {
            return [];
        }

        try
        {
            return new DirectoryInfo(uploads).EnumerateFiles("*", Walk)
                .Where(f => SpaceLayout.IsInside(uploads, f.FullName))
                .OrderByDescending(f => f.LastWriteTimeUtc)
                .Select(f => f.FullName)
                .ToList();
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            return [];
        }
    }
}
