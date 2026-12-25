using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-266 (3), Windows Test: "Page X of Y" with a later start number. The total is the last number printed, so
/// starting at 5 over 10 pages reads "Page 5 of 14" to "Page 14 of 14" (it read "Page 14 of 10"). Start 1 is as before.</summary>
public sealed class NumberingStartTests
{
    [Fact]
    public void The_total_follows_a_later_start()
    {
        var n = new DeskNumbering { Style = NumberStyle.PageOfTotal, Start = 5 };
        var plan = n.Stamps(10);
        Assert.Equal((0, "Page 5 of 14"), plan[0]);
        Assert.Equal((9, "Page 14 of 14"), plan[9]);
    }

    [Fact]
    public void Start_one_is_unchanged()
    {
        var plan = new DeskNumbering { Style = NumberStyle.PageOfTotal }.Stamps(4);
        Assert.Equal((3, "Page 4 of 4"), plan[3]);
    }

    [Fact]
    public void Skip_and_renumber_with_a_later_start()
    {
        var plan = new DeskNumbering { Style = NumberStyle.PageOfTotal, Start = 3, FirstPage = FirstPageMode.SkipRenumber }.Stamps(5);
        Assert.Equal((1, "Page 3 of 6"), plan[0]);    // cover unnumbered; four pages numbered 3..6
        Assert.Equal((4, "Page 6 of 6"), plan[3]);
    }

    [Fact]
    public void Skip_keep_count_with_a_later_start()
    {
        var plan = new DeskNumbering { Style = NumberStyle.PageOfTotal, Start = 10, FirstPage = FirstPageMode.SkipKeepCount }.Stamps(3);
        Assert.Equal((1, "Page 11 of 12"), plan[0]);  // the cover counts as 10
        Assert.Equal((2, "Page 12 of 12"), plan[1]);
    }

    [Fact]
    public void No_printed_number_is_ever_above_its_total()
    {
        foreach (var start in new[] { 1, 2, 7, 99 })
            foreach (var mode in new[] { FirstPageMode.Number, FirstPageMode.SkipKeepCount, FirstPageMode.SkipRenumber })
                foreach (var (_, text) in new DeskNumbering { Style = NumberStyle.PageOfTotal, Start = start, FirstPage = mode }.Stamps(8))
                {
                    var parts = text.Replace("Page ", "").Split(" of ");
                    Assert.True(int.Parse(parts[0]) <= int.Parse(parts[1]), $"{text} (start {start}, {mode})");
                }
    }
}

/// <summary>D-266 (3): the template delete the button now calls removes that template only.</summary>
public sealed class TemplateDeleteServiceTests
{
    [Fact]
    public async Task Deleting_a_template_removes_that_one_only()
    {
        var root = Path.Combine(Path.GetTempPath(), "chvd-tpl-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        var svc = new ChuvadiReader.Core.Reader.SessionService(new Folder(root));
        await svc.SaveTemplateAsync(new ChuvadiReader.Core.Reader.DeskTemplateDto { Name = "Draft" });
        await svc.SaveTemplateAsync(new ChuvadiReader.Core.Reader.DeskTemplateDto { Name = "Final" });
        await svc.DeleteTemplateAsync("draft");
        Assert.Equal(["Final"], (await svc.ListTemplatesAsync()).Select(t => t.Name));
    }

    private sealed class Folder(string root) : ChuvadiReader.Platform.IAppPaths
    {
        public string AppDataFolder { get; } = Path.Combine(root, "data");
        public string WorkingFolder { get; } = Path.Combine(root, "work");
        public string? DefaultSaveFolder => null;
    }
}
