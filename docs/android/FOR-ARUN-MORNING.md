# Android: for Arun's decision (written overnight 3 Dec; newest at the top)

Each item has the options, what each costs, and my lean. Nothing here blocks tonight's work.

## 0. AT-46: "Open with Chuvadi" while Arrange is showing puts a PDF on the shelf and refuses a .txt (Android Test, round 24) — **decided (D-240, 3 Dec): option (a)**

Foundation's router gets an "opened" flag; Android passes it for Open with and Share. **Built 4 Dec** on main 38c40fe
(patch 43): `IncomingWay.Opened` from DocumentImport; device check 9 (PDF and .txt opened while Arrange shows go to the Reader).

**Why.** Every host hands incoming files to Foundation's one router (`IncomingFiles`; the handoff notes call it the one
route every host uses). When Arrange is showing, it sends them to the shelf: PDFs are added ("Added 1 file to the
shelf.") and anything else is refused ("Only PDF files can be added to the shelf."). That suits a file dropped onto the
window on desktop. For Open with or Share on Android, the person asked to open the file, and where it lands depends on
which screen the app was last left on.

| Option | For | Against |
|---|---|---|
| **(a) Foundation's router tells the two apart:** Open with, Share and a second launch with files always open as documents; a drop onto Arrange still goes to the shelf. Hosts say which it was (a small contract change; the Android host passes "opened") | One predictable rule for "open"; desktop drag-to-shelf kept; still one route | A small change in Foundation's contract and router |
| (b) The Android host bypasses the router and opens Open with and Share as tabs itself | No Foundation change | Breaks the one-route rule; Android then differs from a desktop second launch |
| (c) Ask each time while Arrange is showing ("Open it, or add it to the shelf?") | Never wrong | A question on every incoming file there |

**Lean: (a)**, close to Android Test's (a). It keeps one route and gives every host the same rule. The Android side is
about an hour once Foundation's contract says how to mark "opened"; I can write the proposal if Arun picks (a).

## 1. versionCode for store updates (Android Test's release note, 3 Dec; Android's to build) — **decided (D-240): option (a), built 4 Dec**

The Release build takes its versionCode from the CI run number; CI checks the signed apk (aapt2) and the installed app (dumpsys).

**Why.** Every build says `versionCode 1` (`ApplicationVersion` in `src/ChuvadiReader.Android/ChuvadiReader.Android.csproj`).
Play refuses an update whose versionCode isn't higher than the one installed, so the first update after release would
be refused. Not a Phase 1 blocker; it must be in place before the second store release.

| Option | For | Against |
|---|---|---|
| **(a) The release build takes its versionCode from the CI run number** (`-p:ApplicationVersion=<run number>`; versionName stays as set) | Can never be forgotten; always higher than the last | The numbers jump (1, 57, 63…), which only Play shows |
| (b) Raise it by hand in the release checklist | Tidy numbers | Easy to miss, and a miss means Play refuses the upload |

**Lean: (a)** (Android Test's lean too). About an hour in the workflow, plus a check that the .aab carries the number.

## 2. Android 15 (API 35) coverage — **decided (D-239, 3 Dec)**
One round per patch on API 35 with Android Test's donor WebView, plus one real Android 15 phone before release (item 4).
Android Test set it up from round 24i. Nothing changes in the Android build.

## 3. Play release: still waiting on Arun (from the 18 Nov handover)

These are not decisions for tonight, but nothing can move without them:
- **The final domain.** It sets the permanent application id (A-01; the placeholder is `in.chuvadi.reader`).
- **The upload key.** Created by Arun, kept out of every repo, with an offline backup. Then Play App Signing.
- **The listing:**
  - feature graphic 1024 × 500;
  - short and full description;
  - privacy policy URL;
  - content rating;
  - EULA link;
  - icon check (A-09).
- **The release path:** internal testing, then closed testing, then production.

## 4. Real devices

Everything so far has run on emulators. **Lean:** one mid-range phone (Android 15 or 16) and one tablet before the
first closed-testing release, with Android Test's checklist run by hand.

## 5. The app's working copies are never cleaned up (found from Android Test's R24l note, 3 Dec) — **decided (D-240): option (a), built 4 Dec**

At start-up, in the background, the host deletes copies in `open/`, `save/` and `folder/` that no saved state points at and that are over an hour old; their links go too. Device check 7h.

**Why.** On Android every document opened is copied into the app's cache (`cache/work/open/…`). So is every file saved
through Android's picker (`cache/work/save/…`) and every picked folder (`cache/work/folder/…`). The host deletes a copy
only when the copy itself fails. So the cache grows with every open and every save, by the full size of each file.
Android may empty an app's cache when storage runs low, but then restored tabs and Recent entries that point at those
copies would find nothing. Not a Phase 1 blocker for short tests; it matters for real use.

| Option | For | Against |
|---|---|---|
| **(a) Tidy at start-up, host only:** delete working copies that neither an open tab nor the Recent list (Core's `RecentFilesService`, 20 entries) points at | Cache bounded by the 20 recent files plus open tabs; Recent and restored tabs never break; no Foundation change | A file that drops off Recent is read from its source again if opened again (the usual way, through Open with or the picker) |
| (b) Delete a document's copy when its tab closes | Smallest cache | Recent breaks for closed files: Recent opens the copy's path directly, and nothing asks the host to bring it back |
| (c) Leave it to Android's cache clearing | No work | Clearing can come at any time, including under Recent and restored tabs |

**Lean: (a).** Checked: Recent stores the copy's path and opens it directly, so keeping what Recent points at is what
keeps it working. About half a day in the host, plus a device check (open, save, close, restart: the cache shrinks;
Recent still opens).

## 6. B-42 stays open on Android until the library fix or Android's engine step (patch 43 note, 3 Dec) — **decided (D-249, 14 Dec): (b), the engine step started; see item 8**

**What.** A crafted PDF with a very deep form-field tree makes the library's signature check grow with the depth. On
Linux, 10,000 levels took 576 MB and 100,000 levels took the app to 4–5 GB. Since patch 41, desktop and Linux run that
check in the engine, so it can't hurt the app. Android has no engine yet (that comes at D-202 step 4), so on Android it
runs in the app's own process, and a phone has far less memory. Foundation has sent it to the library chat as an ask
(bound the field-tree walk in `SignatureReader`); an app-side guard would be a workaround (D-161).

| Option | For | Against |
|---|---|---|
| **(a) Wait for the library's fix; Android Test measures k11 on the phone and tablet emulators meanwhile, so the size of the risk is known** | No workaround; one fix for every host without an engine (Android, Mac, the portal) | Exposed until the library ships it |
| (b) Bring Android's engine step (D-202 step 4) forward | Contains this and every other crafted-file crash on Android | Several days of work; the engine costs 0.2–0.7 s on the first open and about 46 MB (measured 18 Nov) |

**Lean: (a)** now, with (b) kept to plan. I've no evidence yet of how a phone behaves; Android Test's k11 run would
settle it.

## 7. A security advisory stops every build at restore (found 13 Dec, run 99) — Foundation's file, P-13 — **taken by Foundation (patch 44, piece 2), option (a); proven on Android in run 101; waits on patch 44's merge**

**What.** During the pause, GHSA-rqwp-67g9-2w53 (high) was published against Microsoft.Extensions.Validation 10.0.0 to
10.0.15, which the Blazor package Components.Web 10.0.0 brings in. With `-warnaserror`, NuGet's audit makes it an
error, so main 38c40fe no longer builds as it stands (Android run 99; the desktop hosts will hit it too). 10.0.16
(8 Dec) is clean.

| Option | For | Against |
|---|---|---|
| **(a) Ui.csproj: Components.Web 10.0.0 → 10.0.16 (P-13)** | Fixes it at the source for every host; one line | A patch-level move of the Blazor packages; every host's CI should run |
| (b) Pin only Validation 10.0.16 | Smallest move | A second Microsoft package kept in step by hand |
| (c) Silence the warning | Nothing moves | Hides a real advisory — not offered |

**Lean: (a).** Android's composition applies P-13 meanwhile, so Android stays testable; Foundation takes it for main.

## 8. Android's engine step (D-202 step 4, D-249): two small questions — details in `ENGINE-STEP-4.md` — **decided (D-251): E-A (a), E-B (a)**

- **E-A. Heap cap on low-memory phones.** Mono's cap is one per app, so D-221's 384 MB for low-memory phones can't
  be set per phone. **Lean (a):** 512 MB heap everywhere, with the per-phone whole-process stop (768 MB, or 512 MB on a
  low-memory phone) doing the low-memory job. (b) 384 MB everywhere; (c) no heap cap, the stop alone.
- **E-B. Files by path, not as open handles.** The engine runs as the app's own user and documents are already copies in
  the app's storage, so it opens paths as the desktop engine does. **Lean (a):** paths; (b) handles would change the
  shared contract for no gain now.

I'm building on the leans meanwhile.

## Information only (no decision needed)
- **GitHub's runners moved to Ubuntu 26.04** (the handover's watch item). CI is green on it; I'm keeping
  `ubuntu-latest` and will pin `ubuntu-24.04` only if something breaks.
- **P-12 (Back goes Home, D-234)** waits for Foundation's patch 39. If Foundation shapes the hook differently, the
  Android host adapts; no decision needed.
