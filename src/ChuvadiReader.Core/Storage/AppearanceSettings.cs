using ChuvadiReader.Platform;

namespace ChuvadiReader.Core.Storage;

/// <summary>
/// W-10 (D-247 (b)): the appearance settings, which a host may keep apart from the rest of the app's state
/// (<see cref="IAppearanceStorage"/>; the portal keeps them only in the person's browser), the greeting name with them
/// (D-251). Everything else (folders, recent files, paths, how new files are named) stays in <see cref="IAppStorage"/>.
/// </summary>
public static class AppearanceSettings
{
    /// <summary>The keys that go to the host's appearance store when it keeps one.</summary>
    public static readonly IReadOnlySet<string> Keys = new HashSet<string>(StringComparer.Ordinal)
    {
        Theme.ThemeService.StorageKey,
        PreferencesService.UiScaleKey,
        PreferencesService.ReduceMotionKey,
        PreferencesService.DefaultFitKey,
        PreferencesService.PageStepperKey,
        PreferencesService.DesksPerRowKey,
        PreferencesService.TamilGreetingKey,
        Documents.UserProfileService.StorageKey,   // D-251: the greeting name goes with the appearance settings (D-247)
    };

    /// <summary>The store a settings service reads and writes: <paramref name="storage"/> as it is, unless the host
    /// keeps appearance apart, in which case the appearance keys go there and nowhere else.</summary>
    public static IAppStorage Route(IAppStorage storage, IAppearanceStorage? appearance) =>
        appearance is { KeepsAppearance: true } ? new Routed(storage, appearance) : storage;

    private sealed class Routed(IAppStorage rest, IAppearanceStorage appearance) : IAppStorage
    {
        public Task<string?> GetAsync(string key, CancellationToken ct = default) =>
            Keys.Contains(key) ? appearance.GetAsync(key, ct) : rest.GetAsync(key, ct);

        public Task SetAsync(string key, string value, CancellationToken ct = default) =>
            Keys.Contains(key) ? appearance.SetAsync(key, value, ct) : rest.SetAsync(key, value, ct);
    }
}
