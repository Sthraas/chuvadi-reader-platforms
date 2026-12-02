# Android: for Arun's decision (written overnight 3 Dec; newest at the top)

Each item has the options, what each costs, and my lean. Nothing here blocks tonight's work.

## 1. versionCode for store updates (Android Test's release note, 3 Dec; Android's to build)

**Why.** Every build says `versionCode 1` (`ApplicationVersion` in `src/ChuvadiReader.Android/ChuvadiReader.Android.csproj`).
Play refuses an update whose versionCode isn't higher than the one installed, so the first update after release would
be refused. Not a Phase 1 blocker; it must be in place before the second store release.

| Option | For | Against |
|---|---|---|
| **(a) The release build takes its versionCode from the CI run number** (`-p:ApplicationVersion=<run number>`; versionName stays as set) | Can never be forgotten; always higher than the last | The numbers jump (1, 57, 63…), which only Play shows |
| (b) Raise it by hand in the release checklist | Tidy numbers | Easy to miss, and a miss means Play refuses the upload |

**Lean: (a)** (Android Test's lean too). About an hour in the workflow, plus a check that the .aab carries the number.

## 2. Android 15 (API 35) coverage: already decided, with a new option from Android Test

The coordinator decided (c) on 9 Nov: API 36 is the Reader check, and API 35 only checks the WebView update screen.
Android Test now proposes **(d)**: their donor job takes Google's own WebView out of the API 36 image already in CI
(no outside download) and runs one full round per patch on the API 35 phone and tablet. **Lean: agree with (d)**,
since it uses existing tooling and no externals. It's Android Test's work; nothing changes in the Android build. My
overnight alternative, a Chromium-built WebView, is withdrawn: it needed an outside download, which (d) avoids.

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

## Information only (no decision needed)
- **GitHub's runners moved to Ubuntu 26.04** (the handover's watch item). CI is green on it; I'm keeping
  `ubuntu-latest` and will pin `ubuntu-24.04` only if something breaks.
- **P-12 (Back goes Home, D-234)** waits for Foundation's patch 39. If Foundation shapes the hook differently, the
  Android host adapts; no decision needed.
