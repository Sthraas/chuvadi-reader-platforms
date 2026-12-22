using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Hosting;
using ChuvadiReader.Platform;
using ChuvadiReader.Ui.Components.Platform.Portal;
using ChuvadiReader.WebUi.Preview;
using ChuvadiReader.WebUi.Preview.Components;

var builder = WebApplication.CreateBuilder(args);
var platformName = Environment.GetEnvironmentVariable("PREVIEW_PLATFORM");

builder.Services.AddRazorComponents().AddInteractiveServerComponents();
builder.Services.AddChuvadiReader(AppStateLifetime.PerConnection);
builder.Services.AddScoped<IAppStorage, MemoryStorage>();
builder.Services.AddScoped<IFilePicker, NoPicker>();
builder.Services.AddScoped<NoClipboard>();
builder.Services.AddScoped<IImageClipboard>(sp => sp.GetRequiredService<NoClipboard>());
builder.Services.AddScoped<IClipboard>(sp => sp.GetRequiredService<NoClipboard>());
builder.Services.AddScoped<IAccount, FakeSangamAccount>();
if ((platformName ?? "web").Equals("web", StringComparison.OrdinalIgnoreCase))
{
    builder.Services.AddScoped<IDroppedFiles, PreviewDroppedFiles>();
}
builder.Services.AddSingleton(PreviewPlatforms.From(platformName, Environment.GetEnvironmentVariable("PREVIEW_FORMFACTOR")));
builder.Services.AddSingleton(new PortalLinks(PortalLinks.PlaceholderDesktopAppUrl, "https://sangam.example/account", "/terms", "/privacy"));

var app = builder.Build();
app.UseStaticFiles();
app.UseAntiforgery();
app.MapStaticAssets();
app.MapRazorComponents<App>().AddInteractiveServerRenderMode()
    .AddAdditionalAssemblies(typeof(ChuvadiReader.Ui.Layout.MainLayout).Assembly);
// D-158 / D-226: drawn page images and thumbnails by address, as the Foundation's preview serves them. The preview is
// one person on one machine (owner "local"); the portal's own endpoint (Web's FileEndpoints) checks the signed-in person.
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
// AT-55: the window crosses the phone / tablet width and the shell switches in the same circuit, as on the real portal.
app.MapPost("/_preview/form-factor", (string ff, IPlatformInfo platform) =>
{
    if (platform is not PreviewPlatformInfo preview) return Results.BadRequest("web preview only");
    preview.SetFormFactor(ff switch { "phone" => FormFactor.Phone, "tablet" => FormFactor.Tablet, _ => FormFactor.Desktop });
    return Results.Ok(new { ff });
});
app.Run();
