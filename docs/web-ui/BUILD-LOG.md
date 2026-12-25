# Web portal UI — build log

Branch `platform/web-ui` in `Sthraas/chuvadi-reader-platforms`. Newest entries at the bottom.

## 2026-11-06 — session 1

### 1. Inputs read
- `docs/coordination/RULEBOOK.md`, `DESIGN-NOTE.md`, `chuvadi-reader-platform-and-packages.md` (main 0f7ebbb).
- Handout: `Portal & Android.dc.html` 12a–12c (markup and data), `Reader Side Rails.dc.html`, `tokens.css`, README.
- `platform/foundation` (ab7c570): `PLATFORM-INTERFACE.md`, `FOR-UI-CHATS.md`, `EDITS-FOR-APPROVAL.md`, the contracts in `src/ChuvadiReader.Platform`, the Group A patch (it already drafts `PlatformRoot`, `WindowButtons`, `StatusLocation`).
- `platform/web` (4460dd4): build log, `DECISIONS-PENDING.md` (W-01…W-07), README.
- Coordinator update (6 Nov, 05:23): signal = `ShellLayout` cascaded as `PlatformState.Shell` + `<html data-shell>`; Web is always Portal and follows the browser for phone/tablet layouts and ⌘ labels; Foundation drafts `StatusLocation`/`WindowButtons`; `AccountMenu`, `PortalSignIn`, `SangamGate` are mine; AccountMenu drops "My files" and "Shared with me"; Web files are session-only working copies, Save = browser download; packages from the committed `ci/packages` feed.

### 2. Toolchain
- .NET SDK 10.0.403 via the official `dotnet-install.sh --channel 10.0` into `~/.dotnet` (sandbox).
- `dotnet restore ChuvadiReader.Platforms.slnx --configfile ci/nuget.config`, build: 0 warnings, 0 errors (Foundation baseline).

### 3. Branch
- `platform/web-ui` from `origin/platform/foundation` (ab7c570).
- First commit: Foundation's **Group A patch applied verbatim** (`docs/foundation/proposal/foundation-edits-1.patch`, `git apply`, no edits of mine). Reason: my components use `ChuvadiReader.Platform` types, which the Ui can only see through Group A's A1. The coordinator decided Group A centrally (Foundation applies it); this commit is replaced by Foundation's own when I rebase. CI on this branch stays green meanwhile.

### 4. Components (new files only)
`src/ChuvadiReader.Ui/Components/Platform/Portal/`: `PortalSignIn` (12a), `AccountMenu` (12b), `PortalStatusUser` (12b), `SangamGate` + `SangamGatingRow` (12c), `PortalLinks`, `PortalCredentials`, `AccountText`; scoped CSS for each, theme tokens only.
Decisions inside my own code (routine):
- Components hold no sign-in logic. `PortalSignIn` raises callbacks; `AccountMenu`/`PortalStatusUser` read `IAccount`; URLs come from `PortalLinks` (registered by the Web host). So the Web chat owns all Sangam code, as agreed.
- `PortalCredentials.ToString()` hides the password; the form clears the password on submit; the Sangam ID is passed exactly as typed (no trimming).
- Account card positioned as 12b (below the top bar, beside the Tools rail: right = 64 + 54 + 12 px); on browsers ≤ 720 px it anchors 12 px from the right and the chip shows only the avatar.
- Sign-in page stacks card-first under 900 px.
- Scope: storage meter, "My files", "Shared with me" and the "Share a link" gating row left out. Handout texts that the no-storage scope may make untrue are **kept as designed** and raised as U-1.

### 5. Hooks (proposal only, not committed as edits)
`docs/web-ui/proposal/web-ui-hooks-1.patch` + `HOOKS-FOR-APPROVAL.md`: H1 account menu, H2 Upload, H3 status user, H4 `IsPortal`. One file (MainLayout), +11/−2.
- First version wrapped the user item in `@if/else`, which dropped a whitespace text node between two status items on desktop (invisible in a flex row, but not byte-identical). Fixed by switching **inside** the existing `<span class="sb-item">`; desktop markup is now byte-identical.

### 6. Preview host and tests
- `tools/ChuvadiReader.WebUi.Preview` (dev only, `IsPackable/IsPublishable=false`): Blazor Server running the real Ui with fakes (in-memory settings, no pickers, signed-in fake Sangam account). Bug found and fixed in my own preview: `MapRazorComponents` needs `AddAdditionalAssemblies(Ui)` or server routes 404 on a cold load.
- `tests/ChuvadiReader.WebUi.Tests` (xunit, test-only): initials/first name, password never in `ToString`, ID passed as typed, gating list without sharing — 14 tests.
- Added both projects to `ChuvadiReader.Platforms.slnx` (Foundation's programme solution; "platform chats add their projects here").
- `dotnet build ChuvadiReader.Platforms.slnx -c Release -warnaserror`: 0 warnings, 0 errors. `dotnet test`: 18 + 14 + 161 = **193 pass**. Same with the hooks patch applied.

### 7. Visual checks (Playwright 1.x with Chromium, Firefox 1555, WebKit 27.2 — testing only)
- Handout frames 12a/12b/12c captured from the `.dc.html`; built pages captured at 1280×720 (desktop), 1024×768 (tablet), 390×844 (phone) in all three browsers. No console errors or page errors in any browser.
- 12a, 12b (account card) and 12c match the frames in layout, sizes, type and colour (Cream paper), apart from the scope removals and the empty form fields (the frame shows sample values).
- Phone width: my components reflow correctly; the desktop shell around them does not (U-2).
- Desktop unchanged: see `HOOKS-FOR-APPROVAL.md` (markup identical; 48 screenshot pairs, differences only clock digits and antialias jitter that also occurs between two runs of one build).
- Finding for the Reader chat: WebKit at 1× drops the 0.5 px status-bar dividers (F-1).

### 8. Raised to the coordinator
`OPTIONS-FOR-COORDINATOR.md`: U-1 storage wording, U-2 portal at phone/tablet widths, U-3 where SangamGate goes, U-4 password vs login hint, U-5 account menu details (settings URL, download URL, organisation line), U-6 theme toggle and version text on the portal, U-7 server status dot colour, U-8 card position without rails, F-1 WebKit hairlines.

## 2026-11-06 — session 2 (coordinator update 15:41: D-31 to D-39, D-54)

### 1. Inputs
- `docs/coordination/DECISIONS.md` on main (D-01 to D-53 + Arun's 05:39 answers). Mine: D-31 to D-39; also relevant D-07, D-20, D-26 (one combined patch), D-28, D-32, D-54.
- `platform/foundation` 60dca85: Groups A–C applied; startup changes removed `PlatformRoot`/the cascade (read `IPlatformInfo` directly, `Info.Shell()`, `Info.IsPortal()`), window buttons and status text inline in MainLayout; `FOR-UI-CHATS.md`, `STARTUP.md`. No `IAccount.Unit` and no chuvadi-pdf 3.31.2 there yet.
- `platform/mobile-ui` ea5d775 (PhoneShell, mobile.css/js, hook H-1) and `platform/web` 24bf615 (`WebPlatform` thresholds: phone ≤ 599 px, touch tablet ≤ 1366 px; `SANGAM-INTEGRATION.md` S-02).
- `arunshivab/sangam` d43a5ff (rc.16), read only, for D-34.

### 2. Rebase
`git rebase --onto origin/platform/foundation 183f511` — my temporary Group A commit dropped (Foundation's own commits replace it); my session-1 commit replayed cleanly.

### 3. Changes (my files only)
- `PortalSignIn`: D-31 promise texts; D-34 — password field and "Forgot?" removed, `OnSubmitId(string)` gives the Sangam ID as typed (login hint), `ShowSangamId` parameter (default true = 12a) for the U-9 outcome. `PortalCredentials` deleted (no password anywhere in the portal Ui).
- `PortalLinks(DesktopAppUrl, AccountSettingsUrl)` + `PlaceholderDesktopAppUrl` = https://chuvadi.in/download (D-35).
- `AccountMenu.razor.css`: tablet sizes (40 px chip, 48 px rows) under `html[data-shell="tablet"]` (D-32). The card's position already follows `--sh-tools`/`--sh-view`, which mobile.css sets for tablet.
- New `PortalPhoneAccount` (D-32): account block + server line + Get the desktop app / Account settings / Sign out for the foot of the phone ⋮ sheet, in the sheet's own `.ph-row` style.
- New `wwwroot/css/portal.css` (D-37): blue `.status-dot.server`, per theme. Linked by the Web host only.
- Hooks regenerated: `proposal/web-ui-hooks-2.patch` (H1–H4, +7/−3, no new `@code` members → no extra Windows JIT); `hooks-1` removed. H5 and the Mobile UI slot request (`proposal/mobile-ui-request-phoneshell-slot.patch`) documented in `HOOKS-FOR-APPROVAL.md` §2.
- Preview host: no `PlatformRoot`; `PreviewPlatformInfo` with `PREVIEW_FORMFACTOR`; Web values match the Web chat's `WebChrome`/capabilities (`SavesAsDownload`); links `mobile.css` and `portal.css`; `/_preview/open` opens one file (F-3). `serve.sh` runs four servers; `shots.py` shoots portal desktop/tablet/phone with touch on tablet/phone.
- Tests: 15 in WebUi.Tests (D-31 lines pinned, no storage/delete promise, D-35 placeholder, gating list without sharing, name helpers).

### 4. D-34 check (Sangam)
`login_hint` is accepted by OpenIddict and listed in Sangam's parameter review, but no Sangam code reads it: `/login` pre-fills only from its own sign-in cookie. No password grant is enabled either. Reported as U-9 with options; the ID field stays as designed until the coordinator decides.

### 5. Verification
- Build `-warnaserror` 0 warnings; tests 27 + 15 + 161 = **203 pass** (with and without the hooks patch).
- Portal screenshots, Chromium + Firefox + WebKit at desktop 1280×720, tablet 1280×800 (touch), phone 390×844 (touch): no console or page errors.
- Phone and tablet were checked with Mobile UI's files copied in **locally only** (their `PlatformState` use adapted to `IPlatformInfo`), plus H5 and the slot: Upload in the ⋮ sheet, account block at its foot, and using a row closes the sheet (first draft passed a plain `Action` → sheet state closed without re-rendering; fixed by having PhoneShell pass an `EventCallback` on itself). All local copies removed before committing.
- Desktop unchanged with hooks-2 (Windows profile): markup of `/`, `/library`, `/settings` identical; 48 screenshot pairs → 34 identical, 12 clock digits, 2 sub-pixel icon antialiasing (visually identical; same run-to-run jitter as session 1).

### 6. Raised
`OPTIONS-FOR-COORDINATOR.md`: U-9 login_hint, U-10 position of the phone account block, U-11 two Home lines untrue on the portal; F-2 doubled full stop in the greeting, F-3 one pending path in `OpenDocumentService`, F-4 Mobile UI still on the removed cascade.

### 7. D-54 rebase (chuvadi-pdf 3.31.2)
The Foundation landed 3.31.2 during this session (`be4498a`). Rebased onto it: clean; `web-ui-hooks-2.patch` still applies; build 0 warnings; tests 27 + 15 + 161 pass; Windows-profile markup of `/`, `/library`, `/settings` identical with and without the hooks; portal desktop and tablet screenshots unchanged in Chromium. (Phone on the committed branch shows the desktop shell and a 404 for `mobile.css` — expected until Mobile UI's files land with the combined patch.)

## 2026-11-07 — session 3 (coordinator 6 Nov 23:54: U-9 a, U-10 a, U-11 a; F-2/F-3 → Foundation; F-4 → Mobile UI)

### 1. What changed underneath
- `platform/foundation` 63af90f: combined hooks (D-26) applied — H1–H4 in MainLayout (Foundation's own form: `IsPortal` property; user item wrapped in `sb-item`), the blue-dot rule in `shell.css`, `IAccount.Unit` (default null) shown in `AccountMenu`, Mobile UI's phone/tablet files and `mobile.css`. **It carried my session-1 Portal files** (password field, old promises, `PortalCredentials`, three-argument `PortalLinks`).
- `platform/web` 4761662: fills `Unit` from Sangam's `sangam_org` and registers `PortalLinks` with three arguments (session-1 shape).
- `platform/mobile-ui` f29b6a6: no `PhoneShell` slot yet.

### 2. Branch rebuilt on foundation
`git reset --hard origin/platform/foundation`, then my current versions of the files I own checked out from 475f7af: Portal `PortalSignIn`(+css), `PortalLinks`, `PortalStatusUser`, `AccountMenu.razor.css`, `PortalPhoneAccount`(+css); `PortalCredentials.cs` deleted; `tests/ChuvadiReader.WebUi.Tests`, `tools/ChuvadiReader.WebUi.Preview`, `docs/web-ui`. Kept the Foundation's `AccountMenu.razor` (its Unit line). `portal.css` dropped (rule now in `shell.css`). Preview project added to the slnx beside the Mobile UI preview.

### 3. Decisions applied
- U-9 (a): `PortalSignIn.ShowSangamIdDefault = false` — the card shows only "Continue with Sangam" and the desktop-app line. Field and `OnSubmitId` kept for U-9 (c). Test added. Preview: `?id=true` shows the field.
- U-10 (a): unchanged (foot). Slot request and H5 regenerated against 63af90f (`mobile-ui-request-phoneshell-slot.patch`, `web-ui-hooks-3-phone.patch`; `web-ui-hooks-2.patch` removed — applied by the Foundation).
- D-35: "· Unit" added to `PortalPhoneAccount`; preview fake account has Unit "Records".
- Phone block dot: same colours as `shell.css` (`#2c3e8c`, dark `#8fa3e6`).
- Web chat: one-line `PortalLinks` change needed (OPTIONS U-12).

### 4. Verification
- Build `-warnaserror` 0 warnings; tests MobileUi 3 + Hosting 28 + WebUi 16 + Reader 161 = **208 pass** (also with both phone patches applied).
- Chromium, Firefox, WebKit × portal desktop 1280×720 / tablet 1280×800 (touch) / phone 390×844 (touch), with the phone patches applied: no console or page errors; ⋮ sheet shows Upload and the account block with "· Records"; "Account settings" opens a new tab and closes the sheet. Sign-in shows only "Continue with Sangam" + the desktop-app line at every width.
- Windows profile server-rendered markup of `/`, `/library`, `/settings`: identical with and without the phone patches.
- Committed state: phone patches reverted (MainLayout and PhoneShell are not my files).

## 2026-11-07 — session 4 (coordinator 7 Nov 01:00: phone route approved; licence proprietary, free for everyone)

### 1. Checked
`platform/foundation` 2fafb60 (second combined patch: F-2, F-3 queue, Home Web wording; does not yet take my Portal files or H5 — coordinator says both are coming), `platform/mobile-ui` 26739e8 (no `PhoneShell` slot yet), `platform/web` 9cf2a3b, `main` 577cd0c (D-61 to D-68; D-63 = U-9, D-64 = U-10/U-11, D-66 = F-2/F-3). No LICENSE/EULA on any branch yet.

### 2. Terms of use (U-13)
- `PortalLinks` gains optional `TermsUrl` (default null). `PortalSignIn` shows "Terms of use" under the desktop-app line only when it is set. Two-argument construction unchanged.
- Test: terms optional, two-argument call still valid. Preview passes "/terms".
- Wording options (link only / "by continuing you accept" / checkbox) raised as U-13; built the link only.

### 3. Rebase
Onto 2fafb60: clean (the second patch touches none of my files). Both phone patches still apply (`git apply --check`). README: F-3 note updated (one `Request` per uploaded file is fine now), `TermsUrl` in the integration example; preview comment updated.

### 4. Verification
Build `-warnaserror` 0 warnings; tests Hosting 33 + MobileUi 11 + WebUi 17 + Reader 171 = **232 pass**. Chromium, Firefox, WebKit at desktop, tablet and phone: no console errors; the terms line fits the card at every width. (On this branch the phone ⋮ sheet has no account block — expected until the slot and H5 land.)

## 2026-11-07 — session 5 (coordinator 7 Nov 01:34: U-13 a)

### 1. Checked all branches
`platform/foundation` a4acc56 (carries my session-3 Portal files — status-bar spans fixed; `LICENSE`, `legal/EULA.txt` draft, `THIRD-PARTY-NOTICES.txt`; H5 not yet), `platform/mobile-ui` 1a27cd6 (**PhoneShell slot added**, identical to my request), `platform/web` 0e204dc ("hold the 12a integration until the Foundation carries it"), `main` 7801fca (D-69 to D-75; D-75 approves H5, spans, two-argument `PortalLinks`).

### 2. Branch rebuilt on a4acc56
Reset to foundation; my files checked out from f4e20d9 (Portal folder, WebUi tests, preview, docs). Net difference to foundation's Portal files: only the session-4 terms link. Preview project re-added to the slnx (foundation's copy dropped it). Removed `proposal/mobile-ui-request-phoneshell-slot.patch` (done by Mobile UI).

### 3. U-13
Decided (a) — already built. The EULA draft's "using the software you agree to it" fits a plain link.

### 4. H5 against the real slot (local only)
foundation a4acc56 + Mobile UI's Phone folder, mobile.css and mobile.js from 1a27cd6 + H5: 0 warnings; three browsers, phone width, no console errors; account block in the ⋮ sheet on a document view and on Library. All local files reverted.

### 5. Found while testing — raised
- **U-14:** Settings › Account says "Not signed in" / "Sign in with Sangam" on the portal, and the new phone Home avatar leads there (no Sign out on that path). Options in OPTIONS; recommendation (a) a `PortalAccountCard` hook.
- **O-1 to O-3:** Library empty text mentions folders; `PlatformText` says "computer" on Web (theme toggle, name hint); "Ctrl K" tip on touch phones.

### 6. Verification (committed state)
Build `-warnaserror` 0 warnings; tests Hosting 33 + MobileUi 11 + WebUi 17 + Reader 171 = **232 pass**.

### 7. CI did not run (account billing)
Run 42286178538 on de5da8a: every job "was not started because recent account payments have failed or your spending limit needs to be increased" (GitHub billing for the `Sthraas` account) — no code ran. Local: build `-warnaserror` 0 warnings, 232 tests pass. The last green run on `platform/foundation` was 19:42 UTC (a4acc56). Needs Arun (Billing & plans); re-run CI once cleared.

## 2026-11-07 — session 6 (coordinator 7 Nov 01:58: U-14 a; W wording for PlatformText; copyright; CI stopped — build locally)

### 1. Checked all branches
`platform/foundation` 615afde (third combined patch: Licences page and EULA in the app, D-77; my sign-in with the Terms link; `LicenceTextTests` in my test project), `platform/web` d30dbbe, `platform/mobile-ui` 745ef8e, `main` cab9981 (D-76 to D-81). Rebased onto 615afde: clean; my Portal files now equal the Foundation's copies.

### 2. Copyright
The Foundation sets it once for every assembly in `Directory.Build.props` (`Company`/`Authors` "Sthraas Intelligence Pvt Ltd", `Copyright` "© 2026 Sthraas Intelligence Pvt Ltd. All rights reserved.") and in `LICENSE`. My code compiles into `ChuvadiReader.Ui` and the dev-only preview/tests, all under that props file; the repo has no per-file headers, so none added. No visible copyright line in the 12a design; the in-app Licences page (D-77) carries it.

### 3. U-14 (a)
New `PortalAccountRows`(+css) and `proposal/web-ui-hooks-4-account.patch` (H6). "Account settings" hint made neutral after checking Sangam: its `/account` now forwards to a separate account portal whose contents this repo can't confirm. Verified as in HOOKS (portal three browsers × three sizes; Windows pixel-identical).

### 4. W-1 to W-4
Exact wording and suggested `PlatformText` code in OPTIONS. Checked: portal settings are session memory (`SessionAppStorage`), D-29 browser storage covers appearance only; Android reports a keyboard always; "Find or do anything…" is the phone Home search box.

### 5. Build (CI stopped — local only)
Committed state (hooks reverted), .NET SDK 10.0.403: build `-warnaserror` 0 warnings; tests Hosting 33 + MobileUi 11 + WebUi 19 + Reader 171 = **234 pass**. `web-ui-hooks-3-phone.patch` and `web-ui-hooks-4-account.patch` both `git apply --check` clean on 615afde. GitHub Actions not used (billing).

## 2026-11-07 — session 7 (coordinator 7 Nov 04:55: H6 status, legal links, drop overlay; no CI runs)

### 1. Checked all branches
`platform/foundation` fa9d120 (fourth combined patch: W-1 to W-4 applied; `Licence` page serves `/licence`, `/terms`, `/privacy`), `platform/web` 9425984, `platform/mobile-ui` 74c3fd6 (**PhoneShell slot present since 1a27cd6**), `main` 3dcb84c (D-82 to D-92). H5 and H6 are not on foundation.

### 2. Rebase
Onto fa9d120: clean. My Portal files equal the Foundation's copies except `PortalAccountRows` (H6), which only this branch has.

### 3. Legal links
- 12a: "Terms of use · Privacy" under the desktop-app line; new optional `PortalLinks.PrivacyUrl` (fourth argument, default null — the Web chat's earlier calls still compile). Link text "Privacy" matches the `/privacy` page heading. Test added.
- Account menu (12b has no place): options as U-15; not built.

### 4. H6 resent and re-verified on fa9d120
`web-ui-hooks-4-account.patch` applies cleanly; with it applied: build 0 warnings; portal Settings › Account in Chromium/Firefox/WebKit × desktop/tablet/phone shows the real account, no "Not signed in", no console errors; Windows `/settings?section=account` full-page screenshots pixel-identical (3 browsers × 1280×720, 1024×768). H5 also applies cleanly to fa9d120.

### 5. D-89 check list
Written in OPTIONS (handout Walkthrough "Drop to open" + States 8b), including the browser limit: file names are not available during drag.

### 6. Build (no CI: commit carries [skip ci])
Build `-warnaserror` 0 warnings; tests Mobile UI 15 + Hosting 48 + Web UI 32 + Reader 171 = **266 pass**.

## 2026-11-07 — session 8 (D-93: CI back, repo public)
Rebased onto `platform/foundation` 4819d66 (new CI rules: docs-only pushes run nothing, newer push cancels older). Local: 0 warnings, 266 tests pass. CI `platforms` run 42314281411 (dispatched, head 5c37e62): **success** — shared on ubuntu x64, ubuntu ARM64, macOS, Windows; windows-app; pack-check.

## 2026-11-08 — session 9 (coordinator 8 Nov 18:40: finish U-15; D-98 status wording)

### 1. Checked all branches
`platform/foundation` 8098695 (sixth combined patch: **PhoneShell slot, H5 and H6 applied**), `platform/web` 31b063e (drop: Web half of D-89 A), `platform/mobile-ui` 2678dd2, `main` c92e758 (D-94 to D-100; D-97 = U-15 a, D-98 = wording, D-100 Web Test chat). Rebased onto 8098695: clean; my committed Portal files equal the Foundation's copies.

### 2. U-15 (a) built
New `PortalLegalLinks` ("Terms of use · Privacy", each hidden when its URL is null; opens a new tab; reports clicks so menus close). Used under the sign-in card (replaces the inline markup), as a footer under Sign out in `AccountMenu`, and at the foot of `PortalPhoneAccount`. Wrapper divs owned by each host, hidden when empty.

### 3. D-98
`PortalPhoneAccount` server line → "processed on the server · kept in memory only · only you can see it". Status bar is MainLayout's → `proposal/web-ui-hooks-7-status-text.patch` (H7, text only). The 12a pitch's "encrypted at rest" raised as U-16 (not changed).

### 4. D-89 overlay check
Foundation's `PortalDropCatcher` behaviour matches the check list; it is invisible by design while the handout draws a "Drop to open" state → options in OPTIONS (recommend b).

### 5. Verification
Build `-warnaserror` 0 warnings; tests 16 + 54 + 32 + 171 = **273 pass**. With H7 applied locally: Chromium / Firefox / WebKit — desktop status bar shows the D-98 text; account card footer shows "Terms of use · Privacy" and using a link closes the card; phone (390×844, on the Foundation's real slot + H5) shows the memory line and the footer under Sign out; no console errors.

## 2026-11-08 — session 10 (coordinator 19:15: U-16 a / D-103; drop overlay b / D-104)

### 1. Checked all branches
`platform/foundation` f6607a3 (legal drafts reworded for D-98; H7 not yet), `platform/mobile-ui` a20f6d1, `platform/web` 31b063e, `main` d034fb8. Test branch present: `platform/linux-test` (no web-test branch yet). Rebased onto f6607a3: clean.

### 2. U-16 (a)
12a pitch: "…processed on our server, kept in memory only, and visible only to you." Test pins it (no "encrypted at rest"). No other "encrypted at rest" left in my files; the status bar's is MainLayout's (H7, sent).

### 3. D-104 (b) — "Drop to open"
Diff for the Foundation: `proposal/web-ui-drop-overlay.patch` (catcher markup + CSS only). Preview gains `PreviewDroppedFiles` (Web profile) so the catcher renders. Proofs in HOOKS. Found U-17 (overlap with Home's own drop zone) — options raised.

### 4. Build and tests
Build `-warnaserror` 0 warnings; tests 16 + 54 + 33 + 171 = **274 pass**.

## 2026-11-08 — session 11 (coordinator 19:50: U-17 b / D-109)

### 1. Checked all branches
`platform/foundation` 9fbed93 (part 2a: **H7, the D-103 pitch and the drop overlay applied** — `git apply -R --check` of both patches succeeds), `main` 19116b6 (D-108, D-109), `platform/mobile-ui` a20f6d1, `platform/web` 31b063e. No `platform/web-test` yet. Rebased onto 9fbed93: clean; my `src` equals the Foundation's.

### 2. U-17 (b)
Diff for the Foundation: `proposal/web-ui-home-drop-zone.patch` — `portal-drop.js` toggles `chvd-dragging` on `<html>` with the catcher's `on`; one rule in `Dashboard.razor.css` hides Home's zone contents (`visibility`, frame kept). Proved in three browsers, Cream and Night paper; Windows unaffected (HOOKS). Foundation files reverted on this branch.

### 3. Build and tests
Build `-warnaserror` 0 warnings; tests below.

### 4. Push (coordinator 20:22: no force)
The rebased branch no longer followed GitHub's cd03fac, and the force push was refused. I merged cd03fac in with no change to the files (`-s ours`). The ten files that differed were all the Foundation's 9fbed93 work, which this branch already has. Merge commit e27a52a was pushed normally, and CI run 42491908079 is green. Authorship stays Arun's; commits are not re-signed (signing is Arun's choice later).

## 2026-11-09 — session 12 (coordinator 01:30: check against 839d39d; Web Test look bugs; Q-3 / D-119)

### 1. Checked all branches
`platform/foundation` 839d39d (eighth combined patch: 63f37b1 has **U-17**, 839d39d has the Test chats' shared fixes), `platform/web-test` e6014d7 (BUGS.md WT-01 to WT-13), `main` 0f48211, `platform/mobile-ui` 95b9d79, `platform/web` 31b063e (not rebased yet). Merged 839d39d into this branch (a merge, not a rebase, so no force push). My `src` equals the Foundation's.

### 2. My changes on 839d39d (Chromium / Firefox / WebKit)
- `git apply -R --check` succeeds for H7, the drop overlay and U-17.
- 12a: the pitch says "kept in memory only" (Fraunces 15 px). The three D-31 promises are as decided. "Terms of use · Privacy" sits under the card.
- Status bar: "processed on the server · kept in memory only · only you can see it" (H7).
- Account card: "Terms of use · Privacy" footer (12.5 px), linking `/terms` and `/privacy` in a new tab (U-15).
- Phone: in the Reader, the ⋮ sheet shows the account block, the memory line, Get the desktop app, Account settings, Sign out, and "Terms of use · Privacy" at the foot. Phone Home now has the avatar (Mobile UI, handout 4a), which leads to Settings › Account with my rows (H6).

### 3. Web Test look bugs
WT-04 (status-bar wording), WT-05 (12a pitch) and WT-06 (account footer) are fixed in the Foundation and render correctly in the preview. They're still open on `platform/web` until the Web chat rebases. WT-03 (phone shell): the PhoneShell renders at 390×844 in the preview; re-test after the rebase. WT-10 label: Reader's couldn't-open button says "Upload…" on the Web (839d39d). Nothing else in WT-01 to WT-13 is mine.

### 4. Q-3 (D-119 c)
No layout change is needed → `proposal/web-ui-home-session-note.patch` ("0 pdfs · this session" on the two counts). Measured in 3 browsers × 3 sizes; Windows pixel-identical (HOOKS).

### 5. Build and tests
Build `-warnaserror` 0 warnings (with and without the patch); tests 16 + 59 + 33 + 187 = **295 pass**.

### 6. "Upload" in Arrange and Redact (coordinator 01:42)
Branches re-checked first: `platform/web` has moved to 1b32ad8, `platform/android-test` is new, and the Foundation is still at 839d39d. Diff: `proposal/web-ui-upload-wording.patch`. It uses a `PlatformText.FetchOrUpload` helper with the desktop text kept character for character, and covers 7 labels in Arrange and Redact. Proofs are in HOOKS: no "Fetch" left on the portal at any size in any of the three browsers, no overflow, and Windows text and pixels unchanged. Build `-warnaserror` 0 warnings; tests 295 pass.

## 2026-11-09 — session 13 (coordinator 02:30: Q-3 wording; Web rebased)

### 1. Checked all branches
`platform/foundation` f1e4126 (ninth combined patch: open-password prompt), merged in. `platform/web` 1b32ad8 (rebased), `platform/web-test` 86b9587, `main` 6b7051b (D-125 to D-128). My Upload-wording diff hasn't been applied yet and still applies to f1e4126.

### 2. Q-3 with the coordinator's wording
"Files in this session" fits, but "Your shelves for this session are empty — open the Library" wraps to two lines (the Library card grows 19 px) in all three browsers at all three sizes. So I built both (a) a shorter line that fits, "Nothing shelved this session — open the Library", with no size change in any of the 9 cases and Windows pixel-identical, and (b) hide on the Web. Waiting for the choice (OPTIONS). The first Q-3 diff is withdrawn.

### 3. Build and tests
Build `-warnaserror` 0 warnings with each diff applied and with neither; tests **297 pass**.

## 2026-11-09 — session 14 (coordinator 03:07: go ahead with Q-3 (c); Upload diff to the Foundation)
Branches checked: `platform/foundation` d70590a (tenth combined patch, B-24), merged in; `platform/web` 35229c3, `platform/web-test` 2cc43db, `main` ee2b877 (D-129, D-130). Q-3 (c) is sent as `proposal/web-ui-home-session-wording.patch`, with "Files in this session" and "Nothing shelved this session — open the Library". The example line wraps, so I used the line that fits; the hide version is dropped. Both of my open diffs apply to d70590a and build together with 0 warnings.

## 2026-11-09 — session 15 (coordinator 06:05: bring the branch up to date with the Foundation and re-check everything)

### 1. Branches
Checked all: `platform/foundation` eb74e52 (eleventh patch: Docs 2.0.0 / Sheets 2.0.2; twelfth part 1: chuvadi-pdf 3.32.0), `main` 9e3707a (D-139, D-140), `platform/web` c38bd80, `platform/web-test` 45f303e, `platform/mobile-ui` 1f4b4c3. Merged eb74e52 in (a merge, not a rebase, so no force push, per the 20:22 decision). My `src` equals the Foundation's.

### 2. My diffs in the Foundation
`git apply -R --check` succeeds for `web-ui-home-session-wording.patch` and `web-ui-upload-wording.patch`, so both are in exactly as sent. None of my hooks are waiting now.

### 3. Render check: baseline vs merged
I screenshotted every portal surface in Chromium, Firefox and WebKit at desktop 1280×720, tablet 1024×768 touch and phone 390×844 touch: 12a sign-in, 12c Sangam gate, Home, the 12b account menu with its footer (desktop and tablet), Arrange, Redact, and the phone Reader's ⋮ sheet. That's 54 screenshots, compared against a worktree of my previous head (dd0b705) with the two diffs applied, which is the state already proven against the handout.
- Text: identical in all 54 once the clock times are masked.
- Pixels: identical in all 54 with the two clocks masked (Home's date line and the status bar). One 3×12 px sliver on the Chromium 12b chip edge didn't come back on two fresh baseline shots, so it was a one-off render glitch.
- Wording on the portal: "FILES IN THIS SESSION" (capitalised by CSS, the same as "STORAGE MAP") and "Nothing shelved this session — open the Library"; "Upload a PDF to start. / Upload a file" and "Upload a document…"; no "Fetch" on any portal screen; account footer "Terms of use · Privacy"; status bar "processed on the server · kept in memory only · only you can see it".
Nothing needed fixing.

### 4. Build and tests
After a restore for the new library versions: build `-warnaserror` 0 warnings; tests 16 + 39 + 212 + 60 = **327 pass**, 0 fail.

## 2026-11-09 — session 16 (coordinator 07:31: bring the branch up to foundation 022b7c0)
- Branches checked: `platform/foundation` 022b7c0 (twelfth patch parts 2–3 and D-146), `main` a5f7cf0, `platform/web` c38bd80, `platform/web-test` 277e9a7, `platform/mobile-ui` 558a276. Merged 022b7c0 in (a merge rather than a rebase, so no force push; same result). My `src` equals the Foundation's.
- W-02 `host-drop.js` loads only in the Windows WebView2 page (`index.html`) and returns at once without `chrome.webview`, so the portal's drop catcher isn't affected. Re-proved U-17 in three browsers: during a drag the zone's contents are hidden, its frame stays and the overlay shows; afterwards everything is restored.
- Re-shot the 54 portal screenshots against session 15's (eb74e52). The text is identical. Pixels are identical apart from (1) Arrange's desk header on tablet and phone, where Mobile UI's H-17 to H-19 moved the BM, arrow, copy and delete buttons behind ⋯ on touch screens (their intended change; desktop Arrange is unchanged), and (2) the known flaky 3 px sliver on the Chromium 12b chip edge.
- Build `-warnaserror` 0 warnings; tests 16 + 39 + 212 + 64 = **331 pass**.

## 2026-11-10 — session 17 (coordinator 07:26: Web track restarted; merge foundation f88f9ef, patches 13–19)
- Branches checked: `platform/foundation` f88f9ef, `main` 081d7a5, `platform/web` 002bf02, `platform/web-test` 277e9a7 (no new look bugs), `platform/mobile-ui` d34d542. Merged f88f9ef in with a merge commit; no conflicts, and my `src` is identical to the Foundation's.
- What changed that touches the portal: Home, the tabs and the Reader now show tooltips through `IPathLabels.Describe(path)`, and MainLayout fills the native menu bar only on macOS. My wording and layout are untouched. The preview gets `IPathLabels` from `AddChuvadiReader` (the `Seam` default), so the preview needed no change.
- Build `-warnaserror` 0 warnings; tests 233 + 16 + 41 + 77 = **367 pass** (up from 331 with the Foundation's new tests).
- Re-check against ce805d1 in a worktree: 63 screenshots in Chromium, Firefox and WebKit at desktop, tablet and phone sizes, covering 12a, the 12c Sangam gate, Home, the 12b account menu with its footer, Settings › Account (new in the sweep), Arrange, Redact, and the phone ⋮ sheet. The text is identical in all 63. Pixels are identical apart from the known flaky Chromium chip sliver and a 34×1 px anti-aliasing change on a toolbar button group's top edge in Chromium tablet Arrange. That one is consistent and comes from the Foundation's render patches; it's not a portal surface and you can't see it at normal size.
- Drop overlay (U-17 / D-104): in all three browsers on both zones, a PDF drag hides the contents, keeps the frame and shows the overlay, and everything is restored afterwards. An image drag, window blur and the Windows profile never set it.

## 2026-11-10 — session 18 (coordinator 20:50 and 22:45: merge foundation-pr dd59362, patches 20–24; Excel value bar in the portal)

### 1. Branches, and which branch I merged
Checked all: `platform/foundation-pr` dd59362, `platform/foundation` ec09f4f, `main` 9196b3a, `platform/web` 04cdd21, `platform/web-test` 6a6e981, `platform/mobile-ui` 5c66f1a.
`foundation-pr` has a different history (patches 12–21 squashed in #12), so merging it conflicts in 10 files. Its tree is `platform/foundation` ec09f4f **minus 34 files**: `docs/design-handoff/` (26, the handout I build from), three coordination docs, and `.github/workflows/platforms.yml` and `platform-build.yml` (this branch's CI). `src`, `tests`, `tools` and `ci` are byte-identical. So I merged **`platform/foundation` ec09f4f**: the same patches 20–24, a clean merge, and it keeps CI and the handout. After the merge, `git diff HEAD origin/platform/foundation-pr -- src` is empty. Raised with the coordinator.

### 2. Build and tests
Build `-warnaserror` 0 warnings. Tests 292 + 16 + 41 + 89 = **438 pass**, 0 fail, 3 skipped (the Foundation's own skips, SH-L1 among them).

### 3. Portal surfaces against d3a7139
63 screenshots (Chromium / Firefox / WebKit × desktop / tablet / phone; 12a, 12c, Home, 12b, Settings › Account, Arrange, Redact, phone ⋮ sheet). The text is identical in all of them. The only pixel change is the Tools rail heading in Arrange and Redact at desktop and tablet sizes, now "TOOLS" (H-20, patch 22, intended). Drop overlay: 6 of 6.

### 4. Excel in the portal (patch 24, D-161)
- Formatted cells show as the file's number formats say (1,234,567 · ($1,235) · 25.60% · 1 1/4 · 15-Mar-23), right-aligned, at all sizes.
- **Bug found**: the value bar's click listener was on in only 4 of 10 opens, the same in all three browsers. It is a render-order race in `XlsxView`. The fix is sent to the Foundation as `proposal/web-ui-xlsx-value-bar-race.patch` and measures 10 of 10 (HOOKS). The Foundation's files are reverted on this branch, so the bug is still here until the Foundation applies the diff.
- Known library item SH-L1 is visible: time-only cells show "########", and the value bar shows -0.25 for a stored 0.75.

### 5. CI on dfbca11: one Windows-only failure, not from this branch
Run 42863954875: 7 of 8 jobs pass (Linux, macOS, the trimmed launches, pack-check, the Windows app). `shared (windows-latest)` fails one test, the Foundation's `MemoryAfterCloseTests.Closing_a_heavy_document_brings_memory_back_near_where_it_was`: "live memory after close: 4 → 72 MB". It gives the same numbers on a re-run of the job. The other 437 pass there (16 + 89 + 41 + 291).
- `platform/mobile-ui`'s merge of the same patch (run 42862735037) fails on the same test with the same numbers, also Windows only.
- The Foundation's own run of ec09f4f (42805261634) passed on Windows.
- This branch differs from ec09f4f only in `docs/web-ui`, the preview tool and the `_Imports.razor` it needs; nothing the test exercises. Locally (Linux) the test passes: 438 of 438.
Raised with the coordinator for the Foundation.

## 2026-11-10 — session 19 (coordinator 23:35: read Web Test's report on WT-03 to WT-06)
- Coordinator's answers: merging `platform/foundation` rather than `foundation-pr` was right, and the branch stays as it is. The value-bar diff goes to the Foundation together with Mobile UI's H-23 (same area), and the Foundation reconciles the two. The Windows memory test is a known intermittent on 4-core Windows runners, also on main; the Foundation is fixing the cause.
- Branches checked: `platform/web-test` 6a6e981 (10 Nov), `platform/web` 04cdd21, `platform/foundation` 9c1bf87, `platform/foundation-pr` 67823ad, `platform/mobile-ui` 5c66f1a, `main` 9196b3a.
- Web Test `BUGS.md` / `RESULTS.md` at 6a6e981: **WT-03, WT-04 and WT-06 are verified fixed in three engines on `platform/web` d183ea8** (10 Nov 07:30–08:40). WT-05 was verified in 1b32ad8 and is unchanged. The WT-10 label and its Arrange addendum were verified in c38bd80 (no "Fetch" on the portal). Q-3 ("this session") is green in the regression run and in `verify_fixes.py`.
- Nothing in Web Test's documents is open against the Web portal UI. The open items, WT-17 to WT-21, are Core, Foundation or Web items.
- One note for Web Test's WT-17 re-test on patch 24: until `proposal/web-ui-xlsx-value-bar-race.patch` is applied, the Excel value bar turns on in only about 4 of 10 opens in the portal.

## 2026-11-11 — session 20 (coordinator 02:35: merge the latest Foundation, patch 25 parts 1–4; Word "left out" note)

### 1. Branches and merge
Checked all: `platform/foundation-pr` 742a5da, `platform/foundation` 382aada, `main` 159d04b, `platform/web` 04cdd21, `platform/web-test` aa25188, `platform/mobile-ui` 5c66f1a. As on 10 Nov (confirmed by the coordinator at 23:35), I merged **`platform/foundation` 382aada**: `src`, `tests`, `tools` and `ci` are identical to foundation-pr 742a5da, and the merge is clean. After the merge `src` equals foundation-pr's.

### 2. Build and tests
Build `-warnaserror` 0 warnings. Tests 305 + 16 + 41 + 91 = **453 pass**, 0 fail, 3 skipped (the Foundation's).

### 3. Portal surfaces against df9c399
63 screenshots (three browsers × desktop / tablet / phone; 12a, 12c, Home, 12b, Settings › Account, Arrange, Redact, phone ⋮ sheet): **text and pixels identical in all 63**. Drop overlay 6 of 6.

### 4. Word files: parts left out (D-168)
I made damaged copies as the tests do: a broken `word/header1.xml` in `discharge.docx`, and `landscape.docx` without its picture.
- The note shows above the page in all three browsers at all three sizes: "Part of this document is damaged and is left out: a header." / "… a picture." A sound file shows no note. There are no page errors and no sideways scroll.
- Look: LiPi Sans 13 px on a pale yellow box (fixed colours, the same in Night paper, where the Word page also stays white). On desktop it is exactly as wide as the page.
- **Found**: on tablet and phone the note is wider than the page (edge to edge on a phone). A one-rule diff is sent to the Foundation: `proposal/web-ui-docx-leftout-margins.patch` (HOOKS). The Foundation's file is reverted here.

### 5. Excel value bar
Not in yet (it goes into the Foundation's part 5); `proposal/web-ui-xlsx-value-bar-race.patch` still applies to 382aada. Measured again on this build: the bar came up in 6 of 18 opens.

## 2026-11-11 — session 21 (coordinator 06:35: merge the latest Foundation, patch 26; Excel grid with hidden sheets and Find)

### 1. Branches and merge
Checked all: `platform/foundation-pr` 07ed3ca, `platform/foundation` 37bd4a0, `main` a06697d, `platform/web` d6b86ac, `platform/web-test` aa25188, `platform/mobile-ui` 8699719. Merged **`platform/foundation` 37bd4a0** (its `src`, `tests`, `tools` and `ci` are identical to foundation-pr 07ed3ca; the merge is clean). After the merge `src` equals foundation-pr's.

### 2. Build and tests
Build `-warnaserror` 0 warnings. Tests 374 + 16 + 41 + 91 = **522 pass**, 0 fail, 6 skipped (the Foundation's).

### 3. My two diffs
- Word note margins: in exactly as sent. The note and the page share the same edges at all sizes in three browsers.
- Excel value bar: in, reconciled with H-23. First click shows the bar in 36 of 36 opens (12 per browser); Windows profile 9 of 9.

### 4. Excel grid in the portal (`layout.xlsx`; Chromium / Firefox / WebKit × desktop / tablet / phone)
- The grid is as the file holds it: hidden column C and hidden row 5 take no room (headers A B D E…, rows 1–4, 6…), column A and rows 1–2 are frozen, and merged title, tall and wrapped rows, borders, rich text, data bars, icons and the comment mark all show. The page never scrolls sideways.
- Hidden sheets: four tabs, with "Secret" and "Deep" dimmed and carrying a "hidden" pill and the title "This sheet is hidden in the workbook". Clicking or tapping one shows it ("in a hidden sheet"). On the phone the tab strip scrolls.
- Find (desktop and tablet: the left bar's Find; phone: ⋮ › Find): "hidden" → "4 found", tab badges 2 / – / 1 / 1. "7654321" (stored) and "7,654,321" (shown) each give "1 found" (D-171). "pattern" → A14 is outlined. "zzzq" → "0 found". The same in all nine cases.
- Value bar: A17 → "A17 1234567" on the first click or tap in all nine cases.
- Screenshots: `screenshots/chromium-xlsx-grid-find-hidden.png`, `screenshots/webkit-xlsx-phone-grid-hidden-find.png`.

### 5. Portal surfaces against c3e3f1c
63 screenshots: the text is identical in all of them. Pixels are identical apart from the known flaky Chromium chip sliver, and **Redact's Tools rail at desktop and tablet sizes: "Sign with certificate" is no longer greyed out** (Windows PR 15). That is live on the portal against D-27 → OPTIONS **U-18**. Drop overlay 6 of 6.

### 6. Observations passed to the Foundation (OPTIONS)
The Office Find box doesn't take the cursor (old, all platforms); Find hits in hidden rows and columns can't be seen; on the phone "4 found" wraps and far tab badges are off-screen; merged range cut at the frozen line (already declared, E-07).

## 2026-11-15/16 — session 22 (coordinator 15 Nov 23:55: D-187, U-18 (b); Find-focus diff; hidden Find matches as an option)

### 1. Branches and merge
Checked all: `platform/foundation` 20030cb (15 Nov; pinch-to-zoom, M-27 mark-under-pointer fix), `platform/foundation-pr` 89ac6b2 (11 Nov, older), `platform/foundation-lib33` 52b867c (work in progress, not for merge, D-186), `main` e578a80 (D-186, D-187), `platform/web` 21ac80d, `platform/web-test` aa25188 (unchanged), `platform/mobile-ui` a1dfb40. Merged **`platform/foundation` 20030cb** (clean); `src` equals the Foundation's. Both diffs below are written against it.

### 2. U-18 (b): `proposal/web-ui-portal-certificate-off.patch`
Nine files, +48 / −7 (HOOKS has the table). On the portal "Sign with certificate" is greyed with the D-187 sentence in the Reader's Protect rail, Redact's Tools rail, Ctrl K and the phone's Protect strip. With a mouse it is disabled and the sentence is its tooltip. On a touch screen it stays greyed but answers a tap, and the card shows the sentence in place of its fields. Proved in Chromium, Firefox and WebKit at desktop, tablet and phone sizes: 9 of 9 as decided.
- Rail word: "off". "desktop app" and "desktop" run past the rail's edge (measured: "desktop" by 4 px in all three browsers); "off" ends where the shortcut letters end.
- Windows profile, with and without the patch (Protect rail, Sign card, Redact rail × 3 browsers): 8 of 9 pixel-identical. The ninth (Chromium, rail shot) differs in an 82 × 5 px strip on the Ctrl K pill's bottom edge, which the patch doesn't touch and which is identical in the other two Chromium shots of the same top bar. On Windows the button is enabled and the full card shows, as before.
- Portal sweep (63 screenshots against the merged tree without the patches): text identical in all 63; the only pixel change is the Redact rail's button at desktop and tablet sizes, greyed again (intended).

### 3. Find focus: `proposal/web-ui-office-find-focus.patch`
Two files, +12. The Find box of the Word, Excel, Markdown and text viewers takes the cursor when it opens. Proved by typing without clicking the box: "4 found" in `layout.xlsx` and "1 found" in `discharge.docx`, from the left bar's Find (desktop, tablet), from ⋮ › Find (phone) and on the Windows profile, in all three browsers. Not provable here: a real iPhone raising its keyboard (HOOKS says why and what to check).

### 4. Found on the way
**Ctrl F does nothing on Office files** (old, every platform): the key handler is set up only with a PDF's desk. I tried routing `OpenFind` to the viewers' Find; no effect, so it is left out of the patch and written up in OPTIONS for the Foundation.

### 5. U-19 (option, not a diff)
How a person sees Find matches that sit in hidden rows and columns: three options in OPTIONS, recommending a line under the Find box that names them with their cell addresses.

### 6. Build and tests
- Merged tree as pushed (the Foundation's files untouched): build `-warnaserror` 0 warnings.
- With both patches applied: build `-warnaserror` 0 warnings; tests 374 + 16 + 41 + 97 = **528 pass**, 0 fail, 6 skipped (the Foundation's). Each patch applies alone and in either order.

## 2026-11-16 — session 23 (coordinator 00:15 and 00:40: merge patch 27; rail word; U-19 and Ctrl F answers)

### 1. Branches and merge
Checked all: `platform/foundation-pr` 57a63c5, `platform/foundation` 7fd806f, `main` e578a80, `platform/web` 4803bfa, `platform/web-test` aa25188 (unchanged), `platform/mobile-ui` 5a49864. Merged **`platform/foundation` 7fd806f** (`src`, `tests`, `tools`, `ci` and `global.json` identical to foundation-pr 57a63c5; foundation-pr itself conflicts, as before). Session 22 already had patch 27's code (pinch, M-27 mark placement); new here are `global.json`, the workflows that read it, and one line in the solution file. No app code changed.

### 2. Strict `global.json` (D-178, D-186)
The SDK here is 10.0.403. The first build failed on every project with `MSB4242` ("Workload version 10.0.403 … was not found"): the file pins the workload set as well. Cure, as the Foundation's log says: `dotnet workload update` once in the repo folder (4 s). After that, `dotnet workload --info` reports 10.0.403.

### 3. Build, tests, portal
Build `-warnaserror` 0 warnings. Tests 374 + 16 + 41 + 97 = **528 pass**, 0 fail, 6 skipped. Portal sweep against session 22's clean screenshots: text identical in all 63; pixels identical apart from the known flaky Chromium chip sliver. Drop overlay 6 of 6.

### 4. Rail word for U-18: "soon"
Coordinator: use what other unavailable rail items on the portal use. I listed every greyed rail button with a reason on the portal (Reader Read / Mark / Protect, Arrange, Redact, an Excel file): all are `disabled` with the word "soon" (Highlight, Note, Fill form, Print, Convert to PDF), the same as on Windows. `proposal/web-ui-portal-certificate-off.patch` is regenerated without the word parameter (now +39 / −6, nine files). Re-proved: 12 of 12 cases as decided; "soon" ends at 1204 of 1218 in three browsers. With both patches applied over 7fd806f: build 0 warnings, 528 tests pass; each applies alone and together.

### 5. Answers recorded
D-188: U-19 (a) now, (b) later. Ctrl F on Office files: a Foundation task. Both marked in OPTIONS.

## 2026-11-16 — session 24 (coordinator 02:45: merge patch 28 and confirm its four changes in the portal)

### 1. Branches and merge
Checked all: `platform/foundation-pr` 87f95c0 (patch 28), `platform/foundation` 7354215 (**two commits past patch 28**: the encoding picker's Core side, and the Excel title bar's sheet arrows), `main` f361e03, `platform/web` eab426b, `platform/web-test` 7f0b5c1, `platform/mobile-ui` cbdef77. The coordinator asked for 87f95c0, so I merged **754d1e2**, the commit on `platform/foundation` with the same `src`, `tests`, `tools`, `ci` and `global.json` as foundation-pr 87f95c0, and left the two later commits for their own patch. Clean merge; `src` equals foundation-pr's.

### 2. Build and tests
Build `-warnaserror` 0 warnings. Tests 382 + 16 + 41 + 100 = **539 pass**, 0 fail, 6 skipped (the Foundation's).

### 3. The four changes, in the portal, Chromium / Firefox / WebKit
1. **Sign with certificate greyed with its reason (D-187)**: 12 of 12 cases as decided (portal desktop: disabled, tooltip with the sentence; tablet and phone: greyed, answers a tap, card shows the sentence with no fields; Windows profile: enabled, full card). **One thing off: the rail word is "off".** Patch 28 took the first version of my diff, twenty minutes before the updated one. Follow-up diff: `proposal/web-ui-portal-certificate-rail-word.patch` (HOOKS).
2. **Find box takes the cursor in Excel and Word**: in exactly as sent. 54 of 54 cases.
3. **Hidden Find matches named above the sheet (D-188, U-19 a)**: the line appears in 9 of 9 cases with the right words ("2 matches are in hidden cells: A5 (hidden row), C6 (hidden column)"), and not before a search, for a visible-only match, on the hidden sheet, or after clearing. **But the Find box covers it**: 10% of the sentence at 1280 px, about 20% on a tablet, 43–48% on a phone. Options in OPTIONS U-20, with a measured diff ready for the one I recommend (the line under the sheet: 0% covered at every size).
4. **Ctrl F opens the viewers' Find**: on Excel and Word, portal and Windows profiles, three browsers: the box opens and has the cursor (part of the 54).

### 4. Portal surfaces against session 22's clean screenshots
63 screenshots: text identical in all. Pixels: the Redact rail's "Sign with certificate" at desktop and tablet sizes (greyed, intended) and the known flaky Chromium chip sliver. Drop overlay 6 of 6.

### 5. The two follow-up diffs
Each applies to 754d1e2 alone and together. With the rail-word one applied: build 0 warnings, 539 tests pass.

## 2026-11-16 — session 25 (coordinator 14:40: merge patch 29; the ask-before-closing card and the Excel resize in the portal)

### 1. Branches and merge
Checked all: `platform/foundation-pr` 71754e1, `platform/foundation` 7c0b4bc, `main` 33ca3b8 (D-190 to D-192), `platform/web` a0a2f7c, `platform/web-test` 4ac4521, `platform/mobile-ui` ca152c4. `platform/foundation` 7c0b4bc has the same `src`, `tests`, `tools`, `ci` and `global.json` as foundation-pr 71754e1; merged it (clean). `src` equals foundation-pr's.

### 2. Build and tests
Build `-warnaserror` 0 warnings. Tests 434 + 16 + 41 + 102 = **593 pass**, 0 fail, 6 skipped (the Foundation's).

### 3. The ask-before-closing card (D-190)
Three browsers × portal desktop, tablet, phone and the Windows profile, each case on its own copy of a PDF with one rectangle mark placed: wording, button order, focus, Enter, Esc, Tab, Discard, Cancel, a read-only file, and the scrim. Closing the tab: the × on desktop and Windows, Document ▾ › Close on the tablet (12d), the tab list's Close on the phone. Results in OPTIONS. Everything is as D-190 says except: Tab leaves the card (diff sent), the title's words differ from the ones D-190 quotes (for the coordinator), and "Save as…" wraps on the phone.

### 4. Excel resize (D-190)
The same 12 cases on copies of `layout.xlsx`: all pass (OPTIONS has the numbers).

### 5. Diffs for the Foundation, all against 7c0b4bc
- New: `proposal/web-ui-close-card-keeps-focus.patch`.
- Regenerated: `proposal/web-ui-xlsx-hidden-matches-under-sheet.patch` (D-192); the 754d1e2 version no longer applied.
- Unchanged, still applies: `proposal/web-ui-portal-certificate-rail-word.patch`.
With all three applied together: build 0 warnings, 593 tests pass; the hidden-matches line is 0% covered at every size and the rail word is "soon" in three browsers. Each applies alone.

### 6. Portal surfaces against patch 28's screenshots
63 screenshots: text identical in all. Pixels differ only in Home's greeting ("Good evening" at 21:34, "Good morning" at 09:38 on the container's clock). Drop overlay 6 of 6.

## 2026-11-16 — session 26 (coordinator 21:35: merge patch 30 and confirm it in the portal)

### 1. Branches and merge
Checked all: `platform/foundation-pr` 4b704c8, `platform/foundation` 6d80aa3, `main` 1c482d4, `platform/web` 3f80768, `platform/web-test` 9e4cc6a, `platform/mobile-ui` ae6ae6d. `platform/foundation` 6d80aa3 has the same `src`, `tests`, `tools`, `ci` and `global.json` as foundation-pr 4b704c8; merged it (clean). `src` equals foundation-pr's.

### 2. Build and tests
Build `-warnaserror` 0 warnings. Tests 438 + 16 + 41 + 102 = **597 pass**, 0 fail, 6 skipped (the Foundation's).

### 3. Patch 30 in the portal, Chromium / Firefox / WebKit
1. **Hidden-matches line under the sheet (D-192)**: in, placed by hand by the Foundation. 0% covered by the Find box at four sizes; right words in 9 of 9 cases; not shown before a search, for a visible-only match, on the hidden sheet, or after clearing.
2. **Rail word "soon"**: in exactly as sent. 12 of 12 certificate cases as D-187 says; the word fits the rail.
3. **Find stays on the match's page (Mobile UI H-26)**: the Foundation's `foot.pdf` (the word 91% down each of four pages), Find "footmark", six steps, on portal desktop, tablet, phone and the Windows profile: 72 steps, the match on screen and on its own page every time (pages snap, `y mandatory`, on all four).
4. **A pinch in Mark leaves no mark (Mobile UI H-25)**: tablet and phone profiles. Two touch pointers sent by script in all three browsers, and real two-finger touches (CDP) in Chromium: no shape and no text with Rectangle or with Text. Control: one finger still drags a rectangle (0 → 1).

### 4. Portal surfaces against patch 29's screenshots
63 screenshots: text identical in all; pixels identical with Home's date line and greeting masked (they follow the clock). Drop overlay 6 of 6.

### 5. Still with the Foundation
`proposal/web-ui-close-card-keeps-focus.patch` is not in patch 30 and still applies cleanly to 6d80aa3.

### 6. View on the card's Save on the portal
Three lines in OPTIONS: Save should download as Ctrl S does (D-03), not stay as it is.

## 2026-11-16 — session 27 (coordinator 22:50: merge patch 31 and the encoding picker Ui; check the picker in the portal)

### 1. Last time's CI
Run on f685f8c: all nine jobs green (the two macOS jobs ran after I reported).

### 2. Branches and merge
Checked all: `platform/foundation-pr` b895750, `platform/foundation` 9bef505, `main` f88a6f6 (D-194 to D-196), `platform/web` 21665a3, `platform/web-test` 9e4cc6a, `platform/mobile-ui` 1720924.
This time no commit on `platform/foundation` has foundation-pr's code: the encoding picker Ui (f222811, PR 23) went into Reader main and was merged from there into foundation-pr. foundation-pr itself conflicts with this branch in 39 paths (its squashed history). So: merged `platform/foundation` 9bef505 (clean), then cherry-picked f222811. That stopped on one conflict (`Reader.razor`, patch 31 and the picker next to each other), which the Foundation had already resolved in b895750, so I took the Foundation's resolved files (`src`, `tests`, `ci`, `global.json`, `tools/PixelProof`) from b895750 as they are. Result: those are **byte-identical to foundation-pr b895750**; this branch still differs only by the design handoff, the coordination docs and the CI workflows it keeps.

### 3. Build and tests
Build `-warnaserror` 0 warnings. Tests 438 + 16 + 41 + 102 = **597 pass**, 0 fail, 6 skipped (the Foundation's).

### 4. The encoding picker in the portal
Three browsers × four profiles on copies of a Windows-1252 text file, plus the five-file detection check. Results and four points in OPTIONS. One diff: `proposal/web-ui-encoding-rows-finger-size.patch`.

### 5. My keep-focus diff
In patch 31 (6f7790e). Re-checked: Tab and Shift Tab cycle inside the card and Esc cancels, three browsers, portal and Windows profiles.

### 6. Portal surfaces against patch 30's screenshots
63 screenshots: text identical; pixels identical apart from the known flaky Chromium chip sliver (Home's date and greeting masked). Drop overlay 6 of 6.

## 2026-11-18 — session 28 (coordinator 17 Nov 23:58: merge patch 32; check the close questions and Find in the portal)

### 1. Last time's CI
Run on b5cd853: all nine jobs green.

### 2. Branches and merge
Checked all: `platform/foundation-pr` 149f4fc, `platform/foundation` c80f76a, `main` 73d3573, `platform/web` 95c44b0, `platform/web-test` f16176b, `platform/mobile-ui` 9e3f987.
`platform/foundation` c80f76a has foundation-pr's code exactly (`src`, `tests`, `tools`, `ci`, `global.json`), so I merged it. The merge was clean and the code is **byte-identical to foundation-pr 149f4fc**.

### 3. Build and tests
Build `-warnaserror` 0 warnings. Tests 446 + 16 + 41 + 103 = **606 pass**, 0 fail, 6 skipped (the Foundation's).

### 4. My preview, so the close questions can be tested
In `tools/ChuvadiReader.WebUi.Preview` (mine, not shared code): Sign out asks `IUnsavedWork` first, as the portal will. `PREVIEW_SAVE_DIR` lets Save as… and Save session… write a file. Two new pages: `/_preview/arrange` (fills a desk) and `/_preview/close-app` (stands in for a window close on the Windows profile). My first version of `close-app` navigated again after the answer, which asked a second time; I fixed it to leave the answer in a page variable, and re-ran that case in three browsers.

### 5. Patch 32 in the portal
`p32.py`: marks, bookmarks, redaction areas, Arrange, Arrange and marks together, and Find over `tools/PixelProof/fixtures/top.pdf`. Three browsers × four profiles, every case passing; details and two wording points in OPTIONS. One look problem on the phone (two long labels on two lines) → `proposal/web-ui-close-card-phone-labels.patch`, measured before and after at 360 and 390 px.

### 6. Portal surfaces against patch 31's screenshots
63 screenshots. Text identical apart from the status bar's clock; pixels the same apart from that clock and the known flaky Chromium chip sliver. Drop overlay 6 of 6, no console errors.

### 7. Web Test (f16176b)
Nothing against the Web portal UI. My patch 31 point 4 (encoding choice after reload) is proved on the real portal.

## 2026-11-18 — session 29 (coordinator 01:35: merge patch 33; check its wording in the portal)

### 1. Last time's CI
Run on 5fa28ec: all nine jobs green. The two diffs from sessions 27 and 28 were routed to the Foundation by the coordinator (HOOKS updated).

### 2. Branches and merge
Checked all: `platform/foundation-pr` 9e00fdf, `platform/foundation` e7ba750, `main` eed82d8 (the coordinator says b193ab0; not fetched yet here), `platform/web` 95c44b0, `platform/web-test` f16176b, `platform/mobile-ui` df420b5.
`platform/foundation` e7ba750 has foundation-pr's code exactly, so I merged it. Clean; **byte-identical to foundation-pr 9e00fdf**.

### 3. Build and tests
Build `-warnaserror` 0 warnings. Tests 448 + 16 + 41 + 103 = **608 pass**, 0 fail, 6 skipped (the Foundation's).

### 4. Patch 33 in the portal
`p33.py` (test files in the scratchpad):
- the page-operation question with a plain, a bookmarked and a layered file, and two files at once;
- Redaction held in Protect, the R key, Ctrl K, the redact page and Arrange;
- the signature banner and card, with a signed copy made by the app's own signing service;
- the Excel line, with a sheet that has one conditional-colour rule.

Three browsers × four profiles, all as designed; four points in OPTIONS. One gap on touch (a tap on held Redaction says nothing) → `proposal/web-ui-held-redaction-reason-on-tap.patch`, measured before and after.

### 5. Portal surfaces against patch 32's screenshots
63 screenshots. Text identical apart from the clock and, on purpose, the redact page ("Upload…" → "Back to the document"; status "Redaction comes back with the next update."). Pixels the same elsewhere apart from the known Chromium chip sliver. Drop overlay 6 of 6, no console errors.

## 2026-11-18 — session 30 (coordinator 21:30: merge patch 34; check my two diffs and "Keep what you arranged?" in the portal)

### 1. Last time's CI
Run on f177358: all nine jobs green.

### 2. Branches and merge
Checked all: `platform/foundation-pr` 5e63202, `platform/foundation` e2fb8c1 (parse-process bench work after patch 34), `main` e8cf326, `platform/web` b8f004c, `platform/web-test` 5c64d20, `platform/mobile-ui` fd5206c.
`platform/foundation` badecc0 ("Build log 63: patch 34") has foundation-pr's code exactly, so I merged it. Clean; **byte-identical to foundation-pr 5e63202**. Both my diffs are in as sent (`git apply -R --check` succeeds). My held-Redaction diff no longer applies: the Foundation fixed that more widely (AT-30).

### 3. Build and tests
Build `-warnaserror` 0 warnings. Tests 449 + 16 + 41 + 103 = **609 pass**, 0 fail, 6 skipped (the Foundation's).

### 4. Checks
- `p34.py`: the Arrange card on Sign out (portal) and on window close (Windows) — wording, keyboard, Esc, Save (kept file written), the next start (desks back, not asked again), two desks, Discard (kept file gone). The preview's data folder was pointed at a scratch folder (`XDG_CONFIG_HOME`) so the kept file could be watched.
- `enc44.py`: encoding rows 44 px on touch, 34 px with a mouse.
- `wrap.py`: phone close-card labels.
- `p33tap2.py`, `p34d.py`: held tools by tap and click.

Three browsers × four profiles, all as designed. One finding: on the portal, Save in this card keeps the desks in the session's data folder, which Sign out deletes → OPTIONS, with options; recommendation (b).

### 5. Portal surfaces against patch 33's screenshots
63 screenshots: pixel-identical (clock masked). Drop overlay 6 of 6, no console errors.

## 2026-11-24 — session 31 (coordinator 01:45: D-206, write the exact diff for the portal Arrange card)

### 1. Branches
Checked all: `platform/foundation-pr` 5e63202 (unchanged), `platform/foundation` e2fb8c1, `main` 4ab431e (D-206 to D-209), `platform/web` 744be4f, `platform/web-test` 36bf031, `platform/mobile-ui` 135eb21. Last CI on 13d94e9: all nine jobs green.

### 2. The diff
`proposal/web-ui-portal-arrange-signout-download.patch` against 5e63202. Details and measurements in HOOKS. Web's Sign out already waits for the connection's downloads, so I expect no new host code.

### 3. Proof
- `d206.py` (in `/home/claude/wk`): three browsers × four profiles, run with the diff and again without it.
- The portal changes as intended. The Windows profile gives identical results, and its card screenshots are pixel-identical apart from the clock.
- `so.py`: Cancel keeps you signed in; Save session… signs out.
- Tests: 614 pass with the diff (5 new). One Reader test failed once in the first full run; it passed in three reruns.
- `src` is back to 5e63202 on this branch.

## 2026-11-24 — session 32 (coordinator 02:05: D-215 wording)
Branches checked: `platform/foundation-pr` 5e63202, `platform/foundation` e2fb8c1, `main` 2320437, `platform/web` 744be4f, `platform/web-test` e186d3a, `platform/mobile-ui` 135eb21.
- Wrote `proposal/web-ui-d215-wording.patch`: "language" in the page-operation question, and "Read this file as…" for the encoding command and the card's radio group, plus the tests and proofs that name them.
- Checked with `d215.py` (in `/home/claude/wk`): three browsers × four profiles, 12 of 12. Tests: 609 pass.
- It applies together with the D-206 diff. `src` is back to 5e63202.

## 2026-11-30 — session 33 (coordinator: patch 35 merged into Reader main 4ffd755 with D-223; finish the D-206 card for WT-30)
- **Branches:** `platform/foundation-pr` 5e63202 (not moved), `platform/foundation` de1322f, `main` 3e26cd7, `platform/web` a70d694 (D-206 host side ready), `platform/web-test` 258e96e (WT-30 waits for the card), `platform/mobile-ui` 135eb21, and Reader main 4ffd755 (fetched read-only).
- **Merge:** `platform/foundation` de1322f has exactly Reader main 4ffd755's code (`src`, `tests`, `ci`, `global.json`, `tools/PixelProof` identical), so I merged it. It was clean. D-215 is in; D-206 is not.
- **D-206 on this branch:** at the coordinator's request, the card is applied here as written (it applies to patch 35 unchanged). This is the one place `src` here differs from the Foundation, together with the fix below; both are flagged in HOOKS for the Foundation to take.
- **Arrange's Session… menu was under its own click-catcher:** one CSS line (`proposal/web-ui-arrange-session-menu-above-scrim.patch`), applied here too, because WT-30's re-test opens the session file in Arrange.
- **Preview:** with `PREVIEW_SAVE_DIR`, Open session… opens the newest saved session file.
- **Proof:**
  - `d206.py`: three browsers × four profiles; the Windows profile is as D-203.
  - `rt.py`: Save session… at Sign out, a new start, Open session…, the desk is back; three browsers, desktop and tablet.
  - Build 0 warnings. Tests 489 + 16 + 46 + 103 = 654 pass.

## 2026-12-01 — session 34 (coordinator 00:05: D-227, the phone's Arrange gets "Open session…")
- **Branches:** `platform/foundation-pr` 5e63202, `platform/foundation` de1322f, `main` b979ccf (D-227), `platform/web` 0957a50, `platform/web-test` 258e96e, `platform/mobile-ui` 6e1d634.
- **Change:** `proposal/web-ui-phone-arrange-open-session.patch`, applied here as asked. It registers the command on the phone layout only and adds a ⋮ row in Arrange.
- **Proof:** `d227.py` (in `/home/claude/wk`), three browsers. The phone round trip works. Tablet, desktop and Windows are unchanged.
- **Tests:** 654 pass.
- **For the Foundation, three diffs on this branch:** the D-206 card, the Session… menu z-index fix (the same fix as the Windows chat's AR51), and this one.

## 2026-12-01 — session 35 (coordinator 08:25: patch 36 merged at Reader main 666d28f; take it, run CI, push the build log)
- **Branches:** `platform/foundation-pr36` 13c25c3, `platform/foundation-pr` 5e63202, `platform/foundation` 5c4e7bd, `main` 735dd65, `platform/web` 1e25475, `platform/web-test` 9341037, `platform/mobile-ui` 6e1d634, Reader main 666d28f (fetched read-only).
- **Merge:** `platform/foundation` 5c4e7bd has exactly Reader main 666d28f's code, the same as `platform/foundation-pr36` 13c25c3, so I merged it. It was clean. The shared code (`src`, `tests`, `ci`, `global.json`, `tools/PixelProof`) is **byte-identical to 666d28f**.
- **My three diffs are in patch 36 as sent:** the D-206 Sign out card, the Session… menu z-index fix, and D-227's "Open session…" on the phone. This branch's `src` no longer differs from the Foundation's.
- **Build and tests:** `-warnaserror` 0 warnings. Tests 491 + 16 + 51 + 103 = **661 pass**, 0 fail, 10 skipped (the Foundation's; 4 more skipped tests came with patch 36).
- **Smoke check on patch 36** (`d227.py`, Chromium / Firefox / WebKit):
  - On the phone, Save session… at Sign out works, and ⋮ › Open session… (44 px) brings the desk back.
  - There's no Arrange row outside Arrange.
  - Tablet, desktop and Windows are as before: Ctrl K lists the same two session entries, and the Session… menu is on the side bar.
- **For Web Test:** re-test WT-30 on this head.

## 2026-12-01 — session 36 (coordinator 11:25: patch 37 merged at Reader main e2c5f7d; take it, run CI, push the build log)
- **Branches:** `platform/foundation-pr37` 5266b15, `platform/foundation` 6f1db22 (newer work after patch 37, not merged here), `main` 376530b, `platform/web` 6a2e6e7, `platform/web-test` 23a0e99, `platform/mobile-ui` f4f6ad6, Reader main e2c5f7d (fetched read-only).
- **Merge:** `platform/foundation` b9208a6 ("Patch 37: WT-34 and D-230") has exactly Reader main e2c5f7d's code, the same as `platform/foundation-pr37` 5266b15, so I merged that commit, not the branch head. It was clean. The shared code is **byte-identical to e2c5f7d**.
- **What patch 37 changes:** Core, Platform and Hosting only (`ISessionSources`); no shared Ui file. The portal's own `ISessionSources` (paths never trusted) is Web's.
- **Build and tests:** `-warnaserror` 0 warnings. Tests 497 + 16 + 51 + 103 = **667 pass**, 0 fail, 10 skipped (the Foundation's).
- **Smoke check** (`d227.py`, Chromium / Firefox / WebKit): my preview uses the default, which trusts paths, as desktop does. Save session… at Sign out, then Open session… brings the desk back ("1 source(s) restored"), and desktop's Ctrl K is as before. The portal's no-paths behaviour can only be proved on the real portal (Web Test, WT-34).

## 2026-12-03 — session 37 (coordinator 03:00: patch 38, engine step 1, merged at Reader main 6ca4c94; take it, confirm the portal UI is unchanged)
- **Branches:** `platform/foundation-pr38` e5aa4cd, `platform/foundation-pr39` c3c707c, `platform/foundation` 56c607d (engine step 2 under way, not merged here), `main` 99cb917, `platform/web` 4219487, `platform/web-test` 730c199, `platform/mobile-ui` fc468cd, Reader main 6ca4c94 (fetched read-only).
- **Merge:** no `platform/foundation` commit has exactly 6ca4c94's code, so I merged `platform/foundation-pr38` e5aa4cd (6ca4c94's second parent, same code). It builds on Reader main e2c5f7d, whose code this branch had through another history, so git reported 18 add/add conflicts. I resolved them by taking patch 38's files as they are for `src`, `tests`, `ci`, `global.json`, `tools/PixelProof`, `tools/StartupProbe`, `docs/foundation` and the solution file. Then I put my preview's line back into the solution. Result: shared code **byte-identical to Reader main 6ca4c94**. No deletions of this branch's own folders (`.github`, `docs/design-handoff`, `docs/web-ui`, my preview).
- **Build and tests:** `-warnaserror` 0 warnings. Tests 504 + 16 + 51 + 111 = **682 pass**, 10 skipped (the Foundation's).
  - One Hosting test, `SingleInstanceTests.The_background_claim_gives_the_same_answer`, failed in 2 of 5 runs here. It expected HandedOver and got Standalone. Neither it nor the single-instance code changed in patch 38, so it looks timing-sensitive under load; noted for the Foundation.
- **Portal UI unchanged:** I swept 63 screens on patch 37 (a worktree at b8ae499) and on patch 38, in three browsers at portal desktop, tablet and phone.
  - Text: identical (clock ignored).
  - Pixels: identical apart from the known flaky Chromium chip sliver.
  - Drop overlay: 6 of 6, no console errors.
- **Note:** neither my preview nor `platform/web` (4219487) registers an engine host, so on the portal PDFs are still read in-process (`NoParseEngineHost`). Whether the portal runs the engine is Web's and the Foundation's to say.
- **Overnight, my own list:**
  - Re-checked my patch 26 phone Excel observations on patch 38.
  - New finding: the phone's Excel footer runs off the screen whenever a held-feature note shows (since D-200). Diff `proposal/web-ui-phone-excel-footer-fits.patch` written and measured; not applied, it's in OPTIONS for Arun (N-1).
  - Also logged N-2: the portal doesn't use the engine yet.
- **Check-ins:** a scheduled check-in every 90 minutes overnight looks for new pushes.
- **CI on 2dca343 (patch 38):** first run, eight of nine jobs green. The ninth, windows-latest, failed once in the Foundation's engine crash test (empty stderr). I re-ran that job and it passed: **all nine green**. Logged as flaky for the Foundation, alongside similar one-offs in its own CI.
- **Check-in 1 (04:50 IST):** Reader main still 6ca4c94; no new patch to merge. Moved since: `platform/foundation` 9cb3719, `platform/foundation-pr39` fff471a, `platform/foundation-pr40` (new), `platform/web` 1492a5b, `platform/web-test` b33becd, `platform/mobile-ui` 4a14a32.
  - Web Test's newest report has two Web portal UI items: WT-35 (desktop-only settings on the portal) and WT-36 (settings lost at sign-out). For WT-35 I wrote and proved the diff for the lean, (a): `proposal/web-ui-wt35-portal-hides-desktop-settings.patch`. The Windows profile is identical in three browsers. Not applied; see OPTIONS N-4.
- **Check-in 2 (06:40 IST):** Reader main still 6ca4c94; no new patch to merge. Moved since: `platform/foundation` 9bcede5, `platform/foundation-pr41` (new), `platform/web` 1c00a32 (W-2, the "Your documents were closed" page), `platform/web-test` d5d0a8e, `platform/mobile-ui` 010aac7, `main` 1c06741.
  - I corrected my N-2: the portal already runs a worker per person, so the engine on the portal is low priority. Logged N-5, one wording point on Web's new page.

## 2026-12-03 — session 38 (coordinator 07:40: D-239, WT-35 (a); hand the diff to the Foundation for patch 42)
- **Branches:** `platform/foundation` 9bcede5, `platform/foundation-pr41` 6d18bce, `platform/web` 6efdff6, `platform/web-test` d5d0a8e, `platform/mobile-ui` 010aac7. Reader main still 6ca4c94.
- **Hand-over check:** the WT-35 diff applies cleanly to `platform/foundation` 9bcede5 and to `platform/foundation-pr41`. On 9bcede5 with the diff: build 0 warnings, tests 770 pass, 10 skipped. The diff is unchanged.
- **Next:** re-check with `wt35.py` when patch 42 is out.
- **Check-in 3 (08:15 IST):** Reader main still 6ca4c94; patch 42 is being built on `platform/foundation` (0ed2fe5, pieces 1–4), not merged yet. `platform/web` 6efdff6 took N-5's words ("Chuvadi's reader stopped for you"); Web Test (f6f6bcd) checked them and moved its sign-off.
  - **Early check of WT-35 in patch 42:** piece 1 (b9c367e) carries my diff exactly (`git apply -R --check` succeeds). I ran `wt35.py` on `platform/foundation` 0ed2fe5 in three browsers × four profiles. All ten Settings pages match what I proved, apart from the date (clock) and piece 4's own new hint under "Name new files" ("Each tool says what it did: -edited, -stamped, …"), which isn't WT-35's. No console errors. I'll re-run once patch 42 is merged.
- **Check-in 4, the last overnight (09:50 IST):** Reader main still 6ca4c94; patch 42 isn't merged. `platform/foundation-pr42` is now out for review (it carries WT-35), `platform/foundation` is at 98e87de, `platform/mobile-ui` at 94c4862 and `main` at a9d0639. Web (6efdff6) and Web Test (f6f6bcd) haven't moved; nothing new for the portal UI. No more check-ins scheduled; when patch 42 is merged I'll take it, re-run `wt35.py` and the portal sweep.

## 2026-12-04 — session 39 (coordinator 02:27: patches 39–42 merged into Reader main c3d8452, D-241 to D-244; take main, build, check, log)
- **Branches:** Reader main c3d8452 (fetched read-only), `platform/foundation` 33e57c6, `platform/foundation-pr43` (new), `platform/web` 6efdff6, `platform/web-test` f6f6bcd, `platform/mobile-ui` b17895d, `main` 9f5c31f.
- **Merge:** `platform/foundation` 98e87de ("PR text for patch 42") has exactly c3d8452's code, so I merged it. As with patch 38, the two histories split, giving 11 conflicts. I took the Foundation's files as they are for `src`, `tests`, `ci`, `global.json`, `tools/PixelProof`, `tools/StartupProbe`, `docs/foundation` and the solution file, and kept my preview in the solution. Shared code is **byte-identical to Reader main c3d8452**; this branch's own folders (`.github`, `docs/design-handoff`, `docs/web-ui`, my preview) are untouched.
- **Build and tests:** `-warnaserror` 0 warnings. Tests 537 + 16 + 56 + 170 = **779 pass**, 0 fail, 10 skipped (the Foundation's).
- **Checks** (Chromium, Firefox, WebKit):
  - **D-239 / WT-35:** all ten Settings pages on four profiles match my overnight early check (dates aside), and the Windows profile is as before.
  - **Portal sweep against patch 38:** 63 screens, no text differences (clock aside). Pixels differ only on the nine Settings screens (D-239's leaner list and Account page, as designed) and the known Chromium chip sliver.
  - **Drop overlay:** 6 of 6, no console errors.
  - **Sessions:** on the phone, Save session… at Sign out and ⋮ › Open session… (44 px) restore the desk. Desktop's Ctrl K is as before.
- **Still open, N-1:** the phone's Excel footer still runs off the screen whenever a held-feature note shows (360, 390 and 412 px; tablet and desktop fit). My diff still applies and waits for Arun.
- **Note:** my preview registers no engine, so engine steps 2 and 3 are seen here only as unchanged screens. The portal's engine use is Web's (N-2).
- **For Web Test:** re-test on this head once Web takes c3d8452.
- **CI on 27c6706:** seven of nine jobs green. Ubuntu and Windows failed in the Foundation's Hosting tests; I re-ran both, and Ubuntu passed. Windows fails again, and the Foundation's own CI shows the same Windows failures on c3272d1 (the same code as Reader main) and on every patch 43 piece:
  - **`EngineJobTests.The_apps_state_crosses_to_a_job_and_what_it_adds_comes_back` fails on Windows every time** (line 111). The cause looks like a path mismatch. `NewFileLock.Merge` (line 79) stores the job's keys as given, but `MadeHere` (line 201) looks up `Path.GetFullPath(path)`. On Windows the test's `/x/copy.pdf` becomes `D:\x\copy.pdf`, so the lookup misses. On Linux they're the same. In the app the keys come from `JobState.Capture`, which may already hold full paths, so this may be a test-only problem. Either way it's the Foundation's: normalise keys in `Merge`, or use a full path in the test.
  - **Flaky, as before:** `SingleInstanceTests` (2 tests) and `EngineClientTests.A_crash_ends_only_the_engine…`.
  - No Web UI file is involved.

## 2026-12-04 — session 40 (coordinator 03:23: patch 43 merged into Reader main 38c40fe, D-246; take it in place of c3d8452)
- **Branches:** Reader main 38c40fe (fetched read-only), `platform/foundation` d60586f, `platform/web` 544264e, `platform/web-test` 279c9e8, `platform/mobile-ui` d7a7df2, `main` 2ffcbcc.
- **Merge:** `platform/foundation` d60586f ("PR text for patch 43") has exactly 38c40fe's code; the merge was clean. Shared code is **byte-identical to Reader main 38c40fe**.
- **Build and tests:** `-warnaserror` 0 warnings. Tests 538 + 16 + 56 + 178 = **788 pass**, 0 fail, 10 skipped (the Foundation's).
- **CI on c46e740:** 8 of 9 green. Windows fails only on the Foundation's `EngineJobTests.The_apps_state_crosses_to_a_job…`, the path-key mismatch logged in session 39. It's still in patch 43, and the Foundation's own CI fails the same way. No Web UI file is involved.
- **My preview now serves page images** (`/_chvd/pages/…png`, the same endpoint the Foundation's preview has and Web's `FileEndpoints` serves on the portal). Since D-226 thumbnails are raster images there, and my preview answered 404, so Arrange showed "?" cards. Only my tool was affected; the portal serves them.
- **Checks** (Chromium, Firefox, WebKit):
  - **Portal sweep against c3d8452:** 63 screens, text and pixels the same apart from the known Chromium chip sliver.
  - **AT-50:** Arrange's desk menu (⋯) is a bottom sheet on phone and tablet, rows 44 px, in all three browsers. Desktop keeps its drop-down menu. Thumbnails draw.
  - **Drop overlay:** 6 of 6, no console errors.
  - **Sessions:** Save session… at Sign out and the phone's ⋮ › Open session… restore the desk.
- **Small, for the Foundation (old, not new):** Arrange's desk menu asks for an icon named `hash` (page numbers, `Bench.razor:286`, since 839d39d). The icon set has none, so the row has no icon and the log says "LipiIcon: unknown icon name 'hash'".
- **Still open:** N-1 (phone Excel footer); my diff still applies.

## 2026-12-13 — session 41 (after the pause; coordinator 23:10 and 23:20: carry on, and D-247's footer text)
- **New cloud environment:** the old one was replaced, and the .NET SDK, Playwright and my scratch test scripts went with it. I set up .NET 10.0.403 again (`/home/claude/.dotnet`) and Playwright in `/home/claude/pw`. From now on, test scripts live in the repo (`tools/ChuvadiReader.WebUi.Preview/test/`), starting with `settings_footer.py`.
- **Branches:** Reader main 38c40fe (unchanged since 4 Dec), `platform/foundation` b4a6b30, `platform/web` 80948c0, `platform/web-test` 279c9e8, `platform/mobile-ui` 55f656e, `main` aafd696 (D-247). This branch's shared code is still **identical to 38c40fe**; nothing to merge.
- **CI on 21f7cab (4 Dec):** Windows still failed on the Foundation's `EngineJobTests` path-key test. The macOS job also failed once, in `MemoryAfterCloseTests` (Foundation, memory timing).
- **Found: NU1903.** A fresh restore of 38c40fe now fails on a new high-severity advisory for `Microsoft.Extensions.Validation` 10.0.0, through `Microsoft.AspNetCore.Components.Web` 10.0.0. The fix to 10.0.16 is proved: 788 tests pass and the audit is clean. Diff `proposal/foundation-nu1903-components-web-10.0.16.patch`; logged as N-6 (urgent).
- **D-247 footer:** diff `proposal/web-ui-d247-settings-footer.patch`, checked in three browsers on four profiles (Windows unchanged), 793 tests pass. One honesty point logged as N-7.

## 2026-12-14 — session 42 (check-in 01:00 IST)

### 1. Where things stand
- Reader main still 38c40fe. Platforms main 6bdaacef (D-248). `platform/foundation` a9333966: patch 44 pieces 1–12 plus PR text, not merged yet (M-30 to come).
- Patch 44 takes three of my diffs as sent: piece 2 Components.Web 10.0.16 (N-6), piece 5 the phone's Excel footer (N-1), piece 10 the D-247 Settings footer (with the Foundation's IAppearanceStorage seam for Web).
- CI on my a0bacaa8 (run 49143896048): fails at restore with NU1903 everywhere, as expected; it clears once patch 44 lands. The Foundation's own run on piece 12 (49149985249) has one macOS failure, `EngineProfileTests.A_portal_engine_runs_under_the_portal_limits_from_its_first_document` — theirs, noted for them.

### 2. Dry run of patch 44 on the portal (scratch worktree, not pushed)
- Merged foundation a9333966 into a0bacaa8; histories split again (conflicts in BUILD-LOG, DocxViewService, EngineWire, PortalWordingTests), so I took the Foundation's files exactly and re-added my preview line to the slnx. Shared code equal to foundation a9333966.
- Restore clean **with the audit on**; build 0 warnings; tests 538 + 16 + 61 + 200 = **815 pass** (10 skipped, as before).
- Settings footer (`test/settings_footer.py p44`): "Saved in this browser" on portal desktop, tablet and phone; Windows still "Changes save automatically"; 3 browsers, no errors.
- Excel footer (new `test/xfoot.py`, kept in the repo): 6 fixtures × 4 profiles × 3 browsers = 72 runs, nothing off screen, no errors; Grid / As printed hidden on the phone only, shown on Windows.
- The portal preview needed no change for the new IAppearanceStorage seam (builds and runs as is).

### 3. Next
- Take patch 44 the usual way when it is on Reader main; rebuild the portal sweep and drop-overlay checks into `test/`.

## 2026-12-14 — session 43 (check-in 02:42 IST)

### 1. Where things stand
- No change: Reader main 38c40fe, platforms main 6bdaacef, `platform/foundation` a9333966 (patch 44 not merged). Web Test f8efeb3a notes WT-39 is fixed by patch 44 piece 2; WT-38 (browser Back on the phone) is Web's, not a Web UI item.
- CI on 2224b878 (run 49154755407): restore fails with NU1903 only, as expected until patch 44 lands.

### 2. Drop-to-open check rebuilt into the repo
- New `tools/ChuvadiReader.WebUi.Preview/test/drop_overlay.py` (replaces the lost u17 script): synthetic drag events, six checks — panel shows and marks `<html>` for a PDF; Home's own zone steps aside (D-109); leaving takes it away; an image-only drag is left alone; a drop outside the catcher is stopped; off after the drop. Windows: no catcher.
- On the patch 44 dry run (a9333966): **6/6 on portal desktop, tablet and phone in Chromium, Firefox and WebKit; Windows has no catcher; no errors** (problems: 0).

### 3. Next
- The portal screen sweep (the 63-screen comparison) into `test/`; take patch 44 when it is on Reader main.

## 2026-12-14 — session 44 (check-in 04:17 IST)

### 1. Where things stand
- Platforms main 2591f4b0: PR body for patch 44 written (pieces 1–14); not merged into Reader main yet (still 38c40fe). `platform/foundation` 2f12320a adds piece 13 (M-30, M-31, D-248 (a): one click is one click; the rail doesn't move under a touch — `shell.js`) and piece 14 (two test fixes).
- Web Test d3e44ca7: design pass on 80948c0a in Chromium, 91 shots, no layout faults; WT-29, WT-33, WT-37 still open (not Web UI's). CI on my 352466e9: NU1903 only, as expected.

### 2. Dry run updated to foundation 2f12320a (scratch, not pushed)
- Shared code equal to the Foundation's; restore clean with the audit on; build 0 warnings; tests 538 + 16 + 61 + 200 = **815 pass**.
- New `test/rails.py` for piece 13 on the portal: mouse profiles (portal desktop, Windows) — hover opens the view rail, one click on Two-page acts once and stays, moving away closes it; portal tablet (touch) — one tap acts once and stays, and the rail isn't left open; Enter on Single page acts once everywhere. **All OK in Chromium, Firefox and WebKit, no errors.** The phone has no side rails (unchanged).
- Re-run on this build: Settings footer 12/12 (portal "Saved in this browser", Windows "Changes save automatically"); drop-to-open 0 problems; Excel footer 72 runs, 0 problems.
- Note (no decision needed — D-248 (a) covers it): on the portal tablet a finger no longer widens the rail to show its labels; the buttons' own labels/titles stay for assistive tech.

### 3. Next
- Take patch 44 when it reaches Reader main; the portal screen sweep into `test/`.

## 2026-12-14 — session 45 (check-in 05:58 IST)

### 1. Where things stand
- No change on Reader main (38c40fe), platforms main (2591f4b0, patch 44 PR text) or `platform/foundation` (2f12320a). Web Test b6694bef: design pass on 80948c0a in Firefox and WebKit, no layout faults (Firefox at tablet size gets the desktop layout — a Playwright limit, as before). CI on 1ec5b97e: NU1903 only.

### 2. The portal screen sweep is back, in the repo
- New `tools/ChuvadiReader.WebUi.Preview/test/sweep.py`: 7 screens (sign-in, gate, Home, PDF, Excel, Settings › Appearance, Settings › Account) × portal desktop, tablet, phone × 3 browsers = 63 screens. `take <tag>` saves shots and visible text; `compare <a> <b>` reports text and pixel changes per screen.
- Made steady: clock times are read as 00:00 before the shot, and a shot is kept only when two taken half a second apart match (the Excel grid settles its column widths after the first paint). Same build swept twice: **0 of 63 differ; 2 by noise** (≤ 10 px at the Chromium account chip, the known sliver).
- **Reader main 38c40fe vs the patch 44 dry run (foundation 2f12320a): 15 of 63 differ, all expected:** 12 Settings screens (portal desktop and tablet) where the footer now reads "Saved in this browser" (D-247), and the 3 phone Excel screens where Grid / As printed is gone from the footer (N-1). Nothing else moved; no page errors.

### 3. Next
- Take patch 44 when it reaches Reader main and re-run all five checks (settings_footer, xfoot, drop_overlay, rails, sweep).

## 2026-12-14 — session 46 (check-in 07:53 IST)

### 1. Where things stand
- Reader main 38c40fe; platforms main 2591f4b0 (patch 44 not merged). `platform/foundation` 5a1372a4 adds the M-34 proposal (not applied). Web Test d0edd404: D-247 probes ready for Web's patch 44 build (wt36_probe reproduces WT-36 on 80948c0a as expected; W-11 holds). CI on 22af313c: NU1903 only.

### 2. M-34 checked on the portal
- New `test/rail_frames.py`: with the rails collapsed, each rail button's box and content must sit inside its rail and its centre must hit the button. Without M-34: portal desktop and Windows fail (20 of 20 buttons' content past the rail, to x=1380 in a 1280 window); portal tablet passes. With M-34: 0 problems in three browsers. Sweep dry run vs dry run + M-34: 0 of 63 differ (2 noise). `rails.py`: all OK. Accessible names unchanged (aria-label). Written up for the Foundation in HOOKS-FOR-APPROVAL.md. Dry run back to the Foundation's code afterwards.

### 3. Next
- Take patch 44 when it reaches Reader main; the sign-out card and session round-trip checks into `test/`.

## 2026-12-14 — session 47 (check-in 09:35 IST; coordinator 09:39: status for Arun)

### 1. Where things stand
- Reader main 38c40fe; platforms main 2591f4b0 (patch 44 PR text, not merged); `platform/foundation` 5a1372a4 (M-34 proposal); `platform/web` 80948c0a (3 Dec, nothing since — D-247 storage needs patch 44's seam first); Web Test e43455a3 (WT-35 fixed, WT-36 decided, waiting for Web's build). CI on 05fab0a0: NU1903 only.
- Status sent to the coordinator: ~90% of Web UI's scope; pending items and N-7 / N-2 with leans.

### 2. Sign-out card check rebuilt into the repo
- New `test/signout_card.py` (replaces the lost d206/so scripts). On Reader main 38c40fe code, three browsers:
  - portal desktop, tablet, phone (phone signs out from the More sheet): the card asks "Keep what you arranged?" with the portal's words; buttons Save session… / Discard / Cancel, the first focused; wholly on screen; Cancel keeps the person signed in; Save session… writes one .chuvadi-session and signs out — **9 of 9 OK**;
  - Windows: closing the app asks with the desktop's words and Save / Discard / Cancel — **3 of 3 OK**. No page errors.
- Note: the preview's account is per tab and stays on the page after signing out (the real host goes to its sign-in page); the check reads the person's name on the account chip, or in the More sheet on the phone.

### 3. Next
- Session round trip (Open session… brings the desks back) into `test/`; take patch 44 when merged.

## 2026-12-14 — session 48 (coordinator 10:00: D-249)

### 1. What came in
- D-249 (platforms main b92234b0): M-34 (a) is patch 45's first piece; N-7 and N-2 are with Arun (leans (b), and (a) after release). Patch 44 is Reader PR #38, CI running.
- Checked all branches: Reader main still 38c40fe; PR #38 head c48fed0f (= foundation-pr44) has the **same shared code as my dry run 2f12320a** (815 tests, all portal checks passed). `platform/foundation` baa74f9c = patch 45 piece 1 (M-34). Web has started W-10 on `platform/web-next` 91520702 (appearance kept in the browser, on patch 44). Web Test 96177611, Mac, Linux Test, Mobile UI moved too (not Web UI items).

### 2. Patch 45 piece 1 (M-34) proved on the portal
- Its shell.css change is byte for byte the diff I checked this morning. Built from baa74f9c's shared code: `rail_frames.py` 0 problems (every collapsed rail button inside its rail on portal desktop, tablet and Windows, three browsers); `rails.py` 0 problems; sweep 0 of 63 differ from the checked diff, and vs patch 44 only WebKit's page text loses the zero-width labels (0 pixels).

### 3. Next
- Take patch 44 when PR #38 merges; then patch 45 as it comes. Session round-trip check into `test/`.

## 2026-12-14 — session 49 (coordinator 11:22: patch 44 merged, D-250)

### 1. Patch 44 taken
- Reader main **5b1efb8** (PR #38, 11:19 IST). Its shared code equals foundation-pr44 c48fed0f; merged that into `platform/web-ui`. Histories split again (conflicts in Core/Hosting/engine files, PortalWordingTests, the Foundation's build log), so I took the Foundation's files exactly and kept my preview line in the slnx. Shared code equal to Reader main 5b1efb8.
- Restore **clean with the audit on** (NU1903 gone); build 0 warnings; tests 538 + 16 + 61 + 200 = **815 pass**. The portal checks on this same code passed this morning (dry run 2f12320a = c48fed0f): footer, Excel footer, drop-to-open, rails, sweep (only the two intended changes).
- Pushed 2c4a7b35; CI run 49223708 started.

### 2. D-250
- N-7 (b): diff for patch 45 written and proved (829 tests; footer in three browsers on four profiles; Windows unchanged) — HOOKS-FOR-APPROVAL.md. Heads-up there for Web and Web Test (their checks look for the old words).
- N-2 (a): one engine per signed-in person with a session cap, after release; logged, nothing before release.
- Also this morning: patch 45 (foundation-pr45, 13 pieces) dry run before the N-7 change — 829 tests; rail_frames, rails, drop_overlay, signout_card 0 problems; footer 12/12.

## 2026-12-14 — session 50 (coordinator 11:50: patch 45 merged, D-252)

### 1. CI
- Patch 44 on `platform/web-ui` (2c4a7b35): **CI green**.

### 2. Patch 45 taken
- Reader main **172d177** (PR #39). Its shared code equals foundation-pr45 f3b59173; merged that (clean merge this time) — commit 2a2bec7b, shared code equal to Reader main 172d177. Restore clean with the audit on; build 0 warnings; tests 546 + 16 + 61 + 206 = **829 pass**. **CI green** on 2a2bec7b.
- Portal re-check on this branch, three browsers: rail_frames, rails, drop_overlay, signout_card (12/12), xfoot (72 runs) — **0 problems each**; Settings footer "Saved in this browser" on the 9 portal screens, Windows unchanged.
- Sweep vs the patch 45 piece 1 dry run: 9 differ, all Home's greeting ("Good morning" → "Good afternoon": the sweep ran after noon), 2 noise. vs patch 44: the same, plus WebKit's page text without the zero-width rail labels (M-34, 0 pixels). Nothing else moved; no page errors. `sweep.py` now masks the greeting too.

### 3. Patch 46
- Piece 2 (5837d6cc) is my N-7 diff byte for byte; piece 1 keeps the greeting name in the browser with appearance (D-251). I'll check both on the portal when patch 46 is merged.

## 2026-12-14 — session 51 (13:00 IST)
- CI: patch 45 (2a2bec7b) green; 9849abf2 queued.
- New `test/session_roundtrip.py` (replaces the lost d227 script): Arrange with a PDF + a second desk → Session… → Save session… (one new .chuvadi-session) → a fresh tab (empty bench) → Open session… brings back the same desks (name and page count each). On portal desktop, tablet (taps) and Windows; the portal phone opens the newest session from its ⋮ sheet (D-227). Reader main 172d177 code, three browsers: **12 of 12 OK, no page errors.**
- All the lost checks are now back in `tools/ChuvadiReader.WebUi.Preview/test/`: settings_footer, xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, sweep. Still to rebuild: the WT-35 settings check and the AT-50 desk bottom sheet.

## 2026-12-14 — session 52 (12:20 status for Arun; then the last two lost checks)
- Status sent to the coordinator (current work ~93%; 2–3 h of my own work; patch 46, Web's W-10 and Web Test's probe wording wait on others).
- New `test/wt35_settings.py` (WT-35 / D-239 (a)): the portal leaves out Kiosk, "Account & roles" (it's "Account"), Autosave drafts, Send diagnostics file, and the local sign-in ("Hospital ID"); its Account page is the Sangam account; on the phone the list's Account summary is "Sangam account · sign out"; Windows keeps all of them. Reader main 172d177, three browsers: **12 of 12 OK**. (First run flagged the summary on desktop/tablet: my check's mistake — only the phone's list shows summaries; fixed.)
- New `test/at50_desk_sheet.py` (AT-50 / D-245): phone (portrait and landscape) and tablet — the desk's ⋯ menu is a bottom sheet titled with the desk's name, 23 rows all ≥ 44 px, the last one reachable; portal desktop and Windows — the drop-down as before; every profile — the page thumbnail (inline SVG) has drawn. Three browsers: **15 of 15 OK.**
- New `test/run_all.sh <tag> [baseline]`: every check plus the sweep, one line each — for each new patch and the release candidate.
- **All the lost checks are rebuilt** (8) plus 2 new today (rails, rail_frames): settings_footer, xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, wt35_settings, at50_desk_sheet, sweep.

## 2026-12-14 — session 53 (check-in 13:40 IST)
- Reader main still 172d177 (patch 46 PR text ready, not merged). CI on 365807c7: **green**. Web Test 2d2205c3 run: WT-36, WT-38, WT-29, WT-33, WT-37 verified fixed; W-13 and D-205 (5) pass. Its `wt36_probe.py` still looks for "Saved in this browser" — to change once patch 46 lands (noted in HOOKS on 14 Dec).
- **Dry run of `platform/foundation` cf4cfc2b** (patch 46 complete + patch 47 pieces 1–3; piece 3 changes the rails' `shell.js` for VoiceOver's stand-in pointer, M-34 on macOS 26): build 0 warnings; tests 546 + 16 + 61 + 207 = **830 pass**. `run_all.sh` on the portal, three browsers: settings_footer 12/12 — the 9 portal screens read **"Appearance is saved in this browser"**, Windows unchanged; xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, wt35_settings, at50_desk_sheet — **0 problems each**. Sweep vs Reader main 172d177: **12 of 63 differ, all the Settings footer** (portal desktop and tablet, two Settings screens, three browsers); 1 noise; nothing else moved.

## 2026-12-14 — session 54 (check-in 15:46 IST)
- Reader main still 172d177 (patch 46 not merged); my branch's CI on 365807c7 green. Web Test bfcdb706: regression clean in four engines on Web's 2d2205c3; Phase 1 sign-off moved to 2d2205c3.
- `platform/foundation` 8a51404a: patch 47 pieces 4–7. Shared UI: only piece 5 (AT-49 on tablets) — the command bar's box gets `autocapitalize="off" autocorrect="off"`. Dry run: build 0 warnings; tests 546 + 16 + 61 + 216 = **839 pass**.
- New `test/cmdbar.py` (added to run_all.sh): the box has the three attributes, takes focus, and "settings" + Enter opens Settings — portal desktop, tablet and Windows in three browsers **9 of 9 OK**; the phone has no command button (by design, skipped). No page errors.

## 2026-12-14 — session 55 (check-in 17:24 IST)
- Reader main still 172d177. CI on 7ff82dbb green. Web Test df0c71b1: Web's 3f9b039a builds clean; W-1 fallback as claimed; regression running.
- `platform/foundation` 6e162f73 adds patch 47 pieces 8 (rail pointer capture at 0,0 let go, M-30) and 9 (keys typed straight after Ctrl F wait for the Find box, M-36) — both in shared UI. Dry run: build 0 warnings; tests 546 + 16 + 61 + 217 = **840 pass**; `rails.py` and `rail_frames.py` 0 problems.
- New `test/find_typeahead.py` (in run_all.sh): Ctrl F then typing at once lands in the box; with words selected nothing typed is lost; Ctrl F alone takes the selection. Portal desktop, tablet and Windows, three browsers: **9 of 9 OK**.
- Found while writing it (pre-existing on 172d177, not from piece 9): the prefilled selection isn't highlighted, so typing adds to it ("INSIDE" + "rate" → "INSIDErate"). Logged as **N-8** for Arun with options and lean (b) in OPTIONS-FOR-COORDINATOR.md.

## 2026-12-14 — session 56 (coordinator 18:12: patch 46 merged, D-253; 18:13: N-8 (b), D-254)

### 1. Patch 46 taken
- Reader main **52ad1de** (PR #40) = foundation-pr46 38ed5fa9; clean merge (c57341f6), shared code equal to Reader main. Restore clean (audit on); build 0 warnings; tests 546 + 16 + 61 + 206 = **829 pass**. Pushed.
- `run_all.sh r46 r45` on the portal, three browsers: settings_footer 12/12 — the portal reads **"Appearance is saved in this browser"**, Windows unchanged; xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, wt35_settings, at50_desk_sheet — **0 problems each**. `cmdbar` 9 and `find_typeahead` 6 problems: expected — they check patch 47 pieces 5 and 9, not in Reader main yet (confirmed: the command box lacks the two attributes; letters typed straight after Ctrl F can be lost — what patch 47 fixes; both pass on the patch 47 dry runs).
- Sweep vs 172d177: the 12 Settings screens (footer words), 9 Home screens (greeting only: the r45 baseline was taken before the greeting was masked — "Good afternoon" vs "Good evening"; `sweep.py` now masks it wherever it is), 1 noise. Nothing else moved.

### 2. N-8 (b) for patch 47
- Diff on foundation 9687c8c4 with proofs (843 tests; new `test/find_selection.py` 9/9 on PDF; type-ahead, command bar, rails unchanged) — HOOKS-FOR-APPROVAL.md.
- Found on the way, for the Foundation: M-36's held keys cover the PDF's Find only; and **N-9** for Arun: the viewers' text can't be selected (app.css), so their Find is never filled from a selection — options and lean (b) in OPTIONS-FOR-COORDINATOR.md.
- CI: patch 46 merge (c57341f6) **green**. One red run on e3a4a58e (docs-only, 172d177 code): Windows `EngineClientTests.A_request_past_its_time_ends_the_engine_and_the_next_one_works` [4 s] — the Foundation's known timing flake; the same code was green on 7ff82dbb. Not ours.

## 2026-12-14 — session 57 (check-in 20:58 IST)
- Reader main still 52ad1de; my branch's CI on c3d3f03f and 5b3e877b **green**. Patch 47 complete on the Foundation (foundation-pr47 063d6844 = foundation fce436fd code; PR text written, not merged). **Piece 12 (9707886e) is my N-8 diff byte for byte.** No answer on N-9 yet.
- **Full portal check of the complete patch 47** (063d6844): build 0 warnings; tests 546 + 16 + 61 + 220 = **843 pass**. `run_all.sh p47full r46`, three browsers, every profile: settings_footer 12/12; xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, wt35_settings, at50_desk_sheet, **cmdbar, find_typeahead, find_selection — 0 problems each** (the last three failed on 52ad1de as expected and now pass). Sweep vs 52ad1de: 9 of 63 differ, all Home and all inside the greeting line's box (the r46 baseline predates the greeting mask); text the same; no page errors. Patch 47 is ready to take as soon as it is merged.
- 14 Dec 22:58 IST check-in: Reader main still 52ad1de; my CI green. Foundation 4c444675: patch 47 piece 13 (held) touches only Core's DeepWork.cs — no shared UI, no portal re-check needed. Web Test 86d113a6: sign-off on Web's 3025f37a; its `wt36_probe.py` now looks for "Appearance is saved in this browser" (the heads-up landed). No answer on N-9 yet.

## 2026-12-15 — session 58 (coordinator 00:17: patch 47 merged, D-255; 00:38: stop after this, look-only check-ins hourly)
- Reader main **263d085** (PR #41) = foundation-pr47 063d6844; clean merge **d19073b4**, shared code equal to Reader main. Restore clean (audit on); build 0 warnings; tests 546 + 16 + 61 + 220 = **843 pass**. Pushed; CI queued at the time of writing.
- `run_all.sh r47 p47full` on this branch, three browsers, every profile: **all 12 checks 0 problems** (settings_footer 12/12 with "Appearance is saved in this browser" on the portal, Windows unchanged; xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, wt35_settings, at50_desk_sheet, cmdbar, find_typeahead, find_selection). Sweep vs the patch 47 dry run: 6 of 63 differ — 4 Home screens only by the date line (the run crossed midnight: "Monday 14 Dec" → "Tuesday 15 Dec"), 2 noise; no page errors.
- **Stopped here** on Arun's instruction (00:38 IST) to save usage: no new work or runs; hourly check-ins look only. Open with Arun: N-9 (viewers' text selectable, lean (b)). For the Foundation: M-36's held keys cover the PDF's Find only.

## 2026-12-21 — session 59 (resumed 15:38 IST, D-257)
- Picked up where I stopped: nothing half-done (clean tree, head e5acbe24 = Reader main 263d085). CI on the patch 47 merge (run 49365136949) had failed only because both macOS jobs were cancelled after ~50 min waiting for a runner on 14 Dec; re-ran the failed jobs: **green**.
- Patch 48 has started on the Foundation (b36b6ecf): piece 2 (two tests judge under the same load), piece 3 (WT-40 (a), for Arun to confirm: Find opened again comes with the last search's words highlighted — through N-8's `focusSelect`). Dry run on the portal: 845 tests; PDF reopen 9/9 and Word "Ctrl F again with Find open" 9/9 in three browsers; one difference noted for the Foundation (the viewers' Find forgets its words on close, the PDF's keeps them) — HOOKS-FOR-APPROVAL.md. `find_selection.py` gains the reopen step (`FIND_REOPEN=1`).
- N-9 still with Arun (lean (b)).
- 21 Dec 18:46 IST check-in: Reader main still 263d085; no N-9 / WT-40 answer yet. Foundation 92c0c56f adds patch 48 piece 4 (engine close weighs heap growth; Core only — no portal check needed). CI on f4623bf0: every job passed except the macOS launch job, cancelled after 18 min (runner); re-ran it.
- 21 Dec 20:18 IST check-in: nothing new for the portal; CI on f4623bf0 green after the macOS re-run.
- 21 Dec 22:19 IST: **patch 48 complete** on the Foundation (foundation-pr48 c12b865b = foundation fb5f7cf9 code; PR text "complete on the leans", not merged; Reader main still 263d085). Full portal check in advance: build 0 warnings; tests 547 + 16 + 61 + 224 = **848 pass**; `run_all.sh p48 r47` with FIND_REOPEN=1, three browsers, every profile: **all 13 checks 0 problems** (settings_footer 12/12, xfoot, drop_overlay, rails, rail_frames, signout_card, session_roundtrip, wt35_settings, at50_desk_sheet, cmdbar, find_typeahead, find_selection with the WT-40 reopen). Sweep vs patch 47: 6 of 63 differ — the 3 Home screens per browser only by the date line ("Tuesday 15 Dec" → "Monday 21 Dec"), 3 noise; no page errors. Ready to take as soon as it is merged. N-9 and the WT-40 viewers' question still with Arun.
- 22 Dec 04:54 IST: D-258 — Arun opened patch 48 as Reader PR #42 (head c12b865b, the exact code that passed all 13 portal checks on 21 Dec, 848 tests); WT-40 (a) confirmed; merge waits for green CI and Arun's word. Nothing yet on N-9 or the viewers' Find keeping its words.

## 2026-12-22 — session 60 (coordinator 12:42: patch 48 merged, D-259)
- **Patch 48 taken:** Reader main **a14b137** (PR #42) = foundation-pr48 c12b865b; clean merge 0d749114, shared code equal to Reader main. Restore clean (audit on); build 0 warnings; tests 547 + 16 + 61 + 224 = **848 pass**; **CI green**. `run_all.sh r48 p48` (FIND_REOPEN=1), three browsers, every profile: **all 13 checks 0 problems**; sweep vs the dry run: only Home's date line (21 → 22 Dec); no page errors.
- **D-259:** Arun took both leans — N-9 (b) and the viewers' Find keeps its words. One diff for the Foundation with proofs (850 tests; new `viewer_select.py` 27/27; `find_selection.py` 18/18 with the Word file now covered; sweep 0 of 63 changed) — HOOKS-FOR-APPROVAL.md. `viewer_select.py` added to run_all.sh.
- 22 Dec 15:10 IST: the Foundation took the D-259 diff as **patch 49 piece 1** (22cea88f), byte for byte. CI on e7534938: every job passed except the macOS launch job, cancelled by the runner after 15 min; re-ran it.
- 22 Dec 18:14–18:45 IST: CI on e7534938 green after a third re-run (the macOS launch job twice never got a runner: no steps, cancelled at the 15-min queue limit). Patch 49 piece 2 (8231b053, AT-55: the reading place stays when the shell switches) reaches the portal — Web's host switches the shell live on resize. My preview gains `POST /_preview/form-factor` (preview-only) and new `test/shell_switch.py` (in run_all.sh): with piece 2 6/6 OK in three browsers; without it 6/6 fail (the place slips a page). Shared code unchanged (= Reader main a14b137). Written up in HOOKS-FOR-APPROVAL.md.
- 23 Dec 03:35 IST: **patch 49 complete** (foundation-pr49 8891b783 = foundation code; pieces 1–3; PR text written, not merged; Reader main still a14b137). D-260's W-16 is Web's own short-break page (not shared Ui); piece 3 (W-17) is engine only. Full portal check in advance: build 0 warnings; tests 547 + 16 + 61 + 237 = **861 pass**; `run_all.sh p49 r48` (FIND_REOPEN=1), three browsers, every profile: **all 15 checks 0 problems** (incl. viewer_select and shell_switch); sweep vs patch 48: only Home's date line ("Tuesday 22 Dec" → "Wednesday 23 Dec") and 2 noise; no page errors. Ready to take as soon as it is merged.
- 23 Dec 17:55 → 24 Dec 18:07 IST check-ins: quiet (Reader main a14b137; PR #43 open at 8891b783).
- 24 Dec 20:08 IST: **patch 50 piece 1** on the Foundation (cdb86c3e + follow-up 25471517: the missing-engine bar, Arun's 22 Dec option B; shared `Reader.razor` / `Reader.razor.css`). The bar never shows on the portal by design — `ProcessParseEngineHost.EngineMissing` is false under `EngineProfile.Portal` (the server's engine is the operator's to fix), and the preview's `NoParseEngineHost` keeps the default false. Dry run on the portal (scratch worktree at 25471517 + my preview): build 0 warnings; tests 547 + 16 + 61 + 244 = **868 pass**; `run_all.sh p50a p49` (FIND_REOPEN=1), three browsers, every profile: **all 15 checks 0 problems**; sweep vs patch 49: only Home's date line (23 → 24 Dec) and 1 noise; no page errors. Nothing for the portal to ask.
- 24 Dec 22:58 IST: patch 50 piece 2 (d00c8ffc, AT-56: empty files and non-PDFs say what they are, no repair) is Core only (`TabsService.cs` + tests), so no portal check is needed. A nit for the Foundation: in `TabsService.cs` the WT-10 `<summary>` now sits above the new `EmptyFile`, so `EmptyFile` has two summaries and `CantRead` has none (harmless; the build stays clean).

## 2026-12-25 — session 61 (coordinator 00:56: patch 49 merged, D-261)
- **Patch 49 taken:** Reader main **b3edb68** (PR #43) = foundation-pr49 8891b783; clean merge 050df871, shared code equal to Reader main. Restore clean (audit on); build 0 warnings; tests 547 + 16 + 61 + 237 = **861 pass**. `run_all.sh r49 p49` (FIND_REOPEN=1), three browsers, every profile: **all 15 checks 0 problems** (incl. viewer_select and shell_switch); 63 screens, no page errors; sweep vs the dry run: only Home's date line (23 → 25 Dec) and 1 noise.
- CI run 51653367559: every job passed except the macOS shared job, cancelled with no steps after 25 min waiting for a runner; re-ran it once: **green**.
- 25 Dec 03:50–08:30 IST — **patch 50 checked on the portal in advance.** D-263 (03:00) holds patch 49 off the portal (Web's reload finding); patch 50 piece 3 is the fix. Pieces 3–6 reached the shared Ui, so dry runs in the scratch worktree:
  - At d376fe40 (D-262: empty/non-PDF pages offer only Close): 876 tests; new **`at56_pages.py`** (in run_all.sh) — empty file, text file named .pdf, and a damaged PDF as control, portal desktop/tablet/phone + Windows, three browsers: **36/36 OK** (the two offer only "Close this tab"; the damaged one keeps its repair; Close closes). `run_all.sh p50b r49`: all 16 checks 0 problems; sweep 0 of 63 changed (2 noise).
  - At **PR #44 head 9d20ee63** (= foundation-pr50; pieces 1–6, D-265): build 0 warnings; tests 557 + 16 + 61 + 251 = **885 pass**. New **`mark_delete.py`** (in run_all.sh), a port of the Foundation's mark-delete-key.js to the portal: Del and Backspace remove the selected mark, Ctrl+Z brings it back, a text box being typed in keeps its words, and Backspace never navigates the page away — portal desktop, tablet and Windows, three browsers: **9/9 OK**. `run_all.sh p50 p50b` (FIND_REOPEN=1): **all 17 checks 0 problems**; 63 screens, no page errors; sweep vs p50b 0 of 63 changed (2 noise). The Measure card's new words and Excel's Copy-all message are covered by the Foundation's tests. Ready to take as soon as PR #44 is merged.
  - Question logged in OPTIONS (N-10): my branch took patch 49 under D-261 two hours before D-263's hold.
- 25 Dec 07:04 IST — **D-266**: N-10 (a), patch 49 stays here; patch 50 (PR #44) lands on top once green and merged. Web's reload test on the patch 50 code: 0 engine deaths in 23 runs. CI run 51691132937 (7671ab07): macOS shared job cancelled with no steps (runner); re-ran once: **green**.
- 25 Dec 07:10–10:00 IST — **patch 51 checked on the portal as it lands** (Foundation, not yet a PR):
  - **Piece 1** (bb61c988 + 9cf0ffb0, D-264 (3) / D-265 width W-A, X-A; Wide measured in one call after my heads-up): 894 tests. New **`width_office.py`** (a port of the Foundation's reading-width-office.js; in run_all.sh), Word and Excel, portal desktop/tablet/phone + Windows, three browsers: **24/24 OK**. Word: desktop Normal 794 / Narrow 600 / Wide 906 px (WebKit 896, its scrollbar); tablet Normal and Wide both 772 (the window less margins is under the page width); phone all three 364 px within the 412 px window, as the heads-up said. Excel: phone Narrow fits the used columns into the room (371 ≤ 374 px); desktop and tablet Narrow leave a sheet that already fits as it is; Wide never narrows a column; "File's own sizes" puts Normal back. `run_all.sh p51a p50`: **all 18 checks 0 problems**; sweep 0 of 63 changed (1 noise).
  - **Pieces 2–5** (4d453cdf, 96a1838a; D-266 (1)–(4), Arrange): 917 tests. New **`bench_d266.py`** (in run_all.sh): a template deleted from the desk menu after a second press (Keep keeps it, Delete removes it); in the phone and tablet sheet its rows and delete button are 44 px; the Crop card's "hidden, not removed … Redact" warning is on screen on every profile; on keyboard profiles R with nothing selected turns nothing and says how to select. Portal desktop/tablet/phone + Windows, three browsers: **12/12 OK**. `run_all.sh p51b p51a` (FIND_REOPEN=1): **all 19 checks 0 problems**; 63 screens, no page errors; sweep 0 of 63 changed (1 noise).
  - CI run 51711974664 (cdb8f894, scripts and docs only): every job green except the osx-arm64 trimmed launch job, cancelled with no steps after 15 min waiting for a runner, twice (re-ran once, per the rule) — runner availability, not a failure; nothing in it touches code the launch job runs.
