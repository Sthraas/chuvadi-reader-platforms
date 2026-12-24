# Mobile app UI → Foundation: hooks and hand-off (updated 22 Dec)

**Android's `compose.sh` does not apply these patches** (since 9 Nov). A hook reaches Android builds only when
Foundation lands it. (Earlier rounds here said otherwise; that was wrong.)

## Heads-up for Foundation (24 Dec): patch 50 piece 1 (missing-engine bar, cdb86c3e) on touch: nothing to land yet
- Its Hide button reuses `.rrecover-x` (17 px drawn). Mobile UI now gives `.rrecover-x` a 45 px tap box on phone and tablet (mobile.css, drawn
  and placed as before), so the bar's Hide and the recovery banner's close both meet 44 px by touch.
- On a 412 px phone the message (about 100 characters) wraps to 3 lines inside `max-width: calc(100% - 24px)`, so the bar is about 70 px tall.
  `.rsigbanner.below-engine { top: 64px }` would then overlap it on a signed file when both show. Possible directions, yours to weigh: put the
  two in one column (one absolutely placed wrapper, flex column, gap) so the second follows whatever height the first has; or below the
  bar on touch only. I'll check it by touch when patch 50 can be tried.

## Note for Foundation (24 Dec): your copy of the preview's PreviewServices.cs lost my AT-09 line
platform/foundation 8e8b2292 and foundation-pr49 have a PreviewServices.cs without the 5 lines that draw "zephyrine" at the foot of page 3
(the Find check, AT-09). With your copy taken whole, Find in the preview finds 0/0 and checks.py fails on the phone. When the preview
files are merged, keep your `form-factor?ff=` hook **and** that block. Nothing for you to send. I'll do it in my merge, and the recipe is in
`for-android-test/PATCH49-MERGE.md`. platform/foundation also still carries older copies of PhoneShell / PhoneCommands / TouchSupport,
so take Mobile UI's versions of those.

## Withdrawn: H-39 (22 Dec): superseded by patch 49 piece 2 (8231b053), which also keeps the exact line
Nothing outstanding for Foundation. Piece 2 restores by page and fraction, and a late dispose leaves the new desk alone; my `shellswitch.py`
passes on it (0 of 10 and 0 of 6, build log 160). The preview hook clash goes their way: I keep piece 2's `POST /__preview/form-factor?ff=`
and drop my `formfactor?to=` when patch 49 merges (`shellswitch.py` already tries theirs first). H-39's diff, for the record:
`proposal/superseded/H39-shell-switch-keeps-page.patch`. What I sent:
- **What Android test saw (R32–R32c):** when the window crosses 600 dp (split screen, a foldable, rotating a small tablet) and the shell
  switches phone ↔ tablet, the document sometimes goes to another page, page 1 included. Same process; never on a same-shell resize.
- **Why:** MainLayout renders the page body inside `PhoneShell` on the phone and in the other branch on tablet and desktop, so a
  shell switch rebuilds the Reader. The new Reader puts the tab back with `setScrollTop(tab.ScrollTop)`, a **pixel offset of the old
  layout**. Logged in the preview at each restore: the tab's page was right (5), but the offset had already been re-recorded while the
  window resized under the old layout, and at the new layout's page width it landed on 6, then 7.
- **The change:** the restore calls a new `restoreScroll(desk, top, page)`. It sets the offset exactly as before; if the page at the top
  of the desk is then not the tab's page, it scrolls to the tab's page (its top, instantly) and records the anchor. Same layout, same page:
  nothing changes.
- **For:** the smallest change that fixes it; the pixel-exact return (Home and back on the same layout) is untouched; no Core change.
  **Against:** after a shell switch the reading position comes back at the top of the page, not the exact line (a page + fraction
  restore would keep the line, but needs the tab to carry the fraction, a Core field). The other way, keeping the Reader alive across
  the switch by giving the page body one place in MainLayout, would keep everything (zoom, open cards, Find), but it changes MainLayout's
  and PhoneShell's structure and needs a full re-check of the phone layout: more than this bug needs now.
- **Checked in the preview** (new test hook `/__preview/formfactor?to=phone|tablet`, which stands in for the Android host's
  `FormFactorChanged`; new `tools/mobile-ui/shellswitch.py`): an 8-page PDF on page 5, 10 switches with the window resized first and 6 with
  the shell first. **Without H-39: 8 of 10 lost the page** (5 → 6 → 1 → 7 → … → 8 → 1). **With H-39: 0 of 10 and 0 of 6** (page 5 at
  1 s, 4 s and 10 s every time). Same layout, Home and back: scrollTop 2456 → 2456 (unchanged).

## Note for Foundation (21 Dec): AT-54, first letter doubled in a just-opened Find box (Android)
Not caused by my tap hold (first seen in R30e before it existed; the hold has ended before typing starts in F-03). My lean: the
Find boxes' `@bind:event="oninput"` write-back while an Android input method is still composing the first letter. Details and
the readings that would settle it: `docs/mobile-ui/for-android-test/AT-54.md`. Possible directions if it's confirmed (yours to
weigh): don't write the box's value back while `isComposing`, or have the box send its value without Blazor re-setting it
(an uncontrolled input that only reports). Nothing to land from me.

## Notes for Foundation (14 Dec, patch 47 trial), nothing to land
- **H-38 landed in patch 47 (piece 5) exactly as sent.** It moves to `proposal/landed/` when patch 47 is merged here.
- **Flaky test:** `DeepWorkTests.Several_documents_can_draw_at_once_up_to_the_limit` (changed by patch 47 piece 2) failed once
  in three full ChuvadiReader.Tests runs on a 2-core box (passed in the other two, and 5 / 5 alone). It looks timing-bound
  under load.
- **A tap on Find now holds keys typed before the box has the focus, as Ctrl F does** (my mobile.js, touch shells): see
  BUILD-LOG 14 Dec 20:02. If you'd rather the Find and command-bar tap paths call `expectTyping` themselves (which would
  cover a mouse click on the desktop too), say so and I'll send it as a diff and take mine out.

## Was outstanding: H-38 (`proposal/mobile-ui-hooks-22.patch`, 14 Dec)
Applies on Reader main 172d177 (merged here) and on foundation-pr46 38ed5fa (tried).

### H-38: the command bar's box doesn't capitalise or correct either (AT-49 reopened, round 30)
(`Ui/Components/Shell/CommandBar.razor` 1 line: `proposal/H38-command-bar-no-autocapitalize.patch`)
- **What round 30 saw:** on both tablets the box holding "zephyrine" had `spellcheck="false"` but no `autocapitalize`
  or `autocorrect`, and on tablet-36 (Android 16) it held "Zephyrine". That box is **not** a Find box: it is the
  command bar's `cmd-in` ("Find or do anything…"). On the tablet three controls have titles starting "Find" —
  the top bar's `tb-cmd` "Find or do anything (Ctrl K)", the left bar's "Find (Ctrl F)" and the rail's "Find
  (Ctrl F)" — and Android test's `tap()` takes the first visible one, which is the command bar. H-37 covered the
  real Find boxes (`rfind-box`, `sf-input`); it is landed and works (the phones pass, where `command()` reaches the
  ⋮ sheet's Find).
- A person on a tablet who taps the top bar's magnifier types into this box too, so it should leave words as typed.
- The change: `autocapitalize="off" autocorrect="off"` beside the existing `spellcheck="false"` on `cmd-in`.
- **For:** the same standard attributes as H-37, no code; the last text box a person searches in that still had
  capitals on. **Against:** none on the desktop (these attributes do nothing with a hardware keyboard).
- Checked in the preview (tablet, 1280×800): tap the top bar's "Find or do anything", type, Enter → the box has
  `autocapitalize="off"`; Enter runs Find for the word (1 / 1, page 3, the command bar closes).
- **The count staying "…" on the device (F-03):** not reproduced here — from the command bar, Enter finds 1 / 1 and goes
  to page 3 in the preview. Android test's 30b records whether it finishes after 7 s; if it doesn't, that is the
  command bar's Find on Android (Foundation / Android host), not the touch layer.

## Landed: none outstanding before H-38 (14 Dec, patch 45)
H-37 landed in patch 45 (Reader main 172d177, D-252) exactly as sent; its patch is in `proposal/landed/`
and `mobile-ui-hooks-21.patch` is removed. The section below is kept for the record.

## Landed: H-37 (was `proposal/mobile-ui-hooks-21.patch`, 14 Dec; landed in patch 45)
Applies on foundation-pr43 (merged here) and on foundation-pr44 c48fed0 (tried).

### H-37: the Find boxes don't capitalise, correct or spell-check (AT-49)
(`Ui/Pages/Reader.razor` 2 lines, `Ui/Pages/Bench.razor` 1 line: `proposal/landed/H37-find-boxes-no-autocapitalize.patch`)
- **AT-49** (Android test R24j, tablet API 35, Gboard): Find, type `burstwordtest` quickly → the box holds
  "Burstwordtest". The keyboard capitalises the first letter of a field it takes for a sentence. Find is
  case-insensitive today, so results don't change, but the box shows what the person didn't type, and a
  case-sensitive option later would search the wrong thing.
- The change: `autocapitalize="off" autocorrect="off" spellcheck="false"` on both `rfind-box` inputs (a PDF's Find
  and a viewer's Find) and on the shelf's "Search this file…" (`sf-input`) — Android test's suggested fix.
- **For:** standard attributes, no code; a phone or tablet keyboard leaves a search word as typed. **Against:** on
  the desktop the Find box no longer draws spell-check squiggles (a search word shouldn't have them anyway);
  nothing else changes there.
- Not checkable in headless Chrome (it has no Gboard); built and the attributes present. Android test's
  re-test is the proof.

## Earlier: none outstanding (4 Dec, patch 43)
H-35, H-34 and H-36 landed in patch 43 (foundation-pr43 3286c0f, Reader main 38c40fe), exactly as sent; moved to
`proposal/landed/`. Merged here as edebe60c.

**Patch 43 and my mobile.css again:** your AT-50 desk-menu sheet rules are kept as you wrote them. The merge brought
your phone-only AT-48 lines back with them; I left them out again, as on 4 Dec 02:27 (mine cover AT-48 on phone and
tablet, drawn as before). Checked AT-50 by finger at the four sizes (`tools/mobile-ui/deskmenu.py`, new): the sheet
inside the screen, all 23 items 44 px rows once scrolled to, Done closes.

## Earlier: H-35, H-34 and H-36 (`mobile-ui-hooks-20.patch`, landed in patch 43)
Against foundation-pr42 bd89b7c (patches 39–42; Reader main c3d8452), merged here as 78412e25; all three apply,
together and alone: `proposal/H35-reader-commands-redraw-the-reader.patch`, `proposal/H34-features-excel-hidden-parts.patch`,
`proposal/H36-back-closes-a-viewers-find.patch`. The coordinator says they go into patch 43.

**Patch 42's AT-47 / AT-48 lines in my mobile.css — left out at the merge.** Patch 42 piece 2 (fad14e42) appended
rules for AT-47 (shelf tools) and AT-48 (Arrange's cards) to the end of my file. Both were already fixed there
(3 Dec, 010aac7 and 5045e4b), on phone and tablet, each control a 44 px box drawn as before. Yours are phone-only
for AT-48, make the buttons visibly taller, and your `.folder-row .link { padding: 0 8px }` would undo my
padding bands on "change…". So at the merge I kept mine and left yours out; mine measure 44 px for every one of
AT-47's and AT-48's controls here at the four sizes (Android test's own re-test is to come). Your M-30 `.srail.open` lines in the same file are kept as you
wrote them. For next time: a change you need in mobile.css, send it to me and I'll put it in (as I send you
diffs for yours) — saves us both a conflict.

### H-36: Back closes a viewer's Find too (AT-44)
(`Ui/Pages/Reader.Shell.cs`, +5 / −1: `proposal/H36-back-closes-a-viewers-find.patch`; first sent against foundation-pr39 fff471a)
- Patch 39's AT-44 makes Back close the Find bar first, but it looks at `_findOpen` (a PDF's Find) only. Find in a
  Word, Excel, text or web file is `_viewerFindOpen`, so there Back skips it and goes Home. Tried on the phone with
  patch 39 merged locally: PDF Find ✓, ⋮ sheet ✓, View card ✓, **Excel Find ✗ (Home)**.
- The change: `OnBackRequested` also answers when `_viewerFindOpen`, and closes it with `CloseViewerFind()`.
- **For:** one more case of the same rule (D-236 (a)). **Against:** none I can see.
- Checked with it (patch 39 + hooks-19 + H-36): `tools/mobile-ui/backorder.py` (new) 6 / 6 at 412×915 and 915×412.
  Now in the outstanding set (hooks-20), with patch 39's code merged here.

### H-35: every Reader command redraws the Reader (AT-42; D-214 on the phone; replaces H-33)
(`Ui/Pages/Reader.Shell.cs`, +9 / −2)
- Reader's commands run from outside the Reader too: the phone's ⋮ sheet and floating button, a shortcut through
  the shell (Ctrl S…), a native menu bar. There nothing redraws the Reader, so what the command changed waits for
  the next redraw. Seen:
  - **AT-42** (Android test, open, phone 3 of 3): a mark with Tamil or emoji, then the phone's floating **Save as new
    PDF** — `SaveMarkup` refuses before the picker and `ShowMarkSaveError` puts the reason on the Marks card, but
    the card never shows. Reproduced in the phone preview: nothing on screen for 3 s. D-232's "Saved → …" on the
    phone goes the same way.
  - D-214 on the phone: ⋮ › View options set `_card` but no card came (H-33's case); `v.find`, `v.outline` too.
- The change: where the Reader hands its lists to the shell, each command is wrapped so it redraws after it runs:
  `Shell.SetDocumentMenu(DocumentMenuItems(tab).Select(Redrawing)…)`, `Shell.RegisterCommands(this,
  ReaderCommands(tab).Select(Redrawing)…)`, with `Redrawing(c) => c with { Run = async () => { await c.Run();
  await InvokeAsync(StateHasChanged); } }`.
- **For:** one place; every command, now and later; nothing to remember per command; the `T(...)` helper's
  StateHasChanged becomes harmless (a second redraw in the same turn is cheap). **Against:** a command run from
  the Reader's own buttons isn't affected (they don't go through the list), so no double work there; a command
  that navigates away (Close, Home) redraws a Reader that is going — `InvokeAsync(StateHasChanged)` on a disposed
  component is a no-op in Blazor, and the four touch sizes ran clean with it.
- Checked with it applied: `tools/mobile-ui/markrefuse.py` (new, AT-42) at the four sizes — the refusal shows
  within 2 s, on top, the mark kept; without H-35 the phone fails. `xlhidden.py` (the D-214 route) 9 / 9 at both
  phone sizes.

### H-34: the feature list gets D-214 (`docs/FEATURES.md`, coordinator's ask of 30 Nov)
- A new "The viewers" heading after the Bench, with feature 23: Excel shows every row of its sheets, as Excel
  does — hidden rows, columns and sheets are not there until "Show hidden rows, columns and sheets" is on, then
  greyed, view only, hidden sheets' tabs marked; where the switch is on a computer, a tablet and a phone.
- Numbered 23 so the Bench's 9–22 keep their numbers. **Against:** FEATURES.md has no Word or text entries yet,
  so the new heading starts with Excel alone.

### Patch 36 (1 Dec): what I saw by finger
- **D-227 (Web UI's diff, in my PhoneShell and PhoneCommands):** merged with my `ViewOptions` (one conflict, both
  kept). "Open session…" is a 44 px row in Arrange's ⋮ sheet under an "Arrange" heading, not there outside Arrange;
  the tablet keeps the rail's Session… (menu items 44 px). It is in my files already, so nothing to move.
- **D-225 (1):** Protect › Stamp's Header / footer part says it comes back with the next update; the desk ···
  item is greyed, 44 px, and a finger's tap says why.
- **D-225 (2):** the password question by finger. Mine, fixed in mobile.css / mobile.js: its field was 39 px tall
  (44 on touch now), and in phone landscape with the keyboard up (915×212) the field sat under the question's
  sticky answers (my rule); a field in a question card now scrolls to clear them when the window shrinks.

### Answered by B-40 (patch 36): the sheet counter and hidden sheets (D-214)
B-40 makes the pager, the number box and a swipe skip hidden sheets. The counter still counts every sheet
("sheet 1 / 4", "4 sheets" with two tabs shown), which I take as your choice; nothing more from me.

### Earlier finding (30 Nov), for the record: the sheet counter counts hidden sheets (D-214)
- `XlsxView` reports `_wb.Sheets.Count` to the counter and the status line, and `i + 1` as the position. With
  hidden sheets left out (D-214's default), a workbook showing two tabs says "sheet 1 / 4" (phone app bar,
  desktop status bar) and "4 sheets"; a sheet after a hidden one would show a position one too high. (Not
  checked: what typing a number in the counter does when it names a hidden sheet.) Seen with `layout.xlsx` (Secret hidden,
  Deep very hidden). Counting the shown sheets would match the tabs; your call whether "4" is wanted.

## Earlier

**Landed in patch 34:**
- **H-30** in Foundation's own form (B-36): the held Redaction button answers a tap (`SayRedactionHeld`), and
  Save redacted copy stays, greyed with the same reason, instead of being left out as H-30 had it. Fine by me —
  checked by finger at the four sizes. Moved to `proposal/landed/`.
- **AT-30**: Foundation's PhoneToolStrip now answers a tap on a greyed tool with its reason; at the merge I took
  Foundation's file and dropped my `OnReason` wiring in PhoneShell (my a6e9016 did the same thing).
- H-27, H-28 and H-29 (in since patch 33). Foundation's mouse proof `tools/PixelProof/excel-resize.js` on H-28,
  run on the merged tree (desktop 1440×900, `hasTouch`): 19 / 19 pass, M-29 included.

### H-32: the touch shells get the status-bar slot (D-205, F-5 option B)
(`Ui/Layout/MainLayout.razor`, +2 / −1)
- D-205 puts the text encoding on touch: the phone's ⋮ row "Text encoding…" shows the encoding as its value
  and, while bytes don't fit, the note in red under the label; the tablet shows a small chip beside the page
  box only while there is a note (a tap opens "Read this file as"). All of that is in my files (PhoneShell,
  TouchSupport, mobile.css).
- What it reads, `StatusBarSlot` (D-191), is MainLayout's private `_statusSlot`, cascaded only around `@Body`.
  PhoneShell and TouchSupport sit outside that cascade, so they can't get it. (F-5 said "all in my files"; that
  was wrong — this one hook is needed. Sorry for that.)
- The change: pass it as a parameter, `StatusSlot="_statusSlot"`, to TouchSupport and to PhoneShell. Both lines
  are inside the touch-only branches, so the desktop and portal layouts render the same and Windows startup does
  no more work.
- Without H-32 my code shows nothing new (the row reads as before, no chip); with it, checked by finger at
  412×915, 915×412, 800×1280, 1280×800 (and 1024×1366, 600×960) with `tools/mobile-ui/encnote.py`: 44 px, on top,
  inside the screen; the chip never covers the page box, Document ▾ or Search; it goes when the file is read
  as Windows-1252 again.
- **For:** two lines, no new API; the slot already carries label, note, title and action. **Against:** the
  touch shells now depend on the slot's shape (Label / Note / Title / Run / Changed); a rename there needs the
  same rename in my two files.
- Until it lands, D-205 is not on Android (agreed 18 Nov: hooks stay out of Android until Foundation lands them).

### H-30 (landed in patch 34, in Foundation's own form — kept here for the record): held redaction says why on a tap (D-198)
(`Ui/Pages/Reader.razor`, Protect rail, +7 / −3)
- The held "Redaction" button passes `Disabled="true"` with `ReasonOnTap="true"`. In RailButton, `Soft` is
  `DisabledReason && ReasonOnTap && !Disabled`, so Disabled cancels ReasonOnTap: the button is plainly
  disabled, a tap does nothing, and on a touch screen the reason can't be read at all (no hover). It also
  has no OnClick to show it.
- "Save redacted copy" stays on the rail as the bright primary button; a tap only says redaction comes back.
- The change: drop `Disabled="true"` and give it `OnClick="() => GoRedact(false)"` (GoRedact notifies while
  held); wrap Save redacted copy and its spacer in `@if (!LibraryHolds.RedactionHeld)`.
- Checked: tablet 800×1280 and 1280×800, a tap on Redaction shows "Redaction comes back with the next update."
  on top and inside the screen; no Save redacted copy. Desktop 1440×900: the Redaction button looks the same;
  the only change is the Save button gone from the rail's foot.
- **For:** the hold explains itself on every platform; no button that does nothing. **Against:** none seen.
- The phone does the same in its own strip (mine: a greyed tool with a reason answers a tap with it).

### H-31: the Signatures card's Close stays in the card (D-198)
(`Ui/Components/Cards/SignaturesCard.razor.css`, `.meta`, +1 / −0)
- Patch 33's header line "1 signature · not checked in this version" is `nowrap` and longer than the card, so
  it pushes Close out of the card: on desktop at 1440×900 Close sits under the View rail (1380 to 1394, card
  ends at 1308) and can't be clicked; the same on the tablet.
- The change: `.meta { min-width: 0; overflow: hidden; text-overflow: ellipsis; }` — the line ends in "…"
  and Close is back in the card's corner.
- **For:** the card can be closed again. **Against:** the line is cut ("not checked in th…"); the same words
  are in full in the card's body. mobile.css holds the same rule on touch until this lands (then I remove it).

## Landed: H-27, H-28, H-29 (patch 33, 6257ecb), exactly as sent
- H-27: an Excel edge gives way to a pinch. H-28: by finger an edge is taken after a ~350 ms hold (D-193; settled
  F-4). H-29: the Export as image and Press cards carry class names, so mobile.css makes their controls 44 px
  (AT-28). The patches are in `proposal/landed/`.

## Patch 32 on touch: nothing for Foundation to change
- The three new questions (Bookmarks, Protect, Arrange) were checked by finger at the four sizes
  (`tools/mobile-ui/closework.py`): every answer 44 px, on top, inside the screen, also with system-bar insets
  and the keyboard up; Cancel keeps the work, Discard lets the close go on. Foundation's styling holds as is.
- The Find bar's bottom place (D-195) was checked with `tools/PixelProof/fixtures/top.pdf` by finger
  (`tools/mobile-ui/findaside.py`): on the tablet it steps aside when needed (12 of 16 matches page-at-a-time
  at 1280×800) and no match is ever under it or off screen. On the phone the bar is in the top bar's place
  and never needs to; were it asked to, `.rfind.aside` (bottom: 14px) would put it over the phone's bottom
  bar, so mobile.css keeps it at the top there. Nothing to change in Reader.razor.css.

## Patch 31 on touch: two notes and one choice (nothing patched in shared files)
### N-1: "File's own sizes" is now styled in two places
- Patch 31 makes it 44 px high on the touch shells in `XlsxView.razor.css` (height 44, padding 0 14, 13.5 px
  text). mobile.css has had it as a 44 px box drawn 24 px high since ae6ae6d. Both apply now: the box is
  44 px, the text and side padding are Foundation's, the drawn height and the bar are mine.
- With Foundation's rule alone the sheet bar grows from 37 to 53 px whenever a size has been changed and
  shrinks back on reset (the grid moves 16 px); with mine on top the bar stays 37 px. I've kept mine for
  that. If Foundation would rather own it, say so and I'll take mine out.
- The same for the tablet's close card: `html[data-shell="tablet"] .closeq .fc-btn { min-height: 44px;
  min-width: 80px }` (patch 31) sits with my tablet card rule. They agree; the buttons are 80 × 44.

### F-5 (a choice): on the phone and tablet nothing shows which encoding a text file was read as
- D-191 puts the encoding, and the note when bytes don't fit ("37 bytes don't fit UTF-8"), in the status
  bar. The phone and the tablet have no status bar (frames 12d to 12j), so there the only way in is
  Document ▾ / ⋮ › "Text encoding…", and the note is only seen on the card once it is open. The card itself
  works by finger and is checked (tools/mobile-ui/encpicker.py).
- When it matters: a file that Automatic reads with bytes that don't fit. On Windows the red note is on
  screen; on touch the reader sees wrong letters and no hint.
- Ways (all in my files; `StatusBarSlot` already carries the label, the note and the action):
  - **A. Leave it.** For: nothing added to the touch screens. Against: the warning is invisible.
  - **B. Phone: the ⋮ row "Text encoding…" carries the encoding as its value, and the note in red. Tablet:
    a small chip beside the page box, shown only while there is a note.** For: no new screen furniture
    in the usual case; the warning is on screen on the tablet. Against: on the phone it is still behind ⋮;
    one more thing in the tablet's top bar that the handout doesn't draw.
  - **C. A notice when such a file opens** ("6 bytes don't fit UTF-8 · Read as…"), tapping it opens the card.
    For: seen exactly when it matters, on both. Against: needs a notice that goes away by itself, which the
    touch shells don't have yet.
  - I'd take B. **Decided 18 Nov: B (D-205); built, needs H-32 (above).**

## Closed: F-3 — the Find bar steps aside (D-195, patch 32)
### F-3: the Find bar lies over the top of the desk, so a match under it is hidden (tablet, desktop)
- The bar floats at the desk's top right (428 × 44 px, 12 px down). `scrollToMatch` keeps the match's page
  top at the desk top where it can, so a match in the first ~56 px of a page, under the bar's width, is
  on screen but covered. On the phone the bar covered the whole width; there it now takes the top bar's
  place (mobile.css, mine), so nothing is covered. Tablet and desktop still have it.
- One way: when the current match's box meets the bar's box after the scroll, scroll up by the overlap.

## F-1 and F-2 (11 Nov): fixed in patch 28
Checked on 87f95c0 at 412×915, 915×412, 800×1280 and 1280×800 (tools/mobile-ui/turned.py). Kept for the record:

### F-1: Find's highlight on a page with /Rotate is drawn where the text would be on the unturned page
- File: a 4-page PDF with /Rotate 0, 90, 180, 270 and one word on each page (`rotmark0` … `rotmark270`).
- Find `rotmark90`: the page is shown turned (right), but the highlight is a horizontal box near the page's
  top-left, not on the vertical word. Find then scrolls to that box, so in phone portrait the real word is
  off screen. Same on desktop at 1440×900.
- Looks like the match rectangle isn't taken through the page's rotation the way the page image now is.

### F-2: Fit page uses the upright page's shape for a turned (landscape) page
- Phone portrait 412×915, Fit page, the /Rotate 90 page: the page is 549 px wide in a 412 px desk (137 px
  off to the side). Tablet portrait 800×1280: 187 px over. Landscape sizes fit.
- Fit page seems to take width and height from the page before the turn.

## Superseded: H-23 — Foundation's own fix is in patch 26
Patch 26 makes `gridValueBar` answer whether it added the listener and sets the flag only then. Checked on
the phone with no hooks patch: a tap on a cell shows the value bar at 412×915 and 915×412 (and both tablet
sizes). `mobile-ui-hooks-9.patch` and the single H-23 diff are in `proposal/landed/` for the record.

## Withdrawn: H-21 (AT-09 round 5) — covered by Foundation's twenty-third patch
Patch 23 (741930b / 15033c8) has H-21's two effective parts in its own form: Find anchors the match itself,
and the view stays on the match's page where the match allows. With patch 23 alone, this branch's slow-device
Find check (6× slower CPU, page heights changing during the move) passes 9 of 9 at 800×1280, 1280×800 and
412×915: match on screen, page box 3. Nothing of `mobile-ui-hooks-8` is needed; it's kept as
`proposal/landed/mobile-ui-hooks-8.superseded.patch` for the record.
- Not in patch 23, and not needed by any test here: H-21's guard that stops the scroll handler recording or
  reporting the half-way page while a jump's smooth scroll is still moving (it matters only if that scroll
  outlasts the 1.4 s quiet time). Worth returning to only if Android Test still sees the page box on the
  half-way page.

## Landed: H-22 (twenty-fifth combined patch, 67823ad)
### H-22 (landed): a page tile's actions in the desk ··· menu on touch, for the selected pages (D-163)
(`Ui/Pages/Bench.razor`, +11 / −0)
- On desktop a desk page tile shows a row of 18 px actions on hover (Peek, Duplicate, Rotate, Split, Crop,
  Margins). Touch has no hover: the row stayed invisible and still took taps (a tap at a tile's foot
  duplicated the page). mobile.css now doesn't render the row on tablet and phone (the stopgap, option A).
- H-22 puts the actions in the touch desk menu (already `TouchDesks`-only), after Lift, when the desk has a
  selection:
  - Duplicate selected (N) → `BenchSvc.DuplicateSelected`; Rotate selected (N) → `BenchSvc.RotateSelected`
    (clockwise), the methods Ctrl D and R already use.
  - With exactly one page selected: Split desk at this page (`SplitHere`), Crop this page / Crop: edit or
    clear (`OpenCrop`, disabled on a blank page, where it does nothing today), Add margins / Margins: edit
    or clear (`OpenMargins`).
  - Delete selected (N) stays last of the group, as now.
- Desktop: untouched (the items are inside the existing `@if (TouchDesks)` block).
- **For:** every tile action is reachable on touch again, labelled, 44 px rows; no new logic.
- **Against:** two taps (select, then menu) instead of one; Peek isn't included — it's a hover preview
  (bench.js `mouseover`), and "Open in Reader" at the top of the same menu shows the page full size.
- Note: the row also carried the small "cropped / margins set" dot; on touch that state now shows as the
  menu label ("Crop: edit or clear").


## Landed: H-20 (twenty-second combined patch, c9d876a); H-17, H-18, H-19 (twelfth, part 3, bfffab6)
Approved by the coordinator for Foundation (9 Nov 06:40). Desktop: static screens pixel-identical (clock
only); H-19 changes only where Find scrolls to.
The Android Test chat's look bugs, routed to this chat on 9 Nov 05:55. `mobile-ui-hooks-6.patch` =
H-17 + H-18 + H-19 (each also on its own in `proposal/`); it applies cleanly to Foundation 42461ba.
Landed combined sets live in `proposal/landed/`, so Android's `compose.sh` only sees the outstanding one.
Every one has a check in `tools/mobile-ui/checks.py` (tablet and phone, both orientations).

### H-19: Find brings the match itself on screen (AT-09; all platforms — a bug fix)
(`Ui/Pages/Reader.razor` + `Ui/wwwroot/js/reader.js`, +25 / −1)
- Today `JumpToFindMatch` scrolls to the top of the match's page. When the page is taller than the view
  (zoomed in, or a tall page on a tablet), the match can sit a screen or more below: Find says 1/1 and
  nothing visible changes (AT-09; reproduced here at 3× zoom in-reader on every size).
- Now the Reader renders the current highlight first, then reader.js `scrollToMatch` brings its page in,
  waits for the highlight (up to 1.5 s, while the page renders) and scrolls the desk so the match sits a
  third of the way down (and centred sideways when the page is wider than the view). The counter is set
  to the match's page as before, and the scroll spy stays quiet during the move.
- **For:** the match is always on screen; one new reader.js function; the old `scrollToPage` is untouched.
- **Against:** on Windows too the view now moves to the match rather than the page top (that's the fix,
  but it's a visible behaviour change there). Static screens are pixel-identical.

### H-18: Arrange keeps the top bar's Document ▾ on touch (AT-05; 12f)
(`Ui/Pages/Bench.Shell.cs` + `Ui/Pages/Reader.Shell.cs`, +41 / −2)
- AT-05's screenshot is Arrange in tablet portrait: Arrange clears the Document menu on every platform
  (`Shell.SetDocumentMenu(null)`), while 12f draws `Document ▾` there.
- On Tablet and Phone (H-16's `TouchDesks`), Arrange now publishes the Reader's own Document items for the
  active tab, as the Reader last published them. Each item sets `Shell.PendingTool = "doc:<id>"` and goes to
  Read, where `ConsumePendingToolAsync` runs that same item on the active tab (Properties opens its card,
  Export its card, Close closes the tab, and so on). No Reader action is copied into Bench.
- `ConsumePendingToolAsync` gains the `doc:` branch; it runs once the tab is ready (a PDF's session open,
  another format loaded).
- Desktop: unchanged (Arrange still has no Document menu there).
- On the phone the same items appear in Arrange's ⋮ sheet, as they do in Read.
- **For:** 12f as drawn; every document action is one tap from Arrange; no logic duplicated.
- **Against:** choosing an item leaves Arrange for Read (the actions are Read's cards); if Arrange is the
  first view after start-up, before Read has published anything, the menu stays empty, as today.
- **Decided (coordinator, 9 Nov 06:40):** touch-only, as written; Windows' layout stays the Reader chat's call.

### H-17: the desk header's small buttons move into the ··· menu on touch (12f, 12i)
(`Ui/Pages/Bench.razor`, +31 / −2)
- On Tablet and Phone (`TouchDesks`, from H-16) the header renders: name · chips (№, A4/LTR) ·
  "N pg" · ···. The colour swatch, BM, All / Inv, ← →, duplicate, Clear and delete aren't rendered.
- They join the ··· menu, labelled, through `DeskMenuDo` (same methods, no logic duplicated):
  - top: Select all pages, Invert selection (when the desk has pages), Bookmarks on Bind: on/off,
    Desk colour (opens the existing palette), Move desk left / right, Duplicate desk;
  - foot, after Bind desk: Delete all pages (when it has pages), Delete desk.
- Desktop: the header is exactly as today (`@if (!TouchDesks)` around the removed buttons; Read,
  Mark, Arrange, Home and the open desk menu are clock-only at 1440×900).
- **For:** 12f / 12i as drawn; every removed control stays reachable with a label; one file, reusing
  H-16's flag and helper.
- **Against:** one more tap for those actions on touch; Delete desk sits in a menu rather than as a
  visible icon (it's still the last item, after a separator).
- Icons: the menu uses LiPicon keys that exist (`check`, `refresh`, `bookmark`, `circle`,
  `arrow-left`, `arrow-right`, `copy`, `trash`). **Heads-up, not in the patch:** `Icon.razor` maps
  `swatches` → `palette`, and LiPicons 1.1.0 has no `palette` key, so anything asking for `swatches`
  draws nothing. Worth a look by whoever owns Icon.razor.

### Small note, not a hook: "change…" folder buttons (Export, Press cards)
`Reader.razor` lines 200 and 267 draw "change…" as inline-styled 16 px buttons right above the next
control, so on touch their area is shared with it. If they took a class (Bench's Scatter uses
`class="link"`), mobile.css could space them for touch. Nothing needed now.

## Landed: H-14 and H-16 (eighth combined patch, 63f37b1, 839d39d), exactly as written
The record of both follows.

## Outstanding for Foundation: H-14 and H-16 (`proposal/mobile-ui-hooks-5.patch`)
Coordinator decisions D-111 to D-114 (8 Nov 20:22). `mobile-ui-hooks-5.patch` = H-14 + H-16, which
applies cleanly to 9fbed93.

### H-14: the phone opens a document fitted to the width, edge to edge (12g–12j)
(`Ui/Pages/Reader.razor` + `Ui/wwwroot/js/reader.js`, +7 / −3)
- Reader: a new document's first fit is `Width` on a phone (`Page` elsewhere, unchanged), so the View
  sheet's check sits on **Fit width**, as in 12j.
- reader.js `measureFit` reads its side padding from `--rfit-pad-x` on the desk (default **60 px**, as
  today); mobile.css sets 24 px on the phone, so the page is 12 px from each edge, as in 12g.
- **For:** matches 12g / 12h / 12j; the desktop default is untouched.
- **Against:** one more CSS hook in reader.js; phone landscape (no frame) also opens at Fit width.

### H-16: the desk's actions move into its ··· menu on touch (D-114; 12f, 12i)
(`Ui/Pages/Bench.razor`, +47 / −0)
- On Tablet and Phone the desk's ··· menu gains every footer action with its label: Image, Blank page,
  Reverse, Sort into source order, Impose, Number pages, Size (original / A4 / Letter), Watermark,
  Header / footer, Scatter, Export, Lift, Delete selected (when pages are selected), Bind desk.
- The footer isn't rendered there, so a desk is its header and pages, as in 12f.
- Each item closes the menu, then runs the same method the footer button runs (`DeskMenuDo`); no
  logic is duplicated.
- Desktop: the footer renders exactly as today (Arrange 1440×900: 2 pixels of 1-level noise, as in A/A
  runs).
- **Also fixes a gap of mine:** since session 1 the phone hid the footer with nothing in its place, so
  these actions were unreachable on a phone. They're now in the ··· menu.
- **For:** 12f as drawn; every action keeps its label; one file; desktop unchanged.
- **Against:** one more tap to reach an action on touch; Bench gains an `IPlatformInfo` inject and
  two small helpers.
- Touch styling (44 px rows, a full-width Size choice) is in mobile.css.

### D-112 Save on the tablet Mark rail: no Reader diff needed
The Reader's Mark rail already ends with **Save** and the primary **Save as new PDF**, on every platform.
On a tablet the rail is taller than the screen, so the foot was scrolled out of view, and that's why
12e looked different. Fixed in mobile.css: on the tablet, a tools rail's primary action stays pinned at
the foot of the visible rail (`position: sticky`), drawn solid when disabled so nothing shows through.
That's Mark's Save as new, Protect's Save redacted copy and Arrange's Bind, all at the foot as drawn.
On the phone the FAB is Mark's Save already (12h). Desktop unchanged; nothing for Foundation.

### Decisions recorded
- **D-111** rail heading: keep the mode name on all platforms (the Reader chat may switch Windows to
  "TOOLS"; touch then follows).
- **D-113** More view options on the tablet View rail: kept.

## Round 5/6 screenshots vs the handout (8 Nov) — what changed here, and what needs a decision
Compared frame by frame (`screens/2026-11-08/handout-compare/`).
- Round 6 device shots (API 36): 12g Read, 12i Arrange, 12d tablet Read, tablet Arrange (landscape).
- Frames round 6 doesn't cover were shot headless at the device sizes: 12e, 12f portrait, 12h, 12j.

Fixed in my files (no hook):

| Frame | Difference | Fix |
|---|---|---|
| 12g 12h 12j | Page not edge to edge; centred mid-screen | H-14, and pages top-aligned 12 px under the bar while paging (mobile.css) |
| 12d 12g | Desktop-styled scrollbar on the desk | No scrollbars on phone / tablet (none in any touch frame) |
| 12d 12e 12g | Page-curl corner (decorative, "lifts on hover") | Hidden on touch: hover-only, and not in the frames |
| 12d 12e | "58%" zoom readout in the View rail | Hidden on the tablet (not in 12d / 12e) |
| 12j | View sheet covered the strip and bar, and dimmed the page | `PhoneSheet Docked`: the sheet sits above the strip and bar with a clear scrim |
| 12i | Inline "Add desk" tile *and* the FAB | Tile hidden on the phone (the FAB is Add desk) |
| 12i | Desk "···" in a bordered box | Plain, as drawn |
| 12i | FAB floating over the open Shelf's page grid | FAB steps aside while the Shelf is open |
| 12f | Shelf as a 175 px column in tablet portrait | The phone's Shelf sheet (52 px peek; tap or swipe up), stopping at the tools rail |

Checked and **not** a difference: View-sheet rows are 44 px in the handout too (measured in the rendered
handout); the tablet rails already scroll, so long rails are reachable; "/ row" is the Bench's own
desks-per-row label; Mark's sub-line and greyed tools are state.

**Decided 8 Nov (D-111 to D-114)**: see the top of this file. Original options, kept for the record:
1. **Rail heading "TOOLS".** Both handouts (Side Rails and 12d / 12e / 12f) label the tools rail
   "TOOLS"; the Reader and Bench write the mode name ("READ", "MARK", "ARRANGE") on every platform.
   - (a) Keep the mode name: no change.
   - (b) "TOOLS" everywhere: follows the handouts, but changes the desktop (3 strings).
   - Recommend asking Arun; it changes Windows.
2. **Mark rail: "Save as new" at its foot** (12e). The Reader's Mark rail has more tools (shapes, arrow,
   undo / redo / delete) and no Save there; Save is in Document ⌄.
   - (a) Leave it.
   - (b) A Save button at the rail's foot (Reader hook, all platforms).
   - Recommend (b) if Arun wants 12e exactly.
3. **"More view options" (sliders) in the View rail** isn't in 12d. I kept it: it opens the View card
   (text size, colours…), which has no other entry point on the tablet.
4. **Tablet portrait Arrange: the desk toolbar** (Image, Blank, Reverse, Watermark, Bind…) isn't in 12f.
   Its actions exist nowhere else (the desk's ··· has only templates), so it stays.
   - (a) Keep it as is.
   - (b) Icons only in portrait (smaller; loses the labels).
   - (c) Move the actions into the desk's ··· menu on touch (Bench hook).
   - Recommend (c) for the handout look without losing anything; it needs Bench edits.

## CI on this branch (D-93, 7 Nov 05:20)
- The 23:36 UTC run failed on `shared (windows-latest)`: 4 tests in `SingleInstanceTests` (Foundation's
  e5802e6, merged here). The cause was in `DesktopSingleInstance` on Windows:
  - The named **Mutex** was acquired, and Windows mutexes are owned by a thread and re-entrant on it.
  - The tests claim twice inside one process on the same thread, so the second claim also became
    `Primary`.
  - In the real app it was worse: `ClaimAsync` took the mutex on a thread-pool thread. When the pool
    retires that idle thread, the mutex is abandoned, and the next launch takes it as "the previous
    copy died", giving two running copies and files that are no longer handed over.
- **Foundation had already fixed it in 839571e** (create the mutex, never acquire it). I reviewed it and
  it is correct; the only gap is the documented F-1 fallback in a microseconds-wide race. Merged
  Foundation 4819d66 here: run 42314377764 passes on all 6 jobs. No change of mine was needed.

## Ready for Foundation: what you asked for (coordinator, 7 Nov 04:55)
Branch `platform/mobile-ui` includes `platform/foundation` **e5802e6** (fourth combined patch). Two kinds
of change come from here:

**1. New files (mine): take them by merging `platform/mobile-ui`.** Foundation's tree still has my
*session-2* copies of the phone files (from 3358b00). The current ones are on this branch; merging it
brings all of them, as the Android chat's `compose.sh` already does:
`Components/Platform/Phone/*` (PhoneShell, PhoneAppBar, PhoneCommands, PhoneSheetKind, TouchSupport),
`wwwroot/css/mobile.css`, `wwwroot/js/mobile.js`, and `tests/ChuvadiReader.MobileUi.*`.
- **(a) The Web UI chat's PhoneShell slot is in PhoneShell on this branch** (`OpenLabel`, `OpenIcon`,
  `MenuFooter`, since 1a27cd6), so its H5 phone account block can land once PhoneShell is merged.
  The Home Open button follows `OpenLabel` too ("Upload" on the portal).
  - If Foundation needs the slot **before** merging this branch: the Web UI chat's own
    `docs/web-ui/proposal/mobile-ui-request-phoneshell-slot.patch` applies cleanly to Foundation's
    session-2 PhoneShell copy at e5802e6 (checked). Merging this branch afterwards then supersedes
    that copy.
- Also only in the new files: MU-8 (D-45), the touch fixes (swipe, long-press, D-46 counter left to
  Bench), and the phone half of H-7 (`fitWidthZoom` in mobile.js).

**2. Existing-file hooks: `proposal/mobile-ui-hooks-3.patch`** (H-5 to H-12, applies cleanly to **4819d66**).
- **(c) Redact fit width on a phone = H-7** below. It needs `mobile.js` from this branch (its
  `fitWidthZoom`), so apply it together with the merge in step 1.
- **D-88 = H-10 (Dashboard) and H-11 (Settings)** below.

Evidence for the set (hooks-3 on this branch, i.e. e5802e6 + mobile-ui + H-5 to H-11):
- 0 warnings; tests 171 + 48 + 31 + 16 = **266 pass**.
- **Desktop vs e5802e6, before and after run side by side** (`screens/2026-11-07/desktop-compare.txt`):
  - Settings 1440×900: identical.
  - Library, Read 1440×900 and 990×700, Mark, Settings 700×800: clock only.
  - Arrange and Home: clock plus 2 / 15 pixels off by 1 colour level (renderer anti-aliasing; the
    rendered desktop Home HTML is **byte-identical** to e5802e6, below).
- **Startup (Windows profile, `tools/StartupProbe`, published Release, 25 interleaved runs, medians):**

  | | services | first render | total | JIT methods | assemblies | Home HTML |
  |---|---|---|---|---|---|---|
  | e5802e6 | 19.8 ms | 147.3 ms | 191.8 ms | 1,423 | 43 | 20,392 chars |
  | + H-5 to H-11 | 19.9 ms | 148.8 ms | 192.2 ms | 1,438 | 43 | 20,392, byte-identical (clock masked) |

  +0.4 ms total, inside the 7 ms A/A noise floor. A first H-10 draft added one whitespace text node to
  the desktop HTML (invisible); `@PhoneHomeSearch` now sits on the `</section>` line, so the markup is
  byte-identical.

| Patch | File | Decision | Lines |
|---|---|---|---|
| `proposal/H5-mainlayout-tabs-sheet.patch` | `Ui/Layout/MainLayout.razor` | D-43 | +2 / −1 |
| `proposal/H6-settings-phone-push.patch` | `Ui/Pages/Settings.razor` | D-45 Settings A | +15 / −2 |
| `proposal/H7-redact-phone-fit-width.patch` | `Ui/Pages/Redact.razor` | Coordinator, 7 Nov | +16 / −0 |
| `proposal/H8-reader-rerender-bugfix.patch` | `Ui/Pages/Reader.Shell.cs`, `Reader.razor` | **Bug fix**, found from Android run 42276742988; coordinator: combined patch (D-26) | +14 / −6 |
| `proposal/H9-reader-fit-after-render-bugfix.patch` | `Ui/wwwroot/js/reader.js` | **Bug fix**: the phone "over-wide" page and Fit page 456 vs 342 | +10 / −2 |
| `proposal/H10-dashboard-phone-search.patch` | `Ui/Pages/Dashboard.razor` | D-88 | +5 / −1 |
| `proposal/H11-settings-phone-summaries.patch` | `Ui/Pages/Settings.razor` (on top of H-6) | D-88 | +27 / −11 |
| `proposal/H12-core-no-samples-on-android.patch` | `Core/Documents/RecentFilesService.cs`, `PinnedAndWatchedServices.cs` | **Bug fix** (Android fresh install), for decision | +16 / −6 |
| `proposal/mobile-ui-hooks-3.patch` | all eight, in order | — | — |

## H-12: no Phase 0 samples on Android (bug fix; needs a decision)
On a fresh Android install, Home lists five sample recents (`patient_chart.pdf`, `consent_form.pdf`
"encrypted", …) and sample pins, and Settings shows the sample watched folder ("~/Documents/Chuvadi ·
8 documents found"). None of these files exist on the device, so tapping one fails. Worse:
- Home's **first-run box never appears** on Android (it needs no recents and no tabs).
- So D-89 option C's "Open your first document" can't show there, and the Android chat's round-3 D-89
  check can't pass as set up.

Already known: the Android chat reported the samples (BUILD-LOG step 17, A-10 area), and Foundation's
COMBINED-HOOKS records "samples off on the server only (Web H8 b); recommend (a) remove everywhere
when the Reader chat removes Phase 0 data".

| Option | For | Against |
|---|---|---|
| **(a) Samples off on Android only (H-12)** | Fixes the fresh install and unblocks D-89 on the device; Windows, Mac and Linux unchanged (pixel proof holds by construction: `Kind != Android`); 3 small edits in Core | Phase 0 placeholders stay on the desktops until the Reader chat removes them |
| (b) Samples on Windows only | Mac and Linux fresh installs are honest too | Changes the Mac and Linux chats' first-run screens; their call |
| (c) Remove the samples everywhere | The right end state | Changes Windows' first run; Arun / the Reader chat's decision |

**Recommend (a) now, (c) later.** The patch:
- Recents and Pinned: `_samples` also requires `Kind != Android`.
- Watched folder: takes `IPlatformInfo?` (optional, so DI and existing callers are unaffected) and
  keeps the sample folder off Android.
- On Android, Settings › Library then reads "0 documents found · scanned never" with "—".

Evidence (preview reports Android for phone and tablet; `CHVD_EMPTY=1` starts like a fresh install):
- `screens/2026-11-07/{before,after}/firstrun-*`. Before (4819d66): phantom recents, no first-run box.
  After: "Open your first document", Open a file… / Choose a library folder, empty Recents and Pinned.
- Desktop vs 4819d66: Home and Settings identical; Library 6 pixels of 1-level noise (scrollbar ends).
- With H-5 to H-12: 0 warnings; 266 tests pass.
- Also seen there, for PlatformText: the **tablet** first-run tip says "Ctrl K finds any file", which
  needs a keyboard. The phone already has its own tip.

## H-10: Home search under the count line on a phone (D-88)
PhoneShell (my file) cascades its search button, the one running MainLayout's Find, as a named slot
`PhoneHomeSearch`. Dashboard renders it right after the greeting block, i.e. under the count line as in
4a:
```razor
        </section>@* Phone: 4a's search under the count line (H-10); null elsewhere, renders nothing. *@@PhoneHomeSearch
…
    [CascadingParameter(Name = "PhoneHomeSearch")] public RenderFragment? PhoneHomeSearch { get; set; }
```
- **For:**
  - One search button and one code path (MainLayout's Find).
  - Dashboard doesn't know about the phone.
  - Off the phone nothing cascades the slot, so it is null and renders nothing: desktop Home is
    pixel-identical (clock only).
  - Without the hook, PhoneShell's own copy still shows (above the greeting), so nothing breaks
    before it lands. mobile.css hides that copy with `:has()` once Home has placed it.
- **Against:**
  - A cascading parameter is an invisible link between two files (named and commented on both sides).
  - On Windows, Dashboard looks up one more cascading value at first render. Measured with
    StartupProbe: +0.4 ms total, desktop Home HTML byte-identical (evidence above).
- **Alternative:** Dashboard renders its own phone search component. It would need its own route to
  MainLayout's Find, a second code path. Not recommended.

## H-11: one-line summaries in the phone Settings list (D-88)
`Section` gets a `Summary`; the row shows it only when `PhoneList` (H-6) is true, i.e. the phone's
section list. The texts come from the mock, checked against the current section labels. The mock's
"audit log" is "audit trail" here, the Account section's own card title:

| Section | Summary |
|---|---|
| Appearance | Theme · interface size · reduce motion |
| Reading | Default zoom · layout |
| Saving & files | Save folder · name new files · autosave drafts |
| Library & folders | Folder · default view · check every |
| Account & roles | Roles · lock after idle · audit trail |
| Kiosk | Allowed folder · exit PIN |
| Language | Language · dates · numbers · preferred name |
| Accessibility | Interface size · focus rings · larger touch targets |
| Shortcuts | With a keyboard attached |
| About | Versions · licences · data folder |

- **For:**
  - The summaries sit next to the section list they describe, in one table.
  - Desktop markup is unchanged: the span renders only on the phone list. Settings 1440×900 is
    identical, 700×800 clock only.
- **Against:**
  - Summaries are hand-written and can go stale when a section changes. Whoever edits a section
    should update its line.
  - It must apply after H-6 (it uses `PhoneList`); the combined patch keeps that order.
- **Alternative:** each section component publishes its own summary. Never stale, but it edits all
  ten section files. Not worth it for one line each.

## H-5: pass SwitchTab and CloseTab to the phone shell (MainLayout)
Foundation's H-1 renders `PhoneShell` without `SwitchTab` / `CloseTab`, so the phone Tabs sheet (D-43)
lists tabs but can't switch or close them. H-5 adds the two parameters to the existing PhoneShell tag.
- **For:** the sheet runs MainLayout's own methods (close still asks about unsaved changes); nothing is
  re-implemented; it only touches the phone branch, so the Windows render path is unchanged.
- **Against:** one more edit to MainLayout.
- **Alternative:** PhoneShell calls `TabsService` itself. No hook, but it would skip MainLayout's
  unsaved-changes prompt and navigation, so I don't recommend it.

## H-6: Settings A on a phone (section list → section pushed as its own screen)
- With no `?section=`, a phone shows only the section list (`settings phone-list`; mobile.css hides the body).
- Tapping a section navigates to `settings?section=<id>`, so the app-bar ← and Android Back return to
  the list. PhoneShell's Back already does this.
- Desktop and tablet keep `_active = id` exactly as today.
- **For:** the standard Android settings pattern; uses the existing deep link (`?section=`); keyed on
  `FormFactor == Phone`, so Windows never takes the new branch.
- **Against:**
  - Settings.razor is an existing page the Reader chat may still change.
  - On Windows, `PhoneList` is checked once per Settings render: one enum compare, not on the startup path.
- **Alternative:** CSS only. The section list would show, but a tap couldn't open a new screen, so
  Back couldn't step out of a section (Settings B behaviour). That isn't what D-45 chose.

## H-7: Redact on a phone opens at fit width (approved by the coordinator)
At 100 % the page is 793 px wide on a 412 px phone (381 px of sideways overflow). When the document is
first shown and `FormFactor == Phone`, Redact asks `mobile.js` `fitWidthZoom(desk)` for the zoom
that fits the first page's width less a 16 px gutter each side, then uses it. Zoom in / out work as before.
- **For:**
  - ~16 lines in Redact.razor; the measuring lives in the phone's own script.
  - Tablet and desktop never take the branch, and mobile.js is imported only on a phone.
  - Headless: zoom 0.47, page 373 px in a 412 px desk, no overflow (`screens/2026-11-07/after/phone-redact-412x915.png`).
- **Against:**
  - Redact now imports a phone script, a small coupling.
  - It waits up to 1.5 s for the first rendered page before measuring, using the A4 placeholder if
    none has rendered.
- **Alternatives:**
  - Put the measuring in `redact.js`: everything stays in Redact's own files, but it edits two
    existing files instead of one.
  - CSS `!important` on `--rpage-zoom`: no hook, but it breaks zoom in / out. Not recommended.

## H-8: bug fix: commands that don't re-render the Reader (all platforms, Windows included)
Coordinator, 7 Nov: goes into the combined patch (D-26), using the Reader's own re-render helper.
Found while checking the Android run's phone failures, then confirmed on unchanged 63af90f on desktop:
1. **Document › Print, Export pages as images and Reduce file size do nothing.**
   - Why: these commands set Reader state from MainLayout's menu click (or the phone ⋮ sheet), which
     re-renders only the layout, so the card never appears. Ctrl P works, because `r.print` goes
     through the Reader's `T(...)` helper, which re-renders.
   - Fix: `T(...)` moves from a local function inside `ReaderCommands` to a private method of Reader
     (same body), and the three Document commands use it: `T(DocExport)`, `T(DocPress)`,
     `T(() => OpenCard("print"))`. One helper, no second code path; the Read commands are unchanged.
2. **← / → page, but the counter can lag.**
   - Why: reader.js calls `NavPage` over JS interop, which doesn't re-render. The desktop usually hides
     this, because the page-visibility observer fires again afterwards. On a phone (one snapped page)
     it often doesn't, so the counter stays on 1 until the next tap.
   - Fix: `NavPage` re-renders after `GoTo`. `T(...)` takes a synchronous action and `GoTo` is async,
     so this is one `StateHasChanged()` after the await.
- **For:** fixes visible bugs on every platform; small diff (+14 / −6); nothing else changes on screen.
- **Against:** Reader is the Reader chat's file; it sees the change in the combined-patch PR.
- Possibly the same bug, **not changed and not checked**: view-only files (.docx, .xlsx) have `v.view`
  and `v.find`, which also change Reader state without re-rendering. For the Reader chat to check.
- Desktop at rest: only the clock differs (below). Headless: Document › Print fails on 63af90f and
  opens the card with H-8, on desktop, tablet and phone; → moves the counter on all three.

## H-9: bug fix: a new document's first fit is measured on the placeholder (all platforms)
The cause of the Android chat's "Phone Fit page is wrong" (456 vs 342 px) and, very likely, of the
phone desk's sideways overflow (the page itself is too wide):
- The Reader fits a newly opened document right after `init`, before any page has rendered.
- `measureFit` then measures the `.rpage-load` placeholder. It is sized in **points** (595 × 842), 3/4
  of a rendered page (793 px: 96/72 px per pt).
- So the fit comes out **4/3 too large**: 0.592 instead of 0.444 on a 412 px phone, i.e. a 469 px
  page on a 411 px screen, the emulator's figures.
- It only shows when the fit runs before the first page renders, as on a slow device. My preview had
  the pages cached, which is why it never showed headless.
- Proof (checks.py, "fit measured before the pages render"): pages swapped for placeholders, fit
  asked, render arriving 300 ms later. 615afde → **0.592** (FAIL); with H-9 → **0.444** (PASS).

Fix: `measureFit` waits up to 2 s for a rendered page and measures that one; with none, it falls back
to the placeholder as today. It becomes `async`. Both callers already use `InvokeAsync<double>`, which
awaits a returned promise, so nothing else changes.

| Option | For | Against |
|---|---|---|
| **(a) measureFit waits for a rendered page (H-9)** | Exact for any page size; one function in reader.js | The first fit lands up to one render later on a slow device (the placeholder shows at 100 % meanwhile) |
| (b) Size `.rpage-load` in px (793 × 1123) | One CSS line; no wait | Exact for A4 only: Letter is ~3 % off, landscape pages more |
| (c) Page sizes in `PdfDocumentVm`, placeholders sized per page | The most complete: no wrong measure and no layout jump for mixed page sizes | Core + ChuvadiPdfReader + Reader markup; much larger |

**Recommend (a)** now; (c) is worth doing when the Reader chat next touches lazy rendering.
- Desktop: at rest, Read and every other route are clock-only or 1-level anti-aliasing noise vs 615afde.
  Desktop fits a rendered page today, so nothing changes there.
- The Android probe (gestures.py `overwide.json`) should now show the over-wide element to be the
  `.rpage` itself. With H-9 in the composition, the next run should show no overflow and Fit page ≤
  Fit width on both phones.

## Evidence (63af90f + this branch + hooks-3, in a scratch copy)
- Programme solution: **0 warnings, 0 errors**; tests **161 + 28 + 14 + 4 = 207 pass** (H-5 to H-8 applied).
- **Desktop pixel-identical:** before (63af90f) and after (H-5 to H-8) were run at the same time
  (`screens/2026-11-07/desktop-compare.txt`).
  - Read 1440×900 and 990×700, Arrange, Mark, Home, Library, Settings 1440×900 and 700×800: only the
    clock differs, plus ≤ 8 pixels of 1-colour-level anti-aliasing noise on Home and Read (H-5 to H-9 vs 615afde).
  - A run with four preview servers at once showed differences on Read, Arrange and Home from pages
    still rendering under the load. Re-run with the two servers alone: clean.
  - An earlier run showed 1-colour-level anti-aliasing noise on 5–6 Home / Library pixels; the same
    noise appears in A/A runs of 63af90f against itself.
- Headless checks (`tools/mobile-ui/checks.py`, `screens/2026-11-07/*/checks-*.txt`): → paging,
  Document › Print and phone Redact fit width pass on phone (portrait and landscape), tablet and desktop.
- StartupProbe not re-run: H-5 is inside the phone-only branch; H-6, H-7 and H-8 are in Settings,
  Redact and Reader, none of which is on the startup path (Dashboard is).

## D-46 desk counter: one owner
Foundation's Bench now publishes the desk counter (`PublishDeskCounter`, bench.js `scrollDeskTo`).
My TouchSupport also published one (session 2). Two publishers would fight over the counter, so **mine
is removed** and Bench's is the one. The coordinator's note said "the desk counter with no Bench edit is
fine; keep it". That was overtaken by 63af90f already shipping the Bench version. **Please confirm**
Bench's counter is the one to keep.

## For the Android chat (via the coordinator)
**Round 2 (run 42281134585, `15bf9fb`, mobile-ui 26739e8 + Foundation 2fafb60) — real-device results:**

| | phone API 36 | phone API 35 | tablet API 36 | tablet API 35 |
|---|---|---|---|---|
| long-press drag (step 34) | PASS | PASS | PASS | PASS |
| pinch | PASS | PASS | PASS | PASS |
| double-tap zoom and back | PASS | FAIL* | PASS | FAIL* |
| swipe | FAIL | FAIL | FAIL | FAIL |
| → / Print (phone) | FAIL | FAIL | PASS | PASS |

- **Swipe, fixed in mobile.js** (`platform/mobile-ui` after c531f04). Two causes, both reproduced
  headless on 26739e8 and passing now:
  1. The injector writes each of the swipe's 9 steps with its own process start (~170 ms each,
     `touch.py`'s own comment), so a "250 ms" swipe takes ~1.8 s. My 600 ms fling limit rejected it.
     Swipe now also pages on a slower drag across a third of the desk (as Android's own pager does);
     a long-press then drag (text selection) still doesn't page.
  2. On the phones, something in the desk overflows sideways (`overflowX` 54 / 193 while
     `overflowPage` is 0), and I only allowed swipe when the whole desk fit. It now checks only that
     the pages in view fit, measured on `.rpage-wrap`.
  - Still unknown: **what** overflows the phone desk. Not reproducible headless at 411×867 or
    411×839 at 2.625×. Please log it once on the emulator:
    `[...document.querySelector('.rdesk').querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > document.querySelector('.rdesk').getBoundingClientRect().right + 1).slice(0, 5).map(e => e.className)`
- **\* Double-tap on API 35:** the page width reads 793 px (100 %) before and after every gesture,
  and the phone desk overflows only 54 px. That fits the older WebView reporting a CSS-`zoom`ed
  element's rect **unzoomed**, so the test's `pageW` can't see zoom changes there. Pinch passes on
  API 35 because it measures `contentW`. Suggest measuring double-tap the same way (desk `scrollWidth`
  or the desk's `--rpage-zoom`), then re-check. If it still fails, it's reader.js's double-tap
  (Foundation), and I'll look.
- **→ and Print on the phones** are the Reader bug fixed by **H-8**, which wasn't in this build
  (hooks-3 at 26739e8 had H-5 and H-6 only). compose.sh now picks the highest-numbered hooks patch,
  and the current hooks-3 (H-5 to H-8) applies cleanly to 2fafb60 + this branch (checked).
- Please re-run with `MOBILEUI_REF` at the current tip.

**Run 42276742988 tested the pinned snapshot `MOBILEUI_REF` f29b6a6 (session 2), not session 3**, so its
gesture failures are the bugs already fixed in 26739e8. To test the fixes:
1. In `android.yml`, set `MOBILEUI_REF` to the current `platform/mobile-ui` tip. Optionally set
   `FOUNDATION_REF` to 63af90f; be4498a is still contained, so the check passes either way.
2. In `compose.sh`, change `mobile-ui-hooks-2.patch` to `mobile-ui-hooks-3.patch`, in the `PATCH=`
   line and its error message. hooks-2 is gone: Foundation applied it in 63af90f, and the reverse
   check would fail on the new tip. hooks-3 holds H-5 to H-8.
3. Test expectations to change:
   - **double-tap**: expect zoom in and back (reader.js), not "flips the fit mode".
   - **Find**: the box searches on **Enter** (Reader design); type, then press Enter, before
     reading `.rfind-count`.
4. Not mine, for the Android host: the typed find text arrives with letters dropped or doubled ("ttet",
   "tet" for "test"). That's an IME / input issue on the host; the Reader's input is the same as on
   desktop.
5. The other failures in that run (Open with .docx / .xlsx, Share, Save as PDF from the print dialog,
   custom range, back with nothing open on tablet API 35, soft keyboard over find) are host or Foundation
   items, as far as I can tell: they involve intents, the print spooler and the host's back handling, not
   files on this branch. I didn't reproduce them; please send any that point at the phone or tablet UI.

Earlier notes, still valid:
- **Double-tap now zooms** (reader.js: to at least 200 %, and back). My double-tap "Fit width ⇄ Fit page"
  flip is gone; both ran together on the same tap, which caused the size jumps (456 / 90 / 793 px). The
  emulator test should expect zoom in and back, not a fit flip.
- **Swipe (step 32):** Android's own pan cancelled the pointer events. Swipe now reads touch events, and
  a desk whose pages fit sideways pans only vertically (`touch-action: pan-y`). Headless: FAIL on
  63af90f, PASS now, on phone portrait, phone landscape and tablet.
- **Long-press drag (step 34):** while Arrange shows, a blocking `touchmove` listener is in place before
  any press; once a press arms (450 ms), it stops the pan. Passes headless, with and without finger
  jitter, but the intermittent failure never reproduced headless. **Please re-run on the emulator.**
- **Fit page vs fit width (step 33):** fit page is ≤ fit width with no overflow and stays put after
  swipe and double-tap (headless). A4 portrait pages fit equally headless, so please re-check the
  456 vs 342 case on the device.
- Host rule: open files (share / open intents) through `OpenDocumentService`, never `TabsService.OpenAsync`.

## For Foundation's PlatformText
Settings says "computer" where Android needs "phone" / "device":
- Appearance › *Follow the computer's light / dark setting*
- Language › *Preferred name* hint ("your computer's name")
- Kiosk › "Turn this computer into a self-service station." (if Kiosk shows on Android at all)

Not changed here (Settings is an existing file; the coordinator routed it to PlatformText).
