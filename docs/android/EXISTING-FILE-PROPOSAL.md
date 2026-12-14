# Android — proposed changes to existing chuvadi-reader files

One proposal for Arun to approve in one go (rule 4). Each change: exact diff, why, pros and
cons, and how it was verified. **Nothing here has been applied to chuvadi-reader.** Diffs are
against `c7b9e44`. Items are added as they are confirmed; approval can be per item.

Status (7 Nov): P-01 applied centrally by Foundation. P-02 waits on the Reader chat. P-03 moved to the
Mobile app UI chat. P-04 covered by Foundation's host kit. P-05 withdrawn. **P-06 decided (a) by the
coordinator, for Foundation's combined patch.**

---

## P-01 `src/ChuvadiReader.Core/ChuvadiReader.Core.csproj` — individual chuvadi-pdf packages
Rulebook + library report decision 11: individual packages, not the `Chuvadi.Pdf` umbrella. The
umbrella also pulls `Pdf.PdfA` (4.3 MB), the deprecated `Fonts.Bundled` (2.3 MB) and `Fonts.Woff2`,
plus `Color` and `Xfa`, none of which the Reader uses. The list below is exactly the chuvadi-pdf
namespaces Core and Ui `using` today.

```diff
@@ -1,17 +1,35 @@
 <Project Sdk="Microsoft.NET.Sdk">
   <PropertyGroup>
     <TargetFramework>net10.0</TargetFramework>
+    <!-- One version for every chuvadi-pdf package (they are mono-versioned; never mix). -->
+    <ChuvadiPdfVersion>3.31.1</ChuvadiPdfVersion>
   </PropertyGroup>
 
   <ItemGroup>
     <!--
-      chuvadi-pdf consumed ONLY as its packaged distribution (the Chuvadi.Pdf
-      meta-package), restored from the local feed in ./localpackages via the
-      solution nuget.config. No project reference, no vendored source.
-      The meta-package pulls Chuvadi.Pdf.Documents + Chuvadi.Pdf.Svg (and the
-      rest of the cross-platform modules), which is what ChuvadiPdfReader uses.
+      chuvadi-pdf consumed ONLY as its packaged distribution, restored from the
+      local feed in ./localpackages via the solution nuget.config. No project
+      reference, no vendored source. Individual packages, not the Chuvadi.Pdf
+      umbrella: exactly the modules Core and Ui use (the umbrella would add PdfA,
+      Color, Xfa and the deprecated Fonts.Bundled / Fonts.Woff2, ~6.7 MB).
     -->
-    <PackageReference Include="Chuvadi.Pdf" Version="3.31.1" />
+    <PackageReference Include="Chuvadi.Cryptography" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Primitives" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Objects" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.IO" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Documents" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Graphics" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Images" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Forms" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Authoring" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Operations" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Rendering" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Rendering.DisplayList" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Svg" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Text" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Redaction" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Signatures" Version="$(ChuvadiPdfVersion)" />
+    <PackageReference Include="Chuvadi.Pdf.Watermark" Version="$(ChuvadiPdfVersion)" />
     <PackageReference Include="Chuvadi.Docs" Version="1.1.0" />
     <PackageReference Include="Chuvadi.Sheets" Version="1.1.2" />
   </ItemGroup>
```

- **For:** smaller app on every platform (most on phones); deprecated packages out; the version
  is one property.
- **Against:** 17 references instead of 1; a future Core feature that needs a new module (e.g.
  Xfa, PdfA) must add its reference.
- **Behaviour change:** none intended — same 3.31.1 code; only unused modules drop out. The test
  project keeps its own umbrella reference (fixtures), unchanged.
- **Verified (sandbox):** Core, Ui and the test project build with 0 warnings; **all 161 Reader
  tests pass**. Not yet verified: the Windows WPF host build (needs Windows CI), and the measured
  size saving on the Android package (next session).

## P-02 Chuvadi.Sheets 1.1.2 → 2.0.1 — diff to follow
Rulebook version. Breaking: namespace `Chuvadi.Sheets.Excel` → `Chuvadi.Sheets.Model` (one using
in Core), `XlsxFormatException` catches, streams no longer closed by the library. Affects every
platform — probably better owned by the Reader chat; listed here because the rulebook pins 2.0.1.

## P-03 Phone layout hooks — diffs to follow (DECISIONS A-07)
`Layout/MainLayout.razor` and `Pages/Reader.razor` (+ Bench/Redact pages) — render the phone shell
on `data-form-factor="phone"` instead of the top bar, left bar and side rails.

## P-04 Shared host pieces (optional) — diffs to follow (DECISIONS A-06 #4)
Move `theme.js` into `ChuvadiReader.Ui/wwwroot/js/` and the host service registrations into one
`AddChuvadiReaderCore()` in Core, so each host stops copying them.

## P-05 — withdrawn (6 Nov)
A-10 is solved host-side through `IAccount` (Foundation's `UserProfileService` reads it first); no Core edit.

## P-06 Back closes the open card — for Foundation's combined patch (coordinator decision (a), 7 Nov) — **taken by Foundation**
Patch: [`proposal/applied/P-06-back-closes-card.patch`](proposal/applied/P-06-back-closes-card.patch) (in Foundation), against
platform/foundation **2fafb60**; applies cleanly to 2fafb60 and to **615afde** (third combined patch). Files: `Ui/Pages/Reader.razor` (+3 lines:
inject `IAppLifecycle`, subscribe, unsubscribe) and `Ui/Pages/Reader.Shell.cs` (+28: `OnBackRequested`).

What it does: on the system Back gesture, if a card is open (measure included), the Reader closes it
exactly as Escape does and consumes the gesture; otherwise it returns false and the host does its
default (previous screen, then leave the app). Sheets come first on the phone: PhoneShell subscribes
before the page does (the layout initialises before its body), and the host stops at the first handler
that consumes.

- **Why:** on the tablet the Print card stayed open on Back (emulator run 42281134585, both tablets);
  only PhoneShell's sheets listened.
- **Windows unchanged:** the kit's `NoAppLifecycle` never raises `BackRequested`; the subscription is one
  delegate added at page start (no JIT of the handler unless raised).
- **Verified (sandbox):** on 615afde + Mobile UI 745ef8e + this patch: Platforms solution with `-warnaserror`
  0 warnings, 0 errors; tests 171 + 33 + 12 + 19 pass; Android host 0 warnings. On device: `platform.py` "back closes an open card (Print) and stays on the same screen" (same
  route, same tab) — will run when GitHub Actions runs again.
- **Not included (say if wanted):** Back closing the pages drawer or the find bar (Escape closes both on
  the desktop). Same pattern, a few lines each.

## P-07 Open from another app: no duplicate "/reader" history entry — **taken by Foundation (seventh combined patch part 2a, 9fbed93)**
Patch: [`proposal/applied/P-07-no-duplicate-reader-history.patch`](proposal/applied/P-07-no-duplicate-reader-history.patch), against
platform/foundation **8098695**; one file, `Ui/Layout/MainLayout.razor` (+9 −1).

`OnOpenRequested` navigates to `/reader` on every open request, even when the Reader is already showing (it takes the
request live through `OnOpenRequestedLive`). Each extra navigation adds another `/reader` entry to the WebView
history. On Android, Back walks that history after the Ui declines, so each one is a Back press that does nothing
visible: round 5 counted 4 such presses after 4 opens (DOCX, XLSX, Share, no-print), on all four emulators. The change
navigates only when the Reader isn't the current page.
- **For:** Back on Android goes straight through real screens; no behaviour change on any desktop (no history Back
  there, and the Reader already consumed the request without the navigation).
- **Against:** one more condition in MainLayout.
- **Verified (sandbox):** Platforms `-warnaserror` 0 warnings; tests 171 + 54 + 32 + 16 pass. On device: round 6
  (the composition applies Android's pending proposals), check "back steps back … with no dead presses".

## P-08 Paths shown to the person go through a host seam, `IPathLabels` (AT-07) — **decided (a), D-146 — taken by Foundation (twelfth combined patch part 4, c91a581)**
Patch: [`proposal/P-08-path-labels.patch`](proposal/applied/P-08-path-labels.patch), against platform/foundation **022b7c0** (applies
on it alone, and on 022b7c0 + Mobile UI 558a276); 16 files, +89 −23. Rebased 9 Nov 07:30 onto the typed registrations:
the seam is `Seam<IPathLabels, PlainPathLabels>(services, life)`, and `TypedRegistrationTests` pins it.

AT-07: on Android every document and picked folder is a working copy in the app's private cache, and the Ui put the
path in front of the person as a `title` (tooltip, and the accessible name TalkBack reads) or as text: tablet and phone
tabs, Home's cards, rows, pinned rows, category folder and watched folder, Library's folder and rows, Merge and Split
sources, the Export / Press / Scatter folder lines in the Reader, Bench and Library, and Settings' save, watched and data
folders. So TalkBack read `/data/user/0/in.chuvadi.reader/cache/work/open/1429e6d5…/report.pdf`.

**What the patch does**
- `ChuvadiReader.Platform/Services.cs` — the contract and its default:
  ```csharp
  public interface IPathLabels { string Describe(string? path); }               // the person-facing label; "" for null
  public sealed class PlainPathLabels : IPathLabels { … => path ?? string.Empty; } // kit default: the path itself
  ```
- `ChuvadiReader.Hosting/ChuvadiReaderServices.cs` — `Seam<IPathLabels, PlainPathLabels>(services, life)` after
  `IFileManager` (typed, so the trimmer keeps its constructor — AT-03); `TypedRegistrationTests`' pinned list gains
  `"IPathLabels = PlainPathLabels"`.
- Ui (13 files) — `@inject ChuvadiReader.Platform.IPathLabels PathLabels` and `PathLabels.Describe(…)` in the 23 places
  above. Nothing else changes in the markup.
- Tests (Hosting.Tests):
  - `Default_path_labels_show_the_path` — the kit's default is `PlainPathLabels` and returns the path exactly (desktops
    unchanged), `""` for null.
  - `Ui_shows_paths_only_through_path_labels` — a drift guard: reads every `.razor` in the Ui (copied as text, like the
    Windows drift test) and fails on any `title`, `aria-label` or `Text` parameter, or any text node, that shows a
    `…Path` / `…Folder` value directly. Checked to catch all 23 old lines and none of the new ones.

**Behaviour:** Windows, macOS, Linux and Web: identical (the default returns the path, so the tooltip and the visible
paths are character for character what they were). Android: `AndroidPathLabels` (host, on `platform/android`) answers
from the document links — device storage shows its place there (`Download/report.pdf`), another app or a cloud provider
shows the name, a picked folder shows its own place and the file's place in it; the app's data folder (Settings › About)
shows as it is.

**Decision (D-146):** (a). For: each platform gets the truthful label; Windows doesn't change. Against: one more contract
member. Rejected: (b) the file name everywhere (takes the full path from Windows, leaves Android's folders wrong); (c)
readable working-copy paths (TalkBack still reads a meaningless location).

**Verified (sandbox), on 022b7c0 + Mobile UI 558a276 + this patch:** Platforms `-warnaserror` 0 warnings; Core 212,
Hosting 66, MobileUi 16, WebUi 39 pass; Android Debug and Release `-warnaserror` 0 warnings. Earlier, on 42461ba alone + this patch: Platforms solution `-warnaserror` 0 warnings, 0 errors; Hosting
tests 61 pass. On 42461ba + Mobile UI 1f4b4c3 + this patch: Core tests 210, Hosting 61, MobileUi 16, WebUi 39 pass;
Android host Debug and Release `-warnaserror` 0 warnings. On device, run 42541330985 (phone and tablet API 36, first
version of the patch): `platform_checks.py` "no private cache path in tab, card or row titles, accessible names or text"
pass on both.

## P-09 Status messages name folders through `IPathLabels` (AT-21) — **approved by Arun (D-190) — taken by Foundation (patch 29, 71754e1)**
Patch: [`proposal/P-09-folder-messages.patch`](proposal/applied/P-09-folder-messages.patch), against platform/foundation-pr
**07ed3ca** (applies on it alone, on 07ed3ca + Mobile UI a1dfb40, and on foundation-pr 89ac6b2); 4 files, +24 −5.

AT-21: after **Bind all** the tablet said "Bound 2 desks into /data/user/0/in.chuvadi.reader/cache/work/folder/b7b7…".
P-08 put titles, accessible names and visible paths through `IPathLabels`, but five status messages still print the
folder they were given:

| file | message |
|---|---|
| Bench.razor | `Bound {n} desks into {folder}` |
| Bench.razor | `Scattered {n} pages into {_scatterFolder}` |
| Bench.razor | `Exported {n} images into {_expFolder}` |
| Reader.razor | `Exported {n} files → {_expFolder}` |
| Split.razor | `Wrote {n} files to {dir}.` |

Each becomes `{PathLabels.Describe(…)}` (all three pages already inject `PathLabels`). Desktops: unchanged (the default
returns the path). Android: the picked folder's own place, e.g. "Bound 2 desks into Download/at-bind". The other "saved"
messages already name the file alone (`Path.GetFileName`). New drift test in Hosting.Tests,
`Ui_messages_name_folders_through_path_labels`: fails on any `$"…{folder|dir|path|…Folder|…Path|…Dir}"` in the Ui's
markup; it catches all five old lines and none of the new ones. Not an API change: one more use of the D-146 seam.

**Verified (sandbox):** on 07ed3ca + Mobile UI a1dfb40 + this patch: Platforms solution `-warnaserror` 0 warnings;
Hosting 92, MobileUi 16, WebUi 41 pass; Android Debug 0 warnings.

## P-10 Back while a question is on screen is Cancel (D-205) — **taken by Foundation in patch 36 (PR #30, Reader main 666d28f)**
Patch: [`proposal/P-10-back-cancels-question.patch`](proposal/applied/P-10-back-cancels-question.patch). **Rewritten 30 Nov on
Reader main 4ffd755 (patch 35)**, where the patch-34 version no longer applied. Patch 35's new choice question (D-223,
"which lock") is cancelled by Back too, as Escape does. One file, `src/ChuvadiReader.Ui/Layout/MainLayout.razor`, +28 −0.

Today, Android's Back while the close question is showing does nothing. The question stays, and the host sees that one
is already asked. The Ui already treats Escape there as Cancel. The patch:
- injects `IAppLifecycle`;
- subscribes `OnBackOnQuestion` to `BackRequested` in `OnInitialized`, before the phone and tablet shells subscribe, so
  a question is answered first; and unsubscribes in `DisposeAsync`.

`OnBackOnQuestion`:
- **Close question on screen** (`_closeAsk`): answers Cancel, unless a save is running (`_closeAskBusy`). Either way it
  returns true, so the screen never moves under the question.
- **Page-operation question on screen** (`_pageOpAsk`, patch 33): answers "don't go on", the same as Escape.
- **Otherwise:** returns false, so nothing changes.

Hosts without Back never raise the event, so desktops and the web are unchanged.

If Foundation wants Back to cancel only the close question, drop the `_pageOpAsk` block. I recommend keeping it: the
same reason applies, and Escape already does it.

No API change: one more use of the existing `IAppLifecycle.BackRequested` seam. The Android host needs no change: its
D-190 path already stays in the app when `ConfirmCloseAsync` returns false.

**Verified:**
- Sandbox, on 9e00fdf + Mobile UI df420b5 + this patch: Android Debug and Release `-warnaserror` 0 warnings; Core 448
  (+6 skipped), Hosting 103, MobileUi 16, WebUi 41 pass.
- On device: `platform_checks.py` 7e, "Back on the close question is Cancel" and "…the next Back asks again"
  (see the build log for the run).

## P-11 A save into the opened file asks the host first, so a refused save writes nothing (AT-34) — **taken by Foundation in patch 36 (PR #30, Reader main 666d28f)**
Patch: [`proposal/P-11-check-source-before-writing.patch`](proposal/applied/P-11-check-source-before-writing.patch). Written
against platform/foundation-pr36 **63472eb** (patch 36, which carries P-10). It also applies to 41e5285 (patch 35)
with P-10. 4 files, +102 −0.

**Why.** On Android the tab works on a copy, so `SourceGuard` can't see the person's document. Since AT-34 the Android
host refuses the write-back when the document was replaced or deleted, and the person's file is safe. But the three
saves into the opened file have already replaced the working copy by then (`SourceGuard.ReplaceAtomically` inside
`Tabs.ReloadActiveAsync`). After a refusal, the tab therefore shows the marks flattened into the page *and* still
waiting to be saved. Save as is still right, because it writes from `WorkSource`.

**The change.**
- `src/ChuvadiReader.Platform/Services.cs`, `IFileWriteBack`: new member
  `Task CheckSourceAsync(string localPath, CancellationToken ct = default)`, with a default body that does nothing.
  So the desktop hosts, Web and Mac need no change, and nothing else changes for them.
- `src/ChuvadiReader.Ui/Components/Platform/WriteBackExtensions.cs`: `CheckSourceOrThrowAsync(path)`, the twin of
  `DeliverOrThrowAsync`. It returns at once where `IsNeeded` is false or there's no path.
- `src/ChuvadiReader.Ui/Pages/Reader.razor`: the three saves that write into the opened file call it right after
  `TabSave.Prepare(…, intoSource: true)`, before anything is written: Save with marks (`SaveInPlace`), the stamp
  (`RunStamp`, when into the source) and Save bookmarks into the file.
  - The host throws Core's `SourceChangedException` with SourceGuard's own sentence. Each site's existing catch shows
    it, and SaveInPlace offers Save as, exactly as for D-210 on desktop.
- `tests/ChuvadiReader.WebUi.Tests/WriteBackCheckTests.cs`: 5 tests covering:
  - replaced and moved: the sentence comes through;
  - desktop: a no-op;
  - a host without its own check: the default lets the save go on;
  - no path: no call.

**The Android host side is already on platform/android.** `AndroidFileWriteBack.CheckSourceAsync` makes the same
size-then-hash check as `CommitAsync`. Until P-11 is in Foundation it is just a public method; once it is, it
implements the interface member. `CommitAsync` keeps its own check, because the document can change between the two.

**Verified:**
- On 63472eb + P-11: Core, Hosting, Platform and Ui build with `-warnaserror` and 0 warnings; Core 490 (+6), Hosting
  103, MobileUi 16, WebUi 51.
- In the Android composition (41e5285 + Mobile UI 6e1d634 + P-10 + P-11): Android Debug 0 warnings, WebUi 46.
- On the tablet emulator, check 7g: after a refused save, the app's working copy has the same md5 as before.

## P-12 Back nothing on screen took goes Home; on Home it leaves (D-234, AT-40) — **decided by Arun (D-234); pending, for Foundation (the patch after engine step 1)**
Patch: [`proposal/P-12-back-goes-home.patch`](proposal/P-12-back-goes-home.patch). Written against
platform/foundation-pr37 **5266b15** (patch 37). 3 files, +21 −1.

**Why.** AT-40: on Android, when nothing on screen took Back, the host passed it to the web view's history. Every file
opened adds a Home → Reader step to that history, so with 12 files open Back went Home, Reader, Home, Reader… and never
left. D-234 (option a): Back from any screen goes to Home, and Back on Home leaves the app, asking first if anything is
unsaved. The host stops walking the history. The host can't tell where the Ui is or send it Home itself (the
navigation lives in the Ui's scope), so it needs this hook.

**The change.**
- **`src/ChuvadiReader.Platform/Services.cs`, `IAppLifecycle`:** a new `event Func<bool>? HomeRequested`, raised by the
  host only after `BackRequested` found no taker. Hosts without Back never raise it. Only two classes implement
  `IAppLifecycle` on any branch: the default below, and the Android host.
- **`src/ChuvadiReader.Hosting/Defaults.cs`, `NoAppLifecycle`:** the event, empty like the others.
- **`src/ChuvadiReader.Ui/Layout/MainLayout.razor`:** `OnBackGoHome` returns false on Home (`Path == "/"`); anywhere
  else it navigates to "/" and returns true. It is subscribed in `OnInitialized` and unsubscribed in `DisposeAsync`.
  Questions, sheets and cards still take Back first: they are `BackRequested` handlers, so they run before it.

**The Android host side** is on platform/android:
- `AndroidLifecycle.HomeRequested` / `RaiseHomeRequested`.
- `MainActivity`'s Back:
  1. `BackRequested`; if nothing took it,
  2. `HomeRequested`; if not taken (on Home),
  3. ask if anything is unsaved (D-190, D-194), then leave with `MoveTaskToBack(true)`, which is what Android does
     itself for a root activity's Back on 12 and later. MAUI's history callback is never reached.
- `SessionRoute.CanGoBack` is gone.

**Verified:**
- On 5266b15 + P-12: Platform, Hosting and Ui build with `-warnaserror` and 0 warnings.
- Composition (+ Mobile UI f4f6ad6): Android Debug 0 warnings; Core 497 (+10), Hosting 103, MobileUi 16, WebUi 51.
- Device check 7 now requires, with files open: one Back goes Home, the next leaves from Home (after the Arrange
  question), and no more than 3 presses in all. See the build log for the run.

## P-13 · `src/ChuvadiReader.Ui/ChuvadiReader.Ui.csproj`: Microsoft.AspNetCore.Components.Web 10.0.0 → 10.0.16 (13 Dec)

**Why.** Run 99 (13 Dec) failed at restore on the unchanged main 38c40fe: `NU1903: Package
'Microsoft.Extensions.Validation' 10.0.0 has a known high severity vulnerability, GHSA-rqwp-67g9-2w53`, raised as an
error by `-warnaserror` in `ChuvadiReader.Hosting` and `ChuvadiReader.Android`. The advisory went out during the pause;
nuget.org flags every Validation version from 10.0.0 to 10.0.15, and 10.0.16 (8 Dec) is clean. Validation comes in
through Components.Web → Components.Forms, so it reaches every host, not only Android (Windows' Components.WebView
10.0.15 is in the same range; Ui's higher reference wins once bumped).

**Patch.** `docs/android/proposal/P-13-components-web-10.0.16.patch` (one line plus a comment). The Android composition
applies it until Foundation takes it.

| Option | For | Against |
|---|---|---|
| **(a) Bump Components.Web to 10.0.16 in Ui.csproj** | Fixes the advisory for every host at the source; one line | Moves the Blazor packages a patch level (10.0.0 → 10.0.16); every host's CI should run |
| (b) Pin only Microsoft.Extensions.Validation 10.0.16 (a direct reference in Ui.csproj) | Smallest version movement | A second Microsoft package to keep in step by hand; the comment says Components.Web is the one allowed |
| (c) Suppress NU1903 | Nothing moves | Hides a real high-severity advisory; a workaround — not offered |

**Lean: (a).** Foundation's to take into the next combined patch; Windows and Linux CI should confirm.

## P-14 · `src/ChuvadiReader.Hosting/Engine/EngineConnection.cs`: an engine's last words are its own (14 Dec)

**Why.** Android's engine proofs (run 113): after an engine ended for memory, every later crash of a new engine was
reported as "memory" ("it needed too much memory") instead of "stopped". `LastDyingLine` is kept from the engine before
and decides the reason of the next stop. Any host is affected (desktop: a job-object or RLIMIT stop that writes "Out of
memory", then a crash); Android saw it first because its engine says "Out of memory" when it ends itself (D-221's stop).

**Patch.** `docs/android/proposal/P-14-dying-line-per-engine.patch`: `LastDyingLine = null` when a new engine starts,
plus `EngineReasonPerEngineTests` (a memory stop, then a crash; the second reads "stopped"). The test fails without the
line and passes with it. Android's composition applies it until Foundation takes it. No option to choose: it is a bug.
