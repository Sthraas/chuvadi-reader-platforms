# Chuvadi Reader — real-device checklist (phone about 21 minutes, tablet about 8 more)

For Arun, on his own Android phone, and on a tablet at home if there is one (D-250: option (a), no device-farm service). This covers what the emulators can't: real touch and speed, the real keyboard,
real Files / Gmail / WhatsApp, the real print dialog, gesture navigation, and (D-239) one real Android 15
phone before release. Everything else is already covered on the four emulators every round.

**How to report back:** reply in the chat with the step numbers (tablet steps start with T) that failed or felt wrong,
one line each (e.g. "6c: ink lags behind my finger"). A screenshot helps for anything visual
(Power + Volume down); for 5e and T1, the screen recording (it's in Photos/Gallery). Anything not mentioned I'll take as a pass.

---

## Before you start (about 5 minutes, not counted)

**A. Note two versions.** Tell me both in your reply.
- Settings › About phone › **Android version**
- Settings › Apps › (show system apps) › **Android System WebView** › version, at the bottom

**B. Get the test files** (800 KB). On the phone, open this link in Chrome:
https://github.com/Sthraas/chuvadi-reader-platforms/raw/platform/android-test/docs/android-test/real-device/chuvadi-test-files.zip
Then in **Files** (Files by Google): Downloads › `chuvadi-test-files.zip` › **Extract**. You get the folder
`Download/chuvadi-test-files/` with six files:

| File | What it is |
|---|---|
| `doc-12p.pdf` | 12 pages; the word **zephyrine** is on page 3 only |
| `big-600p.pdf` | 600 pages |
| `form.pdf` | a form: name, a consent tick box, Ward list |
| `enc-user.pdf` | needs the password **chuvadi** |
| `damaged-truncated.pdf` | a broken file (half of it is missing) |
| `office-test.docx` | a small Word file |

Also email `doc-12p.pdf` to yourself (Gmail) or send it to yourself on WhatsApp now; step 9 opens it from there.

**C. Get the app.** I'll post the exact build link in the chat when you're ready: it will be the newest one that
has passed my emulator round (from patch 44, Reader main 5b1efb8, onward). On that run's page, signed in to GitHub, scroll to **Artifacts** › **android-packages** (a 143 MB zip). Extract it in Files and
tap **`chuvadi-reader-release.apk`**. Android asks to allow installs from Files: allow it once.
Play Protect may warn that the app is unknown: that's expected for a test build (it's signed with a test
key). Tap **More details › Install anyway**.

> On a tablet, do A to C on the tablet too.
>
> If an older test build of Chuvadi Reader is already on the phone, **uninstall it first**. Each test build
> is signed with a different test key, so Android refuses to install one over another ("App not installed").

---

## The checks (about 21 minutes)

**1. First start (1 min)**
- a. Open Chuvadi Reader from the app drawer. Home appears in about a second, with no blank or white flash longer than that.
- b. No sample files and no name are shown on Home. A first-run note may appear once.
- c. Nothing sits under the status bar, the camera cut-out or the gesture bar at the bottom.

**2. Open from the app (1 min)**
- a. Home › **Open** › the system picker › Downloads › `chuvadi-test-files` › `doc-12p.pdf`. Page 1 shows in about a second.
- b. Close the app fully (swipe it away from Recents), open it again: `doc-12p.pdf` is listed on Home, and opens from there.

**3. Open with, from Files (1 min)**
- a. Leave the app. In **Files**, tap `form.pdf`; if asked, choose **Chuvadi Reader**. It opens as a document (not as something to attach or import).
- b. Do the same with `office-test.docx`. It shows the text "Chuvadi DOCX test paragraph".

**4. Touch and speed (3 min)**, on `doc-12p.pdf`
- a. Swipe through all 12 pages, fast. Each page is sharp within about half a second; no long grey or blank pages.
- b. Pinch to zoom in and out, several times. It follows your fingers smoothly; text goes sharp again shortly after you stop.
- c. Double-tap to zoom in, double-tap again to go back.
- d. Open `big-600p.pdf`. Go to the last page (page box or by flicking); then flick back quickly. No freeze longer than about 2 seconds; no "isn't responding" box.
- e. Rotate the phone to landscape and back (auto-rotate on). You stay on the same page.

**5. Find with the real keyboard (3 min)**, on `doc-12p.pdf`
- a. Open Find and type `zephyrine`. The keyboard doesn't cover the Find box.
- b. The first letter stays lower-case: the keyboard doesn't change it to "Zephyrine" by itself (AT-49 was seen on the tablet emulator).
- c. It goes to **page 3** and says 1 match. Press Enter on the keyboard: it stays on page 3.
- d. Press Back once: Find closes, the document stays. Back again: Home.
- e. **(AT-37, 1 min)** Open `doc-12p.pdf` again and Find `zephyrine` (page 3). Now, five times: clear the Find box,
  swipe down three or four pages, type `zephyrine` again and press Enter. Each time it should come back to
  **page 3** with the word highlighted on screen. Turn on the phone's screen recorder for this step (Quick
  Settings › Screen record) so we can see exactly what happens. If any round doesn't come back, note for that
  round: the number in the page box, whether the highlighted word is on screen, and whether the keyboard was up
  when you pressed Enter. (So far this has been seen only on the tablet emulators, never on a phone; a clean
  phone result still helps, and a tablet, if you have one, is the better place to try it.)

**6. Marks with your finger (3 min)**, on `doc-12p.pdf`
- a. Highlight a line of text by dragging your finger along it.
- b. Draw with the pen (freehand) a quick circle and a zig-zag. The line keeps up with your finger, with no gaps or straight jumps.
- c. Add a text box and type a few words. The keyboard doesn't hide the box you're typing in.
- d. Undo twice, Redo once. The right things come and go.
- e. **Save**. A message says where it saved ("Saved → …").
- f. Close the document, open it again from Home: the marks are there.

**7. Form (1 min)**, on `form.pdf`
- a. Type a name, tick Consent, choose Ward **ICU**.
- b. **Save as** › Downloads › name it `form-test`. Open `form-test.pdf` from Files: name, tick and ICU are kept.

**8. Password and a broken file (1 min)**
- a. Open `enc-user.pdf`. It asks for a password. Type `abc`: a clear "wrong password" message, no crash.
- b. Type `chuvadi`: it opens.
- c. Open `damaged-truncated.pdf`: a clear message that it can't be read; the app keeps working afterwards.

**9. Share in and out (2 min)**
- a. In Gmail or WhatsApp, open the `doc-12p.pdf` you sent yourself and choose to open it with **Chuvadi Reader** (or Share › Chuvadi Reader). It opens.
- b. In Chuvadi, **Share** the document › Gmail or WhatsApp. The attachment is there, one file, with the right name. (No need to send it.)

**10. Print (1 min)**, on `doc-12p.pdf`
- a. **Print**. The Android print screen appears with a preview of the pages.
- b. Choose **Save as PDF** and save it. Open that PDF in Files: the pages look right, and the text is sharp when you zoom in (not blurry like a photo).

**11. Back and interruptions (2 min)**
- a. Open a document, open a sheet or menu (e.g. ⋮). Swipe back from the screen edge: the sheet closes, the document stays. Swipe back again: Home. Again: the app closes. No swipe does nothing.
- b. Make a mark and **don't save**. Press Home, open the Camera and take a photo, open two or three other apps, then come back to Chuvadi from Recents. The document is there with the mark, or the app tells you clearly what happened. It must not lose it silently.
- c. Lock the phone, unlock it: the app is as you left it.
- d. Switch the phone's dark mode on or off from Quick Settings. The app keeps its own theme; the clock and battery icons at the top stay readable.

**12. Overall (30 s)**
- a. Did the phone get noticeably warm, or did anything feel slow or odd? A sentence is enough.
- b. Settings › Apps › Chuvadi Reader › Storage: note **App size** and **Data**.

---

## Tablet (about 8 minutes, only if there's an Android tablet at home)
Do steps 2a, 4a–b and 6b on the tablet first (open `doc-12p.pdf`, swipe and pinch, draw with your finger), then:

**T1. Find, AT-37 (3 min), tablet upright.** Same as step 5e, with the screen recorder on: Find `zephyrine` (page 3); then
five times: clear the Find box, swipe down three or four pages, type `zephyrine`, press Enter. Each time it should come
back to **page 3** with the word highlighted. This is where the bug has been seen (only on the tablet emulators so far).
For any round that doesn't come back: the number in the page box, whether the highlighted word is on screen, and
whether the keyboard was up when you pressed Enter. Also check the first letter stays lower-case (AT-49).

**T2. The right-hand rails by touch (2 min).**
- a. Upright: the right-hand Tools rail has a **View** button (three sliders). One tap opens the View card. One tap on a
  bigger zoom size (e.g. 125%) zooms at once; no second tap needed.
- b. Turn the tablet sideways: a second rail, **VIEW**, appears at the far right. One tap on its **+** (Zoom in) zooms at once.
- c. After your finger lifts, neither rail stays opened out over the page. Scrolling the page close to the rails
  doesn't open them by itself.

**T3. Arrange and the shelf (2 min).** Arrange › open the Shelf. Tap **Press** on a file's row: a small card appears
with buttons big enough for a finger; Press → asks where to save; the file is where you chose. Then open the desk's ⋯
menu: every item can be reached and tapped, upright and sideways.

**T4. Split screen (1 min).** With Chuvadi open, open Recents and put Chuvadi beside another app (split screen). The
page and the controls fit the half-width window; drag the divider: it switches cleanly to the phone layout when narrow.

---

## Afterwards
Keep the app if you like; I'll say when a newer build is worth installing (uninstall this one first).
The test files can be deleted.

**What I do with your reply:** each failure goes into `BUGS.md` with the owner (Android host, Mobile UI look,
or Foundation), and the result goes into `RESULTS.md` as the real-device round. If your phone isn't on
Android 15, the D-239 Android 15 check still needs one Android 15 phone; everything else counts.
