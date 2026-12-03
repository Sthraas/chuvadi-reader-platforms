# Linux — morning note for Arun, 3 Dec

> **Answered 3 Dec, 23:45 IST (D-240):** all nine decisions taken, each as leaned. Recorded in
> `OPTIONS-FOR-COORDINATOR.md`; what Linux did about them is in build log §74.

Good morning, Arun! Here's the night on Linux: a short version first, then the detail, then what waits for you.

## In short
- **Patch 38 is on Linux with the engine on**, and Linux Test has signed it off (now on `84e3cbe0`).
- **Three Linux bugs fixed:** the engine could be killed under the app; a stray link opened without asking (B-43);
  an unreadable print-server setting was taken as this computer (B-37, security; Linux Test has closed it).
- **Three engine bugs in shared code are with Foundation** (UI steps 36a, 36b and 36c), with a diff or options each.
  Until they're in, CI's UI pass shows 36a and 36b failing. I left them visible rather than skipping them.
- **Nine decisions for you** at the end; none blocks today's work.

## What happened overnight
**Patch 38, the engine (build log §70–72).** Files are now read in a separate engine process, as on Windows. The
engine starts beside the app as its child with the 1 GB heap cap. If it dies, the app stays up and the next file opens
on a new engine in 0.4 s; if the app dies, the engine goes with it. The same holds on the installed .deb, and CI checks
it on every push. Linux Test's crash checks all pass. Their deflate bomb is refused with the app at 278 MB; before the
engine it reached 4.85 GB.

**Fixed in the Linux host:**
- *The engine could be killed at random.* On Linux the kernel ties the engine to the **thread** that started it, not to
  the app, and .NET retires spare threads after about 20 s idle. A page being read at that moment would have blamed
  its file ("this file stopped the reader"). The engine now starts from a thread of its own; proved with the real
  engine and covered by tests.
- *B-43: a link that slipped past a viewer opened without asking.* It now gets the viewers' question ("Open … in your
  browser?"), and a failed open says "Couldn't open …". Windows has the same route; noted for Foundation.
- *B-37 (security; open since 18 Nov, I'd missed it in Linux Test's list):* a print-server setting the app couldn't
  read, like `192.0.2.2:631x`, was treated as this computer, while GTK's dialog read it as another machine and listed
  its printers. Anything unreadable is now refused before the dialog. 7/7 end to end; Linux Test closed it.

**Found in shared code, with Foundation** (`docs/linux/FINDINGS-PATCH38-FOR-FOUNDATION.md`):
- *36a:* after fast paging, a jump to the last page never draws: the engine drops the page it has just drawn. A
  one-line fix with a test (`PROPOSAL-engine-keep-near.md`); with it, 36a passes 3 of 3.
- *36b:* after closing a heavy drawing mid-draw, the next file can wait 9–10 s (0.3 s without the engine): the engine
  does one job at a time and can't stop one. I lean to a cancel. Patch 39's CR21 (dropping a closed tab's *waiting*
  requests) may help, but not with the job already running.
- *36c:* with the engine, the app keeps about 100 MB after a drawing closes, because its memory clean-up no longer
  runs; the engine gives its own back (508 MB → 60 MB). It sits right on the test's 100 MB line.
- *Tests:* two timing faults in their Windows engine tests, and their single-instance test flaking on Linux CI beside
  the engine tests (findings 3 and 6).

**CI now:** both Linux architectures 127/129 in the UI pass (36a, 36b), the print step with the B-37 cases green.
The x64 job on the B-37 push first stopped at Foundation's flaky test and built no x64 package. I re-ran it
(run 47014428000, attempt 2): the tests passed, and both x64 packages are built and checked. **For your laptop
checklist, use that run's `linux-x64` package: it has every fix above, B-37 included.**

**Coming:** patches 39–42 have PR bodies on main (39: Windows Test fixes and CR21; 40–41: engine step 3, every
writing tool in an engine of its own; 42: D-239 and Android fixes). None is in Reader main yet; I'll take each when
asked. Also tidied: old proposals in `docs/linux` say whether they were taken, and the options file has a status table.

## Waiting on others
- Foundation: the three engine findings (36a, 36b, 36c) and their test fixes (above); B-42 (a deep form-field
  tree takes the app to 4–5 GB in the signature check, outside the engine); B-43's root in the Markdown view and the
  Windows host's escape route.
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
