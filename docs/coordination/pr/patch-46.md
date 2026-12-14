# Patch 46: for Arun to open (complete)

Complete and proved. Based on Reader main 172d177 (patch 45 merged, PR #39, D-252), so it opens against main as it is.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-46

**Title:**

    Patch 46: the greeting name kept with the appearance settings (D-251) and the portal's Settings footer wording (Web UI N-7, D-250)

**Description:**

    Two small portal items (14 Dec). Build log sections 134 to 136.

    - D-251: the greeting name is kept in the person's browser with the appearance settings, as D-247 said. Its key joins AppearanceSettings.Keys and UserProfileService stores through the host's appearance store, as ThemeService and PreferencesService do. Desktop hosts are unchanged (their settings aren't kept apart).
    - Web UI N-7 (b), D-250 (1): on the portal the Settings footer reads "Appearance is saved in this browser" (it shows under every Settings page, and only appearance is kept); the desktop apps keep "Changes save automatically". Web UI's exact diff.

    Proof (Linux bench, on this branch): both solutions 0 warnings; 829 tests pass, 10 skipped, full runs clean twice. AppearanceStorageTests cover the greeting name (it goes to the browser store and not the session's); PortalWordingTests cover the footer on every platform kind.

**For the other chats:**
- Web: nothing to change; the portal's registered IAppearanceStorage now also keeps the greeting name.
- Web Test: WT-36 can be re-tested with the name too once Web's browser store is in.
