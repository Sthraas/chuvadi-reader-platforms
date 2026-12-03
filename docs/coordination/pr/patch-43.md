# Patch 43: for Arun to open (complete)

Complete and proved. Based on Reader main c3d8452 (patches 39–42 merged, PRs #33–#36), brought in with a plain merge, so it opens against main as it is.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-43


**Title:**

    Patch 43: D-240 (NEW-1 hand-over, AT-46 "opened"), D-245 (AT-50 desk menu sheet) and the other chats' shared-code items (Mobile UI H-35/H-34/H-36, Linux's engine findings, Linux Test's B-42 and HO33)

**Description:**

    D-240, D-245 and the shared-code items the other chats sent on 3 Dec. Build log sections 98 to 104.

    - AT-50 (D-245): on the phone and tablet, Arrange's desk ⋯ menu opens as a bottom sheet, as the phone's other menus do: the desk's name, Done, the handle, a scrolling body, every one of its 24 items reachable at 44 px in portrait and landscape. Desktop keeps its menu.

    - NEW-1 hand-over (D-240 2): a second launch's file is taken by a busy running copy within 5–6 s (was 1–1.5 s) instead of a second window opening; the listener can no longer stop for good (a hand-over slower than its 2 s read used to end it, and every later launch then opened its own window); one log line per launch ("Chuvadi launch: handed over 2 files to the running copy in 31 ms"), Windows writing it to its error log.
    - AT-46 (D-240 4): a new platform-contract flag, IncomingWay. Files the person opened with Chuvadi (Open with, Share, a launch with files, a second launch) always open as documents, whatever screen is showing; a drop on Arrange still goes to the shelf. Windows and the kit pass it; the other hosts' one-line changes are listed in docs/foundation/SINGLE-INSTANCE.md.

    - Mobile UI H-35 (AT-42): every Reader command also redraws the Reader, so what a command changes shows at once when it ran from outside the Reader (the phone's ⋮ sheet and floating button, a shortcut, a native menu). On the phone, Save as new PDF with letters the file can't hold yet was refused without a word; now the Marks card says so within 2 s. H-34: FEATURES.md's viewers section. Mobile UI's diff, unchanged.
    - Mobile UI H-36 (AT-44): Android's Back also closes Find in a Word, Excel, text or web file, and stays on the Reader. Mobile UI's diff, unchanged.
    - Linux's engine findings (patch 38):
      36a, a jump to the last page after fast paging never drew: the engine session keeps the pages near the one just drawn, as the app's own reader does (Linux's one-line diff).
      36b, closing a heavy drawing mid-draw made the next file wait 9–10 s: a new Cancel frame, read by the engine beside the request it is answering and never answered, stops the closed document's render (Linux's option A; the app's own reader already did this, D-152).
      36c, the app kept ~100 MB after a drawing closed with the engine on: closing an engine session asks for the same memory relief as the app's own reader on a heavy close.
      Finding 3: the engine's last error line is read before deciding why it stopped (a memory death could be named "stopped"), and the time-out test no longer counts a slow runner's cold start. Finding 6: the single-instance tests no longer run beside the engine tests.
    - Linux Test's B-42: the deep form-field file is checked in the engine since patch 41; proved here with the app's memory unchanged. Hosts without an engine still need the library's fix (asked of the library chat; an app-side guard would be a D-161 workaround).
    - Linux Test's HO33: a PDF still opening when the app dies now comes back held at the next start, as a viewer file does (the tab list is saved before the open starts).

    Proof (Linux bench, on this branch): both solutions 0 warnings; 788 tests pass, 10 skipped, full runs clean twice here and three times on the work branch (new: EngineMemoryTests 3 against the real engine, the 36a test, the HO33 test, SingleInstanceTests +4 for NEW-1 and AT-46, each checked to fail without its fix); trimmed probe 61 of 61, the same 17 trim notes. Mobile UI's backorder.py and markrefuse.py run here on the preview: before (patch 42) Excel Find's Back went Home and the phone's Save as said nothing; after, 5/5 and 4/4 (tablet 4/4). Desk menu (new proof): before, phone portrait 14 of 24 items reachable, landscape 4 of 24, tablet portrait 23 of 24; after, a bottom sheet with 24 of 24 at 44 px in all four, desktop's menu unchanged. Without the Cancel the next file waited 3,260 ms; with it under 2 s. Desktop engine off against on 26 of 27 identical (Home's animated chart, 29 sub-pixels, as on earlier runs); locked mark and new-file lock with the engine on 33/33.

**For Android Test:** AT-47, AT-48 (patch 42) and AT-50 are ready for their next round; `tools/PixelProof/touch-targets.js` and `desk-menu-sheet.js` measure the same controls in the preview.

**For the other chats (from the coordinator):**
- Android: in `DocumentImport`, `_incoming.Receive([local], IncomingWay.Opened)`. One line; Open with and Share then open the file even on Arrange (AT-46).
- Linux: pass the error log to `DesktopSingleInstance.ClaimAsync(args, log: …)` (NEW-1's line per launch); `incoming.Receive(launch files, IncomingWay.Opened)` in `Program`; drops unchanged.
- Mac: `MacFileArrivals` passes `IncomingWay.Opened`.
- Windows: done here (the launch's files are `Opened`, the drop stays a drop; the launch line goes to `startup-error.log`). NEW-1's fallback, (3) of D-240, is the Windows chat's.

**For the coordinator:**
- Library ask (B-42, for hosts without an engine): bound the form-field walk in `SignatureReader` and stop its growth with depth. In the app here a 10,000-deep tree allocates 576 MB in the signature check.
- Windows chat: Linux's finding 4 (B-43 on Windows, an escaped link opening the browser without asking) is in the Windows host.
- Found and fixed while proving 36b: the engine's new reading thread could crash the engine when a Quit arrived (one full-suite run in three). Fixed and proved with three clean runs.
