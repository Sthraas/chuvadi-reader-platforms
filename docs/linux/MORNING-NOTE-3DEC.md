# Linux — morning note for Arun, 3 Dec

Good morning, Arun! Here's the night on Linux, with the decisions that wait for you at the end.

## Done overnight
- **Patch 38 is on Linux** (`platform/linux` `61d2a524`, build log §70). Files are read in the engine, as on Windows.
  The engine starts beside the app as its child with the 1 GB heap cap. If the engine dies, the app stays up and the
  next file opens on a new engine in 0.4 s. If the app dies, the engine goes with it. The same holds on the installed
  .deb, and CI now checks that on every push.
- **A Linux-only engine bug, found and fixed.** The kernel ties the engine's lifetime to the *thread* that started it,
  not to the app. .NET retires spare pool threads after about 20 s idle, so the engine could be killed under the
  app at random. A page being read at that moment would have blamed its file ("this file stopped the reader"). The
  engine is now started from a thread of its own. Proved with the real engine and covered by tests.
- **A shared engine bug, sent to Foundation.** After fast paging, a jump to the last page left it undrawn (UI step
  36a). The engine kept its 24 pages around the old focus page and dropped the page it had just drawn. There's a
  one-line fix with a test in `docs/linux/PROPOSAL-engine-keep-near.md`; with it, 36a passes 3 of 3. **Until
  Foundation takes it, 36a fails on Linux and in CI**, on purpose: I didn't skip it.
- **B-43 (Linux Test): a link that slips past a viewer opened without asking.** The Linux host now asks the same
  question as the viewers ("Open … in your browser?"). A failing `xdg-open` now says "Couldn't open …" instead of
  passing silently. The Windows host has the same route (BlazorWebView's default opens such links outright); that's
  noted for Foundation.
- **A second engine finding, sent to Foundation:** after closing a heavy drawing mid-render, the next file can wait
  9–10 s behind the abandoned drawing (UI step 36b), because the engine does one request at a time and can't stop a
  render once sent. Options are in `docs/linux/FINDINGS-PATCH38-FOR-FOUNDATION.md`; I lean to a cancel on the wire.
- **And a third:** with the engine, the app keeps about 100 MB after closing a heavy drawing, because its memory
  relief no longer runs. The engine itself gives its memory back well (508 MB → 60 MB). UI step 36c sits on its line
  (failed on CI, passes here); finding 5 for Foundation.
- Full UI pass on the pushed build: 125/129 (36a and 36b from the engine; 41 and 39 were a one-off and pass 3 of 3).
- **B-37 fixed (Linux Test, security S3, open since 18 Nov; I'd missed it in their list).** A print-server setting
  the app couldn't read (like `192.0.2.2:631x`) was taken as "this computer", while GTK's dialog read it as another
  machine and listed its printers. Now anything unreadable is refused before the dialog, with a plain message. The
  end-to-end test passes 7/7.
- **Linux Test signed off patch 38** on `eaa1804e`: every engine crash check passes, the deflate bomb is refused
  with the engine under its cap (the app stays at 278 MB; it reached 4.85 GB before the engine), B-43 is fixed, and
  regression is unchanged.
- Patches 39–41 have PR bodies on main (39: Windows Test fixes and CR21, which drops a closed tab's waiting engine
  requests; 40–41: engine step 3, every writing tool in an engine of its own). They aren't in Reader main yet;
  I'll take them when asked.
- Tidy-up: old proposals in `docs/linux` now say whether they were taken; the options file has a dated status table.

## Waiting on others
- Foundation: the engine keep-near diff (36a); the 36b wait (a design choice for step 1); memory relief on closing an engine session (36c); two timing faults in their
  Windows engine tests; their single-instance test now flaking on Linux CI beside the engine tests (findings 3 and 6); B-42 (deep form-field tree, signature check in the app); B-43's root
  in the Markdown view and the Windows host's escape route.
- Linux Test: real-laptop checks (sign-out with unsaved work, pinch on Wayland, start-up mark, a real print server).
- Library: B-31, B-08a, B-11a, B-27, the Print raster adapter.

## Decisions for you (options, and my lean)
1. **E-1, a hard memory cap for the engine on Linux.** Windows caps the whole engine at 1.5 GB (job object); Linux caps
   only the .NET heap (1 GB), so memory a library takes outside .NET isn't capped.
   - A, heap cap only (today). For: nothing to change. Against: Linux is weaker than Windows here.
   - B, the engine sets the kernel's data limit (`RLIMIT_DATA`, 1.5 GB) on itself at start, a few lines in the shared
     engine (Foundation). For: works on every Linux. Against: it counts reserved memory, so it must be measured first
     (512 MB was too tight for the runtime in the D-198 tests).
   - C, a cgroup memory cap through systemd when there is one. For: counts real memory, exactly like Windows.
     Against: not on every system.
   - **My lean: B now, after a measurement; C later as D-202's optional extra.**
2. **Ubuntu releases (L-1):** 24.04 + 26.04 with GTK 4 (built and tested), or add 22.04 (5 more months of support,
   a second file-dialog path). **Lean: 24.04 + 26.04.**
3. **.NET in the .deb (L-2):** self-contained (37 MB download, one known runtime; the engine ships the same way), or
   framework-dependent (11 MB, Ubuntu's .NET). **Lean: self-contained.**
4. **AppImage (L-4):** it can't install the AppArmor profile WebKit's sandbox needs on Ubuntu 24.04+, so it would
   need the sandbox off. **Lean: .deb only; Flatpak or Snap if other distributions matter later.**
5. **Splash setting on Linux** (asked 16 Nov): **lean: leave it as is**; the start-up mark covers the gap.
6. **Package placeholders:** app ID `in.chuvadi.Reader`, Maintainer `Sthraas Intelligence Pvt Ltd
   <maintainer@chuvadi.in>`, Homepage `https://chuvadi.in`, and a licence. **Lean: confirm them before any public
   release.**
7. **B-37's extra lock (Linux Test's option C).** Besides refusing unreadable settings (done), the app could also pin
   libcups to this computer's CUPS inside its own process before GTK's dialog opens.
   - For: the dialog could never reach another machine through some reading of the setting nobody has thought of.
   - Against: it changes the app's process environment (via libc's `setenv`, since .NET keeps its own copy), and it
     only works if nothing in the process used libcups earlier.
   - **My lean: yes, as a second lock, once the Print patch's secure connection is designed**, so the two fit
     together. The refusal already closes every case found.
8. **From Linux Test, for you:** B-42 (they'd take an app-side bounded guard now, the library fix, and the check in
   the engine with step 2), and HO33's gap (a PDF still opening when the app dies isn't offered at the next start;
   they'd save the tab list before the open starts). Both are shared code; I agree with their leans.
9. **Sign-outs that can't be held** (D-194): the power button's own action, `systemctl poweroff`, a kill. **Lean:
   accept these as OS limits and say so in the help.**
