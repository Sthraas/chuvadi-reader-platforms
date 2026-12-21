using System.Text.Json;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// D-202 B1: a workbook too large to send whole stays open in the engine; the viewer asks for the rows it shows, in
/// blocks of <see cref="BlockRows"/>, and keeps the latest <see cref="KeepBlocks"/> blocks. Find, a column (for a fit)
/// and "Copy all text" are answered in the engine. After an engine restart the workbook is opened there again.
/// </summary>
internal sealed class EngineWorkbook : IWorkbookCells
{
    public const int BlockRows = 256, KeepBlocks = 64;

    private readonly EngineConnection _engine;
    private readonly WorkbookRequest _request;
    private readonly string _name;
    private readonly EngineSheet[] _sheets;
    private int _id, _generation;
    private bool _closed;

    private readonly Func<byte[]> _reread;

    // reread (B-45): the workbook's bytes again (read by the app, with its time limit), for reopening it in the
    // engine after a restart.
    public EngineWorkbook(EngineConnection engine, WorkbookRequest request, int id, int sheets, Func<byte[]> reread)
    {
        _engine = engine;
        _reread = reread;
        _request = request;
        _name = Path.GetFileName(request.Path);
        _id = id;
        _generation = engine.Generation;
        _sheets = Enumerable.Range(0, sheets).Select(i => new EngineSheet(this, i)).ToArray();
    }

    public ISheetCells Sheet(int index) => _sheets[index];

    public string AllText() => Ask(EngineWire.WorkbookText, JsonSerializer.SerializeToUtf8Bytes(new IdRequest(Id()), EngineJson.Default.IdRequest), EngineJson.Default.TextAnswer).Text;

    /// <summary>The engine's id for the workbook, opening it there again after a restart (its cells are forgotten here).</summary>
    internal int Id()
    {
        ObjectDisposedException.ThrowIf(_closed, this);
        if (_generation == _engine.Generation && _engine.IsRunning) return _id;
        var payload = Send(EngineWire.LoadWorkbook, EngineJobs.Pack(JsonSerializer.SerializeToUtf8Bytes(_request with { MaxBytes = 0 }, EngineJson.Default.WorkbookRequest), _reread()));
        if (payload.Length == 0 || payload[0] != EngineWire.LayoutOnly) throw new InvalidDataException("The engine didn't keep the workbook open.");
        _id = JsonSerializer.Deserialize(payload.AsSpan(1), EngineJson.Default.WorkbookLayout)!.Id;
        _generation = _engine.Generation;
        foreach (var s in _sheets) s.Forget();
        return _id;
    }

    internal T Ask<T>(byte op, byte[] request, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> type) =>
        JsonSerializer.Deserialize(Send(op, request), type) ?? throw new InvalidDataException("The engine sent an empty answer.");

    private byte[] Send(byte op, byte[] request) =>
        _engine.SendAsync(op, request, EngineLimits.Open, _name, CancellationToken.None, _request.Path).GetAwaiter().GetResult();

    public void Dispose()
    {
        if (_closed) return;
        _closed = true;
        if (_generation == _engine.Generation) _engine.Post(EngineWire.CloseWorkbook, JsonSerializer.SerializeToUtf8Bytes(new IdRequest(_id), EngineJson.Default.IdRequest));
    }

    private sealed class EngineSheet(EngineWorkbook book, int index) : ISheetCells
    {
        private readonly Dictionary<int, SheetCell[]> _blocks = new();
        private readonly LinkedList<int> _recent = new();
        private readonly object _gate = new();

        public void Forget()
        {
            lock (_gate)
            {
                _blocks.Clear();
                _recent.Clear();
            }
        }

        public IReadOnlyList<SheetCell> Rows(int fromRow, int toRow)
        {
            var list = new List<SheetCell>();
            for (int b = Math.Max(1, fromRow) / BlockRows; b <= toRow / BlockRows; b++)
            {
                foreach (var c in Block(b))
                    if (c.Row >= fromRow && c.Row <= toRow) list.Add(c);
            }

            return list;
        }

        private SheetCell[] Block(int b)
        {
            lock (_gate)
            {
                if (_blocks.TryGetValue(b, out var have))
                {
                    _recent.Remove(b);
                    _recent.AddFirst(b);
                    return have;
                }
            }

            var request = new SheetRequest(book.Id(), index, b * BlockRows, b * BlockRows + BlockRows - 1);
            var cells = book.Ask(EngineWire.SheetRows, JsonSerializer.SerializeToUtf8Bytes(request, EngineJson.Default.SheetRequest), EngineJson.Default.CellList).Cells.ToArray();
            lock (_gate)
            {
                _blocks[b] = cells;
                _recent.AddFirst(b);
                while (_recent.Count > KeepBlocks)
                {
                    _blocks.Remove(_recent.Last!.Value);
                    _recent.RemoveLast();
                }
            }

            return cells;
        }

        public IReadOnlyList<(int Row, int Col)> Find(string query)
        {
            var flat = book.Ask(EngineWire.SheetFind, JsonSerializer.SerializeToUtf8Bytes(new SheetRequest(book.Id(), index, Query: query), EngineJson.Default.SheetRequest), EngineJson.Default.HitList).RowCol;
            var hits = new (int, int)[flat.Length / 2];
            for (var i = 0; i < hits.Length; i++) hits[i] = (flat[2 * i], flat[2 * i + 1]);
            return hits;
        }

        public IReadOnlyList<SheetCell> Column(int col, int max) =>
            book.Ask(EngineWire.SheetColumn, JsonSerializer.SerializeToUtf8Bytes(new SheetRequest(book.Id(), index, col, max), EngineJson.Default.SheetRequest), EngineJson.Default.CellList).Cells;
    }
}
