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
