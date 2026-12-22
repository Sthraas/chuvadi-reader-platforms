using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Hosting;
using ChuvadiReader.MobileUi.Preview;
using ChuvadiReader.Platform;

// TESTING ONLY. CHVD_FF = phone | tablet | desktop | web (default phone). Desktop reports Windows so the
// desktop chrome renders exactly as the WPF host shows it; phone and tablet report Android.
// linux: the desktop reporting Linux, whose window-button layout can be changed live with
// POST /__preview/button-layout?gtk=close,minimize:maximize (D-101's ChromeChanged).
var ff = (Environment.GetEnvironmentVariable("CHVD_FF") ?? "phone").ToLowerInvariant() switch
{
    "tablet" => FormFactor.Tablet,
    "desktop" or "web" or "linux" => FormFactor.Desktop,
    _ => FormFactor.Phone,
};

var builder = WebApplication.CreateBuilder(args);
// One screenshot = one browser session; app state is process-wide (like the desktop app), so drop a
// session's components the moment its browser closes instead of keeping them registered for minutes.
builder.Services.AddRazorComponents().AddInteractiveServerComponents(o => o.DisconnectedCircuitRetentionPeriod = TimeSpan.Zero);
builder.Services.AddChuvadiReader(AppStateLifetime.Process);
var lifecycle = new PreviewLifecycle();
builder.Services.AddSingleton<ChuvadiReader.Platform.IAppLifecycle>(lifecycle);   // D-234 proof
// Engine step 1, piece 5: CHVD_PREVIEW_ENGINE=<folder of ChuvadiReader.Engine> reads files in the engine, as the
// Windows and Linux hosts do, so every proof can be run with the engine on and compared with it off.
if (Environment.GetEnvironmentVariable("CHVD_PREVIEW_ENGINE") is { Length: > 0 } engineFolder)
    builder.Services.AddSingleton<ChuvadiReader.Platform.IParseEngineHost>(new ChuvadiReader.Hosting.Engine.ProcessParseEngineHost(engineFolder));
// D-202 B1 proof: CHVD_PREVIEW_WHOLE_MODEL_BYTES makes every workbook larger than that stay in the engine, by range.
if (long.TryParse(Environment.GetEnvironmentVariable("CHVD_PREVIEW_WHOLE_MODEL_BYTES"), out var wholeModel))
    builder.Services.AddSingleton<ChuvadiReader.Core.Engine.IViewEngine>(sp =>
        new ChuvadiReader.Hosting.Engine.EngineViews(sp.GetRequiredService<ChuvadiReader.Core.Reader.IPdfReader>()) { WholeModelLimit = wholeModel });
builder.Services.AddSingleton<IAppStorage, MemoryStorage>();
builder.Services.AddSingleton<IFilePicker, FixturePicker>();
builder.Services.AddSingleton<IImageClipboard, NoClipboard>();
builder.Services.AddSingleton<IClipboard, NoClipboard>();
var web = Environment.GetEnvironmentVariable("CHVD_FF") == "web";
var linux = Environment.GetEnvironmentVariable("CHVD_FF") == "linux";
var platform = new PreviewPlatform(ff, web, linux);
builder.Services.AddSingleton<IPlatformInfo>(platform);
var windowLog = new PreviewWindowControls(); // W-01: records the top bar's window calls
builder.Services.AddSingleton<ChuvadiReader.Core.Window.IWindowControls>(windowLog);
if (ff != FormFactor.Desktop)
{
    // Stands in for Android's bundled .NET runtime notices (IHostNotices).
    builder.Services.AddSingleton<IHostNotices, PreviewHostNotices>();
}
if (web)
{
    // The Web host registers these from its configuration; the preview uses the placeholders.
    builder.Services.AddScoped<IDroppedFiles, PreviewDroppedFiles>();
    builder.Services.AddSingleton(new ChuvadiReader.Ui.Components.Platform.Portal.PortalLinks(ChuvadiReader.Ui.Components.Platform.Portal.PortalLinks.PlaceholderDesktopAppUrl, null, TermsUrl: "/licence"));
}

var app = builder.Build();

// D-203: each preview run starts with no kept Arrange desks, unless a proof asks to see them come back.
if (Environment.GetEnvironmentVariable("CHVD_KEEP_ARRANGE") != "1")
    app.Services.GetRequiredService<SessionService>().DiscardKeptDesks();
// D-158: drawn page images by address. The preview is one person on one machine (owner "local"); the portal's
// own endpoint checks the signed-in user's session instead and answers 404 to anyone else.
app.MapGet("/" + ChuvadiReader.Core.Reader.PageImages.PathPrefix + "{file}", (string file, HttpContext http,
    ChuvadiReader.Core.Reader.PageImages images, ChuvadiReader.Platform.IPageImageOwner owner) =>
{
    if (!ChuvadiReader.Core.Reader.PageImages.TryParseAddress(file, out var token) || !images.TryGet(token, owner.Current, out var png))
    {
        return Results.NotFound();
    }

    http.Response.Headers.CacheControl = "private, no-store";
    return Results.Bytes(png, "image/png");
});
app.MapGet("/__preview/window-log", () => Results.Ok(new { drags = windowLog.Drags, maximizes = windowLog.Maximizes }));
if (linux)
{
    app.MapPost("/__preview/button-layout", (string gtk) =>
    {
        platform.SetButtonLayout(gtk);
        return Results.Ok();
    });
}
app.UseAntiforgery();
app.MapStaticAssets();
app.MapRazorComponents<ChuvadiReader.MobileUi.Preview.Components.HostPage>()
   .AddInteractiveServerRenderMode()
   .AddAdditionalAssemblies(typeof(ChuvadiReader.Ui.App).Assembly);

// Two documents open, like 12g ("1 of 2 tabs" here; the frame shows 4).
var tabs = app.Services.GetRequiredService<TabsService>();
var shell = app.Services.GetRequiredService<ShellService>();
// A small library in category folders, so Library's list and shelf have something to show.
var lib = app.Services.GetRequiredService<SaveFolderService>().BaseFolder;
foreach (var (cat, name, pages) in new[]
{
    ("Clinical", "lab-report-meena-r.pdf", 4), ("Clinical", "discharge-summary.pdf", 12), ("Clinical", "ot-checklist-v3.pdf", 3),
    ("Finance", "insurance-claims.pdf", 9), ("Finance", "tariff-2026.pdf", 48), ("Legal", "consent-form-signed.pdf", 2),
    ("Legal", "vendor-agreement.pdf", 18),
})
{
    if (!File.Exists(Path.Combine(lib, cat, name)))
    {
        Fixtures.Document(Path.Combine(lib, cat), name, pages);
    }
}

await tabs.RestoreAsync();   // as Dashboard/Reader do first, so the fixtures aren't added twice
// CHVD_EMPTY=1: a fresh install — no open tabs, so Home shows its first-run box (D-89, H-12).
if (Environment.GetEnvironmentVariable("CHVD_EMPTY") == "1")
{
    app.Run();
    return;
}

var a = Fixtures.Document("discharge-summary.pdf", 13);
var b = Fixtures.Document("lab-report.pdf", 4);
await tabs.OpenAsync(b, Path.GetFileName(b), DocumentFormat.Pdf);
var first = await tabs.OpenAsync(a, Path.GetFileName(a), DocumentFormat.Pdf);
// CHVD_SIGBOX=1: D-228 proofs only: shows the visible signature box, held in the app until Pdf 3.35.1.
if (Environment.GetEnvironmentVariable("CHVD_SIGBOX") == "1") ChuvadiReader.Core.Documents.LibraryHolds.VisibleSignatureHeld = false;

// CHVD_OPEN=path;path: also open these real files (memory and render checks with heavy test PDFs); the last is active.
foreach (var extra in (Environment.GetEnvironmentVariable("CHVD_OPEN") ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries))
{
    first = await tabs.OpenAsync(extra, Path.GetFileName(extra), DocumentFormatExtensions.FromPath(extra));
}

// POST /__preview/back: the Android Back gesture, as the host raises it (D-234, AT-44).
app.MapPost("/__preview/back", () => Results.Ok(new { took = lifecycle.Back(), backs = lifecycle.BackCount, homes = lifecycle.HomeCount }));

// POST /__preview/open?path=…: open a real file while the app runs, as a host's Open does (the Linux fresh-open check).
app.MapPost("/__preview/open", async (string path) =>
{
    var tab = await tabs.OpenAsync(path, Path.GetFileName(path), DocumentFormatExtensions.FromPath(path));
    shell.SetMode(DocMode.Read, tab.Id);
    return Results.Ok(new { tab.Id });
});

// POST /__preview/formfactor?to=phone|tablet: the window crossed 600 dp, as the Android host reports it (AT-55).
app.MapPost("/__preview/formfactor", (string to) =>
{
    platform.SetFormFactor(to == "phone" ? FormFactor.Phone : FormFactor.Tablet);
    return Results.Ok(new { platform.FormFactor });
});

// POST /__preview/arrange?path=…: puts every page of a PDF on a desk in Arrange, as dragging the file there does (D-194).
// GET /__preview/unsaved: what a host reads, and how many times it was told the answer changed.
var unsavedTold = 0;
app.Services.GetRequiredService<ChuvadiReader.Platform.IUnsavedWork>().Changed += () => Interlocked.Increment(ref unsavedTold);
app.MapPost("/__preview/arrange", async (string path) =>
{
    var bench = app.Services.GetRequiredService<BenchService>();
    int source = await bench.EnsureSourceAsync(path, Path.GetFileName(path));
    bench.EnsureDesk();
    var desk = bench.Desks.FirstOrDefault(d => d.IsEmpty) ?? bench.AddDesk();
    bench.AddSourceAllToDesk(desk.Id, source);
    return Results.Ok(new { desks = bench.Desks.Count, unsaved = bench.HasUnsavedWork });
});
// POST /__preview/password?path=…&open=…[&owner=…]: the password a person gave for a file, as the unlock card notes it (D-223).
app.MapPost("/__preview/password", (string path, string open, string? owner) =>
{
    ChuvadiReader.Core.Documents.PdfPasswords.Remember(path, open, owner);
    return Results.Ok();
});
// POST /__preview/desk-numbers: the last desk gets page numbering ("NUM-1") and a footer with the page number
// ("Pg {page}"), as its Numbering and Header & footer cards set them (AR18).
app.MapPost("/__preview/desk-numbers", () =>
{
    var bench = app.Services.GetRequiredService<BenchService>();
    var desk = bench.Desks.Last(d => !d.IsEmpty);
    bench.SetDeskNumbering(desk.Id, new DeskNumbering { Style = NumberStyle.Bates, Prefix = "NUM-" });
    bench.SetDeskHeaderFooter(desk.Id, new DeskHeaderFooter { FooterEnabled = true, FooterLeft = "Kept", FooterCenter = "Pg {page}" });
    return Results.Ok(new { desk = desk.Name });
});
app.MapGet("/__preview/unsaved", () => Results.Ok(new
{
    hasUnsavedWork = app.Services.GetRequiredService<ChuvadiReader.Platform.IUnsavedWork>().HasUnsavedWork,
    told = Volatile.Read(ref unsavedTold),
    desksUnsaved = app.Services.GetRequiredService<BenchService>().UnsavedDeskCount,
}));

// POST /__preview/close-app: what a host does when its window is asked to close (D-190). Answers at once with
// "closed" when nothing is unsaved; otherwise the Ui asks, and the answer comes when the person has answered.
// Find, as the phone's More › Find sends it (AT-24): the shell's find-text handler.
app.MapPost("/__preview/find", async (string q) =>
{
    var shell = app.Services.GetRequiredService<ShellService>();
    if (shell.FindTextHandler is not { } find) return Results.Ok(new { found = false });
    await find(q);
    return Results.Ok(new { found = true });
});

app.MapPost("/__preview/close-app", async () =>
{
    var work = app.Services.GetRequiredService<ChuvadiReader.Platform.IUnsavedWork>();
    bool had = work.HasUnsavedWork;
    bool go = !had || await work.ConfirmCloseAsync();
    return Results.Ok(new { hadUnsavedWork = had, closed = go });
});

shell.SetMode(DocMode.Read, first.Id);

app.Run();
