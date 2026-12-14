using ChuvadiReader.Platform;
using ChuvadiReader.Ui.Components.Platform;
using Xunit;

namespace ChuvadiReader.WebUi.Tests;

/// <summary>Upload wording (coordinator 9 Nov 01:42) and Q-3's "this session" wording (D-119 c).</summary>
public class PortalWordingTests
{
    private sealed class Platform(PlatformKind kind) : IPlatformInfo
    {
        public PlatformKind Kind => kind;

        public FormFactor FormFactor => FormFactor.Desktop;

        public event Action? FormFactorChanged { add { } remove { } }

        public InputKinds Input => InputKinds.Mouse | InputKinds.Keyboard;

        public ShellChrome Chrome => new(ChuvadiReader.Platform.WindowButtons.None, false, true, false, 0);

        public PlatformCapabilities Capabilities => new() { ServerSide = kind == PlatformKind.Web };

        public IKeyLabels Keys => null!;
    }

    [Theory]
    [InlineData(PlatformKind.Windows)]
    [InlineData(PlatformKind.MacOS)]
    [InlineData(PlatformKind.Linux)]
    [InlineData(PlatformKind.Android)]
    public void Other_platforms_keep_their_fetch_wording_character_for_character(PlatformKind kind) =>
        Assert.Equal("Fetch a PDF to start.", PlatformText.FetchOrUpload(new Platform(kind), "Fetch a PDF to start.", "Upload a PDF to start."));

    [Fact]
    public void The_portal_says_upload() =>
        Assert.Equal("Upload a file", PlatformText.FetchOrUpload(new Platform(PlatformKind.Web), "Fetch a file", "Upload a file"));

    [Theory]
    [InlineData(PlatformKind.Windows)]
    [InlineData(PlatformKind.MacOS)]
    [InlineData(PlatformKind.Linux)]
    [InlineData(PlatformKind.Android)]
    public void Arrange_keeps_its_desks_off_the_portal(PlatformKind kind) =>   // D-203 stays as built
        Assert.False(PlatformText.ArrangeEndsWithSession(new Platform(kind)));

    [Fact]
    public void On_the_portal_the_Arrange_question_offers_a_download_and_never_promises_a_keep()   // D-206
    {
        Assert.True(PlatformText.ArrangeEndsWithSession(new Platform(PlatformKind.Web)));
        Assert.Equal("1 desk in Arrange has changed. Your desks go when you sign out. Save session… downloads them as a file you can open in Arrange again. Discard clears them.",
            PlatformText.ArrangeAtSignOut(1));
        Assert.StartsWith("2 desks in Arrange have changed. ", PlatformText.ArrangeAtSignOut(2));
        Assert.DoesNotContain("next time", PlatformText.ArrangeAtSignOut(2));
    }

    [Theory]   // WT-35: the desktop app's settings are left out only where processing is on a shared server
    [InlineData(PlatformKind.Web, true)]
    [InlineData(PlatformKind.Windows, false)]
    [InlineData(PlatformKind.MacOS, false)]
    [InlineData(PlatformKind.Linux, false)]
    [InlineData(PlatformKind.Android, false)]
    public void Desktop_only_settings_are_left_out_on_the_portal_only(PlatformKind kind, bool hidden) =>
        Assert.Equal(hidden, PlatformText.HidesDesktopOnlySettings(new Platform(kind)));

    [Theory]   // D-247 (W-10 (b)), D-250 (N-7 (b)): the portal keeps only appearance, in the person's browser
    [InlineData(PlatformKind.Web, "Appearance is saved in this browser")]
    [InlineData(PlatformKind.Windows, "Changes save automatically")]
    [InlineData(PlatformKind.MacOS, "Changes save automatically")]
    [InlineData(PlatformKind.Linux, "Changes save automatically")]
    [InlineData(PlatformKind.Android, "Changes save automatically")]
    public void The_Settings_footer_says_where_settings_are_kept(PlatformKind kind, string words) =>
        Assert.Equal(words, PlatformText.SettingsSaved(new Platform(kind)));

    [Fact]
    public void Home_on_the_portal_speaks_of_this_session_only()
    {
        Assert.Equal("Files in this session", PlatformText.HomeStorageMapTitle);
        Assert.Equal("Nothing shelved this session — open the Library", PlatformText.HomeShelvesEmpty);
    }
}
