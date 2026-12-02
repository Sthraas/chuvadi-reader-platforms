# Patch 41: for Arun to open (after patch 40)

Stacked on patch 40, which is stacked on patch 39. Until those merge, compare against patch 40's branch. Once they have merged, open it against main.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-41

**Patch 41 on its own (review):**
https://github.com/arunshivab/chuvadi-reader/compare/platform-foundation-40...platform-foundation-41

**Title:**

    Patch 41: engine step 3 (D-202 A2): every tool that reads or writes a file runs in an engine, each writing job in a short-lived engine of its own

**Description:**

    Engine step 3 (D-202, A2). Build log sections 85 to 92.

    - Small readers in the viewing engine: document properties, outline, the signatures check, the page-operation card, folder search and the Library's page counts.
    - Every writing tool in a short-lived engine of its own (one per job, with the viewing engine's limits, ended when the job is done), so a hostile file stops only its job's engine and viewing never waits behind a job:
      Make smaller, Flatten, Merge, Extract, Split; Arrange's Bind, Lift, Bind all, Combine, N-up and Booklet; Password set and remove; Export pictures; Sign with a certificate file; Redact; Stamp; Recovery; the bookmark editor's save; and Mark's and Protect's saves.
    - Searches that can take a while (Redact's text search and tagged check, Arrange's search in a source) run in a job's engine too, so they never hold up the pages being drawn.
    - The app's state goes with each job and comes back: the passwords given, the lock chosen for a set of files and the files made here (BUG-19, D-223). A lock crosses as its parts; its permissions are read back from /P with the library's own PermissionMask.
    - A tab's bytes held in memory (Stamp, Mark's save, bookmarks) cross with the request and come back locked the same way (D-207); nothing is written to disk on the way, as in the app. A composed file comes back over the wire, never through a scratch file.
    - Failures in a job's engine are the exceptions the tool throws in the app, so every card says what it said before (including the library's own password exception; Merge no longer says "The password is wrong." where the app says "One of the files is locked…").
    - Platform contract kept: a job's engine starts with Purpose "tool", the contract's name for it.
    - Hosts: nothing new to do. Windows and Linux use the engine they already have; Android, Mac and the portal run every tool in the app as before.

    Proof (Linux bench): both solutions 0 warnings; 765 tests pass, 10 skipped (EngineReadTests 6 and EngineJobTests 21, each against the real engine and compared with the app's own output, byte for byte where the output has no random key); trimmed probe 61 of 61, the same 17 trim notes. Proofs with the engine on: new-file lock 22/22, library holds, close-guard Arrange and Arrange comes back (38), locked mark 11/11, signature box place and cover as before; two engines run at once during a job; desktop pixels engine off against on identical apart from sub-pixel noise in the home page's animated chart.

**For Arun's decision (build log 92):** before a tab's save, the app still opens the tab's source bytes to read its lock (which password opened it, may it change). It parses the trailer and encryption dictionary, not the pages.
- (a) Leave it in the app: small, but a hostile cross-reference table is still parsed in the app.
- (b) Ask the viewing engine, which already has the tab's file open, for its lock: no bytes cross and nothing is parsed twice. Needs one new viewing request and a change to how the save plans its lock.
- (c) Plan the lock inside each save job (the bytes already go there): the Ui keeps calling as now, but the password checks still need (a) or (b).
- Lean: (b).

**For the coordinator:**
- Shared Ui: Reader.razor now saves bookmarks through `OutlineService.WriteThrough` and injects the job engine. No change to what anyone sees.
- Watch: `SingleInstanceTests.Second_launch_hands_its_files_to_the_running_copy` failed once under full-suite load on the work branch, then passed 17/17 three times on its own. It is not touched by this patch.
