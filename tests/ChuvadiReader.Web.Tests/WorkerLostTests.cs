using System.Net;
using ChuvadiReader.Web.Files;
using ChuvadiReader.Web.Hosting.Workers;
using Microsoft.AspNetCore.Http;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// W-2 (D-202, design section 6) and WT-28: when a person's worker itself dies, their next page says what happened and
/// offers "Start again", instead of a quiet, empty Home (Blazor reloading the page) or "Your session stopped. Please
/// reload" with a second reload needed. Deliberate stops say nothing.
/// </summary>
[Collection("gateway")]
[System.Runtime.Versioning.UnsupportedOSPlatform("windows")]
public class WorkerLostTests(GatewayFixture gateway) : IClassFixture<GatewayFixture>, IAsyncLifetime
{
    public async Task InitializeAsync()
    {
        foreach (var w in gateway.Pool.Running.ToList())
        {
            await gateway.Pool.StopAsync(w.Key);
        }
    }

    public Task DisposeAsync() => Task.CompletedTask;

    /// <summary>A page load as a browser sends it, with the old worker's antiforgery cookie still in the jar.</summary>
    private static HttpRequestMessage Visit(string path)
    {
        var r = new HttpRequestMessage(HttpMethod.Get, path);
        r.Headers.Add("Sec-Fetch-Mode", "navigate");
        r.Headers.Add("Sec-Fetch-Dest", "document");
        r.Headers.Add("Accept", "text/html");
        r.Headers.Add("Cookie", ".AspNetCore.Antiforgery.abc123=old-workers-token");
        return r;
    }

    private async Task<WorkerProcess> StartedAsync(HttpClient c, string user)
    {
        Assert.Equal(HttpStatusCode.OK, (await c.GetAsync("/")).StatusCode);
        return gateway.WorkerOf(user);
    }

    private static async Task KillAsync(WorkerProcess w)
    {
        w.Process.Kill();
        await w.Process.WaitForExitAsync();
    }

    [Fact]
    public async Task After_a_worker_dies_the_next_page_says_so_once_and_Start_again_goes_on()
    {
        using var c = gateway.Client("lost-asha");
        var first = await StartedAsync(c, "lost-asha");
        await KillAsync(first);

        var said = await c.SendAsync(Visit("/library?x=1"));
        var text = await said.Content.ReadAsStringAsync();
        Assert.Equal(HttpStatusCode.OK, said.StatusCode);
        Assert.Contains("Your documents were closed", text);
        Assert.Contains("Chuvadi&#39;s reader stopped for you.", text);   // N-5, Web UI's words (3 Dec)
        Assert.Contains("upload your files again", text);
        Assert.Contains("<a href=\"/library?x=1\">Start again</a>", text);
        Assert.Equal("no-store", said.Headers.CacheControl?.ToString());
        Assert.Contains(said.Headers.GetValues("Set-Cookie"), v => v.StartsWith(".AspNetCore.Antiforgery.abc123=;", StringComparison.Ordinal) && v.Contains("expires=Thu, 01 Jan 1970", StringComparison.OrdinalIgnoreCase));

        var again = await c.SendAsync(Visit("/library?x=1"));   // Start again
        Assert.Equal(HttpStatusCode.OK, again.StatusCode);
        Assert.Contains("blazor.web.js", await again.Content.ReadAsStringAsync());
        Assert.NotEqual(first.Id, gateway.WorkerOf("lost-asha").Id);
    }

    [Fact]
    public async Task The_circuit_scripts_and_fetches_do_not_use_up_the_message_for_the_page()
    {
        using var c = gateway.Client("lost-ravi");
        await KillAsync(await StartedAsync(c, "lost-ravi"));

        Assert.Equal(HttpStatusCode.OK, (await c.GetAsync("/")).StatusCode);   // no Sec-Fetch-Mode, no HTML asked for
        var fetch = new HttpRequestMessage(HttpMethod.Get, "/");
        fetch.Headers.Add("Sec-Fetch-Mode", "cors");
        Assert.Contains("blazor.web.js", await (await c.SendAsync(fetch)).Content.ReadAsStringAsync());

        Assert.Contains("Your documents were closed", await (await c.SendAsync(Visit("/"))).Content.ReadAsStringAsync());
    }

    [Fact]
    public async Task A_worker_stopped_on_purpose_or_a_sign_out_says_nothing()
    {
        using var c = gateway.Client("lost-mira");
        var w = await StartedAsync(c, "lost-mira");
        await gateway.Pool.StopAsync(w.Key);   // idle, sign-in ended, shutdown
        Assert.Contains("blazor.web.js", await (await c.SendAsync(Visit("/"))).Content.ReadAsStringAsync());

        await KillAsync(gateway.WorkerOf("lost-mira"));
        await gateway.Pool.EndAsync("lost-mira", null);   // then the person signed out
        Assert.Null(gateway.Pool.TakeLost(UserKey.FromSub("lost-mira")));
    }

    [Fact]
    public async Task A_worker_that_died_before_the_system_said_so_is_noticed_and_noted()
    {
        using var c = gateway.Client("lost-dev");
        var w = await StartedAsync(c, "lost-dev");
        w.Process.Kill();

        Assert.True(await gateway.Pool.NoticeEndAsync(w, GatewayRelay.LostWait));
        Assert.DoesNotContain(gateway.Pool.Running, r => r.Key == w.Key);
        Assert.NotNull(gateway.Pool.TakeLost(w.Key));
        Assert.Null(gateway.Pool.TakeLost(w.Key));   // said once
    }

    [Fact]
    public async Task A_live_worker_that_did_not_answer_is_not_called_lost()
    {
        using var c = gateway.Client("lost-kai");
        var w = await StartedAsync(c, "lost-kai");

        Assert.False(await gateway.Pool.NoticeEndAsync(w, TimeSpan.FromMilliseconds(200)));
        Assert.Null(gateway.Pool.TakeLost(w.Key));
    }

    [Fact]
    public async Task A_worker_ended_for_not_answering_says_so()
    {
        using var c = gateway.Client("lost-zed");
        var w = await StartedAsync(c, "lost-zed");
        using (var stop = System.Diagnostics.Process.Start("kill", ["-STOP", w.Id.ToString(System.Globalization.CultureInfo.InvariantCulture)]))
        {
            await stop.WaitForExitAsync();
        }

        try
        {
            for (var i = 0; i < 3; i++)
            {
                await gateway.Pool.SuperviseAsync(CancellationToken.None);
            }

            var said = await (await c.SendAsync(Visit("/"))).Content.ReadAsStringAsync();
            Assert.Contains("stopped answering for you, so the portal ended it", said);
        }
        finally
        {
            if (!w.HasExited)
            {
                w.Process.Kill();
            }
        }
    }

    [Theory]
    [InlineData("GET", "navigate", "document", null, true)]
    [InlineData("GET", "navigate", "iframe", null, false)]
    [InlineData("GET", "cors", "empty", null, false)]
    [InlineData("GET", "no-cors", "script", null, false)]
    [InlineData("POST", "navigate", "document", null, false)]
    [InlineData("GET", null, null, "text/html,application/xhtml+xml", true)]
    [InlineData("GET", null, null, "*/*", false)]
    public void A_page_visit_is_a_browser_loading_a_page(string method, string? mode, string? dest, string? accept, bool page)
    {
        var http = new DefaultHttpContext();
        http.Request.Method = method;
        if (mode is not null) http.Request.Headers["Sec-Fetch-Mode"] = mode;
        if (dest is not null) http.Request.Headers["Sec-Fetch-Dest"] = dest;
        if (accept is not null) http.Request.Headers.Accept = accept;

        Assert.Equal(page, GatewayRelay.IsPageVisit(http));
    }

    [Theory]
    [InlineData("//elsewhere.example/x", "/")]
    [InlineData("/\\elsewhere.example", "/%5Celsewhere.example")]   // escaped by the path itself: stays on the portal
    [InlineData("/reader", "/reader")]
    public async Task Start_again_only_ever_leads_back_onto_the_portal(string path, string href)
    {
        var http = new DefaultHttpContext();
        http.Request.Path = path;
        http.Response.Body = new MemoryStream();

        await GatewayRelay.LostPageAsync(http, new WorkerPool.LostWorker(DateTimeOffset.UtcNow, 137, false));

        http.Response.Body.Position = 0;
        Assert.Contains($"<a href=\"{href}\">Start again</a>", await new StreamReader(http.Response.Body).ReadToEndAsync());
    }
}
