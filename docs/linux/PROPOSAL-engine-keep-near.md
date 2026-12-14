# Proposal to Foundation: the engine keeps the page it has just drawn (patch 38, UI step 36a)

> **Status, 14 Dec:** Taken: in patch 43 (Reader main 38c40fe, build log §76); UI step 36a passes. Kept as a record; not to be applied.

Linux chat, 3 Dec, on `platform/linux` with Reader main `6ca4c94` (patch 38) merged. Shared host kit
(`src/ChuvadiReader.Hosting/Engine/EnginePdfReader.cs`) and its tests: Foundation's files, so here as an exact diff.

## What happens
Linux UI step 36a pages through a 400-page PDF (6 bursts of 25 PageDowns), then types 400 in the page box. With the
engine on, page 400 never draws: it stays on its placeholder (3 of 3 runs alone, and in the full pass). With
`CHVD_NO_ENGINE=1` it draws (2 of 2). Nothing is waiting: the engine is idle on its input, and no app thread is in
an exchange (stacks taken with dotnet-stack, a test-only tool).

## Why
`EngineSession.RenderPageSvgAsync` stores the page, then trims the kept pages to 24 around the **focus** page
(`KeepNear(_focus)`). The app's own reader trims around the page **just drawn** (`EvictFarPagesLocked(pageNumber)`),
so a fresh page is never the one dropped. After a jump the page script holds back its "page in view" report for a
moment (`suppressUntil`, reader.js), so the focus is still the old page (about 60). Page 400 is drawn, stored, and
dropped at once as the farthest of 25, and nothing asks for it again.

## The change (one line) and its test
The test fails before the change ("the page just drawn is kept") and passes after it; the in-app half shows the app's
own reader already behaves so. With it applied on Linux: 36a passes 3 of 3 (page 400 drawn), host kit 112/112.
`SetFocusPage`'s own trim is left as it is: there the focus is the page in view.

```diff
diff --git a/src/ChuvadiReader.Hosting/Engine/EnginePdfReader.cs b/src/ChuvadiReader.Hosting/Engine/EnginePdfReader.cs
index 2976e07f..b4a5f0f3 100644
--- a/src/ChuvadiReader.Hosting/Engine/EnginePdfReader.cs
+++ b/src/ChuvadiReader.Hosting/Engine/EnginePdfReader.cs
@@ -172,7 +172,7 @@ public sealed class EngineSession : IPdfSession
         }
 
         _pages[pageNumber] = (svg, tokens);
-        KeepNear(_focus);
+        KeepNear(pageNumber);   // as the app's own reader: the pages near the one just drawn, so it is never the one dropped
         return svg;
     }
 
diff --git a/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs b/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs
index fbb56ccf..0b2db27a 100644
--- a/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs
+++ b/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs
@@ -62,6 +62,27 @@ public class EngineClientTests
         Assert.True(session.TryGetRenderedSvg(1, out _));
     }
 
+    [Fact]
+    public async Task A_page_drawn_far_from_the_focus_page_is_kept_as_in_the_app()
+    {
+        // Linux UI step 36a: page through a long file, then jump to its last page. The page script holds back its
+        // "page in view" report for a moment after a jump, so the focus page is still the old one when the last page
+        // is drawn; the drawing must still be kept (the app's own reader keeps the pages near the one just drawn).
+        var path = Pdf("Far", 40);
+        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
+        using var session = await reader.OpenAsync(path, "far.pdf");
+        session.SetFocusPage(5);
+        for (var p = 0; p < 30; p++) await session.RenderPageSvgAsync(p);   // more than the 24 kept
+        await session.RenderPageSvgAsync(39);                              // the jump; focus not yet moved
+        Assert.True(session.TryGetRenderedSvg(39, out _), "the page just drawn is kept");
+
+        using var inApp = await new ChuvadiPdfReader().OpenAsync(path, "far.pdf");
+        inApp.SetFocusPage(5);
+        for (var p = 0; p < 30; p++) await inApp.RenderPageSvgAsync(p);
+        await inApp.RenderPageSvgAsync(39);
+        Assert.True(inApp.TryGetRenderedSvg(39, out _), "as the app's own reader keeps it");
+    }
+
     [Fact]
     public async Task Without_an_engine_the_app_reads_as_before()
     {
```
