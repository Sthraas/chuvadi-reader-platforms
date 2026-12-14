# Proposal to Foundation: an engine-read file's error keeps its Details (WT-10), patch 40

> **Status, 14 Dec:** Taken: in patch 44 (Reader main 5b1efb8, build log §78); UI step 34f passes. Kept as a record; not to be applied.

Linux chat, 4 Dec, on `platform/linux` with Reader main `c3d8452` merged. Shared Core and host-kit files: an exact diff.

## What happens
Linux UI step 34f (WT-10): an `.xlsx` that isn't a zip shows "This file couldn't be read as an Excel workbook." with
the system's own text under **Details**. Since engine step 2 (patch 40), Word and Excel files are read in the engine,
and the Details are gone: the card shows the sentence only. With `CHVD_NO_ENGINE=1` it passes as before.

## Why
The viewer takes Details from `DocumentViewException.InnerException.Message` (`ViewerBase`). The engine's answer for a
view error (`EngineServer.Describe`) carries the message and the reason but not the inner exception's message, so the
app rebuilds `DocumentViewException` without one.

## The change
`ErrorReply` gains `Detail` (optional, so older answers still read); `Describe` fills it from the view error's inner
exception; `EngineConnection.ToException` rebuilds the inner exception from it. The existing test
`EngineExcelTests.A_file_that_isnt_a_workbook_fails_as_it_does_in_the_app` now also compares the inner messages: it
fails before the change ("Strings differ") and passes after. With it: host kit 170/170; UI step 34f passes, Details
"The file is not a valid xlsx workbook: End of Central Directory record co…".

```diff
diff --git a/src/ChuvadiReader.Core/Engine/EngineServer.cs b/src/ChuvadiReader.Core/Engine/EngineServer.cs
index 98d9ec31..e23249e7 100644
--- a/src/ChuvadiReader.Core/Engine/EngineServer.cs
+++ b/src/ChuvadiReader.Core/Engine/EngineServer.cs
@@ -245,7 +245,7 @@ public sealed partial class EngineServer
     public static ErrorReply Describe(Exception ex) => ex switch
     {
         Chuvadi.Pdf.Primitives.PdfPasswordRequiredException p => new("password", ex.Message, p.PasswordSupplied),
-        Documents.DocumentViewException v => new("view", ex.Message, Reason: v.Reason.ToString()),   // step 2: as the viewer knows it
+        Documents.DocumentViewException v => new("view", ex.Message, Reason: v.Reason.ToString(), Detail: v.InnerException?.Message),   // step 2: as the viewer knows it, with the system's own text for Details (WT-10)
         // Step 3: the tools' own refusals come back as the same exceptions, so the Ui says them as before.
         Documents.LockNeedsPasswordException l => new("lock", ex.Message, Reason: l.Need.ToString()),
         Documents.AssembleNeedsOwnerException a => new("assemble", ex.Message, Reason: a.FileName),
diff --git a/src/ChuvadiReader.Core/Engine/EngineWire.cs b/src/ChuvadiReader.Core/Engine/EngineWire.cs
index 4bd7b616..d3f09875 100644
--- a/src/ChuvadiReader.Core/Engine/EngineWire.cs
+++ b/src/ChuvadiReader.Core/Engine/EngineWire.cs
@@ -168,7 +168,7 @@ public sealed record TestRequest(int Amount);
 
 /// <summary>Why a request failed, by kind, so the app can say it as it does today: "password" (with Supplied),
 /// "damaged", "notfound", "io", "memory", "failed".</summary>
-public sealed record ErrorReply(string Kind, string Message, bool Supplied = false, string? Reason = null);
+public sealed record ErrorReply(string Kind, string Message, bool Supplied = false, string? Reason = null, string? Detail = null);
 
 /// <summary>Engine step 2: a Word document to read, with the password given and whether the limits are a shared server's.</summary>
 public sealed record WordRequest(string Path, string? Password, bool ServerSide);
diff --git a/src/ChuvadiReader.Hosting/Engine/EngineConnection.cs b/src/ChuvadiReader.Hosting/Engine/EngineConnection.cs
index 9e987e72..7630db1b 100644
--- a/src/ChuvadiReader.Hosting/Engine/EngineConnection.cs
+++ b/src/ChuvadiReader.Hosting/Engine/EngineConnection.cs
@@ -240,7 +240,8 @@ public sealed class EngineConnection : IDisposable
         "lockchoice" => new InvalidOperationException(e.Message),
         "sourcechanged" => new ChuvadiReader.Core.Reader.SourceChangedException(e.Reason == "missing", e.Message),
         "view" => new ChuvadiReader.Core.Documents.DocumentViewException(
-            Enum.TryParse<ChuvadiReader.Core.Documents.ViewErrorReason>(e.Reason, out var why) ? why : ChuvadiReader.Core.Documents.ViewErrorReason.Other, e.Message),
+            Enum.TryParse<ChuvadiReader.Core.Documents.ViewErrorReason>(e.Reason, out var why) ? why : ChuvadiReader.Core.Documents.ViewErrorReason.Other, e.Message,
+            e.Detail is null ? null : new Exception(e.Detail)),   // WT-10: the system's own text, shown under Details
         _ => new InvalidOperationException(e.Message),
     };
 
diff --git a/tests/ChuvadiReader.Hosting.Tests/EngineExcelTests.cs b/tests/ChuvadiReader.Hosting.Tests/EngineExcelTests.cs
index 8b23207b..f252c5de 100644
--- a/tests/ChuvadiReader.Hosting.Tests/EngineExcelTests.cs
+++ b/tests/ChuvadiReader.Hosting.Tests/EngineExcelTests.cs
@@ -108,5 +108,7 @@ public class EngineExcelTests
         var b = Assert.ThrowsAny<Exception>(() => new XlsxViewService(new EngineViews(reader)).Load(junk));
         Assert.Equal(a is DocumentViewException av ? av.Reason.ToString() : "other", b is DocumentViewException bv ? bv.Reason.ToString() : "other");
         Assert.Equal(a.Message, b.Message);
+        Assert.NotNull(a.InnerException);   // WT-10: the viewer shows this under Details
+        Assert.Equal(a.InnerException.Message, b.InnerException?.Message);
     }
 }
```
