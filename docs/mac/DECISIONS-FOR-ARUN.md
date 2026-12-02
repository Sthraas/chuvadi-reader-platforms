# Mac — decisions for Arun

Open questions from the Mac chat, each with options and the Mac chat's lean. Strike or date an item when decided.
Newest first.

## 1. Mac engine memory cap (D-198 / D-202, engine step 4) — raised 18 Nov
macOS cannot cap one child's memory, and on the Mac the .NET start-up code overwrites a cap set by the parent
(`docs/mac/D-198-helper-process-on-mac.md` §0). A cap baked into the app is honoured, but applies to the app too.
- a. One baked cap for app and engine (proven; the app is capped as well).
- b. No runtime cap; the app watches the engine's memory and ends it over the limit (short overshoot possible).
- c. Both: a generous baked cap (about 2 GB) as a backstop, and the watched limit for the engine.
- d. A separate engine program with its own start-up code (loses "nothing extra to ship").
**Lean: c.** Needed before engine step 4 on the Mac.

## 2. How the Mac app reaches people — raised 18 Nov
- a. Direct download, signed with a Developer ID and notarised.
- b. Mac App Store (needs the sandbox: opening/saving by path changes, the engine needs the inherit entitlement).
- c. Both, store later.
**Lean: a first.** Either way a Developer ID is needed before anyone outside the team gets the app: macOS blocks
the current ad-hoc signed app on first open.

## 3. Window placement — raised 17 Nov
- a. Keep the Mac's own centring (`-[NSWindow center]`: a little above the middle on a large screen; Mac Test
  verified 1100×720 at 410,91 on 1920×1080).
- b. Exact middle of the screen.
**Lean: a** — every Mac app does it.

## 4. Help menu — raised 18 Nov (M-01)
- a. Keep it as macOS gives it (only the system search field) until the Ui has help to open.
- b. Add a "Chuvadi Help" item now.
**Lean: a** — an item that opens nothing is worse.

## Not a decision, but waiting
- **D-148 privacy line for the Print panel's Local Network prompt** — `docs/mac/foundation/D-148-privacy-notice-mac-printers.patch`
  still applies to `legal/PRIVACY-NOTICE.txt` (patch 38) and has not landed. Mac Test notes the line is not visible
  (M-22). Needs Foundation to route it, or Arun to drop it.
- **Apple Feedback FB-1** (AXPress crashes WebKit's content process on macOS 26, M-18) — `docs/mac/APPLE-FEEDBACK.md`;
  needs Arun's developer account to file.
