# Patch 42: for Arun to open (after patch 41)

Stacked on patch 41 (which is on 40, then 39). Until those merge, compare against patch 41's branch; once they have merged, open it against main. Patches 39, 40 and 41 are unchanged.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-42

**Patch 42 on its own (review):**
https://github.com/arunshivab/chuvadi-reader/compare/platform-foundation-41...platform-foundation-42

**Title:**

    Patch 42: D-239 (PS13 Ask, the save's lock read in the engine, WT-35, AT-45) and AT-47/AT-48 touch targets

**Description:**

    D-239 and two Android Test findings. Build log sections 93 to 97.

    - PS13 "Ask" (D-239 1): Settings › Name new files offers -marked, (copy) and Ask. Under Ask every save dialog (Mark's Save as, Stamp, Sign, Redact) suggests the file's own name, and choosing the source itself is refused with "Choose another name"; nothing is written. Press has no dialog, so it keeps -pressed. -marked and (copy) behave as before.
    - The save's lock read (D-239 2): before a tab's save, its lock is read in the viewing engine from the tab's path (the facts only; no bytes cross) and the app decides from those facts with the same code as before. Covers every save's lock plan, "may it change" before Mark, and the permissions/open password checks. A file changed on disk since it was opened is read from the tab's copy in a job's engine. Nothing about a tab's lock is parsed in the app any more.
    - WT-35 (D-239 4): the portal's Settings hide the desktop-only items (kiosk, local sign-in and roles, the audit trail, crash drafts, a diagnostics file). Web UI's proved diff, unchanged; desktop and Android are unchanged.
    - AT-45 (D-239 5): Merge, Split and Arrange ask D-198's question only when at least one file would lose something (a named item, or layers); otherwise they go straight to the save picker. When asked, every file is still named.
    - AT-47: Arrange's shelf tools are 44 px tall on the tablet. AT-48: Arrange's cards on the phone (Press, and Numbering, Export and Scatter, which share its parts) meet the 44 px rule: close, the strength choices, the foot's buttons, and "change…" with a 44 px hit area.

    Proof (Linux bench): both solutions 0 warnings; 779 tests pass, 10 skipped (new: EngineLockTests 8 against the real engine; PS13, AT-45 and Web UI's portal tests); trimmed probe 61 of 61, the same 17 trim notes. Proofs: touch targets (new) tablet 2/2 and phone 6/6 at 44 px (before 0/2 and 0/6, AT-48's own numbers); PS13 Ask (new) 7/7; library holds reworked for AT-45 13/13; with the engine on, locked mark 11/11, new-file lock 22/22, PS13 7/7, Arrange 25/25; desktop engine off against on 25 of 27 identical (Home's clock between runs).

**For the coordinator:**
- Shared Ui changes in this patch: Settings (WT-35's six files from Web UI, and the third "Name new files" choice), Reader.razor, Reader.Lock.cs and Reader.Shell.cs (the Ask refusal and the engines passed to the lock read), Redact.razor (the Ask refusal), mobile.css (AT-47, AT-48). Nothing changes on desktop except the new Settings choice.
- For Android Test: the tablet shelf tools and the phone Press card are ready for re-test in their next round (`tools/PixelProof/touch-targets.js` measures the same controls in the preview).
- Preview only (tests): `CHVD_PICK_SAVE_DIR` makes the save picker answer the suggested name in a folder.
