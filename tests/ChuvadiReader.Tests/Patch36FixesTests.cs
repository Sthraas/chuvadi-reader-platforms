using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>Patch 36: the patch 35 re-test bugs.</summary>
public class Patch36FixesTests
{
    /// <summary>AT-33: the text a stamp, a desk's numbering or a footer would write is refused before any save picker
    /// opens (Android's picker makes the file when a name is picked, so a later refusal left an empty file).</summary>
    [Fact]
    public void Stamped_text_the_file_cant_hold_is_found_before_anything_is_picked()
    {
        Assert.Null(StampService.TextNotHeld(new DeskWatermark { Text = "DRAFT" }, new DeskHeaderFooter { FooterEnabled = true, FooterCenter = "Pg {page}" }));
        Assert.StartsWith("These letters can't be saved into the file yet:", StampService.TextNotHeld(new DeskWatermark { Text = "வரைவு" }, null));
        Assert.Contains("😀", StampService.TextNotHeld(null, new DeskHeaderFooter { HeaderEnabled = true, HeaderLeft = "Hi 😀" }));
        Assert.Null(StampService.TextNotHeld(new DeskWatermark { Text = "   " }, null));   // an empty watermark writes nothing

        var tamil = new DeskNumbering { Style = NumberStyle.Bates, Prefix = "பக்கம் " };
        Assert.NotNull(StampService.TextNotHeld(null, null, tamil, 3));
        Assert.Null(StampService.TextNotHeld(null, null, tamil, 0));   // no pages, nothing written
        Assert.Null(StampService.TextNotHeld(null, null, new DeskNumbering(), 3));
    }
}
