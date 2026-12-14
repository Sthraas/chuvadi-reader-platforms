# D-221: big pages on Android, drawn in tiles, with a size check: design note (Foundation, not started in code)

Foundation, 14 Dec ~12:30 IST. D-221 (24 Nov): pages larger than about A2 are drawn only where they are on screen, in tiles, re-drawn sharper on zoom. A size check while opening says plainly, and only when even tiles can't fit, that the drawing is too large for this phone. No 100 dpi. Shared Ui and Core, with Mobile UI; the numbers wait for Android's real-device measurements (Android's FOR-ARUN item 4).

## What the library gives (checked in chuvadi-pdf 3.32.0's packages here)
- `PageRasterizer.RenderRegion(PdfPage, Rect, double scale, CancellationToken)`: draws one region of a page at a scale. This makes a tile.
- `PageRasterizer.PaintDisplayList(PageDisplayList, PixelBuffer, double, Transform, ClipRegion)`: paints a page's display list, read once, into a buffer through a transform and clip. Many tiles from one parse, so the heavy content stream is read once per page, not once per tile.
- No library change is needed (no D-161 wait).

## How it would fit the Reader as it is
- **Who gets tiles:** pages whose area is above about A2 (420 × 594 mm), from the page box at open. All others keep today's SVG.
- **The page on screen:** a tiled page is a box of the page's size holding a grid of `<img>` tiles (256–512 px).
  - Only tiles in the view, plus one ring around it, are asked for.
  - The page observer (`reader.js`) already reports what is in the render zone; a tiled page reports the visible rectangle instead.
  - Tiles are PNGs through the same page-image store as today's embedded pictures (`PageImages`, D-158), so nothing new crosses the wire.
- **Zoom:** tiles are drawn at the nearest step (1×, 2×, 4× the fit), and the last step stays shown, stretched, while the sharper tiles come. This is the "re-drawn sharper on zoom".
- **In the engine:** a new request `RenderTile(id, page, rect, step)`, answered on a deep-work thread (patch 45's `DeepWork`). The page's display list is kept, at most one or two pages, for the next tiles. Cancel (36b) and keep-near (36a) carry over: tiles out of the zone are cancelled; tiles near the view are kept, up to a budget.
- **Find, marks, measure:** their overlays use page fractions already, so they sit over a tiled page unchanged.
- **The size check at open:** estimate = page area at the fit's scale × 4 bytes × tiles in view, plus the display list (from the content stream's size).
  - If even the view's tiles at the lowest step exceed the engine's budget (D-221: 512 MB, or 384 MB on a low-memory phone), the tab says: "This drawing is too large for this phone's memory. Open it on a computer."
  - Nothing else is refused.

## Work, once the numbers are known
- About 1 to 1.5 days in Core, the engine wire and `reader.js`, with a proof: a 2 × 2 m CAD sheet (made in the test, never a real drawing, D-218) draws its view within the budget.
- Mobile UI checks the touch side (pinch steps, fling).
- **Needs from the devices:** peak memory for a tile set at each step on a mid-range and a low-memory phone, and the A2 threshold confirmed. Android measures them (FOR-ARUN item 4).

## Questions for later, not now
- The desktop could use the same tiles for very large sheets (D-221 says "may later"). It is left out until Android's numbers show the gain.
