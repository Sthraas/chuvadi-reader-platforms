using System.Text.Json;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Platform;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>WT-34 (High, security) and D-230: on a host shared by many people (the portal) a session file is something
/// a person hands in, so Open session… never opens a path from it. Each PDF and picture is matched by its file name
/// to the person's own files, the skip line says which file to upload again, and the downloaded session file carries
/// no server paths. On the person's own device the paths are trusted, as before.</summary>
public class SessionSourcesTests
{
    /// <summary>The portal: the person's own uploads, newest first; paths are never trusted.</summary>
    private sealed class Portal(params string[] uploads) : ISessionSources
    {
        public bool TrustsPaths => false;

        public IReadOnlyList<string> PersonsFiles() => uploads;
    }

    // A 1 × 1 PNG.
    private static readonly byte[] Png = Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==");

    private static string Folder(string who)
    {
        var dir = Path.Combine(Path.GetTempPath(), "chvd-wt34-" + Guid.NewGuid().ToString("N"), who);
        Directory.CreateDirectory(dir);
        return dir;
    }

    private static string Put(string folder, string name, string text)
    {
        var path = Path.Combine(folder, name);
        File.Copy(TestPdf.TextPage(text), path);
        return path;
    }

    private static BenchService Bench(ISessionSources sources) =>
        new(new PlaceholderPdfReader(), new BenchComposer(), new ExportService(), sessionSources: sources);

    private static async Task<BenchSessionDto> SessionNaming(string pdfPath, string? imagePath = null)
    {
        // What a session file written on a trusted host looks like: real paths.
        var bench = Bench(new OwnSessionSources());
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(pdfPath, Path.GetFileName(pdfPath));
        bench.AddPageToDesk(desk.Id, idx, 0);
        if (imagePath is not null) bench.AddImageToDesk(desk.Id, imagePath);
        return bench.ExportSession();
    }

    [Fact]
    public async Task Another_persons_upload_named_by_path_is_never_opened()
    {
        var secret = Put(Folder("person-a"), "secret-of-a.pdf", "SECRET OF PERSON A");
        var session = await SessionNaming(secret);

        var b = Bench(new Portal());   // person B has uploaded nothing
        var result = await b.ImportSessionAsync(session);

        Assert.Empty(b.Sources);
        Assert.Equal(0, result.SourcesLoaded);
        Assert.Equal(1, result.SourcesMissing);
        Assert.Contains(BenchService.UploadAgainText("secret-of-a.pdf"), result.Warnings);
        Assert.DoesNotContain(b.Desks.SelectMany(d => d.Pages), p => p.SourcePath == secret);
    }

    [Fact]
    public async Task A_server_pdf_named_by_path_is_not_opened_and_the_answer_does_not_say_whether_it_exists()
    {
        var serverSide = Put(Folder("server"), "server-side.pdf", "SERVER");
        var exists = await Bench(new Portal()).ImportSessionAsync(await SessionNaming(serverSide));
        var gone = await SessionNaming(serverSide);
        File.Delete(serverSide);
        var missing = await Bench(new Portal()).ImportSessionAsync(gone);
        Assert.Equal(exists.Warnings, missing.Warnings);   // the same words, whether the path is there or not
    }

    [Fact]
    public async Task The_persons_own_upload_with_the_same_name_brings_the_pages_back()
    {
        var original = Put(Folder("earlier"), "text-13.pdf", "OLD COPY");
        var session = await SessionNaming(original);
        var mine = Put(Folder("person-b"), "text-13.pdf", "MY UPLOAD");

        var b = Bench(new Portal(mine));
        var result = await b.ImportSessionAsync(session);

        var src = Assert.Single(b.Sources);
        Assert.Equal(mine, src.Path);   // the person's own file, not the path in the session file
        Assert.Equal(1, result.SourcesLoaded);
        var page = Assert.Single(b.Desks.SelectMany(d => d.Pages));
        Assert.Equal(mine, page.SourcePath);
    }

    [Fact]
    public async Task Pictures_are_matched_the_same_way()
    {
        var pdf = Put(Folder("p"), "doc.pdf", "DOC");
        var othersPicture = Path.Combine(Folder("person-a"), "photo.png");
        File.WriteAllBytes(othersPicture, Png);
        var session = await SessionNaming(pdf, othersPicture);

        var mineDoc = Put(Folder("b"), "doc.pdf", "DOC");
        var none = await Bench(new Portal(mineDoc)).ImportSessionAsync(session);
        Assert.Contains(BenchService.UploadAgainText("photo.png"), none.Warnings);

        var myPicture = Path.Combine(Folder("b2"), "photo.png");
        File.WriteAllBytes(myPicture, Png);
        var b = Bench(new Portal(mineDoc, myPicture));
        await b.ImportSessionAsync(session);
        Assert.Equal(myPicture, Assert.Single(b.Desks.SelectMany(d => d.Pages), p => p.IsImage).ImagePath);
    }

    [Fact]
    public async Task The_downloaded_session_file_carries_no_server_paths_and_still_opens_again()
    {
        var folder = Folder("person-b");
        var mine = Put(folder, "text-13.pdf", "MINE");
        var picture = Path.Combine(folder, "photo.png");
        File.WriteAllBytes(picture, Png);
        var portal = new Portal(mine, picture);
        var bench = Bench(portal);
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(mine, "text-13.pdf");
        bench.AddPageToDesk(desk.Id, idx, 0);
        bench.AddImageToDesk(desk.Id, picture);

        var dto = bench.ExportSession();
        var json = JsonSerializer.Serialize(dto);
        Assert.DoesNotContain(folder.Replace("\\", "\\\\"), json);
        Assert.DoesNotContain(Path.GetTempPath().TrimEnd('/', '\\').Replace("\\", "\\\\"), json);
        Assert.Contains("text-13.pdf", json);

        var again = Bench(portal);
        var result = await again.ImportSessionAsync(JsonSerializer.Deserialize<BenchSessionDto>(json)!);
        Assert.Equal(1, result.SourcesLoaded);
        Assert.Equal(2, again.Desks.SelectMany(d => d.Pages).Count());
    }

    [Fact]
    public async Task On_the_persons_own_device_paths_are_trusted_as_before()
    {
        var pdf = Put(Folder("mine"), "mine.pdf", "MINE");
        var session = await SessionNaming(pdf);
        Assert.Equal(pdf, session.Sources[0].Path);

        var bench = Bench(new OwnSessionSources());
        var result = await bench.ImportSessionAsync(session);
        Assert.Equal(1, result.SourcesLoaded);
        Assert.Equal(pdf, Assert.Single(bench.Sources).Path);
    }
}
