# Android: for Arun's decision (written overnight 3 Dec; newest at the top)

Each item has the options, what each costs, and my lean. Nothing here blocks tonight's work.

## 1. Android 15 (API 35) is tested only up to the "update WebView" screen

**Why.** The API 35 emulator image has WebView 124. The app needs 128 or later, so on API 35 CI checks the screen
that asks to update WebView, not the app itself. Every gesture and platform check runs on Android 16 (API 36), phone
and tablet. Real Android 15 phones get WebView updates from the Play Store, so this is a gap in testing, not a fault
people would see.

| Option | For | Against |
|---|---|---|
| **(a) Keep it as is; one check on a real Android 15 phone before release** | No new tooling; the code paths are the same as on 16 | Android 15 is never covered by CI |
| (b) On the API 35 emulator only, install a newer WebView built by the Chromium project (a test tool, never shipped) | Full CI checks on Android 15 too | A download from Google's Chromium build storage in CI (a test-only external); the version has to be pinned and moved by hand |
| (c) Drop API 35 from CI | Saves about 10 emulator minutes a run | Loses the check that the update screen works, which is what Android 15 users with old WebView see |

**Lean: (a).** The real-device check is needed before release anyway (item 3).

## 2. Play release: still waiting on Arun (from the 18 Nov handover)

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

## 3. Real devices

Everything so far has run on emulators. **Lean:** one mid-range phone (Android 15 or 16) and one tablet before the
first closed-testing release, with Android Test's checklist run by hand.

## Information only (no decision needed)
- **GitHub's runners moved to Ubuntu 26.04** (the handover's watch item). CI is green on it; I'm keeping
  `ubuntu-latest` and will pin `ubuntu-24.04` only if something breaks.
- **P-12 (Back goes Home, D-234)** waits for Foundation's patch 39. If Foundation shapes the hook differently, the
  Android host adapts; no decision needed.
