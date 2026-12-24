# D-264 (3): what "width" means in the Word and Excel viewers (Foundation, 25 Dec)

Arun chose (b): make the width buttons work in the Word and Excel viewers instead of hiding them. The buttons are the
viewer's **Reading width** (Narrow column · Normal width · Wide, on the view rail and in the View card). Today they
work in Markdown, text and HTML (the text column is 560–640 px, normal, or the window). Word and Excel ignore them:
`DocxView` draws a fixed sheet (794 px, or 1123 px landscape, with the window as the limit) and `XlsxView` a grid that
always fills the window.

Text size stays a separate control everywhere; width never zooms.

## Word (a page whose text reflows)

| | Narrow | Normal | Wide |
|---|---|---|---|
| **W-A (lean)** page width on screen, text reflows | about 600 px | the file's own page width (today: 794 px A4 portrait, 1123 px landscape) | the window's width less the margins |
| W-B width zooms the page | 75 % | 100 % | the page scaled to the window's width |
| W-C width changes the page's margins | wide margins | the file's margins | thin margins |

- **W-A**
  - Pros: means what it means in the Markdown, text and HTML viewers. Normal is exactly today. The viewer already reflows, so no line breaks are "lost".
  - Cons: Narrow and Wide no longer look like the printed page's shape.
- **W-B**
  - Pros: keeps the page's shape.
  - Cons: it's Text size again under another name. On a large monitor Wide makes the text huge.
- **W-C**
  - Pros: the page keeps its paper width.
  - Cons: the visible change is small, so the buttons would seem not to work, which is Windows Test's complaint today.

**Lean: W-A.**

## Excel (a grid)

| | Narrow | Normal | Wide |
|---|---|---|---|
| **X-A (lean)** | fit the sheet to the window: used columns shrink in proportion (never below about 40 px), long text wraps, little or no sideways scrolling | the file's own column widths (today) | every column as wide as its longest value (as double-clicking every column edge), never narrower than the file's width |
| X-B | all columns at 75 % | 100 % | 150 % |
| X-C | the grid in a centred column of about 900 px | the window | the window |

- **X-A**
  - Pros: each is something people do in Excel (see the whole table at once, or see whole cell values). It uses the viewer's existing measure-and-fit code (the double-click fit, D-190).
  - Cons: two new layouts to test. A sheet with 50 or more columns still scrolls sideways at the minimum width.
- **X-B**
  - Pros: simplest.
  - Cons: close to Text size again, and 75 % cuts text off.
- **X-C**
  - Pros: none worth having. A grid wants the whole window.

**Lean: X-A.** Every layout stays view-only: the file is never changed, as with today's column resizing (D-190).
- Columns the person dragged keep their dragged width in every mode.
- **File's own sizes** puts everything back to Normal.
- Hidden rows and columns follow D-214 as today.
- Frozen panes stay frozen.

## Patch

D-264 (1), Del removes the selected mark, and (2), Copy all says hidden parts were copied, are small and done: they go
in **patch 50** (pieces 5 and 6).

(3) waits for Arun's choice, then needs about a day with phone and tablet checks, so the lean is **patch 51**.
- Tests: each mode's sheet width and column widths at 1280 px and on the phone, and Normal unchanged.
- Excel also needs: the fit with a frozen pane, a dragged column kept, "File's own sizes", a hidden column under D-214, and the 50-column minimum.
