# Mobile UI — for Arun in the morning (overnight 2–3 Dec)

What I did overnight, and what needs your word. Each decision has options and my lean; nothing here is built
until you choose.

**In short:** patch 38 merged, CI green, touch checks unchanged (652 pass at the four sizes after tonight's fixes). Four Android-test bugs that touch Mobile UI:
AT-47 and AT-48 fixed in my files; AT-42 found and fixed in Foundation's file (H-35, with Foundation); AT-37 not
reproduced. Patch 39 tried ahead: one gap found (H-36, with Foundation). Two small decisions below.

## Decided (D-240, 3 Dec 23:45 IST): M-1 → B (built), M-2 → A (kept)

## Needed your decision

### M-1. Phone Arrange's ⋮ sheet: where "Open session…" sits (D-227)
On Arrange, the ⋮ sheet shows the whole Document part first (16 rows: Open, Find, Save, Print…), then the
"Arrange" part with Open session…, which is only reached by scrolling to the bottom.
- **A. Keep it as it is.** For: nothing changes; it works. Against: the one Arrange item is the last of 17 rows.
- **B. On Arrange, show the Arrange part first, then Document.** For: what you came for is at the top; one small
  change in my PhoneShell. Against: the sheet's order differs by mode (Read keeps Document first).
- **C. On Arrange, show only the Arrange part (and Settings / Help).** For: shortest. Against: Document's rows
  (Save, Print, Properties of the reading tab) are gone from Arrange's ⋮; today they are reachable there.
- **My lean: B.**

### M-2. Tablet encoding chip on narrow tablets (D-205, built 18 Nov)
The whole note fits beside the page box only from 1100 px wide. Built: narrower, the chip shows the encoding's
name only ("UTF-8", red); the note is read aloud and is on the card it opens; below 760 px the chip sits under
the top bar. You haven't said yes or no to this.
- **A. Keep it (name only when narrow).** For: never covers Document ▾; still says something is off.
- **B. The note cut with "…" when narrow.** For: some of the words show. Against: "6 bytes don…" reads badly.
- **C. Under the top bar whenever the note doesn't fit.** For: the whole note always shows. Against: it then
  covers the top of the page.
- **My lean: A.**

## Done overnight (details in BUILD-LOG.md)
- Patch 38 (main 6ca4c94 = platform/foundation-pr38 e5aa4cd) merged and pushed (4a3bb13e); CI green.
- **AT-42** (phone: a save refused for Tamil or emoji was silent) — found the cause and the fix: the phone's
  floating Save as new PDF runs the Reader's command from outside the Reader, and nothing redraws the Reader, so
  the refusal written to the Marks card never shows (D-232's "Saved → …" on the phone too). The fix is in
  Foundation's file: **H-35**, every Reader command redraws the Reader after it runs (one place, 9 lines). It
  replaces H-33 (same cause, three commands only). Checked by finger at the four sizes; new check
  `tools/mobile-ui/markrefuse.py`. With Foundation now (hooks-19 = H-35 + H-34).
- **AT-37** (tablet: Find's Enter didn't go back to the only match after scrolling away) — not reproduced in the
  preview at 800×1280 or 1280×800 (4 of 4 rounds each, with a file whose word is on page 3 only). Nothing in my
  touch files changed Find between R18 (135eb21) and R19 (6e1d634): TouchSupport gained a comment, PhoneShell /
  PhoneCommands are phone-only. My guess, not checked: on the real tablet the page is still moving from the
  swipe (a fling) when Enter is pressed, and the fling wins over Find's jump. Worth one more round on Android with
  a pause before Enter, to tell.
- **Patch 39 tried ahead** (foundation-pr39 fff471a merged locally on top of platform/mobile-ui; not pushed):
  merges cleanly, hooks-19 applies. **M-30 on touch** (the rail opens when the pointer comes onto it): on the
  tablet a finger opens the rail at touch-down and it closes when the finger lifts, but a tablet's open rail is
  as wide as the folded one (72 / 60 px), so nothing moves under the finger; Find acted on the first tap. Zoom in
  and Fit width the same. No rails on the phone. Nothing for you to decide here.
- **AT-44 on patch 39, tried ahead** (phone): Back closes PDF Find, the ⋮ sheet and the View card first, then goes
  Home — but Find in an Excel / Word / text file was skipped (Back went Home). One small fix for Foundation, **H-36**,
  sent before patch 39 lands; with it all pass. New check `tools/mobile-ui/backorder.py`.
- **D-226 (Arrange thumbnails as small pictures, in patch 39)**: covered by the trial's full suite — turned pages
  (turned.py 13 / 13), long-press drag and pinch (checks.py, gestures.py, pinchmarks.py), page operations and
  Arrange questions all pass at the four sizes. Memory before/after stays with the Windows chat's script.

- **AT-47** (Android test, tablet landscape: two Arrange shelf tools 43 px) — fixed in my mobile.css (a fixed 44 px
  minimum; the preview's Chrome drew them 44, the tablet's font 43, which is why my own audit missed it).
- **AT-48** (Android test, phone: the Press card's controls 14–34 px) — fixed in my mobile.css for all of Arrange's own
  dialogs (Press, page numbers, Interleave, Watermark, Header & footer, Properties): every control a 44 px box,
  drawn as before. Android test lists AT-47 and AT-48 as "with Foundation for patch 42" — both are mine and done.

## With Foundation (diffs, pros and cons in FOR-FOUNDATION.md)
- `proposal/mobile-ui-hooks-19.patch` = **H-35** (every Reader command redraws the Reader: AT-42, and the phone's
  route to D-214's Excel switch) + **H-34** (feature list, D-214).
- `proposal/for-pr39/H36-back-closes-a-viewers-find.patch` — **H-36**, to fold into patch 39 (AT-44 for a viewer's Find).

## Still mine, not urgent
- `closework.py` leaves an empty extra desk behind on the preview host (a test tidy-up only).
