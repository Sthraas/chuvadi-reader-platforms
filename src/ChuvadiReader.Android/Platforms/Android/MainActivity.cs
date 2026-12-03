using ChuvadiReader.Platform;
using ChuvadiReader.Android.Platform;
using global::Android.App;
using global::Android.Content;
using global::Android.Content.PM;
using global::Android.Content.Res;
using global::Android.OS;
using AndroidX.Activity;

namespace ChuvadiReader.Android;

/// <summary>
/// The single activity. SingleTask, so "Open with" / "Share" from another app reuses the running
/// Reader (a new tab) instead of starting a second copy. It declares every configuration change, so
/// rotation, split screen, resizing and keyboard changes never recreate it: the Blazor UI keeps its
/// state, relays out, and the form factor (phone / tablet) is re-evaluated.
/// </summary>
[Activity(
    Theme = "@style/Maui.SplashTheme",
    MainLauncher = true,
    Exported = true,
    LaunchMode = LaunchMode.SingleTask,
    ResizeableActivity = true,
    ConfigurationChanges = ConfigChanges.ScreenSize | ConfigChanges.Orientation | ConfigChanges.UiMode
                         | ConfigChanges.ScreenLayout | ConfigChanges.SmallestScreenSize | ConfigChanges.Density
                         | ConfigChanges.Keyboard | ConfigChanges.KeyboardHidden | ConfigChanges.Navigation)]
// Open with… (file managers, mail, browsers' downloads). D-205: text, Markdown and HTML too, as the in-app picker.
[IntentFilter(
    new[] { Intent.ActionView },
    Categories = new[] { Intent.CategoryDefault, Intent.CategoryBrowsable },
    DataSchemes = new[] { "content" },
    DataMimeTypes = new[] { DocumentTypes.Pdf, DocumentTypes.Docx, DocumentTypes.Xlsx,
                            DocumentTypes.Text, DocumentTypes.Markdown, DocumentTypes.MarkdownX, DocumentTypes.Html })]
// Share to Chuvadi (D-205: text, Markdown and HTML files too; Android then also lists Chuvadi for shared links and text,
// which DocumentImport answers in words).
[IntentFilter(
    new[] { Intent.ActionSend },
    Categories = new[] { Intent.CategoryDefault },
    DataMimeTypes = new[] { DocumentTypes.Pdf, DocumentTypes.Docx, DocumentTypes.Xlsx,
                            DocumentTypes.Text, DocumentTypes.Markdown, DocumentTypes.MarkdownX, DocumentTypes.Html })]
public sealed class MainActivity : MauiAppCompatActivity
{
    private BackCallback? _back;

    protected override void OnCreate(Bundle? savedInstanceState)
    {
        StartupTimeline.Mark("activity");
        StartupTimeline.EnableIf(Intent);
        // Recreated after Android ended the app in the background: come back on the same screen (AT-11).
        SessionRoute.Restore(savedInstanceState);
        base.OnCreate(savedInstanceState);
        SystemBars.Apply(this);

        // Back gesture: the Ui gets the first chance (close a question, sheet, card or drawer), then Home
        // (D-234), then leaving the app, asking first about unsaved work. BlazorWebView's own callback (its
        // history) is never reached: the dispatcher asks the most recently added callback first, and BlazorWebView
        // adds its own when its handler connects, after this; so ours is re-added then (MainPage) and on every
        // resume (PutBackFirst).
        _back = new BackCallback(this);
        OnBackPressedDispatcher.AddCallback(this, _back);

        Deliver(Intent);

        // D-240: once per start, in the background, delete working copies nothing points at.
        if (IPlatformApplication.Current?.Services is { } services)
        {
            WorkingCopyTidy.RunOnce(services);
        }
    }

    protected override void OnNewIntent(Intent? intent)
    {
        base.OnNewIntent(intent);
        Deliver(intent);
    }

    protected override void OnActivityResult(int requestCode, Result resultCode, Intent? data)
    {
        if (!ActivityResults.Complete(requestCode, resultCode, data))
        {
            base.OnActivityResult(requestCode, resultCode, data);
        }
    }

    public override void OnConfigurationChanged(Configuration newConfig)
    {
        base.OnConfigurationChanged(newConfig);
        Service<AndroidPlatformInfo>()?.OnConfigurationChanged(newConfig);
    }

    protected override void OnSaveInstanceState(Bundle outState)
    {
        SessionRoute.Save(outState);
        base.OnSaveInstanceState(outState);
    }

    protected override void OnPause()
    {
        // Android may end a background app without warning: let the Ui save drafts and the session now.
        _ = Service<AndroidLifecycle>()?.RaiseSuspendingAsync();
        base.OnPause();
    }

    protected override void OnResume()
    {
        base.OnResume();
        PutBackFirst();
        (Microsoft.Maui.Controls.Application.Current as App)?.RecheckWebView();
        Service<AndroidLifecycle>()?.RaiseResumed();
    }

    /// <summary>Makes our Back callback the first one asked again (see OnCreate).</summary>
    internal void PutBackFirst()
    {
        if (_back is null)
        {
            return;
        }

        _back.Remove();
        OnBackPressedDispatcher.AddCallback(this, _back);
    }

    private static T? Service<T>()
        where T : class
        => IPlatformApplication.Current?.Services.GetService<T>();

    private static void Deliver(Intent? intent)
    {
        if (intent is not null)
        {
            Service<DocumentImport>()?.HandleIntent(intent);
        }
    }

    private sealed class BackCallback(MainActivity activity) : OnBackPressedCallback(true)
    {
        public override void HandleOnBackPressed()
        {
            var lifecycle = Service<AndroidLifecycle>();
            if (lifecycle?.RaiseBackRequested() == true)
            {
                return;   // a question, a sheet, a card or measure took it
            }

            // D-234 (AT-40): the web view's history is never walked (every file opened added a Home → Reader step to
            // it, so Back went on and on). Anywhere but Home, Back goes Home; on Home it leaves the app.
            if (lifecycle?.RaiseHomeRequested() == true)
            {
                return;
            }

            // D-190: leaving with unsaved work is held; the Ui asks about it, and the app leaves only when the
            // person has answered.
            if (Service<IUnsavedWork>() is { HasUnsavedWork: true } work)
            {
                AskThenLeave(work);
                return;
            }

            Leave();
        }

        private void Leave()
        {
            // What Android itself does for a root activity's Back (Android 12 and later): the task goes to the back and
            // the app stays as it was, so opening it again returns to Home. Nothing else (MAUI's history) sees it.
            activity.MoveTaskToBack(true);
        }

        private bool _asking;

        private async void AskThenLeave(IUnsavedWork work)
        {
            if (_asking)
            {
                return; // the question is already on screen
            }

            _asking = true;
            bool go;
            try
            {
                go = await work.ConfirmCloseAsync();
            }
            catch (Exception ex)
            {
                // The question could not be shown: never trap the person in the app.
                global::Android.Util.Log.Warn("Chuvadi", $"Close question failed: {ex.Message}");
                go = true;
            }
            finally
            {
                _asking = false;
            }

            if (go)
            {
                // The Ui may have moved to show the question (Arrange, for desks not saved): the app leaves from Home,
                // so opening it again comes back on Home, where Back was pressed (D-234).
                activity.RunOnUiThread(() =>
                {
                    Service<AndroidLifecycle>()?.RaiseHomeRequested();
                    Leave();
                });
            }
        }
    }
}
