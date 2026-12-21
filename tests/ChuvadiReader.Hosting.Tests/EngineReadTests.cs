using System.Text;
using System.Text.Json;
using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.IO;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Engine step 3, piece 1 (D-202): the small readers run in the engine and give exactly the app's own answer,
/// a locked file included (the password given in the app goes with the request).</summary>
[Collection("PdfPasswords")]
public class EngineReadTests
{
    private static string Root() => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "..", ".."));

    private static string Fx(params string[] p) => Path.Combine([Root(), .. p]);

    private static ProcessParseEngineHost Host()
    {
        var config = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Name;
        return new ProcessParseEngineHost(Path.Combine(Root(), "src", "ChuvadiReader.Engine", "bin", config, "net10.0"));
    }

    private sealed class Owner : ChuvadiReader.Platform.IPageImageOwner
    {
        public string Current => "test";
    }

    private static string J<T>(T v, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> t) => JsonSerializer.Serialize(v, t);

    public static TheoryData<string> Files => new()
    {
        Fx("tools", "PixelProof", "fixtures", "rich.pdf"),
        Fx("tools", "PixelProof", "fixtures", "layered.pdf"),
        Fx("tests", "ChuvadiReader.Tests", "Fixtures", "Signing", "F08-signed-valid.pdf"),
        Fx("tests", "ChuvadiReader.Tests", "Fixtures", "Pdf", "inherited-cropbox.pdf"),
    };

    [Theory]
    [MemberData(nameof(Files))]
    public async Task Each_reader_in_the_engine_gives_the_apps_own_answer(string file)
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var views = new EngineViews(reader);
        var before = reader.Engine!.Requests;

        Assert.Equal(J(await new DocumentPropertiesService().ReadAsync(file), ReadJson.Default.DocProperties),
                     J(await new DocumentPropertiesService(views).ReadAsync(file), ReadJson.Default.DocProperties));
        Assert.Equal(J(new OutlineService().Read(file).ToList(), ReadJson.Default.ListBookmarkNode),
                     J(new OutlineService { Engine = views }.Read(file).ToList(), ReadJson.Default.ListBookmarkNode));
        Assert.Equal(J(new SignatureCheckService().Check(file), ReadJson.Default.SignatureCheckReport),
                     J(new SignatureCheckService(views).Check(file), ReadJson.Default.SignatureCheckReport));
        Assert.Equal(J(PageOperationCheck.Inspect(file), ReadJson.Default.PageOperationFile),
                     J(PageOperationCheck.Inspect(file, views), ReadJson.Default.PageOperationFile));
        Assert.True(reader.Engine.Requests - before >= 4, "the readers didn't go to the engine");
    }

    [Fact]
    public void Folder_search_and_page_count_in_the_engine_match_the_app()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var views = new EngineViews(reader);
        var file = Fx("tools", "PixelProof", "fixtures", "rich.pdf");
        var local = FolderSearchService.SearchFile(file, "rich.pdf", "e", 50, default);
        var remote = EngineReads.Ask(views, EngineReads.SearchFile, new SearchFileArgs(file, "rich.pdf", "e", 50), ReadJson.Default.SearchFileArgs, ReadJson.Default.ListSearchHit, [file])!;
        Assert.NotEmpty(local);
        Assert.Equal(J(local, ReadJson.Default.ListSearchHit), J(remote, ReadJson.Default.ListSearchHit));
        var count = EngineReads.Ask(views, EngineReads.PageCount, new PathArgs(file), ReadJson.Default.PathArgs, ReadJson.Default.PageCountAnswer, [file])!;
        using var doc = PdfDocument.Open(file);
        Assert.Equal(doc.PageCount, count.Pages);
    }

    [Fact]
    public async Task A_locked_file_is_read_in_the_engine_with_the_password_given_in_the_app()
    {
        PdfPasswords.ForgetAll();
        try
        {
            using var plain = PdfDocument.Open(Fx("tools", "PixelProof", "fixtures", "rich.pdf"));
            using var ms = new MemoryStream();
            plain.Save(ms, EncryptionOptions.Aes256("open-me", "own-" + Guid.NewGuid().ToString("N")));
            var locked = Path.Combine(Path.GetTempPath(), $"chvd-locked-{Guid.NewGuid():N}.pdf");
            File.WriteAllBytes(locked, ms.ToArray());
            PdfPasswords.Remember(locked, "open-me");

            using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
            var props = await new DocumentPropertiesService(new EngineViews(reader)).ReadAsync(locked);
            Assert.True(props.Encrypted);
            Assert.Equal(J(await new DocumentPropertiesService().ReadAsync(locked), ReadJson.Default.DocProperties), J(props, ReadJson.Default.DocProperties));
        }
        finally
        {
            PdfPasswords.ForgetAll();
        }
    }
}
