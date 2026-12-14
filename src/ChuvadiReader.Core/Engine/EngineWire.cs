using System.Buffers.Binary;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ChuvadiReader.Core.Engine;

/// <summary>
/// D-202, engine step 1: the wire between the app and the engine process. One request, one answer, in order. A frame
/// is [1 byte op or status][4 bytes length, little-endian][payload]. Requests and small answers are JSON (generated
/// code, so trimming keeps them); a drawn page is a JSON head followed by the page images' bytes. Nothing else crosses:
/// no objects and no shared memory, so a crash on one side can't corrupt the other.
/// </summary>
public static class EngineWire
{
    public const byte Ping = 1, Open = 2, Render = 3, Close = 4, Focus = 5, DropCache = 6, Layers = 7, Thumbnail = 8, Quit = 9;

    /// <summary>Engine step 2 (D-202): a Word document read in the engine; the answer is its <see cref="Documents.WordView"/>.</summary>
    public const byte LoadWord = 10;

    /// <summary>Engine step 2: an Excel workbook read in the engine; the answer is its <see cref="Documents.WorkbookView"/>,
    /// or nothing when the model is larger than the request allows (then it is read in the app until cells come by
    /// range, D-202 B1).</summary>
    public const byte LoadWorkbook = 11;

    /// <summary>Engine step 2 (D-202, with D-207's addition): text decoded, Markdown rendered and HTML sanitised in the
    /// engine; the answers are a <see cref="Documents.TextDocument"/> (without its lines: the app splits them),
    /// a <see cref="Documents.MarkdownRenderResult"/> and a <see cref="Documents.HtmlSanitizeResult"/>.</summary>
    public const byte LoadText = 12, RenderMarkdown = 13, SanitizeHtml = 14;

    /// <summary>D-202 B1, for a workbook too large to send whole: its rows, Find, a column and its text, asked of the
    /// workbook the engine keeps open; and letting it go.</summary>
    public const byte SheetRows = 15, SheetFind = 16, SheetColumn = 17, WorkbookText = 18, CloseWorkbook = 19;

    /// <summary>Step 3, piece 1: a small reader by name (<see cref="EngineReads"/>).</summary>
    public const byte RunReader = 20;

    /// <summary>Step 3, piece 2: a writing job by name (<see cref="EngineJobs"/>), in a short-lived engine of its own.</summary>
    public const byte RunJob = 21;

    /// <summary>Linux 36b: stop the document's running render (its tab closed). A control frame: read at once, beside the
    /// request being answered, and never answered itself, so requests and answers stay in step.</summary>
    public const byte Cancel = 22;

    /// <summary>The first byte of <see cref="LoadWorkbook"/>'s answer: the whole model follows, or the layout only (the
    /// cells stay in the engine under <see cref="WorkbookLayout.Id"/>).</summary>
    public const byte WholeModel = (byte)'W', LayoutOnly = (byte)'L';

    /// <summary>Testing only: recurse this deep on a thread-pool thread (proves the 16 MB stacks); allocate this
    /// many MB and hold it (proves the heap cap); spin this many ms (proves the time limit).</summary>
    public const byte TestDepth = 60, TestAllocate = 61, TestSpin = 62, TestCrash = 63, TestNativeAllocate = 64;

    public const byte Ok = 0x80, Failed = 0x81;

    /// <summary>The largest frame either side accepts (a drawn page is at most a few MB; images by address).</summary>
    public const int MaxFrame = 256 * 1024 * 1024;

    /// <summary>Requests that carry a whole file (a job's; B-45: a viewer's, read by the app), read up to
    /// <see cref="MaxJobFrame"/>: the file's own limits apply before it is sent.</summary>
    public static bool CarriesFile(byte code) => code is RunJob or LoadWord or LoadWorkbook or LoadText;

    /// <summary>The largest frame a writing job's engine may send back: a bound file, as large as the app itself could
    /// hold it (step 3, piece 3).</summary>
    public static readonly int MaxJobFrame = Array.MaxLength;

    public static void Write(Stream s, byte code, ReadOnlySpan<byte> payload)
    {
        Span<byte> head = stackalloc byte[5];
        head[0] = code;
        BinaryPrimitives.WriteInt32LittleEndian(head[1..], payload.Length);
        s.Write(head);
        s.Write(payload);
        s.Flush();
    }

    public static void WriteJson<T>(Stream s, byte code, T value) =>
        Write(s, code, JsonSerializer.SerializeToUtf8Bytes(value, typeof(T), EngineJson.Default));

    public static T Read<T>(ReadOnlySpan<byte> payload) =>
        (T)(JsonSerializer.Deserialize(payload, typeof(T), EngineJson.Default) ?? throw new InvalidDataException("Empty engine message."));

    /// <summary>Null at the end of the stream (the other side has gone).</summary>
    public static (byte Code, byte[] Payload)? Read(Stream s) => Read(s, MaxFrame);

    /// <summary>As <see cref="Read(Stream)"/>, accepting frames up to <paramref name="max"/> bytes.</summary>
    public static (byte Code, byte[] Payload)? Read(Stream s, int max) => Read(s, _ => max);

    /// <summary>As <see cref="Read(Stream)"/>, accepting frames up to the size <paramref name="maxFor"/> gives for the
    /// frame's code (a writing job may carry a whole file).</summary>
    public static (byte Code, byte[] Payload)? Read(Stream s, Func<byte, int> maxFor)
    {
        Span<byte> head = stackalloc byte[5];
        if (!Fill(s, head)) return null;
        var n = BinaryPrimitives.ReadInt32LittleEndian(head[1..]);
        var max = maxFor(head[0]);
        if (n < 0 || n > max) throw new InvalidDataException($"Engine frame of {n} bytes refused.");
        var payload = new byte[n];
        if (!Fill(s, payload)) return null;
        return (head[0], payload);
    }

    /// <summary>A drawn page: [4 bytes head length][JSON head][each image's bytes, in the head's order].</summary>
    public static byte[] PackPage(RenderReply head, IReadOnlyList<byte[]> images)
    {
        var json = JsonSerializer.SerializeToUtf8Bytes(head, EngineJson.Default.RenderReply);
        var total = 4 + json.Length + images.Sum(i => i.Length);
        var buffer = new byte[total];
        BinaryPrimitives.WriteInt32LittleEndian(buffer, json.Length);
        json.CopyTo(buffer, 4);
        var at = 4 + json.Length;
        foreach (var image in images)
        {
            image.CopyTo(buffer, at);
            at += image.Length;
        }

        return buffer;
    }

    public static (RenderReply Head, List<byte[]> Images) UnpackPage(byte[] payload)
    {
        var n = BinaryPrimitives.ReadInt32LittleEndian(payload);
        var head = JsonSerializer.Deserialize(payload.AsSpan(4, n), EngineJson.Default.RenderReply) ?? throw new InvalidDataException("Empty page.");
        var images = new List<byte[]>(head.Images.Length);
        var at = 4 + n;
        foreach (var part in head.Images)
        {
            images.Add(payload.AsSpan(at, part.Length).ToArray());
            at += part.Length;
        }

        return (head, images);
    }

    private static bool Fill(Stream s, Span<byte> buffer)
    {
        var got = 0;
        while (got < buffer.Length)
        {
            var n = s.Read(buffer[got..]);
            if (n == 0) return false;
            got += n;
        }

        return true;
    }
}

public sealed record OpenRequest(string Path, string FileName, string? Password, bool Transparent);

public sealed record LayerDto(string Id, string Name, bool IsVisibleByDefault, bool IsVisible, bool IsLocked, string[] Intents, int GroupCount);

public sealed record OpenReply(
    int Id, string FileName, int PageCount, bool IsEncrypted, bool AllowsPrinting, bool IsXfaForm,
    LayerDto[] Layers, bool CanToggleLayers, int Generation);

public sealed record PageRequest(int Id, int Page);

/// <summary>D-226: a page as a small picture, at most <see cref="MaxPixels"/> on its longest side.</summary>
public sealed record ThumbnailRequest(int Id, int Page, int MaxPixels);

public sealed record FocusRequest(int Id, int? Page);

/// <summary>LayerId null with Reset: back to the file's own layers.</summary>
public sealed record LayerRequest(int Id, string? LayerId, bool Visible, bool Reset);

public sealed record LayersReply(LayerDto[] Layers, int Generation);

public sealed record ImagePart(string Token, int Length);

public sealed record RenderReply(string Svg, ImagePart[] Images);

public sealed record IdRequest(int Id);

public sealed record TestRequest(int Amount);

/// <summary>Why a request failed, by kind, so the app can say it as it does today: "password" (with Supplied),
/// "damaged", "notfound", "io", "memory", "failed".</summary>
public sealed record ErrorReply(string Kind, string Message, bool Supplied = false, string? Reason = null, string? Detail = null);

/// <summary>Engine step 2: a Word document to read, with the password given and whether the limits are a shared server's.</summary>
public sealed record WordRequest(string Path, string? Password, bool ServerSide);

/// <summary>Engine step 2: a workbook to read, with the culture Excel shows it in (the app's) and the largest model
/// to send back.</summary>
public sealed record WorkbookRequest(string Path, string? Password, string? Culture, long MaxBytes);

public sealed record TextRequest(string Path, int? CodePage, long MaxBytes);

/// <summary>D-202 B1: a workbook kept open in the engine, and its sheets' layout (no cells).</summary>
public sealed record WorkbookLayout(int Id, Documents.WorkbookView Book);

public sealed record SheetRequest(int Id, int Sheet, int From = 0, int To = 0, string? Query = null);

public sealed record CellList(List<Documents.SheetCell> Cells);

public sealed record HitList(int[] RowCol);

public sealed record TextAnswer(string Text);

public sealed record MarkupRequest(string Text, bool AllowRemoteImages, string? Highlight = null);

[JsonSourceGenerationOptions(PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase)]
[JsonSerializable(typeof(OpenRequest))]
[JsonSerializable(typeof(OpenReply))]
[JsonSerializable(typeof(PageRequest))]
[JsonSerializable(typeof(ThumbnailRequest))]
[JsonSerializable(typeof(FocusRequest))]
[JsonSerializable(typeof(LayerRequest))]
[JsonSerializable(typeof(LayersReply))]
[JsonSerializable(typeof(RenderReply))]
[JsonSerializable(typeof(IdRequest))]
[JsonSerializable(typeof(TestRequest))]
[JsonSerializable(typeof(ErrorReply))]
[JsonSerializable(typeof(WordRequest))]
[JsonSerializable(typeof(Documents.WordView))]
[JsonSerializable(typeof(WorkbookRequest))]
[JsonSerializable(typeof(Documents.WorkbookView))]
[JsonSerializable(typeof(TextRequest))]
[JsonSerializable(typeof(WorkbookLayout))]
[JsonSerializable(typeof(SheetRequest))]
[JsonSerializable(typeof(CellList))]
[JsonSerializable(typeof(HitList))]
[JsonSerializable(typeof(TextAnswer))]
[JsonSerializable(typeof(MarkupRequest))]
[JsonSerializable(typeof(Documents.TextDocument))]
[JsonSerializable(typeof(Documents.MarkdownRenderResult))]
[JsonSerializable(typeof(Documents.HtmlSanitizeResult))]
public sealed partial class EngineJson : JsonSerializerContext;

/// <summary>The engine needed a password the app didn't give, or a wrong one (the library's own exception can't be
/// made outside it). The tab asks for the password as it does for the library's.</summary>
public sealed class PasswordNeededException(bool supplied) : InvalidOperationException(supplied ? "The password is wrong." : "This file needs a password.")
{
    public bool PasswordSupplied { get; } = supplied;
}

/// <summary>The engine stopped while it was reading this file: a crash, too much memory, or too long.</summary>
public sealed class EngineStoppedException(string reason, string? fileName, int times = 1) : Exception(EngineStop.Why(reason))
{
    /// <summary>"time", "memory" or "stopped".</summary>
    public string Reason { get; } = reason;

    public string? FileName { get; } = fileName;

    /// <summary>How many times in this run this file has stopped the reader (2 or more: no loops).</summary>
    public int Times { get; } = times;
}

/// <summary>D-202: what a tab's bar says when its file stopped the reader (section 6 of the design).</summary>
public sealed record EngineStop(string Reason, bool EachTime)
{
    public static EngineStop From(EngineStoppedException ex) => new(ex.Reason, ex.Times >= 2);

    public const string Title = "This file stopped Chuvadi's reader. Your marks and changes are kept.";

    public const string EachTimeText = "This file stops the reader each time. It may be damaged or made to attack the reader.";

    /// <summary>The reason in plain words.</summary>
    public static string Why(string reason) => reason switch
    {
        "time" => "It took too long.",
        "memory" => "It needed too much memory.",
        _ => "The reader stopped while reading it.",
    };

    public string Text => EachTime ? EachTimeText : Title;

    /// <summary>B-44 (D-247 A): a Word, Excel, text, Markdown or web-page tab says only that the file stopped the
    /// reader; it has no marks or changes to keep.</summary>
    public const string ViewerTitle = "This file stopped Chuvadi's reader.";

    public string ViewerText => EachTime ? EachTimeText : ViewerTitle;

    public string Detail => Why(Reason);
}
