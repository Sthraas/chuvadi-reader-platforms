# Patch 48: draft (in progress, not for opening yet)

Building on platform/foundation, based on Reader main 263d085 (patch 47 merged, PR #41, D-255). Coordinator 15 Dec 00:14: piece 13 (deep work), M-34's macOS 26 remainder, M-30 once Mac Test's event log with patch 47 says more. Overnight rule: questions go in the Foundation chat with options and a lean, and the work carries on with the lean.

**Pieces so far:**

1. **Deep work looks again once a thread has counted itself busy** (build log 150; held from 47). Mobile UI's 2-core flake: work that arrived while a thread had taken its own but still counted free waited for the first piece instead of getting a thread. `DeepWorkTests.Work_that_comes_while_a_thread_is_taking_its_own_gets_a_thread_too` (fails without, passes with).
2. **Two tests judge against what they measure under the same load** (build log 152). The sheet-stop test compares sheet 2's wait to start with its own drawing time, and still fails when the sheet isn't stopped (proved). The engine time-limit test allows 15 s against its 60 s spin.

3. **Find opened again comes with the last search's words highlighted** (build log 153; WT-40, Web Test's lean (a), taken overnight for Arun to confirm). `FindAgainHighlightsTests`.

4. **An engine document's close weighs the heap's growth too** (build log 154; Linux finding 8 after patch 47, option A2). 36c's drawing counted under 64 MB while 80 MB of heap stayed; the close now also asks for relief when the heap grew 64 MB or more while it was open. `EngineMemoryTests.A_close_after_the_heap_grew_past_the_line_asks_for_relief_even_when_the_count_is_small`.

Paused 15 Dec 00:38, resumed 21 Dec 15:38.

**Open items:**

- **M-34's macOS 26 remainder:** WebKit keeps VoiceOver's stand-in pointer pressed. The Mac host can't do it cleanly (Mac chat, 23:48). Lean (a), a known macOS 26 VoiceOver limitation for this release with the WebKit part filed with Apple, so no code here. (c), rails that expand only on `open` and not on CSS hover, would hide the look but not the lost drag, and changes every rail for the mouse.
- **M-30:** waits on Mac Test's event log of a miss with patch 47 in place. Its last patch 47 run had no miss (Intel P26 since patch 44: 9 pass, 2 fail).
- **Mobile UI's tap-path key hold:** Mobile UI offered a shell-side diff, so a tap or click on Find or the command bar holds keys as Ctrl F does, on the desktop too. Lean: take its diff here when it sends it.
