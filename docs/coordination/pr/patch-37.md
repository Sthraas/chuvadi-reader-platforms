Patch 37 on main 666d28f. Build log section 67 has the full account.

## What changes
- **WT-34 (High, security).** On the portal, Arrange's Open session… reopened every PDF and picture its uploaded session file named by path: another person's upload, or any PDF on the server, and Bind then gave a copy. Now a host says whether it trusts the paths in a session file (new Platform seam `ISessionSources`). Where it doesn't (the portal), a session file's path is never opened: each PDF and picture is matched by its file name to the person's own files in this session, and nothing else is reachable. The answer no longer tells whether some server path exists.
- **D-230.** A source that isn't among the person's files is skipped with "Upload X again to bring its pages back." The session file written for download (Save session…, and D-206's Sign out) carries no server paths, only file names, and opens again.
- **Desktop and Android are unchanged.** The kit's default trusts paths: there the session file names the person's own files on their own device.

## Before the portal is fixed
Web registers its own `ISessionSources`: `TrustsPaths => false`, and `PersonsFiles()` lists the person's own upload folder for this session, newest first.

## Proof
- Both solutions build with 0 warnings; 667 tests pass, 10 skipped. Trimmed probe 58 of 58 services (one new seam), same 17 trim notes.
- SessionSourcesTests (6): another person's upload named by path is never opened; a server PDF isn't opened and the answer is the same whether it exists; the person's own upload of the same name brings the pages back; pictures likewise; the downloaded file holds no server path and opens again; on the person's own device paths are trusted as before.
