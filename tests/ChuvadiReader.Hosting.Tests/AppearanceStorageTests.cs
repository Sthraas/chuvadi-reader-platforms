using System.Collections.Concurrent;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Core.Theme;
using ChuvadiReader.Hosting;
using ChuvadiReader.Platform;
using Microsoft.Extensions.DependencyInjection;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>W-10 (D-247 (b)): a host may keep the appearance settings apart (the portal: only in the person's browser).
/// Then they go there and nowhere else, and everything else stays in the app's state, as before.</summary>
public class AppearanceStorageTests
{
    private sealed class Store : IAppStorage
    {
        public ConcurrentDictionary<string, string> Values { get; } = new();

        public Task<string?> GetAsync(string key, CancellationToken ct = default) => Task.FromResult(Values.TryGetValue(key, out var v) ? v : null);

        public Task SetAsync(string key, string value, CancellationToken ct = default)
        {
            Values[key] = value;
            return Task.CompletedTask;
        }
    }

    private sealed class Browser : IAppearanceStorage
    {
        public ConcurrentDictionary<string, string> Values { get; } = new();

        public bool KeepsAppearance => true;

        public Task<string?> GetAsync(string key, CancellationToken ct = default) => Task.FromResult(Values.TryGetValue(key, out var v) ? v : null);

        public Task SetAsync(string key, string value, CancellationToken ct = default)
        {
            Values[key] = value;
            return Task.CompletedTask;
        }
    }

    [Fact]
    public async Task On_a_host_that_keeps_appearance_apart_it_goes_there_and_nowhere_else()
    {
        var state = new Store();
        var browser = new Browser();
        var theme = new ThemeService(state, browser);
        var prefs = new PreferencesService(state, browser);

        await theme.SetAsync(ChuvadiTheme.Dark);
        await prefs.SetUiScaleAsync(125);
        await prefs.SetNamingAsync(ChuvadiReader.Core.Documents.NewFileNaming.Copy);

        Assert.Equal("Dark", browser.Values["theme"]);
        Assert.Equal("125", browser.Values[PreferencesService.UiScaleKey]);
        Assert.False(state.Values.ContainsKey("theme"));
        Assert.False(state.Values.ContainsKey(PreferencesService.UiScaleKey));
        Assert.True(state.Values.ContainsKey(PreferencesService.NamingKey));   // not appearance: stays with the app's state
        Assert.False(browser.Values.ContainsKey(PreferencesService.NamingKey));

        var profile = new ChuvadiReader.Core.Documents.UserProfileService(state, null, browser);   // D-251: the greeting name goes there too
        await profile.SetPreferredNameAsync("Arun");
        Assert.Equal("Arun", browser.Values["name"]);
        Assert.False(state.Values.ContainsKey("name"));

        // A new visit reads them back from the browser.
        var again = new ThemeService(new Store(), browser);
        await again.HydrateAsync();
        Assert.Equal(ChuvadiTheme.Dark, again.Current);
    }

    [Fact]
    public async Task On_the_desktop_everything_stays_in_the_apps_state()
    {
        var state = new Store();
        var theme = new ThemeService(state, new NoAppearanceStorage());
        await theme.SetAsync(ChuvadiTheme.Dark);
        Assert.Equal("Dark", state.Values["theme"]);
        Assert.Same(state, AppearanceSettings.Route(state, null));
        Assert.Same(state, AppearanceSettings.Route(state, new NoAppearanceStorage()));
    }

    [Fact]
    public void The_appearance_keys_are_appearance_only()
    {
        Assert.Equal(
            ["bench.perRow", "greeting.tamil", "name", "page-stepper", "reading.default-fit", "reduce-motion", "theme", "ui-scale"],
            AppearanceSettings.Keys.Order(StringComparer.Ordinal));
        Assert.DoesNotContain("save-folder", AppearanceSettings.Keys);    // paths never go to the browser
        Assert.DoesNotContain(PreferencesService.SplashKey, AppearanceSettings.Keys);   // the desktop host reads it before Blazor
    }

    [Fact]
    public async Task A_host_registered_appearance_store_reaches_the_settings_services()
    {
        var services = new ServiceCollection();
        var browser = new Browser();
        services.AddSingleton<IAppearanceStorage>(browser);
        services.AddChuvadiReader(AppStateLifetime.Process);
        services.AddSingleton<IAppStorage>(new Store());
        using var provider = services.BuildServiceProvider();

        await provider.GetRequiredService<ThemeService>().SetAsync(ChuvadiTheme.Dark);
        Assert.Equal("Dark", browser.Values["theme"]);
    }
}
