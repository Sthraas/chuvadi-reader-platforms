# Patch 38 on Linux: findings for Foundation (3 Dec)

Linux chat, `platform/linux` with Reader main `6ca4c94` merged. The Linux-only bug (the engine killed when its
starting pool thread retired) is fixed in the Linux host (`LinuxParseEngineHost`, build log §70). These four are
in shared code or on Windows.

## 1. The page just drawn is dropped after a jump (UI step 36a): exact diff
`PROPOSAL-engine-keep-near.md`: one line in `EngineSession` and a test. With it 36a passes 3 of 3.

## 2. The next file waits behind an abandoned render (UI step 36b)
Step 36b closes a CAD drawing's tab while sheet 1 is still drawing, then opens another file: the next file must draw
within 2 s. With the engine: 9.7 s, 0.3 s, 9.2 s in three runs alone, and 3.3 s in the full pass (it depends on whether
the sheet was still drawing at the close). Without the engine: 0.3 s every time.

Why: the engine answers one request at a time, and a render already sent can't be stopped (`EngineConnection`: "a
request already sent is answered and its answer dropped"). The closed tab's sheet keeps the engine busy for several
seconds, and the next file's open waits for its turn. In the app's own reader the closed document's render was
dropped and the next file went at once (fifteenth patch, D-152).

| Option | For | Against |
|---|---|---|
| A. A cancel on the wire: the engine reads requests on its own thread while one runs, and a Cancel (or Close) for that document stops its render through the reader's token | Same behaviour as before the engine; small for renders, which already take a token | The engine stops being strictly one-at-a-time; needs care with the session dictionary |
| B. On closing a tab whose render has run past ~1 s, end the engine and start a new one (other files reopen by themselves) | Uses what is there (restart and quiet reopen already work, 0.4 s here) | Costs a restart and the other tabs' reopen; crude |
| C. Accept for step 1; fix with step 2's per-job engines | No work now | A visible wait of several seconds after closing a heavy drawing |

Lean: A (B as a stop-gap if A is not for this round).

## 3. Windows CI: the crash test missed the dying line once
On push `61d2a524` (Linux only; shared code identical to `6ca4c94`), `shared (windows-latest)` failed one test:
`EngineClientTests.A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back`, `Assert.Contains`
"Stack overflow" in `""`. The engine's exit was seen before its stderr line was read (`LastDyingLine` still empty).
A race in the test or in `WatchErrors` versus `Exited`; it passed on the other runners. Worth a wait for the error
stream's end before reading `LastDyingLine`, or the test accepting an exit as the notice.

## 4. B-43 on Windows: an escaped link opens without asking
Linux Test's B-43: the first Markdown file after start misses its link handler, so a click becomes a navigation.
The Linux host now asks first (`EscapedLinkGuard`, same question as `ViewerBase.OnExternalLink`). The Windows host
leaves such a navigation to BlazorWebView's default (`UrlLoadingStrategy.OpenExternally`), which opens the browser at
once: the same escape, not yet seen there. Suggest the same question on Windows (handle `UrlLoading`, set
`OpenInWebView`/cancel, and ask), and the Markdown view's root fix (option B in Linux Test's B-43).
