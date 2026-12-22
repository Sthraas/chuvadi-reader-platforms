# Decisions for Arun — from the Web Test chat

Each entry: what I found, the options with pros and cons, and my lean. Nothing here blocks anything until Arun decides; I keep testing meanwhile.

## 1. WT-35 — desktop-only settings on the portal (3 Dec 2026)
The portal's Settings show Kiosk, Account & roles (Hospital ID / PIN / smart-card sign-in, roles, audit trail), autosave and crash recovery, the recent-files list, and folder wording. None of them works on the portal.

| Option | Pros | Cons |
|---|---|---|
| **(a) Hide them on the portal** (Web tells the shared Settings which pages and switches the host supports) | Honest; nothing to misread; small change (a capability flag per host) | One more host capability for the Foundation to carry |
| (b) Show them greyed, "On the desktop app" | People see what the desktop offers (a nudge to download) | Clutter; a page of switches that do nothing |
| (c) Leave as is | No work | People believe a kiosk, role or audit setting took effect |

**Web agrees (its DECISIONS-PENDING W-14, 3 Dec).** **My lean: (a)** — the same shape as the D-225 holds, but hidden rather than greyed, because these are not "coming back"; they belong to the desktop.

**Does it hold the sign-off?** My lean is no: there is no data or security risk. But it is the same kind of untrue promise as WT-30, which did hold it; Arun's call.

## 2. WT-36 — settings end with the session (3 Dec 2026)
"Changes save automatically", yet a person's theme and reading settings are gone after sign-out.

| Option | Pros | Cons |
|---|---|---|
| (a) Keep them session-only and say so ("Settings last until you sign out") | Honest; no new storage; matches "nothing stays" | People set their theme every visit |
| **(b) Keep them in the browser** (local storage, per browser) | Settings follow the person on that browser; the server stays stateless; no new store | Not shared across browsers or devices; private windows forget |
| (c) Keep them on the server per Sangam account | Follows the person everywhere | A new per-person store on the server, against "nothing stays" |

**Web leans (b) too (its W-10).** **My lean: (b)**: appearance and reading settings aren't documents, and keeping them in the browser leaves the server holding nothing. The page then says "Saved in this browser".

## 3. Do WT-35, WT-36 and WT-37 hold the Web sign-off? (3 Dec 2026)
All three are older than the signed head (4219487e) and none puts files or security at risk. WT-37 (Find highlights the wrong line on a page turned for viewing) is a plain bug for the Foundation.

| Option | Pros | Cons |
|---|---|---|
| **(a) Keep the sign-off on 4219487e; fix them in the next patch and re-test** | Phase 1 isn't held for wording and a Find highlight; matches how WT-28/29/33 were treated | Two Mediums open on a signed head |
| (b) Hold the sign-off until they're fixed | The portal never promises what it doesn't do (the rule WT-30 set) | Holds Phase 1 for things that were already there when it was signed |

**My lean: (a)**, with WT-35 and WT-36 settled by the options above. I'll say so plainly in the sign-off file and re-test when they land.

## 4. W-12 — the words on the new "Your documents were closed" page (3 Dec 2026)
Web wrote them (the design gave none): "Your documents were closed. The portal's reader for you stopped. Your open documents were closed, and changes you hadn't saved or downloaded are lost. You are still signed in; upload your files again to go on." — Start again. I checked them against what happens (`w2_words_probe.py`, three engines): the uploads really are gone, Start again gives a working portal, and the page comes by itself within a second of the worker dying. **Settled 3 Dec:** Web UI sent its words (N-5, "Chuvadi's reader stopped for you."), on 6efdff68 and checked true in three engines.

## Settled 13 Dec — D-247 (platforms main aafd696)
- **WT-36 / W-10 → (b):** appearance settings are kept in the person's browser; the footer says "Saved in this browser". Re-test on Web's next build.
- **W-11:** a session ends after 30 min idle or 8 h. Re-test on Web's next build (short-limit portal for idle; the 8 h cap via its setting).
- Items 1–3 above: item 1 (WT-35) is done by Web in 544264ec (verified 4 Dec); item 2 is D-247; item 3 (does WT-35/36/37 hold the sign-off) — my lean stays **no**.

## 5. Does WT-39 (clean build fails on a new advisory) hold the Web sign-off? — 14 Dec
Everything 80948c0a claims passes and the regression is clean; only a clean build fails (NU1903 on `Microsoft.Extensions.Validation` 10.0.0 via the shared Ui). The running portal takes that DLL from the server's ASP.NET Core runtime, so a patched server is not exposed; the problem is that no one can build a release from a clean checkout.
- **(a) Hold the sign-off until the Foundation moves the reference and `platform/web` builds clean** (then a short re-check). Pro: we never sign a head that can't be built as it stands; it's a one-line fix. Con: a sign-off waits on a package bump.
- **(b) Sign off 80948c0a now with WT-39 as a named condition for release.** Pro: records that the behaviour is clean. Con: a signed head that doesn't build clean is easy to misread.
- **(c) Treat WT-39 as a Foundation/CI matter outside the Web sign-off.** Pro: keeps the sign-off about the portal's behaviour. Con: it hits every platform and the portal is the internet-facing one.
- **My lean: (a)**, and ask the Foundation for the bump now (it also applies to every platform that builds Ui).

## Settled 14 Dec — D-249
- **Item 5 (WT-39) → (a):** WT-39 holds the Web sign-off until a clean build passes (no `-p:NuGetAudit=false`). The fix is in patch 44 (PR #38).
- **WT-38 → (a):** Web wires the phone browser's Back so it closes Find first, then goes Home, as Android's Back does (AT-44/H-36). Re-test with `at44_browser_back.py` on Web's build.

## 6. WT-40: Ctrl F again after a search — should the old words come back highlighted? — 15 Dec
Today, reopening Find shows the last search with the cursor at its end, so typing adds to it ("Line 5:page"). D-254 (N-8 (b)) made words taken from a selection come in highlighted; this is the same situation with the last search.
- **(a) Highlight the old words too, so typing replaces them and Enter repeats the search.** Pro: what browsers, Word and Acrobat do; matches N-8; the change is one call (reader.js `focusSelect`, already in patch 47). Con: none I can see.
- **(b) Open with an empty box.** Pro: simplest. Con: loses "Enter to search again"; differs from browsers.
- **(c) Leave it.** Pro: no change. Con: the trap N-8 removed stays for repeat searches.
- **My lean: (a).**
- **Settled 22 Dec 23:39 IST: (a), D-260** (as Web's W-16). Web is merging web-wt41; I re-test on Web's next head and close WT-41. W-17 (a) goes to the Foundation; W-4 end to end follows once that lands.

## 7. WT-41: the "short break" page shows the time in UTC — 21 Dec
W-3's page says "It will be ready in 18 seconds (at 11:57:44 UTC); this page tries again by itself."
- **(a) Drop the clock time and keep "in 18 seconds"** (the page refreshes itself). Pro: always right, simplest. Con: none really.
- **(b) Show the person's local time** (a small script on the page). Pro: keeps the time. Con: a script on an error page, for little gain.
- **(c) Leave it.** Con: reads wrong outside UTC.
- **My lean: (a).**
