# Linux: when WebKit's page process stops, the window freezes (BUG-21/BUG-25 parity gap, 4 Dec)

> **Done, 14 Dec (build log §77):** option A, as on Windows. The window shows Windows' recovery panel; Reopen starts a
> new page with the open files still there; a close with unsaved work and no page asks natively.

Found while mirroring AR59 (patch 39's log line for a stopped page process).

## What happens on Linux today
Killing WebKit's page process under the running app (`kill -9` on `WebKitWebProcess`, as a crash or the kernel's
memory killer would): the app stays up, but the window keeps showing its last picture and answers nothing. WebKit
doesn't start a new page process on its own, and the host did nothing about it. The window's capture after the kill
is identical, byte for byte, to the one before. From 4 Dec the error log at least says so (AR59, UI step 43):
"The page's web process stopped: crashed. App resident 263 MB, private 90 MB."

## What Windows does (BUG-21, BUG-25, PF16)
`MainWindow.OnWebViewLost`: the stopped page is discarded, and the window shows its own recovery panel (reload the
page; open tabs come back through the session restore), with a limit on repeated losses within 10 minutes.

## Options for Linux
| Option | For | Against |
|---|---|---|
| A. The same as Windows: on `web-process-terminated`, the Linux host shows a native GTK recovery panel over the window (the page can't draw it), and Reload starts the page again (`webkit_web_view_reload`, a fresh Blazor page; tabs back through the session restore) | Parity with an existing decision; the person can carry on | The most work: a GTK panel, restarting the Blazor page on WebKitGTK, and tests |
| B. Reload the page by itself at once, no panel | Least work | A page that crashes at once loops; Windows asks first for a reason |
| C. Leave it frozen, logged only | No work | The window looks alive but is dead; unsaved work can't be saved |

**Lean: A**, built the way Windows does it (same limit on repeats), as the next Linux task. It's parity with a decided
behaviour, not a new one, so I'll start it unless you'd rather I wait.

## Tried, 4 Dec: a reload alone doesn't recover
After the page process died, `webkit_web_view_reload` started a new page process and loaded the page again, but
Blazor's manager wouldn't take the new page: it came up empty with Blazor's own "An error occurred. Reload" bar. That
matches Windows' design, which builds a **new page with a new manager** over the same app services (so tabs and
unsaved work come back, starting at Home) instead of reloading the old one.

## Plan for A on Linux
1. Program.cs keeps the manager behind one holder, so the window wiring, the settings warning and the UI-test driver
   follow a replaced manager.
2. On `web-process-terminated` (and WebKit's `is-web-process-responsive` going false, for "isn't responding"): the shim
   hides the page and shows a native GTK panel in the window's overlay, with Windows' words and buttons: Reopen the
   window, Keep waiting (unresponsive only), Close Chuvadi; the repeat note after two losses in 10 minutes.
3. Reopen: the old manager is let go of (errors ignored), a new one is made over the same services, attached, given
   the root component, and pointed at "/".
4. Tests: a UI step that kills the page process, checks the panel, reopens, and finds the open tab still there.
