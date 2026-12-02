# Mobile UI — for Arun in the morning (overnight 2–3 Dec)

What I did overnight, and what needs your word. Each decision has options and my lean; nothing here is built
until you choose.

## Needs your decision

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
