using ChuvadiReader.Core.Documents;

namespace ChuvadiReader.Core.Engine;

/// <summary>
/// Engine step 2 (D-202): the viewers' documents (Word now; Excel by range next) read in the engine. The host kit
/// answers it with the same viewing engine the PDFs use; each method returns null when there is no engine here,
/// and the service then reads in the app, as before.
/// </summary>
public interface IViewEngine
{
    /// <summary>The Word document's model, read in the engine; null when there is no engine.</summary>
    /// <exception cref="DocumentViewException">As the in-app reader raises it (password, refused, damaged).</exception>
    /// <exception cref="EngineStoppedException">The file stopped the engine.</exception>
    WordView? LoadWord(string path, string? password, bool serverSide, CancellationToken cancellationToken);
}
