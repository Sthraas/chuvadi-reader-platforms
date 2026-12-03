using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Storage;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>PS13 (D-236): "Name new files" governs every ending the Reader adds; the file's own name stays as it is.</summary>
public class NewFileNamesTests
{
    [Theory]
    [InlineData(NewFileNames.Edited, "Lab  report v2-edited.pdf")]
    [InlineData(NewFileNames.Stamped, "Lab  report v2-stamped.pdf")]
    [InlineData(NewFileNames.Redacted, "Lab  report v2-redacted.pdf")]
    [InlineData(NewFileNames.Signed, "Lab  report v2 (signed).pdf")]
    public void Each_tool_adds_its_word_and_the_name_is_kept_exactly(string word, string expected) =>
        Assert.Equal(expected, NewFileNames.Suggest("/docs/Lab  report v2.pdf", word, NewFileNaming.ToolWord));

    [Theory]
    [InlineData(NewFileNames.Edited)]
    [InlineData(NewFileNames.Signed)]
    [InlineData(NewFileNames.Pressed)]
    public void With_copy_every_tool_adds_copy(string word) =>
        Assert.Equal("Lab  report v2 (copy).pdf", NewFileNames.Suggest("/docs/Lab  report v2.pdf", word, NewFileNaming.Copy));

    [Fact]
    public async Task The_choice_is_kept_and_press_follows_it()
    {
        var storage = new MemoryStorage();
        var prefs = new PreferencesService(storage);
        await prefs.HydrateAsync();
        Assert.Equal(NewFileNaming.ToolWord, prefs.Naming);
        await prefs.SetNamingAsync(NewFileNaming.Copy);
        var again = new PreferencesService(storage);
        await again.HydrateAsync();
        Assert.Equal(NewFileNaming.Copy, again.Naming);

        var folder = Path.Combine(Path.GetTempPath(), "chvd-ps13-" + Guid.NewGuid().ToString("N"));
        var source = TestPdf.TextPage("Press me");
        var press = new PressService(new SaveFolderService(storage), prefs: again);
        var r = await press.PressAsync(source, folder, PressOptions.For(PressPreset.Light));
        Assert.Equal(Path.GetFileNameWithoutExtension(source) + " (copy).pdf", Path.GetFileName(r.OutputPath));

        await again.SetNamingAsync(NewFileNaming.ToolWord);
        r = await press.PressAsync(source, folder, PressOptions.For(PressPreset.Light));
        Assert.Equal(Path.GetFileNameWithoutExtension(source) + "-pressed.pdf", Path.GetFileName(r.OutputPath));
    }
}
