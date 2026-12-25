namespace ChuvadiReader.Core.Documents;

/// <summary>D-264 (3), X-A (D-265): what Reading width means for an Excel grid, on screen only (the file never changes).
/// Normal is the file's own column widths. Narrow fits the sheet to the window: the used columns shrink in proportion,
/// never below <see cref="NarrowMinPx"/>, and text that no longer fits wraps in rows grown to hold it (measured on screen, as a fit is). Wide makes every
/// column as wide as its longest value (as a double press on every column edge), never narrower than the file's width.
/// Columns the person dragged keep their width in every mode; hidden rows and columns stay hidden (D-214 as today).</summary>
public sealed record SheetWidthPlan(
    IReadOnlyDictionary<int, double> Cols,
    IReadOnlyDictionary<int, double> Rows,
    IReadOnlySet<(int Row, int Col)> Wrap)
{
    public static readonly SheetWidthPlan None = new(new Dictionary<int, double>(), new Dictionary<int, double>(), new HashSet<(int, int)>());

    /// <summary>Narrow: the cells whose text may no longer fit their narrowed column, to be measured on screen (as a fit
    /// is measured) before <see cref="SheetWidths.Measured"/> wraps them and grows their rows. Empty otherwise.</summary>
    public IReadOnlyList<SheetCell> ToMeasure { get; init; } = [];
}

/// <summary>What the screen measured for one of <see cref="SheetWidthPlan.ToMeasure"/>: the width its text needs on one
/// line, and the height it needs wrapped in its narrowed column (px at 100 %).</summary>
public readonly record struct CellNeed(int Row, int Col, double LinePx, double WrappedPx);

public static class SheetWidths
{
    /// <summary>Narrow never makes a column thinner than this (px at 100 %).</summary>
    public const double NarrowMinPx = 40;

    /// <summary>Narrow measures at most this many cells (from the top); text further down a very large sheet is clipped
    /// at its column, as Excel clips it, so the sheet stays quick.</summary>
    public const int MeasureLimit = 3000;

    /// <summary>Wide never makes a column wider than this (px at 100 %), as a fit doesn't.</summary>
    public const double WideMaxPx = 1200;

    private const double CellPaddingPx = 6;

    /// <summary>The used columns (1 to the sheet's last cell) shrunk in proportion to fit <paramref name="availablePx"/>
    /// (the grid's room less its row headers, at 100 %). Dragged columns (<paramref name="ownCols"/>) and hidden ones
    /// keep theirs and count as they are. A sheet that already fits is left as it is.</summary>
    public static SheetWidthPlan Narrow(SheetView s, IReadOnlyDictionary<int, double> ownCols, double availablePx)
    {
        int last = s.CellLastCol;
        if (last <= 0 || availablePx <= 0) return SheetWidthPlan.None;
        double fixedPx = 0, scalablePx = 0;
        var scalable = new List<int>();
        for (int c = 1; c <= last; c++)
        {
            double file = s.ColWidthPx(c);
            if (file <= 0) continue;                                         // hidden: no room either way
            if (ownCols.TryGetValue(c, out var mine)) { fixedPx += mine; continue; }
            scalable.Add(c);
            scalablePx += file;
        }

        if (scalablePx <= 0 || fixedPx + scalablePx <= availablePx) return SheetWidthPlan.None;
        double factor = Math.Max(0, availablePx - fixedPx) / scalablePx;
        var cols = new Dictionary<int, double>();
        foreach (var c in scalable) cols[c] = Math.Max(NarrowMinPx, Math.Floor(s.ColWidthPx(c) * factor));

        // Which cells may no longer fit: an estimate picks them (generously), the screen measures them.
        var toMeasure = new List<SheetCell>();
        foreach (var cell in s.Cells.OrderBy(c => c.Row).ThenBy(c => c.Col))
        {
            if (toMeasure.Count >= MeasureLimit) break;
            if (!cols.TryGetValue(cell.Col, out var w) || !Wraps(cell) || s.RowHeightPx(cell.Row) <= 0) continue;
            if (s.Merges.Any(m => cell.Row >= m.Row && cell.Row <= m.LastRow && cell.Col >= m.Col && cell.Col <= m.LastCol)) continue;
            if (TextPx(cell) > (w - CellPaddingPx) * 0.6) toMeasure.Add(cell);
        }

        return new SheetWidthPlan(cols, new Dictionary<int, double>(), new HashSet<(int, int)>()) { ToMeasure = toMeasure };
    }

    /// <summary>Narrow's second step: a measured cell whose one-line text is wider than its narrowed column wraps, and
    /// its row grows to the wrapped height where that is taller than the file's row.</summary>
    public static SheetWidthPlan Measured(SheetWidthPlan plan, SheetView s, IEnumerable<CellNeed> needs)
    {
        var rows = new Dictionary<int, double>();
        var wrap = new HashSet<(int, int)>();
        foreach (var n in needs)
        {
            if (!plan.Cols.TryGetValue(n.Col, out var w) || n.LinePx <= w - 1) continue;
            wrap.Add((n.Row, n.Col));
            double h = Math.Ceiling(n.WrappedPx) + 1;
            if (h > s.RowHeightPx(n.Row) && h > rows.GetValueOrDefault(n.Row)) rows[n.Row] = h;
        }

        return new SheetWidthPlan(plan.Cols, rows, wrap);
    }

    /// <summary>Every used, shown column that the person didn't drag, as wide as <paramref name="needPx"/> says its
    /// longest value needs (measured on screen, as a fit measures), never narrower than the file's own width.</summary>
    public static SheetWidthPlan Wide(SheetView s, IReadOnlyDictionary<int, double> ownCols, IReadOnlyDictionary<int, double> needPx)
    {
        var cols = new Dictionary<int, double>();
        foreach (var (c, need) in needPx)
        {
            double file = s.ColWidthPx(c);
            if (file <= 0 || ownCols.ContainsKey(c) || need <= 0) continue;
            double w = Math.Min(WideMaxPx, Math.Ceiling(need) + 1);
            if (w > file) cols[c] = w;
        }

        return cols.Count == 0 ? SheetWidthPlan.None : new SheetWidthPlan(cols, new Dictionary<int, double>(), new HashSet<(int, int)>());
    }

    // Text that can wrap: words, not numbers, not turned, not a data bar (they stay one line, as in Excel).
    private static bool Wraps(SheetCell c) => c.Text.Length > 0 && !c.IsNumber && c.Rotation == 0 && c.Bar is null;

    private static double FontPx(SheetCell c) => (c.FontSizePt ?? 11) * 96 / 72 * (c.Bold ? 1.06 : 1);

    // An estimate of a line's width: about 0.55 em a character, plus the indent (Excel's 9 px a step).
    private static double LinePx(string line, SheetCell c) => line.Length * FontPx(c) * 0.55;

    private static double TextPx(SheetCell c) => c.Text.Split('\n').Max(l => LinePx(l, c)) + c.Indent * 9;
}
