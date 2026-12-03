using Microsoft.Extensions.Logging;

namespace ChuvadiReader.Hosting;

/// <summary>
/// AR59 / BUG-25 (Windows Test re-test, 2 Dec): when the interface died, nothing reached the error log. An error inside
/// a page component (Blazor shows its "An unhandled error" bar and the page stops answering) went only to the logger,
/// which wrote nowhere. This sends every error the framework logs to the host's error log, with its source, and every
/// warning that carries an exception (the page's error boundary reports what it caught as a warning); nothing else is
/// written, so the log stays the person's record of what went wrong. Desktop hosts add it with
/// <c>services.AddLogging(b =&gt; b.AddProvider(new ErrorLogProvider(write)))</c>; <paramref name="write"/> must never throw.
/// </summary>
public sealed class ErrorLogProvider(Action<string> write) : ILoggerProvider
{
    public ILogger CreateLogger(string categoryName) => new Writer(categoryName, write);

    public void Dispose() { }

    private sealed class Writer(string category, Action<string> write) : ILogger
    {
        public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => logLevel >= LogLevel.Warning && logLevel != LogLevel.None;

        public void Log<TState>(LogLevel logLevel, EventId eventId, TState state, Exception? exception, Func<TState, Exception?, string> formatter)
        {
            if (!IsEnabled(logLevel) || (logLevel == LogLevel.Warning && exception is null)) return;
            try
            {
                write($"{logLevel} in {category}: {formatter(state, exception)}{(exception is null ? string.Empty : Environment.NewLine + exception)}");
            }
            catch
            {
                // logging must never throw
            }
        }
    }
}
