using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-266 (4), Windows Test's 04:29 items: dragging one of several selected pages moves them all together (one
/// Ctrl Z step); R turns only selected pages (none selected turns nothing; Ctrl A then R still turns the desk).</summary>
public sealed class BenchArrangeKeysTests
{
    private static (BenchService Bench, Desk Desk) Desk(int pages)
    {
        var bench = new BenchService(new PlaceholderPdfReader(), new BenchComposer(), new ExportService());
        var desk = bench.AddDesk();
        for (int i = 0; i < pages; i++) bench.AddBlankToDesk(desk.Id, -1, $"#00000{i}");
        return (bench, desk);
    }

    private static string Order(Desk d) => string.Concat(d.Pages.Select(p => p.BackgroundHex![^1]));

    [Fact]
    public void Dragging_a_selected_page_brings_the_other_selected_pages()
    {
        var (bench, desk) = Desk(6);   // 012345
        bench.ToggleSelect(desk.Pages[1].Id);
        bench.ToggleSelect(desk.Pages[3].Id);
        bench.MovePageOrSelection(desk.Pages[3].Id, desk.Id, 6);   // drag "3" to the end
        Assert.Equal("024513", Order(desk));
    }

    [Fact]
    public void They_land_before_the_page_at_the_drop_place_in_their_own_order()
    {
        var (bench, desk) = Desk(6);
        bench.ToggleSelect(desk.Pages[4].Id);
        bench.ToggleSelect(desk.Pages[5].Id);
        bench.MovePageOrSelection(desk.Pages[5].Id, desk.Id, 1);   // before "1"
        Assert.Equal("045123", Order(desk));
    }

    [Fact]
    public void They_can_go_to_another_desk_and_Ctrl_Z_brings_them_back_in_one_step()
    {
        var (bench, desk) = Desk(4);
        var other = bench.AddDesk();
        bench.AddBlankToDesk(other.Id, -1, "#00000x");
        bench.ToggleSelect(desk.Pages[0].Id);
        bench.ToggleSelect(desk.Pages[2].Id);
        bench.MovePageOrSelection(desk.Pages[0].Id, other.Id, 0);
        Assert.Equal("13", Order(bench.Desks.Single(d => d.Id == desk.Id)));
        Assert.Equal("02x", Order(bench.Desks.Single(d => d.Id == other.Id)));
        bench.Undo();
        Assert.Equal("0123", Order(bench.Desks.Single(d => d.Id == desk.Id)));
        Assert.Equal("x", Order(bench.Desks.Single(d => d.Id == other.Id)));
    }

    [Fact]
    public void A_page_not_selected_moves_by_itself()
    {
        var (bench, desk) = Desk(4);
        bench.ToggleSelect(desk.Pages[0].Id);
        bench.ToggleSelect(desk.Pages[1].Id);
        bench.MovePageOrSelection(desk.Pages[3].Id, desk.Id, 0);   // "3" isn't selected
        Assert.Equal("3012", Order(desk));
    }

    [Fact]
    public void R_with_nothing_selected_turns_nothing()
    {
        var (bench, desk) = Desk(3);
        bench.RotateSelected(desk.Id, clockwise: true);
        Assert.All(bench.Desks[0].Pages, p => Assert.Equal(0, p.Rotation));
        bench.SelectAllInDesk(desk.Id);
        bench.RotateSelected(desk.Id, clockwise: true);   // Ctrl A then R
        Assert.All(bench.Desks[0].Pages, p => Assert.Equal(90, p.Rotation));
    }
}

/// <summary>D-266 (4): the Crop card says that what is cropped out stays in the file.</summary>
public sealed class CropWarningTests
{
    [Fact]
    public void The_crop_card_warns_that_cropped_content_stays()
    {
        var here = AppContext.BaseDirectory;
        var root = Path.GetFullPath(Path.Combine(here, "..", "..", "..", "..", ".."));
        var bench = File.ReadAllText(Path.Combine(root, "src", "ChuvadiReader.Ui", "Pages", "Bench.razor"));
        Assert.Contains("What you crop out is hidden, not removed: it stays in the new PDF and can still be found or copied. To remove private details, use Protect › Redact.", bench);
    }
}
