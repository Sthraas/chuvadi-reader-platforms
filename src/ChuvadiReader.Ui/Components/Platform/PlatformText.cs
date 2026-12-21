using ChuvadiReader.Platform;

namespace ChuvadiReader.Ui.Components.Platform;

/// <summary>Wording that differs by platform: the Web portal (D-20, U-11) and Android (6 Nov 2026).
/// Desktop strings are the original text, character for character.</summary>
public static class PlatformText
{
    /// <summary>Replaces the device-only privacy lines (About, Settings, Library) on the Web portal.
    /// The status bar keeps the handout's own 12b text (see StatusLocation).</summary>
    public const string ServerPrivacy =
        "Processed on the Chuvadi server · kept in memory only · only you can see it. Your files are removed when you sign out."; // D-106 (D-98, D-28): not "encrypted"

    /// <summary>End of the Home summary line on the Web portal (U-11); desktop says "nothing leaves this device.".</summary>
    public const string HomeServerLine = "processed on the Chuvadi server · removed when you sign out.";

    /// <summary>Home's "Storage map" heading on the Web portal (Q-3, D-119 c): no server storage (D-31), so the
    /// map shows only this session's files.</summary>
    public const string HomeStorageMapTitle = "Files in this session";

    /// <summary>Home's empty Library shelf line on the Web portal (Q-3, D-119 c); desktop says
    /// "Your shelves are empty — open the Library".</summary>
    public const string HomeShelvesEmpty = "Nothing shelved this session — open the Library";

    /// <summary>"phone" on an Android phone, "device" on an Android tablet, "computer" everywhere else.</summary>
    public static string DeviceNoun(IPlatformInfo platform) =>
        platform.Kind != PlatformKind.Android ? "computer"
        : platform.FormFactor == FormFactor.Phone ? "phone" : "device";

    /// <summary>Appearance › the follow-the-system toggle. The portal can only follow the browser (W-2).</summary>
    public static string FollowSystemTheme(IPlatformInfo platform) =>
        platform.Kind == PlatformKind.Web
            ? "Follow the browser's light / dark setting"
            : $"Follow the {DeviceNoun(platform)}'s light / dark setting";

    /// <summary>Language › Greeting › Preferred name hint. Android shows no name until one is set
    /// (D-59), so its hint says so instead of promising the device's name.</summary>
    public static string PreferredNameHint(IPlatformInfo platform) => platform.Kind switch
    {
        PlatformKind.Android => $"Leave blank to show no name. Stored on this {DeviceNoun(platform)}, never sent anywhere.",
        PlatformKind.Web => "Leave blank to use your Sangam name. Kept until you sign out.", // W-3
        _ => "Leave blank to use your computer's name. Stored locally, never sent anywhere.",
    };

    /// <summary>Library with no PDFs on the portal, which has no category folders (W-1).</summary>
    public const string LibraryEmptyServer = "No PDFs here yet. Use Upload to open documents. Files are removed when you sign out.";

    /// <summary>Home's first-run tip on the tablet and phone layouts (W-4, D-96): touch wording keyed on the
    /// form factor, not the input (an Android tablet reports a keyboard). Both layouts show the same
    /// "Find or do anything…" control.</summary>
    public const string TouchFindTip = "Tip: tap “Find or do anything” to reach any file or action. Try typing “merge”.";

    /// <summary>Arrange and Redact (coordinator 9 Nov 01:42, like WT-10: one word for one action): choosing a
    /// file is "Fetch" on the desktop and "Upload" on the portal, as on Home and in the Reader. Desktop and
    /// Android get <paramref name="desktop"/>, character for character.</summary>
    public static string FetchOrUpload(IPlatformInfo platform, string desktop, string portal) =>
        platform.Kind == PlatformKind.Web ? portal : desktop;

    /// <summary>Why "Sign with certificate" is off on the Web portal (D-27 a, D-187): a .pfx holds the person's
    /// private key, and the portal never takes one.</summary>
    public const string CertificateSigningOnPortal = "Certificate signing is in the desktop app. Your private key never leaves your computer.";

    /// <summary>The reason "Sign with certificate" is greyed out on this host, or null where it works (every host but Web).</summary>
    public static string? CertificateSigningOff(IPlatformInfo platform) =>
        platform.Kind == PlatformKind.Web ? CertificateSigningOnPortal : null;

    /// <summary>D-187: where there is a touch screen a tooltip can't be read, so the greyed control still answers a
    /// tap and its card shows the reason in place of its fields.</summary>
    public static bool ReasonOnTap(IPlatformInfo platform) => platform.Input.HasFlag(InputKinds.Touch);

    /// <summary>D-247 (W-10 (b)), worded by D-250 (N-7 (b)): where Settings keep what is changed. The portal keeps
    /// only appearance in the person's own browser, nothing on the server, and the footer shows under every Settings
    /// page, so it names what is kept; the desktop apps save every setting on the device.</summary>
    public static string SettingsSaved(IPlatformInfo platform) =>
        platform.Kind == PlatformKind.Web ? "Appearance is saved in this browser" : "Changes save automatically";

    /// <summary>WT-35: settings that belong to the desktop app (kiosk, local sign-in and roles, the audit trail, crash
    /// drafts, a diagnostics file on the Desktop) are left out where processing is on a shared server (the portal).</summary>
    public static bool HidesDesktopOnlySettings(IPlatformInfo platform) => platform.Capabilities.ServerSide;

    /// <summary>D-206: on the portal Arrange's desks end with the session (the app's data folder is the session's
    /// own, deleted at Sign out), so its question at Sign out offers a download instead of D-203's keep. Desktop
    /// and Android keep D-203.</summary>
    public static bool ArrangeEndsWithSession(IPlatformInfo platform) => platform.Kind == PlatformKind.Web;

    /// <summary>D-206: what the portal's Arrange question says (the only place it is asked there is Sign out).</summary>
    public static string ArrangeAtSignOut(int desks) =>
        (desks == 1 ? "1 desk in Arrange has changed." : $"{desks} desks in Arrange have changed.")
        + " Your desks go when you sign out. Save session… downloads them as a file you can open in Arrange again. Discard clears them.";
}
