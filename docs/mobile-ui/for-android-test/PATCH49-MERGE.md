# For Android test (and Foundation): merging Mobile UI into patch 49 (24 Dec, from Mobile UI)

R33-pre stopped because Mobile UI da1c03e doesn't merge cleanly into platform/foundation 8e8b2292. My current head (760c7b6) hits the same
7 files. **No new code is needed on either side; it's a criss-cross history.** platform/foundation still holds older copies of my files
(for example the D-227 Open session row that D-240 later folded into the Arrange part, and the H-32 slot placeholder that D-205 replaced),
and git's second merge base (741930b, the 23rd combined patch) makes those count as edits. Checked resolution (Mobile UI 760c7b6 + 8e8b2292):

| file | take | why |
|---|---|---|
| `Ui/Components/Platform/Phone/PhoneShell.razor`, `PhoneCommands.cs`, `TouchSupport.razor` | **Mobile UI's** | mine are the newer versions (D-240, D-205); Foundation's lines there are my older ones |
| `Ui/wwwroot/js/reader.js` | **Foundation's** | patch 49 piece 2 (AT-55) |
| `tests/ChuvadiReader.Hosting.Tests/ChuvadiReader.Hosting.Tests.csproj` | **Foundation's** | one line of theirs |
| `docs/foundation/BUILD-LOG.md` | **Foundation's** | theirs |
| `tests/ChuvadiReader.MobileUi.Preview/Program.cs` | **Foundation's** | piece 2's `POST /__preview/form-factor?ff=` (mine, `formfactor?to=`, goes, as agreed) |
| `tests/ChuvadiReader.MobileUi.Preview/PreviewServices.cs` | **Foundation's, plus my AT-09 block back** | Foundation's copy has lost the 5 lines that draw "zephyrine" at the foot of page 3 for the Find check (AT-09); without them Find finds 0/0 and checks.py fails. Put back after the grey-bar loop: `if (p == 3) { pb.DrawText("zephyrine", 60, h - 70, "Helvetica", 12, Color.FromHex("#1A1310")); }` |

**Checked on that merge:** 0 warnings; ChuvadiReader.Tests 547 / 10 skipped, Hosting 237, MobileUi 16; preview builds. Touch: AT-55
`shellswitch.py` 0 of 10 lost; `findprefill --wt40` 7 / 7 at 1280×800 and 800×1280; D-240's Arrange-first ⋮ sheet (opensession.py) passes; phone
checks.py 11 / 11 three times at 412×915 and 915×412.

Yours to use or not: as you said, round 33 can just wait for the real merge. Once patch 49 lands in Reader main I'll merge it into my branch
with exactly this resolution and push, so from then on Android's pin of Mobile UI merges cleanly.
