Patch 39, on top of patch 38 (engine step 1). Build log sections 68 and 73 to 80.

Windows Test re-test of patches 36/37:
- B-39 Arrange Bind: Bind from one locked file failed with "This PDF is encrypted…" (the composer used the file's still-encrypted bytes). It now binds, keeps the source's lock, and shows the D-210 note.
- BUG-19 / AR19: the shelf uses the password given in the tab, or asks with the password card (again after a wrong one); Cancel leaves the file off with a plain reason, and no repeating toasts.
- AR59 / BUG-25: an error in a page replaces only that page ("Go back to Home"); side bar, tabs and files stay. Errors reach the error log (ErrorLogProvider in the host kit; Windows also logs each page-process crash with its memory).
- D-226: Arrange thumbnails are 300 px pictures from Pdf.Raster (1,200 px for Crop and Compare), drawn in the engine too. Three dense files: 0.54 MB of HTML instead of 12.96 MB. Arrange's thumbnail CSS had been dead since June (:deep → ::deep).
- CR21: closing a tab drops its waiting engine requests and stops its Find; very long lines show as bounded rows (a 19 MB one-line file: 160 MB in the renderer instead of 2,001 MB).
- NEW-4: Save, Save as, Open and Print work from a text box; Escape lets go of a Mark text box.
- VW19: the Excel value bar shows a date as its number format writes it (stored values unchanged for Find and copy).

Engine: the replacement engine starts as soon as a crash is noticed; a file stopped before any page shows only the bar.

Decisions:
- D-234: AT-40 Back goes Home, and leaves from Home (HomeRequested in IAppLifecycle, a default member); AT-44 Back closes the Find bar first; B-41 the sheet counter counts the sheets on show.
- D-232: every save says "Saved → <file>".
- D-236: M-30 the side rails open on the pointer (no Info.plist key); PS13 "Name new files" (-marked or (copy)); PR19 an expired certificate is asked about and can still sign; RD39 Find takes the selected words.
- B-39 on Linux: the save note survives the text box's focus coming back.
- AT-39 and D-228 (held, from the work branch).

Proof (Linux bench): both solutions 0 warnings; 720 tests pass, 10 skipped; trimmed probe 59 of 59 (17 trim notes); desktop screens identical except Home's clock and one anti-aliased pixel column on Library at 1x; proofs for each item are named in the build log.
