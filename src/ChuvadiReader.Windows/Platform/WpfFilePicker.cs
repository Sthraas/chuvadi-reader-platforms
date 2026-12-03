using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Microsoft.Win32;

namespace ChuvadiReader.Windows.Platform;

/// <summary>Native Windows file/folder dialogs (built into WPF — no extra package).</summary>
public sealed class WpfFilePicker : IFilePicker
{
    private readonly SaveFolderService _saveFolders;

    public WpfFilePicker(SaveFolderService saveFolders) => _saveFolders = saveFolders;

    public Task<string?> PickDocumentAsync(CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new OpenFileDialog
            {
                Title = "Open a document",
                Filter =
                    "All supported (*.pdf;*.docx;*.xlsx;*.md;*.markdown;*.txt;*.log;*.html;*.htm)|" +
                    "*.pdf;*.docx;*.xlsx;*.md;*.markdown;*.txt;*.log;*.html;*.htm|" +
                    "Documents (*.pdf;*.docx;*.xlsx)|*.pdf;*.docx;*.xlsx|" +
                    "PDF (*.pdf)|*.pdf|" +
                    "Word (*.docx)|*.docx|" +
                    "Excel (*.xlsx)|*.xlsx|" +
                    "Markdown (*.md;*.markdown)|*.md;*.markdown|" +
                    "Text (*.txt;*.log)|*.txt;*.log|" +
                    "HTML (*.html;*.htm)|*.html;*.htm|" +
                    "All files (*.*)|*.*",
                CheckFileExists = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<IReadOnlyList<string>> PickDocumentsAsync(CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<IReadOnlyList<string>>(System.Array.Empty<string>());
        }

        var picked = dispatcher.Invoke<IReadOnlyList<string>>(() =>
        {
            var dlg = new OpenFileDialog
            {
                Title = "Add PDF documents",
                Filter = "PDF (*.pdf)|*.pdf|All files (*.*)|*.*",
                Multiselect = true,
                CheckFileExists = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileNames : System.Array.Empty<string>();
        });

        return Task.FromResult(picked);
    }

    public Task<string?> PickSaveSessionAsync(string suggestedName, CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new SaveFileDialog
            {
                Title = "Save bench session",
                Filter = "Chuvadi session (*.json)|*.json",
                DefaultExt = ".json",
                FileName = suggestedName,
                InitialDirectory = _saveFolders.ResolveSaveFolder(),
                AddExtension = true,
                OverwritePrompt = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<string?> PickOpenSessionAsync(CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new OpenFileDialog
            {
                Title = "Open bench session",
                Filter = "Chuvadi session (*.json)|*.json|All files (*.*)|*.*",
                CheckFileExists = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<string?> PickCertificateAsync(CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new OpenFileDialog
            {
                Title = "Choose a signing certificate",
                Filter = "Certificate with private key (*.pfx;*.p12)|*.pfx;*.p12|All files (*.*)|*.*",
                CheckFileExists = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<string?> PickSavePdfAsync(string suggestedName, CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new SaveFileDialog
            {
                Title = "Save PDF",
                Filter = "PDF (*.pdf)|*.pdf",
                DefaultExt = ".pdf",
                FileName = suggestedName,
                InitialDirectory = _saveFolders.ResolveSaveFolder(),
                AddExtension = true,
                OverwritePrompt = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<string?> PickSaveImageAsync(string suggestedName, CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new SaveFileDialog
            {
                Title = "Save image",
                Filter = "PNG image (*.png)|*.png",
                DefaultExt = ".png",
                FileName = suggestedName,
                InitialDirectory = _saveFolders.ResolveSaveFolder(),
                AddExtension = true,
                OverwritePrompt = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<string?> PickFolderAsync(CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<string?>(null);
        }

        var picked = dispatcher.Invoke(() =>
        {
            var dlg = new OpenFolderDialog
            {
                Title = "Choose output folder",
                InitialDirectory = _saveFolders.ResolveSaveFolder(),
            };

            return ShowOwned(dlg) == true ? dlg.FolderName : null;
        });

        return Task.FromResult(picked);
    }

    public Task<IReadOnlyList<string>> PickImagesAsync(CancellationToken ct = default)
    {
        var dispatcher = Application.Current?.Dispatcher;
        if (dispatcher is null)
        {
            return Task.FromResult<IReadOnlyList<string>>(System.Array.Empty<string>());
        }

        var picked = dispatcher.Invoke<IReadOnlyList<string>>(() =>
        {
            var dlg = new OpenFileDialog
            {
                Title = "Fetch images",
                Filter =
                    "Images (*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.tif;*.tiff;*.webp)|" +
                    "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.tif;*.tiff;*.webp|" +
                    "All files (*.*)|*.*",
                Multiselect = true,
                CheckFileExists = true,
            };

            return ShowOwned(dlg) == true ? dlg.FileNames : System.Array.Empty<string>();
        });

        return Task.FromResult(picked);
    }

    /// <summary>NEW-3: every dialog is owned by the app's window, so Windows centres it on the screen that
    /// window is on. Without an owner Windows placed it from an old remembered spot, which after a monitor
    /// was unplugged was off-screen (and, being modal, it blocked the app until Esc). The window is first put
    /// back on a connected screen if a screen change left it off one.</summary>
    private static bool? ShowOwned(CommonDialog dlg)
    {
        if (Application.Current?.MainWindow is MainWindow { IsVisible: true } main
            && main.WindowState != WindowState.Minimized)
        {
            main.KeepOnConnectedScreen();
            return dlg.ShowDialog(main);
        }

        return dlg.ShowDialog();
    }
}
