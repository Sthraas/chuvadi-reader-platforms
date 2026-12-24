# Linux Test — results

Build under test: `platform/linux` **eb65770** (all T1–T6 cases below) plus **f7d0034 / db28319** (button-layout fix re-verify, ARM64 artifact).
Sandbox: Ubuntu 24.04 x64, 2 vCPU, 7 GB, **no GPU**, root, no systemd. Clean installs: Docker `ubuntu:24.04`, `ubuntu:26.04` (non-root `tester`). ARM64: Docker `linux/arm64` under QEMU user-mode (install/launch only — no timing).
Legend: ✅ pass · ❌ fail (bug ID) · ⚠️ pass with note · ⏳ not yet run · 🔒 blocked (reason).
Evidence paths are relative to this folder unless absolute. My test tools (never shipped) are in `tools/`.

## Summary
| Area | ✅ | ❌ | ⏳/🔒 |
|---|---|---|---|
| T1 Build & package | 10 | 3 (B-01, B-02, B-13) | 1 |
| T2 Startup | 4 | 1 (B-12) | — |
| T3 Design | 9 | 4 (B-18, B-19, B-22, B-23) | 1 |
| T4 Function | 14 | 6 (B-04–B-07, B-14, B-21) | 3 |
| T5 Robustness | 11 | 7 (B-08–B-11, B-16, B-17, B-20) | 2 |
| T6 Wayland/X11 | 5 | 1 (B-15) | 2 |

The Linux chat's own UI pass (`tools/linux/uitest.py`) re-run here independently: **106/107**; the one fail (`05-window-minimise`) was my environment (`xprop` from `x11-utils` not installed), not the app.

---

## T1 Build and package from clean
| ID | Case | Result | Evidence |
|---|---|---|---|
| T1.1 | Empty `~/.nuget`, fresh worktree, `scripts/setup-feed.sh` | ✅ `localpackages/` byte-identical to `ci/packages` | `diff` clean |
| T1.2 | `dotnet build -c Release -warnaserror` | ✅ 0 warnings, 0 errors | `evidence/` build log |
| T1.3 | Test projects | ✅ `ChuvadiReader.Tests` 161/161, `Hosting.Tests` 28/28 | |
| T1.4 | Restored packages | ✅ only Microsoft.\*, System.\*, Chuvadi.\*, LiPicons.\* — ⚠️ but no source mapping → **B-03** | `T1.4-cache.txt` |
| T1.5 | `--verify-pack` vs tag | ⏳ | |
| T1.6 | `.deb` SC + FD, lintian | ❌ **B-01** (SC 21 E / 373 W; FD 7 E / 13 W) | `evidence/T1.6-lintian-*.txt` |
| T1.7 | `.deb` arm64 (CI artifact, run 42481652554 on f7d0034) | ✅ install/remove on arm64; launch 🔒 QEMU (see ARM64) | `evidence/T1.7-arm64*.log` |
| T1.8 | Install / remove / purge, 24.04 + 26.04, SC + FD | ✅ apt resolves deps on both; purge leaves nothing; FD pulls `dotnet-runtime-10.0` | `evidence/T1.8-install-*.log` |
| T1.8b | Upgrade 0.9.0~preview → 1.0.0~preview with existing settings | ✅ theme (Dark) + recents survive; app opens in Dark | `screenshots/` `upg-new` |
| T1.9 | Desktop entry, `%F`, icons, MIME | ✅ `desktop-file-validate` clean, `appstreamcli validate` clean, `xdg-mime` default = `in.chuvadi.Reader.desktop` for pdf/docx/xlsx; hicolor 16–256 | install logs |
| T1.10 | Copyright names Sthraas Intelligence Pvt Ltd | ✅ named — ❌ but claims third-party fonts too → **B-02** | |
| T1.11 | Package contents audit | ✅ only .NET (Microsoft), own assemblies, Chuvadi libs, LiPicons, `libchvdhost.so`; `ldd` of every `.so` resolves to OS libs only (GTK, GLib, WebKitGTK, libc, ICU, OpenSSL, zlib); no Windows-only assembly (`Rendering.Wpf` absent). ⚠️ shipped fonts are third-party OFL (B-02); stray XML docs → **B-13** | |
| T1.12 | No test code in release | ✅ `UiTestDriver` absent from shipped `chuvadi-reader.dll` | |

**ARM64** (CI artifact `chuvadi-reader_1.0.0~preview_arm64.deb`, QEMU): see the ARM64 section at the end.

## T2 Startup (ms) — 2 vCPU, no GPU, Xvfb 1440×900 + mutter
Independent probe: `framewatch` (test tool) forks the app, polls the X root window every ~10 ms; **content** = first frame where the changed pixels hold > 200 colours (the smoke test's rule), **settled** = last change before 1.5 s of stillness (status-bar clock masked). App's own `CHUVADI_TIMING` marks recorded alongside. Median / worst / best of n.

| Case | n | window shown (app) | Blazor first render (app) | **real content on screen** | settled |
|---|---|---|---|---|---|
| Warm, Home | 12 | 234 / 264 / 217 | 1,039 / 1,175 / 973 | **1,255 / 1,397 / 1,179** | 1,334 / 1,397 |
| Cold (page cache dropped), Home | 12 | 324 / 348 / 288 | 1,255 / 1,363 / 1,184 | **1,538 / 1,655 / 1,418** | 1,600 / 1,708 |
| Warm, PDF first page (CUPS test page) | 12 | 249 / 301 | 1,073 / 1,190 | **1,577 / 1,932 / 1,234** | 1,992 / 2,969 |
| Cold, PDF first page | 12 | 342 / 392 | 1,247 / 1,443 | **1,760 / 1,950 / 1,592** | 2,182 / 2,446 |
| Installed `.deb` (self-contained), warm | 12 | 244 / 287 | 1,047 / 1,134 | **1,262 / 1,403** | 1,320 / 1,462 |
| Installed `.deb` (self-contained), cold | 12 | 405 / 469 | 1,323 / 1,441 | **1,630 / 1,782** | 1,724 / 1,844 |
| **First launch for a new user** (fresh HOME + cold) | 10 | 328 / 354 | 1,253 / 1,372 | **2,934 / 3,129 / 2,854** ❌ B-12 | 3,008 / 3,218 |
| Wayland (Weston, pixman), warm | 3 | 222–233 | 820–952 | not probed (no X root) | |
| **f3d5978** — first launch, new user | 10 | 332 / 729 | 1,107 / 1,538 | **1,089 / 1,527 / 1,014** ✅ B-12 fixed | 1,116 / 1,568 |
| **f3d5978** — warm, Home | 10 | 259 / 545 | 1,042 / 1,255 | **1,016 / 1,259 / 848** | 1,062 / 1,288 |
| **f3d5978** — warm, PDF first page | 10 | 238 / 324 | 936 / 1,211 | **875 / 1,215 / 828** | 1,588 / 1,870 |

Findings
- ✅ Matches the Linux chat's numbers for what it measures (its "first render 0.97–1.07 s" ≈ my warm 1,039 median). But **"first render" is not pixels**: real content arrives **~220 ms later warm** and **~1.7 s later on a user's first launch**. Recommend the build log reports time-to-pixels too.
- Self-contained `.deb` ≈ framework-dependent publish (+8 ms warm, +90 ms cold — larger files from disk).
- ❌ **B-12**: first launch per user on a GPU-less machine — Mesa compiling WebKit's compositor shaders in software. Isolated: warm shader cache → 1.47 s; `WEBKIT_DISABLE_COMPOSITING_MODE=1` → 1.1 s (and 1.0 s vs 1.26 s even warm). Options O-2.
- ✅ Exits cleanly on SIGTERM (≤ 1 s), no orphan WebKit processes.
- **Windows comparison: not possible** — Foundation `STARTUP.md` documents in-process stage costs only; end-to-end Windows numbers wait on D-51 (Arun's machine).

## T3 Design fidelity
| ID | Case | Result | Evidence |
|---|---|---|---|
| T3.1 | Every screen captured (Home, Library, Reader + each rail/card, Mark, Arrange/Bench, Protect, Settings × 10 sections, 5 themes, docmenu, command bar) | ✅ captured by the re-run UI pass; review against the handout continues (T3.7) | `/home/claude/evidence/uitest/*.png` (not committed — 107 files; will attach a contact sheet) |
| T3.2a | **Engine vs Windows engine**: identical DOM snapshot from the running Linux app rendered in Chrome (= WebView2's engine) at 1920×1080 | ✅ explained differences only: Home 3.9 % / Reader 1.8 % of pixels differ > 8 %; WebKitGTK sets body text ~0.5 % wider (3 px over 480 px) and blocks ~2 px higher (glyph hinting / line-height rounding); Reader page 5 px left (overlay vs classic scrollbar gutter); page size identical (686 px). All fonts loaded in both (Fraunces, Instrument Serif, IBM Plex Mono, Tiro Tamil, LiPi Sans). | `evidence/snap/` |
| T3.2b | vs handout `Reader Side Rails` | ❌ **B-18**: left bar at rest is the expanded 208 px labelled list; handout: 62 px icon rail that expands on hover (shared Ui default `leftbar.open`). Tools/View rails: same sets and order (+ "More view options"). Pager centred ✅ (README: "centred, always visible"). | |
| T3.2c | Scales 1×, 1.25×, 1.5× (interface size) | ✅ reviewed side by side: proportional, no clipping/overlap; at 150 % the top-bar search collapses to its Ctrl K chip and theme names wrap to two lines (reasonable) | |
| T3.2d | 2× HiDPI (Weston `--scale=2`) | ✅ crisp text, wordmark, LiPicons — no blur | `T6-wayland-scale2.png` |
| T3.3 | 12 px corners | ✅ restored under mutter: all 4 corners rounded, measured inset consistent with r = 12 px; maximised: square; no WM / no compositor: square with a thin resize border | `evidence/corners/` |
| T3.4 | Button layout follows `gtk-decoration-layout` | eb65770: ✅ right, ✅ left, ❌ close-only (known). **f7d0034: ✅ all** — `:minimize,maximize,close`, `close,minimize,maximize:`, `appmenu:close`, `close:`, `close:maximize`, `minimize:`. ❌ new **B-19** (S4): with buttons on the left the top-bar brand cell widens past the left bar, so the top-bar divider no longer lines up with the left bar's edge | `evidence/buttons/` |
| T3.5 | Fonts actually loaded (`document.fonts`) | ✅ | T3.2a |
| T3.6a | Rails hover-expand (db28319) | ✅ Tools rail 64 → 228 px on hover with labels (Pages & outline, Add bookmark, Snapshot, Layers…) | `screenshots/T3-hover-tools-rail.png` |
| T3.6b | Keyboard focus | ⚠️ visible ring on every stop, but it is WebKit's default GTK blue (`auto 5px rgba(53,132,228,.8)`) — no designed `:focus-visible` style, so focus looks different per engine → **B-22**; Tab order starts with one "Send page N to a desk" button per page → **B-23** | `screenshots/B-22-*` |
| T3.6c | RTL | ✅ no `dir=rtl` anywhere; layout LTR throughout | |
| T3.7 | Five themes vs handout | ✅ **token-for-token identical** to the handout's `tokens.css`: light 21, dark 18, palm 18, indigo 18, contrast 19 tokens, 0 differences, 0 extras; all five apply at runtime (UI pass 09-theme-0…4) | |
| T3.8 | KDE (kwin) | 🔒 kwin not installable headless here; layout covered by GTK setting (T3.4) | |

## T4 Function
| ID | Case | Result | Evidence |
|---|---|---|---|
| T4.1 | Open (dialog, CLI), view, zoom, find, pager | ✅ (UI pass 10–13) | |
| T4.1b | Several files on CLI / `%F` | ❌ **B-04** | `screenshots/B-04-*` |
| T4.2 | Annotate + Save as new PDF, reopen | ✅ (UI pass re-run here; output is a valid 5-page PDF) | |
| T4.3 | Sign with certificate | 🔒 disabled in the build ("soon") — library/Sangam-gated, not a Linux defect | |
| T4.3b | Forms fill + save | 🔒 "Fill form" is a *Coming soon* placeholder in the shared Ui (`Reader.Shell.cs:483`) — same on Windows. Form PDFs render the same as poppler (own AcroForm fixture `evidence/form.pdf`) | |
| T4.4 | **Redaction really removes text** | ✅ Find & redact "print test" → Redact all (5) → Save redacted copy (GTK dialog): `pdftotext` 0 hits, **raw bytes 0 hits**, rest of text intact, 5 pages | `/home/claude/evidence/lt/redact/redacted.pdf` |
| T4.5a | Split → every page to a folder (db28319) | ✅ 5 files, 1 page each, each with its own "Page N" text |
| T4.5b | Split → extract range 2–4 | ✅ 3 pages, exactly pages 2, 3, 4 |
| T4.5c | Merge (Add open documents → Merge & Save) | ✅ 6 pages in order (five-pages 1–5, then the test page); both sources' fonts carried (Helvetica, embedded Ubuntu-Medium) | |
| T4.6 | Password: protect a copy | ✅ AES-256 copy (UI pass); limiting print/copy is library-gated (card says so) | |
| T4.6b | **Open a password-protected PDF** | ❌ **B-07** no prompt | `screenshots/B-07-*` |
| T4.7 | **Print is vector** | ✅ The app submits the **source PDF byte-identical** to CUPS (preserved spool file `cmp`-equal) — CUPS test page, `five-pages.pdf`, and a 3-page A3 drawing with 40,000 strokes/page. cups-pdf output: fonts present, text extractable, **0 images**. | `/home/claude/evidence/lt/print/` |
| T4.7b | Landscape pages | ❌ **B-14** printed at ~½ size on portrait paper | `screenshots/B-14-*` |
| T4.8 | No-printing permission (qpdf `--print=none`, owner pw only) | ✅ refusal message; no GTK dialog; **0 CUPS jobs** | |
| T4.8b | Print a file opened with its owner password (D-139, 7595ef3) | ✅ own qpdf fixture (user `u-pass`, owner `o-pass`, `--print=none`): user password → refused, 0 CUPS jobs; owner password → printed, 5 pages, fonts, 0 images (vector). CUPS receives an unencrypted copy (needed — a printer can't decrypt); no copy left in `/tmp` | |
| T4.9 | Word / Excel viewing | ✅ `sample.docx` renders in the Word view; `.xlsx` in the grid; ⚠️ known: shared-string index shown as value (Sheets 2.0.2, D-87) | |
| T4.10a | File dialogs (open/save) | ✅ GTK dialogs drive correctly | |
| T4.10b | Real drag from another app (GTK 4 file-list drag source, xdotool), 2 files (db28319) | ❌ **B-06 confirmed live**: drop accepted, only the first file opens. **Fixed f3d5978: 2 tabs ✅.** No overlay while dragging is correct: D-104 is the portal's overlay; a desktop overlay is option (c), noted for Arun | `screenshots/B-06-*` | |
| T4.10c | Clipboard text | ✅ selected page text → Ctrl+C → `xclip` returns it exactly | |
| T4.10d | Clipboard PNG (Snapshot → Copy to clipboard) | ✅ `image/png` (+ tiff/jpeg/bmp) offered; 543×362 PNG of real page pixels | `/home/claude/evidence/lt/clip/clip.png` |
| T4.10e | Show in folder with real Nautilus 46 (db28319) | ⚠️ opens the right folder — ❌ **B-21**: when the file manager needs > 5 s for its first window the app times out, falls back to `xdg-open` and the user gets two windows (the fallback one without the file selected). Proven with `dbus-monitor` (call 0 s, fallback at 5.01 s, Nautilus's successful reply at 7.99 s) | `screenshots/B-21-*`, `evidence/reveal/dbus-monitor.log` | |
| T4.11 | Single instance | ❌ **B-05** | `screenshots/B-05-*` |
| T4.12 | XDG folders | ✅ settings in `$XDG_CONFIG_HOME/Chuvadi/settings.json`; Documents via XDG; ⚠️ creates `~/Documents/Chuvadi Documents/{Finance,Legal,…}` category folders on first run — designed (Core `CategoryService`), not a bug | |
| T4.13 | Many tabs (30) | ✅ app ~500 MB + WebKit ~500 MB, plateaus; tab switch 33 ms; ⚠️ memory not returned after closing all (GC/WebKit cache behaviour, noted) | |
| T4.14 | Fresh profile shows sample recents | known (D-94 H-12) | |

## T5 Robustness
| ID | Case | Result |
|---|---|---|
| T5.1a | Truncated / garbage / no-EOF PDFs (isolated re-run, without the far-cell file) | ✅ no crash; truncated + garbage refused with a message (⚠️ raw parser wording, B-11); no-EOF opens normally |
| T5.1b | Bad `startxref` offset | ❌ **B-11** not repaired |
| T5.1c | Deep-nesting PDF | ✅ refused, no hang |
| T5.1d | Zip-bomb docx | ❌ **B-08** (S1) 4.5 GB, 10 min+ |
| T5.1e | xlsx cell at XFD1048576 | ❌ **B-09** (S1) 1.7 GB, never opens |
| T5.1f | Stuck open blocks later opens | ❌ **B-10** |
| T5.1g | Missing `document.xml` docx, not-a-zip xlsx | ✅ no crash; docx: clear message naming the missing part; ❌ xlsx: "Couldn't open this workbook: **EOCDNotFound**" — resource key (B-17) |
| T5.2 | Encrypted RC4-40 / RC4-128 / AES-128 / AES-256 | ❌ **B-07** (can't enter a password); no crash |
| T5.3 | **7.9 MB vector CAD PDF** (a real A1 CAD drawing (not in repo); 8,294,223 bytes, 5 × A1, ~1.44 M path operators). **Not committed — the repo is public; no screenshots of it either.** Build e242d92 | ✅ opens and renders correctly (crisp at 180 %); all 5 pages; zoom; no errors. Time from process start (UI-test build, incl. ~2.8 s driver launch): "Opening…" gone **6.0 s** warm / 6.6 s cold, page drawn **6.9 s** warm (worst 7.2) / **7.5 s** cold (worst 11.9) — i.e. ~3–4 s to open + ~1 s to draw (poppler draws page 1 in ~1 s). Memory: app 835 MB after page 1, **1.6 GB** after all 5 pages (+ WebKit ~480 MB) → **B-27**. Print: the app sends the file **byte-identical** to CUPS ✅; the cups-pdf output is 5 page rasters (0 fonts) — but so is `lp cad.pdf` with no app at all: cups-pdf's Ghostscript pass rasterises this file itself; a real PDF-capable printer gets the vector file. ⚠️ frame-watcher "settled" (1.3 s) was the steady "Opening…" card, not the page — CAD timings above come from `tools/t_cadtime.py` |
| T5.4 | 30 tabs | ✅ (T4.13) |
| T5.5 | Low memory (600 MB cgroup) | ✅ starts, opens PDF, ~260 MB RSS |
| T5.6 | Read-only home | ❌ **B-16** crash at startup |
| T5.6b | Unreadable file (non-root, mode 000) | ❌ **B-17** resource key shown |
| T5.7 | No network (`--network none`) | ✅ starts and opens PDF; nothing tries to connect |
| T4.7c | **Remote CUPS** (faffa10) — a real second CUPS server in Docker (`tools/remote-cups/Dockerfile`, queue `RemotePDF` on port 6631), **local CUPS stopped** | ✅ via `CUPS_SERVER=localhost:6631` and, separately, via `~/.cups/client.conf` `ServerName` alone: GTK dialog on the remote server, jobs RemotePDF-1/-2 complete there; output 5 pages, fonts, 0 images (vector) |
| T5.7b | No printer / CUPS stopped | ✅ no crash, Cancel works — ❌ **B-20** (S4) empty dialog, no explanation |
| T5.8 | Locales en_IN, de_DE | ✅ start + open; ⏳ number/date formatting inside the UI not yet compared |
| T5.9a | Fresh non-root user, 24.04 and 26.04 | ✅ |
| T5.9b | Upgrade with existing settings | ✅ (T1.8b) |
| T5.9c | Corrupt `settings.json` | ✅ starts with defaults; ⚠️ silently overwrites the bad file (no `.bak`) |
| T5.10 | No working copies of documents in `/tmp` | ✅ (re-check for decrypted copies once B-07 is fixed) — ⚠️ unit tests leave `/tmp/chuvadi-test-*.pdf` behind (test hygiene) |

## T6 Wayland and X11
| ID | Case | Result |
|---|---|---|
| T6.1a | X11: Xvfb + mutter | ✅ (all of the above) |
| T6.1b | Wayland: Weston 13 headless (pixman), `GDK_BACKEND=wayland` | ✅ starts, renders Reader + PDF, restores tabs; first render 0.82–0.95 s |
| T6.1c | No WM at all | ✅ renders; square corners |
| T6.2a | 2× HiDPI (Weston) | ✅ crisp |
| T6.2b | Fractional 1.25× / 1.5× under Wayland (mutter 46 headless, `scale-monitor-framebuffer`) | ✅ app binds `wp_fractional_scale_manager_v1`, receives `preferred_scale(150)` / `(180)`, uses viewporter; layout correct (1800×1125 → 1440×900 CSS px at 1.25, 1200×750 at 1.5; rails keep 64/54 px). ⚠️ engine note: WebKitGTK renders at DPR 2 and the compositor scales down; WebView2 renders at the exact fraction — sizes identical, Linux text may be marginally softer (no pixels from headless mutter to judge) | `tools/wlrun.py`, `tools/setscale.py` |
| T6.3 | Drag-move / resize / max / min | ✅ drag/restore/maximise (UI pass 04); ⏳ minimise — the pass's step 05 failed on my environment (`xprop` missing), to re-run |
| T6.4 | Containers / no user namespaces | ❌ **B-15** hard abort |

## ARM64
CI artifact `linux-arm64/deb/chuvadi-reader_1.0.0~preview_arm64.deb` from run 42481652554 (f7d0034), in Docker `ubuntu:24.04` `linux/arm64` under QEMU user-mode:
| Case | Result |
|---|---|
| `apt install` of the arm64 `.deb` (deps resolve on arm64 24.04) | ✅ rc 0; `Architecture: arm64`, `Version: 1.0.0~preview` |
| `apt remove` | ✅ rc 0 |
| Launch | 🔒 **environment**: the app reaches "window + web view" (8.8 s emulated), then the .NET runtime throws `NullReferenceException` **inside `System.Array.Empty<T>()`** during DI resolution — impossible on a sound runtime; .NET under QEMU user-mode is unsupported (W^X/JIT). Not an app defect. Logs: `evidence/arm64-startup-error.log`, `evidence/arm64-app.log` |
**Sign-off for ARM64 launch/UI = the real arm64 CI runner** (green on f7d0034 per the Linux chat). Next session: download that run's UI-pass screenshots and judge them myself; optionally retry QEMU with `DOTNET_EnableWriteXorExecute=0`.

---

## Options for the coordinator

**O-1 ARM64 sign-off** — CI is allowed again (D-93). Recommendation: use the CI arm64 runner for the real sign-off (the Linux chat's run on f7d0034 is green); I add QEMU install/launch as an independent second check (done this session) and verify the CI artifact, not a local re-pack.

**O-2 B-12 — GPU-less first launch (WebKit GL compositing)**
| Option | Pros | Cons |
|---|---|---|
| A. When no DRM render node exists (shim already detects this for GTK), set WebKit's hardware-acceleration policy to *never* | first launch 2.9 s → ~1.1 s and every launch ~250 ms faster on VMs / remote desktops / thin clients; no effect on GPU machines | CSS transforms/animations composited in software → heavier scroll/zoom on very large pages; needs a measure on a real GPU-less laptop |
| B. Leave as is, document | no code | 1.7 s blank window on every new user and after every Mesa update on those machines |
| C. Splash/skeleton while the compositor warms | perceived speed | still 2.9 s to usable; adds UI |
**Recommendation: A**, gated on the render-node check, plus a scroll/zoom smoke on a big PDF to confirm no regression.

**O-3 B-15 — no user namespaces**
| Option | Pros | Cons |
|---|---|---|
| A. Detect before creating the web view (try `unshare(CLONE_NEWUSER)` in the shim); show a GTK message dialog with the fix (AppArmor profile / sysctl) and exit 1 | clear for users and admins; keeps the sandbox mandatory | small native code |
| B. Fall back to `WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1` | always starts | drops the web-process sandbox — against "nothing leaves this device" for untrusted documents. Not recommended |
| C. Leave as is | — | silent abort |
**Recommendation: A.**

**O-4 B-17 — resource keys** — A. remove `UseSystemResourceKeys` (Linux-only, a few hundred KB, immediate); B. own messages for every exception shown (shared, larger). **Recommendation: A now; B later with the Reader chat for friendlier wording on every platform.**

## Questions for the coordinator / Arun
1. The **7.9 MB vector CAD PDF**, a real A1 CAD drawing (not in repo) — can Arun make it available here? T5.3 is blocked without it.
2. ~~B-05 contract~~ — answered: on `platform/foundation` since 6 Nov; Linux builds against it. (My error.)
3. Routing done in BUGS.md (Linux / shared Ui/Core / library).

---

## Sign-off — Linux, f3d5978 + Foundation's 8th patch (e468d1a), 9 Nov 2026

**Ready (Linux side, verified by me on f3d5978).** Clean build (`-warnaserror`, 0 warnings) and tests (171 + 54 + 25); `.deb` self-contained and framework-dependent lintian-clean (`--pedantic`, 0 tags), installs/upgrades/purges on Ubuntu 24.04 and 26.04, desktop entry/MIME/icons valid, copyright correct for Sthraas and every font. Printing is vector (the source PDF goes to CUPS byte-identical; landscape pages rotate), no-print files refused, no-printer explained. Single instance on X11 and Wayland (token activation), several files from the command line, drops and hand-overs each in their own tab. Redaction removes the text. Split, extract, merge outputs correct. Clipboard text and PNG. Show in folder: one window. Read-only home, unreadable files, no namespaces, no network, 600 MB cap, en_IN/de_DE: all handled with plain messages. Five themes token-for-token with the handout; corners, button layouts (6), HiDPI 2× and fractional 1.25/1.5× correct. Startup: warm Home **1.0 s**, first PDF page **0.9 s**, a new user's first launch **1.1 s** (2-CPU, no-GPU sandbox). All 16 Linux-routed bugs (B-01, B-04–B-06, B-12–B-17, B-20, B-21, K-01, B-02 Linux part) **verified fixed**.

**Foundation's 8th patch — verified on e468d1a (9 Nov 01:50 IST):** B-02 (OFL text), B-03, B-07, B-10, B-11b, B-16, B-19, B-22, B-23 ✅; B-08/B-09 symptoms gone (bomb refused at once, far-cell opens in ~2 s); B-08b accepted on code (D-130): far-cell now opens in ~1 s so the 10 s Cancel note can't appear; a forced stall (named pipe) shows no Cancel — **B-24** (S2, shared, D-130 → Foundation's next patch): a stalled read gives a blank Reader and blocks later opens. Cancel is re-verified with B-24. Build 0 warnings, tests 187 + 59 + 25, lintian 0. **faffa10 (9 Nov 03:30 IST):** remote CUPS ✅ (env and client.conf, real remote server); B-17 WT-10 wording ✅ (PDF path); B-25 (S4, shared) Excel errors not yet on WT-10; build 0 warnings, lintian 0, Linux tests 44. Orientation kept (D-131). **Foundation 1016987 (local merge onto faffa10, 9 Nov 05:30 IST):** build 0 warnings, tests 199 + 59 + 44; Docs 2.0.0 / Sheets 2.0.2 in. ❌ **B-24 reopened** — stack dump shows `Reader.RefreshDocKind` → `FlattenService.Probe` → `PdfDocument.Open` on the UI thread (blocks on a stalled source, PDF and xlsx); B-08b's Cancel can't render for the same reason. ✅ B-25. Word/Excel cases: bomb refused ("too large… more than Chuvadi allows"), broken files plain messages, far-cell 1 s, 400k rows 1 s, bad shared-string index → "couldn't be read" (no wrong value shown). **Exact data ✅**: every text value in `fixtures/exact.xlsx`/`.docx` (double/leading/trailing spaces, case, misspelling, Tamil, tab, `00123`, line break) matches the file character for character and renders with whitespace kept (`pre` / `pre-wrap`); ❌ **B-26** Excel number formats not applied (values unaltered). B-18 **by design (D-133)**; the new collapse button gets a Linux check when it reaches the shared Ui. **Still open:** **B-24** (stalled reads, Foundation's next patch; B-08b re-verified with it).

**Waiting on the library (via Arun):** B-08a Chuvadi.Docs input limits · B-09a Sheets range layout (app side fixed) — fixtures in `fixtures/` · B-11a chuvadi-pdf xref rebuild · Sheets 2.0.2 shared-string fix (D-87) · form filling and certificate signing (*Coming soon* in the Ui).

**Waiting on Arun:** Windows end-to-end timings (D-51) for a side-by-side. (CAD PDF received and tested — T5.3.)

**Manual items for a real machine** (not possible in this sandbox):
1. Ubuntu 24.04 desktop with AppArmor on and a GPU: install the `.deb`, launch from the app grid, check the AppArmor profile loads and timings with a real GPU.
2. GNOME (Wayland) and KDE Plasma: window buttons, drag-move, snap/tiling corners, minimise (my run of the UI pass's step 05 failed only for a missing tool; CI's pass covers it).
3. Drag from Files/Dolphin onto the window; Show in folder with Files and Dolphin (selection highlighted).
4. A real printer: landscape/portrait mix, copies, a file opened with its owner password.
5. Fractional 125 %/150 % on a real HiDPI panel — judge text crispness (sizes already verified).
6. ARM64 hardware (or the CI runner's screenshots, judged by me): launch and UI pass.

### Re-verification on 7595ef3 (9 Nov 2026, 22:00 IST)
Build 0 warnings; tests 212 + 75 + 44; lintian 0. **B-24 ✅ and B-08b ✅** (stalled PDF/Excel/Word: "Opening…" < 1 s, Cancel at 10 s, Cancel closes the tab, later opens never blocked) · **B-25 ✅** (WT-10 wording + Details for Excel, Word, PDF) · **owner-password printing ✅** (D-139). Regression ✅: several files on the CLI, single instance (2nd/3rd launch), 2-file drop, Show in folder (one window, no fallback), vector print byte-identical. B-26 deferred by decision (D-147).

### Linux readiness (7595ef3)
**Ready for Arun's check.** Every Linux-routed and shared bug is verified fixed; **B-26 is deferred by decision (D-147)** — Excel shows the stored value, never a reformatted one (Arun's data-integrity rule); formatted display with the exact value on hover is a later option.
Waiting elsewhere, not Linux defects: **library** — B-08a (Docs limits; the app already refuses the bomb), B-09a library side (app side fixed), B-27 (CAD render time/memory, profile in `evidence/b27/`); **Reader chat** — the new left-bar collapse button (D-133; existing Collapse works on Linux); **Arun** — Windows timings (D-51).
**Real-machine checks** (unchanged, listed above in the sign-off): AppArmor + GPU desktop install; GNOME Wayland and KDE window behaviour; drag from Files/Dolphin and Show in folder there; a real printer (mixed orientation, copies, owner password); fractional scaling on a HiDPI panel; ARM64 hardware.

---

## Re-verification on 64c9c16 (10 Nov) — Foundation's patches 14–16: rendering off the Ui thread

This build was made from source with `-p:UiTest=true` and run on 2 vCPU, with no GPU. The tools are
`tools/t_final.py`, `t_multi.py`, `t_drag.py`, `t_print.py` and `t_render.py`. A real A1 CAD drawing (not in repo) was run here only;
I've committed numbers only.

**Regression ✅**

| Case | Result |
|---|---|
| B-24 + B-08b Cancel | Stalled `.pdf`, `.xlsx` and `.docx`: "Opening…" shows in 0.3–0.4 s, Cancel appears at 10.1–10.3 s, Cancel closes the tab, and the next file opens. |
| B-25 | Excel, Word and PDF errors each show a WT-10 sentence with Details. |
| Owner-password printing (D-139) | Opened with the user password: printing refused, 0 CUPS jobs. Opened with the owner password: prints 5 vector pages. |
| Single instance | 3 files on the command line give 3 tabs. A second launch hands its file to the first window and exits: one window, 4 tabs. |
| Drops | The overlay shows; dropping 2 files gives 2 tabs. |
| Print | `five-pages.pdf` is submitted byte-identical, and the output is vector with fonts. |
| B-26 | Raw values, as decided (D-147). |

No new files appear in `/tmp`.

**Render steps**

| Step | Result |
|---|---|
| 36a fast paging (400 pages) | ✅ The page answers in ≤ 0.18 s while paging. After 150 PageDowns, the view settles 13–19 s after the last key (WebKitGTK's smooth scroll, a separate Linux finding), and the landed page is already drawn. 40 jumps through the page box, 50 ms apart: the landed page draws in 0.03 s. Page 400 draws in 0.04–0.52 s. |
| 36b closing a tab mid-render | Stand-in ✅: 3 of 3 closes, the next file draws in 0.33–0.37 s. Real CAD ⚠️: in 4 of 6 closes the next file draws in 0.17–0.62 s, but in the other 2 it takes **3.7 s and 4.6 s** (**B-29**). The page answers in ≤ 0.08 s throughout. |
| 36c the real A1 CAD drawing (not in repo), on its own, 3 runs | **Sheet 1 draws in 6.0 / 7.1 / 8.4 s.** Sheets 2–3 take **10.5–13.5 s each**; sheets 4–5 are drawn in the background by the time I reach them; paging back is instant. The page answers in ≤ 0.23 s (once 1.22 s). See the memory table below. |
| 36c Linux's stand-in | **Sheet 1: 53–55 s. Sheet 2: not drawn after 4 min** (busy in `PageRasterizer.PaintStrokeOp`). Poppler draws a sheet in 0.9 s. |

Memory during 36c with the real A1 CAD drawing (not in repo), app / WebKit, in MB:

| Point | Memory |
|---|---|
| Before opening | 248 / 221 |
| Sheet 1 drawn | ~880 / 290 |
| All 5 sheets | 1,430–1,770 / 570–680 |
| 60 s after closing | **unchanged** (**B-30**) |

The test-only full collection brings the app to ~460 MB, but 680 MB of managed heap is still live after closing.

**My own test had a measurement bug.** My first numbers were 0.3 s for sheet 1 and memory rising *after* closing.
Both were artefacts: the check counted the 24×24 loading icon as a drawn page. Linux's UI tests 36a–36c use the same
check, so their "sheets 0.1–0.2 s" figure doesn't measure the drawing either (**B-28**). With a check that waits for
the page-sized drawing, the numbers above are the real ones.

**Where this leaves Linux.**
- The regression set is clean.
- The UI stays responsive while heavy pages draw.
- Fast paging works.
- Heavy drawings are still slow to draw. **B-27** is the library's job: the stroke rasteriser.
- Memory isn't given back after closing (**B-30**).
- Closing mid-render can occasionally delay the next file (**B-29**).

`platform/linux` already has 4f67a4c after 64c9c16 ("nothing keeps drawing for a closed tab; memory back after vector
sheets"), and 3759b6f is on its way. On the next head I'll re-check 36c with the corrected check, 36b, and a quick
regression pass. **Linux is ready for Arun's check, with these known**, and the checklist below has moved to 64c9c16.

## Re-verification on 8dcf4d8 (10 Nov) — Foundation's patches 17–18

| Item | Result |
|---|---|
| B-28 | ✅ fixed |
| B-29 | ✅ fixed: the next file draws in 0.26–0.27 s, 6 of 6 |
| B-30 | ✅ the closed document is released (3–5 MB of heap left after a full collection). The memory gap after closing is recorded, not blocking |
| B-27 | Real CAD sheet 1 takes 5.6–6.9 s, sheets 2–5 take 3.4–5.6 s each (64c9c16: 10.5–13.5 s). The page answers in ≤ 0.39 s |

Memory with the real CAD file, app / WebKit, in MB:

| Point | Memory |
|---|---|
| Before opening | ~250 / 220 |
| 5 sheets | 1,400–1,490 / ~660 |
| +2 to +60 s after closing | 650–690 / ~600 |
| +90 s after closing | 360–580 / ~600 |

**Quick regression ✅**

| Case | Result |
|---|---|
| B-24 + B-08b Cancel | `.pdf`, `.xlsx` and `.docx`: "Opening…" in 0.3–0.4 s, Cancel at 10.0–10.3 s, Cancel closes the tab, and the next file opens |
| B-25 | Excel, Word and PDF errors follow WT-10 |
| Owner-password printing | User password: refused, 0 jobs. Owner password: 5 vector pages |
| Single instance | One window, 4 tabs |
| Drops | 2 tabs |
| Print | Byte-identical, vector |
| B-26 | Raw values, as decided (D-147; Sheets 2.0.4) |

No files are left in `/tmp`.

**Also seen:**
- Linux's render findings 1 and 2. A page-box jump made as sheet 1's drawing lands goes two sheets on, and the
  skipped sheet never draws (2 of 3 runs). This is with Foundation.
- CI x64 failed on UI step 36c (run 42723205272). arm64 passed and the packages were built. I couldn't reproduce
  the failure here; details are in BUGS.md.

**Where Linux stands.** The regression is clean, B-28, B-29 and B-30 are fixed, and drawing is about twice as fast
as on 64c9c16. Ready for Arun's check, with these known:
- B-27: sheets take seconds, not milliseconds.
- The memory gap after closing.
- Findings 1 and 2.
- A red x64 CI run.

## Sign-off — Linux d918161 (10 Nov) — superseded by bf60da9 below

**Build and CI.** Built from source. [CI run 42731544977](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42731544977)
is green on x64 and arm64; the red x64 36c from 8dcf4d8 is gone.

**Rendering, with a real A1 CAD drawing (not in repo)** (2 vCPU, no GPU):

| Item | Result |
|---|---|
| Sheet times (B-27) | Sheet 1 takes 4.7–4.9 s; each new sheet takes 2.9–4.9 s. The window answers in ≤ 0.22 s while sheets draw |
| Closing mid-render (B-29) ✅ | The next file draws in 0.26–0.28 s, 6 of 6 |
| Jumping to a page as sheet 1 lands (finding 2) ✅ | Lands on the right sheet, 3 of 3 |
| Paging back to a cancelled sheet (finding 1) ✅ | Every cancelled sheet draws when paged back to |
| Memory after closing (B-30) ⚠️ | Not back near the start (table below) |

Memory, app / WebKit, in MB:

| Point | Memory |
|---|---|
| Before opening | ~250 / 220 |
| 5 sheets | 1,830–1,960 / ~660 |
| First minute after closing | 565–680 / ~600 |
| 90–240 s after closing | 335–650 / ~600 |

So memory after closing is still not back near the start. The closed drawing's garbage outlives the relief passes,
and one more collection brings the app to ~300–335 MB. It's recorded and with Foundation, and it doesn't block (per
the coordinator).

**Quick regression ✅**

| Case | Result |
|---|---|
| B-24 + B-08b Cancel | `.pdf`, `.xlsx`, `.docx`: Cancel at 10.2–10.3 s, the tab closes, and the next file opens |
| B-25 | WT-10 wording with Details for Excel, Word and PDF |
| Owner-password printing | User password: refused, 0 jobs. Owner password: 5 vector pages |
| Single instance | One window, 4 tabs |
| Drops | 2 tabs |
| Print | Byte-identical |
| B-26 | Raw values (D-147) |

No files are left in `/tmp`.

**Ready.** Linux at d918161 is ready for Arun's check.
- Everything Linux-routed and shared is verified fixed: B-01 to B-25, B-28, B-29, and Linux's render findings 1 and 2.
- Deferred or by design: B-18 (D-133) and B-26 (D-147).
- Open, not blocking:
  - B-27: sheets take seconds; the fix is in the library's rasteriser.
  - B-30's memory gap after closing.
  - The library items B-08a, B-09a (library side) and B-11a.
- The real-machine checks above still need a real desktop: GPU, GNOME Wayland/KDE, a real printer, Files/Dolphin, and fractional scaling.

## Sign-off — Linux bf60da9 (10 Nov) — superseded by 90895ef below

**Build and CI.** Built from source. [CI run 42756482625](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42756482625)
is green on x64 and arm64. This replaces the d918161 sign-off above.

**With a real A1 CAD drawing (not in repo)** (2 vCPU, no GPU):

| Item | Result |
|---|---|
| Memory after closing (B-30) ✅ | App back to 267–270 MB 2 s after closing, against 247–250 MB before opening. See the table below |
| Page images by address (36d) ✅ | All 5 sheets are pixel-identical to d918161 (same hash for every pixel). Each page's markup drops from 2.7–4.4 MB to 964 characters. Zooming in and out keeps the image; nothing goes blank |
| Fast paging ✅ | The page answers in ≤ 0.10 s, and the landed page is drawn |
| Close mid-render (B-29) ✅ | The next file draws in 0.25–0.28 s, 6 of 6 |
| Cancelled sheets ✅ | A page-box jump lands on the right sheet, and cancelled sheets draw when paged back to |
| Sheet times (B-27, open, library) | Sheet 1 takes 5.8–6.4 s; each new sheet takes 3.6–5.7 s. The window answers in ≤ 0.09 s |

Memory, app / WebKit, in MB:

| Point | Memory |
|---|---|
| Before opening | ~250 / 220 |
| 5 sheets | 862–985 / ~595 (was ~1.9 GB) |
| 2–60 s after closing | 267–270 / ~585 |

WebKit's web process keeps ~365 MB more than at the start; that is recorded.

**Intermittent fresh-open stall (reported by Linux): not reproduced** in 32 fresh starts, opened four ways, 12 of
them under CPU load. I did catch its starting state: 115 % zoom, with sheet 1 as a portrait placeholder. It
sometimes outlasts the first draw before the view fits. The steps and numbers are in BUGS.md. It's with Foundation,
and it doesn't block.

**Quick regression ✅**

| Case | Result |
|---|---|
| B-24 + B-08b Cancel | `.pdf`, `.xlsx`, `.docx`: Cancel at 10.1–10.3 s, the tab closes, and the next file opens |
| B-25 | WT-10 wording with Details for Excel, Word and PDF |
| Owner-password printing | User password: refused, 0 jobs. Owner password: 5 vector pages |
| Single instance | One window, 4 tabs |
| Drops | 2 tabs |
| Print | Byte-identical |
| B-26 | Raw values (D-147) |

No files are left in `/tmp`.

**Ready.** Linux at bf60da9 is ready for Arun's check.
- Everything Linux-routed and shared is verified fixed: B-01 to B-25, B-28, B-29, B-30, and Linux's render findings.
- Deferred or by design: B-18 (D-133) and B-26 (D-147).
- Open, not blocking:
  - B-27: sheets take seconds; the fix is in the library's rasteriser.
  - The intermittent fresh-open stall.
  - WebKit's memory after closing.
  - The library items B-08a, B-09a (library side) and B-11a.
- The real-machine checks still need a real desktop.

## Sign-off — Linux 90895ef (11 Nov) — superseded by 7cd960c below

**Build and CI.** Built from source. [CI run 42862764236](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42862764236)
is green. This replaces the bf60da9 sign-off above.

| Check | Result |
|---|---|
| Fresh-open stall ✅ | Fixed. Real CAD file: 20 of 20 opens after a small PDF at a fixed zoom, and 16 of 16 fresh starts, drew sheet 1 (4.6–7.7 s) and fitted the view |
| Excel number formats (D-161) | `exact.xlsx`: ₹1,234.50 ✅, 12.50% ✅, date shown as 03-15-23 ⚠️ (Excel shows the system's short date; SH-L2). Text cells are exact. The stored value is on hover and in the value bar. **Time-only cells fail (B-31)** |
| CropBox (D-160) ✅ | Cropped pages show and print cropped; an uncropped page and an oversized CropBox show the MediaBox. Export as image not checked |
| Page images (36d) ✅ | All 5 real-CAD sheets pixel-identical to bf60da9 |
| 36c memory ✅ | App 251 → 936 → 267 MB (before, 5 sheets, after closing) |
| Close mid-render ✅ | Next file in 0.27–0.30 s, 6 of 6 |
| Quick regression ✅ | B-24 + B-08b, B-25, owner-password printing, single instance, drops, print |

**The two things to know**
1. **B-31, Excel time-only cells.** A cell holding a time with no date (say 6:00 PM) shows `########`, and the
   stored value offered on hover and in copy is wrong (-0.25 for 0.75). It's a known Chuvadi.Sheets item (SH-L1),
   and it looks worse on this head than on bf60da9.
2. **B-32, page rotation.** A PDF page's `/Rotate` is ignored on screen. It's not new on this head.

**Ready.** Linux at 90895ef is ready for Arun's check, with B-31 and B-32 known. Neither is Linux-specific.
- Open, not blocking: B-27 (draw speed, library), WebKit's memory after closing, the library items B-08a, B-09a
  (library side) and B-11a, and SH-L2 to SH-L6.
- The real-machine checks still need a real desktop.

## Sign-off — Linux 7cd960c (16 Nov): ready for Arun, with one thing to know (carried to 9a38f62 below)

**Build and CI.** Built from source. [CI run 42940105350](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42940105350)
is green. This replaces the 90895ef sign-off above. Details and numbers are in BUGS.md.

| Check | Result |
|---|---|
| M-27, marks by mouse (Mac S1) ✅ | Not on Linux. Rectangle and Text at 54–222 %, on an unrotated and a `/Rotate 90` page: 0 px off on screen, 1–3 pt off in the saved file |
| B-32, `/Rotate` on screen ✅ | Fixed for 90, 180, 270; vector, cropped and heavy raster pages. The real A1 CAD drawing's sheets (not in repo; `/Rotate 270`) now show landscape |
| Rotated pages in print (Mac's M-26) ✅ | Not clipped: all four pages print whole |
| Excel grid ✅ | Widths, heights, merges, hidden rows, columns and sheets, right-to-left, gridlines and zoom match the file; Find works on the stored value and the shown text |
| Excel time-only cells ✗ | **B-31 still open** (library) |
| Text files ✅ | Windows-1252 reads right; UTF-8 unchanged |
| Start-up mark ✅ | Never a blank window; no light flash in the dark theme; gone when the app shows |
| Pinch | Can't be made on this runner. Ctrl+scroll zooms only the page |
| Real CAD file and quick regression ✅ | Memory 249 → 937 → 265 MB; B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, CropBox |

**The one thing to know: B-31.** An Excel cell holding a time with no date (say 6:00 PM) shows `########`, and the
stored value offered on hover and in copy is wrong (-0.25 for 0.75). It is a Chuvadi.Sheets item (SH-L1).

**Ready.** Linux at 7cd960c is ready for Arun's check, with B-31 known.
- Open, not blocking: B-27 (draw speed, library), WebKit's memory after closing, the library items B-08a, B-09a
  (library side) and B-11a, and SH-L2 to SH-L6.
- For a real machine: a trackpad pinch, marks under display scaling other than 100 %, start-up timing, and the
  real-machine checks above.

## Sign-off — Linux 9a38f62 (16 Nov) — superseded by 1e9d45a below

9a38f62 has the same app code as 7cd960c (it adds a UI test and build-log notes), so the 7cd960c sign-off above
stands in full. [CI run 43744136829](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/43744136829) is green.

Checked again on this head:

| Check | Result |
|---|---|
| Marks after a pinch ✅ | Rectangle and Text at 55, 100 and 150 % reached by pinch steps, unrotated and `/Rotate 90` pages: exactly under the pointer on screen, within 1–3 pt in the saved file |
| Pinch itself ✅ (test verb only) | Zooms the page both ways; bars don't scale; nothing happens on Home |
| Quick regression ✅ | B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**Ready**, with B-31 (Excel time-only cells) known. A real trackpad pinch still needs a real machine.

## Sign-off — Linux 1e9d45a (16 Nov, patch 27) — superseded by ac90d94 below

| Check | Result |
|---|---|
| Marks after a pinch ✅ | Rectangle, Text and Draw at 55, 100 and 150 % reached by pinch steps, unrotated and `/Rotate 90` pages: exactly under the pointer on screen, within 1–3 pt in the saved file |
| Pinch ✅ (test verb only) | Zooms a PDF page, the Excel grid and the Word view both ways; the bars never scale; nothing happens on Home |
| Quick regression ✅ | B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**Two notes**
- I built my test copy with SDK 10.0.114, with the repo's new `global.json` (10.0.403) set aside, because this
  runner has no room for another SDK. CI uses the pinned SDK.
- [CI run 43750913193](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/43750913193) on 1e9d45a is green, and Arun's checklist below uses its package.

**Ready**, with B-31 (Excel time-only cells) known. A real trackpad pinch still needs a real machine.

## Sign-off — Linux ac90d94 (16 Nov, patch 28) — superseded by b0e5608 below

| Check | Result |
|---|---|
| Marks after a pinch ✅ | 18 marks at 55, 100 and 150 %, unrotated and `/Rotate 90` pages: exactly under the pointer on screen, within 2–3 pt in the saved file |
| Pinch ✅ (test verb only) | Zooms a PDF page, the Excel grid and the Word view both ways; the bars never scale; nothing happens on Home |
| Patch 28 ✅ | Find highlights the word where it is shown on turned pages; Fit page fits turned pages; Ctrl+F opens Find in Excel; Find matches in hidden rows and columns are named above the sheet |
| Quick regression ✅ | B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**Two notes**
- My test copy is built with SDK 10.0.114, with `global.json` (10.0.403) set aside. CI uses the pinned SDK.
- [CI run 43764387511](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/43764387511) on ac90d94 is green, and Arun's checklist below uses its package.

**Ready**, with B-31 (Excel time-only cells) known. A real trackpad pinch still needs a real machine.

## Sign-off — Linux b0e5608 (16 Nov, patch 29) — carried to fc20516 below

| Check | Result |
|---|---|
| Marks kept with the tab ✅ | Each tab keeps exactly its own marks, in place, through tab switches, Read and back, and a zoom change |
| Ask before closing ✅ | A tab's x, Close all, Close inactive, Alt F4 and the title bar's close all ask Save / Save as… / Discard / Cancel when marks are unsaved, and never when there are none. Cancel and Escape keep everything; Discard leaves the file byte-identical; Save and Save as… write the mark where it was drawn; two files are asked one at a time, then the app exits |
| Excel resize by dragging ✅ | Columns and rows resize on screen; cell text and the file are unchanged; closing asks nothing; reopening shows the file's own sizes |
| Excel sheet pager ✗ | **B-33: the title bar's sheet arrows and number box still don't change the sheet on Linux** |
| Quick regression ✅ | Marks after a pinch, pinch, patch 28 checks, B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**The two things to know**
1. **B-33, Excel sheet pager.** In the title bar, Next and Previous do nothing, and typing a sheet number changes the
   number but not the sheet. The sheet tabs at the bottom work. Patch 29 lists this as fixed; on Linux it isn't.
2. **B-31, Excel time-only cells** (library): unchanged.

**Notes**
- My test copy is built with SDK 10.0.114, with `global.json` (10.0.403) set aside. CI uses the pinned SDK.
- [CI run 43841811974](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/43841811974) on b0e5608 is green, and Arun's checklist below uses its package.

**Ready for Arun's check**, with B-33 and B-31 known. Neither touches the data in a file.

## Sign-off — Linux fc20516 (16 Nov, patch 30) — superseded by b08b0e5 below

[CI run 43910045202](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/43910045202) is green, and
Arun's checklist below uses its package. My test copy is built with SDK 10.0.114 (`global.json` set aside).

| Check | Result |
|---|---|
| A pinch in Mark leaves no mark ✅ | With Rectangle, Draw or Text selected, a pinch zooms the page and adds nothing |
| Patch 29 again ✅ | Marks kept with the tab; ask before closing on every way of closing; Excel resize by dragging |
| Excel sheet pager ✗ | **B-33 still open** on this head (the fix is in Foundation's patch 31, not merged here yet) |
| Quick regression ✅ | Marks after a pinch, pinch, patch 28 checks, B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**The two things to know:** B-33 (the title bar's sheet arrows and number box don't change the Excel sheet; the
sheet tabs work) and B-31 (Excel time-only cells, library). Neither touches the data in a file.

**Ready for Arun's check**, with B-33 and B-31 known.

## Sign-off — Linux b08b0e5 (16 Nov, patch 31) — superseded by 3c83e7a below

| Check | Result |
|---|---|
| Excel sheet pager (B-33) ✅ | Fixed: Next, Previous and a typed sheet number change the sheet, from Home, after a PDF tab, on a second workbook and back |
| Encoding picker ✅ | A Windows-1252 text file reads right on Automatic; read as UTF-8 the card says how many bytes don't fit; back to Automatic it reads right; the file's bytes never change |
| Patch 29 and 30 again ✅ | Marks kept with the tab; ask before closing; Excel resize; a pinch in Mark leaves no mark |
| Quick regression ✅ | Marks after a pinch, pinch, patch 28 checks, B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**The one thing to know:** B-31, Excel time-only cells (library), is unchanged.

**Notes**
- My test copy is built with SDK 10.0.114, with `global.json` (10.0.403) set aside. CI uses the pinned SDK.
- [CI run 43918822871](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/43918822871) on b08b0e5 is green, and Arun's checklist below uses its package.

**Ready for Arun's check**, with B-31 known.

## Sign-off — Linux 3c83e7a (17 Nov, build log 62) — superseded by ca415af below

| Check | Result |
|---|---|
| Sign-out or shutdown with unsaved work (D-194, first part) ✅ | With a stand-in for the desktop: the lock is in place before the desktop gets its answer, the window asks Save / Save as… / Discard / Cancel, Cancel keeps the mark and the lock, Save writes the file and the app exits. Works through the portal and through the GNOME session manager; with no session bus the app starts and behaves as before |
| Two small findings | **B-34** (S3): after a held sign-out is cancelled and the work is then saved or discarded, the lock stays until the next notice. **B-35** (S4): a lock the desktop refuses is counted as held. Neither loses work |
| Patch 29, 30 and 31 again ✅ | Sheet pager, encoding picker, marks kept with the tab, ask before closing, Excel resize, a pinch in Mark leaves no mark |
| Quick regression ✅ | Marks after a pinch, pinch, patch 28 checks, B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**The two things to know**
- **D-194 is a first part.** The lock is taken when the desktop says the session is about to end, not when the
  mark is drawn. A desktop that gives no such notice (GNOME's session manager without a portal) is not held yet;
  that comes with patch 32. And no desktop session runs here, so what GNOME and KDE actually show on Log Out,
  Restart and Power Off is for Arun's laptop (item 7 below).
- **B-31**, Excel time-only cells (library), is unchanged.

**Notes**
- My test copy is built with SDK 10.0.114, with `global.json` (10.0.403) set aside. CI uses the pinned SDK.
- [CI run 44119798714](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44119798714) on 3c83e7a is green, and Arun's checklist below uses its package. I also ran that package itself against the stand-in desktop: it asks for the session monitor and answers the notice.
- Tools: `tools/t_session.py`, `tools/fake_desktop.py` (test only). Details and options for B-34 and B-35 are in `BUGS.md`.

**Ready for Arun's check**, with the D-194 limits and B-31 known.

## Sign-off — Linux ca415af (18 Nov, build log 63, patch 32) — superseded by 87e3dc9 below

| Check | Result |
|---|---|
| D-194 finished ✅ | The sign-out lock is taken when work becomes unsaved, not only at the desktop's notice, and given up when it is saved or discarded (B-34 fixed). A lock the desktop refuses is not counted, and the GNOME session manager is asked instead (B-35 fixed). This works through the portal and through GNOME |
| Patch 32 ✅ | Bookmark edits and redaction areas stay with the file and are asked about on close; ten redaction areas in a row are all kept; Arrange is asked about at app close, before the files with marks; Find's current match never sits under the Find bar |
| Patch 29, 30 and 31 again ✅ | Sheet pager, encoding picker, marks kept with the tab, ask before closing, Excel resize, a pinch in Mark leaves no mark |
| Quick regression ✅ | Marks after a pinch, pinch, patch 28 checks, B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**The one thing to know:** B-31, Excel time-only cells (library), is unchanged. And what GNOME and KDE actually
show on Log Out, Restart and Power Off still needs Arun's laptop (item 7): no desktop session runs here.

**Notes**
- My test copy is built with SDK 10.0.114, with `global.json` (10.0.403) set aside. CI uses the pinned SDK.
- [Linux CI run 44156738516](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44156738516) on ca415af is green, and Arun's checklist below uses its package. The package itself answers the stand-in desktop's sign-out notice.
- Tools: `tools/t_patch32.py`, `tools/t_session.py`, `tools/fake_desktop.py` (test only). Details are in `BUGS.md`.

**Ready for Arun's check**, with B-31 known.

## Sign-off — Linux 87e3dc9 (18 Nov, build log 64, patch 33): ready for Arun, with two things to know (carried to 88d3a47 below)

| Check | Result |
|---|---|
| Patch 33: holds until the libraries are updated (D-198, D-200) ✅ | Redaction is greyed and says it comes back. Signatures show what they state, with no verdict. Merge, Split and Arrange's Bind each ask first and name what each file will lose, and the results lose exactly that. Excel's conditional colours are not drawn, and a sheet that has them says so |
| One small finding | **B-36** (S4, shared): "Save redacted copy" is still enabled in Protect; a click does nothing but show the held message |
| Patch 32 and D-194 again ✅ | Bookmarks and Arrange asked about on close; Find never under its bar; the sign-out lock follows the unsaved work on the portal and on GNOME |
| Patch 29, 30 and 31 again ✅ | Sheet pager, encoding picker, marks kept with the tab, ask before closing, Excel resize, a pinch in Mark leaves no mark |
| Quick regression ✅ | Marks after a pinch, pinch, patch 28 checks, B-24 + B-08b, B-25, owner-password printing, single instance, drops, print, `/Rotate` |

**The two things to know**
- **What's held is held on purpose:** redaction, signature verdicts and Excel's conditional colours come back
  when Phase 2 takes the patched libraries. Each page operation asks first in the meantime.
- **B-31**, Excel time-only cells (library), is unchanged.

What GNOME and KDE actually show on Log Out, Restart and Power Off still needs Arun's laptop (item 7).

**Notes**
- My test copy is built with SDK 10.0.114, with `global.json` (10.0.403) set aside. CI uses the pinned SDK.
- [Linux CI run 44169643909](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44169643909) on 87e3dc9 is green, and Arun's checklist below uses its package.
- Tools: `tools/t_patch33.py`, `tools/t_patch32.py`, `tools/t_session.py` (test only). Details and the options for B-36 are in `BUGS.md`.

**Ready for Arun's check**, with the holds, B-36 and B-31 known.

## Sign-off — Linux 88d3a47 (18 Nov): carried from 87e3dc9, the app is unchanged (superseded by 52e3482 below)

The two commits after 87e3dc9 don't touch the app.
- **ecd0ee5** adds a CI job for Foundation's parse-process bench. It runs only for a commit whose message holds
  `[parse-bench]` and puts nothing into the package. It also adds the script that makes the bench's files.
- **88d3a47** adds the bench's numbers to `docs/linux/D-198-PARSE-HELPER-LINUX.md`.

`git diff 87e3dc9 88d3a47` changes nothing under `src/`, `tests/` or the packaging, so the 87e3dc9 results above
stand and nothing needed rebuilding or re-testing. 88d3a47 is docs only and has no CI run of its own; the
package is from the Linux run on ecd0ee5,
[run 44253736500](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44253736500), green: both
package builds and both bench jobs passed.

**Ready for Arun's check**, with the holds, B-36 and B-31 known (as for 87e3dc9).

## Sign-off — Linux 52e3482 (18 Nov, build log 65, D-205): ready for Arun, with B-37 to know (superseded by bda022c below)

d8e5f7f (D-205, advisory item 2i): Chuvadi prints only through a CUPS server on this computer. A print server on
another machine, named in `CUPS_SERVER` or `client.conf`, is refused before anything is sent to it and before
GTK's dialog opens.
- The head's `remote-cups-test.py` passes all 5 cases: `localhost:8631` still prints, and another machine named
  either way is refused in 0.0 s, with no dialog and nothing sent.
- My probe (`tools/t_d205.py`, with a stand-in CUPS on this machine's non-loopback address) confirms the refusal
  for plain names, IP addresses and underscore names. **B-37 (S3, Linux):** a name the app can't read, such as
  `192.0.2.2:631x`, is taken as this computer, while GTK's dialog (libcups) reads it as port 631 and lists the
  other machine's printers (51 requests). No job reached it. With `[192.0.2.2]` the app shows a raw .NET message.
  Options are in `BUGS.md`; I'd take A (fail closed).
- Regression is the same as 87e3dc9: D-194, patch 32 and patch 33 holds, marks, pinch, pager, encoding, crop,
  final, multi, drag and print.
- [Linux CI run 44321921431](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44321921431) on
  52e3482 is green (x64 and arm64), and Arun's checklist below uses its package.

**Ready for Arun's check**, with the holds, B-31, B-36 and B-37 known. B-37 only matters on a computer set to print
through another machine's print server.

## Sign-off — Linux bda022c (18 Nov, build log 66, patch 34): ready for Arun, with B-37 to know

Patch 34 merged (5e63202). Re-built and re-tested in full:
- **B-36 verified fixed**: "Save redacted copy" is greyed with Redaction's reason, which shows on hover and on a
  click, and it saves nothing. Redaction stays held.
- **D-203**: closing with changed desks in Arrange asks "Keep what you arranged?". Save keeps the desks for the
  next start with no file dialog. Checked across real restarts: the desks come back, closing with them unchanged
  doesn't ask, and Discard clears them.
- **AT-24**: a match at the foot of a page taller than the view lands on screen on its own page, 10 of 10.
- D-205 print, D-194, patches 32 and 33, and the rest of the regression are the same as 52e3482. B-37 is unchanged.
- [Linux CI run 44345600360](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44345600360) on
  bda022c is green (x64 and arm64), and Arun's checklist below uses its package.

**Ready for Arun's check**, with the holds, B-31 and B-37 known.

## Sign-off — Linux aed5c65e (30 Nov, build log 67, patch 35 with D-223) — superseded by 5133b4b3 below

Patch 35 merged (41e5285 = Reader main 4ffd755, with D-223). Re-built and re-tested in full, plus patch 35 by hand
(`t_patch35.py`, files read back with `inspect35.py`):
- **Same lock in, same lock out (D-207, D-210)**: a file with an open password, saved into after the permissions
  password is given, keeps exactly its lock (AES-128 and AES-256). A wrong password is refused and nothing is
  written. Save as with only the open password keeps the open password, cipher and permissions, with a new
  permissions password.
- **No silent saves**: Close and the window's close ask first, and Discard leaves the file byte for byte. A file
  changed or moved on disk after the marks began is never saved over: Save stops, says why and offers Save as.
  Viewing an unlocked file changes nothing.
- **D-223**: a new file from locked pages keeps the lock, and when the sources are locked in different ways
  Arrange asks which.
- **New bugs, all shared Ui:** B-38 (S2): a file whose permissions forbid changes can't be marked, because the
  password field it asks for can't be typed into (nothing is written). B-39 (S3): Save as's note that the copy has
  a new permissions password isn't seen. B-40 (S3): the Excel sheet pager walks into a hidden sheet while hidden
  sheets are off.
- The regression, AT-24 and D-205 print are the same as bda022c, apart from patch 35's intended changes. B-37 is
  unchanged.
- [Linux CI run 46452170070](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/46452170070) on
  aed5c65e is green (x64 and arm64), and Arun's checklist below uses its package.

**Ready for Arun's check**, with the holds, B-31, B-37, B-38, B-39 and B-40 known. B-38 fails safe: such a file
still opens and reads, and nothing is written to it; it just can't be marked yet.

## Sign-off — Linux 5133b4b3 (1 Dec, build log 68, patch 36) — carried to b39de149 below

Patch 36 merged (13c25c3 = Reader main 666d28f). Re-built and re-tested in full, plus patch 36 by hand
(`t_patch36.py`, files read back with `inspect35.py`):
- **B-38 fixed**: a file whose permissions forbid changes takes its permissions password in Mark's card. A wrong
  one is refused, and with the right one the mark saves into the file with the same lock.
- **B-40 fixed**: with hidden sheets off, the sheet arrows, the number box and the outline skip hidden sheets.
  Left over: the counter still says "/ 4" (B-41, S4).
- **B-39 partly fixed**: after Save as with a shape, the note about the new permissions password is seen. With a
  text box just typed it is still lost in most tries: when the window gets focus back, the text box is selected
  again and the note is wiped (S3; options in `BUGS.md`).
- **AT-33**: Tamil or emoji in a mark or a watermark is refused before any save dialog, and nothing is written.
- **WT-32**: a file still locked with an open password stops Merge at once with "…Open and unlock it first…".
- **D-225 (1)**: headers and footers are held. The stamp card says they come back, and Arrange's Footer button is
  greyed and gives the reason. Watermarks still save.
- **D-225 (2)**: Merge, Split and Bind ask for the permissions password first for a file that forbids assembling
  pages. A wrong one asks again, and Cancel or Escape writes nothing. The new file keeps the lock.
- **AT-34 via P-11**: nothing changes on Linux (the host adds nothing), and the saves into the file behave as
  before. **D-227** is phone-only and doesn't apply to the Linux desktop.
- The regression, AT-24 and D-205 print are the same as aed5c65e, apart from patch 36's intended changes. B-37 is
  unchanged.
- [Linux CI run 46567992386](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/46567992386) on
  5133b4b3 is green, and Arun's checklist below uses its package.

**Ready for Arun's check**, with the holds, B-31, B-37, B-39 (text box) and B-41 known.

## Sign-off — Linux b39de149 (1 Dec, build log 69, patch 37): carried from 5133b4b3

Patch 37 merged (5266b15 = Reader main e2c5f7d): on the portal, a session file never opens a path (WT-34, D-230).
On the desktop every host keeps trusting a session file's own paths. I checked this on a `-p:UiTest=true` build
of b39de149 (`t_patch37.py session`):
- Arrange's Save session… still writes the sources' paths.
- Open session… still brings the desks back.
- A moved file is skipped and named.
- Arrange's restart, Bind and D-225 (2) checks are unchanged.

After the disk clean-out the full regression was re-run on this app (1 Dec): the same as 5133b4b3; see
`BUGS.md`. Everything else in 5133b4b3's sign-off stands.

**Ready for Arun's check**, with the holds, B-31, B-37, B-39 (text box) and B-41 known. b39de149's Linux CI run
failed on ARM64 only (a timing fault in the Linux chat's UI test step 15, fixed in d42208bc, which changes nothing
else). The sign-off carries to d42208bc, whose Linux CI run is green on x64 and ARM64, and the checklist below uses
its package.

## Sign-off — Linux eaa1804e (3 Dec, build log 70–72, patch 38: files are read in the engine)

Patch 38 merged (fe0e6706 = Reader main 6ca4c94, D-238): PDFs are opened and drawn in a separate engine process. The
Linux host registers `LinuxParseEngineHost`, which starts each engine from its own thread so the parent-death signal
can't fire early. e923bc2c also fixes B-43's Linux side. eaa1804e adds only a doc to a8fb5037.

Checked on a `-p:UiTest=true` build of eaa1804e (`/home/claude/uitest30`). Outputs are `/home/claude/mk/out/30-*.txt`.
- **The engine:**
  - it's the app's child, with a 1 GB heap cap (`DOTNET_GCHeapHardLimit=40000000`, hex) and 16 MB stacks;
  - `CHVD_NO_ENGINE=1` reads in the app as before.
- **Crash checks:** `t_patch38.py` kills, freezes or overloads the engine; all pass:

  | Check | Result |
  |---|---|
  | The engine killed while a file opens | The bar in 0.11–0.13 s ("This file stopped Chuvadi's reader. Your marks and changes are kept. The reader stopped while reading it."), with Try again and Close the file. The other tab keeps working; switching back doesn't reopen; Try again draws it in 0.7 s; the next file opens |
  | The same file stopped again | "This file stops the reader each time. It may be damaged or made to attack the reader." |
  | The engine killed while a page draws | The banner in 0.23 s; the pages already drawn stay; Try again draws again in 0.4 s |
  | The engine frozen | "It took too long." at 30.4 s (the limit is 30 s); the other tab works |
  | The deflate bomb | "It needed too much memory." The engine peaks at 747 MB under its 1 GB cap and stays; the app stays at 278 MB (4.85 GB before the engine) |
  | Three deaths in a minute | The next engine waits 3.9 s; the app stays usable |
  | The app killed | Its engine goes at once |
  | The synthetic files (`mkcrash.py`) | All open or are refused cleanly in the same engine. The exception is k11, the deep form-field tree, which still takes the app to 4.0–4.9 GB and crashed it once in three: **B-42**, the signature check outside the engine |
  | 400 pages scrolled | 24 drawn pages kept; app at most 504 MB; engine 47 → 107 MB |

- **B-43 on Linux: fixed.** The first Markdown file's link now asks "Open … in your browser?", and nothing opens until
  Open. A failing opener now says "Couldn't open …". The Markdown view's missing handler, the shared root, is
  Foundation's.
- **Full regression:** the same as d42208bc, apart from timings and dictionary order. That covers session end,
  patches 29, 32, 33, 35, 36 and 37, the pager, encoding, pinch, marks, crop, multi, drag, print, D-205, B-37 and AT-24
  `findfoot`. Also unchanged: Press keeps the lock, and HO33's PDF gap (S4).
- **CI:** Linux run 46990851134 on a8fb5037 (the app of eaa1804e). Everything passes except the full UI pass, which is
  127/129 on both x64 and ARM64. The two fails are 36a (page 400 after fast paging; Foundation's
  `PROPOSAL-engine-keep-near`) and 36b (after closing a drawing mid-render, the next file waits for the engine).
  Both are shared engine findings with Foundation, not Linux faults, so the package below is from this run.

**Ready for Arun's check**, with the holds, B-31, B-37, B-39 (text box), B-41 and B-42 known, and with 36a/36b as above.

**Carried to c0bff359 (3 Dec, build log 73: B-37 fixed) and 84e3cbe0 (docs).** A print-server name the app can't read
is now refused before the dialog: "This computer's print-server setting ("…") can't be read, so Chuvadi won't print
through it."
- `t_d205.py`: all nine names (CUPS_SERVER and client.conf, with Print pressed too) are refused, with no dialog and 0
  requests to the other machine. Before the fix, `192.0.2.2:631x` opened GTK's dialog and sent 51–52 requests.
- `remote-cups-test.py`: 7/7.
- The full regression on a `-p:UiTest=true` build of c0bff359 (`/home/claude/uitest31`, outputs
  `/home/claude/mk/out/31-*.txt`) is the same as eaa1804e, and `t_patch38.py engine`/`crash` are unchanged.
- **Package:** c0bff359's Linux CI run 47014428000 built no x64 package. Its x64 job stopped in the unit tests, on
  Foundation's single-instance test beside the engine tests (Linux's finding 6). ARM64 is 127/129, with 36a/36b. So
  the checklist below first stayed on run 46990851134's package. **Update 3 Dec 05:55 UTC:** Linux re-ran it
  (run 47014428000, attempt 2): the unit tests passed and both x64 packages were built and checked, with the same
  127/129 UI pass (36a, 36b). The checklist below now uses that package, which has the B-37 fix. The sign-off is
  carried to dcdad459 (docs only: Linux's morning note) and 4977b938 (docs and the man page's UNSAVED WORK section;
  the app is unchanged), and b07d9422 (docs). Superseded by 08950d89 below.

## Sign-off — Linux 08950d89 (4 Dec, build log 75–76, patches 39–43: Reader main 38c40fe)

677191f3 merged Reader main c3d8452 (patches 39–42, D-241 to D-244) and added AR59's error log; 08950d89 merged
38c40fe (patch 43, D-246) in its place, with the NEW-1 and AT-46 host lines. Checked on a `-p:UiTest=true` build of
08950d89 (`/home/claude/uitest32`). Outputs are `/home/claude/mk/out/32-*.txt`; the targeted 39–42 checks on 677191f3
are in BUGS.md.

- **Full regression: the same as c0bff359,** apart from timings and dictionary order, except for the changes below.
  That covers session end, patches 29, 32, 33, 35, 36 and 37, the pager, encoding, pinch, marks, crop, multi, drag,
  print, D-205, B-37, the links (B-43), the narrow window, Press keeping the lock, and `findfoot`.
- **Fixed and closed:**
  - **B-41:** the sheet counter counts only the sheets you can see ("sheet / 2"), and the number box clamps to them.
  - **B-39:** after Save as with a text box just typed, the line about the copy's new permissions password stays;
    3 runs of 3, through Escape, a desk click and a second Save as.
  - **B-42:** the deep form-field file (k11) leaves the app at 275–277 MB in 3 runs of 3 (it took it to 4.0–4.9 GB,
    with a crash in 1 of 3). The signature check runs in the engine, which peaks at about 1,080 MB and stays up.
    All `mkcrash.py` files now open or are refused cleanly, the first tab still works.
  - **HO33's PDF gap:** a PDF still opening when the app dies comes back held at the next start ("Chuvadi closed
    while opening this file last time…", with Open it anyway).
- **Changed as intended:** D-232 "Saved → <file>" for Save, Save as and Bind; AT-45: Merge, Split and Bind ask
  "The new file will not have everything" only when a file loses something (bookmarks, page labels, language,
  layers), and plain or restricted files go straight on.
- **Engine steps 2 and 3:** Word and Excel are read in the engine. A file that never delivers shows its card after
  29.2–30.4 s ("It took too long." under Details); a killed engine shows it in 0.22 s; the PDF tab keeps its pages;
  Press's own engine killed mid-job ends Press with a message and leaves the viewing engine and the pages alone.
- **The engine blames only the file it was reading (CR21, patch 39).** If the engine dies while a file is still waiting
  its turn, that file opens again quietly on the new engine; the bar comes when the file's own request is the one in
  flight (a second kill brings it at once). `t_patch38.py crash`/`again` assumed the first; I'll change them to kill
  until the file's own request is cut.
- **CI:** Linux run 47216230328 on 08950d89: UI pass 129/130 on x64. 36a and 36b now pass; only 34f fails (the
  Details for engine-read files, Linux's proposal with Foundation).
- **Found (BUGS.md, with options):**
  - **B-45 (S3):** while one Word, Excel or text file's read is stuck (a file that never delivers, such as a hung
    network share), every other file, PDFs included, waits up to 30 s; closing the stuck tab doesn't free it.
  - **B-46 (S4):** Press failed with "One or more errors occurred. (Broken pipe)" in 2 runs of 7 when its engine was
    killed mid-job, instead of "The reader stopped while reading it."
  - **B-44 (S4)** is unchanged: the Word, Excel and text card has no Try again.

## Sign-off — Linux 4bf8001d (25 Dec, patch 49, Reader main b3edb68)

4bf8001d merged Reader main b3edb68 (patch 49, D-261). Checked on a `-p:UiTest=true` build of it (`/home/claude/uitest39`),
outputs `/home/claude/mk/out/39-*.txt`.
- **Full regression (77 parts, `tools/regress.sh 39`) against 3a72b96f's build (38):** the same, apart from timings and
  order. Four parts differed once and were back on a second run: final (B-25's card read too early), p35-silent (the
  app didn't answer once), p36-at33 (one Tamil letter lost in typing), p38-hang (the stopped bar landed at 30.3 s, on
  the test's 30 s limit). Plus the usual noise: p38-synth's quick per-file read, a window id, session-portal.
- **B-49 fixed** (`tools/t_patch48.py wt40`): Word's Find after a search, Escape and Ctrl F comes back with "docx"
  selected (0–4); typing replaces it. The PDF's Find still does (0–3).
- **N-9 (b) works** (new `tools/t_patch49.py n9b`): dragging over a Word file's text selects it ("See the docx test page
  for more."), and Ctrl F fills Find with it, selected (0–32). On 38 nothing could be selected (user-select none).
- **Engine and recovery parts, 3 runs each** (finding 9 is a Foundation-test flake to watch): p38-crash, p38-again,
  p38-engine, p38-vkill, recover-reopen, recover-repeat: 3 of 3 each, the app alive, no tracebacks.
- **CI:** Linux run 51653127228 on 4bf8001d: 132/132 on all four (Ubuntu 24.04 and 26.04, x64 and ARM64).

## Sign-off — Linux 3a72b96f (22 Dec, patch 48, Reader main a14b137)

a867c2be merged Reader main a14b137 (patch 48, D-258, D-259); 3a72b96f adds only docs. Checked on a `-p:UiTest=true`
build of 3a72b96f (`/home/claude/uitest38`), outputs `/home/claude/mk/out/38-*.txt`.
- **Full regression (77 parts, `tools/regress.sh 38`) against 6b8f4463's build (37):** the same, apart from timings and
  order. The four differences are noise, as on 37: p38-synth's quick per-file reading (which file shows "Opening…" or
  the damaged-page line moves between runs; the engine never restarts, the app stays alive), a window id, and
  session-portal's occasional extra request-close.
- **36c fixed (finding 8, B2):** the CI's own 36 steps run here (`UITEST_ONLY=36`): app 461 → 302 MB 30 s after
  closing the CAD drawing, 3 relief passes (37: 548 → 555 MB, 0); the engine 528 → 71 MB. Opened on its own after a
  small PDF (`t_patch47.py c36`, now drawing every sheet as the CI does) the drawing adds only ~30 MB to the app: under
  both lines, so no relief, by design; ~45 MB stays.
- **WT-40 fixed in the PDF's Find** (`tools/t_patch48.py wt40`): Ctrl F after a search reopens with the words selected
  (0–3); typing replaces them. The Word viewer's Find opens empty after Escape, as before: B-49 (S4), options below.
- **Patch 44 and recovery still hold:** B-44 (quiet reopen this run, CR21), E-1 (the bomb refused, 1.5 GiB limit), all
  four `recover-*` parts.
- **CI:** Linux run 50998909246 on a867c2be: 132/132 on all four (Ubuntu 24.04 and 26.04, x64 and ARM64).

## Sign-off — Linux 155777c8 (21 Dec, patches 46 and 47, Reader main 263d085)

983affa2 merged Reader main 263d085 (patches 46 and 47, D-253, D-255) and 9e998b0b is Linux's side of them; 6b8f4463,
cf4f5ded and 155777c8 change only docs and the UI test script. Checked on a `-p:UiTest=true` build of 6b8f4463
(`/home/claude/uitest37`), outputs `/home/claude/mk/out/37-*.txt`.
- **Full regression (77 parts, `tools/regress.sh 37`) against c0c9f6ca's build (36):** the same, apart from timings and
  order, except the intended changes (N-8, AT-49 below). Every other difference went away on a second run or was my
  harness: p38-engine's second launch sometimes found no display because the first Xvfb still held :83 (36 too, 2 of
  4); `t_patch38.py` now waits for it (5 of 5). p38-scroll's peak memory (633–653 MB) is the same on 36 and 37 today.
- **Patch 47:** **N-8 fixed** (Ctrl F with a selection puts it in the box selected, typing replaces it, Enter finds
  1/1); **AT-49 fixed** (the command bar also has autocapitalize and autocorrect off); **M-36 holds** (typing straight
  after Ctrl F lands whole, 3 of 3). **36c not fixed:** after closing the A1 CAD stand-in the app keeps ~70 MB and
  no relief pass runs (0), the same as 36; the engine gives its memory back (675 → 68 MB). Same as Linux's own
  measurement (finding 8 updated for Foundation, 155777c8); not a new bug.
- **Patch 46 on the desktop** (`tools/t_patch46.py`): the Settings footer still reads "Changes save automatically",
  and a preferred name typed in Settings shows in the greeting and survives a restart.
- **Patch 44 and page recovery still hold:** B-44's card with Try again (and the quiet reopen, CR21), B-45, E-1 (data
  limit 1.5 GiB; the memory bomb refused), and all four `t_recover.py` parts.
- **CI:** Linux run 50780533959 on 155777c8: 132/132 on all four (Ubuntu 24.04 and 26.04, x64 and ARM64). (9e998b0b's
  run had no 24.04 x64 package: its package install timed out; 26.04 x64's typed-password step, since fixed in
  cf4f5ded.) The checklist below uses 24.04 x64.

## Sign-off — Linux c0c9f6ca (14 Dec, build log 77–80: page recovery, patch 44, patch 45)

10f1b336 brought the page recovery (BUG-21/BUG-25 as on Windows); 73ecaf92 merged Reader main 5b1efb8 (patch 44,
D-250); b32199e7 merged 172d177 (patch 45, D-252); c0c9f6ca adds only UI-test hooks and CI (Ubuntu 26.04). Checked on a
`-p:UiTest=true` build of b32199e7 made with no NuGet flag (`/home/claude/uitest36`), outputs `/home/claude/mk/out/36-*.txt`.
- **Full regression (77 parts, `tools/regress.sh 36`) against the 43616ff7 baseline:** the same, apart from timings
  and order, except the intended changes (patch 44's viewer cards with Try again and no marks line, WT-29's "nothing is
  left out", the deep `k2` file now drawing) and my own setup notes in BUGS.md.
- **Fixed and closed:** B-44, B-45, B-46 (7 of 7 on 73ecaf92, 6 of 6 on b32199e7), B-47 (builds with no flag), 34f;
  **E-1 in** (the engine's data limit is 1.5 GiB). Patch 45: AT-49 fixed, WT-29 fixed, WT-33 holds.
- **Page recovery** (`tools/t_recover.py`, buttons pressed with the mouse): the panel, Reopen with the tabs and an
  unsaved mark kept, the repeat advice, Close Chuvadi's native question (Cancel / Close and lose), and "isn't
  responding" with Keep waiting. All pass.
- **Found:** B-48 (S4): a Word/Excel/text file that times out says it may be open in another app or not readable; the
  real reason (the drive or share isn't answering) is only under Details, and there is no Try again.
- **CI:** Linux run 49239996503 on c0c9f6ca: Ubuntu 24.04 ARM64 132/132; 24.04 x64 131/132 (36c, Linux's finding 8 for
  Foundation: memory kept after closing the drawing); 26.04 x64 125/132 and ARM64 also failing, mostly window steps on
  the new 26.04 images (restore, minimise, button layout, Alt F4), plus a save-as wait and a typed password: Linux's
  to triage. The checklist below uses 24.04 x64.

## Arun's check — Linux 4bf8001d (patches 39–49, Reader main b3edb68, page recovery)

**Get the package.** GitHub → `Sthraas/chuvadi-reader-platforms` → Actions → run **Linux** on `4bf8001d` ([run 51653127228](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/51653127228); 24.04 x64 132/132 UI) → Artifacts → **linux-x64** (ARM machine: `linux-arm64`). Unzip it and use **`deb/chuvadi-reader_1.0.0~preview_amd64.deb`** — the self-contained one (38.7 MB, needs no .NET; artifacts kept until 24 Mar 2027). SHA-256 `29cd54017bc9fee78055a6927116ea6abec99711a5407e6ff74d5b28e8c646e9`. (`deb-framework-dependent/` is the smaller variant that pulls in Microsoft's .NET runtime package.) Or with the CLI: `gh run download 51653127228 -R Sthraas/chuvadi-reader-platforms -n linux-x64`.

**Install** (Ubuntu 24.04 or 26.04, desktop):
```
cd ~/Downloads/linux-x64/deb
sha256sum chuvadi-reader_1.0.0~preview_amd64.deb      # compare with the value above
sudo apt install ./chuvadi-reader_1.0.0~preview_amd64.deb
```
It appears in the app grid as **Chuvadi Reader**; it also installs and loads its AppArmor profile. If the window ever opens blank, run `sudo apparmor_parser -r /etc/apparmor.d/chuvadi-reader` and start it again. To remove: `sudo apt remove chuvadi-reader` (`purge` also removes settings).

**Eleven things worth trying first**
1. **Start from the app grid**, cold and again warm — note how long until Home shows (here: about 1.5–2 s on 2 CPUs without a GPU). From the moment the window appears you should see a small progress bar on the theme's background, never a blank window; in the dark theme, no light flash.
2. **Open a PDF by double-clicking it in Files**, then select **three files** → right-click → Open With → Chuvadi: each becomes its own tab in the one window.
3. **Drag two files from Files onto the window** — two tabs.
4. **The real A1 CAD drawing (not in repo)**: open it (the sheets should now show landscape, the right way up), page through all 5 sheets (try typing a sheet number, and jumping ahead then back), zoom in and out, close it. Note the time each sheet takes to draw, and the memory in System Monitor before opening, with 5 sheets, and just after closing. Here, on 2 CPUs with no GPU: sheet 1 takes ~6 s and each new sheet 4–6 s (B-27, known); the app goes from ~250 MB to ~0.9–1 GB with 5 sheets and back to ~270 MB on closing. Your real-hardware numbers are the useful ones. The window should stay responsive while it draws, and every sheet should draw and stay sharp. The rare fresh-open stall (a drawing stuck at 115 % with a tall blank page) is fixed on this head; if you ever see it, note what you did just before.
5. **Print to your real printer**: a mixed portrait/landscape file, 2 copies; check it's crisp (vector), and that a file whose permissions forbid printing is refused — then works when opened with its owner password. **New in build 65 (D-205):** Chuvadi prints only through this computer's own CUPS. If your computer is set to print through a print server on another machine, Print now says so and doesn't print; add the printer in Settings › Printers instead. Printers your own CUPS has found on the network still work. **New in this package (B-37):** a print-server setting the app can't read is refused too, with a "can't be read" message, before any print dialog.
6. **A password-protected PDF**: wrong password, then the right one. **New in patch 35:** mark it and press Save: it should ask for the permissions password (or offer Save as…), and with it the file keeps exactly the same lock. Save as with only the open password writes a copy that opens with the same password. If a file changes on disk (or is moved) after you start marking, Save should refuse and offer Save as, never overwrite. **Patch 36:** a file that opens freely but forbids changes asks for its permissions password when you press Mark; type it and the mark saves into the file with the same lock (B-38 fixed). Merge, Split and Arrange's Bind ask for the permissions password first when a file forbids taking its pages, and Merge with a file you haven't unlocked stops with "Open and unlock it first". After Save as with a text box just typed, the line about the copy's new permissions password should now stay on screen (B-39, fixed in patch 39).
7. **Mark → annotate → Save as.** **Protect (patch 33, 34):** Redaction and Save redacted copy are greyed and say, on hover or a click, that redaction comes back with the next update; Stamp, Watermark, Flatten, Password and signing are there as before. **Patch 36 (D-225):** headers and footers are held: the stamp card says they come back with the next update, and Arrange's Footer button is greyed. A watermark still saves. Tamil or emoji in a mark or watermark is refused before any save dialog opens. Open a **signed PDF**: it should show who signed and when, with "not checked in this version" and no valid / not valid verdict. **Merge, Split and Arrange's Bind** should ask first ("The new file will not have everything") only when a file would lose something, and name it, such as bookmarks or page labels, with a line about layers if the file has them; plain files go straight on (AT-45). The result says "Saved → <file>". **New in patch 29:** draw marks on two files and switch tabs: each tab should keep its own marks. Then close a tab with unsaved marks, and try Close all tabs and the window's close button: each should ask Save / Save as… / Discard / Cancel, and Cancel should keep everything. A tab with no marks should close without asking. **New in build 62:** with a mark unsaved, choose **Log Out** from the desktop's menu, then try **Restart** and **Power Off**: the desktop should hold it and say that Chuvadi has work that is not saved, and the Chuvadi window should ask Save / Save as… / Discard / Cancel. Cancel should keep the mark; Save should write the file and let the sign-out go on. Please note what your desktop shows and whether it waits: I can't run a desktop session here. The desktop should hold the sign-out from the moment you draw the mark, and not after you save or discard it. **New in patch 32:** add a bookmark (Ctrl B), then close the tab: it should ask Save bookmarks / Discard / Cancel. **New in patch 34:** put pages on a desk in Arrange, then close the app: it should ask "Keep what you arranged?" (Save / Discard / Cancel) before anything else. Save should keep the desk with no file dialog, and it should be back when you start the app again; Discard clears it.
8. **Word and Excel files** of your own — text should read exactly as in the file (spaces, spelling, case untouched). The Excel grid now follows the file: column widths, row heights, merged cells, borders and fills, with hidden rows, columns and sheets left out as Excel does (**patch 35, D-214:** the View card's "Show hidden rows, columns and sheets" shows them greyed; patch 36: the title bar's sheet arrows and number box skip hidden sheets; and the counter counts only the sheets you can see, B-41 fixed in patch 39). Numbers show in the file's own format; hover or click a cell for the stored value. Two known gaps: a time with no date shows `########` with a wrong stored value (B-31), and built-in short dates show as mm-dd-yy, not your system's format. **New in patch 29:** drag the edge of a column letter or a row number to resize it; this is for viewing only and never changes the file. Also try the sheet arrows and number box in the title bar: they should change the sheet, the same as the sheet tabs at the bottom. **Text files (new in patch 31):** the status bar shows the encoding the file was read as; click it to re-read the file as Automatic, UTF-8, Windows-1252 or UTF-16. This only changes how the file is read and never changes the file. **Patch 33:** a workbook with conditional formatting shows its values and the cells' own colours, but not the rule colours, data bars or icons; above the sheet it says "Conditional colours return with the next update".
9. **Document ▾ → Show in folder** opens Files with the file selected; **Snapshot → Copy** then paste into another app.
10. **Settings and gestures**: switch the five themes and the interface size; change GNOME's window-button layout (Tweaks → Window Titlebars) and see the buttons follow; maximise and restore. **Pinch on the trackpad** over a page: the page should zoom about your fingers, both ways, and the bars and tabs should not scale; on Home a pinch should do nothing. Then draw a rectangle in Mark after pinching: it should land under the pointer. I couldn't test a real pinch here.

11. **New in patch 38: files are read in a separate process.**
    - In System Monitor, **ChuvadiReader.Engine** appears beside Chuvadi Reader about a second after the window opens,
      and goes when you quit.
    - PDFs should open and draw as before.
    - If a file ever stops the reader, its tab shows "This file stopped Chuvadi's reader…" with Try again and Close
      the file, and the other tabs keep working.
    - **Patches 40–41:** Word, Excel and text files, and every file tool (Merge, Split, Press, Save…), now run in an
      engine too. Open a few of your own Word and Excel files and use Press once; they should behave exactly as
      before. If a Word or Excel file's reader stops, its tab offers Try again and Close the file (B-44 fixed); a file
      that never finishes loading, such as one on a network share that has hung, holds up only its own tab (B-45
      fixed). Known: after 30 s that tab says the file may be open in another app; the real reason is under Details
      (B-48).
    - **New in patches 46–47:** Ctrl F with words selected on a page puts them in the Find box already selected, so
      typing replaces them; the command bar (Ctrl K) no longer capitalises or corrects what you type. Known: after
      closing the CAD drawing (item 4) the app now gives its memory back too (36c, patch 48).
    - **New in patch 48:** Ctrl F after a search (in a PDF) comes back with the words highlighted, so typing replaces
      them.
    - **New in patch 49:** in a Word, Markdown or text file you can now select words with the mouse; Ctrl F then
      fills Find with them. Find in those files also remembers the last search, like a PDF's.
    - **New: if the window's display ever stops** (rare), Chuvadi shows "Chuvadi's window stopped working" with
      Reopen the window: your tabs and unsaved marks come back. Please note it if you ever see it.
    - For item 4, note the memory of both processes. Most of the drawing's memory now sits in the engine and is given
      back on closing.
    - Known: after closing a tab while a big drawing is still being drawn, the next file can take a few seconds (36b).
    - Known: a PDF with a very deep form can still use a lot of memory (B-42). Also, a web link in a Markdown or
      Word file now always asks "Open … in your browser?" before anything opens (B-43).

Anything odd: note the step and what you saw; I reproduce it here and file it in `BUGS.md`.
