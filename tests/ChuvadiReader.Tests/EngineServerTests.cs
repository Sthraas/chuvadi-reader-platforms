using System.IO.Pipes;
using ChuvadiReader.Core.Engine;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-202, engine step 1, piece 1: the engine's side of the wire, run in this process over pipes. The crash,
/// stack and heap proofs need a real engine process and live in the engine proof script.</summary>
public class EngineServerTests
{
    private sealed class Running : IDisposable
    {
        private readonly AnonymousPipeServerStream _toEngine = new(PipeDirection.Out);
        private readonly AnonymousPipeServerStream _fromEngine = new(PipeDirection.In);
        private readonly Thread _thread;

        public Running()
        {
            var input = new AnonymousPipeClientStream(PipeDirection.In, _toEngine.ClientSafePipeHandle);
            var output = new AnonymousPipeClientStream(PipeDirection.Out, _fromEngine.ClientSafePipeHandle);
            _thread = new Thread(() => new EngineServer().Serve(input, output), 16 * 1024 * 1024) { IsBackground = true };
            _thread.Start();
        }

        public (byte Code, byte[] Payload) Send(byte op, byte[] payload)
        {
            EngineWire.Write(_toEngine, op, payload);
            return EngineWire.Read(_fromEngine) ?? throw new EndOfStreamException();
        }

        public (byte Code, byte[] Payload) Send<T>(byte op, T value) =>
            Send(op, System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(value, typeof(T), EngineJson.Default));

        public void Dispose()
        {
            EngineWire.Write(_toEngine, EngineWire.Quit, []);
            _thread.Join(5000);
            _toEngine.Dispose();
            _fromEngine.Dispose();
        }
    }

    [Fact]
    public async Task A_pdf_opens_and_its_page_draws_the_same_as_in_the_app()
    {
        using var engine = new Running();
        Assert.Equal(EngineWire.Ok, engine.Send(EngineWire.Ping, []).Code);
        var path = TestPdf.TextPage("Engine page", 300, 300);

        var open = engine.Send(EngineWire.Open, new OpenRequest(path, "e.pdf", null, false));
        Assert.Equal(EngineWire.Ok, open.Code);
        var doc = EngineWire.Read<OpenReply>(open.Payload);
        Assert.Equal(1, doc.PageCount);
        Assert.Equal("e.pdf", doc.FileName);

        var page = engine.Send(EngineWire.Render, new PageRequest(doc.Id, 0));
        Assert.Equal(EngineWire.Ok, page.Code);
        var (head, images) = EngineWire.UnpackPage(page.Payload);
        Assert.Empty(images);

        // Pixel-identical starts here: the engine's SVG is the app's own reader's SVG for the same page.
        using var inApp = await new ChuvadiReader.Core.Reader.ChuvadiPdfReader().OpenAsync(path, "e.pdf");
        Assert.Equal(await inApp.RenderPageSvgAsync(0), head.Svg);

        Assert.Equal(EngineWire.Ok, engine.Send(EngineWire.Close, new IdRequest(doc.Id)).Code);
        Assert.Equal(EngineWire.Failed, engine.Send(EngineWire.Render, new PageRequest(doc.Id, 0)).Code);
    }

    [Fact]
    public void Failures_come_back_by_kind_and_the_engine_keeps_answering()
    {
        using var engine = new Running();
        var missing = engine.Send(EngineWire.Open, new OpenRequest("/no/such/file.pdf", "n.pdf", null, false));
        Assert.Equal(EngineWire.Failed, missing.Code);
        Assert.Equal("notfound", EngineWire.Read<ErrorReply>(missing.Payload).Kind);

        var junk = Path.Combine(Path.GetTempPath(), $"junk-{Guid.NewGuid():N}.pdf");
        File.WriteAllText(junk, "not a pdf at all");
        var damaged = engine.Send(EngineWire.Open, new OpenRequest(junk, "j.pdf", null, false));
        Assert.Equal(EngineWire.Failed, damaged.Code);
        Assert.Equal("damaged", EngineWire.Read<ErrorReply>(damaged.Payload).Kind);

        Assert.Equal(EngineWire.Ok, engine.Send(EngineWire.Ping, []).Code);
    }

    [Fact]
    public void A_locked_file_asks_for_its_password_and_says_whether_one_was_given()
    {
        using var engine = new Running();
        var path = Path.Combine(Path.GetTempPath(), $"locked-{Guid.NewGuid():N}.pdf");
        using (var d = Chuvadi.Pdf.Documents.PdfDocument.Open(TestPdf.TextPage("L")))
        using (var f = File.Create(path))
            d.Save(f, Chuvadi.Pdf.IO.EncryptionOptions.Aes256("pw", "own"));

        var none = EngineWire.Read<ErrorReply>(engine.Send(EngineWire.Open, new OpenRequest(path, "l.pdf", null, false)).Payload);
        Assert.Equal(("password", false), (none.Kind, none.Supplied));
        var wrong = EngineWire.Read<ErrorReply>(engine.Send(EngineWire.Open, new OpenRequest(path, "l.pdf", "nope", false)).Payload);
        Assert.Equal(("password", true), (wrong.Kind, wrong.Supplied));
        Assert.Equal(EngineWire.Ok, engine.Send(EngineWire.Open, new OpenRequest(path, "l.pdf", "pw", false)).Code);
    }

    [Fact]
    public void Testing_requests_are_refused_unless_the_engine_was_started_for_tests()
    {
        using var engine = new Running();
        Assert.Equal(EngineWire.Failed, engine.Send(EngineWire.TestCrash, new TestRequest(0)).Code);
        Assert.Equal(EngineWire.Ok, engine.Send(EngineWire.Ping, []).Code);   // still here
    }
}
