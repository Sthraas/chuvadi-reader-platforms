using ChuvadiReader.Core.Documents;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-264 (3), X-A (D-265): Reading width on an Excel grid, view only. Narrow fits the used columns to the room
/// (in proportion, never below 40 px) and wraps what no longer fits in taller rows; Wide makes each column as wide as its
/// measured longest value, never narrower than the file's; dragged columns keep theirs; hidden ones stay hidden.</summary>
public sealed class SheetWidthsTests
{
    private static SheetCell Cell(int row, int col, string text, bool number = false) =>
        new(row, col, text, "left", false, false, false, null, null, number);

    private static SheetView Sheet(Dictionary<int, double> widths, params SheetCell[] cells) =>
        new("S", 1, cells.Max(c => c.Row), 1, cells.Max(c => c.Col), cells, widths, 0, 0)
        { ColPx = widths, DefaultColPx = 64, DefaultRowPx = 20 };

    private static readonly Dictionary<int, double> NoOwn = new();

    [Fact]
    public void A_sheet_that_fits_is_left_alone()
    {
        var s = Sheet(new() { [1] = 100, [2] = 100 }, Cell(1, 1, "a"), Cell(1, 2, "b"));
        Assert.Same(SheetWidthPlan.None, SheetWidths.Narrow(s, NoOwn, 500));
    }

    [Fact]
    public void Narrow_shrinks_the_used_columns_in_proportion_to_the_room()
    {
        var s = Sheet(new() { [1] = 200, [2] = 400, [3] = 200 }, Cell(1, 1, "a"), Cell(1, 2, "b"), Cell(1, 3, "c"));
        var plan = SheetWidths.Narrow(s, NoOwn, 400);
        Assert.Equal(100, plan.Cols[1]);
        Assert.Equal(200, plan.Cols[2]);
        Assert.Equal(100, plan.Cols[3]);
        Assert.True(plan.Cols.Values.Sum() <= 400);
    }

    [Fact]
    public void Narrow_never_goes_below_forty_pixels()
    {
        var widths = Enumerable.Range(1, 50).ToDictionary(c => c, _ => 100.0);
        var s = Sheet(widths, Enumerable.Range(1, 50).Select(c => Cell(1, c, "x")).ToArray());
        var plan = SheetWidths.Narrow(s, NoOwn, 300);
        Assert.All(plan.Cols.Values, w => Assert.Equal(SheetWidths.NarrowMinPx, w));   // a 50-column sheet still scrolls
    }

    [Fact]
    public void Narrow_keeps_dragged_and_hidden_columns_as_they_are()
    {
        var s = Sheet(new() { [1] = 300, [2] = 0, [3] = 300 }, Cell(1, 1, "a"), Cell(1, 2, "hidden"), Cell(1, 3, "c"));
        var plan = SheetWidths.Narrow(s, new Dictionary<int, double> { [3] = 250 }, 350);
        Assert.False(plan.Cols.ContainsKey(2));   // hidden: no room
        Assert.False(plan.Cols.ContainsKey(3));   // dragged: the person's width
        Assert.Equal(100, plan.Cols[1]);          // the rest gets what is left
    }

    [Fact]
    public void Narrow_picks_long_text_to_measure_and_leaves_numbers_and_short_text_alone()
    {
        var text = "a long sentence that no longer fits a narrowed column of a sheet";
        var s = Sheet(new() { [1] = 400, [2] = 400 }, Cell(1, 1, text), Cell(1, 2, "12345678901234567890", number: true), Cell(2, 1, "short"));
        var plan = SheetWidths.Narrow(s, NoOwn, 300);
        Assert.Equal([(1, 1)], plan.ToMeasure.Select(c => (c.Row, c.Col)));
        Assert.Empty(plan.Wrap);   // nothing wraps until the screen has measured it
    }

    [Fact]
    public void Measured_text_wider_than_its_column_wraps_and_grows_its_row()
    {
        var s = Sheet(new() { [1] = 400, [2] = 400 }, Cell(1, 1, "long"), Cell(2, 1, "fits"), Cell(3, 1, "wide but row tall enough"));
        var plan = SheetWidths.Narrow(s, NoOwn, 300);   // the used column 1 becomes 300
        var measured = SheetWidths.Measured(plan, s,
        [
            new CellNeed(1, 1, LinePx: 420, WrappedPx: 62),   // wider than the narrowed 300 px: wraps, row 1 grows to 63
            new CellNeed(2, 1, LinePx: 120, WrappedPx: 18),   // fits on one line: left alone
            new CellNeed(3, 1, LinePx: 350, WrappedPx: 19),   // too wide, but the wrapped text fits the file's 20 px row
        ]);
        Assert.Contains((1, 1), measured.Wrap);
        Assert.DoesNotContain((2, 1), measured.Wrap);
        Assert.Contains((3, 1), measured.Wrap);
        Assert.Equal(63, measured.Rows[1]);
        Assert.False(measured.Rows.ContainsKey(2));
        Assert.False(measured.Rows.ContainsKey(3));
        Assert.Equal(plan.Cols, measured.Cols);
    }

    [Fact]
    public void Wide_fits_each_column_to_its_longest_value_never_narrower_than_the_file()
    {
        var s = Sheet(new() { [1] = 64, [2] = 200, [3] = 0, [4] = 64 }, Cell(1, 1, "a"), Cell(1, 2, "b"), Cell(1, 3, "c"), Cell(1, 4, "d"));
        var plan = SheetWidths.Wide(s, new Dictionary<int, double> { [4] = 90 },
            new Dictionary<int, double> { [1] = 180, [2] = 120, [3] = 300, [4] = 400 });
        Assert.Equal(181, plan.Cols[1]);            // grown to its value
        Assert.False(plan.Cols.ContainsKey(2));     // already wider than its value: the file's width
        Assert.False(plan.Cols.ContainsKey(3));     // hidden stays hidden
        Assert.False(plan.Cols.ContainsKey(4));     // dragged keeps the person's width
    }

    [Fact]
    public void Wide_has_a_ceiling()
    {
        var s = Sheet(new() { [1] = 64 }, Cell(1, 1, "a"));
        var plan = SheetWidths.Wide(s, NoOwn, new Dictionary<int, double> { [1] = 9000 });
        Assert.Equal(SheetWidths.WideMaxPx, plan.Cols[1]);
    }

    [Fact]
    public void On_the_real_layout_workbook_Narrow_fits_and_keeps_hidden_parts_hidden()
    {
        var book = new XlsxViewService { Culture = System.Globalization.CultureInfo.GetCultureInfo("en-IN") }
            .Load(Path.Combine(AppContext.BaseDirectory, "Fixtures", "Office", "layout.xlsx"));
        var s = book.Sheets[0];
        var plan = SheetWidths.Narrow(s, NoOwn, 200);
        Assert.False(plan.Cols.ContainsKey(3));   // column C is hidden in the file (E-06)
        Assert.All(plan.Cols.Values, w => Assert.True(w >= SheetWidths.NarrowMinPx));
    }
}
