# Mac — decisions for Arun

Open questions from the Mac chat, each with options and the Mac chat's lean. Strike or date an item when decided.
Newest first.

## ~~0. The right-click menu on a page~~ — decided: (a), D-248 (14 Dec). The Mac's own menu stays.

### (as raised, 3 Dec)
A real right-click on a PDF page shows WebKit's own menu: **Cut, Copy, Paste** (greyed with nothing selected) and
**Speech ›**. No Reload, Back or Inspect, so nothing in it can lose work; Esc closes it and the app answers again
(smoke, all four runners). Screenshots: `docs/mac/evidence/right-click-pdf-page-macos26.png`, `…-macos15intel.png`.
Chuvadi has no right-click menu of its own on desktop (the Ui handles `contextmenu` only on the phone layout).
- a. Leave it: it is the Mac's standard text menu; Copy and Speech work on selected text.
- b. Suppress it on the page (the shared Ui would cancel `contextmenu` on desktop; Foundation's change).
- c. A Chuvadi right-click menu (Rotate page, Snapshot, Bookmark…) — a design change, for the design owner.
**Lean: a.** It is harmless and platform-native; b removes Copy and Speech for no gain. Mac Test agrees after
checking seven places (page, left bar, tab strip, rail, status line, Find field, Excel cell) on patch 38.

## ~~1. Mac engine memory cap~~ — decided: (c), D-249 (14 Dec). Baked cap 1536 MB in `ChuvadiReader.Mac.csproj` plus the watched limit in `MacParseEngineHost`.

### (as raised, 18 Nov)
macOS cannot cap one child's memory, and on the Mac the .NET start-up code overwrites a cap set by the parent
(`docs/mac/D-198-helper-process-on-mac.md` §0). A cap baked into the app is honoured, but applies to the app too.
- a. One baked cap for app and engine (proven; the app is capped as well).
- b. No runtime cap; the app watches the engine's memory and ends it over the limit (short overshoot possible).
- c. Both: a generous baked cap (about 2 GB) as a backstop, and the watched limit for the engine.
- d. A separate engine program with its own start-up code (loses "nothing extra to ship").
**Lean: c.** Needed before engine step 4 on the Mac. **Evidence, 14 Dec** (D-198 note §0b): a 1536 MB cap baked into
the app is honoured — the engine refuses a large allocation cleanly and keeps running — and the whole app smoke
passed with the app itself under that cap; without a baked cap the kit's memory proof is not caught.

## ~~2. How the Mac app reaches people~~ — already decided (coordinator, 6 Nov; README "Decisions")
Direct download, signed and notarised, not sandboxed; App Store later. Still needed: the Apple Developer account
(after company registration) — until then the app is ad-hoc signed and macOS blocks it on first open.

## ~~3. Window placement~~ — decided: (a), D-249 (14 Dec). The Mac's own centring stays.

### (as raised, 17 Nov)
- a. Keep the Mac's own centring (`-[NSWindow center]`: a little above the middle on a large screen; Mac Test
  verified 1100×720 at 410,91 on 1920×1080).
- b. Exact middle of the screen.
**Lean: a** — every Mac app does it.

## ~~4. Help menu~~ — decided: (a), D-249 (14 Dec). Left as macOS gives it.

### (as raised, 18 Nov, M-01)
- a. Keep it as macOS gives it (only the system search field) until the Ui has help to open.
- b. Add a "Chuvadi Help" item now.
**Lean: a** — an item that opens nothing is worse.

## Not a decision, but waiting
- **M-33** (macOS 26 crash in Apple's RemoteTextInput) — D-249: Apple's bug. FB-2 is filed only if it comes back; at sign-off it is listed as a known Apple issue if it has not.
- **D-148 privacy line for the Print panel's Local Network prompt** — D-249: landed in patch 45 (A2b in `legal/PRIVACY-NOTICE.txt`). — `docs/mac/foundation/landed/D-148-privacy-notice-mac-printers.patch`
  still applies to `legal/PRIVACY-NOTICE.txt` (patch 38) and has not landed. Mac Test notes the line is not visible
  (M-22). Needs Foundation to route it, or Arun to drop it.
- **Apple Feedback FB-1** (AXPress crashes WebKit's content process on macOS 26, M-18) — `docs/mac/APPLE-FEEDBACK.md`;
  needs Arun's developer account to file.
