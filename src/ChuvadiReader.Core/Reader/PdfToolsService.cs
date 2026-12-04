using ChuvadiReader.Core.Documents;
using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Operations;

namespace ChuvadiReader.Core.Reader;

/// <summary>
/// Merge and split operations over the chuvadi-pdf distribution
/// (<see cref="PageOperations"/>). Each operation opens its inputs by path, writes
/// the result to a file, and disposes the documents. The library work runs on a
/// background thread so the UI stays responsive. All page indices here are
/// zero-based at the library boundary; callers pass one-based page numbers and
/// convert at the edge.
/// </summary>
public sealed class PdfToolsService
{
    private readonly ChuvadiReader.Core.Engine.IJobEngine? _jobs;

    public PdfToolsService() { }

    /// <param name="jobs">Step 3 (D-202 A2): Merge, Extract and Split run in a job's engine where the host has one.</param>
    public PdfToolsService(ChuvadiReader.Core.Engine.IJobEngine? jobs) => _jobs = jobs;

    private T? InJob<TArgs, T>(string name, TArgs args, System.Text.Json.Serialization.Metadata.JsonTypeInfo<TArgs> a, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> r, string file, CancellationToken ct)
        where T : class =>
        _jobs is null ? null : ChuvadiReader.Core.Engine.EngineJobs.Ask(_jobs, name, args, a, r, Path.GetFileName(file), ct);

    /// <summary>Opens a PDF just long enough to read its page count.</summary>
    public async Task<int> GetPageCountAsync(string path, CancellationToken ct = default)
    {
        using var doc = await PdfFiles.OpenAsync(path, ct).ConfigureAwait(false);
        return doc.PageCount;
    }

    /// <summary>Merges the given PDFs (in order) into a single output file.</summary>
    public async Task MergeAsync(IReadOnlyList<string> inputPaths, string outputPath, CancellationToken ct = default)
    {
        if (_jobs is not null && await Task.Run(() => InJob(ChuvadiReader.Core.Engine.EngineJobs.Merge, new ChuvadiReader.Core.Engine.MergeArgs([.. inputPaths], outputPath),
                ChuvadiReader.Core.Engine.JobJson.Default.MergeArgs, ChuvadiReader.Core.Engine.JobJson.Default.NoAnswer, inputPaths.FirstOrDefault() ?? outputPath, ct), ct).ConfigureAwait(false) is not null)
        {
            return;
        }

        // D-223: the merged file keeps its sources' lock (the chosen one when they differ).
        var newLock = await Task.Run(() => NewFileLock.For(inputPaths), ct).ConfigureAwait(false);
        var docs = new List<PdfDocument>(inputPaths.Count);
        try
        {
            foreach (var path in inputPaths)
            {
                docs.Add(await PdfFiles.OpenAsync(path, ct).ConfigureAwait(false));
            }

            var array = docs.ToArray();
            await Task.Run(() => NewFileLock.Write(outputPath, output => PageOperations.Merge(output, array), newLock), ct).ConfigureAwait(false);
        }
        finally
        {
            foreach (var doc in docs)
            {
                doc.Dispose();
            }
        }
    }

    /// <summary>Extracts a contiguous page range into a new PDF file.
    /// <paramref name="startIndex"/> is zero-based; <paramref name="count"/> pages are taken.</summary>
    public async Task ExtractRangeAsync(string inputPath, string outputPath, int startIndex, int count, CancellationToken ct = default)
    {
        if (_jobs is not null && await Task.Run(() => InJob(ChuvadiReader.Core.Engine.EngineJobs.Extract, new ChuvadiReader.Core.Engine.ExtractArgs(inputPath, outputPath, startIndex, count),
                ChuvadiReader.Core.Engine.JobJson.Default.ExtractArgs, ChuvadiReader.Core.Engine.JobJson.Default.NoAnswer, inputPath, ct), ct).ConfigureAwait(false) is not null)
        {
            return;
        }

        var newLock = await Task.Run(() => NewFileLock.For([inputPath]), ct).ConfigureAwait(false);   // D-223
        using var doc = await PdfFiles.OpenAsync(inputPath, ct).ConfigureAwait(false);
        await Task.Run(() => NewFileLock.Write(outputPath, output => PageOperations.ExtractPages(output, doc, startIndex, count), newLock), ct).ConfigureAwait(false);
    }

    /// <summary>Writes every page of the source PDF as its own single-page file in
    /// <paramref name="outputDir"/>, named "{source}_pNN.pdf". Returns the page count.</summary>
    public async Task<int> SplitToFolderAsync(string inputPath, string outputDir, CancellationToken ct = default)
    {
        if (_jobs is not null && await Task.Run(() => InJob(ChuvadiReader.Core.Engine.EngineJobs.Split, new ChuvadiReader.Core.Engine.SplitArgs(inputPath, outputDir),
                ChuvadiReader.Core.Engine.JobJson.Default.SplitArgs, ChuvadiReader.Core.Engine.JobJson.Default.CountAnswer, inputPath, ct), ct).ConfigureAwait(false) is { } split)
        {
            return split.Count;
        }

        var newLock = await Task.Run(() => NewFileLock.For([inputPath]), ct).ConfigureAwait(false);   // D-223
        using var doc = await PdfFiles.OpenAsync(inputPath, ct).ConfigureAwait(false);
        var pageCount = doc.PageCount;
        var baseName = Path.GetFileNameWithoutExtension(inputPath);
        var width = pageCount.ToString().Length;

        await Task.Run(() =>
        {
            for (var i = 0; i < pageCount; i++)
            {
                ct.ThrowIfCancellationRequested();
                var name = $"{baseName}_p{(i + 1).ToString().PadLeft(width, '0')}.pdf";
                var page = i;
                NewFileLock.Write(Path.Combine(outputDir, name), output => PageOperations.ExtractPages(output, doc, page, 1), newLock);
            }
        }, ct).ConfigureAwait(false);

        return pageCount;
    }
}
