using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Operations;

namespace ChuvadiReader.Core.Documents;

/// <summary>Lightweight probe used to surface the Flatten action (e.g. an "XFA form" hint).</summary>
public sealed record FlattenInfo(int PageCount, bool IsXfa);

/// <summary>
/// Flattens a PDF's dynamic layers — XFA form data, AcroForm fields and markup annotations —
/// into the page content, producing a static, non-XFA PDF that renders and prints identically
/// in any viewer. Built on <c>Chuvadi.Pdf.Operations.AnnotationFlattener</c>.
/// </summary>
public sealed class FlattenService
{
    /// <summary>Step 3 (D-202 A2): the flatten runs in a job's engine where the host has one.</summary>
    public ChuvadiReader.Core.Engine.IJobEngine? Jobs { get; init; }

    public FlattenService() { }

    public FlattenService(ChuvadiReader.Core.Engine.IJobEngine? jobs) => Jobs = jobs;

    /// <summary>Opens the file just far enough to report page count and whether it is an XFA form,
    /// so the Ui can show a hint (e.g. on a Certificate of Incorporation).</summary>
    public FlattenInfo Probe(string sourcePath)
    {
        using var doc = PdfFiles.Open(sourcePath);
        return new FlattenInfo(doc.PageCount, doc.IsXfa);
    }

    /// <summary>
    /// Flatten <paramref name="sourcePath"/> to a static PDF at <paramref name="outputPath"/>.
    /// By default bakes everything (form fields + XFA values + markup) so the result is fully static.
    /// </summary>
    public Task FlattenToFileAsync(
        string sourcePath,
        string outputPath,
        AnnotationFlattenKinds kinds = AnnotationFlattenKinds.All,
        CancellationToken ct = default)
        => Task.Run(() =>
        {
            ct.ThrowIfCancellationRequested();
            if (ChuvadiReader.Core.Engine.EngineJobs.Ask(Jobs, ChuvadiReader.Core.Engine.EngineJobs.Flatten, new ChuvadiReader.Core.Engine.FlattenArgs(sourcePath, outputPath, (int)kinds),
                    ChuvadiReader.Core.Engine.JobJson.Default.FlattenArgs, ChuvadiReader.Core.Engine.JobJson.Default.NoAnswer, Path.GetFileName(sourcePath), ct) is not null)
            {
                return;   // step 3 (D-202 A2): done in a job's engine
            }

            var newLock = NewFileLock.For([sourcePath], assembles: false);   // D-223: the flattened file keeps the source's lock
            using var src = PdfFiles.Open(sourcePath);
            NewFileLock.Write(outputPath, fs => AnnotationFlattener.Flatten(fs, src, new AnnotationFlattenOptions { Kinds = kinds }), newLock);
        }, ct);
}
