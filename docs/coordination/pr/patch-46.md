Two small portal items (14 Dec). Build log sections 134 to 136.

- D-251: the greeting name is kept in the person's browser with the appearance settings, as D-247 said. Its key joins AppearanceSettings.Keys and UserProfileService stores through the host's appearance store, as ThemeService and PreferencesService do. Desktop hosts are unchanged (their settings aren't kept apart).
- Web UI N-7 (b), D-250 (1): on the portal the Settings footer reads "Appearance is saved in this browser" (it shows under every Settings page, and only appearance is kept); the desktop apps keep "Changes save automatically". Web UI's exact diff.

Proof (Linux bench, on this branch): both solutions 0 warnings; 829 tests pass, 10 skipped, full runs clean twice. AppearanceStorageTests cover the greeting name (it goes to the browser store and not the session's); PortalWordingTests cover the footer on every platform kind.
