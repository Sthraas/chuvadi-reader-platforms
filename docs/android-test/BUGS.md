# Android Test — bugs

Severity: **S1** blocks release or loses data · **S2** feature broken or wrong · **S3** visible defect with a workaround · **S4** cosmetic / hygiene.
Owner: **Android** (host) · **Mobile UI** (look) · **Foundation** (shared Ui/Core, legal drafts) · **Library** (Arun) · **Coordinator** (decision).
Status: open · fixed (commit) · verified (run).

Composition under test (round 1): Foundation `839d39d` + Mobile UI `95b9d79` + Android `7ec8017`, built from clean in
run [42518447149](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42518447149) (artifact `audit`).

---

## Patch 36/37 checks verified (not bugs), R21–R22b
- **B-38** Mark's permissions-password field keeps every key; the right one turns Mark on. Phone and tablet.
- **D-225 (1)** headers and footers held: Protect's stamp card says why; Arrange's Header / footer greyed and answers a press. Phone and tablet.
- **D-225 (2)** a file that forbids assembling pages asks for its permissions password first.
  - A wrong one says "That isn't this file's permissions password." and writes nothing.
  - The right one goes on, and every new file keeps the same restrictions.
  - Phone and tablet (R22b).
- **B-40** the sheet pager skips a hidden sheet both ways. Phone and tablet.
- **D-227** phone Arrange ⋮ › Open session…, on patch 36 and patch 37.
- **AT-33, AT-36 / B-39, AT-39, AT-34 via P-11**: closed (see their entries).

## Decisions recorded (D-232, 1 Dec 2026)
- **Share:** one file at a time in Phase 1. Multi-file Share is not a bug. My checks share one file per case.
- **"Saved → <file>" after every save:** yes. Foundation adds it to the shared Ui in the patch after engine step 1. I'll check it as a message on both devices then (AT-36 is already closed by B-39 on the card).
- **AT-14 (C):** deferred to the Android engine step, which rebuilds how files open. It doesn't block the Phase 1 sign-off. I keep recording the times every round (AT-13 cold open: phone 3.7–4.3 s, tablet 6.8–7.5 s).

## Decisions recorded (D-234, 1 Dec 2026, platforms main 210f602)
- **AT-40:** option (a). Back in the Reader goes to Home; Back on Home leaves, asking first if anything is unsaved. Comes in the patch after engine step 1.
  - Re-test then, phone and tablet: 12 files open, an unsaved mark. Expect Reader → Home on the first Back, the question on the second, and Cancel keeps the app (P-10). Also with nothing unsaved: the second Back leaves with no question.
- **B-41: CLOSED (R28b–d, all four: the counter counts only shown sheets).**  (confirmed again R23/R23b on phone and tablet: "3 / 3" on SheetThree) with hidden sheets off, the Excel sheet counter counts only the shown sheets. Same patch.
  - I already see it on patch 37: on `sv-hidden.xlsx` (3 sheets, 1 hidden) the counter read "sheet 3 / 3" on SheetThree (R22, RESULTS.md). Expected "2 / 2".
  - New automatic check SV-27b from round 23: SheetOne 1 / 2, Next → SheetThree 2 / 2, Previous → 1 / 2. It will fail until the patch lands; that is expected, not a new bug.

## For Arun's decision (logged overnight 3 Dec, Android Test)
### AT-46 · **CLOSED (R28, all four): Open with on Arrange opens the file as a document** | S3 · Foundation (shared Ui, incoming files) · **open, fix decided** (3 Dec: option (a), Open with and Share always open the file as a document; waits on patch 43's "opened" contract) (R24 + R24b, phone and tablet, 6 of 6) — "Open with Chuvadi" while Arrange is showing doesn't open the file
**Steps:** open Arrange. From another app (Files, a mail attachment) choose Open with › Chuvadi on a PDF, then on a .txt.
**Seen:**
- the PDF goes onto the shelf ("Added 1 file to the shelf.") and no tab opens;
- the .txt is refused with "Only PDF files can be added to the shelf.";
- from Home or the Reader, the same files open as documents (SV-17 passes).

Screenshots: `screenshots/r24/tablet-open-with-pdf-on-arrange-goes-to-shelf.png`, `…-txt-on-arrange-refused.png`.
**Why it matters:** the person asked to open the file. Where it goes now depends on which screen the app was last left on, and for text, Markdown and HTML (D-205) the answer is a refusal.
- (a) Open with and Share always open the file as a document (a tab in the Reader), whatever screen is showing. Adding to the shelf stays a deliberate act (Shelf › Add a file, or dragging).
  - Pro: one predictable rule, the one Android users expect.
  - Con: someone arranging pages has to add the file to the shelf themselves.
- (b) On Arrange, PDFs go to the shelf, with the message saying so and an "Open instead" action; anything else opens as a document.
  - Pro: keeps the shortcut for people building a file.
  - Con: two rules, and the shelf is hidden on the phone.
- (c) Ask each time ("Open it, or add it to the shelf?").
  - Pro: never wrong.
  - Con: an extra question on every incoming file while Arrange is showing.

**My lean: (a).** Probably Foundation's: the shared Ui decides where an incoming file goes. I haven't checked the Windows drop path, which may be where the shelf rule came from.

### AT-47 · **CLOSED (R27 + R28, all four)** | **fixed (Mobile UI b17895d), verified R27 on both tablets**; close after round 28 — was: S4 · Foundation / Mobile UI (Arrange shelf) · **open, with Foundation for patch 42** (R24, tablet landscape, all 5 themes) — two new shelf tools are 43 px tall
"Collapse all" (`shelf-tool`, 84.7 × 43) and "Interleave" ("Weave two files page-for-page…", 76.3 × 43) in landscape Arrange are under the 44 dp touch rule. Portrait and the phone pass. Screenshot: `screenshots/r24/tablet-landscape-arrange-shelf-tools-43px.png`. They are new with patch 38's Mobile UI or Foundation; round 23 had 30 of 30. **Fix:** `min-height: 44px` on `.shelf-tool` in the tablet shell.

### AT-45 · **CLOSED (R27 + R28, all four)** | **fixed in patches 41/42: no question for plain files (R27, all four)**; round 28's SV-36 checks a form file still asks — was: S4 · Foundation (D-198 question) · **open, fix decided** (3 Dec: option (a), Merge, Split and Bind ask only when something would be lost) — was **needs a decision** (23c + 23d, phone and tablet, 4 of 4) — Merge asks "The new file will not have everything" even when every file says "none of what is left out"
**Steps:** Arrange › Merge files…, three plain PDFs (no forms, links, outline, layers), Merge & Save.
**Seen:** the question comes up and lists each file as "none of what is left out" (`screenshots/r23c/tablet-merge-question-nothing-left-out.png`). Continue then works and the merged file is right.
**Why it matters:** a warning that says nothing will be lost teaches people to tap Continue without reading, which is exactly what D-198 is there to prevent.
- (a) Ask only when at least one file would lose something; otherwise go straight to the save picker.
  - Pro: the question means something every time it appears.
  - Con: page operations behave in two ways (sometimes ask, sometimes not), which needs a line in the help.
- (b) Keep asking every time, but say it plainly when nothing is lost ("Nothing is left out of these files.") with Continue first.
  - Pro: one predictable flow; still honest.
  - Con: an extra tap on every merge, split and bind until engine step 2.
- (c) Leave it.
  - Pro: no work.
  - Con: a self-contradicting message.

**My lean: (a).** It's shared Ui (Foundation), and D-198 ends when the engine keeps everything, so it is small and temporary either way.

### API 35 coverage — **decided D-239 (3 Dec): (d) one round per patch on API 35 with the donor WebView, plus (a) one real Android 15 phone before release.** Set up from round 24i: `run-emulator.sh` checks the update screen on the stock WebView first, then installs the donor and runs the round's suites when run.json has `"api35_full": true`.
Android lists (a) a real Android 15 phone, (b) a Chromium WebView download in CI, (c) dropping API 35. Android Test already has the tooling for a fourth:
- (d) **Donor WebView:** my workflow's donor job takes Google's own WebView out of the API 36 system image (no download from outside; the emulator image is already in CI) and installs it on the API 35 emulator. My rounds 1–4 ran the whole app on API 35 this way. Since 9 Nov (decision (c)) `run-emulator.sh` runs only the update-screen check there.
  - Pro: full suites on Android 15 in CI with no new external source; the update screen is still checked on a stock image.
  - Con: about 60 more emulator minutes a round if every suite runs; the donor WebView is newer than what many real Android 15 phones have.

**My lean: (d) for one round per patch (design + function + saves on tablet-35 and phone-35), plus Android's (a) before release.** That uses tooling that already exists and keeps CI free of new externals.

### Release note: versionCode stays 1 (not a bug today; flagged for the store build)
Both builds I installed for R-08 (a941cff and 3a1843f) say `versionCode=1`, `versionName=1.0.0` (`src/ChuvadiReader.Android/ChuvadiReader.Android.csproj`: `ApplicationVersion` 1). Play refuses an update whose versionCode isn't higher than the one installed, so the first update after release would be refused.
- (a) Android sets `ApplicationVersion` from the release pipeline (for example the CI run number) for store builds.
  - Pro: never forgotten. Con: numbers jump.
- (b) Bump it by hand in the release checklist.
  - Pro: tidy numbers. Con: easy to miss.

**My lean: (a).** It's Android's (host project). Not a Phase 1 blocker, but it has to be in place before the second store release.

## AT-48 · **CLOSED (R27 + R28, all four)** | **fixed (Mobile UI b17895d), verified R27 on both phones**; close after round 28 — was: S3 · Foundation / Mobile UI (Press card, phone) · **open, with Foundation for patch 42** (R24f + R24g, phone, 2 of 2) — the Press card's controls are 14–34 px tall on the phone
**Steps:** phone, Arrange, shelf › a file's Press button. Screenshot: `screenshots/r24/phone-press-card-small-targets.png`.
**Seen (heights):**
- Close: 26 px.
- Light / Balanced / Strong: 28 px.
- "change…" (the folder): 14 px.
- Press →: 34 px.

Every other card on the phone meets the 44 dp rule. The card itself fits on screen (364 × 243).
**Also seen, working:** Press → writes `Documents/Chuvadi Documents/Compressed/sv-desk-pressed.pdf`, where the Files app shows it (AT-23's route holds).
**Fix:** the phone's 44 px rule for card buttons and chips (as `.closeq .fc-btn` got for AT-25) applied to the Press card, with "change…" given a 44 px hit area.
**Same on the phone's Scatter card (R24j):** Close 26 px, "change…" 14 px, Scatter → 34 px. Probably every desk-tool card shares these styles.

## AT-50 · **CLOSED (R28 phone portrait, R28b tablet landscape, R28c phone landscape): the desk menu is a bottom sheet and every tool can be reached by touch** | **fixed in patch 43 (bottom sheet), verified R28 on the phone: Lift reached by touch and saved**; tablet landscape **PASS** in R28b (tablet 35: swipe the sheet, every item on screen); phone landscape: the sheet scrolls, my swipes stopped short, re-check in R28c | **S2** · Foundation / Mobile UI (desk ⋯ menu) · **open, fix decided** (D-245, 4 Dec: option (b), the desk menu becomes a bottom sheet on the phone and tablet; Foundation, patch 43) (R24h–l, tablet portrait 4 of 4, phone 2 of 2; raised to S2 in R24l: on the phone these tools can't be reached at all) — the desk's ⋯ menu is taller than the screen; on the tablet its lower half sits under the Shelf, so Scatter, Export, Lift and Bind desk can't be reached by touch
**Steps:** tablet API 36 portrait, Arrange with the Shelf open (as it opens by default), a desk with pages, tap the desk's ⋯.
**Seen:** the menu runs from y 119 to y 1318 css px on a 1224 px screen (24 items). Everything from "Duplicate desk" down is behind the Shelf sheet (`elementFromPoint` on Scatter and Lift gives `pgn` / `bench-shelf`) or below the screen. That includes Image, Blank page, Reverse, Sort, Impose, Number pages, Size, Watermark, Header / footer, Scatter, Export, Lift, Bind desk, Delete. Screenshot: `screenshots/r24/tablet-desk-menu-under-shelf.png`. On the phone the same menu (117 → 1316 on an 839 px screen) also runs off the bottom. I haven't yet checked whether it can be scrolled there; my script pressed Scatter from the page, and Scatter itself works (R24j).
**R24l, by touch only (as a person would):**
- **Phone:** swiping up on the open menu doesn't scroll it. Scatter stays at y 942 and Lift at 1034, on an 839 px screen. **Scatter, Export, Lift, Bind desk and Delete desk can't be reached on the phone at all.**
- **Tablet:** closing the Shelf first, then reopening ⋯, brings every item above the fold. Scatter, Lift and Combine then work:
  - Scatter writes 3 single-page files to `Documents/Chuvadi Documents/Scattered`;
  - Lift and Combine go through Android's save picker to `Download/sv-desk-lift.pdf` and `Download/Combined.pdf`.

  But nothing tells the person to close the Shelf.

**R24n, landscape (both devices):** the menu is 1,200 css px tall.
- **Tablet:** 119 → 1318 on a 744 px screen. Scatter is at y 944, Lift at 1036, Bind desk at 1082, all below the screen.
- **Phone:** 109 → 1308 on a 360 px screen.

Here nothing covers them; they are simply off the screen. Screenshot: `screenshots/r24/tablet-landscape-desk-menu-off-screen.png`. So in landscape these tools can't be reached on either device. That makes the fix (a scrolling menu capped to the screen, or a bottom sheet) needed in every orientation.

**Expected:** every item reachable with a finger, above the Shelf.
**Fix options:**
- (a) Cap the menu at the visible height above the Shelf and let it scroll inside.
  - Pro: small change; same menu everywhere.
  - Con: a long list in a short box.
- (b) On phone and tablet portrait, show the desk actions as a bottom sheet (as the phone's ⋮ sheet does), above the Shelf.
  - Pro: the touch pattern people know; room for 24 items.
  - Con: more work.
- (c) Group the menu (Pages ▸, Output ▸, Desk ▸) so it fits.
  - Pro: shorter.
  - Con: an extra tap for everything.

**My lean: (b)** for touch shells, with (a) as the quick fix if (b) can't make the next patch. Foundation / Mobile UI.

## AT-49 · S4 · Foundation / Mobile UI (Find box, command bar) · **fixed (patch 47 + H-38), verified on the emulators, closed for the emulators** R31b: Find box keeps 'zephyrine' and 'burstwordtest' on both tablets; the command bar `.cmd-in` now has `autocapitalize="off"`, `autocorrect="off"`, keeps 'zephyrine' and Enter finds it (1/1). The real-tablet check (checklist T1) stays in Arun's device run
**R30e readings for Mobile UI (run 49288546448, platform/android fba6e6c), the two they asked for:**
1. **inputType** of the tablet Find box (`.rfind-box`, reached through the rail's Find, focused and empty), `dumpsys input_method`:
   `inputType=0xa1 imeOptions=0x12000002` on tablet-36 = TYPE_CLASS_TEXT | TYPE_TEXT_VARIATION_WEB_EDIT_TEXT. **No 0x4000
   (CAP_SENTENCES).** WebView honours `autocapitalize="off"`; the page side is right.
2. **Keyboard:** the IME is **Gboard** (`com.google.android.inputmethod.latin/…LatinIME`) on both tablets; `hw.keyboard=no`, but
   `dumpsys input` lists 2 input devices of KeyboardType 2 (alphabetic: the emulator's virtual "qwerty" device that `input text`
   injects through). So my keys arrive as hardware-keyboard keys through Gboard, whose physical-keyboard auto-capitalisation is
   its own setting. That explains a first letter capitalised in an empty box with the page asking for none.
Through the rail's real Find: tablet-35 F-03 **"zephyrine" kept** (PASS), F-03b "Burstwordtest" (a single `input text` burst);
tablet-36 F-03 "zzephyrine" (→ AT-54), F-03b kept. DR-9 kept "zephyrine" on both.
**Verdict:** not a page bug in the Find box. The real-tablet check (checklist T1) is the reading that counts for a person on the
on-screen keyboard. The command bar `.cmd-in` still needs the attributes (H-38); F-03c didn't reach it in R30e (my tap opened
nothing; fixed).
**Mobile UI's reading (`docs/mobile-ui/for-android-test/AT-49-R30.md` on platform/mobile-ui, 14 Dec 17:10):** on the tablet my
`command("Find")` taps the first control whose label starts with "Find", which is the top bar's "Find or do anything (Ctrl K)":
the command bar's `.cmd-in`, which has no `autocapitalize`. Typing there and pressing Enter runs Find for that word, so the Find bar
then shows what the command bar capitalised. That fits "only a fresh box". Mobile UI's H-38 (with Foundation) gives `.cmd-in`
the attributes too. **My side (4d2f03b):** F-03 and DR-9 now reach the real Find through the rail on the tablet; new F-03c checks
the command bar separately; both record the focused editor's `inputType` (`dumpsys input_method`) and the keyboard devices, the
two readings Mobile UI asked for. The tablet AVDs already run with `hw.keyboard=no` (workflow, pre-launch), and the image is
`google_apis` (no Gboard). Round 30e has the readings.
**Steps:** tablet, Android 15 (API 35, Gboard), Find, type `burstwordtest` quickly.
**Seen:** the Find box holds "Burstwordtest". A plain text field typed the same way keeps "burstwordtest". Every character is kept, so it's not AT-04's lost-typing bug. Android 16 doesn't do it in the same check.
**Why it matters:** Find is case-insensitive today, so results don't change. But the box shows something the person didn't type, and a case-sensitive option later would make it a wrong search.
**Fix:** `autocapitalize="off"`, `autocorrect="off"`, `spellcheck="false"` on the Find input (and the shelf's "Search this file…").
**R30 (patch 45 build, platform/android ba5be3c):** phones PASS (the Find box has `autocapitalize="off"`, `autocorrect="off"`, `spellcheck="false"`).
Both tablets: the visible Find box has `spellcheck="false"` but **no** `autocapitalize` or `autocorrect` attribute (DR-9 record), although
`Reader.razor` line 1234 has all three in Foundation f3b5917 and the Mobile UI merge was clean. F-03 on tablet-36 (Android 16 this time) shows
**"Zephyrine"** in the box (`function/04-find.png`), and on both tablets the count stays "…" two seconds after Enter, with no highlighted
match on screen (the page box says 3, the screen shows the end of page 2). DR-7x5 (typed the same way, later in the run) lands on page 3 5 of 5.
**R30b (run 49254358147), both tablets:** the tablet Find box is `.rfind-box` and **does** have `autocapitalize="off"` (my R30 DR-9 read
the command bar's `.cmd-in`, which has none). Still: F-03 typed `zephyrine` and the box holds **"Zephyrine"** on tablet-35 and tablet-36;
F-03b typed `burstwordtest` and it holds **"Burstwordtest"** on tablet-35 (a plain field typed the same way keeps "burstwordtest").
Phones are fine. So on the tablet shell, the attribute isn't enough: something capitalises the first letter of that box, either the
keyboard ignoring the attribute there or the shell's own code. The command bar `.cmd-in` ("Find or do anything…") has no
`autocapitalize` / `autocorrect` at all and should get them too.
**The count:** 2 s after Enter it still shows "…"; by 7 s it shows "1/1" with the one match highlighted and on screen. Round 29 (before
patch 45) showed the count within 2 s. Searching itself works; it is slower on the tablets in this build. Logged as AT-53.
**Asks:** Foundation / Mobile UI: what changes the tablet Find box's first letter; add the attributes to `.cmd-in`.
**R30c (fba6e6c, Mobile UI d7666f1):** unchanged. A freshly opened tablet Find box gets "Zephyrine" (F-03, both tablets) and
"Burstwordtest" (F-03b, tablet-35; tablet-36 kept it this time). Once the box already holds text and is retyped, it keeps
"zephyrine" (DR-7x5, 10 of 10): it's the first letter of an empty box, as a keyboard's sentence-start capital would do.

## AT-03 · S1 · Foundation (+ Android CI) · **verified** (Foundation f88f9ef + Mobile UI d34d542 + Android d134c74, run 42739175820: as-built Release 0 crashes in 3 launches on phone API 35, phone API 36, tablet API 36) — The Release app crashes at every launch (trimmed constructor)
**Steps:** install the Release `.apk` from the build above (the same build as the Play `.aab`) on any emulator; tap the icon,
or Open with a PDF.
**Expected:** the app starts.
**Actual:** it dies in `MainActivity.OnCreate` before the first frame, every time (15 of 15 crash entries in `dumpsys dropbox`
on phone API 35 and tablet API 35; `am start -W` never reports a TotalTime):
```
FATAL EXCEPTION: main  Process: in.chuvadi.reader
[System.InvalidOperationException]: NoConstructorMatch, ChuvadiReader.Platform.NoAppInstance
  at Microsoft.Extensions.DependencyInjection.ServiceLookup.CallSiteFactory.CreateConstructorCallSite
  … ServiceProvider.GetService … MauiContext+WrappedServiceProvider.GetService
  at ChuvadiReader.Android.MainActivity.Service / Deliver / OnCreate
```
Evidence: run 42518447149, artifacts `results-phone-api35/…/dropbox.txt`, `…/logcat.txt` (same on tablet).
**Cause:** `ChuvadiReader.Platform.csproj` sets `IsTrimmable` / `IsAotCompatible`, so the Android Release build (MAUI's
partial trimming, `AndroidLinkMode=SdkOnly`) trims that assembly. The host kit registers the seam defaults
(`NoAppInstance`, `NoopUiScale`, `NoExternalLinks`, `NoopWindowControls`, `NoopPrintService`, `NoHostNotices`, `NoDroppedFiles`,
`NoFileWriteBack`, `NoAppLifecycle`, `NoFileManager`, …) from `(Type Service, Type Impl)` tuples in
`ChuvadiReader.Hosting/ChuvadiReaderServices.cs`, which carry no `[DynamicallyAccessedMembers]`; the trimmer can't see that their
constructors are used and removes them. No trim warning appears because Hosting itself isn't marked trimmable, so ILLink doesn't
analyse it. `UseSystemResourceKeys` hides the full message ("A suitable constructor … could not be located").
**Why nobody saw it:** the Android workflow installs only the **Debug** x64 `.apk` on the emulators (no trimming there);
Release was built and uploaded but never run.
**Fix options (for the coordinator):**
- (a) **Annotate the registration tables** — e.g. a small `readonly record struct Seam(Type Service, [DynamicallyAccessedMembers(PublicConstructors)] Type Impl)`
  or `DynamicDependency` on the table — in Hosting. *Pros:* correct for every trimmed host (Android now, Mac Catalyst Release
  too, any future AOT); keeps Foundation's non-generic registrations, so no desktop startup cost. *Cons:* shared-code edit (Foundation
  combined patch); needs the trim analyser turned on for Hosting to prove nothing else is missed.
- (b) **Drop `IsTrimmable`/`IsAotCompatible` from ChuvadiReader.Platform.** *Pros:* one-line, no runtime change. *Cons:* hides the
  problem rather than fixing it; any other trimmable assembly with the same pattern stays exposed.
- (c) **Android host roots the assembly** (`<TrimmerRootAssembly Include="ChuvadiReader.Platform" />`). *Pros:* host-only, today.
  *Cons:* Mac Catalyst Release likely has the same crash and needs its own copy; papers over the shared cause.
**Recommendation:** (a), with the trim analyser enabled on Hosting/Platform (`EnableTrimAnalyzer`) so CI fails on the next
case, **plus** the Android workflow running the Release `.apk` on at least one emulator per round. **The Mac Test chat should
check the Mac Catalyst Release build for the same crash.** Until (a) lands, this chat tests a Release build with (c) applied in
the test composition only, marked as such, so startup and design results reflect the shipping configuration.

## AT-01 · S2 · Android + Foundation · **verified** R6 run 42751641303 (Foundation 846706e, Release): About › Licences › Third-party notices names AndroidX, Material, Kotlin, kotlinx, Glide, Tink, Gson, JetBrains, and all 29 binding assemblies in the Release app; ".NET runtime" tab present (phone and tablet) — Third-party notices leave out AndroidX, Material Components and Kotlin, which ship in the app
**Steps:** build Release; list `obj/Release/net10.0-android/android-arm64/linked/*.dll` and the dex (`audit/assemblies.txt`,
`audit/apk-contents.txt`); open About › Licences.
**Expected:** every third-party component that ships has its notice (Apache-2.0 §4(d) requires it), and the Play data-safety
basis describes the package accurately.
**Actual:** the Release app ships 29 binding assemblies with their Java code in `classes.dex` / `classes2.dex` (15.6 MB):
`Xamarin.AndroidX.*` (Activity, AppCompat, Core, Fragment, Lifecycle, Navigation, RecyclerView, ViewPager2, SwipeRefreshLayout,
CoordinatorLayout, DrawerLayout, CardView, …), `Xamarin.Google.Android.Material`, `Xamarin.Kotlin.StdLib`,
`Xamarin.KotlinX.Coroutines.Core.Jvm`, `Xamarin.KotlinX.Serialization.Core.Jvm`. They come in as MAUI's own dependencies. The dex listing (R1c › audit › dex-packages.txt) adds Java libraries
with no .NET binding of their own: **Google Tink** (`com/google/crypto`, 2,152 classes, via AndroidX Security for Essentials'
SecureStorage), **Glide** (`com/bumptech/glide`, 655 classes, MAUI's image loader), **Gson** (`com/google/gson`), AndroidX
ConstraintLayout, Window, Emoji2, Browser (custom tabs), ProfileInstaller, JetBrains annotations — about 11,000 third-party
classes in all.
Neither `legal/THIRD-PARTY-NOTICES.txt` nor the two bundled .NET notices (`assets/notices/dotnet-runtime.txt`,
`dotnet-android.txt`) mention AndroidX, Material Components, Kotlin or kotlinx (checked against dotnet/android's
THIRD-PARTY-NOTICES.TXT). `legal/store/PLAY-DATA-SAFETY.md` says "The only libraries are Chuvadi's own and Microsoft's .NET/MAUI".
**Fix (proposal):** the Android host adds a third notices asset generated at build time from the resolved `Xamarin.*` packages
(each package's licence + the Google/JetBrains Apache-2.0 NOTICE), shown on the ".NET runtime" tab; Foundation corrects the
data-safety basis line ("…and Google's AndroidX/Material and JetBrains' Kotlin libraries that MAUI depends on; none collects data").
**For the coordinator (rule 3):** these are Google and JetBrains code that MAUI pulls in, not Microsoft's. I read them as
"ships with MAUI" (allowed); please confirm.

## AT-02 · S4 · Android · **verified** R5 run 42746209649 (Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b, Release): no Essentials activities/receivers/provider in the manifest — Unused MAUI Essentials components are declared in the shipped manifest
**Evidence:** `audit/manifest-xmltree.txt`: `WebAuthenticatorIntermediateActivity`, `IntermediateActivity`,
`microsoft.maui.essentials.fileProvider`, and three broadcast receivers (Essentials Connectivity, Battery, Energy Saver). All
`exported=false`, so not reachable from other apps; the app uses none of them (it has its own `SharedFileProvider`).
**Expected:** only what the app uses (smaller attack surface; nothing in a Play review that looks like connectivity monitoring).
**Fix (proposal):** `tools:node="remove"` entries in the host's `AndroidManifest.xml`. Low risk; verify Share and Open still work.

## AT-04 · S3 · Mobile UI · **verified** R5 run 42746209649 (Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b, Release): desk header = name + `···` (phone and tablet) — Desk header on touch still shows the desktop action row (12f, 12i; D-114)
**Steps:** phone or tablet, open a PDF, Arrange.
**Expected (12f / 12i, D-114):** desk header = name, page count, `···`; the desk actions live in the `···` menu on touch.
**Actual:** header shows the colour swatch, name, a "BM" chip, page count, ← → arrows, duplicate, `···` and delete — the desktop
row. The arrows/duplicate/delete are ~20 dp targets and the swatch 16 dp (see AT-06).
**Evidence:** `screenshots/r1/12f-vs-app.png`, `12i-vs-app.png` (API 36, R1, Debug build of the same composition).
Foundation 839d39d's message says H-16 (desk actions in the menu on touch) landed, so either it covers only the desk toolbar or it
isn't keyed on the touch form factor here.

## AT-05 · S3 · Mobile UI · **verified** R5 run 42746209649 (Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b, Release): `Document actions` in the tablet portrait top bar — Tablet portrait top bar has no `Document ▾` menu (12f)
**Expected (12f):** tabs · pager · `Document ▾` · search, as in landscape.
**Actual:** tablet portrait shows tabs · pager · search; `Document ▾` is gone, so Properties / Export / Compress / Merge / Split
have no entry point from the top bar in portrait. **Evidence:** `screenshots/r1/12f-vs-app.png`.

## AT-06 · S3 · Mobile UI · **verified** R11c: phone 42 of 42, tablet 30 of 30 (the two 43 dp shelf tools from round 11 are now 44) — Touch targets under 44 dp (handout: 48 dp on tablet and phone)
Measured in the page (CSS px = dp), every visible control, all screens, R1 API 36 (`design/*.layout.json`):
| Form | Control | Size (dp) |
|---|---|---|
| Phone | Account avatar (Home app bar) `.ph-av` | 32 × 32 |
| Phone | Pager chip `.ph-pager` ("1 / 12", "Bind all") | 56 × 36 |
| Phone | Sheet handle "Close" `.ph-handle` | 64 × 17–20 (landscape 64 × 9) |
| Phone | Library search button `.libp-go` / tag chips `.tagchip` | 71 × 28 / ~70 × 32 |
| Phone + tablet | Desk swatch `.desk-swatch`, desk ← → / duplicate / delete | 16 × 16, ~20 × 20 |
| Tablet | Top bar: previous/next page `.tb-pg-btn` | 36 × 36 |
| Tablet | Top bar: page box `.tb-pg-box` | 34 wide |
| Tablet | Top bar: Find/command `.tb-cmd` | 40 × 40 |
| Tablet | Brand / Home `.tb-brand` | 83 × 22.5 |
**Expected:** ≥ 44 dp everywhere (Android's own minimum is 48 dp; the handout asks 48 on tablet rails and phone bars). A larger
hit area (padding / `::after` inset) keeps the drawn size.
**Round 11 (run 43755713592):** `.shelf-tool` buttons "Collapse every file" (84.7 × 43) and "Weave two files page-for-page…" (76.3 × 43) in tablet landscape Arrange. One dp short; fix with the others' 44 px box.
**Round 11c (run 43768598611, Android c6ce38b + Foundation 87f95c0 (patch 28) + Mobile UI cbdef77):** all measured controls ≥ 44 dp on both.

## AT-07 · S4 · Android · **verified** R5 run 42746209649 (Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b, Release): no control labelled with a /data/ path on any screen — to verify — Tabs and Home's recent cards/rows label themselves with the internal working path
The tablet tab's `title`, and the accessible name/`title` of every Home "Pick up where you left off" card (`.rcard`) and Recent
row (`.rrow`) on phone and tablet, is the working copy path, e.g. `/data/user/0/in.chuvadi.reader/cache/work/open/1429e6d5d0cd4…`
(`design/*-home.layout.json`). TalkBack reads that path aloud. Android shows `title` on long-press/hover with a mouse. **Expected:** the document's name
(or the original location the person chose), never the app's private cache path.

## AT-08 · S3 · Android · **verified** R5 run 42746209649 (Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b, Release): Night paper set by a real Settings tap → dark status and navigation bars with light icons, phone and tablet — Status and navigation bar areas stay cream in the Night, Palm and Indigo themes
**Steps:** phone, Settings › theme Night paper (or Palm leaf / Indigo ink); look at the top (clock, signal) and the bottom
(gesture bar).
**Expected:** the system-bar areas take the theme's paper colour (as the first-paint background in `index.html` already does per
theme), with light icons on Night paper; edge-to-edge as on Windows' title bar.
**Actual:** both strips stay the cream `#F2EAD6` in every theme, so Night paper shows a cream band above a dark app bar and
below a dark bottom bar; Palm and Indigo show a mismatched band.
**Evidence:** `screenshots/r1/themes-phone-home-mark.png` (columns: Cream, Night, Palm, Indigo, High contrast).
**Fix (proposal):** `SystemBars` follows the theme (theme-changed signal → window background / `isAppearanceLightStatusBars`),
or the WebView draws under the bars and pads with `env(safe-area-inset-*)`.

## AT-09 · S3 · Mobile UI · **verified** R8 run 42802779369 (Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8, Release, API 36): phone 1/1 on page 3; tablet now scrolls the match into view (`screenshots/r8/r8-find-shape-redact.png`). The tablet page box still says 2 while page 3 fills the screen — that is the page-box drift, tracked as AT-16 — Find reports the match but doesn't bring it into view
**Steps:** tablet (API 36), open `doc-12p.pdf` (12 pages; the word "zephyrine" appears once, near the foot of page 3), Find,
type `zephyrine`.
**Expected:** 1/1, and the view moves so the highlighted match is on screen (page 3, foot).
**Actual:** 1/1, but the view shows the foot of page 2 and the top of page 3; the match stays off screen and the page box still
says 2. **Evidence:** R2 run 42533545934 › results-tablet-api36 › function/04-find.png (`screenshots/r1/r2-find-print.png`, left).
Re-checked next round on phone too (phone typing in R2 was cut short by the test, see notes).

## AT-10 · S2 · Foundation (patch 31: first key) · **verified, closed** R13, R14, R15: all 11 keys arrive on tablet and phone, three rounds running — The Find box drops typed characters; a plain field doesn't
**Steps:** API 36, open a PDF, Find, type on the on-screen keyboard path (`adb shell input text`, i.e. real key events through the IME).
**Expected:** every character arrives, as in any text field.
**Actual (R3, run 42537723474):**
| Input | Find box got | Plain `<input>` added to the same page, same input |
|---|---|---|
| burst "burstwordtest" — phone | `burtwordt` | `burstwordtest` |
| burst "burstwordtest" — tablet | `butwort` | `burstwordtest` |
| "zephyrine" one key every 250 ms — tablet | `zphyrine` → 0/0 matches | — |
So characters are lost at an ordinary typing speed, not only in bursts. The plain field on the same page, same keyboard, keeps
everything, which points at the Find box's binding (value written back on re-render while keys are still arriving), not at the host
or the IME. The Android chat's "garbled typing" (D-81) was this. Other Blazor-bound text fields (Library search, Mark text boxes,
form fields, desk names) likely share the pattern; to check next round.
**Evidence:** R3 › results-*-api36 › function/results.jsonl (F-03b); `screenshots/r1/r3-print-dialog-find-typing.png` (right).
**Round 12b (run 43847609716, tablet):** one lost key again — a new text box, 11 keys sent ("chuvadimark"), the box held
"huvadimark" (first key gone) and the saved file carried that. The same step passed on this head in run 43840270286 and on the phone
in both, so 1 of 4. Round 12c repeats it; if it shows again this is AT-10 reopened for Foundation (first key after the caret lands).
**Round 12c / 12d (runs 43851708067, 43854550313) — reopened.** Tablet, portrait, Android 04c052a + Foundation 71754e1 (patch 29) + Mobile UI ca152c4, Release, API 36. Mark › Text, tap the page: the caret is
in the new box (AT-17 still passes: `TEXTAREA` focused after the first tap). Eleven keys are then sent ("chuvadimark"); the box holds
"huvadimark" and Save writes that into the file. Lost in runs 43847609716, 43851708067, 43854550313; whole in 43840270286. On the
phone the same step is whole in both runs, and on the tablet it was whole on every earlier head (patch 26, 27, 28).
**Caveat:** my keys arrive within a few milliseconds of the box appearing (`adb shell input text`), faster than a hand reaches the
keyboard — but that was equally true on the earlier heads, where nothing was lost. So something in patch 29 (marks kept with the tab?
the box being re-created once after the first key?) or Mobile UI ca152c4 changed the timing on the tablet shell.
**Fix:** Foundation to look at what happens to a new text box between focus and the first key on the tablet; I keep the check.
**Round 13:** "chuvadimark" whole on tablet and phone. One good run does not clear a 3-of-4 fault, so this stays on watch for two more rounds.
**Round 14:** whole again on both. Two clean rounds since patch 30/31.
**Round 15:** whole on both. Closed.

## AT-11 · S2 · Android (host process-death restore; Foundation only if a Ui hook is needed) · **verified** R5 run 42746209649 (Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b, Release): tabs back after a background kill 11 of 11, phone and tablet — On the phone, open tabs are lost when Android ends the app in the background
**Steps:** phone API 36, several tabs open, Home key, `am kill in.chuvadi.reader` (what Android does to a background app under memory
pressure), open the app again.
**Expected:** the tabs come back on the same document.
**Actual:** the phone opens on Home with **0 tabs** ("Pick up where you left off" still lists the document). Rate: **phone 11 of 11
lost** (R3: 1 of 1; R3b: 10 of 10 with 1–3 s in the background), **tablet 0 of 11** (same runs). R2's single phone run passed.
Phone-only points at the phone path of saving the session on `OnPause` (`RaiseSuspendingAsync` isn't awaited, and the phone shell
may not save tabs at all), not at the kill timing. Anyone who switches apps on a phone with low memory loses their tabs.
**Evidence:** R3 run 42537723474 and R3b run 42539596914 › results-phone-api36 › function/results.jsonl (F-15, F-15b),
10-after-process-death.png.

## AT-12 · S3 · Android · **verified** R8 run 42802779369 (Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8, Release, API 36): Open with of the open file keeps 4 tabs and focuses it, phone and tablet — Opening a file that is already open adds a duplicate tab (Windows focuses the open tab)
**Shared behaviour (chuvadi-reader main 2b8899d, PR #11):** `IncomingFiles.Receive` → `OpenDocumentService.Request(path)` →
Reader → `TabsService.OpenAsync(path, …)`, which **focuses the existing tab when a tab with the same path is already open**
(`TabsService.cs:123–131`, case-insensitive path match). On Windows, opening an already-open file from Explorer hands the same
full path over (`DesktopSingleInstance` → `IncomingFiles`), so it focuses that tab — no duplicate. The shared code is right.
**Android:** `DocumentImport` → `DocumentLinks.Import` copies every incoming content URI into a **new** working folder
(`work/open/<new GUID>/<name>`, `DocumentLinks.cs:56, 86`), so the same document arrives under a new path each time and
`OpenAsync` can't recognise it.
**Steps:** open `doc-12p.pdf` with Open with; open it again from the same app.
**Expected (as Windows):** the existing tab comes to the front; Home's Recent keeps one entry.
**Actual:** a second tab with the same name each time (13 tabs of `design-doc.pdf` in R1: "13 of 13 tabs"; Home › Recent lists
`startup-doc.pdf` three times).
**Evidence:** R1 run 42518447149 › results-phone-api36 › design/phone-portrait-light-tabs-sheet.png and `*-home.layout.json`;
`screenshots/r1/themes-phone-home-mark.png` (Recent list).
**Fix options (for the Android chat):**
- (a) **Reuse the working copy for a URI already linked** — `Import` first looks up `_links` for the same content URI; if that
  working file still exists, return its path (so `OpenAsync` focuses the tab). Refresh the copy's bytes only when no tab holds it
  (or when the source changed and the tab has no unsaved edits). *Pros:* matches Windows exactly, also fixes the Recent duplicates,
  host-only. *Cons:* the same file reached through two different URIs (e.g. MediaStore and the Files provider) still looks like two
  documents; needs care not to overwrite a copy with unsaved edits.
- (b) Key the working folder on a hash of the URI instead of a new GUID. *Pros:* tiny change. *Cons:* overwrites the open tab's
  working copy on every re-open, unsaved edits included — unsafe.
- (c) Leave as is. *Cons:* differs from Windows; tabs and Recent fill with duplicates.
**Recommendation:** (a).

## AT-13 · S2 · Foundation (shared Ui; library if it's the renderer) · **verified**, still repeating: R10 run 42938865447 5/5 phone (5.6–6.3 s) and 5/5 tablet (8.1–8.5 s); no blank page in any run since the fix — A page with one large image sometimes never paints
**Steps:** open `heavy-image.pdf` (one A4 page holding a 6000 × 6000 px JPEG; 28 MB file) with Open with; wait.
**Expected:** page 1 painted within a few seconds (it does, when it works: 3.9 s and 4.5 s).
**Actual:** in 2 of 4 runs the page stayed on its "page 1" placeholder for the whole wait (90 s, 120 s), app alive, CPU idle
(`top`: 0.0 %), no ANR, no exception in logcat — the render looks dropped, not slow:
| Run | Phone | Tablet |
|---|---|---|
| R4 (42543057904) | **not painted in 90 s** (and the next Open with waited behind it) | 3.9 s |
| R4b (42546917921) | 4.5 s | **not painted in 120 s** (the next document then opened fine) |
Idle CPU with no page points at a render request that is lost or dropped (a cancelled/timed-out render that isn't retried —
compare Foundation's B-24 "a stalled read never freezes the Reader") rather than the library being slow. Debug build; to repeat on
Release once AT-03 lands. **Evidence:** R4 › results-phone-api36 › robust/; R4b › results-tablet-api36 › robust/ (screenshots,
results.jsonl with PSS and `top`).

## AT-14 · S3 · Foundation (open sequencing) · **partly fixed** (D-164 A works; C not done): cold Open-with to page 1, trace build — phone 5,150 (R7b) → 4,074 (R10) → 4,586 ms (R11); tablet 7,572 → 9,149 → 6,505 ms. Tables below — Cold "Open with" takes 3.9 s (phone) / 6.0 s (tablet) to paint page 1 on Release
**R30d (run 49265731197, platform/android fba6e6c, engine in its own process), as-built Release, 12 runs, median (worst):**
| | phone-36 | tablet-36 | R11 (before the engine step), phone / tablet |
|---|---|---|---|
| Cold start → ready | 3,503 (5,718) ms | 3,238 (5,473) ms | 2,212 / 2,650 ms |
| Cold Open with → ready | 5,525 (5,783) ms | 6,575 (7,239) ms | 5,036 (5,430) / 5,370 (6,279) ms |
| Cold first frame | 2,122 ms | 2,234 ms | — |
| Open with first frame | 1,629 ms | 1,824 ms | — |
| Warm / hot first frame | 256 / 228 ms | 311 / 362 ms | 305 ms warm (tablet) |
CI emulators share runners, so a month apart is a rough comparison, but every cold number is higher, none lower: cold start +58 % phone,
+22 % tablet; cold Open with +10 % phone, +22 % tablet. **The engine step hasn't brought AT-14 (C)'s gain yet; if anything it adds the
second process's start.** For Android, with their own AT-14 (C) timeline (their run 112).
**Evidence:** R4e (run 42741617577), table in RESULTS §2: from the launch to page 1 painted, median 3,920 ms phone and 6,028 ms
tablet over 12 cold runs, while the activity's first frame is ~1.2–1.5 s. The Release uses MAUI's default **profiled AOT**: the
startup profile covers MAUI and the BCL, but Chuvadi's assemblies get 4–14 KB AOT images each (B-08), i.e. the PDF open, parse
and render path is JIT-compiled on every cold start.
**Expected:** Arun asked for loads in milliseconds; first page well under 2 s on a mid-range phone.
**Options (for the coordinator; each to be measured by this chat before deciding):**
- (a) **Record a Chuvadi AOT profile** (startup + Open with + first render) and ship it with MAUI's (`AndroidAotProfile` items).
  *Pros:* precompiles exactly the hot path; small size cost. *Cons:* a recording step to keep current (CI can record it on the
  emulator each release).
- (b) **Full AOT** (`AndroidEnableProfiledAot=false`). *Pros:* everything precompiled, no profile to maintain. *Cons:* bigger
  download (typically +30–60 %), longer build.
- (c) **Leave as is.** *Cons:* 4–6 s first page.
**Recommendation (first):** let me build (a) and (b) as test-only variants in one run and report both numbers and sizes; then decide.

**Result of the variants (R6 run 42751641303, R6b run 42754433645; Foundation 846706e + Mobile UI c5c0b7e + Android 9ce073b;
API 36; cold Open with → page 1 painted, ms, 10 runs each; baseline and full AOT built and measured on the same runners):**
| | Phone median | Phone worst | Tablet median | Tablet worst | `.apk` | `.aab` |
|---|---|---|---|---|---|---|
| Baseline (as shipped, MAUI profile) — R6 | 3,616 | 7,172 | 7,749 | 13,272 | 42.97 MB | 42.58 MB |
| (b) Full AOT — R6 | **2,966** (−18 %) | **3,284** | **6,873** (−11 %) | **7,196** | 64.15 MB (+49 %) | 63.76 MB (+50 %) |
| Baseline — R6b | 4,842 | 9,051 | 8,776 | 16,120 | same | same |
| (b) Full AOT — R6b | **4,097** (−15 %) | **4,408** | **8,489** (−3 %) | **9,460** | same | same |
| (a) Recorded Chuvadi profile | **not built** — see below | | | | | |
Runner speed varies a lot between runs (baseline 3.6 s vs 4.8 s on the same phone image), so compare within a run. Build time:
baseline ~200–230 s, full AOT ~180–190 s.

**(a) can't be recorded with what ships in .NET 10 for Android.** `-t:BuildAndStartAotProfiling` works, but `-t:FinishAotProfiling`
calls `tools/Linux/aprofutil`, which isn't in the Linux SDK pack (`not found`), and the tool is in **none** of the 36.1.118 packs
(Linux, Windows, macOS — checked the Windows and macOS `.nupkg`s: only the prebuilt `startup.aotprofile` / `dotnet.aotprofile`).
The remaining recorder is the community `Mono.AotProfiler.Android` NuGet package (MIT), added to the project while recording.

**What the numbers say:** JIT is a minority of the cold first-page time. Full AOT — the upper bound for any profile — saves
0.3–0.9 s on the median and roughly **halves the worst case** (7.2 → 3.3 s phone, 13.3 → 7.2 s tablet in R6), at +21 MB. The other
~3–8 s is parse + render + paint of page 1 (the tablet's bigger page costs more), i.e. Foundation/library work, not build settings.

**Options now (for the coordinator):**
- (a′) Record the Chuvadi profile with `Mono.AotProfiler.Android` in CI each release. *Pros:* most of (b)'s gain, small size cost.
  *Cons:* a third-party tool in the release pipeline (rule 3 question: it only produces a data file, nothing of it ships); gain is
  capped by (b)'s 0.3–0.9 s.
- (b) Full AOT. *Pros:* no recording, steadier worst case. *Cons:* +21 MB `.apk`/`.aab` (+49 %).
- (c) Keep MAUI's profile; put the effort on the render path (page 1 first at screen resolution, defer other pages' work).
  *Pros:* attacks the larger 70–85 %. *Cons:* Foundation/library work.
**Recommendation:** (c) as the main fix, plus (a′) only if Arun accepts the recorder as build tooling; (b) only if size doesn't
matter. I'll measure any Foundation render change the same way (10 runs, phone and tablet).
Startup trimming / work deferral in Foundation (B-29) already applies; this is about JIT on the open/render path.

### AT-14 round 7 (run 42795565556) — where the cold Open-with time goes, and Chuvadi-only full AOT
**Variants (10 cold Open with each, API 36, same runner per row):**
| | Phone page 1 median / worst | Tablet page 1 median / worst | `.apk` | `.aab` | Chuvadi AOT images |
|---|---|---|---|---|---|
| Baseline (as shipped) | 5,028 / 11,878 | 9,031 / 15,997 | 42.97 MB | 42.58 MB | 1.3 MB |
| **Chuvadi assemblies in full** on top of profiled AOT | 4,958 / **5,313** | 9,431 / **10,142** | 46.84 MB (+9 %) | 46.46 MB (+9 %) | 12.0 MB |
| Full AOT | 4,886 / 5,586 | 9,316 / 10,478 | 64.15 MB (+49 %) | 63.76 MB (+50 %) | 22.9 MB |
Medians are within noise of each other; precompiling only trims the **worst** case. JIT is not the bottleneck.

**Timeline (trace build: Console markers → logcat, plus the page's own clocks; phone / tablet, median ms after the launch, 10 runs):**
| Milestone | Phone | Tablet | Step cost (phone) |
|---|---|---|---|
| process started | 53 | 71 | |
| `CreateMauiApp` starts (= .NET runtime + assemblies up) | 658 | 1,479 | **605** runtime start |
| MAUI app built | 737 | 1,571 | 79 |
| `MainActivity.OnCreate` / done | 797 / 881 | 1,648 / 1,752 | 144 |
| WebView provider loaded | 952 | 1,845 | 71 |
| WebView navigation starts | 1,121 | 2,044 | 169 |
| host page loaded | 1,281 | 2,296 | 160 |
| Android first frame (splash) | 1,445 | 2,477 | |
| `blazor.webview.js` loaded | 1,689 | 2,872 | **408** script load |
| DOMContentLoaded | 1,739 | 2,900 | |
| Blazor app root rendered (in the DOM) | 2,012 | 3,207 | 273 |
| library open of the PDF (start → end) | 2,146 → 2,269 | 3,380 → 3,530 | **123** parse |
| **first paint of the WebView** | **3,602** | **5,356** | 1.3 s after the app root was in the DOM |
| `TabsService.OpenAsync` (the tab opens) | **4,233** | **6,296** | **~2.0 s / 2.8 s after the PDF was already open** |
| page boxes in the DOM | 4,314 | 6,434 | |
| page 1 render (start → end) | 4,643 → 4,753 | **8,569** → 8,701 | **110** render; tablet waits **2.1 s** after the boxes |
| page 1 SVG in the DOM → painted | 4,828 → **4,920** | 9,228 → **9,319** | |
(The trace build also had the Chuvadi-full AOT: MSBuild's build nodes kept the edited targets. Fixed for R7b.)

**Reading:** the library is fast (open 123 ms, render 110 ms). The cold first page is spent in (1) **~2–2.8 s of waiting between
the PDF being opened and the tab opening** — the incoming file waits for the app's ready signal, which `MainLayout` raises only
after a chain of sequential JS round-trips on first render (platform attributes, save folders, profile, theme, apply theme,
storage, the `shell.js` module import); the WebView doesn't even paint until 3.6 s; (2) on the tablet, **2.1 s between the page
boxes and the first render request**; (3) the .NET runtime start (0.6 s phone, 1.4 s tablet); (4) loading `blazor.webview.js` (0.4 s).
R7b adds markers on each hydrate step, the ready signal, the release of the waiting file and the render request to pin (1) and (2).

### AT-14 round 7b (run 42800207093) — the wait pinned down
Same trace build with finer markers (and without the Chuvadi-full AOT this time); phone / tablet, median ms after the launch, 10 runs:
| Milestone | Phone | Tablet |
|---|---|---|
| host has copied the incoming file (`Opened from another app`) | **991** | **1,554** |
| `IncomingFiles.Receive` (file handed to the kit; parked until Ready) | 1,226 | 1,826 |
| Blazor up: `MainLayout` first render | 2,051 | 2,591 |
| a PDF open starts — caller `EnsureLoadedAsync` (last session's tab being restored, not the incoming file) | 2,190 | 2,754 |
| save folders / profile / theme hydrated, theme applied | 2,280 → 2,296 | 2,912 → 2,928 |
| `shell.js` import begins | 2,441 | 4,346 (2,614 at best) |
| WebView's first paint (Home) | 3,799 | 4,224 |
| **`Ready.SignalReady()` → file released → open requested** | **4,268** | **5,087** |
| `TabsService.OpenAsync` | 4,414 | 5,222 |
| page boxes in the DOM | 4,503 | 5,321 |
| **first render request for page 1** | 4,834 | **7,320** |
| page 1 render start → end | 4,843 → 4,976 | 7,330 → 7,427 |
| page 1 in the DOM → painted | 5,043 → **5,150** | 7,485 → **7,572** |

**Where the cold first page goes (phone 5.15 s; tablet 7.57 s):**
1. **Waiting for Ready: ~3.0 s phone / 3.3 s tablet.** The file is copied and handed over at ~1.0–1.8 s, but `IncomingFiles` holds it
   until `MainLayout.OnAfterRenderAsync` reaches `Ready.SignalReady()` — after the hydrate calls, `ApplyThemeAsync`, a storage read
   and `import("shell.js")` + `init`, all awaited one after another. From "theme applied" to Ready is **~2.0–2.2 s**, during which the
   WebView is doing Home's first layout and paint (first paint lands at 3.8–4.2 s) and the JS calls queue behind it.
2. **Home is painted first, then thrown away** for the Reader (~1.5 s of first paint that an Open-with launch doesn't need).
3. **Tablet only: 2.0 s between the page boxes and the first render request** (5,321 → 7,320; phone 0.33 s).
4. Smaller: .NET runtime start 0.6 s phone / 1.2 s tablet; `blazor.webview.js` 0.35 s; the previous session's tab is reopened
   first (2,190) even though an incoming file is waiting.
5. **Not** the bottleneck: library open **~120 ms**, page render **~100–130 ms**, SVG into the DOM and paint ~170 ms, JIT (AOT variants above).

**Options (Foundation; each measurable by this chat the same way):**
- (A) **Don't park the incoming file behind Ready.** Start the open as soon as Blazor is up (2.05 s) — or begin the library open on the
  host's copy (0.99 s) — and route straight to the Reader. *Pros:* removes most of (1) and (2): about **−2 to −2.5 s**; shared code, so
  every platform's "open with" gains. *Cons:* the Reader must render before theme/profile hydration finishes (first-paint theme is
  already in `index.html`); ordering care with session restore.
- (B) **Raise Ready earlier / shorten the chain:** signal before `shell.js` import and the storage read, run the hydrates concurrently.
  *Pros:* small change, ~−1.5 to −2 s. *Cons:* Home is still painted first.
- (C) **Tablet render-request gap (3):** find what the tablet shell waits for between page boxes and the first render (~−2 s tablet).
- (D) Leave the build settings as shipped; no AOT change (Chuvadi-only full AOT: +9 % size for no median gain, only a steadier worst case).
**Recommendation:** (A) + (C), with (B) as the first step if (A) is too large for now; (D) for the build. Expected on these emulators:
phone ≈ 2.5–3 s, tablet ≈ 3.5–4 s for a cold Open with; a real phone is several times faster than this software-rendered emulator.
### AT-14 round 10 (run 42938865447; Android ce890a6 + Foundation 07ed3ca + Mobile UI 8699719, Release, API 36) — after D-164 (A)
Measured the same way as round 7b (test-only trace build, cold Open with, 10 runs, median ms from process start).

| Milestone | Phone R7b | Phone R10 | Tablet R7b | Tablet R10 |
|---|---|---|---|---|
| open request reaches the shared code | 4,268 | **976** | 5,087 | **2,334** |
| PDF opened (library) | — | 1,857 | — | 3,766 |
| first paint of the shell | — | 2,836 | — | 5,764 |
| page boxes laid out | — | 3,253 | — | 6,022 |
| shell script imported | — | 3,563 | — | 7,498 |
| Ready signal | — | 3,751 | — | 8,618 |
| page 1 render requested | — | 3,778 | — | 8,702 |
| **page 1 painted** | **5,150** | **4,074** | **7,572** | **9,149** |

As-built Release, same intent, `startup.py` (10 runs): phone median 4,862 ms (worst 7,725) against 5,028 (11,878) in round 7;
tablet 9,398 (15,510) against 9,031 (15,997).
**Reading:** (A) did what it was meant to: the file is being opened 3.3 s (phone) / 2.8 s (tablet) earlier, and the phone gains
about 1.1 s. **(C) is not there yet:** the first page render is still requested only just after the Ready signal (27 ms after on
the phone, 84 ms on the tablet), so the early open is waiting for the shell. On the tablet the page boxes are laid out at 6.0 s
and the render is not asked for until 8.7 s — 2.7 s of pure waiting (0.5 s on the phone). The tablet emulator run was also slower
overall in this round (runtime start 1,216 → 1,456 ms), so its absolute numbers are not a like-for-like regression; the 2.7 s gap is.
**Remaining fix (Foundation):** ask for page 1's render as soon as the PDF is open and the page boxes exist, not on Ready; and
look at why first paint is at 2.8 s / 5.8 s. Expected gain if the render follows the page boxes: about 0.5 s phone, 2.5 s tablet.
### AT-14 round 11 (run 43755713592; Android a2c022c (= 39a623b, same app) + Foundation 57a63c5 (patch 27) + Mobile UI 5a49864, Release, API 36)
Same method (trace build, cold Open with, 10 runs, median ms from process start).

| Milestone | Phone R10 | Phone R11 | Tablet R10 | Tablet R11 |
|---|---|---|---|---|
| open request reaches the shared code | 976 | 1,170 | 2,334 | 1,637 |
| PDF opened (library) | 1,857 | 2,135 | 3,766 | 2,776 |
| first paint of the shell | 2,836 | 3,486 | 5,764 | 4,066 |
| page boxes laid out | 3,253 | 3,734 | 6,022 | 4,333 |
| Ready signal | 3,751 | 4,230 | 8,618 | 6,135 |
| page 1 render requested | 3,778 | 4,252 | 8,702 | 6,161 |
| **page 1 painted** | **4,074** | **4,586** | **9,149** | **6,505** |

As-built Release: tablet `startup.py` (12 runs) cold Open with → ready median **5,370 ms** (worst 6,279), against 9,398 (15,510) in
round 10; plain cold start → ready 2,650 ms. The baseline variant measured in the separate AT-14 job: phone 4,414 (worst 9,094),
tablet 7,317 (worst 12,508).
**Reading:** nothing in patch 27 was aimed at this, and nothing changed in the shape: the render is still requested 22–26 ms after
the Ready signal, 0.5 s (phone) and 1.8 s (tablet) after the page boxes exist. The swings between rounds (phone +0.5 s, tablet −2.6 s)
are the CI emulators, not the app — which is why I'd judge AT-14 by the gap, not the total. **Still open for Foundation: (C).**

## AT-15 · S2 · Foundation (routed 10 Nov, with the page drift) · **partly verified** R8 run 42802779369 (Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8, Release, API 36): shapes by finger drag work (phone "1 shape"; tablet rectangle drawn, screenshot), the Protect redaction box draws on tablet ("1 box"), and a finger tap with Mark › Text now creates the box. Still wrong: the new text box doesn't take the caret — see AT-17 — Mark › Text: a finger tap on the page makes no text box (phone and tablet)
**Steps:** Release (f88f9ef composition), API 36, open a PDF, Mark, choose Text (button shows as on), tap the page — quick tap, then
a slow tap (finger held 400 ms) elsewhere on the page.
**Expected:** a text box appears where the finger touched (`MkUpCore`: "tiny drag = a click → default-sized box"), with the caret in it.
**Actual:** nothing: the header stays "0 text · 0 shapes · 0 images", no editor appears, focus goes to the desk (`DIV.rdesk`).
Same on phone and tablet, quick and slow taps. **Evidence:** R4f (run 42744098247) › results-*-api36 › function2/ (02, 03 screenshots,
results.jsonl F-04a/F-04b); `screenshots/r4/at15-mark-text-tap.png`.
**What the page receives** (pointer log from the page, quick tap): `pointerdown` on `.mk-layer.textmode` (touch-action none) →
`touchstart` on the layer → **`pointerup` on `.rdesk`** (touch-action pan-y) → `touchend` / `click` on the layer. The layer's
`@onpointerup="MkUp"` never sees the pointer going up, so the draft is never committed. Also `MkDown` awaits `CacheLayerRect` before
it sets `_mkMode`, so even an `up` on the layer can arrive while the mode is still `None`.
**Fix (proposal):** on `pointerdown` in the markup layer, `setPointerCapture(e.pointerId)` (a few lines in the existing markup JS) so
`move`/`up` come back to the layer; set `_mkMode`/draft synchronously before the awaited rect read (or read the rect first on tool
selection). **R5 adds shapes:** Mark › Rectangle, a 600 ms finger drag → "0 shapes"; the page log shows `pointerdown` on `.mk-layer.drawmode`,
then **all 21 `pointermove`s and the `pointerup` on `.rdesk`** (touch-action pan-y). So something holds the pointer for the desk —
most likely the phone/tablet swipe-and-pan handling on `.rdesk` (mobile.js) capturing the pointer on `pointerdown`, which steals
every markup gesture on touch (text, shapes, freehand, probably the Protect redaction box). Owner: whoever owns that handler
(Mobile UI's mobile.js, or Foundation's reader.js); the markup layer should win when a markup tool is active.

## AT-16 · S3 · Foundation (shared Ui) · **verified** R12 on phone and tablet (drift suite 7 of 7 on each, its own check DR-7 included) — Page box drifts from the page on screen (tablet, after Find)
**Steps:** tablet API 36, open `doc-12p.pdf`, Find `zephyrine` (one match, foot of page 3).
**Expected:** the page box says 3 — page 3 fills the screen.
**Actual:** the match is shown and page 3 fills the screen, but the page box says **2** ("2 / 12"). Phone says "3 / 12".
**Evidence:** R8 run 42802779369 (Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8, Release, API 36) › results-tablet-api36 › function/04-find.png (`screenshots/r8/r8-find-shape-redact.png`, second frame);
results.jsonl F-03. **Seen again in R8b (run 42807280851): 2 of 2 on tablet.** A dedicated check (`ci/drift.py`: box vs the page under the middle of the screen after a cold open, a scroll,
a second document, a reopen, a rotation and a restart) ran in R8b: cold open, second document, reopen and rotation agree on phone and
tablet (box = page on screen, steady for 6–8 s). Its "move to page 5" and "restart" steps were wrong in my script (it scrolled the page
from script, and a plain launch opens on Home); corrected for round 9. So the only drift seen so far is the tablet one after Find.
**Round 10:** fixed — see the heading. Kept in the drift suite for every round.
**Round 12 (runs 43840270286 and 43847609716, Android 04c052a + Foundation 71754e1 (patch 29) + Mobile UI ca152c4, Release, API 36):** passes on both.

## AT-17 · S2 · Foundation (shared Ui, markup) · **verified** R10/10b (Android ce890a6 + Foundation 07ed3ca + Mobile UI 8699719, Release, API 36): the caret is in the new box after the first tap (`TEXTAREA` focused) and "chuvadimark" types into it — tablet runs 42938865447, 42948523807, 42951440189; phone run 42948523807 — Mark › Text: the new box doesn't take the caret; typing fires one-key shortcuts instead
**Steps:** phone or tablet, open a PDF, Mark › Text, tap the page (a box appears — AT-15 fixed that), type `chuvadimark`.
**Expected:** the caret is in the new box (and the on-screen keyboard opens); the letters go into the box.
**Actual:** an editor element exists but focus stays on the page area (`DIV.rdesk`); nothing is typed into the box, and the letters
run the shell's one-key commands — the `i` in "chuvadimark" opened the system image picker ("Images in Downloads") over the app
(seen in R4d, R4f and R8, phone). With a hardware keyboard that is exactly what a person would hit; on glass the keyboard
doesn't open until the box is tapped again. **Confirmed R8b (run 42807280851), phone and tablet:** a second tap on the box puts the
caret in it (`TEXTAREA.mk-ta`), the keyboard opens and "chuvadimark" is typed correctly (`screenshots/r8/r8b-textbox-form-redact.png`).
**Evidence:** R8 run 42802779369 (Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8, Release, API 36) › results-*-api36 › function2/ (02–04 screenshots; results.jsonl F-04a: `editors: 1`,
`active: DIV.rdesk`); `screenshots/r8/r8-find-shape-redact.png` (first frame: the picker).
**Fix (proposal):** focus the box's editor in the same pointer-up handler that creates it (JS side, inside the user gesture, so
Android also raises the keyboard); and don't run one-key shortcuts while a markup draft/box is selected.
Blocks: text markup + Save, and the Mark text box part of AT-10.
**Round 10:** fixed — see the heading. This also clears the Mark text box part of AT-10 (a burst of 11 keys all arrive).

## AT-18 · S1 · Android (host) · **verified, closed** R13 on phone and tablet for every path I exercise, Reduce and Export included — Nothing that saves to a new file works on Android: the host's save pickers are switched off
**Steps:** Release, phone or tablet. Any of: Mark › draw a rectangle › **Save as new PDF**; Protect › draw a redaction box ›
**Save redacted copy**; Arrange › pages on a desk › **Bind all**.
**Expected:** Android's "save to" picker opens, the file is written where the person chose.
**Actual:** nothing happens — no picker, no file, no message. The button can be tapped again and again. (Round 8c, run 42840233328,
Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8: 0 files from Save as ×2, Save redacted copy, Bind all, on phone and tablet,
while print → "Save as PDF" in the same run produced its file.) So today a person can mark up, redact or arrange on Android and
**has no way to keep the result** (phone has no in-place Save; redaction and Bind only ever save to a new file).
**Cause:** `AndroidFilePicker.SavePickersEnabled` is hard-coded `false` (`src/ChuvadiReader.Android/Platform/AndroidFilePicker.cs:24`,
still so at Android 8f173c9): `PickSavePdfAsync`, `PickSaveImageAsync`, `PickSaveSessionAsync` and `PickFolderAsync` return null at once.
The comment says "switch on once the Ui's CommitAsync hooks are in (A-02 / F-1)". Those hooks **are** in Foundation now
(`WriteBackExtensions.DeliverOrThrowAsync`, called from Reader, Bench, Redact, Split and Merge), so the switch looks simply left behind.
The Android chat's own rounds never exercised a save to a new file, and neither had mine until the save suite.
**Fix (Android chat):** set the switch on (or remove it), then confirm each save site delivers. Round 9 runs my save suite twice:
on the Release as built, and on a test-only build with only this switch flipped, so the saved files are read back either way.
**Also:** a save that can't proceed should say so; silence is the worst outcome (Foundation, low priority once the switch is on).
**Round 9 / 9b (runs 42867016981, 42875987375; Android 8f173c9 + Foundation dd59362 + Mobile UI 3ecbc75, Release):** confirmed on the
build as handed over — Save as new PDF, Save redacted copy and Bind all open no picker and write no file, phone and tablet.
On the **test-only build with only this switch turned on** (tablet): Save as new PDF wrote `sv-shape-edited.pdf` with the rectangle on
page 1 and `sv-form-edited.pdf` with the form values intact; Save redacted copy wrote `sv-redact-redacted.pdf` with the covered heading
gone from the page content and everything else kept. So the shared code behind the switch works; the switch is the fault.
**Round 10 / 10b / 10c (runs 42938865447, 42948523807, 42951440189; Android ce890a6 + Foundation 07ed3ca + Mobile UI 8699719, Release, API 36, the build as handed over).**
Each saved file was pulled off the device and read back with a separate PDF reader.

| Path | Tablet | Phone |
|---|---|---|
| Save (in place, text box) | PASS — text in the picked file | (phone has no in-place Save) |
| Mark › Save as new PDF (rectangle) | PASS — `sv-shape-edited.pdf`, mark on page 1, 12 pages, original untouched | **not saved — AT-22** |
| Save as after markup on a filled form | PASS — patient "Ravi", ward "Cardiac" still in the file | not saved — AT-22 |
| Protect › Save redacted copy | PASS — heading gone from text and bytes, rest kept, original untouched | PASS — same checks |
| Protect › Password › Save protected copy | PASS — encrypted, opens with the password, 12 pages, original still open | not proven: the Confirm field stayed empty in my run, so the button was (rightly) disabled; script fixed in 10c, phone leg of 10c hung |
| Document › Flatten forms & marks | PASS — `sv-flatten (flattened).pdf`, 12 pages, text kept | PASS |
| Document › Reduce file size (Press) | not proven — the Press card opens; my script did not press its `Press →` button | not proven (same) |
| Save as on a /Rotate 90 page | PASS — mark where it was drawn, `/Rotate 90` kept | not saved — AT-22 |
| Arrange › Bind all (folder picker) | PASS (10c) — folder chosen, 2 desks → 2 PDFs with the right pages; but see AT-21 | not proven — 10b used the wrong picker steps (Bind asks for a folder); fixed in 10c, phone leg hung |
| Print › Save as PDF (vector) | PASS — 12 pages, text kept, no page images | PASS |

Not exercised by anyone yet: snapshot image, desk session file, Split, Merge, Export pages as images, Lift, Combine.
No crash or ANR in any save run.
**Round 11 (run 43755713592).** Tablet: every row of the table above passes again, plus Bind all by drag (AT-20) and a mark made
at a pinched zoom (saved within 0.1 pt of where it was drawn). Reduce file size is now understood and is its own bug, **AT-23**.
Phone: Mark › Save as new PDF now works (AT-22) — text box, rectangle and filled form saved and read back. **The phone run then went
wrong:** after the third Save as, Home › Open stopped bringing up Android's picker (4 tries, ~5 min each, screen stayed on Home), and
about half an hour later the emulator stopped answering `adb` altogether. So on the phone the password copy, Reduce, Bind all, rotated
page, pinch and the drift and AT-13 suites did **not** run in round 11. This is the third phone run to end this way (10c, 11a, 11);
the two that did not (10, 10b) never got a Mark › Save as through on the phone. I can't yet say whether that is the app, Android's
picker or the CI emulator — no log survived. Round 12 runs the phone with a live log, a device health check after every case, and
the mark saves last.
**Round 11c (run 43768598611, Android c6ce38b + Foundation 87f95c0 (patch 28) + Mobile UI cbdef77) — correction to the round 11 note above.** The phone did **not** go wrong after a Save as. With a live
log kept, the record shows the app opening Android's picker every time (`START … OPEN_DOCUMENT` on each try) and the device healthy
after every case (load, memory, input all normal). What failed was **my picker step**: once saved copies are the newest files in
Downloads, my script no longer recognised the folder and stopped scrolling to the file. Fixed in `ci/saves.py` for the next round.
(The emulator going silent at the very end of rounds 10c/11a/11 is a CI matter; the run now survives it.)
Phone results that did come through in 11c: **Save redacted copy PASS, password-protected copy PASS** (both fields typed, encrypted,
opens with the password, 12 pages). Tablet: all rows pass again; Reduce file size is AT-23.
**Phone paths still unproven after 11c:** Flatten on this head, Reduce file size, Bind all (and AT-21's message), rotated-page save,
pinch and a mark at a zoom, print to PDF.
**Round 12 / 12b (runs 43840270286 and 43847609716, Android 04c052a + Foundation 71754e1 (patch 29) + Mobile UI ca152c4, Release, API 36).**

| Path | Tablet | Phone |
|---|---|---|
| Save (in place) | PASS in R12 (but see the lost first key, AT-10 note) | n/a |
| Mark › Save as new PDF (text box, rectangle) | PASS | PASS — card up, Save reachable |
| Save as on a filled form (values kept) | PASS | PASS |
| Save as on a /Rotate 90 page | PASS | PASS |
| Save redacted copy | PASS | PASS |
| Password-protected copy | PASS | PASS |
| Flatten | PASS | PASS |
| Print to PDF (vector) | PASS | PASS |
| Arrange › Bind all (folder picker) | PASS | PASS |
| Close card › Save as… (D-190) | PASS (12d) — file has the mark, tab closes | PASS — file has the marks, tab closes |
| Reduce file size (Press) | **AT-23** | **AT-23** |

No crash or ANR; device health normal after every case. Not exercised by me at all: snapshot image, desk session file, Split,
Merge, Export pages as images, Lift, Combine.

## AT-19 · S2 · Android (build) / Foundation · **verified, closed** R11 run 43755713592: `global.json` is in the repo (SDK 10.0.403, workload set 10.0.403, rollForward disable), the clean build uses it: 0 errors, 0 warnings, runtime pack 10.0.14 — The clean build breaks on the .NET SDK patch released 10 Nov (10.0.404): the toolchain isn't pinned
**Steps:** clean runner, `actions/setup-dotnet` with `10.0.x` (what the Android workflow and mine use), `dotnet workload install
maui-android`, publish Release (run 42863203546, 10 Nov 17:16 UTC; Android 8f173c9 + Foundation dd59362 + Mobile UI 3ecbc75).
**Expected:** builds, as it did earlier the same day on SDK 10.0.403.
**Actual:** Release and Debug both fail:
`ChuvadiReader.Android.csproj(80,5): error : The app must ship .NET's third-party notices; not found at
~/.nuget/packages/microsoft.netcore.app.runtime.mono.android-arm64/10.0.15/THIRD-PARTY-NOTICES.TXT`.
The `ChuvadiRuntimeNotices` target builds the path from `$(BundledNETCoreAppPackageVersion)` (now 10.0.15), but that isn't the
runtime pack the Android build actually resolves under the new SDK, so the file isn't there.
**Why it matters:** a release build made tomorrow fails, or — worse, once fixed loosely — silently ships a different runtime than the
one tested. Nothing in the repo fixes the SDK version (no `global.json`).
**Fix options (Android chat / Foundation for `global.json`):**
- (a) **Pin the SDK** (`global.json` with `rollForward: disable` or `latestPatch` off, and the same version in every workflow) and
  move it deliberately. *Pros:* what is tested is what ships; byte-stable builds. *Cons:* security patches need a conscious bump.
- (b) **Take the notices from the resolved runtime pack** (`@(ResolvedRuntimePack)` → `PackageDirectory`) instead of composing the
  path. *Pros:* survives SDK patches. *Cons:* alone, builds still float with the SDK.
- **Recommendation: both** — (b) so the target is correct, (a) so releases are reproducible.
My workflow is pinned to 10.0.403 from round 9 on (and now fails the step when publish fails; it used to carry on).
**Round 10:** the workflows pin SDK 10.0.403 and workload set 10.0.403 (D-178) and the clean build is clean.
**Leftover (small, Foundation + Android):** there is no `global.json` in the repo at Android ce890a6 or Foundation 07ed3ca — the
Android workflow writes one into the composed checkout at build time, and `docs/android/README.md` still says ".NET SDK 10.0.x".
So a release built by hand from the repo (not through the workflow) is not pinned and can pick up 10.0.404 or later.
- (a) **Check `global.json` into the repo root (Foundation)** and correct the README. *Pros:* every build, anywhere, is the tested
  toolchain. *Cons:* one more file to bump on purpose.
- (b) Leave it CI-only and state "release builds come only from the workflow". *Pros:* nothing to change. *Cons:* relies on habit.
- **Recommendation: (a).**
**Round 11:** the leftover is closed — `global.json` came with patch 27 and the build reads it from the repo (audit `global.json`, `sdk.txt`).

## AT-20 · S2 · was my test tool, not the app · **verified, closed** — R12/12b: phone and tablet, drag 2 of 2 and reorder 1 of 1 on each — Tablet: long-press drag from the Shelf doesn't put a page on a desk
**Steps:** tablet API 36 portrait, one PDF open, Arrange (Shelf sheet shows pages 1–12, Desk 1 says "Drag pages here"); long-press
shelf page 3 and drag it onto the desk.
**Expected:** the page lands on the desk (it does on the phone: two pages dragged, then reordered by long-press drag, R9b).
**Actual:** the desk stays at 0 pages. Tried with Android's own `input draganddrop` (long press + drag, rotation-aware) and with the raw
touch script, twice each per run, in R9 and R9b: 0 of 8. `Bind all` therefore stays disabled.
**Caveat:** this is the one result here that rests on synthetic gestures only, and the raw script is known not to follow the tablet's
rotation; the Android chat's own gesture check covers this drag — please say whether it passes on the tablet in portrait. If it
does, this is my tooling and I'll close it.
**Round 10b / 10c (tablet, portrait):** still 0 of 4 shelf → desk drags, and now also 0 of 2 desk reorders by long-press drag, with
both synthetic gestures. The same script moves and reorders pages on the phone (2 of 2 and 1 of 1, run 42948523807). The tablet is
not stuck without it: Reader › "Send this page to a desk in Arrange" put two pages on desks and Bind all then wrote them (10c).
Still the same caveat — synthetic gestures only. **Question stands:** does the Android chat's gesture check pass shelf drag and
desk reorder on the tablet in portrait?
**Round 11a / 11 — closed, and the fault was mine.** My copy of the raw-touch tool sent coordinates in the screen's natural
(landscape) orientation, so on the tablet in portrait every long-press landed somewhere else; Android's `input draganddrop` does not
produce the pointer events the page listens for. With the Android chat's rotation-aware `touch.py` (taken into `ci/touch.py`):
Shelf → desk 2 of 2, reorder 1 of 1, on Android 070af93 and again on a2c022c. The app was never wrong here.

## AT-21 · S4 · Android P-09, now in Foundation patch 29 · **verified, closed** R12/12b on phone and tablet: "Bound 1 desk into Download/at-bind", no internal path on screen — After Bind all, the message shows the app's internal working path instead of the folder the person chose
**Steps:** tablet API 36, Arrange with pages on desks › **Bind all** › choose `Download/at-bind` in Android's folder picker › Allow.
**Expected:** "Bound 2 desks into at-bind" (the folder's own name), as AT-07 settled for tabs and recents.
**Actual:** "Bound 2 desks into /data/user/0/in.chuvadi.reader/cache/work/folder/b7b7ff383d02410990fcbf082bdd5ba6". The files
themselves are in the chosen folder and correct. (Run 42951440189, Android ce890a6 + Foundation 07ed3ca + Mobile UI 8699719, Release, API 36; `screenshots/r10/r10c-tablet-press-desks-bind.png`, third frame.)
**Cause:** the host hands the shared code a working folder and copies out afterwards; the shared message prints the path it was given.
**Fix (Android chat):** give the message the picked folder's display name (the same display-name route used for AT-07). Any other
"saved to …" message that prints a path (Export, Scatter, Press) should be checked the same way.
**Round 11a / 11 (tablet):** verified with P-09 applied by Android's composition. It stays "pending" only in the sense that P-09 is not yet in Foundation; Press's own message was not checked (see AT-23).
**Round 12 / 12b:** phone and tablet both show the chosen folder's name. Closed.

## AT-22 · S2 · Mobile UI · **verified** R11 run 43755713592 (Mobile UI 5a49864): with the mark's card up, Save as new PDF sits above it and works — 3 of 3 on the phone (text box, rectangle, form), files read back — Phone: after drawing a mark, its property card covers **Save as new PDF**, and the card has no close control
**Steps:** phone API 36, open a PDF, Mark › Rectangle (or Text), draw on the page. The mark's card ("Rectangle" / "Text box":
stroke, fill, rotation, Duplicate, Delete) slides up over the lower half of the screen.
**Expected:** the person can still reach Save as new PDF, or the card has an obvious way to be put away.
**Actual:** the Save as new PDF button sits underneath the card (`SECTION.fcard` is the element at the button's position). The card's
only buttons are its property controls, **Duplicate** and **Delete** — no Close, no handle. 4 of 4 Save-as attempts on the phone ended
with no file for this reason (text box, rectangle, form, rotated page; run 42948523807, `screenshots/r10/r10b-phone-saves.png`,
frames 1–3 and 6). On the tablet the card sits beside the page and Save as works.
**What I have not shown:** whether a swipe down on the card or a tap on an empty part of the page puts it away — round 10c tried
exactly those, but its phone leg hung and was cancelled (see RESULTS.md). So this is S2 "blocks saving on the phone unless the person
discovers a gesture", pending that one look.
**Fix options (Mobile UI):**
- (a) Give the card a visible handle / Close, like the other phone sheets. *Pros:* discoverable, consistent. *Cons:* one more control.
- (b) Keep the Save button above the card (float it over the card's top edge) while there are unsaved marks. *Pros:* saving never
  hides. *Cons:* crowds a small screen.
- (c) Make the card a short peek (title row only) that expands on tap. *Pros:* page stays visible while marking. *Cons:* more work.
- **Recommendation: (a) now, (c) when there is time.**
**Round 11 (phone):** fixed. With the card up the Save button is at the card's top edge, not under it
(`screenshots/r11/r11-phone-save-above-card-then-home.png`, frames 1–2); `sv-text-edited.pdf`, `sv-shape-edited.pdf` and
`sv-form-edited.pdf` were written through Android's picker and carry the mark (and the form's values).

## AT-23 · S2 · Android (host) · **verified, closed** R13: Reduce file size and Export pages as images now write into `Documents/Chuvadi Documents/…` on the device, where the Files app shows them; the card names that folder — Reduce file size **and Export pages as images** write their output into the app's private cache, where the person can't find it (the whole "default save folder" route)
**Steps:** tablet API 36, open `Download/sv-compress.pdf` › Document › **Reduce file size (Press)** › **Press →**.
**Expected:** like every other save to a new file since AT-18: Android's picker asks where, and the file is there afterwards.
**Actual:** no picker. The card says "23.2 KB → 17.2 KB (25.9% smaller)" with an "open pressed file" link and a folder chip "Compressed".
The file is `/data/user/0/in.chuvadi.reader/cache/work/Chuvadi Documents/Compressed/sv-compress-pressed.pdf` — inside the app's cache
(found with root on the emulator). Nothing new appears in Downloads or anywhere the Files app can see, and Android may clear the cache
at any time. The host's own note says there is "no default save folder, because every save goes through the system picker"; Press
doesn't. (Runs 43748557072 and 43755713592; `screenshots/r11/r11-tablet-zoom-press-reorder-bind.png`, first frame.)
**Likely the same for** anything else that saves into the Reader's default save folder without asking (the card's "change…" folder
route; Scatter, Lift, Export when no folder was picked) — not yet exercised.
**Fix options (Android chat):**
- (a) **Press asks through the picker** (CreateDocument, suggested name `…-pressed.pdf`) like Flatten and Save as. *Pros:* one rule
  for every save, file is where the person put it. *Cons:* one more tap.
- (b) Map the default save folder to a real, visible place (e.g. `Documents/Chuvadi`) once, with the folder picker's permission kept.
  *Pros:* closest to the desktop behaviour, no prompt per save. *Cons:* a first-run permission step; more host work.
- (c) Keep it private and rely on "open pressed file" + Save as. *Pros:* nothing to build. *Cons:* the person must know to do it, and
  the file can vanish.
- **Recommendation: (a) for Phase 1;** (b) later if Arun wants a standing Chuvadi folder on Android.
**Round 12f (run 43885159508, Android 5208bf0, phone and tablet) — Export pages as images does the same.** Document › Export pages as
images › PNG, this page › **Export →**: no picker; the card says "Exported 1 file → Export"; the only new file is
`/data/user/0/in.chuvadi.reader/cache/work/Chuvadi Documents/Export/sv-more.png`. Nothing appears in Downloads, Pictures or
Documents. So this is not one command but the route: every action that saves into the Reader's own save folders (Compressed, Export,
and by the same code very likely Scatter, Lift, Snapshot) ends in the cache on Android. That strengthens option (b) — one visible
`Chuvadi` folder granted once — over patching each command with a picker; (a) remains the quickest for Phase 1. Coordinator's call.
Merge reaches its page ("add at least two PDFs"); Split was not reached in this first look. Both still to do.
**Round 13 (run 43906867066, Android a0b3e66 + Foundation 4b704c8 (patch 30) + Mobile UI ae6ae6d, Release, API 36).** Reduce: `/storage/emulated/0/Documents/Chuvadi Documents/Compressed/sv-compress-pressed.pdf`, 12 pages, text
kept, nothing left only inside the app; the card's folder chip reads "Documents/Chuvadi Documents/Compressed". Export: the PNG is under
`Documents/Chuvadi Documents/Export`. Both devices. Closed. (Scatter, Lift, Snapshot go the same route; not separately exercised.)

## AT-24 · S2 · Foundation (shared Ui, Find) · **verified, closed** R18 (patch 35): 6 of 6 Find jumps on the right page on phone and tablet, the second clean round (R17 was the first) — Phone: Find jumps to the wrong page and highlights the wrong words
**Steps:** phone API 36, portrait. Open `drift-doc.pdf` (12 pages; the word "Zephyrine" is on page 3 only). More › Find, type
`Zephyrine`.
**Expected:** the view goes to page 3 and "Zephyrine" is highlighted (round 11, patch 27: box 3, page 3 — passed).
**Actual:** the counter says 1/1, the view goes to **page 4**, and the highlight sits on unrelated words there ("…discharg**ed admitt**ed…")
— right position on the page, wrong page. The page box says 4, in step with the screen, so this is not the old drift (AT-16); the
match itself is placed one page on. Steady for the whole 6 s watch. `screenshots/r11/r11c-phone-find-wrong-page.png`. (run 43768598611, Android c6ce38b + Foundation 87f95c0 (patch 28) + Mobile UI cbdef77.)
**Tablet:** the same check passes (page 3); I have not yet checked where the highlight sits there.
**Likely cause:** patch 28's Find-highlight rework (`reader.js`, "Find highlights the word where it is shown") — on the phone shell
the page a match belongs to is being taken one off (page index against the phone's page list?).
**Fix:** Foundation; I'll re-run `ci/drift.py` DR-7 and add a check that the highlight rectangle lies inside the page that holds the word.
**Round 12:** not reproduced — phone drift suite 7 of 7 including the Find jump. Seen only on the patch 28 head (run 43768598611).
**Round 14 (run 43925116452, Android 582b3be + Foundation b895750 (patch 31) + Mobile UI 1720924, Release, API 36) — back, same picture as patch 28.** Phone, Find "Zephyrine" (page 3 only): counter 1/1, view on **page 4**,
highlight on "…discharg**ed admitt**ed…" there, steady for the whole watch. `screenshots/r14/r14-phone-find-page-4-again.png`.
Tally on the phone: 11c wrong, 12 right, 13 right, 14 wrong — so it was never fixed, it comes and goes, and patch 30's "Find stays
on the match page" did not remove it. Tablet: right in all four.
**What that points to:** a race, not a rule. The highlight is at the word's place *within* the page but drawn on the next page, and the
jump goes to that same wrong page — so the page a match belongs to is being resolved against a page list that is one short at that
moment (the phone draws pages lazily; the tablet has them sooner). Likely window: Find runs while the page list is still being built
after open. In my check Find is typed about 6 s after the file opens.
**Ask for Foundation:** resolve a match's page from the document's page number, never from the position in the list of drawn pages;
then I can stop treating a pass as proof. I'll run the Find jump five times per round from now on and report n of 5.
**Round 15 (run 44165454934, Android dfdad15 + Foundation 149f4fc (patch 32) + Mobile UI 9e3f987, Release, API 36) — first n-of-5 run.** Phone: Find "Zephyrine" five times, between tries the view is swiped and the box
cleared and retyped. Page reached: 3, **4, 4, 4, 4** — and on each wrong try the highlight sits on "…discharg**ed admitt**ed…" on page 4,
the same symptom as rounds 11c and 14 (`screenshots/r15/r15-phone-find-page-4-tries-2-3.png`). The single first jump (DR-7) was right.
So patch 32 ("Find match kept clear of the Find bar") did not fix it; repeated Finds on the phone go wrong most of the time.
Tablet: 3, 3, then 4, 4, 6 — but the tablet's wrong tries are a different thing: no highlight anywhere on screen, the view simply stays
where my swipe left it (`screenshots/r15/r15-tablet-find-try-1-vs-4.png`). That is: retyping the same one-match search and pressing
Enter does not bring the view back to the match. Desktop habit is that Enter goes to the (next) match even when there is only one, so I
note it here for Foundation as a small second point (S4), not as the AT-24 fault.
Also seen once on the tablet (function suite F-03): after Find, page 3 with the highlight fills the screen but the box says **2**
(`screenshots/r15/r15-tablet-find-box-says-2.png`). The drift suite's own Find check started "box 5, page 3" and settled to 3/3 within a
second, so this looks like the box catching up late after the patch 32 scroll; I keep it under AT-16's watch rather than reopening it.
**Round 16 (run 44172503791, Android 34cffd3 + Foundation 9e00fdf (patch 33) + Mobile UI df420b5, Release, API 36).** Phone: the first Find jump **and** all five repeats landed on page 4 — 0 of 6. It is no longer
intermittent on the phone; a person searching a word on the phone is taken to the next page and shown the wrong words.
Tablet: 3, 3, 3, then 4 and 5 with no highlight on screen — the tablet's misses are again "Enter on the same search does not go back to
the match" (`screenshots/r16/r16-tablet-find-try-4-and-protect-held.png`, left), not the AT-24 fault.
**Round 17 (run 44361651321, Android 797555c + Foundation 5e63202 (patch 34) + Mobile UI 49d38dc, Release, API 36).** Phone: first jump 3/3 and all five repeats 3/3 — 6 of 6. Tablet: 6 of 6, and the "Enter on the same
search doesn't return" misses of rounds 15–16 are gone too. Patch 34 names AT-24; it holds. I keep the n-of-6 check every round and
close this after one more clean round, because it was intermittent before.

## AT-25 · S4 · Mobile UI · **verified, closed** R13: "File's own sizes" is 103 × 44 px on phone and tablet — Excel: the "File's own sizes" control is 24 px high on phone and tablet
**Steps:** phone or tablet, open an `.xlsx`, drag a column edge wider with a finger (works: 64 → 135 px; row 20 → 61 px; the header
is marked as changed; the file on disk is untouched — md5 equal). The reset control "File's own sizes" appears beside the sheet tabs.
**Expected:** 44 px touch target like every other control on touch shells (AT-06).
**Actual:** 103 × 24 px on both (`.xv-resetsizes`, fixed `height: 24px`). It does work when hit: sizes go back to the file's own.
`screenshots/r12/r12-tablet-excel-reset-and-mark-card.png` (first frame, bottom left). (runs 43840270286 and 43847609716, Android 04c052a + Foundation 71754e1 (patch 29) + Mobile UI ca152c4, Release, API 36.)
**Also to note, not filed:** the column and row headers that carry the drag edges are 20 px high / 36 px wide; the finger reach of
14 px either side of an edge made every one of my drags land (4 of 4), so I leave that as it is.
**Fix:** 44 px min-height on touch shells (Mobile UI's `mobile.css`), or in the component.
**Round 13:** fixed on both.

## AT-26 · S3 · Mobile UI · **verified, closed** R13: the tablet close card's buttons are 44 px high (Save 50, Save as… 78, Discard 66, Cancel 62 wide) — Tablet: the ask-before-closing card's buttons are 30 px high
**Steps:** tablet API 36, portrait. Open a PDF, draw a mark, Document ▾ › Close.
**Expected:** the card's buttons are touch-sized (44 px), as they are on the phone (80 × 44 each).
**Actual:** the card is right in every other way — "Save the marks on sv-close.pdf? It has 1 mark that is not saved…", whole on screen,
nothing over it; Cancel keeps the tab and the mark; Save as… goes through Android's picker, the new file has the mark and 12 pages,
and the tab closes — but its buttons measure Save 50 × 30, Save as… 78 × 30, Discard 66 × 30, Cancel 62 × 30. Discard sits 2 px from
Save as…, so a slip of the finger discards. (Run 43854550313, Android 04c052a + Foundation 71754e1 (patch 29) + Mobile UI ca152c4, Release, API 36.)
**Fix:** the phone's 44 px rule for `.closeq .fc-btn` on the tablet shell too, with a wider gap before Discard.
**Round 13:** fixed. Behaviour as before (asks; Cancel keeps; Save as… saves and closes).

## AT-27 · S2 · Foundation patch 30 · **verified, closed** R13: in Mark mode with Rectangle armed, pinch out and in zoom the page and leave no mark, phone and tablet — Pinching in Mark mode with the Rectangle tool armed zooms *and* draws a rectangle (phone and tablet); on the phone the page then cannot be pinched back
**What I saw:** phone, Read mode: pinch out zooms (page 388 → 1,242 px, run 43847609716). In **Mark** mode the same gesture left the
page at the same size twice: a pinch in with the Rectangle tool armed (43847609716) and a pinch out with the Text tool armed
(43851708067). On the tablet both pinches work in Mark mode. A mark drawn on the phone is saved where drawn (0.4 pt, page 2), and a
zoom set in Read mode is kept when switching to Mark — so the route "zoom, then mark" works; "zoom while marking" does not.
**What I have not shown:** that my two fingers were on the page and not on the phone's mark card in the first case, and whether this
is the intended reading of H-25 ("pinch in Mark leaves no mark") — if pinch is meant to be swallowed in Mark mode on the phone, say
so and I'll close this. Next round runs the clean case (Mark mode, no card up, pinch out and in on the page).
**Round 12e — the clean case (run 43875203343, Android 5208bf0 = same app as round 12; phone and tablet, portrait).** Fresh file,
no marks, both fingers on the page, no card up.
| | Read mode | Mark mode, Rectangle armed |
|---|---|---|
| Phone | 388 → 1,242 → 388 px, no mark — PASS | 388 → 1,242, **a rectangle is drawn** ("1 shape · unsaved"), its card comes up, and the pinch in leaves the page at 1,242 |
| Tablet | 596 → 1,907 → 596, no mark — PASS | 596 → 1,907 → 596, **a rectangle is drawn** and selected |

`screenshots/r12/r12e-pinch-in-mark-mode-leaves-a-rectangle.png`.
So the earlier wording was wrong in one respect: pinch does zoom in Mark mode. The faults are (1) the first finger of a pinch starts a
shape and the shape is kept — H-25 says it should not be; (2) on the phone the stray shape's card then takes the lower half of the
screen, and the pinch back does nothing. A person who pinches while marking gets an unwanted rectangle each time and, with the
ask-before-closing card, is then asked about saving a mark they never meant to make.
**Caveat:** my two fingers land a few milliseconds apart, as real fingers do. The Android chat's own gesture check reports H-25 as
passing — worth comparing which tool it arms (mine: Rectangle).
**Fix:** when a second finger lands while a shape is being started, drop the shape (and do not select it); let two-finger pinch
through whatever tool is armed. Mobile UI / Foundation between them.
**Round 13 (run 43906867066, Android a0b3e66 + Foundation 4b704c8 (patch 30) + Mobile UI ae6ae6d, Release, API 36):** Read and Mark mode both 388 → 1,242 → 388 (phone) and 596 → 1,907 → 596 (tablet), 0 marks before and after. A rectangle drawn on the phone at the pinched zoom is saved within 0.1 pt of where it was drawn (page 2).

## AT-28 · S3 · Mobile UI (H-27 to H-29 via patch 34) · **verified, closed** R17: Export card chips 45 px, Export → 45–46, change… 44, Close 44 on phone and tablet; Merge 44–45 — Export card and Merge page: controls are 28–34 px high on phone and tablet
Measured in run 43885159508 (Android 5208bf0): Export as image card — format and range chips SVG / PNG / JPG / BMP, This page /
All pages, 96–600 dpi: 28 px (phone), 29 px (tablet); **Export →** 34 px; "change…" 16–17 px; the card's Close 19 px. Merge page —
Add files, Add open documents, Merge & Save: 32–33 px. The Press card is built the same way (its "change…" and **Press →** are the
same components) and my design suite has not been measuring any of these cards, so AT-06's "all pass" covered the shell, not them.
**Expected:** 44 px on touch shells. **Fix:** the same touch-size rule for card chips, card primary buttons and the page-level
buttons of Merge / Split; I am adding these cards to `ci/design.py` so they are measured every round.
**Round 13:** unchanged — Export card chips 28–29 px, **Export →** 34, "change…" 16–17, Close 19; Merge page buttons 32–33 px, on both devices. Still open.
**Round 14 (run 43925116452, Android 582b3be + Foundation b895750 (patch 31) + Mobile UI 1720924, Release, API 36):** Merge: Add files, Add open documents, Merge & Save 44 px (phone), 45 px (tablet) — fixed. Export as image card: no change on either device. Still open for the Export card (and, built the same way, the Press card — to be measured).
**Round 15:** unchanged, as expected — Mobile UI H-27 to H-29 are not in the Android build until Foundation lands them.
**Round 16:** unchanged (Mobile UI H-27 to H-29 not in the Android build yet).
**Round 17 (run 44361651321, Android 797555c + Foundation 5e63202 (patch 34) + Mobile UI 49d38dc, Release, API 36):** fixed — every Export card control measured 44–46 px on both devices. (Press card built the same way; to be measured with the design suite cards, still on my list.)

## AT-29 · S3 · Foundation / Mobile UI · **not reproduced** R14 with the page move settled before the turn (page 3 kept on the phone, page 2 on the tablet); stays on watch — Phone: turning the phone just after moving to another page can drop back to page 1
**Steps:** phone API 36, portrait, a 12-page PDF. Next page twice (box "3 / 12"), then turn to landscape at once.
**Expected:** still page 3. **Actual (R13):** box "1 / 12", page 1 on screen; same tab, same process, nothing lost but the place.
**How often:** the check (`function.py` F-14) passed in rounds 10, 11 and 12 and failed in 11c and 13 — in 11c with the opposite
reading (1 before, 3 after), which I put down to my sampling. Round 13 is unambiguous: 3 before, 1 after. The drift check after a
rotation (box agrees with the page on screen) passes every time, so the box is honest; it is the place that is lost. My guess: the
turn arrives while the move to page 3 is still settling (pages not yet drawn: "rendered 0" in the before-sample), and the new layout
starts from the top.
**Fix:** hold the target page through a layout change (rotation, split screen) until it has been reached. I'll add a second variant
that waits two seconds before turning, to separate "always" from "only mid-move".
**Round 14:** with 2.5 s between the page move and the turn, the page is kept on both devices (phone 3 → 3, tablet 2 → 2). My
"at once" variant passed on the tablet (3 → 3 → 3) and proved nothing on the phone (the page move itself had not registered before the
turn, so there was no place to lose). Round 13's 3 → 1 therefore stands as one unexplained case in five; not a blocker on its own.
**Round 15:** settled turn keeps the page on both (phone 3/12, tablet 2). Not reproduced; still watched.

## AT-30 · S3 · Foundation patch 34 · **verified, closed** R17: a tap on a greyed redaction tool shows "Redaction comes back with the next update." on phone and tablet; the tablet's Save redacted copy is now disabled and writes nothing — With redaction held back, touch gives no reason, and the tablet still offers "Save redacted copy"
**Steps:** patch 33, open a PDF, Protect.
**Expected (D-198):** redaction greyed out and the Reader saying "Redaction comes back with the next update."
**Actual:** the redaction tools are greyed and cannot be used — correct, and Protect keeps Stamp, Watermark, Flatten, Password and Sign
(both devices). But:
1. The reason is only in the button's tooltip / accessible name ("Redact box — Redaction comes back with the next update."). Touch has
   no hover, and a tap on a disabled button does nothing, so on phone and tablet the person sees a greyed icon with no explanation.
2. On the tablet the round **Save redacted copy** button (bottom right) is still shown and enabled in Protect, with nothing to save
   (`screenshots/r16/r16-tablet-find-try-4-and-protect-held.png`, right). Not on the phone. I have not yet tapped it to see what it does;
   next round will.
(run 44172503791, Android 34cffd3 + Foundation 9e00fdf (patch 33) + Mobile UI df420b5, Release, API 36.)
**Fix:** let a tap on a held tool say the line (the same `Shell.Notify(LibraryHolds.RedactionBack)` the desktop gets from its command),
or show the line under the greyed tools on touch shells; hide "Save redacted copy" while `RedactionHeld`.
**Round 17 (run 44361651321, Android 797555c + Foundation 5e63202 (patch 34) + Mobile UI 49d38dc, Release, API 36):** fixed on both. Phone: tap Box → the line shows. Tablet: tap Redaction → the line shows; Save redacted copy is disabled (its tooltip gives the same reason); nothing is written.

## AT-31 · S4 · Android (host, DocumentImport) · **fixed (Android 897f99d), verified, closed** R29 (run 49218393608, SV-38, all four emulators: Share and Open with from a sender that gave no read access both say "Chuvadi couldn't read that file: the app that sent it didn't give access." and open no tab) · was: **open** (round 18-pre, run 46443515707) — A shared file Chuvadi isn't allowed to read gets "Chuvadi couldn't open that file." instead of the reason
**Seen:** phone and tablet, app 797555c. A Share with a file whose sender gave no read access. In the test the sender was the shell; a real app that forgets `FLAG_GRANT_READ_URI_PERMISSION` behaves the same.
**Log:** `E DatabaseUtils: java.lang.SecurityException: in.chuvadi.reader has no access to content://media/external/downloads/53`, then
`W Chuvadi : Open from another app: nothing imported from content://media/external/downloads/53 (type text/plain)`.
**Why:** `_links.Import` takes the SecurityException inside and returns null. So `DocumentImport` reaches its "nothing imported" branch, not its catch.
The sentence it already has for this case ("Chuvadi couldn't read that file: the app that sent it didn't give access.") never shows.
**Good:** the app isn't silent (P-09 holds) and no tab opens. Only the reason is lost.
**Fix options:**
- (a) `Import` lets the SecurityException through to `DocumentImport`'s catch. This is the smallest change; the existing sentence then shows.
- (b) `Import` returns a reason with the null. This is a wider change to the method's shape.

Recommendation: (a).

## AT-44 · **CLOSED (R27 + R28, all four)** | **fixed in Reader main c3d8452 (patch 39), verified R27 on all four emulators**; close after round 28 — was: S3 · Android host / Foundation (D-234 Back) · **open, fix decided** (D-236, 3 Dec: option (a), Back closes what is on top first, the next Back goes Home; Foundation, with P-12, in the patch after engine step 1) (R23 + R23b, tablet, 2 of 2; phone not measured yet) — Tablet: Back with the Find bar open leaves the document for Home instead of closing Find
**Steps:** open `drift-doc.pdf`, open Find, type "zephyrine", Enter (Find shows 1/1). Press Android Back.
**Seen:** the app goes to Home; the document's Find bar is never closed first. Screenshots: `screenshots/r23/tablet-find-open-before-back.png` (before), `screenshots/r23/tablet-home-after-back-with-find.png` (after, from R23).
**Expected:** Android's usual rule is that Back first closes whatever is open on top (a search bar, a sheet, a card), and only then moves between screens. D-234 says what Back does from the Reader; it doesn't say Find is skipped.
**Phone:** the first Back put the keyboard away and Find stayed open; I'll record the second Back from round 24.
**Fix options:**
- (a) Back closes the Find bar (and other open bars or cards) first; the next Back goes Home.
  - Pro: Android's usual pattern; nothing is lost by one press.
  - Con: one more press to leave when Find is open.
- (b) Keep it: Back always goes Home from the Reader.
  - Pro: no change; simplest rule.
  - Con: people who press Back to close a search lose their place on screen in one press.
Recommendation: (a). It needs the Ui's BackRequested to close Find, so it's Foundation's (with P-12).

## AT-43 · S3 · Foundation (Split › Choose file on a locked file) · **fixed (patch 45, Reader main 172d177), verified, closed** R30 (run 49236843589): SV-25 WT-32 PASS on all four (R29: FAIL on all four)
**Steps:**
1. Document › Split pages… › **Choose file…**.
2. In Android's picker, choose `sv-locked2.pdf`, which has an open password nobody has given.

**Actual:** back on the Split page it still says "Choose a PDF to split." No file is taken, and there is no message, no password question and no WT-32 sentence (screen read 4 s after the picker closed; screenshot `screenshots/r21/tablet-wt32-silent.png`). The phone does the same.
**Expected (patch 36, WT-32):** "sv-locked2.pdf is locked with a password. Open and unlock it first, then try again." at once, with nothing written.
**Note:** the tab already open for this file (still locked) isn't offered as "Use current", which is right. The silent case is only Split's own file choice.

## AT-42 · **CLOSED (R28b, R28c: phone 36 and phone 35 now say the save was refused)** | S3 · Foundation / Mobile UI (phone shell) · **open** (R21b, R21c, R22 on patch 37; phone, 3 of 3) — Phone: a save refused for Tamil or emoji is silent
**Steps (phone):**
1. Add a text mark with "சுவடி 😀".
2. Tap ⋮ › **Save as new PDF** (button hit, at x 368, y 653).

**Actual:** correctly, no picker and no file. But nothing on screen says why. I read every 0.3 s for 3 s from the tap: no message, no sheet, no card, only the page with the mark (screenshot `screenshots/r21/phone-tamil-refused-silent.png`).
**Tablet, same steps:** "These letters can't be saved into the file yet: சு வ டி 😀. … Nothing was saved; remove them to save now." on the Marks card.
**Why (likely):** since patch 36 the refusal comes before the picker and is written to the Marks card's status line. On the phone that card is a sheet that isn't open.
**Fix:** show the refusal as a message as well (the same place D-232's "Saved → <file>" message will go), so it appears on every shell.

## AT-41 · — · not a bug, **closed** R21c (run 46594191169): on a fresh copy, with the app restarted, Split asks "sv-nochange2.pdf's permissions don't allow taking its pages into a new file. Its permissions password lets you go on; nothing is written without it." first, and a wrong password asks again and writes nothing (phone and tablet). R21/R21b were my test: B-38 had just given the same file its permissions password, which patch 36 keeps with the working copy · was: unconfirmed (R21, R21b) — Split of a file whose permissions forbid assembling pages shows the page-operation question first, not the permissions password
**Steps:**
1. Open `sv-nochange.pdf` through the picker. It opens without a password, but forbids changes and assembling pages. Its permissions password is `owner1`.
2. Document › Split pages… › Use current › **Split to folder**.

**Actual:** "The new file will not have everything…" with Continue and Cancel. No permissions-password question (screenshot `screenshots/r21/tablet-d225-pageop-first.png`).
**Expected (patch 36, D-225 (2) and WT-32):** the lock checks come before D-198's question. The permissions password is asked first, and nothing is written without it.
**R21b, after Continue:** no password was asked, and the 12 one-page files were written to `Download/at-bind`. Each keeps the same restrictions (encrypted, /P −1036: no changes, no assembling).
**But my test may have caused it:** SV-23 (B-38) had just given this same file its permissions password, and patch 36 keeps that password with the file's working copy ("NewFileLock: the permissions password goes with a working copy only when the source's was given"). So R21/R21b don't show whether Split asks on a file nobody has unlocked. **Unconfirmed until R21c**, which uses a fresh copy and a restarted app.
**Mark (B-38) on the same file asks correctly** (PASS, phone and tablet), so the file and its permissions are read right.

## AT-37 · S3 · Foundation (Find on the tablet) · **fixed (patch 45), verified, closed** R31 + R31b: DR-7x5 5 of 5 on all four emulators
**R30b (run 49254358147) capture, for Mobile UI:** in the rounds that "missed", the desk's scroll position was the same before Enter,
1 s after and 3 s after (e.g. 4688, 4688, 4688: page 5), and the keyboard was down at Enter. The Find box had lost focus after my swipes,
so my clear-and-type went nowhere and Enter didn't run a Find: that is my test, not the app. Round 30's 5 of 5 may have been the same
luck the other way. **Fixed:** each round now taps the Find box first, as a person does, and records the focused box and its text at
Enter. Verdict after round 30c.
**Steps (tablet):**
1. Find "zephyrine", which is on page 3 only. Enter jumps to page 3 (correct).
2. Clear the field and swipe down a few pages.
3. Type the word again and press Enter. Repeat 4 times.

**Actual R19:** page 3, then 4, 4, 5, 5. The Find bar says "Zephyrine 1/1", but the view stays where the swipes left it (screenshot `screenshots/r19/tablet-find-stays-on-page-5.png`). The page box and the page on screen agree, so this isn't AT-24's drift. Find simply doesn't take the person back to the match.
**Before:** R17 and R18 (6 of 6) on the same Foundation code (4ffd755 = 41e5285). The phone in R19: 5 of 5.
**Next:** R19c repeats it, to tell a one-off from a regression. If it repeats, I'll ask Mobile UI first (6e1d634 is the only touch-layer change between R18 and R19).

## AT-38 · S3 · Foundation (save in place) · **fixed by Android's P-11 (applied in the composition until Foundation takes it), verified, closed** R20 (run 46522471004, tablet): after the refused Save the page shows "guardmark" once (screenshot `screenshots/r20/tablet-guard-refused-once.png`) · was: **open** (R19, tablet; known to Android, BUILD-LOG step 76) — After a refused Save, the tab shows the mark twice
**Seen:** after AT-34's correct refusal, the page shows "guardmark" twice, a flattened copy under the live mark (screenshot `screenshots/r19/tablet-guard-refused.png`). The file on disk is untouched and Save as writes the mark once.
**Why (Android's note):** SaveInPlace flattens the marks into the working copy before the host's write-back refuses, so until the tab is reloaded both show.
**Fix (Android's suggestion, which I agree with):** run the host's check before anything is written, so a refusal leaves the tab as it was.

## AT-39 · S2 · Foundation (Bind numbering, D-217 refusal missing) · **verified, closed** R21 + R22 (patch 36 and patch 37, phone and tablet): "These letters can't be saved into the file yet: ப க் க ம். … Nothing was saved", nothing written; the "Pg " control still numbers Pg 1, Pg 2. Decision D-223. Close after one more clean round · was **open** (R20 + R20b, phone and tablet, 2 of 2) — Bind with a Tamil Bates prefix writes the file with no page numbers at all, and says nothing
**Steps:**
1. Arrange desk › ⋯ › Number pages › **Bates**.
2. Set Prefix "பக்கம் ". The card's preview reads "Preview: பக்கம் 1".
3. Tap **Apply**. The desk shows the numbering badge.
4. Tap **Bind all**.

**Actual:** `Download/at-bind/sv-arrange (1).pdf` is written with **no number on either page**, and no refusal sentence. Rendered, page 1's bottom right is empty (`screenshots/r20/bound-tamil-prefix-page1.png`; the big grey "1" is the fixture's own watermark).
**Expected (D-217 / D-223 (2)):** "These letters can't be saved into the file yet…" with nothing written, or (D-211) the numbers written correctly. Either way, never a quietly un-numbered file.
**Control (R20b, SV-20c), same desk and steps with the prefix "Pg ":** the bound file reads "Pg 1" and "Pg 2" on both devices. So numbering works, and only the Tamil prefix is dropped, with no word to the person. The refusal D-217 / D-223 (2) promise for page numbers doesn't happen on Bind.
**Fix:** Foundation runs the held-text check on the numbering prefix, at Apply (best, the card can say it there) or at Bind, and refuses with the D-210 sentence instead of binding without numbers.

## AT-40 · **CLOSED (R23–R28, phone and tablet)** | S3 · Foundation/Android (Back) · **fixed by Android 3a1843f (D-234 (a), P-12), verified** R23 + R23b on phone and tablet: with 12 files open and an unsaved mark, Back 1 → Home, Back 2 → the close question, Back on it = Cancel, next Back asks again. Close after one more clean round (P-12 still to reach Foundation) · was **open** (R20, tablet, 1 round) — Tablet: with many files open, Back walks the whole Home ↔ Reader history and never reaches "leave"
**Seen:** 12 files open, an unsaved mark on `sv-back.pdf`. Fourteen presses of Back went Home, Reader, Home, Reader… (with one `/split` from an earlier page) and the app never asked to leave (`each_back` in SV-18a; screenshot `screenshots/r20/tablet-back-14-presses.png`).
**In 18d:** with fewer files open, the third Back asked, as P-10 says.
**The phone in R20:** P-10 passed.
**Why (likely):** every file opened adds a Home → Reader step to the web view's history, and Back walks it one step at a time.
**Fix options:**
- (a) Back from the Reader goes to Home, and Back on Home is "leave" (asking first if anything is unsaved).
  - Pro: it matches the phone and Android's usual pattern.
  - Con: it changes what Back does today on the tablet.
- (b) Opening a file replaces the history entry instead of adding one.
  - Pro: smaller.
  - Con: in-app back-and-forth between tools still adds steps.

Recommendation: (a).

## AT-36 · S3 · Foundation (shared Ui, tablet Mark) · **fixed in patch 36 (B-39), verified, closed** R21 (tablet: "Saved → sv-tamil-edited.pdf" and "Saved → sv-locked-edited.pdf … keeps the same permissions" on the Marks card after Save as with a mark selected) · was **open** (R18c and R18d, tablet) — Tablet: Save as while a mark is selected says nothing about where the file went
**Steps (tablet):** add a text mark, so its Text box card is up. Tap **Save as new PDF** and choose a place in Android's picker.
**Actual:** the file is written correctly (R18d: `sv-locked-edited.pdf`, locked and with the mark; `sv-tamil-edited (1).pdf` with "café"). But from the moment the picker returns, nothing on screen says it was saved or where. I read the screen every 0.5 s for 6 s: no message, and the Text box card stays up. The "Saved → …" line lives on the Marks card, which the Text box card replaces (screenshot `screenshots/r18/tablet-saveas-with-mark-selected.png`).
**Phone, same steps:** "Saved → sv-locked-edited.pdf. The copy opens with the same password…" shows on the Marks sheet. So the save is only silent on the tablet with a mark selected, which is the silent save BUG-23/24 is about.
**Fix options:**
- (a) After any save, also show the "Saved → …" line as a message. It goes after 6 s (UI31), whichever card is up.
- (b) After a save, switch the card back to Marks.

Recommendation: (a). It works the same on every shell and needs no change to what the person was editing.

## AT-34 · **S1** · Android (host, save back to the picked file) · **fixed by Android afcbc6d, verified, closed** R19 + R19b (runs 46489329454, 46496550043; tablet; every file opened through Android's own file picker, never Open with): Save onto the replaced file is refused with Foundation's sentence ("This file was changed on disk after you opened it, so nothing was saved into it…"), the file on disk is untouched, Save as is offered and writes 12 pages with the mark. R19b adds a replacement **at the same size** (23,731 → 23,731 bytes, different contents): refused the same way, file untouched, Save as right. 2 of 2 replaced, 1 of 1 same size · was: **open** (R18b and R18c, tablet, 2 of 2) — Save overwrites a file that was replaced after it was opened (BUG-23's guard doesn't reach the picked file on Android)
**Steps:**
1. Open `sv-guard.pdf` through Android's picker and add a text mark.
2. Replace the file in Downloads with a different PDF. My test pushed `mixed-landscape.pdf` over it; another app, a sync client or a second download does the same.
3. Tap **Save**.

**Expected (patch 35, BUG-23):** "…changed on disk after you opened it… Nothing was saved", with the file untouched and Save as offered.
**Actual:** the card says **"Saved to sv-guard.pdf"**. The file in Downloads now holds the old document plus the mark, and the replacement is gone. That is data loss, with no question asked (screenshot `screenshots/r18/tablet-guard-changed.png`).
**Why (from the code):** the tab works on the app's own copy of the file. Foundation's SourceGuard compares against that copy, which nothing else changed. The Android host then writes the result back to the picked document without checking that the document is still what was imported.
**Fix options:**
- (a) At import, keep the document's size and last-modified time (DocumentsContract). Before writing back, compare them and refuse with Foundation's sentence if they differ.
  - Pro: cheap.
  - Con: some providers don't report a last-modified time, and a same-size rewrite within the same second slips through.
- (b) At import, keep a hash of the imported bytes. Before writing back, read the document and compare.
  - Pro: always right.
  - Con: one extra read of the file per save.
- (c) Both: (a) as a quick first check, (b) when (a) can't decide.

Recommendation: (c). Saving over someone else's newer file is the one thing this guard exists to stop.

## AT-35 · S3 · Android (host) · **fixed by Android afcbc6d, verified, closed** R19 + R19b (tablet, through the picker, 2 of 2): "This file isn't where it was opened from any more: it was moved, renamed or deleted. Nothing was saved. Use Save as…", with no exception text; Save as writes 12 pages with the mark · was: **open** (R18b, tablet) — Save onto a deleted file: refused correctly, but the message is a raw Java exception
**Steps:** open `sv-gone.pdf` through the picker, add a mark, delete the file, then tap **Save**.
**Actual:** nothing is written, and Save as then works (12 pages, with the mark). But the card reads: "Couldn't save to the original location: java.io.FileNotFoundException: No item at content://media/external/downloads/49" (screenshot `screenshots/r18/tablet-guard-gone.png`).
**Expected (patch 35, BUG-24):** Foundation's plain sentence, "…isn't where it was opened from… Nothing was saved", with Save as offered.
**Fix:** the host maps FileNotFoundException (and SecurityException) on write-back to Foundation's sentence instead of passing the exception text through. This is small, and the same place as AT-34.

## AT-33 · S2 · Foundation (save flow) / Android (picker) · **fixed in patch 36, verified, closed** R21 (run 46570801141, phone and tablet: the text is checked before the picker; no picker, no file, original untouched) · was **open** (R18b, phone and tablet) — A save refused for Tamil or emoji still leaves a new file behind
**Steps:**
1. Add a text mark holding "சுவடி 😀".
2. Tap **Save as new PDF** and choose a place in Android's picker.

**Actual:**
- The card shows the right refusal: "These letters can't be saved into the file yet: சு வ டி 😀 … Nothing was saved; remove them to save now."
- The picker had already created `Download/sv-tamil-edited.pdf`, and it stays there. The next Save as therefore became `sv-tamil-edited (1).pdf`.
- The message says nothing was saved, but a file is left in the folder. **R18c measured it: 0 bytes**, on phone and tablet. It is the empty file Android makes when a place is chosen.

**Why:** on Android the place is chosen, and so created, before the app checks the text.
**Fix options:**
- (a) Foundation runs the held-text check before asking for a place. This is the right order on every platform, and nothing is created.
- (b) The Android host deletes the document it was given whenever the write is refused or fails. This is a safety net for every refused save, not only this one.

Recommendation: (a) and (b).

## AT-32 · S3 · Foundation UI31 (patch 35) · **verified, closed** R18b on phone and tablet: four messages in a row show three at once, and none is left after 17 s — Phone: error messages pile up (four at once) and never go, covering the Open button
**Seen:** phone, app 797555c (patch 34). After three failed shares and one shared-text message, four error messages were still on screen 3+ minutes later.
They covered a third of the Home screen and the **Open a document** button, so my next open through the picker couldn't reach it (screenshot `saves/10-picker-file-not-found.png`).
**Fixed:** this is the Windows UI31 bug. Patch 35 (Reader main 4ffd755) caps messages at three and lets errors go after 15 s. Round 18 checks this on the phone and the tablet (SV-17 UI31).

## Patch 35 checks (not bugs) — rounds 18 and 18b, app 4eb6636 (Foundation 4ffd755 + D-223, Mobile UI 135eb21, P-10)
| Check | Phone | Tablet |
|---|---|---|
| BUG-19: a password file asks first and shows nothing of its pages; a wrong password says "That password doesn't open this file." and the file stays locked; the right one opens it | PASS | PASS |
| BUG-19: Properties and Find on the unlocked tab | PASS (R18c: no error; Outline isn't offered, as this file has no bookmarks) | PASS |
| D-207/D-210: Save as of a locked file stays locked, opens with the same password, has the mark; the card says so ("Saved → sv-locked-edited.pdf. The copy opens with the same password…") | PASS | PASS (file right; what the screen said not captured, see "Every save says where it went") |
| D-223: Split of a locked file keeps the lock | PASS (R18c: 12 files in `Download/at-bind`, every one encrypted, every one opens with the same password) | PASS (same) |
| D-210: Tamil and emoji in a mark are refused with the sentence naming them; plain Latin "café" saves and reads back | PASS, but a 0-byte file is left behind (AT-33) | PASS, but a 0-byte file is left behind (AT-33) |
| BUG-23: Save onto a file replaced after opening | n/a (the phone only has Save as) | R18b/c: overwritten (AT-34). **R19 (afcbc6d): PASS** through the picker |
| BUG-24: Save onto a file deleted after opening | n/a | R18b/c: raw exception text (AT-35). **R19: PASS**, plain sentence |
| Every save says where it went | PASS ("Saved → …" on the Marks sheet) | Save: PASS ("Saved to sv-guard.pdf"). Save as while a mark is selected: **nothing said** (R18d, read every 0.5 s for 6 s from the picker's return): AT-36 |
| UI31: at most three messages, and they go by themselves | PASS (3, gone by 17 s) | PASS |
| D-205: Open with and Share (from the Files app, by touch) for `.txt`, `.md`, `.html`; shared text with no file | 7 of 7 | 7 of 7 |
| P-10: Back that would leave asks first; Back on that question = Cancel (tab and mark stay); the next Back asks again; Back on the page-operation question = Cancel, nothing written | **4 of 4** (R18c) | **4 of 4** (R18d) |
| SV-12c pinch while a mark is selected | PASS: both fingers on the page (R18b failed: one of my fingers was on the Save button, not the app) | PASS: one finger on the mark's handles, one on the page, and the page still zooms out |
| D-211/D-217: Tamil page numbers | not reached: R18d pressed the desk's ⋯ but no menu was visible (the Shelf sheet was up over the desk). Round 19 puts the Shelf down first and records whether the menu is on top | same |
| Multi-file Share (two files at once) | Chuvadi isn't offered (it takes one file per share). Question for the coordinator | — |

## D-205 and P-10 checks (not bugs) — round 18-pre, run 46443515707, app 797555c
| Check | Phone | Tablet |
|---|---|---|
| Open with: `.txt`, `.md`, `.html` open in a tab with their content | PASS ×3 (text with line numbers, Markdown rendered, HTML with the "scripts … blocked" banner) | PASS ×3 |
| Share a file: `.txt`, `.md`, `.html` | not tested yet: my shell can't grant a MediaStore file to the app (AT-31 is what that showed). Round 18 shares from the Files app by touch | same |
| Shared text with no file: the "isn't a file" message, no tab opens | PASS | PASS |
| P-10: Back that would leave with an unsaved mark asks first | not reached (AT-32 messages covered Open) | PASS |
| P-10: Back on the question = Cancel (question goes, app, tab and mark stay) | not reached | PASS |
| P-10: the next Back asks again | not reached | PASS |
| P-10: Back on the page-operation question = Cancel | not reached | not reached: my script didn't press "Use current" on the Split card (fixed) |

## D-198 checks (not bugs) — patch 33, round 16
- **Page operations ask first (Bind all):** PASS on phone and tablet. "The new file will not have everything", names the file and what it
  leaves out; Continue and Cancel 44 px (phone 168 wide, tablet 80); whole card on screen. Continue → Android's folder picker → the bound
  PDF holds the desk's pages in the desk's order.
- **Redaction held:** cannot be used on either device — correct. See AT-30 for how it is said on touch.
- Merge and Split asks: not yet reached (Merge needs two files; Split's menu item not reached by my script).
- Signatures without a verdict, Excel conditional colours skipped: not exercised yet (my test files have no signature or conditional format).

## D-190 checks (not bugs) — the ask-before-closing card and Excel resize, by touch
- **Phone, close card:** PASS in R12 and 12b. Tabs sheet › × on a tab with unsaved marks → "Save the marks on sv-close.pdf? It has 2
  marks that are not saved…" with Save, Save as…, Discard, Cancel, each 80 × 44 px, whole card on screen and on top. Cancel: card
  goes, tab and marks stay. Save as…: Android's picker, `sv-close-edited.pdf` has both marks and 12 pages, the tab then closes.
  `screenshots/r12/r12-phone-excel-bind-closecard-picker.png` (third frame).
- **Tablet, close card:** PASS for behaviour in 12d (Document ▾ › Close, as frame 12d draws it — the tab has no × on the tablet):
  asks, Cancel keeps, Save as… saves and closes. Its buttons are too small: **AT-26**.
- **Excel resize by finger:** PASS on phone and tablet (column, row, reset, file unchanged). One finding: AT-25.
- **Still to do:** Discard, plain Save from the card, the "File n of m" walk with several tabs, and the last-Back question Android added.

## Questions for the coordinator (not filed as bugs)
- **Q-1 Same file opened again → new tab** — answered by the coordinator (9 Nov 07:12): Windows is the reference. Checked the shared
  code and filed the difference as **AT-12** (Android).
- **Q-R10-1 Form filling:** the Reader has no Fill form tool on any platform (greyed "until built", PHASE1-PARITY). Is form filling
  by touch expected in this release? If yes it is a feature gap for Foundation, not an Android bug; if no I'll stop listing it.
- **Q-R10-2 Tablet drag (AT-20):** does the Android chat's gesture check pass shelf → desk drag and desk reorder on the tablet in portrait?
- **Q-R10-3 `global.json` (AT-19 leftover):** check it into the repo root — recommended (a) above. Who owns it, Foundation?
- **Q-R12-1 AT-27:** is two-finger pinch meant to zoom in Mark mode on the phone (as it does on the tablet)?
- **Q-R12-2 AT-23:** Reduce file size through the picker — recommended (a); who decides, Arun?

## AT-51 · — · my test (DR-6) · **closed: my test** — Android's runs 116–118 (2ca05e1): my step navigated before Blazor had drawn Home. R30e (run 49288546448) with DR-6 waiting for Home: PASS on both tablets
**Seen:** round 29 (run 49218393608, platform/android 661e8a4: patch 44 + engine in its own process), tablet API 36, DR-6: force-stop, start,
open the Reader: for the whole 8-second watch the page box and the page on screen were both empty (16 samples of `(null, null)`).
The same check passed on the other three emulators, and on all four in rounds 27, 28 and 28b (before the engine moved out of the app).
**Not known yet:** whether the page came later (my wait was 40 s for a painted page, then 8 s), what was on screen, and whether the
engine process was up. No screenshot was taken at that step.
**R30 (run 49236843589, platform/android ba5be3c, tablet-35):** it happened again. Force-stop, start, `Blazor.navigateTo('/reader')`:
for 40 s no page painted and the 8-second watch saw nothing. The address is `/reader`, but the screen is **Home** ("Good morning…",
"Pick up where you left off: drift-doc.pdf, page 5 of 12; drift-wide.pdf, page 1"), with the two tabs restored in the top bar as "+1";
0 `.rpage` elements. Both processes were running (engine pid 13883, app 13778). Screenshots `drift/cold-restart.png`,
`drift/cold-restart-after-watch.png` (tablet-35). A person tapping the "Pick up" card would get the document back, so nothing is lost;
but the Reader screen comes up empty after a restart, where every earlier round showed the document.
**Ask (Android):** why the restored tab isn't shown when the Reader opens after a cold start, only on tablets so far, since engine step 4
(dde8f71). My lean: the restore waits on the engine's first document and the Reader renders before it's ready, then doesn't re-render.

## AT-52 · S3 · Foundation / Mobile UI (View card) · **fixed (Mobile UI f0d0a80 / patch 47), verified, closed** R31 (run 50777924861): SV-37g PASS on both tablets, zoom chips ≥ 44 px
**Seen:** tablet upright, Tools rail › View: the card opens on one tap, but its zoom chips (50%, 75%, 100%, 125%, 150%, 200%, 400%) and
"Reset" are **22 px** tall (SV-37e record; screenshot `saves/27-sv37-port-view-card.png` in round 30). The rest of the card's buttons
(Width, Page, Single…) look full height.
**Why it matters:** a finger needs about 44 px (AT-48 set 44 for the shelf tools and the Press card). 22 px chips in two close rows are
easy to miss or to hit the neighbour.
**Fix:** on touch (coarse pointer), give `.fc-chip` at least 44 px height (or 44 px tap area), as AT-48 did.

## AT-53 · S3 · Foundation (Find's search) · **fixed (patch 47), verified, closed** R31 + R31b: count shown 0.65–1.06 s after Enter on tablet-35, tablet-36 and phone-35 (was 2.1–3.1 s)
**Seen:** tablet, `doc-12p.pdf` (12 pages), Find `zephyrine`, Enter: 2 s later the count still shows "…"; by 7 s it shows "1/1" with the
match highlighted. Phones show it within 2 s; tablets did too in round 29 and earlier.
**Why it matters:** 12 small pages should search at once; on longer files the wait grows, and "…" with no highlight reads as "not found".
**Asks:** Android (and Foundation if it's the search itself): how long the engine call for Find takes on the tablets; whether search now
goes to the engine process per page. Round 30c times it (count shown, in seconds).
**R30c (fba6e6c):** the count showed after **2.14 s** (tablet-35) and **3.06 s** (tablet-36), 12 pages, one match. Phones: within 2 s.

## AT-54 · S3 · emulator key path (likely) · **open until Arun's device run (checklist step 5) — the emulator evidence now points at how my tool types, not the app**
- **R34 (run 51691052720, patch 49 + Mobile UI 5c914be):** F-03 clean on all four; F-03r 24 of 24 clean.
- **R34b (run 51691235696, same build), F-03k cross-check (Mobile UI's suggestion):** a fresh session's first Find, keys only once `dumpsys input_method`
  shows the keyboard attached (0.2 s phone, 0.43 s tablet): **clean on both**. In the same run the usual F-03, which types without waiting, doubled on tablet-36
  (`zzephyrine`). With Mobile UI's finding that the page writes nothing to the box after the first key, this fits their explanation: the emulator's first
  `input text` key arrives before the keyboard's connection to the new box exists and is re-sent when it attaches. Small sample (2 of 2); F-03k stays in every round.
- **Tally on patch 49:** F-03 (first Find of a session, no wait) 3 doublings in 10 runs; F-03r 0 in 60; F-03k 0 in 2.
- **What closes it:** Arun's real on-screen keyboard (checklist step 5) typing into the first Find of a session without a doubled letter.
- **R33 (run 51657283678):** same pattern as R32g on both: `keydown 'z'` → 'z', then 1.0–1.35 s later `keydown Unidentified` → `insertText 'z'` → 'zz', then `e`… . It happens on the **first** Find box of the session (F-03); the six reopen-and-type repeats after it (F-03r) never double. So it's tied to the keyboard's first connection to the box, not to every open. Patch 49 didn't change it.
- **R32g evidence (run 51652963698, tablet-36, F-03):** the box read `zzephyrine`. Input events: `keydown 'z'` → `insertText 'z'` (box 'z'), then
  ~1 s later `keydown Unidentified` → `insertText 'z'` (box 'zz'), then `e`, `p`, `h`… ~350 ms apart. The extra letter is the keyboard
  re-sending the **first** key as it attaches to the just-opened box. It is not a later key turned into a 'z': all of `zephyrine` follows it.
  The first key took ~1 s to settle, where the others took ~0.35 s. F-03r's six repeats on the same build were clean on both emulators.
- **Lean for Mobile UI / Foundation:** look at what the box does when it gets focus and the keyboard connects (a value write or a re-render
  of `.rfind-box` between the first key and the keyboard's connect would make Gboard commit its composing text again).
**R31c (run 50824093343, phone-36 + tablet-36, platform/android 7f629f8 / Mobile UI d51ec3f), Mobile UI's readings:** no doubling
this time in 12 good attempts (F-03 on both, F-03r 3 + 5). In every attempt my keys reach the box as `keydown "Unidentified"` →
`beforeinput insertText "z"` → `input insertText "z"`, one per letter, **`isComposing` false and no composition events at all**
(the emulator's `input text` path). So the composition-recommit cause can't show up through my typing as it is now; a doubling seen
through this path would have to come from somewhere else. The other 4 F-03r attempts were my step: opening Find again toggled it
shut, so the keys went to the page (`keydown` on BODY); fixed (Find must be open and focused before typing).
Mobile UI's lean (composition during Blazor's `oninput` write-back) is about the on-screen keyboard: the real-device checklist's
step 5 types into a just-opened Find box with it, which is the reading that counts. Still open; I keep F-03r in every round.
**Earlier lean withdrawn:** Mobile UI showed AT-54 predates 12d8515 (docs/mobile-ui/for-android-test/AT-54.md), so it isn't the key hold.
**R31 (run 50777924861, platform/android 9383869: patch 47 with M-36, Mobile UI f0d0a80 with 12d8515):** phone API 36, `command("Find")`,
1.5 s later type `zephyrine` one key every 0.25 s: the box holds **"zzephyrine"**, 0/0, page stays on 2. phone-35 and tablet-36: "zephyrine", 1/1.
So patch 47's M-36 didn't cure it, and it now shows on the phone shell. **My lean on the cause:** Mobile UI's 12d8515 ("a tap on Find or the command
bar holds keys typed before the box has the focus") is in this build: if the first key is both held for replay and also reaches the box once
it has focus, it arrives twice. Only the first letter doubles, which fits. **Ask (Mobile UI, with Foundation):** check the replay against a key
that the box also received.
**Seen:** tablet API 36, Reader on `doc-12p.pdf`, tap the rail's **Find**; 1.5 s later type `zephyrine` one key every 0.25 s. The Find box
holds **"zzephyrine"**, the count reads 0/0 and the page stays on 2 (F-03, run 49288546448). tablet-35, same steps: "zephyrine", 1/1, page 3.
**Likely related:** Foundation's patch 47 piece 9 (6e162f7, M-36): "the Find box's focus never replaces letters typed while it reads the
selection" and the WT-33 type-ahead that holds keys while the box opens: a held key put in and also delivered would double.
**Ask (Foundation):** whether piece 9 covers it; I'll re-run F-03 on the build that carries patch 47.

## AT-55 · S2 · Foundation (shell switch keeps the page) · **CLOSED R33 (run 51657283678, patch 49): 10 of 10 shell switches kept page 5 on all four, still page 5 after 10 s, same process**
**R32b (run 51023931822, platform/android cedc50d):** phone API 36, `win-doc.pdf` on page 5, display resized to "wide (like a tablet
half)" (the tablet shell): **page 1**; back to full (phone shell): page 1. **Same process throughout** (pid 4317 before and after), no
system dialog. So the app itself resets the page; it isn't a restart or the launcher stall. On tablet-35 in R32: half (still tablet shell)
kept page 5; third (phone shell) went to page 1. The page is lost exactly when the shell changes.
**My part, said plainly:** D-07b passed in every round before 32 because it started on page 1: my step to go to page 5 didn't move
the page, so "same page" was never really tested. This isn't known to be new in patch 48; it may always have been there. The window
check now scrolls the pages' own scroller, checks the page box says 4–6 first, and reports a setup failure if it doesn't.
**Why it matters:** splitting the screen, unfolding a foldable or rotating a small tablet past 600 dp throws a person back to page 1.
**Ask (Mobile UI with Foundation):** keep the reading position (tab, page and scroll) across the phone ↔ tablet shell switch.
**R32c (run 51034173945, all four, real page-5 start):** phone-36: wide (tablet shell) → **page 1** at 4 s, then full (phone shell) →
page 5 again, same pid 4384. phone-35: 4 then 5. tablet-35 and tablet-36: half 5, third (phone shell) 6, full 6. So far: lost on
3 of 10 shell switches (R32 tablet-35 third; R32b phone-36 wide, stayed lost; R32c phone-36 wide, came back at the next resize),
never on a same-shell resize, always in the same process. The window check now also reads the page again 10 s after each resize, to
tell a slow settle from a real loss.
**Seen:** round 32 (run 51003702862, platform/android cedc50d, patch 48), tablet API 35, window suite D-07b: `win-doc.pdf` open on page 5; resize
to half: page 5; resize to a third: **page 1 of 12**; back to full: page 1. Screenshot `window/size-third.png` (tablet-35): the Reader on page 1,
one tab, with a "Pixel Launcher isn't responding" dialog over it. The same check passed on the other three and in every earlier round.
**Not known:** whether the app was restarted under the launcher's stall (that would bring the session back on page 1) or the resize itself
reset the page. **Next:** round 32b re-runs the window suite on tablet-35 and records the app's process id before and after each resize.

## AT-56 · S4 · Foundation (shared Ui, the damaged-file page) · **Arun chose (a) (D-262, 25 Dec 02:55 IST); fix on platform/foundation d00c8ffc (patch 50 piece 2); re-test with R-01a when Android pins it** — R32d (run 51607833956, phone-36 + tablet-36), screenshots robust/04-not-a-pdf, 05-empty
- **What I saw:** a 0-byte file (`empty.pdf`) and 40 KB of random bytes (`not-a-pdf.pdf`) both get the same page as a truncated PDF:
  "This PDF is damaged. Chuvadi couldn't read this file, maybe because a download or copy didn't finish. Chuvadi can try to rebuild
  it as a new copy." with **Try to repair (new copy)**. Neither file is a PDF that can be rebuilt, so the words and the button promise
  something that can't happen. The app doesn't crash and stays usable (R-01 passes for all four files).
- **Options:**
  - (a) Tell the three cases apart: an empty file gets "This file is empty", a file with no `%PDF` header gets "This isn't a PDF".
    Both show only Close this tab. Damaged PDFs keep today's page.
    - Pros: the words are true, and there's no button that can't work.
    - Cons: two more messages to word and test; the header check has to allow the junk bytes some files have before `%PDF`.
  - (b) Keep one page, but word it for all three ("Chuvadi couldn't read this file") and offer Repair only when the file starts like a PDF.
    - Pros: smaller.
    - Cons: says less about what's wrong.
  - (c) Leave it.
    - Pros: no work.
    - Cons: the Repair button on an empty file is a dead end.
- **Lean: (a).** It's a desktop issue too, since the page is shared Ui. I'll re-run R-01 against the fix.

## AT-57 · S3 · Mobile UI (recovery banner on touch) · **CLOSED R34 (run 51691052720, Mobile UI 5c914be pinned by Android c5c0f8fc): × 44 × 44 on both phones, 45 × 45 on both tablets**
- **What I saw:** `bad-page-flate.pdf` (page 2's content can't be decoded) opens with the banner "Some pages of this file couldn't be read.
  Try recovery ×". The × that dismisses it measures **17 × 17 px** on the phone and on the tablet, well under the 44 px touch rule.
  Screenshot `screenshots/r32e-phone-recover-banner.png`.
- **Same box on patch 50's missing-engine bar:** its Hide uses the same `.rrecover-x`. That bar never shows on Android (R-01e), so it only
  matters on the desktop and Linux touch screens.
- **Fix:** Mobile UI 80352cff (mobile.css) gives `.rrecover-x` a 45 × 45 box on phone and tablet, with the icon drawn as before. Mobile UI found
  it first, from patch 50's bar. My check R-01x judges it when Android pins a Mobile UI head that has 80352cff.


## AT-58 · S3 · Android host + Foundation (Save as with nothing to save) · **open: for Android and Foundation (lean below)** — R33 (run 51657283678), tablet-36, SV-21e
- **R34c (run 51722790097, the round 34 build): reproduced 2 of 2, phone-36 and tablet-36** with SV-39 (a new file, an empty text box, Save as new PDF): the picker opened, `Download/sv-nothing-edited.pdf` was left at **0 bytes**, and the app said nothing. So it isn't tablet-only or tied to the locked file. SV-39 judges the fix in every round.
- **What I saw:** on the unlocked `sv-locked.pdf`, the Marks card read "1 text · 0 shapes · 0 images — **Nothing to save** — no redactions,
  shapes, images or text." (the text box had no words: that part was my step, now checked and retried). Pressing **Save as new PDF** still
  opened Android's file picker. The picker made `Download/sv-locked-edited.pdf`, and the app then wrote **nothing**: the file is **0 bytes**,
  and the app said nothing. An empty file is left behind with a real-looking name. Screenshot `screenshots/r33-tablet36-nothing-to-save.png`.
- **Why it matters:** on Android the picker creates the file before the app writes to it. Any save that stops after the picker leaves an empty
  file, and someone may later open it, send it, or think the edit was kept.
- **Options:**
  - (a) **Grey out Save as new PDF while the card says Nothing to save,** and say why if it's pressed.
    - Pros: the picker never opens, so no file is made; it matches what the card already says.
    - Cons: shared Ui change; desktop behaves the same, which is fine.
  - (b) **Android: if a save stops after the picker, delete the empty file it made** (`DocumentsContract.deleteDocument`) and say "Nothing was saved".
    - Pros: covers every save that stops, not just this one.
    - Cons: host-side work.
  - (c) Save an unchanged copy (keeping the lock) when there's nothing to add.
    - Pros: the picker's file gets content.
    - Cons: the user may think the mark was saved; it wasn't.
- **Lean: (a) and (b) together.** (a) stops this case at the start; (b) is the safety net for any other save that stops after the picker.
  I'll add a check that a stopped save leaves no 0-byte file.
