using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Net.Http.Json;
using System.Net.Sockets;
using System.Security.Claims;
using System.Security.Cryptography;
using ChuvadiReader.Web.Auth;
using ChuvadiReader.Web.Files;
using Microsoft.Extensions.Options;

namespace ChuvadiReader.Web.Hosting.Workers;

/// <summary>Every worker slot is taken.</summary>
public sealed class WorkerPoolFullException : Exception
{
    public WorkerPoolFullException()
        : base("The portal is serving as many people as it can.")
    {
    }
}

/// <summary>One person's worker process (D-24).</summary>
public sealed class WorkerProcess : IAsyncDisposable
{
    private long _lastUsedTicks;
    private int _failedChecks;
    private volatile bool _stopped;

    internal WorkerProcess(string key, string sub, Process process, string socket, string folder, string secret, HttpClient client)
    {
        Key = key;
        Sub = sub;
        Process = process;
        Socket = socket;
        Folder = folder;
        Secret = secret;
        Client = client;
        Touch();
    }

    public string Key { get; }
    public string Sub { get; }
    public Process Process { get; }
    public string Socket { get; }
    public string Folder { get; }
    internal string Secret { get; }
    public HttpClient Client { get; }
    public int Id => Process.Id;
    public bool HasExited
    {
        get
        {
            if (_stopped)
            {
                return true;
            }

            try
            {
                return Process.HasExited;
            }
            catch (InvalidOperationException)
            {
                return true;
            }
        }
    }

    public DateTimeOffset LastUsed => new(Interlocked.Read(ref _lastUsedTicks), TimeSpan.Zero);

    public void Touch() => Interlocked.Exchange(ref _lastUsedTicks, DateTimeOffset.UtcNow.UtcTicks);

    internal int FailedChecks { get => _failedChecks; set => _failedChecks = value; }

    /// <summary>The headers that make a request this worker's: the secret and the person.</summary>
    internal void Sign(HttpRequestMessage request, ClaimsPrincipal? user)
    {
        request.Headers.TryAddWithoutValidation(GatewayHeaders.Secret, Secret);
        if (user is null)
        {
            request.Headers.TryAddWithoutValidation(GatewayHeaders.Sub, GatewayHeaders.Encode(Sub));
            return;
        }

        foreach (var (claim, header) in GatewayHeaders.Identity)
        {
            if (user.FindFirst(claim)?.Value is { Length: > 0 } value)
            {
                request.Headers.TryAddWithoutValidation(header, GatewayHeaders.Encode(value));
            }
        }
    }

    public async ValueTask DisposeAsync()
    {
        Client.Dispose();
        try
        {
            Process.StandardInput.Close(); // the worker's lifeline: it stops on end of input
        }
        catch (Exception ex) when (ex is IOException or InvalidOperationException)
        {
        }

        using (var wait = new CancellationTokenSource(TimeSpan.FromSeconds(10)))
        {
            try
            {
                await Process.WaitForExitAsync(wait.Token).ConfigureAwait(false);
            }
            catch (OperationCanceledException)
            {
                try
                {
                    Process.Kill(entireProcessTree: true);
                }
                catch (InvalidOperationException)
                {
                }
            }
        }

        _stopped = true;
        Process.Dispose();
    }
}

/// <summary>
/// The gateway's per-person worker processes (D-24): started on a person's first request, each with
/// its own HOME, temp folder and data folder inside <c>{DataRoot}/workers/{key}</c> (owner-only), a hard
/// memory cap, and a Unix socket in an owner-only folder. A worker is stopped when its person has had no
/// open tab for a while, when the sign-in ends, or when the gateway stops; its folder is then deleted.
/// Also the gateway's <see cref="ITabControl"/>: tab endings and expiry warnings go to the worker. Singleton.
/// </summary>
public sealed class WorkerPool : ITabControl, IAsyncDisposable
{
    private readonly ConcurrentDictionary<string, Lazy<Task<WorkerProcess>>> _workers = new(StringComparer.Ordinal);
    private readonly PortalOptions _portal;
    private readonly WorkerOptions _options;
    private readonly IHostEnvironment _env;
    private readonly ILogger<WorkerPool> _log;
    private readonly ILoggerFactory _logs;
    private readonly string _socketFolder;
    private readonly ConcurrentDictionary<string, LostWorker> _lost = new(StringComparer.Ordinal);
    private bool _disposed;

    /// <summary>W-2: how long a lost worker is still told about on the person's next page.</summary>
    internal static readonly TimeSpan LostNoteKept = TimeSpan.FromMinutes(15);

    private readonly CgroupTree? _groups;
    private readonly CrashLedger _ledger;

    public WorkerPool(IOptions<PortalOptions> portal, IHostEnvironment env, ILoggerFactory logs, CgroupTree? groups = null, CrashLedger? ledger = null)
    {
        _groups = groups;
        _ledger = ledger ?? new CrashLedger();
        _groups?.PrepareGateway();   // W-1: the gateway into its leaf, controllers on below the service (or logged off)
        _portal = portal.Value;
        _options = _portal.Workers;
        _env = env;
        _logs = logs;
        _log = logs.CreateLogger<WorkerPool>();
        _socketFolder = string.IsNullOrWhiteSpace(_options.SocketFolder)
            ? Path.Combine(Path.GetTempPath(), "chvd-gw-" + Environment.ProcessId.ToString(CultureInfo.InvariantCulture))
            : _options.SocketFolder;
        SpaceLayout.CreatePrivateDirectory(_socketFolder);
        SpaceLayout.CreatePrivateDirectory(WorkersRoot);
    }

    public string WorkersRoot => Path.Combine(_portal.DataRoot, "workers");

    public int Count => _workers.Count;

    /// <summary>W-3, W-4: the per-person crash ledger.</summary>
    public CrashLedger Ledger => _ledger;

    /// <summary>The running workers (for supervision and tests).</summary>
    public IReadOnlyList<WorkerProcess> Running
        => _workers.Values.Where(l => l.IsValueCreated && l.Value.IsCompletedSuccessfully).Select(l => l.Value.Result).ToList();

    /// <summary>
    /// W-2 (D-202): a person's worker that ended without the gateway ending it on purpose (it crashed, or the system
    /// ended it), or that the gateway ended because it stopped answering. The person's next page says so, once.
    /// Deliberate stops (idle, sign-out, shutdown) are never noted, and signing out drops the note.
    /// </summary>
    public sealed record LostWorker(DateTimeOffset At, int? ExitCode, bool StoppedAnswering);

    /// <summary>W-2: the note for this person's lost worker, if there is a recent one; taking it clears it.</summary>
    public LostWorker? TakeLost(string key)
        => _lost.TryRemove(key, out var lost) && DateTimeOffset.UtcNow - lost.At < LostNoteKept ? lost : null;

    /// <summary>W-2 and WT-28: a worker didn't answer a request. If it has ended (waiting up to <paramref name="wait"/>
    /// for the system to report it), it leaves the pool at once and is noted as lost, so the person's next page says
    /// what happened instead of "Your session stopped"; true when it has ended.</summary>
    public async Task<bool> NoticeEndAsync(WorkerProcess worker, TimeSpan wait)
    {
        if (!worker.HasExited)
        {
            using var limit = new CancellationTokenSource(wait);
            try
            {
                await worker.Process.WaitForExitAsync(limit.Token).ConfigureAwait(false);
            }
            catch (Exception ex) when (ex is OperationCanceledException or InvalidOperationException)
            {
            }
        }

        if (!worker.HasExited)
        {
            return false;
        }

        await OnExitedAsync(worker).ConfigureAwait(false);
        return true;
    }

    private void NoteLost(WorkerProcess worker, int? code, bool stoppedAnswering)
        => _lost[worker.Key] = new LostWorker(DateTimeOffset.UtcNow, code, stoppedAnswering);

    /// <summary>The signed-in person's worker, started if needed.</summary>
    public async Task<WorkerProcess> GetAsync(ClaimsPrincipal user, CancellationToken ct)
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
        var sub = user.FindFirst("sub")?.Value ?? throw new UnauthorizedAccessException("Sign in to use the portal.");
        var key = UserKey.FromSub(sub);
        while (true)
        {
            if (!_workers.ContainsKey(key) && _workers.Count >= _options.MaxWorkers)
            {
                throw new WorkerPoolFullException();
            }

            // W-3: three stops in a minute, and the next start waits (5, 20, then 60 s); the page says until when.
            if (!_workers.ContainsKey(key) && _ledger.RestUntil(key) is { } until)
            {
                throw new WorkerRestingException(until);
            }

            var lazy = _workers.GetOrAdd(key, k => new Lazy<Task<WorkerProcess>>(() => StartAsync(k, sub)));
            WorkerProcess worker;
            try
            {
                worker = await lazy.Value.WaitAsync(ct).ConfigureAwait(false);
            }
            catch (Exception) when (!ct.IsCancellationRequested)
            {
                _workers.TryRemove(new KeyValuePair<string, Lazy<Task<WorkerProcess>>>(key, lazy));
                throw;
            }

            if (!worker.HasExited)
            {
                worker.Touch();
                return worker;
            }

            // It died between requests, and this request heard of it before its exit handler ran: handle the exit
            // here (it leaves the pool, is cleaned up, and is noted as lost for W-2), then start a fresh one.
            await OnExitedAsync(worker).ConfigureAwait(false);
            _workers.TryRemove(new KeyValuePair<string, Lazy<Task<WorkerProcess>>>(key, lazy));
        }
    }

    private async Task<WorkerProcess> StartAsync(string key, string sub)
    {
        var folder = Path.Combine(WorkersRoot, key);
        var socket = Path.Combine(_socketFolder, key[..16] + ".sock");
        lock (FolderGate(key))
        {
            // Left by a worker that died. Under the person's gate: the dead worker's own clean-up may be
            // running at this very moment, and must neither trip this up nor delete what is made here.
            DeleteFolder(folder);
            foreach (var sub2 in new[] { folder, Path.Combine(folder, "home"), Path.Combine(folder, "tmp"), Path.Combine(folder, "data") })
            {
                SpaceLayout.CreatePrivateDirectory(sub2);
            }

            File.Delete(socket);
        }
        var secret = Acme.AcmeJws.Base64Url(RandomNumberGenerator.GetBytes(32));

        var psi = StartInfo(folder, socket, key);
        var process = new Process { StartInfo = psi, EnableRaisingEvents = true };
        var started = Stopwatch.StartNew();
        process.Start();
        _groups?.PlaceWorker(process.Id, key, _options.GroupLimitBytes);   // W-1: before it reads anything (it waits for the secret below)
        var log = _logs.CreateLogger("ChuvadiReader.Web.Worker." + key[..8]);
        WorkerProcess? current = null;
        process.OutputDataReceived += (_, e) =>
        {
            if (e.Data is { Length: > 0 } line)
            {
                OnWorkerOutput(key, current, log, line);
            }
        };
        process.ErrorDataReceived += (_, e) => { if (e.Data is { Length: > 0 } line) log.LogWarning("{Line}", line); };
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        await process.StandardInput.WriteLineAsync(secret).ConfigureAwait(false);
        await process.StandardInput.FlushAsync().ConfigureAwait(false);

        var handler = new SocketsHttpHandler
        {
            ConnectCallback = async (_, token) =>
            {
                var s = new Socket(AddressFamily.Unix, SocketType.Stream, ProtocolType.Unspecified);
                try
                {
                    await s.ConnectAsync(new UnixDomainSocketEndPoint(socket), token).ConfigureAwait(false);
                    return new NetworkStream(s, ownsSocket: true);
                }
                catch
                {
                    s.Dispose();
                    throw;
                }
            },
            AllowAutoRedirect = false,
            UseCookies = false,
            UseProxy = false,
            AutomaticDecompression = System.Net.DecompressionMethods.None,
            PooledConnectionIdleTimeout = TimeSpan.FromMinutes(1),
        };
        var client = new HttpClient(handler) { BaseAddress = new Uri("http://worker/"), Timeout = Timeout.InfiniteTimeSpan };
        var worker = new WorkerProcess(key, sub, process, socket, folder, secret, client);
        current = worker;
        process.Exited += (_, _) => _ = OnExitedAsync(worker);

        // Ready when its control endpoint answers.
        using var timeout = new CancellationTokenSource(_options.StartTimeout);
        while (true)
        {
            if (process.HasExited)
            {
                await OnExitedAsync(worker).ConfigureAwait(false);
                throw new InvalidOperationException($"The worker stopped while starting (exit code {process.ExitCode}).");
            }

            try
            {
                using var req = new HttpRequestMessage(HttpMethod.Get, WorkerHost.ControlPrefix + "/health");
                worker.Sign(req, null);
                using var resp = await client.SendAsync(req, timeout.Token).ConfigureAwait(false);
                if (resp.IsSuccessStatusCode)
                {
                    break;
                }
            }
            catch (HttpRequestException)
            {
            }
            catch (OperationCanceledException)
            {
                await worker.DisposeAsync().ConfigureAwait(false);
                await OnExitedAsync(worker).ConfigureAwait(false);
                throw new TimeoutException("The worker didn't start in time.");
            }

            await Task.Delay(50, timeout.Token).ContinueWith(_ => { }, TaskScheduler.Default).ConfigureAwait(false);
        }

        _log.LogInformation("Worker {Key} started (pid {Pid}) in {Ms} ms", key[..8], process.Id, started.ElapsedMilliseconds);
        if (_maintenance is { } announced)
        {
            await AnnounceToAsync(worker, announced).ConfigureAwait(false); // a person arriving now sees it too
        }

        return worker;
    }

    private ProcessStartInfo StartInfo(string folder, string socket, string key)
    {
        var (file, args, dir) = ResolveCommand();
        var psi = new ProcessStartInfo(file)
        {
            WorkingDirectory = dir,
            UseShellExecute = false,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
        };
        foreach (var a in args)
        {
            psi.ArgumentList.Add(a);
        }

        // Nothing of the gateway's own settings and secrets (Sangam client secret, TLS) reaches a worker.
        var env = psi.Environment;
        foreach (var name in env.Keys.ToList())
        {
            if (name.StartsWith("Sangam__", StringComparison.OrdinalIgnoreCase) || name.StartsWith("Portal__", StringComparison.OrdinalIgnoreCase)
                || name.StartsWith("Kestrel__", StringComparison.OrdinalIgnoreCase) || name.StartsWith("ConnectionStrings__", StringComparison.OrdinalIgnoreCase)
                || name is "ASPNETCORE_URLS" or "ASPNETCORE_HTTP_PORTS" or "ASPNETCORE_HTTPS_PORTS" or "DOTNET_URLS" or "DOTNET_HTTP_PORTS" or "DOTNET_HTTPS_PORTS")
            {
                env.Remove(name);
            }
        }

        var home = Path.Combine(folder, "home");
        env["ASPNETCORE_ENVIRONMENT"] = _env.EnvironmentName;
        env["HOME"] = home;
        env["TMPDIR"] = Path.Combine(folder, "tmp");
        env["XDG_CONFIG_HOME"] = Path.Combine(home, ".config");
        env["XDG_DATA_HOME"] = Path.Combine(home, ".local", "share");
        env["XDG_CACHE_HOME"] = Path.Combine(home, ".cache");
        env["DOTNET_GCHeapHardLimit"] = "0x" + ((long)_options.MemoryLimitMB * 1024 * 1024).ToString("X", CultureInfo.InvariantCulture);
        env["DOTNET_gcServer"] = "0";
        env["DOTNET_DbgEnableMiniDump"] = "0"; // a crash must not write this person's memory to disk
        env["DOTNET_EnableCrashReport"] = "0";
        if (DotnetHost() is { } muxer && !env.ContainsKey("DOTNET_ROOT"))
        {
            env["DOTNET_ROOT"] = Path.GetDirectoryName(muxer); // so an app host finds the same runtime
        }
        env["Logging__Console__FormatterOptions__SingleLine"] = "true"; // one gateway log line per worker log entry
        env["Portal__Mode"] = nameof(PortalMode.Worker);
        env["Portal__WorkerSocket"] = socket;
        env["Portal__WorkerOwner"] = key;
        env["Portal__DataRoot"] = Path.Combine(folder, "data");
        env["Portal__PublicOrigin"] = _portal.PublicOrigin;
        env["Portal__MaxUploadBytes"] = _portal.MaxUploadBytes.ToString(CultureInfo.InvariantCulture);
        env["Portal__MaxFilesPerPick"] = _portal.MaxFilesPerPick.ToString(CultureInfo.InvariantCulture);
        env["Portal__UploadChunkBytes"] = _portal.UploadChunkBytes.ToString(CultureInfo.InvariantCulture);
        env["Portal__PickTimeout"] = _portal.PickTimeout.ToString("c", CultureInfo.InvariantCulture);
        env["Portal__DownloadLinkLifetime"] = _portal.DownloadLinkLifetime.ToString("c", CultureInfo.InvariantCulture);
        env["Portal__SaveWaitLimit"] = _portal.SaveWaitLimit.ToString("c", CultureInfo.InvariantCulture);
        env["Portal__AllowCertificateUpload"] = _portal.AllowCertificateUpload ? "true" : "false";
        env["Portal__DesktopAppUrl"] = _portal.DesktopAppUrl;
        env["Portal__AccountSettingsUrl"] = _portal.AccountSettingsUrl ?? string.Empty;
        env["Portal__TermsUrl"] = _portal.TermsUrl ?? string.Empty;
        env["Portal__PrivacyUrl"] = _portal.PrivacyUrl ?? string.Empty;
        env["Portal__LedgerSeed"] = _ledger.SeedFor(key) ?? string.Empty;   // W-3, W-4: the kit carries on where it was
        return psi;
    }

    /// <summary>The program to run: <c>Workers:Command</c>, else this same program, started the way the
    /// gateway itself was (through <c>dotnet</c>, or through the app host).</summary>
    private (string File, string[] Args, string Dir) ResolveCommand()
    {
        var command = Path.GetFullPath(string.IsNullOrWhiteSpace(_options.Command) ? typeof(Program).Assembly.Location : _options.Command);
        var dir = Path.GetDirectoryName(command)!;
        if (!command.EndsWith(".dll", StringComparison.OrdinalIgnoreCase))
        {
            return (command, [], dir); // an app host named in the settings
        }

        if (DotnetHost() is { } dotnet)
        {
            return (dotnet, [command], dir);
        }

        var apphost = Path.ChangeExtension(command, OperatingSystem.IsWindows() ? ".exe" : null);
        return File.Exists(apphost) ? (apphost, [], dir) : ("dotnet", [command], dir);
    }

    /// <summary>The <c>dotnet</c> host running this gateway, or the one the SDK names (tests); null when
    /// the gateway runs through its app host.</summary>
    private static string? DotnetHost()
    {
        if (Environment.ProcessPath is { } self && Path.GetFileNameWithoutExtension(self).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
        {
            return self;
        }

        return Environment.GetEnvironmentVariable("DOTNET_HOST_PATH") is { Length: > 0 } host && File.Exists(host) ? host : null;
    }

    private Task OnExitedAsync(WorkerProcess worker)
    {
        if (_workers.TryGetValue(worker.Key, out var lazy) && lazy.IsValueCreated && lazy.Value.IsCompletedSuccessfully && ReferenceEquals(lazy.Value.Result, worker))
        {
            _workers.TryRemove(new KeyValuePair<string, Lazy<Task<WorkerProcess>>>(worker.Key, lazy));
            int? code = null;
            try
            {
                code = worker.Process.ExitCode;
            }
            catch (InvalidOperationException)
            {
            }

            _log.Log(code == 0 ? LogLevel.Information : LogLevel.Warning, "Worker {Key} (pid {Pid}) ended with code {Code}", worker.Key[..8], worker.Id, code);
            NoteLost(worker, code, stoppedAnswering: false);   // still the person's own: nobody ended it on purpose
            _ledger.WorkerDied(worker.Key);                     // W-3
        }

        CleanAfter(worker);
        return Task.CompletedTask;
    }

    private readonly ConcurrentDictionary<string, object> _folderGates = new(StringComparer.Ordinal);

    private object FolderGate(string key) => _folderGates.GetOrAdd(key, _ => new object());

    /// <summary>
    /// Removes a worker's folder (the person's files) and socket once it has ended. A person's worker always
    /// uses the same folder and socket, so when a replacement has already been started (the page reconnected
    /// the moment the old one died, or the person came back just as an idle worker was stopped), those now
    /// belong to the replacement: its start cleared the old worker's files, and they are left alone here.
    /// Before this, a late clean-up could delete a live worker's files and socket.
    /// </summary>
    internal void CleanAfter(WorkerProcess worker)
    {
        lock (FolderGate(worker.Key))
        {
            if (_workers.TryGetValue(worker.Key, out var current)
                && !(current.IsValueCreated && current.Value.IsCompletedSuccessfully && ReferenceEquals(current.Value.Result, worker)))
            {
                _log.LogDebug("Worker {Key}: a newer worker has its folder; nothing to remove", worker.Key[..8]);
                return;
            }

            try
            {
                DeleteFolder(worker.Folder);
                File.Delete(worker.Socket);
                _groups?.RemoveWorker(worker.Key);   // W-1: its groups, once empty
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
            {
                _log.LogWarning("Couldn't remove a worker's files yet: {Message}", ex.Message);
            }
        }
    }

    private static void DeleteFolder(string folder)
    {
        try
        {
            Directory.Delete(folder, recursive: true);
        }
        catch (DirectoryNotFoundException)
        {
            // Already gone.
        }
    }

    /// <summary>Stops a person's worker (sign-in ended, idle) and deletes its folder.</summary>
    public Task StopAsync(string key) => StopAsync(key, stoppedAnswering: false);

    private async Task StopAsync(string key, bool stoppedAnswering)
    {
        _lost.TryRemove(key, out _);
        if (!_workers.TryRemove(key, out var lazy) || !lazy.IsValueCreated)
        {
            return;
        }

        WorkerProcess worker;
        try
        {
            worker = await lazy.Value.ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            return;
        }

        await worker.DisposeAsync().ConfigureAwait(false);
        CleanAfter(worker);
        if (stoppedAnswering)
        {
            NoteLost(worker, null, stoppedAnswering: true);
            _ledger.WorkerDied(key);   // W-3: counts as a stop
        }
        else
        {
            _ledger.Forget(key);       // W-3, W-4: ended on purpose (idle with no session, or shutdown): the sign-in is over
        }

        _log.LogInformation("Worker {Key} stopped", key[..8]);
    }

    /// <summary>One supervision pass: stop workers nobody uses, end ones that stopped answering. Workers
    /// are checked and stopped in parallel, so many people leaving at once are cleaned up together.</summary>
    public Task SuperviseAsync(CancellationToken ct)
        => Task.WhenAll(Running.Select(w => SuperviseOneAsync(w, ct)));

    private async Task SuperviseOneAsync(WorkerProcess worker, CancellationToken ct)
    {
        var (reached, health) = await ControlAsync<Health>(worker, HttpMethod.Get, "/health", null, ct).ConfigureAwait(false);
        if (ct.IsCancellationRequested)
        {
            return;
        }

        if (!reached || health is null)
        {
            if (++worker.FailedChecks >= 3)
            {
                _log.LogWarning("Worker {Key} stopped answering; ending it", worker.Key[..8]);
                await StopAsync(worker.Key, stoppedAnswering: true).ConfigureAwait(false);
            }

            return;
        }

        worker.FailedChecks = 0;

        if (NobodyLeft(health) && DateTimeOffset.UtcNow - worker.LastUsed > _options.IdleStop)
        {
            await StopAsync(worker.Key).ConfigureAwait(false);
        }
    }

    /// <summary>One line of a worker's output: an engine death it reports (W-3, W-4), or a log line.</summary>
    internal void OnWorkerOutput(string key, WorkerProcess? worker, ILogger log, string line)
    {
        if (CrashLedger.ParseDeathLine(line) is not { } death)
        {
            log.LogInformation("{Line}", line);
            return;
        }

        // An engine of this person's stopped. A file's second stop refuses it for the rest of the sign-in.
        var refused = _ledger.EngineDied(key, new DateTimeOffset(death.At, TimeSpan.Zero), death.Print);
        log.LogWarning("Engine stopped ({Reason}){Refused}", death.Reason, refused ? "; the file is refused for this sign-in" : string.Empty);
        if (refused && worker is { } w)
        {
            _ = PushRefusedAsync(w);
        }
    }

    /// <summary>W-4: tells a worker the person's refused fingerprints (after a file's second stop, which may have
    /// happened in an earlier worker of theirs).</summary>
    internal async Task PushRefusedAsync(WorkerProcess worker)
    {
        var body = JsonContent.Create(new { refused = _ledger.Refused(worker.Key) });
        var (reached, _) = await ControlAsync<object>(worker, HttpMethod.Post, "/ledger", body, CancellationToken.None, read: false).ConfigureAwait(false);
        if (!reached)
        {
            _log.LogWarning("Worker {Key}: couldn't pass on a refused file; its next worker is seeded with it", worker.Key[..8]);
        }
    }

    internal sealed record Health(int Tabs, int Circuits, int Sessions, int Connected, int Refused = 0, int Stops = 0);

    /// <summary>A worker's health (tests, W-3 and W-4: its ledger's counts too).</summary>
    internal async Task<Health?> HealthOfAsync(WorkerProcess worker)
        => (await ControlAsync<Health>(worker, HttpMethod.Get, "/health", null, CancellationToken.None).ConfigureAwait(false)).Result;

    /// <summary>
    /// Whether a worker serves nobody any more: no browser attached and no signed-in session's documents.
    /// D-174: a worker that still holds a session's documents stays, even with no connection (the person may
    /// reload or come back); the session clock ends the session, and then the worker goes. WT-25: a circuit
    /// whose browser has gone (closed or killed without a clean goodbye) is kept by the framework for minutes,
    /// but with its session ended nobody can pick it up again, so it does not keep the worker.
    /// </summary>
    internal static bool NobodyLeft(Health health) => health is { Connected: 0, Sessions: 0 };

    // ── ITabControl: tabs live in the worker ──────────────────────────────────────────

    public async Task<int> EndAsync(string? sub, string? sid)
    {
        if (sub is null)
        {
            // A sid alone: ask every worker (a person's sid is in one of them), all at once, so one that
            // doesn't answer holds up nobody else.
            var counts = await Task.WhenAll(Running.Select(w => EndInAsync(w, null, sid))).ConfigureAwait(false);
            return counts.Sum();
        }

        _lost.TryRemove(UserKey.FromSub(sub), out _);   // signed out: nothing to tell at the next sign-in
        return Find(sub) is { } worker ? await EndInAsync(worker, sub, sid).ConfigureAwait(false) : 0;
    }

    public async Task NoticeAsync(string sub, string? sid, ExpiryNotice? notice)
    {
        if (Find(sub) is { } worker)
        {
            await ControlAsync<object>(worker, HttpMethod.Post, "/notice",
                JsonContent.Create(new WorkerHost.NoticeRequest(sub, sid, notice?.EndsAt, notice?.Reason ?? ExpiryReason.Idle)), CancellationToken.None, read: false).ConfigureAwait(false);
        }
    }

    private async Task<int> EndInAsync(WorkerProcess worker, string? sub, string? sid)
    {
        var (_, result) = await ControlAsync<EndResult>(worker, HttpMethod.Post, "/end", JsonContent.Create(new WorkerHost.EndRequest(sub, sid)), CancellationToken.None).ConfigureAwait(false);
        return result?.Ended ?? 0;
    }

    /// <summary>
    /// One of the gateway's own calls to a worker, with a time limit (WT-24). It never throws and never waits
    /// longer than <see cref="WorkerOptions.ControlTimeout"/>: a worker that is stopping at that moment, has
    /// stopped, or is stuck counts as "not reached", which is logged. The callers are timer passes that serve
    /// everyone (session expiry, supervision), so one worker must not be able to hold or end them.
    /// </summary>
    private async Task<(bool Reached, T? Result)> ControlAsync<T>(WorkerProcess worker, HttpMethod method, string path, HttpContent? content, CancellationToken ct, bool read = true)
        where T : class
    {
        using var req = new HttpRequestMessage(method, WorkerHost.ControlPrefix + path) { Content = content };
        using var limit = CancellationTokenSource.CreateLinkedTokenSource(ct);
        limit.CancelAfter(_options.ControlTimeout);
        try
        {
            worker.Sign(req, null);
            using var resp = await worker.Client.SendAsync(req, limit.Token).ConfigureAwait(false);
            if (!resp.IsSuccessStatusCode)
            {
                _log.LogWarning("Worker {Key} answered {Status} to {Call}", worker.Key[..8], (int)resp.StatusCode, path);
                return (false, null);
            }

            return (true, read ? await resp.Content.ReadFromJsonAsync<T>(limit.Token).ConfigureAwait(false) : null);
        }
        catch (OperationCanceledException) when (ct.IsCancellationRequested)
        {
            return (false, null); // the gateway itself is stopping
        }
        catch (OperationCanceledException) when (limit.IsCancellationRequested)
        {
            _log.LogWarning("Worker {Key} didn't answer {Call} within {Seconds} s; given up", worker.Key[..8], path, _options.ControlTimeout.TotalSeconds);
            return (false, null);
        }
        catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException or ObjectDisposedException or IOException or System.Text.Json.JsonException)
        {
            // The worker stopped while the call was on its way (its connection is closed under the call), or
            // had stopped already. Its sessions went with it.
            _log.LogInformation("Worker {Key} wasn't reached for {Call} ({Why}); it is stopping or has stopped", worker.Key[..8], path, ex.GetType().Name);
            return (false, null);
        }
    }

    private sealed record EndResult(int Ended);

    private MaintenanceNotice? _maintenance;

    public async Task AnnounceAsync(MaintenanceNotice? notice)
    {
        _maintenance = notice;
        await Task.WhenAll(Running.Select(w => AnnounceToAsync(w, notice))).ConfigureAwait(false);
    }

    private Task AnnounceToAsync(WorkerProcess worker, MaintenanceNotice? notice)
        => ControlAsync<object>(worker, HttpMethod.Post, "/maintenance", JsonContent.Create(new WorkerHost.MaintenanceRequest(notice?.At, notice?.Message)), CancellationToken.None, read: false);

    private WorkerProcess? Find(string sub)
        => _workers.TryGetValue(UserKey.FromSub(sub), out var lazy) && lazy.IsValueCreated && lazy.Value.IsCompletedSuccessfully && !lazy.Value.Result.HasExited
            ? lazy.Value.Result
            : null;

    /// <summary>Workers and folders left by a previous gateway run (killed without a clean stop).</summary>
    public int SweepLeftovers()
    {
        var removed = 0;
        foreach (var dir in Directory.EnumerateDirectories(WorkersRoot))
        {
            if (!_workers.ContainsKey(Path.GetFileName(dir)))
            {
                Directory.Delete(dir, recursive: true);
                removed++;
            }
        }

        return removed;
    }

    public async ValueTask DisposeAsync()
    {
        _disposed = true;
        await Task.WhenAll(_workers.Keys.ToList().Select(StopAsync)).ConfigureAwait(false);
        try
        {
            Directory.Delete(_socketFolder, recursive: true);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }
    }
}

/// <summary>Runs <see cref="WorkerPool.SuperviseAsync"/> on a timer and stops every worker when the gateway stops.</summary>
public sealed class WorkerSupervisor : BackgroundService
{
    private readonly WorkerPool _pool;
    private readonly WorkerOptions _options;
    private readonly ILogger<WorkerSupervisor> _log;

    public WorkerSupervisor(WorkerPool pool, IOptions<PortalOptions> options, ILogger<WorkerSupervisor> log)
    {
        _pool = pool;
        _options = options.Value.Workers;
        _log = log;
    }

    public override Task StartAsync(CancellationToken cancellationToken)
    {
        var removed = _pool.SweepLeftovers();
        if (removed > 0)
        {
            _log.LogInformation("Removed {Count} worker folder(s) left by a previous run", removed);
        }

        return base.StartAsync(cancellationToken);
    }

    protected override Task ExecuteAsync(CancellationToken stoppingToken)
        => TimedPasses.RunAsync("Worker supervision", _options.CheckInterval, TimeProvider.System, () => _pool.SuperviseAsync(stoppingToken), _log, stoppingToken);

    public override async Task StopAsync(CancellationToken cancellationToken)
    {
        await base.StopAsync(cancellationToken).ConfigureAwait(false);
        await _pool.DisposeAsync().ConfigureAwait(false);
    }
}
