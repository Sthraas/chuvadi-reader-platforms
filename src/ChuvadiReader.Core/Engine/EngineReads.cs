using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.Json.Serialization.Metadata;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;

namespace ChuvadiReader.Core.Engine;

/// <summary>The passwords given for a file in this run (open and permissions), sent with a read so the engine can open it.</summary>
public sealed record PasswordPair(string? Open, string? Owner);

/// <summary>Engine step 3, piece 1 (D-202): a small reader run in the viewing engine, by name, with its arguments as
/// JSON and the passwords already given for its files.</summary>
public sealed record ReadRequest(string Name, string Args, Dictionary<string, PasswordPair> Passwords);

public sealed record PathArgs(string Path);

public sealed record SignatureArgs(string Path, string? Password);

public sealed record SearchFileArgs(string Path, string Name, string Query, int MaxHits);

public sealed record PageCountAnswer(int Pages);

/// <summary>D-239 2: a tab's lock, read with <paramref name="ReadWith"/>, and the kinds of <paramref name="Passwords"/>.</summary>
public sealed record LockFactsArgs(string Path, string? ReadWith, List<string> Passwords);

[JsonSourceGenerationOptions(PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase)]
[JsonSerializable(typeof(ReadRequest))]
[JsonSerializable(typeof(PathArgs))]
[JsonSerializable(typeof(SignatureArgs))]
[JsonSerializable(typeof(SearchFileArgs))]
[JsonSerializable(typeof(PageCountAnswer))]
[JsonSerializable(typeof(DocProperties))]
[JsonSerializable(typeof(List<BookmarkNode>))]
[JsonSerializable(typeof(SignatureCheckReport))]
[JsonSerializable(typeof(PageOperationFile))]
[JsonSerializable(typeof(List<SearchHit>))]
[JsonSerializable(typeof(LockFactsArgs))]
[JsonSerializable(typeof(LockFacts))]
public sealed partial class ReadJson : JsonSerializerContext;

/// <summary>
/// Engine step 3, piece 1 (D-202): the small readers that open a PDF for a few facts (properties, outline,
/// signatures, what a page operation leaves out, folder search, a page count for the Library) run in the viewing
/// engine where the host has one, so a hostile file stops the engine, not the app. Each reader is the same Core code
/// on both sides; with no engine it runs in the app, as before.
/// </summary>
public static class EngineReads
{
    public const string Properties = "properties", Outline = "outline", Signatures = "signatures", PageOperation = "page-operation",
        SearchFile = "search-file", PageCount = "page-count", LockFacts = "lock-facts";

    /// <summary>App side: asks the engine to run reader <paramref name="name"/>; null when there is no engine (the
    /// caller then runs it itself).</summary>
    public static TResult? Ask<TArgs, TResult>(IViewEngine? engine, string name, TArgs args, JsonTypeInfo<TArgs> argsType, JsonTypeInfo<TResult> resultType,
        IEnumerable<string> paths, CancellationToken ct = default)
        where TResult : class
    {
        if (engine is null) return null;
        var passwords = new Dictionary<string, PasswordPair>(StringComparer.Ordinal);
        foreach (var p in paths)
        {
            var (open, owner) = PdfPasswords.Both(p);
            if (open is not null || owner is not null) passwords[p] = new PasswordPair(open, owner);
        }

        var answer = engine.Read(new ReadRequest(name, JsonSerializer.Serialize(args, argsType), passwords), ct);
        return answer is null ? null : JsonSerializer.Deserialize(answer, resultType) ?? throw new InvalidDataException("The engine sent an empty answer.");
    }

    /// <summary>Engine side: runs the reader and returns its answer as JSON.</summary>
    internal static byte[] Run(ReadRequest r)
    {
        foreach (var (path, pw) in r.Passwords) PdfPasswords.Remember(path, pw.Open, pw.Owner);
        switch (r.Name)
        {
            case Properties:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.PathArgs)!;
                return JsonSerializer.SerializeToUtf8Bytes(new DocumentPropertiesService().ReadAsync(a.Path).GetAwaiter().GetResult(), ReadJson.Default.DocProperties);
            }

            case Outline:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.PathArgs)!;
                return JsonSerializer.SerializeToUtf8Bytes(new OutlineService().Read(a.Path).ToList(), ReadJson.Default.ListBookmarkNode);
            }

            case Signatures:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.SignatureArgs)!;
                return JsonSerializer.SerializeToUtf8Bytes(new SignatureCheckService().Check(a.Path, a.Password), ReadJson.Default.SignatureCheckReport);
            }

            case PageOperation:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.PathArgs)!;
                return JsonSerializer.SerializeToUtf8Bytes(PageOperationCheck.Inspect(a.Path), ReadJson.Default.PageOperationFile);
            }

            case SearchFile:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.SearchFileArgs)!;
                return JsonSerializer.SerializeToUtf8Bytes(FolderSearchService.SearchFile(a.Path, a.Name, a.Query, a.MaxHits, CancellationToken.None), ReadJson.Default.ListSearchHit);
            }

            case PageCount:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.PathArgs)!;
                using var doc = PdfFiles.OpenAsync(a.Path).GetAwaiter().GetResult();
                return JsonSerializer.SerializeToUtf8Bytes(new PageCountAnswer(doc.PageCount), ReadJson.Default.PageCountAnswer);
            }

            case LockFacts:
            {
                var a = JsonSerializer.Deserialize(r.Args, ReadJson.Default.LockFactsArgs)!;
                return JsonSerializer.SerializeToUtf8Bytes(SourceLock.Facts(() => SharedRead.Open(a.Path), a.ReadWith, a.Passwords), ReadJson.Default.LockFacts);
            }

            default:
                throw new InvalidOperationException("The engine has no reader called " + r.Name + ".");
        }
    }
}
