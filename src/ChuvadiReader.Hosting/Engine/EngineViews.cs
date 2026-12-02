using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// Engine step 2 (D-202 A2): the viewers' documents go to the same viewing engine as the PDFs. With no engine
/// (Android, Mac and the portal until their steps, or <c>CHVD_NO_ENGINE=1</c>) every method returns null and the
/// documents are read in the app, as before.
/// </summary>
public sealed class EngineViews(IPdfReader reader) : IViewEngine
{
    private EngineConnection? Engine => (reader as EnginePdfReader)?.Engine;

    public WordView? LoadWord(string path, string? password, bool serverSide, CancellationToken cancellationToken)
    {
        if (Engine is not { } engine) return null;
        var payload = engine.SendAsync(EngineWire.LoadWord,
                System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new WordRequest(path, password, serverSide), EngineJson.Default.WordRequest),
                EngineLimits.Open, Path.GetFileName(path), cancellationToken, path)
            .GetAwaiter().GetResult();
        return System.Text.Json.JsonSerializer.Deserialize(payload, EngineJson.Default.WordView)
            ?? throw new InvalidDataException("The engine sent an empty document.");
    }
}
