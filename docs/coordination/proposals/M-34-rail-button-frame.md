# M-34: a collapsed rail button reports its expanded frame (applied as patch 45 piece 1, D-249)

Foundation, 14 Dec 07:50 IST. Mac Test's M-34 (S2, accessibility, macOS 26), `docs/mac-test/BUGS.md` on platform/mac-test (25a8b402).

## What happens
- On macOS 26, VoiceOver's press (an Accessibility press) on a collapsed Tools-rail button is turned by Apple into a synthesized mouse click at the centre of the button's *accessibility frame*.
- A collapsed rail button reports the frame of its expanded layout: Rectangle @1401,244, 179×38, wider than the 46 pt rail and running past the window. So the click lands on the View rail beside it.
- The View flyout opens. WebKit then ignores the next real drag on the page, and sometimes the content process ends (Apple's M-18 path).
- macOS 15 maps the press to the button itself and is fine.
- Seen in P26's control step since 3 Dec; failed P26 and P29 in run 49183539292. Not caused by patch 44.

## Why
- The label (`.rb-l`, `min-width: 120px`) and key (`.rb-k`) stay in the layout while the rail is collapsed, only at opacity 0. They overflow the button, and the rail clips them on screen.
- WebKit's accessibility frame takes in the overflow.
- Reproduced in Chromium: the collapsed Rectangle button's content reaches x=961 against the rail's right edge at 854 (the proof below).

## Options
- **(a) A button whose label isn't shown holds only its icon.**
  - When the rail is collapsed, or narrow beside a card, the label and key get `min-width: 0; max-width: 0; overflow: hidden`, and the button clips its own overflow. Its box, and so its accessibility frame, is what is on screen.
  - For: CSS only (5 lines in shell.css). Nothing changes on screen; the open rail is unchanged, label fade included. It fixes every rail button for any assistive press, not only on macOS 26.
  - Against: it is shared Ui, so every host's rails get a check. It needs Mac Test's P26/P29 Accessibility-press probe on macOS 26 to confirm WebKit's frame follows.
- **(b) `aria-label` only, labels out of the DOM while collapsed.**
  - For: certain frame.
  - Against: the labels would come and go with the rail. That means re-render work on every hover, and the open rail's fade is lost.
- **(c) Leave it to Apple (M-18).**
  - Against: VoiceOver users on macOS 26 keep pressing the wrong rail.

**Lean: (a)**, and Mac Test leans the same way ("make a collapsed rail button's box the icon only").
- It goes in patch 44 if the coordinator wants it before Arun opens the PR, since it is small and has its own proof. Otherwise it is patch 45's.

## The diff
```diff
diff --git a/src/ChuvadiReader.Ui/wwwroot/css/shell.css b/src/ChuvadiReader.Ui/wwwroot/css/shell.css
index 04e0ec9a..9f5e0f65 100644
--- a/src/ChuvadiReader.Ui/wwwroot/css/shell.css
+++ b/src/ChuvadiReader.Ui/wwwroot/css/shell.css
@@ -337,6 +337,12 @@ html[data-shell="tablet"] .enc-row, html[data-shell="phone"] .enc-row { min-heig
 .rb-k { font-family: var(--chvd-mono); font-size: 10px; color: var(--chvd-ink-muted); opacity: 0; transition: opacity var(--chvd-quick); }
 .rb.primary .rb-k { color: var(--chvd-surface-mid); }
 .srail:hover .rb-l, .srail.open .rb-l, .srail:hover .rb-k, .srail.open .rb-k { opacity: 1; }
+/* M-34: a rail button holds only its icon while its label isn't shown (the rail collapsed, or narrow beside a card).
+   The label and key take no room then, so the button's own box, which accessibility reports (macOS 26 turns VoiceOver's
+   press into a click at its centre), is what is on screen, and the press lands on the button, not on the View rail. */
+.srail:not(:hover):not(.open) .rb, .mview.has-card .srail .rb { overflow: hidden; }
+.srail:not(:hover):not(.open) .rb-l, .srail:not(:hover):not(.open) .rb-k,
+.mview.has-card .srail .rb-l, .mview.has-card .srail .rb-k { min-width: 0; max-width: 0; overflow: hidden; }
 .rsepx { height: 0.5px; background: var(--chvd-border-soft); margin: 5px 4px; flex: none; }
 .rspacer { flex: 1; min-height: 8px; }
 .rtext { height: 24px; flex: none; display: flex; align-items: center; justify-content: center; font-family: var(--chvd-mono); font-size: 10px; color: var(--chvd-ink); white-space: nowrap; }
```

## Proof
`docs/coordination/proposals/m34-rail-button-frame.mjs <shell.css>` (moves to tools/PixelProof with the fix) (Chromium) measures a collapsed and an open Tools-rail button: the button's box, its content's right edge, and what lies at its centre.

| | collapsed: content right edge / rail right edge | open |
|---|---|---|
| today | 961 / 854: **FAIL**, past the rail and into the View rail | 832 / 854, label shown |
| with (a) | 834 / 854: **PASS** | 832 / 854, label shown, button unchanged |

The real check is Mac Test's Accessibility-press probe on macOS 26.
