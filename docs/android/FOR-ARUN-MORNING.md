# Android: for Arun's decision (written overnight 3 Dec; newest at the top)

Each item has the options, what each costs, and my lean. Nothing here blocks tonight's work.

## 0. AT-46: "Open with Chuvadi" while Arrange is showing puts a PDF on the shelf and refuses a .txt (Android Test, round 24)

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

## 1. versionCode for store updates (Android Test's release note, 3 Dec; Android's to build)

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

## 5. The app's working copies are never cleaned up (found from Android Test's R24l note, 3 Dec)

**Why.** On Android every document opened is copied into the app's cache (`cache/work/open/…`). So is every file saved
through Android's picker (`cache/work/save/…`) and every picked folder (`cache/work/folder/…`). The host deletes a copy
only when the copy itself fails. So the cache grows with every open and every save, by the full size of each file.
Android may empty an app's cache when storage runs low, but then restored tabs and Recent entries that point at those
copies would find nothing. Not a Phase 1 blocker for short tests; it matters for real use.

| Option | For | Against |
|---|---|---|
| **(a) Tidy at start-up:** delete working copies that no open tab uses and that haven't been touched for, say, 7 days. Recent entries whose copy is gone re-import from the original document (the host keeps its link and, for picked files, a lasting grant); if that is gone too, Recent says so | Cache stays bounded; nothing open is touched; host-only | Re-opening an old Recent file reads it again from its source; a file shared once (no lasting grant) can't come back from Recent after 7 days |
| (b) Delete a document's copy when its tab closes | Smallest cache | Re-opening from Recent always reads the source again; same limit for one-off shares |
| (c) Leave it to Android's cache clearing | No work | Clearing can come at any time, including under an open tab's restored session |

**Lean: (a)**, with the 7 days as a setting only if Arun wants one. About a day in the host plus device checks. It
needs one look at how Recent stores Android paths (host or Foundation); I'll check that before building.

## Information only (no decision needed)
- **GitHub's runners moved to Ubuntu 26.04** (the handover's watch item). CI is green on it; I'm keeping
  `ubuntu-latest` and will pin `ubuntu-24.04` only if something breaks.
- **P-12 (Back goes Home, D-234)** waits for Foundation's patch 39. If Foundation shapes the hook differently, the
  Android host adapts; no decision needed.
