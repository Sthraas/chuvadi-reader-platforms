# Linux — open options for the coordinator

## Decided 3 Dec 23:45 IST (D-240, Arun on the morning note)
| Item | Decision | Linux action |
|---|---|---|
| E-1 engine hard cap | **B now**: `RLIMIT_DATA` at D-219's 1.5 GiB, after a measurement; C (cgroup) later | Measured and sent (§74); in with patch 44 and checked on Linux (§78). C later |
| L-1 Ubuntu releases | **24.04 + 26.04** | Built and tested on both, x64 and ARM64, in CI on every push (§80–81) |
| L-2 .NET in the .deb | **self-contained** | the default already |
| L-4 AppImage | **no; .deb only** | none |
| Splash on Linux | **leave as is** | none |
| Package placeholders | **OK for now**; recheck before any public release (coordinator reminds Arun) | none |
| B-37's second lock (option C) | **yes, once the secure printing design is done** | waits on the Print design |
| B-42 / HO33 | **Linux Test's leans**; Foundation has both in patch 43 | In with patch 43 (§76); Linux Test closed both |
| Sign-outs that can't be held | **accept as OS limits; say so in the help** | man page: UNSAVED WORK (§74); in-app help when Foundation adds a help page |

The tables below are kept as the record of what was asked.

## Status, 3 Dec, and what is open for Arun (superseded by D-240 above)

| Item | Status |
|---|---|
| L-3 window buttons | **Done as B**: the exact desktop layout (D-93, BUILD-LOG §35–36), live changes (D-101, §40) |
| L-5 to L-9 | Decided 6 Nov (below); L-5's library asks still open with the library |
| L-1 Ubuntu releases | **Open**: no decision recorded. Lean A (24.04 + 26.04, GTK 4) |
| L-2 .NET in the .deb | **Open**: no decision recorded. Lean A (self-contained, the default; the engine now ships the same way, §70) |
| L-4 AppImage | **Open**: no decision recorded. Lean A (.deb only) |
| Splash setting on Linux | **Open** (sent 16 Nov). Lean A: leave it; the start-up mark covers the gap |
| Package placeholders (L-9 3) | **Open**: app ID, Maintainer, Homepage, licence. Lean: confirm before any public release |
| Sign-out cases that can't be held | **Open** (D-194): the power button's own action, `systemctl poweroff`, a kill. Lean: accept as OS limits, say so in the help |

### E-1 (new, 3 Dec): a hard memory cap for the engine on Linux (patch 38, D-202/D-219)
On Windows each engine sits in a job object with D-219's 1.5 GB cap on the whole process, native memory included.
On Linux the engine gets only the managed-heap cap (`DOTNET_GCHeapHardLimit`, 1 GB): memory a library takes outside
the .NET heap is not capped, so a crafted file that makes native code allocate can still take the machine's memory
(the engine dies alone if the kernel's OOM killer picks it, but it may pick something else first).

| Option | For | Against |
|---|---|---|
| A. Heap cap only (today) | no change; covers pure-managed libraries, which is nearly all of the reading | native allocations uncapped; Linux weaker than Windows |
| B. The engine sets `RLIMIT_DATA` to D-219's hard cap (1.5 GB) on itself at start, in its Linux branch beside `PR_SET_PDEATHSIG` (shared engine code: Foundation, a few lines) | kernel-enforced on every Linux, no systemd needed; measured to work as a backstop when well above the GC cap (D-198 note) | counts reserved, not used, memory: too tight breaks the runtime (512 MB did); must be measured with the real engine before it ships |
| C. A cgroup `MemoryMax` through the systemd user session when there is one (host code, D-202's optional layer) | counts real memory, native included, exactly like the job object | not on every system (no systemd user session in some containers, WSL, other inits) |

**Lean: B now (after a measurement on the real engine), C later as the optional extra D-202 already allows.**


6 Nov 2026. Each with pros, cons and a recommendation. L-1 to L-3 are carried over from session 1.

**Decided by the coordinator (6 Nov, 23:55):** L-5 A; L-6 A; L-7 A now, single instance on Arun's programme
list; L-8 B — respect "no printing" on every platform as a listed bug fix (Foundation in Core and Windows,
Linux follows); L-9 (1) the kit takes the save-folder fallback, (2) Print packages adopted centrally in
`ci/packages` (the Linux copies go on rebase), (3) placeholders stand, licence on Arun's list, (4) the
coordinator deletes `platform/linux-probe`. L-5's library asks (1)–(3) go to Arun for the library
coordinator. Still open: L-1, L-2, L-3, L-4.

## L-1 Which Ubuntu releases (and GTK)
| Option | Pros | Cons |
|---|---|---|
| **A. 24.04 + 26.04, GTK 4 + WebKitGTK 6.0** (built and tested) | current toolkit; portal file dialogs (GNOME and KDE each show their own); fractional scaling; nothing to redo | 22.04 not supported (standard support ends April 2027) |
| B. A + 22.04 | 22.04 users until April 2027 | 22.04 has GTK 4.6: no `GtkFileDialog` (4.10+) — a second dialog path kept 5 months; another CI image |
| C. GTK 3 + WebKitGTK 4.1 everywhere | widest reach | legacy toolkit, weaker on high-DPI; the move to GTK 4 would be redone later |

**Recommendation: A.**

## L-2 .NET runtime in the .deb
| Option | Download / installed (amd64) | Pros | Cons |
|---|---|---|---|
| **A. Self-contained** (built, default today) | 36.7 MB / 105 MB | no dependency on Ubuntu's .NET; one known runtime; the same folder works for any later format | bigger; we ship .NET security fixes ourselves (rebuild + release) |
| B. Framework-dependent (built, `--framework-dependent`) | 10.7 MB / 25 MB + `dotnet-runtime-10.0` (~70 MB, shared) | small; Ubuntu patches the runtime | runtime version varies per machine; Ubuntu's .NET build, not Microsoft's |

**Recommendation: A** (predictable behaviour; startup measured on that build). B stays one flag away.

## L-3 Window buttons: the desktop's layout
Built: the side comes from the desktop (`gtk-decoration-layout`: GNOME's `button-layout`, KDE's GTK
settings). The Ui's `WindowButtons` draws the full set on either side.

| Option | Pros | Cons |
|---|---|---|
| **A. Side only** (built) | no Ui change; matches Ubuntu's default (`:minimize,maximize,close`) and KDE's | vanilla GNOME's default is close only (`appmenu:close`): we still show minimise and maximise |
| B. Exact set and order | true to every desktop's setting | Ui change: `WindowButtons` takes a list (existing-file hook in MainLayout for the right-hand side, which is inline today) |

**Recommendation: A now**; B if Arun wants vanilla-GNOME exactness (small Ui hook, Foundation's combined patch).

## L-4 AppImage (kickoff asked)
| Option | Pros | Cons |
|---|---|---|
| **A. No AppImage; .deb only** | one format, tested; installs the AppArmor profile WebKit's sandbox needs on 24.04+ | no "download and run" file |
| B. AppImage as well | runs without installing; other distributions | **can't install the AppArmor profile**: on Ubuntu 24.04+ WebKit's sandbox can't start, so it would need the sandbox switched off — not acceptable; FUSE 2 is no longer installed by default either |

**Recommendation: A.** If other distributions matter later: Flatpak or Snap, which carry their own confinement.

## L-5 Printing route while the library is pending
Built: every job goes as the PDF itself to CUPS (`IppDocumentTarget`), which converts it with its own
filters. The library's router (`IppRoutes.CreateCupsRouter`) only sends a PDF as-is when the job says
every font is embedded, and its raster fallback needs `Chuvadi.Print.Pdf.Raster`, which isn't released.

| Option | Pros | Cons |
|---|---|---|
| **A. As-is to CUPS now; the router when the adapter ships** (built) | prints every PDF, vector, D-06 as written | a PDF with non-embedded unusual fonts prints with CUPS's substitutes (standard 14 fonts are metric-compatible) |
| B. Router only | the library decides PDF vs raster | today a PDF with any non-embedded font can't print at all |

**Recommendation: A.** Library asks for Arun: (1) release `Chuvadi.Print.Pdf.Raster` (the raster
fallback); (2) a font inspector for the router (`PrintRouter.FontInspector`) from chuvadi-pdf; (3)
`IppJobTicket` always sends paper size, colour and orientation — a "printer default" (null) would help
queues whose default differs (the host avoids it today by passing the dialog's paper size).

## L-6 Printer dialog
| Option | Pros | Cons |
|---|---|---|
| **A. GTK's print dialog after the Print card; Chuvadi.Print.Ipp sends** (built) | the card's own text says "The printer dialog opens next" (as on Windows); printer choice and every queue option; our library in the path | the dialog repeats pages/copies (preset from the card) |
| B. GTK prints the file itself (`GtkPrintJob`) | GTK honours every dialog choice by itself | Chuvadi.Print not used; no audit trail, no future raster route |
| C. No dialog: default printer | simplest | no printer choice; the card's text becomes untrue |

**Recommendation: A.**

## L-7 Opening a file while Chuvadi is running
"Open with" starts a second copy — the same as Windows today (no single-instance handling there).

| Option | Pros | Cons |
|---|---|---|
| **A. Same as Windows** (built) | parity; no change | two windows, two sets of tabs |
| B. Single instance (D-Bus on Linux, a named pipe on Windows): the file opens as a new tab in the running app | what users expect from a tabbed reader | a behaviour change for Windows too (Arun's call); new code on both hosts |

**Recommendation: A now, B as a programme-wide item for Arun.**

## L-8 Print permission in protected PDFs
Windows prints a protected file even when its permissions forbid printing (it renders with the password);
Linux does the same for parity.

| Option | Pros | Cons |
|---|---|---|
| **A. Keep parity** (built) | no behaviour change | a file that says "no printing" prints |
| B. Respect "no printing" on every platform | honours the author's setting | behaviour change on Windows (a bug fix to list for Arun) |

**Recommendation: B, as a listed bug fix for Arun** (Core/Windows change; Linux follows).

## L-9 Small items
1. **Foundation `DesktopAppPaths`**: returns no save folder when `~/Documents` doesn't exist, so Core
   saves under `/tmp`. Linux works around it in `LinuxAppPaths`; propose the same fallback in the kit.
2. **`ci/packages`**: `Chuvadi.Print` and `Chuvadi.Print.Ipp` 1.0.0-rc.2 added on `platform/linux` (SHA-256s
   in BUILD-LOG §18) — please adopt centrally or tell me to move them.
3. **Placeholders for Arun** in the package: app ID `in.chuvadi.Reader`, Maintainer
   `Sthraas Intelligence Pvt Ltd <maintainer@chuvadi.in>`, Homepage `https://chuvadi.in`, licence
   (the repository has no licence file).
4. **`platform/linux-probe`**: a finished temporary branch; I can't delete it from here.
