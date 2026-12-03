# Linux: when WebKit's page process stops, the window freezes (BUG-21/BUG-25 parity gap, 4 Dec)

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
