# Web portal UI — existing-file hooks

## Overtaken — the Foundation fixed it its own way (patch 34, commit b892a07, AT-30; checked on 5e63202) — a tap on held Redaction says why, on tablet and phone (found 18 Nov, checking patch 33 / D-198, D-199)
My diff below no longer applies and isn't needed. The Foundation's AT-30 goes wider: `RailButton` and the phone's tool strip make **every** greyed tool answer a tap with its reason on touch. Checked on 5e63202 in Chromium, Firefox and WebKit:
- **Tablet:** a tap on Redaction says "Redaction comes back with the next update."
- **Phone:** "Box" and "Find" say "Redact box: Redaction comes back…" and "Find & redact: …".
- **Certificate:** as before.
- **Desktop and Windows:** a mouse click on Redaction now says it too (pointer cursor, `aria-disabled`).
- Every tap and click leaves the page where it was.

**`proposal/web-ui-held-redaction-reason-on-tap.patch`**, against foundation-pr **9e00fdf** (applies cleanly). Two files in `Ui/Pages`, 5 lines added and 3 removed.

Why: with redaction held, the greyed tools give their reason only as a tooltip, and a touch screen has no tooltip. A tap does nothing:
- the tablet's Protect rail (Redaction);
- the phone's Protect bar, where the two held tools read only "Box" and "Find".

So on a tablet or phone a person sees dead tools and no reason. The certificate next to them does answer a tap (D-187), and patch 33's own comment says the reason shows "on hover and on a tap". The cause is in `RailButton`: a greyed button answers a tap only when it is not also `Disabled`, and the Redaction button passes `Disabled="true"` and no `OnClick`. The phone's tools come from the command list, where the two redaction commands carry their reason as a hard "off".

The change, the same as the certificate:
- **`Reader.razor`:** the Redaction rail button drops `Disabled="true"` and takes `ReasonOnTap="@PlatformText.ReasonOnTap(Platform)"` and `OnClick="() => GoRedact(false)"`. `GoRedact` already says `LibraryHolds.RedactionBack` when redaction is held.
- **`Reader.Shell.cs`:** "Redact box" and "Find & redact" stay tappable but dimmed on a touch screen (`Dimmed`, reason passed as null), exactly as `p.cert` does.

Measured (Chromium / Firefox / WebKit):
- **Before (patch 33):** a tap on tablet Redaction or phone Box / Find shows nothing; the certificate shows its sentence.
- **After:** each tap shows "Redaction comes back with the next update." The look is unchanged: greyed (opacity 0.38), "soon" on the tablet rail. The page doesn't move (`/reader`). The certificate is as before.
- **Portal desktop and Windows profile:** unchanged. The button is still disabled, with the reason on hover and "soon" in the rail.
- **Build and tests:** `-warnaserror` 0 warnings; 608 tests pass with the change in.
- **Screenshot:** `screenshots/webkit-held-redaction-tap-phone.png` (before and after).

Pros: the held tools explain themselves on touch, like the certificate; two small edits; nothing changes for a mouse. Cons: none found. The message comes as the app's usual note, which has a green tick (see OPTIONS).

## Still to apply — D-215 wording: "language" and "Read this file as…" (written 24 Nov)
**`proposal/web-ui-d215-wording.patch`**, against foundation-pr **5e63202** (applies cleanly, also together with the D-206 diff). Six files, 8 lines changed:
- **`Core/Documents/PageOperationCheck.cs`:** "the document's language" → "language". The question now reads "…the bookmarks, page labels and language of rich.pdf." and "rich.pdf: its bookmarks, page labels and language".
- **`Ui/Pages/Reader.Shell.cs`:** the `doc.encoding` command's label is "Text encoding…" → "Read this file as…". This is the Document menu, the phone's ⋮ and Ctrl K. Its search words become "text encoding charset code page", so Ctrl K still finds it by "encoding".
- **`Ui/Pages/Reader.razor`:** the card's radio group is named "Read this file as" (was "Text encoding"), so a screen reader hears the same name as the title.
- **Tests and proofs naming the old words:** `tests/ChuvadiReader.Tests/PageOperationAskTests.cs`, `tools/PixelProof/encoding-picker.js`, `tools/PixelProof/library-holds.js`. The two .js proofs are edited to match but not run here.

Measured (Chromium / Firefox / WebKit × portal desktop, tablet, phone and Windows, 12 of 12):
- The Document menu (⋮ on the phone) shows one row, "Read this file as…", which opens the card; the radio group is named "Read this file as".
- Ctrl K with "encoding" finds "Read this file as…" (desktop and Windows).
- The page-operation question says "page labels and language" for one file and for two; "the document's" appears nowhere.
- Build `-warnaserror` 0 warnings; tests 449 + 16 + 41 + 103 = 609 pass, 6 skipped.
- Screenshot: `screenshots/webkit-read-this-file-as-menu-phone.png`.

**For Mobile UI:** `tools/mobile-ui/encnote.py` (on `platform/mobile-ui`) names the ⋮ row "Text encoding…" and will need the new name.

## Taken by the Foundation (patch 44 piece 2, commit 94f537d2, as sent; dry-run checked on foundation a9333966, 14 Dec) — every restore failed: NU1903 on Microsoft.Extensions.Validation 10.0.0 (found 13 Dec)
**`proposal/foundation-nu1903-components-web-10.0.16.patch`**, against Reader main 38c40fe. One line in `Ui/ChuvadiReader.Ui.csproj`: `Microsoft.AspNetCore.Components.Web` 10.0.0 → **10.0.16**.

Why: GitHub advisory GHSA-rqwp-67g9-2w53 (high severity) now covers `Microsoft.Extensions.Validation` 10.0.0 to 10.0.15, which comes in through `Microsoft.AspNetCore.Components.Web` 10.0.0. NuGet's audit turns it into **error NU1903** on `dotnet restore` (warnings are errors), so a fresh restore of Reader main 38c40fe fails. That hits every branch and every CI job that restores. The first version not flagged is 10.0.16 (published 8 Dec).

Measured here: with the change, restore with the audit on is clean; `-warnaserror` 0 warnings; tests 538 + 16 + 56 + 178 = 788 pass, 10 skipped; `Microsoft.Extensions.Validation` resolves to 10.0.16. The other 10.0.0 pin (`Microsoft.Extensions.FileProviders.Abstractions` in Hosting) isn't flagged.

## Taken by the Foundation (patch 44 piece 10, commit 1905dd32, as sent; dry-run checked on foundation a9333966, 14 Dec) — D-247 (W-10 (b)): the Settings footer says "Saved in this browser" on the portal (written 13 Dec)
**`proposal/web-ui-d247-settings-footer.patch`**, against Reader main 38c40fe (3 files, +15 −1):
- `Ui/Components/Platform/PlatformText.cs`: `SettingsSaved(platform)` gives "Saved in this browser" on the portal and "Changes save automatically" everywhere else.
- `Ui/Pages/Settings.razor`: the footer's second line uses it.
- `tests/ChuvadiReader.WebUi.Tests/PortalWordingTests.cs`: 5 tests, one per platform.

Measured with `tools/ChuvadiReader.WebUi.Preview/test/settings_footer.py` (Chromium / Firefox / WebKit × portal desktop, tablet, phone and Windows):
- The portal footer reads "Chuvadi 1.0.0 · chuvadi-pdf 3.32.0 / **Saved in this browser** / Processed on the Chuvadi server…", visible and inside the screen.
- The Windows profile is unchanged ("Changes save automatically / Stored on this device only").
- No console errors. Tests 793 pass with it (built with the audit set aside, see above).
- Screenshot: `screenshots/webkit-d247-settings-footer-phone.png`.

The words only become true once Web's bridge keeps the appearance settings in the browser (D-247: the Foundation's settings seam, then Web), so this text should land with that.

## Handed to the Foundation for patch 42 (D-239, Arun chose WT-35 (a), 3 Dec 07:40) — the portal's Settings leave out the desktop app's settings
**`proposal/web-ui-wt35-portal-hides-desktop-settings.patch`** (6 files, +52 −7), unchanged since it was proved overnight (OPTIONS N-4). Hand-over checks, 3 Dec:
- **Applies cleanly** to `platform/foundation` 9bcede5 (the newest) and to `platform/foundation-pr41` 6d18bce, as well as to Reader main 6ca4c94.
- **On `platform/foundation` 9bcede5 with the diff:** `-warnaserror` 0 warnings; tests 536 + 162 + 56 + 16 = 770 pass, 10 skipped (the WebUi project's 56 include the 5 new tests).

Files and what they do:
- `Ui/Components/Platform/PlatformText.cs`: `HidesDesktopOnlySettings(platform)` = `Capabilities.ServerSide`. It's the one switch, so no new capability is needed.
- `Ui/Pages/Settings.razor`:
  - Kiosk is left out of the section list, so `?section=kiosk` falls back to Appearance.
  - "Account & roles" shows as "Account" (no "new").
  - The phone summaries read "Sangam account · sign out" and "When I press Save · name new files".
- `Ui/Components/Settings/AccountSection.razor`: on the portal, only the Sangam card ("Account — You are signed in with Sangam.").
- `Ui/Components/Settings/SavingSection.razor`: "Autosave drafts" left out on the portal.
- `Ui/Components/Settings/AboutSection.razor`: "Send diagnostics file — Saved to Desktop" left out on the portal.
- `tests/ChuvadiReader.WebUi.Tests/PortalWordingTests.cs`: 5 tests (true only for the portal); the fake platform reports `ServerSide` for Web.

Proof (overnight, OPTIONS N-4): all ten Settings pages on four profiles in Chromium, Firefox and WebKit, with and without the diff. The Windows profile is identical in all three browsers; no console errors. When patch 42 is out, I'll re-run the same check (`wt35.py`) on it.

## Applied by the Foundation (patch 36, Reader main 666d28f, as sent; checked 1 Dec) — D-227: the phone's Arrange gets "Open session…"
**`proposal/web-ui-phone-arrange-open-session.patch`**, against Reader main 4ffd755 (on top of the D-206 card and the Session… menu fix; it touches different files). Three files, 18 lines:
- **`Ui/Pages/Bench.Shell.cs`:** a new command `a.opensession` "Open session…" that runs Arrange's own `OpenSession`. It's registered **only when the layout is the phone** (`ShellLayouts.Shell(Platform) == ShellLayout.Phone`) and greyed while Arrange is busy.
- **`Ui/Components/Platform/Phone/PhoneCommands.cs`:** `ArrangeOpenSession`, added to `AllIds`, so the phone contract test checks it is registered.
- **`Ui/Components/Platform/Phone/PhoneShell.razor`:** in the ⋮ sheet, when that command is registered (Arrange is open), an "Arrange" heading and one row "Open session…", 44 px. A tap closes the sheet and opens the picker.

Measured (Chromium / Firefox / WebKit, my preview):
- **Phone in Arrange:** ⋮ shows Upload · Find · Library · Settings · **ARRANGE · Open session…** (44 px) · account.
  - Round trip: arrange, Sign out › Save session…, a new start with an empty bench, ⋮ › Open session…. The sheet closes, "Session opened — 1 source(s) restored.", and the desk is back with 13 pages. Screenshots `screenshots/webkit-phone-arrange-menu-open-session.png` and `screenshots/webkit-phone-arrange-session-reopened.png`.
- **Phone outside Arrange** (Read): no Arrange row.
- **Tablet, portal desktop, Windows: unchanged.** Ctrl K "session" lists only "Session…" and "Save or open a bench session", as before; the rail's Session… menu is there.
- **Build and tests:** `-warnaserror` 0 warnings; tests 489 + 16 + 46 + 103 = 654 pass (the phone contract test now covers the new id).

**For Mobile UI:** Android's phone layout gets the same row from the shared Ui. Please check it on a device (the session file picker is the host's).

## Applied by the Foundation (patch 36, Reader main 666d28f, as sent; checked 1 Dec) — Arrange's Session… menu could not be clicked (found 30 Nov)
**`proposal/web-ui-arrange-session-menu-above-scrim.patch`**, against Reader main 4ffd755 / `platform/foundation` de1322f. One line in `Ui/Pages/Bench.razor.css`: `.pop.bench-sessionpop { z-index: 81; }`.

Why: Arrange's Session… menu (Save session… / Open session…) is drawn at z-index 40, from Arrange's own `.pop` rule. The click-catcher behind it (`.pop-scrim`, shell.css) is at 80. So a click on either item lands on the catcher and only closes the menu. This has been so since the v3 revamp (d8f32d9), on every platform with a rail.

WT-30's re-test needs it: its plan says the downloaded session file is opened again in Arrange. The shell's own `.pop` is 81, and the rule makes the session menu match. The rule needs two classes, because Arrange's scoped `.pop` comes later in the same file.

Measured: before, the topmost element at "Open session…" is `.pop-scrim`; after, it's the item. Save session… and Open session… work by click and tap in three browsers on portal desktop and tablet, plus the round trip above. Nothing else in Arrange uses `.bench-sessionpop`.

**Observation for the coordinator (no diff):** the phone has no way to open a session in Arrange. There's no rail, and the ⋮ sheet has no session entry. So on the phone, Save session… at Sign out downloads a file that only the tablet or desktop layout can open again. Web Test should re-test the round trip at desktop or tablet width.

## Applied by the Foundation (patch 36, Reader main 666d28f, as sent; checked 1 Dec) — D-206: on the portal the Arrange question at Sign out offers a download (written 24 Nov)
**30 Nov, on patch 35 (Reader main 4ffd755):** the coordinator asked for the card on this branch so Web Test can re-test WT-30. It is committed here as written: the diff below applies to patch 35 unchanged (offsets only).
Re-checked: Chromium / Firefox / WebKit × four profiles, results as on 24 Nov. The round trip works on portal desktop and tablet: Save session… at Sign out, a new start with nothing kept, then Arrange › Session… › Open session… brings the desk back ("Session opened — 1 source(s) restored", 13 pages); screenshot `screenshots/chromium-arrange-session-reopened-desktop.png`. Tests: 449→489 + 16 + 46 + 103 = 654 pass on patch 35 with it.
The Foundation should still take the diff, so the shared Ui on every branch has it.
**`proposal/web-ui-portal-arrange-signout-download.patch`**, against foundation-pr **5e63202** (applies cleanly). Three files, 68 lines added and 5 removed:
- **`Ui/Components/Platform/PlatformText.cs`:** `ArrangeEndsWithSession(platform)` is true only for `PlatformKind.Web`; `ArrangeAtSignOut(desks)` gives the portal's sentence.
- **`Ui/Layout/MainLayout.razor`:**
  - On the portal, the card's text is "1 desk in Arrange has changed. Your desks go when you sign out. Save session… downloads them as a file you can open in Arrange again. Discard clears them." The title "Keep what you arranged?" is unchanged.
  - The first button is "Save session…" instead of "Save".
  - Its answer runs patch 32's route: `Picker.PickSaveSessionAsync` → `Sessions.SaveSessionAsync(path, Bench.ExportSession())` → `WriteBack.DeliverOrThrowAsync` → `Bench.MarkAllKept()`. This is the same as Arrange's own Save session. If the save is backed out, the question is asked again; if it fails, the card stays up and says "Couldn't save the session: …".
  - The two injections patch 34 removed come back (`SessionService`, `IFileWriteBack`).
  - Everywhere else the card and `Bench.KeepAsync()` are untouched.
- **`tests/ChuvadiReader.WebUi.Tests/PortalWordingTests.cs`:** 5 new tests. D-203 stays on Windows, macOS, Linux and Android; the portal sentence is exact for 1 and 2 desks and never says "next time".

Measured (Chromium / Firefox / WebKit; my preview with Sign out asking first and saves written to a folder):
- **Portal desktop, tablet, phone:** the new text and buttons Save session… (main), Discard, Cancel, on one row, one line each, inside the screen (44 px on touch). The keyboard starts on Save session…; Tab cycles; Esc cancels and the person stays signed in.
  - Save session… writes one `.chuvadi-session` file (the same format Arrange opens), writes **no** kept-desks file, and signs out.
  - Cancel keeps the person signed in. Discard signs out and leaves no kept file. Two desks: "2 desks in Arrange have changed. …"
- **Windows profile: unchanged.** All 12 checks give results identical to the run without the diff: card text, buttons, keyboard, Save writes `arrange-kept.json` and closes, Discard removes it. The card's screenshots are pixel-identical apart from the status-bar clock.
- **Build and tests:** `-warnaserror` 0 warnings. Tests 449 + 16 + 46 + 103 = 614 pass, 6 skipped. In the first full run one Reader test failed once; it passed in three reruns of that project and my diff touches no Core code.
- **Screenshots:** `screenshots/webkit-portal-arrange-signout-before-after-phone.png` (patch 34 left, with the diff right) and `screenshots/chromium-portal-arrange-signout-desktop.png`.

**For Web:** no new host code should be needed. `WebPlatform.SignOutAsync` (744be4f) already waits after the card for the Ui's move Home, then `TransferRegistry.WaitForDownloadsAsync(connection)` before `/signout`. The session file goes through the same outbox as Save as. Please prove it with `close_card.py` on the real portal: arrange, Sign out, Save session…, and the file arrives before the session folder goes.

Pros: the card tells the truth on the portal and the person keeps their work; nothing is stored per user on the server; desktop, Windows and Android are untouched. Cons: one portal-only branch in the card.

## Applied by the Foundation (patch 34, commit ea191cf, as sent; checked on 5e63202) — the close card's long button labels stay on one line on the phone (found 18 Nov, checking patch 32 / D-194, D-195)
**`proposal/web-ui-close-card-phone-labels.patch`**, against foundation-pr **149f4fc** (applies cleanly). One line in `Ui/wwwroot/css/shell.css`:
`html[data-shell="phone"] .closeq .fc-btn { min-height: 44px; flex: 1; }` → `{ min-height: 44px; flex: 1 1 auto; white-space: nowrap; }`

Why: `flex: 1` gives every button the same width whatever its label. The patch 32 cards have two long labels, and on the phone both break onto two lines: "Save / bookmarks" and "Save / session…" (screenshot: `screenshots/webkit-close-card-phone-labels.png`, before and after). With the change each button first takes its label's width, then they share the room left over.

Measured (Chromium / Firefox / WebKit, phone at 360 and 390 px wide):
- **Before:** three equal buttons, 91 px each (360) and 101 px each (390); "Save bookmarks" and "Save session…" on two lines.
- **After:** one line each. At 390: Save bookmarks 138–140, Discard 84–85, Cancel 79–81 px; Save session… 131–134 px. Always one row, 44 px tall, inside the card.
- **Four buttons, as on an Android phone (Save, Save as…, Discard, Cancel):** one row at 360 px in all three browsers; the smallest, Save, is 52 px wide.
- Tablet, desktop and Windows: not touched (the rule is phone-only).
- Pros: one line of CSS; no wording change. Cons: the buttons are no longer exactly equal widths (the primary one is the widest, which reads naturally).

## Applied by the Foundation (patch 34, commit ea191cf, as sent; checked on 5e63202) — the encoding picker's rows are finger-sized on tablet and phone (found 16 Nov, checking patch 31 / D-191)
**`proposal/web-ui-encoding-rows-finger-size.patch`**, against foundation-pr **b895750** (applies cleanly). One file, `Ui/wwwroot/css/shell.css`, 2 lines added after the `.enc-*` rules:
`html[data-shell="tablet"] .enc-row, html[data-shell="phone"] .enc-row { min-height: 44px; }`, the same pattern as AT-25 and AT-26 in patch 31.

Why: the five rows of "Read this file as" are 34 px tall on every profile. On the tablet and the phone they are worked by a finger, where the app's other rows are 44 px (`.pop-item`, the phone's tools) to 48 px.

Measured (Chromium / Firefox / WebKit; the same in all three): rows 34 → **44 px** on portal tablet and portal phone; **34 px, unchanged**, on portal desktop and the Windows profile; the card stays inside the screen (phone: 410–764 of 844 px). Screenshot: `screenshots/webkit-encoding-rows-finger-phone.png`.

## Applied by the Foundation (patch 31, commit 6f7790e, with AT-26's finger-sized buttons; checked on b895750) — the ask-before-closing card keeps the keyboard inside it (D-190)
The two focus stops and `FocusCloseAskAsync` are in as sent. Checked on b895750: Tab goes Save › Save as… › Discard › Cancel › Save, Shift Tab the other way, and Esc cancels, in three browsers on the portal and Windows profiles.

**`proposal/web-ui-close-card-keeps-focus.patch`**, against foundation **7c0b4bc** (= foundation-pr 71754e1 for `src`; applies cleanly, alone and with the two diffs below). Two files, 14 lines added and 1 removed:
- `Ui/Layout/MainLayout.razor`: two focus stops (`<span class="closeq-edge" tabindex="0" aria-hidden="true">`), one before the first button and one after Cancel. The first sends focus to Cancel, the second to the first button (`FocusCloseAskAsync`); Cancel gets a `@ref`.
- `Ui/wwwroot/css/shell.css`: `.closeq-edge` has no size and no outline.

What it cures (patch 29 as merged; the same in Chromium and WebKit, on the portal and Windows profiles; in headless Firefox the focus leaves the page):
- Tab from Cancel goes to the page behind the scrim (first the body, then the brand button; on a phone the Back button). Shift Tab from Save goes to a rail button behind ("More view options").
- With the focus out there, **Esc no longer cancels** (the key handler is on the card), and **Enter works the control behind**: on the brand button the app goes to Home with the question still open on top.
- Nothing is lost (the card stays and still needs its answer), but a modal question should hold the keyboard.

With the patch (three browsers, portal and Windows profiles): Tab goes Save › Save as… › Discard › Cancel › Save › …; Shift Tab goes Save › Cancel › Discard › Save as… › Save; Esc cancels from anywhere in that cycle and the tab stays. Build `-warnaserror` 0 warnings; 593 tests pass with this and the two diffs below applied together.

## Applied by the Foundation (patch 30, commit 188d986; checked on 6d80aa3) — the rail word for "Sign with certificate" on the portal: "soon", not "off"
In exactly as sent (`git apply -R --check` succeeds). Checked on 6d80aa3: "soon" in the Reader's Protect rail and Redact's Tools rail in three browsers, inside the rail; all 12 certificate cases as D-187 says.

**`proposal/web-ui-portal-certificate-rail-word.patch`**, against foundation **754d1e2**; it still applies cleanly to **7c0b4bc** (patch 29), where I re-checked it: the word reads "soon" in three browsers. Four files, 3 lines added and 11 removed. Routed to the Foundation by the coordinator, 16 Nov 14:33.

Why it is needed: patch 28 (commit 7b3e1af, 15 Nov 19:00 UTC = 16 Nov 00:30 IST) applied the **first** version of my certificate diff, in which a greyed "Sign with certificate" shows the word "off". The coordinator's decision at 00:40 was to use the word every other unavailable rail item on the portal uses, which is "soon". My updated diff was pushed after the Foundation had applied the first one. This follow-up brings the code to the updated version:
- `Ui/Components/Rails/RailButton.razor`: the `DisabledTag` parameter goes; a greyed button shows "soon", as before patch 28.
- `Ui/Components/Platform/PlatformText.cs`: `CertificateSigningTag` goes.
- `Ui/Pages/Reader.razor`, `Ui/Pages/Redact.razor`: the two buttons no longer pass `DisabledTag`.

Nothing else changes: the sentence, the greyed state, the tap on touch and the card are as in patch 28.

Proofs: with the patch, "Sign with certificate" shows "soon" in the Reader's Protect rail and Redact's Tools rail in Chromium, Firefox and WebKit, ending at x 1204 inside the rail's 1218. Build `-warnaserror` 0 warnings; 539 tests pass (no guard test names the word). Screenshot: `screenshots/chromium-u18-rail-hover.png`.

## Applied by the Foundation (patch 30, commit b5ffad5, placed by hand; checked on 6d80aa3) — the hidden-matches line under the sheet instead of above it (U-20 a, D-192)
The same change as sent (the block just above the sheet tabs, the border on its top edge); not byte-identical because the Foundation placed it by hand around the resize code. Checked on 6d80aa3: 0% of the sentence covered at 1280, 1920, tablet and phone sizes in three browsers; the right words in 9 of 9 cases, shown only when a match is in a hidden row or column.

**`proposal/web-ui-xlsx-hidden-matches-under-sheet.patch`**, **regenerated 16 Nov against foundation 7c0b4bc (patch 29)**: the version written against 754d1e2 no longer applied, because patch 29 changed the lines around it for the resize. The change itself is the same. Two files, 9 lines added and 6 removed. Re-measured on patch 29: 0% of the sentence covered at 1280, 1920, tablet and phone sizes in three browsers.
- `Ui/Components/Viewers/XlsxView.razor`: the `xv-hiddenhits` block moves from above the value bar to just above the sheet tabs.
- `Ui/Components/Viewers/XlsxView.razor.css`: its border goes on the top edge instead of the bottom.

What it cures: the Find box (`.rfind`, `position: absolute; top: 12px`, centred) floats over the top of the viewer, where patch 28 puts the line. Share of the sentence's text covered by the Find box (`layout.xlsx`, Find "hidden"; measured from the text's own rectangles):

| Size | Patch 28 (line above the sheet) | With this patch (line under the sheet) |
|---|---|---|
| Desktop 1280×720 | 10% ("C6 (hid…" is cut) | 0% |
| Desktop 1920×1080 | 0% | 0% |
| Tablet 1024×768 | 18–20% | 0% |
| Phone 390×844 | 43–48% (only "2 mat" and "colu" can be read) | 0% |

The same in Chromium, Firefox and WebKit. Screenshots: `screenshots/webkit-u19-line-under-find-box.png` (patch 28), `screenshots/webkit-u19-line-under-sheet.png` (with this patch).

## Applied by the Foundation (patch 28, commit 7b3e1af; checked on 754d1e2) — "Sign with certificate" off on the portal, greyed with its reason (U-18 b, D-187)
**As the first version sent (rail word "off"); see the follow-up above.** Checked in the portal on 754d1e2: 12 of 12 cases behave as D-187 says (three browsers × portal desktop, tablet, phone and the Windows profile). The text below describes the updated version of the diff.

**`proposal/web-ui-portal-certificate-off.patch`**, against foundation **7fd806f** (patch 27; applies cleanly; independent of the Find-focus patch below, and the two apply together). Nine files, 39 lines added and 6 removed. **Updated 16 Nov 00:40**: the rail word is the existing "soon", so `RailButton` no longer gets a word parameter.

| File | Change |
|---|---|
| `Ui/Components/Platform/PlatformText.cs` | The sentence (`CertificateSigningOnPortal`), `CertificateSigningOff(platform)` (the sentence on Web, null elsewhere) and `ReasonOnTap(platform)` (true where `Input` has Touch) |
| `Ui/Components/Rails/RailButton.razor` | One optional parameter, `ReasonOnTap`: with a `DisabledReason`, the button is not `disabled` but gets class `off` and `aria-disabled="true"`, so it looks greyed and still runs `OnClick`. The default leaves every existing button as it is |
| `Ui/wwwroot/css/shell.css` | `.rb.off { opacity: 0.38; }`, the same grey as `.rb:disabled` |
| `Ui/Pages/Reader.razor` | Protect rail's button gets `DisabledReason` and `ReasonOnTap`. The "cert" card: where signing is off it shows the sentence in place of the certificate, password, reason, location and Save controls |
| `Ui/Pages/Redact.razor` | Tools rail's button gets the same two parameters |
| `Ui/Pages/Reader.Shell.cs` | Command `p.cert` (Ctrl K, phone Protect strip): greyed with the reason; on a touch screen it runs and is marked `Dimmed` |
| `Core/Reader/ShellService.cs` | `ShellCommand.Dimmed` (init-only, default false): shown greyed although it runs |
| `Ui/Components/Platform/Phone/PhoneToolStrip.razor`, `Ui/wwwroot/css/mobile.css` | A `Dimmed` command's tool gets class `dim`; `.ph-tool.dim { opacity: .38; }` |

Rail word (coordinator 16 Nov 00:40: use what other unavailable rail items on the portal already use): every greyed rail item on the portal has the same state and word. It is `disabled`, with the reason in the tooltip and "soon" where the shortcut would be: Highlight, Note and Fill form ("Coming soon"), and on Office files Print ("Convert to PDF first") and Convert to PDF ("Coming with the Layout library"). The same on the Windows profile. So "Sign with certificate" shows **"soon"** too. It fits: it ends at x 1204 of the rail's 1218 in all three browsers.

Proofs (preview; Chromium / Firefox / WebKit; the same in all three):

| Profile | Button | On click or tap |
|---|---|---|
| Portal, desktop 1280×720, mouse | Reader Protect rail and Redact Tools rail: `disabled`, opacity 0.38, tooltip "Sign with certificate — Certificate signing is in the desktop app. Your private key never leaves your computer.", word "soon" | Nothing (disabled) |
| Portal, tablet 1024×768, touch | Both rails: not disabled, class `off`, `aria-disabled="true"`, opacity 0.38 | The card opens with the sentence; no "Choose certificate", no password box, no "Save signed copy" |
| Portal, phone 390×844, touch | Protect strip "Sign": not disabled, class `dim`, opacity 0.38 | The card opens with the sentence; no fields |
| Windows 1280×720 | Enabled, opacity 1, no word | The full card, as before |

Re-run on the final patch over foundation 7fd806f: 12 of 12 cases as decided (three browsers × the four profiles above). Windows profile pixel check and the portal sweep: see the build log, sessions 22 and 23. Screenshots: `screenshots/chromium-u18-rail-hover.png`, `screenshots/webkit-u18-tablet-card.png`, `screenshots/webkit-u18-phone-card.png`.

Not changed: the placed-signature card's note "For a certificate signature use Protect › Sign with certificate" still reads true (the button is there, with its reason). The Web host's `AllowCertificateUpload` stays as it is (off).

## Applied by the Foundation (patch 28; checked on 754d1e2) — the Find box in Word, Excel, Markdown and text files takes the cursor (coordinator 15 Nov, D-187)
In exactly as sent (`git apply -R --check` succeeds). With the Foundation's own Ctrl F change (63828b8) the key now opens the viewers' Find too. Checked on 754d1e2: 54 of 54 cases focus the box, and for Excel and Word typing without a click finds "4 found" / "1 found" (three browsers; left bar Find, Ctrl F, phone ⋮ › Find; portal desktop, tablet, phone and the Windows profile).

**`proposal/web-ui-office-find-focus.patch`**, against foundation **7fd806f** (applies cleanly; unchanged since 15 Nov). Two files, 12 lines added:
- `Ui/Pages/Reader.razor`: the viewers' Find box gets `@ref="_viewerFindBoxRef"`; `OnAfterRenderAsync` focuses it once after the render that draws it (`_focusViewerFind`), the same call the PDF Find box gets in `OpenFind`.
- `Ui/Pages/Reader.Shell.cs`: `OpenViewerFind` sets `_focusViewerFind`.

Proofs (preview; Chromium / Firefox / WebKit; the same in all three). "Focus" is `document.activeElement` 0.9 s after opening Find; then the query is typed **without clicking the box**:

| Profile | How Find is opened | Excel (`layout.xlsx`) | Word (`discharge.docx`) | PDF |
|---|---|---|---|---|
| Portal desktop | Left bar Find | box focused; "hidden" + Enter → "4 found" | box focused; "discharge" → "1 found" | box focused (as before) |
| Portal tablet (touch) | Left bar Find, tapped | focused; "4 found" | focused; "1 found" | focused |
| Portal phone (touch) | ⋮ › Find, tapped | focused; "4 found" | focused; "1 found" | focused |
| Windows | Left bar Find | focused; "4 found" | focused; "1 found" | focused |

Before the patch the focus stayed on the Find button (or the page) in every Office case.

**What I could not prove here:** that a real phone raises its keyboard. The box does take focus under touch emulation, and Android Chrome shows the keyboard on a focus like this. iOS Safari only does so when the focus happens inside the tap itself; on the portal (Blazor Server) the focus arrives one round trip later, exactly as it does for the PDF Find box today. This needs a look on a real iPhone (Web Test or Mobile Test). If iOS doesn't raise it, the PDF box has the same gap and the cure is the same for both: focus from a small script in the tap handler.

## Applied by the Foundation (patch 26; checked on 37bd4a0) — the Word "left out" note is wider than the page on tablet and phone (D-168)
In exactly as sent (`git apply -R --check` succeeds). Re-measured on 37bd4a0: the note and the page share the same edges at desktop, tablet and phone sizes in all three browsers.

**`proposal/web-ui-docx-leftout-margins.patch`**, against foundation **382aada** (= foundation-pr 742a5da for `src`; applies cleanly). One of the Foundation's files, `Components/Viewers/DocxView.razor.css`, one rule:
`.dv-leftout { max-width: 794px; … }` → `max-width: min(794px, calc(100% - 48px));`. The sheet is `width: 794px; max-width: calc(100% - 48px)`, so on a narrow stage the note was wider than the page. The colours and text are untouched.

Measured (preview, `leftout-header.docx` = the tests' damaged-header copy of `discharge.docx`; left–right edges in px, the same in Chromium, Firefox and WebKit unless noted):

| Size | Page | Note without the patch | Note with the patch |
|---|---|---|---|
| Desktop 1280 (Web and Windows profiles) | 288–1082 (WebKit 283–1077) | same as the page | same as the page (unchanged) |
| Tablet 1024 touch | 96–868 | 85–879 (11 px wider each side) | 96–868 |
| Phone 390 touch | 24–366 | 0–390 (edge to edge) | 24–366 |

Screenshots: `screenshots/chromium-docx-leftout-phone-before-after.png`, `screenshots/chromium-docx-leftout-desktop.png`. Not a portal-only matter: Android phones and tablets get the same rule.

## Applied by the Foundation (patch 26, reconciled with Mobile UI H-23; checked on 37bd4a0) — the Excel value bar often never turned on in the portal (D-161)
The retry is in `XlsxView.OnAfterRenderAsync` (`JsAsync<bool>("gridValueBar")`, guarded by `_version`). Re-measured on 37bd4a0: the bar shows on the first click in 12 of 12 opens in each of Chromium, Firefox and WebKit (Web profile) and 3 of 3 in each on the Windows profile. It was 4 of 10, then 6 of 18.

**`proposal/web-ui-xlsx-value-bar-race.patch`**, against foundation **ec09f4f** (= foundation-pr dd59362 for `src`; applies cleanly). Two of the Foundation's files, 12 lines added and 4 removed:
- `Components/Viewers/XlsxView.razor`: `OnAfterRenderAsync` set `_valueBarOn = true` before calling the script. That call can belong to a render from before the grid was drawn: the workbook finishes loading while the "busy" render is on its way to the browser, which is the normal case on Blazor Server. The script then finds no grid and does nothing, and it is never asked again. Now the flag is set only when the script says the listener is on (`JsAsync<bool>`), and only if no reload happened meanwhile (`_version`).
- `wwwroot/js/viewers.js` `gridValueBar`: returns `true` when the listener is on (already or newly) and `false` when the grid isn't connected or the bar isn't there. The behaviour is otherwise unchanged.

Measured in the preview (Web profile, 1280×720; open `formats.xlsx` / `realistic.xlsx`, wait 2.5 s, click the first cell):
- Without the patch: the listener is on, and the bar shows on click, in **4 of 10** opens in each of Chromium, Firefox and WebKit.
- With the patch: **10 of 10** in each. Windows profile with the patch: 4 of 4 in each.
- With the patch, at desktop, tablet and phone sizes in all three browsers: a 26 px bar in LiPi Sans 12 px, showing the address and the stored value (B2: shown 3.141592654, stored 3.14159265358979). The page never scrolls sideways, the selected cell is outlined in the binding colour, and there are no console errors.
- Screenshots: `screenshots/webkit-xlsx-value-bar.png`, `screenshots/webkit-xlsx-value-bar-phone.png`.

Not part of this diff, already recorded by the Foundation as library item **SH-L1** (Sheets 2.0.4): time-only cells show "########" and the value bar shows -0.25 where the file holds 0.75. It is visible in the portal on `formats.xlsx` B18, B19, B38 and B44.

## Applied by the Foundation (combined patch, D-26, `3358b00`)
H1 account menu in the top bar · H2 "Upload" for Open · H3 signed-in user in the status bar · H4 blue server dot (CSS in `shell.css`, light `#2c3e8c`, dark `#8fa3e6`). The Foundation wrote them in its own form (a MainLayout `IsPortal` property; the user item wrapped in `sb-item` by MainLayout) and proved Windows pixel-identical. Also applied: `IAccount.Unit` and "· Unit" in `AccountMenu` (D-35).

Consequences on my side (this branch):
- `PortalStatusUser` renders only the text (its session-2 form), so MainLayout's `sb-item` wrapper is the only one. The session-1 copy in the combined patch renders its own `sb-item` too — nested spans until this branch lands.
- My `wwwroot/css/portal.css` is dropped: the rule lives in `shell.css`. (Its contrast-theme colour `#1d2b6e` is not carried over; the Foundation's rule leaves contrast on the default blue — fine.)
- The combined patch carries my **session-1** Portal files (password field, old promises, `PortalCredentials`, three-argument `PortalLinks`). This branch replaces them with the decided versions (D-31, D-34, D-35, U-9 a) — see BUILD-LOG session 3 and README "For the Web chat".

## Applied by the Foundation (sixth combined patch, foundation 8098695)
- Mobile UI's PhoneShell slot (1a27cd6), **H5** (phone account block) and **H6** (Settings › Account `PortalAccountRows`). Patches kept in `proposal/` for the record.

## Applied by the Foundation (part 2a, foundation 9fbed93)
- **H7** status-bar wording (D-98) and the **"Drop to open" overlay** (D-104 b) — checked: `git apply -R --check` of both patches succeeds on 9fbed93, and the 12a pitch (D-103) is as sent. Patches kept in `proposal/` for the record.

## Applied by the Foundation (eleventh/twelfth patches; checked on eb74e52) — Q-3 Home wording on the portal (D-119 c)
`git apply -R --check` succeeds on eb74e52; it renders as below.

**`proposal/web-ui-home-session-wording.patch`**, against foundation **d70590a** (applies cleanly; builds with 0 warnings together with the Upload-wording diff):
- `Components/Platform/PlatformText.cs` (+8): `HomeStorageMapTitle = "Files in this session"` and `HomeShelvesEmpty = "Nothing shelved this session — open the Library"`.
- `Pages/Dashboard.razor` (+2/−2): on the portal (`IsPortal`), the Storage map heading and the empty Library shelf line use these. The desktop text stays in place, unchanged.

Why the shelf line isn't the example wording: "Your shelves for this session are empty — open the Library" wraps to two lines in all three browsers at every size, making the Library card 19 px taller, which is a layout change. The shorter line keeps "this session" and fits on one line, so (c) holds without hiding anything.

Measured (preview; Chromium / Firefox / WebKit; desktop 1280×720, tablet 1024×768 touch, phone 390×844 touch): both lines stay on one line, no block changes size in any of the 9 cases, and Windows shows the same text and is pixel-identical in all three browsers (clock masked). Screenshots: `screenshots/chromium-q3a-home.png`, `screenshots/webkit-q3a-phone-home.png`.

## Applied by the Foundation (eleventh/twelfth patches; checked on eb74e52) — "Upload" in Arrange and Redact on the portal (coordinator 9 Nov 01:42)
`git apply -R --check` succeeds on eb74e52; it renders as below.

**`proposal/web-ui-upload-wording.patch`**, against foundation **839d39d**, and still applies cleanly on **d70590a**. It touches four of the Foundation's files and adds no new injects, because both pages already inject `IPlatformInfo Platform`:
- `Components/Platform/PlatformText.cs` (+6): `FetchOrUpload(platform, desktop, portal)` returns the portal text when `Kind == Web` and the desktop text otherwise (Android included), character for character.
- `Pages/Bench.razor` (+5/−5), `Pages/Bench.Shell.cs` (+1/−1), `Pages/Redact.razor` (+2/−2): every "Fetch" label goes through it, with the desktop text left exactly as it was:

| Where | Desktop / Android (unchanged) | Portal |
|---|---|---|
| Arrange shelf, empty | Fetch a PDF to start. · Fetch a file | Upload a PDF to start. · Upload a file |
| Arrange shelf "Add a file" tooltip | Fetch another PDF onto the shelf | Upload another PDF onto the shelf |
| Arrange Tools rail | Fetch file | Upload file |
| Arrange desk "Image" tooltip | Fetch image | Upload image |
| Arrange command (Ctrl K) | Fetch a file onto the shelf | Upload a file onto the shelf |
| Redact, empty and error states | Fetch a document… | Upload a document… |

Icons are unchanged, since this is a wording change only. Redact's "Redact another file…" has no "Fetch" in it, so I left it.

Proofs (preview; Chromium / Firefox / WebKit; desktop 1280×720, tablet 1024×768 touch, phone 390×844 touch, Windows 1280×720). I scanned every text node, `title` and `aria-label` on `/bench` and `/redact`:
- Portal: no "Fetch" left at any size and nothing overflows. "Upload a PDF to start." stays one line (17 px), the button stays 32 px tall, and the rail label stays inside its 120 px slot.
- Windows: the same strings as without the patch, and pixel-identical screenshots of both pages in all three browsers (clock masked).
- The Ctrl K command label goes through the same helper; I checked it in the source, not on screen.
- Screenshots: `screenshots/chromium-upload-arrange.png`, `screenshots/webkit-upload-phone-redact.png`.

## Applied by the Foundation (eighth combined patch part 1, foundation 63f37b1) — Home's drop zone during a drag (U-17 b, D-109)
Checked on 839d39d: `git apply -R --check` succeeds; behaviour as below.

**`proposal/web-ui-home-drop-zone.patch`** — against foundation **9fbed93** (applies cleanly), two of the Foundation's files:
- `wwwroot/js/portal-drop.js` (+4/−2): when the catcher turns `on`, also add `chvd-dragging` to `<html>`; remove it in `off` and in `dispose`.
- `Pages/Dashboard.razor.css` (+3): `html.chvd-dragging .drop > * { visibility: hidden; }` — Home's zone (first-run `.drop.first` and the regular `button.drop`) keeps its frame and size; only its contents hide, so one clean "Drop to open" shows. `visibility`, not `display`, so nothing moves.

The handout's panel is unchanged. Only the portal script sets the class, so desktop and Android are untouched.

Proofs (preview, Web profile; Chromium / Firefox / WebKit, 1280×720; patch applied locally, then reverted):
- PDF drag-enter, both zones (first-run and regular): `<html>` gets the class, zone children `visibility: hidden`, zone frame still `1px dashed`, overlay `display: flex`. Identical in all three browsers.
- Restored (class off, children visible): at rest, after drag-leave, after window blur. Image-only drag: never set.
- Windows profile (5102): a PDF drag never sets the class; Home screenshots with and without the patch are pixel-identical in Firefox and WebKit outside the clock; Chromium differs by a 3×4 px speck that also differs between two runs of the same build (noise).
- No console errors. Screenshots: `screenshots/chromium-u17-home-drag.png`, `screenshots/webkit-u17-home-drag-dark.png` (Night paper).

## Later hooks (not proposed yet)
- `SangamGate` on "Sign with certificate" (desktop) — D-33: deferred until a desktop Sangam client exists.
- Sign-in page: no Ui hook. The Web host renders `PortalSignIn` for signed-out visitors (its own route).

## For the Foundation — M-34 (collapsed rail button frame) checked on the portal (14 Dec, 08:20 IST)
**14 Dec 10:20: Arun chose (a) (D-249 (2)); the Foundation applied it as patch 45 piece 1 (baa74f9c), byte for byte the diff checked below. Proved again from that commit: rail_frames 0 problems, rails 0 problems, sweep vs the checked diff 0 of 63 differ.**
Your proposal `docs/coordination/proposals/M-34-rail-button-frame.md` (5a1372a4), applied as written on the patch 44 dry run (foundation 2f12320a, shared code otherwise equal), in Chromium, Firefox and WebKit:
- **The fault is on the portal too.** Without M-34 (`test/rail_frames.py before`): portal desktop and the Windows profile — all 20 rail buttons' content runs past the rail (e.g. Add bookmark: box right 1218, content 1380, rail 1226, window 1280), in all three browsers. Portal tablet: already inside (0 of 20). Phone: no side rails.
- **With M-34** (`rail_frames.py m34`): 0 of 20 outside on portal desktop, tablet and Windows, all three browsers; the point at each button's centre is the button.
- **Nothing moves on screen:** 63-screen sweep, dry run vs dry run + M-34: 0 differ (2 by noise, 2 px). Open rail: `rails.py` all OK (hover opens, one click/tap acts once, Enter works).
- **Names kept:** every rail button has an `aria-label`, so the accessible names are unchanged in all three browsers ("Add bookmark", "Two-page", ...). Only WebKit's `innerText` of the page drops the collapsed labels (now zero-width) — not seen on screen, not used by assistive tech.
- Web UI's view: **(a)** is right for the portal as well; no change needed beyond your diff.

## Taken by the Foundation (patch 46 piece 2, commit 5837d6cc, byte for byte as sent) — N-7 (b), D-250: the portal's Settings footer names what it keeps (14 Dec, 11:50 IST)
Arun chose "Appearance is saved in this browser" (the footer shows under every Settings page, but the portal keeps only appearance). Exact diff against `platform/foundation` 53970eb1 (= foundation-pr45 6b1fc155 code): **`docs/web-ui/proposal/web-ui-n7-settings-footer-appearance.patch`** — 2 files, the words in `PlatformText.SettingsSaved` and their test row, nothing else.
- **Proof** (on 53970eb1 + the diff): build 0 warnings; tests 546 + 16 + 61 + 206 = **829 pass**. `test/settings_footer.py n7`: portal desktop, tablet and phone read "Appearance is saved in this browser" in Chromium, Firefox and WebKit, visible and in view; **Windows unchanged** ("Changes save automatically", "Stored on this device only"); no errors. Phone screenshot: `docs/web-ui/screenshots/webkit-n7-settings-footer-phone.png`.
- **Pros:** true on every Settings page (Reading, Saving etc. are not kept on the portal). **Cons:** a longer line (fits on the 390 px phone on one line).
- **Heads-up for Web and Web Test:** `platform/web-next` (W-10) and `tests/web-test/wt36_probe.py` on `platform/web-test` look for the exact words "Saved in this browser" (capital S) — the probe would report a failure once this lands. They need the new words.

## Taken by the Foundation (patch 47 piece 12, commit 9707886e, byte for byte as sent) — N-8 (b), D-254: Find filled from the selection opens highlighted, so typing replaces it (14 Dec, 20:15 IST)
Exact diff against `platform/foundation` **9687c8c4** (patch 47 pieces 1–11): **`docs/web-ui/proposal/web-ui-n8-find-highlights-selection.patch`** — 4 files, +50 −2:
- `wwwroot/js/reader.js`: new `focusSelect(el)` — `el.focus(); el.select();` in one step.
- `Pages/Reader.razor` `OpenFind()` (PDF): when the box was filled from the selection, `focusSelect` in place of `FocusAsync`; otherwise unchanged.
- `Pages/Reader.razor` `OnAfterRenderAsync` + `Pages/Reader.Shell.cs` `OpenViewerFind()` (Word, Excel, Markdown, text): a new `_selectViewerFind` flag, set only when the box was filled from the selection, makes the focus `focusSelect`.
- `tests/ChuvadiReader.Hosting.Tests/FindBoxTypingTests.cs`: `FindFromSelectionHighlightsTests` (2 tests), next to piece 11's test.
**Why one step:** M-36's held keys (shell.js `typeAheadFocus`) already type over a box whose text is all highlighted when it takes the focus. Focusing and highlighting together makes letters typed straight after Ctrl F replace the words too; highlighting after the focus would leave them added on ("INSIDErate"). `OnFindFocus` (a box focused some other way, nothing filled at Ctrl F) is left as it is.
**Proofs** (9687c8c4 + the diff): build 0 warnings; tests 546 + 16 + 61 + 220 = **843 pass**. New `test/find_selection.py` on a PDF, portal desktop, portal tablet (with a keyboard) and Windows, Chromium, Firefox and WebKit — **9 of 9 OK**: (1) select a word, Ctrl F → the box holds it, all highlighted, focused; (2) typing "rate" → "rate"; (3) select, Ctrl F and "rate" at once → "rate"; (4) select, Ctrl F, Enter → the box still holds the word (Enter looks for it); (5) nothing selected, Ctrl F, "rate" → "rate". The viewers' path: where a browser lets a word be selected (Firefox), the Word file's Find opens with it highlighted, typing replaces it and Enter keeps it. Also on this build: `find_typeahead.py`, `cmdbar.py`, `rails.py`, `rail_frames.py` 0 problems. Same behaviour on every profile, Windows included — as decided (all platforms).
**Pros:** the usual Find behaviour; small; M-36's held keys behave the same way. **Cons:** a shared-UI change; a person who wanted to add to the selected words now presses End first.

## For the Foundation — two Find gaps found while proving N-8 (not N-8; not decided; 14 Dec)
1. **M-36's held keys cover the PDF only.** `shell.js` line 124: `if (c === 'Ctrl F' && document.querySelector('.rdesk')) expectTyping(...)`. On a Word, Excel, Markdown or text file, letters typed straight after Ctrl F can reach the page before the box has the focus (find_selection.py, Word file, nothing selected: "rate" not in the box in all three browsers on all profiles in most runs). Lean: hold them for the viewers' Find too (`.rdesk, .rviewer`) — yours to judge, as M-36 is yours.
2. **The viewers' text can't be selected**, so their Find is never filled from a selection (RD39 / D-236 for viewers): `app.css` makes `.shell` `user-select: none` and turns it back on only for `.rpage` (the PDF page). A real mouse drag over a Word paragraph selects nothing. Put to Arun as **N-9** in OPTIONS-FOR-COORDINATOR.md.

## For the Foundation — patch 48 piece 3 (WT-40 (a)) checked on the portal (21 Dec, 17:45 IST)
Built from `platform/foundation` b36b6ecf: build 0 warnings; tests 547 + 16 + 61 + 221 = **845 pass**.
- **PDF** (`find_selection.py` with `FIND_REOPEN=1`): search "page", Escape, Ctrl F again → "page" comes back highlighted and focused; typing "rate" replaces it. All N-8 steps still pass. Portal desktop, portal tablet and Windows, Chromium, Firefox and WebKit: **9 of 9 OK**.
- **Word viewer, Ctrl F again while its Find is still open:** "patient" comes back highlighted; typing replaces it — **9 of 9 OK**.
- **One difference to know about (no fault, yours to judge):** the viewers' Find (Word, Excel, Markdown, text) **forgets** its words when it is closed (`CloseViewerFind`, Reader.Shell.cs line 1538, sets `_viewerFindInput = string.Empty`), while the PDF's Find keeps them (`CloseFind` doesn't clear `_findQuery`). So after Escape, Ctrl F on a Word file opens empty — no WT-40 problem there, but the two Finds behave differently. If they should match, either the viewers keep their last words (then piece 3's viewer line covers them), or the PDF's clears too — the first matches WT-40's expectation and the usual browsers' behaviour. Lean: viewers keep their words; a one-line change, for Arun with WT-40.

## Taken by the Foundation (patch 49 piece 1, commit 22cea88f, byte for byte as sent) — D-259: the viewers' words can be selected (N-9 (b)), and their Find keeps its words (22 Dec, 14:45 IST)
Exact diff against `platform/foundation` **25fe4fed** (code = Reader main a14b137, patch 48): **`docs/web-ui/proposal/web-ui-d259-viewer-text-and-find-words.patch`** — 4 files, +47 −1:
- `wwwroot/css/app.css`: next to the `.rpage` rule, `user-select: text` for `.dv-sheet` (Word), `.mdv-page` (Markdown) and `.sl-t` (a text or source file's line text — not `.sl-n`, the line numbers). The app around them stays not selectable (`.shell`). **Excel is left as it is (D-161):** click a cell and its stored value in the value bar is selectable; making grid cells selectable would fight cell selection. The web-page viewer is a sandboxed frame the app's CSS doesn't reach.
- `Pages/Reader.Shell.cs` `CloseViewerFind()`: no longer empties `_viewerFindInput` — closing takes the search, highlights and count away but keeps the words, as the PDF's `CloseFind` keeps `_findQuery`; WT-40 (a)'s line then brings them back highlighted.
- `tests/ChuvadiReader.Hosting.Tests`: `ViewerFindKeepsItsWordsTests`, `ViewerTextSelectableTests` (2 tests) in FindBoxTypingTests.cs, and one line in the .csproj copying `app.css` into `UiSources` next to `reader.js`.
**Proofs** (25fe4fed + the diff): build 0 warnings; tests 547 + 16 + 61 + 226 = **850 pass**. New `test/viewer_select.py` — a real mouse drag over a paragraph of a Word, Markdown and text file selects its words; a drag over the app bar selects nothing; a drag over line numbers takes no digits; the selected words fill Find highlighted (RD39 + N-8); typed "patient", Enter, Escape, Ctrl F → "patient" back highlighted, typing replaces it. Portal desktop, portal tablet and Windows, Chromium, Firefox and WebKit: **27 of 27 OK**, no errors. `find_selection.py` (FIND_REOPEN=1): **18 of 18** — the Word file is now covered too (before, a person couldn't select there). Sweep vs Reader main a14b137: **0 of 63 screens differ** (2 noise). Before the diff (14 Dec), a real drag over a Word paragraph selected nothing.
**Pros:** copy from Word, Markdown and text files; RD39 and N-8 work there; both Finds behave the same. **Cons:** a shared-UI change; on touch, a long press now selects words in these viewers, as it already does on PDF pages.

## For the Foundation — patch 49 piece 2 (AT-55) checked on the portal (22 Dec, 18:45 IST)
The portal switches the shell live too: Web's `WebPlatform.Update` (fed by `portal.js` on resize) raises `FormFactorChanged` when the window crosses the phone or tablet width — a tablet rotating, a browser window narrowed. So AT-55 applies to the portal as well as Android.
- My preview now has the same switch (`POST /_preview/form-factor?ff=phone|tablet|desktop`, preview-only, like your `/__preview/form-factor` in the mobile preview). New `test/shell_switch.py`: a 12-page PDF, scroll to a page, switch, the middle of the view must be the same page, the pages in view drawn; then scroll somewhere new in the new shell and switch back (proves the new desk reports scrolling). Portal tablet ↔ phone and portal desktop ↔ phone, 6 switches each.
- **With piece 2** (foundation 8231b053): build 0 warnings; tests 547 + 16 + 61 + 226 = 850 pass; **6 of 6 OK in Chromium, Firefox and WebKit** (36 switches), no errors.
- **Without it** (22cea88f, piece 1 only): **6 of 6 fail** — the place slips a page on the switch (page 5 → 6, 8 → 7, 8 → 9), in all three browsers. So piece 2 fixes it on the portal too.

## Heads-up for patch 51 (D-265: Word W-A, Excel X-A) — what the portal will check (25 Dec)
Not a diff; three points from the portal side, so the Foundation can build them in rather than meet them in my dry run.
1. **Phone (412 px).** W-A's Narrow is "about 600 px", wider than the phone's window, so it needs the same "the window as the limit" cap the sheet has today; on the phone Narrow, Normal and Wide then all come to the window's width. Suggest the View card still shows the choice (so it holds when the phone turns or the shell switches, AT-55) rather than greying it out. My `shell_switch.py` will check the width survives a shell switch.
2. **X-A Wide and very long cells.** "As wide as its longest value" with no upper limit makes one column thousands of pixels wide for a cell holding a paragraph. Suggest a cap (e.g. the window's width) with the rest wrapping, as Excel's own double-click does in practice for wrapped cells.
3. **Measuring on the portal.** If "longest value" is measured in the browser (JS) rather than estimated on the server, each measurement is a round trip on the portal and the three browsers measure fonts slightly differently (I've seen 1–3 px per column between Chromium, Firefox and WebKit). Suggest measuring once per sheet in one call, and the tests allowing a few pixels per column.
