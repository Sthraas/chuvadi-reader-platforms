using ChuvadiReader.Core.Reader;
using ChuvadiReader.Platform;
using global::Android.Provider;
using AUri = global::Android.Net.Uri;

namespace ChuvadiReader.Android.Platform;

/// <summary>
/// Sends a file Chuvadi has written at a working path back to the document or folder the person
/// chose (Foundation's IFileWriteBack; the Ui calls it through <c>WriteBack.DeliverOrThrowAsync</c> after
/// every save). Three cases:
/// <list type="bullet">
/// <item>a file linked to a document (opened, or chosen with Save as): the URI is truncated and rewritten ("wt");</item>
/// <item>a folder from the folder picker (Export pages, Scatter, Split to a folder, Press): every file under it,
/// subfolders included, is created in the chosen folder or replaces its namesake there;</item>
/// <item>a file inside such a folder (a save into the default save folder): that file alone, at its place in it.</item>
/// </list>
/// AT-34, AT-35 (BUG-23, BUG-24 on Android): the tab works on the app's own copy, which nothing else changes, so
/// Foundation's SourceGuard can't see the person's document. Before writing back into an opened document this checks
/// that the document still holds what was imported (its size, then the SHA-256 of its bytes). If it was replaced or
/// is gone, nothing is written, and Foundation's <see cref="SourceChangedException"/> carries its own sentence to the
/// Reader, which offers Save as.
/// </summary>
public sealed class AndroidFileWriteBack : IFileWriteBack
{
    private const int CopyBufferBytes = 81920;

    private readonly DocumentLinks _links;

    public AndroidFileWriteBack(DocumentLinks links) => _links = links;

    public bool IsNeeded => true;

    public Task<WriteBackResult> CommitAsync(string localPath, CancellationToken ct = default)
        => Task.Run(() => Commit(localPath, ct), ct);

    /// <summary>
    /// P-11 (IFileWriteBack.CheckSourceAsync, once Foundation takes it): before a save writes into an opened document,
    /// the same check CommitAsync makes, done first, so a refused save writes nothing, not even the working copy.
    /// CommitAsync still checks again (the document can change between the two).
    /// </summary>
    public Task CheckSourceAsync(string localPath, CancellationToken ct = default) => Task.Run(() =>
    {
        if (_links.FindOwner(localPath) is not { Link: { IsTree: false, Content: { } imported } link }
            || global::Android.App.Application.Context.ContentResolver is not { } resolver
            || AUri.Parse(link.Uri) is not { } uri)
        {
            return;   // not an opened document, or one only just made with Save as: nothing to compare
        }

        CheckStillImported(resolver, uri, imported, ct);
    }, ct);

    private WriteBackResult Commit(string localPath, CancellationToken ct)
    {
        var owner = _links.FindOwner(localPath);
        if (owner is null)
        {
            // Not a picked or opened document, nor inside a picked folder (an internal scratch file): nothing to send.
            return WriteBackResult.NotNeeded;
        }

        var (linkedPath, link) = owner.Value;

        var resolver = global::Android.App.Application.Context.ContentResolver;
        var uri = AUri.Parse(link.Uri);
        if (resolver is null || uri is null)
        {
            return new WriteBackResult(WriteBackOutcome.Failed, "Couldn't reach Android's storage.");
        }

        try
        {
            if (!link.IsTree)
            {
                if (link.Content is { } imported)
                {
                    CheckStillImported(resolver, uri, imported, ct);
                }

                var written = WriteSource(resolver, uri, localPath, ct);
                _links.SetContent(linkedPath, written);
                return new WriteBackResult(WriteBackOutcome.Done);
            }

            var root = DocumentsContract.BuildDocumentUriUsingTree(uri, DocumentsContract.GetTreeDocumentId(uri))
                ?? throw new IOException("The chosen folder is no longer available.");
            var full = Path.GetFullPath(localPath);
            var files = Directory.Exists(full)
                ? Directory.EnumerateFiles(full, "*", SearchOption.AllDirectories)
                : File.Exists(full) ? new[] { full } : Array.Empty<string>();
            foreach (var file in files.Where(f => !_links.IsUnchangedMirror(f)))
            {
                ct.ThrowIfCancellationRequested();
                var parts = Path.GetRelativePath(linkedPath, file).Split(Path.DirectorySeparatorChar);
                var parent = root;
                foreach (var folder in parts[..^1])
                {
                    parent = Child(resolver, uri, parent, folder, DocumentsContract.Document.MimeTypeDir)
                        ?? throw new IOException($"Couldn't make the folder {folder} in the chosen folder.");
                }

                var target = Child(resolver, uri, parent, parts[^1], MimeFor(parts[^1]))
                    ?? throw new IOException($"Couldn't create {parts[^1]} in the chosen folder.");
                WriteFile(resolver, target, file, ct);
            }

            return new WriteBackResult(WriteBackOutcome.Done);
        }
        catch (OperationCanceledException)
        {
            return new WriteBackResult(WriteBackOutcome.Cancelled);
        }
        catch (SourceChangedException)
        {
            throw;   // Foundation's own sentence and Save as (it is an IOException: never fold it into the catch below)
        }
        catch (Exception ex) when (link.IsTree && IsGone(ex))
        {
            return new WriteBackResult(WriteBackOutcome.Failed, FolderGoneMessage);
        }
        catch (Java.Lang.SecurityException)
        {
            return new WriteBackResult(WriteBackOutcome.Failed,
                "The app that shared this file allowed reading only. Use Save as to keep your changes.");
        }
        catch (Exception ex) when (ex is IOException or Java.IO.IOException or Java.Lang.IllegalArgumentException)
        {
            return new WriteBackResult(WriteBackOutcome.Failed, "Couldn't save to the original location: " + ex.Message);
        }
    }

    /// <summary>AT-35: said when a picked folder can't be written any more, instead of the system's exception text.</summary>
    public const string FolderGoneMessage =
        "The chosen folder isn't available any more: it was moved or deleted, or Chuvadi may no longer use it. Nothing more was saved there. Choose a folder again to save.";

    private static bool IsGone(Exception ex) =>
        ex is Java.IO.FileNotFoundException or System.IO.FileNotFoundException or Java.Lang.SecurityException;

    /// <summary>AT-34: throws unless the document still holds <paramref name="imported"/>. The size first (a cheap query),
    /// then the bytes' SHA-256, which is always right even where a provider reports no size or time.</summary>
    private static void CheckStillImported(global::Android.Content.ContentResolver resolver, AUri uri, Fingerprint imported, CancellationToken ct)
    {
        if (QuerySize(resolver, uri) is { } size && size != imported.Length)
        {
            throw new SourceChangedException(false, SourceGuard.ReplacedMessage);
        }

        Fingerprint now;
        try
        {
            now = Read(resolver, uri, ct);
        }
        catch (Exception ex) when (IsGone(ex))
        {
            throw new SourceChangedException(true, SourceGuard.MovedMessage);
        }

        if (now != imported)
        {
            throw new SourceChangedException(false, SourceGuard.ReplacedMessage);
        }
    }

    /// <summary>The document's size as its provider reports it, or null when it reports none (or no row).</summary>
    private static long? QuerySize(global::Android.Content.ContentResolver resolver, AUri uri)
    {
        try
        {
            using var cursor = resolver.Query(uri, [IOpenableColumns.Size], null, null, null);
            if (cursor is not null && cursor.MoveToFirst())
            {
                var index = cursor.GetColumnIndex(IOpenableColumns.Size);
                if (index >= 0 && !cursor.IsNull(index))
                {
                    return cursor.GetLong(index);
                }
            }
        }
        catch (Exception ex) when (ex is Java.Lang.Exception or IOException)
        {
            // No answer: the hash decides.
        }

        return null;
    }

    /// <summary>Reads the whole document for its fingerprint: through a file descriptor where the provider gives one
    /// (native reads; Java stream wrappers are far slower, see the D-202 probe), else through its stream.</summary>
    private static Fingerprint Read(global::Android.Content.ContentResolver resolver, AUri uri, CancellationToken ct)
    {
        global::Android.OS.ParcelFileDescriptor? pfd = null;
        try
        {
            pfd = resolver.OpenFileDescriptor(uri, "r");
        }
        catch (Java.Lang.UnsupportedOperationException)
        {
            // A stream-only provider.
        }

        if (pfd is not null)
        {
            using var file = new FileStream(new Microsoft.Win32.SafeHandles.SafeFileHandle((IntPtr)pfd.DetachFd(), true), FileAccess.Read, 0);
            pfd.Dispose();
            return Fingerprint.Copy(file, null, ct);
        }

        using var input = resolver.OpenInputStream(uri) ?? throw new System.IO.FileNotFoundException("No document at " + uri);
        return Fingerprint.Copy(input, null, ct);
    }

    /// <summary>Writes the working copy into the opened document and returns what it now holds. A document that is
    /// gone by now (deleted, or its grant ended with it) is Foundation's "isn't where it was opened from" (AT-35).</summary>
    private static Fingerprint WriteSource(global::Android.Content.ContentResolver resolver, AUri uri, string localPath, CancellationToken ct)
    {
        try
        {
            using var output = resolver.OpenOutputStream(uri, "wt") ?? throw new IOException("The destination refused the write.");
            using var input = File.OpenRead(localPath);
            var written = Fingerprint.Copy(input, output, ct);
            output.Flush();
            return written;
        }
        catch (Exception ex) when (ex is Java.IO.FileNotFoundException or System.IO.FileNotFoundException
                                   || (ex is Java.Lang.SecurityException && !Exists(resolver, uri)))
        {
            throw new SourceChangedException(true, SourceGuard.MovedMessage);
        }
    }

    private static bool Exists(global::Android.Content.ContentResolver resolver, AUri uri)
    {
        try
        {
            using var cursor = resolver.Query(uri, [IOpenableColumns.DisplayName], null, null, null);
            return cursor is not null && cursor.MoveToFirst();
        }
        catch (Exception ex) when (ex is Java.Lang.Exception or IOException)
        {
            return false;
        }
    }

    private static void WriteFile(global::Android.Content.ContentResolver resolver, AUri uri, string localPath, CancellationToken ct)
    {
        using var output = resolver.OpenOutputStream(uri, "wt") ?? throw new IOException("The destination refused the write.");
        using var input = File.OpenRead(localPath);
        var buffer = new byte[CopyBufferBytes];
        int read;
        while ((read = input.Read(buffer, 0, buffer.Length)) > 0)
        {
            ct.ThrowIfCancellationRequested();
            output.Write(buffer, 0, read);
        }

        output.Flush();
    }

    /// <summary>The named child of a folder in a picked tree: the existing one (so a save replaces its namesake
    /// rather than making "name (1)"), or a new one.</summary>
    private static AUri? Child(global::Android.Content.ContentResolver resolver, AUri tree, AUri parent, string name, string mime)
    {
        var children = DocumentsContract.BuildChildDocumentsUriUsingTree(tree, DocumentsContract.GetDocumentId(parent));
        if (children is not null)
        {
            using var cursor = resolver.Query(children,
                [DocumentsContract.Document.ColumnDocumentId, DocumentsContract.Document.ColumnDisplayName, DocumentsContract.Document.ColumnMimeType],
                null, null, null);
            while (cursor?.MoveToNext() == true)
            {
                var isDir = cursor.GetString(2) == DocumentsContract.Document.MimeTypeDir;
                if (cursor.GetString(1) == name && isDir == (mime == DocumentsContract.Document.MimeTypeDir))
                {
                    return DocumentsContract.BuildDocumentUriUsingTree(tree, cursor.GetString(0));
                }
            }
        }

        return DocumentsContract.CreateDocument(resolver, parent, mime, name);
    }

    private static string MimeFor(string name) => Path.GetExtension(name).ToLowerInvariant() switch
    {
        ".pdf" => DocumentTypes.Pdf,
        ".docx" => "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx" => "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".png" => "image/png",
        ".jpg" or ".jpeg" => "image/jpeg",
        ".json" => "application/json",
        ".txt" => "text/plain",
        _ => "application/octet-stream",
    };
}
