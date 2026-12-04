namespace ChuvadiReader.Core.Reader;

/// <summary>The four modes of a PDF tab (D-10 left bar).</summary>
public enum DocMode
{
    Read,
    Mark,
    Arrange,
    Protect,
}

/// <summary>One entry in the Ctrl K command bar.</summary>
/// <param name="Id">Stable id (used to de-duplicate and for tests).</param>
/// <param name="Label">What people see and search.</param>
/// <param name="Group">Section heading in the command bar (Go to, Document, View, Mark, …).</param>
/// <param name="Icon">LiPicons key.</param>
/// <param name="Keys">Shortcut hint, e.g. "Ctrl P"; null for none.</param>
/// <param name="Run">The action.</param>
/// <param name="DisabledReason">When not null the command is shown greyed with this reason.</param>
/// <param name="Keywords">Extra search words.</param>
public sealed record ShellCommand(
    string Id,
    string Label,
    string Group,
    string Icon,
    string? Keys,
    Func<Task> Run,
    string? DisabledReason = null,
    string? Keywords = null)
{
    public bool IsEnabled => DisabledReason is null;

    /// <summary>Shown greyed out although it runs: running it tells the person why the action is off here
    /// (a touch screen has no tooltip to carry <see cref="DisabledReason"/>; D-187).</summary>
    public bool Dimmed { get; init; }
}

/// <summary>A message shown bottom-right after an action (States &amp; Feedback).</summary>
public sealed record ShellMessage(
    Guid Id,
    string Text,
    bool IsError,
    string? ActionLabel,
    Func<Task>? Action);

/// <summary>
/// Shared state for the D-10 shell: which mode the active tab is in, the page counter the
/// top bar shows, the Document menu, the Ctrl K command registry, the status-bar activity
/// line and messages. Pages (Reader, Arrange, Protect) publish into it; the layout reads it.
/// Host-agnostic: no UI or JS here.
/// </summary>
public sealed class ShellService
{
    private readonly ChuvadiReader.Core.Engine.IViewEngine? _viewEngine;

    /// <param name="viewEngine">Step 3 (D-202): what a page operation leaves out is read in the engine where the host has one.</param>
    public ShellService(ChuvadiReader.Core.Engine.IViewEngine? viewEngine = null) => _viewEngine = viewEngine;

    private readonly Dictionary<string, DocMode> _tabModes = new();
    private readonly Dictionary<object, IReadOnlyList<ShellCommand>> _commands = new();
    private readonly List<ShellMessage> _messages = new();
    private readonly object _gate = new();

    /// <summary>Raised whenever anything the shell chrome shows changes.</summary>
    public event Action? Changed;

    // ── Mode ──────────────────────────────────────────────────────────────

    /// <summary>The current mode of the active document view.</summary>
    public DocMode Mode { get; private set; } = DocMode.Read;

    /// <summary>The page that handles mode requests while it is mounted (the Reader).
    /// Returns true when it handled the request.</summary>
    public Func<DocMode, Task<bool>>? ModeHandler { get; set; }

    /// <summary>Remember the mode for a tab and make it current.</summary>
    public void SetMode(DocMode mode, string? tabId = null)
    {
        if (tabId is not null)
        {
            lock (_gate)
            {
                _tabModes[tabId] = mode;
            }
        }

        if (Mode != mode)
        {
            Mode = mode;
            Changed?.Invoke();
        }
    }

    /// <summary>The last mode a tab was in (Read when unknown).</summary>
    public DocMode ModeFor(string? tabId)
    {
        lock (_gate)
        {
            return tabId is not null && _tabModes.TryGetValue(tabId, out var m) ? m : DocMode.Read;
        }
    }

    /// <summary>Forget a closed tab's mode.</summary>
    public void ForgetTab(string tabId)
    {
        lock (_gate)
        {
            _tabModes.Remove(tabId);
        }
    }

    /// <summary>The verb used on Home resume cards: Reading, Marking, Arranging, Protecting.</summary>
    public static string Gerund(DocMode mode) => mode switch
    {
        DocMode.Mark => "Marking",
        DocMode.Arrange => "Arranging",
        DocMode.Protect => "Protecting",
        _ => "Reading",
    };

    // ── Top-bar counter (‹ 2 / 13 ›) ──────────────────────────────────────

    public int CounterCurrent { get; private set; }

    public int CounterTotal { get; private set; }

    /// <summary>"page", "section", "line" or "sheet".</summary>
    public string CounterUnit { get; private set; } = "page";

    public bool HasCounter => CounterTotal > 0;

    /// <summary>How far ‹ and › move (2 in a two-page spread).</summary>
    public int CounterStep { get; private set; } = 1;

    public void SetCounterStep(int step)
    {
        step = Math.Max(1, step);
        if (step != CounterStep)
        {
            CounterStep = step;
            Changed?.Invoke();
        }
    }

    /// <summary>D-190: set by the Reader page while it is shown. Saves the active tab's unsaved marks, into the
    /// file (false) or as a new PDF the person picks (true). Returns null when they are saved, an empty string
    /// when the person backed out of the save, or the reason it failed.</summary>
    public Func<bool, Task<string?>>? SaveMarksHandler { get; set; }

    /// <summary>D-195: set by the Reader page while it is shown. Saves the active tab's edited bookmarks into the
    /// file, as "Save bookmarks" does. Returns null when they are saved, otherwise why not.</summary>
    public Func<Task<string?>>? SaveBookmarksHandler { get; set; }

    /// <summary>D-198: set by the layout. Shows what a page operation will leave out of each file and returns
    /// whether the person chose to go on.</summary>
    public Func<IReadOnlyList<ChuvadiReader.Core.Documents.PageOperationFile>, Task<bool>>? PageOperationAskHandler { get; set; }

    private readonly HashSet<string> _pageOpsAccepted = new(StringComparer.Ordinal);

    /// <summary>D-198, until Pdf 3.35.1: call before every page operation (Merge, Split and extract, anything
    /// Arrange writes) with the files it takes pages from. AT-45 (D-239): the question is asked only when at least
    /// one file would lose something; it then names what each file will not have and whether it has layers.
    /// Otherwise the operation goes straight on. A file the person agreed to (or that loses nothing) is not asked
    /// about again while the app runs. True means go on.</summary>
    public async Task<bool> ConfirmPageOperationAsync(IEnumerable<string?> paths)
    {
        var all = paths.Where(p => !string.IsNullOrEmpty(p)).Select(p => p!).Distinct(StringComparer.Ordinal).ToList();

        // WT-32, D-225 (2): the locks first, before anything is asked about what the new file loses.
        if (!await UnlockForPageOperationAsync(all).ConfigureAwait(false)) return false;

        var list = all.ToList();
        lock (_pageOpsAccepted) list.RemoveAll(_pageOpsAccepted.Contains);
        if (list.Count > 0 && PageOperationAskHandler is { } handler)
        {
            var files = await Task.Run(() => list.Select(p => ChuvadiReader.Core.Documents.PageOperationCheck.Inspect(p, _viewEngine)).ToList()).ConfigureAwait(false);
            if (files.Any(f => f.LosesSomething) && !await handler(files).ConfigureAwait(false)) return false;   // AT-45
            lock (_pageOpsAccepted) foreach (var path in list) _pageOpsAccepted.Add(path);
        }

        return await ChooseNewFileLockAsync(all).ConfigureAwait(false);
    }

    /// <summary>Said when a page operation's file is locked with an open password that wasn't given (WT-32).</summary>
    public static string LockedFirstText(string fileName) =>
        $"{fileName} is locked with a password. Open and unlock it first, then try again.";

    /// <summary>Set by the layout: asks for a password; returns what was typed, or null when the person cancels
    /// (D-225 (2)).</summary>
    public Func<PasswordQuestion, Task<string?>>? PasswordAskHandler { get; set; }

    /// <summary>WT-32 and D-225 (2), before a page operation: a file still locked with an open password stops it here,
    /// said at once; a file whose permissions forbid assembling its pages asks for its permissions password (as Mark
    /// does, D-207), again after a wrong one, until it is given or the person cancels. Files that aren't readable
    /// PDFs (pictures on a desk) are left to the operation. True means go on.</summary>
    public async Task<bool> UnlockForPageOperationAsync(IReadOnlyList<string> paths)
    {
        foreach (var path in paths)
        {
            var name = Path.GetFileName(path);
            bool forbidden;
            try
            {
                forbidden = await Task.Run(() => ChuvadiReader.Core.Documents.NewFileLock.AssembleForbidden(path)).ConfigureAwait(false);
            }
            catch (Chuvadi.Pdf.Primitives.PdfPasswordRequiredException)
            {
                Notify(LockedFirstText(name), isError: true);
                return false;
            }
            catch (Exception ex) when (ex is not OperationCanceledException)
            {
                continue;
            }

            string? error = null;
            while (forbidden)
            {
                if (PasswordAskHandler is not { } ask) return false;
                var typed = await ask(new PasswordQuestion("Permissions password",
                    ChuvadiReader.Core.Documents.NewFileLock.AssembleNeedsOwnerText(name), error)).ConfigureAwait(false);
                if (typed is null) return false;
                error = await Task.Run(() => ChuvadiReader.Core.Documents.NewFileLock.GiveOwnerPassword(path, typed)).ConfigureAwait(false);
                forbidden = error is not null;
            }
        }

        return true;
    }

    /// <summary>Set by the layout: asks the person to pick one of a question's options; returns the index picked,
    /// or null when they cancel (D-223).</summary>
    public Func<ChoiceQuestion, Task<int?>>? ChoiceAskHandler { get; set; }

    /// <summary>Asks <paramref name="question"/>; null when the person cancels or nothing can ask.</summary>
    public Task<int?> AskChoiceAsync(ChoiceQuestion question) =>
        ChoiceAskHandler is { } ask ? ask(question) : Task.FromResult<int?>(null);

    /// <summary>D-223: the question when a new file's sources are locked in different ways.</summary>
    public static ChoiceQuestion NewFileLockQuestion(IReadOnlyList<ChuvadiReader.Core.Documents.LockChoice> choices) => new(
        "Which lock should the new file have?",
        "These files are locked in different ways. The new file can keep only one lock: its open password and what it allows.",
        choices.Select(c => new ChoiceOption(
            "The lock of " + (c.FileNames.Count switch
            {
                1 => c.FileNames[0],
                2 => $"{c.FileNames[0]} and {c.FileNames[1]}",
                _ => $"{c.FileNames[0]} and {c.FileNames.Count - 1} more",
            }),
            char.ToUpperInvariant(c.Description[0]) + c.Description[1..] + ".")).ToList());

    public async Task<bool> ChooseNewFileLockAsync(IReadOnlyList<string> paths)
    {
        IReadOnlyList<ChuvadiReader.Core.Documents.LockChoice> choices;
        try
        {
            choices = await Task.Run(() => ChuvadiReader.Core.Documents.NewFileLock.Choices(paths)).ConfigureAwait(false);
        }
        catch (Exception)
        {
            return true;
        }

        if (choices.Count < 2) return true;
        if (await AskChoiceAsync(NewFileLockQuestion(choices)).ConfigureAwait(false) is not { } picked) return false;
        ChuvadiReader.Core.Documents.NewFileLock.Choose(choices, picked);
        return true;
    }

    /// <summary>Set by the page that owns the counter; called with a 1-based target.</summary>
    public Func<int, Task>? CounterHandler { get; set; }

    public void SetCounter(int current, int total, string unit = "page")
    {
        if (current == CounterCurrent && total == CounterTotal && unit == CounterUnit)
        {
            return;
        }

        CounterCurrent = current;
        CounterTotal = total;
        CounterUnit = unit;
        Changed?.Invoke();
    }

    public void ClearCounter() => SetCounter(0, 0);

    public Task GoToAsync(int target)
    {
        if (CounterHandler is null || CounterTotal <= 0)
        {
            return Task.CompletedTask;
        }

        target = Math.Clamp(target, 1, CounterTotal);
        return CounterHandler(target);
    }

    // ── Document menu ─────────────────────────────────────────────────────

    /// <summary>Items for the top-bar Document ▾ menu, published by the active page.</summary>
    public IReadOnlyList<ShellCommand> DocumentMenu { get; private set; } = Array.Empty<ShellCommand>();

    public void SetDocumentMenu(IReadOnlyList<ShellCommand>? items)
    {
        DocumentMenu = items ?? Array.Empty<ShellCommand>();
        Changed?.Invoke();
    }

    // ── Global commands ───────────────────────────────────────────────────

    private string _globalSignature = string.Empty;

    /// <summary>The shell's own commands (Open, Settings, Go to, modes, themes, tabs) as MainLayout
    /// last published them — the ones the Ctrl K bar lists before the page commands. Hosts read them
    /// through IAppCommands for a native menu bar (Mac Test M-01, M-11).</summary>
    public IReadOnlyList<ShellCommand> GlobalCommands { get; private set; } = Array.Empty<ShellCommand>();

    /// <summary>Publishes the shell's own commands. Raises <see cref="Changed"/> only when an id, label,
    /// shortcut or disabled reason differs, so calling it on every render can't loop.</summary>
    public void SetGlobalCommands(IReadOnlyList<ShellCommand>? commands)
    {
        var list = commands ?? Array.Empty<ShellCommand>();
        var signature = string.Join('\n', list.Select(c => $"{c.Id}\t{c.Label}\t{c.Keys}\t{c.DisabledReason}"));
        if (signature == _globalSignature)
        {
            GlobalCommands = list; // fresh delegates, same content
            return;
        }

        _globalSignature = signature;
        GlobalCommands = list;
        Changed?.Invoke();
    }

    // ── Ctrl K ────────────────────────────────────────────────────────────

    /// <summary>Publish (or replace) the commands an owner contributes.</summary>
    public void RegisterCommands(object owner, IReadOnlyList<ShellCommand> commands)
    {
        lock (_gate)
        {
            _commands[owner] = commands;
        }

        Changed?.Invoke();
    }

    public void UnregisterCommands(object owner)
    {
        bool removed;
        lock (_gate)
        {
            removed = _commands.Remove(owner);
        }

        if (removed)
        {
            Changed?.Invoke();
        }
    }

    /// <summary>Every registered command, de-duplicated by id (the latest registration wins).</summary>
    public IReadOnlyList<ShellCommand> Commands
    {
        get
        {
            var byId = new Dictionary<string, ShellCommand>();
            List<IReadOnlyList<ShellCommand>> lists;
            lock (_gate)
            {
                lists = _commands.Values.ToList();
            }

            foreach (var list in lists)
            {
                foreach (var c in list)
                {
                    byId[c.Id] = c;
                }
            }

            return byId.Values.ToList();
        }
    }

    /// <summary>Simple ranked search: label prefix, then word prefix, then substring, then keywords.</summary>
    public static IReadOnlyList<ShellCommand> Search(IEnumerable<ShellCommand> commands, string? query)
    {
        var q = (query ?? string.Empty).Trim();
        if (q.Length == 0)
        {
            return commands.ToList();
        }

        static int Score(ShellCommand c, string q)
        {
            var label = c.Label;
            if (label.StartsWith(q, StringComparison.OrdinalIgnoreCase))
            {
                return 0;
            }

            foreach (var w in label.Split(' ', StringSplitOptions.RemoveEmptyEntries))
            {
                if (w.StartsWith(q, StringComparison.OrdinalIgnoreCase))
                {
                    return 1;
                }
            }

            if (label.Contains(q, StringComparison.OrdinalIgnoreCase))
            {
                return 2;
            }

            if ((c.Keywords?.Contains(q, StringComparison.OrdinalIgnoreCase) ?? false)
                || c.Group.Contains(q, StringComparison.OrdinalIgnoreCase))
            {
                return 3;
            }

            return -1;
        }

        return commands
            .Select(c => (c, s: Score(c, q)))
            .Where(x => x.s >= 0)
            .OrderBy(x => x.s)
            .ThenBy(x => x.c.IsEnabled ? 0 : 1)
            .ThenBy(x => x.c.Label, StringComparer.OrdinalIgnoreCase)
            .Select(x => x.c)
            .ToList();
    }

    /// <summary>Raised to open the command bar (Ctrl K from any page).</summary>
    public event Action? CommandBarRequested;

    public void OpenCommandBar() => CommandBarRequested?.Invoke();

    /// <summary>A Protect tool the Reader should open when it next mounts (set by the
    /// redaction view: "stamp", "watermark", "flatten", "password" or "cert").</summary>
    public string? PendingTool { get; set; }

    /// <summary>Set by the page that owns Find (Ctrl F / left bar Find).</summary>
    public Func<Task>? FindHandler { get; set; }

    /// <summary>Set by the page that can search the open document for given text (the top-bar
    /// command field offers "Find “…” in this document").</summary>
    public Func<string, Task>? FindTextHandler { get; set; }

    // ── Status bar + messages ─────────────────────────────────────────────

    /// <summary>Activity text in the status bar, e.g. "Read · page 2 of 13".</summary>
    public string Activity { get; private set; } = string.Empty;

    public void SetActivity(string? text)
    {
        text ??= string.Empty;
        if (text != Activity)
        {
            Activity = text;
            Changed?.Invoke();
        }
    }

    /// <summary>Long-job progress 0..1 shown in the status bar; null when idle.</summary>
    public double? Progress { get; private set; }

    public string? ProgressLabel { get; private set; }

    public void SetProgress(double? progress, string? label = null)
    {
        Progress = progress is null ? null : Math.Clamp(progress.Value, 0, 1);
        ProgressLabel = progress is null ? null : label;
        Changed?.Invoke();
    }

    public IReadOnlyList<ShellMessage> Messages
    {
        get
        {
            lock (_gate)
            {
                return _messages.ToList();
            }
        }
    }

    /// <summary>Show a message bottom-right. Success messages fade after 6 s, errors and messages with an action
    /// after 15 s (the layout times them, UI31); at most three are shown at once.</summary>
    public ShellMessage Notify(string text, bool isError = false, string? actionLabel = null, Func<Task>? action = null)
    {
        var m = new ShellMessage(Guid.NewGuid(), text, isError, actionLabel, action);
        lock (_gate)
        {
            _messages.Add(m);
            if (_messages.Count > 3)
            {
                _messages.RemoveAt(0);
            }
        }

        Changed?.Invoke();
        return m;
    }

    public void Dismiss(Guid id)
    {
        int removed;
        lock (_gate)
        {
            removed = _messages.RemoveAll(m => m.Id == id);
        }

        if (removed > 0)
        {
            Changed?.Invoke();
        }
    }
}

/// <summary>A question with one answer to pick (D-223): a title, a line, and the options in order.</summary>
public sealed record ChoiceQuestion(string Title, string Text, IReadOnlyList<ChoiceOption> Options);

/// <summary>One answer to a <see cref="ChoiceQuestion"/>, with a line saying what it does.</summary>
public sealed record ChoiceOption(string Label, string? Detail = null);

/// <summary>A question that asks for a password (D-225 (2)): a title, a line, and why the last try was refused.</summary>
public sealed record PasswordQuestion(string Title, string Text, string? Error = null);
