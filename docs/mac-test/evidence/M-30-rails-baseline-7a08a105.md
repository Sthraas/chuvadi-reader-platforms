# M-30 — suite `rails` baseline on 7a08a105 (pre-fix), run 46952571802, 2 Dec 2026

Method (82e40686): each scene starts fresh; every enabled rail item gets one real mouse click. The pointer moves onto the icon, waits 0.5 s, then clicks.
An item acts if the app's state changes. State is the AX text with positions stripped, the clipboard and any extra window, read with the pointer parked on the status line.

| Runner | Clicked | Acted on the first click | Missed |
|---|---|---|---|
| macOS 26 | 50 | 43 | Hand, Loupe (Read › View), Rectangle, Ellipse, Line, Arrow, Draw (Mark); no change on the second click either |
| macOS 15 | 50 | 43 | the same 7 |
| macOS 15-Intel | 50 | 43 | the same 7 |

The 7 misses are the harness, not the app. Those tools are switched on (screenshot `rails-0-Hand-first.png`: Hand is highlighted), but WebKit's AX tree doesn't show their pressed state. Fix (54463269): the rails' pixels are also compared.

**Unexpected:** on 15-Intel, every other item acted on the first click, including "Show hidden rows, columns and sheets". So M-30 did not show with a 0.5 s rest before the click.
P26, where M-30 showed on 15-Intel in 2 of 2 runs, rests the pointer 1.5 s on the item and reads the AX tree before clicking.
The suite now runs a second pass that rests 1.5 s, and runs P26 in the same job, to find out which way of clicking M-30 depends on. Re-run on the same head: 46960146394.

P29 passed on all three runners (Tab actions opened).

## Re-run 46960146394 (harness 54463269: rail pixels, pass b resting 1.5 s, P26 in the job)

| Runner | rails a + b | P26 eye button | P29 |
|---|---|---|---|
| macOS 26 | 100 of 100 acted on the first click | first click acts | fail, harness: P26 ran just before and left the pointer on the View rail, so the open rail covered the Mark rail and no mark was drawn (`p29-back.png`) |
| macOS 15 | 100 of 100 | first click acts | pass |
| macOS 15-Intel | 100 of 100 | **first click only opened the rail** (3rd of 3 P26 runs); the second click acted | pass |

The pixel check works: Hand, Loupe and Mark's shape tools now register on every runner.
M-30 still shows in P26 on 15-Intel, but in the rails case it shows in neither pass, for any item. Resting the pointer 1.5 s is therefore not the cause.
P26 does two other things before its click: it comes straight after typing (Find, Escape), and it reads the AX tree between the move and the click.
422b7a67 adds pass c (Escape just before the move) and pass d (an AX read between the move and the click), and runs P29 before P26.
Next run on the same head: see RESULTS.md.

## Run 46970427604 (harness 422b7a67: passes c and d, P29 before P26)

| Runner | rails a, b, c, d | P29 | P26 eye button |
|---|---|---|---|
| macOS 26 | 200 of 200 acted on the first click | pass | first click acts |
| macOS 15 | 200 of 200 | pass | first click acts |
| macOS 15-Intel | 200 of 200 | pass | **first click only opened the rail, and the second click didn't list the hidden sheet either** (4th of 4 P26 runs) |

Neither cause reproduces M-30: a key pressed just before the move (c) doesn't, and an AX read between the move and the click (d) doesn't.
In P26, M-30 shows every time on 15-Intel. In the rails case it never shows, for any item, with any of the four click methods.
So it depends on P26's earlier steps on that sheet. P26 runs Find three times: it opens Find, clicks into the field, types, presses Return, then Escape.
The rails case opens the same workbook fresh and clicks straight away.
Next: suite `m30` (bisect) opens formats.xlsx fresh for each variant, then presses the eye button the way P26 does. The variants are:
- nothing first
- ⌘F then Escape
- Find typed with Return
- Find typed without Return
- Find typed, then a click on the sheet
- Find typed, then a smooth hand-like move to the rail
- P26's three Finds
- nothing first, again

## Patch 38 (a76ebbcd): rails 46994775467 and bisect 47003979771

- **rails**:
  - The rails case acted on the first click 200 of 200 times on each runner.
  - P29 passed on all three runners.
  - P26 fails on 15-Intel only, which is the 5th of 5 P26 runs to fail there. The first click only opened the rail, and the second click didn't act either.
- **Bisect, round 1**: every variant acted on the first click on all three runners, including 15-Intel. The variants were:
  - nothing done first (done twice)
  - ⌘F, then Escape
  - Find, typed, with Return
  - Find, typed, without Return
  - Find, typed, then a click on the sheet
  - Find, typed, then a smooth move
  - P26's three Finds

  So Find on the sheet is **not** the trigger either.
- Before the sheet, P26 does two other things in earlier launches: it draws a mark by dragging on a rotated page and saves it, then does the same on a control copy.
  M-29 showed that on the 15-Intel VM a drag arrives as mouse + touch twin pointers. If one of those drags leaves the VM's pointer in a touch-like state, that would explain M-30.
  **Round 2 (7de9feea, run 47008403198)** tests that with three variants: a drag in an earlier launch, a drag on the sheet itself, and P26's two marked-and-saved launches, then its Finds.

## Bisect round 2 (47008403198, a76ebbcd): **the trigger is found**

| Variant (each on a freshly launched formats.xlsx, then P26's eye-button click) | 26 | 15 | 15-Intel: 1st click / 2nd click |
|---|---|---|---|
| v0 to v6 (round 1 again: nothing, ⌘F, the Finds) | acts | acts | acts |
| **v7: a drag on a PDF page in an earlier launch** (open five-pages.pdf, one mouse drag in Read mode, quit) | acts | acts | **misses / acts** |
| v8: a drag on the sheet in the same launch, then the click | acts | acts | acts |
| **v9: P26's two marked-and-saved launches** (a Rectangle drawn by a drag, Save, quit), then its Finds | acts | acts | **misses / misses** |
| v0 last (nothing, after v9) | acts | acts | acts |

**What triggers M-30 on 15-Intel:** a mouse drag in the app's *previous* launch. In the next launch, the first click on a rail item only opens the rail.
A drag in the same launch doesn't trigger it, and the effect is gone one launch later (v0 last).
This fits M-29: on this VM a drag arrives as a mouse pointer plus a touch pointer. The touch pointer is apparently left "down" or current when the app quits, and the next launch treats the first click as a touch tap: the rail opens, and the item doesn't act.
It has only been seen on GitHub's Intel VM, with synthetic CGEvent drags. Whether a real Intel Mac does this can't be checked (D-236).

**For Foundation's option-2 fix:** the rail must act on a click or tap however the pointer arrives, including a touch-type pointer with no hover before it.
**For the check:** the rails case has a new pass e (311b2295). Before each scene, pass e does a drag in an earlier launch. Run 47013640276 (suite railse, pass e only, on the current app) lists which items miss today.

### railse 47013640276 (pass e: a drag in an earlier launch, then a 1.5 s rest and a click; no AX read)
50 of 50 items acted on the first click on all three runners, 15-Intel included. So the earlier-launch drag alone, with this click method, did not reproduce M-30.
v7 differs in two ways. It read the AX tree between the move and the click, as P26 does. It also clicked straight away, with no "park" move inside the window first.
Pass e now clicks P26's way, with the rest and the AX read (dcbe4684), in run 47018642410.
If that still doesn't reproduce M-30, the check falls back to P26 itself and the bisect's v7 and v9, which do reproduce it. Those stay in the final check either way.

### railse 47018642410 (pass e with the AX read, as P26 does)
50 of 50 items acted on the first click on all three runners again. So the rails flow still doesn't reproduce M-30.
One difference from v7 is left: the "park" move inside the window before the scene's first click. 794c7f19 drops that move in pass e (run 47023497356).

**Final M-30 check, whatever that run shows:**
- P26 (5 of 5 misses on 15-Intel)
- m30 v7 and v9 (each misses on 15-Intel), plus v0 to v6 as controls
- rails passes a to e (every item, every mode), plus P29

The fix passes only when P26, v7 and v9 act on the first click on 15-Intel, and every rails item acts on all three runners.

### railse 47023497356 (pass e, with no park move before the first click)
Again 50 of 50 items acted on the first click on all three runners. **The hunt stops here.** Three variants of pass e never reproduced M-30 inside the rails flow.
The rails flow still differs from v7 in one way: before any click, it reads the window (screen capture, clipboard read, AX dumps). Whether that clears the state can't be told from these runs.
P26 and m30 v7 and v9 reproduce M-30 reliably, so they are the check for the fix. Pass e stays as extra coverage only.
