using System.Text.RegularExpressions;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>AT-49 (Mobile UI's H-37): a phone or tablet keyboard leaves a search word as it was typed. Every Find box
/// asks for no capitals, no corrections and no spell-check. The command bar's box too: on a tablet the top bar's
/// "Find or do anything" is a way into Find (Android Test R30: AT-49 on both tablets came through it).</summary>
public class FindBoxTypingTests
{
    private static string Ui(string path) => File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", .. path.Split('/')]));

    [Theory]
    [InlineData("Pages/Reader.razor", "rfind-box", 2)]
    [InlineData("Pages/Bench.razor", "sf-input", 1)]
    [InlineData("Components/Shell/CommandBar.razor", "cmd-in", 1)]
    public void Every_find_box_takes_the_word_as_typed(string page, string box, int count)
    {
        var inputs = Regex.Matches(Ui(page), $@"<input\b[^>]*\bclass=""{box}""[^>]*").Select(m => m.Value).ToList();
        Assert.Equal(count, inputs.Count);
        Assert.All(inputs, i =>
        {
            Assert.Contains(@"autocapitalize=""off""", i);
            Assert.Contains(@"autocorrect=""off""", i);
            Assert.Contains(@"spellcheck=""false""", i);
        });
    }
}

/// <summary>M-36: the Find box's focus reads the page's selection; letters typed during that wait are never replaced.</summary>
public class FindFocusKeepsTypingTests
{
    [Fact]
    public void The_typed_query_is_checked_again_after_reading_the_selection()
    {
        var reader = File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", "Pages", "Reader.razor"])).ReplaceLineEndings("\n");
        var focus = reader[reader.IndexOf("private async Task OnFindFocus()", StringComparison.Ordinal)..];
        focus = focus[..focus.IndexOf("private async Task OnFindKey", StringComparison.Ordinal)];
        var read = focus.IndexOf("InvokeAsync<string?>(\"selectedText\")", StringComparison.Ordinal);
        Assert.True(read > 0);
        Assert.Contains("string.IsNullOrEmpty(_findQuery)", focus[read..]);
    }
}

/// <summary>AT-53 (AT-49's count that stayed "…" on the tablets): the count shows as soon as the search has its matches,
/// not after the jump to the first one, which waits for the page to be drawn and the scroll to land.</summary>
public class FindCountShowsAtOnceTests
{
    [Fact]
    public void The_count_is_shown_before_the_jump()
    {
        var reader = File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", "Pages", "Reader.razor"])).ReplaceLineEndings("\n");
        var run = reader[reader.IndexOf("private async Task RunFindSearch()", StringComparison.Ordinal)..];
        run = run[..run.IndexOf("catch (OperationCanceledException)", StringComparison.Ordinal)];
        var shown = run.IndexOf("_findSearching = false;", StringComparison.Ordinal);
        var jump = run.IndexOf("await JumpToFindMatch()", StringComparison.Ordinal);
        Assert.True(shown > 0 && jump > shown, "the count waits for the jump");
        Assert.Contains("StateHasChanged();", run[shown..jump]);
    }
}

/// <summary>D-254 (N-8 (b)): Find filled from the page's selection opens with those words highlighted, so typing replaces
/// them; focus and highlight are one step, so keys held for the box (M-36) type over them too.</summary>
public class FindFromSelectionHighlightsTests
{
    private static string Ui(string path) => File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", .. path.Split('/')])).ReplaceLineEndings("\n");

    [Fact]
    public void The_script_focuses_then_highlights_in_one_step()
    {
        var js = Ui("wwwroot/js/reader.js");
        var fn = js[js.IndexOf("export function focusSelect(el)", StringComparison.Ordinal)..];
        fn = fn[..fn.IndexOf("\n}", StringComparison.Ordinal)];
        Assert.True(fn.IndexOf("el.focus()", StringComparison.Ordinal) is var f and > 0 && fn.IndexOf("el.select()", StringComparison.Ordinal) > f);
    }

    [Fact]
    public void Both_find_boxes_highlight_a_query_taken_from_the_selection()
    {
        var reader = Ui("Pages/Reader.razor");
        var open = reader[reader.IndexOf("public async Task OpenFind()", StringComparison.Ordinal)..];
        open = open[..open.IndexOf("private void ToggleWholeWord()", StringComparison.Ordinal)];
        Assert.Contains("if ((sel is not null || !string.IsNullOrEmpty(_findQuery)) && _js is not null) await _js.InvokeVoidAsync(\"focusSelect\", _findBoxRef);", open);   // WT-40 widened it
        Assert.Contains("_js.InvokeVoidAsync(\"focusSelect\", _viewerFindBoxRef)", reader);   // Word, Excel, Markdown, text
    }
}

/// <summary>WT-40 (a): Find opened again after a search comes with the last search's words highlighted, so typing replaces
/// them and Enter searches again, in the PDF's Find and in the viewers'.</summary>
public class FindAgainHighlightsTests
{
    [Fact]
    public void The_last_search_comes_back_highlighted()
    {
        var root = Path.Combine(AppContext.BaseDirectory, "UiSources", "Pages");
        var reader = File.ReadAllText(Path.Combine(root, "Reader.razor")).ReplaceLineEndings("\n");
        Assert.Contains("if ((sel is not null || !string.IsNullOrEmpty(_findQuery)) && _js is not null) await _js.InvokeVoidAsync(\"focusSelect\", _findBoxRef);", reader);
        var shell = File.ReadAllText(Path.Combine(root, "Reader.Shell.cs")).ReplaceLineEndings("\n");
        Assert.Contains("if (!string.IsNullOrEmpty(_viewerFindInput)) _selectViewerFind = true;", shell);
    }
}

/// <summary>D-259: the viewers' Find (Word, Excel, Markdown, text) keeps its words when it is closed, as the PDF's does,
/// so WT-40 (a) brings them back highlighted; closing still takes the highlights and the count away.</summary>
public class ViewerFindKeepsItsWordsTests
{
    [Fact]
    public void Closing_the_viewers_find_keeps_the_words_and_clears_the_search()
    {
        var shell = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "UiSources", "Pages", "Reader.Shell.cs")).ReplaceLineEndings("\n");
        var close = shell[shell.IndexOf("private void CloseViewerFind()", StringComparison.Ordinal)..];
        close = close[..close.IndexOf("\n    }", StringComparison.Ordinal)];
        Assert.DoesNotContain("_viewerFindInput = ", close);
        Assert.Contains("_viewerFind = null;", close);
        Assert.Contains("_viewerFindCount = 0;", close);
    }
}

/// <summary>N-9 (b), D-259: the words of a Word, Markdown or text file can be selected (copy, and Find filled from the
/// selection); the app around them still can't, and a text file's line numbers stay out.</summary>
public class ViewerTextSelectableTests
{
    [Fact]
    public void Only_the_documents_own_text_is_selectable()
    {
        var css = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "UiSources", "wwwroot", "css", "app.css")).ReplaceLineEndings("\n");
        Assert.Contains(".shell {\n    user-select: none;", css);
        var rule = css[css.IndexOf(".dv-sheet,\n", StringComparison.Ordinal)..];
        rule = rule[..(rule.IndexOf('}') + 1)];
        foreach (var sel in new[] { ".dv-sheet,", ".dv-sheet *,", ".mdv-page,", ".mdv-page *,", ".sl-t {" }) Assert.Contains(sel, rule);
        Assert.Contains("user-select: text;", rule);
        Assert.DoesNotContain(".sl-n", rule);
    }
}

/// <summary>AT-43: Split says why a chosen file wasn't taken while no file is in (its status line was only drawn
/// once a file was in, so the WT-32 sentence never showed).</summary>
public class SplitStatusTests
{
    [Fact]
    public void Split_shows_its_status_before_a_file_is_in_and_names_a_lock()
    {
        var split = File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", "Pages", "Split.razor"])).ReplaceLineEndings("\n");   // Windows checks out CRLF
        var empty = split[split.IndexOf("@if (_sourcePath is null)", StringComparison.Ordinal)..split.IndexOf("    else\n    {\n        <div class=\"ssource\">", StringComparison.Ordinal)];
        Assert.Contains("@_status", empty);
        Assert.Contains("PdfPasswordRequiredException", split);
        Assert.Contains("ShellService.LockedFirstText", split);
    }
}

/// <summary>WT-29: in the page-operation card's list, a file that loses nothing reads "nothing is left out".</summary>
public class PageOpCardWordingTests
{
    [Fact]
    public void A_file_that_loses_nothing_reads_plainly_in_the_list()
    {
        var layout = File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", "Layout", "MainLayout.razor"]));
        Assert.Contains(@": ""nothing is left out"";", layout);
        Assert.DoesNotContain(@": ""none of what is left out""", layout);
    }
}
