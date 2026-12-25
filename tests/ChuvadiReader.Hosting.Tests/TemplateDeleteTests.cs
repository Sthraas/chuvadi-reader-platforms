using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>D-266 (3), Windows Test: a saved desk template can be deleted from the desk's menu (the delete was in the
/// session service with no button). A second press confirms; desks that used the template keep their settings.</summary>
public class TemplateDeleteTests
{
    private static string Ui(params string[] path) => File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", .. path]));

    [Fact]
    public void Each_template_has_a_delete_button_that_asks_first()
    {
        var bench = Ui("Pages", "Bench.razor");
        Assert.Contains("aria-label=\"@($\"Delete template {t.Name}\")\"", bench);
        Assert.Contains("_tplConfirm = t.Name", bench);   // the first press asks
        Assert.Contains("DeleteTemplate(t.Name)", bench);  // the second deletes
        Assert.Contains("await Session.DeleteTemplateAsync(name);", bench);
        Assert.Contains("await LoadTemplates();", bench[bench.IndexOf("private async Task DeleteTemplate", StringComparison.Ordinal)..]);
    }
}
