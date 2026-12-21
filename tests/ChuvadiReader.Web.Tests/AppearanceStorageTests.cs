using System.Security.Claims;
using ChuvadiReader.Platform;
using ChuvadiReader.Web.Files;
using ChuvadiReader.Web.Platform;
using Microsoft.AspNetCore.Components.Authorization;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.JSInterop;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// W-10 (D-247 (b)): the portal keeps a person's appearance settings in their own browser, scoped to them, so they
/// outlast the session (W-11), and two people sharing a browser don't see each other's. The browser failing never
/// becomes an error.
/// </summary>
public sealed class AppearanceStorageTests
{
    private sealed class As(string? sub) : AuthenticationStateProvider
    {
        public override Task<AuthenticationState> GetAuthenticationStateAsync()
            => Task.FromResult(new AuthenticationState(sub is null
                ? new ClaimsPrincipal(new ClaimsIdentity())
                : new ClaimsPrincipal(new ClaimsIdentity([new Claim("sub", sub)], "test"))));
    }

    /// <summary>A browser's localStorage behind the portal's two functions; can be made to fail or go away.</summary>
    private sealed class FakeBrowser : IJSRuntime
    {
        public Dictionary<string, string> Stored { get; } = new(StringComparer.Ordinal);

        public Exception? Fails { get; set; }

        public ValueTask<TValue> InvokeAsync<TValue>(string identifier, object?[]? args)
            => InvokeAsync<TValue>(identifier, CancellationToken.None, args);

        public ValueTask<TValue> InvokeAsync<TValue>(string identifier, CancellationToken cancellationToken, object?[]? args)
        {
            if (Fails is not null)
            {
                throw Fails;
            }

            var key = (string)args![0]!;
            switch (identifier)
            {
                case "chvdPortal.appearanceGet":
                    return ValueTask.FromResult((TValue)(object?)(Stored.TryGetValue(key, out var v) ? v : null)!);
                case "chvdPortal.appearanceSet":
                    Stored[key] = (string)args[1]!;
                    return ValueTask.FromResult((TValue)(object)true);
                default:
                    throw new InvalidOperationException("Unexpected call " + identifier);
            }
        }
    }

    private static PortalAppearanceStorage For(FakeBrowser browser, string? sub) => new(new BrowserBridge(browser), new As(sub));

    [Fact]
    public async Task A_setting_is_kept_in_the_browser_and_read_back_in_a_later_session()
    {
        var browser = new FakeBrowser();
        await For(browser, "asha").SetAsync("theme", "dark");

        // A later session: a new connection, a new storage object, the same browser.
        Assert.Equal("dark", await For(browser, "asha").GetAsync("theme"));
        Assert.True(For(browser, "asha").KeepsAppearance);
    }

    [Fact]
    public async Task Each_key_is_scoped_to_the_person_by_a_hash_never_their_id()
    {
        var browser = new FakeBrowser();
        await For(browser, "asha@example.org").SetAsync("theme", "dark");

        var stored = Assert.Single(browser.Stored.Keys);
        Assert.Equal("chvd.appearance." + UserKey.FromSub("asha@example.org") + ".theme", stored);
        Assert.DoesNotContain("asha", stored, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Two_people_sharing_a_browser_do_not_see_each_others_settings()
    {
        var browser = new FakeBrowser();
        await For(browser, "asha").SetAsync("theme", "dark");
        await For(browser, "ravi").SetAsync("theme", "light");

        Assert.Equal("dark", await For(browser, "asha").GetAsync("theme"));
        Assert.Equal("light", await For(browser, "ravi").GetAsync("theme"));
        Assert.Null(await For(browser, "mira").GetAsync("theme"));
    }

    [Fact]
    public async Task No_one_signed_in_reads_nothing_and_keeps_nothing()
    {
        var browser = new FakeBrowser();
        await For(browser, null).SetAsync("theme", "dark");

        Assert.Empty(browser.Stored);
        Assert.Null(await For(browser, null).GetAsync("theme"));
    }

    [Fact]
    public async Task The_greeting_name_is_kept_in_the_persons_browser_D251()
    {
        // D-251 (patch 46): the name the greeting uses is one of the appearance keys, so it lives in the browser too.
        Assert.Contains(ChuvadiReader.Core.Documents.UserProfileService.StorageKey, ChuvadiReader.Core.Storage.AppearanceSettings.Keys);

        var browser = new FakeBrowser();
        await For(browser, "asha").SetAsync(ChuvadiReader.Core.Documents.UserProfileService.StorageKey, "ஆஷா");

        Assert.Equal("ஆஷா", await For(browser, "asha").GetAsync(ChuvadiReader.Core.Documents.UserProfileService.StorageKey));
        Assert.Null(await For(browser, "ravi").GetAsync(ChuvadiReader.Core.Documents.UserProfileService.StorageKey));
    }

    [Fact]
    public async Task A_value_too_long_for_a_setting_is_not_kept()
    {
        var browser = new FakeBrowser();
        await For(browser, "asha").SetAsync("theme", new string('x', PortalAppearanceStorage.MaxValueLength + 1));
        await For(browser, "asha").SetAsync("scale", new string('1', PortalAppearanceStorage.MaxValueLength));

        Assert.Equal(["chvd.appearance." + UserKey.FromSub("asha") + ".scale"], browser.Stored.Keys);
    }

    [Theory]
    [MemberData(nameof(BrowserFailures))]
    public async Task A_browser_that_is_gone_or_refuses_gives_the_defaults_and_no_error(Exception failure)
    {
        var browser = new FakeBrowser { Fails = failure };
        var storage = For(browser, "asha");

        Assert.Null(await storage.GetAsync("theme"));
        await storage.SetAsync("theme", "dark");   // does not throw
    }

    public static TheoryData<Exception> BrowserFailures() => new()
    {
        new JSDisconnectedException("gone"),
        new JSException("storage blocked"),
        new TaskCanceledException(),
        new InvalidOperationException("no interop yet"),
    };

    [Fact]
    public void The_portal_registers_its_browser_storage_in_place_of_the_apps_default()
    {
        var services = new ServiceCollection();
        Program.AddReader(services);

        var last = services.Last(d => d.ServiceType == typeof(IAppearanceStorage));
        Assert.Equal(typeof(PortalAppearanceStorage), last.ImplementationType);
        Assert.Equal(ServiceLifetime.Scoped, last.Lifetime);
    }
}
