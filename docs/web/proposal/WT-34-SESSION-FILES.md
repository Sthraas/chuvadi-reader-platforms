# WT-34 (High, security) and D-230: Arrange session files on the portal, for the Foundation

Branch `platform/web-wt34` on top of `platform/web` (patch 36). The shared part is for the Foundation to take
into its next patch as it sees fit; the Web part goes onto `platform/web` once the shared part is in a patch.

## The problem
1. **Out:** a session file the person downloads (Save session…, and D-206's card at Sign out) names every file
   by its full server path: `…/workers/<person key>/data/users/<person key>/sessions/<session id>/uploads/…`.
2. **In (the serious one):** `SessionService.LoadSessionAsync` returns the paths as written, and
   `BenchService.ImportSessionAsync` opens them (`File.Exists`, `IPdfReader.OpenAsync`, `File.ReadAllBytes` for
   image pages). A session file is the person's own, so it can name any file the portal process can read:
   another person's upload on the same worker or server, or `/etc/passwd` as an image page.

## Shared change (Core), small and desktop-neutral
- New `src/ChuvadiReader.Core/Reader/ISessionFiles.cs`: `string ToFile(string path)` and
  `string? FromFile(string stored, string fileName)`.
- `SessionService(IAppPaths? paths = null, ISessionFiles? files = null)`:
  - `SaveSessionAsync` (a file the person keeps) passes `Sources[].Path`, `Pages[].SourcePath` and
    `Pages[].ImagePath` through `ToFile`.
  - `LoadSessionAsync` (a file the person picked) passes each through `FromFile`; one the host won't open
    becomes empty (never the bare name: a relative name would be looked up in the process's folder), so
    Arrange skips it and names it, as today. Null lists in the file are read as empty.
  - Kept desks (D-203) are the host's own file: they use the plain write and read, paths unchanged.
  - With no `ISessionFiles` (desktop, Android) nothing changes.
- `BenchService` is not touched.
- Test: `tests/ChuvadiReader.Tests/SessionFilesHookTests.cs` (3).

## Web part
- `src/ChuvadiReader.Web/Files/PortalSessionFiles.cs`, registered scoped in `Program.AddReader`:
  `ToFile` = the file name only (`SpaceLayout.SafeFileName`); `FromFile` ignores any path and looks for the
  name (case-insensitive) among this session's uploads only, the latest when there are several (D-230).
- Tests: `tests/ChuvadiReader.Web.Tests/SessionFilePathsTests.cs` (7), and `tests/web-e2e/arrange_signout.py`.

## For Web UI (wording only, D-230)
Today Arrange says "Session opened with 0 source(s). Skipped 1 missing source(s) and 0 page(s): Source not
found — skipped: sample.pdf". D-230 asks that it says which file to upload again; on the portal
(`PlatformKind.Web`) something like "Upload sample.pdf again, then open the session to bring its pages back."
The file name is already in `SessionImportResult.Warnings`; a list of the missing names on the result would
make the wording easier, which is the Foundation's call.

## Seen in the browser (1 Dec, `arrange_signout.py`, four engines)
- The downloaded session names `sample.pdf` only.
- D-230: after uploading `sample.pdf` again, opening the session gives "Session opened — 1 source(s) restored."
- A crafted session naming `/etc/hostname` (as a PDF) and `/etc/passwd` (as an image page) opens neither:
  "Skipped 1 missing source(s) and 2 page(s): Source not found — skipped: hostname; Image not found — skipped:
  (unknown)". The image's name is lost because a refused image path comes back empty; if the Foundation wants
  the name kept, `ImportSessionAsync` could name it from the stored value before the lookup.
