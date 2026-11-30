Patch 36 on main 4ffd755. Build log section 66 has the full account.

## What changes
- **B-38 (S2): Mark's permissions-password field can be typed into again.** When Mark on a file that forbids changes stopped to ask, the shell still said Mark, so the next render turned Mark back on, asked again and emptied the field with every key. Mark is now left through the shell's mode; the right password turns it on the same way.
- **B-39 (S3): Save as's note about the new permissions password is seen.** A save now clears the selected mark (whose card hid the Marks card), and the note has its own line in body type, in the Marks and stamp cards.
- **B-40 (S3): the Excel sheet pager skips hidden sheets (D-214).** Arrows, number box, swipes and the outline skip hidden sheets in the direction they were going; with none shown that way, the view stays. The outline lists only shown sheets; the counter names the sheet in view. The number box puts back the number in view when a typed one can't be reached (every viewer).
- **AT-33 (S2): a save refused for Tamil or emoji no longer leaves a file behind.** The text is checked before any save picker opens (Android's picker makes the file when a name is picked): Mark's Save as, the stamp's Save as, and every Arrange save that stamps.
- **P-11 / AT-34 (Android): a refused save writes nothing, not even the working copy.** The three saves into the opened file ask the host first (IFileWriteBack.CheckSourceAsync), right after the source check and before anything is written. Its default does nothing, so desktop, Mac and Web are unchanged.
- **D-225 (1): headers and footers are held, as D-198 holds redaction.** chuvadi-pdf 3.32.0's HeaderFooter.Apply drops a page's own fonts when the page keeps its font list by reference, so the page's text disappears. Nothing writes a header or footer; Protect's stamp card says "Headers and footers come back with the next update"; Arrange's buttons are greyed and still answer a press with the reason; a header or footer already set is kept, left out of what is saved, and said. Watermarks and page numbers work as before.
- **D-225 (2): page operations ask for the permissions password first** on a file whose permissions forbid assembling pages (merge, split and extract, Arrange), as Mark does (D-207). A wrong password asks again; Cancel stops; nothing is written without it (Core enforces it too). The new file keeps the same permissions.
- **WT-32: the lock checks come first.** A file still locked with an open password stops the operation at once ("…is locked with a password. Open and unlock it first, then try again."), before "The new file will not have everything".
- **Web UI:** D-206 (0365031): the portal's Arrange question at Sign out offers Save session… as a download. AR51 (0365031): Arrange's Session… menu sits above its own click-catcher. D-227 (2e84c27): the phone's Arrange gets Open session… in its ⋮ sheet.
- **Android P-10 (D-205):** Back while a question is on screen is Cancel, as Escape is (close, page-operation, lock choice and password questions).

## Proof
- Both solutions build with 0 warnings; 661 tests pass, 10 skipped (4 header/footer tests skip with D-225's reason and return with the library fix). Trimmed probe 57 of 57, same 17 trim notes.
- Browser proofs, all passing: locked-mark 12 (new: B-38, B-39), excel-grid 23 (B-40), new-file-lock 24 (D-223, the D-225 hold, D-225 (2)), close-guard 24, close-guard-work 7 + 1 skipped, library-holds 14, Arrange close 25, find-short-screen 4.
- Desktop screens against main: Arrange differs only by the greyed Footer button (intended), Home by its clock; the rest identical.

## Behaviour changes
- Windows and Linux: B-38, B-39, B-40, AT-33, AR51, D-225 (1) and (2), WT-32.
- Android: also P-10, P-11 and D-227.
- Portal: also D-206 and D-227.
