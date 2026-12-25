# Android Test — results

Every case from TEST-PLAN.md: **PASS** / **FAIL** / **PENDING** / **BLOCKED**, with evidence (run id › artifact › file).
Runs: [R1 42518447149](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42518447149) (Foundation 839d39d +
Mobile UI 95b9d79 + Android 7ec8017; cancelled after the API 35 jobs proved AT-03) ·
[R1b 42526285949](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42526285949) (same refs; suites on the AT-03 test-only Release).

## 1. Build and package
| # | Case | Result | Evidence |
|---|---|---|---|
| B-01 | Clean compose + restore + Release publish | **PASS** — 0 errors, 0 warnings, 139 s publish | R1 › audit › publish-release.txt |
| B-02 | Debug x64 build | **PASS** — 0 errors, 0 warnings | R1 › audit › build-debug.txt |
| B-03 | Manifest | **PASS** — minSdk 35, targetSdk 36, not debuggable, `allowBackup=false`, `fullBackupContent=false`, data-extraction rules excluding everything, no cleartext attribute | R1 › audit › badging.txt, manifest-xmltree.txt |
| B-04 | Permissions | **PASS** — only `in.chuvadi.reader.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` (AndroidX's own signature permission); no INTERNET, no storage | R1 › audit › audit.json |
| B-05 | App id placeholder | **PASS** — `in.chuvadi.reader`; FileProvider authority `${applicationId}.files` | badging.txt |
| B-06 | Signing | **PASS** — APK v2/v3 signed with the SDK debug key ("Android Debug"); no keystore in the repo | apksigner.txt |
| B-07 | Size | **RECORDED** — `.aab` 41.96 MB; universal `.apk` 42.34 MB; Play download (bundletool, per device) arm64 **24.97 MB**, x86_64 25.54 MB. ABIs: arm64-v8a and x86_64 only (no 32-bit) | sizes.txt, download-size.txt |
| B-08 | AOT / ReadyToRun | **RECORDED** — Mono runtime, **profiled AOT** (`RunAOTCompilation=true`, `AndroidEnableProfiledAot=true`, MAUI's default startup profile), partial trimming (`SdkOnly`), assembly store. Chuvadi assemblies' AOT images are 4–14 KB each, i.e. the default profile precompiles almost none of Chuvadi/Core/Ui: their code is JIT-compiled at run time. Startup numbers (S-01…) decide whether this needs an option | msbuild-props.json, apk-contents.txt |
| B-09 | No third-party code | **FAIL → AT-01** — AndroidX (×25), Google Material, Kotlin stdlib, kotlinx coroutines/serialization ship as MAUI dependencies; not in the notices. Everything else: .NET, MAUI, Chuvadi, LiPicons. Dex package listing re-run in R1b (script path bug in R1) | assemblies.txt, AT-01 |
| B-09b | Unused components | **FAIL (S4) → AT-02** — Essentials activities/receivers/provider in the manifest | AT-02 |
| B-10 | Licences | PENDING — in-app Licences page check runs in the function suite; notices gap is AT-01 | |
| B-11 | Play data safety | **FAIL (wording) → AT-01** — answers ("no data collected") match the package (no INTERNET, backups off); the basis line about libraries is wrong | PLAY-DATA-SAFETY.md |
| B-12 | **Release package starts** | **FAIL → AT-03 (S1)** — crashes at every launch (trimmed seam constructors) | R1 › results-*-api35 › dropbox.txt |

## 2. Startup — **Release** (R4e, run 42741617577; Foundation f88f9ef + Mobile UI d34d542 + Android d134c74), API 36
The as-built Release `.apk` (profiled AOT, as shipped). 12 runs each after one discarded warm-up; device-clock ms from
ActivityTaskManager's launch. "UI painted" / "page 1 painted" come from an in-page probe (the emulator images are userdebug, so the
Release WebView is inspectable there; it isn't on a user build).
| Emulator | Cold → first frame | Cold → UI painted | Warm → first frame | Hot → first frame | Cold Open with → first frame | Cold Open with → page 1 painted |
|---|---|---|---|---|---|---|
| Phone (pixel_7) | **1,045** (worst 2,601) | **1,562** (worst 4,318) | **149** (worst 275) | **157** (worst 280) | **1,155** (worst 1,246) | **3,920** (worst 4,314) |
| Tablet (pixel_tablet) | **1,607** (worst 2,601) | **2,215** (worst 3,918) | **241** (worst 402) | **264** (worst 463) | **1,494** (worst 1,786) | **6,028** (worst 6,516) |
Against Debug (R1): cold UI −27 % phone / −23 % tablet; cold first page −7 % / −15 %. Warm "UI painted": no valid sample (the
probe always arrived after the paint — reported as upper bounds in `warm.json`). x86_64 emulators with a software GPU on shared
runners: compare between rounds, not with a phone in the hand. Cold first page is the slow spot → **AT-14**.

**Preliminary, Debug x64 build of the same composition (JIT, no AOT, not what ships), API 36, 12 runs, device clock, ms:**
| Emulator | Cold → first frame | Cold → UI painted | Warm → first frame | Hot → first frame | Cold Open with → first frame | Cold Open with → page 1 painted |
|---|---|---|---|---|---|---|
| Phone (pixel_7) | 1,488 (worst 1,616) | 2,144 (worst 2,318) | 138 (worst 198) | 109 (worst 186) | 1,582 (worst 1,696) | **4,232** (worst 4,782) |
| Tablet (pixel_tablet) | 1,933 (worst 2,244) | 2,864 (worst 3,132) | 220 (worst 485) | 171 (worst 335) | 2,111 (worst 2,432) | **7,080** (worst 7,897) |
Warm "UI painted" had no valid sample (probe arrived after the UI each time; recorded as upper bounds). Emulators are x86_64 with
software GPU on shared CI runners: compare between rounds, not with a phone in the hand. Evidence: R1 › results-*-api36 › startup-debug.

## 3. Design (R1, API 36, Debug build — the look is identical to Release)
| # | Case | Result | Evidence |
|---|---|---|---|
| D-01 | Every screen × 5 themes × portrait/landscape, phone and tablet | **DONE** — 140 phone and 140 tablet screenshots, every screen reached | R1 › results-*-api36 › design/*.png |
| D-02 | 12d tablet Read | **PASS** (rail heading shows the mode name per D-111; extra "More view options" per D-113) | screenshots/r1/12d-vs-app.png |
| D-02 | 12e tablet Mark | **PASS** with the desktop's larger markup set; Save pinned at the rail foot (D-112) | 12e-vs-app.png |
| D-02 | 12f tablet Arrange portrait | **FAIL → AT-04, AT-05** | 12f-vs-app.png |
| D-02 | 12g phone Read | **PASS** | 12g-vs-app.png |
| D-02 | 12h phone Mark | **PASS** | 12h-vs-app.png |
| D-02 | 12i phone Arrange | **FAIL → AT-04** | 12i-vs-app.png |
| D-02 | 12j phone Protect + View sheet | **PASS** (rows 44 dp; Box not pre-selected as drawn — S4, noted only) | 12j-vs-app.png |
| D-03 | Touch targets ≥ 44 dp | **FAIL → AT-06** | design/*.layout.json |
| D-04 | Sideways overflow | **PASS** — 0 px on every screen, both orientations | design/summary.json |
| D-06 | Themes / system bars | **FAIL → AT-08** (system bars stay cream) | screenshots/r1/themes-phone-home-mark.png |
| D-10 | Theme by a real Settings tap, kept after restart | **PASS** phone (R1c); tablet result was a test-tool error (taps not rotated), re-run R2 | R1c › function |

## 4. Function — R2 (run 42533545934: Foundation 053e8e4 + Mobile UI 770bfdf + Android b731cfe), API 36, Debug fallback
The shipped Release can't run (AT-03), and R2's test-only rooted Release didn't produce a package (its publish log stops after
the AOT step; to look at), so these ran on the Debug x64 build of the same composition. Results apply to the look and logic, not
to Release-only behaviour (trimming, AOT).
| # | Case | Phone | Tablet |
|---|---|---|---|
| F-01a | Home Open → system picker (DocumentsUI) → picked file opens | **PASS** | **PASS** |
| F-01b | Share to Chuvadi | test tool (am grant), fixed for R3 | same |
| F-01c | Open with | **PASS** | **PASS** |
| F-17 | Single instance (one activity after three arrivals) | **PASS** | **PASS** |
| F-02 | Next page (phone: real swipe; tablet: Next page) | **PASS** | **PASS** |
| F-03 | Find "zephyrine" | typing cut by the test's burst ("zene"), re-run R3 | **FAIL → AT-09** (1/1 but match not shown) |
| F-11a/b | Print → Android dialog → Save as PDF; vector check | not reached (test: a toast covered the button), R3 | same |
| F-11c | No-print PDF: Print refused with the reason | **PASS** ("This file's permissions don't allow printing.") | **PASS** |
| R-02a | Owner-password-only AES-256 PDF opens without a prompt | **PASS** | **PASS** |
| F-10 | User-password AES-256 PDF asks for the password (B-07 in Foundation f1e4126) | **PASS** | **PASS** |
| F-14 | Rotation keeps document, page, process | **PASS** | **PASS** |
| F-15 | Process death → tabs restored | **PASS** | **PASS** |
| F-16 | Trim-memory levels → alive, responsive | **PASS** | **PASS** |
| D-10 | Theme by a real Settings tap, kept after restart | **PASS** | **PASS** |
| D-08 | On-screen keyboard: Find field stays above it | **PASS** (innerHeight 839 → 527) | **PASS** |
| F-12 | Back closes the open sheet/card, same screen | **PASS** | **PASS** |
| R-10 | No crash / ANR / uncaught page error | **PASS** | **PASS** |
| B-12 | As-built Release starts | **FAIL → AT-03** (3 of 3 crash, R1c and R2) | same |

### R3 / R3b (runs 42537723474, 42539596914; same refs, Debug fallback)
| # | Case | Phone | Tablet |
|---|---|---|---|
| F-01b | Share to Chuvadi → new tab | **PASS** | **PASS** |
| F-03 | Find "zephyrine" (one key per 250 ms) | **PASS** (R3, R3b: 1/1, page 3) | R3 **FAIL** (typed "zphyrine" → AT-10); R3b **PASS** |
| F-03b | Fast typing: Find box vs plain field | **FAIL → AT-10** ("burtwordt", "butot") | **FAIL → AT-10** ("butwort", "butest") |
| F-11a/b | Print → Android dialog → Save as PDF; output vector | **PASS** (R3c run 42541494724: 12 pages, 40,561 chars of text, **0 images**, Find marker present) | dialog reached in R3/R3b; R3c's tap on the card button missed (test selector) — tablet printing still to re-run |
| F-15 / F-15b | Tabs back after a background kill | **FAIL → AT-11** (11 of 11 lost) | **PASS** (11 of 11) |
| R-02a | Owner-only AES-256 file renders | R3, R3b: laid out, page 1 not rendered within 40 s — watching | **PASS** |
| everything else in the R2 table | | **PASS** again | **PASS** again |

## 5. Robustness — R4 (run 42543057904) and R4b (run 42546917921; Foundation 053e8e4 + Mobile UI 770bfdf + Android b731cfe; API 36, Debug fallback)
| # | Case | Phone | Tablet |
|---|---|---|---|
| R-01 | Truncated / broken-xref / random bytes / 0-byte "PDF" | **PASS** — "This PDF is damaged … Chuvadi can try to rebuild it as a new copy"; no crash; app usable | **PASS** |
| R-03 | 600-page PDF: first page | **PASS** 1.6 s, PSS 262 MB | **PASS** 2.2 s, PSS 258 MB |
| R-03b | 600-page PDF: jump to the end, last page renders | **PASS** 0.2 s | **PASS** 0.3 s |
| R-03c | 6000 × 6000 px image page (28 MB file) | R4 **not painted in 90 s**; R4b **PASS** 4.5 s → **AT-13** | R4 **PASS** 3.9 s; R4b **not painted in 120 s** → **AT-13** |
| R-03d | Next document opens after the heavy page (R4b) | **PASS** | **PASS** |
| R-04 | DocumentsProvider URI (`com.android.externalstorage.documents`) | R4b **PASS** | **PASS** |
| R-05 | Airplane mode: start + open a PDF | **PASS** | **PASS** |
| R-06 | en-IN / ta-IN / hi-IN system locale (R4b) | **PASS** ×3, no overflow | **PASS** ×3 — the date follows the locale ("திங்கள் 9 நவ. 2026", "सोमवार 9 नव॰ 2026"); the greeting stays English + Tamil by design |
| R-07 | Fresh install (data cleared): first-run box, no samples, no name (R4b) | **PASS** ("Open your first document") | **PASS** |
| R-10 | No crash / ANR in the suite (Debug) | **PASS** — the 4 FATAL lines in the log are the as-built Release launches before the suite (AT-03); logcat is now cleared before the suites | **PASS** (same) |

## Round 4d (run 42739175820; Foundation f88f9ef + Mobile UI d34d542 + Android d134c74)
Compose note: `P-08-path-labels.patch` (Android proposal) no longer applies either way on f88f9ef — Foundation took P-08 in its own
form; skipped and reported. Android is rebasing.
| # | Case | Result |
|---|---|---|
| B-12 | As-built Release starts (AT-03) | **PASS** — 0 crashes, 3 of 3 first frames, phone API 35, phone API 36, tablet API 36 |
| F-13 | D-105 gate, stock API 35 (WebView 124.0.6367.219) | **PASS** — "One small update first … needs version 128 or newer. On this device it is version 124.0.6367.219 … free from Google Play"; app alive, no crash |
| F-13b | API 36 (WebView 133): no update screen | **PASS** |
| F-04, F-06, F-07, F-11d, F-03c/d | Markup, forms, redaction, print card, typing in other fields | test tool didn't reach the controls (a Mark tap landed in the system image picker; redaction drag drew 0 boxes; sheet selector) — diagnostics added, R4e |

## Round 5 — re-verification on the Android handoff (run 42746209649; Foundation f88f9ef + Mobile UI c5c0b7e + Android 9ce073b; **Release**, API 36)
Compose: clean (no skipped patches). Build 0 warnings; `.aab` 42.6 MB, Play download (arm64) 25.3 MB.
| Bug | Result |
|---|---|
| AT-02 Essentials components | **verified** — gone from the manifest |
| AT-03 Release launch | **verified** — 0 crashes, 3 of 3 first frames (phone, tablet) |
| AT-04 desk header on touch | **verified** — name + `···` only |
| AT-05 tablet portrait `Document ▾` | **verified** |
| AT-06 touch targets | **still open** (unchanged sizes) |
| AT-07 path labels | **verified** — none on any screen |
| AT-08 system bars follow the theme | **verified** through a real Settings tap (`screenshots/r4/r5-at08-night-theme.png`). The design sweep sets themes from the page only, which the host doesn't see — so its cream bars aren't evidence |
| AT-09 Find brings the match into view | phone **PASS**; tablet **still open** |
| AT-10 typed keys kept | **verified** — Find box and Library search, burst and slow |
| AT-11 tabs after a background kill | **verified** — 11/11 phone and tablet |
| AT-12 same file → same tab | **still open** (4 → 5 tabs) |
| AT-13 heavy image page | **PASS this run** (1.7 s both); intermittent, repeating |
| AT-15 markup by touch | **still open**; shapes fail the same way (pointer goes to the desk) |
Other cases this round: Find 1/1 on page 3 (phone), D-08 keyboard, F-12 Back, F-16 trim-memory, D-10 theme persists, R-01 damaged
files, R-03 600 pages, R-04 provider URI, R-05 airplane, R-06 locales, R-07 fresh install, R-10 no crash — all **PASS** on Release.
F-14 phone "page moved 1 → 3 on rotation": the before-state was read while the reopened tab was still restoring its last page (3);
test timing, not filed. Tablet print card button and F-06/F-07 saves still not reached by the tool (AT-15 blocks markup).

## Round 8 — re-verification (run 42802779369; Foundation 741930b + Mobile UI 2b29227 + Android 7c8e2d8; **Release**, API 36)
As-built Release: 0 crashes, 3/3 first frames (phone, tablet).
| Item | Result |
|---|---|
| AT-06 touch targets | original table **fixed**; a second list of tablet content controls (and the desk name field) still under 44 dp — see BUGS |
| AT-09 Find brings the match into view | **verified** phone and tablet |
| AT-12 same file → same tab | **verified** (4 tabs stay 4) |
| AT-13 heavy image page | **5/5 phone, 5/5 tablet** (22/22 since the fix) — verified |
| AT-15 markup by finger | shapes **PASS** (phone + tablet), redaction box draws (tablet), text box is created; caret not in it → **AT-17** |
| Page-box drift | tablet box says 2 with page 3 on screen after Find → **AT-16**; own check from R8b |
| F-11 printing, phone | **PASS** again: Android dialog → PDF, 12 pages, 40,561 chars, 0 images |
| F-11d print card → Android print dialog, tablet | **PASS** (first time the tool reached it); vector check of the tablet file in R8b |
| AT-10 / AT-11 / F-15b ×10 / F-03b | **PASS** again |
| F-06 forms, F-07 redacted copy saved, F-09 Save | not conclusive (tool: selection handles from my own long-press, phone Redact selector); re-run R8b |

## Round 8b (run 42807280851; same refs as round 8)
| Item | Result |
|---|---|
| Page-box check (`drift.py`) | cold open, second document, reopen, rotation: **PASS** phone and tablet. "Move to page 5" and "restart" steps were test-script errors; corrected for round 9 |
| AT-16 tablet page box after Find | **FAIL again** (box 2, page 3 on screen) |
| AT-17 text box caret | first tap: box without caret (**FAIL**); second tap on the box: caret, keyboard, typing correct (**PASS**), phone and tablet |
| Shapes by finger; redaction box by finger (tablet) | **PASS** |
| Printing, phone: vector | **PASS** (12 pages, 40,561 chars, 0 images) |
| Print card → Android print dialog, tablet | **PASS**; the tablet's saved file still not checked (script) |
| **Not verified yet** | Save / Save as with the saved file read back (markup, form value, redacted text gone), form filling by touch, Arrange drag and save. My script didn't complete these: on the phone the text-box property sheet covered the Save button; my test grant was read-only so in-place Save had nowhere to write; the form tap missed the field. No app fault shown or ruled out |

## Round 9 / 9b (runs 42867016981 and 42875987375; Android 8f173c9 + Foundation dd59362 + Mobile UI 3ecbc75; **Release**, API 36)
Built with SDK 10.0.403 pinned (10.0.404 breaks the clean build → AT-19). 0 warnings. As-built Release: 0 crashes, 3/3 launches.
The save suite opens **writable** files through the system picker, changes them by touch and reads the saved files back; it ran on
the Release as built and on a test-only build with the host's save pickers switched on.
| Case | As built | Pickers switched on (test-only) |
|---|---|---|
| Open through the system picker | **PASS** phone, tablet | **PASS** |
| Text box typed (after the second tap, AT-17) | **PASS** phone, tablet | **PASS** |
| **Save in place** (tablet): the picked file now holds the text | **PASS** — "Saved to sv-text.pdf", text read back | **PASS** |
| **Save as new PDF** | **FAIL → AT-18** (no picker, no file) | tablet **PASS**: rectangle in the new file (page 1 has the stamped mark), 12 pages; original untouched. Phone: not reached — the selected mark's sheet covers the Save button and my script couldn't dismiss it |
| Form values kept through a Save as (patient Ravi, ward Cardiac) | FAIL → AT-18 | tablet **PASS** |
| **Form filling by touch** | **not offered**: the Reader has no Fill form tool yet (greyed "until built" on every platform, PHASE1-PARITY); filled values are displayed (**PASS**) | same |
| Redaction box by finger | **PASS** phone, tablet | **PASS** |
| **Save redacted copy** | **FAIL → AT-18** | tablet **PASS**: heading gone from the page content and text, body and other pages kept, original untouched |
| Arrange: long-press drag two pages to a desk, reorder | phone **PASS** (both); tablet **FAIL → AT-20** | same |
| **Bind** the desk to a PDF | **FAIL → AT-18** | not reached (phone second pass lost the picker folder; tablet has no pages on the desk) |
| Print → Android dialog → PDF | **PASS** phone and **tablet** (first time): 12 pages, 40,550 chars, 0 images | **PASS** |
Other suites (R9): page-box check 6/6 phone; tablet 5/6 — the box always matched the page on screen, but four taps on Next page
moved three pages (twice now; looking at whether a tap is dropped). Function 19/19 phone; tablet fails only AT-16 (box 2 after Find)
and my old print script. AT-13 5/5 phone (5.5–5.7 s), 5/5 tablet (10.0–11.2 s). Touch targets: unchanged from round 8.

## Round 10 / 10b / 10c (runs 42938865447, 42948523807, 42951440189; Android ce890a6 + Foundation 07ed3ca + Mobile UI 8699719, Release, API 36)
Build from clean on SDK 10.0.403 + workload set 10.0.403: 0 errors, 0 warnings; `.aab` 42.75 MB, `.apk` 43.13 MB; as-built Release
launches with 0 crashes on phone and tablet.

| Area | Phone | Tablet |
|---|---|---|
| Save suite (files read back) — see the AT-18 table in BUGS.md | redacted copy, Flatten, print PASS; Save as new PDF blocked (AT-22); password, Bind, Reduce not proven | Save, Save as, form values, redacted, password, Flatten, rotated, print, Bind all PASS; Reduce not proven |
| AT-17 caret in a new text box | PASS (10b) | PASS (10, 10b, 10c) |
| AT-16 own check + drift suite | 7 of 7 | 7 of 7 |
| Rotated page (/Rotate 90) | shown turned, 1123 × 794 | shown turned, 596 × 421; mark saved in place, rotation kept |
| Excel grid + value bar (H-23) | 4 cells, headers, tab "Data"; A2 → "Chuvadi XLSX test cell" | same |
| Arrange drag / reorder | 2 of 2 dragged, reorder 1 of 1 | 0 — AT-20 (other route works) |
| Touch targets (AT-06) | 42 of 42 | 30 of 30 |
| Regression: function | 19 of 19 | 17 of 19 (the two are my old print step; print is covered and passes in the save suite) |
| Regression: design | all pass | all pass |
| AT-13 large image page | 5 of 5 (5.6–6.3 s) | 5 of 5 (8.1–8.5 s) |
| Cold Open with → page 1 (trace build, median) | 5,150 → 4,074 ms | 7,572 → 9,149 ms (AT-14) |

**Round 10c phone leg:** hung inside the emulator step for over an hour (the 10b phone leg took 20 minutes) and I cancelled it;
no results came back. The 10c changes it carried (putting the mark card away, password fields one at a time, folder picker for
Bind) are therefore unproven on the phone. One run, read, not retried.

## Round 11a / 11 (runs 43748557072 on Android 070af93; 43755713592 on Android a2c022c = 39a623b, Foundation 57a63c5 patch 27, Mobile UI 5a49864; Release, API 36)
Build from clean with the repo's `global.json`: 0 errors, 0 warnings, runtime pack 10.0.14; `.aab` 42.75 MB, `.apk` 43.13 MB;
as-built Release launches, 0 crashes.

| Area | Phone | Tablet |
|---|---|---|
| AT-22 Save as with the mark card up | PASS, 3 of 3 saved and read back | n/a (card is beside the page) |
| AT-20 shelf drag + desk reorder (portrait) | not reached | PASS 2 of 2, 1 of 1 |
| AT-21 Bind message | not reached | PASS ("Bound 1 desk into Download/at-bind") |
| Save suite | 8 of 18: device stopped answering after the third Save as | 27 of 30: Reduce file size → AT-23; two n/a |
| Pinch out / in | not reached | PASS (page 596 → 1,907 → 596 px wide) |
| Mark by finger at that zoom, saved | not reached | PASS, within 0.1 pt of where it was drawn |
| Drift suite incl. AT-16 | not reached | 7 of 7 |
| Function | 19 of 19 | 17 of 19 (my old print step; print passes in the save suite) |
| Design / touch targets | 42 of 42 | 29 of 30 (two shelf tools 43 dp — AT-06) |
| AT-13 | not reached | 5 of 5 (5.1–5.8 s) |
| As-built cold start → ready (12 runs, median) | 2,212 ms | 2,650 ms |
| As-built cold Open with → ready | 5,036 ms (worst 5,430) | 5,370 ms (worst 6,279) |
| Trace build, cold Open with → page 1 painted | 4,586 ms | 6,505 ms |

"Warm ready" in `startup.py` records nothing (n = 0) on both: my probe, not the app; warm first frame is 305 ms on the tablet.

## Round 11c (run 43768598611, Android c6ce38b + Foundation 87f95c0 (patch 28) + Mobile UI cbdef77; Release, API 36)
Build clean (0 warnings), 0 crashes. (I first labelled this run "12"; the coordinator's round 12 is the patch 29 head.)

| Area | Phone | Tablet |
|---|---|---|
| Save suite | 13 of 25 — redacted copy and password copy PASS; the rest not reached (my picker step, fixed) | 40 of 43 — Reduce file size = AT-23, two n/a |
| Pinch, mark at a zoom | not reached | PASS (0.1 pt) |
| AT-20 drag and reorder, AT-21 message | not reached | PASS |
| Drift suite | 6 of 7 — **Find lands on page 4, not 3: AT-24** | 6 of 7 — after a forced stop and restart no page was on screen within 40 s (once; tabs-restored checks F-15, F-15b pass; to repeat) |
| Function | 18 of 19 — rotation check read "page 1" before, "page 3" after (my sample was taken before the page turn settled; to repeat) | 17 of 19 (my old print step) |
| Design / touch targets | 42 of 42 | 30 of 30 |
| AT-13 | 5 of 5 (3.9–4.1 s) | 5 of 5 (6.6–7.2 s) |
| Device health after every save case | normal throughout | normal throughout |

## Round 12 / 12b / 12c / 12d (12c 43851708067, 12d 43854550313; runs 43840270286 and 43847609716, Android 04c052a + Foundation 71754e1 (patch 29) + Mobile UI ca152c4, Release, API 36)
Build from clean: 0 errors, 0 warnings, repo `global.json` (SDK 10.0.403, workload set 10.0.403). As-built Release: 0 crashes.

| Area | Phone | Tablet |
|---|---|---|
| Save suite (12b) | 33 of 38 — fails: Reduce (AT-23), reset control size (AT-25), two of my own zoom checks; one n/a | 29 of 37 — fails: Reduce (AT-23), reset size (AT-25), lost first key ×2 (AT-10 note), close card not reached ×2; two n/a |
| AT-21 Bind message | PASS | PASS |
| AT-20 drag, reorder, Bind all | PASS | PASS |
| Close card by touch (D-190) | PASS (asks, 44 px buttons, Cancel, Save as…) | PASS for behaviour (12d); buttons 30 px high — AT-26 |
| Excel resize by finger (D-190) | PASS | PASS |
| Pinch out | PASS (388 → 1,242 px) | PASS (596 → 1,907) |
| Mark at a zoom, saved in place | at zoom 1: PASS (0.4 pt, 12c); at a pinched zoom not shown yet — AT-27 | PASS (0.1 pt) |
| Pinch while in Mark mode (12e, clean case) | zooms out but draws a rectangle and won't pinch back — AT-27 | zooms out and in but draws a rectangle — AT-27 |
| Pinch in Read mode (12e) | PASS, out and in, no mark | PASS |
| Text box typing (11 keys) | whole, 2 of 2 | first key lost 3 of 4 — AT-10 reopened |
| Drift suite incl. AT-16, AT-24 | 7 of 7 | 7 of 7 |
| Function | 17 of 19 (my old print step; print passes in the save suite) | 17 of 19 (same) |
| Design / touch targets | 42 of 42 | 30 of 30 |
| AT-13 | 5 of 5 (5.4–6.1 s) | 5 of 5 (6.9–7.8 s) |

The two one-off failures of round 11c (tablet restart, phone rotation sample) did not come back.

## Round 13 (run 43906867066, Android a0b3e66 + Foundation 4b704c8 (patch 30) + Mobile UI ae6ae6d, Release, API 36)
Build from clean: 0 errors, 0 warnings. As-built Release: 0 crashes, device health normal throughout.

| Area | Phone | Tablet |
|---|---|---|
| Save suite | 39 of 43 — one fail is my own (pinch in with a mark's card up), three n/a | 38 of 43 — one fail is my own (page finder after the pinch), four n/a |
| AT-23 Reduce + Export land in Documents | PASS | PASS |
| AT-27 pinch in Mark mode, no stray mark | PASS | PASS |
| AT-26 / AT-25 touch sizes (close card, Excel reset) | PASS | PASS |
| AT-10 text box typing | whole | whole (watch) |
| Mark at a pinched zoom, saved in place | PASS (0.1 pt) | not measured this round (my check); PASS in R12 |
| Close card, Excel resize, Bind all, AT-21, AT-20 | PASS | PASS |
| Drift suite | 7 of 7 | 7 of 7 |
| Function | 16 of 19 — rotation lost the page (AT-29) + my old print step | 17 of 19 (my old print step) |
| Design / touch targets (shell) | 42 of 42 | 30 of 30 |
| Export card / Merge page control sizes | 28–34 px — AT-28 | 29–34 px — AT-28 |
| AT-13 | 5 of 5 (5.6–6.2 s) | 5 of 5 (6.9–7.6 s) |

## Round 14 (run 43925116452, Android 582b3be + Foundation b895750 (patch 31) + Mobile UI 1720924, Release, API 36)
Build from clean: 0 errors, 0 warnings. As-built Release: 0 crashes, device health normal throughout.

| Area | Phone | Tablet |
|---|---|---|
| Save suite | 39 of 43 — one fail is my own (pinch in with a mark's card up), three n/a | 40 of 44 — no failures, four n/a |
| Drift suite | 6 of 7 — **Find lands on page 4 again (AT-24 reopened)** | 7 of 7 |
| AT-10 text box typing | whole | whole |
| Rotation keeps the page (settled) | PASS | PASS |
| Excel resize by finger | PASS (plain drag still works) | PASS |
| Reduce / Export land in Documents (AT-23) | PASS | PASS |
| Merge page button sizes | 44 px | 45 px |
| Export card control sizes | 28–34 px — AT-28 | 29–34 px — AT-28 |
| Function | 20 of 23 — my old print step ×2, my at-once rotation variant | 18 of 20 — my old print step ×2 |
| Design / touch targets (shell) | 42 of 42 | 30 of 30 |
| AT-13 | 5 of 5 (4.0–4.1 s) | 5 of 5 (6.9–7.5 s) |

## Round 15 (run 44165454934, Android dfdad15 + Foundation 149f4fc (patch 32) + Mobile UI 9e3f987, Release, API 36)
Build from clean: 0 errors, 0 warnings. As-built Release: 0 crashes, device health normal throughout.

| Area | Phone | Tablet |
|---|---|---|
| Save suite | 39 of 43 — my pinch-in check (card up), three n/a | 40 of 44 — no failures, four n/a |
| Close card by touch (Cancel, Save as…) | PASS | PASS |
| Drift suite | 7 of 8 — **Find 1 of 5 on the right page (AT-24)** | 7 of 8 — Find 3 of 5; the two misses are "Enter on the same search doesn't go back to the match" |
| AT-10 text box | whole — closed | whole — closed |
| Function | 17 of 20 — my old print step ×2, my at-once rotation variant | 17 of 20 — my old print step ×2, F-03 box said 2 with page 3 on screen (once) |
| Design / touch targets (shell) | 42 of 42 | 30 of 30 |
| Export card sizes (AT-28) | unchanged | unchanged |
| AT-13 | 5 of 5 (4.2–4.4 s) | 5 of 5 (8.5–9.7 s) |

## Round 16 (run 44172503791, Android 34cffd3 + Foundation 9e00fdf (patch 33) + Mobile UI df420b5, Release, API 36)
Build from clean: 0 errors, 0 warnings. As-built Release: 0 crashes, device health normal throughout.

| Area | Phone | Tablet |
|---|---|---|
| Find jump (AT-24) | **0 of 6 on the right page** | 3 of 5 (misses = Enter on the same search doesn't return) |
| D-198 page operation ask (Bind all) | PASS | PASS |
| D-198 redaction held | held — but no reason shown on touch (AT-30) | held — no reason on touch; "Save redacted copy" still offered (AT-30) |
| Protect keeps its other tools | PASS | PASS |
| Save suite (rest) | PASS except my pinch-in check | PASS |
| Arrange drag, reorder, Bind all | PASS | PASS |
| Function | 17 of 20 — my print step ×2, my at-once rotation variant | 18 of 20 — my print step ×2 |
| Design / touch targets (shell) | 42 of 42 | 30 of 30 |
| AT-13 | 5 of 5 (4.1–4.5 s) | 5 of 5 |

## Round 17 (run 44361651321, Android 797555c + Foundation 5e63202 (patch 34) + Mobile UI 49d38dc, Release, API 36)
Build from clean: 0 errors, 0 warnings. As-built Release: 0 app crashes (the tablet's two "FATAL EXCEPTION: UiAutomation" are my
`uiautomator dump` tool, not the Reader). Shipped manifest: no `android:process` entries, no EngineProbe service or activity (D-202 probe
stays out); Open with / Share now also take text/plain, text/markdown, text/x-markdown and text/html (D-205) — not exercised yet.

| Area | Phone | Tablet |
|---|---|---|
| Find jump (AT-24) | **6 of 6** | **6 of 6** |
| Greyed redaction answers a tap (AT-30) | PASS | PASS; Save redacted copy disabled |
| Export card sizes (AT-28) | 44–45 px — PASS | 44–46 px — PASS |
| D-198 page-operation ask, Bind all | PASS | PASS |
| Save suite | 41 of 45 — my pinch-in check (card up); rest n/a | 41 of 46 — my tool's crash flag; rest n/a |
| Drift suite | 8 of 8 | 8 of 8 |
| Function | 17 of 20 — my print step ×2, my at-once rotation variant | 18 of 20 — my print step ×2 |
| Design / touch targets (shell) | 42 of 42 | 30 of 30 |
| AT-13 | 5 of 5 (3.7–4.0 s) | 5 of 5 (6.2–7.1 s) |

## Round 24f–h (runs 47009183156, 47012001522, 47014766030) and 24i–j (runs 47017525363, 47021678233): desk tools; D-239 on API 35 — patch 38 bb6a487
**D-239 is set up and working (24j):**
1. On phone-35 and tablet-35, the update screen is checked on the stock WebView 124. It passes on both.
2. Google's own WebView 133 is then taken from the API 36 image already in CI and installed. Nothing comes from outside.
3. The round's suites run on Android 15.

24i pulled no WebView: the donor read the API 36 shell before it was ready. Fixed: it now waits, and fails loudly if nothing is pulled.

| API 35 (24j, WebView 133 from the donor) | Phone 35 | Tablet 35 |
|---|---|---|
| Update screen on stock WebView 124 (F-13) | PASS | PASS (after Wait on an emulator "Pixel Launcher isn't responding" dialog) |
| Design | 42 of 42 | 30 of 30 |
| Drift | 8 of 9 (AT-44) | 7 of 9 (AT-37, AT-44) |
| Function | 19 of 21 counted: F-14b (my phone script); R-10 counted my UiAutomation tool's crash (now excluded, as in saves) | 19 of 21: **new AT-49** (Find box capitalises the first letter on Android 15's keyboard); R-10 the same tool crash |
| Saves | 120 PASS; open: AT-42, AT-43, AT-46, B-41 (known), desk tools below | 124 PASS; open: AT-43, AT-46, B-41 (known), desk tools below |
| AT-13 cold open | PASS | PASS |
| Crashes from the app | 0 | 0 |

**Desk tools (SV-33):**
| Tool | Phone | Tablet |
|---|---|---|
| Scatter | **works**: the card names `Documents/Chuvadi Documents/Scattered`; the D-198 question; 3 single-page files written there, visible in Files. Card controls 14–34 px (added to AT-48) | not reached yet (my menu tap) |
| Lift | not reached yet ("Select all pages" didn't select through my script) | not reached yet (my menu tap) |
| Combine into one | — (one desk on the phone) | offered with two desks; asks the D-198 question listing "none of what is left out" (AT-45, decided) |
| Press (from the shelf) | **writes** `Documents/Chuvadi Documents/Compressed/sv-desk-pressed.pdf`, visible in Files; card controls 14–34 px (**AT-48**) | card not found by my script |

## Round 28d (run 49192578961): platform/android 897f99d — tablet-36, the save cases it hadn't reached since R26
Run first, these cases all ran on tablet-36 in about 50 minutes: **72 PASS**. The one failure is AT-43 (SV-25), which is already open. The host record shows nothing wrong at any point: memory steady (about 1 GB free, 9 GB available), load under 5, qemu up throughout.

So the stall is about **time, not a case**: the tablet-36 emulator stops answering after roughly an hour of the save suite, whatever it is doing. Next full round I'll split tablet-36's save suite in two (two emulator jobs), so every case runs on a fresh emulator.

**Fixed, seen here and in R28b/R28c:**
- **B-41:** the sheet counter now counts only shown sheets (SV-27b: 1 / 2, 2 / 2, back to 1 / 2) on both tablets and both phones.
- **AT-42:** the refused Tamil/emoji save now says so on the phone (SV-19a passes on phone 36 and phone 35).

## Round 28c (run 49183423001): platform/android 897f99d — saves on phone-36 and tablet-36
| Check | Phone 36 | Tablet 36 |
|---|---|---|
| **AT-50 landscape** (SV-34): swiping the bottom sheet brings Scatter, Lift and Bind desk on screen, nothing on top | **PASS** | lost before the check |
| Save suite | 130 PASS; only AT-43 (SV-25) open | lost the device at SV-23 again; restarting the host's adb server didn't bring it back, so the emulator itself is stuck, not adb |
| SV-12a pinch | PASS (so 2 of 5 rounds failed: my two-finger path, not settled; watching) | — |

**AT-50 is closed:**
- phone portrait (R28: Lift reached by finger and saved);
- phone landscape (R28c);
- tablet landscape (R28b, tablet 35).

Round 28d runs only the save cases tablet-36 has never reached since R26, with a minute-by-minute host memory and process record, to see whether the emulator stalls at a fixed time or on a particular case.

## Round 28b (run 49173719527): platform/android 897f99d — saves, drift and function on all four, quieter log capture
| Check | Phone 36 | Phone 35 | Tablet 36 | Tablet 35 |
|---|---|---|---|---|
| Save suite reaches the end | yes (128 PASS) | yes (129 PASS) | **no**: adb stopped answering after SV-34 (no "flushing socket" this time; the emulator ran on until the job ended) | **yes, first time since R26** (132 PASS) |
| **AT-50 landscape** (SV-34): swipe the sheet, item on screen | the sheet **does scroll**: Scatter came on screen; Lift and Bind desk were still 27–50 px short after my 4 swipes (screenshot: Lift selected just at the edge) | same | lost before the check | **PASS**: swiping the sheet brings Scatter, Lift and Bind desk on screen, nothing covers them |
| AT-43 (SV-25) | open | open | — | open |
| AT-37 (DR-7x5) | — | — | 3, 4, 5, 7, 8 | 3, 3, 3, 3, 4 |
| F-03 Find goes to page 3 | PASS | PASS | page box read 2 | page box read 2 (with AT-37) |
| AT-49 (F-03b) | — | — | PASS | open ("Burstwordtest") |
| SV-12a pinch (phone 36) | FAIL again (388 → 388 px) | PASS | — | — |
| SV-33d tablet Press | — | — | my tap doesn't reach the card (script) | same |

My fixes for round 28c:
- the sheet swipe now goes up to 10 times and says if the sheet stops short;
- when adb stops answering, the suite restarts the host's adb server before giving up.

SV-12a on phone 36 has now failed in 2 of the last 4 rounds; it is next on my list.

## Round 28 (run 49153046115, attempt 3): platform/android 897f99d — Reader main 38c40fe (patches 38–43) + Mobile UI 55f656e + P-13 + AT-31 + AT-46 + D-240; all four emulators
The first attempts failed before any test: run 49142153262 on NU1903 (the GHSA-rqwp-67g9-2w53 advisory, fixed by Android's P-13), then two attempts on HTTP 500 from the package feed during the workload install (an outage; Android's CI hit it too). Attempt 3 built on 13 Dec 20:55 UTC.

| Area | Phone 36 | Phone 35 | Tablet 36 | Tablet 35 |
|---|---|---|---|---|
| **AT-46** Open with while Arrange is showing (SV-31): PDF and .txt open as documents, nothing goes to the shelf | **PASS** | **PASS** | **PASS** | **PASS** |
| **AT-50** desk menu is a bottom sheet ("Done", grabber); Lift reached by touch after swiping the sheet, saved through Android's picker to `Download/sv-desk-lift.pdf` | **works**; my check failed it only for the save's staging copy in `cache/work/save` (D-240's tidy handles those; check fixed) | same | sheet confirmed by screenshot; my portrait run reached Lift; landscape check didn't swipe the sheet (fixed, re-run 28b) | same |
| D-226 thumbnails (SV-35): 3 desk + 3 shelf, raster images inside SVG, all painted | PASS | PASS | PASS | PASS |
| AT-45 other side (SV-36): a merge with a form file still asks and names "its form fields" | PASS | PASS | PASS | PASS |
| AT-44 Back with Find open (DR-8) | PASS | PASS | PASS | PASS |
| AT-40 Back trail (SV-18a) | PASS | PASS | PASS | PASS |
| AT-47 design touch targets | 42 of 42 | 42 of 42 | 30 of 30 | 30 of 30 |
| R-08 update from round 27's build: versionCode 83 → 85, tidy line logged, Recent and tabs kept | 7 of 7 | 7 of 7 | 7 of 7 | 7 of 7 |
| D-07 window | 5 of 5 | 5 of 5 | 5 of 5 | 5 of 5 |
| Function | 21 of 21 | 21 of 21 | 23 of 23 | 22 of 23 (F-12: my step didn't open the sheet before Back, so Back rightly went Home) |
| Drift | 9 of 9 | 9 of 9 | 8 of 9 (AT-37: 3, 3, 3, 3, 4) | 8 of 9 (AT-37: 3, 4, 4, 4, 4) |
| Still open in saves | AT-43 (SV-25) | AT-43 | (saves lost the device at SV-23) | (same) |
| App crashes / ANR | 0 | 0 | 0 | 0 |

**Both tablets lost the device at SV-23 again (third round running).** The emulator wasn't dead: its log shows adbd saying "timeout expired while flushing socket, closing" over and over. My own full verbose log capture (50 MB, mostly Wi-Fi and window-manager chatter) was jamming adb. It now takes Info and up only, without those tags, and round 28b re-runs the save suite on all four.

Also seen: the SV-36 question lists every file, including those with "none of what is left out", above the one that loses its form fields. That is in line with AT-45 (a), which asks only when something would be lost. I've only noted it.

## Round 27 (run 47212240306): platform/android 5144077 — Reader main c3d8452 (patches 39–42) + Mobile UI b17895d + D-240; all four emulators
(Round 26 on the patch-40-only build was cancelled once this one was pushed.)

| Area | Phone 36 | Phone 35 | Tablet 36 | Tablet 35 |
|---|---|---|---|---|
| **AT-44** Back with Find open (DR-8) | **PASS** | **PASS** | **PASS** | **PASS** |
| AT-40 Back trail (SV-18a) | PASS | PASS | PASS | PASS |
| **AT-47** shelf tools (design, landscape Arrange) | — | — | **PASS** (30 of 30) | **PASS** (30 of 30) |
| **AT-48** phone Press card ≥ 44 (SV-33d) | **PASS** | **PASS** | — | — |
| **AT-45** plain files: no question before Merge, Scatter, Lift, Split, Bind | **no question** (my D-198 checks still expected one) | same | same | same |
| D-226 thumbnails (SV-35) | 3 desk + 3 shelf `svg`, all painted; my check only counted `img` (fixed for round 28) | same | same | same |
| SV-12a pinch (failed in round 25) | PASS | PASS | — | — |
| R-08 update from round 25's build (7 checks) | PASS | PASS | PASS | PASS |
| D-07 window | PASS | PASS | PASS | PASS |
| Design | 42 of 42 | 42 of 42 | 30 of 30 | 30 of 30 |
| Function | 21 of 21 | 21 of 21 | 22 of 23 (F-03 counter read "2" once) | 23 of 23 |
| Still open | AT-42, AT-43, AT-46, AT-50, B-41 | same | AT-43, AT-46, AT-50, B-41 | same + AT-37 (pages 3, 3, 3, 4, 5) |
| App crashes | 0 | 0 | 0 | 0 |

The tablet-36 save suite lost its emulator at SV-23 (adb `wait-for-device` timed out for every case after it), so SV-23 to SV-28 and the old regression cases didn't run there. That was the emulator, not the app: no app crash was recorded. Round 28 repeats them.

## Round 25 (run 47183852900): platform/android 06a3ff3 — D-240 (versionCode from the run number, working-copy tidy) on patch 38 + P-12; all four emulators (D-239)
| Area | Phone 36 | Phone 35 | Tablet 36 | Tablet 35 |
|---|---|---|---|---|
| **R-08** update from round 24's patch 38 build, incl. **R-08f** versionCode 1 → 81 and **R-08g** tidy log ("Working copies: removed 0, kept 2"), Recent and tabs kept | 7 of 7 | 7 of 7 | 7 of 7 | 7 of 7 |
| D-07 window | 5 of 5 | 5 of 5 | 5 of 5 | 5 of 5 |
| Design | 42 of 42 | 42 of 42 | 29 of 30 (AT-47) | 29 of 30 (AT-47) |
| Function | 21 of 21 | 21 of 21 | 21 of 21 | 21 of 21 |
| Drift | 8 of 9 (AT-44) | 8 of 9 (AT-44) | 8 of 9 (AT-44) | 7 of 9 (AT-37, AT-44) |
| Saves: known open | AT-42, AT-43, AT-46, AT-50, B-41 | same | AT-43, AT-46, AT-50, B-41 | same |
| Saves: new | **SV-12a pinch out didn't zoom** (page 388 px before and after) | same | — | — |
| AT-13 cold open | PASS | PASS | PASS | PASS |
| Update screen on stock WebView 124 (API 35) | — | PASS | — | PASS |
| App crashes / ANR | 0 | 0 | 0 | 0 |

SV-12a: first failure in eight phone rounds. It may be one of my new cover cases (SV-29–35 run first now) leaving the app in a state where the fingers land on something else. Round 26 will show whether it repeats; I'll file it only if it's the app.

## Round 24n (run 47068460491): patch 38 bb6a487 — AT-50 in landscape (SV-34)
| Check | Phone 36 landscape | Tablet 36 landscape |
|---|---|---|
| desk ⋯ menu: Scatter, Lift, Bind desk on screen and not covered | **FAIL**: menu 109 → 1308 on a 360 px screen; all three below the screen | **FAIL**: menu 119 → 1318 on a 744 px screen; all three below the screen |

## Round 24m (run 47055342496): patch 38 bb6a487 — F-14b on the phone, function suite on phone-36 and phone-35
| Check | Phone 36 | Phone 35 (donor WebView 133) |
|---|---|---|
| F-14b (AT-29) a sideways swipe to page 4, then turn at once: page 4 in landscape and back in portrait | **PASS** | **PASS** |
| Function suite | **21 of 21** (+ F-11a/b recorded via SV-6) | **21 of 21** |
| R-10 (now counting only the app's own crashes) | PASS | PASS |

F-14b had never been tested on the phone before this round. The old step tapped a "Next page" button, which the phone doesn't have, so the page never moved. It now swipes, as F-02 does. AT-29 is not present on the phone.

## Round 24k–l (runs 47032315168, 47043564454): patch 38 bb6a487 — desk tools by touch (AT-50)
| Tool | Phone 36 | Tablet 36 |
|---|---|---|
| desk ⋯ menu | 24 items, runs off the screen; a swipe doesn't scroll it, so Scatter / Export / Lift / Bind desk / Delete desk **can't be reached** (AT-50, S2) | lower half under the Shelf; reachable after closing the Shelf (AT-50) |
| Scatter | works when pressed from the page (R24j): 3 files in `Documents/Chuvadi Documents/Scattered` | **PASS** by touch after closing the Shelf: same folder |
| Lift (selected) | not reachable | works by touch: Android's save picker → `Download/sv-desk-lift.pdf`. A copy stays in the app's save staging folder (`cache/work/save/…`); recorded, not judged yet |
| Combine into one | (one desk) | works: two desks → picker → `Download/Combined.pdf` (the D-198 question asked when nothing is lost = AT-45) |
| Press (shelf) | works, `Documents/Chuvadi Documents/Compressed/…`; card targets small (AT-48) | my script didn't find the shelf's Press with the Shelf closed |

## Round 24c–e (runs 47000792721, 47003649168, 47006388989): patch 38 bb6a487 — the rest of F-11 (print)
| Check | Phone 36 | Tablet 36 |
|---|---|---|
| SV-32a print card › Custom › "2-3" typed key by key: the button reads "Print 2 pages", Android's dialog, the file has pages 2 and 3 only, as text (no page images) | **PASS** (24e) | **PASS** (24e) |
| SV-32b D-102 a file with only an owner password (printing allowed): prints at once without asking, 12 pages, text kept | **PASS** | **PASS**; the tablet says "Sent 12 pages to the printer." |
| (from earlier rounds) SV-6 whole file vector; F-11c no-print file refused with the reason | PASS | PASS |

F-11 is now fully covered. 24c and 24d failed on my side: the first didn't press Custom before looking for the range field, and the second typed into the field in a way Blazor doesn't see.

## Round 24 (run 46984766507) and 24b (run 46997670302): patch 38, engine step 1 — platform/android bb6a487, Foundation e5aa4cd (= Reader main 6ca4c94), Mobile UI fc468cd
Regression, as the coordinator asked ("expect no change"). Round 24 ran full suites plus the new upgrade (from 3a1843f) and window suites. 24b re-ran drift, upgrade and two save cases after I found my own SV-30 had left the app on Arrange.
| Area | Phone | Tablet |
|---|---|---|
| Build + audit | PASS | PASS |
| Engine step 1 on Android | nothing changes, as expected: Android registers no engine host and reads in-process | same |
| Design | 42 of 42 | 29 of 30: **new AT-47**, two new shelf tools 43 px in landscape Arrange |
| Function | 20 of 23: F-11a/b (old print path, now recorded via SV-6, which passes) and F-14b (my phone script) | 21 of 23: F-11a/b (same) |
| Drift | 8 of 9 in 24b: DR-8 = AT-44 (decided, patch 39). Round 24's DR-3 failure (second document opened on page 4) was my window suite opening the same content first; 24b PASS 12 of 12 | 7 of 9: AT-37 (pages 3, 3, 4, 5, 6) and AT-44 |
| Saves | 107 + SV-17 PASS in 24b; open: AT-42, AT-43, B-41 (all known) | 113 + SV-17 PASS in 24b; open: AT-43, B-41 (known) |
| **New AT-46**: Open with while Arrange is showing | a PDF goes to the shelf instead of opening; a .txt is refused ("Only PDF files can be added to the shelf.") | same (`screenshots/r24/`) |
| R-08 update from 3a1843f | 5 of 5 (24b) | 5 of 5 (24b) |
| D-07 window sizes and freeform | 5 of 5 | 5 of 5 |
| Merge (SV-29) | PASS | PASS |
| AT-13 cold open | PASS 5 of 5 | PASS 5 of 5 |
| Crashes / ANR | 0 | 0 |

My script faults found here and fixed:
- Round 24's six SV-17 failures were caused by my SV-30 leaving the app on Arrange; that is also how AT-46 surfaced. SV-17 now starts from Home and passes on both devices. SV-31 checks the Arrange case on purpose.
- Round 24's R-08b/d failures were reads taken before the updated app had painted. They pass with proper waits in 24b.

## Coverage rounds 23c (run 46976215336) and 23d (run 46981578878), overnight 2–3 Dec: same app as round 23 (Android 3a1843f)
New suites: `ci/upgrade.py` (R-08), `ci/window.py` (D-07); new save cases SV-29 (Merge) and SV-30 (desk, first look). 23d re-ran upgrade, window and SV-29 after my script fixes.
| Check | Phone 36 | Tablet 36 | Tablet 35 |
|---|---|---|---|
| **R-08** update over the previous build (a941cff → 3a1843f, `adb install -r`): installs, theme, recent files, open tabs, no crash | **PASS** 5 of 5 (23d) | **PASS** 5 of 5 (23d) | — |
| **D-07** window narrower / wider (half, third, full on the tablet; wide on the phone): layout switches phone ↔ tablet at 600 dp, same page ±1, no sideways overflow | **PASS** | **PASS** | — |
| D-07d real freeform window resized live (small, large) | **PASS** (23d), phone shell at 248 dp, alive, document kept | **PASS** (23d), phone shell when small, tablet when large | — |
| **F-08 Merge** (SV-29): Add open documents lists both, Add files adds a third through the picker, Move up/down and Remove per row (first Up and last Down greyed), the D-198 question, Merge & Save through the system picker, 12 + 4 + rotated pages in order, sources untouched | **PASS** (23d) | **PASS** (23d) | — |
| Desk first look (SV-30): Snapshot, To desk, the desk and its tools | recorded | recorded: Shelf, Fetch file, Add desk, Blank page, Undo/Redo, Session…, Reset bench, Desks per row, Combine into one, Bind all; every target ≥ 44 dp (`screenshots/r23c/tablet-desk.png`) | — |
| R-01…R-07, R-10 robustness on this build | **PASS** 16 of 16 | **PASS** 16 of 16 | — |
| B-10 Licences | **PASS** 3 of 3 | **PASS** 3 of 3 | — |
| F-13 WebView gate | PASS (no update screen on WebView 133) | PASS | PASS (WebView updated from the donor first, so this is F-13b; F-13 itself is R4's stock-image check) |

How R-08 was done: every CI build signs with its own throwaway key, and Android refuses an update signed by another key. The test re-signs both copies with one test key (apksigner, test tooling only; the app's code is untouched), then installs the old one, sets Night paper, opens two files, force-stops it, and installs the new one over it with `adb install -r`. Both builds say versionCode 1 (see BUGS.md, "Release note: versionCode").

My script faults this round, fixed in 23d: SV-29 didn't answer the D-198 question before the picker; the upgrade's second install failed silently on the key mismatch (now reported); the freeform start opened Home, so D-07d had no document.

## Round 23 (run 46719555781) and 23b (run 46734088592): Android 3a1843f = D-234 Back (P-12 + host), Foundation 5266b15 + Mobile UI f4f6ad6 as in patch 37. Full suites; 23b re-ran saves and drift with my script fixes
| Area | Phone | Tablet |
|---|---|---|
| Build + audit | PASS | PASS |
| **AT-40 / D-234 Back** (12 files open, unsaved mark) | **PASS**: Back 1 → Home, Back 2 → "Save the marks on sv-back.pdf?", Back on it = Cancel (tab and mark kept), next Back asks again | **PASS**, same trail |
| P-10 Back on the page-operation question | PASS | PASS |
| **B-41** sheet counter with a hidden sheet (SV-27b) | still counts it: "sheet 1 / 3", "sheet 3 / 3" (R23); my 23b selector missed the phone pager, fixed | still counts it: "1 / 3" → "3 / 3" → "1 / 3" (23b; screenshot `screenshots/r23/tablet-b41-sheet-3-of-3.png`). Expected: fix in the patch after engine step 1 |
| B-40 hidden sheet skipped both ways | PASS | PASS |
| **New AT-44**: Back with the Find bar open (DR-8) | first Back only put the keyboard away; second Back not measured yet (script now does it) | **goes Home**, Find not closed first (23b; in R23 it sent my rotation check to Home) |
| AT-42 refused Tamil save says nothing | **still open** (R23 + 23b) | n/a (the tablet says it) |
| AT-43 Split › Choose file… locked file | **still open** | **still open** |
| AT-37 Find Enter back to the only match | 5 of 5 | **still open**: pages 3, 3, 4, 5, 8 (R23); 3, 4, 4, 4, 6 (23b) |
| D-225 (1) and (2), B-38, D-227 | PASS | PASS |
| Drift (rest) | 8 of 8 | DR-5 PASS in 23b once my check went back to the document |
| Function | 20 of 23: F-11a/b print and F-14b (my known gaps) | 21 of 23: F-11a/b print (my gap) |
| Design | 42 of 42 | 30 of 30 |
| AT-13 cold open, heavy image page | 5.9–6.2 s, 5 of 5 | 5.7–6.7 s, 5 of 5 |
| Crashes / ANR (R-10) | 0 | 0 |

My script faults found and fixed in this round:
- DR-5: my drift check pressed Back to put the keyboard away; with D-234 that now (rightly) leaves the document, so the rotation check measured Home. It now records Back as its own check (DR-8) and returns to the document.
- SV-19 (phone): my "open the Marks sheet" tap hit the tab line and switched to `r18-notes.txt`, which then broke SV-18 and SV-23 on the phone in R23. Removed; 23b clean.
- SV-27b: the counter selector missed both pagers in turn; it now finds either.
- D-198 "Bind (Tamil numbers)": the question can't come when the Tamil prefix is refused first (D-223), and the "Pg " control's desk was already asked about. No longer counted.

## Round 22b (run 46624019347): app a941cff (patch 37), SV-23 and SV-24, Continue now tapped in the modal
| Check | Phone | Tablet |
|---|---|---|
| B-38 Mark's permissions password: field keeps each key (1…6); right one turns Mark on | PASS | PASS |
| D-225 (2) permissions password first, before any question or picker | PASS | PASS |
| …a wrong one: "That isn't this file's permissions password.", asked again, nothing written | **PASS** | **PASS** |
| …then D-198's question (names what is left out; Continue and Cancel 44 px, on screen) | PASS | PASS |
| …the right one goes on: 12 files, each encrypted with the same restrictions (/P −1036: no changes, no assembling) | **PASS** | **PASS** |
| App crashes | none | none |

## Round 22 (run 46611187621): Android a941cff = patch 37 (platform/foundation-pr37 5266b15: WT-34, D-230) + Mobile UI f4f6ad6, no composition workarounds. Full suites
| Area | Phone | Tablet |
|---|---|---|
| Drift | 8 of 8 | 7 of 8 (AT-37, next patch) |
| Function | 17 of 20 (my print ×2, my at-once rotation) | 18 of 20 (my print ×2) |
| Design / AT-13 | 42 of 42 / PASS | 30 of 30 / PASS |
| AT-39 Tamil page-number prefix refused, nothing written; "Pg " control numbers Pg 1, Pg 2 | PASS: **closed** | PASS: **closed** |
| D-227 Arrange ⋮ › Open session… (patch 37 touched it) | PASS | n/a |
| B-40, D-225 (1) stamp card and Arrange | PASS | PASS |
| AT-33, AT-36 / B-39 "Saved → …" | no file written; AT-42 (refusal silent) | PASS |
| B-38 | not reached (my phone run of SV-19 crashed on a missing element; the next case couldn't open its file) | PASS |
| D-225 (2) right permissions password goes on | **not shown: my Continue tap found no button** (the card is a modal my selector didn't cover). This also means R21c–e's "a wrong password asks again" was the card simply still there; both are unverified until R22b | same |
| WT-32 via Split › Choose file… | silent (AT-43) | silent (AT-43) |
| P-10 / AT-40 | SV-18b: my run opened the wrong file (sv-tamil); unclear | AT-40 (next patch) |
| AT-34 via P-11 | n/a | PASS |
| App crashes | none | none |

## Round 21e (run 46605360980): app 72dad2c, four save cases
| Check | Phone | Tablet |
|---|---|---|
| D-225 (2) permissions password first | PASS | PASS |
| …wrong asks again, nothing written | unverified here (my Continue tap found no button); **verified R22b** | same |
| …the right one goes on | **inconclusive**: after a wrong try, the field cleared (0) and "owner1" typed (6 dots), Continue; the card stayed with no word. Either the right password isn't taken after a wrong one, or my Continue missed (not recorded). R22 types the right one first and records the tap | same |
| WT-32 via Split › Choose file… | **silent** (AT-43) | **silent** (AT-43) |
| D-225 (1) Arrange Header / footer greyed, reason on press | **PASS** | PASS |
| B-40 hidden sheet: A1 SheetOne → Next → SheetThree → Previous → SheetOne; tabs SheetOne, SheetThree | **PASS** ("sheet 3 / 3") | **PASS** |
| App crashes | none | none |

## Round 21d (run 46599950808): app 72dad2c, five save cases from a fresh app
| Check | Phone | Tablet |
|---|---|---|
| D-227 Arrange ⋮ › Open session… | **PASS** | n/a (Session… menu) |
| B-40 hidden sheet | not shown (my phone pager lookup) | **PASS** by screenshot: Next lands on SheetThree, counter "3 sheet / 3", tabs SheetOne and SheetThree only (my automatic check was too loose; now reads cell A1) |
| D-225 (1) Protect stamp card | PASS | PASS |
| D-225 (1) Arrange Header / footer greyed, reason on press | greyed (aria-disabled, opacity 0.38); my press landed under the bottom bar (now scrolled into view) | **PASS** |
| D-225 (2) right password goes on | not reached: my restart didn't wait for the app (fixed) | same |
| WT-32 | not shown: after Choose file… the Split page was empty, cause not recorded (each step now recorded) | same |
| App crashes | none | none |

## Round 21c (run 46594191169): app 72dad2c, seven save cases
| Check | Phone | Tablet |
|---|---|---|
| B-38 | PASS | PASS |
| D-225 (2) on a fresh copy: permissions password first; wrong asks again, nothing written | **PASS**: AT-41 closed (my confound) | **PASS** |
| …right password goes on, copies keep the permissions | not shown: my clearing of the field after the wrong password didn't reach Blazor, and the card stayed (fixed: keys now) | same |
| AT-33 refusal sentence on screen | **nowhere on screen** (AT-42) | PASS (on the Marks card) |
| WT-32, D-225 (1) Arrange, B-40, D-227 | not reached: the password card from the line above was still up (each case now starts from a fresh app; R21d) | same |
| App crashes | none (one uiautomator crash, mine) | none |

## Round 21b (run 46584885776): app 72dad2c, save suite. Phone 101 pass, tablet 105 pass
| Check | Phone | Tablet |
|---|---|---|
| Regression (the cases R21 couldn't open) | PASS | PASS |
| D-225 (1) Protect's stamp card: "Headers and footers come back with the next update…" | PASS | PASS |
| D-225 (1) Arrange's Header / footer greyed (aria-disabled, opacity 0.38) and a press says why | greyed; the reason not caught on the phone | **PASS** |
| D-225 (2) / AT-41 | no password asked, before or after D-198's question; 12 files written with the same restrictions. Confounded: B-38 had just given this file's permissions password. R21c uses a fresh copy | same |
| WT-32 | not reached: a locked tab isn't offered as "Use current"; R21c goes through Choose file… | same |
| B-40 hidden sheet | not reached: my opener waited for PDF pages, not cells. The workbook opened, "sheet 1 / 3"; R21c | same |
| D-227 phone Open session… | not reached: my script was on the workbook's tab, not Arrange (R21c goes to Arrange first) | n/a |
| AT-33 refusal sentence on screen | no file, no picker; **no sentence seen in the 3 s after Save as** (R21c checks the Marks sheet too) | PASS |
| P-10 / AT-40 | 4 of 4 | AT-40 (next patch) |
| App crashes | none | none |

## Round 21 (run 46570801141): Android 72dad2c = patch 36 (platform/foundation-pr36 13c25c3, P-10 and P-11 in Foundation) + Mobile UI 6e1d634 + PhoneCommands resolution, Release, API 36
| Check | Phone | Tablet |
|---|---|---|
| AT-33 (text checked before the picker) | PASS: no picker, no file; the refusal sentence not caught on screen (my read came 30 s later; R21b reads at once) | **PASS**, sentence on the card: closed |
| AT-36 / B-39 "Saved → …" after Save as with a mark selected | PASS | **PASS**: closed |
| AT-34 via P-11 in Foundation (replaced, same size, deleted) | n/a | 3 of 3 |
| B-38 Mark's permissions password (field keeps each key; right one turns Mark on) | PASS | PASS |
| AT-39 Tamil page-number prefix | **refused with the sentence**, nothing written; control Pg 1/Pg 2 | same |
| D-225 (2) permissions password before Split | **FAIL**: D-198's question first (AT-41) | same |
| WT-32, D-225 (1), B-40, D-227 | not reached: my script left AT-41's question up, so the next files couldn't be opened (fixed; R21b) | same |
| P-10 Back | 4 of 4 | AT-40 (expected, next patch) |
| Find jump | 5 of 5 | AT-37 (expected, next patch) |
| Drift / function / design / AT-13 | 8 of 8 / 17 of 20 (mine) / 42 of 42 / PASS | 7 of 8 (AT-37) / 18 of 20 (mine) / 30 of 30 / PASS |
| Save regression | most cases couldn't open their files after the stuck question (script); R21b repeats | PASS |
| The app's own crashes | none | none |

## Round 20b (run 46534741537): app 91784aa, five save cases
| Case | Phone | Tablet |
|---|---|---|
| SV-20c control: Latin Bates prefix "Pg " | **Pg 1, Pg 2** in the bound file | same |
| SV-20 Tamil Bates prefix | no numbers, nothing said (AT-39, 2 of 2) | same |
| SV-21e locked Save as (mark typed as one commit) | PASS: locked, same password, mark | PASS |
| SV-12 pinch out / draw at zoom (0.2 pt) / pinch in | 3 of 3 (fingers clear of the Save button) | 2 of 3: my higher fingers landed on the mark card (tablet back at the old height) |
| AT-36 tablet Save as with a mark selected | — | silent, still |
| R-10 the app's own crashes | none | none |

## Round 20 (run 46522471004): Android 91784aa (afcbc6d app + P-11 for Foundation, applied in the composition: "Android proposal: P-11-check-source-before-writing.patch") + Foundation 41e5285 + Mobile UI 6e1d634, Release, API 36
| Area | Phone | Tablet |
|---|---|---|
| AT-38 (mark twice after a refused Save) | n/a | **fixed**: once |
| AT-34 / AT-35 through the picker (replaced, same size, deleted) | n/a | 3 of 3 refused right; Save as right ×3 |
| AT-37 Find jump | 5 of 5 | **3 of 5**: confirmed |
| AT-36 tablet Save as with a mark selected | PASS ("Saved → …") | still silent |
| AT-33 refused Tamil save leaves a file | 0 bytes, still | 0 bytes, still |
| Tamil desk page numbers (Bates prefix) | reached: **no numbers written, nothing said** (AT-39) | same |
| P-10 Back | PASS | Back walks Home ↔ Reader 14 times, never asks (AT-40) |
| Locked Save as keeps the lock | PASS (lock and password right; my typed mark lost its first letter, "ockmark"; now typed as one commit) | PASS |
| SV-12c pinch in | my fingers touched the round Save button again (moved higher for round 21) | PASS |
| Drift | 8 of 8 | 7 of 8 (AT-37) |
| Function / design / AT-13 | 17 of 20 (my print ×2, my at-once rotation) / 42 of 42 / 5 of 5 | 18 of 20 (my print ×2) / 30 of 30 / 5 of 5 |
| Crashes | none from the app. R-10's one "FATAL EXCEPTION" was my uiautomator (app_process as root, "Bad file descriptor"); R-10 now counts the app's own only | same |

## Round 19b (run 46496550043): tablet only, AT-34 and AT-35 through Android's file picker, app 7ad006f (= afcbc6d app)
| Case | Result |
|---|---|
| Replaced after opening | refused with Foundation's sentence, no exception text, file untouched; Save as: 12 pages with the mark, "Saved → sv-guard-edited.pdf" |
| Replaced at the same size (23,731 → 23,731 bytes, different contents) | the same: refused, untouched, Save as right |
| Deleted after opening | "This file isn't where it was opened from any more… Nothing was saved."; Save as: 12 pages with the mark |
| Device health, crashes | PASS, none |

## Round 19 (run 46489329454): Android afcbc6d (AT-34/AT-35 fixes) + Foundation 41e5285 (patch 35, platform/foundation-pr35) + Mobile UI 6e1d634, Release, API 36
Built from clean; composition with no overlap workaround. 0 app crashes.

| Area | Phone | Tablet |
|---|---|---|
| AT-34 Save onto a replaced file (through the picker) | n/a | **PASS**: refused with Foundation's sentence, file untouched, Save as 12 pages with the mark; the mark then shows twice (AT-38) |
| AT-35 Save onto a deleted file | n/a | **PASS**: plain sentence, no exception text |
| AT-36 Save as with a mark selected says where it went | PASS ("Saved → …") | still silent (AT-36) |
| AT-33 refused Tamil save leaves a file | still 0 bytes (AT-33) | same |
| Find jump (AT-24 check) | 5 of 5 | **1 of 5**: Find bar "1/1" but the view stays put (AT-37) |
| Drift (rest) | 8 of 8 | 7 of 7 |
| Function | 17 of 20: my print step ×2, my at-once rotation variant | 18 of 20: my print step ×2 |
| Design / touch targets | 42 of 42 | 30 of 30 |
| AT-13 | 5 of 5 | 5 of 5 |
| Save suite | 87 pass. SV-12a: one pinch out didn't zoom (the later pinches in SV-15 did, 388 → 1242 → 388 px; on watch) | 91 pass |
| Tamil desk page numbers | not reached (menu below the fold) | the Numbering card opened; the Prefix field belongs to the Bates style, which my script didn't pick (fixed) |

## Round 18 (run 46459293274) and 18b (run 46466539200): Android 4eb6636 + Foundation 4ffd755 (patch 35 + D-223) + Mobile UI 135eb21, Release, API 36
Built from clean: 0 errors. Composition as the Android chat's (TouchSupport from Mobile UI; H-32 placeholder resolution). Foundation was read from
`arunshivab/chuvadi-reader`, because `platform/foundation-pr` is still at 5e63202. 0 app crashes on either emulator.
Package audit: 14 of 14, including D-202 (no `:engine` process, no EngineProbe) and D-205 (text, Markdown and HTML in Open with and Share).

| Area | Phone | Tablet |
|---|---|---|
| Find jump (AT-24) | **6 of 6**: closed | **6 of 6**: closed |
| Drift suite | 8 of 8 | 8 of 8 |
| Function | 17 of 20: my print step ×2, my at-once rotation variant | 18 of 20: my print step ×2 |
| Design / touch targets | 42 of 42 | 30 of 30 |
| AT-13 (heavy image page, cold open) | 5 of 5 (3.7–4.3 s) | 5 of 5 (6.8–7.5 s) |
| Patch 35 checks | see BUGS.md "Patch 35 checks": AT-33 | AT-33, **AT-34 (S1)**, AT-35 |
| Save regression SV-1…16 | all PASS, except SV-13 (my tab-sheet scroll with 14 tabs open) and SV-12c (one finger of my pinch landed on the Save button) | all PASS |

Round 18 stopped in my Files-app share step (the Files app kept the previous selection), so I re-ran the save suite as 18b.
18c (run 46474986899) re-ran the save suite with my fixes. Phone 88 pass; tablet 82 pass.
- New results: P-10 4 of 4 on the phone; D-223 locked Split PASS on both; BUG-19 tools PASS on both; SV-12c and SV-13 PASS on the phone after the fresh-app reset.
- AT-33's left-behind file is 0 bytes.
- AT-34 and AT-35 reproduced on the tablet.
- Still open on my side: Tamil desk page numbers (wrong menu); the tablet's P-10 (my tab-name read crashed); whether the tablet shows a "Saved" line after Save as with a mark selected.

18d (run 46484562096): the five cases left over.
- P-10 4 of 4 on the tablet too.
- Tablet Save as with a mark selected says nothing (AT-36); the phone says "Saved → …".
- AT-33 again (0 bytes).
- Tamil desk page numbers still not reached: the ⋯ menu didn't show with the Shelf up.

## Round 18-pre (run 46443515707, Android 797555c + Foundation 5e63202 (patch 34) + Mobile UI 49d38dc, Release, API 36) — D-205 and P-10 only
I ran this before patch 35 because D-205 and P-10 are already in this app. The full round 18 runs on the patch 35 build.

| Area | Phone | Tablet |
|---|---|---|
| D-205 Open with `.txt` / `.md` / `.html` | 3 of 3 (my content check said FAIL; screenshots show all three rendered; check fixed) | 3 of 3 (same) |
| D-205 Share a file | not tested: shell can't grant the file (harness). Found AT-31 | same |
| D-205 shared text, no file | PASS | PASS |
| P-10 Back on the close question = Cancel; the next Back asks again | not reached: AT-32 (messages covered Open) | 3 of 3 |
| P-10 Back on the page-operation question | not reached | not reached (my script; fixed) |
| Device health after each case | PASS | PASS |

## Blocked in CI: Reader on Android 15 (API 35)
The API 35 image ships WebView 124, so the app correctly shows only its update screen (D-105). Updating it in CI from the API 36
image's WebView failed twice: that WebView needs the Trichrome static library, which my donor job couldn't locate on the API 36
image. Options for the coordinator: (a) keep trying a donor (Trichrome library), (b) a newer API 35 system image if one ships
WebView ≥ 128, (c) accept API 36 as the Reader check and test API 35 only for the update screen — real Android 15 devices get
WebView through Play. Recommendation: (c) now, (b) when such an image appears; (a) costs runner time with no sure end.
**Decided (coordinator, 9 Nov 07:12): (c).** API 36 is the Reader check; API 35 is tested only for the WebView update screen (D-105).

## Test-tool notes (my own bugs, fixed)
- R1: the WebView donor took only the WebView `.apk`; the API 36 WebView needs the Trichrome static library, so the API 35
  update failed (`INSTALL_FAILED_MISSING_SHARED_LIBRARY`) and API 35 stayed on 124. Donor now pulls the library too.
- R1: the "is Release inspectable" check matched any DevTools socket when the app wasn't running (empty pid); fixed.
- R1: the audit's dex listing ran with a relative path from another folder; fixed. Startup stops a mode after three failed launches.
- Round 10: the picker did not scroll to files below the fold (fixed 10b); Bind all asks for a folder, not a file name (fixed 10c);
  "Compress" is labelled "Reduce file size (Press)" and its card's `Press →` button is outside my card selector (still to fix).
- Round 18-pre:
  - Text, Markdown and HTML render where the page's `innerText` doesn't reach, so the content check now reads the accessibility tree.
  - `am start` from the shell can't grant a MediaStore file, so Share now goes through the Files app by touch.
  - My message selector missed `.msg`; fixed.
  - The Split card needs "Use current" first; fixed.
- Rounds 18 and 18b:
  - The Files app kept its last selection, so a second share sent two files. It is now stopped before each share.
  - A stuck adb call ended the whole suite; each case now recovers the device.
  - "Says where it went" now reads the Marks card's status line.
  - The locked-file tool check matched any "locked" text on screen; it now reads the app's messages only, with a screenshot of each tool.
  - The regression now starts from a fresh app (it was run with 14 tabs open).
  - Tamil page numbers are now tested on the Arrange desk.

## Round 28e (run 49205949135): SV-37 M-30 View rail by touch, tablet-36 and tablet-35 — platform/android 897f99d — **no result: my test was wrong**
- **SV-37a–d: not a verdict.** On the tablet in portrait (800 px wide) the View rail isn't shown at all: below 1000 px it folds into a
  "View" button on the Tools rail that opens the View card (`shell.css`: `.srail-view { display: none }`, `.rb-viewfold` shown under
  1000 px). My case looked for the rail in portrait and found a zero-size element (rail and Zoom in `[0, 0, 0, 0]`), so 37a and 37d
  failed and 37b and 37c passed on nothing. Screenshot `saves/01-sv37-before.png` (both tablets) shows the Tools rail with the View
  (sliders) button and no View rail. **Fixed (9fefcf82):** 37a–d now run in landscape, where the rail is shown; new 37e–g in portrait
  (one tap on View opens the card, one tap on a larger zoom chip acts at once, chips ≥ 44 px).
- **Why the run took 1 h 50 min for one case:** SV-37 finished at 03:44 and the emulator closed, but the host-record loop I added in
  round 28c kept running and held the step's output open until the step's 110-minute limit. **Fixed (901f2228):** the loop stops when
  the script ends and holds no output stream (tested locally: the step's pipe closes at once, the loop is gone).
  Round 29 was dispatched before both fixes, so its SV-37 repeats the portrait mistake and its emulator steps will again wait for the
  limit before uploading; SV-37 gets a short re-run (29b) on the tablets after round 29.
- R-10 (save suite): no crash or ANR on either tablet.

## Round 29 (run 49218393608): platform/android 661e8a4 (app as dde8f71) — patch 44 ahead (foundation-pr44 c48fed0) + engine step 4 (D-249: the parse engine in its own process), Mobile UI 8163664; all four emulators
Suites finished in about 80 minutes on each emulator (05:40–07:03 UTC); the jobs then sat to the 110-minute step limit (host loop, fixed in 901f2228 after this dispatch).

| Emulator | upgrade | window | design | drift | function | saves (1st half) | saves (2nd half) | at13 |
|---|---|---|---|---|---|---|---|---|
| phone-36 | 7/7 | 5/5 | 42/42 | 9/9 | 21 + 2 n/a | 56, 2 FAIL (SV-17 share, script) | 74, 1 FAIL (AT-43) | 1/1 |
| tablet-36 | 7/7 | 5/5 | 30/30 | 7, 2 FAIL (AT-37, AT-51) | 23/23 | 64, 3 FAIL (SV-33d script, SV-37 old check) | 74, 1 FAIL (AT-43) | 1/1 |
| phone-35 (donor WebView) | 7/7 | 5/5 | 42/42 | 9/9 | 21 + 2 n/a | 57/57 | 74, 1 FAIL (AT-43) | 1/1 |
| tablet-35 (donor WebView) | 7/7 | 5/5 | 30/30 | 8, 1 FAIL (AT-37) | 23/23 | 65, 2 FAIL (SV-37 old check) | 74, 1 FAIL (AT-43) | 1/1 |

- **The engine in its own process (D-249): no regression found in the app's behaviour across about 1,000 checks.** `in.chuvadi.reader:engine` starts (34 starts seen on tablet-36) and no app or engine crash or ANR anywhere (R-10 in every suite; the only FATAL is my test tool's UiAutomation). One open question: **AT-51** (below).
- **AT-31: closed.** SV-38 PASS on all four: Share and Open with from a sender that gave no access say "the app that sent it didn't give access", no tab opens.
- **R-08 upgrade** over round 28's build (49153046115): 7/7 on all four.
- **SV-33d Press (shelf):** PASS on phone-36, phone-35 and tablet-35 (card inside the screen, buttons ≥ 44, the pressed file in Downloads). tablet-36: my script — the Combine picker was still closing when my Back went in, so the app asked "Keep what you arranged?" and Press wasn't reached (screenshot `saves/18-sv33-press-card.png`). Fixed: wait for the picker to close, Cancel a stray question.
- **AT-37** (tablet Find): still there on this build — tablet-35 pages 3, 3, 3, 4, 4; tablet-36 3, 3, 3, 3, 4. Fix is in patch 45 (round 30). Phones 5/5.
- **AT-43** (Split › Choose file on a locked file, SV-25): still there on all four. Fix is in patch 45 (round 30).
- **AT-49** had no automatic check: added DR-9 (the Find box keeps "zephyrine" as typed) for round 30.
- **AT-51 (new, watching):** tablet-36 only, DR-6: after a cold restart the restored document didn't show during the 8-second watch. Passed on the other three and in every earlier round. Round 30 records the evidence.
- **SV-17 phone-36:** "Chuvadi" not found in the Files app's share sheet for `r18-shared.md`; passed in round 28 and on the other phone. My share-sheet scroll; watching.
- **SV-37a–d:** the old portrait check (round 28e's mistake): not counted. The corrected case runs in round 30.
- **D-221 memory stop:** not judged here: in this build the app couldn't read the engine's memory (Android 74282240 moved the stop into the engine).

## Round 30 (run 49236843589): platform/android ba5be3c — patch 45 (Reader main 172d177; Foundation f3b5917, Mobile UI 0e1eea2), engine step 4; all four emulators
With the host-loop fix the jobs ended when the suites did.

| Emulator | upgrade | window | design | drift | function | saves (1st half) | saves (2nd half) | at13 |
|---|---|---|---|---|---|---|---|---|
| phone-36 | 7/7 | 5/5 | 42/42 | 10/10 | 21 + 2 n/a | 57/57 | 75/75 | 1/1 |
| tablet-36 | 7/7 | 5/5 | 30/30 | 10/10 | 22, 1 FAIL (AT-49) | 67, 1 FAIL (SV-37e, script) | 75/75 | 1/1 |
| phone-35 (donor WebView) | 7/7 | 5/5 | 42/42 | 10/10 | 21 + 2 n/a | 57/57 | 74, 1 FAIL (SV-12a pinch, script) | 1/1 |
| tablet-35 (donor WebView) | 7/7 | 5/5 | 30/30 | 9, 1 FAIL (AT-51) | 22, 1 FAIL (AT-49) | 67, 1 FAIL (SV-37e, script) | 75/75 | 1/1 |

- **AT-37 closed:** Find lands on page 3 five times out of five on all four (DR-7x5; with Mobile UI's capture: desk scroll before / 1 s / 3 s, match on screen).
- **AT-43 closed:** Split › Choose file on a locked file says so at once, on all four (SV-25).
- **M-30 View rail by touch:** landscape, both tablets: one tap on Zoom in acts at once, the rail doesn't stay open, a swipe beside it doesn't open it, buttons ≥ 44 px (SV-37a–d PASS). Portrait: the View card opened on one tap (screenshot `saves/27-sv37-port-view-card.png`) but my check looked for "Zoom" where the card shows "ZOOM" (SV-37e, fixed). The zoom chips in that screenshot look smaller than 44 px: 37g will measure them in 30b.
- **Press on tablet-36** (SV-33d) PASS with the picker fix: Press now passes on all four.
- **AT-49 reopened:** phones fixed; on both tablets the Find box has no `autocapitalize`/`autocorrect`, showed "Zephyrine" on tablet-36 (Android 16), and the count stayed "…" with no match on screen (F-03). Details in BUGS.md.
- **AT-51 confirmed** (tablet-35 this time): after a cold restart the Reader screen shows Home, with the tabs kept and the document in "Pick up where you left off"; no page for 40 s. Both processes up. To Android.
- **R-08 upgrade** over round 29's build: 7/7 on all four. **No crash or ANR** from the app or the engine anywhere. SV-38 (AT-31) and SV-17 (share) PASS on all four.
- **SV-12a phone-35** two-finger pinch: my pinch didn't register this time (page 388 → 388); now 3 of 6 rounds on phone-35. I'll rework the pinch (two `input` streams are not truly simultaneous).

## Round 30b (run 49254358147): tablets, platform/android ba5be3c — drift, function, SV-37
- **AT-51 didn't repeat:** DR-6 PASS on both (page painted 6.6 s and 5.3 s after the restart, both processes up). 2 of 10 tablet runs now; Android is reproducing it (their platform check 11, 7a69cb6).
- **AT-49 still there** with the attributes in place: the tablet Find box (`.rfind-box`, `autocapitalize="off"`) held "Zephyrine" on both tablets (F-03) and "Burstwordtest" on tablet-35 (F-03b). My R30 DR-9 had read the command bar `.cmd-in` instead (which has no attributes): DR-9 now names the box it reads.
- **AT-53 (new):** the Find count shows "…" 2 s after Enter on both tablets, "1/1" with the match highlighted by 7 s. F-03 now times it.
- **AT-52 (new):** View card zoom chips and "Reset" are 22 px tall (SV-37e). The card itself opens on one tap. 37f–g didn't run: my script stopped on the "Reset" chip (fixed).
- **AT-37: my test, not a verdict.** In the rounds that missed (tablet-35 3 of 5, tablet-36 1 of 5) the desk didn't move at all from before Enter to 3 s after, with the keyboard down: the Find box had lost focus after my swipes, so no Find was made. **Correction to round 30:** its "AT-37 closed" stands withdrawn until round 30c, where each round taps the box first and records the focused box and its text.

## Round 30c (run 49265627729): tablets, platform/android fba6e6c (patch 45 + Mobile UI d7666f1 + P-14) — drift, function, SV-37
- **AT-37 verified on the tablets:** with the Find box tapped first, 10 of 10 Finds land on page 3 with the match on screen (3 of them from pages 4–5). One more look in the next full round, then closed.
- **AT-49 unchanged:** a fresh tablet Find box still capitalises the first letter (F-03 both, F-03b tablet-35), though `autocapitalize="off"` is on it; retyping into a box with text keeps lower case.
- **AT-53:** count shown after 2.14 s (tablet-35) and 3.06 s (tablet-36). F-03 now waits for it and passes.
- **M-30 View card (portrait):** one tap opens it, one tap on a chip zooms at once (SV-37e, f PASS); chips 22 px (SV-37g FAIL → AT-52).
- **AT-51 not seen** (DR-6 PASS, page in 2.8 s and 6.0 s): 2 of 12 tablet runs.
- **F-12 tablet-35:** my step didn't open a sheet (before: no sheet, no card), so Back went Home, which is right with nothing open. My script; it has happened before on tablet-35. Rework pending.

## Round 30d (run 49265731197): startup, phone-36 and tablet-36, platform/android fba6e6c
Cold start → ready 3,503 / 3,238 ms; cold Open with → ready 5,525 / 6,575 ms (medians of 12); every cold number higher than R11's
before the engine step (table in BUGS.md › AT-14). Warm ready n = 0 is my probe, as before.

## Round 30e (run 49288546448): tablet-36, tablet-35, phone-35 — platform/android fba6e6c — my script fixes and Mobile UI's AT-49 readings
- **AT-51 closed (my test):** DR-6, now waiting for Home before going to the Reader, PASS on both tablets.
- **AT-49 readings:** tablet Find box `inputType=0xa1` (no CAP_SENTENCES): the page asks for no capitals; the IME is Gboard and my keys come in through the emulator's virtual hardware keyboard, which Gboard auto-capitalises. Lowered to S4; real-tablet check T1 decides. Through the rail's real Find, tablet-35 F-03 PASS ("zephyrine", 1/1, page 3, count after 2.44 s).
- **AT-54 (new):** tablet-36, first letter doubled in a just-opened Find box ("zzephyrine", 0/0).
- **SV-37g:** still 22 px, as expected: Mobile UI's fix (1f7a9621) isn't in Android's pin yet.
- **My faults:** F-03c didn't open the command bar (tap at its centre opened nothing), and its Back then took the Reader Home, so F-12 ran on Home. Fixed (open by label; Back only when something is open; F-12 starts on the Reader).
- **phone-35:** the stock-WebView gate met "Pixel Launcher isn't responding" (the launcher, not the app; app alive, no crash) and SV-12's picker didn't open the file, so SV-12a didn't run. Environment, one run; SV-12a waits for the next round.

## Round 31 (run 50777924861): platform/android 9383869 (app as 0e9e783) — Reader main 263d085 (patches 46–47, pin pr47 063d684), Mobile UI f0d0a80; all four
| Emulator | upgrade | window | design | drift | function | saves (1st) | saves (2nd) | at13 |
|---|---|---|---|---|---|---|---|---|
| phone-36 | 7/7 | 5/5 | 42/42 | 10/10 | 20, 1 FAIL (AT-54) | 57/57 | 75/75 | 1/1 |
| tablet-36 | 7/7 | 5/5 | 30/30 | 10/10 | 23, 1 FAIL (F-03c, my check) | 70/70 | 75/75 | 1/1 |
| phone-35 (donor WebView) | 7/7 | 5/5 | 42/42 | 10/10 | 21 + 2 n/a | 57/57 | 75/75 | 1/1 |
| tablet-35 (donor WebView) | 7/7 | 5/5 | 30/30 | stopped (my script) | stopped (my script) | 66, 2 FAIL (picker, emulator) | 75/75 | 1/1 |

- **AT-52 closed:** View card chips ≥ 44 px on both tablets (SV-37g).
- **AT-53 fixed:** Find's count after 1.05 s (tablet-36) and 1.06 s (phone-35), was 2.1–3.1 s on the tablets.
- **AT-49:** tablet-36's Find box keeps "zephyrine" and "burstwordtest" now (F-03, F-03b); DR-9 PASS on all three where drift ran. The command bar check (F-03c) still didn't get the bar open: my step; it now records the button, takes a screenshot and tries Ctrl K.
- **AT-37:** DR-7x5 5 of 5 on phone-36, phone-35, tablet-36.
- **AT-54 still there, now on phone-36:** "zzephyrine" (details and lean in BUGS.md).
- **Press (SV-33d), AT-31 (SV-38), Back (F-12), pinch (SV-12a), upgrade (R-08) PASS everywhere they ran.** The pinch passed on the first try on both phones.
- **No app or engine crash or ANR.** tablet-36's one FATAL is my test tool's UiAutomation ("Bad file descriptor").
- **tablet-35:** a "Pixel Launcher isn't responding" dialog covered the app at 10:33 UTC. My drift and function scripts found no WebView and stopped (Python errors, my fault), and later the file picker didn't show for SV-29 and SV-30. WebView lookups now answer Wait and bring the app back (lib.webview_bounds_robust). Round 31b re-runs tablet-35 (and the command bar on tablet-36).

## Round 31b (run 50796252119): tablet-35, tablet-36 — platform/android 9383869 — drift, function, SV-29/SV-30
All PASS: drift 10/10, function 24/24, saves 8 + 1 recorded on both tablets. No crash.
- **AT-37 closed** (DR-7x5 5 of 5, now on all four). **AT-53 closed** (count 1.01 s and 0.65 s). **AT-49 closed for the emulators:** Find box and command bar keep lower case; the command bar opened on a tap this time and has `autocapitalize="off"` / `autocorrect="off"`; Enter there finds the word.
- **AT-54 not seen on the tablets** this time ("zephyrine", 1/1 on both): still open from phone-36 in R31.
- DR-6 cold restart PASS on both; the launcher dialog didn't come back. SV-29, SV-30 (Merge, pickers) PASS on tablet-35.
- **Round 31's build is fit for Arun's device run:** https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/50777924861 › Artifacts › android-packages, with AT-54 (first letter typed twice in a just-opened Find box, sometimes) listed as known.

## Round 31c (run 50824093343): phone-36, tablet-36 — function, AT-54 readings
F-03 PASS on both with the input events recorded (one insertText per letter, no composition); no doubling in 12 good attempts. F-03r's other 4 attempts didn't open Find (my step, fixed). Details in BUGS.md › AT-54.

## Round 32 (run 51003702862): platform/android cedc50d — Reader main a14b137 (patch 48, pin pr48 c12b865), Mobile UI da1c03e; all four
| Emulator | upgrade | window | design | drift | function | saves (1st) | saves (2nd) | at13 |
|---|---|---|---|---|---|---|---|---|
| phone-36 | 7/7 | 5/5 | 42/42 | 10/10 | 21, 1 FAIL (F-12, my step) | 57/57 | 75/75 | 1/1 |
| tablet-36 | 7/7 | 5/5 | 30/30 | 10/10 | 25/25 | 70/70 | 75/75 | 1/1 |
| phone-35 (donor WebView) | 7/7 | 5/5 | 42/42 | 10/10 | 21, 1 FAIL (F-12, my step) | 57/57 | 75/75 | 1/1 |
| tablet-35 (donor WebView) | 7/7 | 4, 1 FAIL (AT-55) | 30/30 | 10/10 | 20, 3 FAIL (launcher dialog) | 70/70 | 75/75 | 1/1 |

- **AT-54 not seen:** 0 doublings in 28 tries across all four (F-03, F-03r 6 of 6 each). Watching; Arun's real keyboard decides.
- **AT-37, AT-49 (Find box and command bar), AT-52, AT-53** still good: DR-7x5 5 of 5 everywhere, lower case kept, count after 0.61–1.12 s, View chips ≥ 44 px.
- **Upgrade** over round 31's build 7/7 on all four. **No app or engine crash**; tablet-35's one FATAL is my test tool's UiAutomation.
- **F-12 on both phones: my step.** Back went Home because nothing was open: the ⋮ tap didn't open the sheet this time. It now takes a screenshot and taps the ⋮ itself if nothing opened.
- **tablet-35:** "Pixel Launcher isn't responding" again: F-01a's picker didn't open and F-02/F-03 followed from that (environment). **AT-55 (new, watching):** during that dialog a resize to a third showed page 1 instead of 5. Round 32b re-runs window and function on tablet-35.
- **Round 32's build is fit for Arun's device run** (https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/51003702862 › Artifacts › android-packages), with AT-54 and AT-55 listed as watching.

## Round 32b (run 51023931822): tablet-35 + phone-36 — window, function — platform/android cedc50d
- **AT-55 confirmed as the app (S2):** phone-36, page 5 → a wider window (tablet shell) → page 1, same process (pid 4317), no system dialog. With R32's tablet-35 (third → phone shell → page 1), the page is lost whenever the shell switches. **Correction:** D-07b had started on page 1 in every earlier round (my step didn't move the page), so those passes didn't test this; fixed, with a setup check.
- **tablet-35:** function 25/25, window 5/5 (but started on page 1 again: the new setup check covers it), stock gate PASS; no launcher dialog this time.
- **F-12 phone-36 PASS** on the second tap: the first ⋮ tap again opened nothing (screenshot `function/14-f12-more-not-open.png`: the Reader, no sheet); the direct tap on ⋮ did. Watching whether a first tap after Find is lost (2 of 3 phone runs).

## Round 32c (run 51034173945): window suite on all four, real page-5 start — platform/android cedc50d
Setup on page 5 on all four (the new check). D-07b: phone-36 FAIL (wide → page 1, back to 5 at full; same process); phone-35, tablet-35, tablet-36 PASS (4–6 throughout). AT-55 is intermittent: 3 of 10 shell switches so far, none on same-shell resizes. The check now reads the page again 10 s after each resize.

## Round 33-pre (run 51547615027): patch 49 trial before merge, 24 Dec 14:10 IST: no verdict (compose stopped; no emulator time spent)
- Tried Foundation 8e8b2292 (PR #43, pieces 1-3) with Android's pins (Mobile UI da1c03e, Android cedc50d) to judge AT-55 and AT-54 early.
- Compose stopped at once: Mobile UI da1c03e doesn't merge cleanly into 8e8b2292 (7 files: PhoneShell, PhoneCommands, TouchSupport,
  reader.js, ChuvadiPdfReader.cs, the Hosting tests csproj, Foundation's build log). Mobile UI's own trial resolved this locally (build log,
  23 Dec 03:28) and hasn't pushed that merge.
- I won't hand-resolve seven files: the result would test my merge, not the build Android ships. Mobile UI's trial already showed AT-55
  0 of 16 through piece 2's hook. Round 33 waits for the real merge and Android's pin as planned. My setup, not a bug.

## Round 32d (run 51607833956): robust on phone-36 + tablet-36, platform/android cedc50d (patch 48), baseline for R-01x / R-01e
- 17 PASS + 1 n/a on each; no crash, no ANR.
- **R-01 was hollow (my fault):** it passed on "Opening damaged-truncated.pdf…" because "damaged" was in the file name. The screenshots show the
  app was right on all four files ("This PDF is damaged", Try to repair, Close this tab). Fixed: R-01 now looks for the app's words with the file
  name taken out.
- **R-01x n/a:** the per-page recovery banner shows only when a file opens and a page fails to draw. All my damaged files fail as a whole.
  Added three 3-page fixtures with page 2 broken (bad Flate data, missing content object, unparseable operators).
- **R-01e PASS** on both: no missing-engine bar.
- **Found AT-56:** a 0-byte file and random bytes get the damaged-PDF page with a Repair button.

## Round 32e (run 51618633433): robust on phone-36 + tablet-36, platform/android cedc50d (patch 48)
- 18 PASS, 1 FAIL on each; no crash, no ANR.
- **R-01 (all four damaged files):** PASS, now on the app's own words ("This PDF is damaged…"), in 0.7–5.6 s.
- **R-01b bad-page-flate.pdf:** opens with 3 pages. Page 2 is a "page 2" placeholder, pages 1 and 3 draw, and the banner "Some pages of this
  file couldn't be read. Try recovery ×" shows. The first file brought the banner, so the other two weren't needed.
- **R-01x FAIL:** the banner's Dismiss (×) is **17 × 17 px** on the phone (412 dp) and on the tablet (1280 dp). New **AT-57**. Mobile UI's
  80352cff gives it a 45 × 45 box; that lands with their merge, so it's judged again in round 33. Screenshot: `screenshots/r32e-phone-recover-banner.png`.
- **R-01e PASS:** no missing-engine bar.

## Round 32f (run 51647926641): AT-57 trial before Android takes it — Android cedc50d + Foundation c12b865 (patch 48) + Mobile UI 40184e5 (has 80352cff); robust on phone-36 + tablet-36
- 21 PASS, 2 FAIL on each; no crash, no ANR. Mobile UI 40184e5 merges cleanly into c12b865 (it doesn't carry patch 49 yet), so this is the build
  Android would make if it took only Mobile UI's head.
- **R-01x PASS:** the recovery banner's × is **44 × 44 px** on the phone (412 dp) and **45 × 45 px** on the tablet (1280 dp); it was 17 × 17 in R32e.
  AT-57's fix works; it closes when Android pins it.
- **R-01a FAIL on empty.pdf and not-a-pdf.pdf, as expected:** AT-56's fix (Foundation d00c8ffc, patch 50 piece 2) isn't in this build. Not a
  new finding. The damaged PDFs pass R-01a (they keep Try to repair).
- R-01, R-01b, R-01e and the other robust cases PASS as in R32e.

## Round 32g (run 51652963698): before-picture for patch 49 piece 1 — function on phone-36 + tablet-36, platform/android cedc50d (patch 48)
- New cases V-01..V-05 (text, Markdown and Word viewers). As expected on patch 48:
  - **V-01 FAIL on all three viewers:** `user-select: none`.
  - **V-02 FAIL:** a long press selects nothing.
  - **V-04 FAIL** on the tablet: Find reopened empty (it had found "1 found").
  - **V-05 PASS** on the tablet: the viewer Find's × is 44 × 44.
- **My faults, fixed:**
  - On the phone the ⋮ sheet didn't open on the first tap, so the viewer's Find never opened (V-04 n/a). That's the same first-⋮-tap miss as
    F-12 (now 3 of 4 phone runs). The step now checks the sheet and taps ⋮ again, and records how often the first tap misses.
  - V-03 passed on the tablet with nothing selected. It's now n/a when the long press selected nothing.
- **AT-54 seen again** on tablet-36 (F-03: `zzephyrine`, the keyboard re-sent the first key ~1 s after it). Details in BUGS. F-03r 6/6 clean on both.
- Other function cases as in R32.

## Round 33 (run 51657283678): patch 49 (Reader main b3edb68, D-261) — platform/android a0292e73 (Foundation 8891b78, Mobile UI bd88c1c), all four, all suites
- All four emulator jobs green; no crash, no ANR. upgrade 7/7, window 6/6, drift 10/10, design 42 (phones) / 30 (tablets), at13 PASS on all four.
- **AT-55 CLOSED:** D-07 setup on page 5, then 10 of 10 shell switches (phone ↔ tablet, both directions, all four) kept page 5, still page 5 after
  10 s, same process. (R32: 3 of 10 lost the page.)
- **Patch 49 piece 1 PASS on all four:** V-01 the text, Markdown and Word viewers' words have `user-select: text` (a text file's line numbers don't);
  V-02 a long press selects a word ("zephyrine", "Viewer", "Chuvadi"); V-03 the selected word fills the viewer's Find; V-04 Find keeps "zephyrine"
  after closing and reopening; V-05 the viewer Find's × is 44 × 44. The phone's first ⋮ tap opened the sheet every time this round (4 of 4).
- **AT-54 still open:** F-03 doubled the first letter on phone-36 and tablet-36 (`zzephyrine`); F-03r 24 of 24 clean. Same first-key re-send as R32g.
- **R-01x FAIL as expected (AT-57):** × 17 × 17 on all four; bd88c1c doesn't have Mobile UI 80352cff. **R-01a FAIL as expected (AT-56):** patch 50 isn't in.
  R-01, R-01b, R-01e PASS.
- **SV-21e / SV-21f FAIL on tablet-36:** the text mark took no words (my step: fixed, now checked and retried), so the card said Nothing to save. But
  Save as new PDF still opened the picker and left a **0-byte** `sv-locked-edited.pdf`, saying nothing: new **AT-58**. SV-21e passed on the other three.
- saves / saves-2: everything else PASS or recorded n/a, as in R32.

## Round 34 (run 51691052720): platform/android c5c0f8fc (patch 49 + Mobile UI 5c914be; Foundation 8891b78), all four, all suites
- All four emulator jobs green; no crash, no ANR. upgrade 7/7, window 6/6, drift 10/10, design 42/30, at13, function 31–34 PASS on all four;
  saves 57–70 and saves-2 75 PASS with the usual recorded n/a.
- **AT-57 CLOSED:** R-01x, the recovery banner's × is 44 × 44 on both phones and 45 × 45 on both tablets (was 17 × 17).
- **SV-21e PASS on all four** (now checks that its text mark took the words). AT-58 not exercised this round; still open.
- **AT-54:** F-03 clean on all four, F-03r 24/24 clean.
- **R-01a FAIL on all four, as expected:** AT-56's fix is patch 50, not yet pinned. Every other robust case PASS.
- No regressions against round 33. **This build is fit for Arun's device run** and replaces round 33's.

## Round 34b (run 51691235696): F-03k AT-54 cross-check — function on phone-36 + tablet-36, same build as round 34
- **F-03k PASS on both:** after an app restart, the first Find's keys were sent only once the keyboard showed as attached (0.2 s / 0.43 s), and the box
  kept `zephyrine`.
- **F-03 FAIL on tablet-36 (`zzephyrine`):** the usual first Find, typing 1.5 s after opening without waiting for the keyboard. F-03r 6/6 clean on both.
- Supports Mobile UI's reading (AT-54.md) that the doubling comes from the emulator's first injected key beating the keyboard's connection. Details in BUGS.

## Round 34c (run 51722790097): proving two new checks on the round 34 build (c5c0f8fc) — robust + saves SV-39 on phone-36 + tablet-36
- **SV-39 (AT-58) reproduces the bug 2 of 2:** a new file, an empty text box, Save as new PDF → the picker opens and `sv-nothing-edited.pdf` is left at
  **0 bytes** with no message, on the phone and the tablet. My first version recorded n/a because it looked for "Nothing to save" on the card, but the card
  up is the text box's own; fixed: SV-39 now judges the 0-byte file alone.
- **R-01s (cannot-show page buttons ≥ 44 px) FAIL as expected:** Try to repair and Close this tab are 32 px (phone) / 33 px (tablet) high on all four
  damaged-file pages. Mobile UI's 6ced0179 makes them 44 px; known pending item, closes when Android pins it.
- R-01a FAIL as expected (AT-56, patch 50 not pinned). Everything else PASS.

## Round 34d (run 51746142237): trial build Android c5c0f8fc + Foundation 8891b78 + Mobile UI 31fe17b8 (has 6ced0179) — robust + saves SV-39 on phone-36 + tablet-36
- **R-01s PASS on both:** the cannot-show page's Try to repair and Close this tab are now 44 px high on all four damaged-file pages (were 32–33 px). Mobile UI's
  6ced0179 works; it closes when Android pins it.
- **SV-39 FAIL on both (AT-58, the corrected check):** the empty text box, then Save as new PDF, still leaves a 0-byte `sv-nothing-edited.pdf` with no message. 4 of 4 now.
- R-01a FAIL as expected (AT-56, patch 50 not pinned). Everything else PASS.
