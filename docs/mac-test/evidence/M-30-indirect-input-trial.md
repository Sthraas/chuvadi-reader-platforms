# M-30 / M-29 — D-234 trial: `UIApplicationSupportsIndirectInputEvents` (runner-only, diagnostic)

Trial patch `tests/mac/patches/m30-indirect-input-trial.patch` (f8a2689d): the key set to `true` in
`src/ChuvadiReader.Mac/Platforms/MacCatalyst/Info.plist` plus the M-29 pointer log in `viewers.js` gridResize. Applied on the
runner only, on app ref 7a08a105 (same app as a8dcea36). **Nothing adopted in the app** (D-234).

Runs: shared + trial **46706210359**; m29 suite ×3 + trial **46706297311**. Baseline without the key: shared 46587670179,
46598339247 (a8dcea36); m29 46457462156 (3c5d0012).

## M-30 — View rail "Show hidden rows, columns and sheets" (P26)

| Runner | Without the key (2 runs) | With the key (1 run) |
|---|---|---|
| macOS 26 | move hovers the rail (frame 1463→1307); one click acts | same |
| macOS 15 | same as 26 | same |
| macOS 15-Intel | move does **not** hover (frame stays 1463); click only opens the rail; a second click on the opened item doesn't act either | move still does **not** hover (1463); **one click acts**: hidden sheet listed and opens (frame 1307 after the click) |

## M-29 — pointer type of a column drag on 15-Intel

- P29 (shared + trial), 15-Intel, the column-edge drag:
  `pointerdown pt=mouse … t=xv-colhdr hdr=…` then `pointerdown pt=touch` at the same spot (307,49); moves and `pointerup`
  on `pt=touch` (16 moves, all touch). The same mouse + touch pair as on 57400e56 — **unchanged by the key**. The column still
  resizes 60 px because patch 35's gridResize follows either pointer on a host with no touch screen.
- m29 suite ×3 (+ trial): all 45 drags resized on all three runners, none `moved=false`; the column-header pointerdowns are all
  `pt=mouse` (26: 11, 15: 12, 15-Intel: 13 unique lines) — as without the key (26: 11, 15: 12, 15-Intel: 8). As before, this suite
  doesn't reproduce the twin pointer; P29 inside the shared run does.

## Other observation with the key

- 15-Intel, P29: "Close inactive tabs" asked nothing because the Tab actions menu never opened
  (`ax/p29-ask-Close-inactive-tabs.txt` has the "Tab actions" button and no menu). Close tab, Close all tabs, window close and
  Quit all asked. P29 passed on 15-Intel in every recent run without the key; one run can't tell whether the key caused it.
- macOS 26 and 15: shared suite all pass with the key (9 pass + 1 info each), as without it.
