# Arun's laptop: items 5 (printing) and 7 (sign-out with unsaved work) — D-249

(Package updated 25 Dec to 4bf8001d, patches 44–49; the steps are unchanged, and the earlier packages from runs
47216230328, 49239996503, 50780533959 and 50998909246 are still fine if you've already started with one.)

About 15 minutes on your Ubuntu laptop (24.04 or 26.04, normal desktop session). Before item 7, save and close
anything else you have open: Restart and Power Off are real if the desktop doesn't wait.

## Install (once)

1. In the browser, signed in to GitHub, open
   https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/51653127228 → at the bottom, **Artifacts** →
   **linux-x64**. It saves `linux-x64.zip` (about 73 MB) to `~/Downloads`.
2. In a terminal:
```
cd ~/Downloads
unzip -o linux-x64.zip -d linux-x64
sha256sum linux-x64/deb/chuvadi-reader_1.0.0~preview_amd64.deb
```
   The line must start with `29cd54017bc9fee78055a6927116ea6abec99711a5407e6ff74d5b28e8c646e9`. If it doesn't, stop
   and send me what it shows.
```
sudo apt install ./linux-x64/deb/chuvadi-reader_1.0.0~preview_amd64.deb
```
3. The two test files:
```
mkdir -p ~/Documents/chuvadi-test
cd ~/Documents/chuvadi-test
wget -q https://raw.githubusercontent.com/Sthraas/chuvadi-reader-platforms/platform/linux-test/docs/linux-test/fixtures/laptop/mixed-portrait-landscape.pdf
wget -q https://raw.githubusercontent.com/Sthraas/chuvadi-reader-platforms/platform/linux-test/docs/linux-test/fixtures/laptop/no-print.pdf
sha256sum *.pdf
```
   Expected: `67618a08…` mixed-portrait-landscape.pdf and `14026974…` no-print.pdf.

## Item 5: printing

1. In the terminal, copy the output of this into your reply:
```
lpstat -H
lpstat -p -d
```
2. Start **Chuvadi Reader** from the app grid. **Open** → `~/Documents/chuvadi-test/mixed-portrait-landscape.pdf`.
3. Press the **printer** button (right-hand Tools bar). On Chuvadi's print card set **2 copies** → **Print**. In the
   print dialog that opens, pick your real printer → **Print**.
   Check: 2 copies of 4 pages; pages 2 and 4 come out landscape the right way up; nothing cut off; the tiny 5 pt line
   near the top is sharp (not blurred or blocky).
4. Close that tab. **Open** → `no-print.pdf`, type the password `u-pass` → Open → press the **printer** button.
   Expected: a message that this file doesn't allow printing, and **no** print dialog.
5. Close that tab. **Open** `no-print.pdf` again, this time type `o-pass` → printer button → print **1 copy**.
   Expected: the print dialog opens and it prints.
6. Optional (1 minute, B-37): close Chuvadi, then in the terminal:
```
CUPS_SERVER=192.0.2.2:631x chuvadi-reader ~/Documents/chuvadi-test/mixed-portrait-landscape.pdf
```
   Press the printer button. Expected: a message that the print-server setting can't be read, and no print dialog.
   Close Chuvadi.

## Item 7: sign-out with unsaved work

1. Start Chuvadi from the app grid, open `mixed-portrait-landscape.pdf`, click **Mark** (left rail) → **Rectangle**,
   draw one rectangle on page 1. Don't save.
2. From the desktop's system menu (top right), choose **Log Out**.
   Expected: the desktop waits and says Chuvadi Reader has work that isn't saved, and the Chuvadi window asks
   **Save / Save as… / Discard / Cancel**. Click **Cancel** in Chuvadi (and Cancel on the desktop's dialog if it
   shows one). The rectangle should still be there and you stay logged in.
3. Do the same with **Restart**, then with **Power Off**; **Cancel** each time.
4. Last: **Log Out** once more and this time click **Save** in Chuvadi. The logout should go ahead. Log back in, open
   the file: the rectangle should be there.

## What to send back

- `lsb_release -d; echo $XDG_CURRENT_DESKTOP $XDG_SESSION_TYPE` output, and the two `lpstat` outputs.
- Item 5: a phone photo of printed page 2 and of the 5 pt line; what step 4 said (photo or words); whether step 5
  printed; step 6's message if you ran it.
- Item 7: for each of Log Out, Restart, Power Off, a phone photo of what the desktop showed, and whether it waited
  for you or went ahead on its own (and after how long); whether step 4 saved and logged out; anything odd.
